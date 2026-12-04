# v24: CLUBE com camarotes VIP em cima, banheiros atrás do palco, piscina com vidro na frente,
#      pilares só onde seguram algo, menos brilho e ambientes bem mais decorados.
import math
import numpy as np
import scene10 as S10
from f11 import *
import scene5 as S5
import scene6 as S6
import gen

ZH0 = -56.0                       # o clube cresceu 14 m para o norte (área dos banheiros atrás do palco)
S10.ZH0 = ZH0
XH0, XH1, ZH1 = S10.XH0, S10.XH1, S10.ZH1
RT = S10.RT; UYc = S10.UYc; CLs = S10.CLs; YB = S10.YB
PX0, PX1, PZ0, PZ1 = S10.PX0, S10.PX1, S10.PZ0, S10.PZ1
HC = DK + 5.4

SWAP = {'neon_cyan': 'neon_mag', 'neon_mag': 'neon_cyan', 'velvet': 'velvet_c', 'velvet_c': 'velvet',
        'sign_camarote': 'sign_sky', 'sign_champ': 'sign_bar', 'sign_vip': 'sign_lounge', 'sign_bar': 'sign_lounge',
        'sign_wm': 'sign_wf', 'sign_wf': 'sign_wm', '+pool_c': '+pool_m', '+pool_m': '+pool_c'}


def mirror_copy(fn, *a):
    """roda fn (lado leste) e copia o resultado espelhado para o lado oeste, trocando as cores (ciano <-> magenta)"""
    snap = {k: (len(v[0]), len(v[1])) for k, v in gen.BAT.items()}
    nb, nl = len(gen.BLK), len(gen.LIGHTS)
    fn(*a)
    for k in list(gen.BAT.keys()):
        verts, idx = gen.BAT[k]; v0, i0 = snap.get(k, (0, 0))
        if len(verts) <= v0: continue
        nk = SWAP.get(k, k); tv, ti = gen.B(nk); base = len(tv)
        for p in verts[v0:]:
            q = list(p); q[0] = -q[0]; q[3] = -q[3]
            if k.startswith('sign') or k.startswith('wall_cyan'): q[6] = 1 - q[6]
            if len(q) > 8: q[8] = -q[8]
            tv.append(q)
        tri = idx[i0:]
        for t in range(0, len(tri), 3): ti += [tri[t] - v0 + base, tri[t + 2] - v0 + base, tri[t + 1] - v0 + base]
    for b in list(gen.BLK[nb:]):
        c = dict(b); c['x'] = -c['x']; gen.BLK.append(c)
    for l in list(gen.LIGHTS[nl:]):
        col = l[3]; col = MG if col == CY else CY if col == MG else col
        gen.LIGHTS.append((-l[0], l[1], l[2], col, l[4], l[5]))


def gl_rail(xa, za, xb, zb, y, solid_=True, col='cyan'):
    """balaústre de vidro: postes, corrimão dourado, painel de vidro e filete de luz"""
    L = math.hypot(xb - xa, zb - za); n = max(1, int(round(L / 2.4)))
    for i in range(n + 1):
        f = i / n; px = xa + (xb - xa) * f; pz = za + (zb - za) * f
        fl(px - .045, px + .045, y, y + 1.12, pz - .045, pz + .045, 'gold', s=1)
    beam((xa, y + 1.12, za), (xb, y + 1.12, zb), .04, 'gold')
    beam((xa, y + .12, za), (xb, y + .12, zb), .03, 'rmetal')
    beam((xa, y + 1.0, za), (xb, y + 1.0, zb), .012, 'neon_' + col)
    ax = (0, 1) if abs(xb - xa) >= abs(zb - za) else (2, 1)
    nrm = (0, 0, 1) if ax == (0, 1) else (1, 0, 0)
    gen.quad('+vidro', (xa, y + .16, za), (xb - xa, 0, zb - za), (0, .84, 0), nrm, su=2.5, sv=1.0, ax=ax, sub=4)
    if solid_: solid(min(xa, xb) - .07, max(xa, xb) + .07, y, y + 1.3, min(za, zb) - .07, max(za, zb) + .07)


# ---------- casca (menos neon, sem pilastras soltas) ----------
def shell2():
    W = .6
    box(XH0 - W, XH0, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH1, XH1 + W, DK, RT, ZH0 - W, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0, XH1, DK, RT, ZH0 - W, ZH0, 'rfascia', top='rmetal', s=5)
    D = S10.DOORW
    box(XH0, -D, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(D, XH1, DK, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(-D, D, DK + 8.0, RT, ZH1, ZH1 + W, 'rfascia', top='rmetal', s=5)
    box(XH0 - W, XH1 + W, RT, RT + .8, ZH0 - W, ZH1 + W, 'rmetal', top='rmetal', s=6)
    for k, yy in enumerate((3.2, 15.5, 27.5)):
        c = ('cyan', 'mag')[k % 2]
        N(XH0, XH0 + .06, DK + yy, DK + yy + .1, ZH0, ZH1, c); N(XH1 - .06, XH1, DK + yy, DK + yy + .1, ZH0, ZH1, c)
        N(XH0, XH1, DK + yy, DK + yy + .1, ZH0, ZH0 + .06, c)
        N(XH0, -D, DK + yy, DK + yy + .1, ZH1 - .06, ZH1, c); N(D, XH1, DK + yy, DK + yy + .1, ZH1 - .06, ZH1, c)
    for i, zz in enumerate(range(-50, 42, 12)):
        for (a, b) in ((XH0, XH0 + .06), (XH1 - .06, XH1)): N(a, b, DK + 17.0, RT - 1.0, zz - .05, zz + .05, ('cyan', 'mag')[i % 2])
    for i, xx in enumerate(range(-44, 45, 11)):
        if abs(xx) < D + 1: continue
        N(xx - .05, xx + .05, DK + 17.0, RT - 1.0, ZH1 - .06, ZH1, ('cyan', 'mag')[i % 2])
    # painéis de parede (acabamento) acima das galerias, para a parede não ficar lisa
    for s in (-1, 1):
        for zz in range(-52, 40, 12):
            a, b = sorted((s * (XH1 - .5), s * XH1))
            fl(a, b, DK + 11.5, DK + 16.5, zz - 4.0, zz + 4.0, 'rmetal', 'rmetal', s=3)
            N(min(a, b) if s < 0 else max(a, b) - .02, (min(a, b) + .02) if s < 0 else max(a, b), DK + 11.6, DK + 11.7, zz - 4.0, zz + 4.0, 'cyan' if (zz // 12) % 2 else 'mag')
    for zz in range(-48, 42, 16): N(XH0 + 1, XH1 - 1, RT - .06, RT, zz - .05, zz + .05, 'cyan')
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


# ---------- piscina de vidro: frente transparente (borda infinita), fundo transparente, laterais e fundo de parede ----------
def pool2():
    e = .5
    solid(PX0, PX1, YB - .3, YB, PZ0, PZ1)                                       # fundo de vidro (colisão)
    # paredes laterais e de trás: de alvenaria, com azulejo por dentro
    box(PX0 - e, PX0, YB - .3, UYc + .05, PZ0 - e, PZ1 + e, 'rfascia', top='rstage', s=2, sol=False, ft={'+x': 'pool_tile'}, sub=3)
    box(PX1, PX1 + e, YB - .3, UYc + .05, PZ0 - e, PZ1 + e, 'rfascia', top='rstage', s=2, sol=False, ft={'-x': 'pool_tile'}, sub=3)
    box(PX0, PX1, YB - .3, UYc + .05, PZ1, PZ1 + e, 'rfascia', top='rstage', s=2, sol=False, ft={'-z': 'pool_tile'}, sub=3)
    # fachadas externas com frisos
    for k in range(3):
        c = ('cyan', 'mag', 'cyan')[k]; yy = YB + .2 + k * 1.0
        N(PX0 - e - .03, PX0 - e, yy, yy + .07, PZ0 - e, PZ1 + e, c); N(PX1 + e, PX1 + e + .03, yy, yy + .07, PZ0 - e, PZ1 + e, c)
        N(PX0 - e, PX1 + e, yy, yy + .07, PZ1 + e, PZ1 + e + .03, c)
    # iluminação submersa nas paredes (por dentro)
    N(PX0 + .01, PX0 + .08, YB + .45, YB + .55, PZ0, PZ1, 'cyan'); N(PX1 - .08, PX1 - .01, YB + .45, YB + .55, PZ0, PZ1, 'cyan')
    N(PX0, PX1, YB + .45, YB + .55, PZ1 - .08, PZ1 - .01, 'cyan')
    # moldura inferior (aro de aço + LED) vista da pista
    for (a, b, c, d) in ((PX0 - e, PX1 + e, PZ0 - e, PZ0 + .08), (PX0 - e, PX1 + e, PZ1 - .08, PZ1 + e), (PX0 - e, PX0 + .08, PZ0 - e, PZ1 + e), (PX1 - .08, PX1 + e, PZ0 - e, PZ1 + e)):
        box(a, b, YB - .36, YB - .3, c, d, 'gold', top='gold', s=1, sol=False)
    N(PX0 - e, PX1 + e, YB - .4, YB - .36, PZ0 - e, PZ0 - e + .1, 'cyan'); N(PX0 - e, PX0 - e + .1, YB - .4, YB - .36, PZ0 - e, PZ1 + e, 'mag'); N(PX1 + e - .1, PX1 + e, YB - .4, YB - .36, PZ0 - e, PZ1 + e, 'mag')
    # ---- FRENTE: vidro transparente do fundo até a borda, com pilaretes de aço e friso de luz no topo ----
    zf = PZ0 - .08
    solid(PX0 - e, PX1 + e, YB - .3, UYc + 1.0, PZ0 - e, PZ0 - .02)
    gen.quad('+vidro', (PX0 - e, YB - .3, zf), (PX1 - PX0 + 2 * e, 0, 0), (0, UYc + 1.0 - YB + .3, 0), (0, 0, -1), su=3.0, sv=3.0, ax=(0, 1), sub=3)
    gen.quad('+vidro', (PX0 - e, YB - .3, zf + .06), (PX1 - PX0 + 2 * e, 0, 0), (0, UYc + 1.0 - YB + .3, 0), (0, 0, 1), su=2.2, sv=2.6, ax=(0, 1), sub=3)
    for xx in np.linspace(PX0 - e, PX1 + e, 7):
        fl(xx - .09, xx + .09, YB - .3, UYc + 1.06, zf - .1, zf + .12, 'rmetal', 'gold', s=1)
    fl(PX0 - e, PX1 + e, UYc + .98, UYc + 1.1, zf - .12, zf + .14, 'gold', 'gold', s=1)
    N(PX0 - e, PX1 + e, UYc + 1.1, UYc + 1.14, zf - .06, zf + .08, 'cyan')
    fl(PX0 - e, PX1 + e, YB - .3, YB - .1, zf - .1, zf + .12, 'gold', 'gold', s=1)
    # massa d'água vista pelo vidro: face com cáusticas (soma luz) logo atrás do vidro
    gen.quad('+caustic', (PX0, YB + .02, PZ0 + .02), (PX1 - PX0, 0, 0), (0, UYc - .2 - YB - .02, 0), (0, 0, 1), su=5.0, sv=3.0, ax=(0, 1), sub=3)
    # escadinhas de mão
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


# ---------- mezanino: lajes, escadas, balaústres de vidro, colunas SÓ sob a laje ----------
def mezz2():
    for (a, b, c, d) in ((-24.0, 24.0, 22.0, 42.0), (24.0, 50.0, 19.0, 42.0), (-50.0, -24.0, 19.0, 42.0), (15.0, 24.0, 6.0, 22.0), (-24.0, -15.0, 6.0, 22.0)):
        box(a, b, CLs, UYc, c, d, 'rmetal', top='rdeck', s=5)
        box(a, b, UYc, UYc + .03, c, d, 'carpet', top='carpet', s=5, sol=False, sub=8)
    for s in (-1, 1):
        S5.flight('z', -2.75, 1, 29, .75, 11.0 / 29, DK, s * 48.2, 3.0, (True, True))        # sobe ao mezanino (sul)
        gl_rail(s * 24.0, 19.0, s * 46.2, 19.0, UYc)
        gl_rail(s * 24.0, 6.0, s * 24.0, 19.0, UYc)
        gl_rail(s * 15.0, 6.0, s * 24.0, 6.0, UYc)
    # colunas: só embaixo da laje, alinhadas na borda (não ficam no caminho da pista nem no corredor)
    for s in (-1, 1):
        for xx in (26.5, 33.0, 39.5): col_round(s * xx, 19.6, DK, CLs, .5, ('cyan', 'mag')[int(xx * 2) % 2])
        for zz in (8.0, 15.0): col_round(s * 23.4, zz, DK, CLs, .45, 'cyan')
    N(-24, 24, CLs + .1, CLs + .22, ZH1 - .07, ZH1, 'cyan')
    for s in (-1, 1):
        a, b = sorted((s * 24.0, s * 50.0)); N(a, b, CLs + .1, CLs + .22, 18.93, 19.0, 'mag')
        a, b = sorted((s * 15.0, s * 24.0)); N(a, b, CLs + .1, CLs + .22, 5.93, 6.0, 'cyan')


def lounger2(x, z, col):
    y = UYc
    fl(x - .4, x + .4, y + .12, y + .3, z - .95, z + .95, 'rmetal', 'rmetal', s=2)
    fl(x - .38, x + .38, y + .3, y + .42, z - .93, z + .45, 'velvet' if col == 'mag' else 'velvet_c', s=1)
    sq_beam((x, y + .42, z + .3), (x, y + .95, z + .93), .17, 'velvet' if col == 'mag' else 'velvet_c')
    for dx in (-.34, .34):
        for dz in (-.88, .88): fl(x + dx - .03, x + dx + .03, y, y + .13, z + dz - .03, z + dz + .03, 'gold', s=1)
    N(x - .38, x + .38, y + .08, y + .12, z - .97, z - .93, col)
    fl(x - .3, x + .3, y + .42, y + .45, z - .9, z - .5, 'gold', s=1)               # toalha


def cabana2(cx, cz, col, face):
    y = UYc
    for dx in (-2.4, 2.4):
        for dz in (-2.0, 2.0): fl(cx + dx - .06, cx + dx + .06, y, y + 3.4, cz + dz - .06, cz + dz + .06, 'gold', s=1)
    fl(cx - 2.6, cx + 2.6, y + 3.4, y + 3.52, cz - 2.2, cz + 2.2, 'rfascia', 'gold', s=2)
    N(cx - 2.5, cx + 2.5, y + 3.38, y + 3.42, cz - 2.1, cz - 2.06, col); N(cx - 2.5, cx + 2.5, y + 3.38, y + 3.42, cz + 2.06, cz + 2.1, col)
    N(cx - 2.5, cx - 2.46, y + 3.38, y + 3.42, cz - 2.1, cz + 2.1, col); N(cx + 2.46, cx + 2.5, y + 3.38, y + 3.42, cz - 2.1, cz + 2.1, col)
    vt = 'velvet' if col == 'mag' else 'velvet_c'
    for dx in (-2.4, 2.4):                                                          # cortinas nos cantos
        for dz in (-2.0, 2.0):
            fl(cx + dx - .02 - (.22 if dx > 0 else 0), cx + dx + .02 + (0 if dx > 0 else .22), y + .1, y + 3.4, cz + dz - .02, cz + dz + .02, vt, s=1)
    sofa2(cx - 2.3, cx + 2.3, cz - 2.0, cz - 1.1, col, 'n', y); sofa2(cx - 2.3, cx + 2.3, cz + 1.1, cz + 2.0, col, 's', y)
    if face > 0: sofa2(cx - 2.3, cx - 1.4, cz - 1.0, cz + 1.0, col, 'w', y, pill=False)
    else: sofa2(cx + 1.4, cx + 2.3, cz - 1.0, cz + 1.0, col, 'e', y, pill=False)
    coffee(cx - .55, cx + .55, cz - .4, cz + .4, col, y)
    rug(cx - 2.2, cx + 2.2, cz - 1.0, cz + 1.0, y)
    pendant(cx, cz, y + 3.4, y + 2.5, col)
    light(cx, y + 3.0, cz, CY if col == 'cyan' else MG, .9, 9)


def mezz_props():
    for s in (-1, 1):
        for i, zz in enumerate((8.0, 10.6, 13.2, 15.8, 18.4)):
            lounger2(s * 17.2, zz, ('cyan', 'mag')[i % 2]); lounger2(s * 20.2, zz, ('mag', 'cyan')[i % 2])
        palm(s * 15.9, 7.3, UYc, 3.0); palm(s * 15.9, 20.9, UYc, 3.0); palm(s * 22.9, 7.3, UYc, 2.6)
        for k, zz in enumerate((24.5, 33.5)):
            cabana2(s * 30.0, zz, ('cyan', 'mag')[(k + (s > 0)) % 2], -s); cabana2(s * 43.0, zz, ('cyan', 'mag')[(k + 1 + (s > 0)) % 2], -s)
        for (x, z) in ((s * 36.5, 21.0), (s * 36.5, 29.0), (s * 36.5, 38.0)): shrub(x, z, UYc)
        hightable(s * 36.5, 29.0, 'cyan', UYc, 1.0, 2, .5)
        fire_bowl(s * 36.5, 34.0, UYc, 'mag')
        for zz in (22.0, 26.0, 30.0, 34.0, 38.0): sconce(s * 49.9 if s > 0 else -49.9, UYc + 2.4, zz, '-x' if s > 0 else '+x', 'mag' if zz % 8 else 'cyan')
    # bar de cima (faixa sul): balcão, banquetas e parede de garrafas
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
