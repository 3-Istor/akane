# Rangement en 4 onglets

Conception du 5 décembre 2026, d'après l'audit UX du même jour (problèmes 5, 6, 8, 9 et 10 : pratique sans domicile,
erreurs sur 5 surfaces, Labo fourre-tout, réglages éparpillés, Village trop grand pour un onglet). Le mouvement qui
accompagne ce rangement est décrit dans `2026-12-05-mouvement.md` (PR M1 et M2 faites ici).

## La carte

| Onglet | Route | Contenu |
|---|---|---|
| Aujourd'hui | `#/` | L'Accueil, inchangé |
| Lire | `#/stories` | Les histoires (plus tard les épisodes), et l'accès à « Parler pour de vrai » |
| Pratiquer | `#/pratiquer` | « Mes erreurs » en premier, puis kanji, écrire, jumeaux, dojo, JLPT, scènes, survie (chacun derrière son interrupteur) |
| Moi | `#/moi` | Mots retenus et semaine, la place de la future carte des quartiers, puis Mon bilan, profil, village, Réglages, Expériences, tableau de bord (admins) |

Sous-écrans : `#/pratiquer/erreurs` (Mes erreurs), `#/moi/reglages` (Réglages), `#/moi/experiences` (le Labo),
`#/moi/admin` (tableau de bord). Les activités (séance, histoire, placement, dojo, test et entraînements JLPT, veillée,
scène) n'ont pas de barre : on y entre et on en sort.

## Règles

- Aucune fonction retirée ; toute ancienne adresse marche : `#/progress` devient `#/moi`, `#/labo` devient
  `#/moi/experiences` (remplacement sur place, sans entrée d'historique) ; les autres routes n'ont pas changé.
- Chaque route a son onglet ou est une activité, vérifié par `TabBar.test.jsx`.
- **Mes erreurs** rassemble les pièges, les mots `leech` ou `confused` de Mon bilan, le cahier de Kon, les jumeaux
  à revoir et les kanji ratés à l'écrit, quelques-uns de chaque avec le lien vers tous. « Réviser mes erreurs » lance la
  pratique existante de chaque sorte l'une après l'autre ; ce qui est lancé est gardé pour le jour de Paris.
- **Réglages** rassemble tous les réglages ; les interrupteurs des tests restent sur leur fiche du Labo, avec ce que
  fait la fonction et pourquoi (lien depuis Réglages).
- Le tableau de bord admin quitte le Labo pour son propre écran ; le serveur garde le contrôle d'accès.

## Ensuite

- La carte des quartiers (`2026-12-05-quartiers.md`) prend la place réservée dans Moi (`QuartersMap`).
- Lire : filtres et « prochaine histoire » (audit), puis les épisodes.
- Vie ambiante (M3, M4 de `mouvement.md`) : décor aplati et calques vivants, particules de saison, Kon vivant.
