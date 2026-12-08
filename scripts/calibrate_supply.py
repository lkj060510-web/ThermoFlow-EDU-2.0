"""ISSUE-01: 1.0 공급계 모델을 중간고사 보고 값에 맞춰 보정하고 MC2 가정으로 검증.
보정 목표 (중간고사 p13, p19): 1.0 초기 1 µL/min 첫 토출 222.52 s, 60 s 창 최대오차 40.964 % (300–900 s),
  25 µL/min 1.49 %; Rev D 명령 프라이밍 첫 토출 8.96 s.
검증 (보정에 쓰지 않음): MC2 가정 (축강성 600 N/mm, 정·동마찰 차 0.5 N, 백래시 0.01 mm + 프라이밍) → 1.62 s, 1.928 %.
미지수(보고서에 없음): 1.0 축강성 k, 마찰 차 ΔF, 백래시 b, 유체 컴플라이언스 C_f, 명령 프라이밍 거리. 1/4 마이크로스텝 가정.
"""
from common import *
import itertools
from dataclasses import replace
import numpy as np
from thermoflow.supply import HW_V1, SupplyCtrl, simulate_supply, window_error
L = Log("calibrate_supply.log")
rows = []
for k, dF, b, cf in itertools.product((120, 150, 180), (2.5, 3.0, 3.5), (0.03, 0.04), (5e-14, 2e-13, 8e-13)):
    hw = replace(HW_V1, k_Nmm=k, Fs=24.0 + dF, Fk=24.0, backlash_mm=b, C_f_m3Pa=cf)
    r1 = simulate_supply(hw, SupplyCtrl(), 1.0, t_end=900, dt=0.01, seed=3)
    e1, _ = window_error(r1, 1.0)
    r25 = simulate_supply(hw, SupplyCtrl(), 25.0, t_end=900, dt=0.01, seed=3)
    e25, _ = window_error(r25, 25.0)
    f1 = r1["first_dispense_s"] or 1e9
    J = ((f1 - 222.52) / 222.52) ** 2 + ((e1 - 40.964) / 40.964) ** 2 + ((e25 - 1.49) / 1.49) ** 2
    rows.append(dict(k_Nmm=k, dF_N=dF, backlash_mm=b, C_f=cf, first_s=round(f1, 2), err1_pct=round(e1, 3), err25_pct=round(e25, 3), J=round(J, 5)))
    L.p(rows[-1])
write_csv("supply_calibration_grid.csv", rows)
best = min(rows, key=lambda r: r["J"]); L.p("best", best)
hw = replace(HW_V1, k_Nmm=best["k_Nmm"], Fs=24.0 + best["dF_N"], Fk=24.0, backlash_mm=best["backlash_mm"], C_f_m3Pa=best["C_f"])
pr = []
for d in np.arange(0.0, 0.401, 0.005):
    r = simulate_supply(hw, SupplyCtrl(priming=True, prime_mode="command", prime_dist_mm=float(d)), 1.0, t_end=300, dt=0.01, seed=3)
    pr.append((float(d), r["first_dispense_s"] or 1e9))
dbest = min(pr, key=lambda x: abs(x[1] - 8.96)); L.p("prime dist", dbest)
rD = simulate_supply(hw, SupplyCtrl(priming=True, prime_mode="command", prime_dist_mm=dbest[0]), 1.0, t_end=900, dt=0.01, seed=3)
eD, _ = window_error(rD, 1.0)
mc2 = replace(hw, name="MC2", k_Nmm=600.0, Fs=24.5, Fk=24.0, backlash_mm=0.01)
r = simulate_supply(mc2, SupplyCtrl(priming=True, prime_mode="command", prime_dist_mm=dbest[0]), 1.0, t_end=900, dt=0.01, seed=3)
e, _ = window_error(r, 1.0)
val = dict(revD_first_s=rD["first_dispense_s"], revD_err1_pct=eD, midterm_revD=(8.96, 40.964),
           mc2_first_s=r["first_dispense_s"], mc2_err1_pct=e, midterm_mc2=(1.62, 1.928))
L.p("validation", val)
write_json("supply_calibration.json", dict(best=best, prime_dist_mm=dbest[0], prime_first_s=dbest[1], validation=val,
           note="k, ΔF, 백래시, C_f, 프라이밍 거리는 중간고사 보고 값에 맞춘 추정값(실측 아님). MC2 값은 보정에 쓰지 않은 독립 검증."))
