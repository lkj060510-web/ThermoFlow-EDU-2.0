"""발표 PPTX 생성 (python-pptx). 수치는 results/*.csv 의 시뮬레이션 결과."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda n: os.path.join(ROOT, "figures", n)
V = lambda n: os.path.join(ROOT, "video", "build", n)
FONT = "Malgun Gothic"; NAVY = RGBColor(0x0A, 0x3C, 0x6E); ORANGE = RGBColor(0x9A, 0x55, 0x00)
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
blank = prs.slide_layouts[6]

def tb(s, x, y, w, h, lines, size=18, bold=False, color=RGBColor(0x11, 0x11, 0x11), bullet=False):
    t = s.shapes.add_textbox(x, y, w, h).text_frame; t.word_wrap = True
    for i, ln in enumerate(lines):
        p = t.paragraphs[0] if i == 0 else t.add_paragraph()
        r = p.add_run(); r.text = ("• " if bullet else "") + ln; r.font.size = Pt(size); r.font.bold = bold; r.font.name = FONT; r.font.color.rgb = color
        p.space_after = Pt(6)
    return t

def slide(title, label="시뮬레이션 결과 · 실측 아님"):
    s = prs.slides.add_slide(blank)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, Inches(0.85)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb(s, Inches(0.4), Inches(0.12), Inches(10.5), Inches(0.7), [title], 26, True, RGBColor(255, 255, 255))
    if label:
        b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.2), Inches(0.95), Inches(2.9), Inches(0.38)); b.fill.solid(); b.fill.fore_color.rgb = ORANGE; b.line.fill.background()
        tf = b.text_frame; r = tf.paragraphs[0].add_run(); r.text = label; r.font.size = Pt(12); r.font.name = FONT; r.font.color.rgb = RGBColor(255, 255, 255)
    return s

def pic(s, path, x, y, w, h):
    im = Image.open(path); r = min(w / im.width, h / im.height)
    pw, ph = int(im.width * r), int(im.height * r)
    s.shapes.add_picture(path, x + (w - pw) // 2, y + (h - ph) // 2, pw, ph)

def table(s, rows, x, y, w, colw=None, size=13):
    t = s.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(0.4) * len(rows)).table
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = str(v)
            for p in c.text_frame.paragraphs:
                for r in p.runs: r.font.size = Pt(size); r.font.name = FONT; r.font.bold = (i == 0)
    if colw:
        for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)

# 1 표지
s = prs.slides.add_slide(blank)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(s, Inches(0.8), Inches(1.6), Inches(11.5), Inches(1.5), ["ThermoFlow-EDU 2.0"], 48, True, RGBColor(255, 255, 255))
tb(s, Inches(0.8), Inches(2.7), Inches(11.5), Inches(1.5), ["지능형 정밀 제어 및 디지털 트윈 지향", "교육용 모세관 언더필(CUF) 공정 장비 고도화"], 28, False, RGBColor(220, 230, 245))
tb(s, Inches(0.8), Inches(4.8), Inches(11.5), Inches(1.5), ["Advanced Packaging 기말고사 대체 과제", "모든 결과는 직접 실행한 시뮬레이션이며, 실제 장비 제작·측정·안전 인증은 하지 않았습니다."], 18, False, RGBColor(200, 210, 225))
# 2 과제 구성
s = slide("과제 요구사항과 이번 범위", None)
tb(s, Inches(0.5), Inches(1.2), Inches(6), Inches(5.5), ["교수님 요구사항", "장비 고도화: 제어 안정성 · UI/UX · 기능 완성도 · 정밀 제어 · 오류 처리", "기술 보고서: 설계 철학 · 구조 · 트러블슈팅 · 결과", "최종 시연 + 음성 설명 시뮬레이션 동영상", "제출물: 하드웨어 도면 · 소스 코드 · 시뮬레이션 영상/파일"], 17)
tb(s, Inches(6.8), Inches(1.2), Inches(6), Inches(5.5), ["추가 목표 (학생 설정) F01–F12", "CAD·회로 재설계, 범프 셀 9종, 열·공급 설계", "정밀 제어, 영상 선단 추적, 보이드 분류", "범프 최적화, 공정 추천, 안전", "3D UI, 통합 시뮬레이터, 학생 실험 A–D"], 17)
# 3 문제점
s = slide("중간고사 1.0 의 문제점 (보고서 값 기준 재현)")
table(s, [["문제", "1.0 재현 결과"], ["온도 PI 적분 포화", "오버슈트 6.05 °C (2노드 모델)"], ["시린지 스틱-슬립", "1 μL/min 첫 토출 223.9 s, 60 s 오차 41.25 %"], ["범프 셀 영상 추적", "MAE 4.57 mm"], ["안전·오류 처리 공백", "고장 20건 중 12건만 안전 처리"], ["1D 평판 모델", "범프·보이드·공급 부족 미반영"]], Inches(0.8), Inches(1.6), Inches(11.5), [4.5, 7.0], 17)
# 4 CAD
s = slide("하드웨어 재설계 — CadQuery 43부품", "설계 모델 · 제작 안 함")
pic(s, F("cad_3d_overview.png"), Inches(0.3), Inches(1.4), Inches(6.4), Inches(5.6))
pic(s, F("cad_3d_exploded.png"), Inches(6.7), Inches(1.4), Inches(6.4), Inches(3.8))
tb(s, Inches(6.8), Inches(5.3), Inches(6.3), Inches(2), ["간섭 r1 28건 → r2 0건, 정비 경로 5/5", "히터 44×40 + Al 확산판, 카세트 전면 인출", "개방 저장부 유지 (강제 압송 아님)"], 15, bullet=True)
# 5 회로
s = slide("제어·안전 회로 — KiCad Rev E2.0, SPICE", "회로 시뮬레이션 · 인증 아님")
pic(s, F("spice_safety.png"), Inches(0.3), Inches(1.4), Inches(7.2), Inches(5.8))
tb(s, Inches(7.7), Inches(1.6), Inches(5.3), Inches(5), ["SPICE 점검 Rev D 4/6 → Rev E2 6/6", "추가: 85 °C 하드와이어 열차단, 커버 인터록, 버스 방전 저항", "KiCad 넷리스트 점검: 52넷, 불일치 0, NC 4", "공식 ERC 대체 아님 → 제작 전 재검사 필요"], 16, bullet=True)
# 6 온도
s = slide("정밀 제어 ① 온도 — PI → PI+FF+AW")
pic(s, F("control_temperature.png"), Inches(0.3), Inches(1.4), Inches(7.6), Inches(5.9))
table(s, [["지표", "1.0", "2.0"], ["오버슈트", "6.05 °C", "0.04 °C"], ["정착 (±0.2)", "364.7 s", "163.1 s"], ["외란 회복", "139.5 s", "72.4 s"]], Inches(8.1), Inches(1.7), Inches(4.9), None, 15)
tb(s, Inches(8.1), Inches(4.0), Inches(4.9), Inches(3), ["피드포워드만의 효과는 거의 없음 (0.044 → 0.042 °C)", "개선은 안티와인드업 + 이득 조정에서"], 15, bullet=True)
# 7 공급
s = slide("정밀 제어 ② 시린지 공급 (1 μL/min)")
pic(s, F("control_supply_1uL.png"), Inches(0.3), Inches(1.4), Inches(7.6), Inches(5.9))
table(s, [["지표", "1.0", "2.0"], ["첫 토출", "223.9 s", "1.26 s"], ["60 s 창 오차", "41.25 %", "0.51 %"]], Inches(8.1), Inches(1.7), Inches(4.9), None, 15)
tb(s, Inches(8.1), Inches(3.4), Inches(4.9), Inches(3.5), ["1/16 μstep, 강성 600 N/mm, 예압너트, 압력 프라이밍", "관측기 보정은 오히려 0.82 % 로 악화 → 감시용으로만 사용", "막힘 감지 3.32 s"], 15, bullet=True)
# 8 유동
s = slide("9개 범프 셀 유동 — 2D Hele-Shaw")
pic(s, F("flow_9cells.png"), Inches(0.3), Inches(1.4), Inches(8), Inches(5.9))
tb(s, Inches(8.4), Inches(1.6), Inches(4.6), Inches(5.5), ["중간고사 25.02/12.54/8.36 s 재현 (≤ 0.24 %)", "범프 셀은 25–30 % 느리고 보이드 4.5–6.7 %", "질량 보존 오차 ~1e-13", "staggered 격자 수렴 비단조 → 불확도 ±3 %"], 15, bullet=True)
# 9 영상
s = slide("영상 선단 추적 · 보이드 분류", "합성 영상 · 실제 카메라 아님")
pic(s, F("vision_tracking_compare.png"), Inches(0.3), Inches(1.4), Inches(7.6), Inches(5.9))
tb(s, Inches(8.1), Inches(1.6), Inches(4.9), Inches(5.5), ["범프 셀 MAE 4.57 → 0.15 mm", "반사 조건: 2.0 도 23 % 프레임이 0.5 mm 초과", "심한 흐림: 추정 안 하고 STOP", "보이드 객체 F1 0.95–0.97, 픽셀 F1 0.53–0.54 (목표 0.7 미달)"], 15, bullet=True)
# 10 안전
s = slide("오류 처리 · 안전 상태기계")
tb(s, Inches(0.5), Inches(1.4), Inches(12.3), Inches(1.2), ["POWER_ON → SELF_TEST → IDLE → PREHEAT → STABLE → PRIMING → DISPENSING → DONE", "고장 시 FAULT 래치 · 출력 차단 · 감시형 리셋(해제→상승에지) · 새 START 필요 · 자동 재기동 금지"], 17)
table(s, [["시험", "1.0 (Rev D)", "2.0", "원인 진단"], ["고장 20건", "12/20", "20/20", "20/20"], ["복합 고장 7건", "5/7", "7/7", "7/7"]], Inches(0.8), Inches(2.9), Inches(11.5), None, 17)
tb(s, Inches(0.8), Inches(4.6), Inches(11.5), Inches(2), ["1.0 실패 8건은 감시 기능이 없어서 (커버·센서·냉각·모터·통신 등) — 1.0 버그가 아님", "SIL 중 리셋 고착 미처리를 발견해 RESET_STUCK 추가"], 16, bullet=True)
# 11 시뮬레이터
s = slide("3D 웹 시뮬레이터 — 디지털 트윈 지향 가상 장비")
pic(s, F("sim_ui_full.png"), Inches(0.3), Inches(1.4), Inches(8.4), Inches(5.9))
tb(s, Inches(8.8), Inches(1.6), Inches(4.3), Inches(5.5), ["HTML 파일 하나, 설치·인터넷 불필요", "고장 주입 7종, 운전 CSV", "학생 실험 A–D (예측 → 실행 → 오차)", "공정 추천 (282/360 조건)", "JS ↔ Python 차이 ~1e-9"], 15, bullet=True)
# 12 최적화
s = slide("범프 최적화 · 공정 조건 추천")
pic(s, F("opt_pareto.png"), Inches(0.3), Inches(1.4), Inches(6.5), Inches(5.9))
tb(s, Inches(7.0), Inches(1.6), Inches(6), Inches(5.5), ["선택 배열: staggered d0.4 p1.6 (156개), 충전 13.29 s, 보이드 1.79 %", "추천: 35 °C · 300 μm · 1 μL/min · 120 μL → 사이클 66.3 s", "엄격 제약(보이드 ≤ 0.5 %, ≤ 200 s): '조건 없음' 출력", "Pareto 해 중 보이드 57 % 해도 있음 — Pareto ≠ 좋은 해"], 15, bullet=True)
# 13 24조건
s = slide("같은 조건 24개 통합 비교")
pic(s, F("integrated_24cond.png"), Inches(0.3), Inches(1.4), Inches(12.7), Inches(4.3))
tb(s, Inches(0.6), Inches(5.8), Inches(12.3), Inches(1.6), ["완료 21/24 → 24/24, 평균 사이클 644.2 → 215.1 s, 예열 오버슈트 17.1 → 0.06 °C", "2.0 의 저유량·소량 조건 완료는 공급 부족 피드백(유량 상향) 덕분 — 제어 전략 차이"], 15, bullet=True)
# 14 FEA
s = slide("셀 열–구조 FEA (Gmsh + CalculiX) — 나빠진 결과 포함")
table(s, [["구성", "메쉬 [mm]", "ΔT [°C]", "간극 변화 [μm]", "히터 [W]"], ["1.0", "6 / 4 / 2.8", "8.51 / 8.44 / 8.34", "0.886 / 0.887 / 0.887", "3.35"], ["2.0", "6 / 4 / 2.8", "0.42 / 0.42 / 0.41", "4.45 / 2.71 / 4.59", "4.73"]], Inches(0.6), Inches(1.6), Inches(12.1), None, 16)
tb(s, Inches(0.6), Inches(3.6), Inches(12.1), Inches(3), ["온도 균일도는 크게 개선", "간극 변화는 2.0 이 더 크고 메쉬 수렴 안 됨 → 저팽창 스페이서·육면체 요소로 재해석 필요", "히터 전력 +41 %", "축소 모델 — 상용 해석 절차 아님"], 16, bullet=True)
# 15 트러블슈팅
s = slide("트러블슈팅 — 실패 기록", None)
table(s, [["문제", "원인", "조치 · 결과"], ["CAD 간섭 28건", "box 중심 기준 착각, 배치", "기준 명시·재배치 → 0건"], ["PI 6 °C 오버슈트", "1노드 모델이 가린 적분 포화", "AW·램프·2DOF → 0.04 °C"], ["결함 F1 0.31", "경계·범프 둘레 오인", "마스크·경계 제외 → 0.54"], ["리셋 고착", "감지 규칙 없음", "RESET_STUCK 추가"], ["추천기 오선택", "평판·고갈 조건 허용", "제약 추가"], ["3D 분해 안 됨", "로컬 축 착오", "월드 좌표 확인 후 수정"]], Inches(0.5), Inches(1.2), Inches(12.3), [3.2, 4.4, 4.7], 15)
# 16 결론
s = slide("결론 · 한계", "정직성 표시")
tb(s, Inches(0.6), Inches(1.4), Inches(12.2), Inches(5.8), ["같은 조건에서 온도·공급·영상·안전·공정 사이클 모두 개선", "악화·미달: FEA 간극 변화, 히터 전력, 픽셀 F1, 관측기 보정, 반사 조건 추적", "실제 장비 제작·실측·안전 인증 없음 — 모든 수치는 시뮬레이션·이론·합성 데이터", "다음 단계: 실물 셀 1개로 μ, γcosθ, 열저항 보정 → 모델 재검증"], 20, bullet=True)
out = os.path.join(ROOT, "presentation", "ThermoFlow2_Presentation.pptx"); prs.save(out); print(out, len(prs.slides))
