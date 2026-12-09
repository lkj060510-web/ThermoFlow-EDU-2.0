"""셀 모듈 정상상태 열해석 조건표 (Gmsh + CalculiX, 2.0 셀: 히터 44×40 + Al 확산판 2 mm, 간극 200 µm).
변수: 마이카 단열 3 / 6 mm × 목표 45 / 65 °C × 외기 25 / 35 °C, 그리고 배기팬 정지(함체 내부 공기 45 °C, h 5 W/m²K 가정).
정상 열전도 + 선형 대류는 (T − T_외기) 가 발열에 비례하므로, 단위 발열 해석 1회로 목표 온도에 필요한 유지 전력과
관찰영역(20×20 mm) 온도 균일도를 구한다. 외부 표면 대류계수: 함체 내부 자연대류 10 W/m²K (가정). 축소 모델이며 전문 FEA 검증 아님."""
import os, sys, csv, subprocess, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "analysis", "structural"))
import run_fea as rf
RUN = os.path.join(HERE, "runs"); os.makedirs(RUN, exist_ok=True)
VOL = 44 * 40 * 0.3; P_MAX = 30.0; LC = 4.0
def unit(mica, T_amb, h):
    name = f"cellth_m{mica:g}_a{T_amb:g}_h{h:g}"
    m = rf.build_model("2.0", LC, name, mica=mica)
    rf.write_inp(m, os.path.join(RUN, name + ".inp"), 1.0, h=h, T_amb=T_amb)
    t0 = time.time()
    p = subprocess.run(["ccx", "-i", name], cwd=RUN, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "2"})
    d = rf.parse_dat(os.path.join(RUN, name + ".dat"))
    return np.array([v[0] for v in d["T"][0].values()]), time.time() - t0, len(m["ntag"])
rows = []; cache = {}
cases = [(mica, Ts, Ta, 10.0, "정상") for mica in (3.0, 6.0) for Ts in (45.0, 65.0) for Ta in (25.0, 35.0)]
cases += [(3.0, 65.0, 45.0, 5.0, "배기팬 정지"), (6.0, 65.0, 45.0, 5.0, "배기팬 정지")]
for mica, Ts, Ta, h, note in cases:
    k = (mica, Ta, h)
    if k not in cache: cache[k] = unit(mica, Ta, h)
    Tu, wall, n = cache[k]
    s = (Ts - Ta) / (Tu.mean() - Ta); T = Ta + s * (Tu - Ta); P = s * VOL / 1000.0
    rows.append(dict(mica_mm=mica, T_set_C=Ts, T_amb_C=Ta, h_W_m2K=h, condition=note, nodes=n, P_hold_W=round(P, 3), within_30W=P <= P_MAX,
                     headroom_pct=round((P_MAX - P) / P_MAX * 100, 1), T_mean_C=round(T.mean(), 3), dT_uniformity_C=round(T.max() - T.min(), 3), ccx_wall_s=round(wall, 1)))
    print(rows[-1], flush=True)
with open(os.path.join(ROOT, "validation", "results", "fea_cell_thermal_cases.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
