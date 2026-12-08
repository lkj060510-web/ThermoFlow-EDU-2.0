# ThermoFlow-EDU 2.0

**교육용 모세관 언더필(CUF) 공정 장비 고도화 — 디지털 트윈 지향 가상 장비.** Advanced Packaging 기말고사 대체 과제 (중간고사 ThermoFlow-EDU 1.0 의 고도화).

> **정직성 표시.** 실제 장비 제작·측정·안전 인증은 하지 않았다. 모든 결과는 직접 실행한 시뮬레이션, 합성 데이터, 이론값, 가정값이며 실측값이 아니다. 1.0 기준값은 중간고사 보존 코드를 다시 실행해 얻었다 (44/44 일치). 코드·문서·영상은 학생의 지시와 검토 아래 AI 도구(Claude, 일부 Codex)가 작성·실행했고, GitHub 리뷰는 **AI 리뷰이며 사람의 리뷰가 아니다.**

## 바로 보기

| 무엇 | 파일 |
|---|---|
| 기술 보고서 (개요 + 1–14장, 트러블슈팅 중심) | `report/ThermoFlow2_Report.pdf`, `.docx` |
| 시뮬레이션 설명 영상 (3분 24초, 자막, 장비 시연 중심) | `video/ThermoFlow2_demo.mp4`, `.srt`, `narration_script.txt` |
| 3D 시뮬레이터 (브라우저로 열기) | `simulator/dist/ThermoFlow2_Simulator.html` |
| 시뮬레이터 + Python 정밀 계산 | `python simulator/server.py` → http://127.0.0.1:8765 |
| 하드웨어 도면 24장, DXF, BOM 120행 | `drawings/` |
| CAD (CadQuery → STEP/GLB) | `cad/assembly/` |
| 회로 Rev F (KiCad) + 자체 ERC | `kicad/ThermoFlow2_RevF/` |
| 실행 캡처 (화면 + 로그) | `captures/` |
| 발표 자료, 학생 매뉴얼 | `presentation/`, `docs/student_manual.md` |

## 장비 개요

20 × 20 mm 관찰 셀(간극 100/200/300 µm, 평판·정렬·엇갈림 범프 25개)을 히터로 25–65 °C 로 유지하고, 시린지가 **개방 저장부**를 채우면 수지가 모세관력만으로 셀을 채운다 (강제 압송 없음). 상부 카메라가 선단과 보이드를 추적하고, 안전 상태기계가 고장 시 히터·모터를 끊는다. 프레임 420 × 350 × 418 mm, 부품 120개 (MC4 파생).

## 제어 로직과 알고리즘

| 기능 | 1.0 (중간고사) | 2.0 |
|---|---|---|
| 온도 제어 | PI (Kp 2.2, Ki 0.018) + 조건부 적분 AW | 모델추종 2-DOF PI: 기준 모델 + 모델 역산 FF (≤ 24 W) + PI (Kp 8, Ki 0.1) + 역계산 AW (Kaw 0.5) |
| 공급 | 1/16 µstep, 600 N/mm, 백래시 0.01 mm, 프라이밍 max(Q, 25) µL/min | 예압 너트 (백래시 0.005 mm [가정]) + 축력 기반 프라이밍 (100 µL/min, F ≥ fs − 0.3 N 에서 종료) + 공급 부족 피드백 |
| 유동 모델 | 평판 1D | 2D Hele-Shaw, 부분 높이 범프 국부 간극, 조화평균 컨덕턴스, 보이드 판정, 공급–유동 체적 은행 결합 |
| 영상 | 마커 정합 + 임계값 | ArUco 정합, 밝기 정규화 신뢰도, "마지막 어두운 구간" 선단, 임계값 제한, 반사광 감지, 낮은 신뢰도 시 출력 보류 → STOP |
| 모델 보정 | — | 추적 선단으로 유효 점도 배율 k 추정 → 충전 시간 예측 |
| 안전 | 감시형 리셋, EDM, 고장 20종 | + 다중 고장 코드와 근본 원인, 가드·공급 부족·제어함 과열 감지 |
| 공정 추천 | — | 360조건 중 제약(보이드 ≤ 3 %, T ≤ 65 °C, 고갈 금지) 만족 조건의 최소 사이클 |

## 핵심 결과 (같은 조건)

| 항목 | 1.0 | 2.0 | |
|---|---|---|---|
| 정착 (45→65 °C) / 오버슈트 | 114 s / 0.118 °C | 81 s / 0.000 °C | 개선 |
| 열손실 외란 최대 편차 | 1.21 °C | 0.40 °C | 개선 |
| 센서 잡음 리플 | 0.074 °C | 0.214 °C | **악화** |
| 첫 토출 (1 µL/min) | 1.62 s | 0.58 s | 개선 |
| 900 s 과토출 (1 µL/min) | 0.004 µL | 0.395 µL | **악화** |
| 24조건 완료 / 공통 18조건 사이클 | 18 / 254.6 s | 24 / 130.6 s | 개선 |
| 공통 18조건 보이드 | 1.66 % | 2.63 % | **악화** |
| 영상 정상 출력 / MAE (새 시드, 합성) | 50.4 % / 0.243 mm | 97.6 % / 0.047 mm | 개선 |
| 영상 반사광 출력 (새 시드, 합성) | 34.3 % | 40.8 % | 목표 미달 |
| 보이드 픽셀 F1 | — | 0.667 | 목표 0.70 미달 |
| 신규 고장 12종 감지 | 9 | 11 | 가드 지락은 둘 다 미검출 |

## 트러블슈팅 로그 (요약 — 전체는 보고서 9장)

| # | 문제 | 해결 |
|---|---|---|
| 1 | 1차본이 1.0 을 자체 플랜트로 계산해 개선을 부풀림 (E1–E10) | 중간고사 보존 코드 재실행 기준으로 모든 비교 재작성 |
| 2 | 2.0 온도 1차 튜닝이 1.0 보다 느림 (195 s) | 기각, 모델추종 2-DOF 로 재설계 |
| 3 | CAD r1 간섭 8건, 셀 상부 인출 실패 | 배치 수정 r2: 0건, 6/6 |
| 4 | 도면에 치수 없음 (학생 지적), µ 글리프·원기둥 이음선·지름 겹침 | 좌표 치수 자동화, 24장 재생성 |
| 5 | 자체 ERC 규칙이 결함 5개 중 2개만 검출 | 끊기·채널 분리 조건 추가 → 6/6 |
| 6 | CalculiX 마찰 접촉 미수렴, 접합 응력 특이점, Codex 와 부호 반대 | 마찰 없는 접촉, 응력 제외, 부호 문제는 미해결 (#16) |
| 7 | Vision 2.0 1차: 어두운 조명·반사광에서 1.0 보다 나쁨 | tune 세트로만 수정, 새 시드로 1회 검증, 반사광 과적합 기록 |
| 8 | 통합 비교 모드 B 가 기본값 버그로 범프 셀 사용 | plain 명시, 재실행, 결론 정정 (PR #23) |
| 9 | 모드별 완료 조건 집합이 달라 평균 비교 불가 (AI 리뷰 지적) | 공통 18조건 재계산 |
| 10 | 범프가 보이드를 줄이지 못함 | 결과 그대로 보고 |

## 재현

Python 3.11+. 외부 도구: CalculiX, KiCad 7 (kicad-cli), ngspice, espeak-ng, ffmpeg, pandoc, Chrome, Node (esbuild).

```bash
pip install -r requirements.txt
python -m pytest -q                         # 33 passed
python validation/scripts/temperature_supply_control.py       # 온도·공급 1.0 대 2.0
python validation/scripts/flow_cells_9types.py                  # 유동 (9셀, GCI)
python validation/scripts/vision_tracking_validation.py               # 영상 (합성, 1–2 h)
python validation/scripts/vision_viscosity_calibration.py        # 영상 기반 점도 보정
python validation/scripts/integrated_24_conditions.py && python validation/scripts/integrated_24_summary.py
python validation/scripts/bump_optimization_and_recommendation.py              # 범프 72후보·공정 추천
python validation/scripts/hardware_motor_enclosure_check.py             # 모터·제어함
python fea/contact_fea.py && python fea/report_contact.py
python cad/assembly/build.py && python cad/assembly/drawings.py
python kicad/gen_revf.py && python kicad/erc_revf.py
python simulator/src/build.py && python simulator/server.py
python video/record_sim.py && python video/make_video.py   # 무음 + 자막
bash report/build_v2.sh
```

## 폴더 구조

```
thermoflow/   모델 패키지 (열·공급 보존 포팅, hs2d, vision2, safety_v2, optimize)
scripts/      실행 스크립트 → results/ (CSV·JSON), figures/, logs/
cad/assembly/    CadQuery 모델·빌드·도면 생성
drawings/     도면 PDF/SVG/DXF, BOM
kicad/ spice/ 회로
fea/          CalculiX 입력 생성·결과 (대용량 .frd/.dat 는 재생성)
simulator/    three.js 시뮬레이터 (src, dist, server.py)
tests/        pytest, JS↔Python 일치 시험
legacy/       중간고사 보존 코드 (수정하지 않음)
captures/     실행 캡처
docs/         Phase 기록, Issue 기록, 인수 인터페이스, 학생 매뉴얼
report/ video/ presentation/
```

## GitHub 이력

기능별 브랜치 → PR → AI 리뷰 → 수정 → 병합 순서. PR #13 (Phase 0), #14 (기준선 재보정), #21 (24조건 재현), #22 (인수 인터페이스), #23 (하드웨어·해석·비전·시뮬레이터, 리뷰 지적 반영 후 병합), #24 (영상·보정·보고서). Issue #1–#20 에 문제와 결과를 기록했다. 1차본은 태그 `v2.0-draft1`. 날짜를 조작한 커밋은 없다.
