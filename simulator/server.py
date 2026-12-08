"""시뮬레이터 + Python 솔버 연결 서버 (표준 라이브러리 http.server).
실행: python simulator/server.py [--port 8765]  → 브라우저에서 http://127.0.0.1:8765/
GET /                    : 시뮬레이터 HTML (dist/ThermoFlow2_Simulator.html)
GET /api/hs2d?gap=&array=&d=&p=&T=&Q=&V0=  : Python thermoflow.hs2d (0.2 mm 격자, 국부간극 부분 범프) 결과 JSON
GET /api/health          : 버전·모델 정보
로컬(127.0.0.1)에서만 열린다."""
import json, os, sys, time, argparse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
from thermoflow.hs2d import simulate_hs2d
from thermoflow.geometry import CellGeometry
from thermoflow.interfaces import cells_from_cad_geometry
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
HTML = os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator.html")
def solve(q):
    gap = float(q.get("gap", 200)); arr = q.get("array", "inline"); d = float(q.get("d", 1.3)); p = float(q.get("p", 3.5))
    T = float(q.get("T", 45)); Q = float(q.get("Q", 25)); V0 = float(q.get("V0", 225))
    if not (100 <= gap <= 300 and 25 <= T <= 65 and 0 <= Q <= 100 and 0 <= V0 <= 300 and arr in ("plain", "inline", "staggered")):
        return 400, dict(error="입력 범위 밖 (간극 100–300 µm, 25–65 °C, 0–100 µL/min, 0–300 µL)")
    if arr == "plain": g = CellGeometry(gap_um=gap, array="plain"); src = "plain"
    elif abs(d - 1.3) < 1e-6 and abs(p - 3.5) < 1e-6 and (gap, arr) in CAD: g = CAD[(gap, arr)]; src = "Codex CAD 범프 좌표 (65 µm 부분 높이)"
    else: g = CellGeometry(gap_um=gap, array=arr, bump_d_mm=d, pitch_mm=p, bump_h_um=65.0); src = "파라메트릭 (65 µm 부분 높이)"
    t0 = time.time()
    r = simulate_hs2d(g, T_of_t=lambda t: T, Q_supply_of_t=lambda t: Q, V0_uL=V0, dx_mm=0.2, theta_sigma_deg=6.0, seed=7, t_end=600)
    return 200, dict(solver="thermoflow.hs2d (Python, 0.2 mm)", geometry=src, label=g.label(), t_complete_s=r.t_complete,
                     void_pct=round(float(r.void_ratio[-1]) * 100, 3), fill_pct=round(float(r.fill_ratio[-1]) * 100, 2), wall_s=round(time.time() - t0, 2),
                     note="시뮬레이션 결과 (실측 아님)")
class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path in ("/", "/index.html"): return self._send(200, open(HTML, "rb").read(), "text/html; charset=utf-8")
        if u.path == "/api/health": return self._send(200, dict(ok=True, python=sys.version.split()[0], models=["hs2d local-gap", "MidtermPlant+ModelFollowPI", "Motion"]))
        if u.path == "/api/hs2d":
            code, body = solve(q); return self._send(code, body)
        self._send(404, dict(error="not found"))
    def log_message(self, fmt, *a): sys.stderr.write("[server] " + fmt % a + "\n")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8765); a = ap.parse_args()
    print(f"ThermoFlow-EDU 2.0 시뮬레이터: http://127.0.0.1:{a.port}/"); ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()
