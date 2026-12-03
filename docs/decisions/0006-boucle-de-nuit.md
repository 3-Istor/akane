# 0006. La boucle de nuit, seule exception à « pas d'IA dans l'appli »

Date : 2026-12-02

## Contexte

Brian veut qu'une IA prépare chaque nuit une séance personnalisée pour quelques apprenants, à partir de leurs statistiques. La décision 0003 exclut tout appel à un modèle depuis l'appli.

## Décision

Un agent hébergé par le CNP (Claude Haiku, effort bas, budget fixé par l'admin du projet) tourne à 00:20, hors de toute requête d'un apprenant. L'appli ne lui ouvre que trois outils MCP : la liste des apprenants choisis par un admin, un résumé chiffré de chacun, et l'enregistrement d'un plan validé strictement. L'appli n'appelle toujours aucun modèle : elle sert des outils et lit des plans enregistrés.

## Raison

Le choix d'un plan à partir de chiffres est un travail de tri qui gagne à être fait chaque nuit, sans coût pendant la séance ni dépendance au moment où l'apprenant l'ouvre. Les garde-fous gardent l'esprit de 0003 : rien d'écrit par l'IA n'est montré sans validation (ids et histoires existants, liste blanche de blocs, message nettoyé de 280 caractères), et l'apprenant peut tout arrêter.

## Conséquences

- 0003 reste vraie pour l'appli : aucune clé d'API, aucun appel à un modèle dans une requête.
- Règle de deux : l'agent reçoit des données privées agrégées et un seul outil d'écriture étroit, jamais de contenu non fiable (texte libre d'un utilisateur, web).
- Seuls les apprenants cochés par un admin et qui ne l'ont pas coupé au Labo sont concernés ; la fiche du Labo dit ce qui est envoyé et ce que ça coûte.
- Ajout du 3 décembre 2026 : l'agent tourne sur Claude Sonnet. Ses entrées et sorties sont gardées 90 jours avec la version de ses consignes (`night_traces`) pour mesurer si les plans aident ; l'agent ne réécrit jamais ses consignes, un changement passe par une pull request validée par un humain.
