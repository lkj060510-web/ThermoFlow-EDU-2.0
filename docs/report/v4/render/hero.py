"""보고서 표지·장비 그림용 렌더 (실제 GLB). 사용: python hero.py → ../img/hero_*.png, hero_labels.json"""
import asyncio, base64, json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
IMG = os.path.join(HERE, "..", "img"); os.makedirs(IMG, exist_ok=True)
subprocess.run(["/tmp/npmx/node_modules/.bin/esbuild", os.path.join(HERE, "hero.js"), "--bundle", "--format=iife", f"--outfile={HERE}/hero.bundle.js"], check=True, env={**os.environ, "NODE_PATH": "/tmp/npmx/node_modules"}, cwd=HERE)
GLB = base64.b64encode(open(os.path.join(ROOT, "cad", "assembly", "out", "ThermoFlow_EDU2_g200_inline.glb"), "rb").read()).decode()
SHOTS = [  # name, w, h, params, pos, tgt
    ("hero_cover", 2400, 1700, dict(fov=28, guard=0.10), [-560, -900, 640], [210, 178, 175]),
    ("hero_iso", 2400, 1800, dict(fov=30, guard=0.06), [-520, -820, 620], [210, 175, 190]),
    ("hero_front", 2000, 2000, dict(fov=22, guard=0.0), [210, -1500, 215], [210, 175, 215]),
    ("hero_cell", 2200, 1500, dict(fov=26, guard=0.0, hide=["^top_", "^camera", "^lens", "^ring"]), [120, 40, 120], [200, 170, 24]),
    ("hero_pump", 2200, 1500, dict(fov=28, guard=0.0, hide=["^top_", "^post_", "^camera", "^lens", "^ring", "^MC2", "^MC4"]), [-40, 470, 260], [80, 250, 45]),
    ("hero_box", 2200, 1500, dict(fov=28, guard=0.0, hide=["^top_", "^post_", "MC2_cover"]), [600, -60, 520], [330, 140, 50]),
]
async def main():
    from playwright.async_api import async_playwright
    labels = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        for name, w, h, prm, pos, tgt in SHOTS:
            pg = await b.new_page(viewport={"width": w, "height": h})
            html = os.path.join(HERE, "_tmp.html")
            open(html, "w").write(f"<html><body style='margin:0'><script>window.RP={json.dumps(dict(w=w, h=h, **prm))};window.GLB='{GLB}'</script><script src='hero.bundle.js'></script></body></html>")
            await pg.goto("file://" + html); await pg.wait_for_function("window.READY===true", timeout=120000)
            labels[name] = await pg.evaluate(f"view({pos},{tgt})"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=os.path.join(IMG, name + ".png")); await pg.close()
        await b.close()
    json.dump(labels, open(os.path.join(IMG, "hero_labels.json"), "w"), indent=0)
asyncio.run(main())
