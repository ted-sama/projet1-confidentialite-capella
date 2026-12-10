"""
Projet 1 - Initiation à la recherche (ESIEE-IT ING5)
Parser / comparateur de modèles Capella (.capella = XMI/XML) entre deux enclaves de confidentialité.

Principe (CM2, slides 26 et 33) :
  - ANCIEN  = modèle de l'itération i, éventuellement ENRICHI au niveau n+1 (annotations sécu)
  - NOUVEAU = modèle de l'itération i+1 produit par l'enclave de niveau n (sans sécu)
  Le parser indexe chaque élément par son id, compare les éléments de niveau n,
  vérifie que les annotations de niveau n+1 pointent toujours vers quelque chose,
  et que le fichier de niveau n ne contient pas d'information de niveau n+1 (fuite).

Convention : tout ce qui est dans l'espace de noms SECU_NS (éléments ou attributs) est de niveau n+1.

Usage :
    python3 capella_diff.py <ancien> <nouveau> [--json rapport.json] [--xsd] [--merge sortie]
Code retour : 0 = cohérent, 1 = incohérences, fuite ou fichier refusé par son XSD.
  Avec --merge : 0 = fusion écrite (orphelins éventuels dans orphelins.json), 1 = fusion refusée.
Dépendances : aucune (Python 3.9+), sauf --xsd et --merge qui demandent lxml.
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict

XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"
SECU_NS = "http://esiee-it.fr/recherche/secu/1.0"


def local(name: str) -> str:
    """'{namespace}nom' -> 'nom'"""
    return name.split("}")[-1]


def is_secu(name: str) -> bool:
    return name.startswith("{" + SECU_NS + "}")


@dataclass
class Element:
    id: str
    tag: str
    type: str
    name: str | None
    parent_id: str | None
    level: str                                                  # "n" ou "n+1"
    refs: dict[str, list[str]] = field(default_factory=dict)    # refs de niveau n (attr -> ids)
    secu_attrs: dict[str, str] = field(default_factory=dict)    # attributs de niveau n+1 posés sur l'élément

    @property
    def short_type(self) -> str:
        return self.type.split(":")[-1] if self.type else self.tag

    def label(self) -> str:
        short_id = self.id[:8] if len(self.id) == 36 else self.id   # UUID Capella raccourci
        return f"{self.short_type} '{self.name or ''}' ({short_id})"


# ---------------------------------------------------------------- 1. Parsing

def parse_model(path: str) -> dict[str, Element]:
    """Charge un fichier XMI et renvoie un index {id: Element}."""
    root = ET.parse(path).getroot()
    index: dict[str, Element] = {}

    def keep_secu(e: Element) -> None:
        """Garde une info n+1 sans id, ou dont l'id est repris plus loin, pour que R8 la voie."""
        index[f"secu~{len(index)}"] = e

    def walk(node: ET.Element, parent_id: str | None) -> None:
        node_id = node.get("id")
        if node_id:
            level = "n+1" if is_secu(node.tag) else "n"
            refs: dict[str, list[str]] = {}
            secu_attrs: dict[str, str] = {}
            for attr, value in node.attrib.items():
                if is_secu(attr):
                    secu_attrs[local(attr)] = value
                elif value.startswith("#"):
                    refs[local(attr)] = [v.lstrip("#") for v in value.split()]
            if node_id in index:
                print(f"[warn] id dupliqué : {node_id}", file=sys.stderr)
                hidden = index[node_id]
                if hidden.level == "n+1" or hidden.secu_attrs:
                    keep_secu(hidden)
            index[node_id] = Element(
                id=node_id, tag=local(node.tag), type=node.get(XSI_TYPE, ""),
                name=node.get("name"), parent_id=parent_id, level=level,
                refs=refs, secu_attrs=secu_attrs,
            )
            parent_id = node_id
        elif is_secu(node.tag) or any(is_secu(a) for a in node.attrib):
            keep_secu(Element(id="sans id", tag=local(node.tag), type=node.get(XSI_TYPE, ""),
                              name=node.get("name"), parent_id=parent_id, level="n+1"))
        for child in node:
            walk(child, parent_id)

    walk(root, None)
    return index


# ---------------------------------------------------------------- 2. Comparaison

@dataclass
class Report:
    added: list[str] = field(default_factory=list)          # à reporter automatiquement en n+1
    removed: list[str] = field(default_factory=list)
    modified: list[str] = field(default_factory=list)
    secu_kept: list[str] = field(default_factory=list)      # annotations n+1 toujours valides
    inconsistencies: list[str] = field(default_factory=list)
    leaks: list[str] = field(default_factory=list)          # info n+1 trouvée dans le fichier niveau n

    @property
    def ok(self) -> bool:
        return not self.inconsistencies and not self.leaks


def diff_models(old: dict[str, Element], new: dict[str, Element]) -> Report:
    r = Report()
    old_n = {i: e for i, e in old.items() if e.level == "n"}
    new_n = {i: e for i, e in new.items() if e.level == "n"}
    new_ids = set(new)

    # Fuites : le modèle de niveau n ne doit contenir AUCUNE info de niveau n+1 (no write down)
    for e in new.values():
        if e.level == "n+1":
            r.leaks.append(f"! élément n+1 dans le fichier niveau n : {e.label()}")
        elif e.secu_attrs:
            r.leaks.append(f"! attribut n+1 {e.secu_attrs} sur {e.label()}")

    # Diff des éléments de niveau n
    for i in sorted(new_n.keys() - old_n.keys(), key=lambda x: new_n[x].short_type):
        r.added.append(f"+ {new_n[i].label()}")
    removed = old_n.keys() - new_n.keys()
    for i in sorted(removed, key=lambda x: old_n[x].short_type):
        r.removed.append(f"- {old_n[i].label()}")
    for i in sorted(old_n.keys() & new_n.keys()):
        a, b = old_n[i], new_n[i]
        changes = []
        if a.name != b.name:
            changes.append(f"nom '{a.name}' -> '{b.name}'")
        if a.type != b.type:
            changes.append(f"type {a.short_type} -> {b.short_type}")
        if a.parent_id != b.parent_id:
            changes.append("déplacé")
        if a.refs != b.refs:
            changes.append("références modifiées")
        if changes:
            r.modified.append(f"~ {b.label()} : " + ", ".join(changes))

    # Incohérence 1 : annotation sécu (élément n+1) qui pointe vers un élément disparu
    for e in old.values():
        if e.level != "n+1" or not e.refs:   # on ignore les conteneurs (SecurityPkg)
            continue
        broken = [(a, t) for a, ts in e.refs.items() for t in ts
                  if t not in new_ids and (t not in old or old[t].level == "n")]
        if broken:
            for a, t in broken:
                cible = old[t].label() if t in old else f"#{t[:8]}"
                r.inconsistencies.append(f"! {e.label()} : {a} -> {cible} n'existe plus")
        else:
            r.secu_kept.append(f"= {e.label()}")

    # Incohérence 2 : élément niveau n qui portait une info sécu et qui a été supprimé
    for i in removed:
        if old_n[i].secu_attrs:
            r.inconsistencies.append(
                f"! {old_n[i].label()} portait {old_n[i].secu_attrs} et a été supprimé")

    # Incohérence 3 : référence pendante à l'intérieur du nouveau modèle (fichier corrompu)
    r.inconsistencies += dangling_refs(new)
    return r


def dangling_refs(index: dict[str, Element]) -> list[str]:
    """R7 : références d'éléments de niveau n vers un id absent du même modèle."""
    return [f"! {e.label()} : {a} -> #{t[:8]} introuvable"
            for e in index.values() if e.level == "n"
            for a, ts in e.refs.items() for t in ts if t not in index]


# ---------------------------------------------------------------- 3. Affichage

def print_report(r: Report, old_path: str, new_path: str) -> None:
    print(f"ancien : {old_path}\nnouveau: {new_path}\n")
    for title, items in [
        ("AJOUTS (à reporter en n+1)", r.added),
        ("SUPPRESSIONS", r.removed),
        ("MODIFICATIONS", r.modified),
        ("ANNOTATIONS SÉCU CONSERVABLES", r.secu_kept),
        ("INCOHÉRENCES", r.inconsistencies),
        ("FUITES DE CONFIDENTIALITÉ", r.leaks),
    ]:
        print(f"== {title} : {len(items)}")
        for line in items:
            print("  " + line)
        print()
    print("RÉSULTAT :", "COHÉRENT" if r.ok else "À CORRIGER")


def main() -> int:
    ap = argparse.ArgumentParser(description="Diff structurel de deux modèles Capella")
    ap.add_argument("old", help="modèle itération i (éventuellement enrichi niveau n+1)")
    ap.add_argument("new", help="modèle itération i+1 (niveau n)")
    ap.add_argument("--json", help="écrit aussi le rapport dans ce fichier JSON")
    ap.add_argument("--xsd", action="store_true",
                    help="valide d'abord l'ancien contre le XSD n+1 et le nouveau contre le XSD n (lxml)")
    ap.add_argument("--merge", metavar="SORTIE",
                    help="produit aussi la version n+1 de l'itération i+1 (voir merge.py)")
    args = ap.parse_args()

    if args.xsd:
        from validate_xsd import validate
        errors = [(args.old, "n1", e) for e in validate(args.old, "n1")]
        errors += [(args.new, "n", e) for e in validate(args.new, "n")]
        print(f"== VALIDATION XSD : {len(errors)} erreur(s)")
        for path, level, e in errors:
            print(f"  ! niveau {level} {path} : {e}")
        print()
        if errors:
            print("RÉSULTAT : fichier refusé par son schéma, comparaison non lancée")
            return 1

    old, new = parse_model(args.old), parse_model(args.new)
    print(f"{len(old)} éléments dans l'ancien, {len(new)} dans le nouveau\n")
    report = diff_models(old, new)
    print_report(report, args.old, args.new)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(asdict(report), f, ensure_ascii=False, indent=2)
    if args.merge:
        from merge import merge, print_merge
        print()
        result = merge(args.old, args.new, args.merge)
        print_merge(result)
        return 0 if result.ok else 1
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
