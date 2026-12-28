#!/usr/bin/env python3
"""Gera app/src/main/assets/g/casa.bin: o reino mágico no espaço (v109): ilha central gigante com a casa
no meio e quintal espaçoso, ligada por pontes de arco-íris translúcidas à cachoeira, aos cristais,
à estufa e ao observatório, tudo mais ou menos no mesmo nível.
Uso: python3 tools/casa/gen_casa.py
Vértice quantizado de 20 B (pos f32x3, normal i8x3+pad, cor/brilho u8x4), indexado. Camadas na ordem de CAMADAS."""
import os, math, random, struct, gzip
from contextlib import contextmanager
import numpy as np
sys_path_casa = os.path.dirname(os.path.abspath(__file__))
import sys; sys.path.insert(0, sys_path_casa)
import preservar; preservar.aplicar()   # v42: antes de qualquer outro import dos módulos do mapa
PRESERVADOS = __import__("array").array("f")
R = random.Random(7); PI = math.pi

@contextmanager
def gzip_deterministico(path, compresslevel=6):
    """GZIP sem timestamp/nome variável no cabeçalho: bytes reproduzíveis entre builds."""
    with open(path, 'wb') as raw:
        with gzip.GzipFile(filename='', fileobj=raw, mode='wb', compresslevel=compresslevel, mtime=0) as gz:
            yield gz

CASAC = (-17.5, -4.0)   # v130: onde fica o centro da casa (era (-2, 1)): no canto oeste do terraço, com a frente virada para leste
def _normal(a, b, c):   # v42: mesma conta do np.cross, muito mais rápida (milhões de triângulos)
    ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]; vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    x, y, z = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    t = max(1e-9, (x*x+y*y+z*z) ** .5)
    return (x/t, y/t, z/t)

class M:
    ROT = False   # v130: liga durante a construção da casa: gira 90 graus (a frente, antes ao norte, passa a olhar para leste) e leva o centro (-2, 1) para CASAC
    def __init__(s): s.v = []; s.raw = []; s.dx = s.dy = s.dz = 0.0   # raw: arrays numpy (n,10) prontos (ilha Meshy 800k)   # deslocamento da seção em construção (a cachoeira é afastada em x)
    def vert(s, p, c, e, n=(0,1,0)):
        px, pz = p[0], p[2]
        if M.ROT: px, pz, n = CASAC[0] - (pz - 1.0), CASAC[1] + (px + 2.0), (-n[2], n[1], n[0])
        s.v.append((px + s.dx, p[1] + s.dy, pz + s.dz, *n, (c>>16&255)/255, (c>>8&255)/255, (c&255)/255, e))
        if preservar.nivel: PRESERVADOS.extend(s.v[-1][:3])
    def tri(s, a, b, c_, col, e=0):
        n = _normal(a, b, c_)
        for p in (a,b,c_): s.vert(p, col, e, n)
    def quad(s, a,b,c,d, col, e=0): s.tri(a,b,c,col,e); s.tri(a,c,d,col,e)
    def tri3(s, a, b, c_, cols, e=0):   # cor por vertice (malha do Meshy)
        n = _normal(a, b, c_)
        for p, col in zip((a,b,c_), cols): s.vert(p, col, e, n)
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
    def leque(s, p, u, w, r, cc, cb, seg=20, e=1):
        for i in range(seg):
            t, v = i*2*PI/seg, (i+1)*2*PI/seg
            s.vert(p, cc, e)
            for a in (t,v): s.vert(tuple(p[k]+(u[k]*math.cos(a)+w[k]*math.sin(a))*r for k in range(3)), cb, e)

def mix(a,b,t):
    return (int((a>>16&255)*(1-t)+(b>>16&255)*t)<<16)|(int((a>>8&255)*(1-t)+(b>>8&255)*t)<<8)|int((a&255)*(1-t)+(b&255)*t)
def mul(c,f): return (min(255,int((c>>16&255)*f))<<16)|(min(255,int((c>>8&255)*f))<<8)|min(255,int((c&255)*f))

ceu, cbri, cometa, mundo, par, bri = M(), M(), M(), M(), M(), M()
andar2, movel2, telhado, vidro = M(), M(), M(), M()
BASE = 9.0          # terraço da casa: andar do meio da ilha única (cachoeira embaixo, torre em cima)
DX_ATUAL = DY_ATUAL = DZ_ATUAL = 0.0
def set_off(dx, dy, dz):
    global DX_ATUAL, DY_ATUAL, DZ_ATUAL; DX_ATUAL, DY_ATUAL, DZ_ATUAL = dx, dy, dz
    for m in list(globals().values()):
        if isinstance(m, M): m.dx, m.dy, m.dz = dx, dy, dz
def set_dy(v): set_off(0.0, v, 0.0)
CASC_DX, CASC_DZ = 24.5, 15.0   # cachoeira a noroeste, na direção da ponte diagonal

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
            meio = sum(q)/4
            if float(meio@(np.array(centro)+meio*r)) > 0: continue      # o céu não testa profundidade: o lado de trás não entra
            for tri in ((0,1,2),(0,2,3)):
                for k in tri:
                    f = .14+.95*max(0,float(q[k]@luz))
                    m.vert(tuple(np.array(centro)+q[k]*r), mul(c,f), 1)
pc = np.array((-27.,5.,-50.))
eixo_u = np.array((1,.28,0.)); eixo_u/=np.linalg.norm(eixo_u); eixo_w = np.array((0,.34,1.)); eixo_w-=eixo_u*(eixo_w@eixo_u); eixo_w/=np.linalg.norm(eixo_w)
def _aneis(atras):
    for r0,r1,c in ((11,12.4,0xb89878),(12.7,14.6,0xe8d0b0),(15,15.8,0x8a7090)):
        for i in range(90):
            t,v=i*2*PI/90,(i+1)*2*PI/90
            if (float((eixo_u*math.cos((t+v)/2)+eixo_w*math.sin((t+v)/2))@pc) > 0) != atras: continue
            P=lambda r,a: tuple(pc+(eixo_u*math.cos(a)+eixo_w*math.sin(a))*r)
            ceu.quad(P(r0,t),P(r1,t),P(r1,v),P(r0,v), mul(c, .65+.35*max(0,math.cos(t-2.4))), 1)
_aneis(True)
esfera(ceu, pc, 8.5, [0xe8b878,0xc98a5a,0xf0d0a0,0xa86a58,0xdca070], luz=(.75,.45,.35))
_aneis(False)
cbri.leque(tuple(pc*1.06), *base(pc/np.linalg.norm(pc)), 14, 0x3a2038, 0, 36)
esfera(ceu, (-13.,12.,-48.), 1.6, [0xc8c8d8,0x9a9ab0,0xb8b8c8], seg=18, stk=12)
esfera(ceu, (48.,-14.,22.), 4.5, [0x3a90c0,0x60c0c0,0x2a60a0], luz=(-.6,.5,-.3), seg=28, stk=18)
# ---- astros para o telescópio do observatório: discos bem redondos; de olho nu são pontinhos, com zoom mostram detalhes
def _astro(az, el):
    a, e = math.radians(az), math.radians(el)
    d = np.array((math.cos(e)*math.cos(a), math.sin(e), math.cos(e)*math.sin(a)))
    u = np.cross(d, (0,1,0)); u /= np.linalg.norm(u)
    return d, u, np.cross(u, d)
def _disco(az, el, raio, cor_em, dist=66.0, aneis=14, lados=72):
    """disco de frente para o observador; cor_em(x, y) dá a cor em coordenadas -1..1 do disco"""
    d, u, w = _astro(az, el); r = dist*math.tan(math.radians(raio))
    def P(x, y): return tuple(d*dist + u*x*r + w*y*r)
    for j in range(aneis):
        r0, r1 = j/aneis, (j+1)/aneis
        for i in range(lados):
            t, v = i*2*PI/lados, (i+1)*2*PI/lados
            q = [(r0*math.cos(t), r0*math.sin(t)), (r1*math.cos(t), r1*math.sin(t)), (r1*math.cos(v), r1*math.sin(v)), (r0*math.cos(v), r0*math.sin(v))]
            c = cor_em(sum(p[0] for p in q)/4, sum(p[1] for p in q)/4)
            ceu.quad(*[P(*p) for p in q], c, 1)
def _claro(c, x, y):   # escurece a borda e o lado da sombra
    f = (.62 + .38*math.sqrt(max(0.0, 1-x*x-y*y))) * (1.0 + .10*(x*-.6 + y*.5))
    return mul(c, min(1.12, f))
_CRAT = ((-.30,.35,.17),(.22,-.45,.21),(.48,.20,.11),(-.55,-.18,.10),(.05,.05,.08),(.30,.58,.09),(-.12,-.68,.07),(.62,-.28,.07),(-.42,.66,.06),(.0,.38,.05))
def _lua(x, y):
    c = 0xd9d6cc
    for mx, my, mr in ((-.34,.12,.33),(.12,.34,.27),(.30,-.02,.24),(-.05,-.30,.20)):      # mares
        if math.hypot(x-mx, (y-my)*1.2) < mr*(1+.18*math.sin(9*math.atan2(y-my, x-mx))): c = 0xaaa9ad
    for cx, cy, cr in _CRAT:
        q = math.hypot(x-cx, y-cy)/cr
        if q < 1.0: c = 0x96939a if (x-cx)*-.6+(y-cy)*.5 > -.2*cr else 0xc4c1bb
        elif q < 1.45: c = 0xf4f1e6
    return _claro(c, x, y)
def _jupiter(x, y):
    faixas = (0x9a7a68,0xc9a183,0xf0dcc0,0xb8795a,0xf4e4c8,0xd8b090,0xf6e8d0,0xa86a50,0xecd4b4,0xc49878,0x8c7062)
    c = faixas[int(max(0.0, min(.999, (y + .035*math.sin(x*11) + 1)/2))*len(faixas))]
    if math.hypot((x-.34)/.20, (y+.30)/.11) < 1: c = 0xb4503c                                  # a grande mancha
    return _claro(c, x, y)
def _marte(x, y):
    c = 0xc96a44
    if math.sin(5*x+2*math.sin(4*y))*math.cos(6*y-x*3) > .42: c = 0x8e4a38
    if y > .80 or y < -.88: c = 0xf4ece4                                                        # calotas
    return _claro(c, x, y)
_disco(55, 38, 2.4, _lua, aneis=70, lados=220)
_disco(150, 30, 1.25, _jupiter, aneis=48, lados=140)
for _r, _a in ((.34, 2.6), (.30, 3.4), (.40, -.4), (.52, -.5)):                                  # quatro luas em volta
    _disco(150 - _r*9*math.cos(_a + 3.14), 30 + _r*2.2*math.cos(_a + 3.14), .07, lambda x, y: 0xf0ead8, 65.6, 2, 10)
_disco(100, 22, .7, _marte, aneis=40, lados=120)
# nebulosa: nuvens de pontinhos em três cores, com estrelas novas no meio
_nd, _nu, _nw = _astro(200, 52)
def _ponto(a, b, r, c, dist=68.0):
    p = _nd*dist + _nu*a + _nw*b
    ceu.quad(tuple(p+_nu*r), tuple(p+_nw*r), tuple(p-_nu*r), tuple(p-_nw*r), c, 1)
_rn = __import__('random').Random(77)
for _cx, _cy, _sx, _sy, _cor, _n in ((-.9,.3,1.5,.8,0xa04a9a,520), (.9,-.2,1.3,1.0,0x3a6ab8,520), (.1,-.8,.9,.6,0xc86a80,320), (0,.1,.6,.5,0xf0b8d8,260)):
    for _k in range(_n):
        _ponto(_rn.gauss(_cx, _sx*.55), _rn.gauss(_cy, _sy*.55), _rn.uniform(.03,.085), mul(_cor, _rn.uniform(.7,1.15)))
for _a, _b, _r in ((-.25,.15,.11),(.2,.28,.09),(.05,-.18,.13),(.42,.02,.07)):
    _ponto(_a, _b, _r, 0xffffff, 67.5); _ponto(_a, _b, _r*.45, 0xbfe4ff, 67.3)
# cometa (cabeça em 0, cauda para -x e um pouco para cima); o jogo move e repete
d = np.array((1,-.28,0.)); d/=np.linalg.norm(d); lado = np.array((-d[1],d[0],0))
for comp,larg,c in ((11,.55,0x3858b0),(6,.28,0x80c0ff),(2.2,.13,0xffffff)):
    tail = tuple(-d*comp)
    for s in (1,-1):
        cometa.vert((0,0,0),c,1); cometa.vert(tuple(lado*larg*s),mul(c,.4),1); cometa.vert(tail,0,1)
cometa.leque((0,0,0),(1,0,0),(0,1,0),1.1,0x90b8ff,0,16)

# ================= ILHAS (sempre maiores que tudo o que está em cima) =================
import forma
EXP=forma.EXP
CASA=(-2.0,0.0,28.0,28.0)     # ilha central em losango (v111, igual à referência): pontas norte/sul/leste/oeste
SUP=JAR=CASA
def raio_casa(p):
    # formato da referência: losango de lados curvos e pontas arredondadas (nada de quadrado)
    return 28.0 / (abs(math.cos(p)) + abs(math.sin(p))) ** 0.70
forma.registrar_raios(CASA, raio_casa)
TOPO=-.02
def altura_casa(x,z): return TOPO
COLX=[]   # colisões extras (árvores, lagos, bancos): x0,x1,z0,z1,andar,teto (só segura quem está abaixo do teto)
def col_ext(x,z,r,rz=None,ytopo=99.0): COLX.append((x+DX_ATUAL-r,x+DX_ATUAL+r,z+DZ_ATUAL-(rz or r),z+DZ_ATUAL+(rz or r),0,ytopo+DY_ATUAL))
def medida(I,x,z): return forma.medida(I,x,z)
def borda(I,t,k=1.0): return forma.borda(I,t,k)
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
def ilha(I,topo,fundo,seg=88,fan=True,alt=None,sem=None,cor_topo=0x55a456,cor_grama=(0x6cc062,0x3f8844)):
    sem=sem or (lambda x,z: False)
    cx,cz=I[0],I[1]
    T=[i*2*PI/seg for i in range(seg)]
    dy=(lambda x,z: alt(x,z)-topo) if alt else (lambda x,z: 0.0)
    def P(i,k,y):
        x,z=borda(I,T[i%seg],k); return (x,y+dy(x,z),z)
    for i in range(seg if fan else 0):
        mundo.tri((cx,topo,cz),P(i+1,1,topo),P(i,1,topo),cor_topo)
    # aneis: (escala, profundidade, cor da faixa, irregularidade). Terra marrom grossa e facetada, afinando até a ponta (como na referência)
    an=[(1.0,0,None,0),(1.025,-.22,cor_grama[0],.01),(.995,-.5,cor_grama[1],.016),(.985,-1.1,0x8a7a6a,.035),(.97,-2.0,0x7a6a5c,.05),
        (.955,-3.1,0x8f7a64,.06),(.93,-4.4,0x75604e,.07),(.89,-fundo*.30,0x84705c,.08),(.82,-fundo*.42,0x6e5846,.09),
        (.72,-fundo*.54,0x7d6852,.09),(.60,-fundo*.66,0x64503e,.09),(.46,-fundo*.78,0x594636,.08),(.30,-fundo*.88,0x4e3e32,.07),
        (.15,-fundo*.95,0x44362c,.05),(.03,-fundo,0x3e322a,.02)]
    ant=None
    for k,y,cor,jit in an:
        anel=[P(i,k*(1+R.uniform(-jit,jit)),topo+y+R.uniform(-jit,jit)*4) for i in range(seg)]
        if ant:
            for i in range(seg):
                j=(i+1)%seg; f=R.uniform(.8,1.16)
                mundo.tri(anel[i],anel[j],ant[j],mul(cor,f)); mundo.tri(anel[i],ant[j],ant[i],mul(cor,f*.9))
        ant=anel
    # franja de grama, pedras encravadas, cipós e raízes
    for t in beirada(I,170):
        x,z=borda(I,t,1.02); x2,z2=borda(I,t+.03,1.02); h=R.uniform(.25,.7); d0=dy(x,z)
        if sem(x,z): continue
        mundo.tri((x,topo+d0-.12,z),(x2,topo+d0-.12,z2),((x+x2)/2,topo+d0-h,(z+z2)/2),R.choice([0x4c9a4a,0x5cae54,0x3f8844]))
    for t in beirada(I,int(50*I[2]/14)):
        k=R.uniform(.9,.975); x,z=borda(I,t,k); y=topo+dy(x,z)-R.uniform(.8,fundo*.3)
        r=R.uniform(.3,.95); mundo.bola(x,y,z,r,R.choice([0xa08070,0x8a6858,0x9a7a68,0x7a6a72]),0,7,4,.75)
    for t in beirada(I,int(30*I[2]/14)):
        x,z=borda(I,t+R.uniform(-.05,.05),1.035); h=R.uniform(.8,3.0); y=topo+dy(x,z)-.2
        if sem(x,z): continue
        for i in range(int(h/.22)):
            yy=y-i*.22; dx=math.sin(i*.8+t*7)*.06
            mundo.caixa(x+dx,yy-.11,z,.035,.24,.035,0x3f6a34)
            mundo.bola(x+dx+R.uniform(-.09,.09),yy-.1,z+R.uniform(-.09,.09),.075,R.choice([0x58a850,0x3f8a44,0x78c060]),0,5,3,.5)
        if R.random()<.35: mundo.bola(x,y-h,z,.09,R.choice([0xff9ac0,0xb090ff]),.4,6,4)
    for i in range(int(22*I[2]/14)):
        a=R.uniform(0,2*PI); k=R.uniform(.15,.6); px,pz=borda(I,a,k)
        y=topo+dy(px,pz)-fundo*(.95-k*.75); h=R.uniform(1,2.6)
        mundo.torno(px,y,pz,[(0,-h),(R.uniform(.4,.9),0),(0,.6)],R.choice([0x6a4c3c,0x5a4034,0x7a5642]),0,7,jit=.2)
def cristal(x,y,z,h,c):
    return   # v165: cristais removidos do mapa
    for dx,dz,k in ((0,0,1),(.28,.1,.6),(-.2,.22,.45)):
        mundo.torno(x+dx*h,y,z+dz*h,[(0,-h*k*.4),(h*k*.2,0),(h*k*.16,h*k*.55),(0,h*k)], c, .85, 6)
    bri.leque((x,y+h*.3,z),(1,0,0),(0,1,0),h*1.1,mul(c,.28),0,14)
    bri.leque((x,y+h*.3,z),(0,0,1),(0,1,0),h*1.1,mul(c,.28),0,14)
# ---------- cerca em volta das duas ilhas ----------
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
import detalhes; detalhes.aplicar(globals())
def arvore(*a, **k): pass   # v95: todas as árvores foram tiradas do jogo (ficavam feias); as outras funções continuam
# v101: chão da ilha da casa liso, sem matos nem pedras (a ilha da cachoeira volta a usar as originais)
_orig_det = (moita, tufos, pedra_grande)
def moita(*a, **k): pass
def tufos(*a, **k): pass
def pedra_grande(*a, **k): pass
# ================= ILHA DA CACHOEIRA (tools/casa/cachoeira.py) =================
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
agua=M()   # camada da água (shader próprio no jogo)
agua2=M()  # a queda da borda, que desce até o infinito (camada própria para o jogo poder esconder)
agua3=M()  # o portal de chão da ilha da casa
_stub = (moita, tufos, pedra_grande); moita, tufos, pedra_grande = _orig_det
set_off(CASC_DX,0.0,CASC_DZ)
import cachoeira
POCAS = [(22.0, 40.0, 15.0, 12.0, 2.6)]   # cratera (igual a CRAT em ilha_nova.py)
RIO = [(22.0, 40.0), (22.0, 41.0)]   # sem rio na ilha do Meshy (so a lagoa da cratera)
CASC = cachoeira.CASC; CASC_CAM = []
moita, tufos, pedra_grande = _stub   # de volta ao chão liso da ilha da casa
# ================= A CASA (dois andares, em tools/casa/lar*.py) =================
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
set_dy(BASE)
import lar, lar_moveis as _LM0
_n_luz = len(_LM0.LUZES)
M.ROT = True; lar.construir(globals()); M.ROT = False
_LM0.LUZES[_n_luz:] = [(round(CASAC[0] - (z - 1.0), 2), y, round(CASAC[1] + x + 2.0, 2)) for x, y, z in _LM0.LUZES[_n_luz:]]

# ================= O REINO: pontes de arco-íris, cristais, estufa e observatório (tools/casa/reino.py) =================
set_dy(0.0)
import reino; reino.construir(globals())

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
    """CasaDados.kt: colisões, luzes, pontes e ilhas do reino (o jogo não precisa ler arquivo nenhum)"""
    import lar_base as LB, lar_moveis as LM
    # obstáculos da casa: x0, x1, z0, z1, andar, teto (o teto é a altura acima da qual a caixa não segura mais)
    rb = lambda a, b, c, d: (CASAC[0] - (d - 1.0), CASAC[0] - (c - 1.0), CASAC[1] + a + 2.0, CASAC[1] + b + 2.0)      # caixa x0,x1,z0,z1 girada 90 graus
    rc = lambda a, b, y0, y1, c, d: (CASAC[0] - (d - 1.0), CASAC[0] - (c - 1.0), y0, y1, CASAC[1] + a + 2.0, CASAC[1] + b + 2.0)   # sólido x0,x1,y0,y1,z0,z1
    obs = [(*rb(a, b, c, d), e, BASE + (6.2 if e else 2.8)) for a, b, c, d, e in LB.C.col]
    # paredes de fora (térreo): a porta da frente fica livre entre x=-1,15 e 1,15; chaminé por fora
    for b in ((-10.3,-10.0,-6.3,8.3),(6.0,6.3,-6.3,8.3),(-10.3,6.3,8.0,8.3),(-10.3,-1.15,-6.3,-6.0),(1.15,6.3,-6.3,-6.0),(6.3,7.7,1.1,3.5)):
        obs.append((*rb(*b), 0, BASE + 6.6))
    obs += [(round(a,2),round(b,2),round(c,2),round(d,2),e,round(t,2)) for a,b,c,d,e,t in COLX]
    # sólidos de câmera: paredes de fora, lajes, forro, telhado, chaminé + os de dentro (lar_interior), tudo BASE acima
    UPY, T0, T1 = 3.4, 3.1, 6.4
    cam = [(a, b, c + BASE, d + BASE, e, f) for a, b, c, d, e, f in (rc(*q) for q in LB.C.camw)]
    cam += [(a, b, c + BASE, d + BASE, e, f) for a, b, c, d, e, f in (rc(*q) for q in
            [(-10.3,-10.0,-.2,6.5,-6.3,8.3),(6.0,6.3,-.2,6.5,-6.3,8.3),(-10.3,6.3,-.2,6.5,8.0,8.3),
             (-10.3,-1.15,-.2,6.5,-6.3,-6.0),(1.15,6.3,-.2,6.5,-6.3,-6.0),(-1.15,1.15,2.55,6.5,-6.3,-6.0),
             (-10.0,3.9,T0,UPY,-6.0,8.0),(3.9,6.0,T0,UPY,-6.0,-1.9),(3.9,6.0,T0,UPY,2.0,8.0),
             (-10.3,6.3,-.4,0.0,-6.3,8.3),(-10.3,6.3,T1,6.6,-6.0,8.0),
             (-10.3,6.3,T0,UPY,-10.0,-6.3),(-10.8,6.8,6.6,8.4,-7.25,9.25),(6.3,7.7,-.2,10.4,1.1,3.5)])]
    cam += [(a+CASC_DX,b+CASC_DX,c,d,e+CASC_DZ,f+CASC_DZ) for a,b,c,d,e,f in CASC_CAM] + list(REINO_CAM)
    import biblioteca as BIB
    cam += list(BIB.D.cam)
    # luzes: as mais espalhadas, metade dentro da casa (dois andares) e metade pelo reino
    cand = sorted(set(LM.LUZES))
    dentro = [c for c in cand if -10.5 < c[2] - CASAC[1] - 2.0 < 6.5 and -6.5 < 1.0 + CASAC[0] - c[0] < 8.5 and c[1] > BASE - 1]
    fora = [c for c in cand if c not in dentro]
    def espalhar(pool, n, esc):
        pool = [c for c in pool if c not in esc]
        while pool and len([e for e in esc]) < n:
            melhor = max(pool, key=lambda c: min([math.dist((c[0], c[1]*2, c[2]), (e[0], e[1]*2, e[2])) for e in esc] or [1e9]))
            esc.append(melhor); pool.remove(melhor)
        return esc
    esc = espalhar(dentro, 8, [dentro[0]] if dentro else [])
    esc = espalhar(fora, 16, esc)
    esc += [c for c in BIB.luzes_forcadas()[:4] if c not in esc]
    kt = os.environ.get('CASA_KT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'java', 'com', 'skaterparkour', 'app', 'CasaDados.kt'))
    with open(kt, 'w', encoding='utf-8') as f:
        f.write('package com.skaterparkour.app\n\n/** GERADO por tools/casa/gen_casa.py: não editar à mão. */\nobject CasaDados {\n')
        f.write(cachoeira.kotlin_consts())
        f.write('    const val BASE = %.3ff\n' % BASE)
        f.write('    const val HCX = %.3ff\n    const val HCZ = %.3ff\n' % (CASA[0], CASA[1]))
        f.write(forma.kotlin('CASA', CASA)); f.write(forma.kotlin('CACH', cachoeira.CASC))
        f.write(reino.kotlin_consts())
        f.write(BIB.kotlin_consts())
        # v157: eixo da água do túnel e do canal (x, z, meia largura) para o jogo tratar tudo como uma água só (nado, fundo e limite)
        import ilha_rio as _RR
        _P = _RR.canal_pts(); _k = _RR._cruza(_P); _i0 = _RR.ZW0_I(); _kk = min(len(_P) - 1, _k + 8)
        _pts = [(_RR.XT, _RR.Z_JUNTA, _RR.RW), (_RR.XT, _P[_i0][1], _RR.RW)]
        _pts += [(_P[i][0], _P[i][1], _RR.meia_canal(i, _k)) for i in range(_i0 + 1, _kk + 1, 4)]
        f.write(_RR.kotlin_tunel())
        f.write('    val CANAL = floatArrayOf(' + ', '.join('%.3ff, %.3ff, %.3ff' % p for p in _pts) + ')\n')
        f.write('    /** x0, x1, z0, z1, andar (0 térreo/reino, 1 andar de cima), teto */\n    val OBS = floatArrayOf(\n')
        for i in range(0, len(obs), 2):
            f.write('        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff, %.0ff, %.2ff' % tuple(o) for o in obs[i:i+2]) + ',\n')
        f.write('    )\n    /** sólidos da câmera: x0, x1, y0, y1, z0, z1 (paredes, lajes, telhado, escada) */\n    val CAM = floatArrayOf(\n')
        for i in range(0, len(cam), 2):
            f.write('        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %.2ff' % tuple(o) for o in cam[i:i+2]) + ',\n')
        f.write('    )\n    /** x, y, z das luzes que o shader usa */\n    val LUZ = floatArrayOf(\n')
        for c in esc: f.write('        %.2ff, %.2ff, %.2ff,\n' % tuple(c))
        f.write('    )\n    /** lagoas da ilha da cachoeira: cx, cz, raio, profundidade, suavidade */\n    val POCAS = floatArrayOf(\n')
        for p in POCAS: f.write('        %.2ff, %.2ff, %.2ff, %.2ff, %.2ff,\n' % p)
        f.write('    )\n    /** rio (linha poligonal): x, z, x, z... */\n    val RIO = floatArrayOf(\n')
        for i in range(0, len(RIO), 4): f.write('        ' + ', '.join('%.3ff, %.3ff' % p for p in RIO[i:i+4]) + ',\n')
        f.write('    )\n}\n')
    print('obstáculos', len(obs), 'luzes', len(esc))

import biblioteca as _BIBAG
_BIBAG.finalizar(mundo)         # limpa o miolo e abre as portas depois de TUDO ter sido construído
_BIBAG.filtrar_agua(agua)     # v137: sem água dentro da biblioteca
if not os.environ.get("SEM_RIO"): import ilha_rio; ilha_rio.construir(globals())   # v151: a Ilha do Rio (atrás da plataforma da casa): rio, cachoeira, túnel sob a plataforma e canal
CAMADAS=[ceu,cbri,cometa,mundo,par,bri]+[cultura(t,f) for t in range(3) for f in range(2)]+[andar2,movel2,telhado,vidro,agua,agua2,agua3]
if __name__=="__main__":
    import pedra_bege
    raiz=os.environ.get('CASA_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','app','src','main','assets','g'))
    # Formato v120 (anti-crash de memória): geometria INDEXADA com vértice quantizado de 20 bytes
    # (pos float32x3 + normal int8x3+pad + cor/brilho uint8x4), deduplicando vértices iguais.
    # Antes: não-indexado, 40 bytes/vértice -> camada MUNDO ~99 MB de VBO (+ cópias no heap) e o
    # jogo fechava ao abrir o mapa. Agora MUNDO ~24 MB no total. Por camada:
    # int32 nvert, int32 nidx, vértices (20 B), índices uint32 little-endian.
    # v121: NUNCA nomear o asset *.gz: o aapt2 descompacta e guarda sem o .gz (casa.bin),
    # e o jogo procurava casa.bin.gz -> FileNotFoundException e crash ao entrar no mapa (v109-v120).
    # MUNDO mantém a mesma geometria e VBO; apenas ordena triângulos por células XZ de 16 m.
    # O trailer MCH1 guarda ranges do IBO e bounds conservadores para culling por frustum.
    mundo_chunks=[]
    with gzip_deterministico(os.path.join(raiz,'casa.binz'), compresslevel=6) as f:
        f.write(struct.pack('<i',len(CAMADAS)))
        for ci,m in enumerate(CAMADAS):
            partes=[np.array(m.v,'<f4').reshape(-1,10)]+[np.asarray(r,'<f4').reshape(-1,10) for r in m.raw]
            a=np.concatenate(partes) if len(partes)>1 else partes[0]
            n=len(a)
            ordem_mundo=None
            q=np.zeros((n,20),dtype=np.uint8)
            if n:
                q[:,:12]=a[:,:3].copy().view(np.uint8).reshape(n,12)
                q[:,12:15]=np.clip(np.round(a[:,3:6]*127),-127,127).astype(np.int8).view(np.uint8)
                q[:,16:20]=np.clip(np.round(a[:,6:10]*255),0,255).astype(np.uint8)
                if ci==3: pedra_bege.aplicar(q[:,16:20])   # escadas, cercas e paredes no bege do caminho
                uniq,inv=np.unique(q,axis=0,return_inverse=True)
                if ci==3:
                    tri=a.reshape(-1,3,10)
                    xyz=tri[:,:,:3]
                    centros=xyz.mean(axis=1)
                    celulas=np.floor(centros[:,[0,2]]/16.0).astype(np.int32)
                    _,grupo=np.unique(celulas,axis=0,return_inverse=True)
                    ordem_mundo=np.argsort(grupo,kind='mergesort')
                    contagens=np.bincount(grupo)
                    inicio=0
                    for quantidade in contagens:
                        ids=ordem_mundo[inicio:inicio+quantidade]
                        pontos=xyz[ids].reshape(-1,3)
                        minimo=pontos.min(axis=0)-1.5
                        maximo=pontos.max(axis=0)+1.5
                        mundo_chunks.append((inicio*3,int(quantidade)*3,*minimo.tolist(),*maximo.tolist()))
                        inicio+=int(quantidade)
            else:
                uniq,inv=q,np.zeros(0,dtype=np.int64)
            if ci>=16:
                # agua: a 'normal' carrega dados (fundo, impacto...) fora de [-1,1]; quantizar destruia.
                # formato 1 = float32x10 nao-indexado, como o AguaGfx sempre esperou
                f.write(struct.pack('<3i',n,0,1)); f.write(np.ascontiguousarray(a).tobytes())
            else:
                f.write(struct.pack('<3i',len(uniq),n,0))
                f.write(np.ascontiguousarray(uniq).tobytes())
                if ci==3 and ordem_mundo is not None:
                    indices=inv.reshape(-1,3)[ordem_mundo].reshape(-1)
                else:
                    indices=inv
                f.write(indices.astype('<u4').tobytes())
        f.write(b'MCH1')
        f.write(struct.pack('<I',len(mundo_chunks)))
        for chunk in mundo_chunks: f.write(struct.pack('<2i6f',*chunk))
    with open(os.path.join(raiz,'plataformas.bin'),'wb') as f:
        f.write(struct.pack('<i',len(reino.PLATAFORMAS)))
        for p in reino.PLATAFORMAS: f.write(struct.pack('<5f',*p))
    import balanco; balanco.salvar(raiz)
    import jardins; jardins.salvar(raiz)
    import praca; praca.salvar(raiz, M)             # peças móveis do telescópio do observatório
    exportar_kotlin()
    preservar.salvar(PRESERVADOS)
    print([(len(m.v)+sum(len(r) for r in m.raw))//3 for m in CAMADAS], os.path.getsize(os.path.join(raiz,'casa.binz')))
