# -*- coding: utf-8 -*-
"""Floresta atrás da biblioteca, com um caminho de pedra que dá a volta (chamado por floresta.py)."""
import math, random

PI, TAU = math.pi, 2 * math.pi
CX, EIXO = 44.0, 17.0                      # centro da biblioteca
# (x, z do lado de cima, raio)
LAGO = (64.8, -2.2, 3.6)
COGUMELOS = (58.0, -13.4, 3.3)
GIGANTE = (47.6, -9.0, 2.9)
CRISTAIS = (35.6, -19.4, 3.6)
PEDRA_LOBOS = (73.0, 17.0, 3.4)
LUA, AGUA, PULSA, ACESO = 0xfff2c2, 135 / 255, 217 / 255, .95


PEDRA, SOMBRA, OURO, AGUA_C, TRONCO = 0xeaddc2, 0xcbb894, 0xe6b752, 0x55b6e6, 0x6b4a38
ROSAS, GLICINIA = (0xff7fae, 0xffb3cf, 0xfff4f0), (0x9a6fe0, 0xb795f0, 0xd9c2ff, 0xf0b6e8)


def esp(z):
    return 2 * EIXO - z


def anel(F, x, z, r0, r1, y, cor, e, n=28):
    for i in range(n):
        a, b = i * TAU / n, (i + 1) * TAU / n
        p = lambda r, t: (x + r * math.cos(t), y, z + r * math.sin(t))
        F.tri(p(r0, a), p(r1, b), p(r1, a), cor, e); F.tri(p(r0, a), p(r0, b), p(r1, b), cor, e)


def disco(F, x, z, r, y, cor, e, n=28):
    for i in range(n):
        a, b = i * TAU / n, (i + 1) * TAU / n
        F.tri((x, y, z), (x + r * math.cos(b), y, z + r * math.sin(b)), (x + r * math.cos(a), y, z + r * math.sin(a)), cor, e)


def coluna(F, x, z, h, r=.13, y=0.0):
    F.torno(x, y, z, [(r * 1.8, 0), (r * 1.8, .1), (r * 1.25, .2), (r, .28), (r * .82, h - .22), (r * 1.2, h - .14),
                      (r * 1.65, h - .08), (r * 1.65, h), (0, h)], PEDRA, 10, F.PEDRA)
    F.torno(x, y + h - .2, z, [(r * .98, 0), (r * .98, .06)], OURO, 10, .25)


def curva(F, pts, r, cor, e=0.0, seg=5):
    for a, b in zip(pts, pts[1:]):
        F.vara(a, b, r, cor, seg, e)


def tufo(F, c, rx, ry, n, cores, tam=.17):
    """copa feita de muitas folhas soltas (sem discos lisos)"""
    for i in range(n):
        a, v = F.R.uniform(0, TAU), F.R.uniform(-1, 1)
        k = math.sqrt(1 - v * v) * F.R.uniform(.65, 1.05)
        p = (c[0] + rx * k * math.cos(a), c[1] + ry * v, c[2] + rx * k * math.sin(a))
        F.elip(p, tam, tam * .7, tam, cores[i % len(cores)], a, 5, 3, F.VENTO)


def rosas(F, p, n, raio, cores=ROSAS):
    for i in range(n):
        q = (p[0] + F.R.uniform(-raio, raio), p[1] + F.R.uniform(-raio, raio) * .6, p[2] + F.R.uniform(-raio, raio))
        F.elip(q, .1, .07, .1, 0x4f9a52 if i % 3 == 0 else cores[i % len(cores)], i, 5, 3, F.VENTO)


def coreto(F, x, z):
    """rotunda: três degraus, oito colunas, arcos, cúpula dourada com nervuras, lanterna e roseiras"""
    disco(F, x, z, 2.5, .046, PEDRA, F.PEDRA, 24)
    anel(F, x, z, .5, .62, .05, OURO, .3, 24)
    anel(F, x, z, 1.3, 1.38, .05, OURO, .3, 24)
    ang = [math.radians(g) for g in (0, 52, 128, 180, 232, 308)]      # entradas largas em 90 e 270 graus
    pos = lambda a, r, y: (x + r * math.cos(a), y, z + r * math.sin(a))
    for i, a in enumerate(ang):
        c = pos(a, 1.9, 0)
        coluna(F, c[0], c[2], 2.92, .13)
        b = ang[(i + 1) % len(ang)]
        if b < a: b += TAU
        curva(F, [pos(a + (b - a) * k / 6, 1.9, 2.45 + .42 * math.sin(PI * k / 6)) for k in range(7)], .055, PEDRA, F.PEDRA)
        F.torno(c[0], 3.3, c[2], [(.09, 0), (.13, .12), (.05, .24), (0, .42)], OURO, 6, .3)
        if True:                                           # trepadeira de rosas
            for k in range(7):
                rosas(F, pos(a + .09 * math.sin(k * 2), 2.02, .6 + k * .38), 9, .17)
            F.col(c[0], c[2], .22, 2.9)
    F.torno(x, 2.92, z, [(2.05, 0), (2.12, .12), (1.96, .2), (1.9, .34)], PEDRA, 16, F.PEDRA)
    F.torno(x, 3.26, z, [(1.9, 0), (1.82, .38), (1.55, .76), (1.12, 1.08), (.6, 1.3), (.2, 1.4), (0, 1.42)], 0x5e7fc4, 24, .12)
    perfil = ((1.92, 0), (1.84, .39), (1.57, .77), (1.14, 1.1), (.62, 1.32), (.18, 1.43))
    for a in ang:
        curva(F, [pos(a, r, 3.26 + y) for r, y in perfil], .035, OURO, .3, 4)
    F.torno(x, 4.66, z, [(.26, 0), (.16, .14), (.3, .34), (.1, .52), (.04, .6), (.04, .95), (0, 1.1)], OURO, 10, .35)
    F.vara((x, 3.3, z), (x, 2.75, z), .015, OURO, 4)
    F.torno(x, 2.3, z, [(0, 0), (.2, .1), (.26, .28), (.14, .45), (0, .5)], 0xffe08a, 10, ACESO)
    F.LUZES.append((x, 2.4, z))
    F.spot(F.VAGALUMES, x, 1.6, z, 0, 14)


def fonte(F, x, z):
    """fonte de três taças, com jatos em arco e canteiros de rosas em quatro quartos"""
    F.torno(x, 0, z, [(2.35, 0), (2.4, .42), (2.55, .5), (2.15, .52), (2.1, .2)], PEDRA, 24, F.PEDRA)
    disco(F, x, z, 2.12, .34, AGUA_C, AGUA, 24)
    F.torno(x, 0, z, [(.55, 0), (.3, .5), (.22, .9), (.4, 1.15), (1.25, 1.35), (1.3, 1.46), (1.1, 1.44)], PEDRA, 20, F.PEDRA)
    disco(F, x, z, 1.12, 1.42, 0x7fd0f2, AGUA, 20)
    F.torno(x, 1.4, z, [(.18, 0), (.13, .45), (.24, .62), (.72, .76), (.76, .86), (.6, .84)], PEDRA, 16, F.PEDRA)
    disco(F, x, z, .62, 2.22, 0x9fe0fa, AGUA, 16)
    F.torno(x, 2.2, z, [(.1, 0), (.07, .35), (.2, .5), (.24, .6), (.1, .78), (0, 1.0)], OURO, 10, .35)
    for i in range(8):                                     # água caindo das taças e jatos da borda
        a = i * TAU / 8
        d = lambda r, y: (x + r * math.cos(a), y, z + r * math.sin(a))
        curva(F, [d(1.28, 1.44), d(1.42, 1.15), d(1.48, .36)], .028, 0xd4f4ff, AGUA, 4)
        curva(F, [d(2.05, .5), d(1.82, 1.0), d(1.55, 1.08), d(1.3, .9), d(1.12, .38)], .02, 0xe8fbff, AGUA, 4)
        curva(F, [d(.74, 2.24), d(.9, 1.95), d(.94, 1.45)], .018, 0xd4f4ff, AGUA, 4)
    for i in range(44):
        a = i * TAU / 44
        if i % 11 < 8:
            px, pz = x + 3.1 * math.cos(a), z + 3.1 * math.sin(a)
            if F.D(px, pz) > .3:
                F.arbusto(px, pz, .3, 0x4f9a52); F.MAT[0] = 0.0
                rosas(F, (px, .45, pz), 14, .28, ROSAS if (i // 11) % 2 else (0xe8456f, 0xff7fae, 0xffd0dd))
    F.col(x, z, 2.45, .5)
    F.spot(F.BORBOLETA, x, 1.6, z, 0, 3)


def pergola(F, x, z):
    """caminho coberto de glicínias: dois renques de colunas, arcos e cachos pendurados"""
    for i in range(5):
        px = x - 2.6 + i * 1.3
        for s in (-1, 1):
            coluna(F, px, z + s * 1.4, 2.3, .11)
            F.col(px, z + s * 1.4, .18, 2.3)
        curva(F, [(px, 2.3 + .55 * math.sin(PI * k / 8), z - 1.4 + 2.8 * k / 8) for k in range(9)], .05, 0xf4ead6)
    for s, y in ((-1.4, 2.33), (1.4, 2.33), (0, 2.86)):
        F.vara((x - 2.8, y, z + s), (x + 2.8, y, z + s), .055, TRONCO, 6)
    for i in range(120):
        px, pz = x + F.R.uniform(-2.75, 2.75), z + F.R.uniform(-1.55, 1.55)
        topo = 2.36 + .55 * max(0.0, math.cos((pz - z) / 1.55 * PI / 2))
        for k in range(14):
            a, v = F.R.uniform(0, TAU), F.R.uniform(0, TAU)
            q = (px + F.R.uniform(-.25, .25), topo + F.R.uniform(-.04, .16), pz + F.R.uniform(-.25, .25))
            ux, uz = math.cos(a) * .11, math.sin(a) * .11
            F.tri((q[0] - ux, q[1], q[2] - uz), (q[0] + ux, q[1], q[2] + uz), (q[0] - uz * .6, q[1] + .04 * math.sin(v), q[2] + ux * .6),
                  (0x4f9a52, 0x63ad5c, 0x7cc06a)[k % 3], F.VENTO)
        if i % 2:                                          # cacho: florzinhas miúdas afinando para baixo
            comp = F.R.uniform(.35, .8)
            for k in range(22):
                t = k / 22
                a = k * 2.4; r = .12 * (1 - t)
                q = (px + r * math.cos(a), topo - .05 - comp * t, pz + r * math.sin(a))
                ux, uz = math.cos(a + 1.6) * .045, math.sin(a + 1.6) * .045
                cor = GLICINIA[(i // 2 + (k > 14)) % 4]
                F.tri((q[0] - ux, q[1], q[2] - uz), (q[0] + ux, q[1], q[2] + uz), (q[0], q[1] - .08, q[2]), cor, F.VENTO)
                F.tri((q[0] - ux, q[1], q[2] - uz), (q[0] + ux, q[1], q[2] + uz), (q[0], q[1] + .06, q[2]), cor, F.VENTO)
    F.spot(F.BORBOLETA, x, 1.6, z, 0, 3); F.spot(F.VAGALUMES, x, 1.4, z, 0, 12)
    F.spot(F.COELHO, x, 0, z, 1.0, 1.6)


def salgueiro(F, x, z):
    """salgueiro lilás com balanço"""
    curva(F, [(x, 0, z), (x + .12, 1.1, z - .05), (x - .08, 2.2, z + .05), (x + .05, 3.3, z)], .24, TRONCO, 0.0, 9)
    for i in range(5):
        a = i * TAU / 5
        F.vara((x, .5, z), (x + .7 * math.cos(a), 0, z + .7 * math.sin(a)), .1, TRONCO, 5)
    for i in range(11):
        a = i * TAU / 11
        r = 1.5 + .9 * (i % 2)
        fim = (x + r * math.cos(a), 3.7 + .35 * (i % 3), z + r * math.sin(a))
        curva(F, [(x, 2.9, z), (x + r * .45 * math.cos(a), 4.1, z + r * .45 * math.sin(a)), fim], .07, TRONCO)
        tufo(F, fim, .85, .5, 55, (0xc9a6ff, 0xd8bdfa, 0xb795f0, 0xeedcff))
    tufo(F, (x, 4.25, z), 1.5, .8, 190, (0xc9a6ff, 0xd8bdfa, 0xb795f0, 0xeedcff), .2)
    for i in range(130):                                   # cortina de ramos
        a, r = F.R.uniform(0, TAU), F.R.uniform(1.1, 2.9)
        y, comp = F.R.uniform(3.4, 4.1), F.R.uniform(1.2, 2.3)
        ux, uz = math.cos(a), math.sin(a)
        px, pz = x + r * ux, z + r * uz
        cor = GLICINIA[i % 3]
        for k in range(5):
            y0, y1 = y - comp * k / 5, y - comp * (k + 1) / 5
            w = .065 * (1 - k / 6)
            F.tri((px - uz * w, y0, pz + ux * w), (px + uz * w, y0, pz - ux * w), (px + ux * .06, y1, pz + uz * .06), cor, F.VENTO)
    for s in (-.3, .3):
        F.vara((x - 1.7, 3.5, z + s), (x - 1.7, .65, z + s), .014, 0xc9a36a, 4)
    F.quad((x - 1.9, .65, z - .38), (x - 1.5, .65, z - .38), (x - 1.5, .65, z + .38), (x - 1.9, .65, z + .38), 0xa9774f, 0.0)
    F.col(x, z, .35, 3.0)
    F.spot(F.VAGALUMES, x, 2.0, z, 0, 18); F.spot(F.RAPOSA, x, 0, z, 1.4, 2.6)


def cipreste(F, x, z, h):
    F.vara((x, 0, z), (x, .5, z), .11, TRONCO, 6)
    F.torno(x, .35, z, [(.18, 0), (.52, h * .14), (.55, h * .3), (.45, h * .52), (.3, h * .74), (.12, h * .92), (0, h)], 0x3f7d5e, 9, F.VENTO)
    for i in range(150):                                   # folhinhas em pé: textura de cipreste
        t = (i + .5) / 150
        a = i * 2.39996
        r = .6 * math.sin(PI * (.18 + .8 * t))
        ux, uz = math.cos(a), math.sin(a)
        y = .45 + (h - .45) * t
        F.tri((x + r * ux - uz * .11, y, z + r * uz + ux * .11), (x + r * ux + uz * .11, y, z + r * uz - ux * .11),
              (x + (r + .04) * ux, y + .36, z + (r + .04) * uz), (0x4f9470, 0x356e53, 0x62a57c)[i % 3], F.VENTO)
    for i in range(16):                                    # espiral de luzinhas
        t = i / 16
        a, r = t * TAU * 2.5, .57 * (1 - t * .8)
        F.elip((x + r * math.cos(a), .9 + h * .8 * t, z + r * math.sin(a)), .035, .035, .035, 0xfff0b0, 0, 4, 2, ACESO)
    F.col(x, z, .3, h * .7)


MEIA = 1.15                                  # meia largura do caminho
CAMINHO = []                                 # pontos (x, z) do eixo; usado por floresta.dt()
CARVALHO = (0x3f8f4a, 0x52a553, 0x69b85c, 0x86c964, 0x2f7a47)
FLOR = (0xff8fb8, 0xfff6ee, 0xc4a0f5, 0xffd45e, 0x8fb4ff)


def dist_caminho(x, z):
    return min((math.hypot(x - a, z - b) for a, b in CAMINHO), default=99.0)


def polar(t, r):
    return CX + r * math.cos(t), EIXO + r * math.sin(t)


def tracar(F):
    """eixo no meio do gramado, dando a volta por trás da biblioteca"""
    ang, raios = [], []
    for i in range(0, 206, 2):
        t = math.radians(-106 + i)
        iv, ini = [], None
        for k in range(100, 240):
            r = k * .2
            d = F.D(*polar(t, r))
            if d > .2 and ini is None: ini = r
            if d <= .2 and ini is not None: iv.append((ini, r)); ini = None
        if not iv: continue
        a, b = max(iv, key=lambda v: v[1] - v[0])
        ang.append(t); raios.append(min((a + b) / 2, a + 8.0))
    suave = [sum(raios[max(0, i - 7):i + 8]) / len(raios[max(0, i - 7):i + 8]) for i in range(len(raios))]
    pts = [polar(t, r + .7 * math.sin(t * 7) * min(1.0, abs(t) * 2)) for t, r in zip(ang, suave)]
    fino = [pts[0]]
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        n = int(math.hypot(bx - ax, bz - az) / .5) + 1
        fino += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(1, n + 1)]
    while F.D(*fino[0]) < 1.1: fino.pop(0)
    while F.D(*fino[-1]) < 1.1: fino.pop()
    return fino


def quadro(i):
    """ponto i do eixo, com a direção (ux, uz) e o lado (nx, nz)"""
    a, b = CAMINHO[max(0, i - 2)], CAMINHO[min(len(CAMINHO) - 1, i + 2)]
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    ux, uz = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    return CAMINHO[i][0], CAMINHO[i][1], ux, uz, -uz, ux


def perto(t):
    return min(range(len(CAMINHO)), key=lambda i: abs(math.atan2(CAMINHO[i][1] - EIXO, CAMINHO[i][0] - CX) - t))


def girado(F, x, z, ux, uz, desenho):
    """desenha a peça na origem (eixo x) e a gira para acompanhar o caminho"""
    listas = (F.NORMAL, F.COL, F.SPOTS, F.LUZES)
    ini = [len(a) for a in listas]
    D = F.D
    F.D = lambda a, b: 9.0
    desenho(0.0, 0.0)
    F.D = D
    g = lambda a, b: (x + a * ux - b * uz, z + a * uz + b * ux)
    v, col, sp, lz = [a[i:] for a, i in zip(listas, ini)]
    for a, i in zip(listas, ini): del a[i:]
    for p in v:
        a, b = g(p[0], p[2])
        F.NORMAL.append((a, p[1], b, p[3] * ux - p[5] * uz, p[4], p[3] * uz + p[5] * ux) + tuple(p[6:]))
    for a0, a1, b0, b1, h in col:
        a, b = g((a0 + a1) / 2, (b0 + b1) / 2); r = (a1 - a0) / 2
        F.COL.append((a - r, a + r, b - r, b + r, h))
    for t, a, y, b, an, par in sp:
        c, d = g(a, b); F.SPOTS.append((t, c, y, d, an, par))
    for a, y, b in lz:
        c, d = g(a, b); F.LUZES.append((c, y, d))


def pavimento(F):
    """pedras claras irregulares, com meio-fio dos dois lados"""
    F.em(F.NORMAL); F.MAT[0] = 0.0
    def p(i, l, y):
        x, z, ux, uz, nx, nz = quadro(i)
        return (x + nx * l, y, z + nz * l)
    n = len(CAMINHO) - 1
    for i in range(n):
        F.quad(p(i, -MEIA, .022), p(i + 1, -MEIA, .022), p(i + 1, MEIA, .022), p(i, MEIA, .022), 0xa8967a, F.PEDRA)
        for s in (-1, 1):
            F.vara(p(i, s * (MEIA + .08), .04), p(i + 1, s * (MEIA + .08), .04), .09, (0xf1e6cc, 0xd9caa8)[i % 2], 5, F.PEDRA)
    for i in range(0, n - 1):
        desloca = (i % 2) * .2
        cortes = [-MEIA + .04, -.55 + desloca, .05 + desloca * .5, .62 + desloca, MEIA - .04]
        for a, b in zip(cortes, cortes[1:]):
            cor = F.R.choice((0xeadcbc, 0xdfcfab, 0xf3e8cf, 0xd6c6a6, 0xe5d3b3))
            F.quad(p(i, a + .03, .036), p(i + 1, a + .05, .036), p(i + 1, b - .05, .036), p(i, b - .03, .036), cor, F.PEDRA)


def carvalho(F, x, z, h, escuro=False):
    """árvore de copa cheia feita de folhas soltas (leve: 2 triângulos por folha)"""
    F.em(F.NORMAL); F.MAT[0] = 0.0
    topo = (x + F.R.uniform(-.2, .2), h * .55, z + F.R.uniform(-.2, .2))
    F.vara((x, 0, z), topo, .09 + h * .022, TRONCO, 7)
    bolas = [((topo[0], h * .76, topo[2]), h * .3)]
    for k in range(3):
        a = k * TAU / 3 + F.R.random()
        c = (topo[0] + h * .24 * math.cos(a), h * F.R.uniform(.58, .68), topo[2] + h * .24 * math.sin(a))
        F.vara((x, h * .36, z), c, .06, TRONCO, 5)
        bolas.append((c, h * .21))
    for c, r in bolas:
        F.elip(c, r * .68, r * .55, r * .68, 0x2c6a40 if escuro else 0x3c8448, F.R.random(), 8, 5, F.VENTO)
        for i in range(int(34 * r * r) + 30):
            a, v = F.R.uniform(0, TAU), F.R.uniform(-1, 1)
            k = math.sqrt(1 - v * v) * F.R.uniform(.82, 1.12)
            px, py, pz = c[0] + r * k * math.cos(a), c[1] + r * .8 * v, c[2] + r * k * math.sin(a)
            cor = CARVALHO[4 if v < -.45 else (i % 2 if v < .25 else 2 + i % 2)]
            if escuro: cor = F.mul(cor, .84)
            g = F.R.uniform(0, TAU); ux, uz, s = math.cos(g) * .24, math.sin(g) * .24, F.R.uniform(-.08, .08)
            F.tri((px - ux, py, pz - uz), (px, py + .11 + s, pz), (px + ux, py, pz + uz), cor, F.VENTO)
            F.tri((px - ux, py, pz - uz), (px + ux, py, pz + uz), (px, py - .11 + s, pz), cor, F.VENTO)
    F.col(x, z, .28, h * .6)


def samambaia(F, x, z, r):
    for k in range(7):
        a = k * TAU / 7 + F.R.random()
        ux, uz = math.cos(a), math.sin(a)
        m = (x + ux * r * .55, r * .75, z + uz * r * .55)
        f = (x + ux * r * 1.1, r * .3, z + uz * r * 1.1)
        cor = (0x3f9452, 0x57ab5a, 0x2f7d4c)[k % 3]
        for s in (-.16, .16):
            F.tri((x, .03, z), (m[0] - uz * s * r, m[1], m[2] + ux * s * r), f, cor, F.VENTO)


def poste(F, x, z):
    F.vara((x, 0, z), (x, 2.3, z), .055, 0x3d3348, 6)
    F.torno(x, 0, z, [(.16, 0), (.1, .18), (0, .2)], 0x3d3348, 8)
    F.torno(x, 2.28, z, [(.07, 0), (.17, .1), (.19, .3), (.1, .42)], 0xffdc8a, 8, ACESO)
    F.torno(x, 2.68, z, [(.25, 0), (.08, .14), (0, .28)], OURO, 8, .3)
    F.LUZES.append((x, 2.4, z)); F.col(x, z, .1, 2.6); F.conta('lanternas')


def cordao(F, a, b):
    """cordão de luzinhas pendurado sobre o caminho"""
    ant = None
    for k in range(13):
        t = k / 12
        p = (a[0] + (b[0] - a[0]) * t, 2.62 - .42 * math.sin(PI * t), a[1] + (b[1] - a[1]) * t)
        if ant: F.vara(ant, p, .008, 0x3d3348, 3)
        if 0 < k < 12: F.elip((p[0], p[1] - .09, p[2]), .05, .07, .05, (0xffe7a0, 0xffc4dc, 0xbdeeff)[k % 3], 0, 5, 3, ACESO)
        ant = p


def banco(F, x, z, ux, uz, nx, nz):
    q = lambda a, b, y: (x + ux * a + nx * b, y, z + uz * a + nz * b)
    for a in (-.7, .7):
        F.vara(q(a, 0, 0), q(a, 0, .46), .05, 0x3d3348, 5); F.vara(q(a, .25, 0), q(a, .32, 1.0), .05, 0x3d3348, 5)
    for b, y in ((-.14, .47), (.04, .47), (.22, .47), (.29, .7), (.31, .92)):
        F.vara(q(-.85, b, y), q(.85, b, y), .065, 0xa9774f, 5)
    F.col(x, z, .5, .5)


def ponte_lago(F, x, z):
    """lago redondo com ponte plana (dá para atravessar andando) e guarda-corpo"""
    for i in range(32):
        a, b = i * TAU / 32, (i + 1) * TAU / 32
        pt = lambda t, r: (x + r * math.cos(t), .03, z + r * math.sin(t))
        F.tri((x, .03, z), pt(b, 2.3), pt(a, 2.3), 0x2f86c8, AGUA)
        F.quad(pt(a, 2.3), pt(b, 2.3), pt(b, 3.3), pt(a, 3.3), 0x62bfe8, AGUA)
        if abs(math.sin(a)) > .42 or abs(math.cos(a)) < .9:
            F.elip((x + 3.45 * math.cos(a), .08, z + 3.45 * math.sin(a)), .32, .18, .26, (0xb9b0a0, 0xd6ccb8, 0x9d9688)[i % 3], a, 6, 4, F.PEDRA)
    F.quad((x - 3.6, .09, z - MEIA), (x + 3.6, .09, z - MEIA), (x + 3.6, .09, z + MEIA), (x - 3.6, .09, z + MEIA), PEDRA, F.PEDRA)
    for s in (-MEIA, MEIA):
        F.vara((x - 3.5, .72, z + s), (x + 3.5, .72, z + s), .07, PEDRA, 6, F.PEDRA)
        for i in range(13):
            F.torno(x - 3.5 + i * 7 / 12, .08, z + s, [(.08, 0), (.045, .18), (.085, .36), (.045, .62)], PEDRA, 6, F.PEDRA)
        for i in range(-5, 6): F.col(x + i * .66, z + s, .1, .8)
        for a in (-3.6, 3.6):
            F.torno(x + a, .75, z + s, [(.07, 0), (.17, .17), (.09, .34), (0, .4)], 0xffe08a, 8, ACESO)
    for i in range(12):
        a = i * TAU / 12 + .26
        if abs(math.sin(a)) * 2.6 > 1.5:
            px, pz = x + 2.6 * math.cos(a), z + 2.6 * math.sin(a)
            disco(F, px, pz, .26, .06, 0x4cae6e, 0.0, 9)
            F.roda((px, .08, pz), 8, .17, .06, .1, (0xffb8dc, 0xfff6ee)[i % 2], a); F.miolo((px, .1, pz), .035, 0xffe27a, 4)
    F.spot(7, x, .08, z, 0, 2.4); F.spot(F.VAGALUMES, x, 1.2, z, 0, 14)


def arco_flores(F, i):
    x, z, ux, uz, nx, nz = quadro(i)
    for d in (-.35, .35):
        pts = [(x + ux * d + nx * 1.5 * math.cos(a), 1.7 + 1.45 * math.sin(a), z + uz * d + nz * 1.5 * math.cos(a)) for a in (PI * k / 14 for k in range(15))]
        for p, s in ((pts[0], 0), (pts[-1], 1)):
            F.vara((p[0], 0, p[2]), p, .08, PEDRA, 6, F.PEDRA); F.col(p[0], p[2], .14, 2.4)
        curva(F, pts, .06, PEDRA, F.PEDRA)
        for k, p in enumerate(pts): rosas(F, p, 11, .26, ROSAS if d < 0 else GLICINIA)


def construir(F, ocup):
    estado = F.R.getstate(); F.R.seed(2027)
    CAMINHO[:] = tracar(F)
    F.em(F.NORMAL); F.MAT[0] = 0.0
    pavimento(F)
    n = len(CAMINHO)
    cheio = []                                                # (x, z, raio) já ocupado
    # ---- os lugares do passeio, na ordem
    marcos = {k: perto(math.radians(v)) for k, v in dict(ini=-97, pergola=-80, lago=-58, coreto=0, fonte=40, fim=88).items()}
    arco_flores(F, marcos['ini']); arco_flores(F, marcos['fim'])
    x, z, ux, uz, nx, nz = quadro(marcos['pergola'])
    girado(F, x, z, ux, uz, lambda a, b: pergola(F, a, b)); cheio.append((x, z, 3.2))
    x, z, ux, uz, nx, nz = quadro(marcos['lago'])
    girado(F, x, z, ux, uz, lambda a, b: ponte_lago(F, a, b)); cheio.append((x, z, 3.9))
    x, z, ux, uz, nx, nz = quadro(marcos['coreto'])
    girado(F, x, z, uz, -ux, lambda a, b: coreto(F, a, b)); cheio.append((x, z, 2.9))
    def recuado(i, d, v):
        x, z, ux, uz, nx, nz = quadro(i)
        return x + nx * v * d, z + nz * v * d
    opcoes = [recuado(i, d, v) for i in range(perto(math.radians(15)), perto(math.radians(75))) for d in (4.5, 5.0) for v in (-1, 1)]
    fx, fz = max(opcoes, key=lambda p: min(F.D(*p), 3.6) - .02 * math.hypot(p[0] - CAMINHO[marcos['fonte']][0], p[1] - CAMINHO[marcos['fonte']][1]))
    F.em(F.NORMAL); fonte(F, fx, fz); anel(F, fx, fz, 2.55, 3.3, .032, 0xe5d6b6, F.PEDRA, 32); cheio.append((fx, fz, 3.5))
    for t, peca, raio in ((66, salgueiro, 3.2), (-35, salgueiro, 3.2)):
        i = perto(math.radians(t)); x, z, ux, uz, nx, nz = quadro(i)
        d, px, pz = max((F.D(x + nx * v, z + nz * v), x + nx * v, z + nz * v) for v in (-4.4, 4.4, -5.2, 5.2))
        F.em(F.NORMAL); peca(F, px, pz); cheio.append((px, pz, raio))

    def vago(x, z, r, folga):
        return F.D(x, z) > r and dist_caminho(x, z) > folga and all(math.hypot(x - a, z - b) > c + r * .5 for a, b, c in cheio)

    # ---- lanternas e cordões sobre o caminho, bancos
    ant = None
    for k, i in enumerate(range(8, n - 6, 9)):
        x, z, ux, uz, nx, nz = quadro(i)
        if any(math.hypot(x - a, z - b) < c + .4 for a, b, c in cheio): ant = None; continue
        s = 1 if k % 2 else -1
        p = (x + nx * s * 1.55, z + nz * s * 1.55)
        if F.D(*p) < .25: ant = None; continue
        poste(F, *p)
        if ant and math.hypot(p[0] - ant[0], p[1] - ant[1]) < 6.5: cordao(F, ant, p)
        ant = p
        if k % 5 == 2:
            bx, bz = x - nx * s * 1.9, z - nz * s * 1.9
            if F.D(bx, bz) > .6: banco(F, bx, bz, ux, uz, -nx * s, -nz * s); cheio.append((bx, bz, 1.0))
    # ---- canteiros contínuos nas duas margens
    F.em(F.DETALHE)
    for i in range(0, n, 1):
        x, z, ux, uz, nx, nz = quadro(i)
        for s in (-1, 1):
            d = 1.45 + .2 * math.sin(i * .9)
            px, pz = x + nx * s * d, z + nz * s * d
            if F.D(px, pz) > .2 and dist_caminho(px, pz) > 1.3 and all(math.hypot(px - a, pz - b) > c for a, b, c in cheio):
                F.flores(px, pz, FLOR[(i // 7 + (s > 0) * 2) % 5], 3, .26)
    # ---- a mata: árvores grandes primeiro, depois samambaias e arbustos
    cand = [(F.R.uniform(12, 88), F.R.uniform(-28, 62)) for _ in range(9000)]
    cand = [(x, z) for x, z in cand if x > 20]
    arv = []
    for x, z in cand:
        if vago(x, z, .8, 3.0) and all(math.hypot(x - a, z - b) > 3.5 for a, b in arv):
            k = len(arv); arv.append((x, z))
            if k % 9 == 4:
                F.em(F.NORMAL); F.INST.append((x, z, F.modelo(1.0, k % 2), 2.6, 5.6)); F.MAT[0] = 0.0
                F.petalas(x, z, 1.9, F.P.TONS[k % 2], 18); F.col(x, z, .34, 2.5); F.conta('árvores')
            elif k % 6 == 1:
                F.em(F.NORMAL); cipreste(F, x, z, F.R.uniform(3.6, 5.0))
            else:
                carvalho(F, x, z, F.R.uniform(3.6, 5.4), F.D(x, z) < 1.6)
                if k % 17 == 0: F.spot(F.VAGALUMES, x, 1.5, z, 0, 10)
    moitas = []
    for x, z in cand:
        if vago(x, z, .45, 2.1) and all(math.hypot(x - a, z - b) > 1.1 for a, b in arv) \
                and all(math.hypot(x - a, z - b) > 2.0 for a, b in moitas):
            k = len(moitas); moitas.append((x, z))
            F.em(F.NORMAL)
            if k % 4 == 0: F.arbusto(x, z, .5, (0xffb0cc, 0xfffaf2, 0xc4a6f5)[k % 3]); F.MAT[0] = 0.0
            else: F.em(F.DETALHE); samambaia(F, x, z, F.R.uniform(.45, .75))
    for t, tipo in ((-68, F.VEADO), (25, F.COELHO), (-18, F.COELHO), (55, F.RAPOSA), (-45, F.BORBOLETA), (12, F.BORBOLETA)):
        x, z = CAMINHO[perto(math.radians(t))]
        F.spot(tipo, x, 1.0 if tipo == F.BORBOLETA else 0, z, 0, 2.0 if tipo != F.VEADO else 1.0)
    F.R.setstate(estado)
    F.em(F.NORMAL); F.MAT[0] = 0.0
    return arv
