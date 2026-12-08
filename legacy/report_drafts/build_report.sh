#!/bin/bash
# 보고서 빌드: report_part*.md → DOCX (pandoc, 맑은 고딕) + PDF (pandoc HTML → Chrome 인쇄)
set -e
cd "$(dirname "$0")"
cat report_part1.md report_part2.md report_part3.md > report.md
sed -i 's/^lang: ko-KR$/toc-title: "목차"/' report.md
export LANG=C.UTF-8 LC_ALL=C.UTF-8
pandoc report.md -o ThermoFlow2_Report.docx --reference-doc=reference.docx --toc --toc-depth=2 --resource-path=.:..
pandoc report.md -s -o report.html --toc --toc-depth=2 --mathml --css report.css --resource-path=.:.. --embed-resources
sed -i "s/<html xmlns=\"http:\/\/www.w3.org\/1999\/xhtml\" lang xml:lang>/<html lang=\"ko\">/" report.html
python3 topdf.py
