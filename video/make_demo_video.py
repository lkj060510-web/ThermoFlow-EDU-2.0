"""시연 영상 편집 (무음, 한국어 자막, 과학 용어는 영어 표기).

입력: video/build/demo_raw.mp4 + demo_marks.json (record_demo.py)
출력: video/ThermoFlow2_Demo.mp4, video/ThermoFlow2_Demo.srt

장면은 녹화 표시(s_*, e_*) 사이만 잘라 이어 붙이므로 계산 대기로 화면이 멈춘 구간은 들어가지 않는다.
"""
import json, os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "video", "build"); SEG = os.path.join(B, "demo_seg"); os.makedirs(SEG, exist_ok=True)
FONT = "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"; FONTB = "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf"
W, H, FPS = 1920, 1080, 25
NAVY = (22, 38, 64)
raw = json.load(open(os.path.join(B, "demo_marks.json")))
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
            d.text((330, y), "•  " + b, font=font(40), fill=(230, 238, 246)); y += 70
    p = os.path.join(SEG, f"card_{name}.png"); im.save(p); return p


def rtime(t): return max(2.8, len(t) / 10.5)


SEGS = []
def clip(scenes, texts, max_speed=2.0): SEGS.append(dict(kind="clip", scenes=scenes, texts=texts, max_speed=max_speed))
def still(img, texts, extra=0.8): SEGS.append(dict(kind="img", img=img, texts=texts, extra=extra))


still(card("title", "ThermoFlow-EDU 2.0", "Capillary Underfill 교육 장비 · 3D Digital Twin 시연"),
      ["ThermoFlow-EDU 2.0 은 Capillary Underfill (CUF) 공정을 학생이 직접 예측하고 확인하는 교육용 장비입니다.",
       "이 영상은 browser 에서 실행되는 3D simulator 로 장비의 동작을 보여 줍니다."])
clip(["overview"], ["장비 전체 assembly 입니다. Mouse 로 회전하고, 버튼으로 cell · pump · control box view 를 전환합니다.",
                    "Frame 위에 camera 와 ring light, 가운데 heated cell, 오른쪽에 syringe pump, 뒤쪽에 control box 가 있습니다."])
clip(["parts"], ["부품을 선택하면 역할, 재질, 외형 치수, 도면 번호가 표시됩니다.",
                 "Heater, quartz cover, syringe barrel, camera, safety relay 를 차례로 선택했습니다."])
clip(["explode"], ["Explode slider 로 cell stack 을 펼칩니다. Thermal isolator, heater, spreader, substrate, spacer, bump, quartz 순서입니다.",
                   "X-ray mode 로 guard 와 control box 내부 배치를 확인합니다."])
clip(["run"], ["200 μm gap, inline bump cell 을 45 °C, 25 μL/min 으로 운전합니다.",
               "SELF_TEST → PREHEAT → STABLE → PRIMING → DISPENSING 순서로 state 가 바뀌고, heater 는 filtered model-following PI 로 overshoot 없이 setpoint 에 들어갑니다.",
               "Dispensing 이 시작되면 2D Hele-Shaw solver 가 flow front 를 계산하고, 오른쪽 cell view 에 filled area 와 void 가 표시됩니다.",
               "아래 graph 는 temperature, heater power, flow front position, fill ratio 입니다. Fill 이 끝나면 DONE 이 됩니다."], max_speed=2.5)
clip(["short1"], ["Reservoir 저장량 30 μL, 1 μL/min 의 supply-limited 조건입니다. 먼저 선행 모델 1.0 입니다.",
                  "1.0 은 reservoir 잔량을 감시하지 않아 flow front 가 느려진 채로 진행합니다."])
clip(["short2"], ["같은 조건에서 2.0 은 reservoir level 과 flow front 를 함께 보고 supply shortage 를 판단합니다.",
                  "공급량을 보정해 fill 을 끝까지 진행합니다."], max_speed=3.0)
clip(["fault"], ["Fault injection: 예열 중 cooling fan 정지를 주입합니다.",
                 "Supervisor 가 FAULT 로 latch 하고 heater 와 motor 출력을 차단하며, root-cause code 를 표시합니다. 원인을 해제하고 RESET 을 눌렀다 떼야 IDLE 로 돌아갑니다."])
clip(["estop"], ["운전 중 E-STOP 을 누르면 즉시 FAULT 가 되고 출력이 차단됩니다.",
                 "E-STOP 을 풀어도 auto-restart 는 없습니다. Monitored RESET 후 새 START 가 필요합니다."])
clip(["guard"], ["Guard 는 2-channel 로 감시합니다. 한 channel 의 short-to-ground 를 주입하면 두 channel 불일치로 GUARD fault 가 됩니다."])
clip(["labA"], ["학생 실험 A: gap 별 fill time 을 먼저 예측해 입력합니다."], max_speed=1.5)
clip(["labA_res"], ["Simulation 을 실행하면 예측과 simulation 결과, error 가 표로 나오고 graph 로 비교됩니다.",
                    "Gap 이 커질수록 capillary filling 이 빨라지는 경향을 학생이 직접 확인합니다."])
clip(["cmp"], ["1.0 / 2.0 비교 탭은 같은 조건에서 두 모델의 temperature settling, first delivery, fill time, fault handling 을 나란히 계산합니다."])
clip(["rec"], ["Process recommendation: void 상한과 temperature 상한을 바꾸면 조건을 다시 계산하고, 가장 짧은 cycle time 조건을 추천합니다.",
               "추천 조건을 장비에 바로 적용할 수 있습니다."])
clip(["recrun"], ["적용한 추천 조건으로 운전합니다. 같은 state machine 과 safety logic 이 그대로 동작합니다.",
                  "추천 계산은 cycle time 을 기준으로 하고, void 와 temperature 상한은 hard constraint 로 처리합니다."], max_speed=3.0)
clip(["expE_intro", "expE"], ["실험 E 는 bump 배치를 optimization 한 cell 과 기본 배치를 비교합니다.",
                              "같은 조건에서 fill time 과 void 를 비교해 bump layout 의 영향을 확인합니다."])
still(card("end", "ThermoFlow-EDU 2.0", None, [
    "3D assembly · part information · explode / X-ray view",
    "Temperature control: filtered model-following PI",
    "Precision dispensing: predictive braking priming",
    "Supply shortage feedback · 2-channel guard · monitored RESET",
    "Student labs A–E · 1.0 / 2.0 comparison · process recommendation"]),
      ["ThermoFlow-EDU 2.0 의 3D simulator 시연이었습니다.",
       "Simulator, source code, design document 는 GitHub repository 와 final package 에서 확인할 수 있습니다."])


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

RAW = os.path.join(B, "demo_raw.mp4")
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
        body = "\\N".join(textwrap.wrap(t, 46))
        ev.append(f"Dialogue: 0,{ass_t(t0)},{ass_t(t1 - 0.06)},D,,0,0,0,,{body}")
        srt.append((t_acc + t0, t_acc + t1 - 0.06, "\n".join(textwrap.wrap(t, 46)))); t0 = t1
    open(ass, "w", encoding="utf-8").write(ASS_HEAD + "\n".join(ev) + "\n")
    fc += f",ass={ass}[v]"
    if os.environ.get("DBG"): print(" ".join(["ffmpeg", *vin, "-filter_complex", fc, "-t", f"{dur:.3f}"]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vin, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-an", out], check=True)
    files.append(out); t_acc += dur
    print(i, s["kind"], s.get("scenes", ""), round(dur, 1))
lst = os.path.join(SEG, "list.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
OUTV = os.path.join(ROOT, "video", "ThermoFlow2_Demo.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUTV], check=True)
with open(os.path.join(ROOT, "video", "ThermoFlow2_Demo.srt"), "w", encoding="utf-8") as f:
    for k, (a, b, t) in enumerate(srt): f.write(f"{k + 1}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
print("total", round(t_acc, 1), "s ->", OUTV, "| info", INFO)
