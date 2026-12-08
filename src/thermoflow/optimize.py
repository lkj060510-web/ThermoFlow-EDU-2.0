"""범프 배열 최적화(F07) 및 자동 공정 조건 추천(F08).

F07: 2D Hele-Shaw 솔버를 실제로 실행하여 배열(inline/staggered) × 직경 × 피치 후보를 평가하고
     (충전시간, 결함률=보이드 투영면적, 선단 비대칭) 3목적 Pareto 해를 구한다.
     제약: 범프 수 ≥ N_min (I/O 밀도 요구), d < 0.95·pitch, 범프 간 최소 간격 ≥ 0.3 mm (가공성).
F08: 온도·간극·유량·초기 저장량·배열 조합을 1D 모델(공급·온도 포함)로 계산하고,
     2D 결과의 결함률을 조회하여 품질·안전 제약을 적용, 사이클 시간 최소 조건을 추천한다.
"""
from __future__ import annotations
import itertools, math
from dataclasses import dataclass, asdict
import numpy as np
from .geometry import CellGeometry
from .hs2d import simulate_hs2d
from .flow1d import simulate_flow1d
from .thermal import ThermalPlant

def bump_candidates(gap_um=100.0, N_min=25, min_clear_mm=0.3, heights=(25.0, 45.0, 65.0)):
    """Codex MC4 파생 CAD 계열(부분 높이 범프)의 설계 공간. 기준 = d 1.3, p 3.5, h_b 65 µm, 25개.
    제약: 범프 수 ≥ N_min (CAD 기준 배열과 같은 I/O 수), d < 0.95·p, 범프 간 간격 ≥ 0.3 mm, h_b < 간극."""
    out = []
    for arr in ("inline", "staggered"):
        for d in (0.8, 1.0, 1.3, 1.6):
            for p in (2.5, 3.0, 3.5, 4.0):
                for hb in heights:
                    if d >= 0.95 * p or p - d < min_clear_mm or hb >= gap_um:
                        continue
                    g = CellGeometry(gap_um=gap_um, array=arr, bump_d_mm=d, pitch_mm=p, bump_h_um=hb)
                    if len(g.bump_centers()) < N_min:
                        continue
                    out.append(g)
    return out

def evaluate_geometry(g: CellGeometry, T=45.0, dx_mm=0.4, seeds=(1,), theta_sigma=6.0):
    ts, vs, sk = [], [], []
    for s in seeds:
        r = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=dx_mm, theta_sigma_deg=theta_sigma, seed=s)
        ts.append(r.t_complete if r.t_complete else np.nan)
        vs.append(r.void_ratio[-1]); sk.append(r.skew_mid_mm)
    return dict(label=g.label(), array=g.array, gap_um=g.gap_um, d_mm=g.bump_d_mm, pitch_mm=g.pitch_mm, h_b_um=g.bump_h_um,
                n_bumps=len(g.bump_centers()), phi=round(g.solid_fraction(), 4),
                t_fill_s=float(np.nanmean(ts)), void_pct=float(np.mean(vs) * 100), skew_mm=float(np.nanmean(sk)))

def pareto_front(rows, keys=("t_fill_s", "void_pct", "skew_mm")):
    idx = []
    for i, a in enumerate(rows):
        dom = False
        for j, b in enumerate(rows):
            if i == j: continue
            if all(b[k] <= a[k] for k in keys) and any(b[k] < a[k] for k in keys):
                dom = True; break
        if not dom:
            idx.append(i)
    return idx

def score_rows(rows, w=(0.4, 0.4, 0.2), keys=("t_fill_s", "void_pct", "skew_mm")):
    arr = np.array([[r[k] for k in keys] for r in rows], float)
    # NaN(선단이 중간 위치에 도달하지 못한 경우 등)은 해당 목적의 최악값으로 처리
    worst = np.nanmax(arr, axis=0)
    arr = np.where(np.isnan(arr), worst, arr)
    lo, hi = arr.min(0), arr.max(0)
    nrm = (arr - lo) / np.where(hi > lo, hi - lo, 1)
    return nrm @ np.array(w)

# ------------------------------------------------------------------ F08
@dataclass
class Constraints:
    T_max: float = 65.0           # 수지/안전 상한
    void_max_pct: float = 3.0        # 교육용 확대 셀의 판정선 (상부 투영 면적률)
    resin_max_uL: float = 260.0   # 1회 실험 수지 사용량 상한
    Q_max: float = 100.0          # 시린지 구동 상한
    cycle_max_s: float = 900.0
    require_fill: bool = True
    forbid_starvation: bool = True   # 저장부 고갈(공급 제한) 상태 충전은 입구 기포 혼입 위험 → 품질 제약

_PREHEAT_CACHE = {}
def preheat_time_v2(T_target):
    """중간고사 2극 플랜트 + 2.0 제어기(ModelFollowPI)로 25 °C 에서 출발해 ±0.5 °C 60 s 창에 들어가는 시각 (시뮬레이션)."""
    if T_target not in _PREHEAT_CACHE:
        from .thermal_midterm import ModelFollowPI, simulate_midterm, _sustained
        o = simulate_midterm(ModelFollowPI(), "nominal", t_end=1500, schedule=lambda s: T_target)
        i = _sustained(o["T"] - T_target, 0.5)
        _PREHEAT_CACHE[T_target] = float(i) if i is not None else math.inf
    return _PREHEAT_CACHE[T_target]

def preheat_time(T_target, T_amb=25.0, P_max=30.0, plant=None):
    """(draft1, 사용 중지) 25 °C → 목표온도 ±0.3 °C 진입까지 근사 시간 (2-노드 플랜트, 최대출력 후 정착 30 s 가정)."""
    pl = plant or ThermalPlant()
    if T_target <= T_amb + 0.3:
        return 0.0
    C = pl.C_h + pl.C_c
    P_need = pl.steady_power(T_target)
    # 지수 접근: T(t) = T_amb + P_max·R·(1 − e^{−t/τ}),  τ = R·C
    R = pl.R_tot; tau = R * C
    frac = (T_target - T_amb) / (P_max * R)
    if frac >= 1:
        return math.inf
    return -tau * math.log(1 - frac) + 30.0

def recommend(void_table: dict, constraints=Constraints(), temps=(35, 45, 55, 65), gaps=(100, 200, 300),
              flows=(1, 5, 10, 25, 50), V0s=(65, 120, 225), arrays=None):
    """void_table[(gap, array_label_suffix)] = (void_pct, geom) — F07/2D 결과."""
    rows = []
    arrays = arrays or sorted({k[1] for k in void_table})
    for T, g, Q, V0, a in itertools.product(temps, gaps, flows, V0s, arrays):
        key = (g, a)
        if key not in void_table:
            continue
        void_pct, geom, f_bump = void_table[key][:3] if len(void_table[key]) >= 3 else (*void_table[key], 1.0)
        geom = geom.with_(gap_um=float(g))
        # 1D 공급·질량수지는 plain 평행판으로 계산하고, 범프 영향은 같은 간극의 2D 결과 비(t_bump/t_plain)로 보정
        r = simulate_flow1d(geom.with_(array="plain", centers_override=None, bump_h_um=None), lambda t: T, lambda t: Q, V0,
                            t_end=constraints.cycle_max_s, dt=0.02)
        t_pre = preheat_time_v2(T)
        t_fill = r.t_fill * f_bump if r.t_fill else math.inf
        cell_vol = geom.L_mm * geom.W_mm * geom.gap_um * 1e-3 * (1 - geom.volume_fraction())
        resin_used = V0 + Q * (t_fill if math.isfinite(t_fill) else constraints.cycle_max_s) / 60
        reasons = []
        if T > constraints.T_max: reasons.append(f"온도 {T}°C > 상한 {constraints.T_max}")
        if Q > constraints.Q_max: reasons.append("유량 상한 초과")
        if void_pct > constraints.void_max_pct: reasons.append(f"보이드 {void_pct:.2f}% > {constraints.void_max_pct}%")
        if constraints.require_fill and not math.isfinite(t_fill): reasons.append("시간 내 미충전 (공급 부족)")
        if constraints.forbid_starvation and r.starved.any(): reasons.append("저장부 고갈로 공급 제한 충전 (기포 혼입 위험)")
        if resin_used > constraints.resin_max_uL: reasons.append(f"수지 사용 {resin_used:.0f} µL > {constraints.resin_max_uL}")
        if V0 < cell_vol + 5: reasons.append(f"초기 저장량 {V0} < 셀 체적 {cell_vol:.0f}+5 µL (공급 의존)") if Q < 5 else None
        cycle = t_pre + t_fill
        if cycle > constraints.cycle_max_s and not reasons: reasons.append("사이클 시간 초과")
        rows.append(dict(T_C=T, gap_um=g, Q_uLmin=Q, V0_uL=V0, array=a, void_pct=round(void_pct, 3),
                         t_preheat_s=round(t_pre, 1), t_fill_s=round(t_fill, 2) if math.isfinite(t_fill) else None,
                         cycle_s=round(cycle, 1) if math.isfinite(cycle) else None,
                         resin_uL=round(resin_used, 1), starved=bool(r.starved.any()),
                         feasible=not reasons, reject_reasons="; ".join(reasons)))
    feas = [r for r in rows if r["feasible"]]
    if not feas:
        from collections import Counter
        top = Counter(x.split(" ")[0] for r in rows for x in r["reject_reasons"].split("; ") if x).most_common(3)
        return rows, None, ("만족하는 조건 없음 (가능해 0개 / 후보 " + str(len(rows)) + "개). 가장 많이 걸린 제약: "
                            + ", ".join(f"{k} {n}건" for k, n in top) + ". 제약을 완화하거나 셀 설계를 바꿔야 함")
    # 사이클 시간 → 결함률 → 수지 사용량 순 사전식 정렬
    feas.sort(key=lambda r: (round(r["cycle_s"] / 10), r["void_pct"], r["resin_uL"]))
    best = feas[0]
    why = (f"제약(보이드 ≤ {constraints.void_max_pct}%, T ≤ {constraints.T_max}°C, 수지 ≤ {constraints.resin_max_uL} µL)을 "
           f"만족하는 {len(feas)}개 조건 중 사이클 시간(예열 {best['t_preheat_s']} s + 충전 {best['t_fill_s']} s)이 최소이며, "
           f"같은 시간대에서는 보이드 {best['void_pct']}% 로 가장 낮다. 저장량 {best['V0_uL']} µL 은 셀 체적보다 커서 "
           f"공급 부족 없이 모세관력만으로 충전된다." if not best["starved"] else
           f"단, 충전 후반 저장부가 바닥나 공급 유량에 의존하는 구간이 있다(공급 제한).")
    return rows, best, why
