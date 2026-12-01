# Akane v0.2 : cartes « lecture », réponses tapées, pièges

1er décembre 2026. Demandé par Brian après une première journée : il reconnaît les kanji de vue et connaît les mots à l'oral, mais a oublié la lecture de la plupart des kanji. Il veut, comme sur WaniKani, pouvoir taper la lecture (en romaji converti en kana) sur ordinateur, que ses réponses soient gardées, et que les erreurs répétées sur un même mot ou entre deux mots soient repérées et travaillées. Une faute isolée ne compte pas : seule la répétition est un signal.

## Ce qui change

1. **Deux cartes par mot qui contient des kanji.** La carte « sens » (actuelle) et une carte « lecture » : recto = le mot en kanji, « Comment ça se lit ? » ; verso = lecture, sens, exemple. Les mots tout en kana n'ont qu'une carte « sens ». Chaque carte a son planning FSRS propre.
2. **Arrivée des cartes « lecture ».** À chaque `POST /api/session/start`, jusqu'à 5 nouvelles cartes « lecture » par jour (réglage `reading_per_day`, 0 à 20, défaut 5), en plus des nouveaux mots. Éligibles : mots à kanji dont la carte « sens » a déjà été révisée un jour précédent (pas aujourd'hui). Priorité : nombre de coups d'œil « lecture » sur le mot (desc), puis `freq_rank`. Elles ne comptent pas comme « solides » avant une vraie réussite (comme les autres).
3. **Jamais le même jour.** Si la carte « sens » et la carte « lecture » d'un même mot sont toutes deux dues, seule la carte « sens » est servie ce jour-là ; la carte « lecture » reste due et passe le lendemain.
4. **Réponse tapée (cartes « lecture »).** Sur ordinateur (pointeur fin), un champ de saisie convertit le romaji en kana pendant la frappe (bibliothèque WanaKana, MIT). Sur téléphone, mode « dans ma tête » par défaut avec un bouton « Taper ». Validation par Entrée :
   - correct : lecture exacte (katakana et hiragana équivalents) ;
   - presque : une seule différence de kana, ou des voyelles longues manquantes ou en trop (toutes pardonnées, とうきょう tapé ときょ), de petit っ, ou ん/ぬ final ; affiché « Presque », pas compté comme une erreur répétée. Un reste de romaji (sauf un n final, lu ん) n'est jamais « presque » ;
   - une confusion n'est cherchée que pour une réponse fausse : un mot à un kana près (きよう pour きょう) reste « presque » et n'est pas noté comme confusion. Les paires (A pour B) et (B pour A) comptent ensemble ;
   - faux : sinon.
   La carte se retourne avec le verdict ; une note est présélectionnée (correct → Bien, presque → Difficile, faux → À revoir) mais Brian peut en choisir une autre. Le serveur recalcule le verdict lui-même.
5. **Réponses gardées.** Chaque réponse tapée crée une ligne `answer_logs` (user, card, item, kind, typed, normalisé, verdict, `confused_with_item_id` si la réponse fausse est exactement la lecture d'un autre mot du vocabulaire qui partage au moins un kanji ou qui s'écrit pareil en kana, date).
6. **Pièges.** `GET /api/pitfalls` renvoie, sur 60 jours :
   - **erreurs répétées** : même mot, même réponse fausse normalisée, au moins 2 fois ;
   - **confusions** : paires (mot, mot confondu) apparues au moins 2 fois.
   Chaque entrée : le ou les mots (jp, lecture, sens, exemple), la réponse fausse, le nombre, la dernière date. Pas de texte généré par une IA au moment de l'usage.
7. **Écran « Tes pièges ».** Accessible depuis la progression quand il y en a. Pour une confusion : les deux mots côte à côte (kanji, lecture, sens, phrase d'exemple), le kanji commun mis en évidence. Pour une erreur répétée : le mot, la réponse habituelle barrée, la bonne lecture en grand. Bouton « Réviser ces mots maintenant » qui avance la date due de leurs cartes « lecture » à maintenant.
8. **Progression.** Deux compteurs : « sens solides » et « lectures solides » (l'ancien « mots solides » devient « sens solides ») ; le bloc « Ce que tu cherches » reste.

## Données

- `cards.kind` (`meaning` | `reading`), non nul, défaut serveur `meaning`. Unicité `(user_id, item_id, kind)` à la place de `(user_id, item_id)`. Migrations 0005 (ajouts, en une transaction) et 0006 (nouvel index unique construit sans bloquer, puis retrait de l'ancienne contrainte), séparées pour qu'un échec de la seconde puisse être relancé seul. Compatibles avec la v0.1.2 : l'ancien code insère sans `kind` et obtient `meaning`. Pendant le déploiement, une v0.1.2 encore en service peut montrer une carte de lecture comme une carte de sens, le temps que les nouveaux pods prennent le relais.
- `users.reading_per_day` int défaut 5.
- Table `answer_logs` (migration 0005).
- `CardOut` gagne `kind`. `POST /api/reviews` accepte `typed?: str` (max 40) ; la réponse gagne `verdict?: "correct"|"close"|"wrong"`. Les statistiques renvoient `solid_meaning`, `solid_reading` (et gardent `solid` = somme pour compatibilité).
- `PATCH /api/me/settings` accepte `reading_per_day`.

## Hors périmètre

Taper le sens en français (dysorthographie : l'auto-évaluation reste la règle), écrire en kanji avec un IME, exercices de choix entre deux mots confondus (v0.2.1), explications rédigées pour chaque piège (préparées hors ligne plus tard).

## Contraintes

Français, pas de tiret cadratin, pas d'emoji, tokens de thème. Tout filtré par utilisateur. `make check` vert. Une cible tactile ≥ 44 px.
