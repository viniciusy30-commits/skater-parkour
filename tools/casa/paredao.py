"""Paredão atrás da nascente: rocha, cachoeira, portal no alto e escada. Mesmos números em Paredao.kt."""
import math
import numpy as np

def paredao(tri, pedra, rng, agua):
    Y, T, MX = 9.0, 14.0, -1.7
    X0, X1, Z0, Z1 = -13.0, 10.0, -26.0, -20.0
    ROCHA = [0x6a6672, 0x55566a, 0x7a7480, 0x625e6c]
    def quad(a,b,c,d,rgb,m=28): tri(a,b,c,rgb,m); tri(a,c,d,rgb,m)
    def cubo(x0,x1,y0,y1,z0,z1,rgb,m=28):
        v=[(x,y,z) for y in (y0,y1) for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
        for f in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)): quad(*[v[i] for i in f],rgb,m)
    # corpo, gramado e relevo de pedra
    cubo(X0,X1,Y-3,T-.04,Z0,Z1-.35,0x55566a)
    quad((X0,T,Z0),(X1,T,Z0),(X1,T,Z1),(X0,T,Z1),0x80c050,5)
    for x in np.arange(X0,X1+.1,1.15):
        for y in np.arange(Y+.4,T-.3,1.05):
            if abs(x-MX) > 1.7:
                pedra(x+rng.uniform(-.2,.2),y,Z1-.55,.85,.7,.55,ROCHA[rng.integers(4)])
            pedra(x,y,Z0,.85,.7,.5,ROCHA[rng.integers(4)])

        if abs(x-MX) > 1.7: pedra(x,T-.3,Z1-.35,.7,.3,.4,0x5a9a40,5)
    for z in np.arange(Z0,Z1,1.1):
        for y in np.arange(Y+.4,T-.3,1.05):
            for x in (X0,X1): pedra(x,y,z,.55,.7,.8,ROCHA[rng.integers(4)])
    # cachoeira viva (água animada do AguaGfx): véu (0.2) e espuma (0.3) do lábio até o lago
    def queda(cx, meia, z0, avanco, ns):
        NQ = 14
        for tipo,fora in ((.2,0.0),(.3,.18)):
            for i in range(ns):
                def p(j,k):
                    t=j/NQ; s=2*k/ns-1
                    return (cx+meia*s*(1+.18*t), T+.08-(T-8.7)*t, z0+fora*t+avanco*math.sqrt(t),
                            s, t*9.0, 1.0 if t>.9 else 0.0, min(1.0,meia/2), 0, 0, tipo)
                for j in range(NQ):
                    a,b,c,d = p(j,i),p(j,i+1),p(j+1,i+1),p(j+1,i)
                    agua.extend([a,b,c,a,c,d])
    queda(MX, 1.6, Z1+.01, .8, 6)
    for x in (-8.4, 6.2):   # dois fios d'água menores, um de cada lado
        queda(x, .4, Z1+.01, .75, 2)
        quad((x-.45,T+.02,Z1-1.8),(x+.45,T+.02,Z1-1.8),(x+.45,T+.02,Z1-.05),(x-.45,T+.02,Z1-.05),0x3fb8c0,0)
    # rio no topo, do portal até o lábio
    quad((MX-1.6,T+.02,-23),(MX+1.6,T+.02,-23),(MX+1.6,T+.02,Z1+.01),(MX-1.6,T+.02,Z1+.01),0x3fb8c0,0)
    for k in range(6):
        za,zb = -23+k*3.01/6, -23+(k+1)*3.01/6
        def w(x,z): return (x,T+.08,z, .5, math.hypot(x-MX,z+23),0, .5,.5,0,0)
        agua.extend([w(MX-1.6,za),w(MX+1.6,za),w(MX+1.6,zb),w(MX-1.6,za),w(MX+1.6,zb),w(MX-1.6,zb)])
    for s in (-1,1):
        for k in range(9): pedra(MX+s*1.8,T+.12,-22.9+k*.33,.26,.2,.26,ROCHA[k%4])
    # base do paredão: a rocha desce até o mar (a ilha cresce para este lado)
    cubo(X0,X1,-4.6,Y-2.9,Z0,Z1-.35,0x474c64)
    ALT = [(Y-1.0,0x6a6672),(Y-2.7,0x625e6c),(Y-4.5,0x6a6672),(Y-6.4,0x5f5d68),(Y-8.4,0x55566a),(Y-10.4,0x474c64),(Y-12.4,0x3a425c)]
    for y,rgb in ALT:
        for x in np.arange(X0,X1+.1,1.9): pedra(x+rng.uniform(-.3,.3),y+rng.uniform(-.3,.3),Z0,1.3,1.15,.8,rgb)
        for z in np.arange(Z0,-22.0,1.7):
            for x in (X0,X1): pedra(x,y+rng.uniform(-.3,.3),z,.85,1.15,1.1,rgb)
    # cipós floridos e árvores no alto
    for x in np.arange(X0+.5,X1,1.3):
        if abs(x-MX) < 2.6 or min(abs(x+8.4),abs(x-6.2)) < .8: continue
        y = T-.1
        for k in range(int(rng.integers(3,8))):
            y -= .34
            pedra(x+rng.uniform(-.12,.12),y,Z1+.05,.14,.17,.08,0x5a9a40,5)
        pedra(x,y-.2,Z1+.08,.09,.09,.07,[0xff9fd0,0xc9a0ff,0xfff0f6][rng.integers(3)],0)
    for x,z,cor in ((-11.3,-24.3,0xffb4d4),(-7.6,-21.6,0xc9a0ff),(4.6,-24.6,0xffd2e6),(8.4,-21.3,0xff96c4)):
        for k in range(6): pedra(x,T+.25+k*.34,z,.2,.24,.2,0x6e4430)
        for _ in range(16): pedra(x+rng.uniform(-1,1),T+2.4+rng.uniform(-.35,.7),z+rng.uniform(-1,1),.55,.42,.55,cor,5)
    for _ in range(70):
        x,z = rng.uniform(X0+.4,X1-.4), rng.uniform(Z0+.4,Z1-.5)
        if abs(x-MX) < 2.3: continue
        pedra(x,T+.1,z,.08,.06,.08,[0xfff0f6,0xffd24a,0xc9a0ff,0x9fe4ff][rng.integers(4)],0)
    # faíscas saindo do portal e cristais na beira do lago
    for i in range(40):
        f,rr,an = rng.random(), rng.uniform(.3,1.6), rng.uniform(0,6.3); s=.045
        for dy,dz in ((s,0),(-s,-s),(-s,s)): agua.append((MX,T+1.0+dy,-22.6+dz, f,rr,an, .5,.5,0,.8))
    for lado in (-1,1):
        for k in range(6):
            x,z = MX+lado*rng.uniform(2.3,3.6), Z1+rng.uniform(-.05,.35); h=rng.uniform(.6,1.5)
            q=((x+.14,8.6,z),(x,8.6,z+.14),(x-.14,8.6,z),(x,8.6,z-.14)); tip=(x+lado*.15,8.6+h,z+.1)
            for e in range(4): tri(q[e],q[(e+1)%4],tip,[0x66f2ff,0xc08cff,0xff8ee0][k%3],217)
    for _ in range(70):
        x=MX+rng.uniform(-1.9,1.9); pedra(x,8.75+rng.uniform(0,.3),Z1+rng.uniform(.1,.6),.12,.1,.12,0xf4fcff,232)
    # portal mágico no alto, de onde a água nasce
    cy,pz,R = T+2.5,-23.2,2.3
    for k in range(28):
        a=k*math.tau/28; x,y=MX+R*math.cos(a),cy+R*math.sin(a)
        pedra(x,y,pz,.34,.34,.38,ROCHA[k%4])
        if k%4==0: pedra(x,y,pz+.42,.09,.12,.09,0x8ff4ff,232)
    def p(t,r): return (MX+r*math.cos(t), cy+r*math.sin(t), pz+.05, r/2.0*math.cos(t), r/2.0*math.sin(t), 0, .5,.5,0,.4)
    for i in range(32):
        a,b=math.tau*i/32, math.tau*(i+1)/32
        agua.extend([p(a,0),p(a,2.05),p(b,2.05)])
    for s in (-1,1):
        x=MX+s*3.3
        cubo(x-.25,x+.25,T,T+2.2,pz-.25,pz+.25,0x7c7a88)
        pedra(x,T+2.6,pz,.28,.45,.28,0x8ff4ff,232)
    # escada de pedra no lado leste
    for k in range(13):
        a=17.1-k*.55
        cubo(a-.55,a,Y-.5,Y+(k+1)*5/13,-23.0,-21.0,[0x999e9d,0x888d8e][k%2])
    # apoio de rocha por baixo da escada, afinando até o mar
    for n,(y,rgb) in enumerate(((Y-1.1,0x6a6672),(Y-2.6,0x625e6c),(Y-4.2,0x6a6672),(Y-5.9,0x5f5d68),(Y-7.8,0x55566a),(Y-9.8,0x474c64),(Y-11.9,0x3a425c))):
        for x in np.arange(X1+.6,16.6-n*.55,1.25):
            pedra(x+rng.uniform(-.2,.2),y+rng.uniform(-.2,.2),-22.0,.95,1.1,1.15,rgb)
