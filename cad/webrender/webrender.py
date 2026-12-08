"""CadQuery 형상 → three.js(WebGL, Chrome 헤드리스) 렌더 PNG. GUI CAD 창 캡처가 아니라 실행한 CAD 모델의 렌더 이미지다."""
import json, os, asyncio
HERE = os.path.dirname(os.path.abspath(__file__))
def _mesh(shape, tol=0.02, ang=0.2):
    v, t = shape.tessellate(tol, ang)
    return [c for p in v for c in (p.x, p.y, p.z)], [k for tri in t for k in tri]
def render(parts, views, out_prefix, width=1400, height=900, zscale=1.0, fov=35):
    """parts: [(name, cq.Workplane|Shape, (r,g,b), opacity, (dx,dy,dz))], views: [(name, pos, tgt)] → {name: png path}"""
    data = dict(width=width, height=height, zscale=zscale, fov=fov, parts=[], views=[dict(pos=list(v[1]), tgt=list(v[2])) for v in views])
    for name, w, col, op, off in parts:
        shp = w.val() if hasattr(w, "val") else w
        vs, ix = _mesh(shp)
        data["parts"].append(dict(name=name, v=vs, i=ix, c=list(col), o=op, off=list(off)))
    html = out_prefix + "_viewer.html"
    js = open(os.path.join(HERE, "viewer.bundle.js")).read()
    open(html, "w").write("<html><body style='margin:0'><script>window.CAD_DATA=" + json.dumps(data) + "</script><script>" + js + "</script></body></html>")
    out = {}
    async def go():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
            pg = await b.new_page(viewport={"width": width, "height": height})
            await pg.goto("file://" + html); await pg.wait_for_function("window.READY === true", timeout=60000)
            for name, pos, tgt in views:
                await pg.evaluate(f"view({list(pos)},{list(tgt)})"); await pg.wait_for_timeout(200)
                path = f"{out_prefix}_{name}.png"; await pg.screenshot(path=path); out[name] = path
            await b.close()
    asyncio.run(go())
    os.remove(html)
    return out
