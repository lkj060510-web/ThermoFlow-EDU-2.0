"""시뮬레이터 스모크 테스트 (Playwright + 시스템 Chrome): 로드, 콘솔 오류, START→DONE 상태 전이, 스크린샷."""
import asyncio, os, sys, json
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = "file://" + os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1600, "height": 1000})
        errs = []
        pg.on("console", lambda m: errs.append(m.text) if m.type in ("error",) else None)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(HTML); await pg.wait_for_timeout(4000)
        await pg.select_option("#speed", "50")
        await pg.click("#btnStart")
        states = []
        for i in range(60):
            await pg.wait_for_timeout(1000)
            s = await pg.evaluate("TF.S.sup.state"); t = await pg.evaluate("TF.S.t")
            states.append((round(t, 1), s))
            if s in ("DONE", "FAULT"): break
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim_screenshot_done.png"))
        res = await pg.evaluate("({tFill: TF.S.tFill, void: TF.S.flow.stats().voidPct, log: TF.S.sup.log})")
        print(json.dumps(dict(errors=errs[:10], states=states[-5:], result=res), ensure_ascii=False, indent=1))
        await b.close()
asyncio.run(main())
