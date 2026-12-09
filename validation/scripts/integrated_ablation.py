"""통합 요인 분리(ablation): 셀 형상(plain/inline) × 공급 하드웨어(1.0/2.0 최종) × 공급 부족 피드백(끔/켬) × 예열 제어기(1.0/2.0 최종).
24조건 각각에 대해 형상·공급·피드백 8조합의 충전을 2D Hele-Shaw + 보존 Motion 결합 모델로 계산하고(192회),
제어기는 예열 시간과 히터 에너지에만 영향을 주므로 별도 계산해 합친다. 수지 사용량 = 실토출 체적. 모두 시뮬레이션."""
from common import *
import itertools, json, math
from multiprocessing import Pool
import numpy as np, pandas as pd
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.geometry import CellGeometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.supply_midterm import make
from thermoflow.thermal_midterm import LegacyPI, FilteredModelFollowPI, simulate_midterm, _sustained
from thermoflow.process import FRAME_CONFIRM_S, V_MIN_RES
L = Log("integrated_ablation.log")
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}

class Supply:
    def __init__(self, hw, Q, fb):
        self.m = make("1.0" if hw == "1.0" else "2.0"); self.hw = hw; self.Q = Q; self.fb = fb; self.t = 0.0
        self.priming = True; self.first = None; self.delivered = 0.0; self.credited = 0.0; self.ret = 0.0; self.t_last = 0.0
    def cmd(self, V):
        if self.priming:
            if self.hw == "1.0": return max(self.Q, 25)
            vg = self.Q / (60 * self.m.A); br = max(0.0, (self.m.speed ** 2 - vg ** 2) / (2 * self.m.accel))
            if self.m.force + self.m.stiffness * br >= self.m.fs - 0.3: self.priming = False
            else: return 100.0
        q = self.Q
        if self.fb: q = min(100.0, q + max(0.0, (V_MIN_RES + 25.0) - V) * 2.0)
        return q
    def __call__(self, t, V):
        if t > self.t_last: self.credited += self.ret * (t - self.t_last) / 60.0
        while self.t < t - 1e-12:
            h = min(0.02, t - self.t); _, a = self.m.tick(self.cmd(V), h); self.delivered += a; self.t += h
            if a > 0 and self.first is None: self.first = self.t; self.priming = False
        self.t_last = t; self.ret = max(0.0, self.delivered - self.credited) * 60.0 / 0.5
        return self.ret

def job(args):
    gap, T, Q, V0, geo, hw, fb = args
    cell = CellGeometry(gap_um=float(gap), array="plain") if geo == "plain" else CAD[(float(gap), "inline")]
    sup = Supply(hw, Q, fb)
    r = simulate_hs2d(cell, T_of_t=lambda t: T, Q_supply_of_t=sup, V0_uL=V0, dx_mm=0.4, theta_sigma_deg=6.0, seed=3, t_end=600, V_min_uL=V_MIN_RES, stop_on_starve=False)
    ok = r.t_complete is not None
    return dict(gap_um=gap, T_C=T, Q=Q, V0=V0, geometry=geo, supply_hw=hw, feedback=fb, done=ok,
                t_fill_s=round(r.t_complete + FRAME_CONFIRM_S, 2) if ok else None, void_pct=round(float(r.void_ratio[-1]) * 100, 2),
                fill_pct=round(float(r.fill_ratio[-1]) * 100, 1), resin_supplied_uL=round(sup.delivered, 2))

def ctrl_stats(name, T):
    c = LegacyPI() if name == "1.0" else FilteredModelFollowPI(tau_f=4.0, Kp=4.0, Ki=0.1)
    o = simulate_midterm(c, "nominal", t_end=1800, schedule=lambda s: T)
    i = _sustained(o["T"] - T, 0.5); tp = float(i) if i is not None else math.inf
    return dict(t_preheat_s=tp, E_preheat_Wh=float(o["P"][:int(tp) + 1].sum()) / 3600, P_hold_W=float(o["P"][1200:1800].mean()))

if __name__ == "__main__":
    jobs = list(itertools.product((100, 200, 300), (45, 65), (1, 25), (65, 225), ("plain", "inline"), ("1.0", "2.0"), (False, True)))
    with Pool(4) as p: rows = p.map(job, jobs, chunksize=4)
    L.p(f"{len(rows)} runs")
    d = pd.DataFrame(rows)
    C = {(n, T): ctrl_stats(n, T) for n in ("1.0", "2.0") for T in (45, 65)}
    out = []
    for ctrl in ("1.0", "2.0"):
        e = d.copy(); e["controller"] = ctrl
        e["t_preheat_s"] = [C[(ctrl, T)]["t_preheat_s"] for T in e.T_C]
        e["energy_Wh"] = [C[(ctrl, T)]["E_preheat_Wh"] + C[(ctrl, T)]["P_hold_W"] * (tf if tf == tf and tf is not None else 600) / 3600 for T, tf in zip(e.T_C, e.t_fill_s)]
        out.append(e)
    d = pd.concat(out, ignore_index=True)
    d["cycle_s"] = d.t_preheat_s + d.t_fill_s
    d.to_csv(os.path.join(RES, "integrated_ablation_all.csv"), index=False, encoding="utf-8-sig")
    S = []
    for k, g in d.groupby(["geometry", "supply_hw", "feedback", "controller"]):
        fin = g[g.done]
        S.append(dict(geometry=k[0], supply_hw=k[1], feedback=k[2], controller=k[3], completed=int(g.done.sum()),
                      mean_fill_done_s=round(fin.t_fill_s.mean(), 2), mean_cycle_done_s=round(fin.cycle_s.mean(), 1),
                      mean_void_pct=round(g.void_pct.mean(), 2), mean_resin_uL=round(g.resin_supplied_uL.mean(), 1), mean_energy_Wh=round(g.energy_Wh.mean(), 3)))
        L.p(S[-1])
    s = pd.DataFrame(S); s.to_csv(os.path.join(RES, "integrated_ablation_summary.csv"), index=False, encoding="utf-8-sig")
    # 주효과: 기준(1.0 전부)에서 한 요인만 바꾼 결과
    base = s[(s.geometry == "plain") & (s.supply_hw == "1.0") & (~s.feedback) & (s.controller == "1.0")].iloc[0]
    one = [("기준 (1.0 구성)", base)]
    for lab, q in (("셀 형상만 inline", (s.geometry == "inline") & (s.supply_hw == "1.0") & (~s.feedback) & (s.controller == "1.0")),
                   ("공급 하드웨어만 2.0", (s.geometry == "plain") & (s.supply_hw == "2.0") & (~s.feedback) & (s.controller == "1.0")),
                   ("공급 피드백만 추가", (s.geometry == "plain") & (s.supply_hw == "1.0") & (s.feedback) & (s.controller == "1.0")),
                   ("제어기만 2.0", (s.geometry == "plain") & (s.supply_hw == "1.0") & (~s.feedback) & (s.controller == "2.0")),
                   ("2.0 전체", (s.geometry == "inline") & (s.supply_hw == "2.0") & (s.feedback) & (s.controller == "2.0"))):
        one.append((lab, s[q].iloc[0]))
    fig, ax = plt.subplots(1, 4, figsize=(15, 4))
    labs = [o[0] for o in one]
    for a, key, tt in zip(ax, ("completed", "mean_cycle_done_s", "mean_void_pct", "mean_energy_Wh"), ("완료 조건 수 (/24)", "평균 사이클 [s] (완료 조건)", "평균 void [%]", "평균 히터 에너지 [Wh]")):
        a.barh(labs[::-1], [float(o[1][key]) for o in one][::-1], color=["#36c"] + ["#9ab"] * 4 + ["#888"])
        a.set_title(tt, fontsize=10); a.grid(axis="x", alpha=.3)
        for i, o in enumerate(one[::-1]): a.text(float(o[1][key]), i, f" {o[1][key]}", va="center", fontsize=8)
    for a in ax[1:]: a.set_yticklabels([])
    fig.suptitle("통합 요인 분리 — 기준에서 한 요인씩 바꾼 결과 (24조건, 시뮬레이션)", fontsize=11)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "integrated_ablation.png"), dpi=130)
    L.p("done")
