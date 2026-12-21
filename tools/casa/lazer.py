"""Mirante, fontes termais, pomar, balanço e pérgola (Ilha da Casa). Mesmos números em Quintal.kt."""
import math
import numpy as np

Y = 9.0

def lazer(tri, pedra, rng, agua):
    def quad(a,b,c,d,rgb,m=28): tri(a,b,c,rgb,m); tri(a,c,d,rgb,m)
    def caixa(x0,x1,y0,y1,z0,z1,rgb,m=0):
        v=[(x,y,z) for y in (y0,y1) for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
        for f in ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)): quad(*[v[i] for i in f],rgb,m)
    def barra(a,b,w,rgb,m=0):
        a,b=np.array(a,float),np.array(b,float); d=b-a; d/=np.linalg.norm(d)
        u=np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0)); u/=np.linalg.norm(u); v=np.cross(d,u)
        q=[u*w,v*w,-u*w,-v*w]
        for i in range(4): quad(a+q[i],a+q[(i+1)%4],b+q[(i+1)%4],b+q[i],rgb,m)
    def luz(p,r=.09,rgb=0xffd98a): pedra(p[0],p[1],p[2],r,r*1.2,r,rgb,217)
    def varal(a,b,n=10,cai=.45):
        pts=[tuple(a[i]+(b[i]-a[i])*k/n - (cai*4*(k/n)*(1-k/n) if i==1 else 0) for i in range(3)) for k in range(n+1)]
        for p,q in zip(pts,pts[1:]): barra(p,q,.015,0x3a3038)
        for k,p in enumerate(pts[1:-1]): luz((p[0],p[1]-.12,p[2]),.08,[0xffd98a,0xffb0c8,0xbfeaff][k%3])
    def vapor(x,y,z,s):
        fase=rng.random()
        for dx,dz in ((s,0),(0,s)):
            q=[((x-dx,y-s,z-dz),(-1,-1)),((x+dx,y-s,z+dz),(1,-1)),((x+dx,y+s,z+dz),(1,1)),((x-dx,y+s,z-dz),(-1,1))]
            for i in (0,1,2,0,2,3): p,uv=q[i]; agua.append((*p, uv[0],uv[1],fase, .5,.5,0,.6))

    # ---------------- mirante atrás da casa, avançando sobre o mar

    for i,x in enumerate(np.arange(-39,-31.5,.5)):
        caixa(x+.02,x+.48,Y-.18,Y+.05+(i%3)*.006,-9,1,[0x9a6a42,0x8a5c38,0xa8764c][i%3])
    for x in (-38.6,-35.5):
        for z in (-8.6,-4,.6):
            barra((x,-4,z),(x,Y-.1,z),.17,0x5e4030)
        barra((x,Y-.3,-8.6),(x,Y-.3,.6),.12,0x6e4a32)
    for z in (-8.6,-4,.6): barra((-38.6,3.5,z),(-32.6,Y-.4,z),.12,0x6e4a32)
    cantos=[(-32,-9),(-39,-9),(-39,1),(-32,1)]
    for a,b in zip(cantos,cantos[1:]):
        n=int(math.hypot(b[0]-a[0],b[1]-a[1])/1.4)+1
        for k in range(n+1):
            x=a[0]+(b[0]-a[0])*k/n; z=a[1]+(b[1]-a[1])*k/n
            barra((x,Y,z),(x,Y+1.0,z),.08,0x6e4a32)
        for h in (.55,1.0): barra((a[0],Y+h,a[1]),(b[0],Y+h,b[1]),.055,0xb07e52)
    for x,z in cantos: barra((x,Y,z),(x,Y+2.9,z),.09,0x5e4030); luz((x,Y+3.05,z),.18)
    for a,b in zip(cantos,cantos[1:]+cantos[:1]): varal((a[0],Y+2.85,a[1]),(b[0],Y+2.85,b[1]))
    fx,fz=-35.6,-4.0
    for k in range(10):
        a=k*math.tau/10; pedra(fx+.75*math.cos(a),Y+.18,fz+.75*math.sin(a),.24,.2,.24,0x77747c,28)
    for k in range(3):
        a=k*math.pi/3; barra((fx-.55*math.cos(a),Y+.14,fz-.55*math.sin(a)),(fx+.55*math.cos(a),Y+.3,fz+.55*math.sin(a)),.1,0x5a3a28)
    for k in range(16):
        x,z=fx+rng.uniform(-.35,.35),fz+rng.uniform(-.35,.35); h=rng.uniform(.4,1.1); w=.14
        rgb=[0xff7a20,0xffb030,0xffe070][k%3]
        tri((x-w,Y+.25,z),(x+w,Y+.25,z),(x,Y+.25+h,z),rgb,217); tri((x,Y+.25,z-w),(x,Y+.25,z+w),(x,Y+.25+h,z),rgb,217)
    for i in range(40):
        f,rr,an=rng.random(),rng.uniform(.05,.4),rng.uniform(0,6.3); s=.035
        for dy,dz in ((s,0),(-s,-s),(-s,s)): agua.append((fx,Y+.9+dy,fz+dz, f,rr,an, .5,.5,0,.8))
    for dx,dz in ((-2.0,0),(0,-2.0),(0,2.0)):   # bancos de tronco em volta do fogo
        x,z=fx+dx,fz+dz; ax,az=(0,.9) if dx else (.9,0)
        barra((x-ax,Y+.42,z-az),(x+ax,Y+.42,z+az),.24,0x8a5a36)
        for s in (-.6,.6): barra((x+ax*s,Y,z+az*s),(x+ax*s,Y+.3,z+az*s),.14,0x5a3a28)

        caixa(x-.3,x+.3,Y+.62,Y+.72,z-.3,z+.3,[0xd95c6a,0x5c8fd9,0xe8b84a][int(dx+dz+2)%3])

    # ---------------- fontes termais (canto do paredão)
    for px,pz,r in ((-22.4,-17.3,1.55),(-18.8,-17.7,1.15)):
        n=28
        for k in range(n):
            a,b=math.tau*k/n,math.tau*(k+1)/n
            def p(t,rr,h): return (px+rr*math.cos(t),Y+h,pz+rr*math.sin(t))
            quad(p(a,r,.07),p(b,r,.07),p(b,r+.3,.07),p(a,r+.3,.07),0x6a8c94,28)
            tri((px,Y+.09,pz),p(a,r,.09),p(b,r,.09),0x3fb8c0,0)
            for t,q in ((a,(k/n*6,0)),(b,((k+1)/n*6,0))): pass
            for t,rr in ((0,0),(a,r),(b,r)): agua.append((*p(t,rr,.13), .5,rr+k*.01,0, .5,.5,0,0))
        for k in range(int(r*11)):
            a=math.tau*k/int(r*11); s=rng.uniform(.24,.4)
            pedra(px+(r+.15)*math.cos(a),Y+s*.45,pz+(r+.15)*math.sin(a),s,s*.8,s,[0x8d8a94,0x7a7884,0x9a96a0][k%3],28)
        for _ in range(9):
            a,d=rng.uniform(0,6.3),rng.uniform(0,r*.8)
            vapor(px+d*math.cos(a),Y+.5,pz+d*math.sin(a),rng.uniform(.3,.55))
    barra((-20.6,Y,-19.2),(-20.6,Y+1.2,-19.2),.11,0x8aa04a); barra((-20.6,Y+1.1,-19.2),(-21.4,Y+.85,-18.3),.09,0x9ab458)
    barra((-21.4,Y+.85,-18.3),(-21.6,Y+.15,-18.0),.05,0xbfeaff,217)
    for x,z in ((-24.6,-16.0),(-20.5,-16.0),(-17.0,-16.2)):
        caixa(x-.22,x+.22,Y,Y+.18,z-.22,z+.22,0x6a6878,28); barra((x,Y,z),(x,Y+.8,z),.1,0x7c7a88,28)
        caixa(x-.2,x+.2,Y+.8,Y+1.12,z-.2,z+.2,0xffd98a,217); caixa(x-.34,x+.34,Y+1.12,Y+1.26,z-.34,z+.34,0x55536a,28)
    for x in np.arange(-25,-23.4,.28): barra((x,Y,-18.2),(x,Y+1.5+rng.uniform(-.2,.2),-18.2),.07,0x86a650)

    # ---------------- pomar, balanço e pérgola
    def cerejeira(x,z,cor):
        barra((x,Y,z),(x+.1,Y+1.5,z),.2,0x6e4430)
        for dx,dz in ((-.8,.2),(.8,-.2),(.1,.7)): barra((x+.1,Y+1.4,z),(x+dx,Y+2.4,z+dz),.09,0x6e4430)
        for _ in range(22):
            pedra(x+rng.uniform(-1.2,1.2),Y+2.7+rng.uniform(-.4,.8),z+rng.uniform(-1.2,1.2),.55,.42,.55,cor[rng.integers(len(cor))],5)
        for _ in range(60):

            a,d=rng.uniform(0,6.3),rng.uniform(.3,1.9); px,pz=x+d*math.cos(a),z+d*math.sin(a)
            tri((px-.06,Y+.03,pz),(px,Y+.03,pz+.09),(px+.06,Y+.03,pz),cor[0],90)
    cerejeira(-25.0,7.9,(0xffb4d4,0xff96c4,0xffd2e6))
    cerejeira(-19.6,10.4,(0xf4f0ff,0xffd2e6,0xffffff))
    cerejeira(-13.8,7.8,(0xc9a0ff,0xdcc0ff,0xffb4d4))
    for x in (-18.0,-15.6):
        barra((x,Y,11.6),(x,Y+2.6,12.2),.1,0x6e4a32); barra((x,Y,12.8),(x,Y+2.6,12.2),.1,0x6e4a32)
    barra((-18.2,Y+2.6,12.2),(-15.4,Y+2.6,12.2),.11,0x8a5c38)
    for x in (-17.4,-16.2): barra((x,Y+2.55,12.2),(x,Y+.65,12.2),.025,0xc8b890)
    caixa(-17.55,-16.05,Y+.55,Y+.67,11.95,12.45,0xb07e52)
    xs,zs=(-12.2,-9.0),(9.6,12.6)
    for x in xs:
        for z in zs: barra((x,Y,z),(x,Y+2.7,z),.11,0xf0e8dc)
        barra((x,Y+2.7,zs[0]-.35),(x,Y+2.7,zs[1]+.35),.09,0xf0e8dc)
    for x in np.arange(-12.4,-8.7,.5): barra((x,Y+2.85,9.2),(x,Y+2.85,13.0),.05,0xf6f0e6)
    for _ in range(130):
        x,z=rng.uniform(-12.4,-8.8),rng.uniform(9.3,12.9)
        pedra(x,Y+2.95,z,.17,.1,.17,[0x5a9a40,0x74b047,0xff9fd0,0xc9a0ff,0x66a648][rng.integers(5)],5)
    varal((xs[0],Y+2.6,zs[0]),(xs[1],Y+2.6,zs[0]),8,.25); varal((xs[0],Y+2.6,zs[1]),(xs[1],Y+2.6,zs[1]),8,.25)
    caixa(-11.6,-9.6,Y+.45,Y+.57,11.6,12.2,0xb07e52); caixa(-11.6,-9.6,Y+.57,Y+1.15,12.12,12.22,0x9a6a42)
    for x in (-11.45,-9.75): caixa(x-.08,x+.08,Y,Y+.45,11.7,12.1,0x6e4a32)
