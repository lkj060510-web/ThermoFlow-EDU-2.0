# 공정 물리 모델과 정밀 제어 코드

| 파일 또는 경로 | 용도 |
| --- | --- |
| [thermal_midterm.py](thermal_midterm.py) | 온도 명령과 센서 값을 이용해 히터 출력을 계산한다. |
| [supply_midterm.py](supply_midterm.py) | 유량 명령을 받아 시린지 토출량, 첫 토출 시간과 누적 오차를 계산한다. |
| [hs2d.py](hs2d.py) | 간극·범프·유체 조건을 받아 충전 시간과 선단·보이드 결과를 계산한다. |
| [vision2.py](vision2.py) | 영상 정합, 선단 위치 추정 및 보이드 판정. |
| [optimize.py](optimize.py) | 범프 후보 평가와 공정 조건 추천. |
| [safety_v2.py](safety_v2.py) | 고장 입력의 보호 정지, 근본 원인 기록과 감시형 리셋. |
| [process.py](process.py) | 예열, 공급 및 유동을 결합한 조건별 비교. |
