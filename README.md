# Projet 1 : confidentialité des modèles Capella (parser XML)

Binôme : Teddy Nsoki (modèle, parser) et Ilias Frej (sécurité, état de l'art).
Encadrant : Michel Bourdellès, cours d'initiation à la recherche, ESIEE-IT ING5.

L'outil compare deux itérations d'un modèle Capella réparties sur deux enclaves. Il signale ce qu'il faut reporter du niveau n vers le niveau n+1, les annotations de sécurité devenues orphelines et les fuites d'information vers le niveau n.

## Contenu du dossier

| Dossier | Contenu |
|---|---|
| `cours/` | CM1, CM2 (sujet, slides 22 à 34), CM3 (livrables) ; supports du prof, gardés en local et non versionnés |
| `fichiers_test/` | Les 3 modèles SmokeDetector fournis par le prof |
| `fichiers_test/custom/` | Nos 14 fichiers de test, générés par `code/generate_custom_tests.py` |
| `code/` | Le parser (`capella_diff.py`), la validation XSD (`validate_xsd.py`), les tests, la démo, le générateur de Gantt |
| `schemas/` | Les schémas XSD des deux enclaves (niveau n et niveau n+1) |
| `article/` | L'article au format LNCS, à importer dans Overleaf (voir `article/README.md`) |
| `gestion_projet/` | Gantt (Excalidraw et PNG), planning, mail de validation de la spec |
| `notes/` | Photo du tableau |

Spécification (document partagé) : https://claude.ai/artifact/YXVjU32ipV3Ct544wdBsse

## Lancer le démonstrateur

Il faut Python 3.9 ou plus récent. Il n'y a aucune dépendance à installer.

```bash
bash code/demo.sh                 # démo commentée en 4 étapes (pour la soutenance)
python3 code/run_tests.py         # 14 comparaisons + 12 validations XSD + 12 fusions, tout doit être OK
python3 code/capella_diff.py <ancien> <nouveau> [--json rapport.json] [--merge sortie]
python3 code/merge.py <A> <B> <sortie>   # fusion seule
python3 code/evaluation.py        # mesures de la section 4 de l'article (environ 40 s, demande lxml)
```

Le code retour vaut 0 si les deux modèles sont cohérents et 1 en cas d'incohérence ou de fuite. Avec `--merge`, il vaut 0 si la fusion a été écrite et 1 si elle a été refusée.

## Convention de niveau

Un élément ou un attribut placé dans l'espace de noms `http://esiee-it.fr/recherche/secu/1.0` (préfixe `secu:`) est de niveau n+1. Tout le reste est de niveau n.

- `secu:SecurityIncident` vise un scénario par l'attribut `occursAs="#id"`.
- `secu:Asset` vise un élément de niveau n par l'attribut `considers="#id"`.
- `secu:assetConfidential="true"` se pose directement sur un élément de niveau n.
- Les annotations sont rangées dans un `secu:SecurityPkg`.

## Schémas XSD (dossier `schemas/`)

Chaque enclave a son schéma. La différence entre les deux niveaux tient en une ligne : le schéma n+1 importe `secu.xsd`, le schéma n non.

| Fichier | Rôle |
|---|---|
| `secu.xsd` | extensions de sécurité : `SecurityPkg`, `SecurityIncident` (occursAs obligatoire), `Asset` (considers obligatoire), attribut `assetConfidential` (booléen) |
| `mini_base.xsd` | métamodèle de la slide 28 : objectif, scénario, fonction, échange, donnée |
| `mini_niveau_n.xsd`, `mini_niveau_n1.xsd` | schémas des deux enclaves pour le mini-modèle |
| `capella_base.xsd` | enveloppe d'un fichier Capella 7.0 : le contenu Capella est accepté tel quel, seul le paquet `secu:` est contrôlé |
| `capella_niveau_n.xsd`, `capella_niveau_n1.xsd` | schémas des deux enclaves pour Capella |

Les emplacements prévus pour la sécurité sont des jokers `strict` sur l'espace de noms `secu:`. Une balise `secu:` n'y est acceptée que si sa déclaration existe, donc seulement quand `secu.xsd` est importé. Le fichier de niveau n qui contient du `secu:` est refusé (no write down), et une annotation mal formée est refusée au niveau n+1.

Limite : le schéma ne contrôle pas l'intérieur du contenu Capella. Un attribut `secu:` caché sur un élément Capella profond passe le XSD, et c'est la règle R8 du comparateur qui le détecte.

```bash
pip install lxml                                    # uniquement pour la validation XSD
python3 code/validate_xsd.py n  fichiers_test/SmokeDetector_M1.capella
python3 code/validate_xsd.py n1 fichiers_test/custom/SmokeDetector_M1_secu.capella
python3 code/capella_diff.py --xsd <ancien> <nouveau>   # valide, puis compare
```

## Règles de détection

| Règle | Ce qu'elle repère | Bloquante |
|---|---|---|
| R1 | élément de niveau n ajouté, à reporter en n+1 | non |
| R2 | élément de niveau n supprimé | non |
| R3 | élément renommé, déplacé, retypé ou dont les références changent | non |
| R4 | annotation n+1 dont toutes les cibles existent encore | non |
| R5 | annotation n+1 qui vise un élément supprimé | oui |
| R6 | élément marqué confidentiel qui a été supprimé | oui |
| R7 | référence vers un identifiant qui n'existe pas | oui |
| R8 | information n+1 trouvée dans un fichier de niveau n (fuite) | oui |

## Fusion automatique (`code/merge.py`)

La fusion prend A (itération i, niveau n+1) et B (itération i+1, niveau n) et produit la version n+1 de l'itération i+1. Elle demande `lxml`.

| Règle | Ce qu'elle fait |
|---|---|
| F1 | part de B tel quel : les évolutions du niveau n sont reportées d'office |
| F2 | réinjecte à l'identique (même id, même `secu:SecurityPkg`) chaque annotation dont toutes les cibles existent dans B (R4) |
| F3 | repose chaque attribut `secu:` de A sur l'élément de même id dans B s'il existe encore |
| F4 | écarte les annotations orphelines (R5) et les attributs d'éléments supprimés (R6), et les écrit dans `orphelins.json` avec leurs cibles disparues et leur XML d'origine |
| F5 | liste les éléments ajoutés (R1), qui n'ont pas encore d'analyse de sécurité |
| F6 | ne produit aucun fichier si R7 ou R8 se déclenche, ou si A ou B est refusé par son XSD |

Le fichier produit est validé contre le XSD n+1, et les tests vérifient que diff(fusion(A, B), B) ne donne aucun ajout, suppression ni modification de niveau n. Les annotations sont replacées là où elles étaient dans A : dans le `secu:SecurityPkg` racine pour SmokeDetector, directement sous la racine pour le mini-modèle.

```bash
python3 code/merge.py fichiers_test/custom/SmokeDetector_M1_secu.capella "fichiers_test/SmokeDetector_M1''.capella" /tmp/M1pp_secu.capella
# 2 annotations réinjectées (secu-inc-2, secu-asset-1), Smoke Alert reste confidentiel,
# secu-inc-1 part dans /tmp/orphelins.json (sa FunctionalChain 2 a disparu)
```

## Fichiers de test perso

| Fichier | Différence avec la base |
|---|---|
| `mini_v1_n.xml` | mini-modèle de la slide 29 : objectif, 2 scénarios, 2 fonctions, 1 échange, 1 donnée |
| `mini_v1_n1_secu.xml` | le même, avec 2 incidents de sécurité et la donnée `d1` marquée confidentielle |
| `mini_v1_n1_secu_invalide.xml` | le même, mais un incident sans `occursAs` (refusé par le XSD n+1) |
| `mini_v2_n_ajout.xml` | un échange et une donnée en plus |
| `mini_v2_n_suppr_scenario.xml` | le scénario `sc2` (visé par l'incident `fe2`) supprimé |
| `mini_v2_n_suppr_donnee_confidentielle.xml` | l'échange `ie1` et la donnée confidentielle `d1` supprimés |
| `mini_v2_n_renomme.xml` | la donnée `d1` renommée |
| `mini_v2_n_ref_cassee.xml` | `ie1` pointe vers `#d9`, qui n'existe pas |
| `mini_v2_n_fuite.xml` | contient un incident de sécurité alors que c'est un fichier de niveau n |
| `SmokeDetector_M1_secu.capella` | M1 enrichi au niveau n+1 : incidents sur FC1 et FC2, actif sur Light Alert, Smoke Alert confidentiel |
| `SmokeDetector_M1_renomme.capella` | deux renommages |
| `SmokeDetector_M1_suppr_echange.capella` | l'échange Light Alert supprimé à la main, sans nettoyer les liens |
| `SmokeDetector_M1_mixte.capella` | Detect CO ajoutée, FunctionalChain 1 supprimée, SwichOn renommée en SwitchOn |
| `SmokeDetector_M1_fuite.capella` | M1 qui contient les annotations de sécurité |

Les fichiers `Projet_ModelChecking_PropertyComputation.pdf` et `fichier_f_ref.xml` (UPPAAL) appartiennent à un autre sujet (intégrité, model checking) et ne sont pas utilisés ici.
