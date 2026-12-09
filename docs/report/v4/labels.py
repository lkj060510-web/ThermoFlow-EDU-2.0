"""라벨 그림: 선행 장비 구성(중간 단계 CAD 화면에 모듈 표기), 2.0 장비 번호 표기, 표지 이미지."""
import os, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from PIL import Image, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(HERE, "img")
for f in fm.findSystemFonts():
    if "NanumBarunGothic" in f: fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "NanumBarunGothic"

def trim(p, pad=20):
    im = Image.open(p).convert("RGB"); bg = Image.new("RGB", im.size, (255, 255, 255))
    bb = ImageChops.difference(im, bg).getbbox()
    if bb: im = im.crop((max(0, bb[0]-pad), max(0, bb[1]-pad), min(im.width, bb[2]+pad), min(im.height, bb[3]+pad)))
    im.save(p)

# 표지
im = Image.open(os.path.join(IMG, "hero_cover.png")).convert("RGB"); im.save(os.path.join(IMG, "cover_render.png")); trim(os.path.join(IMG, "cover_render.png"))

# 2.0 장비 번호 표기
L = json.load(open(os.path.join(IMG, "hero_labels.json")))["hero_iso"]
L["post_0_0"] = [1000, 1320]
im = Image.open(os.path.join(IMG, "hero_iso.png")).convert("RGB")
items = [("camera", "카메라", "L"), ("ring_light", "링 조명", "L"), ("post_0_0", "알루미늄 프로파일 프레임", "L"),
         ("syringe_barrel", "시린지", "L"), ("stepper", "스테퍼 모터·리드스크루", "L"), ("reservoir", "개방 저장부", "L"),
         ("quartz", "관찰 셀 (석영 상판·범프 기판)", "R"), ("heater", "히터·온도 센서 (셀 아래)", "R"), ("MC2_shell", "제어함", "R"),
         ("MC2_estop_head", "비상정지 버튼", "R"), ("MC4_Delta_fan", "배기 팬 (제어함 상부)", "R"), ("guard_right", "투명 가드", "R")]
fig = plt.figure(figsize=(12, 7.4), dpi=200); ax = fig.add_axes([0.24, 0, 0.52, 1]); ax.imshow(im); ax.axis("off")
W, H = im.size
items = sorted(items, key=lambda r: (r[2], L[r[0]][1]))
ly = {"L": 0.06, "R": 0.06}
for i, (k, name, side) in enumerate(items, 1):
    x, y = L[k]
    tx = -0.04 * W if side == "L" else 1.04 * W
    ty = ly[side] * H; ly[side] += 0.165
    ax.annotate(f"{i}  {name}", xy=(x, y), xytext=(tx, ty), textcoords="data", annotation_clip=False,
                ha="right" if side == "L" else "left", va="center", fontsize=11.5, fontweight="bold", color="#1f3a5f",
                arrowprops=dict(arrowstyle="-|>", color="#1f7a7a", lw=1.3, shrinkA=4, shrinkB=2),
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#1f7a7a", lw=1))
    ax.plot([x], [y], "o", ms=6, mfc="#d9822b", mec="white", mew=1.2)
ax.set_xlim(0, W); ax.set_ylim(H, 0)
p = os.path.join(IMG, "p_v2_labeled.png"); fig.savefig(p, dpi=200, facecolor="white", bbox_inches="tight"); plt.close(fig); trim(p)

# 선행 장비 (중간 단계 CAD 화면)
M = "/tmp/midimg"
a = Image.open(os.path.join(M, "m-004.jpg")).convert("RGB").crop((118, 33, 445, 372))
b = Image.open(os.path.join(M, "m-002.jpg")).convert("RGB").crop((110, 10, 527, 320))
fig, axs = plt.subplots(1, 2, figsize=(12.5, 5.6), dpi=200, gridspec_kw=dict(width_ratios=[a.width / a.height, b.width / b.height]))
def lab(ax, xy, txt, xyt):
    ax.annotate(txt, xy=xy, xytext=xyt, fontsize=11, fontweight="bold", color="#1f3a5f", ha="center", annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>", color="#d9822b", lw=1.6), bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#d9822b"))
ax = axs[0]; ax.imshow(a); ax.axis("off"); ox, oy = 118, 33
lab(ax, (325 - ox, 72 - oy), "프레임", (90, 18))
lab(ax, (293 - ox, 200 - oy), "카메라·조명", (60, 150))
lab(ax, (318 - ox, 228 - oy), "제어함", (290, 120))
lab(ax, (295 - ox, 278 - oy), "셀·공급 모듈", (300, 300))
ax.set_title("(a) 선행 장비 전체 배치", fontsize=12, color="#24323f")
ax = axs[1]; ax.imshow(b); ax.axis("off"); ox, oy = 110, 10
lab(ax, (216 - ox, 205 - oy), "시린지 공급부", (60, 40))
lab(ax, (171 - ox, 248 - oy), "구동 모터", (40, 290))
lab(ax, (290 - ox, 268 - oy), "개방 저장부·공급 경로", (190, 140))
lab(ax, (338 - ox, 270 - oy), "관찰 셀", (370, 200))
lab(ax, (330 - ox, 290 - oy), "온도 제어부 (히터)", (330, 300))
ax.set_title("(b) 시린지 공급부와 관찰 셀", fontsize=12, color="#24323f")
fig.tight_layout(); p = os.path.join(IMG, "p_v1_labeled.png"); fig.savefig(p, dpi=200, facecolor="white", bbox_inches="tight"); plt.close(fig); trim(p)
print("ok")
