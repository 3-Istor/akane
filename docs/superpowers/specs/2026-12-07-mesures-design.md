# Mesures : les fonctions utilisées et la fluidité sur le terrain

7 décembre 2026. Phase 1 du chantier UX (spec : https://claude.ai/artifact/2cnS4tQKWrdmfKwQddsHew). Brian veut « la
blinde de stats vraiment utiles », sans jamais retirer une fonction toute seule : avec un ou deux apprenants, une
fonction jamais utilisée est une fonction à remontrer, pas à supprimer.

## Ce qui est mesuré

| Question | Source | Où on la lit |
| --- | --- | --- |
| Quelles fonctions sont vraiment utilisées, combien de jours sur 30 ? | `events`, `screen_view`, `time_spent`, révisions de cartes de lecture, histoires finies, épisodes joués | `GET /api/me/features`, `GET /api/admin/features`, Tableau de bord |
| Quelles fonctions sont en sommeil ou jamais essayées ? | les mêmes, sur 180 jours (durée de garde des événements) | idem |
| L'app est-elle fluide sur le téléphone ? | `perf` envoyés par `lib/rum.js` : INP, LCP, changement d'écran, accueil → première carte, chaque chemin d'API | `GET /api/admin/perf`, Tableau de bord |
| Les étapes après les cartes sont-elles faites ou passées ? | `session_step` (`shown`, `later`) | Tableau de bord, événements |

## Règles

- Rien n'est stocké deux fois : tout se calcule à la lecture.
- Ouvrir une fiche du Labo, y voter, une suggestion montrée ou touchée, une mesure `perf` : ce n'est pas utiliser.
- Les chemins d'API n'emportent ni identifiant ni mot (`/kanji/{x}`).
- Les mesures partent quand la page est cachée, avec les autres événements ; elles ne passent jamais avant un premier
  affichage (le module se charge une fois l'Accueil dessiné).
- Seuls les admins voient le tableau ; un apprenant ne voit que ses propres fonctions.

## Ensuite

- « Mes fonctions » pour l'apprenant, en tête d'Expériences (maquette du 7 décembre), une fois la maquette validée.
- Les variantes à choisir et l'alternance par semaine (spec UX, « Essayer plusieurs versions d'un écran »).
