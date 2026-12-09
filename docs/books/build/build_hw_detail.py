import os, csv, re, subprocess
from pypdf import PdfReader, PdfWriter
T=os.path.abspath(os.path.join(os.path.dirname(__file__),"../../..")); B=T+"/docs/books"; O=os.path.join(T,"docs/books/build/out"); os.makedirs(O,exist_ok=True)
def P(p): return "file://"+p
CSS="""@page{size:A4;margin:16mm 16mm 15mm 16mm}
html{font-family:Pretendard;font-size:10pt;color:#111;line-height:1.5}
h1{font-size:17pt;margin:0 0 4mm} h2{font-size:13pt;margin:5mm 0 2mm} p{margin:0 0 2mm;word-break:keep-all}
figure{margin:2mm auto 4mm;text-align:center;break-inside:avoid} figure img{max-width:100%;border:.3pt solid #bbb} figcaption{font-size:9pt;margin-top:1.5mm}
table{width:100%;border-collapse:collapse;font-size:8.6pt;margin:2mm 0 4mm} th{background:#f2f2f2;text-align:left;border-top:.9pt solid #111;border-bottom:.6pt solid #111;padding:1.2mm 1.6mm}
td{border-bottom:.3pt solid #ccc;padding:1mm 1.6mm;vertical-align:top} tr{break-inside:avoid}
pre{font-family:'JetBrains Mono',monospace;font-size:7.4pt;background:#f5f5f5;padding:3mm;white-space:pre-wrap;line-height:1.35}
.cover{height:260mm;display:flex;flex-direction:column;justify-content:center;align-items:center}
.pb{break-before:page}"""
def html2pdf(name, body):
    h=f"<!DOCTYPE html><html lang=ko><head><meta charset=utf-8><style>{CSS}</style></head><body>{body}</body></html>"
    hp=f"{O}/{name}.html"; open(hp,"w").write(h)
    js=f"const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://{hp}',{{waitUntil:'networkidle'}});await p.pdf({{path:'{O}/{name}.pdf',preferCSSPageSize:true,printBackground:true}});await b.close()}})();"
    open(f"{O}/{name}.js","w").write(js); subprocess.run(["node",f"{O}/{name}.js"],check=True)
    return f"{O}/{name}.pdf"
def fig(src,cap,w=100): return f'<figure style="width:{w}%"><img src="{P(src)}" style="width:100%"><figcaption>{cap}</figcaption></figure>'
def table(head,rows): return "<table><tr>"+"".join(f"<th>{h}</th>" for h in head)+"</tr>"+"".join("<tr>"+"".join(f"<td>{c}</td>" for c in r)+"</tr>" for r in rows)+"</table>"
V4=T+"/docs/report/v4"
# ---- Part 1 front: CAD
cad=html2pdf("p1cad","<h1>제1부. 기계 및 하드웨어 상세 설계</h1><h2>1.1 전체 장비 CAD</h2><p>CadQuery로 작성한 파라메트릭 CAD 모델(부품 120개, STEP)을 렌더링한 그림이다. 편집 가능한 원본은 GitHub 저장소 cad/assembly/ 에 있으며, 이 PDF는 원본을 대신하지 않는다.</p>"
 +fig(V4+"/img/hero_iso.png","전체 장비 등각도 (CAD 렌더)",72)+fig(V4+"/img/hero_front.png","전체 장비 정면 (CAD 렌더)",52)
 +'<h2 class="pb">1.2 분해 조립 구조</h2>'+fig(V4+"/cap/explode_all.png","전체 장비 분해 보기 (3D 시뮬레이터, 동일 CAD 모델)",100)
 +fig(T+"/video/build/TF2-A01_cell_exploded.png","셀 모듈 분해 조립도",88)+fig(T+"/video/build/TF2-A02_supply_unit.png","정밀 공급부 조립 구조",88)
 +fig(T+"/video/build/TF2-A00_general_assembly.png","전체 조립 구조",88)
 +"<p>정면도·측면도·평면도와 주요 치수, 모듈별 조립도, 부품별 제작 도면, 관찰 셀·범프 기판 도면, 공급부·열관리(히터·확산판·단열판)·카메라 브래킷·제어함 도면, 일반 공차(ISO 2768-m)는 이어지는 기계 도면집에 수록하였다.</p>")
# ---- BOM
rows=list(csv.DictReader(open(T+"/drawings/TF2_BOM.csv",encoding="utf-8-sig")))
bom=html2pdf("p1bom","<h1>1.4 전체 BOM</h1><p>출처: drawings/TF2_BOM.csv (CAD 부품 ID = 도면 번호 = BOM part_id). 질량은 CAD 체적 기반 추정값이다.</p>"+table(["No","부품 ID","그룹","재료·사양","수량","외형 [mm]","질량 [g]","가공/구매"],[[r["item"],r["part_id"],r["group"],r["spec"],r["qty"],r["envelope_mm"],r["mass_g_est"],r["make_buy"]] for r in rows]))
# ---- Part 2 detail tiles + elec BOM
A=T+"/presentation/final45/a"
net=open(T+"/electronics/kicad/ThermoFlow2_RevG/ThermoFlow2_RevG.net",encoding="utf-8").read()
comps=re.findall(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"',net)
ctrl=[r for r in rows if r["group"]=="control" and r["make_buy"]=="구매"]
p2=html2pdf("p2det","<h1>2.2 기능별 회로 상세</h1><p>아래 그림은 KiCad Rev G 회로도(앞 쪽 전체 회로도)에서 기능별 영역을 확대한 것이다.</p>"
 +fig(A+"/t_safe1.png","비상정지 2채널·안전릴레이 입력 (안전 회로, 비상정지 회로)")+fig(A+"/t_safe2.png","접촉기 K1·K2 출력, EDM 미러접점, 감시형 리셋 루프")
 +fig(A+"/t_heat.png","전원 분배와 히터 구동 회로 (MOSFET, 퓨즈)")+fig(A+"/t_rtd.png","온도 센서 회로 (PT100, MAX31865 ×2)")
 +fig(A+"/t_motor.png","모터 구동 회로 (DRV8825)",80)+fig(A+"/t_mcu.png","제어보드 Raspberry Pi Pico 입출력 (가드 2채널 감시 포함)",80)
 +'<h2 class="pb">2.3 전자 부품 BOM</h2><p>회로 부품: KiCad 넷리스트(ThermoFlow2_RevG.net) 기준 '+str(len(comps))+'개.</p>'+table(["Ref","값·부품"],[[a,b] for a,b in comps])
 +"<p>제어함 구매 전장품 (drawings/TF2_BOM.csv, control 그룹):</p>"+table(["부품 ID","사양","수량"],[[r["part_id"],r["spec"],r["qty"]] for r in ctrl]))
# ---- Part 3 SPICE
cir=open(T+"/electronics/spice/safety_revG.cir",encoding="utf-8").read().replace("&","&amp;").replace("<","&lt;")
gch=list(csv.DictReader(open(T+"/validation/results/spice_safety_final_checks.csv",encoding="utf-8-sig")))
och=list(csv.DictReader(open(T+"/validation/results/spice_safety_checks.csv",encoding="utf-8-sig")))
doc=open(T+"/electronics/spice/gen_safety_final.py",encoding="utf-8").read().split('"""')[1]
p3=html2pdf("p3spice","<h1>제3부. SPICE 회로 및 검증 결과</h1><p>ngspice 과도해석으로 안전 경로를 검증하였다. 모델은 부품 행동 모델이며 실제 부품 데이터시트 모델이나 안전 인증 시험을 대신하지 않는다. 앞의 전기 설계서 6장은 Rev D·E2 결과까지 수록하고 있으며, 그 후 최종 회로 Rev G의 안전 경로 과도해석을 추가로 수행하였다(3.2–3.4절).</p>"
 +"<h2>3.1 회로 구성</h2><pre>"+doc.strip().replace("<","&lt;")+"</pre>"
 +"<h2>3.2 SPICE 원본 회로 (safety_revG.cir)</h2><pre>"+cir+"</pre>"
 +'<h2 class="pb">3.3 시험 조건과 파형 (Rev G)</h2><p>24 V 전원에서 리셋(1 s), 비상정지 2채널 개방(3–4 s), 리셋 유지 중 해제(3.5–6 s), 열폭주 모사(8–13 s, 셀 블록 95 °C), 냉각 유량 상실(14–15 s), 가드 열림(16.5–17 s), 채널 2 단독 개방(18 s), K2 용착 후 비상정지·리셋(21–22 s)을 순서대로 인가하였다. 정상 운전 구간과 이상 운전 구간의 안전 레일·히터·팬 전압을 함께 보였다.</p>'
 +fig(T+"/validation/figures/spice_safety_final.png","Rev G 안전 경로 과도해석 파형 (ngspice)")
 +"<h2>3.4 안전 회로 검증 결과 (Rev G)</h2>"+table(["검사","결과"],[[r["check"],r["result"]] for r in gch])
 +'<h2 class="pb">3.5 선행 회로(Rev D)와 개선 회로(Rev E2) 비교</h2>'+fig(T+"/validation/figures/spice_safety.png","Rev D와 Rev E2 안전 체인 과도해석 비교")
 +table(["회로","검사","결과"],[["Rev "+r["rev"],r["check"],r["result"]] for r in och])
 +fig(T+"/validation/figures/safety_F03_reset_held.png","고장 대응: 리셋 버튼을 누른 채 비상정지를 해제해도 출력이 재인가되지 않음 (감시형 리셋)",85))
mech=PdfReader(B+"/ThermoFlow2_Mechanical_Drawing_Book.pdf"); ele=PdfReader(B+"/ThermoFlow2_Electrical_Design_Book.pdf")
def pages(path): return len(PdfReader(path).pages)
mech_pages=list(range(1,30))   # 표지(0)와 배선도(30, 전기 쪽과 중복) 제외
ele_pages=list(range(1,14))
segs=[("cover",1),("toc",1),("cad",pages(cad)),("mech",len(mech_pages)),("bom",pages(bom)),("ele",len(ele_pages)),("p2",pages(p2)),("p3",pages(p3))]
start={};n=1
for k,c in segs: start[k]=n;n+=c
toc=[("제1부. 기계 및 하드웨어 상세 설계",None),("1.1 전체 장비 CAD, 1.2 분해 조립 구조",start["cad"]),
 ("1.3 기계 도면집: 도면 목록·일반 사항(공차), 전체 조립도(정면·측면·평면), 셀 모듈·공급부·제어함 조립도, 부품도 20장(관찰 셀·범프 기판·히터·확산판·단열판·카메라 브래킷 등), 최적 배열 셀 도면",start["mech"]),
 ("1.4 전체 BOM (120행)",start["bom"]),("제2부. 전자회로 및 배선 설계",None),
 ("2.1 전기 설계서: 시스템 개요, 안전 구조(비상정지·가드·감시형 리셋), 핀 맵, 넷 역할표, 규칙 검사, 안전 체인 해석(Rev D·E2), 하네스 표, KiCad 전체 회로도, 전체 배선도",start["ele"]),
 ("2.2 기능별 회로 상세 (전원 분배, 히터, 온도 센서, 모터, 안전·비상정지, 감시형 리셋, 가드 감시)",start["p2"]),("2.3 전자 부품 BOM",start["p2"]+1),
 ("제3부. SPICE 회로 및 검증 결과",None),("3.1 회로 구성, 3.2 SPICE 원본 회로, 3.3 시험 조건과 정상·이상 파형, 3.4 안전 회로 검증, 3.5 Rev D·E2 비교와 출력 차단 결과",start["p3"])]
cv=html2pdf("cover",'<div class="cover"><div style="font-size:26pt;font-weight:700">ThermoFlow-EDU 2.0</div><div style="font-size:18pt;margin-top:4mm">하드웨어 및 전자회로 상세설계</div><div style="font-size:12pt;margin-top:60mm">20251253 이경진</div></div>')
tc=html2pdf("toc","<h1>목차</h1>"+"".join((f'<h2>{t}</h2>' if p is None else f'<p style="display:flex;gap:4mm"><span style="flex:1">{t}</span><span>{p}</span></p>') for t,p in toc)+"<p style='margin-top:8mm;font-size:9pt'>편집 가능한 CAD(STEP), 도면(SVG·DXF), KiCad, SPICE 원본은 GitHub 저장소 lkj060510-web/ThermoFlow-EDU-2.0 의 cad/, drawings/, electronics/ 에 있다. 이 PDF는 원본을 대신하지 않는다.</p>")
assert pages(tc)==1 and pages(cv)==1
w=PdfWriter()
for f in [cv,tc,cad]: [w.add_page(p) for p in PdfReader(f).pages]
for i in mech_pages: w.add_page(mech.pages[i])
[w.add_page(p) for p in PdfReader(bom).pages]
for i in ele_pages: w.add_page(ele.pages[i])
for f in [p2,p3]: [w.add_page(p) for p in PdfReader(f).pages]
w.add_metadata({"/Title":"ThermoFlow-EDU 2.0 하드웨어 및 전자회로 상세설계","/Author":"20251253 이경진"})
w.write(f"{B}/ThermoFlow2_Hardware_Electronics_Detail.pdf"); print("pages",len(w.pages), start)
