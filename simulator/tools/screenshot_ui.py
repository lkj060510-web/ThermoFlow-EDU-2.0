import asyncio, os
from playwright.async_api import async_playwright
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1600, "height": 900}); msgs = []
        pg.on("console", lambda m: msgs.append(m.text)); pg.on("pageerror", lambda e: msgs.append("PAGEERROR " + str(e)))
        await pg.goto("http://127.0.0.1:8765/"); await pg.wait_for_timeout(5000)
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim2_ui_start.png"))
        await pg.select_option("#speed", "50"); await pg.click("#btnApply"); await pg.wait_for_timeout(800); await pg.click("#btnStart")
        for i in range(40):
            await pg.wait_for_timeout(1500)
            st = await pg.inner_text("#state")
            if st in ("DONE", "FAULT"): break
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim2_ui_run.png"))
        await pg.evaluate("TF.view([120,40,140],[200,170,25])"); await pg.wait_for_timeout(1500)
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim2_ui_cell_zoom.png"))
        await pg.click("button[data-tab=py]"); await pg.click("#pyRun")
        for i in range(120):
            await pg.wait_for_timeout(2000)
            t = await pg.inner_text("#pyOut")
            if t.strip().startswith("{") or "연결" in t: break
        await pg.evaluate("document.querySelector('#tabs').scrollIntoView()"); await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim2_ui_python.png"))
        print("pyOut", t[:400])
        print("state", st, "t", await pg.inner_text("#simtime"))
        print("console", msgs[:10])
        await b.close()
asyncio.run(main())
