"""Décor plat, calques vivants: the shrine scenes of Home, pre-rendered (mouvement.md, section 7.2).

    cd tools/art && python3 flatten.py            # every shrine scene (after scenes.py)
    python3 flatten.py scene-hiver-matin           # one scene

For each `frontend/src/art/scene-<saison>-<heure>.svg` drawn by Home (the 16 shrine scenes, in the crop of
`components/Shrine.jsx`), Chrome splits the picture as `lib/artLayers.js` does in the page (the same code, run here),
with the still elements sunk under every moving part that never covers them: one flat background, a few small pieces
over the parts that pass under them, and the moving parts (mist, shide, lantern glow, falling leaves or petals, Kon's
tail, breath, ear and blink). Every piece is rasterised by Chrome at two densities and packed into one WebP atlas per
density, written to `frontend/src/art/flat/`:

    scene-<...>.json       the layers (frame, boxes, the moves' keyframes), where each piece sits in the atlases,
                           and the sha256 of the SVG it comes from (src/lib/flatScene.test.js fails when it is stale)
    scene-<...>@2x.webp    0.72 px per unit of the picture (a 2x phone: the stage is 340 to 430 px wide)
    scene-<...>@3x.webp    1.0 px per unit (a phone of 2.75x or 3x)

The page then draws no SVG and measures nothing on Home: images decoded off the main thread, moves played by the
compositor. Deterministic for a given Chrome and Pillow (same pictures, same bytes). Needs Playwright, Chrome and
Pillow with WebP.
"""
import base64
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "frontend" / "src" / "art"
OUT = ART / "flat"
LAYERS_JS = ROOT / "frontend" / "src" / "lib" / "artLayers.js"
CROP = (150, 90, 960, 720)  # components/Shrine.jsx
SCALES = {"2x": 0.72, "3x": 1.0}
GUTTER = 2  # transparent pixels between pieces of an atlas, so a scaled piece never bleeds its neighbour's edge
QUALITY = 90
ENCODE = dict(quality=QUALITY, method=6)
SAMPLES = 240


def shrine_scenes():
    return sorted(p.stem for p in ART.glob("scene-*.svg") if p.stem not in ("scene-cuisine", "scene-village"))


PAGE = """<!doctype html><html><head><style>html,body{margin:0;background:transparent}
#host{width:960px;height:720px}#host>svg{display:block;width:100%;height:100%}</style></head>
<body><div id="host"></div><script type="module">__JS__
window.akane = { splitArt, stillCss, parseArtStyle, pad, unionBox }
</script></body></html>"""

# The box each moving element sweeps while its animation plays, in the picture's units: every animation of the
# picture paused and moved to SAMPLES moments over the longest one (delay included), the element's box read each time.
SWEEP = """(samples) => {
  const svg = document.querySelector('#host > svg')
  const { rules } = akane.parseArtStyle(svg.querySelector('style').textContent)
  const selector = [...rules.keys()].map((c) => '.' + c).join(',')
  const els = [...svg.querySelectorAll(selector)]
  const anims = svg.getAnimations({ subtree: true })
  anims.forEach((a) => a.pause())
  const end = Math.max(1, ...anims.map((a) => {
    const t = a.effect.getTiming()
    return (t.delay || 0) + (t.duration || 0)
  }))
  const inv = svg.getScreenCTM().inverse()
  const boxes = els.map(() => null)
  for (let i = 0; i <= samples; i++) {
    const t = (end * i) / samples
    anims.forEach((a) => { a.currentTime = t })
    els.forEach((el, k) => {
      const r = el.getBoundingClientRect()
      if (!r.width && !r.height) return
      const pts = [[r.left, r.top], [r.right, r.top], [r.left, r.bottom], [r.right, r.bottom]].map(([x, y]) => {
        const p = new DOMPoint(x, y).matrixTransform(inv)
        return [p.x, p.y]
      })
      const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1])
      const b = { x: Math.min(...xs), y: Math.min(...ys), width: Math.max(...xs) - Math.min(...xs), height: Math.max(...ys) - Math.min(...ys) }
      boxes[k] = boxes[k] ? akane.unionBox([boxes[k], b]) : b
    })
  }
  anims.forEach((a) => a.cancel())
  window.__sweeps = new Map(els.map((el, k) => [el, boxes[k] && akane.pad(boxes[k])]))
  return els.length
}"""

SPLIT = """() => {
  const svg = document.querySelector('#host > svg')
  const style = svg.querySelector('style')
  const css = style.textContent
  style.textContent = akane.stillCss(css)
  const model = akane.splitArt(svg, css, { sweeps: window.__sweeps, raw: true })
  return model
}"""

RASTER = """async ([svgText, w, h]) => {
  const img = new Image()
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgText)
  await img.decode()
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  c.getContext('2d').drawImage(img, 0, 0, w, h)
  return c.toDataURL('image/png')
}"""


def pieces_of(layers, out):
    """Every still piece of a model, in order (moves' own pieces included)."""
    for layer in layers:
        if "still" in layer:
            out.append(layer["still"])
        else:
            pieces_of(layer["move"]["layers"], out)
    return out


def endless(layers):
    """JSON has no Infinity: an endless move is written "iterations": "Infinity" (FlatScene.jsx reads it back)."""
    for layer in layers:
        if "move" in layer:
            web = layer["move"].get("web")
            if web and web["options"].get("iterations") == float("inf"):
                web["options"]["iterations"] = "Infinity"
            endless(layer["move"]["layers"])


def pack(sizes):
    """Shelf packing: sizes [(w, h)] -> positions [(x, y)] and the atlas size. Tallest first, rows of at most the
    widest piece or 1024 px."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0], i))
    width = max(max(w for w, _ in sizes), 1024)
    pos = [None] * len(sizes)
    x = y = row = 0
    for i in order:
        w, h = sizes[i]
        if x and x + w > width:
            x, y, row = 0, y + row + GUTTER, 0
        pos[i] = (x, y)
        x += w + GUTTER
        row = max(row, h)
    used_w = max(px + sizes[i][0] for i, (px, _) in enumerate(pos))
    return pos, (used_w, y + row)


def flatten(page, name):
    svg_text = (ART / f"{name}.svg").read_text(encoding="utf-8")
    crop = " ".join(str(v) for v in CROP)
    inline = re.sub(r'viewBox="[^"]*"', f'viewBox="{crop}"', svg_text, count=1)
    page.evaluate("(s) => { document.querySelector('#host').innerHTML = s }", inline)
    page.evaluate(SWEEP, SAMPLES)
    model = page.evaluate(SPLIT)
    if not model:
        raise SystemExit(f"{name}: nothing moves, nothing to flatten")
    pieces = pieces_of(model["layers"], [])
    atlases = {}
    for density, scale in SCALES.items():
        images = []
        for p in pieces:
            b = p["box"]
            w, h = max(1, round(b["width"] * scale)), max(1, round(b["height"] * scale))
            data = page.evaluate(RASTER, [p["svg"], w, h])
            images.append(Image.open(io.BytesIO(base64.b64decode(data.split(",", 1)[1]))).convert("RGBA"))
        pos, size = pack([im.size for im in images])
        atlas = Image.new("RGBA", size, (0, 0, 0, 0))
        for im, (x, y) in zip(images, pos):
            atlas.paste(im, (x, y))
        buf = io.BytesIO()
        atlas.save(buf, "WEBP", **ENCODE)
        (OUT / f"{name}@{density}.webp").write_bytes(buf.getvalue())
        atlases[density] = {"size": list(size), "bytes": len(buf.getvalue())}
        for p, im, (x, y) in zip(pieces, images, pos):
            p.setdefault("at", {})[density] = [x, y, im.size[0], im.size[1]]
    for p in pieces:
        del p["svg"]
    endless(model["layers"])
    out = {
        "_doc": "Written by tools/art/flatten.py from the SVG of the same name; never edited by hand.",
        "source": hashlib.sha256(svg_text.encode("utf-8")).hexdigest(),
        "frame": model["frame"],
        "atlases": {d: a["size"] for d, a in atlases.items()},
        "layers": model["layers"],
    }
    (OUT / f"{name}.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    moves = sum(1 for _ in re.finditer(r'"move"', json.dumps(model["layers"])))
    print(f"{name}: {len(pieces)} pieces, {moves} moving parts, "
          + ", ".join(f"{d} {a['size'][0]}x{a['size'][1]} {a['bytes'] / 1024:.1f} KB" for d, a in atlases.items()))


def main(argv):
    names = argv[1:] or shrine_scenes()
    OUT.mkdir(exist_ok=True)
    js = LAYERS_JS.read_text(encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 960, "height": 720}, device_scale_factor=1)
        page.set_content(PAGE.replace("__JS__", js))
        page.wait_for_function("window.akane")
        for name in names:
            flatten(page, name)
        browser.close()


if __name__ == "__main__":
    main(sys.argv)
