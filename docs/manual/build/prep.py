from PIL import Image, ImageDraw, ImageFont
import os
D = __import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__), ".."+"/..")); O='img'
def o(p): return Image.open(os.path.join(D,p)).convert('RGB')
F='/root/.fonts/Pretendard-SemiBold.otf'
import glob
F=(glob.glob(os.path.expanduser('~/.fonts/*Pretendard*SemiBold*'))+glob.glob('/root/.fonts/*Pretendard*SemiBold*'))[0]
def mask(im, box, label):
    d=ImageDraw.Draw(im); d.rectangle(box, fill=(52,64,78), outline=(120,135,150), width=2)
    f=ImageFont.truetype(F, 34); w=d.textlength(label,font=f)
    d.text(((box[0]+box[2]-w)/2,(box[1]+box[3])/2-20),label,font=f,fill=(230,236,242))
    return im
s=1.584
a=o('report/v4/cap/expA.png').crop((0,0,int(1470*s),int(405*s)))
mask(a,(int(259*s),int(236*s),int(639*s),int(340*s)),'실행 후 학생이 직접 확인·기록'); a.save(f'{O}/expA.png')
e=o('report/v4/cap/expE.png').crop((0,0,int(1400*s),int(440*s)))
mask(e,(int(324*s),int(236*s),int(694*s),int(375*s)),'실행 후 학생이 직접 확인·기록'); e.save(f'{O}/expE.png')
o('report/v4/cap/py.png').crop((0,0,int(1000*s),908)).save(f'{O}/py.png')
o('report/v4/cap/rec_custom.png').crop((0,0,int(1700*s),int(310*s))).save(f'{O}/rec_custom.png')
o('report/v4/cap/rec_none.png').crop((0,0,int(1700*s),int(212*s))).save(f'{O}/rec_none.png')
o('report/v4/cap/expD.png').crop((0,0,3168,378)).save(f'{O}/expD.png')
for n in ['estop_log','fan_log','guard_log']: o(f'report/v4/cap/{n}.png').save(f'{O}/{n}.png')

# 조작 영역 확대용 재구성
def stack(parts, gap=10):
    w=max(p.width for p in parts); h=sum(p.height for p in parts)+gap*(len(parts)-1)
    c=Image.new('RGB',(w,h),(15,23,32)); y=0
    for p in parts: c.paste(p,(0,y)); y+=p.height+gap
    return c
A=o('report/v4/cap/expA.png'); mask(A,(int(259*s),int(236*s),int(639*s),int(340*s)),'실행 후 직접 기록')
stack([A.crop((0,0,int(880*s),int(145*s))), A.crop((0,int(200*s),int(880*s),int(400*s)))]).save(f'{O}/expA_z.png')
E=o('report/v4/cap/expE.png'); mask(E,(int(324*s),int(236*s),int(694*s),int(375*s)),'실행 후 직접 기록')
stack([E.crop((0,0,int(880*s),int(145*s))), E.crop((0,int(200*s),int(880*s),int(437*s)))]).save(f'{O}/expE_z.png')
o('report/v4/cap/expD.png').crop((0,0,int(700*s),int(142*s))).save(f'{O}/expD_z.png')
o('report/v4/cap/rec_custom.png').crop((0,int(118*s),int(1460*s),int(275*s))).save(f'{O}/rec_custom_z.png')
o('report/v4/cap/rec_none.png').crop((0,int(118*s),int(1100*s),int(212*s))).save(f'{O}/rec_none_z.png')
