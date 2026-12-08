import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent/"ThermoFlow_EDU_Stage2"
FIG=ROOT/"06_Report_Figures"

def csv_read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def csv_write(path,rows):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
