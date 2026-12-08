"""발표 PPTX 생성 (python-pptx). 수치는 results/*.csv 의 시뮬레이션 결과."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda n: os.path.join(ROOT, "validation", "figures", n)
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
tb(s, Inches(0.8), Inches(2.7), Inches(11.5), Inches(1.5), ["교육용 모세관 언더필(CUF) 공정 장비 고도화", "디지털 트윈 지향 가상 장비"], 28, False, RGBColor(220, 230, 245))
tb(s, Inches(0.8), Inches(4.8), Inches(11.5), Inches(1.5), ["Advanced Packaging 기말고사 대체 과제", "모든 결과는 직접 실행한 시뮬레이션이며, 실제 장비 제작·측정·안전 인증은 하지 않았습니다."], 18, False, RGBColor(200, 210, 225))
C = lambda n: os.path.join(ROOT, "validation", "captures", n)
RD = lambda n: os.path.join(ROOT, "cad", "assembly", "render", n)
def two(title, img, bullets, label="시뮬레이션 결과 · 실측 아님", size=16):
    s = slide(title, label); pic(s, img, Inches(0.3), Inches(1.4), Inches(8.3), Inches(5.8))
    tb(s, Inches(8.8), Inches(1.5), Inches(4.3), Inches(5.6), bullets, size, bullet=True); return s
def full(title, img, label="시뮬레이션 결과 · 실측 아님", note=None):
    s = slide(title, label); pic(s, img, Inches(0.3), Inches(1.4), Inches(12.7), Inches(5.4 if note else 5.9))
    if note: tb(s, Inches(0.5), Inches(6.85), Inches(12.3), Inches(0.6), [note], 14)
    return s
# 2 요구사항
s = slide("교수님 요구사항과 추가 목표", None)
tb(s, Inches(0.5), Inches(1.2), Inches(6), Inches(5.8), ["교수님 요구사항", "중간 장비 고도화: 제어 안정성 · UI/UX · 정밀 제어 · 오류 처리", "트러블슈팅 중심 기술 보고서", "가상 시연 + 음성 설명 시뮬레이션 영상", "도면 · 소스 코드 · 시뮬레이션 파일", "GitHub: Branch · PR · 리뷰 · Issue · README"], 17)
tb(s, Inches(6.8), Inches(1.2), Inches(6), Inches(5.8), ["추가 목표 F01–F12 (학생 설정)", "CAD·회로 재설계, 범프 셀 9종, 열·공급 검토", "정밀 제어, 영상 추적, 보이드·영상 기반 보정", "범프 최적화, 공정 추천, 안전 상태기계", "3D UI, 통합 시뮬레이터, 학생 실험 A–D", "", "1.0 기준값 = 중간고사 보존 코드 재실행 (44/44 일치)"], 17)
# 3 문제점
s = slide("중간고사 1.0 의 한계 (보존 코드 재실행 기준)")
table(s, [["#", "한계", "근거 (1.0)"], ["P1", "온도 정착 느림·외란 약함", "정착 114 s, 외란 편차 1.21 °C"], ["P3", "첫 토출 지연", "1.62 s (프라이밍 max(Q,25))"], ["P4", "저유량·소량 미완료", "24조건 중 6조건 600 s 초과"], ["P5", "평판 1D 유동", "범프·보이드·공급 부족 미반영"], ["P6", "영상 추적 약함", "정상 출력 50 %, 저대비 0 %"], ["P7", "오류 처리 공백", "신규 고장 12종 중 3종 미감지"], ["P8", "UI", "고정 시나리오 1개"]], Inches(0.6), Inches(1.5), Inches(12), [0.8, 5.2, 6.0], 16)
two("하드웨어 — MC4v2 CAD 120부품", RD("assembly_iso.png"), ["Codex 부품 ID 120개, 형상은 CadQuery 재구성", "r1: 간섭 8건, 상부 인출 실패", "r2: 간섭 0, 정비 동선 6/6", "STEP · GLB · BOM 120행", "수지는 개방 저장부 → 모세관력만"], "설계 모델 · 제작 안 함")
full("도면 24장 — 좌표 치수 · 지름 · 높이 체인 · 공차표", C("CAPTURE_drawings_mc4v2.png"), "설계 도면 · 제작 안 함")
full("회로 Rev F — KiCad + 자체 ERC (오류 0, 경고 1, 돌연변이 6/6)", C("CAPTURE_kicad_revF_erc.png"), "KiCad 공식 ERC 아님", "가드 지락은 단일 채널이라 검출 불가 (경고). 첫 규칙은 결함 5개 중 2개만 검출 → 규칙 보강")
two("제어 안정성 — 모델추종 2-DOF PI", F("control_midterm_temperature.png"), ["정착 114 → 81 s", "오버슈트 0.118 → 0 °C", "외란 편차 1.21 → 0.40 °C", "이득 ±20 %: 80–82 s", "잡음 리플 0.074 → 0.214 °C (악화)", "AW 는 1.0 에도 있었음 → 방식 변경"])
two("정밀 제어 — 시린지 공급", F("control_midterm_supply.png"), ["1/16 µstep·600 N/mm 는 1.0 에 이미 있음", "신규: 예압 너트 + 축력 프라이밍", "첫 토출 1.62 → 0.58 s", "1 µL/min 900 s 과토출 0.395 µL (악화)", "25 µL/min 오차 −0.667 → +0.005 µL"])
two("유동 — CAD 범프 셀 9종 (2D Hele-Shaw)", F("flow_9cells.png"), ["평판 2D = 1D 해석해", "중간고사 1D 재현 0.24 % 이내", "엇갈림 GCI 1.44 %", "범프 셀 보이드 ≈ 3.5 % vs 평판 1.8 %", "범프가 보이드를 줄이지 못함"])
two("구조 — CalculiX 접촉/접합 (격자 3단계)", F("fea_contact.png"), ["65 °C 간극 변화 g200 +0.47 µm", "접촉 GCI 0.024 %", "접합 응력은 특이점 → 결론 제외", "Codex −0.65 µm 와 부호 반대 (미해결)"], "축소 모델 · 상용 FEA 아님")
two("영상 — Vision 2.0 (새 시드 재검증)", F("vision2_run2_summary.png"), ["1차판 실패 보존 (dim·반사광)", "정상 97.6 %, MAE 0.047 mm", "틀린 위치 출력 0", "반사광 40.8 % (과적합)", "7–9 ms/프레임"], "합성 영상 · 실제 카메라 아님")
two("영상 기반 점도 보정", F("mu_calibration.png") if os.path.exists(F("mu_calibration.png")) else F("vision2_run2_summary.png"), ["추적 선단 2–8 mm 로 k = μ_eff/μ 추정", "보정에 안 쓴 3조건으로 검증", "반사광은 출력 보류 → 보정 보류", "가상 '실제'도 같은 솔버 계열 (한계)"], "합성 · 가정 k_true")
s = slide("오류 처리 — 고장 32종 SIL")
table(s, [["시험", "1.0", "2.0"], ["중간고사 20종 감지/원인/지연", "20/20/20", "20/20/20"], ["신규 12종 감지", "9", "11"], ["복합 고장 다중 코드·근본 원인", "0", "6"], ["가드 지락", "미검출", "미검출"], ["자동 재기동", "없음", "없음"]], Inches(0.8), Inches(1.6), Inches(11.5), [6, 2.7, 2.7], 18)
tb(s, Inches(0.8), Inches(5.0), Inches(11.5), Inches(2), ["FAULT 래치 → 출력 차단 → 리셋 눌렀다 떼기 → IDLE → START 다시", "냉각 정지 + 제어함 과열 → 근본 원인 COOLING_FLOW_LOW"], 17, bullet=True)
full("UI/UX — 3D 시뮬레이터 + Python 서버", C("CAPTURE_simulator_server.png"))
two("공정 조건 추천", F("opt_pareto.png"), ["360조건 중 제약 만족 244개", "추천: 35 °C, 300 µm, 50 µL/min, 120 µL", "사이클 38.1 s, 보이드 1.66 %", "엄격 제약(보이드 ≤ 0.5 %)은 해 없음 → 이유 표시"])
two("24조건 통합 비교", F("integrated_24.png"), ["완료 18 → 24", "공통 18조건 사이클 254.6 → 130.6 s", "보이드 1.66 → 2.63 % (악화)", "C0(피드백 없음)는 18/24 → 미완료 해결은 공급 부족 피드백", "모드 B 버그 발견·정정"])
s = slide("트러블슈팅 — 결론을 바꾼 것들", None)
tb(s, Inches(0.6), Inches(1.2), Inches(12.2), Inches(6), ["1차본이 1.0 을 자체 플랜트로 계산해 개선을 부풀림 → 보존 코드 기준으로 전부 재비교 (E1–E10)", "2.0 온도 1차 튜닝이 1.0 보다 느림 (195 s) → 기각, 모델추종 재설계", "CAD r1 간섭 8건 → r2 0건 / 도면 치수 없음 지적 → 좌표 치수 자동화", "ERC 규칙이 결함 2/5 만 검출 → 6/6", "Vision 1차판 반사광에서 틀린 위치 출력 → 신뢰도·임계값 재설계, 새 시드 검증", "통합 모드 B 기본값 버그 → 재실행, 보이드 결론 정정", "AI 리뷰: 평균 집합 불일치 → 공통 18조건 재계산 후 병합"], 17, bullet=True)
s = slide("GitHub — Branch · PR · AI 리뷰 · Issue", "AI 리뷰 · 사람 리뷰 아님")
table(s, [["PR", "브랜치", "내용"], ["#13", "phase0/records", "Phase 0 재감사, Issue 12개"], ["#14", "fix/issue-01-…", "기준선 재보정"], ["#21", "fix/issue-02-…", "24조건 18/6 재현"], ["#22", "feat/interfaces-handoff", "Codex 인수 인터페이스"], ["#23", "feat/flow-partial-bumps", "하드웨어·해석·비전·시뮬레이터 (리뷰 반영 후 병합)"], ["#24", "feat/video-calibration-report", "영상·보정·보고서"]], Inches(0.6), Inches(1.6), Inches(12), [1.2, 4.3, 6.5], 16)
s = slide("결론 · 한계 · 다음 단계", "정직성 표시")
tb(s, Inches(0.6), Inches(1.2), Inches(12.2), Inches(6), ["제어 안정성·첫 토출·완료율·영상 정상 조건은 개선", "잡음 리플·저유량 과토출·보이드·반사광은 악화 또는 미달 — 그대로 보고", "실물 제작·실측·안전 인증 없음, 축소 모델 (상용 해석 아님)", "다음: 실물 셀 1개로 영상 기반 보정 파이프라인 실증, 가드 2채널화, 센서 필터"], 19, bullet=True)
out = os.path.join(ROOT, "presentation", "ThermoFlow2_Presentation.pptx"); prs.save(out); print(out, len(prs.slides))
