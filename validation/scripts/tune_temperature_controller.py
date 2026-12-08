"""2.0 온도 제어기(PI2: 2자유도 PI + 정적·동적 FF + back-calculation AW + 설정치 램프)를
중간고사 2극 플랜트에서 튜닝. 시나리오: nominal, loss(이득 ×0.73), noise(σ 0.12), 플랜트 이득 ±20 % (모델 오차).
목적: 최악 경우 정착시간(±0.5 °C, 60 s 창) 최소, 단 최악 오버슈트 ≤ 0.2 °C, 외란 최대 편차 ≤ 1.0 °C."""
from common import *
import itertools
from thermoflow.thermal import PI2
from thermoflow.thermal_midterm import MidtermPlant, simulate_midterm, midterm_metrics, LegacyPI
L = Log("tune_pi2_midterm.log")
def evaluate(mk):
    out = {}
    for name, case, gs in (("nominal", "nominal", 1.0), ("loss", "loss", 1.0), ("noise", "noise", 1.0), ("g0.8", "nominal", 0.8), ("g1.2", "nominal", 1.2)):
        o = simulate_midterm(mk(), case, plant=MidtermPlant(gain_scale=gs))
        out[name] = midterm_metrics(o, case)
    return out
rows = []
for Kp, Ki, ramp, Kaw in itertools.product((2.2, 4, 6, 8), (0.018, 0.03, 0.05, 0.08), (0.1, 0.2, 0.4), (0.2, 0.5)):
    r = evaluate(lambda: PI2(Kp=Kp, Ki=Ki, ramp=ramp, Kaw=Kaw, P_max=30.0))
    st = [v["settle_s"] if v["settle_s"] is not None else 9999 for v in r.values()]
    row = dict(Kp=Kp, Ki=Ki, ramp=ramp, Kaw=Kaw, worst_settle_s=max(st), nominal_settle_s=r["nominal"]["settle_s"],
               worst_overshoot_C=round(max(v["overshoot_C"] for v in r.values()), 4),
               loss_max_dev_C=round(r["loss"]["loss_max_dev_C"], 4), loss_recovery_s=r["loss"]["recovery_after_loss_s"],
               noise_ripple_C=round(r["noise"]["ripple_pp_C"], 4), rise63_s=r["nominal"]["rise_to_63_s"])
    rows.append(row)
write_csv("pi2_midterm_gain_search.csv", rows)
ok = [r for r in rows if r["worst_overshoot_C"] <= 0.2 and r["loss_max_dev_C"] <= 1.0]
best = min(ok, key=lambda r: (r["worst_settle_s"], r["loss_max_dev_C"]))
L.p("feasible", len(ok), "of", len(rows)); L.p("best", best)
for r in sorted(ok, key=lambda r: r["worst_settle_s"])[:8]: L.p(r)
write_json("pi2_midterm_best.json", best)

# ---- 2.0 최종안: 모델추종 2-DOF (ModelFollowPI) 격자
from thermoflow.thermal_midterm import ModelFollowPI
rows2 = []
for Kp, Ki, Pm in itertools.product((1, 2.2, 4, 8), (0.01, 0.03, 0.05, 0.1), (20, 24, 27)):
    r = evaluate(lambda: ModelFollowPI(Kp, Ki, P_ff_max=Pm))
    st = [v["settle_s"] if v["settle_s"] is not None else 9999 for v in r.values()]
    rows2.append(dict(Kp=Kp, Ki=Ki, P_ff_max=Pm, worst_settle_s=max(st), nominal_settle_s=r["nominal"]["settle_s"],
                      worst_overshoot_C=round(max(v["overshoot_C"] for v in r.values()), 4), loss_max_dev_C=round(r["loss"]["loss_max_dev_C"], 4),
                      loss_recovery_s=r["loss"]["recovery_after_loss_s"], noise_ripple_C=round(r["noise"]["ripple_pp_C"], 4)))
write_csv("mfpi_midterm_gain_search.csv", rows2)
ok2 = [r for r in rows2 if r["worst_overshoot_C"] <= 0.2 and r["loss_max_dev_C"] <= 1.0]
L.p("MFPI best", min(ok2, key=lambda r: (r["worst_settle_s"], r["loss_max_dev_C"])))
