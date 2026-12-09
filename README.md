# ThermoFlow-EDU 2.0

**디지털 트윈 지향 가상 장비 및 설계 검증 플랫폼** · 온도 의존형 언더필 유동 교육 장비의 하드웨어·소프트웨어 통합 개발

![ThermoFlow-EDU 2.0 전체 장비](docs/report/v4/img/cover_render.png)

ThermoFlow-EDU 2.0 은 모세관 언더필(Capillary Underfill) 공정을 학생이 직접 예측하고 관찰하는 교육 장비입니다. 실물을 만들기 전에 CAD, 공통 설계 데이터, 공정 모델로 **가상 장비**를 먼저 만들고, 그 가상 장비를 운전한 결과로 하드웨어와 제어를 함께 고쳤습니다.

> **모든 성능 수치는 시뮬레이션값입니다.** 실물 제작, 측정, 안전 인증은 하지 않았습니다. 이 저장소의 가상 장비는 실물과 실시간으로 연결되는 운영형 디지털 트윈이 아니라, 설계를 검증하기 위한 플랫폼입니다.

## 세 가지 결과물

| | 결과물 | 내용 | 위치 |
|---|---|---|---|
| ① | **교육용 하드웨어 설계** | 420 × 350 × 418 mm, 부품 120개 (가공 83, 구매 37), 교체형 관찰 셀 12종, 2채널 비상정지·85 °C 독립 차단 안전 회로 | `cad/`, `electronics/`, `analysis/` |
| ② | **통합 3D 가상 실험실** | 설치 없이 브라우저에서 여는 단일 HTML. 3D 장비, 2D 유동, 온도·공급 제어, 영상 분석, 고장 주입, 학생 실험 A–E, 공정 조건 추천, Python 정밀 모드 | `simulator/` |
| ③ | **상세 도면·검증 데이터** | 조립도 4장, 부품도 20장, 최적 셀 도면, BOM 120행, DXF 20개, 회로도·배선도, 검증 CSV·그림·로그와 재현 스크립트 | `drawings/`, `validation/` |

<table><tr>
<td><img src="docs/report/v4/img/p_v2_labeled.png" alt="하드웨어"></td>
<td><img src="docs/report/v4/img/s_ui.png" alt="가상 실험실"></td>
<td><img src="docs/report/v4/img/w_d00_views.png" alt="도면"></td>
</tr></table>

## 디지털 트윈 기반 개발 흐름

![개발 흐름](docs/report/v4/img/d_devflow.png)

`data/design_inputs/geometry_electrical_vision/geometry.json` 하나가 CAD, 도면, 2D 유동 솔버, 브라우저 시뮬레이터에 함께 들어갑니다. 예를 들어 범프 배열을 72개 후보 중에서 다시 고르면(지름 0.8 mm, 높이 25 µm), 도면, 해석, 가상 실험실이 모두 같은 값으로 바뀝니다. 독립 재계산에서 충전 시간은 13 % 줄었고 보이드는 3.56 % 에서 2.32 % 로 줄었습니다.

## 주요 결과 (시뮬레이션값)

선행 장비(1.0) 값은 같은 모델로 다시 계산한 기준값입니다.

| 항목 | 선행 장비 | 2.0 |
|---|---|---|
| 예열 정착 (45 → 65 °C) | 114 s | 81 s |
| 첫 토출 (25 µL/min) | 1.62 s | 0.68 s |
| 24개 조건 충전 완료 | 18 / 24 | 24 / 24 ※ |
| 공통 18조건 평균 사이클 | 254.6 s | 133.1 s |
| 정상 조명 영상 선단 출력 | 46.0 % | 97.6 % (오차 0.073 mm, 합성 영상) |
| 고장 42개 시나리오 감지·근본 원인 | 37 / 42 | 42 / 42 |
| 온도 리플 | 0.074 °C | 0.114 °C (커졌지만 목표 ±0.5 °C 이내) |

※ 완료 수 증가는 공급 부족 피드백이 공급량을 늘린 결과이고, 공통 18조건의 사이클 단축은 주로 예열 제어에서 나왔습니다.

처음 정한 KPI 12개 중 11개를 달성했고, 보이드 검출 F1 은 0.778 로 목표 0.90 에 미달했습니다. 2.0 개선 목표 11개는 모두 달성했습니다. 전체 판정은 기술 보고서 7장에 있습니다.

## 빠른 실행

**가상 실험실 (설치 불필요)**

```bash
# Windows: 배포 패키지의 Start_Simulator.bat 을 더블클릭
# macOS / Linux
bash simulator/dist/ThermoFlow2_Simulator_Package/start_simulator.sh
# 또는 HTML 을 Chrome·Edge 로 직접 열기
open simulator/dist/ThermoFlow2_Simulator.html
```

**웹 홈페이지 (GitHub Pages)**: 저장소 설정에서 Pages 를 `docs/` 폴더로 켜면 `/` 에 첫 화면, `/simulator/` 에 3D 가상 실험실, `/process-lab/` 에 공정 조건 실습실이 열립니다. `docs/simulator/index.html` 은 `python simulator/src/build.py` 결과를 복사한 것입니다.

**공정 조건 실습실 (브라우저, 설치 불필요)**

Gap·bump array·온도·공급 유량·reservoir 저장량을 바꿔 2D Hele-Shaw 충전 모델을 브라우저에서 직접 실행합니다. `docs/process-lab/index.html` (GitHub Pages 를 `docs/` 로 켜면 `/process-lab/`) 을 브라우저로 여세요 (빌드 시 `simulator/dist/ThermoFlow2_ProcessLab.html` 도 생성). 소스와 빌드는 `simulator/process_lab/` (`python simulator/process_lab/build_lab.py`), Python 24조건 비교는 `node simulator/process_lab/parity.mjs`.

**Python 정밀 계산 모드 (0.25 mm 격자)**

```bash
pip install -r requirements.txt
# Windows: Start_Precision_Mode.bat
bash simulator/dist/ThermoFlow2_Simulator_Package/start_precision_mode.sh   # http://127.0.0.1:8765
```

**자동 시험**

```bash
python -m pytest -q
```

<table><tr>
<td><img src="docs/report/v4/img/s_steps.png" alt="운전 단계"></td>
<td><img src="docs/report/v4/img/s_faults.png" alt="고장 주입"></td>
</tr></table>

## 문서

| 문서 | 경로 |
|---|---|
| 기술 보고서 (53쪽, PDF·DOCX) | `docs/report/ThermoFlow2_Technical_Report.pdf` |
| 보고서 수정 반영 확인표 | `docs/report/Report_Revision_Checklist.csv` |
| 실습 매뉴얼 | `docs/manual/ThermoFlow2_Laboratory_Manual.pdf` |
| 발표 자료 (PPTX·PDF, 발표자 노트) | `presentation/` |
| 기계 도면집, 전기 설계서, 공학 해석서, 제어·영상·최적화 설계서, 검증 보고서 | `docs/books/` |
| 개발 이력 | `docs/development/ThermoFlow2_Development_History.pdf` |
| 시연 영상 (무음, 한국어 자막, 약 3분 56초) | `video/ThermoFlow2_Demo.mp4`, `.srt` |

## 저장소 구조

```
src/thermoflow/       모델 패키지 (열·공급 제어, hs2d 2D 유동, vision2, safety_v2, 최적화)
simulator/            가상 실험실 (src, dist, server.py, 패키징·검증 도구)
cad/assembly/         CadQuery 모델, STEP·GLB, 렌더, 도면 생성
drawings/             도면 PDF·SVG·DXF, BOM
electronics/          KiCad 회로도, 배선도, ngspice 안전 체인
analysis/             CalculiX 열·구조 해석
validation/           scripts → results, figures, logs
data/design_inputs/   공통 설계 데이터 (geometry.json 등)
docs/                 보고서, 설계서, 실습 매뉴얼, 개발 이력
presentation/ video/  발표 자료, 시연 영상 생성 스크립트
tests/                pytest, JS–Python 일치 시험
tools/                문서·패키지 생성, 전체 재현 스크립트
legacy/               선행 장비 재현 코드 (수정하지 않음)
```

## 재현

```bash
pip install -r requirements.txt
bash tools/reproduce_all.sh                          # 검증 결과 전체 재계산 (4코어 약 2–3시간)
python cad/assembly/build.py && python cad/assembly/drawings.py
python simulator/src/build.py && python simulator/tools/package_simulator.py
python docs/report/v4/build_v4.py                    # 기술 보고서 PDF·DOCX
python tools/make_books.py all                       # 설계서·실습 매뉴얼
python presentation/make_presentation.py             # 발표 자료
python tools/make_final_package.py                   # 최종 ZIP
```

외부 도구: CalculiX, KiCad, ngspice, ffmpeg, pandoc, Chromium, Node.js(esbuild).

## 검증

- 자동 시험 33개 통과, Python 패키지와 브라우저 구현 18개 항목 상대 차이 6.1e-10 이하.
- 평판 셀 해석해와 2D 솔버 일치 0.000 %, 체적 수지 오차 0.0004 %.
- 안전 체인 ngspice 과도해석 10/10 통과 (거동 모델), 자체 회로 규칙 검사 오류 0.
- 배포 ZIP 을 새 폴더에 풀어 19개 항목 실행 점검 통과.

## 한계

- 실물 제작·측정·인증이 없습니다. 영상 평가는 유동 솔버로 만든 합성 영상을 썼습니다.
- 유동은 2D 깊이 평균 모델, 열·구조는 CalculiX 축약 모델입니다. 상용 수준의 FEA/CFD 가 아닙니다.
- 최종 회로는 KiCad 공식 ERC 를 실행하지 못해 자체 규칙 검사로 대신했습니다.
- 공정 추천기는 충전 시간을 약 18 % 과소 추정합니다.
- 흐린 영상에서는 선단을 내지 않고 보호 정지합니다.
- 권한 문제로 GitHub Release 를 만들지 못해, 시연 영상은 저장소의 `video/` 폴더로 제공합니다.

## 개발 관리

기능별 브랜치 → Pull Request → 검토 → 병합 순서로 개발했습니다. Issue 18건 중 17건을 완료했고, 남은 Issue #4 는 보이드 F1 개선입니다.

---
20251253 이경진 · UNIST · 2026. 12.
