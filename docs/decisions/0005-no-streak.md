# 0005. Pas de série : mots solides et objectif hebdomadaire souple

Date : 2026-11-30

## Contexte

Brian a gardé sa série Duolingo pendant près de cinq ans en faisant le minimum, sans progresser. La série récompensait la présence, pas ce qui est retenu.

## Décision

- Pas de série de jours consécutifs, pas de points, pas de classement.
- Compteur principal : les "mots solides", c'est-à-dire un mot vérifié en révision dont la stabilité FSRS est d'au moins 21 jours. Un mot déclaré connu au test de placement ne compte qu'après une réussite en révision.
- Objectif hebdomadaire : 5 jours sur 7 avec une session terminée. Un jour manqué ne remet rien à zéro.

## Raison

La recherche (voir `docs/research/idees-recherche.md`, idées 14 et 16) décrit la série comme un mécanisme d'aversion à la perte : la peur de la perdre fait revenir, pas apprendre. Les récompenses attendues pour chaque action peuvent baisser la motivation intrinsèque, alors qu'un retour sur ce qui a progressé l'augmente. Un compteur de mots réellement retenus mesure le but.

## Conséquences

- La page Progression montre mots solides, mots en cours, la semaine et les révisions par jour.
- Un message après une absence reste neutre.
- Si des amis rejoignent Akane, ils ont la même mécanique.

## Note (décembre 2026)

L'interface dit « mots retenus » et « lectures retenues » (au lieu de « solides », jugé obscur), avec une aide « ? » et le nombre de mots « en route » (révisés au moins une fois, pas encore retenus : `meaning_learning` et `reading_learning` dans `GET /api/stats`). La définition ne change pas ; les clés de succès (`solides-10`…) non plus.
