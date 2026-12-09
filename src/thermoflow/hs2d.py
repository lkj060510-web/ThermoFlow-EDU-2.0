"""2차원 깊이평균 Hele-Shaw 충전 솔버 (2-D depth-averaged Hele-Shaw filling solver).

지배식: 간극 평균 Darcy 유동  q = -(h^3/12μ)∇p,  ∇·q = 0 (충전 영역, 비압축).
경계조건: 입구(x=0) p = p_res (개방 저장부, 대기압 0),
          자유 선단 p = -Pc_i,  Pc_i = 2γcosθ_i/h  (θ_i: 국부 접촉각 — 젖음 불균일 모사),
          범프(기둥) 및 측벽: 비투과(no-flux), 출구(x=L): 공기 배출(vent).
선단 추적: 유한체적 충전률(fill fraction) 방법 (pseudo-VOF). 충전 셀의 압력을 희소 선형계로 풀고,
          선단 셀로 들어가는 유량만큼 충전률을 증가시킨다.
보이드(void): 출구와 연결되지 않은 미충전 영역이 생기면 공기가 갇힌 것으로 판정하고 동결한다.
          상부 2D 영상에서는 이 영역의 '투영 면적'만 관측된다(3D 기포 부피와 구분).
질량보존: 매 스텝 입구 유입 체적 = Σ 충전 체적 증가량 을 점검한다 (mass_error 기록).
선단 고정(pin_empty_front, 기본 켬): 압력 해가 아직 비어 있는(충전률 0) 선단 셀에서 유출(역류)을 주면, 그 셀을 불투과로
          고정하고 압력을 다시 푼다(최대 6회). 고정하지 않으면 빈 셀에서 '음의 수지'가 빠져나가 셀 충전 체적이 저장부
          유출 체적보다 4.7–7.3 % 커지는 누설이 생긴다(내부 유량 합 검사로는 드러나지 않음). 수정 후 결합 체적 오차는 0.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy import ndimage
from .materials import Fluid, DEFAULT_FLUID
from .geometry import CellGeometry

@dataclass
class HS2DResult:
    geom: CellGeometry
    dx_mm: float
    t: np.ndarray                 # 기록 시각
    x_eq_mm: np.ndarray           # 등가 선단 위치 (충전 면적 / 개방 폭)
    x_min_mm: np.ndarray          # 행별 선단의 최소 (가장 뒤처진 선단)
    x_max_mm: np.ndarray          # 행별 선단의 최대
    fill_ratio: np.ndarray        # 충전 체적 / 전체 개방 체적
    void_ratio: np.ndarray        # 보이드(갇힌 공기) 투영 면적 / 개방 면적
    V_res_uL: np.ndarray
    starved: np.ndarray
    t_complete: float | None      # 모든 도달 가능 영역 충전 완료 시각
    t_front20: float | None       # 등가 선단 L 도달 시각 (가장 앞선 선단이 아니라 평균)
    reason: str
    snapshots: list = field(default_factory=list)   # (t, f-field float16)
    solid: np.ndarray | None = None
    void_mask: np.ndarray | None = None
    final_f: np.ndarray | None = None
    mass_error_max: float = 0.0
    n_steps: int = 0
    skew_mid_mm: float = float("nan")  # 등가선단 L/2 일 때 x_max - x_min (충전 균일도 지표)

def _theta_field(shape, theta0, sigma_deg, corr_cells, seed):
    if sigma_deg <= 0:
        return np.full(shape, theta0)
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(shape)
    if corr_cells > 0:
        n = ndimage.gaussian_filter(n, corr_cells, mode="wrap")
        n /= n.std() + 1e-12
    return np.clip(theta0 + sigma_deg * n, 5.0, 80.0)

def simulate_hs2d(geom: CellGeometry, T_of_t=lambda t: 45.0, Q_supply_of_t=lambda t: 1e9,
                  V0_uL: float = 1e9, fluid: Fluid = DEFAULT_FLUID, dx_mm: float = 0.2,
                  theta_sigma_deg: float = 4.0, theta_corr_mm: float = 0.6, seed: int = 1,
                  V_min_uL: float = 5.0, t_end: float = 3600.0, df_max: float = 0.35,
                  snapshot_every_s: float | None = None, max_steps: int = 200000, stop_on_starve: bool = True,
                  pin_empty_front: bool = True) -> HS2DResult:
    import inspect
    try:
        _two_arg = len(inspect.signature(Q_supply_of_t).parameters) >= 2
    except (TypeError, ValueError):
        _two_arg = False
    bump = geom.raster(dx_mm)
    ny, nx = bump.shape
    h = geom.h
    dx = dx_mm * 1e-3
    if getattr(geom, "bump_h_um", None) is not None:
        # 부분 높이 범프 (설계 입력 CAD: 65 µm): 범프 위는 막히지 않고 국부 간극 h − h_b 로 흐른다
        if geom.bump_h_um >= geom.gap_um:
            raise ValueError("bump height must be smaller than gap")
        solid = np.zeros_like(bump)
        hmap = np.where(bump, h - geom.bump_h_um * 1e-6, h)
    else:
        solid = bump                            # 관통 기둥 (상·하판 연결)
        hmap = np.full(bump.shape, h)
    cellV = dx * dx * hmap                      # m^3 (셀별)
    theta = _theta_field(solid.shape, fluid.theta_deg, theta_sigma_deg, theta_corr_mm / dx_mm, seed)
    cos_t = np.cos(np.radians(theta))
    f = np.zeros((ny, nx))
    void = np.zeros((ny, nx), bool)
    open_ = ~solid
    n_open = open_.sum()
    idx = -np.ones((ny, nx), int)
    t = 0.0
    V = V0_uL
    rec = {k: [] for k in ("t", "xeq", "xmin", "xmax", "fill", "void", "V", "st")}
    snaps = []
    next_snap = 0.0
    t_complete = None
    t_front20 = None
    reason = "timeout"
    mass_err = 0.0
    skew_mid = float("nan")
    open_per_col = open_.sum(axis=0)
    step = 0
    last_void_check = 0
    while t < t_end and step < max_steps:
        step += 1
        T = T_of_t(t)
        mu = fluid.viscosity(T)
        gam = fluid.surface_tension(T)
        g = hmap ** 3 / (12.0 * mu)             # 셀 컨덕턴스 [m^3/(Pa·s)] (정사각 셀: 면폭/거리 = 1)
        gflat = g.ravel()
        Pc = 2.0 * gam * cos_t / hmap           # 국부 모세관압 (평행판, 국부 간극)
        F = (f >= 1.0 - 1e-12) & open_
        # 선단 셀: 미충전 개방 셀 중 충전 셀과 이웃하거나 입구 첫 열
        nbF = np.zeros_like(F)
        nbF[:, 1:] |= F[:, :-1]; nbF[:, :-1] |= F[:, 1:]
        nbF[1:, :] |= F[:-1, :]; nbF[:-1, :] |= F[1:, :]
        inlet_col = np.zeros_like(F); inlet_col[:, 0] = True
        front = open_ & ~F & ~void & (nbF | inlet_col)
        if not front.any():
            t_complete = t
            reason = "filled"
            break
        pinned = np.zeros_like(front)
        for _it in range(6):
            front_eff = front & ~pinned
            # --- 압력 선형계 (충전 셀) ---
            fi = np.flatnonzero(F.ravel())
            nF = fi.size
            p_full = np.zeros(ny * nx)
            pfix = -Pc.ravel()
            if nF:
                idx.ravel()[:] = -1
                idx.ravel()[fi] = np.arange(nF)
                rows, cols, vals = [], [], []
                diag = np.zeros(nF)
                rhs = np.zeros(nF)
                iy, ix = np.divmod(fi, nx)
                for dy, dxn in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    jy, jx = iy + dy, ix + dxn
                    inside = (jy >= 0) & (jy < ny) & (jx >= 0) & (jx < nx)
                    jyc, jxc = np.clip(jy, 0, ny - 1), np.clip(jx, 0, nx - 1)
                    jflat = jyc * nx + jxc
                    isF = inside & F.ravel()[jflat]
                    isFront = inside & front_eff.ravel()[jflat]
                    gi, gj = gflat[fi], gflat[jflat]
                    Gij = 2 * gi * gj / (gi + gj)          # 조화평균 (면 컨덕턴스)
                    # 충전-충전
                    k = np.flatnonzero(isF)
                    rows.append(k); cols.append(idx.ravel()[jflat[k]]); vals.append(-Gij[k])
                    diag[k] += Gij[k]
                    # 충전-선단 (Dirichlet p = -Pc)
                    k = np.flatnonzero(isFront)
                    diag[k] += Gij[k]
                    rhs[k] += Gij[k] * pfix[jflat[k]]
                    # 입구 (x<0 면): 반셀 거리 → 2g, p_res = 0
                    if dxn == -1:
                        k = np.flatnonzero(jx < 0)
                        diag[k] += 2 * gi[k]
                rows.append(np.arange(nF)); cols.append(np.arange(nF)); vals.append(diag)
                A = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nF, nF))
                p = spla.spsolve(A.tocsc(), rhs)
                p_full[fi] = p
            # --- 선단 유량 ---
            q = np.zeros((ny, nx))
            P2 = p_full.reshape(ny, nx)
            Pf = -Pc
            for dy, dxn in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                src = np.roll(F, (dy, dxn), axis=(0, 1))
                Psrc = np.roll(P2, (dy, dxn), axis=(0, 1))
                gsrc = np.roll(g, (dy, dxn), axis=(0, 1))
                Gp = 2 * g * gsrc / (g + gsrc)
                if dxn == 1: src[:, 0] = False
                if dxn == -1: src[:, -1] = False
                if dy == 1: src[0, :] = False
                if dy == -1: src[-1, :] = False
                m = front_eff & src
                q[m] += Gp[m] * (Psrc[m] - Pf[m])
            # 입구에서 직접 들어오는 첫 열 선단 셀
            m = front_eff & inlet_col
            q_direct = 2 * g[m] * (0.0 - Pf[m])
            q[m] += q_direct
            # 빈 선단 셀(f=0)에서 역류(q<0)가 계산되면 메니스커스가 후퇴할 유체가 없다 → 그 셀은 이번 스텝 비투과(고정)로 다시 푼다
            bad = front_eff & (f <= 1e-9) & (q < 0) if pin_empty_front else np.zeros_like(front)
            if not bad.any():
                break
            pinned |= bad
        # 역류(q<0, 선단 후퇴)도 허용해야 질량보존이 성립한다 (충전률은 0~1로 제한)
        # 입구 총유량 = 충전 셀의 입구 플럭스 + 첫열 선단 직접 유입
        Q_in = (2 * g[:, 0][F[:, 0]] * (0.0 - P2[:, 0][F[:, 0]])).sum() + q_direct.sum()
        Q_in_uLmin = Q_in * 1e9 * 60
        Q_sup = max(0.0, Q_supply_of_t(t, V) if _two_arg else Q_supply_of_t(t))
        starved = (V <= V_min_uL) and (Q_in_uLmin > Q_sup)
        scale = (Q_sup / Q_in_uLmin) if (starved and Q_in_uLmin > 0) else 1.0
        q *= scale
        # 질량보존 점검 (선단 유량 합 = 입구 유량, 정상 상태 비압축)
        if Q_in > 0:
            mass_err = max(mass_err, abs(q.sum() - Q_in * scale) / (Q_in * scale + 1e-30))
        # --- 적응 시간간격 ---
        rate = q / cellV
        with np.errstate(divide="ignore", invalid="ignore"):
            tfill = np.where(rate > 0, (1 - f) / rate, np.where(rate < 0, f / -rate, np.inf))
        tfill[~front] = np.inf
        tfill[tfill <= 1e-12] = np.inf
        dt_fill = tfill.min()
        rmax = np.abs(rate).max()
        dt = min(df_max / rmax if rmax > 0 else 1.0, max(dt_fill, 1e-6) * 1.0001)
        if snapshot_every_s and t + dt > next_snap and dt > 1e-9:
            dt = max(min(dt, next_snap - t + 1e-9), 1e-6)
        f = np.clip(f + rate * dt, 0.0, 1.0)
        f[solid] = 0.0
        V = max(V + (Q_sup - Q_in_uLmin * scale) * dt / 60.0, 0.0)
        t += dt
        # --- 보이드 판정 (출구와 단절된 미충전 영역) ---
        if step - last_void_check >= 5:
            last_void_check = step
            un = open_ & (f < 1.0 - 1e-12) & ~void
            lab, nlab = ndimage.label(un)
            if nlab > 1:
                vent = set(np.unique(lab[:, -1])) - {0}
                # 입구열 미충전(아직 입구 접촉) 영역도 갇힌 것이 아님
                inlet_touch = set(np.unique(lab[:, 0][~F[:, 0]])) - {0} if t < 1e-3 else set()
                trapped = np.isin(lab, [l for l in range(1, nlab + 1) if l not in vent and l not in inlet_touch])
                void |= trapped
        # --- 기록 ---
        filled_area = (f * open_).sum()
        x_eq = filled_area / max(open_per_col.mean(), 1) * dx_mm
        rowfront = []
        for r in range(0, ny, max(1, ny // 40)):
            row = f[r] >= 0.5
            rowfront.append((np.flatnonzero(row).max() + 1) * dx_mm if row.any() else 0.0)
        rowfront = np.array(rowfront)
        fill_ratio = filled_area / n_open
        void_ratio = (void & open_).sum() / n_open
        rec["t"].append(t); rec["xeq"].append(x_eq); rec["xmin"].append(rowfront.min()); rec["xmax"].append(rowfront.max())
        rec["fill"].append(fill_ratio); rec["void"].append(void_ratio); rec["V"].append(V); rec["st"].append(starved)
        if math.isnan(skew_mid) and x_eq >= geom.L_mm / 2:
            skew_mid = rowfront.max() - rowfront.min()
        if t_front20 is None and x_eq >= geom.L_mm * (1 - void_ratio) - 1e-9 and fill_ratio + void_ratio >= 0.999:
            t_front20 = t
        if snapshot_every_s and t >= next_snap:
            snaps.append((t, f.astype(np.float16), void.copy()))
            next_snap += snapshot_every_s
        # 진행 불가 (공급 0 상태로 정체) 감지
        # stop_on_starve=False: 공급계가 아직 첫 토출 전(스프링 압축 중)이라 일시적으로 0 인 경우를 위해 계속 진행
        if stop_on_starve and Q_sup <= 0 and starved:
            reason = "supply_starved_stop"
            break
    if snapshot_every_s:
        snaps.append((t, f.astype(np.float16), void.copy()))
    a = {k: np.array(v) for k, v in rec.items()}
    return HS2DResult(geom, dx_mm, a["t"], a["xeq"], a["xmin"], a["xmax"], a["fill"], a["void"], a["V"], a["st"],
                      t_complete, t_front20, reason, snaps, solid, void, f, mass_err, step, skew_mid)
