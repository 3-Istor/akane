# Écrire pour de vrai (design)

Date : 2026-12-03. Branche `ecrire`. Test du Labo, interrupteur `writing` (allumé par défaut).

## La demande

Brian écrit au stylet (iPad, Apple Pencil) ou au doigt (téléphone). Le tracé des kanji (`#/kanji/<char>`) est
rigide : un kanji, trait par trait, dans l'ordre. Il veut écrire des mots entiers et de courtes phrases librement ;
l'appli devine ce qu'il a écrit caractère par caractère (sans exiger un tracé au pixel près), le fait s'entraîner
sur des textes des histoires, et garde la liste des kanji qu'il rate souvent.

## Pourquoi (sources vérifiées)

- Écrire à la main renforce la forme des caractères et son lien avec le sens, taper une transcription
  alphabétique renforce surtout le son : Guan, Liu, Chan, Ye et Perfetti (2011), *Writing strengthens orthography
  and alphabetic-coding strengthens phonology in learning to read Chinese*, Journal of Educational Psychology
  103(3), 509-522, doi:10.1037/a0023730 (apprenants adultes du chinois).
- Se rappeler (produire de mémoire) fait retenir bien plus que relire : Karpicke et Roediger (2008), *The critical
  importance of retrieval for learning*, Science 319, 966-968 (paires de mots d'une langue étrangère).
- « Regarder, cacher, écrire, vérifier » est une méthode d'orthographe classique ; je n'ai pas trouvé d'étude
  solide pour des adultes qui apprennent le japonais : l'appli la propose sans rien promettre.

## Reconnaissance

KanjiCanvas (Dominik Klein, https://github.com/asdfjkl/kanjicanvas) : reconnaissance d'écriture manuscrite en
JavaScript côté client, indépendante de l'ordre et du nombre de traits (correspondance de traits, Klein, *The
Stroke Correspondence Problem, Revisited*). Licence MIT avec une condition : la notice de copyright doit inclure
un lien vers http://github.com/asdfjkl/kanjicanvas. Les modèles (2 213 kanji jōyō, un modèle par caractère) ont
été dessinés par l'auteur avec jTegaki et sont dans le même dépôt sous la même licence ; ils ne viennent pas de
KanjiVG.

- Vendu sous `frontend/src/vendor/kanjicanvas/` : `LICENSE.TXT` (copie exacte), `recognize.js` (portage en module
  ES des seules fonctions de reconnaissance, sans DOM ni état global, même algorithme), `patterns.json` (les
  modèles). Le fork npm `tecack` (0.0.x, 17 Mo) n'apporte rien de plus pour nous.
- Les modèles publiés (`ref-patterns.js`) n'ont pas de kana. Le dépôt garde les tracés jTegaki des hiragana et
  katakana (`hiragana/`, `katakana/`) : `tools/writing/vendor_kanjicanvas.py` les convertit avec la même
  normalisation que l'entrée (moments, puis un point tous les 20) et arrondit les coordonnées au dixième
  (6,7 Mo devient environ 2 Mo, la reconnaissance ne change pas sur les échantillons de test).
- Chargé à la demande : les écrans d'écriture sont un chunk à part et `patterns.json` un autre, importé à la
  première case. Ni la session ni les histoires ne le portent.
- Crédit visible sur chaque écran d'écriture et sur la fiche du Labo.
- Servi compressé (gzip dans `nginx.conf.template` : 2,2 Mo deviennent 0,75 Mo) et gardé en cache un an (noms
  hachés sous `/assets/`). La licence complète est remise en tête des chunks construits (`frontend/vite.notices.js`).
- Pas de web worker : sur un ordinateur, lire une case prend 1 à 20 ms (médiane 4 ms, 駅 le plus long) ; un
  téléphone est plusieurs fois plus lent, mais une case est lue seule, après la pause. « Vérifier » ne relit pas
  une case déjà lue (les candidats sont gardés par tracé), pour ne pas bloquer l'écran sur une phrase de 12 cases.

Limites connues : pas de petits kana ni de ー dans les modèles (un petit っ est reconnu comme つ, ー comme 一) ; 4
kanji d'Akane ne sont pas dans les modèles (碗, 鎧, 兜, 輿) : leur case dit « je ne sais pas lire celui-là » et
ne compte pas. Après « Vérifier », ils sont listés avec un lien vers leur page (ordre des traits et tracé) pour
comparer à l'œil.

## Juger une case

Une case est juste si le caractère attendu est dans les 5 premiers candidats (kanji) ou les 3 premiers (kana),
avec des équivalences indulgentes : petit et grand kana (っ/つ, ゃ/や...), ー et 一, et les sosies kana/kanji ou
hiragana/katakana que la reconnaissance ne peut pas distinguer (カ/力, ロ/口, エ/工, ニ/二, ハ/八, タ/夕, ト/卜,
へ/ヘ, り/リ). Jamais de score au pixel ; l'ordre des traits est libre. Le retour est immédiat : un contour vert
ou rouge doux avec ce que l'outil a lu. Le caractère attendu n'apparaît qu'à « Vérifier ».

## Le pavé d'écriture

Une rangée de cases (carrés de genkō yōshi, papier, encre, vermillon), une par caractère à écrire (kana et
kanji) ; la ponctuation est déjà imprimée. Chaque case est un canvas à événements de pointeur (stylet, doigt,
souris), `touch-action: none`. Rejet de la paume comme le tracé des kanji : tant qu'un stylet est posé ou
survole (et une seconde après), un toucher est ignoré, sur toutes les cases, et un toucher qui glisse entre les
cases ne fait pas défiler la page pendant un trait. Après une courte pause (1,2 s)
sans nouveau trait, la case est reconnue et la suivante devient active ; toucher une case la rend active.
Boutons : annuler le dernier trait, effacer la case. Au clavier : un champ « taper en kana » (WanaKana, ou le
clavier japonais du système) remplace le pavé ; ce qui est tapé n'est jamais compté comme une faute d'écriture.

## Exercices (`#/ecrire`)

1. Dictée d'un mot : l'audio du mot (VOICEVOX, s'il existe) et son sens ; écrire le mot. Mots : ceux de tes
   révisions, ou ceux qui contiennent les kanji demandés (`?kanji=`).
2. Copier puis rappeler une phrase courte (12 caractères au plus) d'une histoire lue : la voir, la cacher,
   l'écrire, vérifier.
3. Écrire depuis le français : la phrase de la traduction, écrire le japonais.

Pour un mot dont un kanji n'est pas encore dans tes révisions, le kanji ou sa lecture en kana sont acceptés
(bouton par mot, depuis les `r` des segments ou la lecture du mot) ; pour un kanji que tu as déjà rencontré, le
kanji est attendu.

Phrases : les lignes de l'histoire (segments séparés par `\n`) correspondent aux lignes de la traduction ; une
ligne est coupée en phrases sur 。！？ côté japonais et sur . ! ? côté français ; une phrase n'a sa traduction
que si les deux côtés ont autant de phrases. Les guillemets 「」 et « » sont retirés.

## Suivi

Table `writing_chars` (migration `0019`, additive, `down_revision = "0016"` pour l'instant, à rechaîner sur la
dernière migration de `main` au moment de fusionner) : par apprenant et caractère, essais, ratés, réussites de
suite, date du dernier raté. Un caractère est raté s'il a été rouge au moins une fois dans l'essai. « Les kanji
que je rate » : ratés au moins deux fois et pas encore réussis trois fois de suite depuis. Liste sur l'écran des
kanji et dans Progrès, avec un bouton pour s'entraîner (dictée de mots qui les contiennent) et le tracé existant
pour l'ordre des traits. Privé : seul l'apprenant le voit ; ni le village ni l'admin n'y ont accès.

API (403 quand l'interrupteur est éteint) :

- `GET /api/writing/sentences?story=<slug>` : phrases courtes des histoires lues (ou de l'une d'elles).
- `GET /api/writing/words?kanji=日,本` : mots à dicter.
- `POST /api/writing/attempts` : `{exercise, chars: [{char, ok}]}` (40 au plus, kana et kanji seulement).
- `GET /api/writing/misses` : kanji et kana ratés souvent.

Événements : `writing_open`, `writing_done` (exercice, nombre de cases, justes, stylet ou clavier).

## Entrées

Fin d'une histoire (« Écrire une phrase de l'histoire »), écran des kanji (liste « Les kanji que je rate » et
lien sur la page d'un kanji), Progrès, fiche du Labo (démo : une case, rien n'est enregistré).

## Hors sujet

Pas de série, de points ni de classement ; pas d'IA au moment de l'usage ; pas de note au pixel.
