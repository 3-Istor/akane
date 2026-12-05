# Le carnet de Kon et le petit plus de Kon

5 décembre 2026. Mise en œuvre des sections 5.2 à 5.4 de la recherche R2 (« Cible, trajectoire et retour visible de
l'IA »), acceptées par Brian. La boucle de nuit elle-même : `2026-12-02-boucle-de-nuit-design.md`, runbook
`docs/runbooks/boucle-de-nuit.md`.

## Le problème

L'agent de nuit écrit un message (280 caractères, sur l'accueil) et une justification réservée à l'admin. L'apprenant
ne voit pas ce que Kon a conclu, ni sur quels chiffres. Un commentaire écrit par un modèle se trompe souvent (23 à 27 %
de contenu inventé dans la littérature citée par R2) : montrer le raisonnement de l'IA n'a de sens que si chaque chiffre
est vérifiable.

## Les constats (findings), vérifiés par le serveur

`PlanIn` gagne `findings` : 0 à 3 constats `{code, item_ids, family?, claim_fr, claim_en}` (`schemas/night.py`
`FindingIn`, strict).

- `code` vient d'une liste fermée : les étiquettes de Mon bilan (`leech`, `confused`, `looked_up`, `sound_not_kanji`,
  `slow`, `golden`, `ITEM_CODES` égal à `bilan.TAGS`, un test le vérifie) et `weak_family` (avec `family`, un id de
  famille ou de thème que Mon bilan marque fragile).
- `services/findings.py` relit Mon bilan (le même calcul, son cache) au moment de `save_plan` : chaque item doit porter
  ce drapeau maintenant, sinon le plan entier est refusé, avec un message que l'agent peut corriger (« items 12 do not
  carry the flag leech in Mon bilan; items that do now: [7, 31] »). Une famille doit être `weak` ; les mots donnés
  doivent en être.
- Les chiffres montrés sont comptés par le serveur et gardés avec le plan (`night_plans.findings`, JSON, migration
  `0029` chaînée sur `0028`) : oublis et « À revoir » d'un mot qui résiste, lectures fausses et mots confondus, recherches
  en 14 jours, lectures fausses données en étant sûr·e, temps médian contre le sien d'habitude, traces « le son, pas
  le kanji », taux d'« À revoir » d'une famille. Rien ne vient du texte du modèle.
- Le texte libre se réduit à une phrase de ton (140 caractères au plus, passée par `plain`) : aucun chiffre (0-9 et
  pleine chasse), et tout japonais qu'elle contient doit être un mot du constat (ou le mot confondu), sinon refus.
- Compatibilité : un plan sans `findings` reste valide (consignes 2026-12-03.1) ; la colonne reste vide et le carnet
  dit « Cette nuit, je n'ai pas écrit de constat ». L'ancien backend ignore une colonne qu'il ne lit pas.

Le résumé de nuit gagne `bilan.slow`, `bilan.golden` (ids) et `extra` (le petit plus des 3 derniers jours,
`{n, ok, items: [[id, n, ok]]}`, ou null). Les consignes passent en version **2026-12-05.1** et décrivent les codes.

## Le carnet (`#/carnet`, interrupteur `kon_notebook`)

`GET /api/carnet` (`services/carnet.py`, 403 interrupteur éteint ; `selected` / `opted_out` pour un apprenant non choisi
ou qui a coupé `night_plan`). Une page du carnet papier de Kon, ouverte depuis la carte de nuit de l'accueil et depuis
Moi :

1. **Ce que j'ai remarqué** : les constats encrés l'un après l'autre (première visite), chacun avec son étiquette, la
   phrase de Kon, chaque mot (lien vers sa fiche de Mon bilan) et sa preuve chiffrée ; un bouton « Ça ne me parle pas ».
2. **Pourquoi ta séance est construite ainsi** : les mots de focus classés dus (ils ouvrent la séance), nouveaux
   (en tête des nouveaux) ou pas dus (« il attend son jour, je n'avance jamais une carte »), puis les blocs.
3. **Le plan d'hier** : suivi ou non, mots de focus réussis à leur révision contre les autres cartes, histoire lue
   (`night_traces.outcome`, déjà calculé pour l'admin).
4. **Ce que je ne sais pas** : lignes fixes, montrées quand elles sont vraies (`outside` toujours ; `no_plan`,
   `no_findings`, `few_reviews` sous 20 révisions en état Review sur 7 jours ; `once_a_night` toujours).
5. **Ce qui revient souvent** (constats répétés sur 14 jours, en bâtons, « plus noté depuis le … » quand ça disparaît)
   et **ces 14 derniers jours**.

En tête : « Préparé cette nuit par Kon (une IA, Claude) à partir de tes chiffres. Les nombres viennent de tes cartes,
pas de Kon. » La page finit par une seule action : le petit plus (s'il est allumé), sinon la séance.

« Ça ne me parle pas » : `POST /api/carnet/disagree {day, index}` (plan des 14 derniers jours, sinon 404), écrit une
fois l'événement serveur `night_finding_disagree` (`{day, index, code, family, items}`). Il n'est pas accepté de
`POST /api/events` (`SERVER_EVENTS`). Il entre dans l'export des traces (`feedback.disagree`), dans le tableau
d'évaluation (colonne « Constats “Ça ne me parle pas” » par version) et dans la revue hebdomadaire
(`tools/night/review-prompt.md`). Jamais l'agent ne s'en sert pour se réécrire.

## Le petit plus (`#/carnet/plus`, interrupteur `kon_extra`)

`GET /api/kon-extra`, `POST /api/kon-extra/answers` (`services/kon_extra.py`). 403 si `kon_extra` ou `night_plan` est
coupé. Proposé seulement une fois la séance du jour faite (sinon `reason: "session"`), jamais à sa place ; sur
l'accueil, une carte « Le petit plus de Kon » jusqu'à la première réponse du jour.

- Les mots : ceux des constats du plan du jour, leurs mots confondus, puis le focus, seulement ceux que l'apprenant a
  rencontrés (une carte de sens), 6 au plus.
- 8 à 12 questions (au moins 4, sinon `reason: "few"`) mêlées mot par mot, sous des formes que FSRS ne note pas : la
  lecture (choisir parmi la bonne, ses propres lectures fausses en kana, des variantes proches, ou la taper, comme le
  cahier de Kon), une phrase d'une histoire déjà lue qui contient le mot, le sens contre ses voisins (le contraste des
  jumeaux), le mot entendu (ou lu en kana quand il n'a pas d'audio). Choix mélangés de façon stable pour la journée.
- Règle dure, testée : aucune ligne `review_logs`, aucune carte modifiée (le « preview mode » d'Anki). Chaque réponse,
  jugée par le serveur, est l'événement serveur `kon_extra_answer` (`{key, item, form, ok, verdict}`, 60 par jour au plus,
  puis 429), compté dans `extra` du résumé de la nuit suivante et dans l'export (`feedback.extra`).
- La fin rappelle, mot par mot, le résultat et la vraie révision, inchangée : « 雨 : juste 2 fois sur 3. Sa vraie
  révision reste prévue jeudi. »
- L'écriture de phrases (qui a ses propres cartes) n'est pas dans le bloc : elle reste dans Écrire (décision prise pour
  garder le bloc à cinq minutes).

## Garde-fous (R2, 5.4)

- Chiffres recalculés par le serveur, codes fermés, plan refusé si incohérent.
- Ton : « tu », une phrase, un fait et sa conséquence ; ni éloge vide, ni reproche, ni comparaison, ni date prédite
  (dans les consignes ; les chiffres sont refusés par le serveur).
- Pas d'appel IA en plus : le carnet relit le plan de la nuit ; quelques champs de plus par plan.
- Opt-out `night_plan` respecté partout ; les deux interrupteurs sont des tests du Labo, allumés par défaut.

## Sources

- Bull & Kay, « Open Learner Models as Drivers for Metacognitive Processes » :
  https://research.birmingham.ac.uk/en/publications/open-learner-models-as-drivers-for-metacognitive-processes/
- Khosravi et al. 2022, XAI-ED (signaler l'incomplétude) :
  https://opus.cloud1.lib.uts.edu.au/bitstream/10453/157545/4/1-s2.0-S2666920X22000297-main.pdf
- Hallucinations des retours générés (EDM 2024) :
  https://educationaldatamining.org/EDM2024/proceedings/2024.EDM-short-papers.49/index.html
- Anki, paquets filtrés, « preview mode » : https://docs.ankiweb.net/filtered-decks.html
