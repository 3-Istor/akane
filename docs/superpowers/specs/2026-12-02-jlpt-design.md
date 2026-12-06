# Le cap JLPT : conception

Date : 2 décembre 2026. Base : `docs/research/2026-12-02-jlpt.md` (format 1.2, CAT 2.3, licences 3.2, plan 4).
Statut : en test dans le Labo (interrupteur `jlpt`, allumé par défaut).

## Ce que c'est

Un écran `#/jlpt` (entrée depuis Progrès et depuis la fiche du Labo) avec :

1. le cap N5, N4, N3, N2 et la dernière estimation, toujours en fourchette ;
2. un test adaptatif court (25 à 30 questions) qui estime un niveau par section (vocabulaire, grammaire, lecture) et au total ;
3. un entraînement par section, sur la section la plus fragile par défaut, avec l'explication après chaque réponse ;
4. les prochaines sessions en France et le plan d'étude en mots simples.

L'écoute se travaille à l'entraînement seulement (2026-12-05). Les scripts (`backend/content/jlpt/listening/`) ont
leur audio (`frontend/public/audio/jlpt/<id>.m4a`, `tools/voice/prompt-jlpt.md`). Elle n'entre ni dans le test ni dans
sa fourchette : 12 items, N5 et N4 seulement, sans difficulté posée, une part d'écoute de 4 réponses au moins
épuiserait la banque à chaque test et ferait revenir les mêmes items au suivant. Elle y entrera avec une banque
d'au moins une trentaine d'items sur trois niveaux, chacun avec son `b`.

**Entraînement d'écoute.** L'item est joué à ×1 (conditions d'examen, la vitesse choisie pour les histoires ne compte
pas), autant de fois que voulu ; la question et les choix viennent après une première écoute complète (ou si le son
ne part pas, pour ne jamais bloquer). Les choix sont écrits, alors qu'à l'examen ceux des réponses immédiates sont
entendus : un compromis assumé pour un téléphone. Après la réponse : la correction, l'explication et le script.
L'appli n'offre que les items listés dans `audio/jlpt/index.json` (fichier présent et dit avec la lecture voulue par
`tools/voice/readings.json`), pour qu'aucun bouton ne soit cassé ; un item mal lu attend sa régénération.

## Mes choix

**Banque d'items.** JSON écrit à la main, `backend/content/jlpt/items/*.json`, items originaux uniquement : aucune
question d'annales ni de recueil n'est copiée ou paraphrasée (recherche 1.5). Aucune liste tierce n'est importée :
les niveaux viennent de ma connaissance générale de ce que les listes communautaires rangent à chaque niveau, donc
« niveau estimé », comme le dit la recherche (3.1). Pas besoin de licence Tanos ni JMdict pour la banque.
Types (mondai) : `kanji_reading`, `orthography`, `context`, `paraphrase` (section vocabulaire), `grammar_form`,
`sentence_order` (grammaire), `reading_short` (lecture). Niveaux N5, N4 et une première tranche N3 qui sert de
plafond. Chaque item a quatre options dont exactement une juste, une explication fr et en, une difficulté `b`.

**Difficulté.** Rasch, `b` en logits, posée à partir du niveau et du type comme le propose la recherche :
N5 = -2, N4 = -0,7, N3 = +0,7, plus un décalage par type (lecture de kanji -0,2, écriture 0, contexte +0,1,
paraphrase +0,3, forme grammaticale 0, ordre +0,3, lecture +0,2), plus un ajustement par item de ±0,4 au plus selon
mon jugement. Un test vérifie que chaque `b` reste à 0,5 de sa valeur de départ. À recalibrer quand des volontaires
de niveau connu auront passé le test (recherche 2.3, étapes 1 à 3) ; d'ici là l'échelle est « relative à Akane ».

**Validation.** `app/content/jlpt.py` : schéma Pydantic, identifiants uniques, exactement une option juste,
options distinctes, cible présente une fois dans la phrase, lecture de kanji = cible avec kanji et options en kana,
écriture = cible en kana et options avec kanji, phrase à trou avec un seul `（　）`, ordre avec un seul ★, mot lié
existant dans `backend/content/words`, pas de tiret cadratin. Le job de migration charge la banque
(`app.content.sync`), une banque cassée arrête donc la release comme le reste du contenu. La banque n'est pas copiée
en base : elle est lue depuis les fichiers (déjà dans l'image) et gardée en mémoire. Les réponses en base gardent
l'identifiant d'item et la difficulté du moment.

**Test adaptatif.** Rasch, estimation EAP sur une grille de -7,5 à +4,5 (pas 0,05, quatre écarts types autour de l'a priori), a priori normal N(-1,5 ; 1,5).
Premier item : un item N5 facile (proche de l'a priori). Item suivant : dans la section la plus en retard sur sa
part (vocabulaire 40 %, grammaire 35 %, lecture 25 %), l'item d'information de Fisher maximale au niveau estimé,
tiré au hasard parmi les 5 meilleurs (contrôle d'exposition « randomesque »), en évitant les items du test
précédent tant qu'il en reste. Arrêt : au moins 25 items et soit erreur standard sous 0,40 logit, soit résultat acquis (la fourchette et chaque mot de statut, au total et de chaque section, resteraient les mêmes si les 1 à 3 réponses suivantes, sur les items que le test poserait, étaient toutes justes ou toutes fausses), ou 30 items. Révision du 5 décembre 2026 : l'erreur standard seule ne se déclenchait presque jamais avant 30. En Rasch un item apporte au plus 0,25 d'information, donc 25 items parfaitement ciblés donnent déjà ES ≥ 0,387 ; tout écart de ciblage (tirage parmi les 5 meilleurs, parts des sections) la laisse au-dessus de 0,40, et un débutant sous les items les plus faciles de la banque (b = -2,5) n'y arrive jamais. Simulé sur la vraie banque (`test_jlpt_cat.py`, apprenants de -3,5 à +1,5, avec et sans devinette) : longueur moyenne 27,8 et 30 items pour plus d'un quart des tests avant, 26,0 et 25 items pour plus de la moitié après, avec la même concordance (93 %) entre le résultat annoncé et celui qu'auraient donné 30 items. Révision du 6 décembre 2026 : les réponses imaginées l'étaient à θ, même quand la banque n'a plus d'item là (un débutant sous b = -2,5, un apprenant au-dessus de b = 1,2) ; elles le sont maintenant sur l'item encore posable le plus proche de l'estimation, dans la section que le test choisirait (`askable_items`, `_imagined_item`). Et seule la fourchette totale était protégée : celle de chaque section l'est aussi (`section_reports`). Simulé de même : longueur moyenne 27,3 au lieu de 26,0 (30 items pour environ un test sur cinq), même concordance totale (93 %), concordance de toutes les sections avec 30 items de 54 % à environ 70 %. Une réponse est enregistrée une seule fois par item et par test (index unique, migration `0025`) : un double appui reçoit l'état du test, la première réponse gardée. Un
bouton « Je ne sais pas » compte comme une erreur : il évite de mesurer le hasard (Rasch ne modélise pas la
devinette sur 4 choix, c'est une limite connue). Pas de correction pendant le test : les réponses justes sont
montrées à la fin, item par item.

**Résultat honnête.** Seuil d'un niveau L = sa difficulté de départ (50 % de réussite attendue sur les items de L).
Pour N5, N4 et N3 : probabilité a posteriori d'être au-dessus du seuil. 95 % ou plus : « solide » ; 5 % ou moins :
« pas encore » ; entre les deux : « en cours ». Ces seuils correspondent aux bords de la fourchette à 90 % : les mots ne contredisent jamais la fourchette (un premier essai à 80 % disait « N4 solide » avec une fourchette « de N5 à N4 »). Résumé : « N5 solide, N4 en cours ». Fourchette : niveau atteint aux
deux bouts de l'intervalle à 90 % (« entre N5 et N4 »), lus sur l'a posteriori lui-même (quantiles 5 % et 95 %,
`lo` et `hi`) et non θ ± 1,645 ES : avec peu de réponses l'a posteriori n'est pas symétrique, et l'approximation
contredisait les mots dans environ 4 % des cas simulés. Par section : même calcul sur les seules réponses de la
section, montré seulement à partir de 4 réponses. N2 : jamais estimé (la banque s'arrête à N3, « au-delà de ce que le
test mesure »). Jamais de score sur 180, jamais « tu aurais réussi ». L'écran dit ce que le test ne mesure pas.

**Fréquence.** Le test est conseillé au plus toutes les deux semaines. Le serveur ne bloque pas (on peut le refaire),
l'écran montre la date conseillée et met le bouton au second plan avant.

**Entraînement.** 8 items de la section choisie, ciblés vers 70 % de réussite (b proche de θ - 0,85 de la section),
en évitant les items réussis à l'entraînement dans les 7 derniers jours. Correction et explication après chaque
réponse. Les réponses sont gardées (`jlpt_responses`, mode `drill`) mais ne changent pas l'estimation : seul un test
la change.

**Vers les révisions.** Un item de vocabulaire peut nommer le mot d'Akane qu'il teste (`word`). Après une erreur à
l'entraînement sur un tel item, si l'apprenant n'a pas encore la carte de sens, un bouton « Ajouter à mes
révisions » crée la carte comme le fait la fin d'une histoire (due demain, compte dans le quota du jour). Rien
d'automatique : la charge quotidienne reste choisie. La grammaire n'entre pas dans le modèle de cartes (cartes =
mots), elle n'est donc pas envoyée aux révisions.

**Données.** Migration additive `0012` (down_revision `0009` pour l'instant ; deux autres chantiers prennent 0010 et
0011, à rebaser à la fusion) : tables `jlpt_attempts` (apprenant, début, fin, graine, estimations) et
`jlpt_responses` (essai ou entraînement, item, choix, juste, b, section, date). Un apprenant ne voit jamais les
essais d'un autre (404).

**API.** `GET /api/jlpt` (aperçu), `POST /api/jlpt/tests` (commencer ou reprendre), `GET /api/jlpt/tests/{id}`,
`POST /api/jlpt/tests/{id}/answer`, `GET /api/jlpt/drill?section=`, `POST /api/jlpt/drill/answer`,
`POST /api/jlpt/drill/add-word`. Les items envoyés au navigateur n'ont pas la bonne réponse. La question qu'un test attend n'est ni proposée ni corrigée
en entraînement (409) : la correction d'entraînement donnerait la réponse.

**Sessions en France.** Données de la recherche (1.4), affichées comme telles avec « à vérifier sur le site officiel
(jlpt.jp) et celui de l'Inalco » : décembre 2026 (dimanche 6 décembre, Arcueil, passée) ; juillet 2027 à l'Inalco,
dates non publiées, inscriptions probablement au printemps (vers mars).

**Plan d'étude.** Repris de la recherche 4.1 et 4.2, en phrases courtes, avec le calcul honnête : 15 minutes 5 jours
sur 7 font environ 65 heures par an, loin des 300 à 400 heures entre deux niveaux. Akane est un socle.
