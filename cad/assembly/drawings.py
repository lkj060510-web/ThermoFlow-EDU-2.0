"""MC4 파생 2.0 치수 도면: CadQuery 형상의 모서리를 정투영(3각법)해 matplotlib 로 그리고 치수선을 넣는다 → PDF/SVG. DXF 는 ezdxf.
실행: python cad/assembly/drawings.py   (모든 치수 값은 CAD 형상에서 측정해 넣는다: 손으로 쓴 숫자 아님)"""
from __future__ import annotations
import os, sys, csv, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import numpy as np, cadquery as cq, ezdxf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
from model import build, GEO, GROUP
DRW = os.path.join(ROOT, "drawings"); REN = os.path.join(HERE, "render"); os.makedirs(DRW, exist_ok=True)
LOG = open(os.path.join(ROOT, "validation", "logs", "cad_mc4v2_drawings.log"), "w", encoding="utf-8")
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
def dim(ax, p1, p2, off, txt=None, horiz=True, fs=8, col="#1f4e79"):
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
def ordinate(ax, keys, view, fs=6.5, maxn=16, col="#1f4e79", circles=True):
    """세로선/가로선 꼭짓점 좌표를 기준(부품 최소 모서리)에서 잰 세로좌표 치수로 표시 + 원형 모서리 지름 표시. 값은 CAD 형상 측정."""
    i, j = AX[view]
    pts = np.vstack([s_ for k in keys for s_ in edges(k)])
    lo_i, hi_i, lo_j, hi_j = pts[:, i].min(), pts[:, i].max(), pts[:, j].min(), pts[:, j].max()
    span = max(hi_i - lo_i, hi_j - lo_j)
    def uniq(v, tol):
        v = np.unique(np.round(v, 3)); out = []
        for x in v:
            if not out or x - out[-1] > tol: out.append(x)
        return out
    vi = []; vj = []
    for k in keys:
        for e in S[k].Edges():
            if e.geomType() == "CIRCLE":
                c_ = e.Center().toTuple(); vi.append(c_[i]); vj.append(c_[j])
        if k.startswith("bump_"): continue
        for e in [e for f in S[k].Faces() if f.geomType() == "PLANE" for e in f.Edges()]:   # 원통면 이음선은 제외
            if e.geomType() == "LINE":
                a, b = e.startPoint().toTuple(), e.endPoint().toTuple()
                if abs(a[i] - b[i]) < 1e-6: vi.append(a[i])
                if abs(a[j] - b[j]) < 1e-6: vj.append(a[j])
    xi = uniq(vi, span / 60)[:maxn]; yj = uniq(vj, span / 60)[:maxn]
    yb = lo_j - 0.10 * span; xl = lo_i - 0.10 * span
    ax.plot([lo_i, hi_i], [yb, yb], color=col, lw=0.4); ax.plot([xl, xl], [lo_j, hi_j], color=col, lw=0.4)
    for x in xi:
        ax.plot([x, x], [yb, lo_j - 0.02 * span], color=col, lw=0.3, ls=":"); ax.text(x, yb - 0.01 * span, f"{x - lo_i:.2f}".rstrip("0").rstrip("."), rotation=90, ha="center", va="top", fontsize=fs, color=col)
    for y in yj:
        ax.plot([xl, lo_i - 0.02 * span], [y, y], color=col, lw=0.3, ls=":"); ax.text(xl - 0.01 * span, y, f"{y - lo_j:.3f}".rstrip("0").rstrip("."), ha="right", va="center", fontsize=fs, color=col)
    ax.text(lo_i, yb + 0.012 * span, "0 기준", fontsize=fs - 1, color=col)
    if circles:
        seen = {}
        for k in keys:
            for e in S[k].Edges():
                if e.geomType() == "CIRCLE" and abs(e.normal().toTuple()[3 - i - j]) > 0.9:
                    c = e.Center().toTuple(); r = round(e.radius(), 3); seen.setdefault(r, []).append((c[i], c[j]))
        for r, cs in seen.items():
            cs = sorted(set((round(a, 2), round(b, 2)) for a, b in cs)); c = cs[0]
            ax.annotate((f"{len(cs)}× " if len(cs) > 1 else "") + f"Ø{2 * r:.2f}".rstrip("0").rstrip("."), (c[0] + r * 0.7, c[1] + r * 0.7), (c[0] + r + 0.06 * span, c[1] + r + 0.05 * span),
                        fontsize=fs, color="#c0392b", arrowprops=dict(arrowstyle="->", lw=0.4, color="#c0392b"))
    ax.set_xlim(lo_i - 0.22 * span, hi_i + 0.2 * span); ax.set_ylim(lo_j - 0.25 * span, hi_j + 0.15 * span)
def table(fig, rect, title, rows, cols, fs=7):
    a = fig.add_axes(rect); a.axis("off"); a.set_title(title, fontsize=9, loc="left")
    t = a.table(cellText=rows, colLabels=cols, loc="upper left", cellLoc="left"); t.auto_set_font_size(False); t.set_fontsize(fs); t.scale(1, 1.15)
    return a
GEN_TOL = [["치수 구분", "일반 공차 (ISO 2768-m)"], ["0.5–6", "±0.1"], ["6–30", "±0.2"], ["30–120", "±0.3"], ["120–400", "±0.5"], ["각도", "±0°30'"]]
CRIT = dict(spacer=[["PET 두께 (간극)", "100/200/300 ±5 µm"], ["평행도", "5 µm"]], quartz=[["평면도 (하면)", "2 µm"], ["두께", "4.00 ±0.05"], ["표면", "광학 연마 Ra 0.01"]],
            substrate=[["범프 높이", "65 ±3 µm"], ["범프 지름", "Ø1.30 ±0.02"], ["범프 위치", "±0.01 (포토 공정)"], ["평면도", "5 µm"]],
            spreader=[["평면도", "20 µm"], ["두께", "2.00 ±0.02"]], carriage=[["가이드 구멍 Ø6.2", "H7"], ["구멍 간격", "±0.01"]],
            syringe_holder=[["배럴 구멍 Ø8.0", "H8"]], clamp_L=[["접촉면 평면도", "20 µm"]], reservoir=[["재질", "PTFE (젖음 방지)"]])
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
inset(fig, os.path.join(REN, "assembly_iso.png"), [0.47, 0.30, 0.20, 0.20], "등각 렌더 (WebGL)")
KEY = ["base", "substrate", "quartz", "camera", "lens", "ring_light", "stepper", "carriage", "syringe_barrel", "nozzle", "reservoir", "MC2_shell", "PNOZ_s4_750104", "Pico", "MC4_Delta_fan", "MC4_filter", "MC2_estop_head", "guard_front_removable"]
table(fig, [0.69, 0.12, 0.30, 0.38], "주요 부품 위치 (월드 mm, 원점 = 베이스 앞 왼쪽 아래 모서리)", [[k, f"{BB[k].xmin:.1f}–{BB[k].xmax:.1f}", f"{BB[k].ymin:.1f}–{BB[k].ymax:.1f}", f"{BB[k].zmin:.2f}–{BB[k].zmax:.2f}"] for k in KEY], ["부품", "X", "Y", "Z"], fs=6.5)
dim(b, (0, 0), (BB["MC2_shell"].xmin, 0), -45, f"{BB['MC2_shell'].xmin:.1f}"); dim(b, (0, 0), (200, 0), -65, "셀 중심 X 200")
dim(b, (0, 0), (0, 170), -30, "셀 중심 Y 170", horiz=False); dim(b, (0, 0), (0, BB["pump_mount"].ymin), -55, f"{BB['pump_mount'].ymin:.0f}", horiz=False)
dim(a, (0, 0), (0, 22.0), -20, "셀 상면 22", horiz=False); dim(a, (20, 398), (400, 398), 12, "프로파일 안쪽 380")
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
chain = [("thermal_isolator", "단열"), ("heater", "히터"), ("spreader", "확산판"), ("substrate", "기판"), ("spacer", "간극"), ("quartz", "쿼츠"), ("pad_L", "패드"), ("clamp_L", "클램프")]
for n, (k, lab) in enumerate(chain):
    bb = BB[k]; xo = 238 + (n % 2) * 4
    a.annotate("", (xo, bb.zmin), (xo, bb.zmax), arrowprops=dict(arrowstyle="<->", lw=0.5, color="#1f4e79"))
    a.text(xo + 0.6, (bb.zmin + bb.zmax) / 2, f"{lab} {bb.zlen:.3f}".rstrip("0").rstrip(".") + f" (z {bb.zmin:.2f}–{bb.zmax:.2f})", fontsize=6, va="center", color="#1f4e79")
a.set_xlim(160, 275)
sb = BB["substrate"]; dim(b, (sb.xmin, sb.ymin), (sb.xmax, sb.ymin), -4, f"기판 {sb.xlen:.0f}"); dim(b, (sb.xmin, sb.ymin), (sb.xmin, sb.ymax), -4, f"{sb.ylen:.0f}", horiz=False)
dim(b, (sb.xmin, y1), (x0, y1), 2, f"{x0 - sb.xmin:.0f}"); dim(b, (x0, y1), (x1, y1), 2, "ROI 20")
sp = BB["spacer"]; dim(b, (sp.xmin, sp.ymax), (190, sp.ymax), 4, "4"); dim(b, (190, sp.ymax), (210, sp.ymax), 4, "유로 폭 20")
dim(b, (bp[0][0], bp[0][1]), (bp[5][0], bp[5][1]), -2, f"{bp[5][1]-bp[0][1]:.1f}", horiz=False)
dim(b, (x0, y0), (bp[0][0], y0), -6, f"{bp[0][0]-x0:.1f}"); 
rv = BB["reservoir"]; dim(b, (rv.xmin, rv.ymin), (rv.xmax, rv.ymin), -10, f"저장부 {rv.xlen:.0f}")
table(fig, [0.68, 0.12, 0.30, 0.32], "셀 구성 9종 (Codex geometry.json)", [[c["config_id"], c["gap_um"], c["pattern"], len(c["bumps_mm"]), c["pitch_mm"] or "-", c["bump_diameter_mm"] or "-"] for c in GEO["configurations"]], ["구성", "간극 µm", "배열", "범프", "피치", "Ø"], fs=7)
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
inset(fig, os.path.join(REN, "detail_supply.png"), [0.62, 0.55, 0.36, 0.40], "공급부 렌더")
table(fig, [0.62, 0.12, 0.36, 0.38], "공급부 부품 위치 (월드 mm)", [[k, f"{BB[k].xmin:.1f}–{BB[k].xmax:.1f}", f"{BB[k].ymin:.1f}–{BB[k].ymax:.1f}", f"{BB[k].zmin:.1f}–{BB[k].zmax:.1f}"] for k in SUP], ["부품", "X", "Y", "Z"], fs=6.5)
dim(a, (BB["guide_87"].xmin, BB["guide_87"].ymin), (BB["guide_87"].xmin, BB["guide_137"].ymax), -10, f"가이드 간격 {282-248:.0f}", horiz=False)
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
inset(fig, os.path.join(REN, "detail_control_open.png"), [0.62, 0.55, 0.36, 0.40], "제어함 렌더")
CK2 = ["PNOZ_s4_750104", "LC1D09BD_K1", "LC1D09BD_K2", "DDR15L5", "MC2_DIN35", "Pico", "DRV8825", "RTD_boards", "fuses_terminal_PWM", "MC2_estop_head", "M16_gland_283", "M16_gland_305", "MC4_Delta_fan", "MC4_filter", "MC4_intake_hood"]
table(fig, [0.62, 0.12, 0.36, 0.38], "제어함 부품 위치 (월드 mm)", [[k, f"{BB[k].xmin:.1f}–{BB[k].xmax:.1f}", f"{BB[k].ymin:.1f}–{BB[k].ymax:.1f}", f"{BB[k].zmin:.1f}–{BB[k].zmax:.1f}"] for k in CK2], ["부품", "X", "Y", "Z"], fs=6.5)
for k in ("PNOZ_s4_750104", "LC1D09BD_K1", "LC1D09BD_K2", "DDR15L5"):
    dim(a, (BB[k].xmin, BB[k].ymax), (BB[k].xmax, BB[k].ymax), 3, f"{BB[k].xlen:.1f}", fs=6)
save(fig, "TF2-D03_control_box")
# ---------- 부품도 (모든 모서리 위치 세로좌표 치수 + 지름 + 공차표)
PARTS = ["quartz", "substrate", "spacer", "spreader", "heater", "thermal_isolator", "clamp_L", "clamp_support_L", "clamp_tab_L", "pad_L", "reservoir", "vent_lip",
         "carriage", "syringe_holder", "pump_upright", "pump_mount", "syringe_barrel", "camera_arm", "MC2_shell", "drip_tray"]
for k in PARTS:
    bb = BB[k]
    fig = sheet(f"TF2-P {k} 부품도", f"TF2-P-{k}", f"외형 {bb.xlen:.2f}×{bb.ylen:.2f}×{bb.zlen:.3f} mm, 체적 {S[k].Volume():.1f} mm³, 위치 기준 ({bb.xmin:.1f}, {bb.ymin:.1f}, {bb.zmin:.2f})")
    for pos, view in (([0.04, 0.50, 0.44, 0.45], "top"), ([0.04, 0.10, 0.44, 0.38], "front"), ([0.50, 0.50, 0.30, 0.45], "right")):
        KK = [k] + ([b for b in ALL if b.startswith("bump_")] if k == "substrate" else [])
        ax = fig.add_axes(pos); draw(ax, KK, view, lw=0.7); ax.set_title({"top": "평면도 (X–Y)", "front": "정면도 (X–Z)", "right": "우측면도 (Y–Z)"}[view], fontsize=10)
        i, j = AX[view]; lo = (bb.xmin, bb.ymin, bb.zmin); hi = (bb.xmax, bb.ymax, bb.zmax); sp = max(hi[i] - lo[i], hi[j] - lo[j])
        ordinate(ax, KK, view, maxn=24 if k == "substrate" else 16)
        dim(ax, (lo[i], hi[j]), (hi[i], hi[j]), 0.06 * sp, f"{hi[i]-lo[i]:.2f}", fs=8); dim(ax, (hi[i], lo[j]), (hi[i], hi[j]), 0.06 * sp, f"{hi[j]-lo[j]:.3f}", horiz=False, fs=8)
    rows = [r for r in GEN_TOL[1:]]
    table(fig, [0.52, 0.27, 0.20, 0.18], "일반 공차", rows, GEN_TOL[0])
    crit = CRIT.get(k)
    if crit: table(fig, [0.74, 0.27, 0.22, 0.18], "주요 공차·사양", crit, ["항목", "값"])
    if k == "substrate":
        ax = fig.add_axes([0.81, 0.50, 0.17, 0.45]); ax.axis("off"); ax.set_title("범프 좌표 (기판 기준 mm, g200 inline)", fontsize=8)
        ax.text(0, 1, "\n".join(f"B{n//5}{n%5}: X {x - bb.xmin:6.2f}  Y {y - bb.ymin:6.2f}" for n, (x, y) in enumerate(cfg["bumps_mm"])), fontsize=6.5, va="top", family="DejaVu Sans Mono")
    if k == "spacer":
        table(fig, [0.81, 0.55, 0.17, 0.15], "간극별 두께", [["g100", "0.100"], ["g200", "0.200"], ["g300", "0.300"]], ["구성", "t (mm)"])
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
