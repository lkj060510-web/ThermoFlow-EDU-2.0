"""실습 매뉴얼용 화면 안내 그림: 시뮬레이터를 운전 중 상태로 캡처하고 영역마다 번호를 붙인다.
사용: python tools/make_ui_annotated.py [시뮬레이터 HTML] → docs/manual/img/ui_annotated.png"""
import asyncio, os, sys
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
OUT = os.path.join(ROOT, "docs", "manual", "img", "ui_annotated.png")
AREAS = [(1, ["#modeSeg", "#ver", "#speed", "#simtime", "#state"]), (2, ["#kpi"]), (3, ["#gap", "#arr", "#tset", "#q", "#v0", "#mica", "#tamb"]),
         (4, ["#resin", "#mu45", "#bact", "#theta"]), (5, ["#btnApply", "#btnStart", "#btnEstop", "#btnReset", "#btnLid", "#btnCsv"]), (6, ["#faultBox"]),
         (7, ["#view3d"]), (8, ["#charts"]), (9, ["#right"]), (10, ["#tabs > nav"])]
COL = [(230, 57, 70), (247, 127, 0), (252, 191, 73), (42, 157, 143), (69, 123, 157), (131, 56, 236), (255, 0, 110), (58, 134, 255), (6, 214, 160), (255, 190, 11)]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1.5)
        await pg.goto("file://" + HTML)
        for _ in range(80):
            if await pg.evaluate("!!(window.TF && TF.loaded)"): break
            await pg.wait_for_timeout(250)
        await pg.select_option("#speed", "1"); await pg.click("#btnApply"); await pg.click("#btnStart")
        for _ in range(400):
            if await pg.evaluate("TF.S.sup.state === 'DISPENSING' && TF.S.flow.stats().fill > 0.4"): break
            await pg.evaluate("TF.advance(0.2)")
        await pg.wait_for_timeout(800)
        boxes = {}
        for n, sels in AREAS:
            bb = []
            for s in sels:
                el = pg.locator(s).first
                if await el.count():
                    r = await el.bounding_box()
                    if r:
                        if s == "#faultBox":
                            lb = await pg.locator("#left").bounding_box(); r = dict(r, height=min(r["height"], lb["y"] + lb["height"] - r["y"]))
                        bb.append(r)
            boxes[n] = bb
        h = await pg.evaluate("Math.max(document.querySelector('#tabs').getBoundingClientRect().bottom, 1000)")
        await pg.screenshot(path=OUT, clip={"x": 0, "y": 0, "width": 1600, "height": min(h, 1500)})
        await b.close()
    im = Image.open(OUT).convert("RGB"); d = ImageDraw.Draw(im); k = im.width / 1600
    f = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf", int(26 * k))
    for n, bb in boxes.items():
        if not bb: continue
        x0 = min(r["x"] for r in bb) * k; y0 = min(r["y"] for r in bb) * k
        x1 = max(r["x"] + r["width"] for r in bb) * k; y1 = max(r["y"] + r["height"] for r in bb) * k
        c = COL[n - 1]; d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], outline=c, width=int(4 * k))
        R = int(20 * k); cx, cy = max(R, x0 - 2), max(R, y0 - 2)
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=c, outline="white", width=int(3 * k)); d.text((cx, cy), str(n), font=f, fill="white", anchor="mm")
    im.save(OUT); print(OUT, im.size, {n: len(bb) for n, bb in boxes.items()})


asyncio.run(main())
