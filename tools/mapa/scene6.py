# v16: vestiário / chuveiros / banheiros nas áreas vazias ao lado do palco e da piscina
from scene5 import *
import scene5 as S5

HB=5.4                      # altura do prédio (telhado = DK+HB)
WT=.4                       # espessura das paredes externas
CUR=dict(zd=0.,d=1)

def Zw(v): return CUR['zd']+CUR['d']*v
def zr(v0,v1): return tuple(sorted((Zw(v0),Zw(v1))))
def bx(x0,x1,y0,y1,v0,v1,side='rmetal',**kw):
    a,b=zr(v0,v1); box(x0,x1,DK+y0,DK+y1,a,b,side,**kw)
def nb(x0,x1,y0,y1,v0,v1,col='cyan'):
    a,b=zr(v0,v1); neon(x0,x1,DK+y0,DK+y1,a,b,col,lt=False)
def lt(x,y,v,col,I=1.2,R=9.0): light(x,DK+y,Zw(v),col,I,R)
def face_deep(): return '+z' if CUR['d']>0 else '-z'      # face voltada para o fundo da sala
def face_door(): return '-z' if CUR['d']>0 else '+z'      # face voltada para a porta
def pan(tex,cx,cy,v,w,h,face,th=.1): panel(tex,cx,DK+cy,Zw(v),w,h,face,th=th,col_back='rmetal')
def wall(xa,xb,va,vb,y0,y1,tex='rmetal',win=False,top=None):
    """parede com colisão; win=True: faixa de janelas acesas a 2,2..3,8 m"""
    a,b=zr(va,vb)
    if win:
        for (s0,s1,t) in ((0,2.2,'rmetal'),(2.2,3.8,'wall_win2'),(3.8,HB,'rmetal')):
            lo=max(s0,y0); hi=min(s1,y1)
            if hi>lo: box(xa,xb,DK+lo,DK+hi,a,b,t,top=top or 'rmetal',s=4,sol=False)
    else: box(xa,xb,DK+y0,DK+y1,a,b,tex,top=top or tex,s=3,sol=False)
    solid(xa,xb,DK+y0,DK+y1,a,b)

# ---------- peças ----------
def lockers(xa,xb,v0,fdir,col0='cyan'):
    """fileira de armários (0,65 m de fundo) com frente voltada para fdir (+1 fundo / -1 porta)"""

    n=int((xb-xa)/.9); xb=xa+n*.9
    bx(xa,xb,0,2.1,v0,v0+.65,'rmetal',top='rmetal',s=1.5)
    vf=v0+.65 if fdir>0 else v0
    vv=(vf,vf+.03) if fdir>0 else (vf-.03,vf)
    for i in range(n+1):
        c=col0 if i%2==0 else ('mag' if col0=='cyan' else 'cyan')
        nb(xa+i*.9-.012,xa+i*.9+.012,.15,2.0,vv[0],vv[1],c)
    for i in range(n):
        xx=xa+i*.9
        bx(xx+.66,xx+.70,1.0,1.3,vv[0],vv[1]+(.05 if fdir>0 else -.05) if False else vv[1] if fdir>0 else vv[1],'rpipe',sol=False,s=1) if False else None
        hv=(vf,vf+.06) if fdir>0 else (vf-.06,vf)
        bx(xx+.66,xx+.70,.95,1.3,hv[0],hv[1],'rpipe',sol=False,s=1)
        for k in range(3): bx(xx+.15,xx+.75,1.7+k*.07,1.74+k*.07,hv[0],hv[1],'rpipe',sol=False,s=1)
        bx(xx+.3,xx+.6,1.88,1.95,vv[0],vv[1],'neon_cyan' if (i+1)%2 else 'neon_mag',sol=False,s=1)
    bx(xa,xb,2.1,2.16,v0-.02,v0+.67,'neon_'+('cyan' if col0=='cyan' else 'mag'),sol=False)
    return n
def bench(xa,xb,v,dv=.5):
    bx(xa,xb,.46,.56,v,v+dv,'rfascia',top='rmetal',s=1.5)
    for xx in (xa+.2,xb-.2): bx(xx-.05,xx+.05,0,.46,v+.05,v+dv-.05,'rmetal',sol=False,s=1)
    nb(xa+.1,xb-.1,.12,.16,v+.1,v+dv-.1,'cyan')
def shower_row(xa,xb,vb,n,fdir=-1,col='cyan'):
    """chuveiros ao longo da parede do fundo (vb = posição da parede, fdir=-1: sala fica em v menor)"""
    cw=(xb-xa)/n
    bx(xa,xb,.03,.08,vb-1.5,vb,'pool_tile',sol=False,s=1.5)
    bx(xa,xb,.08,2.7,vb-.08,vb,'pool_tile',sol=False,s=2.5)
    for i in range(n+1):
        xx=xa+i*cw
        if 0<i<n: bx(xx-.04,xx+.04,.25,2.2,vb-1.5,vb-.08,'rfascia',sol=True,s=1.5)
        nb(xx-.02,xx+.02,.25,2.2,vb-1.5,vb-1.44,'cyan' if i%2 else 'mag') if 0<i<n else None
    for i in range(n):
        cx=xa+(i+.5)*cw
        cylv(cx,Zw(vb-.15),DK+2.2,DK+2.7,.035,'rpipe',8,s=1)

        a,b=zr(vb-.55,vb-.12); box(cx-.03,cx+.03,DK+2.2,DK+2.26,a,b,'rpipe',sol=False,s=1)
        cylv(cx,Zw(vb-.55),DK+2.12,DK+2.2,.15,'rpipe',12,s=1)
        for dx in (-.07,0,.07):
            for dv in (-.05,.05):
                bx(cx+dx-.008,cx+dx+.008,.1,2.12,vb-.55+dv-.008,vb-.55+dv+.008,'neon_cyan',sol=False,s=1)
        bx(cx-.12,cx+.12,.085,.1,vb-.7,vb-.45,'rpipe',sol=False,s=1)           # ralo
        bx(cx+.22,cx+.34,1.25,1.4,vb-.12,vb-.08,'rpipe',sol=False,s=1)         # registro
        bx(cx-.4,cx-.3,1.6,1.62,vb-.5,vb-.08,'rpipe',sol=False,s=1)            # gancho de toalha
    lt(xa+cw*1.5,3.3,vb-1.2,CY,1.2,7); lt(xb-cw*1.5,3.3,vb-1.2,CY,1.2,7)
def sinks(xa,xb,v0,n,wallv,fdir,mir=True):
    """bancada de lavatórios; wallv = posição da parede onde fica o espelho; fdir = sentido da frente da bancada"""
    bx(xa,xb,.82,.94,v0,v0+.55,'rfascia',top='rstage',s=2)
    bx(xa+.1,xb-.1,0,.82,v0+.05,v0+.5,'rfascia',s=2)
    nb(xa+.1,xb-.1,.1,.16,v0+(.5 if fdir>0 else .02),v0+(.53 if fdir>0 else .05),'cyan')
    cw=(xb-xa)/n
    for i in range(n):
        cx=xa+(i+.5)*cw; vm=v0+.28
        bx(cx-.2,cx+.2,.94,.955,vm-.17,vm+.17,'neon_cyan',sol=False,s=1)
        bx(cx-.015,cx+.015,.955,1.2,wallv-.12 if wallv>v0 else wallv+.12,wallv-.09 if wallv>v0 else wallv+.09,'rpipe',sol=False,s=1)
        bx(cx-.015,cx+.015,1.17,1.2,min(vm,wallv)-.0 if False else vm-.0,wallv-.1 if wallv>v0 else wallv+.1,'rpipe',sol=False,s=1)
        if mir:
            fc=face_deep() if wallv>v0 else face_door()
            pan('wall_cyan',cx,1.95,wallv-.06 if wallv>v0 else wallv+.06,cw-.15,1.15,fc if False else (face_door() if wallv>v0 else face_deep()),th=.1)
    if mir: nb(xa+.05,xb-.05,2.58,2.64,wallv-.1 if wallv>v0 else wallv+.04,wallv-.05 if wallv>v0 else wallv+.09,'mag')
def stall(xa,xb,vf,vb,col='cyan'):
    """cabine de vaso sanitário (porta voltada para vf, parede do fundo em vb; vf<vb)"""
    for xx in (xa,xb): bx(xx-.03,xx+.03,.3,2.1,vf,vb,'rfascia',s=1.5)
    bx(xa+.05,xb-.05,.3,2.0,vf-.02,vf+.02,'rfascia',sol=False,s=1.5)
    nb(xa+.05,xb-.05,2.0,2.04,vf-.03,vf+.03,col)
    bx((xa+xb)/2+.2,(xa+xb)/2+.3,1.0,1.1,vf-.05,vf-.03,'neon_mag' if col=='cyan' else 'neon_cyan',sol=False,s=1)
    cx=(xa+xb)/2
    cylv(cx,Zw(vb-.55),DK+.03,DK+.4,.21,'rpipe',12,s=1)

    bx(cx-.2,cx+.2,.4,.45,vb-.78,vb-.32,'rmetal',sol=False,s=1)
    bx(cx-.22,cx+.22,.4,1.05,vb-.28,vb-.04,'rmetal',sol=False,s=1)
    nb(cx-.15,cx+.15,.9,.94,vb-.30,vb-.27,col)
    bx(cx+.36,cx+.44,.6,.9,vb-.05,vb-.02,'rpipe',sol=False,s=1)
def urinals(x,n,v0,dv=1.0,sgn=1):
    """mictórios na parede lateral x (sgn=+1: a parede está à direita)"""
    for i in range(n):
        v=v0+i*dv
        xa,xb=(x-.38,x) if sgn>0 else (x,x+.38)
        bx(xa,xb,.5,1.2,v+.28,v+.72,'rmetal',s=1,sol=False)
        bx(xa,xb,.55,1.15,v+.32,v+.68,'wall_cyan' if False else 'rpipe',s=1,sol=False)
        if i<n-1: bx(xa-.0,xb+0 if False else xa+.0,0,0,0,0) if False else bx(xa-.02 if sgn>0 else xb-.0,xb if sgn>0 else xb+.02,.4,1.6,v+dv-.02,v+dv+.02,'rfascia',sol=False,s=1) if False else bx(xa,xb,.4,1.6,v+dv-.02,v+dv+.02,'rfascia',sol=False,s=1)
        nb(xa,xb,1.25,1.28,v+.3,v+.7,'cyan')

# ---------- prédio ----------
def building(name,x0,x1,zd,d,depth,dcx,kind,stair):
    CUR['zd']=zd; CUR['d']=d
    xm=(x0+x1)/2; Hw=HB-.5; xin0=x0+WT; xin1=x1-WT
    # piso e laje
    bx(x0,x1,0,.03,0,depth,'rmetal',top='rmetal',s=6,sol=False)
    # paredes externas
    wall(x0,x1,depth-WT,depth,0,Hw,win=True)                                  # fundo
    wall(x0,x0+WT,0,depth,0,Hw,win=True); wall(x1-WT,x1,0,depth,0,Hw,win=True) # laterais
    dw=1.6                                                                       # porta 3,2 m
    wall(x0,dcx-dw,0,WT,0,Hw,win=True); wall(dcx+dw,x1,0,WT,0,Hw,win=True)
    wall(dcx-dw,dcx+dw,0,WT,3.0,Hw)                                              # verga
    # moldura de neon da porta
    for xx in (dcx-dw-.05,dcx+dw+.05): nb(xx-.04,xx+.04,0,3.05,-.06,.02,'cyan')
    nb(dcx-dw-.1,dcx+dw+.1,3.0,3.07,-.06,.02,'mag')
    # telhado (laje) + beiral
    bx(x0-.15,x1+.15,Hw,HB,-.15,depth+.15,'rmetal',top='rdeck',s=4)
    nb(x0-.15,x1+.15,Hw-.08,Hw+.0,-.17,-.12,'cyan'); nb(x0-.15,x1+.15,Hw-.08,Hw+.0,depth+.12,depth+.17,'cyan')

    nb(x0-.17,x0-.12,Hw-.08,Hw,-.15,depth+.15,'mag'); nb(x1+.12,x1+.17,Hw-.08,Hw,-.15,depth+.15,'mag')
    # rodapé de luz na base externa
    nb(x0,dcx-dw,.1,.16,-.05,.01,'cyan'); nb(dcx+dw,x1,.1,.16,-.05,.01,'cyan')
    # divisória do lobby e das salas
    vp=3.9 if kind!='wc' else 4.4                                                 # parede do lobby
    wall(x0+WT,x1-WT,vp,vp+.3,0,Hw,'rfascia')
    cL=(x0+xm)/2; cR=(xm+x1)/2
    # recorta portas na divisória: reconstrói com vãos (apaga visualmente não dá: refaz por segmentos)
    BLK_TRIM(vp)
    segs=[(x0+WT,cL-1.2),(cL+1.2,cR-1.2),(cR+1.2,x1-WT)]
    for a,b in segs: wall(a,b,vp,vp+.3,0,Hw,'rfascia')
    for c in (cL,cR): wall(c-1.2,c+1.2,vp,vp+.3,3.0,Hw,'rfascia')
    for c,tx in ((cL,'sign_wm'),(cR,'sign_wf')):
        pan(tx,c,3.75,vp-.07,2.0,1.0,face_door(),th=.1)
        for xx in (c-1.25,c+1.25): nb(xx-.03,xx+.03,0,3.0,vp-.06,vp,'cyan' if c==cL else 'mag')
    wall(xm-.15,xm+.15,vp+.3,depth-WT,0,Hw,'rfascia')                          # divisor entre as duas salas
    # teto: faixas de luz
    for v in (1.4,2.8): nb(x0+1,x1-1,Hw-.05,Hw,v,v+.12,'cyan')
    for (a,b) in ((x0+WT+.5,xm-.6),(xm+.6,x1-WT-.5)):
        for v in (vp+1.3,vp+3.2): nb(a,b,Hw-.05,Hw,v,v+.12,'cyan' if a<xm else 'mag')
    # luzes
    for xx in (x0+5,xm,x1-5): lt(xx,3.8,1.9,(.9,.8,1.),1.3,10)
    lt(cL,3.8,vp+3,CY,1.4,10); lt(cR,3.8,vp+3,MG,1.4,10)
    if kind=='vest': vest_rooms(x0,x1,xm,vp,depth,cL,cR,dcx)
    elif kind=='chuv': chuv_rooms(x0,x1,xm,vp,depth,cL,cR,dcx)
    else: wc_rooms(x0,x1,xm,vp,depth,cL,cR,dcx)
    exterior(name,x0,x1,zd,d,depth,dcx,kind)
    roof(x0,x1,zd,d,depth,dcx,kind,stair)
def BLK_TRIM(vp):
    """remove a colisão da divisória inteira (feita acima) para recortar as portas"""
    a,b=zr(vp,vp+.3)
    for i in range(len(BLK)-1,-1,-1):

        k=BLK[i]
        if abs(k['z']-(a+b)/2)<.01 and abs(k['d']-.3)<.01 and k['y0']<DK+.1:
            del BLK[i]; break

def lobby(x0,x1,xm,vp,depth,dcx,kind):
    pass

def vest_rooms(x0,x1,xm,vp,depth,cL,cR,dcx):
    # --- lobby: balcão de recepção, sofás, máquina de bebidas, armários de visitante ---
    bx(x0+.8,x0+5.4,0,1.1,1.0,1.8,'rfascia',top='rstage',s=2); nb(x0+.8,x0+5.4,.1,.17,1.8,1.84,'mag'); nb(x0+.8,x0+5.4,1.1,1.14,1.0,1.8,'cyan')
    pan('sign_lock',x0+3.1,2.7,vp-.07,3.0,1.5,face_door(),th=.1)
    for k in range(3): bx(x0+1.2+k*1.4,x0+1.8+k*1.4,1.1,1.55,1.2,1.55,'rmetal',sol=False,s=1)  # totens/tablets
    for sx in (x1-3.4,):
        bx(sx,sx+2.6,0,.45,.55,1.3,'rfascia',top='rstage',s=2); bx(sx,sx+2.6,.45,1.0,.55,.9,'rfascia',top='rstage',s=2); nb(sx,sx+2.6,.05,.1,1.3,1.34,'cyan')
    # máquina de bebidas
    bx(xm+1.0,xm+2.2,0,2.1,.5,1.3,'rmetal',top='rmetal',s=1.5); pan('sign_bar',xm+1.6,1.3,1.33 if CUR['d']>0 else 1.33,.9,.8,face_deep(),th=.08)
    nb(xm+1.0,xm+2.2,2.1,2.15,.5,1.3,'mag')
    # --- as duas salas (espelhadas) ---
    for (xa,xb,col,cc) in ((x0+WT+.15,xm-.3,'cyan',cL),(xm+.3,x1-WT-.15,'mag',cR)):
        v0=vp+.3
        for (a,b) in ((xa,cc-1.3),(cc+1.3,xb)): lockers(a,b,v0+.0,+1,col)
        for (a,b) in ((xa+.2,cc-1.7),(cc+1.7,xb-.2)): bench(a,b,v0+1.5)
        # ilha de armários baixos no meio
        bench(cc-1.5,cc+1.5,v0+3.0)
        # chuveiros no fundo (metade) e lavatórios na outra metade
        shower_row(xa,xa+(xb-xa)*.55,depth-WT,4)
        sinks(xa+(xb-xa)*.62,xb-.2,depth-WT-.62,2,depth-WT,-1)
        # espelho de corpo inteiro e luz
        lt(cc,3.6,v0+1.2,CY if col=='cyan' else MG,1.4,9); lt(cc,3.6,v0+3.8,CY if col=='cyan' else MG,1.2,8)
        bx(xb-.06 if xb>xm else xa,xb if xb>xm else xa+.06,.2,2.3,v0+3.3,v0+4.3,'wall_cyan',sol=False,s=1)

def chuv_rooms(x0,x1,xm,vp,depth,cL,cR,dcx):

    # lobby: sauna à direita, descanso à esquerda
    sa,sb=x1-WT-4.2,x1-WT-.1
    bx(sa,sb,0,3.0,.1,vp-.1,'crate',top='rmetal',s=2); bx(sa-.04,sa,0,3.0,.1,vp-.1,'rpipe',sol=False,s=1)
    bx(sa+.1,sb-.1,.5,.62,.4,vp-.4,'crate',sol=False,s=1); bx(sa+.1,sb-.1,1.1,1.22,.4,vp-.4,'crate',sol=False,s=1)  # bancos da sauna
    pan('sign_sauna',sa+2.0,3.65,vp-.07 if False else .12,2.0,1.0,face_deep() if False else face_door() if False else face_deep(),th=.1)
    # porta da sauna (frente para a frente do prédio)
    bx(sa+.9,sa+1.9,0,2.3,.0,.1,'neon_mag',sol=False,s=1)
    lt(sa+2,2.0,vp/2,(1.,.55,.2),1.6,7)
    for k in range(4): nb(sa+.1+k*.9,sa+.2+k*.9,.2,2.8,vp-.12,vp-.1,'mag')
    for sx in (x0+1.0,x0+3.8):
        bx(sx,sx+2.2,0,.45,.5,1.2,'rfascia',top='rstage',s=2); bx(sx,sx+2.2,.45,1.0,.5,.85,'rfascia',top='rstage',s=2); nb(sx,sx+2.2,.05,.1,1.2,1.24,'mag')
    bx(x0+3.0,x0+3.6,0,.4,1.6,2.2,'rfascia',top='rstage',s=1,sol=False)
    # tanque de imersão fria ao centro
    bx(xm-2.2,xm+1.4,0,.7,1.2,2.8,'pool_tile',top='pool_tile',s=2); nb(xm-2.25,xm+1.45,.7,.76,1.15,1.2,'cyan'); nb(xm-2.25,xm+1.45,.7,.76,2.8,2.85,'cyan')
    for (xa,xb,col) in ((x0+WT+.15,xm-.3,'cyan'),(xm+.3,x1-WT-.15,'mag')):
        v0=vp+.3
        shower_row(xa,xb,depth-WT,8)
        shower_row(xa,xb,v0+.0+1.55,0) if False else None
        for (a,b) in ((xa+.2,xb-.2),): bench(a,b,v0+.9)
        # cabides e toalheiros na parede da divisória
        for i in range(int((xb-xa)/.7)):
            xx=xa+.4+i*.7
            if abs(xx-(cL if col=='cyan' else cR))<1.5: continue
            bx(xx,xx+.05,1.7,1.78,v0,v0+.15,'rpipe',sol=False,s=1); bx(xx-.1,xx+.15,1.6,1.62,v0,v0+.18,'rpipe',sol=False,s=1)
        lt((xa+xb)/2,3.6,v0+1.5,CY if col=='cyan' else MG,1.4,9); lt((xa+xb)/2,3.6,depth-WT-2,CY,1.3,9)
        # vapor: faixa translúcida pulsante
        for k in range(3): nb(xa+.5+k*(xb-xa)/3,xa+.5+k*(xb-xa)/3+.8,Hw_(),Hw_()+.05,depth-WT-2.2,depth-WT-1.8,'cyan')
def Hw_(): return HB-.5-.05

def wc_rooms(x0,x1,xm,vp,depth,cL,cR,dcx):
    # lobby: bancada de lavatórios com espelhos nas duas paredes, secadores de mão e bebedouro
    sinks(x0+WT+.4,cL-1.6,vp-.65,2,vp,+1)

    sinks(cL+1.6,cR-1.6,vp-.65,3,vp,+1)
    sinks(cR+1.6,x1-WT-.4,vp-.65,2,vp,+1)
    for c in (cL-2.2,cR+2.2): bx(c-.15,c+.15,1.2,1.5,vp-.3,vp-.0,'rmetal',sol=False,s=1)
    # bebedouro e bancos na lateral
    bx(xm-.6,xm+.6,0,1.0,.4,1.0,'rfascia',top='rstage',s=1.5); nb(xm-.6,xm+.6,1.0,1.05,.4,1.0,'cyan')
    for sx in (x0+1.0,x1-3.0):
        bench(sx,sx+2.0,.5,.5)
    for (xa,xb,col,he) in ((x0+WT+.15,xm-.3,'cyan',True),(xm+.3,x1-WT-.15,'mag',False)):
        v0=vp+.3; vb=depth-WT
        # 4 cabines no fundo
        n=4; cw=(xb-xa)/n
        for i in range(n): stall(xa+i*cw,xa+(i+1)*cw,vb-2.0,vb,col)
        # lavatórios extras na parede da divisória, junto à porta
        if he:
            urinals(xb,4,v0+.8,.95,+1)
            sinks(xa+.3,xa+2.6,v0+.15,2,v0,-1,mir=False)
        else:
            # penteadeira: bancada com espelho grande
            bx(xa+.3,xb-.3,.4,.46,v0+.4,v0+.9,'rfascia',top='rstage',s=1.5)
            for k in range(5): bx(xa+.6+k*1.1,xa+.9+k*1.1,.0,.4,v0+.5,v0+.8,'rfascia',top='rstage',s=1,sol=False)
        lt((xa+xb)/2,3.6,v0+2,CY if col=='cyan' else MG,1.4,9); lt((xa+xb)/2,3.6,vb-2.5,CY if col=='cyan' else MG,1.3,9)
        # espelho longo no lado do corredor
        pan('wall_cyan',(xa+xb)/2 if False else xa+(xb-xa)*.5,1.7,v0+.05,3.8,1.5,face_deep(),th=.1) if not he else None
        bx(xa,xa+.06,.3,2.4,v0+1.0,v0+4.0,'wall_cyan',sol=False,s=1)

# ---------- exterior ----------
def exterior(name,x0,x1,zd,d,depth,dcx,kind):
    fo=face_door()                                                           # voltada para dentro; para fora é o oposto
    fout='+z' if d<0 else '-z'
    tex={'vest':'sign_vest','chuv':'sign_chuv','wc':'sign_wc'}[kind]
    # placa acima da porta + marquise
    pan(tex,dcx,4.15,-.08,3.0,1.5,fout,th=.1)

    bx(dcx-2.2,dcx+2.2,3.05,3.17,-1.5,0,'rfascia',top='rmetal',s=2,sol=False)
    nb(dcx-2.2,dcx+2.2,3.0,3.05,-1.52,-1.46,'cyan'); nb(dcx-2.2,dcx-2.14,3.0,3.17,-1.5,0,'mag'); nb(dcx+2.14,dcx+2.2,3.0,3.17,-1.5,0,'mag')
    for sx in (-1,1):
        a,b=zr(-1.4,-.05)
        beam((dcx+sx*2.1,DK+3.05,Zw(-1.4)),(dcx+sx*2.1,DK+4.3,Zw(-.05)),.04,'rpipe')
    lt(dcx,3.0,-1.2,CY,1.4,9); lt(dcx-6,3.0,-2,MG,1.0,8); lt(dcx+6,3.0,-2,CY,1.0,8)
    # lixeiras, banco e vasos junto da fachada
    for sx in (dcx-3.2,dcx+3.2):
        cylv(sx,Zw(-.7),DK,DK+.9,.28,'rpipe',10,s=1)
        a,b=zr(-.7,-.7)
        box(sx-.3,sx+.3,DK+.9,DK+.95,Zw(-.7)-.3,Zw(-.7)+.3,'rmetal',sol=False,s=1)
        box(sx-.2,sx+.2,DK+.5,DK+.55,Zw(-.7)-.02,Zw(-.7)+.02,'neon_mag',sol=False)
    for sx in (dcx-6.5,):
        bx(sx,sx+2.2,.42,.5,-1.2,-.6,'rfascia',top='rmetal',s=1.5,sol=False)
        for xx in (sx+.15,sx+2.05): bx(xx-.04,xx+.04,0,.42,-1.1,-.7,'rmetal',sol=False,s=1)
    # ar-condicionados, tubulações e cabos na fachada
    for k,xx in enumerate((x0+2.0,x1-3.5)):
        a,b=zr(-.7,0)
        box(xx,xx+1.5,DK+2.4,DK+3.0 if False else DK+3.0,min(a,b),max(a,b),'rmetal',top='ac',s=1.5,sol=False)
        nb(xx+.1,xx+1.4,2.4,2.44,-.72,-.68,'cyan')
    for xx in (x0+.25,x1-.25):
        tube(xx,Zw(.0),DK,DK+HB,.07,'rpipe',8)
    for xx in (x0+7.0,x1-7.0):
        tube(xx,Zw(-.08),DK+.1,DK+HB-.6,.05,'rpipe',8)
    beam((x0,DK+HB-.7,Zw(-.1)),(x1,DK+HB-.9,Zw(-.1)),.03,'rpipe'); beam((x0,DK+HB-1.1,Zw(-.1)),(x1,DK+HB-1.25,Zw(-.1)),.02,'neon_mag')
    # grafites nas laterais e no fundo
    gt='graffiti' if kind!='chuv' else 'graffiti2'
    mid=Zw(depth/2)
    panel(gt,x1+.05,DK+2.0,mid,min(depth-1,6.0),3.2,'+x',th=.1,col_back='rmetal')
    panel('graffiti2' if gt=='graffiti' else 'graffiti',x0-.05,DK+2.0,mid,min(depth-1,6.0),3.2,'-x',th=.1,col_back='rmetal')
    pan('graffiti',x0+(x1-x0)*.3,2.2,depth+.05,5.0,3.0,'+z' if d>0 else '-z',th=.1)
    # letreiro vertical no canto

    pan({'vest':'sign_lock','chuv':'sign_sauna','wc':'sign_wc'}[kind],x1+.0,0,0,0,0,fout) if False else None
    panel({'vest':'sign_lock','chuv':'sign_sauna','wc':'sign_wc'}[kind],x1+.08,DK+4.2,Zw(1.6),1.8,.9,'+x',th=.1,col_back='rmetal')
    panel({'vest':'sign_lock','chuv':'sign_sauna','wc':'sign_wc'}[kind],x0-.08,DK+4.2,Zw(1.6),1.8,.9,'-x',th=.1,col_back='rmetal')

def roof(x0,x1,zd,d,depth,dcx,kind,stair):
    CUR['zd']=zd; CUR['d']=d
    yr=DK+HB; fout='+z' if d<0 else '-z'
    zf=Zw(.25); zb=Zw(depth-.15); xl=x0+.15; xr=x1-.15
    st=stair
    # guarda-corpo
    if st['axis']=='x':
        fenceY(xl,zf,st['xs']-.0,zf,yr)           # frente até a escada
        fenceY(xr,zf,xr,zb,yr); fenceY(xr,zb,xl,zb,yr); fenceY(xl,zb,xl,zf,yr)
    else:
        fenceY(xl,zf,xr,zf,yr); fenceY(xl,zb,xr,zb,yr); fenceY(xl,zb,xl,zf,yr)
        fenceY(xr,zb,xr,st['zs'],yr)
    # caixa d'água
    cx=x0+(x1-x0)*.78; cz=Zw(depth*.55)
    if kind!='wc':
        for sx in (-.7,.7):
            for sz in (-.7,.7): tube(cx+sx,cz+sz,yr,yr+1.2,.06,'rtruss',8)
        cylv(cx,cz,yr+1.2,yr+3.2,1.1,'corrug',18,s=2); box(cx-.78,cx+.78,yr+3.2,yr+3.28,cz-.78,cz+.78,'rmetal',sol=False,s=1)
        cylv(cx,cz,yr+2.0,yr+2.06,1.12,'neon_mag',18,s=1); solid(cx-1.1,cx+1.1,yr,yr+3.2,cz-1.1,cz+1.1)
        tube(cx+.0,cz+.0,yr+3.2,yr+3.9,.05,'rpipe',8)
    # unidades de ar-condicionado
    for k,xx in enumerate((x0+2.0,x0+5.0,x0+8.0) if kind!='wc' else (x0+1.5,x0+4.0)):
        zz=Zw(depth*.3)
        a,b=sorted((zz-.9,zz+.9)); box(xx,xx+2.0,yr,yr+1.3,a,b,'rmetal',top='ac',s=1.5,sol=True)
        neon(xx+.05,xx+1.95,yr+1.0,yr+1.05,a-.02,a+.02,'cyan',lt=False) if d>0 else neon(xx+.05,xx+1.95,yr+1.0,yr+1.05,b-.02,b+.02,'cyan',lt=False)
        light(xx+1,yr+1.6,zz,CY,.3,5)
    # claraboias luminosas
    for k in range(3):

        xx=x0+3+k*((x1-x0)-6)/2.5 if kind!='wc' else x0+3+k*4.5
        zz=Zw(depth*.78)
        a,b=sorted((zz-.8,zz+.8)); box(xx,xx+2.2,yr,yr+.2,a,b,'wall_cyan',top='wall_cyan',s=2,sol=False)
    # chaminés de ventilação
    for (xx,vv) in ((x0+(x1-x0)*.45,depth*.7),(x0+(x1-x0)*.5,depth*.4)):
        zz=Zw(vv); tube(xx,zz,yr,yr+1.6,.18,'rpipe',10); box(xx-.3,xx+.3,yr+1.6,yr+1.7,zz-.3,zz+.3,'rmetal',sol=False,s=1)
        tube(xx,zz,yr+1.7,yr+2.0,.05,'rpipe',8)
    # mastro de antena com luz vermelha
    ax=x1-1.2; az=Zw(depth-1.0)
    tube(ax,az,yr,yr+6.5,.05,'rtruss',8)
    for (hh,ww) in ((4.3,1.4),(5.2,1.0),(5.9,.7)): box(ax-ww/2,ax+ww/2,yr+hh,yr+hh+.04,az-.02,az+.02,'rpipe',sol=False,s=1)
    box(ax-.1,ax+.1,yr+6.5,yr+6.7,az-.1,az+.1,'neon_mag',sol=False); light(ax,yr+6.8,az,RD,.8,8)
    for (px,pz) in ((ax-2.5,az),(ax,az-d*2.5)): beam((ax,yr+6.0,az),(px,yr+.1,pz),.02,'rpipe')
    # letreiro grande no telhado
    tex={'vest':'sign_vest','chuv':'sign_chuv','wc':'sign_wc'}[kind]
    sw=6.0; sh=3.0; sx0=x0+(x1-x0)*.28 if kind!='wc' else x0+(x1-x0)*.5
    zz=Zw(1.2)
    for dx in (-sw/2+.3,sw/2-.3): tube(sx0+dx,zz,yr,yr+.7,.06,'rtruss',8)
    led_panel(tex,sx0,yr+.7+sh/2,zz,sw,sh,bezel=.15,th=.2) if fout=='+z' else None
    if fout!='+z':
        panel(tex,sx0,yr+.7+sh/2,zz,sw,sh,'-z',th=.2,col_back='rmetal')
        for (a,b,c,e) in ((sx0-sw/2-.15,sx0+sw/2+.15,yr+.7+sh,yr+.7+sh+.15),(sx0-sw/2-.15,sx0+sw/2+.15,yr+.55,yr+.7),(sx0-sw/2-.15,sx0-sw/2,yr+.7,yr+.7+sh),(sx0+sw/2,sx0+sw/2+.15,yr+.7,yr+.7+sh)):
            box(a,b,c,e,zz-.15,zz+.15,'rmetal',sol=False,s=1)
    light(sx0,yr+3,Zw(-1.5),CY if kind!='wc' else MG,1.4,12)
    # caixotes empilhados e tambor
    cz2=Zw(depth*.8); 
    for (xx,zz2,hh) in ((x1-2.8,Zw(depth*.85),1.0),(x1-3.9,Zw(depth*.88),1.0),(x1-3.3,Zw(depth*.86),2.0)):
        a,b=sorted((zz2-.5,zz2+.5)); box(xx,xx+1.0,yr+(hh-1.0),yr+hh,a,b,'crate',top='crate',s=1,sol=True)
    # luzes do deck
    light(x0+(x1-x0)*.5,yr+3,Zw(depth*.5),CY,1.0,14); light(x0+4,yr+2.5,Zw(depth*.5),MG,.8,10)

def stairs_to_roof(x0,x1,zd,d,stair):

    yr=DK+HB
    if stair['axis']=='x':
        c=zd-d*1.2; xs=stair['xs']
        flight('x',xs,1,15,.75,.36,DK,c,1.8,(True,True))
        a,b=sorted((c-.9,zd)); box(xs+11.25,x1+1.0,DK,yr,a,b,'rmetal',top='rdeck',s=3)
        neon(xs+11.25,x1+1.0,yr-.12,yr-.04,min(a,b)-.04,min(a,b),'cyan',lt=False)
        zf=c-d*.9
        fenceY(xs+11.25,zf,x1+1.0,zf,yr); fenceY(x1+1.0,zf,x1+1.0,zd,yr)
    else:
        c=x1+1.2; zs=stair['zs0']
        flight('z',zs,1,15,.75,.36,DK,c,1.8,(True,True))
        zend=zs+11.25
        box(x1,x1+2.1,DK,yr,zend,zd,'rmetal',top='rdeck',s=3)
        fenceY(x1+2.1,zend,x1+2.1,zd,yr); fenceY(x1+2.1,zend,x1+.0,zend,yr)

def lamp(x,z,col='cyan'):
    box(x-.35,x+.35,DK,DK+.35,z-.35,z+.35,'rmetal',top='rmetal',s=1,sol=False)
    tube(x,z,DK+.35,DK+4.4,.07,'rpipe',8)
    beam((x,DK+4.4,z),(x+.8,DK+4.7,z),.05,'rpipe')
    box(x+.55,x+1.05,DK+4.55,DK+4.65,z-.2,z+.2,'neon_'+('cyan' if col=='cyan' else 'mag'),sol=False)
    light(x+.8,DK+4.2,z,CY if col=='cyan' else MG,.9,9)
    solid(x-.3,x+.3,DK,DK+4.4,z-.3,z+.3)

def bench_out(x,z,along='x'):
    if along=='x':
        box(x-1.0,x+1.0,DK+.45,DK+.55,z-.3,z+.3,'rfascia',top='rmetal',s=1.5)
        for xx in (x-.8,x+.8): box(xx-.05,xx+.05,DK,DK+.45,z-.25,z+.25,'rmetal',sol=False,s=1)
        box(x-1.0,x+1.0,DK+.55,DK+1.0,z-.32,z-.26,'rfascia',sol=False,s=1.5)
    solid(x-1.0,x+1.0,DK,DK+.6,z-.3,z+.3)

def crates(x,z):
    for (dx,dz,h) in ((0,0,1),(1.05,.1,1),(.5,.05,2)):
        a=x+dx; box(a,a+1.0,DK+(h-1),DK+h,z,z+1.0,'crate',top='crate',s=1,sol=True)

def pool_side_props():
    """postes, bancos e caixotes espalhados nos espaços abertos entre os prédios"""
    for k,(x,z) in enumerate(((35.0,16.0),(35.0,-24.0),(76.0,-26.0),(82.0,12.0),
                              (40.0,28.0),(-8.0,22.0),(-20.0,10.0),(-20.0,28.0),(60.0,-27.0))):
        lamp(x,z,'cyan' if k%2==0 else 'mag')
    for (x,z) in ((-12.0,26.0),(-3.0,26.0),(36.0,24.0),(66.0,-28.5),(-22.0,18.0)):
        bench_out(x,z)
    for (x,z) in ((-27.0,28.0),(44.0,26.0),(72.0,-31.0)): crates(x,z)

def build():
    S5.build()
    # v17: SÓ os banheiros, encostados na borda norte (z=-46), longe do palco (x<21) e da piscina/bar (laje até z=-19,5)
    stX=dict(axis='x',xs=55.0)
    building('banheiros',46.0,66.0,-34.0,-1,11.8,51.0,'wc',stX)
    stairs_to_roof(46.0,66.0,-34.0,-1,stX)
    pool_side_props()
    S5.GLOW['rstage']=.75; S5.GLOW['rfascia']=.8
