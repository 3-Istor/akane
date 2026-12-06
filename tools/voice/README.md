# Génération audio hors ligne (VOICEVOX / AivisSpeech)

Outil de développement, hors de l'app déployée. Il lit les mots et les histoires de `backend/content/` et produit des fichiers audio japonais avec un moteur de synthèse local (VOICEVOX Engine ou AivisSpeech Engine, même API HTTP), plus un `manifest.json`.

Python 3.10+, bibliothèque standard uniquement. Si `ffmpeg` est installé, les WAV sont convertis en AAC `.m4a` (64 kbit/s, mono), sinon les `.wav` sont conservés.

## Étapes pour Brian

1. Lancer un moteur.
   - VOICEVOX avec le GPU (port 50021) :
     `docker run --rm --gpus all -p 127.0.0.1:50021:50021 voicevox/voicevox_engine:nvidia-latest`
   - ou AivisSpeech Engine (port 10101) : voir l'installation dans le README du dépôt https://github.com/Aivis-Project/AivisSpeech-Engine (je n'indique pas de nom d'image Docker, à vérifier là-bas). Ajouter ensuite `--engine http://127.0.0.1:10101` à chaque commande.
2. Lister les voix (nom, style, identifiant de style) :
   `python3 tools/voice/akane_voice.py speakers`
3. Générer des échantillons pour 4 à 6 styles candidats (6 phrases de test par style, vitesse 0.95 par défaut, `--pause` règle la pause finale) :
   `python3 tools/voice/akane_voice.py samples --styles 3,8,14,20 --out /tmp/akane-samples`
   Les fichiers sont dans `/tmp/akane-samples/<id-style>/01..06.m4a` (3 mots en kana, 3 phrases).
4. Écouter, comparer, choisir un style.
5. Lancer la génération complète, de préférence la nuit :
   `python3 tools/voice/akane_voice.py build --style 3 --out ~/akane-audio --workers 2`
   Options : `--only words|examples|stories|jlpt|kana`, `--limit N` (test rapide), `--speed`, `--pause`.
   `--only jlpt` lit les scripts d'écoute du cap JLPT (`backend/content/jlpt/listening/`) et écrit
   `jlpt/<id>.m4a` ; le mode d'emploi pour la workstation est dans `tools/voice/prompt-jlpt.md`.
   `--only kana` fait dire chaque son du chemin des kana (`backend/content/kana/kana.json`, un fichier par son, envoyé
   au moteur en katakana, car seuls は et へ en hiragana sont lus ワ et エ ; un katakana partage le fichier de son hiragana) dans `kana/<nom>.m4a` ; `make_index.py`
   écrit `kana/index.json` (les sons présents), sans lequel l'appli n'affiche aucun bouton de son. Le mode d'emploi
   pour la workstation est dans `tools/voice/prompt-kana.md`.

Volume : environ 706 mots, environ 560 exemples et environ 120 phrases d'histoires, soit près de 1400 fichiers. Sur un RTX 5080 cela devrait se compter en dizaines de minutes à quelques heures selon le moteur ; la progression et l'ETA s'affichent tous les 25 fichiers.

Reprise : relancer la même commande. Les fichiers dont le hash (texte + style + vitesse) n'a pas changé sont ignorés, le manifeste est réécrit de façon atomique. Les erreurs sont listées et comptées, le run continue, le code de sortie est 1 s'il y en a eu.

## Lectures corrigées

VOICEVOX lit parfois un kanji de travers (降りません lu おりません, 辛い lu つらい, 源さん lu みなもとさん…). `tools/voice/readings.json` impose la bonne lecture : chaque entrée `{"text", "say", "note"}` remplace un fragment exact du contenu (`text`, avec assez de contexte pour ne toucher que la lecture fausse : `雨が降りました`, pas `降り`, pour que `電車を降りました` reste おりました) par ce que le moteur doit lire (`say`, en kana). Au même endroit, le fragment le plus long gagne, de gauche à droite. Cela vaut pour les exemples, les phrases d'histoires, les scripts JLPT, la variante lente et les répliques du monde (`monde_voices.py`) ; les mots sont déjà envoyés en kana (champ `reading`). Une entrée avec `"scope": "monde"` ne vaut que pour les répliques du monde (une particule は lue ハ dans une ligne toute en kana, par exemple `むかしはね` -> `むかしわね`) : `akane_voice.py` l'ignore. Le contenu affiché ne change jamais.

Le hash de chaque fichier porte sur le texte envoyé au moteur : un `build` relancé ne régénère que les fichiers dont une correction change le texte, les autres gardent leur hash. Le manifeste garde `text` (le texte affiché) et ajoute `spoken` quand il diffère.

- `python3 tools/voice/akane_voice.py readings` : chaque correction et les fichiers qu'elle change (normaux, et `+ slow` pour la variante lente) ; code 1 si une correction ne touche rien (faute de frappe, contenu changé).
- `build ... --dry-run` : les clés qu'un `build` régénérerait (avec le texte envoyé quand il est corrigé), sans moteur. Avec `--slow` pour la variante lente.
- `--readings FICHIER` remplace `readings.json` (tests).

Après un ajout dans `readings.json`, la régénération se fait sur la workstation avec `tools/voice/prompt-corrections.md`.

## Variante lente

`build --slow` fait dire les mots et les phrases d'histoires plus lentement par le moteur lui-même (`speedScale` 0.72 par défaut, silence final 0.3 s, `pauseLengthScale` 1.4 quand le moteur connaît ce champ), ce qui sonne naturel, au contraire d'un fichier normal étiré par le navigateur. Sortie dans `<out>/slow/` (`words/<slug>.m4a`, `stories/<histoire>/NN.m4a`, `manifest.json`) et `slow/index.json` : `{ "ratio": 0.758, "words": [...], "stories": { "<histoire>": ["01", ...] } }`, seulement les `.m4a` présents. `ratio` est la vitesse lente divisée par celle des fichiers normaux (lue dans `<out>/manifest.json`). `--speed` et `--pause` gardent la main ; `--only` accepte `words` ou `stories`.

Dans l'appli, à ×0,75 (choix de vitesse du lecteur, `akane.audio.rate` sur l'appareil), un son qui a son fichier lent le joue à la vitesse `0,75 / ratio` (×1 quand c'est proche) ; sinon le fichier normal est étiré, hauteur de voix préservée. `make_index.py` réécrit aussi `slow/index.json` quand `slow/manifest.json` est là. Mode d'emploi pour la workstation : `tools/voice/prompt-lent.md`.

## Sortie

```
DIR/manifest.json
DIR/words/<slug>.m4a            (lecture en kana du champ reading)
DIR/examples/<slug>.m4a         (example_jp)
DIR/stories/<slug-histoire>/NN.m4a
```

Le manifeste contient : moteur, version, style et nom de la voix, vitesse, date, et pour chaque fichier la clé, le chemin, le texte, le sha256. Pour les histoires : `seg_start` et `seg_end` (indices inclusifs des segments couverts par la phrase), pour surligner la phrase lue. Si une phrase se termine au milieu d'un segment, deux phrases voisines peuvent partager cet indice.

## Licences (à vérifier avant publication)

- Chaque voix VOICEVOX a ses propres conditions d'utilisation. Elles exigent en général un crédit affiché dans l'app, du type `VOICEVOX:<nom du personnage>`. Lire la page de la voix choisie avant de publier, y compris pour l'usage commercial.
- Les modèles AivisSpeech ont aussi chacun leur licence. Vérifier celle du modèle choisi.
- Garder le crédit et la licence de la voix retenue dans les notes du projet.

## Dans l'app

L'audio est versionné dans `frontend/public/audio/` (PR #8) et servi par le nginx du frontend sous `/audio/` (cache d'une semaine, `stories.json`, `words.json` et `jlpt/index.json` une heure ; `manifest.json` et `slow/manifest.json` répondent 404, ils portent les scripts de l'écoute JLPT). Le crédit `VOICEVOX:四国めたん` est affiché en bas du lecteur d'histoire et de la page profil (voir `frontend/public/audio/CREDITS.md`).

L'app ne charge pas `manifest.json` (environ 400 Ko). Elle trouve les mots et les exemples par convention (`/audio/words/<slug>.m4a`, `/audio/examples/<slug>.m4a` ; un fichier absent cache simplement le bouton) et les phrases des histoires dans un petit index, `frontend/public/audio/stories.json` : `{ "<slug-histoire>": [[seg_start, seg_end, "NN"], ...] }`. `frontend/public/audio/words.json` liste les mots qui ont leur fichier (`["<slug>", ...]`) : un bouton « Écouter » n'apparaît que pour eux. `frontend/public/audio/jlpt/index.json` liste les items d'écoute JLPT que l'appli peut proposer : fichier présent et dit avec la lecture que `readings.json` demande aujourd'hui (un item enregistré avant une correction attend sa régénération).

Après une régénération :

1. Copier le dossier produit dans `frontend/public/audio/` (en gardant `CREDITS.md`, à mettre à jour si la voix change).
2. Réécrire les index (histoires, mots, écoute JLPT, variante lente, versions) : `python3 tools/voice/make_index.py` (lit `frontend/public/audio/manifest.json`, option `--audio DIR`).
3. Ouvrir une PR avec les fichiers changés.

Les noms de fichiers ne changent pas d'une génération à l'autre, et nginx les garde une semaine en cache. `make_index.py` écrit donc aussi `frontend/public/audio/versions.json` : pour chaque `.m4a` (mots, exemples, histoires, `slow/`, `jlpt/`, `dojo/`), les 8 premiers caractères du sha256 de son contenu, rangés par dossier (`{"words": {"ame": "1a2b3c4d"}, ...}`). L'appli joue `/audio/<chemin>.m4a?v=<hash>` : un son régénéré change d'adresse et arrive tout de suite, les autres restent en cache. `versions.json` est revalidé à chaque visite (`no-cache`). À relancer après toute copie de son, dojo compris : `frontend/src/lib/audio.versions.test.js` échoue si un fichier n'a pas la bonne version.

## Dojo de l'oreille (plusieurs voix)

`dojo_voices.py` fait dire chaque mot de `backend/content/dojo/pairs.json` par six voix VOICEVOX (trois de femmes, trois d'hommes), parce que l'entraînement à voix multiples généralise mieux qu'une seule voix. Les paires d'accent tonal (橋 et 箸) sont dites avec leur accent du dictionnaire (`accent` dans le contenu) : l'outil envoie à `/accent_phrases` la lecture en katakana marquée à la manière d'AquesTalk (`ハ'シ`, `ハシ'`) et remplace les phrases accentuelles de la requête. Les autres mots gardent l'accent choisi par le moteur.

- `python3 tools/voice/dojo_voices.py voices` : les six voix, leur identifiant de style sur ce moteur (trouvé par nom de personnage et de style), MISSING si absente.
- `python3 tools/voice/dojo_voices.py build` : écrit `frontend/public/audio/dojo/<voix>/<slug>.m4a`, `manifest.json`, `index.json` (ce que l'appli charge : voix utilisées et, par mot, les voix disponibles) et `CREDITS.md`. Options `--voices metan,zundamon`, `--limit`, `--workers`, `--speed`, `--out`. Reprise comme `build` ci-dessus.
- `python3 tools/voice/dojo_voices.py index` : réécrit `index.json` et `CREDITS.md` depuis le manifeste.

Voix et crédits (conditions à relire avant publication) : VOICEVOX:四国めたん, VOICEVOX:ずんだもん (https://zunko.jp/con_ongen_kiyaku.html), VOICEVOX:春日部つむぎ (https://tsumugi-official.studio.site/rule), VOICEVOX:玄野武宏, VOICEVOX:白上虎太郎, VOICEVOX:雀松朱司 (VirVox Project, https://www.virvoxproject.com/voicevoxの利用規約). Ces liens sont ceux des fichiers `policy.md` de VOICEVOX (dépôt voicevox_resource), vérifiés le 2026-12-02 : crédit `VOICEVOX:<nom>`, usage commercial et non commercial permis. 青山龍星 est écarté : ses conditions exigent l'accord préalable de ななはぴ dès qu'une entreprise est impliquée. L'écran du dojo affiche les crédits des voix présentes dans `index.json`.

Tant que `frontend/public/audio/dojo/index.json` n'existe pas, le dojo dit que les voix arrivent. Le prompt à coller dans Claude Code sur la workstation : `tools/voice/prompt-dojo.md`.

## Voix du monde

`monde_voices.py` fait dire chaque réplique des habitants du monde (`backend/content/monde/pnj/` et `quetes/`, et les épisodes de `backend/content/episodes/` : `--episode ID` pour un seul, mêmes clés et mêmes fichiers qu'une réplique identique d'une quête, une réplique faite de ponctuation seule jamais dite) par la voix VOICEVOX de son habitant (champ `voice` de `pnj/<id>.json` : une voix de `VOICES` de `dojo_voices.py`, avec vitesse, hauteur et intonation).

- `python3 tools/voice/monde_voices.py lines [--npc ID] [--quest ID]` : les répliques, leur fichier `<habitant>/<clé>`, leur texte et, quand une correction s'applique, le texte dit (`said`). Sur la sortie d'erreur, un avertissement (jamais un échec) liste les répliques toutes en kana où un mot finit par la particule は ou へ sans correction : le moteur peut les lire ハ ou ヘ, à vérifier avec la lecture de `/audio_query`.
- `python3 tools/voice/monde_voices.py build [--npc ID] [--quest ID] [--dry-run]` : écrit `frontend/public/audio/monde/<habitant>/<clé>.m4a` (clé : hachage de la voix et du texte, la même que `audio_key` de `app/content/monde.py`), recopie les mots des étapes « écoute » dans `ecoute/` et réécrit `index.json`. Les corrections de `readings.json` (sans `scope` ou `scope` `monde`, `--readings` pour un autre fichier, `--readings ''` pour aucune) changent le texte envoyé au moteur, jamais la clé : elle reste le hachage de la réplique affichée, celle que l'appli calcule. `manifest.json` garde le texte dit des fichiers dont il diffère du texte affiché. Un fichier présent et dit avec le bon texte est sauté : relancer reprend, ne fabrique que les répliques nouvelles et refait sous le même nom celles dont une correction change le texte dit (`make_index.py` leur donne alors une nouvelle version). Une réplique avec `{name}` n'est jamais dite.
- `python3 tools/voice/monde_voices.py index` : réécrit `index.json` (les répliques que le contenu a encore et dont le fichier existe, et les crédits).
- Ensuite, toujours `python3 tools/voice/make_index.py` (`versions.json`).

Le prompt à coller dans Claude Code sur la workstation, à relancer tel quel quand de nouvelles répliques sont écrites : `tools/voice/prompt-monde.md` (branche `audio-monde`).

## Tests

`backend/.venv/bin/python -m pytest tools/voice -q` depuis la racine du dépôt (aucun réseau, faux moteur ; couvre aussi `make_index.py` et `dojo_voices.py`).
