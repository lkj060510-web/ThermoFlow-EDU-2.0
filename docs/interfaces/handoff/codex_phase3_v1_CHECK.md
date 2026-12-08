# Codex Phase 3 하드웨어 인수 패키지 v1 검사 (2026-12-09 KST, Claude)

패키지: ThermoFlow_Phase3_Hardware_Inputs.zip, 8개 파일, 44,830 B. `sha256.json` 의 7개 해시 모두 일치.

## 1. 요청 6항목 대비

| 요청 | 받음 | 판정 | 비고 |
|---|---|---|---|
| 1 셀 9종 기하 | geometry.json | **사용 가능** | 9종, 범프 25개(5×5), d 1.3 mm, p 3.5 mm, **높이 65 µm**, ROI 20×20, 유동 +Y. `cells_from_codex_geometry` 로 변환, 테스트 통과 |
| 2 열 해석 결과 | 없음 | **누락** | 유지 전력, R·C, ROI 온도 분포, 제어함 열수지 필요 |
| 3 구조 해석 결과 | 없음 | **누락** | 상대 간극 변화, 접촉, 메시 수렴 필요 |
| 4 공급 구동계 사양 | 없음 | **누락** | 시린지 내경, 리드, 커플링 강성, 백래시, 마찰, 모터 토크 곡선 필요 |
| 5 안전·센서 I/O 맵 | io_map.json | **부분** | Rev E 넷 54개와 핀. 역할(estop, reset, edm …) 표기 없음 → Claude 가 넷 이름으로 매핑 초안 작성 필요. 신규 회로·ERC 미완 |
| 6 카메라·마커 | 없음 | **누락** | 카메라 위치·화각·마커 CAD 좌표 필요. geometry 에 camera, lens, ring_light 부품 ID 만 있음 |

추가로 받은 것: `baseline_44.csv` (중간고사 보존 코드 재실행: 공정 24 + 고장 20, 보존 결과와 44/44 일치), `scenario.schema.json`, `requirement_status.csv`.

## 2. 반영한 것
1. 셀 기하 변환기와 테스트 (`thermoflow/interfaces.py`, `tests/test_interfaces.py`). `CellGeometry.bump_h_um` 추가.
2. 보존 코드 재실행 24조건을 1.0 기준선의 기준값으로 채택. Claude 1.0 재현 모델을 여기에 맞춤 (Issue #2):
   - 점도 온도계수 B 3728 → 2811 K (충전 25.02 → 14.84 s 에서 역산)
   - 저장부 최소 체적 60 µL (65 µL 조건 공급량에서 역산)
   - 결과: 완료 18 / 미완료 6, 미완료 조건 집합 동일, 충전시간 24조건 모두 ±0.5 s 안

## 3. 불일치·확인 필요
1. **범프 높이**: CAD 범프는 65 µm 부분 높이(간극 100 µm 에서 35 µm 틈). Claude 유동 솔버는 관통 기둥(d 0.8, p 2.0)을 가정했다. → 솔버에 국부 간극(h − 65 µm) 처리를 추가하고 CAD 값으로 다시 계산한다.
2. **1.0 예열**: 보존 코드는 45 °C 97/116 s, 65 °C 238/257 s (도달/정착). Claude 1.0 모델은 냉간 65 °C 에서 1358 s 로 크게 다르다. → 1.0 기준값은 보존 코드 재실행 값을 쓰고, Claude 1.0 모델은 45→65 °C 계단(중간고사 보고 78/114 s) 재현용으로만 쓴다. 보존 코드의 제어기 구조(초기 적분값, anti-windup)를 알려 주면 모델을 맞추겠다.
3. **고장 20종**: 보존 코드의 사유 코드(VISION_INVALID, COMMS, FLOW_LOW, E_STOP, COOLING_FLOW_LOW, FLOW_SENSOR_OPEN/SHORT, OUTPUT_MISMATCH, FEED_TIMEOUT, SUPPLY_LOSS, PRIME_TIMEOUT, WATCHDOG_RESET, RELAY_TEMP_HIGH, RTD_DISAGREE/OPEN/RANGE)가 Claude 안전 모델의 11개 범주와 다르다. → 2.0 안전 SIL 은 이 20종을 같은 이름으로 재현하고 신규 시험을 덧붙인다.
4. **보존 baseline 의 프라이밍 1.6 s, 60 s 창 오차 1.928 %** 는 중간고사 MC2 가정과 같다. 즉 보존 코드는 MC2 가정 상태이며, 2.0 비교의 1.0 기준은 이 값이다.
5. **requirement_status.csv**: C03(실물 시연 대체)은 사용자 확인으로 해소됨(12/8, 가상 시연 허용). C06·C07(원격 GitHub, PR, Issue)은 이미 원격 저장소 lkj060510-web/ThermoFlow-EDU-2.0 에서 Issue 12개, PR #13·#14 진행 중이다. Codex 쪽 기록도 갱신 필요.
6. **보존 코드 원본**: 재실행에 쓴 중간고사 소스와 실행 명령을 저장소에 함께 넣어 주면, 같은 조건 비교를 Claude 쪽에서도 직접 재실행할 수 있다.
