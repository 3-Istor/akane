# État de l'art (août à décembre 2026) : rendre Akane vivant et beau sur téléphone

Recherche du 5 décembre 2026, pour la phase « Akane vivant » (mouvement dans toute l'appli, carte des quartiers, monde de jeu). Les pages ont été lues via WebFetch (résumés). Quand une date est celle de la page lue, elle est donnée telle quelle ; quand une source date d'avant août 2026 mais reste la référence, c'est signalé. Les documents liés : `mouvement.md`, `quartiers.md`, `monde.md`, `bible-lore.md`.

Point de départ vérifié dans le dépôt : React 19.2, Vite 8.2, aucune bibliothèque d'animation (`frontend/package.json` ne déclare que `react`, `react-dom`, `wanakana`) ; toutes les illustrations sont des SVG écrits par des scripts Python (`tools/art/kit.py`, `scenes.py`, `avatars.py`, `stickers.py`, `village.py`), animés par des `@keyframes` CSS internes et coupés sous `prefers-reduced-motion`. L'audit (`rapport.md`) a mesuré que le sanctuaire animé de l'Accueil (SVG de 60 à 100 Ko) coûte 478 tâches de rastérisation et 516 ms de Paint en 5 s à CPU ×4 : le premier problème de « beauté » est donc aussi un problème de coût de peinture.

---

## 1. Créer des images sans dessinateur : ce que Claude peut faire hors ligne ici

### 1.1 Ce que montrent les jeux « faits avec Claude » de 2026

- **Recensement de jeux faits avec Claude** (promptshipped, publié le 19 octobre 2026, liens revérifiés le 2 décembre 2026) : 23 jeux jouables dans le navigateur ; la quasi-totalité utilise **three.js**, plusieurs sur **WebGPU** ; aucun n'est listé sur Canvas2D ou PixiJS. Les plus remarqués visuellement le sont par la **lumière et l'ambiance** plus que par le détail des modèles : MAAD MAXXING (« aucun modèle ni texture, tout est dessiné en direct », caméra en plans de bande-annonce), Kestrel Nights (lumière de crépuscule, balises ambrées), Ah Nah Trah (eau en temps réel dans un style carton découpé). https://www.promptshipped.com/guides/games-built-with-claude
- **FPS de Claude Opus 5 sans asset externe** (démo du 25 juillet 2026, article du 28 juillet) : environ 55 000 lignes, three.js et WebGL2, textures, maillages, animations et sons générés au chargement ; le journal du critique automatique plafonne autour de 5/10 face à la référence. Leçon : le procédural pur atteint vite « impressionnant pour du code », rarement « beau comme un jeu dessiné ». https://www.kucoin.com/news/flash/claude-opus-5-builds-playable-web-fps-in-browser-with-no-external-assets
- Ce qui ressort : les réussites assument **un style** (carton, néon, tableau de Van Gogh) au lieu de viser le réalisme. Akane a déjà le sien (papier, encre indigo, vermillon, trait épais au contour `#0f1830`, ombres portées pleines « 6px 6px 0 ») : c'est l'atout principal, à ne pas diluer.

### 1.2 Générateurs de sprites par IA : utiles ailleurs, pas ici

- **Comparatif des générateurs de pixel art et de sprites** (Cinevva, publié le 4 septembre 2026, mis à jour le 8 novembre 2026) : PixelLab, Retro Diffusion, Ludo, Scenario, Layer, Sprixen, Sprite-AI, Leonardo. Constat principal : **aucun ne garantit la cohérence d'un personnage d'une image à l'autre ni d'une direction à l'autre** ; il faut superposer les images sur un pivot pour vérifier pieds, tête, contour et palette ; une graine ne garantit pas la cohérence ; un prompt « pixel art » ne garantit ni grille ni tuiles raccordables. https://app.cinevva.com/fr/guides/ai-pixel-art-generators
- Pour Akane : ces services sont en ligne (pas hors ligne dans cet environnement), payants pour la plupart, et produisent du pixel art qui jurerait avec le trait vectoriel actuel (l'audit reproche déjà au pixel art de l'expédition survie de « jurer avec le reste »). **Décision : pas de générateur d'images IA ; Claude écrit les dessins en code**, comme aujourd'hui.

### 1.3 SVG écrit par un modèle : ce que la recherche en dit

- Les bancs d'essai SVGenius (2025, https://arxiv.org/abs/2506.03139) et UniSVG (2025, https://arxiv.org/pdf/2508.07766) montrent que les modèles génèrent correctement des formes simples et éditent bien un SVG existant, mais que la qualité chute sur les scènes complexes. C'est exactement l'approche d'Akane : **une bibliothèque de primitives** (`kit.py` : contour, liseré de lumière, ombre, miroir, yeux) que Claude **compose** en Python, plutôt qu'un SVG écrit d'un bloc. À étendre, pas à remplacer.

### 1.4 Procédural et shaders : ce qui donne « l'effet waouh » à faible coût

Techniques éprouvées dans les jeux douillets 2D (référence ancienne mais toujours canonique : Graveyard Keeper, article technique du 23 octobre 2018, https://www.gamedeveloper.com/programming/graveyard-keeper-how-the-graphics-effects-are-made) :
- **Étalonnage par heure** : une table de couleurs (LUT) par moment de la journée (nuit, crépuscule, soir...), 10 dans Graveyard Keeper. Akane le fait déjà à la génération (`scenes.py` produit 16 variantes de sanctuaire) ; dans le monde de jeu, une matrice de couleur appliquée au conteneur du décor suffit.
- **Lumière ambiante + lumières locales** : la lumière ambiante bleuit à la nuit, les lanternes ajoutent des halos en mode additif. Dans PixiJS, un halo est un sprite de dégradé radial en `blendMode: 'add'` : quelques dizaines coûtent presque rien.
- **Vent** : un déformateur qui bouge davantage le haut des sprites (herbes, feuilles). En 2D vectoriel, une rotation de quelques degrés autour de la base par `transform` donne 80 % de l'effet.
- **Brume en couches** : des bandes horizontales semi-transparentes qui couvrent le haut des objets. Déjà utilisé dans le sanctuaire (`-mist`).
- **Ombres portées** : une ellipse sombre sous chaque personnage suffit au style papier.
- **Particules saisonnières** : pétales, feuilles d'érable, neige, lucioles ; dans PixiJS v8, `ParticleContainer` est fait pour des milliers de particules (billet « ParticleContainer » du 3 octobre 2024, listé sur https://pixijs.com/blog) ; dans le DOM, 8 à 14 éléments animés en `transform` suffisent pour une ambiance.

Ce qui est réaliste « sans dessinateur » : un style **papier découpé** (kirigami, kamishibai) : décors plats en couches, personnages comme des silhouettes de papier qui sautillent et se retournent, lumière et couleur qui changent selon l'heure et la saison, particules et parallaxe. Le relief vient de la **lumière** et des **couches**, pas du détail du dessin. C'est cohérent avec l'existant et générable par code.

---

## 2. Animation web : état au 5 décembre 2026

| Technologie | État (août à décembre 2026) | Pour Akane |
|---|---|---|
| **View Transitions, même document** | Baseline « nouvellement disponible » depuis Firefox 144 (billet web.dev du 16 octobre 2025, https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available) | **Oui** : changements d'onglet, entrée et sortie d'activité, carte qui devient écran. Akane est une SPA à routeur par hash : `document.startViewTransition()` autour du changement de route. |
| **View Transitions, entre documents** | caniuse (données StatCounter de novembre 2026) : Safari iOS depuis 18.2, Chrome Android pris en charge, Firefox partiel de 144 à 164 ; 89,9 % des utilisateurs couverts. https://caniuse.com/cross-document-view-transitions | Inutile : Akane ne change pas de document. |
| **Animations liées au défilement** (`animation-timeline`) | Firefox 159 les active par défaut en octobre 2026 : **Baseline nouvellement disponible** avec Chrome et Safari (web.dev, « New to the web platform in October », publié le 29 octobre 2026). https://web.dev/blog/web-platform-10-2026 | Oui, avec parcimonie : parallaxe de l'en-tête de Progrès, apparition des quartiers au défilement. Sans JavaScript, sur le fil du compositeur. |
| **Animations déclenchées au défilement** (`animation-trigger`) | Annoncées pour Chrome 145 (billet du 12 décembre 2025, https://developer.chrome.com/blog/scroll-triggered-animations) ; Chrome seulement à ce jour. | Amélioration progressive seulement (avec repli `IntersectionObserver`). |
| **`@starting-style`** | Baseline depuis 2024 (Chrome 117, Safari 17.5, Firefox 129 ; de mémoire, non relu dans cette recherche). Pas de nouveauté dans la période. | Oui : animer l'apparition d'un bloc ou d'une feuille sans JavaScript. |
| **CSS `linear()`** (ressorts en CSS) | Baseline depuis fin 2023 (de mémoire, non relu dans cette recherche). | Oui : nos courbes « ressort » en jetons CSS. |
| **CSS `random()`** | Chrome 156 en octobre 2026 (même page web.dev d'octobre), pas encore ailleurs. | Non (pas encore multi-navigateurs) : le hasard des particules reste en JS ou précalculé. |
| **Motion** (ex-Framer Motion) | Versions 14.11 (9 novembre 2026, gestes pincer et tourner), 14.13 (12 novembre, `mass: "auto"` pour les ressorts de mise en page), 14.14 (13 novembre) ; Motion UI 5.0 le 24 novembre 2026. https://motion.dev/changelog | Pas nécessaire : les animations de mise en page partagées seraient son seul vrai apport, et les View Transitions les couvrent. À réévaluer si l'on veut des gestes physiques (glisser une carte, la lancer). |
| **GSAP** | Entièrement gratuit, plugins compris, depuis le rachat par Webflow (annonce de 2025, https://webflow.com/blog/gsap-becomes-free) ; version 3.15 publiée sur npm. | Pas nécessaire pour l'appli. Utile seulement pour une séquence chorégraphiée longue (prologue du monde) : on peut s'en passer avec la Web Animations API. |
| **Rive** | Runtime web canvas-lite 222 Ko brotli (doc des tailles, https://rive.app/docs/runtimes/runtime-sizes.md) ; fichiers produits dans l'éditeur Rive. | Non : non générable par script, ce qui casse la chaîne « Claude dessine en code ». |
| **Lottie / dotLottie** | Machines d'état intégrées au fichier depuis fin 2025, compression jusqu'à 90 % (billet LottieFiles du 17 décembre 2025, https://lottiefiles.com/blog/inside-lottiefiles/the-lottie-power-stack-2026). | Non : même raison (export After Effects), et plus lent que Rive dans le test cité par R3. |
| **Web Animations API** (`element.animate`) | Stable partout depuis longtemps. | **Oui** : séquences en JavaScript sans bibliothèque (ouverture, lanternes qui s'allument une à une), annulables et pilotées par promesses. |

### PixiJS v8 (rendu 2D WebGL/WebGPU)

- v8.16 (4 février 2026) ajoute un **moteur de rendu Canvas** (repli pour les appareils sans WebGL fiable) ; v8.17 (12 mars 2026) optimise le flou ; juin 2026 (v8.18 et v8.19) : textures depuis du HTML (expérimental, derrière un drapeau de Chrome), export d'un `Graphics` en SVG, options de masque, et un drapeau `transient` qui réduit la bande passante mémoire des GPU mobiles en WebGPU ; **25 « skills » officiels pour les agents de code**, livrés dans le paquet npm (`node_modules/pixi.js/skills/`). https://pixijs.com/blog/june-2026
- 12 novembre 2026 : bêta ouverte de **PixiJS 3D** (une vue 3D à côté du moteur 2D) ; 18 novembre : tutoriel « 3D 101 ». https://pixijs.com/blog (la page du billet lui-même n'a pas pu être lue).
- Pour Akane : le moteur 2D est mûr, se charge en morceau séparé, gère sprites, atlas, filtres de couleur, modes de fusion additifs, `ParticleContainer`, événements de pointeur et élagage hors écran. Les skills officiels réduisent le risque qu'un agent l'utilise mal.

### WebGPU sur Android

- Chrome Android : livré depuis Chrome 121 sur GPU ARM, Qualcomm et Intel avec Android 12 ou plus ; GPU Imagination sur Android 16 depuis Chrome 139 ; **Samsung Xclipse et autres : « à venir »** (wiki d'implémentation gpuweb, lu le 13 novembre 2026, https://github.com/gpuweb/gpuweb/wiki/Implementation-Status). Firefox Android : derrière un drapeau. Safari iOS 26 : activé.
- Chrome 146 (25 février 2026) ajoute le **mode de compatibilité** (WebGPU sur OpenGL ES 3.1 pour le vieux matériel), en commençant par Android, sur demande explicite. https://developer.chrome.com/blog/new-in-webgpu-146
- Conclusion : WebGPU n'est **pas garanti** sur un Android de milieu de gamme (un Galaxy à puce Exynos/Xclipse en est exclu). **WebGL2 reste la cible** ; WebGPU au mieux en option détectée.

---

## 3. Jeux douillets sur le web : ce qui fait « vivant »

Ce qui revient dans les jeux douillets (Animal Crossing, Stardew Valley, A Short Hike, Graveyard Keeper) et dans les démos web citées plus haut :

1. **Le temps réel du joueur** : heure et saison réelles changent la lumière, les sons et les personnages présents. Akane le fait déjà pour le sanctuaire ; c'est à étendre partout (monde, carte, carnet).
2. **Des boucles d'ambiance non synchronisées** : chaque élément a sa propre durée (3,4 s, 3,8 s, 5,2 s, 7 s), pour ne jamais « battre » ensemble. Le README des illustrations l'applique déjà.
3. **Des réactions au joueur** : l'herbe qui s'écarte, l'oiseau qui s'envole quand on approche, le personnage qui tourne la tête. Peu d'éléments, mais qui **répondent**.
4. **De petits secrets** : un chat qui n'apparaît que sous la pluie, un objet qu'on ne trouve qu'à minuit. La curiosité est récompensée par un mot japonais, pas par des points.
5. **Le son d'ambiance** : vent, rivière, cigales, grillons (suzumushi), carillon (fūrin). Synthétisables par Web Audio (bruit filtré, modulation de fréquence), comme les effets de `lib/sfx.js`.
6. **La lumière avant le détail** : halos additifs, vignette douce, dégradés de ciel, ombres au sol.

---

## 4. Budgets de performance sur Android de milieu de gamme

- Référence 2026 d'Alex Russell (novembre 2025, toujours la plus citée) : Galaxy A24 4G (Helio G99), 9 Mbit/s, 100 ms de RTT ; pour viser 3 s, environ 0,3 Mio de JS pour une page légère. https://infrequently.org/2025/11/performance-inequality-gap-2026
- Mesures d'Akane (audit du 5 décembre) : JS principal 130 Ko gzip ; le coût dominant à l'écran est **layout + paint** (593 + 516 ms en 5 s) plus que le JS (493 ms).

Règles retenues pour cette phase (détaillées dans `mouvement.md`) :
- Animer seulement `transform` et `opacity` (et `filter: opacity` jamais), jamais de propriété qui déclenche un layout ; pas de filtre SVG animé.
- **Décor plat, calques vivants** : un décor lourd est aplati en image (WebP généré hors ligne depuis le SVG) et seules les parties animées restent en SVG en ligne. C'est le remède aux 478 rastérisations de l'audit.
- Au plus ~12 boucles infinies visibles par écran ; toutes en pause hors écran (`IntersectionObserver`) et quand l'onglet est caché.
- Monde de jeu : 60 i/s visés, 30 i/s acceptables en mode économie ; boucle de rendu arrêtée quand rien ne bouge ; résolution plafonnée à `min(devicePixelRatio, 2)`.
- Le monde, la carte et leurs dépendances ne sont **jamais** dans le morceau principal.

---

## 5. Recommandation de pile

### (a) Mouvement dans toute l'appli : **CSS + View Transitions + Web Animations API, sans bibliothèque**

- Jetons de durée et de courbe dans `theme/tokens.css` (dont des ressorts en `linear()`), un petit module `lib/motion.js` (environ 150 lignes) : `navigate()` qui enveloppe le changement de route dans `document.startViewTransition` avec des types (`onglet-gauche`, `onglet-droite`, `entrer`, `sortir`), `prefersReducedMotion()`, `pauseOffscreen()`, et une séquence d'ouverture en WAAPI.
- Pourquoi pas Motion ou GSAP : zéro dépendance, rien à charger, tout ce qu'il faut est maintenant Baseline (View Transitions, `@starting-style`, `linear()`, animations liées au défilement). On garde Motion en réserve pour des gestes physiques.

### (b) Carte des quartiers : **SVG en ligne généré par Python + CSS**, sans moteur

- Le dessin de la carte (sanctuaire au centre, 12 quartiers) est un SVG statique écrit par `tools/art/quartiers.py`, aplati en WebP pour le fond ; les **lanternes** (une par mot, environ 706) sont des cercles SVG en ligne colorés par l'état FSRS, avec quelques animations de groupe. 706 cercles sans animation individuelle se peignent sans problème ; le scintillement est porté par 3 ou 4 groupes.
- Pourquoi pas PixiJS ici : la carte est un écran de lecture (taper un quartier, lire des listes), accessible au lecteur d'écran, qui doit s'ouvrir vite depuis Progrès ; le DOM et le SVG gardent les libellés, le focus clavier, le zoom natif.

### (c) Monde de jeu : **PixiJS v8 (WebGL2, repli Canvas), vue de dessus de trois quarts sur grille, personnages en papier découpé, textes en DOM**

- **Vue** : trois quarts de dessus (comme Stardew Valley ou les Zelda 2D), grille orthogonale de 32 px logiques, pas d'isométrique. L'isométrique demande des tuiles en losange, un tri de profondeur plus délicat, des cibles de toucher ambiguës et des accessoires dessinés de biais, plus difficiles à écrire en code ; la vue de trois quarts est celle des scènes actuelles (`scene-village.svg`), donc le trait existant se réutilise.
- **Pourquoi PixiJS plutôt que SVG/DOM** : un monde qui défile avec 300 à 600 objets, une caméra qui suit, des halos additifs, un étalonnage de couleur par heure et des particules fait souffrir le DOM et le SVG (chaque déplacement de caméra repeint tout) ; PixiJS regroupe les sprites en quelques appels GPU, élague hors écran, et sa boucle s'arrête quand rien ne bouge. Il apporte aussi un repli Canvas (v8.16) et des skills officiels pour les agents.
- **Pourquoi pas Canvas2D maison** : faisable pour les sprites, mais il faudrait réécrire atlas, événements de pointeur, tri, filtres de couleur et mode additif. PixiJS les donne testés.
- **Pourquoi pas three.js low-poly** : c'est ce que font les jeux « faits avec Claude » les plus spectaculaires, mais (1) cela casse la direction artistique papier et encre d'Akane et ses 12 avatars vectoriels, (2) le coût GPU et batterie est plus haut sur un Android moyen, (3) les modèles 3D ne se génèrent pas avec `kit.py`. Le style papier en 2D, bien éclairé, sera plus beau **pour Akane** qu'un 3D générique.
- **Chaîne d'images** : Python (`tools/art/monde/`, sur la base de `kit.py`) écrit des SVG d'accessoires, de façades et de tuiles ; PixiJS les charge comme textures (il rastérise le SVG à la résolution demandée) ; plus tard, un script les assemble en atlas WebP via le Chrome déjà utilisé par `render.py`. Les **avatars** réutilisent les 12 SVG existants : corps, foulard (calque séparé teinté par `sprite.tint`, donc les 8 couleurs sans 8 fichiers) et accessoire posé sur `avatar-anchors.json`.
- **Textes, choix et furigana en DOM** par-dessus le canevas : on réutilise `Segments`, la glose de `reader.js`, `ListenWord`, `Choice.jsx` et leur accessibilité. Le canevas ne porte que l'image.
- **Présence multijoueur** : interrogation toutes les 4 s comme la place (`GET /api/place`), pas de WebSocket ni de SSE : un seul worker uvicorn, Cloudflare et le SSO devant, pods endormis la nuit, et quelques joueurs seulement. Le client interpole les positions entre deux réponses : à 4 s d'intervalle, un voisin qui marche « glisse » d'un point à l'autre, ce qui suffit pour une présence calme.

### Ce qui est réaliste pour être « impressionnant » sans dessin à la main

Réaliste en quelques semaines : un village en papier découpé éclairé selon l'heure et la saison réelles, des lanternes qui s'allument avec les mots retenus, des particules et du vent, des personnages qui sautillent, se retournent, clignent et réagissent, une caméra douce, des transitions d'écran fluides, des sons d'ambiance synthétisés, et beaucoup de petits secrets.
Pas réaliste sans dessinateur : des cycles de marche détaillés image par image, des expressions faciales riches pour chaque réplique, des décors peints. Le style papier est choisi précisément pour que leur absence soit une **qualité** du style, pas un manque.

---

## 6. Sources (dates telles que lues)

| Source | Date | URL |
|---|---|---|
| web.dev, « New to the web platform in October » (Firefox 159 : animations liées au défilement, Baseline ; Chrome 156 : `random()`) | 29 octobre 2026 | https://web.dev/blog/web-platform-10-2026 |
| web.dev, « New to the web platform in September » (rien sur View Transitions ni WebGPU ce mois-là) | 2 octobre 2026 | https://web.dev/blog/web-platform-09-2026 |
| caniuse, View Transitions entre documents (données StatCounter de novembre 2026) | lu le 5 décembre 2026 | https://caniuse.com/cross-document-view-transitions |
| web.dev, View Transitions dans le document Baseline | 16 octobre 2025 | https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available |
| Chrome, animations déclenchées au défilement (Chrome 145) | 12 décembre 2025 | https://developer.chrome.com/blog/scroll-triggered-animations |
| Motion, journal des versions (14.11 à 14.14, Motion UI 5.x) | 9 au 26 novembre 2026 | https://motion.dev/changelog |
| Webflow, GSAP entièrement gratuit | 2025 | https://webflow.com/blog/gsap-becomes-free |
| PixiJS, blog (v8.16 Canvas, v8.17, juin 2026, PixiJS 3D le 12 novembre 2026, « 3D 101 » le 18 novembre 2026) | février à novembre 2026 | https://pixijs.com/blog ; https://pixijs.com/blog/june-2026 |
| Chrome, « New in WebGPU 146 » (mode de compatibilité sur Android) | 25 février 2026 | https://developer.chrome.com/blog/new-in-webgpu-146 |
| gpuweb, état des implémentations (Android : ARM, Qualcomm, Intel depuis Chrome 121 ; Xclipse à venir) | lu le 13 novembre 2026 | https://github.com/gpuweb/gpuweb/wiki/Implementation-Status |
| VR.org, WebGPU Baseline en 2026, three.js `WebGPURenderer` | 6 mai 2026 | https://vr.org/articles/webgpu-baseline-2026-three-js-webxr-default |
| promptshipped, 23 jeux faits avec Claude | 19 octobre 2026, revu le 2 décembre 2026 | https://www.promptshipped.com/guides/games-built-with-claude |
| KuCoin News, FPS de Claude Opus 5 sans asset | 28 juillet 2026 | https://www.kucoin.com/news/flash/claude-opus-5-builds-playable-web-fps-in-browser-with-no-external-assets |
| Cinevva, comparatif des générateurs de sprites IA | 4 septembre 2026, mis à jour le 8 novembre 2026 | https://app.cinevva.com/fr/guides/ai-pixel-art-generators |
| LottieFiles, « The Lottie Power Stack 2026 » | 17 décembre 2025 | https://lottiefiles.com/blog/inside-lottiefiles/the-lottie-power-stack-2026 |
| Rive, tailles des runtimes | sans date | https://rive.app/docs/runtimes/runtime-sizes.md |
| Graveyard Keeper, effets graphiques | 23 octobre 2018 | https://www.gamedeveloper.com/programming/graveyard-keeper-how-the-graphics-effects-are-made |
| Alex Russell, « Performance inequality gap 2026 » | novembre 2025 | https://infrequently.org/2025/11/performance-inequality-gap-2026 |
| SVGenius et UniSVG (génération de SVG par des modèles) | 2025 | https://arxiv.org/abs/2506.03139 ; https://arxiv.org/pdf/2508.07766 |

Pages non lues malgré la tentative : le billet « Introducing PixiJS 3D » et le récapitulatif web.dev de novembre 2026 (erreur du site).
