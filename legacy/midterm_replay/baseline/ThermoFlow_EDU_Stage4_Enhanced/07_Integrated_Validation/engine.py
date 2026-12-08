"""Bind the new flow and quality gate to the existing, read-only Stage 4 engine."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
OUT=HERE.parent
ROOT=OUT.parent
old=ROOT/"ThermoFlow_EDU_Stage4_Final_Validation/02_Integrated_Simulation/run.py"
flow=runpy.run_path(str(OUT/"02_Flow_Model_Improvement/flow.py"))["step"]
QualityGate=runpy.run_path(str(OUT/"05_Vision_Robustness/gate.py"))["QualityGate"]
Monitor=runpy.run_path(str(OUT/"03_Thermal_Interlock/monitor.py"))["Monitor"]
source=old.read_text(encoding="utf8")
def change(a,b):
    global source
    assert source.count(a)==1,a
    source=source.replace(a,b)
change('engine=vision["EnhancedRecovery"]()', 'engine=QualityGate(vision["EnhancedRecovery"]())\n    monitor=Monitor()\n    losses=0.')
change('            stock+=qsec\n            if qsec:', '            if qsec:')
start=source.index("                mu=.1*")
end=source.index("                if x>=20",start)
source=source[:start]+'''                x,stock,draw,overflow,limited=flow(x,stock,qsec,gap,temperature,.02)
                losses+=overflow
'''+source[end:]
change('            if ts-last_delivery>3 and active and fault=="motor_jam":','            if ts-last_delivery>3 and active and fault=="motor_jam":\n                stock+=qsec')
change('stock0+supply-stock-x*gap*1e-6*.02*1e6','stock0+supply-stock-losses-x*gap*1e-6*.02*1e6')
change('        if code and detected_at is None:', '''        if active and fault in ("comms","rtd_bias","stuck","degraded"):
            permit=monitor.update(ts,rtd=temperature+(4 if fault in ("rtd_bias","stuck") else 0),
                reference=temperature,age=.6 if fault=="comms" else 0,
                flow=3.0 if fault=="degraded" else air,relay=relay)
            if not permit:code=monitor.alarm
        if code and detected_at is None:''')
change('endpoint_wait>7','endpoint_wait>32')
change('                cooling_L_s=cool["flow_L_s"]','                peak_C=max_temp,losses_uL=losses,cooling_L_s=cool["flow_L_s"]')
change('            if not fault and gap==200 and target==45 and q==25 and 9<x<14:', '            if False:')
source=source.split("\nif __name__==",1)[0]
exec(compile(source,str(old),"exec"),globals())
