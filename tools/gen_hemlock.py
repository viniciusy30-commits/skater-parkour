#!/usr/bin/env python3
"""Gera app/src/main/assets/g/hemlock.json: arena compacta inspirada na fase Hemlock de Dead as Disco
(estacao de metro subterranea, grafite neon, trilhos como pista de mosh, trem parado, plateia ao fundo, palco no alto)."""
import json, random
R = random.Random(7)
def C(h):
    v = int(h.lstrip('#'), 16) | 0xff000000
    return v - (1 << 32) if v >= 1 << 31 else v
ACID=C('39ff88'); MAG=C('ff3df0'); YEL=C('ffd23d'); ORA=C('ff6a2d'); CYA=C('2de2ff'); VIO=C('b070ff')
RED=C('ff3d4d'); BLU=C('3d7bff'); WHT=C('e8e8f0'); GRY=C('8a8fa8'); BRN=C('7a4a2a'); NAV=C('2a2f45')
BLO,PAR,MUR,PIL,RAM,BAR = 0,1,2,3,4,5
B = []
def blk(k,x,z,w,d,h,y0=0,c=NAV,t=0,s=0,r=0):
    B.append(dict(k=k,x=round(x,3),z=round(z,3),w=round(w,3),d=round(d,3),h=round(h,3),y0=round(y0,3),c=c,t=t,s=s,r=r))
def box(x0,x1,z0,z1,top,base=0,c=NAV,t=0,k=BLO,s=0,r=0):
    blk(k,(x0+x1)/2,(z0+z1)/2,x1-x0,z1-z0,top,base,c,t,s,r)

PH=1.1      # altura das plataformas
TR=3.4      # topo do trem
# ---- plataforma-ilha central (palco da luta) ----
box(-8,8,-28,20,PH,0,NAV,0)
for sx in (-1,1):                       # faixa tatil amarela na borda
    box(sx*7.4 if sx>0 else -8, 8 if sx>0 else -7.4, -28,20, PH+0.02,0,YEL,2)
box(-8,8,-28,-27.4,PH+0.02,0,YEL,2)
# losangos de luz no piso (pista de mosh)
for i,z in enumerate(range(-22,16,6)):
    box(-2.2,2.2,z-1.1,z+1.1,PH+0.03,PH,[MAG,CYA,ACID,ORA,VIO,YEL,RED][i%7],3)
# ---- plataformas externas (plateia) ----
for sx in (-1,1):
    x0,x1=(16,24) if sx>0 else (-24,-16)
    box(x0,x1,-30,22,PH,0,GRY,1)
    e0,e1=(16,16.6) if sx>0 else (-16.6,-16)
    box(e0,e1,-30,22,PH+0.02,0,YEL,2)
    # mureta/grade de protecao (grind)
    bx=16.9 if sx>0 else -16.9
    box(bx-0.15,bx+0.15,-29,21,PH+0.86,PH,ORA,2,MUR)
# ---- trilhos (chao) ----
for tx in (-12,12):
    for dx in (-1.8,1.8):
        box(tx+dx-0.1,tx+dx+0.1,-30,22,0.16,0,GRY,1)
    for z in range(-29,22,2):
        box(tx-2.4,tx+2.4,z-0.25,z+0.25,0.08,0,BRN,1)
    box(tx-0.15,tx+0.15,-30,22,0.1,0,RED,1)        # terceiro trilho (aviso)
    for z in (-28,-14,0,14):                         # lampadas de aviso do trem
        box(tx-0.5,tx+0.5,z-0.3,z+0.3,0.22,0.08,RED if tx<0 else ORA,1)
# ---- trem parado na via direita (teto rolavel) ----
cars=[(-26,-16.4),(-15.4,-5.8),(-4.8,4.8),(5.8,15.4)]
for i,(z0,z1) in enumerate(cars):
    col=[ACID,CYA,MAG,ACID][i%4]
    box(9.2,14.8,z0,z1,TR,0.55,NAV,0)                     # corpo
    box(9.1,14.9,z0+0.2,z1-0.2,TR+0.14,TR-0.1,col,1)      # faixa do teto
    box(9.4,14.6,z0+0.4,z1-0.4,0.6,0.2,GRY,1)             # truques
    zc=(z0+z1)/2
    for j in range(4):                                    # janelas no lado da plataforma
        zz=z0+1.2+j*(z1-z0-2.4)/3
        box(9.1,9.22,zz-0.55,zz+0.55,2.9,1.7,[YEL,CYA,MAG,YEL][(i+j)%4],1)
        box(14.78,14.9,zz-0.55,zz+0.55,2.9,1.7,YEL,1)
    box(9.05,9.2,zc-0.5,zc+0.5,2.7,0.6,WHT,1)             # porta
    box(9.0,9.1,z0+0.4,z1-0.4,1.05,0.95,col,1)           # tira neon do rodape
    box(11,13,z0+1.5,z0+2.3,TR+0.9,TR+0.14,GRY,1)         # ar-condicionado no teto
    box(11,13,z1-2.3,z1-1.5,TR+0.9,TR+0.14,GRY,1)
# farol do trem que chega na via esquerda
box(9.2-24,14.8-24,-26,-16.4,TR,0.55,NAV,0)
box(-14.9,-9.1,-26.2,-26,TR-0.8,TR-1.4,YEL,1)
box(-14.9,-9.1,-16.4,-16.2,2.9,1.7,CYA,1)
box(-14.6,-9.4,-26.2,-26.0,2.0,1.2,WHT,3)
# paragens de via (buffer) no fundo
for tx in (-12,12):
    box(tx-2.4,tx+2.4,21.0,22,1.6,0,YEL,2); box(tx-2.4,tx+2.4,20.7,21.0,1.7,1.3,RED,1)
# ---- colunas com vigas ----
for z in (-24,-15,-6,3,12):
    for sx in (-7.2,7.2):
        blk(PIL,sx,z,1.0,1.0,8.0,PH,GRY,1)
        box(sx-0.7,sx+0.7,z-0.7,z+0.7,PH+0.5,PH,YEL,2)
    box(-8,8,z-0.25,z+0.25,8.3,7.6,GRY,0)               # viga transversal
    box(-8,8,z-0.1,z+0.1,7.6,7.5,MAG if (z//3)%2 else CYA,3)
for sx in (-1,1):
    box(sx*7.2-0.25,sx*7.2+0.25,-28,20,7.9,7.6,NAV,0)   # viga longitudinal
# ---- palco do Hemlock ----
box(-14,14,20,31,3.2,0,NAV,0)
box(-14,14,19.7,20,3.25,0.2,MAG,3)
box(-6,6,15,20,3.2,PH,VIO,0,BLO,1,0)                       # escada para o palco (sobe para +z)
for sx in (-9,9):                                           # pilhas de caixas de som
    box(sx-1.5,sx+1.5,21,23.2,5.9,3.2,GRY,3); box(sx-1.5,sx+1.5,21,23.2,4.2,3.2,ACID,2)
    box(sx-1.4,sx+1.4,23.2,24.4,4.6,3.2,NAV,3)
    box(sx-1.0,sx+1.0,21.2,23.0,7.6,5.9,GRY,3)
for sx in (-3.6,3.6):                                       # retornos de palco
    box(sx-0.7,sx+0.7,17.5,18.7,4.0,3.2,YEL,1)
box(-2.5,2.5,25.5,29.5,3.7,3.2,CYA,3)                      # praticavel da bateria
for dx,dz in ((-1.2,0),(1.2,0),(0,1.3),(-1.8,1.6),(1.8,1.6)):
    blk(PIL,dx,27.5+dz,0.9,0.9,4.4,3.7,ORA,1)
blk(PIL,0,18.2,0.2,0.2,4.9,3.2,WHT,1)                       # microfone
box(-12,12,31,32,12.2,3.2,MAG,3,PAR)                         # telao LED gigante
box(-11.6,11.6,30.6,31,11.7,3.6,ACID,3)
for i in range(7):                                          # trelica de luz
    box(-13.5,13.5,19+i*2.2,19.3+i*2.2,8.7,8.4,GRY,0) if i%2==0 else None
for i,x in enumerate(range(-12,13,3)):
    box(x-0.3,x+0.3,24.7,25.3,8.4,7.4,[MAG,CYA,YEL,ACID,ORA][i%5],1)
# ---- mezaninos laterais + passarela ----
for sx in (-1,1):
    x0,x1=(18,23.6) if sx>0 else (-23.6,-18)
    box(x0,x1,-10,16,4.6,4.1,NAV,0)
    box(x0,x1,-10,16,4.62,4.58,ACID if sx>0 else CYA,2)
    ex=(x0,x1)
    box(x0,x1,-16,-10,4.6,PH,VIO,0,BLO,1,0)                # escada sobe para +z
    for z in (-9,15):
        blk(PIL,x0+0.4,z,0.6,0.6,4.1,PH,GRY,1); blk(PIL,x1-0.4,z,0.6,0.6,4.1,PH,GRY,1)
    bx=x0+0.1 if sx>0 else x1-0.1
    box(bx-0.1,bx+0.1,-10,16,5.5,4.6,YEL,1,MUR)
    box(-24+0.5 if False else x0,x1,16,16.4,5.6,4.6,MAG,1)
box(-18,18,14.2,16.6,4.6,4.1,NAV,0)                          # passarela sobre o trem
box(-18,18,14.2,14.4,5.5,4.6,CYA,3); box(-18,18,16.4,16.6,5.5,4.6,CYA,3)
box(-18,18,14.4,16.4,4.62,4.58,YEL,2)
# ---- quiosques, bancos, maquinas, catracas ----
for x in (-6.1,6.1):
    for z in (-20,-10,0):
        box(x-0.3,x+0.3,z-1.2,z+1.2,PH+0.55,PH,BRN,1)     # banco
        box(x-0.35 if x>0 else x-0.3,x+0.3 if x>0 else x-0.2,z-1.2,z+1.2,PH+1.2,PH+0.55,ORA,1)
for x,z,c in ((-6.6,-27,MAG),(-5.2,-27,CYA),(6.6,-27,ACID)):  # maquinas de bebida (Power Juice)
    box(x-0.55,x+0.55,z-0.5,z+0.1,PH+2.1,PH,c,3)
box(-1.5,1.5,-27.6,-26.4,PH+2.6,PH,YEL,0)                  # bilheteria
box(-1.4,1.4,-26.6,-26.4,PH+2.3,PH+1.5,WHT,3)
for i in range(5):                                           # catracas
    blk(MUR,-4+i*2,-23,0.9,0.18,1.0,PH,RED if i%2 else ACID,1)
for x,z in ((-6.4,-17),(6.4,-17),(-6.4,9),(6.4,9)):           # lixeiras
    blk(PIL,x,z,0.6,0.6,1.5,PH,GRN if False else ACID,1)
# placas e cartazes (anuncio Power Juice, avisos)
for z,c in ((-22,YEL),(-4,MAG),(10,CYA)):
    for sx in (-1,1):
        box(sx*23.6-0.1 if sx>0 else -23.9,sx*23.9 if sx>0 else -23.6,z-2,z+2,PH+4.5,PH+2.2,c,3,PAR)
# ---- grafite nas paredes (paineis finos) ----
pal=[MAG,ACID,CYA,ORA,VIO,YEL,RED,BLU]
for z in range(-28,30,5):
    for sx in (-1,1):
        c=pal[R.randrange(8)]; h=R.choice([2.5,3.4,4.2])
        box(23.75 if sx>0 else -24.0,24.0 if sx>0 else -23.75,z,z+4.2,PH+h,PH+0.2,c,2,PAR)
for x in range(-22,22,6):
    box(x,x+5,-31.9,-31.6,PH+R.choice([3,4,5]),PH+0.3,pal[R.randrange(8)],2,PAR)
# ---- plateia (silhuetas) encostada nas paredes ----
for sx in (-1,1):
    for i in range(22):
        z=-26+i*2.1+R.uniform(-0.3,0.3); x=sx*R.uniform(21.2,22.8)
        if -10<z<16 and False: continue
        h=R.uniform(1.6,1.95)
        blk(PIL,x,z,0.65,0.65,h,PH,[NAV,VIO,BLU,BRN,GRY][R.randrange(5)],1)
        blk(PIL,x,z,0.3,0.3,h+0.35,h,[MAG,CYA,ACID,ORA][R.randrange(4)],1)   # cabeca/cabelo neon
# ---- mosh pit: argolas baixas ao redor dos pontos de luta ----
for (cx,cz) in ((0,-9),(0,6)):
    for a in range(8):
        import math
        x=cx+math.cos(a*math.pi/4)*5.2; z=cz+math.sin(a*math.pi/4)*5.2
        box(x-0.18,x+0.18,z-0.18,z+0.18,PH+0.1,PH,[MAG,CYA][a%2],1)
# barras de grind sobre os trilhos
B_ = [dict(k=BAR,x=12,z=-1,w=4,d=0.2,h=2.75,y0=0,c=CYA,t=0,s=0,r=0),
      dict(k=BAR,x=-12,z=-8,w=4,d=0.2,h=2.75,y0=0,c=MAG,t=0,s=0,r=0),
      dict(k=BAR,x=-12,z=8,w=4,d=0.2,h=2.75,y0=0,c=ACID,t=0,s=0,r=0)]
B.extend(B_)
# rampas de acesso entre via e plataforma
blk(RAM,-10.4,-14,3.0,1.1,1.1,0,YEL,0)

lv=dict(name='HEMLOCK: ESTAÇÃO DEVO',floor=0,border=True,sizeW=48,sizeD=64,wallColor=ACID,blocks=B,
 cps=[dict(x=0,z=-4,y=PH,yaw=0),dict(x=0,z=16,y=PH,yaw=0),dict(x=20,z=2,y=4.6,yaw=0)],
 spawn=dict(x=0,z=-25,y=PH,yaw=0),goal=dict(x=0,z=27,y=3.2,yaw=0),goalR=3.0,
 waves=[dict(x=0,z=-9,y=PH,r=6.5,lock=True,rounds=[[2,0],[3,0],[2,1]]),
        dict(x=0,z=6,y=PH,r=6.5,lock=True,rounds=[[3,1],[2,2]]),
        dict(x=0,z=24,y=3.2,r=7,lock=True,rounds=[[3,1],[2,2],[4,2]])])
json.dump(lv,open('/home/claude/out/app/src/main/assets/g/hemlock.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(B),'blocos')
