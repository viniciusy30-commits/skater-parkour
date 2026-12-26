# -*- coding: utf-8 -*-
"""Deck de observação do céu no topo da biblioteca: sai do terraço, apoiado em escoras diagonais presas à parede.
Vai de uma coluna da fachada a outra; os dois vãos cobertos por ele não têm janelas."""
import math

CX, CZ, Y = 44.0, 17.0, 18.0
PEDRA, PISO = 0.11, 0.064
CLARA, PALIDA, OURO, OURO_C = 0xc5beae, 0xe2dccd, 0xc79a48, 0xe6c06a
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


def medalhao(m, P, larg):
    """mapa do céu embutido no piso: rosa de dezesseis pontas, fases da lua, planetas em órbita e estrelas"""
    from praca import cil
    o = P(.5, 2.55, 18.0)
    y = 18.03

    def q(r, a, h=0.0):
        return (o[0] + r * math.cos(a), y + h, o[2] + r * math.sin(a))

    def coroa(r0, r1, h, cor, e=.064, n=64):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            m.quad(q(r0, a, h), q(r1, a, h), q(r1, b, h), q(r0, b, h), cor, e)
    for r0, r1, h, cor in ((0, 2.2, 0, 0x6f4228), (2.02, 2.2, .004, OURO), (1.94, 2.02, .005, PALIDA), (1.5, 1.94, .006, 0x1f2a4a),
                           (1.44, 1.5, .007, OURO), (0, 1.44, .006, 0x2d3a66), (.5, .54, .022, OURO_C)):
        coroa(r0, r1, h, cor)
    for n, L, w, h, c1, c2 in ((8, 1.12, .16, .010, 0x8fa6c8, 0x66799c), (4, 1.4, .24, .014, OURO_C, OURO), (4, .92, .24, .018, PALIDA, CLARA)):
        for i in range(n):
            a = 2 * math.pi * i / n + (math.pi / n if n == 8 else (math.pi / 4 if L < 1 else 0))
            m.tri(q(0, 0, h), q(w, a - .9, h), q(L, a, h), c1, .064); m.tri(q(0, 0, h), q(L, a, h), q(w, a + .9, h), c2, .064)
    for i in range(8):                                                  # fases da lua no anel azul
        a = 2 * math.pi * i / 8
        cx, cz = q(1.72, a)[0], q(1.72, a)[2]

        cheio = 1 - abs(i - 4) / 4
        for j in range(16):
            u, v = j * math.pi / 8, (j + 1) * math.pi / 8
            for dx, r, h, cor, e in ((0, .15, .012, 0xf6ecd0, .5), ((.3 * cheio + .04), .14, .015, 0x1f2a4a, 0)):
                if h > .013 and cheio > .95: continue
                m.tri((cx + dx * math.cos(a + 1.57), y + h, cz + dx * math.sin(a + 1.57)),
                      (cx + dx * math.cos(a + 1.57) + r * math.cos(u), y + h, cz + dx * math.sin(a + 1.57) + r * math.sin(u)),
                      (cx + dx * math.cos(a + 1.57) + r * math.cos(v), y + h, cz + dx * math.sin(a + 1.57) + r * math.sin(v)), cor, e)
    for i in range(46):                                                 # poeira de estrelas
        r, a = .6 + .8 * ((i * .618) % 1), i * 2.39996
        s_ = .05 if i % 5 == 0 else .025
        for k in range(4):
            t = k * math.pi / 2
            c = q(r, a, .024)
            m.tri(c, (c[0] + s_ * math.cos(t - .9) * .35, c[1], c[2] + s_ * math.sin(t - .9) * .35),
                  (c[0] + s_ * 1.6 * math.cos(t), c[1], c[2] + s_ * 1.6 * math.sin(t)), 0xfff2c0, .7)
    for r, a, raio, cor in ((1.22, .5, .1, 0xf29ac4), (1.22, 2.7, .075, 0x8fe8ff), (.9, 4.3, .085, 0xc9a6ff), (1.25, 5.3, .12, 0xf2b866)):
        m.bola(*q(r, a, .03), raio, cor, .7, 12, 7)
    m.bola(*q(0, 0, .02), .2, 0xffe39a, .93, 16, 8)


def espreguicadeira(m, P, ang, s_, borda, manta, col, Y):
    """2,9 m por 1,3 m: estrutura curva com ripas, colchão capitonê, encosto alto, braços, manta e almofadas"""
    from praca import cil
    d0 = borda - 3.75                       # ponta do encosto
    t = math.radians(ang(s_))

    def Q(u, v, y):                         # u = ao longo da peça (para fora), v = lado
        x, _, z = P(s_, d0 + u, Y)
        return (x - math.sin(t) * v, Y + y, z + math.cos(t) * v)

    def bloco(u0, y0, u1, y1, v0, v1, esp, cor, e=0.0):

        c = [Q(u, v, y + h) for h in (0, esp) for u, v, y in ((u0, v0, y0), (u1, v0, y1), (u1, v1, y1), (u0, v1, y0))]
        for i in range(4):
            j = (i + 1) % 4
            m.quad(c[i], c[j], c[4 + j], c[4 + i], cor, e)
        m.quad(*c[:4], cor, e); m.quad(*c[4:], cor, e)

    # tapete
    for u0, u1, v, y, cor in ((-.3, 3.3, 1.0, .026, OURO), (-.22, 3.22, .92, .030, 0x33305e), (-.02, 3.02, .72, .034, 0x45427a)):
        m.quad(Q(u0, -v, y), Q(u1, -v, y), Q(u1, v, y), Q(u0, v, y), cor, 0.0)
    # perfil: encosto reclinado, assento e apoio das pernas levemente erguido
    perfil = ((.12, 1.34), (.95, .50), (2.05, .46), (2.95, .58))
    for v in (-.62, .62):
        for (u0, y0), (u1, y1) in zip(perfil, perfil[1:]):
            cil(m, Q(u0, v, y0), Q(u1, v, y1), .065, .065, 0x6a452c, 0.0, 8)
        for u, y in ((.95, .5), (2.75, .5)):                           # pés torneados
            cil(m, Q(u, v, 0), Q(u, v, y), .06, .085, 0x6a452c, 0.0, 8)
            cil(m, Q(u, v, 0), Q(u, v, .07), .09, .09, OURO, 0.0, 8)
            m.bola(*Q(u, v, y * .5), .095, 0x8a5c38, 0.0, 8, 5)
        cil(m, Q(.95, v, .5), Q(.25, v, 0), .055, .065, 0x6a452c, 0.0, 8)
        # braço
        cil(m, Q(.62, v * 1.12, .86), Q(1.65, v * 1.12, .82), .07, .07, 0x96663e, 0.0, 8)
        cil(m, Q(1.55, v * 1.12, .82), Q(1.55, v, .48), .045, .045, 0x6a452c, 0.0, 6)
        cil(m, Q(.62, v * 1.12, .86), Q(.62, v, .8), .045, .045, 0x6a452c, 0.0, 6)
        m.bola(*Q(1.68, v * 1.12, .82), .085, OURO_C, 0.0, 8, 5)
        for (u0, y0), (u1, y1) in zip(perfil, perfil[1:]):             # vivo dourado do colchão
            cil(m, Q(u0, v * .9, y0 + .19), Q(u1, v * .9, y1 + .19), .022, .022, OURO_C, 0.0, 5)
    for (u0, y0), (u1, y1) in zip(perfil, perfil[1:]):
        n = 3
        for i in range(n):                                             # gomos do colchão
            a, b = i / n, (i + .94) / n
            bloco(u0 + (u1 - u0) * a, y0 + (y1 - y0) * a + .03, u0 + (u1 - u0) * b, y0 + (y1 - y0) * b + .03, -.56, .56, .15,
                  (0x4a5c99, 0x435490, 0x5266a4)[i])

            for v in (-.28, .28):
                f = (a + b) / 2
                m.bola(*Q(u0 + (u1 - u0) * f, v, y0 + (y1 - y0) * f + .185), .028, OURO_C, 0.0, 6, 4)
    cil(m, Q(.2, -.5, 1.52), Q(.2, .5, 1.52), .16, .16, 0xefe6d2, 0.0, 14)           # rolo do pescoço
    for v in (-.5, .5):
        m.bola(*Q(.2, v, 1.52), .16, 0xe2d6bc, 0.0, 12, 8)
    bloco(.45, 1.14, .82, .77, -.36, .36, .14, 0xf3e3ea)                              # almofada
    # manta dobrada no apoio das pernas, caindo dos lados
    bloco(2.2, .66, 2.75, .74, -.6, .6, .05, manta)
    for v in (-.66, .6):
        bloco(2.2, .36, 2.75, .44, v, v + .06, .36, manta)
    for u in (2.32, 2.62):
        bloco(u, .72 + (u - 2.32) * .14, u + .05, .73 + (u - 2.32) * .14, -.6, .6, .012, PALIDA)
    for u in (.55, 1.05, 1.55, 2.05, 2.55):
        x, _, z = Q(u, 0, 0)
        col(x - .5, x + .5, z - .5, z + .5, Y, Y + .5)


def mesinha(m, P, s_, d, col, Y):
    """mesa redonda com lampião, bule e duas xícaras"""
    from praca import cil
    x, _, z = P(s_, d, Y)
    for y0, y1, r0, r1, cor in ((0, .06, .34, .3, ESCURA), (.06, .62, .07, .05, OURO), (.62, .68, .46, .48, 0x96663e), (.68, .695, .42, .42, PALIDA)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0.0, 16)
    for y0, y1, r0, r1, cor in ((.69, .73, .1, .1, OURO), (.73, .95, .075, .09, LUZ), (.95, 1.08, .13, .0, OURO)):
        cil(m, (x - .17, Y + y0, z), (x - .17, Y + y1, z), r0, r1, cor, .93 if cor == LUZ else 0.0, 10)
    m.bola(x + .13, Y + .8, z + .06, .12, 0xf2a9c4, 0.0, 12, 8)
    cil(m, (x + .2, Y + .8, z + .06), (x + .33, Y + .89, z + .06), .035, .02, 0xf2a9c4, 0.0, 6)
    m.bola(x + .13, Y + .93, z + .06, .035, OURO_C, 0.0, 6, 4)
    for dx, dz in ((.02, -.24), (.24, -.14)):
        cil(m, (x + dx, Y + .695, z + dz), (x + dx, Y + .79, z + dz), .045, .065, PALIDA, 0.0, 10)
    col(x - .4, x + .4, z - .4, z + .4, Y, Y + .7)



def construir(m, I, luz, col, plats):
    import cercas_plataforma as CP
    from praca import cil
    A0, A1 = limites()
    cache = {}

    def borda(a):
        k = round(a, 3)
        if k not in cache: cache[k] = I._borda2(math.radians(a))
        return cache[k]

    def ang(s): return A0 + (A1 - A0) * s

    def larg(s): return 1.8 + 4.3 * max(0.0, math.sin(math.pi * min(1.0, max(0.0, s)))) ** 0.65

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
    medalhao(m, P, larg)

    # ---------- borda da laje: concreto claro, continuando o arremate da cornija ----------
    def parede(s0, d0, s1, d1, y0, y1, cor, e=PEDRA):
        m.quad(P(s0, d0, y0), P(s1, d1, y0), P(s1, d1, y1), P(s0, d0, y1), cor, e)
    for i in range(N):
        s0, s1 = i / N, (i + 1) / N
        for y0, y1, fora in ((17.42, 17.70, .04), (17.70, H + .012, .08)):
            parede(s0, larg(s0) + fora, s1, larg(s1) + fora, y0, y1, PALIDA)
            for y in (y0, y1):
                m.quad(P(s0, larg(s0) - .2, y), P(s0, larg(s0) + fora, y), P(s1, larg(s1) + fora, y), P(s1, larg(s1) - .2, y), PALIDA, PEDRA)
        m.quad(P(s0, -.1, 17.43), P(s0, larg(s0), 17.43), P(s1, larg(s1), 17.43), P(s1, -.1, 17.43), CLARA, PEDRA)
    for s in (0.0, 1.0):
        parede(s, -.1, s, larg(s), 17.42, H + .012, PALIDA)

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
        CP._pillar(m, x, Y, z, I._cor_cerca, PEDRA, I.CERCA_BASE, I.CERCA_BASE, I.CERCA_PEDRAS[1], rot=math.radians(ang(s)))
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

    # ---------- duas espreguiçadeiras grandes, tapetes e mesinhas ----------
    for s_, lado_mesa, manta in ((.305, -1, 0xc97b9b), (.695, 1, 0x8f7ac4)):
        espreguicadeira(m, P, ang, s_, larg(s_), manta, col, Y)

        mesinha(m, P, s_ + lado_mesa * .085, 2.0, col, Y)
    # cordões de luzinhas por baixo do corrimão
    for i in range(96):
        s_ = (i + .5) / 96
        x, _, z = P(s_, larg(s_) - .2, Y)
        cair = .13 * math.sin(math.pi * ((i % 8) + .5) / 8)
        m.bola(x, Y + .9 - cair, z, .04, (0xffd98a, 0xffc4e4, 0xbfe8ff)[i % 3], .93, 6, 4)

    # ---------- dois vasos floridos nos cantos ----------
    for s, flor in ((.09, ROSA), (.91, LILAS)):
        x, _, z = P(s, .75, Y)
        cil(m, (x, Y, z), (x, Y + .55, z), .28, .42, CLARA, PEDRA, 12)
        cil(m, (x, Y + .52, z), (x, Y + .6, z), .46, .46, OURO, 0.0, 12)
        m.bola(x, Y + .78, z, .38, FOLHA, 0.0, 10, 6)
        for k in range(46):
            a = k * 2.4; r = .06 + .36 * ((k * 5) % 11) / 10
            m.bola(x + r * math.cos(a), Y + .84 + .28 * (1 - r / .4) + .05 * (k % 3), z + r * math.sin(a), .085, (flor, 0xfff6fa, flor)[k % 3], 0.2, 7, 4)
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
