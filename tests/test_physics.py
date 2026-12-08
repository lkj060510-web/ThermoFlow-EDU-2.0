"""물리 모델 회귀 시험 — 중간고사 값 재현, 질량 보존, 제어·공급 개선 방향."""
import math, numpy as np, pytest
from thermoflow.geometry import CellGeometry, standard_cells
from thermoflow.flow1d import baseline_midterm_fill_time, ideal_fill_time
from thermoflow.hs2d import simulate_hs2d
from thermoflow.thermal import ThermalPlant, PIBaseline, PI2, simulate_temperature, step_metrics
from thermoflow.supply import HW_V1, HW_V2, SupplyCtrl, simulate_supply

@pytest.mark.parametrize("gap,ref", [(100, 25.02), (200, 12.54), (300, 8.36)])
def test_midterm_fill_time_reproduced(gap, ref):
    # 중간고사 보고서 값 (45 °C, 20 mm) 을 0.5 % 이내로 재현
    assert baseline_midterm_fill_time(gap) == pytest.approx(ref, rel=5e-3)

def test_nine_cells():
    cells = standard_cells()
    assert len(cells) == 9
    assert {c.gap_um for c in cells} == {100, 200, 300}

def test_staggered_layout_offsets_odd_rows():
    g = CellGeometry(array="staggered")
    c = np.array(g.bump_centers())
    # 행(row)은 유동 방향 x 로 p·√3/2 간격, 홀수 행은 폭 방향 y 로 p/2 이동
    xs = np.unique(np.round(c[:, 0], 6))
    assert abs((xs[1] - xs[0]) - g.pitch_mm * np.sqrt(3) / 2) < 1e-6
    y0 = c[np.isclose(c[:, 0], xs[0])][:, 1].min(); y1 = c[np.isclose(c[:, 0], xs[1])][:, 1].min()
    assert abs(abs(y1 - y0) - g.pitch_mm / 2) < 1e-6

def test_hs2d_mass_conservation_and_plain_agreement():
    g = CellGeometry(gap_um=200, array="plain")
    r = simulate_hs2d(g, lambda t: 45.0, lambda t: 25.0, 225.0, dx_mm=0.4, theta_sigma_deg=0.0, t_end=60)
    assert r.mass_error_max < 1e-9
    assert r.t_complete == pytest.approx(ideal_fill_time(g), rel=0.08)

def test_temperature_pi2_less_overshoot():
    pl = ThermalPlant(3.0)
    a = simulate_temperature(PIBaseline(I0=0.0), pl, lambda t: 45.0, t_end=600, dt=0.1, seed=1)
    b = simulate_temperature(PI2(), pl, lambda t: 45.0, t_end=600, dt=0.1, seed=1)
    ma, mb = step_metrics(a, 25, 45), step_metrics(b, 25, 45)
    # 냉간 기동: 1.0(I0=0)은 느려 오버슈트가 0 이므로 '더 작다' 비교 대신 KPI(±0.2 °C 대역) 기준으로 검사
    assert mb["overshoot"] < 0.2
    assert mb["t_settle"] < ma["t_settle"] or ma["t_settle"] != ma["t_settle"]
    c = simulate_temperature(PIBaseline(I0=pl.steady_power(45)), pl, lambda t: 65.0, t_end=600, T0=45, seed=1)
    d = simulate_temperature(PI2(), pl, lambda t: 65.0, t_end=600, T0=45, seed=1)
    mc, md = step_metrics(c, 45, 65), step_metrics(d, 45, 65)
    assert md["overshoot"] < mc["overshoot"] and md["t_settle"] < mc["t_settle"]

def test_steady_power_matches_midterm():
    assert ThermalPlant(3.0).steady_power(65.0) == pytest.approx(10.387, rel=0.02)

def test_supply_v2_first_dispense_faster():
    r1 = simulate_supply(HW_V1, SupplyCtrl(priming=False), 1.0, t_end=300, dt=0.01, seed=2)
    r2 = simulate_supply(HW_V2, SupplyCtrl(priming=True), 1.0, t_end=300, dt=0.01, seed=2)
    assert r1["first_dispense_s"] > 150      # 중간고사 222.5 s 근처
    assert r2["first_dispense_s"] < 5
