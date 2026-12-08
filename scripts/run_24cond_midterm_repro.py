"""ISSUE-02: 중간고사 24조건 결과(18 완료 / 6 공급 제한 / 0 조기 종료) 재현 시도와 미보고 파라미터 민감도.
중간고사 종료 기준: 물리 전면 20 mm 도달 + 유효 영상 8 프레임. 1.0 모델(1D x² 법칙 + 1.0 공급계, 프라이밍 없음).
미보고 값: 저장부 최소 체적 V_min(흡입 불가 잔량), 판정 창(window). 두 값을 격자로 바꿔 완료 수를 기록한다."""
from common import *
import itertools
from thermoflow.process import flow_1d_midterm, supply_curve, CellGeometry
L = Log("run_24cond_midterm_repro.log")
conds = list(itertools.product((100, 200, 300), (45, 65), (1, 25), (65, 225)))
curves = {Q: supply_curve("1.0", Q, t_end=2000) for Q in (1, 25)}
rows = []
for Vmin, win in itertools.product((5, 15, 25, 30, 35, 40, 45), (300, 600, 900, 1200)):
    inc = []
    for gap, T, Q, V0 in conds:
        t, _, r = flow_1d_midterm(CellGeometry(gap_um=float(gap)), T, curves[Q][0], V0, t_end=win, V_min=Vmin)
        if t is None: inc.append(f"{gap}/{T}/{Q}/{V0}")
    rows.append(dict(V_min_uL=Vmin, window_s=win, completed=24 - len(inc), incomplete=len(inc), incomplete_conds=";".join(inc)))
    L.p(rows[-1])
write_csv("midterm_24cond_sensitivity.csv", rows)
match = [r for r in rows if r["completed"] == 18]
L.p("18/6 를 주는 (V_min, window) 조합:", [(r["V_min_uL"], r["window_s"]) for r in match])
# 기준 설정 (V_min 5 µL, 600 s) 상세표
det = []
for gap, T, Q, V0 in conds:
    t, _, r = flow_1d_midterm(CellGeometry(gap_um=float(gap)), T, curves[Q][0], V0, t_end=600, V_min=5.0)
    det.append(dict(gap_um=gap, T_C=T, Q_uLmin=Q, V0_uL=V0, t_fill_from_supply_s=round(t, 2) if t else None, result=r))
write_csv("midterm_24cond_repro_detail.csv", det)
L.p("anchor (45 °C, 25 µL/min, 225 µL) 20 mm 도달:", [(d["gap_um"], d["t_fill_from_supply_s"]) for d in det if d["T_C"] == 45 and d["Q_uLmin"] == 25 and d["V0_uL"] == 225],
    "중간고사: 100 25.02 / 200 12.54 / 300 8.36 s (프레임 확인 0.8 s 포함 여부 미보고)")
