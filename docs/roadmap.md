# Feuille de route

Ordre repris de la section 9 de `docs/superpowers/specs/2026-11-30-akane-design.md`. Les idées de la recherche (`docs/research/idees-recherche.md`, top 8) sont rattachées à la tranche où elles s'insèrent le mieux. Ordre à rediscuter.

## Tranche 1 : socle utilisable le matin

- [x] Projet CNP, socle FastAPI + React + PostgreSQL, connexion par le SSO
- [x] Répétition espacée FSRS, rétention 90 % (décision 0001)
- [x] Test de placement (`/api/placement`)
- [x] Session du jour : révisions puis histoire (`/api/session/start`, `/api/reviews`, `/api/session/complete`)
- [x] Histoires avec furigana (`/api/stories`)
- [x] Progression : mots solides, objectif 5/7, révisions par jour (`/api/stats`, décision 0005)
- [x] Contenu de départ : environ 700 mots N5 et 8 histoires originales (`backend/content/`)
- [x] Documentation, décisions, sources de contenu

## Versions livrées après la tranche 1

- [x] v0.1.2 : coups d'œil (furigana au survol ou au premier toucher, traduction au clic), mots proposés en fin d'histoire, « Je reconnais » au placement
- [x] v0.2 : cartes de lecture tapées (kana), pièges repérés à partir de deux erreurs identiques ou d'une confusion répétée (`docs/superpowers/specs/2026-12-01-v02-cartes-lecture.md`)
- [x] v0.3 : l'univers (direction artistique v2 dans toute l'appli) : sanctuaire selon l'heure sur l'accueil, anecdotes de Kon, semaine en lanternes, omikuji du jour, Kon sur le chemin de la session, conteurs des histoires, compagnons à rencontrer (`docs/superpowers/specs/2026-12-01-v03-univers.md`)
- [x] v0.2.1 : exercices de choix entre deux mots confondus, devenus les jumeaux (voir le Labo)
- [x] v0.3.1 : audio VOICEVOX (四国めたん)
- [x] v0.4.0 : interface en anglais, barre d'onglets
- [x] v0.5.0 : Labo, mesure d'usage, erreur dorée, indice avant la réponse
- [x] v0.6 : lire mieux, village, cap JLPT, dojo de l'oreille, Kon apprend aussi, veillée, expédition survie, kanji, boucle de nuit (code ; l'agent reste à activer dans le CMP)
- [ ] polish (après v0.6.0, retours de Brian) : couleurs juste / faux partagées dans tous les QCM (`--ok`, `--ko`, `theme/choice.css`), petits sons Web Audio avec cloche pour couper (réglage `sound_effects`, migration `0017`), dans l'histoire un toucher sur un mot ouvre toujours sa glose, même pendant l'écoute, et chaque phrase a son bouton ▶

## Labo (v0.4)

L'onglet Labo montre chaque fonctionnalité (ce que c'est, pourquoi ça marche avec sa source, où la trouver, une démo, un vote « Ça me plaît / Bof »), mesure l'usage sans outil tiers et teste de nouvelles mécaniques sur les cartes de lecture. Plan : `docs/superpowers/plans/2026-12-02-labo.md` ; recherche : `docs/research/2026-12-02-idees-hors-norme.md`, `docs/research/2026-12-02-analytics.md`.

- [x] Onglet Labo : fiches « En place », « En test », « Bientôt », démos isolées, votes
- [x] Mesure d'usage maison : événements en liste blanche (`POST /api/events`), gardés 180 jours ; tableau de bord réservé aux ids de `ADMIN_USER_IDS` (`GET /api/admin/usage`)
- [x] En test, interrupteur par apprenant (`users.flags`) : l'erreur dorée (« Sûr·e » ou « Je tente », verso doré pour une erreur faite en étant sûr·e) et l'indice avant la réponse (`POST /api/reviews/check`, second essai)
- [x] Lire mieux, trois tests de plus (`docs/superpowers/specs/2026-12-02-lire-mieux-design.md`) : les furigana qui s'effacent (carte de lecture en révision à 7 jours ou plus : pâlis ; retenue : effacés), le pré-test « Devine ! » et le quiz de trois questions écrit pour les 24 histoires (`POST /api/stories/{slug}/answers`, table `story_answers`), le mystère du jour (accueil, révélé dans l'histoire, rappelé à la fin)
- [ ] Lire les votes et l'usage après quelques semaines, garder ou retirer chaque test

Prochaines étapes, dans l'ordre de la sélection :

- [x] Les furigana qui s'effacent à mesure que le mot devient solide (en test)
- [x] Quiz éclair après l'histoire et pré-test avant (en test)
- [x] Le mystère du jour : avant l'histoire, une question dont la réponse se cache dans le texte japonais (en test)
- [x] Le dojo de l'oreille : distinguer à l'écoute des paires proches (おばさん ou おばあさん, きて ou きって), dites par plusieurs voix : écran `#/dojo` (manches de 12 écoutes, un intrus toutes les quatre, réponse et réécoute dans la même voix, progrès par type de son), 74 paires et ensembles sur 8 contrastes (`backend/content/dojo/pairs.json`), table `ear_trials` (migration 0013), interrupteur `ear_dojo`
- [ ] Audio du dojo en six voix VOICEVOX : à générer sur la workstation avec `tools/voice/prompt-dojo.md` ; d'ici là l'écran dit que les voix arrivent et la fiche reste « Bientôt » avec une démo à une voix
- [ ] Mesure du dojo : test AXB avec des mots et des voix jamais entendus, avant puis toutes les deux semaines (d')
- [x] Kon apprend aussi, en test : une fois par jour après la dernière carte, Kon fait une des erreurs de lecture récentes de l'apprenant et celui-ci le corrige (effet protégé), sans note FSRS (`docs/superpowers/specs/2026-12-02-kon-veillee-survie-design.md`)
- [ ] Kon apprend aussi, suite : phrases fausses complètes (particules, conjugaisons) préparées la nuit et vérifiées
- [x] La veillée de Kon, en test : après 18 h, séance faite, les mots nouveaux et ratés du jour feuilletés sans note (`#/veillee`, table `vigils`), puis un réveil d'une minute et ces mots en tête de la séance du lendemain
- [ ] La veillée, mesure : tirage par mot pour comparer le rappel du matin
- [x] Le cap JLPT, en test : test adaptatif de 25 à 30 questions (Rasch, EAP) sur une banque originale de 157 items N5 à N3, estimation en fourchette par section, entraînement par section avec explications, sessions en France et plan d'étude (`#/jlpt`, `docs/superpowers/specs/2026-12-02-jlpt-design.md`)
- [ ] Le cap JLPT, suite : audio des 12 items d'écoute (`tools/voice/prompt-jlpt.md`), calibration des difficultés avec des volontaires de niveau connu, plus d'items N3 puis N2, vérifier les dates de juillet 2027 sur jlpt.jp et inalco.fr
- [x] Expédition survie, en test : kit de 85 mots (`backend/content/packs/survie.json`, items `pack`), première nuit de 15 mots en cinq jours, carnet de bord privé (`#/survie`, table `expedition_logs`), mode d'emploi pour passer le jeu en 日本語
- [ ] Expédition survie, suite : l'histoire « la nuit de Kon dans la grotte » avec les mots du kit, variante Pokémon en kana, audio des mots du kit
- [x] Le village (tranche 7) : voisins et activité, la place, la boîte à idées, 21 stickers maison (`docs/superpowers/specs/2026-12-02-village-place-design.md`)
- [x] Boucle IA de nuit pour les seuls apprenants choisis par un admin, en test (`night_plan`) : agent CNP Claude Haiku à 00:20, trois outils MCP servis par le backend (`/mcp`, même port que l'API), plan validé par apprenant et par jour, carte « Kon a préparé ta séance » sur l'accueil, cases à cocher et estimation de tokens dans le tableau de bord (`docs/superpowers/specs/2026-12-02-boucle-de-nuit-design.md`, `docs/runbooks/boucle-de-nuit.md`, décision 0006)
- [x] Les jumeaux, en test (`twins`) : groupes de mots qui se ressemblent (écrits à la main, par kanji, par kana, et nés des confusions de l'apprenant), mis en contraste une fois chaque mot connu seul, puis 3 à 6 questions entrelacées ; une manche par jour au plus dans la séance, entraînement depuis Progrès (`#/jumeaux`), calendrier à part de FSRS (1, 3, 7, 14, 30 jours), tables `twin_groups` et `twin_rounds` (migration 0018) (`docs/superpowers/specs/2026-12-03-jumeaux-design.md`)
- [ ] Les jumeaux, suite : deux renards ou deux masques de kitsune dessinés par `tools/art/`, mesure du taux de confusions avant et après les manches
- [x] Parler pour de vrai, en test (`speaking`) : 11 scènes de la vie au Japon (restaurant en trois temps, café, konbini, gare, chemin, se présenter, hôtel, vêtements, médecin ; `backend/content/scenes/scenes.json`), réponse construite en étiquettes ou en kana, corrigée dans le navigateur, « Répète à voix haute », ressenti par tâche sans FSRS (table `scene_practice`, migration 0020), et « Continuer avec Claude » : un lien qui ouvre le jeu de rôle dans le compte Claude de l'apprenant, sans IA appelée par l'appli (`docs/superpowers/specs/2026-12-03-parler-design.md`)
- [ ] Parler pour de vrai, suite : audio des phrases entières des scènes (`tools/voice/`), mesurer les tâches « pas sorti » qui deviennent « facile » et les ouvertures de Claude
- [x] Écouter partout : un 🔊 à côté de chaque mot (glose d'une histoire, page d'un kanji et « Écouter les mots », jumeaux, scènes, explications JLPT, dos des cartes de lecture), seulement si l'index `audio/words.json` liste le mot (`docs/superpowers/specs/2026-12-03-et-maintenant-design.md`)
- [x] Et maintenant ? : après la séance du jour, une planche ema avec au plus trois suggestions (une utile, une fonctionnalité jamais essayée, une autre utile), « Pas aujourd'hui » gardé par le serveur, `GET /api/suggestions` (même note)
- [ ] Et maintenant ?, suite : mesurer les suggestions montrées, touchées et écartées (événements `suggestion_*`) et retirer celles que Brian écarte toujours
- [ ] Boucle de nuit, suite : activer l'IA du projet et créer l'agent dans le CMP (runbook), confirmer le client `azp` de l'agent, lire après deux semaines combien de plans sont suivis

## Tranche 2 : voix

- [x] Audio des mots, des exemples et des phrases d'histoires, généré à l'avance sur la machine de Brian (VOICEVOX, une seule voix : 四国めたん), servi avec le frontend (`frontend/public/audio/`, `tools/voice/`) ; bouton « Écouter » au dos des cartes et « Écoute automatique »
- [x] Mode « écouter l'histoire » avec surlignage de la phrase lue (recherche 8, idée 10)
- [ ] Une voix par personnage (Kon, Yuki, Ken, grand-mère…) pour les dialogues des histoires
- [ ] Accent tonal dessiné au-dessus des kana (recherche 8, idée 11)

## Tranche 3 : boucle de nuit

- [x] Session Claude planifiée : lit les stats et prépare la séance du lendemain (la boucle de nuit, en test ; les histoires restent écrites hors ligne)
- [x] Traces de la boucle de nuit : résumé servi, plan, version des consignes et modèle gardés 90 jours (`night_traces`), effet de chaque plan mesuré à la lecture et comparé par version dans le Labo, export JSON et revue hebdomadaire par pull request (`tools/night/review-prompt.md`) ; l'agent ne réécrit jamais ses consignes
- [ ] Traces, suite : première revue des consignes après deux semaines de plans versionnés
- [ ] Histoires tissées depuis la file FSRS, avec vérificateur de vocabulaire sans IA (recherche 5, idée 7)
- [ ] Tableau de bord honnête : mots solides, rétention réelle, couverture de texte (recherche 7, idée 19)
- [ ] Rappel en production et quiz éclair après l'histoire (recherche 1, idées 1 et 3) ; le quiz est en test au Labo, à écrire aussi pour les histoires de la nuit
- [x] Pré-test avant chaque histoire (recherche 2, idée 2), en test au Labo

## Tranche 4 : semaine à thèmes

- [ ] Culture le mercredi, « parler de soi » le vendredi, recette du week-end avec mode cuisine pour iPad
- [ ] Séries thématiques cuisine, thé, Edo et contexte clair pour les mots nouveaux (recherche 4, idées 8 et 9)
- [ ] Ancrage « après mon thé » et semaine souple avec jour de repos choisi (recherche 3, idées 13 et 14)

## Tranche 5 : kanji

- [ ] Mini-jeux kanji, dont les « kanji jumeaux » (idée 6)
- [x] Kanji par composants, en test au Labo (`#/kanji`, interrupteur `kanji`) : 546 kanji, mots-clés des composants écrits à la main, familles qui chantent pareil avec leur consistance réelle, Kon demande la lecture d'un nouveau kanji d'une famille connue (`docs/superpowers/specs/2026-12-02-kanji-design.md`)
- [ ] Mnémonique écrite par Brian pour chaque kanji (recherche 6, idée 4)
- [x] Tracé au doigt ou au stylet avec contrôle du sens et de la forme de chaque trait, ordre des traits animé, KanjiVG (idée 5)
- [ ] Mesurer les devinettes de lecture (`kanji_guess`) après quelques semaines
- [x] Écrire pour de vrai, en test au Labo (`#/ecrire`, interrupteur `writing`) : mots et phrases courtes des histoires écrits librement au stylet ou au doigt, reconnaissance KanjiCanvas caractère par caractère (ordre des traits libre), dictée, copier puis rappeler, écrire depuis le français, « Les kanji que je rate » (`docs/superpowers/specs/2026-12-03-ecrire-design.md`)
- [ ] Mesurer `writing_done` après quelques semaines ; des modèles pour les petits kana et ー si les sosies gênent

## Tranche 6 : univers

- [x] Personnages originaux et réactions de Kon (v0.3)
- [x] Saisons du sanctuaire et cuisine de la grand-mère pour les histoires de cuisine (v0.3)
- [ ] Autres décors (atelier d'Edo, salon de thé, rue de Tokyo) pour les histoires et les jours à thème
- [ ] Petite histoire qui avance avec la progression
- [x] Musique de fond au choix, éteinte par défaut, baissée sous les voix japonaises et en pause sur les écrans d'écoute (`docs/superpowers/specs/2026-12-05-ambiance-temps-design.md`)
- [ ] Installer les premiers morceaux libres dans `frontend/public/music/` (mode d'emploi : `README.md` du dossier)
- [x] Temps passé par activité et par jour, en temps actif, dans Mon bilan et en une ligne en fin de séance et d'histoire

## Tranche 7 : amis

- [x] Comptes séparés et inscriptions ouvertes (realm `akane`)
- [x] v0.3 : profils (12 personnages, foulard, accessoires, fonds) et 26 succès à sceaux qui débloquent les cosmétiques (`docs/superpowers/specs/2026-12-01-village-design.md`)
- [x] Le village (apprenants et activité, réactions), la place (discussion, stickers maison), la boîte à idées ; l'onglet Village remplace l'onglet Profil

- [ ] Ouverture de l'accès et vie à plusieurs

## Tranche 8 : le monde (`docs/superpowers/specs/2026-12-05-monde.md`)

- [x] PR 1, premiers pas : `#/monde` après la séance (interrupteur `monde`), le sanctuaire en papier découpé (PixiJS), son avatar, Kon et le début du prologue
- [x] PR 2, quêtes, objets et mots (pack `monde`), v0.17
- [x] PR 3, ma maison, v0.19
- [x] PR 4, les voisins (présence), v0.20
- [x] PR 5, le village entier, v0.23
- [x] Les épisodes : arc d'hiver, épisodes 1 et 2 (v0.23), 3 「お正月」 (s'ouvre le 31 décembre)
- [ ] Épisodes 4 「古いやかん」 et 5 「一つ目」, un par semaine
- [ ] Intérieurs, clocher de Suzu, Saru et la source chaude, le port, les arcs des autres saisons

## Tranche 9 : le chantier UX (spec https://claude.ai/artifact/2cnS4tQKWrdmfKwQddsHew)

- [x] Le chargement de séance : la première carte d'abord (v0.30.2)
- [x] Phase 1, mesurer : fonctions utilisées, mesures de terrain (`perf`), tableau de bord (`docs/superpowers/specs/2026-12-07-mesures-design.md`)
- [ ] Maquettes avant/après à valider par Brian (https://claude.ai/artifact/FaDjNTgyi9Sh8L12PWqs25), branche `ux-maquettes`
- [ ] Phase 2, ranger l'Accueil et la fin de séance (2 étapes au plus après les cartes)
- [ ] Phase 3, mouvement et attente
- [ ] Phase 4, le rappel du jour (notification, heure par compte, 7 h à minuit)
- [ ] Phase 5, la famille des boutons
- [ ] « Mes fonctions » pour l'apprenant, le questionnaire du week-end
- [ ] L'atelier : histoires de kanji des paliers 4 à 8 (paliers 1 à 3 écrits)
- [ ] L'oral (mis de côté le 5 décembre)

## Hors tranche

- [x] Qualité de service : un budget mesuré par fonctionnalité (latence des endpoints, rendu de l'Accueil, CLS, poids du build et des polices, monde chargé seulement sur `#/monde`), vérifié en CI par le job `qos` et par chaque `vite build` (`docs/qualite-de-service.md`)
- [ ] Mode hors ligne, si l'usage le demande
- [ ] Résumé quotidien des stats lisible par la session de nuit (à décider en tranche 3)
