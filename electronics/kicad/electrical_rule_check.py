"""Rev F/G ERC (KiCad 7.0.11 kicad-cli 에는 'sch erc' 가 없어 자체 규칙으로 수행. 입력은 kicad-cli 가 회로도에서 뽑은 넷리스트).
E 규칙(전기): E1 단일 노드 넷, E2 설계 입력 설계 의도와 KiCad 넷리스트 불일치, E3 연결 안 된 핀, E4 전원 출력 핀끼리 충돌, E5 Pico GPIO 이중 할당.
S 규칙(안전 구조, 부품 내부 도통 쌍으로 그래프 탐색): S1 P24_SAFE 는 K1·K2 직렬로만 도달, S2 히터·모터 전원은 P24_SAFE 뒤,
S3 팬 전원은 차단 중에도 유지, S4 K1/K2 코일은 안전릴레이 출력으로만 구동, S5 비상정지 2채널 분리, S6 리셋 루프가 K1·K2 미러접점을 지남(EDM),
S7 안전 기본값(리셋 시 히터 OFF·모터 비활성: 풀다운/풀업), S8 가드 입력 풀업·필터 + 지락 검출 가능 여부."""
import os, sys, json, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
from sexp import parse, find
REV = (sys.argv[1] if len(sys.argv) > 1 else "G").upper(); NAME = f"ThermoFlow2_Rev{REV}"
D = os.path.join(HERE, NAME)
net = parse(open(os.path.join(D, NAME + ".net"), encoding="utf-8").read())[0]
K = {}
for n in find(find(net, "nets")[0], "net"):
    name = str(find(n, "name")[0][1]).lstrip("/")
    K[name] = sorted(f"{find(nd, 'ref')[0][1]}.{find(nd, 'pin')[0][1]}" for nd in find(n, "node"))
IO = json.load(open(os.path.join(D, f"io_map_rev_{REV.lower()}.json")))
INT = {k: sorted(v) for k, v in IO["nets"].items()}
res = []
def add(code, ok, msg, sev=None):
    res.append(dict(rule=code, result="PASS" if ok else (sev or ("ERROR" if code.startswith(("E", "S")) else "WARN")), detail=msg)); print(res[-1])
# E1
single = [n for n, v in K.items() if len(v) < 2]
add("E1 단일 노드 넷", not single, f"{len(K)}개 넷 중 단일 노드 {single}")
# E2
mis = [n for n in set(K) | set(INT) if K.get(n) != INT.get(n)]
add(f"E2 설계 IO 맵(rev {REV}) 과 KiCad 넷리스트 일치", not mis, f"넷 {len(INT)}개 비교, 불일치 {mis}")
# E3
allpins = {p for v in K.values() for p in v}
comp = {}
for c in find(find(net, "components")[0], "comp"):
    comp[str(find(c, "ref")[0][1])] = c
unconn = [n for n in K if n.startswith("unconnected")]
add("E3 연결 안 된 핀", not unconn, f"핀 {len(allpins)}개, 미연결 {unconn}")
SRC = {"J1.1", "U1.3", "U2.3", "U3.36"}
clash = [n for n, v in K.items() if sum(p in SRC for p in v) > 1]
add("E4 전원 출력 충돌", not clash, f"전원 출력 {sorted(SRC)}, 충돌 넷 {clash}")
gp = {}
for n, v in K.items():
    for p in v:
        if p.startswith("U3."): gp.setdefault(p, []).append(n)
dup = {p: v for p, v in gp.items() if len(v) > 1}
add("E5 Pico 핀 이중 할당", not dup, f"Pico 사용 핀 {len(gp)}개, 중복 {dup}")
# ---- 안전 구조: 부품 내부 도통 (정상 상태에서 닫힌 경로)
INNER = {"F1": [("1", "2")], "F2": [("1", "2")], "F3": [("1", "2")], "F4": [("1", "2")], "F5": [("1", "2")], "U1": [("1", "3")],
         "K1": [("1L1", "2T1"), ("21", "22")], "K2": [("1L1", "2T1"), ("21", "22")], "S1": [("11", "12"), ("21", "22")], "PS1": [("3", "2")],
         "KT1": [("11", "14")], "S3": [("1", "2")], "R8": [("1", "2")], "H1": [("1", "2")], "U4": [("3", "2")],
         "K3": [("13", "14"), ("23", "24")]}
pin2net = {p: n for n, v in K.items() for p in v}
def reach(src, cut=(), allow=None):
    """넷 그래프: 넷 → (부품 내부 도통) → 넷. cut: 열린 것으로 볼 부품 목록."""
    seen = {src}; st = [src]
    while st:
        n = st.pop()
        for p in K[n]:
            r, pin = p.split(".", 1)
            if r in cut or r not in INNER: continue
            for a, b in INNER[r]:
                for x, y in ((a, b), (b, a)):
                    if pin == x and f"{r}.{y}" in pin2net:
                        m = pin2net[f"{r}.{y}"]
                        if m not in seen and (allow is None or m in allow): seen.add(m); st.append(m)
    return seen
base = reach("VIN")
add("S1 P24_SAFE 는 K1·K2 직렬로만 도달", "P24_SAFE" in base and "P24_SAFE" not in reach("VIN", cut=("K1",)) and "P24_SAFE" not in reach("VIN", cut=("K2",)),
    "K1 개방 시 / K2 개방 시 P24_SAFE 도달 불가 확인")
add("S2 히터·모터 전원은 안전 레일 뒤", all(x in base for x in ("HEAT_24", "MOTOR_24")) and not ({"HEAT_24", "MOTOR_24"} & reach("VIN", cut=("K1",))) and not ({"HEAT_24", "MOTOR_24"} & reach("VIN", cut=("K2",))),
    "K1 또는 K2 개방 시 HEAT_24, MOTOR_24 모두 무전압")
add("S3 냉각 팬은 차단 중에도 유지", "P24_FAN" in reach("VIN", cut=("K1", "K2", "K3")), "K1·K2·K3 모두 개방에서도 P24_FAN 도달")
c1 = reach("P24_COIL", cut=("K3",)); add("S4 K1/K2 코일은 안전릴레이 출력으로만", "COIL1" not in c1 and "COIL2" not in c1 and "COIL1" in reach("P24_COIL"),
    "K3 출력(13–14, 23–24) 개방 시 코일 무전압")
ch1 = reach("CH1_TEST", cut=("K3", "S3")); ch2 = reach("CH2_TEST", cut=("K3",))
add("S5 비상정지 2채널 분리", not (ch1 & ch2) and "CH1_OK" in ch1 and "CH2_OK" in ch2 and "CH2_OK" not in ch1 and "CH1_OK" not in ch2, f"CH1 경로 {sorted(ch1)} / CH2 경로 {sorted(ch2)}, 공통 넷 {sorted(ch1 & ch2)}")
rl = reach("CH1_OK", cut=("K3", "PS1"))
add("S6 리셋 루프가 K1·K2 미러접점 경유 (EDM)", "START_FB" in rl and "START_FB" not in reach("CH1_OK", cut=("K3", "PS1", "K1")) and "START_FB" not in reach("CH1_OK", cut=("K3", "PS1", "K2")),
    "K1 또는 K2 미러접점이 열리면(접점 용착 등) START_FB 루프 끊김 → 리셋 거부")
add("S7a 히터 PWM 리셋 기본값 OFF (풀다운)", "R3.1" in K["HEAT_PWM"] and "R3.2" in K["GND"], "R3 HEAT_PWM–GND")
add("S7b 모터 비활성 기본값 (nEN 풀업)", "R1.2" in K["MOTOR_NEN"] and "R1.1" in K["P3V3"], "R1 MOTOR_NEN–P3V3 → Pico 리셋 중 드라이버 비활성")
add("S7c DRV8825 nFAULT 풀업", "R2.2" in K["MOTOR_FAULT"], "R2")
add("S8a 가드 입력 풀업 + 직렬저항 + RC 필터", {"R7.2", "R8.2", "C3.1", "U3.12"} <= set(K["GUARD_SENSE"]), "R7 풀업, R8 직렬, C3 필터")
if REV == "G":
    g2 = set(K.get("GUARD2_SENSE", []))
    add("S8b 가드 2채널 (역상 접점, 별도 GPIO)", {"R9.2", "R10.2", "C4.1", "U3.14"} <= g2 and not (g2 & set(K["GUARD_SENSE"])),
        "CH-A GP9(NC) / CH-B GP10(NO): 정상 닫힘 A=0 V, B=3.3 V. CH-B 지락·CH-A 단선은 즉시, CH-A 지락은 다음 가드 개방 때 A=B 가 되어 불일치 검출(펌웨어 0.1 s). 안전 등급 아님(감시용)")
else:
    add("S8b 가드 지락(GND 단락) 검출", False, "GUARD_SENSE 지락 = 닫힘과 같은 0 V → 검출 불가. GP9 는 감시 전용(안전 등급 아님). Rev G 에서 2채널화", sev="WARN")
err = sum(r["result"] == "ERROR" for r in res); warn = sum(r["result"] == "WARN" for r in res)
out = dict(revision=REV, tool="kicad-cli 7.0.11 netlist + electronics/kicad/electrical_rule_check.py", nets=len(K), pins=len(allpins), components=len(comp), errors=err, warnings=warn, rules=res)
json.dump(out, open(os.path.join(D, f"erc_rev{REV.lower()}_result.json"), "w"), ensure_ascii=False, indent=1)
print(f"ERC Rev {REV}: 넷 {len(K)}, 핀 {len(allpins)}, 부품 {len(comp)} → 오류 {err}, 경고 {warn}")
# ---- ERC 자체 검증: 일부러 잘못 배선한 변형 회로를 넣어 규칙이 잡는지 본다 (돌연변이 시험)
import copy
def safety_flags(Kx):
    global K, pin2net
    K0, P0 = K, pin2net; K = Kx; pin2net = {p: n for n, v in K.items() for p in v}
    try:
        c1, c2 = reach("CH1_TEST", cut=("K3", "S3")), reach("CH2_TEST", cut=("K3",))
        f = dict(S1="P24_SAFE" in reach("VIN") and "P24_SAFE" not in reach("VIN", cut=("K1",)) and "P24_SAFE" not in reach("VIN", cut=("K2",)),
                 S2=not ({"HEAT_24", "MOTOR_24"} & (reach("VIN", cut=("K1",)) | reach("VIN", cut=("K2",)))),
                 S3="P24_FAN" in reach("VIN", cut=("K1", "K2", "K3")),
                 S5=not (c1 & c2) and "CH2_OK" not in c1 and "CH1_OK" not in c2,
                 S6="START_FB" in reach("CH1_OK", cut=("K3", "PS1")) and "START_FB" not in reach("CH1_OK", cut=("K3", "PS1", "K1")) and "START_FB" not in reach("CH1_OK", cut=("K3", "PS1", "K2")))
    finally:
        K, pin2net = K0, P0
    return f
def move(Kx, pin, to):
    for v in Kx.values():
        if pin in v: v.remove(pin)
    Kx[to].append(pin); return Kx
def merge(Kx, a, b):
    Kx[a] = Kx[a] + Kx.pop(b); return Kx
MUT = [("히터 퓨즈 F3 를 상시 전원에 연결", lambda k: move(k, "F3.1", "P24_ALWAYS"), "S2"),
       ("K2 주접점 점퍼 (SAFE_MID–P24_SAFE 합침)", lambda k: merge(k, "P24_SAFE", "SAFE_MID"), "S1"),
       ("팬 퓨즈 F5 를 안전 레일에", lambda k: move(k, "F5.1", "P24_SAFE"), "S3"),
       ("E-stop 채널 교차 배선 (KT1.11 을 E1 에)", lambda k: move(k, "KT1.11", "E1"), "S5"),
       ("K1 미러접점 점퍼 (RESET_NC1–RESET_NC2 합침)", lambda k: merge(k, "RESET_NC1", "RESET_NC2"), "S6"),
       ("정상 회로 (대조군: 검출되면 안 됨)", lambda k: k, None)]
mres = []
for desc, fn, rule in MUT:
    f = safety_flags(fn(copy.deepcopy(K)))
    det = (not f[rule]) if rule else (not all(f.values()))
    mres.append(dict(mutation=desc, expected_fail=rule or "없음", flagged=det, correct=(det if rule else not det))); print("mutation", mres[-1])
out["mutation_tests"] = mres
json.dump(out, open(os.path.join(D, f"erc_rev{REV.lower()}_result.json"), "w"), ensure_ascii=False, indent=1)
print(f"돌연변이 시험: 올바른 판정 {sum(m['correct'] for m in mres)}/{len(mres)} (결함 {len(mres)-1}개 + 대조군 1개)")
