# Et maintenant ? et « Écouter » partout

3 décembre 2026, deux demandes de Brian du matin : entendre un mot partout où il apparaît, et savoir quoi faire une fois la séance du jour finie, sans chercher dans les onglets.

Ni série, ni points, ni classement, aucune IA à l'exécution. Pas de migration : tout tient dans la table `events` et les tables existantes.

## 1. « Écouter » partout où un mot apparaît

- Index : `tools/voice/make_index.py` écrit aussi `frontend/public/audio/words.json`, la liste triée des slugs du manifeste dont le fichier `words/<slug>.m4a` est bien là (un test vérifie qu'elle correspond exactement aux fichiers livrés) (706 mots, environ 6 Ko ; nginx le garde une heure comme `stories.json`). L'appli ne charge jamais `manifest.json` (400 Ko).
- `lib/audio.js` : `loadWordIndex()` (une fois, rechargé à la visite suivante si la requête échoue), `hasWordAudio(slug)`, `playSequence(urls)` (les mots l'un après l'autre ; un autre son lancé entre-temps arrête la suite, un fichier en erreur est sauté).
- `components/ListenWord.jsx` : un petit bouton 🔊 rond (le `SpeakerButton` existant), étiqueté « Écouter 晴れ », dessiné seulement quand l'index liste le mot. Index absent ou pas encore là : pas de bouton, jamais un bouton cassé.
- Où : la glose d'un mot touché dans une histoire (à côté du mot ; l'index est chargé dès l'ouverture de l'histoire pour que le bouton soit là à la première glose), la page d'un kanji (chaque mot qui l'utilise, et en haut « Écouter les mots » qui enchaîne les huit premiers mots, puisqu'une lecture seule n'a pas d'audio), la carte de contraste des jumeaux, les mots clés des scènes, l'explication d'un exercice JLPT quand l'item correspond à un mot d'Akane, le dos des cartes de lecture.
- Pendant que Kon attend une devinette sur la page d'un kanji, ni les lectures ni les boutons : le son donnerait la réponse. La question « lecture » des jumeaux garde son bouton sans le mot dans l'étiquette, pour la même raison.
- Règles inchangées : un seul son japonais à la fois (`play()` remplace le précédent, y compris l'écoute de l'histoire), les petits sons se taisent pendant le japonais.

## 2. Et maintenant ? sur l'accueil

Avant la séance du jour, l'accueil ne change pas. Une fois la séance faite, une petite planche votive en bois (ema) sous un toit, avec au plus trois étiquettes de papier pendues à un fil vermillon. CSS seulement, pas de nouvelle illustration. Chaque étiquette : une phrase, un bouton vers l'écran, et « Pas aujourd'hui ».

### API

- `GET /api/suggestions?dojo_audio=` : `{done, items: [{id, kind, feature, href, vars}]}`. `done` faux (et aucune suggestion) tant que la séance du jour (`day_logs`) n'est pas faite. `dojo_audio=true` quand le navigateur a trouvé `/audio/dojo/index.json`, que le serveur ne voit pas.
- `POST /api/suggestions/{id}/dismiss` : « Pas aujourd'hui », 204, 404 pour un id inconnu. Écrit l'événement `suggestion_dismiss` (`feature` = `suggestions`, `props.id`).
- Événements ajoutés à la liste blanche : `suggestion_shown` et `suggestion_click`, envoyés par l'appli (`props: {id, kind}`), et `suggestion_dismiss`, écrit par le serveur.
- Les textes sont dans `i18n` (`next.<id>.text`, `next.<id>.button`) ; `vars` ne porte que du contenu (mots, titres, nombres), jamais un texte écrit par quelqu'un.

### Utile maintenant : règles fixes, dans cet ordre (`backend/app/services/suggestions.py`)

1. `vigil` : la veillée est possible (après 18 h à Paris, séance faite, des mots du jour ; interrupteur `vigil`). La carte de la veillée de l'accueil s'efface alors pour ne pas dire deux fois la même chose ; son étiquette dit « Pas ce soir » (« Not tonight ») au lieu de « Pas aujourd'hui », et la range aussi comme la carte.
2. `twins` : un groupe de jumeaux prêt et dû (`twins`).
3. `write` : une phrase courte de l'histoire lue aujourd'hui, à écrire (`writing`).
4. `scene` : la scène d'une histoire lue aujourd'hui ou hier, pas encore jouée depuis (`speaking`). La suggestion de scène de l'accueil (7 jours) s'efface alors.
5. `kanji_missed` : les kanji que je rate à l'écrit, vers la dictée de ces kanji (`writing`).
6. `dojo` : le dojo, si ses voix existent, s'il a déjà été essayé et pas encore aujourd'hui (`ear_dojo`). Jamais essayé, il est une découverte.
7. `jlpt_first` (aucun test fini) ou `jlpt_retest` (dernier test fini il y a 14 jours ou plus), rien pendant un test en cours (`jlpt`).

Le plan de la nuit garde sa propre carte (avant la séance) et n'est jamais répété ici.

### À découvrir

Un test du Labo allumé que l'apprenant n'a jamais essayé, dans l'ordre : kanji, jumeaux, écrire, parler, JLPT, expédition survie, dojo (seulement si ses voix existent). « Essayé » : un de ses événements de cette fonctionnalité (sauf ouvrir sa fiche ou voter au Labo ; « Essayer » de la démo compte), un écran vu (`screen_view`), ou une ligne à lui dans la table de la fonctionnalité (tours de jumeaux, caractères écrits, scènes notées, réponses JLPT, carnet d'expédition, essais du dojo). Le texte est la ligne courte de la fiche du Labo (`lab.<id>.line`), le bouton « Essayer ». Jamais une découverte pour une fonctionnalité déjà proposée en « utile ».

### Classement et mémoire

- Une utile, puis une découverte, puis une autre utile (au plus deux utiles et une découverte ; s'il manque une sorte, l'autre ne prend pas sa place).
- Écartée (« Pas aujourd'hui ») : absente ce jour et le lendemain.
- Ignorée (montrée hier, ni touchée ni écartée) : pas montrée aujourd'hui, la suivante prend sa place. Montrée plus tôt aujourd'hui : elle reste.
- Touchée aujourd'hui : faite pour aujourd'hui.
- « Essayé » se lit en une requête agrégée (`SELECT DISTINCT` nom, fonctionnalité, écran, filtrée sur `user_id`), jamais tous les événements.
- Tout est lu dans les lignes de l'apprenant seulement ; les tests vérifient que les événements et données d'un autre ne changent rien.

### Accessibilité, 390 px

Section titrée (`aria-labelledby`), chaque étiquette dans une liste, le lien décrit par sa phrase (`aria-describedby`), « Pas aujourd'hui » étiqueté avec son action (« Pas aujourd'hui : Essayer »), confirmation dans une zone `role="status"`, le focus revient au titre de la planche quand une étiquette s'en va. Encre sur bois et sur papier au-dessus de 4,5:1. Les mots japonais ne se coupent qu'aux points `・`.

## Tests

- Backend `app/test_suggestions.py` (TestClient) : rien avant la séance, ordre utile puis découverte, chaque règle (et son contraire), interrupteurs éteints, voix du dojo, écartée aujourd'hui et demain puis de retour, ignorée hier, touchée, liste blanche, confidentialité entre apprenants, langue des titres.
- Frontend : `lib/audio.test.js` (index des mots, enchaînement), `components/ListenWord.test.jsx`, `lib/suggestions.test.js` (mots de chaque suggestion en fr et en), `components/NextSteps.test.jsx`.
- `tools/voice/test_make_index.py` : `words.json`.
