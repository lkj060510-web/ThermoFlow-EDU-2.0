"""CAD 산출물 일괄 생성: STEP(전체/부품/9종 셀), GLB(웹 3D), 간섭·정비동선 검사, BOM, 도면(SVG/PDF/DXF).
실행: python cad/build_all.py"""
from __future__ import annotations
import os, sys, json, csv, itertools, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import cadquery as cq
from cadquery import exporters
from thermoflow_cad import build, assembly, PARAMS, cell_stack, COLORS
from thermoflow.geometry import CellGeometry, standard_cells
import ezdxf
import cairosvg

OUT = os.path.join(HERE, "out"); DRW = os.path.join(ROOT, "drawings")
os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(OUT, "parts"), exist_ok=True)
os.makedirs(os.path.join(OUT, "cells"), exist_ok=True); os.makedirs(DRW, exist_ok=True)
log = open(os.path.join(ROOT, "logs", "cad_build.log"), "w")
def P(*a):
    s = " ".join(map(str, a)); print(s, flush=True); log.write(s + "\n"); log.flush()

t0 = time.time()
geom = CellGeometry()   # 기준: 200 µm inline d0.8 p2.0
parts, ztop = build(geom)
asm = assembly(parts)
asm.export(os.path.join(OUT, "ThermoFlow2_assembly.step"))
asm.export(os.path.join(OUT, "ThermoFlow2_assembly.glb"))
for k, w in parts.items():
    exporters.export(w, os.path.join(OUT, "parts", f"{k}.step"))
P("assembly + parts exported", len(parts), f"{time.time()-t0:.1f}s")

# 9종 셀 카세트 STEP + 웹용 GLB
cell_rows = []
for g in standard_cells():
    cs, zt = cell_stack(PARAMS, g)
    keep = {k: v for k, v in cs.items() if k in ("glass_bottom", "spacer_L", "spacer_R", "bump_array", "quartz_top", "open_reservoir")}
    a = cq.Assembly(name=g.label())
    for k, v in keep.items():
        a.add(v, name=k, color=cq.Color(*COLORS.get(k, (0.6, 0.6, 0.6))))
    a.export(os.path.join(OUT, "cells", f"cell_{g.label()}.step"))
    cell_rows.append(dict(cell=g.label(), gap_um=g.gap_um, array=g.array, bump_d_mm=g.bump_d_mm if g.array != "plain" else None,
                          pitch_mm=g.pitch_mm if g.array != "plain" else None, n_bumps=len(g.bump_centers()),
                          solid_fraction=round(g.solid_fraction(), 4), file=f"cells/cell_{g.label()}.step"))
with open(os.path.join(OUT, "cells", "cell_catalog.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(cell_rows[0])); w.writeheader(); w.writerows(cell_rows)
P("9 cells exported")

# ---------------------------------------------------------- 간섭 검사
# 의도된 접촉(적층/체결) 쌍은 면 접촉이므로 부피 교차 0 이어야 정상. 부피 교차 > 1e-3 mm^3 → 간섭.
names = list(parts)
solids = {k: parts[k].val() for k in names}
bbs = {k: solids[k].BoundingBox() for k in names}
def bb_overlap(a, b, tol=0.0):
    return (a.xmin < b.xmax - tol and b.xmin < a.xmax - tol and a.ymin < b.ymax - tol and b.ymin < a.ymax - tol
            and a.zmin < b.zmax - tol and b.zmin < a.zmax - tol)
INTENDED = {frozenset(p) for p in [("lead_screw_TR8x2", "carriage_preload_nut"), ("lead_screw_TR8x2", "end_block_motor"),
            ("guide_rod_A", "carriage_preload_nut"), ("guide_rod_B", "carriage_preload_nut"),
            ("guide_rod_A", "end_block_motor"), ("guide_rod_B", "end_block_motor"), ("guide_rod_A", "end_block_syringe"),
            ("guide_rod_B", "end_block_syringe"), ("lead_screw_TR8x2", "coupling_rigid"), ("coupling_rigid", "end_block_motor"),
            ("plunger_rod", "syringe_barrel"), ("needle_tube_v", "open_reservoir"), ("needle_tube_h", "needle_tube_v"), ("tube_riser", "needle_tube_h"), ("tube_riser", "pressure_sensor"), ("syringe_barrel", "pressure_sensor"), ("syringe_barrel", "end_block_syringe"),
            ("fan_cassette_60mm", "control_box"), ("camera_mast", "camera_arm"), ("al_spreader", "heater_pad")]}
rows = []
checked = 0
for a, b in itertools.combinations(names, 2):
    if not bb_overlap(bbs[a], bbs[b]):
        continue
    checked += 1
    try:
        v = solids[a].intersect(solids[b]).Volume()
    except Exception as e:
        v = float("nan")
    if v > 1e-3:
        rows.append(dict(part_a=a, part_b=b, overlap_mm3=round(v, 4), intended=frozenset((a, b)) in INTENDED))
P("interference: bbox-overlap pairs", checked, "volume overlaps", len(rows), "unintended", sum(not r["intended"] for r in rows))
with open(os.path.join(ROOT, "results", "cad_interference.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["part_a", "part_b", "overlap_mm3", "intended"]); w.writeheader(); w.writerows(rows)

# ---------------------------------------------------------- 정비 동선 검사 (스윕 체적)
def sweep_check(part, direction, dist, step=5.0, ignore=()):
    hits = {}
    s0 = solids[part]
    n = int(dist / step)
    for i in range(1, n + 1):
        d = cq.Vector(*[c * i * step for c in direction])
        s = s0.moved(cq.Location(d))
        sb = s.BoundingBox()
        for k in names:
            if k == part or k in ignore: continue
            if not bb_overlap(sb, bbs[k], 0.01): continue
            v = s.intersect(solids[k]).Volume()
            if v > 1e-3:
                hits.setdefault(k, round(i * step, 1))
    return hits
cell_parts = ("quartz_top", "glass_bottom", "bump_array", "spacer_L", "spacer_R", "clamp_front", "clamp_back")
paths = [
    ("셀(쿼츠 상판) 수직 인출", "quartz_top", (0, 0, 1), 40, cell_parts),
    
    ("셀 카세트(적층 포함) 전면(-Y) 인출", "cassette_tray", (0, -1, 0), 160, cell_parts + ("mica_insulator", "heater_pad", "al_spreader", "open_reservoir", "needle_tube_v")),
    ("팬 카세트 후면(+Y) 인출", "fan_cassette_60mm", (0, 1, 0), 40, ("control_box",)),
    ("시린지 상부(+Z) 교체 (U-슬롯)", "syringe_barrel", (0, 0, 1), 80, ("plunger_rod", "pressure_sensor", "tube_riser")),
    ("카메라 상부(+Z) 탈거", "camera_body", (0, 0, 1), 60, ("camera_lens", "camera_arm")),
]
mrows = []
for desc, part, d, dist, ign in paths:
    h = sweep_check(part, d, dist, ignore=ign)
    mrows.append(dict(path=desc, part=part, direction=str(d), distance_mm=dist, collisions=";".join(f"{k}@{v}mm" for k, v in h.items()) or "없음",
                      result="PASS" if not h else "FAIL"))
    P("maint", mrows[-1])
with open(os.path.join(ROOT, "results", "cad_maintenance_paths.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0])); w.writeheader(); w.writerows(mrows)

# ---------------------------------------------------------- BOM
MAT = {"frame": ("Al 6063-T5 20×20 프로파일", 2.70), "base": ("Al 5052 판 6t", 2.68), "stage": ("Al 6061-T6", 2.70),
       "mica_insulator": ("마이카 판", 2.8), "heater_pad": ("폴리이미드 필름 히터 24 V 30 W", 1.4), "al_spreader": ("Al 6061 2t", 2.70),
       "glass_bottom": ("붕규산 유리", 2.23), "quartz_top": ("용융 석영", 2.20), "bump_array": ("SU-8/Cu 기둥 (포토 공정)", 1.2),
       "spacer_L": ("PET 심 (100/200/300 µm)", 1.38), "spacer_R": ("PET 심", 1.38), "open_reservoir": ("PTFE", 2.2),
       "clamp_front": ("Al 6061 흑색 아노다이징", 2.70), "clamp_back": ("Al 6061 흑색 아노다이징", 2.70),
       "cassette_tray": ("POM", 1.41), "camera_lens": ("M12 렌즈 (구매품)", None), "camera_body": ("USB3 산업용 카메라 (구매품)", None),
       "ring_light": ("LED 링 조명 Ø64 (구매품)", None), "camera_mast": ("Al 프로파일", 2.70), "camera_arm": ("Al 6061", 2.70),
       "nema17_motor": ("NEMA17 1.8° 0.4 N·m (구매품)", None), "coupling_rigid": ("강성 커플링 5→8 mm (구매품)", None),
       "lead_screw_TR8x2": ("TR8×2 리드스크루 SUS303", 7.9), "guide_rod_A": ("Ø8 h6 SUJ2 샤프트", 7.85), "guide_rod_B": ("Ø8 h6 SUJ2 샤프트", 7.85),
       "carriage_preload_nut": ("예압 안티백래시 너트 + Al 캐리지", 2.70), "syringe_barrel": ("유리 시린지 1 mL ID 4.7 (구매품)", None),
       "plunger_rod": ("PTFE 팁 플런저 (구매품)", None), "pressure_sensor": ("인라인 압력센서 0–100 kPa (구매품)", None),
       "needle_tube_h": ("PTFE 튜브 Ø1.6", 2.2), "tube_riser": ("PTFE 튜브 Ø1.6", 2.2), "needle_tube_v": ("SUS 니들 22G", 7.9), "pump_baseplate": ("Al 6061 6t", 2.70),
       "end_block_motor": ("Al 6061", 2.70), "end_block_syringe": ("Al 6061", 2.70), "control_box": ("SPCC 1.6t 분체도장", 7.85),
       "fan_cassette_60mm": ("60 mm 24 V 팬 + 카세트 (구매품)", None), "din_rail": ("DIN 레일 TS35", 7.85),
       "controller_pcb": ("제어 PCB (KiCad Rev E2.0)", 1.85), "psu_24V": ("24 V 60 W SMPS (구매품)", None),
       "safety_relay": ("감시형 리셋 안전릴레이 (PNOZ s4 급, 구매품)", None), "estop_button": ("비상정지 버튼 Ø40 NC×2 (구매품)", None),
       "lid_interlock_sw": ("커버 인터록 스위치 (구매품)", None)}
bom = []
for i, k in enumerate(names, 1):
    s = solids[k]; bb = bbs[k]
    mat, rho = MAT.get(k, ("-", None))
    mass = round(s.Volume() * rho / 1000, 2) if rho else None
    bom.append(dict(item=i, part_id=f"TF2-{i:03d}", name=k, material_or_spec=mat, qty=1,
                    envelope_mm=f"{bb.xlen:.1f}×{bb.ylen:.1f}×{bb.zlen:.2f}", volume_mm3=round(s.Volume(), 2),
                    mass_g_est=mass, make_buy="구매" if "구매품" in mat else "가공", step_file=f"cad/out/parts/{k}.step"))
bom.append(dict(item=len(bom) + 1, part_id="TF2-H01", name="M3×8 볼트 (클램프)", material_or_spec="SUS304", qty=4, envelope_mm="-",
                volume_mm3=None, mass_g_est=None, make_buy="구매", step_file="-"))
with open(os.path.join(ROOT, "drawings", "BOM_ThermoFlow2.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(bom[0])); w.writeheader(); w.writerows(bom)
P("BOM rows", len(bom))

# ---------------------------------------------------------- 도면 (SVG 은선 투영 → PDF) + DXF
def svg_of(shape, d, w=900, h=600, hidden=True):
    # getSVG 는 화면 수직축이 뒤집혀 나오므로, 측면/등각 투영은 XY 평면 대칭 후 투영하여 Z 를 위로 맞춘다
    O = cq.Vector(0, 0, 0)
    if tuple(d) == (0, -1, 0):        # 정면도: X 수평, Z 수직 (Rx −90° 후 상면 투영)
        shape = shape.rotate(O, cq.Vector(1, 0, 0), -90); d = (0, 0, 1)
    elif tuple(d) == (1, 0, 0):       # 우측면도: Y 수평, Z 수직
        shape = shape.rotate(O, cq.Vector(0, 0, 1), -90).rotate(O, cq.Vector(1, 0, 0), -90); d = (0, 0, 1)
    elif abs(d[2]) < 0.99 * (d[0] ** 2 + d[1] ** 2 + d[2] ** 2) ** 0.5:
        # 등각도: (+X, −Y, +Z) 방향에서 본 정투영 — 회전만 사용(대칭 금지: 거울상 방지)
        shape = shape.rotate(O, cq.Vector(0, 0, 1), 45).rotate(O, cq.Vector(1, 0, 0), -54.7356); d = (0, 0, 1)
    return exporters.getSVG(shape, opts=dict(width=w, height=h, marginLeft=30, marginTop=30, projectionDir=d,
                                             showAxes=False, showHidden=hidden, strokeWidth=0.4, hiddenColor=(150, 150, 150)))
def sheet(title, views, fname, notes=""):
    """views: [(label, svgstring)] 2×2 배치 + 표제란"""
    W, H = 1684, 1190   # A3 landscape px
    import re
    body = []
    pos = [(20, 60), (852, 60), (20, 610), (852, 610)]
    for (lab, svg), (x, y) in zip(views, pos):
        inner = re.sub(r"<\?xml[^>]*>", "", svg)
        inner = re.sub(r"<svg", f'<svg x="{x}" y="{y}"', inner, count=1)
        body.append(inner)
        body.append(f'<text x="{x+10}" y="{y+18}" font-family="NanumGothic" font-size="20" fill="#003366">{lab}</text>')
    tb = (f'<rect x="1100" y="1090" width="570" height="90" fill="white" stroke="black"/>'
          f'<text x="1110" y="1118" font-family="NanumGothic" font-size="20">{title}</text>'
          f'<text x="1110" y="1146" font-family="NanumGothic" font-size="14">ThermoFlow-EDU 2.0 | 단위 mm | 3각법 | Rev 2.0 REVIEW</text>'
          f'<text x="1110" y="1168" font-family="NanumGothic" font-size="12">{notes}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
           f'<rect width="{W}" height="{H}" fill="white"/><rect x="10" y="10" width="{W-20}" height="{H-20}" fill="none" stroke="black" stroke-width="2"/>'
           + "".join(body) + tb + "</svg>")
    open(os.path.join(DRW, fname + ".svg"), "w").write(svg)
    cairosvg.svg2pdf(bytestring=svg.encode(), write_to=os.path.join(DRW, fname + ".pdf"))

full = cq.Compound.makeCompound([solids[k] for k in names])
sheet("TF2-A00 전체 조립도 (General assembly)", [("정면도 (Front, -Y)", svg_of(full, (0, -1, 0), hidden=False)),
      ("평면도 (Top, +Z)", svg_of(full, (0, 0, 1), hidden=False)), ("우측면도 (Right, +X)", svg_of(full, (1, 0, 0), hidden=False)),
      ("등각도 (Iso)", svg_of(full, (1, -1, 0.8), hidden=False))], "TF2-A00_general_assembly",
      f"외형 {PARAMS['frame_W']:.0f}×{PARAMS['frame_D']:.0f}×{PARAMS['frame_H']:.0f} mm, 부품 {len(names)}종")
# 분해 조립도: 셀 모듈 적층을 Z 방향으로 분해
stack = ["stage", "cassette_tray", "mica_insulator", "heater_pad", "al_spreader", "glass_bottom", "spacer_L", "spacer_R", "bump_array", "quartz_top", "clamp_front", "clamp_back"]
expl = []
for i, k in enumerate(stack):
    expl.append(solids[k].moved(cq.Location(cq.Vector(0, 0, i * 12.0))))
ex = cq.Compound.makeCompound(expl)
cell_only = cq.Compound.makeCompound([solids[k] for k in stack])
sheet("TF2-A01 셀 모듈 분해 조립도 (Exploded)", [("분해 등각도", svg_of(ex, (1, -1, 0.6), hidden=False)),
      ("분해 정면도", svg_of(ex, (0, -1, 0), hidden=False)), ("조립 상태 단면 방향 정면도", svg_of(cell_only, (0, -1, 0))),
      ("조립 상태 등각도", svg_of(cell_only, (1, -1, 0.8), hidden=False))], "TF2-A01_cell_exploded",
      "조립 순서: 스테이지→마이카→히터→Al 확산판→유리→스페이서/범프→쿼츠→클램프(M3×4, 0.6 N·m)")
pump_parts = ["pump_baseplate", "nema17_motor", "coupling_rigid", "lead_screw_TR8x2", "guide_rod_A", "guide_rod_B", "end_block_motor",
              "end_block_syringe", "carriage_preload_nut", "syringe_barrel", "plunger_rod", "pressure_sensor"]
pc = cq.Compound.makeCompound([solids[k] for k in pump_parts])
sheet("TF2-A02 정밀 공급부 조립도", [("정면도", svg_of(pc, (0, -1, 0))), ("평면도", svg_of(pc, (0, 0, 1))),
      ("측면도", svg_of(pc, (1, 0, 0))), ("등각도", svg_of(pc, (1, -1, 0.7), hidden=False))], "TF2-A02_supply_unit",
      "TR8×2 리드, 1/16 마이크로스텝 = 0.000625 mm/µstep = 0.0108 µL/µstep")
for k in ("quartz_top", "glass_bottom", "al_spreader", "clamp_front", "cassette_tray", "carriage_preload_nut", "open_reservoir", "bump_array"):
    s = solids[k]
    sheet(f"TF2-P {k} 부품도", [("정면도", svg_of(s, (0, -1, 0))), ("평면도", svg_of(s, (0, 0, 1))),
          ("측면도", svg_of(s, (1, 0, 0))), ("등각도", svg_of(s, (1, -1, 0.7), hidden=False))], f"TF2-P_{k}",
          f"재질: {MAT[k][0]} | 외형 {bbs[k].xlen:.2f}×{bbs[k].ylen:.2f}×{bbs[k].zlen:.3f}")
# DXF: 부품 상면 단면 외형 + 치수
def dxf_part(k, z_rel=0.5):
    s = parts[k]; bb = bbs[k]
    z = bb.zmin + bb.zlen * z_rel
    sec = s.section(z - bb.zmin - bb.zlen / 2) if False else cq.Workplane("XY").add(s.val()).section(cq.Vector(0, 0, z)) if False else None
    doc = ezdxf.new(setup=True); msp = doc.modelspace()
    doc.layers.add("OUTLINE", color=7); doc.layers.add("DIM", color=1); doc.layers.add("HIDDEN", color=8)
    plane = cq.Face.makePlane(None, None, basePnt=cq.Vector(0, 0, z), dir=cq.Vector(0, 0, 1))
    cut = solids[k].intersect(cq.Solid.makeBox(2000, 2000, 1e-3, cq.Vector(-1000, -1000, z)))
    for e in cut.Edges():
        pts = [e.positionAt(t) for t in [i / 24 for i in range(25)]] if e.geomType() != "LINE" else [e.startPoint(), e.endPoint()]
        if abs(pts[0].z - z) > 1e-2 and abs(pts[0].z - z - 1e-3) > 1e-2: continue
        msp.add_lwpolyline([(p.x - bb.xmin, p.y - bb.ymin) for p in pts], dxfattribs={"layer": "OUTLINE"})
    d = msp.add_linear_dim(base=(0, -5), p1=(0, 0), p2=(bb.xlen, 0), dimstyle="EZDXF", dxfattribs={"layer": "DIM"}); d.render()
    d = msp.add_linear_dim(base=(-5, 0), p1=(0, 0), p2=(0, bb.ylen), angle=90, dimstyle="EZDXF", dxfattribs={"layer": "DIM"}); d.render()
    msp.add_text(f"{k} | t={bb.zlen:.3f} mm | {MAT[k][0]}", height=1.5, dxfattribs={"layer": "DIM"}).set_placement((0, bb.ylen + 4))
    doc.saveas(os.path.join(DRW, f"TF2-P_{k}.dxf"))
for k in ("quartz_top", "glass_bottom", "al_spreader", "clamp_front", "cassette_tray", "mica_insulator", "heater_pad", "spacer_L", "bump_array", "open_reservoir"):
    dxf_part(k)
# 9종 셀 범프 패턴 DXF (가공용 좌표)
for g in standard_cells():
    doc = ezdxf.new(); msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (g.L_mm, 0), (g.L_mm, g.W_mm), (0, g.W_mm)], close=True)
    for x, y in g.bump_centers():
        msp.add_circle((x, y), g.bump_d_mm / 2)
    msp.add_text(f"{g.label()} gap {g.gap_um:.0f} um, N={len(g.bump_centers())}", height=0.8).set_placement((0, g.W_mm + 1.5))
    doc.saveas(os.path.join(DRW, f"TF2-C_{g.label()}_bump_pattern.dxf"))
P("drawings done", f"{time.time()-t0:.1f}s")
json.dump(dict(parts=len(names), ztop=ztop, params=PARAMS, interference_unintended=sum(not r["intended"] for r in rows),
               maintenance=[m["result"] for m in mrows]), open(os.path.join(ROOT, "results", "cad_summary.json"), "w"), ensure_ascii=False, indent=2)
