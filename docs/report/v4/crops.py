"""제작 도면 PDF(drawings/)를 300 dpi 로 래스터화한 뒤 보고서에 필요한 뷰만 잘라 낸다 (치수 판독용 확대)."""
import os, subprocess
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
IMG = os.path.join(HERE, "img"); TMP = "/tmp/dw"; os.makedirs(TMP, exist_ok=True)
def rast(pdf, name, dpi=300):
    out = os.path.join(TMP, name)
    if not os.path.exists(out + "-1.png"): subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-f", "1", "-l", "1", pdf, out], check=True)
    return Image.open(out + "-1.png").convert("RGB")
def crop(im, box): W, H = im.size; return im.crop((int(box[0] * W), int(box[1] * H), int(box[2] * W), int(box[3] * H)))
def hcat(ims, gap=40, h=None):
    h = h or max(i.height for i in ims); ims = [i.resize((int(i.width * h / i.height), h)) for i in ims]
    S = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) - 1), h), "white"); x = 0
    for i in ims: S.paste(i, (x, 0)); x += i.width + gap
    return S
D = lambda n: os.path.join(ROOT, "drawings", n)
d00 = rast(D("TF2-D00_general_assembly.pdf"), "D00")
hcat([crop(d00, (0.07, 0.02, 0.40, 0.47)), crop(d00, (0.52, 0.02, 0.89, 0.47)), crop(d00, (0.12, 0.47, 0.35, 0.89))]).save(os.path.join(IMG, "w_d00_views.png"))
crop(d00, (0.69, 0.48, 0.985, 0.83)).save(os.path.join(IMG, "w_d00_table.png"))
sub = rast(D("TF2-P_substrate.pdf"), "SUB")
hcat([crop(sub, (0.10, 0.02, 0.42, 0.47)), crop(sub, (0.80, 0.02, 0.97, 0.30))]).save(os.path.join(IMG, "w_substrate.png"))
crop(sub, (0.52, 0.52, 0.98, 0.665)).save(os.path.join(IMG, "w_substrate_tol.png"))
d01 = rast(D("TF2-D01_cell_module.pdf"), "D01")
hcat([crop(d01, (0.05, 0.10, 0.45, 0.36)), crop(d01, (0.60, 0.02, 0.90, 0.47))]).save(os.path.join(IMG, "w_d01.png"))
crop(d01, (0.68, 0.55, 0.99, 0.78)).save(os.path.join(IMG, "w_d01_table.png"))
d02 = rast(D("TF2-D02_supply_unit.pdf"), "D02")
hcat([crop(d02, (0.08, 0.0, 0.50, 0.30)), crop(d02, (0.04, 0.50, 0.53, 0.92))], h=1100).save(os.path.join(IMG, "w_d02.png"))
d03 = rast(D("TF2-D03_control_box.pdf"), "D03")
hcat([crop(d03, (0.12, 0.0, 0.42, 0.48)), crop(d03, (0.62, 0.43, 0.995, 0.73))], h=1300).save(os.path.join(IMG, "w_d03.png"))
opt = rast(D("TF2-C-OPT_optimized_cell.pdf"), "OPT")
crop(opt, (0.02, 0.0, 0.99, 0.95)).save(os.path.join(IMG, "w_copt.png"))
e01 = rast(D("TF2-E01_wiring_diagram.pdf"), "E01", 250)
W0, H0 = e01.size; d = ImageDraw.Draw(e01)
f = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf", 44)
d.rectangle((int(0.545 * W0), int(0.128 * H0), int(0.75 * W0), int(0.178 * H0)), fill="white")
d.text((int(0.6475 * W0), int(0.153 * H0)), "제어보드 (최종 개선 제어회로)", fill="black", font=f, anchor="mm")
w = crop(e01, (0.06, 0.08, 0.995, 0.84))
w.save(os.path.join(IMG, "w_e01.png"))
print("ok")
