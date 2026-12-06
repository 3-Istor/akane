# Les épisodes : la lore animée (« Le deuxième fil de Kon »)

Conception du 6 décembre 2026. Demande de Brian : garder les histoires telles qu'elles sont (leur difficulté est
juste) et ajouter une vraie lore, un fil qui suit des personnages, racontée en **épisodes animés** dans la direction
artistique actuelle (papier découpé, animation légère, des personnages qui parlent, un décor), un peu comme Animal
Crossing. Textes, personnages et arcs : `bible-lore.md` (fait foi). Le monde de jeu : `monde.md`. Mouvement :
`mouvement.md`. Choix techniques : `etat-de-l-art.md` et la synthèse du 5 décembre (« Les épisodes animés »).

## 1. Ce qu'est un épisode

Un **épisode** est une petite pièce de théâtre de papier, de 3 à 5 minutes, en 2 à 4 **plans**. Un plan, c'est :

- un **décor** : le ciel de l'heure (matin, jour, soir, nuit, les mêmes teintes que le sanctuaire de l'Accueil), un sol
  de saison (neige l'hiver), des éléments de décor déjà dessinés pour le monde (`frontend/public/monde/<art>-<saison>.svg` :
  la gare, les torii, les lanternes, le camphrier, les maisons...), leurs halos allumés ou éteints, et une météo légère
  (flocons) ;
- des **personnages** : les habitants tels que le monde les dessine (`frontend/public/monde/<pnj>.svg`, leur image
  « yeux fermés » pour le clignement, la queue de Kon à part) ;
- des **temps** (beats), joués un par un au toucher :
  - **réplique** : le personnage qui parle s'anime (petit saut, puis il « parle » en rebondissant), les autres respirent
    et clignent ; sa réplique s'écrit dans la bulle du bas, avec son nom : japonais avec furigana, chaque mot touchable
    pour sa glose (lecture, sens, 🔊 du mot quand il existe), la traduction seulement à la demande (« Traduire », un
    interrupteur pour tout l'épisode), ▶ pour la voix du personnage quand elle existe ;
  - **choix** : le voyageur (toi, à la première personne, jamais dessiné) répond en choisissant parmi 2 ou 3 répliques
    japonaises ; le personnage réagit. Jugé par le serveur, même aspect juste/faux que partout (`lib/choice.js`), la
    bonne réponse montrée après deux erreurs, jamais bloquant ;
  - **mise en scène** : entrer, sortir, aller à, se tourner, allumer une lanterne ; elle se joue avant la réplique du
    même temps.
- un **carton** au début de chaque plan (« Le soir tombe sur la petite gare. Il neige. »), en français ou en anglais :
  c'est le narrateur, et la seule phrase non japonaise.

**Regarder** : un élément du décor qui porte un nom (`name`) se touche à tout moment et se nomme (furigana, sens, 🔊 du
mot) : le décor est aussi un dictionnaire.

Pas de minuteur, pas de score : un épisode se lit à son rythme, un toucher par temps.

## 2. Où il vit dans l'appli

- **Onglet Lire** : sous la carte des scènes, une carte « Le fil de Kon · Épisodes » mène à `#/episodes` (la liste,
  onglet Lire allumé) : l'arc de la saison (titre japonais, une ligne), ses épisodes vus et le prochain, avec son état
  (« Nouvel épisode », « Le prochain épisode arrive samedi 13 décembre », « Après ta séance du jour ») ; les épisodes plus loin restent des cartes fermées « Épisode 3 », sans titre (pas
  de divulgâchage).
- **Le lecteur** : `#/episodes/<id>`, une activité (sans barre d'onglets), dans son propre morceau
  (`screens/Episode.jsx`, `screen(() => import(...))` et `ROUTE_SCREENS`). La liste aussi (`screens/Episodes.jsx`).
- **Et maintenant ?** : quand un nouvel épisode est ouvert et que la séance est faite, une étiquette « utile » de
  l'ema le propose (« Un nouvel épisode t'attend : 雪の駅 »), après la veillée.
- **Le monde et les quêtes** : la même histoire, deux façons de la vivre. Les épisodes **racontent** l'arc (on regarde,
  on comprend, on répond) ; les quêtes du monde le **font jouer** (on marche, on donne, on pose). Ils restent
  indépendants (le monde est un test du Labo qu'on peut couper, les épisodes aussi) : un épisode ne suppose jamais une
  quête faite, une quête ne suppose jamais un épisode vu. Le lien est déclaratif et léger, du côté des épisodes
  seulement : un épisode peut nommer la quête du monde qui prolonge son arc (`quest`, un identifiant de
  `backend/content/monde/quetes/`, vérifié par la synchro quand le fichier existe), et sa fin propose alors « Le
  vivre au village » (`#/monde`) quand le monde est allumé. Épisode 1 : `prologue` ; épisode 2 : `hiver-1-suzu`. Les quêtes d'hiver du monde (`hiver-1-suzu`,
  `hiver-2-yakan`, `hiver-3-gensan`) pourront avoir le lien inverse plus tard (une condition « épisode vu » ajoutée aux conditions du monde) : ce n'est pas fait ici, pour ne pas toucher
  aux fichiers du monde.
- **Labo** : interrupteur `episodes` (allumé par défaut, comme les autres tests), fiche « en test » ; éteint, la carte
  disparaît de Lire et l'API répond 403.

## 3. Le rythme : comme une série

- Un arc par saison réelle, de 4 à 6 épisodes (`bible-lore.md`, section 5). Le premier, « La voix fendue »
  (声の割れた鈴), commence maintenant, en hiver.
- **Un nouvel épisode par semaine au plus** : on peut commencer un épisode jamais vu quand le précédent de l'arc est
  fini et qu'aucun épisode n'a été commencé pour la première fois dans les 7 derniers jours de Paris. Le premier de
  l'arc s'ouvre tout de suite.
- **Après la séance du jour** : un épisode jamais vu ne se commence qu'une fois la séance du jour faite (409 sinon),
  comme le monde. Il ne remplace pas l'histoire du jour : les histoires restent telles quelles.
- **Revoir est toujours ouvert** : un épisode commencé se rejoue quand on veut, même avant la séance, même hors saison.
- Un épisode peut porter une date d'ouverture dans sa saison (`opens`, « MM-JJ » : l'épisode du Nouvel An ne s'ouvre
  pas avant le 31 décembre). Un nouvel épisode se commence pendant la saison de son arc ; l'arc fini reste à revoir.
- Une queue de Kon, une lanterne : ce sont les mots retenus qui les donnent (`bible-lore.md`, section 7), jamais les
  épisodes. Un épisode ne donne ni point, ni objet, ni série.

## 4. La difficulté suit les mots connus

- Chaque épisode déclare ses **mots** (`words`, des slugs d'Akane) et au plus **2 mots nouveaux** (`new_words`, du pack
  `monde`, toujours glosés), comme une quête. Le validateur refuse un mot inconnu, un mot non déclaré, un segment qui
  n'est ni un mot (`s`) ni glosé (`g`), un kanji sans lecture, un personnage inconnu, un décor inconnu, plus de deux
  mots nouveaux, un choix sans bonne réponse.
- Les mots ne retiennent jamais un épisode : chaque mot d'une réplique est glosé au toucher (lecture, sens, 🔊) et
  porte sa furigana tant que sa carte de lecture ne la fait pas pâlir. Brian, débutant avec peu de cartes, a le prochain
  épisode au rythme de la semaine. (Une première version demandait que 90 % des mots aient une carte de sens : avec 37
  mots par épisode, l'épisode 2 serait resté fermé des semaines.) Le champ `starter` reste dans le contenu, sans effet
  sur l'ouverture.
- Comme dans les histoires : le japonais s'écrit avec les kanji des mots d'Akane, furigana au-dessus (le réglage
  « Furigana » de Réglages vaut aussi ici) et, avec le test `furigana_fade`, la furigana d'un mot pâlit puis disparaît
  selon sa carte de lecture (`reading_aids.fade_level`, la même règle).
- Rien ne touche FSRS : aucune note, aucune carte avancée. Ce qu'on garde : `episode_views` (commencé, fini, combien de
  fois revu) et des événements serveur (`episode_start`, `episode_finish`, `episode_choice` avec juste/faux).

## 5. Les voix

Chaque réplique est dite par la voix du personnage, celle du monde (`pnj/<id>.json` `voice`, `bible-lore.md` section
4). La clé du fichier est **la même que celle du monde** (`audio_key` de `app/content/monde.py` : hachage de la voix
et du texte) et le fichier va au même endroit (`frontend/public/audio/monde/<pnj>/<clé>.m4a`) : une réplique déjà dite
dans une quête n'est pas refaite. `tools/voice/monde_voices.py` lit aussi `backend/content/episodes/*.json`
(`--episode <id>` pour un seul) et `index.json` les liste ; l'appli ne montre ▶ que pour une réplique listée.
Le crédit de chaque voix (« VOICEVOX:ずんだもん »...) est affiché à la fin de l'épisode. Une réplique qui contient
`{name}` n'est jamais dite (le monde suit la même règle).

## 6. Le contenu

```
backend/content/episodes/
  arcs.json        [{id, season, title_jp, title_fr, title_en, line_fr, line_en, episodes: [ids dans l'ordre]}]
  <id>.json        un épisode
```

```json
{
  "id": "hiver-1", "arc": "hiver", "starter": true, "opens": null, "quest": null,
  "title_jp": "雪の駅", "title_reading": "ゆきのえき", "title_fr": "La gare sous la neige", "title_en": "...",
  "summary_fr": "...", "summary_en": "...",
  "words": ["eki", "yuki", "samui"], "new_words": ["monde-suzu"],
  "scenes": [{
    "id": "gare", "caption_fr": "Le soir tombe sur la petite gare. Il neige.", "caption_en": "...",
    "decor": {"time": "soir", "season": "hiver", "weather": "neige", "ground": "neige",
              "props": [{"id": "gare", "art": "eki", "x": 50, "z": 0, "name": {"seg": [...], "fr": "gare", "en": "station"}},
                        {"id": "lanterne-1", "art": "lanterne", "x": 16, "z": 1, "lit": false}]},
    "cast": [{"who": "rai", "x": 74, "facing": "w"}],
    "beats": [
      {"stage": [{"who": "kon", "enter": "w", "x": 34}], "line": {"who": "kon", "pose": "joie", "seg": [...], "fr": "...", "en": "..."}},
      {"id": "merci", "choose": {"options": [{"id": "arigatou", "ok": true, "seg": [...], "fr": "...", "en": "...", "reply": [...]}]}}
    ]
  }]
}
```

- `x` en pour cent de la largeur de la scène, `z` la profondeur (0 au fond, 1 au milieu, 2 devant : plus grand, plus bas).
- `pose` : `joie` (un saut), `triste` (tête basse), `surpris` (un sursaut), sinon le rebond de la parole.
- `stage` : `{who, enter?: "w"|"e", exit?: "w"|"e", x?, facing?}` ou `{prop, lit}`.
- Une réplique est le format du monde (`{who, seg, fr, en, pose?}`), validée par les mêmes schémas
  (`app/content/monde.py` : `Line`, `Segment`).
- Validé par `app/content/episodes.py` et la synchro du contenu (une erreur arrête la release), lu à l'exécution.
  `cd backend && .venv/bin/python -m app.content.episodes --lines` liste toutes les répliques à faire relire.

## 7. Le lecteur

- **Écran** : en haut, la scène (rapport 4:3, 390 × 292 px sur un téléphone) ; en bas, la bulle (nom du personnage
  sur une étiquette de sa couleur, réplique, ▶, « Suite »). Toucher la bulle (hors d'un mot) passe au temps suivant ;
  Entrée et Espace aussi ; ← revient au temps précédent.
- **Animation bon marché** : uniquement `transform` et `opacity` (CSS), composées par le GPU. Respiration (échelle
  verticale de 1,5 %, 3,2 s), clignement (l'image yeux fermés en opacité, une fois toutes les 4 à 6 s), queue de Kon
  qui balance, saut de la parole (3 rebonds), entrées et sorties en glissé (600 ms), flocons (18 au plus). Les boucles
  sans fin passent par `liftLoops` (`lib/motion.js`) : animations Web qui ne déclenchent aucun événement React, à
  l'arrêt hors de la vue et quand la page est cachée.
- **Mouvement réduit** (`prefers-reduced-motion`) : ni respiration, ni rebond, ni flocons ; les entrées sont des fondus
  de 120 ms ; tout reste lisible et jouable.
- **Accessibilité** : la bulle est une région `aria-live` ; chaque temps a son bouton « Suite » ; les éléments du décor
  qui se nomment sont des boutons ; la scène est décrite par le carton.
- **Budget** : l'écran est un morceau à part (sous le défaut de 40 Ko gzip de `budget.json`), aucune dépendance
  nouvelle, aucune image nouvelle (le décor reprend les SVG du monde, déjà en cache s'il a été ouvert).

## 8. L'API

| Méthode | Chemin | Rôle |
|---|---|---|
| GET | `/api/episodes` | les arcs et leurs épisodes avec leur état pour ce voyageur (`done`, `seen`, `open`, `wait` avec sa raison, `later`) |
| GET | `/api/episodes/{id}` | l'épisode localisé (sans les bonnes réponses), sa furigana qui pâlit, la clé audio de chaque réplique ; 404 inconnu, 409 s'il n'est pas encore ouvert |
| POST | `/api/episodes/{id}/start` | commencer (ou revoir) ; 409 avant la séance pour un épisode jamais vu |
| POST | `/api/episodes/{id}/choices/{beat}` | `{answer}` → `{ok, reply, answer?}` (la bonne réponse après deux erreurs dans la partie, comptées par le serveur) |
| POST | `/api/episodes/{id}/finish` | fini ; 409 tant qu'un choix de la partie n'est pas réglé (juste, ou la réponse donnée) |

Tous 403 quand l'interrupteur `episodes` est éteint. Table `episode_views` (`user_id`, `episode_id`, `started_at`,
`played_at` (le dernier début : les choix d'une partie se comptent depuis lui), `finished_at`, `plays` ; unique par
voyageur et épisode), migration `0034` chaînée sur `0033` : une table nouvelle que
la version précédente ne lit pas. `test_admin_delete.py` y ajoute sa ligne.

## 9. Le premier arc d'hiver, « La voix fendue »

| # | Titre | Ce qui arrive | Mots nouveaux | Quête du monde liée |
|---|---|---|---|---|
| 1 | 雪の駅 (La gare sous la neige) | Le voyageur arrive au crépuscule ; Kon, en retard, l'accueille ; Rai lui offre un thé ; au sanctuaire, Suzu est fendue. | すず | `prologue` |
| 2 | 暗い提灯 (Les lanternes éteintes) | Le soir, les lanternes ne s'allument plus ; Gen-san veut réparer Suzu, mais il lui faut quatre choses, une par saison ; Tsuru explique qu'un mot retenu rallume une lanterne. | (aucun) | `hiver-1-suzu` |
| 3 | お正月 (Le Nouvel An), `opens` 12-31 | Hatsumōde au sanctuaire avec Yuki, mochi chez Obaachan (souvenirs : histoires 11 et 19), la cloche du temple voisin qui sonne 108 fois. | à écrire | aucune |
| 4 | 古いやかん (La vieille bouilloire) | Gen-san dit la chose de l'hiver : une vieille bouilloire. Celle d'Obaachan « a une histoire » ; elle la donne pour Suzu. | やかん (`monde-yakan`, déjà au pack) | `hiver-2-yakan` |
| 5 | 一つ目 (La première) | La bouilloire arrive à l'atelier : la première des quatre choses ; « あと 三つ。春に また！ » ; dans l'atelier, une lettre jamais envoyée. | à écrire | `hiver-3-gensan` |

Les épisodes 1 et 2 sont écrits dans cette PR ; 3 à 5 suivront, un par semaine, relus avant publication. Ils
racontent ce que les quêtes d'hiver du monde (`hiver-1-suzu`, `hiver-2-yakan`, `hiver-3-gensan`) font jouer, avec les
mêmes faits et les mêmes répliques-clés (« すずを なおす », « よっつ いる », « ふるい やかん »), sans en dépendre.

## 10. Ce qui n'est pas fait (et pourquoi)

- Pas de « désigner » ni de « parler » dans un épisode (la synthèse les proposait) : le choix suffit pour vérifier la
  compréhension, et les scènes et le monde font déjà parler et désigner.
- Pas de nouveaux dessins : les poses sont des mouvements (saut, tête basse), pas des images ; une scène d'intérieur
  (l'atelier, la cuisine) demandera des décors, à faire avec `tools/art/monde/` quand un épisode en aura besoin.
- Pas de sous-titres automatiques ni de défilement automatique : on avance au toucher, à son rythme.
