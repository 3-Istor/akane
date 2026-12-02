# Le village, la place, la boîte à idées et les stickers : choix de construction

Sections 3 à 6 de `2026-12-01-village-design.md` (les sections 1 et 2, profils et succès, sont en service depuis v0.5.0). Cette note dit ce qui a été décidé en construisant.

## Navigation

- **L'onglet Profil devient l'onglet Village (村).** La barre garde 5 onglets lisibles à 390 px : Accueil, Histoires, Progrès, Village, Labo.
- Le profil n'est pas perdu : c'est ta fiche dans le village. La page Village s'ouvre sur « Toi » (ton avatar, ton pseudo, « Modifier mon profil »), l'avatar de l'accueil mène toujours à `#/profil`, et `#/profil` allume l'onglet Village.
- Le village a trois parties, en onglets de papier en haut de page : **Voisins** (`#/village`), **La place** (`#/village/place`), **Idées** (`#/village/idees`). La carte d'un apprenant est `#/village/<id>`.

## Le village

- La tête de page est une petite place illustrée (`scene-village.svg`, générée par `tools/art/village.py`) : guirlande de lanternes, maisons, torii au loin. Les avatars des apprenants s'y tiennent debout, chacun touchable.
- **L'activité est calculée, pas stockée** : succès (`achievements`), histoires lues (`story_reads`) et séances finies (`day_logs`) existent déjà. Pas de table `activity` à remplir, pas de double écriture dans les chemins d'apprentissage, et l'historique est là dès le premier jour. Une activité a un identifiant stable `achievement:<id>`, `story:<id>` ou `session:<id>`.
- Ce que les autres voient : pseudo, avatar, date d'arrivée, nombre de séances finies, d'histoires lues, de mots retenus, sceaux obtenus (avec leur date), compagnons rencontrés. **Jamais** les erreurs, les pièges, les révisions, la rétention, les recherches de mots ni l'e-mail. Un test vérifie la forme exacte de la carte.
- Nom public : le pseudo choisi, sinon le prénom du compte, sauf s'il ressemble à une adresse (`@`) : alors « Voyageur·se n°<id> ». Jamais d'e-mail.
- Pas de classement : les voisins sont listés par dernière activité, jamais par nombre.
- **Réactions** : sur une activité d'un autre, six réactions fixes : trois mots des stickers (がんばって, すごい, おつかれ, montrés en kana : le sticker serait illisible à la taille d'une pastille) et trois emoji (👏, 🎉, 🌸). Une de chaque au plus par personne et par activité ; toucher de nouveau retire. On voit les réactions reçues, et un « + » ouvre les six.

## La place (広場)

- Une discussion commune. Texte brut de 500 caractères au plus et/ou un sticker maison. Aucun rendu HTML : React échappe tout, le serveur retire les caractères de contrôle et resserre les lignes vides.
- Relevé simple : l'écran demande `GET /api/place?after=<id>&since=<curseur>` toutes les 4 s quand il est visible (pause quand l'onglet est caché). La réponse donne les nouveaux messages, les ids supprimés depuis le curseur, et un nouveau curseur. Rien en mémoire côté serveur : marche avec les pods sans état et la mise en veille de nuit.
- Limite de débit dans la base (donc partagée entre pods) : 6 messages par minute et 200 par jour et par personne, sinon 429.
- Suppression : une petite corbeille à côté de la bulle, qui demande « Retirer ? » au premier toucher. Son propre message, ou n'importe lequel pour un admin (`ADMIN_USER_IDS`, comme le tableau de bord du Labo ; le groupe `project-admins` du SSO n'est pas lu par l'appli aujourd'hui). Le texte est effacé pour de bon, il reste « message retiré ».

## Boîte à idées (意見箱)

- Tout le monde poste une idée ou un retour : texte (1 000 caractères), catégorie facultative (idée, souci, contenu, autre), humeur facultative en emoji, l'écran d'où l'on vient. 10 par jour au plus.
- Tout le monde voit la liste et peut donner un +1 aux idées des autres (un par personne, retirable). Pas de +1 sur sa propre idée.
- Un admin change le statut : nouvelle, prévue, faite, pas pour nous. Les autres reçoivent 403. L'auteur ou un admin peut supprimer une idée.
- Entrée : la partie Idées du village, et un lien discret « Une idée ? » en bas du Labo. Pas de bouton flottant sur chaque écran : à 390 px il gênerait la séance.

## Stickers maison

- 21 stickers SVG animés, générés par `tools/art/stickers.py` dans `frontend/src/art/sticker-<id>.svg` : Kon qui salue, Kon qui boit le thé, Kon qui tamponne ; Ken qui mange, Yuki qui applaudit, la grand-mère et sa louche, Gen-san et sa lanterne ; un par nouveau personnage ; sept mots (がんばって, すごい, おつかれ, ありがとう, おはよう, おやすみ, ？).
- Animations CSS internes, coupées sous `prefers-reduced-motion`. Aucun service externe.
- Le catalogue (ids) est partagé : `backend/app/services/stickers.py` refuse un id inconnu, `frontend/src/lib/stickers.js` donne l'ordre et le texte lu par les lecteurs d'écran.

## Données (migration 0011, tables nouvelles seulement)

- `messages` (user, body, sticker, created_at, deleted_at, deleted_by)
- `reactions` (user, target, reaction, created_at ; unique user + target + reaction)
- `ideas` (user, body, category, mood, screen, status, status_at, created_at)
- `idea_votes` (idea, user ; unique)

L'ancienne version ne lit aucune de ces tables : la migration est compatible avec elle. La révision s'appelle `0011` et descend pour l'instant de `0009` : le chantier lecture prend `0010` en même temps, les deux sont enchaînées à la fusion.

## Mesure d'usage

Trois événements ajoutés à la liste blanche : `place_post`, `village_react`, `idea_post`.
