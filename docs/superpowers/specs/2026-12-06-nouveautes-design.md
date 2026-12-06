# Les nouveautés : ce qui change dans Akane, version par version

Date : 2026-12-06. Demande de Brian : « l'appli évolue vite, je veux voir dans l'appli ce qui est nouveau ».

## Ce que voit l'apprenant

- `#/nouveautes` (`screens/News.jsx`, son propre chunk, textes dans `i18n/news.js`), sous Moi (entrée « Les
  nouveautés » avec, en pastille, le nombre d'entrées pas encore vues) et depuis l'accueil.
- Une liste par version, la plus récente en haut : « Version 0.28.0 · 6 décembre », puis une carte de papier par
  entrée avec sa nature en toutes lettres (« Nouveau », « À tester », « Correction », « Japon » : jamais la couleur
  seule), son titre, deux à quatre phrases courtes, et selon l'entrée :
  - « Essayer » : la route de l'appli où l'essayer (`link`). Une route que cette version de l'appli ne connaît pas
    n'est pas dessinée (`parsePath`) ;
  - l'interrupteur de l'expérience du Labo correspondante (`labo`), le même réglage que dans Expériences
    (`PATCH /api/me/settings` `flags`) ;
  - une offre (`action`), tirée d'un petit registre (`ACTIONS` de `lib/news.js`), dessinée seulement quand le compte y
    a droit et que l'écran existe.
- Les entrées encore jamais vues portent « Pour toi, c'est nouveau » pendant cette visite. Ouvrir l'écran les marque
  toutes vues sur le serveur : l'accueil et Moi n'en parlent plus, sur tous les appareils.
- Accueil : quand il y a des entrées non vues, une petite étiquette de papier tout en bas, « 新 Quoi de neuf ·
  3 nouveautés », qui mène à l'écran. Rien d'autre : pas de pastille rouge, pas de notification, pas de compte à
  rebours, aucune culpabilité si on ne l'ouvre pas.

## Contenu

`backend/content/news.json` : `{_doc, entries: [...]}`, la plus récente d'abord. Chaque entrée :

| champ | règle |
| --- | --- |
| `id` | `^[a-z0-9-]+$`, unique |
| `date` | jour ISO `AAAA-MM-JJ` |
| `version` | semver `X.Y.Z`, la version qui la livre |
| `kind` | `nouveau`, `a_tester`, `correction`, `japon` |
| `title_fr/en` | 70 caractères au plus |
| `text_fr/en` | 2 à 4 phrases courtes (20 à 420 caractères) |
| `link` | facultatif, une route `#/...` |
| `labo` | facultatif, un interrupteur du Labo (`FLAGS` de `schemas/events.py`) |
| `action` | facultatif, une offre connue (`ACTIONS` de `app/content/news.py`) |

`app/content/news.py` la vérifie dans la synchro du contenu (une erreur arrête la mise en production) : schéma strict,
pas de tiret long, ids uniques, dates et versions qui ne remontent jamais en descendant la liste. Le test du front
(`lib/news.test.js`) vérifie chaque `link` contre le routeur et les ids d'actions contre ceux du serveur.

Les entrées `japon` disent une date ou un fait de culture japonaise exact et proche (la première : おおみそか, le
31 décembre). Les fêtes sur l'accueil viennent de la branche `calendrier` ; une entrée pourra plus tard pointer vers
son écran.

## Serveur

- `users.news_seen` (JSON, la liste des ids vus ; migration `0037` chaînée sur `0036`, additive, l'ancienne version
  ne la lit pas). Une liste d'ids plutôt qu'une date « vu jusqu'au » : plusieurs versions sortent le même jour, et une
  entrée ajoutée après coup pour une version déjà vue doit compter comme nouvelle.
- Une entrée datée du jour de création du compte ou avant ne compte jamais comme nouvelle : un nouveau venu n'est pas
  accueilli par tout l'historique.
- `GET /api/news` : `{entries: [{id, date, version, kind, title_fr, text_fr, link, labo, action, new}], unseen}`,
  textes dans la langue de la requête (noms `_fr` gardés, comme partout).
- `POST /api/news/seen` : toutes les entrées du fichier vues -> `{unseen: 0}`. La liste garde les ids du fichier et au
  plus 20 ids qu'il n'a pas (ceux d'une version plus récente, lus par un pod encore sur l'ancienne pendant une mise en
  production) : bornée, et rien n'est écrit quand rien ne change.
- `GET /api/me` gagne `news_unseen`, donc aussi le `me` de `GET /api/home` : le fichier est en mémoire, les ids sur
  la ligne de l'utilisateur déjà lue, aucune requête SQL de plus. Un fichier cassé ne casse jamais `/me` (0).
- Budget QoS : `GET /api/news` 50 ms, 4 requêtes.

## Accueil et mise en page (CLS)

L'étiquette est le dernier élément de `main.home` : elle arrive avec la même réponse que les autres blocs (le `me`
de `GET /api/home`, ou celui gardé sur l'appareil) et rien n'est dessous, donc elle ne déplace jamais rien. Après
l'ouverture de l'écran, la réponse gardée de l'accueil oublie son compte (`forgetHomeCount`), pour que l'étiquette ne
réapparaisse pas en revenant. Mesure : `make qos-browser`, CLS 0 (voir la PR).

## Actions

Registre `ACTIONS` dans `lib/news.js` (front) et `app/content/news.py` (ids permis). `level_offer` (« Indiquer mon vrai
niveau ») vient du parcours débutants (branche `debutants`) : son `GET /api/me` dit `level_offer: true` quand l'offre
tient. L'action n'est dessinée que si ce champ vaut exactement `true` et que le routeur a une route nommée
`bienvenue` pour `#/bienvenue` (un repli, une redirection ou une autre route ne suffisent pas). État de `debutants` au
6 décembre : pas de route `#/bienvenue` ; l'offre s'accepte par `POST /api/me/level-offer {action: accept}`, qui ouvre
l'écran d'arrivée. Quand la branche arrive : faire de l'action un bouton qui appelle cette route (ou ajouter
`#/bienvenue` qui le fait), ajuster `ACTIONS.level_offer`, et ajouter l'entrée du parcours débutants avec
`action: "level_offer"`. Les deux branches ont une migration `0037` chaînée sur `0036` : la seconde à arriver se
rechaîne sur la première.

## Processus de version

Chaque PR qui change quelque chose de visible ajoute ou met à jour une entrée pour la prochaine version (AGENTS.md).
Au moment du tag, l'entrée porte la version taguée ; si une PR arrive après un tag, son entrée passe à la version
suivante.
