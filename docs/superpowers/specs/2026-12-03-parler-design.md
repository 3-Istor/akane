# Parler pour de vrai : les scènes

3 décembre 2026. Brian : « On ne fait que de la compréhension. Si je vais au restaurant japonais demain, j'hésiterai et je ferai plein de fautes : comment m'entraîner et être corrigé ? Peut-être un lien qui ouvre un chat Claude qui sait quoi faire, plutôt que des clés d'API dans l'appli. »

Test du Labo `speaking` (interrupteur par apprenant dans `users.flags`, allumé par défaut, fiche avec démo). Ni série, ni points, ni classement. Aucun appel à une IA depuis l'appli : le bouton Claude ouvre seulement un lien dans le compte Claude de l'apprenant (décision 0003 inchangée).

## Preuve

- **Production (hypothèse de l'output).** Produire la langue fait remarquer ce qu'on ne sait pas dire (le « trou »), tester une hypothèse et la corriger avec un retour, ce que la compréhension seule ne fait pas (Swain et Lapkin 1995, *Problems in output and the cognitive processes they generate*, Applied Linguistics 16, résumé sur https://en.wikipedia.org/wiki/Comprehensible_output).
- **Rappel dans le sens de la production.** Apprendre dans le sens langue maternelle vers L2 est la présentation la plus polyvalente quand il faut à la fois produire et comprendre (Griffin et Harley 1996, *List learning of second language vocabulary*, Applied Psycholinguistics 17, https://www.cambridge.org/core/journals/applied-psycholinguistics/article/list-learning-of-second-language-vocabulary/F00040624B9C1370140CF398F9A1E0B0). Nuance honnête : chez des apprenants plus faibles, le sens L2 vers L1 a mieux marché pour retenir des mots isolés (Terai, Yamashita et Pasich 2021, https://www.cambridge.org/core/product/159EE50F4B8835207764FB1B11077F29). Les scènes ne remplacent donc pas les cartes : elles s'ajoutent, sur des phrases déjà connues en compréhension.
- **Shadowing.** Répéter en même temps que le modèle aide surtout la perception des sons, et la prononciation et la fluidité selon des études chez des apprenants avancés ; c'est exigeant, à faire court, sur un texte déjà compris (Hamada 2018, *Shadowing: What is it? How to use it. Where will it go?*, RELC Journal, https://journals.sagepub.com/doi/10.1177/0033688218771380 ; version lue : https://contact.teslontario.org/wp-content/uploads/2018/08/Hamada-Shadowing.pdf). D'où « Répète à voix haute » après la correction, quand la phrase est comprise.

Ces trois références sont ajoutées à `docs/research/idees-recherche.md` (idée 20). La fiche du Labo cite Swain et Lapkin.

## Contenu : `backend/content/scenes/scenes.json`

Écrit hors ligne pour Akane, validé par `app/content/scenes.py` (schéma strict, sans tiret cadratin), vérifié par la synchro (une scène cassée arrête la release) et lu à l'exécution (pas de table de contenu).

Une scène : `slug`, `icon` (un kanji pour le sceau), `jp` (titre japonais), `title_fr/en`, `place_fr/en` (le décor), `role_fr/en` (qui parle en face : le serveur, la caissière), `tip_fr/en` (conseil culturel court), `stories` (slugs des histoires du même thème), `tasks` (4 à 6).

Une tâche : `id`, `prompt_fr/en` (« Demande s'il y a une table pour deux »), `cue` facultatif (ce que dit l'autre avant, en segments `{t, r}` comme les histoires, avec `fr/en`), `answers` (2 à 4 réponses acceptées, la première est le modèle), `distractors` (2 étiquettes de trop), `words` (slugs des mots d'Akane, les mots clés), `note_fr/en` facultatif (une remarque courte montrée avec la correction).

Une réponse est une liste de jetons `{t, r?, alt?}` : `t` l'écriture, `r` la lecture en kana (obligatoire dès que `t` n'est pas que du kana), `alt` d'autres écritures du même jeton (`下さい` pour `ください`). Les variantes de forme (です/ます, でお願いします, をください) sont des réponses entières de la liste. Niveau N5/N4, poli (です/ます), ce qu'un serveur ou un vendeur entend vraiment.

Audio : aucune nouvelle génération. Une phrase entière se jouerait depuis `/audio/scenes/<scène>/<tâche>.m4a` si le fichier existe un jour (sondé comme les autres) ; sinon l'écran joue les mots clés qui ont leur fichier (`/audio/words/<slug>.m4a`).

## Dans l'appli, sans IA

- `#/scenes` : les scènes, avec pour chacune le nombre de tâches faites et celles « pas sorties » à revoir. `#/scenes/<slug>` : la scène, tâche par tâche.
- Une tâche : la consigne en français, la réplique d'en face (avec furigana), puis la réponse à construire, au choix : **étiquettes** (les jetons du modèle mélangés, plus 2 étiquettes de trop ; par défaut, ça ménage la dysorthographie de Brian) ou **au clavier** en kana (champ WanaKana comme les cartes de lecture).
- Correction dans le navigateur (`frontend/src/lib/scenes.js`), contre toutes les réponses acceptées : NFKC, espaces et ponctuation ignorés, katakana comme hiragana, chaque jeton en kanji ou en kana (ou une de ses `alt`). Juste : vert. Presque : seulement は/へ/を tapés わ/え/お, ou une voyelle longue ou un っ de travers : vert avec la remarque. Faux : rouge. Dans tous les cas, le modèle et les autres réponses acceptées s'affichent.
- Puis « Répète à voix haute » : la phrase si son audio existe, sinon les mots clés ; et l'apprenant se note : « facile », « j'ai hésité », « pas sorti ». **Aucune note FSRS.** `POST /api/scenes/{slug}/ratings {task, rating, correct, mode}` garde la dernière note par tâche (table `scene_practice`, une ligne par apprenant, scène et tâche, avec le nombre d'essais) et un événement `scene_rate` (note, mode, juste ou non, jamais la réponse tapée).
- La fois suivante, `GET /api/scenes/{slug}` met en tête les tâches « pas sorti », puis « j'ai hésité », puis les jamais faites, puis les faciles, dans l'ordre de la scène à égalité.
- Interrupteur éteint : `GET /api/scenes` renvoie `on: false` (l'écran le dit, avec un lien vers le Labo) et noter répond 409.

## « Continuer avec Claude »

Un jeu de rôle corrigé, sans clé d'API : le bouton ouvre une nouvelle conversation Claude préremplie dans le compte de l'apprenant, qu'il relit et envoie lui-même.

- `GET /api/scenes/{slug}/claude` construit le texte (< 3 000 caractères, dans la langue de l'interface) : la scène, ses tâches, le niveau de l'apprenant (l'estimation JLPT la plus récente, en fourchette, sinon « débutant, vers le N5 »), jusqu'à 60 de ses mots (les mots retenus d'abord, puis les plus stables en cours, kanji et lecture), et les règles : jouer le serveur ou le vendeur en japonais simple et poli de niveau N5, une réplique à la fois, attendre la réponse, donner un indice (pas la réponse) si l'apprenant écrit en français ou bloque, corriger en reformulant naturellement puis une note courte en français, à la fin un tableau des fautes et des meilleures formulations et 3 mots à ajouter à Akane, jamais de longues explications. **Rien d'autre sur l'apprenant** : ni nom, ni pseudo, ni adresse, ni identifiant (test de confidentialité).
- Liens : `https://claude.ai/new?q=<texte encodé>` dans un nouvel onglet (a longtemps prérempli le champ sur le web, sans être documenté officiellement), « Ouvrir dans l'app Claude » avec `claude://claude.ai/new?q=…` (lien profond documenté de Claude Desktop, qui préremplit le champ ; `q` coupé vers 14 000 caractères : https://support.claude.com/en/articles/14729294), et « Copier le texte » en secours (`navigator.clipboard`, avec un message si la copie est refusée).
- Transparence : le texte envoyé est affiché avant d'ouvrir, déplié par défaut au-dessus des boutons (repliable). Événement `scene_claude` (la voie : web, app ou copie ; jamais le texte).

## Entrées

- Accueil : quand une histoire liée à une scène a été lue dans les 7 derniers jours et que la scène n'a pas été pratiquée depuis, une petite carte : « Tu as lu « Des ramen un jour de pluie » : et si tu commandais toi-même ? » (`GET /api/scenes` renvoie `suggestion`).
- Fin d'une histoire liée : un lien vers sa scène.
- Progrès : un bouton « Parler pour de vrai ».

## Migration

`0020_parler` (additive) : la table `scene_practice` seulement, que l'ancienne version ne lit pas. `down_revision = "0016"` pour l'instant : d'autres lots ajoutent 0015, 0017… en parallèle ; la chaîne sera refaite à la fusion.

## Ce qui n'est pas fait

- Audio des phrases entières des scènes (à générer plus tard par `tools/voice/`, voix 四国めたん).
- Reconnaissance vocale ou retour sur la prononciation : l'auto-évaluation suffit pour ce premier test.
- Mesure : comparer, après quelques semaines, les tâches « pas sorti » qui passent à « facile », et le nombre d'ouvertures de Claude.
