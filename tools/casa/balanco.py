# -*- coding: utf-8 -*-
"""Cantinho do balanço: balanço de dois lugares com arco de flores, virado para a cerejeira (+x),
e pedras soltas da varanda até o piquenique. Sorteio próprio, para não embaralhar o resto do quintal."""
import math, random
import caminho as C

X, Z = -0.6, -8.8                 # centro do balanço
PASSOS = [(-5.1, -3.9), (-4.0, -5.2), (-2.6, -6.4), (-1.0, -6.6), (.7, -6.5), (2.2, -6.0), (3.6, -5.4), (4.5, -5.1)]
ESCURA, CLARA, CORDA = 0x8a5a3c, 0xc9925f, 0xe8d8b0
ROSAS = (0xff8fb4, 0xffd0e0, 0xfff6f0, 0xc9a2ff, 0xf58ab5)


def construir(m, I, y, col):
    r = random.Random(511)

    def flor(x, h, z, t, cor):
        for j in range(5):
            a = j * math.tau / 5 + x
            p = lambda b: (x + math.cos(b) * t, h, z + math.sin(b) * t)
            m.tri((x, h + .03, z), p(a + .55), p(a - .55), cor)
            m.tri((x + .03, h, z), (x, h + math.cos(a + .55) * t, z + math.sin(a + .55) * t),
                  (x, h + math.cos(a - .55) * t, z + math.sin(a - .55) * t), cor)     # face virada para a árvore
        m.bola(x, h + .03, z, t * .3, 0xffd86b, .3, 5, 3)

    # pórtico: dois cavaletes em A e a trave
    for lado in (-1, 1):
        zz = Z + lado * 1.55
        for dx in (-.75, .75):
            I.viga(m, (X + dx, y, zz), (X, y + 3.0, zz), .18, .18, ESCURA)
        I.viga(m, (X - .42, y + 1.3, zz), (X + .42, y + 1.3, zz), .1, .1, ESCURA)
        col(X, zz, .42, ytopo=y + 3.0)
    I.viga(m, (X, y + 3.0, Z - 1.75), (X, y + 3.0, Z + 1.75), .2, .2, ESCURA)

    # banco de dois lugares: assento em ripas, encosto, braços e cordas
    for i in range(4):
        m.caixa(X - .27 + i * .19, y + .66, Z, .16, .08, 2.1, CLARA)
    for i in range(3):
        m.caixa(X - .42 - i * .045, y + .92 + i * .2, Z, .07, .15, 2.1, CLARA)
    for lado in (-1, 1):
        zz = Z + lado * 1.05
        m.caixa(X - .02, y + .96, zz, .8, .07, .12, ESCURA)
        m.caixa(X + .33, y + .82, zz, .08, .25, .08, ESCURA)
        for dx in (-.4, .33):
            I.viga(m, (X + dx, y + .68, zz), (X, y + 3.0, zz), .045, .045, CORDA)
    for dz, cor in ((-.55, 0xff9ab8), (.55, 0xc9a2ff)):      # almofadas
        m.bola(X - .28, y + .92, Z + dz, .34, cor, 0, 10, 6, .75)

    # arco de flores por cima, de um pé ao outro
    N = 46
    pts = [(X, y + 2.55 + 1.35 * math.sin(math.pi * i / N), Z - 1.75 * math.cos(math.pi * i / N)) for i in range(N + 1)]
    pts = [(X, y + .1, Z - 1.75)] + pts + [(X, y + .1, Z + 1.75)]
    for a, b in zip(pts, pts[1:]):
        I.viga(m, a, b, .07, .07, 0x3f8a46)
        n = max(2, int(math.dist(a, b) / .07))
        for k in range(n):
            f = k / n
            px, py, pz = (a[i] + (b[i] - a[i]) * f for i in range(3))
            px += r.uniform(-.2, .2); py += r.uniform(-.14, .14); pz += r.uniform(-.14, .14)
            if r.random() < .38:
                flor(px + .06, max(y + .12, py), pz, r.uniform(.09, .15), r.choice(ROSAS))
            else:
                m.bola(px, max(y + .1, py), pz, r.uniform(.07, .12), r.choice((0x4f9e48, 0x62b354, 0x3f8a46)), 0, 5, 3, .7)

    # duas lanterninhas na trave
    for lado in (-1, 1):
        zz = Z + lado * 1.35
        m.caixa(X + .1, y + 2.78, zz, .02, .34, .02, ESCURA)
        m.bola(X + .1, y + 2.52, zz, .13, 0xffd98a, .9, 8, 5, 1.2)

    # flores ao pé dos cavaletes
    for lado in (-1, 1):
        for _ in range(26):
            px, pz = X + r.uniform(-.9, .9), Z + lado * r.uniform(1.75, 2.35)
            h = y + r.uniform(.12, .34)
            m.caixa(px, (y + h) / 2, pz, .016, h - y, .016, 0x4f9e48)
            flor(px, h, pz, r.uniform(.07, .11), r.choice(ROSAS))

    # pedras soltas da varanda ao piquenique
    dist = [math.dist(a, b) for a, b in zip(PASSOS, PASSOS[1:])]
    total, s = sum(dist), 0.0
    protegidos = [(X, Z + d, 1.5) for d in (-1.2, 0, 1.2)]
    while s <= total:
        u, i = s, 0
        while i < len(dist) - 1 and u > dist[i]:
            u -= dist[i]; i += 1
        a, b, f = PASSOS[i], PASSOS[i + 1], min(1.0, u / dist[i])
        cx, cz = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        giro = r.uniform(0, 1.5)
        q = [(cx + (k := r.uniform(.34, .46)) * math.cos(giro + j * math.pi / 2), cz + k * math.sin(giro + j * math.pi / 2)) for j in range(4)]
        C._laje(m, I, q, y + .004, .05, I.mulc(r.choice(I.PEDRAS), r.uniform(1.0, 1.12)), I.PEDRA)
        protegidos.append((cx, cz, .6))
        s += .95
    return protegidos
