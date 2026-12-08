"""KiCad 7 회로도(.kicad_sch) 생성기 — ThermoFlow-EDU 2.0 제어보드 Rev E2.0 (모듈 수준 회로도).
라이브러리 심볼(KiCad 공식 7.0)을 그대로 내장하고, 핀 끝점에 네트 라벨을 붙여 연결한다.
이후 kicad-cli 로 ERC, PDF, 넷리스트를 생성한다."""
import os, sys, uuid, subprocess, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from sexp import parse, dump, find, Q
LIB = "/usr/share/kicad/symbols"
_cache = {}
def libsym(lib, name):
    if lib not in _cache:
        _cache[lib] = {s[1]: s for s in find(parse(open(f"{LIB}/{lib}.kicad_sym").read())[0], "symbol")}
    s = _cache[lib][name]
    import copy
    s = copy.deepcopy(s)
    s[1] = Q(f"{lib}:{name}")
    return s
def pins_of(s):
    out = []
    for sub in find(s, "symbol"):
        unit = int(str(sub[1]).split("_")[-2])
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            out.append(dict(num=str(find(p, "number")[0][1]), name=str(find(p, "name")[0][1]), type=p[1], x=float(at[1]), y=float(at[2]), unit=unit))
    return out

U = lambda: Q(str(uuid.uuid4()))
ROOT_UUID = str(uuid.uuid4())
# (ref, lib, sym, value, x, y, {pin: net}, note)
C = [
 ("J1", "Connector_Generic", "Conn_01x02", "24V_IN", 30, 40, {"1": "+24V_IN", "2": "GND"}, "24 V DC 입력"),
 ("F1", "Device", "Fuse", "3A", 55, 40, {"1": "+24V_IN", "2": "+24V"}, "입력 퓨즈"),
 ("D1", "Device", "D", "SS54", 80, 40, {"1": "+24V", "2": "GND"}, "역극성/서지 보호"),
 ("C1", "Device", "C_Polarized", "470u/35V", 100, 40, {"1": "+24V", "2": "GND"}, "입력 벌크"),
 ("U5", "Connector_Generic", "Conn_01x04", "Buck_24V-5V", 125, 40, {"1": "+24V", "2": "GND", "3": "+5V", "4": "GND"}, "강압 모듈 24→5 V"),
 # 안전 채널 (하드와이어 직렬): +24V → E-stop CH1 → 커버 인터록 → 열차단기 85 °C → SAFE_IN
 ("SW1", "Switch", "SW_SPST", "E-STOP_CH1(NC)", 40, 80, {"1": "+24V", "2": "CH_A"}, "비상정지 1채널"),
 ("SW2", "Switch", "SW_SPST", "LID_INTERLOCK(NC)", 70, 80, {"1": "CH_A", "2": "CH_B"}, "커버 인터록 (2.0 신규)"),
 ("SW3", "Switch", "SW_SPST", "TCO_85C(NC)", 100, 80, {"1": "CH_B", "2": "SAFE_S12"}, "열차단기 85 °C (2.0 신규)"),
 ("SW4", "Switch", "SW_SPST", "E-STOP_CH2(NC)", 40, 100, {"1": "+24V", "2": "SAFE_S22"}, "비상정지 2채널"),
 ("SW5", "Switch", "SW_SPST", "RESET(NO)", 70, 100, {"1": "EDM_OUT", "2": "SAFE_S34"}, "감시형 리셋 버튼 (EDM 직렬)"),
 ("U1", "Connector_Generic", "Conn_01x08", "SAFETY_RELAY_PNOZ_s4", 140, 90,
  {"1": "+24V", "2": "GND", "3": "SAFE_S12", "4": "SAFE_S22", "5": "SAFE_S34", "6": "+24V", "7": "SAFE_OUT", "8": "SAFE_MON"}, "A1,A2,S12,S22,S34,13,14,Y32"),
 ("K1", "Relay", "G6K-2", "K1_MAIN", 60, 140, {"1": "SAFE_OUT", "8": "GND", "3": "+24V", "4": "K1_OUT", "2": "", "6": "EDM_IN", "7": "EDM_MID", "5": ""}, "주 접점 1 + EDM 보조 NC"),
 ("K2", "Relay", "G6K-2", "K2_MAIN", 100, 140, {"1": "SAFE_OUT", "8": "GND", "3": "K1_OUT", "4": "BUS", "2": "", "6": "EDM_MID", "7": "EDM_OUT", "5": ""}, "주 접점 2 + EDM 보조 NC"),
 ("R9", "Device", "R", "4k7", 30, 140, {"1": "+24V", "2": "EDM_IN"}, "EDM 풀업"),
 ("C2", "Device", "C_Polarized", "470u/35V", 130, 140, {"1": "BUS", "2": "GND"}, "부하 버스"),
 ("R10", "Device", "R", "470R_1W", 145, 140, {"1": "BUS", "2": "GND"}, "버스 방전 (2.0 신규)"),
 # 히터 구동
 ("H1", "Device", "R", "HEATER_19R2_30W", 170, 40, {"1": "BUS", "2": "HTR_D"}, "폴리이미드 필름 히터"),
 ("Q1", "Device", "Q_NMOS_GDS", "IRLZ44N", 185, 60, {"1": "HTR_G", "2": "HTR_D", "3": "GND"}, "히터 로우사이드 스위치"),
 ("R1", "Device", "R", "100R", 165, 70, {"1": "MCU_HTR_PWM", "2": "HTR_G"}, "게이트 저항"),
 ("R2", "Device", "R", "10k", 200, 75, {"1": "HTR_G", "2": "GND"}, "게이트 풀다운 (MCU 정지 시 OFF)"),
 # 온도 측정
 ("U3", "Connector_Generic", "Conn_01x08", "MAX31865_x2_MODULE", 240, 40,
  {"1": "+3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MOSI", "5": "SPI_MISO", "6": "CS_T1", "7": "CS_T2", "8": "T_DRDY"}, "PT100 2채널 RTD 변환"),
 ("RT1", "Device", "R", "PT100_CENTER", 265, 30, {"1": "RTD1_P", "2": "RTD1_N"}, "셀 중앙 PT100"),
 ("RT2", "Device", "R", "PT100_EDGE", 280, 30, {"1": "RTD2_P", "2": "RTD2_N"}, "셀 가장자리 PT100 (2.0 신규)"),
 ("J5", "Connector_Generic", "Conn_01x04", "RTD_TERM", 300, 40, {"1": "RTD1_P", "2": "RTD1_N", "3": "RTD2_P", "4": "RTD2_N"}, "RTD 단자 (모듈 측 연결)"),
 # 모터
 ("U4", "Connector_Generic", "Conn_02x08_Odd_Even", "DRV8825_MODULE", 240, 100,
  {"1": "MOT_EN_N", "2": "BUS", "3": "MS1", "4": "GND", "5": "MS2", "6": "MOT_B2", "7": "MS3", "8": "MOT_B1", "9": "MOT_RST_N", "10": "MOT_A1", "11": "MOT_SLP_N", "12": "MOT_A2", "13": "MOT_STEP", "14": "MOT_FAULT_N", "15": "MOT_DIR", "16": "GND"}, "스테퍼 드라이버, 1/16 µstep"),
 ("M1", "Connector_Generic", "Conn_01x04", "NEMA17", 280, 100, {"1": "MOT_A1", "2": "MOT_A2", "3": "MOT_B1", "4": "MOT_B2"}, "스테퍼 모터"),
 ("C3", "Device", "C_Polarized", "100u/35V", 215, 120, {"1": "BUS", "2": "GND"}, "드라이버 디커플링"),
 # 센서/팬
 ("J2", "Connector_Generic", "Conn_01x03", "PRESSURE_0-100kPa", 300, 140, {"1": "+5V", "2": "GND", "3": "P_SENS"}, "인라인 압력센서 (2.0 신규)"),
 ("J3", "Connector_Generic", "Conn_01x03", "FAN_24V_TACH", 300, 165, {"1": "BUS", "2": "GND", "3": "FAN_TACH"}, "제어함 팬"),
 ("R3", "Device", "R", "10k", 275, 165, {"1": "+3V3", "2": "FAN_TACH"}, "타코 풀업"),
 ("R4", "Device", "R", "10k", 255, 150, {"1": "P_SENS", "2": "P_ADC"}, "압력 분압 상"),
 ("R5", "Device", "R", "20k", 255, 170, {"1": "P_ADC", "2": "GND"}, "압력 분압 하 (5→3.3 V)"),
 ("J4", "Connector_Generic", "Conn_01x04", "PANEL_START_RESET_LED", 300, 190, {"1": "START_BTN", "2": "GND", "3": "STATUS_LED", "4": "SAFE_MON"}, "전면 패널"),
 # MCU
 ("U2", "Connector_Generic", "Conn_02x10_Odd_Even", "MCU_MODULE_STM32", 190, 160,
  {"1": "+5V", "2": "GND", "3": "+3V3", "4": "SPI_SCK", "5": "SPI_MOSI", "6": "SPI_MISO", "7": "CS_T1", "8": "CS_T2", "9": "T_DRDY", "10": "MCU_HTR_PWM",
   "11": "MOT_STEP", "12": "MOT_DIR", "13": "MOT_EN_N", "14": "MOT_FAULT_N", "15": "FAN_TACH", "16": "P_ADC", "17": "START_BTN", "18": "STATUS_LED", "19": "SAFE_MON", "20": "GND"}, "MCU (USB-PC 통신, 하트비트)"),
 ("R6", "Device", "R", "10k", 215, 190, {"1": "+3V3", "2": "MOT_RST_N"}, "DRV 리셋 풀업"),
 ("R7", "Device", "R", "10k", 230, 190, {"1": "+3V3", "2": "MOT_SLP_N"}, "DRV 슬립 풀업"),
 ("R8", "Device", "R", "0R", 245, 190, {"1": "+3V3", "2": "MS3"}, "MS1~3=1 → 1/16 µstep"),
 ("R11", "Device", "R", "0R", 245, 210, {"1": "+3V3", "2": "MS2"}, ""),
 ("R12", "Device", "R", "0R", 230, 210, {"1": "+3V3", "2": "MS1"}, ""),
 ("#FLG1", "power", "PWR_FLAG", "PWR_FLAG", 30, 200, {"1": "+24V"}, ""), ("#FLG2", "power", "PWR_FLAG", "PWR_FLAG", 45, 200, {"1": "GND"}, ""),
 ("#FLG3", "power", "PWR_FLAG", "PWR_FLAG", 60, 200, {"1": "+5V"}, ""), ("#FLG4", "power", "PWR_FLAG", "PWR_FLAG", 75, 200, {"1": "+3V3"}, ""),
 ("#FLG5", "power", "PWR_FLAG", "PWR_FLAG", 90, 200, {"1": "BUS"}, ""), ("#FLG6", "power", "PWR_FLAG", "PWR_FLAG", 105, 200, {"1": "+24V_IN"}, ""),
]
GRID = 1.27
snap = lambda v: round(v / GRID) * GRID
libs = {}
items = []
for ref, lib, name, val, x, y, nets, note in C:
    key = f"{lib}:{name}"
    if key not in libs:
        libs[key] = libsym(lib, name)
    s = libs[key]
    X, Y = snap(x), snap(y)
    pins = pins_of(s)
    props = [["property", Q("Reference"), Q(ref), ["at", X + 3, Y - 6, 0], ["effects", ["font", ["size", 1.27, 1.27]]]],
             ["property", Q("Value"), Q(val), ["at", X + 3, Y + 6, 0], ["effects", ["font", ["size", 1.0, 1.0]]]],
             ["property", Q("Footprint"), Q(""), ["at", X, Y, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]],
             ["property", Q("Datasheet"), Q(""), ["at", X, Y, 0], ["effects", ["font", ["size", 1.27, 1.27]], "hide"]],
             ["property", Q("Description"), Q(note), ["at", X, Y + 8, 0], ["effects", ["font", ["size", 1.0, 1.0]], "hide"]]]
    units = sorted({p["unit"] for p in pins if p["unit"] > 0}) or [1]
    for un in units:
        sym = ["symbol", ["lib_id", Q(key)], ["at", X, Y, 0], ["unit", un], ["in_bom", "no" if ref.startswith("#") else "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", U()]] + props
        for p in pins:
            if p["unit"] in (0, un):
                sym.append(["pin", Q(p["num"]), ["uuid", U()]])
        sym.append(["instances", ["project", Q("ThermoFlow2_ControlBoard"), ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", un]]]])
        items.append(sym)
    for p in pins:
        px, py = X + p["x"], Y - p["y"]
        net = nets.get(p["num"], "")
        if net:
            items.append(["label", Q(net), ["at", round(px, 4), round(py, 4), 0], ["fields_autoplaced"], ["effects", ["font", ["size", 1.0, 1.0]], ["justify", "left", "bottom"]], ["uuid", U()]])
        else:
            items.append(["no_connect", ["at", round(px, 4), round(py, 4)], ["uuid", U()]])
title = ["title_block", ["title", Q("ThermoFlow-EDU 2.0 Control Board")], ["date", Q("2026-12-09")], ["rev", Q("E2.0")], ["company", Q("Advanced Packaging final project")],
         ["comment", 1, Q("Module-level: hard-wired safety chain (E-stop 2ch + lid interlock + 85C TCO) -> monitored-reset safety relay -> K1/K2 + EDM")],
         ["comment", 2, Q("Generated by kicad/gen_schematic.py with KiCad 7 official symbols. For review - not built or safety-certified")]]
sch = ["kicad_sch", ["version", 20230121], ["generator", "eeschema"], ["uuid", Q(ROOT_UUID)], ["paper", Q("A3")], title,
       ["lib_symbols"] + list(libs.values())] + items + [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
os.makedirs(os.path.join(HERE, "ThermoFlow2_ControlBoard"), exist_ok=True)
P = os.path.join(HERE, "ThermoFlow2_ControlBoard", "ThermoFlow2_ControlBoard.kicad_sch")
open(P, "w", encoding="utf-8").write(dump(sch) + "\n")
open(os.path.join(HERE, "ThermoFlow2_ControlBoard", "ThermoFlow2_ControlBoard.kicad_pro"), "w").write(json.dumps({"meta": {"filename": "ThermoFlow2_ControlBoard.kicad_pro", "version": 1}, "schematic": {"drawing": {}}}))
print("written", P, len(items), "items")
# 배선(하네스) 표: 커넥터/외부 기기 간 결선
rows = []
for ref, lib, name, val, x, y, nets, note in C:
    if ref.startswith("#"): continue
    for pin, net in sorted(nets.items(), key=lambda kv: int(kv[0])):
        if net: rows.append(dict(ref=ref, value=val, pin=pin, net=net, note=note))
with open(os.path.join(HERE, "ThermoFlow2_ControlBoard", "pin_net_table.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
