"""F07 범프 배열 최적화 + F08 자동 공정 조건 추천. 실행: python validation/scripts/bump_optimization_and_recommendation.py"""
from common import *
import numpy as np
from thermoflow.geometry import CellGeometry
from thermoflow.optimize import bump_candidates, evaluate_geometry, pareto_front, score_rows, recommend, Constraints

L = Log("run_optimize.log")
import csv as _csv
REUSE = os.environ.get("REUSE") == "1" and os.path.exists(os.path.join(RES, "opt_bump_array.csv"))
import json as _json
from multiprocessing import Pool
from thermoflow.interfaces import cells_from_cad_geometry
CAD = {c.array: c for c in cells_from_cad_geometry(_json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
GAP0 = 100.0    # 최적화 간극: h_b/h 가 가장 큰(0.65) 최악 조건
cands = bump_candidates(GAP0, N_min=25)
cad_base = [CAD["inline"].with_(gap_um=GAP0), CAD["staggered"].with_(gap_um=GAP0)]
def _ev(g):
    return evaluate_geometry(g, T=45.0, dx_mm=0.4, seeds=(1, 2))
L.p("candidates", len(cands), "reuse" if REUSE else "")
rows = []
if REUSE:
    for r in _csv.DictReader(open(os.path.join(RES, "opt_bump_array.csv"), encoding="utf-8-sig")):
        rows.append({k: (float(v) if k in ("gap_um", "d_mm", "pitch_mm", "phi", "t_fill_s", "void_pct", "skew_mm") else (int(v) if k == "n_bumps" else v))
                     for k, v in r.items() if k not in ("pareto", "score")})
else:
    with Pool(3) as pool:
        rows = pool.map(_ev, cad_base + cands)
    for r in rows[:2]: r["label"] = "CAD-" + r["label"]
    for r in rows: L.p(r)
pf = pareto_front(rows)
sc = score_rows(rows)
for i, r in enumerate(rows):
    r["pareto"] = i in pf; r["score"] = round(float(sc[i]), 4)
base_label = "CAD-" + cad_base[0].label()
best = min((r for r in rows if r["pareto"]), key=lambda r: r["score"])
L.p("BEST", best)
write_csv("opt_bump_array.csv", rows)
baseline = next(r for r in rows if r["label"] == base_label)
write_json("opt_bump_best.json", dict(best=best, baseline=baseline, weights=dict(t_fill=0.4, void=0.4, skew=0.2), N_min=25, gap_um=GAP0,
           note="기준 = 설계 입력 MC4 파생 CAD 배열(inline d1.3 p3.5 h65, 25개). 2D Hele-Shaw 국부 간극 모델, θ 분산 6°, 시드 2개 평균. 시뮬레이션."))
# 그림 Pareto
fig, ax = plt.subplots(figsize=(7, 5))
for arr, m in (("inline", "s"), ("staggered", "^")):
    sel = [r for r in rows if r["array"] == arr]
    scp = ax.scatter([r["t_fill_s"] for r in sel], [r["void_pct"] for r in sel], c=[r["skew_mm"] for r in sel], marker=m, cmap="viridis", s=50, label=arr, vmin=0, vmax=max(r["skew_mm"] for r in rows))
P_ = sorted([rows[i] for i in pf], key=lambda r: r["t_fill_s"])
ax.plot([r["t_fill_s"] for r in P_], [r["void_pct"] for r in P_], "r--", lw=1, label="Pareto 해(3목적 비지배)")
ax.scatter([baseline["t_fill_s"]], [baseline["void_pct"]], s=200, facecolors="none", edgecolors="k", label="CAD 기준 (inline d1.3 p3.5 h65)")
ax.scatter([best["t_fill_s"]], [best["void_pct"]], s=250, marker="*", c="red", label=f"추천 {best['label']}")
plt.colorbar(scp, label="선단 비대칭 [mm]")
ax.set(xlabel="충전 완료 시간 [s]", ylabel="보이드 투영 면적률 [%]", title="범프 배열 다목적 최적화 (100 µm, 45 °C, 2D 국부간극 솔버, 시뮬레이션)")
ax.grid(alpha=.3); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(os.path.join(FIG, "opt_pareto.png")); plt.close(fig)

# 간극별 결함률 테이블 (추천/기준/plain)
cand_geoms = {"plain": CellGeometry(array="plain"), "baseline": CAD["inline"],
              "best": CellGeometry(array=best["array"], bump_d_mm=best["d_mm"], pitch_mm=best["pitch_mm"], bump_h_um=best["h_b_um"])}
vt = {}; vrows = []
jobs = [(gap, k, g.with_(gap_um=gap)) for gap in (100.0, 200.0, 300.0) for k, g in cand_geoms.items()]
with Pool(3) as pool:
    res = pool.map(_ev, [j[2] for j in jobs])
tplain = {gap: r["t_fill_s"] for (gap, k, _), r in zip(jobs, res) if k == "plain"}
for (gap, k, gg), r in zip(jobs, res):
    if k != "plain":     # I/O 요구(범프 ≥ 25개)를 만족하는 배열만 추천 대상
        vt[(int(gap), k)] = (r["void_pct"], gg, r["t_fill_s"] / tplain[gap])
    vrows.append(dict(key=k, **r)); L.p("gap table", vrows[-1])
write_csv("opt_void_table.csv", vrows)
# F08 추천
allrows, rec, why = recommend(vt, Constraints())
write_csv("recommend_all.csv", allrows)
feas = [r for r in allrows if r["feasible"]]
L.p("recommend feasible", len(feas), "/", len(allrows)); L.p("BEST", rec); L.p(why)
# 제약 강화 시: strict = 만족 조건 없음 시연, tight = 온도·사이클 상한을 낮춰도 추천이 나오는 경우
allrows2, rec2, why2 = recommend(vt, Constraints(void_max_pct=0.5, cycle_max_s=200))
L.p("strict:", rec2, why2)
allrows3, rec3, why3 = recommend(vt, Constraints(T_max=40.0, cycle_max_s=60.0))
L.p("tight demo:", rec3, why3)
write_csv("recommend_tight_demo.csv", allrows3)
write_json("recommend_result.json", dict(best=rec, reason=why, n_feasible=len(feas), n_total=len(allrows),
                                         tight_case=dict(constraints="T ≤ 40 °C, cycle ≤ 60 s", best=rec3, message=why3),
                                         strict_case=dict(constraints="void ≤ 0.5 %, cycle ≤ 200 s", best=rec2, message=why2),
                                         top10=sorted(feas, key=lambda r: (r["cycle_s"], r["void_pct"]))[:10]))
L.p("done")
