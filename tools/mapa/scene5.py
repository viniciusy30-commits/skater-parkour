from gen import *
import struct, json
DK=12.0; YS=14.4
XS=21.0; ZF,ZB=-14.5,-34.5
UY=DK+6.0; MY=DK+3.0                             # andar de cima (piscina) e patamar da escada
PX0,PX1,PZ0,PZ1=44.0,72.0,-13.0,13.0; PD=2.5       # piscina grande no andar de cima (fundo de vidro)
SX0,SX1,SZ0_,SZ1_=40.0,77.0,-18.0,18.0            # laje do andar de cima (a sala fica embaixo dela)
DT=.6                                              # espessura da laje
YB=UY-PD                                           # altura do fundo (vidro) da piscina
AMB=np.array((.30,.27,.45))
TY=YS+18.0            # altura do centro das tesouras de iluminação
HEADS=[]              # (pivô, nome do feixe, textura da lente)

# ---------- utilidades ----------
def pivoted(tex,piv,fn):
    """roda fn() e marca como pivô (px,py,pz) os vértices novos do lote tex"""
    verts=B(tex)[0]; n0=len(verts); fn()
    for r in verts[n0:]: r[8:]=[]; r.extend([float(piv[0]),float(piv[1]),float(piv[2])])

def tube(x,z,y0,y1,r=.06,tex='rpipe',seg=10): cylv(x,z,y0,y1,r,tex,seg,s=2)

def sq_beam(p0,p1,th,tex='rtruss'): beam(p0,p1,th,tex)

def truss_h(axis,a0,a1,y,c,w=.8,seg=1.2,th=.05):
    """tesoura de aço 3D (4 banzos + travessas + diagonais). axis 'x': corre em x (c = z); 'z': corre em z (c = x)"""
    n=max(1,int(round(abs(a1-a0)/seg))); h=w/2
    def P(t,dy,dc): return (t,y+dy,c+dc) if axis=='x' else (c+dc,y+dy,t)
    for dy in (-h,h):
        for dc in (-h,h): sq_beam(P(a0,dy,dc),P(a1,dy,dc),th*1.25)
    for i in range(n+1):
        t=a0+(a1-a0)*i/n
        for dc in (-h,h): sq_beam(P(t,-h,dc),P(t,h,dc),th*.7)
        for dy in (-h,h): sq_beam(P(t,dy,-h),P(t,dy,h),th*.7)
    for i in range(n):
        t0=a0+(a1-a0)*i/n; t1=a0+(a1-a0)*(i+1)/n; s=1 if i%2==0 else -1
        for dc in (-h,h): sq_beam(P(t0,-h*s,dc),P(t1,h*s,dc),th*.6)
        for dy in (-h,h): sq_beam(P(t0,dy,-h*s),P(t1,dy,h*s),th*.5)

def truss_col(cx,cz,y0,y1,w=.9,seg=1.5,th=.05):
    n=max(1,int(round((y1-y0)/seg))); h=w/2
    for sx in (-h,h):
        for sz in (-h,h): tube(cx+sx,cz+sz,y0,y1,.075,'rtruss',8)
    for i in range(n+1):
        y=y0+(y1-y0)*i/n
        for (a,b) in (((-h,-h),(h,-h)),((h,-h),(h,h)),((h,h),(-h,h)),((-h,h),(-h,-h))):
            sq_beam((cx+a[0],y,cz+a[1]),(cx+b[0],y,cz+b[1]),th*.7)
    for i in range(n):
        ya=y0+(y1-y0)*i/n; yb=y0+(y1-y0)*(i+1)/n; s=1 if i%2==0 else -1
        for (a,b) in (((-h,-h),(h,-h)),((h,-h),(h,h)),((h,h),(-h,h)),((-h,h),(-h,-h))):
            pa=(cx+a[0],ya if s>0 else yb,cz+a[1]); pb=(cx+b[0],yb if s>0 else ya,cz+b[1])
            sq_beam(pa,pb,th*.6)
    # sapata na base
    box(cx-.6,cx+.6,y0,y0+.18,cz-.6,cz+.6,'rmetal',top='rmetal',s=1.2,sol=False)
    solid(cx-h,cx+h,y0,y1,cz-h,cz+h)

def led_panel(tex,cx,cy,cz,w,h,bezel=.22,th=.3):
    """telão com moldura de aço (só a frente é emissiva)"""
    panel(tex,cx,cy,cz,w,h,'+z',th=th,col_back='rmetal')
    for (x0,x1,y0,y1) in ((cx-w/2-bezel,cx+w/2+bezel,cy+h/2,cy+h/2+bezel),(cx-w/2-bezel,cx+w/2+bezel,cy-h/2-bezel,cy-h/2),
                          (cx-w/2-bezel,cx-w/2,cy-h/2,cy+h/2),(cx+w/2,cx+w/2+bezel,cy-h/2,cy+h/2)):
        box(x0,x1,y0,y1,cz-th/2-.05,cz+th/2+.06,'rmetal',top='rmetal',s=1.5,sol=False)

# ---------- chão do mapa (sem muro) ----------
def base():
    box(-30,84,0,DK,-46,34,'rmetal',top='rdeck',s=4)

def fenceY(xa,za,xb,zb,y):
    L=math.hypot(xb-xa,zb-za); n=max(1,int(round(L/2.4)))
    for i in range(n+1):
        f=i/n; px=xa+(xb-xa)*f; pz=za+(zb-za)*f
        box(px-.07,px+.07,y,y+1.2,pz-.07,pz+.07,'rmetal',sol=False,s=1.5)
        box(px-.1,px+.1,y+1.2,y+1.26,pz-.1,pz+.1,'neon_cyan',sol=False)
    beam((xa,y+1.18,za),(xb,y+1.18,zb),.05,'rpipe'); beam((xa,y+.62,za),(xb,y+.62,zb),.04,'rpipe')
    beam((xa,y+.25,za),(xb,y+.25,zb),.03,'rpipe'); beam((xa,y+1.26,za),(xb,y+1.26,zb),.022,'neon_cyan')

def flight(axis,s0,sg,n,dd,dh,y0,c,w,rails=(True,True)):
    """lance de escada: sobe ao longo de 'axis' (x ou z) no sentido sg; c = centro lateral, w = largura"""
    def XZ(a,lat): return (a,lat) if axis=='x' else (lat,a)
    tops=[]
    for i in range(n):
        a0=s0+sg*dd*i; a1=s0+sg*dd*(i+1); lo,hi=sorted((a0,a1)); top=y0+dh*(i+1); tops.append(top)
        if axis=='x': box(lo,hi,DK,top,c-w/2,c+w/2,'rmetal',top='rstep',s=2,sol=True)
        else: box(c-w/2,c+w/2,DK,top,lo,hi,'rmetal',top='rstep',s=2,sol=True)
        e0=min(a0-.015*sg,a0+.04*sg); e1=max(a0-.015*sg,a0+.04*sg)
        if axis=='x': box(e0,e1,top-.10,top,c-w/2,c+w/2,'neon_cyan',sol=False)
        else: box(c-w/2,c+w/2,top-.10,top,e0,e1,'neon_cyan',sol=False)
    L=n*dd
    def yl(d): return y0+dh*(d/dd)
    for side,on in zip((-1,1),rails):
        if not on: continue
        lat=c+side*(w/2-.07); d0,d1=.15,L-.15
        pa=XZ(s0+sg*d0,lat); pb=XZ(s0+sg*d1,lat)
        A=(pa[0],yl(d0)+1.0,pa[1]); B_=(pb[0],yl(d1)+1.0,pb[1])
        sq_beam(A,B_,.05,'rpipe'); sq_beam((A[0],A[1]-.45,A[2]),(B_[0],B_[1]-.45,B_[2]),.035,'rpipe')
        beam((A[0],A[1]+.07,A[2]),(B_[0],B_[1]+.07,B_[2]),.022,'neon_cyan')
        for d in [d0]+[k*2.0 for k in range(1,int(L//2.0)+1) if k*2.0<d1-.5]+[d1]:
            q=XZ(s0+sg*d,lat); k=min(n-1,int(d/dd)); tube(q[0],q[1],DK,yl(d)+1.0,.04)

def wallx(za,zb,x0,x1,doors=(),wins=()):
    """parede ao longo de x entre z=za..zb; doors/wins = lista de (xa,xb)"""
    cuts=sorted([(a,b,'d') for a,b in doors]+[(a,b,'w') for a,b in wins])
    cur=x0
    def solidseg(a,b): box(a,b,DK,UY-DT,za,zb,'rmetal',top='rmetal',s=3)
    for a,b,k in cuts:
        if a>cur: solidseg(cur,a)
        if k=='d': box(a,b,DK+2.8,UY-DT,za,zb,'rmetal',s=3)
        else:
            box(a,b,DK,DK+1.0,za,zb,'rmetal',top='rdeck',s=3); box(a,b,DK+2.6,UY-DT,za,zb,'rmetal',s=3)
            zc=(za+zb)/2
            neon(a,b,DK+1.0,DK+1.06,zc-.05,zc+.05,'cyan',lt=False); neon(a,b,DK+2.54,DK+2.6,zc-.05,zc+.05,'mag',lt=False)
        cur=b
    if cur<x1: solidseg(cur,x1)

def room():
    """sala embaixo da laje: bar, sofás, colunas, luzes (o teto sob a piscina é o fundo de vidro)"""
    cx=(PX0+PX1)/2
    # paredes (norte e sul com porta no meio e janelas), leste e oeste fechadas
    dr=[(cx-3.0,cx+3.0)]; wn=[(SX0+3.0,cx-6.0),(cx+6.0,SX1-3.0)]
    wallx(SZ1_-.5,SZ1_,SX0,SX1,dr,wn); wallx(SZ0_,SZ0_+.5,SX0,SX1,dr,wn)
    box(SX1-.5,SX1,DK,UY-DT,SZ0_,SZ1_,'rmetal',top='rmetal',s=3)
    box(SX0,SX0+.5,DK,UY-DT,-12.4,12.4,'rmetal',top='rmetal',s=3)
    # aquário suspenso: as faces de baixo da piscina (visíveis de dentro da sala)
    for (a,b,c,d) in ((PX0-.4,PX0-.05,PZ0-.4,PZ1+.4),(PX1+.05,PX1+.4,PZ0-.4,PZ1+.4),(PX0-.05,PX1+.05,PZ0-.4,PZ0-.05),(PX0-.05,PX1+.05,PZ1+.05,PZ1+.4)):
        box(a,b,YB-.35,UY-DT,c,d,'rmetal',top='rmetal',s=2)
    # vigas de aço sob o vidro e fiada de LED na base do aquário
    for xx in [PX0+k*4.0 for k in range(0,8)]:
        box(xx-.12,xx+.12,YB-.35,YB-.30,PZ0-.4,PZ1+.4,'rpipe',sol=False,s=1)
    neon(PX0-.45,PX1+.45,YB-.40,YB-.34,PZ0-.46,PZ0-.38,'cyan',lt=False); neon(PX0-.45,PX1+.45,YB-.40,YB-.34,PZ1+.38,PZ1+.46,'cyan',lt=False)
    neon(PX0-.46,PX0-.38,YB-.40,YB-.34,PZ0-.4,PZ1+.4,'mag',lt=False); neon(PX1+.38,PX1+.46,YB-.40,YB-.34,PZ0-.4,PZ1+.4,'mag',lt=False)
    # colunas
    for xx in (PX0+4.0,cx,PX1-4.0):
        for zz in (-15.3,15.3):
            box(xx-.35,xx+.35,DK,UY-DT,zz-.35,zz+.35,'rmetal',top='rmetal',s=2)
            neon(xx-.37,xx-.33,DK+.3,UY-DT-.3,zz-.2,zz+.2,'cyan',lt=False); neon(xx+.33,xx+.37,DK+.3,UY-DT-.3,zz-.2,zz+.2,'mag',lt=False)
    # bar na parede leste
    box(SX1-3.0,SX1-1.6,DK,DK+1.1,-9.0,9.0,'rmetal',top='rstage',s=2)
    neon(SX1-3.04,SX1-3.0,DK+.3,DK+.4,-9.0,9.0,'cyan',lt=False); neon(SX1-3.04,SX1-3.0,DK+.8,DK+.86,-9.0,9.0,'mag',lt=False)
    box(SX1-.9,SX1-.5,DK+1.2,DK+1.28,-8.5,8.5,'rpipe',sol=False,s=1); box(SX1-.9,SX1-.5,DK+1.9,DK+1.98,-8.5,8.5,'rpipe',sol=False,s=1)
    for i in range(-8,9):
        c='cyan' if i%2==0 else 'mag'
        neon(SX1-.8,SX1-.6,DK+1.28,DK+1.7,i*1.0-.08,i*1.0+.08,c,lt=False); neon(SX1-.8,SX1-.6,DK+1.98,DK+2.4,i*1.0-.08,i*1.0+.08,'mag' if c=='cyan' else 'cyan',lt=False)
    for zz in (-7.5,-4.5,-1.5,1.5,4.5,7.5):
        cylv(SX1-4.0,zz,DK,DK+.75,.22,'rfascia',10,s=1.5); box(SX1-4.25,SX1-3.75,DK+.75,DK+.82,zz-.25,zz+.25,'rstage',sol=False,s=1)
    # sofás junto às paredes norte e sul + mesinhas
    for sgn in (-1,1):
        for (a,b) in ((SX0+2.5,cx-5.0),(cx+5.0,SX1-5.0)):
            zw=sgn*(SZ1_-.5)
            box(a,b,DK,DK+.45,min(zw,zw-sgn*1.2),max(zw,zw-sgn*1.2),'rfascia',top='rstage',s=2)
            box(a,b,DK+.45,DK+1.0,min(zw,zw-sgn*.35),max(zw,zw-sgn*.35),'rfascia',top='rstage',s=2)
            zf0,zf1=sorted((zw-sgn*1.2,zw-sgn*1.27)); neon(a,b,DK+.05,DK+.12,zf0,zf1,'cyan' if sgn<0 else 'mag',lt=False)
            for t in range(int((b-a)//4.0)):
                tx=a+2.0+t*4.0; zt=zw-sgn*2.4
                box(tx-.6,tx+.6,DK,DK+.38,zt-.45,zt+.45,'rmetal',top='rstage',s=1.5)
                neon(tx-.55,tx+.55,DK+.38,DK+.42,zt-.4,zt+.4,'cyan' if t%2==0 else 'mag',lt=False)
    # frisos de luz no chão (aparecem por baixo do vidro) e no teto
    for zz in (-9.0,0.0,9.0): neon(SX0+.8,SX1-3.4,DK+.01,DK+.05,zz-.06,zz+.06,'cyan' if zz==0 else 'mag',lt=False)
    for xx in (PX0+3.0,cx,PX1-3.0): neon(xx-.06,xx+.06,DK+.01,DK+.05,-13.0,13.0,'cyan',lt=False)
    for zz in (-16.0,16.0): neon(SX0+.6,SX1-.6,UY-DT-.08,UY-DT-.02,zz-.08,zz+.08,'cyan',lt=False)
    # luz da piscina caindo na sala (manchas de água) e luzes
    for (x,z,col) in ((cx-8,-5,'c'),(cx+6,5,'c'),(cx,0,'m'),(cx-4,8,'c'),(cx+8,-7,'c'),(cx-9,6,'m'),(cx+10,2,'c')):
        name='+pool_'+col; y=DK+.07; r=3.0
        def mk(name=name,x=x,y=y,z=z,r=r):
            verts,idx=B(name); bs=len(verts)
            for (dx,dz,u,v) in ((-r,-r,0,0),(r,-r,1,0),(r,r,1,1),(-r,r,0,1)): verts.append([x+dx,y,z+dz,0,1,0,u,v])
            idx+=[bs,bs+1,bs+2,bs,bs+2,bs+3]
        pivoted(name,(x,y,z),mk)
    for (x,z,c,I) in ((cx-8,-6,CY,1.6),(cx+8,6,CY,1.6),(cx,0,CY,1.8),(cx-8,8,CY,1.2),(cx+8,-8,CY,1.2),(SX1-5,0,MG,1.6),(SX0+4,-12,PU,1.2),(SX0+4,12,PU,1.2)):
        light(x,YB-.7,z,c,I,14)

def upper():
    """andar de cima: laje oca (a sala fica embaixo) + patamar + escada central que se divide em duas"""
    for (a,b,c,d) in ((SX0,PX0,SZ0_,SZ1_),(PX1,SX1,SZ0_,SZ1_),(PX0,PX1,PZ1,SZ1_),(PX0,PX1,SZ0_,PZ0)):
        box(a,b,UY-DT,UY,c,d,'rmetal',top='rdeck',s=4)
    box(34,SX0,DK,UY,12.4,SZ1_,'rmetal',top='rdeck',s=4); box(34,SX0,DK,UY,SZ0_,-12.4,'rmetal',top='rdeck',s=4)
    # fundo de vidro: só colisão (o desenho é do jogo: moldura de aço, vidro transparente)
    solid(PX0,PX1,YB-.3,YB,PZ0,PZ1)
    BLK.append(dict(k=7,x=(PX0+PX1)/2,z=(PZ0+PZ1)/2,w=PX1-PX0,d=PZ1-PZ0,h=PD,y0=UY,c=-16751361,t=0,s=0,r=0))
    box(34,SX0,DK,MY,-6,6,'rmetal',top='rdeck',s=4)
    neon(34-.05,34+.02,MY-.12,MY-.02,-6,6,'cyan',lt=False)
    flight('x',26.0,1,10,.8,.3,DK,0.0,6.0,(True,True))
    flight('z',6.0,1,8,.8,.375,MY,37.0,6.0,(True,False))
    flight('z',-6.0,-1,8,.8,.375,MY,37.0,6.0,(True,False))
    fenceY(34.1,-6,34.1,-3,MY); fenceY(34.1,3,34.1,6,MY)
    for (a,b,c,d) in ((34.1,12.4,34.1,SZ1_-.1),(34.1,SZ1_-.1,SX1-.1,SZ1_-.1),(SX1-.1,SZ1_-.1,SX1-.1,SZ0_+.1),(SX1-.1,SZ0_+.1,34.1,SZ0_+.1),(34.1,SZ0_+.1,34.1,-12.4),(SX0+.1,-12.4,SX0+.1,12.4)):
        fenceY(a,b,c,d,UY)
    neon(SX0,SX1,UY-.30,UY-.20,SZ1_,SZ1_+.06,'cyan',lt=False); neon(SX0,SX1,UY-.30,UY-.20,SZ0_-.06,SZ0_,'cyan',lt=False)
    neon(SX1,SX1+.06,UY-.30,UY-.20,SZ0_,SZ1_,'cyan',lt=False); neon(SX1,SX1+.06,DK+.30,DK+.40,SZ0_,SZ1_,'mag',lt=False)
    neon(SX0-.06,SX0,UY-.30,UY-.20,-12.4,12.4,'mag',lt=False)
    room()

def dance():
    x0,x1,z0,z1=-12.0,12.0,-11.0,11.0; fh=.38
    box(x0,x1,DK,DK+.3,z0,z1,'rmetal',top='led_floor',ft={'+y':'led_floor'},fit=('+y',),sub=3)
    # moldura de aço em volta (chanfro) com friso neon
    for (a,b,c,d) in ((x0-.55,x1+.55,z0-.55,z0),(x0-.55,x1+.55,z1,z1+.55),(x0-.55,x0,z0,z1),(x1,x1+.55,z0,z1)):
        box(a,b,DK,DK+fh,c,d,'rmetal',top='rmetal',s=1.5)
    neon(x0-.5,x1+.5,DK+fh,DK+fh+.04,z0-.5,z0-.4,'cyan'); neon(x0-.5,x1+.5,DK+fh,DK+fh+.04,z1+.4,z1+.5,'cyan')
    neon(x0-.5,x0-.4,DK+fh,DK+fh+.04,z0-.4,z1+.4,'cyan',lt=False); neon(x1+.4,x1+.5,DK+fh,DK+fh+.04,z0-.4,z1+.4,'cyan',lt=False)
    neon(x0-.12,x1+.12,DK+.3,DK+.36,z0-.12,z0-.04,'mag',lt=False); neon(x0-.12,x1+.12,DK+.3,DK+.36,z1+.04,z1+.12,'mag',lt=False)
    neon(x0-.12,x0-.04,DK+.3,DK+.36,z0-.04,z1+.04,'mag',lt=False); neon(x1+.04,x1+.12,DK+.3,DK+.36,z0-.04,z1+.04,'mag',lt=False)
    light(0,DK+5,0,MG,1.8,20); light(-8,DK+3,5,CY,1.3,12); light(8,DK+3,-5,PU,1.3,12); light(-8,DK+3,-6,PU,1.0,10); light(8,DK+3,6,CY,1.0,10)

# ---------- escadas laterais (uma de cada lado, centradas no comprimento do palco) + cercas de ferro ----------
ZC=(ZF+ZB)/2; SZ0,SZ1=ZC-2.2,ZC+2.2       # vão da escada em z (ZC = -24,5)
def stairs_side(s):
    n=6; dh=(YS-DK)/n; dx=5.04/n; z0,z1=SZ0,SZ1
    for i in range(n):
        a=XS+5.04-dx*(i+1); b=XS+5.04-dx*i
        lo,hi=sorted((s*a,s*b)); top=DK+dh*(i+1)
        box(lo,hi,DK,top,z0,z1,'rmetal',top='rstep',s=2,sol=True)
        xl,xh=sorted((s*(b-.04),s*(b+.015)))
        box(xl,xh,top-.10,top,z0,z1,'neon_cyan',sol=False)
    def yl(d): return DK+dh+dh*d/dx
    xr=s*(XS-.2)
    for zz in (z0+.07,z1-.07):
        d0,d1=.12,5.04-.30
        pa=(s*(XS+5.04-d0),yl(d0)+1.0,zz); pb=(s*(XS+5.04-d1),yl(d1)+1.0,zz)
        sq_beam(pa,pb,.05,'rpipe'); sq_beam((pa[0],pa[1]-.45,zz),(pb[0],pb[1]-.45,zz),.035,'rpipe')
        beam((pa[0],pa[1]+.07,zz),(pb[0],pb[1]+.07,zz),.022,'neon_cyan')
        for d in (d0,2.0,3.8,d1):
            px=s*(XS+5.04-d); k=min(n-1,int(d/dx)); tube(px,zz,DK+dh*(k+1),yl(d)+1.0,.04)
        # a barra da escada sobe até a borda do palco e encontra a cerca de ferro
        sq_beam(pb,(xr,YS+1.05,zz),.05,'rpipe'); sq_beam((pb[0],pb[1]-.45,zz),(xr,YS+.6,zz),.035,'rpipe')
        tube(xr,zz,YS,YS+1.05,.05)
def side_rails():
    """cerca de ferro nas laterais do palco: liga os pilares às escadas; a frente do palco fica livre"""
    for s in (-1,1):
        x=s*(XS-.2); pil=s*(XS-.9)+s*.45
        segs=((ZF-.3,SZ1+.07),(SZ0-.07,ZB+.4))      # dois trechos, com o vão da escada no meio
        for za,zb in segs:
            for h in (1.05,.55,.15):
                beam((x,YS+h,za),(x,YS+h,zb),.05 if h>1 else .035,'rpipe')
            beam((x,YS+1.12,za),(x,YS+1.12,zb),.022,'neon_cyan')
            n=max(1,int(abs(zb-za)/2.2))
            for i in range(n+1):
                z=za+(zb-za)*i/n; tube(x,z,YS,YS+1.05,.04)
        for pz in (-15.8,-33.6):
            for h in (1.05,.55): sq_beam((x,YS+h,pz),(pil,YS+h,pz),.04,'rpipe')

# ---------- palco ----------
def stage_body():
    box(-XS,XS,DK,YS,ZB,ZF,'rfascia',top='rstage',s=4)
    # frisos de LED na fachada e na quina
    neon(-XS,XS,YS-.20,YS-.10,ZF,ZF+.06,'cyan'); neon(-XS,XS,DK+.28,DK+.38,ZF,ZF+.06,'mag')
    neon(-XS,XS,YS-.02,YS+.05,ZF,ZF+.18,'cyan',lt=False)
    for x in range(-18,19,6): box(x-.08,x+.08,DK+.4,YS-.25,ZF,ZF+.05,'rmetal',sol=False)
    for s in (-1,1):
        neon(s*XS-(.06 if s>0 else 0),s*XS+(0 if s>0 else .06),YS-.20,YS-.10,ZF,ZB,'cyan',lt=False)
    # fundo: parede escura + telão principal
    box(-XS+.6,XS-.6,YS,YS+16.0,ZB,ZB+.5,'rfascia',top='rmetal',s=4)
    led_panel('screen_rmain',0,YS+7.4,ZB+.72,28.0,10.5)
    neon(-XS+.6,XS-.6,YS+.05,YS+.2,ZB+.5,ZB+.58,'cyan',lt=False)
    # caixas de som: poucos gabinetes grandes (alto-falantes de 1 m), vistos de longe como painéis claros
    for s in (-1,1):
        for (xa,xb,y0,y1) in ((14.4,19.2,YS,YS+4.8),(16.8,19.2,YS+4.8,YS+9.6),(16.8,19.2,YS+9.6,YS+12.0)):
            a,b=sorted((s*xa,s*xb)); box(a,b,y0,y1,ZB+.5,ZB+4.1,'rspk',top='rmetal',s=2.4,sv=2.4,sol=True)
            neon(a,b,y1,y1+.08,ZB+3.9,ZB+4.15,'cyan' if s>0 else 'mag',lt=False)
            neon(a,b,y0+.02,y0+.1,ZB+3.95,ZB+4.15,'mag' if s>0 else 'cyan',lt=False)
    # cabine do DJ
    z0,z1=-31.4,-26.8
    box(-5.4,5.4,YS,YS+.8,z0,z1,'rfascia',top='rstage',s=4,sol=True)
    neon(-5.4,5.4,YS+.35,YS+.45,z1,z1+.06,'mag'); neon(-5.4,5.4,YS+.78,YS+.85,z1-.06,z1+.02,'cyan',lt=False)
    box(-2.3,2.3,YS+.8,YS+2.0,-30.7,-29.3,'rmetal',top='rmetal',s=2,ft={'+z':'screen_rdj'},fit=('+z',),sol=True)
    for s in (-1,1):
        a,b=sorted((s*2.3,s*4.2)); box(a,b,YS+.8,YS+1.6,-30.7,-29.3,'rmetal',top='rmetal',s=1.5,sol=True)
        cylv(s*3.2,-30.0,YS+1.6,YS+1.66,.55,'rpipe',22); cylv(s*3.2,-30.0,YS+1.66,YS+1.68,.12,'neon_cyan',10)
    box(-.9,.9,YS+2.0,YS+2.12,-30.6,-29.4,'rmetal',sol=False)
    # estrutura de aço: 4 pilares de treliça 3D + tesouras no alto
    for sx in (-1,1):
        for z in (-15.8,-33.6): truss_col(sx*(XS-.9),z,YS,TY+.45)
    xe=XS-.9
    truss_h('x',-xe,xe,TY,-15.8); truss_h('x',-xe,xe,TY,-33.6)
    truss_h('x',-xe,xe,TY,-22.2,w=.7); truss_h('x',-xe,xe,TY,-28.0,w=.7)
    for sx in (-1,1): truss_h('z',-33.6,-15.8,TY,sx*xe)
    # telões laterais iguais, pendurados por barras de aço (sem pilar passando pelo telão)
    for s,nm in ((-1,'screen_rlbb'),(1,'screen_rrbb')):
        cx=s*17.0; w,h=4.0,9.0; yt=TY-.8; yc=yt-h/2-.25
        led_panel(nm,cx,yc,-16.4,w,h)
        for dx in (-w/2-.1,w/2+.1):
            tube(cx+dx,-16.4,yt+.05,TY-.4,.05,'rpipe',8)
            sq_beam((cx+dx,TY-.4,-16.4),(cx+dx*.75,TY-.4,-18.6),.035,'rpipe')
        box(cx-w/2-.3,cx+w/2+.3,yt+.05,yt+.25,-16.55,-16.25,'rmetal',sol=False,s=1.5)

def head(x,z,y,tx,tz,col):
    """moving head pendurado na tesoura + feixe que acompanha o movimento"""
    pv=V((x,y,z)); tgt=V((tx,DK+.35,tz)); d=tgt-pv; L=np.linalg.norm(d); d/=L
    nm={'c':'cyan','m':'mag','v':'cyan'}[col]
    # grampo + garfo (fixos)
    box(x-.18,x+.18,TY-.55,TY-.38,z-.14,z+.14,'rmetal',sol=False,s=1.0)
    box(x-.05,x+.05,y,TY-.55,z-.05,z+.05,'rmetal',sol=False,s=1.0)
    for sx in (-.36,.36): box(x+sx-.035,x+sx+.035,y-.45,y+.12,z-.10,z+.10,'rmetal',sol=False,s=1.0)
    box(x-.37,x+.37,y+.10,y+.20,z-.10,z+.10,'rmetal',sol=False,s=1.0)
    # cabeça (gira em torno do pivô) e lente
    pivoted('mhead',pv,lambda: beam(pv-d*.40,pv+d*.34,.25,'mhead'))
    pivoted('mhlens_'+col,pv,lambda: beam(pv+d*.34,pv+d*.43,.20,'mhlens_'+col))
    # feixe (2 planos cruzados) com pivô = lente
    name='+beam_'+col; p0=pv+d*.43; p1=tgt
    dd=p1-p0; LL=np.linalg.norm(dd); dd/=LL
    e1=np.cross(dd,(0,0,1)); 
    if np.linalg.norm(e1)<1e-3: e1=np.cross(dd,(1,0,0))
    e1/=np.linalg.norm(e1); e2=np.cross(dd,e1); e2/=np.linalg.norm(e2)
    def mk():
        verts,idx=B(name)
        for e in (e1,e2):
            bs=len(verts)
            for (p,w,v) in ((p0,.10,0),(p1,1.15,1)):
                verts.append([*(p-e*w),0,1,0,0,v]); verts.append([*(p+e*w),0,1,0,1,v])
            idx+=[bs,bs+1,bs+2,bs+1,bs+3,bs+2]
    pivoted(name,pv,mk)
    GLOW['mhlens_'+col]=1.0
    light(x,y-1.5,z+(2 if z<-20 else 3),{'c':CY,'m':MG,'v':PU}[col],.5,7)

def rig():
    cols=('c','m','v')
    k=0
    for x in (-13.0,-8.5,-3.5,3.5,8.5,13.0):             # frente
        head(x,-15.8,TY-1.65,-x*.45,-2.0+ (x%3)*2.0,cols[k%3]); k+=1
    for x in (-12.0,-6.0,0.0,6.0,12.0):                   # meio
        head(x,-22.2,TY-1.65,-x*.35,3.0,cols[(k+1)%3]); k+=1
    for x in (-15.0,-9.0,-3.0,3.0,9.0,15.0):              # fundo
        head(x,-28.0,TY-1.65,x*.4,-1.0,cols[(k+2)%3]); k+=1
    light(0,YS+8,-24,MG,2.2,24); light(-12,YS+8,-24,CY,1.7,18); light(12,YS+8,-24,PU,1.7,18); light(0,YS+4,-18,(.8,.6,1.),1.0,16)

# ---------- cerca (única coisa ao redor da pista) ----------
def fence(xa,za,xb,zb):
    L=math.hypot(xb-xa,zb-za); n=max(1,int(round(L/2.4)))
    for i in range(n+1):
        f=i/n; px=xa+(xb-xa)*f; pz=za+(zb-za)*f
        box(px-.07,px+.07,DK,DK+1.2,pz-.07,pz+.07,'rmetal',sol=False,s=1.5)
        box(px-.1,px+.1,DK+1.2,DK+1.26,pz-.1,pz+.1,'neon_cyan',sol=False)
    beam((xa,DK+1.18,za),(xb,DK+1.18,zb),.05,'rpipe'); beam((xa,DK+.62,za),(xb,DK+.62,zb),.04,'rpipe')
    beam((xa,DK+.25,za),(xb,DK+.25,zb),.03,'rpipe')
    beam((xa,DK+1.26,za),(xb,DK+1.26,zb),.022,'neon_cyan')
def surround():
    for s in (-1,1):
        fence(s*14.6,-13.2,s*14.6,-2.0); fence(s*14.6,2.0,s*14.6,14.6)
    fence(-14.6,14.6,-2.0,14.6); fence(2.0,14.6,14.6,14.6)

def pools():
    """manchas de luz coloridas que passeiam pela pista (movidas no shader a partir do centro guardado em K)"""
    spots=[(-4,-2,'c'),(4,2,'m'),(0,0,'v'),(-3,3,'m'),(3,-3,'c'),(0,-4,'v')]
    for x,z,col in spots:
        name='+pool_'+col; r=3.0; y=DK+.34
        def mk():
            verts,idx=B(name); bs=len(verts)
            for (dx,dz,u,v) in ((-r,-r,0,0),(r,-r,1,0),(r,r,1,1),(-r,r,0,1)):
                verts.append([x+dx,y,z+dz,0,1,0,u,v])
            idx+=[bs,bs+1,bs+2,bs,bs+2,bs+3]
        pivoted(name,(x,y,z),mk)

def pool_deco():
    yb=YB; e=.6
    neon(PX0-e,PX1+e,UY,UY+.04,PZ0-e,PZ0-e+.08,'cyan',lt=False); neon(PX0-e,PX1+e,UY,UY+.04,PZ1+e-.08,PZ1+e,'cyan',lt=False)
    neon(PX0-e,PX0-e+.08,UY,UY+.04,PZ0-e,PZ1+e,'cyan',lt=False); neon(PX1+e-.08,PX1+e,UY,UY+.04,PZ0-e,PZ1+e,'cyan',lt=False)
    for k,(a,b,c,d) in enumerate(((PX0,PX0+.06,PZ0,PZ1),(PX1-.06,PX1,PZ0,PZ1))):
        neon(a,b,yb+.5,yb+.62,c,d,'cyan' if k==0 else 'mag',lt=False); neon(a,b,yb+1.5,yb+1.58,c,d,'mag' if k==0 else 'cyan',lt=False)
    neon(PX0,PX1,yb+.5,yb+.62,PZ0,PZ0+.06,'cyan',lt=False); neon(PX0,PX1,yb+.5,yb+.62,PZ1-.06,PZ1,'cyan',lt=False)
    neon(PX0,PX1,yb+1.5,yb+1.58,PZ0,PZ0+.06,'mag',lt=False); neon(PX0,PX1,yb+1.5,yb+1.58,PZ1-.06,PZ1,'mag',lt=False)
    def ladder(x,z,sg):
        for dz in (-.24,.24):
            tube(x,z+dz,yb+.1,UY+.95,.035); tube(x-sg*.35,z+dz,UY+.45,UY+.95,.035)
            sq_beam((x,UY+.95,z+dz),(x-sg*.35,UY+.95,z+dz),.04,'rpipe')
        for k in range(6): beam((x,yb+.45+k*.4,z-.24),(x,yb+.45+k*.4,z+.24),.022,'rpipe')
    for z in (-8.0,0.0,8.0): ladder(PX0+.12,z,1)
    for z in (-8.0,0.0,8.0): ladder(PX1-.12,z,-1)
    for zc in (-6.0,6.0):
        for xs in [PX0+7.0+k*1.2 for k in range(0,11)]:
            pts=[(zc+1.9*math.cos(math.pi*i/10),yb+.05+1.45*math.sin(math.pi*i/10)) for i in range(11)]
            for i in range(10): sq_beam((xs,pts[i][1],pts[i][0]),(xs,pts[i+1][1],pts[i+1][0]),.07,'rpipe')
        for i in (0,3,5,7,10): beam((PX0+7.0,pts[i][1],pts[i][0]),(PX0+19.0,pts[i][1],pts[i][0]),.045,'rpipe')
        neon(PX0+6.9,PX0+19.1,yb+.04,yb+.08,zc-1.98,zc-1.86,'cyan',lt=False); neon(PX0+6.9,PX0+19.1,yb+.04,yb+.08,zc+1.86,zc+1.98,'cyan',lt=False)
    for zz in (-15.6,15.6):
        for xx in [PX0+2.5+k*4.6 for k in range(6)]:
            box(xx-.38,xx+.38,UY,UY+.35,zz-.95,zz+.95,'rfascia',top='rstage',s=2,sol=False)
            sg=1 if zz<0 else -1
            sq_beam((xx,UY+.35,zz+sg*.1),(xx,UY+.95,zz+sg*.95),.12,'rfascia')
            neon(xx-.38,xx+.38,UY+.35,UY+.40,zz-sg*.95-.02,zz-sg*.95+.02,'cyan' if xx<58 else 'mag',lt=False)
    for (xx,zz) in ((PX0-1.7,PZ0-2.0),(PX0-1.7,PZ1+2.0),(PX1+1.7,PZ0-2.0),(PX1+1.7,PZ1+2.0),(PX1+1.7,0.0),((PX0+PX1)/2,PZ0-2.0),((PX0+PX1)/2,PZ1+2.0)):
        tube(xx,zz,UY,UY+2.6,.07); box(xx-.28,xx+.28,UY+2.6,UY+2.78,zz-.28,zz+.28,'neon_cyan',sol=False)
        light(xx,UY+2.4,zz,CY,.9,9)
    cx=(PX0+PX1)/2
    light(cx,UY+2.5,0,CY,2.0,26); light(cx-8,UY+2.5,-6,CY,1.4,14); light(cx+8,UY+2.5,6,CY,1.4,14); light(cx-8,UY+2.5,6,MG,1.0,12); light(cx+8,UY+2.5,-6,MG,1.0,12)
    light(37,MY+2.5,0,MG,1.4,12); light(30,DK+3,0,CY,1.2,10)

def build():
    for k in list(BAT): del BAT[k]
    GLOW.clear(); BLK.clear(); LIGHTS.clear(); NEONLIGHT_BUDGET[0]=0
    base(); dance(); stage_body(); pools(); upper(); pool_deco(); stairs_side(-1); stairs_side(1); side_rails(); rig(); surround()
    light(0,40,0,(.5,.5,.8),.22,70)
    GLOW['rstage']=.75; GLOW['rfascia']=.8

def export(dm,js,spawn=(0,DK+.3,0)):
    L=np.array([[l[0],l[1],l[2],*l[3],l[4],l[5]] for l in LIGHTS])
    names=sorted(BAT,key=lambda n:n.startswith('+'))
    out=bytearray(b'DMSH'+struct.pack('<i',2)+struct.pack('<i',len(names))); tot=0
    for n in names:
        verts,idx=BAT[n]; a=np.array(verts,np.float32)
        if a.shape[1]==11: piv=a[:,8:11].copy(); a=a[:,:8]
        else: piv=None
        P=a[:,0:3]; N=a[:,3:6]
        if piv is not None: K=piv
        elif n.startswith('+') or n=='led_floor': K=np.ones((len(a),3),np.float32)
        else:
            K=np.broadcast_to(AMB*(.85+.25*np.clip(N[:,1:2],0,1)),(len(a),3)).copy()
            d=L[None,:,0:3]-P[:,None,:]; dist=np.linalg.norm(d,axis=2)+1e-3
            ndl=np.clip(np.einsum('vlk,vk->vl',d/dist[:,:,None],N),0,1)*.7+.3
            att=L[None,:,6]/(1+(dist/L[None,:,7])**2)*np.clip(1.6-dist/(L[None,:,7]*2.2),0,1)
            K+=np.einsum('vl,vlc->vc',att*ndl,np.broadcast_to(L[None,:,3:6],(len(a),len(L),3)))
            if n.startswith(('neon','bb','screen','holo','sign')): K[:]=1.0
            K=np.clip(K,0,1.7).astype(np.float32)
        arr=np.concatenate([a,K],axis=1).astype('<f4'); nb=n.encode()
        out+=struct.pack('<H',len(nb))+nb+struct.pack('<f',GLOW[n])+struct.pack('<ii',len(a),len(idx))
        out+=arr.tobytes()+np.array(idx,'<i4').tobytes(); tot+=len(a)
    open(dm,'wb').write(out)
    lvl=dict(name='NEON ROOFTOP DISTRICT',floor=1,border=False,sizeW=170.0,sizeD=120.0,wallColor=-16751361,mesh='g/disco.dmsh',
             blocks=BLK,cps=[],spawn=dict(x=spawn[0],z=spawn[2],y=spawn[1],yaw=3.14159),goalR=3.0,waves=[])
    json.dump(lvl,open(js,'w'),separators=(',',':'))
    return tot,len(BLK),len(out)
