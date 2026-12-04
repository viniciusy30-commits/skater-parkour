# v22: CLUBE NOTURNO FECHADO
#  - casca fechada (paredes + teto alto) em volta da pista e do palco
#  - piscina de fundo de vidro como TETO da pista (a água aparece por baixo, para quem dança)
#  - mezanino em U em volta (lados + fundo), com duas escadas, lounge, cabanas e espreguiçadeiras
#  - banheiros DENTRO do clube (embaixo do mezanino oeste), bar embaixo do mezanino leste
#  - foyer com piso de LED e porta de entrada ao sul
import math
import numpy as np
from scene5 import *
import scene5 as S5
import scene6 as S6

# ---------- medidas ----------
XH0, XH1 = -30.0, 30.0          # paredes internas leste/oeste
ZH0, ZH1 = -36.2, 24.0          # parede de trás do palco / parede da entrada
RT = DK + 25.0                  # teto
UYc = DK + 9.0                  # piso do mezanino (= borda da piscina)
SLb = 1.2                       # espessura da laje
CLs = UYc - SLb                 # face de baixo da laje
PD = 3.2                        # profundidade da piscina
YB = UYc - PD                   # fundo de vidro
PX0, PX1, PZ0, PZ1 = -12.0, 12.0, 3.0, 15.0
XB = -16.6                      # face interna da parede-porta dos banheiros
HC = DK + 4.4                   # teto dos banheiros
DOORW = 4.0                     # meia largura da porta de entrada
CC = ('cyan', 'mag')


def N(x0, x1, y0, y1, z0, z1, col='cyan'):
    neon(x0, x1, y0, y1, z0, z1, col, lt=False)


def pic(tex, cx, cy, cz, w, h, face, th=.1):
    """placa luminosa (UV 0..1). Nas faces +x e -z a caixa do gerador espelha o texto: aqui o U é invertido"""
    if face in ('+z', '-x'):
        panel(tex, cx, cy, cz, w, h, face, th=th, col_back='rmetal'); return
    if face == '+x':
        box(cx - th / 2, cx + th / 2, cy - h / 2, cy + h / 2, cz - w / 2, cz + w / 2, 'rmetal', sol=False, skip=('+x',), s=2, sub=3)
        quad(tex, (cx + th / 2, cy - h / 2, cz + w / 2), (0, 0, -w), (0, h, 0), (1, 0, 0), fit=True, sub=3)
    else:
        box(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, cz - th / 2, cz + th / 2, 'rmetal', sol=False, skip=('-z',), s=2, sub=3)
        quad(tex, (cx + w / 2, cy - h / 2, cz - th / 2), (-w, 0, 0), (0, h, 0), (0, 0, -1), fit=True, sub=3)


# ---------- casca ----------
def shell():
    W = .6
    box(XH0 - W, XH0, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=4)
    box(XH1, XH1 + W, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=4)
    box(XH0, XH1, DK, RT, ZH0 - W, ZH0, 'rfascia', top='rmetal', s=4)
    box(XH0, -DOORW, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=4)
    box(DOORW, XH1, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=4)
    box(-DOORW, DOORW, DK + 6.0, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=4)
    box(XH0 - W, XH1 + W, RT, RT + .8, ZH0 - W, ZH1 + W, 'rmetal', top='rmetal', s=6)
    # faixas de LED nas paredes (4 alturas) e nervuras verticais
    for k, yy in enumerate((3.2, 9.6, 15.5, 21.5)):
        c = CC[k % 2]
        N(XH0, XH0 + .07, DK + yy, DK + yy + .12, ZH0, ZH1, c)
        N(XH1 - .07, XH1, DK + yy, DK + yy + .12, ZH0, ZH1, c)
        N(XH0, XH1, DK + yy, DK + yy + .12, ZH0, ZH0 + .07, c)
        N(XH0, -DOORW, DK + yy, DK + yy + .12, ZH1 - .07, ZH1, c)
        N(DOORW, XH1, DK + yy, DK + yy + .12, ZH1 - .07, ZH1, c)
    for i, zz in enumerate(range(-32, 24, 6)):
        c = CC[i % 2]
        for (a, b) in ((XH0, XH0 + .07), (XH1 - .07, XH1)):
            N(a, b, DK + .4, RT - 1.0, zz - .06, zz + .06, c)
    for i, xx in enumerate(range(-24, 25, 8)):
        if abs(xx) < DOORW + 1: continue
        N(xx - .06, xx + .06, DK + .4, RT - 1.0, ZH1 - .07, ZH1, CC[i % 2])
    # grade de neon no teto
    for zz in range(-32, 24, 8): N(XH0 + 1, XH1 - 1, RT - .06, RT, zz - .05, zz + .05, 'cyan')
    for i, xx in enumerate(range(-24, 25, 12)): N(xx - .05, xx + .05, RT - .06, RT, ZH0 + 1, ZH1 - 1, 'mag')
    # placa DJ sobre o palco e placa de saída
    pic('sign_dj', 0, DK + 21.0, ZH0 + .1, 8.0, 4.0, '+z', th=.2)
    pic('sign_exit', 0, DK + 7.2, ZH1 - .06, 3.2, 1.6, '-z', th=.1)
    for xx in (-DOORW - .15, DOORW + .05): N(xx, xx + .1, DK, DK + 6.1, ZH1 - .08, ZH1 + .66, 'mag')
    N(-DOORW - .15, DOORW + .15, DK + 6.0, DK + 6.12, ZH1 - .08, ZH1 + .66, 'cyan')
    # luzes de lavagem das paredes
    for (x, z, c) in ((-28.5, -28, CY), (28.5, -28, MG), (-28.5, -4, MG), (28.5, -4, CY), (-28.5, 14, CY), (28.5, 14, MG)):
        light(x, DK + 13, z, c, 1.3, 16)
    for (x, c) in ((-18, MG), (0, PU), (18, CY)): light(x, DK + 22, -6, c, 1.4, 22)


def ball(x, y, z, r=1.3):
    nl, ns = 10, 18
    for i in range(nl):
        a0 = -math.pi / 2 + math.pi * i / nl
        a1 = -math.pi / 2 + math.pi * (i + 1) / nl
        ya, yb = y + r * math.sin(a0), y + r * math.sin(a1)
        ra, rb = r * math.cos(a0), r * math.cos(a1)
        for j in range(ns):
            t0 = 2 * math.pi * j / ns; t1 = 2 * math.pi * (j + 1) / ns
            p00 = V((x + ra * math.cos(t0), ya, z + ra * math.sin(t0)))
            p10 = V((x + ra * math.cos(t1), ya, z + ra * math.sin(t1)))
            p01 = V((x + rb * math.cos(t0), yb, z + rb * math.sin(t0)))
            c = (p00 + p10 + p01) / 3 - V((x, y, z)); nn = c / (np.linalg.norm(c) + 1e-9)
            quad('rtruss', p00, p10 - p00, p01 - p00, nn, su=1, sv=1, ax=(0, 1), sub=9)
    tube(x, z, y + r, RT, .03, 'rpipe', 6)
    light(x, y - 1.2, z, (1., .95, 1.), 1.6, 18)


# ---------- mezanino + piscina ----------
def mezzanine():
    y0 = CLs
    for (a, b, c, d) in ((-30.0, -12.0, 5.0, 24.0), (-26.6, -12.0, -9.0, 5.0),
                         (12.0, 30.0, 5.0, 24.0), (12.0, 26.6, -9.0, 5.0), (-12.0, 12.0, 15.0, 24.0)):
        box(a, b, y0, UYc, c, d, 'rmetal', top='rdeck', s=4)
    # escadas laterais (do chão da pista até o mezanino)
    flight('z', -13.0, 1, 24, .75, .375, DK, -28.1, 3.0, (True, True))
    flight('z', -13.0, 1, 24, .75, .375, DK, 28.1, 3.0, (True, True))
    for s in (-1, 1):
        fenceY(s * 26.7, -9, s * 26.7, 5, UYc)
        fenceY(s * 26.6, -9, s * 12.1, -9, UYc)
        fenceY(s * 12.1, -9, s * 12.1, PZ0 - .6, UYc)
    # fachada neon da laje, voltada para a pista
    for s in (-1, 1):
        a, b = sorted((s * 12.0, s * 12.07))
        N(a, b, CLs + .1, CLs + .22, -9, PZ0, 'cyan' if s < 0 else 'mag')
        a, b = sorted((s * 26.6, s * 26.67))
        N(a, b, CLs + .1, CLs + .22, -9, 5, 'mag' if s < 0 else 'cyan')
    N(-26.6, -12, CLs + .1, CLs + .22, -9.07, -9.0, 'cyan'); N(12, 26.6, CLs + .1, CLs + .22, -9.07, -9.0, 'mag')
    N(-12, 12, CLs + .1, CLs + .22, ZH1 - .07, ZH1, 'cyan')
    # colunas sob as bordas da laje
    for s in (-1, 1):
        for zz in (-8.0, -1.5, 3.6):
            a = s * 12.4
            box(a - .35, a + .35, DK, CLs, zz - .35, zz + .35, 'rmetal', top='rmetal', s=2)
            N(a - .37, a - .33, DK + .3, CLs - .3, zz - .2, zz + .2, 'cyan')
            N(a + .33, a + .37, DK + .3, CLs - .3, zz - .2, zz + .2, 'mag')


def pool_area():
    BLK.append(dict(k=7, x=(PX0 + PX1) / 2, z=(PZ0 + PZ1) / 2, w=PX1 - PX0, d=PZ1 - PZ0, h=PD, y0=UYc,
                    c=-16751361, t=0, s=0, r=0))
    solid(PX0, PX1, YB - .3, YB, PZ0, PZ1)                    # fundo de vidro (só colisão)
    # muro do lado do palco (a piscina não tem saída para o vazio)
    box(PX0 - .5, PX1 + .5, YB - .3, UYc + 1.0, PZ0 - .45, PZ0 - .02, 'rfascia', top='rstage', s=2)
    N(PX0 - .5, PX1 + .5, UYc + 1.0, UYc + 1.06, PZ0 - .45, PZ0 - .02, 'cyan')
    for k in range(3):
        yy = YB + .5 + k * .9
        N(PX0 - .5, PX1 + .5, yy, yy + .1, PZ0 - .48, PZ0 - .45, CC[k % 2])
    # moldura de LED sob o vidro, vista da pista
    e = .4
    N(PX0 - e, PX1 + e, YB - .38, YB - .3, PZ0 - e, PZ0, 'cyan'); N(PX0 - e, PX1 + e, YB - .38, YB - .3, PZ1, PZ1 + e, 'cyan')
    N(PX0 - e, PX0, YB - .38, YB - .3, PZ0 - e, PZ1 + e, 'mag'); N(PX1, PX1 + e, YB - .38, YB - .3, PZ0 - e, PZ1 + e, 'mag')
    # escadas de mão da piscina
    def ladder(x, z, sg):
        for dz in (-.24, .24):
            tube(x, z + dz, YB + .1, UYc + .95, .035); tube(x - sg * .35, z + dz, UYc + .45, UYc + .95, .035)
            sq_beam((x, UYc + .95, z + dz), (x - sg * .35, UYc + .95, z + dz), .04, 'rpipe')
        for k in range(int((UYc - YB) / .4)): beam((x, YB + .45 + k * .4, z - .24), (x, YB + .45 + k * .4, z + .24), .022, 'rpipe')
    for z in (6.0, 9.0, 12.0):
        ladder(PX0 + .12, z, 1); ladder(PX1 - .12, z, -1)
    # luzes: reflexo da água sobre a pista e sobre o piso
    for (x, z, c, I) in ((0, 7, CY, 2.2), (-7, 9, CY, 1.6), (7, 9, CY, 1.6), (0, 12, MG, 1.2), (-5, 4, CY, 1.4), (5, 4, CY, 1.4)):
        light(x, YB - 1.2, z, c, I, 17)
    for (x, z) in ((-8, 9), (8, 9), (0, 13)):
        light(x, UYc + 2.5, z, CY, 1.2, 13)
    # manchas de luz da água no piso da pista (animadas pelo shader)
    for (x, z, col) in ((-8, 6, 'c'), (6, 8, 'c'), (0, 9, 'm'), (-4, 12, 'c'), (9, 5, 'm'), (-9, 3, 'c'), (3, 4, 'c')):
        name = '+pool_' + col; y = DK + .07; r = 3.0
        def mk(name=name, x=x, y=y, z=z, r=r):
            verts, idx = B(name); bs = len(verts)
            for (dx, dz, u, v) in ((-r, -r, 0, 0), (r, -r, 1, 0), (r, r, 1, 1), (-r, r, 0, 1)): verts.append([x + dx, y, z + dz, 0, 1, 0, u, v])
            idx += [bs, bs + 1, bs + 2, bs, bs + 2, bs + 3]
        pivoted(name, (x, y, z), mk)


def lounger(x, z, col):
    box(x - .38, x + .38, UYc, UYc + .3, z - .95, z + .95, 'rfascia', top='rstage', s=2, sol=False)
    sq_beam((x, UYc + .3, z + .1), (x, UYc + .95, z + .95), .12, 'rfascia')
    N(x - .38, x + .38, UYc + .3, UYc + .35, z - .97, z - .93, col)


def planter(x, z, col):
    cylv(x, z, UYc, UYc + .7, .42, 'rfascia', 12, s=1.5)
    cylv(x, z, UYc + .7, UYc + .76, .36, 'neon_' + col, 12, s=1)
    for k in range(5):
        a = k * 1.26; tube(x + .18 * math.cos(a), z + .18 * math.sin(a), UYc + .76, UYc + 1.5 + .12 * k, .05, 'neon_' + col, 6)
    solid(x - .42, x + .42, UYc, UYc + .76, z - .42, z + .42)


def cabana(cx, cz, col, face):
    """cabana VIP: sofá em U, mesinha e dossel de neon (face = -1/+1: lado aberto em x)"""
    for dx in (-2.2, 2.2):
        for dz in (-1.8, 1.8): tube(cx + dx, cz + dz, UYc, UYc + 3.2, .06, 'rpipe', 8)
    box(cx - 2.4, cx + 2.4, UYc + 3.2, UYc + 3.35, cz - 2.0, cz + 2.0, 'rfascia', top='rmetal', s=2, sol=False)
    N(cx - 2.4, cx + 2.4, UYc + 3.0, UYc + 3.06, cz - 2.0, cz - 1.96, col); N(cx - 2.4, cx + 2.4, UYc + 3.0, UYc + 3.06, cz + 1.96, cz + 2.0, col)
    box(cx - 2.1, cx + 2.1, UYc, UYc + .45, cz - 1.9, cz - 1.0, 'rfascia', top='rstage', s=2)
    box(cx - 2.1, cx + 2.1, UYc, UYc + .45, cz + 1.0, cz + 1.9, 'rfascia', top='rstage', s=2)
    xa_, xb_ = (cx - 2.1, cx - 1.2) if face > 0 else (cx + 1.2, cx + 2.1)
    box(xa_, xb_, UYc, UYc + .45, cz - .9, cz + .9, 'rfascia', top='rstage', s=2)
    box(cx - .5, cx + .5, UYc, UYc + .4, cz - .45, cz + .45, 'rmetal', top='rstage', s=1.5)
    N(cx - .45, cx + .45, UYc + .4, UYc + .44, cz - .4, cz + .4, col)
    light(cx, UYc + 2.8, cz, CY if col == 'cyan' else MG, 1.0, 8)


def balcony_props():
    for s in (-1, 1):
        for i, zz in enumerate((6.5, 9.0, 11.5, 14.0)):
            lounger(s * 14.5, zz, CC[i % 2]); lounger(s * 16.4, zz, CC[(i + 1) % 2])
        planter(s * 13.6, 16.5, 'cyan'); planter(s * 13.6, 4.2, 'mag')
    cabana(21.0, 11.5, 'mag', 1); cabana(21.0, 19.0, 'cyan', 1)
    cabana(-21.0, 11.5, 'cyan', -1)
    # entrada do mezanino sul: balcão pequeno e luzes
    box(-8, 8, UYc, UYc + 1.05, 20.6, 21.5, 'rfascia', top='rstage', s=2)
    N(-8, 8, UYc + .3, UYc + .36, 20.54, 20.6, 'mag')
    for xx in (-6, -3, 0, 3, 6): cylv(xx, 19.4, UYc, UYc + .75, .22, 'rfascia', 10, s=1.5)
    light(0, UYc + 3, 18, MG, 1.3, 14); light(-18, UYc + 3, 14, CY, 1.2, 12); light(18, UYc + 3, 14, MG, 1.2, 12)
    light(-18, UYc + 3, 4, CY, 1.0, 10); light(18, UYc + 3, 4, MG, 1.0, 10)


# ---------- banheiros (embaixo do mezanino oeste) ----------
def stall(xa, xb, zf, zb, col):
    s = 1 if zb > zf else -1
    lo, hi = sorted((zf, zb))
    for xx in (xa, xb): box(xx - .03, xx + .03, DK + .3, DK + 2.1, lo, hi, 'rfascia', s=1.5)
    box(xa + .05, xb - .05, DK + .3, DK + 2.0, zf - .02, zf + .02, 'rfascia', sol=False, s=1.5)
    N(xa + .05, xb - .05, DK + 2.0, DK + 2.04, zf - .03, zf + .03, col)
    cx = (xa + xb) / 2
    cylv(cx, zb - s * .55, DK + .03, DK + .4, .21, 'rpipe', 12, s=1)
    a, b = sorted((zb - s * .32, zb - s * .04))
    box(cx - .22, cx + .22, DK + .4, DK + 1.05, a, b, 'rmetal', sol=False, s=1)
    a, b = sorted((zb - s * .78, zb - s * .32))
    box(cx - .2, cx + .2, DK + .4, DK + .45, a, b, 'rmetal', sol=False, s=1)


def sinks(xa, xb, zw, sg, n):
    a, b = sorted((zw, zw + sg * .55))
    box(xa, xb, DK + .82, DK + .94, a, b, 'rfascia', top='rstage', s=2)
    box(xa + .1, xb - .1, DK, DK + .82, a, b, 'rfascia', s=2)
    cw = (xb - xa) / n
    face = '+z' if sg > 0 else '-z'
    for i in range(n):
        cx = xa + (i + .5) * cw; zc = zw + sg * .28
        box(cx - .2, cx + .2, DK + .94, DK + .955, zc - .17, zc + .17, 'neon_cyan', sol=False, s=1)
        pic('wall_cyan', cx, DK + 1.95, zw + sg * .06, cw - .15, 1.15, face, th=.1)
    z0_, z1_ = sorted((zw + sg * .02, zw + sg * .09))
    N(xa + .05, xb - .05, DK + 2.58, DK + 2.64, z0_, z1_, 'mag')


def wc_room(z0, z1, col, male):
    x0 = XH0; zc = (z0 + z1) / 2
    box(x0, XB, DK, DK + .03, z0, z1, 'rmetal', top='rmetal', s=6, sol=False)
    N(x0 + .5, XB - .5, DK + .03, DK + .06, zc - .05, zc + .05, col)
    # sinais e luz no teto
    pic('sign_wm' if male else 'sign_wf', x0 + .06, DK + 3.2, zc, 2.8, 1.4, '+x', th=.1)
    for k in range(3): N(x0 + 1.5 + k * 4.2, x0 + 1.55 + k * 4.2, HC - .08, HC, z0 + .4, z1 - .4, col)
    for xx in (-26.0, -21.0, -17.5): light(xx, DK + 3.8, zc, CY if col == 'cyan' else MG, 1.1, 10)
    # cabines no fundo da sala (lado z1), portas voltadas para o centro
    nst = 3 if male else 5
    for i in range(nst):
        xa = x0 + .3 + i * 1.3
        stall(xa, xa + 1.3, z1 - 1.9, z1, col)
    # pias na parede do lado z0
    sinks(-26.5, -18.5, z0, 1, 4)
    if male:
        for i in range(4):
            z = z0 + 1.2 + i * 1.0
            box(x0, x0 + .38, DK + .5, DK + 1.2, z + .28, z + .72, 'rmetal', s=1, sol=False)
            box(x0, x0 + .3, DK + .55, DK + 1.15, z + .32, z + .68, 'rpipe', s=1, sol=False)
            box(x0, x0 + .4, DK + .4, DK + 1.6, z + .98, z + 1.02, 'rfascia', sol=False, s=1) if i < 3 else None
    # sofá e vaso de neon no centro-leste
    box(-22.0, -19.0, DK, DK + .45, zc + 1.0, zc + 1.9, 'rfascia', top='rstage', s=2)
    box(-22.0, -19.0, DK + .45, DK + 1.0, zc + 1.6, zc + 1.9, 'rfascia', top='rstage', s=2)
    N(-21.95, -19.05, DK + .05, DK + .12, zc + .98, zc + 1.0, col)


def restrooms():
    F0, F1 = 8.4, 15.8
    M0, M1 = 16.2, 24.0
    t = .4
    # paredes: norte, divisória central e parede-porta (leste) com porta em cada sala
    box(XH0, XB + t, DK, HC, F0 - t, F0, 'rfascia', top='rmetal', s=3)
    box(XH0, XB + t, DK, HC, F1, M0, 'rfascia', top='rmetal', s=3)
    box(XH0, XB + t, HC, HC + .3, F0 - t, M1, 'rmetal', top='rmetal', s=4)          # teto
    for (z0, z1, dz, col, male) in ((F0, F1, 12.1, 'mag', False), (M0, M1, 20.1, 'cyan', True)):
        box(XB, XB + t, DK, HC, z0, dz - 1.3, 'rfascia', top='rmetal', s=3)
        box(XB, XB + t, DK, HC, dz + 1.3, z1, 'rfascia', top='rmetal', s=3)
        box(XB, XB + t, DK + 2.7, HC, dz - 1.3, dz + 1.3, 'rfascia', top='rmetal', s=3)
        wc_room(z0, z1, col, male)
        # portal de neon e placa na face voltada para o salão
        xf = XB + t
        N(xf, xf + .06, DK, DK + 2.72, dz - 1.4, dz - 1.3, col); N(xf, xf + .06, DK, DK + 2.72, dz + 1.3, dz + 1.4, col)
        N(xf, xf + .06, DK + 2.62, DK + 2.72, dz - 1.4, dz + 1.4, col)
        pic('sign_wm' if male else 'sign_wf', xf + .06, DK + 3.55, dz, 2.6, 1.3, '+x', th=.1)
        light(xf + 1.0, DK + 3.2, dz, CY if col == 'cyan' else MG, 1.2, 9)
    # corredor com piso de LED e faixas de neon na parede
    box(XB + t, -14.4, DK, DK + .03, F0, M1, 'led_floor', top='led_floor', s=3, sol=False)
    N(XB + t, XB + t + .06, DK + 3.0, DK + 3.1, F0, M1, 'mag')
    N(XB + t, XB + t + .06, DK + .2, DK + .28, F0, M1, 'cyan')


# ---------- bar (embaixo do mezanino leste) ----------
def bar():
    x1 = XH1
    box(x1 - 3.2, x1 - 1.7, DK, DK + 1.1, 6.0, 22.0, 'rmetal', top='rstage', s=2)
    N(x1 - 3.24, x1 - 3.2, DK + .3, DK + .4, 6.0, 22.0, 'cyan'); N(x1 - 3.24, x1 - 3.2, DK + .8, DK + .86, 6.0, 22.0, 'mag')
    for yy in (1.2, 1.95, 2.7): box(x1 - .95, x1 - .5, DK + yy, DK + yy + .07, 6.5, 21.5, 'rpipe', sol=False, s=1)
    for i in range(7, 22):
        for j, yy in enumerate((1.27, 2.02, 2.77)):
            N(x1 - .85, x1 - .65, DK + yy, DK + yy + .4, i - .08, i + .08, CC[(i + j) % 2])
    pic('sign_bar', x1 - .12, DK + 4.6, 14.0, 5.0, 2.5, '-x', th=.1)
    for zz in (7.0, 10.0, 13.0, 16.0, 19.0):
        cylv(x1 - 4.2, zz + .5, DK, DK + .75, .22, 'rfascia', 10, s=1.5)
        box(x1 - 4.47, x1 - 3.93, DK + .75, DK + .82, zz + .25, zz + .75, 'rstage', sol=False, s=1)
    N(x1 - 4.6, x1 - .5, CLs - .08, CLs - .02, 6.0, 6.1, 'cyan'); N(x1 - 4.6, x1 - .5, CLs - .08, CLs - .02, 21.9, 22.0, 'cyan')
    light(x1 - 3, DK + 3.5, 10, MG, 1.6, 12); light(x1 - 3, DK + 3.5, 18, CY, 1.4, 12); light(x1 - 6, DK + 2.5, 14, PU, 1.0, 9)
    # sofás junto à parede sul, sob o mezanino
    for (a, b) in ((14.0, 22.0),):
        box(a, b, DK, DK + .45, ZH1 - 1.3, ZH1, 'rfascia', top='rstage', s=2)
        box(a, b, DK + .45, DK + 1.05, ZH1 - .35, ZH1, 'rfascia', top='rstage', s=2)
        N(a, b, DK + .05, DK + .12, ZH1 - 1.32, ZH1 - 1.3, 'mag')
    for tx in (16.0, 20.0):
        box(tx - .6, tx + .6, DK, DK + .38, ZH1 - 2.9, ZH1 - 2.0, 'rmetal', top='rstage', s=1.5)
        N(tx - .55, tx + .55, DK + .38, DK + .42, ZH1 - 2.85, ZH1 - 2.05, 'cyan')


# ---------- foyer, porta e praça ----------
def rope(x, z, col):
    cylv(x, z, DK, DK + .06, .18, 'rmetal', 10, s=1)
    tube(x, z, DK + .06, DK + 1.0, .035, 'rpipe', 8)
    box(x - .08, x + .08, DK + 1.0, DK + 1.12, z - .08, z + .08, 'neon_' + col, sol=False)


def foyer():
    box(-12, 12, DK, DK + .03, 15.0, ZH1, 'led_floor', top='led_floor', s=3, sol=False)
    for (a, b) in ((-12, -11.9), (11.9, 12)): N(a, b, DK + .03, DK + .07, 15.0, ZH1, 'cyan')
    # fila com cordões de veludo
    for i, zz in enumerate((17.0, 19.0, 21.0)):
        rope(-2.2, zz, 'mag'); rope(2.2, zz, 'cyan')
    for k in range(2):
        beam((-2.2, DK + .9, 17 + 2 * k), (-2.2, DK + .9, 19 + 2 * k), .02, 'neon_mag'); beam((2.2, DK + .9, 17 + 2 * k), (2.2, DK + .9, 19 + 2 * k), .02, 'neon_cyan')
    light(0, DK + 4, 20, CY, 1.4, 14); light(-8, DK + 4, 18, MG, 1.0, 10); light(8, DK + 4, 18, MG, 1.0, 10)
    # praça de entrada (fora): piso de LED, postes, bancos
    zo = ZH1 + .6
    box(-14, 14, DK, DK + .03, zo, zo + 8.5, 'led_floor', top='led_floor', s=3, sol=False)
    for zz in (zo, zo + 8.4): N(-14, 14, DK + .03, DK + .07, zz, zz + .1, 'cyan')
    for xx in (-14, 13.8): N(xx, xx + .2, DK + .03, DK + .07, zo, zo + 8.5, 'mag')
    for k, x in enumerate((-12, 12)): S6.lamp(x, zo + 3.0, CC[k % 2])
    for x in (-8, 8): S6.bench_out(x, zo + 7.0)
    for zz in (zo + 2.0, zo + 4.0, zo + 6.0): rope(-2.2, zz, 'mag'); rope(2.2, zz, 'cyan')
    light(0, DK + 5, zo + 3, CY, 1.6, 16); light(0, DK + 7.5, ZH1 + 1.0, MG, 1.4, 12)


def props_out():
    def free(x, z): return True
    for k, (x, z) in enumerate(((36.0, 16.0), (36.0, -24.0), (-36.0, 10.0), (-36.0, -24.0), (42.0, 28.0), (-26.0, 31.0))):
        if x > -30.0 or z > 24.0: S6.lamp(x, z, 'cyan' if k % 2 == 0 else 'mag')
    for (x, z) in ((36.0, 24.0), (-22.0, 30.0)): S6.bench_out(x, z)
    for (x, z) in ((-27.0, 30.0), (44.0, 26.0), (34.0, -34.0)): S6.crates(x, z)



def facade():
    """frente e laterais por fora: letreiro gigante, marquise sobre a porta, faixas de neon"""
    zo = ZH1 + .6
    pic('sign_club', 0, DK + 14.0, zo + .15, 16.0, 8.0, '+z', th=.3)
    for (a, b) in ((-8.3, -8.0), (8.0, 8.3)): N(a, b, DK + 10.0, DK + 18.0, zo + .0, zo + .35, 'mag')
    N(-8.3, 8.3, DK + 18.0, DK + 18.3, zo, zo + .35, 'cyan'); N(-8.3, 8.3, DK + 9.7, DK + 10.0, zo, zo + .35, 'cyan')
    # marquise
    box(-6.5, 6.5, DK + 6.3, DK + 6.8, zo, zo + 4.6, 'rfascia', top='rmetal', s=2, sol=False)
    N(-6.5, 6.5, DK + 6.3, DK + 6.38, zo + 4.5, zo + 4.6, 'mag'); N(-6.5, -6.42, DK + 6.3, DK + 6.38, zo, zo + 4.6, 'cyan'); N(6.42, 6.5, DK + 6.3, DK + 6.38, zo, zo + 4.6, 'cyan')
    for sx in (-6.2, 6.2): tube(sx, zo + 4.3, DK, DK + 6.3, .09, 'rpipe', 8)
    for sx in (-4, 0, 4): light(sx, DK + 6.0, zo + 2.5, MG if sx else CY, 1.2, 8)
    # faixas de neon nas faces de fora
    for k, yy in enumerate((3.2, 9.6, 15.5, 21.5)):
        c = CC[k % 2]
        N(XH0 - .66, XH0 - .6, DK + yy, DK + yy + .12, ZH0 - .6, ZH1 + .6, c)
        N(XH1 + .6, XH1 + .66, DK + yy, DK + yy + .12, ZH0 - .6, ZH1 + .6, c)
        N(XH0 - .6, XH1 + .6, DK + yy, DK + yy + .12, ZH0 - .66, ZH0 - .6, c)
        if yy > 12: continue
        N(XH0 - .6, -8.4, DK + yy, DK + yy + .12, ZH1 + .6, ZH1 + .66, c); N(8.4, XH1 + .6, DK + yy, DK + yy + .12, ZH1 + .6, ZH1 + .66, c)
    for (x, z) in ((XH0 - .6, ZH1 + .6), (XH1 + .6, ZH1 + .6), (XH0 - .6, ZH0 - .6), (XH1 + .6, ZH0 - .6)):
        a, b = sorted((x, x + (.12 if x < 0 else -.12)))
        N(x - .06, x + .06, DK, RT + .8, z - .06, z + .06, 'mag')

def build():
    for k in list(BAT): del BAT[k]
    GLOW.clear(); BLK.clear(); LIGHTS.clear(); NEONLIGHT_BUDGET[0] = 0
    S5.base(); S5.dance(); S5.stage_body(); S5.pools()
    S5.stairs_side(-1); S5.stairs_side(1); S5.side_rails(); S5.rig(); S5.surround()
    shell(); mezzanine(); pool_area(); balcony_props()
    restrooms(); bar(); foyer(); facade(); props_out()
    ball(0.0, DK + 14.0, -3.0)
    light(0, 40, 0, (.5, .5, .8), .22, 70)
    S5.GLOW['rstage'] = .75; S5.GLOW['rfascia'] = .8
