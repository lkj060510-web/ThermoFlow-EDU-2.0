"""시뮬레이터 화면 녹화 (Playwright recordVideo). 동작 시각을 video/build/sim_marks.json 에 기록 — 내레이션 정렬용."""
import asyncio, os, json, time
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = "file://" + os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
OUT = os.path.join(ROOT, "video", "build")
async def main():
    marks = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        ctx = await b.new_context(viewport={"width": 1600, "height": 900})
        pg = await ctx.new_page(); t0 = time.time()
        # Playwright 녹화용 ffmpeg 다운로드가 프록시에서 막혀 CDP screencast 프레임(타임스탬프 포함)으로 녹화
        import base64
        FR = os.path.join(OUT, "frames"); os.makedirs(FR, exist_ok=True)
        for f in os.listdir(FR): os.remove(os.path.join(FR, f))
        frames = []
        cdp = await ctx.new_cdp_session(pg)
        async def on_frame(ev):
            k = len(frames); fn = os.path.join(FR, f"f{k:05d}.jpg")
            open(fn, "wb").write(base64.b64decode(ev["data"])); frames.append((fn, time.time() - t0))
            try: await cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
            except Exception: pass
        cdp.on("Page.screencastFrame", lambda ev: asyncio.ensure_future(on_frame(ev)))
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 85, "maxWidth": 1600, "maxHeight": 900, "everyNthFrame": 1})
        mark = lambda k: marks.append((k, round(time.time() - t0, 2)))
        await pg.goto(HTML); await pg.wait_for_timeout(3000); mark("loaded")
        # 1) 3D 조립체: 분해 슬라이더, X-ray
        await pg.wait_for_timeout(1500)
        P0, T0 = (-380, -520, 430), (200, 170, 110); P1, T1 = (110, 30, 150), (200, 170, 25)   # MC4v2 셀 중심 (200,170)
        for k in range(31):   # 셀 쪽으로 확대
            a = k / 30; P = [p0 + (p1 - p0) * a for p0, p1 in zip(P0, P1)]; T = [t0_ + (t1 - t0_) * a for t0_, t1 in zip(T0, T1)]
            await pg.evaluate(f"TF.view({P},{T})"); await pg.wait_for_timeout(60)
        mn, mx = await pg.evaluate("[+document.getElementById('explode').min, +document.getElementById('explode').max]")
        for k in list(range(0, 41)) + list(range(40, -1, -4)):
            v = mn + (mx - mn) * k / 40
            await pg.evaluate(f"(()=>{{const e=document.getElementById('explode'); e.value={v}; e.dispatchEvent(new Event('input'));}})()")
            await pg.wait_for_timeout(110 if k else 1500)
        for k in range(31):
            a = 1 - k / 30; P = [p0 + (p1 - p0) * a for p0, p1 in zip(P0, P1)]; T = [t0_ + (t1 - t0_) * a for t0_, t1 in zip(T0, T1)]
            await pg.evaluate(f"TF.view({P},{T})"); await pg.wait_for_timeout(60)
        mark("explode_done")
        await pg.click("#xray"); await pg.wait_for_timeout(2500); await pg.click("#xray"); mark("xray_done")
        # 2) 2.0 정상 운전: 200 µm staggered, 45 °C
        await pg.select_option("#ver", "2"); await pg.select_option("#arr", "inline")
        await pg.fill("#tset", "45"); await pg.fill("#q", "25"); await pg.fill("#v0", "225")
        await pg.click("#btnApply"); await pg.select_option("#speed", "20"); await pg.wait_for_timeout(500)
        await pg.click("#btnStart"); mark("run_start")
        for _ in range(120):
            await pg.wait_for_timeout(500)
            s = await pg.evaluate("TF.S.sup.state")
            if s == "DISPENSING" and not any(k == "dispensing" for k, _ in marks): mark("dispensing")
            if s in ("DONE", "FAULT"): break
        mark("run_" + s); await pg.wait_for_timeout(3000)
        # 3) 고장 주입: 예열 중 E-STOP → 래치 → 해제 → 감시형 리셋 → IDLE
        await pg.click("#btnApply"); await pg.select_option("#speed", "10"); await pg.click("#btnStart"); await pg.wait_for_timeout(3000)
        await pg.click("#btnEstop"); mark("estop"); await pg.wait_for_timeout(3000)
        await pg.click("#btnEstop"); mark("estop_release"); await pg.wait_for_timeout(2500)
        await pg.dispatch_event("#btnReset", "pointerdown"); await pg.wait_for_timeout(400); await pg.dispatch_event("#btnReset", "pointerup")
        mark("reset"); await pg.wait_for_timeout(3000)
        mark("state_after_reset:" + await pg.evaluate("TF.S.sup.state"))
        # 3b) 커버 인터록: 운전 중 커버 열기 → FAULT → 닫기 → 감시형 리셋
        await pg.click("#btnStart"); await pg.wait_for_timeout(2500); await pg.click("#btnLid"); mark("lid_open"); await pg.wait_for_timeout(3000)
        mark("lid_state:" + await pg.evaluate("TF.S.sup.state"))
        await pg.click("#btnLid"); await pg.wait_for_timeout(1500)
        await pg.dispatch_event("#btnReset", "pointerdown"); await pg.wait_for_timeout(400); await pg.dispatch_event("#btnReset", "pointerup"); await pg.wait_for_timeout(2000)
        mark("lid_reset:" + await pg.evaluate("TF.S.sup.state"))
        # 4) 학생 실험 A: 예측 입력 → 실행
        await pg.evaluate("document.getElementById('tabs').scrollIntoView()")
        n = await pg.evaluate("document.querySelectorAll('[id^=pred]').length")
        for i in range(n):
            await pg.fill(f"#pred{i}", str([25, 12.5, 8.4, 15, 10, 6][i % 6]))
        mark("exp_pred"); await pg.evaluate("setTimeout(()=>document.getElementById('runExp').click(),50)"); mark("exp_click")
        for _ in range(240):
            await pg.wait_for_timeout(500)
            if await pg.evaluate("document.getElementById('runExp').textContent.startsWith('③')"): break
        mark("exp_done"); await pg.wait_for_timeout(5000); mark("exp_shown")
        await pg.click("button[data-tab=rec]"); await pg.wait_for_timeout(4000); mark("rec")
        await pg.evaluate("window.scrollTo(0,0)"); await pg.wait_for_timeout(1500); mark("end")
        await cdp.send("Page.stopScreencast"); await pg.wait_for_timeout(300); await ctx.close(); await b.close()
    # 고정 25 fps 영상으로: 각 출력 프레임 시각에 가장 최근 캡처 프레임을 사용
    import subprocess, bisect
    ts = [t for _, t in frames]; T = marks[-1][1]; lst = os.path.join(OUT, "frames.txt")
    with open(lst, "w") as f:
        for i in range(len(frames)):
            d = (ts[i + 1] if i + 1 < len(frames) else T) - ts[i]
            f.write(f"file '{frames[i][0]}'\nduration {max(d, 0.001):.3f}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    lead = ts[0]
    marks.insert(0, ("first_frame", round(lead, 2)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "fps=25,scale=1600:900,format=yuv420p", "-c:v", "libx264", "-crf", "20", os.path.join(OUT, "sim_demo.mp4")], check=True)
    print("frames", len(frames))
    json.dump(marks, open(os.path.join(OUT, "sim_marks.json"), "w"), ensure_ascii=False, indent=1)
    print(marks)
asyncio.run(main())
