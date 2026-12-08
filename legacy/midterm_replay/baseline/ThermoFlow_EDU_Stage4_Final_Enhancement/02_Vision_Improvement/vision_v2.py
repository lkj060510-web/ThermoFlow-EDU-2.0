"""Independent row observations plus temporal and capillary plausibility checks."""
import math
import numpy as np
import cv2 as cv

def row_front(view):
    roi=view[115:405,110:410]
    if roi.shape!=(290,300):return None
    reference=float(np.median(view[95:105,120:400]))
    if reference<45:return None
    left=np.median(roi[:,2:14],axis=1)
    right=np.median(roi[:,280:296],axis=1)
    dark=roi<.60*reference
    # The dark liquid starts at the feed side. Require a sufficiently long
    # bright run to reject isolated highlights and score agreement across rows.
    bright=(~dark).astype(np.uint8)
    runs=np.lib.stride_tricks.sliding_window_view(bright,5,axis=1).sum(axis=-1)==5
    values=np.argmax(runs,axis=1)
    valid=(right-left>=.20*reference)&(left<.52*reference)&runs.any(axis=1)&(values>=5)
    vals=values[valid]
    if len(vals)<.22*len(values):return None
    hist=np.bincount(vals,minlength=300)
    support=np.convolve(hist,np.ones(5,dtype=int),mode="same")
    candidates=np.flatnonzero(support>=max(.22*len(values),.28*support.max()))
    if not len(candidates):return None
    upper=candidates[-1]
    near=vals[np.abs(vals-upper)<=4]
    if not len(near):return None
    return float(np.median(near))/15

class Detector:
    def __init__(self,base,registration,mode="combined"):
        self.base=base
        self.registration=registration
        self.mode=mode
        self.history=[]
        self.context=None

    def measure(self,image,k,d,t):
        if image is None:return "STOP",None,None
        if self.mode in ("features","combined"):
            if cv.Laplacian(image,cv.CV_64F).var()<8:return "STOP",None,None
            _,view,H,_=self.registration(image,k,d)
            if H is None:return "STOP",None,None
            x=row_front(view)
            mode,area="ROWS",None
        else:
            mode,x,area=self.base.measure(image,k,d,t)
        if x is None:return "STOP",None,None
        if self.history:
            pt,p=self.history[-1]
            dt=max(t-pt,.001)
            if self.mode in ("temporal","combined") and (x<p-.25 or x-p>1.2+10*dt):
                return "STOP",None,None
            if self.mode in ("physical","combined") and self.context is not None:
                gap,T,starved=self.context
                mu=.1*math.exp(24000/8.314*(1/(T+273.15)-1/298.15))
                slope=1e6*gap*1e-6*.03*math.cos(math.pi/6)/(3*mu)
                bound=math.sqrt(max(0,p*p+1.6*slope*dt))
                lower=p if starved else math.sqrt(p*p+.25*slope*dt)
                if not lower-.85<=x<=bound+.85:return "STOP",None,None
        self.history.append((t,x))
        self.history=self.history[-3:]
        return mode,x,area
