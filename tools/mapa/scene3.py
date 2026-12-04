from gen import *
DK=12.0; YS=14.3
ZF,ZB=-14.5,-23.0
XS=16.0

def base():
    box(-30,30,0,DK,-28,22,'rmetal',top='rdeck',s=6)
    H=1.2
    for (x0,x1,z0,z1) in ((-30,30,-28,-27.5),(-30,30,21.5,22),(-30,-29.5,-28,22),(29.5,30,-28,22)):
        box(x0,x1,DK,DK+H,z0,z1,'rmetal',top='rmetal',s=3)
    neon(-30,30,DK+H,DK+H+.06,-28,-27.5,'cyan',lt=False); neon(-30,30,DK+H,DK+H+.06,21.5,22,'cyan',lt=False)
    neon(-30,-29.5,DK+H,DK+H+.06,-28,22,'cyan',lt=False); neon(29.5,30,DK+H,DK+H+.06,-28,22,'cyan',lt=False)
    # faixa neon embutida no chão em volta da zona da pista
    t=.05
    neon(-17.4,17.4,DK,DK+.04,-12.7,-12.7+t,'cyan',lt=False); neon(-17.4,17.4,DK,DK+.04,16.7,16.7+t,'cyan',lt=False)
    neon(-17.4,-17.4+t,DK,DK+.04,-12.7,16.75,'cyan',lt=False); neon(17.4,17.4+t,DK,DK+.04,-12.7,16.75,'cyan',lt=False)

def dance():
    x0,x1,z0,z1=-11.5,11.5,-10.5,10.5
    box(x0,x1,DK,DK+.3,z0,z1,'rmetal',top='led_floor',s=3,ft={'+y':'led_floor'},fit=('+y',),sub=3)
    neon(x0-.12,x1+.12,DK+.18,DK+.3,z0-.12,z0,'cyan'); neon(x0-.12,x1+.12,DK+.18,DK+.3,z1,z1+.12,'cyan')
    neon(x0-.12,x0,DK+.18,DK+.3,z0,z1,'mag'); neon(x1,x1+.12,DK+.18,DK+.3,z0,z1,'mag')
    light(0,DK+5,0,MG,1.8,18); light(-7,DK+3,5,CY,1.2,11); light(7,DK+3,-5,PU,1.2,11)

def face_quad(tex,face,x,y0,y1,z0,z1):
    h=y1-y0
    if face=='+x': quad(tex,(x,y0,z1),(0,0,-(z1-z0)),(0,h,0),(1,0,0),fit=True,sub=3)
    if face=='-x': quad(tex,(x,y0,z0),(0,0,(z1-z0)),(0,h,0),(-1,0,0),fit=True,sub=3)
def face_quad_z(tex,face,z,y0,y1,x0,x1):
    h=y1-y0
    if face=='+z': quad(tex,(x0,y0,z),(x1-x0,0,0),(0,h,0),(0,0,1),fit=True,sub=3)
    if face=='-z': quad(tex,(x1,y0,z),(-(x1-x0),0,0),(0,h,0),(0,0,-1),fit=True,sub=3)

def board_x(x,zc,tex,w=3.0):
    y0,y1=DK+.55,DK+1.85; z0,z1=zc-w/2,zc+w/2
    box(x-.1,x+.1,y0,y1,z0,z1,'rmetal',sol=False,skip=('+x','-x'))
    face_quad(tex,'+x',x+.1,y0,y1,z0,z1); face_quad(tex,'-x',x-.1,y0,y1,z0,z1)
    for zz in (z0+.25,z1-.25): box(x-.07,x+.07,DK,y0,zz-.07,zz+.07,'rmetal',sol=False)
def board_z(z,xc,tex,w=3.0):
    y0,y1=DK+.55,DK+1.85; x0,x1=xc-w/2,xc+w/2
    box(x0,x1,y0,y1,z-.1,z+.1,'rmetal',sol=False,skip=('+z','-z'))
    face_quad_z(tex,'+z',z+.1,y0,y1,x0,x1); face_quad_z(tex,'-z',z-.1,y0,y1,x0,x1)
    for xx in (x0+.25,x1-.25): box(xx-.07,xx+.07,DK,y0,z-.07,z+.07,'rmetal',sol=False)

def fence(xa,za,xb,zb):
    L=math.hypot(xb-xa,zb-za); n=max(1,int(round(L/2.4)))
    for i in range(n+1):
        f=i/n; px=xa+(xb-xa)*f; pz=za+(zb-za)*f
        box(px-.06,px+.06,DK,DK+1.15,pz-.06,pz+.06,'rmetal',sol=False,s=1.5)
    beam((xa,DK+1.15,za),(xb,DK+1.15,zb),.05,'rmetal'); beam((xa,DK+.6,za),(xb,DK+.6,zb),.035,'rmetal')
    beam((xa,DK+1.24,za),(xb,DK+1.24,zb),.025,'neon_cyan')

def surround():
    tx=['bb_a','bb_b','bb_c']
    for i,z in enumerate((-6.0,0.0,6.0)):
        board_x(-13.0,z,tx[i]); board_x(13.0,z,tx[(i+1)%3])
        board_z(13.0,z,tx[(i+2)%3]) if False else None
    for i,x in enumerate((-6.0,0.0,6.0)): board_z(13.0,x,['bb_d','bb_a','bb_b'][i])
    # cerca com entradas (4 m) no meio de cada lado
    for s in (-1,1):
        fence(s*14.6,-12.0,s*14.6,-2.0); fence(s*14.6,2.0,s*14.6,14.6)
    fence(-14.6,14.6,-2.0,14.6); fence(2.0,14.6,14.6,14.6)

def steps(zc0,zc1,xa,xb,n=6):
    dx=(xb-xa)/n; dh=(YS-DK)/n
    for i in range(n):
        xl=min(xa+dx*i,xa+dx*(i+1)); xh=max(xa+dx*i,xa+dx*(i+1)); top=DK+dh*(i+1)
        box(xl,xh,DK,top,zc0,zc1,'rmetal',top='rstep',s=2,sol=True)
        rx=xa+dx*i
        box(rx-.03,rx+.03,top-.12,top,zc0,zc1,'neon_cyan',sol=False)
        for (a,b) in ((zc0-.3,zc0),(zc1,zc1+.3)):
            box(xl,xh,DK,top+.9,a,b,'rmetal',top='rmetal',s=2,sol=True)

def stage():
    box(-XS,XS,DK,YS,ZB,ZF,'rmetal',top='rstage',s=4,ft={'+z':'sign_rfront','+y':'rstage'},fit=('+z',),sv=4)
    neon(-XS,XS,YS-.02,YS+.06,ZF,ZF+.1,'cyan')
    steps(-21.0,-17.0,-XS-4.8,-XS); steps(-21.0,-17.0,XS+4.8,XS)
    # parede do fundo e cabeçalho de treliça
    box(-15.0,15.0,YS,25.7,ZB,-22.3,'rmetal',s=3)
    box(-16.0,16.0,25.7,28.7,-23.0,-21.6,'rtruss',s=1.5,sol=False)
    panel('screen_rhdrL',-8.9,27.2,-21.55,11.4,1.6,'+z',th=.1,col_back='rmetal')
    panel('screen_rhdrR',8.9,27.2,-21.55,11.4,1.6,'+z',th=.1,col_back='rmetal')
    panel('screen_rtop',0,31.3,-22.5,14,5,'+z',th=.3,col_back='rmetal')
    panel('screen_rcrown',0,21.0,-22.2,12,5,'+z',th=.2,col_back='rmetal')
    # pilares de treliça dos fundos
    for s in (-1,1):
        a,b=sorted((s*16.0,s*16.8)); box(a,b,DK,34.0,-23.0,-22.0,'rtruss',s=1.6,sol=False)
        box(s*16.4-.25,s*16.4+.25,34.0,34.5,-22.7,-22.3,'neon_mag',sol=False)
    # telões laterais (idênticos) com pilares e braços
    for s in (-1,1):
        x0,x1=sorted((s*11.9,s*15.7))
        panel('screen_rlbb' if s<0 else 'screen_rrbb',s*13.8,22.0,-17.5,3.8,9.0,'+z',th=.3,col_back='rmetal')
        a,b=sorted((s*15.9,s*16.7)); box(a,b,DK,27.8,-17.9,-17.1,'rtruss',s=1.6,sol=False)
        xa,xb=sorted((s*11.9,s*16.7))
        box(xa,xb,26.5,27.3,-17.8,-17.2,'rtruss',s=1.6,sol=False); box(xa,xb,17.0,17.5,-17.8,-17.2,'rtruss',s=1.6,sol=False)
    # torres de caixas de som (degraus), mesmas nos dois lados
    for s in (-1,1):
        for (xi,xo,ya,yb) in ((9.1,14.3,YS,YS+3.9),(10.4,14.3,YS+3.9,YS+7.8),(11.7,14.3,YS+7.8,YS+10.4)):
            a,b=sorted((s*xi,s*xo)); box(a,b,ya,yb,-22.1,-18.2,'rspk',top='rmetal',s=1.3,sv=1.3,sol=True)
    # cabine do DJ
    box(-3,3,YS,YS+1.5,-20.6,-19.0,'rmetal',top='rmetal',s=2,ft={'+z':'screen_rdj'},fit=('+z',),sol=True)
    box(-2.6,2.6,YS+1.5,YS+1.65,-20.4,-19.2,'rmetal',sol=False)
    for x in (-1.2,1.2): cylv(x,-19.8,YS+1.65,YS+1.75,.55,'rmetal',20)
    # refletores no chão do palco (simétricos)
    for k,x in enumerate((3.5,7.5,11.5)):
        for s in (-1,1):
            box(s*x-.35,s*x+.35,YS,YS+.5,-16.2,-15.5,'rmetal',sol=False)
            box(s*x-.25,s*x+.25,YS+.5,YS+.56,-16.1,-15.6,'neon_cyan' if (k%2==0)==(s>0) else 'neon_mag',sol=False)
    # varal de luzes + lasers (espelhados)
    for k in range(5):
        for s in (-1,1):
            xx=s*(1.3+2.6*k)
            box(xx-.25,xx+.25,25.05,25.6,-21.9,-21.5,'neon_cyan' if s>0 else 'neon_mag',sol=False)
            name='+beam_c' if s>0 else '+beam_m'
            p0=V((xx,25.05,-21.7)); p1=V((-s*(2.0+2.2*k),DK+.4,-8+3.4*k))
            d=p1-p0; L=np.linalg.norm(d); d/=L
            e1=np.cross(d,(0,0,1)); e1/=np.linalg.norm(e1); e2=np.cross(d,e1); e2/=np.linalg.norm(e2)
            for e in (e1,e2):
                verts,idx=B(name); bs=len(verts)
                for (p,w,v) in ((p0,.10,0),(p1,.30,1)):
                    verts.append([*(p-e*w),0,1,0,0,v]); verts.append([*(p+e*w),0,1,0,1,v])
                idx+=[bs,bs+1,bs+2,bs+1,bs+3,bs+2]
    light(0,YS+8,-19,MG,2.0,18); light(-9,YS+9,-19,CY,1.6,14); light(9,YS+9,-19,PU,1.6,14)

def build():
    for k in list(BAT): del BAT[k]
    GLOW.clear(); BLK.clear(); LIGHTS.clear(); NEONLIGHT_BUDGET[0]=0
    base(); dance(); stage(); surround()
    light(0,40,0,(.5,.5,.8),.22,60)

def export(dm,js,spawn=(0,DK,16.5)):
    import scene
    return scene.export(dm,js,spawn=spawn)
