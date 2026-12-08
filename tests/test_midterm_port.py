"""중간고사 보존 모델 포팅이 보존 결과와 같은지 (보고서 p12/p13/p18/p19 값)."""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
from thermoflow.thermal_midterm import LegacyPI, ModelFollowPI, simulate_midterm, midterm_metrics, MidtermPlant
from thermoflow.supply_midterm import run_supply

def test_legacy_temperature_matches_midterm():
    m = midterm_metrics(simulate_midterm(LegacyPI(), "loss"), "loss")
    assert m["rise_to_63_s"] == 78 and m["settle_s"] == 114 and m["recovery_after_loss_s"] == 189
    assert abs(m["overshoot_C"] - 0.118) < 1e-3 and abs(m["steady_error_C"] + 0.011) < 1e-3

def test_handoff_plant_equals_builtin():
    a, b = MidtermPlant.from_handoff(), MidtermPlant()
    assert a.gain == b.gain and a.tau == b.tau

def test_legacy_supply_matches_midterm():
    r1, r25 = run_supply("1.0", 1), run_supply("1.0", 25)
    assert abs(r1["first_s"] - 1.62) < 1e-6 and abs(r1["max_60s_err_pct"] - 1.928) < 1e-3
    assert abs(r25["max_60s_err_pct"] - 0.0672) < 1e-3

def test_v2_temperature_robust():
    for case, gs in (("nominal", 1.0), ("loss", 1.0), ("nominal", 0.8), ("nominal", 1.2)):
        m = midterm_metrics(simulate_midterm(ModelFollowPI(), case, plant=MidtermPlant(gain_scale=gs)), case)
        assert m["overshoot_C"] <= 0.2 and m["settle_s"] < 114
    m = midterm_metrics(simulate_midterm(ModelFollowPI(), "loss"), "loss")
    assert m["loss_max_dev_C"] < 0.5
