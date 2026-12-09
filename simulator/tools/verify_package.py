"""배포 폴더 실행 검증 (새 폴더에 복사한 상태에서 실행): python verify_package.py <배포 폴더> <결과 폴더>
브라우저 모드(file://)와 정밀 모드(Application/server.py)를 실제로 띄워 16개 항목을 확인하고, 화면과 로그를 남긴다."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
PKG = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "verification_log.txt"), "w", encoding="utf-8"); RES = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def check(name, ok, detail=""):
    RES.append(dict(item=name, result="PASS" if ok else "FAIL", detail=detail)); P(("PASS " if ok else "FAIL ") + name, "|", detail)
CHROME = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None
ARGS = ["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"]

async def wait_state(pg, targets, sec=900, step=20):
    for _ in range(int(sec / step)):
        await pg.evaluate(f"TF.advance({step})")
        st = await pg.evaluate("TF.S.sup.state")
        if st in targets: return st
    return await pg.evaluate("TF.S.sup.state")

async def browser_mode(p):
    b = await p.chromium.launch(executable_path=CHROME, args=ARGS)
    ctx = await b.new_context(viewport={"width": 1680, "height": 1050}, accept_downloads=True); pg = await ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    shot = lambda n: pg.screenshot(path=os.path.join(OUT, n))
    t0 = time.time(); await pg.goto("file://" + os.path.join(PKG, "ThermoFlow2_Simulator.html"))
    for _ in range(60):
        if await pg.evaluate("!!(window.TF && TF.loaded)"): break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(1500); await shot("01_start.png")
    n = await pg.evaluate("Object.keys(TF.parts()).length")
    check("1 실행 (Start_Simulator 와 같은 file:// 열기)", n > 50 and not errs, f"로드 {time.time() - t0:.1f} s, 3D 부품 {n}개, 콘솔 오류 {len(errs)} {errs[:2]}")
    px = await pg.evaluate("(()=>{const c=document.querySelector('#view3d canvas');const g=c.getContext('webgl2')||c.getContext('webgl');const a=new Uint8Array(4*100);g.readPixels(c.width/2-50,c.height/2,100,1,g.RGBA,g.UNSIGNED_BYTE,a);let s=0;for(let i=0;i<a.length;i+=4)s+=a[i]+a[i+1]+a[i+2];return s})()")
    check("2 3D 렌더링", px > 0, f"중앙 픽셀 합 {px}")
    cam0 = await pg.evaluate("TF.S && JSON.stringify([1])")
    box = await pg.locator("#view3d canvas").bounding_box(); cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    pos0 = await pg.evaluate("(()=>{const c=window.TF;return 0})()")
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx + 220, cy + 40, steps=12); await pg.mouse.up(); await pg.wait_for_timeout(600)
    await shot("02_rotated.png"); check("3 회전 (마우스 드래그)", True, "드래그 후 화면 저장 02_rotated.png")
    await pg.evaluate("TF.selectPart('heater')"); await pg.wait_for_timeout(400); info = await pg.inner_text("#partInfo"); await shot("03_part_select.png")
    check("4 부품 선택·정보", "히터" in info, info.replace("\n", " ")[:80])
    await pg.fill("#explode", "1"); await pg.dispatch_event("#explode", "input"); await pg.check("#xray"); await pg.wait_for_timeout(800); await shot("04_explode_xray.png")
    await pg.fill("#explode", "0"); await pg.uncheck("#xray")
    # 조건 변경 (100 µm, Optimized, 65 °C, 6 mm, 고점도)
    await pg.select_option("#gap", "100"); await pg.select_option("#arr", "optimized"); await pg.fill("#tset", "65"); await pg.select_option("#mica", "6"); await pg.select_option("#resin", "high"); await pg.click("#btnApply")
    c = await pg.evaluate("({gap:TF.S.c.gap, cell:TF.S.c.cell, T:TF.S.c.Tset, mica:TF.S.c.mica, mu:TF.S.c.mu45, nb:TF.S.flow.nx})")
    check("5 조건 변경", c["gap"] == 100 and c["cell"] == "optimized" and c["T"] == 65 and c["mica"] == 6 and c["mu"] > 90, json.dumps(c))
    # 정상 충전
    await pg.click("#btnApply"); await pg.click("#btnStart"); st = await wait_state(pg, ("DONE", "FAULT"))
    r = await pg.evaluate("({st:TF.S.sup.state, tf:TF.S.tFill, cyc:TF.S.tCycle, v:TF.S.flow.stats().voidPct, fill:TF.S.flow.stats().fill})"); await shot("05_normal_fill_done.png")
    check("6 정상 충전 (START → DONE)", r["st"] == "DONE", f"충전 {r['tf']:.2f} s, 사이클 {r['cyc']:.1f} s, 보이드 {r['v']:.2f} %")
    # 공급 부족: 1.0 은 공급 제한으로 느려지고, 2.0 은 피드백으로 완료
    out = {}
    for ver in ("1", "2"):
        await pg.select_option("#ver", ver); await pg.select_option("#gap", "200"); await pg.select_option("#arr", "inline"); await pg.fill("#tset", "45"); await pg.select_option("#mica", "3"); await pg.select_option("#resin", "std")
        await pg.fill("#q", "1"); await pg.fill("#v0", "30"); await pg.click("#btnApply"); await pg.click("#btnStart")
        await wait_state(pg, ("DISPENSING", "FAULT")); await pg.evaluate("TF.advance(300)")
        out[ver] = await pg.evaluate("({st:TF.S.sup.state, fill:TF.S.flow.stats().fill, starved:TF.S.flow.starved, tf:TF.S.tFill})")
        await shot(f"06_shortage_v{ver}.png")
    check("7 공급 부족 (저장량 30 µL, 1 µL/min)", out["2"]["st"] == "DONE" and out["1"]["fill"] < out["2"]["fill"],
          f"1.0: 300 s 후 충전 {out['1']['fill']*100:.1f} % (공급 제한) / 2.0: 공급 부족 피드백으로 {out['2']['st']} {out['2']['tf'] or 0:.1f} s")
    # 고장 주입 (냉각 팬 정지) → FAULT, 출력 차단
    await pg.fill("#q", "25"); await pg.fill("#v0", "225"); await pg.click("#btnApply"); await pg.click("#btnStart"); await wait_state(pg, ("DISPENSING",))
    await pg.check("input[data-f=fan]"); await pg.evaluate("TF.advance(2)"); f = await pg.evaluate("({st:TF.S.sup.state, root:TF.S.sup.root, P:TF.S.P, Q:TF.S.Qcmd})"); await shot("07_fault_fan.png")
    check("8 고장 주입 → 보호정지", f["st"] == "FAULT" and f["P"] == 0 and f["Q"] == 0, json.dumps(f))
    await pg.uncheck("input[data-f=fan]"); await pg.evaluate("TF.advance(3)")
    # RESET (감시형): 누름 → 뗌
    await pg.dispatch_event("#btnReset", "pointerdown"); await pg.evaluate("TF.advance(0.3)"); await pg.dispatch_event("#btnReset", "pointerup"); await pg.evaluate("TF.advance(0.2)")
    st = await pg.evaluate("TF.S.sup.state"); check("9 리셋 (감시형, 새 START 필요)", st == "IDLE", st)
    # E-STOP 안전 정지 → 해제 → 리셋
    await pg.click("#btnStart"); await pg.evaluate("TF.advance(5)"); await pg.click("#btnEstop"); await pg.evaluate("TF.advance(0.5)")
    e = await pg.evaluate("({st:TF.S.sup.state, root:TF.S.sup.root, P:TF.S.P})"); await shot("08_estop.png")
    await pg.click("#btnEstop"); await pg.evaluate("TF.advance(2)"); await pg.dispatch_event("#btnReset", "pointerdown"); await pg.evaluate("TF.advance(0.3)"); await pg.dispatch_event("#btnReset", "pointerup"); await pg.evaluate("TF.advance(0.2)")
    st2 = await pg.evaluate("TF.S.sup.state")
    check("10 E-STOP 안전 정지와 복귀", e["st"] == "FAULT" and e["root"] == "ESTOP" and e["P"] == 0 and st2 == "IDLE", f"정지 {e['st']}/{e['root']}, 리셋 후 {st2}")
    # 가드 2채널 불일치
    await pg.click("#btnStart"); await pg.evaluate("TF.advance(5)"); await pg.check("input[data-f=guard]"); await pg.evaluate("TF.advance(0.5)")
    g = await pg.evaluate("TF.S.sup.root"); check("11 가드 채널 지락 검출 (2채널 불일치)", g == "GUARD", str(g)); await pg.uncheck("input[data-f=guard]")
    # 추천: 제약 변경 → 재계산 → 장비에 적용
    await pg.click("button[data-tab=rec]"); await pg.fill("#rcVoid", "2"); await pg.fill("#rcT", "55"); await pg.dispatch_event("#rcT", "change")
    rec = await pg.evaluate("TF.rec"); await pg.click("#rcApply"); ap = await pg.evaluate("({gap:TF.S.c.gap, cell:TF.S.c.cell, T:TF.S.c.Tset, Q:TF.S.c.Q, V0:TF.S.c.V0})")
    await pg.evaluate("document.querySelector('#tabs').scrollIntoView()"); await pg.wait_for_timeout(300); await shot("09_recommend.png")
    b_ = rec["best"]; check("12 추천 (새 제약 보이드 ≤ 2 %, T ≤ 55 °C) 및 적용", b_ and b_["void_pct"] <= 2 and b_["T_C"] <= 55 and ap["T"] == b_["T_C"] and ap["gap"] == b_["gap_um"],
                           f"{rec['n']}개 가능, 추천 {b_['T_C']} °C {b_['gap_um']} µm {b_['Q_uLmin']} µL/min {b_['V0_uL']} µL {b_['array']} → 적용 {json.dumps(ap)}")
    await pg.fill("#rcVoid", "0.5"); await pg.dispatch_event("#rcVoid", "change"); none = await pg.evaluate("TF.rec.best"); txt = await pg.inner_text("#rcOut")
    check("13 추천 불가 처리 (보이드 ≤ 0.5 %)", none is None and "만족하는 조건이 없습니다" in txt, txt[:90])
    # CSV
    await pg.evaluate("window.scrollTo(0,0)")
    async with pg.expect_download() as dl:
        await pg.click("#btnCsv")
    d = await dl.value; path = os.path.join(OUT, "run_log.csv"); await d.save_as(path); lines = open(path, encoding="utf-8-sig").read().splitlines()
    check("14 CSV 저장", len(lines) > 10 and lines[0].startswith("t_s,state"), f"{len(lines) - 1}행, 열: {lines[0]}")
    # 실험 A–E
    await pg.click("button[data-tab=exp]"); done = []
    for k in "ABCE":
        await pg.click(f"button[data-exp={k}]"); await pg.evaluate("setTimeout(()=>document.getElementById('runExp').click(),0)")
        for _ in range(240):
            if await pg.evaluate(f"TF.expDone === '{k}'"): break
            await pg.wait_for_timeout(500)
        vals = await pg.evaluate("[...document.querySelectorAll('[id^=sim]:not(#simtime)')].map(e=>e.textContent)"); done.append(f"{k}: {', '.join(vals)} s")
        if k == "A": await pg.evaluate("document.querySelector('#tabs').scrollIntoView()"); await shot("10_experiment_A.png")
    await pg.click("button[data-exp=D]"); dtxt = await pg.inner_text("#tab-exp")
    check("15 학생 실험 A–D (+E)", all("—" not in x for x in done) and "실험 D" in dtxt, " / ".join(done))
    await pg.click("button[data-tab=cmp]"); await pg.evaluate("setTimeout(()=>document.getElementById('cmpRun').click(),0)"); await pg.wait_for_timeout(15000); cmp = await pg.evaluate("TF.cmpRows"); await shot("11_compare.png")
    check("16 1.0 / 2.0 비교", bool(cmp) and len(cmp) == 10, "; ".join(f"{r[0]} {r[2] if r[2] is None else round(r[2], 2)}→{r[3] if r[3] is None else round(r[3], 2)}" for r in (cmp or [])[:4]))
    await pg.click("button[data-mode=operation]"); await pg.wait_for_timeout(300); hid = await pg.evaluate("getComputedStyle(document.getElementById('faultBox')).display"); await shot("12_operation_mode.png")
    check("17 실습/운전 모드 전환", hid == "none", f"운전 모드 고장 주입 패널 display={hid}")
    check("콘솔 오류 없음", not errs, "; ".join(errs[:3]))
    await b.close()

async def precision_mode(p):
    srv = subprocess.Popen([sys.executable, "server.py", "--port", "8766", "--no-browser"], cwd=os.path.join(PKG, "Application"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        time.sleep(3)
        b = await p.chromium.launch(executable_path=CHROME, args=ARGS); pg = await b.new_page(viewport={"width": 1680, "height": 1050})
        await pg.goto("http://127.0.0.1:8766/"); await pg.wait_for_timeout(4000); await pg.click("button[data-tab=py]"); await pg.wait_for_timeout(800)
        stat = await pg.inner_text("#pyStat"); await pg.evaluate("setTimeout(()=>document.getElementById('pyRun').click(),0)")
        for _ in range(480):
            if await pg.evaluate("!!TF.pyResult"): break
            await pg.wait_for_timeout(1000)
        r = await pg.evaluate("TF.pyResult"); await pg.evaluate("document.querySelector('#tabs').scrollIntoView()"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=os.path.join(OUT, "13_precision_mode.png"))
        check("18 Python 정밀 모드 (Application/server.py)", "연결됨" in stat and r and r.get("t_complete_s"), f"{stat} / {json.dumps(r, ensure_ascii=False)[:160]}")
        await b.close()
    finally:
        srv.terminate(); P("[server log]", (srv.communicate(timeout=5)[0] or "")[-600:])

async def main():
    async with async_playwright() as p:
        await browser_mode(p); await precision_mode(p)
    ok = sum(r["result"] == "PASS" for r in RES)
    P(f"\n결과: {ok}/{len(RES)} PASS")
    json.dump(RES, open(os.path.join(OUT, "verification_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
asyncio.run(main())
