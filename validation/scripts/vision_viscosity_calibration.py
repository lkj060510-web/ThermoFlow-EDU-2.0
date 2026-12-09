"""F06 / ISSUE-06: 영상 추적 선단으로 유효 점도 배율 k = μ_eff/μ_model 보정 (중간고사 핵심 차별점 ① 의 2.0 구현).

가상 '실제' 장비: 점도가 모델보다 k_true 배 높은 수지 (가정: 필러 배치 차이, k_true = 1.30).
모델은 이 값을 모른다. 보정 조건 1개의 합성 카메라 영상(초반 선단 2–8 mm 구간)만 보고 k 를 추정하고,
보정에 쓰지 않은 3개 조건에서 충전 완료 시간 예측 오차가 줄어드는지 확인한다.

한계(보고서에 그대로 기재): '실제' 장비도 같은 2D 솔버 계열(다른 접촉각 난수장·시드)로 만든 합성 데이터이므로,
이 결과는 보정 파이프라인(추적 → 시간 배율 추정 → 예측)이 동작함을 보이는 것이지 실물 정확도를 뜻하지 않는다.
"""
from common import *
import json, dataclasses
import numpy as np
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.materials import DEFAULT_FLUID
from thermoflow.vision2 import render, roi_truth, Tracker2
from thermoflow.geometry import CellGeometry

L = Log("run_mu_calibration.log")
K_TRUE = 1.30
REAL = dataclasses.replace(DEFAULT_FLUID, mu_ref=DEFAULT_FLUID.mu_ref * K_TRUE)
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
CAL = ("cal", CAD[(200.0, "inline")], 45.0, 41)
VAL = [("val", CAD[(100.0, "staggered")], 65.0, 42), ("val", CAD[(300.0, "inline")], 55.0, 43),
       ("val", CellGeometry(gap_um=200.0, array="plain"), 35.0, 44)]

def front_curve(r):
    ts, xs = [], []
    for t, f, v in r.snapshots:
        ts.append(t); xs.append(roi_truth(f.astype(float), v)[2])
    return np.array(ts), np.array(xs)

def run_pair(g, T, seed, snaps=60):
    real = simulate_hs2d(g, T_of_t=lambda t: T, fluid=REAL, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed)
    real = simulate_hs2d(g, T_of_t=lambda t: T, fluid=REAL, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed, snapshot_every_s=(real.t_complete or 120) / snaps)
    model = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=0.2, theta_sigma_deg=6.0, seed=3)
    model = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=0.2, theta_sigma_deg=6.0, seed=3, snapshot_every_s=(model.t_complete or 120) / snaps)
    return real, model

def _pair(job): return run_pair(*job)
from multiprocessing import Pool
with Pool(4) as _pool:   # 보정 조건과 검증 조건 3개의 유동 계산을 병렬로 먼저 한다
    PAIRS = _pool.map(_pair, [(g_, T_, s_) for _, g_, T_, s_ in [CAL] + VAL])
rows = []; curves = {}
# 1) 보정: 합성 카메라 영상을 Tracker2 로 추적
_, g, T, seed = CAL
real, model = PAIRS[0]
tm, xm = front_curve(model)
for cond in ("", "reflection"):
    tr = Tracker2(g); pts = []
    for k, (t, f, v) in enumerate(real.snapshots):
        o = tr.step(render(f.astype(float), v, g, cond, np.random.default_rng(seed * 1000 + k), t), t)
        if o["x"] is not None and 2.0 <= o["x"] <= 8.0: pts.append((t, o["x"]))
    pts = np.array(pts).reshape(-1, 2)
    if len(pts) < 3:   # 신뢰도 낮음으로 출력이 보류되면 보정하지 않는다 (틀린 값으로 보정하지 않음)
        rows.append(dict(step="calibration", cond=cond or "nominal", cell=g.label(), T_C=T, n_points=len(pts), k_true=K_TRUE, k_hat=None,
                         k_err_pct=None, ratio_iqr=None, note="2–8 mm 구간 추적 출력 부족 → 보정 보류")); L.p(rows[-1]); continue
    t_model_at = np.interp(pts[:, 1], xm, tm)          # 모델이 같은 선단 위치에 도달하는 시각
    ratios = pts[:, 0] / np.maximum(t_model_at, 1e-6)
    k_hat = float(np.median(ratios))
    curves[cond or "nominal"] = (pts, k_hat)
    rows.append(dict(step="calibration", cond=cond or "nominal", cell=g.label(), T_C=T, n_points=len(pts), k_true=K_TRUE, k_hat=round(k_hat, 4),
                     k_err_pct=round(100 * (k_hat / K_TRUE - 1), 2), ratio_iqr=round(float(np.subtract(*np.percentile(ratios, [75, 25]))), 4)))
    L.p(rows[-1])
k_use = curves["nominal"][1]
# 2) 예측: 보정 조건 + 보정에 쓰지 않은 3개 조건
for (split, g, T, seed), (r_real, r_model) in zip([CAL] + VAL, PAIRS):
    t_true = r_real.t_complete; t0 = r_model.t_complete
    rows.append(dict(step="prediction", cond="nominal", split=split, cell=g.label(), T_C=T, t_true_s=round(t_true, 2), t_pred_uncal_s=round(t0, 2),
                     t_pred_cal_s=round(k_use * t0, 2), err_uncal_pct=round(100 * (t0 / t_true - 1), 2), err_cal_pct=round(100 * (k_use * t0 / t_true - 1), 2),
                     k_used=round(k_use, 4), source="시뮬레이션(합성 '실제' 장비, k_true 가정)"))
    L.p(rows[-1])
write_csv("mu_calibration.csv", rows)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
ax[0].plot(tm, xm, "k--", label="모델 (k=1)")
ax[0].plot(k_use * tm, xm, "g-", label=f"보정 모델 (k̂={k_use:.3f})")
tr_, xr_ = front_curve(real); ax[0].plot(tr_, xr_, color="0.6", lw=4, alpha=0.5, label=f"가상 실제 (k_true={K_TRUE})")
for c, (pts, kh) in curves.items(): ax[0].plot(pts[:, 0], pts[:, 1], "o", ms=4, label=f"Vision 2.0 추적 ({c}, 2–8 mm)")
ax[0].set_xlabel("시간 [s]"); ax[0].set_ylabel("선단 위치 [mm]"); ax[0].set_title("보정 조건: G200 inline 45 °C (합성 영상)"); ax[0].legend(fontsize=8)
P = [r for r in rows if r["step"] == "prediction"]
x = np.arange(len(P)); ax[1].bar(x - 0.2, [abs(r["err_uncal_pct"]) for r in P], 0.4, label="보정 전"); ax[1].bar(x + 0.2, [abs(r["err_cal_pct"]) for r in P], 0.4, label="보정 후")
ax[1].set_xticks(x); ax[1].set_xticklabels([f"{r['split']}\n{r['cell']}\n{r['T_C']:.0f} °C" for r in P], fontsize=7)
ax[1].set_ylabel("충전 완료 시간 예측 오차 |%|"); ax[1].set_title("보정 전후 예측 오차 (val = 보정에 쓰지 않은 조건)"); ax[1].legend()
plt.tight_layout(); plt.savefig(os.path.join(ROOT, "validation", "figures", "mu_calibration.png"), dpi=130)
L.p("done")
