"""중간고사 보존 온도 모델 포팅 (legacy/midterm_replay/.../04_Control_Simulation/control.py).

플랜트: 2극 이산 모델 (dt = 1 s). y = 25 + offset·(1 − e^{−t/800}) + x1 + x2,
        x_i ← a_i x_i + (1 − a_i)·g_i·P·k_dist,   a_i = e^{−1/τ_i}
        g = (3.445, 0.3197) °C/W, τ = (226.0, 3597.9) s, offset 1.947 °C (FEA 적합값, 설계 입력 패키지 A plant_fit).
1.0 제어기: PI Kp 2.2, Ki 0.018 /s, 조건부 적분 anti-windup, 출력 0–30 W (중간고사 그대로).
외란: 2200–2700 s 히터 이득 ×0.73. 지표 정의도 중간고사와 같다 (정착 = 60 s 창 ±0.5 °C).
이 모듈의 1.0 결과는 보존 코드와 같은 식이며, 2.0 제어기만 새로 넣어 같은 조건으로 비교한다.
"""
from __future__ import annotations
import json, os
from dataclasses import dataclass, field
import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_FIT = os.path.join(_ROOT, "data", "design_inputs", "thermal_structural_supply", "thermal", "plant_fit_3mm_mica.json")

@dataclass
class MidtermPlant:
    gain: tuple = (3.4453215173724705, 0.31967339832868563)
    tau: tuple = (225.9588885791766, 3597.8661175417687)
    offset: float = 1.9473353906249997
    T_amb: float = 25.0
    gain_scale: float = 1.0        # 모델 오차 시험용 (±20 %)

    @classmethod
    def from_handoff(cls, path=_FIT):
        d = json.load(open(path))
        return cls(gain=tuple(d["gain_C_per_W"]), tau=tuple(d["time_constants_s"]), offset=d["steady_aux_offset_C"])

    # 2.0 피드포워드가 쓰는 '설계자 모델' (명목값)
    @property
    def G(self):
        return sum(self.gain)
    def steady_power(self, T):
        return max(0.0, (T - self.T_amb - self.offset) / self.G)
    @property
    def C_h(self):                 # 빠른 극의 등가 열용량 τ1/g1 [J/K]
        return self.tau[0] / self.gain[0]
    C_c = 0.0

class LegacyPI:
    """중간고사 1.0 PI (조건부 적분)."""
    name = "1.0 PI (중간고사 보존: Kp 2.2, Ki 0.018, 조건부 적분)"
    def __init__(self, Kp=2.2, Ki=0.018):
        self.Kp, self.Ki = Kp, Ki
    def reset(self):
        self.I = 0.0
    def update(self, Ts, Tm, dt, plant):
        e = Ts - Tm
        trial = self.I + self.Ki * e * dt
        pre = self.Kp * e + trial
        if 0 <= pre <= 30 or (pre > 30 and e < 0) or (pre < 0 and e > 0):
            self.I = trial
        return float(np.clip(self.Kp * e + self.I, 0, 30))

def simulate_midterm(controller, case="nominal", seed=2, t_end=3800, plant: MidtermPlant | None = None,
                     schedule=lambda s: 45.0 if s < 1000 else 65.0, sensor_bias=0.0):
    """보존 코드 thermal(qcase) 와 같은 시나리오. case: nominal | noise | loss | overtemp."""
    pl = plant or MidtermPlant()
    rng = np.random.default_rng(seed)
    x = np.zeros(2); g = np.array(pl.gain) * pl.gain_scale; tau = np.array(pl.tau)
    a = np.exp(-1 / tau)
    controller.reset()
    rows = []
    for sec in range(t_end + 1):
        Ts = schedule(sec)
        dist = case == "loss" and 2200 <= sec < 2700
        y = pl.T_amb + pl.offset * (1 - np.exp(-sec / 800)) + x.sum()
        m = y + sensor_bias + (rng.normal(0, .12) if case == "noise" else 0.0)
        forced = case == "overtemp" and sec >= 2300
        fault = forced or y >= 70
        P = 0.0 if fault else controller.update(Ts, m, 1.0, pl)
        rows.append((sec, Ts, y, m, P, int(fault), int(dist)))
        x = a * x + (1 - a) * g * P * (.73 if dist else 1)
    arr = np.array(rows)
    return dict(t=arr[:, 0], T_set=arr[:, 1], T=arr[:, 2], T_meas=arr[:, 3], P=arr[:, 4], fault=arr[:, 5], dist=arr[:, 6])

def _sustained(v, tol=.5, win=60):
    for i in range(len(v) - win + 1):
        if np.max(np.abs(v[i:i + win])) <= tol:
            return i
    return None

def midterm_metrics(o, case="nominal", tol=.5):
    """보존 코드와 같은 지표. tol=0.5 (중간고사), 0.2 (2.0 강화 기준)도 함께 본다."""
    T = o["T"]; second = T[1000:2200]
    rise = np.where(second >= 63)[0]
    first = T[:1000]
    return dict(rise_to_63_s=int(rise[0]) if len(rise) else None, settle_s=_sustained(second - 65, tol),
                overshoot_C=float(max(second) - 65), steady_error_C=float(65 - second[-60:].mean()),
                peak_W=float(o["P"].max()),
                warm45_settle_s=_sustained(first - 45, tol), warm45_overshoot_C=float(max(first) - 45),
                recovery_after_loss_s=_sustained(T[2700:] - 65, tol) if case == "loss" else None,
                loss_max_dev_C=float(np.abs(T[2200:2900] - 65).max()) if case == "loss" else None,
                ripple_pp_C=float(second[-300:].max() - second[-300:].min()))

class ModelFollowPI:
    """2.0 온도 제어기 (신규): 모델 추종 2자유도 제어.
    - 피드포워드: 명목 2극 모델을 역산해 모델 출력이 설정치에 가장 빨리 닿게 하는 전력 P_ff (0–P_ff_max W로 제한)
    - 피드백: 측정값과 '모델 출력'(설정치가 아님)의 차이에만 PI 작동 → 피드백이 피드포워드와 싸우지 않음
    - back-calculation anti-windup (1.0 의 조건부 적분과 다른 방식; anti-windup 자체는 1.0 에도 있었음)
    설계자 모델은 MidtermPlant 명목값이다. 실제 플랜트 이득이 ±20 % 달라도 피드백이 보정한다(시험)."""
    name = "2.0 모델추종 2-DOF PI + 모델역산 FF + back-calc AW"
    def __init__(self, Kp=8.0, Ki=0.1, Kaw=0.5, P_ff_max=24.0, model: MidtermPlant | None = None):   # validation/scripts/tune_temperature_controller.py
        self.Kp, self.Ki, self.Kaw, self.P_ff_max = Kp, Ki, Kaw, P_ff_max
        self.model = model or MidtermPlant()
    def reset(self):
        self.I = 0.0; self.xh = np.zeros(2); self.k = 0
    def update(self, Ts, Tm, dt, plant):
        m = self.model; g = np.array(m.gain); a = np.exp(-dt / np.array(m.tau))
        base = m.T_amb + m.offset * (1 - np.exp(-self.k * dt / 800))
        y_model = base + self.xh.sum()
        base_next = m.T_amb + m.offset * (1 - np.exp(-(self.k + 1) * dt / 800))
        # 다음 스텝 모델 출력이 Ts 가 되도록 하는 전력 (정상 유지 전력으로 수렴)
        free = base_next + (a * self.xh).sum()
        P_ff = float(np.clip((Ts - free) / ((1 - a) * g).sum(), 0.0, self.P_ff_max))
        e = y_model - Tm
        v = P_ff + self.Kp * e + self.I
        u = float(np.clip(v, 0.0, 30.0))
        self.I += (self.Ki * e + self.Kaw * (u - v)) * dt
        self.xh = a * self.xh + (1 - a) * g * P_ff
        self.k += 1
        return u


class FilteredModelFollowPI(ModelFollowPI):
    """2.0 최종 온도 제어기: ModelFollowPI + 피드백 경로 1차 저역통과 필터(시정수 tau_f).
    측정값과 모델 출력에 같은 필터를 걸어 두 신호의 위상 지연을 맞춘다. 필터는 피드백 오차에만 들어가므로
    피드포워드가 만드는 설정 변경 응답은 그대로 두고 센서 잡음이 히터 전력으로 전달되는 것만 줄인다."""
    name = "2.0 모델추종 2-DOF PI + 측정·모델 동일 저역통과 필터"
    def __init__(self, tau_f=4.0, Kp=4.0, Ki=0.1, **kw):   # 검증·시뮬레이터와 같은 최종값
        super().__init__(Kp=Kp, Ki=Ki, **kw); self.tau_f = tau_f
    def reset(self):
        super().reset(); self.Tf = None; self.Yf = None
    def update(self, Ts, Tm, dt, plant):
        m = self.model; g = np.array(m.gain); a = np.exp(-dt / np.array(m.tau))
        base = m.T_amb + m.offset * (1 - np.exp(-self.k * dt / 800))
        y_model = base + self.xh.sum()
        base_next = m.T_amb + m.offset * (1 - np.exp(-(self.k + 1) * dt / 800))
        free = base_next + (a * self.xh).sum()
        P_ff = float(np.clip((Ts - free) / ((1 - a) * g).sum(), 0.0, self.P_ff_max))
        if self.Tf is None: self.Tf, self.Yf = Tm, y_model
        af = dt / (self.tau_f + dt) if self.tau_f > 0 else 1.0
        self.Tf += af * (Tm - self.Tf); self.Yf += af * (y_model - self.Yf)
        e = self.Yf - self.Tf
        v = P_ff + self.Kp * e + self.I
        u = float(np.clip(v, 0.0, 30.0))
        self.I += (self.Ki * e + self.Kaw * (u - v)) * dt
        self.xh = a * self.xh + (1 - a) * g * P_ff
        self.k += 1
        return u
