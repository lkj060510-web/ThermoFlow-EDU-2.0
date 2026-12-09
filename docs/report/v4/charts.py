"""보고서 그래프 (실제 결과 CSV·모델 코드로 다시 그린다). 출력: docs/report/v4/img/c_*.png"""
import os, sys, csv, json, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ("NanumBarunGothic.ttf", "NanumBarunGothicBold.ttf"): fm.fontManager.addfont("/usr/share/fonts/truetype/nanum/" + f)
plt.rcParams.update({"font.family": ["NanumBarunGothic", "DejaVu Sans"], "axes.unicode_minus": False, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": .25, "font.size": 9.5, "axes.titlesize": 10.5, "axes.titleweight": "bold", "legend.fontsize": 8.5, "legend.frameon": False})
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src")); IMG = os.path.join(HERE, "img"); RES = os.path.join(ROOT, "validation", "results")
C1, C2, ACC = "#8a96a3", "#1f6f8b", "#d9822b"
def rd(n): return list(csv.DictReader(open(os.path.join(RES, n), encoding="utf-8-sig")))
def save(fig, n): fig.tight_layout(); fig.savefig(os.path.join(IMG, n + ".png"), dpi=220); plt.close(fig)

def temp():
    from thermoflow.thermal_midterm import MidtermPlant, LegacyPI, FilteredModelFollowPI, simulate_midterm, midterm_metrics
    o1, o2 = simulate_midterm(LegacyPI(), "nominal"), simulate_midterm(FilteredModelFollowPI(), "nominal")
    l1, l2 = simulate_midterm(LegacyPI(), "loss"), simulate_midterm(FilteredModelFollowPI(), "loss")
    m1, m2 = midterm_metrics(o1), midterm_metrics(o2); n1, n2 = midterm_metrics(l1, "loss"), midterm_metrics(l2, "loss")
    fig, ax = plt.subplots(2, 2, figsize=(11, 5.6), sharex="col", gridspec_kw=dict(height_ratios=[1.6, 1]))
    for o, c, lab in ((o1, C1, "선행 장비 1.0 (PI)"), (o2, C2, "2.0 (모델추종 PI + 필터)")):
        t = o["t"] - 1000; ax[0, 0].plot(t, o["T"], color=c, lw=1.8, label=lab); ax[1, 0].plot(t, o["P"], color=c, lw=1.4)
    for o, c in ((l1, C1), (l2, C2)):
        t = o["t"] - 2200; ax[0, 1].plot(t, o["T"], color=c, lw=1.8); ax[1, 1].plot(t, o["P"], color=c, lw=1.4)
    for a in ax[0]: a.axhspan(64.5, 65.5, color="#2e8b57", alpha=.08); a.axhline(65, color="k", lw=.7, ls="--")
    ax[0, 0].set(xlim=(-30, 300), ylim=(44, 66.5), ylabel="셀 온도 [°C]", title="① 설정 온도 45 → 65 °C 계단 변경")
    ax[0, 0].annotate(f"정착 {m1['settle_s']} s", xy=(m1["settle_s"], 64.5), xytext=(m1["settle_s"] + 25, 58), color=C1, arrowprops=dict(arrowstyle="->", color=C1))
    ax[0, 0].annotate(f"정착 {m2['settle_s']} s", xy=(m2["settle_s"], 65.0), xytext=(m2["settle_s"] - 10, 52), color=C2, arrowprops=dict(arrowstyle="->", color=C2))
    ax[0, 1].axvspan(0, 500, color="#c0392b", alpha=.06); ax[0, 1].text(10, 66.1, "히터 열전달 27 % 감소 구간 (0–500 s)", fontsize=8.5, color="#c0392b")
    ax[0, 1].set(xlim=(-50, 900), ylim=(63.3, 66.5), title=f"② 열손실 외란: 최대 편차 {n1['loss_max_dev_C']:.2f} → {n2['loss_max_dev_C']:.2f} °C")
    ax[1, 0].set(xlabel="계단 변경 후 시간 [s]", ylabel="히터 출력 [W]"); ax[1, 1].set(xlabel="외란 시작 후 시간 [s]")
    ax[0, 0].legend(loc="lower right"); save(fig, "c_temp")
    return dict(settle=(m1["settle_s"], m2["settle_s"]), os=(m1["overshoot_C"], m2["overshoot_C"]), loss=(n1["loss_max_dev_C"], n2["loss_max_dev_C"]))

def supply():
    from thermoflow.supply_midterm import run_supply
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    for v, c, lab in (("1.0", C1, "1.0 (예압 없음)"), ("2.0", C2, "2.0 (예압 너트 + 프라이밍 + 예측 제동)")):
        r = run_supply(v, 25, t_end=6); t = np.arange(len(r["V"]))
        r2 = run_supply(v, 25, t_end=6, dt=.02)
        # 첫 6 s 를 0.02 s 해상도로 다시 계산 (누적 체적)
        from thermoflow.supply_midterm import make
        m = make(v); prim = True; ts, vs = [0], [0.0]; first = None
        for i in range(1, 301):
            if prim:
                if v == "1.0": qq = 25
                else:
                    vg = 25 / (60 * m.A); brake = max(0, (m.speed ** 2 - vg ** 2) / (2 * m.accel))
                    if m.force + m.stiffness * brake >= m.fs - 0.3: prim = False; qq = 25
                    else: qq = 100.0
            else: qq = 25
            _, dv = m.tick(qq, .02)
            if dv > 0 and first is None: first = i * .02; prim = False
            ts.append(i * .02); vs.append(m.volume)
        ax[0].plot(ts, vs, color=c, lw=1.8, label=f"{lab}: 첫 토출 {r2['first_s']:.2f} s")
    ax[0].plot([0, 6], [0, 25 * 6 / 60], "k--", lw=.8, label="명령 25 µL/min")
    ax[0].set(xlabel="시간 [s]", ylabel="누적 토출량 [µL]", title="① 공급 시작 직후 (25 µL/min)", xlim=(0, 6)); ax[0].legend(loc="upper left")
    S = rd("control_midterm_supply.csv"); qs = [1, 5, 10, 25, 50, 100]
    for v, c, dx, lab in (("1.0", C1, -.18, "1.0"), ("2.0", C2, .18, "2.0")):
        y = [float(next(r for r in S if r["version"] == v and r["q_uL_min"] == str(q))["over_delivery_pct"]) for q in qs]
        ax[1].bar(np.arange(6) + dx, y, width=.34, color=c, label=lab)
    ax[1].axhline(0, color="k", lw=.7); ax[1].set_xticks(range(6), [f"{q}" for q in qs])
    ax[1].set(xlabel="공급 유량 [µL/min]", ylabel="누적 토출 오차 [%]", title="② 장시간 누적 토출 오차 (900 s, 100 µL/min 은 540 s)"); ax[1].legend()
    save(fig, "c_supply")

def integ():
    S = {r["mode"].split()[0]: r for r in rd("integrated_24_summary_common.csv")}; A = {r["mode"].split()[0]: r for r in rd("integrated_24_summary.csv")}
    lab = {"A": "A 선행 장비\n기록값", "B": "B 선행 설계\n(같은 모델)", "C0": "C0 2.0\n(공급 피드백 없음)", "C": "C 2.0 최종"}
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.3))
    ks = ["A", "B", "C0", "C"]; cols = [C1, "#a9b4bf", "#7fb3c8", C2]
    ax[0].bar(range(4), [int(A[k]["completed"].split("/")[0]) for k in ks], color=cols); ax[0].set(ylim=(0, 26), title="① 충전 완료 조건 수 (24개 중)")
    for i, k in enumerate(ks): ax[0].text(i, int(A[k]["completed"].split("/")[0]) + .4, A[k]["completed"], ha="center", fontsize=9)
    ax[1].bar(range(4), [float(S[k]["mean_cycle_common_s"]) for k in ks], color=cols); ax[1].set(title="② 평균 사이클 시간 [s] (공통 완료 18조건)")
    for i, k in enumerate(ks): ax[1].text(i, float(S[k]["mean_cycle_common_s"]) + 4, S[k]["mean_cycle_common_s"], ha="center", fontsize=9)
    v = [S[k]["mean_void_common_pct"] for k in ks]
    ax[2].bar(range(1, 4), [float(x) for x in v[1:]], color=cols[1:]); ax[2].set(title="③ 평균 보이드 면적률 [%]", xlim=(-.5, 3.5))
    for i, k in enumerate(ks[1:], 1): ax[2].text(i, float(S[k]["mean_void_common_pct"]) + .05, S[k]["mean_void_common_pct"], ha="center", fontsize=9)
    ax[2].text(0, .2, "기록 없음", ha="center", fontsize=8, color="#666")
    for a in ax: a.set_xticks(range(4), [lab[k] for k in ks], fontsize=7.8)
    save(fig, "c_integ")

def vision():
    R = [r for r in rd("vision2_tracking_summary.csv") if r["split"] == "valid_new"]
    order = ["nominal", "low_contrast", "dim", "blur", "reflection", "transient_occlusion", "persistent_occlusion", "severe_blur"]
    ko = dict(nominal="정상", low_contrast="저대비", dim="어두움", blur="흐림", reflection="반사광", transient_occlusion="일시 가림", persistent_occlusion="지속 가림", severe_blur="심한 흐림")
    R = {r["cond"]: r for r in R}; order = [k for k in order if k in R]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw=dict(width_ratios=[2.2, 1]))
    x = np.arange(len(order))
    ax[0].bar(x - .19, [float(R[k]["v1_output_pct"]) for k in order], .36, color=C1, label="1.0 검출기")
    ax[0].bar(x + .19, [float(R[k]["v2_output_pct"]) for k in order], .36, color=C2, label="2.0 Tracker2")
    for i, k in enumerate(order): ax[0].text(i + .19, float(R[k]["v2_output_pct"]) + 1.5, f"{float(R[k]['v2_output_pct']):.0f}", ha="center", fontsize=7.8, color=C2)
    ax[0].set_xticks(x, [ko[k] for k in order], fontsize=8.3); ax[0].set(ylabel="정상 출력 프레임 [%]", ylim=(0, 110), title="① 영상 조건별 선단 출력률 (독립 검증 세트, 합성 영상)"); ax[0].legend(loc="upper right")
    Z = rd("vision_void_size_recall.csv")
    ax[1].bar(range(3), [float(z["recall"]) * 100 for z in Z], color=[ "#c0392b", ACC, "#2e8b57"])
    for i, z in enumerate(Z): ax[1].text(i, float(z["recall"]) * 100 + 2, f"{float(z['recall']) * 100:.0f} %\n(n={z['n_voids']})", ha="center", fontsize=8)
    ax[1].set_xticks(range(3), [z["size"] for z in Z], fontsize=8); ax[1].set(ylim=(0, 118), ylabel="보이드 검출 재현율 [%]", title="② 보이드 크기별 검출률")
    save(fig, "c_vision")

def run_csv():
    p = os.path.join(HERE, "cap", "run_normal.csv")
    if not os.path.exists(p): return None
    from thermoflow.materials import DEFAULT_FLUID as F
    D = list(csv.DictReader(open(p, encoding="utf-8")))
    td = next(float(r["t_s"]) for r in D if r["state"] == "DONE"); D = [r for r in D if 30 <= float(r["t_s"]) <= td + 12]
    g = lambda k: np.array([float(r[k]) if r[k] not in ("", None) else np.nan for r in D])
    t, T, P, x, xm, fill, V, Q, vd = g("t_s"), g("T_cell_C"), g("P_heater_W"), g("x_true_mm"), g("x_meas_mm"), g("fill_pct"), g("V_res_uL"), g("Q_supply_uLmin"), g("void_pct")
    st = [r["state"] for r in D]; mu = np.array([F.viscosity(v) * 1000 for v in T])
    fig, ax = plt.subplots(4, 1, figsize=(11, 8.2), sharex=True)
    ch = [i for i in range(1, len(st)) if st[i] != st[i - 1]]
    for a in ax:
        for i in ch: a.axvline(t[i], color="#999", lw=.7, ls=":")
    KO = dict(IDLE="대기", PREHEAT="예열 시작", STABLE="안정", PRIMING="프라이밍", DISPENSING="토출", DONE="충전 완료")
    for j, i in enumerate(ch): ax[0].text(t[i] + .6, 64.5 - 5.5 * (j % 3), KO.get(st[i], st[i]), fontsize=8.5, color="#333", va="top", bbox=dict(fc="white", ec="none", pad=1))
    ax[0].plot(t, T, color="#c0392b", lw=1.6, label="셀 온도 [°C]"); ax[0].set(ylabel="온도 [°C]", ylim=(22, 67))
    a2 = ax[0].twinx(); a2.plot(t, P, color="#e67e22", lw=1, alpha=.7, label="히터 [W]"); a2.set_ylabel("히터 출력 [W]"); a2.grid(False); a2.spines["right"].set_visible(True)
    ax[1].plot(t, mu, color="#8e44ad", lw=1.6); ax[1].set(ylabel="점도 μ(T) [mPa·s]")
    ax[2].plot(t, V, color="#7d3c98", lw=1.6, label="저장부 잔량 [µL]"); a3 = ax[2].twinx(); a3.plot(t, Q, color=C2, lw=1.1, label="실제 토출 [µL/min]"); a3.set_ylabel("토출 [µL/min]"); a3.grid(False); a3.spines["right"].set_visible(True)
    ax[2].set(ylabel="저장부 [µL]")
    ax[3].plot(t, x, color="#2e8b57", lw=1.6, label="선단 (2D 계산) [mm]"); ax[3].plot(t, xm, color="#00a0c0", lw=1, ls="--", label="선단 (영상) [mm]")
    a4 = ax[3].twinx(); a4.plot(t, fill, color=ACC, lw=1.3, label="충전률 [%]"); a4.set_ylabel("충전률 [%]"); a4.grid(False); a4.spines["right"].set_visible(True)
    ax[3].set(ylabel="선단 [mm]", xlabel="시뮬레이션 시간 [s]", xlim=(t[0], t[-1])); ax[3].legend(loc="upper left"); a4.legend(loc="center left")
    ax[0].legend(loc="lower right"); a2.legend(loc="center right"); ax[2].legend(loc="upper left"); a3.legend(loc="upper right")
    save(fig, "c_run")
    rows = []
    for name in ("SELF_TEST", "IDLE", "PREHEAT", "STABLE", "PRIMING", "DISPENSING", "DONE"):
        idx = [i for i, s in enumerate(st) if s == name]
        if idx: rows.append((name, idx[0]))
    return dict(states=[(n, float(t[i])) for n, i in rows], n=len(D))

if __name__ == "__main__":
    out = {}
    for f in (temp, supply, integ, vision, run_csv):
        try: out[f.__name__] = f()
        except Exception as e: print("ERR", f.__name__, e); raise
    print(json.dumps(out, ensure_ascii=False, default=str))
