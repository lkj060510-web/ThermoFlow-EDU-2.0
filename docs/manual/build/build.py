"""ThermoFlow-EDU 2.0 실습 매뉴얼: HTML 을 만들고 Chromium 으로 PDF 를 출력한다."""
import os, subprocess, json
R = __import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__), ".."+"/.."))
H = os.path.dirname(os.path.abspath(__file__))
def P(p): return "file://" + (p if p.startswith("/") else os.path.join(H, p))
V4 = R + "/report/v4"

def fig(src, cap, w=100, extra=""):
    return f'<figure style="width:{w}%" {extra}><img src="{P(src)}"><figcaption>{cap}</figcaption></figure>'

def pair(a, b, cap, w=100, ws=(50, 50)):
    return (f'<figure style="width:{w}%"><div class="pair"><img style="width:{ws[0]-1.5}%" src="{P(a)}">'
            f'<img style="width:{ws[1]-1.5}%" src="{P(b)}"></div><figcaption>{cap}</figcaption></figure>')

def table(cap, head, rows, widths=None, cls="", blank=0, bh=None):
    col = "".join(f'<col style="width:{w}%">' for w in widths) if widths else ""
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><caption>{cap}</caption><colgroup>{col}</colgroup><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'

def rec(cap, head, first, widths=None, pre=None):
    """학생 기록표: 첫 열만 채우고 나머지는 빈칸"""
    rows = []
    for i, f in enumerate(first):
        r = [f] + [""] * (len(head) - 1)
        if pre and i in pre:
            for j, v in pre[i].items(): r[j] = v
        rows.append(r)
    return table(cap, head, rows, widths, cls="rec")

def ol(items): return "<ol>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>"
def q(label, text): return f'<p class="q"><b>{label}</b> {text}</p>'
def side(text, src, cap, w=46):
    return f'<div class="side"><div class="st">{text}</div><figure class="sf" style="width:{w}%"><img src="{P(src)}"><figcaption>{cap}</figcaption></figure></div>'

def keep(*xs): return '<div class="keep">' + "".join(xs) + "</div>"

S = []
a = S.append

# ───────────── 표지
a('<section class="cover"><div class="ct">ThermoFlow-EDU 2.0</div><div class="cs">실습 매뉴얼</div><div class="ca">20251253 이경진</div></section>')

# ───────────── 1장
a('<h1>1. 장비 구성 및 작동 원리</h1>')
a('<h2>1.1 실습 목표</h2>')
a('<p>이 실습에서는 반도체 패키징의 모세관 언더필 공정을 가상 실험실에서 직접 운전한다. 실습을 마친 학생은 다음 내용을 설명할 수 있어야 한다.</p>')
a(ol(["간극, 온도, 수지 공급량이 충전 시간에 미치는 영향",
      "범프 배열이 수지 선단의 형태와 보이드 발생에 미치는 영향",
      "장비가 고장을 감지하고 보호 정지를 수행하는 방식",
      "품질 기준과 공정 제약을 만족하는 공정 조건을 선택하는 방법"]))
a('<h2>1.2 모세관 언더필 공정의 원리</h2>')
a('<p>언더필은 플립칩 패키지에서 칩과 기판 사이의 좁은 틈을 에폭시 수지로 채우는 공정이다. 칩과 기판은 열팽창 계수가 달라 온도가 바뀔 때마다 솔더 범프에 응력이 집중된다. 틈을 수지로 채우면 이 응력이 넓게 분산되어 범프 균열을 막을 수 있다. 모세관 언더필은 칩 가장자리에 수지를 공급하고, 좁은 간극이 만드는 모세관 압력으로 수지를 안쪽까지 끌어들이는 방식이다.</p>')
a('<p>간극이 h 인 평행판 사이에서 모세관 압력은 다음과 같다. 간극이 좁을수록 모세관 압력은 커지지만, 수지가 흐르는 통로의 유동 저항은 h³ 에 반비례하여 더 크게 증가한다. 그 결과 길이 L 을 채우는 데 걸리는 시간은 간극에 반비례하고 점도에 비례한다(Washburn 식).</p>')
a('<div class="eq">P<sub>c</sub> = 2γ cos θ / h&emsp;&emsp;&emsp;t<sub>fill</sub> = 6μL² / (h² P<sub>c</sub>)&emsp;→&emsp;t<sub>fill</sub> ∝ μ / h</div>')
a(side('<p>수지의 점도 μ 는 온도가 높아지면 다음 식과 같이 지수적으로 감소한다.</p><div class="eq">μ(T) = μ<sub>ref</sub> · exp[ B (1/T − 1/T<sub>ref</sub>) ]</div><p>범프가 있으면 수지 선단이 범프 양쪽으로 갈라졌다가 다시 합류하는데, 이때 공기가 빠져나가지 못하고 갇히면 보이드가 된다. 오른쪽 그림은 이 장비의 모사 셀 구성으로, 개방 저장부의 수지가 모세관력으로 셀 안에 끌려 들어간다.</p>', R + "/report/final/img/f_cuf_cell.png", "모사 셀의 단면 구성 (간극과 범프는 과장하여 표시)", 54))
a('<h2>1.3 장비 구성 및 주요 기능</h2>')
a(table("장비 구성", ["구성 요소", "역할"], [
    ["모사 셀", "투명 석영 상판과 범프 기판으로 구성하며, 관찰 영역은 20 × 20 mm, 간극은 100, 200, 300 µm 이다."],
    ["히터 및 확산판", "셀 온도를 25–65 °C 범위에서 유지한다. 개선 제어 방식에서는 모델 추종 제어를 사용한다."],
    ["개방 저장부 및 시린지", "시린지가 개방 저장부에 수지를 보충한다. 셀에는 압력을 가하지 않는다."],
    ["상부 카메라", "수지 선단과 보이드를 촬영하고, 개선된 영상처리 알고리즘이 선단 위치를 계산한다."],
    ["안전 회로", "2채널 비상정지, 2채널 가드, 85 °C 온도 리미터, 감시형 리셋으로 구성한다."]], [24, 76]))
a('<div class="note">셀 내부의 충전 구동력은 모세관력뿐이다. 시린지 유량을 높여도 셀 안의 흐름을 밀어 주지는 않으며, 시린지는 저장부의 수지가 부족해지지 않도록 보충하는 역할만 한다.</div>')

# ───────────── 2장
a('<h1>2. 프로그램 실행 및 화면 구성</h1>')
a('<h2>2.1 프로그램 실행 방법</h2>')
a(table("실행 방법", ["실행 방식", "실행 방법 및 기능"], [
    ["기본 실행", "09_Executable_Simulator 폴더의 ThermoFlow2_Simulator.html 을 Chrome 또는 Edge 로 열거나 Start_Simulator.bat 을 실행한다. 브라우저 안에서 0.4 mm 격자로 계산한다."],
    ["정밀 계산 모드", "Start_Precision_Mode.bat 을 실행하면 Python 서버가 실행되며 브라우저가 열린다. 하단 메뉴의 ‘Python 정밀 계산’에서 현재 조건을 0.25 mm 격자로 다시 계산한다. Python 3.10 이상이 필요하며, 계산에는 수십 초에서 수 분이 걸린다."],
    ["온라인 실습 홈페이지", "https://claude.ai/artifact/Xvbr2jUyMfFSHAhWeqhQHg#lab 에 접속한다. 설치 없이 브라우저에서 바로 실행된다."]], [22, 78]))
a(side('<p>기본 실행과 정밀 계산 모드는 같은 화면을 사용한다. 정밀 계산 모드에서만 하단 메뉴의 ‘Python 정밀 계산’이 연결 상태로 표시되며, 버튼을 누르면 로컬 Python 솔버가 현재 조건을 더 조밀한 격자로 계산하여 브라우저 계산 결과와 함께 보여 준다.</p>', "img/py.png", "정밀 계산 모드의 연결 상태와 계산 결과", 52))
a(side('<p>통합 3D 시뮬레이터는 장비 운전, 제어, 고장 대응까지 포함한 가상 장비이다. 온라인 실습 홈페이지는 상단 탭에서 ‘① 3D 가상 실험실’과 ‘② 공정 조건 실습실’을 전환하는 구조이며, ①은 통합 3D 시뮬레이터를 그대로 탑재한 것이다. ②에서는 간극, 범프 배열, 설정 온도, 시린지 유량, 초기 저장량, 제어·공급 로직(1.0 선행 장비, 2.0 최종), 계산 격자를 선택한 뒤 ‘실행’을 누른다. 계산이 진행되는 동안 충전 지도에 수지와 보이드가 표시되고, 계산이 끝나면 충전 시간, 보이드 면적률, 예열 정착 시간, 사이클 시간이 결과 지표로 정리된다. ‘실험 묶음 실행’을 이용하면 여러 조건을 한 번에 계산하여 하단의 실행 기록 표에 누적할 수 있다. 수업 시간 외에 공정 변수와 충전 결과의 관계를 반복하여 탐구할 때 사용한다.</p>', V4 + "/cap/hp_c_lab.png", "온라인 실습 홈페이지의 공정 조건 실습실 (왼쪽: 조건 설정, 가운데: 셀 충전 지도, 오른쪽: 결과 지표)", 50))
a('<h2>2.2 화면 구성 및 주요 기능</h2>')
a(fig(R + "/manual/img/ui_annotated.png", "통합 3D 시뮬레이터의 화면 구성 (번호는 아래 표 참조)", 84))
a(table("화면 구성", ["번호", "영역", "기능"], [
    ["1", "모드 및 제어 로직", "실습 모드 / 운전 모드, 제어 로직, 배속, 경과 시간, 운전 상태"],
    ["2", "상태 표시줄", "셀 온도, 히터 출력, 충전률, 보이드, 선단 위치, 저장부, 토출 유량, 사이클, 고장"],
    ["3", "공정 조건", "간극, 셀 종류, 범프, 설정 온도, 공급 유량, 초기 저장량, 단열판, 외기 온도"],
    ["4", "유체 물성", "수지 종류, 45 °C 점도, 활성화 온도 B, 접촉각"],
    ["5", "조작 버튼", "조건 적용 · 초기화, START(운전 시작), E-STOP(비상정지), RESET(초기화), 커버 열기, 운전 기록 CSV 저장"],
    ["6", "고장 주입", "8가지 고장을 임의로 발생시킨다 (실습 모드에서만 표시)."],
    ["7", "3D 장비", "드래그로 회전, 휠로 확대하며, 부품을 누르면 사양과 도면 번호가 표시된다. 시점 전환, 분해, 투시 기능을 제공한다."],
    ["8", "그래프", "셀 온도, 히터 출력, 선단 위치, 충전률 · 저장부 · 보이드의 시간 변화"],
    ["9", "셀 관찰 및 영상 분석", "충전 영역, 보이드, 영상으로 측정한 선단, 품질 판정, 이벤트 로그"],
    ["10", "하단 메뉴", "학생 실험 A–E, 1.0 / 2.0 비교, 공정 조건 추천, Python 정밀 계산, 모델 · 한계"]], [8, 24, 68]))
a('<h2>2.3 실습 모드 및 운전 모드</h2>')
a('<p>실습 모드에서는 고장 주입 기능과 단계별 안내가 표시된다. 운전 모드에서는 고장 주입 기능을 숨기고 실제 장비와 같은 조작만 남긴다. 처음 실습할 때는 실습 모드로 시작한다.</p>')
a('<p>화면 상단의 ‘제어 로직’ 선택 항목에서 ‘2.0 (최종)’은 최종 개선 장비의 개선 제어 방식을, ‘1.0 (선행 모델)’은 중간고사 장비의 기존 제어 방식을 뜻한다. 이 매뉴얼에서는 두 방식을 각각 개선 제어 방식과 기존 제어 방식으로 부른다.</p>')
a(side('<p>3D 장비에서 부품을 누르면 해당 부품의 사양과 도면 번호가 표시된다. 오른쪽 그림은 히터를 선택한 화면이다. 상단의 시점 버튼으로 전체, 셀, 공급부, 제어함을 확대하여 볼 수 있다.</p>', V4 + "/cap/part_heater.png", "부품 정보 화면 (히터 선택)", 50))

# ───────────── 3장
a('<h1>3. 장비 조작 방법</h1>')
a('<h2>3.1 정상 운전 방법</h2>')
a(ol(["공정 조건에서 간극 200 µm, 셀 종류 Inline, 설정 온도 45 °C, 공급 유량 25 µL/min, 초기 저장량 225 µL 를 설정하고 ‘조건 적용 · 초기화’를 누른다.",
      "START 를 누른다. 운전 상태가 SELF_TEST(자가진단) → IDLE(대기) → PREHEAT(예열) → STABLE(온도 안정) → PRIMING(프라이밍) → DISPENSING(수지 공급) → DONE(운전 완료) 순서로 바뀌는 것을 확인한다.",
      "배속을 10× 로 설정하여 예열 구간을 빠르게 진행한다.",
      "DISPENSING 상태에서 셀 관찰 화면을 보며 범프 사이에서 진행되는 수지 선단의 변화를 관찰한다.",
      "DONE 상태가 되면 상태 표시줄과 셀 관찰 화면에서 충전 시간, 보이드, 품질 판정 결과를 기록한다.",
      "‘운전 기록 CSV 저장’을 눌러 시간별 운전 기록을 저장한다."]))
a(fig(V4 + "/img/s_steps.png", "정상 운전의 단계별 화면 (200 µm 정렬 범프 셀, 45 °C, 25 µL/min). 이 조건에서 충전 시간은 약 14.9 s, 보이드는 약 3.7 % 였다.", 80))
a(side('<p>DONE 은 수지가 셀 끝까지 도달하여 충전이 완료되었다는 뜻이며, 품질 기준 충족과는 구분된다. 품질 판정은 보이드 면적률이 3 % 이하인지를 별도로 판정한다. 앞의 정상 운전 예시는 충전은 완료되었지만 보이드가 기준을 넘어 불합격으로 판정된다.</p>'+'<p>그래프에서 셀 온도가 설정값에 도달해 안정되는 시점, 수지 공급이 시작되는 시점, 선단 위치가 증가하는 기울기의 변화를 확인한다. 선단이 진행할수록 유동 저항이 커지므로 선단 속도가 점차 느려진다.</p>', V4 + "/img/c_run.png", "같은 운전의 기록 CSV 로 그린 시간별 그래프", 44))
a('<h2>3.2 비상정지 및 초기화</h2>')
a('<div class="side"><div class="st">' + ol([
    "운전 중 E-STOP 을 누른다. 운전 상태가 FAULT(고장 정지)로 바뀌고 히터와 모터 출력이 0 이 된다.",
    "고장 원인을 해소한다. E-STOP 의 경우 비상정지를 해제한다.",
    "RESET 을 눌렀다 뗀다. 운전 상태가 IDLE(대기)로 돌아간다. 장비는 스스로 다시 시작하지 않는다.",
    "다시 운전하려면 START 를 누른다."]) +
  '<div class="note">리셋은 고장이 발생한 뒤 RESET 버튼을 한 번 놓았다가 다시 누를 때만 인정된다(감시형 리셋). 고장 원인이 남아 있거나 접점 용착(EDM)이 감지되면 리셋이 거부되며, RESET 을 5 s 이상 계속 누르면 RESET_STUCK 고장으로 판정한다. 버튼이 고착되어도 장비가 의도치 않게 다시 시작하지 않도록 하기 위한 기능이다.</div></div>'
  f'<figure class="sf"><img src="{P("img/estop_log.png")}"><figcaption>E-STOP 과 감시형 리셋의 이벤트 로그</figcaption></figure></div>')
a('<h2>3.3 고장 코드 및 대응 방법</h2>')
a(table("고장 코드", ["화면 코드", "의미", "확인 사항"], [
    ["ESTOP", "비상정지", "비상정지 해제 후 리셋"], ["INTERLOCK", "운전 중 커버 열림", "커버를 닫고 리셋"],
    ["GUARD", "가드 2채널 불일치", "가드 스위치 배선의 지락 및 단선 점검"], ["OVERTEMP", "과열", "온도센서, 히터 출력 고착, 냉각 상태"],
    ["SENSOR", "온도센서 이상", "PT100 배선"], ["COOLING", "냉각 이상", "배기 팬, 필터"],
    ["MOTOR", "모터 탈조", "리드스크루 걸림, 시린지"], ["COMM", "통신 두절", "USB 케이블, 제어보드"],
    ["VISION", "영상 추적 실패", "카메라 가림, 마커, 조명"], ["SUPPLY", "공급 부족", "시린지 잔량, 공급 유량"],
    ["EDM", "접점 용착", "접촉기 K1·K2 점검 (리셋 거부)"], ["RESET_STUCK", "리셋 버튼 고착", "리셋 버튼"]], [20, 28, 52], cls="compact"))
a(side('<p>여러 고장이 동시에 발생하면 모든 코드를 기록하고, 처음 원인이 된 코드를 1차 원인으로 표시한다. 예를 들어 냉각 팬이 정지하여 과열이 발생하면 COOLING 이 1차 원인이다. 개선 제어 방식은 고장 발생 시 보호 정지를 수행하고 이벤트 로그에 1차 원인을 함께 기록한다.</p><p>오른쪽 로그는 냉각 팬 정지와 가드 채널 지락을 주입했을 때의 기록이다. 고장 주입 시각, 운전 상태 전환, 1차 원인이 순서대로 남는다.</p>', "img/logs2.png", "이벤트 로그 확대 (왼쪽: 냉각 팬 정지, 오른쪽: 가드 채널 지락)", 50))
a(fig(V4 + "/img/s_faults.png", "대표적인 고장 주입 결과. 각 고장에서 보호 정지가 수행되고 1차 원인이 기록된다.", 84))

# ───────────── 4장
a('<h1>4. 공정 실습</h1>')
a('<p>각 실험은 예측, 실행, 비교, 기록의 순서로 진행한다. 실험 A–E 는 하단 메뉴의 ‘학생 실험 A–E’에서 실험을 선택하고, 표의 ‘내 예측’ 칸에 예측값을 먼저 입력한 뒤 ‘시뮬레이션 실행’을 누른다. 실험 F 는 하단 메뉴의 ‘공정 조건 추천’에서 진행한다. 결과는 매뉴얼의 기록표에 직접 기록한다.</p>')

def lab(title, purpose, cond, steps, record, figs, qs, sf=None):
    out = [keep(f'<h2 class="lab">{title}</h2>', '<h3>실험 목적</h3>', f'<p>{purpose}</p>', '<h3>실험 조건</h3>', f'<p>{cond}</p>'),
           keep('<h3>실험 방법</h3>', ol(steps), '<h3>결과 기록표</h3>', record)]
    out += figs
    if sf: out.append(side('<h3>결과 해석 및 확인 문제</h3>' + ''.join(qs), *sf))
    else: out.append(keep('<h3>결과 해석 및 확인 문제</h3>', *qs))
    return "".join(out)

a(lab("실험 A. 간극에 따른 충전 시간",
      "간극이 모세관 압력과 유동 저항에 미치는 영향을 이해하고, 간극과 충전 시간의 관계를 확인한다.",
      "설정 온도 45 °C, 공급 유량 25 µL/min, 초기 저장량 225 µL, 평판(Plain) 셀. 간극 100, 200, 300 µm.",
      ["200 µm 평판 셀의 충전 시간을 약 13.4 s 로 두고, t<sub>fill</sub> ∝ 1/h 관계를 이용하여 100 µm 와 300 µm 의 충전 시간을 예측한다.",
       "예측값을 입력하고 시뮬레이션을 실행한다.",
       "시뮬레이션 결과와 예측 오차를 기록한다."],
      rec("실험 A 결과 기록표", ["간극", "예측 충전 시간 [s]", "시뮬레이션 [s]", "오차 [%]"], ["100 µm", "200 µm", "300 µm"], [22, 26, 26, 26]),
      [],
      [q("문제 A1.", "간극이 절반으로 줄면 모세관 압력은 몇 배가 되는가? 유동 저항과 충전 시간은 각각 몇 배가 되는가?")],
      sf=("img/expA_z.png", "실험 A 실행 화면. 예측값을 입력한 뒤 ‘③ 시뮬레이션 실행’을 누른다.", 58)))

a(lab("실험 B. 온도에 따른 점도 변화",
      "온도에 따른 수지 점도 변화가 충전 시간에 미치는 영향을 확인한다.",
      "간극 200 µm, 평판 셀, 공급 유량 25 µL/min, 초기 저장량 225 µL. 설정 온도 35, 45, 55, 65 °C.",
      ["μ(T) 식과 B = 2811 K 를 이용하여 각 온도의 점도비 μ(T)/μ(45 °C) 를 계산한다.",
       "충전 시간이 점도에 비례한다는 관계를 이용하여 각 온도의 충전 시간을 예측한다.",
       "예측값을 입력하고 시뮬레이션을 실행한 뒤 결과와 오차를 기록한다."],
      rec("실험 B 결과 기록표", ["설정 온도", "μ/μ<sub>45</sub> (계산)", "예측 [s]", "시뮬레이션 [s]", "오차 [%]"], ["35 °C", "45 °C", "55 °C", "65 °C"], [18, 21, 20, 21, 20], pre={1: {1: "1.00"}}),
      [],
      [q("문제 B1.", "설정 온도를 10 °C 올렸을 때 충전 시간이 줄어드는 비율은 온도 구간마다 같은가? 그 이유를 μ(T) 식으로 설명하시오.")]))

a(lab("실험 C. 수지 공급 부족",
      "저장부의 수지량과 시린지 공급 유량이 충전에 미치는 영향을 확인하고, 기존 제어 방식과 개선 제어 방식의 공급 제어를 비교한다.",
      "간극 200 µm, 설정 온도 45 °C. 초기 저장량 225, 65 µL 와 공급 유량 25, 1 µL/min 의 네 가지 조합. 비교 운전은 초기 저장량 30 µL, 공급 유량 1 µL/min.",
      ["셀 체적(20 × 20 mm × 200 µm = 80 µL)과 초기 저장량을 비교하여 공급이 충전을 제한할 조건을 예측한다.",
       "‘학생 실험 A–E’의 실험 C 를 실행하고 ‘공급 제한’ 열을 확인한다.",
       "메인 화면에서 초기 저장량 30 µL, 공급 유량 1 µL/min 으로 설정하고 기존 제어 방식과 개선 제어 방식으로 각각 운전한다.",
       "두 방식의 충전 진행 과정과 결과를 비교하여 기록한다."],
      rec("실험 C 결과 기록표", ["초기 저장량 / 공급 유량", "공급 제한 예측 (예/아니오)", "충전 시간 [s]", "공급 제한 (시뮬레이션)"],
          ["225 µL / 25 µL/min", "225 µL / 1 µL/min", "65 µL / 25 µL/min", "65 µL / 1 µL/min"], [28, 26, 20, 26]) +
      rec("실험 C 제어 방식 비교 (초기 저장량 30 µL, 공급 유량 1 µL/min)", ["제어 방식", "최종 충전률 [%]", "충전 완료 시간 [s]", "관찰 내용"],
          ["기존 제어 방식 (1.0)", "개선 제어 방식 (2.0)"], [26, 20, 22, 32]),
      [],
      [q("문제 C1.", "개선 제어 방식의 공급 부족 피드백은 셀에 압력을 가하지 않고도 충전을 완료한다. 그 원리를 충전 구동력과 시린지의 역할로 설명하시오.")],
      sf=("img/short2.png", "공급 부족 조건의 셀 관찰 화면. 왼쪽: 기존 제어 방식에서는 저장부의 수지가 부족해지면 충전이 중단된다 (300 s 후 충전률 약 39 %). 오른쪽: 개선 제어 방식에서는 공급 부족 피드백이 시린지 공급량을 높여 약 59 s 에 충전을 마친다.", 44)))

a(lab("실험 D. 영상 오류 및 안전 제어",
      "영상 추적 실패와 가드 채널 이상이 발생했을 때 장비의 보호 동작을 확인하고, 두 제어 방식의 차이를 비교한다.",
      "실습 모드, 정상 운전 조건(3.1절). 고장 주입 항목: ‘카메라 가림(마커)’, ‘가드 채널 지락’.",
      ["실습 모드에서 정상 운전을 시작하고, DISPENSING(수지 공급) 상태가 되면 ‘카메라 가림(마커)’을 선택한다.",
       "영상 상태, 운전 상태, 이벤트 로그의 변화를 관찰하고 기록한다.",
       "고장 주입을 해제하고 RESET 과 START 로 운전을 재개한다.",
       "‘가드 채널 지락’을 선택하고 GUARD 고장이 발생하기까지 걸린 시간을 기록한다.",
       "제어 로직을 기존 제어 방식(1.0)으로 바꾸어 1–4 단계를 반복하고 차이를 기록한다."],
      rec("실험 D 결과 기록표", ["고장 주입 항목", "제어 방식", "운전 상태 변화", "표시된 고장 코드", "감지 시간 [s]"],
          ["카메라 가림(마커)", "카메라 가림(마커)", "가드 채널 지락", "가드 채널 지락"], [22, 18, 24, 20, 16],
          pre={0: {1: "개선 (2.0)"}, 1: {1: "기존 (1.0)"}, 2: {1: "개선 (2.0)"}, 3: {1: "기존 (1.0)"}}),
      [],
      [q("문제 D1.", "영상 신뢰도가 낮을 때 선단 위치를 추정하여 운전을 계속하는 것과 보호 정지하는 것 중 어느 쪽이 안전한가? 그 이유를 설명하시오.")],
      sf=("img/expD_z.png", "하단 메뉴의 실험 D 선택 화면", 46)))

a(lab("실험 E. 범프 배열에 따른 유동 특성",
      "범프 배열에 따라 수지 선단의 형태, 충전 시간, 보이드가 어떻게 달라지는지 확인한다.",
      "간극 100 µm, 설정 온도 45 °C, 공급 충분. 셀 종류: 평판(Plain), 정렬(Inline), 엇갈림(Staggered), 최적(Optimized).",
      ["범프가 있을 때 충전이 빨라질지 느려질지, 보이드가 늘어날지 줄어들지 예측한다.",
       "예측 충전 시간을 입력하고 시뮬레이션을 실행한 뒤 충전 시간과 보이드를 기록한다.",
       "메인 화면에서 같은 조건으로 정렬 셀과 최적 셀을 운전하고, 셀 관찰 화면에서 보이드 위치를 비교한다."],
      rec("실험 E 결과 기록표", ["셀 종류", "예측 충전 시간 [s]", "시뮬레이션 [s]", "보이드 [%]", "보이드 위치 관찰"],
          ["평판", "정렬", "엇갈림", "최적"], [16, 21, 19, 16, 28]),
      [],
      [q("문제 E1.", "범프의 높이와 지름을 줄이면 충전 시간과 보이드는 어떻게 변하는가? 그 대신 잃게 되는 것은 무엇인가?")],
      sf=("img/expE_z.png", "실험 E 실행 화면", 58)))

a(lab("실험 F. 공정 조건 최적화",
      "품질 기준과 공정 제약을 바꾸어 가며 추천 공정 조건이 어떻게 달라지는지 확인하고, 추천 결과를 실제 운전으로 검증한다.",
      "하단 메뉴 ‘공정 조건 추천’. 제약 조건 1: 보이드 상한 3 %, 온도 상한 65 °C, 수지 상한 260 µL. 제약 조건 2: 보이드 상한 2 %, 온도 상한 55 °C. 제약 조건 3: 보이드 상한 0.5 %.",
      ["제약 조건 1 을 입력하고 ‘추천 계산’을 눌러 추천 조건과 추천 이유를 기록한다.",
       "제약 조건 2 로 강화하고 다시 추천을 받는다.",
       "보이드 상한을 0.5 % 로 입력하고, ‘만족하는 조건이 없습니다’ 메시지에서 가장 많이 걸린 제약을 기록한다.",
       "추천 조건을 ‘추천 조건을 장비에 적용’으로 적용하고, 메인 화면에서 운전하여 추천표의 사이클 시간과 비교한다."],
      rec("실험 F 결과 기록표", ["제약 조건", "온도 [°C]", "간극 [µm]", "유량 [µL/min]", "저장량 [µL]", "셀", "보이드 [%]", "사이클 [s]"],
          ["조건 1", "조건 2", "조건 3"], [13, 11, 11, 13, 13, 13, 12, 14]) +
      rec("실험 F 추천 결과 검증", ["항목", "추천표 값", "메인 화면 운전 결과", "차이 및 원인"],
          ["사이클 시간 [s]", "조건 3 에서 가장 많이 걸린 제약"], [26, 20, 24, 30]),
      [fig("img/rec_custom_z.png", "제약 조건 입력과 추천 결과 (보이드 상한 2 %, 온도 상한 55 °C)", 96), fig("img/rec_none_z.png", "제약을 만족하는 조건이 없을 때의 안내", 72)],
      [q("문제 F1.", "추천 결과는 미리 계산한 360개 조건 중에서 선택된다. 이 방법의 장점과 한계를 설명하시오.")]))

# ───────────── 5장
a('<h1>5. 문제 해결 및 안전 수칙</h1>')
a('<h2>5.1 주요 오류 및 해결 방법</h2>')
a(table("주요 오류 및 해결 방법", ["증상", "해결 방법"], [
    ["HTML 파일을 열었지만 3D 화면이 표시되지 않음", "최신 Chrome 또는 Edge 로 연다. 그래픽 가속이 꺼져 있으면 켠다."],
    ["START 를 눌러도 운전이 시작되지 않음", "FAULT 상태이면 고장 원인을 해소하고 RESET 을 눌렀다 뗀 뒤 START 를 누른다. 커버가 열려 있으면 닫는다."],
    ["‘Python 정밀 계산’이 연결되지 않음", "Start_Precision_Mode.bat 으로 실행했는지 확인한다. Python 3.10 이상이 필요하다."],
    ["계산 속도가 느림", "배속을 낮추거나 다른 탭을 닫는다. 실험 탭의 계산은 수 초에서 수십 초가 걸린다."],
    ["CSV 파일이 저장되지 않음", "브라우저의 다운로드 허용 설정을 확인한다."]], [40, 60]))
a('<h2>5.2 장비 안전 수칙</h2>')
a('<p>다음 수칙은 장비를 실제로 제작하여 운전하는 경우에 적용한다. 가상 운전에서는 같은 안전 기능이 프로그램 안에서 동일한 논리로 모사되므로, 학생은 가상 운전을 통해 각 기능의 동작을 미리 확인할 수 있다.</p>')
a(ol(["히터 운전 중에는 셀 모듈과 확산판을 맨손으로 만지지 않는다 (최대 설정 온도 65 °C).",
      "커버를 연 상태로 운전하지 않는다. 운전 중 가드가 열리면 장비는 보호 정지를 수행한다.",
      "고장으로 정지한 뒤에는 원인을 확인하고 해소한 다음 리셋한다.",
      "수지와 세척 용제는 환기가 되는 곳에서 다루고, 장갑과 보안경을 착용한다."]))
a('<h2>5.3 실습 모델의 적용 범위</h2>')
a('<p>가상 실험실의 결과는 교육용 축소 모델(2차원 Hele-Shaw 유동 모델, 2극 열 모델)의 계산값이다. 실제 수지와 셀에서는 표면 오염, 점도 편차, 간극 편차 때문에 결과가 달라질 수 있다. 실제 장비에서는 촬영 영상으로 모델 계수를 보정하여 이 차이를 줄일 수 있으나, 영상 기반 보정은 이 매뉴얼의 실험 A–F 에 포함되지 않는다.</p>')

CSS = r"""
@page { size: A4; margin: 15mm 17mm 15mm 17mm;
  @bottom-center { content: counter(page); font-family: Pretendard; font-size: 9pt; color: #444; } }
@page :first { @bottom-center { content: none; } }
html { font-family: Pretendard, sans-serif; font-size: 9.6pt; color: #111; line-height: 1.52; }
body { margin: 0; counter-reset: fig tab; }
p { margin: 0 0 2.4mm; text-align: justify; word-break: keep-all; }
.cover { height: 255mm; display: flex; flex-direction: column; justify-content: center; align-items: center; break-after: page; }
.ct { font-size: 30pt; font-weight: 700; letter-spacing: -0.3pt; }
.cs { font-size: 20pt; font-weight: 500; margin-top: 4mm; }
.ca { font-size: 12pt; margin-top: 70mm; }
h1 { font-size: 16pt; font-weight: 700; margin: 6mm 0 2.5mm; break-after: avoid; }
h2 { font-size: 12.5pt; font-weight: 700; margin: 5mm 0 2mm; break-after: avoid; }
h2.lab { margin-top: 5mm; }
h3 { font-size: 10.5pt; font-weight: 700; margin: 3mm 0 1.2mm; break-after: avoid; }
h1 + h2 { margin-top: 2mm; }
ol { margin: 0 0 2.4mm; padding-left: 6mm; } li { margin-bottom: 0.8mm; word-break: keep-all; }
.eq { text-align: center; font-size: 11pt; margin: 2mm 0 3mm; }
.note { background: #f3f3f3; padding: 2.6mm 3.5mm; margin: 2mm 0 3mm; word-break: keep-all; }
figure { margin: 2mm auto 3mm; break-inside: avoid; text-align: center; }
figure img { width: 100%; display: block; margin: 0 auto; border: 0.3pt solid #bbb; }
.pair { display: flex; justify-content: space-between; align-items: flex-start; }
.pair img { border: 0.3pt solid #bbb; }
figcaption { font-size: 9pt; color: #222; margin-top: 1.6mm; word-break: keep-all; }
figcaption::before { counter-increment: fig; content: "그림 " counter(fig) ". "; font-weight: 600; }
table { width: 100%; border-collapse: collapse; margin: 1.2mm 0 3mm; break-inside: avoid; font-size: 9.3pt; }
caption { caption-side: top; text-align: left; font-size: 9pt; font-weight: 600; padding-bottom: 1.4mm; }
caption::before { counter-increment: tab; content: "표 " counter(tab) ". "; }
thead th { background: #f2f2f2; font-weight: 600; text-align: left; border-top: 0.9pt solid #111; border-bottom: 0.6pt solid #111; padding: 1.6mm 2.2mm; }
td { border-bottom: 0.3pt solid #c8c8c8; padding: 1.5mm 2.2mm; vertical-align: top; word-break: keep-all; }
tbody tr:last-child td { border-bottom: 0.9pt solid #111; }
table.compact td { padding: 1.05mm 2.2mm; }
table.rec td { height: 5.8mm; vertical-align: middle; }
table.rec td:first-child { white-space: nowrap; }
.keep { break-inside: avoid; }
.q { background: #f3f3f3; padding: 2.4mm 3.5mm; margin: 1mm 0 2mm; }
.q b { margin-right: 1.5mm; }
.side { display: flex; gap: 6mm; align-items: flex-start; break-inside: avoid; }
.side .st { flex: 1; }
.side .sf { width: 44%; margin: 0; }
.pair2 { display: flex; justify-content: space-between; align-items: flex-start; break-inside: avoid; } .pair2 figure { margin: 2mm 0 3mm; }
"""
html = f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>ThermoFlow-EDU 2.0 실습 매뉴얼</title><style>{CSS}</style></head><body>{"".join(S)}</body></html>'
open(os.path.join(H, "manual.html"), "w", encoding="utf-8").write(html)
js = """const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://%s',{waitUntil:'networkidle'});await p.pdf({path:'%s',preferCSSPageSize:true,printBackground:true});await b.close()})();""" % (
    os.path.join(H, "manual.html"), os.path.join(H, "ThermoFlow2_Laboratory_Manual.pdf"))
open(os.path.join(H, "pdf.js"), "w").write(js)
subprocess.run(["node", os.path.join(H, "pdf.js")], check=True)
print(subprocess.run(["pdfinfo", os.path.join(H, "ThermoFlow2_Laboratory_Manual.pdf")], capture_output=True, text=True).stdout.split("Pages:")[1].split("\n")[0].strip(), "pages")
