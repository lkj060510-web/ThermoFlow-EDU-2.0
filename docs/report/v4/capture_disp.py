"""보고서용 시뮬레이터 화면 캡처 (최종 배포본을 Python 정밀 모드 서버로 띄워 실제 사용자와 같은 방식으로 조작).
출력: docs/report/v4/cap/*.png, run_normal.csv, capture_log.json"""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PKG = os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator_Package")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cap"); os.makedirs(OUT, exist_ok=True)
ONLY = set(sys.argv[1:])
LOG = {}

async def main():
    srv = subprocess.Popen([sys.executable, os.path.join(PKG, "Application", "server.py"), "--port", "8766", "--no-browser"], cwd=PKG, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        ctx = await b.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=2)
        pg = await ctx.new_page(); ev = pg.evaluate; wt = pg.wait_for_timeout
        await pg.goto("http://127.0.0.1:8766/")
        for _ in range(120):
            if await ev("!!(window.TF && TF.loaded)"): break
            await wt(250)
        await ev("(()=>{const s=document.getElementById('speed');const o=document.createElement('option');o.text='0';s.add(o);s.value='0';})()")
        async def shot(name, sel=None, clip=None):
            await wt(350)
            path = os.path.join(OUT, name + ".png")
            if sel: await pg.locator(sel).screenshot(path=path)
            else: await pg.screenshot(path=path, clip=clip)
        async def state(): return await ev("TF.S.sup.state")
        async def adv(sec): await ev(f"TF.advance({sec})")
        async def until(cond_js, step=0.5, limit=900):
            ok = await ev(f"(()=>{{for(let k=0;k<{int(limit / step)};k++){{if({cond_js})return true;TF.advance({step});}}return {cond_js};}})()")
            await wt(400); return ok
        async def setc(ver="2", gap="200", arr="inline", T="45", q="25", v0="225"):
            await pg.select_option("#ver", ver); await pg.select_option("#gap", gap); await pg.select_option("#arr", arr)
            await pg.fill("#tset", T); await pg.fill("#q", q); await pg.fill("#v0", v0); await pg.click("#btnApply"); await wt(200)
        async def view(v): await pg.click(f"button[data-view={v}]"); await wt(400)
        async def reset():
            await pg.dispatch_event("#btnReset", "pointerdown"); await adv(0.3); await pg.dispatch_event("#btnReset", "pointerup"); await adv(0.3)
        async def snap(): return await ev("({st:TF.S.sup.state,t:TF.S.t,T:TF.S.plant.Tc,Ts:TF.S.plant.Ts,P:TF.S.P,V:TF.S.V,Q:TF.S.Qsup,fill:TF.S.flow.stats().fill,void:TF.S.flow.stats().voidPct,x:TF.S.flow.stats().xeq,xm:TF.S.xmeas,root:TF.S.sup.root,latched:TF.S.sup.latched,log:document.getElementById('log').textContent.split('\\n').slice(-8)})")

        await setc(); await adv(1.0); await view("all")
        LOG["rects"] = await ev("Object.fromEntries(['left','view3d','right','charts','tabs','kpi','log','readout'].map(i=>{const e=document.getElementById(i); if(!e) return [i,null]; const r=e.getBoundingClientRect(); return [i,[r.x,r.y,r.width,r.height]];}))")
        LOG["topbar"] = await ev("(()=>{const e=document.querySelector('header')||document.body.firstElementChild; const r=e.getBoundingClientRect(); return [r.x,r.y,r.width,r.height]})()")
        await shot("ui_full_idle"); await view("cell")
        await pg.click("#btnStart"); await adv(0.2)
        await until("TF.S.sup.state==='DISPENSING'", 0.5); await adv(0.3); LOG["disp_start"] = await snap(); await shot("disp_start_right", "#right")
        for tag, f in (("disp_early", 0.15), ("disp_mid", 0.5), ("disp_late", 0.85)):
            await until(f"TF.S.flow.stats().fill>={f}", 0.05); LOG[tag] = await snap()
            await shot(tag + "_right", "#right"); await shot(tag + "_3d", "#view3d"); await shot(tag + "_readout", "#readout")
        await shot("disp_late_charts", "#charts")
        await until("TF.S.sup.state==='DONE'", 0.2); await adv(2); LOG["done"] = await snap()
        await shot("done_right", "#right"); await shot("done_charts", "#charts"); await shot("done_kpi", "#kpi"); await shot("done_full"); await shot("done_readout", "#readout")
        json.dump(LOG, open(os.path.join(OUT, "capture_disp_log.json"), "w"), ensure_ascii=False, indent=1, default=str)
        await b.close()
    srv.terminate()
asyncio.run(main())
