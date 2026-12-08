"""Deterministic software-in-the-loop control and fault injection, no hardware I/O."""
from pathlib import Path
from enum import Enum
import json
import math

import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares
from common import ROOT,PROJECT,csv_write

D=Path(__file__).resolve().parent
I=ROOT/"05_System_Integration"

def response(path):
    with np.load(path) as data:return data["time_s"],data["roi_mean_history_C"]

t,hot=response(D/"m3_heater_warmup.npz")
t0,cold=response(D/"m3_aux_warmup.npz")
assert np.array_equal(t,t0)
def model(par,t):
    a,b,u,v=par
    return a*(-np.expm1(-t/u))+b*(-np.expm1(-t/v))
warmup_W=12
pars=least_squares(lambda p:model(p,t)-(hot-cold)/warmup_W,[2.2,1.6,120,1300],
                   bounds=([0,0,5,350],[10,10,349,12000])).x
gain=pars[:2]
tau=pars[2:]
offset=float(json.loads((PROJECT/"Stage2_Revalidation/07_Thermal_FEA/operating_base_aux_only.json").read_text())["roi_mean_C"]-25)
quality=dict(fit_RMSE_C=float(np.sqrt(np.mean((warmup_W*model(pars,t)-(hot-cold))**2))),gain_C_per_W=gain.tolist(),
             time_constants_s=tau.tolist(),warmup_heat_W=12,mica_mm=3,steady_aux_offset_C=offset)
assert quality["fit_RMSE_C"]<1.5,quality
(D/"plant_fit.json").write_text(json.dumps(quality,indent=2))

class State(Enum):
    INIT="INIT"
    SELF_TEST="SELF_TEST"
    PREHEAT="PREHEAT"
    SOAK="SOAK"
    PRIME="PRIME"
    DISPENSE="DISPENSE"
    COOLDOWN="COOLDOWN"
    DONE="DONE"
    FAULT="FAULT"

def step_state(state, age, ready, finished, alarm, temperature):
    if alarm:return State.FAULT
    if state==State.INIT:return State.SELF_TEST
    if state==State.SELF_TEST and age>=2:return State.PREHEAT
    if state==State.PREHEAT and ready:return State.SOAK
    if state==State.SOAK:
        if not ready:return State.PREHEAT
        if age>=20:return State.PRIME
    if state==State.PRIME and age>=12:return State.DISPENSE
    if state==State.DISPENSE and finished:return State.COOLDOWN
    if state==State.COOLDOWN and temperature<35:return State.DONE
    return state

class Motion:
    A=math.pi*4.7**2/4
    dx=.000625
    vmax=100/60/A
    accel=.20
    def __init__(self,lash=.05):
        self.lash=lash; self.command=0.;self.phase=0.;self.speed=0.;self.spring=0.;self.volume=0.
        self.fs=16+.02*self.A;self.fk=self.fs-4
        self.stiffness=100
        self.travel_limit=1000/self.A
    def tick(self,q,dt,enabled):
        if not enabled:self.speed=0.;self.phase=0.;return 0,0.
        goal=max(0,min(q/(60*self.A),self.vmax))
        self.speed+=np.clip(goal-self.speed,-self.accel*dt,self.accel*dt)
        self.phase+=self.speed*dt/self.dx
        pulses=min(int(self.phase),max(0,math.floor((self.travel_limit-self.command)/self.dx)))
        self.phase-=int(self.phase); travel=pulses*self.dx;self.command+=travel
        lost=min(self.lash,travel);self.lash-=lost;self.spring+=travel-lost
        actual=0.
        if self.stiffness*self.spring>=self.fs:
            stroke=self.spring-self.fk/self.stiffness
            actual=stroke*self.A;self.spring-=stroke;self.volume+=actual
        return pulses,actual

def thermal(qcase, seed=2):
    noise=np.random.default_rng(seed)
    x=np.zeros(2)
    integral=0
    prev=25
    result=[]
    for sec in range(3801):
        target=45 if sec<1000 else 65
        disturbance=qcase=="loss" and 2200<=sec<2700
        y=25+offset*(1-np.exp(-sec/800))+sum(x)
        measured=y+(noise.normal(0,.12) if qcase=="noise" else 0)
        forced=qcase=="overtemp" and sec>=2300
        fault=forced or y>=70
        error=target-measured
        trial=integral+.018*error
        pre=2.2*error+trial
        if 0<=pre<=30 or (pre>30 and error<0) or (pre<0 and error>0):integral=trial
        power=0. if fault else float(np.clip(2.2*error+integral,0,30))
        result.append(dict(case=qcase,time_s=sec,target_C=target,plant_C=y,sensor_C=measured,power_W=power,fault=int(fault),disturbance=int(disturbance)))
        a=np.exp(-1/tau)
        x=a*x+(1-a)*gain*power*(.73 if disturbance else 1)
        prev=y
    return result

def sustained(values,tol=.5):
    for i in range(len(values)-59):
        if np.max(abs(values[i:i+60]))<=tol:return i
    return None

temp_rows=[];metrics=[]
for case in ("nominal","noise","loss","overtemp"):
    r=thermal(case);temp_rows+=r
    temp=np.array([a["plant_C"] for a in r]);second=temp[1000:2200]
    rise=np.where(second>=63)[0]
    settle=sustained(second-65)
    recovery=sustained(temp[2700:]-65) if case=="loss" else None
    metrics.append(dict(case=case,rise_to_63_s=int(rise[0]) if len(rise) else "",settle_60s_window_s=settle,
                        overshoot_C=max(second)-65,steady_error_C=65-float(np.mean(second[-60:])),
                        peak_W=max(a["power_W"] for a in r),recovery_after_loss_s=recovery,
                        cutoff_W=r[2300]["power_W"] if case=="overtemp" else ""))
csv_write(D/"temperature_trace.csv",temp_rows);csv_write(D/"temperature_metrics.csv",metrics)

traces=[];motor_metrics=[]
for q,mode in [(q,m) for q in (1,10,100) for m in ("baseline","preloaded")]:
    motion=Motion(0. if mode=="preloaded" else .05)
    if mode=="preloaded":motion.spring=.95*motion.fs/motion.stiffness
    first=None;pulse_sum=0
    trace=[dict(flow_command_uL_min=q,mode=mode,time_s=0,cumulative_uL=0.,command_mm=0.,step_pulses=0,dir=1)]
    for i in range(1,45001):
        pulses,vol=motion.tick(q,.02,True);pulse_sum+=pulses
        if vol>0 and first is None:first=i*.02
        if i%50==0:
            trace.append(dict(flow_command_uL_min=q,mode=mode,time_s=i//50,cumulative_uL=motion.volume,
                              command_mm=motion.command,step_pulses=pulse_sum,dir=1))
            pulse_sum=0
    volume=np.array([r["cumulative_uL"] for r in trace])
    error=max(abs((volume[360:901]-volume[300:841])/q-1))*100
    stroke_reached=next((a["time_s"] for a in trace if a["command_mm"]>=motion.travel_limit-motion.dx),901)
    tail=min(901,stroke_reached)
    steady_error=max(abs((volume[360:tail]-volume[300:tail-60])/q-1))*100 if tail>360 else None
    motor_metrics.append(dict(flow_uL_min=q,mode=mode,first_delivery_s=first,max_60s_error_pct=error,
                              pre_limit_max_60s_error_pct=steady_error,stroke_limit_s=stroke_reached if stroke_reached<901 else "",
                              stroke_mm=motion.command,commanded_rpm=q/(2*Motion.A)))
    traces.extend(trace)
csv_write(D/"motor_trace.csv",traces);csv_write(D/"motor_metrics.csv",motor_metrics)

fault_results=[];state_trace=[]
faults=("normal","estop","overheat","sensor_open","camera_stale","limit","driver_fault")
for scenario in faults:
    motion=Motion()
    state=State.INIT;age=0;x=np.zeros(2);integral=0;trigger=None;passed=False
    for sec in range(2201):
        y=25+offset*(1-np.exp(-sec/800))+sum(x)
        if state==State.DISPENSE and age>=3 and scenario!="normal" and trigger is None:trigger=sec
        injected=trigger is not None and sec>=trigger
        measured=75 if injected and scenario=="overheat" else np.nan if injected and scenario=="sensor_open" else y
        estop=injected and scenario=="estop"
        camera_age=5 if injected and scenario=="camera_stale" else 0
        limit=(injected and scenario=="limit") or motion.command>=motion.travel_limit-motion.dx
        driver_fault=injected and scenario=="driver_fault"
        hardware_ok=not estop and not (measured>=70) and y<70
        alarm=not hardware_ok or not np.isfinite(measured) or camera_age>2 or limit or driver_fault
        next_state=step_state(state,age,abs(y-45)<=.5,state==State.DISPENSE and age>=60,alarm,y)
        age=age+1 if next_state==state else 0;state=next_state
        active=state in (State.PREHEAT,State.SOAK,State.PRIME,State.DISPENSE)
        if active:
            e=45-y; candidate=integral+.025*e
            p=2.2*e+candidate
            if 0<=p<=30 or (p>30 and e<0) or (p<0 and e>0):integral=candidate
            power=float(np.clip(2.2*e+integral,0,30))
        else:power=0.
        cmd=100 if state==State.PRIME else 25 if state==State.DISPENSE else 0
        steps=0
        for _ in range(50):steps+=motion.tick(cmd,.02,cmd>0)[0]
        state_trace.append(dict(scenario=scenario,time_s=sec,state=state.value,temp_C=y,heater_W=power,
                                motor_steps=steps,hardware_permit=int(hardware_ok),fault_injected=int(injected)))
        a=np.exp(-1/tau);x=a*x+(1-a)*gain*power
        if trigger==sec:passed=state==State.FAULT and steps==0 and power==0
        if state==State.DONE:passed=True;break
        if trigger is not None and sec>=trigger+5:break
    fault_results.append(dict(scenario=scenario,injection_s=trigger,final_state=state.value,passed=passed))
assert all(r["passed"] for r in fault_results),fault_results
csv_write(D/"state_trace.csv",state_trace);csv_write(D/"fault_results.csv",fault_results)

fig,axs=plt.subplots(2,1,figsize=(10,6),sharex=True,layout="constrained")
for case in ("nominal","noise","loss","overtemp"):
    rr=[r for r in temp_rows if r["case"]==case]
    axs[0].plot([r["time_s"] for r in rr],[r["plant_C"] for r in rr],label=case)
    axs[1].plot([r["time_s"] for r in rr],[r["power_W"] for r in rr],label=case)
axs[0].plot([r["time_s"] for r in rr],[r["target_C"] for r in rr],"k--",label="setpoint")
axs[0].set(ylabel="Cell [C]",title="3 mm mica | CalculiX-derived PI plant simulation")
axs[1].set(ylabel="Heater command [W]",xlabel="Time [s]");axs[0].legend();fig.savefig(D/"temperature_plot.png",dpi=145);plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(10,6),layout="constrained")
for mode in ("baseline","preloaded"):
    rr=[r for r in traces if r["mode"]==mode and r["flow_command_uL_min"]==1]
    v=np.array([r["cumulative_uL"] for r in rr])
    axs[0].plot(v,label=mode);axs[1].plot(np.arange(60,len(v)),v[60:]-v[:-60],label=mode)
axs[0].plot(np.arange(len(v))/60,"k--",label="command")
axs[0].set(ylabel="Volume [uL]",title="1 uL/min threshold model");axs[0].legend()
axs[1].axhline(1,color="k",ls="--");axs[1].set(ylabel="60 s flow [uL/min]",xlabel="Time [s]")
fig.savefig(D/"motor_plot.png",dpi=145);plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(10,5),layout="constrained",sharex=True)
fault=[r for r in state_trace if r["scenario"]=="estop"]
when=next(r["time_s"] for r in fault if r["fault_injected"])
rr=[r for r in fault if r["time_s"]>=when-10]
axs[0].step([r["time_s"]-when for r in rr],[r["heater_W"] for r in rr],where="post")
axs[1].step([r["time_s"]-when for r in rr],[r["motor_steps"] for r in rr],where="post")
for ax in axs:ax.axvline(0,color="#b44226",ls="--")
axs[0].set(ylabel="Heater [W]",title="E-stop fault injection, software-in-the-loop")
axs[1].set(ylabel="STEP pulses/s",xlabel="Time from injection [s]")
fig.savefig(D/"fault_plot.png",dpi=145);plt.close(fig)
print("Control:",quality,metrics,motor_metrics,fault_results,flush=True)
