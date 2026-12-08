"""배선도(하네스) 생성: 제어보드 커넥터 ↔ 외부 기기 결선표와 블록 배선도 PDF."""
import os, csv
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
H = [  # (외부기기, 기기단자, 보드 커넥터.핀, 넷, 전선 규격/색, 비고)
 ("24 V SMPS 60 W", "+V", "J1.1", "+24V_IN", "AWG18 적", "퓨즈 F1 경유"), ("24 V SMPS 60 W", "-V", "J1.2", "GND", "AWG18 흑", ""),
 ("비상정지 버튼 (NC×2)", "CH1 11-12", "SW1", "+24V→CH_A", "AWG22 적/백", "패널 → 보드 단자대"), ("비상정지 버튼 (NC×2)", "CH2 21-22", "SW4", "+24V→SAFE_S22", "AWG22 청/백", "2채널 독립"),
 ("커버 인터록 스위치", "NC", "SW2", "CH_A→CH_B", "AWG22 황", "2.0 신규"), ("열차단기 85 °C", "NC", "SW3", "CH_B→SAFE_S12", "AWG22 갈 (내열)", "히터 블록 부착, 2.0 신규"),
 ("리셋 버튼 (NO)", "13-14", "SW5", "EDM_OUT→SAFE_S34", "AWG22 녹", "EDM 직렬"),
 ("필름 히터 19.2 Ω", "리드 1", "H1.1", "BUS", "AWG20 적 (내열)", ""), ("필름 히터 19.2 Ω", "리드 2", "H1.2", "HTR_D", "AWG20 흑 (내열)", "Q1 드레인"),
 ("PT100 #1 (중앙)", "2선", "J5.1-2", "RTD1_P/N", "실드 2C", "MAX31865 ch1"), ("PT100 #2 (가장자리)", "2선", "J5.3-4", "RTD2_P/N", "실드 2C", "2.0 신규"),
 ("NEMA17 스테퍼", "A+ A- B+ B-", "M1.1-4", "MOT_A1/A2/B1/B2", "AWG22 4C", "DRV8825"),
 ("압력센서 0–100 kPa", "V/G/OUT", "J2.1-3", "+5V/GND/P_SENS", "실드 3C", "분압 → P_ADC, 2.0 신규"),
 ("제어함 팬 24 V", "+/-/TACH", "J3.1-3", "BUS/GND/FAN_TACH", "AWG24 3C", "타코 감시"),
 ("전면 패널", "START/LED/MON", "J4.1-4", "START_BTN/GND/STATUS_LED/SAFE_MON", "AWG24 4C", ""),
 ("USB 카메라", "USB3", "PC", "—", "USB3 케이블", "PC 직결 (보드 무관)"), ("MCU 모듈", "USB", "PC", "—", "USB2", "하트비트 0.1 s"),
]
with open(os.path.join(ROOT, "drawings", "TF2-E01_harness_table.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["외부기기", "기기단자", "보드 커넥터/부품", "넷", "전선", "비고"]); w.writerows(H)
fig, ax = plt.subplots(figsize=(16.5, 11.7)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
ax.add_patch(FancyBboxPatch((55, 8), 25, 84, boxstyle="round,pad=0.5", fc="#e8f1fb", ec="#1f4e79", lw=2))
ax.text(67.5, 93.5, "제어보드 Rev E2.0\n(kicad/ThermoFlow2_ControlBoard)", ha="center", va="bottom", fontsize=12, weight="bold")
ax.add_patch(FancyBboxPatch((84, 40), 13, 20, boxstyle="round,pad=0.5", fc="#f2f2f2", ec="k")); ax.text(90.5, 50, "PC\n(가상 장비 UI,\n영상처리)", ha="center", va="center")
devs = []
for d in H:
    if d[0] not in devs: devs.append(d[0])
ys = {d: 90 - i * (82 / max(1, len(devs) - 1)) for i, d in enumerate(devs)}
for d in devs:
    y = ys[d]
    if "USB" in d or d == "MCU 모듈": continue
    ax.add_patch(FancyBboxPatch((2, y - 2.2), 22, 4.4, boxstyle="round,pad=0.3", fc="#fff7e6", ec="#b36b00")); ax.text(13, y, d, ha="center", va="center", fontsize=9)
k = 0
for d, term, conn, net, wire, note in H:
    if conn == "PC":
        ax.annotate("", xy=(84, 50), xytext=(80, 50 + (3 if "카메라" in d else -3)), arrowprops=dict(arrowstyle="-", lw=1.5, color="purple"))
        ax.text(81.5, 52 + (3 if "카메라" in d else -6), f"{d}: {wire}", fontsize=7, color="purple"); continue
    y = ys[d]; yb = 89 - k * 4.8; k += 1
    ax.plot([24.5, 40, 54.5], [y, yb, yb], color="#444", lw=1)
    ax.text(25, y + 0.6 + (0.9 if term.startswith("CH2") or term in ("리드 2", "-V") else 0), f"{term}", fontsize=7, color="#b36b00")
    ax.text(40.5, yb + 0.5, f"{net}  [{wire}]", fontsize=7)
    ax.text(55.5, yb - 0.3, conn, fontsize=8, weight="bold", color="#1f4e79", va="center")
ax.text(1, 3, "TF2-E01 배선도 (하네스) | ThermoFlow-EDU 2.0 | 안전 채널: E-stop CH1 → 커버 인터록 → 열차단기 85 °C → 안전릴레이 S12, E-stop CH2 → S22, 리셋(S34)은 K1·K2 보조 NC(EDM) 직렬 경유", fontsize=9)
fig.savefig(os.path.join(ROOT, "drawings", "TF2-E01_wiring_diagram.pdf")); fig.savefig(os.path.join(ROOT, "validation", "figures", "wiring_diagram.png"), dpi=80)
print("ok")
