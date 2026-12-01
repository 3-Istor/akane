import sys, asyncio
from playwright.async_api import async_playwright
async def main(html,png,w,h,t):
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
        pg=await b.new_page(viewport={"width":w,"height":h})
        await pg.goto("file://"+html); await pg.wait_for_timeout(int(float(t)*1000))
        await pg.screenshot(path=png); await b.close()
asyncio.run(main(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]))
