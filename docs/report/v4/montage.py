"""6장 화면 설명 그림: 전체 화면 영역 표기, 단계별 화면, 고장 주입 화면."""
import os, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, FancyBboxPatch
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); CAP = os.path.join(HERE, "cap"); IMG = os.path.join(HERE, "img")
for f in fm.findSystemFonts():
    if "NanumBarunGothic" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = ["NanumBarunGothic", "DejaVu Sans"]
L = json.load(open(os.path.join(CAP, "capture_disp_log.json"))); M = json.load(open(os.path.join(CAP, "capture_log.json")))
O = lambda n: Image.open(os.path.join(CAP, n + ".png")).convert("RGB")
ORANGE = "#ff9f1c"

# 1. 전체 화면 영역
im = O("ui_full_idle"); R = L["rects"]
fig = plt.figure(figsize=(12, 7.5), dpi=200); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
regions = [("left", "① 공정 조건·조작"), ("view3d", "② 3D 장비"), ("right", "③ 셀 관찰·영상 분석·로그"), ("charts", "④ 실시간 그래프"), ("tabs", "⑤ 실험·비교·추천·정밀 계산 탭"), ("kpi", "⑥ 상태 막대")]
for k, name in regions:
    x, y, w, h = [v * 2 for v in R[k]]
    if k == "tabs": h = min(h, 2000 - y - 6)
    ax.add_patch(Rectangle((x + 4, y + 4), w - 8, h - 8, fill=False, ec=ORANGE, lw=2.4))
    ax.text(x + 18, y + 22 if k != "kpi" else y + h - 8, name, color="black", fontsize=11, fontweight="bold", va="top" if k != "kpi" else "bottom",
            bbox=dict(boxstyle="round,pad=0.3", fc=ORANGE, ec="none"))
fig.savefig(os.path.join(IMG, "s_ui.png"), dpi=200, facecolor="white"); plt.close(fig)

# 2. 단계별 화면
def cell(n):
    return O(n).crop((20, 80, 660, 725))
def chart(n):
    return O(n).crop((0, 0, 958, 302))
D = lambda k: L[k]
steps = [
    ("① 대기 (START 전)", O("v3d_hero"), "셀 25.0 °C, 히터 꺼짐\n안전 릴레이 개방"),
    ("② 예열 중", chart("preheat_charts"), f"셀 {M['preheat']['T']:.1f} °C, 히터 {M['preheat']['P']:.1f} W\n모델 피드포워드로 가열"),
    ("③ 목표 온도 도달", chart("stable_charts"), f"셀 {M['stable']['T']:.2f} °C\n±0.5 °C 안에 10 s 유지 → 안정"),
    ("④ 프라이밍", O("priming_3d"), "시린지 100 µL/min 축력 형성\n예측 제동으로 목표 유량 전환"),
    ("⑤ 토출 초기", cell("disp_early_right"), f"충전 {D('disp_early')['fill']*100:.0f} %, 선단 {D('disp_early')['x']:.1f} mm\n보이드 {D('disp_early')['void']:.2f} %"),
    ("⑥ 토출 중간", cell("disp_mid_right"), f"충전 {D('disp_mid')['fill']*100:.0f} %, 선단 {D('disp_mid')['x']:.1f} mm\n보이드 {D('disp_mid')['void']:.2f} %"),
    ("⑦ 토출 후반", cell("disp_late_right"), f"충전 {D('disp_late')['fill']*100:.0f} %, 선단 {D('disp_late')['x']:.1f} mm\n보이드 {D('disp_late')['void']:.2f} %"),
    ("⑧ 충전 완료", cell("done_right"), f"충전 {D('done')['fill']*100:.1f} %, 보이드 {D('done')['void']:.2f} %\n저장부 {D('done')['V']:.0f} µL"),
]
fig, axs = plt.subplots(2, 4, figsize=(13, 7.2), dpi=200, gridspec_kw=dict(wspace=0.06, hspace=0.32))
for a, (t, im, note) in zip(axs.ravel(), steps):
    a.imshow(im); a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values(): s.set_color("#1f3a5f"); s.set_linewidth(1.2)
    a.set_title(t, fontsize=11.5, fontweight="bold", color="#1f3a5f", loc="left")
    a.text(0.5, -0.03, note, transform=a.transAxes, ha="center", va="top", fontsize=8.6, color="#24323f", linespacing=1.4)
for i in range(7):
    r, c = divmod(i, 4)
    if c < 3: fig.text(0.125 + (c + 1) * 0.1952 - 0.006, 0.76 - r * 0.43, "▶", fontsize=11, color=ORANGE, ha="center")
fig.savefig(os.path.join(IMG, "s_steps.png"), dpi=200, facecolor="white", bbox_inches="tight"); plt.close(fig)

# 3. 고장 주입
cases = [("냉각 팬 정지", "fan"), ("온도 센서 단선", "sensor"), ("카메라 가림", "vision"), ("가드 채널 지락", "guard"), ("E-STOP", "estop")]
fig, axs = plt.subplots(2, 5, figsize=(14, 4.9), dpi=200, gridspec_kw=dict(height_ratios=[0.51, 0.73], wspace=0.05, hspace=0.08))
for j, (t, k) in enumerate(cases):
    a = axs[0, j]; a.imshow(O(k + "_3d")); a.set_xticks([]); a.set_yticks([]); a.set_title(t, fontsize=11, fontweight="bold", color="#c0392b")
    a = axs[1, j]; n = k + "_log" if os.path.exists(os.path.join(CAP, k + "_log.png")) else k + "_kpi"
    a.imshow(O(n)); a.set_xticks([]); a.set_yticks([])
    m = M[k]; KO = dict(COOLING="냉각 이상", SENSOR="온도센서 이상", VISION="영상 추적 실패", GUARD="가드 채널 불일치", ESTOP="비상정지")
    a.set_xlabel(f"고장 정지 · 1차 원인: {KO[m['root']]}", fontsize=9)
fig.savefig(os.path.join(IMG, "s_faults.png"), dpi=200, facecolor="white", bbox_inches="tight"); plt.close(fig)
print("ok")
