"""Ilha da Casa: lago em meia-lua atrás da árvore, com cascata. Sólidos na camada 13, água na camada 17.
O contorno (CADEIA + ondulação) é o MESMO de app/.../Lago.kt."""
import numpy as np, math
import casabinz as cb

CADEIA = [(3,7.8,2.6),(8,7.6,3.5),(13.5,5.8,4.2),(19,3,4.8),(21,-3,4.6),(19,-9,4.4),(16.5,-14.5,3.8),(12,-17.6,3.4),(6,-18.6,3.0),(1,-17.8,2.2)]
BASE, NIVEL, FUNDO = 9.0, 8.7, 2.8
MORRO = (-1.7, -18.2)      # nascente: na ponta do braço esquerdo
CANAL = (20.0, -3.0, 3.6, 34.0, -4.0, 3.2)   # canal até a borda dos fundos
MAR = -3.0
def campo(x,z):
    r=(abs((x+1)/36)**2.3+abs((z+4)/23.5)**2.3)**(1/2.3)
    t=math.atan2(z+4,x+1)
    o=sum(.55/(i+1)**.7*math.sin(f*t+a) for i,(f,a) in enumerate(zip((2,3,4,6,9),(5.8109284,5.9600902,5.6071587,.5249489,3.7197070))))
    return 1.0 if r<.91 else (-1.0 if r>1.09 else (1-r)*21.15+o)
def borda_x(z):
    lo,hi = 20.0, 40.0
    for _ in range(30):
        m=(lo+hi)/2
        if campo(m,z)>0: lo=m
        else: hi=m
    return lo
PRACA = (-3.27, 6.73, 3.05)   # praça de pedra: centro e raio (fica inteira, na beira da prainha)
CAIXA = (-2.0, 40.0, -22.5, 13.0)
CAMINHO = [(-1.7,5.45),(-1.5,5.5),(3,6.6),(6.5,6.25),(10.5,4.75),(14,3.5),(17,3.9),(22,6.25),(24,7.4)]

def dist(x, z):
    d = 99.0
    for (ax,az,ar),(bx,bz,br) in zip(CADEIA, CADEIA[1:]):
        vx,vz = bx-ax, bz-az
        t = max(0.0, min(1.0, ((x-ax)*vx+(z-az)*vz)/(vx*vx+vz*vz)))
        d = min(d, math.hypot(x-ax-vx*t, z-az-vz*t) - (ar+(br-ar)*t))
    ax,az,ar,bx,bz,br = CANAL; vx,vz = bx-ax,bz-az
    t = max(0.0, min(1.0, ((x-ax)*vx+(z-az)*vz)/(vx*vx+vz*vz)))
    d = min(d, math.hypot(x-ax-vx*t, z-az-vz*t) - (ar+(br-ar)*t))
    d += .35*math.sin(1.3*x+.7*z) + .22*math.sin(2.1*z-.9*x)
    # o lago começa na linha marcada: do lado do caminho é só gramado
    if z > -2: d = max(d, 5.35 - .144*(z-4) - x + .12*math.sin(2.3*z))
    return d

def chao(x, z):
    k = max(0.0, min(1.0, -dist(x,z)/2.4)); f = FUNDO*k*k*(3-2*k)
    if x > 23: f = min(f, .45 + max(0.0, 29.0-x)*.5)   # raso no lábio da cachoeira
    return BASE - f

def raio_borda(t):
    lo,hi = 5.0, 40.0
    for _ in range(30):
        m=(lo+hi)/2
        if campo(-1+m*math.cos(t), -4+m*math.sin(t))>0: lo=m
        else: hi=m
    return lo

def falesia(tri, pedra, rng):
    """paredão da ilha: nasce na borda do gramado e entra no mar"""
    perfil = [(8.98,1.0),(8.35,1.014),(7.6,.972),(6.3,.988),(5.0,.948),(3.6,.97),(2.2,.945),(.8,.975),(-.6,.985),(-1.8,1.015),(-3.0,1.045),(-4.6,1.08)]
    cores = [0x6f9a45,0x8a8378,0x9a8f86,0x7f766f,0x8f857d,0x6f6a6c,0x7c7478,0x5f5d68,0x55566a,0x474c64,0x3a425c]
    N = 200
    col = np.repeat(rng.uniform(-.55,.55,N//4+1),4)[:N]      # colunas de rocha
    R = [raio_borda(math.tau*i/N) for i in range(N)]
    def queda(i):
        t=math.tau*i/N; x,z = -1+R[i]*math.cos(t), -4+R[i]*math.sin(t)
        return x>20 and abs(z+4)<7
    V=[]
    for i in range(N):
        t=math.tau*i/N; c,sn=math.cos(t),math.sin(t); boca=queda(i)
        topo=min(8.98, chao(-1+(R[i]-.05)*c, -4+(R[i]-.05)*sn)-.04)
        linha=[]
        for j,(y,f) in enumerate(perfil):
            r=R[i]*f
            if j>1: r+=col[i]+rng.uniform(-.3,.3); y+=rng.uniform(-.35,.35)
            if boca: r=min(r,R[i]*.99)
            if j==0: r=R[i]-.02
            y=min(y, topo-j*.03) if j else topo
            linha.append((-1+r*c, y, -4+r*sn))
        V.append(linha)
    def tom(rgb,k): return sum(min(255,int(((rgb>>s)&255)*k))<<s for s in (16,8,0))
    for i in range(N):
        a,b = V[i], V[(i+1)%N]
        for j in range(len(perfil)-1):
            q = (a[j],b[j],b[j+1],a[j+1])
            k1,k2 = rng.uniform(.86,1.12,2)
            tri(q[0],q[1],q[2],tom(cores[j],k1),28); tri(q[0],q[2],q[3],tom(cores[j],k2),28)
    def ponto(i,y,fora):
        t=math.tau*i/N; l=V[i]
        for p0,p1 in zip(l,l[1:]):
            if p0[1]>=y>=p1[1]: break
        u=(p0[1]-y)/max(1e-6,p0[1]-p1[1])
        x,z = p0[0]+(p1[0]-p0[0])*u, p0[2]+(p1[2]-p0[2])*u
        return np.array((x+fora*math.cos(t),y,z+fora*math.sin(t))), np.array((-math.sin(t),0,math.cos(t))), np.array((math.cos(t),0,math.sin(t)))
    # cipós floridos caindo da borda
    for i in range(N):
        if queda(i) or rng.random()>.6: continue
        for _ in range(int(rng.integers(1,4))):
            p,lado,fora = ponto(i, 8.3, rng.uniform(.12,.4)); p=p+lado*rng.uniform(-.4,.4)
            h=rng.uniform(.7,3.4); w=rng.uniform(.08,.16)
            tri(p-lado*w+(0,.55,0), p+lado*w+(0,.55,0), p+fora*.25-(0,h,0), [0x4f8a3c,0x66a648,0x3f7438][rng.integers(3)], 0)
            for k in range(int(h*2)):
                u=rng.uniform(.1,.9); c=p+fora*(.25*u+.08)+lado*rng.uniform(-.15,.15)-(0,h*u,0)
                tri(c-lado*.11,c+(0,.11,0),c+lado*.11,[0xff9fd0,0xffd0ea,0xc9a0ff,0x80c050,0x80c050][rng.integers(5)],90)
    # cristais brilhando nas fendas
    for n in range(46):
        i=int(rng.integers(N))
        if queda(i): continue
        p,lado,fora = ponto(i, rng.uniform(-1.5,6.5), .1); rgb=[0x66f2ff,0xc08cff,0xff8ee0][n%3]
        for k in range(5):
            base=p+lado*rng.uniform(-.5,.5)+(0,rng.uniform(-.3,.3),0)
            ponta=base+fora*rng.uniform(.4,1.3)+lado*rng.uniform(-.4,.4)+(0,rng.uniform(-.3,1.0),0)
            w=rng.uniform(.1,.24); q=(base+lado*w, base+(0,w,0), base-lado*w, base-(0,w,0))
            for e in range(4): tri(q[e],q[(e+1)%4],ponta,rgb,217)
    # patamares com arbustos floridos
    for n in range(26):
        i=int(rng.integers(N))
        if queda(i): continue
        y=rng.uniform(1.5,6.5); p,lado,fora = ponto(i,y,.35)
        pedra(p[0],y,p[2],1.0,.35,1.0,0x8a8378)
        for k in range(6):
            c=p+lado*rng.uniform(-.5,.5)+fora*rng.uniform(0,.45)+(0,rng.uniform(.35,.8),0)
            pedra(c[0],c[1],c[2],.33,.3,.33,[0x5f9e3c,0x74b047,0xff9fd0 if n%2 else 0xc9a0ff][rng.integers(3)],5)
    # pedras grandes onde o mar bate
    for i in range(0,N,2):
        if queda(i): continue
        p,lado,fora = ponto(i, MAR+.2, rng.uniform(.2,1.8)); s=rng.uniform(.5,1.6) if rng.random()<.9 else 2.4
        pedra(p[0],MAR+s*.15,p[2],s,s*rng.uniform(.6,1.1),s,[0x55566a,0x474c64,0x6a6672][rng.integers(3)])

def nascente(tri, pedra, rng, agua):
    """nascente mágica: anel de pedra com runas, espelho d'água encantado, taça, cristal flutuante e luzes"""
    mx,mz = MORRO; cx,cy = mx-.2, 11.55
    V = np.array
    def bloco(a0,a1,r0,r1,x0,x1,rgb,m=28):
        def p(x,a,r): return (x, cy+r*math.sin(a), mz+r*math.cos(a))
        k=[p(x,a,r) for x in (x0,x1) for a,r in ((a0,r0),(a1,r0),(a1,r1),(a0,r1))]
        for f in ((0,1,2,3),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)):
            tri(k[f[0]],k[f[1]],k[f[2]],rgb,m); tri(k[f[0]],k[f[2]],k[f[3]],rgb,m)
    # anel em forma de lua, com runas acesas
    for i in range(24):
        a0=math.tau*i/24+.015; a1=math.tau*(i+1)/24-.015
        bloco(a0,a1,1.45,2.0,cx-.3,cx+.3,[0xd8d2e4,0xc4bdd6,0xe6e0ee][i%3])
        bloco(a0,a1,1.43,1.52,cx+.28,cx+.38,0x9ff6ff,217)
        if i%2==0:
            am=(a0+a1)/2
            bloco(am-.035,am+.035,1.65,1.88,cx+.29,cx+.34,0x8fe8ff,217)
    # pontas de cristal em volta do alto do anel
    for k,a in enumerate(np.linspace(.35,math.pi-.35,7)):
        h=1.0 if k==3 else .7 if k in (1,5) else .45
        d=V((0,math.sin(a),math.cos(a))); l=V((0,math.cos(a),-math.sin(a)))
        b=V((cx,cy,mz))+d*1.95; q=(b+l*.16,b+(.16,0,0),b-l*.16,b-(.16,0,0))
        for e in range(4): tri(q[e],q[(e+1)%4],b+d*h,0xc08cff if k%2 else 0x66f2ff,217)
    # espelho mágico girando dentro do anel (tipo 0.4 do AguaGfx)
    for i in range(32):
        a,b = math.tau*i/32, math.tau*(i+1)/32
        for u,v in ((0,0),(math.cos(a),math.sin(a)),(math.cos(b),math.sin(b))):
            agua.append((cx+.05, cy+1.45*v, mz-1.45*u, u,v,0, .5,.5,0,.4))
    # taça de pedra em pétalas
    bx,bz = mx+.75, mz
    for i in range(16):
        a,b = math.tau*i/16, math.tau*(i+1)/16; m=(a+b)/2
        def p(t,r,y): return (bx+r*math.cos(t), y, bz+r*math.sin(t))
        rgb=0xd8d2e4 if i%2 else 0xc4bdd6
        for q in ((p(a,.55,9.0),p(b,.55,9.0),p(b,1.15,9.72),p(a,1.15,9.72)),(p(a,1.15,9.72),p(b,1.15,9.72),p(b,.98,9.78),p(a,.98,9.78))):
            tri(q[0],q[1],q[2],rgb,28); tri(q[0],q[2],q[3],rgb,28)
        tri(p(a,1.12,9.72),p(b,1.12,9.72),p(m,1.45,10.05),rgb,28)
        for t,r in ((a,0),(a,1.0),(b,1.0)):
            x,y,z=p(t,r,9.7); agua.append((x,y,z, .9, 3.0+r*3,0, .5,.5,0,0))
    # véus d'água: do espelho para a taça e da taça para o lago
    def veu(pontos, larg):
        v=0.0
        for (xa,ya),(xb,yb) in zip(pontos,pontos[1:]):
            vb=v+math.hypot(xb-xa,yb-ya)
            for s0,s1 in ((-1,-.33),(-.33,.33),(.33,1)):
                def p(x,y,s,vv): return (x,y,mz+s*larg, s,vv, 0.0, larg/4,0,0,.2)
                a,b,c,d = p(xa,ya,s0,v), p(xa,ya,s1,v), p(xb,yb,s1,vb), p(xb,yb,s0,vb)
                agua.extend([a,b,c,a,c,d])
            v=vb
    veu([(cx+.1,10.35),(cx+.45,10.2),(cx+.65,9.95),(cx+.75,9.72)], .55)
    veu([(mx+1.75,9.74),(mx+2.15,9.62),(mx+2.45,9.25),(mx+2.65,NIVEL)], .7)
    # base: pedras com musgo, cristais e cogumelos luminosos
    for dx,dz,s in ((-.7,-1.7,.85),(-.7,1.7,.85),(-1.0,-.8,.7),(-1.0,.8,.7),(.2,-2.5,.55),(.2,2.5,.55),(-.2,-3.1,.35),(-.2,3.1,.35)):
        pedra(mx+dx,9+s*.45,mz+dz,s,s*.85,s,0x8d8a9c); pedra(mx+dx,9+s*1.05,mz+dz,s*.7,s*.25,s*.7,0x6fae4c,5)
    for lado in (-1,1):
        for k in range(7):
            b=V((mx+rng.uniform(-.3,.6), 9.0, mz+lado*rng.uniform(1.7,2.8)))
            tip=b+V((rng.uniform(-.3,.3), rng.uniform(.6,1.6), lado*rng.uniform(0,.5)))
            q=(b+(.13,0,0),b+(0,0,.13),b-(.13,0,0),b-(0,0,.13))
            for e in range(4): tri(q[e],q[(e+1)%4],tip,[0x66f2ff,0xc08cff,0xff8ee0][k%3],217)
        for k in range(5):
            x,z,h = mx+rng.uniform(.8,1.8), mz+lado*rng.uniform(1.5,2.6), rng.uniform(.18,.4)
            pedra(x,9+h/2,z,.04,h/2,.04,0xf2ead8,0); pedra(x,9+h,z,.16,.08,.16,[0x9ff6ff,0xd6a8ff][k%2],217)
    # cristal grande flutuando acima, com pedrinhas de luz em volta
    top,bot = V((cx,15.1,mz)), V((cx,13.75,mz))
    q=[V((cx+.45*math.cos(a),14.4,mz+.45*math.sin(a))) for a in np.arange(6)*math.tau/6]
    for e in range(6):
        for tip in (top,bot): tri(q[e],q[(e+1)%6],tip,0x8ff4ff if e%2 else 0xc9a0ff,217)
    for k in range(9):
        a=k*math.tau/9
        pedra(cx+1.1*math.cos(a),14.4+.3*math.sin(a*3),mz+1.1*math.sin(a),.08,.14,.08,[0x8ff4ff,0xffb8ea,0xfff3a0][k%3],232)
    # faíscas em espiral (0.8) e facho de luz (0.9)
    for i in range(46):
        x,z = mx+.75, mz; f,rr,an = rng.random(), rng.uniform(.3,1.4), rng.uniform(0,6.3)
        s=rng.uniform(.03,.06)
        for dy,dz in ((s,0),(-s,-s),(-s,s)):
            agua.append((x,9.8+dy,z+dz, f,rr,an, .5,.5,0,.8))
    for i in range(20):
        a,b = math.tau*i/20, math.tau*(i+1)/20
        def p(t,h): return (cx+(.32+.25*h)*math.cos(t), 14.6+3.2*h, mz+(.32+.25*h)*math.sin(t), t/math.tau,h,.8, .5,.5,0,.9)
        agua.extend([p(a,0),p(b,0),p(b,1),p(a,0),p(b,1),p(a,1)])

def construir_lago(layers):
    rng = np.random.default_rng(7)
    P, N, C = [], [], []
    def cor(rgb, a): return ((rgb>>16)&255, (rgb>>8)&255, rgb&255, a)
    def tri(a, b, c, rgb, m=0, cima=False):
        a,b,c = (np.array(v,float) for v in (a,b,c))
        n = np.cross(b-a, c-a); l = np.linalg.norm(n)
        if l < 1e-9: return
        n /= l
        if cima and n[1] < 0: n = -n
        P.extend([a,b,c]); N.extend([n]*3); C.extend([cor(rgb,m)]*3)
    def tom(rgb, k):
        return sum(min(255, int(((rgb>>s)&255)*k)) << s for s in (16,8,0))
    def pedra(x,y,z,rx,ry,rz,rgb,m=28):   # 28 = textura de pedra, parada (8 é o código de folha caindo no shader)
        t = (1+5**.5)/2
        v = np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float)
        v /= np.linalg.norm(v[0]); v *= (1 + rng.uniform(-.28,.2,(12,1)))
        an = rng.uniform(0,6.3); co,si = math.cos(an), math.sin(an)
        v = np.stack([v[:,0]*co-v[:,2]*si, v[:,1], v[:,0]*si+v[:,2]*co],1)*(rx,ry,rz) + (x,y,z)
        for f in [(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]:
            a,b,c = v[list(f)]
            if np.dot(np.cross(b-a,c-a), a+b+c-3*np.array((x,y,z))) < 0: b,c = c,b
            tri(a,b,c,tom(rgb,rng.uniform(.93,1.07)),m)
    def recortar(poly, f, lim):
        out = []
        for i,a in enumerate(poly):
            b = poly[(i+1)%len(poly)]; fa,fb = f(*a)-lim, f(*b)-lim
            if fa <= 0: out.append(a)
            if (fa<=0) != (fb<=0):
                t = fa/(fa-fb); out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
        return out
    def grade(passo, x0,x1,z0,z1):
        for x in np.arange(x0,x1,passo):
            for z in np.arange(z0,z1,passo):
                yield [(x,z),(x+passo,z),(x+passo,z+passo),(x,z+passo)]
    X0,X1,Z0,Z1 = CAIXA
    px,pz,pr = PRACA
    na_praca = lambda x,z,f=.2: math.hypot(x-px, z-pz) < pr+f
    # meio-fio onde o antigo caminho saía da praça, com o mesmo tom de pedra do resto
    for a in np.linspace(-.98, -.24, 6):
        pedra(px+pr*math.cos(a), 9.05, pz+pr*math.sin(a), .23,.1,.23, 0x626769, 28)
    agua = []
    imp = (MORRO[0]+2.7, MORRO[1])
    for q in grade(.4, X0,X1,Z0,Z1):
        ds = [dist(*p) for p in q]
        if min(ds) > .9: continue
        cx,cz = q[0][0]+.2, q[0][1]+.2
        # fundo: areia clara na margem, pedra azul-esverdeada no fundo
        fora = lambda x,z: -campo(x,z)
        q0 = q; q = recortar(q, fora, 0.0)
        if len(q) < 3: continue
        p = recortar(q, dist, 0.0)
        if len(p) >= 3:
            k = BASE - chao(cx,cz)
            rgb, m = (0xd9c48f,0) if k < .7 else (0xb3a67e,0) if k < 1.4 else (0x74877c,28) if k < 2.3 else (0x566f74,28)
            rgb = tom(rgb, rng.uniform(.95,1.05))
            v = [(x, chao(x,z), z) for x,z in p]
            for i in range(1,len(v)-1): tri(v[0],v[i],v[i+1],rgb,m,True)
        # margem: faixa de areia e depois grama (cobre o recorte do gramado antigo)
        for lo,hi,rgb,m,y in ((0.0,.3,0xcdb884,0,9.006),(.3,.85,0x80c050,5,9.004)):
            p = recortar(recortar(q, dist, hi), lambda x,z: -dist(x,z), -lo)
            v = [(x,y,z) for x,z in p]
            for i in range(1,len(v)-1): tri(v[0],v[i],v[i+1],rgb,m,True)
        p = recortar(q, dist, .08)
        for i in range(1,len(p)-1):
            for x,z in (p[0],p[i],p[i+1]):
                agua.append((x,NIVEL,z, max(0.0,NIVEL-chao(x,z)), math.hypot(x-imp[0],z-imp[1]),0, .5,.5,0,0))
    # gramado onde passava o caminho leste
    def dcam(x,z):
        d = 99
        for (ax,az),(bx,bz) in zip(CAMINHO,CAMINHO[1:]):
            vx,vz=bx-ax,bz-az; t=max(0,min(1,((x-ax)*vx+(z-az)*vz)/(vx*vx+vz*vz)))
            d=min(d,math.hypot(x-ax-vx*t,z-az-vz*t))
        return d
    for q in grade(.4, -2.0, 27.0, 0.6, 11.6):
        cx,cz = q[0][0]+.2, q[0][1]+.2
        if dcam(cx,cz) > 3.8 or dist(cx,cz) < .6 or cx < -1.9: continue
        v=[(x,9.005,z) for x,z in q]
        tri(v[0],v[1],v[2],0x80c050,5,True); tri(v[0],v[2],v[3],0x80c050,5,True)
        if rng.random() < .09 and not (cx < 2.0 and dcam(cx,cz) < 1.7):
            x,z = cx+rng.uniform(-.2,.2), cz+rng.uniform(-.2,.2)
            tri((x-.02,9,z),(x+.02,9,z),(x,9.2,z),0x4f9a3a,18)
            pedra(x,9.21,z,.06,.035,.06,[0xfff0f6,0xffd24a,0xc9a0ff,0x9fe4ff][rng.integers(4)],0)
    # contorno: pedras ao longo da margem, com uma prainha virada para a praça
    borda = []
    for x in np.arange(X0,X1,.12):
        for z in np.arange(Z0,Z1,.12):
            if abs(dist(x,z)) < .07 and all(math.hypot(x-a,z-b) > .62 for a,b in borda): borda.append((x,z))
    for x,z in borda:
        if campo(x,z) < .6: continue
        if math.hypot(x-5.2,z-7.5) < 3.4:
            for _ in range(5):
                a,b = x+rng.uniform(-.5,.5), z+rng.uniform(-.5,.5)
                if not na_praca(a,b): pedra(a,9.02,b,.09,.05,.09,0xe8dcc0,0)
            continue
        if na_praca(x,z,.3): continue
        s = rng.uniform(.26,.46) * (1.8 if rng.random() < .08 else 1)
        pedra(x, 8.93, z, s, s*rng.uniform(.6,.85), s, [0x8b9297,0x767f86,0x9aa0a0,0x848a86][rng.integers(4)])
    def sorteio(n, lo, hi):
        out=[]
        for _ in range(20000):
            x,z = rng.uniform(X0,X1), rng.uniform(Z0,Z1)
            if campo(x,z) > .7 and lo < dist(x,z) < hi and not na_praca(x,z,.5) and math.hypot(x-imp[0],z-imp[1])>2.2 and all(math.hypot(x-a,z-b)>.8 for a,b in out):
                out.append((x,z))
                if len(out)==n: break
        return out
    # juncos e taboas na beirada
    for x,z in sorteio(38, -.7, -.15):
        for i in range(int(rng.integers(5,9))):
            a,b = x+rng.uniform(-.3,.3), z+rng.uniform(-.3,.3); h = rng.uniform(9.1,9.75); y=chao(a,b)
            lx,lz = rng.uniform(-.12,.12), rng.uniform(-.12,.12)
            tri((a-.035,y,b),(a+.035,y,b),(a+lx,h,b+lz),0x5f9e3c,18)
            tri((a,y,b-.035),(a,y,b+.035),(a+lx,h,b+lz),0x74b047,18)
            if i == 0: pedra(a+lx*.8,h-.16,b+lz*.8,.05,.17,.05,0x7a4a2a,0)
    # vitórias-régias e lótus
    for i,(x,z) in enumerate(sorteio(34, -2.6, -.9)):
        r = rng.uniform(.24,.46); a0 = rng.uniform(0,6.3); y = NIVEL+.045
        for k in range(11):
            a=a0+k*.52; b=a+.52
            tri((x,y+.008,z),(x+r*math.cos(a),y,z+r*math.sin(a)),(x+r*math.cos(b),y,z+r*math.sin(b)),0x3f8f4a if i%2 else 0x57a552,0,True)
        if i % 3 == 0:
            for camada,(rr,h,rgb) in enumerate(((.24,.07,0xff8fc8),(.16,.14,0xffc4e2))):
                for k in range(8):
                    a=k*.785+camada*.39
                    tri((x+.07*math.cos(a-.5),y+.02,z+.07*math.sin(a-.5)),(x+.07*math.cos(a+.5),y+.02,z+.07*math.sin(a+.5)),(x+rr*math.cos(a),y+.02+h,z+rr*math.sin(a)),rgb,90,True)
            pedra(x,y+.1,z,.05,.04,.05,0xffd84a,217)
    # no fundo: plantas, pedregulhos e cristais que brilham
    for x,z in sorteio(70, -5.0, -1.2):
        y = chao(x,z)
        for _ in range(5):
            a,b=x+rng.uniform(-.25,.25), z+rng.uniform(-.25,.25); h=rng.uniform(.35,1.0)
            tri((a-.06,y,b),(a+.06,y,b),(a+rng.uniform(-.2,.2),y+h,b+rng.uniform(-.2,.2)),[0x2f8f6a,0x3aa57a,0x6a9a3a][rng.integers(3)],36)
    for x,z in sorteio(45, -5.0, -.6):
        s=rng.uniform(.15,.5); pedra(x,chao(x,z)+s*.3,z,s,s*.6,s,0x6f7e80)
    for x,z in sorteio(16, -5.0, -1.8):
        y=chao(x,z); rgb=[0x66f2ff,0xc08cff,0xff8ee0][rng.integers(3)]
        for _ in range(3):
            a,b=x+rng.uniform(-.2,.2), z+rng.uniform(-.2,.2); pedra(a,y+.18,b,.07,rng.uniform(.22,.45),.07,rgb,217)
    nascente(tri, pedra, rng, agua)
    # vaga-lumes sobre a água
    for x,z in sorteio(40, -4.0, .6):
        pedra(x,rng.uniform(9.2,10.6),z,.025,.025,.025,[0xfff3a0,0xa8f8ff,0xffb8ea][rng.integers(3)],232)

    # cachoeira gigante: a água atravessa o lábio e despenca até o mar
    zs = [z for z in np.arange(-9.5, 1.5, .1) if dist(borda_x(z)-.15, z) < .05]
    za, zb = float(min(zs)), float(max(zs)); meia = (zb-za)/2
    NS, NQ = 10, 18
    for tipo, fora in ((.2, 0.0), (.3, .45)):
        for i in range(NS):
            def p(j, k):
                z = za + (zb-za)*k/NS; s = 2*k/NS-1; t = j/NQ
                x = borda_x(z) - .25 + (3.0+fora)*math.sqrt(t)
                y = NIVEL + .02 - (NIVEL-MAR)*t
                return (x, y, z + s*1.2*t, s, t*16.0, 1.0 if t > .9 else 0.0, min(1.0, meia/8), 0, 0, tipo)
            for j in range(NQ):
                j0, j1 = j, j+1
                a,b,c,d = p(j0,i), p(j0,i+1), p(j1,i+1), p(j1,i)
                agua.extend([a,b,c,a,c,d])
    for z in (za-.55, zb+.55):
        for k in range(3): pedra(borda_x(z)-.7-k*.55, 9.05+(.35 if k==0 else 0), z, .7-k*.12, .65-k*.14, .7-k*.12, 0x767f86)
    falesia(tri, pedra, rng)

    M = layers[13]; novo = np.zeros(len(P), cb.VDT)
    novo['p']=np.array(P); novo['n']=np.clip(np.round(np.array(N)*127),-127,127); novo['c']=np.array(C)
    vbo = M.vbo + novo.tobytes(); nv = len(vbo)//20
    M.ibo = M.ibo + np.arange(M.nv, nv, dtype='<u4').tobytes(); M.n += len(P); M.vbo = vbo; M.nv = nv
    A = layers[17]; assert A.nv == 0, 'camada 17 deveria estar vazia'
    A.fmt = 1; A.vbo = np.array(agua,'<f4').tobytes(); A.nv = len(agua); A.n = 0; A.ibo = b''
    print(f'lago: {len(P)//3} triângulos, água {len(agua)//3}, pedras na margem {len(borda)}')
