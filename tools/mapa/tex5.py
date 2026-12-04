import numpy as np, cv2, math
from PIL import Image, ImageDraw
import tex4
from tex4 import save, sm, pnoise, bloom, pil, arr, font, synth, vignette
tex4.OUT='out/tex/'

def brushed(S,seed,sx=26,sy=.7):
    r=np.random.RandomState(seed); n=cv2.GaussianBlur(r.randn(S,S).astype(np.float32),(0,0),sigmaX=sx,sigmaY=sy)
    return (n-n.min())/(n.max()-n.min())

def rmetal():   # aço escovado escuro com painéis, bordas chanfradas e parafusos
    S=512; n=brushed(S,5); g=pnoise(S,30,6); f=pnoise(S,2,8)
    c=np.array([.17,.18,.25])[None,None,:]*(.72+.5*n[...,None])*(.9+.2*g[...,None])*(.95+.1*f[...,None])
    for p in (0,256):
        for k,m in ((-3,.78),(-2,.55),(-1,.4),(0,.35),(1,.4),(2,.7)):
            c[(p+k)%S,:,:]*=m; c[:,(p+k)%S,:]*=m
        c[(p+3)%S,:,:]+=.07; c[:,(p+3)%S,:]+=.07
    for x in (0,256):
        for y in (0,256):
            for dx,dy in ((18,18),(18,-18),(-18,18),(-18,-18)):
                cx,cy=(x+dx)%S,(y+dy)%S
                cv2.circle(c,(cx,cy),6,(.05,.05,.08),-1); cv2.circle(c,(cx,cy),4,(.36,.38,.5),-1); cv2.circle(c,(cx-1,cy-1),1,(.7,.72,.85),-1)
    save('rmetal',c)

def rdeck():    # concreto do deck: placas 2x2, juntas, poças e manchas de óleo
    S=1024; n1=pnoise(S,60,1); n2=pnoise(S,12,2); n3=pnoise(S,1.4,3)
    c=np.array([.17,.16,.28])[None,None,:]*(.60+.60*n1[...,None])*(.86+.28*n2[...,None])*(.92+.16*n3[...,None])
    pud=sm(.58,.78,pnoise(S,45,9))[...,None]
    c=c*(1-pud*.30)+pud*np.array([.10,.11,.20])*(.8+.4*n2[...,None])*.6
    # aglomerado de reflexos magenta/ciano nas poças (neon refletindo)
    rf=sm(.5,.9,pnoise(S,70,13))[...,None]*pud
    c+=rf*np.array([.25,.04,.32])*.22+sm(.6,.95,pnoise(S,70,17))[...,None]*pud*np.array([.0,.2,.3])*.2
    for p in (0,512):
        for k,m in ((-4,.8),(-3,.55),(-2,.35),(-1,.3),(0,.3),(1,.35),(2,.55),(3,.85)):
            c[(p+k)%S,:,:]*=m; c[:,(p+k)%S,:]*=m
        c[(p+4)%S,:,:]+=.045; c[:,(p+4)%S,:]+=.045
    # rachaduras
    r=np.random.RandomState(4)
    for _ in range(9):
        x,y=r.randint(0,S),r.randint(0,S)
        for i in range(60):
            nx,ny=x+r.randint(-6,7),y+r.randint(-3,10); cv2.line(c,(x%S,y%S),(nx%S,ny%S),(.04,.04,.07),1); x,y=nx,ny
    for x in (0,512):
        for y in (0,512):
            cv2.circle(c,(x+22,y+22),8,(.05,.05,.09),-1); cv2.circle(c,(x+22,y+22),5,(.30,.30,.44),-1)
    save('rdeck',c)

def rstage():   # palco: placas pretas brilhantes de 2 m; as juntas ciano (canal G) são animadas no shader
    S=1024; n=pnoise(S,14,12); b=brushed(S,9,18,1.2)
    c=np.array([.05,.05,.09])[None,None,:]*(.7+.5*n[...,None])*(.85+.3*b[...,None])
    t=512
    # painéis internos com bisel
    for ox in (0,t):
        for oy in (0,t):
            cv2.rectangle(c,(ox+14,oy+14),(ox+t-15,oy+t-15),(.085,.085,.14),2)
    c=np.clip(c,0,1)
    g=np.zeros((S,S,3),np.float32)
    for p in (0,512):
        for k in range(-3,4):
            w=1-abs(k)/4.; g[(p+k)%S,:,:]=np.array([0,.9,1.])*w; g[:,(p+k)%S,:]=np.maximum(g[:,(p+k)%S,:],np.array([0,.9,1.])*w)
    for p in (256,768):   # linhas finas intermediárias
        g[p%S,:,:]=np.maximum(g[p%S,:,:],np.array([0,.30,.45])); g[:,p%S,:]=np.maximum(g[:,p%S,:],np.array([0,.30,.45]))
    c=c+bloom(g,(2,5),(.45,.3))*.0+g*.9
    save('rstage',c)

def rfascia():  # fachada do palco: painéis escuros, fendas de LED
    S=512; n=pnoise(S,10,3); b=brushed(S,2,20,.8)
    c=np.array([.07,.07,.12])[None,None,:]*(.75+.5*n[...,None])*(.9+.2*b[...,None])
    for x in (0,256):
        c[:,(x-2)%S,:]*=.3; c[:,(x-1)%S,:]*=.4; c[:,x%S,:]*=.3; c[:,(x+2)%S,:]+=.06
    for y in (0,):
        c[(y-1)%S,:,:]*=.3; c[y%S,:,:]*=.3; c[(y+2)%S,:,:]+=.06
    g=np.zeros_like(c)
    for x in range(40,S,256): cv2.line(g,(x,150),(x+176,150),(0,.8,1.),4); cv2.line(g,(x,360),(x+176,360),(1,.15,.8),4)
    c=c+bloom(g,(2,6),(.7,.5))
    save('rfascia',c)

def rpipe():    # tubo de aço escuro com brilho ao longo
    S=256; r=np.random.RandomState(1); n=cv2.GaussianBlur(r.randn(S,S).astype(np.float32),(0,0),sigmaX=.8,sigmaY=22); n=(n-n.min())/(n.max()-n.min())
    c=np.array([.30,.32,.42])[None,None,:]*(.8+.35*n[...,None])
    for x in (0,128): c[:,x%S,:]*=.55
    save('rpipe',c)

def rtruss():   # só o aspecto do aço da treliça (a geometria é feita em 3D)
    S=256; n=brushed(S,7,10,.8)
    c=np.array([.22,.24,.34])[None,None,:]*(.7+.5*n[...,None])
    save('rtruss',c)

def rstep():
    S=512; n=pnoise(S,9,5); b=brushed(S,3,3,22)
    c=np.array([.14,.14,.20])[None,None,:]*(.75+.5*n[...,None])*(.9+.2*b[...,None])
    # faixa antiderrapante + friso ciano na borda
    for y in range(40,S-20,22): c[y:y+8,:,:]*=.7
    save('rstep',c)

def rspk():     # gabinete de line array/PA: grade, 2 alto-falantes, alças e cantoneiras
    S=1024; im,d=pil(S,S,(10,10,16))
    d.rounded_rectangle((4,4,S-5,S-5),36,fill=(34,34,46),outline=(86,88,108),width=10)
    d.rounded_rectangle((40,40,S-41,S-41),24,fill=(7,7,11),outline=(20,20,28),width=4)
    a=arr(im); yy,xx=np.mgrid[0:S,0:S]
    hole=((xx%14)<7)&((yy%14)<7); inner=(xx>52)&(xx<S-52)&(yy>52)&(yy<S-52)
    a[inner&hole]=np.array([.22,.23,.30]); a[inner&~hole]=np.array([.035,.035,.05])
    for cy,rr in ((296,200),(728,200)):
        R=np.hypot(xx-512,yy-cy); m=R<rr+26; ring=(R>rr-14)&(R<rr+26)
        a[m]=np.array([.025,.025,.035]); cone=(R<rr-14)
        sh=.05+.11*(R/rr)**2+.03*np.sin(R/4.5); a[cone]=np.stack([sh,sh,sh*1.28],-1)[cone]
        sp=(R<rr-14)&(R>rr*.55)&(np.sin(np.arctan2(yy-cy,xx-512)*24)>.93); a[sp]*=1.5
        a[ring]=np.array([.34,.35,.45])*(.65+.35*np.cos((xx-512)/140.))[ring][:,None]
        cap=R<54; a[cap]=np.array([.12,.12,.17]); a[(R<54)&(R>45)]=np.array([.38,.39,.50]); a[(np.hypot(xx-512+18,yy-cy+18)<12)&cap]=np.array([.6,.6,.72])
    a=np.clip(a,0,1)
    for x in (34,S-34):
        for y in (34,S-34): cv2.circle(a,(x,y),10,(.58,.60,.70),-1); cv2.circle(a,(x,y),4,(.08,.08,.12),-1)
    cv2.rectangle(a,(S//2-80,S-36),(S//2+80,S-26),(.55,.57,.68),-1)   # alça
    cv2.circle(a,(S-110,S-110),9,(.1,.9,1.),-1)
    save('rspk',cv2.resize(a,(512,512),interpolation=cv2.INTER_AREA))

def mhead():    # cabeça do moving head: carcaça escura com frisos
    S=128; c=np.zeros((S,S,3),np.float32); c[:]=np.array([.10,.10,.14])
    for y in range(8,S,24): c[y:y+3]=np.array([.28,.29,.38])
    c[:,:3]=np.array([.05,.05,.07]); save('mhead',c)
def lens(name,col):
    S=64; yy,xx=np.mgrid[0:S,0:S]; R=np.hypot(xx-S/2,yy-S/2)/(S/2)
    c=np.array(col)[None,None,:]*(1.0-.55*R[...,None])+.35*(R<.3)[...,None]; save(name,np.clip(c,0,1))
def beams():    # feixe: gradiente suave na largura (u) e no comprimento (v: 0 = lente, 1 = fim)
    for nm,col in (('beam_c',(.10,.80,1.)),('beam_m',(1.,.12,.70)),('beam_v',(.55,.25,1.))):
        W,H=64,128; u=np.linspace(0,1,W)[None,:]; v=np.linspace(0,1,H)[:,None]
        prof=np.exp(-((u-.5)/.17)**2)            # miolo brilhante
        along=(1-v)**.5*(.18+.82*sm(0.,.06,v))*1.0
        a=(prof*along)[...,None]*np.array(col)[None,None,:]
        a=np.clip(a,0,1); cv2.imwrite('out/tex/t_%s.png'%nm,cv2.cvtColor((a*255).astype(np.uint8),cv2.COLOR_RGB2BGR))
def led_floor():  # textura mínima (a pista agora é desenhada pelo shader, nítida em qualquer distância)
    S=64; c=np.zeros((S,S,3),np.float32); c[...,0]=.5; save('led_floor',c)
def screens5():
    # telão principal 3:1 (synthwave com sol, grade e equalizador)
    W,H=1536,576
    a=synth(W,H,(.04,0,.16),(.50,.04,.55),(1.,.42,.22),((1,.9,.3),(1,.1,.6)),(1.,.2,.9),None,3)
    e=np.zeros_like(a); r=np.random.RandomState(6)
    for i in range(64):
        h=int(20+r.rand()*120); x=24+i*23; e[H-h-18:H-18,x:x+15]=np.array([.1,.95,1.]) if i%3 else np.array([1,.2,.85])
    a=a+bloom(e,(2,6),(.4,.3))*.9+e*.6
    im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)); dd=ImageDraw.Draw(im); f=font(150); t='NIGHT CITY'
    dd.text(((W-dd.textlength(t,font=f))/2,40),t,font=f,fill=(255,255,255)); a=arr(im)
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).text(((W-dd.textlength(t,font=f))/2,40),t,font=f,fill=255)
    a+=bloom(np.asarray(m).astype(np.float32)[...,None]/255*np.array([1.,.2,.9])[None,None,:],(4,12,26),(.9,.7,.5))
    save('screen_rmain',vignette(a,.3))
if __name__=='__main__':
    for f in (rmetal,rdeck,rstage,rfascia,rpipe,rtruss,rstep,rspk,mhead,beams,led_floor,screens5):
        f(); print(f.__name__)
    lens('mhlens_c',(.2,.9,1.)); lens('mhlens_m',(1.,.3,.9)); lens('mhlens_v',(.65,.35,1.))

# ---------- v6: máscaras de texto dos telões animados (o resto é desenhado pelo shader) ----------
def text_mask(W,H,items):
    out=np.zeros((H,W,3),np.float32)
    for txt,sz,yc,ch in items:
        im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); f=font(sz); tw=d.textlength(txt,font=f)
        d.text(((W-tw)/2,H*yc-sz*.62),txt,font=f,fill=255); out[...,ch]=np.maximum(out[...,ch],np.asarray(im).astype(np.float32)/255)
    return out
def screens6():
    W,H=1536,576
    m=text_mask(W,H,[('NIGHT CITY',170,.17,0)])
    g=cv2.GaussianBlur(m[...,0],(0,0),9)*1.4+cv2.GaussianBlur(m[...,0],(0,0),26)*.8
    m[...,1]=np.clip(g,0,1); save('screen_rmain',m)
    W,H=480,1080
    m=text_mask(W,H,[('DJ',150,.545,0),('LIVE SET',58,.625,1)])
    g=cv2.GaussianBlur(np.maximum(m[...,0],m[...,1]),(0,0),8)*1.5
    m[...,2]=np.clip(g,0,1); save('screen_rlbb',m); save('screen_rrbb',m)
if __name__=='__main__': screens6(); print('screens6')

# ---------- v8: deck liso e escuro, feixes mais largos, manchas de luz no chão ----------
def rdeck():    # laje polida escura: placas de 2 m com chanfro, filete de luz, granulado fino e parafusos
    S=1024
    g=pnoise(S,2.2,5); m=pnoise(S,90,8)
    c=np.array([.10,.11,.19])[None,None,:]*(.78+.30*g[...,None])*(.88+.22*m[...,None])
    yy,xx=np.mgrid[0:S,0:S]
    u=(xx%512).astype(np.float32); v=(yy%512).astype(np.float32)
    e=np.minimum(np.minimum(u,511-u),np.minimum(v,511-v))          # distância à borda da placa (px)
    c*=(.55+.45*sm(2,26,e))[...,None]                               # juntas escuras e chanfro
    rim=np.exp(-((e-10)/2.2)**2)                                     # filete de luz ao redor de cada placa
    cx=np.sin((xx//512)*1.7+(yy//512)*2.3)>0
    col=np.where(cx[...,None],np.array([.05,.55,.85]),np.array([.65,.10,.70]))
    c+=rim[...,None]*col*.55
    c+=(sm(0,200,np.hypot(u-256,v-256))[...,None]*0-0)
    cen=np.exp(-(np.hypot(u-256,v-256)/190)**2)                      # brilho suave no meio da placa
    c+=cen[...,None]*np.array([.05,.06,.12])
    for x in (0,512):
        for y in (0,512):
            for dx,dy in ((26,26),(486,26),(26,486),(486,486)):
                px,py=(x+dx)%S,(y+dy)%S
                cv2.circle(c,(px,py),7,(.02,.02,.04),-1); cv2.circle(c,(px,py),4,(.26,.28,.40),-1)
    save('rdeck',np.clip(c,0,1))
def beams():
    for nm,col in (('beam_c',(.10,.80,1.)),('beam_m',(1.,.12,.70)),('beam_v',(.55,.25,1.))):
        W,H=128,128; u=np.linspace(0,1,W)[None,:]; v=np.linspace(0,1,H)[:,None]
        prof=.75*np.exp(-((u-.5)/.24)**2)+.55*np.exp(-((u-.5)/.07)**2)
        rays=.80+.20*np.sin(u*70+v*3)
        along=(1-v)**.8*(.22+.78*sm(0.,.05,v))
        a=(prof*rays*along)[...,None]*np.array(col)[None,None,:]*1.1
        a=np.clip(a,0,1); cv2.imwrite('out/tex/t_%s.png'%nm,cv2.cvtColor((a*255).astype(np.uint8),cv2.COLOR_RGB2BGR))
def pools():    # mancha de luz no chão (aditiva): miolo claro + anel
    for nm,col in (('pool_c',(.10,.85,1.)),('pool_m',(1.,.15,.75)),('pool_v',(.6,.3,1.))):
        S=128; yy,xx=np.mgrid[0:S,0:S]; R=np.hypot(xx-S/2+.5,yy-S/2+.5)/(S/2)
        a=np.exp(-(R/.45)**2)*.9+np.exp(-((R-.78)/.08)**2)*.55
        a=a*(R<1)*(1-sm(.85,1.,R))
        save(nm,np.clip(a[...,None]*np.array(col)[None,None,:],0,1))
if __name__=='__main__': rdeck(); beams(); pools(); print('v8 tex')
