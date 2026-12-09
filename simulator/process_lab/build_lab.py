"""공정 조건 실습실 단일 HTML 빌드.
physics.js + engine.js 를 import/export 없이 이어 붙여 페이지와 Web Worker 에 같이 넣는다.
출력: simulator/dist/ThermoFlow2_ProcessLab.html, docs/process-lab/index.html (GitHub Pages)"""
import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.dirname(HERE); ROOT = os.path.dirname(SIM)
def strip(src):
    src = re.sub(r"^import .*?;\s*$", "", src, flags=re.M)
    return re.sub(r"^export ", "", src, flags=re.M)
engine = strip(open(os.path.join(SIM, "src", "physics.js"), encoding="utf-8").read()) + "\n" + strip(open(os.path.join(HERE, "engine.js"), encoding="utf-8").read())
worker = open(os.path.join(HERE, "worker.js"), encoding="utf-8").read()
par_path = os.path.join(ROOT, "validation", "results", "process_lab_parity.json")
parity = json.load(open(par_path, encoding="utf-8")) if os.path.exists(par_path) else []
html = open(os.path.join(HERE, "lab.html"), encoding="utf-8").read()
assert "</script" not in engine + worker
html = html.replace("/*ENGINE*/", engine).replace("/*WORKER*/", worker).replace("/*PARITY*/", json.dumps(parity, ensure_ascii=False, separators=(",", ":")))
for out in (os.path.join(SIM, "dist", "ThermoFlow2_ProcessLab.html"), os.path.join(ROOT, "docs", "process-lab", "index.html")):
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w", encoding="utf-8").write(html); print(out, len(html))
