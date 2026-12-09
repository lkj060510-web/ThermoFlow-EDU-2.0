import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src")); sys.path.insert(0, os.path.join(ROOT, "validation", "scripts"))
from thermoflow.safety_v2 import root_cause, pick_v1, checks, NOMINAL

def test_nominal_no_fault():
    assert checks(dict(NOMINAL), dict(state="DISPENSE")) == []

def test_v1_single_code_priority_matches_retained():
    assert pick_v1(["COOLING_FLOW_LOW", "RELAY_TEMP_HIGH"]) == "RELAY_TEMP_HIGH"

def test_root_cause_rules():
    assert root_cause(["RELAY_TEMP_HIGH", "COOLING_FLOW_LOW"]) == "COOLING_FLOW_LOW"
    assert root_cause(["OVERTEMP", "OUTPUT_MISMATCH"]) == "OUTPUT_MISMATCH"
    assert root_cause(["VISION_INVALID", "COMMS"]) == "COMMS"

def test_guard_only_when_active_state():
    s = dict(NOMINAL, guard_open=True)
    assert "GUARD_OPEN" in checks(s, dict(state="DISPENSE")) and "GUARD_OPEN" not in checks(s, dict(state="IDLE"))
