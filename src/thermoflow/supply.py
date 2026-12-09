"""시린지 정밀 공급계 모델 (Syringe supply drive model).

구동 체인: 스테퍼(200 step/rev, 마이크로스텝) → 리드스크루(2 mm/rev) → 백래시 → 축 연결 강성 k
          → 플런저(정마찰 Fs / 동마찰 Fk, 점성 감쇠 c) → 시린지 유체(기포 컴플라이언스 C_f)
          → 토출 니들 저항 R_out → 개방 저장부 (대기압).  ※ 셀로 강제 압송하지 않는다.
  준정적 stick-slip: F_net = k·max(0, x_m − x_p − b) − p·A 가 정마찰 Fs 를 넘으면
                   Δx_p = 2(F_net − Fk)/k 만큼 미끄러진다 (비감쇠 반주기 근사)
  유체:           C_f·dp/dt = A·dx_p/dt − p/R_out,   Q_out = p/R_out

1.0 (baseline): 1/4 마이크로스텝, k=150 N/mm, b=0.04 mm, ΔF=Fs−Fk=3 N (보정 추정값), 개방루프, 프라이밍 없음
MC2 가정:       중간고사에서 이미 제시한 가정 (600 N/mm, ΔF 0.5 N, b 0.01 mm + 명령 프라이밍). 2.0 신규 기능이 아님.
2.0 (new):      MC2 가정을 CAD 부품으로 구체화(직결 커플링 600 N/mm, PTFE 가스켓 ΔF 0.5 N) + 신규: 1/16 마이크로스텝, 예압 너트 b=0.005 mm
                + 압력센서 기반 프라이밍(백래시·예압 고속 소거) + 토출량 관측기(Q̂ = p̂/R̂_out)
                + 누적 토출 체적 PI 보정 + 공급 부족 피드백(저장부 체적 추정 → 유량 상향, 상한 100 µL/min)
수치는 모두 모델 가정값(이론/설계값)이며 실측이 아니다.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np

@dataclass
class SyringeHW:
    name: str
    microstep: int
    k_Nmm: float
    backlash_mm: float
    Fs: float
    Fk: float
    D_mm: float = 4.7
    lead_mm: float = 2.0
    steps_rev: int = 200
    C_f_m3Pa: float = 5e-14        # 유체/기포 컴플라이언스 (≈5 µL 기포)
    R_out: float = 2.4e13          # Pa·s/m^3 (100 µL/min 에서 40 kPa)
    p_sensor: bool = False

    @property
    def A(self):
        return math.pi * (self.D_mm * 1e-3) ** 2 / 4

    @property
    def uL_per_mm(self):
        return self.A * 1e-3 * 1e9

    @property
    def mm_per_ustep(self):
        return self.lead_mm / (self.steps_rev * self.microstep)

# ISSUE-01 재보정 (validation/scripts/calibrate_supply_model.py): 1.0 의 k, ΔF, 백래시는 보고서에 없어 중간고사 보고 값
# (첫 토출 222.52 s, 60 s 창 오차 40.964 %, 25 µL/min 1.49 %)에 맞춘 추정값. 잔차는 results/supply_calibration.json.
HW_V1 = SyringeHW("1.0", microstep=4, k_Nmm=150.0, backlash_mm=0.04, Fs=27.0, Fk=24.0)
# 중간고사 MC2 가정 (보고서 p13/p19): 600 N/mm, ΔF 0.5 N, 백래시 0.01 mm. 마이크로스텝은 1.0 과 동일(1/4).
HW_MC2 = SyringeHW("MC2 가정(중간고사)", microstep=4, k_Nmm=600.0, backlash_mm=0.01, Fs=24.5, Fk=24.0)
REVD_PRIME_MM = 0.21   # Rev D 명령 프라이밍 거리 (보정값, 첫 토출 8.96 s 목표 → 모델 12.07 s)
HW_V2 = SyringeHW("2.0", microstep=16, k_Nmm=600.0, backlash_mm=0.005, Fs=24.5, Fk=24.0, p_sensor=True)

@dataclass
class SupplyCtrl:
    priming: bool = False
    observer: bool = False
    shortage_fb: bool = False
    prime_speed_mm_s: float = 0.2
    prime_p_kPa: float = 0.5        # 압력 상승 감지 임계 (첫 토출 직전)
    prime_mode: str = "pressure"    # "pressure": 압력센서로 종료 (2.0) / "command": 고정 거리 전진 (중간고사 Rev D 명령 프라이밍)
    prime_dist_mm: float = 0.05     # command 모드 전진 거리
    Kp_vol: float = 0.02            # 1/s (누적 체적 오차 → 유량 보정)
    Ki_vol: float = 0.0005
    Q_max_uLmin: float = 100.0
    V_res_target_uL: float = 30.0

def simulate_supply(hw: SyringeHW, ctrl: SupplyCtrl, Q_cmd_uLmin, t_end=900.0, dt=0.01,
                    V_res_of_t=None, seed=0, motor_stall_at=None):
    """Q_cmd_uLmin: 상수 또는 함수 f(t). V_res_of_t: 저장부 체적 추정 콜백(공급 부족 피드백용)."""
    rng = np.random.default_rng(seed)
    Qf = Q_cmd_uLmin if callable(Q_cmd_uLmin) else (lambda t, q=Q_cmd_uLmin: q)
    n = int(t_end / dt) + 1
    x_m = 0.0; x_p = 0.0; p = 0.0
    pos_cmd = 0.0          # 이상적 모터 위치 [mm] (연속)
    steps_done = 0
    V_out = 0.0; V_cmd = 0.0; I = 0.0; V_est_obs = 0.0
    priming = ctrl.priming
    prime_done_t = None
    first_t = None
    rec = {k: np.zeros(n) for k in ("t", "Q_out", "V_out", "V_cmd", "p_kPa", "Q_set")}
    A = hw.A
    for i in range(n):
        t = i * dt
        Qc = Qf(t)
        # ---- 공급 명령 결정 ----
        if priming:
            v_mm_s = ctrl.prime_speed_mm_s
            if ctrl.prime_mode == "command":
                if pos_cmd >= ctrl.prime_dist_mm:     # 명령 거리 도달로 프라이밍 종료 (센서 없음)
                    priming = False
                    prime_done_t = t
            elif p / 1e3 >= ctrl.prime_p_kPa:   # 압력 센서로 프라이밍 종료
                priming = False
                prime_done_t = t
            Q_set = 0.0
        else:
            Q_set = Qc
            if ctrl.shortage_fb and V_res_of_t is not None:
                Vr = V_res_of_t(t)
                if Vr < ctrl.V_res_target_uL:
                    Q_set = min(ctrl.Q_max_uLmin, Qc + (ctrl.V_res_target_uL - Vr) * 2.0)
            V_cmd += Q_set * dt / 60.0
            v_mm_s = Q_set / 60.0 / hw.uL_per_mm
            if ctrl.observer:
                # 관측된 누적 토출량과 명령 누적량 차이를 PI 보정
                err = V_cmd - V_est_obs
                I += err * dt
                v_mm_s += (ctrl.Kp_vol * err + ctrl.Ki_vol * I) / hw.uL_per_mm
                v_mm_s = max(v_mm_s, 0.0)
        if motor_stall_at is not None and t >= motor_stall_at:
            v_mm_s = 0.0
        pos_cmd += v_mm_s * dt
        # 마이크로스텝 양자화
        target_steps = math.floor(pos_cmd / hw.mm_per_ustep)
        x_m = target_steps * hw.mm_per_ustep
        # ---- 기구/유체 ----
        Fs_spring = hw.k_Nmm * max(0.0, x_m - x_p - hw.backlash_mm)
        F_net = Fs_spring - p * A
        # 준정적 stick-slip (관성 암묵 처리): 정마찰을 넘으면 비감쇠 진동 1/2 주기 후 정지 —
        # 정지 시 순힘 = 2·Fk − F_net  →  변위 점프 Δx = 2·(F_net − Fk)/k
        v_p = 0.0
        if F_net > hw.Fs:
            jump = 2.0 * (F_net - hw.Fk) / hw.k_Nmm
            v_p = jump / dt
        x_p += v_p * dt
        Qin = A * v_p * 1e-3                         # m^3/s
        Q_out = max(p, 0.0) / hw.R_out
        p += (Qin - Q_out) / hw.C_f_m3Pa * dt
        p = max(p, 0.0)
        V_out += Q_out * dt * 1e9
        if ctrl.observer:
            p_m = p + rng.normal(0, 30.0)
            V_est_obs += max(p_m, 0) / hw.R_out * dt * 1e9
        if first_t is None and V_out >= 0.05:
            first_t = t
        rec["t"][i] = t; rec["Q_out"][i] = Q_out * 1e9 * 60; rec["V_out"][i] = V_out
        rec["V_cmd"][i] = V_cmd; rec["p_kPa"][i] = p / 1e3; rec["Q_set"][i] = Q_set
    rec["first_dispense_s"] = first_t
    rec["prime_done_s"] = prime_done_t
    return rec

def window_error(rec, Q_cmd, t0=300.0, t1=900.0, win=60.0):
    """60 s 이동창 토출량 오차 최대값 [%] (명령 대비)."""
    t, V = rec["t"], rec["V_out"]
    dt = t[1] - t[0]
    w = int(win / dt)
    i0, i1 = int(t0 / dt), int(t1 / dt)
    errs = []
    for i in range(i0, i1 - w, int(1.0 / dt)):
        dv = V[i + w] - V[i]
        errs.append(abs(dv - Q_cmd * win / 60.0) / (Q_cmd * win / 60.0) * 100)
    return float(max(errs)), float(np.mean(errs))
