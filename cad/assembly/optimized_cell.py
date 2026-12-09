"""최적화 범프 셀 CAD (Optimized cell): 범프 배열 다목적 최적화 결과(Inline, Ø0.8 mm, 피치 3.5 mm, 높이 25 µm, 30개)를
기준 셀과 같은 기판·스페이서·쿼츠·저장부 형상 위에 만든다. 간극 100/200/300 µm 3종 STEP + 기판 범프 DXF + 셀 도면 PDF.
좌표: 유동 솔버 (x 유동, y 폭) → CAD (X = 190 + y, Y = 160 + x), 기판 상면 z = 22.0 mm. 실행: python cad/assembly/optimized_cell.py"""
import os, sys, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import cadquery as cq, ezdxf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager
for fp in ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf",):
    if os.path.exists(fp): font_manager.fontManager.addfont(fp); plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]
from model import build, cyl_z, color
from thermoflow.geometry import CellGeometry
best = json.load(open(os.path.join(ROOT, "validation", "results", "opt_bump_best.json")))["best"]
D, P, H = best["d_mm"], best["pitch_mm"], best["h_b_um"] / 1000.0
OUT = os.path.join(HERE, "out", "cells"); DRW = os.path.join(ROOT, "drawings"); os.makedirs(OUT, exist_ok=True)
CELL = ["substrate", "spacer", "quartz", "reservoir", "vent_lip"]
rows = []
for gap in (100, 200, 300):
    g = CellGeometry(gap_um=float(gap), array=best["array"], bump_d_mm=D, pitch_mm=P, bump_h_um=best["h_b_um"])
    pts = [(190.0 + float(y), 160.0 + float(x)) for x, y in g.bump_centers()]
    pp, _ = build(gap, "plain")
    a = cq.Assembly(name=f"g{gap}_optimized")
    for k in CELL: a.add(pp[k], name=k, color=cq.Color(*color(k)))
    for i, (bx, by) in enumerate(pts):
        a.add(cyl_z(bx, by, 22.0, 22.0 + H, D), name=f"bump_opt_{i:02d}", color=cq.Color(*color("bump_")))
    fn = os.path.join(OUT, f"g{gap}_optimized.step"); a.save(fn)
    q = pp["quartz"].val().BoundingBox(); s = pp["substrate"].val().BoundingBox()
    rows.append(dict(config_id=f"g{gap}_optimized", gap_um=gap, pattern=best["array"], n_bumps=len(pts), bump_d_mm=D, bump_h_mm=H, pitch_mm=P,
                     measured_gap_mm=round(q.zmin - s.zmax, 4), file=f"cad/assembly/out/cells/g{gap}_optimized.step"))
    doc = ezdxf.new(setup=True); m = doc.modelspace(); sb = s
    m.add_lwpolyline([(0, 0), (sb.xlen, 0), (sb.xlen, sb.ylen), (0, sb.ylen)], close=True)
    for bx, by in pts: m.add_circle((bx - sb.xmin, by - sb.ymin), D / 2)
    m.add_text(f"g{gap}_optimized gap {gap} um, bumps {len(pts)}, d {D} mm, pitch {P} mm, h {H} mm", height=1.0).set_placement((0, sb.ylen + 2))
    doc.saveas(os.path.join(DRW, f"TF2-C_g{gap}_optimized_substrate_bumps.dxf"))
    print(rows[-1], flush=True)
with open(os.path.join(ROOT, "validation", "results", "cad_optimized_cells.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# 셀 도면 (평면 + 단면, 치수)
g = CellGeometry(gap_um=100.0, array=best["array"], bump_d_mm=D, pitch_mm=P, bump_h_um=best["h_b_um"])
fig = plt.figure(figsize=(11.69, 8.27)); ax = fig.add_axes([0.06, 0.25, 0.5, 0.68]); ax2 = fig.add_axes([0.62, 0.55, 0.34, 0.3])
ax.add_patch(plt.Rectangle((0, 0), 40, 36, fill=False, lw=1.2)); ax.add_patch(plt.Rectangle((6, 5), 28, 26, fill=False, lw=0.8, ls="--"))
ax.add_patch(plt.Rectangle((10, 8), 20, 20, fill=False, lw=0.8, ec="tab:blue"))
for x, y in g.bump_centers(): ax.add_patch(plt.Circle((10 + y, 8 + x), D / 2, fc="#e0b050", ec="k", lw=0.5))
ax.annotate("", (10, -2.5), (30, -2.5), arrowprops=dict(arrowstyle="<->", lw=0.7)); ax.text(20, -4, "20.0 (관찰영역)", ha="center", fontsize=8)
ax.annotate("", (0, -6.5), (40, -6.5), arrowprops=dict(arrowstyle="<->", lw=0.7)); ax.text(20, -8, "40.0 (기판)", ha="center", fontsize=8)
(x0, y0), (x1, y1) = g.bump_centers()[0], g.bump_centers()[1]
ax.annotate("", (10 + y0, 8 + x0 - 1.2), (10 + y1, 8 + x1 - 1.2), arrowprops=dict(arrowstyle="<->", lw=0.7)); ax.text(10 + (y0 + y1) / 2, 8 + x0 - 2.3, f"p {P}", ha="center", fontsize=8)
ax.text(10 + y0 + 0.8, 8 + x0 + 0.6, f"Ø{D}", fontsize=8); ax.arrow(20, 30.5, 0, 3, head_width=0.6, color="tab:blue"); ax.text(21, 32, "유동 방향 (입구 → 출구)", fontsize=8, color="tab:blue")
ax.set_xlim(-3, 43); ax.set_ylim(-10, 40); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("평면도 (기판 상면, 범프 30개)", fontsize=10)
ax2.add_patch(plt.Rectangle((0, 0), 20, 2.0, fc="#cde")); ax2.add_patch(plt.Rectangle((0, 2.0 + 0.1), 20, 1.0, fc="#eef"))
for x in (3.5, 7.0, 10.5, 14.0, 17.5): ax2.add_patch(plt.Rectangle((x - D / 2, 2.0), D, 0.025 * 8, fc="#e0b050"))
ax2.text(10, 1.0, "유리 기판 t2.0", ha="center", fontsize=8); ax2.text(10, 2.6, "쿼츠 상판 (간극 100/200/300 µm)", ha="center", fontsize=8); ax2.text(0, 2.35, "범프 h 25 µm (세로 ×8 확대)", fontsize=7)
ax2.set_xlim(-1, 21); ax2.set_ylim(-0.3, 3.4); ax2.axis("off"); ax2.set_title("단면 A-A (개략)", fontsize=10)
tb = fig.add_axes([0.62, 0.06, 0.34, 0.36]); tb.axis("off")
info = [("도면 번호", "TF2-C-OPT"), ("부품", "최적화 범프 셀 (g100/g200/g300_optimized)"), ("범프", f"Inline, Ø{D} mm, 피치 {P} mm, 높이 {H * 1000:.0f} µm, {len(g.bump_centers())}개"),
        ("재질", "기판 유리, 범프 Cu 도금(모사), 스페이서 PET"), ("근거", "범프 배열 다목적 최적화 (충전 시간·보이드·선단 비대칭)"), ("CAD", "cad/assembly/out/cells/g*_optimized.step"), ("단위", "mm, 3각법, 축척 2:1 (A4)")]
for i, (k, v) in enumerate(info):
    tb.text(0, 1 - i * 0.13, k, fontsize=8.5, weight="bold"); tb.text(0.28, 1 - i * 0.13, v, fontsize=8.5)
fig.suptitle("ThermoFlow-EDU 2.0 — 최적화 범프 셀 (Optimized Cell)", fontsize=13)
fig.savefig(os.path.join(DRW, "TF2-C-OPT_optimized_cell.pdf")); fig.savefig(os.path.join(DRW, "TF2-C-OPT_optimized_cell.svg"))
print("drawing saved")
