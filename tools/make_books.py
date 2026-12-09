"""설계서 PDF 생성: Mechanical Drawing Book, Electrical Design Book.
본문은 결과 파일(BOM, 넷리스트 역할표, 규칙 검사 JSON, SPICE 검사 CSV, 하네스 표)에서 만든 Markdown 을 tools/md_to_pdf.py 로 PDF 로 바꾸고,
원본 도면·회로도 PDF 를 뒤에 붙인다. 실행: python tools/make_books.py [drawing|electrical|all]"""
import csv, json, os, sys, glob
from pypdf import PdfReader, PdfWriter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from md_to_pdf import convert, ROOT

OUT = os.path.join(ROOT, "docs", "books"); os.makedirs(OUT, exist_ok=True)
DRW = os.path.join(ROOT, "drawings")


def rd(p):
    return list(csv.DictReader(open(os.path.join(ROOT, p), encoding="utf-8-sig")))


def merge(front, extra, dst):
    w = PdfWriter()
    for f in [front] + extra:
        for pg in PdfReader(f).pages: w.add_page(pg)
    w.add_metadata({"/Title": os.path.splitext(os.path.basename(dst))[0], "/Author": "ThermoFlow-EDU 2.0"})
    with open(dst, "wb") as f: w.write(f)
    return len(PdfReader(dst).pages)


DTITLE = {"TF2-D00": "전체 조립도", "TF2-D01": "셀 모듈 조립도", "TF2-D02": "공급부 조립도", "TF2-D03": "제어함 조립도",
          "TF2-C-OPT": "최적 배열 셀 (간극 3종)", "TF2-E01": "배선도 (하네스)"}


def drawing_book():
    bom = {r["part_id"]: r for r in rd("drawings/TF2_BOM.csv")}
    asm = sorted(glob.glob(os.path.join(DRW, "TF2-D0*_*.pdf")))
    parts = sorted(glob.glob(os.path.join(DRW, "TF2-P_*.pdf")))
    extra = [os.path.join(DRW, "TF2-C-OPT_optimized_cell.pdf"), os.path.join(DRW, "TF2-E01_wiring_diagram.pdf")]
    order = asm + parts + [e for e in extra if os.path.exists(e)]
    rows = []; page = 4
    for f in order:
        b = os.path.splitext(os.path.basename(f))[0]
        if b.startswith("TF2-P_"):
            pid = b[len("TF2-P_"):]; r = bom.get(pid, {})
            rows.append((b, pid, r.get("spec", ""), r.get("qty", ""), r.get("make_buy", ""), page))
        else:
            key = b.split("_")[0]
            rows.append((b, "—", DTITLE.get(key, b), "", "", page))
        page += 1
    dxf = sorted(os.path.basename(x) for x in glob.glob(os.path.join(DRW, "*.dxf")))
    md = ["# 1. Drawing Index · 도면 목록", "",
          "도면 번호 규칙: 조립도 TF2-D0n, 부품도 TF2-P_⟨CAD 부품 ID⟩, 셀 도면 TF2-C, 전기 도면 TF2-E. 부품도 번호의 부품 ID 는 CAD 모델(cad/assembly/out/parts/⟨ID⟩.step), BOM 의 part_id, 가상 실험실의 부품 정보와 같다.", "",
          "| 도면 번호 | CAD 부품 ID | 이름·사양 | 수량 | 가공/구매 | 쪽 |", "|---|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} | {p} |" for a, b, c, d, e, p in rows]
    md += ["", ": 도면 목록", "", "# 2. General Notes · 일반 사항", "",
           "| 항목 | 내용 |", "|---|---|", "| 단위 | mm (별도 표기 제외) |", "| 일반 공차 | ISO 2768-m |",
           "| 좌표 원점 | 장비 프레임 좌하단 (조립도), 부품 외형 좌하단 (부품도) |", "| 셀 좌표 | 관찰 영역 20 × 20 mm, 유동 방향 +Y |",
           "| 치수 방식 | 평면 모서리·구멍 중심 좌표 치수, 반복 지름 묶음 표기 (예: 25× Ø1.3) |",
           "| 원본 | cad/assembly/drawings.py 가 CAD 모델에서 자동 생성 |", "", ": 일반 사항", "",
           "# 3. Fabrication Files · 가공 파일", "", "레이저·CNC 가공용 DXF:", ""]
    md += [f"- {x}" for x in dxf]
    md += ["", f"BOM: drawings/TF2_BOM.csv, drawings/TF2_BOM.xlsx ({len(bom)}행, 가공 {sum(r['make_buy'] == '가공' for r in bom.values())}, 구매 {sum(r['make_buy'] == '구매' for r in bom.values())})."]
    front = os.path.join(OUT, "_front_drawing.pdf")
    convert("\n".join(md), front, "ThermoFlow-EDU 2.0 Mechanical Drawing Book", "기계 도면집 · 조립도 4 · 부품도 20 · 셀 도면 · 배선도")
    n = merge(front, order, os.path.join(OUT, "ThermoFlow2_Mechanical_Drawing_Book.pdf")); os.remove(front)
    print("drawing book", n, "pages")


def electrical_book():
    G = os.path.join(ROOT, "electronics", "kicad", "ThermoFlow2_RevG")
    erc = json.load(open(os.path.join(G, "erc_revg_result.json"), encoding="utf-8"))
    io = json.load(open(os.path.join(G, "io_map_rev_g.json"), encoding="utf-8"))
    roles = rd("electronics/kicad/ThermoFlow2_RevG/net_roles_revG.csv")
    harness = rd("drawings/TF2-E01_harness_table.csv")
    spice = rd("validation/results/spice_safety_checks.csv")
    pins = sorted(((n, [x for x in v if x.startswith("U3.")][0]) for n, v in io["nets"].items() if any(x.startswith("U3.") for x in v)), key=lambda t: int(t[1].split(".")[1]))
    role = {r["net"]: r["role"] for r in roles}
    md = ["# 1. System Overview · 시스템 개요", "",
          "제어보드는 Raspberry Pi Pico(U3)를 중심으로 PT100 측정(MAX31865 ×2), 히터 구동(MOSFET), 스테퍼 구동(DRV8825), 냉각 감시(팬 회전·차압), 2채널 가드 감시를 담당한다. 비상정지와 과열 차단은 소프트웨어와 독립된 하드와이어 안전 체인(안전릴레이 PNOZ s4, 접촉기 K1·K2 직렬, 85 °C 온도 리미터)으로 구성한다.", "",
          "![시스템 구성도](docs/report/final/img/f_arch.png){width=92%}", "",
          f"| 항목 | 값 |", "|---|---|", f"| 회로 개정 | Rev G |", f"| 넷 / 부품 / 핀 | {erc['nets']} / {erc['components']} / {erc['pins']} |",
          "| 도구 | KiCad 7.0.11 (회로도·넷리스트 출력), 자체 규칙 검사 스크립트, ngspice |", "", ": 회로 요약", "",
          "# 2. Safety Architecture · 안전 구조", "",
          "1. 비상정지 2채널(2×NC): CH1 → 유량 허가 스위치 → 안전릴레이 S12, CH2 → 85 °C 온도 리미터 → S22.",
          "2. 안전릴레이 출력 13–14, 23–24 가 접촉기 K1·K2 코일을 구동하고, K1·K2 주접점이 직렬로 히터·모터 전원(P24_SAFE)을 공급한다.",
          "3. 리셋 루프(S34)는 K1·K2 미러접점을 거친다. 접점이 용착되면 리셋이 거부된다(EDM).",
          "4. 냉각 팬(P24_FAN)은 차단 중에도 전원을 유지한다.",
          "5. 리셋 중 기본값: 히터 PWM 풀다운(OFF), 모터 드라이버 nEN 풀업(비활성).",
          "6. 가드: 1NC+1NO 역상 2채널(GP9, GP10). 두 채널이 0.1 s 이상 같으면 GUARD_DISCREPANCY. 감시용이며 안전 등급 회로로 인증된 것은 아니다.", "",
          "| 가드 상태 | CH-A (GP9, NC) | CH-B (GP10, NO) | 판정 |", "|---|---|---|---|",
          "| 닫힘 (정상) | 0 V | 3.3 V | 정상 |", "| 열림 | 3.3 V | 0 V | GUARD_OPEN (운전 중) |",
          "| CH-B 지락 | 0 V | 0 V | 불일치 → GUARD_DISCREPANCY |", "| CH-A 단선 | 3.3 V | 3.3 V | 불일치 → GUARD_DISCREPANCY |",
          "| CH-A 지락 후 가드 열림 | 0 V | 0 V | 불일치 → GUARD_DISCREPANCY |", "", ": 2채널 가드 판정표", "",
          "# 3. MCU Pin Map · Pico 핀 배치", "", "| Pico 핀 | 넷 | 역할 |", "|---|---|---|"]
    md += [f"| {p} | {n} | {role.get(n, '')} |" for n, p in pins]
    md += ["", ": Pico 핀 배치 (U3)", "", "# 4. Net List · 넷 역할표", "", "| 넷 | 연결 | 역할 |", "|---|---|---|"]
    md += [f"| {r['net']} | {r['nodes']} | {r['role']} |" for r in roles]
    md += ["", f": 넷 역할표 ({len(roles)} 넷)", "", "# 5. Electrical Rule Check · 회로 규칙 검사", "",
           "KiCad 7 에서 넷리스트를 내보내고 자체 규칙 검사 스크립트(electronics/kicad/electrical_rule_check.py)로 검사했다. KiCad 8 의 공식 ERC(kicad-cli sch erc)는 실행 환경에 KiCad 8 을 설치할 수 없어 수행하지 못했다. 아래 결과는 공식 ERC 결과가 아니다.", "",
           "| 규칙 | 결과 | 내용 |", "|---|---|---|"]
    md += [f"| {r['rule']} | {r['result']} | {r['detail']} |" for r in erc["rules"]]
    md += ["", f": 규칙 검사 결과 (오류 {erc['errors']}, 경고 {erc['warnings']})", "", "변형 회로 시험 (일부러 잘못 배선한 회로가 해당 규칙에서 검출되는지):", "",
           "| 변형 | 걸려야 할 규칙 | 검출 | 판정 |", "|---|---|---|---|"]
    md += [f"| {m['mutation']} | {m['expected_fail']} | {'예' if m['flagged'] else '아니오'} | {'정답' if m['correct'] else '오답'} |" for m in erc["mutation_tests"]]
    md += ["", ": 변형 회로 시험", "", "# 6. Safety Chain Transient Analysis · 안전 체인 과도해석", "",
           "ngspice 로 1.0 회로(Rev D)와 85 °C 리미터·하드와이어 커버 인터록을 넣은 회로(Rev E2)의 안전 체인을 계산했다. Rev F/G 는 같은 비상정지·K1/K2·EDM·리미터 구조를 안전릴레이로 구현했고, 가드는 MCU 감시 입력으로 바꿨다. Rev G 안전 체인에 대한 ngspice 재계산은 하지 않았다.", "",
           "| 회로 | 검사 | 결과 |", "|---|---|---|"]
    md += [f"| Rev {r['rev']} | {r['check']} | {r['result']} |" for r in spice if r["check"] != "샘플 수"]
    md += ["", ": 안전 체인 검사", "", "![안전 체인 과도해석](validation/figures/spice_safety.png){width=88%}", "",
           "# 7. Harness · 배선", "", "| 외부기기 | 단자 | 보드 | 넷 | 전선 | 비고 |", "|---|---|---|---|---|---|"]
    md += [f"| {r['외부기기']} | {r['기기단자']} | {r['보드 커넥터/부품']} | {r['넷']} | {r['전선']} | {r['비고']} |" for r in harness]
    md += ["", ": 하네스 표 (TF2-E01)", "", "# 8. Source Files · 원본 파일", "",
           "| 파일 | 내용 |", "|---|---|",
           "| electronics/kicad/ThermoFlow2_RevG/ThermoFlow2_RevG.kicad_sch | KiCad 회로도 |", "| …/ThermoFlow2_RevG.net | 넷리스트 |",
           "| …/io_map_rev_g.json, net_roles_revG.csv | 설계 입출력 맵, 넷 역할표 |", "| …/erc_revg_result.json | 규칙 검사 결과 |",
           "| electronics/kicad/generate_control_schematic.py | 회로도 생성 스크립트 (Rev F/G) |", "| electronics/kicad/electrical_rule_check.py | 규칙 검사 스크립트 |",
           "| electronics/spice/*.cir, gen_safety.py | ngspice 안전 체인 모델 |", "", ": 원본 파일", "",
           "뒤에 Rev G 회로도와 배선도 TF2-E01 을 붙였다."]
    front = os.path.join(OUT, "_front_elec.pdf")
    convert("\n".join(md), front, "ThermoFlow-EDU 2.0 Electrical Design Book", "전기 설계서 · 회로 Rev G · 규칙 검사 · 안전 체인 · 배선")
    n = merge(front, [os.path.join(G, "ThermoFlow2_RevG_schematic.pdf"), os.path.join(DRW, "TF2-E01_wiring_diagram.pdf")],
              os.path.join(OUT, "ThermoFlow2_Electrical_Design_Book.pdf")); os.remove(front)
    print("electrical book", n, "pages")


def fnum(v, nd=3):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return v if v not in (None, "", "nan") else "—"
    if x != x: return "—"
    if abs(x) >= 1000 or x == int(x) and abs(x) < 1e6: return f"{x:.0f}" if x == int(x) else f"{x:.1f}"
    if abs(x) < 1e-3 and x != 0: return f"{x:.1e}"
    return f"{x:.{nd}g}" if abs(x) < 1 else f"{x:.{nd}f}".rstrip("0").rstrip(".")


def table(path, cols, cap, where=None, nd=3):
    """CSV → Markdown 표. cols: [(열 이름, 머리글)]."""
    rows = rd(path)
    if where: rows = [r for r in rows if where(r)]
    md = ["| " + " | ".join(h for _, h in cols) + " |", "|" + "---|" * len(cols)]
    TEXT = {"version", "controller", "supply_hw", "geometry", "rev", "split", "label", "case", "mode", "cell", "array", "study", "cond", "method", "quantity", "note",
            "tag", "condition", "kind", "fan_case", "step", "config", "best_label", "completed", "new_detected", "composite_detected", "composite_root_ok"}
    md += ["| " + " | ".join((r.get(c, "") or "—") if c in TEXT else fnum(r.get(c, ""), nd) for c, _ in cols) + " |" for r in rows]
    return md + ["", f": {cap}", ""]


def analysis_book():
    V = "validation/results/"
    md = ["# 1. Scope · 범위", "",
          "이 책은 ThermoFlow-EDU 2.0 설계에 쓴 공학 해석을 모은 것이다. 모든 해석은 설계 단계의 축소 모델이며, 실물 시험으로 검증한 값이 아니다. 유동은 자체 구현한 2D Hele-Shaw 해석기, 구조·열은 CalculiX 를 쓴 단순화 형상 해석, 회로는 ngspice 과도해석이다. 상용 FEA/CFD 수준의 형상·물성 상세도를 갖춘 해석으로 보지 않는다.", "",
          "| 구분 | 의미 |", "|---|---|", "| 설계값 | 도면·사양으로 정한 값 |", "| 가정값 | 문헌·카탈로그 기반 입력 |",
          "| 목표값 | 요구사항 수치 |", "| 계산값 | 아래 해석의 출력 |", "", ": 값의 구분", "",
          "| 해석 | 도구 | 원본 스크립트 | 결과 파일 |", "|---|---|---|---|",
          "| 수지 점도·표면장력 | 물성식 | src/thermoflow/fluid.py | fluid_viscosity.csv |",
          "| 모세관 유동 (2D) | 자체 Hele-Shaw 해석기 | src/thermoflow/hs2d.py, validation/scripts/flow_*.py | flow_*.csv |",
          "| 셀 열 해석 | CalculiX (열전도) | analysis/thermal/ | fea_cell_thermal_cases.csv, fea_cell_thermomech.csv |",
          "| 셀 구조 해석 (접촉) | CalculiX (접촉) | analysis/structural/ | fea_contact*.csv, fea_gap_sign_decomposition.csv |",
          "| 공급 모터 토크 | 해석식 | validation/scripts/hardware_motor_enclosure_check.py | hw_motor_torque_points.csv |",
          "| 제어함 냉각 | 에너지 수지 | 같은 스크립트 | hw_enclosure_*.csv |",
          "| 안전 체인 과도해석 | ngspice | electronics/spice/ | spice_safety_checks.csv |", "", ": 해석 목록", "",
          "# 2. Material and Fluid Properties · 물성", "",
          "수지 점도는 온도의 지수함수(Arrhenius 형), 표면장력은 온도의 일차식으로 둔 가정값이다. 접촉각 θ 와 함께 모세관 압력 2γcosθ/h 를 만든다.", ""]
    md += table(V + "fluid_viscosity.csv", [("T_C", "온도 [°C]"), ("mu_Pas", "점도 μ [Pa·s]"), ("gamma_Nm", "표면장력 γ [N/m]")], "수지 물성 (가정값)", nd=4)
    md += ["# 3. Capillary Flow · 모세관 유동", "", "## 3.1 Model", "",
           "간극 h 의 평판 사이 흐름을 Hele-Shaw 근사(깊이 평균 속도 u = −h²/12μ ∇p)로 풀고, 유체 영역은 셀별 충전률 f 로 추적한다. 부분 높이 범프 위는 국부 간극 h − h_b 로 흐르게 하고 셀 사이 컨덕턴스는 조화평균으로 잇는다. 선단의 모세관 압력 −2γcosθ/h 를 경계 조건으로 두고, 접촉각에는 공간 분산(σ 6°)을 준다. 출구와 끊긴 미충전 영역은 보이드로 판정한다. 공급부(개방 저장부)와 결합해 저장 유량이 부족하면 선단 진행이 공급량으로 제한된다.", "",
           "## 3.2 Verification", ""]
    md += table(V + "flow_model_verification.csv", [("study", "검증 항목"), ("cell", "셀"), ("df_max", "Δf 상한"), ("dx_mm", "격자 [mm]"), ("t_fill_s", "충전 시간 [s]"),
                                                     ("t_analytic_s", "해석해 [s]"), ("rel_diff", "상대 차이"), ("solver_mass_err", "질량 오차"), ("coupled_volume_err_pct", "결합 체적 오차 [%]")], "유동 해석기 검증")
    md += ["![유동 해석기 검증](validation/figures/flow_model_verification.png){width=86%}", "", "## 3.3 Grid Convergence", ""]
    md += table(V + "flow_grid_convergence.csv", [("array", "배열"), ("dx_mm", "격자 [mm]"), ("df_max", "Δf 상한"), ("t_complete_s", "충전 시간 [s]"), ("void_pct", "보이드 [%]"), ("steps", "스텝"), ("mass_err", "질량 오차")], "격자 수렴")
    md += table(V + "flow_gci.csv", [("array", "배열"), ("f_coarse", "거친"), ("f_mid", "중간"), ("f_fine", "조밀"), ("observed_order", "관측 차수"), ("GCI_fine_pct", "GCI [%]")], "충전 시간의 격자 수렴 지수 (GCI)")
    md += ["## 3.4 Nine Standard Cells", ""]
    md += table(V + "flow_9cells.csv", [("cell", "셀"), ("T_C", "온도 [°C]"), ("n_bumps", "범프 수"), ("t_complete_2D_s", "2D 충전 [s]"), ("t_1D_homog_s", "1D 균질 [s]"), ("void_pct", "보이드 [%]"), ("skew_mid_mm", "선단 기울기 [mm]")], "표준 셀 9종 유동 결과")
    md += ["![표준 셀 유동](validation/figures/flow_9cells.png){width=88%}", "", "## 3.5 Effect of Thermal Gap Change", "",
           "구조 해석의 간극 변화가 충전 시간에 주는 영향은 평행판 이론(t ∝ 1/h)으로 계산했다. 최악의 경우에도 1 % 미만이다.", ""]
    md += table(V + "flow_gap_deformation_effect.csv", [("gap_um", "간극 [µm]"), ("T_C", "온도 [°C]"), ("dgap_min_um", "간극 변화 최소 [µm]"), ("dgap_max_um", "최대 [µm]"), ("fill_time_change_pct_worst", "충전 시간 변화 [%]")], "열변형에 의한 충전 시간 변화")
    md += ["# 4. Thermal Analysis · 열 해석", "", "## 4.1 Cell Holding Power and Uniformity", "",
           "단열재(mica)–히터–확산판–기판 적층의 정상 열전도를 CalculiX 로 풀었다. 외기 대류계수 h 와 외기 온도, 설정 온도, mica 두께를 바꿔 유지 전력과 관찰 영역 온도 균일도를 구했다.", ""]
    md += table(V + "fea_cell_thermal_cases.csv", [("mica_mm", "mica [mm]"), ("T_set_C", "설정 [°C]"), ("T_amb_C", "외기 [°C]"), ("h_W_m2K", "h [W/m²K]"), ("condition", "조건"), ("P_hold_W", "유지 전력 [W]"), ("headroom_pct", "여유 [%]"), ("dT_uniformity_C", "균일도 [°C]")], "셀 열 해석 10케이스 (히터 30 W 대비 여유)")
    md += ["## 4.2 1.0 Cell (Reference)", "", "선행 모델의 소형 히터·확산판 없는 셀은 관찰 영역 온도차가 약 8.4 °C 로 계산됐다. 아래 열·구조 연성 결과의 간극 변화 값은 격자 수렴이 확인되지 않아 설계 판단에 쓰지 않았다.", ""]
    md += table(V + "fea_cell_thermomech.csv", [("config", "모델"), ("lc_mm", "요소 크기 [mm]"), ("nodes", "절점"), ("T_mean_C", "평균 [°C]"), ("dT_uniformity_C", "균일도 [°C]"), ("gap_change_mean_um", "간극 변화 평균 [µm]")], "1.0 셀 열·구조 연성 (간극 변화는 미수렴)")
    md += ["## 4.3 Control Enclosure Cooling", ""]
    md += table(V + "hw_enclosure_energy_check.csv", [("ambient_C", "외기 [°C]"), ("load_W", "발열 [W]"), ("fan_case", "팬 조건"), ("flow_L_s", "유량 [L/s]"), ("exhaust_design_C", "배기 설계식 [°C]"), ("exhaust_energy_balance_C", "에너지 수지 [°C]"), ("max_design_C", "내부 최고 [°C]")], "제어함 냉각 계산")
    md += table(V + "hw_enclosure_fanfail.csv", [("ambient_C", "외기 [°C]"), ("load_W", "발열 [W]"), ("steady_inside_fanfail_C", "팬 정지 정상 온도 [°C]"), ("tau_s", "시정수 [s]"), ("t_to_50C_s", "50 °C 도달")], "팬 정지 시 제어함 온도")
    md += ["# 5. Structural Analysis · 구조 해석", "", "## 5.1 Contact Model", "",
           "석영 상판–PET 스페이서–유리 기판 적층을 1/4 대칭 모델(C3D8I 요소)로 두고, 층 사이를 마찰 없는 접촉 또는 접합으로 모델링했다. 클램프 하중 6 N 과 균일 온도 25/45/65 °C 를 넣었다. 온도 상승에 따른 관찰 영역 간극 변화와 응력을 계산했다.", ""]
    md += table(V + "fea_contact.csv", [("tag", "케이스"), ("nodes", "절점"), ("dgap_center_um", "중앙 간극 변화 [µm]"), ("dgap_roi_mean_um", "영역 평균 [µm]"), ("vm_max_quartz_MPa", "석영 응력 [MPa]"), ("vm_max_glass_MPa", "유리 응력 [MPa]"), ("contact_p_max_MPa", "접촉압 [MPa]")], "접촉·접합 해석", nd=3)
    md += ["## 5.2 Mesh Convergence", ""]
    md += table(V + "fea_contact_gci.csv", [("mode", "모델"), ("quantity", "물리량"), ("coarse_1mm", "1 mm"), ("medium_0_667mm", "0.667 mm"), ("fine_0_444mm", "0.444 mm"), ("order_p", "차수"), ("GCI_fine_pct", "GCI [%]"), ("note", "비고")], "구조 해석 격자 수렴")
    md += ["## 5.3 Sign of Gap Change", "", "간극 변화의 부호가 무엇으로 정해지는지 보기 위해 물성 하나씩을 바꿔 계산했다. 스페이서(PET)의 열팽창이 간극을 넓히는 주 원인이고, 상판 재질과 경계 조건이 크기를 바꾼다.", ""]
    md += table(V + "fea_gap_sign_decomposition.csv", [("gap_um", "간극 [µm]"), ("case", "케이스"), ("mode", "모델"), ("dgap_center_um", "중앙 [µm]"), ("dgap_roi_mean_um", "영역 평균 [µm]"), ("free_spacer_growth_um", "자유 팽창 [µm]")], "간극 변화 부호 분해")
    md += ["![구조 해석](validation/figures/fea_contact.png){width=86%}", "",
           "# 6. Supply Drive · 공급 구동", "", "리드스크루(1 mm 리드)–스테퍼(1/16 마이크로스텝) 구동의 필요 토크를 시린지 마찰과 유체 저항으로 계산했다.", ""]
    md += table(V + "hw_motor_torque_points.csv", [("case", "조건"), ("plunger_mm_s", "플런저 [mm/s]"), ("motor_rpm", "모터 [rpm]"), ("T_avail_Nm", "가용 토크 [N·m]"), ("T_req_design_Nm", "설계 필요 토크 [N·m]"), ("SF_design", "안전율")], "공급 모터 토크", nd=4)
    md += ["![모터·제어함](validation/figures/hw_motor_enclosure.png){width=86%}", "",
           "# 7. Safety Chain Transient · 안전 체인 과도해석", "", "ngspice 로 Rev D(1.0)와 Rev E2 안전 체인을 계산했다. Rev F/G 의 안전릴레이 구성은 다시 계산하지 않았다 (전기 설계서 6장).", ""]
    md += table(V + "spice_safety_checks.csv", [("rev", "회로"), ("check", "검사"), ("result", "결과")], "안전 체인 검사", where=lambda r: r["check"] != "샘플 수")
    md += ["# 8. Limitations · 한계", "",
           "- 유동: 2D 깊이 평균 모델이며 범프 주위 3D 메니스커스, 접촉각 이력, 벽면 미끄럼은 다루지 않는다.",
           "- 열: 정상 상태 열전도와 일정한 대류계수 가정. 복사·접촉 열저항은 단순화했다.",
           "- 구조: 1/4 대칭 단순화 형상, 균일 온도. 접합 모서리 응력은 특이점이라 격자에 따라 커지므로 응력 값은 참고용이다.",
           "- 회로: Rev G 안전 체인은 과도해석을 다시 하지 않았다.",
           "- 모든 해석 결과는 실물 측정으로 검증되지 않았다."]
    front = os.path.join(OUT, "ThermoFlow2_Engineering_Analysis.pdf")
    n = convert("\n".join(md), front, "ThermoFlow-EDU 2.0 Engineering Analysis", "공학 해석서 · 유동 · 열 · 구조 · 구동 · 안전 체인")
    print("analysis book", n, "pages")


VTESTS = [  # (번호, 시험, 스크립트, 원시 데이터, 요약, 그림, 로그)
    ("V01", "온도 제어 (1.0 / 2.0 초기안 / 2.0)", "temperature_supply_control.py", "control_midterm_temperature.csv", "control_midterm_temperature.csv", "control_midterm_temperature.png", "run_control_midterm.log"),
    ("V02", "정밀 공급 (첫 토출, 누적 오차)", "temperature_supply_control.py", "control_midterm_supply.csv", "control_midterm_supply.csv", "control_midterm_supply.png", "run_control_midterm.log"),
    ("V03", "유동 해석기 검증 (해석해·시간 간격·결합 체적)", "flow_model_verification.py", "flow_model_verification.csv", "flow_model_verification.csv", "flow_model_verification.png", "flow_model_verification.log"),
    ("V04", "표준 셀 9종 유동, 격자 수렴", "flow_cells_9types.py", "flow_9cells.csv, flow_grid_convergence.csv", "flow_gci.csv", "flow_9cells.png", "run_flow.log"),
    ("V05", "영상 선단 추적 (조건 8종 × 셀)", "vision_tracking_validation.py", "vision2_tracking.csv", "vision2_tracking_summary.csv", "vision_tracking_compare.png", "run_vision2.log"),
    ("V06", "보이드 분류", "vision_class_metrics.py", "vision2_voids_frames.csv", "vision2_void_summary.csv", "vision_confusion_matrix.png", "vision_class_metrics.log"),
    ("V07", "영상 기반 점도 보정", "vision_viscosity_calibration.py", "mu_calibration.csv", "mu_calibration.csv", "mu_calibration.png", "run_mu_calibration.log"),
    ("V08", "고장 주입 42 시나리오", "safety_fault_injection.py", "safety_v2_sil.csv", "safety_v2_summary.csv", "safety_F03_reset_held.png", "run_safety_v2.log"),
    ("V09", "범프 배열 최적화·공정 추천", "bump_optimization_and_recommendation.py", "opt_bump_array.csv, recommend_all.csv", "opt_bump_best.json, recommend_result.json", "opt_pareto.png", "run_optimize.log"),
    ("V10", "최적화 재검증 (조밀 격자, 독립 시드)", "optimization_verification.py", "opt_reverification.csv", "recommend_independent_check.csv", "opt_pareto.png", "optimization_verification.log"),
    ("V11", "통합 시험 24 조건", "integrated_24_conditions.py, integrated_24_summary.py", "integrated_24.csv", "integrated_24_summary_common.csv", "integrated_24.png", "run_integrated_24.log"),
    ("V12", "기여도 분석 (ablation)", "integrated_ablation.py", "integrated_ablation_all.csv", "integrated_ablation_summary.csv", "integrated_ablation.png", "integrated_ablation.log"),
    ("V13", "하드웨어 계산 (모터·제어함)", "hardware_motor_enclosure_check.py", "hw_*.csv", "hw_*.csv", "hw_motor_enclosure.png", "run_hw_checks.log"),
    ("V14", "Python–브라우저 모델 일치", "tests/test_js_parity.py", "js_python_parity.csv", "js_python_parity.csv", "—", "pytest.log"),
]


def validation_report():
    V = "validation/results/"
    import re
    pyt = open(os.path.join(ROOT, "validation", "logs", "pytest.log"), encoding="utf-8", errors="replace").read()
    m = re.findall(r"=+ (\d+) passed(?:, (\d+) failed)?[^=]*in ([\d.]+)s", pyt)
    passed, failed = (m[-1][0], m[-1][1] or "0") if m else ("?", "?")
    tests = re.findall(r"^(tests/\S+)::(\S+) (PASSED|FAILED)", pyt, re.M)
    md = ["# 1. Validation Framework · 검증 체계", "",
          "모든 수치 결과는 validation/scripts 의 스크립트로 다시 만들 수 있다. 스크립트는 원시 데이터(Raw_Data)를 쓰고, 요약 표(Summary_Data)와 그림(Figures), 실행 로그(Execution_Logs)를 함께 남긴다. 모든 결과는 시뮬레이션 값이며 실물 시험 결과가 아니다.", "",
          "| 폴더 | 내용 |", "|---|---|", "| Test_Code | validation/scripts/*.py, tests/*.py |", "| Raw_Data | 케이스별 결과 CSV |",
          "| Summary_Data | 요약 CSV·JSON |", "| Figures | 결과 그림 PNG |", "| Execution_Logs | 실행 로그 (Python 버전·시각 포함) |", "", ": 검증 산출물 구성", "",
          "# 2. Test Index · 시험 목록", "", "| 번호 | 시험 | 스크립트 | 원시 데이터 | 요약 | 그림 | 로그 |", "|---|---|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} | {e} | {f} | {g} |" for a, b, c, d, e, f, g in VTESTS]
    md += ["", f": 시험 목록 ({len(VTESTS)}건)", "", "# 3. Unit and Regression Tests · 단위·회귀 시험", "",
           f"pytest {int(passed) + int(failed)}건 중 {passed}건 통과, {failed}건 실패.", "", "| 파일 | 시험 | 결과 |", "|---|---|---|"]
    md += [f"| {a} | {b} | {c} |" for a, b, c in tests]
    md += ["", ": pytest 결과", "", "# 4. Temperature Control · 온도 제어 (V01)", ""]
    md += table(V + "control_midterm_temperature.csv", [("controller", "제어기"), ("scenario", "시나리오"), ("settle_s", "정착 [s]"), ("settle_0p2_s", "±0.2 °C 정착 [s]"), ("overshoot_C", "오버슈트 [°C]"),
                                                         ("ripple_pp_C", "리플 [°C]"), ("loss_max_dev_C", "외란 최대 편차 [°C]"), ("recovery_0p2_s", "복귀 [s]")], "온도 제어 결과", nd=3)
    md += ["![온도 제어](validation/figures/control_midterm_temperature.png){width=86%}", "", "# 5. Precision Dispensing · 정밀 공급 (V02)", ""]
    md += table(V + "control_midterm_supply.csv", [("version", "버전"), ("q_uL_min", "유량 [µL/min]"), ("first_delivery_s", "첫 토출 [s]"), ("max_60s_err_pct", "60 s 최대 오차 [%]"), ("over_delivery_uL", "과토출 [µL]"), ("over_delivery_pct", "과토출 [%]")], "정밀 공급 결과")
    md += ["![정밀 공급](validation/figures/control_midterm_supply.png){width=86%}", "", "# 6. Flow Model · 유동 모델 (V03–V04)", ""]
    md += table(V + "flow_model_verification.csv", [("study", "항목"), ("cell", "셀"), ("df_max", "Δf 상한"), ("dx_mm", "격자 [mm]"), ("t_fill_s", "충전 [s]"), ("t_analytic_s", "해석해 [s]"), ("rel_diff", "상대 차이"), ("coupled_volume_err_pct", "결합 체적 오차 [%]")], "유동 해석기 검증")
    md += table(V + "flow_9cells.csv", [("cell", "셀"), ("T_C", "온도 [°C]"), ("t_complete_2D_s", "2D 충전 [s]"), ("t_1D_homog_s", "1D [s]"), ("void_pct", "보이드 [%]")], "표준 셀 9종")
    md += ["# 7. Vision · 영상 (V05–V07)", ""]
    md += table(V + "vision2_tracking_summary.csv", [("split", "구분"), ("cond", "조건"), ("v1_output_pct", "1.0 출력 [%]"), ("v1_MAE_mm", "1.0 MAE [mm]"), ("v2_output_pct", "2.0 출력 [%]"), ("v2_MAE_mm", "2.0 MAE [mm]"), ("v2_wrong_gt1mm", "2.0 오출력")], "선단 추적 (조정용 tune / 처음 쓰는 검증용 valid_new 분리)")
    md += table(V + "vision2_void_summary.csv", [("split", "구분"), ("method", "방법"), ("frames", "프레임"), ("pixel_precision", "화소 정밀도"), ("pixel_recall", "화소 재현율"), ("pixel_F1", "F1"), ("obj_precision", "객체 정밀도"), ("obj_recall", "객체 재현율")], "보이드 검출")
    md += table(V + "mu_calibration.csv", [("step", "단계"), ("cond", "조건"), ("cell", "셀"), ("T_C", "온도 [°C]"), ("k_hat", "보정 계수"), ("err_uncal_pct", "보정 전 오차 [%]"), ("err_cal_pct", "보정 후 오차 [%]"), ("note", "비고")], "점도 보정")
    md += ["# 8. Safety · 고장 주입 (V08)", ""]
    md += table(V + "safety_v2_summary.csv", [("version", "버전"), ("old20_detected", "기존 20 검출"), ("new_detected", "신규 14 검출"), ("composite_detected", "복합 8 검출"), ("composite_root_ok", "근본 원인 정답"), ("outputs_off_all", "출력 차단"), ("auto_restart_any", "자동 재시작")], "고장 주입 요약")
    md += ["# 9. Optimization and Recommendation · 최적화·추천 (V09–V10)", ""]
    md += table(V + "opt_reverification.csv", [("label", "설계"), ("dx_mm", "격자 [mm]"), ("t_fill_s", "충전 [s]"), ("void_pct", "보이드 [%]"), ("search_t_fill_s", "탐색 시 충전 [s]"), ("search_void_pct", "탐색 시 보이드 [%]")], "최적 설계 조밀 격자 재검증")
    md += table(V + "recommend_independent_check.csv", [("seed", "시드"), ("t_fill_s", "충전 [s]"), ("void_pct", "보이드 [%]")], "추천 조건 독립 시드 확인")
    md += ["# 10. Integrated Test · 통합 시험 (V11–V12)", ""]
    md += table(V + "integrated_24_summary_common.csv", [("mode", "모드"), ("completed", "완료"), ("n_common", "공통 조건 수"), ("mean_fill_common_s", "평균 충전 [s]"), ("mean_cycle_common_s", "평균 사이클 [s]"), ("mean_void_common_pct", "평균 보이드 [%]")], "통합 24조건 (공통 완료 조건 평균)")
    md += ["![통합 시험](validation/figures/integrated_24.png){width=86%}", ""]
    md += table(V + "integrated_ablation_summary.csv", [("geometry", "셀"), ("supply_hw", "공급부"), ("feedback", "공급 피드백"), ("controller", "온도 제어"), ("completed", "완료"), ("mean_cycle_done_s", "평균 사이클 [s]"), ("mean_void_pct", "보이드 [%]"), ("mean_energy_Wh", "에너지 [Wh]")], "기여도 분석")
    md += ["# 11. Python–Browser Equivalence · 모델 일치 (V14)", ""]
    md += table(V + "js_python_parity.csv", [("kind", "모델"), ("case", "케이스"), ("python", "Python"), ("js", "브라우저"), ("rel_diff", "상대 차이")], "Python 과 브라우저 시뮬레이터의 같은 입력 결과", nd=5)
    md += ["# 12. Limitations · 한계", "", "- 모든 결과는 모델 계산값이며 실물 장비로 확인하지 않았다.",
           "- 영상 시험의 프레임은 합성 영상이다 (실제 카메라 촬영 아님).", "- 고장 주입은 소프트웨어 감시기(SIL) 수준 시험이며 안전 인증 시험이 아니다."]
    out = os.path.join(OUT, "ThermoFlow2_Validation_Report.pdf")
    n = convert("\n".join(md), out, "ThermoFlow-EDU 2.0 Validation Report", f"검증 보고서 · 시험 {len(VTESTS)}건 · pytest {passed}건 통과")
    print("validation report", n, "pages")



def algo_books():
    import re as _re
    spec = [("ThermoFlow2_Control.pdf", "ThermoFlow-EDU 2.0 Control", "제어 설계서 · 온도 제어 · 정밀 공급 · 안전 감시",
             [("## 5.2 ", "## 5.4 "), ("## 5.6 ", "## 5.7 ")]),
            ("ThermoFlow2_Vision.pdf", "ThermoFlow-EDU 2.0 Vision", "영상 설계서 · 선단 추적 · 보이드 분류 · 점도 보정", [("## 5.4 ", "## 5.6 ")]),
            ("ThermoFlow2_Optimization.pdf", "ThermoFlow-EDU 2.0 Optimization", "최적화 설계서 · 범프 배열 · 공정 조건 추천", [("## 5.7 ", "\n# 6. "), ("## 8.4 ", "## 8.5 ")])]
    sys.path.insert(0, os.path.join(ROOT, "docs", "report", "final"))
    import build
    src = build.filled_md().replace("![@F ", "![").replace(": @T ", ": ")
    src = _re.sub(r"\]\(#ref-\d+\)", "]", src)
    for fn, title, sub, parts in spec:
        md = []
        for a, b in parts:
            i = src.index(a); j = src.index(b, i)
            md.append(_re.sub(r"^## ", "# ", src[i:j], count=1))
        md.append("\n# Source Code · 코드\n\n코드 사본은 이 폴더의 code_snapshot/, 원본과 변경 이력은 GitHub 저장소(https://github.com/lkj060510-web/ThermoFlow-EDU-2.0)에 있다. 수치는 모두 시뮬레이션값이다.")
        n = convert("\n\n".join(md), os.path.join(OUT, fn), title, sub)
        print(fn, n, "pages")



def lab_manual():
    md = open(os.path.join(ROOT, "docs", "manual", "ThermoFlow2_Laboratory_Manual.md"), encoding="utf-8").read()
    n = convert(md, os.path.join(ROOT, "docs", "manual", "ThermoFlow2_Laboratory_Manual.pdf"), "ThermoFlow-EDU 2.0 Laboratory Manual",
                "실습 매뉴얼 · 장비 이해 · 기본 조작 · 학생 실험 · 고장 대응")
    print("lab manual", n, "pages")


if __name__ == "__main__":
    w = sys.argv[1] if len(sys.argv) > 1 else "all"
    if w in ("drawing", "all"): drawing_book()
    if w in ("electrical", "all"): electrical_book()
    if w in ("analysis", "all"): analysis_book()
    if w in ("validation", "all"): validation_report()
    if w in ("algo", "all"): algo_books()
    if w in ("manual", "all"): lab_manual()
