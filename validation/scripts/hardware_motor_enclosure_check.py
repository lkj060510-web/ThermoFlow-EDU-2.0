"""하드웨어 보조 검토 2종 (이론 모델, 실측 아님):
(1) 공급 모터 토크–속도: 판매사 곡선이 없어(Codex spec: 'vendor torque-speed curve not identified') 일반 NEMA17 등가회로 '가정' 모델로 여유를 본다.
    가정값: 유지토크 0.40 N·m @1.0 A, 상저항 2.8 Ω, 인덕턴스 4.8 mH, 24 V 쵸퍼, 50 극쌍, 1/16 µstep. 결과는 '가정 모델'로만 표기.
    부하: Codex torque_screen 0.0786 N·m (spec.json) 과 정지마찰 Fs=16+0.02A, 리드 2 mm, 효율 0.3 에서 계산한 값을 함께 본다.
(2) 제어함 열 수지: Codex 열망(enclosure_network.csv, 팬 정상 3종)을 에너지 수지로 재확인하고, Codex 에 없는 '팬 정지' 경우(자연대류만)를 추가.
    목적: FAN_TACH 감시와 정지 지연 요구를 정하는 근거."""
from common import *
import csv, math, json
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]
L = Log("run_hw_checks.log")
spec = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/supply/spec.json")))
A = math.pi * spec["syringe_id_mm"] ** 2 / 4; lead = spec["lead_mm_per_rev"] / 1000; eta = spec["lead_efficiency_assumption"]
Th, I0, R, Lh, V, npp = 0.40, 1.0, 2.8, 4.8e-3, 24.0, 50
Kt = Th / I0
rpm = np.linspace(0.1, 1200, 600); w = rpm * 2 * math.pi / 60; fe = w * npp / (2 * math.pi)
ke = Kt                                     # 역기전력 상수 ≈ 토크 상수 (SI)
Imax = np.clip((V - ke * w) / np.sqrt(R ** 2 + (2 * math.pi * fe * Lh) ** 2), 0, I0)
T_pull = Kt * Imax * 0.707                  # 1/16 µstep 사인 전류의 실효 토크 근사
F_static = 16 + 0.02 * A                    # N (보존 Motion 모델)
T_fric = F_static * lead / (2 * math.pi * eta)
T_req = spec["torque_screen_Nm"]
pts = []
for name, q in (("최저 1 µL/min", 1), ("기준 25 µL/min", 25), ("프라이밍 100 µL/min", 100)):
    v = q / 60 / A                          # mm/s
    r = v / spec["lead_mm_per_rev"] * 60    # rpm
    Tav = float(np.interp(r, rpm, T_pull))
    pts.append(dict(case=name, Q_uLmin=q, plunger_mm_s=round(v, 5), motor_rpm=round(r, 4), microsteps_per_s=round(v / spec["microstep_travel_mm"], 2),
                    T_avail_Nm=round(Tav, 4), T_req_codex_Nm=round(T_req, 4), SF_codex=round(Tav / T_req, 2), T_fric_Nm=round(T_fric, 4), SF_fric=round(Tav / T_fric, 2)))
    L.p(pts[-1])
rpm_limit = float(rpm[np.argmax(T_pull < T_req * 2)]) if (T_pull < T_req * 2).any() else None
L.p(f"SF≥2 유지 최대 속도 ≈ {rpm_limit:.0f} rpm (가정 모델) — 운전 최대 {pts[-1]['motor_rpm']} rpm 의 {rpm_limit / pts[-1]['motor_rpm']:.0f} 배")
write_csv("hw_motor_torque_points.csv", pts)
# ---- 제어함 열 수지
net = list(csv.DictReader(open(os.path.join(ROOT, "data/design_inputs/thermal_structural_supply/thermal/enclosure_network.csv"))))
rho, cp = 1.16, 1007.0
chk = []
for r in net:
    if float(r["recirculation"]) != 0: continue
    Q = float(r["flow_L_s"]) / 1000; P = float(r["load_W"]); Ta = float(r["ambient_C"])
    dT = P / (rho * cp * Q)
    chk.append(dict(ambient_C=Ta, load_W=P, fan_case=r["fan_case"], flow_L_s=round(Q * 1000, 2), exhaust_codex_C=round(float(r["exhaust_C"]), 2),
                    exhaust_energy_balance_C=round(Ta + dT, 2), diff_C=round(Ta + dT - float(r["exhaust_C"]), 2), max_codex_C=round(float(r["max_screening_C"]), 2)))
    L.p(chk[-1])
write_csv("hw_enclosure_energy_check.csv", chk)
# 팬 정지: 외피 자연대류 + 복사 (외피 140×220×100 mm, 바닥 제외), h_nat 5 W/m²K, 복사 ε 0.9 선형화
Aw = 2 * (0.14 * 0.10 + 0.22 * 0.10) + 0.14 * 0.22
fail = []
for Ta in (25, 35):
    for P in (17, 22):
        Tin = Ta
        for _ in range(50):
            hr = 0.9 * 5.67e-8 * 4 * ((Tin + Ta) / 2 + 273.15) ** 3
            Tin = Ta + P / ((5.0 + hr) * Aw)
        C = 2.2e3            # J/K: 강판 1.0 t 외피(≈ 0.9 kg) + 내부 기기 (≈ 1.0 kg 등가) 가정
        tau = C / ((5.0 + hr) * Aw)
        T0 = Ta + 7.0   # 팬 정상 정상상태(최고 ≈ +7 K)에서 팬이 멈춘다고 둠
        t50 = -tau * math.log((Tin - 50) / (Tin - T0)) if Tin > 50 else None
        fail.append(dict(ambient_C=Ta, load_W=P, wall_area_m2=round(Aw, 4), steady_inside_fanfail_C=round(Tin, 1), tau_s=round(tau), t_to_50C_s=round(t50) if t50 else "도달 안 함"))
        L.p("팬 정지", fail[-1])
write_csv("hw_enclosure_fanfail.csv", fail)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
ax[0].plot(rpm, T_pull, label="가용 토크 (가정 NEMA17 등가회로)"); ax[0].axhline(T_req, color="r", ls="--", label=f"Codex 요구 {T_req:.4f} N·m")
ax[0].axhline(T_fric, color="orange", ls=":", label=f"정지마찰 환산 {T_fric:.4f} N·m")
for p in pts: ax[0].plot(p["motor_rpm"], p["T_avail_Nm"], "ko"); ax[0].annotate(p["case"], (p["motor_rpm"], p["T_avail_Nm"]), (p["motor_rpm"] + 40, p["T_avail_Nm"] - 0.03), fontsize=8)
ax[0].set_xlabel("모터 속도 [rpm]"); ax[0].set_ylabel("토크 [N·m]"); ax[0].set_title("공급 모터 토크–속도 (가정 모델, 판매사 곡선 미확인)"); ax[0].legend(fontsize=8); ax[0].set_xscale("symlog", linthresh=1)
cases = [f"{c['fan_case']}\n{c['ambient_C']:.0f}°C {c['load_W']:.0f}W" for c in chk]
ax[1].bar(range(len(chk)), [c["max_codex_C"] for c in chk], color="#4a7", label="팬 정상 (Codex 열망 최고)")
ax[1].bar([len(chk) + i for i in range(len(fail))], [f_["steady_inside_fanfail_C"] for f_ in fail], color="#c44", label="팬 정지 (Claude 추가, 자연대류)")
ax[1].axhline(50, color="k", ls="--", lw=0.8, label="기기 허용 50 °C (가정)")
ax[1].set_xticks(range(len(chk) + len(fail))); ax[1].set_xticklabels(cases + [f"팬정지\n{f_['ambient_C']}°C {f_['load_W']}W" for f_ in fail], fontsize=6)
ax[1].set_ylabel("제어함 내부 최고/평균 [°C]"); ax[1].set_title("제어함 열 수지"); ax[1].legend(fontsize=7)
plt.tight_layout(); plt.savefig(os.path.join(ROOT, "validation", "figures", "hw_motor_enclosure.png"), dpi=130); L.p("done")
