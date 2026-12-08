"""r2 (2026-12-08): r1 간섭 8건(드립트레이–제어함/덕트, 볼트–제어함 벽/레일/PNOZ) 수정. r1 기록: logs/cad_mc4v2_build_r1.log
ThermoFlow-EDU 2.0 MC4 파생 전체 조립 CAD (CadQuery 2.8, 헤드리스 스크립트).

근거: Codex 인수 패키지 v2_B geometry.json 의 부품 ID 120개, 셀 좌표(world origin (200,160,22), 유동 +Y, ROI 190–210 × 160–180),
카메라·렌즈·링조명·쿼츠 z 범위(camera_and_markers.json), 공급계 사양(spec.json: 시린지 내경 4.7, 리드 2 mm).
주의: Codex 는 부품 ID 와 셀·광학 좌표만 넘겼고 STEP 형상은 받지 못했다. 나머지 형상(프레임·제어함·공급부 치수)은
중간고사 MC4 외형(420×350×418)과 위 좌표에 맞춰 Claude 가 다시 만들었다. 부품 이름의 숫자(예: cover_tab_268_17)는 위치(mm)로 해석했다.
좌표: X 폭, Y 깊이(+Y = 유동 방향), Z 높이, 단위 mm. 간극 gap_um 으로 쿼츠·스페이서 높이가 바뀐다."""
from __future__ import annotations
import json, os, math
import cadquery as cq
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEO = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/geometry.json")))

def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))
def cyl_x(x0, x1, y, z, d):
    return cq.Workplane("YZ").circle(d / 2).extrude(x1 - x0).translate((x0, y, z))
def cyl_y(y0, y1, x, z, d):
    return cq.Workplane("XZ").circle(d / 2).extrude(-(y1 - y0)).translate((x, y0, z))
def shell(x0, y0, z0, x1, y1, z1, t):
    return box(x0, y0, z0, x1, y1, z1).cut(box(x0 + t, y0 + t, z0 + t, x1 - t, y1 - t, z1 + 1))

GROUP = {}   # 부품 → 조립 그룹 (BOM·도면)
def build(gap_um=200, pattern="inline"):
    cfg = next(c for c in GEO["configurations"] if c["gap_um"] == gap_um and c["pattern"] == pattern)
    g = gap_um / 1000.0; P = {}
    def add(name, w, grp):
        P[name] = w; GROUP[name] = grp
    # ---- 프레임 (MC4 외형 420×350×418, 20×20 프로파일)
    add("base", box(0, 0, 0, 420, 350, 6), "frame")
    for x in (0, 400):
        for y in (0, 330):
            add(f"post_{x}_{y}", box(x, y, 6, x + 20, y + 20, 398), "frame")
        add(f"top_side_{x}", box(x, 0, 398, x + 20, 350, 418), "frame")
    for y in (0, 330, 212):
        add(f"top_beam_{y}", box(20, y, 398, 400, y + 20, 418), "frame")
    # ---- 광학 (카메라 중심 (200,170,295), 렌즈 258–280, 링조명 248–255: Codex 좌표)
    add("camera_drop", box(190, 212, 318, 210, 232, 398), "optics")
    add("camera_arm", box(166, 150, 310, 234, 232, 318), "optics")
    add("camera", box(180, 150, 280, 220, 190, 310), "optics")
    add("lens", cyl_z(200, 170, 258, 280, 22), "optics")
    add("ring_light", cyl_z(200, 170, 248, 255, 64).cut(cyl_z(200, 170, 247, 256, 30)), "optics")
    for x in (172, 224):
        add(f"ring_hanger_{x}", cyl_z(x, 170, 255, 310, 4), "optics")
    # ---- 가드 (폴리카보네이트 3 t, 전면 탈착)
    add("guard_left", box(-3, 0, 6, 0, 350, 418), "guard")
    add("guard_right", box(420, 0, 6, 423, 350, 418), "guard")
    add("guard_rear", box(0, 350, 6, 420, 353, 418), "guard")
    add("guard_front_removable", box(0, -3, 6, 420, 0, 418), "guard")
    # ---- 셀 모듈 (기판 상면 z = 22.0, 쿼츠 z = 22+g … 26+g)
    add("drip_tray", box(140, 110, 6, 230, 230, 9).cut(box(177, 149, 5, 223, 191, 10)), "cell")
    add("thermal_isolator", box(178, 150, 6, 222, 190, 17.7), "cell")
    add("heater", box(180, 152, 17.7, 220, 188, 18.0), "cell")
    add("spreader", box(178, 150, 18.0, 222, 190, 20.0), "cell")
    add("substrate", box(180, 152, 20.0, 220, 188, 22.0), "cell")
    add("PT100_left", box(178.2, 168, 20.0, 179.7, 172, 21.0), "cell")
    add("PT100_right", box(220.3, 168, 20.0, 221.8, 172, 21.0), "cell")
    add("spacer", box(186, 157, 22.0, 190, 183, 22 + g).union(box(210, 157, 22.0, 214, 183, 22 + g)), "cell")
    add("quartz", box(186, 157, 22 + g, 214, 183, 26 + g), "cell")
    zq = 26 + g
    for s, (xa, xb, xs) in (("L", (172, 192, 172)), ("R", (208, 228, 224))):
        xp = (186, 190) if s == "L" else (210, 214)
        add(f"pad_{s}", box(xp[0], 160, zq, xp[1], 180, zq + 1), "cell")
        add(f"clamp_{s}", box(xa, 160, zq + 1, xb, 180, zq + 4), "cell")
        add(f"clamp_support_{s}", box(xs, 160, 9, xs + 4, 180, zq + 1), "cell")
        xt = (172, 180) if s == "L" else (220, 228)
        add(f"clamp_tab_{s}", box(xt[0], 165, zq + 4, xt[1], 175, zq + 10), "cell")
    add("reservoir", box(192, 152, 22.0, 208, 157, 28).cut(box(194, 153, 22.5, 206, 156.2, 29)), "cell")
    add("vent_lip", box(192, 183, 22 + g, 208, 186, 23 + g), "cell")
    for i, (bx, by) in enumerate(cfg["bumps_mm"]):
        r, c = divmod(i, 5)
        add(f"bump_{r}_{c}", cyl_z(bx, by, 22.0, 22.0 + cfg["bump_height_mm"], cfg["bump_diameter_mm"]), "cell")
    # ---- 정밀 공급부 (개방 저장부 위로 노즐이 떨어져 있다: 강제 압입 아님)
    add("pump_mount", box(40, 240, 6, 232, 290, 12), "supply")
    add("pump_upright", box(86, 240, 12, 94, 290, 92), "supply")
    add("stepper", box(46, 244, 30, 86, 286, 72), "supply")
    add("coupling", cyl_x(94, 112, 265, 51, 18), "supply")
    add("leadscrew", cyl_x(112, 205, 265, 51, 8), "supply")
    add("guide_87", cyl_x(94, 228, 248, 51, 6), "supply")
    add("guide_137", cyl_x(94, 228, 282, 51, 6), "supply")
    add("KSM_0608_06_87", cyl_x(130, 136, 248, 51, 12).cut(cyl_x(129, 137, 248, 51, 6)), "supply")
    add("KSM_0608_06_137", cyl_x(130, 136, 282, 51, 12).cut(cyl_x(129, 137, 282, 51, 6)), "supply")
    add("carriage", box(137, 242, 38, 157, 288, 82).cut(cyl_x(136, 158, 248, 51, 6.2)).cut(cyl_x(136, 158, 282, 51, 6.2)), "supply")
    add("syringe_holder", box(205, 250, 64, 215, 280, 86).cut(cyl_x(204, 216, 265, 75, 8.0)).cut(cyl_x(204, 216, 248, 51, 6.2)).cut(cyl_x(204, 216, 282, 51, 6.2)), "supply")
    add("syringe_barrel", cyl_x(170, 226, 265, 75, 8.0).cut(cyl_x(169, 227, 265, 75, 4.7)), "supply")
    add("plunger", cyl_x(157, 200, 265, 75, 4.6), "supply")
    path = cq.Workplane("XY").polyline([(226, 265, 75), (240, 265, 75), (240, 154.5, 75), (200, 154.5, 75)])
    route = cq.Workplane("YZ").workplane(offset=226).center(265, 75).circle(0.8).sweep(path, transition="round")
    add("fluid_route", route, "supply")
    add("nozzle", cyl_z(200, 154.5, 30, 75, 1.6), "supply")
    # ---- 제어함 MC2 (x 255–395, y 12–232) + MC4 냉각
    add("MC2_shell", shell(255.5, 12, 6, 395, 232, 106, 1.0), "control")   # r2: SPCC 1.0 t (베이스·레일 볼트 위치와 맞춤)
    add("MC2_cover", box(255.5, 12, 106, 395, 232, 108), "control")
    add("MC2_estop_head", cyl_z(370, 60, 108, 128, 40), "control")
    add("MC2_estop_block", box(360, 50, 86, 380, 70, 106), "control")
    add("MC2_DIN35", box(258, 140, 8, 392, 175, 15.5), "control")
    for name, (x0, x1) in (("PNOZ_s4_750104", (264, 286.5)), ("LC1D09BD_K1", (288, 321)), ("LC1D09BD_K2", (322.5, 355.5)), ("DDR15L5", (357, 374.5))):
        add(name, box(x0, 142, 15.5, x1, 173, 90), "control")
    add("Pico", box(262, 40, 8, 313, 61, 9.6), "control")
    add("DRV8825", box(318, 40, 8, 333, 60, 20), "control")
    add("RTD_boards", box(262, 70, 8, 300, 100, 12), "control")
    add("fuses_terminal_PWM", box(300, 110, 8, 360, 135, 30), "control")
    for x in (283, 305):
        add(f"M16_gland_{x}", cyl_z(x, 200, 108, 126, 22), "control")
    # 베이스 M4 체결 (이름의 좌표 252/388 × 181/315 를 그대로 위치로 사용)
    for x in (252, 388):
        for y in (181, 315):
            add(f"base_M4_{x}_{y}", cyl_z(x, y, 6, 9, 7), "fastener")
    for x in (260, 380):
        add(f"rail_M4_{x}", cyl_z(x, 157.5, 15.5, 18.5, 7), "fastener")
    for x in (268, 373):
        for y in (17, 226):
            yy = 22 if y == 17 else 222
            add(f"cover_tab_{x}_{y}", box(x - 5, yy - 5, 108, x + 5, yy + 5, 111), "control")
            add(f"cover_M3_{x}_{y}", cyl_z(x, yy, 111, 113.5, 5.5), "fastener")
    add("drip_hood_44", box(44, 238, 94, 100, 292, 96), "supply")
    add("drip_hood_205", box(196, 242, 92, 236, 288, 94), "supply")
    add("duct_232", box(232, 120, 6, 252, 140, 60).cut(box(234, 122, 5, 250, 138, 61)), "control")
    add("duct_258", box(258, 232, 30, 348, 236, 90).cut(box(262, 231, 34, 344, 237, 86)), "control")
    add("MC4_rear_gasket", box(290, 236, 25, 360, 237, 95).cut(box(296, 235, 31, 354, 238, 89)), "control")
    add("MC4_exhaust_cassette", box(290, 237, 25, 360, 266, 95).cut(box(294, 236, 29, 356, 267, 91)), "control")
    add("MC4_Delta_fan", box(295, 239, 30, 355, 264, 90).cut(cyl_y(238, 265, 325, 60, 54)).union(cyl_y(239, 264, 325, 60, 20)), "control")
    add("MC4_exhaust_guard", box(290, 266, 25, 360, 268, 95).cut(box(300, 265, 35, 350, 269, 85)), "control")
    add("MC4_intake_hood", box(300, 2, 10, 350, 10, 40).cut(box(302, 1, 12, 348, 9, 38)), "control")
    add("MC4_intake_screen", box(300, 10, 10, 350, 11.5, 40), "control")
    add("MC4_filter", box(300, 15, 12, 350, 22, 40), "control")
    return P, cfg

COLORS = dict(frame=(0.72, 0.74, 0.78), optics=(0.2, 0.2, 0.22), guard=(0.75, 0.85, 0.95), cell=(0.85, 0.55, 0.25),
              supply=(0.45, 0.55, 0.7), control=(0.35, 0.38, 0.42), fastener=(0.8, 0.8, 0.8))
PART_COLORS = dict(quartz=(0.6, 0.8, 1.0), substrate=(0.55, 0.6, 0.65), heater=(0.9, 0.3, 0.1), spreader=(0.8, 0.8, 0.82),
                   thermal_isolator=(0.85, 0.8, 0.6), ring_light=(1, 1, 0.8), MC2_estop_head=(0.9, 0.1, 0.1), Pico=(0.1, 0.5, 0.2),
                   DRV8825=(0.1, 0.3, 0.7), stepper=(0.2, 0.2, 0.25), syringe_barrel=(0.85, 0.9, 0.95), fluid_route=(0.95, 0.6, 0.1), nozzle=(0.7, 0.7, 0.7))
def color(name):
    if name.startswith("bump_"): return (0.95, 0.75, 0.2)
    return PART_COLORS.get(name, COLORS[GROUP[name]])
