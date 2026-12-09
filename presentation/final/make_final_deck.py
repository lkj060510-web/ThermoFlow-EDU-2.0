"""ThermoFlow-EDU 2.0 최종 발표 PPT (36장, 16:9).
실행: python presentation/final/make_final_deck.py → presentation/final/ThermoFlow2_Final_Presentation.pptx"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from PIL import Image

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V4 = lambda p: os.path.join(R, "docs", "report", "v4", p)
FIG = lambda p: os.path.join(R, "validation", "figures", p)
REN = lambda p: os.path.join(R, "cad", "assembly", "render", p)
HERE = os.path.dirname(os.path.abspath(__file__))
LOC = lambda p: os.path.join(HERE, p)
F = "Malgun Gothic"; MONO = "Consolas"
DARK = RGBColor(0x22, 0x26, 0x2B); GREY = RGBColor(0x5A, 0x63, 0x6E); NAVY = RGBColor(0x1F, 0x3A, 0x5F)
TEAL = RGBColor(0x1F, 0x7A, 0x7A); LIGHT = RGBColor(0xF2, 0xF4, 0xF6); LINE = RGBColor(0xC9, 0xD1, 0xDA); WHITE = RGBColor(255, 255, 255)
RED = RGBColor(0xB0, 0x3A, 0x2E)
REPO = "https://github.com/lkj060510-web/ThermoFlow-EDU-2.0"
LAB = "https://claude.ai/artifact/Xvbr2jUyMfFSHAhWeqhQHg#lab"

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BL = prs.slide_layouts[6]; N = [0]


def tb(s, x, y, w, h, runs, size=18, color=DARK, bold=False, align=None, font=F, anchor=None, space=6, line=None):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = t.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04); tf.margin_top = tf.margin_bottom = Inches(0.02)
    if anchor: tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, p_ in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        segs = p_ if isinstance(p_, tuple) else ((p_, {}),) if isinstance(p_, str) else p_
        if isinstance(p_, str): segs = ((p_, {}),)
        for txt, o in segs:
            r = p.add_run(); r.text = txt; r.font.name = font; r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold); r.font.color.rgb = o.get("color", color)
            if o.get("link"): r.hyperlink.address = o["link"]
        p.space_after = Pt(space)
        if line: p.line_spacing = line
        if align: p.alignment = align
    return t


def slide(title):
    s = prs.slides.add_slide(BL); N[0] += 1
    if title: tb(s, 0.55, 0.32, 12.2, 0.7, title, 30, DARK, True)
    tb(s, 12.35, 7.05, 0.7, 0.3, str(N[0]), 11, GREY, align=PP_ALIGN.RIGHT)
    return s


def img(s, path, x, y, w, h, cap=None, link=None):
    im = Image.open(path); iw, ih = im.size; r = min(w / iw, h / ih); ww, hh = iw * r, ih * r
    xx, yy = x + (w - ww) / 2, y + (h - hh) / 2
    p = s.shapes.add_picture(path, Inches(xx), Inches(yy), Inches(ww), Inches(hh))
    if link: p.click_action.hyperlink.address = link
    if cap: tb(s, x, yy + hh + 0.04, w, 0.35, cap, 13, GREY, align=PP_ALIGN.CENTER)
    return p


def box(s, x, y, w, h, fill=LIGHT, line=None):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    b.fill.solid(); b.fill.fore_color.rgb = fill
    if line: b.line.color.rgb = line; b.line.width = Pt(0.75)
    else: b.line.fill.background()
    b.shadow.inherit = False
    return b


def code(s, x, y, w, h, path, text, size=13):
    box(s, x, y, w, h, RGBColor(0xF5, 0xF6, 0xF8), LINE)
    tb(s, x + 0.12, y + 0.06, w - 0.2, 0.32, path, 12, TEAL, True, font=MONO)
    tb(s, x + 0.12, y + 0.4, w - 0.2, h - 0.45, text.strip("\n").split("\n"), size, DARK, font=MONO, space=0)


def stat(s, x, y, w, val, lab, size=32, col=TEAL):
    tb(s, x, y, w, 0.6, val, size, col, True)
    tb(s, x, y + 0.62, w, 0.6, lab, 14, GREY)


def flow(s, x, y, items, w=1.6, h=0.75, gap=0.32, fill=LIGHT, size=14, color=DARK):
    for i, t in enumerate(items):
        b = box(s, x + i * (w + gap), y, w, h, fill, LINE)
        tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.05)
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = t
        r.font.size = Pt(size); r.font.name = F; r.font.color.rgb = color; r.font.bold = True
        if i < len(items) - 1:
            c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x + i * (w + gap) + w), Inches(y + h / 2), Inches(x + (i + 1) * (w + gap)), Inches(y + h / 2))
            c.line.color.rgb = GREY; c.line.width = Pt(1.5)
            c.line._get_or_add_ln().append(_arrow())


def _arrow():
    from lxml import etree
    return etree.fromstring('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle" w="med" len="med"/>')


def table(s, x, y, w, rows, colw=None, size=15, rowh=0.42):
    nr, nc = len(rows), len(rows[0])
    t = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr)).table
    if colw:
        for i, cw in enumerate(colw): t.columns[i].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""; p = c.text_frame.paragraphs[0]; r = p.add_run(); r.text = str(v)
            r.font.size = Pt(size); r.font.name = F; r.font.bold = i == 0; r.font.color.rgb = WHITE if i == 0 else DARK
            c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (WHITE if i % 2 else LIGHT)
            c.margin_left = c.margin_right = Inches(0.06); c.margin_top = c.margin_bottom = Inches(0.03)
    return t


def bar(s, x, y, w, h, cats, series, title, unit="", colors=(GREY, TEAL), fmt='0.0', size=13):
    cd = CategoryChartData(); cd.categories = cats
    for name, vals in series: cd.add_series(name, vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd); ch = gf.chart
    ch.has_title = True; ch.chart_title.text_frame.text = title
    tp = ch.chart_title.text_frame.paragraphs[0]; tp.runs[0].font.size = Pt(15); tp.runs[0].font.bold = True; tp.runs[0].font.name = F
    ch.has_legend = len(series) > 1
    if ch.has_legend: ch.legend.include_in_layout = False; ch.legend.font.size = Pt(size); ch.legend.font.name = F
    ch.value_axis.has_major_gridlines = True; ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE6, 0xEA)
    ch.value_axis.tick_labels.font.size = Pt(size); ch.category_axis.tick_labels.font.size = Pt(size); ch.category_axis.tick_labels.font.name = F
    if unit:
        ch.value_axis.has_title = True; ch.value_axis.axis_title.text_frame.text = unit
        ch.value_axis.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(size)
    pl = ch.plots[0]; pl.gap_width = 80; pl.has_data_labels = True
    pl.data_labels.font.size = Pt(size); pl.data_labels.number_format = fmt; pl.data_labels.number_format_is_linked = False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, se in enumerate(pl.series):
        se.format.fill.solid(); se.format.fill.fore_color.rgb = colors[i % len(colors)]
    return ch


# ───────────────────────── 1. 표지
s = slide(None)
img(s, V4("img/hero_front.png"), 6.4, 0.6, 6.6, 6.3)
tb(s, 0.8, 2.2, 6.0, 0.9, "ThermoFlow-EDU 2.0", 40, DARK, True)
tb(s, 0.8, 3.15, 6.0, 0.6, "모세관 언더필 교육용 장비 설계", 26, NAVY)
tb(s, 0.8, 4.0, 6.0, 0.5, "디지털 트윈을 활용한 하드웨어·소프트웨어 통합 개발", 18, GREY)
tb(s, 0.8, 5.6, 6.0, 0.5, "20251253 이경진", 20, DARK, True)
tb(s, 0.8, 6.1, 6.0, 0.4, "첨단 반도체 패키징 PBL 최종 발표 · 2026. 12. 9.", 15, GREY)

# ───────────────────────── 2. 프로젝트 개요
s = slide("프로젝트 개요: 하나의 설계 데이터로 만든 세 가지 결과물")
tb(s, 0.55, 1.1, 12.2, 1.0, "반도체 패키징의 모세관 언더필 공정을 학생이 직접 예측하고 확인하는 교육용 장비를 설계하였다. "
   "같은 하드웨어 설계 데이터로 장비를 그대로 움직여 볼 수 있는 디지털 트윈 시뮬레이터를 만들고, 가상 운전 결과로 하드웨어를 다시 고쳤다.", 18, line=1.15)
for i, (p, t, d) in enumerate([(V4("img/hero_iso.png"), "① 교육용 하드웨어 장비", "부품 120개 CAD, 관찰 셀 12종"),
                               (V4("cap/done_full.png"), "② 시뮬레이션 소프트웨어", "통합 3D 시뮬레이터, 공정 실습 홈페이지"),
                               (V4("img/w_d00_views.png"), "③ 설계 도면 및 데이터", "도면 24장, BOM, 회로도, 검증 CSV")]):
    x = 0.55 + i * 4.15
    img(s, p, x, 2.35, 3.95, 3.3)
    tb(s, x, 5.8, 3.95, 0.45, t, 20, NAVY, True, align=PP_ALIGN.CENTER)
    tb(s, x, 6.27, 3.95, 0.4, d, 15, GREY, align=PP_ALIGN.CENTER)

# ───────────────────────── 3. 모세관 언더필 공정
s = slide("모세관 언더필 공정이란")
img(s, os.path.join(R, "docs", "report", "final", "img", "f_cuf_cell.png"), 0.55, 1.15, 7.2, 4.6, "개념도: 플립칩 단면과 수지 이동 방향 (간극과 범프는 과장)")
tb(s, 8.0, 1.2, 4.8, 3.6, [
    "플립칩 패키지는 반도체 칩을 뒤집어 솔더 범프로 기판에 붙인다. 칩과 기판 사이에는 수십~수백 µm의 좁은 틈이 남는다.",
    "온도가 바뀌면 칩과 기판이 서로 다르게 늘어나 범프에 응력이 몰린다. 이 틈을 수지로 채우면 응력이 넓게 나뉘어 범프가 깨지지 않는다.",
    "수지는 펌프로 밀어 넣지 않고, 좁은 틈이 액체를 빨아들이는 모세관력으로 스스로 흘러 들어간다."], 17, line=1.12, space=10)
for i, (v, l) in enumerate([("간극 h", "좁을수록 빨아들이는 힘↑, 흐름 저항은 더 크게↑"), ("온도 T", "높을수록 점도↓, 충전이 빨라짐"), ("보이드", "수지가 갇힌 공기를 못 밀어내 생긴 빈 곳")]):
    tb(s, 8.0, 4.95 + i * 0.62, 1.4, 0.5, v, 18, TEAL, True); tb(s, 9.35, 4.98 + i * 0.62, 3.5, 0.55, l, 15, DARK)

# ───────────────────────── 4. 교육용 장비의 필요성
s = slide("교육용 장비가 필요한 이유: 칩 아래 흐름을 눈으로 본다")
img(s, V4("img/hero_cell.png"), 0.55, 1.1, 6.3, 5.0, "관찰 셀 CAD (석영 상판 아래로 범프 기판이 보인다)")
tb(s, 7.1, 1.2, 5.7, 2.2, ["실제 공정에서는 수지가 불투명한 칩 아래에서 흘러 학생이 직접 볼 수 없다. "
   "본 장비는 칩 대신 투명한 석영 상판을 올린 관찰 셀을 사용해 수지 선단과 보이드를 위에서 촬영한다."], 17, line=1.12)
table(s, 7.1, 3.2, 5.7, [["구성", "역할"], ["투명 석영 상판", "칩 역할, 위에서 흐름 관찰"], ["모사 범프 기판", "범프 배열 4종"],
                          ["교체형 스페이서", "간극 100/200/300 µm"], ["필름 히터·PT100", "셀 온도 25–65 °C"],
                          ["상부 카메라", "선단·보이드 촬영"], ["개방 저장부", "시린지가 보충, 셀은 모세관력으로 충전"]], [2.2, 3.5], 14, 0.4)

# ───────────────────────── 5. 선행 장비 분석
s = slide("선행 장비 분석과 개선 목표")
img(s, V4("img/p_v1_labeled.png"), 0.4, 1.05, 4.2, 3.6, "선행 장비 (중간고사, ThermoFlow-EDU 1.0)")
img(s, V4("img/p_v2_labeled.png"), 4.7, 1.05, 4.2, 3.6, "개선 장비 (본 설계)")
tb(s, 0.5, 5.15, 8.4, 1.6, "중간고사에서 설계한 선행 장비를 같은 조건으로 다시 계산해 약점을 찾았다. 예열이 느리고, 첫 토출이 늦고, "
   "어두운 영상에서 선단을 놓치며, 연쇄 고장 시 최초 원인을 알 수 없었다. 이 결과로 하드웨어와 소프트웨어를 함께 고치는 목표를 세웠다.", 16, line=1.12)
table(s, 9.1, 1.05, 3.85, [["한계", "개선 방향"], ["평판 1차원 유동 모델", "범프 2D 유동"], ["예열 정착 114 s", "모델 기반 제어"],
                            ["첫 토출 1.62 s, 공급 부족", "예압 너트·예측 제동"], ["저대비 영상 출력 0 %", "신뢰도 기반 추적"],
                            ["보이드 검출 없음", "범프 마스크 분류"], ["단일 고장 코드", "다중 기록·근본 원인"],
                            ["도면 치수 부족", "부품도 20장"], ["시뮬레이터 없음", "통합 3D 시뮬레이터"]], [1.95, 1.9], 13, 0.6)

# ───────────────────────── 6. 디지털 트윈 개발 방식
s = slide("디지털 트윈 기반 개발 방식")
tb(s, 0.55, 1.1, 12.2, 0.9, "현대 반도체 제조와 패키징에서는 장비를 만들기 전에 가상 공간에서 공정을 돌려 보고 최적화한다. "
   "본 프로젝트는 이 방식을 교육용 장비 개발에 적용하였다.", 18, line=1.12)
tb(s, 0.55, 2.2, 6, 0.4, "기존 방식: 하드웨어 제작 중심", 19, GREY, True)
flow(s, 0.55, 2.75, ["하드웨어 설계", "제작", "시험", "수정"], w=2.6, h=0.8, gap=0.55, size=16, color=GREY)
tb(s, 0.55, 3.85, 8, 0.4, "본 프로젝트: 하드웨어 + 시뮬레이션", 19, TEAL, True)
flow(s, 0.55, 4.4, ["하드웨어 설계", "가상 장비 구현", "시뮬레이션", "설계 검증", "최적화", "제작 도면"], w=1.75, h=0.8, gap=0.36, fill=RGBColor(0xE4, 0xF1, 0xF1), size=15)
tb(s, 0.55, 5.55, 12.2, 1.3, ["가상 장비는 겉모양만 그린 3D 모델이 아니다. 열 모델, 공급 모델, 유동 모델, 제어기와 안전 감시기가 함께 돌아가므로 "
   "부품을 바꾸면 공정 결과가 달라진다. 문제는 제작 전에 화면에서 발견하고, 고친 값은 도면에 바로 반영하였다."], 17, line=1.12)

# ───────────────────────── 7. 아키텍처
s = slide("전체 시스템 아키텍처")
img(s, V4("img/d_arch.png"), 0.4, 1.0, 8.3, 5.9)
tb(s, 8.9, 1.1, 4.1, 5.8, [(("하드웨어 설계", {"bold": True, "color": NAVY}),), "CAD, 도면, BOM, KiCad 회로, SPICE·열·구조 해석",
   (("공통 설계 데이터", {"bold": True, "color": NAVY}),), "셀 형상, 입출력 맵, 부품 목록, 보정값",
   (("물리 모델·제어", {"bold": True, "color": NAVY}),), "열·공급·2D 유동·영상·안전·최적화 (Python)",
   (("가상 장비", {"bold": True, "color": NAVY}),), "같은 모델의 JavaScript 구현과 3D 장비",
   (("검증·실습", {"bold": True, "color": NAVY}),), "검증 스크립트, 공정 실습 홈페이지"], 15, space=4)

# ───────────────────────── 8. 공통 설계 데이터
s = slide("공통 설계 데이터와 CAD 연동")
img(s, V4("img/d_dataflow.png"), 0.4, 1.0, 6.4, 4.0)
tb(s, 0.5, 5.15, 6.3, 1.8, "셀 간극, 범프 좌표·높이·지름·피치는 geometry.json 한 곳에 저장한다. CAD 스크립트, 도면 생성기, 유동 솔버, 시뮬레이터가 "
   "모두 이 파일을 읽으므로 값 하나를 바꾸면 STEP·GLB·도면·유동 입력이 같은 치수로 다시 만들어진다. 부품 ID는 BOM 행과 도면 번호에도 그대로 쓰인다.", 15, line=1.1)
code(s, 7.0, 1.0, 5.95, 3.6, "src/thermoflow/interfaces.py", """
def cells_from_cad_geometry(obj):
  for c in obj["configurations"]:
    X0, Y0, X1, Y1 = c["roi_mm"]
    ox, oy = c["world_origin_mm"][:2]
    cen = tuple(cad_to_solver(b[0]-ox, b[1]-oy, W)
                for b in c["bumps_mm"])
    out.append(CellGeometry(
      gap_um=float(c["gap_um"]),
      bump_h_um=float(c["bump_height_mm"])*1000,
      centers_override=cen))""", 13)
tb(s, 7.0, 4.75, 5.95, 2.2, ["입력: CAD 좌표계(mm)의 범프 중심", "계산: 셀 입구 기준 솔버 좌표로 변환", "출력: 2D 유동 솔버의 셀 형상",
                             "결과: CAD 범프와 시뮬레이터 범프가 정확히 같은 위치"], 15, space=4)

# ───────────────────────── 9. 가상 검증 → 설계 개선
s = slide("가상 운전으로 찾아 고친 네 가지 설계")
img(s, V4("img/d_cycle.png"), 0.4, 1.0, 5.6, 3.3)
tb(s, 0.5, 4.45, 5.5, 2.4, "네 사례 모두 설계 → 가상 운전 → 원인 분석 → 하드웨어·소프트웨어 수정 → 재검증 순서로 진행하였다. "
   "디지털 트윈은 문제를 찾는 시험대이자, 고친 결과를 제작 전에 확인하는 검증 도구였다.", 16, line=1.12)
table(s, 6.2, 1.05, 6.75, [["사례", "가상 운전에서 찾은 문제", "설계 변경", "재검증 결과"],
                            ["범프 배열", "충전 느림, 보이드 2배", "72개 후보 비교, Ø0.8 mm·25 µm", "충전 −13 %, 보이드 −35 %"],
                            ["셀 열관리", "셀 면내 온도 차 8.4 °C", "2 mm Al 확산판, 단열 6 mm", "온도 차 0.42 °C"],
                            ["정밀 공급부", "첫 토출 1.62 s 지연", "예압 너트 + 예측 제동", "첫 토출 0.68 s"],
                            ["안전 회로", "MCU 정지 시 히터 차단 불가", "85 °C 리미터, 유량 스위치, 2채널 가드", "안전 체인 10/10 통과"]],
      [1.25, 1.8, 2.1, 1.6], 13, 1.05)

# ───────────────────────── 10. 최종 장비 전체 설계
s = slide("최종 장비 전체 설계")
img(s, V4("img/p_v2_labeled.png"), 0.4, 1.0, 8.2, 6.0)
tb(s, 8.8, 1.1, 4.2, 3.0, "알루미늄 프레임 위에 관찰 셀을 가운데 두고, 오른쪽 공급부가 개방 저장부를 보충한다. 위에서 카메라와 링 조명이 셀을 촬영하고, "
   "뒤쪽 제어함이 온도·공급·안전을 담당한다. 앞면은 투명 가드와 비상정지 버튼으로 작업자를 보호한다.", 16, line=1.12)
stat(s, 8.8, 4.2, 2.1, "120개", "부품 (가공 83, 구매 37)", 28)
stat(s, 10.9, 4.2, 2.1, "12종", "교체형 셀", 28)
stat(s, 8.8, 5.55, 2.1, "420×350×418", "장비 크기 (mm)", 20)
stat(s, 10.9, 5.55, 2.1, "20×20 mm", "관찰 영역", 24)

# ───────────────────────── 11. 조립도·분해도
s = slide("전체 조립도와 분해 조립도")
img(s, V4("img/w_d00_views.png"), 0.4, 1.0, 7.6, 4.9, "조립도 TF2-D00 (정면·평면·측면, 주요 조립 치수)")
img(s, V4("cap/explode_all.png"), 8.2, 1.0, 4.75, 3.1, "분해 조립 (시뮬레이터 분해 기능)")
tb(s, 8.2, 4.45, 4.75, 2.5, ["CAD 부품 쌍의 형상 교집합을 모두 계산해 초기 배치의 간섭 8건을 찾아 고쳤고, 의도하지 않은 간섭 0건을 확인하였다.",
   "셀 교체, 시린지 교체 등 정비 동선 6개가 모두 확보되었다. (CAD 기반 검사 결과)"], 15, line=1.1, space=8)

# ───────────────────────── 12. 관찰 셀
s = slide("관찰 셀 상세 설계")
img(s, REN("cell_cell_exploded.png"), 0.4, 1.0, 6.0, 4.3, "관찰 셀 분해 렌더")
img(s, V4("img/w_d01.png"), 6.6, 1.0, 6.35, 4.3, "셀 모듈 도면 TF2-D01")
table(s, 0.5, 5.6, 12.4, [["석영 상판", "스페이서", "범프 기판", "Al 확산판", "필름 히터", "단열판"],
                          ["칩 역할, 투명 관찰창", "두께로 간극 결정", "모사 범프 배열", "열을 고르게 퍼뜨림", "24 V, 30 W 가열", "아래로 새는 열 차단"]], None, 14, 0.5)

# ───────────────────────── 13. 교체형 범프 셀
s = slide("교체형 범프 셀 12종")
img(s, V4("img/w_substrate.png"), 0.4, 1.0, 5.6, 3.8, "범프 기판 부품도 (범프 좌표표 포함)")
img(s, V4("img/w_copt_c.png"), 6.2, 1.0, 6.75, 3.8, "최적 범프 셀 TF2-C-OPT (범프 30개, 단면)")
table(s, 0.5, 5.15, 6.2, [["간극", "배열"], ["100 / 200 / 300 µm", "평판 · 정렬 · 엇갈림 · 최적"]], [2.6, 3.6], 15, 0.45)
tb(s, 6.9, 5.1, 6.0, 1.9, "범프가 높으면 범프 위에 남는 틈이 좁아져 수지가 지나가기 어렵다. 최적 배열은 범프를 Ø1.3→0.8 mm, 높이 65→25 µm로 줄여 "
   "범프 위 틈을 35→75 µm로 넓혔다. 간극 3종 × 배열 4종 = 12종을 교체해 실습한다.", 16, line=1.12)

# ───────────────────────── 14. 정밀 공급
s = slide("정밀 공급 시스템")
img(s, V4("img/hero_pump.png"), 0.4, 1.0, 4.9, 3.6, "공급부 CAD")
img(s, V4("img/w_d02.png"), 5.4, 1.0, 7.55, 3.6, "공급부 조립도 TF2-D02 (축 높이 치수 체인)")
tb(s, 0.5, 4.9, 7.6, 2.1, ["NEMA17 스테퍼 모터가 리드 2 mm 스크루를 돌려 캐리지가 시린지 플런저를 민다. 시린지는 개방 저장부를 보충하고, 셀은 모세관력으로 수지를 끌어간다.",
   "백래시는 나사와 너트 사이의 작은 유격이다. 모터가 돌아도 유격만큼은 플런저가 움직이지 않아 첫 토출이 늦어진다."], 16, line=1.1, space=8)
stat(s, 8.4, 4.9, 2.3, "0.01→0.005", "백래시 입력값 (mm), 예압 너트", 24)
stat(s, 10.75, 4.9, 2.2, "1/16", "마이크로스텝 (0.000625 mm/step)", 24)
stat(s, 8.4, 6.0, 4.5, "토크 안전율 3.6", "가용 0.283 N·m / 필요 0.0786 N·m", 20)

# ───────────────────────── 15. 열·광학
s = slide("열관리, 광학 시스템, 구조 해석")
img(s, V4("img/f_fea_contours.png"), 0.4, 1.0, 7.3, 3.5, "CalculiX 열해석 온도 분포(왼쪽)와 구조해석 변위(오른쪽)")
img(s, REN("detail_optics.png"), 7.9, 1.0, 5.05, 3.5, "광학 모듈 CAD (카메라, 링 조명)")
tb(s, 0.5, 4.95, 6.3, 2.0, "히터 위에 2 mm 알루미늄 확산판을 넣어 65 °C 유지 시 관찰 영역 온도 차를 0.42 °C로 줄였다. 단열판을 3→6 mm로 두껍게 해 유지 전력이 "
   "4.72→4.29 W로 9 % 줄었다. 온도가 고르면 점도가 고르게 되어 선단이 기울지 않는다.", 15, line=1.1)
stat(s, 7.0, 4.95, 2.0, "0.42 °C", "관찰 영역 온도 차", 26)
stat(s, 9.1, 4.95, 2.0, "0.47 µm", "65 °C 간극 변화", 26)
stat(s, 11.1, 4.95, 1.9, "4 마커", "영상 정합 기준점", 26)

# ───────────────────────── 16. 전자회로·안전
s = slide("전자회로와 하드와이어 안전 시스템")
img(s, V4("img/d_safety.png"), 0.4, 1.0, 6.3, 3.3, "안전 체인 (두 채널이 모두 닫혀야 K1·K2 투입)")
img(s, FIG("spice_safety_final.png"), 6.9, 1.0, 6.05, 3.3, "ngspice 안전 체인 과도해석 (24 s, 10개 항목)")
tb(s, 0.5, 4.6, 7.0, 2.4, ["Raspberry Pi Pico가 PT100 변환기(MAX31865), 히터 MOSFET, 스테퍼 드라이버(DRV8825)를 제어한다. 비상정지·과열 차단은 소프트웨어와 독립된 하드와이어 회로다.",
   "비상정지 두 채널에 85 °C 온도 리미터와 냉각 유량 스위치를 넣고, 접촉기 K1·K2 접점이 용착되면 리셋을 거부한다. 가드는 2채널 역상 접점으로 감시한다."], 15, line=1.1, space=8)
stat(s, 7.8, 4.6, 2.5, "57 넷 · 44 부품", "KiCad 최종 회로", 22)
stat(s, 10.4, 4.6, 2.5, "10 / 10", "SPICE 안전 항목 통과", 28)
stat(s, 7.8, 5.85, 5.1, "규칙 검사 오류 0건, 오배선 5종 모두 검출", "자체 전기·안전 규칙 검사", 18)

# ───────────────────────── 17. 소프트웨어 구조
s = slide("소프트웨어 전체 구조")
table(s, 0.5, 1.05, 8.2, [["기능", "파일", "장비와의 연결"],
                          ["CAD 생성", "cad/assembly/model.py", "부품 120개 STEP·GLB"],
                          ["열 모델·온도 제어", "src/thermoflow/thermal_midterm.py", "히터, PT100"],
                          ["공급 모델", "src/thermoflow/supply_midterm.py", "모터, 리드스크루, 시린지"],
                          ["2D 유동 솔버", "src/thermoflow/hs2d.py", "셀 간극, 범프"],
                          ["영상 처리", "src/thermoflow/vision2.py", "카메라, 기준 마커"],
                          ["안전 감시", "src/thermoflow/safety_v2.py", "비상정지, 가드, 접촉기"],
                          ["최적화·추천", "src/thermoflow/optimize.py", "범프 배열, 공정 조건"],
                          ["브라우저 실행 루프", "simulator/src/app.js", "3D 장비 전체"],
                          ["정밀 계산 서버", "simulator/server.py", "0.25 mm 격자 재계산"]], [2.3, 3.9, 2.0], 13, 0.5)
tb(s, 9.0, 1.1, 3.95, 2.6, "물리 모델은 Python으로 만들고 검증하였다. 같은 식을 JavaScript로 옮겨 브라우저에서 실시간으로 돌린다. 두 구현은 같은 입력에서 결과를 비교해 일치를 확인하였다.", 16, line=1.12)
tb(s, 9.0, 3.9, 3.95, 3.0, [(("사용 기술", {"bold": True, "color": NAVY}),), "Python · NumPy · SciPy · OpenCV", "CadQuery · KiCad · ngspice · CalculiX",
                            "JavaScript · three.js · HTML/CSS · Web Worker", "pytest · Playwright"], 15, space=4)

# ───────────────────────── 18. 온도 제어
s = slide("온도 모델과 정밀 제어")
img(s, V4("img/c_temp.png"), 0.4, 1.0, 6.6, 3.4, "45→65 °C 설정 변경과 열손실 외란 응답 (시뮬레이션)")
code(s, 7.2, 1.0, 5.75, 3.4, "src/thermoflow/thermal_midterm.py", """
free = base_next + (a * self.xh).sum()
P_ff = clip((Ts - free) / ((1-a)*g).sum(), 0, 24)
self.Tf += af * (Tm - self.Tf)   # 측정 필터
self.Yf += af * (y_model - self.Yf)
e = self.Yf - self.Tf
v = P_ff + self.Kp * e + self.I
u = clip(v, 0.0, 30.0)           # 히터 30 W
self.I += (self.Ki*e + self.Kaw*(u-v)) * dt""", 13)
tb(s, 0.5, 4.75, 7.2, 2.2, ["기존 PI 제어는 오차가 생긴 뒤에야 출력을 바꾼다. 개선된 제어기는 2극 열 모델로 목표 온도에 필요한 전력을 먼저 계산해 넣고(피드포워드), "
   "모델과 측정값의 차이만 PI로 보정한다. 히터가 30 W에 묶인 동안 적분이 쌓이지 않게 막아 오버슈트가 없다."], 15, line=1.1)
stat(s, 7.9, 4.75, 2.5, "114→81 s", "정착 시간 (±0.5 °C)", 28)
stat(s, 10.5, 4.75, 2.5, "289→73 s", "외란 후 ±0.2 °C 복귀", 28)
tb(s, 7.9, 6.25, 5.1, 0.6, "센서 잡음 리플은 0.074→0.114 °C로 늘었으나 안정도 목표 ±0.5 °C 이내", 13, GREY)

# ───────────────────────── 19. 공급 제어
s = slide("공급 제어: 예측 제동 프라이밍")
code(s, 0.4, 1.0, 6.4, 3.4, "src/thermoflow/supply_midterm.py  run_supply()", """
vg = q / (60 * m.A)          # 목표 플런저 속도
brake = max(0, (m.speed**2 - vg**2)
              / (2 * m.accel))  # 감속 중 추가 압축
if m.force + m.stiffness*brake >= m.fs - 0.3:
    priming = False; qq = q   # 목표 유량으로 전환
else:
    qq = 100.0                # 빠르게 축력 형성""", 14)
img(s, V4("img/c_supply.png"), 7.0, 1.0, 5.95, 3.4, "누적 토출량(왼쪽)과 유량별 장시간 오차(오른쪽)")
tb(s, 0.5, 4.7, 7.6, 2.3, ["시린지 마개는 정지 마찰을 이길 만큼 축력이 쌓여야 움직인다. 처음에는 100 µL/min으로 빠르게 축력을 만들고, 감속하면서 더 눌릴 양까지 미리 더해 "
   "마찰 문턱에 닿는 순간 목표 유량으로 바꾼다.", "저장부 잔량이 30 µL 아래로 내려가면 부족량에 비례해 실제 공급 유량을 늘린다."], 15, line=1.1, space=8)
stat(s, 8.4, 4.7, 2.3, "1.62→0.68 s", "첫 토출 (25 µL/min)", 26)
stat(s, 10.75, 4.7, 2.2, "±0.2 %", "누적 오차 (1–100 µL/min)", 26)

# ───────────────────────── 20. 2D 유동
s = slide("2차원 모세관 유동 모델 (Hele-Shaw)")
img(s, FIG("flow_void_maps.png"), 0.4, 1.0, 6.6, 2.9, "200 µm 셀 최종 충전 상태: 평판, 정렬, 엇갈림 (노랑 수지, 보라 보이드)")
tb(s, 7.2, 1.0, 5.75, 0.6, "∇·( h³ / 12μ(T) ∇p ) = 0,   선단 p = −2γcosθ / h", 18, NAVY, True, font="Cambria Math")
tb(s, 7.2, 1.65, 5.75, 2.3, ["h: 국부 간극 (범프 위는 h − 범프 높이)", "μ(T): 온도에 따른 점도 (Arrhenius)", "p: 압력, γcosθ: 모세관력",
                             "선행 장비의 1차원 Washburn 식은 범프를 계산할 수 없었다. 2D 모델은 범프 사이로 갈라지는 선단과 갇힌 공기를 계산한다."], 15, space=4, line=1.08)
code(s, 0.4, 4.25, 6.6, 2.75, "src/thermoflow/hs2d.py", """
Gij = 2*gi*gj/(gi+gj)      # 면 컨덕턴스 (조화평균)
diag[k] += Gij[k]          # 충전 셀 사이
rhs[k] += Gij[k]*pfix[...] # 선단 p = -Pc
A = sp.csr_matrix((vals, (rows, cols)))
p = spla.spsolve(A.tocsc(), rhs)""", 14)
tb(s, 7.2, 4.3, 5.75, 2.7, "매 단계 압력을 풀어 선단 셀의 충전량을 늘리고, 충전되지 못한 채 둘러싸인 영역을 보이드로 분류한다. 평판 셀은 해석해와 0.000 % 이내로 일치했고, "
   "체적 오차는 최대 2.8×10⁻¹³로 질량이 보존된다.", 15, line=1.1)

# ───────────────────────── 21. 영상 처리
s = slide("영상 처리와 불량 검출")
img(s, V4("img/c_vision.png"), 0.4, 1.0, 6.4, 3.0, "조건별 선단 출력 비율과 오차 (합성 영상 검증)")
img(s, FIG("vision_defect_example.png"), 6.95, 1.0, 6.0, 3.0, "보이드 분류 예 (CAD 범프 마스크 적용)")
tb(s, 0.5, 4.3, 6.4, 2.7, ["기준 마커 4개로 영상을 정합하고, 행마다 수지(어두운 영역)의 끝을 찾아 중앙값으로 선단을 정한다. 선명도·대비로 신뢰도를 계산해 "
   "낮으면 출력을 멈추고, 0.2 s 이상 지속되면 보호 정지한다.", "추적한 선단 속도로 점도를 보정해 충전 시간 예측 오차를 22.4–24.3 %에서 0.5–3.0 %로 줄였다."], 14, line=1.08, space=6)
stat(s, 7.1, 4.3, 2.9, "46.0→97.6 %", "선단 출력 비율 (정상 조명)", 26)
stat(s, 10.1, 4.3, 2.85, "0.252→0.073", "평균 선단 오차 (mm)", 26)
stat(s, 7.1, 5.6, 5.8, "보이드 F1 0.778 (목표 0.90 미달)", "0.5 mm² 이상 보이드 94 % 검출, 미세 보이드는 고해상도 촬영으로 개선 예정", 20, NAVY)

# ───────────────────────── 22. 최적화·추천
s = slide("범프 배열 최적화와 공정 조건 추천")
img(s, V4("img/d_bumpopt.png"), 0.4, 1.0, 7.0, 3.6, "최적화 전후 비교 (상자 안은 독립 시드·조밀 격자 재계산)")
img(s, V4("cap/rec_custom.png"), 7.6, 1.0, 5.35, 3.6, "공정 조건 추천 화면")
tb(s, 0.5, 4.85, 6.9, 2.1, "범프 배열·지름·피치·높이를 바꾼 72개 후보를 2D 솔버로 계산해 충전 시간, 보이드 면적률, 선단 비대칭을 함께 평가하였다. 공정 추천은 온도·간극·유량·저장량·셀의 "
   "360개 조합 중 보이드·온도·수지량 제약을 만족하는 가장 짧은 사이클을 찾는다.", 15, line=1.1)
stat(s, 7.6, 4.85, 2.6, "32.7→28.6 s", "충전 시간 (독립 재계산)", 26)
stat(s, 10.3, 4.85, 2.6, "3.56→2.32 %", "보이드 면적률", 26)
stat(s, 7.6, 6.1, 5.3, "360개 중 244개 조건이 기본 제약 만족", "", 18, NAVY)

# ───────────────────────── 23. 안전 감시
s = slide("안전 감시와 오류 처리")
flow(s, 0.5, 1.1, ["전원 투입", "자가진단", "대기", "예열", "안정", "프라이밍", "공급", "충전 완료"], w=1.32, h=0.7, gap=0.25, size=14)
box(s, 4.6, 2.15, 4.2, 0.6, RGBColor(0xF7, 0xE4, 0xE1), RED)
tb(s, 4.6, 2.2, 4.2, 0.5, "고장 → 보호 정지 (출력 차단)", 16, RED, True, align=PP_ALIGN.CENTER)
code(s, 0.4, 3.05, 6.6, 3.95, "src/thermoflow/safety_v2.py  Supervisor.step()", """
if self.state != "FAULT" and codes:
    self.latched = list(codes)
    self.root = root_cause(self.latched)
    self.go(t, "FAULT")       # 히터·모터 차단
if self.state == "FAULT":
    # 0.5 s 동안 함께 난 고장도 기록
    ...
    if rise_r and t - self.good_since >= 1.5 \\
       and s["edm_ok"]:       # 접점 용착 아님
        self.go(t, "IDLE")    # 감시형 리셋""", 13)
img(s, V4("img/s_faults.png"), 7.2, 3.0, 5.75, 2.5, "냉각 팬 정지 주입: 보호 정지와 근본 원인 표시")
tb(s, 7.2, 5.85, 3.0, 1.1, "냉각 팬, 온도 센서, 카메라 가림, 가드, 모터, 비상정지, 접촉기 용착", 13, GREY)
stat(s, 10.3, 5.75, 2.65, "37→42 / 42", "가상 고장 시나리오 감지", 24)

# ───────────────────────── 24. 3D 시뮬레이터
s = slide("통합 3D 시뮬레이터 구현")
img(s, V4("img/s_ui.png"), 0.4, 1.0, 8.4, 5.3)
tb(s, 9.0, 1.1, 3.95, 5.8, ["CAD 부품 120개를 GLB로 변환해 three.js로 그린다. 메시 이름이 BOM 부품 ID와 같아 부품을 클릭하면 재질·크기·도면 번호가 나온다.",
   "회전·확대, 분해, 투시 모드를 지원하고, 시린지 캐리지와 히터 표시처럼 움직이는 부분은 계산 결과에 따라 바뀐다.",
   "화면 뒤에서는 열·공급·유동·영상·안전 모델이 함께 돌아간다. 3D 애니메이션이 아니라 계산으로 움직이는 가상 장비다."], 15, line=1.1, space=10)

# ───────────────────────── 25. 작동 과정
s = slide("START를 누르면 일어나는 계산")
img(s, V4("img/d_exec.png"), 0.4, 1.0, 6.4, 3.2)
code(s, 6.95, 1.0, 6.0, 3.2, "simulator/src/app.js  tick()", """
const o = S.sup.step(S.t, dt, inputs()); // 안전 판정
if (o.heater) P = S.ctrl.update(Tset, Tm, dt);
S.plant.step(P, dt);                     // 열
if (o.motor) Qcmd = S.c.Q;               // 공급
S.V += Qs * dt / 60;                     // 저장부
const r = S.flow.step(S.plant.Tc, S.V, Qs, rem);
S.V -= r.Qcell * r.dt / 60;              // 2D 유동""", 13)
for i, (p, c) in enumerate([("cap/preheat_3d.png", "예열"), ("cap/priming_3d.png", "프라이밍"), ("cap/disp_early_3d.png", "충전 초기"), ("cap/disp_late_3d.png", "충전 중"), ("cap/done_right.png", "충전 완료")]):
    img(s, V4(p), 0.45 + i * 2.5, 4.45, 2.35, 1.75, c)
tb(s, 0.5, 6.6, 12.4, 0.5, "브라우저는 0.4 mm 격자로 실시간 계산하고, Python 정밀 계산은 같은 조건을 0.25 mm 격자로 다시 계산한다 (13.39 s 대 13.55 s).", 14, GREY)

# ───────────────────────── 26. 시연 영상
s = slide("최종 시뮬레이션 영상")
mv = os.path.join(HERE, "Presentation_Demonstration.mp4")
s.shapes.add_movie(mv, Inches(0.9), Inches(1.0), Inches(9.3), Inches(5.23), poster_frame_image=LOC("clip_poster.png"), mime_type="video/mp4")
tb(s, 10.4, 1.1, 2.6, 5.5, ["발표용 58초 편집본", "장비 구조 → 분해 → 정상 운전 → 고장 보호 정지", "클릭하면 재생된다.",
                             "전체 영상(3분 57초)은 실험 A–E와 공정 추천까지 포함한다."], 15, line=1.1, space=10)

# ───────────────────────── 27. 라이브 시연
s = slide("통합 3D 시뮬레이터 라이브 시연")
img(s, V4("cap/done_full.png"), 0.4, 1.0, 7.6, 4.6, link="Simulator/ThermoFlow2_Simulator.html")
tb(s, 0.5, 5.75, 7.5, 1.2, [(("▶ 시뮬레이터 실행: ", {"bold": True}), ("Simulator/ThermoFlow2_Simulator.html", {"link": "Simulator/ThermoFlow2_Simulator.html", "color": TEAL})),
                            "설치·인터넷 없이 HTML 파일 하나로 실행된다. 실행이 막히면 앞 장의 영상을 사용한다."], 15)
tb(s, 8.3, 1.1, 4.65, 5.8, [(("시연 순서", {"bold": True, "color": NAVY, "size": 19}),),
                            "1. 장비 회전, 부품 클릭, 분해 슬라이더", "2. 간극 200 µm, 범프 셀, 45 °C, 25 µL/min 적용",
                            "3. START → 예열 → 프라이밍 → 공급", "4. 선단과 보이드, 그래프 확인",
                            "5. 고장 주입에서 냉각 팬 정지 체크 → 보호 정지와 원인 표시", "6. 고장 해제 → RESET → 대기 복귀"], 16, space=9)

# ───────────────────────── 28. 공정 실습 홈페이지
s = slide("온라인 공정 실습 홈페이지")
img(s, V4("cap/hp_c_lab.png"), 0.4, 1.0, 7.4, 4.4, "공정 조건 실습실 (조건 입력, 2D 충전 지도, 결과 지표)")
img(s, V4("cap/hp_c_batch.png"), 8.0, 1.0, 4.95, 2.6, "여러 조건 묶음 실행과 비교")
tb(s, 8.0, 3.85, 4.95, 2.4, "통합 3D 시뮬레이터가 장비 운전·고장 대응까지 다루는 가상 장비라면, 홈페이지는 공정 조건과 충전 결과의 관계를 반복 탐구하는 실습 도구다. "
   "HTML·CSS·JavaScript 정적 페이지이며 계산은 Web Worker에서 돌린다.", 15, line=1.1)
tb(s, 0.5, 5.8, 12.4, 1.1, [(("▶ 홈페이지: ", {"bold": True}), (LAB, {"link": LAB, "color": TEAL})),
                            "Python 결과와 48개 조건 비교: 충전 완료 48/48, 충전 시간 차이 중앙값 2.7 % (최대 4.2 %), 보이드 차이 최대 0.60 %p"], 15)

# ───────────────────────── 29. 학생 실험
s = slide("학생용 가상 실험 A–E")
for i, (p, c) in enumerate([("expA_crop.png", "A 간극"), ("expB_crop.png", "B 온도"), ("expC_crop.png", "C 공급 부족"), ("expD_crop.png", "D 영상 오류·안전"), ("expE_crop.png", "E 범프 배열")]):
    img(s, LOC(p), 0.45 + i * 2.5, 0.95, 2.35, 2.35, c)
table(s, 0.5, 3.75, 12.4, [["실험", "바꾸는 조건", "관찰 내용"],
                           ["A", "간극 100/200/300 µm", "간극이 두 배면 충전 시간 약 절반"],
                           ["B", "온도 35/45/55/65 °C", "온도↑ → 점도↓ → 충전 빨라짐"],
                           ["C", "저장량 225/65 µL × 유량 1/25 µL/min", "공급이 흡입을 못 따라가면 충전이 공급 유량에 묶임"],
                           ["D", "공급 중 카메라 가림, 가드 채널 이상", "출력 보류 후 보호 정지, 원인 표시"],
                           ["E", "평판·정렬·엇갈림·최적 배열", "범프에 의한 충전 지연과 보이드 비교"]], [0.9, 4.6, 6.9], 14, 0.45)
tb(s, 0.5, 6.55, 12.4, 0.5, "학생은 결과를 먼저 예측해 입력하고, 실행 후 예측·결과·오차를 표와 그래프로 비교한다.", 15, GREY)

# ───────────────────────── 30. 통합 검증
s = slide("통합 성능 검증")
table(s, 0.5, 1.05, 7.6, [["검증", "확인한 것", "결과"],
                          ["선행 장비 재현", "기준선이 중간고사 기록과 같은가", "정착 114 s, 24조건 18/6"],
                          ["유동 해석해 비교", "2D 솔버가 이론값과 같은가", "13.436 s 대 13.436 s"],
                          ["시간·격자 수렴", "계산 간격에 결과가 흔들리지 않나", "변화 0.032 % 이하"],
                          ["질량 보존", "수지 체적이 새지 않나", "오차 2.8×10⁻¹³"],
                          ["Python–JavaScript", "두 구현이 같은 답을 내나", "18개 비교 통과"],
                          ["자동 시험", "기능별 회귀 시험", "33개 통과"],
                          ["배포본 실행", "다른 환경에서 압축 해제 후 동작", "19/19 통과"],
                          ["홈페이지 엔진", "Python 결과와 일치하나", "48조건, 차이 최대 4.2 %"]], [2.1, 3.2, 2.3], 13, 0.52)
img(s, FIG("flow_model_verification.png"), 8.3, 1.0, 4.65, 3.2, "유동 솔버 시간·격자 수렴과 체적 보존")
tb(s, 8.3, 4.6, 4.65, 2.4, "성능 결과는 디지털 트윈 시뮬레이션으로 산출하였다. 모델 자체가 맞는지, 두 구현이 같은지, 배포본이 독립 환경에서 도는지를 단계별로 확인한 뒤 성능을 비교하였다.", 15, line=1.1)

# ───────────────────────── 31. 개선 전후
s = slide("개선 전후 성능 비교")
bar(s, 0.4, 1.0, 4.2, 2.9, ["정착", "외란 복귀"], [("선행 장비", (114, 289)), ("개선 장비", (81, 73))], "온도 제어 (s)", fmt='0')
bar(s, 4.65, 1.0, 4.2, 2.9, ["24조건 완료", ], [("선행 장비", (18,)), ("개선 장비", (24,))], "충전 완료 조건 수 (/24)", fmt='0')
bar(s, 8.9, 1.0, 4.1, 2.9, ["정상 조명"], [("선행 장비", (46.0,)), ("개선 장비", (97.6,))], "영상 선단 출력 (%)", fmt='0.0')
table(s, 0.5, 4.15, 12.4, [["항목", "선행 장비", "개선 장비", "비교 조건"],
                           ["첫 토출 시간", "1.62 s", "0.68 s", "25 µL/min, 같은 공급 모델"],
                           ["공통 18조건 평균 사이클", "254.6 s (기록값)", "133.1 s", "같은 모델 재계산은 235.4 s → 133.1 s"],
                           ["고장 감지", "37/42", "42/42", "가상 고장 시나리오 42종"],
                           ["목표 달성", "최초 목표 12개 중 11개", "추가 목표 11개 중 11개", "미달: 보이드 검출 F1 0.778 (목표 0.90)"]], [3.0, 2.6, 2.6, 4.2], 14, 0.45)
tb(s, 0.5, 6.5, 12.4, 0.5, "24조건 완료 증가에는 공급 부족 피드백으로 실제 공급 유량을 늘린 효과가 포함된다.", 13, GREY)

# ───────────────────────── 32. 트러블슈팅
s = slide("트러블슈팅: 발견 → 원인 → 개선 → 재검증")
table(s, 0.5, 1.05, 12.4, [["문제", "원인", "개선", "재검증"],
                           ["CAD 간섭 8건, 셀 인출 동선 충돌", "초기 배치", "배치 수정, 좌표 치수 자동 기입", "간섭 0건, 정비 6/6"],
                           ["셀 충전 체적이 저장부 유출보다 4.7–7.3 % 큼", "빈 선단 격자의 계산상 역류", "그 단계에서 격자 차단 후 압력 재계산", "체적 오차 0.0004 %"],
                           ["예열 정착 지연", "히터 포화 중 적분 누적", "모델 피드포워드 + 적분 누적 방지", "114 → 81 s"],
                           ["첫 토출 지연", "백래시와 정지 마찰", "예압 너트 + 예측 제동", "1.62 → 0.68 s"],
                           ["1 µL/min에서 충전 중단", "흡입량 > 공급량, 저장부 고갈", "잔량 기반 공급 피드백", "24/24 완료"],
                           ["가드 단일 채널은 지락 구분 불가", "한 접점만 감시", "2채널 역상 접점, 0.1 s 불일치 판정", "가드 고장 검출"],
                           ["반사광에서 선단 오출력", "밝기 임계값 흔들림", "신뢰도 정규화, 반사광 감지", "1 mm 이상 오출력 0건"]],
      [3.6, 2.9, 3.4, 2.5], 14, 0.62)
tb(s, 0.5, 6.15, 12.4, 0.8, "모든 사례는 GitHub Issue·Pull Request와 개발 기록에 남아 있으며, README의 문제 해결 기록 표에 정리하였다.", 15, GREY)

# ───────────────────────── 33. GitHub 저장소
s = slide("GitHub 저장소")
img(s, LOC("gh_readme.png"), 0.4, 1.0, 6.6, 4.55, "README: 장비 개요, 제어 로직, 문제 해결 기록, 실행 방법", link=REPO)
table(s, 7.2, 1.0, 5.75, [["폴더", "내용"], ["cad/", "CAD 생성 스크립트, STEP·GLB, 렌더"], ["drawings/", "도면 24장 (PDF·SVG·DXF), BOM"],
                          ["electronics/", "KiCad 회로, 배선도, SPICE"], ["src/thermoflow/", "물리 모델·제어·영상·안전 (Python)"],
                          ["simulator/", "통합 3D 시뮬레이터"], ["validation/", "검증 스크립트, CSV, 그래프"], ["tests/", "자동 시험 33개"],
                          ["docs/", "보고서, 설계서, 매뉴얼, 홈페이지"]], [1.9, 3.85], 14, 0.46)
tb(s, 0.5, 6.0, 12.4, 0.9, [(("▶ ", {"bold": True}), (REPO, {"link": REPO, "color": TEAL})),
                            "설계 도면, 소스 코드, 시뮬레이션 파일과 검증 데이터를 한 저장소에서 폴더별로 관리한다."], 16, space=6)

# ───────────────────────── 34. 버전 관리
s = slide("버전 관리와 개발 과정")
flow(s, 0.5, 1.05, ["Issue 등록", "기능별 Branch", "Commit", "Pull Request", "검토·테스트", "main 병합"], w=1.8, h=0.7, gap=0.32, size=15)
table(s, 0.5, 2.05, 7.0, [["PR", "내용", "상태"],
                          ["#14", "Issue #1: 선행 장비 기준선 재보정, 온도 제어기 재튜닝", "12/8 병합"],
                          ["#21", "Issue #2: 중간고사 24조건 18/6 재현", "12/8 병합"],
                          ["#22", "인터페이스와 하드웨어 설계 입력 반영", "12/8 병합"],
                          ["#23", "하드웨어 설계·해석·영상·통합 비교·시뮬레이터", "12/8 병합"],
                          ["#24", "영상 기반 점도 보정, 시연 영상, 보고서", "12/8 병합"],
                          ["#25", "최종 산출물 정리", "12/9 병합"],
                          ["#26–28", "보고서 재작성, 홈페이지 탭, README 보강", "검토 중"]], [0.8, 4.9, 1.3], 13, 0.47)
img(s, LOC("gh_readme_trouble.png"), 7.7, 2.0, 5.25, 3.85, "README 문제 해결 기록 (Issue·PR 번호 연결)")
tb(s, 0.5, 6.0, 12.4, 1.0, "Issue 18건 중 17건 완료, PR 10건 중 7건 병합, main 커밋 44개. 각 PR에는 변경 요약, 검증 명령, 결과 수치를 적었다. "
   "PR 검토는 AI 코드 검토 도구로 수행했고, 사람 리뷰어의 승인 기록은 없다.", 15, line=1.1)

# ───────────────────────── 35. 최종 산출물
s = slide("최종 산출물: 실무형 포트폴리오")
for i, (p, t, items) in enumerate([(V4("img/w_d00_views.png"), "① 장비 하드웨어 설계도면", "CAD 120개 부품, 조립도·분해도, 부품도 20장, 회로도·배선도, BOM"),
                                   (V4("img/s_steps.png"), "② 소스 코드", "Python 물리 모델·제어·영상·유동 솔버·최적화·안전, JavaScript 시뮬레이터"),
                                   (V4("cap/hp_c_lab.png"), "③ 시뮬레이션 영상·실행 파일", "통합 3D 시뮬레이터, 공정 실습 홈페이지, 시연 MP4, 검증 CSV·그래프")]):
    x = 0.45 + i * 4.18
    img(s, p, x, 1.05, 3.95, 3.0)
    tb(s, x, 4.2, 3.95, 0.45, t, 19, NAVY, True)
    tb(s, x, 4.7, 3.95, 1.1, items, 14, DARK, line=1.08)
tb(s, 0.5, 6.0, 12.4, 1.0, "직접 설계하고 실제로 실행되는 결과물이다. 기술 보고서, 설계서 7권, 학생 실습 매뉴얼, GitHub 저장소가 함께 제공되어 반도체 장비 개발 포트폴리오로 바로 쓸 수 있다.", 16, line=1.1)

# ───────────────────────── 36. 결론
s = slide("결론")
img(s, V4("img/hero_iso.png"), 0.4, 1.0, 4.1, 3.2)
img(s, V4("cap/done_full.png"), 4.6, 1.0, 4.1, 3.2)
img(s, V4("img/w_d02.png"), 8.8, 1.0, 4.15, 3.2)
tb(s, 0.5, 4.45, 12.4, 2.5, ["중간고사 장비를 바탕으로 하드웨어를 고도화하고, 같은 설계 데이터로 실제 실행되는 가상 장비를 만들었다. 가상 운전으로 범프 배열, 셀 열관리, 공급부, 안전 회로의 문제를 "
   "제작 전에 찾아 고쳤고, 그 결과를 제작 도면과 BOM에 반영하였다.",
   "CAD·도면, 소스 코드, 시뮬레이션과 검증 데이터를 하나의 개발 흐름으로 연결한 것이 이번 프로젝트의 의미이다. 다음 단계는 시작품을 제작해 측정값으로 모델을 보정하고, "
   "센서 데이터를 실시간으로 연동하는 것이다."], 17, line=1.15, space=10)

out = os.path.join(HERE, "ThermoFlow2_Final_Presentation.pptx"); prs.save(out); print("slides", N[0], out)
