# placas neon do vestiário / banheiros (512x256, mesmo estilo do sign_bar)
import numpy as np, cv2
from PIL import Image, ImageDraw
import tex4
from tex4 import font
OUT='../../app/src/main/assets/g/'
def sign(name,lines,col,bg=(10,6,22),W=512,H=256):
    im=Image.new('RGB',(W,H),bg)
    glow=Image.new('RGB',(W,H),(0,0,0)); g=ImageDraw.Draw(glow)
    g.rectangle((6,6,W-7,H-7),outline=col,width=6)
    g.rectangle((20,20,W-21,H-21),outline=tuple(int(c*.5) for c in col),width=2)
    n=len(lines)
    for i,(t,sz) in enumerate(lines):
        f=font(sz); tw=g.textlength(t,font=f)
        while tw>W-80: sz-=4; f=font(sz); tw=g.textlength(t,font=f)
        yc=H*(i+1)/(n+1)
        g.text(((W-tw)/2,yc-sz*.62),t,font=f,fill=col)
    a=np.asarray(glow).astype(np.float32)/255
    b=cv2.GaussianBlur(a,(0,0),7)*1.3+cv2.GaussianBlur(a,(0,0),2)*.4
    base=np.asarray(im).astype(np.float32)/255
    o=np.clip(base+a+b,0,1)
    cv2.imwrite(OUT+'t_%s.png'%name,cv2.cvtColor((o*255).astype(np.uint8),cv2.COLOR_RGB2BGR))
CY=(60,230,255); MG=(255,70,220); GR=(110,255,150); YE=(255,215,80)
sign('sign_vest',[('VESTIÁRIO',112),('LOCKERS · DUCHAS',44)],CY)
sign('sign_wc',[('WC',150),('BANHEIROS',48)],MG)
sign('sign_chuv',[('CHUVEIROS',100),('SHOWERS',46)],CY)
sign('sign_wm',[('HE',150),('HOMENS',46)],CY)
sign('sign_wf',[('SHE',150),('MULHERES',46)],MG)
sign('sign_lock',[('LOCKERS',110),('24H',52)],YE)
sign('sign_sauna',[('SAUNA',120),('SPA',50)],(255,140,60))
print('ok')
