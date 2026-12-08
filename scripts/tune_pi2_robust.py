import sys, itertools; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
from thermoflow.thermal import *
res=[]
for Kp,Ki,ramp,Cff in itertools.product([8,12,16],[0.2,0.4,0.8],[0.3,0.5,1.0],[0.6,0.8,1.0]):
    worst=0; st=[]
    for mica,T0,T1 in [(3.0,25,45),(3.0,45,65),(6.0,45,65),(6.0,25,45)]:
        pl=ThermalPlant(mica); o=simulate_temperature(PI2(Kp=Kp,Ki=Ki,ramp=ramp,C_ff=Cff),pl,lambda t,T1=T1:T1,t_end=600,T0=T0,seed=1)
        m=step_metrics(o,T0,T1); worst=max(worst,m['overshoot']); st.append(m['t_settle'])
    res.append((round(worst,3),[round(x,1) for x in st],Kp,Ki,ramp,Cff))
import math
ok=[r for r in res if r[0]<0.2 and not any(math.isnan(x) for x in r[1])]
for r in sorted(ok,key=lambda r:max(r[1]))[:8]: print(r)
