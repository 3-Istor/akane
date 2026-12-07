# Qualité de service : budgets mesurés et tests de régression (2026-12-05)

Brian veut que l'appli reste aussi rapide qu'aujourd'hui : chaque fonctionnalité a un niveau de service chiffré
(« se charge en moins de X ms »), vérifié à chaque pull request par le job `qos` de la CI. Un budget dépassé fait
échouer la CI ; il ne se relève pas en silence.

Point de départ : l'audit du 5 décembre et le travail « Fluidité »
(`docs/superpowers/specs/2026-12-05-fluidite-design.md`). Les budgets ci-dessous gardent une marge sur les mesures
de ce jour : assez large pour le bruit d'une machine de CI partagée, assez serrée pour attraper un retour en
arrière (l'ancien Mon bilan, l'ancienne cascade de l'Accueil, un écran qui embarque une grosse dépendance).

## Où sont les budgets

| Quoi | Fichier des budgets | Vérifié par | Lancé par |
|---|---|---|---|
| Poids du build (premier chargement, écrans, chunks, polices, monde) | `frontend/budget.json` | `frontend/vite.budget.js` (greffon Vite) | chaque `vite build` : `make check`, l'image Docker, la CI |
| Latence p95 et requêtes SQL par endpoint | `tools/qos/backend-budget.json` | `tools/qos/test_backend_latency.py` | `make qos-backend`, job `qos` |
| Accueil dans Chrome (rendu, CLS, octets, images) | `tools/qos/browser-budget.json` | `tools/qos/test_browser_home.py` | `make qos-browser`, job `qos` |
| Changement d'onglet, Moi et village au repos (rendu avant le glissé, pire image, fil principal) | `tools/qos/browser-budget.json` (`tabs`) | `tools/qos/test_browser_home.py` | `make qos-browser`, job `qos` |
| Atlas des dessins aplatis | `frontend/budget.json` (`flatAtlases`) | `frontend/vite.budget.js` | chaque `vite build` |
| Précache du service worker | `frontend/budget.json` (`serviceWorker`) | `frontend/vite.sw.js` | chaque `vite build` |

Les autres pièces : `tools/qos/seed.py` (les données lourdes), `tools/qos/serve.py` (le build servi comme nginx),
`tools/qos/conftest.py` (client, compteur SQL, tableau en fin de test).

## Conditions de mesure

- **Données lourdes** (`tools/qos/seed.py`, graine fixe, dates relatives à maintenant) : l'utilisateur de
  `scripts/dev_server.py --seed` avec environ 3 mois d'usage, comme l'audit : 646 cartes, 15 529 révisions,
  4 000 réponses tapées, 2 500 recherches, 25 000 événements, 69 jours de séance. Sur **PostgreSQL 16**. Le seed
  finit par `ANALYZE`, comme l'autovacuum le fait pour les tables de production : sans statistiques, le planificateur
  d'une base fraîche (celle du CI) devine une ligne par table. Une requête doit pourtant rester rapide sans elles :
  `GET /api/map` prenait 300 ms sur la base fraîche du CI (62 ms en local, base analysée) parce que l'agrégat des
  sangsues joignait `review_logs` à lui-même et le planificateur, sans statistiques, imbriquait la jointure (tout le
  journal de l'apprenant relu une fois par carte) ; réécrit en une seule passe avec une fonction de fenêtre, il ne dépend
  plus des statistiques. Pour vérifier qu'un endpoint n'en dépend pas : une base neuve, les tables migrées
  passées en `ALTER TABLE ... SET (autovacuum_enabled = false)`, puis le seed avec `QOS_ANALYZE=0`.
- **Backend** : l'appli FastAPI dans le processus du test (`TestClient`, traces OpenTelemetry créées mais pas
  envoyées), 2 appels de chauffe puis 20 appels mesurés par endpoint (15 pour les variantes à froid). On garde le
  p95 (19e valeur sur 20 ; la plus lente sur 15) et le plus grand nombre d'instructions SQL d'un appel. « À froid »
  (`#cold`) : le cache de Mon bilan est vidé avant chaque appel, comme après une révision.
- **Navigateur** : le build de production servi par `serve.py` (gzip -9 des fichiers comme le Dockerfile, en-têtes
  de cache de `nginx.conf.template`, `/api` relayé), le backend de dev sur les données lourdes, Chrome piloté par
  Playwright : 390×844, mobile, **CPU ×4, « Fast 4G »** (40 ms, 9 Mb/s descendant, 1,5 Mb/s montant). Une visite de
  chauffe non comptée, puis 5 visites froides (contexte neuf) et 5 chaudes (seconde visite du même contexte, le cas
  de tous les jours ; depuis le 6 décembre, une fois le service worker installé et en passant par une page d'un autre
  site, `http://localhost:<port>/__qos/blank`, entre les deux : un nouveau processus, cache mémoire vide, comme une
  réouverture quelques heures plus tard ; avant, `about:blank` gardait le cache mémoire du processus). Les budgets portent sur la **médiane** des 5 visites, sauf le CLS (le pire des 5).
  - premier rendu : First Contentful Paint ;
  - Accueil prêt : bouton de séance et carte de progression dans le DOM ;
  - Accueil complet : dernier changement dans `<main>` (la réponse fraîche de `/api/home` en place) ;
  - fil principal à l'arrêt : `TaskDuration` (CDP `Performance.getMetrics`) pendant 3 s, Accueil immobile, juste
    après les 3 s d'attente et avant l'échantillon des images (dont la boucle `requestAnimationFrame` ferait elle-même
    une image du fil principal à chaque vsync) ;
  - images : intervalles entre `requestAnimationFrame` pendant 2 s, Accueil immobile (animations du sanctuaire).
- Ce qui n'est pas mesuré : le SSO, Cloudflare, le réveil des pods, un vrai téléphone (voir l'audit).

## Budgets

Mesures locales du 5 décembre (machine à 2 cœurs partagée avec d'autres travaux, donc plutôt pessimistes) ;
colonne CI : le job `qos` sur la pull request (runner GitHub `ubuntu-latest`), nettement plus régulier : ses p95
restent à moins de 2 fois sa médiane, contre jusqu'à 3 fois ici.

### Premier chargement et poids du build (`frontend/budget.json`)

Tailles gzip -9 (comme servies), polices en woff2 telles quelles. Déterministe : pas de marge pour le bruit, juste
de la place pour grandir un peu.

| Mesure | Aujourd'hui | Budget |
|---|---|---|
| Chunk principal `index-*.js` (gzip) | 135,9 Ko | 150 Ko |
| JS du premier chargement | 135,9 Ko | 150 Ko |
| CSS du premier chargement (15,5 Ko avec les polices des kanji usuels, 2026-12-06) | 14,8 Ko | 18 Ko |
| `index.html` (avec le papier d'ouverture) | 1,9 Ko | 3 Ko |
| Police préchargée (Shippori Mincho 700 latin) | 33,7 Ko | 40 Ko |
| **Total du premier chargement** (HTML, JS, CSS, police préchargée) | **186,4 Ko**, 4 fichiers | **210 Ko**, 6 fichiers |
| Toutes les polices livrées (77 fichiers, les 2 136 kanji usuels compris, 2026-12-06) | 3 383 Ko | 3 900 Ko |
| Plus gros fichier de police | 70,6 Ko (67,3 Ko avec les kanji du calendrier, en 6 tranches) | 85 Ko |

Chaque écran : son chunk et ce qu'il importe que le premier chargement n'apporte pas (budget : +20 %, au moins
+3 Ko ; un écran nouveau a 40 Ko).

| Écran | Aujourd'hui | Budget | | Écran | Aujourd'hui | Budget |
|---|---|---|---|---|---|---|
| Labo | 58,3 Ko | 70 Ko | | Monde (l'écran seul) | 29,2 Ko | 31 Ko |
| Session | 43,2 Ko | 52 Ko | | Practice | 12,0 Ko | 16 Ko |
| Story | 40,9 Ko | 50 Ko | | JlptDrill | 10,2 Ko | 14 Ko |
| Writing | 40,2 Ko | 48 Ko | | Bilan | 9,1 Ko | 13 Ko |
| Mistakes | 21,8 Ko | 27 Ko | | Jlpt, JlptTest, Scenes | 8,4 à 8,5 Ko | 12 Ko |
| Settings | 20,2 Ko | 25 Ko | | Villager, Twins | 8,0 et 7,6 Ko | 11 Ko |
| Kanji | 23,3 Ko | 24 Ko | | Place, Village, Ideas | 6,7 à 6,8 Ko | 10 Ko |
| Dojo | 16,9 Ko | 21 Ko | | Me, Profile | 16,9 et 4,7 Ko | 20 et 8 Ko |
| Admin | 16,5 Ko | 20 Ko | | Survival, Vigil | 4,9 et 3,2 Ko | 8 et 7 Ko |
| Pitfalls | 2,8 Ko | 6 Ko | | Placement, Stories | 8,6 et 1,9 Ko | 10 et 5 Ko |

Monde : 22,5 Ko avant la PR 4 (les voisins), 25,0 Ko après (l'interrogation de la présence, la visite d'une maison,
leurs mots) ; les feuilles des voisins et leurs styles vont dans leur propre morceau, chargé au premier usage. Budget
relevé de 25 à 27 Ko pour cela. Le village entier (PR 5) : 29,2 Ko (la brume et ses panneaux, les heures des
habitants, les secrets, la demande du jour, « Mes découvertes », leurs chaînes fr et en dans `monde/strings.js`, et
`monde/village.js`, 1,3 Ko) ; l'ambiance sonore (`monde/ambience.js`) est un morceau à part, chargé une fois le monde
dessiné. Budget relevé de 27 à 31 Ko pour cela, et celui du groupe `monde` de 220 à 232 Ko (220,6 Ko mesurés).

Autres chunks paresseux : 40 Ko chacun au plus, sauf `patterns` (le reconnaisseur d'écriture, 708 Ko, budget
760 Ko), `en` (le dictionnaire anglais, 30,4 Ko, budget 36 Ko) et `engine` (le moteur du monde, budget 120 Ko).

**Le monde de jeu** (`#/monde`) : l'écran fait 20,5 Ko depuis les quêtes (PR 2 : les étapes, le sac, les chaînes
du monde gardées dans son morceau plutôt que dans le principal ; 12,3 Ko avant, budget relevé de 16 à 25 Ko pour
cela) ; tout le monde (écran, `src/monde/`, PixiJS, chargés par morceaux) 196,5 Ko (188 avant ; les moineaux de `birds.js` comptent 1 Ko) ; budget du groupe
`monde` : 220 Ko. Le chunk principal n'a pas bougé (140,2 Ko avant et après). Le premier chargement ne doit contenir ni
`src/screens/Monde.jsx` ni PixiJS (`neverInFirstLoad`, le build échoue sinon), et une visite de l'Accueil ne doit
demander aucun des 12 fichiers du groupe, même pendant le préchargement des écrans suivants (test navigateur, qui lit
la liste dans `dist/budget-report.json` écrit par `make qos-browser`).
Ma maison (PR 3, 6 décembre) : l'écran passe à 21,7 Ko (budget 25 Ko inchangé), le groupe `monde` à 205,7 Ko (budget
220 Ko inchangé), le moteur à 106,1 Ko ; l'éditeur de la maison et la fiche d'un objet sont un morceau à part
(`House`, 5 Ko environ) chargé seulement dans la maison. Le chunk principal n'a pas bougé (140,2 Ko). Les textures
de la maison (pièce, vues de la fenêtre, meubles) sont un atlas WebP : `maison@2x` 44 Ko (1024 x 756 px) pour un
téléphone de 4 Go ou moins, `maison@3x` 73 Ko (2048 x 992 px) sinon, bien sous la limite de 1,5 Mo de la conception
(vérifiée par `backend/app/test_house.py`).

**Les débutants** (6 décembre, `docs/superpowers/specs/2026-12-06-debutants-design.md`) : le chemin des kana
(`KanaPath`, 25,1 Ko avec le carré d'écriture partagé, son tableau et ses chaînes `i18n/kana.js`) reste sous le budget
par défaut d'un écran nouveau (40 Ko). `Placement` passe de 2,0 à 8,6 Ko (« Où en es-tu ? », le test des kana de deux
minutes, leurs chaînes `i18n/debut.js`) : budget relevé de 5 à 10 Ko pour cela. `Kanji` passe à 23,3 Ko : la fiche
du Labo « Le chemin des kana » et ses deux sources vivent dans `lib/features.js`, que l'écran charge avec
`lib/labo.js` ; budget relevé de 23 à 24 Ko. L'aide en rōmaji et la ligne « S'ouvre quand tu lis les hiragana »
sont un morceau à part (`components/debut/Lazy.jsx`, 0,6 Ko, qui ne charge le reste que pour un apprenant du
chemin) : `Session` passe de 49,6 à 50,5 Ko et `Story` de 45,8 à 46,7 Ko, dans leurs budgets. Le chunk principal
passe de 148,2 à 149,0 Ko (budget 150 Ko inchangé) : la ligne de l'Accueil, le bouton du chemin, la fiche du Labo.
L'offre « Tu veux indiquer ton vrai niveau ? » est un morceau à part (`LevelOffer`), chargé seulement quand
`GET /api/me` la propose.

**Les épisodes** (6 décembre, `docs/superpowers/specs/2026-12-06-episodes-design.md`) : le lecteur `Episode` fait
13,6 Ko et la liste `Episodes` 3,6 Ko, sous le budget par défaut d'un écran nouveau (40 Ko), sans ligne à part dans
`budget.json` ; aucune dépendance ni image nouvelle (le décor reprend les SVG du monde, `frontend/public/monde/`, hors
du précache du service worker). Le chunk principal passe de 148,5 à 149,2 Ko (budget 150 Ko inchangé ; 147,0 Ko depuis le calendrier, qui sort les textes du carnet et de l'expédition survie) : les chaînes
des deux écrans sont dans `i18n/episodes.js`, chargé avec eux et ajouté aux dictionnaires par `addTexts`
(`i18n/index.js`) ; seules restent au chunk principal la fiche du Labo, la carte de Lire et l'étiquette de « Et
maintenant ? » (une première version les y mettait toutes : 149,7 Ko, 0,3 Ko de marge). La prochaine PR qui ajoute des
chaînes d'un écran à part les met de même dans son morceau. L'animation ne touche que `transform` et
`opacity` ; les boucles (respiration, clignement, queue, halos, neige) passent par `liftLoops` et s'arrêtent hors de
la vue et page cachée. Côté serveur : `GET /api/episodes` 3 requêtes, p95 9 à 13 ms ; `GET /api/episodes/{id}` 4
requêtes, p95 15 ms (budgets 50 ms, 6 requêtes). L'Accueil séance faite gagne au plus 3 requêtes (la règle « épisode »
de « Et maintenant ? ») : 52 mesurées pour un budget de 73. L'Accueil dans Chrome (CPU x4, Fast 4G, machine chargée)
dépasse ses budgets « complete » à froid et à chaud avec et sans la PR (à froid 1 264 ms avec, 1 574 ms sur `main` ; à
chaud 681 ms avec, 728 ms sur `main`, mêmes conditions) : dû à la charge de la machine, pas aux épisodes, qui ne
chargent rien sur l'Accueil.

### Accueil dans le navigateur (`tools/qos/browser-budget.json`)

| Mesure (médiane de 5) | Fluidité, machine calme | Ici (6 passages) | CI | Budget |
|---|---|---|---|---|
| Froid : premier rendu | | 300 à 448 ms | 264 ms | 700 ms |
| Froid : Accueil prêt | 496 ms | 581 à 932 ms | 534 ms | 1 000 ms |
| Froid : Accueil complet | | 679 à 953 ms | 624 ms | 1 200 ms |
| Chaud : premier rendu | | 168 à 360 ms | 144 ms | 400 ms |
| Chaud : Accueil prêt | 181 ms | 236 à 470 ms | 166 ms | 450 ms |
| Chaud : Accueil complet | | 339 à 417 ms | 221 ms | 600 ms |
| CLS (pire visite, froid et chaud) | 0 | 0 à 0,006 | 0 | 0,05 |
| Octets d'une visite froide (avec le préchargement des écrans suivants) | | 469 à 505 Ko (644 Ko le 6 décembre, 652 à 653 Ko avec le calendrier) | 467 Ko | 660 Ko |
| dont polices | 284 Ko (séance faite) | 181 Ko | 181 Ko | 260 Ko |
| Images : p95 des intervalles, Accueil immobile | | 17 à 33 ms | 17 ms | 50 ms |
| Fil principal occupé à l'arrêt, par 3 s (froid et chaud) | | 42 et 46 ms (avant : 1,4 à 2,1 s) | | 500 ms |
| Appels `/api` de l'Accueil | 1 | `/api/home` seul | `/api/home` (plus `/api/events`, `/api/time`) |

Variance : sur la CI, les 5 visites d'un passage sont à ±5 % de leur médiane (prêt à froid : 514 à 562 ms ; à
chaud : 157 à 174 ms) ; d'un runner à l'autre (3 passages), la médiane de prêt va de 534 à 637 ms à froid et de 166
à 206 ms à chaud. Ici, sur une machine chargée par d'autres travaux, une visite va de 527 à 2 128 ms (la
première d'un passage, d'où la visite de chauffe) et la médiane d'un passage à l'autre varie de ±30 %. Les budgets
visent la CI, qui fait foi : environ ×2 à ×2,7 sa mesure, juste au-dessus des pires médianes vues ici. Un retour de la
cascade de l'Accueil (4 vagues : prêt à ≈1,3 s à froid, complet à 0,5 à 1,7 s à chaud dans l'audit) ou d'un décalage
de mise en page (0,13 à 0,33) les dépasse. En local sur une machine très chargée, un budget de temps peut sauter :
relancer, ou comparer avec le job de la CI.

Ouverture de la séance (2026-12-06, `session` dans `browser-budget.json`, `test_browser_session_opens_without_a_jump`) :
depuis l'Accueil, CPU x4 et réseau de la mesure, `POST /api/session/start` retenu 600 ms. Le soleil vermillon derrière
la carte (`.session__sun`) est relevé à chaque image et ne doit jamais bouger ; les décalages de mise en page, du tap à
une seconde après la première carte, restent sous 0,01. Avant : le soleil était en haut (`session--calm`, -146 px)
pendant « On prépare tes cartes… » puis tombait derrière la carte (108 px), CLS 0,055 ; la rangée « Sûr·e / Je tente »
arrivait ensuite sous une carte déjà affichée (0,02). Après : CLS 0,0001 (le compteur « 4 / 12 » qui apparaît dans
l'en-tête), le soleil à 108 px dès la première image.

### Backend (`tools/qos/backend-budget.json`)

p95 en ms sur 20 appels, données lourdes, PostgreSQL. Requêtes SQL : le plus grand nombre d'instructions d'un appel
(attrape un N+1 : une requête par carte en ferait des centaines) ; budget = mesure + 25 %, au moins +3.

| Endpoint | Médiane ici | p95 vus ici (5 passages) | p95 CI | Budget p95 | SQL (budget) |
|---|---|---|---|---|---|
| `GET /api/home`, séance à faire | 37 à 72 ms | 45 à 111 ms | 45 ms | 200 ms | 33 (42) |
| `GET /api/home`, séance faite | 78 ms | 132 ms | 100 ms | 250 ms | 58 (73) |
| `POST /api/session/start` | 25 à 39 ms | 28 à 49 ms | 22 ms | 150 ms | 14 (18) |
| `GET /api/bilan`, à froid | 156 à 272 ms | 328 à 509 ms | 295 ms | 1 200 ms | 18 (23) |
| `GET /api/bilan`, en cache | 17 à 21 ms | 21 à 29 ms | 17 ms | 100 ms | 10 (13) |
| `GET /api/bilan/wordlist`, à froid | 168 à 210 ms | 368 à 592 ms | 314 ms | 1 200 ms | 10 (13) |
| `GET /api/bilan/wordlist`, en cache | 9 à 12 ms | 14 à 17 ms | 11 ms | 50 ms | 2 (5) |
| `GET /api/bilan/words`, à froid (337 Ko) | 173 à 250 ms | 406 à 537 ms | 297 ms | 1 200 ms | 10 (13) |
| `GET /api/bilan/export` (255 Ko) | 56 à 74 ms | 70 à 104 ms | 82 ms | 250 ms | 13 (17) |
| `GET /api/admin/usage` (admins) | 125 à 144 ms | 300 à 414 ms | 204 ms | 800 ms | 9 (12) |
| `GET /api/monde`, `/api/monde/content` (séance faite) | 6 et 10 ms | 6 et 17 ms | 5 et 7 ms | 50 et 100 ms | 2 (5) |
| `GET /api/monde`, séance faite (`#done` : quêtes, mots connus, sac, maison, sceaux ; PR 3 : 10,5 ms et 12,8 ms, 8 requêtes) | 7,8 ms | 9,1 ms | | 50 ms | 8 (10) |
| `GET /api/twins`, `/twins/today`, `/twins/{key}` | 22 à 41 ms | 24 à 60 ms | 27 à 28 ms | 150 ms | 5 à 7 |
| `GET /api/stats`, `/profile`, `/achievements` | 20 à 40 ms | 24 à 54 ms | 21 à 23 ms | 150 ms | 8 à 16 |
| `GET /api/stories`, `/stories/{slug}` | 10 à 30 ms | 13 à 39 ms | 9 et 26 ms | 100 ms | 3 et 10 |
| `GET /api/kanji`, `/kanji/{char}` | 16 à 29 ms | 20 à 57 ms | 12 ms | 100 et 150 ms | 3 et 6 |
| `GET /api/jlpt`, `/jlpt/drill` | 6 à 13 ms | 7 à 22 ms | 5 et 12 ms | 50 et 100 ms | 3 et 6 |
| tous les autres GET | 2 à 30 ms | 2 à 44 ms | 2 à 23 ms | 50 à 150 ms | 1 à 13 |

Règle des budgets : 50 ms quand le p95 vu est sous 20 ms, 100 ms sous 40 ms, 150 ms au-delà ; les lents ont le leur
(environ ×2 à ×2,5 du pire p95 vu). L'ancien Mon bilan (médiane 841 ms, p95 1 788 ms à l'audit) et l'ancienne liste
des mots (647 ms) dépassent leurs budgets. Le tableau complet s'affiche à la fin de chaque passage (section
« service levels » de pytest, et `QOS_REPORT=fichier.json` pour le garder).

`test_backend_every_get_endpoint_has_a_budget` échoue quand un GET de `/api` n'a pas sa ligne dans
`backend-budget.json` (ou qu'une ligne nomme un endpoint disparu) : un nouvel endpoint arrive avec son budget. Seul
`GET /api/jlpt/tests/{attempt_id}` est sauté (pas de test JLPT dans les données lourdes ; même travail que
`GET /api/jlpt`).

## Lancer les mesures

```sh
make qos-db                      # un PostgreSQL jetable dans Docker (port 54330), ou QOS_DB_HOST/PORT/USER/PASSWORD
make qos-backend                 # ≈40 s : données lourdes (créées au premier passage), latence et SQL
make qos-browser                 # ≈1 min 40 : build, puis l'Accueil dans Chrome (QOS_PYTHON : un Python avec Playwright)
make qos                         # les deux
cd frontend && BUDGET_REPORT=1 npx vite build   # chaque poids à côté de son budget
```

Les données lourdes sont datées du jour où elles sont créées et ne sont pas recréées ensuite : sur une base gardée
plusieurs jours, les cartes deviennent dues l'une après l'autre et les mesures dérivent. Mesurer sur une base neuve
(`docker stop akane-qos-db && make qos-db`), comme la CI.

Un build qui échoue sur un poids le dit avec chaque mesure dépassée et son budget ; l'image Docker est construite par
le même `vite build`, donc une release ne part pas avec un poids hors budget. Comme `package-lock.json` n'est pas
versionné, une version mineure d'une dépendance peut faire bouger un poids sans changement de code : le message nomme
le chunk, `BUDGET_REPORT=1` le détaille.

Le job `qos` de `.github/workflows/ci.yml` fait la même chose sur un runner de la CI, avec un service PostgreSQL 16
(sur un port libre de la machine, jamais 5432 fixe), sur chaque pull request et chaque push sur `main`, en parallèle des autres jobs (il ne bloque pas la construction des
images ; environ 3 min : installation 30 s, backend 30 s, build et navigateur 1 min 40). Le Chrome du runner est utilisé s'il y en a un, sinon le Chromium de Playwright est installé. La vérification
de la CMP (`cnp-verify.yml`) n'est pas touchée : elle vise un environnement derrière le SSO, où ces mesures n'ont pas
leurs données lourdes. Pas d'environnement de staging nécessaire.

## Quand un budget échoue

1. **Relancer une fois** le job si c'est une mesure de temps qui dépasse de peu : une machine de CI partagée a des
   à-coups. Deux échecs de suite, ou un dépassement net (×1,5 et plus), c'est une régression.
2. **Lire le message** : il nomme l'endpoint, l'écran ou le chunk, la mesure et le budget ; le tableau de fin
   (backend) et les lignes « Home cold/warm » (navigateur) donnent toutes les valeurs.
3. **Chercher la cause** avant de toucher au budget :
   - trop de requêtes SQL : un N+1 (une requête par carte, par mot) ; charger en une requête (`in_`, jointure) ;
   - un endpoint lent : `QOS_REPORT`, puis profiler l'appel (cProfile sur `TestClient`, comme pour Mon bilan) ;
     index manquant, objets ORM en masse, calcul refait à chaque appel ;
   - un écran ou le premier chargement qui grossit : `BUDGET_REPORT=1 npx vite build` ; une dépendance importée
     statiquement au lieu de `import()`, un écran importé par l'Accueil, des chaînes déplacées dans le chunk principal ;
   - le monde dans le premier chargement ou demandé par l'Accueil : un import statique de `src/screens/Monde.jsx`,
     de `src/monde/` ou de PixiJS depuis l'Accueil, ou `Monde` ajouté au préchargement (`AHEAD` dans `App.jsx`) ;
   - l'Accueil qui demande d'autres `/api` : la cascade revient ; passer par `GET /api/home` ;
   - un CLS : un bloc inséré au-dessus de ce qui est déjà affiché, une hauteur non réservée.
4. **Relever un budget** seulement quand la hausse est voulue et vaut son coût (une fonctionnalité nouvelle et
   utile), dans la même pull request : nouvelle mesure dans ce document, nouveau budget avec la même marge, et une
   phrase qui dit pourquoi. Un budget n'est jamais relevé pour faire passer une CI rouge sans comprendre.
5. **Baisser un budget** quand une optimisation gagne nettement, pour garder le gain.

## Dessins vivants (2026-12-06)

Les dessins de `tools/art/` (Kon, les compagnons, les avatars, les scènes) bougent à l'intérieur de leur SVG
(animations CSS sur des groupes SVG : clignement, souffle, queue, oreille, lanternes, feuilles, brume). Chrome ne
confie pas ces animations au compositeur : à chaque image, il repeint tout le dessin et son cadre sur le fil
principal ; un SVG animé affiché en `<img>` ne peut même pas être mis en pause par la page. Deuxième cause, trouvée
en mesurant : une animation CSS sans fin émet `animationiteration` à chaque tour, et React écoute cet événement à sa
racine ; Chrome fait alors une image du fil principal (le style de toutes les animations) chaque fois qu'une boucle
revient, même jouée par le compositeur. Avec trente boucles de durées différentes, cela fait plusieurs images par
seconde.

Ce qui est fait :

- `components/Art.jsx` et `lib/artLayers.js` : un dessin vivant est découpé une fois par visite, dans la page, en
  images fixes (ce qui ne bouge pas, peint une fois, dans l'ordre de peinture) et une petite image par partie qui
  bouge, dans une boîte HTML à elle ; chaque partie rejoue les images clés du dessin lui-même (lues dans son
  `<style>`, aucune génératrice changée) avec `element.animate()`, en `transform` et `opacity` sur son propre calque :
  le compositeur les joue seul, aucun événement. Une partie dans une autre (l'oreille dans le corps qui respire)
  bouge avec elle. Pause hors de l'écran (IntersectionObserver) et onglet caché ; rien ne bouge sous
  `prefers-reduced-motion`. Le dessin fixe reste affiché jusqu'à ce que les morceaux soient décodés, puis sert de
  cale de taille.
- `still` : immobile là où les dessins sont nombreux ou en liste (compagnons de Moi, avatars du village, de la place,
  des idées et du coin de l'Accueil, tuiles du profil, autocollants, conteurs de la liste des histoires). `ArtImg`
  est toujours immobile. Vivants : le sanctuaire de l'Accueil avec Kon, le conteur du jour (séance, histoire), la
  scène de l'histoire et celle du village, Kon seul sur un écran (réactions comprises, `once`), le grand avatar du
  profil et d'un voisin (`live`).
- `liftLoops` (`lib/motion.js`) : les boucles CSS déjà composées (chaque lanterne de papier, où qu'elle pende, boîte de l'omikuji, carte des quartiers :
  souffle, scintillement, brume, particules) sont remplacées par la même animation Web (mêmes images clés, même
  moment) ; les classes de pause (`is-paused`, `is-covered`) et l'onglet caché les figent comme avant.
- La lueur d'une lanterne de la semaine est un petit SVG à part derrière elle, animé en `opacity`.

Mesures (390×844, CPU ×4, build de production, `scripts/dev_server.py --seed`, médiane de 2 passages ; fil principal
occupé pendant 3 s à l'arrêt, sans boucle `requestAnimationFrame` de mesure) :

| Écran | Avant | Après |
|---|---|---|
| Accueil | 1 453 à 2 070 ms | 16 à 42 ms |
| Séance (début) | 47 ms | 17 ms |
| Histoire (lecture, scène et conteur) | 453 ms | 21 ms |
| Moi (carte des quartiers, lanternes) | 681 ms | 8 ms |
| Village | 2 135 à 2 229 ms | 26 ms |
| Profil | 2 407 à 2 478 ms | 17 ms |
| Carte des quartiers en plein écran | 282 ms | 31 ms |

Aucune frame longue (Long Animation Frame de 50 ms ou plus) avant comme après ; les images du profil passent de 98 à
121 par 2 s. Le test navigateur de l'Accueil garde la mesure (`busy_ms`, 500 ms par 3 s, la cible).

Pour un nouveau dessin : `<Art>` vit par défaut ; `still` dans une liste ou là où il y en a plusieurs ; jamais
d'animation CSS sans fin dans la page sans `liftLoops` (ou `element.animate()`) autour.

Relèvements faits :

- 6 décembre 2026, octets d'une visite froide de l'Accueil de 650 à 660 Ko : le calendrier d'Akane
  (`docs/superpowers/specs/2026-12-06-calendrier-design.md`) apporte à chaque visite froide, une fois l'Accueil au
  repos, environ 9 Ko : le chunk du décor (4,0 Ko gzip et 1,1 Ko de CSS), les pièces du dessin du bouton du jour (0,5 Ko
  chacune le soir, jusqu'à 1,7 Ko pour une branche) et les tuiles du fond (2,7 Ko la nuit). Pour en compenser une
  partie, les textes du carnet de Kon et de l'expédition survie sortent du chunk principal (`i18n/carnet.js`,
  `i18n/survival.js` : 149,2 à 147,0 Ko). Mesuré ici 644 Ko sur main, 652 à 653 Ko avec la branche (polices 180 Ko) :
  le reste est le décor lui-même, compté honnêtement (il est téléchargé à chaque visite froide). Le budget garde 7 Ko de
  marge, comme main en avait 6. La ligne du calendrier dessine ses kanji dans le mincho de l'appareil : avec Shippori
  Mincho, elle coûtait 177 Ko de polices à froid. « Accueil complet » ne compte plus les changements du décor
  (`[data-decor]` : le dessin du bouton et ses pétales arrivent après les blocs, ils ne sont pas un bloc de la réponse ;
  seuls les nœuds sous `[data-decor]` sont ignorés, tout autre changement de `<main>` compte comme avant).
- 6 décembre 2026, une tranche de plus pour les kanji de l'appli (`kanji1` à `kanji6`, puis `kanji7` à `kanji10`) :
  les 72 kō apportent 185 kanji, dont des rares très chargés (鶺鴒, 蟋蟀, 靆) ; la dernière tranche passait à 94,5 Ko
  (budget 85). Plus gros fichier 67,3 Ko, toutes les polices 3 482 Ko en 84 fichiers.

- 6 décembre 2026, écran `Writing` de 40 à 48 Ko : Écrire, le parcours (kanji un par un avec l'ordre des traits,
  expressions, le parcours du jour) ajoute trois vues, le lecteur d'ordre des traits et les textes `i18n/ecrire.js`
  (40,2 Ko mesurés, +21 %). Le créneau du jour (`WritingSlot`) est un chunk à part, chargé par la séance seulement
  quand il y a un créneau.
- 5 décembre 2026, écran `Me` de 9 à 20 Ko : la carte des quartiers du sanctuaire (PR #44) s'affiche en tête de l'onglet Moi, son code y est donc chargé (16,9 Ko mesurés).
- 6 décembre 2026, toutes les polices livrées de 2 300 à 3 900 Ko : chaque police tient désormais les 2 136 kanji
  usuels (`tools/fonts/joyo.txt`), pour qu'aucun texte n'ait à contourner un kanji absent (染め物屋, 川と丘 étaient
  écrits en kana). 961 kanji de plus, en 4 tranches par police (3 383 Ko mesurés, 77 fichiers). Ce que télécharge un
  écran ne change pas : chaque tranche des kanji usuels déclare une seule plage et n'est demandée que si l'écran
  dessine l'un de ses kanji ; l'Accueil à froid télécharge 179,4 Ko de polices (179,3 Ko avant), Moi 544 Ko (553 Ko),
  une histoire 446 Ko (446 Ko). Le CSS du premier chargement passe de 14,8 à 15,5 Ko, dans son budget.

## Fluidité, deuxième passe (2026-12-06) : service worker, onglets préchargés, décor plat

Mesures locales (390×844, CPU ×4, build de production servi par `serve.py`, base lourde, médianes de 5 visites, 7
pour les visites chaudes ; script de mesure hors dépôt, mêmes réglages que `test_browser_home.py`, plus un profil
lent : 150 ms d'aller-retour, 1,6 Mb/s). « Chaude » : seconde ouverture avec un processus neuf (voir « Conditions de
mesure »). « Pire image » : la plus longue Long Animation Frame de la visite.

| Accueil | Fast 4G, avant | Fast 4G, après | 150 ms, avant | 150 ms, après |
|---|---|---|---|---|
| Froid : premier rendu / prêt / complet | 308 / 624 / 867 ms | 288 / 601 / 716 ms | 776 / 1 678 / 2 255 ms | 760 / 1 695 / 2 198 ms |
| Froid : pire image | 386 ms | 160 ms | 539 ms | 525 ms |
| Chaud : premier rendu / prêt / complet | 256 / 384 / 662 ms | 236 / 300 / 470 ms | 372 / 510 / 796 ms | 348 / 420 / 603 ms |
| Chaud : pire image | 372 ms | 141 ms | 337 ms | 132 ms |
| Découpe du sanctuaire sur le fil principal | 58 à 91 ms, avant le premier rendu | aucune | | |
| JS et CSS demandés au serveur, visite chaude | 0 (cache HTTP) | 0 (service worker) | | |
| Hors ligne | page d'erreur de Chrome | l'Accueil de la dernière visite, « Pas de connexion » | | |

Le test de la CI (`make qos-browser`, ici) : froid 280 / 612 / 863 ms, 624 Ko ; chaud 220 / 279 / 464 ms ; les cinq
tests passent. Sur la CI (pull request #50) : froid 256 / 539 / 636 ms, 623 Ko (avant : 264 / 534 / 624 ms, 467 Ko) ;
chaud 136 / 185 / 302 ms (avant, mesuré cache mémoire chaud : 144 / 166 / 221 ms). Le runner a un réseau local et un
cache mémoire que le changement de site vide : pas de gain net à y lire, donc aucun budget baissé ; ils restent tels
quels (la visite chaude mesurée autrement n'a pas de point de comparaison sur la CI). Revers mesurés : à 150 ms et 1,6 Mb/s, à la toute première visite, le sanctuaire n'apparaît qu'avec
son atlas (1,8 s après le montage, le temps de 115 Ko ; avant, le SVG de 12 Ko gzip, 0,2 s) ; une seconde visite
dans le même processus, quelques secondes après (cache mémoire chaud, l'ancienne visite chaude du test), est 40 à
60 ms plus lente avec le service worker (son démarrage sur la navigation) ; la visite froide pèse 624 Ko au lieu de
490 (l'atlas, les données des onglets), sous son budget de 650 Ko.

### Service worker

`frontend/src/sw/` : `rules.js` (règles pures, testées) et `worker.js`, assemblés par `frontend/vite.sw.js` en
`dist/sw.js` avec les listes du build (servi `no-cache`, par nginx comme par `serve.py`). Écrit à la main plutôt que
`vite-plugin-pwa` : aucune dépendance (le `package-lock.json` n'est pas versionné), et les règles du SSO sont à nous.

- Précache à l'installation (six fichiers à la fois ; installé 6 à 7 s après l'ouverture, même à 150 ms) : le premier
  chargement, chaque écran et ce qu'il importe, les dessins ; pas le monde (PixiJS, `src/monde/`), ni les motifs
  d'écriture, ni le dictionnaire anglais, ni les SVG du sanctuaire (l'Accueil dessine leurs atlas), sauf celui de
  `scene-jour` (voir « Sanctuaire hors ligne »). 588 Ko gzip en 184 fichiers (572 Ko en 181 avant ce SVG), budget
  `serviceWorker.precacheGzip` 650 Ko, inchangé. Une nouvelle version ne télécharge que les fichiers dont
  le nom (le contenu) a changé. Les débutants (6 décembre) : 637,3 Ko en 210 fichiers avant, 653,1 Ko en 222 après
  (le chemin des kana, son tableau, l'écran d'arrivée et le test des kana, chacun dans son morceau) : budget relevé
  de 650 à 670 Ko pour cela.
- `/assets/` : le cache d'abord, sinon le réseau puis gardé (polices et atlas la première fois qu'ils servent ; ceux de
  la visite d'avant l'installation sont signalés par la page, `keep`). Routes statiques (Chrome 123 et plus) : `/api/*`
  au réseau et le JS et le CSS de `/assets/` depuis le cache sans réveiller le script.
- Index audio et musique : du cache tout de suite, rafraîchis en arrière-plan.
- `versions.json` : le réseau d'abord (revalidé, un 304 quand rien n'a changé), la copie gardée seulement hors ligne,
  quand le réseau ne répond pas en 4 s ou qu'une page de connexion répond à sa place (la réponse du réseau est quand
  même gardée pour la fois suivante). Servi du cache d'abord comme les autres index, il avait une visite de retard :
  la page demandait l'ancien `?v=` d'un fichier audio régénéré jusqu'à la visite suivante. Si son chargement échoue,
  `lib/audio.js` le retente seul après 30 s, puis 1, 2 et 4 min, et à une lecture une fois ce délai passé (au plus
  toutes les 10 min ensuite) : jamais à chaque lecture.
- Sanctuaire hors ligne (`FlatScene.jsx`) : l'atlas d'une scène est gardé la première fois qu'il sert (et celui de la
  partie du jour suivante est préchauffé). Les précacher tous n'entre pas dans le budget : 16 scènes, de 68 à 82 Ko
  par atlas 2x et de 96 à 123 Ko en 3x, soit plus de 1,1 Mo pour le seul 2x (WebP, que gzip ne réduit pas), et même
  les quatre moments d'une saison (environ 290 Ko en 2x) dépasseraient les 62 Ko de marge. Hors ligne, quand l'atlas
  de l'heure n'a jamais été gardé (l'heure ou la saison a changé depuis la dernière visite), l'Accueil dessine la
  scène la plus proche dont l'atlas est dans le cache (même moment du jour d'abord, pour que le ciel aille avec le
  salut, puis la saison la plus proche ; l'une ou l'autre densité), cherchée dans CacheStorage depuis la page ; s'il
  n'y en a aucune, le SVG de la scène, ou à défaut celui de `scene-jour`, le seul SVG du sanctuaire précaché
  (12,5 Ko gzip, `OFFLINE_SCENE` dans `vite.sw.js` et `FlatScene.jsx`). Jamais un sanctuaire vide.
- `/api/*` : jamais touché. Navigations : toujours le réseau (préchargement de navigation), donc le SSO voit chaque
  ouverture, ses redirections et sa page arrivent telles quelles au navigateur ; seule une panne du réseau donne la
  coquille gardée. Rien n'est gardé qui ne soit un 200 de ce site, non redirigé, du type que dit son nom ; la coquille
  est vérifiée (`#root` et le papier d'ouverture) avant d'être gardée.
- Mises à jour (`lib/sw.js`) : un nouveau worker attend ; la page l'active tout de suite quand elle est déjà de cette
  version (même chunk principal), sinon quand elle revient au premier plan sur l'écran d'un onglet, puis se recharge
  là ; jamais pendant une séance, une histoire, un exercice. Vérifié au retour au premier plan, toutes les 30 min au
  plus. Hors ligne, un chunk manquant ne recharge plus la page (`reloadOnce`).
- Pour retirer le service worker : publier un `sw.js` qui vide les caches `akane-*` et se désinscrit
  (`self.registration.unregister()`), puis retirer l'enregistrement de `App.jsx`.

Tests : `test_browser_warm_visit_fetches_no_code` (aucun `.js` ni `.css` n'atteint `serve.py` pendant une visite
chaude, `QOS_SERVE_LOG`) et `test_browser_service_worker_offline_and_behind_the_login` (hors ligne, l'Accueil
s'ouvre depuis la coquille ; `GET /__qos/login/on` fait répondre à `serve.py` une redirection vers une page HTML de
connexion : l'ouverture y arrive, et aucune page autre que l'appli n'est gardée).

### Onglets préchargés

`api.js` garde 10 minutes en mémoire les réponses de `/me`, `/stats`, `/stories` et `/map` (`KEPT_PATHS`), effacées à
toute écriture sauf `/events` et `/time`. L'Accueil au repos les demande (`prefetchTabs`, après l'Accueil prêt, ce que
le test vérifie ; `/me` vient avec `GET /api/home`) ; un passage à un onglet attend son chunk et ses données 400 ms au
plus (`setRoutePreparer`) ; `useKept` les dessine tout de suite et ne redessine la réponse fraîche qu'après le glissé
(`afterNavigation`) et seulement si elle a changé. Mes erreurs n'est pas préchargé (cinq requêtes, dont l'analyse de
Mon bilan, coûteuse à froid pour le serveur). La carte des quartiers de Moi (des centaines de lanternes) se dessine à la
fin du glissé, plus dans son rappel.

| Onglets (Fast 4G, 2 passages) | avant | après |
|---|---|---|
| Lire : contenu affiché / pire image / images de plus de 50 ms | 157 à 177 ms / 133 à 167 ms / 2 à 4 | 171 à 175 ms / 167 ms / 2 |
| Moi : contenu affiché / pire image / images de plus de 50 ms | 220 à 365 ms / 300 à 317 ms / 7 | 268 à 302 ms / 250 à 283 ms / 4 |

Dans Moi, avant : le rappel de la transition (206 ms, écran figé avant le glissé), puis pendant le glissé une image de
274 ms (la carte arrivée du réseau) et deux de 107 et 112 ms. Après : le même rappel, aucune image longue pendant le
glissé, la carte dessinée à sa fin (191 ms). Le rappel lui-même (le rendu de l'écran, 160 à 210 ms ici à CPU ×4) reste.

### Décor plat du sanctuaire

`tools/art/flatten.py` (voir `tools/art/README.md`) : 16 scènes, un atlas WebP par densité (2x à 0,72 px par unité,
69 à 80 Ko ; 3x à 1 px par unité, 94 à 120 Ko) et leurs calques (`src/art/flat/`). Comparaison avec l'ancien dessin,
mouvement réduit (tout immobile), 1020 × 765 px : écarts seulement sur les bords anti-crénelés (2,3 % des pixels à plus
de 40 sur 255, PSNR 27 dB), aucun décalage ; à l'œil, identique. `Art` découpe les autres dessins vivants dans un
moment calme (`requestIdleCallback`) au lieu de `useLayoutEffect` : le dessin immobile s'affiche d'abord.

### Boucles

`liftLoops` met aussi ses boucles en pause hors de l'écran (les lanternes de la semaine, partout). L'onde du
haut-parleur pendant la lecture, le battement du tambour du dojo et le pouls de l'indice du tracé des kanji passent
en animations Web. La lanterne de chargement du monde est dans `screens/Monde.*`, laissée à la branche du monde.

### Ce que seul un vrai téléphone dira

Le coût du démarrage du service worker sur un Android moyen ; si Chrome y garde le cache HTTP d'un jour à l'autre (le
gain chaud mesuré ici suppose que non) ; les routes statiques ; la mise à jour au retour au premier plan derrière
Cloudflare et Keycloak (une session expirée pendant l'installation : l'installation échoue et recommence à la visite
suivante) ; le rendu des atlas à 2,75× (entre les deux densités).

## Fluidité, troisième passe (2026-12-06) : place du village et carte aplaties, changement d'onglet

Mesures locales (390×844, CPU ×4, build de production servi par `serve.py`, base lourde). La machine (2 cœurs) était
partagée avec d'autres travaux pendant toute la passe (charge de 3 à 9) : les temps absolus sont pessimistes et
bruités ; chaque comparaison avant/après est faite en alternant les deux builds dans la même fenêtre (le build
d'avant servi depuis un worktree de `main`).

### Changement d'onglet

« Rendu » : le rappel de la View Transition, ce que le glissé attend (rendu React, commit, effets ; `akane:nav-render`
de `router.js`, nouveau). « Appui → glissé » : de l'appui au début du glissé (`akane:nav-ready`, nouveau), qui compte
aussi l'image de l'ancien écran et celle du nouveau. Médianes de 8 passages (2 séries de 4 tours, en alternance).

| Onglet | Rendu, avant | Rendu, après | Appui → glissé, avant | Appui → glissé, après |
|---|---|---|---|---|
| Lire | 222 ms | 33 ms | 330 ms | 177 ms |
| Pratiquer | 77 ms | 13 ms | 205 ms | 146 ms |
| Moi | 231 ms | 34 ms | 310 ms | 124 ms |
| Accueil (depuis Moi) | 165 ms | 97 ms | 357 ms | 244 ms |

Le test de la CI (`make qos-browser`, 4 tours, ici, deux passages) : Lire 5 et 19 ms, Pratiquer 21 et 16 ms, Moi 18 et
22 ms, Accueil 45 et 64 ms. Au profileur (un passage, CPU ×4) : le rappel de Lire passe de 155 à 47 ms, celui de
l'Accueil depuis Moi de 106 à 22 ms.

Ce qui coûtait, trouvé au profileur et à la trace de Chrome, et ce qui est fait :

- **Le SVG en ligne des dessins immobiles.** Les 24 conteurs de Lire, les compagnons de Moi, les dizaines d'avatars
  du village étaient chacun des centaines de nœuds SVG à analyser, styler et mettre en page dans l'image du glissé. Un
  `<Art still>` est maintenant une image (URL `data:` faite une fois par dessin, partagée par toutes ses copies) ; les
  variables CSS qu'il lisait (le `--bandana` d'un avatar, d'une tuile du profil) y sont écrites (`vars`). Les règles
  qui visaient le `svg` de ces dessins visent aussi l'`img`.
- **Le bas des écrans dans l'image du glissé.** `components/AfterMove.jsx` : ce qui est sous le pli (Moi : rétention,
  compagnons, recherches, les 14 jours ; Lire : les histoires après les 6 premières ; le village : ses listes) est
  dessiné une fois le glissé fini, une partie par tâche, avec sa hauteur gardée. Un écran rouvert plus bas (un onglet
  défilé, le retour d'une histoire vers Lire) le dessine tout de suite : le défilement gardé doit pouvoir s'y poser
  et l'œil y est (`opensAtTop` de `router.js`).
- **Des mises en page forcées dans le rendu.** `focusScreen` (le focus du titre pour les lecteurs d'écran) forçait le
  style et la mise en page de tout le nouvel écran dans le rappel (65 à 87 ms) : il est fait au début du glissé.
  `FlatScene` lisait `clientWidth` et `innerWidth` (36 à 38 ms chacun, à chaque retour sur l'Accueil) : la largeur
  de la fenêtre est lue une fois et aux redimensionnements, et le décor est placé par le premier appel de son
  `ResizeObserver` (après la mise en page de l'image, avant sa peinture) ; `mountModel` ne lit plus le style de l'hôte.
- **Des requêtes dans le rendu.** `useKept` et la carte relançaient leurs requêtes de rafraîchissement dans les effets
  du rappel (4 `fetch` pour Moi, 37 à 55 ms) : quand une réponse gardée est déjà affichée, elles partent après le
  glissé.
- **Le contexte audio.** Le premier appui d'une visite créait le contexte Web Audio (40 à 70 ms à CPU ×4) ; sur la
  barre d'onglets, il est créé 700 ms plus tard là où un contexte peut démarrer après un geste antérieur (Chrome,
  Firefox). WebKit (Safari, tout navigateur d'iOS) ne le laisse démarrer que dans le geste même : il y est créé sur
  l'appui comme avant (`startsOnlyInGesture` de `lib/sfx.js`), sinon les sons attendaient un second appui.

### Moi, la carte des quartiers

- `--qs` (l'échelle de la carte) était posé par un `ResizeObserver` sur la carte entière une fois mise en page : une
  propriété héritée changée, tout le sous-arbre restylé (des centaines de lanternes, 69 à 87 ms) et toute la carte
  redessinée par React. Remplacé par des unités de conteneur (`cqw`, `container-type: inline-size`).
- Les quartiers sont mémoïsés (toucher Kon, un secret ou un quartier ne redessine plus les lanternes) et dessinés un
  par tâche après le glissé : douze images courtes au lieu d'une de 150 à 200 ms.
- **`liftLoops` ne reprenait jamais les éléments ajoutés après son départ** : il observait deux fois la même racine
  avec un seul `MutationObserver`, et le second appel remplaçait les options du premier (`childList` perdu). Avec la
  carte dessinée par quartiers, les respirations et les vacillements restaient des animations CSS : 380 à 990 ms de
  fil principal par 3 s à l'arrêt. Deux observateurs, et un test (`lib/motion.test.js`). Le défaut touchait toute
  lanterne ajoutée après coup ailleurs.
- Les particules tombent d'une colonne de la hauteur de la carte (`translate(…, calc(100% + 24px))`, un pourcentage
  de l'élément lui-même) plutôt que d'une longueur calculée.

### Place du village et carte aplaties

`tools/art/flatten.py` traite aussi la place du village (`scene-village`, découpée comme le sanctuaire : un fond plat,
49 pièces, 29 parties qui bougent ; 0,9 et 1,3 pixel par unité, 46 et 66 Ko) et le fond de la carte des quartiers
(`quartiers-bg`, immobile : une image par densité, 1,85 et 2,75 pixels par unité, qualité 80, 55 et 89 Ko).
`FlatScene` dessine la place (repli sur `<Art>` si l'atlas manque) ; `FlatImage` montre le fond de la carte en
`<img srcset>` décodée hors du fil principal (repli sur l'`ArtImg` d'avant). Restent vivants : les avatars, les
lanternes de chaque mot, Kon, les secrets, la brume et les particules. L'atlas est demandé pendant que le passage à
Moi ou au village attend son chunk (`warmRouteArt`), jamais par le préchargement de l'Accueil (ses octets restent).

| | avant | après |
|---|---|---|
| Place du village : découpe sur le fil principal | 67 à 75 ms (dans une tâche de 294 ms, `requestIdleCallback`) | aucune |
| Place du village : vivante après | 405 à 744 ms | 122 à 262 ms |
| Moi et carte plein écran au repos, par 3 s | 6 à 20 ms | 2 à 45 ms (inchangé ; 380 à 990 ms avec la carte par quartiers avant le correctif de `liftLoops`) |
| Octets : place / fond de carte (3x) | SVG 6 et 5 Ko gzip | WebP 66 et 89 Ko, une fois (le service worker les garde) |
| Précache du service worker | 577,7 Ko | 568,6 Ko (les SVG aplatis n'y sont plus, sauf ceux de la place et de la carte, gardés pour le hors-ligne : 6 et 5 Ko) |

Parité visuelle (captures à 390 px, ×3, mouvement réduit, avant/après) : place du village, 2,3 % des pixels à plus de
40 sur 255 (bords anti-crénelés et lanternes), PSNR 26 dB ; carte, 3,4 %, PSNR 22 dB (les lanternes et la lueur,
vivantes, et la compression du fond) ; écran Village entier 0,5 %, haut de Moi identique ; Lire, compagnons et
profil identiques à l'œil. Rien n'est décalé.

### Autres à-coups

- `formatDay` construisait un `Intl.DateTimeFormat` à chaque date (11 ms pour les 60 dates du village) : fait une fois.
- Le village rend ses listes dans une tâche à part après sa place (`AfterMove always`).
- Pas fait : Kon vivant d'un écran (l'entrée du monde quand il est fermé, le carnet…) est découpé dans un moment calme
  en une tâche de 150 à 300 ms à CPU ×4 la première fois de la visite ; l'aplatir comme les décors demanderait un
  atlas par dessin de Kon. L'Accueil depuis Moi reste le plus lent des passages (le démontage des centaines de
  lanternes de la carte).

### Budgets et tests ajoutés

- `tools/qos/browser-budget.json`, `tabs` : rendu avant le glissé, médiane de 4 tours par onglet, **100 ms** (avant :
  110 à 260 ms ; après : 5 à 97 ms) ; pire image de l'appui à 1,2 s après, médiane, **300 ms** (135 à 233 ms mesurés
  sur la machine chargée, 64 à 193 ms au calme) ; Moi et le village au repos, **500 ms** par 3 s, comme l'Accueil (le défaut de `liftLoops`
  le dépasse). Le même test vérifie que la place est dessinée par son atlas et le fond de la carte par son WebP.
- `frontend/budget.json`, `flatAtlases` : le plus gros atlas **128 Ko** (120 Ko mesurés), tous les atlas
  **3 400 Ko** (3 172 Ko, 36 fichiers).
- Chunk principal : 149,4 Ko avant la revue, 150,1 Ko après la fusion des épisodes (#54), **146,7 Ko** une fois les
  textes de quatre écrans sortis du chunk principal comme ceux des épisodes (`i18n/labo.js`, `placement.js`,
  `quartiers.js`, `story.js`, `addTexts`) ; budget inchangé (150 Ko).
- Aucun budget existant relevé. Les budgets de l'Accueil ont été dépassés pendant cette passe, avant comme après le
  changement (la machine chargée : prêt à chaud 319 à 456 ms avant, 396 à 546 ms après, en alternance) ; la CI fait
  foi.
- Machine redevenue calme (après la fusion de `main`, en alternance) : Accueil froid 316 / 635 / 854 ms avant, 276 /
  592 / 756 ms après (premier rendu / prêt / complet) ; chaud 216 / 302 / 495 ms avant, 240 / 325 / 530 ms après.
  `make qos` passe en entier : onglets Lire 14, Pratiquer 10, Moi 17, Accueil 44 ms ; pire image 64 à 193 ms ; Moi et
  village au repos 9 et 35 ms par 3 s.


## Mesures de terrain (7 décembre 2026)

Les budgets ci-dessus sont mesurés en CI, dans un navigateur simulé. Les téléphones des apprenants envoient
maintenant leurs propres mesures (`frontend/src/lib/rum.js`, événements `perf`) : le toucher le plus lent d'une visite
(INP), le plus grand affichage (LCP), chaque changement d'écran, le temps de l'appui sur le bouton de séance à la
première carte, et chaque chemin d'API vu du navigateur. Moi › Tableau de bord en montre p50, p75 et p95
(`GET /api/admin/perf`, 7 jours par défaut). Cibles de lecture : INP p75 sous 200 ms, accueil → première carte p75
sous 500 ms, aucun chemin d'API au-dessus de 1 s au p75. Une version qui les dépasse se voit le lendemain, son hash
(`b`) dans chaque mesure. Conception : `docs/superpowers/specs/2026-12-07-mesures-design.md`.
