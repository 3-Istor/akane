import sys, asyncio
from playwright.async_api import async_playwright
async def main(html, png, w, h):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        await pg.emulate_media(reduced_motion="reduce")
        await pg.goto("file://" + html)
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path=png)
        await b.close()
asyncio.run(main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])))
