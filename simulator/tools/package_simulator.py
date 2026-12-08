"""배포용 시뮬레이터 폴더 만들기: python simulator/tools/package_simulator.py [출력 폴더]
결과: ThermoFlow2_Simulator.html, Start_Simulator.bat, Start_Precision_Mode.bat, start_*.sh, README.md,
      Application/(server.py, thermoflow/, data/geometry.json, requirements.txt). 절대 경로를 쓰지 않는다."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.dirname(HERE); ROOT = os.path.dirname(SIM)
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SIM, "dist", "ThermoFlow2_Simulator_Package"))
if os.path.exists(out): shutil.rmtree(out)
app = os.path.join(out, "Application"); os.makedirs(os.path.join(app, "data"))
shutil.copy(os.path.join(SIM, "dist", "ThermoFlow2_Simulator.html"), out)
for f in ("Start_Simulator.bat", "Start_Precision_Mode.bat"):
    txt = open(os.path.join(SIM, "package", f), encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n")
    open(os.path.join(out, f), "w", encoding="utf-8", newline="").write(txt)
for f in ("start_simulator.sh", "start_precision_mode.sh", "README.md"):
    shutil.copy(os.path.join(SIM, "package", f), out)
for f in ("start_simulator.sh", "start_precision_mode.sh"): os.chmod(os.path.join(out, f), 0o755)
shutil.copy(os.path.join(SIM, "package", "requirements.txt"), app)
shutil.copy(os.path.join(SIM, "server.py"), app)
shutil.copytree(os.path.join(ROOT, "src", "thermoflow"), os.path.join(app, "thermoflow"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
shutil.copy(os.path.join(ROOT, "data", "design_inputs", "baseline_v1", "geometry.json"), os.path.join(app, "data", "geometry.json"))
# 절대 경로 검사
bad = []
for dp, _, fs in os.walk(out):
    for f in fs:
        if f.endswith((".py", ".bat", ".sh", ".md", ".json", ".txt")):
            s = open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()
            if "/home/" in s or "C:\\Users" in s: bad.append(os.path.relpath(os.path.join(dp, f), out))
print("packaged", out, "absolute-path hits:", bad)
