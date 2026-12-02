# Runbook : la boucle de nuit

L'agent `akane-nuit` prépare chaque nuit à 00:20 (Europe/Paris) la séance des apprenants cochés par un admin. Il tourne sur le CNP, pas dans l'appli ; l'appli lui sert trois outils MCP et applique les plans. Conception : `docs/superpowers/specs/2026-12-02-boucle-de-nuit-design.md`. Décision : `docs/decisions/0006-boucle-de-nuit.md`.

## Ce qui est dans le dépôt

- `deploy/values-backend.yaml` : bloc `mcp:` (port 8001, outils `list_learners`, `get_learner_digest`, `save_plan`) et variables `MCP_ENABLED`, `MCP_PORT`, `MCP_WRITE_AZP`.
- `deploy/values-akane-nuit.yaml` : l'agent (`agent:`), Claude Haiku 5.5, effort bas, 11 étapes au plus, déclenché à 00:20, consigne en français, sortie `run_summary`.
- Le backend démarre avec `python -m app.serve` : l'API sur 8000, le serveur MCP sur 8001 (jamais derrière le nginx public).

Les clés `mcp:` et `agent:` sont écrites d'après la documentation du CNP : le schéma du chart n'est pas dans ce dépôt. Si la vérification des valeurs (`deploy-values.yml`) les refuse, corriger d'après son message.

## Ce que Brian clique dans le CMP (une fois)

1. **Activer l'IA sur le projet** `akane` : projet `akane` › onglet IA › activer. Modèles autorisés : cocher seulement `claude-haiku-5-5`.
2. **Budget** : budget quotidien du projet ou de l'agent à **200 000 tokens** (le plan en consomme 20 000 à 40 000 pour 5 apprenants ; la marge couvre les essais au chat de test).
3. **Créer l'agent** `akane-nuit` (application de type agent, valeurs `deploy/values-akane-nuit.yaml`) et lui accorder ses droits : modèle `claude-haiku-5-5`, outils `akane__list_learners`, `akane__get_learner_digest`, `akane__save_plan`, et **rien d'autre** (pas de recherche web, pas d'autre outil). Si le modèle de l'agent (`template`) ou l'isolation proposés diffèrent de `scheduled` et `strict`, garder ceux du CMP et corriger le fichier.
4. **Le client de l'agent** : sur la page de l'agent, relever son client Keycloak (`azp` de ses jetons). S'il ne vaut pas `agent-akane-nuit`, changer `MCP_WRITE_AZP` dans `deploy/values-backend.yaml` (pull request). Tant qu'il ne correspond pas, `save_plan` refuse tout : rien n'est écrit, rien ne casse.
5. **Cocher les apprenants** : dans l'appli, Labo › tableau de bord (admins) › « Séances préparées la nuit », interrupteur par apprenant. Personne n'est coché par défaut.

## Tester dans le chat de test de l'agent

Sur la page de l'agent, chat de test (de jour, le backend est éveillé) :

1. « Appelle list_learners. » Attendu : `{"day":"…","learners":[…]}` avec les seuls ids cochés. Le jour est celui d'aujourd'hui avant 18 h, de demain après.
2. « Donne le résumé de l'apprenant 1. » Attendu : un JSON compact (moins de 1 500 tokens) sans nom ni texte libre. Un id non coché répond « This learner is not chosen for a night plan ».
3. « Prépare son plan. » Attendu : `{"saved":true,…,"est_tokens":…}`. Avant 18 h, le plan est pour aujourd'hui : il apparaît tout de suite sur l'accueil de l'apprenant (carte « Kon a préparé ta séance »), tant que sa séance du jour n'est pas faite.
4. Essayer un refus : « Enregistre un plan avec l'item 999999. » Attendu : « Plan rejected: unknown item ids ».
5. Recommencer le même jour remplace le plan (un par apprenant et par jour).

Dans le tableau de bord, chaque apprenant montre ses plans des 30 derniers jours, combien ont été suivis, l'estimation de tokens par nuit et la dernière justification.

## Suspendre

- **Tout arrêter** : page de l'agent › Suspendre. L'appli continue comme avant ; la carte disparaît le lendemain.
- **Un apprenant** : décocher dans le tableau de bord, ou l'apprenant coupe « La séance préparée la nuit » au Labo (il n'est alors plus jamais listé, et son résumé est refusé).
- **Couper les outils** : `MCP_ENABLED: "false"` dans `deploy/values-backend.yaml` (le serveur MCP ne démarre plus), ou retirer le bloc `mcp:`.

## Coût attendu

Par apprenant et par nuit, environ 3 000 à 4 000 tokens (estimation de l'appli, enregistrée avec chaque plan). Le contexte de l'agent grandit avec le nombre d'apprenants : compter 20 000 à 40 000 tokens par nuit pour 5 apprenants, sur Claude Haiku. Le vrai compte est dans le CMP (usage IA du projet). `maxSteps: 11` (3 + 2 par apprenant, 4 apprenants) : au-delà de 4 apprenants cochés, monter `maxSteps` (20 au plus, soit 8 apprenants).

## Si ça ne marche pas

- Pas de carte le matin : l'apprenant est-il coché et non retiré (Labo) ? `GET /api/night-plan` dit `selected`, `opted_out` et le plan du jour. Le plan est-il pour le bon jour (après 18 h, il vise le lendemain) ?
- L'agent dit « Missing token », « Invalid token » ou « Wrong project » : le jeton de la passerelle n'est pas du realm `3istor` ou n'a pas `project = akane` (`MCP_ISSUER`, `MCP_PROJECT`).
- « This client may not write plans » : `MCP_WRITE_AZP` ne correspond pas au client de l'agent.
- L'agent tourne pendant que les pods dorment (01:00 à 06:00) : garder le déclenchement à 00:20.
