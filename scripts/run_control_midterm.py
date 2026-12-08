"""F03/F04: 중간고사 보존 플랜트·제어기(1.0) 대 2.0 제어기 — 같은 플랜트, 같은 시나리오. 결과는 시뮬레이션.
온도: nominal / noise(σ 0.12 °C) / loss(2200–2700 s 히터 이득 ×0.73) / overtemp / 플랜트 이득 ±20 % / 센서 바이어스 +0.3 °C.
공급: 보존 Motion 모델 1.0 대 2.0(예압 너트 + 축력 센서 고속 프라이밍)."""
from common import *
from thermoflow.thermal_midterm import MidtermPlant, LegacyPI, ModelFollowPI, simulate_midterm, midterm_metrics
from thermoflow.thermal import PI2
from thermoflow.supply_midterm import run_supply
L = Log("run_control_midterm.log")
ctrls = [("1.0", LegacyPI), ("2.0 (PI2 램프+FF, 기각안)", lambda: PI2(Kp=8, Ki=0.08, ramp=0.1, Kaw=0.2)), ("2.0", ModelFollowPI)]
scen = [("nominal", "nominal", 1.0, 0.0), ("noise", "noise", 1.0, 0.0), ("loss", "loss", 1.0, 0.0), ("overtemp", "overtemp", 1.0, 0.0),
        ("gain-20%", "nominal", 0.8, 0.0), ("gain+20%", "nominal", 1.2, 0.0), ("bias+0.3", "nominal", 1.0, 0.3)]
rows = []; tr = {}
for cname, mk in ctrls:
    for sname, case, gs, bias in scen:
        o = simulate_midterm(mk(), case, plant=MidtermPlant(gain_scale=gs), sensor_bias=bias)
        m = midterm_metrics(o, case); m02 = midterm_metrics(o, case, tol=0.2)
        rows.append(dict(controller=cname, scenario=sname, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()},
                         settle_0p2_s=m02["settle_s"], recovery_0p2_s=m02["recovery_after_loss_s"],
                         cutoff_W_at_2300=float(o["P"][2300]) if case == "overtemp" else None))
        L.p(rows[-1]); tr[(cname, sname)] = o
write_csv("control_midterm_temperature.csv", rows)
fig, ax = plt.subplots(2, 2, figsize=(12, 7))
for k, (sname, xl) in enumerate((("nominal", (950, 1300)), ("loss", (2150, 3000)))):
    for cname, c in (("1.0", "#888"), ("2.0", "#0072b2")):
        o = tr[(cname, sname)]
        ax[0, k].plot(o["t"], o["T"], color=c, label=cname); ax[1, k].plot(o["t"], o["P"], color=c, label=cname)
    ax[0, k].axhline(65, color="k", ls="--", lw=.8); ax[0, k].axhspan(64.5, 65.5, color="g", alpha=.08)
    ax[0, k].set(xlim=xl, ylim=(44 if sname == "nominal" else 63, 66.5), title=f"{sname}: 셀 온도 (시뮬레이션, 중간고사 2극 플랜트)", ylabel="°C")
    ax[1, k].set(xlim=xl, xlabel="시간 [s]", ylabel="히터 [W]")
    for a in ax[:, k]: a.grid(alpha=.3); a.legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "control_midterm_temperature.png")); plt.close(fig)
# 공급
srows = []
for v in ("1.0", "2.0"):
    for q in (1, 25):
        r = run_supply(v, q)
        srows.append(dict(version=v, q_uL_min=q, first_delivery_s=r["first_s"], max_60s_err_pct=round(r["max_60s_err_pct"], 4),
                          V_900s_uL=round(float(r["V"][-1]), 3), V_cmd_900s_uL=q * 15.0,
                          over_delivery_uL=round(float(r["V"][-1]) - q * 15.0, 3)))
        L.p(srows[-1])
write_csv("control_midterm_supply.csv", srows)
L.p("done")
