# ThermoFlow-EDU 2.0

## 1. 프로젝트 개요

중간고사 교육용 모세관 언더필 장비를 바탕으로 관찰 셀, 정밀 공급, 온도 제어와 영상 판정을 설계하고 가상 장비에서 검증했다. 학생은 간극, 수지 온도, 유량과 범프 배열에 따른 충전 거동과 보호 정지를 관찰할 수 있다.

## 2. 최종 장비 CAD

![관찰 셀, 공급부와 제어함이 포함된 최종 장비](docs/img/readme_device.png)

## 3. 디지털 트윈 기반 개발

CAD와 유동 모델이 관찰 영역, 셀 간극, 범프 좌표를 공유한다. 물리 모델의 출력은 화면의 충전 지도와 검증 CSV로 연결되고, 범프 후보의 재검증 결과는 교체형 셀 도면에 반영한다.

## 4. 전체 시스템 아키텍처

![시스템 구성도](docs/report/final/img/f_arch.png)

제어보드(Raspberry Pi Pico)가 PT100 2채널, 히터 MOSFET, 스테퍼 드라이버, 냉각 감시, 2채널 가드를 담당하고, PC는 영상 처리, 공정 모델, 사용자 화면을 담당한다. 비상정지와 과열 차단은 소프트웨어와 독립된 하드와이어 안전 체인(안전릴레이, 접촉기 K1·K2 직렬, 85 °C 온도 리미터, 냉각 유량 스위치)으로 구성하였다.

디지털 트윈은 네 개의 층으로 연결된다.

1. **하드웨어 설계:** CadQuery CAD, 도면, BOM, KiCad 회로, ngspice 안전 회로 해석, CalculiX 열·구조 해석
2. **공통 설계 데이터:** 셀 형상 `geometry.json`, 입출력 맵, 부품 목록, 열·공급·점도 보정값
3. **물리 모델:** 열 모델과 제어기, 공급 모델, 2D 유동 솔버, 영상 처리, 안전 감시기 (Python 패키지 `src/thermoflow`)
4. **가상 장비:** 같은 모델의 JavaScript 구현, three.js 3D 장비, Python 정밀 계산 서버

설계값 하나를 바꾸면 도면, 해석 입력, 시뮬레이터가 함께 다시 생성되므로 하드웨어와 소프트웨어의 치수가 항상 일치한다.

## 5. 하드웨어 주요 구성

석영 상판과 범프 기판 사이의 셀을 히터로 제어하고 시린지는 개방 저장부를 보충한다. 카메라가 상부에서 선단과 보이드를 관찰한다. 제어함의 Rev G 회로는 전원, 센싱, 구동과 보호 정지를 담당한다.

## 6. 물리 모델 및 제어 알고리즘

### 3.1 운전 상태기계

```
POWER_ON → SELF_TEST → IDLE → PREHEAT → STABLE → PRIMING → DISPENSING → DONE
운전 중 고장 발생 → FAULT → 고장 해제 1.5 s 유지 + RESET → IDLE
```

- START 버튼을 누르면 예열을 시작하고, 셀 온도가 설정값에 안정되면 프라이밍과 공급을 시작한다.
- 충전률 99.9 %에 도달하면 공급을 멈추고 DONE으로 전환한다.

### 3.2 온도 제어: 모델추종 2자유도 PI

| 구분 | 선행 장비 | 개선 장비 |
|---|---|---|
| 구조 | PI + 조건부 적분 | 기준 모델 + 모델 역산 피드포워드 + PI + 역계산 적분 누적 방지 |
| 파라미터 | Kp 2.2, Ki 0.018 | Kp 4, Ki 0.1, 필터 시정수 4 s, 피드포워드 상한 24 W |

열 모델이 설정값까지 가는 데 필요한 전력을 먼저 계산하여 인가하고, 측정값과 모델 출력의 차이만 PI로 보정한다. 측정 필터와 같은 필터를 모델 출력에도 적용하여 센서 잡음이 피드포워드로 들어가지 않게 하였다. 히터 포화 중 적분이 쌓이지 않으므로 오버슈트 없이 정착한다.

- 코드: `src/thermoflow/thermal_midterm.py`, `simulator/src/physics.js`

### 3.3 정밀 공급: 축력 프라이밍과 예측 제동

1. 프라이밍 중에는 100 µL/min으로 리드스크루를 돌려 시린지 마개에 축력을 빠르게 형성한다.
2. 감속 중 추가로 생길 압축량 `brake = (v² − v_g²) / (2a)`를 미리 더하여, 축력이 정지 마찰 문턱에 도달하는 순간 목표 유량으로 전환한다.
3. 저장부 잔량이 기준보다 줄면 부족량에 비례하여 공급 명령을 높이는 피드백을 적용한다.

- 코드: `src/thermoflow/supply_midterm.py`

### 3.4 2D 유동 해석 (Hele-Shaw)

간극 안의 흐름을 2D 압력 방정식 ∇·(h³/12μ ∇p) = 0 으로 풀고, 선단 셀에는 모세관 압력 p = −2γcosθ/h 를 경계 조건으로 준다. 점도는 Arrhenius 식으로 온도에 따라 바꾼다. 매 단계 압력을 풀어 선단 셀의 충전량을 갱신하고, 충전되지 않은 채 갇힌 영역을 보이드로 분류한다.

- 브라우저 0.4 mm 격자(실시간), Python 0.25 mm 격자(정밀 계산)
- 코드: `src/thermoflow/hs2d.py`, `simulator/src/physics.js`

### 3.5 영상 처리: 선단 추적과 보이드 분류

```
ArUco 기준 마커 정합 → 셀 영역 정규화 → 선명도·대비 신뢰도 계산
→ 행별 마지막 어두운 구간에서 선단 검출 → 중앙값으로 선단 위치 결정
→ 반사광 감지 → 신뢰도 0.45 미만이면 출력 보류, 0.2 s 지속 시 보호 정지
```

보이드는 선단 뒤쪽의 밝은 영역 중 미충전 본체와 연결되지 않은 영역으로 판정하며, CAD 범프 좌표로 만든 마스크를 제외하여 범프를 보이드로 오판정하지 않는다. 추적한 선단 속도로 유효 점도 배율을 보정하여 모델 예측 오차를 줄인다.

- 코드: `src/thermoflow/vision2.py`

### 3.6 안전 감시기

- 첫 고장 후 0.5 s 동안 함께 발생한 고장을 모두 기록하고, 미리 정한 인과 순서로 근본 원인을 판정한다. 예를 들어 팬 정지 → 냉각 유량 저하 → 제어함 과열이 연쇄되면 근본 원인은 냉각 유량 저하로 표시된다.
- 리셋은 고장이 1.5 s 이상 없고 접촉기 접점 감시가 정상일 때 리셋 버튼의 상승 에지에서만 인정한다.
- 2채널 가드는 두 채널 값이 같은 상태가 0.1 s를 넘으면 가드 불일치 고장으로 판정한다.

- 코드: `src/thermoflow/safety_v2.py`

### 3.7 공정 조건 추천

온도, 간극, 유량, 저장량, 셀 종류의 360개 조합을 계산하고, 학생이 정한 제약(보이드, 온도, 수지 사용량, 사이클 상한)을 만족하는 조건 중 사이클이 가장 짧은 조건을 이유와 함께 추천한다.

- 코드: `src/thermoflow/optimize.py`

## 7. 통합 3D 시뮬레이터

[브라우저에서 가상 장비 실행](https://claude.ai/artifact/PoarW4fjXHxJCZ9HLp4HND) · [다운로드용 HTML](simulator/dist/ThermoFlow2_Simulator.html)

![장비 운전 및 공정 결과 화면](docs/manual/img/ui_annotated.png)

## 8. 온라인 공정 실습

[공정 조건 실습실](https://claude.ai/artifact/Xvbr2jUyMfFSHAhWeqhQHg#lab)에서는 간극, 온도, 유량과 범프 배열을 바꿔 충전 시간과 보이드를 비교한다. [실습 매뉴얼](docs/manual/ThermoFlow2_Laboratory_Manual_Final.pdf).

## 9. 주요 성능 검증

| 같은 조건의 모델 비교 | 1.0 | 2.0 |
| --- | --- | --- |
| 45→65 °C 온도 정착 | 114 s | 81 s |
| 전체 24조건 충전 완료 | 18/24 | 24/24 |
| 공통 18조건 평균 사이클 | 254.6 s | 133.1 s |

수치는 [검증 데이터](validation/results/)의 시뮬레이션 결과다. 두 버전이 완료한 공통 조건을 사이클 시간 비교에 사용했다. 실물 제작 및 안전 인증은 이 검증 범위에 포함되지 않는다.

## 10. 소스 코드 및 폴더 구성

| 위치 | 자료 |
| --- | --- |
| [analysis](analysis/) | 구조·열·유동 해석 |
| [cad](cad/) | 관찰 셀과 장비 CAD |
| [drawings](drawings/) | 조립도·제작 도면과 BOM |
| [electronics](electronics/) | Rev G 회로·배선과 SPICE 검증 |
| [src/thermoflow](src/thermoflow/) | 공정 물리 모델과 정밀 제어 코드 |
| [simulator](simulator/) | CAD 기반 3D 가상 운전 |
| [simulator/process_lab](simulator/process_lab/) | 공정 조건 실습과 2D 흐름 분석 |
| [tests](tests/) | 모델·안전 상태기계·두 구현 검증 |
| [validation](validation/) | 성능 평가와 정량 검증 데이터 |
| [docs](docs/) | 기술 보고서와 상세 설계 자료 |
| [tools](tools/) | 재현·빌드·산출물 생성 도구 |
| [presentation](presentation/) | 기술 발표자료와 생성 코드 |
| [video](video/) | 시연 영상과 영상 제작 도구 |

개별 코드의 입력과 출력은 [물리 모델·제어 코드 안내](src/thermoflow/README.md)에서 확인할 수 있다. [이전 판본과 중간고사 기준 모델](legacy/README.md)은 재현 및 개발 이력 확인에 사용한다.

## 11. 설치 및 실행 방법

### 5.1 통합 3D 시뮬레이터

설치 없이 HTML 파일 하나로 실행된다.

```bash
# Windows: 파일을 더블클릭, macOS: 아래 명령
open simulator/dist/ThermoFlow2_Simulator.html
```

1. 왼쪽 패널에서 간극, 셀 종류, 온도, 유량, 저장량을 정하고 **조건 적용**을 누른다.
2. **START**를 누르면 자체 점검 → 예열 → 프라이밍 → 공급 순서로 운전된다.
3. 고장 주입 버튼으로 비상정지, 가드 열림, 팬 정지 등을 넣어 보고, 고장 해제 후 **RESET**으로 복귀한다.
4. 상단 탭에서 학생 실험 A–E, 공정 조건 추천, Python 정밀 계산을 사용한다.

**Python 정밀 계산 모드** (0.25 mm 격자):

```bash
pip install -r requirements.txt
python simulator/server.py        # http://127.0.0.1:8765 접속
```

[Releases](https://github.com/lkj060510-web/ThermoFlow-EDU-2.0/releases/latest)에서 내려받은 배포 ZIP에서는 `Start_Simulator.bat`(Windows) 또는 `start_simulator.sh`, 정밀 모드는 `Start_Precision_Mode.bat` 또는 `start_precision_mode.sh`를 실행한다.



### 5.2 온라인 공정 실습 홈페이지

- 온라인: <https://claude.ai/artifact/Xvbr2jUyMfFSHAhWeqhQHg>
- 로컬 실행 (저장소의 `docs/` 폴더):

```bash
python -m http.server 8000 --directory docs
# 브라우저에서 http://localhost:8000 접속
```

상단 탭에서 ① 3D 가상 실험실과 ② 공정 조건 실습실을 전환한다. 공정 조건 실습실에서는 간극, 온도, 유량, 범프 배열을 입력하고 **실행**을 누르면 예열부터 충전 완료까지의 과정과 충전 시간, 보이드율이 표시된다. 여러 조건을 한 번에 계산하여 표와 그래프로 비교할 수도 있다.

### 5.3 자동 시험과 결과 재현

```bash
pip install -r requirements.txt
python -m pytest -q                       # 자동 시험
bash tools/reproduce_all.sh               # 검증 결과 전체 재계산
```

| 결과 | 스크립트 (`validation/scripts/`) |
|---|---|
| 온도 제어·정밀 공급 | `temperature_supply_control.py` |
| 유동 해석기 검증, 표준 셀 9종 | `flow_model_verification.py`, `flow_cells_9types.py` |
| 영상 추적, 보이드 분류, 점도 보정 | `vision_tracking_validation.py`, `vision_class_metrics.py`, `vision_viscosity_calibration.py` |
| 고장 주입 42 시나리오 | `safety_fault_injection.py` |
| 범프 최적화·공정 추천 | `bump_optimization_and_recommendation.py`, `optimization_verification.py` |
| 통합 24조건, 요인 분리 | `integrated_24_conditions.py`, `integrated_ablation.py` |

결과 CSV는 `validation/results/`, 그래프는 `validation/figures/`, 실행 로그는 `validation/logs/`에 저장된다. 저장소 화면에서 `t` 키를 누르고 파일 이름을 입력하면 해당 파일을 바로 열 수 있다.

## 12. 상세 설계 자료 및 다운로드

| 문서 | 위치 |
| --- | --- |
| 기술 보고서 | [PDF](docs/report/ThermoFlow2_Technical_Report.pdf) |
| 최종 발표자료 | [PPTX](presentation/final45/ThermoFlow2_Final_Presentation.pptx) |
| 최종 시연 | [MP4](video/ThermoFlow2_Demo_Final.mp4) · [한국어 자막](video/ThermoFlow2_Demo_Final.srt) |
| 하드웨어 및 전자회로 상세설계 합본 | [PDF](docs/books/ThermoFlow2_Hardware_Electronics_Detail.pdf) |
| 실행 패키지 및 시연 다운로드 | [GitHub Releases](https://github.com/lkj060510-web/ThermoFlow-EDU-2.0/releases/latest) |
| 기계 설계 도면집 | [PDF](docs/books/ThermoFlow2_Mechanical_Drawing_Book.pdf) |
| 전자회로 설계집 | [PDF](docs/books/ThermoFlow2_Electrical_Design_Book.pdf) |
| 공학 해석서 | [PDF](docs/books/ThermoFlow2_Engineering_Analysis.pdf) |
| 학생 실습 매뉴얼 | [PDF](docs/manual/ThermoFlow2_Laboratory_Manual_Final.pdf) |

## 13. 주요 트러블슈팅

개발 중 발견한 문제는 GitHub Issue로 등록하고, 기능 브랜치에서 수정한 뒤 Pull Request로 병합하였다. 아래는 실제 Issue·PR·개발 기록에 남은 주요 사례이다.

| # | 문제 | 원인 | 해결 | 결과 | 기록 |
|---|---|---|---|---|---|
| 1 | 선행 장비 온도 기준선이 중간고사 보고값과 다름 (모델 6.05 °C/364.7 s, 보고 0.118 °C/114 s) | 선행 장비 플랜트 파라미터가 보고 응답에 맞춰 보정되지 않음 | 열용량·열저항을 다시 보정하여 보고 응답 재현, 같은 플랜트에서 개선 제어기 재튜닝 | 정착 114 s 재현, 개선 제어기 81 s | Issue #1, PR #14 |
| 2 | 24조건 통합 시험에서 선행 장비가 21/24 완료로 나와 보고값 18/6과 다름 | 1D 충전 적분의 첫 스텝 튐, 점도 상수와 저장부 최소 체적 차이 | 적분 오류 수정, 보존 코드에서 B = 2811 K, 최소 체적 60 µL 역산 | 18 완료 / 6 미완료 재현 | Issue #2, PR #21 |
| 3 | 2D 솔버 결합 운전에서 셀 충전 체적이 저장부 유출량보다 4.7–7.3 % 큼 | 빈 선단 격자에서 계산상 역류 발생 | 해당 격자를 그 단계에서만 차단하고 압력을 다시 계산 | 체적 수지 오차 0.0004 % | 개발 기록, PR #23 |
| 4 | 온도 제어 1차안(램프 기준)이 선행 장비보다 느리고, 모델추종 초기안에서 센서 잡음 리플 증가 | 램프가 히터 용량을 다 쓰지 못함, 모델과 측정에 다른 필터 적용 | 모델추종 2자유도 PI로 재설계, 측정·모델 동일 필터 적용 | 정착 81 s, 오버슈트 0 | PR #14, #23 |
| 5 | 축력 프라이밍 후 저유량에서 과토출 | 감속 중 추가 압축량을 고려하지 않고 문턱에서 전환 | 감속 압축량을 미리 더하는 예측 제동 | 첫 토출 0.68 s, 누적 오차 ±0.2 % 이내 | PR #23 |
| 6 | 1 µL/min, 저장량 65 µL에서 충전 정지 | 모세관 흡입량이 공급량보다 커서 저장부가 비어 버림 | 저장부 잔량 기반 공급 피드백 추가 | 24조건 모두 충전 완료 | PR #23 |
| 7 | 기본 범프 셀이 평판 셀보다 느리고 보이드가 두 배 이상 많음 | 범프 뒤에서 갈라진 선단이 다시 만나며 공기를 가둠 | 범프 배열 72개 후보를 2D 솔버로 비교, 독립 시드·조밀 격자로 재검증 | 충전 시간 −13 %, 보이드 −35 % | PR #23 |
| 8 | 반사광 영상에서 선단 위치를 잘못 출력 | 밝기 임계값이 반사광에 흔들림 | 신뢰도 정규화와 반사광 감지, 신뢰도 부족 시 출력 보류 | 1 mm 이상 틀린 출력 0건 | Issue #5, PR #23 |
| 9 | CAD 부품 간섭과 치수 없는 도면 | 초기 배치에서 부품 간섭 8건, 정비 경로 부족 | 배치 수정, 좌표 치수 자동 기입 | 간섭 0건, 정비 접근 6/6, 도면 24장 | Issue #8, PR #23 |
| 10 | MCU 정지 시 히터 차단 불가, 팬 정지 시 제어함 과열, 단일 채널 가드는 지락 구분 불가 | 안전 기능이 소프트웨어 감시에만 의존 | 85 °C 온도 리미터·냉각 유량 스위치를 하드와이어 안전 체인에 추가, 2채널 역상 가드 | ngspice 안전 체인 10/10 통과 | Issue #19, PR #23 |
| 11 | 열팽창에 따른 간극 변화의 부호가 해석 가정에 따라 바뀜 | 접촉 조건 없이 계산, 재료별 기여 미분리 | CalculiX 접촉 모델, 재료 특성을 하나씩 바꾼 부호 분해 | 간극 변화 0.47 µm, 스페이서 팽창이 지배 | Issue #3, PR #23 |
| 12 | Python 기본 인자(Kp 8, τf 6 s)가 검증 스크립트·시뮬레이터 값과 다름 | 튜닝 후 기본 인자 미갱신 | 기본 인자를 최종값 Kp 4, τf 4 s로 통일 | 세 구현의 제어기 값 일치 | PR #26 |

남은 개선 과제는 Issue #4(미세 보이드 검출 F1 향상)에서 관리한다.

## 14. 개발 및 버전 관리

[개발 이력](docs/development/ThermoFlow2_Development_History.md), [문제 추적](docs/development/issues/README.md), [PR](https://github.com/lkj060510-web/ThermoFlow-EDU-2.0/pulls?q=is%3Apr)을 통해 변경과 검토 기록을 확인할 수 있다. AI 도구의 사용과 기여 내역은 기존 개발 기록에서 확인할 수 있다.
