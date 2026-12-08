"""간극 변화 부호 차이 분석: 설계 입력 기준 모델(접합 스페이서)은 65 °C 에서 간극이 줄고(−0.65 µm, g300),
접촉 모델은 늘어난다(+0.47 µm, g200). 같은 ccx 모델에서 열팽창 계수를 하나씩 바꿔 두 효과를 분리한다.
  (1) 스페이서 두께 방향 자유 팽창: +α_PET·ΔT·g  (접촉·접합 공통)
  (2) 접합면 전단으로 생기는 적층 굽힘·면내 구속: 접합에서만 생김 (PET 면내 팽창이 유리·쿼츠에 묶여 판이 휘고, ROI 중앙이 내려앉음)
축소 모델 결과이며 전문 FEA 검증이 아니다."""
import os, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import contact_fea as cf
BASE = dict(cf.MAT)
cases = [("접촉 (기준)", "contact", {}), ("접합 (기준)", "bonded", {}),
         ("접합, PET α=유리 α (스페이서 과팽창 제거)", "bonded", dict(PET=(3000.0, 0.38, 3.3e-6))),
         ("접합, 쿼츠 α=유리 α (판 사이 α 차이 제거)", "bonded", dict(QUARTZ=(72000.0, 0.17, 3.3e-6))),
         ("접합, PET ν=0 (푸아송 두께 증가 제거)", "bonded", dict(PET=(3000.0, 0.0, 60e-6))),
         ("접촉, PET α=유리 α", "contact", dict(PET=(3000.0, 0.38, 3.3e-6)))]
rows = []
for g in (0.2, 0.3):
    for lab, mode, over in cases:
        cf.MAT.clear(); cf.MAT.update(BASE); cf.MAT.update(over)
        r = cf.run(g, 0.667, 65, mode, (3, 2, 4))
        free = cf.MAT["PET"][2] * 40 * g * 1000
        rows.append(dict(gap_um=int(g * 1000), case=lab, mode=mode, dgap_center_um=r["dgap_center_um"], dgap_roi_mean_um=r["dgap_roi_mean_um"],
                         free_spacer_growth_um=round(free, 4)))
        print(rows[-1], flush=True)
with open(os.path.join(ROOT, "validation", "results", "fea_gap_sign_decomposition.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
