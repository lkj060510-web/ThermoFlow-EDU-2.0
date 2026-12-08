"""CadQuery 2.8 (헤드리스) 로 Codex MC4 파생 셀 기하(geometry.json)에서 셀 모듈을 만들고 STEP 저장 + 음영 렌더 PNG.
GUI CAD 창이 아니라 스크립트 실행 결과를 렌더링한 그림이다. 실행: python cad/render_cell.py g200_staggered"""
import sys, json, time, os
import numpy as np
import cadquery as cq
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "NanumGothic"; plt.rcParams["axes.unicode_minus"] = False
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cad", "cell_render"); os.makedirs(OUT, exist_ok=True)
cid = sys.argv[1] if len(sys.argv) > 1 else "g200_staggered"
t0 = time.time()
geo = json.load(open(os.path.join(ROOT, "docs/interfaces/handoff/codex_phase3_v1/geometry.json")))
c = next(x for x in geo["configurations"] if x["config_id"] == cid)
X0, Y0, X1, Y1 = c["roi_mm"]; ox, oy, oz = c["world_origin_mm"]
gap = c["gap_um"] / 1000.0
print(f"[CadQuery {cq.__version__}] config={cid} gap={c['gap_um']} um pattern={c['pattern']} bumps={len(c['bumps_mm'])}")
# 셀 국부 좌표 (원점 = 주입 모서리 중앙, +Y 유동)
sub = cq.Workplane("XY").box(30, 30, 2.0, centered=(True, False, False)).translate((0, -5, -2.0))
spL = cq.Workplane("XY").box(3, 30, gap, centered=(True, False, False)).translate((-11.5, -5, 0))
spR = cq.Workplane("XY").box(3, 30, gap, centered=(True, False, False)).translate((11.5, -5, 0))
qz = cq.Workplane("XY").box(26, 26, 4.0, centered=(True, False, False)).translate((0, -3, gap))
bumps = None
for bx, by in c["bumps_mm"]:
    b = cq.Workplane("XY").circle(c["bump_diameter_mm"] / 2).extrude(c["bump_height_mm"]).translate((bx - ox, by - oy, 0))
    bumps = b if bumps is None else bumps.union(b)
parts = dict(substrate=(sub, (0.55, 0.55, 0.6)), spacer_L=(spL, (0.9, 0.6, 0.2)), spacer_R=(spR, (0.9, 0.6, 0.2)),
             quartz=(qz, (0.6, 0.8, 1.0)))
if bumps is not None: parts["bumps"] = (bumps, (0.85, 0.75, 0.3))
asm = cq.Assembly()
for k, (w, col) in parts.items(): asm.add(w, name=k, color=cq.Color(*col))
step = os.path.join(OUT, f"{cid}.step"); asm.save(step)
print(f"STEP saved: {step} ({os.path.getsize(step)} bytes)")
for k, (w, _) in parts.items():
    bb = w.val().BoundingBox(); print(f"  {k:10s} solids={len(w.solids().vals())} bbox X[{bb.xmin:.2f},{bb.xmax:.2f}] Y[{bb.ymin:.2f},{bb.ymax:.2f}] Z[{bb.zmin:.3f},{bb.zmax:.3f}] vol={w.val().Volume():.3f} mm3")
# 렌더: CadQuery 테셀레이션 → three.js WebGL (Chrome 헤드리스)
sys.path.insert(0, os.path.join(ROOT, "cad", "webrender")); from webrender import render
dz = dict(substrate=-5, spacer_L=0, spacer_R=0, bumps=0, quartz=7)
op = dict(quartz=0.35)
P0 = [(k, w, col, op.get(k, 1.0), (0, 0, 0)) for k, (w, col) in parts.items()]
P1 = [(k, w, col, op.get(k, 1.0), (0, 0, dz[k])) for k, (w, col) in parts.items()]
outs = render(P0, [("assembled", (-38, -30, 30), (0, 10, 0)), ("top_bumps", (0, 9, 40), (0, 9, 0)), ("closeup_bumps", (-9, -4, 4), (-2, 6, 0))],
              os.path.join(OUT, cid))
outs.update(render(P1, [("exploded", (-42, -34, 30), (0, 10, 0))], os.path.join(OUT, cid)))
for k, v in outs.items(): print(f"render saved: {v}")
print(f"elapsed {time.time()-t0:.1f} s")
