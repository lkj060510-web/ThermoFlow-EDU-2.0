# 모델·안전 상태기계·두 구현 검증

| 파일 또는 경로 | 용도 |
| --- | --- |
| [test_physics.py](test_physics.py) | 물리 모델 검증. |
| [test_safety_v2.py](test_safety_v2.py) | 고장 상태 전이와 안전 로직 검증. |
| [test_js_parity.py](test_js_parity.py) | Node.js를 사용하는 Python·브라우저 계산 비교. |
| [test_midterm_port.py](test_midterm_port.py) | 중간고사 기준 모델 포팅의 비교 시험. |

저장소 루트에서 의존성 설치 후 `python -m pytest -q`를 실행한다. JavaScript 비교 시험에는 Node.js가 필요하다.
