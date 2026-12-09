"""통합 공정 시뮬레이션 (예열 → 프라이밍 → 공급·충전) — 24조건 기준 시험용.

(a) '1.0 재현': 1D Washburn(γcosθ 상수) + 1.0 공급계(stick-slip, 프라이밍 없음) + 1.0 PI — 중간고사 모델 구조
(b) '1.0 설계 @ 2.0 모델': 같은 1.0 설계를 2D Hele-Shaw·온도의존 물성 모델로 평가 (모델 변화와 설계 변화를 분리)
(c) '2.0': 2D 모델 + 2.0 공급계(1/16 µstep, 예압, 압력 프라이밍) + 공급 부족 피드백 + PI+FF+AW
충전 판정 창: 공급 시작 후 600 s (중간고사 통합시험과 같은 '시간 내 완료' 판정).
"""
from __future__ import annotations
import math
import numpy as np
from .geometry import CellGeometry
from .materials import DEFAULT_FLUID, MIDTERM_GAMMA_COS
from .thermal import ThermalPlant, PIBaseline, PI2, simulate_temperature, step_metrics
from .supply import HW_V1, HW_V2, SupplyCtrl, simulate_supply
from .hs2d import simulate_hs2d

FILL_WINDOW = 600.0
# ISSUE-02: 중간고사 18/6 을 재현하는 미보고 파라미터 (validation/scripts/reproduce_v1_24_conditions.py 민감도 결과).
# 보존 코드 재실행(설계 입력 baseline_44) 의 65 µL 조건 공급량(35.4/75.3/115.0 µL)에서 저장부 사용 가능량 ≈ 5 µL → V_min 60 µL. 세 모드에 같게 적용.
V_MIN_RES = 60.0

def preheat(version, T_set, mica=3.0):
    pl = ThermalPlant(mica)
    c = PI2() if version == "2.0" else PIBaseline(I0=0.0)
    o = simulate_temperature(c, pl, lambda t: T_set, t_end=2400, dt=0.1, seed=5)   # 1.0 냉간 65 °C 는 900 s 안에 정착하지 못함 (ISSUE-02)
    t, T = o["t"], o["T_cell"]
    ok = np.abs(T - T_set) < 0.3
    # 10 s 연속 ±0.3 °C 를 처음 만족하는 시각
    win = int(10 / 0.1); t_st = None
    run = 0
    for i, v in enumerate(ok):
        run = run + 1 if v else 0
        if run >= win:
            t_st = float(t[i]); break
    over = float(max(0.0, T.max() - T_set))
    return t_st, over

def supply_curve(version, Q, t_end=FILL_WINDOW + 400):
    hw = HW_V2 if version == "2.0" else HW_V1
    # 1.0: 중간고사 공급계 (프라이밍 없음 → 첫 토출 ≈ 222.5 s), 2.0: 압력센서 기반 프라이밍
    ct = SupplyCtrl(priming=(version == "2.0"))
    r = simulate_supply(hw, ct, Q, t_end=t_end, dt=0.01, seed=2)
    t, q = r["t"], r["Q_out"]
    tp = r["first_dispense_s"] or 0.0
    # 60 s 이동평균 없이 실시간 토출량 사용 (stick-slip 맥동 포함)
    def f(tt, _t=t, _q=q, _tp=tp):
        return float(np.interp(tt + _tp, _t, _q))
    return f, tp

FRAME_CONFIRM_S = 8 / 10.0   # 중간고사 종료 기준: 20 mm 도달 + 유효 영상 8 프레임 (10 fps 가정 → 0.8 s)

def flow_1d_midterm(geom, T, Qf, V0, t_end=FILL_WINDOW, V_min=5.0, dt=0.02):
    """중간고사 구조: x² 법칙(γcosθ 상수, μ(T) 적용) + 개방 저장부 질량수지.
    ISSUE-02: draft1 은 x0=50 µm 에서 명시적 오일러로 첫 스텝이 수 mm 튀는 오류가 있었다(300 µm·65 °C 0.4 s).
    모세관 구간은 x dx = K dt 를 스텝마다 해석적으로 적분한다 (K = γcosθ·h / 6μ).
    저장부가 V_min 이하이면 전면 유량은 공급 유량으로 제한된다(공급 제한)."""
    h = geom.h; W = geom.W_mm * 1e-3; L = geom.L_mm * 1e-3
    mu = DEFAULT_FLUID.viscosity(T)
    K = MIDTERM_GAMMA_COS * h / (6 * mu)
    x = 0.0; V = V0; t = 0.0; limited = False
    to_uL = W * h * 1e9                      # m 전진 → µL
    while t < t_end:
        Qs = Qf(t)
        x_cap = math.sqrt(x * x + 2 * K * dt)            # 모세관 구동 전진
        dV_cap = (x_cap - x) * to_uL
        avail = max(0.0, V - V_min) + Qs * dt / 60
        if dV_cap > avail:                               # 공급 제한
            limited = True
            x += avail / to_uL; V = V_min
        else:
            x = x_cap; V = V - dV_cap + Qs * dt / 60
        t += dt
        if x >= L:
            return t + FRAME_CONFIRM_S, 0.0, "filled" + (" (공급 제한 구간 있음)" if limited else "")
    return None, 0.0, f"incomplete: 공급 제한 (x={x*1e3:.2f} mm)" if limited else f"incomplete (x={x*1e3:.2f} mm)"

def run_condition(gap, T, Q, V0, mode, array="plain", dx=0.4, V_min=V_MIN_RES, window=FILL_WINDOW):
    geom = CellGeometry(gap_um=float(gap), array=array)
    version = "2.0" if mode == "2.0" else "1.0"
    t_pre, over = preheat(version, T)
    Qf, t_prime = supply_curve(version, Q)
    if mode == "1.0-reproduce":
        t_fill, void, reason = flow_1d_midterm(geom, T, Qf, V0, t_end=window, V_min=V_min)
        filled = t_fill is not None
    else:
        if mode == "2.0":
            # 공급 부족 피드백: 저장부 30 µL 미만이면 유량 상향 (상한 100 µL/min, 1차 지연 2 s 근사)
            def Qfb(t, V, _Q=Q):
                return min(100.0, _Q + max(0.0, (V_min + 25.0) - V) * 2.0)
            qfun = Qfb
        else:
            def qfun(t, V, _f=Qf):
                return _f(t)
        r = simulate_hs2d(geom, T_of_t=lambda t: T, Q_supply_of_t=qfun, V0_uL=V0, dx_mm=dx, theta_sigma_deg=6.0, seed=3, t_end=window, V_min_uL=V_min)
        filled = r.t_complete is not None
        t_fill = (r.t_complete + FRAME_CONFIRM_S) if filled else None; void = float(r.void_ratio[-1] * 100) if len(r.void_ratio) else 0.0
        reason = "filled" if filled else f"incomplete (fill {r.fill_ratio[-1]*100:.1f} %)"
    cycle = (t_pre or math.nan) + t_prime + (t_fill if filled else FILL_WINDOW)
    return dict(gap_um=gap, T_C=T, Q_uLmin=Q, V0_uL=V0, mode=mode, t_preheat_s=round(t_pre, 1) if t_pre else None,
                overshoot_C=round(over, 3), t_prime_s=round(t_prime, 2), filled=filled,
                t_fill_s=round(t_fill, 2) if filled else None, cycle_s=round(cycle, 1), void_pct=round(void, 3), reason=reason)
