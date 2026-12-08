"""접촉 FEA 결과 정리: 격자 수렴(Roache GCI, 3단계 비 1.5), Codex 접합 결과·중간고사 0.176 µm 와 비교 그림."""
import os, sys, csv, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
d = pd.read_csv(os.path.join(ROOT, "validation", "results", "fea_contact.csv"))
cx = pd.read_csv(os.path.join(ROOT, "data/design_inputs/thermal_structural_supply/structural/gap_sweep.csv"))
log = open(os.path.join(ROOT, "validation", "logs", "fea_contact_report.log"), "w", encoding="utf-8")
def P(*a):
    s = " ".join(map(str, a)); print(s); log.write(s + "\n")
rows = []
for mode in ("contact", "bonded"):
    s = d[(d.gap_um == 200) & (d.T_C == 65) & (d["mode"] == mode)].sort_values("h_mm", ascending=False)
    for q in ("dgap_center_um", "dgap_roi_max_um", "vm_max_quartz_MPa", "vm_max_PET_MPa"):
        f3, f2, f1 = s[q].values          # 조 → 밀
        r = 1.5; e21, e32 = f1 - f2, f2 - f3
        if e21 * e32 > 0 and abs(e21) >= abs(e32):
            p = float("nan"); gci = float("nan"); ext = float("nan"); note = "발산 (격자를 줄일수록 커짐: 접합 모서리 응력 특이점)"
        elif e21 == 0 or e32 == 0 or e21 / e32 <= 0:
            p = float("nan"); gci = abs(e21 / f1) * 100 * 3 if f1 else float("nan"); ext = float("nan"); note = "단조 수렴 아님" if e21 * e32 < 0 else "변화 없음"
        else:
            p = math.log(abs(e32 / e21)) / math.log(r); ext = f1 + e21 / (r ** p - 1); gci = 1.25 * abs(e21 / f1) / (r ** p - 1) * 100; note = "단조 수렴"
        rows.append(dict(mode=mode, quantity=q, coarse_1mm=f3, medium_0_667mm=f2, fine_0_444mm=f1, order_p=round(p, 2) if p == p else None,
                         richardson=round(ext, 5) if ext == ext else None, GCI_fine_pct=round(gci, 3) if gci == gci else None, note=note))
        P(rows[-1])
pd.DataFrame(rows).to_csv(os.path.join(ROOT, "validation", "results", "fea_contact_gci.csv"), index=False, encoding="utf-8-sig")
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
for g, c in ((100, "#36c"), (200, "#c63"), (300, "#3a6")):
    for mode, ls in (("contact", "-"), ("bonded", "--")):
        s = d[(d.gap_um == g) & (d["mode"] == mode) & (d.h_mm.round(3) == 0.667)].sort_values("T_C")
        ax[0].plot(s.T_C, s.dgap_center_um, ls, marker="o", color=c, label=f"g{g} {'접촉(무마찰)' if mode == 'contact' else '접합(TIE)'}")
    cc = cx[(cx.gap_um == g) & (cx.grid_size_mm == 1)].sort_values("nominal_C")
    ax[0].plot(cc.nominal_C, cc.min_delta_um, ":", marker="x", color=c, label=f"g{g} Codex 접합 (최소)")
ax[0].axhline(0.176, color="k", lw=0.8); ax[0].text(26, 0.19, "중간고사 보고 0.176 µm", fontsize=8)
ax[0].set_xlabel("온도 [°C]"); ax[0].set_ylabel("ROI 중심 간극 변화 Δg [µm]"); ax[0].set_title("간극 변화: 접촉 vs 접합 (Claude) vs Codex"); ax[0].legend(fontsize=6, ncol=2)
s = d[(d.gap_um == 200) & (d.T_C == 65)]
for mode, m in (("contact", "o"), ("bonded", "s")):
    q = s[s["mode"] == mode].sort_values("h_mm")
    ax[1].plot(q.h_mm, q.dgap_center_um, marker=m, label=f"{mode} Δg 중심")
    ax[1].plot(q.h_mm, q.dgap_roi_max_um, marker=m, ls="--", label=f"{mode} Δg ROI 최대")
ax[1].invert_xaxis(); ax[1].set_xlabel("요소 크기 [mm] (1.0 → 0.667 → 0.444)"); ax[1].set_ylabel("Δg [µm]"); ax[1].set_title("격자 수렴 (g200, 65 °C)"); ax[1].legend(fontsize=7)
for mode, m in (("contact", "o"), ("bonded", "s")):
    q = s[s["mode"] == mode].sort_values("h_mm")
    for k, c in (("vm_max_quartz_MPa", "#36c"), ("vm_max_glass_MPa", "#3a6"), ("vm_max_PET_MPa", "#c63")):
        ax[2].plot(q.h_mm, q[k], marker=m, color=c, ls="-" if mode == "contact" else "--", label=f"{mode} {k.split('_')[2]}")
ax[2].invert_xaxis(); ax[2].set_yscale("log"); ax[2].set_xlabel("요소 크기 [mm]"); ax[2].set_ylabel("von Mises 최대 [MPa]"); ax[2].set_title("von Mises (접합은 모서리 특이점: 격자 따라 증가)"); ax[2].legend(fontsize=6)
plt.tight_layout(); plt.savefig(os.path.join(ROOT, "validation", "figures", "fea_contact.png"), dpi=130); P("figure saved")
