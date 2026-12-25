# -*- coding: utf-8 -*-
"""Deck de observação do céu no topo da biblioteca: sai do terraço, apoiado em escoras diagonais presas à parede.
Vai de uma coluna da fachada a outra; os dois vãos cobertos por ele não têm janelas."""
import math

CX, CZ, Y = 44.0, 17.0, 18.0
PEDRA, PISO = 0.11, 0.064
CLARA, PALIDA, AZUL, OURO, OURO_C = 0xc5beae, 0xe2dccd, 0x2d3a55, 0xc79a48, 0xe6c06a
MADEIRAS = (0x8a5c38, 0x7a5030, 0x96663e)
ESCURA, LUZ, FOLHA, ROSA, LILAS = 0x4a3020, 0xffd98a, 0x5f9c48, 0xf0a0c0, 0xb890e0


def limites():
    """(início, fim) em graus: duas colunas da fachada, com uma terceira no meio"""
    import biblioteca as B, fachada_biblioteca as FB
    pil, _ = FB.planta(math.degrees(B.portas()[0]['th']))
    perto = lambda g: min(pil, key=lambda p: abs(p - g))
    return perto(116.1), perto(153.7)


def coberto(ang, folga=0.0):
    a0, a1 = limites()
    return a0 - folga < ang % 360.0 < a1 + folga


def construir(m, I, luz, col, plats):
    import cercas_plataforma as CP
    from praca import cil, constelacao
    A0, A1 = limites()
    cache = {}

    def borda(a):
        k = round(a, 3)
        if k not in cache: cache[k] = I._borda2(math.radians(a))
        return cache[k]

    def ang(s): return A0 + (A1 - A0) * s

    def larg(s): return 1.8 + 3.7 * max(0.0, math.sin(math.pi * min(1.0, max(0.0, s)))) ** 0.65

    def P(s, d, y):
        a = ang(s); t = math.radians(a); r = borda(a) + d
        return (CX + r * math.cos(t), y, CZ + r * math.sin(t))

    def bloco(s, v, y0, y1, d0, d1, cor, e=PEDRA):
        """caixa alinhada com a parede: meia-largura v, de y0 a y1, da distância d0 a d1"""
        t = math.radians(ang(s)); tx, tz = -math.sin(t), math.cos(t)
        def Q(lado, d, y):
            x, _, z = P(s, d, y)
            return (x + tx * lado * v, y, z + tz * lado * v)
        c = [Q(l, d, y) for y in (y0, y1) for l, d in ((-1, d0), (1, d0), (1, d1), (-1, d1))]
        for i in range(4):
            j = (i + 1) % 4
            m.quad(c[i], c[j], c[4 + j], c[4 + i], cor, e)
        m.quad(c[0], c[1], c[2], c[3], cor, e); m.quad(c[4], c[5], c[6], c[7], cor, e)

    # ---------- piso: tábuas em arco, acompanhando a frente ----------
    N, TABUAS, H = 48, 14, Y + .02
    def faixa(f0, f1, y, cor, e=PISO):
        for i in range(N):
            s0, s1 = i / N, (i + 1) / N
            d = lambda s, f: -.35 + (larg(s) - .05) * f
            m.quad(P(s0, d(s0, f0), y), P(s0, d(s0, f1), y), P(s1, d(s1, f1), y), P(s1, d(s1, f0), y), cor, e)
    faixa(0, 1, H - .006, ESCURA)
    for k in range(TABUAS):
        faixa(k / TABUAS + .004, (k + 1) / TABUAS - .004, H, MADEIRAS[(k * 2 + k // 3) % 3])
    for i in range(N):                                                # moldura de pedra e filete dourado
        s0, s1 = i / N, (i + 1) / N
        for d0, d1, y, cor in ((.42, 0.0, H + .012, PALIDA), (.52, .42, H + .008, OURO)):
            m.quad(P(s0, larg(s0) - d0, y), P(s0, larg(s0) - d1, y), P(s1, larg(s1) - d1, y), P(s1, larg(s1) - d0, y), cor, PISO)
    cx_, _, cz_ = P(.5, 2.4, Y)
    constelacao(m, cx_, cz_, 0, H + .02)                              # medalhão de estrelas no meio

    # ---------- borda da laje: friso azul com losangos, como a coroa da torre ----------
    def parede(s0, d0, s1, d1, y0, y1, cor, e=PEDRA):
        m.quad(P(s0, d0, y0), P(s1, d1, y0), P(s1, d1, y1), P(s0, d0, y1), cor, e)
    for i in range(N):
        s0, s1 = i / N, (i + 1) / N
        for y0, y1, fora, cor in ((17.42, 17.56, .04, CLARA), (17.56, 17.84, 0.0, AZUL), (17.84, H + .012, .07, PALIDA)):
            parede(s0, larg(s0) + fora, s1, larg(s1) + fora, y0, y1, cor)
            for y in (y0, y1):
                m.quad(P(s0, larg(s0) - .2, y), P(s0, larg(s0) + fora, y), P(s1, larg(s1) + fora, y), P(s1, larg(s1) - .2, y), cor, PEDRA)
        m.quad(P(s0, -.1, 17.43), P(s0, larg(s0), 17.43), P(s1, larg(s1), 17.43), P(s1, -.1, 17.43), CLARA, PEDRA)
    for i in range(1, 18):
        s = i / 18; d = larg(s) + .02; ds = .006
        m.quad(P(s - ds, larg(s - ds) + .02, 17.70), P(s, d, 17.60), P(s + ds, larg(s + ds) + .02, 17.70), P(s, d, 17.80), OURO_C, .35)
    for s in (0.0, 1.0):
        for y0, y1, cor in ((17.42, 17.56, CLARA), (17.56, 17.84, AZUL), (17.84, H + .012, PALIDA)):
            parede(s, -.1, s, larg(s), y0, y1, cor)

    # ---------- escoras diagonais presas à parede, com mão-francesa em arco ----------
    for s in (.012, .25, .5, .75, .988):
        ponta = s < .1 or s > .9
        pe_y, pe_d = (13.5, .55) if ponta else (12.1, .55)
        d_top = max(1.55, larg(s) - .95)
        bloco(s, .18, 17.14, 17.44, .68, larg(s) - .22, PALIDA)        # viga por baixo do piso
        A, B = P(s, pe_d, pe_y), P(s, d_top, 17.05)
        L = lambda f: tuple(a + (b - a) * f for a, b in zip(A, B))
        cil(m, A, B, .27, .19, CLARA, PEDRA, 10)
        for f, r in ((.10, .34), (.90, .27)):
            cil(m, L(f - .018), L(f + .018), r, r, OURO, 0.0, 10)
        for v, y0, y1, d1, cor in ((.36, pe_y - .55, pe_y - .30, .66, CLARA), (.44, pe_y - .30, pe_y + .02, .78, PALIDA),
                                   (.38, pe_y + .02, pe_y + .24, .70, CLARA)):
            bloco(s, v, y0, y1, -.15, d1, cor)                         # mísula encaixada na parede
        x, y, z = P(s, .42, pe_y - .72)
        m.bola(x, y, z, .2, OURO_C, 0, 10, 6)
        bloco(s, .28, 16.94, 17.14, d_top - .3, d_top + .3, CLARA)      # capitel no alto da escora
        x, y, z = B
        m.bola(x, 16.72, z, .15, OURO_C, 0, 8, 5)
        if not ponta:
            C = P(s, .75, 17.0); E_ = P(s, d_top * .55, 17.12); I0 = P(s, pe_d + .2, pe_y + .55)
            ant = I0
            for k in range(1, 15):
                f = k / 14
                p = tuple((1 - f) ** 2 * a + 2 * f * (1 - f) * b + f * f * c for a, b, c in zip(I0, C, E_))
                cil(m, ant, p, .09, .09, PALIDA, PEDRA, 6)
                ant = p

    # ---------- guarda-corpo: balaústres finos e corrimão de madeira ----------
    def rail(pts):
        ant = None
        for p in pts:
            x, _, z = p
            cil(m, (x, Y, z), (x, Y + 1.0, z), .055, .04, PALIDA, PEDRA, 6)
            m.bola(x, Y + .4, z, .09, CLARA, PEDRA, 7, 4)
            topo = (x, Y + 1.0, z)
            if ant:
                cil(m, ant, topo, .085, .085, 0x7a5030, 0.0, 8)
                cil(m, (ant[0], Y + .14, ant[2]), (x, Y + .14, z), .04, .04, OURO, 0.0, 5)
                for f in (.0, .5):
                    qx, qz = ant[0] + (x - ant[0]) * f, ant[2] + (z - ant[2]) * f
                    col(qx - .16, qx + .16, qz - .16, qz + .16, Y, Y + 1.1)
            ant = topo
    rail([P(i / 30, larg(i / 30) - .2, Y) for i in range(31)])
    for s in (0.0, 1.0):
        rail([P(s, (larg(s) - .2) * k / 4, Y) for k in range(5)])
        x, _, z = P(s, 0.0, Y)                                         # aqui a cerca do terraço emenda
        CP._pillar(m, x, Y, z, I._cor_cerca, PEDRA, I.CERCA_BASE, I.CERCA_BASE, I.CERCA_PEDRAS[1])
        col(x - .35, x + .35, z - .35, z + .35, Y, Y + 1.3)

    # ---------- lanternas ----------
    for s in (0.0, .2, .8, 1.0):
        x, _, z = P(s, larg(s) - .2, Y)
        for y0, y1, r0, r1, cor in ((0, .14, .2, .18, CLARA), (.14, 1.5, .08, .065, PALIDA), (1.5, 1.58, .07, .17, OURO),
                                    (1.58, 1.92, .13, .17, LUZ), (1.92, 2.16, .24, .0, OURO)):
            cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, .93 if cor == LUZ else (0.0 if cor == OURO else PEDRA), 8)
        m.bola(x, Y + 2.2, z, .05, OURO_C, 0, 6, 4)
        col(x - .18, x + .18, z - .18, z + .18, Y, Y + 2)
    for s in (.2, .8):
        luz(*P(s, larg(s) - .5, Y + 2.0))

    # ---------- duas espreguiçadeiras viradas para o céu e uma mesinha ----------
    def placa(s, v, d0, y0, d1, y1, esp, cor):
        bloco_pts = []
        t = math.radians(ang(s)); tx, tz = -math.sin(t), math.cos(t)
        for dy in (0.0, esp):
            for lado, d, y in ((-1, d0, y0), (1, d0, y0), (1, d1, y1), (-1, d1, y1)):
                x, _, z = P(s, d, y)
                bloco_pts.append((x + tx * lado * v, y + dy, z + tz * lado * v))
        c = bloco_pts
        for i in range(4):
            j = (i + 1) % 4
            m.quad(c[i], c[j], c[4 + j], c[4 + i], cor, 0.0)
        m.quad(c[0], c[1], c[2], c[3], cor, 0.0); m.quad(c[4], c[5], c[6], c[7], cor, 0.0)
    for s in (.38, .62):
        d = larg(s) - 2.15
        placa(s, .46, d - .1, Y + .28, d + 1.25, Y + .28, .10, 0x7a5030)      # assento
        placa(s, .46, d - .7, Y + .86, d - .1, Y + .28, .10, 0x7a5030)        # encosto inclinado
        placa(s, .39, d - .02, Y + .38, d + 1.18, Y + .38, .09, 0x46588a)     # almofadas
        placa(s, .39, d - .62, Y + .93, d - .02, Y + .38, .09, 0x46588a)
        placa(s, .26, d - .66, Y + 1.02, d - .48, Y + .86, .12, PALIDA)       # travesseiro
        for dd in (.05, 1.05):
            for v in (-.36, .36):
                t = math.radians(ang(s)); x, _, z = P(s, d + dd, Y)
                x -= math.sin(t) * v; z += math.cos(t) * v
                cil(m, (x, Y, z), (x, Y + .3, z), .05, .05, ESCURA, 0.0, 6)
        x, _, z = P(s, d + .3, Y)
        col(x - .55, x + .55, z - .55, z + .55, Y, Y + .5)
    x, _, z = P(.5, larg(.5) - 1.55, Y)
    for y0, y1, r0, r1, cor in ((0, .05, .24, .22, ESCURA), (.05, .5, .05, .05, OURO), (.5, .56, .34, .34, 0x96663e),
                                (.56, .72, .07, .09, LUZ), (.72, .8, .11, .0, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, .93 if cor == LUZ else 0.0, 12)
    col(x - .25, x + .25, z - .25, z + .25, Y, Y + .6)

    # ---------- dois vasos floridos nos cantos ----------
    for s, flor in ((.09, ROSA), (.91, LILAS)):
        x, _, z = P(s, .75, Y)
        cil(m, (x, Y, z), (x, Y + .55, z), .28, .42, CLARA, PEDRA, 12)
        cil(m, (x, Y + .52, z), (x, Y + .6, z), .46, .46, OURO, 0.0, 12)
        m.bola(x, Y + .78, z, .38, FOLHA, 0.0, 10, 6)
        for k in range(14):
            a = k * 2.4; r = .16 + .2 * ((k * 5) % 7) / 6
            m.bola(x + r * math.cos(a), Y + .84 + .28 * (1 - r / .4) + .05 * (k % 3), z + r * math.sin(a), .11, flor, 0.0, 7, 4)
        col(x - .4, x + .4, z - .4, z + .4, Y, Y + 1.1)

    # ---------- piso que dá para pisar ----------
    def dentro(x, z):
        a = math.degrees(math.atan2(z - CZ, x - CX)) % 360
        if not A0 < a < A1: return False
        s = (a - A0) / (A1 - A0)
        return borda(round(a, 1)) - .8 <= math.hypot(x - CX, z - CZ) <= borda(round(a, 1)) + larg(s) - .25
    z = CZ
    while z < CZ + 30:
        x, ini = CX - 30, None
        while x <= CX:
            ok = dentro(x + .2, z + .2)
            if ok and ini is None: ini = x
            if not ok and ini is not None:
                plats.append((ini, x, z, z + .4, Y)); ini = None
            x += .4
        z += .4
