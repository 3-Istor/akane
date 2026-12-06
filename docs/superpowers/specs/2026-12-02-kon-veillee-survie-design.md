# Kon apprend, la veillée, l'expédition survie : trois tests du Labo

2 décembre 2026. Trois idées de `docs/research/2026-12-02-idees-hors-norme.md` (n° 6, 4 et 8) passent de « Bientôt » à « En test ». Chacune a son interrupteur par apprenant (`users.flags`, allumé par défaut), sa fiche avec démo au Labo et ses événements en liste blanche. Ni série, ni points, ni classement, ni IA à l'exécution.

## 1. Kon apprend aussi (`kon_learns`)

**Preuve.** Effet protégé : des élèves font plus d'efforts pour leur agent élève que pour eux-mêmes (Chase, Chin, Oppezzo et Schwartz 2009) ; apprendre pour enseigner, g = 0,50, enseigner ensuite g = 0,84, peu d'études (Kobayashi 2019). Garde-fou de la recherche : ne montrer une faute que sur un mot déjà connu, jamais sur un mot neuf, et toujours finir sur la forme juste.

**Ce qui est fait.**
- `GET /api/kon/mistake` choisit une des erreurs récentes de l'apprenant dans `answer_logs` (ses propres réponses tapées aux cartes de lecture) : verdict `wrong` ou `close`, entre 1 et 30 jours (jamais une erreur du jour même, dont la correction vient d'être vue). Ordre : erreur dorée (sûr et faux) d'abord, puis confusion avec un autre mot (`confused_with_item_id`), puis lecture mal tapée ; à type égal, les mots que l'apprenant a réussis depuis passent devant (il « connaît » la forme juste), puis les plus récentes. Un mot corrigé avec Kon dans les 7 derniers jours est sauté.
- Une seule fois par jour de Paris (un événement `kon_lesson` du jour suffit à dire « déjà fait ») ; sinon, ou sans erreur, ou interrupteur éteint : `{"mistake": null}` et rien ne s'affiche.
- La réponse donne le mot, la lecture fausse de Kon, la bonne lecture, trois choix mélangés (bonne, celle de Kon, et une troisième : la lecture du mot confondu, ou une variante voisine). Les lectures du mot sont celles de l'apprenant lui-même : rien n'est caché.
- Dans la séance, après la dernière carte et avant la fin, le cahier de Kon s'ouvre : « J'ai écrit ça… c'est bien ça ? ». L'apprenant touche la bonne lecture ou la tape. Kon réagit avec chaleur dans les deux cas et lit la forme juste (audio du mot). Le bouton « Pas maintenant » passe sans rien enregistrer.
- `POST /api/kon/lessons {answer_id, typed}` juge côté serveur (mêmes règles que les cartes : `kana.verdict`) et enregistre un événement `kon_lesson` (`feature: kon_learns`, props : type d'erreur, verdict, via choix ou saisie). 404 pour une réponse d'un autre apprenant.

**Décision FSRS : aucune note.** Corriger Kon est un rappel léger, en partie de la reconnaissance (trois choix). Le faire compter comme une révision fausserait la stabilité de la carte, qui a déjà sa date ; et une erreur ici ne doit pas punir la carte. Le résultat est gardé comme événement, pour mesurer : exactitude sur les mots travaillés avec Kon contre les autres erreurs (recherche, idée 6, « Mesure »). Pas de nouvelle table.

## 2. La veillée de Kon (`vigil`)

**Preuve.** Mazza et al. (2016) : apprendre le soir, dormir, réapprendre le matin : 10 mots sur 16 contre 7,5, réapprentissage en 3 essais au lieu de 6, avantage à une semaine et jusqu'à six mois. Garde-fou : ne pas en faire une obligation, ne pas compter pour l'objectif 5/7.

**Ce qui est fait.**
- `GET /api/vigil` : disponible après 18 h (Europe/Paris), seulement si la séance du jour est faite, et pas encore faite ce soir. Les mots du soir : ceux vus pour la première fois aujourd'hui (première révision, depuis l'état d'apprentissage : un mot marqué connu au placement n'est pas nouveau) et ceux ratés aujourd'hui (note « À revoir »), 20 au plus, sans aucun mot nouveau. Rien à revoir : pas de veillée.
- L'accueil montre alors une petite carte calme « La veillée de Kon · 3 min, si tu veux », avec « Pas ce soir » qui la range jusqu'au lendemain (sur l'appareil). Aucune notification, aucun rappel, rien si la séance n'est pas faite.
- `#/veillee` : on feuillette les mots, recto puis verso (lecture, sens, audio), sans note. À la fin, Kon s'endort : « On les revoit demain matin ». `POST /api/vigil` enregistre la veillée (table `vigils`, une par apprenant et par jour, avec les ids des mots) et un événement `vigil_done`.
- Le lendemain : `GET /api/vigil` renvoie `morning` (les mots de la veillée d'hier) tant que la séance du jour n'est pas faite et que le réveil n'a pas eu lieu. La séance commence par un « réveil » d'une minute : les mêmes mots feuilletés, avant les cartes ; `POST /api/vigil/morning` le marque fait (événement `vigil_wake`). Et `POST /api/session/start` place en tête les cartes dues de ces mots : c'est le « réapprendre le matin » de l'étude.
- Les serveurs dorment de 1 h à 6 h : la veillée se fait avant 1 h, ce qui va avec « le soir ».

**Mesure (plus tard).** L'étude compare des mots revus en veillée à des mots du même jour non revus ; un tirage par mot privera Brian d'une partie de la veillée, donc il n'est pas fait dans ce premier test. Les ids gardés dans `vigils` permettent de comparer après coup le rappel du matin aux jours sans veillée.

## 3. L'expédition survie (`survival`)

**Preuve et garde-fou.** Lee (2023) : ce qui prédit l'apprentissage incident en jeu, c'est l'importance du mot pour le jeu (saillance), avec l'intérêt du joueur. deHaan, Reed et Kuwada (2010) : ceux qui jouent retiennent moins que ceux qui regardent (charge de l'interaction). D'où : préparer les mots avant de jouer, choisir des mots dont le jeu a besoin. Sundqvist (2019) est corrélationnel.

**Ce qui est fait.**
- Un paquet de mots écrit pour Akane, `backend/content/packs/survie.json` (80 entrées, original) : blocs et matériaux, outils et objets, créatures, actions, fabrication, menus, nuit et danger. Chaque entrée est soit un mot nouveau (même forme que `words/*.json`), soit une référence à un mot existant (`{"ref": "ki", "group": "blocs"}`) pour ne pas doublonner. `in_game: true` seulement pour les mots dont je suis sûr qu'ils s'affichent tels quels dans l'interface japonaise du jeu (作業台, かまど, 松明, 丸石, 石炭, 棒, チェスト, ベッド, 難易度…) ; aucune chaîne du jeu n'est inventée, et la plupart des entrées n'ont pas la marque. Les 48 marques ont été vérifiées le 2 décembre 2026 dans le fichier de langue `ja_jp.json` de l'édition Java (miroir GitHub `Maxlego08/Minecraft-lang-files`) : le mot s'y lit seul ou dans un nom plus long (`オークの原木`, `鉄インゴット`, `言語設定…`, `セーブしてタイトルへ戻る`). Les animaux y sont en katakana (`ブタ`, `ヒツジ`, `ニワトリ`, `オオカミ`, `ウシ`, `リンゴ`) : ces entrées du kit, en kanji ou en hiragana, n'ont pas la marque, et l'écran le dit.
- La synchro (`app.content.sync`) charge les mots nouveaux comme des `items` de `kind = "pack"` (tags `pack-survie`, `survie-<groupe>`). Ils restent hors du flux normal : les mots nouveaux du jour, le test de placement et les distracteurs du pré-test ne prennent que `kind = "word"`.
- `GET /api/survival` : le paquet par groupe, avec pour chaque mot s'il est déjà dans les révisions de l'apprenant. `POST /api/survival/words {slugs}` les ajoute comme les mots d'une histoire : cartes de sens réparties à partir de demain, 3 par jour, qui comptent dans le quota du jour (`placement.story_word_due`). Le premier kit (la première nuit, 15 mots) tient en cinq jours : les « cinq jours de mots de survie » de la recherche.
- Le carnet de bord : après une partie, trois mots rencontrés (tapés librement, 20 caractères chacun) et une ligne de note (200 caractères). Un mot qui correspond à un mot du paquet ou du vocabulaire (écriture ou lecture) est relié et affiché avec son sens. Privé : `GET /api/survival/log` ne rend que les entrées de l'apprenant, `DELETE /api/survival/log/{id}` répond 404 pour celles d'un autre. Table `expedition_logs`. Événements `survival_add` et `expedition_log` (sans le texte).
- Interrupteur éteint : `GET /api/survival` renvoie `on: false`, l'écran le dit avec un lien vers le Labo, et ajouter des mots ou une entrée répond 409. Les entrées déjà notées restent lisibles et effaçables par leur auteur.
- Mode d'emploi court : passer le jeu en 日本語 (Options, puis Langue ; sur Java, le bouton globe de l'écran titre). Aucune option « 日本語 (ひらがな) » n'est mentionnée : le fichier de langue et la liste des langues de Java n'ont qu'un seul japonais, `ja_jp`.
- Direction artistique : un campement éclairé à la lanterne dessiné en blocs, dans les couleurs d'Akane (papier, vermillon, encre), sans logo ni personnage du jeu.

## Migration

`0014_kon_veillee_survie` (additive) : tables `vigils` et `expedition_logs`. `down_revision = "0012"` pour l'instant : un autre lot ajoute 0013 en parallèle, la chaîne sera refaite à la fusion (0014 sur 0013). L'ancienne version ne lit pas ces tables. Les mots du paquet arrivent par la synchro, pas par la migration.

## Ce qui n'est pas fait

- Phrases fausses complètes dans le cahier de Kon (particules, conjugaisons) : il faudrait les préparer la nuit et les vérifier. Ici Kon ne se trompe que de lecture, avec les vraies erreurs de l'apprenant.
- Histoire de la semaine « la nuit de Kon dans la grotte » avec les mots du paquet, variante Pokémon.
- Tirage par mot pour mesurer la veillée.
