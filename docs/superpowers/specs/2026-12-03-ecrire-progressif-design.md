# Écrire, pas à pas (design)

Date : 2026-12-03. Branche `ecrire-progressif`. Suite de `2026-12-03-ecrire-design.md` (Écrire pour de vrai),
même interrupteur du Labo `writing`.

## La demande

Brian a essayé « Écrire pour de vrai » en prod : beaucoup trop dur. Écrire de mémoire un mot qu'on vient de
découvrir, sans modèle, avec une reconnaissance réglée pour un stylet, décourage. Il demande :

1. Un échafaudage qui suit ce qu'il sait déjà, « comme Anki » : un mot nouveau se trace d'abord sur une ombre
   pâle de ses caractères, plusieurs fois, puis s'écrit sans l'ombre ; ensuite il se note lui-même (À revoir,
   Difficile, Bien, Facile, les boutons de la session) ; un mot qu'il maîtrise revient sans ombre, et la
   montrer quand même est un malus : le mot revient vite.
2. La tolérance de la reconnaissance choisie dans le jeu, pas dans les réglages : « Je trace au : doigt / stylet /
   souris ».
3. La liste des kanji ratés continue de marcher.

## Pourquoi (sources vérifiées)

- Copier un modèle, le cacher, l'écrire de mémoire puis comparer (« cover, copy, compare ») est une méthode
  autogérée qui marche pour l'orthographe et d'autres savoirs : Skinner, McLaughlin et Logan (1997), *Cover, copy,
  and compare: A self-managed academic intervention effective across skills, students, and settings*, Journal of
  Behavioral Education 7, 295-306 (élèves, pas des adultes qui apprennent le japonais).
- Produire de mémoire fait retenir plus longtemps que réétudier : Roediger et Karpicke (2006), *Test-enhanced
  learning: Taking memory tests improves long-term retention*, Psychological Science 17(3), 249-255,
  doi:10.1111/j.1467-9280.2006.01693.x. D'où : l'ombre aide au début, puis s'efface vite, et le rappel
  sans modèle est ce qui compte.
- Les sources du premier design (Guan et al. 2011, Karpicke et Roediger 2008) restent valables.

## Ce qu'on écrit, et à quel stade

Un élément écrit est un mot de la dictée (`w:<slug>`) ou une phrase courte d'une histoire (`s:<story>:<i>`).
Chaque élément a sa carte d'écriture, par apprenant, planifiée par le FSRS de l'appli (`services/srs.py`, même
rétention visée de 0,9), dans une table à part `writing_cards` (migration `0021`, additive, chaînée sur
`0020`) : les cartes de lecture et de sens ne bougent pas.

Stade d'un élément :

- `new` : pas encore de carte d'écriture ;
- `learning` : la carte est en apprentissage ou en réapprentissage FSRS ;
- `review` : la carte est en révision FSRS (il le maîtrise).

Étapes (constantes dans `frontend/src/lib/writing.js`, `WRITING_STEPS`) :

| stade      | mot                                 | phrase                              |
|------------|-------------------------------------|-------------------------------------|
| `new`      | 3 tracés sur l'ombre, 2 de mémoire  | 1 tracé sur l'ombre, 1 de mémoire   |
| `learning` | 1 de mémoire                        | 1 de mémoire                        |
| `review`   | 1 de mémoire                        | 1 de mémoire                        |

Une phrase a jusqu'à 12 cases : trois tracés plus deux rappels feraient 60 cases, trop pour une séance au
téléphone ; une seule copie suffit. En « copier puis rappeler », la vue de la phrase (« Regarde bien ») ne vient
plus que pour une phrase déjà écrite : pour une phrase nouvelle, le tracé sur l'ombre la montre déjà. Le bouton
« Revoir la phrase » pendant l'écriture disparaît : il montrait la phrase de mémoire sans malus ; « Voir l'ombre »
le remplace, avec le malus.

Chaque étape est vérifiée case par case comme avant (vert, rouge, ce qui a été lu). Après la dernière étape :
la réponse, puis les quatre boutons de la session, avec l'intervalle de chacun (aperçu FSRS sans fuzz), le son
de chaque bouton (`RATE_SOUNDS`). Akane suggère (contour) « Bien » si tout a été reconnu au premier coup,
« À revoir » sinon ; c'est l'apprenant qui choisit.

### Le malus de l'ombre

Pendant une étape de mémoire, « Voir l'ombre » la montre sur les cases de l'étape. Décision : l'élément revient
vite, sans le punir plus que nécessaire.

- Élément `new` ou `learning` : au plus « Difficile » (FSRS garde l'élément au même pas d'apprentissage, il revient
  dans la séance d'écriture suivante, en minutes).
- Élément `review` : « À revoir » seulement. En révision, « Difficile » allonge encore l'intervalle avec FSRS ;
  ce ne serait pas « revenir vite ».

Les boutons au-dessus de la limite sont grisés avec une phrase qui dit pourquoi. Le serveur applique la même
limite (`shadow: true` dans `POST /api/writing/reviews`) : un client ne peut pas la contourner.

## La tolérance de la reconnaissance

Sur l'écran d'écriture, au-dessus des cases : « Je trace au : doigt · stylet · souris ». Le choix est gardé sur
l'appareil (`localStorage` `akane.writing.input`, dans un try/catch) ; sans choix, `doigt` sur un écran tactile
(pointeur grossier), `souris` sinon. Le serveur n'en a pas besoin pour juger (la reconnaissance est sur
l'appareil) ; il part seulement dans l'événement `writing_done` (`input`).

Une case est juste si le caractère attendu est parmi les N premiers candidats de KanjiCanvas, avec les mêmes
équivalences qu'avant (petits kana, sosies) :

| je trace au | kanji | kana |
|-------------|-------|------|
| stylet      | 3     | 2    |
| doigt       | 5     | 3    |
| souris      | 10    | 5    |

Le doigt garde le réglage d'avant. Un indice doux, jamais un score : « reconnu à coup sûr » quand le caractère
attendu est le premier candidat, « reconnu de justesse » sinon.

## Les kanji ratés

Même table (`writing_chars`, `POST /api/writing/attempts`), mais seules les étapes de mémoire comptent : un tracé
sur l'ombre est une copie, il ne dit rien de ce qu'on sait.

Constat sur la prod : l'écriture « faite » trois fois, aucun kanji raté enregistré alors que c'était très dur. Sur
`main`, une case ne comptait que si elle avait été écrite puis lue par la reconnaissance : une case laissée vide
(« je ne sais pas »), une réponse au clavier ou un mot quitté sans vérifier n'enregistraient rien, et la liste ne
montre un caractère qu'à partir de deux ratés. Celui qui bloque n'écrit rien : rien n'était compté. Désormais, dans
une étape de mémoire :

- une case laissée vide au moment de vérifier compte comme ratée ;
- « Voir l'ombre » abandonne les cases pas encore justes : elles sont enregistrées comme ratées à ce moment-là (la
  vérification qui suit n'envoie plus rien) ;
- le clavier reste hors compte (promesse de l'écran : « rien n'est compté comme une faute d'écriture »).

## API

- `GET /api/writing/words` : chaque mot a `key`, `stage` et `intervals` (secondes, par note 1 à 4). Sans
  `?kanji=` : d'abord les mots dus (carte d'écriture due), puis au plus 3 mots nouveaux parmi les mots de
  l'apprenant ; un mot en révision pas encore dû ne vient pas. Avec `?kanji=` : comme avant, chaque mot avec son
  stade (entraînement libre).
- `GET /api/writing/sentences` : chaque phrase a `key`, `stage`, `intervals` ; ordre : dues, nouvelles, puis les
  autres.
- `POST /api/writing/reviews` : `{key, rating (1 à 4), shadow}` ; 404 pour un mot inconnu, 409 pour une phrase
  d'une histoire pas lue ; répond `{key, stage, rating, due}` (`rating` : la note retenue après le malus).

## Les sons (demande à part)

Brian n'entendait presque rien. Le pic passe de 0,125 (environ -18 dBFS) à 0,3 (environ -10,5 dBFS), le froissé
de carte et le tok des boutons montent un peu, et un compresseur doux (s'il existe) tient le tout sous 0 dBFS
quand plusieurs clochettes se superposent. Nouveaux sons, toujours coupés avec la cloche :

- `omikuji` : les baguettes secouées dans la boîte, puis le papier qui s'ouvre (au tirage) ;
- `ema` : un petit claquement de bois (on ouvre une suggestion de « Et maintenant ? ») ;
- `lantern` : une lueur chaude qui monte, une fois par jour, quand la lanterne du jour s'allume sur l'accueil
  (sans geste : seulement si l'audio a déjà été réveillé par un toucher) ;
- la carte qui se retourne dans la session avait déjà son son (`flip`), plus audible maintenant.

## Hors sujet

Pas de série, de points ni de classement ; pas d'IA ; pas de note au pixel.
