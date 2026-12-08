"""ISSUE-01: 1.0 열 플랜트·PI 를 중간고사 보고 응답에 맞춰 보정.
목표 (중간고사 보고서 p12, p18): 45→65 °C, 3 mm 마이카, PI 0–30 W
  63 °C 도달 78 s, 정착 114 s, 최대 오버슈트 0.118 °C (정상 오차 −0.011 °C, 외란 후 복귀 189 s 는 검증용)
미지수: 히터·셀 열용량 C_h, C_c, 히터–셀 열저항 R_hc, 중간고사 PI 이득 Kp, Ki (보고서에 없음 → 추정값임을 명시).
정상상태 총 열저항은 중간고사 유지 출력(10.387 W)으로 고정. 정착 판정 대역은 보고서에 없어 ±0.2 °C 로 가정.
"""
from common import *
import numpy as np
from scipy.optimize import minimize, differential_evolution
from thermoflow.thermal import ThermalPlant, PIBaseline, simulate_temperature, step_metrics
L = Log("calibrate_thermal.log")
TARGET = dict(t_reach_m2=78.0, t_settle=114.0, overshoot=0.118)
def run(x, noise=0.0, t_end=700):
    Ch, Cc, Rhc, Kp, Ki = np.exp(x)
    pl = ThermalPlant(3.0, C_h=Ch, C_c=Cc, R_hc=Rhc)
    c = PIBaseline(Kp=Kp, Ki=Ki, I0=pl.steady_power(45.0))
    o = simulate_temperature(c, pl, lambda t: 65.0, t_end=t_end, dt=0.1, T0=45.0, seed=1, sensor_noise=noise)
    return step_metrics(o, 45, 65), pl, c
def J(x):
    m, _, _ = run(x)
    if not np.isfinite(m["t_settle"]): return 1e3
    return ((m["t_reach_m2"] - 78) / 78) ** 2 + ((m["t_settle"] - 114) / 114) ** 2 + ((m["overshoot"] - 0.118) / 0.118) ** 2 * 0.5
bounds = [(np.log(5), np.log(400)), (np.log(5), np.log(400)), (np.log(0.05), np.log(3)), (np.log(0.3), np.log(20)), (np.log(0.001), np.log(0.5))]
de = differential_evolution(J, bounds, seed=3, maxiter=60, popsize=12, tol=1e-6, polish=False)
L.p("DE", np.round(np.exp(de.x), 4).tolist(), "J", de.fun)
best = minimize(J, de.x, method="Nelder-Mead", options=dict(maxiter=800, xatol=1e-5, fatol=1e-10))
L.p("polish", np.round(np.exp(best.x), 4).tolist(), "J", best.fun)
m, pl, c = run(best.x)
m_noise, _, _ = run(best.x, noise=0.02)
Ch, Cc, Rhc, Kp, Ki = np.exp(best.x)
L.p("best", dict(C_h=Ch, C_c=Cc, R_hc=Rhc, Kp=Kp, Ki=Ki), m, "with noise", m_noise)
write_json("thermal_calibration.json", dict(target=TARGET, params=dict(C_h=Ch, C_c=Cc, R_hc=Rhc, Kp=Kp, Ki=Ki, R_tot=pl.R_tot, loss_split=pl.loss_split),
           fitted_metrics=m, fitted_metrics_with_sensor_noise=m_noise, J=best.fun,
           note="C_h, C_c, R_hc, Kp, Ki 는 중간고사 응답에 맞춘 추정값(보고서에 원값 없음). 정착 대역 ±0.2 °C 가정."))
