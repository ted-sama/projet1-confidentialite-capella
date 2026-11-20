Objet : Projet 1 (parser XML) : spécification à valider, binôme Teddy Nsoki / Ilias

Bonjour Monsieur Bourdellès,

Nous vous envoyons la spécification de notre projet 1 (cohérence et confidentialité de modèles Capella entre enclaves) pour validation :
https://claude.ai/artifact/YXVjU32ipV3Ct544wdBsse

En résumé, l'outil compare le modèle de l'itération i enrichi au niveau n+1 avec le nouveau modèle de l'itération i+1 produit au niveau n. Il apparie les éléments par leur identifiant et classe chaque écart selon huit règles (ajout, suppression, modification, annotation conservable, annotation orpheline, actif confidentiel supprimé, référence pendante, fuite). Il reconstruira ensuite la version n+1 de l'itération suivante.

Un premier démonstrateur tourne déjà en Python. Sur SmokeDetector et sur nos propres fichiers de test, les 14 scénarios donnent le résultat attendu. Par exemple, avec M1'' l'outil signale qu'un incident de sécurité visait la FunctionalChain 2, qui a été supprimée.

Nous avons quatre questions avant d'aller plus loin :

1. Aucun fichier de niveau n+1 n'est fourni. Nous en avons créé un à partir de M1, en marquant les informations de sécurité avec un espace de noms XML dédié (préfixe secu:). Cette convention vous convient-elle ?
2. Les fichiers XSD de chaque enclave sont-ils à écrire par nous, sur un sous-ensemble du métamodèle (objectif, scénario, fonction, échange, donnée, plus les extensions sécurité) ?
3. Quelle est la date de rendu de l'article, et quel format attendez-vous pour la soutenance (durée, démonstration en direct) ?
4. Le Gantt doit-il figurer dans l'article ou être rendu à part ?

Merci d'avance pour votre retour.

Bien cordialement,
Teddy Nsoki et Ilias
