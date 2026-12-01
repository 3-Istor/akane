# Akane v0.1.2 : lecture d'un mot, coups d'œil, « Je reconnais »

1er décembre 2026. Approuvé par Brian dans la conversation (sans la séparation des mots soulignés : le trait continu reste, pour entraîner à repérer les mots).

## Pourquoi

Premier usage réel : Brian reconnaît la plupart des kanji de vue et connaît les mots à l'oral, mais a oublié la lecture de ~90 % des kanji. Il a lu l'histoire avec les furigana de tout le texte. Il veut :
- voir la lecture d'un seul mot sans afficher tout le texte en furigana ;
- distinguer « je cherche la lecture » de « je cherche le sens » ;
- ne pas ajouter 50 mots à ses révisions après chaque histoire ;
- un choix intermédiaire au test de niveau.

## Ce qui change

1. **Deux gestes sur un mot de l'histoire.** Pointeur fin (souris) : survol = furigana de ce mot seulement ; clic = traduction (popover existant). Tactile : premier toucher = furigana du mot ; deuxième toucher sur le même mot = traduction. Le bouton « furigana partout » reste, désactivé par défaut (préférence mémorisée).
2. **Coups d'œil enregistrés.** Chaque lecture ou traduction demandée crée une ligne `lookup_logs` (user, kind `reading` ou `meaning`, item lié si connu, story et index de segment, date). Un même mot dans la même histoire n'est enregistré qu'une fois par kind (côté front, une fois par ouverture d'histoire suffit).
3. **Lien segment → mot.** Les segments d'histoire gagnent un champ optionnel `s` : le slug du mot de vocabulaire qu'ils représentent (doit exister). Les 8 histoires sont annotées.
4. **Fin d'histoire.** « J'ai fini » propose la liste des mots cherchés (segments avec `s`, lecture ou sens), cochés par défaut, au lieu de tous les mots de l'histoire. Envoi `{add_words: true, word_slugs: [...]}` ; le serveur n'ajoute que ces mots (ceux sans carte), toujours étalés à partir de demain, 3 par jour. Sans `word_slugs`, comportement actuel (compatibilité).
5. **Carte de révision : bouton « Lecture ».** Au recto, un bouton discret affiche la lecture (kana) au-dessus du mot sans retourner la carte, et enregistre un coup d'œil `reading` sur l'item. N'influence pas la note FSRS.
6. **Test de niveau : « Je reconnais ».** Troisième bouton entre « Je connais » et « Je ne connais pas ». Le mot reçoit une carte avec une révision « Bien » (3) appliquée, `verified` remis à False, `introduced_at` à l'epoch comme les mots connus. `recognized` plafonné à 100.
7. **Progression.** Nouveau bloc « Ce que tu cherches » : nombre de lectures cherchées et de sens cherchés sur 30 jours, et les 5 mots les plus cherchés (jp, lecture, sens).

## API

- `POST /api/lookups` `{kind: "reading"|"meaning", item_slug?: str, story_slug?: str, segment_index?: int}` → 204. Item inconnu → 422 ; story inconnue → 404.
- `POST /api/placement` accepte `recognized: [slug]` (max 100).
- `POST /api/stories/{slug}/finish` accepte `word_slugs?: [slug]` (max 50, slugs inconnus ignorés).
- `GET /api/stats` ajoute `lookups_30d: {reading: int, meaning: int}` et `top_lookups: [{slug, jp, reading, meaning_fr, count}]` (5 max).
- `GET /api/stories/{slug}` renvoie `s` dans les segments.

## Contraintes

Migration 0004 rétrocompatible (nouvelle table seulement). Tout filtré par utilisateur. Français, pas de tiret cadratin, pas d'emoji. Tokens de thème uniquement. Cibles tactiles ≥ 44 px sauf mots du texte (déjà accepté). `make check` vert.
