"""영상 기반 선단 추적 및 보이드/미충전 분류 (Vision: front tracking & defect classification).

합성 영상(synthetic frames)을 2D 솔버 결과로부터 생성하여 '정답(ground truth)'이 있는 독립 검증을
수행한다. 실제 카메라 영상이 아니며, 결과는 합성 데이터 기준 성능이다.

좌표계: world [mm] — 셀 플레이트 30×30 mm, 관찰영역 20×20 mm 는 (5,5)~(25,25).
기준 마커 4개(2.4 mm 정사각, ID 패턴)는 관찰영역 바깥 모서리에 있다.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np
import cv2

PX_PER_MM = 20
PLATE_MM = 30.0
OBS0 = 5.0           # 관찰영역 원점 오프셋
MARKERS_MM = {0: (2.5, 2.5), 1: (27.5, 2.5), 2: (27.5, 27.5), 3: (2.5, 27.5)}   # 중심
MARKER_SIZE = 2.4
RECT_PX_PER_MM = 10  # 정합(rectified) 관찰영역 해상도 → 200×200

@dataclass
class Camera:
    W: int = 640
    H: int = 480
    f: float = 700.0
    k1: float = -0.18           # 방사 왜곡 (barrel)
    k2: float = 0.03
    tilt_deg: float = 6.0
    yaw_deg: float = 3.0
    dist_mm: float = 60.0

    def K(self):
        return np.array([[self.f, 0, self.W / 2], [0, self.f, self.H / 2], [0, 0, 1.0]])

    def D(self):
        return np.array([self.k1, self.k2, 0, 0, 0.0])

    def H_world_to_undist(self):
        """평면(world mm) → 왜곡 제거 영상 좌표 호모그래피 (핀홀 투영)."""
        a, b = math.radians(self.tilt_deg), math.radians(self.yaw_deg)
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        Rz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
        R = Rz @ Rx
        tvec = np.array([0, 0, self.dist_mm]) - R @ np.array([PLATE_MM / 2, PLATE_MM / 2, 0])
        P = self.K() @ np.column_stack([R[:, 0], R[:, 1], tvec])
        return P / P[2, 2]

# ---------------------------------------------------------------- 합성 영상 생성
def _marker_pattern(mid):
    """5×5 비트 패턴 (외곽 검정 테두리, 내부 3×3 ID 비트)."""
    bits = [(mid >> k) & 1 for k in range(9)]
    pat = np.zeros((5, 5), np.uint8)
    inner = np.array([1, 0, 1, 0, 1, 0, 1, 0, 1]) ^ np.array(bits)
    pat[1:4, 1:4] = inner.reshape(3, 3) * 255
    return pat

def render_world(f_field, solid, geom, void_mask=None, rng=None):
    """world 평면 영상 (BGR, 600×600) + 정답 마스크(관찰영역 정합 해상도)."""
    n = int(PLATE_MM * PX_PER_MM)
    img = np.full((n, n, 3), (205, 208, 210), np.float32)          # 하부 유리 + 확산 조명
    o = int(OBS0 * PX_PER_MM); s = int(geom.L_mm * PX_PER_MM)
    # 충전 영역 (수지: 앰버색)
    fill = cv2.resize(f_field.astype(np.float32), (s, s), interpolation=cv2.INTER_LINEAR)
    fill = np.clip((fill - 0.35) / 0.3, 0, 1)                       # 메니스커스 경계 부드럽게
    resin = np.array((60, 140, 200), np.float32)                    # BGR amber
    roi = img[o:o + s, o:o + s]
    roi[:] = roi * (1 - fill[..., None]) + resin * fill[..., None]
    # 보이드 내부: 수지에 둘러싸인 공기 → 밝은 테두리(굴절) + 기판색
    # 범프 (금속 기둥: 어두운 원 + 하이라이트)
    for cx, cy in geom.bump_centers():
        c = (int((OBS0 + cx) * PX_PER_MM), int((OBS0 + cy) * PX_PER_MM))
        r = int(geom.bump_d_mm / 2 * PX_PER_MM)
        cv2.circle(img, c, r, (70, 72, 78), -1, cv2.LINE_AA)
        cv2.circle(img, (c[0] - r // 3, c[1] - r // 3), max(1, r // 4), (150, 150, 155), -1, cv2.LINE_AA)
    # 관찰영역 테두리 (스페이서)
    cv2.rectangle(img, (o - 3, o - 3), (o + s + 3, o + s + 3), (120, 120, 125), 2)
    # 기준 마커
    for mid, (mx, my) in MARKERS_MM.items():
        pat = cv2.resize(_marker_pattern(mid), (int(MARKER_SIZE * PX_PER_MM),) * 2, interpolation=cv2.INTER_NEAREST)
        x0 = int((mx - MARKER_SIZE / 2) * PX_PER_MM); y0 = int((my - MARKER_SIZE / 2) * PX_PER_MM)
        # 흰 여백
        pad = 6
        img[y0 - pad:y0 + pat.shape[0] + pad, x0 - pad:x0 + pat.shape[1] + pad] = 245
        img[y0:y0 + pat.shape[0], x0:x0 + pat.shape[1]] = pat[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)

def truth_masks(f_field, solid, void_mask):
    """정합 해상도(10 px/mm, 200×200)의 정답: resin, bump, void(갇힌 미충전), unfilled(그 외 미충전)."""
    n = int(20 * RECT_PX_PER_MM)
    rs = lambda a, interp=cv2.INTER_NEAREST: cv2.resize(a.astype(np.float32), (n, n), interpolation=interp)
    resin = rs(f_field, cv2.INTER_LINEAR) >= 0.5
    bump = rs(solid) > 0.5
    void = (rs(void_mask) > 0.5) & ~resin & ~bump
    unfilled = ~resin & ~bump & ~void
    return dict(resin=resin, bump=bump, void=void, unfilled=unfilled)

@dataclass
class Disturb:
    blur: float = 0.0            # 가우시안 σ [px]
    noise: float = 2.0           # 화소 잡음 σ
    contrast: float = 1.0        # 1=정상, 0.35=저대비
    gain_grad: float = 0.0       # 조명 기울기
    reflections: int = 0         # 반사 하이라이트 개수
    occlude: tuple | None = None # (marker_id, ...) 가림
    seed: int = 0

def camera_image(world_bgr, cam: Camera, dist: Disturb):
    rng = np.random.default_rng(dist.seed)
    Hw = cam.H_world_to_undist()
    S = np.diag([1 / PX_PER_MM, 1 / PX_PER_MM, 1])               # world px → mm
    Hpx = Hw @ S
    # 출력(왜곡) 화소 → 왜곡 제거 좌표 → world px 역매핑
    xs, ys = np.meshgrid(np.arange(cam.W, dtype=np.float32), np.arange(cam.H, dtype=np.float32))
    pts = np.stack([xs.ravel(), ys.ravel()], 1).reshape(-1, 1, 2)
    und = cv2.undistortPoints(pts, cam.K(), cam.D(), P=cam.K()).reshape(-1, 2)
    Hi = np.linalg.inv(Hpx)
    hom = np.column_stack([und, np.ones(len(und))]) @ Hi.T
    mapx = (hom[:, 0] / hom[:, 2]).reshape(cam.H, cam.W).astype(np.float32)
    mapy = (hom[:, 1] / hom[:, 2]).reshape(cam.H, cam.W).astype(np.float32)
    img = cv2.remap(world_bgr, mapx, mapy, cv2.INTER_LINEAR, borderValue=(40, 40, 40)).astype(np.float32)
    if dist.occlude:
        for mid in dist.occlude:
            mx, my = MARKERS_MM[mid]
            wp = np.array([[[mx * PX_PER_MM, my * PX_PER_MM]]], np.float32)
            up = cv2.perspectiveTransform(wp, Hpx)
            dp = cv2.projectPoints(np.array([[up[0, 0, 0], up[0, 0, 1], 1.0]]) @ np.linalg.inv(cam.K()).T,
                                   np.zeros(3), np.zeros(3), cam.K(), cam.D())[0].reshape(2)
            cv2.circle(img, tuple(int(v) for v in dp), 34, (35, 35, 38), -1)    # 핀셋/손가락 가림
    if dist.gain_grad:
        g = 1 + dist.gain_grad * (xs / cam.W - 0.5)
        img *= g[..., None]
    if dist.contrast != 1.0:
        m = img.mean()
        img = m + (img - m) * dist.contrast
    for _ in range(dist.reflections):
        c = (int(rng.uniform(0.3, 0.7) * cam.W), int(rng.uniform(0.3, 0.7) * cam.H))
        ax = (int(rng.uniform(12, 30)), int(rng.uniform(5, 12)))
        ov = np.zeros_like(img)
        cv2.ellipse(ov, c, ax, rng.uniform(0, 180), 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
        ov = cv2.GaussianBlur(ov, (0, 0), 3)
        img = np.maximum(img, ov)
    if dist.blur > 0:
        img = cv2.GaussianBlur(img, (0, 0), dist.blur)
    img += rng.normal(0, dist.noise, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 정합 공통
def detect_markers(gray, adaptive=False, clahe=False):
    """정사각 마커 후보 검출 → {id: 중심(px)} (ID 는 내부 비트 판독)."""
    g = gray
    if clahe:
        g = cv2.createCLAHE(2.0, (8, 8)).apply(g)
    if adaptive:
        bw = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 10)
    else:
        _, bw = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    cnts, _ = cv2.findContours(bw, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    found = {}
    for c in cnts:
        a = cv2.contourArea(c)
        if not (300 < a < 6000):
            continue
        ap = cv2.approxPolyDP(c, 0.06 * cv2.arcLength(c, True), True)
        if len(ap) != 4 or not cv2.isContourConvex(ap):
            continue
        quad = ap.reshape(4, 2).astype(np.float32)
        # 코너 정렬 (시계방향, 좌상단 시작)
        cxy = quad.mean(0)
        ang = np.arctan2(quad[:, 1] - cxy[1], quad[:, 0] - cxy[0])
        quad = quad[np.argsort(ang)]
        quad = np.roll(quad, -np.argmin(quad.sum(1)), 0)
        dst = np.array([[0, 0], [50, 0], [50, 50], [0, 50]], np.float32)
        M = cv2.getPerspectiveTransform(quad, dst)
        warp = cv2.warpPerspective(g, M, (50, 50))
        _, wb = cv2.threshold(warp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        cells = wb.reshape(5, 10, 5, 10).mean(axis=(1, 3)) > 127
        if cells[0, :].any() or cells[-1, :].any() or cells[:, 0].any() or cells[:, -1].any():
            continue
        inner = cells[1:4, 1:4].astype(int).ravel()
        # 회전 무관 판독: 4 회전 중 유효 ID
        for rot in range(4):
            b = np.rot90(inner.reshape(3, 3), rot).ravel()
            bits = b ^ np.array([1, 0, 1, 0, 1, 0, 1, 0, 1])
            mid = int(sum(int(v) << k for k, v in enumerate(bits)))
            if mid in MARKERS_MM:
                found[mid] = cxy
                break
    return found

def detect_markers_robust(gray):
    """2.0: ID 판독 실패(흐림 등) 시, '흰 패드 위 어두운 정사각 블롭'을 찾아 영상 사분면으로 ID 를 부여."""
    found = detect_markers(gray, adaptive=True, clahe=True)
    if len(found) == 4:
        return found
    H, W = gray.shape
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    nl, lab, st, cen = cv2.connectedComponentsWithStats(bw, connectivity=8)
    quad_of = lambda c: (0 if c[0] < W / 2 else 1, 0 if c[1] < H / 2 else 1)
    qid = {(0, 0): 0, (1, 0): 1, (1, 1): 2, (0, 1): 3}
    best = {}
    for l in range(1, nl):
        a = st[l, cv2.CC_STAT_AREA]; w = st[l, cv2.CC_STAT_WIDTH]; h = st[l, cv2.CC_STAT_HEIGHT]
        if not (150 < a < 3000) or not (0.7 < w / max(h, 1) < 1.4) or a / (w * h) < 0.6:
            continue
        x0, y0 = st[l, cv2.CC_STAT_LEFT], st[l, cv2.CC_STAT_TOP]
        pad = gray[max(0, y0 - 6):y0 + h + 6, max(0, x0 - 6):x0 + w + 6]
        inner = gray[y0:y0 + h, x0:x0 + w]
        if pad.size == 0 or np.percentile(pad, 90) - inner.mean() < 60:
            continue
        mid = qid[quad_of(cen[l])]
        # 사분면 모서리에 가장 가까운 후보
        corner = ((0 if mid in (0, 3) else W), (0 if mid in (0, 1) else H))
        d = np.hypot(cen[l][0] - corner[0], cen[l][1] - corner[1])
        if mid not in found and (mid not in best or d < best[mid][0]):
            best[mid] = (d, cen[l].astype(np.float32))
    for k, (_, c) in best.items():
        found[k] = c
    return found

def rect_homography(found, cam: Camera):
    """마커 중심(왜곡 제거 좌표) ↔ 정합영상 좌표 → 호모그래피."""
    ids = sorted(found)
    src = cv2.undistortPoints(np.array([found[i] for i in ids], np.float32).reshape(-1, 1, 2),
                              cam.K(), cam.D(), P=cam.K()).reshape(-1, 2)
    dst = np.array([[(MARKERS_MM[i][0] - OBS0) * RECT_PX_PER_MM, (MARKERS_MM[i][1] - OBS0) * RECT_PX_PER_MM]
                    for i in ids], np.float32)
    if len(ids) >= 4:
        H, _ = cv2.findHomography(src, dst, 0)
        err = np.linalg.norm(cv2.perspectiveTransform(src.reshape(-1, 1, 2), H).reshape(-1, 2) - dst, axis=1).mean()
        return H, err
    if len(ids) == 3:
        A = cv2.getAffineTransform(src[:3], dst[:3])
        return np.vstack([A, [0, 0, 1]]), 0.0
    return None, np.inf

def rectify(img, H, cam: Camera):
    n = 20 * RECT_PX_PER_MM
    und = cv2.undistort(img, cam.K(), cam.D())
    return cv2.warpPerspective(und, H, (n, n))

# ---------------------------------------------------------------- 1.0 기준 추적기
class TrackerV1:
    """중간고사 1.0 방식: Otsu 마커 4개 필수, Otsu 전역 이진화, 행별 최대 선단의 중앙값."""
    name = "1.0 tracker"
    def __init__(self, cam: Camera, geom=None):
        self.cam = cam
    def reset(self):
        pass
    def step(self, img, t):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        found = detect_markers(gray)
        if len(found) < 4:
            return dict(x=None, conf=0.0, state="NO_REG", markers=len(found))
        H, _ = rect_homography(found, self.cam)
        r = cv2.cvtColor(rectify(img, H, self.cam), cv2.COLOR_BGR2GRAY)
        _, bw = cv2.threshold(r, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        cols = []
        for row in bw[::4]:
            nz = np.flatnonzero(row > 0)
            cols.append(nz.max() + 1 if nz.size else 0)
        x = float(np.median(cols)) / RECT_PX_PER_MM
        return dict(x=x, conf=1.0, state="OK", markers=4, rect=r)

# ---------------------------------------------------------------- 2.0 추적기
class TrackerV2:
    """2.0: CLAHE+적응 이진화 마커, 3-마커 아핀/직전 정합 유지(≤0.2 s), 기준영상 차분(Lab),
    반사(포화) 마스크, 범프 마스크, 열별 충전률 프로파일 → 등가 선단, 칼만(단조 제약), 신뢰도."""
    name = "2.0 tracker"
    def __init__(self, cam: Camera, geom, hold_s=0.2, conf_min=0.45, bump_margin_mm=0.05):
        self.cam = cam; self.geom = geom; self.bump_margin_mm = bump_margin_mm
        self.hold_s = hold_s; self.conf_min = conf_min
        n = 20 * RECT_PX_PER_MM
        xs = (np.arange(n) + 0.5) / RECT_PX_PER_MM
        X, Y = np.meshgrid(xs, xs)
        bm = np.zeros((n, n), bool)
        for cx, cy in geom.bump_centers():
            bm |= (X - cx) ** 2 + (Y - cy) ** 2 <= (geom.bump_d_mm / 2 + self.bump_margin_mm) ** 2
        self.bump_mask = bm
        self.reset()
    def reset(self):
        self.H = None; self.H_t = -1e9; self.ref = None; self.ref_sharp = None
        self.kx = None; self.kv = 0.0; self.P = np.diag([1.0, 1.0]); self.t_prev = None
        self.lost_since = None
    def _sharp(self, g):
        return cv2.Laplacian(g, cv2.CV_64F).var()
    def step(self, img, t):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        found = detect_markers_robust(gray)
        reg_conf = 0.0; state = "OK"
        if len(found) >= 4:
            H, err = rect_homography(found, self.cam)
            self.H, self.H_t = H, t
            reg_conf = float(np.clip(1.0 - err / 3.0, 0.3, 1.0))
        elif len(found) == 3 and self.H is not None:
            H, _ = rect_homography(found, self.cam)
            self.H, self.H_t = H, t
            reg_conf = 0.8; state = "AFFINE3"
        elif self.H is not None and t - self.H_t <= self.hold_s:
            reg_conf = 0.6 * (1 - (t - self.H_t) / self.hold_s) + 0.3; state = "HOLD"
        else:
            return self._fail(t, "NO_REG", len(found))
        r = rectify(img, self.H, self.cam)
        lab = cv2.cvtColor(r, cv2.COLOR_BGR2LAB).astype(np.float32)
        if self.ref is None:
            self.ref = lab.copy(); self.ref_sharp = self._sharp(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY))
        # 수지는 b* (황색) 채널 상승이 지배적 → 조명/대비 변화에 강건
        db = lab[..., 2] - self.ref[..., 2]
        dL = lab[..., 0] - self.ref[..., 0]
        sat = (lab[..., 0] > 245) | (cv2.cvtColor(r, cv2.COLOR_BGR2GRAY) > 248)
        valid = ~sat & ~self.bump_mask
        sig = np.abs(db[valid])
        thr = max(4.0, 0.5 * np.percentile(sig, 99)) if sig.size else 4.0
        resin = (db > thr) & valid
        colfrac = resin.sum(0) / np.maximum(valid.sum(0), 1)
        x_meas = float(colfrac.sum()) / RECT_PX_PER_MM         # 등가 선단 (열별 충전률 적분)
        sharp = self._sharp(cv2.cvtColor(r, cv2.COLOR_BGR2GRAY))
        sharp_conf = float(np.clip(sharp / (0.35 * self.ref_sharp + 1e-9), 0, 1))
        snr = np.percentile(sig, 99) / (np.std(db[valid & ~resin]) + 1e-6) if sig.size else 0
        contrast_conf = float(np.clip((snr - 2.0) / 6.0, 0, 1))
        if resin.sum() < 0.002 * valid.sum() and self.kx is None:
            contrast_conf, x_meas = 1.0, 0.0      # 빈 셀(충전 전) — 정상 상태
        refl_conf = float(np.clip(1 - sat.mean() * 8, 0, 1))
        conf = reg_conf * (0.5 + 0.5 * sharp_conf) * (0.4 + 0.6 * contrast_conf) * (0.6 + 0.4 * refl_conf)
        # 칼만 필터 (등속 모델) + 단조 증가 제약 + 게이팅
        if self.kx is None:
            self.kx, self.kv, self.t_prev = x_meas, 0.0, t
        dt = max(t - self.t_prev, 1e-3); self.t_prev = t
        F = np.array([[1, dt], [0, 1]]); Q = np.diag([0.01, 0.05]) * dt
        xv = F @ np.array([self.kx, self.kv]); P = F @ self.P @ F.T + Q
        Rm = 0.05 / max(conf, 0.05)
        innov = x_meas - xv[0]
        if abs(innov) > 3.0 and conf < 0.8:      # 이상치 게이팅
            conf *= 0.5; state = "GATED"
        else:
            Sg = P[0, 0] + Rm; Kg = P[:, 0] / Sg
            xv = xv + Kg * innov; P = P - np.outer(Kg, P[0, :])
        self.kx, self.kv, self.P = max(xv[0], self.kx), max(xv[1], 0.0), P
        if conf < self.conf_min:
            return self._fail(t, "LOW_CONF", len(found), conf)
        self.lost_since = None
        return dict(x=float(self.kx), conf=float(conf), state=state, markers=len(found), rect=r,
                    resin_mask=resin, sat_mask=sat, db=db)
    def _fail(self, t, why, nm, conf=0.0):
        if self.lost_since is None:
            self.lost_since = t
        return dict(x=None, conf=float(conf), state=why, markers=nm, lost_for=t - self.lost_since)

# ---------------------------------------------------------------- 보이드/미충전 분류
def classify_defects_v1(rect_gray, x_front_mm):
    """1.0 방식 (비교 기준): 선단 뒤쪽에서 Otsu 로 '밝은 영역'을 모두 결함으로 간주 (범프/반사 구분 없음)."""
    n = rect_gray.shape[0]
    xf = int(max(0, x_front_mm - 0.5) * RECT_PX_PER_MM)
    _, bw = cv2.threshold(rect_gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = np.zeros_like(bw, bool)
    m[:, :xf] = bw[:, :xf] > 0
    dark = rect_gray < 100   # 범프(어두움)도 결함으로 오인
    m[:, :xf] |= dark[:, :xf]
    return m

def classify_defects_v2(out, x_front_mm, bump_mask, min_area_px=4, border_px=3):
    """2.0: 수지 마스크의 여집합 중 범프·반사 제외 → 연결요소 분석.
    선단 앞 미충전 영역과 연결 = 미충전(unfilled), 수지로 둘러싸인 고립 요소 = 보이드(void).
    반사 오인 방지: 포화 화소 인접 요소 중 원형도 높고 작은 것은 제외."""
    resin = out["resin_mask"]; sat = cv2.dilate(out["sat_mask"].astype(np.uint8), np.ones((5, 5))).astype(bool)
    cand = ~resin & ~bump_mask
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    n = cand.shape[0]
    cand[:border_px, :] = False; cand[-border_px:, :] = False; cand[:, :border_px] = False   # 정합 경계 잡음 제외
    xf = int(min(n, max(0, x_front_mm) * RECT_PX_PER_MM))
    nl, lab, stats, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8), connectivity=4)
    void = np.zeros_like(cand); unfilled = np.zeros_like(cand)
    for l in range(1, nl):
        m = lab == l
        a = stats[l, cv2.CC_STAT_AREA]
        if a < min_area_px:
            continue
        x0 = stats[l, cv2.CC_STAT_LEFT]; x1 = x0 + stats[l, cv2.CC_STAT_WIDTH]
        y0 = stats[l, cv2.CC_STAT_TOP]; y1 = y0 + stats[l, cv2.CC_STAT_HEIGHT]
        if (m & sat).sum() > 0.3 * a:
            continue                          # 반사 하이라이트
        touches_vent = x1 >= n - 1
        if touches_vent or x1 >= xf + 3:
            unfilled |= m
        else:
            void |= m
    return void, unfilled

def mask_scores(pred, truth):
    tp = (pred & truth).sum(); fp = (pred & ~truth).sum(); fn = (~pred & truth).sum()
    P = tp / (tp + fp) if tp + fp else (1.0 if not truth.any() else 0.0)
    R = tp / (tp + fn) if tp + fn else 1.0
    F1 = 2 * P * R / (P + R) if P + R else 0.0
    IoU = tp / (tp + fp + fn) if tp + fp + fn else 1.0
    return dict(TP=int(tp), FP=int(fp), FN=int(fn), precision=float(P), recall=float(R), F1=float(F1), IoU=float(IoU))


def object_scores(pred, truth, min_px=10):
    """객체 수준 평가: 정답 결함 연결요소(≥ min_px)가 예측과 겹치면 검출(TP), 예측 요소가 정답과 겹치지 않으면 오검출(FP)."""
    nt, lt = cv2.connectedComponents(truth.astype(np.uint8), connectivity=8)
    npd, lp = cv2.connectedComponents(pred.astype(np.uint8), connectivity=8)
    tp = fn = fp = 0
    for l in range(1, nt):
        m = lt == l
        if m.sum() < min_px: continue
        if (pred & m).any(): tp += 1
        else: fn += 1
    for l in range(1, npd):
        m = lp == l
        if m.sum() < min_px: continue
        if not (truth & m).any(): fp += 1
    return dict(obj_TP=tp, obj_FN=fn, obj_FP=fp)
