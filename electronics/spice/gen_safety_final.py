"""최종 개선 제어회로(KiCad 개정 G) 안전 경로 SPICE 과도해석 (ngspice, 행동 모델).
회로 구조는 electronics/kicad/ThermoFlow2_RevG 넷리스트와 net_roles_revG.csv 를 따른다.
  채널 1: E-stop 접점 1 → PS1(냉각 유량 허가) → 안전릴레이 K3 S12
  채널 2: E-stop 접점 2 → KT1(PT100 온도 제한기, 85 °C 개방) → K3 S22
  K3 출력 14·24 → K1·K2 코일, K1·K2 주접점 직렬 → P24_SAFE → 히터(F3)·모터(F4)
  리셋 루프: S3 → K1·K2 미러접점 직렬 → K3 S34 (접점 용착 시 리셋 거부)
  팬: P24_ALWAYS → F5 → 팬 (차단 중에도 유지)
  가드: Pico GP9/GP10 2채널 감시 → 펌웨어가 히터 PWM·모터 enable 해제 (하드와이어 차단 아님)
이 모델은 부품 행동 모델이며 실제 부품 데이터시트 모델이나 인증 시험을 대신하지 않는다."""
import os, subprocess, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))

def pwl(*pts):
    return "PWL(" + " ".join(f"{a} {b}" for a, b in pts) + ")"

def step_pulses(spans, hi=5):
    pts = [(0, 0)]
    for a, b in spans: pts += [(a, 0), (a + 0.001, hi), (b, hi), (b + 0.001, 0)]
    return pwl(*pts)

NET = "\n".join([
    "* ThermoFlow-EDU 2.0 final safety circuit (KiCad rev G) behavioural model",
    "VCC VCC 0 DC 24",
    "VES1 es1 0 " + step_pulses([(3, 4), (21, 21.5)]),            # E-stop 채널 1 개방 신호
    "VES2 es2 0 " + step_pulses([(3, 4), (18, 18.5), (21, 21.5)]), # 채널 2 (18 s: 채널 2 단독 개방)
    "VRST rst 0 " + step_pulses([(1, 1.3), (3.5, 6), (6.5, 6.8), (13.6, 13.8), (15.6, 15.8), (19, 19.3), (22, 22.3)]),
    "VFLOW flow 0 " + step_pulses([(14, 15)]),                      # 냉각 유량 상실 (PS1 개방)
    "VTMP tmp 0 PWL(0 65 8 65 12 95 13 95 13.5 70 24 70)",        # 셀 블록 온도 [°C]
    "VGRD grd 0 " + step_pulses([(16.5, 17)]),                      # 가드 열림
    "VMCU mcu 0 PWL(0 0 2 0 2.001 5)",                              # MCU 히터 명령 (8–12 s 정지 시 ON 고착)
    "VWELD weld 0 " + step_pulses([(20, 24)]),                      # K2 주접점 용착
    ".model SWN sw(vt=2.5 vh=0.1 ron=0.01 roff=1e9)",
    # 채널 1: E-stop 1 → PS1
    "BE1 e1c 0 V = V(es1) > 2.5 ? 0 : 5", "BPS ps 0 V = V(flow) > 2.5 ? 0 : 5",
    "SE1 VCC c1a e1c 0 SWN", "SPS c1a CH1 ps 0 SWN", "RC1 CH1 0 10k",
    # 채널 2: E-stop 2 → KT1 (85 °C 개방, 2 °C 히스테리시스는 생략)
    "BE2 e2c 0 V = V(es2) > 2.5 ? 0 : 5", "BKT kt 0 V = V(tmp) > 85 ? 0 : 5",
    "SE2 VCC c2a e2c 0 SWN", "SKT c2a CH2 kt 0 SWN", "RC2 CH2 0 10k",
    # 리셋 루프: K1·K2 미러접점은 주접점이 열려 있을 때만 닫힘 (용착 시 열린 채 고정)
    "BFB fb 0 V = (V(k1)<2.5 && V(k2c)<2.5) ? 24 : 0",
    "BK2C k2c 0 V = (V(k2)>2.5 || V(weld)>2.5) ? 5 : 0",
    # K3 감시형 리셋 안전릴레이: 두 채널 정상 + 리셋 루프 정상 + 리셋 버튼 하강 에지에서 출력
    "Carm arm 0 1m IC=0", "Barm 0 arm I = 1*( (V(CH1)>12 && V(CH2)>12 && V(fb)>12 && V(rst)>2.5 && V(q)<2.5) ? (5-V(arm)) : ((V(CH1)<12 || V(CH2)<12 || V(q)>2.5) ? -V(arm) : 0) )",
    "Cq q 0 1m IC=0", "Bq 0 q I = 1*( (V(arm)>2.5 && V(rst)<2.5 && V(CH1)>12 && V(CH2)>12) ? (5-V(q)) : ((V(CH1)<12 || V(CH2)<12) ? -V(q)*5 : 0) )",
    "Rarm arm 0 1G", "Rq q 0 1G",
    "BK1 k1 0 V = V(q)", "BK2 k2 0 V = V(q)",
    # 주 회로와 팬 레일
    "SK1 VCC m1 k1 0 SWN", "SK2 m1 SAFE k2c 0 SWN", "CSAFE SAFE 0 470u", "RDIS SAFE 0 470", "RMOT SAFE 0 48",
    "RFAN VCC FAN 0.1", "RFANL FAN 0 96",
    # 가드 감시 (펌웨어 0.1 s 판정 지연) → 히터 게이트 해제
    "Cgd gd 0 1m IC=0", "Bgd 0 gd I = 0.01*((V(grd)>2.5 ? 5 : 0) - V(gd))",
    "BGATE gate 0 V = (V(mcu)>2.5 && V(gd)<2.5) ? 5 : 0",
    "RHTR SAFE hd 19.2", "SHTR hd 0 gate 0 SWN",
    ".tran 1m 24 uic", ".control", "run",
    "wrdata out_revG.txt V(SAFE) V(q) V(CH1) V(CH2) V(FAN) V(hd) V(gate)", ".endc", ".end"]) + "\n"

path = os.path.join(HERE, "safety_revG.cir"); open(path, "w").write(NET)
p = subprocess.run(["ngspice", "-b", os.path.basename(path)], capture_output=True, text=True, cwd=HERE)
open(os.path.join(HERE, "safety_revG.log"), "w").write(p.stdout + p.stderr)
d = np.loadtxt(os.path.join(HERE, "out_revG.txt"))
t, vs, fan = d[:, 0], d[:, 1], d[:, 9]
ih = (d[:, 1] - d[:, 11]) / 19.2
def at(x, y=vs): return float(np.interp(x, t, y))
def cut(t0, thr=5.0):
    m = (t > t0) & (vs < thr); return float(t[m][0] - t0) if m.any() else 99
t85 = 8 + (85 - 65) / 30 * 4
checks = [
    ("G1 리셋 후 안전 레일 인가", at(1.5) > 20),
    ("G2 비상정지(2채널) 0.5 s 내 차단", cut(3.0) < 0.5),
    ("G3 비상정지 해제 중 리셋을 누르고 있어도 재인가 없음 (4.0–5.9 s)", float(vs[(t > 4.05) & (t < 5.95)].max()) < 5),
    ("G4 감시형 리셋 후 재인가", at(7.5) > 20),
    ("G5 MCU 정지·열폭주: 85 °C 도달 후 1 s 내 온도 제한기 차단", cut(t85) < 1.0),
    ("G6 냉각 유량 상실: 0.5 s 내 차단", at(13.99) > 20 and cut(14.0) < 0.5),
    ("G7 차단 중 팬 레일 유지 (전 구간 ≥ 23 V)", float(fan.min()) > 23),
    ("G8 가드 열림: 펌웨어가 0.2 s 내 히터 전류 차단 (안전 레일은 유지)", float(np.abs(ih[(t > 16.7) & (t < 17.0)]).max()) < 0.01 and at(16.8) > 20),
    ("G9 채널 2 단독 개방(교차 고장 모사)에도 차단", cut(18.0) < 0.5),
    ("G10 K2 용착 후 비상정지·리셋 → 재기동 거부", float(vs[t > 22.5].max()) < 5),
]
rows = [dict(rev="G", check=n, result="PASS" if ok else "FAIL") for n, ok in checks] + [dict(rev="G", check="샘플 수", result=len(t))]
for r in rows: print(r["check"], r["result"])
fn = os.path.join(ROOT, "validation", "results", "spice_safety_final_checks.csv")
with open(fn, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["rev", "check", "result"]); w.writeheader(); w.writerows(rows)
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["NanumBarunGothic", "NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
fig, ax = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True, gridspec_kw=dict(height_ratios=[2, 1]))
ax[0].plot(t, vs, lw=1.6, label="안전 레일 P24_SAFE [V]"); ax[0].plot(t, fan, lw=1.2, ls="--", label="팬 레일 P24_FAN [V]")
ax[1].plot(t, ih, color="#c0392b", lw=1.4, label="히터 전류 [A]")
for x0, x1, lab in ((3, 4, "비상정지"), (8, 13.5, "MCU 정지·과열"), (14, 15, "냉각 유량 상실"), (16.5, 17, "가드"), (18, 18.5, "채널2"), (20, 24, "K2 용착")):
    for a in ax: a.axvspan(x0, x1, alpha=.08, color="r")
    ax[0].text(x0 + .05, 26.2, lab, fontsize=8)
ax[0].set(ylabel="전압 [V]", ylim=(-1, 29)); ax[1].set(ylabel="전류 [A]", xlabel="시간 [s]")
for a in ax: a.grid(alpha=.3); a.legend(loc="center right", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "validation", "figures", "spice_safety_final.png"), dpi=200)
