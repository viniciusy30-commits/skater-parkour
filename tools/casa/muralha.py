"""Muralha de pedra natural em volta da ilha, com o portal encaixado num grande aro entalhado."""
import math, random
import numpy as np
import ilha_rio as IR
import trilha_ilha as TI

A0, A1, NA, NV = 150.0, 390.0, 170, 12
CORES = (0x8b9db3, 0x9aacc0, 0x7d8fa6, 0xa9b9ca, 0x6f8198, 0xb3b9b4)


def construir(G):
    m, col, cristal = G['mundo'], G['col_ext'], G['cristal']
    R = random.Random(909)
    px, pz, py = IR.PORT['x'], IR.PORT['z'], IR.PORT['y']
    cx, cz = IR.C0
    colunas, hs = [], []
    for i in range(NA + 1):
        t = i / NA; th = math.radians(A0 + (A1 - A0) * t)
        c, s = math.cos(th), math.sin(th)
        raio = float(IR.raio(th))
        r = raio - 2.6 + .5 * math.sin(i * .37) + R.uniform(-.35, .35)
        fora = raio + 1.8 + R.uniform(-.4, .6)
        if s < -.7:                                   # ao norte avança até atrás do portal
            z_face = pz - .75
            if abs(cx + r * c - px) < 8.0 and cz + r * s < z_face: r = (z_face - cz) / s
        while TI.dist(cx + r * c, cz + r * s) < 2.3 and r < raio + .6: r += .3
        pilar = 1.0 if (i // 5) % 2 else 0.0           # contrafortes: avanços e recuos
        h = 4.5 + 13.5 * IR.suave(min(t, 1 - t) / .32) + 2.2 * pilar + 1.3 * math.sin(i * .23) + R.uniform(-.7, .9)
        niveis = []
        for k in range(NV + 1):
            v = k / NV
            rr = r + 1.9 * v ** 1.5 + .55 * (k % 3 == 0) - .7 * pilar * (1 - v) + R.uniform(-.38, .38)
            if abs(cx + r * c - px) < 6.5 and s < -.7: rr = r + R.uniform(-.1, .1)      # nicho liso do portal
            y = -.4 + (h + .4) * v + (R.uniform(-.35, .35) if 0 < k < NV else 0)
            niveis.append((cx + rr * c, y, cz + rr * s))
        topo = (cx + max(fora, r + 3.0) * c, h - R.uniform(.3, 1.2), cz + max(fora, r + 3.0) * s)
        base = (topo[0], -3.0, topo[2])
        colunas.append(niveis + [topo, base]); hs.append((r, c, s, h))
    for i in range(NA):
        a, b = colunas[i], colunas[i + 1]
        for k in range(len(a) - 1):
            cor = IR.mulc(CORES[(k // 2 + (i // 7) % 2) % len(CORES)], R.uniform(.86, 1.1))
            if k == NV: cor = IR.mulc(R.choice((0x6fae45, 0x86c04a, 0x5da046)), R.uniform(.9, 1.08))   # capa de grama
            elif k < NV and R.random() < .07: cor = IR.mulc(0x5f9a48, R.uniform(.9, 1.15))              # musgo
            m.tri(a[k], b[k], b[k + 1], cor, IR.ROCHA); m.tri(a[k], b[k + 1], a[k + 1], IR.mulc(cor, .93), IR.ROCHA)
    for e in (colunas[0], colunas[-1]):                # tampas das pontas
        for k in range(len(e) - 1): m.tri(e[-1], e[k], e[k + 1], CORES[2], IR.ROCHA)
    for i, (r, c, s, h) in enumerate(hs):
        col(cx + (r + 1.0) * c, cz + (r + 1.0) * s, .85, ytopo=h)
        x, z = cx + (r - .35) * c, cz + (r - .35) * s
        if abs(x - px) < 8 and s < -.7 or TI.dist(x, z) < 2.6: continue
        if i % 4 == 0: IR.bloco(m, x, z, R.uniform(.5, 1.15), -.3, R.uniform(.5, 2.0), R.choice(CORES))
        if i % 9 == 3:                                  # hera pendurada
            y = h
            for j in range(R.randint(7, 13)):
                m.bola(x + c * .9 + R.uniform(-.2, .2), y - j * .55, z + s * .9 + R.uniform(-.2, .2), .28, R.choice((0x4f9a44, 0x6fb852)), 0, 5, 3)
        if i % 23 == 11: cristal(x, .5, z, .9, 0x80e8ff)

    def pedra(q, z0, z1, cor):                          # peça entalhada: quadrilátero em (x, y) com espessura
        f = [(x, y, z1) for x, y in q]; t = [(x, y, z0) for x, y in q]
        for tri in ((0, 1, 2), (0, 2, 3)): m.tri(*[f[k] for k in tri], cor, IR.ROCHA)
        for k in range(4):
            j = (k + 1) % 4
            m.tri(t[k], t[j], f[j], IR.mulc(cor, .72), IR.ROCHA); m.tri(t[k], f[j], f[k], IR.mulc(cor, .72), IR.ROCHA)

    def aro(r0, r1, n, z0, z1, cores, ini=-38.0, fim=218.0, folga=.8):
        for i in range(n):
            a = math.radians(ini + (fim - ini) * i / n); b = math.radians(ini + (fim - ini) * i / n + folga * (fim - ini) / n * 1.15)
            P = lambda rr, g: (px + rr * math.cos(g), py + rr * math.sin(g))
            pedra([P(r0, a), P(r1, a), P(r1, b), P(r0, b)], z0, z1, cores[i % len(cores)])

    aro(3.75, 4.25, 36, pz - .7, pz + .75, (0xd9b867, 0xc9a552))              # filete dourado
    aro(4.3, 5.7, 17, pz - .8, pz + .55, (0x56718c, 0x688099))                # grandes aduelas
    aro(5.8, 6.25, 30, pz - .8, pz + .9, (0xb9c8d6, 0xa5b6c6))                # moldura de fora
    for g in (-20, 25, 90, 155, 200):                                          # joias
        a = math.radians(g)
        cristal(px + 5.0 * math.cos(a), py + 5.0 * math.sin(a), pz + .65, 1.3 if g == 90 else .8, 0x70f0ff)
    for s in (-1, 1):
        for i, (w, y0, y1) in enumerate(((1.5, -.6, 1.2), (1.0, 1.2, 8.0), (1.35, 8.0, 8.9))):   # colunas que sustentam o aro
            x = px + s * 5.3
            pedra([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y1), (x - w / 2, y1)], pz - .8, pz + .5 + .1 * (i != 1), (0x7a8fa6, 0x93a8bd, 0xb9c8d6)[i])
    pedra([(px - .8, py + 5.6), (px + .8, py + 5.6), (px + 1.2, py + 7.6), (px - 1.2, py + 7.6)], pz - .8, pz + 1.1, 0xd9b867)   # fecho
    cristal(px, py + 8.4, pz + .2, 1.6, 0xa8f8ff)
