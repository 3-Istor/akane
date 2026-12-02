# Content

Words: `words/*.json`, each a JSON array of
`{slug, jp, reading, meaning_fr, meaning_en?, pos, example_jp?, example_fr?, example_en?, freq_rank, tags}`.
Stories: `stories/*.json`, one object each:
`{slug, title_jp, title_fr, title_en?, theme, level, sort_order, segments:[{t, r?, g?, ge?, s?}], translation_fr,
translation_en?, word_slugs}`. `g` is the French gloss, `ge` the English one.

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
