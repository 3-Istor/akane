"""Le monde: WebP atlases (PR 3). SVG drawings rasterized by Chrome (Playwright, as tools/art/render.py) at a fixed
scale, packed on one page (2048 px a side at most) with PixiJS's sprite sheet JSON beside it. Deterministic: the same
drawings give the same bytes (a fixed packing order, Chrome's rendering, libwebp's encoder at fixed settings), so a
rerun leaves `git status` clean.

    pack(frames, scale)        -> placements (pure, tested)
    write_atlas(out_dir, name, frames, scale)   frames: {name: (svg text, world w, world h)}
"""
import base64
import json
import math
import os

PAD = 2  # transparent px around each frame, so a sprite never bleeds into its neighbour when filtered
MAX_SIDE = 2048


def pack(frames: dict, scale: float, width: int | None = None):
    """Shelf packing, tallest first then by name: {name: (x, y, w, h)} in pixels, and the page's (w, h)."""
    sized = {n: (math.ceil(w * scale), math.ceil(h * scale)) for n, (_, w, h) in frames.items()}
    widest = max(w for w, _ in sized.values()) + 2 * PAD
    page_w = width or max(widest, min(MAX_SIDE, 2 ** math.ceil(math.log2(math.sqrt(sum((w + 2 * PAD) * (h + 2 * PAD) for w, h in sized.values()) * 1.3)))))
    order = sorted(sized, key=lambda n: (-sized[n][1], n))
    x = y = shelf = 0
    out = {}
    for n in order:
        w, h = sized[n]
        if x + w + 2 * PAD > page_w:
            x, y, shelf = 0, y + shelf, 0
        out[n] = (x + PAD, y + PAD, w, h)
        x += w + 2 * PAD
        shelf = max(shelf, h + 2 * PAD)
    page_h = y + shelf
    page_h += (-page_h) % 4
    if page_w > MAX_SIDE or page_h > MAX_SIDE:
        raise ValueError(f"atlas page {page_w} x {page_h} over {MAX_SIDE} px: split it")
    return out, (page_w, page_h)


def _html(frames, places, size):
    imgs = []
    for n in sorted(places):
        x, y, w, h = places[n]
        data = base64.b64encode(frames[n][0].encode("utf-8")).decode("ascii")
        imgs.append(f'<img style="position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px" '
                    f'src="data:image/svg+xml;base64,{data}">')
    return (f'<!doctype html><html><body style="margin:0;background:transparent;width:{size[0]}px;height:{size[1]}px">'
            + "".join(imgs) + "</body></html>")


def rasterize(html: str, size, png_path: str, chrome="/usr/bin/google-chrome"):
    import asyncio

    from playwright.async_api import async_playwright

    async def run():
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--force-color-profile=srgb",
                                                                              "--disable-gpu", "--font-render-hinting=none"])
            page = await browser.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=1)
            await page.set_content(html)
            await page.wait_for_function("Array.from(document.images).every(i => i.complete)")
            await page.screenshot(path=png_path, omit_background=True, clip={"x": 0, "y": 0, "width": size[0], "height": size[1]})
            await browser.close()

    asyncio.run(run())


def write_atlas(out_dir: str, name: str, frames: dict, scale: int, tmp="/tmp"):
    """frames: {frame name: (svg, world w, world h)}. Writes <name>@<scale>x.webp and .json; returns their sizes."""
    from PIL import Image

    places, size = pack(frames, scale)
    png = os.path.join(tmp, f"{name}@{scale}x.png")
    rasterize(_html(frames, places, size), size, png)
    image = Image.open(png).convert("RGBA")
    webp = f"{name}@{scale}x.webp"
    image.save(os.path.join(out_dir, webp), "WEBP", quality=88, method=6, alpha_quality=100, exact=False)
    sheet = {
        "frames": {n: {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False, "trimmed": False,
                       "spriteSourceSize": {"x": 0, "y": 0, "w": w, "h": h}, "sourceSize": {"w": w, "h": h}}
                   for n, (x, y, w, h) in sorted(places.items())},
        "meta": {"app": "tools/art/monde/build.py", "image": webp, "format": "RGBA8888",
                 "size": {"w": size[0], "h": size[1]}, "scale": str(scale)},
    }
    with open(os.path.join(out_dir, f"{name}@{scale}x.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(sheet, indent=1, sort_keys=True) + "\n")
    return {"webp": os.path.getsize(os.path.join(out_dir, webp)), "page": size}
