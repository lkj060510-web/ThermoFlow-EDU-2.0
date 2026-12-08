"""JS(브라우저) 물리엔진과 Python 솔버의 동일 조건 결과 비교 (σθ=0, dx=0.4 mm)."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from thermoflow.hs2d import simulate_hs2d
from thermoflow.geometry import CellGeometry
from thermoflow.thermal import ThermalPlant
from thermoflow.supply import HW_V1, SupplyCtrl, simulate_supply

def test_js_matches_python():
    import shutil
    shutil.copy(os.path.join(ROOT, "simulator", "src", "physics.js"), os.path.join(ROOT, "simulator", "src", "physics.mjs"))
    try:
        js = json.loads(subprocess.run(["node", os.path.join(ROOT, "tests", "js_parity.mjs")], capture_output=True, text=True, check=True).stdout)
    finally:
        os.remove(os.path.join(ROOT, "simulator", "src", "physics.mjs"))
    rows = []
    for r in js:
        if r["kind"] == "hs2d":
            py = simulate_hs2d(CellGeometry(gap_um=r["gap"], array=r["array"]), dx_mm=0.4, theta_sigma_deg=0.0)
            rel = abs(r["t_complete"] - py.t_complete) / py.t_complete
            rows.append((r["gap"], r["array"], py.t_complete, r["t_complete"], rel))
            assert rel < 0.01, rows[-1]
        elif r["kind"] == "plant":
            assert abs(r["P65"] - ThermalPlant(3.0).steady_power(65)) < 1e-9
        elif r["kind"] == "syringe_v1_first":
            py = simulate_supply(HW_V1, SupplyCtrl(), 1.0, t_end=300)["first_dispense_s"]
            assert abs(r["first"] - py) < 0.5, (r["first"], py)
    with open(os.path.join(ROOT, "results", "js_python_parity.csv"), "w", encoding="utf-8-sig") as f:
        f.write("gap_um,array,python_t_s,js_t_s,rel_diff\n")
        for row in rows: f.write(",".join(str(x) for x in row) + "\n")

if __name__ == "__main__":
    test_js_matches_python(); print(open(os.path.join(ROOT, "results", "js_python_parity.csv")).read())
