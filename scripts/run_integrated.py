"""Phase 5 통합 검증: 공정 기준 24조건 (간극 3 × 온도 2 × 유량 2 × 저장량 2) × 3 모드."""
from common import *
import itertools
from thermoflow.process import run_condition, FILL_WINDOW
L = Log("run_integrated.log")
rows = []
for gap, T, Q, V0 in itertools.product((100, 200, 300), (45, 65), (1, 25), (65, 225)):
    for mode in ("1.0-reproduce", "1.0-design@2.0-model", "2.0"):
        r = run_condition(gap, T, Q, V0, mode); rows.append(r); L.p(r)
write_csv("integrated_24cond.csv", rows)
summ = []
for mode in ("1.0-reproduce", "1.0-design@2.0-model", "2.0"):
    sel = [r for r in rows if r["mode"] == mode]
    done = [r for r in sel if r["filled"]]
    summ.append(dict(mode=mode, conditions=len(sel), completed=len(done), incomplete=len(sel) - len(done),
                     mean_cycle_s=round(sum(r["cycle_s"] for r in sel) / len(sel), 1),
                     mean_preheat_s=round(sum(r["t_preheat_s"] or 0 for r in sel) / len(sel), 1),
                     max_overshoot_C=max(r["overshoot_C"] for r in sel), mean_void_pct=round(sum(r["void_pct"] for r in sel) / len(sel), 3)))
    L.p(summ[-1])
write_csv("integrated_24cond_summary.csv", summ)
import numpy as np
fig, ax = plt.subplots(figsize=(12, 4.5))
lab = [f"{r['gap_um']}/{r['T_C']}/{r['Q_uLmin']}/{r['V0_uL']}" for r in rows if r["mode"] == "2.0"]
x = np.arange(len(lab))
for k, (mode, c) in enumerate((("1.0-reproduce", "#999"), ("1.0-design@2.0-model", "#e69f00"), ("2.0", "#0072b2"))):
    v = [r["cycle_s"] for r in rows if r["mode"] == mode]
    ax.bar(x + (k - 1) * 0.28, v, 0.28, color=c, label=mode)
    for i, r in enumerate([r for r in rows if r["mode"] == mode]):
        if not r["filled"]: ax.text(x[i] + (k - 1) * 0.28, r["cycle_s"] + 10, "×", ha="center", color="r", fontsize=10)
ax.set_xticks(x, lab, rotation=75, fontsize=7); ax.set(ylabel="사이클 시간 [s] (예열+프라이밍+충전)", title="공정 기준 24조건 비교 (간극/온도/유량/저장량), × = 600 s 내 미완료")
ax.legend(); ax.grid(axis="y", alpha=.3); fig.tight_layout(); fig.savefig(os.path.join(FIG, "integrated_24cond.png")); plt.close(fig)
L.p("done")
