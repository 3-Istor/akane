# Content

Words: `words/*.json`, each a JSON array of
`{slug, jp, reading, meaning_fr, pos, example_jp?, example_fr?, freq_rank, tags}`.
Stories: `stories/*.json`, one object each:
`{slug, title_jp, title_fr, theme, level, sort_order, segments:[{t, r?, g?}], translation_fr, word_slugs}`.

Rules: slug matches `^[a-z0-9-]+$` and is unique; `freq_rank` is unique; `reading` is
hiragana, katakana or ー only; `example_jp` and `example_fr` come together; every story
segment containing kanji has `r`; every `word_slugs` entry exists; no em dash anywhere.

`python -m app.content.sync` validates and upserts by slug (never deletes). It runs from
`backend/migrate` after the migrations. The `sample-` files are placeholders.
