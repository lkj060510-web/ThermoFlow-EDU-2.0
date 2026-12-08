# Phase 3 collaboration inputs
Geometry comes from the Phase 2 MC4-derived model. Flow is along CAD +Y. To get local flow distance in mm, subtract the inlet's Y coordinate. The nine CAD configurations are not a solver calibration set.
I/O is inherited Rev E with original net names and pins. It is an interface reference while a revised schematic and ERC are pending.
The 44-case CSV is a direct rerun of the retained baseline (24 process, 20 faults). It is not experimental ground truth or new software validation. Synthetic observations are reported separately.
The software side implements solver, control, vision, optimization and their tests in its own workspace. 설계 입력 maintains the CAD, electronics and thermal/structural evidence. Final figures and claims require code-backed fields and evidence.
