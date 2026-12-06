# Mouvement et vie : une appli qui respire

Conception du 5 décembre 2026. But : qu'Akane paraisse **vivante et accueillante** dès l'ouverture, entre les onglets, à l'entrée d'une activité, avec de petits détails à découvrir, sans jamais ralentir l'apprenant ni le téléphone. Pile retenue : CSS, View Transitions, Web Animations API, sans bibliothèque (justification : `etat-de-l-art.md`, section 5a). Lore des comportements : `bible-lore.md`.

## 1. Principes

1. **Le mouvement a un sens** : il dit d'où vient un écran (continuité), confirme un geste (retour), ou montre que le monde vit (ambiance). Jamais de mouvement décoratif sur un écran de travail (la carte de séance reste calme).
2. **Il n'attend personne** : une animation d'interface dure au plus 400 ms et ne bloque aucune interaction ; tout ce qui dure plus (ouverture, cérémonies) se **saute** d'un toucher.
3. **Il se coupe** : sous `prefers-reduced-motion: reduce`, plus de déplacement ni de boucle ; seuls des fondus de 120 ms au plus restent (déjà la règle de `base.css` et des SVG d'art).
4. **Il ne coûte rien** : `transform` et `opacity` seulement, pause hors écran, au plus ~12 boucles visibles par écran, 60 i/s visés sur un Android moyen (section 7).
5. **Il est désynchronisé** : chaque boucle a sa propre durée (déjà 3,4 s, 3,8 s, 5,2 s, 7 s dans les SVG), pour que rien ne « batte » ensemble.
6. **Il suit l'heure et la saison réelles**, comme le sanctuaire aujourd'hui.

## 2. Jetons (`frontend/src/theme/tokens.css`)

```css
:root {
  /* Durées */
  --dur-instant: 80ms;    /* appui (existant : --transition-fast) */
  --dur-short: 160ms;     /* bascule, apparition d'une marque */
  --dur-medium: 240ms;    /* changement d'onglet, feuille qui monte */
  --dur-long: 320ms;      /* entrer dans une activité */
  --dur-ceremony: 900ms;  /* lever du rideau, sceau, queue de Kon (sautable) */

  /* Courbes */
  --ease-out: cubic-bezier(0.2, 0.8, 0.2, 1);
  --ease-in: cubic-bezier(0.5, 0, 0.75, 0);
  --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);
  /* Ressort doux (dépassement d'environ 6 %), en linear() */
  --ease-spring: linear(0, 0.18 8%, 0.6 20%, 0.92 33%, 1.04 45%, 1.06 52%, 1.02 66%, 0.995 80%, 1);
  /* Papier qui se pose : arrive vite, se pose lentement */
  --ease-paper: cubic-bezier(0.16, 1, 0.3, 1);

  /* Distances */
  --move-small: 6px;
  --move-medium: 24px;
}

@media (prefers-reduced-motion: reduce) {
  :root { --dur-short: 1ms; --dur-medium: 120ms; --dur-long: 120ms; --dur-ceremony: 1ms; --move-small: 0px; --move-medium: 0px; }
}
```

Ces jetons remplacent les durées en dur des feuilles CSS au fil des PR (pas de grand ménage d'un coup).

## 3. L'ouverture (du premier pixel à l'Accueil)

L'audit mesure 0,5 à 2,9 s avant un Accueil complet, avec des blocs qui sautent (CLS 0,12 à 0,33). Le mouvement ne doit pas masquer ce problème mais **en profiter une fois réglé** (Accueil agrégé `GET /api/home` et dernier état gardé en `localStorage`, recommandés par l'audit).

**Étape 0, sans JavaScript (0 ms)** : `index.html` contient un écran de papier inline : fond `--paper`, un petit torii vermillon et 茜 en tracé SVG (pas de police), centrés. Rien ne bouge. Coût : moins de 1 Ko.

**Étape 1, Accueil prêt (données du cache ou du réseau)** :
- **Première ouverture du jour de Paris** : le « lever du rideau » (900 ms, sautable).
  1. 0 à 300 ms : deux panneaux de shoji (papier, croisillons d'encre) couvrent l'écran puis glissent vers les côtés (`translateX`, `--ease-paper`).
  2. 200 à 600 ms : la scène du sanctuaire passe de la pénombre à sa lumière (calque sombre dont l'opacité descend).
  3. 400 à 800 ms : les lanternes de la semaine s'allument une à une (60 ms d'écart, `glow` en opacité), le son `lantern` si l'audio est déjà réveillé.
  4. 600 à 900 ms : Kon lève la tête et remue une oreille ; la bulle de salutation (おはよう, こんにちは, こんばんは) s'ouvre en ressort.
- **Ouvertures suivantes du même jour** : un fondu et une légère montée (`opacity` 0 à 1, `translateY(6px)` à 0) en 240 ms. Rien d'autre.
- **Après une pause de plus de 5 jours** : le rideau, puis Kon **accourt** depuis le bord (pas de reproche, juste de la joie) et la carte « Ce qui s'est estompé » de la carte des quartiers.
- **Sauter** : tout toucher, clic ou touche termine la séquence (`animation.finish()` sur les animations WAAPI en cours). L'Accueil est interactif **pendant** la séquence (les boutons sont sous les panneaux qui s'écartent, `pointer-events: none` sur les panneaux).
- **Jamais d'attente** : si les données ne sont pas prêtes, le rideau s'ouvre quand même sur un Accueil aux hauteurs réservées ; les blocs se remplissent en fondu sans rien pousser.
- **Mouvement réduit** : pas de rideau, fondu de 120 ms.

Code : `frontend/src/lib/opening.js` (séquence WAAPI, mémoire du jour dans `localStorage` `akane.opened`), appelé par `Home.jsx` au premier rendu ; panneaux de shoji en CSS (`components/Shoji.jsx`, `Shoji.css`), pas d'image.

## 4. Naviguer

### 4.1 Changer d'onglet

- **View Transitions dans le document** (Baseline) : le routeur enveloppe la mise à jour de la route dans `document.startViewTransition()`, avec un type selon le sens : `onglet-droite` si l'onglet cible est à droite, `onglet-gauche` sinon.
- Effet (240 ms) : l'ancien écran glisse de 24 px vers le côté opposé et s'efface, le nouveau arrive de 24 px et apparaît ; l'en-tête (kanji et sous-titre) fait un fondu enchaîné ; la barre d'onglets ne bouge pas (`view-transition-name: tabbar`) et sa **marque vermillon** (un petit trait sous l'onglet actif) glisse d'un onglet à l'autre (`view-transition-name: tab-mark`).
- Le défilement de chaque onglet est gardé (retour au même endroit).
- Sans prise en charge des types : attribut `data-nav` sur `<html>` lu par le CSS ; sans View Transitions du tout : changement instantané (aucun repli JS lourd).

### 4.2 Entrer dans une activité et en sortir

Activités : séance, histoire, dojo, scène, jumeaux, écrire, JLPT, veillée, monde.
- **Entrer (320 ms)** : l'élément touché (bouton de séance, carte d'histoire, ema) porte un `view-transition-name` temporaire ; il **s'agrandit** jusqu'à devenir l'en-tête de l'activité (morphing de la View Transition), le reste de l'Accueil recule (échelle 0,97, opacité 0,6), la barre d'onglets descend hors de l'écran. Pour la séance : le gros bouton vermillon devient la barre de séance où Kon commence son chemin (`KonTrail`).
- **Sortir (220 ms)** : l'inverse ; la barre d'onglets remonte ; si la séance vient d'être finie, le bouton revient en « Faite pour aujourd'hui » avec la lanterne du jour qui s'allume (cérémonie de 900 ms, son `lantern`).
- **Monde** : entrée particulière : le noren de la porte s'écarte (deux bandes de tissu indigo qui se séparent en `scaleX` depuis le milieu), puis fondu sur le village.
- **Morceaux non chargés** : la transition attend le morceau au plus 400 ms (`update` asynchrone) ; au-delà, l'écran d'attente actuel s'affiche, la transition ne bloque jamais.

### 4.3 Retour

Le geste retour d'Android et la flèche retour jouent la sortie dans le bon sens (type `retour`), y compris dans les sous-écrans (Bilan, kanji).

## 5. Micro-interactions

| Geste | Mouvement | Son (`lib/sfx.js`) |
|---|---|---|
| Appui sur un bouton | existant : décalage 2 px et ombre réduite (80 ms) | `tap` |
| Carte retournée | rotation `rotateY` 420 ms, `--ease-in-out`, la face cachée change à mi-course | `flip` |
| Bonne réponse | coche tracée (`stroke-dashoffset`, 200 ms), pastille verte en ressort, Kon saute sur son chemin | `ok` |
| Mauvaise réponse | 3 oscillations de 3 px en 240 ms (douces, jamais punitives), croix tracée | `ko` |
| Boutons FSRS | une goutte d'encre s'étale depuis le point touché (cercle qui grandit et s'efface, 300 ms) | `again`, `hard`, `good`, `easy` |
| Sceau obtenu | existant (`Seal`) : le hanko tombe, rebondit, l'encre apparaît | `seal` |
| Chiffre qui change (mots retenus) | défilement des chiffres (400 ms, chiffres tabulaires), **seulement** si la valeur a changé depuis la dernière visite | aucun |
| Feuille ou fiche qui s'ouvre | montée depuis le bas avec `@starting-style`, `--ease-paper`, 240 ms ; voile en fondu | aucun |
| Interrupteur (Labo, réglages) | pastille qui glisse en ressort | `tap` |
| Liste qui apparaît | décalage de 30 ms entre les 8 premiers éléments, à la première visite de l'écran seulement | aucun |
| Omikuji, ema | existants | `omikuji`, `ema` |

Règle : jamais plus d'un son par geste ; jamais de son sur un changement d'onglet.

## 6. La vie ambiante

### 6.1 Ce qui vit, écran par écran

| Écran | Vie ambiante | Ce qui reste immobile |
|---|---|---|
| **Accueil** | Sanctuaire : brume du matin, shide qui ondulent, particules de saison (pétales au printemps, lucioles les soirs d'été, feuilles d'érable en automne, neige en hiver), lanternes qui vacillent la nuit, un oiseau qui traverse le ciel toutes les 40 à 90 s le jour (une chauve-souris l'été au crépuscule), Kon et ses comportements (6.2) | Le bouton de séance, la progression, les cartes |
| **Histoires** | Couvertures : un léger balancement de l'objet-souvenir de chaque conteur au survol ou au toucher (pas en boucle) | La liste |
| **Progrès, carte des quartiers** | Lanternes qui respirent selon leur état (`quartiers.md`), brume sur les quartiers non visités | Chiffres et textes |
| **Village** | Avatars qui respirent et clignent (déjà dans les SVG), guirlande de lanternes, un nuage lent | Cartes des voisins |
| **Séance** | Seulement `KonTrail` (Kon avance et réagit) | Tout le reste : c'est l'écran de travail |
| **Lecteur d'histoire** | Rien pendant la lecture ; à la fin, l'objet-souvenir s'illumine | Le texte |
| **Dojo** | Une onde d'encre à chaque son joué | |
| **Labo** | Le ballon du Labo fait une bulle de temps en temps (icône de l'onglet) | |

### 6.2 Kon vivant

Pour que Kon puisse réagir, il doit être un **calque séparé** de la scène (section 7.2). Ses comportements sont choisis par une petite machine d'état pure (`frontend/src/lib/konIdle.js`, testée), toutes les 8 à 15 s (hasard semé par le jour), parmi ceux que les conditions permettent :

| Comportement | Condition | Animation |
|---|---|---|
| Cligner, remuer l'oreille, respirer | toujours | existantes (SVG) |
| Regarder une lanterne | soir et nuit | tête tournée 6°, 2 s |
| Bâiller | après 22:00 | bouche, oreilles basses, 1,5 s |
| Dormir en boule | 0:00 à 5:00 | pose couchée, « z » qui montent ; toucher le réveille : 「…コン？」 |
| Chasser un papillon | printemps, jour | papillon qui passe, Kon tourne la tête et saute une fois |
| Éternuer | hiver, au 5e toucher d'affilée | 「くしゅん！」 (mot glosé au toucher) |
| Tenir une feuille en parapluie | jour de pluie du village | pose alternative |
| Boire le thé | séance du jour faite | pose `kon-done` (existante) |
| Accourir | première ouverture après plus de 5 jours | traverse la scène et remue la queue vite |
| Tamponner | un sceau tombé aujourd'hui | pose `kon-stamp` (existante), une fois |
| Montrer sa deuxième ombre | 200 mots retenus ou plus | l'ombre au sol a deux queues (présage, `bible-lore.md`) |

Toucher Kon reste ce qu'il est (コン！ et une anecdote) ; chaque comportement rare découvert peut entrer dans « Mes découvertes ».

### 6.3 La météo du village

Une **météo de fiction**, pas la vraie (aucun service externe) : tirée d'une graine (jour de Paris) avec des probabilités par saison (pluie fréquente en juin, la saison des pluies ; neige possible de décembre à février ; ciel clair en automne). Calculée par le serveur (`services/village_weather.py`), renvoyée par l'Accueil agrégé et par le monde, pour que le sanctuaire, la carte et le monde aient la **même** météo le même jour. Le texte l'assume : 「きょうの むらは あめ」 (« Au village, aujourd'hui, il pleut »). Effets : pluie (traits fins en `translateY`, 12 au plus), neige, brume, vent fort (shide et feuilles plus vifs).

### 6.4 Sons d'ambiance

- Sur l'Accueil : **pas** de fond sonore par défaut (on ouvre l'appli partout, dans le métro). Seuls les sons de geste existants.
- Dans le monde : fond synthétisé (vent, rivière, oiseaux, cigales, grillons, fūrin), voir `monde.md`, section 11.
- Cohérence : un seul `AudioContext` partagé (celui de `sfx.js`) ; tout se tait sous la voix japonaise (`lib/audio.js`) ; tout se tait si `sound_effects` est éteint ; quand le lecteur de musique joue (prévu dans `main`, `public/music/`), le fond d'ambiance s'arrête et les sons de geste restent.

## 7. Performance

### 7.1 Règles

- Propriétés animées : `transform`, `opacity` (et `stroke-dashoffset` pour de petits tracés). Jamais `width`, `height`, `top`, `left`, `box-shadow` en boucle, ni `filter` SVG animé.
- `will-change` posé au début d'une transition et retiré à la fin (`lib/motion.js`), jamais dans une feuille de style permanente.
- Au plus 12 boucles infinies visibles par écran. Les particules : 8 à 14 éléments DOM, réutilisés (pas de création en boucle).
- **Pause hors écran** : un `IntersectionObserver` (`usePauseOffscreen`) ajoute `.is-paused` aux conteneurs animés sortis de l'écran (`animation-play-state: paused` sur les descendants) ; `visibilitychange` met tout en pause onglet caché.
- Listes longues : `content-visibility: auto` (Bilan, kanji, pièges).
- Budget mesuré (trace Chrome, CPU ×4, 390 px) : Accueil au repos sous 5 % de thread principal et moins de 30 ms de Paint par seconde ; aucune image de plus de 16 ms pendant une transition d'onglet ; vérification sur le téléphone de Brian (`chrome://inspect`) avant d'étendre.

### 7.2 Décor plat, calques vivants

L'audit mesure 478 rastérisations et 516 ms de Paint en 5 s pour le sanctuaire : tout le SVG (60 à 100 Ko) est repeint parce que de petites parties bougent.
- `tools/art/scenes.py` écrit en plus, pour chaque scène, un **fond aplati** `scene-<saison>-<heure>-bg.webp` (rendu à 2× par Chrome, comme `render.py` ; environ 40 à 80 Ko) et un **calque vivant** `scene-<saison>-<heure>-live.svg` qui ne contient que ce qui bouge (shide, brume, feuilles, lanternes) ; Kon devient un calque à part (l'avatar `kon-a` et ses poses), positionné sur les marches.
- Le composant `Shrine` empile : image de fond (`<img decoding="async">`), calque vivant, Kon, particules. Chaque calque animé a `contain: paint` et sa propre couche de composition seulement pendant qu'il bouge.
- Même principe pour la place du village (`scene-village`) et la carte des quartiers.

**Fait le 6 décembre 2026** (deuxième passe de fluidité, `docs/qualite-de-service.md`, « Décor plat ») autrement que prévu : `tools/art/flatten.py` découpe chaque scène de l'Accueil avec le code même de `lib/artLayers.js` (dans Chrome), fait descendre chaque élément fixe sous les parties mobiles qui ne le recouvrent jamais (ce qui garde l'ordre de peinture partout où deux choses se chevauchent, d'où une image identique à l'œil), et range le fond plat, les quelques pièces restantes et les pièces des parties mobiles (Kon compris) dans un atlas WebP par densité. `components/FlatScene.jsx` les empile sans SVG ni mesure dans la page. Kon reste un calque du dessin, pas encore l'avatar à part de M4 ; la place du village et la carte des quartiers restent à faire.

## 8. Implémentation

### 8.1 Fichiers

- `frontend/src/theme/tokens.css` : jetons (section 2).
- `frontend/src/theme/motion.css` : règles des View Transitions (`::view-transition-old/new(root)`, `tab-mark`, types), `@keyframes` communes (`rise`, `fade`, `ink-drop`, `shake-soft`), `.is-paused`.
- `frontend/src/lib/motion.js` (environ 150 lignes, testé) : `reducedMotion()`, `withTransition(update, type)` (View Transition avec repli), `useNavDirection()` (ordre des onglets de `TabBar.TABS`), `usePauseOffscreen(ref)`, `addWillChange(el, props)`.
- `frontend/src/router.js` : `go()` et le gestionnaire de `hashchange` passent par `withTransition` avec le bon type (onglet, entrer, sortir, retour), en appelant `flushSync` pour que React rende dans la capture.
- `frontend/src/lib/opening.js`, `components/Shoji.jsx` : l'ouverture (section 3).
- `frontend/src/components/Ambient.jsx` : particules de saison et météo (props : `season`, `daypart`, `weather`, `density`) ; utilisée par `Shrine`, la carte et le village.
- `frontend/src/lib/konIdle.js` et `components/KonLive.jsx` : comportements de Kon (6.2).
- `backend/app/services/village_weather.py` : météo de fiction (6.3), testée (même jour, même météo).

### 8.2 PR

**M1, « Les fondations »** : jetons, `motion.css`, `lib/motion.js`, View Transitions des onglets (glissé et marque vermillon) et de l'entrée et la sortie des activités (bouton de séance vers la barre de séance, carte d'histoire vers l'en-tête). Critères : `make check` ; sous mouvement réduit, aucun déplacement ; navigateur sans View Transitions : navigation identique à aujourd'hui ; pas d'image de plus de 16 ms pendant une transition (trace CPU ×4) ; aucune dépendance ajoutée.

**M2, « L'ouverture »** : écran de papier inline dans `index.html`, lever du rideau une fois par jour, fondu les autres fois, saut par toucher. Dépend de l'Accueil sans sauts (audit : `GET /api/home`, cache local, hauteurs réservées). Critères : CLS de l'Accueil sous 0,05 ; l'Accueil est interactif pendant le rideau ; la séquence ne joue qu'une fois par jour de Paris.

**M3, « Décor plat, calques vivants »** : fonds aplatis et calques vivants générés par `scenes.py`, `Shrine` en calques, `usePauseOffscreen`. Critères : Paint de l'Accueil au repos divisé par au moins 3 par rapport à l'audit ; scènes identiques à l'œil (capture comparée) ; `git status` propre après régénération.

**M4, « La vie »** : `Ambient` (particules et météo de fiction), `KonLive` et ses comportements, micro-interactions de la section 5 (goutte d'encre, chiffres qui défilent, coche tracée). Critères : tests de `konIdle.js` (conditions d'heure, de saison, de pause) et de la météo ; au plus 12 boucles visibles (test de comptage dans le DOM de l'Accueil) ; tout coupé sous mouvement réduit.
