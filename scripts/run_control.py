"""F03/F04 정밀 온도·공급 제어 비교. 실행: python scripts/run_control.py"""
from common import *
import itertools
import numpy as np
from thermoflow.thermal import ThermalPlant, PIBaseline, PI2, simulate_temperature, step_metrics
from thermoflow.supply import HW_V1, HW_V2, HW_MC2, REVD_PRIME_MM, SupplyCtrl, simulate_supply, window_error

L = Log("run_control.log")
# ---------- 온도: 이득 탐색 기록
pl = ThermalPlant(3.0)
grid = []
for Kp, Ki in itertools.product([2, 3, 4, 6, 8], [0.01, 0.02, 0.03, 0.05]):
    o = simulate_temperature(PIBaseline(Kp, Ki, I0=pl.steady_power(45)), pl, lambda t: 65, t_end=600, T0=45)
    m = step_metrics(o, 45, 65); grid.append(dict(ctrl="1.0 PI", Kp=Kp, Ki=Ki, b=None, ramp=None, **m))
for Kp, Ki, b, ramp in itertools.product([4, 8, 12, 16], [0.05, 0.1, 0.2, 0.4], [0.0, 0.5, 1.0], [0.25, 0.5, 2.0]):
    o = simulate_temperature(PI2(Kp=Kp, Ki=Ki, b=b, ramp=ramp), pl, lambda t: 65, t_end=500, T0=45)
    m = step_metrics(o, 45, 65); grid.append(dict(ctrl="2.0 PI+FF+AW", Kp=Kp, Ki=Ki, b=b, ramp=ramp, **m))
write_csv("control_gain_search.csv", grid)
L.p("gain search rows", len(grid))

# ---------- 동일 조건 비교: 45→65 °C 계단 + t=400 s 열외란(셀 손실 +40%, 팬/기류) 
dist = lambda t: 1.4 if t >= 400 else 1.0
ctrls = [PIBaseline(I0=pl.steady_power(45)),
         PI2(use_ff=False, Kaw=0.0, ramp=1e9, b=1.0, Kp=2.0, Ki=0.02, name="PI (동일이득, AW·FF 없음)"),
         PI2(use_ff=False, name="2.0 PI+AW (FF 없음)"),
         PI2(),
         PI2(R_hat_scale=0.8, name="2.0 PI+FF+AW (R 추정치 20% 오차)")]
rows = []; traces = {}
for c in ctrls:
    o = simulate_temperature(c, pl, lambda t: 65.0, t_end=800, T0=45, disturbance=dist, seed=1)
    m = step_metrics({k: v[o["t"] < 400] for k, v in o.items()}, 45, 65)
    # 외란 응답
    t, T = o["t"], o["T_cell"]
    md = t >= 400
    dev = np.abs(T[md] - 65)
    rec_idx = np.flatnonzero(dev > 0.2)
    rec = (t[md][rec_idx[-1]] - 400) if rec_idx.size else 0.0
    rows.append(dict(controller=c.name, **{k: round(v, 4) for k, v in m.items()},
                     dist_max_dev_C=round(float(dev.max()), 4), dist_recovery_s=round(float(rec), 1),
                     ss_err_after_dist=round(float(T[t >= 740].mean() - 65), 4)))
    traces[c.name] = o
    L.p("temp", rows[-1])
write_csv("control_temperature_compare.csv", rows)
# 단열 3 mm vs 6 mm (동일 2.0 제어기)
rows2 = []
for mica in (3.0, 6.0):
    p2 = ThermalPlant(mica)
    o = simulate_temperature(PI2(), p2, lambda t: 65.0, t_end=500, T0=45, seed=2)
    m = step_metrics(o, 45, 65)
    rows2.append(dict(mica_mm=mica, R_tot_KW=round(p2.R_tot, 3), P_hold_65C_W=round(p2.steady_power(65), 3), **{k: round(v, 4) for k, v in m.items()}))
    L.p("mica", rows2[-1])
write_csv("control_mica_compare.csv", rows2)

fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
for name, o in traces.items():
    ax[0].plot(o["t"], o["T_cell"], label=name); ax[1].plot(o["t"], o["P"], label=name)
ax[0].axhline(65, color="k", lw=.8, ls="--"); ax[0].axvline(400, color="r", lw=.8, ls=":")
ax[0].set(ylabel="셀 온도 [°C]", title="온도 제어 비교: 45→65 °C 계단 + 400 s 열외란 (시뮬레이션)", ylim=(44, 73))
ax[1].set(xlabel="시간 [s]", ylabel="히터 출력 [W]")
for a in ax: a.grid(alpha=.3)
ax[0].legend(fontsize=8); fig.tight_layout(); fig.savefig(os.path.join(FIG, "control_temperature.png")); plt.close(fig)

# ---------- 공급: 1 / 25 µL/min
cases = [("1.0 초기 (프라이밍 없음)", HW_V1, SupplyCtrl()),
         ("1.0 Rev D (명령 프라이밍)", HW_V1, SupplyCtrl(priming=True, prime_mode="command", prime_dist_mm=REVD_PRIME_MM)),
         ("MC2 가정 (중간고사 제시)", HW_MC2, SupplyCtrl(priming=True, prime_mode="command", prime_dist_mm=REVD_PRIME_MM)),
         ("2.0 하드웨어 (1/16 µstep, 600 N/mm, 예압너트)", HW_V2, SupplyCtrl()),
         ("2.0 하드웨어 + 압력 프라이밍", HW_V2, SupplyCtrl(priming=True)),
         ("2.0 + 프라이밍 + 관측기 보정", HW_V2, SupplyCtrl(priming=True, observer=True))]
rows = []; sup_tr = {}
for Q in (1.0, 25.0):
    for name, hw, ct in cases:
        r = simulate_supply(hw, ct, Q, t_end=900, dt=0.01, seed=3)
        emax, emean = window_error(r, Q)
        rows.append(dict(Q_cmd_uLmin=Q, config=name, first_dispense_s=round(r["first_dispense_s"], 2),
                         win60_err_max_pct=round(emax, 3), win60_err_mean_pct=round(emean, 3),
                         V_out_900s_uL=round(r["V_out"][-1], 3), V_cmd_900s_uL=round(r["V_cmd"][-1], 3)))
        L.p("supply", rows[-1])
        if Q == 1.0: sup_tr[name] = r
write_csv("control_supply_compare.csv", rows)
fig, ax = plt.subplots(figsize=(10, 4))
for name, r in sup_tr.items():
    ax.plot(r["t"], r["V_out"], label=name)
ax.plot(sup_tr[cases[0][0]]["t"], sup_tr[cases[0][0]]["t"] / 60, "k--", lw=.8, label="이상적 1 µL/min")
ax.set(xlabel="시간 [s]", ylabel="누적 토출량 [µL]", title="1 µL/min 저유량 공급 비교 (시뮬레이션)")
ax.grid(alpha=.3); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(os.path.join(FIG, "control_supply_1uL.png")); plt.close(fig)

# ---------- 토출량 추정 정확도 및 막힘(clog) 감지: 25 µL/min, t=300 s 니들 부분 막힘(R ×3)
from dataclasses import replace
hw = HW_V2
r_ok = simulate_supply(hw, SupplyCtrl(priming=True), 25.0, t_end=600, seed=4)
Q_hat = r_ok["p_kPa"] * 1e3 / hw.R_out * 1e9 * 60
m = r_ok["t"] > 60
est_err = float(np.mean(np.abs(Q_hat[m] - r_ok["Q_out"][m])) / 25 * 100)
hw_clog = replace(hw, R_out=hw.R_out * 3)
r_cl = simulate_supply(hw_clog, SupplyCtrl(priming=True), 25.0, t_end=600, seed=4)
p_nom = 25 / 60 / 1e9 * hw.R_out / 1e3
det = np.flatnonzero(r_cl["p_kPa"] > 1.8 * p_nom)
rows = [dict(item="토출량 추정 평균오차 (정상, Q̂=p/R 추정치)", value=round(est_err, 3), unit="% of 25 µL/min"),
        dict(item="정상 압력", value=round(p_nom, 3), unit="kPa"),
        dict(item="막힘(R×3) 감지 시각 (압력 > 1.8×정상)", value=round(float(r_cl["t"][det[0]]), 2) if det.size else None, unit="s (막힘 시작 0 s)")]
write_csv("control_flow_estimation.csv", rows); L.p("estimation", rows)
L.p("done")
