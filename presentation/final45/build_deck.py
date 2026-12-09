"""ThermoFlow-EDU 2.0 최종 발표 자료 (48장, 16:9, Pretendard + JetBrains Mono).
실행: python presentation/final45/build_deck.py  → presentation/final45/ThermoFlow2_Final_Presentation.pptx"""
import os, csv, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from lxml import etree
from PIL import Image
from pygments.lexers import PythonLexer, JavascriptLexer, JsonLexer
from pygments.token import Token

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = os.path.dirname(os.path.abspath(__file__))
V4 = lambda p: os.path.join(R, "docs/report/v4", p)
FIG = lambda p: os.path.join(R, "validation/figures", p)
REN = lambda p: os.path.join(R, "cad/assembly/render", p)
A = lambda p: os.path.join(H, "a", p)
OLD = lambda p: os.path.join(R, "presentation/final", p)
RES = lambda p: os.path.join(R, "validation/results", p)

F = "Pretendard"; MONO = "JetBrains Mono"
INK = RGBColor(0x1B, 0x24, 0x30); BODY = RGBColor(0x33, 0x3B, 0x46); MUTE = RGBColor(0x6B, 0x74, 0x80)
NAVY = RGBColor(0x1E, 0x3A, 0x5F); TEAL = RGBColor(0x17, 0x6E, 0x73); OLDC = RGBColor(0xA3, 0xAA, 0xB3)
RULE = RGBColor(0xD5, 0xDA, 0xE0); PAPER = RGBColor(0xF4, 0xF6, 0xF8); WHITE = RGBColor(255, 255, 255)
WARN = RGBColor(0xA8, 0x4B, 0x2F)
REPO = "https://github.com/lkj060510-web/ThermoFlow-EDU-2.0"
LAB = "https://claude.ai/artifact/Xvbr2jUyMfFSHAhWeqhQHg#lab"
SIM = "https://claude.ai/artifact/PoarW4fjXHxJCZ9HLp4HND"
CH = ["프로젝트 개요 및 개발 배경", "디지털 트윈 기반 통합 설계", "하드웨어 상세 설계", "물리 모델 및 소프트웨어 개발",
      "통합 시뮬레이터 및 공정 실습", "성능 검증 및 설계 개선", "개발 관리 및 최종 산출물"]

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BL = prs.slide_layouts[6]; N = [0]; CUR = [0]


# ───────────────────────── 기본 도구
def tb(s, x, y, w, h, paras, size=16, color=BODY, bold=False, align=None, font=F, anchor=None, space=6, line=1.18, name=None):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = t.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02); tf.margin_top = tf.margin_bottom = Inches(0.01)
    if anchor: tf.vertical_anchor = anchor
    if not isinstance(paras, list): paras = [paras]
    for i, p_ in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        segs = [(p_, {})] if isinstance(p_, str) else p_
        for txt, o in segs:
            r = p.add_run(); r.text = txt; f = r.font; f.name = o.get("font", font); f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold); f.color.rgb = o.get("color", color)
            if o.get("link"): r.hyperlink.address = o["link"]
        p.space_after = Pt(space); p.line_spacing = line
        if align: p.alignment = align
    if name: t.name = name
    return t


def B(t, c=None): return (t, {"bold": True, **({"color": c} if c else {})})


def slide(title, sub=None):
    s = prs.slides.add_slide(BL); N[0] += 1
    if title:
        tb(s, 0.6, 0.28, 10, 0.3, f"{CUR[0]:02d}  {CH[CUR[0]-1]}", 11, TEAL, True)
        tb(s, 0.6, 0.55, 12.1, 0.7, title, 28, INK, True, line=1.0)
    tb(s, 12.2, 7.08, 0.75, 0.25, str(N[0]), 10, MUTE, align=PP_ALIGN.RIGHT)
    return s


def lead(s, text, y=1.3, w=12.1, x=0.6, size=16, h=1.0):
    return tb(s, x, y, w, h, text, size, BODY, line=1.22)


def img(s, path, x, y, w, h, cap=None, link=None, align="c", border=False):
    im = Image.open(path); iw, ih = im.size; r = min(w / iw, h / ih); ww, hh = iw * r, ih * r
    xx = x + (w - ww) / 2 if align == "c" else x; yy = y + (h - hh) / 2
    p = s.shapes.add_picture(path, Inches(xx), Inches(yy), Inches(ww), Inches(hh))
    if border: p.line.color.rgb = RULE; p.line.width = Pt(0.75)
    if link: p.click_action.hyperlink.address = link
    if cap: tb(s, xx, yy + hh + 0.05, max(ww, 2.2), 0.3, cap, 11, MUTE)
    return p


def rect(s, x, y, w, h, fill=PAPER, line=None, lw=0.75):
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None: b.fill.background()
    else: b.fill.solid(); b.fill.fore_color.rgb = fill
    if line: b.line.color.rgb = line; b.line.width = Pt(lw)
    else: b.line.fill.background()
    b.shadow.inherit = False
    return b


def hline(s, x, y, w, color=RULE, wt=0.75):
    return rect(s, x, y, w, max(wt, 0.5) / 72, color)


def arrow(s, x1, y1, x2, y2, color=MUTE, wt=1.5):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)); c.line.color.rgb = color; c.line.width = Pt(wt)
    c.line._get_or_add_ln().append(etree.fromstring('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" type="triangle" w="med" len="med"/>'))
    return c


def stat(s, x, y, w, val, lab, size=30, col=NAVY, lsize=12):
    tb(s, x, y, w, 0.55, val, size, col, True, line=1.0)
    tb(s, x, y + size / 72 + 0.12, w, 0.6, lab, lsize, MUTE, line=1.1)


def note(s, x, y, w, head, text, size=14):
    hline(s, x, y, w, TEAL, 1.25)
    tb(s, x, y + 0.08, w, 0.3, head, 12, TEAL, True)
    tb(s, x, y + 0.38, w, 1.6, text, size, BODY, line=1.18)


def eq(s, x, y, w, parts, size=16):
    t = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(0.45)); tf = t.text_frame; tf.word_wrap = False
    tf.margin_left = tf.margin_right = Inches(0.02); p = tf.paragraphs[0]
    for txt, sub in parts:
        r = p.add_run(); r.text = txt; r.font.name = F; r.font.size = Pt(size); r.font.color.rgb = NAVY; r.font.bold = False
        if sub: r.font._rPr.set("baseline", "-25000")
    return t


# ───────────────────────── 표: 가로선 중심
def _border(cell, side, color=None, w=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    tag = {"L": "a:lnL", "R": "a:lnR", "T": "a:lnT", "B": "a:lnB"}[side]
    for e in tcPr.findall(qn(tag)): tcPr.remove(e)
    ln = etree.SubElement(tcPr, qn(tag), w=str(int(w * 12700)))
    if color is None:
        etree.SubElement(ln, qn("a:noFill"))
    else:
        sf = etree.SubElement(ln, qn("a:solidFill")); etree.SubElement(sf, qn("a:srgbClr"), val=str(color))


def table(s, x, y, w, rows, colw, size=13, rowh=0.36, align=None, bold_cells=(), hl_col=None, head=True):
    nr, nc = len(rows), len(rows[0])
    gf = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr))
    tbl = gf.table
    tblPr = gf._element.graphic.graphicData.tbl.tblPr
    tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None: sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for i, cw in enumerate(colw): tbl.columns[i].width = Inches(cw)
    for i in range(nr): tbl.rows[i].height = Inches(rowh)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j); c.text = ""; tf = c.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]; r = p.add_run(); r.text = str(v); f = r.font; f.name = F
            ishead = head and i == 0
            f.size = Pt(size - (1 if ishead else 0)); f.bold = ishead or (i, j) in bold_cells
            f.color.rgb = NAVY if ishead else (TEAL if hl_col is not None and j == hl_col and i > 0 else INK if j == 0 else BODY)
            if hl_col is not None and j == hl_col and i > 0: f.bold = True
            a = (align[j] if align else ("l" if j == 0 else "l"))
            p.alignment = {"l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT, "c": PP_ALIGN.CENTER}[a]
            c.fill.background(); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.margin_left = Inches(0.08); c.margin_right = Inches(0.08); c.margin_top = Inches(0.03); c.margin_bottom = Inches(0.03)
            _border(c, "L"); _border(c, "R")
            _border(c, "T", NAVY if i == 0 else None, 1.25 if i == 0 else 0)
            _border(c, "B", NAVY if (ishead or i == nr - 1) else RULE, 1.0 if (ishead or i == nr - 1) else 0.5)
    return tbl


# ───────────────────────── 코드 블록 (구문 강조)
TOK = {Token.Keyword: RGBColor(0x8A, 0x3F, 0xA0), Token.Name.Function: RGBColor(0x1E, 0x5A, 0x9C), Token.Name.Class: RGBColor(0x1E, 0x5A, 0x9C),
       Token.Literal.Number: RGBColor(0xB0, 0x5A, 0x14), Token.Literal.String: RGBColor(0x2E, 0x7D, 0x32), Token.Comment: RGBColor(0x8A, 0x93, 0x9E),
       Token.Name.Builtin: RGBColor(0x0E, 0x6E, 0x73), Token.Operator.Word: RGBColor(0x8A, 0x3F, 0xA0)}


def _tcolor(tt):
    while tt is not None:
        if tt in TOK: return TOK[tt]
        tt = tt.parent
    return INK


def code(s, x, y, w, h, path, src, lang="py", size=11, role=None):
    rect(s, x, y, w, h, RGBColor(0xF6, 0xF7, 0xF9), RULE)
    tb(s, x + 0.12, y + 0.07, w - 0.24, 0.28, path, 10.5, TEAL, True, font=MONO)
    lex = {"py": PythonLexer, "js": JavascriptLexer, "json": JsonLexer}[lang](stripnl=False)
    t = s.shapes.add_textbox(Inches(x + 0.12), Inches(y + 0.36), Inches(w - 0.2), Inches(h - 0.42)); tf = t.text_frame; tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = src.strip("\n").split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.line_spacing = 1.08; p.space_after = Pt(0)
        for tt, val in lex.get_tokens(ln):
            val = val.replace("\n", "")
            if not val: continue
            r = p.add_run(); r.text = val; r.font.name = MONO; r.font.size = Pt(size); r.font.color.rgb = _tcolor(tt)
    if role:
        tb(s, x, y + h + 0.05, w, 0.5, role, 11.5, MUTE, line=1.1)


# ───────────────────────── 차트
def bar(s, x, y, w, h, cats, series, title, unit=None, fmt='0.0', size=11, colors=(OLDC, NAVY), legend=True, horiz=False, maxv=None):
    cd = CategoryChartData(); cd.categories = cats
    for nm, vals in series: cd.add_series(nm, vals)
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED if horiz else XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.font.name = F; ch.font.size = Pt(size); ch.font.color.rgb = BODY
    ch.has_title = True; ch.chart_title.text_frame.text = title
    r0 = ch.chart_title.text_frame.paragraphs[0].runs[0]; r0.font.size = Pt(13); r0.font.bold = True; r0.font.color.rgb = INK; r0.font.name = F
    ch.has_legend = legend and len(series) > 1
    if ch.has_legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(size)
    va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = RGBColor(0xE6, 0xE9, 0xED)
    va.format.line.fill.background(); va.tick_labels.font.size = Pt(size - 1); va.tick_labels.font.color.rgb = MUTE
    if maxv: va.maximum_scale = maxv
    va.minimum_scale = 0
    ca = ch.category_axis; ca.tick_labels.font.size = Pt(size); ca.format.line.color.rgb = RULE; ca.has_major_gridlines = False
    if unit:
        va.has_title = True; va.axis_title.text_frame.text = unit
        rr = va.axis_title.text_frame.paragraphs[0].runs[0]; rr.font.size = Pt(size - 1); rr.font.bold = False; rr.font.color.rgb = MUTE
    pl = ch.plots[0]; pl.gap_width = 70; pl.overlap = -10; pl.has_data_labels = True
    dl = pl.data_labels; dl.font.size = Pt(size); dl.number_format = fmt; dl.number_format_is_linked = False; dl.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, se in enumerate(pl.series):
        se.format.fill.solid(); se.format.fill.fore_color.rgb = colors[i % len(colors)]
    return ch


# ───────────────────────── 챕터 간지
def divider(n, items, image, cap=None):
    CUR[0] = n
    s = prs.slides.add_slide(BL); N[0] += 1
    rect(s, 0, 0, 5.6, 7.5, PAPER)
    tb(s, 0.8, 1.6, 4.5, 1.2, f"{n:02d}", 72, TEAL, True, line=1.0)
    tb(s, 0.8, 2.95, 4.6, 1.3, CH[n - 1], 32, INK, True, line=1.1)
    hline(s, 0.8, 4.35, 0.9, TEAL, 2)
    tb(s, 0.8, 4.6, 4.5, 2, items, 17, BODY, space=8)
    img(s, image, 5.9, 0.6, 7.1, 6.3)
    if cap: tb(s, 5.9, 6.75, 6.2, 0.3, cap, 11, MUTE, align=PP_ALIGN.RIGHT)
    tb(s, 12.2, 7.08, 0.75, 0.25, str(N[0]), 10, MUTE, align=PP_ALIGN.RIGHT)
    return s


# ══════════════════════════════════════════════ 01 프로젝트 개요 및 개발 배경
CUR[0] = 1
# 1 표지
s = prs.slides.add_slide(BL); N[0] += 1
img(s, V4("img/hero_iso.png"), 7.0, 0.6, 6.0, 6.3)
tb(s, 0.8, 2.35, 6.2, 0.9, "ThermoFlow-EDU 2.0", 40, INK, True, line=1.0)
tb(s, 0.8, 3.35, 5.6, 0.6, "모세관 언더필 교육용 장비 설계", 24, NAVY, line=1.0)
hline(s, 0.8, 4.25, 0.9, TEAL, 2)
tb(s, 0.8, 4.5, 5.6, 0.5, "20251253  이경진", 18, BODY, True)

# 2 프로젝트 개요
s = slide("프로젝트 개요")
lead(s, ["본 프로젝트는 반도체 패키징의 모세관 언더필 공정을 학생이 예측하고 관찰하는 교육용 장비를 설계한 것이다. 중간고사에서 설계한 선행 장비 ThermoFlow-EDU 1.0을 출발점으로 삼아 하드웨어를 고도화하였다.",
         "장비의 CAD 형상, 물리 모델, 제어 알고리즘을 하나의 설계 데이터로 연결해 실제로 실행되는 디지털 트윈 시뮬레이터를 구현하였고, 가상 운전 결과를 하드웨어 상세 설계와 제작 도면에 반영하였다."], h=1.4)
for i, (p, t, d) in enumerate([(V4("img/hero_front.png"), "교육용 하드웨어 장비", "부품 120개 CAD와 STEP, 교체형 관찰 셀 12종, 하드와이어 안전 회로"),
                               (V4("cap/done_full.png"), "시뮬레이션 소프트웨어", "Python 물리 모델과 제어, 통합 3D 시뮬레이터, 온라인 공정 실습 홈페이지"),
                               (A("ga_front.png"), "상세 설계 도면과 데이터", "제작 도면 24장, BOM 120행, 회로도·배선도, 해석과 검증 데이터")]):
    x = 0.6 + i * 4.12
    img(s, p, x, 2.95, 3.9, 2.6, border=(i == 2))
    tb(s, x, 5.72, 3.9, 0.35, f"0{i+1}  {t}", 17, NAVY, True)
    tb(s, x, 6.1, 3.9, 0.8, d, 13, BODY, line=1.15)

# 3 목차
s = slide("발표 목차")
items = [("디지털 트윈 개발 방식, 시스템 구조, 공통 설계 데이터", "언더필 공정 원리, 교육용 장비의 필요성, 선행 장비 분석"),
         ]
desc = ["언더필 공정 원리, 교육용 장비의 필요성, 선행 장비 분석", "개발 방식, 시스템 아키텍처, 공통 설계 데이터, 가상 검증 기반 최적화",
        "전체 구조, 조립도와 BOM, 관찰 셀, 공급부, 열·광학·구조, 전자회로와 안전", "열·공급·유동·영상 모델, 최적화와 추천, 안전 상태기계",
        "3D 시뮬레이터 구현, 실행 구조, 시연 영상과 라이브 시연, 공정 실습 홈페이지", "공학해석과 통합 검증, 개선 전후 비교, 설계 개선 사례",
        "GitHub 저장소와 개발 이력, 최종 결과물, 결론"]
for i, (c, d) in enumerate(zip(CH, desc)):
    y = 1.45 + i * 0.77
    tb(s, 0.9, y, 0.8, 0.5, f"{i+1:02d}", 24, TEAL, True, line=1.0)
    tb(s, 1.75, y - 0.02, 4.6, 0.45, c, 19, INK, True, line=1.0)
    tb(s, 6.4, y + 0.04, 6.4, 0.45, d, 14, BODY, line=1.0)
    hline(s, 0.9, y + 0.62, 11.9, RULE, 0.5)

# 4 모세관 언더필 공정의 원리
s = slide("모세관 언더필 공정의 원리")
img(s, os.path.join(R, "docs/report/final/img/f_cuf_cell.png"), 0.5, 1.3, 6.9, 4.3, "플립칩 단면과 수지 이동 방향 (간극과 범프는 과장 표시)")
tb(s, 7.7, 1.3, 5.1, 0.32, "언더필 공정이란", 15, NAVY, True)
tb(s, 7.7, 1.66, 5.1, 1.5, "언더필은 플립칩 패키지에서 칩과 기판 사이의 좁은 틈을 에폭시 수지로 채우는 공정이다. 칩과 기판은 열팽창 계수가 달라 온도가 바뀔 때마다 솔더 범프에 응력이 집중되는데, 틈을 수지로 채우면 응력이 넓게 분산되어 범프 균열을 막는다.", 14, line=1.2)
tb(s, 7.7, 3.2, 5.1, 0.32, "모세관 언더필의 원리", 15, NAVY, True)
tb(s, 7.7, 3.56, 5.1, 1.3, "칩 가장자리에 수지를 공급하면 좁은 간극이 만드는 모세관 압력이 수지를 안쪽으로 끌어들인다. 충전 시간은 간극, 점도, 범프 배열로 결정되며, 선단이 범프를 돌아 합류할 때 공기가 갇히면 보이드가 남는다.", 14, line=1.2)
eq(s, 7.7, 4.85, 5.1, [("p", 0), ("c", -1), (" = 2γ cosθ / h          t", 0), ("fill", -1), (" ∝ 6μL² / (h·p", 0), ("c", -1), (")", 0)], 16)
table(s, 7.7, 5.35, 5.1, [["공정 변수", "충전에 미치는 영향"], ["간극 h", "커지면 모세관압은 줄지만 유동 저항이 h³로 줄어 충전이 빨라짐"],
                          ["온도 T", "점도가 지수적으로 감소해 충전 시간 단축"], ["범프 배열", "유로 단면 축소와 선단 분기로 지연과 보이드 발생"]], [1.35, 3.75], 12, 0.4)

# 5 교육용 장비의 개발 필요성
s = slide("교육용 언더필 장비의 개발 필요성")
img(s, V4("img/hero_cell.png"), 0.5, 1.3, 5.9, 4.6, "관찰 셀 CAD: 석영 상판 아래의 범프 기판과 개방 저장부")
tb(s, 6.8, 1.35, 6.0, 2.2, ["실제 공정에서 수지는 불투명한 실리콘 칩 아래를 흐르기 때문에 학생은 충전 과정과 보이드 형성을 볼 수 없다. 교과서의 Washburn 식은 범프가 없는 평판을 가정하므로 실제 패키지의 지연과 결함을 설명하기 어렵다.",
                            "본 장비는 칩 대신 투명한 석영 상판을 사용하고 간극과 범프 배열을 교체할 수 있게 하여, 학생이 조건을 바꾸고 선단 이동과 보이드를 직접 측정하도록 설계하였다."], 15, line=1.22, space=10)
table(s, 6.8, 3.95, 6.0, [["교육 목표", "장비 기능"], ["공정 변수와 충전 시간의 관계", "간극 3종 × 배열 4종 교체형 셀, 25–65 °C 온도 제어"],
                          ["범프 배열과 보이드 형성", "상부 카메라 촬영, 선단 추적과 보이드 분류"],
                          ["예측과 측정의 비교", "실험 전 예측 입력, 실행 후 오차 비교"], ["장비 운전과 안전", "단계별 운전 상태, 고장 주입과 보호 정지"]], [2.4, 3.6], 12.5, 0.44)

# 6 선행 장비 분석 및 개선 목표
s = slide("선행 장비 분석 및 개선 목표")
img(s, V4("img/p_v1_labeled.png"), 0.5, 1.3, 4.3, 3.3, "선행 장비 ThermoFlow-EDU 1.0 (중간고사 설계)")
tb(s, 0.5, 5.0, 4.3, 1.9, "중간고사 설계를 같은 조건에서 다시 계산하여 기준선을 재현한 뒤 한계를 정량화하였다. 예열 정착이 느리고, 첫 토출이 지연되며, 저대비 영상에서 선단 출력이 끊기고, 연쇄 고장에서 최초 원인을 구분하지 못하였다.", 14, line=1.2)
table(s, 5.1, 1.3, 7.75, [["항목", "선행 장비의 한계", "개선 목표"],
                          ["유동 모델", "평판 1차원 Washburn, 범프 계산 불가", "범프를 포함한 2차원 Hele-Shaw 해석"],
                          ["온도 제어", "PI 제어, ±0.5 °C 정착 114 s", "모델 기반 2자유도 제어, 100 s 이내"],
                          ["정밀 공급", "백래시와 정지 마찰로 첫 토출 1.62 s", "예압 너트와 예측 제동, 1 s 이내"],
                          ["저유량 공급", "1 µL/min 조건 6건 충전 중단", "잔량 기반 공급 보상, 24/24 완료"],
                          ["영상 처리", "저대비 조명에서 선단 출력 0 %", "신뢰도 기반 추적, 출력 95 % 이상"],
                          ["보이드 검출", "기능 없음", "CAD 범프 마스크 기반 분류"],
                          ["오류 처리", "단일 고장 코드, 단일 채널 가드", "다중 기록과 근본 원인, 2채널 가드"],
                          ["설계 자료", "도면 치수 부족, 시뮬레이터 없음", "부품도 20장, 통합 3D 시뮬레이터"]], [1.5, 3.2, 3.05], 12.5, 0.52)

# ══════════════════════════════════════════════ 02 디지털 트윈 기반 통합 설계
divider(2, ["디지털 트윈 개발 방식", "전체 시스템 아키텍처", "공통 설계 데이터와 가상 검증"], V4("img/d_arch.png"))

# 8 개발 방식
s = slide("디지털 트윈 기반 장비 개발 방식")
lead(s, "반도체 제조와 패키징 현장에서는 장비와 공정을 가상 공간에서 먼저 운전해 설계를 검증하고 조건을 최적화한다. 본 프로젝트는 이 방식을 교육용 장비 개발에 적용하여, 하드웨어 설계와 시뮬레이션을 하나의 반복 과정으로 묶었다.", h=0.9)
tb(s, 0.6, 2.35, 6, 0.35, "하드웨어 제작 중심 개발", 15, MUTE, True)
xs = ["설계", "시작품 제작", "실물 시험", "재설계·재제작"]
for i, t in enumerate(xs):
    b = rect(s, 0.6 + i * 3.08, 2.75, 2.6, 0.6, WHITE, OLDC); tb(s, 0.6 + i * 3.08, 2.86, 2.6, 0.4, t, 14, MUTE, True, align=PP_ALIGN.CENTER)
    if i < 3: arrow(s, 3.2 + i * 3.08, 3.05, 3.68 + i * 3.08, 3.05, OLDC)
tb(s, 0.6, 3.7, 8, 0.35, "하드웨어 + 시뮬레이션 결합 개발 (본 프로젝트)", 15, TEAL, True)
ys = ["CAD·도면 설계", "공통 설계 데이터", "물리 모델·제어 코드", "가상 운전", "설계 검증·최적화", "도면·BOM 반영"]
for i, t in enumerate(ys):
    rect(s, 0.6 + i * 2.06, 4.1, 1.78, 0.62, RGBColor(0xE7, 0xF1, 0xF1), TEAL); tb(s, 0.6 + i * 2.06, 4.22, 1.78, 0.4, t, 13, INK, True, align=PP_ALIGN.CENTER)
    if i < 5: arrow(s, 2.38 + i * 2.06, 4.41, 2.66 + i * 2.06, 4.41, TEAL)
arrow(s, 11.9, 4.75, 11.9, 5.05, TEAL); hline(s, 1.5, 5.05, 10.4, TEAL, 1.5); arrow(s, 1.5, 5.05, 1.5, 4.75, TEAL)
tb(s, 4.5, 5.08, 5, 0.3, "가상 운전 결과로 하드웨어 설계를 수정하고 다시 검증", 11.5, TEAL, align=PP_ALIGN.CENTER)
note(s, 0.6, 5.6, 5.9, "디지털 트윈의 범위", "가상 장비는 CAD 형상 위에서 열, 공급, 유동, 영상, 안전 모델과 제어기가 동시에 계산된다. 부품 치수나 제어 파라미터를 바꾸면 공정 결과가 함께 달라진다.", 13)
note(s, 6.9, 5.6, 5.9, "검증의 한계", "시작품은 제작하지 않았으므로 성능 수치는 모두 디지털 트윈 계산 결과이다. 실물 측정 데이터 연동과 모델 보정은 다음 단계 과제로 남겼다.", 13)

# 9 시스템 아키텍처
s = slide("전체 시스템 아키텍처")
img(s, V4("img/d_arch.png"), 0.5, 1.3, 8.2, 5.6)
tb(s, 9.0, 1.35, 3.85, 1.6, "시스템은 다섯 계층으로 구성된다. 하위 계층의 출력이 상위 계층의 입력이 되며, 모든 계층이 같은 형상과 부품 ID를 공유한다.", 14, line=1.2)
for i, (h_, d) in enumerate([("하드웨어 설계", "CadQuery CAD, 도면, BOM, KiCad 회로, CalculiX·ngspice 해석"),
                             ("공통 설계 데이터", "geometry.json, 입출력 맵, 부품 정보, 보정값"),
                             ("물리 모델과 제어", "열·공급·2D 유동·영상·안전·최적화 Python 모듈"),
                             ("가상 장비", "JavaScript 계산 엔진과 three.js 3D 장비"),
                             ("검증과 실습", "pytest, 검증 스크립트, 공정 실습 홈페이지")]):
    y = 2.95 + i * 0.8
    tb(s, 9.0, y, 3.85, 0.3, h_, 14, NAVY, True); tb(s, 9.0, y + 0.3, 3.85, 0.5, d, 12, BODY, line=1.1)

# 10 하드웨어 설계와 시뮬레이션의 연동
s = slide("하드웨어 설계와 시뮬레이션의 연동")
lead(s, "관찰 셀 CAD의 간극, 범프 지름·높이·배열, 입출구 위치를 유동해석 모델에 적용해 수지의 충전 거동을 계산하고, 같은 형상과 계산 결과를 3D 가상 장비에 반영하였다. 세 단계 모두 간극 200 µm 정렬 범프 셀을 기준으로 한다.", h=0.8)
X = [0.5, 4.75, 9.0]; Wc = 3.85
heads = ["① 하드웨어 설계", "② 물리 모델 및 수치해석", "③ 통합 3D 시뮬레이터"]
for x, h_ in zip(X, heads):
    tb(s, x, 2.3, Wc, 0.35, h_, 16, NAVY, True)
    hline(s, x, 2.68, Wc, NAVY, 1.0)
# ① CAD + 도면
img(s, REN("cellonly_bumps_closeup.png"), X[0], 2.8, 1.85, 1.6)
img(s, A("cell_plan.png"), X[0] + 1.95, 2.8, 1.9, 1.6, None, border=True)
tb(s, X[0], 4.43, 1.85, 0.3, "셀 CAD: 범프 기판", 11, MUTE); tb(s, X[0] + 1.95, 4.43, 1.9, 0.3, "셀 평면도: 범프 배치", 11, MUTE)
img(s, A("cell_section.png"), X[0], 4.8, Wc, 1.2, None, border=True)
tb(s, X[0], 6.08, Wc, 0.8, "단면도: 스페이서로 간극 200 µm 확보. 범프 Ø1.3 mm, 높이 65 µm, 피치 3.5 mm, 5×5 정렬", 11.5, MUTE, line=1.12)
# ② 격자 + 유동
img(s, A("mesh_cad.png"), X[1], 2.8, 1.88, 1.95)
img(s, A("flow_mid.png"), X[1] + 1.97, 2.8, 1.88, 1.95)
tb(s, X[1], 4.8, 1.88, 0.3, "격자와 CAD 범프(빨간 원)", 10.5, MUTE); tb(s, X[1] + 1.97, 4.8, 1.88, 0.3, "충전 중 선단과 보이드", 10.5, MUTE)
tb(s, X[1], 5.15, Wc, 1.8, ["CAD 범프 좌표를 0.4 mm 격자에 옮겨, 범프 위 칸은 간극을 200→135 µm로 줄여 계산한다. 매 단계 압력장을 풀어 선단 이동, 충전율, 갇힌 공기를 구한다.",
                            (B("결과: 충전 완료 14.8 s", TEAL),)], 12.5, line=1.15, space=4)
# ③ 시뮬레이터
img(s, V4("cap/disp_mid_3d.png"), X[2], 2.8, Wc, 2.05, "3D 가상 장비: 공급 중 시린지와 셀")
img(s, V4("cap/disp_mid_right.png"), X[2], 5.15, 1.25, 1.75)
tb(s, X[2] + 1.35, 5.15, Wc - 1.35, 1.8, "같은 CAD 형상으로 장비를 표시하고, 온도·공급 조건을 바꾸면 유동 계산이 다시 수행되어 셀 위 충전 지도와 그래프가 갱신된다.", 12.5, line=1.15)
# 화살표와 전달 정보
for x, t_ in [(X[0] + Wc + 0.02, "간극·범프 좌표\n입출구 위치"), (X[1] + Wc + 0.02, "선단·충전율\n보이드·충전 시간")]:
    arrow(s, x + 0.05, 3.75, x + 0.33, 3.75, TEAL, 2.0)
s.notes_slide.notes_text_frame.text = ("이 장은 하드웨어 설계가 시뮬레이션으로 어떻게 이어지는지 보여 줍니다. 왼쪽이 실제 관찰 셀 CAD와 도면입니다. 간극 200 마이크로미터, 지름 1.3 밀리미터 범프 25개가 정렬된 셀입니다. "
    "가운데는 이 범프 위치를 그대로 계산 격자에 옮긴 모습입니다. 빨간 원이 CAD의 범프이고 회색 칸이 범프 위 좁아진 간극입니다. 이 격자에서 수지가 들어가는 과정을 계산하면 오른쪽 그림처럼 선단과 갇힌 공기가 나옵니다. "
    "오른쪽 끝은 같은 형상과 계산을 3D 가상 장비에 넣은 화면입니다. 조건을 바꾸면 이 충전 지도가 다시 계산됩니다. 도면과 CAD는 설계자가 갱신하고, 계산과 화면은 그 설계값을 읽어 자동으로 따라옵니다.")

# 11 시뮬레이션을 활용한 하드웨어 설계 개선
s = slide("시뮬레이션을 활용한 하드웨어 설계 개선")
Q = [(0.5, 1.3), (6.75, 1.3), (0.5, 4.05), (6.75, 4.05)]; QW = 6.05
def case(i, title, val):
    x, y = Q[i]
    tb(s, x, y, 4.3, 0.32, title, 15, NAVY, True)
    tb(s, x + 3.2, y, QW - 3.2, 0.32, val, 14, TEAL, True, align=PP_ALIGN.RIGHT)
    hline(s, x, y + 0.36, QW, RULE, 0.75)
# 사례 1
x, y = Q[0]; case(0, "사례 1  범프 배열 최적화", "충전 −13 %  보이드 −35 %")
img(s, A("bump_compare.png"), x, y + 0.45, 3.35, 1.95)
img(s, V4("img/w_copt_c.png"), x + 3.5, y + 1.25, 2.5, 1.2, None)
tb(s, x + 3.5, y + 0.5, 2.5, 0.8, "72개 후보를 유동 계산으로 비교해 지름·높이를 줄인 최적 셀을 선정하고 제작 도면으로 만들었다.", 11, BODY, line=1.12)
# 사례 2
x, y = Q[1]; case(1, "사례 2  열관리 구조 개선", "면내 온도 차 8.4→0.42 °C")
img(s, A("fea_temp.png"), x, y + 0.45, 2.55, 1.95)
img(s, A("cell_section.png"), x + 2.65, y + 0.45, 2.1, 1.0, None, border=True)
tb(s, x + 2.65, y + 1.5, 2.1, 0.9, "셀 단면도: 히터 위 Al 확산판 2 mm, 하부 단열판", 10.5, MUTE, line=1.1)
tb(s, x + 4.85, y + 0.48, 1.2, 1.95, "히터와 기판 사이에 확산판을 넣고 단열판을 3→6 mm로 키워 온도를 고르게 하고 유지 전력을 9 % 줄였다.", 11, BODY, line=1.12)
# 사례 3
x, y = Q[2]; case(2, "사례 3  정밀 공급부 개선", "첫 토출 1.62→0.68 s")
img(s, V4("img/hero_pump.png"), x, y + 0.45, 1.8, 1.95)
img(s, A("sup_front.png"), x + 1.9, y + 0.45, 1.75, 1.0, None, border=True)
tb(s, x + 1.9, y + 1.5, 1.75, 0.9, "백래시 0.01→0.005 mm (예압 너트), 감속 중 압축량을 예측해 문턱에서 전환", 10.5, BODY, line=1.1)
bar(s, x + 3.7, y + 0.4, 2.35, 2.05, ["선행", "개선"], [("첫 토출", (1.62, 0.68))], "첫 토출 시간 (s)", fmt='0.00', colors=(NAVY,), legend=False, size=10)
# 사례 4
x, y = Q[3]; case(3, "사례 4  안전 회로 개선", "SPICE 시험 10 / 10")
img(s, A("t_safe1.png"), x, y + 0.45, 2.95, 0.55, None, border=True, align="l")
img(s, A("t_safe2.png"), x, y + 1.05, 2.95, 0.55, None, border=True, align="l")
tb(s, x, y + 1.65, 2.95, 0.8, "비상정지 2채널에 유량 스위치·85 °C 리미터 직렬 추가, 접촉기 용착 감시, 가드 2채널 감시", 10.5, BODY, line=1.1)
img(s, FIG("spice_safety_final.png"), x + 3.05, y + 0.45, 3.0, 1.95)
# 하단 흐름
fl = ["가상 운전", "성능 분석", "하드웨어 설계 변경", "재검증", "최종 제작 도면"]
for i, t_ in enumerate(fl):
    xx = 0.5 + i * 2.5
    tb(s, xx, 6.72, 2.1, 0.35, t_, 13.5, INK if i < 4 else TEAL, True, align=PP_ALIGN.CENTER)
    if i < 4: arrow(s, xx + 2.08, 6.9, xx + 2.42, 6.9, TEAL)
hline(s, 0.5, 6.62, 12.4, RULE, 0.75)
s.notes_slide.notes_text_frame.text = ("시뮬레이션으로 문제를 찾고 실제 하드웨어 설계를 바꾼 네 가지 사례입니다. 왼쪽 위는 범프 배열입니다. 기존 셀과 최적 셀의 충전 결과를 보면 보랏빛 갇힌 공기가 줄었고, 72개 후보 비교로 고른 최적 셀을 제작 도면으로 만들었습니다. "
    "오른쪽 위는 열관리입니다. 확산판이 없을 때 셀 안 온도 차가 8.4도였는데, 2밀리 알루미늄 확산판을 넣어 0.42도로 줄였습니다. "
    "왼쪽 아래는 공급부입니다. 첫 토출이 늦던 원인을 백래시와 마찰로 찾고, 예압 너트와 예측 제동으로 1.62초를 0.68초로 줄였습니다. "
    "오른쪽 아래는 안전 회로입니다. 가상 고장 시험에서 제어기가 멈추면 히터를 끌 수 없다는 문제를 찾고, 온도 리미터와 유량 스위치를 회로에 넣어 SPICE 시험 10개를 모두 통과했습니다. 아래 흐름처럼 가상 운전, 분석, 설계 변경, 재검증을 거쳐 최종 도면에 반영했습니다.")

# ══════════════════════════════════════════════ 03 하드웨어 상세 설계
divider(3, ["전체 장비 구조와 조립도", "관찰 셀·공급부 상세 제작 도면", "전자회로·배선도·안전 검증"], V4("cap/explode_all.png"), "시뮬레이터의 분해 조립 화면")

# 13 전체 구조 및 주요 사양
s = slide("최종 장비 전체 구조 및 주요 사양")
img(s, V4("img/p_v2_labeled.png"), 0.4, 1.25, 7.6, 5.65)
tb(s, 8.25, 1.35, 4.6, 1.9, "알루미늄 프로파일 프레임 중앙에 관찰 셀을 두고, 오른쪽 공급부가 개방 저장부를 보충한다. 상부 카메라와 링 조명이 셀을 촬영하며, 후방 제어함이 온도·공급·안전 회로를 수용한다. 전면은 투명 가드와 비상정지 버튼으로 작업자를 보호한다.", 14, line=1.2)
table(s, 8.25, 3.45, 4.6, [["항목", "사양"], ["외형", "420 × 350 × 418 mm"], ["부품", "120개 (가공 83, 구매 37)"], ["관찰 영역", "20 × 20 mm, 작동 거리 273 mm"],
                           ["셀", "간극 100/200/300 µm × 배열 4종"], ["온도", "25–65 °C, 필름 히터 24 V 30 W"], ["공급", "NEMA17, 리드 2 mm, 1–100 µL/min"],
                           ["제어", "Raspberry Pi Pico, 24 V 60 W SMPS"]], [1.25, 3.35], 12.5, 0.41)

# 14 전체 조립도
s = slide("전체 조립도: 정면도·평면도·측면도")
img(s, A("ga_front.png"), 0.4, 1.25, 4.6, 4.2, "정면도 (X–Z): 프레임 420, 높이 418, 작동 거리 273", border=True)
img(s, A("ga_plan.png"), 5.15, 1.25, 4.6, 4.2, "평면도 (X–Y): 셀 중심 X 200, Y 170", border=True)
img(s, A("ga_side.png"), 9.9, 1.25, 3.0, 4.2, "우측면도 (Y–Z): 깊이 350", border=True)
tb(s, 0.5, 5.85, 12.3, 1.1, "전체 조립도 TF2-D00은 CadQuery 형상을 정투영해 생성하였으며 치수는 형상에서 직접 측정한 값이다. 셀 중심을 프레임 중앙에서 앞쪽으로 배치해 카메라 광축과 셀 중심을 일치시키고, 공급부와 제어함을 좌우로 분리해 히터 열과 모터 진동이 관찰 영역에 미치는 영향을 줄였다.", 14, line=1.2)

# 15 분해 조립도와 BOM
s = slide("분해 조립도 및 주요 부품 BOM")
img(s, V4("cap/explode_all.png"), 0.4, 1.25, 5.5, 3.5, "모듈 단위 분해 조립 (시뮬레이터 분해 기능)")
img(s, REN("cell_cell_exploded.png"), 0.4, 5.0, 2.7, 1.95)
img(s, REN("detail_supply.png"), 3.2, 5.0, 2.7, 1.95)
bom = [["No.", "부품", "수량", "재질·규격", "기능"],
       ["1", "베이스 판", "1", "Al 5052, 6 t", "전체 모듈 고정 기준면"],
       ["23", "단열판", "1", "마이카 6 t + PEEK", "히터 하부 열손실 차단"],
       ["24", "필름 히터", "1", "폴리이미드 24 V", "셀 가열 (최대 30 W)"],
       ["25", "열 확산판", "1", "Al 6061, 2 t", "면내 온도 균일화"],
       ["26", "범프 기판", "1", "붕규산 유리 2 t, SU-8 범프", "모사 범프 배열"],
       ["29", "스페이서", "1", "PET 100/200/300 µm", "간극 결정"],
       ["30", "석영 상판", "1", "용융 석영 4 t", "칩 역할, 관찰창"],
       ["68", "스테퍼 모터", "1", "NEMA17", "리드스크루 구동"],
       ["75", "캐리지", "1", "Al 6061 + 예압 너트", "플런저 구동, 백래시 억제"],
       ["77", "유리 시린지", "1", "내경 4.7 mm", "수지 정량 토출"],
       ["86", "안전릴레이", "1", "PNOZ s4", "비상정지 2채널 감시"]]
table(s, 6.15, 1.3, 6.75, bom, [0.5, 1.25, 0.5, 2.25, 2.25], 11.5, 0.405, align="lllll")
tb(s, 6.15, 6.25, 6.75, 0.7, "번호는 BOM 행 번호이며 CAD 부품 ID, STEP 파일, 도면 번호와 1:1로 대응한다. 전체 120행은 drawings/TF2_BOM.xlsx에 수록하였다.", 12, MUTE, line=1.15)

# 16 관찰 셀 적층 구조
s = slide("관찰 셀의 적층 구조 및 상세 제작 도면")
img(s, REN("cell_cell_exploded.png"), 0.4, 1.25, 4.3, 3.9, "셀 모듈 분해 렌더")
img(s, A("cell_section.png"), 4.85, 1.25, 4.75, 3.85, "단면도: 적층 높이와 간극 0.200 mm", border=True)
img(s, A("cell_plan.png"), 9.75, 1.25, 3.15, 3.85, "평면도: ROI 20 × 20, 범프 피치 3.5", border=True)
tb(s, 0.5, 5.6, 6.0, 1.3, "셀은 아래부터 단열판, 필름 히터, Al 확산판, 범프 기판, PET 스페이서, 석영 상판, 패드, 클램프 순으로 적층된다. 간극은 스페이서 두께로만 결정되도록 클램프 하중을 석영 상판 가장자리에 전달한다.", 13.5, line=1.2)
table(s, 6.8, 5.5, 6.1, [["층", "두께", "재질", "설계 의도"], ["석영 상판", "4 mm", "용융 석영", "투명 관찰, 열변형 최소"], ["스페이서", "0.1/0.2/0.3", "PET 심", "간극 결정"],
                         ["범프 기판", "2 mm", "붕규산 유리", "범프 높이 ±3 µm"], ["확산판", "2 mm", "Al 6061", "면내 온도 균일화"]], [1.2, 1.1, 1.3, 2.5], 11.5, 0.3)

# 17 교체형 범프 셀
s = slide("교체형 범프 셀 및 최적화 셀 설계")
img(s, A("pt_substrate.png"), 0.4, 1.25, 3.9, 3.5, "범프 기판 부품도: 25개 범프 좌표 기입", border=True)
img(s, V4("img/w_copt_c.png"), 4.45, 1.25, 4.9, 3.5, "최적화 셀 TF2-C-OPT: 범프 30개, 단면 상세")
img(s, REN("cellonly_bumps_closeup.png"), 9.5, 1.25, 3.4, 3.5, "범프 기판 CAD 확대")
tb(s, 0.5, 5.1, 6.4, 1.8, ["학생은 간극 3종과 평판·정렬·엇갈림·최적 배열 4종을 조합한 12종 셀을 교체하며 실험한다. 범프 좌표는 공통 설계 데이터에서 읽어 부품도에 기입하므로 도면과 해석 격자의 범프 위치가 같다.",
                            "최적 배열은 범프 지름을 1.3에서 0.8 mm로, 높이를 65에서 25 µm로 줄여 범프 위 잔여 간극을 35에서 75 µm로 넓혔다."], 13.5, line=1.2, space=6)
table(s, 7.2, 5.1, 5.7, [["항목", "기준 정렬 셀", "최적 셀"], ["범프 지름", "Ø1.30 ±0.02 mm", "Ø0.80 mm"], ["범프 높이", "65 ±3 µm", "25 µm"],
                         ["피치·배열", "3.5 mm, 정렬", "3.5 mm, 정렬"], ["평면도", "5 µm", "5 µm"]], [1.5, 2.1, 2.1], 12, 0.36, hl_col=2)

# 18 정밀 공급 시스템
s = slide("정밀 공급 시스템 및 구동부 설계")
img(s, V4("img/hero_pump.png"), 0.4, 1.25, 4.1, 2.9, "공급부 CAD")
img(s, A("sup_plan.png"), 4.65, 1.25, 4.6, 1.35, "공급부 평면도: 리드스크루 93, 잔여 행정 48", border=True)
img(s, A("sup_front.png"), 4.65, 3.05, 4.6, 1.75, "공급부 정면도: 축 높이 정렬", border=True)
img(s, A("pt_carriage.png"), 9.4, 1.25, 1.7, 1.75, "캐리지 20×46", border=True)
img(s, A("pt_syrholder.png"), 11.2, 1.25, 1.7, 1.75, "시린지 홀더 10×30", border=True)
tb(s, 9.4, 3.2, 3.5, 1.6, "캐리지와 홀더는 Al 6061 가공품이며 Ø6 h6 가이드 샤프트 2개와 KSM 부싱으로 직선 안내된다.", 12.5, line=1.18)
tb(s, 0.5, 5.15, 6.6, 1.8, ["NEMA17 스테퍼 모터가 리드 2 mm 스크루를 회전시켜 캐리지가 플런저를 민다. 시린지는 셀이 아니라 개방 저장부를 보충하고, 셀은 모세관력만으로 수지를 흡입한다.",
                            "선행 장비의 첫 토출 지연은 나사 백래시와 플런저 정지 마찰이 원인이었다. 예압 너트로 백래시 입력을 0.01에서 0.005 mm로 줄이고, 마찰 문턱은 제어 알고리즘으로 보상하였다."], 13.5, line=1.2, space=6)
for i, (v, l) in enumerate([("0.625 µm", "1/16 마이크로스텝당 이동"), ("0.0108 µL", "스텝당 토출 체적"), ("3.6", "토크 안전율 (0.283 / 0.0786 N·m)")]):
    stat(s, 7.4 + i * 1.85, 5.25, 1.8, v, l, 20)

# 19 열관리·광학·구조
s = slide("열관리·광학 시스템 및 구조해석")
img(s, V4("img/f_fea_contours.png"), 0.4, 1.25, 7.4, 3.3, "CalculiX 해석: 65 °C 유지 시 온도 분포(좌), 열변형 변위(우)")
img(s, REN("detail_optics.png"), 8.0, 1.25, 2.4, 3.3, "광학 모듈")
img(s, A("pt_camarm.png"), 10.5, 1.25, 2.4, 3.3, "카메라 암 부품도 68×82", border=True)
tb(s, 0.5, 4.95, 7.2, 2.0, ["히터를 범프 기판에 직접 붙이면 면내 온도 차가 8.4 °C까지 벌어져 점도가 위치마다 달라지고 선단이 기운다. 2 mm 알루미늄 확산판을 추가해 65 °C 유지 시 관찰 영역 온도 차를 0.42 °C로 줄였다.",
                            "단열판을 3에서 6 mm로 늘려 65 °C 유지 전력을 4.72에서 4.29 W로 낮췄고, 열팽창에 의한 간극 변화는 0.47 µm로 간극 공차 대비 무시할 수준임을 확인하였다."], 13.5, line=1.2, space=6)
bar(s, 7.9, 4.75, 2.5, 2.2, ["3 mm", "6 mm"], [("유지 전력", (4.719, 4.285))], "65 °C 유지 전력 (W)", fmt='0.00', colors=(NAVY,), legend=False)
table(s, 10.55, 4.85, 2.35, [["광학", "사양"], ["작동 거리", "273 mm"], ["관찰 영역", "20 × 20 mm"], ["조명", "링 LED"], ["정합", "기준 마커 4개"]], [1.05, 1.3], 11, 0.38)

# 20 전자회로 설계
s = slide("전자회로 설계: 전원·구동·센싱 회로")
tiles = [("t_safe1.png", "비상정지 2채널, 유량 스위치, 온도 리미터"), ("t_safe2.png", "안전릴레이 PNOZ s4, 리셋, 접촉기 K1·K2"),
         ("t_heat.png", "히터 퓨즈·MOSFET·필름 히터"), ("t_motor.png", "DRV8825 드라이버와 스테퍼 모터"),
         ("t_mcu.png", "Raspberry Pi Pico 입출력"), ("t_rtd.png", "MAX31865 ×2와 PT100 4선식")]
for i, (f_, c_) in enumerate(tiles):
    x = 0.4 + (i % 2) * 4.2; y = 1.25 + (i // 2) * 1.5
    img(s, A(f_), x, y, 4.05, 1.12, None, border=True, align="l")
    tb(s, x, y + 1.14, 4.05, 0.3, c_, 11, MUTE)
table(s, 8.85, 1.3, 4.05, [["회로", "구동 대상", "연결 코드"], ["히터 MOSFET", "필름 히터", "온도 제어기"], ["DRV8825", "NEMA17", "공급 제어"],
                           ["MAX31865 ×2", "PT100 ×2", "센서 불일치 검사"], ["압력 센서", "냉각 유량", "유량 저하 검사"], ["가드 2채널", "가드 스위치", "가드 불일치 검사"],
                           ["K1·K2", "히터·모터 전원", "감시형 리셋"]], [1.35, 1.25, 1.45], 11.5, 0.42)
tb(s, 0.5, 5.8, 12.3, 1.1, "회로도는 KiCad 7 형식으로 작성하였고 kicad-cli 넷리스트를 자체 규칙 검사 스크립트로 확인하였다. 넷 57개, 부품 44개, 핀 174개에서 단일 노드 넷·미연결 핀·Pico 핀 중복이 없으며, 설계 입출력 맵과 넷 이름이 모두 일치한다. 이 검사는 KiCad 공식 ERC를 대체하지 않는다.", 13, line=1.2)

# 21 배선도와 제어함
s = slide("배선도 및 제어함 구성")
img(s, A("wiring.png"), 0.4, 1.25, 7.3, 4.5, "배선도 TF2-E01: 현장 기기와 제어보드 단자 연결, 전선 규격", border=True)
img(s, A("cbox.png"), 7.95, 1.25, 4.95, 4.5, "제어함 조립도 TF2-D03 (평면도, 정면도)", border=True)
tb(s, 0.5, 6.1, 12.3, 0.9, "배선도는 KiCad 넷리스트에서 자동 생성되어 회로도와 단자 번호가 일치한다. 히터는 AWG20 내열선, 센서는 실드 4선, 안전 채널은 색으로 구분한 AWG22를 사용한다. 제어함은 DIN 레일에 안전릴레이와 접촉기를 배치하고 팬과 필터로 내부 온도를 관리한다.", 13.5, line=1.2)

# 22 안전 회로와 SPICE
s = slide("안전 회로 설계 및 SPICE 과도해석 검증")
img(s, V4("img/d_safety.png"), 0.4, 1.25, 5.9, 3.1, "안전 체인: 두 채널이 모두 닫혀야 K1·K2가 투입된다")
img(s, FIG("spice_safety_final.png"), 6.5, 1.25, 6.4, 3.1, "ngspice 과도해석: 24 s 동안 10개 시험 항목")
tb(s, 0.5, 4.7, 6.2, 2.2, ["안전 기능은 소프트웨어와 독립된 하드와이어 회로로 구성하였다. 비상정지 CH1에는 냉각 유량 스위치를, CH2에는 85 °C 온도 리미터를 직렬로 넣어 제어기가 멈춰도 과열 시 전원이 차단된다.",
                            "리셋 회로에는 K1·K2의 미러 접점을 직렬로 넣어 접점이 용착되면 재투입을 거부한다."], 13.5, line=1.2, space=6)
table(s, 6.9, 4.65, 6.0, [["시험 항목", "결과"], ["비상정지 CH1·CH2 개별 개방", "출력 차단"], ["유량 스위치·온도 리미터 동작", "출력 차단"],
                          ["K1 접점 용착 후 리셋", "재투입 거부"], ["전원 복귀", "자동 재기동 없음"]], [3.9, 2.1], 12, 0.38, hl_col=1)
tb(s, 6.9, 6.6, 6.0, 0.4, "SPICE 10/10 통과는 회로 논리 검증이며 안전 인증을 의미하지 않는다.", 11.5, MUTE)

# ══════════════════════════════════════════════ 04 물리 모델 및 소프트웨어 개발
divider(4, ["소프트웨어 구조와 공통 형상 처리", "열·공급·유동·영상 모델과 제어", "최적화, 공정 추천, 안전 상태기계"], FIG("flow_void_maps.png"), "2D 유동 솔버 계산 결과: 평판·정렬·엇갈림 셀")

# 24 소프트웨어 구조
s = slide("전체 소프트웨어 구조 및 개발 환경")
chain = ["CAD·형상 데이터", "Python 물리 모델", "제어 알고리즘", "유동·영상 분석", "JavaScript 계산", "three.js 가상 장비", "UI·결과 저장"]
for i, t in enumerate(chain):
    rect(s, 0.6 + i * 1.77, 1.35, 1.55, 0.7, WHITE, NAVY); tb(s, 0.6 + i * 1.77, 1.45, 1.55, 0.55, t, 12.5, INK, True, align=PP_ALIGN.CENTER, line=1.0)
    if i < 6: arrow(s, 2.15 + i * 1.77, 1.7, 2.37 + i * 1.77, 1.7, NAVY)
table(s, 0.6, 2.4, 8.0, [["모듈", "파일", "기능", "연결 하드웨어"],
                         ["형상 처리", "src/thermoflow/interfaces.py", "CAD 좌표 → 솔버 격자", "셀, 범프"],
                         ["열 모델·제어", "src/thermoflow/thermal_midterm.py", "2극 열 모델, 2자유도 PI", "히터, PT100"],
                         ["공급 모델·제어", "src/thermoflow/supply_midterm.py", "백래시·마찰, 예측 제동", "모터, 시린지"],
                         ["2D 유동", "src/thermoflow/hs2d.py", "압력장, 선단, 보이드", "셀 간극, 범프"],
                         ["영상 처리", "src/thermoflow/vision2.py", "선단 추적, 보이드 분류", "카메라"],
                         ["안전 감시", "src/thermoflow/safety_v2.py", "상태기계, 근본 원인", "안전 회로"],
                         ["최적화·추천", "src/thermoflow/optimize.py", "후보 평가, 조건 탐색", "범프 셀"],
                         ["가상 장비", "simulator/src/app.js", "실시간 계산과 3D", "장비 전체"],
                         ["정밀 계산", "simulator/server.py", "0.25 mm 격자 재계산", "-"]], [1.35, 3.0, 2.25, 1.4], 11.5, 0.38)
tb(s, 8.9, 2.4, 3.95, 2.3, "물리 모델은 Python으로 작성하고 pytest와 검증 스크립트로 확인하였다. 검증된 모델을 JavaScript로 이식해 브라우저에서 실시간으로 계산하며, 18개 조건에서 두 구현의 결과가 일치함을 확인하였다.", 13.5, line=1.2)
table(s, 8.9, 4.75, 3.95, [["분야", "사용 기술"], ["계산", "Python, NumPy, SciPy"], ["영상", "OpenCV"], ["CAD·해석", "CadQuery, CalculiX"], ["회로", "KiCad, ngspice"],
                           ["가상 장비", "JavaScript, three.js"], ["시험", "pytest, Playwright"]], [1.3, 2.65], 11.5, 0.3)

# 25 공통 형상 데이터 처리
s = slide("공통 형상 데이터 처리 및 코드 연동")
lead(s, "하나의 셀 설계가 CAD, 유동 해석, 3D 화면으로 전달되는 경로이다. 형상 파일이 CAD 좌표로 범프 위치를 기록하면, Python 인터페이스가 이를 솔버 좌표로 변환하고 시뮬레이터는 같은 CAD의 GLB를 부품 ID로 읽는다.", h=0.9)
code(s, 0.5, 2.3, 3.9, 2.95, "data/.../geometry.json", """{
 "config_id": "g200_inline",
 "gap_um": 200,
 "pattern": "inline",
 "pitch_mm": 3.5,
 "bump_diameter_mm": 1.3,
 "bump_height_mm": 0.065,
 "world_origin_mm": [200,160,22],
 "bumps_mm": [[192.0,162.0],
              [195.5,162.0], ...]
}""", "json", 10.5, "입력: CAD에서 추출한 셀 형상\n출력: 모든 모듈이 읽는 설계값")
arrow(s, 4.45, 3.75, 4.75, 3.75, TEAL)
code(s, 4.8, 2.3, 4.05, 2.95, "src/thermoflow/interfaces.py", """def cad_to_solver(X, Y, W_mm=20.0):
    return Y, X + W_mm / 2

for c in obj["configurations"]:
    ox, oy = c["world_origin_mm"][:2]
    cen = tuple(cad_to_solver(b[0]-ox,
                b[1]-oy, W) for b in c["bumps_mm"])
    out.append(CellGeometry(
        gap_um=float(c["gap_um"]),
        bump_h_um=c["bump_height_mm"]*1000,
        centers_override=cen))""", "py", 10, "처리: 셀 원점 기준 이동, 유동 방향 축 정렬\n출력: 2D 솔버 격자의 범프 중심")
arrow(s, 8.9, 3.75, 9.2, 3.75, TEAL)
code(s, 9.25, 2.3, 3.65, 2.95, "simulator/src/app.js  init3D()", """const bin = Uint8Array.from(
  atob(D.glb), c => c.charCodeAt(0));
new GLTFLoader().parse(bin.buffer,'',
 (gl) => {
  g.traverse((o) => {
   if (D.parts[o.name])
     parts3D[o.name] = o; // = part_id
  });
  updateBumps3D();
 });""", "js", 10, "처리: CAD GLB 로딩, 메시와 BOM 연결\n출력: 클릭 가능한 3D 부품")
img(s, FIG("flow_void_maps.png"), 0.5, 5.95, 5.5, 1.0)
tb(s, 6.2, 5.95, 6.7, 1.0, "결과: CAD 범프 배치가 그대로 2D 유동 격자에 반영되어 평판·정렬·엇갈림 셀의 충전 지도가 계산된다. 같은 좌표가 3D 화면의 범프와 도면의 좌표표에도 쓰인다.", 13, line=1.2)

# 26 열 모델 및 온도 제어
s = slide("열 모델 및 온도 제어 알고리즘")
lead(s, "셀의 열 거동은 히터–확산판–기판의 빠른 극(τ₁ 226 s)과 프레임·주변의 느린 극(τ₂ 3598 s)을 갖는 2극 모델로 표현하였다. 제어기는 이 모델로 목표 온도에 필요한 전력을 먼저 계산하고, 모델과 측정값의 차이만 PI로 보정한다.", h=0.9)
code(s, 0.5, 2.3, 3.85, 2.55, "thermal_midterm.py · MidtermPlant", """@dataclass
class MidtermPlant:
    gain: tuple = (3.445, 0.320)  # °C/W
    tau: tuple = (225.96, 3597.9) # s
    T_amb: float = 25.0
    def steady_power(self, T):
        return max(0.0,
          (T - self.T_amb - self.offset)
          / self.G)""", "py", 10, "열 모델: 실측 응답에서 식별한 2극 이득과 시정수")
arrow(s, 4.4, 3.55, 4.65, 3.55, TEAL)
code(s, 4.7, 2.3, 4.3, 2.55, "thermal_midterm.py · update()", """free = base_next + (a * self.xh).sum()
P_ff = clip((Ts - free)
       / ((1 - a) * g).sum(), 0, 24)
self.Tf += af * (Tm - self.Tf)
self.Yf += af * (y_model - self.Yf)
e = self.Yf - self.Tf
v = P_ff + self.Kp * e + self.I
u = clip(v, 0.0, 30.0)  # 히터 30 W""", "py", 10, "피드포워드 + 동일 필터 PI: 측정 잡음만 걸러냄")
arrow(s, 9.05, 3.55, 9.3, 3.55, TEAL)
code(s, 9.35, 2.3, 3.55, 2.55, "update() · 출력과 상태 갱신", """# 포화 시 적분 누적 방지
self.I += (self.Ki * e
   + self.Kaw * (u - v)) * dt
# 모델 상태를 피드포워드로 전진
self.xh = a * self.xh \\
   + (1 - a) * g * P_ff
return u   # → 히터 MOSFET PWM""", "py", 10, "출력: 히터 전력 → plant.step()")
img(s, V4("img/c_temp.png"), 0.5, 5.4, 5.0, 1.6)
bar(s, 5.7, 5.25, 3.6, 1.95, ["정착 ±0.5 °C", "외란 복귀 ±0.2 °C"], [("선행 장비", (114, 289)), ("개선 장비", (81, 73))], "온도 응답 (s)", fmt='0', size=10)
tb(s, 9.45, 5.35, 3.45, 1.6, "45→65 °C 설정 변경에서 정착 시간은 114→81 s, 열손실 외란 후 복귀는 289→73 s로 줄었고 오버슈트는 0 °C이다.", 12.5, line=1.18)

# 27 정밀 공급 제어
s = slide("정밀 공급 제어 알고리즘")
lead(s, "공급 모델은 스텝 펄스, 백래시, 플런저 강성과 마찰을 시간 단계마다 계산한다. 제어기는 감속 중 추가 압축량까지 예측해 마찰 문턱에서 목표 유량으로 전환하고, 공급 중에는 저장부 잔량으로 유량을 보상한다.", h=0.9)
code(s, 0.5, 2.3, 4.0, 2.75, "supply_midterm.py · Motion.tick()", """self.speed += clip(goal - self.speed,
          -self.accel*dt, self.accel*dt)
travel = pulses * self.dx
lost = min(self.lash, travel)  # 백래시
self.lash -= lost
self.spring += travel - lost
if self.stiffness*self.spring >= self.fs:
    stroke = self.spring \\
           - self.fk / self.stiffness
    self.volume += stroke * self.A""", "py", 10, "시린지·모터 모델: 정지 마찰을 넘을 때 토출")
arrow(s, 4.55, 3.65, 4.8, 3.65, TEAL)
code(s, 4.85, 2.3, 4.1, 2.75, "supply_midterm.py · run_supply()", """vg = q / (60 * m.A)  # 목표 속도
brake = max(0.0, (m.speed**2 - vg**2)
              / (2 * m.accel))
if m.force + m.stiffness*brake \\
        >= m.fs - 0.3:
    priming = False; qq = q
else:
    qq = 100.0  # 빠른 축력 형성""", "py", 10, "예측 제동 프라이밍: 과토출 없이 첫 토출 단축")
arrow(s, 9.0, 3.65, 9.25, 3.65, TEAL)
code(s, 9.3, 2.3, 3.6, 2.75, "simulator/src/app.js  tick()", """if (o.motor) {
  Qcmd = S.c.Q;
  if (S.sup.state === 'DISPENSING'
      && S.V < 30)   // 잔량 µL
    Qcmd = Math.min(100,
      S.c.Q + (30 - S.V) * 2);
}
S.V += Qs * dt / 60;""", "js", 10, "저장부 잔량 보상: 공급 부족 시 유량 증가")
bar(s, 0.5, 5.45, 4.5, 1.75, ["1", "5", "10", "25", "50", "100"], [("선행 장비", (1.62, 1.62, 1.62, 1.62, 0.9, 0.64)), ("개선 장비", (1.32, 0.9, 0.82, 0.68, 0.64, 0.58))], "유량별 첫 토출 시간 (s), 가로축 µL/min", fmt='0.00', size=9)
img(s, V4("img/c_supply.png"), 5.2, 5.4, 4.0, 1.75)
tb(s, 9.45, 5.45, 3.45, 1.6, "25 µL/min에서 첫 토출은 1.62→0.68 s로 줄었고, 1–100 µL/min 전 구간에서 누적 토출 오차는 ±0.2 % 이내이다.", 12.5, line=1.18)

# 28 유동 모델
s = slide("모세관 유동 모델 및 2차원 수치해석")
lead(s, "셀 간극을 0.4 mm 격자로 나누고 Hele-Shaw 근사로 압력장을 푼다. 국부 간극 h는 범프 위에서 (간극 − 범프 높이)로 줄어들어 유동 컨덕턴스 h³/12μ에 반영되고, 온도는 점도 μ(T)를 통해 열 모델과 연결된다.", h=0.9)
eq(s, 0.6, 2.2, 6.5, [("∇·( h³ / 12μ(T) ∇p ) = 0        선단:  p = −2γ cosθ / h", 0)], 16)
code(s, 0.5, 2.75, 4.2, 2.6, "hs2d.py · 압력장 계산", """Gij = 2*gi*gj / (gi + gj)  # 면 컨덕턴스
diag[k] += Gij[k]           # 충전 셀 사이
rhs[k]  += Gij[k] * pfix[jflat[k]]  # 선단 -Pc
A = sp.csr_matrix((vals, (rows, cols)))
p = spla.spsolve(A.tocsc(), rhs)""", "py", 10, "희소 행렬로 압력을 풀고 선단 셀 유입량 계산")
arrow(s, 4.75, 4.05, 5.0, 4.05, TEAL)
code(s, 5.05, 2.75, 4.0, 2.6, "hs2d.py · 보이드 판정", """un = open_ & (f < 1 - 1e-12) & ~void
lab, nlab = ndimage.label(un)
vent = set(np.unique(lab[:, -1])) - {0}
trapped = np.isin(lab, [l for l in
   range(1, nlab+1) if l not in vent])
void |= trapped   # 출구와 끊긴 미충전""", "py", 10, "출구와 연결되지 않은 미충전 영역 = 갇힌 공기")
img(s, FIG("flow_void_maps.png"), 9.3, 2.2, 3.6, 3.15, "200 µm 셀 최종 상태: 평판·정렬·엇갈림")
table(s, 0.5, 5.85, 8.55, [["검증 항목", "결과", "의미"], ["평판 해석해 비교", "13.436 s 대 13.436 s", "수치 해석의 기본 정확도"],
                           ["체적 보존", "최대 오차 2.8×10⁻¹³", "질량 보존"], ["시간·격자 수렴", "변화 0.032 % 이하", "격자 의존성 없음"]], [2.6, 2.6, 3.35], 11.5, 0.3)
tb(s, 9.3, 5.85, 3.6, 1.1, "브라우저는 같은 식을 0.4 mm 격자로, Python 정밀 계산은 0.25 mm 격자로 푼다 (200 µm 셀 13.39 s 대 13.55 s).", 12, MUTE, line=1.15)

# 29 영상 처리
s = slide("영상처리·선단 추적·보이드 분류·점도 보정")
lead(s, "기준 마커 4개로 영상을 정합한 뒤 행마다 수지 구간의 끝을 찾고 중앙값으로 선단을 정한다. 상대 선명도와 대비로 신뢰도를 계산해 낮으면 위치를 내보내지 않으며, 추적한 선단 속도로 점도 계수를 보정해 충전 시간 예측을 갱신한다.", h=0.9)
code(s, 0.5, 2.3, 4.15, 2.75, "vision2.py · Tracker.step()", """x = float(np.median(fr))  # 행별 선단
crel = contrast / max(ref, 1.0)
srel = sharp / max(ref, 1.0) ** 2
conf = min(1, srel/SHARP_REL_OK) \\
     * min(1, crel/CONTRAST_REL_OK)
if conf < self.conf_min:
    st = "STOP" if t - self.low_since \\
         > self.stop_after_s else "LOW_CONF"
    return dict(state=st, x=None)""", "py", 10, "신뢰도가 낮으면 출력 보류, 0.2 s 지속 시 보호 정지")
arrow(s, 4.7, 3.65, 4.95, 3.65, TEAL)
code(s, 5.0, 2.3, 3.95, 2.75, "vision2.py · voids_from_dark()", """nd = ~dark & ~bm   # CAD 범프 마스크 제외
n, lab, st, _ = cv.connectedComponents\\
    WithStats(nd.astype(np.uint8), 8)
for i in range(1, n):
    x0, y0, w, h, a = st[i]
    if a < min_px: continue
    if x0 + w >= lim: continue  # 선단부
    out |= lab == i""", "py", 10, "선단 뒤 밝은 영역 중 범프가 아닌 것 = 보이드")
img(s, FIG("vision_defect_example.png"), 9.2, 2.3, 3.7, 2.75, "범프 마스크를 적용한 보이드 분류")
bar(s, 0.5, 5.45, 5.0, 1.8, ["정상", "저조도", "저대비", "일시 가림"], [("선행 장비", (45.97, 45.97, 0, 42.77)), ("개선 장비", (97.6, 97.6, 97.6, 95.97))], "선단 출력 비율 (%), 신규 검증 세트", fmt='0.0', size=9, maxv=120)
bar(s, 5.65, 5.45, 3.4, 1.8, ["100µm·65°C", "200µm·35°C", "300µm·55°C"], [("보정 전", (23.9, 24.3, 22.35)), ("보정 후", (2.52, 3.03, 0.53))], "충전 시간 예측 오차 (%)", fmt='0.0', size=9)
tb(s, 9.2, 5.45, 3.7, 1.8, ["선단 평균 오차 0.252→0.073 mm.", (B("보이드 F1 0.778로 목표 0.90 미달", WARN),), "0.5 mm² 이상 보이드는 94 % 검출하였고 미세 보이드는 고해상도 촬영으로 개선할 과제이다."], 12, line=1.15, space=3)

# 30 최적화와 추천
s = slide("범프 배열 최적화 및 공정 조건 추천")
lead(s, "범프 조합 72개를 2D 솔버로 평가해 충전 시간, 보이드 면적률, 선단 비대칭의 파레토 전선에서 최적 셀을 골랐다. 공정 추천은 온도·간극·유량·저장량·셀 360개 조합 중 제약을 만족하는 최단 사이클을 제시한다.", h=0.9)
code(s, 0.5, 2.3, 4.1, 2.75, "optimize.py · bump_candidates()", """for arr in ("inline", "staggered"):
  for d in (0.8, 1.0, 1.3, 1.6):
    for p in (2.5, 3.0, 3.5, 4.0):
      for hb in heights:  # 25,45,65
        if d >= 0.95*p or p-d < 0.3 \\
           or hb >= gap_um: continue
        g = CellGeometry(gap_um=gap_um,
              array=arr, bump_d_mm=d,
              pitch_mm=p, bump_h_um=hb)""", "py", 10, "제약을 만족하는 후보 72개 생성 → hs2d로 평가")
arrow(s, 4.65, 3.65, 4.9, 3.65, TEAL)
code(s, 4.95, 2.3, 4.0, 2.75, "optimize.py · recommend()", """for T, g, Q, V0, a in product(
        temps, gaps, flows, V0s, arrays):
    r = simulate_flow1d(...)
    if void_pct > c.void_max_pct:
        reasons.append("보이드 초과")
    if r.starved.any():
        reasons.append("저장부 고갈")
feas.sort(key=lambda r: (cycle_s,
          r["void_pct"], r["resin_uL"]))""", "py", 10, "제약 판정과 정렬: 사이클 → 보이드 → 수지량")
img(s, FIG("opt_pareto.png"), 9.2, 2.3, 3.7, 2.75, "72개 후보의 파레토 전선")
img(s, V4("img/d_bumpopt.png"), 0.5, 5.45, 5.3, 1.6)
for i, (v, l) in enumerate([("32.7→28.6 s", "충전 시간 (독립 시드·조밀 격자)"), ("3.56→2.32 %", "보이드 면적률"), ("244 / 360", "기본 제약을 만족한 공정 조건")]):
    stat(s, 6.1 + i * 2.3, 5.5, 2.2, v, l, 22)

# 31 안전 상태기계
s = slide("안전 상태기계 및 오류 핸들링")
lead(s, "감시기는 매 주기 성립하는 고장 코드를 모두 판정한다. 첫 고장에서 히터와 모터를 차단하고 0.5 s 동안 함께 발생한 고장으로 근본 원인을 정하며, 리셋은 정상 상태 1.5 s 유지와 접촉기 접점 정상일 때만 허용한다.", h=0.9)
st_ = ["자가진단", "대기", "예열", "안정", "프라이밍", "공급", "충전 완료"]
for i, t in enumerate(st_):
    rect(s, 0.6 + i * 1.75, 2.3, 1.5, 0.5, WHITE, NAVY); tb(s, 0.6 + i * 1.75, 2.38, 1.5, 0.4, t, 12.5, INK, True, align=PP_ALIGN.CENTER)
    if i < 6: arrow(s, 2.1 + i * 1.75, 2.55, 2.35 + i * 1.75, 2.55, NAVY)
rect(s, 4.6, 2.95, 4.0, 0.42, RGBColor(0xF6, 0xE9, 0xE4), WARN); tb(s, 4.6, 3.0, 4.0, 0.35, "모든 상태 → 고장 래치 → 보호 정지", 12.5, WARN, True, align=PP_ALIGN.CENTER)
code(s, 0.5, 3.6, 4.0, 2.6, "safety_v2.py · checks()", """if s["estop"]: c.append("E_STOP")
if s["rtd_a_open"]: c.append("RTD_OPEN")
elif abs(s["rtd_a"]-s["rtd_b"]) > 2:
    c.append("RTD_DISAGREE")
elif s["cool_flow"] < 3.5:
    c.append("COOLING_FLOW_LOW")
if st["guard_mismatch_s"] > 0.1:
    c.append("GUARD_DISCREPANCY")""", "py", 10, "입력: 센서·가드·통신 신호 → 고장 코드 목록")
arrow(s, 4.55, 4.9, 4.8, 4.9, TEAL)
code(s, 4.85, 3.6, 4.1, 2.6, "safety_v2.py · Supervisor.step()", """if self.state != "FAULT" and codes:
    self.latched = list(codes)
    self.root = root_cause(self.latched)
    self.go(t, "FAULT")  # 히터·모터 OFF
if self.state == "FAULT":
    if t - self.t_fault <= self.capture_s:
        self.latched += new_codes
    if rise_r and t-self.good_since>=1.5 \\
       and s["edm_ok"]: self.go(t, "IDLE")""", "py", 10, "출력: 상태, 래치된 코드, 근본 원인, 출력 허가")
img(s, V4("cap/fan_log.png"), 9.2, 3.6, 3.7, 2.6, "냉각 팬 정지 주입 시 실제 상태 기록")
tb(s, 0.6, 6.6, 12.3, 0.4, "가상 고장 시나리오 42종 감지 (선행 37종), 복합 고장 8건 모두 근본 원인 일치, 전원 복귀 시 자동 재기동 0건.", 13, NAVY, True)

# ══════════════════════════════════════════════ 05 통합 시뮬레이터 및 공정 실습
divider(5, ["CAD 기반 통합 3D 시뮬레이터", "시뮬레이션 영상과 라이브 시연", "온라인 공정 실습과 학생 실험 A–E"], V4("img/s_ui.png"))

# 33 3D 시뮬레이터 구현
s = slide("CAD 기반 통합 3D 시뮬레이터 구현")
lead(s, "CAD 부품 120개를 GLB로 변환해 three.js로 렌더링한다. 메시 이름이 BOM 부품 ID와 같아 부품을 클릭하면 재질·크기·도면 번호가 표시되고, 분해와 투시 모드로 내부 구조를 확인할 수 있다.", h=0.7)
img(s, V4("cap/v3d_all.png"), 0.5, 2.05, 6.2, 3.55, "장비 전체 3D 모델 (회전·확대)")
img(s, V4("cap/explode_cell.png"), 6.9, 2.05, 3.0, 1.7, "분해 조립")
img(s, V4("cap/xray_box.png"), 9.95, 2.05, 2.95, 1.7, "투시 모드: 제어함 내부")
img(s, V4("cap/part_heater.png"), 6.9, 3.95, 3.0, 1.65, "부품 클릭: 필름 히터 정보")
img(s, V4("cap/part_syringe.png"), 9.95, 3.95, 2.95, 1.65, "부품 클릭: 시린지")
tb(s, 0.6, 6.0, 12.3, 0.9, "3D 장비는 표시용 모델이 아니라 계산 결과로 움직인다. 시린지 캐리지 위치는 공급 모델의 누적 이동량으로, 히터 색은 열 모델의 온도로, 셀 상부의 충전 지도는 2D 유동 솔버의 결과로 갱신된다.", 13.5, line=1.2)

# 34 실행 구조
s = slide("시뮬레이션 실행 구조 및 연산 과정")
img(s, V4("img/d_exec.png"), 0.5, 1.3, 6.2, 3.3)
code(s, 6.95, 1.3, 5.95, 3.3, "simulator/src/app.js  tick(dt)", """const o = S.sup.step(S.t, dt, inputs()); // 안전
let P = 0;
if (o.heater) P = S.ctrl.update(            // 온도
    S.c.Tset, Tm, dt, S.plant);
S.plant.step(P, dt);                        // 열
for (let i = 0; i < n; i++)                 // 공급
  Qs += S.syr.step(Qcmd, dt / n) / n;
S.V += Qs * dt / 60;                        // 저장부
const r = S.flow.step(S.plant.Tc, S.V, Qs, rem);
S.V = Math.max(0, S.V - r.Qcell*r.dt/60);   // 유동""", "js", 10.5)
tb(s, 0.6, 4.85, 6.1, 2.1, ["한 주기는 안전 판정 → 온도 제어 → 열 모델 → 공급 모델 → 저장부 질량수지 → 2D 유동 순서로 계산된다. 각 단계의 출력이 다음 단계의 입력이므로, 사용자가 온도를 바꾸면 점도와 충전 속도가, 유량을 바꾸면 저장부 잔량과 공급 제한 여부가 함께 달라진다.",
                            "안전 감시가 출력을 막으면 히터와 모터 계산이 즉시 0으로 바뀌어 장비 전체가 보호 정지 상태로 이행한다."], 13.5, line=1.2, space=6)
for i, (p, c) in enumerate([("cap/preheat_3d.png", "예열"), ("cap/priming_3d.png", "프라이밍"), ("cap/disp_mid_3d.png", "충전 중"), ("cap/done_right.png", "충전 완료")]):
    img(s, V4(p), 6.95 + i * 1.5, 4.95, 1.42, 1.6, c)

# 35 정상·이상 운전
s = slide("정상 운전·이상 운전·결과 분석")
img(s, V4("cap/done_full.png"), 0.5, 1.3, 6.3, 3.75, "정상 운전 완료: 45 °C, 25 µL/min, 200 µm 정렬 셀")
img(s, V4("cap/done_charts.png"), 7.0, 1.3, 5.9, 1.75, "온도·공급·충전 그래프")
img(s, V4("cap/fan_3d.png"), 7.0, 3.3, 2.9, 1.75, "냉각 팬 정지 → 보호 정지")
img(s, V4("cap/guard_3d.png"), 10.0, 3.3, 2.9, 1.75, "가드 채널 불일치 → 보호 정지")
table(s, 0.5, 5.45, 7.2, [["운전", "주요 결과"], ["정상 운전", "안정 도달 72.9 s, 충전 14.50 s, 선단 실측 19.28 / 추적 19.32 mm"],
                          ["카메라 가림", "공급 중 영상 추적 실패 → 보호 정지, 원인 표시"], ["가드 불일치", "0.1 s 불일치 판정 → 출력 차단, 감시형 리셋 대기"]], [1.6, 5.6], 12, 0.37)
tb(s, 7.95, 5.45, 4.95, 1.5, "운전 기록과 그래프는 CSV로 저장할 수 있어 학생이 예측값과 결과를 비교 분석하는 실습 자료로 사용한다. 공정 조건 추천과 Python 정밀 계산도 같은 화면에서 실행한다.", 13, line=1.2)

# 36 영상
s = slide("최종 시뮬레이션 영상")
mv = OLD("Presentation_Demonstration.mp4")
s.shapes.add_movie(mv, Inches(0.6), Inches(1.3), Inches(9.0), Inches(5.06), poster_frame_image=OLD("clip_poster.png"), mime_type="video/mp4")
tb(s, 9.9, 1.35, 3.0, 5.4, [(B("발표용 편집본 58초", NAVY),), "장비 전체 구조 → 분해 조립 → 공정 조건 설정 → 예열·프라이밍·공급 → 충전과 보이드 → 고장 주입과 보호 정지",
                            "화면을 클릭하면 재생된다. 한국어 자막을 포함한다.", "전체 영상(3분 57초)은 학생 실험 A–E와 공정 추천을 포함하며 최종 산출물로 함께 제출한다."], 13.5, line=1.22, space=10)

# 37 라이브 시연
s = slide("통합 3D 시뮬레이터 라이브 시연")
img(s, V4("cap/ui_full.png"), 0.5, 1.3, 7.6, 4.5, link=SIM)
tb(s, 0.6, 5.95, 7.5, 1.0, [[B("▶ 시뮬레이터 실행  "), ("ThermoFlow-EDU 2.0 통합 3D 시뮬레이터", {"link": SIM, "color": TEAL, "bold": True})],
                            "브라우저에서 바로 실행된다. 같은 프로그램을 오프라인 HTML 파일로도 제공하며, 실행이 어려우면 앞 장의 영상을 사용한다."], 13.5, line=1.2)
tb(s, 8.4, 1.35, 4.5, 0.4, "시연 순서 (약 50초)", 17, NAVY, True)
for i, (t, d) in enumerate([("장비 탐색", "회전·확대, 부품 클릭, 분해 슬라이더"), ("조건 설정", "간극 200 µm, 정렬 셀, 45 °C, 25 µL/min"), ("정상 공정", "START → 예열 → 프라이밍 → 공급"),
                            ("결과 확인", "충전 지도, 선단과 보이드, 그래프"), ("고장 주입", "냉각 팬 정지 → 보호 정지와 근본 원인"), ("복귀", "고장 해제 → RESET → 대기")]):
    y = 1.9 + i * 0.78
    tb(s, 8.4, y, 0.5, 0.4, f"{i+1}", 18, TEAL, True); tb(s, 8.9, y, 4.0, 0.3, t, 14, INK, True); tb(s, 8.9, y + 0.3, 4.0, 0.35, d, 12, BODY)

# 38 공정 실습 홈페이지
s = slide("온라인 공정 실습 홈페이지")
img(s, V4("cap/hp_c_lab.png"), 0.5, 1.3, 6.4, 4.2, "공정 조건 실습실: 조건 입력, 2D 충전 지도, 결과 지표")
img(s, V4("cap/hp_c_batch.png"), 7.1, 1.3, 2.85, 2.0, "여러 조건 묶음 실행")
img(s, V4("cap/hp_c_charts.png"), 10.05, 1.3, 2.85, 2.0, "조건별 비교 그래프")
tb(s, 7.1, 3.6, 5.8, 2.0, ["통합 3D 시뮬레이터가 장비 운전과 고장 대응을 다룬다면, 홈페이지는 공정 조건과 충전 결과의 관계를 반복 탐구하는 학습 도구이다. 설치 없이 브라우저에서 열리며 계산은 Web Worker에서 수행해 화면이 멈추지 않는다.",
                            "온도·간극·배열·유량을 바꿔 여러 조건을 한 번에 실행하고, 충전 시간과 보이드를 표와 그래프로 비교한 뒤 CSV로 내려받아 보고서에 활용한다."], 13, line=1.2, space=6)
tb(s, 0.6, 5.95, 12.3, 1.0, [[B("▶ 공정 실습 홈페이지  "), (LAB, {"link": LAB, "color": TEAL})],
                             "Python 엔진과 48개 조건 비교: 충전 완료 48/48, 충전 시간 차이 중앙값 2.7 % (최대 4.2 %), 보이드 차이 최대 0.60 %p"], 13.5, line=1.2)

# 39 학생 실험 A–E
s = slide("학생용 가상 실험 A–E")
lead(s, "다섯 개 실험은 공정 변수 하나씩을 바꾸며 언더필 공정의 원리와 장비 운전을 단계적으로 학습하도록 구성하였다. 학생은 결과를 먼저 예측해 입력하고, 실행 후 예측·결과·오차를 표와 그래프로 비교한다.", h=0.7)
for i, (p, c) in enumerate([("expA_crop.png", "A  간극"), ("expB_crop.png", "B  온도"), ("expC_crop.png", "C  공급 부족"), ("expD_crop.png", "D  영상 오류·안전"), ("expE_crop.png", "E  범프 배열")]):
    img(s, OLD(p), 0.5 + i * 2.5, 2.0, 2.35, 2.15, c)
table(s, 0.5, 4.45, 12.4, [["실험", "바꾸는 조건", "학습 내용", "대표 결과"],
                           ["A 간극", "100 / 200 / 300 µm", "간극과 모세관압·유동 저항의 관계", "26.8 / 13.4 / 8.9 s"],
                           ["B 온도", "35 / 45 / 55 / 65 °C", "온도에 따른 점도와 충전 속도", "온도 상승 시 충전 단축"],
                           ["C 공급 부족", "저장량 225·65 µL × 유량 1·25 µL/min", "공급과 모세관 흡입의 질량수지", "저유량에서 공급 제한 충전"],
                           ["D 영상 오류·안전", "공급 중 카메라 가림, 가드 채널 이상", "추적 신뢰도와 보호 정지", "출력 보류 후 정지, 원인 표시"],
                           ["E 범프 배열", "평판 / 정렬 / 엇갈림 / 최적", "범프에 의한 지연과 보이드", "최적 셀에서 충전·보이드 감소"]], [1.9, 3.6, 3.9, 3.0], 12.5, 0.42)

# ══════════════════════════════════════════════ 06 성능 검증 및 설계 개선
divider(6, ["공학해석과 통합 검증", "개선 전후 성능 비교", "주요 설계 개선 사례"], FIG("flow_model_verification.png"))

# 41 공학해석 및 통합 검증
s = slide("공학해석 및 통합 검증")
lead(s, "성능 비교에 앞서 모델의 정확도, 두 구현의 일치, 배포본의 독립 실행을 단계별로 확인하였다. 모든 성능 수치는 디지털 트윈 계산 결과이다.", h=0.7)
table(s, 0.5, 2.05, 7.4, [["검증 단계", "확인 내용", "결과"],
                          ["선행 장비 재현", "기준선이 중간고사 기록과 일치", "정착 114 s, 24조건 18/6"],
                          ["유동 해석해", "2D 솔버와 평판 이론값", "13.436 s 대 13.436 s"],
                          ["수렴·보존", "시간·격자 의존성, 체적 보존", "0.032 % 이하, 2.8×10⁻¹³"],
                          ["열·구조 해석", "CalculiX 온도 균일도와 간극 변화", "0.42 °C, 0.47 µm"],
                          ["회로 검증", "넷리스트 규칙 검사, SPICE 안전 체인", "오류 0건, 10/10"],
                          ["Python–JavaScript", "같은 입력에서 두 구현 비교", "18개 조건 통과"],
                          ["자동 시험", "기능별 회귀 시험 (pytest)", "33개 통과"],
                          ["배포본 실행", "새 환경에서 압축 해제 후 실행", "19/19 통과"],
                          ["홈페이지 엔진", "Python 결과와 비교", "48조건, 최대 4.2 %"]], [2.0, 3.1, 2.3], 12, 0.42, hl_col=2)
img(s, FIG("flow_model_verification.png"), 8.15, 2.05, 4.75, 2.3, "유동 솔버 시간·격자 수렴과 체적 보존")
img(s, FIG("fea_contact.png"), 8.15, 4.65, 4.75, 2.25, "셀 접촉 구조해석")

# 42 개선 전후 비교
s = slide("개선 전후 주요 성능 비교")
bar(s, 0.4, 1.25, 4.2, 2.6, ["정착", "외란 복귀"], [("선행 장비", (114, 289)), ("개선 장비", (81, 73))], "온도 제어 (s)", fmt='0')
bar(s, 4.65, 1.25, 4.1, 2.6, ["완료 조건", "공통 18조건 사이클"], [("선행 장비", (18, 254.6)), ("개선 장비", (24, 133.1))], "24조건 통합 운전", fmt='0.#')
bar(s, 8.8, 1.25, 4.1, 2.6, ["선단 출력 (%)", "감지 고장 (종)"], [("선행 장비", (46.0, 37)), ("개선 장비", (97.6, 42))], "영상·안전", fmt='0.#')
rows = [["항목", "선행 장비", "개선 장비", "변화", "비교 조건"],
        ["예열 정착 (±0.5 °C)", "114 s", "81 s", "−29 %", "45→65 °C 설정 변경"],
        ["첫 토출", "1.62 s", "0.68 s", "−58 %", "25 µL/min, 같은 공급 모델"],
        ["24조건 완료", "18 / 24", "24 / 24", "+6건", "공급 보상 효과 포함"],
        ["공통 18조건 평균 사이클", "254.6 s", "133.1 s", "−48 %", "같은 모델 재계산 시 235.4 s 기준 −43 %"],
        ["선단 평균 오차", "0.252 mm", "0.073 mm", "−71 %", "합성 영상 신규 검증 세트"],
        ["보이드 검출 F1", "기능 없음", "0.778", "목표 0.90 미달", "0.5 mm² 이상 94 % 검출"]]
t = table(s, 0.5, 4.0, 12.4, rows, [2.9, 1.7, 1.7, 1.8, 4.3], 12.5, 0.37, align="lrrrl", hl_col=2)
tb(s, 0.5, 6.75, 12.4, 0.3, "목표 달성: 최초 목표 12개 중 11개, 추가 목표 11개 중 11개. 미달 항목은 보이드 검출 F1 하나이다.", 11.5, MUTE)

# 43 설계 개선 사례
s = slide("주요 설계 개선 및 검증 과정")
table(s, 0.5, 1.3, 12.4, [["발견한 문제", "원인 분석", "개선", "재검증", "기록"],
                          ["CAD 간섭 8건, 셀 인출 동선 충돌", "초기 모듈 배치", "배치 수정, 좌표 치수 자동 기입", "간섭 0건, 정비 동선 6/6", "PR #23"],
                          ["셀 충전 체적이 저장부 유출보다 4.7–7.3 % 큼", "빈 선단 격자의 계산상 역류", "해당 단계 격자 차단 후 압력 재계산", "체적 오차 0.0004 %", "PR #23"],
                          ["예열 정착 지연", "히터 포화 중 적분 누적", "모델 피드포워드, 적분 누적 방지", "114 → 81 s", "Issue #1, PR #14"],
                          ["첫 토출 지연", "백래시와 정지 마찰", "예압 너트, 예측 제동", "1.62 → 0.68 s", "PR #23"],
                          ["1 µL/min에서 충전 중단", "흡입량이 공급량보다 커 저장부 고갈", "잔량 기반 공급 보상", "24 / 24 완료", "PR #23"],
                          ["범프 셀 충전 지연과 보이드", "범프 뒤 선단 합류로 공기 포획", "72개 후보 최적화, 최적 셀 도면화", "충전 −13 %, 보이드 −35 %", "PR #23"],
                          ["단일 채널 가드의 지락 미검출", "한 접점만 감시", "2채널 역상 접점, 0.1 s 불일치 판정", "가드 고장 검출", "PR #23"],
                          ["반사광에서 선단 오출력", "밝기 임계값 흔들림", "신뢰도 정규화, 반사광 감지", "1 mm 이상 오출력 0건", "PR #23"]],
      [3.0, 2.75, 2.95, 2.1, 1.6], 12, 0.53)
tb(s, 0.5, 6.25, 12.4, 0.7, "각 사례는 문제 발견 → 원인 분석 → 하드웨어·코드 수정 → 같은 조건 재검증 순서로 진행하였고, GitHub Issue·Pull Request와 README의 문제 해결 기록에 남겼다.", 13.5, line=1.2)

# ══════════════════════════════════════════════ 07 개발 관리 및 최종 산출물
divider(7, ["GitHub 저장소와 README", "Branch·Issue·PR 개발 이력", "최종 개발 결과물과 결론"], OLD("gh_readme.png"))

# 45 GitHub 저장소
s = slide("GitHub 저장소 및 README")
img(s, OLD("gh_readme.png"), 0.5, 1.3, 5.6, 3.9, "README: 장비 개요와 산출물", link=REPO, border=True)
img(s, OLD("gh_readme_trouble.png"), 6.3, 1.3, 2.9, 3.9, "README 문제 해결 기록", border=True)
table(s, 9.4, 1.3, 3.5, [["폴더", "내용"], ["cad/", "CAD 스크립트, STEP, GLB"], ["drawings/", "도면 PDF·SVG·DXF, BOM"], ["electronics/", "KiCad, SPICE"],
                         ["src/thermoflow/", "물리 모델·제어"], ["simulator/", "3D 시뮬레이터"], ["validation/", "검증 CSV·그래프"], ["tests/", "자동 시험 33개"], ["docs/", "보고서·매뉴얼"]], [1.45, 2.05], 11, 0.43)
tb(s, 0.6, 5.6, 12.3, 1.4, [[B("▶ "), (REPO, {"link": REPO, "color": TEAL})],
                            "README는 장비 개요, 시스템 구조, 제어 로직과 알고리즘, 12건의 문제 해결 기록, 설치와 실행 방법으로 구성하였다. 설계 도면, 소스 코드, 시뮬레이션 실행 파일과 검증 데이터를 한 저장소에서 폴더별로 관리한다."], 13.5, line=1.2, space=6)

# 46 Branch·Issue·PR
s = slide("Branch·Issue·PR 기반 개발 및 산출물 관리")
flow_ = ["Issue 등록", "기능별 Branch", "Commit", "테스트", "Pull Request", "코드 검토", "main 병합"]
for i, t in enumerate(flow_):
    rect(s, 0.6 + i * 1.77, 1.3, 1.55, 0.55, WHITE, NAVY); tb(s, 0.6 + i * 1.77, 1.4, 1.55, 0.4, t, 12.5, INK, True, align=PP_ALIGN.CENTER)
    if i < 6: arrow(s, 2.15 + i * 1.77, 1.575, 2.37 + i * 1.77, 1.575, NAVY)
table(s, 0.5, 2.15, 7.4, [["PR", "Branch", "내용", "상태"],
                          ["#14", "fix/issue-01-baseline-recalibration", "기준선 재보정, 온도 제어기 재튜닝", "12/8 병합"],
                          ["#21", "fix/issue-02-24conditions", "중간고사 24조건 18/6 재현", "12/8 병합"],
                          ["#22", "feat/interfaces-handoff", "설계 입력 인터페이스 반영", "12/8 병합"],
                          ["#23", "feat/flow-partial-bumps", "하드웨어·해석·영상·시뮬레이터", "12/8 병합"],
                          ["#24", "feat/video-calibration-report", "점도 보정, 시연 영상, 보고서", "12/8 병합"],
                          ["#25", "docs/final-report", "최종 산출물 정리", "12/9 병합"],
                          ["#26–28", "docs/…", "보고서 재작성, 홈페이지, README", "검토 중"]], [0.75, 2.9, 2.75, 1.0], 11, 0.42)
table(s, 8.2, 2.15, 4.7, [["산출물", "관리 방식"], ["CAD·도면", "생성 스크립트와 PDF·SVG·DXF"], ["회로·배선도", "KiCad 원본과 PDF"], ["소스 코드", "Python·JavaScript, pytest"],
                          ["시뮬레이터", "빌드 HTML 단일 파일"], ["영상·대용량", "저장소 외 최종 패키지"], ["펌웨어", "작성하지 않음"]], [1.5, 3.2], 11.5, 0.42)
tb(s, 0.5, 5.75, 12.4, 1.2, "Issue 18건 중 17건 완료, PR 10건 중 7건 병합, main 커밋 44개이다. 각 PR에는 변경 요약, 검증 명령, 결과 수치를 기록하였다. 병합 전 검토는 AI 코드 검토 도구로 수행하였으며 사람 리뷰어의 승인 기록은 없다. 펌웨어 바이너리는 작성하지 않았다.", 13.5, line=1.2)

# 47 최종 결과물
s = slide("최종 개발 결과물")
cols = [(V4("img/hero_front.png"), "01  교육용 하드웨어 장비 설계", ["CAD 120개 부품과 STEP", "조립도·분해 조립도·부품도 24장", "BOM 120행", "KiCad 회로도·배선도·SPICE"]),
        (V4("cap/done_full.png"), "02  시뮬레이션 소프트웨어", ["Python 물리 모델·제어 소스 코드", "통합 3D 시뮬레이터 실행 파일", "온라인 공정 실습 홈페이지", "시연 영상 (전체·발표용)"]),
        (FIG("flow_void_maps.png"), "03  상세 설계 도면 및 데이터", ["기계 설계 도면집·전자회로 설계집", "구조·열·유동 해석 결과", "검증 CSV와 그래프", "GitHub 저장소와 재현 자료"])]
for i, (p, t, its) in enumerate(cols):
    x = 0.5 + i * 4.17
    img(s, p, x, 1.3, 3.95, 2.55)
    tb(s, x, 4.05, 3.95, 0.4, t, 16, NAVY, True)
    hline(s, x, 4.5, 3.95, RULE)
    tb(s, x, 4.6, 3.95, 1.5, its, 13, BODY, space=4)
tb(s, 0.5, 6.35, 12.4, 0.6, "지원 문서: 최종 기술 보고서, 설계서 7권, 학생 실습 매뉴얼, 발표 자료. 교수님이 제시한 포트폴리오 구성인 설계 도면, 소스 코드, 시뮬레이션 영상과 실행 파일을 모두 포함한다.", 12.5, MUTE, line=1.2)

# 48 결론
s = slide("결론 및 교육적 활용")
img(s, V4("img/hero_iso.png"), 0.5, 1.3, 3.9, 2.9)
img(s, V4("cap/ui_full.png"), 4.55, 1.3, 4.3, 2.9)
img(s, A("ga_front.png"), 9.0, 1.3, 3.9, 2.9, border=True)
tb(s, 0.6, 4.5, 12.3, 2.5, ["중간고사에서 설계한 교육용 언더필 장비를 바탕으로 하드웨어를 개선하고, 공통 설계 데이터와 물리 모델을 이용한 디지털 트윈 시뮬레이터를 개발하였다. 가상 운전으로 장비의 작동 특성을 검증하며 범프 셀, 열관리, 정밀 공급부, 안전 구조를 개선하였고, 그 결과를 제작 도면과 BOM에 반영하였다.",
                            "최종적으로 교육용 장비의 상세 설계, 실제로 실행되는 소프트웨어, 공학해석 결과와 제작 도면을 확보하였다. 학생은 이 장비와 시뮬레이터로 언더필 공정의 원리를 예측하고 확인하며, 반도체 장비를 설계하고 가상으로 검증하는 과정을 경험할 수 있다. 다음 단계는 시작품 제작과 측정 데이터에 의한 모델 보정이다."], 15, line=1.25, space=10)

out = os.path.join(H, "ThermoFlow2_Final_Presentation.pptx"); prs.save(out); print("slides", N[0], out)
