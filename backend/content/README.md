# Content

Words: `words/*.json`, each a JSON array of
`{slug, jp, reading, meaning_fr, meaning_en?, pos, example_jp?, example_fr?, example_en?, freq_rank, tags}`.
Stories: `stories/*.json`, one object each:
`{slug, title_jp, title_fr, title_en?, theme, level, sort_order, segments:[{t, r?, g?, ge?, s?}], translation_fr,
translation_en?, word_slugs, quiz?, mystery?}`. `g` is the French gloss, `ge` the English one.

`quiz` (Lire mieux, `docs/superpowers/specs/2026-12-02-lire-mieux-design.md`): exactly three questions
`{kind: "story"|"word", q_fr, q_en, choices_fr: [3], choices_en: [3], answer: 0..2, seg}`, one of them `word`
(it names the word's segment text); `seg` is the segment where the answer is read. `mystery`:
`{q_fr, q_en, a_fr, a_en, seg}`, a curiosity question whose answer is in segment `seg`, past the first sentence.
`test_every_repository_story_has_a_quiz_and_a_mystery` requires both in every story.

Rules: slug matches `^[a-z0-9-]+$` and is unique; `freq_rank` is unique; `reading` is
hiragana, katakana or ー only; `example_jp` and `example_fr` come together; every story
segment containing kanji has `r`; `example_en` needs `example_jp` and `ge` needs `g`; every `word_slugs` entry exists; no em dash anywhere.

English fields are optional for the loader: the API falls back to French when one is missing
(`docs/superpowers/specs/2026-12-02-english.md`). `test_repository_content_is_all_in_english`
requires them all (marked xfail until the translations are in).

`python -m app.content.sync` validates and upserts by slug (never deletes). It runs from
`backend/migrate` after the migrations. The `sample-` files are placeholders.

Ear dojo: `dojo/pairs.json`, one object `{contrasts, words: [{slug, jp, reading, meaning_fr, meaning_en, accent?, audio_slug?}],
pairs: [{id, contrast, words: [2 or 3 slugs]}]}`, read at runtime by `app/content/dojo.py` (never synced to the database).
Words of a pair are read differently, except pitch pairs (one reading, an `accent` each, 0 flat or n: falls after mora n, which
must sound different on a word said alone). `audio_slug` names a word of `words/` read the same way whose single-voice audio the
demo may play (never on a pitch pair). Every word belongs to a pair; no em dash.

## JLPT bank

`jlpt/items/*.json`: JSON arrays of original items for the adaptive JLPT test and the drills
(never copied or closely paraphrased from official or commercial questions):
`{id, level: N5|N4|N3, type, b, stem?, target?, sentence?, passage?, question?, options: [{t, ok?}] x4,
explanation_fr, explanation_en, word?}`. Types: `kanji_reading`, `orthography`, `context`, `paraphrase`
(vocabulary), `grammar_form`, `sentence_order` (grammar), `reading_short` (reading). `b` is the Rasch
difficulty, within 0.5 of the seed of its level and type (`app/content/jlpt.py`, `seed_b`). Rules checked by
`app/content/jlpt.py`: unique ids, four distinct options and exactly one `ok`, `target` once in `stem`, kanji
reading targets with kanji and kana options, orthography targets in kana and options in kanji or katakana,
one `（　）` in gap sentences, sentence order stems with three `＿＿` and one `＿★＿` whose pieces rebuild
`sentence` with the `ok` piece in the star slot, `word` an existing word slug, no em dash.
`jlpt/listening/*.json`: listening scripts waiting for audio (`tools/voice/prompt-jlpt.md`).
The sync validates both; the app reads the bank from the files.

## Word packs

`packs/*.json`: themed packs the learner adds to the reviews by hand (first one: `survie.json`, the survival kit of
the expedition, Labo flag `survival`; `docs/superpowers/specs/2026-12-02-kon-veillee-survie-design.md`).
`{slug, title_fr, title_en, groups: [{id, name_fr, name_en, jp}], words}`; each word is a new word (the fields of
`words/*.json` plus `group`, `in_game?`, `first_night?`) or a reference to an existing one, `{ref, group, in_game?,
first_night?}`. New words are loaded by the sync as items of kind `pack` (tags `pack-<slug>`, `<slug>-<group>`,
`in-game-ui`), which never come as daily new words, in the placement test or as pre-test choices. `in_game`: the word
is shown as such in the game's Japanese interface; set it only when sure, never invent a game string. Checked by
`app/content/packs.py`: known groups, existing references, slugs and `freq_rank` used by no word, no em dash.

## Les quartiers du sanctuaire

`quartiers.json`: the 12 districts of the progress map, one per theme file of `words/`:
`{id, theme, tag, name_jp, name_reading, name_fr, name_en, resident, line_jp, line_fr, line_en, story, curiosities:
[{slug, text_fr, text_en}] x 5 to 10}`; `tag` is the theme's tag carried first by every word of that file.
`tiers.csv`: the ring of each word (`theme,slug,jp,reading,meaning_fr,jlpt,freq_rank,tier,reason`, `tier` 1, 2 or 3),
proposed by `python3 tools/content/tiers.py --propose`; edit `tier` by hand and write `main` in `reason` to keep it at
the next proposal. Checked by `app/content/quartiers.py` and the sync: known word in its own theme, one row per word,
known curiosity words and stories, every theme a district, no em dash. Read at runtime. Design:
`docs/superpowers/specs/2026-12-05-quartiers.md`.

## Les épisodes

`episodes/arcs.json` (the arcs: `{id, season, title_jp, title_reading, title_fr, title_en, line_fr, line_en, episodes}`)
and `episodes/<id>.json` (one episode: `{id, arc, starter?, opens?, quest?, title_*, summary_fr, summary_en, words,
new_words, scenes: [{id, caption_fr, caption_en, decor: {time, season, weather, ground, props: [{id, art, x, z, scale?,
flip?, lit?, name?}]}, cast: [{who, x, facing}], beats: [{id?, stage?: [moves], line? | choose?}]}]}`). Lines are the
world's format (`{who, seg, fr, en, pose?}`), inhabitants and drawings the world's. Checked by
`app/content/episodes.py` and the sync: words known and declared, at most 2 new words of the `monde` pack, every
segment a word or glossed, a speaker on stage, known decor and quest, a right option per choice, no em dash.
`make episodes-check LINES=1` lists the lines to review. Design: `docs/superpowers/specs/2026-12-06-episodes-design.md`.
