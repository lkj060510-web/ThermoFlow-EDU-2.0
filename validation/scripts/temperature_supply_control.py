"""F03/F04: 중간고사 보존 플랜트·제어기(1.0) 대 2.0 제어기 — 같은 플랜트, 같은 시나리오. 결과는 시뮬레이션.
온도: nominal / noise(σ 0.12 °C) / loss(2200–2700 s 히터 이득 ×0.73) / overtemp / 플랜트 이득 ±20 % / 센서 바이어스 +0.3 °C.
공급: 보존 Motion 모델 1.0 대 2.0 초기안(2.0i: 예압 너트 + 축력 프라이밍) 대 2.0 최종(+ 예측 제동)."""
from common import *
from thermoflow.thermal_midterm import MidtermPlant, LegacyPI, ModelFollowPI, FilteredModelFollowPI, simulate_midterm, midterm_metrics
from thermoflow.thermal import PI2
from thermoflow.supply_midterm import run_supply
L = Log("run_control_midterm.log")
ctrls = [("1.0", LegacyPI), ("2.0 램프안 (기각)", lambda: PI2(Kp=8, Ki=0.08, ramp=0.1, Kaw=0.2)), ("2.0 초기안", ModelFollowPI),
         ("2.0", lambda: FilteredModelFollowPI(tau_f=4.0, Kp=4.0, Ki=0.1))]
scen = [("nominal", "nominal", 1.0, 0.0), ("noise", "noise", 1.0, 0.0), ("loss", "loss", 1.0, 0.0), ("overtemp", "overtemp", 1.0, 0.0),
        ("gain-20%", "nominal", 0.8, 0.0), ("gain+20%", "nominal", 1.2, 0.0), ("bias+0.3", "nominal", 1.0, 0.3)]
rows = []; tr = {}
for cname, mk in ctrls:
    for sname, case, gs, bias in scen:
        o = simulate_midterm(mk(), case, plant=MidtermPlant(gain_scale=gs), sensor_bias=bias)
        m = midterm_metrics(o, case); m02 = midterm_metrics(o, case, tol=0.2)
        rows.append(dict(controller=cname, scenario=sname, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()},
                         settle_0p2_s=m02["settle_s"], energy_1000_2200_Wh=round(float(o["P"][1000:2200].sum()) / 3600, 3),
                         energy_total_Wh=round(float(o["P"].sum()) / 3600, 3), recovery_0p2_s=m02["recovery_after_loss_s"],
                         cutoff_W_at_2300=float(o["P"][2300]) if case == "overtemp" else None))
        L.p(rows[-1]); tr[(cname, sname)] = o
write_csv("control_midterm_temperature.csv", rows)
fig, ax = plt.subplots(2, 2, figsize=(12, 7))
for k, (sname, xl) in enumerate((("nominal", (950, 1300)), ("loss", (2150, 3000)))):
    for cname, c in (("1.0", "#888"), ("2.0 초기안", "#0072b2"), ("2.0", "#d55e00")):
        o = tr[(cname, sname)]
        ax[0, k].plot(o["t"], o["T"], color=c, label=cname); ax[1, k].plot(o["t"], o["P"], color=c, label=cname)
    ax[0, k].axhline(65, color="k", ls="--", lw=.8); ax[0, k].axhspan(64.5, 65.5, color="g", alpha=.08)
    ax[0, k].set(xlim=xl, ylim=(44 if sname == "nominal" else 63, 66.5), title=f"{sname}: 셀 온도 (시뮬레이션, 중간고사 2극 플랜트)", ylabel="°C")
    ax[1, k].set(xlim=xl, xlabel="시간 [s]", ylabel="히터 [W]")
    for a in ax[:, k]: a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "control_midterm_temperature.png")); plt.close(fig)
# 공급
srows = []
# 100 µL/min 는 시린지 용량(1000 µL) 때문에 540 s 까지만 본다.
for v in ("1.0", "2.0i", "2.0"):
    for q in (1, 5, 10, 25, 50, 100):
        T = 900 if q <= 50 else 540
        r = run_supply(v, q, t_end=T)
        srows.append(dict(version=v, q_uL_min=q, horizon_s=T, first_delivery_s=r["first_s"], max_60s_err_pct=round(r["max_60s_err_pct"], 4),
                          V_end_uL=round(float(r["V"][-1]), 3), V_cmd_uL=q * T / 60.0,
                          over_delivery_uL=round(float(r["V"][-1]) - q * T / 60.0, 3),
                          over_delivery_pct=round((float(r["V"][-1]) - q * T / 60.0) / (q * T / 60.0) * 100, 3)))
        L.p(srows[-1])
write_csv("control_midterm_supply.csv", srows)
L.p("done")
