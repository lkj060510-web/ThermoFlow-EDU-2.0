"""배선도(하네스) 생성: 제어보드 커넥터 ↔ 외부 기기 결선표와 블록 배선도 PDF."""
import os, csv
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
H = [  # (외부기기, 기기단자, 보드 커넥터.핀, 넷, 전선 규격/색, 비고) — Rev G 넷리스트(io_map_rev_g.json) 기준
 ("24 V SMPS 60 W", "+V", "J1.1", "VIN", "AWG18 적", "F1 2 A 경유"), ("24 V SMPS 60 W", "-V", "J1.2", "GND", "AWG18 흑", ""),
 ("비상정지 버튼 (2×NC)", "CH1 11-12", "S1.11/12", "CH1_TEST→E1", "AWG22 적/백", "안전릴레이 S11 시험 펄스"),
 ("비상정지 버튼 (2×NC)", "CH2 21-22", "S1.21/22", "CH2_TEST→E2", "AWG22 청/백", "2채널 독립"),
 ("유량 허가 압력 스위치 (NC)", "1-2", "PS1.2/3", "E1→CH1_OK", "AWG22 황", "CH1 허가 → S12"),
 ("온도 리미터 PT100 (85 °C)", "A/B+/B-", "J7.1-3", "TA/TB1/TB2", "실드 3C (내열)", "KT1 → CH2 허가 → S22"),
 ("리셋 버튼 (NO)", "1-2", "S3.1/2", "CH1_OK→RESET_NC1", "AWG22 녹", "K1·K2 미러접점(EDM) 직렬 → S34"),
 ("가드 스위치 (1NC+1NO)", "NC 채널 A", "J8.1-2", "GUARD_LOOP/GND", "AWG22 회", "GP9 (닫힘 0 V)"),
 ("가드 스위치 (1NC+1NO)", "NO 채널 B", "J8.3-4", "GUARD2_LOOP/GND", "AWG22 회/백", "GP10 (닫힘 3.3 V), Rev G 추가"),
 ("필름 히터 24 V", "리드 1/2", "H1.1/2", "HEAT_24/HEATER_RETURN", "AWG20 적/흑 (내열)", "F3 3 A, U4 MOSFET"),
 ("PT100 #0 (중앙)", "4선", "J3.1-4", "AF+/AR+/AR-/AF-", "실드 4C", "MAX31865 U6"),
 ("PT100 #1 (가장자리)", "4선", "J4.1-4", "BF+/BR+/BR-/BF-", "실드 4C", "MAX31865 U7"),
 ("NEMA17 스테퍼", "A1 A2 B1 B2", "J2.1-4", "A1/A2/B1/B2", "AWG22 4C", "DRV8825 U5"),
 ("제어함 팬 24 V", "+/-/TACH", "J6.1-3", "P24_FAN/GND/FAN_TACH", "AWG24 3C", "차단 중에도 동작"),
 ("USB 카메라", "USB3", "PC", "—", "USB3 케이블", "PC 직결 (보드 무관)"), ("제어보드 Pico", "USB", "PC", "—", "USB2", "하트비트 0.1 s"),
]
with open(os.path.join(ROOT, "drawings", "TF2-E01_harness_table.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["외부기기", "기기단자", "보드 커넥터/부품", "넷", "전선", "비고"]); w.writerows(H)
fig, ax = plt.subplots(figsize=(16.5, 11.7)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
ax.add_patch(FancyBboxPatch((55, 8), 25, 84, boxstyle="round,pad=0.5", fc="#e8f1fb", ec="#1f4e79", lw=2))
ax.text(67.5, 93.5, "제어보드 Rev G\n(electronics/kicad/ThermoFlow2_RevG)", ha="center", va="bottom", fontsize=12, weight="bold")
ax.add_patch(FancyBboxPatch((84, 40), 13, 20, boxstyle="round,pad=0.5", fc="#f2f2f2", ec="k")); ax.text(90.5, 50, "PC\n(가상 장비 UI,\n영상처리)", ha="center", va="center")
devs = []
for d in H:
    if d[0] not in devs: devs.append(d[0])
ys = {d: 90 - i * (82 / max(1, len(devs) - 1)) for i, d in enumerate(devs)}
for d in devs:
    y = ys[d]
    if "USB" in d or d == "제어보드 Pico": continue
    ax.add_patch(FancyBboxPatch((2, y - 2.2), 22, 4.4, boxstyle="round,pad=0.3", fc="#fff7e6", ec="#b36b00")); ax.text(13, y, d, ha="center", va="center", fontsize=9)
k = 0
for d, term, conn, net, wire, note in H:
    if conn == "PC":
        ax.annotate("", xy=(84, 50), xytext=(80, 50 + (3 if "카메라" in d else -3)), arrowprops=dict(arrowstyle="-", lw=1.5, color="purple"))
        ax.text(81.5, 52 + (3 if "카메라" in d else -6), f"{d}: {wire}", fontsize=7, color="purple"); continue
    y = ys[d]; yb = 89 - k * 4.8; k += 1
    ax.plot([24.5, 40, 54.5], [y, yb, yb], color="#444", lw=1)
    ax.text(25, y + 0.6 + (0.9 if term.startswith("CH2") or term in ("NO 채널 B", "-V") else 0), f"{term}", fontsize=7, color="#b36b00")
    ax.text(40.5, yb + 0.5, f"{net}  [{wire}]", fontsize=7)
    ax.text(55.5, yb - 0.3, conn, fontsize=8, weight="bold", color="#1f4e79", va="center")
ax.text(1, 3, "TF2-E01 배선도 (하네스) | ThermoFlow-EDU 2.0 Rev G | 안전 채널: E-stop CH1 → 유량 허가 스위치 → S12, E-stop CH2 → 온도 리미터 85 °C → S22, 리셋(S34)은 K1·K2 미러접점(EDM) 직렬 | 가드: 2채널 역상 (GP9 NC, GP10 NO)", fontsize=9)
fig.savefig(os.path.join(ROOT, "drawings", "TF2-E01_wiring_diagram.pdf")); fig.savefig(os.path.join(ROOT, "validation", "figures", "wiring_diagram.png"), dpi=80)
print("ok")
