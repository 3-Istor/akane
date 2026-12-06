"""Home in a real browser under fixed throttling: render times, layout shift, bytes, requests and frame times, against
tools/qos/browser-budget.json (medians of several visits; docs/qualite-de-service.md).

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
  new MutationObserver(records => {
    const main = document.querySelector('main');
    if (main && records.some(r => main.contains(r.target))) __m.last = performance.now();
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
    procs = [
        subprocess.Popen([py, "scripts/dev_server.py", "--port", str(api_port)], cwd=BACKEND, env=env,
                         stdout=log, stderr=subprocess.STDOUT),
        subprocess.Popen([sys.executable, str(HERE / "serve.py"), str(DIST), str(web_port),
                          f"http://127.0.0.1:{api_port}"]),
    ]
    try:
        try:
            wait_for(f"http://127.0.0.1:{api_port}/health")
        except RuntimeError:
            log.seek(0)
            raise RuntimeError(f"the dev backend did not start:\n{log.read()[-4000:]}") from None
        base = f"http://127.0.0.1:{web_port}"
        wait_for(base + "/")
        yield base
    finally:
        for p in procs:
            p.terminate()
            p.wait(10)
        log.close()


def visit(browser, base, warm):
    """One visit of Home in a fresh context (cold), or a second visit of the same context (warm: the daily case)."""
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
        page.goto("about:blank")
        page.wait_for_timeout(300)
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
    ctx.close()
    fonts = sum(n for u, n in sizes.values() if u and u.endswith(".woff2"))
    frames = sorted(frames[1:])
    return {
        "fcp": m["fcp"], "ready": m["ready"], "complete": m["last"], "cls": m["cls"],
        "bytes": sum(n for _, n in sizes.values()), "font_bytes": fonts,
        "api": sorted({u.split("?")[0] for u in urls if u.startswith("/api/")}),
        "urls": urls,
        "frame_p95": frames[int(0.95 * (len(frames) - 1))] if frames else 0,
        "busy": busy,
    }


@pytest.fixture(scope="module")
def visits(site):
    exe = os.environ.get("QOS_CHROME") or next(
        (p for p in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable") if Path(p).exists()), None)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        try:
            visit(browser, site, False)  # untimed: the backend's first requests and the server's gzip cache
            yield {k: [visit(browser, site, k == "warm") for _ in range(BUDGET["visits"])] for k in ("cold", "warm")}
        finally:
            browser.close()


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
            extra = set(r["api"]) - set(BUDGET["home_api"])
            assert not extra, f"Home {kind} asked {sorted(extra)} besides {BUDGET['home_api']} (a cascade is back?)"
            assert "/api/home" in r["api"], f"Home {kind} did not ask /api/home"
            lazy = [u for u in r["urls"] if any(p in u for p in never)]
            assert not lazy, f"Home {kind} loaded {lazy}: the game world must load only on #/monde"
