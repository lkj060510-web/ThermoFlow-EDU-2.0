"""F08/F12 통합 시험: 중간고사 24조건 (간극 100/200/300 µm × 45/65 °C × 1/25 µL/min × 저장량 65/225 µL).
A = 1.0 보존값: 중간고사 보존 코드 재실행 결과 (results/issue02_retained_vs_model.csv, legacy replay 44/44 일치). 다시 계산하지 않는다.
B = 1.0 설계 @ 2.0 모델: plain 셀 + 1.0 공급(보존 Motion, 프라이밍 max(Q,25)) + 1.0 PI 예열 — 모델 변화의 영향만 분리.
C = 2.0: 설계 입력 CAD inline 셀(범프 25개, 65 µm 부분높이) + 2.0 공급(예압·축력 프라이밍) + 공급 부족 피드백 + FilteredModelFollowPI 예열 + 예측 제동 프라이밍(2.0 최종).
C0 = 2.0 에서 공급 부족 피드백만 끈 것 — 피드백의 기여 분리.
모두 시뮬레이션. 실물 시험 아님. 판정 창 600 s, 저장부 최소 체적 60 µL (ISSUE-02 보정값, 세 모드 공통)."""
from common import *
import itertools, json, math, csv
import numpy as np
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.geometry import CellGeometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.supply_midterm import make
from thermoflow.thermal_midterm import FilteredModelFollowPI, LegacyPI, simulate_midterm, _sustained
from thermoflow.process import FRAME_CONFIRM_S, V_MIN_RES
L = Log("run_integrated_24.log")
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
ret = {r["case"]: r for r in csv.DictReader(open(os.path.join(ROOT, "validation/results/issue02_retained_vs_model.csv"), encoding="utf-8-sig"))}
PRE = {}
def preheat(ctrl, T):
    k = (ctrl, T)
    if k not in PRE:
        c = FilteredModelFollowPI(tau_f=4.0, Kp=4.0, Ki=0.1) if ctrl == "2.0" else LegacyPI()
        o = simulate_midterm(c, "nominal", t_end=2400, schedule=lambda s: T)
        i = _sustained(o["T"] - T, 0.5); PRE[k] = (float(i) if i is not None else math.inf, float(max(0, o["T"].max() - T)))
    return PRE[k]

class CoupledSupply:
    """hs2d 콜백 안에서 보존 Motion 을 실제로 적분한다 (명령 유량 → 백래시·마찰·강성 → 실토출)."""
    def __init__(self, version, Q, feedback):
        self.m = make(version); self.v = version; self.Q = Q; self.fb = feedback; self.t = 0.0
        self.priming = True; self.first = None
        self.delivered = 0.0; self.credited = 0.0; self.ret = 0.0; self.t_last = 0.0
    def cmd(self, V):
        if self.priming:
            return max(self.Q, 25) if self.v == "1.0" else 100.0
        q = self.Q
        if self.fb:   # 저장부가 V_min+25 µL 아래로 내려가면 유량 상향 (상한 100 µL/min). 개방 저장부 보충이며 강제 압입 아님
            q = min(100.0, q + max(0.0, (V_MIN_RES + 25.0) - V) * 2.0)
        return q
    def __call__(self, t, V):
        """hs2d 는 반환 유량에 '다음' 시간간격을 곱한다. 실토출 체적을 은행(bank)에 쌓고, 이미 반영된 체적을 빼서
        누적 체적이 보존되도록 한다 (τ = 0.5 s 로 배출, 과지급은 다음 호출에서 회수)."""
        if t > self.t_last:
            self.credited += self.ret * (t - self.t_last) / 60.0
        dt = 0.02
        while self.t < t - 1e-12:
            h = min(dt, t - self.t); qq = self.cmd(V)
            if self.priming and self.v != "1.0":   # 2.0 최종: 예측 제동 (감속 중 추가 압축까지 포함해 프라이밍 종료)
                vg = self.Q / (60 * self.m.A); brake = max(0.0, (self.m.speed ** 2 - vg ** 2) / (2 * self.m.accel))
                if self.m.force + self.m.stiffness * brake >= self.m.fs - 0.3: self.priming = False; qq = self.cmd(V)
            _, a = self.m.tick(qq, h); self.delivered += a; self.t += h
            if a > 0 and self.first is None: self.first = self.t; self.priming = False
        self.t_last = t
        self.ret = max(0.0, self.delivered - self.credited) * 60.0 / 0.5
        return self.ret

rows = []
for gap, T, Q, V0 in itertools.product((100, 200, 300), (45, 65), (1, 25), (65, 225)):
    case = f"g{gap}_t{T}_q{Q}_stock{V0}"; r = ret[case]
    rows.append(dict(case=case, mode="A 1.0 보존값", gap_um=gap, T_C=T, Q=Q, V0=V0, done=r["retained_done"] == "True",
                     t_fill_s=round(float(r["retained_fill_s"]), 2) if r["retained_fill_s"] else None, t_preheat_s=float(r["retained_settled_s"]),
                     first_delivery_s=None, void_pct=None, source="보존 코드 재실행"))
    for mode, cell, ver, fb, ctrl in (("B 1.0 설계@2.0 모델", CellGeometry(gap_um=float(gap), array="plain"), "1.0", False, "1.0"),
                                      ("C0 2.0 피드백 없음", CAD[(float(gap), "inline")], "2.0", False, "2.0"),
                                      ("C 2.0", CAD[(float(gap), "inline")], "2.0", True, "2.0")):
        sup = CoupledSupply(ver, Q, fb)
        res = simulate_hs2d(cell, T_of_t=lambda t: T, Q_supply_of_t=sup, V0_uL=V0, dx_mm=0.4, theta_sigma_deg=6.0, seed=3, t_end=600, V_min_uL=V_MIN_RES, stop_on_starve=False)
        tp, ov = preheat(ctrl, T); ok = res.t_complete is not None
        rows.append(dict(case=case, mode=mode, gap_um=gap, T_C=T, Q=Q, V0=V0, done=ok,
                         t_fill_s=round(res.t_complete + FRAME_CONFIRM_S, 2) if ok else None, t_preheat_s=tp,
                         first_delivery_s=round(sup.first, 2) if sup.first else None,
                         void_pct=round(float(res.void_ratio[-1]) * 100, 2), fill_pct=round(float(res.fill_ratio[-1]) * 100, 1), source="시뮬레이션"))
        rows[-1]["supply_delivered_uL"] = round(sup.delivered, 2); rows[-1]["supply_credited_uL"] = round(sup.credited, 2)
    for x in rows[-4:]: L.p(x)
write_csv("integrated_24.csv", rows)
import pandas as pd
d = pd.DataFrame(rows); summ = []
for m, g in d.groupby("mode", sort=False):
    fin = g[g.done]
    summ.append(dict(mode=m, completed=f"{int(g.done.sum())}/24", mean_fill_done_s=round(fin.t_fill_s.mean(), 2),
                     mean_cycle_done_s=round((fin.t_preheat_s + fin.t_fill_s).mean(), 1),
                     mean_void_pct=round(g.void_pct.mean(), 2) if g.void_pct.notna().any() else None))
    L.p(summ[-1])
write_csv("integrated_24_summary.csv", summ)
# 그림
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "NanumGothic"
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
modes = list(d["mode"].unique()); cases = list(d.case.unique()); w = 0.2
for i, m in enumerate(modes):
    s = d[d["mode"] == m].set_index("case").reindex(cases)
    y = s.t_fill_s.fillna(0).values
    ax[0].bar(np.arange(24) + (i - 1.5) * w, y, w, label=m)
    for j, ok in enumerate(s.done.values):
        if not ok: ax[0].plot(j + (i - 1.5) * w, 5, "x", color="k", ms=4)
ax[0].set_xticks(range(24)); ax[0].set_xticklabels(cases, rotation=90, fontsize=6); ax[0].set_ylabel("충전 시간 [s] (x = 600 s 안에 미완료)")
ax[0].set_title("24조건 충전 시간 (A 보존값, B/C0/C 시뮬레이션)"); ax[0].legend(fontsize=7)
sm = pd.DataFrame(summ)
ax[1].bar(sm["mode"], [int(c.split("/")[0]) for c in sm.completed], color=["#888", "#4a7", "#c84", "#36c"])
for i, c in enumerate(sm.completed): ax[1].text(i, int(c.split("/")[0]) + 0.3, c, ha="center")
ax[1].set_ylim(0, 26); ax[1].set_ylabel("완료 조건 수"); ax[1].set_title("완료 수 (판정 창 600 s)")
plt.tight_layout(); plt.savefig(os.path.join(ROOT, "validation", "figures", "integrated_24.png"), dpi=130); L.p("done")
