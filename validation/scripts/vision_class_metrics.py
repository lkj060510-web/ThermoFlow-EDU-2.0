"""F05/F06 보완: 픽셀 단위 3분류(충전 / 미충전 / 보이드) 혼동행렬과 클래스별 Precision·Recall·F1·IoU, 범프의 보이드 오분류율,
보이드 크기별 객체 재현율. 튜닝에 쓰지 않은 독립 검증 시드(valid_new)와 조건(정상·반사광·저대비)에서 계산한다.
범프 픽셀은 CAD 마스크로 분류 대상에서 빼고, 별도로 '범프가 보이드로 잘못 분류된 비율'을 마스크 사용/미사용으로 비교한다. 합성 영상."""
from common import *
import json
import numpy as np, cv2 as cv, pandas as pd
from thermoflow.interfaces import cells_from_cad_geometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.vision2 import render, roi_truth, Tracker2, voids_from_dark, bump_mask_px, PX
L = Log("vision_class_metrics.log")
CAD = {(c.gap_um, c.array): c for c in cells_from_cad_geometry(json.load(open(os.path.join(ROOT, "data/design_inputs/baseline_v1/geometry.json"))))}
SETS = [(100.0, "inline", 45.0, 31), (300.0, "staggered", 65.0, 32), (200.0, "staggered", 55.0, 33)]
CL = ["filled", "unfilled", "void"]; CONDS = ["nominal", "reflection", "low_contrast"]
cm = {c: np.zeros((3, 3), np.int64) for c in CONDS}; bump_rows = []; obj = []
for gap, arr, T, seed in SETS:
    g = CAD[(gap, arr)]; bm = bump_mask_px(g)
    r = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed); tc = r.t_complete or 60.0
    r = simulate_hs2d(g, T_of_t=lambda t: T, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed, snapshot_every_s=tc / 30)
    L.p(g.label(), T, seed, "frames", len(r.snapshots))
    for cond in CONDS:
        tr = Tracker2(g); trn = Tracker2(g, use_bump_mask=False)
        for k, (t, f, v) in enumerate(r.snapshots):
            f = f.astype(float); raw = render(f, v, g, "" if cond == "nominal" else cond, np.random.default_rng(seed * 1000 + k), t)
            F, Vd, xt = roi_truth(f, v); o = tr.step(raw, t); on = trn.step(raw, t)
            if o["x"] is None or o["dark"] is None: continue
            truth = np.where(Vd, 2, np.where(F, 0, 1))
            pv = voids_from_dark(o["dark"], o["x"], bm)
            xs = np.arange(300)[None, :].repeat(300, 0) / PX
            pred = np.where(pv, 2, np.where(xs < o["x"], 0, 1))
            sel = ~bm
            for a in range(3):
                for b in range(3): cm[cond][a, b] += int(((truth == a) & (pred == b) & sel).sum())
            if on["x"] is not None and on["dark"] is not None:
                pvn = voids_from_dark(on["dark"], on["x"], np.zeros_like(bm))
                behind = bm & (xs < min(o["x"], xt) - 0.6)
                if behind.sum():
                    bump_rows.append(dict(cell=g.label(), cond=cond, frame=k, bump_px=int(behind.sum()),
                                          bump_as_void_with_mask=float((pv & behind).sum() / behind.sum()), bump_as_void_without_mask=float((pvn & behind).sum() / behind.sum())))
            if cond == "nominal" and k == len(r.snapshots) - 1:
                n, lab, st, _ = cv.connectedComponentsWithStats(Vd.astype(np.uint8), 8)
                dil = cv.dilate(pv.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
                for i in range(1, n):
                    obj.append(dict(cell=g.label(), area_mm2=st[i, 4] / PX ** 2, detected=bool(dil[lab == i].any())))
rows = []
for cond in CONDS:
    M = cm[cond]
    for i, c in enumerate(CL):
        tp = M[i, i]; fp = M[:, i].sum() - tp; fn = M[i, :].sum() - tp
        P = tp / (tp + fp) if tp + fp else float("nan"); R = tp / (tp + fn) if tp + fn else float("nan")
        rows.append(dict(cond=cond, cls=c, pixels_true=int(M[i, :].sum()), precision=round(P, 4), recall=round(R, 4), F1=round(2 * P * R / (P + R), 4) if P + R else 0.0,
                         IoU=round(tp / (tp + fp + fn), 4) if tp + fp + fn else float("nan")))
    L.p(cond, "\n", pd.DataFrame(M, index=["T_" + c for c in CL], columns=["P_" + c for c in CL]).to_string())
write_csv("vision_class_metrics.csv", rows)
write_csv("vision_confusion_matrix.csv", [dict(cond=c, truth=CL[a], **{f"pred_{CL[b]}": int(cm[c][a, b]) for b in range(3)}) for c in CONDS for a in range(3)])
bd = pd.DataFrame(bump_rows); bsum = bd.groupby("cond")[["bump_as_void_with_mask", "bump_as_void_without_mask"]].mean().round(4).reset_index()
write_csv("vision_bump_vs_void.csv", bsum.to_dict("records")); L.p(bsum.to_string())
od = pd.DataFrame(obj); od["size"] = pd.cut(od.area_mm2, [0, 0.1, 0.5, 100], labels=["< 0.1 mm²", "0.1–0.5 mm²", "> 0.5 mm²"])
os_ = od.groupby("size", observed=False).detected.agg(["count", "mean"]).reset_index().rename(columns={"count": "n_voids", "mean": "recall"})
write_csv("vision_void_size_recall.csv", os_.to_dict("records")); L.p(os_.to_string())
fig, ax = plt.subplots(1, 3, figsize=(13, 4))
for a_, cond in zip(ax, CONDS):
    M = cm[cond] / cm[cond].sum(1, keepdims=True)
    a_.imshow(M, cmap="Blues", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3): a_.text(j, i, f"{M[i, j] * 100:.1f}%", ha="center", va="center", color="w" if M[i, j] > .5 else "k", fontsize=9)
    a_.set_xticks(range(3)); a_.set_xticklabels(["충전", "미충전", "보이드"]); a_.set_yticks(range(3)); a_.set_yticklabels(["충전", "미충전", "보이드"])
    a_.set_xlabel("예측"); a_.set_ylabel("정답"); a_.set_title({"nominal": "정상", "reflection": "반사광", "low_contrast": "저대비"}[cond])
fig.suptitle("픽셀 3분류 혼동행렬 (독립 검증 시드 3개, 범프 픽셀 제외, 합성 영상)"); fig.tight_layout(); fig.savefig(os.path.join(FIG, "vision_confusion_matrix.png"), dpi=130)
L.p("done")
