# 구조·열·유동 해석

| 파일 또는 경로 | 용도 |
| --- | --- |
| [contact](structural/contact/) | CalculiX 접촉 입력. 파일명의 g, T, h는 각각 셀 간극, 온도, 메시 크기를 나타낸다. |
| [contact_fea.py](structural/contact_fea.py) | 셀의 접촉과 접합을 모델링하고 변위·응력·간극 변화를 집계한다. |
| [cell_thermal_cases.py](thermal/cell_thermal_cases.py) | 단열 및 가열 조건별 열 해석을 계산한다. |
| [hs2d.py](../src/thermoflow/hs2d.py) | 셀 기하와 수지 조건으로부터 충전 전선, 충전율과 보이드를 계산한다. |
| [results](../validation/results/) | 해석 결과를 비교한 CSV와 모델 검증 자료. |
