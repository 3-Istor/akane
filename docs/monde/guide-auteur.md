# Le monde : guide d'auteur

Pour ajouter toi-même des objets, des quêtes, des habitants et des lieux au monde d'Akane, avec Claude. Tout est en
JSON dans `backend/content/monde/`, vérifié par `make monde-check` (et par la synchro de contenu à chaque release :
un fichier faux arrête la release). Conception : `docs/superpowers/specs/2026-12-05-monde.md` (section 7), lore et
registres des personnages : `docs/superpowers/specs/2026-12-05-bible-lore.md`.

```
backend/content/monde/
  zones/<id>.json      les cartes (sol en caractères, décor, habitants, lieux, sorties)
  pnj/<id>.json        les habitants : registre, voix, tics, répliques d'attente
  objets.json          les objets-mots
  panneaux.json        les panneaux qu'on lit (flèches)
  quetes/<id>.json     une quête par fichier (`_modele.json` : le modèle à copier, jamais chargé)
  secrets.json         les secrets (les 20 de la bible)
backend/content/packs/monde.json   les mots nouveaux du monde (format du kit survie)
```

## Une réplique

Toujours le même format, celui des histoires : des segments `t` (le texte), `r` (la lecture, obligatoire dès qu'il y a
un kanji), `g` et `ge` (la glose en français et en anglais), `s` (le slug du mot d'Akane qu'est ce segment).

```json
{"who": "obaachan", "seg": [{"t": "りんご", "s": "ringo", "g": "pomme", "ge": "apple"}, {"t": "、"},
  {"t": "おいしい", "s": "oishii", "g": "délicieux", "ge": "tasty"}, {"t": "よ", "g": "(j'insiste, doux)", "ge": "(gentle emphasis)"}, {"t": "。"}],
 "fr": "Les pommes sont délicieuses.", "en": "The apples are tasty."}
```

Règles que le validateur fait respecter :
- chaque segment japonais est soit un **mot** (`s`), soit **glosé** (`g`) : particules, formes conjuguées, tics ;
- chaque `s` est un mot d'Akane (`backend/content/words/`) ou du pack `monde` ;
- dans une quête, chaque mot d'Akane utilisé est déclaré dans `words`, chaque mot du pack dans `new_words`
  (2 au plus par quête ; un mot nouveau d'une quête précédente, que celle-ci demande, peut revenir) ;
- `{name}` est le nom public du joueur, rempli par le navigateur (une réplique qui le contient n'a pas de voix) ;
- jamais de tiret long.

Avertissements (à lire, non bloquants) : une réplique hors du registre de son personnage (un familier qui dit
です・ます hors des formules figées comme いただきます, すみません, ください), un mot d'Akane écrit sans son `s`.

## Ajouter un objet (5 minutes)

1. Le mot existe-t-il ? Cherche-le dans `backend/content/words/`. Sinon, ajoute-le au pack
   `backend/content/packs/monde.json` (slug `monde-<mot>`, `freq_rank` après le dernier, un exemple).
2. Ajoute une ligne à `objets.json` :
   ```json
   {"id": "tasse", "word": "yunomi", "seg": [{"t": "ゆのみ", "s": "yunomi", "g": "tasse à thé", "ge": "teacup"}],
    "fr": "une tasse à thé", "en": "a teacup", "art": "tasse", "place": "table", "stack": false}
   ```
   `place` : `floor`, `wall`, `table` ou `none` (pour la maison, PR 3).
3. Le dessin : demande à Claude « dessine l'objet `tasse` dans `tools/art/monde/objets.py` au trait de kit.py »,
   puis `cd tools/art/monde && python3 build.py`. Sans dessin (`"art": null` ou fichier absent), le baluchon
   furoshiki s'affiche : jamais d'image cassée.
4. `make monde-check`, puis essaie-le (plus bas, « Tester »).

## Ajouter un meuble ou un objet de la maison (20 minutes)

1. Le mot et la ligne de `objets.json` comme pour tout objet (plus haut), avec sa surface et sa forme :
   ```json
   {"id": "zabuton", "word": "...", "seg": [...], "fr": "un coussin", "en": "a cushion", "art": "zabuton",
    "place": "floor", "size": [1, 1], "rotates": false, "small": true}
   ```
   - `place` : `floor` (par terre), `wall` (au mur, jamais sur la fenêtre), `table` (sur un meuble `top` ou dans un
     objet `holds`) ;
   - `size` : l'emprise en cases `[largeur, profondeur]`, face au sud (vers toi) ; `rotates` : il tourne (4 sens,
     l'emprise tourne avec lui) ;
   - `top` : son dessus reçoit des objets (うえ) ; `holds` : on met des objets dedans (なか) ; `under` : il reste de la
     place dessous pour un objet `small` (した) ;
   - `seal` : le sceau (une clé de `backend/app/services/achievements.py`) qui l'offre, une fois ; un sceau donne un
     seul objet.
2. Le dessin : demande à Claude « dessine le meuble `<id>` dans `tools/art/monde/maison.py` au trait de kit.py, tel
   qu'il se tient dans la pièce » ; dans `FURNITURE`, sa taille dans le monde (`w`, `h` en px, 32 par case), son point
   d'ancrage au sol, la hauteur de son dessus (`top`, en px, là où se posent les objets), ses points de lumière (allumés
   le soir) et le bec de sa vapeur (`steam`) ; une vue de côté si `rotates`. Un petit objet de table peut rester une
   icône carrée d'`objets.py`, avec sa taille dans `ROOM_OBJECTS` de `build.py`.
3. `cd tools/art/monde && python3 build.py` : les icônes du sac, `art.json` (`obj:<art>`) et les atlas
   `frontend/public/monde/maison@2x` et `@3x` (WebP, Chrome par Playwright ; `--no-raster` pour les SVG seuls). La
   sortie est déterministe ; `backend/app/test_house.py` vérifie que chaque objet de la maison a son cadre et que les
   textures restent sous 1,5 Mo.
4. `make monde-check`, puis dans le serveur de dev : `#/monde?give=<id>`, entrer dans la maison (la porte au toit de
   cuivre), « Ranger », poser l'objet.

## Ajouter une quête (30 minutes)

1. Copie `quetes/_modele.json` en `quetes/<id>.json` (le nom du fichier est l'`id`), choisis l'habitant qui la
   donne (`giver`), sa zone et ses conditions (`requires`).
2. Écris les étapes. Chaque étape a un `id`, un `type` et, sauf `go`, l'habitant à qui l'on parle (`npc`) :

| Type | Champs | Ce que fait le joueur | Jugé |
|---|---|---|---|
| `talk` | `lines` | lit (ou écoute) les répliques | toujours juste |
| `choose` | `prompt`, `options` (2 à 4 : `id`, `seg`, `fr`, `en`, `ok` ou `ok_if`, `reply`, `reply_ko`) | choisit une réponse | par le serveur ; `ok_if` : juste seulement si la condition est vraie (la salutation de l'heure de Paris), sinon `reply_ko` |
| `read` | `prop` (le panneau), `sign` (de `panneaux.json`), `prompt`, `answers` (`id` d'une flèche, `ok`, `reply`) | touche la bonne flèche | par le serveur |
| `pick` | `prop` (l'étal), `prompt`, `board` (`[{obj, n}]`), `want` (`{obj, count}`), `wrong` (`{obj, count}` : répliques selon l'erreur), `after` | prend des objets sur l'étal ; les objets pris vont dans son sac | par le serveur |
| `give` | `obj`, `count`, `prompt`, `wrong`, `after` | donne depuis son sac | par le serveur (il faut les avoir) |
| `listen` | `word` (le mot que Suzu dit), `board`, `want`, `prompt`, `wrong`, `after` | entend le mot, touche l'objet | par le serveur ; sans audio, le mot s'écrit en kana |
| `build` | `build` (réponses acceptées en jetons `{t, r?, alt?}`, la première est le modèle), `distractors`, `prompt`, `wrong`, `after` | compose la phrase en étiquettes | par le serveur (mêmes règles que les scènes : kanji ou kana, ponctuation ignorée) |
| `go` | `zone`, `place`, `prompt`, `after` | va jusqu'au lieu (un anneau vermillon le montre) | par le serveur, à deux cases du lieu au plus, d'après la dernière position enregistrée |
| `place` | `objs` (les objets acceptés), `ref` (l'objet de référence), `rel` (`mae`, `ushiro`, `yoko`, `ue`, `shita`, `naka`), `prompt`, `wrong`, `after` | pose un objet dans sa maison, dans l'éditeur | par le serveur : la disposition entière doit être valable, puis la relation (まえ : la rangée devant la référence, selon son orientation ; よこ : à gauche ou à droite ; うしろ : derrière ; うえ : sur son dessus ; なか : dedans ; した : rangé dessous) ; une erreur dessine la flèche de craie |

   Toute étape peut donner des objets quand elle est réussie (`gives: [{item, n}]` ; dans une quête de la maison,
   `at: [x, y, rot]` le pose directement dans la pièce s'il y a la place, sinon dans le sac), une option de `choose`
   aussi (`gives` de l'option choisie : la chaise que l'on préfère) ; un `choose` de goût (`"taste": true`, toutes les
   options justes) ne dit pas « Juste ». Le mot d'une étape `listen` n'est jamais envoyé au navigateur : son audio est
   copié sous un nom opaque par `python3 tools/voice/monde_voices.py listen` (puis `make_index.py`). Les récompenses de la quête
   (`rewards`) : `item` (avec `n`), `flag`, `story`, `letter`, `secret`.
3. Conditions (`requires`, `ok_if`, `when` d'une réplique d'attente, `requires` d'une sortie) : `session_done`,
   `quests_done`, `retained_at_least`, `daypart_in` (`matin`, `jour`, `soir`, `nuit`, heure de Paris), `season_in`,
   `date_between` (`["12-24", "01-02"]`, peut passer le Nouvel An), `flag`, `not_flag`, `has_item`, `word_state`
   (`{slug, at_least: "learning" | "review"}`). Toutes doivent être vraies.
4. Les mots : une quête n'est **proposée** que si au moins 90 % de ses `words` ont une carte de sens au moins en
   apprentissage (sinon Kon dit : « Dans quelques jours, quand tu connaîtras … »). `"starter": true` (le pilote) :
   pas de seuil, tout est glosé. Une quête du fil principal (`"kind": "main"`) non starter : une par semaine au plus.
5. `make monde-check` signale : mot inconnu ou non déclaré, plus de 2 mots nouveaux, segment ni mot ni glosé, kanji
   sans lecture, objet, panneau, lieu, zone ou habitant inexistant, condition impossible (liste vide, drapeau qu'aucune
   récompense ne donne, quête qui se demande elle-même), étape sans issue (aucune option juste à une heure donnée, pas
   assez d'objets sur l'étal, objet donné que rien n'apporte avant, zone qu'on ne peut pas atteindre).
6. La relecture : `make monde-check LINES=1` liste toutes les répliques ; fais relire le japonais par un humain.
7. Les voix : `python3 tools/voice/monde_voices.py build --quest <id>` (moteur VOICEVOX local, comme
   `akane_voice.py` ; `--dry-run` pour voir ce qui sera fait), puis `python3 tools/voice/make_index.py`. Une réplique
   sans fichier s'affiche sans bouton ▶.

## Ajouter un habitant, un lieu

- Habitant : `pnj/<id>.json` (`register` : `familier`, `poli` ou `bref` ; `voice` : `speaker`, `style`, `speed`,
  `pitch`, `intonation` ; `tics` ; `idle`, au moins une réplique), son dessin dans `tools/art/monde/pnj.py` (depuis
  `kit.py` ou `cast2.py`, tenue canonique, sans foulard de couleur), puis place-le dans une zone (`npcs`).
- Lieu ou zone : `zones/<id>.json` (le sol en caractères de la `legend`, matériaux `herbe`, `gravier`, `paves`,
  `terre`, `marches`, `planches` où l'on marche, `eau`, `bois`, `rails` où l'on ne marche pas), le décor (`props`,
  dessins de `tools/art/monde/props.py` et `facades.py`), les sorties (`exits` : une case marchable et la case
  d'arrivée dans l'autre zone, jamais sur une sortie de celle-ci). Un habitant ne se tient ni sur l'emprise d'un
  décor, ni caché derrière un grand décor (arbre, maison, torii : le validateur le refuse, déplace l'un ou l'autre).

## Ajouter une demande du jour (20 minutes)

Une quête de `"kind": "daily"` : courte (deux ou trois étapes), après le pilote (`"requires": {"quests_done":
["pilote-2-ringo"]}`). Le serveur en choisit une par jour (deux au plus), parmi celles dont les conditions tiennent et
dont 90 % des mots sont connus, en préférant celles sur un mot dû aujourd'hui ; si aucune n'atteint 90 % (un débutant),
les trois plus proches de ses mots restent proposées (tout y est glosé), pour qu'une demande vienne toujours. Ses
`rewards` d'objet ne sont donnés que
la première fois. Si son habitant se tient sous la brume, `requires.retained_at_least` doit être au moins le seuil du
lieu (le validateur le rappelle).

## Ajouter un secret (15 minutes)

Une ligne de `secrets.json` :
```json
{"id": "neko-ame", "title_jp": "あめの ねこ", "title_fr": "Le chat de pluie", "title_en": "The rain cat",
 "zone": "village", "prop": "neko", "when": {"weather_in": ["pluie"]},
 "say": [{"line": {"who": "yuki", "seg": [...], "fr": "...", "en": "..."}}],
 "word": "neko", "fact_fr": "...", "fact_en": "..."}
```
- où : une `prop`, un `npc` ou une `place` de la zone (un des trois), à `radius` cases (2 par défaut) ;
- quand : `when` (toutes les conditions des quêtes, plus `hours` `["20:00", "04:00"]` heure de Paris qui peut passer
  minuit, `weekday_in` `["lun"]`, `weather_in` `["pluie" | "neige" | "clair"]`, `full_moon`) ;
- `emote` : l'émote faite juste avant (Shika répond à une `bow`), `taps` : le nombre de touchers (la théière : 3) ;
- `say` : la première réplique dont le `when` tient (la dernière sans condition) ; `word` : le mot appris (ou
  `"dynamic": "last_retained"` : Suzu dit le dernier mot retenu du jour) ; `fact_fr`, `fact_en` : le fait.
Le serveur vérifie tout (`POST /api/monde/secrets/{id}`) ; le navigateur ne sait que où il se cache.

## Un lieu sous la brume, une guirlande, un habitant à ses heures

- `areas` d'une zone : `{id, x, y, w, h, opens_at, name_*, district?}`, un rectangle de cases ouvert à `opens_at`
  mots retenus ; jamais sur l'arrivée ni une sortie. Son panneau : une prop `{"art": "panneau-brume", "fog": "<area>"}`
  posée hors de l'aire, visible tant qu'elle est fermée.
- Une guirlande : `{"art": "guirlande-courte", "district": "<id de quartiers.json>"}` (ou `guirlande`) ; ses lanternes
  s'allument avec les mots retenus du quartier.
- `when` d'un habitant ou d'une prop (horloge et ciel seulement) : Kuma à l'aube, le bonhomme de neige l'hiver
  (`melt` : il fond entre deux dates), le chat les jours de pluie. Un habitant en deux endroits : chacun ses heures.
- Les dessins des lieux : `tools/art/monde/lieux.py` (façades, petites choses des secrets), les habitants
  `pnj.py`, les objets `objets.py`.

## Tester

```sh
cd backend && .venv/bin/python scripts/dev_server.py --seed --session-done --monde-debug --port 8104
cd frontend && BACKEND_HOST=http://127.0.0.1:8104 npx vite --port 5194
```

Les réponses aux étapes et les rangements de la maison sont limités à 30 par minute (table `world_actions`) : un test
qui en enchaîne davantage avance l'horloge.

`--monde-debug` (serveur de dev seulement) ouvre toutes les quêtes quelles que soient leurs conditions, et
`#/monde?give=<id>` met l'objet `<id>` dans ton sac. Les tests du backend (`backend/app/test_monde.py`) rejouent le
pilote : ajoute une ligne à `RIGHT` pour une quête nouvelle.
