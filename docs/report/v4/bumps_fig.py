"""범프 배열 최적화 전후 비교 그림: CAD 좌표로 그린 평면도, 단면, 성능 막대."""
import os, sys, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Circle, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.geometry import CellGeometry
for f in fm.findSystemFonts():
    if "NanumBarunGothic" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = ["NanumBarunGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
geo = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/geometry.json"), encoding="utf-8"))
base = next(c for c in cells_from_cad_geometry(geo) if c.gap_um == 100 and c.array == "inline")
opt = CellGeometry(gap_um=100, array="inline", bump_d_mm=0.8, pitch_mm=3.5, bump_h_um=25)
best = json.load(open(os.path.join(ROOT, "validation", "results", "opt_bump_best.json")))
fig = plt.figure(figsize=(12.5, 4.6), dpi=200)
gs = fig.add_gridspec(2, 4, width_ratios=[1, 1, 1.1, 1.0], height_ratios=[1, 1], wspace=0.35, hspace=0.5)
for j, (g, d, h, n, ttl, col) in enumerate([(base, 1.3, 65, 25, "기존 셀 (CAD 기본)", "#7a8a99"), (opt, 0.8, 25, 30, "최적 셀", "#1f7a7a")]):
    ax = fig.add_subplot(gs[:, j])
    ax.add_patch(Rectangle((0, 0), 20, 20, fc="#f4f7fa", ec="#1f3a5f", lw=1.2))
    for x, y in g.bump_centers(): ax.add_patch(Circle((x, y), d / 2, fc=col, ec="white", lw=0.4))
    ax.annotate("", xy=(20.8, 10), xytext=(-1.5, 10), arrowprops=dict(arrowstyle="-|>", color="#d9822b", lw=1.4, alpha=0.0))
    ax.annotate("유동 방향 (주입 →)", xy=(20, -1.6), xytext=(0, -1.6), fontsize=8.5, color="#d9822b", va="center",
                arrowprops=dict(arrowstyle="-|>", color="#d9822b", lw=1.4))
    ax.set_xlim(-1, 21); ax.set_ylim(-3, 21); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{ttl}\nØ{d} mm, 피치 3.5 mm\n높이 {h} µm, {n}개", fontsize=9, color="#1f3a5f")
# 단면
ax = fig.add_subplot(gs[0, 2]); ax.set_title("범프 단면 (간극 100 µm, 축척 과장)", fontsize=9, color="#1f3a5f")
ax.add_patch(Rectangle((0, -20), 10, 20, fc="#c9d3dd")); ax.add_patch(Rectangle((0, 100), 10, 20, fc="#d8ecf3"))
ax.add_patch(Rectangle((1.2, 0), 1.3, 65, fc="#7a8a99")); ax.add_patch(Rectangle((6.0, 0), 0.8, 25, fc="#1f7a7a"))
ax.text(1.85, 70, "65 µm", ha="center", fontsize=8); ax.text(6.4, 30, "25 µm", ha="center", fontsize=8)
ax.text(1.85, 83, "남은 틈 35", ha="center", fontsize=7.5, color="#7a8a99"); ax.text(6.4, 60, "남은 틈 75", ha="center", fontsize=7.5, color="#1f7a7a")
ax.text(9.8, 108, "석영 상판", ha="right", fontsize=7.5); ax.text(9.8, -12, "기판", ha="right", fontsize=7.5)
ax.set_xlim(0, 10); ax.set_ylim(-22, 122); ax.set_xticks([]); ax.set_ylabel("높이 [µm]", fontsize=8); ax.tick_params(labelsize=7)
ax = fig.add_subplot(gs[1, 2])
b, o = best["baseline"], best["best"]
ks = [("충전 시간 [s]", "t_fill_s"), ("보이드 [%]", "void_pct"), ("선단 비대칭 [mm]", "skew_mm")]
import numpy as np
x = np.arange(3); w = 0.36
vb = [b[k] for _, k in ks]; vo = [o[k] for _, k in ks]
nb = [1] * 3; no = [vo[i] / vb[i] for i in range(3)]
ax.bar(x - w / 2, nb, w, color="#7a8a99", label="기존"); ax.bar(x + w / 2, no, w, color="#1f7a7a", label="최적")
for i in range(3): ax.text(x[i] + w / 2, 1.04, f"{(no[i]-1)*100:+.0f}%", ha="center", fontsize=7.5, color="#1f7a7a")
ax.set_xticks(x); ax.set_xticklabels([k for k, _ in ks], fontsize=7.5); ax.set_ylim(0, 1.45); ax.set_ylabel("기존 대비 비", fontsize=8)
ax.tick_params(labelsize=7); ax.legend(fontsize=7.5, frameon=False, ncol=2, loc="upper right"); ax.set_title("탐색 결과 (100 µm, 45 °C)", fontsize=9, color="#1f3a5f")
for s in ("top", "right"): ax.spines[s].set_visible(False)
# 2D 결과 (보이드 지도) 자리: 공정 차이 요약
ax = fig.add_subplot(gs[:, 3]); ax.axis("off")
txt = ("독립 시드·조밀 격자 재계산\n\n"
       "충전 시간\n  기존 32.7 s → 최적 28.6 s (−13 %)\n\n"
       "보이드 면적률\n  기존 3.56 % → 최적 2.32 %\n\n"
       "가중치 66조합 중 41조합(62 %)\n에서 같은 후보가 1위\n\n"
       "도면 TF2-C-OPT, STEP 3종\n(간극 100/200/300 µm)")
ax.text(0.02, 0.98, txt, va="top", fontsize=8.6, color="#24323f", linespacing=1.45,
        bbox=dict(boxstyle="round,pad=0.6", fc="#eef6f5", ec="#1f7a7a"))
p = os.path.join(HERE, "img", "d_bumpopt.png"); fig.savefig(p, dpi=200, bbox_inches="tight", facecolor="white"); print(p)
