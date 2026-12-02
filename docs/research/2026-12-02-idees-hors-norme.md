# Akane : idées hors norme, empruntées à d'autres domaines

Recherche du 2 décembre 2026. But : trouver des mécanismes démontrés (méta-analyses, essais contrôlés, effets répliqués) qui ont fait leurs preuves ailleurs (musique, aviation, médecine, phonétique, sommeil, jeu vidéo, économie comportementale) et les porter dans Akane, dans l'univers de Kon et du sanctuaire.

Ce document complète `docs/research/idees-recherche.md` sans le répéter. Ce qui est déjà en place ou prévu (rappel actif, FSRS, cartes de lecture, pièges, quiz après l'histoire, pré-test, kanji par composants, stylet, accent tonal dessiné, jours à thème, voix par personnage, histoires préparées la nuit) n'est repris que pour l'approfondir.

Pour chaque idée : le mécanisme et ses preuves, le domaine d'origine, ce que ça donne dans Akane, ce qu'on mesure pour savoir si ça marche, le risque et le coût. Le classement multiplie trois estimations : gain d'apprentissage attendu, plaisir, faisabilité dans l'architecture actuelle (pas d'IA à l'exécution, contenu préparé hors ligne, audio VOICEVOX généré à l'avance, un seul apprenant).

Une remarque sur le profil de Brian, qui traverse tout le document : il est dysorthographique. Le japonais tapé au clavier passe par la saisie en kana, et la revue de Kormos et Indrarathne (2025) rappelle que les difficultés d'apprentissage spécifiques touchent l'apprentissage des langues de façon variable selon la tâche (https://www.cambridge.org/core/product/0C9E668335349E90C19D16F6B0F27D69). Les idées ci-dessous privilégient donc l'oreille, le geste, la reconnaissance rapide et le retour ciblé, et évitent de punir une faute de frappe comme une faute de connaissance.

---

## Classement

| # | Idée | Domaine d'origine | Gain | Plaisir | Faisabilité |
|---|------|-------------------|------|---------|-------------|
| 1 | L'erreur dorée (pari de confiance) | Métacognition | fort | fort | facile |
| 2 | Le dojo de l'oreille (entraînement phonétique à voix multiples) | Phonétique expérimentale, formation de l'oreille musicale | fort | moyen | moyen |
| 3 | L'indice avant la réponse (seconde chance guidée) | Acquisition des langues, retour correctif | fort | moyen | facile |
| 4 | La veillée de Kon (révision du soir, réapprentissage du matin) | Science du sommeil | fort | moyen | facile |
| 5 | Les furigana qui s'effacent | Étayage dégressif (Satori Reader) | moyen à fort | fort | facile |
| 6 | Kon apprend aussi (effet protégé) | Agents pédagogiques, apprendre en enseignant | moyen à fort | fort | moyen |
| 7 | La chasse aux lucioles (modules d'apprentissage perceptif) | Aviation, dermatologie, mathématiques | fort | fort | moyen |
| 8 | Expédition survie (Minecraft ou Pokémon en japonais, préparé) | Jeu vidéo et vocabulaire incident | moyen | très fort | moyen |
| 9 | Le mystère du jour (curiosité et reprise) | Neurosciences de la curiosité | moyen | fort | facile |
| 10 | Des phrases sur moi (auto-référence) | Psychologie de la mémoire | moyen | moyen | facile |
| 11 | Les blocs tout faits (séquences figées et particules collées au verbe) | Linguistique de corpus | moyen | moyen | facile |
| 12 | Les familles qui chantent pareil (composants phonétiques des kanji) | Expertise et chunking (échecs) | moyen | moyen | moyen |
| 13 | Pas de cousins le même jour (anti-regroupement sémantique) | Psycholinguistique | moyen | neutre | facile |
| 14 | Le taux juste (environ 85 % de réussite) | Apprentissage automatique et humain | moyen | fort | facile |
| 15 | Le mime de Kon (geste pour les verbes) | Cognition incarnée | moyen | moyen | facile |
| 16 | La main qui dessine le ton | Phonétique, tons du mandarin | moyen | moyen | facile |
| 17 | À voix haute, une fois sur trois (effet de production) | Psychologie de la mémoire | faible à moyen | neutre | facile |
| 18 | Le chant du dimanche | Musique et mémoire verbale | moyen | fort | moyen |
| 19 | Les lanternes déjà allumées (progrès offert honnête) | Économie comportementale | faible | moyen | facile |
| 20 | Les dialogues à embranchements préparés la nuit | IA éducative 2024-2026 | moyen | fort | moyen à gros |
| 21 | La salle d'essai façon Portal (règle découverte avant d'être expliquée) | Game design | faible à moyen | fort | moyen |
| 22 | Le plaisir couplé (regroupement de tentation) | Économie comportementale | faible | moyen | facile |
| 23 | La relecture chronométrée | Didactique de la lecture | faible | moyen | facile |

---

## 1. L'erreur dorée (pari de confiance)

- **Mécanisme et preuves.** L'effet d'hypercorrection : une erreur commise avec une forte confiance, puis corrigée, est mieux corrigée qu'une erreur hésitante. Kulhavy l'a remarqué en 1977, Butterfield et Metcalfe l'ont nommé en 2001 ; la surprise d'avoir eu tort renforcerait l'encodage de la correction (synthèse : https://en.wikipedia.org/wiki/Hypercorrection_(psychology) ; Butterfield et Metcalfe 2006 : https://link.springer.com/content/pdf/10.1007/s11409-006-6894-z.pdf). Nuance importante : Butler, Fazio et Marsh (2011) montrent que l'effet dure une semaine, mais que les erreurs sûres reviennent plus souvent que les autres quand la bonne réponse est oubliée (https://pubmed.ncbi.nlm.nih.gov/21989771/). Une étude en classe (horticulture, 2018) trouve un effet fort, plus fort chez ceux qui ont plus de connaissances préalables (même synthèse).
- **Domaine d'origine.** Métacognition, éducation.
- **Dans Akane.** Sur les cartes tapées, avant de valider, Brian touche une des deux lanternes : « sûr » ou « je tente ». Quand une réponse « sûre » est fausse, la carte s'allume en or : Kon ouvre grand les yeux, le sanctuaire tinte, et la correction s'affiche en grand avec l'audio. C'est une « erreur dorée », rangée dans un petit carnet sur l'autel. Parce que ces erreurs reviennent après une semaine, la carte est reprogrammée plus tôt que FSRS ne le ferait (par exemple J+1 puis J+3, avant de rendre la main à FSRS). Le carnet des erreurs dorées devient aussi la matière première des pièges (déjà prévus) et de l'idée 6.
- **Mesure.** Taux de bonnes réponses à J+1 et J+7 sur les erreurs dorées, comparé aux erreurs hésitantes ; courbe de calibration (part de « sûr » justes) semaine après semaine.
- **Risque et coût.** Petit coût (un tap, un champ en base). Risque : un geste de plus ralentit la révision ; le limiter aux cartes tapées et le rendre facultatif après quelques semaines si la calibration est bonne.

## 2. Le dojo de l'oreille (entraînement phonétique à voix multiples)

- **Mécanisme et preuves.** L'entraînement phonétique à haute variabilité (HVPT) : on écoute des paires minimales prononcées par plusieurs voix, on choisit, on reçoit un retour immédiat. La méta-analyse d'Uchihara, Karas et Thomson (2025, 79 études) trouve un effet moyen à fort (g = 0,92 avant/après, g = 0,67 contre groupe témoin), une généralisation partielle à de nouveaux mots et de nouvelles voix, et un gain conservé environ deux mois après ; le nombre de locuteurs et le temps total d'entraînement font partie des modérateurs (https://www.cambridge.org/core/product/6ABB8C1F32D88D53EA8D05A4565E76F6/core-reader). Une autre méta-analyse examine le transfert vers la production (https://www.cambridge.org/core/product/E38D8F5CE65DC708137B0E95F97C6BC7). Pour le japonais : la longueur des voyelles est difficile pour des locuteurs de plusieurs langues, même quand leur langue a des voyelles longues (https://pubs.asha.org/doi/10.1044/2014_JSLHR-S-12-0416) ; voir la bouche du locuteur aide à apprendre ce contraste, voir des gestes de la main n'aide pas (Hirata et Kelly 2010, https://pubs.asha.org/doi/10.1044/1092-4388(2009/08-0243)). Les musiciens perçoivent mieux le timing des consonnes japonaises, comme les consonnes doubles (https://pubmed.ncbi.nlm.nih.gov/21726835/) : c'est bien une affaire d'oreille entraînable.
- **Domaine d'origine.** Phonétique expérimentale, et la logique des exercices d'intervalles des musiciens.
- **Dans Akane.** Un dojo derrière le sanctuaire, ouvert deux minutes par séance. Kon frappe deux fois le tambour, une voix dit un mot, Brian choisit : おばさん ou おばあさん, きて ou きって, ビル ou ビール, きょう ou きよう, びょういん ou びよういん, 橋 ou 箸. Chaque paire est générée la nuit sur la machine de Brian avec plusieurs voix VOICEVOX (personnages différents, hommes et femmes), jamais la même deux fois de suite. On commence par un seul contraste (longueur), on ajoute le petit っ, puis les sons contractés, puis l'accent tonal. Les compagnons rencontrés dans les histoires « prêtent leur voix » au dojo, ce qui donne une raison de les rencontrer.
- **Mesure.** Score de discrimination (d') sur un test AXB avec des mots et des voix jamais entendus à l'entraînement, avant puis toutes les deux semaines ; taux de fautes de longueur et de っ dans les cartes tapées.
- **Risque et coût.** Moyen : générer quelques centaines de paires multi-voix, et afficher le crédit de chaque voix VOICEVOX utilisée (conditions propres à chaque personnage). Pas de vidéo des lèvres pour l'instant, alors que c'est ce qui aide le plus pour la longueur : une piste future.

## 3. L'indice avant la réponse (seconde chance guidée)

- **Mécanisme et preuves.** En classe de langue, les retours qui poussent l'apprenant à se corriger lui-même (« prompts » : indice, question, rappel métalinguistique) ont des effets forts et supérieurs aux reformulations où l'enseignant redonne simplement la bonne forme (méta-analyse de Lyster et Saito 2010, 15 études ; synthèse : https://discovery-pp.ucl.ac.uk/10066737/1/Saito%20AAM%20LIA-Lyster%20%26%20Saito-2010.pdf ; article : https://www.cambridge.org/core/product/4999EE1C8379B2BF026B148EAF373CA1). L'avantage du retour métalinguistique d'Ellis, Loewen et Erlam (2006) apparaît surtout au test différé (même synthèse).
- **Domaine d'origine.** Acquisition des langues secondes.
- **Dans Akane.** Quand Brian tape une réponse fausse, Akane ne montre pas tout de suite la solution. Elle compare sa saisie à la bonne réponse et nomme le type d'écart en une phrase : « il manque une voyelle longue », « petit っ oublié », « bon son, mauvais dakuten », « bonne lecture, autre mot ». Kon pointe la syllabe du museau. Brian a un second essai ; ensuite seulement la réponse s'affiche. Pour un apprenant dysorthographique, c'est aussi une manière de séparer « je ne sais pas » de « j'ai mal tapé ». Les types d'écart nourrissent les pièges.
- **Mesure.** Taux de réussite au second essai ; fréquence du même type d'écart sur quatre semaines ; rétention à J+7 des cartes réussies au second essai contre celles corrigées d'emblée.
- **Risque et coût.** Petit (un comparateur de kana côté backend, déterministe). Risque : la seconde chance compte-t-elle comme réussite pour FSRS ? La traiter comme « difficile », jamais comme « bien ».

## 4. La veillée de Kon (révision du soir, réapprentissage du matin)

- **Mécanisme et preuves.** Mazza et al. (2016) : 40 adultes français apprennent 16 mots swahili-français. Ceux qui apprennent le soir, dorment, puis réapprennent le matin se souviennent de 10 mots sur 16 contre 7,5, réapprennent en 3 essais au lieu de 6, et gardent l'avantage à une semaine (15 contre 11) et jusqu'à six mois (https://www.psychologicalscience.org/news/releases/sleep-makes-relearning-faster-and-longer-lasting.html).
- **Domaine d'origine.** Science du sommeil et de la consolidation.
- **Dans Akane.** Le soir, le sanctuaire passe en lumière de veillée. Une « veillée » de trois minutes, facultative : rappel des mots nouveaux du jour, sans aucun mot nouveau. Le lendemain matin, la séance commence par ces mêmes mots. Kon dort sur la dernière carte et se réveille avec Brian. Les serveurs sont éteints de 1 h à 7 h : la veillée se fait avant, et les réponses partent dès la reprise si besoin.
- **Mesure.** Rappel du matin des mots revus en veillée contre des mots du même jour non revus (tirage aléatoire par mot) ; nombre d'essais pour les remettre au vert.
- **Risque et coût.** Petit. Risque : transformer la veillée en obligation. Elle ne compte pas pour l'objectif 5/7 et n'apparaît que si Brian l'a activée.

## 5. Les furigana qui s'effacent

- **Mécanisme et preuves.** Satori Reader adapte l'affichage à ce que l'apprenant connaît : furigana seulement sur les mots contenant des kanji inconnus, le reste écrit normalement (https://www.satorireader.com/how-it-works). Bunpro règle aussi les furigana selon le niveau WaniKani (https://tofugu.com/reviews/bunpro). Le principe rejoint l'effet de test : quand l'aide disparaît, lire devient un rappel. Preuve directe sur les furigana : je n'ai pas trouvé d'étude contrôlée ; c'est une pratique d'applis aimées, appuyée sur des effets bien établis.
- **Domaine d'origine.** Étayage dégressif, pratique d'applications de lecture.
- **Dans Akane.** Dans l'histoire, chaque mot porte ses furigana tant qu'il n'est pas solide. Quand il devient solide, ses furigana pâlissent puis disparaissent, comme une lanterne qu'on n'a plus besoin d'allumer. Un toucher les fait revenir, et ce toucher est enregistré comme un petit signal d'oubli pour FSRS. Le sanctuaire garde la trace : « Aujourd'hui, 41 mots lus sans aide ».
- **Mesure.** Taux de touchers sur les mots solides (attendu bas) ; corrélation entre touchers et échecs en révision ; part du texte lue sans furigana au fil des semaines.
- **Risque et coût.** Petit (l'état FSRS est déjà connu au moment de servir l'histoire). Risque : un mot solide à l'oral mais pas en kanji ; distinguer l'état « lecture » de l'état « sens » si les cartes de lecture le permettent.

## 6. Kon apprend aussi (effet protégé)

- **Mécanisme et preuves.** Chase, Chin, Oppezzo et Schwartz (2009) : des élèves font plus d'efforts pour apprendre quand c'est pour leur agent élève (« teachable agent ») que pour eux-mêmes, c'est l'effet protégé (https://link.springer.com/doi/10.1007/s10956-009-9180-4). Kobayashi (2019) réanalyse les études sur « apprendre pour enseigner » : étudier en s'attendant à enseigner donne g = 0,50, et enseigner ensuite en face à face g = 0,84, avec peu d'études et des exceptions (https://www.frontiersin.org/articles/10.3389/fpsyg.2018.02755/pdf).
- **Domaine d'origine.** Agents pédagogiques, apprentissage par l'enseignement.
- **Dans Akane.** Kon apprend le japonais des humains et se trompe exactement là où Brian s'est trompé (carnet des erreurs dorées, pièges). Deux fois par semaine, Kon montre son cahier : trois phrases, dont certaines fausses (« きのう、がっこうに いきます »). Brian entoure l'erreur et tape la correction ; Kon remercie et retient. Le jeudi, Kon annonce : « Demain, tu m'expliques は et が » : l'attente d'enseigner fait partie de l'effet. Toujours terminer sur la forme juste, lue à voix haute.
- **Mesure.** Exactitude sur les pièges travaillés avec Kon contre les pièges non travaillés ; temps passé volontairement dans le cahier.
- **Risque et coût.** Moyen : les phrases fausses sont fabriquées la nuit à partir des erreurs réelles, avec vérification. Risque : exposer à des formes fausses ; ne montrer une faute que si Brian la connaît déjà, jamais sur un mot neuf.

## 7. La chasse aux lucioles (modules d'apprentissage perceptif)

- **Mécanisme et preuves.** Les modules d'apprentissage perceptif de Kellman : des séries rapides de classifications sur de nombreux exemples variés, avec retour immédiat, pour apprendre à « voir » une structure sans règle explicite. En dermatologie et histopathologie, des étudiants en médecine atteignent le critère en 15 à 35 minutes, avec des effets d'environ 1,0 à 1,5 sur des cas nouveaux et un temps de classification réduit de 53 % ; en aviation, des novices entraînés moins d'une heure égalent des pilotes de 1 000 heures sur la lecture d'instruments ; en algèbre, la justesse passe de 57 % à 85 % en deux séances de 40 minutes, gain conservé deux semaines (Kellman et Massey 2013, https://kellmanlab.psych.ucla.edu/wp-content/uploads/sites/357/2025/09/kellman_massey_2013.pdf).
- **Domaine d'origine.** Aviation, médecine, mathématiques.
- **Dans Akane.** Au crépuscule, des lucioles volent autour du torii, chacune porte un mot ou une phrase courte. Soixante secondes, une seule question par manche : « verbe en -る ou en -う ? », « lecture on ou kun ? », « は ou が ici ? », « ce kanji parle-t-il d'eau (氵) ? ». Brian tape à gauche ou à droite, très vite. Les exemples changent sans cesse ; la difficulté s'adapte. Ce n'est pas du rappel (les cartes s'en chargent) mais de la reconnaissance éclair de motifs, celle qui rend la lecture fluide.
- **Mesure.** Justesse et temps de réponse sur des exemples jamais vus ; transfert : vitesse de lecture des histoires.
- **Risque et coût.** Moyen (un mini-jeu, des banques d'exemples générées hors ligne). Risque : glisser vers le jeu de reconnaissance qui remplace le rappel, déjà signalé comme fausse bonne idée ; le limiter à une manche par séance.

## 8. Expédition survie (Minecraft ou Pokémon en japonais, préparé)

- **Mécanisme et preuves.** L'idée de Brian (il a appris l'anglais avec les objets de Minecraft) a des appuis et une mise en garde. Chez des adolescents suédois, le temps de jeu en anglais est associé à un meilleur vocabulaire, mais c'est corrélationnel (Sundqvist 2019, https://scholarspace.manoa.hawaii.edu/handle/10125/44674). Lee (2023), avec le jeu narratif *Her Story* : 53 % de gain de vocabulaire, 5 % d'oubli ; ce qui prédit l'apprentissage n'est pas la fréquence des mots mais leur importance pour le jeu (saillance), avec l'intérêt du joueur (https://www.cambridge.org/core/journals/recall/article/factors-affecting-incidental-l2-vocabulary-acquisition-and-retention-in-a-gameenhanced-learning-environment/429D5D5AF1E567164C49C70CE3DB05DC). La mise en garde : deHaan, Reed et Kuwada (2010) trouvent que ceux qui jouent retiennent nettement moins de vocabulaire que ceux qui regardent jouer, à cause de la charge cognitive de l'interaction (https://www.lltjournal.org/item-detail/543/ ; résumé des éditeurs : https://core.ac.uk/download/84321201.pdf). Une étude de 2025 porte sur Minecraft et le vocabulaire incident d'enfants apprenant l'anglais (https://ouci.dntb.gov.ua/works/4M0ooEB7). Conclusion : préparer les mots avant de jouer, et choisir des mots dont le jeu a besoin.
- **Ressources.** jpdb.io liste environ 300 entrées de vocabulaire pour les objets de Minecraft, avec leur fréquence dans le jeu : 矢, 弓, 骨, 種, パン, チェスト, バケツ, 牛肉, 生, 染料… (https://jpdb.io/video-game/7566/minecraft/3/items/vocabulary-list). Pokémon Épée et Bouclier proposent un japonais tout en kana (hiragana et katakana) ou avec kanji (https://nintendosoup.com/?p=158127), idéal au niveau N5. Des jeux faits pour apprendre existent aussi : *Learn Japanese To Survive! Hiragana Battle* (91 % d'avis positifs sur 1 744, https://store.steampowered.com/app/438270) et *Wagotabi*, un RPG au Japon avec répétition espacée intégrée (https://store.steampowered.com/app/2701720/Wagotabi).
- **Domaine d'origine.** Jeu vidéo commercial, apprentissage incident du vocabulaire.
- **Dans Akane.** Un arc « Carnet de survie de Kon ». Avant la première partie, cinq jours de séances normales dont les mots nouveaux sont ceux de la première nuit en survie : 木 (bois), 作業台, かまど, 松明, 石炭, 丸石, ツルハシ, 剣, 斧, ベッド, 夜, ゾンビ, クモ, 危ない, 作る, 掘る, 置く (les noms exacts sont à vérifier dans le jeu réglé en 日本語 et à extraire du fichier de langue). Puis l'expédition : Brian joue en japonais, hors d'Akane, autant qu'il veut. Au retour, le « journal de bord » d'Akane demande trois choses fabriquées, tapées en kana (« たいまつを つくった »). Une histoire de la semaine raconte la nuit de Kon dans une grotte avec les mêmes mots. Ensuite viennent les recettes comme grammaire : 「石炭と棒で松明を作る」. Variante Pokémon en mode kana, avec les verbes des combats et des menus.
- **Mesure.** Rappel des mots de l'expédition à J+7 et J+30 contre des mots N5 de même fréquence appris sans jeu ; nombre d'entrées du journal de bord.
- **Risque et coût.** Moyen (extraire et filtrer le vocabulaire, préparer un arc). Risques : le temps de jeu sort des 15 minutes (c'est voulu, mais hors compteur) ; Minecraft en japonais est plein de kanji et de katakana d'emprunt peu utiles à N5, d'où le tri par utilité. Jouer sans préparation serait surtout du plaisir, pas de l'apprentissage (deHaan).

## 9. Le mystère du jour (curiosité et reprise)

- **Mécanisme et preuves.** Gruber, Gelman et Ranganath (2014) : quand la curiosité est éveillée par une question, on retient mieux la réponse, et même des informations sans rapport présentées pendant l'attente, y compris un jour après (https://orca.cardiff.ac.uk/96033). En revanche, l'effet Zeigarnik (mieux se souvenir des tâches interrompues) ne tient pas en méta-analyse ; ce qui tient, c'est l'effet Ovsiankina, la tendance à reprendre une tâche interrompue (Ghibellini et Meier 2025, https://ideas.repec.org/a/pal/palcom/v12y2025i1d10.1057_s41599-025-05000-w.html).
- **Domaine d'origine.** Neurosciences de la curiosité, psychologie de la motivation.
- **Dans Akane.** Avant l'histoire, une question écrite par la conteuse, en français, dont la réponse n'est que dans le texte japonais : « Qu'y a-t-il dans la boîte que grand-mère cache sous l'autel ? ». Certaines histoires se terminent sur une question ouverte, reprise le lendemain : c'est l'envie de reprendre (Ovsiankina) qu'on vise, pas une meilleure mémoire de l'inachevé (Zeigarnik). Les mots nouveaux sont placés dans le passage qui répond à la question, au moment où la curiosité est la plus haute.
- **Mesure.** Rappel des mots placés dans le passage-réponse contre les mots des autres passages ; taux de retour le lendemain d'une histoire suspendue.
- **Risque et coût.** Petit (écriture). Risque : la fausse promesse ; chaque question doit être payée par une vraie réponse, sinon la confiance s'use.

## 10. Des phrases sur moi (auto-référence)

- **Mécanisme et preuves.** L'effet d'auto-référence : une information traitée en rapport avec soi est mieux retenue qu'en traitement sémantique ordinaire ; la méta-analyse de Symons et Johnson (1997) le confirme sur un grand nombre d'études (https://typeset.io/pdf/the-self-reference-effect-in-memory-a-meta-analysis-420gaemnqu.pdf ; synthèse : https://www.Wikipedia.org/wiki/Self-reference_effect).
- **Domaine d'origine.** Psychologie de la mémoire.
- **Dans Akane.** Le vendredi « parler de soi » existe déjà ; on va plus loin. Brian remplit une fois une fiche de vie (le thé du matin, Tang Frères, ce qu'il cuisine, sa ville, ses jeux). Chaque mot nouveau reçoit, en plus de l'exemple neutre, une phrase où il est le sujet : 「ブライアンは 毎朝 お茶を 飲みます」. Préparé la nuit et vérifié comme les histoires. Kon a la même fiche, version renard.
- **Mesure.** Rétention à J+30 des mots avec phrase personnelle contre mots sans (attribution aléatoire).
- **Risque et coût.** Petit. Données personnelles : la fiche reste dans la base d'Akane, jamais dans le bundle public.

## 11. Les blocs tout faits (séquences figées et particules collées au verbe)

- **Mécanisme et preuves.** Les suites de mots fréquentes (collocations, expressions figées) sont traitées plus vite que des combinaisons nouvelles, chez les natifs comme chez les apprenants ; l'effet dépend de la fréquence de la suite et de la force d'association (méta-analyse de Yi et Zhong 2023, 35 études, 130 tailles d'effet, https://core-prod.cambridgecore.org/core/journals/studies-in-second-language-acquisition/article/processing-advantage-of-multiword-sequences-a-metaanalysis/64D9BFF2B458422C8CCE202A520F914A).
- **Domaine d'origine.** Linguistique de corpus, psycholinguistique.
- **Dans Akane.** Les particules, cauchemar classique, s'apprennent collées au verbe : 電車に乗る, 電車を降りる, 友だちに会う, 部屋に入る. La carte demande le bloc entier ; la particule n'est jamais isolée. Les dix expressions de survie (〜てもいいですか, 〜たことがある, よろしくお願いします) sont des « talismans » qu'on accroche au sanctuaire, chacun avec son audio d'un seul souffle.
- **Mesure.** Erreurs de particule dans les cartes tapées et les dialogues, avant et après.
- **Risque et coût.** Petit (repérer les blocs fréquents dans le corpus des histoires).

## 12. Les familles qui chantent pareil (composants phonétiques des kanji)

- **Mécanisme et preuves.** Les experts aux échecs ne voient pas des pièces mais des configurations (« chunks ») qu'ils reconnaissent d'un coup (Chase et Simon 1973, https://andymatuschak.org/prompts/Chase1973.pdf). Pour les kanji, une grande partie sont des composés phono-sémantiques dont un élément indique la lecture on ; une étude sur des apprenants sinophones du japonais montre un effet de consistance de ce composant sur la lecture (https://www.cambridge.org/core/product/3D8611EC3445D7034F54C77A2392AECE/core-reader). Les proportions souvent citées (environ 80 % de composés phono-sémantiques, prédiction exacte bien moins fréquente) viennent de travaux sur le chinois et d'un billet de synthèse, à prendre avec prudence (https://mojimori.app/blog/phono-semantic-compounds-the-80-percent-rule).
- **Domaine d'origine.** Psychologie de l'expertise.
- **Dans Akane.** Complète les kanji par composants déjà prévus, côté son. Dans le ciel du sanctuaire, des constellations : 青 relie 晴, 清, 静, 精 (セイ) ; 寺 relie 時, 持, 待. Quand Brian rencontre un nouveau membre, Kon demande « à ton avis, comment se lit-il ? » avant de montrer la lecture : c'est une prédiction, donc un petit pré-test. Une constellation complète s'allume.
- **Mesure.** Taux de bonnes devinettes de lecture on sur des kanji jamais vus d'une famille connue.
- **Risque et coût.** Moyen (données de composants phonétiques, par exemple KanjiVG ou KRADFILE pour les composants, à annoter). Risque : les exceptions ; montrer la consistance réelle de chaque famille.

## 13. Pas de cousins le même jour (anti-regroupement sémantique)

- **Mécanisme et preuves.** Apprendre ensemble des mots de même catégorie (couleurs, animaux, jours) produit plus d'erreurs d'interférence que des mots sans rapport (Nakata et Suzuki 2018, https://www.cambridge.org/core/product/F58BA8D70385603B9C42E408BFCB8A10). Les manuels font l'inverse depuis toujours.
- **Domaine d'origine.** Psycholinguistique de la mémoire lexicale.
- **Dans Akane.** Les jours à thème restent, mais par scène (une scène de cuisine : 切る, 鍋, 熱い, 塩) plutôt que par catégorie (dix légumes). Le vérificateur de la boucle de nuit refuse de présenter le même jour deux mots nouveaux de la même petite catégorie (月曜日 et 火曜日, あか et あお). Les cousins arrivent à quelques jours d'écart, puis sont confrontés exprès dans l'exercice des mots confondus prévu en v0.2.1.
- **Mesure.** Taux de confusions entre mots d'une même catégorie, avant et après la règle.
- **Risque et coût.** Très petit (une règle dans le vérificateur).

## 14. Le taux juste (environ 85 % de réussite)

- **Mécanisme et preuves.** Wilson, Shenhav et collaborateurs (2019) montrent que, pour une famille d'algorithmes d'apprentissage par gradient sur des tâches de classification binaire, l'apprentissage est le plus rapide quand on échoue environ 15 % du temps (https://pmc.ncbi.nlm.nih.gov/articles/PMC6831579 ; communiqué : https://news.arizona.edu/news/learning-optimized-when-we-fail-15-time). C'est un résultat théorique avec des simulations, pas une loi pour l'humain. La « règle des 4 % » du flow vient de livres grand public et n'a pas d'appui équivalent.
- **Domaine d'origine.** Apprentissage automatique, psychologie de l'apprentissage.
- **Dans Akane.** FSRS vise déjà 90 % de rétention pour les révisions. L'idée concerne le reste de la séance : si Brian réussit plus de 95 % des exercices de la semaine, Akane passe une partie des cartes en production tapée ou retire des furigana ; sous 75 %, elle ralentit les mots nouveaux. Kon le dit simplement : « Le chemin était trop plat, j'ai ajouté une pente. »
- **Mesure.** Taux de réussite hebdomadaire ; mots solides gagnés par minute de séance.
- **Risque et coût.** Petit. Ne pas en faire un dogme : 85 % est un repère.

## 15. Le mime de Kon (geste pour les verbes)

- **Mécanisme et preuves.** La revue de Macedonia (2014) juge l'effet « robuste et bien documenté » : des mots de langue étrangère appris avec un geste iconique sont mieux retenus qu'avec une image ou un geste sans sens, jusqu'à 14 mois ; c'est faire le geste soi-même qui compte, plus que le regarder (https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2014.01467/pdf).
- **Domaine d'origine.** Cognition incarnée, méthode TPR (réponse physique totale).
- **Dans Akane.** Pour les verbes et quelques adjectifs, la carte montre Kon qui mime (飲む : il boit dans un bol, 開ける : il ouvre une porte coulissante). La première fois, Brian refait le geste en disant le mot. Pas de capteur, pas de vérification : la confiance suffit. Le geste revient en indice si Brian bloque.
- **Mesure.** Rétention des verbes appris avec mime contre verbes appris sans (attribution aléatoire).
- **Risque et coût.** Petit (une illustration par verbe, générée par `tools/art/`). Risque : gênant en public ; option « mime intérieur ».

## 16. La main qui dessine le ton

- **Mécanisme et preuves.** Baills et al. (2019), 106 adultes : regarder ou produire des gestes de la main qui suivent la mélodie aide à apprendre les tons et les mots du mandarin, sans différence entre regarder et faire (https://www.cambridge.org/core/product/6BF1D83445A4C9E136CE01F7C53CE193). Mais pour la longueur des voyelles japonaises, les gestes de la main n'aident pas (Hirata et Kelly 2010, voir idée 2).
- **Domaine d'origine.** Phonétique, études sur les tons.
- **Dans Akane.** Complète l'accent tonal dessiné (prévu) : quand la courbe s'affiche, Brian peut la suivre du doigt sur l'écran pendant que l'audio joue (は↗し : pont, は↘し : baguettes). Réservé à la mélodie ; pour la longueur, c'est l'oreille (dojo) qui travaille.
- **Mesure.** Discrimination de paires tonales (橋 et 箸, 雨 et 飴) avant et après.
- **Risque et coût.** Petit, si les données d'accent sont déjà là.

## 17. À voix haute, une fois sur trois (effet de production)

- **Mécanisme et preuves.** Lire un mot à voix haute le rend plus mémorable que le lire en silence, mais surtout quand on mélange mots dits et mots lus en silence : l'effet repose sur la distinctivité, et il est plus faible quand tout est dit à voix haute (MacLeod et Bodner 2017, https://uwaterloo.ca/memory-attention-cognition-lab/sites/default/files/uploads/files/macleodbodner_cdps17_0.pdf ; MacLeod et al. 2010, https://uwaterloo.ca/memory-attention-cognition-lab/sites/default/files/uploads/files/jep10.pdf).
- **Domaine d'origine.** Psychologie de la mémoire.
- **Dans Akane.** Contre-intuitif : Akane ne demande pas de tout lire à voix haute. Environ un mot nouveau sur trois porte une petite icône de clochette : celui-là, on le dit. Les autres, non.
- **Mesure.** Rétention des mots « clochette » contre les autres mots du même jour.
- **Risque et coût.** Quasi nul. Gain modeste.

## 18. Le chant du dimanche

- **Mécanisme et preuves.** Ludke, Ferreira et Overy (2014) : des adultes apprenant des phrases hongroises en les chantant les retiennent mieux qu'en les répétant parlées ou rythmées (https://ferreiralab.faculty.ucdavis.edu/wp-content/uploads/sites/222/2015/05/Ludke-et-al.-2014_SingingForeignLanguage_Mem-Cog.pdf).
- **Domaine d'origine.** Psychologie de la musique.
- **Dans Akane.** Le dimanche, Kon chante une comptine de quatre vers faite des blocs de la semaine (idée 11), sur une mélodie simple qui revient chaque semaine. Brian peut chanter avec ; le texte s'affiche avec furigana. Synthèse chantée si l'outil de voix le permet (à vérifier), sinon une voix parlée posée sur la mélodie.
- **Mesure.** Rappel des blocs chantés contre des blocs de même difficulté seulement parlés.
- **Risque et coût.** Moyen (composer, générer). Risque : le côté enfantin ; varier les styles (enka, chant de travail, jingle de konbini).

## 19. Les lanternes déjà allumées (progrès offert honnête)

- **Mécanisme et preuves.** Nunes et Drèze (2006) : une carte de fidélité de dix cases dont deux sont déjà tamponnées est plus souvent complétée, et plus vite, qu'une carte de huit cases vierge ; l'effet dépend de la raison donnée pour l'avance (https://ideas.repec.org/a/oup/jconrs/v32y2006i4p504-512.html).
- **Domaine d'origine.** Économie comportementale, marketing.
- **Dans Akane.** Chaque nouvel arc d'histoires a sa rangée de lanternes, une par mot clé. Celles des mots que Brian connaît déjà sont allumées dès le départ, avec la raison : « tu connais déjà お茶, 飲む et 熱い ». Ce n'est pas un faux progrès : c'est du vrai savoir rendu visible.
- **Mesure.** Taux d'arcs terminés ; délai entre le premier et le dernier épisode.
- **Risque et coût.** Très petit. Ne jamais allumer une lanterne sans raison vraie.

## 20. Les dialogues à embranchements préparés la nuit

- **Mécanisme et preuves.** Ce qui est vraiment nouveau en 2024-2026, c'est qu'on commence à mesurer. Au Nigeria, six semaines de tutorat d'anglais avec IA générative après l'école donnent environ 0,3 écart-type, mieux que 80 % des interventions comparables de la base de la Banque mondiale (https://blogs.worldbank.org/en/education/From-chalkboards-to-chatbots-Transforming-learning-in-Nigeria). À Harvard, un tuteur IA construit sur les bonnes pratiques du cours fait mieux qu'une séance d'apprentissage actif, en moins de temps (https://serl.fas.harvard.edu/publication/ai-tutoring-outperforms-class-active-learning-rct-introducing-novel-research-based). Mais en Turquie, près de 1 000 lycéens : un ChatGPT sans garde-fous améliore les exercices de 48 % puis fait baisser l'examen sans IA de 17 % ; la version qui donne des indices au lieu des réponses évite ce recul, sans gain à l'examen (Bastani et al., PNAS 2025, https://knowledge.wharton.upenn.edu/article/without-guardrails-generative-ai-can-harm-education ; https://ideas.repec.org/a/nas/journl/v122y2025pe2422633122.html). Leçon : la valeur vient de la conception pédagogique et de l'effort demandé, pas de la conversation libre. Les « partenaires de conversation » et les notes de prononciation des applis grand public sont encore surtout des promesses : dans cette recherche, je n'ai pas trouvé d'essai contrôlé publié qui les évalue pour le japonais.
- **Domaine d'origine.** IA éducative, jeux de rôle narratifs.
- **Dans Akane.** Fidèle à la décision 0003 (pas d'IA à l'exécution) : la nuit, la session Claude prépare un court dialogue à embranchements avec un compagnon (Yuki au marché, Ken au train). À chaque tour, Brian tape sa réplique en kana à partir d'une intention donnée en français (« demande s'il reste du thé »). Akane compare à deux ou trois réponses acceptables préparées, et applique l'idée 3 (indice puis seconde chance). Le compagnon réagit selon la branche. Toutes les branches sont vérifiées par le vérificateur de vocabulaire.
- **Mesure.** Réussite au premier et au second essai ; réemploi spontané des blocs (idée 11).
- **Risque et coût.** Moyen à gros : écrire et vérifier les branches, gérer la variété des réponses justes. Le risque principal est de refuser une réponse juste non prévue ; prévoir un bouton « je pense que ma réponse est juste » qui la garde pour la nuit suivante.

## 21. La salle d'essai façon Portal (règle découverte avant d'être expliquée)

- **Mécanisme et preuves.** Valve a construit Portal en regardant chaque semaine des joueurs novices, et en découpant toute salle trop dure jusqu'à n'introduire qu'un concept à la fois (https://www.gamedeveloper.com/design/thinking-with-portals-creating-valve-s-new-ip). C'est une pratique de conception, pas une étude. Côté recherche, l'« échec productif » (chercher avant d'être enseigné) a de bons résultats en méta-analyse (53 études), mais en mathématiques et en sciences, et à condition d'avoir des bases et une explication ensuite (https://phys.org/news/2021-09-productively-wiser.html). Le transfert à la grammaire japonaise n'est pas démontré.
- **Domaine d'origine.** Game design.
- **Dans Akane.** Un nouveau point de grammaire apparaît trois fois dans l'histoire, dans des contextes où le sens est évident (〜たい : 食べたい, 行きたい, 寝たい). Après l'histoire, Kon demande : « Qu'est-ce que 〜たい veut dire, à ton avis ? », deux choix. Puis l'explication, courte. Un seul point par histoire, jamais deux.
- **Mesure.** Taux de bonne devinette ; rétention du point à J+7 contre un point expliqué d'abord.
- **Risque et coût.** Moyen (écriture). Preuve faible pour la langue : à tester, pas à généraliser.

## 22. Le plaisir couplé (regroupement de tentation)

- **Mécanisme et preuves.** Milkman et al. (2014) : des livres audio captivants accessibles seulement à la salle de sport augmentent la fréquentation (https://pubmed.ncbi.nlm.nih.gov/25843979/). La grande étude de 2020 (6 792 personnes) trouve un effet plus modeste, +10 à 14 % de semaines avec séance, qui dure jusqu'à 17 semaines (https://econpapers.repec.org/RePEc:eee:jobhdp:v:161:y:2020:i:s:p:20-35).
- **Domaine d'origine.** Économie comportementale.
- **Dans Akane.** Brian choisit lui-même son plaisir couplé (un épisode d'anime, une partie de Minecraft en japonais, un thé particulier) et le note dans Akane ; l'écran de fin de séance le lui rappelle. Rien n'est bloqué : c'est un pacte avec soi, pas une contrainte de l'appli.
- **Mesure.** Jours de séance par semaine avant et après le pacte.
- **Risque et coût.** Quasi nul. Effet modeste.

## 23. La relecture chronométrée

- **Mécanisme et preuves.** La lecture répétée est classique pour la fluidité en langue maternelle, mais les résultats en langue étrangère sont mitigés : Lynn (2021), 14 semaines, ne trouve pas d'effet significatif de la lecture répétée seule sur la vitesse, alors que les connaissances préalables comptent (https://nflrc.hawaii.edu/rfl/item-detail/524).
- **Domaine d'origine.** Didactique de la lecture.
- **Dans Akane.** Plutôt comme mesure que comme méthode : une fois par semaine, relire l'histoire d'il y a sept jours, chronométrée (« le sentier de Kon ») ; le nombre de caractères par minute s'ajoute au tableau de bord honnête.
- **Mesure.** Caractères par minute sur des textes de même niveau.
- **Risque et coût.** Petit. Gain d'apprentissage incertain ; intérêt surtout pour voir ses progrès.

---

## Ce que les applis aimées font de mieux (et ce qu'Akane peut leur prendre)

- **Satori Reader** : furigana réglés selon les kanji connus, explications phrase par phrase, cartes de révision qui gardent la phrase et l'audio d'origine (https://www.satorireader.com/how-it-works). À prendre : idée 5.
- **Bunpro** : la grammaire en répétition espacée, avec une phrase à trous tapée, des indices gradués et des phrases qui varient d'une révision à l'autre (https://tofugu.com/reviews/bunpro). À prendre : les indices gradués de l'idée 3, et les variantes de phrases pour une même carte.
- **Clozemaster** : des phrases de Tatoeba où le mot masqué est le moins fréquent de la phrase, plus un mode où l'on entend avant de lire (https://www.clozemaster.com/faq). À prendre : le choix automatique du trou par fréquence pour les cartes de contexte.
- **LingQ** : chaque mot d'un texte a un état visible (bleu inconnu, jaune en cours, blanc connu) et le compteur de mots connus avance en lisant (https://forum.lingq.com/t/i-dont-understand-blue-and-yellow-words/169807). Akane a mieux (les mots solides vérifiés par FSRS) ; à prendre seulement l'idée de rendre l'état visible dans le texte, ce que font les furigana qui s'effacent.
- **Learn Japanese To Survive** et **Wagotabi** : le kana et le vocabulaire comme ressources de combat ou de quête, avec répétition espacée dans Wagotabi (https://store.steampowered.com/app/438270 ; https://store.steampowered.com/app/2701720/Wagotabi). À prendre : l'idée que le mot sert à quelque chose dans le monde, comme dans l'expédition survie.
- Pour WaniKani, Jalup, Renshuu et Migaku, je n'ai pas trouvé d'évaluation indépendante de leurs résultats ; leurs points forts connus (niveaux qui débloquent les kanji, cartes-phrases, extraction de phrases depuis des vidéos) sont déjà couverts par Akane ou hors de son périmètre.

---

## Fausses bonnes idées repérées pendant cette recherche

- **Faire écouter des mots pendant le sommeil.** La réactivation ciblée pendant le sommeil marche en laboratoire (méta-analyse de 91 expériences, g = 0,29, et environ 0,40 pour le vocabulaire, seulement en sommeil lent, pas en sommeil paradoxal ni à l'éveil : https://faculty.wcas.northwestern.edu/paller/PsychBulletin2020.pdf ; exemple néerlandais-allemand : https://pubmed.ncbi.nlm.nih.gov/24962994/). Mais les études repèrent le stade de sommeil par EEG ; un téléphone qui joue des mots au hasard la nuit risque surtout d'abîmer le sommeil. La veillée (idée 4) prend le bénéfice du sommeil sans ce risque.
- **Les polices difficiles à lire.** Sans Forgetica, conçue comme « difficulté désirable », ne fait pas mieux qu'Arial, et parfois moins bien (https://bps.org.uk/research-digest/hard-read-font-was-designed-boost-memory-it-might-not-actually-work). Pour un apprenant dysorthographique, c'est doublement à éviter.
- **Laisser des histoires inachevées pour « mieux retenir ».** L'effet Zeigarnik ne tient pas en méta-analyse ; seule l'envie de reprendre tient (idée 9).
- **Jouer en japonais sans préparation et compter dessus pour apprendre.** Jouer charge l'attention et fait retenir moins qu'en regardant (deHaan et al. 2010) ; préparer les mots d'abord (idée 8).
- **La « règle des 4 % » du flow.** Pas d'appui scientifique trouvé ; le repère sérieux le plus proche est la règle des 85 % (idée 14), elle-même théorique.
- **Un chatbot libre comme tuteur.** Sans garde-fous, il améliore l'exercice et fait baisser l'examen (Bastani et al.).
- **Apprendre les mots par catégories (les couleurs, les jours).** Plus d'interférences (Nakata et Suzuki 2018) ; idée 13.
- **Lire la page entière à voix haute.** L'effet de production repose sur le contraste ; tout dire à voix haute l'affaiblit (idée 17).

---

## Top 5 « audacieux mais fondés »

1. **Le dojo de l'oreille** (idée 2) : des paires minimales japonaises (おばさん et おばあさん, きて et きって, きょう et きよう, 橋 et 箸) dites par plusieurs voix VOICEVOX, deux minutes par jour. Méta-analyse de 79 études, effet moyen à fort qui se généralise et dure. Aucune appli grand public de japonais ne le fait vraiment, et c'est ce qui manque à quelqu'un qui « lit » mais n'entend pas encore.
2. **L'erreur dorée** (idée 1) : un pari de confiance avant la réponse, les erreurs sûres traitées comme des trésors et reprogrammées plus tôt parce qu'elles reviennent. Effet répliqué, coût minime, et une manière de rendre l'erreur intéressante plutôt que honteuse.
3. **Kon apprend aussi** (idée 6) : Kon fait les erreurs de Brian, Brian les corrige et lui prépare des explications. Effet protégé et apprendre en enseignant ; cela transforme les pièges en relation avec le personnage.
4. **Expédition survie** (idée 8) : l'idée de Brian, corrigée par la recherche : cinq jours de mots de survie avant de jouer à Minecraft (ou Pokémon en mode kana) en japonais, un journal de bord au retour, et des recettes comme grammaire. Le jeu donne la saillance qui fait retenir, la préparation enlève la surcharge qui fait oublier.
5. **La veillée de Kon** (idée 4) : trois minutes de rappel le soir, réapprentissage le matin. Deux fois moins d'essais pour réapprendre et un avantage encore visible six mois après dans l'étude de Mazza (avec des apprenants français). Le sommeil travaille gratuitement, Akane n'a qu'à placer les révisions de part et d'autre.
