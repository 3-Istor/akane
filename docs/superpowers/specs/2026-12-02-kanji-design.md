# Les kanji : composants, familles qui chantent pareil, tracé

Lot du 2 décembre 2026, en test au Labo (interrupteur `kanji`, allumé par défaut).

## Pourquoi

- Kanji par composants (`docs/research/idees-recherche.md`, idée 4) : une structure visuelle plutôt que des traits isolés.
  Solidité moyenne (effet de génération solide, application aux kanji encore pilote). La mnémonique écrite par Brian
  viendra plus tard ; ce lot pose les composants et leurs mots-clés.
- Les familles qui chantent pareil (`docs/research/2026-12-02-idees-hors-norme.md`, idée 12) : un composant phonétique
  indique souvent la lecture on ; l'étude citée là montre un effet de consistance de ce composant
  (https://www.cambridge.org/core/product/3D8611EC3445D7034F54C77A2392AECE/core-reader). Le risque nommé, les
  exceptions, impose de montrer la consistance réelle de chaque famille : « 7 sur 7 se lisent セイ », jamais une règle.
- Le tracé au doigt ou au stylet (idée 5, solidité faible) : un bonus optionnel, sans échec bloquant ni score.
  Sources : Sugaya 2025 (https://www.jstage.jst.go.jp/article/jlem/32/1/32_84/_article/-char/en), Umejima et al. 2021.
- Kon demande la lecture avant de la montrer (idée 12) : une prédiction, donc un petit pré-test. La mesure proposée
  par la recherche est le taux de bonnes devinettes (événement `kanji_guess`).

## Données (hors ligne, `tools/kanji/build_kanji.py`, testé)

- KanjiVG (CC BY-SA 3.0) : tracés SVG dans l'ordre, structure (composants de premier niveau) et élément phonétique
  (`kvg:phon`, présent dans environ 1 350 fichiers).
- KANJIDIC2 (EDRDG, CC BY-SA 4.0), lu par `jamdict` dans un virtualenv jetable : lectures on et kun, sens anglais et
  français, niveau scolaire (pour savoir quels kanji sont jōyō).
- KRADFILE n'est pas utilisé : il donne une liste plate de radicaux (晴 : 月 青 土 二 日 亠), moins lisible qu'une
  décomposition structurée (晴 : 日 + 青).
- Les mots-clés des 356 composants (`backend/content/kanji/meanings.json`) sont écrits à la main, en français et en
  anglais, courts et mémorables.
- Sortie : `backend/content/kanji/kanji.json` (546 kanji, 212 familles, environ 590 Ko, lu au démarrage comme le dojo,
  jamais synchronisé en base). Une famille = les kanji jōyō qui partagent un élément phonétique (l'élément compris
  s'il est jōyō) ; sa lecture est la lecture on la plus partagée, et il faut qu'au moins deux membres la partagent. Le serveur compte en plus les lectures « presque pareilles »
  (à un dakuten près : ボウ et ホウ).

## API

- `GET /api/kanji` : la liste, avec `met` (un mot qui l'utilise est dans les révisions) et `solid`.
- `GET /api/kanji/{char}` : sens, lectures, tracés, composants (mot-clé, phonétique ou non, page dans Akane ou non),
  mots d'Akane qui l'utilisent avec leur état (`solid`, `learning` ou rien), familles (rôle `member` ou `head`,
  `same`, `near`, `total`, membres), et `guess` quand le kanji est nouveau mais qu'un autre membre de sa famille a
  déjà été rencontré (et que l'interrupteur est allumé). 404 pour un kanji hors d'Akane.
- Pas de table, pas de migration : le tracé n'est pas noté, la devinette n'est mesurée que par un événement.

## Écran

- `#/kanji` (depuis Progrès) : les kanji d'Akane, ceux rencontrés en premier, retenus marqués d'un sceau.
- `#/kanji/<char>` et une feuille par-dessus l'écran courant, ouverte depuis le dos d'une carte (« Voir le kanji »)
  ou le coup d'œil d'une histoire : le kanji en grand, à l'encre, les composants en puces qu'on touche pour lire
  leur mot-clé, les mots d'Akane (ceux en révision surlignés), les familles, et le tracé.
- Tracé : animation de l'ordre des traits (lecture, pause, trait par trait), puis le doigt ou le stylet trace chaque
  trait sur un canevas (pointer events, `touch-action: none`). Vérificateur simple : sens (début et fin), puis
  distance moyenne entre les deux tracés rééchantillonnés à 16 points. Retour doux ; après deux essais manqués,
  le trait attendu apparaît en pointillé avec son point de départ. Aucun score.
- `prefers-reduced-motion` : pas d'animation, le trait suivant s'affiche d'un coup. Au clavier, l'animation se
  lit avec des boutons et le tracé reste facultatif.

## Mesure

Événements `kanji_open` (`from`), `kanji_trace` (`strokes`, `hints`), `kanji_guess` (`ok`, `family`).
