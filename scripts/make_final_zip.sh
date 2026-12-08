#!/bin/bash
# 최종 ZIP: 커밋된 파일 전부 + MANIFEST.csv (SHA-256). 새 폴더에 풀어 파일 수·해시·pytest 를 확인한다.
set -e
cd "$(dirname "$0")/.."
OUT=${1:-/tmp/ThermoFlow-EDU-2.0_final.zip}
python3 - <<'P'
import subprocess, hashlib, os, csv
fs = subprocess.check_output(["git", "ls-files"], text=True).split("\n")
fs = [f for f in fs if f and os.path.isfile(f)]
with open("MANIFEST.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["path", "bytes", "sha256"])
    for f in fs: w.writerow([f, os.path.getsize(f), hashlib.sha256(open(f, "rb").read()).hexdigest()])
print("manifest", len(fs))
P
rm -f "$OUT"; (git ls-files; echo MANIFEST.csv) | zip -q -X "$OUT" -@
T=$(mktemp -d); unzip -q "$OUT" -d "$T"
cd "$T" && python3 - <<'P'
import csv, hashlib
rows = list(csv.DictReader(open("MANIFEST.csv"))); bad = [r["path"] for r in rows if hashlib.sha256(open(r["path"], "rb").read()).hexdigest() != r["sha256"]]
print("files", len(rows), "hash mismatch", len(bad))
P
python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -1
ls -la "$OUT"
