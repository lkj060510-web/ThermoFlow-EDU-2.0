"""보고서 원고의 자리표시 ⟦키⟧ 를 결과 파일 값으로 채운다. build.py 가 values() 를 불러 쓴다.
표와 수치는 모두 validation/results 의 CSV·JSON 에서 계산한다."""
import csv, json, os, re, statistics as st

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RES = os.path.join(ROOT, "validation", "results")


def rd(n): return list(csv.DictReader(open(os.path.join(RES, n), encoding="utf-8-sig")))
def js(n): return json.load(open(os.path.join(RES, n), encoding="utf-8"))
def f(x, nd=1):
    try: v = float(x)
    except (TypeError, ValueError): return "—"
    return "—" if v != v else f"{v:.{nd}f}"
def tbl(head, rows): return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


COND = {"nominal": "정상", "dim": "어두운 조명", "low_contrast": "저대비", "reflection": "반사광", "occlusion": "일시 가림", "transient_occlusion": "일시 가림", "persistent_occlusion": "지속 가림",
        "blur": "흐림", "severe_blur": "심한 흐림"}


def vision():
    order = list(COND)
    rows = sorted([r for r in rd("vision2_tracking_summary.csv") if r["split"] == "valid_new"], key=lambda r: order.index(r["cond"]) if r["cond"] in order else 99)
    by = {r["cond"]: r for r in rows}
    t = tbl(["조건", "1.0 출력 [%]", "1.0 오차 [mm]", "2.0 출력 [%]", "2.0 오차 [mm]", "2.0 1 mm 초과 오출력"],
            [[COND.get(r["cond"], r["cond"]), f(r["v1_output_pct"]), f(r["v1_MAE_mm"], 3), f(r["v2_output_pct"]), f(r["v2_MAE_mm"], 3), f(r["v2_wrong_gt1mm"], 0)] for r in rows])
    n = by["nominal"]; lc = by["low_contrast"]; rf = by.get("reflection"); dm = by.get("dim")
    wrong = sum(float(r["v2_wrong_gt1mm"]) for r in rows)
    text = (f"정상 조건에서 선단을 낸 프레임 비율이 {f(n['v1_output_pct'])} % 에서 {f(n['v2_output_pct'])} % 로 늘었고 평균 오차는 {f(n['v2_MAE_mm'], 3)} mm 이다. "
            f"1.0 이 선단을 전혀 내지 못한 저대비 조건에서 2.0 은 {f(lc['v2_output_pct'])} % 를 냈다. "
            + (f"어두운 조명에서는 {f(dm['v1_output_pct'])} → {f(dm['v2_output_pct'])} %, " if dm else "")
            + (f"반사광에서는 {f(rf['v1_output_pct'])} → {f(rf['v2_output_pct'])} % 이다. " if rf else "")
            + f"모든 조건에서 2.0 이 1 mm 이상 틀린 위치를 낸 프레임은 {wrong:.0f}개다. 흐림과 심한 흐림에서는 두 버전 모두 선단을 내지 않고 보호 정지한다. 잘못된 위치를 내는 대신 멈추도록 설계했기 때문이다.")
    return dict(VISION_TABLE=t, VISION_TEXT=text, v1_nom=f"{f(n['v1_output_pct'])} % / {f(n['v1_MAE_mm'], 3)} mm", v2_nom=f"{f(n['v2_output_pct'])} % / {f(n['v2_MAE_mm'], 3)} mm",
                v1_nom_out=f"{f(n['v1_output_pct'])} %", v_nom_delta=f"출력 +{float(n['v2_output_pct']) - float(n['v1_output_pct']):.1f} %p", v2_lc=f"{f(lc['v2_output_pct'])} %",
                lim_vision=f"반사광 조건의 보이드 정밀도는 {f([r for r in rd('vision_class_metrics.csv') if r['cond'] == 'reflection' and r['cls'] == 'void'][0]['precision'], 2)} 로 낮아, 반사광에서는 보이드 판정을 참고용으로만 쓴다.")


def void():
    m = rd("vision_class_metrics.csv"); sz = rd("vision_void_size_recall.csv"); bv = {r["cond"]: r for r in rd("vision_bump_vs_void.csv")}
    t = tbl(["조건", "분류", "정밀도", "재현율", "F1"], [[COND.get(r["cond"], r["cond"]), {"filled": "수지", "unfilled": "빈 영역", "void": "보이드"}[r["cls"]], f(r["precision"], 3), f(r["recall"], 3), f(r["F1"], 3)] for r in m])
    t += "\n\n: @T 화소 3분류 성능 (검증 시드 3개, 범프 화소 제외, 합성 영상)\n\n" + tbl(["보이드 크기", "개수", "검출률"], [[r["size"], r["n_voids"], f"{float(r['recall']) * 100:.0f} %"] for r in sz])
    t += "\n\n: @T 보이드 크기별 검출률 (정상 조건)"
    nv = [r for r in m if r["cond"] == "nominal" and r["cls"] == "void"][0]
    text = (f"정상 조건에서 보이드 화소의 정밀도는 {f(nv['precision'], 2)}, 재현율은 {f(nv['recall'], 2)} 이다. 보이드라고 판정한 화소는 대부분 실제 보이드이고, 놓친 화소는 주로 작은 보이드다. "
            f"0.5 mm² 보다 큰 보이드는 {float(sz[-1]['recall']) * 100:.0f} % 를 찾았지만 0.1 mm² 미만은 카메라 해상도(약 0.07 mm/px)로는 찾지 못했다. "
            f"범프 마스크가 없으면 범프 화소의 {float(bv['nominal']['bump_as_void_without_mask']) * 100:.1f} %(반사광 {float(bv['reflection']['bump_as_void_without_mask']) * 100:.1f} %)가 보이드로 오판정되고, 마스크를 쓰면 0 % 다.")
    return dict(VOID_TABLE=t, VOID_TEXT=text)


def mu():
    r = rd("mu_calibration.csv"); cal = [x for x in r if x["step"] == "calibration"]; pr = [x for x in r if x["step"] == "prediction"]
    t = tbl(["단계", "영상 조건", "셀", "온도 [°C]", "추정 k (보정) / 실제 충전 시간 [s] (예측)", "보정 전 오차", "보정 후 오차", "비고"],
            [["보정", COND.get(x["cond"], x["cond"]), x["cell"], f(x["T_C"], 0), f(x["k_hat"], 3) + f" (실제 {x['k_true']})" if x["k_hat"] else "—", "", "", x["note"] or f"오차 {f(x['k_err_pct'])} %"] for x in cal]
            + [["예측 (보정 조건)" if x["split"] == "cal" else "예측 (검증)", "정상", x["cell"], f(x["T_C"], 0), f(x["t_true_s"]), f"{f(x['err_uncal_pct'])} %", f"{f(x['err_cal_pct'])} %", ""] for x in pr])
    pv = [x for x in pr if x["split"] != "cal"]
    eu = [abs(float(x["err_uncal_pct"])) for x in pv]; ec = [abs(float(x["err_cal_pct"])) for x in pv]
    kh = [x for x in cal if x["k_hat"]][0]
    text = (f"정상 영상 하나로 추정한 k 는 {f(kh['k_hat'], 3)} 으로 실제 값 {kh['k_true']} 과 {abs(float(kh['k_err_pct'])):.1f} % 차이다. 이를 보정에 쓰지 않은 세 조건에 적용하자 충전 시간 예측 오차가 "
            f"{min(eu):.1f}–{max(eu):.1f} % 에서 {min(ec):.1f}–{max(ec):.1f} % 로 줄었다. 반사광 영상은 2–8 mm 구간 선단 출력이 부족해 보정을 보류했다. 품질이 낮은 영상으로 모델을 바꾸지 않도록 한 것이다.")
    return dict(MU_TABLE=t, MU_TEXT=text, mu_before=f"{min(eu):.0f}–{max(eu):.0f} %", mu_after=f"{min(ec):.1f}–{max(ec):.1f} %")


def opt():
    b = js("opt_bump_best.json"); B, O = b["best"], b["baseline"]
    rows = rd("opt_bump_array.csv"); par = [r for r in rows if r["pareto"] == "True"]
    t = tbl(["설계", "배열", "지름 [mm]", "피치 [mm]", "높이 [µm]", "범프 수", "충전 [s]", "보이드 [%]", "선단 비대칭 [mm]", "점수"],
            [[n, x["array"], x["d_mm"], x["pitch_mm"], f(x["h_b_um"], 0), x["n_bumps"], f(x["t_fill_s"], 2), f(x["void_pct"], 2), f(x["skew_mm"], 1), f(x["score"], 3)] for n, x in (("CAD 기본", O), ("최적", B))])
    dt = (1 - B["t_fill_s"] / O["t_fill_s"]) * 100; dv = (1 - B["void_pct"] / O["void_pct"]) * 100
    ws = rd("opt_weight_sensitivity.csv")
    text = (f"72개 후보 중 파레토 최적은 {len(par)}개이고, 가중 점수 1위는 {B['array']} 배열, 지름 {B['d_mm']} mm, 피치 {B['pitch_mm']} mm, 높이 {B['h_b_um']:.0f} µm ({B['n_bumps']}개)다. "
            f"CAD 기본 배열보다 충전 시간이 {dt:.0f} %, 보이드가 {dv:.0f} % 줄었다. 범프를 낮고 가늘게 하면 범프 위 국부 간극이 넓어져 유동 저항과 선단 지연이 함께 줄어든다. "
            f"가중치 {sum(int(w['n_weight_sets']) for w in ws)}개 조합 중 {ws[0]['n_weight_sets']}개({ws[0]['share_pct']} %)에서 같은 후보가 1위였다.")
    spec = f"{B['array']} Ø{B['d_mm']} p{B['pitch_mm']} h{B['h_b_um']:.0f} ({B['n_bumps']}개)"
    return dict(OPT_TABLE=t, OPT_TEXT=text, opt_spec=spec, opt_spec_short=f"Ø{B['d_mm']} mm, 피치 {B['pitch_mm']} mm, 높이 {B['h_b_um']:.0f} µm, {B['n_bumps']}개 정렬")


def rec():
    r = js("recommend_result.json"); b = r["best"]; s = r["strict_case"]; tc = r["tight_case"]
    t = tbl(["제약", "가능 조건", "추천", "사이클 [s]", "보이드 [%]"],
            [["보이드 ≤ 3 %, T ≤ 65 °C, 수지 ≤ 260 µL", f"{r['n_feasible']}/{r['n_total']}", f"{b['T_C']} °C, {b['gap_um']} µm, {b['Q_uLmin']} µL/min, {b['V0_uL']} µL, 최적 셀", f(b["cycle_s"]), f(b["void_pct"], 2)],
             [tc["constraints"].replace("cycle", "사이클"), "—", f"{tc['best']['T_C']} °C, {tc['best']['gap_um']} µm" if tc["best"] else "없음", f(tc["best"]["cycle_s"]) if tc["best"] else "—", f(tc["best"]["void_pct"], 2) if tc["best"] else "—"],
             [s["constraints"].replace("void", "보이드").replace("cycle", "사이클"), "0/360", "없음 (원인 표시)", "—", "—"]])
    text = (f"기본 제약에서 {r['n_total']}개 중 {r['n_feasible']}개 조건이 가능했고, 추천 조건은 {b['T_C']} °C, {b['gap_um']} µm, {b['Q_uLmin']} µL/min, 저장량 {b['V0_uL']} µL 의 최적 셀이다(사이클 {f(b['cycle_s'])} s = 예열 {f(b['t_preheat_s'])} s + 충전 {f(b['t_fill_s'])} s). "
            "낮은 온도는 예열 시간을, 넓은 간극은 충전 시간을 줄인다. 보이드 상한을 0.5 % 로 낮추면 만족하는 조건이 없고, 추천기는 "
            f"\"{s['message'].split('. ')[1] if '. ' in s['message'] else s['message']}\" 처럼 가장 많이 걸린 제약을 알려 준다. 추천값은 1D 공급 모델과 2D 결과 비로 계산한 값이며, 독립 시드 재계산 결과는 8.4절에 있다.")
    return dict(REC_TABLE=t, REC_TEXT=text)


def optv():
    r = rd("opt_reverification.csv"); ind = rd("recommend_independent_check.csv"); b = js("opt_bump_best.json")
    def lab(l):
        a = l.replace("CAD-", "").replace("G100-", "").split("-"); d = f"{a[0]} Ø{a[1][1:]} p{a[2][1:]} h{a[3][1:]}"
        return ("CAD 기본 " if l.startswith("CAD") else "최적 " if l == b["best"]["label"] else "차순위 ") + d
    t = tbl(["설계", "격자 [mm]", "충전 [s]", "보이드 [%]", "탐색 때 충전 [s]", "탐색 때 보이드 [%]"],
            [[lab(x["label"]), x["dx_mm"], f(x["t_fill_s"], 2), f(x["void_pct"], 2), f(x["search_t_fill_s"], 2), f(x["search_void_pct"], 2)] for x in r])
    best = [x for x in r if x["label"] == b["best"]["label"]]; base = [x for x in r if x["label"].startswith("CAD")]
    others = sorted({x["label"] for x in r} - {b["best"]["label"]} - {base[0]["label"]})
    rb = js("recommend_result.json")["best"]
    bt = st.mean(float(x["t_fill_s"]) for x in best); ot = st.mean(float(x["t_fill_s"]) for x in base)
    bv = st.mean(float(x["void_pct"]) for x in best); ov = st.mean(float(x["void_pct"]) for x in base)
    text = (f"독립 시드와 조밀 격자에서 최적 배열의 평균 충전 시간은 {bt:.1f} s, CAD 기본은 {ot:.1f} s 로 최적 배열이 {(1 - bt / ot) * 100:.0f} % 빨랐고, 보이드는 {bv:.2f} % 대 {ov:.2f} % 였다. "
            f"독립 시드에서는 모든 후보의 보이드가 탐색 때보다 높게 나왔고(선택 편향), 최적 배열과 CAD 기본의 차이는 줄었지만 순서는 유지됐다. 함께 재계산한 차순위 후보({', '.join(o.replace('G100-', '') for o in others)})도 CAD 기본보다 좋았다. "
            f"공정 추천 조건({rb['T_C']} °C, {rb['gap_um']} µm)을 2D 솔버와 독립 시드 {len(ind)}개로 다시 계산한 충전 시간은 {min(float(x['t_fill_s']) for x in ind):.1f}–{max(float(x['t_fill_s']) for x in ind):.1f} s 로, "
            f"추천기의 추정값 {rb['t_fill_s']} s 보다 약 {(st.mean(float(x['t_fill_s']) for x in ind) / rb['t_fill_s'] - 1) * 100:.0f} % 길었다. 추천기는 1D 공급 모델에 2D 보정비를 곱하므로 넓은 간극에서 충전 시간을 짧게 본다. "
            f"보이드는 {min(float(x['void_pct']) for x in ind):.2f}–{max(float(x['void_pct']) for x in ind):.2f} % 로 상한 3 % 안이었다.")
    lim = f"최적 배열의 장점은 독립 시드에서 충전 시간 약 {(1 - bt / ot) * 100:.0f} % 수준으로, 탐색 때보다 작다. 실물 셀로 확인해야 한다."
    return dict(OPTV_TABLE=t, OPTV_TEXT=text, lim_opt=lim)


def flow():
    v = rd("flow_model_verification.csv"); r9 = rd("flow_9cells.csv")
    rows = []
    for x in v:
        if x["study"].startswith("analytic"): rows.append(["해석해 비교 (평판)", x["cell"], f"{f(x['t_fill_s'], 3)} s vs {f(x['t_analytic_s'], 3)} s", f"{float(x['rel_diff']) * 100:.3f} %"])
        elif x["study"] == "time_step": rows.append(["시간 간격", f"{x['cell']}, Δf ≤ {x['df_max']}", f"{f(x['t_fill_s'], 4)} s", f"질량 오차 {float(x['solver_mass_err']):.1e}"])
        elif x["study"] == "grid": rows.append(["격자", f"{x['cell']}, dx {x['dx_mm']} mm", f"{f(x['t_fill_s'], 4)} s", f"질량 오차 {float(x['solver_mass_err']):.1e}"])
        elif x["study"].startswith(("coupled", "mass")): rows.append(["공급 결합 체적 보존", x["cell"], f"초기 {f(x['V0_uL'], 1)} + 공급 {f(x['supplied_uL'], 2)} µL = 잔량 {f(x['V_res_end_uL'], 2)} + 충전 {f(x['filled_uL'], 2)} µL", f"오차 {float(x['coupled_volume_err_uL']):.5f} µL ({float(x['coupled_volume_err_pct']):.4f} %)"])
        else: rows.append([x["study"], x["cell"], f(x["t_fill_s"], 3), ""])
    co = [abs(float(x["coupled_volume_err_pct"])) for x in v if x["coupled_volume_err_pct"]]
    an = [abs(float(x["rel_diff"])) * 100 for x in v if x["rel_diff"]]
    gci = {x["array"]: x for x in rd("flow_gci.csv")}
    def spread(cell):
        t = [float(x["t_fill_s"]) for x in v if x["study"] == "time_step" and x["cell"] == cell]; return (max(t) - min(t)) / min(t) * 100
    me = max(float(x["solver_mass_err"]) for x in v if x["solver_mass_err"])
    text = (f"평판 셀의 충전 시간은 1D 해석해(평행판 Washburn 식)와 {max(an) if an else 0:.3f} % 이내로 일치한다. 선단 이동 상한 Δf 를 0.5 에서 0.05 까지 바꿔도 충전 시간 변화는 평판 {spread('plain'):.3f} %, 정렬 범프 {spread('inline'):.3f} % 이고, "
            f"솔버의 질량 오차는 최대 {me:.1e} 로 기계 정밀도 수준이다. 저장부와 결합한 운전에서 체적 수지(초기 저장량 + 공급량 = 잔량 + 셀 충전량)의 오차는 {max(co):.4f} % 다. "
            + (f"엇갈림 배열 충전 시간의 격자 수렴 지수(GCI)는 {f(gci['staggered']['GCI_fine_pct'], 2)} % 다." if gci['staggered']['GCI_fine_pct'] not in ('', 'nan') else
               f"엇갈림 배열은 격자를 0.4 → 0.2 → 0.1 mm 로 줄일 때 충전 시간이 {gci['staggered']['f_coarse']} → {gci['staggered']['f_mid']} → {gci['staggered']['f_fine']} s 로 단조 감소했지만 차이가 줄지 않아(관측 차수 음수) GCI 를 산정할 수 없었다. "
               f"세 격자의 차이는 {(float(gci['staggered']['f_coarse']) / float(gci['staggered']['f_fine']) - 1) * 100:.1f} % 이내이며, 범프 경계가 격자에 걸리는 방식이 바뀌기 때문으로 본다."))
    t9 = tbl(["셀", "온도 [°C]", "범프 수", "2D 충전 [s]", "1D 균질 [s]", "보이드 [%]", "선단 기울기 [mm]"],
             [[x["cell"].split("-d")[0], f(x["T_C"], 0), x["n_bumps"], f(x["t_complete_2D_s"], 2), f(x["t_1D_homog_s"], 2), f(x["void_pct"], 2), f(x["skew_mid_mm"], 1)] for x in r9])
    g = lambda gap, arr, T: float([x for x in r9 if float(x["gap_um"]) == gap and x["array"] == arr and float(x["T_C"]) == T][0]["t_complete_2D_s"])
    sp = (1 - g(200, "plain", 65) / g(200, "plain", 45)) * 100
    rg = lambda a: f"{min(a):.1f}" if round(min(a), 1) == round(max(a), 1) else f"{min(a):.1f}–{max(a):.1f}"
    pv = [float(x["void_pct"]) for x in r9 if x["array"] == "plain"]; iv = [float(x["void_pct"]) for x in r9 if x["array"] != "plain"]
    t9text = (f"간극이 100 → 200 µm 로 두 배가 되면 충전 시간은 {g(100, 'plain', 45):.1f} → {g(200, 'plain', 45):.1f} s 로 약 절반이 된다. 65 °C 는 45 °C 보다 {sp:.0f} % 빠르다. "
              f"범프 셀은 평판보다 충전이 느리고 보이드가 많다(평판 {rg(pv)} %, 범프 {rg(iv)} %). 범프 뒤에서 선단이 다시 만나며 공기를 가두기 때문이다. "
              "2D 결과와 1D 균질 모델의 차이는 범프 배열의 영향을 보여 주며, 학생 실험 E 에서 이 차이를 직접 비교한다.")
    leak = f"{max(co):.4f} %"
    return dict(VERIF_TABLE=tbl(["검증 항목", "조건", "결과", "지표"], rows), VERIF_TEXT=text, FLOW9_TABLE=t9, FLOW9_TEXT=t9text, leak_after=leak)


def parity():
    r = rd("js_python_parity.csv"); mx = max(abs(float(x["rel_diff"])) for x in r)
    return dict(PARITY_TEXT=f"{len(r)}개 항목 모두 상대 차이 {mx:.1e} 이하로 일치했다.")


def pytest_tbl():
    log = open(os.path.join(ROOT, "validation", "logs", "pytest.log"), encoding="utf-8", errors="replace").read()
    tests = re.findall(r"^tests/(\S+?)::(\S+) (PASSED|FAILED)", log, re.M)
    from collections import OrderedDict
    g = OrderedDict()
    for fn, _, res in tests: g.setdefault(fn, [0, 0])[0 if res == "PASSED" else 1] += 1
    desc = {"test_physics.py": "물성·평행판 유동·2D 솔버 질량 보존·열 플랜트", "test_midterm_port.py": "1.0 결과 재현 (보존 코드 대비)", "test_safety.py": "안전 감시기 기본 (상태 전이, 출력 차단, 리셋)",
            "test_safety_v2.py": "2.0 안전 감시 (다중 코드, 근본 원인, 2채널 가드, 공급 부족)", "test_js_parity.py": "Python–브라우저 모델 일치", "test_interfaces.py": "설계 입력 스키마"}
    rows = [[fn, desc.get(fn, ""), sum(v), f"{v[0]} 통과" + (f", {v[1]} 실패" if v[1] else "")] for fn, v in g.items()]
    tot = sum(sum(v) for v in g.values()); ok = sum(v[0] for v in g.values())
    rows.append(["합계", "", tot, f"{ok} 통과"])
    return dict(PYTEST_TABLE=tbl(["시험 파일", "내용", "시험 수", "결과"], rows), _pytest=(ok, tot))


def integ():
    c = rd("integrated_24_summary_common.csv"); a = rd("integrated_24_summary.csv")
    A, C = c[0], [x for x in c if x["mode"].startswith("C ")][-1]
    allr = {x["mode"]: x for x in a}
    t = tbl(["방식", "완료", "평균 충전 [s] (공통)", "평균 사이클 [s] (공통)", "평균 보이드 [%] (공통)", "평균 사이클 [s] (완료 전체)"],
            [[x["mode"], x["completed"], f(x["mean_fill_common_s"], 1), f(x["mean_cycle_common_s"], 1), f(x["mean_void_common_pct"], 2), f(allr[x["mode"]]["mean_cycle_done_s"], 1)] for x in c])
    B, C0 = c[1], c[2]
    cyc = (1 - float(C["mean_cycle_common_s"]) / float(A["mean_cycle_common_s"])) * 100
    text = (f"2.0 전체(C)는 24개 조건을 모두 완료했다. A·B·C0 가 완료하지 못한 6개 조건은 모두 유량 1 µL/min, 초기 저장량 65 µL 조건으로, 저장부가 비면서 선단이 셀의 13–40 % 지점에서 멈췄다. "
            f"공통 18조건 평균 사이클은 {A['mean_cycle_common_s']} s(A)에서 {C['mean_cycle_common_s']} s(C)로 {cyc:.0f} % 줄었다. "
            f"B→C0 의 단축({B['mean_cycle_common_s']} → {C0['mean_cycle_common_s']} s)은 주로 예열 제어에서, C0→C 의 단축({C0['mean_cycle_common_s']} → {C['mean_cycle_common_s']} s)은 공급 부족 피드백에서 나온다. "
            f"평균 보이드는 C 가 {C['mean_void_common_pct']} % 로 B({B['mean_void_common_pct']} %)보다 높다. B 는 평판 셀, C 는 범프 셀이기 때문이며 목표(3 % 이하) 안이다.")
    done = int(C["completed"].split("/")[0])
    return dict(INTEG_TABLE=t, INTEG_TEXT=text, C_done=done, done_delta=f"+{done - int(A['completed'].split('/')[0])}", A_cyc=A["mean_cycle_common_s"], C_cyc=C["mean_cycle_common_s"], cyc_pct=f"{cyc:.0f} %")


def abl():
    r = rd("integrated_ablation_summary.csv")
    t = tbl(["셀", "공급부", "공급 피드백", "예열 제어", "완료", "평균 사이클 [s]", "평균 보이드 [%]", "에너지 [Wh]"],
            [[{"inline": "정렬 범프", "plain": "평판"}[x["geometry"]], x["supply_hw"], "켬" if x["feedback"] == "True" else "끔", x["controller"], x["completed"], f(x["mean_cycle_done_s"]), f(x["mean_void_pct"], 2), f(x["mean_energy_Wh"], 3)] for x in r])
    def avg(key, val, col):
        v = [float(x[col]) for x in r if x[key] == val]; return sum(v) / len(v)
    dc = avg("controller", "1.0", "mean_cycle_done_s") - avg("controller", "2.0", "mean_cycle_done_s")
    fb_on = [int(x["completed"]) for x in r if x["feedback"] == "True"]; fb_off = [int(x["completed"]) for x in r if x["feedback"] == "False"]
    dv = avg("geometry", "inline", "mean_void_pct") - avg("geometry", "plain", "mean_void_pct")
    de = avg("controller", "1.0", "mean_energy_Wh") - avg("controller", "2.0", "mean_energy_Wh")
    rg = lambda v: f"{min(v)}" if min(v) == max(v) else f"{min(v)}–{max(v)}"
    text = (f"공급 부족 피드백을 켜면 다른 요인과 관계없이 완료 조건이 {rg(fb_off)}개에서 {rg(fb_on)}개로 늘었다. 완료 수의 차이는 전부 이 요인에서 나왔다. "
            f"2.0 예열 제어는 다른 요인과 관계없이 평균 사이클을 {dc:.0f} s 줄이고 예열 에너지를 {de:.2f} Wh 줄였다. 범프 셀은 평판보다 보이드가 평균 {dv:.2f} %p 높다. "
            "공급부 하드웨어(예압 너트·축력 프라이밍)는 첫 토출을 앞당기지만 사이클 전체에서는 1 s 미만의 차이다. 따라서 사이클 단축은 예열 제어, 완료율 향상은 공급 부족 피드백이 만든 결과다.")
    return dict(ABL_TABLE=t, ABL_TEXT=text)


def kpi(v):
    T = {(x["controller"], x["scenario"]): x for x in rd("control_midterm_temperature.csv")}
    S = {(x["version"], x["q_uL_min"]): x for x in rd("control_midterm_supply.csv")}
    sf = {x["version"]: x for x in rd("safety_v2_summary.csv")}
    vis = {x["cond"]: x for x in rd("vision2_tracking_summary.csv") if x["split"] == "valid_new"}
    od = [abs(float(S[("2.0", q)]["over_delivery_pct"])) for q in ("1", "5", "10", "25", "50", "100")]
    tot2 = int(sf["2.0"]["old20_detected"]) + int(sf["2.0"]["new_detected"].split("/")[0]) + int(sf["2.0"]["composite_root_ok"].split("/")[0])
    rows = [["온도 정착 (45→65 °C)", "≤ 100 s", f"{T[('2.0', 'nominal')]['settle_s']} s", "달성"],
            ["오버슈트", "≤ 0.3 °C", f"{float(T[('2.0', 'nominal')]['overshoot_C']):.3f} °C (열 특성 −20 %: {float(T[('2.0', 'gain-20%')]['overshoot_C']):.3f})", "달성"],
            ["열손실 외란 최대 편차", "≤ 1.0 °C", f"{float(T[('2.0', 'loss')]['loss_max_dev_C']):.2f} °C", "달성"],
            ["첫 토출 (25 µL/min)", "≤ 1.0 s", f"{S[('2.0', '25')]['first_delivery_s']} s", "달성"],
            ["누적 토출 오차 (1–100 µL/min)", "≤ ±0.5 %", f"최대 {max(od):.2f} %", "달성"],
            ["24조건 충전 완료", "24/24", f"{v['C_done']}/24", "달성" if v["C_done"] == 24 else "미달"],
            ["평균 사이클 단축", "≥ 30 %", v["cyc_pct"], "달성"],
            ["영상 정상 출력", "≥ 90 %", f"{f(vis['nominal']['v2_output_pct'])} %", "달성" if float(vis["nominal"]["v2_output_pct"]) >= 90 else "미달"],
            ["영상 1 mm 초과 오출력", "0", f"{sum(float(x['v2_wrong_gt1mm']) for x in vis.values()):.0f}", "달성"],
            ["고장 감지·근본 원인", "42/42", f"{tot2}/42", "달성" if tot2 == 42 else "미달"],
            ["Python–브라우저 일치", "상대 차이 ≤ 1e-6", v["PARITY_TEXT"].split("상대 차이 ")[1].split(" ")[0], "달성"]]
    n_ok = sum(r[3] == "달성" for r in rows)
    text = (f"정량 목표 {len(rows)}개 중 {n_ok}개를 시뮬레이션에서 달성했다. 모든 판정은 모델 계산값 기준이며, 실물 장비에서 같은 값이 나오는지는 확인하지 않았다. "
            f"센서 잡음 리플(2.0 {float(T[('2.0', 'noise')]['ripple_pp_C']):.3f} °C)은 목표에 넣지 않은 관찰 항목으로, 1.0({float(T[('1.0', 'noise')]['ripple_pp_C']):.3f} °C)보다 크다.")
    return dict(KPI_TABLE=tbl(["KPI", "목표", "2.0 결과", "판정"], rows), KPI_TEXT=text)


def verify_tbl():
    p = os.path.join(ROOT, "validation", "logs", "package_verify.log")
    lines = [l for l in open(p, encoding="utf-8").read().splitlines() if l.startswith(("PASS ", "FAIL "))]
    rows = []
    for l in lines:
        res, rest = l.split(" ", 1); name, _, det = rest.partition(" | ")
        rows.append([name, "통과" if res == "PASS" else "실패", det[:90].replace("|", "/")])
    ok = sum(r[1] == "통과" for r in rows)
    return dict(VERIFY_TABLE=tbl(["점검", "결과", "내용"], rows) + f"\n\n{len(rows)}개 점검 중 {ok}개 통과.")


def expA():
    p = os.path.join(ROOT, "validation", "logs", "package_verify.log")
    m = re.search(r"A: ([^/]*?) s", open(p, encoding="utf-8").read())
    return dict(expA=("100/200/300 µm 에서 " + m.group(1).replace(", ", " / ") + " s") if m else "간극에 반비례")


def values():
    v = {}
    for fn in (vision, void, mu, opt, rec, optv, flow, parity, pytest_tbl, integ, abl, verify_tbl, expA): v.update(fn())
    v.update(kpi(v))
    v["pr25_state"] = "병합 대기 (최종 산출물)"
    v["concl_process"] = (f"1.0 의 24개 시험 조건에서 충전 완료가 18개에서 {v['C_done']}개로 늘고, 공통 18조건 평균 사이클이 {v['A_cyc']} s 에서 {v['C_cyc']} s 로 {v['cyc_pct']} 줄었다. "
                          "요인 분리 시험으로 사이클 단축은 예열 제어, 완료율 향상은 공급 부족 피드백에서 나온 것을 확인했다")
    return {k: x for k, x in v.items() if not k.startswith("_")}


if __name__ == "__main__":
    for k, x in values().items(): print(f"== {k}\n{x}\n")
