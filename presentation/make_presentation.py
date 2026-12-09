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
V4 = lambda n: os.path.join(ROOT, "docs", "report", "v4", "img", n)
CAP = lambda n: os.path.join(ROOT, "docs", "report", "v4", "cap", n)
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
text(s, Inches(0.7), Inches(1.0), Inches(7.2), Inches(1.2), ["ThermoFlow-EDU 2.0"], 46, True, WHITE)
text(s, Inches(0.7), Inches(2.2), Inches(7.0), Inches(2.0), ["온도 의존형 언더필 유동 교육 장비의", "하드웨어·소프트웨어 통합 개발", "디지털 트윈 기반 설계 · 가상 운전 · 설계 검증"], 22, False, RGBColor(0xD5, 0xE4, 0xF0))
pic(s, V4("cover_render.png"), Inches(7.6), Inches(0.9), Inches(5.4), Inches(5.0))
for i, (t, c) in enumerate([("① 교육용 하드웨어 설계", RGBColor(0x2C, 0x5D, 0x8F)), ("② 통합 3D 시뮬레이션", TEAL), ("③ 상세 도면·검증 데이터", RGBColor(0x6B, 0x4F, 0x8A))]):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7 + i * 2.35), Inches(4.6), Inches(2.25), Inches(0.6)); b.fill.solid(); b.fill.fore_color.rgb = c; b.line.fill.background()
    text(s, Inches(0.7 + i * 2.35), Inches(4.68), Inches(2.25), Inches(0.5), [t], 13, True, WHITE, align=PP_ALIGN.CENTER)
text(s, Inches(0.7), Inches(6.2), Inches(8), Inches(0.6), ["20251253 이경진  ·  2026. 12. 9."], 18, False, RGBColor(0xBF, 0xD7, 0xE5))
s.notes_slide.notes_text_frame.text = "ThermoFlow-EDU 2.0 발표를 시작합니다. 모세관 언더필 공정을 학생이 예측하고 관찰하는 교육 장비를, 가상 장비를 먼저 만들어 검증하는 방식으로 다시 설계했습니다. 결과물은 하드웨어 설계, 통합 3D 시뮬레이션, 상세 도면과 검증 데이터 세 가지입니다."

s = slide("한눈에 보는 결과", "요약", "핵심 수치입니다. 모든 값은 시뮬레이션값이며, 선행 장비 값은 같은 모델로 다시 계산한 값입니다.")
k = [("114 → 81 s", "예열 정착 (45→65 °C)"), ("1.62 → 0.68 s", "첫 토출 (25 µL/min)"), ("18 → 24 / 24", "24조건 충전 완료"), ("254.6 → 133.1 s", "공통 18조건 평균 사이클"),
     ("46.0 → 97.6 %", "정상 조명 영상 출력"), ("42 / 42", "고장 감지·근본 원인"), ("0.23–0.71 µm", "65 °C 간극 변화"), ("19 / 19", "배포본 실행 점검")]
for i, (v, l) in enumerate(k):
    x = Inches(0.5 + (i % 4) * 3.15); y = Inches(1.4 + (i // 4) * 2.2)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, Inches(2.95), Inches(1.9)); b.fill.solid(); b.fill.fore_color.rgb = RGBColor(0xF3, 0xF6, 0xF9); b.line.color.rgb = RGBColor(0xC9, 0xD3, 0xDD)
    text(s, x + Inches(0.15), y + Inches(0.25), Inches(2.7), Inches(0.8), [v], 22, True, NAVY)
    text(s, x + Inches(0.15), y + Inches(1.1), Inches(2.7), Inches(0.6), [l], 14, False, GREY)
text(s, Inches(0.5), Inches(5.95), Inches(12.3), Inches(1.0), ["처음 정한 목표 12개 중 11개, 2.0 개선 목표 11개 모두 시뮬레이션에서 달성. 보이드 검출 F1 은 0.78 (목표 0.90) 로 미달."], 16, False, GREY)

two("배경: 모세관 언더필과 교육 장비", IMG("f_cuf_cell.png"), ["칩–기판 틈을 수지가 모세관력으로 채움", "충전 시간 ∝ 1/간극, 점도는 온도에 지수적", "범프 뒤에서 선단이 다시 만나며 보이드 생성", "학생은 예측 → 실험 → 비교 순환으로 학습", "시린지는 개방 저장부만 보충, 셀에 압력 없음"], "1 배경", "언더필 공정은 칩 아래에서 일어나 볼 수 없습니다. 투명 모사 셀로 간극, 온도, 범프의 영향을 직접 보게 하는 것이 장비의 목표입니다.")
full("선행 장비 분석", V4("p_v1_labeled.png"), "2 선행 장비", "선행 장비는 관찰 셀, 시린지 공급부, 개방 저장부, 온도 제어부, 카메라, 제어함, 프레임으로 구성됩니다. 모델을 다시 구현해 보고값을 재현한 뒤 기준으로 삼았습니다.", "재계산 기준: 정착 114 s · 첫 토출 1.62 s · 24조건 중 18개 완료 · 정상 조명 선단 출력 46 %")
full("디지털 트윈 기반 개발 흐름", V4("d_devflow.png"), "3 통합 설계", "CAD 와 공통 설계 데이터에서 모델과 3D 가상 장비를 만들고, 가상 운전 결과로 하드웨어를 고쳐 다시 공통 데이터로 되돌렸습니다. 실물과 실시간 연동하는 운영형 트윈이 아니라 설계 검증 플랫폼입니다.", "디지털 트윈 지향 가상 장비 및 설계 검증 플랫폼 (실물 실시간 연동 아님)")
full("CAD 에서 시뮬레이션까지 같은 데이터", V4("d_dataflow.png"), "3 통합 설계", "geometry.json 하나가 CAD, 도면, 유동 솔버, 브라우저 시뮬레이터로 들어갑니다. 범프 배열을 바꾸면 모든 결과가 같은 값으로 바뀝니다.")
full("설계 개선 사례: 범프 배열 최적화", V4("d_bumpopt.png"), "3 통합 설계", "72개 후보를 2D 솔버로 평가해 지름 0.8 mm, 높이 25 µm 배열을 골랐고, 독립 재계산에서 충전 13 % 단축, 보이드 3.56 → 2.32 % 를 확인했습니다.")

# 결과물 ①
full("결과물 ① 교육용 하드웨어 설계", V4("p_v2_labeled.png"), "4 하드웨어", "120개 부품, 비의도 간섭 0건, 정비 동선 6개 통과. 셀 모듈에 확산판을 넣어 온도 차를 0.42 °C 로 줄였습니다.", "420 × 350 × 418 mm · 부품 120개 (가공 83, 구매 37) · 셀 12종 · 비의도 간섭 0건 · 정비 동선 6/6")
s = slide("관찰 셀 모듈과 해석", "4 하드웨어", "셀 적층과 CalculiX 해석 결과입니다. 유지 전력은 정격의 16 % 이하, 65 °C 간극 변화는 1 µm 이하입니다.")
pic(s, REN("cell_cell_exploded.png"), Inches(0.3), Inches(1.1), Inches(4.6), Inches(3.4)); pic(s, V4("f_fea_contours.png"), Inches(5.0), Inches(1.1), Inches(8.0), Inches(3.4))
table(s, [["항목", "결과 (시뮬레이션값)", "목표"], ["관찰 영역 온도 차", "0.11–0.44 °C", "≤ 1 °C"], ["65 °C 간극 변화", "0.23 / 0.47 / 0.71 µm", "≤ 1 µm"], ["유지 전력", "1.07–4.72 W (정격 30 W)", "여유"]], Inches(0.6), Inches(4.8), Inches(12.0), [3.5, 5.0, 3.5], 15, 0.5)
s = slide("제어·안전 회로", "4 하드웨어", "2채널 비상정지, 85 °C 독립 차단, 냉각 유량 감시, 접점 용착 감시를 하드와이어로 구성했습니다. ngspice 거동 모델로 10개 검사를 모두 통과했습니다. 공식 ERC 는 실행하지 못해 자체 규칙 검사로 대신했습니다.")
pic(s, V4("d_safety.png"), Inches(0.3), Inches(1.1), Inches(6.4), Inches(5.6)); pic(s, FIG("spice_safety_final.png"), Inches(6.8), Inches(1.1), Inches(6.2), Inches(4.4))
text(s, Inches(6.9), Inches(5.6), Inches(6.1), Inches(1.4), ["과도해석 10/10 통과 (거동 모델)", "자체 규칙 16개 오류 0 · 공식 ERC 미실행", "가드는 MCU 감시용, 안전 등급 아님"], 14, bullet=True)

# 결과물 ②
full("결과물 ② 통합 3D 가상 실험실", V4("s_ui.png"), "6 가상 실험실", "설치 없이 브라우저에서 열립니다. 3D 장비, 셀 관찰, 실시간 그래프, 실험 탭, 상태 막대로 구성됩니다.")
full("START 에서 DONE 까지", V4("s_steps.png"), "6 가상 실험실", "200 µm 정렬 범프 셀, 45 °C, 25 µL/min 운전입니다. 범프 뒤에 보이드가 남는 모습이 보입니다.")
full("실시간 데이터 연동", V4("c_run.png"), "6 가상 실험실", "같은 상태에서 온도, 점도, 저장부, 선단, 충전률이 함께 기록되고 CSV 로 저장됩니다.")
full("고장 주입과 안전 동작", V4("s_faults.png"), "6 가상 실험실", "고장을 넣으면 출력을 끄고 1차 원인을 기록합니다. 감시형 리셋 뒤 새 START 가 있어야 다시 운전합니다.")
s = slide("모델과 소스코드", "5 모델·코드", "Python 패키지와 브라우저 구현은 같은 식을 쓰고, 18개 항목이 상대 차이 6.1e-10 이하로 일치합니다.")
table(s, [["모델", "원리", "코드"], ["온도 제어", "모델 피드포워드 + 필터 PI (Kp 4, Ki 0.1, τf 4 s)", "thermal_midterm.py · physics.js"], ["공급", "백래시·강성·마찰, 예측 제동 프라이밍", "supply_midterm.py"], ["2D 유동", "Hele-Shaw 압력 선형계, 부분 높이 범프", "hs2d.py"], ["영상", "마커 정합, 행별 선단 중앙값, 신뢰도 정지", "vision2.py"], ["안전", "다중 고장 래치, 근본 원인, 감시형 리셋", "safety_v2.py"], ["통합", "0.05 s 단계 결합, 공급 부족 피드백", "app.js"]], Inches(0.5), Inches(1.3), Inches(12.3), [2.2, 6.0, 4.1], 15, 0.62)
text(s, Inches(0.5), Inches(6.0), Inches(12.3), Inches(0.8), ["자동 시험 33개 통과 · 평판 셀 해석해 일치 0.000 % · 체적 수지 오차 0.0004 %"], 16, False, GREY)

# 결과물 ③
s = slide("결과물 ③ 상세 도면과 검증 데이터", "4·7 도면·데이터", "조립도 4장, 부품도 20장, 최적 셀 도면, BOM 120행, DXF 20개, 회로도와 배선도, 해석·검증 CSV 와 재현 스크립트입니다.")
pic(s, V4("w_d00_views.png"), Inches(0.3), Inches(1.1), Inches(7.6), Inches(5.0)); pic(s, V4("w_substrate.png"), Inches(8.0), Inches(1.1), Inches(5.0), Inches(5.0))
text(s, Inches(0.5), Inches(6.3), Inches(12.3), Inches(0.8), ["조립도 4 · 부품도 20 · 최적 셀 도면 · BOM 120행 · DXF 20 · 회로도·배선도 · 결과 CSV·재현 스크립트"], 15, False, GREY)

# 검증
s = slide("선행 장비 대비 성능", "7 검증", "같은 플랜트에서 비교했습니다. 온도 리플은 0.074 → 0.114 °C 로 커졌고, 목표 범위 안입니다.")
pic(s, V4("c_temp.png"), Inches(0.3), Inches(1.1), Inches(6.4), Inches(5.6)); pic(s, V4("c_vision.png"), Inches(6.8), Inches(1.1), Inches(6.2), Inches(5.6))
full("24조건 통합 결과", V4("c_integ.png"), "7 검증", "완료 수 증가는 공급 부족 피드백이 공급량을 늘린 결과이고, 같은 공급 조건의 사이클 단축은 주로 예열 제어에서 나왔습니다. 두 효과를 나눠 해석해야 합니다.", "완료 18 → 24 는 공급 부족 피드백 효과 · 공통 18조건 사이클 단축은 주로 예열 제어 효과")
s = slide("KPI 판정 (초기 12 + 개선 11)", "7 검증", "초기 목표 12개 중 보이드 F1 하나가 미달이고, 나머지와 2.0 개선 목표 11개는 시뮬레이션에서 달성했습니다.")
table(s, [["KPI", "목표", "결과", "판정"], ["01 외형·간섭·정비", "450×400×500 이내", "420×350×418, 간섭 0, 6/6", "달성"], ["02 교체형 간극", "3종 (100/200/300 µm)", "셀 12종, 간극 일치", "달성"], ["03 온도 안정도", "±0.5 °C", "리플 0.114 °C", "달성"], ["04 온도 편차", "≤ 1 °C", "0.11–0.44 °C", "달성"], ["05 간극 변화", "≤ 1 µm", "0.23–0.71 µm", "달성"], ["06 선단 오차", "≤ 0.2 mm", "0.073 mm (합성)", "달성"], ["07 보이드 F1", "≥ 0.90", "0.778", "미달"], ["08·09 예측·보정", "≤ 10 %", "22–24 % → 0.5–3.0 %", "달성"], ["10 추천", "제약 만족", "244/360, 충전 18 % 과소 추정", "달성"], ["11 처리 속도", "≥ 10 fps", "약 76 fps (컨테이너 CPU)", "달성"], ["12 안전", "이상 시 차단", "42/42, 과도해석 10/10", "달성"], ["G-01–G-11", "2.0 개선 목표", "11 / 11", "달성"]], Inches(0.5), Inches(1.2), Inches(12.3), [3.2, 2.8, 4.8, 1.5], 12, 0.43)
s = slide("GitHub 개발 관리", "8 GitHub", "Issue 18건 중 17건 완료, PR 7건 병합, 커밋 44개입니다. Issue #4 보이드 F1 개선이 남아 있습니다. GitHub Release 는 권한 문제로 만들지 못했습니다.")
pic(s, V4("d_github.png"), Inches(0.3), Inches(1.1), Inches(12.7), Inches(5.6))
s = slide("한계와 향후 계획", "9 결론", "모든 결과는 시뮬레이션입니다. 다음 단계는 실물 시작품으로 가상 장비를 검증하는 것입니다.")
text(s, Inches(0.6), Inches(1.3), Inches(6.0), Inches(5.6), ["실물 제작·측정·인증 없음", "영상 평가는 합성 영상, 보이드 F1 0.78", "열·구조는 CalculiX 축약 모델", "최종 회로 공식 ERC 미실행", "추천기 충전 시간 약 18 % 과소 추정", "온도 리플 0.074 → 0.114 °C"], 17, bullet=True)
text(s, Inches(6.9), Inches(1.3), Inches(6.0), Inches(5.6), ["실물 시작품으로 온도·간극·충전 실측", "측정값으로 모델 보정 → 운영형 트윈 확장", "고해상도 촬영·학습 기반 보이드 분할", "2D 대리 모델로 추천기 개선", "공식 ERC·실물 안전 기능 시험"], 17, bullet=True)
s = slide("결론", "9 결론", "가상 장비를 먼저 만들고 운전하며 하드웨어와 소프트웨어를 함께 고쳤습니다. 세 가지 결과물은 실물 제작과 수업에 바로 쓸 수 있게 정리했습니다.")
for i, (t, d, c, im) in enumerate([("① 하드웨어 설계", "부품 120개 · 셀 12종 · 안전 회로", RGBColor(0x2C, 0x5D, 0x8F), V4("hero_front.png")), ("② 3D 가상 실험실", "단일 HTML · 실험 A–E · 정밀 모드", TEAL, CAP("done_full.png")), ("③ 도면·검증 데이터", "도면 24장 · BOM · 재현 스크립트", RGBColor(0x6B, 0x4F, 0x8A), V4("w_d00_table.png"))]):
    x = Inches(0.4 + i * 4.2)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, Inches(1.2), Inches(4.0), Inches(0.55)); b.fill.solid(); b.fill.fore_color.rgb = c; b.line.fill.background()
    text(s, x, Inches(1.25), Inches(4.0), Inches(0.5), [t], 16, True, WHITE, align=PP_ALIGN.CENTER)
    pic(s, im, x, Inches(1.9), Inches(4.0), Inches(3.9)); text(s, x, Inches(5.9), Inches(4.0), Inches(0.6), [d], 14, False, GREY, align=PP_ALIGN.CENTER)

s = prs.slides.add_slide(BL); N[0] += 1
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
text(s, Inches(0.8), Inches(2.7), Inches(11.5), Inches(1.2), ["Thank you"], 46, True, WHITE)
text(s, Inches(0.8), Inches(3.9), Inches(11.5), Inches(1.0), ["github.com/lkj060510-web/ThermoFlow-EDU-2.0"], 20, False, RGBColor(0xBF, 0xD7, 0xE5))
s.notes_slide.notes_text_frame.text = "발표를 마칩니다. 저장소에서 가상 실험실과 모든 결과를 확인할 수 있습니다. 감사합니다."

out = os.path.join(ROOT, "presentation", "ThermoFlow2_Presentation.pptx"); prs.save(out); print(out, len(prs.slides), "slides")
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(out), out], check=False, capture_output=True, timeout=300)
print("pdf", os.path.exists(out.replace(".pptx", ".pdf")))
