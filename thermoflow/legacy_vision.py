"""중간고사 보존 비전 코드(1.0) 로더. 원본은 legacy/midterm_replay 에 두고, 실행은 임시 복사본에서 한다
(원본 스크립트가 최상위에서 파일을 쓰기 때문). 1.0 검출기 = vision_v2.Detector(mode="combined") + 보강 정합(enhanced)."""
from __future__ import annotations
import os, sys, shutil, tempfile, runpy
from pathlib import Path
_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "legacy" / "midterm_replay" / "baseline"
_cache = {}

def load():
    if _cache:
        return _cache
    work = Path(tempfile.mkdtemp(prefix="tf_legacy_"))
    shutil.copytree(_SRC, work / "baseline")
    ctrl = work / "baseline" / "ThermoFlow_EDU_Control_Drawing"
    sys.path.insert(0, str(ctrl))
    saved = sys.modules.pop("common", None)  # 호출 측 scripts/common 과 보존 코드 common 이름 충돌 방지
    cwd = os.getcwd(); os.chdir(ctrl)
    try:
        vis = runpy.run_path(str(ctrl / "Final_Design_Validation" / "vision.py"))
        v2 = runpy.run_path(str(work / "baseline" / "ThermoFlow_EDU_Stage4_Final_Enhancement" / "02_Vision_Improvement" / "vision_v2.py"))
    finally:
        os.chdir(cwd)
        sys.path.remove(str(ctrl))
        if saved is not None: sys.modules["common"] = saved
        else: sys.modules.pop("common", None)
    base = vis["runtime"]
    _cache.update(K=base["K"], DIST=base["dist"], MARK=base["mark"], registration=vis["enhanced"], base=base,
                  Detector=v2["Detector"], row_front=v2["row_front"], detector=base["detector"], work=work)
    return _cache

def new_detector():
    c = load()
    return c["Detector"](c["base"], c["registration"], "combined")
