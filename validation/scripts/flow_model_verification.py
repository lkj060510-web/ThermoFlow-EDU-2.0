"""F05 유동 모델 수치 검증: (1) 시간간격 수렴 (df_max: 한 스텝 최대 충전률 증가), (2) 격자 수렴 (dx),
(3) 평행판(plain) 2D 결과가 1D 해석해와 같은 이유 확인 — 접촉각 분산 0 이면 모든 행이 같아 y 방향 압력구배가 0 이 되고
    2D 문제가 x 방향 1D 문제와 같은 이산식이 된다. 해석해 t_L = 6 μ L² / (h² P_c) 와 비교,
(4) 질량 보존 — 솔버 내부 오차(선단 유량 합 vs 입구 유량)와 공급 결합 체적 오차(저장부 + 공급 − 충전)를 따로 계산.
모두 시뮬레이션."""
from common import *
import json, math
import numpy as np
from thermoflow.geometry import CellGeometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.materials import DEFAULT_FLUID as FL
from thermoflow.interfaces import cells_from_cad_geometry
L = Log("flow_model_verification.log")
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
G = {"plain": CellGeometry(gap_um=200.0, array="plain"), "inline": CAD[(200.0, "inline")]}
T = 45.0
rows = []
for name, g in G.items():
    for df in (0.5, 0.35, 0.2, 0.1, 0.05):
        r = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=0.4, theta_sigma_deg=0.0, df_max=df)
        rows.append(dict(study="time_step", cell=name, df_max=df, dx_mm=0.4, t_fill_s=round(r.t_complete, 4), steps=r.n_steps, solver_mass_err=r.mass_error_max)); L.p(rows[-1])
    for dx in (0.8, 0.4, 0.2):
        r = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=dx, theta_sigma_deg=0.0, df_max=0.35)
        rows.append(dict(study="grid", cell=name, df_max=0.35, dx_mm=dx, t_fill_s=round(r.t_complete, 4), steps=r.n_steps, solver_mass_err=r.mass_error_max)); L.p(rows[-1])
# (3) 해석해
mu = FL.viscosity(T); gam = FL.surface_tension(T); h = 200e-6; Pc = 2 * gam * math.cos(math.radians(FL.theta_deg)) / h; Lm = 20e-3
t_an = 6 * mu * Lm ** 2 / (h ** 2 * Pc)
r0 = simulate_hs2d(G["plain"], T_of_t=lambda t: T, dx_mm=0.2, theta_sigma_deg=0.0, df_max=0.1)
rows.append(dict(study="analytic_1d", cell="plain", df_max=0.1, dx_mm=0.2, t_fill_s=round(r0.t_complete, 4), t_analytic_s=round(t_an, 4),
                 rel_diff=round((r0.t_complete - t_an) / t_an, 5), row_spread_mm=float(np.max(r0.x_max_mm - r0.x_min_mm)))); L.p(rows[-1])
# (4) 결합 체적 오차: 공급 유한 (저장부 30 µL, 공급 25 µL/min)
g = G["inline"]; V0 = 30.0; Qs = 25.0
r = simulate_hs2d(g, T_of_t=lambda t: T, Q_supply_of_t=lambda t: Qs, V0_uL=V0, dx_mm=0.4, theta_sigma_deg=6.0, seed=3, t_end=600, stop_on_starve=False)
bump = g.raster(0.4); hmap = np.where(bump, g.h - g.bump_h_um * 1e-6, g.h); cellV_uL = (0.4e-3) ** 2 * hmap * 1e9
filled = float((r.final_f * cellV_uL).sum()); t_end = float(r.t[-1])
supplied = Qs * t_end / 60.0; Vres = float(r.V_res_uL[-1])
coupled_err = (V0 + supplied - Vres) - filled
rows.append(dict(study="mass_balance", cell="inline", df_max=0.35, dx_mm=0.4, t_fill_s=round(r.t_complete, 3) if r.t_complete else None,
                 solver_mass_err=r.mass_error_max, V0_uL=V0, supplied_uL=round(supplied, 4), V_res_end_uL=round(Vres, 4), filled_uL=round(filled, 4),
                 coupled_volume_err_uL=round(coupled_err, 5), coupled_volume_err_pct=round(coupled_err / filled * 100, 4))); L.p(rows[-1])
write_csv("flow_model_verification.csv", rows)
import pandas as pd
d = pd.DataFrame(rows)
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for name, c in (("plain", "#888"), ("inline", "#0072b2")):
    s = d[(d.study == "time_step") & (d.cell == name)]; ax[0].semilogx(s.df_max, s.t_fill_s, "o-", color=c, label=name)
    s = d[(d.study == "grid") & (d.cell == name)]; ax[1].plot(s.dx_mm, s.t_fill_s, "s-", color=c, label=name)
ax[0].axhline(t_an, color="k", ls="--", lw=.8, label=f"1D 해석해 {t_an:.2f} s")
ax[0].set(xlabel="df_max (스텝당 최대 충전률 증가)", ylabel="충전 시간 [s]", title="시간간격 수렴 (g200, 45 °C)"); ax[1].set(xlabel="격자 dx [mm]", ylabel="충전 시간 [s]", title="격자 수렴")
for a in ax: a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "flow_model_verification.png"), dpi=130); L.p("done")
