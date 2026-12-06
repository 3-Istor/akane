# Fluidité : accueil en un appel et instantané, polices locales, Mon bilan rapide, séance plafonnée (2026-12-05)

Point de départ : l'audit du 5 décembre (performance) et la note R4 partie B. Brian voit l'Accueil se construire par
vagues, avec des sauts ; Mon bilan reste vide 1,5 s ; une séance après une pause affiche « 1 / 71 » ; « mots
retenus » vaut 171 sur l'Accueil et 249 dans Mon bilan.

## Mesure

- Build de production servi comme nginx (gzip_static, en-têtes de cache, `/api` en proxy), backend
  `scripts/dev_server.py` sur PostgreSQL avec la base lourde de l'audit (3 mois : 659 cartes, 15 529 révisions,
  4 000 réponses tapées, 2 500 recherches).
- Chrome piloté par Playwright, 390×844, mobile, CPU ×4, « Fast 4G » (40 ms, 9 Mb/s). Froid : contexte neuf.
  Chaud : seconde visite du même contexte (le cas quotidien). Médiane de 3. « Accueil prêt » : bouton de séance et
  carte de progression dans le DOM.

## Accueil

Avant : 4 vagues en série (`/me` + `/stats` + `/profile`, puis `POST /session/start` + `/scenes`, puis `/vigil` +
`dojo/index.json`, puis `/suggestions`), lancées après le premier rendu de React ; les blocs s'inséraient au-dessus
de la progression déjà affichée.

Après :

- `GET /api/home` (`app/services/home.py`) rend en une réponse ce que l'Accueil montre : moi, avatar, mots
  retenus, semaine, séance (comptes et histoire, mêmes cartes que l'écran Séance), plan de nuit, scène, veillée,
  « Et maintenant ? ». `placement_later` et `dojo_audio` viennent de l'appareil (le second est mémorisé par l'Accueil
  après avoir demandé `dojo/index.json`, en dehors du chemin critique).
- `index.html` lance la requête dans un petit script en ligne, avant le code de l'appli ; `lib/home.js` la reprend.
- La dernière réponse est gardée en `localStorage` (`akane.home.<id>`, avec le jour de Paris et une version) et
  dessine l'Accueil tout de suite, puis la réponse fraîche le met à jour sur place. Une réponse d'un autre jour
  n'est jamais montrée comme celle d'aujourd'hui : seuls le sanctuaire (nom, avatar) et le bouton de séance
  (« Session du jour », « On regarde… ») sont dessinés, et tous les blocs arrivent ensemble sous le bouton.
- Téléphone partagé : la page ne sait pas qui est connecté avant la réponse. Dès qu'un second joueur ouvre
  l'Accueil sur l'appareil (`akane.home.shared`), l'Accueil gardé est effacé et plus aucun n'est gardé ni dessiné
  d'avance sur cet appareil : l'Accueil d'un joueur n'est montré à un autre qu'une fois au plus, au premier
  changement de compte, le temps de la réponse.
- SSO expiré (redirection, 401, page HTML servie en 200) : la page est rechargée une fois (garde de 30 s en
  `sessionStorage`), sinon le bandeau propose de recharger.

| Accueil (médianes) | CLS froid | CLS chaud | prêt, froid | prêt, chaud | requêtes `/api` |
|---|---|---|---|---|---|
| séance faite, avant | 0,345 | 0,142 | 949 ms | 489 ms | 7 |
| séance faite, après | **0,000** | **0,000** | 547 ms | **186 ms** | 1 |
| séance à faire, avant | 0,131 | 0,000 | 587 ms | 434 ms | 5 |
| séance à faire, après | **0,000** | **0,000** | 496 ms | **181 ms** | 1 |
| cache d'hier, après | | 0,000 | | 292 ms | 1 |

Serveur : `GET /api/home` répond en 70 à 80 ms sur la base lourde (la somme des anciens appels, sans leurs
allers-retours).

## Polices

Avant : feuille Google Fonts de 202 Ko (850 règles) puis des tranches woff2 d'un autre domaine (≈180 Ko pour
l'Accueil, 179 fichiers sur tout le parcours).

Après : `tools/fonts/subset_fonts.py` prend Shippori Mincho (500, 700, 800) et Zen Kaku Gothic New (400, 500, 700,
900) à un commit fixé de `google/fonts` (sha256 vérifiés, SIL OFL 1.1, sans nom réservé), les réduit aux caractères
du contenu, de l'interface et des libellés du serveur (1 367 kanji, kana, latin), et écrit 7 tranches par graisse
(`latin`, `kana`, `kanji1` à `kanji5`, les kanji de l'interface et les plus fréquents d'abord) avec leur
`unicode-range` et `font-display: swap`. Le latin du Mincho gras est préchargé. Les fichiers passent par Vite
(`/assets/`, cache immuable d'un an). Pas de Python dans l'image du frontend : la sortie est commitée et
`tools/fonts/test_fonts.py` (dans `make check`) échoue quand un caractère du contenu manque.

- Accueil, première visite : 0 Ko de CSS de polices, 10 fichiers woff2, 284 Ko ; ensuite plus rien (cache).
- Tout le jeu : 49 fichiers, 2,1 Mo dans le dépôt ; un écran ne charge que les tranches qu'il dessine.
- Un caractère qu'Akane ne livre pas (un kanji rare dans un message du village) s'affiche avec la police de
  l'appareil.

## Mon bilan

- Index `review_logs(user_id, reviewed_at)` et `review_logs(card_id)` (migration `0026`, CONCURRENTLY sur
  PostgreSQL comme `0006` et `0025`).
- L'historique est lu en lignes simples (plus d'objets ORM : 827 000 lectures d'attributs dans le profil de
  l'audit), le jour de Paris calculé une fois par heure UTC, la vue d'ensemble en une passe.
- L'analyse (mots, vue d'ensemble, familles, calibration) est gardée en mémoire par joueur, langue et heure, tant
  que rien de ce qu'elle lit ne change (empreinte : agrégats des cartes, révisions, réponses tapées, recherches,
  caractères écrits, tours de jumeaux, mots à l'oreille, en une requête). Un cache seulement : un pod neuf recalcule.
- `GET /api/bilan/wordlist?filter=&offset=&limit=` sert les mots par pages de 30 avec le compte de chaque filtre ;
  `GET /api/bilan/words` reste (liste entière) pour une appli plus ancienne pendant un déploiement.

| | avant | après, après une révision (froid) | après, cache |
|---|---|---|---|
| `GET /api/bilan` | 653 ms | 140 ms | 15 ms |
| `GET /api/bilan/words` (345 Ko) | 405 ms | 154 ms | 19 ms |
| `GET /api/bilan/wordlist` (27 Ko) | | 148 ms | 9 ms |
| page Mots (390 px de large) | 46 200 px | 3 626 px | |
| page Pièges (10 puis 20 de plus) | 37 956 px | 3 018 px | |

## Séance plafonnée

`users.session_due_cap` (migration `0027`, 60 par défaut ; 30, 60, 100 ou 0 pour sans limite ; profil « Ma
séance », `GET/PATCH /api/me`). `POST /api/session/start` trie les cartes dues par rétention estimée la plus basse
puis le plus en retard, met devant le plan de nuit, la veillée et les mots cherchés comme avant, et ne sert que ce
qui reste du plafond du jour : les cartes déjà revues aujourd'hui (hors nouvelles du jour) comptent, une carte
commencée aujourd'hui (une étape de réapprentissage) revient toujours. Les nouvelles cartes du jour, créées par
l'Accueil puis rendues parmi les dues, ne comptent pas dans le plafond (le quota de mots nouveaux est leur limite) ;
l'Accueil les compte comme mots nouveaux (`is_new`), au premier appel comme aux suivants. Les autres restent dues : FSRS n'est pas
touché, elles ne sont simplement pas servies aujourd'hui.

## Un seul chiffre de mots retenus

`app/services/retained.py` : un MOT est retenu quand sa carte de sens est solide (vérifiée, stabilité ≥ 21 jours) ;
les lectures sont un compte à part (« lectures retenues ») ; « en route » : cartes de sens revues au moins une fois,
pas encore solides. Accueil, Progrès, Mon bilan (chiffres et courbe par semaine), le village et le tableau du Labo
s'en servent ; Mon bilan et le Labo affichent aussi les lectures retenues, nommées comme telles. Progrès renomme
« En cours » en « Cartes en cours (sens et lectures) ».

## Deuxième passe (2026-12-06)

Fait, mesures et décisions dans `docs/qualite-de-service.md` (« Fluidité, deuxième passe ») :

- Service worker écrit à la main (`frontend/src/sw/`, `vite.sw.js`) : précache de la coquille et des fichiers
  versionnés, cache d'abord pour `/assets/`, index audio rafraîchis en arrière-plan, `/api` et navigations jamais
  gardées (le SSO voit chaque ouverture), coquille gardée seulement pour l'hors ligne, mise à jour à un moment calme.
- Données des onglets Lire, Pratiquer et Moi gardées un court moment, demandées par l'Accueil au repos et attendues
  avec le chunk au passage à l'onglet : rien n'arrive au milieu du glissé.
- Sanctuaire de l'Accueil pré-rendu (`tools/art/flatten.py`, atlas WebP) : plus de découpe ni de SVG dans la page.
- Dernières boucles CSS sans fin en animations Web, pausées hors de l'écran.

## Troisième passe (2026-12-06)

Mesures et décisions dans `docs/qualite-de-service.md` (« Fluidité, troisième passe ») :

- La place du village et le fond de la carte des quartiers sont pré-rendus (`tools/art/flatten.py`, `FlatScene`,
  `FlatImage`) : plus de découpe du village sur le fil principal (67 à 75 ms) ; vivants, les avatars, les lanternes de
  chaque mot, Kon et les secrets.
- Changement d'onglet, rendu avant le glissé (CPU ×4, médianes) : Lire 222 → 33 ms, Pratiquer 77 → 13 ms, Moi
  231 → 34 ms, Accueil 165 → 97 ms ; de l'appui au début du glissé : 330 → 177, 205 → 146, 310 → 124, 357 → 244 ms.
  Dessins immobiles en images, bas des écrans après le glissé (`AfterMove`), focus au début du glissé, aucune lecture
  de boîte ni d'`innerWidth` dans un rendu, rafraîchissements après le glissé, contexte audio plus tard.
- Carte des quartiers : unités de conteneur au lieu de `--qs`, quartiers mémoïsés et dessinés un par tâche ; défaut de
  `liftLoops` corrigé (les éléments ajoutés après son départ n'étaient jamais repris).
- Budget `tabs` (100 ms) et `flatAtlases` ; test de Moi et du village au repos.

## Pas fait

- Le préchargement de 55 chunks reste tel quel (le service worker en garde la plupart).
- Mes erreurs n'est pas préchargé (cinq requêtes dont l'analyse de Mon bilan).
- Kon vivant d'un écran est encore découpé dans la page (150 à 300 ms à CPU ×4, une fois par visite).
