from gen import *
from cam import bpz
DK=12.0
YS=14.4            # piso do palco
XL,XR=-17.0,18.0   # palco
ZF,ZB=-14.5,-23.0

def rect(z,q):
    """4 cantos em pixel (TL,TR,BR,BL) -> (xc,yc,w,h) no plano z"""
    P=[bpz(px,py,z) for px,py in q]
    x0=(P[0][0]+P[3][0])/2; x1=(P[1][0]+P[2][0])/2
    y1=(P[0][1]+P[1][1])/2; y0=(P[2][1]+P[3][1])/2
    return x0,x1,y0,y1

def base():
    box(-26,28,0,DK,-24,20,'rmetal',top='rdeck',s=6)

def dance():
    x0,x1,z0,z1=-11.5,11.5,-10.4,10.5
    box(x0,x1,DK,DK+.3,z0,z1,'metal',top='screen_rfloor',s=3,ft={'+y':'screen_rfloor'},fit=('+y',),sub=3)
    h=.05
    neon(x0-.2,x1+.2,DK,DK+.34,z0-.2,z0,'cyan'); neon(x0-.2,x1+.2,DK,DK+.34,z1,z1+.2,'cyan')
    neon(x0-.2,x0,DK,DK+.34,z0,z1,'cyan'); neon(x1,x1+.2,DK,DK+.34,z0,z1,'cyan')
    light(0,DK+4,0,MG,2.0,16); light(-6,DK+3,4,CY,1.5,10); light(6,DK+3,-4,PU,1.5,10)

def pnl(tex,z,x0,x1,y0,y1,th=.25):
    panel(tex,(x0+x1)/2,(y0+y1)/2,z,x1-x0,y1-y0,'+z',th=th)

def stage():
    # plataforma (sólida, caminhável)
    box(XL,XR,DK,YS,ZB,ZF,'rmetal',top='stage',s=4,ft={'+z':'rfront','+y':'stage'},fit=('+z',),sv=4)
    neon(XL,XR,YS-.1,YS+.05,ZF,ZF+.12,'cyan')
    # parede do fundo (até o cabeçalho) – tudo em camadas de z, sem peças se atravessando
    box(-15.2,16.0,YS,25.6,ZB,-22.1,'rmetal',s=3)
    # cabeçalho de treliça com leds
    box(-15.0,15.2,25.6,28.7,-23.0,-21.6,'truss',s=2.6,ft={'+z':'screen_rhdr'},fit=('+z',),sol=False)
    # tela de cima (apoiada no cabeçalho) e tela coroa (na frente da parede)
    pnl('screen_rtop',-22.6,-5.4,6.7,28.8,33.6,th=.3)
    pnl('screen_rcrown',-21.95,-3.0,6.0,19.8,23.7,th=.2)
    # telões verticais laterais, cada um com sua treliça ATRÁS
    pnl('screen_rlbb',-17.0,-17.6,-11.5,17.6,27.4,th=.25)
    pnl('screen_rrbb',-17.0,14.3,16.6,16.6,26.4,th=.25)
    box(-17.9,-17.3,DK,28.4,-17.9,-17.3,'truss',s=2,sol=False)
    box(-17.6,-11.5,27.4,28.3,-17.9,-17.3,'truss',s=2,sol=False)
    box(16.7,17.3,DK,27.6,-17.9,-17.3,'truss',s=2,sol=False)
    box(14.3,17.3,26.4,27.3,-17.9,-17.3,'truss',s=2,sol=False)
    # pilhas de caixas (sólidas)
    tl=bpz(765,144,-17.7)[1]; tr=bpz(938,180,-17.7)[1]
    tl=min(tl,25.0); tr=min(tr,25.0)
    box(-13.0,-9.6,YS,tl,-21.2,-17.7,'rspk',s=3,sol=True)
    box(-13.3,-8.6,YS,YS+5.2,-20.6,-17.7,'rspk',s=3,sol=True)
    box(11.2,14.1,YS,tr,-20.5,-17.7,'rspk',s=3,sol=True)
    box(9.3,14.1,YS,YS+5.4,-19.6,-17.7,'rspk',s=3,sol=True)
    # caixas no chão, junto à frente do palco
    box(-7.9,-5.3,DK,DK+4.2,-14.45,-12.2,'rspk',s=2.5,sol=True)
    # cabine do DJ
    box(-4.0,1.7,YS,YS+1.6,-19.6,-18.4,'rmetal',top='rmetal',s=2,ft={'+z':'sign_dj'},fit=('+z',),sol=True)
    light(-1,YS+8,-19,MG,2.2,18); light(-9,YS+10,-20,CY,1.8,14); light(9,YS+10,-20,PU,1.8,14)
    # refletores pretos no chão do palco
    for (x,z) in ((-9.5,-16.0),(-6.0,-16.2),(-0.5,-16.0),(4.0,-16.0),(8.0,-16.2)):
        box(x-.6,x+.6,YS,YS+.7,z-.4,z+.4,'rmetal',sol=False)
    # escadas nas pontas do palco
    stairs(-22.0,-19.0,XL-4.0,XL,DK,YS,axis='x',rail=False)
    stairs(-22.0,-19.0,XR+4.0,XR,DK,YS,axis='x',rail=False)
    # varal de luzes sob o cabeçalho (acima da tela coroa)
    for i in range(12):
        xx=-13+i*2.6
        box(xx-.25,xx+.25,24.4,25.0,-21.8,-21.4,'neon_cyan' if i%2 else 'neon_mag',sol=False)
    # lasers
    for i in range(9):
        sx=-9+i*2.6; tx=-14+((i*5)%8)*1.7; tz=-7+((i*3)%6)*2.4
        name='+beam_c' if i%2==0 else '+beam_m'
        p0=V((sx,24.4,-21.4)); p1=V((tx,DK+.5,tz))
        d=p1-p0; L=np.linalg.norm(d); d/=L
        e1=np.cross(d,(0,0,1)); e1/=np.linalg.norm(e1); e2=np.cross(d,e1); e2/=np.linalg.norm(e2)
        for e in (e1,e2):
            verts,idx=B(name); bs=len(verts)
            for (p,w,v) in ((p0,.10,0),(p1,.30,1)):
                verts.append([*(p-e*w),0,1,0,0,v]); verts.append([*(p+e*w),0,1,0,1,v])
            idx+=[bs,bs+1,bs+2,bs+1,bs+3,bs+2]

def surround():
    tx=['bb2','bb1','bb2','bb1']
    for i,z in enumerate((-7.2,-2.6,2.0,6.6)):
        panel(tx[i],-12.9,DK+1.1,z,2.8,1.2,'+x',th=.2)
        box(-13.0,-12.8,DK,DK+.5,z-1.2,z-1.0,'rmetal',sol=False); box(-13.0,-12.8,DK,DK+.5,z+1.0,z+1.2,'rmetal',sol=False)
        panel(tx[(i+1)%4],12.9,DK+1.1,z,2.8,1.2,'+x',th=.2)
        box(12.8,13.0,DK,DK+.5,z-1.2,z-1.0,'rmetal',sol=False); box(12.8,13.0,DK,DK+.5,z+1.0,z+1.2,'rmetal',sol=False)
    for i,x in enumerate((-7.0,0.0,7.0)):
        panel(tx[i],x,DK+1.1,12.3,2.8,1.2,'+z',th=.2)
        box(x-1.2,x-1.0,DK,DK+.5,12.2,12.4,'rmetal',sol=False); box(x+1.0,x+1.2,DK,DK+.5,12.2,12.4,'rmetal',sol=False)
    rail_line(13.6,-10.5,13.6,11.8,DK,1.0)
    rail_line(-12.5,12.9,13.6,12.9,DK,1.0)

def build():
    for k in list(BAT): del BAT[k]
    GLOW.clear(); BLK.clear(); LIGHTS.clear()
    base(); dance(); stage(); surround()
    light(0,40,0,(.5,.5,.8),.25,60)

def export(dm,js,spawn=(0,DK+.3,6.0)):
    import scene
    scene.BAT=BAT
    return scene.export(dm,js,spawn=spawn)
