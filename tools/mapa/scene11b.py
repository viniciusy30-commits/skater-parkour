# v24 (parte 2): camarotes VIP/Sky lounge em cima, banheiros atrás do palco, áreas embaixo, bares e lounges
import math
import numpy as np
from scene11 import *

GX0, GX1, GZ0, GZ1 = 27.0, 50.0, -54.0, -27.75       # camarote (lado leste; o oeste é a cópia espelhada)


def booth(cx, cz, y=UYc, col='mag'):
    sofa2(48.45, 49.75, cz - 2.2, cz + 2.2, col, 'e', y)
    sofa2(45.6, 48.45, cz - 2.4, cz - 1.5, col, 'n', y); sofa2(45.6, 48.45, cz + 1.5, cz + 2.4, col, 's', y)
    coffee(46.0, 47.3, cz - .55, cz + .55, col, y)
    rug(45.3, 49.8, cz - 2.5, cz + 2.5, y)
    vt = vtex(col)
    for zz in (cz - 2.68, cz + 2.68):                                              # divisórias de veludo
        fl(45.0, 49.8, y, y + 3.0, zz - .03, zz + .03, vt, s=1)
        fl(45.0, 49.8, y + 2.9, y + 3.0, zz - .06, zz + .06, 'gold', s=1)
        fl(44.95, 45.07, y, y + 3.3, zz - .08, zz + .08, 'gold', s=1)
    fl(44.9, 49.9, y + 3.3, y + 3.42, cz - 2.75, cz + 2.75, 'rfascia', 'gold', s=2)
    N(45.0, 49.8, y + 3.28, y + 3.32, cz - 2.6, cz + 2.6, col)
    pendant(47.0, cz, y + 3.3, y + 2.5, col, .26)
    light(47.0, y + 2.8, cz, MG if col == 'mag' else CY, .9, 8)


def vip_east():
    y = UYc
    box(GX0, GX1, CLs, y, GZ0, GZ1, 'rmetal', top='rdeck', s=5)
    fl(GX0 + .3, GX1 - .3, y, y + .03, GZ0 + .3, GZ1 - .3, 'wood', s=2.5, sub=8)
    for zz in range(-52, -28, 4): N(GX0 + 1, GX1 - 1, CLs - .05, CLs, zz - .05, zz + .05, 'mag')
    N(GX0, GX0 + .07, CLs + .1, CLs + .22, GZ0, GZ1, 'cyan'); N(GX0, GX1, CLs + .1, CLs + .22, GZ1 - .07, GZ1, 'mag')
    gl_rail(GX0, GZ0 + .1, GX0, GZ1, y, col='mag'); gl_rail(GX0, GZ1, 46.3, GZ1, y, col='mag')
    # pérgola dourada (apoiada em 4 colunas) com cortinas, ripas de LED e lustres
    cols = ((28.3, -52.8), (28.3, -29.4), (44.5, -52.8), (44.5, -29.4))
    for (x, z) in cols:
        cylv(x, z, y, y + 6.6, .2, 'gold', 12, s=1); cylv(x, z, y, y + .4, .3, 'rfascia', 12, s=1); cylv(x, z, y + 6.2, y + 6.6, .3, 'rfascia', 12, s=1)
        solid(x - .25, x + .25, y, y + 6.6, z - .25, z + .25)
    yt = y + 6.6
    for x in (28.3, 36.4, 44.5): fl(x - .15, x + .15, yt, yt + .32, -52.8, -29.4, 'gold', 'gold', s=1)
    for z in (-52.8, -41.1, -29.4): fl(28.3, 44.5, yt, yt + .32, z - .15, z + .15, 'gold', 'gold', s=1)
    for z in np.arange(-51.6, -29.5, 2.4): fl(28.3, 44.5, yt + .1, yt + .22, z - .05, z + .05, 'rmetal', 'rmetal', s=1)
    for x in (28.3, 36.4, 44.5): N(x - .05, x + .05, yt - .04, yt, -52.8, -29.4, 'mag')
    for z in (-52.8, -41.1, -29.4): N(28.3, 44.5, yt - .04, yt, z - .05, z + .05, 'cyan')
    for z0_, z1_ in ((-52.2, -43.0), (-39.5, -30.0)): drape(28.3, z0_, z1_, y + 4.6, yt, '+x', 'velvet')
    # lounges de frente para o palco
    for cz, c in ((-50.5, 'mag'), (-43.5, 'cyan'), (-36.5, 'mag')): pod(32.2, cz, c, y, '-x', 3.4)
    chandelier(32.2, -43.5, y + 5.6, 1.7, 'cyan', yt)
    pendant(32.2, -50.5, yt, y + 4.4, 'mag'); pendant(32.2, -36.5, yt, y + 4.4, 'mag')
    hightable(31.2, -30.4, 'mag', y, 1.08, 3); hightable(35.8, -30.4, 'cyan', y, 1.08, 3)
    # centro: fogueira, anel de luz no piso e palmeiras
    ring(39.6, -41.2, y + .045, 2.7, 'neon_mag', 32, .05); ring(39.6, -41.2, y + .045, 2.0, 'neon_cyan', 28, .035)
    fire_bowl(38.4, -45.4, y, 'mag'); fire_bowl(38.4, -37.0, y, 'cyan')
    for (x, z) in ((28.6, -53.2), (43.0, -31.2), (28.6, -31.4)): palm(x, z, y, 3.2)
    for z in (-47.5, -41.2, -34.9): shrub(41.6, z, y, .4)
    # bar privativo (champagne) na parede norte
    backbar(37.0, 48.0, GZ0 + .35, '+z', y, 'mag', 3)
    pic('sign_champ', 42.5, y + 5.7, GZ0 + .12, 6.0, 3.0, '+z', th=.1)
    bar_counter(37.5, 48.0, GZ0 + 2.4, GZ0 + 3.6, y, 'mag', 'x')
    for xx in np.arange(38.4, 47.8, 1.45): stool(xx, GZ0 + 4.5, y, .72, 'mag')
    for xx in (39.0, 46.5): pendant(xx, GZ0 + 3.0, yt, y + 3.2, 'cyan')
    # cabines privativas na parede leste
    for cz in (-45.5, -39.0, -32.5): booth(46.6, cz, y, 'mag' if cz != -39.0 else 'cyan')
    # arco dourado de entrada, no topo da escada
    for x in (46.55, 49.85): cylv(x, -28.4, y, y + 3.8, .14, 'gold', 10, s=1); cylv(x, -28.4, y, y + .3, .22, 'rfascia', 10, s=1)
    fl(46.35, 50.05, y + 3.8, y + 4.1, -28.7, -28.1, 'gold', 'gold', s=1)
    N(46.5, 49.9, y + 3.76, y + 3.8, -28.62, -28.58, 'mag'); N(46.5, 49.9, y + 3.76, y + 3.8, -28.22, -28.18, 'mag')
    pic('sign_camarote', 48.2, y + 5.05, -28.4, 3.4, 1.7, '+z', th=.12)
    for k in range(3): light(34 + k * 7, y + 4.5, -48 + k * 9, MG if k % 2 == 0 else CY, 1.0, 12)


def under_east():
    """embaixo do camarote: bar com parede de garrafas, bistrôs, lounges e colunas que seguram a laje"""
    floor_x0, floor_x1 = 27.0, 50.0
    fl(floor_x0 + .3, floor_x1 - .3, DK, DK + .03, GZ0 + .2, GZ1 - .3, 'carpet', s=3, sub=8)
    for z in (-51.5, -43.5, -35.5, -29.6):
        col_round(28.4, z, DK, CLs, .5, 'cyan'); col_round(39.0, z, DK, CLs, .5, 'mag')
    backbar(31.0, 46.0, GZ0 + .1, '+z', DK, 'cyan', 3)
    pic('sign_bar', 38.5, DK + 6.8, GZ0 + .12, 7.0, 3.5, '+z', th=.1)
    bar_counter(31.5, 46.0, GZ0 + 2.2, GZ0 + 3.4, DK, 'cyan', 'x')
    for xx in np.arange(32.2, 45.8, 1.4): stool(xx, GZ0 + 4.3, DK, .72, 'cyan')
    for (x, z, c) in ((32.5, -46.5, 'mag'), (36.0, -42.5, 'cyan'), (32.5, -40.5, 'cyan'), (36.0, -36.5, 'mag'), (32.5, -34.5, 'mag')): bistro(x, z, c, DK)
    pod(45.0, -40.0, 'cyan', DK, '-x', 3.4); pod(45.0, -33.0, 'mag', DK, '-x', 3.4)
    for (x, z) in ((49.0, -53.0), (28.2, -54.0), (28.2, -28.5), (49.0, -28.2)): palm(x, z, DK, 3.0)
    for xx in (33.0, 40.0): pendant(xx, GZ0 + 3.0, CLs, CLs - 3.6, 'cyan')
    art('graffiti', 49.75, DK + 3.2, -44.0, 3.4, 2.2, '-x'); art('graffiti2', 49.75, DK + 3.2, -36.0, 3.4, 2.2, '-x')
    chandelier(35.0, -42.0, CLs - 1.8, 1.9, 'mag', CLs)
    for (x, z, c) in ((34, -50, CY), (34, -38, MG), (45, -42, CY)): light(x, DK + 5.2, z, c, 1.0, 12)


def vip_stairs():
    for s in (-1, 1):
        S5.flight('z', -6.0, -1, 29, .75, 11.0 / 29, DK, s * 48.2, 3.0, (True, True))
        palm(s * 44.0, -7.5, DK, 2.8); palm(s * 44.0, -25.0, DK, 2.8)


def stairs_arch_e():
    for x in (46.55, 49.85): cylv(x, -4.4, DK, DK + 3.4, .14, 'gold', 10, s=1); cylv(x, -4.4, DK, DK + .3, .22, 'rfascia', 10, s=1)
    fl(46.35, 50.05, DK + 3.4, DK + 3.7, -4.7, -4.1, 'gold', 'gold', s=1)
    N(46.5, 49.9, DK + 3.36, DK + 3.4, -4.66, -4.62, 'mag')
    pic('sign_vip', 48.2, DK + 4.5, -4.4, 3.0, 1.5, '-z', th=.12)


# ---------- banheiros atrás do palco ----------
def wc_shell():
    t = .4
    for s in (-1, 1):
        o = 'rfascia'
        a, b = sorted((s * 22.0, s * (22.0 - t)))
        box(a, b, DK, HC, ZH0, -40.0, 'tile', top='rmetal', s=3, ft={('+x' if s > 0 else '-x'): o})
        pa, pb = sorted((s * 7.0, s * (7.0 + t)))
        ft = {('-x' if s > 0 else '+x'): o}
        box(pa, pb, DK, HC, ZH0, -47.6, 'tile', top='rmetal', s=3, ft=ft)
        box(pa, pb, DK, HC, -44.4, -40.0, 'tile', top='rmetal', s=3, ft=ft)
        box(pa, pb, DK + 3.2, HC, -47.6, -44.4, 'tile', top='rmetal', s=3, ft=ft)
        fa, fb = sorted((s * (7.0 + t), s * 22.0))
        box(fa, fb, DK, HC, -40.4, -40.0, 'tile', top='rmetal', s=3, ft={'+z': o})
    box(-22.0, 22.0, HC, HC + .3, ZH0, -40.0, 'rmetal', top='rmetal', s=4, sol=False)
    # portal central (fachada da entrada dos banheiros, de frente para o fundo do palco)
    box(-7.0, 7.0, DK + 4.1, HC, -40.5, -40.0, 'rfascia', top='rmetal', s=3, sol=False)
    N(-7.4, 7.4, DK + 4.05, DK + 4.12, -40.55, -40.5, 'mag'); N(-7.4, 7.4, DK + 5.3, DK + 5.37, -40.55, -40.5, 'cyan')
    for x in (-7.5, 7.5): N(x - .05, x + .05, DK, DK + 5.3, -40.55, -40.5, 'cyan' if x < 0 else 'mag')
    for x in (-3.8, 3.8): tube(x, -40.2, HC, HC + .6, .06, 'rpipe', 8)
    pic('sign_wc', 0.0, HC + 2.4, -40.2, 8.0, 4.0, '+z', th=.25)
    N(-4.0, 4.0, HC + .4, HC + .46, -40.35, -40.05, 'mag'); N(-4.0, 4.0, HC + 4.5, HC + 4.56, -40.35, -40.05, 'cyan')
    light(0, HC + 3.5, -38.5, MG, 1.4, 12)
    # fachada dos blocos laterais: espelhos com moldura, arandelas e frisos
    for s in (-1, 1):
        for xx in (s * 11.0, s * 18.0):
            fl(xx - 1.6, xx + 1.6, DK + .6, DK + 3.2, -40.55, -40.4, 'gold', 'gold', s=1)
            pic('wall_cyan', xx, DK + 1.9, -40.58, 2.8, 2.2, '+z', th=.06)
            sconce(xx - 2.1, DK + 1.7, -40.4, '+z', 'mag' if s > 0 else 'cyan'); sconce(xx + 2.1, DK + 1.7, -40.4, '+z', 'mag' if s > 0 else 'cyan')
        N(s * 8.0 - .04 if s > 0 else s * 22.0, s * 22.0 if s > 0 else s * 8.0 + .04, DK + 3.6, DK + 3.68, -40.55, -40.5, 'mag' if s > 0 else 'cyan')
        N(s * 8.0 if s > 0 else s * 22.0, s * 22.0 if s > 0 else s * 8.0, DK + .15, DK + .22, -40.55, -40.5, 'cyan' if s > 0 else 'mag')
    # corredor atrás do palco: piso de mármore, faixas e luminárias
    for z, c in ((-38.0, 'cyan'), (-36.5, 'mag')): N(-21.0, 21.0, DK + .04, DK + .08, z - .04, z + .04, c)
    pic('sign_backstage', 0.0, DK + 2.2, -34.56, 5.0, 2.5, '-z', th=.1)
    for x in (-18.0, -9.0, 9.0, 18.0): light(x, DK + 6.0, -37.5, CY if x < 0 else MG, 1.0, 11)
    for x in (-15.0, 15.0): palm(x, -37.6, DK, 2.8)


def wc_room_e():
    """sala masculina (leste); a feminina é a cópia espelhada com cores trocadas"""
    x0, x1, z0, z1 = 7.4, 21.6, -55.94, -40.4
    S10.floor(x0, x1, z0, z1, 'tile', h=.04, s=3)
    for k in range(5): N(x0 + 1.0 + k * 3.0, x0 + 1.07 + k * 3.0, HC - .08, HC, z0 + .6, z1 - .6, 'cyan')
    N(x0 + .6, x1 - .6, DK + .04, DK + .08, -48.1, -48.0, 'cyan')
    S10.floor(x0, x1, z0, z1, 'tile', h=.04, s=3) if False else None
    for i in range(6):
        xa = 8.2 + i * 1.3
        S10.stall(xa, xa + 1.3, z0 + 1.9, z0, 'cyan')
    N(8.0, 16.2, DK + 3.3, DK + 3.37, z0 + .02, z0 + .08, 'cyan')
    pic('wall_cyan', 18.6, DK + 2.2, z0 + .04, 3.0, 1.6, '-z', th=.06) if False else None
    S10.sinks(9.0, 9.0 + 5 * 1.7, z1, -1, 5)
    for k, (px, pz) in enumerate(((19.0, -49.5), (19.0, -46.0), (19.0, -42.8))):
        cylv(px, pz, DK, DK + .42, .38, 'rfascia', 12, s=1.5); cylv(px, pz, DK + .42, DK + .48, .32, 'velvet_c', 12, s=1)
    palm(9.0, -52.3, DK, 2.6) if False else shrub(20.8, -43.8, DK, .4)
    pendant(14.5, -46.0, HC, HC - 1.6, 'cyan')
    light(14.5, DK + 4.6, -46, CY, 1.0, 11); light(14.5, DK + 4.6, -52, CY, .9, 9)
    # moldura da porta (lado do hall) e placa
    for zz in (-47.7, -44.3): N(6.9, 7.0, DK, DK + 3.22, zz - .05, zz + .05, 'cyan')
    N(6.9, 7.0, DK + 3.14, DK + 3.22, -47.7, -44.3, 'cyan')
    pic('sign_wm', 6.9, DK + 4.3, -46.0, 2.6, 1.3, '-x', th=.1)
    light(6.0, DK + 3.4, -46.0, CY, 1.1, 9)


def wc_male_extra():
    for i in range(5):                                                              # mictórios na parede leste
        z = -53.6 + i * 1.3
        box(21.1, 21.6, DK + .5, DK + 1.2, z + .28, z + .72, 'rmetal', s=1, sol=False)
        box(21.2, 21.6, DK + .55, DK + 1.15, z + .32, z + .68, 'rpipe', s=1, sol=False)
        if i < 4: box(20.9, 21.6, DK + .4, DK + 1.6, z + .96, z + 1.0, 'rfascia', sol=False, s=1)
    N(21.4, 21.5, DK + 1.9, DK + 1.97, -54.0, -48.0, 'mag')


def wc_female_extra():
    # penteadeira com espelhos e puffs, só na sala feminina
    box(-15.6, -9.6, DK, DK + .85, -44.4, -43.8, 'rfascia', top='rstage', s=2)
    for xx in (-14.4, -12.6, -10.8):
        pic('wall_cyan', xx, DK + 1.9, -44.1, 1.3, 1.3, '+z', th=.06) if False else None
    for xx in (-15.0, -12.6, -10.2):
        fl(xx - .22, xx + .22, DK + .45, DK + .55, -43.2, -42.6, 'velvet', s=1); cylv(xx, -42.9, DK, DK + .45, .05, 'gold', 6, s=1)
    N(-15.6, -9.6, DK + .85, DK + .88, -44.4, -43.8, 'cyan')


def wc_hall():
    fl(-2.2, 2.2, DK, DK + .035, ZH0 + .3, -40.0, 'carpet', s=3, sub=8)
    for x in (-2.2, 2.1): fl(x, x + .1, DK + .035, DK + .045, ZH0 + .3, -40.0, 'gold', s=1)
    # fonte central: bacia, anéis de luz, palmeira
    cylv(0, -49.5, DK, DK + .55, 1.5, 'rstage', 20, s=2); cylv(0, -49.5, DK + .5, DK + .6, 1.6, 'gold', 20, s=1)
    cylv(0, -49.5, DK + .55, DK + .58, 1.3, 'caustic', 20, s=2)
    ring(0, -49.5, DK + .62, 1.2, 'neon_cyan', 24, .03); ring(0, -49.5, DK + .05, 2.3, 'neon_mag', 32, .04)
    solid(-1.6, 1.6, DK, DK + .6, -51.1, -47.9)
    for k in range(5):
        a = k * 1.256; beam((0, DK + .6, -49.5), (1.1 * math.cos(a), DK + 2.2 + .15 * (k % 2), -49.5 + 1.1 * math.sin(a)), .05, 'neon_cyan' if k % 2 else 'neon_mag')
    sofa2(-5.6, -2.0, -55.5, -54.3, 'mag', 'n', DK); sofa2(2.0, 5.6, -55.5, -54.3, 'cyan', 'n', DK)
    for x in (-5.8, 5.8): shrub(x, -52.2, DK, .45)
    for x in (-6.2, 6.2): palm(x, -42.2, DK, 3.0)
    art('graffiti', 0.0, DK + 3.2, ZH0 + .1, 5.2, 2.4, '+z')
    chandelier(0.0, -46.0, HC - .6, 1.6, 'mag', HC)
    light(0, DK + 4.4, -52, CY, 1.2, 12); light(0, DK + 4.4, -43, MG, 1.2, 12)


# ---------- bares e lounges embaixo do mezanino ----------
def bar_south():
    """bar grande embaixo da ala leste do mezanino"""
    S10.floor(26.0, XH1, 19.0, ZH1, 'carpet', h=.05, s=5)
    for z in (22.0, 30.0, 38.0): col_round(26.8, z, DK, CLs, .5, 'cyan') if False else None
    bar_counter(40.5, 43.0, 22.0, 40.0, DK, 'mag', 'z') if False else None
    bar_counter(41.0, 43.0, 22.5, 39.5, DK, 'mag', 'z')
    backbar_x(22.5, 39.5, XH1 - .15, DK, 'cyan')
    pic('sign_bar', XH1 - .12, DK + 6.8, 31.0, 7.0, 3.5, '-x', th=.1)
    for z in np.arange(23.2, 39.0, 1.4): stool(40.1, z, DK, .72, 'mag')
    for (x, z, c) in ((30.5, 26.0, 'cyan'), (30.5, 33.0, 'mag'), (34.5, 22.0, 'mag')): bistro(x, z, c, DK)
    for (x, z, c) in ((34.8, 30.0, 'mag'), (34.8, 38.0, 'cyan'), (30.5, 40.0, 'mag')): hightable(x, z, c, DK, 1.08, 3)
    for z in (24.0, 30.0, 36.0): pendant(41.9, z, CLs, CLs - 3.4, 'mag')
    for z in (21.0, 41.0): palm(45.5, z, DK, 3.0)
    sofa2(45.2, 47.6, 20.2, 21.6, 'cyan', 'n', DK)
    art('graffiti2', XH1 - .1, DK + 3.2, 21.0, 3.0, 2.0, '-x') if False else None
    light(41.5, DK + 3.8, 26, MG, 1.3, 13); light(41.5, DK + 3.8, 34, CY, 1.2, 13); light(32, DK + 5, 30, PU, 1.0, 12)


def backbar_x(z0, z1, x, y, col):
    """parede de garrafas na parede leste (olhando -x)"""
    fl(x - .45, x, y, y + 4.2, z0, z1, 'rfascia', s=2)
    for k in range(3):
        yy = y + 1.3 + k * .8
        fl(x - .38, x - .04, yy, yy + .05, z0 + .1, z1 - .1, 'rstage', s=1)
        N(x - .42, x - .38, yy - .03, yy, z0 + .1, z1 - .1, col)
        n = int((z1 - z0 - .4) / .17)
        for i in range(n):
            zz = z0 + .2 + (i + .5) * (z1 - z0 - .4) / n
            fl(x - .17, x - .06, yy + .05, yy + .29 + .05 * (i % 3), zz - .04, zz + .04, ('neon_cyan', 'gold', 'neon_mag', 'pool_tile', 'gold')[(i * 3 + k) % 5], s=1)
    pic('wall_cyan', x - .46, y + 3.7, (z0 + z1) / 2, z1 - z0 - .4, .8, '-x', th=.06)
    fl(x - .5, x, y + 4.0, y + 4.2, z0, z1, 'gold', s=1)


def lounge_w():
    S10.floor(-XH1, -26.0, 19.0, ZH1, 'carpet', h=.05, s=5)
    pic('sign_lounge', XH0 + .12, DK + 6.8, 31.0, 6.0, 3.0, '+x', th=.1)
    N(XH0, XH0 + .08, DK + 8.6, DK + 8.68, 19.5, 41.5, 'mag')
    for k, (cx, cz) in enumerate(((-44.0, 26.5), (-44.0, 35.5), (-34.0, 25.0), (-34.0, 37.0))):
        pod(cx, cz, ('cyan', 'mag')[k % 2], DK, '-x' if cx < -40 else '+x', 3.2)
        pendant(cx, cz, CLs, CLs - 3.2, ('cyan', 'mag')[k % 2])
    for z in (21.0, 41.0): palm(-47.5, z, DK, 3.0)
    for (x, z) in ((-28.5, 22.0), (-28.5, 40.0)): shrub(x, z, DK, .5)
    fire_bowl(-39.0, 31.0, DK, 'mag')
    chandelier(-38.0, 31.0, CLs - 1.6, 1.8, 'cyan', CLs)
    art('graffiti', XH0 + .1, DK + 3.2, 24.0, 3.2, 2.2, '+x'); art('graffiti2', XH0 + .1, DK + 3.2, 38.0, 3.2, 2.2, '+x')
    for (x, z, c) in ((-44, 26, CY), (-44, 36, MG), (-34, 31, CY)): light(x, DK + 4.6, z, c, 1.0, 11)


def foyer_extra():
    for (x, z, c) in ((-6.6, 21.5, 'cyan'), (6.6, 21.5, 'mag')): palm(x, z, DK, 3.2)
    for x in (-12.0, 12.0): sofa2(x - 2.0, x + 2.0, 39.6, 41.0, 'mag' if x > 0 else 'cyan', 's', DK) if False else None
    for s in (-1, 1):
        sofa2(s * 21.5 - 1.0, s * 21.5 + 1.0, 21.0, 23.4, 'mag' if s > 0 else 'cyan', 'n', DK, pill=False) if False else None
        for z in (22.0, 38.0): sconce(s * 25.9 - (0 if s > 0 else 0), DK + 3.0, z, '-x' if s > 0 else '+x', 'mag') if False else None
        art('graffiti', s * 25.8, DK + 3.4, 31.0, 4.0, 2.4, '-x' if s > 0 else '+x') if False else None


def build():
    for k in list(gen.BAT): del gen.BAT[k]
    gen.GLOW.clear(); gen.BLK.clear(); gen.LIGHTS.clear(); gen.NEONLIGHT_BUDGET[0] = 0
    S5.base()
    box(-64, -30, 0, DK, -46, 62, 'rmetal', top='rdeck', s=4)
    box(-30, 84, 0, DK, 34, 62, 'rmetal', top='rdeck', s=4)
    box(-64, 84, 0, DK, -64, -46, 'rmetal', top='rdeck', s=4)
    S10.floor(XH0, XH1, ZH0, ZH1, 'marble', h=.03, s=6)
    S10.dance2(); S5.stage_body(); S5.stairs_side(-1); S5.stairs_side(1); S5.side_rails(); S5.rig()
    shell2(); mezz2(); pool2(); mezz_props()
    vip_stairs(); mirror_copy(stairs_arch_e)
    mirror_copy(vip_east); mirror_copy(under_east)
    wc_shell(); mirror_copy(wc_room_e); wc_male_extra(); wc_female_extra(); wc_hall()
    bar_south(); lounge_w()
    S10.foyer(); foyer_extra(); S10.facade(); S10.props_out()
    S10.ball(0.0, DK + 19.0, -2.0)
    light(0, 40, 0, (.5, .5, .8), .2, 90)
    S5.GLOW['rstage'] = .6; S5.GLOW['rfascia'] = .6
    # menos brilho: todas as luzes um pouco mais fracas
    gen.LIGHTS[:] = [(l[0], l[1], l[2], l[3], l[4] * .75, l[5]) for l in gen.LIGHTS]
