"""
Génère nos fichiers de test perso à partir de SmokeDetector_M1.capella (fichier du prof)
+ un mini-modèle "jouet" reprenant l'exemple de la slide 29 du CM2.

    python3 generate_custom_tests.py
Écrit dans ../fichiers_test/custom/
"""

from __future__ import annotations

import copy
import os
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "fichiers_test", "SmokeDetector_M1.capella")
OUT = os.path.join(HERE, "..", "fichiers_test", "custom")

XSI = "http://www.w3.org/2001/XMLSchema-instance"
SECU = "http://esiee-it.fr/recherche/secu/1.0"
FA = "org.polarsys.capella.core.data.fa"
PA = "org.polarsys.capella.core.data.pa"

# ids utiles de SmokeDetector_M1 (couche physique)
FC1 = "10a0ff2d-1eb6-4f7c-81da-f2ae4b40a91f"          # FunctionalChain 1
FC2 = "8b19b471-aee9-4e1a-89e1-2084105e1a4e"          # FunctionalChain 2 (supprimée dans M1'')
LIGHT_ALERT = "e1310d5b-0746-44ed-80af-2de75570ff57"  # FunctionalExchange 'Light Alert'
SMOKE_ALERT = "1ab3f763-a18a-44f1-9926-58f10083bbd5"  # FunctionalExchange 'Smoke Alert'
SEND_LIGHT = "2ee0962f-9c14-46b1-9458-2d738473e7dd"   # PhysicalFunction 'Send Light Signal'
SWICH_ON = "b1ff0489-d80a-44df-9a89-13e5a15fed74"     # PhysicalFunction 'SwichOn'
ROOT_PF = "38751a64-20de-442f-b630-1706a857f64e"      # Root Physical Function


# ---------------------------------------------------------------- outils XML

def register_namespaces(path: str) -> None:
    """Garde les préfixes d'origine (xmi:, xsi:, org.polarsys...) à la réécriture."""
    for _, (prefix, uri) in ET.iterparse(path, events=["start-ns"]):
        ET.register_namespace(prefix, uri)
    ET.register_namespace("secu", SECU)


def load() -> ET.ElementTree:
    return ET.parse(SRC)


def find(tree: ET.ElementTree, el_id: str) -> ET.Element:
    for e in tree.iter():
        if e.get("id") == el_id:
            return e
    raise KeyError(el_id)


def remove(tree: ET.ElementTree, el_id: str) -> None:
    parents = {c: p for p in tree.iter() for c in p}
    e = find(tree, el_id)
    parents[e].remove(e)


def original_root_tag() -> str:
    """Balise racine d'origine : ElementTree supprime les xmlns non utilisés dans les noms de balises,
    or Capella en a besoin pour les valeurs xsi:type (ex : 'libraries:ModelInformation')."""
    with open(SRC, encoding="utf-8") as f:
        txt = f.read()
    start = txt.index("<org.polarsys")
    return txt[start:txt.index(">", start) + 1]


def save(tree: ET.ElementTree, name: str) -> None:
    os.makedirs(OUT, exist_ok=True)
    ET.indent(tree, space="  ")
    xml = ET.tostring(tree.getroot(), encoding="unicode")
    root_tag = original_root_tag()
    if f'xmlns:secu="{SECU}"' in xml:
        root_tag = root_tag.replace(' xmlns:xmi=', f' xmlns:secu="{SECU}" xmlns:xmi=', 1)
    xml = root_tag + xml[xml.index(">") + 1:]
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n\n<!--Capella_Version_7.0.0-->\n' + xml + "\n")
    print("  écrit :", name)


def add_secu(tree: ET.ElementTree) -> None:
    """Enrichissement niveau n+1 (ce que ferait l'équipe sécu) - cf. slide 29."""
    root = tree.getroot()
    pkg = ET.SubElement(root, f"{{{SECU}}}SecurityPkg", id="secu-pkg", name="Security Analysis")
    ET.SubElement(pkg, f"{{{SECU}}}SecurityIncident", id="secu-inc-1",
                  name="Alerte lumineuse falsifiée", occursAs=f"#{FC2}")
    ET.SubElement(pkg, f"{{{SECU}}}SecurityIncident", id="secu-inc-2",
                  name="Coupure d'alimentation", occursAs=f"#{FC1}")
    ET.SubElement(pkg, f"{{{SECU}}}Asset", id="secu-asset-1",
                  name="Signal d'alerte lumineux", considers=f"#{LIGHT_ALERT}")
    # attribut confidentiel posé directement sur un élément de niveau n
    find(tree, SMOKE_ALERT).set(f"{{{SECU}}}assetConfidential", "true")


# ---------------------------------------------------------------- SmokeDetector

def smokedetector() -> None:
    register_namespaces(SRC)

    t = load(); add_secu(t)
    save(t, "SmokeDetector_M1_secu.capella")

    t = load()
    find(t, SEND_LIGHT).set("name", "Send Visual Signal")
    find(t, LIGHT_ALERT).set("name", "Visual Alert")
    save(t, "SmokeDetector_M1_renomme.capella")

    t = load(); remove(t, LIGHT_ALERT)   # suppression "à la main", sans nettoyer les liens
    save(t, "SmokeDetector_M1_suppr_echange.capella")

    t = load()
    root_pf = find(t, ROOT_PF)
    ET.SubElement(root_pf, "ownedFunctions", {f"{{{XSI}}}type": f"{PA}:PhysicalFunction",
                                              "id": "custom-pf-detect-co", "name": "Detect CO"})
    find(t, SWICH_ON).set("name", "SwitchOn")
    remove(t, FC1)
    save(t, "SmokeDetector_M1_mixte.capella")

    t = load(); add_secu(t)              # le niveau n contient de la sécu = fuite
    save(t, "SmokeDetector_M1_fuite.capella")


# ---------------------------------------------------------------- Mini-modèle (slide 29)

MINI_HEADER = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               f'<mini:Model xmlns:mini="http://esiee-it.fr/recherche/mini/1.0" '
               f'xmlns:xsi="{XSI}" xmlns:secu="{SECU}" id="model" name="Mini SmokeDetector">\n')
MINI_FOOTER = "</mini:Model>\n"

MINI_BASE = {
    "os1": '<ownedElements xsi:type="mini:OperationalObjective" id="os1" name="Protéger les occupants" describedBy="#sc1 #sc2"/>',
    "sc1": '<ownedElements xsi:type="mini:Scenario" id="sc1" name="Détection fumée" involves="#af1" describes="#ie1"/>',
    "sc2": '<ownedElements xsi:type="mini:Scenario" id="sc2" name="Alerte occupants" involves="#af2"/>',
    "af1": '<ownedElements xsi:type="mini:ActivityFunction" id="af1" name="Capter fumée"/>',
    "af2": '<ownedElements xsi:type="mini:ActivityFunction" id="af2" name="Émettre alarme"/>',
    "ie1": '<ownedElements xsi:type="mini:InteractionExchange" id="ie1" name="Signal fumée" carries="#d1"/>',
    "d1":  '<ownedElements xsi:type="mini:Data" id="d1" name="Niveau de fumée"/>',
}
MINI_SECU = [
    '<secu:SecurityIncident id="fe1" name="Capteur leurré" occursAs="#sc1"/>',
    '<secu:SecurityIncident id="fe2" name="Alarme désactivée" occursAs="#sc2"/>',
]


def mini_write(name: str, elements: dict[str, str], extra: list[str] | None = None) -> None:
    body = "".join(f"  {v}\n" for v in elements.values()) + "".join(f"  {x}\n" for x in (extra or []))
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(MINI_HEADER + body + MINI_FOOTER)
    print("  écrit :", name)


def mini() -> None:
    os.makedirs(OUT, exist_ok=True)
    mini_write("mini_v1_n.xml", MINI_BASE)

    secu = dict(MINI_BASE)
    secu["d1"] = '<ownedElements xsi:type="mini:Data" id="d1" name="Niveau de fumée" secu:assetConfidential="true"/>'
    mini_write("mini_v1_n1_secu.xml", secu, MINI_SECU)
    # annotation n+1 mal formée (incident sans occursAs) : doit être refusée par le XSD n+1
    mini_write("mini_v1_n1_secu_invalide.xml", secu,
               [MINI_SECU[0].replace(' occursAs="#sc1"', ''), MINI_SECU[1]])

    v = dict(MINI_BASE)
    v["ie2"] = '<ownedElements xsi:type="mini:InteractionExchange" id="ie2" name="Signal sonore" carries="#d2"/>'
    v["d2"] = '<ownedElements xsi:type="mini:Data" id="d2" name="Intensité alarme"/>'
    mini_write("mini_v2_n_ajout.xml", v)

    v = dict(MINI_BASE); del v["sc2"]
    v["os1"] = v["os1"].replace(' #sc2', '')
    mini_write("mini_v2_n_suppr_scenario.xml", v)

    v = dict(MINI_BASE); del v["ie1"], v["d1"]
    v["sc1"] = v["sc1"].replace(' describes="#ie1"', '')
    mini_write("mini_v2_n_suppr_donnee_confidentielle.xml", v)

    v = dict(MINI_BASE); v["d1"] = v["d1"].replace("Niveau de fumée", "Taux de particules")
    mini_write("mini_v2_n_renomme.xml", v)

    v = dict(MINI_BASE); v["ie1"] = v["ie1"].replace("#d1", "#d9")
    mini_write("mini_v2_n_ref_cassee.xml", v)

    mini_write("mini_v2_n_fuite.xml", MINI_BASE, MINI_SECU[:1])


if __name__ == "__main__":
    print("SmokeDetector :"); smokedetector()
    print("Mini-modèle :"); mini()
