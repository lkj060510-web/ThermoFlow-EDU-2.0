"""실행 증거 캡처 시트: 렌더/그래프 PNG + 실제 실행 로그(터미널 출력)를 한 장으로. 사용: python capture_sheet.py out.png "제목" img1 [img2] -- log.txt"""
import sys, os, datetime
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.fontManager.addfont("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"); font_manager.fontManager.addfont("/usr/share/fonts/truetype/nanum/NanumGothicCoding.ttf")
plt.rcParams["font.family"] = "NanumGothic"
a = sys.argv[1:]; out, title = a[0], a[1]; k = a.index("--"); imgs = a[2:k]; log = a[k + 1]
txt = open(log, encoding="utf-8").read().rstrip().splitlines()[-40:]
fig = plt.figure(figsize=(16, 9))
n = len(imgs)
for i, p in enumerate(imgs):
    ax = fig.add_axes([0.01 + i * (0.6 / n), 0.06, 0.6 / n - 0.01, 0.84]); ax.imshow(plt.imread(p)); ax.axis("off")
    ax.set_title(os.path.basename(p), fontsize=8)
ax = fig.add_axes([0.62, 0.06, 0.37, 0.84]); ax.set_facecolor("#111"); ax.set_xticks([]); ax.set_yticks([])
ax.text(0.01, 0.99, "$ " + os.path.basename(log) + "\n" + "\n".join(t[:110] for t in txt), va="top", ha="left", color="#d8f5d0",
        family=["NanumGothicCoding", "DejaVu Sans Mono"], fontsize=(9.5 if len(txt) <= 20 else 6.6), transform=ax.transAxes)
fig.suptitle(title + f"   (캡처 생성 {datetime.datetime.now():%Y-%m-%d %H:%M} UTC, 헤드리스 실행)", fontsize=12)
fig.savefig(out, dpi=110); print("saved", out)
