"""KiCad 7 회로도 Rev F 생성 — Codex 인수 자료 io_map_rev_f.json 의 넷 55개 · 부품 41개를 그대로 회로도로 만든다.
심볼: 부품마다 Codex 핀 이름(예: K3.S12, K1.1L1)을 핀 번호로 갖는 사각형 심볼을 회로도 안에 정의(lib_symbols 내장).
연결: 핀 끝점에 넷 라벨. 이후 kicad-cli 로 넷리스트·PDF 를 만들고 erc_revf.py 로 검사한다.
실행: python kicad/gen_revf.py"""
import os, sys, uuid, json, csv, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from sexp import dump, Q
IO = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/electronics/io_map_rev_f.json")))
NET_ROLES_REF = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/electronics/net_roles.json")))
D = os.path.join(HERE, "ThermoFlow2_RevF"); os.makedirs(D, exist_ok=True)
VAL = dict(J1="24V_IN", F1="Fuse 2A", U1="Reverse/surge protect", D1="TVS 33V", F2="Fuse coil 0.5A", F3="Fuse heater 3A", F4="Fuse motor 2A", F5="Fuse fan 0.5A",
           U2="Buck 24->5V", U3="Raspberry Pi Pico", U4="Heater MOSFET", H1="Heater 24V", U5="DRV8825", J2="Stepper motor", U6="MAX31865 #0", U7="MAX31865 #1",
           J3="PT100 #0 (4-wire)", J4="PT100 #1 (4-wire)", U8="LED driver", U9="Diff. pressure (cooling)", J6="Fan 24V tach", R1="10k", R2="10k", R3="10k", R4="10k",
           R5="4k7", R6="4k7", R7="10k", R8="1k", C1="100u/35V", C2="10u", C3="100n", S1="E-STOP 2xNC", PS1="Supply pressure switch NC", KT1="Temp. limiter (PT100)",
           J7="Limiter PT100", K3="PNOZ s4 safety relay", K1="LC1D09BD K1", K2="LC1D09BD K2", S3="RESET pushbutton", J8="Guard dry contact")
SRC = {("J1", "1"), ("U1", "3"), ("U2", "3"), ("U3", "36")}           # 전원 출력 핀 (power_out)
pins = {}
for net, nodes in IO["nets"].items():
    for n in nodes:
        r, p = n.split(".", 1); pins.setdefault(r, []).append((p, net))
U = lambda: Q(str(uuid.uuid4())); ROOT_UUID = str(uuid.uuid4())
def symdef(ref, plist):
    n = len(plist); half = (n + 1) // 2; h = max(half, 1) * 2.54 + 2.54
    body = ["symbol", Q(f"{ref}_0_1"), ["rectangle", ["start", -10.16, h / 2], ["end", 10.16, -h / 2], ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]]
    pl = ["symbol", Q(f"{ref}_1_1")]; geo = []
    for i, (p, net) in enumerate(plist):
        left = i < half; k = i if left else i - half
        y = h / 2 - 2.54 - k * 2.54; x = -12.7 if left else 12.7
        et = "power_out" if (ref, p) in SRC else "passive"
        pl.append(["pin", et, "line", ["at", x, y, 0 if left else 180], ["length", 2.54],
                   ["name", Q(p), ["effects", ["font", ["size", 1.0, 1.0]]]], ["number", Q(p), ["effects", ["font", ["size", 1.0, 1.0]]]]])
        geo.append((p, net, x, y))
    s = ["symbol", Q(f"TF:{ref}"), ["in_bom", "yes"], ["on_board", "yes"],
         ["property", Q("Reference"), Q(ref), ["at", 0, h / 2 + 1.5, 0], ["effects", ["font", ["size", 1.27, 1.27]]]],
         ["property", Q("Value"), Q(VAL.get(ref, ref)), ["at", 0, -h / 2 - 1.5, 0], ["effects", ["font", ["size", 1.0, 1.0]]]],
         ["property", Q("Footprint"), Q(""), ["at", 0, 0, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]],
         ["property", Q("Datasheet"), Q(""), ["at", 0, 0, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]], body, pl]
    return s, geo, h
ORDER = [["J1", "F1", "U1", "D1", "U2", "F2", "F5", "J6"], ["S1", "PS1", "KT1", "J7", "K3", "S3", "K1", "K2"],
         ["F3", "F4", "U4", "H1", "R3", "C1", "U5", "J2"], ["U3", "R1", "R2", "R4", "R5", "R6", "U9", "U8"], ["U6", "U7", "J3", "J4", "C2", "R7", "R8", "C3", "J8"]]
assert sorted(sum(ORDER, [])) == sorted(pins), set(pins) ^ set(sum(ORDER, []))
libs, items = [], []
y0 = 30.48
for row in ORDER:
    rowh = 0
    for ci, ref in enumerate(row):
        plist = sorted(pins[ref], key=lambda t: (len(t[0]), t[0]))
        s, geo, h = symdef(ref, plist); libs.append(s)
        X = 30.48 + ci * 60.96; Y = round((y0 + h / 2) / 1.27) * 1.27
        sym = ["symbol", ["lib_id", Q(f"TF:{ref}")], ["at", X, Y, 0], ["unit", 1], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", U()],
               ["property", Q("Reference"), Q(ref), ["at", X, Y - h / 2 - 1.5, 0], ["effects", ["font", ["size", 1.27, 1.27]]]],
               ["property", Q("Value"), Q(VAL.get(ref, ref)), ["at", X, Y + h / 2 + 1.5, 0], ["effects", ["font", ["size", 1.0, 1.0]]]],
               ["property", Q("Footprint"), Q(""), ["at", X, Y, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]],
               ["property", Q("Datasheet"), Q(""), ["at", X, Y, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]]]
        for p, net, x, y in geo: sym.append(["pin", Q(p), ["uuid", U()]])
        sym.append(["instances", ["project", Q("ThermoFlow2_RevF"), ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]])
        items.append(sym)
        for p, net, x, y in geo:
            px, py = X + x, Y - y
            items.append(["label", Q(net), ["at", round(px, 4), round(py, 4), 180 if x < 0 else 0], ["fields_autoplaced"],
                          ["effects", ["font", ["size", 1.0, 1.0]], ["justify", "right" if x < 0 else "left", "bottom"]], ["uuid", U()]])
        rowh = max(rowh, h)
    y0 += rowh + 15.24
title = ["title_block", ["title", Q("ThermoFlow-EDU 2.0 Control Rev F (from Codex io_map_rev_f)")], ["date", Q("2026-12-09")], ["rev", Q("F")],
         ["comment", 1, Q("Nets/pins exactly as Codex io_map_rev_f.json (55 nets, 41 refs). Symbols are generic boxes with vendor pin names.")],
         ["comment", 2, Q("Prototype for review - not built, not safety-certified. GUARD (GP9) is monitoring only, not safety-rated.")]]
sch = ["kicad_sch", ["version", 20230121], ["generator", "eeschema"], ["uuid", Q(ROOT_UUID)], ["paper", Q("A2")], title, ["lib_symbols"] + libs] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
SCH = os.path.join(D, "ThermoFlow2_RevF.kicad_sch")
open(SCH, "w", encoding="utf-8").write(dump(sch) + "\n")
open(os.path.join(D, "ThermoFlow2_RevF.kicad_pro"), "w").write(json.dumps({"meta": {"filename": "ThermoFlow2_RevF.kicad_pro", "version": 1}, "schematic": {"drawing": {}}}))
print("schematic written:", SCH, "symbols", len(libs), "items", len(items))
# 넷 역할표 (Codex 15개 + Claude 추가 40개, 출처 구분)
ADD = dict(VIN="24 V DC input (J1)", BUS_FUSED="Input after F1", P24_ALWAYS="Unswitched 24 V after protection (fan, coil supply, logic buck)", P24_COIL="Fused supply for safety relay / limiter coils",
           P24_FAN="Fused fan supply - stays on in fault (cooling continues)", GND="Common return", P5_LOGIC="5 V logic (Pico VSYS, LED driver)", P3V3="3.3 V from Pico regulator",
           HEAT_24="Heater feed from P24_SAFE via F3", HEATER_RETURN="Heater low side to MOSFET drain", MOTOR_24="Driver VMOT from P24_SAFE via F4",
           STEP="Pico -> DRV8825 STEP", DIR="Pico -> DRV8825 DIR", MOTOR_FAULT="DRV8825 nFAULT (open drain, R2 pull-up)", A1="Motor coil A1", A2="Motor coil A2", B1="Motor coil B1", B2="Motor coil B2",
           SPI_SCK="RTD SPI clock", SPI_MOSI="RTD SPI MOSI", SPI_MISO="RTD SPI MISO", RTD_CS0="MAX31865 #0 chip select", RTD_CS1="MAX31865 #1 chip select",
           **{f"{a}{b}{c}": f"PT100 4-wire lead {a}{b}{c}" for a in "AB" for b in "FR" for c in "+-"}, LED_PWM="Ring light dimming", CH1_TEST="Safety relay test pulse S11 -> E-stop ch1",
           CH2_TEST="Safety relay test pulse S21 -> E-stop ch2", COIL1="K3 output 14 -> K1 coil", COIL2="K3 output 24 -> K2 coil", SAFE_MID="Between K1 and K2 main contacts",
           TA="Limiter PT100 lead A", TB1="Limiter PT100 lead B+", TB2="Limiter PT100 lead B-")
rows = []
for net, nodes in IO["nets"].items():
    rows.append(dict(net=net, nodes=" ".join(nodes), role=NET_ROLES_REF.get(net) or ADD.get(net, ""), source="Codex net_roles" if net in NET_ROLES_REF else "Claude 추가 (회로 해석)"))
with open(os.path.join(D, "net_roles_revF.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("net roles:", len(rows), "missing role:", [r["net"] for r in rows if not r["role"]])
for cmd in (["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", os.path.join(D, "ThermoFlow2_RevF.net"), SCH],
            ["kicad-cli", "sch", "export", "pdf", "-o", os.path.join(D, "ThermoFlow2_RevF_schematic.pdf"), SCH],
            ["kicad-cli", "sch", "export", "svg", "-o", D, SCH]):
    r = subprocess.run(cmd, capture_output=True, text=True); print("$", " ".join(cmd[:4]), "->", r.returncode, (r.stdout + r.stderr).strip()[:300])
