# Runbook : la boucle de nuit

L'agent `akane-nuit` prépare chaque nuit à 00:20 (Europe/Paris) la séance des apprenants cochés par un admin. Il tourne sur le CNP, pas dans l'appli ; l'appli lui sert trois outils MCP et applique les plans. Conception : `docs/superpowers/specs/2026-12-02-boucle-de-nuit-design.md`. Décision : `docs/decisions/0006-boucle-de-nuit.md`.

## Ce qui est dans le dépôt

- `deploy/values-backend.yaml` : bloc `mcp:` (`enabled`, outils `list_learners`, `get_learner_digest`, `save_plan`, sans `port:` : le premier port du service, 8000). Le serveur les publie sous `akane__<outil>` (`TOOL_PREFIX` de `backend/app/mcp_server.py`) : la passerelle ne préfixe pas (`prefixMode: Never`) et n'autorise que les noms des droits de l'agent ; sans préfixe, l'agent n'a aucun outil et variables `MCP_ENABLED`, `MCP_WRITE_AZP` dans la liste `env:`.
- `deploy/values-akane-nuit.yaml` : l'agent (`agent:`), modèle d'agent `data-analyst`, isolation par défaut (gVisor), Claude Sonnet 5.5, effort bas, 11 étapes au plus, déclenché à 00:20, consigne en français avec sa version (« Version des consignes : … », passée à `save_plan`), sortie `run_summary`.
- Le backend démarre comme avant (`uvicorn app.main:app`, port 8000). Les outils sont montés dans l'appli FastAPI au chemin `/mcp` ; le nginx public ne transmet que `/api/*`, donc `/mcp` n'est pas joignable depuis un navigateur. Le jeton est vérifié quand même.

Les clés `mcp:` et `agent:` sont écrites d'après la documentation du CNP (seules les clés qu'elle nomme) : le schéma du chart n'est pas dans ce dépôt et il refuse toute clé inconnue. Si la vérification des valeurs (`deploy-values.yml`) les refuse, corriger d'après son message.

## À vérifier dans le CMP avant d'activer

Ces points ne se vérifient pas depuis le dépôt. Tant qu'ils ne sont pas confirmés, la boucle peut échouer, mais sans rien casser : un appel refusé n'écrit rien et l'appli reste comme avant.

| À vérifier | Où | Si ce n'est pas le cas |
| --- | --- | --- |
| Le client Keycloak de l'agent (`azp` de ses jetons) vaut `agent-akane-akane-nuit` (`agent-<projet>-<agent>`, vérifié le 2026-12-03) | page de l'agent `akane-nuit` | changer `MCP_WRITE_AZP` dans `deploy/values-backend.yaml` (pull request). Sinon `save_plan` répond « This client may not write plans ». |
| La passerelle IA envoie un jeton du realm `3istor` avec le claim `project` = `akane` (chaîne ou liste) | doc de la passerelle, ou un appel au chat de test | sans ce claim, tout appel répond 403 « Wrong project » : signaler à l'équipe plateforme (ne pas retirer la vérification). |
| La passerelle appelle `/mcp` sur le port 8000 du backend | onglet IA de l'appli `akane` (outils découverts : les trois `akane__*`) | si les outils n'apparaissent pas, voir les journaux (`/mcp` 404 : `MCP_ENABLED` n'est pas `true`). |
| Le modèle d'agent `data-analyst` existe et accepte un outil d'écriture de l'appli (`akane__save_plan`) | liste des modèles d'agent | prendre `assistant` et corriger `template:`. |
| `effort: low` est une valeur acceptée | formulaire de l'agent | prendre la valeur basse proposée. |

## Ce que Brian clique dans le CMP (une fois)

1. **Activer l'IA sur le projet** `akane` : projet `akane` › onglet IA › activer. Modèles autorisés : cocher seulement `claude-sonnet-5-5`.
2. **Budget** : budget quotidien du projet ou de l'agent à **200 000 tokens** (le plan en consomme 20 000 à 40 000 pour 5 apprenants ; la marge couvre les essais au chat de test).
3. **Créer l'agent** `akane-nuit` (application de type agent, valeurs `deploy/values-akane-nuit.yaml`) et lui accorder ses droits : modèle `claude-sonnet-5-5`, outils `akane__list_learners`, `akane__get_learner_digest`, `akane__save_plan`, et **rien d'autre** (pas de recherche web, pas d'autre outil). Modèle d'agent `data-analyst` (pas de modèle « scheduled » : c'est le déclencheur qui planifie), isolation par défaut.
4. **Le client de l'agent** : sur la page de l'agent, relever son client Keycloak (`azp` de ses jetons). S'il ne vaut pas `agent-akane-akane-nuit` (la valeur en prod), changer `MCP_WRITE_AZP` dans `deploy/values-backend.yaml` (pull request). Tant qu'il ne correspond pas, `save_plan` refuse tout : rien n'est écrit, rien ne casse.
5. **Cocher les apprenants** : dans l'appli, Labo › tableau de bord (admins) › « Séances préparées la nuit », interrupteur par apprenant. Personne n'est coché par défaut.

## Tester dans le chat de test de l'agent

Sur la page de l'agent, chat de test (de jour, le backend est éveillé) :

1. « Appelle list_learners. » Attendu : `{"day":"…","learners":[…]}` avec les seuls ids cochés. Le jour est celui d'aujourd'hui avant 18 h, de demain après.
2. « Donne le résumé de l'apprenant 1. » Attendu : un JSON compact (moins de 1 500 tokens) sans nom ni texte libre. Un id non coché répond « This learner is not chosen for a night plan ».
3. « Prépare son plan. » Attendu : `{"saved":true,…,"est_tokens":…}`. Avant 18 h, le plan est pour aujourd'hui : il apparaît tout de suite sur l'accueil de l'apprenant (carte « Kon a préparé ta séance »), tant que sa séance du jour n'est pas faite.
4. Essayer un refus : « Enregistre un plan avec l'item 999999. » Attendu : « Plan rejected: unknown item ids ».
5. Recommencer le même jour remplace le plan (un par apprenant et par jour).

**Ordre de déploiement.** Le backend de cette version accepte `prompt_version` et `model` dans `save_plan` ; l'ancien backend (`save_plan(user_id, plan)`) ignore des arguments qu'il ne connaît pas (le modèle d'arguments du SDK `mcp` 2.3.0 laisse passer les clés en trop, vérifié sur `main`) : le plan est enregistré, seule la version est perdue. Déployer quand même le backend (migration `0022` comprise) avant les consignes de l'agent, pour que les premiers plans versionnés soient tracés. Si l'agent part le premier, rien ne casse ; ses plans comptent comme version « inconnue » jusqu'au backend.

Dans le tableau de bord, chaque apprenant montre ses plans des 30 derniers jours, combien ont été suivis, l'estimation de tokens par nuit et la dernière justification. Chaque résumé servi et chaque plan enregistré laissent une trace (voir « Revue hebdomadaire des consignes ») ; un plan enregistré sans `prompt_version` est accepté, sa version est « inconnue ».

## Le carnet de Kon (consignes 2026-12-05.1)

Depuis la version 2026-12-05.1 des consignes, `save_plan` reçoit aussi `findings` : 1 à 3 constats, chacun un code de Mon bilan (`leech`, `confused`, `looked_up`, `sound_not_kanji`, `slow`, `golden`) sur des ids qui portent ce drapeau, ou `weak_family` avec une famille fragile. Le serveur vérifie chaque id, compte lui-même les chiffres montrés à l'apprenant et refuse le plan sinon (le message liste les ids valides) ; une phrase de constat ne contient aucun chiffre et aucun mot japonais qui ne soit pas un mot du constat. Un plan sans `findings` reste accepté. L'apprenant les lit dans « Le carnet de Kon » (`#/carnet`), répond « Ça ne me parle pas » (événement `night_finding_disagree`, dans l'export `feedback.disagree` et la colonne du tableau d'évaluation), et fait après sa séance « Le petit plus de Kon » (`#/carnet/plus`), une pratique sans note dont les réponses reviennent dans le résumé suivant (`extra`). Conception : `docs/superpowers/specs/2026-12-05-carnet-de-kon-design.md`.

**Ordre de déploiement.** Le CMP lit la déclaration de l'agent sur `main` (`declaration_source: main`) : les nouvelles consignes s'appliquent dès la fusion, alors que le backend ne change qu'à la release suivante. L'ancien backend refuse un plan avec `findings` (champ inconnu de `PlanIn`, strict) : les consignes disent alors à l'agent de renvoyer le même plan sans `findings`, rien ne se perd. Couper une release (migration `0029`, une colonne) le jour de la fusion, avant 00:20, pour que les constats soient enregistrés dès la nuit suivante. Rien à cliquer dans le CMP : vérifier seulement sur la page de l'agent que les consignes affichent « Version des consignes : 2026-12-05.1 ».

**Coût.** Les constats ajoutent environ 150 à 300 tokens de sortie par apprenant et quelques ids au résumé (`bilan.slow`, `bilan.golden`, `extra`) : l'estimation reste dans la fourchette de 3 000 à 4 000 tokens par apprenant et par nuit. Le carnet et le petit plus n'appellent aucune IA.

**Test au chat.** « Prépare son plan avec un constat leech sur l'item 999. » Attendu : « Plan rejected: finding 1 (leech): unknown item ids [999] » ; avec un id existant sans le drapeau : « … do not carry the flag leech in Mon bilan; items that do now: […] ».

## Suspendre

- **Tout arrêter** : page de l'agent › Suspendre. L'appli continue comme avant ; la carte disparaît le lendemain.
- **Un apprenant** : décocher dans le tableau de bord, ou l'apprenant coupe « La séance préparée la nuit » au Labo (il n'est alors plus jamais listé, et son résumé est refusé).
- **Couper les outils** : `MCP_ENABLED` à `"false"` dans `deploy/values-backend.yaml` (`/mcp` répond 404, l'API ne change pas), ou retirer le bloc `mcp:`.

## Coût attendu

Par apprenant et par nuit, environ 3 000 à 4 000 tokens (estimation de l'appli, enregistrée avec chaque plan). Le contexte de l'agent grandit avec le nombre d'apprenants : compter 20 000 à 40 000 tokens par nuit pour 5 apprenants, sur Claude Sonnet. Le vrai compte est dans le CMP (usage IA du projet). `maxSteps: 11` (3 + 2 par apprenant, 4 apprenants) : au-delà de 4 apprenants cochés, monter `maxSteps` (20 au plus, soit 8 apprenants).

## Revue hebdomadaire des consignes

L'agent ne réécrit jamais ses propres consignes : une amélioration passe par une pull request qu'un humain relit et fusionne. La revue s'appuie sur les traces que l'appli garde 90 jours (table `night_traces`) : pour chaque plan, le résumé exact servi à l'agent, le plan enregistré, la version des consignes (`prompt_version`), le modèle et l'estimation de tokens.

**1. Regarder le tableau.** Labo › tableau de bord (admins) › « Ce qui a suivi les plans de la nuit ». Par version des consignes : plans mesurés, part suivie, réussite des mots de focus à leur révision suivante face aux autres cartes révisées dans la même fenêtre (le jour du plan et les 3 suivants), lectures ratées des focus avant et après, histoire prévue lue. Chaque taux montre ses comptes ; « (peu de données) » sous 20. Les plans dont la fenêtre n'est pas finie sont en grisé et hors des totaux. API : `GET /api/admin/night/eval?since=AAAA-MM-JJ` (28 jours par défaut, 90 au plus).

**2. Exporter les traces.** Dans le même encadré, « Exporter les traces (28 jours, JSON) » ouvre `GET /api/admin/night/traces?since=AAAA-MM-JJ` dans le navigateur de l'admin (la connexion de l'entreprise suffit ; 7 jours par défaut, 90 au plus, 1 000 traces au plus, `truncated` le dit). L'enregistrer en fichier. Il n'y a que des ids d'apprenants, des chiffres, des ids d'items et le texte écrit par l'agent : jamais un nom ni un texte écrit par un apprenant. Le garder hors du dépôt.

**3. Comparer les versions.** Ouvrir une session Claude (Claude Code dans ce dépôt) avec le fichier exporté et lui demander de suivre `tools/night/review-prompt.md`. Il compare les versions, relit les plans un par un face à leur résumé (règles des consignes respectées ? choix ancrés dans les chiffres ?) et propose au plus quelques changements de consigne, chacun justifié par des chiffres, ou « ne rien changer ».

**4. Changer les consignes.** Le changement retenu va dans `deploy/values-akane-nuit.yaml`, dans une pull request qui monte aussi la ligne « Version des consignes : AAAA-MM-JJ.N » (le jour, puis un numéro dans le jour). L'agent passe cette version à `save_plan` (`prompt_version`) : sans elle, ses plans comptent comme version « inconnue ». La pull request cite les chiffres qui la justifient. Jamais d'outil en plus, ni de recherche web : la règle de deux ne change pas.

Prudence : ces chiffres ne mesurent pas l'effet d'un plan (pas de groupe sans plan pour comparer). Les mots de focus sont choisis parce qu'ils sont fragiles, donc ils réussissent souvent moins que les autres cartes ; ils sont aussi choisis juste après des erreurs, donc leurs lectures ratées baissent souvent d'elles-mêmes ensuite (retour vers la moyenne) : ni « focus contre autres » ni « avant → après » ne disent que le plan a aidé ou nui. Comparer surtout les versions entre elles. Avec quelques apprenants, une version n'a que quelques dizaines de cartes par semaine : ne changer qu'une chose à la fois, et laisser au moins une à deux semaines à une version avant de conclure.

## Si ça ne marche pas

- Pas de carte le matin : l'apprenant est-il coché et non retiré (Labo) ? `GET /api/night-plan` dit `selected`, `opted_out` et le plan du jour. Le plan est-il pour le bon jour (après 18 h, il vise le lendemain) ?
- L'agent dit « Missing token », « Invalid token » ou « Wrong project » : le jeton de la passerelle n'est pas du realm `3istor` ou n'a pas `project = akane` (`MCP_ISSUER`, `MCP_PROJECT`). Voir « À vérifier dans le CMP ».
- `/mcp` répond 404 : `MCP_ENABLED` n'est pas `true` dans la liste `env:` de `deploy/values-backend.yaml`.
- « This client may not write plans » : `MCP_WRITE_AZP` ne correspond pas au client de l'agent.
- L'agent tourne pendant que les pods dorment (01:00 à 06:00) : garder le déclenchement à 00:20.
