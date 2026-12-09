"""00_START_HERE.pdf 와 README.txt (최종 ZIP 첫 장). 수치는 결과 CSV 에서 읽는다."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from md_to_pdf import convert, ROOT
OUT = os.path.join(ROOT, "docs", "START_HERE"); os.makedirs(OUT, exist_ok=True)
rd = lambda n: list(csv.DictReader(open(os.path.join(ROOT, "validation", "results", n), encoding="utf-8-sig")))
t = {(r["controller"], r["scenario"]): r for r in rd("control_midterm_temperature.csv")}
sp = {(r["version"], r["q_uL_min"]): r for r in rd("control_midterm_supply.csv")}
ig = rd("integrated_24_summary_common.csv"); A = ig[0]; C = [r for r in ig if r["mode"].startswith("C ")][-1]
sf = {r["version"]: r for r in rd("safety_v2_summary.csv")}
def tot(v): r = sf[v]; return int(r["old20_detected"]) + int(r["new_detected"].split("/")[0]) + int(r["composite_root_ok"].split("/")[0])
FOLDERS = [("00_START_HERE.pdf", "이 문서"), ("01_Technical_Report", "기술 보고서 PDF·DOCX (전체 설명은 여기부터)"), ("02_CAD", "전체 조립체·부품별·셀 STEP, 렌더"),
           ("03_Drawings_BOM", "기계 도면집 PDF, BOM CSV·XLSX, 가공용 DXF"), ("04_Electrical", "전기 설계서 PDF, KiCad 회로도, 하네스 표, SPICE"),
           ("05_Engineering_Analysis", "공학 해석서 PDF (유동·열·구조·구동), 해석 코드"), ("06_Control", "제어 설계서, 코드 사본, 결과"), ("07_Vision", "영상 설계서, 코드 사본, 결과"),
           ("08_Optimization", "최적화 설계서, 코드 사본, 결과"), ("09_Executable_Simulator", "실행형 가상 실험실 (Start_Simulator.bat)"),
           ("10_Validation", "검증 보고서, Test_Code, Raw_Data, Summary_Data, Figures, Execution_Logs"), ("11_GitHub", "개발 이력 PDF, 저장소 README, 커밋 그래프, 저장소 링크"),
           ("12_Demo_Video", "시연 영상 MP4 (무음, 자막)·SRT"), ("13_Presentation", "발표 자료 PPTX·PDF (발표자 노트 포함)"), ("14_Laboratory_Manual", "실습 매뉴얼 PDF"),
           ("15_Homepage", "홈페이지: 3D 가상 실험실 + 공정 조건 실습실 탭 (index.html)")]
md = ["# ThermoFlow-EDU 2.0", "",
      "ThermoFlow-EDU 2.0 은 Capillary Underfill(CUF) 공정을 학생이 직접 예측하고 확인하는 교육용 장비다. 선행 개발 모델 ThermoFlow-EDU 1.0 의 제어·공급·영상·안전·UI 를 고도화했고, CAD·도면·회로·공정 모델·3D 가상 실험실을 하나의 Digital Twin 으로 연결했다.", "",
      "## 1. 가장 먼저 해 볼 것", "",
      "1. **09_Executable_Simulator** 폴더의 **Start_Simulator.bat** 을 더블클릭한다 (macOS·Linux 는 start_simulator.sh). 설치가 필요 없고 인터넷 없이 브라우저에서 열린다.",
      "2. START 를 누르면 예열 → 프라이밍 → 충전 → 완료 과정을 3D 장비와 그래프로 볼 수 있다.",
      "3. 아래 탭의 학생 실험 A 에서 충전 시간을 예측해 입력하고 시뮬레이션과 비교한다.",
      "4. 12_Demo_Video 의 시연 영상(약 4분)으로 전체 기능을 빠르게 볼 수 있다.",
      "5. **15_Homepage** 폴더의 **index.html** 을 열면 위쪽 탭으로 ① 3D 가상 실험실과 ② 공정 조건 실습실(gap·bump array·온도·공급 조건을 바꿔 셀 충전 지도와 결과를 보는 화면)을 오갈 수 있다. 두 폴더(09, 15)를 같은 위치에 둔 채 연다.", "",
      "## 2. 폴더 안내", "", "| 폴더 | 내용 |", "|---|---|"] + [f"| {a} | {b} |" for a, b in FOLDERS] + ["", ": 산출물 구성", "",
      "## 3. 주요 결과 (1.0 → 2.0, 시뮬레이션값)", "", "| 영역 | 항목 | 1.0 | 2.0 |", "|---|---|---|---|",
      f"| 온도 제어 | 45→65 °C 정착 시간 | {t[('1.0', 'nominal')]['settle_s']} s | {t[('2.0', 'nominal')]['settle_s']} s |",
      f"| 온도 제어 | 오버슈트 | {float(t[('1.0', 'nominal')]['overshoot_C']):.3f} °C | {float(t[('2.0', 'nominal')]['overshoot_C']):.3f} °C |",
      f"| 정밀 공급 | 첫 토출 (25 µL/min) | {sp[('1.0', '25')]['first_delivery_s']} s | {sp[('2.0', '25')]['first_delivery_s']} s |",
      f"| 공정 | 24조건 충전 완료 | {A['completed']} | {C['completed']} |",
      f"| 공정 | 평균 사이클 (공통 조건) | {A['mean_cycle_common_s']} s | {C['mean_cycle_common_s']} s |",
      f"| 고장 처리 | 42개 시나리오 감지·근본 원인 | {tot('1.0')}/42 | {tot('2.0')}/42 |", "", ": 주요 결과", "",
      "## 4. 읽는 순서", "", "보고서 요약(Executive Summary) → 보고서 9장(설계 반복) → 실습 매뉴얼 → 검증 보고서 순서를 권한다. 코드와 개발 이력은 GitHub 저장소 https://github.com/lkj060510-web/ThermoFlow-EDU-2.0 에 있다.", "",
      "## 5. 한계", "", "모든 수치는 모델 계산값이며 실물 장비를 제작·측정하지 않았다. 영상 시험은 합성 영상을 썼다. 회로 검사는 자체 규칙 검사이며 KiCad 공식 ERC 와 안전 인증을 대신하지 않는다. 자세한 내용은 보고서 13.2절."]
n = convert("\n".join(md), os.path.join(OUT, "00_START_HERE.pdf"), "ThermoFlow-EDU 2.0 — Start Here", "최종 산출물 안내", cover=False)
open(os.path.join(OUT, "README.txt"), "w", encoding="utf-8").write(
    "ThermoFlow-EDU 2.0 최종 산출물\n\n먼저 00_START_HERE.pdf 를 여세요.\n가상 실험실 실행: 09_Executable_Simulator\\Start_Simulator.bat (더블클릭)\n홈페이지 (3D 실험실 + 공정 조건 실습실): 15_Homepage\\index.html (더블클릭)\n\n"
    + "\n".join(f"{a:28s} {b}" for a, b in FOLDERS) + "\n\nGitHub: https://github.com/lkj060510-web/ThermoFlow-EDU-2.0\n모든 수치는 시뮬레이션값입니다.\n")
print("start here", n, "pages")
