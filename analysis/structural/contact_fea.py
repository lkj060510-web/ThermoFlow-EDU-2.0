"""셀 적층 접촉 구조해석 (CalculiX ccx 2.21, C3D8I 육면체, 1/4 대칭 모델).
대상: 유리 기판(40×36×2) – PET 스페이서 2줄(4×26×g) – 쿼츠 상판(28×26×4). 클램프 6 N/측(Codex 구조 입력과 같음)을 패드 면적에 압력으로.
하중: 균일 온도 25 → T (25/45/65 °C, 무응력 기준 25 °C) + 클램프. 지지: 기판 하면 z 고정(확산판 위 안착), 대칭면 x=200, y=170.
접촉: 스페이서 상·하면 ↔ 쿼츠 하면·기판 상면, 면-면 penalty(선형 압력-침투, 기울기 1e6 N/mm³), 마찰 없음 (r1 에서 μ 0.2 는 25 °C 조건이 60 반복 내 수렴 실패 → 무마찰로 변경, 스페이서는 대칭면·모서리 핀으로 고정).
비교: (a) 접촉 모델 (b) 접합(*TIE, Codex 와 같은 가정). 격자 3단계(비 1.5) → Richardson 외삽·GCI.
평가: ROI(190–210 × 160–180, 1/4 은 200–210 × 170–180) 간극 변화 Δg = uz(쿼츠 하면) − uz(기판 상면), von Mises 최대(부품별), 접촉압.
축소 모델: 히터·확산판·마이카 생략, 패드는 압력으로 대체, PET 물성 온도무관 (PET E 는 65 °C 에서 실제로 낮아짐 → 한계로 기록). 전문 FEA 인증 결과 아님."""
from __future__ import annotations
import os, sys, subprocess, time, json, csv, itertools, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); RUN = os.path.join(HERE, "contact"); os.makedirs(RUN, exist_ok=True)
MAT = dict(GLASS=(64000.0, 0.20, 3.3e-6), QUARTZ=(72000.0, 0.17, 0.55e-6), PET=(3000.0, 0.38, 60e-6))   # E MPa, ν, α 1/K
F_CLAMP = 6.0     # N per side (Codex)
def blocks(g):
    return dict(SUB=("GLASS", (200, 220), (170, 188), (20.0, 22.0)), SPC=("PET", (210, 214), (170, 183), (22.0, 22.0 + g)),
                QTZ=("QUARTZ", (200, 214), (170, 183), (22.0 + g, 26.0 + g)))
def grid(lo, hi, h):
    n = max(1, int(round((hi - lo) / h))); return np.linspace(lo, hi, n + 1)
def mesh(g, h, nz):
    """구조 격자: 블록마다 독립 절점 (접촉용 비정합). nz = (기판, 스페이서, 쿼츠) 두께 분할 수."""
    nodes = []; elems = {}; sets = {}; nid = 0; eid = 0; info = {}
    for (name, (mat, xr, yr, zr)), nzk in zip(blocks(g).items(), nz):
        # x 격자는 스페이서 경계(210, 214)·ROI(210)에 맞춘다
        xs = np.unique(np.concatenate([grid(xr[0], min(xr[1], 210), h), grid(max(xr[0], 210), min(xr[1], 214), h) if xr[1] > 210 else [], grid(214, xr[1], h) if xr[1] > 214 else []]))
        ys = np.unique(np.concatenate([grid(yr[0], min(yr[1], 180), h), grid(180, yr[1], h) if yr[1] > 180 else []]))
        zs = np.linspace(zr[0], zr[1], nzk + 1)
        idx = np.zeros((len(xs), len(ys), len(zs)), int)
        for i, j, k in itertools.product(range(len(xs)), range(len(ys)), range(len(zs))):
            nid += 1; idx[i, j, k] = nid; nodes.append((nid, xs[i], ys[j], zs[k]))
        el = []
        for i, j, k in itertools.product(range(len(xs) - 1), range(len(ys) - 1), range(len(zs) - 1)):
            eid += 1
            n = [idx[i, j, k], idx[i + 1, j, k], idx[i + 1, j + 1, k], idx[i, j + 1, k], idx[i, j, k + 1], idx[i + 1, j, k + 1], idx[i + 1, j + 1, k + 1], idx[i, j + 1, k + 1]]
            el.append((eid, n, (i, j, k)))
        elems[name] = (mat, el)
        sets[f"{name}_XSYM"] = idx[0, :, :].ravel() if xr[0] == 200 else np.array([], int)
        sets[f"{name}_YSYM"] = idx[:, 0, :].ravel()
        sets[f"{name}_BOT"] = idx[:, :, 0].ravel(); sets[f"{name}_TOP"] = idx[:, :, -1].ravel()
        # 면 요소 집합 (S1 = 하면, S2 = 상면 for C3D8)
        sets[f"{name}_EBOT"] = [e for e, n, (i, j, k) in el if k == 0]; sets[f"{name}_ETOP"] = [e for e, n, (i, j, k) in el if k == len(zs) - 2]
        info[name] = (xs, ys, zs, idx)
    return nodes, elems, sets, info
def write_inp(path, g, h, nz, T, mode):
    nodes, elems, sets, info = mesh(g, h, nz)
    L = ["*HEADING", f"TF2 cell contact model gap={g} h={h} T={T} mode={mode}", "*NODE"]
    L += [f"{n},{x:.6f},{y:.6f},{z:.6f}" for n, x, y, z in nodes]
    for name, (mat, el) in elems.items():
        L.append(f"*ELEMENT,TYPE=C3D8I,ELSET=E{name}")
        L += [f"{e}," + ",".join(map(str, n)) for e, n, _ in el]
    def nset(nm, ids):
        L.append(f"*NSET,NSET={nm}"); ids = list(map(int, ids))
        for i in range(0, len(ids), 12): L.append(",".join(map(str, ids[i:i + 12])))
    def elset(nm, ids):
        L.append(f"*ELSET,ELSET={nm}"); ids = list(map(int, ids))
        for i in range(0, len(ids), 12): L.append(",".join(map(str, ids[i:i + 12])))
    for k, v in sets.items():
        if k.split("_")[1] in ("XSYM", "YSYM", "BOT", "TOP") and len(v): nset(k, v)
        elif len(v): elset(k, v)
    nset("NALL", [n for n, *_ in nodes])
    # 클램프 패드 면적(x 210–214, y 170–180) 쿼츠 상면 요소
    xs, ys, zs, idx = info["QTZ"]
    pad = [e for e, n, (i, j, k) in elems["QTZ"][1] if k == len(zs) - 2 and xs[i] >= 210 - 1e-9 and xs[i + 1] <= 214 + 1e-9 and ys[j + 1] <= 180 + 1e-9]
    elset("PAD", pad)
    pad_area = sum((xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j]) for e, n, (i, j, k) in elems["QTZ"][1] if e in set(pad))
    for name, (E, nu, a) in MAT.items():
        L += [f"*MATERIAL,NAME={name}", "*ELASTIC", f"{E},{nu}", "*EXPANSION,ZERO=25.", f"{a}"]
    for name, (mat, el) in elems.items():
        L += [f"*SOLID SECTION,ELSET=E{name},MATERIAL={mat}"]
    L += ["*SURFACE,NAME=S_SPC_TOP,TYPE=ELEMENT", "SPC_ETOP,S2", "*SURFACE,NAME=S_SPC_BOT,TYPE=ELEMENT", "SPC_EBOT,S1",
          "*SURFACE,NAME=S_QTZ_BOT,TYPE=ELEMENT", "QTZ_EBOT,S1", "*SURFACE,NAME=S_SUB_TOP,TYPE=ELEMENT", "SUB_ETOP,S2"]
    if mode == "contact":
        L += ["*SURFACE INTERACTION,NAME=SI", "*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR", "1.e6,1.e-3",
              "*CONTACT PAIR,INTERACTION=SI,TYPE=SURFACE TO SURFACE", "S_SPC_TOP,S_QTZ_BOT", "*CONTACT PAIR,INTERACTION=SI,TYPE=SURFACE TO SURFACE", "S_SPC_BOT,S_SUB_TOP"]
    else:
        L += ["*TIE,NAME=T1,POSITION TOLERANCE=0.01", "S_SPC_TOP,S_QTZ_BOT", "*TIE,NAME=T2,POSITION TOLERANCE=0.01", "S_SPC_BOT,S_SUB_TOP"]
    # 쿼츠 강체 이동 방지: 접촉 전 하중을 받기 전까지 약한 스프링 대신, 쿼츠 대칭면 구속 + 패드 압력으로 안착
    sx, sy, sz, sidx = info["SPC"]; nset("SPC_PIN", sidx[-1, 0, :])
    L += ["*BOUNDARY", "SUB_BOT,3,3,0.", "SUB_XSYM,1,1,0.", "SPC_YSYM,2,2,0.", "SUB_YSYM,2,2,0.", "QTZ_XSYM,1,1,0.", "QTZ_YSYM,2,2,0."]
    # 스페이서 x 방향 강체 이동: 마찰로 잡히지만 수렴 보조로 바깥 모서리 한 줄 x 고정 (접합 모드와 같게 둠)
    L += ["SPC_PIN,1,1,0."]
    L += ["*INITIAL CONDITIONS,TYPE=TEMPERATURE", "NALL,25.",
          "*STEP,NLGEOM=NO,INC=200", "*STATIC", "0.1,1.0,1e-5,0.25" if mode == "contact" else "1.,1.",
          "*DLOAD", f"PAD,P2,{F_CLAMP / 2 / pad_area:.6f}", "*TEMPERATURE", f"NALL,{T}",
          "*NODE FILE", "U", "*EL FILE", "S", "*NODE PRINT,NSET=SUB_TOP,TOTALS=NO", "U", "*NODE PRINT,NSET=QTZ_BOT", "U",
          "*NODE PRINT,NSET=SUB_BOT,TOTALS=YES", "RF", "*EL PRINT,ELSET=EQTZ", "S", "*EL PRINT,ELSET=ESUB", "S", "*EL PRINT,ELSET=ESPC", "S"]
    if mode == "contact":
        L += ["*CONTACT PRINT", "CSTR"]
    L += ["*END STEP"]
    open(path, "w").write("\n".join(L) + "\n")
    return nodes, info, pad_area
def parse_dat(path):
    """마지막 증분(time 최대)의 블록만 남긴다."""
    out = {}; tm = {}; key = None
    for ln in open(path):
        m = re.match(r"\s*(displacements|stresses|forces|contact stress).*?(?:for set (\S+))?.*time\s+(\S+)", ln)
        if m:
            ms = re.search(r"for set (\S+)", ln)
            kind = m.group(1).split()[0]; key = (kind, ms.group(1) if ms else ""); t = float(m.group(3))
            if tm.get(key) != t: out[key] = []; tm[key] = t
            continue
        p = ln.split()
        if key and p:
            try: out[key].append([float(x) for x in p])
            except ValueError: key = None
    return out
def vm(s):
    sx, sy, sz, txy, txz, tyz = s
    return np.sqrt(0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2) + 3 * (txy ** 2 + txz ** 2 + tyz ** 2))
def run(g, h, T, mode, nz):
    tag = f"g{int(g*1000)}_T{T}_h{h:.3f}_{mode}"; inp = os.path.join(RUN, tag + ".inp")
    nodes, info, pad_area = write_inp(inp, g, h, nz, T, mode)
    t0 = time.time()
    r = subprocess.run(["ccx", "-i", tag], cwd=RUN, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "2"})
    open(os.path.join(RUN, tag + ".ccx.log"), "w").write(r.stdout[-20000:] + r.stderr)
    wall = time.time() - t0
    ok = "Job finished" in r.stdout
    if not ok:
        return dict(tag=tag, gap_um=g * 1000, h_mm=h, T_C=T, mode=mode, ok=False, wall_s=round(wall, 1))
    d = parse_dat(os.path.join(RUN, tag + ".dat"))
    coords = {n: (x, y, z) for n, x, y, z in nodes}
    def field(setname):
        rows = d.get(("displacements", setname.upper()), [])
        return {int(r[0]): r[1:4] for r in rows if len(r) >= 4}
    us, uq = field("SUB_TOP"), field("QTZ_BOT")
    # ROI 1/4 (200–210 × 170–180): 쿼츠 하면 절점 위치에서 기판 상면 변위를 최근접(같은 x,y 격자) 보간
    sx, sy, sz, sidx = info["SUB"]; qx, qy, qz, qidx = info["QTZ"]
    from scipy.interpolate import RegularGridInterpolator
    Us = np.array([[us[int(sidx[i, j, -1])][2] for j in range(len(sy))] for i in range(len(sx))])
    fi = RegularGridInterpolator((sx, sy), Us)
    dg = []
    for i, j in itertools.product(range(len(qx)), range(len(qy))):
        x, y = qx[i], qy[j]
        if x <= 210 + 1e-9 and y <= 180 + 1e-9:
            dg.append(uq[int(qidx[i, j, 0])][2] - float(fi([[x, y]])[0]))
    dg = np.array(dg) * 1000   # µm
    res = dict(tag=tag, gap_um=g * 1000, h_mm=h, T_C=T, mode=mode, ok=True, nodes=len(nodes), wall_s=round(wall, 1),
               dgap_center_um=round(float(uq[int(qidx[0, 0, 0])][2] - Us[0, 0]) * 1000, 5), dgap_roi_min_um=round(float(dg.min()), 5),
               dgap_roi_max_um=round(float(dg.max()), 5), dgap_roi_mean_um=round(float(dg.mean()), 5))
    for name, setn in (("quartz", "EQTZ"), ("glass", "ESUB"), ("PET", "ESPC")):
        rows = d.get(("stresses", setn), [])
        rows = [r for r in rows if len(r) >= 8]
        res[f"vm_max_{name}_MPa"] = round(float(max(vm(r[2:8]) for r in rows)), 4) if rows else None
    rf = d.get(("forces", "SUB_BOT"), []) or d.get(("total", "SUB_BOT"), [])
    if mode == "contact":
        cs = d.get(("contact", ""), [])
        cs = [r for r in cs if len(r) >= 5]
        res["contact_p_max_MPa"] = round(float(max(abs(r[2]) for r in cs)), 4) if cs else None
        res["contact_elems"] = len(cs)
    return res
if __name__ == "__main__":
    import platform
    LOG = open(os.path.join(ROOT, "validation", "logs", "fea_contact.log"), "w", encoding="utf-8")
    def P(*a):
        s = " ".join(map(str, a)); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
    P(f"# fea_contact | ccx 2.21 | python {platform.python_version()} | {time.strftime('%Y-%m-%d %H:%M:%S')}")
    LEVELS = [(1.0, (2, 1, 3)), (0.667, (3, 2, 4)), (0.444, (4, 3, 6))]   # 격자 비 1.5 (평면·두께 모두)
    only = sys.argv[1:] 
    rows = []
    cases = [(g, T, mode) for g in (0.1, 0.2, 0.3) for T in (25, 45, 65) for mode in ("contact", "bonded")]
    if only and only[0] == "quick": cases = [(0.1, 25, "contact"), (0.2, 65, "contact")]; LEVELS = LEVELS[1:2]
    for (g, T, mode), (h, nz) in itertools.product(cases, LEVELS):
        if len(LEVELS) == 3 and (g, T) != (0.2, 65) and h != LEVELS[1][0]: continue   # 격자 3단계 수렴은 g200·65 °C 에서, 나머지 조건은 중간 격자(0.667 mm)
        r = run(g, h, T, mode, nz); rows.append(r); P(r)
    with open(os.path.join(ROOT, "validation", "results", "fea_contact.csv"), "w", newline="", encoding="utf-8-sig") as f:
        keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    P("done")
