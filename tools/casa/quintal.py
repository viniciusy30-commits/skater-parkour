# -*- coding: utf-8 -*-
"""Quintal do casal na plataforma da casa: gramado, caminho, cerejeira com banco, laguinho,
piquenique, fogueira, varal de luzes, canteiros e musgo/cristais no paredão."""
import math, random
import ilha_nova as I
import lar_moveis as LM

PI = math.pi
CASA_BOX = (-25.0, -6.3, -13.0, 5.0)
FOLHAS = (0x4f9e48, 0x62b354, 0x3f8a46)
FLORES = (0xff8fb4, 0xffd0e0, 0xfff6f0, 0xc9a2ff)
MADEIRA, CASCA = 0xc9925f, 0x6e4a3c


def construir(m, bri, col, segs):
    y, r = I.BASE, random.Random(2026)
    import biblioteca as B
    AX, AZ = 15.0, -12.0                  # centro da clareira da cerejeira grande
    bib = B.caminhos(I)[1]                # mesma curva que a biblioteca usa: chega na porta de cima
    terr = I._caminho_terraco()           # topo da escada -> porta da casa
    ring = [(AX + 6.3 * math.cos(i * PI / 12), AZ + 6.3 * math.sin(i * PI / 12)) for i in range(25)]
    caminhos = [bib, terr, ring, [(-6.4, -2), (-4, 3)],
                [(-6.4, -4), (-2, -4.3), (3, -5.5), (8, -6.5), (10.2, -8.6)],
                [(3, -5.5), (3, -10), (2, -14.5)],
                [(3, -5.5), (4, -1), (6, 2)],
                [(-2, -4.3), (-2.5, 1), (-2, 6)]]
    pts = []
    for c in caminhos:
        for a, b in zip(c, c[1:]):
            n = int(math.dist(a, b) / .62) + 1
            pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]

    def livre(x, z, f=0.0, cam=0.0):
        x0, x1, z0, z1 = CASA_BOX
        if x0 - f < x < x1 + f and z0 - f < z < z1 + f: return False
        if any(I.nivel(x + a, z + b) != 1 for a, b in ((0, 0), (f + .6, 0), (-f - .6, 0), (0, f + .6), (0, -f - .6))): return False
        return not cam or all(math.hypot(x - a, z - b) > cam for a, b in pts)


    def disco(x, z, rx, rz, h, cor, e=0.0, n=18):
        for i in range(n):
            a, b = i * 2 * PI / n, (i + 1) * 2 * PI / n
            m.tri((x, y + h, z), (x + math.cos(b) * rx, y + h, z + math.sin(b) * rz),
                  (x + math.cos(a) * rx, y + h, z + math.sin(a) * rz), cor, e)

    def flor(x, h, z, t=.09):
        m.bola(x, h, z, t, r.choice(FLORES), .25, 6, 4, .6)

    def moita(x, z, t):
        m.bola(x, y + t * .55, z, t, r.choice(FOLHAS), 0, 8, 5, .75)
        for _ in range(7):
            a = r.uniform(0, 6.28)
            flor(x + math.cos(a) * t * .7, y + t * r.uniform(.75, 1.15), z + math.sin(a) * t * .7)

    # caminho: lajes em três fileiras + seixos na borda
    ant = None
    for x, z in pts:
        if ant and math.dist(ant, (x, z)) > .05:
            dx, dz = x - ant[0], z - ant[1]; l = math.hypot(dx, dz); nx, nz = -dz / l, dx / l
            if I.nivel(x, z) == 1:
                for o in (-.66, 0, .66):
                    disco(x + nx * o + r.uniform(-.07, .07), z + nz * o + r.uniform(-.07, .07), r.uniform(.33, .43), r.uniform(.33, .43),
                          .022 + r.uniform(0, .012), r.choice((0xd9d0bc, 0xcbc2b0, 0xe4dccb, 0xd2c4b4)), 0, 7)
                for o in (-1.15, 1.15):
                    m.bola(x + nx * o, y + .04, z + nz * o, r.uniform(.09, .16), r.choice((0x9a9aa4, 0x83838f, 0xb4ada0)), 0, 6, 4, .6)
        ant = (x, z)

    def cerejeira(x, z, k):
        m.torno(x, y, z, [(.55 * k, 0), (.3 * k, .7 * k), (.24 * k, 2.6 * k), (0, 2.8 * k)], CASCA, 0, 9)
        for a in range(5):
            g = a * 1.256 + .4
            I.viga(m, (x, y + 2.0 * k, z), (x + math.cos(g) * 1.7 * k, y + 3.5 * k, z + math.sin(g) * 1.7 * k), .16 * k, .16 * k, CASCA)
        for i in range(int(46 * k)):
            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 2.6 * k
            m.bola(x + math.cos(a) * d, y + (3.5 + r.uniform(-.3, 1.3) * (1 - d / (3.4 * k))) * k, z + math.sin(a) * d,
                   r.uniform(.45, .75) * k, r.choice((0xffb0cc, 0xffc8dc, 0xff9cc0, 0xffdbe8)), .12, 8, 5, .75)
        for i in range(int(110 * k)):

            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 3.2 * k
            disco(x + math.cos(a) * d, z + math.sin(a) * d, .08, .06, .04, 0xffc0d4, .15, 5)
        col(x, z, .4 * k, ytopo=y + 3 * k)

    if livre(-28, -6, .5): cerejeira(-28, -6, .7)

    def tubo(p, rr, cor, n=10):
        aneis = []
        for i, c in enumerate(p):
            a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
            t = [b[k] - a[k] for k in range(3)]; l = math.hypot(*t); t = [v / l for v in t]
            u = (-t[1], t[0], 0.0); l = math.hypot(*u) or 1; u = [v / l for v in u]
            w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
            aneis.append([tuple(c[k] + rr[i] * (u[k] * math.cos(j * 2 * PI / n) + w[k] * math.sin(j * 2 * PI / n)) for k in range(3)) for j in range(n)])
        for A, B_ in zip(aneis, aneis[1:]):
            for j in range(n):
                m.quad(A[j], A[(j + 1) % n], B_[(j + 1) % n], B_[j], (CASCA, 0x7d5647, 0x5f4034)[j % 3])

    def bez(a, b, c, d, n=14):
        return [tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t ** 3 * d[k] for k in range(3))
                for t in (i / n for i in range(n + 1))]

    # sombra macia no gramado
    for rr, c, h in ((5.6, 0x5b9a45, .008), (4.0, 0x508c40, .011)):
        disco(AX - .8, AZ - .2, rr, rr * .9, h, c, 0, 36)
    # tronco curvado: nasce a leste, faz um S e se debruça sobre o piquenique
    bx, bz = AX + 2.8, AZ + .8
    tronco = bez((bx, y, bz), (bx + 2.0, y + 2.6, bz + .2), (bx - .4, y + 4.4, bz - .4), (AX - .8, y + 5.0, AZ - .2), 18)
    tubo(tronco, [.95 - .65 * (i / 18) ** .7 for i in range(19)], CASCA, 12)
    for i in range(7):                    # raízes
        a = i * 2 * PI / 7 + .3
        tubo(bez((bx, y + .7, bz), (bx + .7 * math.cos(a), y + .2, bz + .7 * math.sin(a)), (bx + 1.2 * math.cos(a), y + .15, bz + 1.2 * math.sin(a)),
                 (bx + 1.9 * math.cos(a), y, bz + 1.9 * math.sin(a)), 6), [.3, .25, .2, .16, .11, .07, .03], CASCA, 6)
    pontas = [(AX - 4.6, y + 5.0, AZ - 1.0), (AX - 2.6, y + 5.6, AZ - 3.8), (AX - 2.4, y + 5.7, AZ + 3.2), (AX + .8, y + 6.6, AZ - 1.8),
              (AX + 2.8, y + 5.8, AZ + 2.4), (AX - .6, y + 7.0, AZ + .6), (AX + 3.8, y + 5.4, AZ - 2.0)]
    for i, p in enumerate(pontas):
        o = tronco[9 + (i * 3) % 9]
        tubo(bez(o, (o[0], o[1] + 1.2, o[2]), ((o[0] + p[0]) / 2, p[1] + .4, (o[2] + p[2]) / 2), p, 8), [.24 - .022 * j for j in range(9)], CASCA, 7)
    for p in pontas + [(AX - .8, y + 5.6, AZ - .2)]:
        for i in range(24):               # cachos de flor
            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 2.1
            m.bola(p[0] + math.cos(a) * d, p[1] + r.uniform(-.25, 1.0) * (1 - d / 3), p[2] + math.sin(a) * d, r.uniform(.34, .62),
                   r.choice((0xffb0cc, 0xffc8dc, 0xff9cc0, 0xffdbe8, 0xf58ab5)), .12, 8, 5, .72)
        for i in range(2):                # lanterninhas penduradas
            x, z = p[0] + r.uniform(-1.2, 1.2), p[2] + r.uniform(-1.2, 1.2); h = p[1] - r.uniform(.9, 1.6)
            I.viga(m, (x, p[1], z), (x, h, z), .02, .02, 0x4a3a30)
            m.bola(x, h - .1, z, .13, (0xffd98a, 0x9ff2ff)[i], .92, 7, 5, 1.25)
    col(bx + .4, bz, .9, ytopo=y + 4)
    LM.luz(AX - 1, y + 3.6, AZ)
    for i in range(420):                  # pétalas no chão e no ar
        a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 6.0
        disco(AX - .6 + math.cos(a) * d, AZ + math.sin(a) * d, .085, .06, .05 if i % 9 else r.uniform(.8, 4.2), 0xffc0d4, .2, 5)

    # campo florido em volta da clareira
    def haste(x, z, h):
        I.viga(m, (x, y, z), (x, y + h, z), .025, .025, 0x3f8a46)

    n = 0
    while n < 620:
        a, d = r.uniform(0, 6.28), r.uniform(5.0, 11.5)
        x, z = AX + math.cos(a) * d, AZ + math.sin(a) * d
        if not livre(x, z, .1, 1.35) or math.dist((x, z), (2, -17)) < 3.2: continue
        n += 1; h = r.uniform(.25, .55); t = n % 4
        haste(x, z, h)
        if t == 0:                        # tulipa
            m.torno(x, y + h, z, [(0, 0), (.11, .07), (.09, .2), (0, .14)], r.choice((0xff5f7e, 0xffc23d, 0xff8fb4)), .2, 6)
        elif t == 1:                      # margarida
            for k in range(6):
                b = k * PI / 3
                m.bola(x + .09 * math.cos(b), y + h, z + .09 * math.sin(b), .065, 0xfff6f0, .25, 5, 3, .4)
            m.bola(x, y + h + .02, z, .055, 0xffd23d, .35, 6, 4)
        elif t == 2:                      # lavanda
            for k in range(4):
                m.bola(x, y + h + k * .08, z, .075 - k * .012, 0xb18cff, .25, 6, 4)
        else:                             # matinho
            for k in range(6):
                m.tri((x - .04, y, z), (x + .04, y, z), (x + r.uniform(-.22, .22), y + r.uniform(.25, .55), z + r.uniform(-.22, .22)), r.choice(FOLHAS))
    for i in range(16):                   # borboletas e vaga-lumes
        a, d = r.uniform(0, 6.28), r.uniform(2.5, 9)
        x, z, h = AX + math.cos(a) * d, AZ + math.sin(a) * d, y + r.uniform(.9, 2.6)
        if i % 2:
            c = r.choice((0x8fd8ff, 0xffd36a, 0xc9a2ff))
            for s_ in (-1, 1):
                m.tri((x, h, z), (x + s_ * .24, h + .16, z + .1), (x + s_ * .2, h - .04, z - .14), c, .6)
        else: m.bola(x, h, z, .05, 0xeaff9a, .95, 6, 4)

    # banco para dois, na borda da clareira, olhando o céu
    bx, bz = AX - 1.0, AZ - 7.8
    m.caixa(bx, y + .5, bz, 1.9, .12, .65, MADEIRA)
    m.caixa(bx, y + .98, bz + .32, 1.9, .55, .1, MADEIRA)
    for sx in (-.85, .85):
        m.caixa(bx + sx, y + .25, bz, .12, .5, .55, CASCA)
        m.caixa(bx + sx, y + .72, bz + .3, .1, .9, .1, CASCA)
    for sx, c in ((-.45, 0xff9ab8), (.45, 0x8fd8ff)):
        m.caixa(bx + sx, y + .76, bz + .17, .55, .4, .18, c)
    col(bx, bz, .95, .4, ytopo=y + 1.3)

    # onde ficava a árvore perto da casa: balanço para dois num arco florido
    sx0, sz0 = 2.0, -17.0
    arco = [(sx0 + 1.9 * math.cos(i * PI / 16), y + 2.2 + 1.3 * math.sin(i * PI / 16), sz0) for i in range(17)]
    arco = [(sx0 + 1.9, y, sz0)] + arco + [(sx0 - 1.9, y, sz0)]
    tubo(arco, [.11] * len(arco), MADEIRA, 8)
    for i, p in enumerate(arco[1:-1] * 5):
        m.bola(p[0] + r.uniform(-.22, .22), p[1] + r.uniform(-.2, .22), p[2] + r.uniform(-.22, .22), r.uniform(.09, .2),
               r.choice(FOLHAS) if i % 2 else r.choice(FLORES), .15, 6, 4)
    for s_ in (-.85, .85):
        I.viga(m, (sx0 + s_, y + 3.25, sz0), (sx0 + s_, y + .65, sz0), .04, .04, 0xd8c49a)
        col(sx0 + s_ * 2.24, sz0, .16, ytopo=y + 3)
    m.caixa(sx0, y + .62, sz0, 1.9, .1, .6, MADEIRA)
    m.caixa(sx0, y + 1.02, sz0 + .28, 1.9, .45, .08, MADEIRA)
    for s_, c in ((-.45, 0xff9ab8), (.45, 0x8fd8ff)):
        m.caixa(sx0 + s_, y + .84, sz0 + .15, .5, .36, .16, c)
    col(sx0, sz0, .95, .32, ytopo=y + 1.2)
    for s_ in (-1, 1):                    # coração de cristal no alto do arco
        m.bola(sx0 + s_ * .14, y + 3.95, sz0, .19, 0xff6fa8, .9, 10, 6)
    m.torno(sx0, y + 3.55, sz0, [(0, 0), (.31, .38), (0, .38)], 0xff6fa8, .9, 10)

    # poço dos desejos
    wx, wz = -14.0, 10.0
    for k in range(3):
        for i in range(12):
            a = (i + .5 * (k % 2)) * PI / 6
            m.caixa(wx + .9 * math.cos(a), y + .14 + .28 * k, wz + .9 * math.sin(a), .48, .27, .3,
                    r.choice((0x9a9aa4, 0x83838f, 0xaaa8b0)), 0, a + PI / 2)
    disco(wx, wz, .8, .8, .55, 0x5fe8ff, .8, 24)
    for s_ in (-.95, .95):
        m.caixa(wx + s_, y + 1.2, wz, .14, 2.4, .14, CASCA)
    I.viga(m, (wx - .95, y + 1.95, wz), (wx + .95, y + 1.95, wz), .1, .1, MADEIRA)
    m.torno(wx, y + 2.3, wz, [(1.45, 0), (.7, .55), (0, .95)], 0x8a4a5a, 0, 12)
    m.torno(wx + .2, y + 1.35, wz, [(.14, 0), (.19, .26)], MADEIRA, 0, 9)
    I.viga(m, (wx + .2, y + 1.95, wz), (wx + .2, y + 1.6, wz), .02, .02, 0xd8c49a)
    col(wx, wz, 1.1, ytopo=y + 2.5)

    # tapetes de boas-vindas nas duas portas da biblioteca
    G = dict(zip("BEMVINDOSRAUZ-.", (
        "11110 10001 10001 11110 10001 10001 11110", "11111 10000 10000 11110 10000 10000 11111",
        "10001 11011 10101 10101 10001 10001 10001", "10001 10001 10001 10001 10001 01010 00100",
        "11111 00100 00100 00100 00100 00100 11111", "10001 11001 11001 10101 10011 10011 10001",
        "11110 10001 10001 10001 10001 10001 11110", "01110 10001 10001 10001 10001 10001 01110",
        "01111 10000 10000 01110 00001 00001 11110", "11110 10001 10001 11110 10100 10010 10001",
        "01110 10001 10001 11111 10001 10001 10001", "10001 10001 10001 10001 10001 10001 01110",
        "11111 00001 00010 00100 01000 10000 11111", "00000 00000 00000 11111 00000 00000 00000",
        "00000 00000 00000 00000 00000 00000 00100")))
    for p, texto in zip(reversed(B.portas()), ("BEM-VINDOS", "ERA UMA VEZ...")):
        d = (-p['ux'], -p['uz']); rt = (-d[1], d[0])
        cx, cz = p['x'] + p['ux'] * 2.55, p['z'] + p['uz'] * 2.55

        def plano(u0, u1, v0, v1, h, cor, e=0.0):
            q = [(cx + rt[0] * u + d[0] * v, p['y0'] + h, cz + rt[1] * u + d[1] * v)
                 for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
            m.quad(*q, cor, e)

        for mu, mv, c, h in ((2.25, 1.2, 0xd8a840, .07), (2.13, 1.08, 0x8e2f45, .075), (2.0, .95, 0xf0d9a8, .08), (1.95, .9, 0xa33a52, .085)):
            plano(-mu, mu, -mv, mv, h, c)
        t = min(.058, 3.7 / (6 * len(texto) - 1)); larg = (6 * len(texto) - 1) * t
        for k, ch in enumerate(texto):
            for lin, bits in enumerate(G.get(ch, "").split()):
                for col_, b in enumerate(bits):
                    if b == "1":
                        u = -larg / 2 + (6 * k + col_) * t; v = .55 - lin * t
                        plano(u, u + t, v - t, v, .092, 0xfff6e0, .35)
        for lin, bits in enumerate("0110110 1111111 1111111 0111110 0011100 0001000".split()):
            for col_, b in enumerate(bits):
                if b == "1":
                    u = (col_ - 3.5) * .08; v = -.15 - lin * .08
                    plano(u, u + .08, v - .08, v, .092, 0xff9ab8, .4)
        for i in range(30):               # franja
            v = -1.16 + i * .08
            for s_ in (-1, 1): plano(*sorted((s_ * 2.25, s_ * 2.45)), v, v + .035, .066, 0xf0d9a8)

    # laguinho com vitórias-régias e carpas
    lx, lz = 10.0, 4.5
    disco(lx, lz, 4.1, 3.0, .02, 0x8c8678, 0, 30)
    disco(lx, lz, 3.7, 2.6, .045, 0x3fb8d0, .35, 30)
    disco(lx - .5, lz + .2, 2.4, 1.6, .05, 0x2f98c4, .35, 24)
    for i in range(34):
        a = i * 2 * PI / 34
        m.bola(lx + math.cos(a) * 3.9, y + .08, lz + math.sin(a) * 2.8, r.uniform(.2, .34),
               r.choice((0x9a9aa4, 0x83838f, 0xaaa8b0)), 0, 7, 4, .6)
    for dx, dz in ((-2.2, .6), (-1.4, -1.2), (1.9, 1.1), (2.4, -.5), (.2, 1.6)):
        disco(lx + dx, lz + dz, .36, .33, .065, 0x4f9e48, 0, 10)
        flor(lx + dx, y + .12, lz + dz, .12)

    for dx, dz, a, c in ((-.8, .2, .5, 0xff8a28), (.9, -.7, 2.4, 0xfff0e0), (.6, .8, 4.0, 0xff5a3c)):
        disco(lx + dx, lz + dz, .3, .13, .07, c, .3, 9)
        disco(lx + dx - .34, lz + dz, .1, .14, .07, c, .3, 5)
    col(lx, lz, 3.7, 2.6, ytopo=y + .4)

    # piquenique
    px, pz = AX - 1.6, AZ - .5
    for i in range(6):
        for j in range(6):
            x, z = px - 1.5 + i * .5, pz - 1.5 + j * .5
            m.quad((x, y + .06, z), (x, y + .06, z + .5), (x + .5, y + .06, z + .5), (x + .5, y + .06, z),
                   0xe8546a if (i + j) % 2 else 0xfff1e6, 0)
    m.torno(px + .3, y + .06, pz, [(.3, 0), (.42, .36), (0, .34)], 0xa9713f, 0, 10)
    for i in range(9):
        a, b = i * PI / 9, (i + 1) * PI / 9
        I.viga(m, (px + .3 + math.cos(a) * .38, y + .4 + math.sin(a) * .35, pz),
               (px + .3 + math.cos(b) * .38, y + .4 + math.sin(b) * .35, pz), .06, .06, 0x8a5a30)
    for dx, dz, c in ((-.6, .3, 0xfff6f0), (-.6, -.4, 0x8fd8ff)):
        m.torno(px + dx, y + .06, pz + dz, [(.11, 0), (.13, .22), (0, .2)], c, .15, 10)
    for dx, dz, c in ((-.9, 1.0, 0xc9a2ff), (.9, .9, 0xff9ab8)):
        m.bola(px + dx, y + .17, pz + dz, .45, c, 0, 10, 6, .35)

    # fogueira com troncos para sentar
    fx, fz = -21.0, 11.0
    disco(fx, fz, 2.3, 2.3, .02, 0xb9ac90, 0, 24)
    for i in range(12):
        a = i * PI / 6
        m.bola(fx + math.cos(a) * .7, y + .1, fz + math.sin(a) * .7, .2, 0x83838f, 0, 7, 4, .7)
    for i in range(4):
        a = i * PI / 4
        I.viga(m, (fx - math.cos(a) * .55, y + .1, fz - math.sin(a) * .55), (fx + math.cos(a) * .2, y + .45, fz + math.sin(a) * .2), .13, .13, CASCA)
    for h, t, c in ((.35, .3, 0xff6a20), (.55, .22, 0xffa030), (.75, .13, 0xffe070)):

        m.torno(fx, y + h - .2, fz, [(0, 0), (t, .18), (0, .75)], c, .98, 9)
    for s in (-1.6, 1.6):
        I.viga(m, (fx + s, y + .28, fz - .9), (fx + s, y + .28, fz + .9), .42, .42, 0x8a5c42)
        col(fx + s, fz, .22, .9, ytopo=y + .6)
    col(fx, fz, .75, ytopo=y + 1)
    LM.luz(fx, y + 1.0, fz)

    # varal de lampadinhas sobre o caminho
    postes = [(-5.6, -6.2), (-.6, -2.4), (3.8, -7.4), (8.6, -3.0), (9.6, -6.2)]
    for x, z in postes:
        m.torno(x, y, z, [(.14, 0), (.09, .15), (.07, 2.9), (0, 3.0)], MADEIRA, 0, 8)
        m.bola(x, y + 3.05, z, .13, 0xffd98a, .9, 8, 5)
        col(x, z, .12, ytopo=y + 3)
    for a, b in zip(postes, postes[1:]):
        ant = None
        for i in range(13):
            t = i / 12
            p = (a[0] + (b[0] - a[0]) * t, y + 2.9 - math.sin(t * PI) * .5, a[1] + (b[1] - a[1]) * t)
            if ant: I.viga(m, ant, p, .025, .025, 0x4a3a30)
            m.bola(p[0], p[1] - .1, p[2], .085, (0xffe2a8, 0x9ff2ff)[i % 2], .92, 6, 4)
            ant = p
    LM.luz(3.8, y + 2.8, -7.4)

    # canteiros rente à casa e na borda, moitas, capim e florzinhas
    for z in [v * .9 for v in range(-13, 5)]:
        if abs(z + 4) > 1.8: moita(-5.6, z, r.uniform(.3, .46))
    feitas = n = 0
    while feitas < 130 and n < 6000:
        n += 1
        x, z = r.uniform(-34, 32), r.uniform(-27, 19)
        if livre(x, z, .2, 1.3) and not livre(x, z, 2.2) and math.dist((x, z), (lx, lz)) > 4.6:
            if math.dist((x, z), (AX, AZ)) > 11.5 and math.dist((x, z), (wx, wz)) > 2: moita(x, z, r.uniform(.35, .65)); feitas += 1

    for i in range(14000):
        x, z = r.uniform(-34, 32), r.uniform(-27, 19)
        if not livre(x, z, 0, .75) or math.hypot((x - lx) / 4.2, (z - lz) / 3.1) < 1 or math.dist((x, z), (fx, fz)) < 2.4 or math.dist((x, z), (AX, AZ)) < 5 or math.dist((x, z), (wx, wz)) < 1.2:
            continue
        c = r.choice(FOLHAS)
        for dx in (-.09, 0, .09):
            m.tri((x + dx - .035, y, z), (x + dx + .035, y, z), (x + dx * 2, y + r.uniform(.14, .3), z + r.uniform(-.06, .06)), c)
        if i % 9 == 0: flor(x, y + .2, z, r.uniform(.07, .11))

    # paredão: musgo, cipós e cristais na face de fora da plataforma da casa
    for k, (a, b) in enumerate(segs):
        x, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz) or 1
        ox, oz = -dz / l, dx / l
        if I.nivel(x + ox * .8, z + oz * .8) >= 1: ox, oz = -ox, -oz
        if I.nivel(x + ox * .8, z + oz * .8) >= 1: continue
        if k % 3 == 0:
            for j in range(r.randint(3, 11)):
                m.bola(x + ox * .5 + r.uniform(-.25, .25), y - .2 - j * .42, z + oz * .5 + r.uniform(-.25, .25),
                       r.uniform(.16, .36) * (1 - j * .05), r.choice(FOLHAS), 0, 6, 4, .8)
        if k % 11 == 5:
            cor = (0x5fe8ff, 0xffd36a)[(k // 11) % 2]
            cy = y - r.uniform(2.0, 5.5)
            for d, h in ((0, 1.2), (-.3, .75), (.32, .6)):
                m.torno(x + ox * .55 + dx / l * d, cy - abs(d), z + oz * .55 + dz / l * d,
                        [(0, -.3), (.2, 0), (0, h)], cor, .9, 6)
