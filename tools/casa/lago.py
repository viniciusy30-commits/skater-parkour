"""Ilha da Casa: lago em meia-lua atrás da árvore, com cascata. Sólidos na camada 13, água na camada 17.
O contorno (CADEIA + ondulação) é o MESMO de app/.../Lago.kt."""
import numpy as np, math
import casabinz as cb

CADEIA = [(3,7.8,2.6),(8,7.6,3.5),(13.5,5.8,4.2),(19,3,4.8),(21,-3,4.6),(19,-9,4.4),(16.5,-14.5,3.8),(12,-17.6,3.4),(6,-18.6,3.0),(1,-17.8,2.2)]
BASE, NIVEL, FUNDO = 9.0, 8.7, 2.8
MORRO = (-1.7, -18.2)      # nascente: na ponta do braço esquerdo
CANAL = (20.0, -3.0, 3.6, 34.0, -4.0, 3.2)   # canal até a borda dos fundos
PONTE = (27.0, 1.1, -10.2, 2.2, 1.3)   # ponte em arco: x, meia largura, z inicial, z final, altura
MAR = -26.0
def campo(x,z):
    r=(abs((x+1)/32)**2.3+abs((z+4)/20.5)**2.3)**(1/2.3)
    t=math.atan2(z+4,x+1)
    o=sum(.55/(i+1)**.7*math.sin(f*t+a) for i,(f,a) in enumerate(zip((2,3,4,6,9),(5.8109284,5.9600902,5.6071587,.5249489,3.7197070))))
    return 1.0 if r<.91 else (-1.0 if r>1.09 else (1-r)*18.45+o)
def borda_x(z):
    lo,hi = 20.0, 36.0
    for _ in range(30):
        m=(lo+hi)/2
        if campo(m,z)>0: lo=m
        else: hi=m
    return lo
def ponte_y(z):
    a,b,h = PONTE[2], PONTE[3], PONTE[4]; return BASE + h*math.sin(math.pi*(z-a)/(b-a))
PRACA = (-3.27, 6.73, 3.05)   # praça de pedra: centro e raio (fica inteira, na beira da prainha)
CAIXA = (-2.0, 34.0, -22.5, 13.0)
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
    # morro de pedra da cascata
    mx,mz = MORRO
    for dx,dy,dz,rx,ry,rz in ((0,.5,0,1.5,1.2,1.9),(.3,1.6,0,1.2,1.0,1.4),(-.5,2.3,0,1.0,.55,1.1),(.2,.3,-1.7,1.0,.9,.9),(.1,.3,1.7,1.1,.8,.9),(.6,2.5,-.8,.7,.8,.6),(.5,2.4,.9,.65,.7,.6),(-1.3,.2,1.2,.7,.5,.7),(-1.3,.2,-1.3,.8,.6,.7)):
        pedra(mx-dx,9+dy,mz+dz,rx,ry,rz,0x7d858c)
    for dx,dy,dz in ((.6,3.3,-.8),(.5,3.1,.9),(.9,2.7,0)):
        for _ in range(3): pedra(mx-dx+rng.uniform(-.2,.2),9+dy,mz+dz+rng.uniform(-.2,.2),.12,rng.uniform(.35,.6),.12,0x8fe8ff,217)
    # vaga-lumes sobre a água
    for x,z in sorteio(40, -4.0, .6):
        pedra(x,rng.uniform(9.2,10.6),z,.025,.025,.025,[0xfff3a0,0xa8f8ff,0xffb8ea][rng.integers(3)],232)

    # cascata: fita de água do alto do morro até a lagoa (formato de queda do AguaGfx, k = 0.2)
    perfil = [(mx+a,b) for a,b in ((1.0,11.95),(1.5,11.8),(1.85,11.25),(2.15,10.4),(2.45,9.5),(2.65,NIVEL))]
    v = 0.0
    for (xa,ya),(xb,yb) in zip(perfil,perfil[1:]):
        vb = v + math.hypot(xb-xa,yb-ya)
        for s0,s1 in ((-1,-.33),(-.33,.33),(.33,1)):
            def p(x,y,s,vv): return (x,y,mz+s*.75, s,vv, 1.0 if y < 9.0 else 0.0, 1.5/8,0,0,.2)
            a,b,c,d = p(xa,ya,s0,v), p(xa,ya,s1,v), p(xb,yb,s1,vb), p(xb,yb,s0,vb)
            agua.extend([a,b,c,a,c,d])
        v = vb

    # cachoeira gigante: a água atravessa o lábio e despenca até o mar
    zs = [z for z in np.arange(-9.5, 1.5, .1) if dist(borda_x(z)-.15, z) < .05]
    za, zb = float(min(zs)), float(max(zs)); meia = (zb-za)/2
    NS, NQ = 10, 22
    for tipo, fora in ((.2, 0.0), (.3, .45)):
        for i in range(NS):
            def p(j, k):
                z = za + (zb-za)*k/NS; s = 2*k/NS-1; t = j/NQ
                x = borda_x(z) - .25 + (4.2+fora)*math.sqrt(t)
                y = NIVEL + .02 - (NIVEL-MAR)*t
                return (x, y, z + s*1.2*t, s, t*44.0, 1.0 if t > .9 else 0.0, min(1.0, meia/8), 0, 0, tipo)
            for j in range(NQ):
                j0, j1 = j, j+1
                a,b,c,d = p(j0,i), p(j0,i+1), p(j1,i+1), p(j1,i)
                agua.extend([a,b,c,a,c,d])
    # parede de pedra sob o lábio (fecha o corte na beira da ilha)
    for z in np.arange(za-.4, zb+.4, .4):
        z1 = z+.4; xa, xb = borda_x(z)-.2, borda_x(z1)-.2
        ya, yb = chao(xa,z), chao(xb,z1)
        tri((xa,ya,z),(xb,yb,z1),(xb,5.4,z1),0x60686c,28); tri((xa,ya,z),(xb,5.4,z1),(xa,5.4,z),0x60686c,28)
    for z in (za-.55, zb+.55):
        for k in range(3): pedra(borda_x(z)-.7-k*.55, 9.05+(.35 if k==0 else 0), z, .7-k*.12, .65-k*.14, .7-k*.12, 0x767f86)
    # ponte de pedra em arco sobre o canal
    bx, bw, b0, b1, bh = PONTE
    n = 22
    for i in range(n):
        z0, z1 = b0+(b1-b0)*i/n, b0+(b1-b0)*(i+1)/n
        y0, y1 = ponte_y(z0)+.02, ponte_y(z1)+.02
        def quad(a,b,c,d,rgb): tri(a,b,c,rgb,28); tri(a,c,d,rgb,28)
        quad((bx-bw,y0,z0),(bx+bw,y0,z0),(bx+bw,y1,z1),(bx-bw,y1,z1), 0x555a5c)
        g = .04
        for l in range(3):
            u0 = bx-bw+.12 + l*(2*bw-.24)/3 + g; u1 = bx-bw+.12 + (l+1)*(2*bw-.24)/3 - g
            quad((u0,y0+.015,z0+g),(u1,y0+.015,z0+g),(u1,y1+.015,z1-g),(u0,y1+.015,z1-g), [0x868c8e,0x969c9d,0x7f8586][(i+l)%3])
        quad((bx-bw,y0-.34,z0),(bx+bw,y0-.34,z0),(bx+bw,y1-.34,z1),(bx-bw,y1-.34,z1), 0x60686c)
        for sx in (bx-bw, bx+bw):
            quad((sx,y0-.34,z0),(sx,y0,z0),(sx,y1,z1),(sx,y1-.34,z1), 0x697176)
            pedra(sx, (y0+y1)/2+.12, (z0+z1)/2, .17, .16, .3, 0x626769, 28)
            if i % 7 == 3: pedra(sx, (y0+y1)/2+.55, (z0+z1)/2, .12, .16, .12, 0x8fe8ff, 217)

    M = layers[13]; novo = np.zeros(len(P), cb.VDT)
    novo['p']=np.array(P); novo['n']=np.clip(np.round(np.array(N)*127),-127,127); novo['c']=np.array(C)
    vbo = M.vbo + novo.tobytes(); nv = len(vbo)//20
    M.ibo = M.ibo + np.arange(M.nv, nv, dtype='<u4').tobytes(); M.n += len(P); M.vbo = vbo; M.nv = nv
    A = layers[17]; assert A.nv == 0, 'camada 17 deveria estar vazia'
    A.fmt = 1; A.vbo = np.array(agua,'<f4').tobytes(); A.nv = len(agua); A.n = 0; A.ibo = b''
    print(f'lago: {len(P)//3} triângulos, água {len(agua)//3}, pedras na margem {len(borda)}')
