# L'atelier des composants : apprendre les kanji par leurs parties

Lot du 6 décembre 2026, en test au Labo (interrupteur `atelier`, allumé par défaut). Demandé par Brian, qui n'a jamais
étudié les composants : on part du tout début, quel que soit son placement.

## Le problème

Akane montre déjà, sur la page d'un kanji, ses morceaux et leurs mots-clés (`meanings.json`). Mais rien n'apprend ces
morceaux pour eux-mêmes, ni dans un ordre qui rapporte : 氵 revient dans 24 kanji des mots d'Akane, 乍 dans 3. Un
débutant qui sait que 氵 dit « eau » devine 池, 湖, 洗 et 酒 avant de les avoir appris, et les retient mieux.

## Ce que dit la recherche

- **Regrouper par composant aide les débutants.** Chez des débutants en chinois langue étrangère, apprendre ensemble
  des caractères qui partagent un radical donne un meilleur rappel et une meilleure généralisation du radical que de
  les répartir ; chez des apprenants intermédiaires, pas de différence. Xu, Chang et Perfetti (laboratoire de
  Perfetti), *The effect of radical-based grouping in character learning in Chinese as a foreign language*, The
  Modern Language Journal 98(3), 773-793, 2014,
  https://www.lrdc.pitt.edu/perfettilab/pubpdfs/ChineseRadicalBasedGrouping.pdf
- **Connaître les radicaux soutient tout le reste.** Chez des apprenants du japonais, la connaissance des radicaux
  soutient directement la forme, la lecture et le sens des kanji. Tamaoka et Yamada, *The effects of stroke order and
  radicals on the knowledge of Japanese kanji orthography, phonology and semantics*, Psychologia 43, 199-210, 2000,
  https://hiroshima.repo.nii.ac.jp/records/2008715
- **Le sens d'un composant sert plus que son son.** Des apprenants anglophones du japonais savent se servir des
  composants d'un kanji, et mieux de l'information de sens que de l'information de son. Toyoda, Australian Review of
  Applied Linguistics 23(1), 2000, doi:10.1075/aral.23.1.01toy, https://benjamins.com/catalog/aral.23.1.01toy

- **Une histoire par kanji, faite de ses composants, aide à retenir.** Flaherty et Noguchi ont comparé, chez des
  adultes apprenant le japonais (au Japon et hors du Japon), deux façons d'enseigner 30 kanji en cinq séances : le kanji
  appris en entier, et l'« analyse en composants » (découper le kanji en composants qui ont un sens, puis retenir une
  petite histoire qui les relie). L'analyse en composants a donné une rétention nettement meilleure, dans les deux
  cadres, aux tests à court terme, à long terme et un mois après. *Effectiveness of different approaches to kanji
  education with second language learners*, JALT Journal 20(2), 1998,
  https://jalt-publications.org/jj/articles/2769-effectiveness-different-approaches-kanji-education-second-language-learners
  (une étude, de petits groupes, sur 30 kanji ; elle ne dit rien de l'effet sur des centaines de kanji).

D'où trois choix : chaque leçon groupe un composant et ses kanji ; les composants qui rapportent le plus viennent
d'abord ; le sens est enseigné, et le son seulement comme piège honnête (« ici, il est là pour le son »). Les trois
sources sont aussi dans `docs/research/idees-recherche.md` (ajout du 06/12/2026) et sur la fiche du Labo.

## Le chemin (calculé, jamais écrit à la main)

`tools/kanji/build_atelier.py` lit `backend/content/kanji/kanji.json` et écrit `backend/content/kanji/atelier.json` :

- un composant compte une fois pour chaque kanji des mots d'Akane dont il est une partie de premier niveau (structure
  KanjiVG) ;
- il entre dans le chemin à partir de **3 kanji**, sauf s'il est mis de côté à la main (voir plus bas) ;
- l'ordre : le plus de kanji d'abord ; à égalité, le composant du kanji le plus fréquent ;
- des **paliers de 10** : palier 1 = 木 日 氵 口 亻 宀 糸 ⻌ 土 艹, palier 2 = 言 女 扌 金 竹 广 灬 心 田 厶, et ainsi de
  suite, **77 composants en 8 paliers** sur le contenu du 6 décembre ;
- chaque composant garde ses kanji dans l'ordre de `kanji.json` (le mot le plus fréquent d'abord) et ceux où il est
  l'élément sonore (`phon`).

`python3 tools/kanji/build_atelier.py --check` échoue si le fichier n'est plus à jour ; la synchronisation du contenu
refait le calcul (`app/content/atelier.py`, la même règle) et arrête une livraison si le fichier est périmé. À relancer
quand des mots apportent de nouveaux kanji (après `build_kanji.py`).

**Les tracés de chaque composant.** `build_kanji.py --groups --kanjivg <clone>/kanji` ajoute à `kanji.json`, sans
KANJIDIC2, pour chaque composant les indices de ses traits (`s`, dans l'ordre KanjiVG) et, pour chaque kanji, tous les
éléments nommés à toute profondeur (`inner`). Les 546 kanji ont leurs groupes (le KanjiVG du jour a les mêmes traits).
L'outil lit maintenant les deux espaces de noms de KanjiVG (`http://kanjivg.tagaini.net` des anciennes versions,
`https://kanjivg.tagaini.net/` des nouvelles). Un kanji dont KanjiVG diffère perd ses groupes : l'écran le dessine
alors tout à l'encre, et ses parties disent où est le composant.

## Les parties écrites à la main

`backend/content/kanji/atelier-notes.json`, relu par Brian dans la PR :

- `aside` : les composants mis de côté, avec la raison montrée nulle part mais gardée pour la relecture : les traits
  seuls (一 丿 丶 乙), les formes sans sens stable (二 十 亠 乂 𠂊 ⺕ 𠦝 卜) et 人 en chapeau (今, 会, 全 : presque
  jamais une personne ; la personne, c'est 亻).
- par composant, tout facultatif :
  - `from` : sa forme pleine (水 pour 氵, 人 pour 亻, 手 pour 扌, 火 pour 灬, 示 pour 礻...) ;
  - `origin_fr` / `origin_en` : une phrase d'origine **seulement quand le dessin parle vraiment** (氵 : trois gouttes ;
    門 : un portail à deux battants ; 貝 : un coquillage qui servait de monnaie) ; rien quand on n'est pas sûr
    (厶, 乍, 甬, 昜, 开, 冂, 夂, 寸, 尸 n'ont pas d'origine) ;
  - `traps` : des pièges honnêtes, de trois sortes : `sound` (là pour le son : 寺 dans 時 持 待 特 侍, 青... ; 工, 皮,
    反, 者, 乍, 甬, 昜), `drift` (le sens a bougé ou ce n'est qu'une forme : 云 dans 会 伝 転 芸, simplifications de 會 傳
    轉 藝 ; 米 dans 来 ; 頁 qui veut dire « page » seul mais « tête » en composant), `lookalike` avec `with` (氵 / 冫,
    礻 / 衤, ⻖ / ⻏, 口 / 囗, 日 / 曰 / 目, 土 / 士, 木 / 禾, 夕 / タ, 月 lune / 月 chair 肉, 王 / 玉) ;
  - `clear` : des kanji dont le sens suit ce composant (海, 池, 湖 pour 氵) ; `opaque` : des kanji où il ne le suit pas
    (法, 決, 治 pour 氵). Ils décident de l'explication après une devinette.

Règle d'écriture : une affirmation seulement quand elle est sûre ; dans le doute, dire moins. Pas de tiret cadratin.
Le vérificateur (`app/content/atelier.py`, dans la synchronisation) refuse : un composant hors du chemin, une clé
inconnue, un texte sans sa paire fr/en ou de plus de 280 caractères, un tiret cadratin, une sorte de piège inconnue,
un kanji `clear` ou `opaque` qui n'est pas un des kanji du composant, un kanji à la fois `clear` et `opaque`, une note
sans origine ni piège.

## Les astuces (moyens mnémotechniques)

Demandées par Brian : de petits trucs pour retenir et interpréter. Toutes **originales**, écrites pour Akane avec ses
propres mots-clés (`meanings.json`, `keywords.json`) ; aucune n'est reprise de *Remembering the Kanji* (Heisig),
WaniKani, KanjiDamage ou d'un autre recueil publié, ni de leurs listes de mots-clés. Elles sont toutes dans la PR pour
la relecture de Brian.

- **Par composant** (`trick_fr` / `trick_en` dans `atelier-notes.json`, les 77) : une image d'une phrase sur sa forme
  et son mot-clé (« Trois gouttes qui glissent le long du bord gauche, comme sur une vitre. »). Montrée sous l'origine,
  dans un encadré doré titré **« Astuce · Un truc pour s'en souvenir, pas son histoire »** : elle ne passe jamais pour
  de l'étymologie. Quand l'origine vraie parle déjà, l'astuce reste courte.
- **Par kanji** (`atelier-stories.json`, 97 kanji : ceux que montrent par défaut les leçons des paliers 1 et 2) : une
  histoire d'une phrase qui relie les mots-clés de ses parties au sens du kanji, la méthode d'analyse en composants
  (« Chaque 毎 goutte d'eau 氵 finit dans la mer. »), avec l'étiquette « Astuce ». Le vérificateur exige que l'histoire
  nomme une de ses parties (ou le kanji) et que le kanji soit dans le chemin. Les kanji des paliers suivants n'en ont
  pas encore : la leçon montre alors seulement ses parties.
- **Mon histoire** : sous chaque kanji d'une leçon, « Écrire la mienne » ouvre un petit champ (texte simple, 200 signes
  au plus, espaces repliés) ; une fois gardée, elle s'affiche à la place de celle d'Akane, étiquetée « Mon histoire »,
  avec « Modifier » et « Reprendre celle d'Akane » (un texte vide l'efface). Table `kanji_stories` (une ligne par
  apprenant et kanji), privée comme Mes erreurs : jamais montrée à un autre, jamais envoyée au résumé de nuit, effacée
  avec le compte (`test_admin_delete.py`). `PUT /api/atelier/stories/{kanji}` `{text}` -> `{kanji, own_story}` (404
  hors du chemin, 422 au-delà de 200 signes, 403 éteint).

## La leçon (2 à 3 minutes)

`components/atelier/AtelierLesson.jsx`, les mêmes cartes de papier découpé que les jumeaux :

1. **Le composant** : grand, en vermillon sur papier, son mot-clé, sa forme pleine (水 → 氵), le nombre de kanji
   d'Akane où il entre, son origine s'il en a une, son astuce.
2. **Ses kanji** : 3 à 5, ceux que l'apprenant a déjà rencontrés d'abord (un mot qui l'a dans une carte de sens
   donnée), puis les plus fréquents. Chacun dessiné depuis ses traits KanjiVG, ceux du composant en vermillon, les
   autres à l'encre pâle ; son sens ; ses parties en pastilles (le composant en vermillon, l'élément sonore marqué
   « (son) ») ; un mot d'Akane qui l'écrit ; son histoire (celle d'Akane, ou la mienne). Puis les pièges, et les
   crédits KanjiVG et KANJIDIC2.
3. **À toi** : 4 questions, avec le même vert et rouge que partout (`lib/choice.js`, une phrase dans une région vive) :
   - *repérer* : « Lequel contient 氵 (eau) ? » parmi 4 kanji ; les leurres ne contiennent jamais le composant, même
     caché plus profond (`inner` : jamais 語 pour 口), et un leurre porte son sosie quand il en a un (冷 ou 冬 pour 氵) ;
   - *deviner* : un kanji **pas encore montré**, ses parties avec leurs mots-clés, 4 sens au choix ; la réponse dit
     pourquoi : « le composant se voit dans le sens » (`clear`), « ici, le composant donne le son ; le sens vient de
     l'autre partie » (le composant est l'élément sonore de ce kanji), « celui-ci ne suit pas ses parties, il se retient
     tel quel » (`opaque`), sinon le sens seul ; la devinette prend un kanji `clear` d'abord, sinon un kanji neutre ;
   - *associer* : le composant et 4 mots-clés (des composants voisins dans le chemin) ;
   - *repérer* encore, sur un autre kanji.
4. **Le résultat** : « Tout juste. On le revoit dans 3 jours. » ou « On le revoit demain, pour bien l'ancrer. »

Chaque réponse est jugée par le serveur (`POST /api/atelier/check`, rien d'enregistré), puis le tour entier est jugé à
nouveau et gardé (`POST /api/atelier/rounds`). Les questions sont refaites à l'identique à partir de l'apprenant, du
composant, de la graine (le jour de Paris) et de la sorte : `GET` ne donne jamais la bonne réponse.

**La révision** (un composant déjà appris) : un rappel (le composant, sa forme, ses pièges), puis 3 questions
(repérer, deviner, associer) sur tous ses kanji. Sur demande, « Revoir la leçon » la rejoue en entier.

## Le calendrier

Comme les jumeaux, à part de FSRS (aucune carte touchée) : table `component_progress` (une ligne par apprenant et
composant : `step`, `due`, `learned_at`), paliers de 1, 3, 7, 14 et 30 jours. Un tour sans faute monte d'un palier (la
première fois : 3 jours) ; une erreur ramène à 1 jour. Chaque leçon ou tour est gardé dans `component_rounds`
(`kind` lesson, review ou skip, `source` session ou practice, les réponses jugées), événement serveur `atelier_round`.
Migration `0036` (`component_progress`, `component_rounds`, `kanji_stories`) : trois tables neuves, que la version
précédente ne lit jamais. Numérotée après le `0035` du parcours d'écriture (PR #62) ; chaînée sur `0034` tant que ce
dernier n'est pas sur main, à rechaîner sur `0035` quand il arrive (une ligne, et le test de la chaîne).

## Dans la séance, et à la demande

- **Dans la séance** : au plus **une leçon ou une révision par jour de Paris**, après les cartes, le carnet de Kon et
  les jumeaux, avant la fin. Une révision due passe d'abord (la plus ancienne), sinon la leçon suivante du chemin, dans
  l'ordre, pour tout le monde. « Pas aujourd'hui » (`POST /api/atelier/later`) la remet au lendemain sans toucher au
  calendrier. Le crochet dans `Session.jsx` tient en quelques lignes (`components/atelier/SessionAtelier.jsx` : le
  `GET /api/atelier/today`, la leçon chargée dans son propre morceau seulement quand il y en a une), pour ne pas gêner
  la reprise de séance après rechargement (branche `seance-reprise`).
- **À la demande** : Pratiquer › « L'atelier des composants » (`#/atelier`) : le chemin par palier, une barre par palier,
  chaque composant appris, à revoir ou nouveau, la prochaine leçon en or, un bouton pour ce que la séance proposerait.
  Toutes les leçons sont ouvertes, même en avance (`#/atelier/<composant>`, une activité sans barre). Sur la page d'un
  kanji, un composant du chemin offre « Sa leçon à l'atelier ».

## API

Tout sous l'interrupteur `atelier` (403 éteint, sauf `today` qui répond `{round: null}`) :

- `GET /api/atelier/today` : la leçon ou le tour de la séance, ou `null` ;
- `GET /api/atelier` : les paliers, `next`, `due`, `learned`, `total`, `today` ;
- `GET /api/atelier/{composant}?kind=lesson|review` : une leçon (jamais apprise, ou demandée) ou un tour (404 inconnu) ;
- `POST /api/atelier/check` `{component, seed, kind, id, choice}` -> `{ok, answer, why}` (422 question ou option inconnue) ;
- `POST /api/atelier/rounds` `{component, seed, kind, source, answers: [{id, choice}]}` -> `{correct, total, step,
  interval_days, due}` (chaque question une fois, 422 sinon) ;
- `POST /api/atelier/later` `{component}` -> 204 ;
- `PUT /api/atelier/stories/{kanji}` `{text}` -> `{kanji, own_story}`.

Le chemin a la forme `{"paliers": [{"n", "components": [...]}]}`, celle que lit le parcours d'écriture de la PR #62
(`writing_path._atelier_paliers`).

Budgets de service (`tools/qos/backend-budget.json`, jeu lourd, PostgreSQL) : `today` 32 ms au p95 pour un budget de
100, le tour d'un composant 25 ms (100), la vue d'ensemble 11 ms (50).

## Le résumé de nuit

Trivial, donc fait : `get_learner_digest` gagne `atelier` `{learned, total, due: [composants], next}` (des caractères
de composants et des nombres seulement), `null` si l'apprenant a éteint l'atelier ; les événements `atelier_round`
comptent dans `usage_14d`. Les consignes de la boucle de nuit n'en parlent pas encore : à proposer à la prochaine revue
hebdomadaire.

## Mesures

Écran `Atelier` 9,9 Ko gzip (budget par défaut 40), la leçon dans son propre morceau (4,6 Ko de JS et 1,4 Ko de CSS),
chargée par la séance seulement quand il y a une leçon ; premier chargement +0,6 Ko (la fiche du Labo et deux lignes de
Pratiquer).

## Ce qui reste

- Les histoires des kanji des paliers 3 à 8 (environ 250 kanji) restent à écrire, au même format.
- Les composants dans 2 kanji (85 de plus) ne sont pas dans le chemin ; ils pourraient former un palier « bonus ».
- Une démo dans le Labo (comme les jumeaux) n'est pas faite.
- La suggestion « Et maintenant ? » de découvrir l'atelier n'est pas ajoutée : la séance le propose déjà chaque jour.
