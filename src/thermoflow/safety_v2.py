"""F09 안전 감독 SIL: 중간고사 1.0 로직(보존 코드 monitor.py / run.py 의 코드와 우선순위) 대 2.0 감독기.

1.0 에 이미 있던 것 (신규로 세지 않음): E-stop, 워치독, 통신, RTD 단선·범위·불일치, 냉각 유량·센서 단선/단락,
  릴레이 과열, 과열, 출력 불일치, 전원 상실, 프라이밍·공급 타임아웃, 영상 무효, 래치 + 1.5 s 정상 후 리셋 상승에지,
  리셋 유지(held reset) 거부, 자동 재기동 없음.
2.0 신규: (N1) 동시 고장 전부 래치 + 인과 규칙 기반 1차 원인 진단 (1.0 은 첫 코드 하나만 기록)
          (N2) 리셋 고착(> 5 s) 을 별도 고장으로 표시 (1.0 은 조용히 거부)
          (N3) 커버 가드 입력 GP9 (설계 입력 Rev F, 안전 등급 아님, 지락 단락은 검출 불가)
          (N4) 공급 부족 보호정지 (저장부 < V_min + 2 µL 이고 선단 정체 > 5 s)
          (N5) 리셋 후 IDLE 복귀 + 새 START 요구, 고장 이력·원인 로그 저장
          (N6, Rev G) 커버 가드 2채널 역상 입력(GP9 NC, GP10 NO) 불일치 > 0.1 s → GUARD_DISCREPANCY. 채널 지락·단선 검출
모든 결과는 SIL(소프트웨어 모의)이며 하드웨어 안전 인증이 아니다.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace

NOMINAL = dict(power=True, estop=False, watchdog=True, comm_age=0.05, rtd_a=45.0, rtd_b=45.0, rtd_a_open=False,
               cool_flow=5.24, cool_valid=True, cool_short=False, relay_C=29.85, heater_cmd=True, heater_fb=True,
               delivering=True, priming=False, vision_bad=False, guard_open=False, reset=False, start=False,
               edm_ok=True, reservoir_uL=120.0, front_stalled_s=0.0, guard_a_gnd=False, guard_b_gnd=False, guard_a_open_wire=False)

PRIORITY_10 = ["SUPPLY_LOSS", "E_STOP", "WATCHDOG_RESET", "COMMS", "RTD_OPEN", "RTD_RANGE", "RTD_DISAGREE",
               "FLOW_SENSOR_OPEN", "FLOW_SENSOR_SHORT", "COOLING_FLOW_LOW", "RELAY_TEMP_HIGH", "OVERTEMP",
               "OUTPUT_MISMATCH", "PRIME_TIMEOUT", "FEED_TIMEOUT", "VISION_INVALID"]
NEW_20 = ["GUARD_DISCREPANCY", "GUARD_OPEN", "RESET_STUCK", "SUPPLY_SHORTAGE"]

def guard_channels(s):
    """역상 2채널 가드 입력 (논리값 1 = 3.3 V). 닫힘: A(NC)=0, B(NO)=1. 열림: A=1, B=0."""
    a = 1 if s["guard_open"] else 0; b = 0 if s["guard_open"] else 1
    if s.get("guard_a_open_wire"): a = 1
    if s.get("guard_a_gnd"): a = 0
    if s.get("guard_b_gnd"): b = 0
    return a, b

def checks(s, st, new=True):
    """현재 신호에서 성립하는 고장 코드 전부."""
    c = []
    if not s["power"]: c.append("SUPPLY_LOSS")
    if s["estop"]: c.append("E_STOP")
    if not s["watchdog"]: c.append("WATCHDOG_RESET")
    if s["comm_age"] > 0.5: c.append("COMMS")
    if s["rtd_a_open"]: c.append("RTD_OPEN")
    elif not 0 <= s["rtd_a"] <= 90: c.append("RTD_RANGE")
    elif abs(s["rtd_a"] - s["rtd_b"]) > 2: c.append("RTD_DISAGREE")
    if not s["cool_valid"]: c.append("FLOW_SENSOR_OPEN")
    elif s["cool_short"]: c.append("FLOW_SENSOR_SHORT")
    elif s["cool_flow"] < 3.5: c.append("COOLING_FLOW_LOW")
    if s["relay_C"] >= 50: c.append("RELAY_TEMP_HIGH")
    if max(s["rtd_a"] if not s["rtd_a_open"] else 0, s["rtd_b"]) >= 70: c.append("OVERTEMP")
    if s["heater_cmd"] != s["heater_fb"]: c.append("OUTPUT_MISMATCH")
    if st.get("prime_elapsed", 0) >= 4: c.append("PRIME_TIMEOUT")
    if st.get("no_delivery", 0) > 3: c.append("FEED_TIMEOUT")
    if st.get("vision_bad_n", 0) >= 3: c.append("VISION_INVALID")
    if new:
        a, b = guard_channels(s)
        if st.get("guard_mismatch_s", 0) > 0.1: c.append("GUARD_DISCREPANCY")
        elif a == 1 and b == 0 and st["state"] in ("PREHEAT", "PRIME", "DISPENSE"): c.append("GUARD_OPEN")
        if st.get("reset_on", 0) > 5: c.append("RESET_STUCK")
        if st["state"] == "DISPENSE" and s["reservoir_uL"] < 62 and s["front_stalled_s"] > 5:
            c.append("SUPPLY_SHORTAGE")
            if not s["delivering"] and "FEED_TIMEOUT" not in c: c.append("FEED_TIMEOUT")   # 저장부 부족 + 모터 무토출 → 공급 계통 고장이 1차 원인
    return c

CAUSAL = [  # (함께 나타난 코드 집합, 1차 원인) — 앞쪽 규칙 우선
    ({"COOLING_FLOW_LOW", "RELAY_TEMP_HIGH"}, "COOLING_FLOW_LOW"),
    ({"COMMS", "VISION_INVALID"}, "COMMS"),
    ({"WATCHDOG_RESET", "COMMS"}, "WATCHDOG_RESET"),
    ({"FEED_TIMEOUT", "SUPPLY_SHORTAGE"}, "FEED_TIMEOUT"),
    ({"OUTPUT_MISMATCH", "OVERTEMP"}, "OUTPUT_MISMATCH"),
]

def pick_v1(codes):
    """보존 run.py 와 같은 단일 코드 선택: 릴레이 과열 > 냉각 유량 > 나머지 (나중 대입이 이김)."""
    if "RELAY_TEMP_HIGH" in codes: return "RELAY_TEMP_HIGH"
    if "COOLING_FLOW_LOW" in codes: return "COOLING_FLOW_LOW"
    return min(codes, key=(PRIORITY_10 + NEW_20).index)

def root_cause(codes):
    s = set(codes)
    for need, root in CAUSAL:
        if need <= s:
            return root
    order = PRIORITY_10 + NEW_20
    return min(codes, key=order.index) if codes else None

@dataclass
class Supervisor:
    version: str = "2.0"
    state: str = "DISPENSE"
    latched: list = field(default_factory=list)
    root: str | None = None
    t_fault: float | None = None
    good_since: float | None = None
    prev_reset: bool = False
    prev_start: bool = False
    reset_on: float = 0.0
    guard_mismatch_s: float = 0.0
    log: list = field(default_factory=list)
    capture_s: float = 0.5            # 2.0: 첫 검출 후 0.5 s 동안 동시 고장 수집 (영상 무효 판정 0.4 s 포함)

    def go(self, t, s, why):
        self.log.append((round(t, 2), self.state, s, why)); self.state = s

    def step(self, t, dt, s, aux):
        new = self.version == "2.0"
        self.reset_on = self.reset_on + dt if s["reset"] else 0.0
        a, b = guard_channels(s)
        self.guard_mismatch_s = self.guard_mismatch_s + dt if a == b else 0.0
        st = dict(aux, state=self.state, reset_on=self.reset_on, guard_mismatch_s=self.guard_mismatch_s)
        codes = checks(s, st, new)
        rise_r = s["reset"] and not self.prev_reset; rise_s = s["start"] and not self.prev_start
        self.prev_reset, self.prev_start = s["reset"], s["start"]
        if not s["power"] and self.state != "POWER_OFF":
            if not self.latched:
                self.latched = ["SUPPLY_LOSS"]; self.root = "SUPPLY_LOSS"; self.t_fault = t
            self.go(t, "POWER_OFF", "power loss: outputs off"); return
        if self.state == "POWER_OFF":
            if s["power"]:
                self.go(t, "FAULT", "power restored: latched, no auto restart")
            return
        if self.state not in ("FAULT",) and codes:
            self.latched = list(codes) if new else [codes[0] if not new else None]
            if not new:
                self.latched = [pick_v1(codes)]
            self.root = root_cause(self.latched) if new else self.latched[0]
            self.t_fault = t; self.good_since = None
            self.go(t, "FAULT", f"codes={self.latched}"); return
        if self.state == "FAULT":
            if new and t - self.t_fault <= self.capture_s:
                for c in codes:
                    if c not in self.latched: self.latched.append(c)
                self.root = root_cause(self.latched)
            active = [c for c in codes if c != "RESET_STUCK"]
            if active:
                self.good_since = None
            elif self.good_since is None:
                self.good_since = t
            if "RESET_STUCK" in codes and new and "RESET_STUCK" not in self.latched:
                self.latched.append("RESET_STUCK"); self.log.append((round(t, 2), "FAULT", "FAULT", "RESET_STUCK flagged"))
            if rise_r and self.good_since is not None and t - self.good_since >= 1.5 and s["edm_ok"]:
                self.go(t, "IDLE", "monitored reset: new START required")
            return
        if self.state == "IDLE" and rise_s and not codes:
            self.go(t, "PREHEAT", "START")

    @property
    def outputs_on(self):
        return self.state in ("PREHEAT", "PRIME", "DISPENSE")
