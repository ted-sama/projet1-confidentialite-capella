# CLAUDE.md : projet 1, initiation à la recherche (ESIEE-IT ING5)

Contexte de reprise pour Claude Code. À lire en entier avant de toucher au code.

## Le projet en bref

Binôme Teddy Nsoki (modèle, code) et Ilias Frej (sécurité, état de l'art). Encadrant : Michel Bourdellès.
Sujet : "parser XML" du CM2 (slides 22 à 34, dans `cours/`). Dans un projet MBSE sous Capella, deux enclaves de confidentialité :

- niveau n : les ingénieurs système modifient le modèle fonctionnel ;
- niveau n+1 : les experts sécurité reçoivent ce modèle en lecture seule et l'enrichissent d'annotations de sécurité.

Bell-LaPadula entre les deux : no read up, no write down. Les modèles ne circulent que de n vers n+1. La conception est itérative, donc il faut (1) reporter automatiquement les évolutions du niveau n dans le modèle n+1 et (2) détecter les incohérences entre deux itérations (annotation sécu qui vise un élément supprimé, fuite d'info n+1 dans un fichier n).

Article de référence du prof : Bourdellès, El Hachem, Sadou, "Ensuring Requirements Confidentiality during System Design Modelling", SAC 2024.

## Conventions à respecter

- **Niveau d'un élément** : tout élément ou attribut dans l'espace de noms `http://esiee-it.fr/recherche/secu/1.0` (préfixe `secu:`) est de niveau n+1. Tout le reste est de niveau n. Pas d'étiquetage manuel.
  - `secu:SecurityIncident` (attribut `occursAs="#id"`, vers un scénario / FunctionalChain)
  - `secu:Asset` (attribut `considers="#id"`)
  - attribut `secu:assetConfidential="true"` posé sur un élément de niveau n
  - annotations rangées dans un `secu:SecurityPkg` à la racine
- **Appariement** des éléments par leur `id` (UUID Capella). Les références Capella sont des attributs dont la valeur commence par `#`.
- **Langue** : code commenté en français, textes en français.
- **Textes destinés au prof ou à l'article** : style naturel, sans tics d'IA. Pas de tirets longs (— ou –), pas de gras décoratif, pas de formules creuses. Teddy demande que tout texte écrit passe par le skill humanizer s'il est disponible.
- Le parser principal ne dépend que de la bibliothèque standard Python (3.9+). Seule la validation XSD demande `lxml`.

## Arborescence

| Chemin | Contenu |
|---|---|
| `code/capella_diff.py` | parser + comparateur, règles R1 à R8, option `--xsd`, option `--json` |
| `code/validate_xsd.py` | validation d'un fichier contre le XSD de son niveau (lxml) |
| `code/run_tests.py` | campagne de tests : 14 comparaisons + 12 validations XSD |
| `code/generate_custom_tests.py` | régénère `fichiers_test/custom/` à partir de `SmokeDetector_M1.capella` |
| `code/demo.sh` | démo commentée pour la soutenance |
| `code/gantt.py` | Gantt détaillé (Excalidraw + PNG) dans `gestion_projet/` |
| `schemas/` | XSD : `secu.xsd`, `mini_base.xsd`, `capella_base.xsd`, et les wrappers `*_niveau_n.xsd` / `*_niveau_n1.xsd` |
| `fichiers_test/` | 3 modèles du prof (SmokeDetector M1, M1', M1'') |
| `fichiers_test/custom/` | 14 fichiers à nous : mini-modèle (slide 29) et variantes de SmokeDetector |
| `article/` | article LNCS (`main.tex`, `refs.bib`), à importer dans Overleaf avec le template Springer LNCS |
| `gestion_projet/` | `PLANNING.md`, Gantt, mail de validation de la spec |
| `depot_2026-11-20/` | dépôt d'avancement rendu le 20/11 (Gantt simplifié S1 à S8 + `parser_basique.py`) : ne plus modifier |
| `cours/` | CM1, CM2 (le sujet), CM3 (les livrables) |

Spécification complète (doc partagé claude.ai) : https://claude.ai/artifact/YXVjU32ipV3Ct544wdBsse

## Commandes

```bash
python3 code/run_tests.py                     # doit afficher 14/14 et 12/12
bash code/demo.sh                             # démo interactive
python3 code/capella_diff.py --xsd fichiers_test/custom/SmokeDetector_M1_secu.capella "fichiers_test/SmokeDetector_M1''.capella"
python3 code/validate_xsd.py n fichiers_test/custom/SmokeDetector_M1_fuite.capella
python3 code/generate_custom_tests.py         # après toute modif du générateur
```

Après chaque changement : relancer `run_tests.py`. Un test qui casse veut dire un vrai problème, ne pas ajuster les valeurs attendues sans comprendre pourquoi.

## Règles de comparaison (déjà implémentées)

A = itération i enrichie (n+1), B = itération i+1 (niveau n).

| Règle | Condition | Bloquante |
|---|---|---|
| R1 ajout | id dans B_n, pas dans A_n (à reporter en n+1) | non |
| R2 suppression | id dans A_n, pas dans B_n | non |
| R3 modification | même id, nom, type, parent ou références différents | non |
| R4 conservable | annotation n+1 de A dont toutes les cibles existent dans B | non |
| R5 orpheline | annotation n+1 de A dont une cible a disparu de B | oui |
| R6 actif supprimé | élément de A_n marqué `assetConfidential` absent de B | oui |
| R7 référence pendante | référence de B vers un id absent de B | oui |
| R8 fuite | B contient un élément ou attribut `secu:` | oui |

## Schémas XSD (phase 3, faite)

Astuce centrale : les emplacements sécu du schéma de base sont des jokers `xs:any` / `xs:anyAttribute` en `processContents="strict"` sur l'espace `secu:`. Le wrapper n+1 importe `secu.xsd`, le wrapper n non. Donc un fichier n avec du `secu:` est refusé, et une annotation mal formée est refusée en n+1.
Limite assumée : pour Capella, le contenu EMF est accepté en `skip` (on ne redécrit pas tout le métamodèle). Un attribut `secu:` caché profond dans le contenu Capella passe le XSD. C'est R8 qui le rattrape. À présenter comme une complémentarité XSD + Python.

## Avancement (au 03/12/2026)

| Phase | État |
|---|---|
| 0. Cadrage (Git, Overleaf, Gantt) | fait localement ; repo GitHub pas encore créé (voir "À faire tout de suite") |
| 1. Spécification + état de l'art | spec rédigée ; mail de validation prêt (`gestion_projet/mail_prof_validation_spec.md`), envoi à confirmer avec Teddy |
| 2. Démonstrateur v1 (J2) | fait : 14/14 |
| 3. XSD (J3) | fait : 12/12 |
| **4. Fusion automatique (J4)** | **prochaine étape** |
| 5. Rapport HTML / interface | à faire |
| 6. Évaluation | à faire |
| 7. Article | sections 1 à 3 rédigées, section 4 avec les résultats v1 ; à compléter (XSD, fusion, conclusion) |
| 8. Soutenance | `demo.sh` prêt ; slides à faire |

Le Gantt part d'une hypothèse : rendu la semaine du 11/01. Les vraies dates ne sont pas confirmées.

## Prochaine étape : phase 4, fusion automatique

Ajouter `--merge <sortie>` à `capella_diff.py` (ou un module `merge.py`). Règles déjà spécifiées :

1. F1 : partir de B tel quel (les évolutions du niveau n sont donc reportées d'office).
2. F2 : réinjecter dans un `secu:SecurityPkg` à la racine chaque annotation R4 (conservable), à l'identique, même id.
3. F3 : reposer chaque attribut `secu:` de A sur l'élément de même id dans B s'il existe encore.
4. F4 : ne pas réinjecter les annotations R5 ni les attributs R6 ; les écrire dans `orphelins.json` avec leur cible disparue.
5. F5 : lister dans le rapport les éléments ajoutés (R1), qui n'ont pas encore d'analyse sécu.
6. F6 : refuser la fusion (aucun fichier produit) si R7 ou R8 se déclenche, ou si un fichier est refusé par son XSD.

Propriété à tester : diff(fusion(A, B), B) = 0 ajout, 0 suppression, 0 modification de niveau n ; la fusion doit passer le XSD n+1.
Cas de démo attendu : fusion de `M1_secu` avec `M1''` → 2 annotations réinjectées (secu-inc-2, secu-asset-1) + attribut sur Smoke Alert, 1 orphelin (secu-inc-1).
Attention à l'écriture : préserver les déclarations `xmlns` de la racine Capella (ElementTree les supprime si elles ne servent qu'aux valeurs `xsi:type` ; voir `save()` dans `generate_custom_tests.py` qui recolle la balise racine d'origine). lxml les garde, c'est plus simple pour la fusion.
Ensuite : mettre à jour `run_tests.py`, le README, la section 3.3 et 4 de l'article.

## À faire tout de suite

- [ ] Supprimer `.git/stale/` (fichiers temporaires de Git laissés par une session précédente).
- [ ] Créer le repo GitHub privé et pousser :
  `gh repo create projet1-confidentialite-capella --private --source=. --remote=origin --push`
- [ ] Inviter Ilias (demander son pseudo GitHub à Teddy) :
  `gh api -X PUT repos/ted-sama/projet1-confidentialite-capella/collaborators/<PSEUDO> -f permission=push`
- [ ] Vérifier avec Teddy si le prof a répondu au mail (convention `secu:`, XSD à écrire par nous, date de rendu, format du Gantt).
