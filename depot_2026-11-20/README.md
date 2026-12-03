# Projet 1 : avancement au 20/11/2026

Binôme : Teddy Nsoki et Ilias.

## Contenu

- `gantt.png` : planning du projet en semaines (S1 à S8), une barre par phase, jalons en rouge (régénérable avec `gantt_simplifie.py`).
- `parser_basique.py` : premier parseur des modèles Capella.
- `fichiers_test/` : les trois modèles SmokeDetector fournis.

## Ce que fait le parseur

Il lit un fichier `.capella` (XML/XMI) et indexe chaque élément par son identifiant, avec son type, son nom et ses références vers d'autres éléments (attributs de la forme `#id`).

Avec un fichier, il résume le modèle par type d'élément. Avec deux fichiers, il compare les deux itérations et liste les éléments ajoutés, les éléments supprimés et les références qui pointent vers un élément absent.

```bash
python3 parser_basique.py fichiers_test/SmokeDetector_M1.capella
python3 parser_basique.py fichiers_test/SmokeDetector_M1.capella "fichiers_test/SmokeDetector_M1'.capella"
python3 parser_basique.py fichiers_test/SmokeDetector_M1.capella "fichiers_test/SmokeDetector_M1''.capella"
```

Il faut seulement Python 3, sans aucune bibliothèque à installer.

## Résultats sur les fichiers fournis

| Comparaison | Ajouts | Suppressions | Références cassées |
|---|---|---|---|
| M1 et M1' | 2 (fonction physique "Test" et son allocation) | 0 | 0 |
| M1 et M1'' | 0 | 16 (FunctionalChain 2 et ses liens) | 0 |

## Prochaine étape

Ajouter la notion de niveau de confidentialité : distinguer les éléments de niveau n des annotations de sécurité de niveau n+1, puis signaler une annotation qui vise un élément supprimé.
