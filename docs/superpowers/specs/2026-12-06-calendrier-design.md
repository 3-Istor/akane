# Le calendrier d'Akane : fonds, fêtes, kō et bouton de séance vivant

6 décembre 2026 (小雪 · 橘始黄). Décisions de Brian sur les maquettes du designer (`Main`, `Asanoha`, `Collines`,
`BoutonsSeance1-4`, `Calendrier`, `CalendrierFetes`, notes du designer) : les trois fonds sont gardés et tournent avec
le temps ; le calendrier est approuvé (Nouvel An grégorien, 24 sekki, 72 kō, les fêtes et hatsu-uma) ; Kon se décore
aux fêtes ; chaque fête a sa fiche « ? » ; le grand bouton de séance devient vivant (pistes 4, 5, 9, 10, 15, 19 et 20).

## 1. Ce que voit Brian

- **La ligne du calendrier** : une petite étiquette de papier d'une ligne (28 px, sa cible 44 px) en bas à gauche de
  l'image du sanctuaire, à gauche de Kon, qui ne cache ni Kon ni le torii. Un jour ordinaire, le sekki (「小雪 · Petite
  neige」) ; un jour de fête, la fête et son nom court (「花見 · Hanami」). Le kō, les sens et le reste sont dans la fiche
  « ? » qu'elle ouvre. Elle change seule avec le sekki ou la fête.
- **La fiche « ? »** (`components/calendar/CalendarSheet.jsx`, son chunk, textes `i18n/calendrier.js`) : le nom en
  japonais avec sa lecture, les dates de l'année, le sekki et le kō du jour, ce qu'est la fête, comment on la vit, deux
  ou trois choses bonnes à savoir, les mots clés avec leur lecture (un 🔊 quand Akane a l'audio du mot) et les sources,
  en lien. Pour la ligne d'un jour ordinaire : ce que sont les sekki et les kō.
- **Le salut de Kon** remplace こんにちは (ou おはよう, こんばんは) le jour même de la fête seulement (le 1er janvier pour
  le Nouvel An, pas pendant tout le décor), avec une bordure vermillon.
- **Les accessoires de Kon** dans l'image : kadomatsu et kagami-mochi, bannières rouges et inarizushi d'hatsu-uma,
  masque d'oni relevé sur la tête et masu de haricots, poupées et branche de pêcher, branche de cerisier et dango,
  koinobori et kabuto de papier, hortensias, teru teru bōzu et parapluie, bambou aux tanzaku, chōchin et cheval-
  concombre, susuki, dango et lapin, branche et feuille d'érable, chitose-ame, baquet de yuzu, bol de soba.
- **Le fond** derrière les cartes (A, B ou C, section 3).
- **Le bouton de séance vivant** (section 4).
- **Réglages › Décor › « Décor des fêtes »** (allumé par défaut) : éteint, ni accessoires, ni salut, ni fond ni bouton
  de fête ; la ligne et la fiche restent, le fond et le bouton suivent seulement l'heure et la saison.
- **Labo › « Le calendrier d'Akane »** (fiche « live », sans étude : contexte culturel et saisons, dates vérifiées).

Rien ne compte, rien ne presse : pas de compte à rebours, pas de notification, pas de série.

## 2. Les règles du calendrier

- Une seule chose à la fois : la fête de plus haute priorité du jour de Paris (`priority` : 3 ōmisoka, qui tombe dans
  le décor du Nouvel An ; 2 les fêtes ; 1 les saisons hanami, tsuyu, momiji), à égalité celle qui a commencé le plus
  tard. Une fête prime donc sur une saison (tanabata dans tsuyu, shichi-go-san dans momiji).
- Le Nouvel An japonais est le 1er janvier depuis le passage au calendrier grégorien (1er janvier 1873).
- La saison suit les sekki : le printemps commence à 立春, l'été à 立夏, l'automne à 立秋, l'hiver à 立冬. (L'image du
  sanctuaire garde ses saisons par mois : elle ne change pas ici.)
- Le jour est celui de Paris (`days.today`) ; les dates sont celles du Japon (JST), comme les almanachs.
- Rien n'est calculé à l'exécution : les dates sont dans `backend/content/calendrier.json`, proposées hors ligne et
  vérifiées, comme `tiers.csv`. Hors des années stockées, `calendar` vaut `null` et Home n'affiche aucune ligne.

## 3. Les fonds (rotation)

| Quand | Fond |
|---|---|
| Nouvel An, hatsu-uma, setsubun, hinamatsuri, jour des enfants, shichi-go-san | B, asanoha et nuages d'or (les célébrations) |
| Tanabata (avec la Voie lactée), obon, tsukimi, ōmisoka | A, nuit de lanternes |
| Hanami | C, collines roses ; momiji : C, collines rouge et or |
| Sinon, le soir et la nuit (17 h à 5 h, l'heure de l'appareil comme le sanctuaire) | A |
| Sinon, le matin et le jour | C, collines de la saison du sekki |

Le décor des fêtes éteint, seules les deux dernières lignes jouent. Le fond est un seul élément fixe derrière le contenu
(dans `body`, hors de `<main>`), peint une fois avec des tuiles SVG (`frontend/public/calendrier/fond/`), en fondu de
600 ms ; rien n'y bouge.

## 4. Le bouton de séance vivant

Le grand bouton reste un `<button>` de même taille et à la même place : son texte reste du texte, au-dessus du dessin.
Le dessin (`components/calendar/Living.jsx`) se loge dans une bande de 72 px à droite que le bouton garde toujours libre
de son libellé (le titre en 20 à 24 px selon la largeur, le sous-titre à sa gauche) : rien n'est jamais dessiné sous le
texte, et rien ne bouge quand le dessin arrive. La branche pend le long du bord droit. Titre et sous-titre en `#fffaf0`
sur vermillon : 5,0:1 (le sous-titre était en papier, 4,4:1). Vérifié pour chaque dessin, au départ et séance faite, à
320 et 390 px.

| Piste | Quand | Au départ | Séance faite | Appui |
|---|---|---|---|---|
| 19 branche de la saison | matin et jour sans fête ; hanami (cerisier), hinamatsuri (pêcher), tsuyu (hortensia), momiji (érable) | la branche du sekki : prunier, cerisier, glycine, hortensia, liseron, susuki, érable, camélia | une fleur est tombée au pied | cinq pétales (fleurs, feuilles) s'envolent, son `flip` |
| 5 soleil et lune | le soir sans fête ; tōji | le soleil à la hauteur de l'heure, sur des collines | le soleil se couche, le croissant se lève | le soleil luit, son `lantern` |
| 20 marumado | la nuit sans fête ; tsukimi (pleine lune et susuki) | la fenêtre ronde sur le ciel de l'heure | la lune se lève dans la fenêtre | la fenêtre s'avance, son `tap` |
| 4 tōrō nagashi | tanabata, obon | la lanterne sur l'eau | elle a dérivé au loin, plus petite | elle se soulève, son `lantern` |
| 9 suzu | Nouvel An, shichi-go-san, ōmisoka | la cloche et sa corde | elle repose dans un halo d'or | elle oscille, son `suzu` (nouveau) |
| 10 taiko | setsubun, jour des enfants | le tambour aux trois tomoe, une baguette | les deux baguettes croisées | la peau cède, son `taiko` (nouveau) |
| 15 masque de Kon | hatsu-uma | le masque aux yeux d'or | les yeux se ferment en sourire | le masque penche, son `ema` |

Mouvement : seulement transform et opacity. Pas de boucle : de temps en temps (toutes les 14 à 36 s, 8 fois au plus
par visite, seulement visible et page affichée) un pétale, une feuille ou un flocon descend ; à l'appui, une réponse
de 240 à 700 ms qui ne retarde pas la navigation (elle part au `pointerdown`, la navigation au clic, la transition
« enter » du routeur grandit depuis le bouton comme avant) ; une fois par jour de Paris (`akane.calendar.done`), le
passage à l'état « fait » en 900 ms au plus. Sous reduced motion, rien ne bouge (le dessin apparaît en 120 ms) ; les
sons suivent le réglage des sons.

## 5. Données, API, performance

- `backend/content/calendrier.json` : `sekki` (24, avec saison et branche), `ko` (72 : nom, lecture, sens fr et en),
  `ko_dates` (le premier jour de chaque kō, de 冬至 2025 à 冬至 2027), `naoj` (les heures du 暦要項, recopiées),
  `almanac` (la fiche des sekki et kō), `events` (14 fêtes : priorité, nom, fond, bouton, salut, textes, mots, sources,
  dates par année). Vérifié par `app/content/calendrier.py` dans la synchro : kō qui se suivent sans trou (4 à 6 jours),
  chaque sekki au jour du 暦要項, 2 ou 3 faits, 2 à 6 mots (un `slug` doit être un mot d'Akane écrit pareil), 1 à 4
  sources en https, pas de tiret long, dates dans leur année.
- `GET /api/home` (version 2) porte `calendar` : jour, saison, branche, sekki, kō (avec ses dates), l'événement
  (`greeting` seulement le jour même et décor allumé) et `decor`. `GET /api/calendar` rend le même bloc,
  `GET /api/calendar/{key}` la fiche d'une fête ou `almanac` (404 sinon). Aucune requête SQL de plus que l'utilisateur.
- Le réglage est le drapeau `fete_decor` de `users.flags` (allumé par défaut, `PATCH /api/me/settings`), affiché dans
  Réglages et non dans le Labo : pas de migration.
- Home n'importe rien de plus que la ligne et le salut : le bouton vivant et le fond viennent d'un chunk paresseux
  (`components/calendar/Decor.jsx`, 3,8 Ko gzip) monté une fois Home dessiné et le fil principal au repos ; chaque
  dessin du bouton est un petit chunk à part (0,2 à 1,7 Ko), chargé pour le dessin du jour seulement ; la fiche est
  son propre chunk. Aucun n'est précaché (`vite.sw.js`) ; hors ligne, Home va sans eux. Les accessoires de Kon
  (`frontend/public/calendrier/kon/<fête>.svg`) ne sont demandés que pendant la fête, jamais précachés.
- La ligne du calendrier dessine ses kanji dans le mincho de l'appareil : ils changent tous les cinq jours et la
  plupart sont dans des tranches de police que Home ne charge pas (la mesure : +177 Ko de polices à froid avec
  Shippori Mincho). La fiche « ? » les dessine dans les polices d'Akane.
- Les kanji rares des kō (鶺鴒, 蟋蟀, 靆...) entrent dans les polices d'Akane (`tools/fonts/subset_fonts.py` relancé) :
  une tranche de plus pour les kanji de l'appli (`kanji1` à `kanji6`, puis `kanji7` à `kanji10` pour les autres
  kanji usuels), pour que la plus grosse tranche reste sous son budget (67,3 Ko).
- Mesures (Home, Chrome CPU ×4, Fast 4G, médianes de 5, base lourde, même machine) : main 644 Ko à froid (dont 181 Ko de
  polices), cette branche 652 à 653 Ko (180 Ko de polices) une fois les textes du carnet de Kon et de l'expédition
  survie sortis du chunk principal ; le décor coûte environ 9 Ko par visite froide et le budget des octets d'une visite
  froide passe de 650 à 660 Ko (`tools/qos/browser-budget.json`, `docs/qualite-de-service.md`). Chunk principal
  147,0 Ko (budget 150),
  CLS 0, fil principal au repos 43 à 47 ms par 3 s. « Accueil complet » ignore désormais les changements du décor
  (`[data-decor]`), qui arrive après les blocs.

## 6. Voir une date en local

`scripts/dev_server.py --now <ISO en UTC>` fixe l'horloge de l'API (le jour de Paris, donc la fête) : l'heure doit
porter `Z` ou `+00:00`. L'heure du sanctuaire, du fond et du bouton est celle de l'appareil : pour un soir de fête,
réglez aussi l'horloge du navigateur (Playwright `page.clock.install`, ou l'heure du système).

```
cd backend && .venv/bin/python scripts/dev_server.py --seed --now 2027-01-01T09:30:00Z   # Nouvel An, salut de Kon
.venv/bin/python scripts/dev_server.py --now 2027-02-03T10:00:00Z                       # setsubun
.venv/bin/python scripts/dev_server.py --now 2027-03-26T09:00:00Z                       # hanami
.venv/bin/python scripts/dev_server.py --now 2027-07-07T19:30:00Z                       # tanabata, le soir
.venv/bin/python scripts/dev_server.py --now 2027-09-15T19:00:00Z                       # tsukimi
.venv/bin/python scripts/dev_server.py --now 2026-12-06T17:40:00Z --session-done        # séance faite, le soir
```

## 7. Dates et sources

Toutes les dates de 2026 et 2027 sont vérifiées ; aucune fête n'a été laissée de côté.

- Sekki : 暦要項 2026 et 2027 de l'Observatoire national du Japon (https://eco.mtk.nao.ac.jp/koyomi/yoko/2026/rekiyou262.html,
  https://eco.mtk.nao.ac.jp/koyomi/yoko/2027/rekiyou272.html ; 冬至 2025 : rekiyou252).
- Kō : noms et lectures du 暦Wiki (https://eco.mtk.nao.ac.jp/koyomi/wiki/B5A8C0E12FBCB7BDBDC6F3B8F5.html, colonne
  宝暦暦以降) ; dates proposées par `tools/calendar/propose_dates.py` (PyEphem 4.2, longitude apparente du Soleil tous
  les 5 degrés, +6 min de correction : les 48 sekki de 2026-2027 et 冬至 2025 tombent alors à moins d'une minute du
  暦要項), recoupées avec un almanach publié (can-chan.com : 霞始靆, 橘始黄, 閉塞成冬, 地始凍, 霎時施, 菊花開, 虹蔵不見,
  朔風払葉, 乃東生, 麋角解, 桜始開, 蓮始開, tous identiques) ; 半夏生 2026 (2 juillet) est aussi le 雑節 du 暦要項.
  Un kō peut différer d'un jour d'un almanach à l'autre près de minuit (2026-02-23, 2027-10-18, 2027-11-13 : à moins de
  30 min de minuit).
- Tsukimi : 暦Wiki « 中秋の名月 » (2026-09-25, 2027-09-15) ; pleine lune 2026 le 27 septembre (朔弦望 du 暦要項).
- Hatsu-uma : cycle sexagésimal calculé (2026-02-01 丙午, 2027-02-08 戊午), confirmé par bestcalendar.jp et, pour 2026,
  le site officiel du tourisme de Kyoto.
- Hanami : JMA, 開花 2026 le 19 mars et 満開 le 28 mars (PDF de l'observatoire de Tokyo), normales 1991-2020 : 24 et
  31 mars.
- Tsuyu : JMA, normales 1991-2020 du Kantō-Kōshin : 7 juin et 19 juillet (le relevé 2026 n'est pas repris : deux pages
  de la JMA ne donnent pas les mêmes dates provisoires, les normales servent les deux années).
- Momiji : la normale de l'érable à Tokyo est vers le 28 novembre (JMA, carte des normales 2020 ; 2024 relevé le 3
  décembre, 5 jours après la normale) ; fenêtre fixe du 15 novembre au 5 décembre, comme le proposait le designer.

| Événement | Règle | 2026 (décor, jour) | 2027 (décor, jour) | Fond | Bouton | Source des dates |
|---|---|---|---|---|---|---|
| 正月 shogatsu | 1er janvier (grégorien depuis 1873) ; décor du 28 déc. au 7 janv. (matsu-no-uchi du Kantō) | 28 déc. 2025 → 7 janv. 2026 ; jour 1 janv. 2026 | 28 déc. 2026 → 7 janv. 2027 ; jour 1 janv. 2027 | B | suzu | NDL (改暦 1873), nippon.com |
| 初午 hatsu_uma | premier jour du Cheval (午) de février, cycle sexagésimal | 1 févr. 2026 | 8 févr. 2027 | B | mask | calcul + bestcalendar.jp, kyoto.travel (2026-02-01) |
| 節分 setsubun | veille de 立春 (雑節 du 暦要項) | 2 févr. 2026 → 3 févr. 2026 ; jour 3 févr. 2026 | 2 févr. 2027 → 3 févr. 2027 ; jour 3 févr. 2027 | B | taiko | NAOJ 暦要項 2026, 2027 |
| 雛祭り hinamatsuri | 3 mars ; poupées dès 雨水 | 19 févr. 2026 → 3 mars 2026 ; jour 3 mars 2026 | 19 févr. 2027 → 3 mars 2027 ; jour 3 mars 2027 | B | branch (momo) | convention (nippon.com) |
| 花見 hanami | Tokyo : 2026 relevé JMA (開花 19 mars, 満開 28 mars) ; 2027 normales JMA 1991-2020 (24 et 31 mars), + 7 jours | 19 mars 2026 → 4 avr. 2026 ; jour 19 mars 2026 | 24 mars 2027 → 7 avr. 2027 ; jour 24 mars 2027 | C-hanami | branch (sakura) | JMA (PDF 2025, 2026) |
| こどもの日 kodomo | 5 mai ; koinobori dès le 20 avril | 20 avr. 2026 → 5 mai 2026 ; jour 5 mai 2026 | 20 avr. 2027 → 5 mai 2027 ; jour 5 mai 2027 | B | taiko | jour férié (nippon.com) |
| 梅雨 tsuyu | normales JMA 1991-2020 du Kantō-Kōshin (7 juin, 19 juillet) | 7 juin 2026 → 19 juil. 2026 ; jour 7 juin 2026 | 7 juin 2027 → 19 juil. 2027 ; jour 7 juin 2027 | règle de l'heure | branch (ajisai) | JMA, 関東甲信 (確定値 table) |
| 七夕 tanabata | 7 juillet ; bambou dès le 1er | 1 juil. 2026 → 7 juil. 2026 ; jour 7 juil. 2026 | 1 juil. 2027 → 7 juil. 2027 ; jour 7 juil. 2027 | A | lantern | convention (nippon.com) |
| お盆 obon | 13 au 16 août (la plupart du Japon) | 13 août 2026 → 16 août 2026 ; jour 13 août 2026 | 13 août 2027 → 16 août 2027 ; jour 13 août 2027 | A | lantern | nippon.com |
| 月見 tsukimi | 十五夜 (中秋の名月) de l'Observatoire, la veille et le lendemain | 24 sept. 2026 → 26 sept. 2026 ; jour 25 sept. 2026 | 14 sept. 2027 → 16 sept. 2027 ; jour 15 sept. 2027 | A | window | NAOJ 暦Wiki 中秋の名月 (2026-09-25, 2027-09-15) |
| 紅葉 momiji | fenêtre fixe 15 nov. - 5 déc. autour de la normale JMA de Tokyo (≈ 28 nov.) | 15 nov. 2026 → 5 déc. 2026 ; jour 15 nov. 2026 | 15 nov. 2027 → 5 déc. 2027 ; jour 15 nov. 2027 | C-momiji | branch (momiji) | JMA (carte 2020), weathernews (écart à la normale) |
| 七五三 shichigosan | 15 novembre, la veille et le lendemain | 14 nov. 2026 → 16 nov. 2026 ; jour 15 nov. 2026 | 14 nov. 2027 → 16 nov. 2027 ; jour 15 nov. 2027 | B | suzu | nippon.com |
| 冬至 toji | 冬至 du 暦要項 | 22 déc. 2026 | 22 déc. 2027 | règle de l'heure | sun | NAOJ 暦要項 2026, 2027 |
| 大晦日 omisoka | 31 décembre | 31 déc. 2026 | 31 déc. 2027 | A | suzu | convention |

| Sekki | 2026 (JST, 暦要項) | 2027 (JST, 暦要項) | Saison | Branche |
|---|---|---|---|---|
| 立春 りっしゅん | 2026-02-04 05:02 | 2027-02-04 10:46 | printemps | ume |
| 雨水 うすい | 2026-02-19 00:52 | 2027-02-19 06:33 | printemps | ume |
| 啓蟄 けいちつ | 2026-03-05 22:59 | 2027-03-06 04:40 | printemps | ume |
| 春分 しゅんぶん | 2026-03-20 23:46 | 2027-03-21 05:25 | printemps | sakura |
| 清明 せいめい | 2026-04-05 03:40 | 2027-04-05 09:17 | printemps | sakura |
| 穀雨 こくう | 2026-04-20 10:39 | 2027-04-20 16:18 | printemps | fuji |
| 立夏 りっか | 2026-05-05 20:49 | 2027-05-06 02:25 | ete | fuji |
| 小満 しょうまん | 2026-05-21 09:37 | 2027-05-21 15:18 | ete | ajisai |
| 芒種 ぼうしゅ | 2026-06-06 00:48 | 2027-06-06 06:26 | ete | ajisai |
| 夏至 げし | 2026-06-21 17:25 | 2027-06-21 23:11 | ete | ajisai |
| 小暑 しょうしょ | 2026-07-07 10:57 | 2027-07-07 16:37 | ete | asagao |
| 大暑 たいしょ | 2026-07-23 04:13 | 2027-07-23 10:05 | ete | asagao |
| 立秋 りっしゅう | 2026-08-07 20:43 | 2027-08-08 02:27 | automne | asagao |
| 処暑 しょしょ | 2026-08-23 11:19 | 2027-08-23 17:14 | automne | susuki |
| 白露 はくろ | 2026-09-07 23:41 | 2027-09-08 05:28 | automne | susuki |
| 秋分 しゅうぶん | 2026-09-23 09:05 | 2027-09-23 15:02 | automne | susuki |
| 寒露 かんろ | 2026-10-08 15:29 | 2027-10-08 21:17 | automne | susuki |
| 霜降 そうこう | 2026-10-23 18:38 | 2027-10-24 00:33 | automne | momiji |
| 立冬 りっとう | 2026-11-07 18:52 | 2027-11-08 00:39 | hiver | momiji |
| 小雪 しょうせつ | 2026-11-22 16:23 | 2027-11-22 22:16 | hiver | tsubaki |
| 大雪 たいせつ | 2026-12-07 11:53 | 2027-12-07 17:38 | hiver | tsubaki |
| 冬至 とうじ | 2026-12-22 05:50 | 2027-12-22 11:42 | hiver | tsubaki |
| 小寒 しょうかん | 2026-01-05 17:23 | 2027-01-05 23:10 | hiver | tsubaki |
| 大寒 だいかん | 2026-01-20 10:45 | 2027-01-20 16:30 | hiver | ume |

## 8. Textes à relire

Les textes des fiches (fr et en) et les saluts de Kon sont dans `backend/content/calendrier.json` ; la PR les liste
pour la relecture de Brian. Seuls des faits récurrents et bien établis, chacun présent dans une des sources de sa fiche.
