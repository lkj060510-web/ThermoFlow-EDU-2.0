# ThermoFlow-EDU 2.0

**지능형 정밀 제어 및 디지털 트윈 지향 교육용 모세관 언더필(CUF) 공정 장비 고도화** — Advanced Packaging 기말고사 대체 과제.

> **정직성 표시.** 실제 장비 제작·측정·안전 인증은 하지 않았다. 이 저장소의 모든 결과는 직접 실행한 시뮬레이션, 이론값, 합성 데이터이며 실측값이 아니다. 실물과 연결된 디지털 트윈이 아니라 "디지털 트윈 지향 가상 장비"다. 코드·문서·영상은 학생의 지시에 따라 AI 도구(Anthropic Claude)가 작성·실행했다.

## 바로 보기

| 무엇 | 파일 |
|---|---|
| 기술 보고서 | `report/ThermoFlow2_Report.pdf`, `report/ThermoFlow2_Report.docx` |
| 음성 설명 시연 영상 (기계음 TTS, 자막) | `video/ThermoFlow2_demo.mp4` (+ `.srt`, `narration_script.md`) |
| 3D 시뮬레이터 (브라우저로 열기) | `simulator/dist/ThermoFlow2_Simulator.html` |
| 발표 자료 | `presentation/ThermoFlow2_Presentation.pptx` |
| 학생 매뉴얼 | `docs/student_manual.pdf` |
| 도면·BOM | `drawings/` |

## 폴더 구조

```
thermoflow/   물리·제어·비전·안전·최적화 Python 패키지
scripts/      실험 실행 스크립트 (결과 CSV·그림·로그 생성)
cad/          CadQuery 매개변수 CAD, STEP/GLB 출력 (cad/out)
drawings/     조립도·부품도 PDF/SVG/DXF, 범프 패턴 DXF, BOM, 회로도·배선도
kicad/        KiCad 7 회로도 생성기, 넷리스트 점검
spice/        ngspice 안전 회로 Rev D / Rev E2
fea/          Gmsh + CalculiX 셀 열-구조 해석 (fea/runs: .inp/.dat, 대용량 .frd 는 ZIP 에서 제외·재실행으로 생성)
simulator/    three.js 웹 시뮬레이터 소스(src)와 단일 HTML(dist)
tests/        pytest, JS↔Python 일치 시험, 브라우저 스모크 시험
results/      모든 결과 CSV/JSON (`_r1` = 수정 전 첫 시도 기록)
figures/      그래프·화면 캡처
logs/         실행 로그
report/ video/ presentation/ docs/   보고서·영상·발표·매뉴얼과 생성 스크립트
```

## 재현

Python 3.11 이상. 외부 도구: CalculiX(ccx), ngspice, KiCad 7(kicad-cli), espeak-ng, ffmpeg, pandoc, Google Chrome.

```bash
pip install -r requirements.txt
python3 scripts/run_flow.py         # 중간고사 재현, 격자 수렴, 9셀 (약 30분)
python3 scripts/run_control.py      # 온도·공급 제어
python3 scripts/run_vision.py       # 영상 추적·결함 분류 (합성 영상, 약 8분)
python3 scripts/run_safety.py       # 안전 SIL 20+7건
python3 scripts/run_optimize.py     # 범프 최적화·공정 추천
python3 scripts/run_integrated.py   # 같은 조건 24개 통합 비교 (약 7분)
python3 cad/build_all.py            # CAD·도면·BOM·간섭/정비 경로 검사
python3 fea/run_fea.py              # FEA (수십 분)
python3 spice/gen_safety.py         # SPICE
python3 kicad/gen_schematic.py && python3 kicad/erc_check.py
python3 simulator/src/build.py      # 단일 HTML (three.js, esbuild 필요)
python3 -m pytest tests -q --ignore=tests/sim_smoke.py
bash report/build_report.sh         # 보고서 DOCX/PDF
python3 video/record_sim.py && python3 video/make_video.py   # 시연 영상
python3 presentation/make_pptx.py
```

## 핵심 결과 (시뮬레이션, 같은 조건)

| 항목 | 1.0 | 2.0 |
|---|---|---|
| 온도 오버슈트 | 6.05 °C | 0.04 °C |
| 1 μL/min 첫 토출 / 60 s 오차 | 223.9 s / 41.25 % | 1.26 s / 0.51 % |
| 범프 셀 선단 추적 MAE | 4.57 mm | 0.15 mm |
| 고장 20건 안전 처리 | 12/20 | 20/20 |
| 24조건 완료 / 평균 사이클 | 21/24 / 644 s | 24/24 / 215 s |

나빠진 결과(FEA 간극 변화, 히터 전력 +41 %, 관측기 보정 시 오차 증가)와 목표 미달(결함 픽셀 F1 0.54)은 보고서 10장에 있다.

## 개발 이력

커밋은 실제 작업 순서대로이며 날짜를 조작하지 않았다. 리뷰를 남기는 경우 사람의 리뷰와 AI 보조 리뷰를 구분해 표시한다.
