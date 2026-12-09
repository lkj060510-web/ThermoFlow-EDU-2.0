"""F09: 중간고사 고장 20종 재현(같은 주입 정의) + 2.0 신규 시험. 1.0 기준값은 보존 코드 재실행(baseline_44)."""
from common import *
import pandas as pd
from thermoflow.safety_v2 import Supervisor, NOMINAL
L = Log("run_safety_v2.log")
DT = 0.02; TF = 10.0; DUR = 5.0
def inj(name):
    """고장 이름 → (신호 변경 함수, 시작 상태)."""
    m = {"blur": dict(vision_bad=True), "marker_cover": dict(vision_bad=True), "comms": dict(comm_age=1.0),
         "degraded": dict(cool_flow=3.0), "estop": dict(estop=True), "fan_stop": dict(cool_flow=0.0),
         "filter_block": dict(cool_flow=1.2), "flow_open": dict(cool_valid=False), "flow_short": dict(cool_short=True),
         "heater_stuck": dict(heater_cmd=False), "held_reset": dict(estop=True), "motor_jam": dict(delivering=False),
         "power_loss": dict(power=False), "prime_delay": dict(delivering=False), "reboot": dict(watchdog=False),
         "relay_hot": dict(relay_C=51.0), "rtd_bias": dict(rtd_a=48.0), "rtd_open": dict(rtd_a_open=True),
         "rtd_range": dict(rtd_a=95.0), "stuck": dict(rtd_a=42.5),
         # 신규 시험
         "N_compound_cooling": dict(cool_flow=0.0, relay_C=51.0), "N_heater_stuck_overtemp": dict(heater_cmd=False, rtd_a=71.0, rtd_b=71.0),
         "N_comms_vision": dict(comm_age=1.0, vision_bad=True), "N_guard_open": dict(guard_open=True),
         "N_guard_short_to_ground": dict(guard_b_gnd=True), "N_guard_a_short_then_open": dict(guard_a_gnd=True, guard_open=True),
         "N_guard_a_open_wire": dict(guard_a_open_wire=True),
         # 복합 고장 (동시 주입)
         "C_estop_power_loss": dict(estop=True, power=False), "C_rtd_open_overtemp": dict(rtd_a_open=True, rtd_b=72.0),
         "C_watchdog_comms": dict(watchdog=False, comm_age=1.0), "C_motor_jam_shortage": dict(delivering=False, reservoir_uL=61.0, front_stalled_s=6.0),
         "C_guard_open_estop": dict(guard_open=True, estop=True), "C_cooling_relay_overtemp": dict(cool_flow=0.0, relay_C=51.0, rtd_a=71.0, rtd_b=71.0),
         "C_heater_mismatch_vision": dict(heater_cmd=False, vision_bad=True), "C_flow_short_relay_hot": dict(cool_short=True, relay_C=51.0), "N_supply_shortage": dict(reservoir_uL=61.0, front_stalled_s=6.0),
         "N_reset_stuck": dict(estop=True), "N_power_restore": dict(power=False), "N_reset_while_active": dict(estop=True),
         "N_start_without_reset": dict(estop=True), "N_edm_weld_at_reset": dict(estop=True), "N_estop_in_prime": dict(estop=True)}
    return m[name]
def reset_level(name, t):
    rel = t - TF
    if name in ("held_reset",): return 1 <= rel < 9 or 10 <= rel < 10.2
    if name == "N_reset_stuck": return 1 <= rel < 9 or 10 <= rel < 10.2
    if name == "N_reset_while_active": return 2 <= rel < 2.2 or 10 <= rel < 10.2
    if name == "N_start_without_reset": return False
    return 10 <= rel < 10.2
def run(version, name, t_end=40.0):
    global TF
    TF = 6.02 if name == "prime_delay" else 10.0
    sup = Supervisor(version, state="PRIME" if name in ("prime_delay", "N_estop_in_prime") else "DISPENSE")
    sup.log.append((0.0, "-", sup.state, "start"))
    aux = dict(prime_elapsed=0.0, no_delivery=0.0, vision_bad_n=0); vtimer = 0.0
    t = 0.0; outputs_during = []; t_start_state = 0.0
    while t < t_end:
        s = dict(NOMINAL)
        active = TF <= t < TF + DUR
        if active or (name == "N_reset_stuck" and TF <= t < TF + DUR):
            s.update(inj(name))
        if name == "N_edm_weld_at_reset" and t >= TF: s["edm_ok"] = False
        s["reset"] = reset_level(name, t)
        s["start"] = TF + 14 <= t < TF + 14.2 if name != "N_start_without_reset" else TF + 10 <= t < TF + 10.2
        # 프라이밍 상태에서 토출이 없으면 경과 시간 누적 (보존: 4 s 타임아웃)
        aux["prime_elapsed"] = (t - TF) if (name == "prime_delay" and active and sup.state == "PRIME") else 0.0
        if sup.state == "DISPENSE" and not s["delivering"]:
            aux["no_delivery"] += DT
        else:
            aux["no_delivery"] = 0.0
        if abs(t / 0.2 - round(t / 0.2)) < 1e-6:      # 5 Hz 영상 판정 (보존 코드: 10 tick 마다)
            aux["vision_bad_n"] = aux["vision_bad_n"] + 1 if s["vision_bad"] else 0
        sup.step(t, DT, s, aux)
        if active: outputs_during.append(sup.outputs_on)
        t = round(t + DT, 4)
    fault_t = sup.t_fault
    restarted_auto = any(e[2] in ("PREHEAT", "DISPENSE") and e[3] != "START" and e[0] > TF for e in sup.log)
    return dict(version=version, case=name, detected=fault_t is not None, detect_time_s=fault_t,
                detect_delay_s=round(fault_t - TF, 2) if fault_t is not None else None,
                codes=";".join(c for c in sup.latched if c), root=sup.root,
                outputs_off_after_detect=not any(outputs_during[int(((fault_t or 1e9) - TF) / DT) + 2:]) if fault_t else False,
                reset_accepted_at=next((e[0] for e in sup.log if e[2] == "IDLE"), None),
                restart_by_START=any(e[3] == "START" for e in sup.log), auto_restart=restarted_auto,
                final_state=sup.state, log=" | ".join(f"{e[0]}:{e[1]}>{e[2]}({e[3]})" for e in sup.log))
OLD20 = ["blur", "comms", "degraded", "estop", "fan_stop", "filter_block", "flow_open", "flow_short", "heater_stuck", "held_reset",
         "marker_cover", "motor_jam", "power_loss", "prime_delay", "reboot", "relay_hot", "rtd_bias", "rtd_open", "rtd_range", "stuck"]
NEW = [k for k in inj.__code__.co_consts if False]
NEWT = ["N_compound_cooling", "N_heater_stuck_overtemp", "N_comms_vision", "N_guard_open", "N_guard_short_to_ground", "N_guard_a_short_then_open", "N_guard_a_open_wire", "N_supply_shortage",
        "N_reset_stuck", "N_power_restore", "N_reset_while_active", "N_start_without_reset", "N_edm_weld_at_reset", "N_estop_in_prime"]
base = pd.read_csv(os.path.join(ROOT, "data/design_inputs/baseline_v1/baseline_44.csv"))
COMP = ["C_estop_power_loss", "C_rtd_open_overtemp", "C_watchdog_comms", "C_motor_jam_shortage", "C_guard_open_estop",
        "C_cooling_relay_overtemp", "C_heater_mismatch_vision", "C_flow_short_relay_hot"]
EXPECT = {"C_estop_power_loss": "SUPPLY_LOSS", "C_rtd_open_overtemp": "RTD_OPEN", "C_watchdog_comms": "WATCHDOG_RESET", "C_motor_jam_shortage": "FEED_TIMEOUT",
          "C_guard_open_estop": "E_STOP", "C_cooling_relay_overtemp": "COOLING_FLOW_LOW", "C_heater_mismatch_vision": "OUTPUT_MISMATCH",
          "C_flow_short_relay_hot": "FLOW_SENSOR_SHORT"}
rows = []
for name in OLD20 + NEWT + COMP:
    for v in ("1.0", "2.0"):
        r = run(v, name)
        if name in OLD20:
            b = base[base.case_id == name].iloc[0]
            r.update(retained_reason=b.reason, retained_delay_s=b.detect_delay_s)
        if name in COMP:
            r.update(expected_root=EXPECT[name], root_ok=r["root"] == EXPECT[name], n_codes=len([c for c in r["codes"].split(";") if c]))
        rows.append(r); L.p({k: r[k] for k in ("version", "case", "detect_delay_s", "codes", "root", "reset_accepted_at", "auto_restart", "final_state")} | ({"retained": (r.get("retained_reason"), r.get("retained_delay_s"))} if name in OLD20 else {}))
write_csv("safety_v2_sil.csv", rows)
eq = {"FLOW_LOW": "COOLING_FLOW_LOW"}   # 보존 코드의 FLOW_LOW 는 냉각 유량 저하와 같은 조건 (이름만 다름)
summ = []
for v in ("1.0", "2.0"):
    old = [r for r in rows if r["version"] == v and r["case"] in OLD20]
    new = [r for r in rows if r["version"] == v and r["case"] in NEWT]
    match = sum(eq.get(r["retained_reason"], r["retained_reason"]) == (r["root"] or "") for r in old)
    dmatch = sum(r["detect_delay_s"] is not None and abs(r["detect_delay_s"] - r["retained_delay_s"]) <= 0.05 for r in old)
    summ.append(dict(version=v, old20_detected=sum(r["detected"] for r in old), old20_reason_match=match, old20_delay_match=dmatch,
                     new_detected=f'{sum(r["detected"] for r in new)}/{len(new)}',
                     composite_detected=f'{sum(r["detected"] for r in rows if r["version"] == v and r["case"] in COMP)}/{len(COMP)}',
                     composite_root_ok=f'{sum(bool(r.get("root_ok")) for r in rows if r["version"] == v and r["case"] in COMP)}/{len(COMP)}',
                     outputs_off_all=all(r["outputs_off_after_detect"] for r in rows if r["version"] == v and r["detected"]), auto_restart_any=any(r["auto_restart"] for r in rows if r["version"] == v),
                     multi_code_cases=sum(";" in r["codes"] for r in old + new)))
    L.p(summ[-1])
write_csv("safety_v2_summary.csv", summ)
