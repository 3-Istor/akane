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
- [ ] v0.2 : cartes de lecture tapées (kana), pièges repérés à partir de deux erreurs identiques ou d'une confusion répétée (`docs/superpowers/specs/2026-12-01-v02-cartes-lecture.md`)
- [ ] v0.3 : l'univers (direction artistique v2 dans toute l'appli) : sanctuaire selon l'heure sur l'accueil, anecdotes de Kon, semaine en lanternes, omikuji du jour, Kon sur le chemin de la session, conteurs des histoires, compagnons à rencontrer (`docs/superpowers/specs/2026-12-01-v03-univers.md`)
- [ ] v0.2.1 : exercices de choix entre deux mots confondus

## Tranche 2 : voix

- [x] Audio des mots, des exemples et des phrases d'histoires, généré à l'avance sur la machine de Brian (VOICEVOX, une seule voix : 四国めたん), servi avec le frontend (`frontend/public/audio/`, `tools/voice/`) ; bouton « Écouter » au dos des cartes et « Écoute automatique »
- [x] Mode « écouter l'histoire » avec surlignage de la phrase lue (recherche 8, idée 10)
- [ ] Une voix par personnage (Kon, Yuki, Ken, grand-mère…) pour les dialogues des histoires
- [ ] Accent tonal dessiné au-dessus des kana (recherche 8, idée 11)

## Tranche 3 : boucle de nuit

- [ ] Session Claude planifiée : lit les stats, prépare l'histoire et les mots du lendemain, met en ligne
- [ ] Histoires tissées depuis la file FSRS, avec vérificateur de vocabulaire sans IA (recherche 5, idée 7)
- [ ] Tableau de bord honnête : mots solides, rétention réelle, couverture de texte (recherche 7, idée 19)
- [ ] Rappel en production et quiz éclair après l'histoire (recherche 1, idées 1 et 3)
- [ ] Pré-test avant chaque histoire (recherche 2, idée 2)

## Tranche 4 : semaine à thèmes

- [ ] Culture le mercredi, « parler de soi » le vendredi, recette du week-end avec mode cuisine pour iPad
- [ ] Séries thématiques cuisine, thé, Edo et contexte clair pour les mots nouveaux (recherche 4, idées 8 et 9)
- [ ] Ancrage « après mon thé » et semaine souple avec jour de repos choisi (recherche 3, idées 13 et 14)

## Tranche 5 : kanji

- [ ] Mini-jeux kanji, dont les « kanji jumeaux » (idée 6)
- [ ] Kanji par composants avec mnémonique écrite par Brian (recherche 6, idée 4)
- [ ] Tracé au stylet avec contrôle de l'ordre des traits, KanjiVG (idée 5)

## Tranche 6 : univers

- [x] Personnages originaux et réactions de Kon (v0.3)
- [x] Saisons du sanctuaire et cuisine de la grand-mère pour les histoires de cuisine (v0.3)
- [ ] Autres décors (atelier d'Edo, salon de thé, rue de Tokyo) pour les histoires et les jours à thème
- [ ] Petite histoire qui avance avec la progression

## Tranche 7 : amis

- [x] Comptes séparés et inscriptions ouvertes (realm `akane`)
- [ ] v0.3 : profils (12 personnages, foulard, accessoires, fonds) et 26 succès à sceaux qui débloquent les cosmétiques (`docs/superpowers/specs/2026-12-01-village-design.md`)
- [ ] v0.4 : le village (apprenants et activité), la place (discussion, stickers maison), la boîte à idées

- [ ] Ouverture de l'accès et vie à plusieurs

## Hors tranche

- [ ] Mode hors ligne, si l'usage le demande
- [ ] Résumé quotidien des stats lisible par la session de nuit (à décider en tranche 3)
