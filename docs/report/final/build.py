"""ThermoFlow-EDU 2.0 기술 보고서 빌드: ch*.md → 그림·표 번호 → HTML(표지·목차·인용 링크) → Chrome PDF(Letter, 목차 쪽수 2회 계산) + 쪽 번호 → DOCX."""
import os, re, subprocess, html, io, asyncio
from pypdf import PdfReader, PdfWriter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
V3 = os.path.join(ROOT, "docs", "report", "final")
OUT_PDF = os.path.join(ROOT, "docs", "report", "ThermoFlow2_Technical_Report.pdf")
OUT_DOCX = os.path.join(ROOT, "docs", "report", "ThermoFlow2_Technical_Report.docx")
TITLE = "ThermoFlow-EDU 2.0"
SUB = "Temperature-Dependent Capillary Underfill Training System<br>온도 의존형 언더필 유동 예측 · 영상 기반 공정 최적화 교육 장비"
COURSE = "Technical Report · 기술 보고서 · 2026. 12."
WHO = "20251253 이경진"


FILES = ["ch00_summary.md", "ch01_03.md", "ch04.md", "ch05.md", "ch06.md", "ch07.md", "ch08_09.md", "ch10_14.md"]


def filled_md():
    src = "\n\n".join(open(os.path.join(V3, f), encoding="utf-8").read() for f in FILES)
    import fill
    for k, v in fill.values().items(): src = src.replace("⟦" + k + "⟧", str(v))
    return src


def numbered_md():
    src = filled_md()
    left = re.findall(r"⟦[^⟧]*⟧", src)
    if left: raise SystemExit(f"미해결 자리표시 {len(left)}개: {sorted(set(left))[:20]}")
    out, ch, nf, nt = [], 0, 0, 0
    for line in src.split("\n"):
        if line.startswith("# "):
            m = re.match(r"# (\d+)\. ", line); ch = int(m.group(1)) if m else 0; nf = nt = 0
        if "![@F " in line:
            nf += 1; line = line.replace("![@F ", f"![그림 {ch}-{nf}. " if ch else f"![그림 S-{nf}. ")
        if line.startswith(": @T "):
            nt += 1; line = line.replace(": @T ", f": 표 {ch}-{nt}. " if ch else f": 표 S-{nt}. ")
        out.append(line)
    return "\n".join(out)


CSS = """
@page { size: Letter; margin: 24mm 22mm 22mm 22mm; }
html { font-family: 'NanumBarunGothic', 'DejaVu Sans', sans-serif; font-size: 10pt; color: #111; }
body { margin: 0; }
p { text-align: justify; text-indent: 0.7em; line-height: 1.78; margin: 0 0 0.45em 0; word-break: keep-all; }
h1 { font-size: 17pt; font-weight: 700; color: #111; margin: 0 0 14pt 0; padding-bottom: 6pt; border-bottom: 1px solid #c9d2da; page-break-before: always; }
h2 { font-size: 13.5pt; font-weight: 700; margin: 16pt 0 8pt 0; page-break-after: avoid; }
h3 { font-size: 11pt; font-weight: 700; margin: 12pt 0 6pt 0; page-break-after: avoid; }
figure { margin: 10pt 0 12pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 112mm; object-fit: contain; }
figcaption { font-size: 9.2pt; margin-top: 5pt; text-align: center; color: #222; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 14pt 0; font-size: 8.8pt; page-break-inside: avoid; border-top: 1.4px solid #333; border-bottom: 1.4px solid #333; }
caption { caption-side: top; font-size: 9.2pt; padding-bottom: 7pt; text-align: center; color: #222; }
th { font-weight: 700; text-align: left; padding: 5pt 6pt; border-bottom: 1px solid #333; }
td { padding: 4.2pt 6pt; vertical-align: top; line-height: 1.45; border-bottom: 0.5px solid #e3e3e3; }
tr:last-child td { border-bottom: none; }
ol, ul { margin: 2pt 0 8pt 0; padding-left: 2em; line-height: 1.7; }
li { margin-bottom: 2pt; text-align: justify; }
pre { background: #f5f6f7; border: 0.5px solid #ddd; padding: 7pt 9pt; font-size: 8.4pt; line-height: 1.5; page-break-inside: avoid; }
code { font-family: 'NanumGothicCoding', monospace; }
.cover { height: 225mm; display: flex; flex-direction: column; align-items: center; text-align: center; }
.cover .t { margin-top: 62mm; font-size: 33pt; font-weight: 700; color: #1d2b3a; }
.cover .s { margin-top: 14mm; font-size: 14pt; color: #2b5d78; line-height: 1.65; }
.cover .bar { width: 26mm; border-top: 2px solid #2a8a8a; margin: 12mm 0 10mm 0; }
.cover .c { font-size: 11pt; color: #222; }
.cover .w { margin-top: 38mm; font-size: 13pt; font-weight: 700; }
.toc { page-break-before: always; }
.toc .h { font-size: 22pt; font-weight: 700; color: #1d2b3a; margin: 0 0 4mm 0; }
.toc .pg { text-align: right; font-size: 8.5pt; color: #555; margin-bottom: 3pt; }
.toc .r1 { display: flex; font-weight: 700; font-size: 10pt; color: #1d2b3a; border-top: 1px solid #c9d2da; padding: 4pt 0 2pt 0; margin-top: 3pt; }
.toc .r2 { display: flex; font-size: 9pt; padding: 1.3pt 0 1.3pt 1.4em; }
.toc .n { color: #1f7a7a; font-weight: 700; width: 3.2em; }\n.cover .d { margin-top: 6mm; font-size: 10pt; color: #555; }
a.cite { color: #1f6f8b; text-decoration: none; }\n.toc .x { flex: 1; } .toc .p { width: 2.5em; text-align: right; }
"""


def body_html(md):
    p = subprocess.run(["pandoc", "-f", "markdown", "-t", "html5", "--wrap=none"], input=md, capture_output=True, text=True, check=True)
    h = p.stdout
    h = re.sub(r'<img src="(?!http|file|/)', '<img src="file://' + ROOT + '/', h)
    i = h.find("14.1 References"); j = h.find("<ol>", i); k = h.find("</ol>", j)
    if i > 0 and j > 0:
        n = [0]
        def li(m):
            n[0] += 1; return f'<li id="ref-{n[0]}">'
        h = h[:j] + re.sub(r"<li>", li, h[j:k]) + h[k:]
    parts = re.split(r"(<pre.*?</pre>|<code>.*?</code>)", h, flags=re.S)
    def cite(m):
        nums = [x.strip() for x in m.group(1).split(",")]
        return "[" + ", ".join(f'<a class="cite" href="#ref-{x}">{x}</a>' for x in nums) + "]"
    for q in range(0, len(parts), 2):
        parts[q] = re.sub(r"\[(\d+(?:,\s*\d+)*)\]", cite, parts[q])
    return "".join(parts)


def heads(md):
    hs = []
    for line in md.split("\n"):
        if line.startswith("# "): hs.append((1, line[2:].strip()))
        elif line.startswith("## "): hs.append((2, line[3:].strip()))
    return hs


def toc_html(hs, pages):
    rows = ['<div class="toc"><div class="h">Contents · 목차</div><div class="pg">page</div>']
    for (lv, t), pg in zip(hs, pages):
        pgs = str(pg) if pg else ""
        if lv == 1:
            m = re.match(r"(\d+)\. (.*)", t)
            n, x = (m.group(1), m.group(2)) if m else ("—", t)
            rows.append(f'<div class="r1"><span class="n">{n}</span><span class="x">{html.escape(x)}</span><span class="p">{pgs}</span></div>')
        else:
            m = re.match(r"([\d.]+) (.*)", t)
            n, x = (m.group(1), m.group(2)) if m else ("", t)
            rows.append(f'<div class="r2"><span class="n">{n}</span><span class="x">{html.escape(x)}</span><span class="p">{pgs}</span></div>')
    rows.append("</div>")
    return "\n".join(rows)


def page_html(body, toc):
    cover = f'<div class="cover"><div class="t">{TITLE}</div><div class="s">{SUB}</div><div class="bar"></div><div class="c">{COURSE}</div><div class="w">{WHO}</div></div>'
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{TITLE} Technical Report</title><style>{CSS}</style></head><body>{cover}{toc}{body}</body></html>'


async def chrome_pdf(htmlpath, pdfpath):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(); await pg.goto("file://" + htmlpath); await pg.wait_for_timeout(1200)
        await pg.pdf(path=pdfpath, prefer_css_page_size=True, print_background=True)
        await b.close()


def norm(s):
    return re.sub(r"\s+", "", s)


def find_pages(pdf, hs, start):
    texts = [norm(subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), pdf, "-"], capture_output=True, text=True).stdout)
             for i in range(1, len(PdfReader(pdf).pages) + 1)]
    start = next(i for i, t in enumerate(texts) if "ExecutiveSummary·요약" in t and "Overview" in t and "Contents" not in t and "목차" not in t)
    pages, cur = [], start
    for lv, t in hs:
        key = norm(t)[:22]
        found = None
        for i in range(cur, len(texts)):
            if key in texts[i]: found = i; break
        if found is None: pages.append(None); continue
        pages.append(found + 1); cur = found
    return pages


def stamp_numbers(src, dst):
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont("NB", "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"))
    r = PdfReader(src); w = PdfWriter()
    for i, page in enumerate(r.pages):
        if i > 0:
            W, H = float(page.mediabox.width), float(page.mediabox.height)
            buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W, H)); c.setFont("NB", 8.5); c.setFillGray(0.35)
            c.drawCentredString(W / 2, 30, str(i + 1)); c.save(); buf.seek(0)
            page.merge_page(PdfReader(buf).pages[0])
        w.add_page(page)
    w.add_metadata({"/Title": f"{TITLE} Technical Report", "/Author": WHO})
    with open(dst, "wb") as f: w.write(f)


def build_docx(md):
    meta = f"---\ntitle: \"{TITLE}\"\nsubtitle: \"{SUB.replace('<br>', ' ')}\"\nauthor: \"{COURSE} · {WHO}\"\ntoc-title: \"Contents · 목차\"\n---\n\n"
    p = os.path.join(V3, "report_final.md"); open(p, "w", encoding="utf-8").write(meta + md)
    subprocess.run(["pandoc", p, "-o", OUT_DOCX, "--toc", "--toc-depth=2", "--resource-path=" + ROOT], check=True, cwd=ROOT)
    import docx
    from docx.shared import Pt, RGBColor
    from docx.oxml.ns import qn
    d = docx.Document(OUT_DOCX)
    for st in d.styles:
        try:
            f = st.font
        except Exception:
            continue
        if f is None: continue
        f.name = "Malgun Gothic"
        rpr = st.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
        if rf is None: rf = rpr.makeelement(qn("w:rFonts"), {}); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), "Malgun Gothic")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
        if st.name.startswith("Heading"):
            f.color.rgb = RGBColor(0x11, 0x11, 0x11)
    d.styles["Normal"].font.size = Pt(10)
    sec = d.sections[0]
    from docx.shared import Mm
    sec.page_width, sec.page_height = Mm(215.9), Mm(279.4)
    for s in d.sections:
        s.left_margin = s.right_margin = Mm(22); s.top_margin = Mm(24); s.bottom_margin = Mm(22)
    d.save(OUT_DOCX)


if __name__ == "__main__":
    md = numbered_md(); hs = heads(md); body = body_html(md)
    hp = os.path.join(V3, "report_final.html"); tmp = os.path.join(V3, "pass.pdf")
    pages = [None] * len(hs)
    for it in range(2):
        open(hp, "w", encoding="utf-8").write(page_html(body, toc_html(hs, pages)))
        asyncio.run(chrome_pdf(hp, tmp))
        ntoc = 0
        pages = find_pages(tmp, hs, start=3)
    open(hp, "w", encoding="utf-8").write(page_html(body, toc_html(hs, pages)))
    asyncio.run(chrome_pdf(hp, tmp))
    chk = find_pages(tmp, hs, start=3)
    print("toc pages", pages, "stable", chk == pages)
    stamp_numbers(tmp, OUT_PDF); os.remove(tmp)
    print("pages", len(PdfReader(OUT_PDF).pages))
    build_docx(md)
    print("docx ok")
