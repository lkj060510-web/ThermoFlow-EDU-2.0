"""JS(브라우저) 물리엔진과 Python 솔버의 같은 조건 결과 비교 (최종 모델: 국부간극 Hele-Shaw, 중간고사 2극 플랜트 + 1.0/2.0 제어기, 보존 Motion)."""
import json, os, subprocess, sys, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
from thermoflow.hs2d import simulate_hs2d
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.geometry import CellGeometry
from thermoflow.thermal_midterm import LegacyPI, ModelFollowPI, FilteredModelFollowPI, simulate_midterm
from thermoflow.supply_midterm import run_supply

def test_js_matches_python():
    shutil.copy(os.path.join(ROOT, "simulator", "src", "physics.js"), os.path.join(ROOT, "simulator", "src", "physics.mjs"))
    try:
        js = json.loads(subprocess.run(["node", os.path.join(ROOT, "tests", "js_parity.mjs")], capture_output=True, text=True, check=True).stdout)
    finally:
        os.remove(os.path.join(ROOT, "simulator", "src", "physics.mjs"))
    cad = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
    rows = []
    for r in js:
        if r["kind"] == "hs2d":
            g = CellGeometry(gap_um=float(r["gap"]), array="plain") if r["array"] == "plain" else cad[(float(r["gap"]), r["array"])]
            py = simulate_hs2d(g, dx_mm=0.4, theta_sigma_deg=0.0).t_complete
            rows.append(("hs2d", f"g{r['gap']}_{r['array']}", py, r["t_complete"], abs(r["t_complete"] - py) / py))
        elif r["kind"] == "thermal":
            mk = {"1.0": LegacyPI, "2.0i": ModelFollowPI, "2.0": lambda: FilteredModelFollowPI(tau_f=4.0, Kp=4.0, Ki=0.1)}[r["ctrl"]]
            o = simulate_midterm(mk(), "nominal", t_end=2200)
            for k in ("T1100", "T1300", "T2199"):
                py = float(o["T"][int(k[1:])]); rows.append(("thermal", f"{r['ctrl']}_{k}", py, r[k], abs(r[k] - py) / py))
        elif r["kind"] == "motion":
            py = run_supply(r["ver"], 1.0, t_end=30)["first_s"]
            rows.append(("motion_first_s", r["ver"], py, r["first"], abs(r["first"] - py) / py))
    with open(os.path.join(ROOT, "validation", "results", "js_python_parity.csv"), "w", encoding="utf-8-sig") as f:
        f.write("kind,case,python,js,rel_diff\n")
        for row in rows: f.write(",".join(str(x) for x in row) + "\n")
    for row in rows:
        assert row[4] < 0.01, row

if __name__ == "__main__":
    test_js_matches_python(); print(open(os.path.join(ROOT, "validation", "results", "js_python_parity.csv"), encoding="utf-8-sig").read())
