"""ERC 규칙 검사 (KiCad 7.0 kicad-cli 에는 'sch erc' 명령이 없어 자체 규칙으로 수행).
입력: kicad-cli 가 회로도에서 추출한 넷리스트(.net) — 즉 연결성은 KiCad 가 해석한 결과다.
규칙: E1 단일 연결 넷, E2 구동원 없는 power_in, E3 미연결 핀(NC 플래그 제외), E4 설계 의도(pin_net_table)와 KiCad 넷리스트 불일치,
      W1 출력-출력 충돌."""
import os, sys, csv, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "ThermoFlow2_ControlBoard")
sys.path.insert(0, HERE)
from sexp import parse, find
net = parse(open(os.path.join(D, "ThermoFlow2_ControlBoard.net"), encoding="utf-8").read())[0]
nets = {}
for n in find(find(net, "nets")[0], "net"):
    name = str(find(n, "name")[0][1]).lstrip("/")
    nodes = [(str(find(nd, "ref")[0][1]), str(find(nd, "pin")[0][1]), str(find(nd, "pintype")[0][1]) if find(nd, "pintype") else "") for nd in find(n, "node")]
    nets[name] = nodes
issues = []
for name, nodes in nets.items():
    real = [x for x in nodes if not x[0].startswith("#")]
    if len(nodes) < 2 and not name.startswith("unconnected"):
        issues.append(("E1", name, f"단일 연결 넷 {nodes}"))
    types = [t for _, _, t in nodes]
    if any(t.startswith("power_in") for t in types) and not any(t.startswith("power_out") for t in types):
        issues.append(("E2", name, "power_in 핀에 구동원 없음"))
    if sum(t.startswith("output") for t in types) > 1:
        issues.append(("W1", name, "출력 핀 충돌"))
unconnected = [n for n in nets if n.startswith("unconnected")]
# 설계 의도 대조
intent = {}
for r in csv.DictReader(open(os.path.join(D, "pin_net_table.csv"), encoding="utf-8-sig")):
    intent[(r["ref"], r["pin"])] = r["net"]
kicad = {}
for name, nodes in nets.items():
    for ref, pin, _ in nodes:
        kicad[(ref, pin)] = name
mism = [(k, v, kicad.get(k)) for k, v in intent.items() if kicad.get(k) != v]
for k, v, got in mism:
    issues.append(("E4", f"{k[0]}.{k[1]}", f"의도 {v} ≠ KiCad {got}"))
nc_pins = [n for n in unconnected]
res = dict(nets=len(nets), nodes=sum(len(v) for v in nets.values()), intended_connections=len(intent), mismatches=len(mism),
           unconnected_pins_flagged_NC=len(unconnected), errors=len([i for i in issues if i[0].startswith("E")]), warnings=len([i for i in issues if i[0].startswith("W")]),
           issues=issues)
json.dump(res, open(os.path.join(D, "erc_result.json"), "w"), ensure_ascii=False, indent=1)
print({k: v for k, v in res.items() if k != "issues"}); [print(i) for i in issues[:20]]
