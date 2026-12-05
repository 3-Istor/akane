# Ambiance : musique de fond, et temps passé par activité

Date : 2026-12-05. Demandé par Brian : une musique douce pendant qu'il étudie, « un peu comme le lecteur de
Figma », qui se fait discrète quand il faut écouter ; et savoir combien de temps il passe sur chaque
entraînement, par jour, avec le total de la « grosse série » du jour.

## A. La musique de fond

### Ce que voit Brian

- Une petite note de musique ronde dans l'en-tête de la séance et des histoires, à côté de la clochette des petits
  sons (même forme, pointillée quand elle est éteinte). Elle ouvre un panneau compact : allumer ou éteindre, un
  morceau ou « Tous, au hasard », le volume, et le crédit du morceau entendu avec le lien vers sa source. Le même
  panneau est dans le profil (sous « Sons ») et sert de démo à la fiche du Labo « La musique de fond ».
- Éteinte par défaut. Les choix restent sur l'appareil (`localStorage`, clé `akane.music`) : rien côté serveur, pas
  de migration pour la musique.
- Tant que `frontend/public/music/index.json` n'existe pas ou ne liste aucun morceau valable, le panneau dit
  « La musique arrive bientôt » sans aucune commande, et la fiche du Labo est « bientôt » ; elle passe « en place »
  dès qu'un morceau est listé (`withMusic` dans `lib/features.js`).

### Les morceaux

Brian télécharge lui-même des morceaux sous licence libre et les met dans `frontend/public/music/` avec
`index.json` (mode d'emploi en français : `frontend/public/music/README.md`). Chaque entrée : `id`, `title`,
`artist`, `licence`, `source` (https), `file` (nom de fichier à côté du manifeste), `credit` (la ligne à afficher)
et `gain_db` facultatif (-20 à 6) pour égaliser les volumes. `validateManifest` (`lib/music.js`) écarte une entrée
fausse sans casser les autres ; `lib/music.test.js` valide le vrai `index.json` quand il existe et vérifie que
chaque fichier listé est là. nginx sert `/music/` avec un vrai 404 (jamais la page de l'appli) et `index.json` avec
un cache d'une heure. Aucun fichier audio n'est dans le dépôt pour l'instant.

### Le lecteur (`frontend/src/lib/music.js`)

- Il vit au-dessus des écrans (état de module, branché par `App.jsx`) : la musique continue d'un écran à l'autre.
- Sa propre chaîne Web Audio : deux platines (`<audio>` + gain) vers un gain de volume puis un gain de
  « baissement », vers les haut-parleurs. Des gains plutôt que `audio.volume`, qu'iOS ignore. Sans Web Audio
  (tests), il retombe sur `audio.volume`, sans fondu.
- Démarrage uniquement après un toucher : allumer depuis le panneau est un toucher ; si elle était allumée à la
  visite précédente, le premier toucher de la visite la lance (`armMusic`). La seconde platine est lancée puis
  arrêtée en silence dans ce même toucher, pour qu'iOS la laisse jouer plus tard.
- Fondus partout : entrée en 2 s, sortie en 0,8 s, et un fondu enchaîné de 3 s entre deux morceaux ou quand un
  morceau reboucle sur lui-même (la seconde platine prend le relais) : jamais de trou. Un morceau trop court pour
  ça reboucle avec `loop`. Un fichier introuvable est retiré de la liste de la visite.
- Page cachée : fondu puis pause ; elle reprend au retour (ou au toucher suivant si le navigateur refuse).

### Quand il faut entendre

- Voix japonaise (`lib/audio.js` : mots, exemples, phrases des histoires) : la musique descend à 12 % en 0,25 s
  et remonte en 1,2 s, 0,7 s après la fin, pour ne pas pomper entre deux phrases d'une histoire lue en entier.
- Écrans où écouter est l'exercice (`LISTENING_ROUTES` : le dojo de l'oreille, le test JLPT, la dictée
  d'écriture) : fondu puis pause, reprise en quittant l'écran. Les exercices d'écoute du JLPT attendent encore
  leur audio ; ils seront couverts par la route du test.
- `lib/audio.js` n'est pas modifié : il offre déjà `subscribe` et `getSnapshot` (le statut `playing`), que
  `lib/sfx.js` utilise de la même façon. C'est ce crochet que la musique écoute. Aucun conflit avec la branche
  `lecteur`, qui touche à la vitesse de lecture.
- Les petits sons (`lib/sfx.js`) gardent leur propre contexte audio et leurs règles ; la musique ne les baisse pas.

## B. Le temps passé

### Mesurer le temps actif (`frontend/src/lib/timeMeter.js`)

- Une seconde compte seulement si la page est visible et que Brian l'a touchée (toucher, touche, défilement,
  saisie) dans la dernière minute, ou si la voix japonaise joue (une histoire écoutée les mains libres). Un onglet
  ouvert et oublié ne compte rien. Un tic en retard ne compte jamais plus de 2 s.
- Les routes sont rangées en activités à un seul endroit, `ROUTE_ACTIVITY` : séance, histoire, écriture, dojo,
  jumeaux, JLPT, scènes, kanji, veillée, survie ; tout le reste (accueil, progrès, village, Labo, Mon bilan…)
  est « le reste ». La séance comprend ce qui se passe dans la séance (carnet de Kon, manche de jumeaux du jour).
- Le jour est celui de Paris. Les secondes entières partent par petits lots (`POST /api/time`,
  `[{day, activity, seconds}]`) toutes les 30 s, à chaque changement d'activité et quand la page se cache ou se
  ferme (`fetch` avec `keepalive`, comme `lib/track.js`). Un lot raté est remis dans la file.

### Côté serveur (`backend/app/services/time_spent.py`)

- Table `time_spent` (user_id, day, activity, seconds, updated_at ; unique par apprenant, jour et activité),
  migration `0023` chaînée sur `0022`. Une autre branche peut aussi ajouter une `0023` : la seconde fusionnée
  devra être rechaînée (et renumérotée).
- Les nombres du client sont bornés : 900 s au plus par entrée et par lot ; tous lots confondus, pas plus que l'horloge
  (un seau à jetons : `updated_at` marque l'instant jusqu'où le temps est déjà compté, chaque seconde gardée l'avance
  d'une seconde, 60 s de marge dépensées une fois, si bien que deux onglets, deux appareils ou un lot rejoué ne
  dépassent jamais le temps réel) ; seulement aujourd'hui et hier à Paris (un lot envoyé
  juste après minuit garde son jour) ; et jamais plus de secondes dans une journée, toutes activités confondues,
  que cette journée n'en a eu jusque-là (23 ou 25 h aux changements d'heure). Le surplus est ignoré sans erreur.
  Une activité inconnue (appli plus récente que le serveur) compte comme « le reste ».
- `GET /api/time/today` donne la journée en cours ; `GET /api/bilan` et `GET /api/bilan/export` gagnent `time` :
  secondes par jour et par activité sur 30 jours, par activité cette semaine et la précédente, et le premier jour
  mesuré. La suppression d'un compte par un admin emporte ces lignes (`test_admin_delete.py`).

### Où on le voit

- Jamais sur l'accueil, jamais comme un score. Dans Mon bilan, une carte « Temps passé » : minutes actives par
  jour sur 30 jours en barres empilées par groupe (séance, histoires, écriture, autres exercices, le reste : cinq
  couleurs au plus, vérifiées au validateur de palette sur le fond de la carte), puis un tableau de chaque activité
  cette semaine et la précédente, avec le total.
- Une ligne discrète à la fin de la séance et à la fin d'une histoire : « Aujourd'hui : 24 min, dont séance 11,
  histoire 9 » (les deux plus grosses activités d'au moins une minute ; rien sous une minute). Elle envoie d'abord
  ce qui attend, puis ajoute ce qui reste sur l'appareil.

### Et les « minutes par jour » qui existaient déjà ?

Mon bilan donnait déjà des minutes par jour, calculées depuis `review_logs.duration_ms` (de l'apparition d'une
carte à sa première note, plafonné à 60 s par carte). Elles mesurent autre chose : le temps passé à réfléchir
sur les cartes, rien d'autre, et elles existent pour tout l'historique. Le temps passé mesure tout le temps actif
dans l'appli, carte par carte et entre les cartes, histoires et exercices compris, mais seulement à partir du jour
où cette mesure arrive. On garde donc les deux, sans les mélanger : les minutes des révisions restent dans leur
graphique (« Révisions par jour ») et dans les chiffres sur 30 jours ; la carte « Temps passé » dit en une phrase
la différence, et sa date de début. On ne reconstruit pas le passé à partir des révisions : ce serait comparer deux
mesures différentes sur un même axe.

## Décisions prises seul

- Pas de modification de `lib/audio.js` : son `subscribe` existant suffit (et évite un conflit avec `lecteur`).
- `gain_db` en décibels plutôt qu'un gain linéaire : plus parlant pour égaliser des morceaux.
- La note de musique dans les en-têtes de la séance et des histoires seulement (là où est la clochette), plus le
  profil et le Labo ; pas de bouton flottant sur tous les écrans.
- « Autres exercices » regroupe dojo, jumeaux, JLPT, scènes, kanji, veillée et survie dans le graphique ; le
  tableau les détaille tous.
