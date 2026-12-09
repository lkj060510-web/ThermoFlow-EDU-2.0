"""KiCad 7 회로도 Rev F 생성 — 하드웨어 설계 입력 자료 io_map_rev_f.json 의 넷 55개 · 부품 41개를 그대로 회로도로 만든다.
심볼: 부품마다 설계 입력 핀 이름(예: K3.S12, K1.1L1)을 핀 번호로 갖는 사각형 심볼을 회로도 안에 정의(lib_symbols 내장).
연결: 핀 끝점에 넷 라벨. 이후 kicad-cli 로 넷리스트·PDF 를 만들고 erc_revf.py 로 검사한다.
Rev G (최종) = Rev F + 커버 가드 2채널화: J8 의 두 번째 접점(NO, 역상)을 R9 풀업·R10 직렬·C4 필터를 거쳐 Pico GP10(핀 14)에 연결.
  정상 닫힘에서 CH-A=0 V, CH-B=3.3 V 로 서로 반대여야 하므로 한 채널의 지락·단선·용착이 생기면 두 채널 값이 같아져 불일치로 검출된다.
실행: python electronics/kicad/generate_control_schematic.py [F|G]   (기본 G)"""
import os, sys, uuid, json, csv, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from sexp import dump, Q
IO = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/electronics/io_map_rev_f.json")))
NET_ROLES_REF = json.load(open(os.path.join(ROOT, "data/design_inputs/geometry_electrical_vision/electronics/net_roles.json")))
REV = (sys.argv[1] if len(sys.argv) > 1 else "G").upper()
if REV == "G":
    IO["nets"]["P3V3"] = IO["nets"]["P3V3"] + ["R9.1"]; IO["nets"]["GND"] = IO["nets"]["GND"] + ["C4.2", "J8.4"]
    IO["nets"]["GUARD2_LOOP"] = ["J8.3", "R10.1"]; IO["nets"]["GUARD2_SENSE"] = ["C4.1", "R9.2", "R10.2", "U3.14"]
    IO["revision"] = "Rev G"
    IO["guard"] = {"channels": 2, "gpio": ["GP9", "GP10"], "connector_pins": ["J8.1", "J8.3"], "contacts": ["NC", "NO"],
                   "closed_logic": [0, 1], "open_logic": [1, 0], "discrepancy_time_s": 0.1,
                   "short_to_ground_detectable": True, "hardware_safety_rated": False}
NAME = f"ThermoFlow2_Rev{REV}"
D = os.path.join(HERE, NAME); os.makedirs(D, exist_ok=True)
json.dump(IO, open(os.path.join(D, f"io_map_rev_{REV.lower()}.json"), "w"), indent=1)
VAL = dict(J1="24V_IN", F1="Fuse 2A", U1="Reverse/surge protect", D1="TVS 33V", F2="Fuse coil 0.5A", F3="Fuse heater 3A", F4="Fuse motor 2A", F5="Fuse fan 0.5A",
           U2="Buck 24->5V", U3="Raspberry Pi Pico", U4="Heater MOSFET", H1="Heater 24V", U5="DRV8825", J2="Stepper motor", U6="MAX31865 #0", U7="MAX31865 #1",
           J3="PT100 #0 (4-wire)", J4="PT100 #1 (4-wire)", U8="LED driver", U9="Diff. pressure (cooling)", J6="Fan 24V tach", R1="10k", R2="10k", R3="10k", R4="10k",
           R5="4k7", R6="4k7", R7="10k", R8="1k", C1="100u/35V", C2="10u", C3="100n", S1="E-STOP 2xNC", PS1="Supply pressure switch NC", KT1="Temp. limiter (PT100)",
           J7="Limiter PT100", K3="PNOZ s4 safety relay", K1="LC1D09BD K1", K2="LC1D09BD K2", S3="RESET pushbutton", J8="Guard switch 1NC+1NO", R9="10k", R10="1k", C4="100n")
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
         ["F3", "F4", "U4", "H1", "R3", "C1", "U5", "J2"], ["U3", "R1", "R2", "R4", "R5", "R6", "U9", "U8"], ["U6", "U7", "J3", "J4", "C2", "R7", "R8", "C3", "J8"] + (["R9", "R10", "C4"] if REV == "G" else [])]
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
        sym.append(["instances", ["project", Q(NAME), ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]])
        items.append(sym)
        for p, net, x, y in geo:
            px, py = X + x, Y - y
            items.append(["label", Q(net), ["at", round(px, 4), round(py, 4), 180 if x < 0 else 0], ["fields_autoplaced"],
                          ["effects", ["font", ["size", 1.0, 1.0]], ["justify", "right" if x < 0 else "left", "bottom"]], ["uuid", U()]])
        rowh = max(rowh, h)
    y0 += rowh + 15.24
title = ["title_block", ["title", Q(f"ThermoFlow-EDU 2.0 Control Rev {REV}")], ["date", Q("2026-12-09")], ["rev", Q(REV)],
         ["comment", 1, Q(f"Nets/pins from io_map_rev_f.json{' + 2-channel guard (GP10)' if REV == 'G' else ''}. Symbols are generic boxes with vendor pin names.")],
         ["comment", 2, Q("Prototype for review - not built, not safety-certified. Guard inputs are monitoring only, not safety-rated.")]]
sch = ["kicad_sch", ["version", 20230121], ["generator", "eeschema"], ["uuid", Q(ROOT_UUID)], ["paper", Q("A2")], title, ["lib_symbols"] + libs] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
SCH = os.path.join(D, NAME + ".kicad_sch")
open(SCH, "w", encoding="utf-8").write(dump(sch) + "\n")
open(os.path.join(D, NAME + ".kicad_pro"), "w").write(json.dumps({"meta": {"filename": NAME + ".kicad_pro", "version": 1}, "schematic": {"drawing": {}}}))
print("schematic written:", SCH, "symbols", len(libs), "items", len(items))
# 넷 역할표 (설계 넷 역할표 15개 + 회로 해석 추가 40개, 출처 구분)
ADD = dict(VIN="24 V DC input (J1)", BUS_FUSED="Input after F1", P24_ALWAYS="Unswitched 24 V after protection (fan, coil supply, logic buck)", P24_COIL="Fused supply for safety relay / limiter coils",
           P24_FAN="Fused fan supply - stays on in fault (cooling continues)", GND="Common return", P5_LOGIC="5 V logic (Pico VSYS, LED driver)", P3V3="3.3 V from Pico regulator",
           HEAT_24="Heater feed from P24_SAFE via F3", HEATER_RETURN="Heater low side to MOSFET drain", MOTOR_24="Driver VMOT from P24_SAFE via F4",
           STEP="Pico -> DRV8825 STEP", DIR="Pico -> DRV8825 DIR", MOTOR_FAULT="DRV8825 nFAULT (open drain, R2 pull-up)", A1="Motor coil A1", A2="Motor coil A2", B1="Motor coil B1", B2="Motor coil B2",
           SPI_SCK="RTD SPI clock", SPI_MOSI="RTD SPI MOSI", SPI_MISO="RTD SPI MISO", RTD_CS0="MAX31865 #0 chip select", RTD_CS1="MAX31865 #1 chip select",
           **{f"{a}{b}{c}": f"PT100 4-wire lead {a}{b}{c}" for a in "AB" for b in "FR" for c in "+-"}, LED_PWM="Ring light dimming", GUARD2_LOOP="Guard channel B contact (NO, antivalent)", GUARD2_SENSE="Guard channel B to Pico GP10 (R9 pull-up, R10 series, C4 filter)", CH1_TEST="Safety relay test pulse S11 -> E-stop ch1",
           CH2_TEST="Safety relay test pulse S21 -> E-stop ch2", COIL1="K3 output 14 -> K1 coil", COIL2="K3 output 24 -> K2 coil", SAFE_MID="Between K1 and K2 main contacts",
           TA="Limiter PT100 lead A", TB1="Limiter PT100 lead B+", TB2="Limiter PT100 lead B-")
rows = []
for net, nodes in IO["nets"].items():
    rows.append(dict(net=net, nodes=" ".join(nodes), role=NET_ROLES_REF.get(net) or ADD.get(net, ""), source="설계 넷 역할표" if net in NET_ROLES_REF else "회로 해석 추가"))
with open(os.path.join(D, f"net_roles_rev{REV}.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("net roles:", len(rows), "missing role:", [r["net"] for r in rows if not r["role"]])
for cmd in (["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", os.path.join(D, NAME + ".net"), SCH],
            ["kicad-cli", "sch", "export", "pdf", "-o", os.path.join(D, NAME + "_schematic.pdf"), SCH],
            ["kicad-cli", "sch", "export", "svg", "-o", D, SCH]):
    r = subprocess.run(cmd, capture_output=True, text=True); print("$", " ".join(cmd[:4]), "->", r.returncode, (r.stdout + r.stderr).strip()[:300])
_net = os.path.join(D, NAME + ".net")   # 넷리스트의 원본 경로를 상대 경로로 (배포 파일에 절대 경로를 남기지 않음)
if os.path.exists(_net): open(_net, "w").write(open(_net).read().replace(SCH, os.path.basename(SCH)))
