# Bible de lore : « Le deuxième fil de Kon » (コンの二本目のしっぽ)

Version 1, 5 décembre 2026. Base : R3 (section 4.1), améliorée et reliée à ce qui existe déjà dans l'appli (sanctuaire selon l'heure et la saison, lanternes de la semaine, voix VOICEVOX, 12 avatars, 24 histoires, stickers, sceaux). Ce document fait foi pour tout texte écrit dans le monde, les quêtes, les épisodes et la carte des quartiers. Documents liés : `monde.md` (le jeu), `quartiers.md` (la carte de progression), `mouvement.md` (la vie de l'appli).

## 1. Intention et ton

- **Promesse** : un village japonais calme où l'on revient chaque jour parce qu'il s'est passé quelque chose de petit, et où chaque chose a un nom japonais qu'on finit par connaître.
- **Ton** : tendre, drôle par petites touches, jamais d'enjeu de défaite. Pas de méchant. Les conflits sont minuscules : une commande ratée, un parapluie oublié, une lettre jamais envoyée.
- **La langue est la mécanique** : on n'avance qu'en comprenant une phrase. Les personnages parlent un japonais juste, au niveau N5 (N4 pour quelques tournures figées), avec furigana et glose au toucher, sans traduction affichée d'office.
- **Pas de points, pas de série, pas de monnaie.** Ce qu'on gagne : des objets qui sont des mots, des souvenirs (histoires), des lumières (lanternes), des queues pour Kon.

## 2. Le monde

### 2.1 Akane, le village (茜村)

Un village de colline au pied d'un sanctuaire d'Inari, au bord d'une rivière, à une heure de train de la ville. Son nom vient de la **garance** (茜, akane) : autrefois, le village teignait la soie avec la racine de cette plante, et c'est de cette teinte que sont peints les torii. Le soir, quand le ciel prend la même couleur, on dit 「あかねいろの そら」 : c'est déjà une des fortunes de l'omikuji (`universe.js`, fortune 2).

### 2.2 Le sanctuaire et sa clochette

- Le **sanctuaire d'Inari** domine le village : torii vermillon, escalier de pierre, renards de pierre, offrandes d'aburaage. C'est la maison de Kon (le décor de l'Accueil, déjà dessiné pour 4 saisons et 4 heures).
- Au sanctuaire pend **Suzu** (鈴), la grosse clochette qu'on agite en priant. Suzu a une âme. Elle ne parle pas par phrases : **elle prononce les mots**, un à un, d'une voix claire. C'est la voix qu'on entend sur chaque mot d'Akane (VOICEVOX 四国めたん) : dans la lore, **la voix des mots est celle de Suzu**.
- À l'automne dernier, Suzu s'est **fendue**. Depuis, les lanternes du village ne s'allument plus d'elles-mêmes à la tombée de la nuit. Elles se rallument une à une, chaque fois que quelqu'un **retient** un mot : un mot retenu est un mot que Suzu peut de nouveau dire juste. C'est exactement ce que montre la carte des quartiers (`quartiers.md`) : une lanterne par mot.

### 2.3 Kon et l'épreuve

- **Kon** (コン) est un jeune renard messager d'Inari. Il n'a qu'**une queue**. Dans le folklore, un kitsune gagne des queues avec l'âge et la sagesse, jusqu'à neuf.
- Le kami lui a confié une épreuve : **guider un voyageur venu de loin, qui ne parle pas un mot de japonais**, jusqu'à ce qu'il puisse vivre au village. Ce voyageur, c'est le joueur (identification à la première personne).
- Les autres apprenants sont **d'autres voyageurs** arrivés par le même train. Kon les guide tous : un renard messager peut être à plusieurs endroits à la fois (« les renards ont plus d'un chemin »). Les voyageurs se croisent au village, se saluent, ne se jugent jamais.

## 3. Les lieux

Chaque lieu correspond à un **quartier de la carte de progression** (un thème du contenu, `backend/content/words/NN-*.json`). Le monde de jeu et la carte sont la même géographie : en marchant au village, on voit les guirlandes d'un quartier briller selon les mots retenus de son thème.

| Lieu | Japonais | Thème (quartier) | Qui y vit | Ambiance et heures |
|---|---|---|---|---|
| Le sanctuaire d'Inari | 稲荷神社 | 12 culture et histoire (avec l'atelier) | Kon, Suzu | Brume le matin, lanternes de pierre le soir, renards de pierre qui « suivent du regard » |
| Le clocher de Suzu | 鈴の やぐら | 03 temps | Suzu | La clochette fendue ; le cadran solaire de pierre ; l'horloge du village s'y trouve |
| La place du village | 村の 広場 | 01 personnes | Les voyageurs, Tsuru (le panneau) | Le panneau d'affichage (mot du jour), le banc, le grand camphrier |
| Le marché | 市場 | 02 cuisine et boissons | Obaachan (étal), Rai (bentō) | Étals de fruits et légumes, matin animé, rideau baissé la nuit |
| La cuisine d'Obaachan | おばあちゃんの 台所 | 02 cuisine (intérieur) | Obaachan | Vapeur de la soupe miso, une théière tanuki qui cligne |
| Le boulier du marchand | そろばん屋 | 04 nombres et compteurs | Saru (la caisse) | Comptoir, balance, prix écrits à la main |
| La gare | 駅 | 05 lieux et voyage | Ken (à ses retours), le chef de gare | Horloge, annonces, un train par heure, cartes postales |
| Le terrain près de la rivière | 河原 | 06 actions | Ken, Kuma | On y court, on y pêche, on y joue au ballon |
| Le quartier des maisons, ta maison | 家 | 07 maison et objets | Toi | Ta petite maison au toit de cuivre, ancienne remise rénovée par Gen-san |
| La petite école | 寺子屋 | 08 études et travail | Mike (la bibliothèque) | Pupitres bas, pinceaux, la cloche de midi |
| La teinturerie | 染め物屋 | 09 adjectifs (couleurs et qualités) | Shika | Tissus qui sèchent au vent, cuves de garance et d'indigo |
| La rivière et la colline | 川と 丘 | 10 nature et météo | Kero (le passeur), les lucioles | Pont de bois, roseaux, bambous ; la météo du village s'y voit d'abord |
| Le kissaten de Yuki | 喫茶店 | 11 expressions | Yuki | Près de la gare ; politesse, « いらっしゃいませ », bruit de tasses |
| L'atelier de Gen-san | 源さんの 工房 | 12 culture et histoire | Gen-san | Lanternes de papier en cours, copeaux, odeur de laque |

Lieux qui s'ouvrent plus tard (voir section 7) : la source chaude de la colline (温泉, Saru), le chemin des mille torii jusqu'au sommet (千本鳥居), le petit port au bord de la mer (港).

## 4. Les personnages

Règles communes : chaque personnage a un **registre** fixe, des **tics** (expressions figées qui reviennent et deviennent des mots acquis), une **couleur** et une **voix VOICEVOX**. Les voix sont choisies parmi les six déjà utilisées (`tools/voice/dojo_voices.py`) ; les réglages de hauteur et de vitesse (paramètres `pitchScale`, `speedScale` du moteur) servent à distinguer deux personnages sur la même voix. Crédit affiché à chaque fois, comme aujourd'hui.

Les PNJ portent leur tenue canonique (sans foulard de couleur). Un **joueur** qui a choisi le même animal comme avatar porte son foulard de couleur, un petit sac de voyageur et son nom au-dessus de la tête : on ne confond jamais Yuki la PNJ et un voyageur qui a pris l'avatar Yuki.

### 4.1 Les cinq compagnons

**Kon (コン), renard, messager d'Inari, le guide**
- Personnalité : enthousiaste, un peu maladroit, très fier de son unique queue, inquiet pour Suzu. Il apprend en même temps que toi à être un bon guide.
- Registre : familier, phrases très courtes, il parle **au** voyageur (「〜よ」, 「〜ね」, 「〜しよう」). Il ne dit jamais de forme compliquée.
- Tics : 「コン！」 (son cri, déjà dans l'appli), 「だいじょうぶ！」, 「いっしょに いこう」, 「もう いっかい！」, 「すごい すごい！」, 「あれ？」.
- Visuel : `kon-a.svg` ; foulard vermillon, clochette miniature au cou (cadeau de Suzu). Les queues supplémentaires apparaissent avec la progression (section 7).
- Voix : **ずんだもん** (ノーマル), hauteur +0,03. Le texte ne contient jamais le tic 「のだ」 du personnage d'origine : seule la voix est empruntée.

**Yuki (ユキ), lapine blanche, tient le kissaten près de la gare**
- Personnalité : douce, attentive, un brin rêveuse ; elle rêve d'aller voir les champs de thé de Shizuoka et les mille torii de Kyoto. Elle connaît le nom de chaque client.
- Registre : **poli** (です・ます), formules de service. C'est elle qui enseigne la politesse.
- Tics : 「いらっしゃいませ」, 「どうぞ」, 「ごゆっくり どうぞ」, 「ふふ」, 「おいしいですよ」, 「また きて くださいね」.
- Visuel : `yuki.svg`, bol de matcha fumant ; tablier indigo.
- Voix : **春日部つむぎ** (ノーマル), vitesse 0,95.

**Obaachan (おばあちゃん), grand-mère tanuki, la cuisine et les vieilles histoires**
- Personnalité : généreuse, bavarde, nourrit tout le monde ; connaît toutes les légendes ; cache une lettre (section 6.3).
- Registre : familier chaleureux, quelques tournures de vieille dame douces, jamais de dialecte appuyé (pour ne pas enseigner des formes rares).
- Tics : 「あらあら」, 「よいしょ」, 「たくさん たべてね」, 「むかしは ね」, 「いい こ いい こ」, 「おいしい？」.
- Visuel : `obaachan.svg` ; tablier, louche (sticker `obaachan-ladle`).
- Voix : aucune des six voix n'est âgée. Proposition : **四国めたん** style ささやき, ou ノーマル ralentie (vitesse 0,85, hauteur -0,06, intonation 0,9), à valider à l'oreille ; si le rendu ne convient pas, ajouter une voix VOICEVOX plus mûre dans une décision séparée (crédit en plus).

**Gen-san (源さん), hibou, artisan lanternier**
- Personnalité : bourru, peu de mots, cœur tendre ; il refondra Suzu. Il fabrique les meubles de ta maison.
- Registre : **bref et direct**, demandes en 「〜て」 (jamais l'impératif sec en 「〜ろ」), phrases nominales.
- Tics : 「うむ」, 「よし」, 「ちょっと まって」, 「てつだって」, 「いい しごとだ」, 「ふむ」.
- Visuel : `gensan.svg`, lanterne qui luit ; lunettes sur le front.
- Voix : **玄野武宏** (ノーマル), vitesse 0,92, hauteur -0,04.

**Ken (ケン), shiba, étudiant voyageur**
- Personnalité : énergique, curieux, toujours entre deux trains ; envoie des cartes postales ; anniversaire en été (histoire 24).
- Registre : **familier jeune**, phrases exclamatives. Pas d'argot rare ; 「マジで？」 seulement comme expression figée, glosée « familier ».
- Tics : 「すごい！」, 「いいね！」, 「いってきます！」, 「ただいま！」, 「マジで？」, 「いこう いこう！」.
- Visuel : `ken.svg` ; sac à dos, ticket de train dans la poche.
- Voix : **白上虎太郎** (ふつう).

### 4.2 Les habitants (les autres animaux des avatars)

Ils sont déjà dessinés (`cast2.py`) et déjà dans les stickers ; leur rôle reprend le geste de leur sticker.

| Habitant | Animal | Rôle et lieu | Registre et tics | Voix |
|---|---|---|---|---|
| **Mike (ミケ)** | chatte tricolore | Bibliothécaire de la petite école, pile de livres (sticker `mike-book`) | Poli, calme ; 「しずかに ね」, 「この ほん、どう？」 | 春日部つむぎ, hauteur +0,05, vitesse 0,9 |
| **Shika (シカ)** | cerf | Teinturier ; salue en s'inclinant (sticker `shika-bow`, clin d'œil aux cerfs de Nara) | Très poli ; 「おじぎ」 en geste, 「きれいな いろですね」 | 雀松朱司, vitesse 0,9 |
| **Kero (ケロ)** | grenouille | Passeur de la rivière, joue du shamisen (sticker `kero-shamisen`) | Familier joyeux ; 「ケロケロ」, 「のって のって！」 | 白上虎太郎, hauteur +0,08 |
| **Tsuru (ツル)** | grue | Postière et calligraphe, tient le panneau de la place (sticker `tsuru-brush`) | Poli, soigné ; 「おてがみ です」, 「ていねいに かきましょう」 | 四国めたん, vitesse 0,9, hauteur -0,02 |
| **Saru (サル)** | singe | Tient la caisse du boulier, puis la source chaude (sticker `saru-onsen`) | Familier, compte tout ; 「いくら？」, 「ひとつ、ふたつ…」 | ずんだもん, hauteur -0,05 |
| **Rai (ライ)** | panda roux | Livre les bentō à midi pile (sticker `rai-bento`) | Familier pressé ; 「おまたせ！」, 「いただきます！」 | 白上虎太郎, vitesse 1,1 |
| **Kuma (クマ)** | ours | Pêcheur de l'aube (sticker `kuma-fish`), parle peu | Bref ; 「さかな」, 「さむい なあ」 | 玄野武宏, hauteur -0,08, vitesse 0,85 |

Le **chef de gare** et les annonces : 雀松朱司 (ノーマル), phrases d'annonce figées (「まもなく でんしゃが きます」).

## 5. Le fil principal et les arcs de saison

Les saisons suivent le calendrier réel (`universe.js`, `season()`). Un arc compte 4 à 6 épisodes ou quêtes de fil principal, au rythme d'**un par semaine au plus** (rythme de série). Le premier arc commence maintenant, en hiver.

### Arc d'hiver (décembre à février) : « La voix fendue »
- Arrivée du voyageur à la gare, au crépuscule, sous une neige fine. Kon l'attend, maladroit.
- Le soir, les lanternes restent éteintes : Kon explique Suzu. Gen-san dit qu'il faut la refondre, mais qu'il lui manque **quatre choses** que seuls les habitants peuvent donner, une par saison.
- Nouvel An : 初詣 au sanctuaire (souvenir : histoire 19), mochi chez Obaachan (histoire 11), joya no kane : la nuit du 31, on peut taper la cloche du temple voisin 108 fois (secret).
- Premier ingrédient : **le cuivre d'une vieille bouilloire** d'Obaachan. Elle hésite, la bouilloire « a une histoire » (fil secondaire de la lettre).

### Arc de printemps (mars à mai) : « Les fleurs de Yuki »
- Hanami sous le camphrier et les cerisiers, thé chez Yuki (histoires 2, 13, 14), le rêve de Yuki de voyager.
- Deuxième ingrédient : **un pétale gardé dans un livre** (Mike, la bibliothèque) pour donner sa douceur au son.

### Arc d'été (juin à août) : « Les vœux de Ken »
- Saison des pluies (le parapluie oublié, histoire 21), Tanabata (histoire 20), feux d'artifice à la rivière (histoire 8), anniversaire de Ken (histoire 24), lucioles.
- Troisième ingrédient : **le fil d'un vœu de Tanabata** (Ken), pour que la clochette « porte loin ».

### Arc d'automne (septembre à novembre) : « La refonte »
- Tsukimi (la lapine de la lune fait des mochi : Yuki en rit), momiji, la teinturerie en pleine saison.
- Quatrième ingrédient : **un fil teint à la garance** (Shika), la couleur du village.
- Gen-san refond Suzu dans l'atelier. Pour la première fois, Suzu prononce **une phrase entière** : 「おかえりなさい」. C'est l'anniversaire de l'arrivée du voyageur ; Kon reçoit sa robe d'automne.
- L'année suivante reprend avec de nouveaux fils (la mer, le port, d'autres voyageurs).

### Règle d'écriture des arcs
- Chaque arc réutilise les thèmes des histoires de sa saison et n'introduit pas plus de **2 mots nouveaux par quête**, toujours glosés et proposés au pack `monde`.
- Un épisode ne dépend jamais d'un épisode non joué d'un autre voyageur.

## 6. Fils secondaires et mystères

### 6.1 Le mot du jour du panneau
Tsuru écrit chaque matin un mot au panneau de la place (tiré des mots **dus ou fragiles** du voyageur, jamais d'un mot inconnu). Le toucher fait parler Suzu.

### 6.2 Les cartes postales de Ken
Ken envoie une carte de chaque voyage. Chaque carte est le cadre d'une histoire de voyage (7, 23) ; on les épingle chez soi.

### 6.3 La lettre jamais envoyée
Dans l'atelier de Gen-san dort une lettre adressée à Obaachan, jamais envoyée, il y a quarante ans. On la découvre par morceaux (un mot lisible de plus à chaque arc, au fil des mots retenus). Elle ne contient que des mots N5. À la fin de l'année, Tsuru la remet enfin. Obaachan répond par une soupe.

### 6.4 Le renard de pierre
Un des deux renards de pierre du sanctuaire a la queue cassée. Le jour où Kon gagne sa deuxième queue, la pierre est réparée sans que personne ne l'ait touchée.

## 7. La progression devient la lore

Mesure unique : les **mots retenus** au sens (stabilité de la carte de sens d'au moins 21 jours, le chiffre de l'Accueil ; l'audit signale que Mon bilan en affiche un autre : à unifier avant de s'en servir ici). Les seuils reprennent ceux des sceaux existants (`SOLID_STEPS` : 10, 50, 100, 250, 500, 1000) et en ajoutent quelques-uns pour le monde.

| Mots retenus | Ce qui arrive au village | Kon |
|---|---|---|
| 0 | Gare, chemin, sanctuaire, place, marché, ta maison (le pilote) | 1 queue |
| 10 (芽) | La première lanterne de ta maison s'allume seule | Une clochette brille à son cou |
| 50 (葉) | Le kissaten de Yuki ouvre pour toi (elle t'attendait) | |
| 100 (木) | L'atelier de Gen-san et le clocher ; la lettre devient visible | Ses oreilles ont un liseré doré |
| 150 | La rivière, le pont, Kero et son bateau | |
| 200 | La petite école et la teinturerie | Son ombre a deux queues (présage) |
| 250 (林) | Le chemin de bambous de la colline | **Deuxième queue**, petite cérémonie au sanctuaire, le renard de pierre réparé |
| 350 | La source chaude de Saru | |
| 500 (森) | Le chemin des mille torii jusqu'au sommet | **Troisième queue** |
| 700 | Le port au bord de la mer (quand le contenu le permet) | |
| 1000 (山) | Le kami apparaît au sommet (fin de la première « saison » du jeu) | **Quatrième queue** |

Règles :
- **Une queue ne se perd jamais** : c'est un événement de l'histoire, comme un sceau. L'honnêteté est portée par les lanternes, qui, elles, pâlissent quand un mot s'estompe (`quartiers.md`).
- Un lieu non encore ouvert est **dans la brume** (霧), avec un panneau : 「もう すこし」 et, au toucher, « Encore 29 mots retenus et la brume se lève ». Jamais de cadenas.
- Brian a 171 mots retenus aujourd'hui : à l'ouverture, tout jusqu'à la rivière est ouvert, l'ombre de Kon annonce bientôt la deuxième queue (objectif proche et visible : 250).

## 8. Les 24 histoires comme souvenirs

Chaque histoire devient un **souvenir** raconté par un habitant. Aucune réécriture : une ligne de cadre (`frame_fr`, `frame_en`, `teller`) s'ajoute au JSON de l'histoire, affichée avant le titre (« Obaachan s'essuie les mains : "Ça me rappelle un jour de pluie..." »). Dans le monde, toucher l'objet-souvenir chez l'habitant ouvre l'histoire.

| # | Histoire | Conteur | Objet-souvenir au village |
|---|---|---|---|
| 1 | 雨の日のラーメン | Ken | Le bol fêlé du yatai, à la gare |
| 2 | 京都のお茶の店 | Yuki | La boîte à thé de Kyoto, au kissaten |
| 3 | 東京の朝 | Ken | Un ticket de métro, chez Ken |
| 4 | 江戸の提灯職人 | Gen-san | La plus vieille lanterne de l'atelier |
| 5 | 市場で買い物 | Obaachan | La liste de courses épinglée à son étal |
| 6 | 試験の前の日 | Mike | Un cahier oublié à l'école |
| 7 | 新幹線で富士山へ | Ken | La carte postale du Fuji |
| 8 | 夏祭りの花火 | Kero | Un éventail de matsuri, au bateau |
| 9 | おばあさんのみそ汁 | Obaachan | La marmite de miso |
| 10 | ピクニックのおにぎり | Obaachan | Le panier de pique-nique |
| 11 | お正月のお餅 | Obaachan | Le mortier à mochi (usu) |
| 12 | カレーの夜 | Rai | La boîte à bentō de Rai |
| 13 | はじめての抹茶 | Yuki | Le fouet à matcha (chasen) |
| 14 | 静岡の茶畑 | Yuki | Une photo des champs de thé |
| 15 | こたつで熱いお茶 | Yuki | Le kotatsu de l'arrière-salle |
| 16 | 喫茶店のユキ | Yuki | Le vieux plan sans la gare (le client de l'histoire) |
| 17 | 源さんの工房 | Gen-san | Son premier rabot |
| 18 | 江戸の屋台 | Gen-san | Une enseigne de yatai |
| 19 | 初詣 | Kon | La corde de Suzu |
| 20 | 七夕の願い | Ken | Un tanzaku (bande de vœu) |
| 21 | 忘れ物の傘 | Tsuru | Le parapluie aux objets trouvés de la poste |
| 22 | 東京の雪 | Ken | Une boule à neige |
| 23 | 京都の千本鳥居 | Kon | Une petite plaque de torii |
| 24 | ケンの誕生日 | Ken | Une bougie d'anniversaire |

Les conteurs reprennent le rattachement actuel (`companionForTheme` : cuisine pour Obaachan, thé pour Yuki, histoire et culture pour Gen-san, quotidien et voyage pour Ken) et l'élargissent à quelques habitants (Mike, Kero, Rai, Tsuru, Kon) pour que tous aient une voix.

## 9. Petits secrets et curiosités

Chaque secret apprend **un mot ou un fait culturel**, jamais une récompense comptable. Ils sont listés dans `backend/content/monde/secrets.json` (condition, lieu, réplique, mot) et l'appli garde ceux qu'on a trouvés dans un carnet « Mes découvertes » (fun, sans total affiché en pourcentage).

1. **Le tanuki-théière** (ぶんぶく茶釜) dans la cuisine d'Obaachan cligne de l'œil si on le touche trois fois.
2. **Le chat de pluie** : les jours de pluie du village, un chat s'abrite sous l'auvent du kissaten : 「ねこ」.
3. **Joya no kane** : la nuit du 31 décembre, la cloche du temple voisin peut être frappée ; Kon compte avec toi jusqu'à 108 (nombres).
4. **Rai à midi pile** : il traverse la place avec ses bentō à 12:00 (heure de Paris) ; à toute autre heure, on ne le voit qu'au marché.
5. **Kuma à l'aube** : on ne le trouve à la rivière qu'entre 5:00 et 8:00. Il dit 「おはよう」 à mi-voix.
6. **Shika s'incline** si tu t'inclines (émote おじぎ) devant lui.
7. **La grenouille de pierre** près du pont : 「かえる」 veut dire grenouille et rentrer ; Kon explique le jeu de mots des porte-bonheur de voyage.
8. **Les lucioles** (ほたる) à la rivière, en juin, après 20:00.
9. **La lune de Yuki** : à la pleine lune d'automne, une silhouette de lapin pile des mochi dans la lune.
10. **L'horloge de la gare** est en avance de cinq minutes ; le chef de gare dit 「ごふん はやい」.
11. **Les ema du sanctuaire** : on lit les vœux de voyageurs imaginaires (jamais ceux des vrais apprenants).
12. **Le bonhomme de neige de Ken** fond jour après jour selon la vraie date.
13. **La pierre gravée 茜** au bord du chemin, à moitié cachée par les herbes au printemps.
14. **Les renards de pierre** tournent la tête vers toi quand tu passes devant eux la nuit.
15. **Le fūrin** (風鈴) de la maison de Yuki tinte quand il y a du vent l'été.
16. **Le message de Suzu** : à 0:00, en touchant Suzu, on entend le dernier mot retenu du jour.
17. **Le chemin d'ombre** : à partir de 200 mots retenus, l'ombre de Kon a deux queues.
18. **La boîte aux lettres de Tsuru** contient parfois une carte de Ken (le lundi).
19. **Le tablier d'Obaachan** change de motif à chaque saison.
20. **Le camphrier de la place** a un creux où un écureuil cache des glands en automne : 「どんぐり」.

## 10. Règles d'écriture (vérifiées par les outils)

- Japonais au niveau des mots d'Akane ; tout mot hors liste est déclaré `new` et glosé ; au plus 2 nouveaux par quête.
- Chaque réplique respecte le registre de son personnage (vérification par fin de phrase : poli pour Yuki, Mike, Tsuru, Shika ; jamais です・ます pour Kon, Ken, Kero, Rai sauf citation).
- Les tics sont des chaînes exactes, réutilisées telles quelles (ce sont des mots acquis par répétition).
- Relecture humaine du japonais avant publication (le risque Lingotopia de R3).
- Pas de tiret long dans les textes.
- Jamais le nom, l'erreur ou le texte libre d'un vrai apprenant dans une réplique.
