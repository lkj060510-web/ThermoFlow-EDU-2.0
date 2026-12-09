"""CalculiX 결과(.frd)에서 단면 컨투어를 그린다 (보고서 그림, 실제 해석 결과 파일 사용).
열: analysis/thermal/runs/cellth_m3_a25_h10.frd (단위 발열 → 65 °C 유지 조건으로 선형 환산, cell_thermal_cases.py 와 같은 방법)
구조: analysis/structural/contact/g200_T65_h0.667_contact.frd (200 µm, 65 °C, 무마찰 접촉, 마지막 증분)"""
import os, sys, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib import font_manager as fm
for f in ("NanumBarunGothic.ttf", "NanumBarunGothicBold.ttf"): fm.fontManager.addfont("/usr/share/fonts/truetype/nanum/" + f)
plt.rcParams["font.family"] = ["NanumBarunGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis", "structural")); import run_fea as rf
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img")

def read_frd(p, want):
    nodes, res, cur, blk = {}, {}, None, None
    for line in open(p, errors="ignore"):
        if line.startswith("    2C"): blk = "N"; continue
        if line.startswith(" -4"):
            name = line.split()[1]; blk = name if name in want else "skip"; cur = {}; res.setdefault(name, []).append(cur) if blk != "skip" else None; continue
        if line.startswith(" -3"): blk = None; continue
        if line.startswith(" -1") and blk:
            if blk == "N": nodes[int(line[3:13])] = (float(line[13:25]), float(line[25:37]), float(line[37:49]))
            elif blk != "skip": cur[int(line[3:13])] = [float(line[13 + 12 * k:25 + 12 * k]) for k in range((len(line.rstrip()) - 13) // 12)]
    return nodes, res

def plane(nodes, axis):
    v = np.array([c[axis] for c in nodes.values()]); vals, cnt = np.unique(np.round(v, 4), return_counts=True)
    return vals[np.argmax(cnt)]

def mask_long(tri, L):
    x, y = tri.x[tri.triangles], tri.y[tri.triangles]
    e = np.max([np.hypot(x[:, i] - x[:, (i + 1) % 3], y[:, i] - y[:, (i + 1) % 3]) for i in range(3)], axis=0); tri.set_mask(e > L)

fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw=dict(width_ratios=[1.25, 1]))
# 열
p = os.path.join(ROOT, "analysis", "thermal", "runs", "cellth_m3_a25_h10")
N, R = read_frd(p + ".frd", {"NDTEMP"}); T = R["NDTEMP"][-1]
d = rf.parse_dat(p + ".dat"); roi = np.array([v[0] for v in d["T"][0].values()]); Ta, Ts = 25.0, 65.0
s = (Ts - Ta) / (roi.mean() - Ta)
ids = np.array(list(N)); xyz = np.array([N[i] for i in ids]); tt = np.array([T.get(i, [np.nan])[0] for i in ids]); tt = Ta + s * (tt - Ta)
yc = np.median(xyz[:, 1]); band = np.abs(xyz[:, 1] - yc) < 0.9
band = np.abs(xyz[:, 1] - yc) < 2.2
o = np.argsort(-np.abs(xyz[band, 1] - yc))
cs = ax[0].scatter(xyz[band, 0][o], xyz[band, 2][o], c=tt[band][o], s=16, marker="s", cmap="inferno", edgecolors="none")
plt.colorbar(cs, ax=ax[0], label="온도 [°C]")
ax[0].set(xlabel="x [mm]", ylabel="z [mm]", title=f"셀 모듈 정상상태 열해석: 중앙 단면 ±2.2 mm 절점 온도 (마이카 3 mm, 외기 25 °C, 관찰영역 평균 65 °C)\n유지 전력 {s * 44 * 40 * 0.3 / 1000:.2f} W, 관찰영역 편차 {s * (roi.max() - roi.min()):.2f} °C", )
ax[0].title.set_fontsize(9.5); ax[0].set_aspect("auto")
# 구조
p = os.path.join(ROOT, "analysis", "structural", "contact", "g200_T65_h0.667_contact.frd")
N, R = read_frd(p, {"DISP"}); U = R["DISP"][-1]
ids = np.array(list(N)); xyz = np.array([N[i] for i in ids]); uz = np.array([U.get(i, [0, 0, 0])[2] for i in ids]) * 1000
x0 = xyz[:, 0].min(); m = np.abs(xyz[:, 0] - x0) < 1e-3
tri = mtri.Triangulation(xyz[m, 1], xyz[m, 2]); mask_long(tri, 1.25)
cs = ax[1].tricontourf(tri, uz[m], levels=24, cmap="viridis"); ax[1].plot(xyz[m, 1], xyz[m, 2], ".", ms=1.2, color="k", alpha=.4)
plt.colorbar(cs, ax=ax[1], label="z 방향 변위 [µm]")
ax[1].set(xlabel="y [mm] (대칭면 x = %.0f mm)" % x0, ylabel="z [mm]", title="셀 적층 열-구조 접촉 해석 (200 µm, 65 °C, 1/4 대칭)\n점: 절점 (요소 0.667 mm)"); ax[1].title.set_fontsize(9.5)
fig.tight_layout(); fig.savefig(os.path.join(IMG, "f_fea_contours.png"), dpi=200)
print("roi mean", roi.mean(), "s", s, "uz range", uz[m].min(), uz[m].max())
