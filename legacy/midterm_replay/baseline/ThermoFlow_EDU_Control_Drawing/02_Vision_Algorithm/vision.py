"""ArUco rectification and CUF-front detection. Synthetic benchmark and video CLI."""
import argparse
import json
from pathlib import Path
import time

import cv2 as cv
import matplotlib.pyplot as plt
import numpy as np
from common import ROOT,csv_write

D=Path(__file__).resolve().parent
DICT=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
PARAM=cv.aruco.DetectorParameters()
PARAM.cornerRefinementMethod=cv.aruco.CORNER_REFINE_SUBPIX
DETECT=cv.aruco.ArucoDetector(DICT,PARAM)
MARK=np.float32([[53.5,53.5],[465.5,53.5],[465.5,465.5],[53.5,465.5]])
CELL=np.float32([[110,110],[410,110],[410,410],[110,410]])
K=np.array([[610.,0,320],[0,605,240],[0,0,1]])
DIST=np.array([-.15,.045,.001,-.0008,0])
L=300

def calibrate(paths,cols,rows,pitch):
    obj=np.zeros((cols*rows,3),np.float32)
    obj[:,:2]=np.mgrid[:cols,:rows].T.reshape(-1,2)*pitch
    xyz=[];uv=[];shape=None
    for path in paths:
        image=cv.imdecode(np.fromfile(path,dtype=np.uint8),cv.IMREAD_GRAYSCALE)
        if image is None:continue
        if shape is not None and shape!=image.shape[::-1]:raise ValueError("Calibration images must share resolution")
        shape=image.shape[::-1]
        ok,points=cv.findChessboardCornersSB(image,(cols,rows))
        if ok:xyz.append(obj);uv.append(points)
    if len(uv)<8:raise ValueError("At least eight detected chessboard views required")
    rms,k,dist,_,_=cv.calibrateCamera(xyz,uv,shape,None,None)
    return dict(rms_px=rms,K=k.tolist(),dist=dist.ravel().tolist(),image_size=shape,views=len(uv))

def register(raw,k,dist):
    und=cv.undistort(raw,k,dist)
    corners,ids,_=DETECT.detectMarkers(und)
    if ids is None or not {0,1,2,3}<=set(ids.ravel()):return und,None,None,None
    center={int(i):c.reshape(4,2).mean(axis=0) for c,i in zip(corners,ids.ravel())}
    points=np.float32([center[i] for i in range(4)])
    if abs(cv.contourArea(points))<500:return und,None,None,None
    H=cv.getPerspectiveTransform(points,MARK)
    view=cv.warpPerspective(und,H,(520,520))
    return und,view,H,points

def front(view,method):
    roi=view[110:410,110:410]
    src=cv.GaussianBlur(roi,(5,5),0)
    if method=="edge":
        edges=cv.Canny(src,25,60)
        score=(edges>0).sum(axis=0).astype(float)
        score[:7]=0;score[-7:]=0
        x=int(np.argmax(score))
        return (x/15,x/L) if score[x]>L*.14 else (np.nan,np.nan)
    _,mask=cv.threshold(src,0,255,cv.THRESH_BINARY_INV|cv.THRESH_OTSU)
    if method=="morph":
        mask=cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((5,5),np.uint8))
        mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((9,9),np.uint8))
        n,labels,stats,_=cv.connectedComponentsWithStats(mask)
        touching=np.unique(labels[:,0]);touching=touching[touching>0]
        if len(touching)==0:return np.nan,np.nan
        mask=(labels==touching[np.argmax(stats[touching,cv.CC_STAT_AREA])]).astype(np.uint8)*255
    col=np.flatnonzero((mask>0).mean(axis=0)>.5)
    if len(col)<3 or len(col)>L-2:return np.nan,np.nan
    # Threshold the contiguous filled run from the reservoir side to avoid distant dark specks.
    first_gap=np.flatnonzero(np.diff(col)>1)
    edge=(col[first_gap[0]] if len(first_gap) else col[-1])+1
    return edge/15,(mask>0).mean()

def stamp(image,text):
    color=cv.cvtColor(image,cv.COLOR_GRAY2BGR)
    cv.rectangle(color,(0,0),(color.shape[1],32),(24,32,43),-1)
    cv.putText(color,text,(9,22),cv.FONT_HERSHEY_SIMPLEX,.55,(250,250,250),1,cv.LINE_AA)
    return color

def save_image(path,image):
    ok, encoded=cv.imencode(".png",image)
    if not ok:raise OSError(f"PNG encoding failed: {path}")
    path.write_bytes(encoded.tobytes())

def benchmark():
    rng=np.random.default_rng(83721)
    camera=np.float32([[130,45],[510,48],[510,430],[130,430]])
    xx,yy=np.meshgrid(np.arange(640),np.arange(480))
    pixels=np.float32(np.stack((xx,yy),axis=-1)).reshape(-1,1,2)
    map_xy=cv.undistortPoints(pixels,K,DIST,P=K).reshape(480,640,2)
    names={"clean":{}, "noise":{"noise":21}, "dim":{"gain":.53}, "rotation":{"angle":19},
           "perspective":{"skew":55}, "defocus":{"blur":9}, "low_contrast":{"contrast":30},
           "occlusion":{"cover":True}, "camera_shift":{"shift":55}, "marker_occlusion":{"marker_cover":True},
           "pose_bias":{"pose_bias":True}, "combined":{"noise":14,"gain":.67,"angle":11,"skew":35,"blur":5,"contrast":62}}
    truth_board=np.float32([[180,170],[255,205],[340,280],[205,340],[370,355]])
    base=np.float32([[0,0],[519,0],[519,519],[0,519]])
    rows=[]
    for name,opts in names.items():
        saved=False
        for rep in range(15):
            board=np.full((520,520),227,np.uint8)
            for i,(x,y) in enumerate(MARK.astype(int)-22):
                board[y:y+46,x:x+46]=cv.aruco.generateImageMarker(DICT,i,46)
            frac=float(rng.uniform(.13,.87))
            end=int(110+L*frac)
            board[110:410,110:410]=169
            board[110:410,110:end]=169-opts.get("contrast",79)
            if opts.get("cover"):cv.rectangle(board,(end-13,170),(end+23,245),35,-1)
            if opts.get("marker_cover"):board[22:85,22:85]=230
            dst=camera.copy()+rng.normal(0,1.8,(4,2)).astype(np.float32)
            skew=opts.get("skew",0);dst[1]+=(-skew,skew*.5);dst[2]+=(skew*.4,-skew*.3)
            dst+=np.float32([opts.get("shift",0),0])
            if opts.get("angle"):
                rot=cv.getRotationMatrix2D((320,240),opts["angle"],.90)
                dst=cv.transform(dst.reshape(-1,1,2),rot).reshape(4,2)
            H0=cv.getPerspectiveTransform(base,dst)
            warped=cv.warpPerspective(board,H0,(640,480),borderValue=242)
            raw=cv.remap(warped,map_xy,None,cv.INTER_LINEAR,borderValue=240)
            if opts.get("blur"):raw=cv.GaussianBlur(raw,(opts["blur"],)*2,0)
            raw=np.clip(raw.astype(float)*opts.get("gain",1)+rng.normal(0,opts.get("noise",1),raw.shape),0,255).astype(np.uint8)
            # Perturb the calibrated focal lengths only in the explicit pose/parameter stress case.
            kp=K.copy()
            if opts.get("pose_bias"):kp[0,0]*=.9;kp[1,1]*=.9
            tick=time.perf_counter()
            und,view,H,det=register(raw,kp,DIST)
            reg_ms=1000*(time.perf_counter()-tick)
            reg=corner=repro=np.nan
            if H is not None:
                target=cv.perspectiveTransform(truth_board[:,None,:],H0)
                moved=cv.perspectiveTransform(target,H).reshape(-1,2)
                reg=float(np.sqrt(np.mean(np.sum((moved-truth_board)**2,axis=1)))/15)
                marker_truth=cv.perspectiveTransform(MARK[:,None,:],H0).reshape(-1,2)
                corner=float(np.sqrt(np.mean(np.sum((det-marker_truth)**2,axis=1))))
                repro=float(np.sqrt(np.mean(np.sum((cv.perspectiveTransform(MARK[:,None,:],np.linalg.inv(H)).reshape(-1,2)-marker_truth)**2,axis=1))))
            for method in ("threshold","edge","morph"):
                tic=time.perf_counter()
                x,area=front(view,method) if view is not None else (np.nan,np.nan)
                rows.append(dict(condition=name,frame=rep,method=method,truth_mm=(end-110)/15,
                                 measured_mm=x,front_error_mm=x-(end-110)/15,fill_error_pp=100*(area-(end-110)/300),
                                 registration_rmse_mm=reg,marker_rmse_px=corner,reprojection_vs_truth_px=repro,
                                 processing_ms=reg_ms+1000*(time.perf_counter()-tic),failure=int(not np.isfinite(x))))
            if not saved and name in ("clean","combined","occlusion","marker_occlusion") and (view is not None or rep==14):
                saved=True
                save_image(D/f"{name}_raw.png",stamp(raw,"SYNTHETIC TEST IMAGE | RAW"))
                save_image(D/f"{name}_undistort.png",stamp(und,"SYNTHETIC | UNDISTORTED"))
                if view is not None:
                    draw=stamp(view,"SYNTHETIC | RECTIFIED + FRONT")
                    cv.polylines(draw,[CELL.astype(int)],True,(0,180,255),2)
                    x,_=front(view,"morph")
                    if np.isfinite(x):cv.line(draw,(int(110+x*15),110),(int(110+x*15),410),(50,230,55),2)
                    save_image(D/f"{name}_detected.png",draw)
    csv_write(D/"benchmark_frames.csv",rows)
    aggregate=[]
    for name in names:
        for method in ("threshold","edge","morph"):
            q=[r for r in rows if r["condition"]==name and r["method"]==method]
            ok=[r for r in q if not r["failure"]]
            e=np.array([r["front_error_mm"] for r in ok])
            v=lambda k:float(np.mean([abs(r[k]) for r in ok])) if ok else np.nan
            aggregate.append(dict(condition=name,method=method,frames=len(q),failures=len(q)-len(ok),
                                  front_MAE_mm=np.mean(abs(e)) if len(e) else np.nan,
                                  front_RMSE_mm=np.sqrt(np.mean(e**2)) if len(e) else np.nan,
                                  fill_MAE_pp=v("fill_error_pp"),registration_mean_RMSE_mm=v("registration_rmse_mm"),
                                  marker_mean_RMSE_px=v("marker_rmse_px"),reprojection_mean_px=v("reprojection_vs_truth_px"),
                                  median_ms=np.median([r["processing_ms"] for r in q])))
    csv_write(D/"benchmark_summary.csv",aggregate)
    fig,axes=plt.subplots(2,1,figsize=(10,6),layout="constrained")
    for method in ("threshold","edge","morph"):
        series=[r for r in aggregate if r["method"]==method]
        axes[0].plot(list(names),[r["front_MAE_mm"] for r in series],"o-",label=method)
        axes[1].plot(list(names),[r["failures"]/r["frames"]*100 for r in series],"o-",label=method)
    axes[0].set(ylabel="Front MAE [mm]",title="OpenCV synthetic benchmark; failures excluded from MAE")
    axes[1].set(ylabel="Detection failure [%]");axes[0].legend()
    for ax in axes:ax.tick_params(axis="x",labelrotation=28);ax.grid(alpha=.22)
    fig.savefig(D/"benchmark_plot.png",dpi=145)
    (D/"synthetic_calibration.json").write_text(json.dumps(dict(K=K.tolist(),dist=DIST.tolist(),rectified_mm_per_pixel=1/15,image_size=[640,480],type="synthetic input truth"),indent=2))
    print(f"OpenCV {cv.__version__}; {len(names)*15} synthetic frames; {len(rows)} runs; no camera hardware")

def video(source,calibration):
    c=json.loads(Path(calibration).read_text())
    cap=cv.VideoCapture(int(source) if source.isdigit() else source)
    if not cap.isOpened():raise OSError(f"Cannot open {source}")
    fps=cap.get(cv.CAP_PROP_FPS)
    if fps<=0:fps=30
    output=cv.VideoWriter(str(D/"video_overlay.avi"),cv.VideoWriter_fourcc(*"MJPG"),fps,(520,520))
    if not output.isOpened():raise OSError("Cannot open overlay writer")
    rows=[];start=time.monotonic()
    while True:
        ok,raw=cap.read()
        if not ok:break
        if "image_size" in c and list(raw.shape[:2][::-1])!=list(c["image_size"]):
            raise ValueError("Video resolution differs from calibration")
        gray=cv.cvtColor(raw,cv.COLOR_BGR2GRAY)
        _,view,_,_=register(gray,np.array(c["K"]),np.array(c["dist"]))
        x,area=front(view,"morph") if view is not None else (np.nan,np.nan)
        elapsed=time.monotonic()-start if source.isdigit() else len(rows)/fps
        rows.append(dict(frame=len(rows),time_s=elapsed,front_mm=x,fill_fraction=area,failure=int(not np.isfinite(x))))
        img=stamp(view if view is not None else np.zeros((520,520),np.uint8),f"Front {x:.3f} mm | Fill {100*area:.2f}%")
        if np.isfinite(x):cv.line(img,(int(110+x*15),110),(int(110+x*15),410),(50,230,55),2)
        output.write(img)
    cap.release();output.release()
    if rows:csv_write(D/"video_measurements.csv",rows)

parser=argparse.ArgumentParser()
parser.add_argument("--calibrate",nargs="+");parser.add_argument("--board",nargs=3,type=float,default=[9,6,10])
parser.add_argument("--video");parser.add_argument("--calibration")
args=parser.parse_args()
if args.calibrate:
    a,b,c=args.board
    (D/"camera_calibration.json").write_text(json.dumps(calibrate(args.calibrate,int(a),int(b),c),indent=2))
elif args.video:
    if not args.calibration:parser.error("--video requires --calibration")
    video(args.video,args.calibration)
else:benchmark()
