# Vision 2.0 2차 평가 (run 2) — 합성 영상

- 조정(tune) 세트만 보고 고친 뒤 실행. valid_seen(시드 21–23)은 1차 평가 때 이미 본 세트라 독립 검증이 아님.
- valid_new(시드 31–33, G100 inline 45 °C / G300 staggered 65 °C / G200 staggered 55 °C)는 수정 후 처음 돌린 세트.
- 모든 영상은 합성(렌더) 영상이며 실측 카메라 영상이 아님.

| 세트 | 조건 | 1.0 출력 % | 2.0 출력 % | 2.0 MAE mm | 오출력(>1 mm) |
|---|---|---|---|---|---|
| valid_new | nominal | 50.4 | 97.6 | 0.047 | 0 |
| valid_new | dim | 50.4 | 97.6 | 0.046 | 0 |
| valid_new | low_contrast | 0 | 97.6 | 0.054 | 0 |
| valid_new | reflection | 34.3 | **40.8** | 0.055 | 0 |
| valid_new | transient_occlusion | 45.5 | 96.0 | 0.043 | 0 |
| valid_new | persistent_occlusion | 30.4 | 40.0 | 0.030 | 0 |
| valid_new | blur / severe_blur | 0 | 0 (STOP) | – | 0 |

## 남은 한계 (숨기지 않음)
- 반사광: tune 68.7 % → valid_new 40.8 %. 조정 세트에 과적합된 부분이 있음. 다만 틀린 위치를 내지 않고 LOW_CONF 로 출력을 보류함.
- blur 는 두 버전 모두 출력 0 (STOP). 2.0 은 흐린 영상을 고치는 기능이 없음.
- 전체 수치: `vision2_tracking_summary.csv`, 로그: `logs/vision2_run2.log`, 영상: `video/vision2_validation_new_seeds.mp4`.
