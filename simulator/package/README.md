# ThermoFlow-EDU 2.0 Virtual Laboratory

교육용 모세관 언더필(Capillary Underfill, CUF) 장비의 가상 실험실입니다. 3D 장비 모델, 온도·공급·안전 제어, 2D 충전 유동, 영상 분석을 한 화면에서 운전합니다. 모든 값은 모델 계산(시뮬레이션) 결과입니다.

## 실행 방법

| 방법 | 필요한 것 | 실행 |
|---|---|---|
| 브라우저 모드 | Chrome 또는 Edge (최신) | `Start_Simulator.bat` 더블클릭 (또는 `ThermoFlow2_Simulator.html` 을 브라우저로 열기) |
| 정밀 모드 | 브라우저 + Python 3.10 이상 | `Start_Precision_Mode.bat` 더블클릭 → 브라우저가 http://127.0.0.1:8765/ 로 열림 |

macOS·Linux 는 `start_simulator.sh`, `start_precision_mode.sh` 를 사용합니다. 정밀 모드를 처음 실행하면 numpy·scipy 가 없을 때 자동 설치합니다(인터넷 필요). 인터넷이 없으면 브라우저 모드만 사용하세요.

## 화면 구성

- **상단 KPI 띠**: 장비 상태, 셀 온도, 히터 출력, 충전률, 보이드, 영상 선단, 저장부, 토출, 사이클 시간, 고장
- **왼쪽**: 공정 조건(간극, 셀 종류, 온도, 유량, 저장량, 단열, 외기), 유체 물성, 운전 버튼(START, E-STOP, RESET, 커버), 고장 주입(실습 모드), 측정값
- **가운데**: 3D 장비 (드래그 회전, 클릭 부품 정보, 분해, 투시, 시점 버튼), 온도·히터 출력·선단·충전률 그래프
- **오른쪽**: 셀 상부 관찰과 영상 분석(충전/미충전/보이드/범프 분류, 보이드 개수·면적, 품질 판정), 이벤트 로그
- **아래 탭**: 학생 실험 A–E, 1.0/2.0 비교, 공정 조건 추천, Python 정밀 계산, 모델·한계

## 기본 운전 순서

1. 공정 조건을 고르고 **조건 적용 · 초기화**
2. **START** → 예열(PREHEAT) → 프라이밍(PRIMING) → 충전(DISPENSING) → 완료(DONE)
3. **운전 기록 CSV 저장**으로 시간별 기록을 저장
4. 고장 시: 원인 제거 → **RESET** 을 눌렀다 뗌 → 새 **START**

## 폴더

```
ThermoFlow2_Simulator.html   단일 파일 시뮬레이터 (오프라인 동작)
Start_Simulator.bat          브라우저 모드
Start_Precision_Mode.bat     정밀 모드 (Python 솔버 연결)
Application/                 정밀 모드 서버와 계산 패키지 (server.py, thermoflow/, data/, requirements.txt)
```
