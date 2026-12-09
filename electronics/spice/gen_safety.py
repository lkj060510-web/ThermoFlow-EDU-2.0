"""안전회로 SPICE 검증 (ngspice) — Rev D(중간고사) vs Rev E2.0.
Rev D: 24 V → E-stop(NC) → 감시형 리셋 안전릴레이(PNOZ s4 급, 행동 모델) → K1·K2 직렬 접점 → 부하 버스, EDM 피드백.
Rev E2.0: + 하드와이어 열차단기(85 °C, NC) + 커버 인터록(NC)을 안전 채널에 직렬 추가, 버스 방전 저항 470 Ω.
시나리오(0–20 s): 1 s 리셋 → 2 s 히터 ON → 3–4 s E-stop(3.5–6 s 리셋 유지) → 8–12 s MCU 정지+열폭주(65→95 °C)
→ 13.6 s 리셋(냉각 후) → 14–15 s 커버 열림 → 16 s K2 접점 용착 → 17 s E-stop → 18 s 리셋 시도.
"""
import os, subprocess, numpy as np, csv, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))

def netlist(rev):
    e2 = rev == "E2"
    chain = "VCC CH1" if not e2 else "VCC CHa"
    s = [f"* ThermoFlow-EDU safety circuit Rev {rev}",
         "VCC VCC 0 DC 24",
         # 입력 신호 (0/5 V 논리 → 스위치 제어)
         "VEST est 0 PWL(0 0 3 0 3.001 5 4 5 4.001 0 17 0 17.001 5 17.5 5 17.501 0)",
         "VRST rst 0 PWL(0 0 1 0 1.001 5 1.3 5 1.301 0 3.5 0 3.501 5 6 5 6.001 0 10 0 10.001 5 10.3 5 10.301 0 13.6 0 13.601 5 13.8 5 13.801 0 18 0 18.001 5 18.3 5 18.301 0)",
         "VLID lid 0 PWL(0 0 14 0 14.001 5 15 5 15.001 0)",
         "VTMP tmp 0 PWL(0 65 8 65 12 95 13 95 13.5 70 20 70)",            # 셀/히터 블록 온도 [°C] (V=°C)
         "VGATE gate 0 PWL(0 0 2 0 2.001 5)",                              # MCU 히터 게이트: 2 s 부터 ON, 8 s 이후 MCU 정지로 ON 고착
         "VWELD weld 0 PWL(0 0 16 0 16.001 5)",                             # 16 s K2 접점 용착
         ".model SWN sw(vt=2.5 vh=0.1 ron=0.01 roff=1e9)",
         ".model SWT sw(vt=85 vh=2 ron=0.01 roff=1e9)",
         # E-stop NC: est>2.5 이면 개방 → 제어 반전 사용
         "BESTn estn 0 V = V(est) > 2.5 ? 0 : 5",
         ]
    if e2:
        s += ["SLID VCC CHb lidn 0 SWN", "BLIDn lidn 0 V = V(lid) > 2.5 ? 0 : 5",
              "STC CHb CHc tcn 0 SWN", "BTCn tcn 0 V = V(tmp) > 85 ? 0 : 5",
              "SEST CHc CH1 estn 0 SWN"]
    else:
        s += ["SEST VCC CH1 estn 0 SWN"]
    s += ["RCH CH1 0 10k",
          # EDM: K1·K2 보조 NC 접점 직렬 → 둘 다 복귀(개방 상태)일 때 24 V
          "BEDM edm 0 V = (V(k1)<2.5 && V(k2c)<2.5) ? 24 : 0",
          "BK2C k2c 0 V = (V(k2)>2.5 || V(weld)>2.5) ? 5 : 0",               # K2 실접점 상태(용착 시 닫힘 고정)
          # 감시형 리셋 안전릴레이 (행동 모델, 아날로그 SR 래치 2개)
          #  armed: 채널 정상 & EDM 정상 & 리셋 눌림 → 1 ;  Q 가 켜지거나 채널 개방 시 0
          #  Q    : armed & 리셋 해제(하강 에지) → 1 ;  채널 개방 시 0
          "Carm arm 0 1m IC=0", "Barm 0 arm I = 1*( (V(CH1)>12 && V(edm)>12 && V(rst)>2.5 && V(q)<2.5) ? (5-V(arm)) : ((V(CH1)<12 || V(q)>2.5) ? -V(arm) : 0) )",
          "Cq q 0 1m IC=0", "Bq 0 q I = 1*( (V(arm)>2.5 && V(rst)<2.5 && V(CH1)>12) ? (5-V(q)) : (V(CH1)<12 ? -V(q)*5 : 0) )",
          "Rarm arm 0 1G", "Rq q 0 1G",
          "BK1 k1 0 V = V(q)", "BK2 k2 0 V = V(q)",
          # 주 회로: VCC → K1 → K2 → BUS (부하 버스, 470 µF)
          "SK1 VCC m1 k1 0 SWN", "SK2 m1 BUS k2c 0 SWN",
          "CBUS BUS 0 470u", "RMOT BUS 0 48",
          # 히터: BUS → 히터(19.2 Ω) → MOSFET(게이트 = MCU) → GND
          "RHTR BUS hd 19.2", "SHTR hd 0 gate 0 SWN"]
    if e2:
        s += ["RDIS BUS 0 470"]
    s += [".tran 1m 20 uic", ".control", "run",
          f"wrdata out_rev{rev}.txt V(BUS) V(q) V(CH1) V(edm) V(arm)", ".endc", ".end"]
    return "\n".join(s) + "\n"

rows = []
for rev in ("D", "E2"):
    path = os.path.join(HERE, f"safety_rev{rev}.cir")
    open(path, "w").write(netlist(rev))
    p = subprocess.run(["ngspice", "-b", os.path.basename(path)], capture_output=True, text=True, cwd=HERE)   # 출력 파일을 상대 경로로 쓴다
    open(os.path.join(HERE, f"safety_rev{rev}.log"), "w").write(p.stdout + p.stderr)
    d = np.loadtxt(os.path.join(HERE, f"out_rev{rev}.txt"))
    t, vbus, q = d[:, 0], d[:, 1], d[:, 3]
    def at(tt): return float(np.interp(tt, t, vbus))
    def cut_time(t0, thr=5.0):
        m = (t > t0) & (vbus < thr)
        return round(float(t[m][0] - t0), 4) if m.any() else None
    checks = [
        ("C1 리셋 후 버스 인가 (1.5 s)", at(1.5) > 20),
        ("C2 E-stop 차단: 3 s 후 0.5 s 내 < 5 V", (cut_time(3.0) or 99) < 0.5),
        ("C3 E-stop 해제 순간 리셋 유지 중 재인가 없음 (4.0–5.9 s)", float(vbus[(t > 4.05) & (t < 5.95)].max()) < 5),
        ("C4 MCU 정지+열폭주 시 85 °C 도달 후 1 s 내 차단", (cut_time(10.67) or 99) < 1.0),
        ("C5 커버 열림 시 0.5 s 내 차단", (cut_time(14.0) or 99) < 0.5 if at(13.99) > 20 else None),
        ("C6 K2 용착 후 E-stop·리셋 → 재기동 금지(EDM) 18.5–20 s", float(vbus[(t > 18.5)].max()) < 5),
    ]
    for name, ok in checks:
        rows.append(dict(rev=rev, check=name, result=("N/A" if ok is None else ("PASS" if ok else "FAIL"))))
    rows.append(dict(rev=rev, check="샘플 수", result=len(t)))
    print(rev, [(r["check"][:3], r["result"]) for r in rows if r["rev"] == rev])
with open(os.path.join(ROOT, "validation", "results", "spice_safety_checks.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["rev", "check", "result"]); w.writeheader(); w.writerows(rows)
# 그림
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
fig, ax = plt.subplots(2, 1, figsize=(11, 5.5), sharex=True)
for a, rev in zip(ax, ("D", "E2")):
    d = np.loadtxt(os.path.join(HERE, f"out_rev{rev}.txt"))
    a.plot(d[:, 0], d[:, 1], label="부하 버스 V(BUS)"); a.plot(d[:, 0], d[:, 3] * 4, label="안전릴레이 Q (×4)", alpha=.7)
    for x0, x1, lab in ((3, 4, "E-stop"), (8, 12, "MCU 정지+열폭주"), (14, 15, "커버 열림"), (16, 20, "K2 용착")):
        a.axvspan(x0, x1, alpha=.08, color="r"); a.text(x0 + 0.05, 25.5, lab, fontsize=8)
    a.set(ylabel="V", title=f"Rev {rev} 안전회로 과도해석 (ngspice)", ylim=(-1, 28)); a.grid(alpha=.3); a.legend(loc="center right", fontsize=8)
ax[1].set_xlabel("시간 [s]"); fig.tight_layout(); fig.savefig(os.path.join(ROOT, "validation", "figures", "spice_safety.png"))
