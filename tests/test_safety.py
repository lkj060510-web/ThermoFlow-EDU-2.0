"""안전 상태기계 시험 — 감시형 리셋, 자동 재기동 금지, 리셋 고착."""
from thermoflow.safety import SafetyV2, Inputs

def run(sv, seq):
    t = 0.0
    for dt, u in seq:
        n = int(round(dt / 0.05))
        for _ in range(n):
            sv.step(t, u); t += 0.05
    return sv

def boot():
    return run(SafetyV2(), [(1.0, Inputs())])

def test_boot_to_idle_no_autostart():
    sv = boot()
    assert sv.state == "IDLE"

def test_estop_latches_and_needs_monitored_reset():
    sv = boot()
    run(sv, [(0.2, Inputs(start=True)), (0.2, Inputs())])
    assert sv.state == "PREHEAT"
    run(sv, [(0.2, Inputs(estop=True))])
    assert sv.state == "FAULT"
    run(sv, [(0.5, Inputs())])                     # 원인 해소만으로 복귀하면 안 됨
    assert sv.state == "FAULT"
    run(sv, [(0.2, Inputs(reset=True)), (0.2, Inputs())])
    assert sv.state == "IDLE"                     # 복귀 후 새 START 필요
    run(sv, [(1.0, Inputs())])
    assert sv.state == "IDLE"

def test_reset_held_during_fault_does_not_clear():
    sv = boot()
    run(sv, [(0.2, Inputs(estop=True, reset=True)), (0.5, Inputs(reset=True))])
    assert sv.state == "FAULT"

def test_reset_stuck_detected():
    sv = boot()
    run(sv, [(6.5, Inputs(reset=True))])
    assert sv.state == "FAULT" and "RESET_STUCK" in sv.latched

def test_heater_and_motor_off_in_fault():
    sv = boot()
    run(sv, [(0.2, Inputs(start=True)), (0.2, Inputs())])
    assert sv.outputs()["heater_enable"]
    run(sv, [(0.2, Inputs(lid_open=True))])      # 인터록은 운전 중(PREHEAT~DISPENSING)에만 무장
    out = sv.outputs()
    assert sv.state == "FAULT"
    assert not any(v for k, v in out.items() if k in ("heater_enable", "motor_enable"))

def test_lid_open_in_idle_is_allowed():
    sv = boot()
    run(sv, [(0.5, Inputs(lid_open=True))])
    assert sv.state == "IDLE"
    run(sv, [(0.2, Inputs(lid_open=True, start=True))])
    assert sv.state == "IDLE"                     # 커버 열린 상태에서는 START 거부
