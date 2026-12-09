"""시뮬레이터 단일 HTML 빌드: three.js + 앱 번들(esbuild) + CAD GLB(base64) + Python 결과 데이터 인라인."""
import os, sys, json, base64, csv, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.dirname(HERE); ROOT = os.path.dirname(SIM)
ESBUILD = os.environ.get("ESBUILD", "/tmp/npmx/node_modules/.bin/esbuild")
NODE_PATH = os.environ.get("TF_NODE_MODULES", "/tmp/npmx/node_modules")
out_js = os.path.join(SIM, "dist", "app.bundle.js"); os.makedirs(os.path.dirname(out_js), exist_ok=True)
subprocess.run([ESBUILD, os.path.join(HERE, "app.js"), "--bundle", "--minify", "--format=iife", f"--outfile={out_js}"],
               check=True, env={**os.environ, "NODE_PATH": NODE_PATH}, cwd=HERE)
glb = base64.b64encode(open(os.path.join(ROOT, "cad", "assembly", "out", "ThermoFlow_EDU2_g200_inline.glb"), "rb").read()).decode()
KO = {"frame": ("프레임", "Al 20×20 프로파일 골조, 외형 420×350×418 mm", ""), "base": ("베이스 판", "전체 지지·접지", ""),
      "stage": ("셀 스테이지", "카세트 트레이 지지", "카세트 인출식으로 변경"), "cassette_tray": ("셀 카세트 트레이", "셀 적층을 담아 전면으로 인출 (9종 셀 교체)", "신규: 정비 동선 PASS"),
      "mica_insulator": ("마이카 단열판 3 mm", "하부 열손실 차단", "3/6 mm 비교 검증"), "heater_pad": ("필름 히터 24 V", "셀 가열 (PI+FF+AW 제어)", "44×40 mm 로 확대"),
      "al_spreader": ("Al 열확산판 2 mm", "관찰영역 온도 균일화, PT100 홈", "신규"), "glass_bottom": ("하부 유리 기판", "40×36×2 mm, 수지 유동면", ""),
      "quartz_top": ("쿼츠 상판", "28×26×4 mm, 투명 관찰창", ""), "bump_array": ("범프 배열", "Plain/Inline/Staggered, 유동 솔버와 공통 파라미터", "신규: 9종 셀"),
      "spacer_L": ("스페이서(좌)", "간극 100/200/300 µm 결정", ""), "spacer_R": ("스페이서(우)", "간극 결정", ""), "open_reservoir": ("개방 저장부", "시린지가 채우고, 수지는 모세관력으로 셀에 침투", "쿼츠 모서리에 맞닿게 재배치"),
      "clamp_front": ("클램프(앞)", "M3×2, 6 N 체결", ""), "clamp_back": ("클램프(뒤)", "M3×2", ""), "camera_lens": ("카메라 렌즈", "상부 관찰", ""), "camera_body": ("산업용 카메라", "선단 추적·보이드 분류 영상", ""),
      "ring_light": ("링 조명", "균일 조명", ""), "camera_mast": ("카메라 기둥", "", "펌프·튜브 간섭 회피 위치로 이동"), "camera_arm": ("카메라 암", "", ""),
      "nema17_motor": ("스테퍼 모터 NEMA17", "1/16 마이크로스텝", "1/4 → 1/16"), "coupling_rigid": ("강성 커플링", "축 연결 강성 600 N/mm", "신규"),
      "lead_screw_TR8x2": ("리드스크루 TR8×2", "2 mm/rev", ""), "guide_rod_A": ("가이드봉 A", "", ""), "guide_rod_B": ("가이드봉 B", "", ""),
      "carriage_preload_nut": ("예압 너트 캐리지", "백래시 0.04 → 0.005 mm", "신규"), "syringe_barrel": ("시린지 (ID 4.7 mm)", "U-슬롯 홀더로 상부 교체", "U-슬롯"),
      "plunger_rod": ("플런저", "PTFE 팁 (마찰차 0.5 N)", ""), "pressure_sensor": ("인라인 압력센서", "프라이밍 종료·토출량 추정·막힘 감지", "신규"),
      "needle_tube_h": ("공급 튜브", "PTFE Ø1.6", "시린지 교체 공간 확보 경로"), "needle_tube_v": ("니들", "저장부 상부 공급", ""), "tube_riser": ("튜브 상승부", "", ""),
      "pump_baseplate": ("펌프 베이스", "", "셀 후방으로 이동"), "end_block_motor": ("모터측 엔드블록", "", ""), "end_block_syringe": ("시린지측 엔드블록", "U-슬롯", "U-슬롯 추가"),
      "control_box": ("제어함", "24 V 전원, 제어 PCB, 안전릴레이", "프레임 내부로 재배치"), "fan_cassette_60mm": ("팬 카세트", "후면 인출식 냉각팬", ""),
      "din_rail": ("DIN 레일", "", ""), "controller_pcb": ("제어 PCB", "MCU, MAX31865, DRV8825", "스탠드오프 상부 배치"), "psu_24V": ("24 V 전원", "", ""),
      "safety_relay": ("안전릴레이", "감시형 리셋 + EDM", ""), "estop_button": ("비상정지 버튼", "NC 2접점", ""), "lid_interlock_sw": ("커버 인터록", "하드와이어 안전 채널", "신규")}
KO2 = dict(base=("베이스 판", "전체 지지", ""), substrate=("유리 기판 + 범프", "40×36×2, 범프 25개 Ø1.3 높이 65 µm", "신규: 부분 높이 범프"), quartz=("쿼츠 상판", "28×26×4 관찰창", ""),
           spacer=("PET 스페이서", "간극 100/200/300 µm", ""), heater=("필름 히터", "셀 가열 (2.0 모델추종 제어)", ""), spreader=("Al 확산판 2 mm", "온도 균일화", "신규"),
           thermal_isolator=("단열 블록", "마이카 + PEEK", ""), reservoir=("개방 저장부", "노즐이 위에서 떨어뜨려 공급 (강제 압입 아님)", ""), nozzle=("노즐", "저장부와 이격", ""),
           camera=("카메라", "선단 추적·보이드 분류", ""), lens=("렌즈", "", ""), ring_light=("링 조명", "", ""), stepper=("스테퍼 모터", "1/16 µstep, 토크곡선 미확인(가정 모델)", ""),
           carriage=("캐리지 + 예압 너트", "백래시 0.01 → 0.005 mm", "신규: 예압"), syringe_barrel=("시린지 ID 4.7", "", ""), plunger=("플런저", "", ""),
           MC2_shell=("제어함", "PNOZ s4 + K1/K2 + Pico + DRV8825", ""), PNOZ_s4_750104=("안전릴레이 PNOZ s4", "E-stop 2채널, 감시형 리셋, EDM", ""),
           LC1D09BD_K1=("접촉기 K1", "P24_SAFE 직렬 1", ""), LC1D09BD_K2=("접촉기 K2", "P24_SAFE 직렬 2", ""), Pico=("Raspberry Pi Pico", "제어 MCU (GP9 가드 감시)", ""),
           DRV8825=("DRV8825", "스테퍼 드라이버", ""), MC2_estop_head=("비상정지 버튼", "NC 2접점", ""), MC4_Delta_fan=("배기 팬", "FAN_TACH 감시, 차단 중에도 동작", ""),
           guard_front_removable=("전면 가드 (탈착)", "셀 전면 인출 정비 동선", ""))
parts = {}
for r in csv.DictReader(open(os.path.join(ROOT, "drawings", "TF2_BOM.csv"), encoding="utf-8-sig")):
    k = r["part_id"]; ko = KO2.get(k, (k, r["group"], ""))
    dwg = f"TF2-P_{k}" if os.path.exists(os.path.join(ROOT, "drawings", f"TF2-P_{k}.pdf")) else None
    parts[k] = dict(id=k, ko=ko[0], role=ko[1], v2=ko[2], material=r["spec"], envelope=r["envelope_mm"], mass=r["mass_g_est"] or None, make=r["make_buy"], drawing=dwg)
rec = json.load(open(os.path.join(ROOT, "validation", "results", "recommend_result.json")))
rej = [r for r in csv.DictReader(open(os.path.join(ROOT, "validation", "results", "recommend_all.csv"), encoding="utf-8-sig")) if r["feasible"] == "False"]
import random; random.seed(1)
rec["rejected"] = random.sample(rej, min(8, len(rej)))
bump = json.load(open(os.path.join(ROOT, "validation", "results", "opt_bump_best.json")))
def num(v):
    try: return float(v)
    except ValueError: return None
rec_all = []
for r in csv.DictReader(open(os.path.join(ROOT, "validation", "results", "recommend_all.csv"), encoding="utf-8-sig")):
    rec_all.append(dict(T_C=int(r["T_C"]), gap_um=int(r["gap_um"]), Q_uLmin=int(r["Q_uLmin"]), V0_uL=int(r["V0_uL"]), array=r["array"], void_pct=float(r["void_pct"]),
                        t_preheat_s=float(r["t_preheat_s"]), t_fill_s=num(r["t_fill_s"]), cycle_s=num(r["cycle_s"]), resin_uL=float(r["resin_uL"]),
                        starved=r["starved"] == "True", base_reject=r["reject_reasons"]))
th = {(float(r["mica_mm"]), float(r["T_set_C"]), float(r["T_amb_C"]), r["condition"]): float(r["P_hold_W"])
      for r in csv.DictReader(open(os.path.join(ROOT, "validation", "results", "fea_cell_thermal_cases.csv"), encoding="utf-8-sig"))}
mica_gain = {"3": 1.0, "6": round(th[(3.0, 65.0, 25.0, "정상")] / th[(6.0, 65.0, 25.0, "정상")], 4)}   # 같은 온도 상승에 필요한 전력 비 → 플랜트 이득 비
data = dict(glb=glb, parts=parts, cad=dict(ztop=26.2, cell_x=200.0, cell_y=170.0), recommend=rec, recAll=rec_all, bump=bump, thermal=dict(mica_gain=mica_gain))
html = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()
html = html.replace("/*CSS*/", open(os.path.join(HERE, "style.css"), encoding="utf-8").read())
html = html.replace("<script>/*DATA*/</script>", "<script>window.TF_DATA=" + json.dumps(data, ensure_ascii=False) + "</script>")
html = html.replace("<script>/*APP*/</script>", "<script>" + open(out_js, encoding="utf-8").read().replace("</script", "<\\/script") + "</script>")
dst = os.path.join(SIM, "dist", "ThermoFlow2_Simulator.html")
open(dst, "w", encoding="utf-8").write(html)
print("built", dst, round(len(html) / 1e6, 2), "MB")
# 웹 홈페이지판 (셀 충전 지도를 중심에): 같은 앱·데이터, 배치만 다름 → docs/simulator/index.html
web = open(os.path.join(HERE, "index_web.html"), encoding="utf-8").read().replace("/*CSS*/", open(os.path.join(HERE, "style.css"), encoding="utf-8").read())
web = web.replace("/*WEBCSS*/", open(os.path.join(HERE, "web.css"), encoding="utf-8").read())
web = web.replace("<script>/*DATA*/</script>", "<script>window.TF_DATA=" + json.dumps(data, ensure_ascii=False) + "</script>")
web = web.replace("<script>/*APP*/</script>", "<script>" + open(out_js, encoding="utf-8").read().replace("</script", "<\\/script") + "</script>")
for d in (os.path.join(SIM, "dist", "ThermoFlow2_Simulator_Web.html"), os.path.join(ROOT, "docs", "simulator", "index.html")):
    os.makedirs(os.path.dirname(d), exist_ok=True); open(d, "w", encoding="utf-8").write(web); print("built", d)
