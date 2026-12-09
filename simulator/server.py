"""ThermoFlow-EDU 2.0 정밀 모드 서버 (Python 표준 라이브러리 http.server + thermoflow 패키지).

실행:  python server.py [--port 8765] [--no-browser]   → http://127.0.0.1:8765/
  GET /                : 시뮬레이터 HTML
  GET /api/ping        : 연결 확인 (Python·numpy 버전)
  GET /api/hs2d?...    : Python 2D Hele-Shaw 솔버(0.25 mm 격자)로 현재 조건 정밀 계산
로컬(127.0.0.1)에서만 열린다. 저장소 구조(simulator/server.py)와 배포 구조(09_Simulator/Application/server.py) 모두에서 동작한다."""
import json, os, sys, time, argparse, threading, webbrowser
from dataclasses import replace
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
def first(*paths):
    for p in paths:
        if os.path.exists(p): return p
    return paths[-1]
PKG = first(os.path.join(HERE, "thermoflow"), os.path.join(HERE, "..", "src", "thermoflow"))
sys.path.insert(0, os.path.dirname(os.path.abspath(PKG)))
GEOM = first(os.path.join(HERE, "data", "geometry.json"), os.path.join(HERE, "..", "data", "design_inputs", "baseline_v1", "geometry.json"))
HTML = first(os.path.join(HERE, "..", "ThermoFlow2_Simulator.html"), os.path.join(HERE, "dist", "ThermoFlow2_Simulator.html"))

import numpy as np
from thermoflow.hs2d import simulate_hs2d
from thermoflow.geometry import CellGeometry
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.materials import DEFAULT_FLUID
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(GEOM, encoding="utf-8")))}

def solve(q):
    f = lambda k, d: float(q.get(k) or d)
    gap, d, p, T, Q, V0 = f("gap", 200), f("d", 1.3), f("p", 3.5), f("T", 45), f("Q", 25), f("V0", 225)
    arr, cell = q.get("array", "inline"), q.get("cell", "")
    hb = q.get("hb"); hb = float(hb) if hb not in (None, "", "null") else 65.0
    fluid = replace(DEFAULT_FLUID, mu_ref=f("mu45", 54.3) / 1000, B_K=f("B", 2811), theta_deg=f("theta", 30))
    if not (100 <= gap <= 300 and 25 <= T <= 65 and 0 <= Q <= 100 and 0 <= V0 <= 300 and arr in ("plain", "inline", "staggered")):
        return 400, dict(error="입력 범위 밖 (간극 100–300 µm, 25–65 °C, 0–100 µL/min, 0–300 µL)")
    if arr == "plain": g = CellGeometry(gap_um=gap, array="plain"); src = "Plain"
    elif cell in ("inline", "staggered") and (gap, arr) in CAD: g = CAD[(gap, arr)]; src = "CAD 범프 좌표 (Ø1.3, 65 µm 부분 높이)"
    else: g = CellGeometry(gap_um=gap, array=arr, bump_d_mm=d, pitch_mm=p, bump_h_um=hb); src = f"파라메트릭 (Ø{d} p{p}, {hb:g} µm 부분 높이)"
    t0 = time.time()
    r = simulate_hs2d(g, T_of_t=lambda t: T, Q_supply_of_t=lambda t: Q, V0_uL=V0, fluid=fluid, dx_mm=0.25, theta_sigma_deg=6.0, seed=7, t_end=600)
    return 200, dict(solver="thermoflow.hs2d (Python, 0.25 mm 격자)", geometry=src, label=g.label(), bumps=int(len(g.bump_centers())),
                     viscosity_mPas=round(fluid.viscosity(T) * 1000, 2), t_complete_s=None if r.t_complete is None else round(r.t_complete, 3),
                     void_pct=round(float(r.void_ratio[-1]) * 100, 3), fill_pct=round(float(r.fill_ratio[-1]) * 100, 2),
                     solver_mass_error=float(r.mass_error_max), wall_s=round(time.time() - t0, 2), note="시뮬레이션 결과")

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/index.html"): return self._send(200, open(HTML, "rb").read(), "text/html; charset=utf-8")
        if u.path in ("/api/ping", "/api/health"): return self._send(200, dict(ok=True, python=sys.version.split()[0], numpy=np.__version__))
        if u.path == "/api/hs2d":
            try: code, body = solve(q)
            except Exception as e: code, body = 500, dict(error=str(e))
            return self._send(code, body)
        self._send(404, dict(error="not found"))
    def log_message(self, fmt, *a): sys.stderr.write("[server] " + fmt % a + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); ap.add_argument("--no-browser", action="store_true"); a = ap.parse_args()
    url = f"http://127.0.0.1:{a.port}/"
    print(f"ThermoFlow-EDU 2.0 정밀 모드: {url}  (종료: Ctrl+C)")
    if not a.no_browser: threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
