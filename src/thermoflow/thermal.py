"""열 플랜트 및 온도 제어 (Thermal plant & temperature control).

2-노드 집중 열모델 (히터 블록 h, 셀 c):
  C_h dT_h/dt = P − (T_h−T_c)/R_hc − (T_h−T_amb)/R_hl
  C_c dT_c/dt = (T_h−T_c)/R_hc − (T_c−T_amb)/R_cl
정상상태 총 열저항은 중간고사 CalculiX 전체 장비 열해석 결과(65 °C 유지 10.387 W @ 3 mm 마이카,
6.524 W @ 6 mm)에서 R_tot = 40 K / P 로 맞춘다. 열용량은 부품 질량 추정값(이론값)이다.
PT100(MAX31865) 센서: 1차 지연 1.5 s, 양자화 0.03125 °C, 잡음 σ 0.02 °C.

제어기
  - PIBaseline: 중간고사 1.0 의 PI (출력 0~30 W, anti-windup 없음, 클램핑만)
  - PI2: 2.0 제어기 — 정상상태 feedforward P_ff=(T_set−T_amb)/R̂ + 2-자유도 설정치 가중(b)
         + back-calculation anti-windup + 설정치 램프 제한 + 이득 최적화(ITAE)
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np

@dataclass
class ThermalPlant:
    mica_mm: float = 3.0
    # ISSUE-01 재보정 (validation/scripts/calibrate_thermal_model.py): 중간고사 보고 1.0 응답(63 °C 78 s, 정착 114 s, 오버슈트 0.118 °C)을
    # 재현하도록 맞춘 추정값. draft1 값(C_h 45, C_c 30, R_hc 0.9)은 중간고사 응답을 재현하지 못해 폐기(E1).
    C_h: float = 74.34     # J/K
    C_c: float = 15.29     # J/K
    R_hc: float = 0.0750   # K/W
    T_amb: float = 25.0
    loss_split: float = 0.55  # 총 손실 중 히터측 비율 (간이)

    def __post_init__(self):
        P65 = {3.0: 10.387, 6.0: 6.524}.get(self.mica_mm)
        if P65 is None:
            P65 = 10.387 * (3.0 / self.mica_mm) ** 0.68
        self.R_tot = 40.0 / P65
        self._set_losses(self.R_tot)

    def _set_losses(self, R_tot):
        # 병렬 손실: 히터 손실 R_hl, 셀 손실 R_cl 을 R_tot 에 맞게 결정 (R_hc 직렬 영향 근사 반영)
        self.R_hl = R_tot / self.loss_split
        self.R_cl = R_tot / (1 - self.loss_split) + self.R_hc

    def steady_power(self, T_c):
        # 정상상태: 셀온도 T_c 유지에 필요한 출력
        q_cl = (T_c - self.T_amb) / self.R_cl
        T_h = T_c + q_cl * self.R_hc
        return q_cl + (T_h - self.T_amb) / self.R_hl

def simulate_temperature(controller, plant: ThermalPlant, T_set_of_t, t_end=600.0, dt=0.1,
                         T0=None, disturbance=None, seed=0, sensor_noise=0.02, sensor_tau=1.5,
                         P_max=30.0, sensor_fault=None):
    """disturbance(t) → 셀 손실 컨덕턴스 배율 (예: 팬 기류 증가 1.3).
    sensor_fault(t, T_meas) → 고장 주입된 측정값 (선택)."""
    rng = np.random.default_rng(seed)
    n = int(t_end / dt) + 1
    T_h = T_c = plant.T_amb if T0 is None else T0
    if T0 is not None:
        # 초기 정상상태로 시작
        P0 = plant.steady_power(T0)
        T_h = T0 + (T0 - plant.T_amb) / plant.R_cl * plant.R_hc
    T_s = T_c
    controller.reset()
    out = {k: np.zeros(n) for k in ("t", "T_cell", "T_heater", "T_meas", "P", "T_set")}
    for i in range(n):
        t = i * dt
        Ts = T_set_of_t(t)
        meas = T_s + rng.normal(0, sensor_noise)
        meas = np.round(meas / 0.03125) * 0.03125
        if sensor_fault is not None:
            meas = sensor_fault(t, meas)
        P = float(np.clip(controller.update(Ts, meas, dt, plant), 0.0, P_max))
        g = disturbance(t) if disturbance else 1.0
        dTh = (P - (T_h - T_c) / plant.R_hc - (T_h - plant.T_amb) / plant.R_hl) / plant.C_h
        dTc = ((T_h - T_c) / plant.R_hc - g * (T_c - plant.T_amb) / plant.R_cl) / plant.C_c
        T_h += dTh * dt
        T_c += dTc * dt
        T_s += (T_c - T_s) / sensor_tau * dt
        for k, v in (("t", t), ("T_cell", T_c), ("T_heater", T_h), ("T_meas", meas), ("P", P), ("T_set", Ts)):
            out[k][i] = v
    return out

@dataclass
class PIBaseline:
    Kp: float = 3.90          # ISSUE-01: 중간고사 1.0 응답 재현용 보정 이득 (calibrate_thermal.py)
    Ki: float = 0.00664
    P_max: float = 30.0
    name: str = "1.0 PI (baseline)"
    I0: float = 0.0
    def reset(self):
        self.I = self.I0
    def update(self, Ts, Tm, dt, plant):
        e = Ts - Tm
        self.I += self.Ki * e * dt          # anti-windup 없음 (중간고사 구조)
        return self.Kp * e + self.I

@dataclass
class PI2:
    Kp: float = 16.0          # ISSUE-01 재보정 플랜트 + 동적 FF 에서 4개 시나리오(3/6 mm × 냉간/45→65) 최악값 기준 격자탐색
    Ki: float = 0.8
    b: float = 1.0            # 설정치 가중 (2-DOF)
    Kaw: float = 0.5          # back-calculation 이득
    ramp: float = 0.5         # °C/s 설정치 변화율 제한
    use_ff: bool = True
    P_max: float = 30.0
    R_hat_scale: float = 1.0  # 플랜트 R 추정 오차 모사
    C_ff: float = 1.0         # 동적 FF 배율 (열용량 추정 정확도 모사)
    name: str = "2.0 PI+FF+AW"
    def reset(self):
        self.I = 0.0
        self.r = None
        self.u_prev = 0.0
    def update(self, Ts, Tm, dt, plant):
        if self.r is None:
            self.r = Tm
        step = np.clip(Ts - self.r, -self.ramp * dt, self.ramp * dt)
        self.r += step
        ff = 0.0
        if self.use_ff:
            # 정적 FF(유지 전력) + 동적 FF(열용량 × 설정치 변화율). 동적 항은 ISSUE-01 재보정 후 냉간 기동 오버슈트(1.3 °C) 때문에 추가
            ff = plant.steady_power(self.r) * self.R_hat_scale + self.C_ff * (plant.C_h + plant.C_c) * step / dt
        e = self.r - Tm
        v = self.Kp * (self.b * self.r - Tm) + self.I + ff
        u = float(np.clip(v, 0.0, self.P_max))
        self.I += (self.Ki * e + self.Kaw * (u - v)) * dt
        return u

def step_metrics(out, T_from, T_to, t_step=0.0, band=0.2):
    t, T = out["t"], out["T_cell"]
    m = t >= t_step
    t, T = t[m] - t_step, T[m]
    reach = t[np.argmax(T >= T_to - 2.0)] if (T >= T_to - 2.0).any() else np.nan
    over = max(0.0, T.max() - T_to)
    outside = np.flatnonzero(np.abs(T - T_to) > band)
    settle = t[outside[-1]] if outside.size and outside[-1] < len(t) - 1 else (np.nan if outside.size else 0.0)
    tail = T[t >= t[-1] - 60]
    ss = tail.mean() - T_to
    itae = np.trapezoid(t * np.abs(T - T_to), t)
    return dict(t_reach_m2=float(reach), overshoot=float(over), t_settle=float(settle),
                ss_error=float(ss), ss_ripple_pp=float(tail.max() - tail.min()), ITAE=float(itae))
