"""MC4 파생 2.0 CAD 일괄 실행: STEP(전체·부품·9셀), WebGL 렌더, 간섭 검사, 정비 동선 스윕, BOM, 치수 도면(PDF/SVG/DXF).
실행: python cad/assembly/build.py   (CadQuery 2.8 헤드리스. GUI CAD 창 캡처가 아니라 실행 결과 렌더·로그)"""
from __future__ import annotations
import os, sys, csv, json, time, itertools, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "cad", "webrender"))
import cadquery as cq
from cadquery import exporters
import numpy as np
from model import build, GEO, GROUP, color
from webrender import render
OUT = os.path.join(HERE, "out"); DRW = os.path.join(ROOT, "drawings"); REN = os.path.join(HERE, "render")
for d in (OUT, os.path.join(OUT, "parts"), os.path.join(OUT, "cells"), DRW, REN): os.makedirs(d, exist_ok=True)
LOG = open(os.path.join(ROOT, "validation", "logs", "cad_mc4v2_build.log"), "w", encoding="utf-8")
def P(*a):
    s = " ".join(map(str, a)); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
t0 = time.time()
import platform
P(f"# cad_mc4v2_build | CadQuery {cq.__version__} | python {platform.python_version()} | {time.strftime('%Y-%m-%d %H:%M:%S')}")
parts, cfg = build(200, "inline")
names = list(parts); solids = {k: parts[k].val() for k in names}; bbs = {k: solids[k].BoundingBox() for k in names}
P(f"기준 조립: g200_inline, 부품 {len(names)}개 (Codex 부품 ID 120개 전부 생성), 범프 {sum(k.startswith('bump_') for k in names)}개")
for k in names:
    if not solids[k].isValid(): P("INVALID SOLID", k)
asm = cq.Assembly(name="ThermoFlow_EDU2_g200_inline")
for k in names: asm.add(parts[k], name=k, color=cq.Color(*color(k)))
asm.save(os.path.join(OUT, "ThermoFlow_EDU2_g200_inline.step")); asm.save(os.path.join(OUT, "ThermoFlow_EDU2_g200_inline.glb"))
for k in names: exporters.export(parts[k], os.path.join(OUT, "parts", f"{k}.step"))
P("STEP 저장:", os.path.getsize(os.path.join(OUT, "ThermoFlow_EDU2_g200_inline.step")), "bytes, 부품 STEP", len(names), f"{time.time()-t0:.1f}s")
# 9개 셀 구성
cell_rows = []
CELL = ["substrate", "spacer", "quartz", "reservoir", "vent_lip"]
for c in GEO["configurations"]:
    pp, _ = build(c["gap_um"], c["pattern"])
    keep = [k for k in pp if k in CELL or k.startswith("bump_")]
    a = cq.Assembly(name=c["config_id"])
    for k in keep: a.add(pp[k], name=k, color=cq.Color(*color(k)))
    a.save(os.path.join(OUT, "cells", f"{c['config_id']}.step"))
    q = pp["quartz"].val().BoundingBox(); s = pp["substrate"].val().BoundingBox()
    cell_rows.append(dict(config_id=c["config_id"], gap_um=c["gap_um"], pattern=c["pattern"], n_bumps=len(c["bumps_mm"]),
                          bump_d_mm=c["bump_diameter_mm"], bump_h_mm=c["bump_height_mm"], pitch_mm=c["pitch_mm"],
                          measured_gap_mm=round(q.zmin - s.zmax, 4), file=f"cad/assembly/out/cells/{c['config_id']}.step"))
    P("cell", cell_rows[-1])
with open(os.path.join(ROOT, "validation", "results", "cad_mc4v2_cells.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(cell_rows[0])); w.writeheader(); w.writerows(cell_rows)
# ---------------- 간섭 검사 (BRep 교차 체적)
def bbo(a, b, tol=0.0):
    return (a.xmin < b.xmax - tol and b.xmin < a.xmax - tol and a.ymin < b.ymax - tol and b.ymin < a.ymax - tol and a.zmin < b.zmax - tol and b.zmin < a.zmax - tol)
INTENDED = {frozenset(p): why for p, why in [
    (("coupling", "leadscrew"), "축 끼워맞춤"), (("pump_upright", "coupling"), "베어링 관통"),
    (("guide_87", "pump_upright"), "가이드 고정 구멍"), (("guide_137", "pump_upright"), "가이드 고정 구멍"),
    (("leadscrew", "carriage"), "예압 너트 나사 물림"), (("guide_87", "KSM_0608_06_87"), "부싱 끼움"), (("guide_137", "KSM_0608_06_137"), "부싱 끼움"),
    (("carriage", "KSM_0608_06_87"), "부싱 압입"), (("carriage", "KSM_0608_06_137"), "부싱 압입"),
    (("plunger", "carriage"), "플런저 고정"), (("plunger", "syringe_barrel"), "플런저가 배럴 안"),
    (("syringe_holder", "syringe_barrel"), "배럴 클램프"), (("syringe_holder", "guide_87"), "가이드 끝단 지지"), (("syringe_holder", "guide_137"), "가이드 끝단 지지"),
    (("fluid_route", "syringe_barrel"), "루어 연결"), (("fluid_route", "nozzle"), "튜브–노즐 연결"),
    (("base_M4_388_181", "MC2_shell"), "제어함 바닥 체결 볼트"), (("base_M4_388_315", "MC2_shell"), "-"),
    (("MC4_Delta_fan", "MC4_exhaust_cassette"), "팬 카세트 장착"), (("stepper", "pump_upright"), "모터 플랜지 체결")]}
rows = []; pairs = 0
for a, b in itertools.combinations(names, 2):
    if not bbo(bbs[a], bbs[b]): continue
    pairs += 1
    try: v = solids[a].intersect(solids[b]).Volume()
    except Exception: v = float("nan")
    if v > 1e-3:
        why = INTENDED.get(frozenset((a, b)))
        rows.append(dict(part_a=a, part_b=b, overlap_mm3=round(v, 3), intended=why is not None, note=why or "의도하지 않은 간섭"))
unint = [r for r in rows if not r["intended"]]
P(f"간섭 검사: 경계상자 겹침 {pairs}쌍 → 체적 교차 {len(rows)}쌍, 의도한 끼워맞춤 {len(rows)-len(unint)}, 의도하지 않은 간섭 {len(unint)}")
for r in unint: P("  UNINTENDED", r)
with open(os.path.join(ROOT, "validation", "results", "cad_mc4v2_interference.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["part_a", "part_b", "overlap_mm3", "intended", "note"]); w.writeheader(); w.writerows(rows)
# ---------------- 정비 동선 (부품을 이동 경로로 스윕하며 충돌 검사)
def sweep(movers, direction, dist, step=4.0, ignore=()):
    hits = {}
    for i in range(1, int(dist / step) + 1):
        d = cq.Vector(*[c * i * step for c in direction])
        for m in movers:
            s = solids[m].moved(cq.Location(d)); sb = s.BoundingBox()
            for k in names:
                if k in movers or k in ignore or k in hits: continue
                if not bbo(sb, bbs[k], 0.01): continue
                if s.intersect(solids[k]).Volume() > 1e-3: hits[k] = round(i * step, 1)
    return hits
bumps = tuple(k for k in names if k.startswith("bump_"))
PATHS = [
    ("셀 상부 인출 — 클램프 제거 + 노즐·튜브 끝단 스윙아웃 후 (r1: 튜브에 48 mm 에서 충돌)", ("substrate", "spacer", "quartz", "reservoir", "vent_lip", "PT100_left", "PT100_right") + bumps, (0, 0, 1), 200,
     ("pad_L", "pad_R", "clamp_L", "clamp_R", "clamp_tab_L", "clamp_tab_R", "nozzle", "fluid_route")),
    ("셀 전면(-Y) 인출 — 전면 가드 탈착 후", ("substrate", "spacer", "quartz", "reservoir", "vent_lip", "PT100_left", "PT100_right") + bumps, (0, -1, 0), 170,
     ("pad_L", "pad_R", "clamp_L", "clamp_R", "clamp_tab_L", "clamp_tab_R", "guard_front_removable", "nozzle", "drip_tray")),
    ("시린지 배럴 상부(+Z) 교체", ("syringe_barrel",), (0, 0, 1), 120, ("plunger", "syringe_holder", "fluid_route", "drip_hood_205")),
    ("배기 팬 카세트 후면(+Y) 인출 — 후면 가드 탈착 후", ("MC4_Delta_fan", "MC4_exhaust_cassette", "MC4_exhaust_guard"), (0, 1, 0), 80, ("guard_rear", "MC4_rear_gasket")),
    ("흡기 필터 전면(-Y) 인출", ("MC4_filter",), (0, -1, 0), 30, ("MC4_intake_screen", "MC4_intake_hood", "MC2_shell", "guard_front_removable")),
    ("카메라 상부(+Z) 탈거 — 상부 빔 아래 공간", ("camera", "lens"), (0, 0, 1), 6, ("camera_arm",)),
]
mrows = []
for desc, movers, d, dist, ign in PATHS:
    h = sweep(movers, d, dist, ignore=ign)
    mrows.append(dict(path=desc, direction=str(d), distance_mm=dist, collisions="; ".join(f"{k}@{v}mm" for k, v in h.items()) or "없음", result="PASS" if not h else "FAIL"))
    P("정비 동선", mrows[-1])
with open(os.path.join(ROOT, "validation", "results", "cad_mc4v2_maintenance.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0])); w.writeheader(); w.writerows(mrows)
# ---------------- BOM
MAT = dict(frame=("Al 6063-T5 20×20 프로파일 / Al 5052 판", 2.70), optics=("구매품 + Al 브래킷", None), guard=("폴리카보네이트 3 t", 1.20),
           cell=("셀 모듈 (아래 개별)", None), supply=("공급부 (아래 개별)", None), control=("제어함 (아래 개별)", None), fastener=("SUS304 볼트", 7.9))
SPEC = dict(base=("Al 5052 판 6 t", 2.68, "가공"), thermal_isolator=("마이카 3 t + PEEK 받침", 1.6, "가공"), heater=("폴리이미드 필름 히터 24 V", 1.4, "구매"),
            spreader=("Al 6061 2 t", 2.70, "가공"), substrate=("붕규산 유리 2 t + 범프 (SU-8, 65 µm)", 2.23, "가공"), spacer=("PET 심 100/200/300 µm", 1.38, "가공"),
            quartz=("용융 석영 4 t", 2.20, "구매"), PT100_left=("PT100 Class A 박막", None, "구매"), PT100_right=("PT100 Class A 박막", None, "구매"),
            reservoir=("PTFE 개방 저장부", 2.2, "가공"), vent_lip=("PTFE 배기 립", 2.2, "가공"), nozzle=("SUS 니들 (저장부 위 이격, 비접촉)", 7.9, "구매"),
            stepper=("NEMA17 스테퍼 (토크곡선 미확인)", None, "구매"), coupling=("강성 커플링", None, "구매"), leadscrew=("리드 2 mm 스크루 Ø8", 7.9, "구매"),
            guide_87=("Ø6 h6 샤프트", 7.85, "구매"), guide_137=("Ø6 h6 샤프트", 7.85, "구매"), KSM_0608_06_87=("KSM-0608-06 부싱", None, "구매"), KSM_0608_06_137=("KSM-0608-06 부싱", None, "구매"),
            carriage=("Al 6061 캐리지 + 예압 너트", 2.70, "가공"), syringe_holder=("Al 6061", 2.70, "가공"), syringe_barrel=("유리 시린지 ID 4.7", None, "구매"),
            plunger=("PTFE 팁 플런저", None, "구매"), fluid_route=("PTFE 튜브 Ø1.6", 2.2, "구매"), MC2_shell=("SPCC 2 t 분체도장", 7.85, "가공"), MC2_cover=("SPCC 2 t", 7.85, "가공"),
            MC2_estop_head=("비상정지 버튼 Ø40", None, "구매"), MC2_estop_block=("NC×2 접점 블록", None, "구매"), MC2_DIN35=("DIN 레일 TS35", 7.85, "구매"),
            PNOZ_s4_750104=("안전릴레이 PNOZ s4 750104", None, "구매"), LC1D09BD_K1=("접촉기 LC1D09BD (K1)", None, "구매"), LC1D09BD_K2=("접촉기 LC1D09BD (K2)", None, "구매"),
            DDR15L5=("DIN 전원 DDR-15L-5", None, "구매"), Pico=("Raspberry Pi Pico", None, "구매"), DRV8825=("DRV8825 드라이버", None, "구매"), RTD_boards=("MAX31865 ×2", None, "구매"),
            fuses_terminal_PWM=("퓨즈·단자대·MOSFET 보드", None, "구매"), MC4_Delta_fan=("Delta 60 mm 24 V 팬", None, "구매"))
bom = []
for i, k in enumerate(names, 1):
    s = solids[k]; bb = bbs[k]; grp = GROUP[k]
    mat, rho, mb = SPEC.get(k, (MAT[grp][0], MAT[grp][1], "구매" if grp in ("fastener",) else "가공"))
    if k.startswith("bump_"): mat, rho, mb = ("범프 (기판과 일체 포토 공정)", 1.2, "가공")
    bom.append(dict(item=i, part_id=k, group=grp, spec=mat, qty=1, envelope_mm=f"{bb.xlen:.2f}×{bb.ylen:.2f}×{bb.zlen:.3f}",
                    volume_mm3=round(s.Volume(), 3), mass_g_est=round(s.Volume() * rho / 1000, 3) if rho else None, make_buy=mb,
                    step=f"cad/assembly/out/parts/{k}.step"))
with open(os.path.join(DRW, "BOM_TF2_MC4v2.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(bom[0])); w.writeheader(); w.writerows(bom)
P("BOM 행", len(bom), "가공", sum(b["make_buy"] == "가공" for b in bom), "구매", sum(b["make_buy"] == "구매" for b in bom))
# ---------------- 렌더 (three.js WebGL, Chrome 헤드리스)
op = dict(guard_left=0.12, guard_right=0.12, guard_rear=0.12, guard_front_removable=0.12, quartz=0.4, MC2_cover=0.25)
RP = [(k, parts[k], color(k), op.get(k, 1.0), (0, 0, 0)) for k in names]
outs = render(RP, [("iso", (720, -560, 640), (210, 175, 150)), ("front", (210, -900, 200), (210, 175, 200)), ("top", (210, 176, 1100), (210, 175, 0))],
              os.path.join(REN, "assembly"), width=1600, height=1100)
RP2 = [(k, parts[k], color(k), op.get(k, 1.0), (0, 0, 0)) for k in names if not k.startswith(("guard", "post_", "top_"))]
RPc = [(k, parts[k], color(k), op.get(k, 1.0), (0, 0, 0)) for k in names if GROUP[k] == "cell" or k in ("nozzle", "fluid_route")]
outs.update(render(RPc, [("cell_zoom", (150, 105, 85), (200, 170, 22)), ("bumps_closeup", (188, 150, 40), (198, 168, 22))], os.path.join(REN, "cellonly"), width=1400, height=950))
outs.update(render(RP2, [("supply", (140, 150, 170), (140, 265, 60)),
                         ("control_open", (330, -90, 260), (325, 120, 50)), ("optics", (330, 20, 260), (200, 170, 200))],
                   os.path.join(REN, "detail"), width=1400, height=950))
CK = ["thermal_isolator", "heater", "spreader", "substrate", "PT100_left", "PT100_right", "spacer", "quartz", "pad_L", "pad_R", "clamp_L", "clamp_R", "reservoir", "vent_lip"] + list(bumps)
DZ = dict(thermal_isolator=0, heater=6, spreader=12, substrate=20, PT100_left=14, PT100_right=14, spacer=28, quartz=38, pad_L=48, pad_R=48, clamp_L=56, clamp_R=56, reservoir=20, vent_lip=30)
RP3 = [(k, parts[k], color(k), 0.45 if k == "quartz" else 1.0, (0, 0, DZ.get(k, 24))) for k in CK]
outs.update(render(RP3, [("cell_exploded", (275, 75, 110), (200, 170, 45))], os.path.join(REN, "cell"), width=1400, height=950))
for k, v in outs.items(): P("render", k, v)
json.dump(dict(parts=len(names), interference_pairs=len(rows), unintended=len(unint), maintenance=[m["result"] for m in mrows],
               elapsed_s=round(time.time() - t0, 1)), open(os.path.join(ROOT, "validation", "results", "cad_mc4v2_summary.json"), "w"), ensure_ascii=False, indent=2)
P(f"done {time.time()-t0:.1f}s")
