# Executive Summary · 요약

## Overview

ThermoFlow-EDU 2.0 은 반도체 패키징의 모세관 언더필(Capillary Underfill, CUF) 공정을 학생이 직접 예측하고 관찰하도록 만든 교육용 장비다. 투명 석영 상판과 범프 기판 사이에 100·200·300 µm 간극을 둔 모사 셀(test cell)을 히터로 가열하고, 개방 저장부(open reservoir)에 공급된 수지가 모세관력만으로 셀을 채우는 과정을 상부 카메라로 촬영한다. 시린지 펌프는 개방 저장부를 보충할 뿐 셀에 압력을 가하지 않는다.

2.0 은 선행 개발 모델 ThermoFlow-EDU 1.0 의 구조와 시험 조건을 그대로 유지한 채, 제어(control), 공급(dispensing), 유동 모델(flow model), 영상(vision), 안전(safety), 사용자 인터페이스(UI)를 다시 설계한 버전이다. 장비 CAD, 제작 도면, 제어 회로와 같은 치수·부품으로 열·공급·유동·구조·영상 모델을 만들고, 이를 하나의 브라우저 3D 시뮬레이터(virtual laboratory)로 묶어 디지털 트윈(digital twin) 방식으로 개발하고 검증했다.

## Key Results

모든 수치는 1.0 과 2.0 을 같은 열 모델, 같은 공급 모델, 같은 시험 조건에서 시뮬레이션한 값이다. 실물 장비는 제작하지 않았다.

| 영역 | 지표 | 1.0 | 2.0 |
|---|---|---|---|
| Temperature control | 45→65 °C 정착 시간 (±0.5 °C) | 114 s | 81 s |
| Temperature control | 오버슈트 (공칭 모델) | 0.118 °C | 0.000 °C |
| Temperature control | 열손실 외란 최대 편차 | 1.21 °C | 0.74 °C |
| Precision dispensing | 첫 토출 지연 (1 / 25 µL/min) | 1.62 / 1.62 s | 1.32 / 0.68 s |
| Precision dispensing | 900 s 누적 토출 오차 (1 µL/min) | +0.03 % | −0.11 % |
| Process | 24개 시험 조건 충전 완료 | 18/24 | ⟦C_done⟧/24 |
| Process | 평균 사이클 시간 (공통 18조건) | ⟦A_cyc⟧ s | ⟦C_cyc⟧ s |
| Vision | 정상 조명 선단 출력 비율 / 평균 오차 | 50.4 % / 0.243 mm | 97.6 % / 0.047 mm |
| Safety | 고장 시나리오 42건 감지 | 37/42 | 42/42 |
| Safety | 복합 고장 8건 근본 원인(root cause) 일치 | 6/8 | 8/8 |
| Hardware | CAD / 제작 도면 / 회로 | 95 CAD 객체 / 보고서 그림 / 46 넷 | 120 부품 / 도면 24장 / Rev G 57 넷 |

: @T ThermoFlow-EDU 1.0 대비 2.0 주요 결과

## Engineering Highlights

1. 모델추종 2자유도 PI 제어기(model-following 2-DOF PI)에 측정·모델 동일 저역통과 필터를 더해, 정착 시간을 29 % 줄이면서 센서 잡음에 의한 온도 리플을 개발 초기안 0.214 °C 에서 0.114 °C 로 낮췄다.
2. 예압 너트(preloaded nut)와 축력 기반 프라이밍(force-based priming)에 예측 제동(predictive braking)을 더해 첫 토출을 앞당기면서, 저유량 과토출(+2.6 %)을 없앴다(−0.1 %).
3. 2D Hele-Shaw 유동 솔버의 선단 역류 누설을 찾아 고정(pinned front)으로 고쳐, 결합 운전의 체적 보존 오차를 −7.3 % 에서 기계 정밀도 수준으로 줄였다.
4. 가드 스위치를 2채널 역상 접점(antivalent contacts)으로 바꾼 Rev G 회로와 안전 감시기를 만들어, 1.0 이 놓치던 가드 지락·단선을 포함한 42개 고장 시나리오를 모두 감지했다.
5. 72개 범프 배열 후보를 평가하고, 독립 시드 재검증으로 선택 편향을 확인한 뒤 최적 셀을 CAD·도면·시뮬레이터에 반영했다.

## Remaining Limitations

모든 성능 값은 시뮬레이션 결과이며 실물 측정, 안전 인증은 하지 않았다. 유동·열·구조 모델은 교육용 장비 설계를 위한 축소 모델(reduced-order model)이다. 회로 규칙 검사는 자체 검사 스크립트로 했으며, KiCad 8 의 공식 ERC 는 실행 환경 문제로 수행하지 못했다. 그 밖의 한계는 13.2절에 정리했다.
