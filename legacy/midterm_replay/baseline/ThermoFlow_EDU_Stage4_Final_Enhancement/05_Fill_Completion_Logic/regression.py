"""Replay all 24 supply conditions and 20 prior challenges with a joint end check."""
from pathlib import Path
import csv,itertools,sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here=Path(__file__).resolve().parent
out=here.parent
root=out.parent
prior=root/"ThermoFlow_EDU_Stage4_Enhanced"
sys.path.insert(0,str(prior/"07_Integrated_Validation"))
sys.path.insert(0,str(out/"02_Vision_Improvement"))
from engine import source,flow,Monitor,QualityGate,write
from vision_v2 import Detector
scope={"__file__":__file__,"flow":flow,"QualityGate":QualityGate,"Monitor":Monitor,"Detector":Detector}
code=source.replace('engine=QualityGate(vision["EnhancedRecovery"]())',
    'engine=Detector(vision["EnhancedRecovery"](),base["registration"],"combined")\n    fallback=QualityGate(vision["EnhancedRecovery"]())')
code=code.replace('mode,det,_=engine.measure(raw,K,DIST,ts)', '''engine.context=(gap,temperature,stock<=60.05)
            if (seen_front or 0)>17.5:
                mode,det,_=fallback.measure(raw,K,DIST,ts)
            else:
                mode,det,_=engine.measure(raw,K,DIST,ts)
                if det is None and seen_front is None:
                    mode,det,_=fallback.measure(raw,K,DIST,ts)''')
code=code.replace('if terminal>=3:', 'if terminal>=8 and physical_fill is not None:')
code=code.replace('three terminal vision frames / pump off','eight quality frames and physical model / pump off')
code=code.replace('startswith("three terminal")','startswith("eight quality")')
exec(compile(code,"<joint terminal SIL>","exec"),scope)
with (prior/"02_Flow_Model_Improvement/matrix.csv").open(encoding="utf-8-sig") as f:
    old={r["id"]:r for r in csv.DictReader(f)}
with (prior/"07_Integrated_Validation/terminal_trial.csv").open(encoding="utf-8-sig") as f:
    pilot={(int(r["gap_um"]),int(r["target_C"]),int(r["q_uL_min"]),int(r["initial_uL"])):r for r in csv.DictReader(f)}
normal=[];faults=[];plot=[]
for g,t,q,s in itertools.product((100,200,300),(45,65),(1,25),(225,65)):
    r,trace,events,images=scope["run"](g,t,q,s)
    key=f"g{g}_t{t}_q{q}_stock{s}"
    completed=bool(r["vision_stop_completed"])
    assert not completed or r["fill_s"] is not None
    reason=next(x["reason"] for x in events if x["new"] in ("FAULT","COOLDOWN"))
    r.update(id=key,old_fill_s=old[key]["fill_s"],old_optical_s=old[key]["optical_fill_s"],
             pilot_optical_s=pilot.get((g,t,q,s),{}).get("optical_fill_s"),
             optical_delay_s=r["optical_fill_s"]-r["fill_s"] if completed else None,
             end_reason=reason)
    normal.append(r)
    if images:write(here/(key+"_vision.csv"),images)
    write(here/(key+"_events.csv"),events)
    if (g,t)==(200,45):
        plot.append((key,images,r))
    print(key,r["fill_s"],r["optical_fill_s"],r["final_front_mm"],reason,flush=True)
with (prior/"07_Integrated_Validation/fault_matrix.csv").open(encoding="utf-8-sig") as f:
    challenge=list(csv.DictReader(f))
for prior_result in challenge:
    name=prior_result["case"]
    r,trace,events,images=scope["run"](200,45,25,225,name)
    r.update(old_reason=prior_result["reason"],old_delay_s=prior_result["detect_delay_s"])
    assert r["reason"]==prior_result["reason"],(name,r)
    faults.append(r)
    write(out/"06_Integrated_Regression"/(name+"_trace.csv"),trace)
write(here/"matrix.csv",normal)
write(out/"06_Integrated_Regression/faults.csv",faults)
fig,ax=plt.subplots(2,2,figsize=(10,7))
for a,(key,images,r) in zip(ax.flat,plot):
    time=np.array([x["t_s"] for x in images])
    time-=time[0]
    a.plot(time,[x["truth_mm"] for x in images],label="model")
    a.plot(time,[x["detected_mm"] for x in images],".",ms=2,label="vision")
    a.axhline(20,c="k",ls="--")
    if r["optical_fill_s"] is not None:a.axvline(r["optical_fill_s"],c="r",ls=":")
    a.set(title=key,ylabel="Front [mm]",xlabel="Elapsed from first frame [s]")
    a.legend(fontsize=8)
fig.tight_layout();fig.savefig(here/"end_comparison.png",dpi=155)
print(len(normal),"normal;",len(faults),"faults;",sum(x["vision_stop_completed"] for x in normal),"joint completions")
