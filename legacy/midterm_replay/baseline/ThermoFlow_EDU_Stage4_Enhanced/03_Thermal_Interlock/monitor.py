"""Software permission latch. Independent hardware feedback is a model input."""
from dataclasses import dataclass

@dataclass
class Monitor:
    latched: bool=False
    previous_reset: bool=False
    good_since: float|None=None
    alarm: str=""

    def update(self,t,*,rtd,reference,age,flow,relay,reset=False,estop=False,power=True,
               watchdog=True,current_agrees=True,flow_valid=True):
        fault=""
        if not power:fault="POWER"
        elif estop:fault="ESTOP"
        elif not watchdog:fault="WATCHDOG"
        elif age>.5:fault="COMMS"
        elif rtd is None:fault="RTD_OPEN"
        elif not 0<=rtd<=90:fault="RTD_RANGE"
        elif abs(rtd-reference)>2:fault="RTD_DISAGREE"
        elif not flow_valid:fault="FLOW_SENSOR"
        elif flow<3.5:fault="FLOW_LOW"
        elif relay>=50 or max(rtd,reference)>=70:fault="OVERTEMP"
        elif not current_agrees:fault="POWER_FEEDBACK"
        if fault:
            self.latched=True
            self.alarm=fault
            self.good_since=None
        else:
            if self.good_since is None:self.good_since=t
            if reset and not self.previous_reset and t-self.good_since>=1.5:
                self.latched=False
                self.alarm=""
        self.previous_reset=reset
        return not self.latched
