# v24: biblioteca de móveis e decoração (tudo detalhado, só o necessário tem colisão)
import math
import numpy as np
from scene10 import *
import scene5 as S5

SK = ('-y',)
FACE_BACK = {'+x': 'w', '-x': 'e', '+z': 'n', '-z': 's'}


def fl(x0, x1, y0, y1, z0, z1, tex, top=None, s=1.5, **k):
    """peça decorativa (sem colisão, sem face de baixo)"""
    box(x0, x1, y0, y1, z0, z1, tex, top=top or tex, s=s, sol=False, skip=SK, **k)


def dirf(x, z, tx, tz):
    dx, dz = tx - x, tz - z
    if abs(dx) > abs(dz): return '+x' if dx > 0 else '-x'
    return '+z' if dz > 0 else '-z'


def frame(x0, x1, z0, z1, back):
    """devolve B(l0,l1,y0,y1,d0,d1,tex), L (comprimento) e D (fundo); d medido a partir do encosto"""
    if back in ('n', 's'):
        sg = 1 if back == 'n' else -1; base = z0 if back == 'n' else z1; L = x1 - x0; D = z1 - z0
        def B(l0, l1, y0, y1, d0, d1, tex, top=None, s=1.0, **k):
            a, b = sorted((base + sg * d0, base + sg * d1)); fl(x0 + l0, x0 + l1, y0, y1, a, b, tex, top, s, **k)
    else:
        sg = 1 if back == 'w' else -1; base = x0 if back == 'w' else x1; L = z1 - z0; D = x1 - x0
        def B(l0, l1, y0, y1, d0, d1, tex, top=None, s=1.0, **k):
            a, b = sorted((base + sg * d0, base + sg * d1)); fl(a, b, y0, y1, z0 + l0, z0 + l1, tex, top, s, **k)
    return B, L, D


def vtex(col): return 'velvet' if col in ('mag', 'MG') else 'velvet_c'


def sofa2(x0, x1, z0, z1, col, back='n', y=DK, solid_=True, pill=True, arms=True, leg='gold'):
    B, L, D = frame(x0, x1, z0, z1, back); vt = vtex(col); nc = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    if solid_: solid(x0, x1, y, y + .5, z0, z1)
    B(.04, L - .04, y + .08, y + .2, .04, D - .04, 'rfascia', s=2)                  # base escura
    B(0, L, y + .2, y + .46, 0, D, 'rmetal', top='rmetal', s=2)                     # caixa do assento
    B(.1, L - .1, y + .04, y + .09, D - .01, D + .03, nc)                          # luz embaixo, na frente
    for (l, d) in ((.12, .12), (L - .12, .12), (.12, D - .12), (L - .12, D - .12)):  # pés dourados
        B(l - .04, l + .04, y, y + .1, d - .04, d + .04, leg, s=1)
    n = max(1, int(round(L / 1.05))); w = L / n
    ad = .22 if arms else 0
    for i in range(n):
        B(i * w + .03 + (ad if i == 0 else 0), (i + 1) * w - .03 - (ad if i == n - 1 else 0), y + .46, y + .64, .3, D, vt, s=1)   # almofadas do assento
        B(i * w + .05 + (ad if i == 0 else 0), (i + 1) * w - .05 - (ad if i == n - 1 else 0), y + .64, y + 1.05, .1, .38, vt, s=1)   # encosto
    B(0, L, y + .46, y + 1.12, 0, .12, 'rmetal', top='gold', s=2)                   # estrutura do encosto
    if arms:
        for l in (0, L - .22): B(l, l + .22, y + .46, y + .78, 0, D, vt, top='gold', s=1)
    if pill:
        for k in range(max(1, n)):
            l = k * w + (.35 if k % 2 == 0 else w - .65)
            B(l, l + .32, y + .64, y + .98, .36, .5, 'gold' if k % 2 else 'rstage', s=1)


def armchair(cx, cz, face, col, y=DK, r=.55):
    back = FACE_BACK[face]
    sofa2(cx - r, cx + r, cz - r, cz + r, col, back, y, pill=False)


def chair(x, z, tx, tz, y=DK, col='mag', h=.46):
    f = dirf(x, z, tx, tz); back = FACE_BACK[f]; B, L, D = frame(x - .25, x + .25, z - .25, z + .25, back)
    B(0, .5, y + h - .05, y + h + .04, 0, .5, vtex(col), top=vtex(col), s=1)
    for (l, d) in ((.04, .04), (.46, .04), (.04, .46), (.46, .46)): B(l - .018, l + .018, y, y + h - .05, d - .018, d + .018, 'gold', s=1)
    B(.02, .48, y + h + .04, y + h + .56, 0, .05, 'rmetal', top='gold', s=1)
    B(.08, .42, y + h + .1, y + h + .48, .05, .09, vtex(col), s=1)


def stool(x, z, y=DK, h=.7, col='mag'):
    cylv(x, z, y + .02, y + h, .028, 'gold', 6, s=1); cylv(x, z, y, y + .03, .2, 'rmetal', 10, s=1)
    cylv(x, z, y + h, y + h + .08, .22, vtex(col), 12, s=1); fl(x - .22, x + .22, y + h + .08, y + h + .085, z - .22, z + .22, vtex(col), s=1) if False else None
    ring(x, z, y + .28, .17, 'gold', 10, .012)


def bistro(x, z, col='mag', y=DK, n=4, r=.55, h=.74):
    cylv(x, z, y, y + .035, .34, 'rmetal', 14, s=1); cylv(x, z, y + .03, y + h, .07, 'gold', 8, s=1)
    cylv(x, z, y + h, y + h + .05, r, 'rmetal', 18, s=1); cylv(x, z, y + h + .05, y + h + .075, r - .04, 'rstage', 18, s=1)
    cylv(x, z, y + h - .02, y + h + .02, r + .01, 'neon_' + ('mag' if col == 'mag' else 'cyan'), 18, s=1)
    cylv(x + .15, z - .1, y + h + .075, y + h + .2, .05, 'gold', 8, s=1); cylv(x + .15, z - .1, y + h + .2, y + h + .23, .03, 'neon_' + ('cyan' if col == 'mag' else 'mag'), 6, s=1)   # velinha
    for dz in (.07, .07): pass
    fl(x - .32, x - .18, y + h + .075, y + h + .09, z + .08, z + .22, 'gold', s=1)
    solid(x - r, x + r, y, y + h + .08, z - r, z + r)
    for k, (dx, dz) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))[:n]):
        chair(x + dx * (r + .45), z + dz * (r + .45), x, z, y, col)


def hightable(x, z, col='cyan', y=DK, h=1.08, n=3, r=.5):
    cylv(x, z, y, y + .04, .32, 'rmetal', 14, s=1); cylv(x, z, y + .04, y + h, .06, 'gold', 8, s=1)
    cylv(x, z, y + h, y + h + .05, r, 'rmetal', 16, s=1); cylv(x, z, y + h + .05, y + h + .07, r - .04, 'rstage', 16, s=1)
    cylv(x, z, y + h - .02, y + h + .02, r + .01, 'neon_' + ('mag' if col == 'mag' else 'cyan'), 16, s=1)
    solid(x - r, x + r, y, y + h + .07, z - r, z + r)
    for a in range(n):
        ang = a * 2 * math.pi / n + .5; stool(x + (r + .5) * math.cos(ang), z + (r + .5) * math.sin(ang), y, .72, col)


def rug(x0, x1, z0, z1, y=DK, tex='carpet', trim='neon_path'):   # v62: friso do tapete vira LED (mesmo lote/anim do caminho: troca de cor no shader)
    fl(x0, x1, y, y + .035, z0, z1, tex, s=2.5, sub=8)
    e = .08
    for (a, b, c, d) in ((x0, x1, z0, z0 + e), (x0, x1, z1 - e, z1), (x0, x0 + e, z0 + e, z1 - e), (x1 - e, x1, z0 + e, z1 - e)):
        fl(a, b, y + .035, y + .042, c, d, trim, s=1)
    # v62: halo de luz em volta dos frisos, igual ao do caminho (ilumina um pouco o chão/carpet em volta)
    import gen as _g
    HW = .45; hy = y + .05   # v65: halo dos tapetes mais estreito (lounge escurecido; o do caminho segue .95 em scene14)
    _g.quad('+halo_path', (x0, hy, z0 + e / 2 - HW / 2), (x1 - x0, 0, 0), (0, 0, HW), (0, 1, 0), fit=True, sub=4.0)
    _g.quad('+halo_path', (x0, hy, z1 - e / 2 - HW / 2), (x1 - x0, 0, 0), (0, 0, HW), (0, 1, 0), fit=True, sub=4.0)
    _g.quad('+halo_path', (x0 + e / 2 - HW / 2, hy, z0 + e), (0, 0, (z1 - e) - (z0 + e)), (HW, 0, 0), (0, 1, 0), fit=True, sub=4.0)
    _g.quad('+halo_path', (x1 - e / 2 - HW / 2, hy, z0 + e), (0, 0, (z1 - e) - (z0 + e)), (HW, 0, 0), (0, 1, 0), fit=True, sub=4.0)


def coffee(x0, x1, z0, z1, col='mag', y=DK, h=.42):
    solid(x0, x1, y, y + h + .04, z0, z1)
    fl(x0, x1, y + h - .03, y + h + .03, z0, z1, 'rstage', 'rstage', s=1.5)
    fl(x0 + .08, x1 - .08, y + .06, y + h - .03, z0 + .08, z1 - .08, 'rfascia', s=1.5)
    for (a, c) in ((x0 + .05, z0 + .05), (x1 - .05, z0 + .05), (x0 + .05, z1 - .05), (x1 - .05, z1 - .05)): fl(a - .035, a + .035, y, y + .08, c - .035, c + .035, 'gold', s=1)
    N(x0 + .02, x1 - .02, y + h - .035, y + h - .02, z0 - .01, z0 + .02, col); N(x0 + .02, x1 - .02, y + h - .035, y + h - .02, z1 - .02, z1 + .01, col)
    cx = (x0 + x1) / 2; cz = (z0 + z1) / 2
    # bandeja com garrafas e taças
    fl(cx - .35, cx + .35, y + h + .03, y + h + .05, cz - .18, cz + .18, 'gold', s=1)
    for k, dx in enumerate((-.22, -.07, .1)):
        fl(cx + dx - .035, cx + dx + .035, y + h + .05, y + h + .3, cz - .03, cz + .03, ('neon_cyan', 'gold', 'neon_mag')[k], s=1)
    for dx in (.22, .3): fl(cx + dx - .02, cx + dx + .02, y + h + .05, y + h + .15, cz + .05, cz + .09, 'rpipe', s=1)


def pod(cx, cz, col, y=DK, face='+x', span=3.4):
    """lounge: tapete, sofá comprido, duas poltronas, mesa de centro, luminária de chão"""
    f = face; ax = 0 if f in ('+x', '-x') else 1; sgn = 1 if f in ('+x', '+z') else -1
    oc = 'cyan' if col == 'mag' else 'mag'
    if ax == 0:
        rug(cx - span, cx + span, cz - span * .9, cz + span * .9, y, 'carpet')
        bx = cx - sgn * (span - .8)
        sofa2(min(bx - .5, bx + .5) - .0, max(bx - .5, bx + .5), cz - 2.2, cz + 2.2, col, FACE_BACK[f], y)
        armchair(cx + sgn * .4, cz - span * .72, '+z', oc, y); armchair(cx + sgn * .4, cz + span * .72, '-z', oc, y)
        coffee(cx - .65 + sgn * -.2, cx + .65 + sgn * -.2, cz - .5, cz + .5, col, y)
        lamp_floor(cx + sgn * span * .88, cz - span * .85, y, col); lamp_floor(cx + sgn * span * .88, cz + span * .85, y, col)
    else:
        rug(cx - span * .9, cx + span * .9, cz - span, cz + span, y, 'carpet')
        bz = cz - sgn * (span - .8)
        sofa2(cx - 2.2, cx + 2.2, min(bz - .5, bz + .5), max(bz - .5, bz + .5), col, FACE_BACK[f], y)
        armchair(cx - span * .72, cz + sgn * .4, '+x', oc, y); armchair(cx + span * .72, cz + sgn * .4, '-x', oc, y)
        coffee(cx - .5, cx + .5, cz - .65 - sgn * .2, cz + .65 - sgn * .2, col, y)
        lamp_floor(cx - span * .85, cz + sgn * span * .88, y, col); lamp_floor(cx + span * .85, cz + sgn * span * .88, y, col)


def lamp_floor(x, z, y, col='mag', h=1.7):
    cylv(x, z, y, y + .05, .18, 'gold', 10, s=1); tube(x, z, y + .05, y + h, .025, 'gold', 6)
    cylv(x, z, y + h - .3, y + h + .05, .2, 'neon_' + ('mag' if col == 'mag' else 'cyan'), 10, s=1)


def pendant(x, z, y_top, y_bot, col='mag', r=.32):
    tube(x, z, y_bot + .3, y_top, .012, 'rpipe', 4)
    cylv(x, z, y_bot, y_bot + .3, r, 'gold', 12, s=1); cylv(x, z, y_bot - .02, y_bot + .02, r - .03, 'neon_' + ('mag' if col == 'mag' else 'cyan'), 12, s=1)


def chandelier(x, z, y, r=2.0, col='mag', y_top=None):
    c2 = 'neon_' + ('cyan' if col == 'mag' else 'mag'); c1 = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    ring(x, z, y, r, c1, 28, .06); ring(x, z, y - .55, r * .62, c2, 22, .05); ring(x, z, y - 1.0, r * .28, c1, 14, .04)
    for a in range(6):
        t = a * math.pi / 3
        beam((x + r * math.cos(t), y, z + r * math.sin(t)), (x + r * .62 * math.cos(t), y - .55, z + r * .62 * math.sin(t)), .03, 'gold')
        beam((x + r * .62 * math.cos(t), y - .55, z + r * .62 * math.sin(t)), (x + r * .28 * math.cos(t), y - 1.0, z + r * .28 * math.sin(t)), .025, 'gold')
        for k in range(3):
            q = t + k * .35 - .35; rr = r * (.9 - .1 * k)
            tube(x + rr * math.cos(q), z + rr * math.sin(q), y - .5 - .12 * (k % 2), y - .05, .008, 'rpipe', 4)
            fl(x + rr * math.cos(q) - .05, x + rr * math.cos(q) + .05, y - .62 - .12 * (k % 2), y - .5 - .12 * (k % 2), z + rr * math.sin(q) - .05, z + rr * math.sin(q) + .05, 'neon_' + ('cyan' if k % 2 else 'mag'), s=1)
    if y_top is not None:
        for a in range(4): tube(x + r * math.cos(a * math.pi / 2), z + r * math.sin(a * math.pi / 2), y, y_top, .03, 'rpipe', 6)
    light(x, y - 1.2, z, MG if col == 'mag' else CY, 1.3, 14)


def palm(x, z, y=DK, h=3.0, pot=.45):
    cylv(x, z, y, y + .75, pot, 'rfascia', 12, s=1.5); cylv(x, z, y + .7, y + .8, pot + .05, 'gold', 12, s=1)
    cylv(x, z, y + .8, y + .83, pot - .06, 'rstage', 12, s=1)
    solid(x - pot, x + pot, y, y + .8, z - pot, z + pot)
    for k, dd in enumerate((-.08, 0, .08)):
        beam((x + dd * 2, y + .8, z), (x + dd * 3 + .12 * (k - 1), y + h, z + .1 * (k - 1)), .035, 'rpipe')
    top = (x + .12, y + h, z)
    for a in range(9):
        t = a * 2 * math.pi / 9 + .3; L = 1.7 + .25 * (a % 3)
        mid = (top[0] + L * .55 * math.cos(t), top[1] + .45, top[2] + L * .55 * math.sin(t))
        end = (top[0] + L * math.cos(t), top[1] - .65 - .15 * (a % 2), top[2] + L * math.sin(t))
        beam(top, mid, .2, 'leaf', th2=.012); beam(mid, end, .17, 'leaf', th2=.012)


def shrub(x, z, y=DK, w=.5):
    """vaso comprido com folhagem"""
    fl(x - w, x + w, y, y + .55, z - w, z + w, 'rfascia', 'rstage', s=1.5); fl(x - w - .03, x + w + .03, y + .5, y + .58, z - w - .03, z + w + .03, 'gold', s=1)
    solid(x - w, x + w, y, y + .58, z - w, z + w)
    for k in range(7):
        t = k * .9; r0 = .25 * ((k % 3) / 2.0)
        beam((x + r0 * math.cos(t), y + .58, z + r0 * math.sin(t)), (x + (r0 + .35) * math.cos(t), y + 1.5 + .1 * (k % 3), z + (r0 + .35) * math.sin(t)), .13, 'leaf', th2=.012)


def bottles(x0, x1, y, z, face='+z', rows=1, th=.11):
    """fileira de garrafas acesas (LED)"""
    n = int((x1 - x0) / .17); sgz = 1 if face == '+z' else -1
    for i in range(n):
        xx = x0 + (i + .5) * (x1 - x0) / n; t = ('neon_cyan', 'gold', 'neon_mag', 'pool_tile', 'gold')[(i * 3 + rows) % 5]
        a, b = sorted((z, z + sgz * th))
        fl(xx - .04, xx + .04, y, y + .24 + .05 * (i % 3), a, b, t, s=1)


def backbar(x0, x1, z, face='+z', y=DK, col='mag', tiers=3, h0=1.3):
    """parede de garrafas: prateleiras de vidro iluminadas, espelho e friso dourado; face = lado para onde olha"""
    sg = 1 if face == '+z' else -1; zb = z + sg * .04
    fl(x0, x1, y, y + 4.2, min(z, z + sg * .45), max(z, z + sg * .45), 'rfascia', s=2)
    for k in range(tiers):
        yy = y + h0 + k * .8
        a, b = sorted((z + sg * .04, z + sg * .38)); fl(x0 + .1, x1 - .1, yy, yy + .05, a, b, 'rstage', s=1)
        N(x0 + .1, x1 - .1, yy - .03, yy, min(z + sg * .38, z + sg * .42), max(z + sg * .38, z + sg * .42), col)
        bottles(x0 + .2, x1 - .2, yy + .05, z + sg * .06, face, k + 1)
    pic('wall_cyan', (x0 + x1) / 2, y + h0 + tiers * .8 + .55, z + sg * .08, x1 - x0 - .4, .9, '+z' if sg > 0 else '-z', th=.06)
    fl(x0, x1, y + 4.0, y + 4.2, min(z, z + sg * .5), max(z, z + sg * .5), 'gold', s=1)


def bar_counter(x0, x1, z0, z1, y=DK, col='mag', lenax='x'):
    """balcão com tampo, frente de painéis acesos, apoio de pés e luz embaixo"""
    solid(x0, x1, y, y + 1.12, z0, z1)
    fl(x0, x1, y, y + 1.05, z0, z1, 'rfascia', 'rfascia', s=2)
    fl(x0 - .12, x1 + .12, y + 1.05, y + 1.14, z0 - .12, z1 + .12, 'rstage', 'rstage', s=2)
    fl(x0 - .12, x1 + .12, y + 1.14, y + 1.17, z0 - .12, z1 + .12, 'gold', s=1)
    nc = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    if lenax == 'x':
        n = int((x1 - x0) / 1.0)
        for i in range(n): fl(x0 + i * (x1 - x0) / n + .08, x0 + (i + 1) * (x1 - x0) / n - .08, y + .22, y + .95, z0 - .03, z0 + .01, 'rmetal', s=1); N(x0 + i * (x1 - x0) / n + .1, x0 + (i + 1) * (x1 - x0) / n - .1, y + .12, y + .17, z0 - .035, z0 - .01, col if i % 2 == 0 else ('cyan' if col == 'mag' else 'mag'))
        fl(x0 - .1, x1 + .1, y + .1, y + .15, z0 - .45, z0 - .3, 'gold', s=1)
    else:
        n = int((z1 - z0) / 1.0)
        for i in range(n): fl(x0 - .03, x0 + .01, y + .22, y + .95, z0 + i * (z1 - z0) / n + .08, z0 + (i + 1) * (z1 - z0) / n - .08, 'rmetal', s=1); N(x0 - .035, x0 - .01, y + .12, y + .17, z0 + i * (z1 - z0) / n + .1, z0 + (i + 1) * (z1 - z0) / n - .1, col if i % 2 == 0 else ('cyan' if col == 'mag' else 'mag'))
        fl(x0 - .45, x0 - .3, y + .1, y + .15, z0 - .1, z1 + .1, 'gold', s=1)


def fire_bowl(x, z, y=DK, col='mag'):
    cylv(x, z, y, y + .6, .5, 'rfascia', 14, s=1.5); cylv(x, z, y + .58, y + .66, .56, 'gold', 14, s=1); cylv(x, z, y + .66, y + .68, .46, 'neon_' + ('mag' if col == 'mag' else 'cyan'), 14, s=1)
    solid(x - .55, x + .55, y, y + .68, z - .55, z + .55)
    for k in range(5):
        a = k * 1.26; beam((x + .1 * math.cos(a), y + .68, z + .1 * math.sin(a)), (x + .22 * math.cos(a), y + 1.15 + .1 * (k % 2), z + .22 * math.sin(a)), .06, 'neon_' + ('mag' if k % 2 else 'cyan'))
    light(x, y + 1.3, z, MG if col == 'mag' else CY, .9, 7)


def drape(x, z0, z1, y0, y1, face='+x', tex='velvet', folds=None):
    """cortina de veludo em pregas (painel vertical)"""
    n = folds or max(2, int(abs(z1 - z0) / .35)); sg = 1 if face == '+x' else -1
    for i in range(n):
        a = z0 + (z1 - z0) * i / n; b = z0 + (z1 - z0) * (i + 1) / n
        o = .09 if i % 2 == 0 else 0
        fl(x + sg * o - .02, x + sg * o + .02, y0, y1, min(a, b), max(a, b), tex, s=1)


def art(tex, cx, cy, cz, w, h, face):
    """quadro com moldura dourada"""
    if face in ('+z', '-z'):
        fl(cx - w / 2 - .1, cx + w / 2 + .1, cy - h / 2 - .1, cy + h / 2 + .1, cz - .06, cz + .06, 'gold', s=1)
    else:
        fl(cx - .06, cx + .06, cy - h / 2 - .1, cy + h / 2 + .1, cz - w / 2 - .1, cz + w / 2 + .1, 'gold', s=1)
    pic(tex, cx, cy, cz + (.04 if face == '+z' else -.04 if face == '-z' else 0), w, h, face, th=.06) if face in ('+z', '-z') else pic(tex, cx + (.04 if face == '+x' else -.04), cy, cz, w, h, face, th=.06)


def sconce(x, y, z, face, col='mag'):
    """arandela de parede"""
    nc = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    if face in ('+x', '-x'):
        sg = 1 if face == '+x' else -1
        fl(x, x + sg * .12, y, y + .5, z - .08, z + .08, 'gold', s=1); fl(x + sg * .12, x + sg * .15, y + .05, y + .45, z - .05, z + .05, nc, s=1)
    else:
        sg = 1 if face == '+z' else -1
        fl(x - .08, x + .08, y, y + .5, z, z + sg * .12, 'gold', s=1); fl(x - .05, x + .05, y + .05, y + .45, z + sg * .12, z + sg * .15, nc, s=1)
