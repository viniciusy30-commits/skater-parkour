# v25: camarote VIP no andar de cima (dos dois lados do palco, subindo pelas escadas da piscina),
#      piscina refeita (fundo de vidro, costelas de aço, frente de vidro, peixes), paredes em módulos,
#      bronze fosco no lugar do dourado e lounge de backstage no lugar do camarote antigo.
import math
import random
import numpy as np
from scene11b import *
import scene11b as B
import scene11 as S11

DZ = 20.25                       # deslocamento do camarote antigo (z -54..-27,75) para o novo (z -33,75..-7,5)
GN0, GN1 = -33.75, -7.5          # bloco norte do camarote (ao lado do palco, sem passar para trás dele)
STX = 46.3                       # borda leste das lajes ao lado das escadas (escada em x 46,7..49,7)
WD = .2                          # espessura dos painéis de parede


# ---------------------------------------------------------------- utilidades
def shift_new(fn, dz, *a):
    """roda fn e desloca em z tudo o que ela criou (vértices, colisões, luzes)"""
    snap = {k: len(v[0]) for k, v in gen.BAT.items()}
    nb, nl = len(gen.BLK), len(gen.LIGHTS)
    fn(*a)
    for k, (verts, idx) in gen.BAT.items():
        for p in verts[snap.get(k, 0):]:
            p[2] += dz
            if len(p) > 10: p[10] += dz
    for b in gen.BLK[nb:]: b['z'] = round(b['z'] + dz, 3)
    for i in range(nl, len(gen.LIGHTS)):
        l = gen.LIGHTS[i]; gen.LIGHTS[i] = (l[0], l[1], l[2] + dz, l[3], l[4], l[5])


# ---------------------------------------------------------------- paredes em módulos
def wbox(wall, a, b, y0, y1, tex, d=WD, s=3.0):
    if wall == 'E': fl(XH1 - d, XH1, y0, y1, a, b, tex, s=s)
    elif wall == 'N': fl(a, b, y0, y1, ZH0, ZH0 + d, tex, s=s)
    else: fl(a, b, y0, y1, ZH1 - d, ZH1, tex, s=s)


def wneon(wall, a, b, y0, y1, col, d=WD, t=.04):
    if wall == 'E': N(XH1 - d - t, XH1 - d, y0, y1, a, b, col)
    elif wall == 'N': N(a, b, y0, y1, ZH0 + d, ZH0 + d + t, col)
    else: N(a, b, y0, y1, ZH1 - d - t, ZH1 - d, col)


def wart(wall, tex, c, y, w, h):
    if wall == 'E': art(tex, XH1 - WD - .1, y, c, w, h, '-x')
    elif wall == 'N': art(tex, c, y, ZH0 + WD + .1, w, h, '+z')
    else: art(tex, c, y, ZH1 - WD - .1, w, h, '-z')


def wsconce(wall, c, y, col):
    if wall == 'E': sconce(XH1 - WD, y, c, '-x', col)
    elif wall == 'N': sconce(c, y, ZH0 + WD, '+z', col)
    else: sconce(c, y, ZH1 - WD, '-z', col)


ARTS = ('graffiti', 'holo_a', 'graffiti2', 'holo_b')


def wall_band(wall, edges, yb, yt, art_on=True, fins=True):
    """uma faixa de parede: pilastras com LED, rodapé, ripado de nogueira, friso de LED, campo de espelho/couro e coroa"""
    n = len(edges) - 1; PW = 1.6
    E0, E1 = edges[0], edges[-1]
    for i in range(n + 1):                                   # pilastras
        a = max(edges[i] - PW / 2, E0); b = min(edges[i] + PW / 2, E1)
        wbox(wall, a, b, yb, yt, 'rmetal', d=.42, s=2)
        c = (a + b) / 2
        if b - a > PW * .9: wneon(wall, c - .04, c + .04, yb + .5, yt - .5, ('cyan', 'mag')[i % 2], d=.42)
    for i in range(n):
        pa = edges[i] + (PW / 2 if i > 0 else 0); pb = edges[i + 1] - (PW / 2 if i < n - 1 else 0)
        if pb - pa < 1.0: continue
        zc = (pa + pb) / 2; col = ('cyan', 'mag')[i % 2]
        y1 = yb + 7.0 if yt - yb > 11 else yt - 1.7
        wbox(wall, pa, pb, yb, yb + .55, 'rmetal', d=.26, s=2)                       # rodapé
        wbox(wall, pa, pb, yb + .55, y1, 'wall_slat', s=3)                           # ripado de nogueira
        wneon(wall, pa + .1, pb - .1, y1, y1 + .07, col, d=.26)                      # friso de LED
        fy0 = y1 + .12; fy1 = yt - .8
        wbox(wall, pa, pb, fy0, fy1, 'wall_mirror' if i % 2 == 0 else 'wall_leather', s=3)
        wbox(wall, pa, pb, fy1, yt, 'rfascia', d=.36, s=3)                           # coroa
        wneon(wall, pa + .1, pb - .1, fy1 + .06, fy1 + .12, ('mag', 'cyan')[i % 2], d=.36)
        if fins and fy1 - fy0 > 6:
            for k in (-1, 1): wneon(wall, zc + k * 1.8 - .03, zc + k * 1.8 + .03, fy0 + .6, fy1 - .6, ('mag', 'cyan')[i % 2], d=WD)
        if art_on and y1 - yb > 6:
            wart(wall, ARTS[i % len(ARTS)], zc, yb + 3.9, 4.4, 2.6)
            for k in (-1, 1): wsconce(wall, zc + k * 2.9, yb + 3.0, col)


def walls_east():
    """parede leste (x=50) + metade leste da parede dos fundos e da parede da entrada; o oeste vem do espelhamento"""
    EE = [-55.8] + list(np.arange(-48, 32.1, 8)) + [41.8]
    for (yb, yt) in ((DK, CLs - .2), (UYc, RT - 1.5)): wall_band('E', EE, yb, yt, art_on=(yb != DK))
    NE = [22.0, 29.0, 36.0, 43.0, 49.8]
    wall_band('N', NE, DK, RT - 1.5, art_on=False)
    SE = [6.0 + 44 / 6.0 * k for k in range(7)]; SE[-1] = 49.8
    for (yb, yt) in ((DK, CLs - .2), (UYc, RT - 1.5)): wall_band('S', SE, yb, yt, art_on=False)


# ---------------------------------------------------------------- casca (teto, treliças, anéis, portas), sem o acabamento antigo
def shell3():
    W = .6
    box(XH0 - W, XH0, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH1, XH1 + W, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0, XH1, DK, RT, ZH0 - W, ZH0, 'rfascia', top='rmetal', s=5)
    D = S10.DOORW
    box(XH0, -D, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(D, XH1, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(-D, D, DK + 8.0, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0 - W, XH1 + W, RT, RT + .8, ZH0 - W, ZH1 + W, 'rmetal', top='rmetal', s=6)
    for zz in range(-48, 48, 16): N(XH0 + 1, XH1 - 1, RT - .06, RT, zz - .05, zz + .05, 'cyan')
    for i, xx in enumerate(range(-44, 45, 22)): N(xx - .05, xx + .05, RT - .06, RT, ZH0 + 1, ZH1 - 1, 'mag')
    for (x, z, r, c) in ((0, 3, 9, 'neon_cyan'), (0, 3, 14, 'neon_mag'), (0, 3, 19, 'neon_cyan')):
        ring(x, z, DK + 29.5, r, c, 48, .12)
        for a in range(4): tube(x + r * math.cos(a * math.pi / 2), z + r * math.sin(a * math.pi / 2), DK + 29.5, RT, .05, 'rpipe', 6)
    for zz in (-4.0, 12.0): truss_h('x', -36, 36, DK + 25.5, zz, .8, 1.2)
    for xx in (-30.0, 30.0): truss_h('z', -8, 24, DK + 25.5, xx, .8, 1.2)
    for xx in (-30, -18, -6, 6, 18, 30):
        for zz in (-4.0, 12.0): tube(xx, zz, DK + 25.9, RT, .04, 'rpipe', 6)
    pic('sign_dj', 0, DK + 27.0, ZH0 + .1, 10.0, 5.0, '+z', th=.2)
    pic('sign_exit', 0, DK + 9.1, ZH1 - .06, 3.6, 1.8, '-z', th=.1)
    for xx in (-D - .15, D + .05): N(xx, xx + .1, DK, DK + 8.1, ZH1 - .08, ZH1 + .66, 'mag')
    N(-D - .15, D + .15, DK + 8.0, DK + 8.12, ZH1 - .08, ZH1 + .66, 'cyan')
    for (x, z, c) in ((-48.5, -30, CY), (48.5, -30, MG), (-48.5, 14, MG), (48.5, 14, CY), (-48.5, 34, CY), (48.5, 34, MG)):
        light(x, DK + 14, z, c, 1.0, 16)
    for (x, c) in ((-24, MG), (0, PU), (24, CY)):
        light(x, DK + 24, -8, c, 1.2, 24); light(x, DK + 24, 24, c, 1.0, 22)


# ---------------------------------------------------------------- piscina nova
def fish(x, y, z, L, col, d):
    tex = 'neon_cyan' if col == 'cyan' else 'neon_mag'
    beam((x, y, z), (x - d * L, y, z), .13, tex, .02)                                   # corpo (cone)
    beam((x - d * L, y, z), (x - d * (L + .22), y + .12, z), .03, tex, .02)             # cauda
    beam((x - d * L, y, z), (x - d * (L + .22), y - .12, z), .03, tex, .02)


def pool3():
    e = .5; ys = YB - .55; yt = UYc + .12; yw = UYc - .25
    solid(PX0, PX1, YB - .3, YB, PZ0, PZ1)                                              # fundo (colisão)
    # --- paredes laterais (inclui as pontas), de trás e soleira da frente: nenhuma face coincide com outra
    box(PX0 - e, PX0, ys, yt, PZ0 - e, PZ1 + e, 'rfascia', top='rmetal', bot='rmetal', s=2, sol=False,
        ft={'+x': 'pool_tile', '-x': 'wall_mirror', '-z': 'wall_mirror', '+z': 'wall_mirror'}, sub=3)
    box(PX1, PX1 + e, ys, yt, PZ0 - e, PZ1 + e, 'rfascia', top='rmetal', bot='rmetal', s=2, sol=False,
        ft={'-x': 'pool_tile', '+x': 'wall_mirror', '-z': 'wall_mirror', '+z': 'wall_mirror'}, sub=3)
    box(PX0, PX1, ys, yt, PZ1, PZ1 + e, 'rfascia', top='rmetal', bot='rmetal', s=2, sol=False,
        ft={'-z': 'pool_tile', '+z': 'wall_slat'}, sub=3)
    box(PX0, PX1, ys, YB - .1, PZ0 - .35, PZ0 + .25, 'rfascia', top='rmetal', bot='rmetal', s=2, sol=False, sub=3)   # soleira
    # pontas das paredes laterais: friso vertical de LED
    for xx in (PX0 - e / 2, PX1 + e / 2): N(xx - .04, xx + .04, ys + .12, yt - .05, PZ0 - e - .03, PZ0 - e, 'cyan')
    N(PX0, PX1, ys + .12, ys + .2, PZ0 - .38, PZ0 - .35, 'cyan')                          # LED da soleira
    # --- iluminação submersa por dentro das paredes
    for yy in (YB + .45, UYc - .9):
        N(PX0 + .01, PX0 + .08, yy, yy + .1, PZ0, PZ1, 'cyan'); N(PX1 - .08, PX1 - .01, yy, yy + .1, PZ0, PZ1, 'cyan')
        N(PX0, PX1, yy, yy + .1, PZ1 - .08, PZ1 - .01, 'mag' if yy > YB + 1 else 'cyan')
    # --- FRENTE (virada para o palco): vidro entre as paredes, montantes finos de aço escuro com friso de LED, tampa
    zg = PZ0
    solid(PX0 - e, PX1 + e, YB - .3, UYc + 1.0, PZ0 - .35, PZ0 + .02)
    gen.quad('+vidro', (PX0, YB - .1, zg), (PX1 - PX0, 0, 0), (0, UYc + 1.0 - YB + .1, 0), (0, 0, -1), su=3.0, sv=3.0, ax=(0, 1), sub=3)
    gen.quad('+vidro', (PX0, YB - .1, zg + .05), (PX1 - PX0, 0, 0), (0, UYc + 1.0 - YB + .1, 0), (0, 0, 1), su=2.2, sv=2.6, ax=(0, 1), sub=3)
    for k, xx in enumerate((-10.0, -5.0, 0.0, 5.0, 10.0)):
        fl(xx - .07, xx + .07, YB - .1, UYc + 1.05, zg - .09, zg + .09, 'rmetal', 'rmetal', s=1)
        N(xx - .016, xx + .016, YB + .1, UYc + .9, zg - .105, zg - .09, ('cyan', 'mag')[k % 2])
    fl(PX0, PX1, UYc + .98, UYc + 1.08, zg - .1, zg + .1, 'rfascia', 'rmetal', s=1)
    N(PX0, PX1, UYc + 1.08, UYc + 1.11, zg - .06, zg + .06, 'cyan')
    # --- água e fundo de vidro: camadas aditivas (vistas de baixo, de cima e de frente)
    W, Dp = PX1 - PX0, PZ1 - PZ0
    gen.quad('+vidro', (PX0, YB - .3, PZ0), (W, 0, 0), (0, 0, Dp), (0, -1, 0), su=3.0, sv=3.0, ax=(0, 2), sub=4)           # vidro do fundo (de baixo)
    gen.quad('+caustic', (PX0, YB - .27, PZ0), (W, 0, 0), (0, 0, Dp), (0, -1, 0), su=5.0, sv=5.0, ax=(0, 2), sub=4)         # cáusticas no fundo (de baixo)
    gen.quad('+caustic', (PX0, yw, PZ0), (W, 0, 0), (0, 0, Dp), (0, 1, 0), su=6.0, sv=6.0, ax=(0, 2), sub=4)               # superfície (de cima)
    gen.quad('+vidro', (PX0, yw - .02, PZ0), (W, 0, 0), (0, 0, Dp), (0, -1, 0), su=3.0, sv=3.0, ax=(0, 2), sub=4)          # superfície (de baixo)
    for zz in (PZ0 + 4.0, PZ0 + 8.0, PZ0 + 12.0):                                                                           # volume de água visto de frente
        gen.quad('+vidro', (PX0, YB, zz), (W, 0, 0), (0, yw - YB, 0), (0, 0, -1), su=3.0, sv=3.0, ax=(0, 1), sub=4)
    gen.quad('+caustic', (PX0, YB, PZ0 + .05), (W, 0, 0), (0, yw - YB, 0), (0, 0, -1), su=5.0, sv=3.0, ax=(0, 1), sub=3)
    gen.quad('+caustic', (PX0, YB, PZ0 + 7.0), (W, 0, 0), (0, yw - YB, 0), (0, 0, -1), su=6.0, sv=3.5, ax=(0, 1), sub=3)
    gen.quad('+caustic', (PX0 + .03, YB, PZ0), (0, 0, Dp), (0, yw - YB, 0), (1, 0, 0), su=5.0, sv=3.0, ax=(2, 1), sub=3)
    gen.quad('+caustic', (PX1 - .03, YB, PZ0), (0, 0, Dp), (0, yw - YB, 0), (-1, 0, 0), su=5.0, sv=3.0, ax=(2, 1), sub=3)
    # --- costelas de aço sob o vidro, com LED na face de baixo
    for k, zz in enumerate((7.6, 10.8, 14.0, 17.2, 20.4)):
        box(PX0, PX1, YB - .95, YB - .31, zz - .11, zz + .11, 'rmetal', top='rmetal', s=2, sol=False, skip=('+y',), sub=3)
        N(PX0, PX1, YB - 1.0, YB - .95, zz - .04, zz + .04, ('cyan', 'mag')[k % 2])
    for k, xx in enumerate((-11.0, -5.5, 0.0, 5.5, 11.0)):
        for (za, zb) in ((PZ0, 7.49), (7.71, 10.69), (10.91, 13.89), (14.11, 17.09), (17.31, 20.29), (20.51, PZ1)):
            box(xx - .1, xx + .1, YB - .88, YB - .31, za, zb, 'rmetal', top='rmetal', s=2, sol=False, skip=('+y',), sub=3)
            N(xx - .035, xx + .035, YB - .93, YB - .88, za, zb, ('mag', 'cyan')[k % 2])
    # --- peixes luminosos nadando
    rr = random.Random(25)
    for i in range(16):
        d = 1 if rr.random() < .5 else -1
        fish(rr.uniform(PX0 + 2, PX1 - 2), rr.uniform(YB + .5, UYc - .8), rr.uniform(PZ0 + 1.2, PZ1 - 1.2), rr.uniform(.45, .8), 'cyan' if i % 3 else 'mag', d)
    # --- escadinhas de mão
    def ladder(x, z, sg):
        for dz in (-.24, .24):
            tube(x, z + dz, YB + .1, UYc + .95, .035); tube(x - sg * .35, z + dz, UYc + .45, UYc + .95, .035)
            sq_beam((x, UYc + .95, z + dz), (x - sg * .35, UYc + .95, z + dz), .04, 'rpipe')
        for k in range(int((UYc - YB) / .4)): beam((x, YB + .45 + k * .4, z - .24), (x, YB + .45 + k * .4, z + .24), .022, 'rpipe')
    for z in (9.0, 14.0, 19.0):
        ladder(PX0 + .12, z, 1); ladder(PX1 - .12, z, -1)
    gen.BLK.append(dict(k=7, x=(PX0 + PX1) / 2, z=(PZ0 + PZ1) / 2, w=PX1 - PX0, d=PZ1 - PZ0, h=S10.PD, y0=UYc, c=-16751361, t=0, s=0, r=0))
    for (x, z, c, I) in ((0, 10, CY, 1.8), (-9, 12, CY, 1.3), (9, 12, CY, 1.3), (0, 18, MG, 1.0), (-9, 7, CY, 1.0), (9, 7, CY, 1.0)):
        light(x, YB - 1.4, z, c, I, 19)
    for (x, z) in ((-10, 12), (10, 12), (0, 19)): light(x, UYc + 2.8, z, CY, 1.0, 14)


# ---------------------------------------------------------------- mezanino (lajes centrais e das alas) + escadas
def mezz3():
    for (a, b, c, d) in ((-24.0, 24.0, 22.0, 42.0), (24.0, 50.0, 19.0, 42.0), (-50.0, -24.0, 19.0, 42.0), (15.0, 24.0, 6.0, 22.0), (-24.0, -15.0, 6.0, 22.0)):
        box(a, b, CLs, UYc, c, d, 'rmetal', top='rdeck', s=5)
        box(a, b, UYc, UYc + .03, c, d, 'carpet', top='carpet', s=5, sol=False, sub=8)
    for s in (-1, 1):
        S5.flight('z', -2.75, 1, 29, .75, 11.0 / 29, DK, s * 48.2, 3.0, (True, True))        # escada que sobe ao mezanino
        gl_rail(s * 15.0, 6.0, s * 27.0, 6.0, UYc)                                           # frente da faixa ao lado da piscina
    for s in (-1, 1):                                                                        # colunas sob as lajes
        for xx in (26.5, 33.0, 39.5): col_round(s * xx, 19.6, DK, CLs, .5, ('cyan', 'mag')[int(xx * 2) % 2])
        for zz in (8.0, 15.0): col_round(s * 23.4, zz, DK, CLs, .45, 'cyan')
    N(-24, 24, CLs + .1, CLs + .22, ZH1 - .07, ZH1, 'cyan')
    for s in (-1, 1):
        a, b = sorted((s * 15.0, s * 27.0)); N(a, b, CLs + .1, CLs + .22, 5.93, 6.0, 'cyan')


def mezz_props3():
    """igual ao mezz_props da v24, sem as arandelas da parede (agora a parede tem as suas)"""
    for s in (-1, 1):
        for i, zz in enumerate((8.0, 10.6, 13.2, 15.8, 18.4)):
            lounger2(s * 17.2, zz, ('cyan', 'mag')[i % 2]); lounger2(s * 20.2, zz, ('mag', 'cyan')[i % 2])
        palm(s * 15.9, 7.3, UYc, 3.0); palm(s * 15.9, 20.9, UYc, 3.0); palm(s * 22.9, 7.3, UYc, 2.6)
        for k, zz in enumerate((24.5, 33.5)):
            cabana2(s * 30.0, zz, ('cyan', 'mag')[(k + (s > 0)) % 2], -s); cabana2(s * 43.0, zz, ('cyan', 'mag')[(k + 1 + (s > 0)) % 2], -s)
        for (x, z) in ((s * 36.5, 21.0), (s * 36.5, 29.0), (s * 36.5, 38.0)): shrub(x, z, UYc)
        hightable(s * 36.5, 29.0, 'cyan', UYc, 1.0, 2, .5)
        fire_bowl(s * 36.5, 34.0, UYc, 'mag')
    bar_counter(-12, 12, 38.4, 39.6, UYc, 'mag', 'x')
    backbar(-11.6, 11.6, 41.3, '-z', UYc, 'cyan', 3)
    for xx in np.arange(-10.5, 11, 1.5): stool(xx, 37.3, UYc, .72, 'mag')
    for xx in (-8.0, 0.0, 8.0): pendant(xx, 38.4, UYc + 4.6, UYc + 3.4, 'mag')
    for (x, z, col) in ((-8, 29, 'mag'), (8, 29, 'cyan'), (0, 26, 'mag'), (-15, 27, 'cyan'), (15, 27, 'mag')): bistro(x, z, col, UYc)
    for (x0, x1) in ((-21.5, -14.5), (14.5, 21.5)): sofa2(x0, x1, 38.6, 40.8, 'cyan', 's', UYc)
    for xx in (-19.5, 19.5): palm(xx, 36.2, UYc, 3.0)
    chandelier(0.0, 30.0, UYc + 8.5, 2.6, 'mag')
    for (x, z, c) in ((-30, 24, CY), (30, 24, MG), (-43, 34, MG), (43, 34, CY), (-30, 36, CY), (30, 36, MG), (-18, 30, MG), (18, 30, CY), (0, 24, PU)):
        light(x, UYc + 3.5, z, c, 1.0, 13)


# ---------------------------------------------------------------- camarote (lado leste; o oeste é a cópia espelhada)
def vip_north():
    """bloco norte do camarote, nas coordenadas ANTIGAS (z -54..-27,75); shift_new move para z -33,75..-7,5"""
    y = UYc
    for zz in range(-52, -28, 4): N(28, 49, CLs - .05, CLs, zz - .05, zz + .05, 'mag')
    cols = ((28.3, -52.8), (28.3, -29.4), (44.5, -52.8), (44.5, -29.4))
    for (x, z) in cols:                                                                    # pérgola: postes de aço escuro
        cylv(x, z, y, y + 6.6, .2, 'rmetal', 12, s=1); cylv(x, z, y, y + .4, .3, 'rfascia', 12, s=1); cylv(x, z, y + 6.2, y + 6.6, .3, 'rfascia', 12, s=1)
        solid(x - .25, x + .25, y, y + 6.6, z - .25, z + .25)
    yt = y + 6.6
    for x in (28.3, 36.4, 44.5): fl(x - .15, x + .15, yt, yt + .32, -52.8, -29.4, 'rfascia', 'rmetal', s=1)
    for z in (-52.8, -41.1, -29.4): fl(28.3, 44.5, yt, yt + .32, z - .15, z + .15, 'rfascia', 'rmetal', s=1)
    for z in np.arange(-51.6, -29.5, 2.4): fl(28.3, 44.5, yt + .1, yt + .22, z - .05, z + .05, 'rmetal', 'rmetal', s=1)
    for x in (28.3, 36.4, 44.5): N(x - .05, x + .05, yt - .04, yt, -52.8, -29.4, 'mag')
    for z in (-52.8, -41.1, -29.4): N(28.3, 44.5, yt - .04, yt, z - .05, z + .05, 'cyan')
    for z0_, z1_ in ((-52.2, -43.0), (-39.5, -30.0)): drape(28.3, z0_, z1_, y + 4.6, yt, '+x', 'velvet')
    for cz, c in ((-50.5, 'mag'), (-43.5, 'cyan'), (-36.5, 'mag')): pod(32.2, cz, c, y, '-x', 3.4)
    chandelier(32.2, -43.5, y + 5.6, 1.7, 'cyan', yt)
    pendant(32.2, -50.5, yt, y + 4.4, 'mag'); pendant(32.2, -36.5, yt, y + 4.4, 'mag')
    hightable(31.2, -30.4, 'mag', y, 1.08, 3); hightable(35.8, -30.4, 'cyan', y, 1.08, 3)
    ring(39.6, -41.2, y + .045, 2.7, 'neon_mag', 32, .05); ring(39.6, -41.2, y + .045, 2.0, 'neon_cyan', 28, .035)
    fire_bowl(38.4, -45.4, y, 'mag'); fire_bowl(38.4, -37.0, y, 'cyan')
    for (x, z) in ((28.6, -53.2), (43.0, -31.2), (28.6, -31.4)): palm(x, z, y, 3.2)
    for z in (-47.5, -41.2, -34.9): shrub(41.6, z, y, .4)
    # bar privativo: parede de fundo própria (ripado) porque aqui não há parede de verdade
    backbar(37.0, 48.0, -53.65, '+z', y, 'mag', 3)
    pic('sign_champ', 42.5, y + 5.7, -53.63, 6.0, 3.0, '+z', th=.1)
    bar_counter(37.5, 48.0, -51.6, -50.4, y, 'mag', 'x')
    for xx in np.arange(38.4, 47.8, 1.45): stool(xx, -49.5, y, .72, 'mag')
    for xx in (39.0, 46.5): pendant(xx, -51.0, yt, y + 3.2, 'cyan')
    for cz in (-45.5, -39.0, -32.5): B.booth(46.6, cz, y, 'mag' if cz != -39.0 else 'cyan')
    for k in range(3): light(34 + k * 7, y + 4.5, -48 + k * 9, MG if k % 2 == 0 else CY, 1.0, 12)


def vip_south():
    """bloco sul do camarote (z -7,5..19): cabanas, ilha de bar, mesas altas e jardineiras"""
    y = UYc
    for k, zz in enumerate((-2.0, 5.5, 13.0)):
        cabana2(32.0, zz, ('mag', 'cyan', 'mag')[k], -1)
    bar_counter(37.6, 43.6, 5.2, 6.4, y, 'cyan', 'x')
    for xx in np.arange(38.2, 43.4, 1.3): stool(xx, 4.3, y, .72, 'cyan'); stool(xx, 7.3, y, .72, 'cyan')
    for xx in (38.4, 42.8): pendant(xx, 5.8, y + 7.0, y + 3.3, 'mag')
    chandelier(40.6, 5.8, y + 7.4, 2.2, 'mag', y + 10.0)
    ring(40.6, 5.8, y + .045, 3.6, 'neon_cyan', 36, .05); ring(40.6, 5.8, y + .045, 2.9, 'neon_mag', 32, .035)
    for (x, z, c) in ((37.0, 0.5, 'mag'), (44.0, 0.5, 'cyan'), (37.0, 11.5, 'cyan'), (44.0, 11.5, 'mag')): hightable(x, z, c, y, 1.08, 3)
    bistro(37.0, -5.0, 'mag', y); bistro(41.5, -5.0, 'cyan', y); bistro(37.0, 16.5, 'cyan', y); bistro(41.5, 16.5, 'mag', y)
    fire_bowl(40.6, -1.8, y, 'mag'); fire_bowl(40.6, 13.4, y, 'cyan')
    for z in np.arange(-6.5, 18.6, 3.0): shrub(45.7, z, y, .45)
    for (x, z) in ((45.3, -6.8), (45.3, 6.0), (45.3, 17.4), (28.4, -6.8), (28.4, 18.0)): palm(x, z, y, 3.2)
    for (x, z, c) in ((35, 6, MG), (41, 6, CY), (36, -4, CY), (36, 16, MG), (44, 0, MG), (44, 12, CY)): light(x, y + 3.5, z, c, 1.0, 13)


def under_south():
    """embaixo do bloco sul: lounge com colunas que seguram a laje"""
    fl(27.3, 46.0, DK, DK + .03, -7.2, 18.7, 'carpet', s=3, sub=8)
    for k, z in enumerate((-3.0, 6.0, 15.0)):
        col_round(28.4, z, DK, CLs, .5, ('cyan', 'mag')[k % 2]); col_round(37.5, z, DK, CLs, .5, ('mag', 'cyan')[k % 2]); col_round(45.4, z, DK, CLs, .5, ('cyan', 'mag')[k % 2])
    for k, z in enumerate((-2.5, 5.5, 13.5)): pod(41.0, z, ('cyan', 'mag', 'cyan')[k], DK, '-x', 3.2)
    for (x, z, c) in ((32.0, -4.5, 'mag'), (32.0, 3.5, 'cyan'), (32.0, 11.0, 'mag'), (32.0, 16.0, 'cyan')): bistro(x, z, c, DK)
    for (x, z) in ((28.0, -6.6), (28.0, 18.4), (45.8, -6.6)): palm(x, z, DK, 3.0)
    for k, z in enumerate((-2.5, 5.5, 13.5)): pendant(34.5, z, CLs, CLs - 3.4, ('cyan', 'mag', 'cyan')[k])
    for (x, z, c) in ((34, 0, CY), (34, 10, MG), (42, 5, PU)): light(x, DK + 4.5, z, c, 1.0, 12)


def gallery_east():
    y = UYc
    # lajes: A (ao lado do palco), B (ao lado da piscina, deixando o vão da escada), C (liga a faixa da piscina ao camarote)
    box(27.0, 50.0, CLs, y, GN0, -3.75, 'rmetal', top='rdeck', s=5)
    box(27.0, STX, CLs, y, -3.75, 19.0, 'rmetal', top='rdeck', s=5)
    box(24.0, 27.0, CLs, y, 6.0, 19.0, 'rmetal', top='rdeck', s=5)
    fl(24.0, 27.0, y, y + .03, 6.0, 19.0, 'carpet', s=5, sub=6)
    fl(27.3, 49.7, y, y + .03, GN0 + .3, GN1, 'wood', s=2.5, sub=8)
    fl(STX, 49.7, y, y + .03, GN1, -4.05, 'wood', s=2.5, sub=6)
    fl(27.3, STX - .3, y, y + .03, GN1, 18.7, 'wood', s=2.5, sub=8)
    # LED sob as lajes e nas bordas
    for zz in range(-31, -8, 5): N(28, 49, CLs - .05, CLs, zz - .05, zz + .05, 'mag')
    for zz in (-1, 4, 9, 14): N(28, STX - 1, CLs - .05, CLs, zz - .05, zz + .05, 'cyan')
    N(27.0, 27.07, CLs + .1, CLs + .22, GN0, 6.0, 'cyan'); N(27.0, 50.0, CLs + .1, CLs + .22, GN0, GN0 + .07, 'mag')
    # guarda-corpos de vidro
    gl_rail(27.0, 6.0, 27.0, GN0, y, col='mag')
    gl_rail(27.0, GN0, 36.5, GN0, y, col='mag'); gl_rail(48.5, GN0, 50.0, GN0, y, col='mag')
    gl_rail(STX, -3.75, STX, 19.0, y, col='cyan'); gl_rail(STX, -3.75, 50.0, -3.75, y, col='cyan')
    # parede de fundo do bar (norte) e do bar de baixo
    box(36.5, 48.5, y, y + 6.3, GN0 - .3, GN0 - .02, 'wall_slat', top='rmetal', s=3, sol=False)
    box(30.5, 46.5, DK, DK + 6.6, GN0 - .35, GN0 - .05, 'wall_slat', top='rmetal', s=3, sol=False)
    shift_new(vip_north, DZ)
    vip_south()
    shift_new(B.under_east, DZ)
    under_south()


def stairs_gate():
    """portal no topo da escada (lado leste)"""
    y = UYc; z = 20.6
    for x in (46.55, 49.85): cylv(x, z, y, y + 3.8, .14, 'rmetal', 10, s=1); cylv(x, z, y, y + .3, .22, 'rfascia', 10, s=1)
    fl(46.35, 50.05, y + 3.8, y + 4.1, z - .3, z + .3, 'rfascia', 'rmetal', s=1)
    N(46.5, 49.9, y + 3.76, y + 3.8, z - .26, z + .26, 'mag')
    pic('sign_camarote', 48.2, y + 5.05, z, 3.4, 1.7, '-z', th=.12)


def backstage_lounge():
    """no lugar do camarote antigo: lounge de backstage nos dois cantos atrás do palco (lado leste; oeste espelhado)"""
    y = DK
    fl(23.0, 49.6, y, y + .03, ZH0 + .4, -36.0, 'carpet', s=3, sub=8)
    pic('sign_backstage', 36.5, DK + 6.0, ZH0 + WD + .06, 6.5, 3.2, '+z', th=.1)
    pod(31.0, -49.0, 'mag', y, '+x', 3.4); pod(45.0, -49.0, 'cyan', y, '-x', 3.4)
    fire_bowl(38.0, -49.0, y, 'mag')
    ring(38.0, -49.0, y + .045, 2.4, 'neon_cyan', 28, .04)
    hightable(30.0, -40.5, 'cyan', y, 1.08, 3); hightable(46.0, -40.5, 'mag', y, 1.08, 3); bistro(38.0, -40.5, 'mag', y)
    for (x, z) in ((24.0, -54.5), (49.0, -54.5), (24.5, -37.0), (49.0, -37.0)): palm(x, z, y, 3.2)
    chandelier(38.0, -46.0, y + 8.0, 2.0, 'mag', y + 14.0)
    for (x, z, c) in ((31, -49, MG), (45, -49, CY), (38, -41, PU)): light(x, y + 4.0, z, c, 1.0, 12)


# ---------------------------------------------------------------- montagem
def build():
    for k in list(gen.BAT): del gen.BAT[k]
    gen.GLOW.clear(); gen.BLK.clear(); gen.LIGHTS.clear(); gen.NEONLIGHT_BUDGET[0] = 0
    S5.base()
    box(-64, -30, 0, DK, -46, 62, 'rmetal', top='rdeck', s=4)
    box(-30, 84, 0, DK, 34, 62, 'rmetal', top='rdeck', s=4)
    box(-64, 84, 0, DK, -64, -46, 'rmetal', top='rdeck', s=4)
    S10.floor(XH0, XH1, ZH0, ZH1, 'marble', h=.03, s=6)
    S10.dance2(); S5.stage_body(); S5.stairs_side(-1); S5.stairs_side(1); S5.side_rails(); S5.rig()
    shell3(); mezz3(); pool3(); mezz_props3()
    mirror_copy(walls_east)
    mirror_copy(gallery_east)
    mirror_copy(stairs_gate)
    mirror_copy(backstage_lounge)
    wc_shell(); mirror_copy(wc_room_e); wc_male_extra(); wc_female_extra(); wc_hall()
    bar_south(); lounge_w()
    S10.foyer(); foyer_extra(); S10.facade(); S10.props_out()
    S10.ball(0.0, DK + 19.0, -2.0)
    light(0, 40, 0, (.5, .5, .8), .2, 90)
    S5.GLOW['rstage'] = .6; S5.GLOW['rfascia'] = .6
    gen.LIGHTS[:] = [(l[0], l[1], l[2], l[3], l[4] * .75, l[5]) for l in gen.LIGHTS]
