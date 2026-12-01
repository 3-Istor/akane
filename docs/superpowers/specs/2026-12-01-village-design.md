# Le village (村) : profils, succès, avatars, place et boîte à idées

## Pourquoi

Les inscriptions sont ouvertes : des amis de Brian vont apprendre avec lui. Chacun a déjà son compte et ses données à part. Brian veut qu'on se voie apprendre : avatars personnalisés, succès, une discussion commune, et un moyen de donner son avis sur l'appli. Le tout chaleureux, créatif, dans la direction artistique d'Akane.

## Décisions de Brian

- **Stickers maison**, pas de recherche de GIF : des stickers animés de nos personnages, sans service externe.
- **Les autres voient tes succès et ton activité**, pas tes erreurs ni tes statistiques détaillées. **Pas de classement.**

## Garde-fous (ceux d'Akane, qui restent)

- Pas de série, pas de points, pas de monnaie, pas de classement. Rien ne se perd en s'absentant.
- Les cosmétiques se débloquent par des succès d'apprentissage, jamais par un achat ni par du temps passé dans l'appli.
- Personne ne voit l'e-mail d'un autre. On affiche un pseudo choisi (par défaut le prénom du compte).

## Ce qu'on construit

### 1. Profil et avatar (プロフィール)

- **12 personnages** au choix, dans le style d'Akane :
  - les 5 actuels : Kon, Ken, Yuki, la grand-mère tanuki, Gen-san ;
  - 7 nouveaux :
    - Mike, chatte tricolore libraire ;
    - Shika, cerf de Nara ;
    - Kero, grenouille joueuse de shamisen ;
    - Tsuru, grue calligraphe ;
    - Saru, macaque des onsen ;
    - Rai, panda roux livreur de bentō ;
    - Kuma, ours pêcheur d'Hokkaidō.
- **Personnalisation**, en couches au-dessus du personnage :
  - couleur du foulard ou bandana : 8 teintes japonaises (vermillon, indigo, matcha, sakura, kaki, glycine, encre, or) ;
  - un accessoire parmi une douzaine (hachimaki, chapeau de paille, bonnet d'hiver, fleur de cerisier, éventail, ombrelle, lunettes rondes, couronne de feuilles d'érable, masque de kitsune, lanterne, tasse de thé, bol de ramen) ;
  - un fond parmi les scènes : le sanctuaire (selon la saison et l'heure, ou une saison fixée, ou la nuit) et la cuisine. Fuji, feux d'artifice, salon de thé et atelier d'Edo viendront avec leurs décors.
- Une partie est ouverte d'emblée. Le reste se débloque avec les succès (« Débloqué par : 100 mots solides »).

### 2. Succès (実績)

26 succès, tous calculés par le serveur à partir des données qui existent déjà, chacun avec un sceau (hanko) dessiné :
- **premiers pas** : première séance, première histoire lue, test de placement fait ;
- **mots solides** : 10, 50, 100, 250, 500, 1 000 ;
- **lectures solides** : 10, 50, 100 ;
- **semaines** : objectif 5/7 atteint 1, 4 et 12 fois ;
- **histoires** : toutes celles d'un conteur lues (rencontrer chaque compagnon), 10 histoires, toutes les histoires ;
- **pièges vaincus** : un piège qui n'est plus un piège ;
- **moments** :
  - une séance avant 8 h (« lève-tôt ») ;
  - après 22 h (« oiseau de nuit ») ;
  - un jour de neige à Tokyo (décembre à février) ;
  - le Nouvel An.

Quand un succès tombe, Kon appose le sceau à l'écran. Certains débloquent un cosmétique.

### 3. Le village (村)

- Une page qui liste les apprenants, chacun avec son avatar, son pseudo, ses derniers succès et une activité récente (« a lu 雪の東京 », « 100 mots solides »).
- On peut réagir à une activité avec un emoji ou un sticker (« がんばって », « すごい »).
- Toucher quelqu'un ouvre sa carte : avatar en grand, succès obtenus, compagnons rencontrés, depuis quand il apprend.

### 4. La place (広場), discussion commune

- Messages de 500 caractères au plus, emoji et stickers maison.
- Pas de temps réel lourd : l'écran demande les nouveaux messages toutes les quelques secondes quand il est ouvert. Ça marche avec la mise en veille de nuit.
- On peut supprimer ses propres messages. Les admins du projet (groupe `project-admins`, Brian) peuvent supprimer n'importe quel message.
- Une limite de débit simple évite le flood.

### 5. Boîte à idées (意見箱)

- Un bouton discret sur chaque écran : une humeur en emoji, un texte, un sticker si on veut, et l'écran d'où l'on vient.
- Brian voit la liste dans une page réservée aux admins, avec un statut (nouveau, vu, fait). Je peux la lire de la même façon pour préparer les versions suivantes.

### 6. Stickers maison

Une vingtaine de stickers animés, dans la DA :
- Kon qui salue, Kon qui boit le thé, Kon qui tamponne ;
- Ken qui mange, Yuki qui applaudit, la grand-mère et sa louche, Gen-san et sa lanterne ;
- un sticker par nouveau personnage ;
- des mots en japonais : がんばって, すごい, おつかれ, ありがとう, おはよう, おやすみ, ？

## Découpage

1. **v0.3 « Profils et succès »** : les 7 nouveaux personnages, la personnalisation, les succès et leurs sceaux, la page Profil.
2. **v0.4 « Village »** : le village, la place, les stickers, la boîte à idées, les réactions.

Chaque version a sa PR, ses tests, une relecture indépendante, puis Brian la teste avant la suivante.

## Données (pour le constructeur)

- `profiles` (pseudo, personnage, couleur, accessoire, fond).
- `achievements` (user, clé, date) : calculés et enregistrés au moment où ils tombent.
- `activity` (user, type, contenu, date) : alimentée par les succès et les histoires lues.
- `messages` (user, texte, sticker, date, supprimé).
- `reactions` (user, cible, emoji ou sticker).
- `feedback` (user, humeur, texte, sticker, écran, statut, date).

Toutes ces tables sont additives, donc les migrations restent compatibles avec la version en service. Chaque route vérifie l'utilisateur côté serveur, et les routes admin vérifient le groupe.
