# Planning du projet 1

Les dates suivent le Gantt (`gantt.png`). Elles reposent sur une hypothèse : rendu et soutenance la semaine du 11/01, vacances du 21/12 au 03/01. On les recale dès qu'on a le calendrier des cours.

| Phase | Semaine | Teddy | Ilias | Jalon |
|---|---|---|---|---|
| 0. Cadrage | 23/11 | Repo Git | Projet Overleaf (template LNCS) partagé | |
| 1. Spécification | 23/11 et 30/11 | Rédaction de la spec | État de l'art dans l'Overleaf | J1 : spec validée par le prof |
| 2. Démonstrateur v1 | 30/11 | Parser, comparateur, 14 scénarios de test | Relecture des règles R1 à R8 | J2 : `run_tests.py` à 14/14 |
| 3. XSD | 07/12 | Validation des fichiers en Python (lxml) | XSD niveau n et niveau n+1 | J3 : un fichier n qui contient du `secu:` est rejeté |
| 4. Fusion | 14/12 | Fusion automatique (règles F1 à F6) | Choix du traitement des annotations orphelines | J4 : démo de bout en bout v1, v2, v2 enrichie |
| 5. Sortie lisible | 21/12 | Rapport HTML | Choix du scénario de démo | J5 : démo présentable |
| 6. Évaluation | 28/12 et 04/01 | Mesures, tableau de résultats, limites | Évaluation des critères de la slide 31 | J6 : section résultats écrite |
| 7. Article | 30/11 au 04/01 | Mise en œuvre et résultats | Introduction, état de l'art, solution, conclusion | J7 : relecture croisée terminée |
| 8. Soutenance | 11/01 | Script de démo (`code/demo.sh`) et vidéo de secours | Slides | Rendu |

Un point d'avancement est prévu avec le prof à chaque cours.

## État au 03/12

- Spec rédigée, mail de validation prêt (`mail_prof_validation_spec.md`).
- Démonstrateur v1 prêt : 14/14 scénarios (J2).
- Schémas XSD des deux enclaves faits : 12/12 validations (J3).
- Article : sections 1 à 3 rédigées, section 4 avec les résultats du démonstrateur v1.
- Prochaine étape : fusion automatique (J4).
