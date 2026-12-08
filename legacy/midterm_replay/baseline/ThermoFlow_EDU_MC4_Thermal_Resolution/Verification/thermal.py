"""Pressure-loss operating points and three-zone steady heat balances."""
from pathlib import Path
from itertools import product
import csv
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

here=Path(__file__).resolve().parent
root=here.parent
rho,cp=1.145,1006
area=.150*.163+2*.227*(.150+.163)
# Approximate points digitized from Delta AFB0624SH-AF00 sheet p.5, 24 V.
q_curve=np.array([0,.20,.40,.50,.60,.70,.80,.90,.967])/60
p_curve=np.array([10.73,8.0,4.8,3.6,3.45,3.0,2.1,.9,0])*9.80665
ports=np.array([.00128,.00160]) # minimum modeled open area of grilles
loss_cases={"clean":(18,1.),"loaded":(60,.9),"restrictive":(120,.8)}
def operating(loss,derate):
    def pressures(q):
        fan=np.interp(q/derate,q_curve,p_curve)*derate**2
        loss_p=loss*(q/.008)**2 + rho/2*sum((q/ports)**2)*1.2
        return fan,loss_p
    lo,hi=0.,q_curve[-1]*derate
    for _ in range(55):
        mid=(lo+hi)/2
        fan,loss_p=pressures(mid)
        if fan>loss_p:lo=mid
        else:hi=mid
    q=(lo+hi)/2
    f,l=pressures(q)
    assert abs(f-l)<1e-8
    return q,f

def baseline(ambient,u,p,eff):
    a=1/math.sqrt(1/(192e-6)**2+1/(288e-6)**2)
    lo,hi=0.,100.
    for _ in range(55):
        dt=(lo+hi)/2
        q=.6*a*eff*math.sqrt(2*9.81*.16*dt/(ambient+273.15+dt))
        if u*area*dt+1.15*1005*q*dt<p:lo=dt
        else:hi=dt
    return ambient+(lo+hi)/2

def solve(ambient,u,p,case,recirc):
    q,dp=operating(*loss_cases[case])
    c=rho*cp*q
    # Lower board bay -> DIN bay -> exhaust. Include all rated fan power as heat.
    # External recirculation sensitivity applies at the intake.
    powers=np.array([max(0,p-13.3)*.8,13.3+max(0,p-13.3)*.2,4.08])
    ua=u*area*np.array([.30,.45,.25])
    mat=np.diag(ua+c)
    mat[1,0]=mat[2,1]=-c
    mat[0,2]=-recirc*c
    d=np.linalg.solve(mat,powers)
    assert abs(sum(powers)-np.dot(ua,d)-c*(1-recirc)*d[-1])<1e-8
    t=ambient+d
    # Conservative local plume branches at 20–35% of bulk mass flow.
    local=dict(Pilz=t[1]+2.5/(.25*c),contactor=t[1]+5.4/(.20*c),
               DCDC=t[1]+1.5/(.20*c),driver=t[0]+1/(.20*c),fan=t[2],MCU=t[0]+.5/(.20*c))
    return dict(flow_L_s=1000*q,pressure_Pa=dp,intake_grille_m_s=q/ports[0],
                exhaust_grille_m_s=q/ports[1],inlet_C=ambient+recirc*d[-1],
                mean_C=np.dot([.33,.44,.23],t),lower_C=t[0],DIN_C=t[1],exhaust_C=t[2],
                max_screening_C=max(local.values()),**{n+"_C":v for n,v in local.items()})

rows=[]
for a,u,p,case,rc in product((25,35),(2.5,4,6),(14.9,17,20,22),loss_cases,(0,.15)):
    rows.append(dict(ambient_C=a,wall_U=u,RevD_losses_W=p,fan_W=4.08,case=case,recirculation=rc,
                     MC3_mean_open_C=baseline(a,u,p,.7),MC3_mean_closed_C=baseline(a,u,p,0),
                     **solve(a,u,p,case,rc)))
def write(name,rows):
    with (here/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
write("thermal_cases.csv",rows)
write("fan_curve.csv",[dict(flow_L_s=q*1000,pressure_Pa=p) for q,p in zip(q_curve,p_curve)])
assert abs(baseline(35,4,17,0)-60.51755607858206)<1e-8
assert abs(baseline(35,4,17,.7)-59.17299897829734)<1e-8
nom=next(r for r in rows if r["ambient_C"]==35 and r["wall_U"]==4 and r["RevD_losses_W"]==17 and r["case"]=="loaded" and r["recirculation"]==.15)
worst=max((r for r in rows if r["ambient_C"]==35),key=lambda r:r["Pilz_C"])
print(len(rows),"cases; MC3 replay exact; pressure and energy residuals < 1e-8")
print("nominal",nom)
print("worst Pilz",worst)
fig,ax=plt.subplots(1,2,figsize=(10,4.3))
labels=["lower","DIN","exhaust","Pilz","contactor","DCDC","driver"]
for r,l in ((nom,"17 W / loaded"),(worst,"22 W / restrictive")):
    ax[0].plot(labels,[r[k+"_C"] for k in labels],"o-",label=l)
ax[0].axhline(55,c="k",ls="--",label="Pilz limit")
ax[0].set(ylabel="Air temperature [C]",title="Three-zone / local plume estimates")
ax[0].tick_params(axis="x",rotation=35)
ax[0].legend(fontsize=8)
ax[1].plot(1000*q_curve,p_curve,label="Delta 24 V curve (digitized)")
for case,(k,d) in loss_cases.items():
    q,p=operating(k,d)
    x=np.linspace(0,.011,50)
    line,=ax[1].plot(1000*x,k*(x/.008)**2+rho/2*sum((x/v)**2 for v in ports)*1.2,label=case)
    if d<1:
        ax[1].plot(1000*q_curve*d,p_curve*d*d,"--",color=line.get_color(),alpha=.65)
    ax[1].scatter(q*1000,p,color=line.get_color())
ax[1].set(xlabel="Flow [L/s]",ylabel="Pressure [Pa]",ylim=(0,130),title="System curves and fan derating (dashed)")
ax[1].legend(fontsize=8)
for a in ax:a.grid(alpha=.2)
fig.tight_layout()
fig.savefig(root/"Figures/thermal_network.png",dpi=175)
