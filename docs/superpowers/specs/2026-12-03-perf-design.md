# Pages that load faster (2026-12-03)

The learner found that pages take a while to load fully. Measured first, then fixed what the measures pointed at.

## How it was measured

- Built app (`npx vite build`) served by a small Node server that copies `frontend/nginx.conf.template` (gzip, cache
  headers, SPA fallback, `/api` proxy), backend `scripts/dev_server.py --seed` on SQLite.
- Headless Chrome (puppeteer-core) as a phone: 390x844, 1.6 Mbps down, 750 kbps up, 150 ms RTT, CPU slowed 4x,
  French learner. Google Fonts reached for real (through the sandbox's proxy, same throttling).
- Cold: new profile, empty cache. Warm: reload with the cache. Median of 3 runs. FCP: first contentful paint.
  LCP: largest contentful paint. API done: last `/api` answer. Times in ms from navigation start.

## What the measures said

1. **The Google Fonts stylesheet blocked the first paint.** `css2?family=Shippori+Mincho...&family=Zen+Kaku+Gothic+New...`
   is 800 kB raw, **206 kB on the wire** (850 `@font-face` rules, one per slice of Japanese glyphs and per weight),
   from a third-party origin, render-blocking. With the 214 kB main chunk it held every cold first paint to about 3 s.
2. **One 214 kB (gzip) main chunk** held every screen, both dictionaries (fr 27 kB, en 26 kB gzip), wanakana and
   React. Only the writing screen was split. nginx compressed at its default level 1 (252 kB on the wire).
3. **Fonts are the largest bytes of a cold visit**: 8 slice files (330 kB) for Home, 13 (420 kB) for a story,
   **41 (735 kB) for the Labo**, whose many headings in Shippori Mincho 800 pull 19 slices on their own.
4. The API is not the problem: every endpoint answers in 4 to 30 ms locally, with 1 to 15 queries (no N+1 found;
   content JSON is read once per process, `lru_cache`). Home makes 6 calls, `/api/me` twice (App and Home).
   Waterfall on Home: `/me`, then `POST /session/start`, then (session done) `/vigil` and `/suggestions`.
5. Cache headers were already right: `/assets/` immutable for a year, `index.html` no-cache, audio a week.
   Illustrations are already loaded per need (`import.meta.glob`, one chunk per SVG).

## What changed

- `index.html`, `src/lib/webfonts.js`: the fonts stylesheet is loaded as `media="print"` (never render-blocking) and
  switched to `all` once loaded. Until then, and if Google cannot be reached, the device's fonts draw the text
  (`display=swap` already allowed that for the font files).
- `src/App.jsx`, `src/lib/chunks.js`: every screen but Home is its own chunk (`screen(() => import(...))`). The chunk
  of the route the page opens on is fetched before the first render (`preloadRoute`, in `main.jsx`), so a deep link
  is not delayed by a Suspense fallback; Session, Stories, Story, Progress, Village, Labo and Profile are fetched once
  the page has loaded and the network is quiet. A chunk that a new release removed (404) reloads the page once
  (no loop: at most once a minute).
- Home no longer imports the profile editor, the scenes screen or the reading judge (wanakana): `lib/profile.js`,
  `lib/cards.js`, `components/SceneSuggestion.jsx` (re-exported from their old places).
- `src/i18n/index.js`: French stays in the main chunk (fallback of every key); English is its own chunk, fetched
  before the first render only when English is the language shown (`loadDictionary`; tests register it at once).
- `src/api.js`: concurrent `getMe()` calls share one request.
- nginx: `gzip_static on` with files compressed at `-9` in the Dockerfile (no gzip work per request on a 250m CPU
  limit, 16% smaller than level 1), `gzip_comp_level 6` for the API answers, `gzip_proxied any`. Brotli is not in the
  nginx-unprivileged image; not added.

Main chunk: **214 kB -> 120 kB gzip** (707 -> 374 kB raw); main CSS 28.7 -> 7.9 kB gzip. On the wire, as nginx
served it: 252 kB (level 1) -> 119 kB (precompressed `-9`).

## Before / after (phone profile, median of 3)

| Page | FCP before | FCP after | LCP before | LCP after | API done before | API done after |
|---|---|---|---|---|---|---|
| Home, cold | 2908 | 524 | 3808 | 2308 | 3693 | 2188 |
| Session, cold | 2932 | 516 | 3392 | 2848 | 3361 | 2717 |
| Story, cold | 2964 | 500 | 3472 | 2764 | 3596 | 2547 |
| Labo, cold | 2956 | 524 | 6588 | 6184 | 5206 | 4721 |
| Home, warm | 368 | 296 | 1184 | 896 | 1129 | 835 |
| Session, warm | 328 | 256 | 732 | 652 | 771 | 631 |
| Story, warm | 352 | 300 | 804 | 780 | 967 | 681 |
| Labo, warm | 444 | 348 | 1084 | 848 | 1505 | 1692 |

Moving between tabs inside the app (Home -> Stories, Progress, Village, Labo, a story) is unchanged within noise
(250 to 1400 ms, bound by the API answers and by font slices for glyphs not yet seen). The bytes of a cold visit are
about the same (the screens fetched ahead were in the main chunk before), but they no longer delay the first paint.

## What is left, and what is not ours

- **Fonts on the Labo** (41 files, 735 kB cold) are the largest cost left. Two options, both a design choice:
  set Shippori Mincho headings to 700 instead of 800 (one family-weight less: about 30 kB less CSS and about half of
  the Labo's slices), or self-host fonts subset to Akane's glyphs (kana, the 546 kanji, Latin), cached for a year.
- **In production** every request goes through the company SSO and a Cloudflare tunnel: each `/api` call and each
  chunk pays their round trips and the SSO's session check, which the local measures do not include. That makes the
  number of sequential calls (Home: `/me` -> `/session/start` -> `/vigil` + `/suggestions`) matter more than the
  endpoints' own 4 to 30 ms. Cloudflare may also recompress (brotli) on its side.
- **Pods sleep from 01:00 to 06:00 Paris** (`offhours`): then the app does not answer at all; the first visit after
  06:00 can meet pods still starting (the backend imports in about 2 s, plus the image pull and readiness). The
  backend runs with a 500m CPU limit and one uvicorn worker, so endpoints are about twice as slow as measured here.
