"""시연 영상용 시뮬레이터 화면 녹화.

CDP screencast 프레임(타임스탬프 포함)을 저장하고, 장면마다 시작/끝 시각을 video/build/demo_marks.json 에 기록한다.
계산 중이라 화면이 멈추는 구간(실험 일괄 실행, 비교 계산)은 장면 바깥에 두어 편집에서 잘라낸다.

사용: python video/record_demo.py [시뮬레이터 HTML 경로]
출력: video/build/demo_raw.mp4, video/build/demo_marks.json
"""
import asyncio, base64, json, os, subprocess, sys, time
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
OUT = os.path.join(ROOT, "video", "build"); FR = os.path.join(OUT, "frames_v2")
W, H = 1600, 900


async def main():
    os.makedirs(FR, exist_ok=True)
    for f in os.listdir(FR): os.remove(os.path.join(FR, f))
    marks, frames = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        ctx = await b.new_context(viewport={"width": W, "height": H}, accept_downloads=False)
        pg = await ctx.new_page(); t0 = time.time()
        cdp = await ctx.new_cdp_session(pg)

        async def on_frame(ev):
            fn = os.path.join(FR, f"f{len(frames):05d}.jpg"); frames.append((fn, time.time() - t0))
            open(fn, "wb").write(base64.b64decode(ev["data"]))
            try: await cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception: pass
        cdp.on("Page.screencastFrame", lambda ev: asyncio.ensure_future(on_frame(ev)))

        def mark(k): marks.append((k, round(time.time() - t0, 3)))
        ev = pg.evaluate; wt = pg.wait_for_timeout
        async def state(): return await ev("TF.S.sup.state")
        async def wait_states(sts, limit=180):
            for _ in range(limit * 5):
                s = await state()
                if s in sts: return s
                await wt(200)
            return await state()
        async def reset():
            await pg.dispatch_event("#btnReset", "pointerdown"); await wt(400); await pg.dispatch_event("#btnReset", "pointerup")
        async def setc(ver="2", gap="200", arr="inline", T="45", q="25", v0="225", speed="10"):
            await pg.select_option("#ver", ver); await pg.select_option("#gap", gap); await pg.select_option("#arr", arr)
            await pg.fill("#tset", T); await pg.fill("#q", q); await pg.fill("#v0", v0); await pg.select_option("#speed", speed)
            await pg.click("#btnApply")
        async def cam(P0, T0, P1, T1, n=40, dt=50):
            for k in range(n + 1):
                a = k / n; a = a * a * (3 - 2 * a)
                P = [x + (y - x) * a for x, y in zip(P0, P1)]; T = [x + (y - x) * a for x, y in zip(T0, T1)]
                await ev(f"TF.view({P},{T})"); await wt(dt)

        await pg.goto("file://" + HTML)
        for _ in range(80):
            if await ev("!!(window.TF && TF.loaded)"): break
            await wt(250)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 88, "maxWidth": W, "maxHeight": H, "everyNthFrame": 1})
        await wt(1200)

        # 1) 3D 조립체 둘러보기
        mark("s_overview"); await pg.click("button[data-view=all]"); await wt(1500)
        box = await pg.locator("#view3d canvas").bounding_box(); cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx + 260, cy + 30, steps=45); await pg.mouse.up(); await wt(600)
        await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx - 260, cy - 30, steps=45); await pg.mouse.up(); await wt(600)
        for v in ("cell", "pump", "box", "all"):
            await pg.click(f"button[data-view={v}]"); await wt(1700)
        mark("e_overview")
        mark("s_parts")
        for part in ("heater", "quartz", "syringe_barrel", "camera", "PNOZ_s4_750104"):
            ok = await ev(f"(()=>{{try{{TF.selectPart('{part}');return true}}catch(e){{return false}}}})()")
            if ok: await wt(2300)
        mark("e_parts")
        mark("s_explode"); await pg.click("button[data-view=cell]"); await wt(1200)
        for k in list(range(0, 41)) + list(range(40, -1, -2)):
            await ev(f"(()=>{{const e=document.getElementById('explode');e.value=e.min*1+(e.max-e.min)*{k}/40;e.dispatchEvent(new Event('input'))}})()")
            await wt(80 if k != 40 else 1800)
        await pg.click("button[data-view=all]"); await wt(800); await pg.check("#xray"); await wt(2500); await pg.uncheck("#xray"); await wt(600)
        mark("e_explode")

        # 2) 정상 운전: 200 µm inline, 45 °C, 25 µL/min, 10×
        await setc(speed="10"); await pg.click("button[data-view=cell]"); await wt(800)
        mark("s_run"); await pg.click("#btnStart")
        await wait_states(("DISPENSING", "FAULT")); mark("dispensing")
        s = await wait_states(("DONE", "FAULT")); await wt(5000); mark("e_run"); mark("run_end:" + s)

        # 4) 고장 주입·E-STOP·가드
        await setc(ver="2", speed="10"); await pg.click("button[data-view=all]")
        await pg.click("#btnStart"); await wait_states(("PREHEAT",)); await wt(2000)
        mark("s_fault"); await pg.check("input[data-f=fan]"); await wt(6000)
        mark("fault_root:" + str(await ev("TF.S.sup.root")))
        await pg.uncheck("input[data-f=fan]"); await wt(2000); await reset(); await wt(3000); mark("e_fault")
        mark("s_estop"); await pg.click("#btnStart"); await wt(2500); await pg.click("#btnEstop"); await wt(3000)
        await pg.click("#btnEstop"); await wt(1200); await reset(); await wt(1500); mark("e_estop")
        mark("s_guard"); await pg.click("#btnStart"); await wt(2500); await pg.check("input[data-f=guard]"); await wt(3000)
        mark("guard_root:" + str(await ev("TF.S.sup.root")))
        await pg.uncheck("input[data-f=guard]"); await wt(1000); await reset(); await wt(1500); mark("e_guard")

        # 5) 학생 실험 A
        await pg.click("button[data-tab=exp]"); await pg.click("button[data-exp=A]")
        await ev("document.querySelector('#tabs').scrollIntoView({block:'start'})"); await wt(500)
        mark("s_labA"); n = await ev("document.querySelectorAll('[id^=pred]').length")
        for i in range(n):
            await pg.type(f"#pred{i}", str([25, 12, 8, 15, 10, 6][i % 6]), delay=90); await wt(250)
        await wt(800); mark("e_labA")
        await ev("setTimeout(()=>document.getElementById('runExp').click(),0)")
        for _ in range(400):
            if await ev("TF.expDone === 'A'"): break
            await wt(250)
        await wt(200); mark("s_labA_res"); await wt(7000); await ev("window.scrollBy({top:260,behavior:'smooth'})"); await wt(3500); mark("e_labA_res")

        # 5b) 학생 실험 B, C
        for key, preds in (("B", [30, 22, 15, 11]), ("C", [12, 60, 14, 90])):
            await pg.click("button[data-tab=exp]"); await pg.click(f"button[data-exp={key}]")
            await ev("document.querySelector('#tabs').scrollIntoView({block:'start'})"); await wt(500)
            mark(f"s_lab{key}")
            for i, v in enumerate(preds):
                await pg.type(f"#pred{i}", str(v), delay=90); await wt(200)
            await wt(600); mark(f"e_lab{key}")
            await ev("setTimeout(()=>document.getElementById('runExp').click(),0)")
            for _ in range(600):
                if await ev(f"TF.expDone === '{key}'"): break
                await wt(250)
            await wt(200); mark(f"s_lab{key}_res"); await wt(6000); await ev("window.scrollBy({top:260,behavior:'smooth'})"); await wt(3500); mark(f"e_lab{key}_res")

        # 5c) 학생 실험 D: 공급 중 카메라 가림 → 영상 보호 정지
        await pg.click("button[data-tab=exp]"); await pg.click("button[data-exp=D]")
        await ev("document.querySelector('#tabs').scrollIntoView({block:'start'})"); await wt(300)
        mark("s_labD_intro"); await wt(3500); mark("e_labD_intro")
        await ev("window.scrollTo(0,0)"); await setc(ver="2", speed="10"); await pg.click("button[data-view=cell]"); await wt(500)
        await pg.click("#btnStart"); await wait_states(("DISPENSING", "FAULT")); await wt(1500)
        mark("s_labD"); await ev("setTimeout(()=>document.querySelector('input[data-f=vision]').click(),0)"); await wt(5000)
        mark("labD_root:" + str(await ev("TF.S.sup.root")))
        await ev("setTimeout(()=>{const e=document.querySelector('input[data-f=vision]'); if(e.checked) e.click()},0)"); await wt(1500); await reset(); await wt(2000); mark("e_labD")

        # 7) 공정 조건 추천 → 적용
        await pg.click("button[data-tab=rec]"); await ev("document.querySelector('#tabs').scrollIntoView({block:'start'})"); await wt(400)
        mark("s_rec"); await wt(2000)
        await pg.fill("#rcVoid", ""); await pg.type("#rcVoid", "2", delay=120); await pg.dispatch_event("#rcVoid", "change"); await wt(1500)
        await pg.fill("#rcT", ""); await pg.type("#rcT", "55", delay=120); await pg.dispatch_event("#rcT", "change"); await wt(2500)
        mark("rec:" + json.dumps(await ev("TF.rec.best")))
        await pg.click("#rcApply"); await wt(600); await ev("window.scrollTo({top:0,behavior:'smooth'})"); await wt(2500); mark("e_rec")
        mark("s_recrun"); await pg.select_option("#speed", "20"); await pg.click("#btnStart")
        s = await wait_states(("DONE", "FAULT"), 120); await wt(2500); mark("e_recrun"); mark("recrun_end:" + s)

        # 8) 실험 E (최적화 셀)
        await pg.click("button[data-tab=exp]"); await pg.click("button[data-exp=E]")
        await ev("document.querySelector('#tabs').scrollIntoView({block:'start'})"); await wt(300)
        mark("s_expE_intro"); await wt(3500); mark("e_expE_intro")
        await ev("setTimeout(()=>document.getElementById('runExp').click(),0)")
        for _ in range(400):
            if await ev("TF.expDone === 'E'"): break
            await wt(250)
        await wt(200); mark("s_expE"); await wt(5000); await ev("window.scrollBy({top:260,behavior:'smooth'})"); await wt(3500); mark("e_expE")
        await ev("window.scrollTo(0,0)"); await pg.click("button[data-view=all]"); mark("s_end"); await wt(4000); mark("e_end")
        await cdp.send("Page.stopScreencast"); await wt(300); await ctx.close(); await b.close()

    # 고정 25 fps 영상: 각 출력 시각에 가장 최근 캡처 프레임
    ts = [t for _, t in frames]; T = marks[-1][1]; lst = os.path.join(OUT, "demo_frames_v2.txt")
    with open(lst, "w") as f:
        for i in range(len(frames)):
            d = (ts[i + 1] if i + 1 < len(frames) else T) - ts[i]
            f.write(f"file '{frames[i][0]}'\nduration {max(d, 0.001):.3f}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    marks.insert(0, ("first_frame", round(ts[0], 3)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"fps=25,scale={W}:{H},format=yuv420p",
                    "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", os.path.join(OUT, "demo_raw_v2.mp4")], check=True)
    json.dump(marks, open(os.path.join(OUT, "demo_marks_v2.json"), "w"), ensure_ascii=False, indent=1)
    print("frames", len(frames)); [print(m) for m in marks]


asyncio.run(main())
