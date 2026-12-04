# v20: banheiros CLUBE NOTURNO encostados na borda SUL do mapa, fachada virada para o PALCO (sem escada)
import numpy as np
import scene6 as S6
from scene6 import *
import scene5 as S5

HB=6.6; S6.HB=HB            # pé-direito alto (scene6.wall/win usa S6.HB)
X0,X1=-11.6,11.6            # 23,2 m de largura (coordenadas locais; depois o prédio é girado 90°)
ZF=22.0                     # fachada (olhando para o palco, -z)
DEP=12.0                    # fundo encostado na borda sul (z=34)
HW=HB-.5
NC=lambda col:'neon_'+('cyan' if col=='cyan' else 'mag')
LC=lambda col:CY if col=='cyan' else MG

def rope(x,v,col):
    cylv(x,Zw(v),DK,DK+.06,.18,'rmetal',10,s=1)
    tube(x,Zw(v),DK+.06,DK+1.05,.035,'rpipe',8)
    box(x-.09,x+.09,DK+1.05,DK+1.2,Zw(v)-.09,Zw(v)+.09,NC(col),sol=False)
def rope_line(x,v0,v1,col):
    beam((x,DK+1.0,Zw(v0)),(x,DK+1.0,Zw(v1)),.03,NC(col))
def planter(x,v,col,h=.8):
    cylv(x,Zw(v),DK,DK+h,.5,'rfascia',12,s=1.5)
    cylv(x,Zw(v),DK+h,DK+h+.06,.42,NC(col),12,s=1)
    for k in range(7):
        a=k*0.9; tube(x+.22*np.cos(a),Zw(v)+.22*np.sin(a),DK+h+.06,DK+h+1.2+.18*k,.045,NC(col),6)
    light(x,DK+h+1.5,Zw(v),LC(col),.6,6)
    solid(x-.5,x+.5,DK,DK+h,Zw(v)-.5,Zw(v)+.5)
def sofa(xa,xb,v,col,face=1):
    bx(xa,xb,.0,.45,v,v+.95,'rfascia',top='rstage',s=2)
    bx(xa,xb,.45,1.05,v+(.8 if face>0 else 0),v+(.95 if face>0 else .15),'rfascia',top='rstage',s=2,sol=False)
    nb(xa+.05,xb-.05,.05,.1,v-.02,v+.02,col)

def pendant(x,v,col):
    tube(x,Zw(v),DK+HB-1.8,DK+HB-.5,.02,'rpipe',6)
    cylv(x,Zw(v),DK+HB-1.85,DK+HB-1.75,.5,NC(col),14,s=1)
    light(x,DK+HB-2.0,Zw(v),LC(col),1.1,9)
def ring(x,y,v,r,col):
    cylv(x,Zw(v),DK+y,DK+y+.06,r,NC(col),20,s=1)
def led_panel2(tex,cx,cy,cz,w,h,bezel=.22,th=.3):
    panel(tex,cx,cy,cz,w,h,'-z',th=th,col_back='rmetal')
    for (x0,x1,y0,y1) in ((cx-w/2-bezel,cx+w/2+bezel,cy+h/2,cy+h/2+bezel),(cx-w/2-bezel,cx+w/2+bezel,cy-h/2-bezel,cy-h/2),
                          (cx-w/2-bezel,cx-w/2,cy-h/2,cy+h/2),(cx+w/2,cx+w/2+bezel,cy-h/2,cy+h/2)):
        box(x0,x1,y0,y1,cz-th/2-.05,cz+th/2+.06,'rmetal',top='rmetal',s=1.5,sol=False)

def room(xa,xb,col,male):
    c=(xa+xb)/2; vb=DEP-WT; ccol=LC(col); W=xb-xa
    bx(xa,xb,.03,.05,0,vb,'led_floor',top='led_floor',s=4,sol=False)
    for dx in (-3.2,3.2): nb(c+dx-.06,c+dx+.06,.05,.08,.8,vb-3.0,col)
    nb(c-.06,c+.06,.05,.08,.8,vb-3.0,'mag' if col=='cyan' else 'cyan')
    # cabines no fundo (largas, em fileira)
    n=7 if not male else 5
    sx=xa+(0 if not male else 3.4); cw=(xb-sx)/n
    for i in range(n): stall(sx+i*cw,sx+(i+1)*cw,vb-2.4,vb,col)
    # parede do fundo: telão LED
    pan('screen_rmain',c,3.9,vb-.06,min(W-1,9.0),1.9,face_door(),th=.1)
    nb(xa+.4,xb-.4,HB-1.0,HB-.94,vb-.12,vb-.06,col)
    if male:
        urinals(xa,5,vb-7.5,1.2,-1)
        bx(xa,xa+.05,.3,2.5,vb-7.5,vb-1.5,'wall_cyan',sol=False,s=1)
    else:
        bx(xa+.1,xa+.55,.4,.46,vb-8.2,vb-3.0,'rfascia',top='rstage',s=1.5)
        for k in range(6): bx(xa+.12,xa+.5,0,.4,vb-7.9+k*.85,vb-7.5+k*.85,'rfascia',top='rstage',s=1,sol=False)
        bx(xa,xa+.05,.7,2.9,vb-8.4,vb-3.0,'wall_cyan',sol=False,s=1)
        for yy in (.6,2.9): nb(xa+.05,xa+.1,yy,yy+.06,vb-8.4,vb-3.0,col)

        for k in range(8): light(xa+.6,DK+1.7,Zw(vb-8.0+k*.7),(1,.9,.8),.25,3)
    # ilha de lavatórios central + espelho pendurado
    sinks(c-4.0,c+4.0,5.2,6,5.75,1)
    bx(c-4.0,c+4.0,.0,.2,5.1,5.85,NC(col),sol=False)
    bx(c-4.0,c+4.0,2.4,3.4,5.85,5.9,'wall_cyan',sol=False,s=1)
    nb(c-4.0,c+4.0,3.4,3.46,5.8,5.95,col); nb(c-4.0,c+4.0,2.34,2.4,5.8,5.95,col)
    for xx in (c-3.8,c+3.8): tube(xx,Zw(5.85),DK+2.4,DK+HB,.03,'rpipe',6)
    # lounge junto da entrada
    sofa(xa+.6,xa+3.6,.7,col); sofa(xb-3.6,xb-.6,.7,col)
    # divisórias de LED e mesinhas
    for xx in (c-1.0,c+1.0): bx(xx-.5,xx+.5,0,.7,.9,1.5,'rfascia',top='rstage',s=1,sol=True); nb(xx-.5,xx+.5,.7,.74,.9,1.5,col)
    # espelho largo na parede lateral voltada para o corredor
    bx(xb-.06 if xb<X1-1 else xa,xb if xb<X1-1 else xa+.06,.4,3.0,1.5,7.5,'wall_cyan',sol=False,s=1)
    # lustres, esfera de espelho e faixas de luz
    for v in (2.2,5.0,8.0): pendant(c,v,col)
    for xx in (xa+2.4,xb-2.4):
        for v in (3.2,8.0): pendant(xx,v,col)
    for v in (1.4,4.0,6.6,9.2): nb(xa+.6,xb-.6,HB-.6,HB-.54,v,v+.14,col)
    for v in (2.2,7.0): lt(c,4.4,v,ccol,1.6,12)
    lt(xa+1.5,4.0,vb-1.5,ccol,1.2,9); lt(xb-1.5,4.0,vb-1.5,ccol,1.2,9)

def wc_corner():
    CUR['zd']=ZF; CUR['d']=1
    xm=(X0+X1)/2; Hw=HW; cM=(X0+xm)/2; cF=(xm+X1)/2
    bx(X0,X1,0,.03,0,DEP,'pool_tile',top='pool_tile',s=3,sol=False)
    wall(X0,X1,DEP-WT,DEP,0,Hw,win=True)
    wall(X0,X0+WT,0,DEP,0,Hw,win=True); wall(X1-WT,X1,0,DEP,0,Hw,win=True)
    wall(xm-.2,xm+.2,0,DEP-WT,0,Hw,'rfascia')
    dw=1.9
    for (a,b) in ((X0,cM-dw),(cM+dw,xm-.2),(xm+.2,cF-dw),(cF+dw,X1)): wall(a,b,0,WT,0,Hw,win=True)
    for c in (cM,cF): wall(c-dw,c+dw,0,WT,3.6,Hw)
    # laje, beiral duplo e platibanda de neon

    bx(X0-.3,X1+.3,Hw,HB,-.4,DEP+.2,'rmetal',top='rdeck',s=3)
    for col,dz in (('cyan',(-.42,-.36)),('mag',(-.30,-.24))): nb(X0-.3,X1+.3,Hw-.12,Hw,dz[0],dz[1],col)
    nb(X0-.33,X0-.27,Hw-.12,Hw,-.3,DEP+.2,'mag'); nb(X1+.27,X1+.33,Hw-.12,Hw,-.3,DEP+.2,'mag')
    nb(X0,X1,.08,.18,-.07,.01,'cyan')
    # pilastras de neon: magenta (grossas) e ciano (finas) ao longo da fachada
    for xx in (X0+.5,X0+7.5-3.2,xm-.7,xm+.7,X1-7.5+3.2,X1-.5):
        nb(xx-.07,xx+.07,.2,Hw-.12,-.09,0,'mag')
    for k in range(1,14):
        xx=X0+k*30/14
        if abs(xx-cM)<dw+.3 or abs(xx-cF)<dw+.3: continue
        nb(xx-.04,xx+.04,.3,Hw-.3,-.07,0,'cyan')
    # portais
    for c,tx,col in ((cM,'sign_wm','cyan'),(cF,'sign_wf','mag')):
        oc='mag' if col=='cyan' else 'cyan'
        for xx in (c-dw-.1,c+dw+.1): nb(xx-.07,xx+.07,0,3.75,-.13,.04,col)
        for xx in (c-dw-.3,c+dw+.3): nb(xx-.04,xx+.04,0,3.9,-.13,.04,oc)
        nb(c-dw-.17,c+dw+.17,3.6,3.75,-.13,.04,col); nb(c-dw-.35,c+dw+.35,3.82,3.9,-.13,.04,oc)
        pan(tx,c,5.15,-.14,6.4,2.4,face_door(),th=.14)
        for (a,b,y_) in ((c-3.35,c+3.35,6.4),(c-3.35,c+3.35,3.9)): nb(a,b,y_,y_+.07,-.16,-.1,col)
        for xx in (c-3.35,c+3.35): nb(xx-.04,xx+.04,3.9,6.47,-.16,-.1,col)
        # marquise com anel de luz
        bx(c-2.6,c+2.6,3.9,4.05,-2.6,0,'rfascia',top='rmetal',s=2,sol=False)
        for (a,b,v0,v1) in ((c-2.6,c+2.6,-2.64,-2.56),(c-2.64,c-2.56,-2.6,0),(c+2.56,c+2.64,-2.6,0)): nb(a,b,3.85,4.1,v0,v1,col)
        for sx in (-1,1): tube(c+sx*2.5,Zw(-2.4),DK,DK+3.9,.06,'rpipe',8)
        for sx in (-1,1): solid(c+sx*2.5-.1,c+sx*2.5+.1,DK,DK+3.9,Zw(-2.4)-.1,Zw(-2.4)+.1)
        for dxl in (-1.5,0,1.5): lt(c+dxl,3.8,-1.4,LC(col),1.1,8)
        # tapete LED + faixas no piso + cordões
        bx(c-2.0,c+2.0,0,.05,-7.5,0,'led_floor',top='led_floor',s=2,sol=False)
        for xx in (c-2.0,c+2.0): nb(xx-.05,xx+.05,.05,.09,-7.5,0,col)
        for v_ in (-1.0,-3.0,-5.0,-7.0): nb(c-2.0,c+2.0,.05,.09,v_-.04,v_+.04,oc)
        for sx in (-2.6,2.6):
            for v_ in (-1.2,-3.6,-6.0): rope(c+sx,v_,col)

            rope_line(c+sx,-1.2,-6.0,col)
        planter(c-dw-1.5,-1.2,col); planter(c+dw+1.5,-1.2,col)
        # anéis neon pendurados na fachada
        for k,rr in enumerate((.9,.7,.5)): ring(c,4.2+0,-.3,0.001,col) if False else None
        # seguranças: pódio de recepção
        bx(c-1.0,c+1.0,0,1.05,-8.7,-8.1,'rfascia',top='rstage',s=1.5); nb(c-1.0,c+1.0,1.05,1.1,-8.7,-8.1,col)
    # placa central entre as portas (telão) e faixas
    led_panel2('sign_wc',xm,4.6,Zw(-.2),3.4,2.6,bezel=.15,th=.2)
    for (a,b,y_) in ((xm-1.9,xm+1.9,6.1),(xm-1.9,xm+1.9,2.9)): nb(a,b,y_,y_+.07,-.35,-.25,'mag')
    lt(xm,3.6,-1.8,MG,1.5,10)
    # salas
    room(X0+WT,xm-.2,'cyan',True); room(xm+.2,X1-WT,'mag',False)
    # placas laterais
    panel('sign_wc',X1+.08,DK+4.2,Zw(5.0),4.2,1.7,'+x',th=.1,col_back='rmetal')
    panel('sign_wc',X0-.08,DK+4.2,Zw(5.0),4.2,1.7,'-x',th=.1,col_back='rmetal')
    # ---- plaza de entrada com piso de LED, postes e sofás de espera
    bx(X0,X1,0,.03,-9.5,-.5,'led_floor',top='led_floor',s=3,sol=False)
    for (v0,v1) in ((-9.6,-9.4),(-.6,-.4)): nb(X0,X1,.03,.07,v0,v1,'cyan')
    for xx in (X0-.05,X1-.15): nb(xx,xx+.2,.03,.07,-9.6,-.4,'mag')
    for x_ in (-8.0,8.0): S6.bench_out(x_,Zw(-6.5))
    # ---- telhado
    yr=DK+HB; zf=Zw(.25); zb=Zw(DEP-.15); xl=X0+.15; xr=X1-.15
    fenceY(xl,zf,xr,zf,yr); fenceY(xl,zb,xr,zb,yr); fenceY(xl,zb,xl,zf,yr); fenceY(xr,zb,xr,zf,yr)
    for xx in (X0+3.0,X0+8.0,X1-9.5,X1-4.5):
        a,b=sorted((Zw(9.0)-.9,Zw(9.0)+.9)); box(xx,xx+2.2,yr,yr+1.3,a,b,'rmetal',top='ac',s=1.5,sol=True)
        light(xx+1.1,yr+1.7,Zw(9.0),CY,.3,5)
    # letreiro gigante LED virado para o palco + pilares de neon
    sx0=xm; zz=Zw(1.0); sw=16.0; sh=5.2
    for dx in (-sw/2+.6,-sw/4,0,sw/4,sw/2-.6): tube(sx0+dx,zz,yr,yr+1.0,.08,'rtruss',8)
    led_panel2('sign_wc',sx0,yr+1.0+sh/2,zz,sw,sh,bezel=.25,th=.3)
    for (a,b,y_) in ((sx0-sw/2-.5,sx0+sw/2+.5,yr+1.0+sh+.5),):
        nb(a,b,y_-yr,y_-yr+.1,Zw(1.0)-.2-ZF+0 if False else .7,1.3,'mag')

    for xx in (sx0-sw/2-.4,sx0+sw/2+.4): nb(xx-.1,xx+.1,HB+.9,HB+1.0+sh+.4,.7,1.3,'cyan')
    for dx in (-6,-2,2,6): light(sx0+dx,yr+3.5,Zw(-3.0),MG if dx*dx<10 else CY,1.6,15)
    ax=X1-1.0; az=Zw(DEP-1.0)
    tube(ax,az,yr,yr+6.5,.05,'rtruss',8)
    for (hh,ww) in ((3.8,1.6),(4.8,1.2),(5.6,.8)): box(ax-ww/2,ax+ww/2,yr+hh,yr+hh+.04,az-.02,az+.02,'rpipe',sol=False,s=1)
    box(ax-.1,ax+.1,yr+6.5,yr+6.7,az-.1,az+.1,'neon_mag',sol=False); light(ax,yr+6.9,az,RD,.8,8)
    for (xx,vv,hh) in ((X0+3.2,10.5,1.0),(X0+4.3,10.5,1.0),(X0+3.7,10.5,2.0)):
        a,b=sorted((Zw(vv)-.5,Zw(vv)+.5)); box(xx,xx+1.0,yr+(hh-1.0),yr+hh,a,b,'crate',top='crate',s=1,sol=True)

def props():
    """postes/bancos/caixotes do mapa, sem os que cairiam em cima dos banheiros (canto nordeste)"""
    def free(x,z): return not (x>58 and z<-18)
    for k,(x,z) in enumerate(((35.0,16.0),(35.0,-24.0),(76.0,-26.0),(82.0,12.0),(40.0,28.0),(-20.0,10.0),(60.0,-27.0),(-26.0,28.0))):
        if free(x,z): S6.lamp(x,z,'cyan' if k%2==0 else 'mag')
    for (x,z) in ((36.0,24.0),(66.0,-28.5),(-22.0,18.0)):
        if free(x,z): S6.bench_out(x,z)
    for (x,z) in ((-27.0,28.0),(44.0,26.0),(72.0,-31.0)):
        if free(x,z): S6.crates(x,z)

def rotate_new(mark):
    """gira 90° (x'=z+50, z'=-x-34) tudo o que foi criado depois de 'mark' e leva para o canto nordeste"""
    A,Bz=50.0,-34.0
    nbat,nblk,nlig=mark
    def T(x,z): return z+A,-x+Bz
    for t,(verts,idx) in S5.BAT.items():
        for r in verts[nbat.get(t,0):]:
            r[0],r[2]=T(r[0],r[2]); r[3],r[5]=r[5],-r[3]
            if len(r)==11: r[8],r[10]=T(r[8],r[10])
    for b in S5.BLK[nblk:]:
        x,z,w,d=b['x'],b['z'],b['w'],b['d']
        b['x'],b['z']=T(x,z); b['w'],b['d']=d,w
    for k in range(nlig,len(S5.LIGHTS)):
        l=list(S5.LIGHTS[k]); l[0],l[2]=T(l[0],l[2]); S5.LIGHTS[k]=tuple(l)

def build():
    S5.build(); props()
    mark=({t:len(v[0]) for t,v in S5.BAT.items()},len(S5.BLK),len(S5.LIGHTS))
    wc_corner()
    rotate_new(mark)
    S5.GLOW['rstage']=.75; S5.GLOW['rfascia']=.8
