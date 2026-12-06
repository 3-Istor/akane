# Écrire, le parcours (design)

Date : 2026-12-06. Branche `ecrire-parcours`. Suite de `2026-12-03-ecrire-design.md` (Écrire pour de vrai) et de
`2026-12-03-ecrire-progressif-design.md` (Écrire, pas à pas), même interrupteur du Labo `writing`.

## La demande

Brian veut que l'écriture fasse partie de la séance du jour, dosée, et qu'elle suive un chemin du simple au
complexe :

1. L'écriture dans la séance, au plus 15 minutes par jour, toujours sautable d'un geste (« Pas maintenant »,
   « Pas ici » quand il n'est pas en position d'écrire), sans jamais bloquer la fin de la séance ; et rejouable
   depuis Pratiquer.
2. Un parcours en trois marches :
   - les kanji un par un, du plus simple au plus complexe (peu de traits, composants les plus rentables d'abord) ;
   - des expressions toutes faites et des onomatopées courantes (がんばって, いらっしゃいませ, どきどき, ぺらぺら...) ;
   - les phrases des histoires lues, plus visibles, une fois leurs mots connus.
3. Dans le créneau du jour : d'abord les cartes d'écriture dues (FSRS), puis quelques éléments nouveaux du
   parcours (kanji, puis une expression, puis une phrase), jusqu'au budget de temps (15 min par défaut, réglage
   0 = jamais, 5, 10, 15), avec « J'arrête ici » à tout moment.

## Pourquoi doser (sources vérifiées)

- Écrire à la main aide surtout à retenir la FORME des caractères ; taper aide surtout la lecture ; pas de
  différence pour le sens : Sugaya (2025), *Comparing the Effects of Handwriting and Typing on Kanji Learning:
  Results from a Preliminary Study*, The Journal of Japanese Language Education Methods 32(1), 84-85,
  doi:10.19022/jlem.32.1_84 (pilote, 5 apprenants sans kanji, intra-sujets, post-test immédiat). Déjà cité dans
  `docs/research/idees-recherche.md`.
- Donc l'écriture sert un but précis (savoir écrire), pas la lecture ni le sens que les cartes de la séance
  travaillent déjà : un créneau court, après les cartes, qu'on saute sans rien perdre. Le reste des sources
  (Guan et al. 2011, Roediger et Karpicke 2006, Skinner et al. 1997) est dans les deux designs précédents.

## Les éléments écrits

Une carte d'écriture par élément et par apprenant dans `writing_cards` (FSRS de l'appli, comme avant). Deux
nouvelles sortes de clés s'ajoutent à `w:<slug>` et `s:<story>:<n>` :

- `k:<kanji>` : un kanji d'Akane (`backend/content/kanji/kanji.json`), écrit seul dans une case ;
- `e:<id>` : une expression du paquet `backend/content/writing/expressions.json`.

Aucune migration pour les cartes : la colonne `key` (300) les prend. L'ancienne version ne lit que `w:%` (dictée)
ou des clés qu'on lui envoie : elle ignore les nouvelles.

### Étapes (`WRITING_STEPS`, `frontend/src/lib/writing.js`)

| stade      | kanji                          | mot                | expression       | phrase           |
|------------|--------------------------------|--------------------|------------------|------------------|
| `new`      | 2 tracés (ordre des traits), 2 de mémoire | 3 tracés, 2 de mémoire | 2 tracés, 1 de mémoire | 1 tracé, 1 de mémoire |
| `learning` | 1 de mémoire                   | 1 de mémoire       | 1 de mémoire     | 1 de mémoire     |
| `review`   | 1 de mémoire                   | 1 de mémoire       | 1 de mémoire     | 1 de mémoire     |

Un kanji n'a qu'une case : deux tracés suffisent, et pendant les tracés la carte de l'énoncé montre l'ordre des
traits (`StrokePlayer`, KanjiVG). « Plusieurs tours si besoin » : après la note, un élément dont la carte revient
dans les 10 minutes (À revoir ou Difficile en apprentissage) est remis en fin de file du créneau, une fois au plus.
Le malus de l'ombre est le même (au plus Difficile en apprentissage, À revoir en révision, appliqué par le serveur).

L'énoncé d'un kanji de mémoire : son mot-clé, ses lectures, et un mot d'Akane qu'il écrit (le sien d'abord) où il
est remplacé par un carré (「□語」 にほんご, japonais). Jamais le kanji lui-même avant la réponse.

## Le parcours des kanji

Le vivier : les kanji des mots que l'apprenant a dans ses révisions (`met_kanji`), dans l'ordre du parcours :

1. **palier** de l'atelier des composants, s'il existe (voir plus bas), sinon 0 pour tous ;
2. **tranche de traits** : 1-4, 5-7, 8-10, 11 et plus ;
3. **rentabilité des composants** : la somme, sur ses composants (KanjiVG), du nombre de kanji d'Akane qui les
   contiennent ; la plus grande d'abord (un kanji fait de pièces qui reviennent partout passe devant) ;
4. nombre de traits, puis l'ordre du fichier.

Calculé une fois par processus (`app/services/writing_path.py`, `kanji_rank`). Au plus 2 kanji nouveaux par jour
de Paris (cartes `k:` créées aujourd'hui comptées).

### Le crochet de l'atelier des composants

L'atelier des composants (branche `atelier-composants`) n'est pas encore sur `main`. Le parcours lit
`backend/content/kanji/atelier.json` s'il existe et a la forme `{"paliers": [{"components": [...]}, ...]}`
(un composant : une chaîne ou `{"c": "亻"}`) : le palier d'un kanji est le plus haut palier de ses composants
(un composant qui n'est dans aucun palier compte pour le palier suivant le dernier), donc un kanji vient après
que tous ses composants ont été appris. Un fichier absent ou d'une autre forme : palier 0 pour tous, sans erreur
(`palier_of` dans `writing_path.py`, la seule fonction à adapter si la forme finale diffère).

## Les expressions et onomatopées

`backend/content/writing/expressions.json`, écrit à la main pour Akane, lu à l'exécution, validé par
`app/content/expressions.py` et la synchronisation du contenu (une erreur arrête la mise en production) :

```json
{"expressions": [{"id": "itadakimasu", "kind": "phrase" | "mimetic",
  "tokens": [{"t": "いただきます"}], "meaning_fr": "...", "meaning_en": "...",
  "note_fr": "...", "note_en": "...",
  "example": {"tokens": [{"t": "...", "r": "..."}], "fr": "...", "en": "..."}}]}
```

- un jeton `{t, r?}` : `r` obligatoire dès que `t` porte un kanji (comme les scènes) ;
- l'expression a 12 caractères à écrire au plus, un `id` unique en minuscules ;
- l'orthographe usuelle (お願いします, お疲れさま, 頑張って) ; quand ses kanji ne sont pas dans les révisions de
  l'apprenant, la forme en kana est acceptée et proposée d'abord, comme pour les mots (`accept_kana`) ;
- pas de tiret long, du français et de l'anglais partout.

L'ordre du fichier est l'ordre du parcours : les salutations du quotidien d'abord, puis les formules de la
politesse, puis les onomatopées. Une expression nouvelle par jour dans le créneau.

## Les phrases

Les phrases des histoires lues (`s:`), comme avant, deviennent visibles : une entrée de Pratiquer › Écrire, et une
phrase nouvelle par jour dans le créneau, choisie parmi celles dont tous les mots (segments portant un `s`) ont
leur carte de sens en révision FSRS. La plus ancienne histoire d'abord.

## Le créneau dans la séance

`GET /api/writing/today` : `{minutes, items}`, `minutes` le réglage, `items` la file :

1. les cartes d'écriture dues, toutes sortes confondues, la plus ancienne d'abord (12 au plus) ;
2. au plus 2 kanji nouveaux (ordre du parcours), 1 expression nouvelle, 1 phrase nouvelle (moins ce qui a été
   commencé aujourd'hui).

Chaque élément a la même forme (`key`, `kind`, `stage`, `intervals`, `tokens`, `text`, et selon la sorte le sens,
l'ordre des traits, la note d'usage et l'exemple, la phrase traduite).

Dans la séance (`screens/Session.jsx`), un crochet minimal et isolé : après les cartes, le carnet de Kon et les
jumeaux, avant l'écran de fin (l'histoire), `components/writing/WritingSlot.jsx` (son propre chunk, chargé seulement
quand il y a un créneau) s'affiche si l'interrupteur est allumé, le réglage n'est pas 0, la file n'est pas vide et
le créneau n'a pas été fermé aujourd'hui. Il propose d'abord : « Écrire un peu (environ N min) », avec ce qui
attend, et trois gestes : « Écrire », « Pas maintenant », « Pas ici, je ne peux pas écrire ». Pendant : une ligne
« Écrire · 3 min sur 15 » et « J'arrête ici » toujours visibles. Le créneau se ferme quand la file est vide, quand
le budget est passé (à la fin de l'élément en cours, jamais au milieu), ou d'un geste ; la séance continue alors
comme avant.

Le temps est compté sur l'appareil, page visible seulement, par jour de Paris (`akane.writing.slot` :
`{day, ms, closed, started}` dans `localStorage`, `lib/writingPath.js`) : un rechargement ne repropose pas un créneau
fermé. Un créneau fermé l'est aussi sur le serveur (`POST /api/writing/today/close` `{action}` : `skip`, `elsewhere`,
`stop`, `done`, `budget` ; un événement serveur `writing_slot_close`, un par jour ; `closed` dans
`GET /api/writing/today`) : aucun autre appareil ne le repropose ce jour-là.

Jamais bloquer la fin de la séance : « Écrire » enregistre la journée tout de suite (`POST /api/session/complete`,
comme le bouton de la fin, idempotent), ses sceaux tombent une fois le créneau fini ; fermer l'appli au milieu du
créneau laisse donc la lanterne allumée. Revenir à la séance (rechargement, retour arrière, la journée déjà
enregistrée) reprend le créneau commencé sans le reproposer (`slotInPhase`), puis la fin de la séance comme avant.
Le serveur ne garde que les cartes ; le temps de Mon bilan reste celui de `time_spent` (activité `session`).

Le réglage : `users.writing_minutes` (migration `0035`, chaînée sur `0034`, entier, 15 par défaut côté serveur ;
une colonne que l'ancienne version ne lit pas), `writing_minutes` dans `GET /api/me` et `PATCH /api/me/settings`
(0, 5, 10 ou 15). Dans Réglages, section « Écrire » : « Écrire dans la séance : jamais · 5 · 10 · 15 min ».

## Pratiquer

`#/ecrire` (Pratiquer › Écrire) commence par « Mon parcours du jour » (`#/ecrire/parcours`, le même créneau, hors
séance : le budget est rappelé mais n'arrête rien, « J'arrête ici » est toujours là), puis « Kanji un par un »
(`#/ecrire/kanji`, `?char=` pour un kanji précis, lien « L'écrire » depuis la page d'un kanji), « Expressions »
(`#/ecrire/expressions`), la dictée et les phrases (copier, depuis le français) comme avant.

- `GET /api/writing/kanji?char=` : les kanji dus, puis les 3 suivants du parcours ; avec `char`, ce kanji seul (404
  s'il n'est pas un kanji d'Akane) ; `written` et `pool` : où il en est.
- `GET /api/writing/expressions` : les dues, puis 3 nouvelles, puis les autres.
- `POST /api/writing/reviews` accepte `k:<kanji>` et `e:<id>` (404 inconnus).

Tout répond 403 quand l'interrupteur est éteint. Événement `writing_slot` (`action` : `start`, `skip`, `elsewhere`,
`stop`, `done`, `budget`).

## Hors sujet

Pas de série, de points ni de classement ; pas d'IA ; pas de note au pixel. La dictée des mots reste où elle est
(les mots dus reviennent dans le créneau, les nouveaux restent dans la dictée).
