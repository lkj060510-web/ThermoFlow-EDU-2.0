"""Markdown → PDF (pandoc HTML + Chrome, Letter, 표지·쪽 번호). 보고서 외 설명서·도면집·검증 보고서에 공통으로 쓴다.
사용: python tools/md_to_pdf.py <input.md> <output.pdf> --title "제목" [--subtitle "부제"] [--landscape]
이미지 경로는 저장소 루트 기준 상대 경로로 쓴다."""
import argparse, asyncio, io, os, re, subprocess, html as H
from pypdf import PdfReader, PdfWriter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS = """
@page { size: Letter %s; margin: 18mm 17mm 18mm 17mm; }
html { font-family: 'NanumBarunGothic', 'DejaVu Sans', sans-serif; font-size: 9.8pt; color: #111; }
p { text-align: justify; line-height: 1.7; margin: 0 0 0.5em 0; word-break: keep-all; }
h1 { font-size: 16pt; margin: 0 0 10pt 0; padding-bottom: 5pt; border-bottom: 1px solid #c9d2da; page-break-before: always; color: #1d2b3a; }
h1.first { page-break-before: avoid; }
h2 { font-size: 12.5pt; margin: 14pt 0 6pt 0; page-break-after: avoid; color: #1d2b3a; }
h3 { font-size: 10.8pt; margin: 10pt 0 5pt 0; page-break-after: avoid; }
figure { margin: 8pt 0 10pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%%; max-height: %s; object-fit: contain; }
figcaption { font-size: 8.8pt; margin-top: 4pt; color: #333; }
table { border-collapse: collapse; width: 100%%; margin: 4pt 0 12pt 0; font-size: 8.6pt; page-break-inside: auto; border-top: 1.3px solid #333; border-bottom: 1.3px solid #333; }
caption { caption-side: top; font-size: 9pt; padding-bottom: 5pt; color: #222; }
th { text-align: left; padding: 4pt 5pt; border-bottom: 1px solid #333; background: #f3f6f8; }
td { padding: 3.4pt 5pt; vertical-align: top; line-height: 1.4; border-bottom: 0.5px solid #e3e3e3; }
tr { page-break-inside: avoid; }
ol, ul { margin: 2pt 0 8pt 0; padding-left: 1.8em; line-height: 1.65; }
pre { background: #f5f6f7; border: 0.5px solid #ddd; padding: 6pt 8pt; font-size: 8.2pt; line-height: 1.45; white-space: pre-wrap; }
code { font-family: 'NanumGothicCoding', monospace; font-size: 8.6pt; }
blockquote { margin: 6pt 0; padding: 4pt 10pt; border-left: 3px solid #2a8a8a; background: #f2f8f8; }
.cover { height: 220mm; display: flex; flex-direction: column; align-items: center; text-align: center; }
.cover .t { margin-top: 60mm; font-size: 28pt; font-weight: 700; color: #1d2b3a; }
.cover .s { margin-top: 10mm; font-size: 13pt; color: #2b5d78; line-height: 1.6; }
.cover .bar { width: 26mm; border-top: 2px solid #2a8a8a; margin: 10mm 0; }
.cover .c { font-size: 10.5pt; color: #333; }
"""


async def chrome_pdf(htmlpath, pdfpath):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(); await pg.goto("file://" + htmlpath); await pg.wait_for_timeout(800)
        await pg.pdf(path=pdfpath, prefer_css_page_size=True, print_background=True)
        await b.close()


def stamp(src, dst, title):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont("NB", "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"))
    r = PdfReader(src); w = PdfWriter()
    for i, page in enumerate(r.pages):
        if i > 0:
            W, Ht = float(page.mediabox.width), float(page.mediabox.height)
            buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W, Ht)); c.setFont("NB", 8); c.setFillGray(0.4)
            c.drawCentredString(W / 2, 24, f"{title}  ·  {i + 1}"); c.save(); buf.seek(0)
            page.merge_page(PdfReader(buf).pages[0])
        w.add_page(page)
    w.add_metadata({"/Title": title, "/Author": "ThermoFlow-EDU 2.0"})
    with open(dst, "wb") as f: w.write(f)


def convert(md_text, out_pdf, title, subtitle="", landscape=False, cover=True, img_max="150mm"):
    p = subprocess.run(["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none"], input=md_text, capture_output=True, text=True, check=True)
    body = re.sub(r'<img src="(?!http|file|/|data:)', '<img src="file://' + ROOT + '/', p.stdout)
    body = body.replace("<h1", '<h1 class="first"', 1) if not cover else body
    cov = (f'<div class="cover"><div class="t">{H.escape(title)}</div><div class="s">{subtitle}</div><div class="bar"></div>'
           f'<div class="c">ThermoFlow-EDU 2.0 · 2026. 12.</div></div>') if cover else ""
    css = CSS % ("landscape" if landscape else "", img_max)
    doc = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{H.escape(title)}</title><style>{css}</style></head><body>{cov}{body}</body></html>'
    tmp_h = out_pdf + ".html"; tmp_p = out_pdf + ".tmp.pdf"
    open(tmp_h, "w", encoding="utf-8").write(doc)
    asyncio.run(chrome_pdf(tmp_h, tmp_p)); stamp(tmp_p, out_pdf, title)
    os.remove(tmp_h); os.remove(tmp_p)
    return len(PdfReader(out_pdf).pages)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("md"); ap.add_argument("pdf"); ap.add_argument("--title", required=True)
    ap.add_argument("--subtitle", default=""); ap.add_argument("--landscape", action="store_true"); ap.add_argument("--no-cover", action="store_true")
    a = ap.parse_args()
    n = convert(open(a.md, encoding="utf-8").read(), os.path.abspath(a.pdf), a.title, a.subtitle, a.landscape, not a.no_cover)
    print(a.pdf, n, "pages")
