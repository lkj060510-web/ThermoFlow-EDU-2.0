# 인수 인터페이스 (Codex ↔ Claude)

| 담당 | 범위 |
|---|---|
| Codex | MC4 파생 CAD, 조립·분해·부품 도면, BOM, KiCad 회로·ERC, 구조/열 검증, 셀 기하와 I/O 인수 자료 |
| Claude | 정밀 제어·안전, CUF 유동, 범프 배열 최적화, 조건 추천, 합성 비전·보이드 분류, 통합 시험, 최종 보고서·영상·발표 |

## 1. 좌표·단위 규약
- 단위: mm (간극만 µm), °C, W, N, µL, µL/min, s.
- CAD 셀 국부 좌표: 원점 = 관찰영역(20×20 mm) **주입 모서리의 중앙**, **+Y = 유동 방향**, +X = 폭 방향, +Z = 위.
- 솔버 좌표(thermoflow): x = Y_cad (0..20, 유동 방향), y = X_cad + 10 (0..20, 폭 방향). 변환: `thermoflow/interfaces.py` 의 `cad_to_solver`, `solver_to_cad`.
- 간극 100/200/300 µm, 배열 plain/inline/staggered → 셀 9종. 셀 ID 예: `G200-staggered-d0.8-p2`.
- 공급은 시린지 → **개방 저장부**. 셀로 강제 압송하지 않는다 (스키마에서 `outlet.into` 는 `open_reservoir` 만 허용).

## 2. 데이터 구분 (`data_class`)
`measured` 실측 · `fea` 수치해석 · `synthetic` 합성 · `theory` 이론 · `assumed` 가정 · `target` 목표. 실물 제작·측정은 하지 않았으므로 이 프로젝트에 `measured` 값은 없다.

## 3. Codex → Claude 입력 (스키마: `schemas/`, 현재 가정값 예시: `examples/*.assumed.json`)

| 파일 | 스키마 | 내용 | 쓰는 곳 |
|---|---|---|---|
| cell_geometry.json | cell_geometry.schema.json | 9종 셀: 간극, 배열, 범프 지름·피치, 범프 중심(CAD 좌표), 스페이서, STEP/도면 경로 | hs2d 유동, 최적화, 비전 정답 마스크, 3D UI |
| thermal.json | thermal_handoff.schema.json | 단열 3/6 mm 유지 전력, 열용량·열저항, 관찰영역 ΔT, 온도 맵 CSV, 제어함 열수지 | 온도 플랜트, 제어 튜닝, 균일도 |
| structural.json | structural_handoff.schema.json | 간극·온도·클램프별 상대 간극 변화, von Mises, 메시 수렴, 간극 맵 CSV | 유동 간극 보정, 보고서 |
| supply_drive.json | supply_drive.schema.json | 시린지 내경, 리드, 마이크로스텝, 커플링 강성, 백래시, 마찰, 모터 토크 곡선 | 공급 stick-slip 모델 |
| io_map.json | io_map.schema.json | KiCad 넷 이름 ↔ 역할(E-stop, 인터록, 센서, EDM, 출력) | 안전 상태기계 SIL |
| camera.json | camera.schema.json | 카메라 위치·기울기·해상도·fps, 기준 마커 CAD 좌표(4개 이상) | 비전 호모그래피, 합성 영상 |

받으면 `docs/interfaces/handoff/` 에 넣고 `pytest tests/test_interfaces.py` 로 검사한다. 스키마를 통과하지 못하면 쓰지 않는다.

## 4. Claude → 통합 출력 (results/)

| 파일 | 내용 | 구분 |
|---|---|---|
| control_temperature_compare.csv, control_supply_compare.csv | 1.0 대 2.0 제어 지표 | 시뮬레이션 |
| thermal_calibration.json, supply_calibration.json | 중간고사 보고값 재현 보정 | 보정 추정 |
| midterm_24cond_sensitivity.csv, integrated_24cond*.csv | 24조건 1.0 재현·1.0 설계@2.0 모델·2.0 | 시뮬레이션 |
| flow_*.csv | 9셀 충전, 격자 수렴(GCI) | 시뮬레이션 |
| opt_*.csv, recommend_*.json | 범프 배열 Pareto, 공정 조건 추천·기각 사유·불가 표시 | 시뮬레이션 |
| vision_*.csv | 선단 추적, 보이드 P/R/F1/IoU | 합성 |
| safety_sil_*.csv | 고장 주입 SIL | 시뮬레이션 |

## 5. 재현
```
pip install -r requirements.txt
bash scripts/reproduce_software.sh     # 전체 (약 30–40 분)
pytest -q tests                        # 테스트만
```
