"""Conservative marker enhancement, preserving the bounded tracker and STOP output."""
import ast
from pathlib import Path
import runpy
import time
import cv2 as cv
import numpy as np
import matplotlib.pyplot as plt
from common import ROOT,csv_write

D=Path(__file__).resolve().parent
module=runpy.run_path(str(ROOT/"Revalidation/vision_recovery.py"))
Recovery=module["Recovery"]
runtime=Recovery.measure.__globals__
register0=runtime["registration"]
front=runtime["front"]
detector=runtime["detector"]
MARK=runtime["mark"]
clahe=cv.createCLAHE(clipLimit=2.0,tileGridSize=(8,8))

def enhanced(raw,k,d):
    und,view,H,points=register0(raw,k,d)
    if H is not None:return und,view,H,points
    variants=[clahe.apply(und),cv.addWeighted(und,2.,cv.GaussianBlur(und,(0,0),1.2),-1.,0.)]
    found=[]
    for variant in variants:
        corners,ids,_=detector.detectMarkers(variant)
        if ids is None or not {0,1,2,3}<=set(ids.ravel()):continue
        coords={int(i):c.reshape(4,2).mean(axis=0) for c,i in zip(corners,ids.ravel())}
        p=np.float32([coords[i] for i in range(4)])
        if cv.isContourConvex(p) and abs(cv.contourArea(p,oriented=True))>3000:found.append(p)
    # Require cross-preprocessing agreement rather than trusting one enhanced detection.
    if len(found)!=2 or np.max(np.linalg.norm(found[0]-found[1],axis=1))>1.2:
        return und,None,None,None
    p=(found[0]+found[1])*.5
    H=cv.getPerspectiveTransform(p,MARK)
    return und,cv.warpPerspective(und,H,(520,520)),H,p

class EnhancedRecovery(Recovery):
    def measure(self,raw,k,d,ts):
        # This harness runs sequentially; avoid mixing base and revised registration.
        old=runtime["registration"];runtime["registration"]=enhanced
        try:return super().measure(raw,k,d,ts)
        finally:runtime["registration"]=old

def evaluate():
    original=ROOT/"02_Vision_Algorithm/vision.py"
    src=original.read_text(encoding="utf-8")
    line='            for method in ("threshold","edge","morph"):'
    src=src.replace(line,"            probe(name,rep,raw,kp,H0,truth_board,(end-110)/15)\n"+line)
    rows=[]
    for split in ("original180","held_out180"):
        engines={}
        test=src
        if split=="held_out180":
            test=test.replace("default_rng(83721)","default_rng(114027)").replace('"blur":9','"blur":7').replace('"angle":19','"angle":23').replace('"noise":21','"noise":25').replace('"skew":55','"skew":63')
        tree=ast.parse(test)
        stop=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="parser" for t in n.targets))
        scope={"__file__":str(original)}
        exec(compile(ast.Module(body=tree.body[:stop],type_ignores=[]),str(original),"exec"),scope)
        def probe(condition,rep,raw,k,H0,truth_points,truth_x):
            pair=engines.setdefault(condition,(Recovery(),EnhancedRecovery()))
            for name,engine,reg in zip(("bounded_recovery","enhanced"),pair,(register0,enhanced)):
                t=time.perf_counter()
                mode,x,_=engine.measure(raw,k,scope["DIST"],rep*.04)
                elapsed=1000*(time.perf_counter()-t)
                err=abs(x-truth_x) if x is not None else ""
                rmse=""
                if mode=="MARKERS":
                    H=reg(raw,k,scope["DIST"])[2]
                    camera=cv.perspectiveTransform(truth_points[:,None,:],H0)
                    mapped=cv.perspectiveTransform(camera,H).reshape(-1,2)
                    rmse=float(np.sqrt(np.mean(np.sum((mapped-truth_points)**2,axis=1)))/15)
                rows.append(dict(split=split,condition=condition,frame=rep,method=name,state=mode,
                                 abs_front_error_mm=err,direct_registration_rmse_mm=rmse,ms=elapsed,
                                 wrong_output=bool(err!="" and err>.2)))
        scratch=D/split;scratch.mkdir(exist_ok=True)
        scope.update(D=scratch,probe=probe);scope["benchmark"]()
    csv_write(D/"vision_frames.csv",rows)
    summary=[]
    for split in ("original180","held_out180"):
        conditions=sorted({r["condition"] for r in rows})
        for c in ("all",*conditions):
            for name in ("bounded_recovery","enhanced"):
                rr=[r for r in rows if r["split"]==split and r["method"]==name and (c=="all" or r["condition"]==c)]
                ok=[r for r in rr if r["state"]!="STOP"]
                mean=lambda key:float(np.mean(v)) if (v:=[r[key] for r in ok if r[key]!=""]) else ""
                summary.append(dict(split=split,condition=c,method=name,frames=len(rr),valid=len(ok),
                                    wrong=sum(r["wrong_output"] for r in rr),stopped=len(rr)-len(ok),
                                    mae_mm=mean("abs_front_error_mm"),direct_rmse_mm=mean("direct_registration_rmse_mm"),
                                    median_ms=float(np.median([r["ms"] for r in rr]))))
    assert next(r["valid"] for r in summary if r["split"]=="original180" and r["condition"]=="all" and r["method"]=="bounded_recovery")==149
    csv_write(D/"vision_summary.csv",summary)
    fig,axs=plt.subplots(2,1,figsize=(10,6))
    for ax,split in zip(axs,("original180","held_out180")):
        for i,name in enumerate(("bounded_recovery","enhanced")):
            rr=[r for r in summary if r["split"]==split and r["condition"]!="all" and r["method"]==name]
            x=np.arange(len(rr));ax.bar(x+(i-.5)*.34,[r["valid"] for r in rr],.34,label=name)
        ax.set(ylabel="Valid out of 15",title=split);ax.set_xticks(x,[r["condition"] for r in rr],rotation=25,ha="right");ax.legend(fontsize=7)
    fig.tight_layout();fig.savefig(D/"vision_comparison.png",dpi=155)
    print([r for r in summary if r["condition"]=="all"])

if __name__=="__main__":
    evaluate()
    # Replay the previous 27 fault assertions with revised registration.
    fault=module["benchmark"]
    workspace=D/"Fault_Replay";workspace.mkdir(exist_ok=True)
    fault.__globals__.update(D=workspace,registration=enhanced)
    fault()
