# Le lecteur : vitesses, contrôles groupés, actions par phrase, mots cherchés en deux sortes

Date : 2026-12-05. Demande de Brian (débutant, téléphone, interface souvent en anglais).

## 1. Vitesse de la voix

- Quatre vitesses : ×0,75, ×1, ×1,25, ×1,5 (`components/SpeedControl.jsx`), choisies dans le lecteur et sous « Écoute automatique » dans la séance, gardées sur l'appareil (`localStorage` `akane.audio.rate`).
- `lib/audio.js` : `playSpoken(url)` joue un son parlé (phrases d'histoire, mots, exemples : `SpeakerButton`, donc `ListenWord` et la carte de lecture, l'écoute automatique de la séance, « Écouter les mots » d'une page kanji) à cette vitesse, `playbackRate` avec `preservesPitch` (et `webkitPreservesPitch`, `mozPreservesPitch`) : la voix garde sa hauteur et son timbre. Changer de vitesse s'applique au son en cours.
- `play(url)` sans vitesse reste à ×1 : le dojo de l'oreille et l'écoute JLPT ne changent pas.
- Variante lente : étirer un fichier sonne moins bien que le faire dire plus lentement par VOICEVOX. `akane_voice.py build --slow` produit les mots et les phrases d'histoires avec `speedScale` 0.72, un silence final de 0.3 s et `pauseLengthScale` 1.4 (si le moteur le connaît), dans `audio/slow/`, avec `slow/index.json` (`ratio` = vitesse lente / vitesse normale, liste des mots et des phrases présents). Sous ×1, si le fichier lent existe, l'appli le joue à `vitesse / ratio`, arrondi à ×1 quand c'est proche ; sinon elle étire le fichier normal. Si le fichier lent échoue, elle rejoue le normal, étiré : jamais de bouton cassé. Brian lance la génération sur sa machine avec `tools/voice/prompt-lent.md`.

## 2. Contrôles groupés

Lecture/pause, arrêt et « reprendre au début », côte à côte, en boutons ronds avec `aria-label` (fr/en), puis la vitesse à droite ; dessous, « Écouter l'histoire » ou « Phrase n / total ». Pendant l'écoute, la barre reste en haut de l'écran. Arrêt est grisé tant que l'histoire n'est pas écoutée. Tient en 390 px (trois boutons de 44 px, quatre vitesses de 38 px).

## 3. Actions par phrase

- Chaque phrase finit par un petit ⋯ (« Phrase n : écouter, lire d'ici, traduire », `aria-expanded`). Il ouvre sous la phrase une rangée de trois boutons, icône et mot : « Écouter » (seulement cette phrase, puis l'audio s'arrête), « Lire d'ici » (l'histoire continue à partir de là), « Traduire » (la traduction sous la phrase, « Masquer » pour la retirer). Une touche ailleurs ou Échap ferme la rangée ; la traduction reste jusqu'à « Masquer ».
- Un mot garde sa touche : il ouvre son glose, comme avant ; toucher un mot ferme la rangée.
- Les phrases viennent du serveur : `GET /api/stories/{slug}` donne `sentences` (`[{start, end, tr, whole}]`), coupées exactement comme les fichiers audio (`app/services/story_lines.py` reprend `split_story` de l'outil voix ; un test le vérifie sur toutes les histoires). La traduction est appariée ligne à ligne, puis phrase à phrase quand la ligne traduite a autant de phrases (« ! » suivi de « » » compris) ; sinon la phrase reçoit la ligne entière, avec `whole` vrai, et le lecteur l'annonce (« Traduction de toute la ligne : », environ 6 % des phrases ; « M. Gen » et la fin de ligne « faim. » » ne coupent plus à tort). Les lignes ne s'apparient pas : pas de traduction, le bouton n'apparaît pas.

## 4. Mots cherchés, deux sortes

- Pour chaque mot cherché : « Mot nouveau » ou « Je connais le mot, pas le kanji » (en anglais « New word » / « Known word, new kanji »), aucun choix par défaut ; une seconde touche retire le choix. Un mot sans kanji n'a que « Mot nouveau ».
- « Mot nouveau » : la carte de sens, comme avant. « Je connais le mot, pas le kanji » : seulement la carte de lecture (forme écrite vers lecture), étalée avec les autres mots à trois par jour à partir de demain, et une ligne dans la table `ear_words` (migration `0023`, chaînée sur `0022`, additive).
- Effets : un mot de `ear_words` ne vient jamais comme mot nouveau du jour (ni par la boucle de nuit) ; Mon bilan le marque `sound_not_kanji` (raison `by_ear`) jusqu'à ce que sa carte de lecture soit solide ; une page kanji le montre « connu à l'oreille ». La suppression d'un compte l'efface (`test_admin_delete.py`).
- API : `POST /api/stories/{slug}/finish` accepte `kanji_slugs` (50 au plus) et répond `added_kanji` (inclus dans `added`). Un slug dans les deux listes compte comme mot nouveau.

## 5. Retour arrière

La fin d'une histoire finie aujourd'hui (phase, mots choisis, nombres ajoutés, réponses du quiz, mots cherchés) est gardée dans `sessionStorage` pour le jour de Paris (`lib/endstate.js`) : en revenant de « Écrire une phrase de l'histoire » ou de la scène, l'écran de fin revient tel quel, avec « Tes choix » et « Relire l'histoire ». Même chose pour la fin de la séance : la semaine enregistrée revient au lieu de « Rien à réviser » quand on revient de l'histoire lancée depuis la fin de séance. Le serveur ne garde pas les choix d'une fin d'histoire : `sessionStorage` suffit (même onglet, même jour), sans table de plus.

## Choix faits seuls

- Aucun choix coché par défaut (l'ancien écran cochait tous les mots).
- Vitesse lente par défaut 0.72 (environ ×0,76 de la vitesse normale 0.95), pour que ×0,75 joue le fichier lent à ×1.
- Le ⋯ remplace le ▶ de chaque phrase : un seul contrôle discret, trois actions nommées.
