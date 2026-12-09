"""ThermoFlow-EDU 2.0 기술 보고서 그림. 결과 CSV 와 모델 코드에서 다시 그린다."""
import os, sys, csv, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, FancyArrowPatch, Polygon
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "src"))
OUT = os.path.join(ROOT, "docs", "report", "final", "img")
os.makedirs(OUT, exist_ok=True)
for f in fm.findSystemFonts():
    if "NanumBarunGothic" in f or "NanumGothic" in f:
        fm.fontManager.addfont(f)
plt.rcParams.update({"font.family": ["NanumBarunGothic", "DejaVu Sans"], "axes.unicode_minus": False, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 170})
C1, C2, C3, C4 = "#9a9a9a", "#1f6f8b", "#d1495b", "#e8a33d"
NAVY = "#1d3557"


def rd(name):
    with open(os.path.join(ROOT, "validation", "results", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white"); plt.close(fig)


def box(ax, x, y, w, h, text, fc="#eef4f7", ec=NAVY, fs=10, bold=False, tc="black", r=0.02):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.005,rounding_size={r}", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", color=tc, linespacing=1.4)


def arrow(ax, p, q, c=NAVY, lw=1.4, ls="-", text=None, fs=8.5, off=(0, 0.015)):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, color=c, lw=lw, ls=ls))
    if text:
        ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], text, ha="center", va="bottom", fontsize=fs, color="#333")


# ---------------------------------------------------------------- 1. 개발 구조 (고도화 목표 + 디지털 트윈)
def fig_overview():
    fig, ax = plt.subplots(figsize=(11, 5.6)); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis("off")
    ax.text(0.5, 0.96, "ThermoFlow-EDU 2.0 개발 구조", ha="center", fontsize=14, fontweight="bold", color=NAVY)
    box(ax, 0.03, 0.62, 0.29, 0.25, "① 제어 고도화\n온도 제어 안정성\n정밀 공급 제어", fc="#e3f0f4", bold=False, fs=10.5)
    box(ax, 0.355, 0.62, 0.29, 0.25, "② 기능 완성도\n2D 유동 · 영상 · 보정\n고장 처리 · 최적화", fc="#e3f0f4", fs=10.5)
    box(ax, 0.68, 0.62, 0.29, 0.25, "③ 가상 실험실\n3D 장비 조작 · 학생 실험\n공정 조건 추천", fc="#e3f0f4", fs=10.5)
    ax.text(0.5, 0.53, "디지털 트윈 기반 개발 흐름 (하드웨어 설계 + 시뮬레이션)", ha="center", fontsize=11.5, fontweight="bold", color=NAVY)
    xs = [0.03, 0.225, 0.42, 0.615, 0.81]
    labels = ["설계 데이터\nCAD 120부품\n도면 24장 · 회로 Rev G", "물리 모델\n열 · 공급 · 2D 유동\n구조 · 영상", "통합 시뮬레이터\n3D 장비 + 상태기계\n고장 주입",
              "가상 운전 데이터\n온도 · 선단 · 보이드\n운전 기록 CSV", "모델 보정 · 추천\n영상 기반 점도 보정\n공정 조건 추천"]
    for x, t in zip(xs, labels):
        box(ax, x, 0.18, 0.16, 0.25, t, fc="#f6f8fa", fs=9.2)
    for a, b in zip(xs[:-1], xs[1:]):
        arrow(ax, (a + 0.162, 0.305), (b - 0.002, 0.305))
    ax.add_patch(FancyArrowPatch((0.89, 0.175), (0.11, 0.175), connectionstyle="arc3,rad=-0.18", arrowstyle="-|>", mutation_scale=12, color=C2, lw=1.3, ls="--"))
    ax.text(0.5, -0.04, "보정된 모델이 다시 설계·조건 선택에 쓰인다 (실물 장비를 만들면 센서 데이터가 같은 자리에 들어온다)", ha="center", fontsize=9, color=C2)
    save(fig, "f_overview.png")


# ---------------------------------------------------------------- 2. CUF 셀 개념도
def fig_cuf():
    fig, ax = plt.subplots(figsize=(10, 3.9)); ax.set(xlim=(0, 100), ylim=(0, 40)); ax.axis("off"); ax.set_aspect("equal")
    ax.add_patch(Rectangle((5, 5), 80, 5, fc="#c9b28a", ec="k", lw=.8)); ax.text(45, 7.5, "알루미늄 확산판 + 히터", ha="center", va="center", fontsize=9)
    ax.add_patch(Rectangle((5, 10), 80, 4, fc="#7aa36b", ec="k", lw=.8)); ax.text(45, 12, "기판 (범프 25개)", ha="center", va="center", fontsize=9, color="white")
    ax.add_patch(Rectangle((20, 20), 65, 5, fc="#cfe8f3", ec="k", lw=.8, alpha=.9)); ax.text(52, 22.5, "석영 상판 (투명)", ha="center", va="center", fontsize=9)
    ax.add_patch(Rectangle((80, 14), 5, 6, fc="#bbb", ec="k", lw=.8)); ax.text(87, 17, "스페이서\n(간극 h)", fontsize=8, va="center")
    ax.add_patch(Rectangle((20, 14), 34, 6, fc="#e08b3c", alpha=.85, lw=0))
    for x in (27, 36, 45, 54, 63, 72):
        ax.add_patch(Rectangle((x - 1.6, 14), 3.2, 2.2, fc="#555", ec="none"))
    ax.add_patch(Polygon([[54, 14], [54, 20], [56.5, 20], [55.2, 17], [56.5, 14]], fc="#e08b3c", alpha=.85, lw=0))
    ax.add_patch(Polygon([[8, 14], [20, 14], [20, 20], [14, 26], [8, 26]], fc="#e08b3c", alpha=.85, ec="k", lw=.6))
    ax.text(12, 29, "개방 저장부", ha="center", fontsize=9)
    ax.plot([12, 12], [36, 30.5], color="k", lw=2); ax.add_patch(Rectangle((9.5, 36), 5, 3.5, fc="#ddd", ec="k")); ax.text(16, 37.5, "시린지 (저장부 보충만)", fontsize=8.5, va="center")
    arrow(ax, (40, 17), (52, 17), c="white", lw=2)
    ax.text(49, 32.5, "수지 선단 (모세관력으로 이동)", fontsize=9); ax.plot([55, 55], [19, 32], color="k", lw=.6)
    ax.text(75, 28.5, "범프 높이 65 µm\n(상판에 닿지 않음)", fontsize=8.5); ax.plot([63, 76], [16.4, 28], color="k", lw=.6)
    ax.plot([45, 45], [27, 39], color=NAVY, lw=1); ax.add_patch(Rectangle((41, 36), 8, 3.5, fc=NAVY)); ax.text(50, 37.5, "상부 카메라 · 링 조명", fontsize=8.5, color=NAVY, va="center")
    ax.text(92, 7.5, "온도 T\n→ 점도 μ(T)", fontsize=8.5, va="center")
    save(fig, "f_cuf_cell.png")


# ---------------------------------------------------------------- 3. 시스템 구성도
def fig_arch():
    fig, ax = plt.subplots(figsize=(11, 6.2)); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis("off")
    box(ax, 0.36, 0.42, 0.28, 0.17, "제어보드 (Raspberry Pi Pico)\n상태기계 · 온도 PI · 공급 제어\n고장 코드 · 근본 원인 판정", fc="#dcecf2", bold=False, fs=9.5)
    box(ax, 0.72, 0.42, 0.25, 0.17, "PC · 3D 시뮬레이터\n조건 설정 · 그래프\n영상 처리 · 운전 기록", fc="#f3f3f3", fs=9.5)
    arrow(ax, (0.64, 0.52), (0.72, 0.52), text="USB 통신"); arrow(ax, (0.72, 0.48), (0.64, 0.48))
    L = [(0.03, 0.80, "히터 + 확산판\n(최대 30 W)"), (0.03, 0.61, "PT100 온도 센서 2점\n(MAX31865)"), (0.03, 0.42, "스테퍼 모터 (DRV8825)\n리드스크루 · 시린지"),
         (0.03, 0.23, "축력 감시 프라이밍\n유량 허가 스위치"), (0.03, 0.04, "냉각 팬 회전 · 차압\n제어함 온도")]
    for x, y, t in L:
        box(ax, x, y, 0.2, 0.13, t, fc="#f6f8fa", fs=9)
        arrow(ax, (0.23, y + 0.065), (0.36, 0.505), c="#666", lw=.9)
    box(ax, 0.72, 0.80, 0.25, 0.13, "상부 카메라 + 링 조명\nArUco 마커 4개", fc="#f6f8fa", fs=9)
    arrow(ax, (0.845, 0.80), (0.845, 0.59), c="#666", lw=.9, text="영상", off=(0.03, 0))
    box(ax, 0.36, 0.80, 0.28, 0.13, "안전 회로 (하드와이어)\nE-stop 2채널 · PNOZ s4 · K1/K2\n85 °C 리미터 · 2채널 가드 감시", fc="#fbe3e6", ec=C3, fs=9)
    arrow(ax, (0.5, 0.80), (0.5, 0.59), c=C3, text="차단 상태", off=(0.05, 0))
    box(ax, 0.36, 0.12, 0.28, 0.17, "셀 모듈\n간극 100/200/300 µm\n범프 배열 3종 (평판·정렬·엇갈림)", fc="#fff4e0", ec=C4, fs=9.2)
    arrow(ax, (0.5, 0.42), (0.5, 0.29), c=C4)
    save(fig, "f_arch.png")


# ---------------------------------------------------------------- 4. 제어 블록도
def fig_ctrl():
    fig, ax = plt.subplots(figsize=(11, 3.6)); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis("off")
    box(ax, 0.10, 0.55, 0.14, 0.22, "기준 모델\n1차 지연 τm", fs=9.5)
    box(ax, 0.30, 0.78, 0.16, 0.18, "모델 역산 FF\n(상한 24 W)", fs=9.5)
    ax.add_patch(Circle((0.33, 0.45), 0.03, fc="white", ec=NAVY)); ax.text(0.33, 0.45, "Σ", ha="center", va="center")
    box(ax, 0.40, 0.34, 0.14, 0.22, "PI\nKp 4, Ki 0.1", fs=9.5)
    ax.add_patch(Circle((0.60, 0.66), 0.03, fc="white", ec=NAVY)); ax.text(0.60, 0.66, "Σ", ha="center", va="center")
    box(ax, 0.66, 0.55, 0.11, 0.22, "포화\n0–30 W", fs=9.5)
    box(ax, 0.83, 0.55, 0.14, 0.22, "셀 열 모델\n(2극)", fs=9.5, fc="#fff4e0", ec=C4)
    ax.text(0.03, 0.66, "설정\n온도 r", ha="center", va="center", fontsize=9)
    arrow(ax, (0.06, 0.66), (0.10, 0.66)); arrow(ax, (0.24, 0.66), (0.30, 0.82)); ax.text(0.255, 0.78, "r_m", fontsize=9)
    arrow(ax, (0.24, 0.62), (0.31, 0.47)); arrow(ax, (0.36, 0.45), (0.40, 0.45), text="e")
    arrow(ax, (0.46, 0.85), (0.59, 0.69)); arrow(ax, (0.54, 0.45), (0.59, 0.64))
    arrow(ax, (0.63, 0.66), (0.66, 0.66)); arrow(ax, (0.77, 0.66), (0.83, 0.66), text="P")
    ax.plot([0.97, 0.99, 0.99, 0.33, 0.33], [0.66, 0.66, 0.10, 0.10, 0.42 - 0.005], color=NAVY, lw=1.2)
    ax.text(0.66, 0.12, "측정 온도 T → 저역통과 필터 τf 4 s (r_m 에도 같은 필터)", ha="center", fontsize=9)
    ax.plot([0.715, 0.715, 0.47], [0.55, 0.26, 0.26], color=C3, lw=1, ls="--"); arrow(ax, (0.47, 0.26), (0.47, 0.34), c=C3)
    ax.text(0.60, 0.28, "역계산 안티와인드업 (Kaw 0.5)", fontsize=8.5, color=C3, ha="center")
    save(fig, "f_ctrl_block.png")


# ---------------------------------------------------------------- 5. 상태기계
def fig_fsm():
    fig, ax = plt.subplots(figsize=(11, 4.2)); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis("off")
    st = ["POWER_ON", "SELF_TEST", "IDLE", "PREHEAT", "STABLE", "PRIMING", "DISPENSING", "DONE"]
    kr = ["전원 투입", "자가진단", "대기", "예열", "온도 안정", "프라이밍", "토출·충전", "완료"]
    w, x0, y = 0.105, 0.01, 0.62
    for i, (s, k) in enumerate(zip(st, kr)):
        x = x0 + i * 0.124
        box(ax, x, y, w, 0.2, f"{s}\n{k}", fs=8.2, fc="#e3f0f4" if s not in ("DONE",) else "#e6f2e2")
        if i:
            arrow(ax, (x - 0.019, y + 0.1), (x - 0.001, y + 0.1))
    box(ax, 0.40, 0.08, 0.2, 0.2, "FAULT (래치)\n히터·모터 즉시 차단\n원인 코드 + 근본 원인", fc="#fbe3e6", ec=C3, fs=8.5)
    for i in range(1, 7):
        x = x0 + i * 0.124 + w / 2
        ax.add_patch(FancyArrowPatch((x, y), (0.5, 0.28), arrowstyle="-|>", mutation_scale=9, color=C3, lw=.7, alpha=.6))
    ax.add_patch(FancyArrowPatch((0.40, 0.18), (x0 + 2 * 0.124 + w / 2, y - 0.005), connectionstyle="arc3,rad=-0.35", arrowstyle="-|>", mutation_scale=11, color=NAVY, lw=1.2))
    ax.text(0.17, 0.18, "감시형 리셋\n(눌렀다 뗄 때만, 원인 해소 후)\n→ IDLE, START 다시 필요", fontsize=8.5, ha="center", color=NAVY)
    ax.text(0.80, 0.16, "고장 원인 예\nE-STOP · 가드 열림·채널 불일치 · 과열\n센서 단선 · 모터 탈조 · 통신 두절\n냉각 유량 저하 · 영상 신뢰도 저하\n공급 부족 · 접점 용착", fontsize=8.3, ha="center", color="#333")
    save(fig, "f_fsm.png")


# ---------------------------------------------------------------- 6. 온도 응답
def fig_temp():
    from thermoflow.thermal_midterm import MidtermPlant, LegacyPI, FilteredModelFollowPI, simulate_midterm
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.0))
    for k, (case, xl, yl, ttl) in enumerate((("nominal", (950, 1250), (44, 67), "45 → 65 °C 설정 변경"), ("loss", (2150, 3000), (63.4, 66.6), "셀 열손실 증가 외란 (2200–2700 s)"))):
        for name, mk, c in (("1.0 (PI)", LegacyPI, C1), ("2.0 (필터 모델추종 PI)", lambda: FilteredModelFollowPI(tau_f=4.0, Kp=4.0, Ki=0.1), C2)):
            o = simulate_midterm(mk(), case, plant=MidtermPlant())
            ax[k].plot(o["t"], o["T"], color=c, lw=1.8, label=name)
        ax[k].axhline(65, color="k", ls="--", lw=.7); ax[k].axhspan(64.8, 65.2, color=C2, alpha=.07)
        ax[k].set(xlim=xl, ylim=yl, title=ttl, xlabel="시간 [s]", ylabel="셀 온도 [°C]"); ax[k].grid(alpha=.3); ax[k].legend(fontsize=8.5, loc="lower right")
    fig.tight_layout(); save(fig, "f_temp.png")


def fig_temp_robust():
    r = rd("control_midterm_temperature.csv")
    g = {(x["controller"], x["scenario"]): x for x in r}
    sc = [("gain-20%", "이득 −20 %"), ("nominal", "기준"), ("gain+20%", "이득 +20 %")]
    fig, ax = plt.subplots(figsize=(7, 3.4)); xs = np.arange(3)
    for j, (cn, lab, c) in enumerate((("1.0", "1.0", C1), ("2.0", "2.0", C2))):
        v = [float(g[(cn, s)]["settle_s"]) for s, _ in sc]
        b = ax.bar(xs + (j - .5) * .36, v, .34, color=c, label=lab)
        ax.bar_label(b, fmt="%.0f s", fontsize=8.5)
    ax.set_xticks(xs, [l for _, l in sc]); ax.set_ylabel("정착 시간 [s]"); ax.set_title("플랜트 이득 변화에 따른 정착 시간"); ax.legend(fontsize=8.5); ax.set_ylim(0, 175)
    save(fig, "f_temp_robust.png")


# ---------------------------------------------------------------- 7. 공급 첫 토출
def fig_supply():
    r = rd("control_midterm_supply.csv"); qs = [1, 5, 10, 25, 50, 100]
    g = {(x["version"], int(x["q_uL_min"])): x for x in r}
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.7)); xs = np.arange(len(qs))
    for j, (v, lab, c) in enumerate((("1.0", "1.0", C1), ("2.0i", "2.0 초기안", "#9cc3d5"), ("2.0", "2.0", C2))):
        f = [float(g[(v, q)]["first_delivery_s"]) for q in qs]; o = [float(g[(v, q)]["over_delivery_pct"]) for q in qs]
        ax[0].bar(xs + (j - 1) * .27, f, .25, color=c, label=lab); ax[1].bar(xs + (j - 1) * .27, o, .25, color=c, label=lab)
    for a_ in ax: a_.set_xticks(xs, [f"{q}" for q in qs]); a_.set_xlabel("명령 유량 [µL/min]"); a_.legend(fontsize=8)
    ax[0].set_ylabel("첫 토출 지연 [s]"); ax[0].set_title("첫 토출 지연")
    ax[1].axhline(0, color="k", lw=.7); ax[1].set_ylabel("누적 토출 − 명령 [%]"); ax[1].set_title("누적 토출 오차 (900 s, 100 µL/min 은 540 s)")
    fig.tight_layout(); save(fig, "f_supply.png")


# ---------------------------------------------------------------- 8. 유동 9셀
def fig_flow9():
    r = rd("flow_9cells.csv")
    name = {"plain": "평판", "inline": "정렬", "staggered": "엇갈림"}
    cells = []
    for x in r:
        key = (int(float(x["gap_um"])), x["array"])
        if key not in cells: cells.append(key)
    t45 = {(int(float(x["gap_um"])), x["array"]): float(x["t_complete_2D_s"]) for x in r if float(x["T_C"]) == 45}
    t65 = {(int(float(x["gap_um"])), x["array"]): float(x["t_complete_2D_s"]) for x in r if float(x["T_C"]) == 65}
    vd = {(int(float(x["gap_um"])), x["array"]): float(x["void_pct"]) for x in r if float(x["T_C"]) == 45}
    fig, ax = plt.subplots(1, 2, figsize=(11.5, 3.9)); xs = np.arange(len(cells))
    ax[0].bar(xs - .2, [t45[c] for c in cells], .38, color=C2, label="45 °C"); ax[0].bar(xs + .2, [t65.get(c, np.nan) for c in cells], .38, color=C4, label="65 °C")
    lab = [f"{g} µm\n{name[a]}" for g, a in cells]
    ax[0].set_xticks(xs, lab, fontsize=8); ax[0].set_ylabel("충전 완료 시간 [s]"); ax[0].legend(fontsize=8.5); ax[0].set_title("셀 9종 충전 시간")
    b = ax[1].bar(xs, [vd[c] for c in cells], .6, color=[C1 if a == "plain" else C2 for _, a in cells]); ax[1].bar_label(b, fmt="%.2f", fontsize=7.5)
    ax[1].set_xticks(xs, lab, fontsize=8); ax[1].set_ylabel("보이드 면적률 [%]"); ax[1].set_title("셀 9종 보이드 (45 °C)")
    fig.tight_layout(); save(fig, "f_flow9.png")


def crop_top(src, dst, frac):
    im = Image.open(os.path.join(ROOT, src)); w, h = im.size
    im.crop((0, int(h * frac), w, h)).save(os.path.join(OUT, dst))


# ---------------------------------------------------------------- 9. FEA
def fig_fea():
    r = [x for x in rd("fea_contact.csv") if x["mode"] == "contact" and abs(float(x["h_mm"]) - 0.667) < 1e-3]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.7))
    for g, c in ((100, C1), (200, C2), (300, C4)):
        pts = sorted((float(x["T_C"]), float(x["dgap_center_um"])) for x in r if float(x["gap_um"]) == g)
        ax[0].plot(*zip(*pts), "o-", color=c, label=f"간극 {g} µm")
    ax[0].axhline(1, color=C3, ls="--", lw=.8); ax[0].text(26, 0.93, "설계 기준 1 µm", color=C3, fontsize=8.5)
    ax[0].set(xlabel="셀 온도 [°C]", ylabel="중앙 간극 변화 [µm]", title="온도에 따른 간극 변화 (접촉 모델)", ylim=(-0.1, 1.1)); ax[0].legend(fontsize=8.5); ax[0].grid(alpha=.3)
    h = [1.0, 0.667, 0.444]; v = [0.47201, 0.47191, 0.47185]
    ax[1].plot(h, v, "o-", color=C2); ax[1].invert_xaxis()
    ax[1].set(xlabel="요소 크기 [mm]", ylabel="중앙 간극 변화 [µm]", title="격자 수렴 (200 µm, 65 °C), GCI 0.024 %", ylim=(0.46, 0.48)); ax[1].grid(alpha=.3)
    fig.tight_layout(); save(fig, "f_fea.png")


# ---------------------------------------------------------------- 10. 모터·제어함
def fig_hw():
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
    r = rd("hw_motor_torque_points.csv")
    lab = ["1 µL/min", "25 µL/min", "프라이밍\n100 µL/min"]
    xs = np.arange(3)
    ax[0].bar(xs - .2, [float(x["T_avail_Nm"]) for x in r], .38, color=C2, label="가용 토크")
    ax[0].bar(xs + .2, [float(x["T_req_design_Nm"]) for x in r], .38, color=C1, label="요구 토크")
    for i, x in enumerate(r): ax[0].text(i, 0.30, f"안전율 {x['SF_design']}", ha="center", fontsize=8.5)
    ax[0].set_xticks(xs, lab); ax[0].set_ylabel("토크 [N·m]"); ax[0].set_ylim(0, 0.34); ax[0].set_title("공급 모터 토크 여유"); ax[0].legend(fontsize=8.5, loc="center right")
    f = rd("hw_enclosure_fanfail.csv")
    lab2 = [f"{x['ambient_C']} °C\n{x['load_W']} W" for x in f]
    b = ax[1].bar(np.arange(len(f)), [float(x["steady_inside_fanfail_C"]) for x in f], .55, color=[C2, C2, C4, C3])
    ax[1].bar_label(b, fmt="%.1f °C", fontsize=8.5); ax[1].axhline(50, color=C3, ls="--", lw=.8); ax[1].text(-0.4, 51, "제어함 과열 경보 50 °C", color=C3, fontsize=8.5)
    ax[1].set_xticks(np.arange(len(f)), lab2); ax[1].set_ylabel("팬 정지 시 제어함 온도 [°C]"); ax[1].set_ylim(0, 62); ax[1].set_title("냉각 팬 정지 시 제어함 정상 온도")
    fig.tight_layout(); save(fig, "f_hw.png")


# ---------------------------------------------------------------- 11. 영상
def fig_vision_frames():
    fr = [("validation/figures/vision_frame_nominal.png", "정상"), ("validation/figures/vision_frame_low_contrast.png", "저대비"), ("validation/figures/vision_frame_reflection.png", "반사광"), ("validation/figures/vision_frame_severe_blur.png", "심한 흐림")]
    fig, ax = plt.subplots(1, 4, figsize=(12, 3.3))
    for a, (p, t) in zip(ax, fr):
        a.imshow(Image.open(os.path.join(ROOT, p))); a.set_title(t); a.axis("off")
    fig.tight_layout(); save(fig, "f_vision_frames.png")


def fig_vision():
    r = [x for x in rd("vision2_tracking_summary.csv") if x["split"] == "valid_new"]
    order = [("nominal", "정상"), ("dim", "어두운 조명"), ("low_contrast", "저대비"), ("transient_occlusion", "일시 가림"), ("reflection", "반사광"), ("persistent_occlusion", "지속 가림")]
    g = {x["cond"]: x for x in r}
    fig, ax = plt.subplots(figsize=(10, 3.8)); xs = np.arange(len(order))
    v1 = [float(g[c]["v1_output_pct"]) for c, _ in order]; v2 = [float(g[c]["v2_output_pct"]) for c, _ in order]
    ax.bar(xs - .2, v1, .38, color=C1, label="1.0 추적")
    b = ax.bar(xs + .2, v2, .38, color=C2, label="Vision 2.0")
    for i, (c, _) in enumerate(order):
        m = float(g[c]["v2_MAE_mm"]); ax.text(i + .2, v2[i] + 2, f"{v2[i]:.1f} %\nMAE {m:.3f} mm", ha="center", fontsize=7.6)
    ax.set_xticks(xs, [l for _, l in order]); ax.set_ylabel("선단 위치 출력 비율 [%]"); ax.set_ylim(0, 118); ax.legend(fontsize=8.5, loc="upper right")
    ax.set_title("조명·가림 조건별 선단 추적 (처음 쓰는 검증 영상)")
    save(fig, "f_vision.png")


def fig_mu():
    r = [x for x in rd("mu_calibration.csv") if x["step"] == "prediction"]
    lab = {"G200-inline-d1.3-p3.5-h65": "200 µm 정렬 45 °C\n(보정에 사용)", "G100-staggered-d1.3-p3.5-h65": "100 µm 엇갈림\n65 °C", "G300-inline-d1.3-p3.5-h65": "300 µm 정렬\n55 °C", "G200-plain": "200 µm 평판\n35 °C"}
    fig, ax = plt.subplots(figsize=(9, 3.6)); xs = np.arange(len(r))
    a = [abs(float(x["err_uncal_pct"])) for x in r]; b = [abs(float(x["err_cal_pct"])) for x in r]
    b1 = ax.bar(xs - .2, a, .38, color=C1, label="보정 전"); b2 = ax.bar(xs + .2, b, .38, color=C2, label="보정 후")
    ax.bar_label(b1, fmt="%.1f %%", fontsize=8); ax.bar_label(b2, fmt="%.1f %%", fontsize=8)
    ax.axhline(10, color=C3, ls="--", lw=.8); ax.text(3.45, 10.6, "목표 10 %", color=C3, fontsize=8.5, ha="right")
    ax.set_xticks(xs, [lab[x["cell"]] for x in r], fontsize=8.5); ax.set_ylabel("충전 시간 예측 오차 [%]"); ax.set_ylim(0, 26); ax.legend(fontsize=8.5)
    ax.set_title("영상 기반 점도 보정 전후 예측 오차")
    save(fig, "f_mu.png")


# ---------------------------------------------------------------- 12. 최적화 · 추천 · 통합
def fig_pareto():
    r = rd("opt_bump_array.csv")
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for arr, mk, lab in (("inline", "s", "정렬 배열"), ("staggered", "^", "엇갈림 배열")):
        s = [x for x in r if x["array"] == arr]
        ax.scatter([float(x["t_fill_s"]) for x in s], [float(x["void_pct"]) for x in s], marker=mk, s=26, alpha=.75, label=lab, color=C2 if arr == "inline" else C4)
    base = [x for x in r if x["label"].startswith("CAD-G100-inline")][0]
    best = min(r, key=lambda x: float(x["score"]))
    ax.scatter(float(base["t_fill_s"]), float(base["void_pct"]), s=150, facecolors="none", edgecolors="k", lw=1.5, label="CAD 기본 (d1.3 p3.5)")
    ax.scatter(float(best["t_fill_s"]), float(best["void_pct"]), s=170, marker="*", color=C3, label="최고 점수 후보")
    ax.set(xlabel="충전 완료 시간 [s]", ylabel="보이드 면적률 [%]", title="범프 배열 72개 후보 (100 µm, 45 °C)"); ax.grid(alpha=.3); ax.legend(fontsize=8.5)
    save(fig, "f_pareto.png")


def fig_integ():
    r = rd("integrated_24_summary_common.csv")
    lab = ["A 1.0\n결과", "B 1.0 설계\n(2.0 모델)", "C0 2.0\n(피드백 없음)", "C 2.0 전체"]
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.7)); xs = np.arange(4); cols = [C1, C1, "#7fb3c4", C2]
    b = ax[0].bar(xs, [int(x["completed"].split("/")[0]) for x in r], .6, color=cols); ax[0].bar_label(b, labels=[x["completed"] for x in r], fontsize=9)
    ax[0].set_xticks(xs, lab, fontsize=8.5); ax[0].set_ylim(0, 27); ax[0].set_ylabel("600 s 안에 충전 완료한 조건 수"); ax[0].set_title("24조건 충전 완료")
    b = ax[1].bar(xs, [float(x["mean_cycle_common_s"]) for x in r], .6, color=cols); ax[1].bar_label(b, fmt="%.1f s", fontsize=9)
    ax[1].set_xticks(xs, lab, fontsize=8.5); ax[1].set_ylabel("평균 사이클 시간 [s]"); ax[1].set_title("공통 18조건 평균 사이클 (예열 + 충전)"); ax[1].set_ylim(0, 290)
    fig.tight_layout(); save(fig, "f_integ.png")


def fig_safety():
    r = rd("safety_v2_summary.csv"); g = {x["version"]: x for x in r}
    def frac(v): return int(v.split("/")[0])
    cats = ["기존 고장 20종\n감지", "신규 고장 14종\n감지", "복합 고장 8종\n감지", "복합 고장 8종\n근본 원인 일치"]
    vals = {v: [int(g[v]["old20_detected"]), frac(g[v]["new_detected"]), frac(g[v]["composite_detected"]), frac(g[v]["composite_root_ok"])] for v in ("1.0", "2.0")}
    fig, ax = plt.subplots(figsize=(8.5, 3.4)); xs = np.arange(4)
    b1 = ax.bar(xs - .2, vals["1.0"], .38, color=C1, label="1.0"); b2 = ax.bar(xs + .2, vals["2.0"], .38, color=C2, label="2.0")
    ax.bar_label(b1, fontsize=9); ax.bar_label(b2, fontsize=9)
    ax.set_xticks(xs, cats, fontsize=8.8); ax.set_ylabel("건수"); ax.set_ylim(0, 24); ax.legend(fontsize=8.5); ax.set_title("고장 주입 시험 (42개 시나리오)")
    save(fig, "f_safety.png")


def fig_fea_sign():
    r = [x for x in rd("fea_gap_sign_decomposition.csv")]
    cases = []
    for x in r:
        if x["case"] not in cases: cases.append(x["case"])
    short = {cases[0]: "접촉\n(기준)", cases[1]: "접합\n(기준)", cases[2]: "접합\nPET α=유리", cases[3]: "접합\n석영 α=유리", cases[4]: "접합\nPET ν=0", cases[5]: "접촉\nPET α=유리"}
    fig, ax = plt.subplots(figsize=(10, 3.8)); xs = np.arange(len(cases))
    for j, (gap, c) in enumerate(((200, C2), (300, C4))):
        v = [float(next(x for x in r if x["case"] == k and int(x["gap_um"]) == gap)["dgap_center_um"]) for k in cases]
        b = ax.bar(xs + (j - .5) * .38, v, .36, color=c, label=f"{gap} µm"); ax.bar_label(b, fmt="%+.2f", fontsize=7.5)
    ax.axhline(0, color="k", lw=.7); ax.axhspan(-1, 1, color="#2a8a8a", alpha=.06); ax.text(len(cases) - .5, .9, "목표 |Δh| ≤ 1 µm", ha="right", fontsize=8, color="#2a8a8a")
    ax.set_xticks(xs, [short[k] for k in cases], fontsize=8.5); ax.set_ylabel("65 °C 셀 중앙 간극 변화 [µm]")
    ax.set_title("간극 변화 부호 분해: 스페이서 팽창(+) 대 석영–유리 열팽창 차이 굽힘(−)"); ax.legend(fontsize=8.5)
    save(fig, "f_fea_sign.png")


def fig_git():
    fig, ax = plt.subplots(figsize=(11, 2.6)); ax.set(xlim=(0, 1), ylim=(0, 1)); ax.axis("off")
    st = ["Issue 등록\n문제·목표", "기능 브랜치\nfeat/· fix/", "커밋\n코드·결과·캡처", "PR 생성\n변경 요약·결과표", "코드 리뷰\n지적 사항", "수정 커밋\n리뷰 반영", "main 병합\nIssue 종료"]
    w = 0.12
    for i, t in enumerate(st):
        x = 0.005 + i * 0.142
        box(ax, x, 0.3, w, 0.45, t, fs=9, fc="#e6f2e2" if i == 6 else "#eef4f7")
        if i: arrow(ax, (x - 0.021, 0.525), (x - 0.001, 0.525))
    ax.add_patch(FancyArrowPatch((0.005 + 5 * 0.142 + w / 2, 0.3), (0.005 + 4 * 0.142 + w / 2, 0.3), connectionstyle="arc3,rad=-0.6", arrowstyle="-|>", mutation_scale=10, color=C3, lw=1))
    ax.text(0.005 + 4.5 * 0.142 + w / 2, 0.02, "재검토", ha="center", fontsize=8.5, color=C3)
    save(fig, "f_git.png")


def fig_compare():
    """1.0 대비 2.0 의 주요 지표 (낮을수록 좋은 지표, 1.0 = 100 %)."""
    t = {(x["controller"], x["scenario"]): x for x in rd("control_midterm_temperature.csv")}
    sp = {(x["version"], x["q_uL_min"]): x for x in rd("control_midterm_supply.csv")}
    ig = rd("integrated_24_summary_common.csv"); A = ig[0]; C = [x for x in ig if x["mode"].startswith("C ")][-1]
    sf = {x["version"]: x for x in rd("safety_v2_summary.csv")}
    def tv(ctrl, sc, k): return float(t[(ctrl, sc)][k])
    def miss(v): r = sf[v]; return 42 - (int(r["old20_detected"]) + int(r["new_detected"].split("/")[0]) + int(r["composite_root_ok"].split("/")[0]))
    items = [("온도 정착 시간", tv("1.0", "nominal", "settle_s"), tv("2.0", "nominal", "settle_s"), "s"),
             ("열손실 외란 최대 편차", tv("1.0", "loss", "loss_max_dev_C"), tv("2.0", "loss", "loss_max_dev_C"), "°C"),
             ("외란 후 ±0.2 °C 복귀", tv("1.0", "loss", "recovery_0p2_s"), tv("2.0", "loss", "recovery_0p2_s"), "s"),
             ("첫 토출 (25 µL/min)", float(sp[("1.0", "25")]["first_delivery_s"]), float(sp[("2.0", "25")]["first_delivery_s"]), "s"),
             ("평균 사이클 (공통 조건)", float(A["mean_cycle_common_s"]), float(C["mean_cycle_common_s"]), "s"),
             ("놓친 고장·근본 원인 오판", miss("1.0"), miss("2.0"), "건")]
    items = [i for i in items if i[1] is not None and i[2] is not None]
    fig, ax = plt.subplots(figsize=(9.5, 0.62 * len(items) + 1.2)); ys = np.arange(len(items))[::-1]
    ax.barh(ys + .18, [100] * len(items), .34, color=C1, label="1.0 (선행 모델)")
    rel = [100 * b / a if a else 0 for _, a, b, _ in items]
    ax.barh(ys - .18, rel, .34, color=C2, label="2.0")
    for y, (n, a, b, u), r in zip(ys, items, rel):
        ax.text(101, y + .18, f"{a:g} {u}", va="center", fontsize=8.5, color="#555")
        ax.text(r + 1, y - .18, f"{b:g} {u}  ({r - 100:+.0f} %)", va="center", fontsize=8.5, color=C2)
    ax.set_yticks(ys, [i[0] for i in items]); ax.set_xlim(0, 135); ax.set_xlabel("1.0 대비 비율 [%] (낮을수록 좋음)")
    ax.legend(fontsize=8.5, loc="lower right"); ax.set_title("영역별 개선 요약 (시뮬레이션값)")
    save(fig, "f_compare.png")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for n in sys.argv[1:]: globals()["fig_" + n](); print("ok", n)
        sys.exit()
    for f in (fig_overview, fig_cuf, fig_arch, fig_ctrl, fig_fsm, fig_temp, fig_temp_robust, fig_supply, fig_flow9, fig_fea, fig_hw,
              fig_vision_frames, fig_vision, fig_mu, fig_pareto, fig_integ, fig_safety, fig_git, fig_fea_sign, fig_compare):
        f(); print("ok", f.__name__)
    crop_top("validation/figures/flow_void_maps.png", "f_void_maps.png", 0.115)
