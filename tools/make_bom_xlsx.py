"""drawings/TF2_BOM.csv → drawings/TF2_BOM.xlsx (도면 번호 열 추가, 서식). 도면 번호 = TF2-P_<part_id> (부품도가 있을 때)."""
import csv, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "drawings")
rows = list(csv.DictReader(open(os.path.join(D, "TF2_BOM.csv"), encoding="utf-8-sig")))
wb = Workbook(); ws = wb.active; ws.title = "BOM"
hdr = ["item", "part_id", "drawing_no", "group", "spec", "qty", "envelope_mm", "volume_mm3", "mass_g_est", "make_buy", "step"]
ko = ["번호", "부품 ID", "도면 번호", "모듈", "사양", "수량", "외형 (mm)", "부피 (mm³)", "추정 질량 (g)", "가공/구매", "STEP 파일"]
ws.append(ko)
for r in rows:
    dn = f"TF2-P_{r['part_id']}" if os.path.exists(os.path.join(D, f"TF2-P_{r['part_id']}.pdf")) else ""
    v = [r["item"], r["part_id"], dn, r["group"], r["spec"], r["qty"], r["envelope_mm"], r["volume_mm3"], r["mass_g_est"], r["make_buy"], r["step"]]
    for i in (0, 5): v[i] = int(float(v[i])) if v[i] else v[i]
    for i in (7, 8): v[i] = float(v[i]) if v[i] else v[i]
    ws.append(v)
thin = Side(style="thin", color="BBBBBB")
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1D3557"); c.alignment = Alignment(horizontal="center", vertical="center")
for row in ws.iter_rows(min_row=2):
    for c in row: c.border = Border(bottom=thin)
for i, w in enumerate([6, 26, 24, 12, 44, 6, 22, 12, 12, 9, 40], 1): ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
s = wb.create_sheet("Summary")
s.append(["항목", "값"])
n = len(rows); mk = sum(r["make_buy"] == "가공" for r in rows)
s.append(["부품 수 (행)", n]); s.append(["가공품", mk]); s.append(["구매품", n - mk])
s.append(["부품도가 있는 부품", sum(os.path.exists(os.path.join(D, f"TF2-P_{r['part_id']}.pdf")) for r in rows)])
s.append(["총 추정 질량 (g)", "=SUMPRODUCT(BOM!F2:F%d,BOM!I2:I%d)" % (n + 1, n + 1)])
for c in s[1]: c.font = Font(bold=True)
s.column_dimensions["A"].width = 24; s.column_dimensions["B"].width = 14
wb.save(os.path.join(D, "TF2_BOM.xlsx")); print("ok", n)
