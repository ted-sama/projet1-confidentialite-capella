"""
Projet 1 - Parseur basique de modèles Capella (.capella = XML/XMI)

1 fichier  : liste les éléments du modèle par type
2 fichiers : compare deux itérations (éléments ajoutés, supprimés, références cassées)

    python3 parser_basique.py SmokeDetector_M1.capella
    python3 parser_basique.py SmokeDetector_M1.capella "SmokeDetector_M1''.capella"
"""

import sys
import xml.etree.ElementTree as ET
from collections import Counter

XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"


def parse(path):
    """Renvoie {id: {"type", "name", "refs"}} pour chaque élément qui a un id."""
    elements = {}
    for node in ET.parse(path).iter():
        node_id = node.get("id")
        if not node_id:
            continue
        refs = []
        for value in node.attrib.values():
            if value.startswith("#"):          # référence Capella vers un autre élément
                refs += [v.lstrip("#") for v in value.split()]
        elements[node_id] = {
            "type": node.get(XSI_TYPE, node.tag).split(":")[-1],
            "name": node.get("name", ""),
            "refs": refs,
        }
    return elements


def label(el, el_id):
    return f"{el['type']} '{el['name']}' ({el_id[:8]})"


def resume(path):
    model = parse(path)
    print(f"{path} : {len(model)} éléments")
    for t, n in Counter(e["type"] for e in model.values()).most_common(10):
        print(f"  {n:4}  {t}")


def compare(old_path, new_path):
    old, new = parse(old_path), parse(new_path)
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    broken = [(i, r) for i, e in new.items() for r in e["refs"] if r not in new]

    print(f"ancien : {old_path} ({len(old)} éléments)")
    print(f"nouveau: {new_path} ({len(new)} éléments)\n")
    print(f"AJOUTS : {len(added)}")
    for i in sorted(added):
        print("  +", label(new[i], i))
    print(f"\nSUPPRESSIONS : {len(removed)}")
    for i in sorted(removed):
        print("  -", label(old[i], i))
    print(f"\nRÉFÉRENCES CASSÉES : {len(broken)}")
    for i, r in broken:
        print("  !", label(new[i], i), "->", r[:8])


if __name__ == "__main__":
    if len(sys.argv) == 2:
        resume(sys.argv[1])
    elif len(sys.argv) == 3:
        compare(sys.argv[1], sys.argv[2])
    else:
        print(__doc__)
