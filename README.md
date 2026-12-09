# ThermoFlow-EDU 2.0

**Temperature-Dependent Capillary Underfill Training System** · 온도 의존형 언더필 유동 예측 · 영상 기반 공정 최적화 교육 장비

ThermoFlow-EDU 2.0 은 Capillary Underfill(CUF) 공정을 학생이 직접 예측하고 확인하는 교육용 장비다. 선행 개발 모델 ThermoFlow-EDU 1.0 의 온도 제어, 정밀 공급, 영상 처리, 고장 처리, 사용자 화면을 고도화했고, CAD·도면·회로·공정 모델·3D 가상 실험실을 하나의 Digital Twin 으로 연결했다.

> 이 저장소의 모든 성능 수치는 모델 계산(시뮬레이션)값이다. 실물 장비 제작·측정과 안전 인증은 하지 않았다 (18장).

## 1. Overview · 개요

| 항목 | 내용 |
|---|---|
| 공정 | 투명 석영 상판과 범프 기판 사이 100–300 µm 간극을 수지가 모세관력으로 채움 (개방 저장부 공급, 가압 없음) |
| 장비 | 프레임 420 × 350 × 418 mm, 부품 120개, 히터 셀 (25–65 °C), 시린지 공급부, 상부 카메라, 제어함 |
| 학생 활동 | 충전 시간 예측 → 운전 → 영상으로 선단·보이드 확인 → 모델과 비교 |
| 2.0 목표 | Control stability · Precision control · Process · Vision · Fault handling · UI/UX |

## 2. Highlights · 주요 개선

| 영역 | 1.0 | 2.0 |
|---|---|---|
| 온도 정착 (45→65 °C) | 114 s, 오버슈트 0.118 °C | 81 s, 오버슈트 0 |
| 열손실 외란 최대 편차 / ±0.2 °C 복귀 | 1.21 °C / 289 s | 0.74 °C / 73 s |
| 첫 토출 (25 µL/min) | 1.62 s | 0.68 s |
| 24개 시험 조건 충전 완료 | 18/24 | 24/24 |
| 평균 사이클 (공통 18조건) | 254.6 s | 133.1 s (−48 %) |
| 영상 선단 출력 (정상, 검증 세트) | 46.0 % | 97.6 %, 오차 0.073 mm |
| 고장 42 시나리오 감지·근본 원인 | 37/42 | 42/42 |

## 3. Demo · 시연

- 시연 영상 (무음, 한국어 자막): [Release](https://github.com/lkj060510-web/ThermoFlow-EDU-2.0/releases) 의 `ThermoFlow2_Demo.mp4`
- 가상 실험실: `simulator/dist/ThermoFlow2_Simulator.html` 을 브라우저로 열기

## 4. Quick Start · 빠른 실행

```bash
# 가상 실험실만: 설치 없이 HTML 을 연다
open simulator/dist/ThermoFlow2_Simulator.html          # Windows: 더블클릭

# Python 정밀 계산 모드 (0.25 mm 격자)
pip install -r requirements.txt
python simulator/server.py                               # http://127.0.0.1:8765

# 자동 시험
python -m pytest -q
```

배포용 패키지(`Start_Simulator.bat`, `Start_Precision_Mode.bat`, `Application/`)는 Release ZIP 의 `09_Executable_Simulator` 에 있다.

## 5. System Architecture · 시스템 구조

제어보드(Raspberry Pi Pico)가 PT100 2채널, 히터 MOSFET, 스테퍼 드라이버, 냉각 감시, 2채널 가드를 다룬다. PC 는 영상 처리, 공정 모델, 사용자 화면을 맡는다. 비상정지와 과열 차단은 소프트웨어와 독립된 하드와이어 안전 체인(안전릴레이, 접촉기 K1·K2 직렬, 85 °C 리미터)이다.

![system architecture](docs/report/final/img/f_arch.png)

## 6. Mechanical Design · 기계 설계

- CadQuery 로 만든 부품별 STEP 솔리드 120개, 간섭 0건, 정비 접근 6/6 (`cad/assembly/`)
- 조립도 4장, 부품도 20장, 표준 셀·최적 셀 도면, 가공용 DXF (`drawings/`)
- BOM: `drawings/TF2_BOM.csv`, `.xlsx` (도면 번호 = CAD 부품 ID = BOM part_id)

## 7. Electrical Design · 전기 설계

- 제어 회로 Rev G: 57 넷, 44 부품, 2채널 가드 (`electronics/kicad/ThermoFlow2_RevG/`)
- 자체 규칙 검사 16개 규칙, 오류 0, 변형 회로 시험 6/6 검출. KiCad 8 공식 ERC 는 수행하지 못했다.
- ngspice 안전 체인 과도해석 (Rev D, Rev E2), 배선도 TF2-E01

## 8. Control Algorithms · 제어 알고리즘

| 기능 | 1.0 | 2.0 |
|---|---|---|
| 온도 | PI (Kp 2.2, Ki 0.018) + 조건부 적분 anti-windup | 측정·모델 동일 저역통과 필터를 갖춘 모델추종 2-DOF PI (기준 모델 + 모델 역산 FF ≤ 24 W + PI Kp 4, Ki 0.1 + back-calculation AW) |
| 공급 | 1/16 µstep, 600 N/mm, 백래시 0.01 mm | 예압 너트 + 축력 기반 프라이밍 + 저유량 예측 제동, 공급 부족 피드백 |
| 안전 | 감시형 리셋, 단일 고장 코드 | 다중 코드 기록, 근본 원인 규칙, 2채널 가드, 공급 부족·제어함 과열 감지 |

## 9. Vision · 영상

ArUco 정합 → 정규화 신뢰도 → 임계값 제한 → 마지막 어두운 구간 선단 → 반사광 감지 → 신뢰도 부족 시 출력 보류·보호 정지. 범프 마스크로 보이드를 분류하고, 추적한 선단으로 유효 점도 배율을 보정한다 (`src/thermoflow/vision2.py`).

## 10. Optimization and Recommendation · 최적화와 추천

- 범프 배열 72개 후보를 2D 솔버로 비교: 최적 inline Ø0.8 mm, 피치 3.5 mm, 높이 25 µm (CAD 기본 대비 충전 시간 −13 %, 독립 시드 재검증)
- 공정 조건 360개 중 제약(보이드, 온도, 수지량, 사이클)을 만족하는 최단 사이클 조건을 이유와 함께 추천 (`src/thermoflow/optimize.py`)

## 11. Virtual Laboratory · 가상 실험실

three.js 3D 장비, KPI 막대, 실시간 그래프, 셀 관찰·영상 분석, 이벤트 로그, 고장 주입 8종, 학생 실험 A–E, 1.0/2.0 비교, 공정 조건 추천, Python 정밀 계산 탭. 브라우저(JS)와 Python 모델은 같은 입력에서 상대 차이 10⁻⁹ 수준으로 일치한다 (`tests/test_js_parity.py`).

![virtual laboratory](docs/manual/img/ui_annotated.png)

## 12. Validation · 검증

| 시험 | 스크립트 |
|---|---|
| 온도 제어·정밀 공급 | `validation/scripts/temperature_supply_control.py` |
| 유동 해석기 검증, 표준 셀 9종 | `flow_model_verification.py`, `flow_cells_9types.py` |
| 영상 추적, 보이드 분류, 점도 보정 | `vision_tracking_validation.py`, `vision_class_metrics.py`, `vision_viscosity_calibration.py` |
| 고장 주입 42 시나리오 | `safety_fault_injection.py` |
| 최적화·추천, 재검증 | `bump_optimization_and_recommendation.py`, `optimization_verification.py` |
| 통합 24조건, 기여도 분석 | `integrated_24_conditions.py`, `integrated_ablation.py` |

결과는 `validation/results` (CSV·JSON), 그림은 `validation/figures`, 실행 로그는 `validation/logs` 에 있다.

## 13. Results · 결과

전체 비교와 해석은 기술 보고서 8장(성능 검증)과 10장(개선 전후 비교)에 있다. 반대 방향 변화도 함께 기록했다: 센서 잡음 리플(0.074 → 0.114 °C), 열 특성 −20 % 의 오버슈트(0.105 → 0.281 °C), 범프 셀의 보이드(평판보다 높음).

## 14. Engineering Iterations · 설계 반복

| 주제 | 문제 | 해결 |
|---|---|---|
| 온도 제어 | 램프 기준 1차안이 1.0 보다 느림, 모델추종 초기안의 잡음 리플 | 모델추종 2-DOF 로 재설계, 측정·모델 동일 필터 |
| 정밀 공급 | 축력 프라이밍 후 저유량에서 과토출 | 저유량 예측 제동 |
| 유동 솔버 | 결합 운전에서 체적 누설 | 선단 고정 처리, 이후 유동 결과 전체 재계산 |
| CAD·도면 | 간섭 8건, 정비 경로, 치수 없는 도면 | 배치 수정, 좌표 치수 자동화 |
| 안전 회로 | 규칙 검사가 결함 일부만 검출, 단일 채널 가드 | 규칙 보강(변형 6/6), 2채널 가드 Rev G |
| 구조 해석 | 간극 변화 부호가 가정에 따라 바뀜 | 접촉 모델, 물성별 부호 분해 |
| 영상·최적화 | 반사광 오출력, 최적화 선택 편향 | 신뢰도 정규화·반사광 감지, 독립 시드 재검증 |

자세한 내용은 기술 보고서 9장.

## 15. Repository Structure · 저장소 구조

```
src/thermoflow/       모델 패키지 (열·공급, hs2d 2D 유동, vision2, safety_v2, optimize)
validation/           scripts → results, figures, logs, captures
simulator/            가상 실험실 (src, dist, server.py, 패키징·검증 도구)
cad/assembly/         CadQuery 모델, STEP/GLB, 렌더, 도면 생성
drawings/             도면 PDF·SVG·DXF, BOM
electronics/          KiCad Rev G, ngspice 안전 체인
analysis/             CalculiX 열·구조 해석
docs/                 보고서, 설계서(books), 실습 매뉴얼, 개발 이력, 인터페이스
presentation/ video/  발표 자료, 시연 영상 생성
tests/                pytest, JS–Python 일치 시험
tools/                문서·패키지 생성, 전체 재현 스크립트
legacy/               선행 모델 재현 코드와 이전 판 (수정하지 않음)
```

## 16. Reproduce · 재현

```bash
pip install -r requirements.txt
bash tools/reproduce_all.sh                    # 결과 전체 재계산 (4코어 약 2–3시간)
python cad/assembly/build.py && python cad/assembly/drawings.py
python electronics/kicad/generate_control_schematic.py
python simulator/src/build.py && python simulator/tools/package_simulator.py
python docs/report/final/build.py              # 기술 보고서 PDF·DOCX
python tools/make_books.py all                 # 도면집·전기·해석·검증·제어·영상·최적화 설계서
python tools/make_final_package.py             # 최종 ZIP
```

외부 도구: CalculiX, KiCad 7, ngspice, ffmpeg, pandoc, Chromium, Node.js(esbuild).

## 17. Development History · 개발 이력

기능별 브랜치 → Pull Request → 리뷰 → 수정 → 병합 순서로 개발했다. 마일스톤 M1 기준선 재현, M2 하드웨어·모델, M3 통합·검증, M4 최종 산출물로 Issue 와 PR 을 묶었고, 라벨(control, dispensing, flow, vision, safety, ui, verification, design-input 등)로 분류했다. 전체 이력은 `docs/development/ThermoFlow2_Development_History.pdf`.

## 18. Limitations and Notes · 한계와 참고

- 모든 결과는 모델 계산값이며 실물 장비로 확인하지 않았다. 영상 시험은 유동 솔버로 만든 합성 영상을 썼다.
- 유동은 2D 깊이 평균 모델, 구조·열 해석은 단순화 형상이다. 상용 FEA/CFD 수준의 해석이 아니다.
- 회로 검사는 자체 규칙 검사이며 KiCad 공식 ERC 와 안전 인증을 대신하지 않는다. Rev G 안전 체인은 과도해석을 다시 하지 않았다.
- 흐린 영상과 지속 가림에서는 선단을 내지 않고 보호 정지한다. 반사광에서 보이드 판정 정밀도가 낮다.
- 개발 도구 사용 내역은 기술 보고서 부록 D 에 적었다.
