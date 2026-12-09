"""보고서 개념도 (실제 파일·모듈 이름을 그대로 사용). 출력: docs/report/v4/img/d_*.png"""
import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as _fm
for _f in ("NanumBarunGothic.ttf", "NanumBarunGothicBold.ttf"): _fm.fontManager.addfont("/usr/share/fonts/truetype/nanum/" + _f)
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams["font.family"] = ["NanumBarunGothic", "NanumGothic", "DejaVu Sans"]; plt.rcParams["axes.unicode_minus"] = False
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img"); os.makedirs(IMG, exist_ok=True)
NAVY, TEAL, ORG, GRAY, LIGHT = "#1f3a5f", "#1f7a7a", "#d9822b", "#6b7785", "#eef3f7"
C_HW, C_DATA, C_SW, C_VER = "#e8f0f8", "#fff3e0", "#e6f4f1", "#f3e9f7"

def canvas(w, h):
    fig = plt.figure(figsize=(w, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, w * 10); ax.set_ylim(0, h * 10); ax.axis("off"); return fig, ax

def box(ax, x, y, w, h, title, body="", fc=LIGHT, ec=NAVY, tc=NAVY, fs=10.5, bfs=8.3, lw=1.3, r=1.2, align="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw))
    if body:
        ax.text(x + w / 2, y + h - 2.1, title, ha="center", va="top", fontsize=fs, weight="bold", color=tc)
        ax.text(x + w / 2 if align == "center" else x + 1.2, y + h - 5.0, body, ha=align, va="top", fontsize=bfs, color="#222", linespacing=1.45)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=fs, weight="bold", color=tc, linespacing=1.3)

def arrow(ax, p, q, c=GRAY, lw=1.6, rad=0.0, ls="-", txt=None, tfs=7.8, toff=(0, 1.2), head=12):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=head, color=c, lw=lw, connectionstyle=f"arc3,rad={rad}", linestyle=ls, shrinkA=2, shrinkB=2))
    if txt: ax.text((p[0] + q[0]) / 2 + toff[0], (p[1] + q[1]) / 2 + toff[1], txt, ha="center", va="bottom", fontsize=tfs, color=c)

def save(fig, n):
    p = os.path.join(IMG, n + ".png"); fig.savefig(p, dpi=220); plt.close(fig)
    from PIL import Image, ImageChops
    im = Image.open(p).convert("RGB"); bb = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if bb: im.crop((max(0, bb[0] - 30), max(0, bb[1] - 30), min(im.width, bb[2] + 30), min(im.height, bb[3] + 30))).save(p)

# 1. 전체 개발 흐름 (8단계 + 개선 귀환)
def devflow():
    fig, ax = canvas(16, 5.6)
    steps = [("초기 하드웨어 설계", "선행 장비 1.0\n셀·공급·광학·제어함", C_HW), ("CAD·공통 설계 데이터", "CadQuery 조립 모델\ngeometry.json · BOM", C_DATA),
             ("물리 모델·소스 코드", "열·공급·유동·영상\n안전 (Python)", C_SW), ("3D 가상 장비", "STEP → GLB\nThree.js 시뮬레이터", C_SW),
             ("가상 운전", "예열→프라이밍→충전\n고장 주입·비상정지", C_SW), ("검증·최적화", "24조건 통합 시험\n72개 범프 후보", C_VER),
             ("개선 하드웨어·도면", "최적 셀 CAD·DXF\n최종 개선 제어회로", C_HW), ("최종 통합 시뮬레이션", "단일 HTML 배포본\n학생 실험 A–E", C_SW)]
    w, h, gap, y = 17.2, 13, 2.6, 28
    xs = [2 + i * (w + 2.1) for i in range(8)]
    for i, (t, b, fc) in enumerate(steps):
        box(ax, xs[i], y, w, h, f"{i + 1}. {t}", b, fc=fc, fs=9.6, bfs=8.0)
        if i < 7: arrow(ax, (xs[i] + w, y + h / 2), (xs[i + 1], y + h / 2), c=NAVY, lw=1.8)
    # 귀환 화살표: 검증 → 모델/CAD
    ax.add_patch(FancyArrowPatch((xs[5] + w / 2, y), (xs[1] + w / 2, y), arrowstyle="-|>", mutation_scale=14, color=ORG, lw=2.0, connectionstyle="arc3,rad=-0.32"))
    ax.text((xs[1] + xs[5]) / 2 + w / 2, 6.0, "설계 개선 순환: 가상 시험에서 찾은 문제를 CAD·회로·제어 코드에 되돌려 반영", ha="center", fontsize=9.5, color=ORG, weight="bold")
    ax.add_patch(FancyArrowPatch((xs[6] + w / 2, y), (xs[3] + w / 2, y), arrowstyle="-|>", mutation_scale=12, color=TEAL, lw=1.4, connectionstyle="arc3,rad=-0.25", linestyle="--"))
    ax.text((xs[3] + xs[6]) / 2 + w / 2, 13.5, "개선 셀·회로를 시뮬레이터에 다시 반영", ha="center", fontsize=8.5, color=TEAL)
    for x0, x1, lab, c in ((xs[0], xs[1] + w, "하드웨어 설계", "#4a78a8"), (xs[2], xs[4] + w, "소프트웨어·가상 장비", TEAL), (xs[5], xs[5] + w, "검증", "#8a5aa8"), (xs[6], xs[7] + w, "통합 결과", NAVY)):
        ax.plot([x0, x1], [48, 48], color=c, lw=3); ax.text((x0 + x1) / 2, 49.2, lab, ha="center", fontsize=9.5, color=c, weight="bold")
    save(fig, "d_devflow")

# 2. 하드웨어·소프트웨어 통합 아키텍처
def arch():
    fig, ax = canvas(16, 9.2)
    cols = [(2, "하드웨어 설계 (결과 1·3)", C_HW, ["기구 CAD  cad/assembly/model.py", "제작 도면·BOM  drawings/", "전자회로  electronics/kicad/", "안전 회로 SPICE  electronics/spice/", "구조·열 해석  analysis/"]),
            (42, "공통 설계 데이터", C_DATA, ["geometry.json  (셀·범프 좌표)", "io_map.json  (센서·구동기 핀)", "TF2_BOM.csv  (부품 ID·재질)", "thermal_calibration.json", "supply_calibration.json", "mu_calibration.csv"]),
            (82, "물리 모델·알고리즘 (Python)", C_SW, ["thermal_midterm.py  열 모델·제어", "supply_midterm.py  시린지 공급", "hs2d.py  2D 모세관 유동", "vision2.py  선단·보이드", "safety_v2.py  안전 상태기계", "optimize.py  최적화·추천"]),
            (122, "가상 장비 (결과 2)", C_SW, ["physics.js  브라우저 계산", "app.js  실행 루프·UI", "Three.js + GLB  3D 장비", "server.py  Python 정밀 계산", "단일 HTML 배포본"])]
    for x, t, fc, items in cols:
        ax.add_patch(FancyBboxPatch((x, 12), 36, 68, boxstyle="round,pad=0,rounding_size=1.5", fc=fc, ec=NAVY, lw=1.2))
        ax.text(x + 18, 76.5, t, ha="center", fontsize=11, weight="bold", color=NAVY)
        for i, it in enumerate(items):
            a, _, b = it.partition("  ")
            ax.add_patch(FancyBboxPatch((x + 2, 64 - i * 9.4), 32, 7.6, boxstyle="round,pad=0,rounding_size=0.8", fc="white", ec="#9aa8b6", lw=0.8))
            ax.text(x + 18, 64 - i * 9.4 + 5.0, a, ha="center", fontsize=8.6, color="#111", family="DejaVu Sans Mono" if "." in a or "/" in a else None, weight="bold")
            ax.text(x + 18, 64 - i * 9.4 + 1.6, b, ha="center", fontsize=7.8, color="#444")
    for x in (38, 78, 118): arrow(ax, (x, 46), (x + 4, 46), c=NAVY, lw=2.2, head=16)
    ax.add_patch(FancyBboxPatch((2, 1.5), 156, 8, boxstyle="round,pad=0,rounding_size=1.2", fc=C_VER, ec="#8a5aa8", lw=1.2))
    ax.text(80, 5.5, "검증 계층  validation/scripts/ (24조건 통합 시험, 72개 범프 후보, 360개 공정 조건, 42개 고장 시험)  ·  tests/ (pytest 33건, Python–JS 일치 18항목)  ·  simulator/tools/verify_package.py (19항목)", ha="center", va="center", fontsize=8.6, color="#4b2a63")
    ax.add_patch(FancyArrowPatch((140, 12), (20, 12), arrowstyle="-|>", mutation_scale=14, color=ORG, lw=1.8, connectionstyle="arc3,rad=-0.12"))
    ax.text(80, 86.5, "같은 설계값이 CAD, 해석, 브라우저 계산, Python 계산에 공통으로 쓰인다", ha="center", fontsize=11.5, color=NAVY, weight="bold")
    ax.text(150, 15.5, "검증 결과 → 설계 수정", ha="right", fontsize=8.5, color=ORG)
    save(fig, "d_arch")

# 3. 하드웨어 부품 ↔ 소프트웨어 모듈 대응
def mapping():
    fig, ax = canvas(16, 8.4)
    hw = [("교체형 범프 셀 (substrate, spacer, quartz)", "간극 100/200/300 µm, 범프 Ø·피치·높이"), ("필름 히터·Al 확산판·단열 블록", "히터 최대 30 W, 단열 3/6 mm"), ("PT100 ×2 · MAX31865", "셀 온도 측정, 잡음 σ 0.12 °C"),
          ("스테퍼·리드스크루·예압 너트·시린지", "1/16 µstep, TR8×2, ID 4.7 mm, 백래시 0.005 mm"), ("개방 저장부·노즐", "시린지는 저장부만 보충"), ("카메라·렌즈·링 조명·마커 4개", "20×20 mm 관찰 영역, 상부 투영"),
          ("안전릴레이·K1/K2·비상정지·가드 2채널", "감시형 리셋, EDM, GP9/GP10"), ("냉각 팬·제어함", "FAN_TACH, 차단 중에도 동작")]
    sw = [("hs2d.py · HS2D (physics.js)", "Hele-Shaw 압력장, 선단·보이드"), ("thermal_midterm.py · MidtermPlant", "2극 열 모델, mica_gain"), ("FilteredModelFollowPI", "모델추종 PI + 필터 τ 4 s"),
          ("supply_midterm.py · Motion", "백래시·마찰·축강성, 프라이밍·예측 제동"), ("app.js tick() 저장부 수지 수지", "V += Q·dt − Q_cell·dt"), ("vision2.py · Tracker2", "마커 정합, 선단 추적, 보이드 분류"),
          ("safety_v2.py · Supervisor", "래치·근본 원인·감시형 리셋"), ("Supervisor 입력 fanRpm·boxT", "COOLING 고장 판정")]
    sw[4] = ("app.js tick() 저장부 수지 계산", "V ← V + Q_sup·dt − Q_cell·dt")
    for i, ((a, b), (c, d)) in enumerate(zip(hw, sw)):
        y = 72 - i * 9.3
        box(ax, 2, y, 62, 7.6, "", fc=C_HW, ec="#4a78a8", lw=1.0)
        ax.text(4, y + 4.9, a, fontsize=9.2, weight="bold", color=NAVY); ax.text(4, y + 1.6, b, fontsize=7.8, color="#333")
        box(ax, 96, y, 62, 7.6, "", fc=C_SW, ec=TEAL, lw=1.0)
        ax.text(98, y + 4.9, c, fontsize=9.2, weight="bold", color="#0f4d4d"); ax.text(98, y + 1.6, d, fontsize=7.8, color="#333")
        arrow(ax, (64, y + 3.8), (96, y + 3.8), c=GRAY, lw=1.2)
    ax.text(33, 81.5, "하드웨어 부품 (CAD 부품 ID)", ha="center", fontsize=11.5, weight="bold", color=NAVY)
    ax.text(127, 81.5, "소프트웨어 모듈 (클래스·함수)", ha="center", fontsize=11.5, weight="bold", color="#0f4d4d")
    ax.text(80, 79.0, "설계값 전달", ha="center", fontsize=9, color=GRAY)
    save(fig, "d_map")

# 4. CAD → 시뮬레이터 데이터 흐름
def dataflow():
    fig, ax = canvas(16, 7.2)
    B = dict(geo=(2, 46, 30, 18, "geometry.json", "셀 9종: gap_um, pattern,\nbump_diameter_mm, pitch_mm,\nbump_height_mm, bumps_mm"),
             model=(40, 52, 32, 14, "cad/assembly/model.py", "build(gap_um, pattern)\n부품 120개 (범프 25개 포함)"),
             step=(80, 58, 24, 10, "STEP", "편집 가능한 CAD"), glb=(80, 44, 24, 10, "GLB", "3D 표시용 메시"),
             dwg=(80, 30, 24, 10, "drawings.py", "SVG/PDF/DXF 도면"),
             bom=(40, 30, 32, 14, "TF2_BOM.csv", "part_id, spec, envelope,\nmass, make/buy"),
             itf=(40, 8, 32, 14, "interfaces.py", "cells_from_cad_geometry()\nCAD 좌표 → 솔버 좌표"),
             hs=(80, 8, 24, 14, "hs2d.py", "simulate_hs2d()\n0.2–0.25 mm 격자"),
             build=(114, 40, 32, 22, "simulator/src/build.py", "GLB → base64\nBOM → D.parts (부품 정보)\n결과 CSV → D.recAll\nesbuild 번들"),
             html=(114, 10, 32, 20, "ThermoFlow2_Simulator.html", "Three.js 3D 장비\nphysics.js 계산\n부품 클릭 = BOM 정보"))
    for k, (x, y, w, h, t, b) in B.items():
        fc = C_DATA if k in ("geo", "bom") else C_HW if k in ("model", "step", "glb", "dwg") else C_SW
        box(ax, x, y, w, h, t, b, fc=fc, fs=9.2, bfs=7.7)
    A = [((32, 57), (40, 59)), ((72, 63), (80, 63)), ((72, 56), (80, 49)), ((72, 54), (80, 35)), ((17, 46), (40, 15)), ((72, 15), (80, 15)),
         ((104, 49), (114, 50)), ((72, 37), (114, 45)), ((104, 15), (114, 20)), ((130, 40), (130, 30))]
    for p, q in A: arrow(ax, p, q, c=NAVY, lw=1.4)
    ax.text(17, 67.5, "① 공통 설계 데이터", ha="center", fontsize=10, weight="bold", color=ORG)
    ax.text(72, 69.5, "② 형상 생성", ha="center", fontsize=10, weight="bold", color="#4a78a8")
    ax.text(130, 64.5, "③ 배포본 조립", ha="center", fontsize=10, weight="bold", color=TEAL)
    ax.text(92, 2.0, "같은 범프 좌표가 CAD 형상, 제작 도면, 유동 솔버, 3D 화면에 그대로 쓰인다 (정밀 모드: server.py → simulate_hs2d)", ha="center", fontsize=8.6, color=GRAY)
    save(fig, "d_dataflow")

# 5. 설계 개선 순환 (4개 사례)
def cycle():
    fig, ax = canvas(16, 7.4)
    cases = [("범프 셀 최적화", ["CAD 범프 셀 (Ø1.3, 65 µm)", "72개 후보 2D 유동 계산", "충전 시간·보이드·비대칭 평가", "독립 시드 재검증", "최적 셀 CAD·DXF·도면", "시뮬레이터 'Optimized' 셀"], "#4a78a8"),
             ("열관리 설계", ["단열 블록·히터·확산판 적층", "CalculiX 셀 열해석", "유지 전력·관찰영역 편차", "마이카 3/6 mm 비교", "열 모델 이득 보정 mica_gain", "시뮬레이터 단열 두께 입력"], "#c0392b"),
             ("정밀 공급부", ["리드스크루·시린지 모델", "백래시·정지 마찰·축강성", "예압 너트 (0.01→0.005 mm)", "축력 기반 프라이밍", "예측 제동", "첫 토출 1.62→0.68 s"], "#d9822b"),
             ("안전 시스템", ["42개 고장 시나리오", "가상 운전 고장 주입", "가드 단일 채널 지락 미검출", "가드 2채널 역상 입력", "최종 개선 제어회로·펌웨어", "42/42 감지, SPICE 10/10"], "#1f7a7a")]
    for i, (t, items, c) in enumerate(cases):
        x = 2 + i * 39.5
        ax.add_patch(FancyBboxPatch((x, 4), 36.5, 64, boxstyle="round,pad=0,rounding_size=1.5", fc="white", ec=c, lw=1.6))
        ax.add_patch(FancyBboxPatch((x, 60), 36.5, 8, boxstyle="round,pad=0,rounding_size=1.5", fc=c, ec=c))
        ax.text(x + 18.25, 64, t, ha="center", va="center", fontsize=11, weight="bold", color="white")
        for k, it in enumerate(items):
            yy = 53 - k * 8.6
            fc = C_HW if k in (0, 4) else C_SW if k in (1, 3, 5) else C_VER
            if i == 3: fc = C_VER if k in (0, 1, 2) else C_HW if k in (3, 4) else C_SW
            ax.add_patch(FancyBboxPatch((x + 2.2, yy), 32, 6.2, boxstyle="round,pad=0,rounding_size=0.8", fc=fc, ec="#9aa8b6", lw=0.7))
            ax.text(x + 18.2, yy + 3.1, it, ha="center", va="center", fontsize=8.4, color="#111")
            if k < 5: arrow(ax, (x + 18.2, yy), (x + 18.2, yy - 2.4), c=c, lw=1.2, head=9)
    ax.text(80, 71, "가상 검증 결과가 하드웨어·소프트웨어 설계에 반영된 경로 (파랑: 하드웨어, 초록: 모델·코드, 보라: 검증)", ha="center", fontsize=10.5, color=NAVY, weight="bold")
    save(fig, "d_cycle")

# 6. 시뮬레이터 실행 흐름 (app.js loop → tick)
def execflow():
    fig, ax = canvas(16, 9.6)
    seq = [("START 버튼", "S.in.start = true"), ("Supervisor.step()", "입력 검증·자가진단·상태 전이"), ("온도 제어", "ctrl.update() → plant.step(P)"), ("점도 계산", "viscosity(T) Arrhenius"),
           ("공급·저장부", "Motion.step(Qcmd) → V += Qs·dt"), ("유동 솔버", "HS2D.step(T, V, Qs)"), ("영상 모사", "선단 xmeas · HOLD/LOST"), ("충전 완료 판정", "fill + void ≥ 99.9 %"),
           ("기록", "0.5 s마다 hist·CSV 행"), ("화면 갱신", "update3D · drawCell · charts")]
    x0, w, h = 4, 27, 10.5
    for i, (t, b) in enumerate(seq):
        r, c = divmod(i, 5)
        x = x0 + c * 31.2 if r == 0 else x0 + (4 - c) * 31.2
        y = 66 if r == 0 else 40
        fc = C_SW if i not in (1,) else C_VER
        if i in (2, 4): fc = C_HW
        box(ax, x, y, w, h, t, b, fc=fc, fs=9.6, bfs=7.8)
        if i < 9:
            if r == 0 and c < 4: arrow(ax, (x + w, y + h / 2), (x + 31.2, y + h / 2), c=NAVY)
            elif r == 0 and c == 4: arrow(ax, (x + w / 2, y), (x + w / 2, 40 + h), c=NAVY)
            elif r == 1: arrow(ax, (x, y + h / 2), (x - 4.2, y + h / 2), c=NAVY)
    ax.add_patch(FancyArrowPatch((x0, 45), (x0 + 6, 66), arrowstyle="-|>", mutation_scale=12, color=ORG, lw=1.6, connectionstyle="arc3,rad=-0.5"))
    ax.text(x0 - 1, 56, "다음\ntick\n(0.05 s)", fontsize=8, color=ORG, ha="center")
    ax.text(80, 88, "requestAnimationFrame(loop) → 배속만큼 tick(0.05 s)을 반복 → 화면 갱신", ha="center", fontsize=11, weight="bold", color=NAVY)
    st = ["POWER_ON", "SELF_TEST", "IDLE", "PREHEAT", "STABLE", "PRIMING", "DISPENSING", "DONE"]
    for i, s in enumerate(st):
        x = 4 + i * 19.4
        ax.add_patch(FancyBboxPatch((x, 14), 16.5, 7, boxstyle="round,pad=0,rounding_size=2", fc="#e3ecf5" if s != "DONE" else "#d8f0e0", ec=NAVY, lw=1))
        ax.text(x + 8.25, 17.5, s, ha="center", va="center", fontsize=8.3, weight="bold", color=NAVY, family="DejaVu Sans")
        if i < 7: arrow(ax, (x + 16.5, 17.5), (x + 19.4, 17.5), c=NAVY, lw=1.2, head=9)
    ax.add_patch(FancyBboxPatch((66, 2), 26, 7, boxstyle="round,pad=0,rounding_size=2", fc="#fbe0e0", ec="#c0392b", lw=1.2))
    ax.text(79, 5.5, "FAULT (래치)", ha="center", va="center", fontsize=8.8, weight="bold", color="#c0392b")
    for x in (52, 70, 90, 110, 130): arrow(ax, (x, 14), (79, 9), c="#c0392b", lw=0.9, ls="--", head=8)
    arrow(ax, (66, 5.5), (46, 14), c=GRAY, lw=1.0, rad=-0.2, txt="RESET 해제 에지 → IDLE → 새 START", tfs=7.8, toff=(-14, -3.5))
    ax.text(80, 25, "Supervisor 상태 (safety_v2.py / physics.js 공통)", ha="center", fontsize=10, weight="bold", color=NAVY)
    save(fig, "d_exec")

# 7. 최종 개선 제어회로의 안전 경로 (KiCad 넷리스트 기준)
def safety():
    fig, ax = canvas(16, 8.4)
    R = "#c0392b"
    box(ax, 2, 56, 16, 9, "24 V 입력", "J1 · F1", fc="#fdecea", ec=R, fs=9.5, bfs=8)
    box(ax, 24, 66, 26, 8, "E-stop 접점 1 (S1)", fc=C_HW, fs=9); box(ax, 56, 66, 26, 8, "유량 허가 스위치 PS1", fc=C_HW, fs=9)
    box(ax, 24, 50, 26, 8, "E-stop 접점 2 (S1)", fc=C_HW, fs=9); box(ax, 56, 50, 26, 8, "온도 제한기 KT1 (85 °C)", fc=C_HW, fs=9)
    box(ax, 90, 48, 26, 28, "안전릴레이 K3", "S12: 채널 1\nS22: 채널 2\nS34: 리셋 루프\n출력 14 → K1 코일\n출력 24 → K2 코일", fc="#fff3e0", ec=ORG, fs=10, bfs=8.2)
    box(ax, 124, 64, 15, 9, "접촉기 K1", fc="#fff3e0", ec=ORG, fs=9); box(ax, 143, 64, 15, 9, "접촉기 K2", fc="#fff3e0", ec=ORG, fs=9)
    box(ax, 124, 44, 34, 11, "P24_SAFE (차단되는 레일)", "F3 → 히터 24 V / F4 → 모터 드라이버", fc="#fdecea", ec=R, fs=9, bfs=7.8)
    box(ax, 24, 28, 26, 9, "리셋 버튼 S3", fc=C_HW, fs=9); box(ax, 56, 28, 30, 9, "K1·K2 미러접점 직렬 (EDM)", fc=C_HW, fs=8.8)
    box(ax, 2, 10, 30, 10, "P24_ALWAYS → F5 → 냉각 팬", "차단 중에도 냉각 유지", fc=C_SW, ec=TEAL, fs=8.8, bfs=7.8)
    box(ax, 92, 8, 66, 22, "MCU (Raspberry Pi Pico) 감시 경로 — 안전 등급 아님", "가드 채널 A GP9 (NC) · 채널 B GP10 (NO) 역상 비교 → 0.1 s 불일치 판정\nHEAT_PWM 풀다운, MOTOR_NEN 풀업: 리셋 중 출력 OFF\nFAN_TACH · 차압 센서 · DRV8825 nFAULT 입력 → Supervisor 고장 래치", fc=C_VER, ec="#8a5aa8", fs=9.2, bfs=7.9)
    for p, q in (((18, 62), (24, 70)), ((18, 58), (24, 54)), ((50, 70), (56, 70)), ((50, 54), (56, 54)), ((82, 70), (90, 68)), ((82, 54), (90, 56)),
                 ((116, 70), (124, 68.5)), ((139, 68.5), (143, 68.5)), ((150.5, 64), (150.5, 55)), ((50, 32.5), (56, 32.5)), ((86, 32.5), (100, 48)), ((10, 56), (10, 20))):
        arrow(ax, p, q, c=NAVY, lw=1.4)
    arrow(ax, (125, 30), (135, 44), c="#8a5aa8", lw=1.2, ls="--", txt="PWM·enable 해제", tfs=7.8, toff=(10, -2))
    ax.text(80, 80.5, "하드웨어 안전 경로: 두 채널이 모두 닫히고 감시형 리셋이 확인될 때만 K1·K2가 붙어 히터·모터 전원이 들어간다", ha="center", fontsize=10.2, color=NAVY, weight="bold")
    save(fig, "d_safety")

if __name__ == "__main__":
    for f in (devflow, arch, mapping, dataflow, cycle, execflow, safety): f()
    print(sorted(os.listdir(IMG)))
