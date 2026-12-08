"""F05/F06 영상 선단 추적 및 결함 분류 — 합성 영상 독립 검증.
정답은 2D 솔버(별도 시드)의 충전장에서 생성. 실제 카메라 영상이 아님(합성 데이터)."""
from common import *
import numpy as np, cv2
from thermoflow.geometry import CellGeometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.vision import (Camera, Disturb, render_world, camera_image, truth_masks, TrackerV1, TrackerV2,
                               classify_defects_v1, classify_defects_v2, mask_scores, object_scores, RECT_PX_PER_MM)

L = Log("run_vision.log")
cam = Camera()
CONDS = {
    "nominal": lambda i, n: Disturb(seed=i),
    "reflection": lambda i, n: Disturb(seed=i, reflections=3),
    "blur_moderate": lambda i, n: Disturb(seed=i, blur=2.0),
    "low_contrast": lambda i, n: Disturb(seed=i, contrast=0.35, gain_grad=0.4, noise=3.0),
    "transient_occlusion": lambda i, n: Disturb(seed=i, occlude=(1,) if n // 3 <= i < n // 3 + 3 else None),
    "persistent_occlusion": lambda i, n: Disturb(seed=i, occlude=(1, 2) if i >= n // 2 else None),
    "severe_blur": lambda i, n: Disturb(seed=i, blur=6.0, noise=4.0),
}
cells = {"plain": CellGeometry(array="plain"), "staggered": CellGeometry(array="staggered")}
rows = []; defect_rows = []
example = None
for cname, g in cells.items():
    r = simulate_hs2d(g, dx_mm=0.2, theta_sigma_deg=6.0, seed=11, snapshot_every_s=0.25)
    L.p(cname, "frames", len(r.snapshots), "void%", r.void_ratio[-1] * 100)
    open_ = ~r.solid
    frames = [(0.0, np.zeros_like(r.final_f), np.zeros_like(r.solid))] + [(t, f.astype(float), v) for t, f, v in r.snapshots]
    n = len(frames)
    for cond, mk in CONDS.items():
        t1, t2 = TrackerV1(cam), TrackerV2(cam, g)
        e1, e2, out1, out2, bad1, bad2 = [], [], 0, 0, 0, 0
        stop_frames = 0
        for i, (t, f, v) in enumerate(frames):
            truth_x = (f * open_).sum() / open_.sum(0).mean() * 0.2
            img = camera_image(render_world(f, r.solid, g), cam, mk(i, n))
            o1, o2 = t1.step(img, t), t2.step(img, t)
            if o1["x"] is not None:
                out1 += 1; e1.append(abs(o1["x"] - truth_x)); bad1 += abs(o1["x"] - truth_x) > 0.5
            if o2["x"] is not None:
                out2 += 1; e2.append(abs(o2["x"] - truth_x)); bad2 += abs(o2["x"] - truth_x) > 0.5
            else:
                stop_frames += 1
            # 결함 분류 (선단 통과 후 영역): 정상/반사 조건에서 평가
            if cond in ("nominal", "reflection") and o2["x"] is not None and i % 4 == 0 and i > 4:
                tm = truth_masks(f, r.solid, v)
                xf = truth_x
                behind = np.zeros_like(tm["void"]); behind[:, :int(max(0, xf - 1.0) * RECT_PX_PER_MM)] = True
                pv2, pu2 = classify_defects_v2(o2, o2["x"], t2.bump_mask)
                pv1 = classify_defects_v1(cv2.cvtColor(o2["rect"], cv2.COLOR_BGR2GRAY), o2["x"])
                defect_truth = (tm["void"] | tm["unfilled"]) & behind
                for name, pred in (("1.0 threshold", pv1 & behind), ("2.0 classifier", (pv2 | pu2) & behind)):
                    s = mask_scores(pred, defect_truth); s.update(object_scores(pred, defect_truth))
                    defect_rows.append(dict(cell=cname, cond=cond, frame=i, t=round(t, 2), method=name, **s,
                                            truth_area_pct=round(defect_truth.mean() * 100, 3), pred_area_pct=round(pred.mean() * 100, 3)))
                if example is None and cname == "staggered" and v.any() and i > n * 0.7:
                    example = (o2["rect"].copy(), tm, pv2, pu2, pv1, xf)
        def agg(e, out, bad):
            return (round(float(np.mean(e)), 4) if e else None, round(out / n * 100, 1), round(bad / n * 100, 1))
        m1, m2 = agg(e1, out1, bad1), agg(e2, out2, bad2)
        rows.append(dict(cell=cname, condition=cond, frames=n, v1_MAE_mm=m1[0], v1_output_pct=m1[1], v1_wrong_output_pct=m1[2],
                         v2_MAE_mm=m2[0], v2_output_pct=m2[1], v2_wrong_output_pct=m2[2], v2_stop_frames=stop_frames))
        L.p(rows[-1])
write_csv("vision_tracking_compare.csv", rows)
write_csv("vision_defect_frames.csv", defect_rows)
# 요약
summ = []
for cell in cells:
    for meth in ("1.0 threshold", "2.0 classifier"):
        sel = [d for d in defect_rows if d["cell"] == cell and d["method"] == meth]
        if not sel: continue
        TP = sum(d["TP"] for d in sel); FP = sum(d["FP"] for d in sel); FN = sum(d["FN"] for d in sel)
        P = TP / (TP + FP) if TP + FP else 0; R_ = TP / (TP + FN) if TP + FN else 0
        oT = sum(d["obj_TP"] for d in sel); oN = sum(d["obj_FN"] for d in sel); oF = sum(d["obj_FP"] for d in sel)
        oP = oT / (oT + oF) if oT + oF else 0; oR = oT / (oT + oN) if oT + oN else 0
        summ.append(dict(cell=cell, method=meth, frames=len(sel), precision=round(P, 4), recall=round(R_, 4),
                         F1=round(2 * P * R_ / (P + R_), 4) if P + R_ else 0, IoU=round(TP / (TP + FP + FN), 4) if TP + FP + FN else 1,
                         obj_precision=round(oP, 4), obj_recall=round(oR, 4), obj_F1=round(2 * oP * oR / (oP + oR), 4) if oP + oR else 0))
        L.p(summ[-1])
write_csv("vision_defect_summary.csv", summ)
# 그림
if example:
    rect, tm, pv2, pu2, pv1, xf = example
    fig, ax = plt.subplots(1, 4, figsize=(15, 4))
    ax[0].imshow(cv2.cvtColor(rect, cv2.COLOR_BGR2RGB)); ax[0].set_title("정합된 관찰영역 (합성 영상)")
    tv = np.zeros(tm["void"].shape + (3,)); tv[tm["void"]] = (1, 0, 0); tv[tm["unfilled"]] = (1, 1, 0); tv[tm["bump"]] = (0.4, 0.4, 0.4)
    ax[1].imshow(tv); ax[1].set_title("정답: 보이드(빨강)·미충전(노랑)")
    pv = np.zeros_like(tv); pv[pv2] = (1, 0, 0); pv[pu2] = (1, 1, 0)
    ax[2].imshow(pv); ax[2].set_title("2.0 분류 결과")
    p1 = np.zeros_like(tv); p1[pv1] = (1, 0, 1)
    ax[3].imshow(p1); ax[3].set_title("1.0 임계값 방식 (범프 오인)")
    for a in ax: a.axis("off")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "vision_defect_example.png")); plt.close(fig)
# 예시 영상 프레임
g = cells["staggered"]
r = simulate_hs2d(g, dx_mm=0.2, theta_sigma_deg=6.0, seed=11, snapshot_every_s=4.0)
t_, f_, v_ = r.snapshots[2]
for cond in ("nominal", "reflection", "low_contrast", "severe_blur"):
    img = camera_image(render_world(f_.astype(float), r.solid, g), cam, CONDS[cond](5, 100))
    cv2.imwrite(os.path.join(FIG, f"vision_frame_{cond}.png"), img)
fig, ax = plt.subplots(figsize=(10, 4))
cs = list(CONDS)
x = np.arange(len(cs))
for k, (cell, off) in enumerate((("plain", -0.2), ("staggered", 0.2))):
    v1 = [next(r_ for r_ in rows if r_["cell"] == cell and r_["condition"] == c)["v1_wrong_output_pct"] for c in cs]
    v2 = [next(r_ for r_ in rows if r_["cell"] == cell and r_["condition"] == c)["v2_wrong_output_pct"] for c in cs]
    ax.bar(x + off - 0.1, v1, 0.2, label=f"1.0 {cell}", alpha=.6)
    ax.bar(x + off + 0.1, v2, 0.2, label=f"2.0 {cell}")
ax.set_xticks(x, cs, rotation=20); ax.set(ylabel="오출력 비율 [%] (오차 > 0.5 mm 인 출력)", title="선단 추적 오출력 비교 (합성 영상)")
ax.legend(fontsize=8); ax.grid(axis="y", alpha=.3); fig.tight_layout(); fig.savefig(os.path.join(FIG, "vision_tracking_compare.png")); plt.close(fig)
L.p("done")
