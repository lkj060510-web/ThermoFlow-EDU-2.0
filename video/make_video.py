"""음성 설명 시연 동영상 생성 — espeak-ng 한국어 기계음 TTS + 슬라이드/시뮬레이터 화면 녹화 + 자막.

입력: video/build/sim_demo.mp4, sim_marks.json (record_sim.py), figures/*.png, drawings/*.pdf→png
출력: video/ThermoFlow2_demo.mp4, video/narration_script.md, video/ThermoFlow2_demo.srt
모든 수치는 results/*.csv 의 시뮬레이션 결과이며 실제 장비 측정값이 아니다 (영상 안에서도 표시).
"""
import os, json, subprocess, textwrap, re, shutil
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "video", "build"); SEG = os.path.join(B, "seg"); os.makedirs(SEG, exist_ok=True)
FIG = os.path.join(ROOT, "figures")
FONT = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"
W, H = 1920, 1080
BG = (16, 22, 32)

def font(sz): return ImageFont.truetype(FONT, sz)
def mu(t): return t.replace("\u00b5", "\u03bc") if t else t   # NanumGothic 에는 µ(U+00B5) 글리프가 없어 그리스 μ 로 표시

# ---------------------------------------------------------------- 발음용 치환 (자막은 원문 유지)
SAY = [("ThermoFlow-EDU", "써모플로우 에듀"), ("2.0", "이점영"), ("1.0", "일점영"), ("CUF", "모세관 언더필"),
       ("PI+FF+AW", "피아이 제어에 피드포워드와 안티와인드업"), ("PI", "피아이"), ("FF", "피드포워드"), ("AW", "안티와인드업"),
       ("2D", "이차원"), ("1D", "일차원"), ("3D", "삼차원"), ("CAD", "캐드"), ("FEA", "유한요소해석"), ("SPICE", "스파이스"),
       ("KiCad", "키캐드"), ("EDM", "외부 접점 감시"), ("E-STOP", "비상정지"), ("E-stop", "비상정지"), ("µL/min", "마이크로리터 퍼 분"), ("μL/min", "마이크로리터 퍼 분"), ("μL", "마이크로리터"), ("μm", "마이크로미터"),
       ("µL", "마이크로리터"), ("µm", "마이크로미터"), ("°C", "도"), ("mm", "밀리미터"), ("MAE", "평균절대오차"), ("F1", "에프원"),
       ("SIL", "소프트웨어 인 더 루프"), ("UI", "유아이"), ("STEP", "스텝"), ("DXF", "디엑스에프"), ("BOM", "자재목록"),
       ("Hele-Shaw", "헬레쇼"), ("Washburn", "워시번"), ("Pareto", "파레토"), ("GitHub", "깃허브"), ("Python", "파이썬"),
       ("X-ray", "투시"), ("Rev D", "리비전 디"), ("Rev E2", "리비전 이투"), ("%", " 퍼센트"), ("→", ", "), ("·", ", "), ("×", " 곱하기 ")]
def say_text(s):
    for a, b in SAY: s = s.replace(a, b)
    return re.sub(r"(\d+)\.(\d+)", lambda m: f"{m.group(1)}점{' '.join(m.group(2))}", s)

def tts(text, out):
    subprocess.run(["espeak-ng", "-v", "ko", "-s", "170", "-p", "45", "-w", out, say_text(text)], check=True)
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out]).decode())

# ---------------------------------------------------------------- 슬라이드 이미지
def slide(name, title, img=None, bullets=None, label="시뮬레이션 결과 · 실제 장비 측정 아님", note=None):
    title = mu(title); bullets = [mu(b) for b in bullets] if bullets else bullets
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 96], fill=(10, 60, 110)); d.text((48, 22), title, font=font(46), fill="white")
    d.text((W - 48, 34), "ThermoFlow-EDU 2.0", font=font(28), fill=(170, 200, 230), anchor="ra")
    top, bottom = 150, H - 150
    if img:
        p = Image.open(img).convert("RGB"); bw = W - 120 if not bullets else int(W * 0.62)
        s = min(bw / p.width, (bottom - top) / p.height); p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
        x0 = 60 if bullets else (W - p.width) // 2; im.paste(p, (x0, top + (bottom - top - p.height) // 2))
    if bullets:
        x = int(W * 0.66) if img else 110; y = top + 20; wrap = 26 if img else 52
        for b in bullets:
            lines = textwrap.wrap(b, wrap)
            for k, ln in enumerate(lines):
                d.text((x + (0 if k == 0 else 34), y), ("• " if k == 0 else "") + ln, font=font(38 if not img else 32), fill=(230, 236, 245)); y += 52 if not img else 44
            y += 14
    if label:
        d.rounded_rectangle([W - 560, 104, W - 40, 142], 10, fill=(120, 70, 0)); d.text((W - 300, 123), label, font=font(24), fill="white", anchor="mm")
    if note:
        d.text((48, H - 150), note, font=font(24), fill=(160, 175, 195))
    p = os.path.join(B, f"slide_{name}.png"); im.save(p); return p

# ---------------------------------------------------------------- 구성
marks = dict(json.load(open(os.path.join(B, "sim_marks.json"))))
SEGS = []
def S(kind, text, **kw): SEGS.append(dict(kind=kind, text=text, **kw))

S("img", "ThermoFlow-EDU 2.0, 교육용 모세관 언더필 공정 장비 고도화 기말 대체 과제의 시연 영상입니다. 이 영상의 음성은 기계음 TTS 이고, 화면의 수치는 모두 시뮬레이션 결과입니다.",
  img=slide("title", "ThermoFlow-EDU 2.0 — 지능형 정밀 제어 · 디지털 트윈 지향 가상 장비", bullets=[
      "Advanced Packaging 기말고사 대체 과제: 중간고사 ThermoFlow-EDU 1.0 의 고도화",
      "구성: 장비 고도화 · 기술 보고서 · 음성 설명 시연 영상",
      "실제 장비 제작·측정·안전 인증은 하지 않았다. 모든 결과는 직접 실행한 시뮬레이션이다.",
      "음성: espeak-ng 기계음 TTS"], label="정직성 표시: 실측 아님"))
S("img", "중간고사 1.0 에서 확인된 문제는 다섯 가지입니다. 히터 피아이 제어의 적분 포화로 인한 과열, 시린지 스틱슬립 때문에 첫 토출까지 약 220초가 걸리고 저유량 오차가 40퍼센트가 넘는 점, 범프 셀에서 선단 추적이 무너지는 점, 복합 고장의 원인 진단이 없는 점, 그리고 유동 모델이 평판 1D 에 머문 점입니다.",
  img=slide("problems", "1. 중간고사 1.0 의 문제점 (보고서 값 기준 재현)", bullets=[
      "온도: 기준 PI 적분 포화 → 2노드 모델에서 오버슈트 6.05 °C (중간고사 1노드 모델은 0.118 °C)",
      "공급: 1 µL/min 첫 토출 223.9 s (중간고사 222.5 s), 60 s 창 오차 41.25 %",
      "영상: 범프 셀에서 1.0 임계값 추적 MAE ≈ 4.5 mm",
      "안전: Rev D 로직 — 20건 중 12건만 안전하게 처리, 원인 진단 없음",
      "유동: 평판 Washburn 1D — 범프·보이드·공급 부족을 다루지 못함"]))
S("img", "하드웨어는 캐드로 다시 설계했습니다. 마흔세 개 부품의 매개변수 조립체이고, 첫 번째 버전에서 의도하지 않은 간섭 스물여덟 건과 정비 경로 실패 네 건이 나와 두 번째 버전에서 모두 고쳤습니다.",
  img=slide("cad", "2. 하드웨어 재설계 — 조립도 TF2-A00 (CadQuery → STEP · 도면 PDF/DXF · BOM 44행)", img=os.path.join(B, "TF2-A00_general_assembly.png"),
            bullets=["43개 부품, 의도치 않은 간섭 r1 28건 → r2 0건", "정비 경로: r1 6개 중 2개 통과 → r2 5개 모두 통과 (경로 정의 일부 변경)",
                     "히터 44×40 mm + Al 확산판, 운모 3/6 mm", "시린지는 개방 저장부로 공급 (강제 압송 아님)"], label="설계 모델 · 제작 안 함"))
S("img", "셀 적층 분해도와 공급부 도면입니다. 시린지는 개방 저장부에 수지를 채우고, 셀 안으로는 모세관력만으로 흘러 들어갑니다. 강제 압송으로 바꾸지 않았습니다.",
  img=slide("cell", "2. 셀 적층 분해도 TF2-A01", img=os.path.join(B, "TF2-A01_cell_exploded.png"), label="설계 모델 · 제작 안 함"))
# 시뮬레이터 구간
S("clip", "이제 웹 3D 시뮬레이터를 보겠습니다. 브라우저 하나로 실행되는 디지털 트윈 지향 가상 장비이며, 캐드 모델이 그대로 들어 있습니다.", a="first_frame", b="loaded")
S("clip", "분해 슬라이더로 셀 적층을 펼쳐 봅니다. 아래부터 카세트, 운모 단열판, 히터, 알루미늄 확산판, 유리, 스페이서, 범프, 석영 상판, 개방 저장부 순서입니다.", a="loaded", b="explode_done")
S("clip", "투시 모드로 프레임과 제어함을 반투명하게 만들어 내부 배치를 확인합니다.", a="explode_done", b="xray_done")
S("clip", "이점영 로직으로 200 마이크로미터 엇갈림 범프 셀을 45도에서 운전합니다. 시작을 누르면 자가진단, 예열, 안정화, 프라이밍 순서로 상태가 바뀝니다.", a="xray_done", b="dispensing")
S("clip", "토출이 시작되면 이차원 헬레쇼 솔버가 선단을 계산하고, 오른쪽 셀 뷰에 충전 영역과 보이드가 빨간색으로 표시됩니다. 아래 그래프는 온도, 선단 위치, 저장부 부피입니다.", a="dispensing", b="run_DONE")
S("clip", "다음은 고장 주입입니다. 예열 중에 비상정지를 누르면 즉시 FAULT 상태로 래치되고 히터와 모터 출력이 끊깁니다.", a="run_DONE", b="estop_release")
S("clip", "비상정지를 풀어도 바로 복귀하지 않습니다. 리셋을 눌렀다 떼는 감시형 리셋이 있어야 대기 상태로 돌아가고, 다시 시작을 눌러야 운전합니다. 자동 재기동은 금지입니다.", a="estop_release", b="exp_click")
S("clip", "학생 실험 탭입니다. 학생이 먼저 충전 시간을 예측해 적고, 시뮬레이션을 실행해 오차를 비교합니다. 실험은 에이부터 디까지 네 가지입니다.", a="exp_done", b="exp_shown")
S("clip", "공정 조건 추천 탭은 파이썬 최적화 결과를 보여 줍니다. 360개 조건 중 제약을 만족하는 282개 가운데 사이클 시간이 가장 짧은 조건을 이유와 함께 제시하고, 제외된 조건도 표시합니다.", a="rec", b="end")
# 결과
S("img", "온도 제어 결과입니다. 같은 2노드 플랜트에서 오버슈트는 6.05 도에서 0.04 도로, 정착 시간은 365초에서 163초로 줄었습니다. 피드포워드만의 효과는 거의 없었고, 개선은 대부분 안티와인드업과 이득 조정에서 나왔습니다.",
  img=slide("temp", "3. 정밀 제어 — 온도 (PI → PI+FF+AW)", img=os.path.join(FIG, "control_temperature.png")))
S("img", "공급계 결과입니다. 1 마이크로리터 퍼 분에서 첫 토출은 223.9초에서 1.26초로, 60초 창 유량 오차는 41.25퍼센트에서 0.51퍼센트로 줄었습니다. 관측기 보정은 정상 조건에서 오히려 0.82퍼센트로 약간 나빠졌고, 이것도 그대로 보고합니다.",
  img=slide("supply", "3. 정밀 제어 — 시린지 공급 (1 µL/min)", img=os.path.join(FIG, "control_supply_1uL.png")))
S("img", "유동 해석입니다. 평판 셀에서는 중간고사 충전 시간 25.02, 12.54, 8.36초를 재현했고, 아홉 개 셀을 이차원 솔버로 계산했습니다. 범프가 있으면 충전이 25에서 30퍼센트 느려지고 보이드가 생깁니다. 질량 보존 오차는 10의 마이너스 13승 수준입니다.",
  img=slide("flow", "4. 9개 범프 셀 유동 (2D Hele-Shaw, 45/65 °C)", img=os.path.join(FIG, "flow_9cells.png")))
S("img", "영상 추적입니다. 범프 셀에서 일점영 방식은 오차가 약 4.5 밀리미터로 실패했지만, 이점영은 0.1에서 0.4 밀리미터였습니다. 심한 흐림에서는 추정하지 않고 정지 신호를 냅니다. 입력 영상은 솔버로 만든 합성 영상입니다.",
  img=slide("vision", "5. 영상 선단 추적 (합성 영상, 7가지 외란)", img=os.path.join(FIG, "vision_tracking_compare.png"), label="합성 데이터 · 실제 카메라 아님"))
S("img", "안전 회로는 스파이스로 검증했습니다. 리비전 디는 MCU 정지와 열폭주, 커버 열림 시험 두 개를 통과하지 못했고, 하드와이어 85도 차단과 커버 인터록을 추가한 리비전 이투는 여섯 개 모두 통과했습니다. 소프트웨어 상태기계는 고장 20건 모두 안전하게 처리했습니다.",
  img=slide("spice", "6. 안전 — SPICE (Rev D 4/6 → Rev E2 6/6), SIL (12/20 → 20/20)", img=os.path.join(FIG, "spice_safety.png"), label="회로 시뮬레이션 · 인증 아님"))
S("img", "마지막으로 같은 조건 24개에서 일점영과 이점영 공정을 비교했습니다. 일점영은 저유량, 소량 조건에서 세 건이 600초 안에 끝나지 않았고, 이점영은 24건 모두 완료했습니다. 평균 사이클은 644초에서 215초로 줄었습니다. 다만 이점영의 완료에는 공급 부족 피드백으로 유량을 올리는 전략이 포함되어 있습니다.",
  img=slide("integ", "7. 같은 조건 24개 통합 비교 (간극 × 온도 × 유량 × 저장량)", img=os.path.join(FIG, "integrated_24cond.png")))
S("img", "개발 중에 겪은 시행착오도 보고서에 기록했습니다. 캐드 간섭 스물여덟 건, 결함 분류기 에프원 0.31, 안전 리셋 고착 미처리, 추천기가 공급 부족 조건을 고른 문제, 3D 분해 축 오류 등입니다.",
  img=slide("trouble", "8. 트러블슈팅 (실패 기록 포함)", bullets=[
      "CAD r1: 의도치 않은 간섭 28건, 정비 경로 4건 실패 → 원점·배치 수정 r2 0건",
      "기준 PI 적분 포화 6 °C 오버슈트 → 안티와인드업·2자유도 PI",
      "결함 분류 F1 0.31 → 경계 제외·범프 여유·최소 면적 → 픽셀 F1 ≈ 0.53, 객체 F1 ≈ 0.95–0.97",
      "SIL 에서 리셋 고착 미처리 발견 → RESET_STUCK 고장 추가",
      "추천기가 공급 부족·평판 셀 선택 → 제약(보이드 ≤ 3 %, 범프 ≥ 64개, 고갈 금지) 추가",
      "웹 3D 분해 슬라이더가 축을 잘못 써 거의 움직이지 않음 → 월드 좌표로 확인 후 수정"], label=None))
S("img", "한계도 분명히 밝힙니다. 실제 장비를 만들거나 측정하지 않았고, 안전 인증도 없습니다. 유동은 축소 모델이며 전문 상용 해석이 아닙니다. 이 결과는 실물 실험으로 검증되어야 합니다. 감사합니다.",
  img=slide("limits", "9. 한계와 결론", bullets=[
      "실제 장비 제작·실측·안전 인증 없음 — 모든 수치는 시뮬레이션·이론·합성 데이터",
      "2D Hele-Shaw 의사 VOF·2노드 열 모델은 축소 모델 (상용 CFD/FEA 아님)",
      "FEA: 2.0 온도 균일도 8.4 → 0.42 °C 개선, 그러나 간극 변화는 2.0 이 더 크고 메쉬 수렴 안 됨",
      "다음 단계: 실물 셀 1개 제작 후 충전 시간·온도 실측으로 모델 보정"], label="정직성 표시"))

# ---------------------------------------------------------------- 렌더링
def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
SRC = os.path.join(B, "sim_demo.mp4")
files, srt, t_acc, md = [], [], 0.0, ["# 시연 영상 내레이션 대본 (espeak-ng 기계음 TTS)\n"]
STYLE = "FontName=NanumGothic,FontSize=13,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,MarginV=18"
for i, s in enumerate(SEGS):
    wav = os.path.join(SEG, f"n{i:02d}.wav"); dur_a = tts(s["text"], wav)
    out = os.path.join(SEG, f"s{i:02d}.mp4")
    if s["kind"] == "img":
        dur = dur_a + 0.8
        vin = ["-loop", "1", "-t", f"{dur:.3f}", "-i", s["img"]]; vf = "scale=1920:1080,format=yuv420p"
    else:
        a, b = marks[s["a"]] - marks["first_frame"], marks[s["b"]] - marks["first_frame"]; clip = b - a; dur = max(clip, dur_a + 0.6)
        vin = ["-ss", f"{a:.3f}", "-t", f"{clip:.3f}", "-i", SRC]
        vf = f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x101620,tpad=stop_mode=clone:stop_duration={max(0, dur - clip) + 0.05:.3f},format=yuv420p"
    # 자막 (세그먼트별)
    sub = os.path.join(SEG, f"s{i:02d}.srt")
    lines = textwrap.wrap(mu(s["text"]), 46)
    chunks = [" ".join(lines[k:k + 2]) for k in range(0, len(lines), 2)]
    with open(sub, "w") as f:
        tot = sum(len(c) for c in chunks); t0 = 0.0
        for k, c in enumerate(chunks):
            t1 = t0 + dur_a * len(c) / tot
            f.write(f"{k + 1}\n{ts(t0)} --> {ts(min(t1, dur))}\n{textwrap.fill(c, 46)}\n\n")
            srt.append((t_acc + t0, t_acc + min(t1, dur), textwrap.fill(c, 46))); t0 = t1
    vf += f",subtitles={sub}:force_style='{STYLE}'"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *vin, "-i", wav, "-filter_complex", f"[0:v]{vf}[v];[1:a]apad,atrim=0:{dur:.3f},aresample=44100[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}", "-r", "25", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", "-ac", "1", out], check=True)
    files.append(out); md.append(f"**[{ts(t_acc)[:8]}]** {s['text']}\n"); t_acc += dur
    print(i, s["kind"], round(dur, 1))
lst = os.path.join(SEG, "list.txt"); open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
OUTV = os.path.join(ROOT, "video", "ThermoFlow2_demo.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUTV], check=True)
with open(os.path.join(ROOT, "video", "ThermoFlow2_demo.srt"), "w") as f:
    for k, (a, b, t) in enumerate(srt): f.write(f"{k + 1}\n{ts(a)} --> {ts(b)}\n{t}\n\n")
md.append(f"\n총 길이 {t_acc:.1f} s. 음성은 espeak-ng (한국어 음성 'ko') 로 합성한 기계음이다. 수치는 results/*.csv 의 시뮬레이션 결과다.\n")
open(os.path.join(ROOT, "video", "narration_script.md"), "w").write("\n".join(md))
print("total", round(t_acc, 1), "s ->", OUTV)
