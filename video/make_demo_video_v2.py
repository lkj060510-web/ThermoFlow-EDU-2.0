"""시연 영상 편집 (무음, 한국어 자막, 과학 용어는 영어 표기).

입력: video/build/demo_raw.mp4 + demo_marks.json (record_demo.py)
출력: video/ThermoFlow2_Demo.mp4, video/ThermoFlow2_Demo.srt

장면은 녹화 표시(s_*, e_*) 사이만 잘라 이어 붙이므로 계산 대기로 화면이 멈춘 구간은 들어가지 않는다.
"""
import json, os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "video", "build"); SEG = os.path.join(B, "demo_seg_v2"); os.makedirs(SEG, exist_ok=True)
FONT = "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"; FONTB = "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf"
W, H, FPS = 1920, 1080, 25
NAVY = (22, 38, 64)
raw = json.load(open(os.path.join(B, "demo_marks_v2.json")))
M = {k: v for k, v in raw}
INFO = {k.split(":", 1)[0]: k.split(":", 1)[1] for k, _ in raw if ":" in k}
F0 = M["first_frame"]


def font(sz, b=False): return ImageFont.truetype(FONTB if b else FONT, sz)


def card(name, title, sub=None, bullets=None):
    im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im)
    d.rectangle([0, H - 14, W, H], fill=(56, 189, 248))
    y = 300 if not bullets else 170
    d.text((W // 2, y), title, font=font(76, True), fill="white", anchor="mm")
    if sub: d.text((W // 2, y + 95), sub, font=font(38), fill=(170, 200, 230), anchor="mm")
    if bullets:
        y += 190
        for b in bullets:
            d.text((330 if not b[0].isdigit() else 700, y), ("" if b[0].isdigit() else "•  ") + b, font=font(40), fill=(230, 238, 246)); y += 70
    p = os.path.join(SEG, f"card_{name}.png"); im.save(p); return p


def rtime(t): return max(3.0, len(t) / 8.5)


SEGS = []
def clip(scenes, texts, max_speed=2.0): SEGS.append(dict(kind="clip", scenes=scenes, texts=texts, max_speed=max_speed))
def still(img, texts, extra=0.8): SEGS.append(dict(kind="img", img=img, texts=texts, extra=extra))


still(card("title", "ThermoFlow-EDU 2.0", "모세관 언더필 교육용 장비 · 3D 시뮬레이터 시연"),
      ["ThermoFlow-EDU 2.0은 모세관 언더필(CUF) 공정을 학생이 직접 예측하고 확인하는 교육용 장비입니다.",
       "이 영상은 브라우저에서 실행되는 3D 시뮬레이터로 장비의 구조와 동작을 보여 드립니다."])
still(card("order", "설명 순서", None, ["1. 장비 구조", "2. 정상 운전", "3. 고장과 안전 기능", "4. 학생 실험 A–E", "5. 공정 조건 추천"]),
      ["설명 순서는 다음과 같습니다. 1. 장비 구조, 2. 정상 운전, 3. 고장과 안전 기능, 4. 학생 실험 A부터 E, 5. 공정 조건 추천입니다."], extra=1.5)
still(card("sec1", "1. 장비 구조"), ["1. 먼저 장비 구조를 설명하겠습니다."], extra=0.4)
clip(["overview"], ["장비 전체 조립 모델입니다. 마우스로 돌려 보고, 버튼으로 셀, 공급부, 제어함 화면을 전환할 수 있습니다.",
                    "위쪽에 카메라와 링 조명, 가운데에 히터가 달린 관찰 셀, 오른쪽에 시린지 공급부, 뒤쪽에 제어함이 있습니다."])
clip(["parts"], ["부품을 클릭하면 역할, 재질, 크기, 도면 번호가 표시됩니다."])
clip(["explode"], ["분해 기능으로 관찰 셀을 펼치면 단열판, 히터, 확산판, 기판, 스페이서, 범프, 석영 상판이 차례로 쌓인 구조를 볼 수 있습니다.",
                   "투시 모드로 가드와 제어함 내부의 부품 배치도 확인할 수 있습니다."])
still(card("sec2", "2. 정상 운전"), ["2. 이제 정상 운전 과정을 설명하겠습니다."], extra=0.4)
clip(["run"], ["간극 200 μm, 범프 셀, 45 °C, 공급 유량 25 μL/min 조건으로 운전합니다.",
               "시작 버튼을 누르면 자체 점검, 예열, 온도 안정화, 프라이밍, 수지 공급 순서로 진행됩니다.",
               "히터는 모델추종 PI 제어로 목표 온도를 넘지 않고 빠르게 도달합니다.",
               "공급이 시작되면 Hele-Shaw 유동 모델이 수지의 흐름을 계산하고, 오른쪽 셀 화면에 채워진 영역과 보이드가 표시됩니다.",
               "아래 그래프는 온도, 히터 전력, 수지 선단 위치, 충전률입니다. 셀이 다 채워지면 운전이 끝납니다."], max_speed=2.5)
still(card("sec3", "3. 고장과 안전 기능"), ["3. 이제 고장이 났을 때 장비가 어떻게 대응하는지 설명하겠습니다."], extra=0.4)
clip(["fault"], ["예열 중에 냉각 팬이 멈춘 상황을 만들어 보겠습니다.",
                 "안전 감시기가 즉시 고장 상태로 전환하여 히터와 모터 전원을 차단하고, 고장의 근본 원인을 화면에 표시합니다.",
                 "원인을 해결한 뒤 리셋 버튼을 눌렀다 떼야 대기 상태로 돌아갑니다."])
clip(["estop"], ["운전 중 비상정지 버튼을 누르면 바로 출력이 차단됩니다. 비상정지를 풀어도 자동으로 다시 시작하지 않고, 리셋 후 시작 버튼을 다시 눌러야 합니다."])
clip(["guard"], ["안전 가드는 두 개의 채널로 감시합니다. 한 채널의 배선이 끊기거나 접지되면 두 채널 값이 어긋나 가드 고장으로 판정합니다."])
still(card("sec4", "4. 학생 실험 A–E"), ["4. 이제 학생 실험 A부터 E까지 설명하겠습니다. 모든 실험은 학생이 결과를 먼저 예측해 입력한 뒤, 시뮬레이션 결과와 비교하는 방식입니다."], extra=0.4)
clip(["labA", "labA_res"], ["실험 A는 간극의 영향입니다. 간극별 충전 시간을 예측하고 실행하면, 예측값, 결과, 오차가 표와 그래프로 나옵니다.",
                            "간극이 넓을수록 충전이 빨라지며, 간극이 두 배가 되면 충전 시간이 약 절반이 되는 것을 확인할 수 있습니다."])
clip(["labB", "labB_res"], ["실험 B는 온도의 영향입니다. 온도가 오르면 수지 점도가 크게 낮아져 충전이 빨라지는 것을 확인합니다."])
clip(["labC", "labC_res"], ["실험 C는 공급량의 영향입니다. 공급 유량이 모세관 흡입 속도를 따라가지 못하면 저장부가 비어 충전이 멈추는 현상을 관찰합니다."])
clip(["labD_intro", "labD"], ["실험 D는 고장 대응입니다. 고장을 주입했을 때 장비가 멈추고 원인을 표시하는 과정을 학생이 직접 확인합니다."])
clip(["expE_intro", "expE"], ["실험 E는 범프 배치의 영향입니다. 최적화한 범프 배치와 기본 배치를 같은 조건에서 운전하여 충전 시간과 보이드를 비교합니다."])
still(card("sec5", "5. 공정 조건 추천"), ["5. 마지막으로 공정 조건 추천 기능을 설명하겠습니다."], extra=0.4)
clip(["rec"], ["보이드 상한과 온도 상한 같은 조건을 정하면, 이를 만족하는 조건 중 공정 시간이 가장 짧은 조건을 추천합니다."])
clip(["recrun"], ["추천 조건은 버튼 하나로 장비에 바로 적용할 수 있고, 적용한 뒤에도 같은 운전 순서와 안전 기능이 그대로 동작합니다."], max_speed=3.0)
still(card("end", "ThermoFlow-EDU 2.0", None, ["1. 장비 구조", "2. 정상 운전", "3. 고장과 안전 기능", "4. 학생 실험 A–E", "5. 공정 조건 추천"]),
      ["지금까지 장비 구조, 정상 운전, 고장과 안전 기능, 학생 실험, 공정 조건 추천을 차례로 보여 드렸습니다.",
       "시뮬레이터, 소스 코드, 설계 문서는 GitHub 저장소와 최종 제출 파일에서 확인할 수 있습니다."])


def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
def ass_t(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f"{h}:{m:02d}:{s:05.2f}"


ASS_HEAD = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,NanumBarunGothic,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H A0101010,0,0,0,0,100,100,0,0,3,14,0,2,120,120,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""".replace("&H A0", "&HA0")

RAW = os.path.join(B, "demo_raw_v2.mp4")
files, srt, t_acc = [], [], 0.0
for i, s in enumerate(SEGS):
    texts = s["texts"]; need = sum(rtime(t) for t in texts)
    out = os.path.join(SEG, f"s{i:02d}.mp4")
    if s["kind"] == "img":
        dur = need + s["extra"]; n = int(dur * FPS)
        fc = f"[0:v]scale=2016:1134,zoompan=z='1+0.03*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},format=yuv420p"
        vin = ["-i", s["img"]]
    else:
        vin = ["-i", RAW]
        parts = [(M["s_" + k] - F0, M["e_" + k] - F0) for k in s["scenes"]]
        pieces = [f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[p{k}]" for k, (a, b) in enumerate(parts)]
        L = sum(b - a for a, b in parts)
        speed = 1.0
        if L > need * 1.15: speed = min(s["max_speed"], L / (need * 1.1))
        dur = L / speed
        fc = ";".join(pieces) + f";{''.join(f'[p{k}]' for k in range(len(parts)))}concat=n={len(parts)}:v=1:a=0,setpts=PTS/{speed:.4f},fps={FPS},scale={W}:{H}:flags=lanczos,format=yuv420p"
    ass = os.path.join(SEG, f"s{i:02d}.ass"); tot = sum(rtime(t) for t in texts); t0 = 0.0; ev = []
    for t in texts:
        t1 = t0 + dur * rtime(t) / tot
        body = "\\N".join(textwrap.wrap(t, 40))
        ev.append(f"Dialogue: 0,{ass_t(t0)},{ass_t(t1 - 0.06)},D,,0,0,0,,{body}")
        srt.append((t_acc + t0, t_acc + t1 - 0.06, "\n".join(textwrap.wrap(t, 40)))); t0 = t1
    open(ass, "w", encoding="utf-8").write(ASS_HEAD + "\n".join(ev) + "\n")
    fc += f",ass={ass}[v]"
    if os.environ.get("DBG"): print(" ".join(["ffmpeg", *vin, "-filter_complex", fc, "-t", f"{dur:.3f}"]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vin, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-an", out], check=True)
    files.append(out); t_acc += dur
    print(i, s["kind"], s.get("scenes", ""), round(dur, 1))
lst = os.path.join(SEG, "list.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
OUTV = os.path.join(B, "ThermoFlow2_Demo_v2.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUTV], check=True)
with open(os.path.join(B, "ThermoFlow2_Demo_v2.srt"), "w", encoding="utf-8") as f:
    for k, (a, b, t) in enumerate(srt): f.write(f"{k + 1}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
print("total", round(t_acc, 1), "s ->", OUTV, "| info", INFO)
