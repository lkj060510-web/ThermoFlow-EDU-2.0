"""ThermoFlow-EDU 2.0 파라메트릭 3D CAD (CadQuery 2.8 / OCCT 7.9).

편집 가능한 설계 원본: 이 파일의 PARAMS 를 수정 후 재실행하면 STEP/GLB/도면/BOM 이 재생성된다.
좌표계: X = 장비 폭(좌→우), Y = 깊이(앞→뒤), Z = 높이. 단위 mm.
중간고사 MC4 외형(420×350×418 mm)과 셀 사양(쿼츠 상판 28×26×4, 유리 하판 40×36×2, 간극 100/200/300 µm,
마이카 3 mm)을 유지하고, 2.0 에서 다음을 추가/변경했다:
  - 교체형 범프 배열 셀 카세트 (Plain/Inline/Staggered × 3간극 = 9종, 유동 솔버와 동일 파라미터)
  - Al 열확산판(2 mm) + 이중 PT100 (셀 중앙·가장자리) — 온도 균일도 개선
  - 직결 커플링 + 예압 너트 + 인라인 압력센서 (저유량 정밀 공급)
  - 제어함 후면 팬 카세트 + 하부 흡기, 커버 인터록 스위치, E-stop
"""
from __future__ import annotations
import os, sys, json, math
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from thermoflow.geometry import CellGeometry

PARAMS = dict(
    frame_W=420.0, frame_D=350.0, frame_H=418.0, profile=20.0, base_t=6.0,
    cell_x=150.0, cell_y=150.0,            # 셀 모듈 중심 (베이스 상면 기준)
    stage_h=60.0,                          # 셀 스테이지 높이
    spreader_t=2.0, mica_t=3.0, heater_t=0.3,
    glass=(40.0, 36.0, 2.0), quartz=(28.0, 26.0, 4.0),
    cam_z=150.0,                           # 셀 상면 위 카메라 렌즈 하단 높이 (관찰 거리)
    pump_x=185.0, pump_y=215.0,           # r2: 펌프를 셀 후방 좌측으로 이동 (카세트 전면 인출 경로 확보)
    box=(160.0, 120.0, 95.0), box_x=240.0, box_y=210.0,   # r2: 프레임 내부로 이동
)

def _bar(l, w, h):
    return cq.Workplane("XY").box(l, w, h, centered=(False, False, False))

def frame(p):
    s = p["profile"]; W, D, H = p["frame_W"], p["frame_D"], p["frame_H"]
    parts = []
    for x in (0, W - s):
        for y in (0, D - s):
            parts.append(_bar(s, s, H - p["base_t"]).translate((x, y, p["base_t"])))
    for z in (p["base_t"], H - s):
        parts += [_bar(W - 2 * s, s, s).translate((s, 0, z)), _bar(W - 2 * s, s, s).translate((s, D - s, z)),
                  _bar(s, D - 2 * s, s).translate((0, s, z)), _bar(s, D - 2 * s, s).translate((W - s, s, z))]
    w = parts[0]
    for q in parts[1:]:
        w = w.union(q)
    return w

def base(p):
    return _bar(p["frame_W"], p["frame_D"], p["base_t"])

def cell_stack(p, geom: CellGeometry):
    """셀 모듈: 스테이지 → 마이카 → 히터 → Al 확산판 → 유리 하판 → (범프) → 쿼츠 상판 + 클램프."""
    cx, cy = p["cell_x"], p["cell_y"]
    z = p["base_t"]
    out = {}
    # r2: 스테이지(고정) 위에 POM 카세트 트레이(인출식)를 얹고, 트레이 포켓(50×50×8)에 셀 적층을 수용
    out["stage"] = cq.Workplane("XY").box(70, 70, p["stage_h"] - 12, centered=(True, True, False)).translate((cx, cy, z))
    z += p["stage_h"] - 12
    out["cassette_tray"] = (cq.Workplane("XY").box(64, 70, 12, centered=(True, True, False)).translate((cx, cy, z))
                            .faces(">Z").workplane(centerOption="CenterOfBoundBox").rect(50, 50).cutBlind(-8))
    z += 4
    out["mica_insulator"] = cq.Workplane("XY").box(50, 50, p["mica_t"], centered=(True, True, False)).translate((cx, cy, z))
    z += p["mica_t"]
    out["heater_pad"] = cq.Workplane("XY").box(44, 40, p["heater_t"], centered=(True, True, False)).translate((cx, cy, z))
    z += p["heater_t"]
    out["al_spreader"] = cq.Workplane("XY").box(46, 42, p["spreader_t"], centered=(True, True, False)).translate((cx, cy, z)) \
        .faces(">Z").workplane(centerOption="CenterOfBoundBox").center(0, 15).hole(2.2, 1.5)   # PT100 홈
    z += p["spreader_t"]
    gx, gy, gt = p["glass"]
    out["glass_bottom"] = cq.Workplane("XY").box(gx, gy, gt, centered=(True, True, False)).translate((cx, cy, z))
    z += gt
    gap = geom.gap_um / 1000.0
    # 스페이서 (양 측면) — 간극 결정
    for sgn, nm in ((-1, "spacer_L"), (1, "spacer_R")):
        out[nm] = cq.Workplane("XY").box(28, 3.0, gap, centered=(True, True, False)).translate((cx, cy + sgn * 11.5, z))
    # 범프 (관찰영역 20×20, 원점 = 입구 쪽 모서리)
    ox, oy = cx - geom.L_mm / 2, cy - geom.W_mm / 2
    pts = [(ox + x, oy + y) for x, y in geom.bump_centers()]
    if pts:
        out["bump_array"] = cq.Workplane("XY").workplane(offset=z).pushPoints(pts).circle(geom.bump_d_mm / 2).extrude(gap)
    z += gap
    qx, qy, qt = p["quartz"]
    out["quartz_top"] = cq.Workplane("XY").box(qx, qy, qt, centered=(True, True, False)).translate((cx, cy, z))
    ztop = z + qt
    # 개방 저장부 (입구측, 유리 위 PTFE 블록 + 웰)
    qx_ = p["quartz"][0]
    out["open_reservoir"] = (cq.Workplane("XY").box(5, 22, 5, centered=(True, True, False))
                             .translate((cx - qx_ / 2 - 2.5, cy, z - gap))
                             .faces(">Z").workplane(centerOption="CenterOfBoundBox").rect(3.0, 18).cutBlind(-4))   # r2: 쿼츠 모서리에 맞닿게
    # 클램프 바 2개 (M3 ×4)
    for sgn, nm in ((-1, "clamp_front"), (1, "clamp_back")):
        out[nm] = (cq.Workplane("XY").box(60, 8, 4, centered=(True, True, False)).translate((cx, cy + sgn * 16, ztop))
                   .faces(">Z").workplane(centerOption="CenterOfBoundBox").pushPoints([(-25, 0), (25, 0)]).hole(3.4))
    return out, ztop

def optics(p, ztop):
    cx, cy = p["cell_x"], p["cell_y"]
    zc = ztop + p["cam_z"]
    out = {}
    out["camera_lens"] = cq.Workplane("XY").circle(8).extrude(22).translate((cx, cy, zc))
    out["camera_body"] = cq.Workplane("XY").box(38, 38, 25, centered=(True, True, False)).translate((cx, cy, zc + 22))
    out["ring_light"] = cq.Workplane("XY").circle(32).circle(22).extrude(6).translate((cx, cy, zc - 30))
    out["camera_mast"] = _bar(20, 20, zc + 47 - p["base_t"]).translate((cx + 50, cy - 10, p["base_t"]))   # r2: 펌프·튜브와 간섭 회피
    out["camera_arm"] = _bar(70, 20, 10).translate((cx - 20, cy - 10, zc + 47))
    return out

def pump(p, ztop, geom):
    """시린지 펌프 (r2): 셀 후방(+Y)에 X축 방향 배치. NEMA17 + 직결 커플링 + TR8×2 + 예압너트 캐리지
    + Ø8 가이드봉 2개 + U-슬롯 시린지 홀더(상부 착탈) + 인라인 압력센서 + PTFE 튜브 → 개방 저장부."""
    x0, y0 = p["pump_x"], p["pump_y"]
    zax = p["base_t"] + 6 + 25.0
    out = {}
    out["pump_baseplate"] = _bar(190, 50, 6).translate((x0 - 160, y0 - 25, p["base_t"]))
    out["nema17_motor"] = cq.Workplane("YZ").rect(42.3, 42.3).extrude(40).translate((x0 - 160, y0, zax))
    out["coupling_rigid"] = cq.Workplane("YZ").circle(9.5).extrude(15).translate((x0 - 120, y0, zax))
    out["end_block_motor"] = (cq.Workplane("XY").box(10, 50, 50, centered=(False, True, True)).translate((x0 - 105, y0, zax))
                              .faces(">X").workplane(centerOption="CenterOfBoundBox").pushPoints([(0, 0), (-16, 0), (16, 0)]).hole(8.2))
    out["lead_screw_TR8x2"] = cq.Workplane("YZ").circle(4).extrude(85).translate((x0 - 105, y0, zax))
    out["guide_rod_A"] = cq.Workplane("YZ").circle(4).extrude(135).translate((x0 - 105, y0 - 16, zax))
    out["guide_rod_B"] = cq.Workplane("YZ").circle(4).extrude(135).translate((x0 - 105, y0 + 16, zax))
    out["end_block_syringe"] = (cq.Workplane("XY").box(10, 50, 50, centered=(False, True, True)).translate((x0 + 20, y0, zax))
                                .faces(">X").workplane(centerOption="CenterOfBoundBox").pushPoints([(-16, 0), (16, 0)]).hole(8.2))
    # U-슬롯: 시린지를 위로 들어 교체 (r1 정비동선 FAIL 대응)
    out["end_block_syringe"] = out["end_block_syringe"].cut(
        cq.Workplane("XY").box(12, 7.4, 30, centered=(False, True, False)).translate((x0 + 19, y0, zax + 22 - 3.7 + 3.7)))
    out["end_block_syringe"] = out["end_block_syringe"].cut(
        cq.Workplane("YZ").circle(3.7).extrude(12).translate((x0 + 19, y0, zax + 22)))
    out["carriage_preload_nut"] = (cq.Workplane("XY").box(18, 46, 30, centered=(False, True, True)).translate((x0 - 40, y0, zax))
                                   .faces(">X").workplane(centerOption="CenterOfBoundBox").pushPoints([(0, 0), (-16, 0), (16, 0)]).hole(8.2))
    out["syringe_barrel"] = cq.Workplane("YZ").circle(3.6).circle(2.35).extrude(55).translate((x0 - 22, y0, zax + 22))
    out["plunger_rod"] = cq.Workplane("YZ").circle(2.3).extrude(40).translate((x0 - 40, y0, zax + 22))
    out["pressure_sensor"] = cq.Workplane("XY").box(12, 12, 10, centered=(False, True, True)).translate((x0 + 33, y0, zax + 22))
    # 튜브: 압력센서 출구 → 저장부 상부 (높은 고도로 우회 후 수직 하강)
    cx, cy = p["cell_x"], p["cell_y"]
    xr = cx - p["quartz"][0] / 2 - 2.5
    zt = ztop + 15.0
    out["tube_riser"] = cq.Workplane("XY").circle(0.8).extrude(zt - (zax + 22)).translate((xr, y0, zax + 22)) \
        if False else cq.Workplane("XY").circle(0.8).extrude(zt - (zax + 22)).translate((x0 + 46, y0, zax + 22))
    out["needle_tube_h"] = (cq.Workplane("XY").polyline([(x0 + 46, y0), (x0 + 46, y0 + 22), (xr, y0 + 22), (xr, cy)])
                            .offset2D(0.8).extrude(1.6).translate((0, 0, zt - 0.8)))   # r2: 시린지 상부 착탈 공간 확보
    out["needle_tube_v"] = cq.Workplane("XY").circle(0.4).extrude(zt - (ztop - 2)).translate((xr, cy, ztop - 2))
    return out

def control_box(p):
    bx, by, bz = p["box"]; x, y = p["box_x"], p["box_y"]
    z = p["base_t"]
    out = {}
    shell = cq.Workplane("XY").box(bx, by, bz, centered=(False, False, False)).translate((x, y, z))
    shell = shell.faces(">Z").shell(-2.0)
    out["control_box"] = shell.cut(cq.Workplane("XY").box(60, 60, 30).translate((x + bx / 2, y + by, z + 50)))  # 팬 개구
    out["fan_cassette_60mm"] = cq.Workplane("XY").box(60, 15, 60, centered=(True, False, True)).translate((x + bx / 2, y + by, z + 50))
    out["din_rail"] = _bar(140, 35, 7.5).translate((x + 10, y + 40, z + 2))
    out["controller_pcb"] = _bar(100, 80, 1.6).translate((x + 30, y + 15, z + 75))   # r2: 스탠드오프로 상부 배치
    out["psu_24V"] = _bar(60, 30, 40).translate((x + 10, y + 82, z + 10))
    out["safety_relay"] = _bar(22.5, 35, 60).translate((x + 100, y + 40, z + 9.5))
    return out

def panel(p):
    out = {}
    out["estop_button"] = cq.Workplane("XZ").circle(20).extrude(-25).translate((60, 0, 300))
    out["lid_interlock_sw"] = _bar(20, 12, 30).translate((p["frame_W"] - 60, 22, p["frame_H"] - 52))
    out["front_cover_door"] = _bar(380, 3, 390).translate((20, -3, p["base_t"] + 6))
    return out

COLORS = {
    "frame": (0.75, 0.77, 0.80), "base": (0.55, 0.57, 0.6), "stage": (0.6, 0.62, 0.66), "mica_insulator": (0.85, 0.78, 0.55),
    "heater_pad": (0.9, 0.55, 0.15), "al_spreader": (0.8, 0.82, 0.85), "glass_bottom": (0.7, 0.9, 0.95),
    "quartz_top": (0.8, 0.95, 1.0), "bump_array": (0.85, 0.6, 0.3), "spacer_L": (0.2, 0.2, 0.2), "spacer_R": (0.2, 0.2, 0.2),
    "open_reservoir": (0.95, 0.95, 0.95), "clamp_front": (0.3, 0.3, 0.35), "clamp_back": (0.3, 0.3, 0.35),
    "cassette_tray": (0.25, 0.45, 0.7), "camera_lens": (0.1, 0.1, 0.1), "camera_body": (0.15, 0.15, 0.18),
    "ring_light": (1.0, 1.0, 0.85), "camera_mast": (0.75, 0.77, 0.8), "camera_arm": (0.75, 0.77, 0.8),
    "nema17_motor": (0.2, 0.2, 0.22), "coupling_rigid": (0.7, 0.7, 0.75), "lead_screw_TR8x2": (0.8, 0.8, 0.8),
    "guide_rod_A": (0.85, 0.85, 0.9), "guide_rod_B": (0.85, 0.85, 0.9), "carriage_preload_nut": (0.2, 0.5, 0.8),
    "syringe_barrel": (0.9, 0.95, 1.0), "plunger_rod": (0.95, 0.95, 0.95), "pressure_sensor": (0.1, 0.4, 0.2),
    "needle_tube_h": (0.7, 0.7, 0.7), "tube_riser": (0.7, 0.7, 0.7), "needle_tube_v": (0.7, 0.7, 0.7), "pump_baseplate": (0.6, 0.6, 0.65),
    "end_block_motor": (0.5, 0.5, 0.55), "end_block_syringe": (0.5, 0.5, 0.55),
    "control_box": (0.35, 0.38, 0.42), "fan_cassette_60mm": (0.1, 0.1, 0.1), "din_rail": (0.8, 0.8, 0.8),
    "controller_pcb": (0.1, 0.5, 0.25), "psu_24V": (0.7, 0.7, 0.72), "safety_relay": (0.95, 0.85, 0.2),
    "estop_button": (0.9, 0.1, 0.1), "lid_interlock_sw": (0.2, 0.2, 0.2), "front_cover_door": (0.85, 0.92, 1.0),
}

def build(geom: CellGeometry | None = None, p=PARAMS, with_cover=False):
    geom = geom or CellGeometry()
    parts = {"frame": frame(p), "base": base(p)}
    cs, ztop = cell_stack(p, geom)
    parts.update(cs)
    parts.update(optics(p, ztop))
    parts.update(pump(p, ztop, geom))
    parts.update(control_box(p))
    pn = panel(p)
    if not with_cover:
        pn.pop("front_cover_door")
    parts.update(pn)
    return parts, ztop

def assembly(parts, name="ThermoFlow-EDU-2.0"):
    a = cq.Assembly(name=name)
    for k, w in parts.items():
        c = COLORS.get(k, (0.6, 0.6, 0.6))
        a.add(w, name=k, color=cq.Color(*c, 0.35 if k in ("quartz_top", "glass_bottom", "front_cover_door") else 1.0))
    return a

if __name__ == "__main__":
    parts, ztop = build()
    a = assembly(parts)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    a.save(os.path.join(HERE, "out", "ThermoFlow2_assembly.step"))
    print("parts", len(parts), "ztop", ztop)
