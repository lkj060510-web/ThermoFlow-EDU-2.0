"""F05/F06 비전 2.0 — 중간고사 1.0 검출기와 같은 합성 영상·같은 카메라 모델에서 비교.

합성 영상 규약 (중간고사 보존 run.py frame() 과 Codex camera_and_markers.json 과 동일):
  520×520 정합 보드, ArUco 4×4 마커 4개(중심 53.5/465.5 px), 관찰영역 ROI [110:410] = 20×20 mm (15 px/mm),
  유동 방향 = 영상 +x (CAD +Y), 원근 변환 후 K·왜곡(k1 −0.15 …)으로 640×480 카메라 영상 생성.
2.0 에 새로 넣은 것: 2D 솔버 충전장(범프·보이드 포함) 렌더링, 반사광 인페인팅, Otsu 적응 임계,
  CAD 범프 마스크 제외, 마커 가림 시 직전 호모그래피 유지(≤ 1 s), 신뢰도 점수, 보이드 분류.
1.0 에서 재사용한 것: 마커 정합(enhanced registration), 밝기 기준 영역, 시간적 타당성 검사 아이디어.
모든 결과는 합성 데이터 기준이며 실제 카메라 영상이 아니다."""
from __future__ import annotations
import math
import numpy as np
import cv2 as cv
from .legacy_vision import load

PX = 15                      # px/mm (정합 영상)
ROI0, ROI1 = 110, 410
GRAY = dict(board=227, unfilled=169, resin=90, bump_dry=196, bump_wet=120, void=176)

def _board(c):
    d = cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
    b = np.full((520, 520), GRAY["board"], np.uint8)
    for i, (x, y) in enumerate(c["MARK"].astype(int) - 22):
        b[y:y + 46, x:x + 46] = cv.aruco.generateImageMarker(d, i, 46)
    return b

_R = {}
def _render_setup():
    if _R: return _R
    c = load()
    _R["board"] = _board(c)
    _R["P"] = cv.getPerspectiveTransform(np.float32([[0, 0], [519, 0], [519, 519], [0, 519]]),
                                         np.float32([[130, 45], [510, 48], [510, 430], [130, 430]]))
    xx, yy = np.meshgrid(np.arange(640), np.arange(480))
    _R["remap"] = cv.undistortPoints(np.float32(np.stack((xx, yy), axis=-1)).reshape(-1, 1, 2), c["K"], c["DIST"], P=c["K"]).reshape(480, 640, 2)
    return _R

def bump_mask_px(geom):
    """CAD 범프 → ROI 300×300 마스크 (행 = 폭 y, 열 = 유동 x)."""
    m = np.zeros((300, 300), np.uint8)
    for x, y in geom.bump_centers():
        cv.circle(m, (int(round(x * PX)), int(round(y * PX))), int(round(geom.bump_d_mm / 2 * PX)), 1, -1)
    return m.astype(bool)

def roi_truth(f, void, shape=(300, 300)):
    """솔버 충전장 → ROI 정답: resin(충전), void(갇힌 공기), 진행 선단(행별 중앙값, 보이드는 충전 쪽으로 간주)."""
    F = cv.resize((f >= 0.5).astype(np.uint8), shape[::-1], interpolation=cv.INTER_NEAREST).astype(bool)
    Vd = cv.resize(void.astype(np.uint8), shape[::-1], interpolation=cv.INTER_NEAREST).astype(bool)
    occ = F | Vd
    fronts = []
    for r in range(shape[0]):
        row = occ[r]
        k = np.flatnonzero(~row)
        fronts.append((k[0] if k.size else shape[1]) / PX)
    return F, Vd, float(np.median(fronts))

def render(f, void, geom, fault="", rng=None, t=0.0):
    rng = rng or np.random.default_rng(0)
    R = _render_setup(); b = R["board"].copy()
    F, Vd, _ = roi_truth(f, void)
    bm = bump_mask_px(geom)
    roi = np.full((300, 300), GRAY["unfilled"], np.float32)
    roi[F] = GRAY["resin"]
    if bm.any():
        roi[bm & ~F] = GRAY["bump_dry"]; roi[bm & F] = GRAY["bump_wet"]
    if Vd.any():
        roi[Vd] = GRAY["void"]
        rim = cv.dilate(Vd.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~Vd
        roi[rim] = 70                                           # 메니스커스 어두운 테두리
    if fault == "low_contrast":
        roi = 169 - (169 - roi) * 0.35
    b = b.astype(np.float32); b[ROI0:ROI1, ROI0:ROI1] = roi
    if fault == "reflection":
        yy, xx = np.mgrid[0:520, 0:520]
        cx, cy = 200 + 40 * math.sin(t), 230
        b += 75 * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 28 ** 2))
    if fault in ("marker_cover", "transient_occlusion"):
        p, q = load()["MARK"][1].astype(int); b[q - 26:q + 27, p - 26:p + 27] = GRAY["board"]
    b = np.clip(b, 0, 255).astype(np.uint8)
    raw = cv.remap(cv.warpPerspective(b, R["P"], (640, 480), borderValue=242), R["remap"], None, cv.INTER_LINEAR)
    if fault == "blur": raw = cv.GaussianBlur(raw, (0, 0), 2.5)
    if fault == "severe_blur": raw = cv.GaussianBlur(raw, (27, 27), 0)
    if fault == "dim": raw = (raw * .55).astype(np.uint8)
    noise = rng.normal(0, 2.5, raw.shape)
    return np.clip(raw + noise, 0, 255).astype(np.uint8)

SHARP_REL_OK = 6e-4      # 튜닝 세트에서 정함 (tune: G200 inline/staggered 45 °C seed 3)
CONTRAST_REL_OK = 0.12
UNFILLED_REL = 169 / 227   # 빈 셀 보정: 미충전 회색 / 보드 흰색 (설치 시 빈 셀 1장으로 정하는 값)
GLARE_MARGIN_REL = 0.08

class Tracker2:
    """2.0 선단 추적 + 충전률 + 신뢰도 + 보이드 분류."""
    def __init__(self, geom, hold_s=1.0, conf_min=0.45, stop_after_s=0.2, use_bump_mask=True):
        self.c = load(); self.geom = geom; self.hold_s = hold_s; self.conf_min = conf_min; self.stop_after_s = stop_after_s
        self.bm = bump_mask_px(geom) if use_bump_mask else np.zeros((300, 300), bool)
        self.reset()
    def reset(self):
        self.H = None; self.tH = -1e9; self.x = None; self.v = 0.0; self.t = None; self.low_since = None
    def _view(self, raw, t):
        und, view, H, _ = self.c["registration"](raw, self.c["K"], self.c["DIST"])
        held = False
        if H is None:
            if self.H is not None and t - self.tH <= self.hold_s:
                und = cv.undistort(raw, self.c["K"], self.c["DIST"]); view = cv.warpPerspective(und, self.H, (520, 520)); held = True
            else:
                return None, False
        else:
            self.H, self.tH = H, t
        return view, held
    def classify(self, view):
        roi = view[ROI0:ROI1, ROI0:ROI1].astype(np.float32)
        ref = float(np.median(view[95:105, 120:400]))
        hi = roi > ref * 1.08                                   # 반사광(포화) 후보
        if hi.mean() > 0.002:
            roi = cv.inpaint(roi.astype(np.uint8), hi.astype(np.uint8), 5, cv.INPAINT_TELEA).astype(np.float32)
        pix = roi[~self.bm]
        thr_otsu, _ = cv.threshold(pix.astype(np.uint8).reshape(-1, 1), 0, 255, cv.THRESH_BINARY + cv.THRESH_OTSU)
        lo, hi_ = np.percentile(pix, 5), np.percentile(pix, 95)
        thr = thr_otsu if (hi_ - lo) > 25 else 0.62 * ref
        # 빈 셀 보정 수준으로 임계값을 묶는다: 미충전 회색보다 위로 가면(반사광이 Otsu 를 끌어올림) 미충전 전체가 '수지'로 보인다
        thr = float(np.clip(thr, 0.45 * ref, (UNFILLED_REL - 0.03) * ref))
        dark = roi < thr
        # 범프 위치는 주변 다수결로 채움 (범프를 보이드/미충전으로 오인하지 않음)
        if self.bm.any():
            nb = cv.blur(dark.astype(np.float32), (9, 9)); dark = np.where(self.bm, nb > 0.5, dark)
        return dark, thr, ref, (hi_ - lo)
    def step(self, raw, t):
        view, held = self._view(raw, t)
        dt = 0.0 if self.t is None else t - self.t; self.t = t
        if view is None:
            return self._fail(t, "NO_REG")
        sharp = float(cv.Laplacian(view[ROI0 - 20:ROI1 + 20, ROI0 - 20:ROI1 + 20], cv.CV_64F).var())
        dark, thr, ref, contrast = self.classify(view)
        closed = cv.morphologyEx(dark.astype(np.uint8), cv.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
        fronts = []
        for r in range(0, 300, 2):
            # 행별 선단 = 길이 6 px 이상 어두운(수지) 구간의 마지막 끝. 선단 뒤의 반사광·보이드(밝은 섬)는 선단으로 오인하지 않는다.
            run = np.convolve(closed[r].astype(int), np.ones(6, int), "valid") == 6
            k = np.flatnonzero(run)
            fronts.append((k[-1] + 6) / PX if k.size else 0.0)
        fr = np.array(fronts)
        x = float(np.median(fr)); iqr = float(np.subtract(*np.percentile(fr, [75, 25])))
        # 밝기 정규화: 조명이 어두워져도(dim) 상대 대비·상대 선명도가 유지되면 신뢰도를 깎지 않는다
        crel = contrast / max(ref, 1.0); srel = sharp / max(ref, 1.0) ** 2
        conf = min(1.0, srel / SHARP_REL_OK) * min(1.0, crel / CONTRAST_REL_OK)
        # 반사광 감지: 미충전 회색보다 뚜렷이 밝은 부드러운 영역 → 위치 판정 불신 (STOP 쪽으로)
        roi_s = cv.GaussianBlur(view[ROI0:ROI1, ROI0:ROI1].astype(np.float32), (0, 0), 3)
        glare = (roi_s > (UNFILLED_REL + GLARE_MARGIN_REL) * ref) & ~self.bm
        if glare.sum() > 150:
            self.t_glare = t
        self.glare = t - getattr(self, "t_glare", -1e9) <= 1.0      # 반사광이 보인 뒤 1 s 동안은 불신 유지
        if self.glare:
            conf *= 0.3 * (0.6 if held else 1.0) * max(0.0, 1.0 - iqr / 6.0)
        if self.x is not None and dt > 0:
            if x < self.x - 0.25 or x - self.x > 1.2 + 10 * dt:     # 물리적으로 불가능한 이동 → 예측값 유지, 신뢰도 하향
                x = self.x + max(self.v, 0) * dt; conf *= 0.5
            else:
                self.v = 0.7 * self.v + 0.3 * (x - self.x) / dt
        if conf < self.conf_min:
            self.low_since = t if self.low_since is None else self.low_since
            # 신뢰도가 낮은 프레임은 위치를 내보내지 않는다 (잘못된 출력보다 '모름'이 안전). 0.2 s 넘게 이어지면 STOP
            st = "STOP" if t - self.low_since > self.stop_after_s else "LOW_CONF"
            return dict(state=st, x=None, conf=conf, held=held, dark=closed)
        else:
            self.low_since = None
        self.x = x
        return dict(state="HOLD" if held else "OK", x=x, conf=conf, held=held, dark=closed, fill=float(closed.mean()))
    def _fail(self, t, why):
        self.low_since = t if self.low_since is None else self.low_since
        return dict(state="STOP" if t - self.low_since > self.stop_after_s else why, x=None, conf=0.0, held=False, dark=None)

def voids_from_dark(dark, x_front_mm, bm, min_px=6, margin_mm=0.6):
    """선단 뒤쪽(x < front − margin)의 밝은 영역 중 미충전 본체와 연결되지 않은 것 = 보이드. CAD 범프 제외."""
    nd = ~dark & ~bm
    n, lab, st, _ = cv.connectedComponentsWithStats(nd.astype(np.uint8), 8)
    out = np.zeros_like(nd)
    lim = int((x_front_mm - margin_mm) * PX)
    for i in range(1, n):
        x0, y0, w, h, a = st[i]
        if a < min_px: continue
        if x0 + w >= lim: continue                       # 선단에 닿거나 넘음 → 미충전 본체
        out |= lab == i
    return out

def seg_metrics(pred, truth):
    tp = int((pred & truth).sum()); fp = int((pred & ~truth).sum()); fn = int((~pred & truth).sum())
    P = tp / (tp + fp) if tp + fp else (1.0 if not truth.any() else 0.0)
    R = tp / (tp + fn) if tp + fn else 1.0
    F1 = 2 * P * R / (P + R) if P + R else 0.0
    IoU = tp / (tp + fp + fn) if tp + fp + fn else 1.0
    return dict(tp=tp, fp=fp, fn=fn, precision=P, recall=R, F1=F1, IoU=IoU)

def obj_metrics(pred, truth, dil=2):
    nt, lt = cv.connectedComponents(truth.astype(np.uint8), connectivity=8)
    npd, lp = cv.connectedComponents(pred.astype(np.uint8), connectivity=8)
    k = np.ones((2 * dil + 1, 2 * dil + 1), np.uint8)
    pd_ = cv.dilate(pred.astype(np.uint8), k).astype(bool); td = cv.dilate(truth.astype(np.uint8), k).astype(bool)
    tp_t = sum(pd_[lt == i].any() for i in range(1, nt)); tp_p = sum(td[lp == i].any() for i in range(1, npd))
    return dict(n_true=nt - 1, n_pred=npd - 1, obj_recall=tp_t / (nt - 1) if nt > 1 else 1.0, obj_precision=tp_p / (npd - 1) if npd > 1 else 1.0)

def bubble_volume_3d(area_mm2, perim_mm, h_mm):
    """Hele-Shaw 팬케이크 기포: 가장자리가 반원(반지름 h/2) 메니스커스라고 보면
    V = (A − P·h/2)·h + P·π(h/2)²/2  (P: 투영 둘레). 2D 투영 가정 V2D = A·h 와의 비를 돌려준다. (이론 근사)"""
    v2d = area_mm2 * h_mm
    v3d = max(0.0, (area_mm2 - perim_mm * h_mm / 2) * h_mm) + perim_mm * math.pi * (h_mm / 2) ** 2 / 2
    return v3d, v2d
