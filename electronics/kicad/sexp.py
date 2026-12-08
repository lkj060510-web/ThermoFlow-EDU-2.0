"""최소 S-expression 파서/직렬화 (KiCad 파일용)."""
import re
TOK = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+)')
class Q(str):
    """따옴표 문자열"""
def parse(text):
    pos = 0; stack = [[]]
    for m in TOK.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append([])
        elif t == ")":
            x = stack.pop(); stack[-1].append(x)
        elif t.startswith('"'):
            stack[-1].append(Q(t[1:-1].replace('\\"', '"')))
        else:
            stack[-1].append(t)
    return stack[0]
def dump(x, ind=0):
    if isinstance(x, list):
        if not x: return "()"
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return "(" + " ".join(dump(e) for e in x) + ")"
        out = "("
        for i, e in enumerate(x):      # 원래 순서 유지 (KiCad 파서는 토큰 순서에 민감)
            if isinstance(e, list):
                out += "\n" + "  " * (ind + 1) + dump(e, ind + 1)
            else:
                out += ("" if i == 0 else " ") + dump(e)
        return out + ")"
    if isinstance(x, Q):
        return '"' + x.replace('"', '\\"') + '"'
    return str(x)
def find(x, key):
    return [e for e in x if isinstance(e, list) and e and e[0] == key]
