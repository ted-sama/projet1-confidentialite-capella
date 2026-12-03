"""
Fusion automatique (phase 4) : produit la version n+1 de l'itération i+1.

    python3 merge.py <A : itération i, niveau n+1> <B : itération i+1, niveau n> <sortie>
    python3 capella_diff.py <A> <B> --merge <sortie>      # même chose, après le rapport de diff

Règles :
  F1  on part de B tel quel : les évolutions du niveau n sont reportées d'office ;
  F2  chaque annotation n+1 de A dont toutes les cibles existent dans B (R4) est réinjectée
      à l'identique (même id, même conteneur secu:SecurityPkg) ;
  F3  chaque attribut secu: de A est reposé sur l'élément de même id dans B s'il existe encore ;
  F4  les annotations R5 et les attributs R6 ne sont pas réinjectés : ils partent dans
      orphelins.json avec leurs cibles disparues, pour décision de l'expert sécurité ;
  F5  les éléments ajoutés (R1) sont listés : ils n'ont pas encore d'analyse sécu ;
  F6  aucune sortie si R7 ou R8 se déclenche, ou si A ou B est refusé par son XSD.

La sortie est vérifiée contre le XSD n+1. Dépendance : lxml (garde les xmlns de la racine Capella).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field

from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capella_diff import SECU_NS, Element, dangling_refs, diff_models, is_secu, local, parse_model
from validate_xsd import validate


@dataclass
class MergeResult:
    output: str | None = None                                  # None = fusion refusée (F6)
    refused: list[str] = field(default_factory=list)
    reinjected: list[str] = field(default_factory=list)        # F2
    attrs_restored: list[str] = field(default_factory=list)    # F3
    orphans: list[dict] = field(default_factory=list)          # F4
    to_analyse: list[str] = field(default_factory=list)        # F5

    @property
    def ok(self) -> bool:
        return self.output is not None


def _broken_targets(node: etree._Element, a_index: dict[str, Element],
                    b_index: dict[str, Element]) -> list[dict]:
    """Cibles d'une annotation absentes de B (une cible n+1 interne à A ne compte pas)."""
    broken = []
    for attr, value in node.attrib.items():
        if is_secu(attr) or not value.startswith("#"):
            continue
        for t in (v.lstrip("#") for v in value.split()):
            if t in b_index or (t in a_index and a_index[t].level == "n+1"):
                continue
            broken.append({"attribut": local(attr), "id": t,
                           "cible": a_index[t].label() if t in a_index else f"#{t}"})
    return broken


def _orphan(node: etree._Element, broken: list[dict]) -> dict:
    standalone = etree.fromstring(etree.tostring(node, with_tail=False))
    etree.cleanup_namespaces(standalone)
    return {"type": local(node.tag), "id": node.get("id"), "nom": node.get("name"),
            "cibles_disparues": broken,
            "xml": etree.tostring(standalone, encoding="unicode")}


def _filtered_copy(node: etree._Element, a_index: dict[str, Element],
                   b_index: dict[str, Element], res: MergeResult) -> etree._Element | None:
    """Copie à l'identique d'un sous-arbre secu: de A, sans ses annotations orphelines (F2, F4)."""
    broken = _broken_targets(node, a_index, b_index)
    if broken:
        res.orphans.append(_orphan(node, broken))
        return None
    copy = etree.Element(node.tag, attrib=dict(node.attrib), nsmap={"secu": SECU_NS})
    for child in node:
        if isinstance(child.tag, str):
            sub = _filtered_copy(child, a_index, b_index, res)
            if sub is not None:
                copy.append(sub)
    if node.get("id") in a_index and a_index[node.get("id")].refs:
        res.reinjected.append(f"= {a_index[node.get('id')].label()}")
    return copy


def _load_with_secu_prefix(path: str) -> tuple[bytes, etree._ElementTree]:
    """Charge B en déclarant secu: sur sa racine (sinon lxml écrirait ns0:xxx).
    Renvoie aussi le prologue d'origine (déclaration XML, commentaire Capella) pour le réécrire tel quel."""
    with open(path, "rb") as f:
        raw = f.read()
    start = re.search(rb"<(?![?!])", raw).start()
    prolog, body = raw[:start], raw[start:]
    if SECU_NS.encode() not in body[:body.index(b">")]:
        name_end = len(body.split(None, 1)[0])
        body = body[:name_end] + f' xmlns:secu="{SECU_NS}"'.encode() + body[name_end:]
    return prolog, etree.ElementTree(etree.fromstring(body))


def merge(a_path: str, b_path: str, out_path: str, orphans_path: str | None = None) -> MergeResult:
    res = MergeResult()

    # F6 : contrôles bloquants, avant d'écrire quoi que ce soit
    res.refused += [f"XSD n+1 {a_path} : {e}" for e in validate(a_path, "n1")]
    res.refused += [f"XSD n {b_path} : {e}" for e in validate(b_path, "n")]
    a_index, b_index = parse_model(a_path), parse_model(b_path)
    report = diff_models(a_index, b_index)
    res.refused += [f"R7 {m}" for m in dangling_refs(b_index)]
    res.refused += [f"R8 {m}" for m in report.leaks]
    if res.refused:
        return res

    res.to_analyse = report.added                                      # F5

    a_root = etree.parse(a_path).getroot()
    prolog, b_tree = _load_with_secu_prefix(b_path)                    # F1 : B tel quel
    b_root = b_tree.getroot()
    b_by_id = {e.get("id"): e for e in b_root.iter() if isinstance(e.tag, str) and e.get("id")}

    for node in a_root.iter():
        if not isinstance(node.tag, str) or is_secu(node.tag):
            continue
        node_id = node.get("id")
        target = b_root if node is a_root else b_by_id.get(node_id)
        gone = [{"id": node_id, "cible": a_index[node_id].label() if node_id in a_index else node_id}]

        # F3 / F4 (R6) : attributs secu: posés sur un élément de niveau n
        secu_attrs = {k: v for k, v in node.attrib.items() if is_secu(k)}
        if secu_attrs and target is not None:
            for k, v in secu_attrs.items():
                target.set(k, v)
            res.attrs_restored.append(f"= {a_index[node_id].label()} : "
                                      + ", ".join(f"{local(k)}={v}" for k, v in secu_attrs.items()))
        elif secu_attrs:
            res.orphans.append({"type": "attribut", "id": node_id, "nom": node.get("name"),
                                "attributs": {local(k): v for k, v in secu_attrs.items()},
                                "cibles_disparues": gone})

        # F2 / F4 (R5) : sous-arbres secu: rangés sous cet élément (en pratique le SecurityPkg racine)
        for child in node:
            if not isinstance(child.tag, str) or not is_secu(child.tag):
                continue
            if target is None:
                res.orphans.append(_orphan(child, gone))
                continue
            copy = _filtered_copy(child, a_index, b_index, res)
            if copy is not None:
                target.append(copy)

    _write(prolog, b_tree, out_path)
    errors = validate(out_path, "n1")
    if errors:
        os.remove(out_path)
        res.refused += [f"XSD n+1 de la sortie : {e}" for e in errors]
        return res
    res.output = out_path

    orphans_path = orphans_path or os.path.join(os.path.dirname(os.path.abspath(out_path)), "orphelins.json")
    with open(orphans_path, "w", encoding="utf-8") as f:
        json.dump(res.orphans, f, ensure_ascii=False, indent=2)
    return res


def _write(prolog: bytes, tree: etree._ElementTree, path: str) -> None:
    root = tree.getroot()
    etree.cleanup_namespaces(tree, keep_ns_prefixes=[p for p in root.nsmap if p])
    for i, child in enumerate(root):
        if isinstance(child.tag, str) and is_secu(child.tag):
            etree.indent(child, space="  ", level=1)
            if i > 0:
                root[i - 1].tail = "\n  "
            child.tail = "\n" if i == len(root) - 1 else "\n  "
    with open(path, "wb") as f:
        f.write(prolog + etree.tostring(root, encoding="UTF-8") + b"\n")


def print_merge(res: MergeResult) -> None:
    if not res.ok:
        print(f"== FUSION REFUSÉE : {len(res.refused)} motif(s)")
        for line in res.refused:
            print("  ! " + line)
        return
    for title, items in [
        ("ANNOTATIONS RÉINJECTÉES (F2)", res.reinjected),
        ("ATTRIBUTS SÉCU REPOSÉS (F3)", res.attrs_restored),
        ("ÉLÉMENTS SANS ANALYSE SÉCU (F5)", res.to_analyse),
    ]:
        print(f"== {title} : {len(items)}")
        for line in items:
            print("  " + line)
        print()
    print(f"== ORPHELINS (F4) : {len(res.orphans)}")
    for o in res.orphans:
        cibles = ", ".join(c["cible"] for c in o["cibles_disparues"])
        print(f"  ! {o['type']} {o['nom'] or ''} ({o['id']}) -> {cibles}")
    print(f"\nFUSION ÉCRITE : {res.output}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Fusion A (n+1, itération i) + B (n, itération i+1)")
    ap.add_argument("old", help="A : itération i enrichie (niveau n+1)")
    ap.add_argument("new", help="B : itération i+1 (niveau n)")
    ap.add_argument("output", help="fichier fusionné (niveau n+1)")
    ap.add_argument("--orphans", help="fichier des orphelins (défaut : orphelins.json à côté de la sortie)")
    args = ap.parse_args()
    res = merge(args.old, args.new, args.output, args.orphans)
    print_merge(res)
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
