"""
Campagne de tests : chaque scénario = (ancien, nouveau, résultat attendu).
    python3 run_tests.py
Sert aussi de tableau de résultats pour la partie "Mise en œuvre et résultats" de l'article.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from capella_diff import parse_model, diff_models

HERE = os.path.dirname(os.path.abspath(__file__))
PROF = os.path.join(HERE, "..", "fichiers_test")
CUSTOM = os.path.join(PROF, "custom")

# (nom, ancien, nouveau, attendu) ; attendu = nb d'éléments par catégorie (None = on ne vérifie pas)
SCENARIOS = [
    # --- Mini-modèle (exemple simple, slide 29) ---
    ("mini : aucune évolution", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v1_n.xml",
     dict(added=0, removed=0, modified=0, inconsistencies=0, leaks=0)),
    ("mini : ajout échange + donnée", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_ajout.xml",
     dict(added=2, removed=0, inconsistencies=0, leaks=0)),
    ("mini : scénario supprimé (visé par fe2)", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_suppr_scenario.xml",
     dict(removed=1, inconsistencies=1, leaks=0)),
    ("mini : donnée confidentielle supprimée", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_suppr_donnee_confidentielle.xml",
     dict(removed=2, inconsistencies=1, leaks=0)),
    ("mini : renommage", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_renomme.xml",
     dict(modified=1, inconsistencies=0, leaks=0)),
    ("mini : référence cassée", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_ref_cassee.xml",
     dict(modified=1, inconsistencies=1, leaks=0)),
    ("mini : fuite n+1 dans fichier n", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_fuite.xml",
     dict(leaks=1)),
    # --- Fichiers du prof, comparés au M1 enrichi sécu ---
    ("prof : M1_secu -> M1 (rien ne change)", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1.capella",
     dict(added=0, removed=0, modified=0, inconsistencies=0, leaks=0)),
    ("prof : M1_secu -> M1' (ajout fonction Test)", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1'.capella",
     dict(added=2, removed=0, inconsistencies=0, leaks=0)),
    ("prof : M1_secu -> M1'' (FunctionalChain 2 supprimée)", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1''.capella",
     dict(added=0, removed=16, inconsistencies=1, leaks=0)),
    # --- Variantes perso de SmokeDetector ---
    ("custom : renommages", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{CUSTOM}/SmokeDetector_M1_renomme.capella",
     dict(modified=2, inconsistencies=0, leaks=0)),
    ("custom : échange supprimé à la main", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{CUSTOM}/SmokeDetector_M1_suppr_echange.capella",
     dict(inconsistencies=None, leaks=0)),
    ("custom : mixte (ajout + suppr + renommage)", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{CUSTOM}/SmokeDetector_M1_mixte.capella",
     dict(added=1, modified=1, inconsistencies=None, leaks=0)),
    ("custom : fuite", f"{PROF}/SmokeDetector_M1.capella", f"{CUSTOM}/SmokeDetector_M1_fuite.capella",
     dict(leaks=5)),   # 3 annotations + 1 SecurityPkg + 1 attribut assetConfidential
]


def main() -> int:
    failures = 0
    print(f"{'Scénario':52} {'+':>3} {'-':>3} {'~':>3} {'incoh':>5} {'fuite':>5}  statut")
    for name, old, new, expected in SCENARIOS:
        r = diff_models(parse_model(old), parse_model(new))
        got = dict(added=len(r.added), removed=len(r.removed), modified=len(r.modified),
                   inconsistencies=len(r.inconsistencies), leaks=len(r.leaks))
        bad = [k for k, v in expected.items() if v is not None and got[k] != v]
        if any(k == "inconsistencies" and v is None for k, v in expected.items()) and got["inconsistencies"] == 0:
            bad.append("inconsistencies")   # None = on attend "au moins une"
        failures += bool(bad)
        status = "OK" if not bad else f"ÉCHEC {bad}"
        print(f"{name:52} {got['added']:>3} {got['removed']:>3} {got['modified']:>3} "
              f"{got['inconsistencies']:>5} {got['leaks']:>5}  {status}")
    print(f"\n{len(SCENARIOS) - failures}/{len(SCENARIOS)} scénarios de comparaison conformes")
    xsd_failures = run_xsd_tests()
    merge_failures = run_merge_tests()
    return 1 if (failures or xsd_failures or merge_failures) else 0


# Validation XSD : (fichier, niveau du schéma, valide attendu ?)
XSD_CASES = [
    (f"{CUSTOM}/mini_v1_n.xml", "n", True),
    (f"{CUSTOM}/mini_v2_n_ajout.xml", "n", True),
    (f"{CUSTOM}/mini_v1_n1_secu.xml", "n", False),          # info n+1 dans l'enclave n
    (f"{CUSTOM}/mini_v2_n_fuite.xml", "n", False),
    (f"{CUSTOM}/mini_v1_n1_secu.xml", "n1", True),
    (f"{CUSTOM}/mini_v1_n1_secu_invalide.xml", "n1", False),  # incident sans occursAs
    (f"{PROF}/SmokeDetector_M1.capella", "n", True),
    (f"{PROF}/SmokeDetector_M1'.capella", "n", True),
    (f"{PROF}/SmokeDetector_M1''.capella", "n", True),
    (f"{CUSTOM}/SmokeDetector_M1_secu.capella", "n", False),
    (f"{CUSTOM}/SmokeDetector_M1_secu.capella", "n1", True),
    (f"{CUSTOM}/SmokeDetector_M1_fuite.capella", "n", False),
]


def run_xsd_tests() -> int:
    try:
        from validate_xsd import validate
    except ImportError:
        print("\nValidation XSD non testée : lxml absent (pip install lxml)")
        return 0
    failures = 0
    print(f"\n{'Fichier':48} {'XSD':>4} {'attendu':>9} {'obtenu':>9}  statut")
    for path, level, expected in XSD_CASES:
        got = not validate(path, level)
        failures += got != expected
        word = lambda ok: "valide" if ok else "refusé"
        print(f"{os.path.basename(path):48} {level:>4} {word(expected):>9} {word(got):>9}  "
              f"{'OK' if got == expected else 'ÉCHEC'}")
    print(f"\n{len(XSD_CASES) - failures}/{len(XSD_CASES)} validations XSD conformes")
    return failures


# Fusion (phase 4) : (nom, A, B, attendu). attendu = None si la fusion doit être refusée (F6),
# sinon (annotations réinjectées, attributs reposés, ids orphelins, éléments sans analyse sécu).
MERGE_CASES = [
    ("mini : aucune évolution", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v1_n.xml", (2, 1, [], 0)),
    ("mini : ajout", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_ajout.xml", (2, 1, [], 2)),
    ("mini : scénario supprimé", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_suppr_scenario.xml", (1, 1, ["fe2"], 0)),
    ("mini : donnée confidentielle supprimée", f"{CUSTOM}/mini_v1_n1_secu.xml",
     f"{CUSTOM}/mini_v2_n_suppr_donnee_confidentielle.xml", (2, 0, ["d1"], 0)),
    ("mini : référence cassée (R7)", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_ref_cassee.xml", None),
    ("mini : fuite (R8)", f"{CUSTOM}/mini_v1_n1_secu.xml", f"{CUSTOM}/mini_v2_n_fuite.xml", None),
    ("prof : M1_secu + M1", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1.capella", (3, 1, [], 0)),
    ("prof : M1_secu + M1'", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1'.capella", (3, 1, [], 2)),
    ("prof : M1_secu + M1''", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{PROF}/SmokeDetector_M1''.capella",
     (2, 1, ["secu-inc-1"], 0)),
    ("custom : M1_secu + renommages", f"{CUSTOM}/SmokeDetector_M1_secu.capella",
     f"{CUSTOM}/SmokeDetector_M1_renomme.capella", (3, 1, [], 0)),
    ("custom : M1_secu + mixte (R7)", f"{CUSTOM}/SmokeDetector_M1_secu.capella", f"{CUSTOM}/SmokeDetector_M1_mixte.capella", None),
    ("custom : M1 + fuite (R8)", f"{PROF}/SmokeDetector_M1.capella", f"{CUSTOM}/SmokeDetector_M1_fuite.capella", None),
]


def run_merge_tests() -> int:
    """Vérifie aussi la propriété diff(fusion(A, B), B) = 0 ajout, 0 suppression, 0 modification."""
    try:
        from merge import merge
    except ImportError:
        print("\nFusion non testée : lxml absent (pip install lxml)")
        return 0
    failures = 0
    print(f"\n{'Fusion':42} {'réinj':>5} {'attr':>4} {'orph':>4} {'R1':>3} {'diff(F,B)':>9}  statut")
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, a, b, expected) in enumerate(MERGE_CASES):
            out = os.path.join(tmp, f"fusion_{i}.xml")
            res = merge(a, b, out, os.path.join(tmp, f"orphelins_{i}.json"))
            if not res.ok:
                good = expected is None
                print(f"{name:42} {'refusée':>27}  {'OK' if good else 'ÉCHEC ' + res.refused[0][:40]}")
                failures += not good
                continue
            got = (len(res.reinjected), len(res.attrs_restored), sorted(o["id"] for o in res.orphans), len(res.to_analyse))
            d = diff_models(parse_model(out), parse_model(b))
            prop = (len(d.added), len(d.removed), len(d.modified))
            good = got == expected and prop == (0, 0, 0)
            failures += not good
            print(f"{name:42} {got[0]:>5} {got[1]:>4} {len(got[2]):>4} {got[3]:>3} {'%d/%d/%d' % prop:>9}  "
                  f"{'OK' if good else f'ÉCHEC attendu {expected}'}")
    print(f"\n{len(MERGE_CASES) - failures}/{len(MERGE_CASES)} fusions conformes")
    return failures


if __name__ == "__main__":
    sys.exit(main())
