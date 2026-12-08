"""ThermoFlow-EDU 2.0 발표 자료 (16:9, 발표자 노트 포함). 수치는 validation/results 의 결과 파일에서 읽는다.
실행: python presentation/make_presentation.py  →  presentation/ThermoFlow2_Presentation.pptx (+ PDF 는 LibreOffice 로 변환)"""
import csv, json, os, subprocess
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = lambda n: os.path.join(ROOT, "validation", "results", n)
IMG = lambda n: os.path.join(ROOT, "docs", "report", "final", "img", n)
FIG = lambda n: os.path.join(ROOT, "validation", "figures", n)
REN = lambda n: os.path.join(ROOT, "cad", "assembly", "render", n)
FONT = "Malgun Gothic"
NAVY = RGBColor(0x1D, 0x35, 0x57); TEAL = RGBColor(0x2A, 0x8A, 0x8A); GREY = RGBColor(0x55, 0x5F, 0x6B); WHITE = RGBColor(255, 255, 255)


def rd(n):
    return list(csv.DictReader(open(RES(n), encoding="utf-8-sig")))


T = {(r["controller"], r["scenario"]): r for r in rd("control_midterm_temperature.csv")}
S = {(r["version"], int(r["q_uL_min"])): r for r in rd("control_midterm_supply.csv")}
SAF = {r["version"]: r for r in rd("safety_v2_summary.csv")}
INT = rd("integrated_24_summary_common.csv")
FL9 = rd("flow_9cells.csv")
VIS = {r["cond"]: r for r in rd("vision2_tracking_summary.csv") if r["split"] == "valid_new"}
MU = [r for r in rd("mu_calibration.csv") if r["step"] == "prediction"]
OPT = json.load(open(RES("opt_bump_best.json"), encoding="utf-8"))
REC = json.load(open(RES("recommend_result.json"), encoding="utf-8"))
ABL = rd("integrated_ablation_summary.csv")

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BL = prs.slide_layouts[6]
N = [0]


def text(s, x, y, w, h, lines, size=18, bold=False, color=RGBColor(0x17, 0x1A, 0x1F), bullet=False, align=None):
    tf = s.shapes.add_textbox(x, y, w, h).text_frame; tf.word_wrap = True
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = ("• " if bullet and ln else "") + ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.name = FONT; r.font.color.rgb = color
        p.space_after = Pt(8)
        if align: p.alignment = align
    return tf


def slide(title, section="", notes=""):
    s = prs.slides.add_slide(BL); N[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, Inches(0.9)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    text(s, Inches(0.45), Inches(0.14), Inches(10.8), Inches(0.7), [title], 26, True, WHITE)
    if section: text(s, Inches(10.0), Inches(0.26), Inches(3.1), Inches(0.5), [section], 12, False, RGBColor(0xBF, 0xD7, 0xE5), align=PP_ALIGN.RIGHT)
    text(s, Inches(12.3), Inches(7.05), Inches(0.9), Inches(0.35), [str(N[0])], 11, False, GREY, align=PP_ALIGN.RIGHT)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s


def pic(s, path, x, y, w, h):
    im = Image.open(path); r = min(w / im.width, h / im.height); pw, ph = int(im.width * r), int(im.height * r)
    s.shapes.add_picture(path, x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)


def table(s, rows, x, y, w, colw=None, size=14, rowh=0.42):
    t = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(rowh) * len(rows)).table
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for p in c.text_frame.paragraphs:
                for r in p.runs: r.font.size = Pt(size); r.font.name = FONT; r.font.bold = (i == 0)
    if colw:
        for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)
    return t


def two(title, img, bullets, section="", notes="", size=17):
    s = slide(title, section, notes); pic(s, img, Inches(0.3), Inches(1.15), Inches(8.2), Inches(6.0))
    text(s, Inches(8.7), Inches(1.3), Inches(4.4), Inches(5.8), bullets, size, bullet=True); return s


def full(title, img, section="", notes="", caption=None):
    s = slide(title, section, notes); pic(s, img, Inches(0.3), Inches(1.1), Inches(12.7), Inches(5.6 if caption else 6.1))
    if caption: text(s, Inches(0.5), Inches(6.8), Inches(12.0), Inches(0.5), [caption], 14, color=GREY)
    return s


f2 = lambda v: f"{float(v):.2f}"
t10, t20 = T[("1.0", "nominal")], T[("2.0", "nominal")]
cA = next(r for r in INT if r["mode"].startswith("A")); cC = next(r for r in INT if r["mode"].startswith("C ") or r["mode"] == "C 2.0" or r["mode"].startswith("C 2.0"))

# 1 표지
s = prs.slides.add_slide(BL); N[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, Inches(0.8), Inches(1.8), Inches(11.5), Inches(1.2), ["ThermoFlow-EDU 2.0"], 50, True, WHITE)
text(s, Inches(0.8), Inches(3.0), Inches(11.5), Inches(1.6), ["Temperature-Dependent Capillary Underfill Training System", "온도 의존형 언더필 유동 예측 · 영상 기반 공정 최적화 교육 장비"], 24, False, RGBColor(0xD5, 0xE4, 0xF0))
text(s, Inches(0.8), Inches(5.4), Inches(11.5), Inches(1.0), ["20251253 이경진  ·  2026. 12."], 18, False, RGBColor(0xBF, 0xD7, 0xE5))
s.notes_slide.notes_text_frame.text = "ThermoFlow-EDU 2.0 발표를 시작합니다. 반도체 패키징의 모세관 언더필 공정을 학생이 직접 예측하고 관찰하는 교육용 장비를, 선행 개발 모델 1.0 에서 2.0 으로 고도화한 결과를 소개합니다."

slide("Contents", "", "발표 순서입니다. 배경과 선행 모델 분석, 요구사항, 하드웨어, 제어·모델, 가상 실험실, 검증, 설계 반복, 결론 순서로 진행합니다.")
text(prs.slides[-1], Inches(0.8), Inches(1.3), Inches(6), Inches(5.8), ["1. Introduction and Background", "2. Existing System Analysis", "3. Requirements and Architecture", "4. Hardware Design", "5. Process Modeling and Control", "6. Virtual Laboratory", "7. Simulation and Verification"], 20)
text(prs.slides[-1], Inches(6.9), Inches(1.3), Inches(6), Inches(5.8), ["8. Performance Validation", "9. Engineering Design Iteration", "10. Comparative Analysis", "11. Software and Version Management", "12. Deliverables", "13. Conclusion and Future Work"], 20)

s = slide("Executive Summary", "요약", "핵심 결과를 한 장으로 정리했습니다. 모든 수치는 1.0 과 2.0 을 같은 모델, 같은 조건에서 시뮬레이션한 값입니다.")
table(s, [["영역", "지표", "1.0", "2.0"],
          ["온도 제어", "45→65 °C 정착", f"{t10['settle_s']} s", f"{t20['settle_s']} s"],
          ["온도 제어", "열손실 외란 최대 편차", f"{float(T[('1.0','loss')]['loss_max_dev_C']):.2f} °C", f"{float(T[('2.0','loss')]['loss_max_dev_C']):.2f} °C"],
          ["정밀 공급", "첫 토출 (25 µL/min)", f"{S[('1.0',25)]['first_delivery_s']} s", f"{float(S[('2.0',25)]['first_delivery_s']):.2f} s"],
          ["정밀 공급", "누적 토출 오차 (1 µL/min)", f"{float(S[('1.0',1)]['over_delivery_pct']):+.2f} %", f"{float(S[('2.0',1)]['over_delivery_pct']):+.2f} %"],
          ["공정", "24조건 충전 완료", cA["completed"], cC["completed"]],
          ["공정", "평균 사이클 (공통 18조건)", f"{cA['mean_cycle_common_s']} s", f"{cC['mean_cycle_common_s']} s"],
          ["영상", "정상 조명 출력 / 오차", f"{float(VIS['nominal']['v1_output_pct']):.1f} % / {float(VIS['nominal']['v1_MAE_mm']):.3f} mm", f"{float(VIS['nominal']['v2_output_pct']):.1f} % / {float(VIS['nominal']['v2_MAE_mm']):.3f} mm"],
          ["안전", "42개 고장 감지 / 복합 근본 원인", f"{20 + int(SAF['1.0']['new_detected'].split('/')[0]) + 8}/42 · {SAF['1.0']['composite_root_ok']}", f"{20 + int(SAF['2.0']['new_detected'].split('/')[0]) + 8}/42 · {SAF['2.0']['composite_root_ok']}"]],
      Inches(0.6), Inches(1.3), Inches(12.1), [2.2, 4.3, 2.8, 2.8], 15)
text(s, Inches(0.6), Inches(6.6), Inches(12), Inches(0.5), ["시뮬레이션 결과 · 실물 제작·실측·안전 인증은 하지 않음"], 13, color=GREY)

two("Capillary Underfill", IMG("f_cuf_cell.png"), ["플립칩의 칩–기판 틈을 수지로 채워 접합부 응력을 줄인다", "모세관 압력 ∝ 1/h, 점성 저항 ∝ 1/h³ → 충전 시간 ∝ μ/h", "온도 ↑ → 점도 ↓ → 충전 ↑", "범프가 선단을 갈라 보이드 발생"], "1 Background",
    "언더필은 칩과 기판 사이 틈을 수지로 채우는 공정입니다. 간극이 좁을수록 모세관 압력은 커지지만 저항이 더 크게 늘어 충전은 느려집니다. 온도가 오르면 점도가 줄어 빨라지고, 범프는 선단을 갈라 보이드를 만듭니다.")
two("ThermoFlow-EDU Concept", REN("assembly_iso.png"), ["투명 석영 상판 + 범프 기판 모사 셀 (100/200/300 µm)", "히터로 점도 조절, 상부 카메라로 선단·보이드 관찰", "시린지는 개방 저장부만 보충 — 구동력은 모세관력뿐", "학생: 예측 → 실험 → 비교"], "1 Background",
    "장비는 모사 셀, 히터, 상부 카메라, 개방 저장부로 구성됩니다. 시린지는 저장부만 채우고 셀에 압력을 걸지 않습니다. 학생은 결과를 먼저 예측하고 실험해 비교합니다.")
full("Digital-Twin Development", IMG("f_overview.png"), "1 Background", "실물 장비를 먼저 만들기 전에, 같은 치수의 CAD 와 물리 모델로 가상 장비를 만들어 설계와 운전 조건을 검증했습니다. 보정된 모델이 다시 설계와 조건 선택에 쓰입니다.")

s = slide("ThermoFlow-EDU 1.0: Baseline", "2 Existing System", "선행 개발 모델 1.0 을 같은 모델로 다시 계산해 결과를 재현한 뒤, 이것을 비교 기준으로 삼았습니다. 마이크로스텝, 축강성, 백래시, 조건부 적분 안티와인드업은 1.0 에 이미 있었습니다.")
table(s, [["영역", "1.0 (재계산 기준)"], ["온도 제어", "PI Kp 2.2 / Ki 0.018, 정착 114 s, 오버슈트 0.118 °C"], ["공급", "1/16 µstep, 600 N/mm, 백래시 0.01 mm, 첫 토출 1.62 s"], ["유동", "1D Washburn: 25.08 / 12.54 / 8.36 s (0.24 % 이내 재현)"], ["통합", "24조건 중 18 완료, 6 미완료 (1 µL/min, 65 µL)"], ["영상", "고정 임계값, 정상 출력 약 50 %"], ["회로", "46 넷, 가드 단일 채널"]], Inches(0.6), Inches(1.4), Inches(12.1), [2.6, 9.5], 16)
s = slide("Identified Limitations", "2 Existing System", "1.0 의 한계를 아홉 가지로 정리했고, 각각에 대응하는 2.0 의 개선 방향을 정했습니다.")
table(s, [["#", "한계", "2.0 개선 방향"], ["P1–P2", "정착 114 s, 외란 1.21 °C, 열 특성 ±20 % 에 92–149 s", "모델추종 2자유도 PI + 동일 필터"], ["P3", "첫 토출 1.62 s", "예압 너트 + 축력 프라이밍 + 예측 제동"], ["P4", "24조건 중 6개 미완료", "공급–유동 결합, 공급 부족 피드백"], ["P5", "1D 평판 — 보이드 계산 불가", "2D Hele-Shaw 솔버"], ["P6", "영상 출력 50 %, 저대비 0 %", "Vision 2.0"], ["P7", "연쇄 고장 시 마지막 코드만", "근본 원인 판정, 2채널 가드"], ["P8–P9", "고정 시나리오, 부품 단위 CAD 부족", "3D 가상 실험실, 120부품 CAD, 도면 24장"]], Inches(0.5), Inches(1.3), Inches(12.3), [1.2, 5.6, 5.5], 15)
s = slide("Requirements and KPIs", "3 Requirements", "기능 요구사항 12개와 정량 목표 12개를 정했습니다. 1.0 보다 좋아야 하는 항목은 1.0 재계산값을 기준으로 삼았습니다.")
text(s, Inches(0.5), Inches(1.2), Inches(6.2), Inches(6), ["F01 CAD·회로 재설계", "F02 범프 셀 9종 + 최적 셀", "F03 열·공급·구조 검토", "F04 정밀 제어", "F05 영상 선단 추적", "F06 보이드 분류·모델 보정", "F07 범프 배열 최적화", "F08 공정 조건 추천", "F09 안전 감시기", "F10 3D UI", "F11 통합 시뮬레이터", "F12 학생 실험"], 15)
text(s, Inches(6.8), Inches(1.2), Inches(6.2), Inches(6), ["K1 정착 < 114 s", "K2 오버슈트 ≤ 0.2 °C", "K3 외란 편차 < 1.21 °C", "K4 첫 토출 < 1.62 s", "K5 1 µL/min 60 s 오차 ≤ 2 %", "K6 24조건 완료 24/24", "K7 선단 오차 ≤ 0.2 mm", "K8 영상 ≥ 10 fps", "K9 보정 후 예측 오차 ≤ 10 %", "K10 65 °C 간극 변화 ≤ 1 µm", "K11 간섭 0 / 정비 동선 전부", "K12 보이드 ≤ 3 %"], 15)
full("System Architecture", IMG("f_arch.png"), "3 Architecture", "제어보드는 Pico 로 센서와 구동기를 다루고, PC 가 영상 처리와 UI 를 맡습니다. 비상정지와 과열 차단은 소프트웨어와 독립된 하드와이어 회로입니다.")

two("CAD: 120 Parts", REN("detail_supply.png"), ["1.0: FreeCAD 객체 95개 → 2.0: 부품별 STEP 솔리드 120개", "r1 간섭 8건 → r2 비의도 간섭 0건", "정비 동선 6/6 통과", "부품 ID = BOM part_id = 도면 번호"], "4 Hardware", "CAD 를 부품 단위로 다시 만들고 모든 부품 쌍의 간섭과 정비 동선을 검사했습니다. 첫 조립의 간섭 8건을 배치 수정으로 0건으로 만들었습니다.")
full("Manufacturing Drawings", IMG("TF2-D00_general_assembly.png"), "4 Hardware", "도면은 조립도 4장과 부품도 20장, 최적 셀 도면입니다. 3D 형상에서 좌표 치수를 자동으로 달아 치수 누락을 막았습니다.", "조립도 4장 + 부품도 20장 + 최적 셀 도면, BOM 120행 (가공 83, 구매 37), DXF")
full("Control Circuit Rev G", IMG("kicad_revG.png"), "4 Hardware", "Rev G 는 가드 스위치를 역상 2채널로 바꿔 배선 지락과 단선을 감지합니다. 57 넷, 44 부품입니다.", "57 넷 · 44 부품 · 174 핀 · 2채널 역상 가드 (GP9 NC / GP10 NO)")
s = slide("Electrical Rule Check", "4 Hardware", "공식 ERC 는 KiCad 8 이 필요해 실행하지 못했고, 넷리스트 기반 자체 규칙 16개로 검사했습니다. 일부러 잘못 배선한 회로 5개를 모두 잡았고 정상 회로는 오검출이 없었습니다.")
table(s, [["검사", "결과"], ["전기 규칙 E1–E5", "오류 0"], ["안전 구조 규칙 S1–S8b (11개)", "전부 통과"], ["변형 회로 시험", "6/6 정답 (오배선 5 검출, 대조군 1 미검출)"], ["경고", "0"], ["KiCad 공식 ERC", "미실행 (KiCad 8 설치 불가) — 한계로 명시"]], Inches(0.8), Inches(1.5), Inches(11.5), [5.5, 6.0], 17)
two("Thermal and Drive Checks", IMG("f_hw.png"), ["모터 가용 토크 0.283 N·m, 안전율 3.6", "팬 정지 시 제어함 53.6 °C (35 °C, 22 W)", "→ 냉각 저하·제어함 과열 감지 추가", "셀 유지 전력 1.07–4.72 W (정격 30 W)"], "4 Hardware", "공급 모터는 안전율 3.6 으로 여유가 있습니다. 팬이 멈추면 제어함이 50 °C 를 넘어 냉각 감시를 넣었습니다. 셀 유지 전력은 모든 경우 히터 정격의 16 % 이하입니다.")
two("Cell Stack: Gap Change", IMG("f_fea_sign.png"), ["65 °C 간극 변화 0.23–0.71 µm (접촉), GCI 0.024 %", "접합 가정에서는 +0.21 µm (200 µm)", "스페이서 팽창(+) vs 석영–유리 굽힘(−) 경쟁", "두 가정 모두 |Δh| ≤ 1 µm"], "4 Hardware", "온도가 오르면 간극이 바뀝니다. 재료 특성을 하나씩 바꿔 원인을 나눠 보니, 스페이서 팽창과 판 굽힘이 경쟁하는 구조였습니다. 두 경계 조건 모두 목표를 만족합니다.")

full("Temperature Control Algorithm", IMG("f_ctrl_block.png"), "5 Control", "2.0 제어기는 기준 모델, 모델 역산 피드포워드, PI 피드백, 역계산 안티와인드업, 그리고 측정값과 기준 모델에 같은 저역통과 필터를 거는 구조입니다.", "기준 모델 + 모델 역산 피드포워드(≤ 24 W) + PI(Kp 4, Ki 0.1) + 역계산 안티와인드업 + 동일 저역통과 필터(τf 4 s)")
two("Temperature Control Results", IMG("f_temp.png"), [f"정착 {t10['settle_s']} → {t20['settle_s']} s", f"오버슈트 {float(t10['overshoot_C']):.3f} → {float(t20['overshoot_C']):.3f} °C", f"외란 편차 {float(T[('1.0','loss')]['loss_max_dev_C']):.2f} → {float(T[('2.0','loss')]['loss_max_dev_C']):.2f} °C", f"열 특성 ±20 %: {T[('2.0','gain+20%')]['settle_s']}–{T[('2.0','gain-20%')]['settle_s']} s", f"리플 {float(T[('1.0','noise')]['ripple_pp_C']):.3f} → {float(T[('2.0','noise')]['ripple_pp_C']):.3f} °C (1.0 보다 큼)"], "5 Control",
    "정착 시간이 29 % 줄고 오버슈트가 없어졌습니다. 열 특성이 바뀌어도 정착 시간이 거의 같습니다. 다만 잡음 리플은 1.0 보다 크고, 열 특성 −20 % 에서 오버슈트가 0.28 °C 입니다.")
two("Precision Dispensing", IMG("f_supply.png"), ["예압 너트: 백래시 0.01 → 0.005 mm", "축력 프라이밍 100 µL/min", "예측 제동: 감속 중 압축까지 예측", f"첫 토출 (25 µL/min) {S[('1.0',25)]['first_delivery_s']} → {float(S[('2.0',25)]['first_delivery_s']):.2f} s", "누적 오차 전 유량 ±0.11 % 이내"], "5 Control",
    "예압 너트와 축력 프라이밍으로 첫 토출을 앞당기고, 예측 제동으로 저유량 과토출을 없앴습니다. 초기안은 1 µL/min 에서 2.6 % 과토출이 있었습니다.")
full("Vision 2.0 Pipeline", IMG("f_vision_frames.png"), "5 Vision", "ArUco 정합, 정규화 신뢰도, 임계값 제한, 마지막 어두운 구간 선단, 반사광 감지, 출력 보류의 순서로 처리합니다. 정보가 부족하면 틀린 위치를 내는 대신 멈춥니다.", "ArUco 정합 → 정규화 신뢰도 → 임계값 제한 → 마지막 어두운 구간 선단 → 반사광 감지 → 출력 보류·보호 정지")
two("Vision Tracking Results", IMG("f_vision.png"), [f"정상 출력 {float(VIS['nominal']['v1_output_pct']):.1f} → {float(VIS['nominal']['v2_output_pct']):.1f} %", f"평균 오차 {float(VIS['nominal']['v2_MAE_mm']):.3f} mm (목표 0.2 mm)", f"저대비 0 → {float(VIS['low_contrast']['v2_output_pct']):.1f} %", "1 mm 이상 틀린 출력 0건", f"반사광 {float(VIS['reflection']['v2_output_pct']):.1f} % (출력 보류)"], "5 Vision",
    "처음 쓰는 검증 영상에서 정상, 어두운 조명, 저대비 모두 출력 비율이 크게 늘었고, 틀린 위치를 낸 프레임은 없었습니다. 반사광과 흐림에서는 출력을 보류합니다.")
two("Void Classification", FIG("vision_confusion_matrix.png"), ["수지 / 빈 영역 / 보이드 3분류", "범프 위치는 CAD 마스크로 제외", "합성 영상 기반 평가"], "5 Vision", "보이드는 수지로 둘러싸인 밝은 영역으로 판정하고, 범프는 CAD 위치로 마스크합니다. 혼동 행렬로 화소 단위 성능을 평가했습니다.")
two("Vision-Based Viscosity Calibration", IMG("f_mu.png"), ["가상 장비 점도 k = 1.30 (모델은 모름)", "추적 선단 2–8 mm 로 k 추정", f"추정 k = {float(next(r for r in rd('mu_calibration.csv') if r['step']=='calibration' and r['k_hat'])['k_hat']):.3f}", f"보정 전 {min(abs(float(r['err_uncal_pct'])) for r in MU[1:]):.1f}–{max(abs(float(r['err_uncal_pct'])) for r in MU[1:]):.1f} % → 보정 후 {min(abs(float(r['err_cal_pct'])) for r in MU[1:]):.1f}–{max(abs(float(r['err_cal_pct'])) for r in MU[1:]):.1f} %", "반사광으로 추적점 부족하면 보정 보류"], "5 Vision",
    "영상에서 추적한 선단으로 점도 배율을 추정하고, 보정에 쓰지 않은 세 조건에서 예측 오차가 크게 줄었습니다.")
full("Safety Supervisor", IMG("f_fsm.png"), "5 Safety", "고장이 나면 출력을 끊고 FAULT 에 머뭅니다. 리셋을 눌렀다 떼야 IDLE 로 돌아가고 START 를 다시 눌러야 합니다. 연쇄 고장은 모든 코드를 기록하고 근본 원인을 표시합니다.")
two("Fault Injection: 42 Scenarios", IMG("f_safety.png"), ["기존 20종: 두 버전 모두 20/20", f"신규 14종: {SAF['1.0']['new_detected']} → {SAF['2.0']['new_detected']}", f"복합 8종 근본 원인: {SAF['1.0']['composite_root_ok']} → {SAF['2.0']['composite_root_ok']}", "가드 지락·단선 4종은 2.0 만 감지", "모든 경우 출력 차단, 자동 재기동 0"], "5 Safety",
    "42개 시나리오에서 2.0 은 모든 고장을 감지하고 복합 고장의 근본 원인을 모두 맞혔습니다. 1.0 은 가드 관련 고장과 공급 부족을 놓쳤습니다.")
b, bs = OPT["best"], OPT["baseline"]
two("Bump-Array Optimization", IMG("f_pareto.png"), ["72개 후보 (배열·지름·피치·높이)", "점수 = 충전 0.4 + 보이드 0.4 + 비대칭 0.2", f"최적: {b['array']} Ø{b['d_mm']} p{b['pitch_mm']} h{b['h_b_um']:.0f} µm", "독립 시드·촘촘한 격자로 재검증", "최적 셀을 CAD·도면·시뮬레이터에 반영"], "5 Optimization",
    "72개 후보를 계산해 최적 배열을 골랐고, 선택 편향을 확인하기 위해 독립 시드로 다시 계산했습니다. 최적 셀은 CAD, 도면, 가상 실험실에 모두 반영했습니다.")
rb = REC["best"]
s = slide("Process Recommendation", "5 Optimization", "360개 조건을 미리 계산해 두고, 학생이 정한 제약을 만족하는 가장 짧은 사이클 조건을 이유와 함께 추천합니다. 조건이 없으면 가장 많이 걸린 제약을 알려 줍니다.")
table(s, [["항목", "값"], ["후보 / 제약 만족", f"{REC['n_total']} / {REC['n_feasible']}"], ["추천 조건", f"{rb['T_C']} °C, {rb['gap_um']} µm, {rb['Q_uLmin']} µL/min, 저장량 {rb['V0_uL']} µL"], ["예열 + 충전", f"{rb['t_preheat_s']} + {rb['t_fill_s']} = {rb['cycle_s']} s"], ["보이드", f"{rb['void_pct']} %"], ["해 없음 예 (보이드 ≤ 0.5 %)", "가장 많이 걸린 제약 표시"]], Inches(0.8), Inches(1.5), Inches(11.5), [4.0, 7.5], 17)

full("Virtual Laboratory", IMG("sim_done.png"), "6 Virtual Lab", "가상 실험실은 HTML 파일 하나로 실행됩니다. 3D 장비, KPI, 그래프, 셀 관찰 화면, 이벤트 로그를 한 화면에서 봅니다. 부품을 누르면 사양과 도면 번호가 나옵니다.")
full("Fault Injection in the Virtual Lab", IMG("sim_fault.png"), "6 Virtual Lab", "실습 모드에서 고장을 넣으면 실제 장비와 같은 안전 로직으로 멈추고 근본 원인을 보여 줍니다.")
two("Student Experiments A–E", IMG("sim_exp.png"), ["A 간극 → 충전 시간 ∝ 1/h", "B 온도 → 점도 Arrhenius", "C 저장량·유량 → 공급 제한", "D 영상 실패·가드 → 보호 정지", "E 범프 배열 → 충전·보이드", "예측 먼저 → 실행 → 오차 → CSV"], "6 Virtual Lab", "학생은 예측값을 먼저 적고 실행해 오차를 확인합니다. 다섯 가지 실험과 추천 실습을 매뉴얼로 제공합니다.")
full("Recommendation in the Virtual Lab", IMG("sim_rec.png"), "6 Virtual Lab", "추천 조건을 장비에 적용 버튼으로 바로 운전해 볼 수 있습니다.")

two("2D Hele-Shaw Solver", FIG("flow_model_verification.png"), ["국부 간극 h − h_b, 조화평균 컨덕턴스", "접촉각 난수장 (σ 6°)", "선단 고정으로 체적 보존", "평판 2D = 1D 해석해", "Python ↔ 브라우저 동일 결과"], "7 Verification", "2D 솔버는 시간 간격과 격자에 수렴하고, 평판에서는 1D 해석해와 일치합니다. 결합 운전의 체적 보존도 확인했습니다.")
two("Nine Standard Cells", IMG("f_flow9.png"), ["간극 2배 → 충전 시간 약 절반", "65 °C 는 45 °C 보다 약 36 % 빠름", "범프 셀은 평판보다 느리고 보이드 많음"], "7 Verification", "셀 9종의 충전 시간과 보이드입니다. 간극, 온도, 범프의 영향이 이론과 같은 방향으로 나타납니다.")
two("24-Condition Integrated Test", IMG("f_integ.png"), [f"완료 {cA['completed']} → {cC['completed']}", f"평균 사이클 {cA['mean_cycle_common_s']} → {cC['mean_cycle_common_s']} s", "미완료 해결은 공급 부족 피드백", "사이클 단축은 예열 제어"], "8 Validation", "1.0 의 24개 시험 조건을 모두 다시 운전했습니다. 공급 부족 피드백이 미완료 조건을 해결했고, 예열 제어가 사이클을 줄였습니다.")
two("Ablation Study", FIG("integrated_ablation.png"), ["4요인 × 16조합 × 24조건 = 384회", "공급 부족 피드백 → 완료 조건 수", "2.0 예열 제어 → 사이클·에너지", "공급 하드웨어 → 영향 작음", "범프 셀 → 보이드 증가"], "8 Validation", "어떤 개선이 어떤 효과를 냈는지 나누기 위해 네 요인을 켜고 끄며 384회를 운전했습니다.")
s = slide("Engineering Design Iteration", "9 Iteration", "개발 중 설계를 바꾸게 만든 일곱 가지 문제입니다. 각각 현상, 원인, 대응, 결과로 보고서 9장에 정리했습니다.")
table(s, [["주제", "발견", "대응"], ["온도 제어", "램프안 195 s, 모델추종안 리플 0.214 °C", "기준 모델 + 동일 필터 (리플 0.114 °C)"], ["공급", "초기안 1 µL/min 과토출 +2.6 %", "예측 제동 (−0.11 %)"], ["유동 솔버", "외부 체적 수지 4.7–7.3 % 누설", "선단 고정, 전체 재계산"], ["CAD·도면", "간섭 8건, 치수 부족", "배치 수정, 좌표 치수 자동화"], ["안전 회로", "규칙이 오배선 일부만 검출, 단일 채널 가드", "끊기·분리 규칙, Rev G 2채널"], ["구조해석", "접촉/접합 결과 2배 차이", "부호 분해로 원인 설명"], ["영상·최적화", "반사광 오판, 탐색 시드 선택 편향", "신뢰도 재설계, 독립 재검증"]], Inches(0.4), Inches(1.25), Inches(12.5), [2.1, 5.2, 5.2], 14, 0.6)
s = slide("1.0 vs 2.0", "10 Comparison", "영역별 개선 결과입니다. 리플과 일부 강건성 지표는 1.0 보다 나쁜 값이 있어 그대로 표시했습니다.")
table(s, [["영역", "1.0", "2.0"], ["정착 / 오버슈트", f"{t10['settle_s']} s / {float(t10['overshoot_C']):.3f} °C", f"{t20['settle_s']} s / {float(t20['overshoot_C']):.3f} °C"], ["첫 토출 (25 µL/min)", f"{S[('1.0',25)]['first_delivery_s']} s", f"{float(S[('2.0',25)]['first_delivery_s']):.2f} s"], ["24조건 완료 / 사이클", f"{cA['completed']} / {cA['mean_cycle_common_s']} s", f"{cC['completed']} / {cC['mean_cycle_common_s']} s"], ["영상 정상 출력", f"{float(VIS['nominal']['v1_output_pct']):.1f} %", f"{float(VIS['nominal']['v2_output_pct']):.1f} %"], ["42개 고장 감지", "37", "42"], ["CAD / 도면 / 회로", "95 객체 / 그림 / 46 넷", "120 부품 / 24장 / 57 넷"], ["온도 리플 (잡음)", f"{float(T[('1.0','noise')]['ripple_pp_C']):.3f} °C", f"{float(T[('2.0','noise')]['ripple_pp_C']):.3f} °C"]], Inches(0.8), Inches(1.3), Inches(11.7), [4.3, 3.7, 3.7], 16)
s = slide("Software and Version Management", "11 Software", "저장소는 기능별 폴더로 정리했고, 모든 결과는 스크립트로 다시 만들 수 있습니다. 기능 브랜치, PR, 리뷰, Issue, 라벨, 마일스톤으로 관리했습니다.")
text(s, Inches(0.6), Inches(1.3), Inches(6.2), Inches(5.6), ["src/thermoflow — Python 모델", "simulator — 가상 실험실", "cad, drawings — CAD·도면·BOM", "electronics — KiCad Rev G, ngspice", "analysis — CalculiX", "validation — 스크립트·결과·그림·기록", "tests — pytest", "tools — 재현·릴리스"], 17, bullet=True)
text(s, Inches(6.9), Inches(1.3), Inches(6.0), Inches(5.6), ["PR 7개 (#13–#25)", "Issue + 라벨 (영역·유형) + 마일스톤 M1–M4", "리뷰로 비교 기준 수정 (공통 18조건)", "tools/reproduce_all.sh 전체 재계산", "Release 에 최종 ZIP 첨부"], 17, bullet=True)
s = slide("Deliverables", "12 Deliverables", "최종 산출물 15개입니다. ZIP 하나로 압축을 풀고 바로 실행할 수 있게 구성했습니다.")
table(s, [["#", "산출물", "#", "산출물"], ["01", "Technical Report (PDF/DOCX)", "08", "Optimization"], ["02", "CAD (STEP 120 + 셀 12)", "09", "Executable Simulator"], ["03", "Drawing Book + BOM", "10", "Validation (+ Report)"], ["04", "Electrical Design Book", "11", "GitHub Repository"], ["05", "Engineering Analysis", "12", "Demonstration Video"], ["06", "Control Software", "13", "Presentation"], ["07", "Vision Software", "14", "Laboratory Manual"]], Inches(0.8), Inches(1.4), Inches(11.7), [0.8, 5.0, 0.8, 5.1], 16)
s = slide("Conclusion", "13 Conclusion", "제어, 공급, 공정, 영상, 안전, UI, 하드웨어 모든 영역에서 2.0 이 1.0 보다 나아졌습니다. 가장 큰 교훈은 같은 기준으로 비교하고, 내부 검사가 아닌 외부 수지로 검증해야 한다는 점입니다.")
text(s, Inches(0.6), Inches(1.3), Inches(12.2), Inches(5.6), [f"온도: 정착 {t10['settle_s']} → {t20['settle_s']} s, 열 특성 ±20 % 에도 일정", "공급: 첫 토출 단축, 누적 오차 ±0.11 % 이내", f"공정: 24조건 {cC['completed']}, 사이클 {cA['mean_cycle_common_s']} → {cC['mean_cycle_common_s']} s", "안전: 42개 고장 감지, 복합 고장 근본 원인 8/8", "가상 실험실: 조건 변경 · 예측 비교 · 고장 주입 · 추천 적용", "교훈: 같은 모델·같은 조건 비교, 외부 체적 수지로 검증"], 19, bullet=True)
s = slide("Limitations and Future Work", "13 Conclusion", "모든 결과는 시뮬레이션이며 실물 측정과 인증은 하지 않았습니다. 다음 단계는 실물 셀로 보정 파이프라인을 실증하는 것입니다.")
text(s, Inches(0.6), Inches(1.3), Inches(6.1), Inches(5.6), ["한계", "시뮬레이션 결과 — 실측·인증 없음", "축소 모델 (2D 유동, 2극 열)", "흐린 영상은 보호 정지", "리플 0.114 °C > 1.0", "공식 ERC 미실행"], 17, bullet=True)
text(s, Inches(6.9), Inches(1.3), Inches(6.0), Inches(5.6), ["향후", "실물 200 µm 셀 + PT100 + 카메라로 보정 실증", "상태 추정 필터로 리플 감소", "편광·반사 보정", "KiCad 8 ERC, PCB, 안전 등급 가드", "3D CFD 교차 검증"], 17, bullet=True)
s = prs.slides.add_slide(BL); N[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, Inches(0.8), Inches(2.7), Inches(11.5), Inches(1.2), ["Thank you"], 46, True, WHITE)
text(s, Inches(0.8), Inches(3.9), Inches(11.5), Inches(1.0), ["github.com/lkj060510-web/ThermoFlow-EDU-2.0"], 20, False, RGBColor(0xBF, 0xD7, 0xE5))
s.notes_slide.notes_text_frame.text = "발표를 마칩니다. 저장소에서 가상 실험실과 모든 결과를 확인할 수 있습니다. 감사합니다."

out = os.path.join(ROOT, "presentation", "ThermoFlow2_Presentation.pptx"); prs.save(out); print(out, len(prs.slides), "slides")
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(out), out], check=False, capture_output=True, timeout=300)
print("pdf", os.path.exists(out.replace(".pptx", ".pdf")))
