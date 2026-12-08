"""F07/F08 보완 검증: (1) 최적 범프 후보 재검증 — 탐색에 쓰지 않은 시드 4개와 더 촘촘한 격자(dx 0.3 mm)로 기준·상위 Pareto 해 재계산,
(2) 가중치 민감도 — 목적 가중치 단체(simplex) 전체에서 최적안이 유지되는 비율, (3) 추천기 민감도 — 사용자 제약을 정의 범위 안에서 바꿔
추천 조건이 어떻게 바뀌는지와 '만족 조건 없음' 처리, (4) 추천 조건 독립 확인 — 추천된 조건을 독립 시드로 다시 시뮬레이션. 모두 시뮬레이션."""
from common import *
import itertools, json, csv
from multiprocessing import Pool
import numpy as np, pandas as pd
from thermoflow.geometry import CellGeometry
from thermoflow.optimize import evaluate_geometry, pareto_front, score_rows, recommend, Constraints
from thermoflow.hs2d import simulate_hs2d
L = Log("optimization_verification.log")
rows = [r for r in csv.DictReader(open(os.path.join(RES, "opt_bump_array.csv"), encoding="utf-8-sig"))]
for r in rows:
    for k in ("t_fill_s", "void_pct", "skew_mm", "score", "d_mm", "pitch_mm", "h_b_um", "gap_um"): r[k] = float(r[k]) if r[k] not in ("", "nan") else np.nan
    r["pareto"] = r["pareto"] == "True"
par = sorted([r for r in rows if r["pareto"]], key=lambda r: r["score"])[:5]
base = next(r for r in rows if r["label"].startswith("CAD-") and "inline" in r["label"])
def geom(r): return CellGeometry(gap_um=100.0, array=r["array"], bump_d_mm=r["d_mm"], pitch_mm=r["pitch_mm"], bump_h_um=r["h_b_um"])
def ev(args):
    r, dx = args
    return dict(label=r["label"], dx_mm=dx, **{k: v for k, v in evaluate_geometry(geom(r), T=45.0, dx_mm=dx, seeds=(11, 12, 13, 14)).items() if k in ("t_fill_s", "void_pct", "skew_mm")})
if __name__ == "__main__":
    # (1) 재검증
    cand = [base] + par
    with Pool(4) as p: rv = p.map(ev, [(r, dx) for r in cand for dx in (0.4, 0.3)])
    for x in rv:
        o = next(r for r in cand if r["label"] == x["label"]); x.update(search_t_fill_s=round(o["t_fill_s"], 2), search_void_pct=o["void_pct"], search_skew_mm=o["skew_mm"]); L.p(x)
    write_csv("opt_reverification.csv", rv)
    # (2) 가중치 민감도
    keep = {}; n = 0
    for wt in np.arange(0, 1.01, 0.1):
        for wv in np.arange(0, 1.01 - wt, 0.1):
            ws = 1 - wt - wv
            if ws < -1e-9: continue
            sc = score_rows(rows, w=(wt, wv, ws)); pf = [i for i, r in enumerate(rows) if r["pareto"]]
            b = rows[min(pf, key=lambda i: sc[i])]["label"]; keep[b] = keep.get(b, 0) + 1; n += 1
    ws_rows = [dict(best_label=k, n_weight_sets=v, share_pct=round(v / n * 100, 1)) for k, v in sorted(keep.items(), key=lambda kv: -kv[1])]
    for w in ws_rows: L.p("weights", w)
    write_csv("opt_weight_sensitivity.csv", ws_rows)
    # (3) 추천기 민감도: opt_void_table 을 다시 읽어 void_table 재구성
    vt_rows = list(csv.DictReader(open(os.path.join(RES, "opt_void_table.csv"), encoding="utf-8-sig")))
    tplain = {float(r["gap_um"]): float(r["t_fill_s"]) for r in vt_rows if r["key"] == "plain"}
    best = json.load(open(os.path.join(RES, "opt_bump_best.json")))["best"]
    from thermoflow.interfaces import cells_from_cad_geometry
    CAD = {c.array: c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
    G = {"baseline": CAD["inline"], "best": CellGeometry(array=best["array"], bump_d_mm=best["d_mm"], pitch_mm=best["pitch_mm"], bump_h_um=best["h_b_um"])}
    vt = {(int(float(r["gap_um"])), r["key"]): (float(r["void_pct"]), G[r["key"]].with_(gap_um=float(r["gap_um"])), float(r["t_fill_s"]) / tplain[float(r["gap_um"])])
          for r in vt_rows if r["key"] != "plain"}
    srows = []
    for vmax, tmax, rmax, cmax in itertools.product((2.0, 2.5, 3.0, 4.0), (45.0, 55.0, 65.0), (150.0, 260.0), (60.0, 300.0)):
        _, rec, why = recommend(vt, Constraints(void_max_pct=vmax, T_max=tmax, resin_max_uL=rmax, cycle_max_s=cmax))
        srows.append(dict(void_max_pct=vmax, T_max_C=tmax, resin_max_uL=rmax, cycle_max_s=cmax,
                          rec=(f"{rec['array']} g{rec['gap_um']} {rec['T_C']}°C Q{rec['Q_uLmin']} V0 {rec['V0_uL']}" if rec else "만족 조건 없음"),
                          cycle_s=rec["cycle_s"] if rec else None, void_pct=rec["void_pct"] if rec else None))
    write_csv("recommend_sensitivity.csv", srows)
    L.p("recommend sensitivity", pd.DataFrame(srows).rec.value_counts().to_dict())
    # (4) 독립 확인: 기본 제약 추천 조건을 독립 시드 4개로 재계산
    rec = json.load(open(os.path.join(RES, "recommend_result.json")))["best"]
    g = G[rec["array"]].with_(gap_um=float(rec["gap_um"]))
    ind = []
    for s in (21, 22, 23, 24):
        r = simulate_hs2d(g, T_of_t=lambda t: rec["T_C"], dx_mm=0.4, theta_sigma_deg=6.0, seed=s)
        ind.append(dict(seed=s, t_fill_s=round(r.t_complete, 2) if r.t_complete else None, void_pct=round(float(r.void_ratio[-1]) * 100, 2)))
        L.p("independent", ind[-1])
    write_csv("recommend_independent_check.csv", ind)
    L.p("done")
