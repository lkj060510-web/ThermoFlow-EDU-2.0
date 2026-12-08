"""Finite open reservoir. Distances in mm, volumes in µL, time in seconds."""
import math

def step(x, stock, delivered, gap_um, temperature_c, dt, floor=60., capacity=330.):
    if not 0<=x<=20 or min(stock,delivered,dt)<0 or gap_um<=0 or capacity<=floor or temperature_c<=-273.15:
        raise ValueError("invalid state or units")
    h=gap_um*1e-6
    mu=.1*math.exp(24000/8.314*(1/(temperature_c+273.15)-1/298.15))
    per_mm=h*.020*1e6
    ideal=min(20.,1000*math.sqrt((x/1000)**2+h*.03*math.cos(math.pi/6)*dt/(3*mu)))
    pool=stock+delivered
    request=(ideal-x)*per_mm
    draw=min(request,max(0.,pool-floor))
    left=pool-draw
    overflow=max(0.,left-capacity)
    return min(20.,x+draw/per_mm),left-overflow,draw,overflow,draw+1e-12<request
