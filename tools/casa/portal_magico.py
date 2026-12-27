# -*- coding: utf-8 -*-
"""v37: o Portal da Nascente. Um arco em ponta (ogiva) de mármore e ouro, com frontão, rosácea, torres com pináculos,
colunas torcidas e asas de cristal; a água sai dele para uma concha, cai numa bacia de pedra e desce em três véus
até a lagoa, com dois filetes saindo das torres. Chamado por ilha_rio.construir()."""
import math
import random

import ilha_rio as IR

PI = math.pi
R = random.Random(3701)

MARMORE, MARMORE2, SOMBRA = 0xece6f4, 0xd3ccec, 0x8f88ad
OURO, OURO2 = 0xf2c65a, 0xd9a23e
M_MARM, M_OURO = .16, .22                 # parte da cor que não depende da luz (o ouro "brilha" um pouco)
ARCO = .43                                # água mágica dentro do arco (AguaGfx)

PX, PZ = IR.PORT['x'], IR.PORT['z']
W, ALT, YS, Y0 = 2.9, 4.6, 11.8, 8.5      # meia largura, altura da ogiva, onde o arco nasce, soleira
RAIO = (W * W + ALT * ALT) / (2 * W)
CENTRO = RAIO - W


def topo(x, d=0.0):
    """altura da ogiva (afastada d para fora) em x relativo ao eixo"""
    r = RAIO + d
    return YS + math.sqrt(max(0.0, r * r - (abs(x) + CENTRO) ** 2))


def contorno(d, n=18, pe=None):
    """polilinha do arco afastado d: do pé esquerdo, pela ponta, até o pé direito"""
    pe = Y0 if pe is None else pe
    r = RAIO + d
    ap = math.acos(CENTRO / r)
    dir_ = [(-CENTRO + r * math.cos(ap * i / n), YS + r * math.sin(ap * i / n)) for i in range(n + 1)]
    pes = [(W + d, pe + (YS - pe) * i / 4) for i in range(4)]
    direita = pes + dir_
    return [(-x, y) for x, y in direita] + direita[::-1][1:]


def pedra(m, q, z0, z1, cor, e=M_MARM):
    """peça entalhada: quadrilátero em (x relativo, y) com espessura de z0 a z1 (relativos ao portal)"""
    f = [(PX + x, y, PZ + z1) for x, y in q]
    t = [(PX + x, y, PZ + z0) for x, y in q]
    m.tri(f[0], f[1], f[2], cor, e)
    m.tri(f[0], f[2], f[3], cor, e)
    for k in range(4):
        j = (k + 1) % 4
        c = IR.mulc(cor, .78)
        m.tri(t[k], t[j], f[j], c, e)
        m.tri(t[k], f[j], f[k], c, e)


def aro(m, d0, d1, z0, z1, cores, e=M_MARM, n=18, pe=None):
    a, b = contorno(d0, n, pe), contorno(d1, n, pe)
    for i in range(len(a) - 1):
        pedra(m, [a[i], b[i], b[i + 1], a[i + 1]], z0, z1, cores[i % len(cores)], e)


def losango(m, x, y, z, r, cor, e=IR.CRIST):
    p = [(PX + x, y + r * 1.6, PZ + z), (PX + x - r, y, PZ + z), (PX + x, y - r * 1.6, PZ + z), (PX + x + r, y, PZ + z)]
    c = (PX + x, y, PZ + z + r * .6)
    for i in range(4):
        m.tri(c, p[i], p[(i + 1) % 4], cor if i % 2 else IR.mulc(cor, .86), e)


def viga(m, a, b, larg, z0, z1, cor, e=M_MARM):
    """barra de a até b (no plano x, y) com largura larg"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / l * larg / 2, dx / l * larg / 2
    pedra(m, [(a[0] + nx, a[1] + ny), (a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny)], z0, z1, cor, e)


# ------------------------------------------------------------------ a moldura
def moldura(m, cristal):
    aro(m, -.02, .2, -.3, .6, (OURO, OURO2), M_OURO, 22)
    aro(m, .2, 1.0, -.75, .36, (MARMORE, MARMORE2), M_MARM, 12)
    aro(m, .42, .5, .36, .42, (OURO,), M_OURO, 12)                        # filete no meio das aduelas
    aro(m, 1.0, 1.22, -.75, .72, (OURO, OURO2), M_OURO, 22)
    aro(m, 1.22, 1.58, -.8, .48, (SOMBRA, 0x9d96bd), M_MARM, 12)
    pts = contorno(.73, 12)
    for i in range(1, len(pts) - 1, 2):                                   # runas que brilham
        x, y = pts[i]
        losango(m, x, y, .47, .1, 0x7ff6ff if i % 4 == 1 else 0xc9a2ff)
    pts = contorno(1.72, 9, pe=YS)
    for i in range(4, len(pts) - 4):                                      # folhas enroladas subindo pela beira
        x, y = pts[i]
        if i % 2:
            continue
        s = 1 if x > 0 else -1
        m.tri((PX + x - s * .2, y - .25, PZ + .3), (PX + x + s * .42, y + .12, PZ + .3), (PX + x - s * .08, y + .28, PZ + .3), OURO, M_OURO)
        m.bola(PX + x + s * .34, y + .2, PZ + .3, .13, MARMORE, M_MARM, 6, 4)


def frontao(m, cristal):
    """triângulo alto sobre o arco, com rosácea e agulha"""
    pico = YS + ALT + 4.7
    for s in (-1, 1):
        a, b = (s * (W + 1.75), YS + 2.0), (0.0, pico)
        viga(m, a, b, .46, -.8, .3, MARMORE)
        viga(m, (a[0] * .9, a[1] - .12), (0.0, pico - .62), .12, .3, .42, OURO, M_OURO)
        for k in range(1, 6):
            t = k / 6.6
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + .34
            m.torno(PX + x, y, PZ - .25, [(.12, 0), (.17, .16), (.05, .34), (0, .52)], OURO, M_OURO, 6)
    cy, rr = YS + ALT + 2.45, .86
    N = 24
    for i in range(N):
        a0, a1 = i * 2 * PI / N, (i + 1) * 2 * PI / N
        P = lambda r, a: (r * math.cos(a), cy + r * math.sin(a))
        pedra(m, [P(rr, a0), P(rr + .24, a0), P(rr + .24, a1), P(rr, a1)], -.7, .5, OURO if i % 2 else OURO2, M_OURO)
    for i in range(8):                                                    # pétalas da rosácea
        a = i * PI / 4
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        P = lambda r, l: (r * u[0] + l * v[0], cy + r * u[1] + l * v[1])
        pedra(m, [P(.2, 0), P(.55, -.2), P(.86, 0), P(.55, .2)], -.5, .2, (0x6fdcff, 0xb08cff)[i % 2], .55)
    cristal(PX, cy - .45, PZ + .35, .95, 0xa8f8ff)
    m.torno(PX, pico - .15, PZ - .25, [(.42, 0), (.2, .3), (.3, .55), (.11, .9), (.06, 1.9), (0, 2.3)], OURO, M_OURO, 8)
    cristal(PX, pico + 1.9, PZ - .25, 1.1, 0x9af4ff)


def colunas(m, s):
    """coluna torcida na frente de cada pé do arco"""
    x = PX + s * (W + .72)
    z = PZ + .95
    y0, y1 = Y0, YS - .1
    n = 14
    for k in range(3):                                                    # três fios que giram em volta
        for i in range(n):
            P = lambda j: (x + .17 * math.cos(s * j * .55 + k * 2.094), y0 + (y1 - y0) * j / n, z + .17 * math.sin(s * j * .55 + k * 2.094))
            a, b = P(i), P(i + 1)
            for q in range(4):
                g0, g1 = q * PI / 2, (q + 1) * PI / 2
                o = lambda p, g: (p[0] + .13 * math.cos(g), p[1], p[2] + .13 * math.sin(g))
                c = (MARMORE, MARMORE2, OURO)[k]
                m.quad(o(a, g0), o(a, g1), o(b, g1), o(b, g0), IR.mulc(c, .84 + .08 * q), M_OURO if k == 2 else M_MARM)
    m.torno(x, y0 - .35, z, [(.5, 0), (.5, .16), (.36, .26), (.4, .4), (.3, .5)], OURO2, M_OURO, 10)
    m.torno(x, y1 - .05, z, [(.3, 0), (.44, .22), (.34, .32), (.55, .55), (.55, .68), (0, .7)], OURO, M_OURO, 10)


def torre(m, cristal, s):
    x = s * (W + 2.3)

    def bloco(y0, y1, hw, z1, cor, e=M_MARM):
        pedra(m, [(x - hw, y0), (x + hw, y0), (x + hw, y1), (x - hw, y1)], -.8, z1, cor, e)
    bloco(-.6, 1.3, 1.0, .85, SOMBRA)
    bloco(1.3, 1.55, .9, .95, OURO2, M_OURO)
    bloco(1.55, 7.2, .72, .62, MARMORE2)
    bloco(7.2, 7.5, .9, .9, OURO, M_OURO)
    bloco(7.5, 12.7, .62, .5, MARMORE)
    bloco(12.7, 12.95, .85, .85, OURO, M_OURO)
    bloco(12.95, 13.45, .72, .66, MARMORE2)
    for yy in (2.0, 3.7, 5.4):                                            # painéis com gemas
        pedra(m, [(x - .42, yy), (x + .42, yy), (x + .42, yy + 1.35), (x - .42, yy + 1.35)], .62, .7, SOMBRA)
        losango(m, x, yy + .68, .74, .17, 0x7ff6ff if yy != 3.7 else 0xc9a2ff)
    # nicho com cristal
    pts = [(-.4, 8.2), (.4, 8.2), (.4, 10.4), (0, 11.2), (-.4, 10.4)]
    for i in range(1, 4):
        m.tri((PX + x + pts[0][0], pts[0][1], PZ + .52), (PX + x + pts[i][0], pts[i][1], PZ + .52),
              (PX + x + pts[i + 1][0], pts[i + 1][1], PZ + .52), 0x2c2760, .5)
    for i in range(len(pts)):
        viga(m, (x + pts[i][0], pts[i][1]), (x + pts[(i + 1) % 5][0], pts[(i + 1) % 5][1]), .12, .5, .68, OURO, M_OURO)
    cristal(PX + x, 9.0, PZ + .72, 1.0, 0x8ff0ff)
    m.torno(PX + x, 13.4, PZ - .1, [(.82, 0), (.62, .35), (.2, 2.6), (.26, 2.75), (.08, 3.0), (0, 3.9)], 0x7a6fd0, .2, 8)
    m.torno(PX + x, 13.4, PZ - .1, [(.9, 0), (.9, .12), (.7, .2)], OURO, M_OURO, 8)
    cristal(PX + x, 17.0, PZ - .1, .9, 0xb8f8ff)
    for sx in (-1, 1):
        m.torno(PX + x + sx * .72, 13.45, PZ + .35, [(.2, 0), (.13, .5), (.18, .62), (0, 1.35)], OURO2, M_OURO, 6)
    # bica de onde sai o filete
    m.torno(PX + x, 7.62, PZ + .85, [(0, 0), (.36, .12), (.42, .3), (.26, .34)], OURO, M_OURO, 9)


def asas(m, s):
    """leque de penas de mármore e cristal saindo de cada torre"""
    base_x = W + 2.85
    for i in range(7):
        t = i / 6.0
        ang = math.radians(-8 + 78 * t)
        comp = 2.4 + 2.5 * math.sin(.35 + 2.3 * t)
        bx, by = base_x - .15, 9.4 + 3.1 * t
        cor = IR.mixc(MARMORE, 0x8fd8ff, min(1.0, t * 1.5))
        cor = IR.mixc(cor, 0xb79cff, max(0.0, t * 2 - 1))
        pts = []
        for k in range(6):
            u = k / 5.0
            a = ang + .55 * u * u
            px = bx + math.cos(ang + .25 * u) * comp * u
            py = by + math.sin(a) * comp * u
            larg = .30 * math.sin(PI * min(.92, .12 + u * .8)) + .04
            pts.append((px, py, larg, a))
        for (ax, ay, al, aa), (cx, cy, cl, ca) in zip(pts, pts[1:]):
            q = [(s * (ax - math.sin(aa) * al), ay + math.cos(aa) * al), (s * (ax + math.sin(aa) * al), ay - math.cos(aa) * al),
                 (s * (cx + math.sin(ca) * cl), cy - math.cos(ca) * cl), (s * (cx - math.sin(ca) * cl), cy + math.cos(ca) * cl)]
            pedra(m, q, -.62 + .05 * i, -.3 + .05 * i, cor, .3)
        for (ax, ay, _, _), (cx, cy, _, _) in zip(pts, pts[1:]):          # nervura dourada
            viga(m, (s * ax, ay), (s * cx, cy), .07, -.3 + .05 * i, -.24 + .05 * i, OURO, M_OURO)
        losango(m, s * pts[-1][0], pts[-1][1], -.2, .13, 0x9af4ff if i % 2 else 0xd0b0ff)


# ------------------------------------------------------------------ concha, bacia e pedras
def concha(m):
    N = 40
    perfil = [(.10, 5.9), (.42, 6.2), (.72, 6.9), (.9, 7.7), (1.0, 8.38)]

    def P(i, k, y):
        a = PI * i / N
        r = 3.15 * k * (1 + .085 * abs(math.sin(a * 7)) * k)
        return (PX + r * math.cos(a), y, PZ + .15 + r * .86 * math.sin(a))
    for (k0, y0), (k1, y1) in zip(perfil, perfil[1:]):
        for i in range(N):
            c = (MARMORE, MARMORE2)[(i * 14 // N) % 2]
            m.quad(P(i, k0, y0), P(i + 1, k0, y0), P(i + 1, k1, y1), P(i, k1, y1), c, M_MARM)
    for i in range(N):                                                    # lábio dourado
        a, b = P(i, 1.0, 8.38), P(i + 1, 1.0, 8.38)
        c, d = P(i + 1, 1.05, 8.62), P(i, 1.05, 8.62)
        m.quad(a, b, c, d, OURO, M_OURO)
        m.quad(d, c, P(i + 1, .93, 8.62), P(i, .93, 8.62), OURO2, M_OURO)
    for i in range(3, N, 6):                                              # gotas de cristal penduradas
        x, y, z = P(i, .98, 8.0)
        m.torno(x, y - .45, z, [(0, -.28), (.09, 0), (0, .3)], 0x8ff4ff, IR.CRIST, 5)
    m.torno(PX, 4.2, PZ + .7, [(1.0, 0), (.6, .3), (.45, 1.2), (.85, 1.8), (.3, 2.1)], SOMBRA, M_MARM, 12)


def _bacia(k, a, y):
    return (PX + 4.9 * k * math.cos(a), y, PZ + 4.0 * k * math.sin(a))


def bacia(m):
    N = 36
    perfil = [(.62, 2.5, SOMBRA), (.86, 3.2, MARMORE2), (.98, 3.95, OURO2), (1.03, 4.38, OURO), (.93, 4.38, MARMORE2), (.9, 3.9, MARMORE2)]
    for (k0, y0, c0), (k1, y1, _) in zip(perfil, perfil[1:]):
        for i in range(N):
            a0, a1 = PI * i / N, PI * (i + 1) / N
            c = IR.mulc(c0, 1.0 if (i // 3) % 2 else .91)
            m.quad(_bacia(k0, a0, y0), _bacia(k0, a1, y0), _bacia(k1, a1, y1), _bacia(k1, a0, y1), c, M_OURO if c0 in (OURO, OURO2) else M_MARM)
    for i in range(N):                                                    # fundo
        a0, a1 = PI * i / N, PI * (i + 1) / N
        m.tri((PX, 3.85, PZ), _bacia(.9, a0, 3.9), _bacia(.9, a1, 3.9), 0x4a5c9a, M_MARM)
    for i in range(2, N - 1, 4):
        x, y, z = _bacia(1.01, PI * (i + .5) / N, 4.1)
        m.bola(x, y, z, .14, 0x7ff6ff, IR.CRIST, 6, 4)


def pedras(m, cristal):
    """maciço de rocha com musgo segurando a bacia e pedras na beira da lagoa"""
    for x, z, r, y1 in ((-3.6, .9, 1.5, 3.0), (-1.4, 1.2, 1.7, 2.7), (1.3, 1.0, 1.8, 2.9), (3.6, .8, 1.5, 3.1),
                        (-2.6, 2.3, .9, 1.3), (2.7, 2.2, 1.0, 1.5), (-5.6, 2.2, 1.0, 1.7), (5.7, 2.0, 1.1, 1.9),
                        (-6.4, 3.8, .75, .7), (6.6, 3.6, .8, .6), (-4.9, 4.9, .55, .35), (5.0, 5.0, .6, .3)):
        IR.bloco(m, PX + x, PZ + z, r, -3.4, y1, R.choice((0x8a84a8, 0x7d7a9c, 0x9691b0)),
                 capa=IR.verde() if R.random() < .6 else None, e=IR.ROCHA)
    for x, z, h, c in ((-5.5, 2.6, 1.0, 0x8ff0ff), (5.6, 2.5, 1.2, 0xc09cff), (-2.9, 2.9, .7, 0xc09cff), (3.0, 2.8, .65, 0x8ff0ff)):
        cristal(PX + x, 1.3, PZ + z, h, c)
    for _ in range(70):                                                   # flores nas pedras
        x, z = R.uniform(-6.6, 6.6), R.uniform(.7, 2.6)
        if abs(x) < 3.0:
            continue
        m.bola(PX + x, R.uniform(1.2, 3.0), PZ + z, R.uniform(.09, .17), R.choice((0xff9ed0, 0xffc6e6, 0xc9a2ff, 0xfff0ff)), .3, 6, 4)


def trepadeiras(m):
    for s in (-1, 1):
        for x0, y0, n in ((W + 1.5, YS + 2.3, 9), (W + 2.9, 12.6, 12), (1.5, YS + ALT + 2.4, 5)):
            for k in range(n):
                x = PX + s * x0 + math.sin(k * .9) * .12
                y = y0 - k * .34
                z = PZ + .72
                m.bola(x, y, z, .15, R.choice((0x58a850, 0x3f8a44, 0x78c060)), IR.FOLHA, 5, 3, .6)
                if k % 3 == 2:
                    m.bola(x + .12, y, z + .1, .11, R.choice((0xff9ed0, 0xffd0ec, 0xc9a2ff)), .35, 6, 4)


def construir(G):
    m, cristal, bri, col = G['mundo'], G['cristal'], G['bri'], G['col_ext']
    moldura(m, cristal)
    frontao(m, cristal)
    for s in (-1, 1):
        colunas(m, s)
        torre(m, cristal, s)
        asas(m, s)
    pedra(m, [(-W - 1.7, 7.7), (W + 1.7, 7.7), (W + 1.7, Y0), (-W - 1.7, Y0)], -.8, .3, MARMORE2)      # soleira
    pedra(m, [(-W - 1.65, -.6), (W + 1.65, -.6), (W + 1.65, 7.7), (-W - 1.65, 7.7)], -.85, -.5, SOMBRA)
    concha(m)
    bacia(m)
    pedras(m, cristal)
    trepadeiras(m)
    for i in range(46):                                                   # cristais flutuando em volta
        a = R.uniform(-.15, PI + .15)
        rr = R.uniform(6.2, 9.6)
        x, y, z = PX + math.cos(a) * rr * 1.05, 11.5 + math.sin(a) * rr, PZ + R.uniform(-.1, 1.2)
        h = R.uniform(.12, .3)
        m.torno(x, y, z, [(0, -h), (h * .42, 0), (0, h)], R.choice((0x80f0ff, 0xd0b8ff, 0xffc0ea)), IR.VAG, 5)
    for bi, c in enumerate((0xff3030, 0xffa030, 0xffe040, 0x50e050, 0x40b0ff, 0x6050ff, 0xb050e0)):
        r0 = 5.8 + bi * .18
        r1 = r0 + .18
        for k in range(40):
            a0 = .08 * PI + k * .84 * PI / 40
            a1 = a0 + .84 * PI / 40
            q = lambda r, a: (PX + r * math.cos(a) - 3.2, IR.WL + r * math.sin(a), IR.QUEDA_Z + 3.4)
            bri.quad(q(r0, a0), q(r1, a0), q(r1, a1), q(r0, a1), IR.mulc(c, .09), 1)
    col(PX, PZ + 1.8, 4.8, 1.9, ytopo=4.2)                                # não dá para atravessar a bacia nem as torres
    for s in (-1, 1):
        col(PX + s * (W + 2.3), PZ + .1, .95, .9, ytopo=13.0)


# ------------------------------------------------------------------ a água
def _disco(A, k, rx, rz, z0, y):
    """lâmina d'água parada dentro da concha e da bacia (mesma pintura do rio)"""
    N = 24
    for i in range(N):
        a0, a1 = PI * i / N, PI * (i + 1) / N
        for x, z in ((0.0, 0.0), (math.cos(a0), math.sin(a0)), (math.cos(a1), math.sin(a1))):
            px, pz = PX + x * rx * k, PZ + z0 + z * rz * k
            A.vert((px, y, pz), 0x808000, .12, (1.4, -math.hypot(x, z) * rz, px))


def agua(A):
    # a superfície mágica dentro do arco: n = (x, y normalizados, distância até a beira)
    NX, NY = 24, 16

    def V(i, j):
        x = -W + 2 * W * i / NX
        y = Y0 + (max(topo(x), Y0 + .02) - Y0) * j / NY
        beira = min(1.0, max(0.0, min(W - abs(x), y - Y0 + .6, (topo(x) - y) * .8)) / 1.6)
        return ((PX + x, y, PZ + .05), (x / W, (y - 12.3) / 3.9, beira))
    for i in range(NX):
        for j in range(NY):
            q = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3):
                A.vert(q[k][0], 0, ARCO, q[k][1])
    _disco(A, .96, 3.15, 2.7, .15, 8.56)
    _disco(A, .94, 4.9, 4.0, 0.0, 4.3)

    def cortina(path, batida, ns, nv, espuma=True, fundo=True):
        IR.queda(A, path, [batida], ns=ns, nv=nv, bojo_k=.16)
        if espuma:
            IR.queda(A, path, [batida], ns=max(4, ns * 2 // 3), nv=nv * 3 // 4, extra=.16, tipo=IR.ESPUMA, larg=.94, bojo_k=.16)
        if fundo:
            IR.queda(A, path, [batida], ns=max(3, ns // 2), nv=nv // 2, extra=-.14, larg=.9, bojo_k=.16)
    P = lambda x, y, z, w: (PX + x, y, PZ + z, w)
    # 1) do arco para a concha e da concha para a bacia
    cortina([P(0, 8.75, .1, 1.9), P(0, 8.62, .9, 1.9), P(0, 8.6, 1.8, 1.8), P(0, 8.62, 2.45, 1.8)], (PZ + 1.0, 8.55), 14, 14, False, False)
    cortina([P(0, 8.62, 2.45, 1.65), P(0, 8.6, 2.95, 1.75), P(0, 8.0, 3.28, 1.85), P(0, 6.6, 3.48, 2.0), P(0, 5.3, 3.55, 2.1), P(0, 4.3, 3.62, 2.25)],
            (PZ + 3.62, 4.3), 22, 44)
    for s in (-1, 1):
        cortina([P(s * 2.75, 8.62, 1.5, .28), P(s * 3.2, 8.5, 1.8, .3), P(s * 3.55, 7.2, 2.0, .34), P(s * 3.8, 4.35, 2.15, .48)],
                (PZ + 2.15, 4.3), 5, 30, True, False)
    # 2) da bacia para a lagoa: um véu largo e dois menores
    cortina([P(0, 4.34, 3.2, 2.5), P(0, 4.34, 4.1, 2.65), P(0, 3.7, 4.55, 2.8), P(0, 2.2, 4.82, 3.0), P(0, .9, 4.95, 3.15), P(0, IR.WL - .04, 5.05, 3.35)],
            (PZ + 5.05, -.1), 34, 56)
    for s in (-1, 1):
        cortina([P(s * 3.75, 4.34, 2.3, .6), P(s * 4.15, 4.3, 2.85, .65), P(s * 4.55, 3.0, 3.35, .75), P(s * 4.85, IR.WL - .04, 3.7, 1.0)],
                (PZ + 3.7, -.1), 8, 34, True, False)
        x = s * (W + 2.3)
        cortina([P(x, 7.95, .95, .2), P(x, 7.85, 1.45, .22), P(x + s * .1, 5.6, 2.0, .28), P(x + s * .2, IR.WL - .04, 2.45, .55)],
                (PZ + 2.45, -.1), 4, 44, True, False)
    for _ in range(200):
        IR.gota(A, PX + R.uniform(-4.2, 4.2), IR.WL, PZ + R.uniform(4.7, 5.7), R.uniform(.02, .065))
    for _ in range(80):
        IR.gota(A, PX + R.uniform(-2.4, 2.4), 4.35, PZ + R.uniform(3.4, 3.9), R.uniform(.02, .045))
    for _ in range(40):
        IR.puff(A, PX + R.uniform(-5.2, 5.2), IR.WL + R.uniform(.1, 1.3), PZ + R.uniform(4.4, 5.9), R.uniform(.6, 1.3))
    for _ in range(12):
        IR.puff(A, PX + R.uniform(-2.2, 2.2), 4.5 + R.uniform(0, .4), PZ + R.uniform(3.5, 4.0), R.uniform(.45, .85))
