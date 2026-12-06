# Akane : idées de fonctionnalités appuyées par la recherche

Recherche du 30/11/2026. Toutes les sources ont été consultées ; pilotes et mémoires sont signalés.

---

## A. Mémoire : récupération, pré-test, génération

### 1. Rappel en production, pas en reconnaissance
- **Dans l'app** : dans les révisions FSRS, la carte demande de taper le sens (ou de dire le mot à voix haute) avant de montrer la réponse. Le QCM reste réservé aux mots tout neufs.
- **Preuve** : la méta-analyse de Rowland (2014) montre que se tester bat la relecture, et que les tests de rappel apportent plus que les tests de reconnaissance. Rivers et al. (2025) : taper retient mieux que le rappel silencieux, mais le silencieux rapporte plus par minute.
- Sources : *The effect of testing versus restudy on retention: a meta-analytic review of the testing effect*, https://pubmed.ncbi.nlm.nih.gov/25150680/ ; *Does Retrieval Demand Moderate the Effectiveness of Covert Retrieval Practice?*, https://link.springer.com/article/10.1007/s10648-025-10040-4
- **Solidité** : forte. **Effort** : petit.
- **Pour Brian** : très bon. Avec la dysorthographie, accepter une réponse orale ou un rappel silencieux auto-évalué (« je savais / je ne savais pas ») pour les sessions de 15 min, et garder le rappel tapé pour quelques cartes.

### 2. Pré-test avant chaque histoire
- **Dans l'app** : avant une histoire, 3 ou 4 questions sur des mots ou une tournure qu'il ne connaît pas encore (« à ton avis, 炒める veut dire... ? »). Se tromper est normal et non pénalisé. La réponse arrive dans l'histoire.
- **Preuve** : une revue de 2023 sur le pré-questionnement (Educational Psychology Review) conclut que poser des questions avant l'étude améliore souvent l'apprentissage du contenu questionné, à condition que la bonne réponse soit étudiée ensuite.
- Source : revue sur les effets du pré-questionnement et du pré-test, Educational Psychology Review (2023), https://link.springer.com/10.1007/s10648-023-09814-5
- **Solidité** : moyenne à forte (bien répliqué sur le contenu testé, transfert au reste incertain). **Effort** : petit.
- **Pour Brian** : excellent, ça transforme l'histoire en « chasse à la réponse ».

### 3. Quiz éclair juste après l'histoire
- **Dans l'app** : 3 questions de sens sur les nouveaux mots de l'histoire, immédiatement à la fin.
- **Preuve** : Hulme et Rodd (2021) montrent, dans des expériences préenregistrées, qu'un test immédiat après lecture d'une histoire améliore nettement la rétention à 24 h, même avec un simple QCM.
- Source : *Learning new word meanings from story reading: the benefit of immediate testing*, https://peerj.com/articles/11693
- **Solidité** : moyenne (adultes en L1, sens nouveaux de mots connus). **Effort** : petit.
- **Pour Brian** : très bon, coût minime.

### 4. Kanji par composants avec mnémonique écrite par Brian
- **Dans l'app** : chaque kanji est décomposé en composants déjà vus (氵+ 由 = 油, huile). Akane propose une amorce d'histoire, Brian la complète avec ses propres mots (en français).
- **Preuve** : une méta-analyse de 2020 confirme l'effet de génération (environ 10 points de mieux) et montre qu'il est plus fort quand la génération est peu contrainte et à plus d'un jour. Un pilote (8 apprenants de chinois, non significatif) et WordCraft (CHI 2026) vont dans le même sens pour les mnémoniques auto-générées.
- Sources : *Theories of the generation effect and the impact of generation constraint: A meta-analytic review*, https://link.springer.com/10.3758/s13423-020-01762-3 ; *Supporting Orthographic Recall of Chinese Characters through Self-Generated Compositional Mnemonic Stories*, https://arxiv.org/pdf/2611.01973 ; *WordCraft: Scaffolding the Keyword Method for L2 Vocabulary Learning with Multimodal LLMs*, https://arxiv.org/pdf/2602.00762
- **Solidité** : moyenne (effet de génération solide, application aux kanji encore pilote). **Effort** : moyen (base de composants type KanjiVG/Kradfile).
- **Pour Brian** : très bon.

### 5. Écriture au stylet, ciblée et optionnelle
- **Dans l'app** : sur iPad, un mode « tracer de mémoire » pour les kanji qu'il veut savoir écrire (pas tous). Contrôle de l'ordre des traits léger, sans échec bloquant.
- **Preuve** : un pilote de Sugaya (2025, 5 personnes) trouve l'écriture manuscrite meilleure pour retenir la forme, la frappe meilleure pour la lecture, et pas de différence pour le sens. Umejima et al. (2021) observent plus d'activation cérébrale au rappel après le papier qu'après la tablette, sans différence globale de précision.
- Sources : *Comparing the Effects of Handwriting and Typing on Kanji Learning: Results from a Preliminary Study*, https://www.jstage.jst.go.jp/article/jlem/32/1/32_84/_article/-char/en ; *Paper Notebooks vs. Mobile Devices: Brain Activation Differences During Memory Retrieval*, https://www.frontiersin.org/articles/10.3389/fnbeh.2021.634158/pdf
- **Solidité** : faible. **Effort** : moyen.
- **Pour Brian** : moyen. Son but est de lire ; à garder comme bonus.

### 6. Jeu « kanji jumeaux » (discrimination)
- **Dans l'app** : mini-jeu où des kanji qui se ressemblent (待/持/特) sont mélangés et il faut choisir le bon dans un mot.
- **Preuve** : la méta-analyse de Brunmair et Richter (2019) trouve un bénéfice moyen de l'entrelacement, surtout pour des catégories visuelles difficiles à distinguer, mais un avantage au regroupement pour les mots.
- Source : *Similarity matters: A meta-analysis of interleaved learning and its moderators*, https://www.psychologie.uni-wuerzburg.de/fileadmin/06020400/2019/Brunmair_Richter_in_press__2019_META-ANALYSIS_OF_INTERLEAVED_LEARNING.pdf
- **Solidité** : moyenne. **Effort** : petit.
- **Pour Brian** : bon, à partir de ~100 kanji.

---

## B. Input compréhensible et lecture

### 7. Histoires tissées à partir de la file FSRS (LLM hors ligne)
- **Dans l'app** : chaque semaine, un script hors ligne génère des histoires qui n'utilisent que les mots connus, plus 3 à 5 mots dus ou nouveaux, chacun répété au moins 3 fois. Un vérificateur sans LLM (tokeniseur japonais type Sudachi) rejette tout mot hors liste et fait réécrire.
- **Preuve** : SRS-Stories (2025) couple SRS et LLM avec un vérificateur par lemmes et des réécritures. Jin et al. (2025), sur le japonais par niveaux JLPT, montrent que le prompting seul dérive vers trop difficile, et que la part de mots au-dessus du niveau prédit bien la compréhension.
- Sources : *SRS-Stories: Vocabulary-constrained multilingual story generation for language learning*, https://arxiv.org/html/2512.18362v1 ; *Toward Beginner-Friendly LLMs for Language Learning: Controlling Difficulty in Conversation*, https://arxiv.org/html/2506.04072v2
- **Solidité** : moyenne pour la faisabilité technique, faible pour l'effet sur l'apprentissage (pas encore testé sur des apprenants dans la durée). **Effort** : gros.
- **Pour Brian** : excellent.

### 8. Séries thématiques (lecture étroite)
- **Dans l'app** : des arcs de 5 à 8 histoires sur un même thème et les mêmes personnages : « La cuisine de la rue », « Le thé », « Un marchand à Edo ».
- **Preuve** : Chang (2019) observe des gains de vocabulaire avec des lectures de livres gradués liés, gains plus nets pour le sens que pour l'orthographe. Pour la lecture extensive en général, Hamada (2020) estime un effet réel mais petit sur la compréhension (d ≈ 0,37) une fois les biais corrigés.
- Sources : *Effects of Narrow Reading and Listening on L2 Vocabulary Learning: Multiple Dimensions*, https://www.cambridge.org/core/journals/studies-in-second-language-acquisition/article/effects-of-narrow-reading-and-listening-on-l2-vocabulary-learning/636D23C4D711F7E93779D98BF7F16F8B ; *Using Meta-Analysis and Propensity Score Methods to Assess Treatment Effects Toward Evidence-Based Practice in Extensive Reading*, https://pmc.ncbi.nlm.nih.gov/articles/PMC7188915
- **Solidité** : moyenne. **Effort** : moyen (contenu).
- **Pour Brian** : excellent, ses centres d'intérêt servent de moteur.

### 9. Contexte clair pour les mots nouveaux
- **Dans l'app** : dans les histoires, un mot nouveau apparaît d'abord dans une phrase où son sens se devine (image, geste, situation).
- **Preuve** : van den Broek et al. (2022) trouvent qu'un contexte informatif retient au moins aussi bien qu'un contexte qui force la récupération, et recommandent le contexte informatif comme choix sûr pendant la lecture.
- Source : *Vocabulary Learning During Reading: Benefits of Contextual Inferences Versus Retrieval Opportunities*, https://pmc.ncbi.nlm.nih.gov/articles/PMC9285746
- **Solidité** : moyenne. **Effort** : petit (règle de génération).
- **Pour Brian** : bon.

### 10. Mode « écouter l'histoire »
- **Dans l'app** : chaque histoire a un audio (voix TTS de qualité) avec surlignage synchronisé ; un mode « écoute seule » pour les histoires déjà lues, utilisable en cuisinant.
- **Preuve** : Feng et Webb (2019) montrent un apprentissage incident de vocabulaire équivalent en lecture, écoute et visionnage, conservé une semaine plus tard.
- Source : *Learning Vocabulary Through Reading, Listening, and Viewing: Which Mode of Input Is Most Effective?*, https://www.cambridge.org/core/journals/studies-in-second-language-acquisition/article/learning-vocabulary-through-reading-listening-and-viewing/415CF118C5A114BB2D9C3B79B9656AFF
- **Solidité** : moyenne. **Effort** : moyen.
- **Pour Brian** : bon, ajoute du temps d'exposition sans ajouter de séance.

---

## C. Prononciation

### 11. Accent tonal dessiné
- **Dans l'app** : au-dessus des kana, une ligne haut/bas montre la hauteur de chaque more (style OJAD), avec l'audio.
- **Preuve** : Hirata et al. (2024) trouvent que l'entraînement avec une notation visuelle de la hauteur donne les gains les plus robustes, y compris sur des mots nouveaux, dans une première expérience ; la seconde ne montre pas de différence entre conditions.
- Source : *Multimodal training on L2 Japanese pitch accent: learning outcomes, neural correlates and subjective assessments*, https://www.cambridge.org/core/product/AB2195C963F348823C8175220F9F9EA1
- **Solidité** : moyenne. **Effort** : petit à moyen (données d'accent type Kanjium/OJAD).
- **Pour Brian** : bon, perception d'abord.

### 12. Shadowing avec retour explicite
- **Dans l'app** : Brian répète une phrase de l'histoire ; Akane superpose sa courbe de hauteur (F0) à celle du modèle et signale un seul écart précis.
- **Preuve** : la méta-analyse de Ngo et al. (2023) sur la reconnaissance vocale trouve un effet moyen (g = 0,69), plus fort avec un retour correctif explicite et moindre sur la prosodie. Une revue de 44 études (mémoire de master, Oxford 2024) conclut que le shadowing aide la prosodie.
- Sources : *The effectiveness of automatic speech recognition in ESL/EFL pronunciation: A meta-analysis*, https://www.cambridge.org/core/journals/recall/article/effectiveness-of-automatic-speech-recognition-in-eslefl-pronunciation-a-metaanalysis/A915444CF252B61D14961D2FE733822D ; *Shadowing for pronunciation: a systematic review*, https://ora.ox.ac.uk/objects/uuid:3104cae1-3a6b-400a-b173-de44384238d2
- **Solidité** : moyenne. **Effort** : gros.
- **Pour Brian** : moyen pour l'instant ; à faire après la lecture.

---

## D. Motivation et habitude

### 13. Ancrage « après mon thé »
- **Dans l'app** : à l'onboarding, Brian écrit une phrase « Quand [je pose ma tasse de thé le matin], je fais une séance Akane ». Elle réapparaît dans la notification.
- **Preuve** : la méta-analyse de Gollwitzer et Sheeran (2006, 94 études) trouve un effet moyen à fort (d = 0,65) des intentions de mise en oeuvre sur l'atteinte des objectifs.
- Source : *Implementation Intentions* (synthèse NCI), https://cancercontrol.cancer.gov/brp/research/constructs/implementation-intentions
- **Solidité** : forte. **Effort** : petit.
- **Pour Brian** : excellent, il a déjà la routine du matin.

### 14. Semaine souple, pas de punition
- **Dans l'app** : garder l'objectif 5/7, ajouter un « jour de repos » choisi à l'avance et un message neutre après une absence (« Ta file a été réduite à 15 cartes »). Pas de compteur qui tombe à zéro.
- **Preuve** : Duolingo rapporte que permettre une pause (amulette du week-end) augmente le retour à 7 jours, et que les utilisateurs qui enchaînent trop abandonnent plus. Une analyse de 859 designs de séries décrit la peur de perdre comme moteur principal et cite Lally : manquer un jour ne change pas réellement la formation d'une habitude.
- Sources : *How streaks keep Duolingo learners committed to their language goals*, https://blog.duolingo.com/how-streaks-keep-duolingo-learners-committed-to-their-language-goals/ ; *Streaks are about losing: a study of 859 streak designs*, https://mobbin.com/blog/streaks-are-about-losing-a-study-of-859-streak-designs
- **Solidité** : moyenne (données d'entreprise, non publiées en revue). **Effort** : petit.
- **Pour Brian** : excellent, il sort de cinq ans de série entretenue par peur.

### 15. Nouveaux départs datés
- **Dans l'app** : aux repères (lundi, 1er du mois, début de saison japonaise ou d'un des 24 sekki), Akane propose un nouvel arc d'histoires et un bilan court.
- **Preuve** : Dai, Milkman et Riis (2014) montrent que les repères temporels augmentent les comportements orientés vers un but ; NN/g en tire des règles de design, avec une mise en garde éthique.
- Source : *The Fresh-Start Effect*, https://www.nngroup.com/articles/fresh-start-effect/
- **Solidité** : moyenne. **Effort** : petit.
- **Pour Brian** : bon.

### 16. Récompenses informatives et surprises rares
- **Dans l'app** : pas de points pour chaque action. Le retour dit ce qui a progressé (« 炒める est passé solide »). De temps en temps, un sceau hanko rare ou une recette débloquée, non annoncés à l'avance.
- **Preuve** : la méta-analyse de Deci, Koestner et Ryan (1999) trouve que les récompenses tangibles attendues réduisent la motivation intrinsèque, alors que le retour verbal positif l'augmente chez les adultes.
- Source : *A meta-analytic review of experiments examining the effects of extrinsic rewards on intrinsic motivation*, https://leeds-faculty.colorado.edu/dahe7472/deci%201999.pdf
- **Solidité** : forte pour le principe, indirecte pour les apps. **Effort** : petit.
- **Pour Brian** : très bon, le côté « presque addictif mais sain ».

### 17. Compagnon et univers narratif
- **Dans l'app** : une personne récurrente (une cuisinière de Nihonbashi à l'époque Edo, par exemple) qui présente les arcs et réagit aux progrès.
- **Preuve** : la méta-analyse de Sailer et Homner (2020) ne trouve pas d'effet de la fiction sur l'apprentissage, seulement un petit effet sur l'engagement. Dai et al. (2024) : effet moyen d'agents IA en simulation, comparés à des agents non IA.
- Sources : *The Gamification of Learning: a Meta-analysis*, https://link.springer.com/article/10.1007/s10648-019-09498-w ; *Effects of Artificial Intelligence-Powered Virtual Agents on Learning Outcomes in Computer-Based Simulations: A Meta-Analysis*, https://link.springer.com/10.1007/s10648-024-09855-4
- **Solidité** : faible pour l'apprentissage. **Effort** : moyen.
- **Pour Brian** : bon pour le plaisir, à traiter comme habillage, pas comme méthode.

---

## E. Culture, tâches, mesure

### 18. Tâches de la vraie vie (cuisine, courses)
- **Dans l'app** : fin d'arc = une tâche : lire une vraie étiquette de produit japonais photographiée, suivre une recette courte, commander au comptoir dans un dialogue.
- **Preuve** : la méta-analyse de Bryfonski et McKay (2019, 52 études) trouve un effet global fort (d = 0,93) des programmes d'enseignement par tâches.
- Source : *TBLT implementation and evaluation: A meta-analysis*, https://todoele.net/bibliografia/tblt-implementation-and-evaluation-meta-analysis
- **Solidité** : moyenne (programmes en classe, pas des apps). **Effort** : moyen.
- **Pour Brian** : excellent, relie Akane à Tang Frères.

### 19. Tableau de bord honnête
- **Dans l'app** : trois chiffres : mots solides ; rétention réelle mesurée contre la cible FSRS ; « couverture » (part des mots de la prochaine histoire qu'il connaît, ex. 94 %). Pas de classement.
- **Preuve** : Harkin et al. (2016, 138 études) montrent que suivre ses progrès aide à atteindre un objectif, surtout si le suivi est enregistré. Le wiki FSRS explique le compromis charge/rétention et qu'il varie selon l'apprenant.
- Sources : *Does Monitoring Goal Progress Promote Goal Attainment?* (communiqué APA), https://www.apa.org/news/press/releases/2015/10/progress-goals.aspx ; *The optimal retention*, https://github.com/open-spaced-repetition/fsrs4anki/wiki/The-optimal-retention
- **Solidité** : moyenne. **Effort** : petit.
- **Pour Brian** : excellent.

### 20. Parler pour de vrai : produire, se faire corriger, répéter
- **Dans l'app** : des scènes de tous les jours où Brian construit lui-même la phrase (étiquettes ou kana), la compare aux façons de le dire, la répète à voix haute, puis joue la scène avec Claude dans son propre compte (lien, sans IA dans l'appli).
- **Preuve** : l'hypothèse de l'output (Swain et Lapkin 1995) : produire fait remarquer le « trou », teste une hypothèse et la corrige avec un retour. Griffin et Harley (1996) : apprendre dans le sens L1 vers L2 est la présentation la plus polyvalente pour produire et comprendre ; Terai, Yamashita et Pasich (2021) nuancent : chez les apprenants plus faibles, L2 vers L1 a mieux marché pour des mots isolés. Hamada (2018) : le shadowing aide surtout la perception des sons, et la prononciation chez des apprenants avancés ; court, sur un texte déjà compris.
- Sources : *Comprehensible output*, https://en.wikipedia.org/wiki/Comprehensible_output ; *List learning of second language vocabulary*, https://www.cambridge.org/core/journals/applied-psycholinguistics/article/list-learning-of-second-language-vocabulary/F00040624B9C1370140CF398F9A1E0B0 ; *Effects of Learning Direction in Retrieval Practice on EFL Vocabulary Learning*, https://www.cambridge.org/core/product/159EE50F4B8835207764FB1B11077F29 ; *Shadowing: What is It? How to Use It. Where Will It Go?*, https://journals.sagepub.com/doi/10.1177/0033688218771380
- **Solidité** : moyenne. **Effort** : moyen.
- **Pour Brian** : excellent, c'est sa demande (« au restaurant demain, j'hésiterai »).

---

## Top 8 pour les prochaines itérations

1. **Rappel en production + quiz après histoire** (1, 3) : preuve forte, effort petit.
2. **Pré-test avant histoire** (2) : petit effort, rend la lecture active.
3. **Ancrage « après mon thé » + semaine souple** (13, 14) : sécurise l'habitude sans peur.
4. **Séries thématiques cuisine / thé / Edo** (8, 9) : contenu motivant, vocabulaire recyclé.
5. **Histoires tissées depuis FSRS avec vérificateur** (7) : gros chantier, mais le coeur d'Akane.
6. **Kanji par composants + mnémonique personnelle** (4, 6) : structure visuelle plutôt que règles.
7. **Tableau de bord honnête avec couverture de texte** (19) : motivation par le réel.
8. **Accent tonal dessiné + audio des histoires** (10, 11) : perception avant production.

---

## Fausses bonnes idées

- **Série menaçante et notifications culpabilisantes** : la peur de perdre fait revenir, pas apprendre ; les données Duolingo montrent que les pauses autorisées aident.
- **Mini-jeux de reconnaissance comme exercice principal** (paires à associer, QCM partout) : le rappel bat la reconnaissance (Rowland 2014).
- **Tout entrelacer** : pour des mots, la méta-analyse de Brunmair et Richter montre plutôt un avantage au regroupement.
- **« Deviens un apprenant » (identité par le nom)** : l'effet « be a voter » ne s'est pas répliqué à grande échelle. Source : *Subtle linguistic cues may not affect voter behavior: new evidence*, https://researchonline.lse.ac.uk/id/eprint/85000
- **Mascotte comme méthode** : la fiction n'améliore pas l'apprentissage en méta-analyse.
- **Demander au LLM « écris niveau N5 »** : le prompting seul dérive vers trop difficile ; il faut un vérificateur.
- **Points et badges pour chaque action** : récompenses attendues = risque de baisse de motivation intrinsèque.
- **Tracer tous les kanji** : preuve faible, coût en temps élevé pour un objectif de lecture.
- **Lecture extensive de contenu natif comme solution miracle** : l'effet mesuré est petit.

---

## Ajout du 03/12/2026 : écrire à la main (Écrire pour de vrai)

- **Dans l'app** : dictée de mots, copier puis rappeler, écrire depuis le français, au stylet ou au doigt, reconnaissance caractère par caractère (`docs/superpowers/specs/2026-12-03-ecrire-design.md`).
- **Preuve** : chez des adultes qui apprennent le chinois, écrire les caractères à la main renforce la forme (l'orthographe) et son lien avec le sens, alors que taper le pinyin renforce surtout le son et le lien caractère-son (Guan, Liu, Chan, Ye et Perfetti, 2011). Se rappeler un mot de langue étrangère fait retenir bien plus que l'étudier à nouveau (Karpicke et Roediger, 2008).
- Sources : *Writing strengthens orthography and alphabetic-coding strengthens phonology in learning to read Chinese*, Journal of Educational Psychology 103(3), 509-522, https://www.lrdc.pitt.edu/perfettilab/pubpdfs/Writing%20strengthens%20Guan%20JEP.pdf ; *The critical importance of retrieval for learning*, Science 319, 966-968, https://pubmed.ncbi.nlm.nih.gov/18276894/
- **Solidité** : moyenne (chinois et non japonais, et pas d'étude sur l'écriture de phrases entières). « Regarder, cacher, écrire, vérifier » : pas d'étude solide trouvée pour des adultes en japonais, présenté sans promesse.
- **Pour Brian** : à tester, il l'a demandé et écrit au stylet. Ça ne contredit pas « tracer tous les kanji » plus bas : l'écriture reste optionnelle, sur des mots et phrases déjà rencontrés, sans exiger l'ordre des traits.

## Ajout du 03/12/2026 : écrire pas à pas (ombre puis mémoire)

- **Dans l'app** : un mot nouveau se trace sur son ombre, puis s'écrit de mémoire, puis l'apprenant le note (FSRS) ; montrer l'ombre de mémoire le fait revenir vite (`docs/superpowers/specs/2026-12-03-ecrire-progressif-design.md`).
- **Preuve** : « cover, copy, compare » (copier un modèle, le cacher, l'écrire, comparer) est une méthode autogérée efficace pour l'orthographe et d'autres savoirs scolaires (Skinner, McLaughlin et Logan, 1997). Passer un test de mémoire fait retenir plus longtemps que réétudier (Roediger et Karpicke, 2006).
- Sources : *Cover, copy, and compare: A self-managed academic intervention effective across skills, students, and settings*, Journal of Behavioral Education 7, 295-306 (référence vérifiée dans le CV de C. H. Skinner, https://cehhs.utk.edu/tpte/wp-content/uploads/sites/23/2024/07/cskinner-vita.pdf) ; *Test-enhanced learning: Taking memory tests improves long-term retention*, Psychological Science 17(3), 249-255, doi:10.1111/j.1467-9280.2006.01693.x, https://pubmed.ncbi.nlm.nih.gov/16507066/
- **Solidité** : moyenne pour l'ombre (élèves, surtout en anglais, pas des adultes en japonais) ; forte pour le rappel.

---

## Ajout du 03/12/2026 : Mon bilan

- **Dans l'app** : un bilan de l'apprenant (`#/bilan`, `docs/superpowers/specs/2026-12-03-bilan-design.md`) : rétention réelle face à la rétention visée, mots retenus par semaine, charge à venir, familles fragiles, sangsues, confusions, mots cherchés, le son su sans le kanji, temps de réponse, sûr·e ou je tente.
- **Preuve** : la rétention réelle doit rester proche de la rétention visée, « plus elles sont proches, mieux c'est » ; la récupérabilité moyenne ne se compare pas à la cible (Expertium). Les mots d'un même ensemble sémantique appris ensemble causent plus d'erreurs d'interférence, et l'espacement les réduit (Nakata et Suzuki). Le temps de réponse est un indicateur utile de la difficulté de rappel (Mettler, Massey et Kellman, 2016).
- Sources : *Retention*, https://expertium.github.io/Retention.html ; *Effects of massing and spacing on the learning of semantically related and unrelated words*, https://www.cambridge.org/core/product/F58BA8D70385603B9C42E408BFCB8A10 ; *A comparison of adaptive and fixed schedules of practice*, JEP: General 145(7), https://kellmanlab.psych.ucla.edu/wp-content/uploads/sites/357/2025/09/mettler_massey_kellman_2016.pdf
- **Solidité** : moyenne pour le tableau de bord lui-même (aucune étude ne mesure l'effet d'un bilan sur l'apprentissage) ; bonne pour les mesures choisies.
- **Pour Brian** : demandé par lui (« voir les problèmes, en grand et en petit »).

---

## Ajout du 05/12/2026 : le monde (premiers pas)

- **Dans l'app** : un petit monde en papier découpé ouvert après la séance (`#/monde`, `docs/superpowers/specs/2026-12-05-monde.md`) : on y marche avec son avatar et chaque étape exige d'avoir compris une phrase japonaise (choisir la bonne réponse à Kon, jugée par le serveur).
- **Preuve** : Habgood défend l'« intégration intrinsèque » : le contenu à apprendre doit être la mécanique même du jeu, pas un péage posé avant le jeu ; dans son étude (Zombie Division), la version intégrée fait apprendre davantage et jouer plus longtemps que la version où les questions sont à côté du jeu.
- Sources : thèse *The effective integration of digital games and learning content*, université de Nottingham, 2007, https://eprints.nottingham.ac.uk/10385 ; résumé du projet, https://www.de.ed.ac.uk/node/435 (relevé dans la recherche R3 du 5 décembre 2026).
- **Solidité** : moyenne (des enfants, des mathématiques, un seul jeu) ; le principe est largement repris dans la conception de jeux éducatifs.
- **Pour Brian** : demandé par lui (un monde beau et accueillant, après la séance, sans points ni série).

---

## Ajout du 06/12/2026 : l'atelier des composants

- **Dans l'app** : des leçons courtes sur les composants des kanji, les plus rentables d'abord (ceux qui entrent dans le plus de kanji des mots d'Akane), chacun montré avec trois à cinq de ses kanji, puis un petit exercice jugé par le serveur (`#/atelier`, `docs/superpowers/specs/2026-12-06-atelier-composants-design.md`).
- **Preuve** : chez des débutants en chinois langue étrangère, apprendre ensemble des caractères qui partagent un radical donne un meilleur rappel et une meilleure généralisation du radical que de les répartir ; chez des apprenants intermédiaires, pas de différence (Xu, Chang et Perfetti, 2014). Chez des apprenants du japonais, la connaissance des radicaux soutient directement l'écriture, la lecture et le sens des kanji (Tamaoka et Yamada, 2000). Des apprenants anglophones du japonais savent se servir des composants d'un kanji, et mieux de l'information de sens que de l'information de son (Toyoda, 2000).
- Sources : *The effect of radical-based grouping in character learning in Chinese as a foreign language*, The Modern Language Journal 98(3), 773-793, https://www.lrdc.pitt.edu/perfettilab/pubpdfs/ChineseRadicalBasedGrouping.pdf ; *The effects of stroke order and radicals on the knowledge of Japanese kanji orthography, phonology and semantics*, Psychologia 43, 199-210, https://hiroshima.repo.nii.ac.jp/records/2008715 ; Toyoda, Australian Review of Applied Linguistics 23(1), doi:10.1075/aral.23.1.01toy, https://benjamins.com/catalog/aral.23.1.01toy
- **Astuces** : chez des adultes apprenant le japonais, l'« analyse en composants » (découper le kanji en composants qui ont un sens et retenir une petite histoire qui les relie) a donné une rétention nettement meilleure que l'apprentissage du kanji en entier, en milieu japonais comme à l'étranger (Flaherty et Noguchi, *Effectiveness of different approaches to kanji education with second language learners*, JALT Journal 20(2), 1998, https://jalt-publications.org/jj/articles/2769-effectiveness-different-approaches-kanji-education-second-language-learners ; 30 kanji, petits groupes).
- **Solidité** : bonne pour le regroupement chez les débutants (une étude contrôlée, en chinois) ; corrélationnelle pour Tamaoka et Yamada et pour Toyoda ; une petite étude pour les histoires.
- **Pour Brian** : demandé par lui (il n'a jamais étudié les composants : on part du tout début, quel que soit son placement).

---

## Ajout du 06/12/2026 : le chemin des kana (débutants)

- **Dans l'app** : un écran d'arrivée « Où en es-tu ? », un test des kana de deux minutes, puis le chemin des kana (`#/kana`, `docs/superpowers/specs/2026-12-06-debutants-design.md`) : les hiragana ligne par ligne, chacun avec une astuce image et son en français ; les katakana ensuite, enseignés par contraste avec leur hiragana et avec des mots d'emprunt, sans astuce.
- **Preuve** : des moyens mnémotechniques image et son font apprendre les hiragana bien plus vite que la répétition, à des adultes anglophones (Quackenbush et Ohso, *Hiragana in 48 minutes*, 1983, présenté dans Matsunaga 2003). Chez des apprenants de langue maternelle à écriture latine, les moyens mnémotechniques aident surtout le rappel différé des hiragana (Matsunaga, 2003). Pour les katakana, des astuces classiques n'ont montré aucun bénéfice, que l'écriture maternelle soit latine ou non (Matsunaga, 2009).
- Sources : Matsunaga, *Effects of mnemonics on immediate and delayed recalls of hiragana by learners of Japanese as a foreign language*, 世界の日本語教育 13, 2003, https://jpf.repo.nii.ac.jp/record/337/files/Sekai13_matsunaga.pdf ; Matsunaga, *Retention of katakana as foreign scripts: the effects of mnemonics and spatial ability*, Journal of the National Council of Less Commonly Taught Languages 6, 85-112, 2009, https://doaj.org/article/af5ca5db2c014ed2aa0b0dbf67be6406
- **Solidité** : moyenne (petits groupes, des étudiants) ; les astuces d'Akane sont écrites pour un francophone, jamais copiées de séries publiées.
- **Pour Brian** : demandé par lui pour un ami qui a tout oublié, même les hiragana.
