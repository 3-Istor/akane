"""Home in a real browser under fixed throttling: render times, layout shift, bytes, requests and frame times, against
tools/qos/browser-budget.json (medians of several visits; docs/qualite-de-service.md). Then the moves between the four
tabs (the render each slide waits for) and Moi and the village at rest, drawn from their flat pictures.

Needs Playwright (pip install playwright), Chrome or Playwright's Chromium, frontend/dist (npm run build) and
PostgreSQL (DB_TYPE=postgres...). Starts the dev backend on the heavy dataset and tools/qos/serve.py itself.
"""
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

from conftest import BACKEND, HERE, ON_POSTGRES, RESULTS

ROOT = HERE.parents[1]
DIST = ROOT / "frontend" / "dist"
BUDGET = json.loads((HERE / "browser-budget.json").read_text(encoding="utf-8"))

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - the backend's own virtualenv has no Playwright
    sync_playwright = None

READY = ON_POSTGRES and sync_playwright is not None and (DIST / "index.html").exists()
if os.environ.get("QOS_REQUIRE_BROWSER") and not READY:  # make qos-browser and CI: never skipped in silence
    raise RuntimeError("the browser service levels need DB_TYPE=postgres, Playwright and frontend/dist")
pytestmark = pytest.mark.skipif(not READY, reason="needs DB_TYPE=postgres, Playwright and frontend/dist")

# Collected in the page from its first byte: paints, layout shifts, when Home is ready (session button and progress
# card drawn), the last change inside <main> (Home complete: every block of the fresh answer in place).
INIT = r"""
(() => {
  window.__m = {cls: 0, fcp: null, ready: null, last: 0};
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (e.name === 'first-contentful-paint') __m.fcp = e.startTime })).observe({type: 'paint', buffered: true});
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) __m.cls += e.value })).observe({type: 'layout-shift', buffered: true});
  // Le calendrier d'Akane's decor ([data-decor]: the living session button's drawings, its petals) comes once Home
  // rests, after the blocks: it is decoration, not a block of the answer, so its changes do not move "complete".
  const decor = n => !!(n.nodeType === 1 ? n.closest('[data-decor]') : n.parentElement?.closest('[data-decor]'));
  const counts = r => {
    if (decor(r.target)) return false;
    const nodes = [...r.addedNodes, ...r.removedNodes];
    return !(nodes.length && nodes.every(decor));
  };
  new MutationObserver(records => {
    const main = document.querySelector('main');
    if (main && records.some(r => main.contains(r.target) && counts(r))) __m.last = performance.now();
    if (!__m.ready && document.querySelector('.home__progress') && document.querySelector('.home__session')) __m.ready = performance.now();
  }).observe(document, {subtree: true, childList: true, characterData: true});
})();
"""

# Frame intervals while Home sits still (the shrine's animations), sampled with requestAnimationFrame.
FRAMES = """(ms) => new Promise(done => {
  const t = []; let last = performance.now(); const end = last + ms;
  const tick = now => { t.push(now - last); last = now; if (now < end) requestAnimationFrame(tick); else done(t) };
  requestAnimationFrame(tick);
})"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(url, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"{url} did not answer within {seconds} s")


@pytest.fixture(scope="module")
def site():
    """The heavy dataset, the dev backend on it and the production build served like nginx: the site's URL."""
    py = os.environ.get("QOS_BACKEND_PYTHON") or (
        str(BACKEND / ".venv/bin/python") if (BACKEND / ".venv/bin/python").exists() else sys.executable)
    env = dict(os.environ, OTEL_TRACES_EXPORTER="none")
    seeded = subprocess.run([py, str(HERE / "seed.py")], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert seeded.returncode == 0, f"seed.py failed:\n{seeded.stdout[-2000:]}\n{seeded.stderr[-4000:]}"
    api_port, web_port = free_port(), free_port()
    log = tempfile.TemporaryFile(mode="w+")  # the dev backend's output, shown if it never answers
    served = tempfile.NamedTemporaryFile(prefix="qos-served-", suffix=".log", delete=False)
    served.close()
    procs = [
        subprocess.Popen([py, "scripts/dev_server.py", "--port", str(api_port)], cwd=BACKEND, env=env,
                         stdout=log, stderr=subprocess.STDOUT),
        subprocess.Popen([sys.executable, str(HERE / "serve.py"), str(DIST), str(web_port),
                          f"http://127.0.0.1:{api_port}"], env=dict(env, QOS_SERVE_LOG=served.name)),
    ]
    try:
        try:
            wait_for(f"http://127.0.0.1:{api_port}/health")
        except RuntimeError:
            log.seek(0)
            raise RuntimeError(f"the dev backend did not start:\n{log.read()[-4000:]}") from None
        base = f"http://127.0.0.1:{web_port}"
        wait_for(base + "/")
        yield {"base": base, "served": Path(served.name)}
    finally:
        for p in procs:
            p.terminate()
            p.wait(10)
        log.close()
        Path(served.name).unlink(missing_ok=True)


def served_paths(site):
    """Every path that reached the server so far (tools/qos/serve.py, QOS_SERVE_LOG)."""
    return site["served"].read_text(encoding="utf-8").splitlines()


WAIT_SW = "navigator.serviceWorker && navigator.serviceWorker.controller"


def visit(browser, site, warm):
    """One visit of Home in a fresh context (cold), or a second visit of the same context (warm: the daily case:
    the service worker installed by the first visit serves the app's code)."""
    base = site["base"]
    net = BUDGET["network"]
    ctx = browser.new_context(viewport=BUDGET["viewport"], device_scale_factor=3, is_mobile=True, has_touch=True,
                              locale="fr-FR")
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", dict(offline=False, latency=net["latency_ms"],
                                                     downloadThroughput=net["down_bytes_s"],
                                                     uploadThroughput=net["up_bytes_s"]))
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": BUDGET["cpu_slowdown"]})
    if warm:
        page.goto(base + "/#/", wait_until="networkidle")
        page.wait_for_timeout(BUDGET["settle_ms"])
        page.wait_for_function(WAIT_SW, timeout=45_000)  # installed: the app shell is in its cache
        # Another site in between (localhost, not 127.0.0.1): a new renderer whose memory cache is empty, as when
        # the app is opened again hours later; the disk cache and the service worker's stay.
        page.goto(base.replace("127.0.0.1", "localhost") + "/__qos/blank")
        page.wait_for_timeout(300)
    before = len(served_paths(site))
    sizes, urls = {}, []
    cdp.on("Network.requestWillBeSent", lambda e: urls.append(e["request"]["url"].replace(base, "")))
    cdp.on("Network.responseReceived", lambda e: sizes.setdefault(e["requestId"], [e["response"]["url"], 0]))
    cdp.on("Network.loadingFinished",
           lambda e: sizes.get(e["requestId"], [None, 0]).__setitem__(1, e["encodedDataLength"]))
    page.goto(base + "/#/", wait_until="commit")
    page.wait_for_function("window.__m && window.__m.ready", timeout=30_000)
    page.wait_for_timeout(BUDGET["settle_ms"])  # late shifts, the prefetch of the next screens
    # Main-thread work of Home at rest (the shrine, Kon and the lanterns living): before the frame sample, whose
    # requestAnimationFrame loop would itself make a main-thread frame at every vsync.
    cdp.send("Performance.enable")
    task = lambda: next(x["value"] for x in cdp.send("Performance.getMetrics")["metrics"] if x["name"] == "TaskDuration")  # noqa: E731
    t0 = task()
    page.wait_for_timeout(BUDGET["busy_sample_ms"])
    busy = (task() - t0) * 1000
    frames = page.evaluate(FRAMES, BUDGET["frames_sample_ms"])
    m = page.evaluate("window.__m")
    news = page.evaluate("Boolean(document.querySelector('.home__news'))")
    prefetch = page.evaluate("performance.getEntriesByName('akane:prefetch-tabs').map(e => e.startTime)")
    ctx.close()
    code = [p for p in served_paths(site)[before:] if p.split("?")[0].endswith((".js", ".css")) and p != "/sw.js"]
    fonts = sum(n for u, n in sizes.values() if u and u.endswith(".woff2"))
    frames = sorted(frames[1:])
    return {
        "fcp": m["fcp"], "ready": m["ready"], "complete": m["last"], "cls": m["cls"],
        "bytes": sum(n for _, n in sizes.values()), "font_bytes": fonts,
        "api": sorted({u.split("?")[0] for u in urls if u.startswith("/api/")}),
        "urls": urls,
        "frame_p95": frames[int(0.95 * (len(frames) - 1))] if frames else 0,
        "busy": busy,
        "code_from_server": code,
        "prefetch_at": prefetch,
        "news": news,
    }


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        exe = os.environ.get("QOS_CHROME") or next(
            (p for p in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable") if Path(p).exists()), None)
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        try:
            yield b
        finally:
            b.close()


@pytest.fixture(scope="module")
def visits(site, browser):
    visit(browser, site, False)  # untimed: the backend's first requests and the server's gzip cache
    return {k: [visit(browser, site, k == "warm") for _ in range(BUDGET["visits"])] for k in ("cold", "warm")}


def med(runs, key):
    return statistics.median(r[key] for r in runs)


@pytest.mark.parametrize("kind", ["cold", "warm"])
def test_browser_home_render_within_budget(visits, kind):
    runs, budget = visits[kind], BUDGET["budgets"][kind]
    measured = {k: med(runs, k) for k in ("fcp", "ready", "complete", "cls", "frame_p95", "busy")}
    measured["cls_max"] = max(r["cls"] for r in runs)
    for k in ("fcp", "ready", "complete"):
        RESULTS.append({"name": f"browser Home {kind} {k} (median of {len(runs)})", "url": "/#/", "runs": len(runs),
                        "median": measured[k], "p95": max(r[k] for r in runs), "budget_ms": budget[f"{k}_ms"],
                        "queries": 0, "max_queries": 0, "kb": med(runs, "bytes") / 1024})
    print(f"\nHome {kind}: " + ", ".join(f"{k} {v:.3f}" if k.startswith("cls") else f"{k} {v:.0f} ms"
                                      for k, v in measured.items())
          + f", bytes {med(runs, 'bytes') / 1024:.0f} KB, fonts {med(runs, 'font_bytes') / 1024:.0f} KB; "
          + "ready per visit: " + ", ".join(f"{r['ready']:.0f}" for r in runs))
    fails = [f"{k} {measured[k]:.0f} ms > {budget[f'{k}_ms']} ms" for k in ("fcp", "ready", "complete")
             if measured[k] > budget[f"{k}_ms"]]
    if measured["cls_max"] > budget["cls_max"]:
        fails.append(f"CLS {measured['cls_max']:.3f} > {budget['cls_max']}")
    if measured["busy"] > budget["busy_ms"]:
        fails.append(f"main thread busy {measured['busy']:.0f} ms per {BUDGET['busy_sample_ms']} ms at rest "
                     f"> {budget['busy_ms']} ms (an animation repainting at every frame?)")
    if measured["frame_p95"] > budget["frame_p95_ms"]:
        fails.append(f"frame time p95 {measured['frame_p95']:.0f} ms > {budget['frame_p95_ms']} ms")
    if kind == "cold":
        if med(runs, "bytes") > budget["bytes"]:
            fails.append(f"bytes {med(runs, 'bytes'):.0f} > {budget['bytes']}")
        if med(runs, "font_bytes") > budget["font_bytes"]:
            fails.append(f"font bytes {med(runs, 'font_bytes'):.0f} > {budget['font_bytes']}")
    assert not fails, f"Home {kind} over budget (median of {len(runs)} visits): " + "; ".join(fails)


def world_files():
    """The world's chunks as the size budget found them (make qos-browser writes dist/budget-report.json), plus the
    name patterns of browser-budget.json."""
    report = DIST / "budget-report.json"
    if not report.exists():
        assert not os.environ.get("QOS_REQUIRE_BROWSER"), "build with BUDGET_JSON=frontend/dist/budget-report.json"
        return list(BUDGET["never_on_home"])
    files = json.loads(report.read_text(encoding="utf-8"))["groups"]["monde"]["fileNames"]
    assert files, "no chunk of the world in the build: check the monde group of frontend/budget.json"
    return ["/" + f for f in files] + list(BUDGET["never_on_home"])


def test_browser_home_asks_one_endpoint_and_never_the_world(visits):
    never = world_files()
    for kind, runs in visits.items():
        for r in runs:
            # Home at rest fetches the other tabs' data (lib/kept.js): after Home is ready, never before.
            extra = set(r["api"]) - set(BUDGET["home_api"]) - set(BUDGET["tab_prefetch_api"])
            assert not extra, f"Home {kind} asked {sorted(extra)} besides {BUDGET['home_api']} (a cascade is back?)"
            if set(r["api"]) & set(BUDGET["tab_prefetch_api"]):
                assert r["prefetch_at"] and min(r["prefetch_at"]) > r["ready"], (
                    f"Home {kind} fetched the tabs' data before it was ready ({r['prefetch_at']} vs {r['ready']} ms)")
            assert "/api/home" in r["api"], f"Home {kind} did not ask /api/home"
            # The seeded account is three months old: Les nouveautés' tag is drawn, so CLS and bytes count it.
            assert r["news"], f"Home {kind} drew no news tag (.home__news): the measure would miss it"
            lazy = [u for u in r["urls"] if any(p in u for p in never)]
            assert not lazy, f"Home {kind} loaded {lazy}: the game world must load only on #/monde"


def test_browser_warm_visit_fetches_no_code(visits):
    """The service worker serves the app's code on a warm visit: no JS or CSS reaches the server."""
    for r in visits["warm"]:
        assert not r["code_from_server"], f"a warm visit fetched {r['code_from_server']} from the server"


CACHED_HTML = """async () => {
  const out = []
  for (const name of await caches.keys()) {
    const cache = await caches.open(name)
    for (const req of await cache.keys()) {
      const res = await cache.match(req)
      if (!(res.headers.get('content-type') || '').includes('javascript')) out.push([req.url, await res.clone().text()])
    }
  }
  return out.filter(([url, text]) => /<html/i.test(text)).map(([url, text]) => [url, text.includes('id="root"')])
}"""


def test_browser_service_worker_offline_and_behind_the_login(site, browser):
    """Offline, the stored shell opens Home from the last visit; behind an expired login, an opening goes to the login
    page and no login page is ever stored."""
    base = site["base"]
    ctx = browser.new_context(viewport=BUDGET["viewport"], is_mobile=True, has_touch=True, locale="fr-FR")
    try:
        page = ctx.new_page()
        page.goto(base + "/#/", wait_until="networkidle")
        page.wait_for_function(WAIT_SW, timeout=30_000)
        page.wait_for_selector(".home__session")
        ctx.set_offline(True)
        page.goto("about:blank")
        page.goto(base + "/#/", wait_until="load")
        page.wait_for_selector(".home__session", timeout=10_000)
        assert "Pas de connexion" in page.inner_text("body")
        ctx.set_offline(False)
        urllib.request.urlopen(base + "/__qos/login/on")
        try:
            page.goto("about:blank")
            page.goto(base + "/#/", wait_until="load")
            assert "/__login" in page.url, f"an opening behind an expired login landed on {page.url}"
            page.goto("about:blank")
            page.goto(base + "/#/stories", wait_until="load")
            assert "/__login" in page.url
        finally:
            urllib.request.urlopen(base + "/__qos/login/off")
        page.goto(base + "/#/", wait_until="networkidle")
        html = page.evaluate(CACHED_HTML)
        assert html and all(app for _, app in html), f"a page that is not the app was stored: {html}"
    finally:
        ctx.close()


# ---------------------------------------------------------------- the tabs (Fluidité, troisième passe)

TABS = BUDGET["tabs"]

# Long Animation Frames, from the page's first byte (Chrome 123+).
LOAF = r"""
(() => {
  window.__loaf = [];
  try {
    new PerformanceObserver(l => l.getEntries().forEach(e => __loaf.push({start: e.startTime, dur: e.duration})))
      .observe({type: 'long-animation-frame', buffered: true});
  } catch (e) {}
})();
"""

NAV = "(name) => performance.getEntriesByName(name).map(e => e.duration)"


def busy_at_rest(page, cdp, ms):
    task = lambda: next(x["value"] for x in cdp.send("Performance.getMetrics")["metrics"] if x["name"] == "TaskDuration")  # noqa: E731
    t0 = task()
    page.wait_for_timeout(ms)
    return (task() - t0) * 1000


@pytest.fixture(scope="module")
def tab_moves(site, browser):
    """Home, then the tab bar tapped round the four tabs `rounds` times under CPU x4: the render each slide waited for
    (router.js `akane:nav-render`), from the tap to the slide's start (`akane:nav-ready`), the worst frame from the tap
    to 1.2 s after; then Moi and the village at rest."""
    base = site["base"]
    net = BUDGET["network"]
    ctx = browser.new_context(viewport=BUDGET["viewport"], device_scale_factor=3, is_mobile=True, has_touch=True,
                              locale="fr-FR")
    ctx.add_init_script(INIT)
    ctx.add_init_script(LOAF)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", dict(offline=False, latency=net["latency_ms"],
                                                     downloadThroughput=net["down_bytes_s"],
                                                     uploadThroughput=net["up_bytes_s"]))
    try:
        page.goto(base + "/#/", wait_until="networkidle")
        page.wait_for_function("window.__m && window.__m.ready", timeout=30_000)
        page.wait_for_timeout(BUDGET["settle_ms"])  # the tabs' data and chunks fetched by Home at rest
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": BUDGET["cpu_slowdown"]})
        cdp.send("Performance.enable")
        runs = {route: [] for route in TABS["routes"]}
        for _ in range(TABS["rounds"]):
            for route, href in TABS["routes"].items():
                n = len(page.evaluate(NAV, "akane:nav-ready"))
                start = page.evaluate("performance.now()")
                page.tap(f'a.tabbar__tab[href="{href}"]')
                page.wait_for_function(f"performance.getEntriesByName('akane:nav-ready').length > {n}", timeout=15_000)
                page.wait_for_timeout(1200)
                frames = page.evaluate(f"window.__loaf.filter(e => e.start >= {start}).map(e => e.dur)")
                runs[route].append({"render": page.evaluate(NAV, "akane:nav-render")[-1],
                                    "ready": page.evaluate(NAV, "akane:nav-ready")[-1],
                                    "worst": max(frames, default=0)})
        rest = {}
        for name, href in TABS["at_rest"].items():
            page.evaluate(f"location.hash = '{href}'")
            page.wait_for_timeout(4000)
            rest[name] = {"busy": busy_at_rest(page, cdp, BUDGET["busy_sample_ms"]), "flat": page.evaluate(FLAT_CHECK)}
        return {"runs": runs, "rest": rest}
    finally:
        ctx.close()


# What the village square and the quarters map are drawn from: their pre-rendered pictures, not inline SVG.
FLAT_CHECK = """() => ({
  square: !!document.querySelector('.square__scene.art--flat') && !document.querySelector('.square__scene svg'),
  squarePieces: document.querySelectorAll('.square__scene .art__piece').length,
  map: [...document.querySelectorAll('.qmap__bg img')].map(i => i.currentSrc || i.src),
})"""


def test_browser_tab_moves_render_within_budget(tab_moves):
    fails = []
    for route, runs in tab_moves["runs"].items():
        render = statistics.median(r["render"] for r in runs)
        ready = statistics.median(r["ready"] for r in runs)
        worst = statistics.median(r["worst"] for r in runs)
        print(f"\nTab {route}: render {render:.0f} ms (each: " + ", ".join(f"{r['render']:.0f}" for r in runs)
              + f"), tap to slide {ready:.0f} ms, worst frame {worst:.0f} ms")
        RESULTS.append({"name": f"browser tab move to {route} render (median of {len(runs)})", "url": TABS["routes"][route],
                        "runs": len(runs), "median": render, "p95": max(r["render"] for r in runs),
                        "budget_ms": TABS["render_ms"], "queries": 0, "max_queries": 0, "kb": 0})
        if render > TABS["render_ms"]:
            fails.append(f"{route}: render before the slide {render:.0f} ms > {TABS['render_ms']} ms")
        if worst > TABS["worst_frame_ms"]:
            fails.append(f"{route}: worst frame of the move {worst:.0f} ms > {TABS['worst_frame_ms']} ms")
    assert not fails, "tab moves over budget (median of %d rounds): " % TABS["rounds"] + "; ".join(fails)


def test_browser_moi_and_village_at_rest_drawn_flat(tab_moves):
    rest = tab_moves["rest"]
    for name, r in rest.items():
        print(f"\n{name} at rest: busy {r['busy']:.0f} ms per {BUDGET['busy_sample_ms']} ms, {r['flat']}")
        assert r["busy"] <= TABS["busy_ms"], (
            f"{name} at rest: main thread busy {r['busy']:.0f} ms > {TABS['busy_ms']} ms (a loop not lifted, "
            "an animation repainting at every frame?)")
    village = rest["village"]["flat"]
    assert village["square"] and village["squarePieces"] > 1, f"the village square is not drawn from its atlas: {village}"
    me = rest["me"]["flat"]
    assert me["map"] and all(".webp" in u for u in me["map"]), f"the quarters map's backdrop is not its WebP: {me}"


# The day's session opened from Home under CPU x4 and a slow /api/session/start: what loads must not move. The sun
# behind the card (`.session__sun`) is sampled at every frame and the layout shifts are summed from the tap to the
# first card and a second after (2026-12-06: the sun sat at the top while "On prépare tes cartes…" showed, then
# dropped behind the card once it came).
SESSION_PROBE = r"""
(() => {
  window.__s = {shifts: [], suns: []};
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) __s.shifts.push({v: e.value,
    nodes: e.sources.map(s => s.node && (s.node.className || s.node.nodeName)).join(' | ')}) }))
    .observe({type: 'layout-shift', buffered: true});
  const tick = () => {
    const sun = document.querySelector('.session__sun');
    if (sun) { const r = sun.getBoundingClientRect(); const last = __s.suns[__s.suns.length - 1];
      if (!last || last.x !== r.x || last.y !== r.y) __s.suns.push({x: r.x, y: r.y}) }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})();
"""


def test_browser_session_opens_without_a_jump(site, browser):
    session = BUDGET["session"]
    net = BUDGET["network"]
    ctx = browser.new_context(viewport=BUDGET["viewport"], device_scale_factor=3, is_mobile=True, has_touch=True,
                              locale="fr-FR")
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", dict(offline=False, latency=net["latency_ms"],
                                                     downloadThroughput=net["down_bytes_s"],
                                                     uploadThroughput=net["up_bytes_s"]))

    def slow_start(route):
        time.sleep(session["start_delay_ms"] / 1000)
        route.continue_()

    try:
        page.goto(site["base"] + "/#/", wait_until="networkidle")
        page.wait_for_selector(".home__session", timeout=30_000)
        page.wait_for_timeout(BUDGET["settle_ms"])  # Home's next screens fetched, the session's chunk among them
        page.evaluate(SESSION_PROBE.replace("buffered: true", "buffered: false"))
        page.route("**/api/session/start", slow_start)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": BUDGET["cpu_slowdown"]})
        page.evaluate("location.hash = '#/session'")
        page.wait_for_selector(".review-card, .session__calm-title", timeout=30_000)
        page.wait_for_timeout(1000)
        s = page.evaluate("window.__s")
    finally:
        ctx.close()
    cls = sum(x["v"] for x in s["shifts"])
    print(f"\nSession opening: CLS {cls:.4f}, sun at {s['suns']}, shifts {s['shifts']}")
    assert len(s["suns"]) == 1, f"the sun behind the card moved while the session loaded: {s['suns']}"
    assert cls <= session["cls_max"], f"the session's opening shifts its layout: CLS {cls:.4f} > {session['cls_max']}"
