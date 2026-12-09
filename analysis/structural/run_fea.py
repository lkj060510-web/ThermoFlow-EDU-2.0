"""셀 모듈 열–구조 연성 FEA (Gmsh 4.15 + CalculiX ccx 2.21) — 1.0 vs 2.0, 메시 수렴.

단위계: mm, N, s, t, K, mJ  (전도율 W/m·K = mW/mm·K, 대류 h W/m²K ×1e-3 → mW/mm²K, 발열 mW/mm³)
해석: *COUPLED TEMPERATURE-DISPLACEMENT, STEADY STATE (C3D10, 2차 사면체)
하중: 히터 체적 발열(목표 관찰영역 평균 65 °C 가 되도록 선형 스케일), 외기 25 °C 자연대류 h=10 W/m²K,
      클램프 하중 6 N (쿼츠 상면 클램프 띠), 스테이지 하면 고정. 무응력 기준온도 25 °C.
평가: 관찰영역 20×20 mm 의 (1) 유리 상면 온도 균일도 ΔT=max−min, (2) 상·하판 상대 간극 변화.
"""
import os, sys, re, subprocess, json, time, csv
import numpy as np
import gmsh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
RUN = os.path.join(HERE, "runs"); os.makedirs(RUN, exist_ok=True)
MAT = {  # k[W/mK], E[MPa], nu, alpha[1/K]
    "AL": (167.0, 69000.0, 0.33, 23.6e-6), "MICA": (0.5, 20000.0, 0.25, 9e-6), "HEATER": (0.3, 2500.0, 0.34, 20e-6),
    "GLASS": (1.14, 64000.0, 0.20, 3.3e-6), "GAP": (0.2, 0.1, 0.45, 0.0), "PET": (0.15, 3000.0, 0.38, 60e-6),
    "QUARTZ": (1.38, 72000.0, 0.17, 0.55e-6),
}

def build_model(cfg, lc, name, mica=3.0):
    """cfg: '1.0' (히터 30×20 직접 접촉) | '2.0' (히터 44×40 + Al 확산판 2 mm). gap 200 µm."""
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add(name)
    occ = gmsh.model.occ
    vols = {}
    z = 0.0
    vols["AL_stage"] = occ.addBox(-35, -35, z, 70, 70, 10); z += 10
    vols["MICA"] = occ.addBox(-25, -25, z, 50, 50, mica); z += mica
    if cfg == "1.0":
        vols["HEATER"] = occ.addBox(-15, -10, z, 30, 20, 0.3); z += 0.3
    else:
        vols["HEATER"] = occ.addBox(-22, -20, z, 44, 40, 0.3); z += 0.3
        vols["AL_spreader"] = occ.addBox(-23, -21, z, 46, 42, 2.0); z += 2.0
    z_glass0 = z
    vols["GLASS"] = occ.addBox(-20, -18, z, 40, 36, 2.0); z += 2.0
    z_gtop = z
    gap = 0.2
    vols["GAP"] = occ.addBox(-14, -10, z, 28, 20, gap)
    vols["PET_L"] = occ.addBox(-14, -13, z, 28, 3, gap)
    vols["PET_R"] = occ.addBox(-14, 10, z, 28, 3, gap); z += gap
    z_qbot = z
    vols["QUARTZ"] = occ.addBox(-14, -13, z, 28, 26, 4.0); z += 4.0
    z_top = z
    occ.synchronize()
    out, omap = occ.fragment([(3, t) for t in vols.values()], [])
    occ.synchronize()
    # 조각 → 원래 이름
    tags = {}
    for (nm, t), children in zip(vols.items(), omap):
        tags[nm] = [c[1] for c in children]
    for nm, ts in tags.items():
        gmsh.model.addPhysicalGroup(3, ts, name=nm)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", lc)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMin", lc / 6)
    # 얇은 층 정밀화: 간극/히터 근처 거리장
    f = gmsh.model.mesh.field
    box = f.add("Box"); f.setNumber(box, "VIn", lc / 3); f.setNumber(box, "VOut", lc)
    f.setNumber(box, "XMin", -15); f.setNumber(box, "XMax", 15); f.setNumber(box, "YMin", -14); f.setNumber(box, "YMax", 14)
    f.setNumber(box, "ZMin", z_glass0 - 0.5); f.setNumber(box, "ZMax", z_qbot + 1.0)
    f.setAsBackgroundMesh(box)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.option.setNumber("Mesh.SecondOrderLinear", 1)
    gmsh.model.mesh.generate(3)
    ntag, ncoord, _ = gmsh.model.mesh.getNodes()
    X = ncoord.reshape(-1, 3)
    nid = {int(t): i for i, t in enumerate(ntag)}
    elems = {}
    for nm, ts in tags.items():
        el = []
        for t in ts:
            et, etags, enodes = gmsh.model.mesh.getElements(3, t)
            for ty, tg, nd in zip(et, etags, enodes):
                if ty != 11: continue      # tet10
                el.append((tg, nd.reshape(-1, 10)))
        elems[nm] = el
    # 외부 경계면 삼각형 (대류) — 경계면 엔티티 중 '한 볼륨에만 속하는 면'
    bnd = gmsh.model.getBoundary([(3, t) for ts in tags.values() for t in ts], combined=True, oriented=False)
    tris = []
    for d, s in bnd:
        et, etags, enodes = gmsh.model.mesh.getElements(2, abs(s))
        for ty, tg, nd in zip(et, etags, enodes):
            if ty in (9,):
                tris.append(nd.reshape(-1, 6)[:, :3])
    gmsh.finalize()
    return dict(X=X, ntag=ntag, elems=elems, tris=np.vstack(tris) if tris else np.zeros((0, 3)),
                z=dict(glass0=z_glass0, gtop=z_gtop, qbot=z_qbot, top=z_top))

PERM = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]   # gmsh tet10 → ccx C3D10
FACES = {1: (0, 1, 2), 2: (0, 3, 1), 3: (1, 3, 2), 4: (2, 3, 0)}

def write_inp(m, path, q_heater, h=10.0, clamp_N=6.0, T_amb=25.0):
    X, ntag = m["X"], m["ntag"]
    lines = ["*HEADING", "ThermoFlow-EDU 2.0 cell thermo-mechanical", "*NODE"]
    for t, (x, y, z) in zip(ntag, X):
        lines.append(f"{int(t)},{x:.6f},{y:.6f},{z:.6f}")
    face_lookup = {}
    eid = 0
    for nm, blocks in m["elems"].items():
        lines.append(f"*ELEMENT,TYPE=C3D10,ELSET=E_{nm}")
        for tg, nd in blocks:
            for e, row in zip(tg, nd):
                r = row[PERM]
                lines.append(f"{int(e)}," + ",".join(str(int(v)) for v in r))
                for fno, (a, b, c) in FACES.items():
                    face_lookup[frozenset((int(r[a]), int(r[b]), int(r[c])))] = (int(e), fno)
    # 대류 면
    film = []
    for tri in m["tris"]:
        k = frozenset(int(v) for v in tri)
        if k in face_lookup:
            film.append(face_lookup[k])
    mats = {"AL_stage": "AL", "AL_spreader": "AL", "MICA": "MICA", "HEATER": "HEATER", "GLASS": "GLASS", "GAP": "GAP",
            "PET_L": "PET", "PET_R": "PET", "QUARTZ": "QUARTZ"}
    for nm in m["elems"]:
        lines.append(f"*SOLID SECTION,ELSET=E_{nm},MATERIAL={mats[nm]}")
    for mn, (k, E, nu, a) in MAT.items():
        lines += [f"*MATERIAL,NAME={mn}", "*CONDUCTIVITY", f"{k}", "*ELASTIC", f"{E},{nu}", "*EXPANSION,ZERO=25.", f"{a}", "*DENSITY", "2.5e-9", "*SPECIFIC HEAT", "8.e8"]
    z = m["z"]
    def nset(name, cond):
        ids = [int(t) for t, p in zip(ntag, X) if cond(p)]
        out = [f"*NSET,NSET={name}"]
        for i in range(0, len(ids), 12):
            out.append(",".join(map(str, ids[i:i + 12])))
        return out, len(ids)
    eps = 1e-4
    l1, nb = nset("N_BOTTOM", lambda p: abs(p[2]) < eps)
    l2, ng = nset("N_GTOP", lambda p: abs(p[2] - z["gtop"]) < eps and abs(p[0]) <= 10 + eps and abs(p[1]) <= 10 + eps)
    l3, nq = nset("N_QBOT", lambda p: abs(p[2] - z["qbot"]) < eps and abs(p[0]) <= 10 + eps and abs(p[1]) <= 10 + eps)
    l4, nc = nset("N_CLAMP", lambda p: abs(p[2] - z["top"]) < eps and abs(p[1]) >= 9.0)
    lines += l1 + l2 + l3 + l4
    lines += ["*INITIAL CONDITIONS,TYPE=TEMPERATURE", "N_BOTTOM,25.", ]
    allids = ",".join  # noqa
    lines += ["*STEP", "*COUPLED TEMPERATURE-DISPLACEMENT,STEADY STATE", "1.,1.", "*BOUNDARY", "N_BOTTOM,1,3,0.",
              "*DFLUX", f"E_HEATER,BF,{q_heater:.6e}", "*FILM"]
    for e, f in film:
        lines.append(f"{e},F{f},{T_amb:.3f},{h * 1e-3:.6e}")
    lines += ["*CLOAD"] + [f"{i},3,{-clamp_N / nc:.6e}" for i in [int(t) for t, p in zip(ntag, X) if abs(p[2] - z['top']) < eps and abs(p[1]) >= 9.0]]
    lines += ["*NODE PRINT,NSET=N_GTOP", "NT,U", "*NODE PRINT,NSET=N_QBOT", "NT,U", "*NODE FILE", "NT,U", "*END STEP"]
    open(path, "w").write("\n".join(lines) + "\n")
    # 초기온도 전 절점 25
    txt = open(path).read().replace("*INITIAL CONDITIONS,TYPE=TEMPERATURE\nN_BOTTOM,25.",
                                     "*NSET,NSET=NALL,GENERATE\n1," + str(int(max(ntag))) + ",1\n*INITIAL CONDITIONS,TYPE=TEMPERATURE\nNALL,25.")
    open(path, "w").write(txt)
    return dict(nodes=len(ntag), elements=sum(len(nd) for b in m["elems"].values() for _, nd in b), film_faces=len(film), n_gtop=ng, n_qbot=nq, n_clamp=nc)

def parse_dat(path):
    txt = open(path).read()
    blocks = re.split(r"\n\s*(temperatures|displacements) \(", txt)
    res = {}
    sec = None
    cur = []
    data = {"T": [], "U": []}
    for line in txt.splitlines():
        if "temperatures for set" in line or "temperatures (" in line:
            sec = "T"; data[sec].append({}); continue
        if "displacements" in line and "for set" in line:
            sec = "U"; data[sec].append({}); continue
        p = line.split()
        if sec and len(p) >= 2 and p[0].isdigit():
            vals = [float(v) for v in p[1:]]
            data[sec][-1][int(p[0])] = vals
    return data

def run_case(cfg, lc, q=None):
    name = f"cell_{cfg.replace('.', '')}_lc{lc:g}"
    m = build_model(cfg, lc, name)
    q0 = q if q is not None else 1.0
    info = write_inp(m, os.path.join(RUN, name + ".inp"), q0)
    t0 = time.time()
    p = subprocess.run(["ccx", "-i", name], cwd=RUN, capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "4"})
    open(os.path.join(RUN, name + ".ccx.log"), "w").write(p.stdout + p.stderr)
    d = parse_dat(os.path.join(RUN, name + ".dat"))
    Tg = np.array([v[0] for v in d["T"][0].values()]); Ug = d["U"][0]; Uq = d["U"][1]
    return m, info, d, time.time() - t0

def evaluate(cfg, lc, q_target=None):
    # 정상 열전도는 발열에 선형이므로, 최조밀 전 단계(조대 메시)에서 단위 발열 해석으로 목표 발열을 구한 뒤
    # 같은 발열을 모든 메시에 적용한다 (메시 수렴 비교 시 동일 하중 유지).
    vol_heater = 30 * 20 * 0.3 if cfg == "1.0" else 44 * 40 * 0.3
    if q_target is None:
        m, info, d, _ = run_case(cfg, lc, q=1.0)
        Tg = np.array([v[0] for v in d["T"][0].values()])
        q_target = (65.0 - 25.0) / (Tg.mean() - 25.0) * 1.0
    m, info, d, wall = run_case(cfg, lc, q=q_target)
    Tg = np.array([v[0] for v in d["T"][0].values()])
    ug = d["U"][0]; uq = d["U"][1]
    # 상대 간극: 같은 (x,y) 위치의 쿼츠 하면 uz − 유리 상면 uz → 노드 좌표로 최근접 매칭
    X = {int(t): p for t, p in zip(m["ntag"], m["X"])}
    gpts = np.array([X[k][:2] for k in ug]); gz = np.array([ug[k][2] for k in ug])
    qpts = np.array([X[k][:2] for k in uq]); qz = np.array([uq[k][2] for k in uq])
    from scipy.spatial import cKDTree
    tr = cKDTree(gpts); dist, idx = tr.query(qpts)
    dgap = (qz - gz[idx])[dist < 0.3] * 1000   # µm
    P_W = q_target * vol_heater / 1000.0   # mW → W
    return dict(config=cfg, lc_mm=lc, nodes=info["nodes"], elements=info["elements"], film_faces=info["film_faces"],
                heater_power_W=round(P_W, 4), T_mean_C=round(Tg.mean(), 4), T_max_C=round(Tg.max(), 4), T_min_C=round(Tg.min(), 4),
                dT_uniformity_C=round(Tg.max() - Tg.min(), 4), gap_change_max_um=round(float(np.abs(dgap).max()), 5),
                gap_change_mean_um=round(float(dgap.mean()), 5), ccx_wall_s=round(wall, 1), q_mW_mm3=q_target)

if __name__ == "__main__":
    rows = []
    for cfg in ("1.0", "2.0"):
        q = None
        for lc in (6.0, 4.0, 2.8):
            r = evaluate(cfg, lc, q); q = r["q_mW_mm3"]; rows.append(r); print(r, flush=True)
    os.makedirs(os.path.join(ROOT, "validation", "results"), exist_ok=True)
    with open(os.path.join(ROOT, "validation", "results", "fea_cell_thermomech.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
