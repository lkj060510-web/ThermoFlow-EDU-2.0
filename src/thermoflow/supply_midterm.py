"""중간고사 보존 공급 모델 포팅 (legacy/.../04_Control_Simulation/control.py Motion, 통합 실행 설정 run.py).
1.0 통합 설정: 백래시 0.01 mm, 강성 600 N/mm, Fs = 16 + 0.02·A, Fk = Fs − 0.5 N, 1/16 µstep(0.000625 mm), 가속 0.2 mm/s²,
           프라이밍 = max(Q, 25) µL/min 로 첫 토출까지 (보존 코드 그대로).
2.0 추가(신규): 예압 너트(백래시 0.005 mm), 압력(=축력) 센서 기반 고속 프라이밍(100 µL/min, 축력이 Fs − 0.3 N 에 닿으면 종료),
           공급 부족 피드백은 process.py 에서 처리.
2.0 최종 보완: 고속 프라이밍 종료 시점을 감속 거리까지 예측해 앞당긴다(예측 제동). 2.0 초기안(2.0i)은 축력이 문턱에 닿은 뒤 감속하는
           동안 스프링이 더 눌려 저유량에서 0.3–0.4 µL 가 초과 토출되었다. 모두 모델 시뮬레이션이며 실측 아님."""
from __future__ import annotations
import math
import numpy as np

class Motion:
    A = math.pi * 4.7 ** 2 / 4
    dx = .000625
    vmax = 100 / 60 / A
    accel = .20
    def __init__(self, lash=.05, stiffness=100.0, dF=4.0):
        self.lash = lash; self.command = 0.; self.phase = 0.; self.speed = 0.; self.spring = 0.; self.volume = 0.
        self.fs = 16 + .02 * self.A; self.fk = self.fs - dF
        self.stiffness = stiffness
        self.travel_limit = 1000 / self.A
    def tick(self, q, dt, enabled=True):
        if not enabled:
            self.speed = 0.; self.phase = 0.; return 0, 0.
        goal = max(0, min(q / (60 * self.A), self.vmax))
        self.speed += np.clip(goal - self.speed, -self.accel * dt, self.accel * dt)
        self.phase += self.speed * dt / self.dx
        pulses = min(int(self.phase), max(0, math.floor((self.travel_limit - self.command) / self.dx)))
        self.phase -= int(self.phase); travel = pulses * self.dx; self.command += travel
        lost = min(self.lash, travel); self.lash -= lost; self.spring += travel - lost
        actual = 0.
        if self.stiffness * self.spring >= self.fs:
            stroke = self.spring - self.fk / self.stiffness
            actual = stroke * self.A; self.spring -= stroke; self.volume += actual
        return pulses, actual
    @property
    def force(self):
        return self.stiffness * self.spring

def make(version):
    if version == "1.0":
        return Motion(.01, 600.0, 0.5)
    return Motion(.005, 600.0, 0.5)

def run_supply(version, q, t_end=900.0, dt=.02, prime=True):
    """첫 토출 시각, 60 s 창 최대오차(300 s–끝), 누적 체적 트레이스(1 s). version: 1.0 | 2.0i (2.0 초기안: 축력 문턱만) | 2.0 (최종: 예측 제동)"""
    m = make(version); first = None; priming = prime; vol = [0.0]; t = 0.0; i = 0
    while t < t_end - 1e-9:
        if priming:
            if version == "1.0":
                qq = max(q, 25)
            elif version == "2.0i":
                qq = 100.0
                if m.force >= m.fs - 0.3:
                    priming = False
            else:  # 2.0 최종, 예측 제동: 지금 감속을 시작해도 남는 압축량까지 더해 문턱을 판단
                vg = q / (60 * m.A)
                brake = max(0.0, (m.speed ** 2 - vg ** 2) / (2 * m.accel))
                if m.force + m.stiffness * brake >= m.fs - 0.3:
                    priming = False; qq = q
                else:
                    qq = 100.0
        else:
            qq = q
        _, v = m.tick(qq, dt)
        i += 1; t = i * dt
        if v > 0 and first is None:
            first = t
            priming = False
        if i % int(round(1 / dt)) == 0:
            vol.append(m.volume)
    V = np.array(vol)
    n = len(V) - 1
    err = max(abs((V[360:n + 1] - V[300:n - 59]) / q - 1)) * 100 if n >= 400 else None
    return dict(first_s=first, max_60s_err_pct=err, V=V)
