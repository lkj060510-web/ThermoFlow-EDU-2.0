"""1차원 모세관 충전 모델 (1-D capillary filling models).

(1) baseline_midterm: 중간고사 1.0 모델 재구현 — 평행판 Washburn, γcosθ 상수, 저장부·범프 무시.
    x(t)^2 = γcosθ·h·t / (3μ)
(2) Flow1D (신규 2.0): Darcy–Hele-Shaw 균질화 모델
    - 유효 투과율 1/k = 12/h^2 + 1/k_array (Gebart 1992, 원기둥 직교 유동)
    - 모세관압 Pc = γcosθ·(2/h + π·d·n_A/(1-φ))  (판 + 범프 측면 젖음 둘레)
    - 선단: dx/dt = k·Pc_eff / (μ·ε·x),  ε = 1-φ (다공도)
    - 개방 저장부 질량수지 dV/dt = Q_cmd - Q_cell, V ≤ V_min 이면 공급 제한(Q_cell = Q_supply)
    - 온도 이력 T(t) → μ(T), γ(T)
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np
from .materials import Fluid, DEFAULT_FLUID, MIDTERM_GAMMA_COS
from .geometry import CellGeometry

def baseline_midterm_fill_time(gap_um: float, T_C: float = 45.0, L_mm: float = 20.0,
                               fluid: Fluid = DEFAULT_FLUID, temperature_dependent: bool = False) -> float:
    h = gap_um * 1e-6
    mu = fluid.viscosity(T_C) if temperature_dependent else fluid.mu_ref
    D = MIDTERM_GAMMA_COS * h / (3.0 * mu)
    return (L_mm * 1e-3) ** 2 / D

def gebart_permeability(geom: CellGeometry) -> float:
    """Gebart(1992) 섬유배열 직교 투과율 [m^2] (원기둥이 간극 전체를 관통)."""
    if geom.array == "plain":
        return math.inf
    r = geom.bump_d_mm * 1e-3 / 2
    phi = geom.solid_fraction()
    if geom.array == "inline":
        C1, phimax = 16.0 / (9 * math.pi * math.sqrt(2)), math.pi / 4
    else:
        C1, phimax = 16.0 / (9 * math.pi * math.sqrt(6)), math.pi / (2 * math.sqrt(3))
    phi = min(phi, phimax * 0.999)
    return C1 * (math.sqrt(phimax / phi) - 1.0) ** 2.5 * r ** 2

def effective_permeability(geom: CellGeometry) -> float:
    """균질화 유효 투과율 [m^2].

    범프 직경 d 가 간극 h 보다 충분히 크면(d ≥ 2h) 간극 방향 점성이 지배하는 Hele-Shaw 영역이므로
    기둥 주위 유동은 2D 포텐셜 유동이 되고, 비전도 원기둥 배열의 Maxwell–Rayleigh 근사
    k = (h^2/12)·(1-φ)/(1+φ) 를 쓴다. d < 2h 이면 Gebart 원기둥 투과율과 직렬 결합한다.
    """
    h = geom.h
    k_hs = h * h / 12.0
    if geom.array == "plain":
        return k_hs
    phi = geom.solid_fraction()
    if geom.bump_d_mm * 1e-3 >= 2 * h:
        return k_hs * (1 - phi) / (1 + phi)
    ka = gebart_permeability(geom)
    return 1.0 / (1.0 / k_hs + 1.0 / ka)

def effective_params(geom: CellGeometry, fluid: Fluid, T_C: float, theta_deg: float | None = None):
    h = geom.h
    k = effective_permeability(geom)
    phi = geom.solid_fraction()
    eps = 1.0 - phi
    gc = fluid.gamma_cos(T_C, theta_deg)
    Pc = gc * (2.0 / h + math.pi * geom.bump_d_mm * 1e-3 * geom.number_density() / max(eps, 1e-6)) \
        if geom.array != "plain" else gc * 2.0 / h
    return k, Pc, eps

def ideal_fill_time(geom: CellGeometry, fluid: Fluid = DEFAULT_FLUID, T_C: float = 45.0) -> float:
    k, Pc, eps = effective_params(geom, fluid, T_C)
    mu = fluid.viscosity(T_C)
    L = geom.L_mm * 1e-3
    return mu * eps * L * L / (2 * k * Pc)

@dataclass
class Flow1DResult:
    t: np.ndarray
    x_mm: np.ndarray
    V_res_uL: np.ndarray
    Q_cell_uLmin: np.ndarray
    starved: np.ndarray
    T_C: np.ndarray
    t_fill: float | None
    reason: str
    supply_start_s: float = 0.0
    meta: dict = field(default_factory=dict)

def simulate_flow1d(geom: CellGeometry, T_of_t, Q_supply_of_t, V0_uL: float,
                    fluid: Fluid = DEFAULT_FLUID, V_min_uL: float = 5.0,
                    t_end: float = 1800.0, dt: float = 0.02, x0_mm: float = 0.05) -> Flow1DResult:
    """명시적 시간적분 (선단 위치 x 와 저장부 체적 V).

    T_of_t(t) → °C, Q_supply_of_t(t) → µL/min (저장부로 실제 들어가는 토출량).
    공급 부족: V ≤ V_min 이면 셀 유입량은 실시간 토출량으로 제한된다.
    """
    L = geom.L_mm * 1e-3
    W = geom.W_mm * 1e-3
    h = geom.h
    n = int(t_end / dt) + 1
    ts, xs, Vs, Qs, st, Ts = [], [], [], [], [], []
    x = x0_mm * 1e-3
    V = V0_uL
    t = 0.0
    t_fill = None
    reason = "timeout"
    rec_every = max(1, int(0.2 / dt))
    for i in range(n):
        T = T_of_t(t)
        k, Pc, eps = effective_params(geom, fluid, T)
        mu = fluid.viscosity(T)
        v_cap = k * Pc / (mu * eps * x)                  # m/s, 모세관 구동 선단 속도
        Q_cap = eps * W * h * v_cap * 1e9 * 60           # µL/min
        Q_sup = max(0.0, Q_supply_of_t(t))
        starved = V <= V_min_uL and Q_cap > Q_sup
        Q = min(Q_cap, Q_sup) if starved else Q_cap
        if i % rec_every == 0:
            ts.append(t); xs.append(x * 1e3); Vs.append(V); Qs.append(Q); st.append(starved); Ts.append(T)
        dx = Q / (eps * W * h * 1e9 * 60) * dt
        x += dx
        V += (Q_sup - Q) * dt / 60.0
        V = max(V, 0.0)
        t += dt
        if x >= L:
            t_fill = t
            reason = "filled"
            ts.append(t); xs.append(L * 1e3); Vs.append(V); Qs.append(Q); st.append(starved); Ts.append(T)
            break
    return Flow1DResult(np.array(ts), np.array(xs), np.array(Vs), np.array(Qs), np.array(st),
                        np.array(Ts), t_fill, reason)
