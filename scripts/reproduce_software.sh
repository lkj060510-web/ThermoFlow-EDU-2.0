#!/usr/bin/env bash
# ThermoFlow-EDU 2.0 소프트웨어 파트 전체 재현 (Claude 담당). 저장소 루트에서 실행: bash scripts/reproduce_software.sh
# 결과: results/*.csv|json, figures/*.png, logs/*.log. 모든 결과는 시뮬레이션/합성 데이터이며 실측이 아니다.
set -euo pipefail
cd "$(dirname "$0")"
run() { echo "== $1"; /usr/bin/time -f "   %e s" python3 "$1"; }
run export_interface_examples.py   # 인수 스키마 예시 (가정값)
run calibrate_thermal.py           # ISSUE-01 온도 보정
run calibrate_supply.py            # ISSUE-01 공급 보정
run run_control.py                 # F03/F04 제어 비교
run run_flow.py                    # F02/F07 유동 (Washburn/Hele-Shaw, 수렴)
run run_24cond_midterm_repro.py    # ISSUE-02 중간고사 24조건 재현 민감도
run run_integrated.py              # 24조건 × 3모드 통합
run run_optimize.py                # F07/F08 최적화·추천
run run_vision.py                  # F05/F06 비전·보이드
run run_safety.py                  # F09 안전 SIL
cd .. && python3 -m pytest -q tests
