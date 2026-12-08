"""현재 소프트웨어 모델이 쓰는 값을 인수 스키마 형식으로 내보낸다 (docs/interfaces/examples/*.assumed.json).
Codex 가 CAD·KiCad·FEA 결과를 같은 형식으로 보내면 이 파일들을 대체한다. 실행: python scripts/export_interface_examples.py"""
from common import *
import json
from thermoflow.geometry import standard_cells
from thermoflow.interfaces import cells_to_handoff, _validate, solver_to_cad
from thermoflow.thermal import ThermalPlant
from thermoflow.supply import HW_V2
from thermoflow import vision as V
from thermoflow.safety import Inputs
OUT = os.path.join(ROOT, "docs", "interfaces", "examples"); os.makedirs(OUT, exist_ok=True)
def dump(name, obj, schema):
    _validate(obj, schema)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    print("wrote", name)

dump("cell_geometry.assumed.json", cells_to_handoff(standard_cells()), "cell_geometry.schema.json")
ins = []
for mica in (3.0, 6.0):
    p = ThermalPlant(mica)
    ins.append(dict(mica_mm=mica, P_hold_45C_W=round(p.steady_power(45), 3), P_hold_65C_W=round(p.steady_power(65), 3),
                    C_heater_JK=p.C_h, C_cell_JK=p.C_c, R_hc_KW=p.R_hc))
dump("thermal.assumed.json", dict(schema="thermoflow.thermal/1", data_class="assumed",
     source="유지 전력은 중간고사 보고 FEA 값(p10: 10.387/6.524 W), C·R 은 ISSUE-01 응답 보정 추정값", insulation=ins,
     control_box=dict(T_amb_C=35.0, P_dissipated_W=22.0, T_box_max_C=39.61, fan="Delta AFB 60 mm (중간고사 MC4)")), "thermal.schema.json" if False else "thermal_handoff.schema.json")
cases = [dict(gap_um=g, T_C=25, clamp_N=6.0, rel_gap_change_max_um=v) for g, v in ((100, 0.00323), (200, 0.00225), (300, 0.00191))]
cases += [dict(gap_um=200, T_C=65, clamp_N=6.0, mica_mm=m, rel_gap_change_max_um=v) for m, v in ((3.0, 0.17598), (6.0, 0.17569))]
dump("structural.assumed.json", dict(schema="thermoflow.structural/1", data_class="fea",
     source="중간고사 보고서 p8–10 의 보고값 (원본 해석 파일 없음, 재실행 안 함)", contact_model="nonlinear contact (중간고사 보고)", cases=cases),
     "structural_handoff.schema.json")
dump("supply_drive.assumed.json", dict(schema="thermoflow.supply_drive/1", data_class="assumed", source="thermoflow/supply.py HW_V2 설계 가정",
     syringe_ID_mm=HW_V2.D_mm, lead_mm=HW_V2.lead_mm, steps_rev=HW_V2.steps_rev, microstep=HW_V2.microstep,
     coupling_k_Nmm=HW_V2.k_Nmm, backlash_mm=HW_V2.backlash_mm, F_static_N=HW_V2.Fs, F_kinetic_N=HW_V2.Fk,
     motor=dict(model="NEMA17 (중간고사 가정)", holding_torque_Nm=0.40),
     outlet=dict(into="open_reservoir")), "supply_drive.schema.json")
roles = [("ESTOP_A/B", "estop", "in", "safety_dual_channel"), ("LID_SW", "lid_interlock", "in", "safety_dual_channel"),
         ("RESET", "reset", "in", "digital"), ("START", "start", "in", "digital"), ("T_CELL", "T_cell", "in", "analog"),
         ("T_HTR", "T_heater", "in", "analog"), ("P_SYR", "pressure", "in", "analog"), ("FAN_TACH", "fan_tach", "in", "digital"),
         ("T_BOX", "box_T", "in", "analog"), ("EDM", "edm", "in", "digital"), ("HTR_PWM", "heater_pwm", "out", "pwm"),
         ("STEP", "motor_step", "out", "digital"), ("DIR", "motor_dir", "out", "digital"), ("EN", "motor_enable", "out", "digital"),
         ("K1_K2", "power_relay", "out", "digital"), ("HB", "heartbeat", "in", "digital")]
dump("io_map.assumed.json", dict(schema="thermoflow.io_map/1", kicad_version="assumed (Codex 회로 확정 전)",
     signals=[dict(net=n, role=r, direction=d, type=t) for n, r, d, t in roles],
     note="thermoflow/safety.py Inputs 필드와 1:1 대응: " + ", ".join(Inputs.__dataclass_fields__)), "io_map.schema.json")
cam = V.Camera()
mk = []
for mid, (wx, wy) in V.MARKERS_MM.items():
    X, Y = solver_to_cad(wx - V.OBS0, wy - V.OBS0)
    mk.append(dict(id=f"M{mid}", X_mm=round(X, 3), Y_mm=round(Y, 3)))
dump("camera.assumed.json", dict(schema="thermoflow.camera/1", data_class="synthetic", camera_pos_cad_mm=[0.0, 10.0, cam.dist_mm],
     tilt_deg=cam.tilt_deg, sensor_px=[cam.W, cam.H], fps=10, lighting="합성 영상 모델 (thermoflow/vision.py)", markers_cad=mk), "camera.schema.json")
