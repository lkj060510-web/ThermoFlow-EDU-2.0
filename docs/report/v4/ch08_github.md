# 8. GitHub 기반 개발 관리

## 8.1 저장소 구조

모든 코드, CAD 스크립트, 도면, 해석 입력과 결과, 보고서 원고는 공개 GitHub 저장소 하나에서 관리했다. 저장소 주소는 <https://github.com/lkj060510-web/ThermoFlow-EDU-2.0> 이다. 폴더는 세 가지 결과물과 검증 자료가 바로 보이도록 나눴다.

| 폴더 | 내용 | 결과물 |
|---|---|---|
| `cad/` | CadQuery 조립 스크립트, STEP·GLB 출력, 렌더링 | ① 하드웨어 |
| `drawings/` | 조립도·부품도 SVG·PDF·DXF, BOM | ③ 도면 |
| `electronics/` | KiCad 회로도 생성 스크립트, 넷리스트, 규칙 검사, ngspice 안전 회로 | ① 하드웨어, ③ 도면 |
| `analysis/` | CalculiX 열·구조 해석 입력과 결과 | ③ 데이터 |
| `data/design_inputs/` | 공통 설계 데이터 (`geometry.json`, 입출력 맵, 보정값) | 공통 |
| `src/thermoflow/` | 물리 모델 Python 패키지 | ② 소프트웨어 |
| `simulator/` | 브라우저 시뮬레이터 원본, 빌드 스크립트, Python 서버, 배포본 | ② 소프트웨어 |
| `validation/` | 검증 스크립트, 결과 CSV, 그림, 실행 기록 | ③ 데이터 |
| `tests/` | 자동 시험 33개 | ② 소프트웨어 |
| `docs/`, `presentation/`, `video/` | 보고서, 설계서, 실습 매뉴얼, 발표 자료, 시연 영상 | 문서 |
| `legacy/` | 선행 장비 재현에 쓴 보존 코드 | 기준선 |

: @T 저장소 폴더 구성

## 8.2 Issue, 브랜치, Pull Request

작업은 Issue 로 먼저 정의하고, 기능별 브랜치에서 구현한 뒤 Pull Request(PR)로 `main` 에 합쳤다. Issue 는 모두 18건이며 17건을 완료했다. 아직 열려 있는 Issue #4 는 보이드 F1 개선(0.78 → 목표 0.90)이다. PR 은 7건이며 모두 검토 후 병합했다([@fig:github]). 커밋은 44개다.

![@F 브랜치에서 PR 을 거쳐 main 에 병합된 이력과 Issue 현황 (GitHub API 자료로 작성).](img/d_github.png){#fig:github width=100%}

| PR | 브랜치 | 내용 | 관련 Issue |
|---|---|---|---|
| #13 | `phase0/records` | 개발 기록, 원본 자료 점검, 도구 시험 | #11 |
| #14 | `fix/issue-01-baseline-recalibration` | 선행 장비 온도·공급 기준선 재보정, 2.0 온도 제어기 재조정 | #1 |
| #21 | `fix/issue-02-24conditions` | 선행 장비 24조건 18/6 결과 재현 | #2 |
| #22 | `feat/interfaces-handoff` | 하드웨어 설계 입력 인터페이스와 스키마 반영 | #15–#20 |
| #23 | `feat/flow-partial-bumps` | 부분 높이 범프 유동, 하드웨어 설계·해석, 영상, 통합 비교, 시뮬레이터 | #3–#9 (#4 는 진행 중) |
| #24 | `feat/video-calibration-report` | 영상 기반 점도 보정, 시연 영상, 보고서, README | #6, #10, #11, #12 |
| #25 | `docs/final-report` | 최종 산출물 정리 | – |

: @T Pull Request 이력

PR 마다 변경 요약, 실행한 검증 명령, 바뀐 결과 수치를 본문에 적었다. 예를 들어 2D 유동 솔버의 빈 선단 역류 문제(5.4절)는 체적 수지 점검에서 발견해 Issue 로 기록하고, 고친 뒤 결합 체적 오차가 0.0004 % 로 줄어든 것을 PR 본문에 남겼다. 이렇게 하면 어떤 수치가 어느 변경에서 나왔는지 나중에 추적할 수 있다. GitHub Release 는 저장소 권한 문제로 만들지 못했고, 최종 배포본은 ZIP 파일로 제공한다.

## 8.3 재현 방법

모든 결과는 저장소의 스크립트로 다시 만들 수 있다. Python 3.11 이상과 `requirements.txt` 의 패키지가 필요하다. 해석 결과를 다시 계산하려면 CalculiX, 회로를 다시 만들려면 KiCad 와 ngspice 가 추가로 필요하다.

```bash
pip install -r requirements.txt
python -m pytest -q                                   # 자동 시험 33개
python validation/scripts/flow_model_verification.py  # 2D 솔버 검증
python validation/scripts/integrated_24_conditions.py # 24조건 통합
python validation/scripts/integrated_ablation.py      # 요인 분리 16조합
python cad/assembly/build.py && python cad/assembly/drawings.py   # CAD·도면
python simulator/src/build.py && python simulator/tools/package_simulator.py
python simulator/server.py                            # 시뮬레이터 + Python 정밀 모드
python tools/make_final_package.py                    # 최종 ZIP
```

학생과 교수자는 설치 없이 배포 ZIP 의 `Start_Simulator.bat`(Windows) 또는 `start_simulator.sh` 를 실행하거나 `ThermoFlow2_Simulator.html` 을 브라우저로 열면 된다. Python 정밀 모드는 `Start_Precision_Mode.bat` 또는 `start_precision_mode.sh` 로 `Application/server.py` 를 띄워 쓴다. 배포 ZIP 은 압축을 푼 상태에서 19개 항목을 자동 점검했고 모두 통과했다(6.7절).
