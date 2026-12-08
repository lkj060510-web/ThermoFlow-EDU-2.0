"""p1–p4 를 잇고, 결과 CSV 에서 표를 채운다 (손으로 옮겨 적지 않음)."""
import csv, os
R = os.path.join(os.path.dirname(__file__), "..", "..", "results")
txt = "".join(open(os.path.join(os.path.dirname(__file__), f"p{i}.md"), encoding="utf-8").read() for i in range(1, 5))
p = os.path.join(R, "mu_calibration.csv")
if os.path.exists(p):
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
    t = ["| 보정 영상 조건 | 추적 점 | k̂ | k_true | k 오차 |", "|---|---|---|---|---|"]
    for r in rows:
        if r["step"] == "calibration":
            t.append(f"| {r['cond']} | {r['n_points']} | {r['k_hat'] or '보정 보류'} | {r['k_true']} | {(r['k_err_pct'] + ' %') if r['k_err_pct'] else '—'} |")
    t += ["", "| 구분 | 셀 | 온도 | 실제 완료 | 보정 전 예측 (오차) | 보정 후 예측 (오차) |", "|---|---|---|---|---|---|"]
    for r in rows:
        if r["step"] == "prediction":
            t.append(f"| {'보정 조건' if r['split'] == 'cal' else '독립 조건'} | {r['cell']} | {float(r['T_C']):.0f} °C | {r['t_true_s']} s | {r['t_pred_uncal_s']} s ({r['err_uncal_pct']} %) | {r['t_pred_cal_s']} s ({r['err_cal_pct']} %) |")
    tab = "\n".join(t) + "\n\n표 성격: [합성] 영상, [가정] k_true, [시뮬] 충전 시간. 원자료 `results/mu_calibration.csv`."
else:
    tab = "**(계산 미완료)**"
print(txt.replace("MU_TABLE", tab))
