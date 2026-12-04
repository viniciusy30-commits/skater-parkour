import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT='out/tex/'
FB='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
def save(name,a):
    a=np.clip(a,0,1); cv2.imwrite(OUT+'t_%s.png'%name,cv2.cvtColor((a*255).astype(np.uint8),cv2.COLOR_RGB2BGR))
def sm(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def pnoise(S,sigma,seed):
    r=np.random.RandomState(seed); n=r.randn(S,S); F=np.fft.fft2(n)
    fy=np.fft.fftfreq(S)[:,None]; fx=np.fft.fftfreq(S)[None,:]
    g=np.exp(-(fx**2+fy**2)*(2*math.pi*sigma)**2/2); a=np.real(np.fft.ifft2(F*g)); a=(a-a.min())/(a.max()-a.min()); return a
def bloom(a,rs=(2,6,16),ws=(.7,.5,.4)):
    o=a.copy()
    for r,w in zip(rs,ws): o+=w*cv2.GaussianBlur(a,(0,0),r)
    return o
def pil(w,h,bg=(0,0,0)): 
    im=Image.new('RGB',(w,h),bg); return im,ImageDraw.Draw(im)
def arr(im): return np.asarray(im).astype(np.float32)/255.
def font(sz): return ImageFont.truetype(FB,sz)

# ---------- chão do deck: concreto escuro e molhado, placas com juntas ----------
def deck():
    S=512; n1=pnoise(S,38,1); n2=pnoise(S,7,2); n3=pnoise(S,1.3,3)
    base=np.array([.20,.19,.31])
    c=base[None,None,:]*(.62+.55*n1[...,None])*(.88+.24*n2[...,None])*(.93+.14*n3[...,None])
    puddle=sm(.60,.80,pnoise(S,30,9))[...,None]*.5
    c=c*(1-puddle*.25)+puddle*np.array([.15,.17,.30])*(.8+.4*n2[...,None])
    for p in (0,256):
        for k in range(-2,3):
            c[(p+k)%S,:,:]*= .45 if abs(k)<2 else .8
            c[:,(p+k)%S,:]*= .45 if abs(k)<2 else .8
        c[(p+2)%S,:,:]+=.05; c[:,(p+2)%S,:]+=.05
    for x in (0,256):
        for y in (0,256):
            cv2.circle(c,(x+14,y+14),5,(.07,.07,.11),-1); cv2.circle(c,(x+14,y+14),3,(.30,.30,.42),-1)
    save('rdeck',c)
# ---------- metal escovado escuro ----------
def metal():
    S=512; r=np.random.RandomState(5); n=cv2.GaussianBlur(r.randn(S,S).astype(np.float32),(0,0),sigmaX=26,sigmaY=.8); n=(n-n.min())/(n.max()-n.min())
    g=pnoise(S,30,6)
    c=np.array([.20,.21,.29])[None,None,:]*(.7+.5*n[...,None])*(.9+.2*g[...,None])
    for p in (0,256):
        for k in range(-1,2): c[(p+k)%S,:,:]*=.5; c[:,(p+k)%S,:]*=.5
        c[(p+2)%S,:,:]+=.06
    for x in (0,256):
        for y in (0,256):
            for dx,dy in ((16,16),(16,-16),(-16,16),(-16,-16)):
                cv2.circle(c,((x+dx)%S,(y+dy)%S),5,(.08,.08,.12),-1); cv2.circle(c,((x+dx)%S,(y+dy)%S),3,(.42,.44,.55),-1)
    save('rmetal',c)
# ---------- caixa de som profissional (1 gabinete por tile) ----------
def spk():
    S=1024; im,d=pil(S,S,(10,10,16))
    d.rounded_rectangle((6,6,S-7,S-7),40,fill=(38,38,50),outline=(72,74,92),width=8)
    d.rounded_rectangle((44,44,S-45,S-45),26,fill=(8,8,12))
    a=arr(im)
    yy,xx=np.mgrid[0:S,0:S]
    # grade perfurada
    hole=((xx%16)<8)&((yy%16)<8)
    inner=(xx>56)&(xx<S-56)&(yy>56)&(yy<S-56)
    a[inner&hole]=np.array([.20,.21,.27])
    a[inner&~hole]=np.array([.04,.04,.06])
    for cy,rr in ((300,210),(724,210)):
        R=np.hypot(xx-512,yy-cy)
        m=R<rr+22
        ring=(R>rr-14)&(R<rr+22)
        a[m]=np.array([.03,.03,.04])
        cone=(R<rr-14)
        sh=.05+.10*(R/rr)**2+.025*np.sin(R/5.)
        a[cone]=np.stack([sh*1.0,sh*1.0,sh*1.25],-1)[cone]
        a[ring]=np.array([.30,.31,.40])*(.7+.3*np.cos((xx-512)/150.))[ring][:,None]
        cap=R<52; a[cap]=np.array([.13,.13,.18]); a[(R<52)&(R>44)]=np.array([.35,.36,.46])
        a[(np.hypot(xx-512+18,yy-cy+18)<12)&cap]=np.array([.5,.5,.6])
    for x in (30,S-30):
        for y in (30,S-30): cv2.circle(a,(x,y),9,(.52,.54,.64),-1); cv2.circle(a,(x,y),4,(.1,.1,.14),-1)
    cv2.circle(a,(S-100,S-100),9,(.1,.9,1.),-1)
    save('rspk',cv2.resize(a,(512,512),interpolation=cv2.INTER_AREA))
# ---------- treliça de aço ----------
def truss():
    S=512; im,d=pil(S,S,(16,18,26))
    def bar(p0,p1,w):
        d.line([p0,p1],fill=(95,104,128),width=w); d.line([p0,p1],fill=(160,172,198),width=max(2,w//3))
    for y in (40,S-40):
        d.rectangle((0,y-20,S,y+20),fill=(88,96,120)); d.rectangle((0,y-20,S,y-12),fill=(170,182,208)); d.rectangle((0,y+12,S,y+20),fill=(50,56,74))
    for (a,b) in (((0,60),(256,S-60)),((256,S-60),(S,60)),((0,S-60),(256,60)),((256,60),(S,S-60))):
        bar(a,b,20)
    for p in ((0,60),(256,60),(S,60),(0,S-60),(256,S-60),(S,S-60)): d.ellipse((p[0]-22,p[1]-22,p[0]+22,p[1]+22),fill=(120,130,156),outline=(190,200,225),width=3)
    save('rtruss',arr(im)*0.9)
# ---------- topo do palco ----------
def stage_top():
    S=512; n=pnoise(S,10,12); c=np.array([.05,.05,.09])[None,None,:]*(.8+.5*n[...,None])
    g=np.zeros((S,S,3),np.float32)
    for p in range(0,S,64):
        w=2 if p%256 else 3; col=(0.,.9,1.) if p%256==0 else (0.,.45,.6)
        cv2.line(g,(p,0),(p,S),col,w); cv2.line(g,(0,p),(S,p),col,w)
    c=c+bloom(g,(2,5),(.5,.3))*.55
    save('rstage',c)
# ---------- degrau ----------
def step():
    S=256; c=np.array([.15,.15,.21])[None,None,:]*np.ones((S,S,1),np.float32)
    for k in range(-S,S,16): cv2.line(c,(k,0),(k+S,S),(.09,.09,.13),3)
    c[:14,:,:]=np.array([.0,.95,1.]); c[14:22,:,:]*=.5
    save('rstep',c)
# ---------- fachada do palco (emissiva) ----------
def front():
    W,H=1024,128; a=np.zeros((H,W,3),np.float32); a[:]=np.array([.05,.05,.09])
    n=pnoise(W,6,4)[:H]; a*= .8+.6*n[...,None]
    for x in range(0,W,256): a[:,x:x+3]=np.array([.02,.02,.04]); a[:,x+3:x+5]=np.array([.18,.18,.28])
    g=np.zeros_like(a); g[8:14]=np.array([0,.95,1.]); g[H-14:H-8]=np.array([1,.1,.75])
    for x in range(64,W,256):
        cv2.line(g,(x,32),(x+90,32),(0,.7,.9),3); cv2.line(g,(x,96),(x+90,96),(.9,.1,.7),3)
    save('sign_rfront',a+bloom(g))
# ---------- telões (arte synthwave desenhada) ----------
def synth(W,H,top,mid,hor,sun,grid,text=None,seed=0):
    yy=np.linspace(0,1,H)[:,None]
    sky=np.where(yy<.6,np.array(top)[None,:]*(1-yy/.6)+np.array(mid)[None,:]*(yy/.6),np.array(mid)[None,:]*(1-(yy-.6)/.4)+np.array(hor)[None,:]*((yy-.6)/.4))
    a=np.repeat(sky[:,None,:],W,1).astype(np.float32)
    r=np.random.RandomState(seed)
    for _ in range(int(W*H/6000)):
        x,y=r.randint(0,W),r.randint(0,int(H*.5)); a[y,x]=np.maximum(a[y,x],.9)
    cx,cy,R=W//2,int(H*.52),int(min(W,H)*.34)
    yyg,xxg=np.mgrid[0:H,0:W]; Rr=np.hypot(xxg-cx,yyg-cy)
    m=(Rr<R)&(yyg<H*.62)
    t=np.clip((yyg-(cy-R))/(2*R),0,1)[...,None]
    scol=np.array(sun[0])*(1-t)+np.array(sun[1])*t
    cut=((yyg-cy)%int(R/5+1))<(np.clip((yyg-cy)/R,0,1)*R/6) 
    cut&=(yyg>cy)
    a[m&~cut]=scol[m&~cut]
    a=a+bloom(a*m[...,None].astype(np.float32)*0.6,(6,18),(.5,.4))
    hz=int(H*.62)
    a[hz:]=np.array(hor)*.25
    g=np.zeros_like(a)
    for i in range(-12,13):
        cv2.line(g,(W//2,hz),(int(W//2+i*W*.18),H),grid,max(1,W//400+1))
    k=1.0; y=hz
    while y<H:
        cv2.line(g,(0,int(y)),(W,int(y)),grid,max(1,W//500+1)); k*=1.28; y+=3*k
    a+=bloom(g,(2,6),(.6,.4))*.9
    # montanhas
    pts=[(0,hz)]; 
    for i in range(0,W+1,max(8,W//40)): pts.append((i,hz-int((.5+.5*math.sin(i*.019+seed))*H*.10+r.rand()*H*.03)))
    pts.append((W,hz)); mm=np.zeros((H,W),np.uint8); cv2.fillPoly(mm,[np.array(pts,np.int32)],1); a[mm>0]=np.array(top)*.35
    if text:
        im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)); d=ImageDraw.Draw(im); f=font(int(H*.17)); tw=d.textlength(text,font=f)
        d.text(((W-tw)/2,H*.06),text,font=f,fill=(255,255,255)); a=arr(im)
        tg=np.zeros_like(a); tg2=Image.new('L',(W,H),0); ImageDraw.Draw(tg2).text(((W-tw)/2,H*.06),text,font=f,fill=255)
        a+=bloom(np.asarray(tg2).astype(np.float32)[...,None]/255*np.array(grid)[None,None,:],(3,9),(.7,.5))
    return a
def vignette(a,s=.35):
    H,W=a.shape[:2]; y,x=np.mgrid[0:H,0:W]; d=np.hypot((x-W/2)/(W/2),(y-H/2)/(H/2)); return a*(1-s*sm(.55,1.2,d))[...,None]
def screens():
    save('screen_rtop',vignette(synth(1120,400,(.05,.0,.18),(.55,.05,.55),(1.,.45,.2),((1,.9,.3),(1,.1,.6)),(1.,.2,.9),'NIGHT CITY',1)))
    # coroa: raios neon + losango + barras de equalizador
    W,H=960,400; a=np.zeros((H,W,3),np.float32); a[:]=np.array([.06,.0,.14])
    g=np.zeros_like(a); cx,cy=W//2,int(H*.62)
    for i in range(-16,17):
        ang=math.radians(i*5.2-90); ex=int(cx+math.cos(ang)*W); ey=int(cy+math.sin(ang)*W)
        cv2.line(g,(cx,cy),(ex,ey),(1.,.15,.8) if i%2 else (.1,.95,1.),2)
    a+=bloom(g,(2,7),(.8,.5))*.85
    d=np.zeros_like(a)
    for k,rr in enumerate((150,105,62)):
        pts=np.array([(cx,cy-rr),(cx+rr*1.3,cy),(cx,cy+rr),(cx-rr*1.3,cy)],np.int32)
        cv2.polylines(d,[pts],True,(1.,.9,.3) if k==1 else (1.,.2,.85),5)
    a+=bloom(d,(3,10),(.9,.6))
    r=np.random.RandomState(4); e=np.zeros_like(a)
    for i in range(48):
        h=int(20+r.rand()*90); x=12+i*19; e[H-h-10:H-10,x:x+12]=np.array([.1,.95,1.]) if i%3 else np.array([1,.2,.85])
    a+=bloom(e,(2,6),(.4,.3))*.9+e*.6
    save('screen_rcrown',vignette(a))
    # telões verticais (iguais em tamanho; esquerda ciano, direita magenta)
    for nm,col,col2 in (('screen_rlbb',(.1,.95,1.),(1.,.2,.85)),('screen_rrbb',(1.,.2,.85),(.1,.95,1.))):
        W,H=480,1080; a=np.zeros((H,W,3),np.float32); yy=np.linspace(0,1,H)[:,None,None]
        a[:]=np.array([.03,.0,.12])*(1-yy)+np.array(col)*.22*yy
        g=np.zeros_like(a); cx=W//2
        cv2.circle(g,(cx,330),150,col,10); cv2.circle(g,(cx,330),95,col2,6); cv2.circle(g,(cx,330),30,(1,1,1),-1)
        for i in range(0,360,30):
            ang=math.radians(i); cv2.line(g,(int(cx+math.cos(ang)*165),int(330+math.sin(ang)*165)),(int(cx+math.cos(ang)*205),int(330+math.sin(ang)*205)),col,5)
        r=np.random.RandomState(8)
        for i in range(14):
            h=int(60+r.rand()*300); x=24+i*32; cv2.rectangle(g,(x,H-60-h),(x+22,H-60),col if i%2 else col2,-1)
        a+=bloom(g,(3,10,24),(.9,.6,.4))
        im=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)); dd=ImageDraw.Draw(im); f=font(110); t='DJ'
        dd.text(((W-dd.textlength(t,font=f))/2,590),t,font=f,fill=(255,255,255)); f2=font(46); t2='LIVE SET'
        dd.text(((W-dd.textlength(t2,font=f2))/2,730),t2,font=f2,fill=tuple(int(c*255) for c in col))
        a=arr(im); m=Image.new('L',(W,H),0); md=ImageDraw.Draw(m); md.text(((W-dd.textlength(t,font=f))/2,590),t,font=f,fill=255)
        a+=bloom(np.asarray(m).astype(np.float32)[...,None]/255*np.array(col)[None,None,:],(4,12),(.8,.5))
        # moldura neon
        fr=np.zeros_like(a); cv2.rectangle(fr,(8,8),(W-9,H-9),col,10); a+=bloom(fr,(3,9),(.8,.5))
        save(nm,vignette(a,.25))
    # faixas do cabeçalho
    for nm,col,col2 in (('screen_rhdrL',(1.,.2,.85),(.1,.95,1.)),('screen_rhdrR',(.1,.95,1.),(1.,.2,.85))):
        W,H=1024,128; a=np.zeros((H,W,3),np.float32); a[:]=np.array([.03,0,.1]); g=np.zeros_like(a)
        for i in range(-10,11): cv2.line(g,(W//2+i*20,H),(W//2+i*95,0),col if i%2 else col2,2)
        cv2.line(g,(0,H//2),(W,H//2),col,3)
        a+=bloom(g,(2,6),(.8,.5)); save(nm,vignette(a,.2))
    # DJ
    W,H=1140,300; a=np.zeros((H,W,3),np.float32); a[:]=np.array([.05,.0,.1])
    im=Image.fromarray((a*255).astype(np.uint8)); dd=ImageDraw.Draw(im); f=font(170); t='DJ ZONE'; dd.text(((W-dd.textlength(t,font=f))/2,40),t,font=f,fill=(255,255,255))
    a=arr(im); m=Image.new('L',(W,H),0); ImageDraw.Draw(m).text(((W-dd.textlength(t,font=f))/2,40),t,font=f,fill=255)
    a+=bloom(np.asarray(m).astype(np.float32)[...,None]/255*np.array([1.,.25,.9])[None,None,:],(4,12,28),(.9,.7,.5))
    fr=np.zeros_like(a); cv2.rectangle(fr,(6,6),(W-7,H-7),(.1,.95,1.),8); a+=bloom(fr,(3,9),(.8,.5)); save('screen_rdj',vignette(a,.2))
# ---------- placas neon ao redor da pista ----------
def boards():
    items=[('bb_a','DANCE',(.1,.95,1.),(1,.2,.85)),('bb_b','NEON',(1.,.2,.85),(.1,.95,1.)),('bb_c','NIGHT',(.6,.3,1.),(.1,.95,1.)),('bb_d','LIVE',(1.,.8,.2),(1,.2,.85))]
    for nm,t,col,col2 in items:
        W,H=768,288; a=np.zeros((H,W,3),np.float32); a[:]=np.array([.03,.02,.07])
        im=Image.fromarray((a*255).astype(np.uint8)); dd=ImageDraw.Draw(im); f=font(170); dd.text(((W-dd.textlength(t,font=f))/2,22),t,font=f,fill=(255,255,255))
        a=arr(im); m=Image.new('L',(W,H),0); ImageDraw.Draw(m).text(((W-dd.textlength(t,font=f))/2,22),t,font=f,fill=255)
        a+=bloom(np.asarray(m).astype(np.float32)[...,None]/255*np.array(col)[None,None,:],(4,12,26),(.9,.7,.5))*1.0
        fr=np.zeros_like(a); cv2.rectangle(fr,(10,10),(W-11,H-11),col2,10); cv2.rectangle(fr,(30,30),(W-31,H-31),col,3); a+=bloom(fr,(3,9),(.8,.5))
        save(nm,a)
# ---------- pista LED contínua: máscaras (R blocos suaves, G blocos ciano, B inlays escuros) ----------
def floor_mask():
    S=512; yy,xx=np.mgrid[0:S,0:S]; q=np.maximum(abs(xx-S/2),abs(yy-S/2))/(S/2)
    r=np.random.RandomState(21)
    R=np.zeros((128,128),np.float32); 
    for _ in range(70):
        x0,y0=r.randint(0,120),r.randint(0,120); w,h=r.randint(4,26),r.randint(4,26); R[y0:y0+h,x0:x0+w]=r.rand()
    R=cv2.resize(R,(S,S),interpolation=cv2.INTER_CUBIC)
    G=np.zeros((S,S),np.float32)
    for _ in range(26):
        w,h=r.randint(16,80),r.randint(10,50); x0,y0=r.randint(0,S-w),r.randint(0,S-h)
        cq=max(abs(x0+w/2-S/2),abs(y0+h/2-S/2))/(S/2)
        if cq>.5 or .30<cq<.40: G[y0:y0+h,x0:x0+w]=1
    Bm=np.zeros((S,S),np.float32)
    Bm[q<.14]=1; Bm[(q>.145)&(q<.165)]=.0
    ring=(q>.46)&(q<.50); 
    for k in range(8):
        a0=k*S//8; 
    Bm[ring&(((xx//64)+(yy//64))%3==0)]=1
    for _ in range(18):
        w,h=r.randint(20,70),r.randint(12,40); x0,y0=r.randint(0,S-w),r.randint(0,S-h)
        if max(abs(x0+w/2-S/2),abs(y0+h/2-S/2))/(S/2)>.55: Bm[y0:y0+h,x0:x0+w]=.9
    G=cv2.GaussianBlur(G,(0,0),2.2); Bm=cv2.GaussianBlur(Bm,(0,0),2.2); R=cv2.GaussianBlur(R,(0,0),3)
    save('led_floor',np.stack([R,G,Bm],-1))
if __name__=='__main__':
    for f in (deck,metal,spk,truss,stage_top,step,front,screens,boards,floor_mask): f(); print(f.__name__)
