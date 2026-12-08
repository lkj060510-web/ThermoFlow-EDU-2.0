# 중간고사 보존 코드 직접 재실행 (Claude 작업공간, 격리 실행)

- 소스: `legacy/midterm_replay/` (Codex 패키지 C, sha256 19/19 일치). 원본은 수정하지 않고 임시 폴더에 복사해 실행했다.
- 환경: Python 3.13.18, numpy 2.5.3 (요구 2.5.5), scipy 1.18.1, opencv-python-headless 5.1.0.95, matplotlib 3.11.2, cadquery 2.8.0, ezdxf 1.4.5. numpy 패치 버전만 다르다.
- 명령 (임시 폴더에서, `-I` 격리 모드):
  - 대표 2건: `python3 -I baseline/replay.py baseline --representative` → 2/2 일치, 87.8 s (`replay_representative.log`)
  - 전체 44건: `python3 -I baseline/replay.py baseline` → **44/44 일치** (`replay_44.log`, `summary_44.csv`, `run_44.json`)
- 비교 기준: 보존 결과 파일과 상대오차 1e-8 이내 (처리시간 `vision_median_ms` 제외, 기계 의존).
- 실패 로그: 없음 (differences.csv 비어 있음 → 생성되지 않음).
- 트레이스·이벤트·영상 CSV(23 MB)는 용량 때문에 저장소에 넣지 않았다. 같은 명령으로 다시 만들 수 있다.
