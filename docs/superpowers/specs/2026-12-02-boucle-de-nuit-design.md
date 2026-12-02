# La boucle de nuit : une séance préparée par Kon, pour les seuls apprenants choisis

2 décembre 2026. Demande de Brian : un travail d'IA qui tourne la nuit, lit les statistiques de chaque apprenant et prépare une séance personnalisée pour le lendemain, seulement pour les apprenants qu'un admin choisit, économe en tokens, ancré dans les vraies données et dans des mécanismes éprouvés. C'est la seule exception à « pas d'IA à l'exécution » (décision 0006, qui précise 0003) : l'IA ne tourne jamais pendant une requête d'un apprenant.

## 1. Qui fait quoi

- **Un agent hébergé du CNP** (`deploy/values-akane-nuit.yaml`, modèle d'agent `data-analyst`, isolation par défaut), Claude Haiku 5.5, effort bas, déclenché à 00:20 Europe/Paris (les pods dorment de 01:00 à 06:00). Il ne voit que trois outils de l'appli, rien d'autre : ni recherche web, ni outil qui rend un texte écrit par un utilisateur.
- **L'appli sert ces outils en MCP** (SDK officiel `mcp==2.3.0`, HTTP « streamable », sans état, réponses JSON), montés dans l'appli FastAPI au chemin `/mcp`, sur le port de l'API (8000) et dans le même processus : le conteneur démarre comme avant (`uvicorn app.main:app`). Le bloc `mcp:` ne donne pas de `port:` (par défaut, le premier port du service, 8000). Le nginx public ne transmet que `/api/*` : `/mcp` n'est pas joignable depuis un navigateur. Le gestionnaire de sessions MCP vit dans le `lifespan` de l'API (un neuf à chaque démarrage). `/health`, `/metrics` et les autres routes ne changent pas. Avec `MCP_ENABLED=false` (défaut local), `/mcp` répond 404.
- **L'appli applique le plan** : carte « Kon a préparé ta séance » sur l'accueil, cartes de focus en tête de séance, liens vers les écrans existants. Sans plan ou interrupteur éteint, rien ne change.

## 2. Choix et retrait

- `users.ai_plan` (booléen, faux par défaut) : l'admin coche « Séance préparée la nuit » pour un apprenant dans le tableau de bord du Labo (`GET /api/admin/night`, `PUT /api/admin/night/{user_id}`).
- L'apprenant garde la main : l'interrupteur `night_plan` du Labo (fiche « En test ») l'arrête. Un apprenant choisi voit dans son profil une note discrète : un plan est préparé pour lui la nuit, à partir de ses seules statistiques, avec un lien vers la fiche.
- `list_learners` ne rend que les apprenants choisis **et** non retirés. Le résumé et l'enregistrement d'un plan refusent tout autre apprenant.

## 3. Les trois outils

| Outil | Lecture/écriture | Rend |
| --- | --- | --- |
| `list_learners` | lecture | `{"day", "learners": [ids]}` |
| `get_learner_digest(user_id)` | lecture | résumé chiffré, JSON compact, moins de 1 500 tokens |
| `save_plan(user_id, plan)` | écriture | le plan enregistré, ou une erreur de validation |

**Contrôle de l'appelant.** Seule la passerelle appelle, mais chaque requête porte un jeton Keycloak vérifié quand même : signature (JWKS du realm), émetteur `https://auth.3istor.com/realms/3istor`, expiration, claim `project` = `akane` (`MCP_PROJECT`). Pour `save_plan`, `azp` doit valoir le client de l'agent (`MCP_WRITE_AZP`) ; vide, aucune écriture n'est acceptée. Sans jeton valide, la couche HTTP répond 401 (403 pour un autre projet) avant le MCP ; la lecture des clés du realm se fait hors de la boucle d'événements de l'API.

**Le résumé** (fenêtre de 14 jours, ids d'items du contenu seulement) : rétention par type de carte, charge due demain avec les 12 cartes les plus fragiles, confusions fréquentes (id, jp, lecture, ce qui a été tapé, seulement si ce sont des kana de 12 caractères au plus), contrastes faibles du dojo, section JLPT la plus faible, histoires lues et 3 suivantes, mots proches de « retenus », 5 mots nouveaux candidats, usage par nom d'événement (liste blanche), interrupteurs utiles, dernier plan et s'il a été suivi. Jamais : nom, pseudo, message de la place, idée, carnet de bord, nom de fonction envoyé par le client, texte libre tapé.

**Le plan** (Pydantic en mode strict, sans conversion de types, champs inconnus refusés) :
- `focus_item_ids` : 8 au plus, sans doublon, chacun une carte de l'apprenant ou un mot du contenu (`kind = word`) qu'il n'a pas encore.
- `story_slug` : une histoire existante, facultatif.
- `blocks` : 1 à 4, ordonnés, dans la liste blanche `focus_reviews`, `kon_learns`, `dojo_contrast:<contraste>`, `jlpt_drill:<vocab|grammar|reading>`, `story:<slug>`.
- `message_fr`, `message_en` : 280 caractères au plus, texte simple ; balises HTML et adresses web retirées, tiret long remplacé, espaces resserrés. Trop long ou vide après nettoyage : refusé.
- `rationale` : une ligne de 200 caractères au plus, pour l'admin seulement.
- Idempotent : un plan par apprenant et par jour (`night_plans`, unique `user_id, day`) ; un second appel le remplace. Le jour visé est le jour de Paris en cours avant 18 h, le lendemain après.

## 4. Mécanismes, pas d'invention

L'agent ne choisit que parmi ce qu'Akane fait déjà et dont la preuve est dans le Labo : la répétition espacée (FSRS ; les cartes de focus dues passent en tête, une carte non due n'est jamais révisée en avance), les confusions travaillées (pièges, Nakata et Suzuki 2018), Kon apprend aussi (effet protégé), le dojo de l'oreille (paires minimales), l'entraînement JLPT par section, une histoire au niveau. Les mots nouveaux en focus passent devant dans le quota du jour, sans le dépasser.

## 5. Suivi

Événements en liste blanche : `night_plan_seen` (la carte vue sur l'accueil), `night_plan_block` (un bloc ouvert, `props.block`), `night_plan_start` (côté serveur, la séance démarrée le jour du plan). Le résumé de la nuit suivante dit : vu, blocs ouverts, focus révisés sur le total, séance faite, et « suivi » (séance faite et au moins la moitié des focus révisés).

## 6. Coût

Estimation par plan enregistrée (`night_plans.est_tokens`) : trois fois (résumé + plan), car l'agent renvoie tout son contexte à chaque étape et un résumé reste dans le contexte des étapes suivantes, plus 1 500 tokens de part fixe (consigne et schémas des outils renvoyés à chaque étape). Visible par apprenant dans le tableau de bord, et le total des apprenants cochés. Ordre de grandeur : 3 000 à 4 000 tokens par apprenant et par nuit ; le contexte grandit avec le nombre d'apprenants, donc pour 5 apprenants compter 20 000 à 40 000 tokens par nuit, loin du budget suggéré de 200 000 par jour. Le vrai compte est celui de la passerelle (CMP, usage IA du projet).

## 7. Migration

0016, additive : colonne `users.ai_plan` (défaut faux côté serveur) et table `night_plans`. `down_revision = "0014"` pour l'instant ; si le lot 0015 arrive avant, rechaîner sur 0015 à la fusion.

## 8. Non vérifiable ici

Le schéma du chart (dépôt `infra-templates`) n'est pas dans ce dépôt : les clés `mcp:` et `agent:` sont écrites d'après les extraits de la documentation du CNP. Seules les clés citées par la documentation sont utilisées (`mcp:` enabled et tools ; `agent:` template, description, model, effort, maxSteps, trigger, tools, instructions, output). À confirmer dans le CMP : le client de l'agent (`azp`), que la passerelle envoie bien le claim `project`, qu'elle appelle `/mcp` sur le port 8000, et que le modèle `data-analyst` accepte l'outil d'écriture `save_plan` (sinon `assistant`).
