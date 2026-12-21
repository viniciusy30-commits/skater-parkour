# -*- coding: utf-8 -*-
"""Galho baixo da cerejeira com o balanço de dois lugares, mais os detalhes da árvore."""
import math, random

CX, CZ = 6.0, -11.8                        # centro do balanço
DX, DZ = -.80, -.60                        # sentido do galho (e da largura do banco)
FX, FZ = -.60, .80                         # frente do banco (virado para o caminho)
AREA = [(CX, CZ, 1.6)]                     # sem tufos de grama embaixo
ESCURA, CLARA, CORDA = 0x8a5a3c, 0xc9925f, 0xe8d8b0
ROSAS = (0xff8fb4, 0xffd0e0, 0xfff6f0, 0xc9a2ff, 0xf58ab5)
CASCAS = (0x6e4a3c, 0x7d5647, 0x5f4034)


def galho_e_balanco(m, I, y, tubo, bez, tufo, pontas, escala, bx, bz, tons):
    r = random.Random(512)

    def P(lat, h, fr=0.0):                  # ponto no referencial do balanço
        return (CX + DX * lat + FX * fr, y + h, CZ + DZ * lat + FZ * fr)

    def flor(p, t, cor):
        x, h, z = p
        for j in range(5):
            a = j * math.tau / 5 + x * 3
            q = lambda b: (x + math.cos(b) * t, h, z + math.sin(b) * t)
            m.tri((x, h + .04, z), q(a + .55), q(a - .55), cor)
        m.bola(x, h + .04, z, t * .32, 0xffd86b, .3, 5, 3)

    # galho grande: sai do tronco, passa por cima do balanço e termina num tufo florido
    galho = bez((bx - .5, y + 5.2, bz - .3), (bx - 2.6, y + 6.9, bz - 1.6), P(-.3, 5.35), P(2.3, 5.7), 22)
    tubo(galho, [.72 - .56 * i / 22 for i in range(23)], CASCAS[0], 10)
    for k, fim in ((8, (-1.2, 7.4, -.9)), (14, (.6, 7.3, 1.3)), (19, (3.3, 7.0, -.5))):     # ramificações
        o, f = galho[k], P(*fim)
        tubo(bez(o, (o[0], o[1] + .9, o[2]), (f[0], f[1] - .7, f[2]), f, 8), [.24 - .024 * j for j in range(9)], CASCAS[1], 6)
        tufo(f[0], f[1] + .4, f[2], r.uniform(.9, 1.15), r.choice(tons))
    fim = galho[-1]
    tufo(fim[0], fim[1] + .35, fim[2], .95, r.choice(tons))

    # gravetos em todos os galhos da copa e brotos nas pontas
    for p in pontas[1:]:
        p = escala(p)
        for _ in range(3):
            a = r.uniform(0, math.tau)
            f = (p[0] + 1.5 * math.cos(a), p[1] + r.uniform(-.9, .5), p[2] + 1.5 * math.sin(a))
            tubo(bez(p, (p[0], p[1] + .4, p[2]), (f[0], f[1] + .4, f[2]), f, 5), [.13, .11, .09, .07, .05, .025], CASCAS[2], 5)
            for _ in range(5):
                flor((f[0] + r.uniform(-.3, .3), f[1] + r.uniform(-.25, .2), f[2] + r.uniform(-.3, .3)), r.uniform(.12, .2), r.choice(tons))

    # tronco: nós na casca, oco com brilho e trepadeira florida em espiral
    for _ in range(26):
        a, h = r.uniform(0, math.tau), r.uniform(.5, 4.6)
        rr = 1.9 - .16 * h
        m.bola(bx - .1 * h + rr * math.cos(a), y + h, bz + rr * math.sin(a), r.uniform(.14, .28), r.choice(CASCAS), 0, 7, 4, 1.4)
    for i in range(170):
        f = i / 170
        a, h = 1.6 + f * math.tau * 2.2, .3 + 4.6 * f
        rr = 2.12 - .17 * h
        x, z = bx - .1 * h + rr * math.cos(a), bz + rr * math.sin(a)
        m.bola(x, y + h + r.uniform(-.1, .1), z, r.uniform(.08, .14), r.choice((0x4f9e48, 0x62b354, 0x3f8a46)), 0, 5, 3, .7)
        if i % 4 == 0: flor((x + .1 * math.cos(a), y + h + .06, z + .1 * math.sin(a)), r.uniform(.11, .16), r.choice(ROSAS))
    # cogumelos entre as raízes
    for _ in range(22):
        a, d = r.uniform(0, math.tau), r.uniform(2.6, 3.9)
        x, z, h = bx + d * math.cos(a), bz + d * math.sin(a), r.uniform(.12, .3)
        m.torno(x, y, z, [(h * .2, 0), (h * .16, h)], 0xfff1e0, 0, 6)
        m.torno(x, y + h, z, [(h * .6, 0), (h * .4, h * .3), (0, h * .45)], r.choice((0xf58ab5, 0xc9a2ff, 0xff9ab8)), .25, 9)

    # balanço: cordas até o galho, assento em ripas, encosto, braços e almofadas
    for lado in (-1.05, 1.05):
        topo = min(galho, key=lambda p: math.hypot(p[0] - P(lado, 0)[0], p[2] - P(lado, 0)[2]))
        for fr in (-.38, .32):
            I.viga(m, P(lado, .68, fr), topo, .05, .05, CORDA)
        m.torno(topo[0], topo[1] - .32, topo[2], [(.46, 0), (.48, .3), (.46, .6)], CORDA, 0, 10)      # amarração no galho
        for i in range(34):                                                                            # florzinhas subindo na corda
            f = i / 34
            a_ = P(lado, .68, .32)
            q = tuple(a_[k] + (topo[k] - a_[k]) * f for k in range(3))
            m.bola(q[0] + r.uniform(-.07, .07), q[1], q[2] + r.uniform(-.07, .07), .065, 0x4f9e48, 0, 5, 3)
            if i % 3 == 0: flor((q[0], q[1] + .04, q[2]), r.uniform(.09, .13), r.choice(ROSAS))
        I.viga(m, P(lado, 1.02, -.42), P(lado, 1.02, .36), .12, .08, ESCURA)
        I.viga(m, P(lado, .68, .3), P(lado, 1.02, .3), .08, .08, ESCURA)
    for i in range(4):
        fr = -.28 + i * .19
        I.viga(m, P(-1.1, .66, fr), P(1.1, .66, fr), .16, .08, CLARA)
    for i in range(3):
        I.viga(m, P(-1.05, .94 + i * .2, -.4 - i * .05), P(1.05, .94 + i * .2, -.4 - i * .05), .07, .15, CLARA)
    for lat, cor in ((-.55, 0xff9ab8), (.55, 0xc9a2ff)):
        p = P(lat, .93, -.2)
        m.bola(p[0], p[1], p[2], .34, cor, 0, 10, 6, .75)
