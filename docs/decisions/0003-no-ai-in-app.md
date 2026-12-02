# 0003. Pas d'appel à une IA depuis l'appli

Date : 2026-11-30

## Contexte

Générer des histoires ou des corrections à la demande avec un modèle ferait payer des crédits API à chaque usage, et rendrait l'appli dépendante d'un service externe.

## Décision

L'appli en production n'appelle aucun modèle d'IA. Le contenu est préparé hors ligne par des sessions Claude, sur l'abonnement du propriétaire, puis relu et versionné dans le dépôt (voir 0002).

## Raison

Éviter des crédits API et une dépendance au moment où Brian fait sa session du matin. Le contenu relu à l'avance est aussi plus fiable qu'un texte généré à la volée.

## Conséquences

- Pas de clé d'API dans la configuration de l'appli.
- Les histoires adaptées à la file de révision (voir la feuille de route) seront produites par un script hors ligne avec un vérificateur, pas par l'appli.
- Les lectures du contenu sont contrôlées hors ligne contre JMdict (`scripts/check_readings.py`).
- Exception unique, hors de toute requête : la boucle de nuit (voir 0006).
