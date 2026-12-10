"""
Évaluation chiffrée pour l'article (section 4).

    python3 evaluation.py
  1. fuites : une information secu: injectée tour à tour dans chaque élément de M1 ;
  2. suppressions : chaque élément de M1 supprimé tour à tour, puis diff et fusion ;
  3. temps d'exécution selon la taille du modèle.
Dépendance : lxml.
"""

from __future__ import annotations

import contextlib
import io
import os
import platform
import re
import statistics
import sys
import tempfile
import time

from lxml import etree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capella_diff import SECU_NS, diff_models, is_secu, parse_model
from merge import merge
from validate_xsd import validate

FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fichiers_test")
M1 = os.path.join(FILES, "SmokeDetector_M1.capella")
M1_SECOND = os.path.join(FILES, "SmokeDetector_M1''.capella")
M1_SECU = os.path.join(FILES, "custom", "SmokeDetector_M1_secu.capella")
CONFIDENTIAL = f"{{{SECU_NS}}}assetConfidential"
ASSET = f"{{{SECU_NS}}}Asset"

# Élément visé -> ce qui doit devenir orphelin s'il disparaît (M1_secu).
EXPECTED_ORPHANS = {
    "8b19b471-aee9-4e1a-89e1-2084105e1a4e": "secu-inc-1",
    "10a0ff2d-1eb6-4f7c-81da-f2ae4b40a91f": "secu-inc-2",
    "e1310d5b-0746-44ed-80af-2de75570ff57": "secu-asset-1",
    "1ab3f763-a18a-44f1-9926-58f10083bbd5": "1ab3f763-a18a-44f1-9926-58f10083bbd5",
}


def elements(tree: etree._ElementTree) -> list[etree._Element]:
    return [e for e in tree.iter() if isinstance(e.tag, str)]


def without_secu(path: str) -> bytes:
    """Forme canonique d'un modèle privé de tout son contenu secu: (blancs d'indentation ignorés)."""
    root = etree.parse(path, etree.XMLParser(remove_blank_text=True)).getroot()
    for e in [e for e in root.iter() if isinstance(e.tag, str)]:
        if is_secu(e.tag):
            e.getparent().remove(e)
            continue
        for a in [a for a in e.attrib if is_secu(a)]:
            del e.attrib[a]
    etree.cleanup_namespaces(root)
    return etree.tostring(root, method="c14n")


def evaluate_leaks(tmp: str) -> bool:
    base, tree, path = parse_model(M1), etree.parse(M1), os.path.join(tmp, "fuite.capella")
    nodes, complete = elements(tree), True
    print(f"1. Fuites injectées dans {len(nodes)} emplacements")
    for kind in ("attribut", "élément avec id", "élément sans id"):
        r8 = xsd = 0
        for e in nodes:
            if kind == "attribut":
                e.set(CONFIDENTIAL, "true")
            else:
                child = etree.SubElement(e, ASSET, considers="#x")
                if kind == "élément avec id":
                    child.set("id", "fuite")
            tree.write(path)
            r8 += bool(diff_models(base, parse_model(path)).leaks)
            xsd += bool(validate(path, "n"))
            if kind == "attribut":
                del e.attrib[CONFIDENTIAL]
            else:
                e.remove(child)
        complete &= r8 == len(nodes)
        print(f"   {kind:16} R8 {r8}/{len(nodes)}   XSD n seul {xsd}/{len(nodes)}")
    return complete


def evaluate_deletions(tmp: str) -> bool:
    a = parse_model(M1_SECU)
    path, out, orphans = (os.path.join(tmp, f) for f in ("b.capella", "f.capella", "o.json"))
    ids = [e.get("id") for e in elements(etree.parse(M1))][1:]
    hit = exact = refused = merged = faithful = 0
    for node_id in ids:
        tree = etree.parse(M1)
        node = next(e for e in tree.iter() if isinstance(e.tag, str) and e.get("id") == node_id)
        gone = {e.get("id") for e in node.iter() if isinstance(e.tag, str)}
        node.getparent().remove(node)
        tree.write(path)
        expected = {o for target, o in EXPECTED_ORPHANS.items() if target in gone}
        report = diff_models(a, parse_model(path))
        found = {o for o in EXPECTED_ORPHANS.values()
                 if any(f"({o[:8] if len(o) == 36 else o})" in m.split(" : ")[0] and "introuvable" not in m
                        for m in report.inconsistencies)}
        hit += bool(expected)
        exact += found == expected
        res = merge(M1_SECU, path, out, orphans)
        if not res.ok:
            refused += 1
            continue
        merged += 1
        faithful += without_secu(out) == without_secu(path) and {o["id"] for o in res.orphans} == expected
    print(f"2. Suppression de chacun des {len(ids)} éléments")
    print(f"   {hit} suppressions touchent une annotation ; signalement exact dans {exact}/{len(ids)} cas")
    print(f"   fusion refusée (R7) {refused}, produite {merged}, dont fidèle à B {faithful}")
    return exact == len(ids) and faithful == merged


def scaled(src: str, factor: int, dst: str) -> None:
    """Recopie le contenu du modèle `factor` fois, avec des identifiants distincts par copie."""
    with open(src, encoding="utf-8") as f:
        text = f.read()
    start = re.search(r"<(?![?!])", text).start()
    open_end, close = text.index(">", start) + 1, text.rindex("</")
    body = text[open_end:close]
    ident = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|secu-(?:pkg|(?:inc|asset)-\d+)")
    copies = "".join(ident.sub(lambda m: f"{m.group()}-{k}" if k else m.group(), body) for k in range(factor))
    with open(dst, "w", encoding="utf-8") as f:
        f.write(text[:open_end] + copies + text[close:])


def median_ms(fn, runs: int) -> float:
    times = []
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t) * 1000)
    return statistics.median(times)


def evaluate_time(tmp: str, runs: int = 11) -> None:
    a, b, out, orphans = (os.path.join(tmp, f) for f in ("A.capella", "B.capella", "F.capella", "O.json"))
    print(f"3. Temps médian sur {runs} exécutions (Python {platform.python_version()})")
    print(f"   {'éléments':>9} {'comparaison':>12} {'fusion':>9}")
    for factor in (1, 5, 10, 50, 100):
        scaled(M1_SECU, factor, a)
        scaled(M1_SECOND, factor, b)
        res = merge(a, b, out, orphans)
        assert res.ok and len(res.orphans) == factor, res.refused[:2]
        diff = median_ms(lambda: diff_models(parse_model(a), parse_model(b)), runs)
        fusion = median_ms(lambda: merge(a, b, out, orphans), runs)
        print(f"   {len(parse_model(a)):>9} {diff:>9.1f} ms {fusion:>6.1f} ms")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()):
        ok = evaluate_leaks(tmp)
        ok &= evaluate_deletions(tmp)
        evaluate_time(tmp)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
