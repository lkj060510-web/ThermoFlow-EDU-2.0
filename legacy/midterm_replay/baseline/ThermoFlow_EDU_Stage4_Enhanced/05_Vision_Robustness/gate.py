"""Output-quality gate for the existing EnhancedRecovery detector."""
import math
import cv2 as cv

class QualityGate:
    def __init__(self,engine):
        self.engine=engine
        self.last=None
        self.last_t=None
    def measure(self,image,k,d,t):
        if image is None:return "STOP",None,None
        if cv.Laplacian(image,cv.CV_64F).var()<8:return "STOP",None,None
        mode,x,area=self.engine.measure(image,k,d,t)
        if x is None or not math.isfinite(x):return "STOP",None,None
        if self.last is not None and (x<self.last-.25 or x-self.last>1.2+20*(t-self.last_t)):
            return "STOP",None,None
        self.last,self.last_t=x,t
        return mode,x,area
