# Akane, tranche 1 : Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Japanese-learning web app (Akane) where Brian signs in, takes a placement test, does a daily session (FSRS vocabulary reviews then a short story), and sees honest progress.

**Architecture:** The CNP fullstack template: FastAPI backend (routers / schemas / services / models), React (Vite) frontend served by nginx, PostgreSQL. Content (words, stories) lives as JSON in `backend/content/` and is synced into the database by `backend/migrate` after Alembic. Identity comes from the Keycloak JWT the gateway forwards.

**Tech Stack:** Python 3.13+, FastAPI 0.165, SQLAlchemy 2.1, Alembic, `fsrs==6.3.4`, `PyJWT[crypto]`; React 19, Vite 8, vitest.

**Spec:** `docs/superpowers/specs/2026-11-30-akane-design.md`

## Global Constraints

- All user-facing text in French. Japanese shown with furigana where kanji appear.
- No em dash (—) anywhere in user-facing text or content files.
- No call to any AI model from the running app.
- No emoji in the UI; icons are inline stroke SVG.
- Look: indigo ground `#1d2a4a`, paper `#f3ead8`, ink `#1b1b1f`, vermilion `#c63a22`, dark outline `#0f1830`; Shippori Mincho for Japanese and titles, Zen Kaku Gothic New for body; buttons and cards with 2.5px dark outline and hard offset shadow (4px 4px 0 for buttons, 6px 6px 0 for cards); segmented progress bar. Reference: `docs/design/maquette-D.dc.html`.
- All theme values live in `frontend/src/theme/tokens.css` as CSS variables.
- "Day" means the calendar date in `Europe/Paris`. Week = Monday to Sunday.
- FSRS desired retention 0.9. New words per day default 8 (0 to 30).
- A card is **solid** when `verified` is true and `stability >= 21`. `verified` becomes true at the first review rated 3 or 4.
- Weekly goal: 5 completed days out of 7. No streak, no XP.
- Every endpoint is under `/api/`, needs a signed-in user, and only touches that user's rows. `/health` stays open.
- Template rules hold: migrations are Alembic, backward compatible; nothing created at startup; dependencies pinned exactly; `make check` passes.
- Do not edit `.github/`, `backend/Dockerfile`, `frontend/Dockerfile` or `deploy/`.

## Review Focus

1. A second user (friend later) must never see or change Brian's cards: every query filters by `user_id`. Test: review another user's card id answers 404.
2. Starting the session twice the same day must not introduce 16 new words. Test in Task 4.
3. Re-running content sync must not duplicate items or break existing cards when a word's text changes. Test in Task 3.
4. A token without `sub`, expired or from the wrong issuer must be refused with 401. Test in Task 1.
5. The phone layout at 375px wide must not overflow horizontally, and every button is at least 44px high. Check in Task 9.

---

### Task 1: Data model, identity and test harness

**Files:**
- Modify: `backend/requirements.txt` (add `fsrs==6.3.4`, `PyJWT[crypto]==2.10.1` or the latest 2.x that installs)
- Modify: `backend/app/config.py` (add `oidc_issuer: str = "https://auth.3istor.com/realms/akane"`)
- Modify: `backend/app/models.py`, `backend/app/database.py` (add `get_db`)
- Create: `backend/app/security.py`, `backend/app/services/users.py`, `backend/migrations/versions/20261130_0002_learning.py`
- Modify: `backend/app/conftest.py` (fixtures `db`, `client`, `as_user`)
- Test: `backend/app/test_security.py`, existing `backend/app/test_migrations.py`

**Interfaces:**
- Produces models (SQLAlchemy 2 typed `Mapped`):
  - `User(id, sub: str unique, display_name: str, new_per_day: int=8, placement_done: bool=False, created_at)`
  - `Item(id, slug: str unique, kind: str="word", jp, reading, meaning_fr, pos, example_jp: str|None, example_fr: str|None, freq_rank: int, tags: JSON list)`
  - `Card(id, user_id FK, item_id FK, state: int, step: int|None, stability: float|None, difficulty: float|None, due: datetime tz, last_review: datetime|None, verified: bool=False, introduced_at: datetime tz)`, unique `(user_id, item_id)`, index `(user_id, due)`
  - `ReviewLog(id, user_id, card_id, rating: int, reviewed_at, duration_ms: int|None, stability_after: float, due_after: datetime)`
  - `Story(id, slug unique, title_jp, title_fr, theme, level: int, segments: JSON, translation_fr: str, word_slugs: JSON list, sort_order: int)`
  - `StoryRead(id, user_id, story_id, finished_at)`, unique `(user_id, story_id)`
  - `DayLog(id, user_id, day: date, completed_at)`, unique `(user_id, day)`
- Produces `get_db() -> Iterator[Session]` in `app/database.py`.
- Produces `current_claims(authorization: str = Header("")) -> dict` and `current_user(claims=Depends(current_claims), db=Depends(get_db)) -> User` in `app/security.py`; `current_user` calls `get_or_create_user(db, sub, display_name) -> User` from `app/services/users.py` (display_name from `given_name`, else `preferred_username`, else "toi").
- Produces test fixtures: `db` (fresh SQLite file per test, schema from `Base.metadata.create_all`, test-only), `client` (TestClient with `get_db` overridden), `as_user(sub="u1", name="Brian")` (overrides `current_claims`, returns the claims dict).

- [ ] Step 1: Write `test_security.py`: `test_missing_token_is_401` (GET `/api/me` with no override → 401), `test_token_without_sub_is_401` (override `_decode` to return `{}` → 401), `test_first_call_creates_user` (as_user then `get_or_create_user` twice gives one row). `/api/me` comes in Task 4; until then use a tiny probe route registered in the test.
- [ ] Step 2: Run `cd backend && python -m pytest app/test_security.py -q` → FAIL.
- [ ] Step 3: Implement models, `get_db`, `security.py` (JWT verification as in `.claude/skills/using-cnp-services/reference/identity.md`, with decoding isolated in `_decode(token) -> dict` so tests can patch it), `services/users.py`, and migration 0002 (hand-written `op.create_table` calls matching the models, `down_revision = "0001"`).
- [ ] Step 4: Run `python -m pytest -q` → all PASS, including `test_migrations.py`.
- [ ] Step 5: Commit `feat: learning data model and sign-in`.

### Task 2: Spaced repetition service

**Files:** Create `backend/app/services/srs.py`; Test `backend/app/test_srs.py`

**Interfaces:**
- Consumes: `Card` model.
- Produces:
  - `new_card(user_id: int, item_id: int, now: datetime) -> Card` (state Learning, due now, introduced_at now)
  - `apply_review(card: Card, rating: int, now: datetime) -> ReviewLog` (mutates card, sets `verified=True` when rating >= 3, returns an unsaved log)
  - `preview_intervals(card: Card, now: datetime) -> dict[int, int]` (rating → seconds until due, computed without mutating)
  - `is_solid(card: Card) -> bool`
  - `SOLID_DAYS = 21`, `DESIRED_RETENTION = 0.9`
  - Module-level `scheduler(fuzz: bool = True) -> fsrs.Scheduler`

- [ ] Step 1: Tests: `test_good_pushes_due_later_than_again` (from a new card, interval for 3 > interval for 1); `test_again_comes_back_within_a_day`; `test_verified_only_after_good_or_easy` (rating 2 keeps verified False, rating 3 sets it); `test_is_solid_needs_verified_and_21_days` (stability 30 + verified False → False; stability 21 + verified True → True; 20.9 → False); `test_preview_does_not_mutate`.
- [ ] Step 2: Run → FAIL.
- [ ] Step 3: Implement by converting to and from `fsrs.Card` (fields card_id, state, step, stability, difficulty, due, last_review). Use `enable_fuzzing=False` in tests via `scheduler(fuzz=False)`.
- [ ] Step 4: Run → PASS. Step 5: Commit `feat: FSRS scheduling`.

### Task 3: Content format, validation and sync

**Files:** Create `backend/app/content/schema.py`, `backend/app/content/sync.py` (runnable as `python -m app.content.sync`), `backend/content/words/00-sample.json`, `backend/content/stories/00-sample.json`, `backend/content/README.md`; Modify `backend/migrate`; Test `backend/app/test_content.py`

**Interfaces:**
- Word file: JSON array of `{"slug","jp","reading","meaning_fr","pos","example_jp"?, "example_fr"?, "freq_rank", "tags":[]}`.
- Story file: one JSON object `{"slug","title_jp","title_fr","theme","level","sort_order","segments":[{"t":str,"r"?:str,"g"?:str}],"translation_fr","word_slugs":[]}`.
- Produces `load_words(dir: Path) -> list[WordIn]`, `load_stories(dir: Path) -> list[StoryIn]` (Pydantic, raise `ContentError` with file and slug on any problem), `sync(db: Session, content_dir: Path) -> SyncReport(words_added, words_updated, stories_added, stories_updated)`.
- Validation rules: slug `^[a-z0-9-]+$` and unique across files; `reading` only hiragana, katakana, `ー`; `freq_rank` unique; `example_jp` and `example_fr` both or neither; no `—` in any string; every story segment containing a kanji has `r`; every `word_slugs` entry exists.
- `backend/migrate` becomes: `alembic upgrade head` then `python -m app.content.sync`.

- [ ] Step 1: Tests: `test_sync_adds_then_is_idempotent` (second sync reports 0 added, 0 updated, same row count); `test_sync_updates_changed_meaning_keeps_cards` (card on an item survives a meaning change); `test_reading_with_kanji_is_rejected`; `test_story_segment_with_kanji_needs_reading`; `test_unknown_word_slug_in_story_is_rejected`; `test_em_dash_is_rejected`; `test_repository_content_is_valid` (loads the real `backend/content`).
- [ ] Step 2: Run → FAIL. Step 3: Implement (upsert by slug; never delete items). Step 4: PASS. Step 5: Commit `feat: content files and sync`.

### Task 4: Session and reviews API

**Files:** Create `backend/app/routers/me.py`, `backend/app/routers/session.py`, `backend/app/schemas/learning.py`, `backend/app/services/session.py`, `backend/app/services/days.py`; Modify `backend/app/main.py` (include routers, drop the template's hello routes and their tests, keep `/health`, `/api/db/status`); Test `backend/app/test_session_api.py`

**Interfaces:**
- `days.today(now) -> date` (Europe/Paris), `days.week_bounds(d) -> (monday, sunday)`.
- `GET /api/me` → `{display_name, new_per_day, placement_done}`; `PATCH /api/me/settings {new_per_day: 0..30}` → same shape.
- `POST /api/session/start` → `SessionOut {due: [CardOut], new: [CardOut], story: StoryBrief|null, completed_today: bool}`. Introduces up to `new_per_day − (cards introduced today)` new cards from items without a card, by `freq_rank`. Due cards: `due <= now`, oldest first, at most 200.
- `CardOut {card_id, is_new, item: {slug, jp, reading, meaning_fr, pos, example_jp, example_fr}, intervals: {"1": s, "2": s, "3": s, "4": s}}`.
- `POST /api/reviews {card_id, rating: 1..4, duration_ms?}` → `{card_id, due, became_solid: bool, solid_count: int}`; 404 if the card is not the user's.
- `POST /api/session/complete` → `WeekOut {days: [bool]*7, done: int, goal: 5}` (idempotent per day).
- `StoryBrief {slug, title_jp, title_fr, theme}`: the first story by `sort_order` the user has not finished.

- [ ] Step 1: Tests: `test_start_introduces_new_per_day`; `test_start_twice_same_day_does_not_add_more`; `test_review_moves_due_and_logs`; `test_review_other_users_card_is_404`; `test_rating_out_of_range_is_422`; `test_became_solid_reported_once`; `test_complete_is_idempotent_and_counts_week`; `test_settings_bounds`.
- [ ] Steps 2 to 5: FAIL, implement, PASS, commit `feat: daily session and reviews API`.

### Task 5: Placement, stories and stats API

**Files:** Create `backend/app/routers/placement.py`, `backend/app/routers/stories.py`, `backend/app/routers/stats.py`, `backend/app/services/placement.py`, `backend/app/services/stats.py`; Test `backend/app/test_more_api.py`

**Interfaces:**
- `GET /api/placement` → `{items: [{slug, jp, reading}]}`: 50 items evenly spaced across `freq_rank` (all items when fewer).
- `POST /api/placement {known: [slug], unknown: [slug]}` → `{known_count}`: for each known slug without a card, `new_card` then `apply_review(rating=4)` with `verified` forced back to False; sets `placement_done`. Unknown slugs are ignored (they arrive as new words). Empty lists = skip.
- `GET /api/stories` → `[{slug, title_jp, title_fr, theme, level, read}]`; `GET /api/stories/{slug}` → full story; 404 if unknown.
- `POST /api/stories/{slug}/finish {add_words: bool}` → `{added: int}`: records `StoryRead` (idempotent); with `add_words`, creates new cards for its `word_slugs` the user lacks.
- `GET /api/stats` → `{solid, learning, total_reviews, retention_30d: float|null, week: WeekOut, per_day: [{day, reviews}] (last 14 days, zeros included)}`. `retention_30d` = share of reviews in the last 30 days rated ≥ 2 among cards that were already in Review state; null when there are none. `learning` = cards not solid.

- [ ] Step 1: Tests: `test_placement_known_words_are_not_solid`; `test_placement_sets_done_and_is_idempotent`; `test_story_finish_adds_missing_words_once`; `test_unknown_story_is_404`; `test_stats_per_day_has_14_entries`; `test_stats_counts_only_own_rows`.
- [ ] Steps 2 to 5: FAIL, implement, PASS, commit `feat: placement, stories and stats API`.

### Task 6: Beginner vocabulary (600 to 800 words)

**Files:** Create `backend/content/words/01-*.json` … by theme (people, food and drink, time, places, actions, adjectives, numbers and counters, house, school and work, travel, nature and weather, expressions); Create `scripts/check_readings.py` (cross-checks every `jp`/`reading` pair against JMdict via the `jamdict` + `jamdict-data` packages, dev-only, not in requirements.txt); Remove `00-sample.json` once real words exist.

- Words: JLPT N5 level, plus N4 words useful for cooking, tea and daily life. `freq_rank` 1 = most useful first (Brian's daily life, very common words before rarer).
- `meaning_fr`: short, natural French, the main sense first (two senses at most, separated by ` ; `).
- `example_jp`: short, N5 grammar, natural, using the word; `example_fr` faithful. Original sentences (no copy from Tatoeba or textbooks).
- Run `python -m pytest app/test_content.py -q` and `python scripts/check_readings.py` → no error; any pair JMdict does not know is listed and fixed or justified.
- Commit `content: beginner vocabulary`.

### Task 7: Eight short stories

**Files:** Create `backend/content/stories/01-*.json` … `08-*.json`; Remove the sample story.

- 150 to 300 characters each, N5 grammar, vocabulary mostly from Task 6 (aim ≥ 90 % known by a learner at N5), every kanji segment with its reading, glosses `g` on content words.
- Themes: a ramen or gyūdon evening, a green-tea shop in Kyoto, a morning in Tokyo, an Edo-period craftsman, a market and shopping list, rain and an umbrella, a student before exams, a trip on the shinkansen. A continuing character is allowed, original, never from existing media.
- `word_slugs`: the story's useful words that exist in the vocabulary.
- Test `test_repository_content_is_valid` passes. Commit `content: first stories`.

### Task 8: Frontend foundation

**Files:** Create `frontend/src/theme/tokens.css`, `frontend/src/theme/base.css`, `frontend/src/api.js`, `frontend/src/router.js`, `frontend/src/components/{Button,Segments,Kana,Icon}.jsx`, `frontend/public/manifest.webmanifest`, `frontend/public/icons/*` (SVG source + 192 and 512 PNG + apple-touch-icon, an original vermilion circle with 茜 on indigo); Modify `frontend/index.html` (lang fr, title Akane, fonts, manifest, theme-color, apple meta), `frontend/src/main.jsx`, `frontend/src/App.jsx`, `frontend/package.json` (vitest, `npm test`), delete `frontend/src/style.css`; Test `frontend/src/lib/*.test.js`

**Interfaces:**
- `api.js`: `getMe()`, `updateSettings(n)`, `startSession()`, `review(cardId, rating, durationMs)`, `completeSession()`, `getPlacement()`, `postPlacement(known, unknown)`, `listStories()`, `getStory(slug)`, `finishStory(slug, addWords)`, `getStats()`. Each throws `ApiError(status, detail)` on non-2xx; network failure throws `ApiError(0, "hors ligne")`.
- `router.js`: hash routes `#/` (home), `#/session`, `#/placement`, `#/story/:slug`, `#/progress`; `useRoute() -> {name, params}`, `go(path)`.
- `lib/format.js`: `formatInterval(seconds) -> "10 min" | "2 jours" | "3 mois"` (French, singular/plural correct); test it.
- `components/Kana.jsx`: renders story segments with `<ruby>`; `lib/segments.js`: `segmentsToText(segments)`; test it.

- [ ] Write the two tests, run `npm test` → FAIL, implement, PASS; `npm run build` passes; commit `feat: frontend foundation and theme`.

### Task 9: Home, placement and review screens

**Files:** Create `frontend/src/screens/{Home,Placement,Session,ReviewCard}.jsx` and their CSS modules or plain CSS files next to them.

- Home: greeting with `display_name`; one big "Session du jour" button showing counts (révisions dues, nouveaux mots, histoire); week as seven dots with the goal; mots solides count; links to Progression and to the stories list. First visit with `placement_done` false: invite to the placement test with a "plus tard" option.
- Placement: one word at a time, two buttons "Je connais" / "Je ne connais pas", progress segments, "Passer" link; posts at the end, then home.
- Session: due cards then new cards, segmented progress (one segment per card, current segment vermilion), card flips on tap (front: jp only; back: reading, meaning, example with the word underlined in vermilion); four rating buttons with `formatInterval` labels; on `became_solid`, a hanko stamp (覚) animates onto the card (scale and rotate, 400ms, respects `prefers-reduced-motion`); after cards, the story if any, then "Terminé" which calls `completeSession` and shows the week.
- Network error: a calm banner "Pas de connexion, ta réponse n'est pas enregistrée" and the card stays.
- Check at 375px: no horizontal overflow, buttons ≥ 44px.
- `npm run build` passes; commit `feat: home, placement and review screens`.

### Task 10: Story reader and progress screens

**Files:** Create `frontend/src/screens/{Story,Stories,Progress}.jsx`.

- Story: title, furigana on (toggle "furigana" on/off, remembered in localStorage inside try/catch), tap a glossed segment to see its gloss in a small paper popover; "Voir la traduction" reveals `translation_fr`; "J'ai fini" with a checkbox "Ajouter les mots de l'histoire à mes révisions" (checked) → `finishStory`.
- Stories: list with read state.
- Progress: mots solides (big, with hanko), en cours, révisions totales, rétention sur 30 jours (or "pas encore assez de données"), week dots, a 14-day bar chart in plain SVG (bars in paper colour, today in vermilion, French day labels).
- Build passes; commit `feat: story reader and progress`.

### Task 11: Repository documentation

**Files:** Modify `AGENTS.md` (first lines: what Akane does; tickets `none yet`; docs `docs/`), `README.md` (short French intro, how to run, how to add content); Create `docs/roadmap.md` (spec section 9 plus the research top 8), `docs/decisions/0001-fsrs.md`, `0002-content-in-repo.md`, `0003-no-ai-in-app.md`, `0004-oidc-issuer-default.md`, `0005-no-streak.md`, `docs/content-sources.md` (licences: JMdict CC BY-SA 4.0 used only to check readings, KanjiVG CC BY-SA 3.0 for later; all sentences and stories original).
- Commit `docs: project documentation`.

### Task 12: Deploy and verify

- Push to the CNP repository, `cut_release`, follow until running; check the backend logs show the content sync report; open the app, sign in, take the placement test, review cards, read a story, see stats. Fix forward with new releases.
