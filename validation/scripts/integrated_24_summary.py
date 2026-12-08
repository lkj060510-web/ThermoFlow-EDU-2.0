"""PR #23 리뷰 1번 반영: 모드마다 완료 조건 집합이 달라 평균 충전시간을 바로 비교할 수 없으므로,
네 모드가 모두 완료한 공통 조건만으로 평균을 다시 낸다 (재계산만, 시뮬레이션 재실행 없음)."""
from common import *
import pandas as pd
d = pd.read_csv(os.path.join(ROOT, "validation", "results", "integrated_24.csv"))
d["done"] = d["done"].astype(str) == "True"
common = set.intersection(*[set(g[g.done].case) for _, g in d.groupby("mode")])
rows = []
for m, g in d.groupby("mode", sort=False):
    c = g[g.case.isin(common)]
    rows.append(dict(mode=m, completed=f"{int(g.done.sum())}/24", n_common=len(common),
                     mean_fill_common_s=round(c.t_fill_s.mean(), 2), mean_cycle_common_s=round((c.t_preheat_s + c.t_fill_s).mean(), 1),
                     mean_void_common_pct=round(c.void_pct.mean(), 2) if c.void_pct.notna().any() else None))
    print(rows[-1])
write_csv("integrated_24_summary_common.csv", rows)
