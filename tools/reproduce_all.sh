#!/usr/bin/env bash
# ThermoFlow-EDU 2.0 결과 전체 재현. 저장소 루트에서: bash tools/reproduce_all.sh
# 출력: validation/results (CSV·JSON), validation/figures (PNG), validation/logs (로그). 모든 결과는 모델 계산값이다.
# 전체 소요: 4코어 기준 약 2–3시간 (통합 24조건·격자 수렴이 대부분).
set -euo pipefail
cd "$(dirname "$0")/.."
run() { echo "== $1"; s=$(date +%s); python3 "validation/scripts/$1"; echo "   $(( $(date +%s) - s )) s"; }
run export_design_input_examples.py      # 설계 입력 예시
run calibrate_thermal_model.py           # 온도 플랜트 보정
run calibrate_supply_model.py            # 공급부 보정
run reproduce_v1_24_conditions.py        # 선행 모델 24조건 재현
run temperature_supply_control.py        # 온도 제어·정밀 공급 (V01–V02)
run flow_model_verification.py           # 유동 해석기 검증 (V03)
run flow_cells_9types.py                 # 표준 셀 9종·격자 수렴 (V04)
run vision_tracking_validation.py        # 선단 추적 (V05)
run vision_class_metrics.py              # 보이드 분류 (V06)
run vision_viscosity_calibration.py      # 점도 보정 (V07)
run safety_fault_injection.py            # 고장 주입 42 시나리오 (V08)
run bump_optimization_and_recommendation.py  # 최적화·추천 (V09)
run optimization_verification.py         # 최적화 재검증 (V10)
run integrated_24_conditions.py          # 통합 24조건 (V11)
run integrated_24_summary.py
run integrated_ablation.py               # 기여도 분석 (V12)
run hardware_motor_enclosure_check.py    # 모터·제어함 (V13)
python3 -m pytest -q tests | tee validation/logs/pytest.log
