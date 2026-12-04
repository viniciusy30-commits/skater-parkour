# v23: CLUBE GRANDE (100 x 84 m, pé-direito de 32 m)
#  - pista de dança 36 x 28 m, palco existente, piscina de vidro BEM alta (fundo a 7,6 m do chão)
#  - mezanino em U (alas leste/oeste + faixa sul), escadas longas e largas, cabanas, lounges, bar de cima
#  - banheiros afastados da entrada: ala noroeste (atrás do palco), com corredor sinalizado
#  - sala VIP no nordeste, bar grande embaixo da ala leste, lounge embaixo da ala oeste
#  - foyer com piso de mármore fosco e tapete (nada de LED brilhante), recepção e chapelaria
import math
import numpy as np
from scene5 import *
import scene5 as S5
import scene6 as S6

XH0, XH1 = -50.0, 50.0
ZH0, ZH1 = -42.0, 42.0
RT = DK + 32.0
UYc = DK + 11.0
SLb = 1.2
CLs = UYc - SLb
PD = 3.4
YB = UYc - PD
PX0, PX1, PZ0, PZ1 = -15.0, 15.0, 6.0, 22.0
DX0, DX1, DZ0, DZ1 = -18.0, 18.0, -11.0, 17.0
DOORW = 5.0
HC = DK + 5.0                      # teto dos banheiros
WX1 = -35.0                        # parede-porta dos banheiros
CC = ('cyan', 'mag')


def N(x0, x1, y0, y1, z0, z1, col='cyan'):
    neon(x0, x1, y0, y1, z0, z1, col, lt=False)


def pic(tex, cx, cy, cz, w, h, face, th=.1):
    if face in ('+z', '-x'):
        panel(tex, cx, cy, cz, w, h, face, th=th, col_back='rmetal'); return
    if face == '+x':
        box(cx - th / 2, cx + th / 2, cy - h / 2, cy + h / 2, cz - w / 2, cz + w / 2, 'rmetal', sol=False, skip=('+x',), s=2, sub=3)
        quad(tex, (cx + th / 2, cy - h / 2, cz + w / 2), (0, 0, -w), (0, h, 0), (1, 0, 0), fit=True, sub=3)
    else:
        box(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, cz - th / 2, cz + th / 2, 'rmetal', sol=False, skip=('-z',), s=2, sub=3)
        quad(tex, (cx + w / 2, cy - h / 2, cz - th / 2), (-w, 0, 0), (0, h, 0), (0, 0, -1), fit=True, sub=3)


def floor(x0, x1, z0, z1, tex, h=.04, s=6):
    box(x0, x1, DK, DK + h, z0, z1, tex, top=tex, s=s, sol=False, sub=8)


def ring(x, z, y, r, tex='neon_cyan', n=32, th=.09):
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n
        beam((x + r * math.cos(a0), y, z + r * math.sin(a0)), (x + r * math.cos(a1), y, z + r * math.sin(a1)), th, tex)


def rail(xa, za, xb, zb):
    """balaústre do mezanino com colisão"""
    fenceY(xa, za, xb, zb, UYc)
    solid(min(xa, xb) - .1, max(xa, xb) + .1, UYc, UYc + 1.3, min(za, zb) - .1, max(za, zb) + .1)


def col_round(x, z, y0, y1, r=.6, col='cyan'):
    cylv(x, z, y0, y1, r, 'rmetal', 14, s=2)
    cylv(x, z, y0, y0 + .5, r + .1, 'rfascia', 14, s=2); cylv(x, z, y1 - .5, y1, r + .1, 'rfascia', 14, s=2)
    for yy in (y0 + 1.2, y1 - 1.4): cylv(x, z, yy, yy + .1, r + .03, 'neon_' + col, 14, s=1)
    solid(x - r, x + r, y0, y1, z - r, z + r)


# ---------- casca ----------
def shell():
    W = .6
    box(XH0 - W, XH0, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH1, XH1 + W, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0, XH1, DK, RT, ZH0 - W, ZH0, 'rfascia', top='rmetal', s=5)
    box(XH0, -DOORW, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(DOORW, XH1, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(-DOORW, DOORW, DK + 8.0, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0 - W, XH1 + W, RT, RT + .8, ZH0 - W, ZH1 + W, 'rmetal', top='rmetal', s=6)
    for k, yy in enumerate((3.2, 9.6, 15.5, 21.5, 27.5)):
        c = CC[k % 2]
        N(XH0, XH0 + .07, DK + yy, DK + yy + .12, ZH0, ZH1, c); N(XH1 - .07, XH1, DK + yy, DK + yy + .12, ZH0, ZH1, c)
        N(XH0, XH1, DK + yy, DK + yy + .12, ZH0, ZH0 + .07, c)
        N(XH0, -DOORW, DK + yy, DK + yy + .12, ZH1 - .07, ZH1, c); N(DOORW, XH1, DK + yy, DK + yy + .12, ZH1 - .07, ZH1, c)
    for i, zz in enumerate(range(-40, 42, 6)):
        for (a, b) in ((XH0, XH0 + .07), (XH1 - .07, XH1)): N(a, b, DK + .4, RT - 1.0, zz - .06, zz + .06, CC[i % 2])
    for i, xx in enumerate(range(-44, 45, 8)):
        if abs(xx) < DOORW + 1: continue
        N(xx - .06, xx + .06, DK + .4, RT - 1.0, ZH1 - .07, ZH1, CC[i % 2])
    # pilastras no salão (norte), com friso de neon
    for zz in (-39.0, -33.0, -27.0, -21.0, -15.0, -9.0):
        for s in (-1, 1):
            if s < 0 and zz < -12: continue            # lado oeste: atrás é a ala dos banheiros
            if s > 0 and zz < -12: continue            # lado leste: sala VIP
            a = s * XH1 if s > 0 else XH0
            lo, hi = (XH1 - .5, XH1) if s > 0 else (XH0, XH0 + .5)
            box(lo, hi, DK, RT - 2.0, zz - .5, zz + .5, 'rmetal', top='rmetal', s=3)
            N(lo + .05 if s < 0 else lo - .02, lo + .09 if s < 0 else lo + .02, DK + 1, RT - 3, zz - .45, zz + .45, CC[int(zz) % 2])
    # grade de neon e anéis no teto
    for zz in range(-38, 42, 8): N(XH0 + 1, XH1 - 1, RT - .06, RT, zz - .05, zz + .05, 'cyan')
    for i, xx in enumerate(range(-44, 45, 11)): N(xx - .05, xx + .05, RT - .06, RT, ZH0 + 1, ZH1 - 1, 'mag')
    for (x, z, r, c) in ((0, 3, 9, 'neon_cyan'), (0, 3, 14, 'neon_mag'), (0, 3, 19, 'neon_cyan')):
        ring(x, z, DK + 29.5, r, c, 48, .12)
        for a in range(4): tube(x + r * math.cos(a * math.pi / 2), z + r * math.sin(a * math.pi / 2), DK + 29.5, RT, .05, 'rpipe', 6)
    # trusses de iluminação sobre a pista
    for zz in (-4.0, 12.0): truss_h('x', -36, 36, DK + 25.5, zz, .8, 1.2)
    for xx in (-30.0, 30.0): truss_h('z', -8, 24, DK + 25.5, xx, .8, 1.2)
    for xx in (-30, -18, -6, 6, 18, 30):
        for zz in (-4.0, 12.0): tube(xx, zz, DK + 25.9, RT, .04, 'rpipe', 6)
    pic('sign_dj', 0, DK + 27.0, ZH0 + .1, 10.0, 5.0, '+z', th=.2)
    pic('sign_exit', 0, DK + 9.1, ZH1 - .06, 3.6, 1.8, '-z', th=.1)
    for xx in (-DOORW - .15, DOORW + .05): N(xx, xx + .1, DK, DK + 8.1, ZH1 - .08, ZH1 + .66, 'mag')
    N(-DOORW - .15, DOORW + .15, DK + 8.0, DK + 8.12, ZH1 - .08, ZH1 + .66, 'cyan')
    for (x, z, c) in ((-48.5, -30, CY), (48.5, -30, MG), (-48.5, -6, MG), (48.5, -6, CY), (-48.5, 14, CY), (48.5, 14, MG), (-48.5, 34, MG), (48.5, 34, CY)):
        light(x, DK + 14, z, c, 1.4, 18)
    for (x, c) in ((-24, MG), (0, PU), (24, CY)):
        light(x, DK + 24, -8, c, 1.5, 24); light(x, DK + 24, 24, c, 1.2, 22)


def ball(x, y, z, r=1.8):
    nl, ns = 12, 22
    for i in range(nl):
        a0 = -math.pi / 2 + math.pi * i / nl; a1 = -math.pi / 2 + math.pi * (i + 1) / nl
        ya, yb = y + r * math.sin(a0), y + r * math.sin(a1); ra, rb = r * math.cos(a0), r * math.cos(a1)
        for j in range(ns):
            t0 = 2 * math.pi * j / ns; t1 = 2 * math.pi * (j + 1) / ns
            p00 = V((x + ra * math.cos(t0), ya, z + ra * math.sin(t0))); p10 = V((x + ra * math.cos(t1), ya, z + ra * math.sin(t1)))
            p01 = V((x + rb * math.cos(t0), yb, z + rb * math.sin(t0)))
            c = (p00 + p10 + p01) / 3 - V((x, y, z)); nn = c / (np.linalg.norm(c) + 1e-9)
            quad('rtruss', p00, p10 - p00, p01 - p00, nn, su=1, sv=1, ax=(0, 1), sub=9)
    tube(x, z, y + r, RT, .04, 'rpipe', 6)
    light(x, y - 1.5, z, (1., .95, 1.), 1.8, 22)


# ---------- pista de dança ----------
def dance2():
    x0, x1, z0, z1 = DX0, DX1, DZ0, DZ1; fh = .38
    box(x0, x1, DK, DK + .3, z0, z1, 'rmetal', top='led_floor', ft={'+y': 'led_floor'}, fit=('+y',), sub=3)
    for (a, b, c, d) in ((x0 - .6, x1 + .6, z0 - .6, z0), (x0 - .6, x1 + .6, z1, z1 + .6), (x0 - .6, x0, z0, z1), (x1, x1 + .6, z0, z1)):
        box(a, b, DK, DK + fh, c, d, 'rmetal', top='rmetal', s=1.5)
    N(x0 - .5, x1 + .5, DK + fh, DK + fh + .04, z0 - .5, z0 - .4, 'cyan'); N(x0 - .5, x1 + .5, DK + fh, DK + fh + .04, z1 + .4, z1 + .5, 'cyan')
    N(x0 - .5, x0 - .4, DK + fh, DK + fh + .04, z0 - .4, z1 + .4, 'cyan'); N(x1 + .4, x1 + .5, DK + fh, DK + fh + .04, z0 - .4, z1 + .4, 'cyan')
    N(x0 - .12, x1 + .12, DK + .3, DK + .36, z0 - .12, z0 - .04, 'mag'); N(x0 - .12, x1 + .12, DK + .3, DK + .36, z1 + .04, z1 + .12, 'mag')
    N(x0 - .12, x0 - .04, DK + .3, DK + .36, z0 - .04, z1 + .04, 'mag'); N(x1 + .04, x1 + .12, DK + .3, DK + .36, z0 - .04, z1 + .04, 'mag')
    for (x, z, c, I) in ((0, 3, MG, 2.0), (-10, -4, CY, 1.4), (10, -4, PU, 1.4), (-10, 10, PU, 1.3), (10, 10, CY, 1.3), (-15, 3, MG, 1.1), (15, 3, MG, 1.1), (0, -8, CY, 1.2), (0, 14, PU, 1.0)):
        light(x, DK + 4, z, c, I, 16)
    # manchas de luz que passeiam
    for (x, z, col) in ((-10, -5, 'c'), (9, -6, 'm'), (0, 3, 'v'), (-8, 10, 'm'), (9, 12, 'c'), (0, -8, 'v'), (-14, 3, 'c'), (14, 4, 'm')):
        name = '+pool_' + col; r = 3.4; y = DK + .34
        def mk(name=name, x=x, y=y, z=z, r=r):
            verts, idx = B(name); bs = len(verts)
            for (dx, dz, u, v) in ((-r, -r, 0, 0), (r, -r, 1, 0), (r, r, 1, 1), (-r, r, 0, 1)): verts.append([x + dx, y, z + dz, 0, 1, 0, u, v])
            idx += [bs, bs + 1, bs + 2, bs, bs + 2, bs + 3]
        pivoted(name, (x, y, z), mk)
    # cercas laterais com corredores de passagem e caixas de som nos cantos
    for s in (-1, 1):
        S5.fence(s * 19.2, -12.2, s * 19.2, -4.0); S5.fence(s * 19.2, 9.0, s * 19.2, 17.8)
    S5.fence(-19.2, 18.4, -4.5, 18.4); S5.fence(4.5, 18.4, 19.2, 18.4)
    for s in (-1, 1):
        for (zz, hh) in ((-9.5, 4.8), (11.5, 4.0)):
            xa = s * 23.4
            box(xa - 1.1, xa + 1.1, DK, DK + hh, zz - 1.0, zz + 1.0, 'rspk', top='rmetal', s=2.4)
            N(xa - 1.12 if s > 0 else xa + 1.1, xa - 1.1 if s > 0 else xa + 1.12, DK + .3, DK + hh - .3, zz - .9, zz + .9, 'cyan' if s > 0 else 'mag') if False else None
            N(xa - 1.1, xa + 1.1, DK + hh, DK + hh + .08, zz - 1.0, zz + 1.0, CC[int(zz) % 2])


# ---------- mezanino + piscina ----------
def mezzanine():
    for (a, b, c, d) in ((-24.0, 24.0, 22.0, 42.0), (24.0, 50.0, 19.0, 42.0), (-50.0, -24.0, 19.0, 42.0), (15.0, 24.0, 6.0, 22.0), (-24.0, -15.0, 6.0, 22.0)):
        box(a, b, CLs, UYc, c, d, 'rmetal', top='rdeck', s=5)
        floor_y = UYc
        box(a, b, UYc, UYc + .03, c, d, 'carpet', top='carpet', s=5, sol=False, sub=8)
    # escadas longas (29 degraus) ao longo das paredes, subindo para o sul
    for s in (-1, 1):
        flight('z', -2.75, 1, 29, .75, 11.0 / 29, DK, s * 48.2, 3.0, (True, True))
        N(s * 46.6 - .04, s * 46.6 + .04, DK + .05, DK + .15, -2.75, 19.0, 'cyan' if s > 0 else 'mag') if False else None
    for s in (-1, 1):
        a, b = sorted((s * 24.0, s * 46.4)); rail(a, 19.0, b, 19.0) if False else None
        rail(s * 24.0, 19.0, s * 46.2, 19.0)
        rail(s * 24.0, 6.0, s * 24.0, 19.0)
        rail(s * 15.0, 6.0, s * 24.0, 6.0)
    # muro da piscina do lado do palco
    solid(PX0, PX1, YB - .3, YB, PZ0, PZ1)
    box(PX0 - .5, PX1 + .5, YB - .3, UYc + 1.0, PZ0 - .5, PZ0 - .05, 'rfascia', top='rstage', s=2)
    N(PX0 - .5, PX1 + .5, UYc + 1.0, UYc + 1.06, PZ0 - .5, PZ0 - .05, 'cyan')
    for k in range(4): N(PX0 - .5, PX1 + .5, YB + .6 + k * .9, YB + .7 + k * .9, PZ0 - .53, PZ0 - .5, CC[k % 2])
    BLK.append(dict(k=7, x=(PX0 + PX1) / 2, z=(PZ0 + PZ1) / 2, w=PX1 - PX0, d=PZ1 - PZ0, h=PD, y0=UYc, c=-16751361, t=0, s=0, r=0))
    # moldura de LED sob o vidro, vista da pista, e anel de refletores
    e = .5
    N(PX0 - e, PX1 + e, YB - .38, YB - .3, PZ0 - e, PZ0, 'cyan'); N(PX0 - e, PX1 + e, YB - .38, YB - .3, PZ1, PZ1 + e, 'cyan')
    N(PX0 - e, PX0, YB - .38, YB - .3, PZ0 - e, PZ1 + e, 'mag'); N(PX1, PX1 + e, YB - .38, YB - .3, PZ0 - e, PZ1 + e, 'mag')
    for (x, z, c, I) in ((0, 10, CY, 2.4), (-9, 12, CY, 1.8), (9, 12, CY, 1.8), (0, 18, MG, 1.4), (-9, 7, CY, 1.4), (9, 7, CY, 1.4)):
        light(x, YB - 1.4, z, c, I, 19)
    for (x, z) in ((-10, 12), (10, 12), (0, 19)): light(x, UYc + 2.8, z, CY, 1.3, 14)
    # escadinhas de mão da piscina
    def ladder(x, z, sg):
        for dz in (-.24, .24):
            tube(x, z + dz, YB + .1, UYc + .95, .035); tube(x - sg * .35, z + dz, UYc + .45, UYc + .95, .035)
            sq_beam((x, UYc + .95, z + dz), (x - sg * .35, UYc + .95, z + dz), .04, 'rpipe')
        for k in range(int((UYc - YB) / .4)): beam((x, YB + .45 + k * .4, z - .24), (x, YB + .45 + k * .4, z + .24), .022, 'rpipe')
    for z in (9.0, 14.0, 19.0):
        ladder(PX0 + .12, z, 1); ladder(PX1 - .12, z, -1)
    # colunas sob as bordas da laje
    for s in (-1, 1):
        for xx in (26.0, 34.0, 42.0): col_round(s * xx, 18.2, DK, CLs, .5, CC[(int(xx) // 8) % 2])
        for zz in (8.0, 15.0): col_round(s * 24.5, zz, DK, CLs, .5, 'cyan')
    N(-24, 24, CLs + .1, CLs + .22, ZH1 - .07, ZH1, 'cyan')
    for s in (-1, 1):
        a, b = sorted((s * 24.0, s * 50.0)); N(a, b, CLs + .1, CLs + .22, 18.93, 19.0, 'mag')
        a, b = sorted((s * 15.0, s * 24.0)); N(a, b, CLs + .1, CLs + .22, 5.93, 6.0, 'cyan')


def lounger(x, z, col):
    box(x - .38, x + .38, UYc, UYc + .3, z - .95, z + .95, 'rfascia', top='rstage', s=2, sol=False)
    sq_beam((x, UYc + .3, z + .1), (x, UYc + .95, z + .95), .12, 'rfascia')
    N(x - .38, x + .38, UYc + .3, UYc + .35, z - .97, z - .93, col)


def planter(x, z, col, y=None):
    y = UYc if y is None else y
    cylv(x, z, y, y + .7, .42, 'rfascia', 12, s=1.5); cylv(x, z, y + .7, y + .76, .36, 'neon_' + col, 12, s=1)
    for k in range(5):
        a = k * 1.26; tube(x + .18 * math.cos(a), z + .18 * math.sin(a), y + .76, y + 1.5 + .12 * k, .05, 'neon_' + col, 6)
    solid(x - .42, x + .42, y, y + .76, z - .42, z + .42)


def sofa(x0, x1, z0, z1, col, back='n', y=None, tex='rfascia'):
    """sofá retangular: back = lado do encosto ('n','s','e','w')"""
    y = UYc if y is None else y
    box(x0, x1, y, y + .45, z0, z1, tex, top='rstage', s=2)
    t = .3
    if back == 'n': box(x0, x1, y + .45, y + 1.05, z0, z0 + t, tex, top='rstage', s=2, sol=False); N(x0, x1, y + .04, y + .1, z1 + .01, z1 + .05, col)
    if back == 's': box(x0, x1, y + .45, y + 1.05, z1 - t, z1, tex, top='rstage', s=2, sol=False); N(x0, x1, y + .04, y + .1, z0 - .05, z0 - .01, col)
    if back == 'w': box(x0, x0 + t, y + .45, y + 1.05, z0, z1, tex, top='rstage', s=2, sol=False); N(x1 + .01, x1 + .05, y + .04, y + .1, z0, z1, col)
    if back == 'e': box(x1 - t, x1, y + .45, y + 1.05, z0, z1, tex, top='rstage', s=2, sol=False); N(x0 - .05, x0 - .01, y + .04, y + .1, z0, z1, col)


def table(x, z, col, r=.55, h=.55, y=None):
    y = DK if y is None else y
    cylv(x, z, y, y + h, .1, 'rmetal', 8, s=1); cylv(x, z, y + h, y + h + .06, r, 'rmetal', 14, s=1)
    cylv(x, z, y + h + .06, y + h + .09, r - .05, 'neon_' + col, 14, s=1)
    solid(x - r, x + r, y, y + h + .09, z - r, z + r)


def cabana(cx, cz, col, face):
    for dx in (-2.4, 2.4):
        for dz in (-2.0, 2.0): tube(cx + dx, cz + dz, UYc, UYc + 3.4, .06, 'rpipe', 8)
    box(cx - 2.6, cx + 2.6, UYc + 3.4, UYc + 3.55, cz - 2.2, cz + 2.2, 'rfascia', top='rmetal', s=2, sol=False)
    N(cx - 2.6, cx + 2.6, UYc + 3.2, UYc + 3.26, cz - 2.2, cz - 2.16, col); N(cx - 2.6, cx + 2.6, UYc + 3.2, UYc + 3.26, cz + 2.16, cz + 2.2, col)
    sofa(cx - 2.3, cx + 2.3, cz - 2.0, cz - 1.1, col, 's'); sofa(cx - 2.3, cx + 2.3, cz + 1.1, cz + 2.0, col, 'n')
    if face > 0: sofa(cx - 2.3, cx - 1.4, cz - 1.0, cz + 1.0, col, 'w')
    else: sofa(cx + 1.4, cx + 2.3, cz - 1.0, cz + 1.0, col, 'e')
    box(cx - .5, cx + .5, UYc, UYc + .42, cz - .45, cz + .45, 'rmetal', top='rstage', s=1.5)
    N(cx - .45, cx + .45, UYc + .42, UYc + .46, cz - .4, cz + .4, col)
    light(cx, UYc + 3.0, cz, CY if col == 'cyan' else MG, 1.1, 9)


def balcony_props():
    for s in (-1, 1):
        for i, zz in enumerate((8.0, 10.6, 13.2, 15.8, 18.4)):
            lounger(s * 17.2, zz, CC[i % 2]); lounger(s * 20.2, zz, CC[(i + 1) % 2])
        planter(s * 15.8, 7.4, 'mag'); planter(s * 15.8, 21.0, 'cyan'); planter(s * 23.0, 7.4, 'cyan')
        for k, zz in enumerate((24.5, 33.5)):
            cabana(s * 30.0, zz, CC[(k + (s > 0)) % 2], -s); cabana(s * 43.0, zz, CC[(k + 1 + (s > 0)) % 2], -s)
        for (x, z) in ((s * 36.5, 21.0), (s * 36.5, 29.0), (s * 36.5, 38.0)): planter(x, z, 'cyan' if z > 25 else 'mag')
        # mesas altas com banquinhos no meio das alas
        for z in (29.0,):
            table(s * 36.5, z, 'cyan', y=UYc, h=1.0, r=.5)
            for dz in (-.9, .9): cylv(s * 36.5, z + dz, UYc, UYc + .7, .22, 'rfascia', 10, s=1.5); cylv(s * 36.5, z + dz, UYc + .7, UYc + .76, .26, 'rstage', 10, s=1)
    # bar de cima (faixa sul)
    box(-12, 12, UYc, UYc + 1.1, 38.4, 39.6, 'rmetal', top='rstage', s=2)
    N(-12, 12, UYc + .3, UYc + .36, 38.36, 38.4, 'mag'); N(-12, 12, UYc + .8, UYc + .86, 38.36, 38.4, 'cyan')
    for yy in (1.6, 2.4, 3.2): box(-11.5, 11.5, UYc + yy, UYc + yy + .07, 41.3, 41.8, 'rpipe', sol=False, s=1)
    for i in range(-11, 12):
        for j, yy in enumerate((1.67, 2.47, 3.27)): N(i - .07, i + .07, UYc + yy, UYc + yy + .38, 41.4, 41.7, CC[(i + j) % 2])
    for xx in range(-10, 11, 2):
        cylv(xx, 37.4, UYc, UYc + .75, .22, 'rfascia', 10, s=1.5); box(xx - .26, xx + .26, UYc + .75, UYc + .82, 37.14, 37.66, 'rstage', sol=False, s=1)
    for xx in (-12, 0, 12): light(xx, UYc + 3.5, 36, MG if xx else CY, 1.5, 14)
    for (x, z) in ((-8, 30), (8, 30), (0, 28)): table(x, z, 'mag', y=UYc, h=.75)
    for (x0, x1) in ((-20, -14), (14, 20)): sofa(x0, x1, 38.0, 41.4, 'cyan', 's')
    for (x, z, c) in ((-30, 24, CY), (30, 24, MG), (-43, 34, MG), (43, 34, CY), (-30, 36, CY), (30, 36, MG), (-18, 30, MG), (18, 30, CY), (0, 24, PU)):
        light(x, UYc + 3.5, z, c, 1.3, 13)


# ---------- banheiros (ala noroeste) ----------
def stall(xa, xb, zf, zb, col):
    s = 1 if zb > zf else -1
    lo, hi = sorted((zf, zb))
    for xx in (xa, xb): box(xx - .03, xx + .03, DK + .3, DK + 2.1, lo, hi, 'rfascia', s=1.5)
    box(xa + .05, xb - .05, DK + .3, DK + 2.0, zf - .02, zf + .02, 'rfascia', sol=False, s=1.5)
    N(xa + .05, xb - .05, DK + 2.0, DK + 2.04, zf - .03, zf + .03, col)
    cx = (xa + xb) / 2
    cylv(cx, zb - s * .55, DK + .03, DK + .4, .21, 'rpipe', 12, s=1)
    a, b = sorted((zb - s * .32, zb - s * .04)); box(cx - .22, cx + .22, DK + .4, DK + 1.05, a, b, 'rmetal', sol=False, s=1)
    a, b = sorted((zb - s * .78, zb - s * .32)); box(cx - .2, cx + .2, DK + .4, DK + .45, a, b, 'rmetal', sol=False, s=1)


def sinks(xa, xb, zw, sg, n):
    a, b = sorted((zw, zw + sg * .6))
    box(xa, xb, DK + .82, DK + .94, a, b, 'rfascia', top='rstage', s=2)
    box(xa + .1, xb - .1, DK, DK + .82, a, b, 'rfascia', s=2)
    cw = (xb - xa) / n; face = '+z' if sg > 0 else '-z'
    for i in range(n):
        cx = xa + (i + .5) * cw; zc = zw + sg * .3
        box(cx - .2, cx + .2, DK + .94, DK + .955, zc - .17, zc + .17, 'neon_cyan', sol=False, s=1)
        tube(cx, zw + sg * .12, DK + .94, DK + 1.25, .025, 'rpipe', 6)
        pic('wall_cyan', cx, DK + 2.0, zw + sg * .06, cw - .2, 1.2, face, th=.1)
    z0_, z1_ = sorted((zw + sg * .02, zw + sg * .09)); N(xa + .05, xb - .05, DK + 2.7, DK + 2.76, z0_, z1_, 'mag')


def wc_room(z0, z1, col, male, dz):
    x0 = XH0; zc = (z0 + z1) / 2
    floor(x0, WX1, z0, z1, 'tile', h=.04, s=3)
    for (a, b, c, d) in ((x0, x0 + .06, z0, z1),):
        box(a, b, DK, DK + 3.0, c, d, 'tile', sol=False, s=2)
    box(x0, WX1, DK, DK + 3.0, z0, z0 + .06, 'tile', sol=False, s=2)       # azulejo na parede norte
    N(x0 + 1, WX1 - 1, DK + .04, DK + .08, zc - .06, zc + .06, col)
    for k in range(4): N(x0 + 2.0 + k * 3.6, x0 + 2.07 + k * 3.6, HC - .08, HC, z0 + .5, z1 - .5, col)
    for k in range(3): light(x0 + 3 + k * 5.2, DK + 3.8, zc, CY if col == 'cyan' else MG, 1.2, 10)
    nst = 4 if male else 8
    for i in range(nst):
        xa = x0 + .4 + i * 1.3
        stall(xa, xa + 1.3, z0 + 1.9, z0, col)
    # pias na parede sul da sala
    nsk = 4 if male else 5
    sinks(x0 + 1.0, x0 + 1.0 + nsk * 1.7, z1, -1, nsk)
    if male:
        for i in range(4):
            z = z0 + 3.4 + i * 1.1
            box(x0, x0 + .4, DK + .5, DK + 1.2, z + .28, z + .72, 'rmetal', s=1, sol=False)
            box(x0, x0 + .3, DK + .55, DK + 1.15, z + .32, z + .68, 'rpipe', s=1, sol=False)
            if i < 3: box(x0, x0 + .5, DK + .4, DK + 1.6, z + .96, z + 1.0, 'rfascia', sol=False, s=1)
    # sofá e puff junto à porta
    sofa(WX1 - 3.2, WX1 - .6, zc + (-.2 if dz < zc else -.2) - 2.6 if False else z1 - 3.0, z1 - .35, col, 's', y=DK)
    for (px, pz) in ((x0 + 4.0, zc + .2), (x0 + 6.5, zc + .2)):
        cylv(px, pz, DK, DK + .42, .38, 'rfascia', 12, s=1.5); cylv(px, pz, DK + .42, DK + .48, .32, 'rstage', 12, s=1)
    planter(x0 + .9, z1 - .8, col, y=DK)


def restrooms():
    t = .4; zFa, zFb = ZH0, -29.5; zMa, zMb = -29.1, -14.5
    box(XH0, WX1 + t, DK, HC, zFb, zMa, 'tile', s=3, ft={'+z': 'tile'})
    box(XH0, WX1 + t, DK, HC, zMb - .4, zMb, 'tile', s=3, ft={'+z': 'rfascia'})
    box(XH0, WX1 + t, HC, HC + .3, ZH0, zMb, 'rmetal', top='rmetal', s=4)
    for (z0, z1, dz, col, male) in ((zFa, zFb, -35.8, 'mag', False), (zMa, zMb - .4, -21.8, 'cyan', True)):
        zlo, zhi = (z0, z1)
        box(WX1, WX1 + t, DK, HC, zlo, dz - 1.6, 'tile', s=3, ft={'+x': 'rfascia'})
        box(WX1, WX1 + t, DK, HC, dz + 1.6, zhi, 'tile', s=3, ft={'+x': 'rfascia'})
        box(WX1, WX1 + t, DK + 3.2, HC, dz - 1.6, dz + 1.6, 'tile', s=3, ft={'+x': 'rfascia'})
        wc_room(z0, z1, col, male, dz)
        xf = WX1 + t
        N(xf, xf + .06, DK, DK + 3.22, dz - 1.7, dz - 1.6, col); N(xf, xf + .06, DK, DK + 3.22, dz + 1.6, dz + 1.7, col); N(xf, xf + .06, DK + 3.12, DK + 3.22, dz - 1.7, dz + 1.7, col)
        pic('sign_wm' if male else 'sign_wf', xf + .06, DK + 4.05, dz, 2.6, 1.3, '+x', th=.1)
        light(xf + 1.4, DK + 3.4, dz, CY if col == 'cyan' else MG, 1.3, 10)
    # corredor/antessala dos banheiros: mármore, faixas de neon e vasos
    floor(WX1 + t, -26.0, ZH0, -14.0, 'marble', h=.05, s=6)
    N(WX1 + t, WX1 + t + .06, DK + 3.6, DK + 3.7, ZH0, zMb, 'mag'); N(WX1 + t, WX1 + t + .06, DK + .25, DK + .33, ZH0, zMb, 'cyan')
    for z in (-39.0, -29.3, -17.0): planter(-27.6, z, 'cyan', y=DK)
    sofa(-33.2, -31.0, -33.6, -30.2, 'mag', 'w', y=DK) if False else None
    # placa grande WC pendurada na entrada do corredor, com seta de neon
    for xx in (-33.2, -27.4): tube(xx, -13.6, DK, DK + 5.2, .07, 'rpipe', 8)
    pic('sign_wc', -30.3, DK + 5.3, -13.6, 6.4, 3.2, '+z', th=.25)
    N(-33.9, -26.7, DK + 6.95, DK + 7.02, -13.7, -13.5, 'cyan'); N(-33.9, -26.7, DK + 3.6, DK + 3.67, -13.7, -13.5, 'mag')
    N(-31.0, -30.5, DK + .05, DK + .1, -14.0, -2.0, 'cyan')
    light(-30.3, DK + 4, -12, MG, 1.4, 12); light(-30.3, DK + 4, -26, CY, 1.3, 12); light(-30.3, DK + 4, -38, MG, 1.2, 12)


# ---------- sala VIP (nordeste) ----------
def vip():
    x0, x1 = 35.0, XH1; z0, z1 = ZH0, -14.0; dz = -28.0; t = .4
    floor(x0, x1, z0, z1, 'carpet', h=.05, s=5)
    box(x0 - t, x0, DK, DK + 7.0, z0, dz - 2.0, 'rfascia', top='rmetal', s=3); box(x0 - t, x0, DK, DK + 7.0, dz + 2.0, z1, 'rfascia', top='rmetal', s=3)
    box(x0 - t, x0, DK + 4.2, DK + 7.0, dz - 2.0, dz + 2.0, 'rfascia', top='rmetal', s=3)
    box(x0, x1, DK, DK + 7.0, z1, z1 + .4, 'rfascia', top='rmetal', s=3)
    box(x0 - t, x1, DK + 7.0, DK + 7.3, z0, z1 + .4, 'rmetal', top='rmetal', s=4)
    for (a, b) in ((dz - 2.1, dz - 2.0), (dz + 2.0, dz + 2.1)): N(x0 - t - .06, x0 - t, DK, DK + 4.22, a, b, 'mag')
    N(x0 - t - .06, x0 - t, DK + 4.1, DK + 4.22, dz - 2.1, dz + 2.1, 'mag')
    pic('sign_vip', x0 - t - .06, DK + 5.6, dz, 3.4, 1.7, '-x', th=.1)
    # mobília: sofás em volta de uma mesa central, balcão e plantas
    sofa(38.0, 46.0, -39.5, -37.7, 'mag', 'n', y=DK); sofa(38.0, 46.0, -30.5, -28.7, 'cyan', 's', y=DK); sofa(46.5, 48.3, -38.0, -30.3, 'mag', 'e', y=DK)
    box(40.0, 44.0, DK, DK + .45, -36.5, -32.5, 'rmetal', top='rstage', s=2); N(40.0, 44.0, DK + .45, DK + .5, -36.5, -32.5, 'cyan')
    box(36.0, 49.0, DK, DK + 1.1, -19.5, -18.2, 'rmetal', top='rstage', s=2); N(36.0, 49.0, DK + .3, DK + .36, -18.2, -18.15, 'mag')
    for xx in range(37, 49, 2): cylv(xx + .0, -17.0, DK, DK + .75, .22, 'rfascia', 10, s=1.5)
    for yy in (1.6, 2.4): box(36.5, 48.5, DK + yy, DK + yy + .07, -14.8, -14.3, 'rpipe', sol=False, s=1)
    for i in range(37, 49):
        for j, yy in enumerate((1.67, 2.47)): N(i - .06, i + .06, DK + yy, DK + yy + .35, -14.7, -14.4, CC[(i + j) % 2])
    for (x, z) in ((36.2, -40.5), (36.2, -16.0), (49.0, -26.0)): planter(x, z, 'cyan' if z < -30 else 'mag', y=DK)
    ring(42.0, -34.5, DK + 6.4, 2.4, 'neon_mag', 20, .07)
    light(42, DK + 5.5, -34, MG, 1.6, 14); light(42, DK + 5.5, -22, CY, 1.3, 12); light(46, DK + 4, -17, MG, 1.0, 9)


# ---------- bar grande (embaixo da ala leste) ----------
def bar():
    x1 = XH1
    floor(26.0, XH1, 19.0, ZH1, 'carpet', h=.05, s=5)
    box(40.5, 43.0, DK, DK + 1.15, 22.0, 40.0, 'rmetal', top='rstage', s=2)
    N(40.46, 40.5, DK + .3, DK + .4, 22.0, 40.0, 'cyan'); N(40.46, 40.5, DK + .85, DK + .91, 22.0, 40.0, 'mag')
    N(40.5, 43.0, DK + 1.15, DK + 1.2, 21.95, 22.05, 'cyan')
    box(43.0, 44.4, DK, DK + .9, 22.0, 40.0, 'rfascia', top='rmetal', s=2)
    for yy in (1.4, 2.2, 3.0, 3.8): box(x1 - 1.1, x1 - .5, DK + yy, DK + yy + .07, 22.5, 40.0, 'rpipe', sol=False, s=1)
    for i in range(23, 40):
        for j, yy in enumerate((1.47, 2.27, 3.07, 3.87)): N(x1 - .95, x1 - .75, DK + yy, DK + yy + .4, i - .08, i + .08, CC[(i + j) % 2])
    pic('sign_bar', x1 - .12, DK + 6.6, 31.0, 7.0, 3.5, '-x', th=.1)
    for zz in range(23, 40, 2):
        cylv(39.3, zz, DK, DK + .75, .22, 'rfascia', 10, s=1.5); box(39.04, 39.56, DK + .75, DK + .82, zz - .26, zz + .26, 'rstage', sol=False, s=1)
    N(26.0, XH1 - .5, CLs - .08, CLs - .02, 19.0, 19.1, 'cyan')
    for (x, z) in ((30.5, 25.0), (30.5, 31.0), (30.5, 37.0), (35.0, 28.0), (35.0, 35.0)):
        table(x, z, CC[int(z) % 2], r=.5, h=1.05)
        for a in range(3):
            ang = a * 2.09; cylv(x + .95 * math.cos(ang), z + .95 * math.sin(ang), DK, DK + .72, .2, 'rfascia', 10, s=1.5); cylv(x + .95 * math.cos(ang), z + .95 * math.sin(ang), DK + .72, DK + .78, .25, 'rstage', 10, s=1)
    sofa(26.5, 29.0, 38.5, 41.5, 'mag', 's', y=DK) if False else None
    light(41.5, DK + 3.8, 26, MG, 1.7, 13); light(41.5, DK + 3.8, 34, CY, 1.6, 13); light(32, DK + 5, 30, PU, 1.2, 12); light(47, DK + 3.5, 30, CY, 1.2, 10)


# ---------- lounge (embaixo da ala oeste) ----------
def lounge_w():
    floor(-XH1, -26.0, 19.0, ZH1, 'carpet', h=.05, s=5)
    pic('sign_lounge', XH0 + .12, DK + 6.6, 31.0, 6.0, 3.0, '+x', th=.1)
    N(XH0, XH0 + .08, DK + 8.2, DK + 8.3, 19.5, 41.5, 'mag')
    for k, (cx, cz) in enumerate(((-44.0, 25.0), (-44.0, 34.0), (-34.0, 24.0), (-34.0, 36.0))):
        col = CC[k % 2]
        sofa(cx - 2.0, cx + 2.0, cz - 3.0, cz - 1.9, col, 's', y=DK); sofa(cx - 2.0, cx + 2.0, cz + 1.9, cz + 3.0, col, 'n', y=DK)
        box(cx - 1.0, cx + 1.0, DK, DK + .4, cz - .6, cz + .6, 'rmetal', top='rstage', s=1.5); N(cx - .95, cx + .95, DK + .4, DK + .44, cz - .55, cz + .55, col)
        light(cx, DK + 4.2, cz, CY if col == 'cyan' else MG, 1.2, 10)
    # parede de espelho/neon com moldura
    for k in range(3): N(XH0 + .02, XH0 + .08, DK + 1.2 + k * 2.0, DK + 1.28 + k * 2.0, 38.6 - 0, 41.4, CC[k % 2]) if False else None
    for (x, z) in ((-48.8, 21.0), (-48.8, 41.0), (-28.0, 21.0), (-28.0, 41.0)): planter(x, z, 'cyan', y=DK)


# ---------- foyer, porta e praça ----------
def rope(x, z, col):
    cylv(x, z, DK, DK + .06, .18, 'rmetal', 10, s=1); tube(x, z, DK + .06, DK + 1.0, .035, 'rpipe', 8)
    box(x - .08, x + .08, DK + 1.0, DK + 1.12, z - .08, z + .08, 'neon_' + col, sol=False)


def foyer():
    floor(-26.0, 26.0, 19.0, ZH1, 'marble', h=.05, s=6)
    # tapete central da porta até a pista, com frisos
    box(-3.5, 3.5, DK, DK + .07, 19.0, ZH1, 'carpet', top='carpet', s=4, sol=False, sub=8)
    for xx in (-3.5, 3.4): N(xx, xx + .1, DK + .07, DK + .1, 19.0, ZH1, 'mag')
    # fila com cordões
    for i, zz in enumerate((23.0, 26.0, 29.0, 32.0, 35.0)): rope(-3.8, zz, 'mag'); rope(3.8, zz, 'cyan')
    for k in range(4): beam((-3.8, DK + .9, 23 + 3 * k), (-3.8, DK + .9, 26 + 3 * k), .02, 'neon_mag'); beam((3.8, DK + .9, 23 + 3 * k), (3.8, DK + .9, 26 + 3 * k), .02, 'neon_cyan')
    # colunas redondas com anéis de neon
    for (x, z, c) in ((-12, 24, 'cyan'), (12, 24, 'mag'), (-12, 36, 'mag'), (12, 36, 'cyan'), (-20, 30, 'cyan'), (20, 30, 'mag')): col_round(x, z, DK, CLs, .7, c)
    # lustre de neon
    for (r, c) in ((5.0, 'neon_cyan'), (3.0, 'neon_mag'), (1.4, 'neon_cyan')):
        ring(0, 30, CLs - 1.4, r, c, 32, .1)
    for a in range(6): tube(4.5 * math.cos(a * 1.047), 30 + 4.5 * math.sin(a * 1.047), CLs - 1.4, CLs, .04, 'rpipe', 6)
    light(0, CLs - 2.5, 30, MG, 2.0, 18)
    # bilheteria (oeste) e chapelaria (leste) ao lado da porta
    for s, nm, col in ((-1, 'bilheteria', 'cyan'), (1, 'chapelaria', 'mag')):
        a, b = (-17.0, -8.0) if s < 0 else (8.0, 17.0)
        box(a, b, DK, DK + 1.15, 36.5, 38.0, 'rmetal', top='rstage', s=2); N(a, b, DK + .3, DK + .36, 36.46, 36.5, col)
        N(a, b, DK + 1.15, DK + 1.2, 36.5, 36.55, col)
        box(a, b, DK, DK + 3.2, 38.0, 41.6, 'rfascia', top='rmetal', s=2, sol=False) if False else None
        for xx in (a + .5, b - .5): tube(xx, 38.2, DK + 1.15, DK + 3.4, .05, 'rpipe', 6)
        box(a, b, DK + 3.4, DK + 3.55, 36.4, 38.6, 'rfascia', top='rmetal', s=2, sol=False); N(a, b, DK + 3.3, DK + 3.36, 36.4, 36.46, col)
        if s > 0:
            for i in range(10): tube(a + .5 + i * .85, 40.6, DK + .1, DK + 3.1, .03, 'rpipe', 6) if False else None
            box(a, b, DK + 2.8, DK + 2.86, 40.8, 41.4, 'rpipe', sol=False, s=1)
            for i in range(11): N(a + .4 + i * .8 - .04, a + .4 + i * .8 + .04, DK + .8, DK + 2.8, 41.0, 41.1, CC[i % 2])
        light((a + b) / 2, DK + 3.0, 36.0, CY if col == 'cyan' else MG, 1.1, 9)
    for (x, c) in ((-8, MG), (8, MG), (0, CY)): light(x, DK + 6, 24, c, 1.3, 14)
    light(0, DK + 6, 38, CY, 1.5, 14)
    # praça de entrada (fora): piso escuro, tapete, postes, bancos e vasos
    zo = ZH1 + .6
    box(-18, 18, DK, DK + .03, ZH1, zo + 12.0, 'marble', top='marble', s=6, sol=False, sub=8)
    box(-3.5, 3.5, DK, DK + .06, zo, zo + 12.0, 'carpet', top='carpet', s=4, sol=False, sub=8)
    for xx in (-3.5, 3.4): N(xx, xx + .1, DK + .06, DK + .09, zo, zo + 12.0, 'mag')
    for zz in (zo, zo + 11.9): N(-18, 18, DK + .03, DK + .07, zz, zz + .1, 'cyan')
    for xx in (-18, 17.8): N(xx, xx + .2, DK + .03, DK + .07, zo, zo + 12.0, 'mag')
    for k, x in enumerate((-15, 15)): S6.lamp(x, zo + 3.0, CC[k % 2])
    for x in (-10, 10): S6.bench_out(x, zo + 9.5)
    for zz in (zo + 2.0, zo + 4.5, zo + 7.0): rope(-3.8, zz, 'mag'); rope(3.8, zz, 'cyan')
    for (x, z) in ((-7, zo + 1.5), (7, zo + 1.5), (-14, zo + 10), (14, zo + 10)): planter(x, z, 'cyan' if x < 0 else 'mag', y=DK)
    light(0, DK + 5, zo + 4, CY, 1.7, 18); light(0, DK + 9, ZH1 + 1.0, MG, 1.5, 14); light(-12, DK + 5, zo + 6, MG, 1.2, 12); light(12, DK + 5, zo + 6, CY, 1.2, 12)


def props_out():
    for k, (x, z) in enumerate(((56.0, 20.0), (56.0, -24.0), (-56.0, 10.0), (-56.0, -24.0), (-30.0, 55.0), (30.0, 55.0), (60.0, 46.0))):
        S6.lamp(x, z, 'cyan' if k % 2 == 0 else 'mag')
    for (x, z) in ((58.0, 30.0), (-30.0, 50.0), (24.0, 53.0)): S6.bench_out(x, z)
    for (x, z) in ((-44.0, 54.0), (56.0, 50.0), (52.0, -38.0)): S6.crates(x, z)


def facade():
    zo = ZH1 + .6
    pic('sign_club', 0, DK + 20.0, zo + .15, 24.0, 12.0, '+z', th=.4)
    for (a, b) in ((-12.4, -12.0), (12.0, 12.4)): N(a, b, DK + 14.0, DK + 26.0, zo, zo + .45, 'mag')
    N(-12.4, 12.4, DK + 26.0, DK + 26.4, zo, zo + .45, 'cyan'); N(-12.4, 12.4, DK + 13.6, DK + 14.0, zo, zo + .45, 'cyan')
    box(-8.0, 8.0, DK + 8.4, DK + 9.0, zo, zo + 6.0, 'rfascia', top='rmetal', s=2, sol=False)
    N(-8.0, 8.0, DK + 8.4, DK + 8.48, zo + 5.9, zo + 6.0, 'mag'); N(-8.0, -7.92, DK + 8.4, DK + 8.48, zo, zo + 6.0, 'cyan'); N(7.92, 8.0, DK + 8.4, DK + 8.48, zo, zo + 6.0, 'cyan')
    for sx in (-7.6, 7.6): tube(sx, zo + 5.6, DK, DK + 8.4, .12, 'rpipe', 8); N(sx - .14, sx + .14, DK + 1.0, DK + 1.1, zo + 5.46, zo + 5.74, 'mag')
    for sx in (-5, 0, 5): light(sx, DK + 8.0, zo + 3.0, MG if sx else CY, 1.3, 9)
    for k, yy in enumerate((3.2, 9.6, 15.5, 21.5, 27.5)):
        c = CC[k % 2]
        N(XH0 - .66, XH0 - .6, DK + yy, DK + yy + .12, ZH0 - .6, ZH1 + .6, c); N(XH1 + .6, XH1 + .66, DK + yy, DK + yy + .12, ZH0 - .6, ZH1 + .6, c)
        N(XH0 - .6, XH1 + .6, DK + yy, DK + yy + .12, ZH0 - .66, ZH0 - .6, c)
        if yy > 12: continue
        N(XH0 - .6, -12.6, DK + yy, DK + yy + .12, ZH1 + .6, ZH1 + .66, c); N(12.6, XH1 + .6, DK + yy, DK + yy + .12, ZH1 + .6, ZH1 + .66, c)
    for (x, z) in ((XH0 - .6, ZH1 + .6), (XH1 + .6, ZH1 + .6), (XH0 - .6, ZH0 - .6), (XH1 + .6, ZH0 - .6)): N(x - .06, x + .06, DK, RT + .8, z - .06, z + .06, 'mag')
    for k, yy in enumerate((3.2, 9.6, 15.5)):
        pass


def build():
    for k in list(BAT): del BAT[k]
    GLOW.clear(); BLK.clear(); LIGHTS.clear(); NEONLIGHT_BUDGET[0] = 0
    # chão do mapa + extensões para o clube maior
    S5.base()
    box(-64, -30, 0, DK, -46, 62, 'rmetal', top='rdeck', s=4)
    box(-30, 84, 0, DK, 34, 62, 'rmetal', top='rdeck', s=4)
    floor(XH0, XH1, ZH0, ZH1, 'marble', h=.03, s=6)
    dance2(); S5.stage_body(); S5.stairs_side(-1); S5.stairs_side(1); S5.side_rails(); S5.rig()
    shell(); mezzanine(); balcony_props()
    restrooms(); vip(); bar(); lounge_w(); foyer(); facade(); props_out()
    ball(0.0, DK + 19.0, -2.0)
    light(0, 40, 0, (.5, .5, .8), .22, 90)
    S5.GLOW['rstage'] = .75; S5.GLOW['rfascia'] = .8
