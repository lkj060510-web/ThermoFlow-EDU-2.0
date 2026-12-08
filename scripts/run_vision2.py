"""F05/F06: 중간고사 1.0 검출기(보존 코드) 대 2.0 — 같은 합성 영상. 튜닝 세트와 독립 검증 세트를 분리한다.
튜닝 세트(임계값·파라미터를 정할 때 본 것): G200 inline/staggered, 45 °C, seed 3.
독립 검증 세트(튜닝 후 한 번만 실행): G100 staggered 65 °C seed 21, G300 inline 45 °C seed 22, G200 plain 65 °C seed 23.
모든 영상은 합성 데이터(2D 솔버 충전장 렌더링)이며 실제 카메라 영상이 아니다."""
from common import *
import json, time, math
import numpy as np, cv2 as cv
from thermoflow.interfaces import cells_from_codex_geometry
from thermoflow.hs2d import simulate_hs2d
from thermoflow.vision2 import render, roi_truth, Tracker2, voids_from_dark, seg_metrics, obj_metrics, bump_mask_px, bubble_volume_3d, PX
from thermoflow.legacy_vision import new_detector, load
L = Log("run_vision2.log")
CAD = {(c.gap_um, c.array): c for c in cells_from_codex_geometry(json.load(open(os.path.join(ROOT, "docs/interfaces/handoff/codex_phase3_v1/geometry.json"))))}
SETS = [("tune", 200.0, "inline", 45.0, 3), ("tune", 200.0, "staggered", 45.0, 3),
        ("valid_seen", 100.0, "staggered", 65.0, 21), ("valid_seen", 300.0, "inline", 45.0, 22), ("valid_seen", 200.0, "plain", 65.0, 23),
        ("valid_new", 100.0, "inline", 45.0, 31), ("valid_new", 300.0, "staggered", 65.0, 32), ("valid_new", 200.0, "staggered", 55.0, 33)]
# valid_seen: 1차 평가(results/vision2_run1)에서 이미 본 검증 세트. valid_new: 2차 수정 후 처음 실행하는 세트 (수정 후 1회만 실행).
CONDS = ["nominal", "reflection", "blur", "low_contrast", "transient_occlusion", "persistent_occlusion", "dim", "severe_blur"]
c = load(); rows = []; vrows = []; bub = []; video_frames = []
for split, gap, arr, T, seed in SETS:
    g = CAD[(gap, arr)]
    r = simulate_hs2d(g, T_of_t=lambda t, T=T: T, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed, snapshot_every_s=None)
    tc = r.t_complete or 60.0
    r = simulate_hs2d(g, T_of_t=lambda t, T=T: T, dx_mm=0.2, theta_sigma_deg=8.0, seed=seed, snapshot_every_s=tc / 40)
    snaps = r.snapshots; L.p(split, g.label(), T, seed, "t_complete", round(tc, 2), "frames", len(snaps), "void%", round(float(r.void_ratio[-1]) * 100, 3))
    bm = bump_mask_px(g)
    for cond in CONDS:
        d1 = new_detector(); t2 = Tracker2(g); t2n = Tracker2(g, use_bump_mask=False)
        n = len(snaps); e1 = []; e2 = []; o1 = o2 = w1 = w2 = s1 = s2 = 0; ms1 = []; ms2 = []
        for k, (t, f, v) in enumerate(snaps):
            f = f.astype(float)
            fault = cond
            if cond == "transient_occlusion": fault = "transient_occlusion" if n // 3 <= k < n // 3 + 3 else ""
            if cond == "persistent_occlusion": fault = "marker_cover" if k >= n // 3 else ""
            if cond == "nominal": fault = ""
            raw = render(f, v, g, fault, np.random.default_rng(seed * 1000 + k), t)
            F, Vd, xt = roi_truth(f, v)
            a = time.perf_counter(); m, x1, _ = d1.measure(raw, c["K"], c["DIST"], t); ms1.append((time.perf_counter() - a) * 1e3)
            a = time.perf_counter(); o = t2.step(raw, t); ms2.append((time.perf_counter() - a) * 1e3)
            if x1 is not None: o1 += 1; e1.append(abs(x1 - xt)); w1 += abs(x1 - xt) > 1.0
            else: s1 += 1
            if o["x"] is not None: o2 += 1; e2.append(abs(o["x"] - xt)); w2 += abs(o["x"] - xt) > 1.0
            else: s2 += 1
            # 보이드 분류 (2.0 및 범프 마스크 제거 ablation) — 정답 보이드는 선단 뒤쪽만 평가
            if o["x"] is not None and o["dark"] is not None and cond in ("nominal", "reflection", "low_contrast", "blur"):
                pv = voids_from_dark(o["dark"], o["x"], bm)
                on = t2n.step(raw, t)
                pvn = voids_from_dark(on["dark"], on["x"], np.zeros_like(bm)) if on["x"] is not None and on["dark"] is not None else np.zeros_like(bm)
                lim = int(max(0, (min(xt, o["x"]) - 0.6) * PX)); tv = Vd.copy(); tv[:, lim:] = False
                pv2 = pv.copy(); pv2[:, lim:] = False; pvn2 = pvn.copy(); pvn2[:, lim:] = False
                for meth, p in (("2.0", pv2), ("2.0 ablation (범프 마스크 없음)", pvn2)):
                    sm = seg_metrics(p, tv); om = obj_metrics(p, tv)
                    vrows.append(dict(split=split, cell=g.label(), T_C=T, cond=cond, frame=k, method=meth, **sm, **om))
            if split == "valid_new" and cond in ("nominal", "reflection", "dim") and gap == 100.0:
                video_frames.append((raw, o, xt, cond, g.label(), t))
        rows.append(dict(split=split, cell=g.label(), T_C=T, cond=cond, frames=n,
                         v1_output_pct=round(100 * o1 / n, 1), v1_MAE_mm=round(float(np.mean(e1)), 4) if e1 else None, v1_wrong_gt1mm=int(w1), v1_stop=int(s1), v1_ms=round(float(np.median(ms1)), 2),
                         v2_output_pct=round(100 * o2 / n, 1), v2_MAE_mm=round(float(np.mean(e2)), 4) if e2 else None, v2_wrong_gt1mm=int(w2), v2_stop=int(s2), v2_ms=round(float(np.median(ms2)), 2)))
        L.p(rows[-1])
    # 3D 기포 체적 대 2D 투영 (최종 상태 정답 보이드, 이론 근사)
    F, Vd, _ = roi_truth(snaps[-1][1].astype(float), snaps[-1][2])
    nlab, lab, st, _ = cv.connectedComponentsWithStats(Vd.astype(np.uint8), 8)
    for i in range(1, nlab):
        comp = (lab == i).astype(np.uint8)
        A = st[i, 4] / PX ** 2; cnts, _ = cv.findContours(comp, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_NONE)
        P = sum(cv.arcLength(cc, True) for cc in cnts) / PX
        v3, v2 = bubble_volume_3d(A, P, gap / 1000)
        bub.append(dict(split=split, cell=g.label(), void_id=i, area_mm2=round(A, 4), perimeter_mm=round(P, 3), h_mm=gap / 1000,
                        V2D_nL=round(v2 * 1e3, 3), V3D_nL=round(v3 * 1e3, 3), ratio_3D_2D=round(v3 / v2, 4) if v2 else None))
write_csv("vision2_tracking.csv", rows); write_csv("vision2_voids_frames.csv", vrows); write_csv("vision2_bubble_3d_vs_2d.csv", bub)
import pandas as pd
vd = pd.DataFrame(vrows)
summ = []
for (split, meth), gdf in vd.groupby(["split", "method"]):
    tp, fp, fn = gdf.tp.sum(), gdf.fp.sum(), gdf.fn.sum()
    P = tp / (tp + fp) if tp + fp else float("nan"); R = tp / (tp + fn) if tp + fn else float("nan")
    summ.append(dict(split=split, method=meth, frames=len(gdf), pixel_precision=round(P, 4), pixel_recall=round(R, 4),
                     pixel_F1=round(2 * P * R / (P + R), 4) if P + R else 0, pixel_IoU=round(tp / (tp + fp + fn), 4) if tp + fp + fn else None,
                     obj_precision=round(gdf.obj_precision.mean(), 4), obj_recall=round(gdf.obj_recall.mean(), 4)))
    L.p(summ[-1])
write_csv("vision2_void_summary.csv", summ)
tr = pd.DataFrame(rows)
ts = tr.groupby(["split", "cond"])[["v1_output_pct", "v1_MAE_mm", "v1_wrong_gt1mm", "v2_output_pct", "v2_MAE_mm", "v2_wrong_gt1mm"]].mean().round(4).reset_index()
write_csv("vision2_tracking_summary.csv", ts.to_dict("records")); L.p(ts.to_string())
# 독립 검증 영상 (오버레이)
vw = cv.VideoWriter(os.path.join(ROOT, "video", "vision2_validation_new_seeds.mp4"), cv.VideoWriter_fourcc(*"mp4v"), 8, (640, 480))
for raw, o, xt, cond, lab, t in video_frames:
    im = cv.cvtColor(raw, cv.COLOR_GRAY2BGR)
    cv.putText(im, f"SYNTHETIC  {lab}  {cond}  t={t:.1f}s", (8, 18), cv.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    cv.putText(im, f"truth {xt:5.2f} mm | 2.0 {('%.2f' % o['x']) if o['x'] is not None else o['state']} mm conf {o['conf']:.2f}", (8, 470), cv.FONT_HERSHEY_SIMPLEX, 0.45, (0, 120, 0), 1)
    vw.write(im)
vw.release(); L.p("video frames", len(video_frames)); L.p("done")
