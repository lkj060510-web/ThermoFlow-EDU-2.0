# 중간고사 보존 코드 (Codex 제공, 수정 금지 복사본)
- 출처: Codex Phase 3 C 패키지 (ThermoFlow_Phase3_C_Baseline_Replay.zip), sha256.json 19개 해시 일치 확인.
- 실행: `python baseline/replay.py baseline` (Codex 가 44/44 일치 확인). Claude 는 아직 실행하지 않았다(정적 검토만).
- 정적 검토 결과: 외부 프로세스·네트워크·파일 삭제 호출 없음. 1.0 온도 제어 = PI(Kp 2.2, Ki 0.018/s) + **조건부 적분 anti-windup**, 플랜트 = 2극 모델(3.445 °C/W·226 s, 0.320 °C/W·3598 s), 외란 = 2200–2700 s 히터 이득 ×0.73.
