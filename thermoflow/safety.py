"""오류 핸들링 및 안전 제어 상태기계 (Error handling & safety state machine) — SIL 모델.

상태: POWER_ON → SELF_TEST → IDLE → PREHEAT → STABLE → PRIMING → DISPENSING → DONE
      어디서든 고장 → FAULT(래치, 히터·모터 출력 0) → (원인 해소 + 리셋 해제→상승에지 + EDM 정상) → IDLE
      → 새 START 필요 (자동 재기동 금지)
1.0 (baseline, 중간고사 Rev D 이전 로직): 리셋 '레벨' 입력으로 즉시 복귀, 복귀 시 이전 운전상태 재개,
      냉각·통신·모터·센서 단선 감시 없음, 원인 진단 없음.
2.0: 감시형 리셋(해제→상승에지), EDM(외부 접점 감시), 전원 복귀 후 자동 재기동 금지,
      10종 고장 감시 + 우선순위 기반 원인 진단(복합 고장 시 1차 원인 추정).
"""
from __future__ import annotations
from dataclasses import dataclass, field

FAULTS = {
    "ESTOP": ("비상정지 입력", 0),
    "INTERLOCK": ("커버(인터록) 열림", 1),
    "OVERTEMP": ("과열 (셀 > 75 °C 또는 히터 > 110 °C)", 2),
    "SENSOR": ("온도센서 이상 (단선/단락/급변)", 3),
    "COOLING": ("제어함 냉각 이상 (팬 정지·함체 > 50 °C)", 4),
    "MOTOR": ("모터 이상 (스텝 명령 대비 위치 불일치/탈조)", 5),
    "COMM": ("통신 이상 (하트비트 > 0.5 s)", 6),
    "VISION": ("영상 추적 실패 (신뢰도 저하 > 0.2 s)", 7),
    "SUPPLY": ("공급 부족 (저장부 고갈 + 선단 정체)", 8),
    "EDM": ("출력 접점 용착 (EDM 불일치)", 9),
}

@dataclass
class Inputs:
    estop: bool = False
    lid_open: bool = False
    reset: bool = False
    start: bool = False
    power_ok: bool = True
    T_cell: float = 25.0
    T_heater: float = 25.0
    T_sensor_ok: bool = True
    fan_rpm: float = 3000.0
    box_T: float = 35.0
    motor_err_steps: float = 0.0
    heartbeat_age: float = 0.0
    vision_lost_for: float = 0.0
    reservoir_uL: float = 100.0
    front_stalled_for: float = 0.0
    edm_ok: bool = True
    T_set: float = 45.0
    fill_done: bool = False
    primed: bool = False

@dataclass
class SafetyV2:
    name: str = "2.0 supervisor"
    state: str = "POWER_ON"
    latched: list = field(default_factory=list)
    log: list = field(default_factory=list)
    _reset_prev: bool = False
    _reset_released_after_fault: bool = False
    _start_prev: bool = False
    _t_state: float = 0.0
    _stable_since: float | None = None
    diagnose_enabled: bool = True

    def detect(self, u: Inputs):
        f = []
        if u.estop: f.append("ESTOP")
        if u.lid_open and self.state in ("PREHEAT", "STABLE", "PRIMING", "DISPENSING"): f.append("INTERLOCK")
        if u.T_cell > 75 or u.T_heater > 110: f.append("OVERTEMP")
        if not u.T_sensor_ok: f.append("SENSOR")
        if u.fan_rpm < 500 or u.box_T > 50: f.append("COOLING")
        if abs(u.motor_err_steps) > 40: f.append("MOTOR")
        if u.heartbeat_age > 0.5: f.append("COMM")
        if self.state == "DISPENSING" and u.vision_lost_for > 0.2: f.append("VISION")
        if self.state == "DISPENSING" and u.reservoir_uL < 2.0 and u.front_stalled_for > 5.0: f.append("SUPPLY")
        if not u.edm_ok and self.state in ("IDLE", "SELF_TEST", "FAULT"): f.append("EDM")
        return f

    def diagnose(self, faults):
        """복합 고장 시 1차 원인 추정: 인과 규칙 + 우선순위."""
        if not faults:
            return None
        s = set(faults)
        if "COOLING" in s and "OVERTEMP" in s:
            return "COOLING"      # 냉각 이상이 과열을 유발
        if "SENSOR" in s and "OVERTEMP" in s:
            return "SENSOR"       # 센서 이상이 허위 과열을 만들 수 있음
        if "COMM" in s and "VISION" in s:
            return "COMM"         # 통신 두절 시 영상 데이터도 상실
        if "MOTOR" in s and "SUPPLY" in s:
            return "MOTOR"        # 탈조로 공급이 멈춰 공급 부족 발생
        return min(faults, key=lambda k: FAULTS[k][1])

    def outputs(self):
        heater = self.state in ("PREHEAT", "STABLE", "PRIMING", "DISPENSING")
        motor = self.state in ("PRIMING", "DISPENSING")
        return dict(heater_enable=heater, motor_enable=motor, power_relay=self.state not in ("FAULT", "POWER_ON"))

    def _go(self, t, s, why=""):
        self.log.append((round(t, 3), self.state, s, why))
        self.state = s; self._t_state = t

    def step(self, t, u: Inputs):
        if not u.power_ok:
            if self.state != "POWER_ON":
                self._go(t, "POWER_ON", "power loss")
            self.latched = []
            return self.outputs()
        faults = self.detect(u)
        rising_reset = u.reset and not self._reset_prev
        rising_start = u.start and not self._start_prev
        self._reset_prev, self._start_prev = u.reset, u.start
        if faults and self.state != "FAULT":
            self.latched = sorted(set(faults), key=lambda k: FAULTS[k][1])
            root = self.diagnose(faults) if self.diagnose_enabled else None
            self._go(t, "FAULT", f"faults={self.latched} root={root}")
            self._reset_released_after_fault = not u.reset
            return self.outputs()
        st = self.state
        if st == "POWER_ON":
            self._go(t, "SELF_TEST", "power up — 자동 재기동 금지")
        elif st == "SELF_TEST":
            if t - self._t_state >= 0.5 and u.edm_ok and u.T_sensor_ok:
                self._go(t, "IDLE", "self-test pass")
        elif st == "IDLE":
            if rising_start and not u.lid_open:
                self._go(t, "PREHEAT", "START")
        elif st == "PREHEAT":
            if abs(u.T_cell - u.T_set) < 0.3:
                self._stable_since = self._stable_since or t
                if t - self._stable_since > 10:
                    self._go(t, "STABLE", "±0.3 °C 10 s 유지")
            else:
                self._stable_since = None
        elif st == "STABLE":
            self._go(t, "PRIMING", "auto")
        elif st == "PRIMING":
            if u.primed:
                self._go(t, "DISPENSING", "first dispense detected")
        elif st == "DISPENSING":
            if u.fill_done:
                self._go(t, "DONE", "fill complete")
        elif st == "FAULT":
            if not u.reset:
                self._reset_released_after_fault = True
            cleared = not faults and u.edm_ok
            if cleared and rising_reset and self._reset_released_after_fault:
                self.latched = []
                self._go(t, "IDLE", "monitored reset (release→rising edge) — 새 START 필요")
        return self.outputs()

@dataclass
class SafetyV1:
    """중간고사 1.0 동작 재현: 감시 항목 4종(E-stop, 과열, 영상, 커버), 리셋 레벨 입력 시 즉시 이전 상태로 복귀."""
    name: str = "1.0 logic"
    state: str = "IDLE"
    prev_run: str = "IDLE"
    log: list = field(default_factory=list)
    def detect(self, u: Inputs):
        f = []
        if u.estop: f.append("ESTOP")
        if u.T_cell > 75: f.append("OVERTEMP")
        if self.state == "DISPENSING" and u.vision_lost_for > 0.2: f.append("VISION")
        if u.lid_open and self.state != "IDLE": f.append("INTERLOCK")
        return f
    def outputs(self):
        heater = self.state in ("PREHEAT", "STABLE", "PRIMING", "DISPENSING")
        return dict(heater_enable=heater, motor_enable=self.state in ("PRIMING", "DISPENSING"), power_relay=self.state != "FAULT")
    def step(self, t, u: Inputs):
        if not u.power_ok:
            return dict(heater_enable=False, motor_enable=False, power_relay=False)   # 전원 복귀 시 이전 상태 유지 → 자동 재기동
        f = self.detect(u)
        if f and self.state != "FAULT":
            self.prev_run = self.state; self.log.append((t, self.state, "FAULT", f)); self.state = "FAULT"
        elif self.state == "FAULT" and u.reset and not u.estop:
            self.log.append((t, "FAULT", self.prev_run, "reset level")); self.state = self.prev_run
        elif self.state == "IDLE" and u.start:
            self.state = "PREHEAT"
        elif self.state == "PREHEAT" and abs(u.T_cell - u.T_set) < 0.3:
            self.state = "DISPENSING"
        elif self.state == "DISPENSING" and u.fill_done:
            self.state = "DONE"
        return self.outputs()
