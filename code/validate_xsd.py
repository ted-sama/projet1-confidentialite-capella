"""
Validation d'un modèle contre le schéma XSD de son enclave (niveau n ou n+1).

    python3 validate_xsd.py n  ../fichiers_test/SmokeDetector_M1.capella
    python3 validate_xsd.py n1 ../fichiers_test/custom/SmokeDetector_M1_secu.capella

Le schéma est choisi d'après la racine du fichier : modèle Capella ou mini-modèle.
Dépendance : lxml (pip install lxml).
"""

from __future__ import annotations

import os
import sys

from lxml import etree

SCHEMAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "schemas")
FAMILIES = {
    "http://www.polarsys.org/capella/core/modeller/7.0.0": "capella",
    "http://esiee-it.fr/recherche/mini/1.0": "mini",
}
_cache: dict[str, etree.XMLSchema] = {}


def schema_for(family: str, level: str) -> etree.XMLSchema:
    key = f"{family}_niveau_{level}"
    if key not in _cache:
        _cache[key] = etree.XMLSchema(etree.parse(os.path.join(SCHEMAS, key + ".xsd")))
    return _cache[key]


def validate(path: str, level: str) -> list[str]:
    """Renvoie la liste des erreurs (vide si le fichier est conforme au schéma du niveau)."""
    doc = etree.parse(path)
    ns = etree.QName(doc.getroot()).namespace
    family = FAMILIES.get(ns)
    if family is None:
        return [f"racine inconnue : {doc.getroot().tag}"]
    schema = schema_for(family, level)
    if schema.validate(doc):
        return []
    return [f"ligne {e.line} : {e.message}" for e in schema.error_log]


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("n", "n1"):
        print(__doc__)
        return 2
    level, status = sys.argv[1], 0
    for path in sys.argv[2:]:
        errors = validate(path, level)
        print(f"{'VALIDE  ' if not errors else 'INVALIDE'} niveau {level} : {path}")
        for e in errors:
            print("   ", e)
        status |= bool(errors)
    return status


if __name__ == "__main__":
    sys.exit(main())
