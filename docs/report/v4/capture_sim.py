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
    srv = subprocess.Popen([sys.executable, os.path.join(PKG, "Application", "server.py"), "--port", "8765", "--no-browser"], cwd=PKG, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        ctx = await b.new_context(viewport={"width": 1600, "height": 1000}, device_scale_factor=2)
        pg = await ctx.new_page(); ev = pg.evaluate; wt = pg.wait_for_timeout
        await pg.goto("http://127.0.0.1:8765/")
        for _ in range(120):
            if await ev("!!(window.TF && TF.loaded)"): break
            await wt(250)
        await pg.select_option("#speed", "1")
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

        # ---------- 1. 시작 화면과 3D 장비
        await setc(); await adv(1.0)
        await shot("ui_full"); await shot("left_panel", "#left")
        await view("all"); await shot("v3d_all", "#view3d")
        await ev("TF.view([-300,-560,360],[200,170,120])"); await shot("v3d_hero", "#view3d")
        await ev("TF.selectPart('heater')"); await view("cell"); await shot("part_heater", "#view3d")
        await ev("TF.selectPart('syringe_barrel')"); await view("pump"); await shot("part_syringe", "#view3d")
        await ev("TF.selectPart(null)")
        await view("cell")
        await ev("(()=>{const e=document.getElementById('explode');e.value=1;e.dispatchEvent(new Event('input'))})()"); await shot("explode_cell", "#view3d")
        await view("all"); await shot("explode_all", "#view3d")
        await ev("(()=>{const e=document.getElementById('explode');e.value=0;e.dispatchEvent(new Event('input'))})()")
        await pg.check("#xray"); await shot("xray_all", "#view3d"); await view("box"); await shot("xray_box", "#view3d"); await pg.uncheck("#xray")
        LOG["idle"] = await snap(); await shot("idle_kpi", "#kpi")

        # ---------- 2. 정상 운전 (200 µm inline, 45 °C, 25 µL/min, 225 µL, 2.0)
        await view("cell")
        await pg.click("#btnStart"); await adv(0.2)
        await adv(15); LOG["preheat"] = await snap()
        await shot("preheat_3d", "#view3d"); await shot("preheat_charts", "#charts"); await shot("preheat_readout", "#readout"); await shot("preheat_kpi", "#kpi")
        await until("TF.S.sup.state==='STABLE'", 0.5); LOG["stable"] = await snap(); await shot("stable_charts", "#charts"); await shot("stable_kpi", "#kpi")
        await until("TF.S.sup.state==='PRIMING'", 0.5); await adv(0.3); await view("pump"); LOG["priming"] = await snap()
        await shot("priming_3d", "#view3d"); await shot("priming_readout", "#readout")
        await until("TF.S.sup.state==='DISPENSING'", 0.1); await view("cell"); LOG["disp0"] = await snap(); await shot("disp0_cell", "#right")
        for tag, f in (("disp_early", 0.15), ("disp_mid", 0.5), ("disp_late", 0.85)):
            await until(f"TF.S.flow.stats().fill>={f}", 0.1); LOG[tag] = await snap()
            await shot(tag + "_right", "#right"); await shot(tag + "_3d", "#view3d")
        await shot("disp_late_charts", "#charts")
        await until("TF.S.sup.state==='DONE'", 0.2); await adv(2); LOG["done"] = await snap()
        await shot("done_right", "#right"); await shot("done_charts", "#charts"); await shot("done_kpi", "#kpi"); await shot("done_full")
        csv = await ev("['t_s,state,T_set_C,T_cell_C,P_heater_W,E_heater_Wh,x_true_mm,x_meas_mm,fill_pct,void_pct,V_res_uL,Q_cmd_uLmin,Q_supply_uLmin,faults', ...TF.S.csv.map(r=>r.join(','))].join('\\n')")
        open(os.path.join(OUT, "run_normal.csv"), "w", encoding="utf-8").write(csv)

        # ---------- 3. 이상 운전
        async def fault_case(tag, fsel, pre_state="PREHEAT", after=6, v="all"):
            await setc(); await adv(1); await pg.click("#btnStart"); await adv(0.2)
            await until(f"TF.S.sup.state==='{pre_state}'", 0.5); await adv(3)
            await view(v)
            await pg.check(f"input[data-f={fsel}]"); await adv(after); LOG[tag] = await snap()
            await shot(tag + "_kpi", "#kpi"); await shot(tag + "_log", "#log"); await shot(tag + "_3d", "#view3d"); await shot(tag + "_readout", "#readout")
            await pg.uncheck(f"input[data-f={fsel}]"); await adv(1); await reset(); await adv(1); LOG[tag + "_reset"] = await snap(); await shot(tag + "_after_log", "#log")
        await fault_case("fan", "fan", "PREHEAT", 8, "box")
        await fault_case("sensor", "sensor", "PREHEAT", 2)
        await fault_case("vision", "vision", "DISPENSING", 2, "cell")
        await fault_case("guard", "guard", "PREHEAT", 1)
        # 비상정지
        await setc(); await adv(1); await pg.click("#btnStart"); await adv(5); await view("box")
        await pg.click("#btnEstop"); await adv(1); LOG["estop"] = await snap(); await shot("estop_3d", "#view3d"); await shot("estop_kpi", "#kpi")
        await pg.click("#btnEstop"); await adv(0.5); await reset(); await adv(1); LOG["estop_reset"] = await snap(); await shot("estop_log", "#log")
        # 공급 부족 1.0 / 2.0
        for ver in ("1", "2"):
            await setc(ver=ver, q="1", v0="30"); await adv(1); await pg.click("#btnStart"); await adv(0.2)
            await until("TF.S.sup.state==='DISPENSING'", 0.5)
            ok = await until("TF.S.sup.state==='DONE' || TF.S.sup.state==='FAULT'", 1.0, 300)
            LOG[f"short{ver}"] = await snap(); await view("cell"); await shot(f"short{ver}_right", "#right"); await shot(f"short{ver}_charts", "#charts")
            await pg.click("#btnEstop"); await pg.click("#btnEstop"); await reset()

        # ---------- 4. 탭: 실험·비교·추천·정밀 계산
        await setc(); await adv(1)
        await pg.click("button[data-tab=exp]")
        for key, preds in (("A", [25, 12, 8]), ("B", [17, 13, 10, 8]), ("C", [13, 13, 40, 1000]), ("E", [26, 30, 30, 27])):
            await pg.click(f"button[data-exp={key}]"); await wt(200)
            for i, v in enumerate(preds): await pg.fill(f"#pred{i}", str(v))
            await ev("TF.expDone=null; document.getElementById('runExp').click()")
            for _ in range(600):
                if await ev(f"TF.expDone === '{key}'"): break
                await wt(250)
            LOG[f"exp{key}"] = await ev("Array.from(document.querySelectorAll('#tab-exp table tr')).map(r=>r.innerText)")
            await shot(f"exp{key}", "#tabs")
        await pg.click("button[data-exp=D]"); await shot("expD", "#tabs")
        await pg.click("button[data-tab=cmp]"); await ev("document.getElementById('cmpRun').click()")
        for _ in range(400):
            if await ev("!!(TF.cmpRows && TF.cmpRows.length)"): break
            await wt(250)
        LOG["cmp"] = await ev("TF.cmpRows"); await shot("cmp", "#tabs")
        await pg.click("button[data-tab=rec]"); await wt(300); await shot("rec_default", "#tabs")
        await pg.fill("#rcVoid", "2"); await pg.dispatch_event("#rcVoid", "change"); await pg.fill("#rcT", "55"); await pg.dispatch_event("#rcT", "change"); await wt(300)
        LOG["rec"] = await ev("TF.rec"); await shot("rec_custom", "#tabs")
        await pg.click("#rcApply"); await wt(300); await shot("rec_applied_left", "#left")
        await pg.fill("#rcVoid", "0.5"); await pg.dispatch_event("#rcVoid", "change"); await wt(300); await shot("rec_none", "#tabs")
        await pg.click("button[data-tab=py]"); await wt(800); await setc(arr="plain")
        await pg.click("#pyRun")
        for _ in range(1200):
            if await ev("!!window.TF.pyResult"): break
            await wt(500)
        LOG["py"] = await ev("window.TF.pyResult"); await shot("py", "#tabs")
        await pg.click("button[data-tab=about]"); await shot("about", "#tabs")
        await b.close()
    srv.terminate()
    json.dump(LOG, open(os.path.join(OUT, "capture_log.json"), "w"), ensure_ascii=False, indent=1, default=str)

asyncio.run(main())
