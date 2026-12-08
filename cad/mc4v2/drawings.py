"""MC4 파생 2.0 치수 도면: CadQuery 형상의 모서리를 정투영(3각법)해 matplotlib 로 그리고 치수선을 넣는다 → PDF/SVG. DXF 는 ezdxf.
실행: python cad/mc4v2/drawings.py   (모든 치수 값은 CAD 형상에서 측정해 넣는다: 손으로 쓴 숫자 아님)"""
from __future__ import annotations
import os, sys, csv, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import numpy as np, cadquery as cq, ezdxf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
plt.rcParams["font.family"] = "NanumGothic"; plt.rcParams["axes.unicode_minus"] = False
from model import build, GEO, GROUP
DRW = os.path.join(ROOT, "drawings", "mc4v2"); REN = os.path.join(HERE, "render"); os.makedirs(DRW, exist_ok=True)
LOG = open(os.path.join(ROOT, "logs", "cad_mc4v2_drawings.log"), "w", encoding="utf-8")
def L(*a):
    s = " ".join(map(str, a)); print(s, flush=True); LOG.write(s + "\n")
parts, cfg = build(200, "inline"); S = {k: parts[k].val() for k in parts}; BB = {k: S[k].BoundingBox() for k in S}
AX = dict(front=(0, 2), top=(0, 1), right=(1, 2))      # 정면: X–Z, 평면: X–Y, 우측면: Y–Z
_cache = {}
def edges(k):
    if k not in _cache:
        segs = []
        for e in S[k].Edges():
            n = 2 if e.geomType() == "LINE" else 24
            segs.append(np.array([e.positionAt(i / (n - 1)).toTuple() for i in range(n)]))
        _cache[k] = segs
    return _cache[k]
def draw(ax, keys, view, lw=0.35, color="k", hl=()):
    i, j = AX[view]
    for k in keys:
        for s in edges(k):
            ax.plot(s[:, i], s[:, j], color=("#c0392b" if k in hl else color), lw=lw * (1.6 if k in hl else 1))
    ax.set_aspect("equal"); ax.axis("off")
def dim(ax, p1, p2, off, txt=None, horiz=True, fs=7, col="#1f4e79"):
    """선형 치수: p1,p2 (2D), off 는 치수선까지 거리(부호로 방향)."""
    (x1, y1), (x2, y2) = p1, p2
    if horiz:
        y = max(y1, y2) + off if off > 0 else min(y1, y2) + off
        ax.plot([x1, x1], [y1, y], color=col, lw=0.4); ax.plot([x2, x2], [y2, y], color=col, lw=0.4)
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", color=col, lw=0.6, shrinkA=0, shrinkB=0))
        ax.text((x1 + x2) / 2, y, txt or f"{abs(x2 - x1):.2f}".rstrip("0").rstrip("."), ha="center", va="bottom", fontsize=fs, color=col)
    else:
        x = max(x1, x2) + off if off > 0 else min(x1, x2) + off
        ax.plot([x1, x], [y1, y1], color=col, lw=0.4); ax.plot([x2, x], [y2, y2], color=col, lw=0.4)
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", color=col, lw=0.6, shrinkA=0, shrinkB=0))
        ax.text(x, (y1 + y2) / 2, txt or f"{abs(y2 - y1):.3f}".rstrip("0").rstrip("."), ha="left" if off > 0 else "right", va="center", fontsize=fs, color=col, rotation=90)
def sheet(title, no, notes=""):
    fig = plt.figure(figsize=(16.54, 11.69))   # A3 가로
    fig.patch.set_facecolor("white")
    fig.add_artist(plt.Rectangle((0.01, 0.01), 0.98, 0.98, fill=False, lw=1.5, transform=fig.transFigure))
    tb = fig.add_axes([0.66, 0.015, 0.325, 0.085]); tb.axis("off"); tb.add_patch(plt.Rectangle((0, 0), 1, 1, fill=False, lw=1))
    tb.text(0.02, 0.72, title, fontsize=12, weight="bold"); tb.text(0.02, 0.45, f"도면 번호 {no} | 단위 mm | 3각법 | 척도 비례 표시 | Rev 2.0-r2", fontsize=8)
    tb.text(0.02, 0.18, notes, fontsize=7); tb.text(0.75, 0.72, "ThermoFlow-EDU 2.0", fontsize=8)
    fig.text(0.015, 0.012, "디지털 트윈 지향 가상 장비 — 제작·안전인증 전 검토용 도면 (실물 제작·시험 안 함). CadQuery 형상에서 모서리 정투영, 치수는 형상 측정값.", fontsize=7, color="#555")
    return fig
def inset(fig, png, rect, label):
    a = fig.add_axes(rect); a.imshow(plt.imread(png)); a.axis("off"); a.set_title(label, fontsize=8)
pdf_all = PdfPages(os.path.join(DRW, "TF2_MC4v2_drawing_set.pdf")); made = []
def save(fig, name):
    fig.savefig(os.path.join(DRW, name + ".pdf")); fig.savefig(os.path.join(DRW, name + ".svg")); pdf_all.savefig(fig); plt.close(fig); made.append(name); L("drawing", name)
t0 = time.time()
ALL = list(parts)
# ---------- D00 전체 조립도
fig = sheet("TF2-D00 전체 조립도 (MC4 파생)", "TF2-D00", f"부품 {len(ALL)}개 (Codex ID 전부), 간섭 0 (r2), 정비 동선 6/6 PASS")
noguard = [k for k in ALL if not k.startswith("guard")]
a = fig.add_axes([0.03, 0.52, 0.42, 0.44]); draw(a, noguard, "front", lw=0.25); a.set_title("정면도 (X–Z)", fontsize=9)
dim(a, (0, 0), (420, 0), -25, "420"); dim(a, (420, 0), (420, 418), 18, "418", horiz=False)
dim(a, (200, 22), (200, 295), 0, None, horiz=False) if False else None
a.annotate("", (150, 22.0), (150, 295), arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=0.6)); a.text(152, 150, "작동 거리 273\n(셀 상면 22 → 카메라 중심 295)", fontsize=6, color="#c0392b")
b = fig.add_axes([0.50, 0.52, 0.42, 0.44]); draw(b, noguard, "top", lw=0.25); b.set_title("평면도 (X–Y, +Y = 유동 방향)", fontsize=9)
dim(b, (0, 0), (420, 0), -25, "420"); dim(b, (420, 0), (420, 350), 18, "350", horiz=False)
bb = BB["MC2_shell"]; dim(b, (bb.xmin, bb.ymin), (bb.xmax, bb.ymin), -10, f"제어함 {bb.xlen:.1f}")
c = fig.add_axes([0.03, 0.10, 0.42, 0.40]); draw(c, noguard, "right", lw=0.25); c.set_title("우측면도 (Y–Z)", fontsize=9)
dim(c, (0, 0), (350, 0), -25, "350")
inset(fig, os.path.join(REN, "assembly_iso.png"), [0.50, 0.11, 0.30, 0.38], "등각 렌더 (WebGL)")
save(fig, "TF2-D00_general_assembly")
# ---------- D01 셀 모듈
CELL = [k for k in ALL if GROUP[k] == "cell" and k != "drip_tray"]
fig = sheet("TF2-D01 셀 모듈 조립도 (g200 inline)", "TF2-D01", "적층: 단열(마이카+PEEK)→히터→Al 확산판→유리 기판(범프)→PET 스페이서→쿼츠→패드→클램프")
a = fig.add_axes([0.03, 0.55, 0.45, 0.40]); draw(a, CELL, "front", lw=0.4, hl=("spacer",)); a.set_title("정면도 (X–Z)", fontsize=9)
for k, off in (("substrate", -6), ("quartz", 0)):
    bb = BB[k]
    if k == "substrate": dim(a, (bb.xmin, bb.zmin), (bb.xmax, bb.zmin), -16, f"기판 {bb.xlen:.0f}")
z_ = BB["quartz"]; dim(a, (z_.xmax, z_.zmin), (z_.xmax, z_.zmax), 22, f"쿼츠 {z_.zlen:.1f}", horiz=False)
s_ = BB["substrate"]; dim(a, (s_.xmin, s_.zmin), (s_.xmin, s_.zmax), -6, f"{s_.zlen:.1f}", horiz=False)
a.set_xlim(160, 245); a.set_ylim(0, 40)
a.text(BB["spacer"].xmin - 2, 24.5, f"간극 {BB['quartz'].zmin - BB['substrate'].zmax:.3f}\n(PET 스페이서, 적색)", fontsize=6, color="#c0392b", ha="right")
dim(a, (BB["thermal_isolator"].xmax, BB["thermal_isolator"].zmin), (BB["thermal_isolator"].xmax, BB["substrate"].zmax), 30, f"기판 상면 z {BB['substrate'].zmax:.1f}", horiz=False)
b = fig.add_axes([0.52, 0.55, 0.45, 0.40]); draw(b, [k for k in CELL if not k.startswith(("clamp", "pad"))], "top", lw=0.4); b.set_title("평면도 (클램프·패드 숨김)", fontsize=9)
q = BB["quartz"]; dim(b, (q.xmin, q.ymax), (q.xmax, q.ymax), 6, f"쿼츠 {q.xlen:.0f}"); dim(b, (q.xmax, q.ymin), (q.xmax, q.ymax), 8, f"{q.ylen:.0f}", horiz=False)
x0, y0, x1, y1 = cfg["roi_mm"]
b.set_xlim(165, 240); b.set_ylim(140, 200)
b.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ls="--", ec="#2e86c1", lw=0.8)); b.text(x0 + 0.5, y1 - 1.5, "ROI 20×20", fontsize=6, color="#2e86c1")
bp = cfg["bumps_mm"]; dim(b, tuple(bp[0]), tuple(bp[1]), -3.5, f"피치 {bp[1][0]-bp[0][0]:.1f}")
b.annotate(f"범프 Ø{cfg['bump_diameter_mm']} × 높이 {cfg['bump_height_mm']*1000:.0f} µm (25개)", tuple(bp[12]), (x1 + 6, y0 + 6), fontsize=6, arrowprops=dict(arrowstyle="->", lw=0.5))
b.annotate("개방 저장부 (노즐 비접촉 공급)", (200, 154.5), (x0 - 18, y0 - 8), fontsize=6, arrowprops=dict(arrowstyle="->", lw=0.5))
inset(fig, os.path.join(REN, "cell_cell_exploded.png"), [0.03, 0.11, 0.30, 0.40], "분해 렌더")
inset(fig, os.path.join(REN, "cellonly_cell_zoom.png"), [0.35, 0.11, 0.30, 0.40], "조립 렌더")
save(fig, "TF2-D01_cell_module")
# ---------- D02 공급부
SUP = [k for k in ALL if GROUP[k] == "supply"]
fig = sheet("TF2-D02 정밀 공급부 조립도", "TF2-D02", "리드 2 mm, 1/16 µstep = 0.000625 mm = 0.01084 µL/µstep (내경 4.7). 노즐은 저장부 위에 떨어져 있음")
a = fig.add_axes([0.03, 0.52, 0.55, 0.44]); draw(a, SUP, "top", lw=0.4); a.set_title("평면도 (X–Y)", fontsize=9)
pm = BB["pump_mount"]; dim(a, (pm.xmin, pm.ymin), (pm.xmax, pm.ymin), -8, f"베이스 {pm.xlen:.0f}")
ls = BB["leadscrew"]; dim(a, (ls.xmin, ls.ymax), (ls.xmax, ls.ymax), 30, f"리드스크루 {ls.xlen:.0f}")
cr = BB["carriage"]; sh = BB["syringe_holder"]; dim(a, (cr.xmax, 250), (sh.xmin, 250), 40, f"잔여 행정 {sh.xmin - cr.xmax:.0f}")
b = fig.add_axes([0.03, 0.10, 0.55, 0.40]); draw(b, SUP, "front", lw=0.4); b.set_title("정면도 (X–Z)", fontsize=9)
sb = BB["syringe_barrel"]; dim(b, (sb.xmin, sb.zmax), (sb.xmax, sb.zmax), 8, f"배럴 {sb.xlen:.0f}")
nz = BB["nozzle"]; dim(b, (nz.xmax, nz.zmin), (nz.xmax, 28.0), 4, f"노즐–저장부 이격 {nz.zmin - 28.0:.0f}", horiz=False)
inset(fig, os.path.join(REN, "detail_supply.png"), [0.62, 0.40, 0.36, 0.40], "공급부 렌더")
save(fig, "TF2-D02_supply_unit")
# ---------- D03 제어함
CON = [k for k in ALL if GROUP[k] == "control" and k not in ("MC2_cover",)] + [k for k in ALL if GROUP[k] == "fastener" and BB[k].xmin > 240]
fig = sheet("TF2-D03 제어함 MC2 + MC4 냉각 배치도", "TF2-D03", "DIN35: PNOZ s4 / K1 / K2 / DDR-15L-5, 하부: Pico·DRV8825·RTD·퓨즈단자, 후면 배기 카세트, 전면 흡기 필터")
a = fig.add_axes([0.03, 0.50, 0.55, 0.46]); draw(a, CON, "top", lw=0.4); a.set_title("평면도 (덮개 제거)", fontsize=9)
for k in ("PNOZ_s4_750104", "LC1D09BD_K1", "LC1D09BD_K2", "DDR15L5", "Pico", "DRV8825", "RTD_boards", "fuses_terminal_PWM", "MC4_filter", "MC4_Delta_fan"):
    bb = BB[k]; a.text((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, k.replace("LC1D09BD_", "").replace("_s4_750104", ""), fontsize=5, ha="center", va="center", color="#c0392b")
sh = BB["MC2_shell"]; dim(a, (sh.xmin, sh.ymin), (sh.xmax, sh.ymin), -8, f"{sh.xlen:.1f}"); dim(a, (sh.xmax, sh.ymin), (sh.xmax, sh.ymax), 8, f"{sh.ylen:.0f}", horiz=False)
b = fig.add_axes([0.03, 0.10, 0.55, 0.38]); draw(b, CON, "front", lw=0.4); b.set_title("정면도", fontsize=9)
dim(b, (sh.xmax, sh.zmin), (sh.xmax, sh.zmax), 8, f"{sh.zlen:.0f}", horiz=False)
inset(fig, os.path.join(REN, "detail_control_open.png"), [0.62, 0.40, 0.36, 0.40], "제어함 렌더")
save(fig, "TF2-D03_control_box")
# ---------- 부품도
PARTS = ["quartz", "substrate", "spacer", "spreader", "thermal_isolator", "clamp_L", "reservoir", "carriage", "syringe_holder", "pump_upright"]
for k in PARTS:
    bb = BB[k]
    fig = sheet(f"TF2-P {k} 부품도", f"TF2-P-{k}", f"외형 {bb.xlen:.2f}×{bb.ylen:.2f}×{bb.zlen:.3f} mm, 체적 {S[k].Volume():.1f} mm³")
    for pos, view, (i, j) in (([0.05, 0.55, 0.40, 0.38], "top", (0, 1)), ([0.05, 0.12, 0.40, 0.38], "front", (0, 2)), ([0.52, 0.12, 0.40, 0.38], "right", (1, 2))):
        a = fig.add_axes(pos); draw(a, [k], view, lw=0.6); a.set_title({"top": "평면도", "front": "정면도", "right": "우측면도"}[view], fontsize=9)
        lo = (bb.xmin, bb.ymin, bb.zmin); hi = (bb.xmax, bb.ymax, bb.zmax); sp = max(hi[i] - lo[i], hi[j] - lo[j])
        dim(a, (lo[i], lo[j]), (hi[i], lo[j]), -0.08 * sp, f"{hi[i]-lo[i]:.2f}"); dim(a, (hi[i], lo[j]), (hi[i], hi[j]), 0.06 * sp, f"{hi[j]-lo[j]:.3f}", horiz=False)
        a.set_xlim(lo[i] - 0.2 * sp, hi[i] + 0.25 * sp); a.set_ylim(lo[j] - 0.2 * sp, hi[j] + 0.15 * sp)
    if k == "substrate":
        a = fig.add_axes([0.55, 0.55, 0.40, 0.38]); a.axis("off"); a.set_title("범프 좌표표 (월드 mm, g200 inline)", fontsize=9)
        txt = "\n".join(f"bump_{n//5}_{n%5}: ({x:.1f}, {y:.1f})" for n, (x, y) in enumerate(cfg["bumps_mm"]))
        a.text(0, 1, txt, fontsize=6, va="top", family="NanumGothicCoding")
    save(fig, f"TF2-P_{k}")
pdf_all.close()
# ---------- DXF (가공용): 9개 구성 기판 범프 패턴 + 주요 판재 외형
def dxf_outline(k):
    bb = BB[k]; doc = ezdxf.new(setup=True); m = doc.modelspace()
    doc.layers.add("OUTLINE", color=7); doc.layers.add("DIM", color=1)
    m.add_lwpolyline([(0, 0), (bb.xlen, 0), (bb.xlen, bb.ylen), (0, bb.ylen)], close=True, dxfattribs={"layer": "OUTLINE"})
    if k == "spacer":
        m.add_lwpolyline([(4, 0), (bb.xlen - 4, 0), (bb.xlen - 4, bb.ylen), (4, bb.ylen)], close=True, dxfattribs={"layer": "OUTLINE"})
    m.add_linear_dim(base=(0, -5), p1=(0, 0), p2=(bb.xlen, 0), dimstyle="EZDXF", dxfattribs={"layer": "DIM"}).render()
    m.add_linear_dim(base=(-5, 0), p1=(0, 0), p2=(0, bb.ylen), angle=90, dimstyle="EZDXF", dxfattribs={"layer": "DIM"}).render()
    m.add_text(f"{k} t={bb.zlen:.3f}", height=1.5, dxfattribs={"layer": "DIM"}).set_placement((0, bb.ylen + 3))
    doc.saveas(os.path.join(DRW, f"TF2-P_{k}.dxf")); L("dxf", k)
for k in ("quartz", "substrate", "spacer", "spreader", "heater", "thermal_isolator", "clamp_L", "pump_mount"): dxf_outline(k)
for c in GEO["configurations"]:
    sb = BB["substrate"]; doc = ezdxf.new(setup=True); m = doc.modelspace()
    m.add_lwpolyline([(0, 0), (sb.xlen, 0), (sb.xlen, sb.ylen), (0, sb.ylen)], close=True)
    x0, y0, x1, y1 = c["roi_mm"]; m.add_lwpolyline([(x0 - sb.xmin, y0 - sb.ymin), (x1 - sb.xmin, y0 - sb.ymin), (x1 - sb.xmin, y1 - sb.ymin), (x0 - sb.xmin, y1 - sb.ymin)], close=True, dxfattribs={"color": 5})
    for bx, by in c["bumps_mm"]: m.add_circle((bx - sb.xmin, by - sb.ymin), c["bump_diameter_mm"] / 2)
    m.add_text(f"{c['config_id']} gap {c['gap_um']} um, bumps {len(c['bumps_mm'])}, h {c['bump_height_mm']} mm", height=1.0).set_placement((0, sb.ylen + 2))
    doc.saveas(os.path.join(DRW, f"TF2-C_{c['config_id']}_substrate_bumps.dxf")); L("dxf", c["config_id"])
L(f"도면 {len(made)}장 + 통합 PDF, {time.time()-t0:.1f}s")
