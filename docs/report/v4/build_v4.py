"""ThermoFlow-EDU 2.0 최종 기술 보고서 빌드 (새 구성).
ch*.md → 그림·표 번호와 상호 참조 → HTML(표지·목차·장 표제) → Chrome PDF(A4, 목차 쪽수 2회 계산) → DOCX.
사용: python docs/report/v4/build_v4.py"""
import os, re, sys, subprocess, html, asyncio, json
from pypdf import PdfReader
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_PDF = os.path.join(ROOT, "docs", "report", "ThermoFlow2_Technical_Report.pdf")
OUT_DOCX = os.path.join(ROOT, "docs", "report", "ThermoFlow2_Technical_Report.docx")
FILES = sorted(f for f in os.listdir(HERE) if re.match(r"ch\d\d.*\.md$", f))
TITLE = "ThermoFlow-EDU 2.0"
SUB1 = "온도 의존형 언더필 유동 교육 장비의 하드웨어·소프트웨어 통합 개발"
SUB2 = "디지털 트윈 기반 설계 · 가상 운전 · 설계 검증"
WHO = "20251253 이경진"; DATE = "2026. 12. 9."
CH_SHORT = {}

def preprocess():
    src = "\n\n".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in FILES)
    labels, out, ch, nf, nt = {}, [], 0, 0, 0
    for line in src.split("\n"):
        m = re.match(r"# (\d+)\. (.*)", line)
        if line.startswith("# "):
            ch = int(m.group(1)) if m else 0; nf = nt = 0
        if "![@F " in line:
            nf += 1; lab = f"그림 {ch}-{nf}" if ch else f"그림 {nf}"
            k = re.search(r"\{#(fig:[\w-]+)", line)
            if k: labels[k.group(1)] = lab
            line = line.replace("![@F ", f"![{lab}. ")
        if line.startswith(": @T "):
            nt += 1; lab = f"표 {ch}-{nt}" if ch else f"표 {nt}"
            k = re.search(r"\{#(tbl:[\w-]+)\}", line)
            if k: labels[k.group(1)] = lab; line = line.replace(k.group(0), "").rstrip()
            line = line.replace(": @T ", f": {lab}. ")
        out.append(line)
    s = "\n".join(out)
    miss = []
    def ref(m):
        k = m.group(1)
        if k not in labels: miss.append(k); return "??"
        return labels[k]
    s = re.sub(r"\[@((?:fig|tbl):[\w-]+)\]", ref, s)
    if miss: raise SystemExit(f"없는 참조: {miss}")
    return s, labels

CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()

def body_html(md):
    p = subprocess.run(["pandoc", "-f", "markdown+fenced_divs+pipe_tables+grid_tables", "-t", "html5", "--wrap=none", "--highlight-style=tango", "--mathml"],
                       input=md, capture_output=True, text=True, check=True)
    h = p.stdout
    h = re.sub(r'<img src="(?!http|file|/)', '<img src="file://' + HERE + '/', h)
    # 그림 캡션: "그림 n-m." 부분 강조
    h = re.sub(r"<figcaption>(그림 [\dS]+-?\d*\.)", r'<figcaption><b>\1</b>', h)
    h = re.sub(r"<caption>(표 [\dS]+-?\d*\.)", r"<caption><b>\1</b>", h)
    # 장 표제: <h1>n. 제목</h1> → 장 번호 블록
    def h1(m):
        t = html.unescape(re.sub("<.*?>", "", m.group(2)))
        mm = re.match(r"(\d+)\. (.*)", t)
        if mm:
            return f'<h1 id="{m.group(1)}" class="chap"><span class="cn">{int(mm.group(1)):02d}</span><span class="ct">{html.escape(mm.group(2))}</span></h1>'
        return f'<h1 id="{m.group(1)}" class="plain">{html.escape(t)}</h1>'
    h = re.sub(r'<h1 id="([^"]*)">(.*?)</h1>', h1, h)
    # 참고문헌 번호 링크
    i = h.find('id="참고문헌"'); j = h.find("<ol", i); k = h.find("</ol>", j)
    if i > 0 and j > 0:
        n = [0]
        def li(m): n[0] += 1; return f'<li id="ref-{n[0]}">'
        h = h[:j] + re.sub(r"<li>", li, h[j:k]) + h[k:]
    parts = re.split(r"(<pre.*?</pre>|<code>.*?</code>)", h, flags=re.S)
    for q in range(0, len(parts), 2):
        parts[q] = re.sub(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\]", lambda m: "[" + re.sub(r"\d+", lambda x: f'<a class="cite" href="#ref-{x.group(0)}">{x.group(0)}</a>', m.group(1)) + "]", parts[q])
    return "".join(parts)

def heads(md):
    hs = []
    for line in md.split("\n"):
        if line.startswith("# "): hs.append((1, re.sub(r"\s*\{.*\}$", "", line[2:].strip())))
        elif line.startswith("## "): hs.append((2, re.sub(r"\s*\{.*\}$", "", line[3:].strip())))
    return hs

def toc_html(hs, pages):
    rows = ['<section class="toc"><div class="toch">목차</div>']
    for (lv, t), pg in zip(hs, pages):
        pgs = str(pg) if pg else ""
        m = re.match(r"([\d.]+)\.? (.*)", t)
        n, x = (m.group(1), m.group(2)) if m else ("", t)
        if lv == 1: rows.append(f'<div class="t1"><span class="n">{n}</span><span class="x">{html.escape(x)}</span><span class="d"></span><span class="p">{pgs}</span></div>')
        else: rows.append(f'<div class="t2"><span class="n">{n}</span><span class="x">{html.escape(x)}</span><span class="d"></span><span class="p">{pgs}</span></div>')
    rows.append("</section>")
    return "\n".join(rows)

def cover():
    img = "file://" + os.path.join(HERE, "img", "cover_render.png")
    return f'''<section class="cover"><div class="band"></div><div class="kicker">최종 기술 보고서 · Technical Report</div>
<div class="title">{TITLE}</div><div class="sub1">{SUB1}</div><div class="sub2">{SUB2}</div>
<img class="hero" src="{img}"><div class="three"><span>교육용 하드웨어 장비 설계</span><span>통합 3D 시뮬레이션 소프트웨어</span><span>상세 설계 도면·검증 데이터</span></div>
<div class="who">{WHO}</div><div class="date">{DATE}</div></section>'''

def page_html(body, toc):
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>{TITLE} 기술 보고서</title><style>{CSS}</style></head><body>{cover()}{toc}{body}</body></html>'

async def chrome_pdf(hp, pdf):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        pg = await b.new_page(); await pg.goto("file://" + hp); await pg.wait_for_timeout(1500)
        await pg.pdf(path=pdf, prefer_css_page_size=True, print_background=True, display_header_footer=False)
        await b.close()

def norm(s): return re.sub(r"\s+", "", s)
def find_pages(pdf, hs):
    n = len(PdfReader(pdf).pages)
    texts = [norm(subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), pdf, "-"], capture_output=True, text=True).stdout) for i in range(1, n + 1)]
    start = next(i for i, t in enumerate(texts) if i > 1 and "프로젝트요약" in t and "목차" not in t)
    pages, cur = [], start
    for lv, t in hs:
        key = norm(re.sub(r"^\d+\.\s*", "", t) if lv == 1 else t)[:20]
        found = next((i for i in range(cur, n) if key in texts[i]), None)
        pages.append(found + 1 if found is not None else None)
        if found is not None: cur = found
    return pages

def build_docx(md):
    meta = f"---\ntitle: \"{TITLE} 최종 기술 보고서\"\nsubtitle: \"{SUB1}\"\nauthor: \"{WHO}\"\ndate: \"{DATE}\"\ntoc-title: \"목차\"\nlang: ko-KR\n---\n\n"
    p = os.path.join(HERE, "_report.md"); open(p, "w", encoding="utf-8").write(meta + md)
    subprocess.run(["pandoc", p, "-o", OUT_DOCX, "--toc", "--toc-depth=2", "--resource-path=" + HERE, "--highlight-style=tango"], check=True, cwd=HERE)
    import docx
    from docx.shared import Pt, RGBColor, Mm
    from docx.oxml.ns import qn
    d = docx.Document(OUT_DOCX)
    for st in d.styles:
        try: f = st.font
        except Exception: continue
        if f is None: continue
        f.name = "Malgun Gothic"
        rpr = st.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
        if rf is None: rf = rpr.makeelement(qn("w:rFonts"), {}); rpr.append(rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), "Malgun Gothic")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
        if st.name.startswith("Heading"): f.color.rgb = RGBColor(0x1f, 0x3a, 0x5f)
    d.styles["Normal"].font.size = Pt(10)
    for s in d.sections:
        s.page_width, s.page_height = Mm(210), Mm(297); s.left_margin = s.right_margin = Mm(18); s.top_margin = s.bottom_margin = Mm(20)
    # 그림 폭을 본문 폭에 맞춘다
    from docx.shared import Emu
    maxw = Mm(174)
    for shp in d.inline_shapes:
        if shp.width > maxw: r = maxw / shp.width; shp.width = int(shp.width * r); shp.height = int(shp.height * r)
    d.save(OUT_DOCX); os.remove(p)

if __name__ == "__main__":
    md, labels = preprocess(); hs = heads(md); body = body_html(md)
    hp = os.path.join(HERE, "_report.html"); tmp = os.path.join(HERE, "_pass.pdf")
    pages = [None] * len(hs)
    for it in range(3):
        open(hp, "w", encoding="utf-8").write(page_html(body, toc_html(hs, pages)))
        asyncio.run(chrome_pdf(hp, tmp)); new = find_pages(tmp, hs)
        if new == pages: break
        pages = new
    os.replace(tmp, OUT_PDF)
    print("pages", len(PdfReader(OUT_PDF).pages), "toc", pages)
    json.dump(dict(labels=labels, toc=list(zip([h[1] for h in hs], pages))), open(os.path.join(HERE, "_build_info.json"), "w"), ensure_ascii=False, indent=1)
    if "--no-docx" not in sys.argv: build_docx(md); print("docx ok")
