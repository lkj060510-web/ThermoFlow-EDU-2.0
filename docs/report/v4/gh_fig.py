"""GitHub 이력 그림 (API 자료): 브랜치 → PR → main 흐름과 Issue 상태."""
import json, os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch
for f in fm.findSystemFonts():
    if "NanumBarunGothic" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = ["NanumBarunGothic", "DejaVu Sans"]
HERE = os.path.dirname(os.path.abspath(__file__))
desc = {13: "개발 기록·원본 자료 점검", 14: "1.0 기준선 재보정·온도 제어기 재조정", 21: "1.0 24조건 결과 재현",
        22: "설계 입력 인터페이스 반영", 23: "하드웨어·해석·영상·통합·시뮬레이터", 24: "영상 기반 점도 보정·시연 영상·보고서", 25: "최종 산출물 정리"}
prs = sorted(json.load(open("/tmp/prs.json")), key=lambda p: p["n"])
iss = json.load(open("/tmp/issues.json"))
fig = plt.figure(figsize=(12, 5.2), dpi=200); ax = fig.add_axes([0, 0, 0.66, 1]); ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 9)
ax.plot([8.6, 8.6], [0.4, 8.4], color="#1f3a5f", lw=5, solid_capstyle="round"); ax.text(8.6, 8.65, "main", ha="center", fontsize=11, fontweight="bold", color="#1f3a5f")
for i, p in enumerate(prs):
    y = 7.8 - i * 1.12
    ax.add_patch(FancyBboxPatch((0.1, y - 0.36), 3.6, 0.72, boxstyle="round,pad=0.02", fc="#eef6f5", ec="#1f7a7a"))
    ax.text(0.25, y, p["h"], va="center", fontsize=8.3, family="DejaVu Sans Mono", color="#1f3a5f")
    ax.annotate("", xy=(4.2, y), xytext=(3.75, y), arrowprops=dict(arrowstyle="-|>", color="#1f7a7a"))
    ax.add_patch(FancyBboxPatch((4.25, y - 0.36), 3.9, 0.72, boxstyle="round,pad=0.02", fc="white", ec="#6b4f8a"))
    ax.text(4.4, y + 0.12, f"PR #{p['n']}  병합 {p['m'][5:10].replace('-', '/')}", va="center", fontsize=8.3, fontweight="bold", color="#6b4f8a")
    ax.text(4.4, y - 0.17, desc[p["n"]], va="center", fontsize=7.8, color="#24323f")
    ax.annotate("", xy=(8.5, y), xytext=(8.2, y), arrowprops=dict(arrowstyle="-|>", color="#6b4f8a"))
ax2 = fig.add_axes([0.70, 0.08, 0.29, 0.84]); ax2.axis("off")
closed = sum(1 for x in iss if x["s"] == "closed"); opn = [x for x in iss if x["s"] == "open"]
ax2.text(0, 1.0, "Issue 현황", fontsize=12, fontweight="bold", color="#1f3a5f", va="top")
ax2.barh([0.78], [closed], color="#1f7a7a", height=0.08); ax2.barh([0.78], [len(opn)], left=[closed], color="#d9822b", height=0.08)
ax2.text(0, 0.68, f"전체 {len(iss)}건: 완료 {closed}건, 진행 중 {len(opn)}건", fontsize=9, va="top")
ax2.set_xlim(0, len(iss) + 1); ax2.set_ylim(0, 1.02)
lines = ["완료 Issue 분류", "  기준선 재보정·재현 2건", "  해석·계산 보강 2건", "  영상·모델 보정 2건", "  CAD·도면·회로 1건", "  연동·영상·기록 4건", "  하드웨어 설계 입력 6건", "", "진행 중", "  #4 보이드 F1 개선 (0.78 → 목표 0.90)"]
ax2.text(0, 0.55, "\n".join(lines), fontsize=8.6, va="top", linespacing=1.55, color="#24323f")
fig.savefig(os.path.join(HERE, "img", "d_github.png"), dpi=200, bbox_inches="tight", facecolor="white"); print("ok", closed, len(opn))
