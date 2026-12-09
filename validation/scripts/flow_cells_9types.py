"""유동 모델 검증 및 9종 셀 비교 (F02, F11 물리 솔버).
실행: python validation/scripts/flow_cells_9types.py   → results/flow_*.csv, figures/flow_*.png, logs/run_flow.log"""
from common import *
import numpy as np
from thermoflow.geometry import CellGeometry, standard_cells
from thermoflow.flow1d import baseline_midterm_fill_time, ideal_fill_time, simulate_flow1d
from thermoflow.hs2d import simulate_hs2d
from thermoflow.materials import DEFAULT_FLUID

import json as _json
from thermoflow.interfaces import cells_from_cad_geometry
CAD = cells_from_cad_geometry(_json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))
CADm = {(c.gap_um, c.array): c for c in CAD}
L = Log("run_flow.log")
# 1) 중간고사 기준 모델 재현
mid_rep = {100: 25.02, 200: 12.54, 300: 8.36}
rows = []
for g, rep in mid_rep.items():
    t = baseline_midterm_fill_time(g)
    rows.append(dict(gap_um=g, midterm_report_s=rep, reimplemented_s=round(t, 3), diff_pct=round((t - rep) / rep * 100, 2)))
    L.p("baseline reproduce", rows[-1])
write_csv("flow_midterm_reproduction.csv", rows)

# 2) 점도-온도
rows = [dict(T_C=T, mu_Pas=round(DEFAULT_FLUID.viscosity(T), 5), gamma_Nm=round(DEFAULT_FLUID.surface_tension(T), 5)) for T in range(25, 70, 5)]
write_csv("fluid_viscosity.csv", rows)

# 3) 격자/시간격자 수렴 (plain, staggered). FLOW_REUSE_GRID=1 이면 저장된 결과를 다시 쓴다 (셀 9종만 재계산할 때).
conv = []
REUSE = os.environ.get("FLOW_REUSE_GRID") == "1" and os.path.exists(os.path.join(RES, "flow_grid_convergence.csv"))
if REUSE:
    import csv as _csv
    conv = [{k: (float(v) if k not in ("array",) and v not in ("", "None") else (None if v in ("", "None") else v)) for k, v in r.items()}
            for r in _csv.DictReader(open(os.path.join(RES, "flow_grid_convergence.csv"), encoding="utf-8-sig"))]
    L.p("grid: 저장된 flow_grid_convergence.csv 사용")
for arr in (() if REUSE else ("plain", "staggered")):
    g = CADm[(200.0, arr)]          # 설계 입력 CAD 셀 (staggered: 부분 높이 범프 65 µm)
    for dx in (0.4, 0.2, 0.1):
        t0 = time.time()
        r = simulate_hs2d(g, dx_mm=dx, theta_sigma_deg=0.0)
        conv.append(dict(array=arr, dx_mm=dx, df_max=0.35, t_complete_s=round(r.t_complete, 4), void_pct=round(r.void_ratio[-1] * 100, 4),
                         steps=r.n_steps, mass_err=r.mass_error_max, wall_s=round(time.time() - t0, 1), ideal1D_s=round(ideal_fill_time(g), 4)))
        L.p("grid", conv[-1])
    for dfm in (0.2, 0.1):
        r = simulate_hs2d(g, dx_mm=0.2, theta_sigma_deg=0.0, df_max=dfm)
        conv.append(dict(array=arr, dx_mm=0.2, df_max=dfm, t_complete_s=round(r.t_complete, 4), void_pct=round(r.void_ratio[-1] * 100, 4),
                         steps=r.n_steps, mass_err=r.mass_error_max, wall_s=None, ideal1D_s=round(ideal_fill_time(g), 4)))
        L.p("dt", conv[-1])
# Richardson / GCI (dx 0.4,0.2,0.1, r=2)
gci = []
for arr in ("plain", "staggered"):
    f = [c["t_complete_s"] for c in conv if c["array"] == arr and c["df_max"] == 0.35]
    f3, f2, f1 = f  # coarse, mid, fine
    p = np.log(abs((f3 - f2) / (f2 - f1))) / np.log(2) if (f2 - f1) != 0 and (f3 - f2) / (f2 - f1) > 0 else float("nan")
    e21 = abs((f1 - f2) / f1)
    gci_f = 1.25 * e21 / (2 ** p - 1) * 100 if np.isfinite(p) and p > 0 else float("nan")
    gci.append(dict(array=arr, f_coarse=f3, f_mid=f2, f_fine=f1, observed_order=round(float(p), 3), GCI_fine_pct=round(float(gci_f), 3)))
    L.p("GCI", gci[-1])
write_csv("flow_grid_convergence.csv", conv)
write_csv("flow_gci.csv", gci)

# 4) 9종 표준 셀 × 2온도 (2D, dx=0.25, 젖음 불균일 σ=6°), 프로세스 4개로 병렬 계산
def _cell(job):
    gi, T = job; g = CAD[gi]; t0 = time.time()
    r = simulate_hs2d(g, T_of_t=lambda t, T=T: T, dx_mm=0.25, theta_sigma_deg=6.0, seed=3, snapshot_every_s=None)
    return gi, T, r, round(time.time() - t0, 1)
rows = []
snaps_for_fig = {}
from multiprocessing import Pool
with Pool(int(os.environ.get("FLOW_WORKERS", "4"))) as _pool:
    _res = _pool.map(_cell, [(gi, T) for gi in range(len(CAD)) for T in (45.0, 65.0)])
for gi, T, r, wall in _res:
        g = CAD[gi]; t0 = time.time() - wall
        rows.append(dict(cell=g.label(), gap_um=g.gap_um, array=g.array, T_C=T, n_bumps=len(g.bump_centers()),
                         phi=round(g.solid_fraction(), 4), t_complete_2D_s=round(r.t_complete, 3),
                         t_1D_homog_s=round(ideal_fill_time(g, T_C=T), 3),
                         t_midterm_model_s=round(baseline_midterm_fill_time(g.gap_um), 3),
                         void_pct=round(r.void_ratio[-1] * 100, 3), skew_mid_mm=round(r.skew_mid_mm, 3),
                         mass_err=r.mass_error_max, wall_s=round(time.time() - t0, 1)))
        L.p("cell", rows[-1])
        if T == 45.0 and g.gap_um == 200.0:
            snaps_for_fig[g.array] = r
write_csv("flow_9cells.csv", rows)

# 그림: 200 µm 3배열 x_eq(t) 와 x^2-t
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for a, r in snaps_for_fig.items():
    ax[0].plot(r.t, r.x_eq_mm, label=f"2D {a}")
    ax[1].plot(r.t, r.x_eq_mm ** 2, label=f"2D {a}")
tt = np.linspace(0, 16, 100)
D = (20 ** 2) / baseline_midterm_fill_time(200)
ax[0].plot(tt, np.sqrt(np.minimum(D * tt, 400)), "k--", label="1.0 Washburn (중간고사)")
ax[1].plot(tt, np.minimum(D * tt, 400), "k--", label="1.0 Washburn")
ax[0].set(xlabel="시간 [s]", ylabel="등가 선단 위치 [mm]", title="200 µm, 45 °C 충전 거동")
ax[1].set(xlabel="시간 [s]", ylabel="x² [mm²]", title="x²–t 선형성 (Washburn 검증)")
for a_ in ax: a_.grid(alpha=.3); a_.legend()
fig.tight_layout(); fig.savefig(os.path.join(FIG, "flow_front_200um.png")); plt.close(fig)

# 그림: 9셀 충전시간 막대
fig, ax = plt.subplots(figsize=(10, 4))
import collections
lab = [r["cell"] for r in rows if r["T_C"] == 45.0]
x = np.arange(len(lab))
ax.bar(x - 0.2, [r["t_complete_2D_s"] for r in rows if r["T_C"] == 45.0], 0.4, label="45 °C")
ax.bar(x + 0.2, [r["t_complete_2D_s"] for r in rows if r["T_C"] == 65.0], 0.4, label="65 °C")
ax.set_xticks(x, [l.replace("-d1.3-p3.5-h65", "") for l in lab], rotation=30)
ax.set(ylabel="충전 완료 시간 [s]", title="9종 교체형 셀의 2D Hele-Shaw 충전시간 (시뮬레이션)")
ax.grid(axis="y", alpha=.3); ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(FIG, "flow_9cells.png")); plt.close(fig)

# 그림: 최종 충전/보이드 맵
fig, ax = plt.subplots(1, 3, figsize=(12, 4))
for a_, (a, r) in zip(ax, snaps_for_fig.items()):
    bump = CADm[(200.0, a)].raster(r.final_f.shape[1] and 20.0 / r.final_f.shape[1])
    img = np.where(r.void_mask, 0.6, r.final_f); img = np.where(bump & (img > 0.99), 0.8, img)
    a_.imshow(img, cmap="viridis", origin="lower", extent=[0, 20, 0, 20])
    a_.set(title=f"{a}: 보이드 {r.void_ratio[-1]*100:.2f}%", xlabel="x [mm] (유동 방향)")
fig.suptitle("최종 충전 상태 (노랑=수지, 연두=범프 위 수지(65 µm 범프), 청록=갇힌 공기) — 시뮬레이션")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "flow_void_maps.png")); plt.close(fig)
# 5) 구조 간극 변화(설계 입력 패키지 A, CCX 접합 가정)가 충전시간에 주는 영향: t ∝ 1/h (평행판) 1차 민감도
import csv as _csv
gs = list(_csv.DictReader(open(os.path.join(ROOT, "data/design_inputs/thermal_structural_supply/structural/gap_sweep.csv"), encoding="utf-8-sig")))
rows5 = []
for r in gs:
    if not r["case"].endswith("dx1"): continue
    h = float(r["gap_um"]); dmin, dmax = float(r["min_delta_um"]), float(r["max_delta_um"])
    rows5.append(dict(gap_um=h, T_C=float(r["nominal_C"]), dgap_min_um=dmin, dgap_max_um=dmax,
                      fill_time_change_pct_worst=round(-min(dmin, dmax) / h * 100, 3), data="설계 입력 FEA(접합, 미수렴) × 평행판 이론"))
write_csv("flow_gap_deformation_effect.csv", rows5); L.p("gap effect", rows5)
L.p("done")
