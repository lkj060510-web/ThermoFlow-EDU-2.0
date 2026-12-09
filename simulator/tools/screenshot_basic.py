"""보고서용 3D 화면 캡처 (웹 시뮬레이터, Chrome swiftshader)."""
import asyncio, os
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HTML = "file://" + os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1.5); await pg.goto(HTML); await pg.wait_for_timeout(4000)
        box = await pg.evaluate("(()=>{const r=document.getElementById('view3d').getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height};})()")
        async def shot(name, P, T, ex=0, xr=False):
            await pg.evaluate(f"TF.view({list(P)},{list(T)})")
            await pg.evaluate(f"(()=>{{const e=document.getElementById('explode'); e.value={ex}; e.dispatchEvent(new Event('input')); const x=document.getElementById('xray'); if(x.checked!=={str(xr).lower()}) x.click();}})()")
            await pg.wait_for_timeout(900); await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", name), clip=box)
        await shot("cad_3d_overview.png", (-380, -520, 430), (200, 170, 110))
        await shot("cad_3d_xray.png", (-300, -420, 380), (200, 170, 110), xr=True)
        await shot("cad_3d_exploded.png", (150, -150, 170), (150, 150, 135), ex=1)
        await pg.screenshot(path=os.path.join(ROOT, "validation", "figures", "sim_ui_full.png"))
        await b.close()
asyncio.run(main())
