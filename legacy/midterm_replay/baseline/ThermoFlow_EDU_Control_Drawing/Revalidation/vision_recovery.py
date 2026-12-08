"""Bounded registration recovery; preserves the original detector and trial generator."""
import ast
import argparse
import json
from pathlib import Path

import cv2 as cv
import matplotlib.pyplot as plt
import numpy as np
from common import ROOT,csv_read,csv_write

D=Path(__file__).resolve().parent
source=ROOT/"02_Vision_Algorithm/vision.py"
code=source.read_text(encoding="utf-8")
anchor='            for method in ("threshold","edge","morph"):'
assert code.count(anchor)==1
code=code.replace(anchor,"            observe(name,rep,raw,kp,und,view,det,(end-110)/15)\n"+anchor)
tree=ast.parse(code)
stop=next(i for i,n in enumerate(tree.body) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="parser" for x in n.targets))
scope={"__file__":str(source)}
exec(compile(ast.Module(body=tree.body[:stop],type_ignores=[]),str(source),"exec"),scope)
K,dist,mark=scope["K"],scope["DIST"],scope["MARK"]
registration,front=scope["register"],scope["front"]
detector=scope["DETECT"]

class Recovery:
    """Calibration is reacquired from four markers or briefly propagated from a trusted frame."""
    def __init__(self,max_frames=3,max_seconds=.20):
        self.max_frames=max_frames;self.max_seconds=max_seconds
        self.last=None;self.lost=0;self.signature=None

    def measure(self,raw,k,d,ts):
        signature=(raw.shape,k.tobytes(),d.tobytes())
        if self.signature!=signature:
            self.last=None;self.lost=0;self.signature=signature
        und,view,H,markers=registration(raw,k,d)
        mode="MARKERS"
        if H is not None:
            self.last=(und,H,markers,ts);self.lost=0
        else:
            mode="STOP";self.lost+=1
            if self.last and self.lost<=self.max_frames:
                ref,h0,corners,t0=self.last
                if 0<=ts-t0<=self.max_seconds:
                    # Candidate features are confined to marker neighborhoods, outside the liquid ROI.
                    mask=np.zeros_like(ref)
                    for x,y in corners:cv.circle(mask,(round(x),round(y)),23,255,-1)
                    pts=cv.goodFeaturesToTrack(ref,100,.05,4,mask=mask)
                    if pts is not None and len(pts)>=12:
                        forward,st,_=cv.calcOpticalFlowPyrLK(ref,und,pts,None)
                        back,rev,_=cv.calcOpticalFlowPyrLK(und,ref,forward,None) if forward is not None else (None,None,None)
                        if back is not None:
                            p=pts.reshape(-1,2);q=forward.reshape(-1,2)
                            good=(st.ravel()>0)&(rev.ravel()>0)&(np.linalg.norm(back.reshape(-1,2)-p,axis=1)<.7)
                            p,q=p[good],q[good]
                            if len(p)>=12:
                                warp,inliers=cv.findHomography(p,q,cv.RANSAC,1.0)
                                if warp is not None and inliers is not None:
                                    use=inliers.ravel().astype(bool);p=p[use];q=q[use]
                                    areas=len({int(np.argmin(np.linalg.norm(corners-xy,axis=1))) for xy in p})
                                    predicted=cv.perspectiveTransform(corners[:,None,:],warp).reshape(4,2)
                                    _,new_ids,_=detector.detectMarkers(und)
                                    visible=0 if new_ids is None else len(set(new_ids.ravel())&{0,1,2,3})
                                    if (len(p)>=12 and areas>=3 and visible>=3 and
                                        np.max(np.linalg.norm(predicted-corners,axis=1))<16):
                                        H=h0@np.linalg.inv(warp)
                                        view=cv.warpPerspective(und,H,(520,520));mode="TRACK"
            if mode=="STOP" and (self.last is None or self.lost>self.max_frames or ts-self.last[3]>self.max_seconds):
                self.last=None
        x,area=front(view,"morph") if view is not None else (np.nan,np.nan)
        if not np.isfinite(x):
            mode="STOP"
            return mode,None,None
        return mode,float(x),float(area)

def video_replay(frames,k,d,period=.04):
    """Yield (state, front_mm, area_fraction), including explicit missing measurements."""
    track=Recovery()
    for i,raw in enumerate(frames):
        yield track.measure(raw,k,d,i*period)

def benchmark():
    original=ROOT/"02_Vision_Algorithm/benchmark_frames.csv"
    baseline={(r["condition"],int(r["frame"])):r for r in csv_read(original) if r["method"]=="morph"}
    diagnostics=[];output=[];states={};seed=[]
    def observe(name,rep,raw,kp,und,view,markers,truth):
        if name=="clean" and view is not None and not seed:
            seed.append((raw.copy(),truth,markers.copy()))
        _,ids,_=detector.detectMarkers(und)
        visible=len(set(ids.ravel())&{0,1,2,3}) if ids is not None else 0
        status="missing_marker" if visible<4 else "homography_rejected" if view is None else "front_rejected" if not np.isfinite(front(view,"morph")[0]) else "valid"
        old=baseline[name,rep]
        assert (status!="valid")==bool(int(old["failure"]))
        engine=states.setdefault(name,Recovery())
        mode,x,_=engine.measure(raw,kp,dist,rep*.04)
        err=abs(x-truth) if x is not None else ""
        diagnostics.append(dict(condition=name,frame=rep,markers=visible,original=status,
                                laplacian_var=float(cv.Laplacian(und,cv.CV_64F).var()),new_state=mode,
                                new_front_mm=x,new_abs_error_mm=err))
    # Original source code writes its replay only to a separate evidence directory.
    scratch=D/"vision_replay_original";scratch.mkdir(exist_ok=True)
    scope.update(D=scratch,observe=observe);scope["benchmark"]()
    csv_write(D/"vision_frame_diagnostics.csv",diagnostics)
    for cond in sorted(states):
        rows=[r for r in diagnostics if r["condition"]==cond]
        issued=[r for r in rows if r["new_state"]!="STOP"]
        output.append(dict(condition=cond,frames=len(rows),old_success=sum(r["original"]=="valid" for r in rows),
                           missing_marker=sum(r["original"]=="missing_marker" for r in rows),
                           rejected_geometry=sum(r["original"]=="homography_rejected" for r in rows),
                           rejected_front=sum(r["original"]=="front_rejected" for r in rows),
                           new_success=len(issued),new_track=sum(r["new_state"]=="TRACK" for r in rows),
                           new_stop=len(rows)-len(issued),new_abs_error_MAE_mm=np.mean([r["new_abs_error_mm"] for r in issued]) if issued else ""))
    csv_write(D/"vision_conditions.csv",output)
    raw,truth,markers=seed[0]
    # Find each raw marker center by redistorting the already validated undistorted coordinates.
    xyz=np.column_stack(((markers[:,0]-K[0,2])/K[0,0],(markers[:,1]-K[1,2])/K[1,1],np.ones(4)))
    centers=cv.projectPoints(xyz,np.zeros(3),np.zeros(3),K,dist)[0].reshape(4,2).astype(int)
    rows=[]
    for case,modes in {
        "brief_cover":["good","cover","cover","good"],
        "brief_cover_with_motion":["good","cover","cover","good"],
        "prolonged_cover":["good"]+["cover"]*6+["good"],
        "startup_missing":["cover","good"],
        "total_loss":["good","black","good"],
        "stale_timestamp":["good","cover","good"],
        "calibration_change":["good","cover","good"],
    }.items():
        engine=Recovery()
        for i,condition in enumerate(modes):
            image=raw.copy()
            if condition=="cover":
                x,y=centers[0];image[y-29:y+30,x-29:x+30]=225
            if condition=="black":image[:]=225
            if case=="brief_cover_with_motion":
                image=cv.warpAffine(image,np.float32([[1,0,i*1.5],[0,1,-i]]),
                                    (image.shape[1],image.shape[0]),borderValue=240)
            k=K.copy()
            if case=="calibration_change" and i==1:k[0,0]*=1.05
            ts=i*.04 if case!="stale_timestamp" or i==0 else .4+i*.04
            _,v,_,_=registration(image,k,dist)
            before,_=front(v,"morph") if v is not None else (np.nan,np.nan)
            mode,x,_=engine.measure(image,k,dist,ts)
            expected="MARKERS" if condition=="good" else ("TRACK" if case in ("brief_cover","brief_cover_with_motion","prolonged_cover") and i<=3 else "STOP")
            passed=mode==expected and (x is None if expected=="STOP" else abs(x-truth)<=.2)
            rows.append(dict(case=case,frame=i,condition=condition,timestamp_s=ts,before_valid=np.isfinite(before),
                             after_state=mode,expected=expected,front_mm=x,error_mm=abs(x-truth) if x is not None else "",passed=passed))
    csv_write(D/"vision_fault_injection.csv",rows)
    fig,ax=plt.subplots(figsize=(10,4))
    xs=np.arange(len(output));ax.bar(xs-.18,[r["old_success"]/15*100 for r in output],.36,label="Original")
    ax.bar(xs+.18,[r["new_success"]/15*100 for r in output],.36,label="Recovery")
    ax.set(ylabel="Valid front output [%]",title="Synthetic replay, original 180 frames");ax.set_xticks(xs,[r["condition"] for r in output],rotation=32,ha="right")
    ax.legend();fig.tight_layout();fig.savefig(D/"vision_comparison.png",dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4))
    categories=list(dict.fromkeys(r["case"] for r in rows))
    before=[sum(r["before_valid"] for r in rows if r["case"]==c) for c in categories]
    after=[sum(r["after_state"]!="STOP" for r in rows if r["case"]==c) for c in categories]
    xx=np.arange(len(categories));ax.bar(xx-.18,before,.36,label="Original");ax.bar(xx+.18,after,.36,label="Recovery")
    ax.set(ylabel="Frames with valid output",title="Ordered fault scenarios; explicit STOP at expiry")
    ax.set_xticks(xx,[x.replace("_"," ") for x in categories],rotation=23,ha="right");ax.legend()
    fig.tight_layout();fig.savefig(D/"vision_fault_comparison.png",dpi=160);plt.close(fig)
    assert all(r["passed"] for r in rows),[r for r in rows if not r["passed"]]
    print(f"Original 180 frames: {sum(r['old_success'] for r in output)} valid; new {sum(r['new_success'] for r in output)} valid. Fault scenarios: {len(rows)}/{len(rows)} assertions.")

def camera_input(source,calibration):
    params=json.loads(Path(calibration).read_text(encoding="utf-8-sig"))
    k=np.asarray(params["K"],dtype=float); d=np.asarray(params["dist"],dtype=float)
    cap=cv.VideoCapture(int(source) if source.isdigit() else source)
    if not cap.isOpened():raise OSError(f"Unable to open {source}")
    fps=cap.get(cv.CAP_PROP_FPS)
    if not np.isfinite(fps) or fps<=0:raise ValueError("A valid video FPS is required")
    import time
    start=time.monotonic(); engine=Recovery();rows=[]
    try:
        while True:
            ok,img=cap.read()
            if not ok:break
            if list(img.shape[:2][::-1])!=list(params["image_size"]):
                raise ValueError("Calibration resolution mismatch")
            ts=time.monotonic()-start if source.isdigit() else len(rows)/fps
            mode,x,area=engine.measure(cv.cvtColor(img,cv.COLOR_BGR2GRAY),k,d,ts)
            rows.append(dict(frame=len(rows),time_s=ts,state=mode,front_mm=x,fill_fraction=area))
    finally:
        cap.release()
    if rows:csv_write(D/"video_recovery_measurements.csv",rows)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--video");p.add_argument("--calibration")
    args=p.parse_args()
    if args.video:
        if not args.calibration:p.error("--video requires --calibration")
        camera_input(args.video,args.calibration)
    else:benchmark()
