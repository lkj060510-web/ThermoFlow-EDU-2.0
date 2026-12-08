"""보고서·영상용 그림: 보존 공급 모델 1.0 대 2.0 (1, 25 µL/min). 시뮬레이션."""
from common import *
import numpy as np
from thermoflow.supply_midterm import run_supply
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
for q, a in ((1, ax[0]), (25, ax[1])):
    for v, c in (("1.0", "#888"), ("2.0", "#36c")):
        r = run_supply(v, q); t = np.arange(len(r["V"]))
        a.plot(t, r["V"] - q * t / 60, color=c, label=f"{v}: 첫 토출 {r['first_s']:.2f} s, 900 s 누적 {r['V'][-1]:.3f} µL")
    a.axhline(0, color="k", lw=.6); a.set_xlabel("시간 [s]"); a.set_ylabel("누적 토출 − 명령 [µL]")
    a.set_title(f"{q} µL/min (보존 Motion 모델, 시뮬레이션)"); a.legend(fontsize=8); a.grid(alpha=.3)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "validation", "figures", "control_midterm_supply.png"), dpi=130)
