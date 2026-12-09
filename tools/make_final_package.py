"""최종 제출 ZIP 구성: 00_START_HERE.pdf, 01–14 폴더, README.txt.

사용: python tools/make_final_package.py [출력 폴더]   (기본: /tmp/ThermoFlow-EDU-2.0_Final)
- 저장소의 결과 파일을 산출물 번호별 폴더로 복사한다. 같은 파일을 두 폴더에 넣지 않는다(코드 스냅숏 제외).
- 캐시(__pycache__, *.pyc), 이전 판(legacy/), 절대 경로가 들어간 파일은 넣지 않는다.
- 마지막에 ZIP 을 만들고 새 폴더에 풀어 파일 수·해시를 확인한다.
"""
import csv, glob, hashlib, os, re, shutil, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else "/tmp/ThermoFlow-EDU-2.0_Final"
NAME = "ThermoFlow-EDU-2.0_Final"
PKG = os.path.join(ROOT, "simulator", "dist", "ThermoFlow2_Simulator_Package")
R = lambda *p: os.path.join(ROOT, *p)


def cp(src, dst_dir, name=None):
    os.makedirs(dst_dir, exist_ok=True)
    if os.path.isdir(src):
        shutil.copytree(src, os.path.join(dst_dir, name or os.path.basename(src)), ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"), dirs_exist_ok=True)
    else:
        if not os.path.exists(src): raise FileNotFoundError(src)
        shutil.copy2(src, os.path.join(dst_dir, name or os.path.basename(src)))


def cpg(pattern, dst_dir):
    fs = sorted(glob.glob(R(pattern)))
    if not fs: raise FileNotFoundError(pattern)
    for f in fs: cp(f, dst_dir)


def readme(d, title, lines):
    open(os.path.join(d, "README.md"), "w", encoding="utf-8").write(f"# {title}\n\n" + "\n".join(lines) + "\n")


def main():
    if os.path.exists(DST): shutil.rmtree(DST)
    top = os.path.join(DST, NAME); os.makedirs(top)
    D = lambda n: os.path.join(top, n)
    cp(R("docs", "START_HERE", "00_START_HERE.pdf"), top)
    # 01 보고서
    cp(R("docs", "report", "ThermoFlow2_Technical_Report.pdf"), D("01_Technical_Report")); cp(R("docs", "report", "ThermoFlow2_Technical_Report.docx"), D("01_Technical_Report"))
    # 02 CAD
    d = D("02_CAD"); cp(R("cad", "assembly", "out", "ThermoFlow_EDU2_g200_inline.step"), d); cp(R("cad", "assembly", "out", "ThermoFlow_EDU2_g200_inline.glb"), d)
    cp(R("cad", "assembly", "out", "parts"), d, "parts_STEP"); cp(R("cad", "assembly", "out", "cells"), d, "cells_STEP")
    cpg("cad/assembly/render/*.png", os.path.join(d, "renders"))
    readme(d, "02 CAD", ["- ThermoFlow_EDU2_g200_inline.step: 전체 조립체 (200 µm inline 셀 장착)", "- parts_STEP/: 부품별 STEP (파일 이름 = CAD 부품 ID = 도면 번호 TF2-P_⟨ID⟩ = BOM part_id)",
                          "- cells_STEP/: 표준 셀 9종과 최적 셀", "- .glb: 가상 실험실 3D 모델", "- 생성 스크립트: GitHub 저장소 cad/assembly/build.py"])
    # 03 도면·BOM
    d = D("03_Drawings_BOM"); cp(R("docs", "books", "ThermoFlow2_Mechanical_Drawing_Book.pdf"), d)
    cp(R("drawings", "TF2_BOM.csv"), d); cp(R("drawings", "TF2_BOM.xlsx"), d); cpg("drawings/*.dxf", os.path.join(d, "DXF"))
    # 04 전기
    d = D("04_Electrical"); cp(R("docs", "books", "ThermoFlow2_Electrical_Design_Book.pdf"), d)
    cp(R("electronics", "kicad", "ThermoFlow2_RevG"), d, "KiCad_RevG"); cp(R("drawings", "TF2-E01_harness_table.csv"), d)
    sp = os.path.join(d, "SPICE"); [cp(f, sp) for f in glob.glob(R("electronics", "spice", "*")) if not f.endswith(".log")]
    # 05 해석
    d = D("05_Engineering_Analysis"); cp(R("docs", "books", "ThermoFlow2_Engineering_Analysis.pdf"), d)
    for f in ("analysis/structural/contact_fea.py", "analysis/structural/gap_sign_decomposition.py", "analysis/structural/run_fea.py", "src/thermoflow/hs2d.py", "src/thermoflow/materials.py"):
        cp(R(f), os.path.join(d, "code"))
    cpg("analysis/thermal/*.py", os.path.join(d, "code"))
    # 06–08 알고리즘 (문서 + 코드 스냅숏 + 결과)
    for n, title, doc, code, res in [
        ("06_Control", "Control (온도 제어·정밀 공급·안전 감시)", "ThermoFlow2_Control.pdf",
         ["src/thermoflow/thermal_midterm.py", "src/thermoflow/supply_midterm.py", "src/thermoflow/safety_v2.py", "src/thermoflow/process.py", "validation/scripts/temperature_supply_control.py", "validation/scripts/safety_fault_injection.py"],
         ["control_midterm_temperature.csv", "control_midterm_supply.csv", "safety_v2_summary.csv"]),
        ("07_Vision", "Vision (선단 추적·보이드·점도 보정)", "ThermoFlow2_Vision.pdf",
         ["src/thermoflow/vision2.py", "src/thermoflow/legacy_vision.py", "validation/scripts/vision_tracking_validation.py", "validation/scripts/vision_class_metrics.py", "validation/scripts/vision_viscosity_calibration.py"],
         ["vision2_tracking_summary.csv", "vision2_void_summary.csv", "mu_calibration.csv"]),
        ("08_Optimization", "Optimization (범프 배열·공정 조건 추천)", "ThermoFlow2_Optimization.pdf",
         ["src/thermoflow/optimize.py", "src/thermoflow/hs2d.py", "validation/scripts/bump_optimization_and_recommendation.py", "validation/scripts/optimization_verification.py"],
         ["opt_bump_array.csv", "opt_bump_best.json", "opt_reverification.csv", "recommend_result.json", "recommend_independent_check.csv"])]:
        d = D(n); cp(R("docs", "books", doc), d)
        for f in code:
            if f.startswith("src/"): cp(R(f), os.path.join(d, "code_snapshot"))   # 검증 스크립트·결과는 10_Validation에 한 번만 둔다
        readme(d, n, [f"- {doc}: 알고리즘 설명과 결과 요약", "- code_snapshot/: 핵심 알고리즘 모듈 사본 (원본·이력은 GitHub 저장소)",
                      "- 검증 스크립트: 10_Validation/Test_Code/validation_scripts/ (" + ", ".join(os.path.basename(f) for f in code if not f.startswith("src/")) + ")",
                      "- 결과 파일: 10_Validation/Summary_Data·Raw_Data/ (" + ", ".join(res) + ")"])
    # 09 시뮬레이터
    d = D("09_Executable_Simulator"); shutil.copytree(PKG, d, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # 10 검증
    d = D("10_Validation"); cp(R("docs", "books", "ThermoFlow2_Validation_Report.pdf"), d)
    for f in glob.glob(R("validation", "scripts", "*.py")): cp(f, os.path.join(d, "Test_Code", "validation_scripts"))
    for f in glob.glob(R("tests", "*")):
        if os.path.isfile(f): cp(f, os.path.join(d, "Test_Code", "tests"))
    raw = {"integrated_24.csv", "integrated_ablation_all.csv", "safety_v2_sil.csv", "vision2_tracking.csv", "vision2_voids_frames.csv", "opt_bump_array.csv", "recommend_all.csv",
           "flow_grid_convergence.csv", "flow_model_verification.csv", "fea_contact.csv", "fea_cell_thermal_cases.csv", "fea_cell_thermomech.csv", "js_python_parity.csv",
           "midterm_24cond_repro_detail.csv", "supply_calibration_grid.csv", "pi2_midterm_gain_search.csv", "mfpi_midterm_gain_search.csv", "recommend_sensitivity.csv",
           "opt_weight_sensitivity.csv", "vision_confusion_matrix.csv", "vision2_bubble_3d_vs_2d.csv", "cad_mc4v2_interference.csv", "cad_mc4v2_maintenance.csv"}
    for f in sorted(glob.glob(R("validation", "results", "*"))):
        if os.path.isdir(f): continue
        b = os.path.basename(f); cp(f, os.path.join(d, "Raw_Data" if b in raw else "Summary_Data"))
    cpg("validation/figures/*.png", os.path.join(d, "Figures"))
    for f in glob.glob(R("validation", "logs", "*")):
        if os.path.isfile(f): cp(f, os.path.join(d, "Execution_Logs"))
    # 11 GitHub
    d = D("11_GitHub"); cp(R("docs", "development", "ThermoFlow2_Development_History.pdf"), d); cp(R("README.md"), d, "Repository_README.md")
    open(os.path.join(d, "GitHub_Repository.url"), "w").write("[InternetShortcut]\nURL=https://github.com/lkj060510-web/ThermoFlow-EDU-2.0\n")
    open(os.path.join(d, "git_log.txt"), "w", encoding="utf-8").write(subprocess.check_output(["git", "-C", ROOT, "log", "--graph", "--date=short", "--pretty=%h %ad %s"], text=True))
    # 12 영상
    d = D("12_Demo_Video"); cp(R("video", "ThermoFlow2_Demo.mp4"), d); cp(R("video", "ThermoFlow2_Demo.srt"), d)
    # 13 발표
    d = D("13_Presentation"); cp(R("presentation", "ThermoFlow2_Presentation.pptx"), d); cp(R("presentation", "ThermoFlow2_Presentation.pdf"), d)
    # 14 매뉴얼
    d = D("14_Laboratory_Manual"); cp(R("docs", "manual", "ThermoFlow2_Laboratory_Manual.pdf"), d)
    # 15 홈페이지: 탭 첫 화면 + 공정 조건 실습실. 3D 실험실은 09 의 HTML 을 그대로 쓴다 (중복 없음)
    d = D("15_Homepage"); cp(R("docs", "process-lab", "index.html"), d, "ThermoFlow2_ProcessLab.html")
    open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(open(R("docs", "index.html"), encoding="utf-8").read()
        .replace('data-src="simulator/"', 'data-src="../09_Executable_Simulator/ThermoFlow2_Simulator.html"').replace('data-src="process-lab/"', 'data-src="ThermoFlow2_ProcessLab.html"'))
    cp(R("docs", "START_HERE", "README.txt"), top)

    # 검사: 캐시·절대 경로·중복
    bad, seen, dup = [], {}, []
    for dp, dn, fn in os.walk(top):
        for x in dn:
            if x in ("__pycache__", ".pytest_cache", "legacy"): bad.append(os.path.join(dp, x))
        for x in fn:
            p = os.path.join(dp, x); rel = os.path.relpath(p, top)
            if x.endswith((".pyc", ".log.tmp")): bad.append(rel)
            if x.endswith((".py", ".md", ".txt", ".json", ".csv", ".bat", ".sh", ".html", ".srt", ".cir", ".kicad_sch", ".net")):
                t = open(p, encoding="utf-8", errors="ignore").read()
                if re.search(r"/home/user|/tmp/|C:\\\\Users|/mnt/", t) and "Execution_Logs" not in rel: bad.append("abs:" + rel)
            h = hashlib.sha256(open(p, "rb").read()).hexdigest()
            if h in seen and "code_snapshot" not in rel and "code" not in rel.split(os.sep) and x != "README.md": dup.append((rel, seen[h]))
            seen.setdefault(h, rel)
    print("문제 파일", len(bad), bad[:15]); print("중복", len(dup), dup[:10])
    z = os.path.join(DST, NAME + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for dp, dn, fn in os.walk(top):
            for x in sorted(fn):
                p = os.path.join(dp, x); zf.write(p, os.path.relpath(p, DST))
    n = sum(len(f) for _, _, f in os.walk(top)); print("파일", n, "ZIP", round(os.path.getsize(z) / 1e6, 1), "MB", z)


if __name__ == "__main__":
    main()
