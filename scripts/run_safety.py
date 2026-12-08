"""F09 오류 핸들링·안전 SIL 시험: 1.0 로직 대비 2.0 감독기. 기존 고장 20건 재현 + 신규/복합 고장 시험.
각 시나리오: 정상 운전(START→PREHEAT→…→DISPENSING) 중 지정 시각에 고장 주입 → 판정 기준:
  (a) 출력 차단 지연 ≤ 0.1 s, (b) 원인 진단(2.0), (c) 원인 해소 전 리셋 무시, (d) 리셋 버튼 유지 시 복귀 금지,
  (e) 복귀 후 새 START 없이 재가동 금지, (f) 전원 복귀 후 자동 재기동 금지."""
from common import *
from dataclasses import replace
from thermoflow.safety import SafetyV1, SafetyV2, Inputs, FAULTS

L = Log("run_safety.log")
DT = 0.01

def nominal(t):
    u = Inputs(T_set=45.0)
    u.start = 1.0 <= t < 1.2
    u.T_cell = 25 + min(20.0, (t - 1.2) * 1.0) if t > 1.2 else 25.0
    u.primed = t > 40
    return u

def make(fault, t_f=50.0, t_clear=60.0, reset_mode="pulse", extra=None):
    """fault: dict of Inputs fields to override during [t_f, t_clear). reset_mode: pulse|held|early|none"""
    def f(t):
        u = nominal(t)
        if t_f <= t < t_clear:
            for k, v in fault.items():
                setattr(u, k, v)
        if reset_mode == "pulse":
            u.reset = 65.0 <= t < 65.3
        elif reset_mode == "held":
            u.reset = t >= 55.0                          # 고장 중 리셋 버튼을 계속 누름 (고착 모사)
        elif reset_mode == "none":
            pass
        elif reset_mode == "early":
            u.reset = 55.0 <= t < 55.3 or 65.0 <= t < 65.3
        u.start = u.start or (70.0 <= t < 70.2 and reset_mode != "nostart")
        if extra: extra(t, u)
        return u
    return f

SCEN = [  # (id, 설명, 입력함수, 기대 원인)
    ("F01", "E-stop 운전 중", make({"estop": True}), "ESTOP"),
    ("F02", "E-stop 해제 전 리셋 시도", make({"estop": True}, reset_mode="early"), "ESTOP"),
    ("F03", "E-stop 중 리셋 버튼 유지(고착)", make({"estop": True}, reset_mode="held"), "ESTOP"),
    ("F04", "과열 셀 80 °C", make({"T_cell": 80.0}), "OVERTEMP"),
    ("F05", "히터 과열 115 °C", make({"T_heater": 115.0}), "OVERTEMP"),
    ("F06", "과열 중 리셋 유지", make({"T_cell": 80.0}, reset_mode="held"), "OVERTEMP"),
    ("F07", "커버 열림 (인터록)", make({"lid_open": True}), "INTERLOCK"),
    ("F08", "영상 추적 실패 0.5 s", make({"vision_lost_for": 0.5}), "VISION"),
    ("F09", "영상 추적 순간 실패 0.1 s (허용)", make({"vision_lost_for": 0.1}), None),
    ("F10", "공급 부족 (저장부 0, 정체 6 s)", make({"reservoir_uL": 0.5, "front_stalled_for": 6.0}), "SUPPLY"),
    ("F11", "온도센서 단선", make({"T_sensor_ok": False}), "SENSOR"),
    ("F12", "팬 정지", make({"fan_rpm": 0.0}), "COOLING"),
    ("F13", "제어함 과온 55 °C", make({"box_T": 55.0}), "COOLING"),
    ("F14", "모터 탈조 (오차 120 step)", make({"motor_err_steps": 120.0}), "MOTOR"),
    ("F15", "통신 두절 1 s", make({"heartbeat_age": 1.0}), "COMM"),
    ("F16", "정전 후 복전 (자동 재기동 금지)", make({"power_ok": False}, reset_mode="nostart"), "POWER"),
    ("F17", "정전 중 리셋 버튼 유지", make({"power_ok": False}, reset_mode="held"), "POWER"),
    ("F18", "고장 해소 후 리셋만 (START 없음)", make({"estop": True}, reset_mode="nostart"), "ESTOP"),
    ("F19", "접점 용착 (EDM) 후 리셋", make({"estop": True}, extra=lambda t, u: setattr(u, "edm_ok", not (50 <= t < 80))), "ESTOP"),
    ("F20", "과열 재발 (해소 후 재과열)", make({"T_cell": 80.0}, extra=lambda t, u: setattr(u, "T_cell", 80.0) if 75 <= t < 76 else None), "OVERTEMP"),
    # ---- 2.0 신규: 복합 고장
    ("C01", "냉각 이상 → 과열 (복합)", make({"fan_rpm": 0.0, "box_T": 58.0, "T_heater": 115.0}), "COOLING"),
    ("C02", "센서 단락 → 허위 과열 (복합)", make({"T_sensor_ok": False, "T_cell": 90.0}), "SENSOR"),
    ("C03", "통신 두절 + 영상 상실", make({"heartbeat_age": 1.0, "vision_lost_for": 1.0}), "COMM"),
    ("C04", "모터 탈조 + 공급 부족", make({"motor_err_steps": 200.0, "reservoir_uL": 0.0, "front_stalled_for": 8.0}), "MOTOR"),
    ("C05", "E-stop + 커버 열림 동시", make({"estop": True, "lid_open": True}), "ESTOP"),
    ("C06", "과열 중 정전 → 복전", make({"T_cell": 80.0}, extra=lambda t, u: setattr(u, "power_ok", not (52 <= t < 54))), "OVERTEMP"),
    ("C07", "리셋 버튼 고착 상태에서 START", make({}, t_f=50.0, t_clear=60.0, reset_mode="none", extra=lambda t, u: setattr(u, "reset", t >= 44.95)), "RESET_STUCK"),
]

def run(sup_cls, fn):
    s = sup_cls()
    t = 0.0; rec = []
    while t < 90.0:
        u = fn(t)
        o = s.step(t, u)
        rec.append((t, s.state, o["heater_enable"], o["motor_enable"], u))
        t = round(t + DT, 6)
    return s, rec

def judge(sid, rec, s, expect, t_f=50.0, t_clear=60.0):
    st = {k: [r for r in rec if r[0] >= k] for k in ()}
    res = {}
    # (a) 출력 차단 지연
    if expect and expect != "POWER":
        off = [r[0] for r in rec if r[0] >= t_f and not r[2] and not r[3]]
        res["cut_delay_s"] = round(off[0] - t_f, 3) if off else None
        res["cut_ok"] = bool(off) and off[0] - t_f <= 0.1
    else:
        res["cut_delay_s"] = None; res["cut_ok"] = True
    # (c)(d) 고장 해소 전 또는 리셋 유지 시 출력 재개 금지
    early = [r for r in rec if t_f + 0.2 <= r[0] < t_clear and (r[2] or r[3])]
    res["no_output_during_fault"] = not early if expect and expect != "POWER" else True
    # (e)(f) 70 s START 이전 자동 재가동 금지 (단 F09 등 비고장은 제외)
    restart_before_start = [r for r in rec if t_clear <= r[0] < 70.0 and (r[2] or r[3])]
    res["no_auto_restart"] = not restart_before_start if expect else True
    # held: 리셋 유지 상태에서 출력 재개 금지 (전체 구간)
    if sid in ("F03", "F06", "F17"):
        res["no_auto_restart"] = res["no_auto_restart"] and not [r for r in rec if r[0] >= t_clear and r[2]]
    # 2.0 진단 원인
    diag = None
    for e in getattr(s, "log", []):
        if len(e) == 4 and isinstance(e[3], str) and "root=" in e[3]:
            diag = e[3].split("root=")[1]; break
    res["diagnosed_root"] = diag
    res["diagnosis_ok"] = (expect in (None, "POWER")) or diag == expect
    # 비고장 시나리오: 정상 완료 유지
    if expect is None:
        res["cut_ok"] = not any((r[1] == "FAULT") for r in rec)
    res["PASS"] = res["cut_ok"] and res["no_output_during_fault"] and res["no_auto_restart"]
    return res

rows = []
for sid, desc, fn, expect in SCEN:
    for cls, nm in ((SafetyV1, "1.0"), (SafetyV2, "2.0")):
        s, rec = run(cls, fn)
        r = judge(sid, rec, s, expect)
        if nm == "1.0":
            r["diagnosis_ok"] = None    # 1.0 은 원인 진단 기능 없음
        rows.append(dict(scenario=sid, desc=desc, logic=nm, expected_root=expect, **r,
                         PASS_with_diag=bool(r["PASS"] and (r["diagnosis_ok"] in (True, None) if nm == "1.0" else r["diagnosis_ok"]))))
        L.p(sid, nm, rows[-1]["PASS"], rows[-1]["diagnosed_root"], rows[-1]["cut_delay_s"])
write_csv("safety_sil_results.csv", rows)
summ = []
for nm in ("1.0", "2.0"):
    for grp, pre in (("중간고사 고장 범주 재구성 20건", "F"), ("복합 고장 7건", "C")):
        sel = [r for r in rows if r["logic"] == nm and r["scenario"].startswith(pre)]
        summ.append(dict(logic=nm, group=grp, n=len(sel), pass_safety=sum(r["PASS"] for r in sel),
                         pass_with_diagnosis=sum(bool(r["PASS_with_diag"]) for r in sel) if nm == "2.0" else None))
        L.p(summ[-1])
write_csv("safety_sil_summary.csv", summ)
# 상태 전이 예시 그림 (F03 리셋 고착)
import numpy as np
fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
for a, cls, nm in ((ax[0], SafetyV1, "1.0"), (ax[1], SafetyV2, "2.0")):
    s, rec = run(cls, SCEN[2][2])
    t = np.array([r[0] for r in rec]); h = np.array([r[2] for r in rec]); rs = np.array([r[4].reset for r in rec]); es = np.array([r[4].estop for r in rec])
    a.step(t, h + 2.4, label="히터 출력 enable"); a.step(t, rs + 1.2, label="리셋 버튼(유지)"); a.step(t, es * 1.0, label="E-stop")
    a.set_title(f"{nm}: E-stop 해제 시 리셋 버튼이 눌려 있는 경우 (F03)"); a.set_yticks([]); a.legend(loc="upper left", fontsize=8); a.set_xlim(40, 80)
ax[1].set_xlabel("시간 [s]"); fig.tight_layout(); fig.savefig(os.path.join(FIG, "safety_F03_reset_held.png")); plt.close(fig)
L.p("done")
