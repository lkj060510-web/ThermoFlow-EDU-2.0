"""ThermoFlow Stage 4 software-in-the-loop. No hardware outputs."""
import ast
import csv
import json
import math
from pathlib import Path
import runpy
import sys
import time
import cv2 as cv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
OUT=HERE.parent
ROOT=OUT.parent
CONTROL=ROOT/"ThermoFlow_EDU_Control_Drawing"
sys.path.insert(0,str(CONTROL))
cv.setNumThreads(1)
vision=runpy.run_path(str(CONTROL/"Final_Design_Validation/vision.py"))
base=vision["runtime"]
K,DIST,MARK=base["K"],base["dist"],base["mark"]
motion_source=CONTROL/"04_Control_Simulation/control.py"
tree=ast.parse(motion_source.read_text(encoding="utf8"))
scope={"math":math,"np":np}
node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Motion")
exec(compile(ast.Module(body=[node],type_ignores=[]),str(motion_source),"exec"),scope)
Motion=scope["Motion"]
fit=json.loads((motion_source.parent/"plant_fit.json").read_text())
gain=np.array(fit["gain_C_per_W"])
decay=np.exp(-1/np.array(fit["time_constants_s"]))
coolpath=ROOT/"ThermoFlow_EDU_MC4_Thermal_Resolution/Verification/thermal.py"
cooling={"__file__":str(coolpath)}
exec(compile(coolpath.read_text(encoding="utf8").split("\nrows=[]")[0],str(coolpath),"exec"),cooling)
cool=cooling["solve"](25,4,17,"loaded",.15)
dictionary=cv.aruco.getPredefinedDictionary(cv.aruco.DICT_4X4_50)
board=np.full((520,520),227,np.uint8)
for i,(x,y) in enumerate(MARK.astype(int)-22):
    board[y:y+46,x:x+46]=cv.aruco.generateImageMarker(dictionary,i,46)
perspective=cv.getPerspectiveTransform(np.float32([[0,0],[519,0],[519,519],[0,519]]),
                                      np.float32([[130,45],[510,48],[510,430],[130,430]]))
xx,yy=np.meshgrid(np.arange(640),np.arange(480))
remap=cv.undistortPoints(np.float32(np.stack((xx,yy),axis=-1)).reshape(-1,1,2),K,DIST,P=K).reshape(480,640,2)

def frame(x, fault=""):
    b=board.copy()
    b[110:410,110:410]=169
    b[110:410,110:110+min(300,round(x*15))]=90
    if fault=="marker_cover":
        for p,q in MARK.astype(int):b[q-25:q+26,p-25:p+26]=227
    raw=cv.remap(cv.warpPerspective(b,perspective,(640,480),borderValue=242),remap,None,cv.INTER_LINEAR)
    if fault=="blur":raw=cv.GaussianBlur(raw,(27,27),0)
    if fault=="dim":raw=(raw*.55).astype(np.uint8)
    return raw

def write(path,rows):
    with path.open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def run(gap,target,q,stock0,fault="",supply_limit_s=1200):
    engine=vision["EnhancedRecovery"]()
    raw_dry=frame(0)
    assert base["registration"](raw_dry,K,DIST)[2] is not None
    m=Motion(.01)
    m.stiffness=600
    m.fk=m.fs-.5
    temperature=25.
    x=0.
    stock=stock0
    supply=0.
    s=np.zeros(2)
    integral=0.
    first_temp=None
    settled=None
    max_temp=25.
    stable=0
    logs=[]
    trace=[]
    optical=[]
    qsec=0.
    last_delivery=0.
    seen_front=None
    terminal=0
    vision_fail=0
    endpoint_wait=0
    state="POWER"
    ts=0.
    since=0.
    dispense=None
    physical_fill=None
    optical_fill=None
    fault_at=None
    detected_at=None
    stop_reason=""
    last_view=""
    prime_first=None
    previous_reset=False
    heater=0.
    drive_history=[]
    def set_state(value,reason):
        nonlocal state,since
        logs.append(dict(time_s=ts,old=state,new=value,reason=reason))
        state,since=value,ts
    set_state("SELF_TEST","power on / commands zero")
    for i in range(270001):
        ts=round(i*.02,2)
        age=round(ts-since,2)
        if state=="SELF_TEST" and age>=2:set_state("CELL_SETUP","simulated interlocks clear")
        if state=="CELL_SETUP" and age>=2:set_state("CAMERA_CAL","nominal gap confirmed")
        if state=="CAMERA_CAL" and age>=2:set_state("COOLING_PROOF","four markers detected")
        if state=="COOLING_PROOF" and age>=2:set_state("PREHEAT","MC4 nominal airflow available")
        if fault and fault_at is None:
            if (fault=="prime_delay" and state=="PRIME") or (state=="DISPENSE" and age>=.60):
                fault_at=ts
        active=fault_at is not None and ts-fault_at<5
        air=cool["flow_L_s"]
        relay=cool["Pilz_C"]
        if active and fault=="fan_stop":air=0.
        if active and fault=="filter_block":air=1.2
        if active and fault=="relay_hot":relay=51.
        code=""
        if active:
            code={"estop":"E_STOP","held_reset":"E_STOP","flow_open":"FLOW_SENSOR_OPEN",
                  "flow_short":"FLOW_SENSOR_SHORT","rtd_open":"RTD_OPEN","rtd_range":"RTD_RANGE",
                  "heater_stuck":"OUTPUT_MISMATCH","reboot":"WATCHDOG_RESET",
                  "power_loss":"SUPPLY_LOSS"}.get(fault,"")
            if air<3.5:code="COOLING_FLOW_LOW"
            if relay>=50:code="RELAY_TEMP_HIGH"
        if code and detected_at is None:
            detected_at=ts
            stop_reason=code
            set_state("FAULT",code)
        if state=="FAULT" and detected_at is not None and ts-detected_at>=8:
            set_state("RESET_WAIT","recovered inputs / held reset denied")
        reset_elapsed=round(ts-detected_at,2) if detected_at is not None else -1
        held=fault=="held_reset" and 1<=reset_elapsed<9
        reset_level=held or 10<=reset_elapsed<10.2
        if state=="RESET_WAIT" and not active and reset_level and not previous_reset:
            set_state("SAVE","fresh reset edge acknowledged / cycle aborted")
        previous_reset=reset_level
        if i%50==0:
            temperature=25+fit["steady_aux_offset_C"]*(1-np.exp(-ts/800))+sum(s)
            error=target-temperature
            heater=0.
            if state in ("PREHEAT","SOAK","PRIME","DISPENSE"):
                trial=integral+.018*error
                candidate=2.2*error+trial
                if 0<=candidate<=30 or (candidate>30 and error<0) or (candidate<0 and error>0):integral=trial
                heater=float(np.clip(2.2*error+integral,0,30))
                if temperature>=target-.5 and first_temp is None:first_temp=ts
                max_temp=max(max_temp,temperature)
                stable=stable+1 if abs(error)<=.5 else 0
                if state=="PREHEAT" and stable>=1:set_state("SOAK","entered +/-0.5 C band")
                if state=="SOAK" and stable==0:set_state("PREHEAT","left target band")
                if state=="SOAK" and stable>=20:
                    settled=ts
                    set_state("PRIME","20 consecutive in-band samples")
            s=decay*s+(1-decay)*gain*heater
        if state in ("FAULT","RESET_WAIT","SAVE","COOLDOWN"):heater=0.
        qsec=0.
        if state=="PRIME":
            _,qsec=m.tick(max(q,25),.02,not (active and fault=="prime_delay"))
            if qsec:
                prime_first=ts-since
                supply+=qsec
                stock+=qsec
                dispense=ts
                last_delivery=ts
                set_state("DISPENSE","first modeled delivery / wetting gate opened")
            elif ts-since>=4:
                detected_at=ts
                stop_reason="PRIME_TIMEOUT"
                set_state("FAULT",stop_reason)
        elif state=="DISPENSE":
            _,qsec=m.tick(q,.02,not (active and fault=="motor_jam"))
            supply+=qsec
            stock+=qsec
            if qsec:last_delivery=ts
            if ts-last_delivery>3 and active and fault=="motor_jam":
                detected_at=ts
                stop_reason="FEED_TIMEOUT"
                set_state("FAULT",stop_reason)
            else:
                mu=.1*math.exp(24000/8.314*(1/(temperature+273.15)-1/298.15))
                h=gap*1e-6
                scale=h*.02*1e6
                ideal=min(20,1000*math.sqrt((x/1000)**2+h*.03*math.cos(math.pi/6)*.02/(3*mu)))
                transfer=min((ideal-x)*scale,max(0,stock-60))
                x+=transfer/scale
                stock-=transfer
                if x>=20-1e-8 and physical_fill is None:physical_fill=ts-dispense
            assert abs(stock0+supply-stock-x*gap*1e-6*.02*1e6)<1e-7
        if state=="DISPENSE" and i%10==0:
            mode_input=fault if active and fault in ("blur","marker_cover") else ""
            if fault=="dim" and active:mode_input="dim"
            raw=frame(x,mode_input)
            start=time.perf_counter()
            mode,det,_=engine.measure(raw,K,DIST,ts)
            measured_ms=(time.perf_counter()-start)*1000
            _,view,H,_=base["registration"](raw,K,DIST)
            # Original detector rejects fully filled and empty ROIs. Require valid markers,
            # prior approaching front and sustained dark coverage for completion.
            quality=float(cv.Laplacian(raw,cv.CV_64F).var())
            if det is not None:
                seen_front=max(seen_front or 0.,det)
            full=(view is not None and quality>=8 and seen_front is not None and seen_front>=18
                  and float((view[115:405,112:409]<.62*np.median(view[95:105,120:400])).mean())>.998)
            terminal=terminal+1 if full else 0
            endpoint_wait=endpoint_wait+1 if mode=="STOP" and not full and H is not None and quality>=8 and (seen_front or 0)>=19.5 else 0
            invalid=mode=="STOP" and not full and (H is None or quality<8 or
                    (seen_front is not None and (seen_front<19.5 or endpoint_wait>7)))
            vision_fail=vision_fail+1 if invalid else 0
            optical.append(dict(t_s=ts,truth_mm=x,detected_mm=det,mode=mode,terminal=full,
                                blur_score=quality,processing_ms=measured_ms))
            last_view=mode
            if not fault and gap==200 and target==45 and q==25 and 9<x<14:
                cv.imencode(".png",raw)[1].tofile(str(OUT/"06_Vision_Integration/stream_frame.png"))
            if terminal>=3:
                optical_fill=ts-dispense
                set_state("COOLDOWN","three terminal vision frames / pump off")
            elif vision_fail>=3:
                detected_at=ts
                stop_reason="VISION_INVALID"
                set_state("FAULT",stop_reason)
            elif ts-dispense>=supply_limit_s:
                set_state("COOLDOWN","supply-limited time bound / incomplete")
        if state=="COOLDOWN" and temperature<=35:set_state("SAVE","temperature <=35 C")
        if i%10==0 or qsec or state=="SAVE":
            trace.append(dict(t_s=ts,state=state,target_C=target,temperature_C=temperature,
                              set_flow_uL_min=q,instant_delivery_uL_min=qsec*60/.02,
                              cumulative_uL=supply,front_mm=x,reservoir_uL=stock,
                              heater_W=heater if state in ("PREHEAT","SOAK","PRIME","DISPENSE") else 0,
                              pump_enable=state in ("PRIME","DISPENSE"),cool_flow_L_s=air,
                              relay_C=relay,vision_state=last_view,alarm=stop_reason,reset_level=reset_level))
        if state=="DISPENSE" and i%50==0:drive_history.append(supply)
        if state=="SAVE":break
    assert state=="SAVE",(gap,target,q,fault,state,ts)
    if fault and fault!="dim":
        assert fault_at is not None and detected_at>=fault_at and any(l["new"]=="RESET_WAIT" for l in logs),(fault,logs)
        assert not any(t["pump_enable"] or t["heater_W"] for t in trace if t["t_s"]>=detected_at)
        assert ts>=detected_at+9.99
    finite=[abs(o["truth_mm"]-o["detected_mm"]) for o in optical if o["detected_mm"] is not None]
    w60=max((abs((b-a)/q-1)*100 for a,b in zip(drive_history,drive_history[60:])),default=None)
    return dict(gap_um=gap,target_C=target,q_uL_min=q,initial_uL=stock0,case=fault or "normal",
                reaches_band_s=first_temp,settled_s=settled,overshoot_C=max(0,max_temp-target),
                prime_s=prime_first,fill_s=physical_fill,optical_fill_s=optical_fill,final_front_mm=x,
                max_60s_error_pct=w60,delivered_uL=supply,vision_valid=len(finite),
                vision_frames=len(optical),vision_max_error_mm=max(finite,default=None),
                vision_median_ms=float(np.median([o["processing_ms"] for o in optical])) if optical else None,
                vision_stop_completed=any(l["reason"].startswith("three terminal") for l in logs),
                cooling_L_s=cool["flow_L_s"],relay_C=cool["Pilz_C"],fault_time_s=fault_at,
                detected_time_s=detected_at,detect_delay_s=round(detected_at-fault_at,2) if detected_at is not None and fault_at is not None else None,
                reason=stop_reason,save_s=ts),trace,logs,optical

def main():
    plans=[(g,t,q,225,"") for g in (100,200,300) for t in (45,65) for q in (1,25)]
    plans += [(200,45,q,65,"") for q in (1,25)]
    plans += [(200,45,25,225,f) for f in ("estop","held_reset","fan_stop","filter_block","flow_open","flow_short",
              "relay_hot","rtd_open","rtd_range","heater_stuck","motor_jam","prime_delay","blur","marker_cover","reboot","power_loss","dim")]
    all_normal=[]
    all_faults=[]
    series={}
    for g,t,q,stock,f in plans:
        result,trace,events,frames=run(g,t,q,stock,f)
        key=f"g{g}_t{t}_q{q}_stock{stock}"+(f"_{f}" if f else "")
        folder=OUT/("04_Fault_Injection" if f else "03_Normal_Operation")
        result["id"]=key
        (all_faults if f else all_normal).append(result)
        write(folder/f"{key}_trace.csv",trace)
        write(folder/f"{key}_events.csv",events)
        if frames:write(folder/f"{key}_vision.csv",frames)
        if (g,t,q,stock,f) in [(200,45,25,225,""),(200,45,25,65,""),(200,45,1,65,""),(200,45,25,225,"fan_stop")]:
            series[key]=dict(summary=result,trace=trace[::5],events=events,
                             closeup=[r for r in trace if r["state"] in ("DISPENSE","FAULT")][:1200])
        print(key,result["fill_s"],result["reason"],result["vision_stop_completed"],flush=True)
    write(OUT/"03_Normal_Operation/summary.csv",all_normal)
    write(OUT/"04_Fault_Injection/summary.csv",all_faults)
    (OUT/"06_Vision_Integration/data.js").write_text("window.RUNS="+json.dumps(series,allow_nan=False)+";",encoding="utf8")
    fig,axs=plt.subplots(1,2,figsize=(10,4))
    for q in (1,25):
        r=[x for x in all_normal if x["target_C"]==45 and x["q_uL_min"]==q and x["initial_uL"]==225]
        axs[0].plot([x["gap_um"] for x in r],[x["optical_fill_s"] for x in r],"o-",label=f"{q} uL/min, 45 C")
    for key,d in series.items():
        if "stock65" in key:
            r=d["closeup"]
            axs[1].plot([x["t_s"]-r[0]["t_s"] for x in r],[x["front_mm"] for x in r],label=key.split("_")[2])
    axs[0].set(xlabel="Gap [um]",ylabel="Optical stop time [s]",title="225 uL initial open reservoir")
    axs[1].set(xlabel="Dispense elapsed [s]",ylabel="Front [mm]",title="65 uL initial reservoir")
    for ax in axs:ax.grid(alpha=.25);ax.legend()
    fig.tight_layout()
    fig.savefig(OUT/"03_Normal_Operation/comparison.png",dpi=160)
    print("Versions",sys.version,cv.__version__,np.__version__,matplotlib.__version__)

if __name__=="__main__":
    main()
