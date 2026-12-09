# 8. GitHub 기반 개발 관리

## 8.1 저장소 구조

코드, CAD 스크립트, 도면, 해석 입력과 결과, 보고서 원고는 공개 GitHub 저장소 <https://github.com/lkj060510-web/ThermoFlow-EDU-2.0> 에서 관리하였다. 폴더는 세 가지 산출물과 검증 자료를 쉽게 찾을 수 있도록 구성하였다([@tbl:repo]).

본문의 표와 코드 제목에 적은 파일 이름과 경로는 이 저장소를 기준으로 한다. 독자는 저장소 주소에 접속하여 폴더를 차례로 열거나, 저장소 화면에서 키보드의 t 키를 눌러 파일 이름을 입력하면 해당 파일을 바로 열어 볼 수 있다. 코드는 `src/thermoflow/`와 `simulator/`에, 검증 결과 CSV와 그래프는 `validation/results/`와 `validation/figures/`에, 도면과 BOM은 `drawings/`에 있다. 예를 들어 [@tbl:vmethod] 의 `flow_model_verification.csv`는 `validation/results/flow_model_verification.csv`이며, 4.3절의 BOM은 `drawings/TF2_BOM.csv`와 엑셀 파일 `drawings/TF2_BOM.xlsx`이다. 결과를 직접 다시 계산하는 방법은 8.3절에 정리하였다.

| 폴더 | 내용 | 결과물 |
|---|---|---|
| `cad/` | CadQuery 조립 스크립트, STEP·GLB 출력, 렌더링 | ① 하드웨어 |
| `drawings/` | 조립도·부품도 SVG·PDF·DXF, BOM | ③ 도면 |
| `electronics/` | KiCad 회로도 생성 스크립트, 넷리스트, 규칙 검사, ngspice 안전 회로 | ① 하드웨어, ③ 도면 |
| `analysis/` | CalculiX 열·구조 해석 입력과 결과 | ③ 데이터 |
| `data/design_inputs/` | 공통 설계 데이터 (`geometry.json`, 입출력 맵, 보정값) | 공통 |
| `src/thermoflow/` | 물리 모델 Python 패키지 | ② 소프트웨어 |
| `simulator/` | 브라우저 시뮬레이터 원본, 빌드 스크립트, Python 서버, 배포본 | ② 소프트웨어 |
| `docs/process-lab/`, `docs/simulator/` | 온라인 공정 실습 홈페이지 (PR #27 브랜치) | ② 소프트웨어 |
| `validation/` | 검증 스크립트, 결과 CSV, 그림, 실행 기록 | ③ 데이터 |
| `tests/` | 자동 시험 33개 | ② 소프트웨어 |
| `docs/`, `presentation/`, `video/` | 보고서, 설계서, 실습 매뉴얼, 발표 자료, 시연 영상 | 문서 |
| `legacy/` | 선행 장비 재현에 쓴 보존 코드 | 기준선 |

: @T 저장소 폴더 구성 {#tbl:repo}

## 8.2 Issue, 브랜치 및 Pull Request

작업은 Issue로 먼저 정의하고 기능별 브랜치에서 구현한 뒤 Pull Request(PR)로 `main`에 병합하였다. 보고서 작성 시점(2026년 12월 9일)에 GitHub API로 확인한 저장소 상태는 Issue 18건 중 17건 완료, PR 9건 중 7건 병합, `main` 커밋 44개이다. 열려 있는 Issue #4는 보이드 F1 개선(0.78 → 목표 0.90)이며, 열려 있는 PR 2건은 최종 보고서 정리(#26)와 온라인 공정 실습 홈페이지(#27)로 검토 중이다([@fig:github]).

![@F 브랜치에서 PR을 거쳐 main에 병합된 이력과 Issue 현황 (GitHub API 자료로 작성)](img/d_github.png){#fig:github width=100%}

| PR | 브랜치 | 내용 | 관련 Issue |
|---|---|---|---|
| #13 | `phase0/records` | 개발 기록, 원본 자료 점검, 도구 시험 | #11 |
| #14 | `fix/issue-01-baseline-recalibration` | 선행 장비 온도·공급 기준선 재보정, 개선 온도 제어기 재조정 | #1 |
| #21 | `fix/issue-02-24conditions` | 선행 장비 24조건 18/6 결과 재현 | #2 |
| #22 | `feat/interfaces-handoff` | 하드웨어 설계 입력 인터페이스와 스키마 반영 | #15–#20 |
| #23 | `feat/flow-partial-bumps` | 부분 높이 범프 유동, 하드웨어 설계·해석, 영상, 통합 비교, 시뮬레이터 | #3–#9 (#4 는 진행 중) |
| #24 | `feat/video-calibration-report` | 영상 기반 점도 보정, 시연 영상, 보고서, README | #6, #10, #11, #12 |
| #25 | `docs/final-report` | 최종 산출물 정리 | – |
| #26 | `docs/report-rewrite` | 최종 보고서 재작성 (검토 중) | – |
| #27 | `claude/project-thread-ws5zvl` | 온라인 공정 실습 홈페이지 (검토 중) | – |

: @T Pull Request 이력

각 PR에는 변경 요약, 실행한 검증 명령, 변경된 결과 수치를 기록하였다. 예를 들어 2D 유동 솔버의 빈 선단 역류 문제(5.4절)는 체적 수지 점검에서 발견하여 Issue로 기록하고, 수정 후 결합 체적 오차가 0.0004 %로 감소한 결과를 PR에 남겼다. 이를 통해 각 수치가 어떤 변경에서 나왔는지 추적할 수 있다. 최종 배포본은 ZIP 파일로 제공한다.

## 8.3 재현 방법

모든 결과는 저장소의 스크립트로 재현할 수 있으며, Python 3.11 이상과 `requirements.txt`의 패키지가 필요하다. 해석을 다시 수행하려면 CalculiX, 회로를 다시 생성하려면 KiCad와 ngspice가 추가로 필요하다.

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

학생과 교수자는 배포 ZIP의 `Start_Simulator.bat`(Windows) 또는 `start_simulator.sh`를 실행하거나 `ThermoFlow2_Simulator.html`을 브라우저로 열어 사용할 수 있다. Python 정밀 모드는 `Start_Precision_Mode.bat` 또는 `start_precision_mode.sh`로 `Application/server.py`를 실행하여 사용한다.
