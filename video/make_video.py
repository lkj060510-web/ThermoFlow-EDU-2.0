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
       ("X-ray", "투시"), ("Rev D", "리비전 디"), ("Rev E2", "리비전 이투"), ("Rev F", "리비전 에프"), ("ERC", "회로 규칙 검사"), ("CalculiX", "칼큘릭스"), ("Vision", "비전"), ("PR", "피알"), ("FAULT", "폴트"), ("TTS", "티티에스"), ("MC4", "엠씨포"), ("%", " 퍼센트"), ("→", ", "), ("·", ", "), ("×", " 곱하기 ")]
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
R = os.path.join(ROOT, "cad", "mc4v2", "render"); C = os.path.join(ROOT, "captures")

S("img", "ThermoFlow-EDU 2.0 시연 영상입니다. 교육용 모세관 언더필 공정 장비를 중간고사 1.0 에서 고도화한 디지털 트윈 지향 가상 장비입니다. 음성은 기계음 TTS 이고, 실제 장비는 만들지 않았으며, 화면의 수치는 모두 직접 실행한 시뮬레이션 결과입니다.",
  img=slide("title", "ThermoFlow-EDU 2.0 — 디지털 트윈 지향 가상 장비 시연", bullets=[
      "중간 장비(1.0) 고도화: 제어 안정성 · UI/UX · 정밀 제어 · 오류 처리",
      "실제 장비 제작·실측·안전 인증 없음 — 시뮬레이션 / 합성 / 이론 / 가정 으로 구분 표시",
      "1.0 기준값은 중간고사 보존 코드를 직접 재실행해 재현 (44/44 일치)",
      "음성: espeak-ng 기계음 TTS"], label="정직성 표시: 실측 아님"))
S("img", "하드웨어는 MC4 파생 설계를 캐드로 다시 만들었습니다. 부품은 120개이고, 첫 번째 버전에서 의도하지 않은 간섭 8건과 셀 상부 인출 경로 실패 1건이 나와, 두 번째 버전에서 간섭 0건, 정비 경로 6개 모두 통과로 고쳤습니다.",
  img=slide("cad", "1. 하드웨어 — MC4v2 조립체 (CadQuery, 120부품, STEP·BOM 120행)", img=os.path.join(R, "assembly_iso.png"),
            bullets=["r1: 의도치 않은 간섭 8건, 상부 인출 경로 FAIL (유체 배관 48 mm)", "r2: 간섭 0건, 정비 경로 6/6 PASS", "프레임 420×350×418 mm", "시린지는 개방 저장부로만 공급 (강제 압송 아님)"], label="설계 모델 · 제작 안 함"))
S("img", "도면은 조립도 4장과 부품도 20장, 모두 24장입니다. 모든 평면 모서리의 좌표 치수, 구멍과 범프 지름, 셀 높이 적층, 공차표를 넣었습니다.",
  img=slide("drw", "1. 수치 포함 도면 24장 (조립 4 · 부품 20, PDF/SVG/DXF)", img=os.path.join(C, "CAPTURE_drawings_mc4v2.png"), label="설계 도면 · 제작 안 함"))
S("img", "회로는 리비전 에프 입출력 맵으로 키캐드 회로도를 만들고, 넷리스트 기반 자체 규칙 검사를 했습니다. 오류 0건, 경고 1건이고, 규칙을 일부러 깨뜨린 돌연변이 시험 6건을 모두 잡았습니다. 키캐드 공식 검사가 아니라는 점도 밝힙니다.",
  img=slide("erc", "1. 회로 Rev F — KiCad 회로도 + 자체 ERC", img=os.path.join(C, "CAPTURE_kicad_revF_erc.png"), label="회로 설계 검사 · 인증 아님"))
# 시뮬레이터
S("clip", "이제 웹 3D 시뮬레이터입니다. 브라우저 하나로 실행되고, 방금 본 캐드 조립체가 그대로 들어 있습니다.", a="first_frame", b="loaded")
S("clip", "셀 쪽으로 다가가 분해 슬라이더로 적층을 펼칩니다. 단열판, 히터, 확산판, 기판, 스페이서, 범프, 석영 상판 순서입니다.", a="loaded", b="explode_done")
S("clip", "투시 모드로 프레임과 제어함을 반투명하게 만들어 내부 배치를 봅니다.", a="explode_done", b="xray_done")
S("clip", "이점영 로직으로 200 마이크로미터 간극, 캐드 범프 배열 셀을 45도에서 운전합니다. 자가진단, 예열, 안정화, 프라이밍 순서로 상태가 바뀝니다.", a="xray_done", b="dispensing")
S("clip", "토출이 시작되면 이차원 헬레쇼 솔버가 선단을 계산하고, 오른쪽 셀 뷰에 충전 영역과 보이드가 표시됩니다. 아래 그래프는 온도, 선단 위치, 저장부 부피입니다.", a="dispensing", b="run_DONE")
S("clip", "오류 처리 시연입니다. 예열 중 비상정지를 누르면 즉시 FAULT 로 래치되고 히터와 모터 출력이 끊깁니다.", a="run_DONE", b="estop_release")
S("clip", "비상정지를 풀어도 자동으로 다시 돌지 않습니다. 리셋을 눌렀다 떼는 감시형 리셋 뒤에 대기 상태로 돌아갑니다.", a="estop_release", b="state_after_reset:IDLE")
S("clip", "운전 중 커버를 열면 인터록으로 FAULT 가 되고, 커버를 닫고 리셋해야 대기 상태로 돌아갑니다.", a="state_after_reset:IDLE", b="lid_reset:IDLE")
S("clip", "학생 실험 탭입니다. 학생이 먼저 충전 시간을 예측해 적고, 시뮬레이션 결과와 오차를 비교합니다.", a="exp_click", b="exp_shown")
S("clip", "공정 조건 추천 탭은 파이썬 최적화 결과를 보여 줍니다. 360개 조건 중 제약을 만족하는 244개 가운데 사이클이 가장 짧은 조건, 35도, 300 마이크로미터, 38.1초를 이유와 함께 제시합니다.", a="rec", b="end")
S("img", "로컬 파이썬 서버로 실행하면 같은 화면에서 0.2 밀리미터 격자의 파이썬 솔버를 직접 호출합니다. 자바스크립트 이식 솔버와 파이썬 결과는 14개 비교 항목에서 상대차 10의 마이너스 9승 미만으로 일치했습니다.",
  img=slide("py", "2. UI/UX — Python 서버 연동 (/api/hs2d)", img=os.path.join(C, "CAPTURE_simulator_server.png")))
# 결과
S("img", "제어 안정성입니다. 중간고사 2극 플랜트에서 45도에서 65도로 올릴 때 정착 시간은 114초에서 81초로, 오버슈트는 0.118도에서 0으로 줄었습니다. 열손실 외란에서 최대 편차는 1.21도에서 0.40도로 줄었습니다. 다만 센서 잡음에서 온도 리플은 0.074도에서 0.214도로 오히려 나빠졌습니다.",
  img=slide("temp", "3. 제어 안정성 — 모델추종 2-DOF PI (중간고사 2극 플랜트)", img=os.path.join(FIG, "control_midterm_temperature.png")))
S("img", "정밀 공급입니다. 중간고사 1.0 에 이미 16분의 1 마이크로스텝과 강성 600 이 있었으므로 새 기능이 아닙니다. 2.0 은 예압 너트와 축력 기반 프라이밍으로 첫 토출을 1.62초에서 0.58초로 줄였지만, 1 마이크로리터 퍼 분에서 900초 동안 0.395 마이크로리터를 더 토출하는 단점이 생겼습니다.",
  img=slide("supply", "3. 정밀 제어 — 시린지 공급 (보존 Motion 모델)", img=os.path.join(FIG, "control_midterm_supply.png")))
S("img", "유동 해석입니다. 평판 셀은 중간고사 충전 시간 25.02, 12.54, 8.36초를 재현했습니다. 캐드 범프 셀 9종을 계산하니 범프가 있으면 보이드가 약 3.5퍼센트로 평판 약 1.8퍼센트보다 높았습니다. 범프 배열 72개 후보 최적화에서도 평판이 보이드 최저여서, 범프가 보이드를 줄이지 못한다는 결과를 그대로 보고합니다.",
  img=slide("flow", "4. 유동 — CAD 범프 셀 9종 (2D Hele-Shaw 국부 간극)", img=os.path.join(FIG, "flow_9cells.png")))
S("img", "구조 해석은 칼큘릭스로 접촉과 접합 두 모델을 격자 3단계로 풀었습니다. 65도, 200 마이크로미터에서 간극 변화는 0.47 마이크로미터이고 격자 수렴 지수는 0.024 퍼센트입니다. 다만 코덱스 인수값 마이너스 0.65 와 부호가 반대이고, 원인은 아직 풀지 못했습니다.",
  img=slide("fea", "5. 구조 — CalculiX 접촉/접합 셀 적층 (격자 3단계)", img=os.path.join(FIG, "fea_contact.png"), label="축소 모델 · 상용 FEA 검증 아님"))
S("img", "영상 처리입니다. 1차 개선판은 어두운 조건과 반사광에서 오히려 1.0 보다 나빴고, 그 실패를 보존했습니다. 조정 세트만 보고 고친 뒤, 처음 보는 시드에서 정상 조건 출력 97.6퍼센트, 평균 오차 0.047 밀리미터, 틀린 위치 출력 0건이었습니다. 반사광은 40.8퍼센트에 그쳐 한계로 남겼습니다.",
  img=slide("vision", "6. 영상 — Vision 2.0 재검증 (새 시드, 합성 영상)", img=os.path.join(FIG, "vision2_run2_summary.png"), label="합성 데이터 · 실제 카메라 아님"))
S("img", "같은 24개 조건 통합 비교입니다. 1.0 보존값은 18개를 완료했고, 2.0 은 24개를 모두 완료했습니다. 공통 18조건 평균 사이클은 254.6초에서 130.6초로 줄었습니다. 그러나 보이드는 1.66퍼센트에서 2.63퍼센트로 2.0 이 더 높습니다.",
  img=slide("integ", "7. 통합 24조건 비교 (A 1.0 보존값 · B · C0 · C 2.0)", img=os.path.join(FIG, "integrated_24.png")))
S("img", "개발 중 시행착오는 모두 기록했습니다. 통합 비교의 1.0 모드가 기본 셀 설정 버그로 범프 셀을 쓰고 있던 것을 찾아 다시 실행했고, 결합 계산의 체적 보존, 회로 검사 규칙의 약점, 구조 해석 수렴 실패도 고쳤습니다. 깃허브에 브랜치, 피알, 에이아이 리뷰, 이슈로 남겼습니다.",
  img=slide("trouble", "8. 트러블슈팅 (실패 기록 포함)", bullets=[
      "통합 비교 모드 B: CellGeometry 기본값(범프 셀) 버그 → plain 으로 수정, 버그 결과 보존",
      "공급-유동 결합: 체적 미보존 → 체적 은행(τ 0.5 s) 도입",
      "Vision 2.0 1차: dim·반사광 실패 → tune 세트만 보고 수정, 새 시드 1회 검증",
      "ERC 규칙: 돌연변이 2/5 검출 → 6/6",
      "CalculiX: 마찰 μ 0.2 미수렴 → 마찰 없는 접촉, 접합 응력 특이점은 결론에서 제외",
      "GitHub: PR #23 · AI 리뷰(사람 리뷰 아님) · 리뷰 반영 커밋 · Issue 8건 종료"], label=None))
S("img", "한계입니다. 실제 장비를 만들거나 측정하지 않았고 안전 인증도 없습니다. 유동과 구조는 축소 모델이며 상용 해석으로 검증한 것이 아닙니다. 다음 단계는 실물 셀 하나를 만들어 충전 시간과 온도를 실측하고 모델을 보정하는 것입니다. 감사합니다.",
  img=slide("limits", "9. 한계와 결론", bullets=[
      "실제 장비 제작·실측·안전 인증 없음",
      "2D Hele-Shaw · 2극 열 모델 · CalculiX 1/4 모델은 축소 모델",
      "악화된 결과: 온도 리플, 저유량 과토출, 범프 셀 보이드, 반사광 영상 출력",
      "미해결: FEA 간극 변화 부호 불일치(Codex 대비), 가드 지락 검출 불가",
      "다음 단계: 실물 셀 1개 제작 → 충전 시간·온도 실측으로 모델 보정"], label="정직성 표시"))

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
