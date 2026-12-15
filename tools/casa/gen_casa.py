#!/usr/bin/env python3
"""Gera app/src/main/assets/g/casa.bin: a casa flutuante. Uso: python3 tools/casa/gen_casa.py
Vértice = x y z  nx ny nz  r g b  brilho. Camadas na ordem de CAMADAS."""
import os, math, random, struct
import numpy as np
R = random.Random(7); PI = math.pi

class M:
    def __init__(s): s.v = []
    def vert(s, p, c, e, n=(0,1,0)):
        s.v.append((*p, *n, (c>>16&255)/255, (c>>8&255)/255, (c&255)/255, e))
    def tri(s, a, b, c_, col, e=0):
        n = np.cross(np.subtract(b,a), np.subtract(c_,a)); n = n/max(1e-9, np.linalg.norm(n))
        for p in (a,b,c_): s.vert(p, col, e, tuple(n))
    def quad(s, a,b,c,d, col, e=0): s.tri(a,b,c,col,e); s.tri(a,c,d,col,e)
    def caixa(s, x,y,z, sx,sy,sz, c, e=0, ang=0):
        co, si = math.cos(ang), math.sin(ang)
        def P(i,j,k):
            lx, lz = i*sx/2, k*sz/2
            return (x+lx*co-lz*si, y+j*sy/2, z+lx*si+lz*co)
        for f in (((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)), ((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)),
                  ((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)), ((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)),
                  ((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)), ((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1))):
            s.quad(*[P(*q) for q in f], c, e)
    def torno(s, x,y,z, perfil, c, e=0, seg=16, sx=1, sz=1, jit=0):
        J = [1+R.uniform(-jit,jit) for _ in range(seg)]
        def P(r,h,i): 
            t = i*2*PI/seg; q = J[i%seg]
            return (x+r*q*math.cos(t)*sx, y+h, z-r*q*math.sin(t)*sz)
        for (r0,h0),(r1,h1) in zip(perfil, perfil[1:]):
            for i in range(seg):
                a,b,cc,d = P(r0,h0,i), P(r0,h0,i+1), P(r1,h1,i+1), P(r1,h1,i)
                if r0 > 0: s.tri(a,b,cc,c,e)
                if r1 > 0: s.tri(a,cc,d,c,e)
    def bola(s, x,y,z, r, c, e=0, seg=10, stk=6, sy=1):
        s.torno(x,y,z, [(max(0,r*math.cos((i/stk-.5)*PI)) if 0<i<stk else 0, r*sy*math.sin((i/stk-.5)*PI)) for i in range(stk+1)], c, e, seg)
    def leque(s, p, u, w, r, cc, cb, seg=20):
        for i in range(seg):
            t, v = i*2*PI/seg, (i+1)*2*PI/seg
            s.vert(p, cc, 1)
            for a in (t,v): s.vert(tuple(p[k]+(u[k]*math.cos(a)+w[k]*math.sin(a))*r for k in range(3)), cb, 1)

def mul(c,f): return (min(255,int((c>>16&255)*f))<<16)|(min(255,int((c>>8&255)*f))<<8)|min(255,int((c&255)*f))

ceu, cbri, cometa, mundo, par, bri = M(), M(), M(), M(), M(), M()
andar2, movel2, telhado, vidro = M(), M(), M(), M()

# ================= CÉU (coordenadas relativas à câmera) =================
def direcao():
    z = R.uniform(-1,1); t = R.uniform(0,2*PI); r = math.sqrt(1-z*z)
    return np.array((r*math.cos(t), z, r*math.sin(t)))
def base(d):
    u = np.cross(d,(0,1,0)); u = u/(np.linalg.norm(u) or 1); return u, np.cross(u,d)
def estrela(m, d, dist, r, c):
    u,w = base(d); p = d*dist
    m.quad(tuple(p+u*r), tuple(p+w*r), tuple(p-u*r), tuple(p-w*r), c, 1)
for i in range(1300):
    estrela(ceu, direcao(), 70, R.choice([.07,.09,.11,.15]), R.choice([0xffffff,0xbfd4ff,0xffe2b0,0x9aa0d0,0xd0c8ff]))
for i in range(36):  # estrelas grandes com halo
    d = direcao(); u,w = base(d); c = R.choice([0xffffff,0xbfd4ff,0xffd9a0])
    estrela(ceu, d, 69, .28, c)
    cbri.leque(tuple(d*68.5), u, w, 1.3, mul(c,.30), 0, 12)
def nuvem(d, r, c, dist=72):
    d = np.array(d,float); d /= np.linalg.norm(d); u,w = base(d)
    cbri.leque(tuple(d*dist), u, w, r, c, 0, 24)
for centro, cores in (((-.3,.05,-1), (0x3a1a66,0x1b2a6e,0x551650)), ((.9,-.45,-.3), (0x0e3a55,0x2a1a60)), ((-.8,-.6,.4),(0x4a1548,0x14285a)), ((.2,-1,.1),(0x221655,0x0c2c48))):
    for i in range(12):
        d = np.array(centro) + direcao()*.45
        nuvem(d, R.uniform(9,22), mul(R.choice(cores), R.uniform(.35,.65)), 72+i*.1)
# galáxia espiral
gd = np.array((.55,.12,-.8)); gd /= np.linalg.norm(gd); gu, gw = base(gd)
gw = gw*.5 + gd*.2
for k,(rr,cc) in enumerate(((11,0x2a1d55),(6,0x5a3d80),(2.8,0xc090a0),(1.2,0xfff0d0))): cbri.leque(tuple(gd*(66-k*.1)), gu, gw, rr, cc, 0, 32)
for braco in range(3):
    for i in range(170):
        t = i/170; a = braco*2*PI/3 + t*5.2 + R.gauss(0,.16); r = 1+t*11+R.gauss(0,.35)
        p = gd*64 + gu*math.cos(a)*r + gw*math.sin(a)*r
        estrela(ceu, p/np.linalg.norm(p), np.linalg.norm(p), .06+.07*(1-t), R.choice([0xffe6f0,0xc8b0ff,0x90c0ff]) if t>.2 else 0xfff4d8)
# planeta com anéis
def esfera(m, centro, r, cores, luz=(.6,.5,.62), seg=40, stk=26):
    luz = np.array(luz)/np.linalg.norm(luz)
    def P(i,j):
        a=(j/stk-.5)*PI; t=i*2*PI/seg
        return np.array((math.cos(a)*math.cos(t), math.sin(a), -math.cos(a)*math.sin(t)))
    for j in range(stk):
        for i in range(seg):
            q=[P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1)]
            c = cores[int((j+.8*math.sin(i*2*PI/seg*2))*len(cores)*2/stk) % len(cores)]
            for tri in ((0,1,2),(0,2,3)):
                for k in tri:
                    f = .14+.95*max(0,float(q[k]@luz))
                    m.vert(tuple(np.array(centro)+q[k]*r), mul(c,f), 1)
pc = np.array((-27.,5.,-50.))
esfera(ceu, pc, 8.5, [0xe8b878,0xc98a5a,0xf0d0a0,0xa86a58,0xdca070])
eixo_u = np.array((1,.28,0.)); eixo_u/=np.linalg.norm(eixo_u); eixo_w = np.array((0,.34,1.)); eixo_w-=eixo_u*(eixo_w@eixo_u); eixo_w/=np.linalg.norm(eixo_w)
for r0,r1,c in ((11,12.4,0xb89878),(12.7,14.6,0xe8d0b0),(15,15.8,0x8a7090)):
    for i in range(90):
        t,v=i*2*PI/90,(i+1)*2*PI/90
        P=lambda r,a: tuple(pc+(eixo_u*math.cos(a)+eixo_w*math.sin(a))*r)
        ceu.quad(P(r0,t),P(r1,t),P(r1,v),P(r0,v), mul(c, .65+.35*max(0,math.cos(t-2.4))), 1)
cbri.leque(tuple(pc*1.06), *base(pc/np.linalg.norm(pc)), 14, 0x3a2038, 0, 36)
esfera(ceu, (-13.,12.,-48.), 1.6, [0xc8c8d8,0x9a9ab0,0xb8b8c8], seg=18, stk=12)
esfera(ceu, (48.,-14.,22.), 4.5, [0x3a90c0,0x60c0c0,0x2a60a0], luz=(-.6,.5,-.3), seg=28, stk=18)
# cometa (cabeça em 0, cauda para -x e um pouco para cima); o jogo move e repete
d = np.array((1,-.28,0.)); d/=np.linalg.norm(d); lado = np.array((-d[1],d[0],0))
for comp,larg,c in ((11,.55,0x3858b0),(6,.28,0x80c0ff),(2.2,.13,0xffffff)):
    tail = tuple(-d*comp)
    for s in (1,-1):
        cometa.vert((0,0,0),c,1); cometa.vert(tuple(lado*larg*s),mul(c,.4),1); cometa.vert(tail,0,1)
cometa.leque((0,0,0),(1,0,0),(0,1,0),1.1,0x90b8ff,0,16)

# ================= ILHAS (sempre maiores que tudo o que está em cima) =================
SUP=(-5.6,-1.0,14.1,15.0); JAR=(16.5,-1.6,6.7,12.5); EXP=4.5
TOPO=-.02
COLX=[]   # colisões extras (árvores, lagos, bancos): x0,x1,z0,z1,andar
def col_ext(x,z,r,rz=None): COLX.append((x-r,x+r,z-(rz or r),z+(rz or r),0))
def medida(I,x,z): return abs((x-I[0])/I[2])**EXP+abs((z-I[1])/I[3])**EXP
def borda(I,t,k=1.0):
    cx,cz,a,b=I; c,s=math.cos(t),math.sin(t)
    q=k*(1+.012*math.sin(t*9+a)+.008*math.sin(t*17))
    return (cx+a*q*math.copysign(abs(c)**(2/EXP),c), cz+b*q*math.copysign(abs(s)**(2/EXP),s))
def beirada(I,n):
    """pontos igualmente espaçados pela borda"""
    pts=[borda(I,i*2*PI/720) for i in range(721)]
    ac=[0]
    for p,q in zip(pts,pts[1:]): ac.append(ac[-1]+math.dist(p,q))
    return [float(np.interp(ac[-1]*i/n,ac,np.arange(721)*2*PI/720)) for i in range(n)]
def viga(m,a,b,w,h,c,e=0):
    a=np.array(a,float); b=np.array(b,float); d=b-a; d/=np.linalg.norm(d)
    l=np.cross(d,(0,1,0)); l=l/(np.linalg.norm(l) or 1); u=np.cross(l,d)
    q=lambda p,i,j: tuple(p+l*i*w/2+u*j*h/2)
    for (i0,j0),(i1,j1) in (((-1,-1),(1,-1)),((1,-1),(1,1)),((1,1),(-1,1)),((-1,1),(-1,-1))):
        m.quad(q(a,i0,j0),q(a,i1,j1),q(b,i1,j1),q(b,i0,j0),c,e)
    for p in (a,b): m.quad(q(p,-1,-1),q(p,1,-1),q(p,1,1),q(p,-1,1),c,e)
def ilha(I,topo,fundo,seg=88):
    cx,cz=I[0],I[1]
    T=[i*2*PI/seg for i in range(seg)]
    def P(i,k,y):
        x,z=borda(I,T[i%seg],k); return (x,y,z)
    for i in range(seg):
        mundo.tri((cx,topo,cz),P(i+1,1,topo),P(i,1,topo),0x55a456)
    # aneis: (escala, profundidade, cor da faixa, irregularidade)
    an=[(1.0,0,None,0),(1.025,-.16,0x6cc062,0),(.99,-.34,0x3f8844,0),(.97,-.9,0x8a5a40,.02),(.93,-1.6,0x74483a,.03),
        (.84,-fundo*.3,0x604050,.05),(.66,-fundo*.48,0x523a52,.07),(.5,-fundo*.62,0x443250,.08),(.3,-fundo*.8,0x362a48,.09),(.04,-fundo,0x2a2040,.02)]
    ant=None
    for k,y,cor,jit in an:
        anel=[P(i,k*(1+R.uniform(-jit,jit)),topo+y+R.uniform(-jit,jit)*4) for i in range(seg)]
        if ant:
            for i in range(seg):
                j=(i+1)%seg; f=R.uniform(.86,1.1)
                mundo.tri(anel[i],anel[j],ant[j],mul(cor,f)); mundo.tri(anel[i],ant[j],ant[i],mul(cor,f*.93))
        ant=anel
    # franja de grama, pedras encravadas, cipós e raízes
    for t in beirada(I,150):
        x,z=borda(I,t,1.02); x2,z2=borda(I,t+.035,1.02); h=R.uniform(.25,.7)
        mundo.tri((x,topo-.12,z),(x2,topo-.12,z2),((x+x2)/2,topo-h,(z+z2)/2),R.choice([0x4c9a4a,0x5cae54,0x3f8844]))
    for t in beirada(I,46):
        k=R.uniform(.9,.97); x,z=borda(I,t,k); y=topo-R.uniform(.8,fundo*.3)
        r=R.uniform(.25,.7); mundo.bola(x,y,z,r,R.choice([0x9a7a6a,0x7a5c58,0x8a6858]),0,7,4,.75)
    for t in beirada(I,30):
        x,z=borda(I,t+R.uniform(-.05,.05),1.035); h=R.uniform(.8,3.0); y=topo-.2
        for i in range(int(h/.22)):
            yy=y-i*.22; dx=math.sin(i*.8+t*7)*.06
            mundo.caixa(x+dx,yy-.11,z,.035,.24,.035,0x3f6a34)
            mundo.bola(x+dx+R.uniform(-.09,.09),yy-.1,z+R.uniform(-.09,.09),.075,R.choice([0x58a850,0x3f8a44,0x78c060]),0,5,3,.5)
        if R.random()<.35: mundo.bola(x,y-h,z,.09,R.choice([0xff9ac0,0xb090ff]),.4,6,4)
    for i in range(18):
        a=R.uniform(0,2*PI); k=R.uniform(.15,.6); px,pz=cx+math.cos(a)*I[2]*k, cz+math.sin(a)*I[3]*k
        y=topo-fundo*(.95-k*.75); h=R.uniform(1,2.6)
        mundo.torno(px,y,pz,[(0,-h),(R.uniform(.4,.9),0),(0,.6)],R.choice([0x443250,0x362a48,0x523a52]),0,7,jit=.2)
def cristal(x,y,z,h,c):
    for dx,dz,k in ((0,0,1),(.28,.1,.6),(-.2,.22,.45)):
        mundo.torno(x+dx*h,y,z+dz*h,[(0,-h*k*.4),(h*k*.2,0),(h*k*.16,h*k*.55),(0,h*k)], c, .85, 6)
    bri.leque((x,y+h*.3,z),(1,0,0),(0,1,0),h*1.1,mul(c,.28),0,14)
    bri.leque((x,y+h*.3,z),(0,0,1),(0,1,0),h*1.1,mul(c,.28),0,14)
ilha(SUP,TOPO,15,seg=120)
ilha(JAR,-1.22,9,seg=100)
for I,y,l in ((SUP,-3.6,((2.8,1.5,0x50e0ff),(1.9,1.8,0xc070ff),(4.5,1.2,0xff70c0),(.6,1.3,0x60ffc0),(5.4,1.3,0xc070ff))),
              (JAR,-3.4,((.4,1.1,0xc070ff),(1.6,1.3,0x60ffc0),(4.7,1.1,0x50e0ff)))):
    for t,h,c in l:
        x,z=borda(I,t,.94); cristal(x,y,z,h,c)
# pedras flutuando
for x,y,z,r in ((-25,-1,-14,1.6),(-26,2.5,9,.9),(-5,-4,-25,1.4),(12,.8,-26,1.0),(31,-2,-7,1.7),(29,1.5,11,.8),(8,-5,22,1.5),(-14,-6,21,1.1),(-30,-5,-2,2.0)):
    mundo.torno(x,y,z,[(0,-r*1.6),(r*.45,-r),(r*.8,-r*.5),(r,0)],0x5a4252,0,11,jit=.22)
    mundo.torno(x,y,z,[(r*1.04,-.05),(r*.6,.14*r),(0,.2*r)],0x4f9a50,0,11,jit=.18)
    if r>1.2: cristal(x+r*.2,y+.3,z,r*.5,R.choice([0x50e0ff,0xc070ff]))

# ---------- cerca em volta das duas ilhas ----------
def lampiao(x,y,z):
    mundo.caixa(x,y+.06,z,.2,.05,.2,0x3a2830); mundo.caixa(x,y+.18,z,.13,.19,.13,0xffd890,1)
    mundo.torno(x,y+.28,z,[(.15,0),(0,.12)],0x3a2830,0,4)
    bri.leque((x,y+.18,z),(1,0,0),(0,1,0),.6,0x5a3a14,0,12); bri.leque((x,y+.18,z),(0,0,1),(0,1,0),.6,0x5a3a14,0,12)
def cercar(I,topo,n):
    pts=[borda(I,t,.955) for t in beirada(I,n)]
    fora=lambda p: -9.3<p[1]<-6.2 and (p[0]>5 if I is SUP else p[0]<12)   # passagem da escada
    for i,p in enumerate(pts):
        q=pts[(i+1)%n]
        if fora(p): continue
        alto=.82 if i%6==0 else .66
        mundo.caixa(p[0],topo+alto/2,p[1],.13 if i%6==0 else .09,alto,.13 if i%6==0 else .09,0xf4e4d0)
        if i%6==0: lampiao(p[0],topo+alto,p[1])
        else: mundo.torno(p[0],topo+alto,p[1],[(.075,0),(0,.1)],0xf4e4d0,0,4)
        if not fora(q):
            for y in (.28,.54): viga(mundo,(p[0],topo+y,p[1]),(q[0],topo+y,q[1]),.045,.07,0xe8d0b8)
# (cercas removidas a pedido: ilhas abertas)

# ---------- quintal em volta da casa ----------
def moita(x,y,z,k=1,flor=True):
    for i in range(6):
        mundo.bola(x+R.uniform(-.25,.25)*k,y+R.uniform(.08,.26)*k,z+R.uniform(-.25,.25)*k,R.uniform(.17,.27)*k,R.choice([0x3f9a50,0x55b060,0x2f8048]),0,8,5)
    if flor:
        c=R.choice([0xff90b0,0xffd860,0xffffff,0xb090ff])
        for i in range(9):
            a=R.uniform(0,2*PI); mundo.bola(x+math.cos(a)*.27*k,y+R.uniform(.22,.45)*k,z+math.sin(a)*.27*k,.045,c,.35,5,3)
def arvore(x,y,z,k,cores):
    col_ext(x,z,.3*k)
    mundo.torno(x,y,z,[(.2*k,0),(.1*k,.3*k),(.08*k,1.2*k),(0,1.3*k)],0x6a4034,0,9)
    for dx,dy,dz,r in ((0,1.65,0,.6),(-.35,1.4,.15,.42),(.38,1.45,-.1,.45),(.05,2.1,.05,.4),(.1,1.35,.35,.35)):
        mundo.bola(x+dx*k,y+dy*k,z+dz*k,r*k,R.choice(cores),.05,10,6)
def lago(x,y,z,r):
    mundo.torno(x,y+.015,z,[(r,0),(0,.005)],0x50b8e0,.7,20)
    for i in range(18):
        a=i*2*PI/18; mundo.bola(x+math.cos(a)*r,y+.04,z+math.sin(a)*r,R.uniform(.11,.19),R.choice([0xb0a8b8,0x908898,0xc8c0cc]),0,7,4,.7)
    for dx,dz in ((-.2,.2),(.3,-.15)): mundo.torno(x+dx,y+.035,z+dz,[(.16,0),(0,.004)],0x3f9a50,0,9)
    mundo.bola(x-.2,y+.09,z+.2,.06,0xff90c0,.4,6,4)
G=TOPO
for x,z,k in ((-11.2,-7.6,1.25),(-11.3,7.4,1.0),(7.2,4.6,1.15),(7.1,-3.4,.95),(-3.5,-11.2,.8),(1.5,9.4,.75)):
    arvore(x,G,z,k,[0x3f9a50,0x55b060,0x2f8048] if x<5 else [0xf8a8c8,0xf090b8,0xffc0d8])
for x in np.arange(-9.4,5.6,1.15):
    if not -4.6<x<-.4 or R.random()<.5: moita(float(x),G,8.55,.8)
    if R.random()<.55: moita(float(x)+.4,G,-10.65,.65)
for z in np.arange(-9,7.5,1.3):
    if not 1.4<z<4.8: moita(-10.6,G,float(z),.75)
    if not -9.3<z<-6: moita(6.55,G,float(z),.7)
lago(-11.35,G,3.0,.85); col_ext(-11.35,3.0,.95)
# cascata caindo da borda para o vazio
xb=borda(SUP,PI,1.04)[0]
viga(mundo,(-11.9,G+.03,3.0),(xb,G,3.0),.6,.03,0x50b8e0,.8)
for i in range(70):
    k=i/70; y=G-k*9; x=xb-.25*math.sqrt(k*4)+R.uniform(-.06,.06); z=3.0+R.uniform(-.28,.28)*(1+k)
    bri.leque((x,y,z),(0,0,1),(0,1,0),.34*(1-k*.6),mul(0x70c8ff,.5*(1-k)),0,8)
for k in range(5):
    z=2.75+k*.12; viga(mundo,(xb,G,z),(xb-.32,G-1.6-R.uniform(0,.8),z),.07,.03,R.choice([0x80d0ff,0xb0e8ff]),.85)
# ---------- quintal ampliado: trilha da entrada, árvores, bancos, postes, lago e pedras ----------
def laje(x,z,r=.34,y=None):
    mundo.torno(x,(G if y is None else y),z,[(r,0),(r*.88,.045),(0,.05)],R.choice([0xb8b0c0,0xa89fb2,0xc4bccb]),0,9,jit=.12)
def banco(x,z,ang=0,y=None):
    y=G if y is None else y; co,si=math.cos(ang),math.sin(ang)
    P=lambda lx,lz:(x+lx*co-lz*si,z+lx*si+lz*co)
    mundo.caixa(x,y+.42,z,1.5,.07,.46,0x8a5a3c,0,ang)
    for sx in (-.62,.62):
        px,pz=P(sx,0); mundo.caixa(px,y+.2,pz,.09,.4,.42,0x4a3a38,0,ang)
    bx_,bz_=P(0,-.2); mundo.caixa(bx_,y+.72,bz_,1.5,.3,.05,0x7a4a30,0,ang)
    if abs(math.sin(ang))<.5: col_ext(x,z,.8,.3)
    else: col_ext(x,z,.3,.8)
def poste(x,z,y=None):
    y=G if y is None else y
    mundo.torno(x,y,z,[(.07,0),(.045,.1),(.035,1.5),(0,1.5)],0x3a3040,0,8)
    lampiao(x,y+1.5,z); col_ext(x,z,.1)
def pedra_grande(x,z,r,y=None):
    y=G if y is None else y
    mundo.bola(x,y+r*.35,z,r,R.choice([0x8a7a78,0x7a6c6c,0x9a8c88]),0,9,5,.7); col_ext(x,z,r*.85)
# trilha de lajes da porta da frente até o fundo do jardim da frente
for i in range(6):
    z=-10.7-i*.78; x=math.sin(i*.85)*.5
    laje(x-.3,z,.36); laje(x+.38,z-.34,.3)
for sx in (-1,1):
    for i,z in enumerate((-11.0,-12.6,-14.2)):
        moita(sx*(2.0+.35*(i%2)),G,z,.85)
    poste(sx*2.35,-11.8); poste(sx*2.35,-14.0)
# árvores novas (verdes a oeste, rosas a leste)
VERDE=[0x3f9a50,0x55b060,0x2f8048]; ROSA=[0xf8a8c8,0xf090b8,0xffc0d8]
for x,z,k,c in ((-14.5,-9.5,1.35,VERDE),(-16.0,-2.5,1.2,VERDE),(-15.0,7.5,1.3,VERDE),(-13.5,11.5,1.1,VERDE),(-16.4,-6.5,1.0,VERDE),
                (-6.5,12.0,1.2,VERDE),(-1.0,12.8,1.0,ROSA),(4.5,12.0,1.25,ROSA),(-12.0,-13.0,1.2,VERDE),(-6.0,-13.8,1.1,VERDE),
                (3.8,-14.0,1.0,ROSA),(6.5,-12.0,1.2,ROSA),(-9.5,-11.5,.9,VERDE)):
    assert medida(SUP,x,z)<.85,(x,z,medida(SUP,x,z))
    arvore(x,G,z,k,c)
    for i in range(3): moita(x+R.uniform(-1.1,1.1),G,z+R.uniform(-1.1,1.1),R.uniform(.6,.9))
# lago do quintal e bancos
lago(-15.5,G,-4.6,1.35); col_ext(-15.5,-4.6,1.45)
banco(-13.1,-4.6,PI/2); banco(-3.6,-12.2,0); banco(-2.2,11.2,PI); banco(5.2,-12.6,0)
for x,z,r in ((-17.6,-8.8,.7),(-8.8,13.0,.6),(7.0,9.8,.65),(-17.3,5.0,.8),(-12.8,-14.2,.55)):
    pedra_grande(x,z,r)
# canteiros de flores ao longo da lateral oeste da casa
for z in np.arange(-8.5,7.5,1.1):
    if 1.2<z<4.8: continue
    for k in range(2): moita(-12.0+R.uniform(-.2,.2),G,float(z)+R.uniform(-.3,.3),.6)
# jardim da horta: árvores rosas e banco
for x,z,k in ((21.2,-8.5,1.1),(21.4,-1.8,1.25),(20.4,5.6,1.15)):
    assert medida(JAR,x,z)<.85,(x,z,medida(JAR,x,z))
    arvore(x,-1.2,z,k,ROSA)
    for i in range(2): moita(x+R.uniform(-.9,.9),-1.2,z+R.uniform(-.9,.9),.7)
banco(13.3,6.4,PI,y=-1.2); poste(11.2,-3.0,y=-1.2); poste(11.2,3.0,y=-1.2)
pedra_grande(19.8,1.6,.6,y=-1.2); pedra_grande(11.4,7.4,.55,y=-1.2)
def tufos(I,y,n,evitar):
    cx,cz,a,b=I; k=0
    while k<n:
        x,z=cx+R.uniform(-a,a),cz+R.uniform(-b,b)
        if (abs((x-cx)/a)**EXP+abs((z-cz)/b)**EXP)>.8 or evitar(x,z): continue
        k+=1
        for j in range(3): mundo.torno(x+R.uniform(-.12,.12),y,z+R.uniform(-.12,.12),[(.028,0),(0,R.uniform(.09,.2))],0x3f8a44,0,3)
        if k%3==0: mundo.caixa(x,y+.11,z,.015,.22,.015,0x3f8a44); mundo.bola(x,y+.24,z,.055,R.choice([0xff90b0,0xffd860,0xffffff,0xb090ff]),.3,6,4)
tufos(SUP,G,1100,lambda x,z:-10.6<x<6.6 and -10.6<z<8.6)
# ================= A CASA (dois andares, em tools/casa/lar*.py) =================
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lar; lar.construir(globals())

# ================= ESCADA E JARDIM =================
JY=-1.2
PED=[0xb8b0c0,0xa89fb2,0xc4bccb]
# passeio de lajes da varanda até o topo da escada
x=6.3
while x<7.95:
    for z in (-8.3,-7.75,-7.2):
        mundo.caixa(x+.24,-.07,z,.45,.12,.52,R.choice(PED))
    x+=.49
# degraus com pisada saliente, sobre um arco de pedra
N=10; X0=8.0; X1=10.5
for i in range(N):
    w=(X1-X0)/N; x=X0+w*(i+.5); topo=-1.2*(i+.5)/N
    k=(i+.5)/N; base=topo-.34-.75*(2*k-1)**2
    mundo.caixa(x,(topo-.07+base)/2,-7.75,w,topo-.07-base,1.76,0x7e7488 if i%2 else 0x8a8094)
    mundo.caixa(x-.02,topo-.035,-7.75,w+.05,.07,1.96,0xd4ccda)
    mundo.caixa(x,topo+.006,-7.75,w*.8,.012,.9,0x9a3a5a)   # passadeira
    for lado in (-8.77,-6.73):
        mundo.caixa(x,(topo+.1+base)/2,lado,w,topo+.1-base,.2,0x948a9e)
        mundo.caixa(x,topo+.13,lado,w,.06,.26,0xc4bccb)
# corrimão: balaústres torneados, pilares com lampião
for lado in (-8.77,-6.73):
    for i in range(N):
        x=X0+(X1-X0)*(i+.5)/N; y=-1.2*(i+.5)/N+.16
        mundo.torno(x,y,lado,[(.05,0),(.028,.08),(.055,.28),(.025,.5),(.04,.58)],0xf4e4d0,0,8)
    viga(mundo,(X0,.76,lado),(X1,-.44,lado),.14,.09,0x8a4a3a)
    for x,y in ((X0-.05,0),(X1+.08,-1.2)):
        mundo.caixa(x,y+.08,lado,.36,.16,.36,0xc4bccb); mundo.caixa(x,y+.52,lado,.22,.75,.22,0x948a9e)
        mundo.caixa(x,y+.93,lado,.32,.08,.32,0xc4bccb); lampiao(x,y+.96,lado)
    # trepadeira florida no corrimão
    for i in range(46):
        k=R.random(); x=X0+(X1-X0)*k; y=.76-1.2*k+R.uniform(-.14,.06)
        mundo.bola(x,y,lado+R.uniform(-.09,.09),.055,R.choice([0x58a850,0x3f8a44]),0,5,3)
        if i%5==0: mundo.bola(x,y+.06,lado+R.uniform(-.09,.09),.04,0xff9ac0,.4,5,3)
moita(7.6,G,-9.35,.8); moita(7.6,G,-6.15,.8); moita(11.2,JY,-9.45,.8); moita(11.2,JY,-6.0,.6)
tufos(JAR,JY-.015,700,lambda x,z:(12<x<18 and -7.7<z<.1))
for i in range(110):
    x,z=R.uniform(11,22.5),R.uniform(-12,9)
    mundo.torno(x,JY-.012,z,[(R.uniform(.2,.55),0),(0,.004)],R.choice([0x4f9a50,0x66b862,0x5cae5c]),0,9,jit=.2)
# caminho de pedras
for x,z in ((11.0,-7.75),(11.55,-6.9),(11.4,-5.8),(11.25,-4.7),(11.3,-3.5),(11.2,-2.3),(11.3,-1.1),(11.25,.2),(11.6,1.3),(12.2,2.2),(13.0,2.0),(13.9,1.7),(15.0,1.4),(15.0,.2),(15.0,-1.0),(15.0,-2.4),(15.0,-3.8),(15.0,-5.2),(15.0,-6.6)):
    mundo.torno(x,JY-.02,z,[(.36,0),(.3,.045),(0,.05)],R.choice(PED),0,9,jit=.15)
# canteiros da horta (mesmas posições no Casa.kt), com tábuas, cantoneiras e plaquinha
for x in (13.3,16.7):
    for z in (-6.6,-3.8,-1.0):
        mundo.caixa(x,JY+.07,z,2.4,.14,1.6,0x5a3a2c)
        for dz in (-.45,0,.45): mundo.caixa(x,JY+.15,z+dz,2.2,.05,.2,0x6e4834)
        for y,c in ((.06,0xa06c46),(.18,0xbc8458)):
            for dz in (-.85,.85): mundo.caixa(x,JY+y,z+dz,2.6,.11,.1,c)
            for dx in (-1.25,1.25): mundo.caixa(x+dx,JY+y,z,.1,.11,1.7,c)
        for dx in (-1.26,1.26):
            for dz in (-.86,.86): mundo.caixa(x+dx,JY+.15,z+dz,.15,.34,.15,0x6b4230); mundo.bola(x+dx,JY+.35,z+dz,.07,0xd8b060,0,6,4)
        mundo.caixa(x,JY+.2,z+.95,.05,.3,.05,0x6b4230); mundo.caixa(x,JY+.34,z+.95,.34,.2,.04,0xf0e0c0)
# regador, carrinho e lago
mundo.torno(12.0,JY,-6.6,[(0,0),(.2,0),(.18,.34),(0,.34)],0x60b0d0,0,12); viga(mundo,(12.15,JY+.18,-6.6),(12.5,JY+.4,-6.6),.05,.05,0x60b0d0)
lago(18.0,JY,-8.7,.9)
# espantalho
mundo.caixa(19.0,JY+.6,-3.8,.08,1.2,.08,0x6b4230); mundo.caixa(19.0,JY+.85,-3.8,.1,.08,.9,0x6b4230)
mundo.caixa(19.0,JY+.75,-3.8,.24,.42,.34,0x4a70c0); mundo.bola(19.0,JY+1.18,-3.8,.17,0xf0d090); mundo.torno(19.0,JY+1.28,-3.8,[(.32,0),(.15,.04),(.12,.22),(0,.24)],0xc89040,0,12)
# cerejeira
tx,tz=16.8,3.7
mundo.torno(tx,JY,tz,[(.55,0),(.25,.35),(.18,1.4),(.12,2.2),(0,2.3)],0x6a4034,0,11)
for a in range(5):
    t=a*1.256; viga(mundo,(tx,JY+1.6,tz),(tx+math.cos(t)*.9,JY+2.55,tz+math.sin(t)*.9),.1,.1,0x6a4034)
for i in range(70):
    a=R.uniform(0,2*PI); r=math.sqrt(R.random())*1.6
    mundo.bola(tx+math.cos(a)*r,JY+2.5+R.uniform(-.3,.9)*(1-r/2.4),tz+math.sin(a)*r,R.uniform(.25,.5),R.choice([0xf8a8c8,0xf090b8,0xffc0d8,0xe880b0]),.12,9,6)
for i in range(70):
    a=R.uniform(0,2*PI); r=math.sqrt(R.random())*2.0
    mundo.caixa(tx+math.cos(a)*r,JY+.012,tz+math.sin(a)*r,.07,.006,.05,0xffb0d0,ang=a)
# fogueira com troncos
fx,fz=13.3,3.4
for i in range(10):
    a=i*PI/5; mundo.bola(fx+math.cos(a)*.48,JY+.07,fz+math.sin(a)*.48,.13,0x8a8090,seg=6,stk=4)
for a in (0,1.05,2.1): mundo.caixa(fx,JY+.1,fz,.75,.1,.12,0x5a3428,ang=a)
for h,r,c in ((.75,.22,0xff6020),(.55,.16,0xffa030),(.35,.1,0xffe070)):
    mundo.torno(fx,JY+.1,fz,[(r*.6,0),(r,.1),(0,h)],c,1,7,jit=.2)
bri.leque((fx,JY+.45,fz),(1,0,0),(0,1,0),1.5,0x6a2c08,0); bri.leque((fx,JY+.45,fz),(0,0,1),(0,1,0),1.5,0x6a2c08,0)
bri.leque((fx,JY+.03,fz),(1,0,0),(0,0,1),2.4,0x401c08,0,28)
for x,z,a in ((12.2,4.6,-.8),(14.6,4.7,.8)):
    mundo.caixa(x,JY+.22,z,1.2,.28,.34,0x7a4a34,ang=a)
# vagalumes
for i in range(110):
    p=(R.uniform(11,22.5),JY+R.uniform(.4,2.4),R.uniform(-11.5,9))
    bri.leque(p,(1,0,0),(0,1,0),.07,0xd0ff80,0,6)

# ================= PLANTAS (origem no centro do canteiro, y = chão do jardim) =================
def cultura(tipo, fase):
    m=M()
    for x in (-.75,0,.75):
        for z in (-.45,0,.45):
            y=.16
            if fase==0:
                for dx in (-.05,.05): m.bola(x+dx,y+.1,z,.055,0x80e070,.15,6,4,.45)
                m.caixa(x,y+.05,z,.02,.1,.02,0x50a048)
            elif tipo==0:   # cenoura
                m.torno(x,y,z,[(0,-.02),(.085,.09),(0,.11)],0xff8a28,0,8)
                for i in range(5):
                    a=i*1.256; m.tri((x,y+.08,z),(x+math.cos(a)*.17,y+.42,z+math.sin(a)*.17),(x+math.cos(a+.5)*.06,y+.3,z+math.sin(a+.5)*.06),0x48b048)
            elif tipo==1:   # tomate
                m.caixa(x,y+.3,z,.03,.6,.03,0x8a6a40)
                for i in range(6): m.bola(x+R.uniform(-.1,.1),y+R.uniform(.15,.5),z+R.uniform(-.1,.1),.09,0x3f9a48,0,6,4)
                for i in range(4): m.bola(x+R.uniform(-.16,.16),y+R.uniform(.15,.45),z+R.uniform(.02,.17),.055,0xf03830,.2,7,5)
            else:           # abóbora (menos pés)
                if z!=0: m.bola(x,y+.02,z,.17,0x3f9a48,0,7,4,.3)
                else:
                    m.bola(x,y+.14,z,.22,0xff9a20,.08,12,7,.75); m.caixa(x,y+.34,z,.05,.1,.05,0x50803a)
    return m


def exportar_kotlin():
    """CasaDados.kt: colisões e luzes da casa (o jogo não precisa ler arquivo nenhum)"""
    import lar_base as LB, lar_moveis as LM
    obs = list(LB.C.col)
    # coisas do jardim
    for b in ((16.5,17.1,3.4,4.0),(12.8,13.8,2.9,3.9),(17.0,19.0,-9.6,-7.8)): obs.append((*b, 0))
    # paredes de fora (térreo): a porta da frente fica livre entre x=-1,15 e 1,15; chaminé por fora
    for b in ((-10.3,-10.0,-6.3,8.3),(6.0,6.3,-6.3,8.3),(-10.3,6.3,8.0,8.3),(-10.3,-1.15,-6.3,-6.0),(1.15,6.3,-6.3,-6.0),(6.3,7.7,4.1,6.7)): obs.append((*b, 0))
    obs += [(round(a,2),round(b,2),round(c,2),round(d,2),e) for a,b,c,d,e in COLX]
    # sólidos de câmera: paredes de fora, lajes, forro, telhado, chaminé + os de dentro (lar_interior)
    UPY, T0, T1 = 3.4, 3.1, 6.4
    cam = list(LB.C.camw)
    cam += [(-10.3,-10.0,-.2,6.5,-6.3,8.3),(6.0,6.3,-.2,6.5,-6.3,8.3),(-10.3,6.3,-.2,6.5,8.0,8.3),
            (-10.3,-1.15,-.2,6.5,-6.3,-6.0),(1.15,6.3,-.2,6.5,-6.3,-6.0),(-1.15,1.15,2.55,6.5,-6.3,-6.0),
            (-10.0,3.9,T0,UPY,-6.0,8.0),(3.9,6.0,T0,UPY,-6.0,-1.9),(3.9,6.0,T0,UPY,2.0,8.0),
            (-10.3,6.3,-.4,0.0,-6.3,8.3),(-10.3,6.3,T1,6.6,-6.0,8.0),
            (-10.3,6.3,T0,UPY,-10.0,-6.3),(-10.8,6.8,6.6,8.4,-7.25,9.25),(6.3,7.7,-.2,10.4,4.1,6.7)]
    # luzes: escolhe as mais espalhadas (distância maior no eixo vertical, para cobrir os dois andares)
    cand = sorted(set(LM.LUZES))
    esc = [cand[0]]
    while len(esc) < 10 and len(esc) < len(cand):
        melhor = max((c for c in cand if c not in esc), key=lambda c: min(math.dist((c[0], c[1]*2, c[2]), (e[0], e[1]*2, e[2])) for e in esc))
        esc.append(melhor)
    esc.append((13.3, -.5, 3.4))   # fogueira do jardim
    kt = os.environ.get('CASA_KT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'java', 'com', 'skaterparkour', 'app', 'CasaDados.kt'))
    with open(kt, 'w', encoding='utf-8') as f:
        f.write('package com.skaterparkour.app\n\n/** GERADO por tools/casa/gen_casa.py: não editar à mão. */\nobject CasaDados {\n')
        f.write('    /** x0, x1, z0, z1, andar (0 térreo/jardim, 1 andar de cima) */\n    val OBS = floatArrayOf(\n')
        for i in range(0, len(obs), 3):
            f.write('        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff, %.0ff' % tuple(o) for o in obs[i:i+3]) + ',\n')
        f.write('    )\n    /** sólidos da câmera: x0, x1, y0, y1, z0, z1 (paredes, lajes, telhado, escada) */\n    val CAM = floatArrayOf(\n')
        for i in range(0, len(cam), 2):
            f.write('        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %.2ff' % tuple(o) for o in cam[i:i+2]) + ',\n')
        f.write('    )\n    /** x, y, z das luzes que o shader usa */\n    val LUZ = floatArrayOf(\n')
        for c in esc: f.write('        %.2ff, %.2ff, %.2ff,\n' % tuple(c))
        f.write('    )\n}\n')
    print('obstáculos', len(obs), 'luzes', len(esc))

CAMADAS=[ceu,cbri,cometa,mundo,par,bri]+[cultura(t,f) for t in range(3) for f in range(2)]+[andar2,movel2,telhado,vidro]
if __name__=="__main__":
    raiz=os.environ.get('CASA_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','app','src','main','assets','g'))
    with open(os.path.join(raiz,'casa.bin'),'wb') as f:
        f.write(struct.pack('<i',len(CAMADAS)))
        for m in CAMADAS:
            a=np.array(m.v,'<f4'); f.write(struct.pack('<i',len(m.v))); f.write(a.tobytes())
    exportar_kotlin()
    print([len(m.v)//3 for m in CAMADAS], os.path.getsize(os.path.join(raiz,'casa.bin')))
