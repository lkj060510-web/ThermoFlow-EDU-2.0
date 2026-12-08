#!/bin/bash
# 최종 보고서 빌드: v2/p1–p4.md → report.md → DOCX (pandoc) + PDF (HTML → Chrome 인쇄)
set -e
cd "$(dirname "$0")/.."
python3 report/v2/fill_tables.py > report/report.md
export LANG=C.UTF-8 LC_ALL=C.UTF-8
pandoc report/report.md -o report/ThermoFlow2_Report.docx --reference-doc=report/reference.docx --toc --toc-depth=2 --resource-path=.
pandoc report/report.md -s -o report/report.html --toc --toc-depth=2 --mathml --css report/report.css --resource-path=. --embed-resources
sed -i 's/<html xmlns="http:\/\/www.w3.org\/1999\/xhtml" lang xml:lang>/<html lang="ko">/' report/report.html
python3 report/topdf.py
python3 -c "from pypdf import PdfReader;print('pages',len(PdfReader('report/ThermoFlow2_Report.pdf').pages))"
