import sys, os, json, csv, time, platform
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for fp in ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf",):
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"] = ["NanumGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 120
VAL = os.path.join(ROOT, "validation")
RES = os.path.join(VAL, "results"); FIG = os.path.join(VAL, "figures"); LOG = os.path.join(VAL, "logs")
for d in (RES, FIG, LOG): os.makedirs(d, exist_ok=True)

def write_csv(name, rows):
    path = os.path.join(RES, name)
    if not rows:
        open(path, "w").close(); return path
    keys = list(rows[0].keys())
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    return path

def write_json(name, obj):
    path = os.path.join(RES, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=float)
    return path

class Log:
    def __init__(self, name):
        self.path = os.path.join(LOG, name)
        self.f = open(self.path, "w", encoding="utf-8")
        self.t0 = time.time()
        self.p(f"# {name} | python {platform.python_version()} | {time.strftime('%Y-%m-%d %H:%M:%S')}")
    def p(self, *a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        self.f.write(f"[{time.time()-self.t0:8.2f}s] {s}\n"); self.f.flush()
