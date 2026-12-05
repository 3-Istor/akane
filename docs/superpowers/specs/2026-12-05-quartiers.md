# Les quartiers du sanctuaire : la carte de progression

Conception du 5 décembre 2026, d'après la proposition 1 de R2 (« Les quartiers du sanctuaire »), choisie par Brian. Lore : `bible-lore.md` (une lanterne par mot, Suzu fendue, sections 2.2 et 3). Mouvement : `mouvement.md`. Le monde de jeu reprend la même géographie (`monde.md`, section 3.2).

## 0. En bref

- Une carte illustrée et animée : **le sanctuaire au centre, 12 quartiers autour**, un par thème du contenu (`backend/content/words/01` à `12`).
- **Une lanterne par mot** (706 aujourd'hui), allumée selon l'état FSRS de la carte de sens : éteinte (pas vu), braise (en cours), chaude (ancré), pleine lumière (retenu), et un vacillement ambré pour les mots fragiles. Après une pause, les lanternes **pâlissent** honnêtement.
- Chaque quartier a **3 cercles** (`tier` 1, 2, 3) : le noyau d'abord, puis le quotidien, puis la nuance. Rien n'est verrouillé.
- Toucher un quartier : son habitant, ses chiffres, ses mots par état, **le mot du quartier**, une curiosité, et **une seule action**.
- Données calculées à la requête (`GET /api/map`), sans table ; un seul champ de contenu nouveau : `tier` par mot.

## 1. Principes (repris de R2 et tenus)

1. **L'état vient des cartes FSRS, mot par mot**, jamais d'une position dans un chemin : réorganiser un thème ou ajouter des mots ne fait jamais mentir la carte. Un mot ajouté apparaît éteint, jamais « fait ».
2. **Aucun ordre imposé, aucun verrou** : le cercle 2 est seulement plus pâle tant que le cercle 1 n'a pas la moitié de ses mots ancrés.
3. **Honnête après une pause** : la lumière suit la rétrievabilité du jour ; la carte dit ce qui s'est estompé et combien de minutes le raviveraient, sans reproche.
4. **Une action par vue** (les tableaux de bord seuls ne changent rien, Kaliisa 2023, cité dans R2).
5. **Un seul chiffre de « mots retenus »** : celui de l'Accueil (carte de **sens** avec une stabilité d'au moins 21 jours). L'audit relève que Mon bilan en affiche un autre (sens plus lectures) : l'unification est un prérequis de ce chantier.

## 2. La géographie

### 2.1 Disposition

Vue de dessus, le sanctuaire en haut au centre (sur sa colline), le village en éventail en dessous, la rivière en bas. Format portrait (390 × environ 760 px utiles), défilable verticalement si besoin, zoom natif du navigateur permis.

```
                         [ 稲荷 le sanctuaire ]
              12 atelier         03 clocher        09 teinturerie
                      \              |               /
          08 école ---- 01 PLACE (camphrier, panneau) ---- 11 kissaten
                      /              |               \
          07 maisons        02 marché   04 boulier      05 gare
                      \              |               /
                 06 terrain ~~~~~~ 10 rivière et colline ~~~~~~
```

### 2.2 Les douze quartiers

| Fichier | Quartier | Japonais | Habitant | Motif dessiné | Lanternes |
|---|---|---|---|---|---|
| 01 personnes | La place | 広場 | Tsuru | camphrier, banc, panneau | guirlande autour de l'arbre |
| 02 cuisine et boissons | Le marché | 市場 | Obaachan, Rai | étals et auvents | lanternes rouges des étals |
| 03 temps | Le clocher de Suzu | 鈴の やぐら | Suzu | tour de bois, cadran solaire | lanternes sur les poutres |
| 04 nombres et compteurs | Le boulier | そろばん屋 | Saru | comptoir, boulier géant | perles du boulier lumineuses |
| 05 lieux et voyage | La gare | 駅 | Ken, le chef de gare | quai, horloge, rails | lampes du quai |
| 06 actions | Le terrain | 河原 | Kuma | berge, ballon, cannes à pêche | lanternes flottantes (tōrō nagashi) |
| 07 maison et objets | Les maisons | 家 | toi | toits de cuivre, ta maison | lanternes de porte |
| 08 études et travail | La petite école | 寺子屋 | Mike | pupitres, étagères | lampes de lecture |
| 09 adjectifs | La teinturerie | 染め物屋 | Shika | tissus qui sèchent | lanternes de couleur (une teinte par adjectif de couleur) |
| 10 nature et météo | La rivière et la colline | 川と 丘 | Kero | pont, bambous, roseaux | lucioles |
| 11 expressions | Le kissaten | 喫茶店 | Yuki | façade, noren, tasses | lampes de la vitrine |
| 12 culture et histoire | L'atelier de Gen-san | 源さんの 工房 | Gen-san | lanternes en cours, copeaux | lanternes de papier de l'atelier |

Les **quatre familles fines** de Mon bilan (jours de la semaine, compteurs, nombres, temps relatif) sont des **ruelles** dans leurs quartiers (03 et 04) : une petite rangée de lanternes à part, nommée (« La ruelle des jours »).

## 3. Les lanternes

### 3.1 États (carte de **sens**)

| État | Code | Règle | Dessin |
|---|---|---|---|
| Pas vu | `U` | pas de carte, ou carte `new` | contour d'encre sur papier, éteinte |
| En cours | `L` | stabilité < 7 j | braise : cœur orangé à 40 % d'opacité |
| Ancré | `A` | 7 j ≤ stabilité < 21 j | lumière chaude, halo petit |
| Retenu | `R` | stabilité ≥ 21 j | pleine lumière dorée, halo large, petite flamme vermillon |
| À raviver | `E` | lumière `A` ou `R`, pas fragile, et rétrievabilité du jour < 0,8 | même lanterne que sa lumière, baissée de moitié et un fin cercle pointillé (« à raviver ») |
| Fragile | `f` | lumière `L` ou `A` (jamais un mot retenu) et l'un des codes de Mon bilan : sangsue (`bilan.is_leech` : 3 oublis, ou 4 « À revoir » hors première présentation de chaque carte, sens et lecture ensemble), confusion (lecture tapée ou jumeaux), cherché 3 fois en 14 j, erreur dorée de moins de 14 j | vacillement ambré lent, petite fêlure dessinée |

Les états sont **exclusifs**, vérifiés dans cet ordre : `U`, puis `f`, puis `E`, puis la lumière `L`, `A` ou `R` ; U + L + A + R + E + f = le total du quartier. La lanterne garde sa lumière (`[slug, cercle, lumière, drapeaux]`, drapeau 1 fragile ou 2 à raviver, jamais les deux) : une lanterne retenue à raviver reste dessinée retenue, à mi-lumière, mais elle est comptée « à raviver » et non « retenue » dans le quartier. Le chiffre unique de mots retenus reste celui de l'Accueil (`retained_total`). Fragile désigne ainsi une minorité de mots qui résistent vraiment : un mot retenu n'y est jamais, et les « À revoir » de la présentation ne comptent pas.

La **carte de lecture** apparaît en option : un point intérieur doré quand la lecture du même mot est retenue (bouton « Montrer les lectures »). Pas en v1 si le temps manque.

### 3.2 Les cercles (tiers)

Dans chaque quartier, les lanternes sont rangées en trois rangées concentriques autour du motif central : **cercle 1 au plus près**, cercle 3 à l'extérieur. On voit d'un coup d'œil si le noyau tient. Le cercle 2 (et 3) est dessiné plus pâle tant que le cercle précédent a moins de la moitié de ses mots ancrés ou retenus ; il reste touchable.

### 3.3 Combien de lanternes

706 lanternes en tout (54 à 65 par quartier sauf l'atelier, 42). Chaque lanterne est un petit groupe SVG (un cercle de halo, un corps), sans animation individuelle : le coût de peinture reste faible. Un mot ajouté au contenu ajoute une lanterne au bout de sa rangée.

## 4. Ce qui bouge

Toutes les règles de `mouvement.md` s'appliquent (transform et opacity, pause hors écran, coupé sous mouvement réduit).

- **Respiration** : les lanternes `R` respirent ensemble par quartier (un seul `@keyframes` d'opacité sur le groupe du quartier, durées différentes d'un quartier à l'autre : 3,6 à 5,4 s).
- **Fragiles** : un seul groupe par quartier porte le vacillement (opacité irrégulière, 2,7 s), donc au plus 12 boucles en plus.
- **Allumage depuis la dernière visite** : le client garde dans `localStorage` (`akane.map.seen`) l'état de chaque lanterne à la dernière ouverture. À l'ouverture suivante, les lanternes passées à `R` s'allument **une à une** (90 ms d'écart, les 12 premières animées, les autres d'un coup), avec le son `lantern` une fois ; celles passées à `A` montent de braise à chaud. Une phrase : 「あかりが ふえた！」 « 7 lanternes de plus depuis mardi ».
- **Brume** : un quartier où aucun mot n'a été vu est voilé de brume qui dérive lentement ; elle se lève (fondu de 1,2 s) au premier mot vu.
- **Ambiance** : particules de saison et météo de fiction du jour (`Ambient`, `mouvement.md` 6.3), au plus 10 particules ; la nuit réelle, le ciel s'assombrit et les lanternes comptent davantage.
- **Kon** se pose au bord du quartier du **mot du jour** de Tsuru (le quartier le plus utile aujourd'hui : section 5.3), remue la queue quand on le touche.
- **Entrée** : depuis Progrès, la carte s'ouvre par une View Transition (le petit aperçu de carte de Progrès s'agrandit) ; toucher un quartier zoome dessus (transformation du conteneur SVG, 320 ms, `--ease-paper`) et la fiche monte du bas.

## 5. Toucher un quartier

Une feuille du bas (`@starting-style`), dans cet ordre :

1. **En-tête** : nom du quartier (japonais avec furigana, puis français), l'habitant (avatar et une réplique courte de son registre, avec ▶ si l'audio existe : 「いらっしゃいませ」 pour le kissaten).
2. **Chiffres** : « 18 retenus sur 65 · 9 ancrés · 4 fragiles · 2 à raviver », puis une ligne par cercle (barre de lanternes miniatures, pas de pourcentage).
3. **Le mot du quartier** (5.3), grand, avec furigana, sens au toucher, ▶.
4. **Une curiosité** (5.4).
5. **Les mots par état** : onglets « Retenus », « Ancrés », « En cours », « Fragiles », « Pas vus » ; chaque mot est un lien vers sa fiche (`#/bilan/mot/<slug>`). Les « Pas vus » montrent le mot, pas de quiz.
6. **Une action** (5.2).

### 5.2 L'action unique

Choisie par le serveur selon l'état du quartier, une seule :
- des mots **à raviver** ou **fragiles** et dus : « Raviver ces 6 lanternes » ouvre la séance avec ces cartes dues en tête (même mécanisme que le plan de nuit : réordonner les cartes dues, **jamais** une carte non due) ;
- sinon, des mots **pas vus** dans le cercle le plus bas non fini : « Découvrir des mots d'ici » : pendant 7 jours, les nouveaux mots du quota viennent d'abord de ce quartier et de ce cercle (colonne `users.map_focus`, JSON `{theme, tier, until}`, lue par `POST /api/session/start` ; une seule focalisation à la fois ; annulable) ;
- sinon (tout est retenu) : « Relire le souvenir » (l'histoire du conteur du quartier, `bible-lore.md` section 8).

### 5.3 Le mot du quartier

Un mot par quartier et par jour de Paris (graine = utilisateur + jour + quartier), choisi dans cet ordre : un mot fragile dû aujourd'hui, un mot en cours, un mot ancré estompé, sinon un mot retenu (« un souvenir »). Jamais un mot pas vu. Le même mot sert au panneau de Tsuru dans le monde.

### 5.4 Les curiosités

`backend/content/quartiers.json` : par quartier, 5 à 10 curiosités courtes (fr, en), chacune liée à un mot du quartier : « Au marché, on compte les pommes avec 〜こ, mais les poissons avec 〜ひき. » Une par jour, tournante. Toucher le mot de la curiosité ouvre sa glose. Validées par la synchro de contenu (mot existant, pas de tiret long).

### 5.5 Les découvertes

Quelques **secrets** de la carte, sans compteur : toucher 3 fois le camphrier de la place fait tomber une feuille avec le mot 「き」 ; toucher Suzu la nuit fait entendre le dernier mot retenu du jour ; une lanterne du marché, touchée quand tout le cercle 1 du marché est retenu, montre le petit tanuki d'Obaachan qui dort dedans. Ils rejoignent « Mes découvertes » partagées avec le monde.

## 6. Après une pause

- Si la dernière séance date de plus de 5 jours, la carte s'ouvre sur un bandeau : « Pendant ta pause, 3 quartiers se sont estompés : le marché, la gare, le clocher. Environ 12 minutes de révision pour les raviver. » Bouton unique : « Raviver le marché » (le quartier qui a le plus de mots `E`).
- Les minutes : nombre de cartes dues dans ces quartiers × médiane de temps par carte du learner (déjà calculée par Mon bilan, `duration_ms`), arrondi à 5 minutes, avec « environ ».
- **Rien ne s'éteint** : une lanterne `R` estompée reste dessinée comme retenue, à moitié lumière ; elle revient d'un coup à la révision suivante réussie (allumage, 4).
- Pas de couleur rouge, pas de « tu as perdu ». Kon : 「おかえり！」.

## 7. Le champ `tier`

### 7.1 Proposition automatique

Script `tools/content/tiers.py --propose` :
1. Pour chaque fichier de thème, ordonner les mots : étiquette `jlpt-n5` d'abord, puis `freq_rank` croissant.
2. Cercle 1 : les premiers 35 % (au moins 15, au plus 25 mots) ; cercle 2 : les 35 % suivants ; cercle 3 : le reste (et tout mot `jlpt-n4` ou sans étiquette JLPT, sauf exception à la main).
3. **Familles gardées ensemble** : une famille déclarée dans `tools/content/families.json` (les couleurs de base あか・あお・しろ・くろ ; les jours de la semaine ; les nombres de 1 à 10 ; les salutations ; la famille proche père, mère, frère, sœur) prend le cercle le plus bas de ses membres. Les couleurs secondaires (みどり, きいろ, ちゃいろ...) vont au cercle 2.
4. Sortie : `tools/content/tiers-proposed.csv` (thème, slug, jp, lecture, sens, JLPT, `freq_rank`, cercle proposé, raison : `n5-freq`, `famille:couleurs`, `n4`).

### 7.2 Vérification à la main puis application

- Brian (ou Claude avec lui) relit le CSV, thème par thème, avec une seule question : « Un voyageur en a-t-il besoin la première semaine ? » (cercle 1), « au quotidien ? » (cercle 2), « pour nuancer ? » (cercle 3). Environ une heure pour 706 mots.
- `tools/content/tiers.py --apply tiers-proposed.csv` écrit `"tier": 1 | 2 | 3` dans chaque mot de `backend/content/words/*.json` (ordre des clés conservé, diff propre).
- Validation (`backend/content/README.md`, `app/content/schema.py`) : `tier` dans {1, 2, 3} ; d'abord facultatif (repli : la règle automatique calculée au chargement), puis obligatoire quand tous sont remplis (un test marqué `xfail` comme celui des traductions anglaises, retiré à la fin).
- Le pack `survie` et le pack `monde` n'ont pas de quartier (ils ne sont pas dans les thèmes) : ils n'apparaissent pas sur la carte.

## 8. Données et API

### 8.1 `GET /api/map`

Calculé à la requête, strictement les données de l'appelant, langue de la requête pour les libellés (`_fr` gardés comme nom de champ, règle d'AGENTS.md).

```json
{
  "as_of": "2026-12-05T08:12:00+01:00",
  "retained_total": 171,
  "weather": "neige",
  "after_break": {"days": 6, "faded": ["02-cuisine-boissons", "05-lieux-voyage", "03-temps"], "minutes": 12, "action": "02-cuisine-boissons"},
  "kon_district": "03-temps",
  "districts": [
    {
      "theme": "02-cuisine-boissons", "id": "marche",
      "name_jp": "市場", "name_reading": "いちば", "name_fr": "Le marché",
      "resident": "obaachan",
      "counts": {"total": 65, "U": 12, "L": 20, "A": 15, "R": 18, "E": 2, "f": 4},
      "tiers": [{"tier": 1, "total": 22, "U": 0, "L": 3, "A": 4, "R": 15, "E": 1, "f": 1, "pale": false},
                {"tier": 2, "total": 23, "U": 4, "L": 11, "A": 6, "R": 2, "E": 1, "f": 2, "pale": false},
                {"tier": 3, "total": 20, "U": 8, "L": 6, "A": 5, "R": 1, "E": 0, "f": 1, "pale": true}],
      "lanterns": [["gohan", 1, "R", 0], ["asagohan", 1, "E", 0], ["ringo", 1, "L", 1]],
      "word_of_day": {"slug": "ringo", "why": "fragile"},
      "curiosity": {"text_fr": "…", "slug": "hiki"},
      "action": {"kind": "revive", "count": 6}
    }
  ]
}
```

- `lanterns` : `[slug, tier, état, fragile]` dans l'ordre d'affichage (cercle, puis N5, puis `freq_rank`) ; environ 706 entrées, environ 20 Ko de JSON, 5 Ko compressé.
- `GET /api/map/{theme}` : la fiche d'un quartier avec la liste des mots (jp, lecture, sens) par état, pour la feuille (chargée au toucher).
- `PUT /api/map/focus` `{theme, tier}` et `DELETE /api/map/focus` : la focalisation « Découvrir des mots d'ici » (migration : colonne `users.map_focus`, JSON nul par défaut).
- Interrupteur : la carte est **en place** (pas de test Labo), comme Mon bilan ; fiche Labo `quartiers`.

### 8.2 Calcul et coût

- Une requête sur les cartes de sens de l'utilisateur (stabilité, dernière révision, état, nombre d'oublis) ; la rétrievabilité du jour par la formule FSRS-6 déjà utilisée par Mon bilan ; les drapeaux fragiles par requêtes agrégées directes (oublis sur la carte, confusions, `lookups.pressing_item_ids`, erreurs dorées des 14 derniers jours), **sans** passer par le chargeur complet de `bilan.py` (841 ms dans l'audit).
- Budget : moins de 100 ms sur PostgreSQL avec 3 mois de données (jeu de l'audit), testé. Index `review_logs(user_id, reviewed_at)` recommandé par l'audit si une requête le demande.
- Mot du quartier et curiosité : déterministes (graine), donc stables dans la journée et testables.

### 8.3 Ce que le monde en lit

`GET /api/monde` reprend `counts` par quartier pour les guirlandes du village (part de `R` et de `E`), et `word_of_day` pour le panneau de Tsuru. Une seule fonction de service (`services/map.py`) pour les deux.

## 9. Dessin

- `tools/art/quartiers.py` (au trait de `kit.py`) écrit :
  - `quartiers-bg.svg` puis `quartiers-bg.webp` (fond aplati, 2×) : papier, colline du sanctuaire, rivière, chemins, toits et motifs des 12 quartiers, à l'heure du jour (4 variantes : matin, jour, soir, nuit ; la saison par surimpression légère : neige, feuilles, pétales) ;
  - `quartiers-layout.json` : pour chaque quartier, son cadre (pour le zoom), son point d'ancrage de nom, la position de Kon, et **trois chemins** (un par cercle, polylignes) le long desquels le client range les lanternes à intervalle régulier (capacité 30 par chemin ; au-delà, le chemin se prolonge d'une « nouvelle ruelle »).
- Le client (`components/quartiers/Map.jsx`) superpose au fond un SVG en ligne : les lanternes (`<use>` d'un symbole par état), la brume, les noms (texte DOM au-dessus pour la police et l'accessibilité), Kon.

## 10. Accessibilité

- Chaque quartier est un `<button>` avec un libellé complet : « Le marché, cuisine et boissons : 18 retenus sur 65, 4 fragiles, 2 à raviver ».
- Bouton « Voir en liste » : un tableau des 12 quartiers avec les mêmes chiffres, triable par « à raviver ».
- L'état n'est jamais porté par la couleur seule : forme (contour, braise, flamme, fêlure, pointillé) et texte dans la fiche.
- Cibles d'au moins 44 px pour les quartiers ; les lanternes ne sont pas des cibles individuelles (on passe par la fiche).

## 11. Implémentation

**Q1, « Les cercles »** : `tools/content/tiers.py` (proposer, appliquer), `families.json`, CSV proposé, champ `tier` facultatif dans le schéma et la synchro, repli automatique. Critères : `make check` ; le script est déterministe ; tout mot a un cercle (proposé ou écrit) au chargement ; test du regroupement des familles (les quatre couleurs de base au cercle 1).

**Q2, « L'API »** : `services/map.py`, `routers/map.py`, `schemas/map.py`, `GET /api/map`, `GET /api/map/{theme}`, focalisation (`users.map_focus`, migration chaînée sur la tête), prise en compte dans `POST /api/session/start`. Critères : tests des états (`U`, `L`, `A`, `R`, `E`) aux bornes 7 et 21 jours et à R = 0,8 ; fragile pour chaque code ; données d'un autre utilisateur jamais visibles ; « après une pause » à 5 jours ; focalisation qui ne fait jamais entrer une carte non due ni dépasser le quota ; moins de 100 ms sur le jeu de l'audit ; ligne dans `test_admin_delete.py` si une table apparaît (ici une colonne seulement).

**Q3, « La carte »** : `quartiers.py`, écran `#/progress/carte` (morceau à part, dans `ROUTE_SCREENS`), aperçu cliquable en tête de Progrès, fiche de quartier, liste accessible. Critères : 390 px lisible sans zoom ; Paint au repos sous 30 ms par seconde (trace CPU ×4) ; mouvement réduit respecté ; libellés complets lus par le lecteur d'écran.

**Q4, « La vie de la carte »** : allumage depuis la dernière visite, brume, Kon, mot du quartier, curiosités (`quartiers.json`), secrets, bandeau d'après pause. Critères : l'allumage ne joue qu'une fois par changement ; au plus 12 lanternes animées à la fois ; curiosités validées par la synchro ; aucune phrase de reproche (relecture des textes `map.*` dans `fr.js` et `en.js`).
