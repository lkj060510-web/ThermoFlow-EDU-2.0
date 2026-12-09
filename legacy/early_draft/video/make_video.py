"""시연 영상 (무음, 자막) — 장비 시연 화면 중심. 대기 화면(정지 구간)은 잘라내고, 슬라이드는 천천히 확대해 정지 화면이 없게 한다.

입력: video/build/sim_demo.mp4 + sim_marks.json (record_sim.py), report/v3/img/*.png (보고서 그림), cad 렌더
출력: video/ThermoFlow2_demo.mp4, video/ThermoFlow2_demo.srt, video/narration_script.txt (직접 녹음용 대본)
"""
import os, json, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "video", "build"); SEG = os.path.join(B, "seg2"); os.makedirs(SEG, exist_ok=True)
IMG = os.path.join(ROOT, "docs", "report", "v3", "img"); R = os.path.join(ROOT, "cad", "assembly", "render")
FONT = "/usr/share/fonts/truetype/nanum/NanumBarunGothic.ttf"; FONTB = "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf"
W, H, FPS = 1920, 1080, 25
NAVY = (29, 53, 87)


def font(sz, b=False): return ImageFont.truetype(FONTB if b else FONT, sz)
def mu(t): return t.replace("\u00b5", "\u03bc").replace("\u2212", "-")


def slide(name, title, img=None, bullets=None):
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 110], fill=NAVY); d.text((60, 30), mu(title), font=font(48, True), fill="white")
    d.text((W - 60, 44), "ThermoFlow-EDU 2.0", font=font(28), fill=(190, 210, 230), anchor="ra")
    top, bottom = 140, H - 235
    if img:
        p = Image.open(img).convert("RGB"); bw = W - 160 if not bullets else int(W * 0.58)
        s = min(bw / p.width, (bottom - top) / p.height); p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
        x0 = 70 if bullets else (W - p.width) // 2; im.paste(p, (x0, top + (bottom - top - p.height) // 2))
    if bullets:
        x = int(W * 0.63) if img else 140; y = top + 30; wrap = 24 if img else 50
        for b in bullets:
            for k, ln in enumerate(textwrap.wrap(mu(b), wrap)):
                d.text((x + (0 if k == 0 else 34), y), ("• " if k == 0 else "") + ln, font=font(36 if img else 42), fill=(25, 30, 40)); y += 50 if img else 60
            y += 18
    p = os.path.join(SEG, f"slide_{name}.png"); im.save(p); return p


marks = dict(json.load(open(os.path.join(B, "sim_marks.json"))))
F0 = marks["first_frame"]
SEGS = []
def S(kind, texts, **kw): SEGS.append(dict(kind=kind, texts=texts, **kw))

# ---------------------------------------------------------------- 구성
S("img", ["ThermoFlow-EDU 2.0 시연 영상입니다.",
          "Capillary Underfill(CUF) 공정을 학생이 직접 예측하고 확인하는 교육용 장비를 Digital Twin 으로 구현했습니다."],
  img=slide("title", "ThermoFlow-EDU 2.0 — 교육용 CUF 장비 Digital Twin 시연", bullets=[
      "Capillary Underfill (CUF): flip-chip 아래 좁은 gap 을 resin 이 capillary force 로 채우는 packaging 공정",
      "ThermoFlow-EDU: 학생이 fill time 을 먼저 예측하고 camera 영상으로 확인하는 교육용 장비",
      "2.0 고도화: control stability · precision dispensing · error handling · UI/UX",
      "Digital Twin: CAD · physics model · 3D simulator 를 하나로 연결한 가상 시연"]))
S("img", ["투명 quartz 상판과 bump 기판 사이 100–300 μm gap 에 resin 이 capillary force 만으로 흘러 들어갑니다.",
          "Heater 로 temperature 를 바꿔 viscosity 를 조절하고, 상부 camera 가 flow front 와 void 를 촬영합니다.",
          "Syringe pump 는 open reservoir 만 채우고, cell 에 압력을 걸지 않습니다."],
  img=slide("cuf", "장비 원리 — capillary-driven underfill cell", img=os.path.join(IMG, "f_cuf_cell.png")))
S("img", ["하드웨어는 120개 part 로 설계했고, interference 0건과 maintenance path 6/6 통과를 확인했습니다.",
          "Ordinate dimension 이 들어간 제작 도면 24장과 safety relay 회로를 함께 만들었습니다."],
  img=slide("cad", "Hardware design — 120 parts CAD", img=os.path.join(R, "assembly_iso.png"), bullets=[
      "Frame 420 × 350 × 418 mm", "Interference 0건, maintenance path 6/6", "Drawings 24장 (ordinate dimension, tolerance)",
      "Circuit Rev F: E-stop 2ch · safety relay · cover interlock · 85 °C limiter"]))
# 장비 시연 (시뮬레이터 화면) — (a, b) 구간들을 이어 붙인다. 계산 대기 구간은 자른다.
S("clip", ["3D simulator 입니다. Browser 에서 바로 실행되고, CAD assembly 가 그대로 들어 있습니다.",
           "Explode slider 로 cell stack 을 펼칩니다. Insulator, heater, spreader, substrate, spacer, bump, quartz 순서입니다."],
  parts=[("loaded", "explode_done")])
S("clip", ["X-ray mode 로 frame 과 control box 내부 배치를 봅니다."], parts=[("explode_done", "xray_done")])
S("clip", ["200 μm gap, inline bump cell 을 45 °C 에서 운전합니다. SELF_TEST → PREHEAT → STABLE → PRIMING 순서로 state 가 바뀝니다.",
           "Dispensing 이 시작되면 2D Hele-Shaw solver 가 flow front 를 계산하고, 오른쪽 cell view 에 filled area 와 void 가 표시됩니다.",
           "아래 graph 는 temperature, flow front position, reservoir volume 입니다. Fill 이 끝나면 DONE 이 됩니다."],
  parts=[("run_start", "run_DONE")])
S("clip", ["운전 중 E-STOP 을 누르면 즉시 FAULT 로 latch 되고 heater 와 motor 출력이 차단됩니다.",
           "E-STOP 을 풀어도 auto-restart 는 없습니다. RESET 을 눌렀다 떼야 IDLE 로 돌아갑니다."],
  parts=[(59.6, 71.2)])
S("clip", ["운전 중 cover 를 열면 interlock 이 FAULT 를 걸고, cover 를 닫고 RESET 해야 복귀합니다."], parts=[(73.6, 81.9)])
S("clip", ["학생 실험 A: gap 별 fill time 을 먼저 예측해 입력하고 simulation 을 실행합니다.",
           "예측 25 / 12.5 / 8.4 s, simulation 25.12 / 12.56 / 8.37 s 로 오차 1 % 이내입니다.",
           "Process recommendation 탭은 360개 조건 중 constraint 를 만족하는 최단 cycle 조건(35 °C, 300 μm, 38.1 s)을 제시합니다."],
  parts=[(81.6, 84.2), (145.2, marks["end"] - F0 + F0)])
# 결과 하이라이트
S("img", ["Temperature control: model-following 2-DOF PI 로 settling time 114 → 81 s, overshoot 0.118 → 0 °C.",
          "Heat-loss disturbance 의 max deviation 도 1.21 → 0.40 °C 로 줄었습니다."],
  img=slide("temp", "Control stability — model-following 2-DOF PI", img=os.path.join(IMG, "f_temp.png")))
S("img", ["Precision dispensing: preload nut 와 force-based priming 으로 first delivery 1.62 → 0.58 s.",
          "25 μL/min 900 s 누적 error 는 −0.667 → +0.005 μL 입니다."],
  img=slide("supply", "Precision dispensing — preload nut + force-based priming", img=os.path.join(IMG, "f_supply.png")))
S("img", ["Vision 2.0: ArUco registration 과 normalized confidence 로 정상 조건 output 50.4 → 97.6 %, MAE 0.047 mm.",
          "1 mm 이상 잘못된 위치 output 은 0건입니다."],
  img=slide("vision", "Vision 2.0 — flow front tracking", img=os.path.join(IMG, "f_vision.png")))
S("img", ["Camera 로 측정한 flow front 로 effective viscosity 를 calibration 해서,",
          "calibration 에 쓰지 않은 조건의 fill time prediction error 를 17–21 % 에서 0.5–6.1 % 로 줄였습니다."],
  img=slide("mu", "Vision-based viscosity calibration", img=os.path.join(IMG, "f_mu.png")))
S("img", ["24개 test condition 통합 simulation 에서 2.0 은 24/24 를 완료했고,",
          "평균 cycle time 을 254.6 → 130.6 s 로 49 % 줄였습니다."],
  img=slide("integ", "Integrated simulation — 24 test conditions", img=os.path.join(IMG, "f_integ.png")))
S("img", ["ThermoFlow-EDU 2.0 은 CAD, physics model, 3D simulator 를 연결한 Digital Twin 으로 교육용 CUF 장비를 고도화했습니다.",
          "다음 단계는 실물 cell 을 만들어 sensor data 를 같은 model 에 연결하는 것입니다. 감사합니다."],
  img=slide("end", "Summary", bullets=[
      "Control: settling 114 → 81 s, overshoot 0",
      "Dispensing: first delivery 1.62 → 0.58 s",
      "Process: 24/24 완료, cycle time −49 %",
      "Vision: output 97.6 %, MAE 0.047 mm, calibration error ≤ 6.1 %",
      "Error handling: FAULT latch, monitored RESET, root-cause code",
      "GitHub: branch · PR · review · issue 로 개발 기록"]))


# ---------------------------------------------------------------- 렌더링
def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
def tsec(v): return (marks[v] - F0) if isinstance(v, str) else (v - F0)
def read_time(t): return max(2.6, len(t) / 11.0)


SRC = os.path.join(B, "sim_demo.mp4")
STYLE = "FontName=NanumBarunGothic,FontSize=15,PrimaryColour=&H00FFFFFF,BackColour=&H90000000,BorderStyle=4,Outline=0,Shadow=0,MarginV=22"
files, srt, t_acc, script = [], [], 0.0, ["ThermoFlow-EDU 2.0 시연 영상 대본 (직접 녹음용, 시각은 영상 기준)\n"]
for i, s in enumerate(SEGS):
    texts = [mu(t) for t in s["texts"]]; need = sum(read_time(t) for t in texts)
    out = os.path.join(SEG, f"s{i:02d}.mp4")
    if s["kind"] == "img":
        dur = need + 0.6; n = int(dur * FPS)
        vin = ["-i", s["img"]]
        fc = f"[0:v]scale=2112:1188,zoompan=z='1+0.035*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1920x1080:fps={FPS},format=yuv420p"
    else:
        vin = ["-i", SRC]; pieces = []
        for k, (a, b) in enumerate(s["parts"]):
            pieces.append(f"[0:v]trim=start={tsec(a):.3f}:end={tsec(b):.3f},setpts=PTS-STARTPTS[p{k}]")
        cat = "".join(f"[p{k}]" for k in range(len(s["parts"])))
        clip = sum(tsec(b) - tsec(a) for a, b in s["parts"])
        speed = 1.0
        if clip > need * 1.6:   # 자막보다 훨씬 긴 구간은 조금 빠르게
            speed = min(1.6, clip / (need * 1.3))
        dur = clip / speed
        fc = ";".join(pieces) + f";{cat}concat=n={len(s['parts'])}:v=1:a=0,setpts=PTS/{speed:.4f},fps={FPS},scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x101620,format=yuv420p"
    # 자막: 문장별로 구간 길이에 비례 배분
    sub = os.path.join(SEG, f"s{i:02d}.srt"); tot = sum(read_time(t) for t in texts); t0 = 0.0
    with open(sub, "w") as f:
        for k, t in enumerate(texts):
            t1 = t0 + dur * read_time(t) / tot
            body = textwrap.fill(t, 44)
            f.write(f"{k + 1}\n{ts(t0)} --> {ts(t1 - 0.05)}\n{body}\n\n"); srt.append((t_acc + t0, t_acc + t1 - 0.05, body)); t0 = t1
    fc += f",subtitles={sub}:force_style='{STYLE}'[v]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vin, "-filter_complex", fc, "-map", "[v]", "-t", f"{dur:.3f}", "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-an", out], check=True)
    files.append(out); script.append(f"[{ts(t_acc)[:8]}] " + " ".join(s["texts"]) + "\n"); t_acc += dur
    print(i, s["kind"], round(dur, 1))
lst = os.path.join(SEG, "list.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
OUTV = os.path.join(ROOT, "video", "ThermoFlow2_demo.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUTV], check=True)
with open(os.path.join(ROOT, "video", "ThermoFlow2_demo.srt"), "w") as f:
    for k, (a, b, t) in enumerate(srt): f.write(f"{k + 1}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
open(os.path.join(ROOT, "video", "narration_script.txt"), "w").write("\n".join(script))
print("total", round(t_acc, 1), "s ->", OUTV)
