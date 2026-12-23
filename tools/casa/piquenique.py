# -*- coding: utf-8 -*-
"""Piquenique de festa: tenda de tecido com guirlandas e luzinhas, dois tapetes com franja, mesa posta,
almofadas fofas com pompons, cesta trançada, caixote com livros, lanternas, baldes de flores e violão."""
import math, random

PX, PZ = 5.4, -1.4
VENTO = 0.0392
MADEIRA, MADEIRA_E, VIME, VIME_E = 0xa8754a, 0x744c2e, 0xcf9a5a, 0x96663a
BRANCO, CREME, OURO, ROSA, ROSA_E, LILAS, VERDE = 0xfdf8f0, 0xf3e3c8, 0xe2b65e, 0xf2a0b4, 0xc85a78, 0xbfa0ee, 0x5d9b4a
FLORES = (0xff8fb4, 0xfff6f0, 0xc9a2ff, 0xffd86b, 0xf2697f, 0xffc0d4)


def montar(m, I, y, tubo, LM):
    r = random.Random(909)
    TAU = 2 * math.pi
    P = lambda x, h, z: (PX + x, y + h, PZ + z)

    def cx(x, h, z, sx, sy, sz, c, e=0.0, ang=0.0): m.caixa(PX + x, y + h, PZ + z, sx, sy, sz, c, e, ang)
    def torno(x, h, z, perfil, c, e=0.0, seg=14): m.torno(PX + x, y + h, PZ + z, perfil, c, e, seg)
    def cil(x, h, z, raio, alt, c, e=0.0, seg=14): torno(x, h, z, [(raio, 0), (raio, alt), (0, alt)], c, e, seg)
    def bola(x, h, z, raio, c, e=0.0, sy=1, seg=8): m.bola(PX + x, y + h, PZ + z, raio, c, e, seg, 5, sy)
    def cano(pts, raio, c, seg=6): tubo([P(*p) for p in pts], [raio] * len(pts), c, seg)

    def flor(x, h, z, t, c):
        for q in range(5):
            a = q * TAU / 5 + x * 7
            m.tri(P(x, h + t * .3, z), P(x + t * math.cos(a + .6), h, z + t * math.sin(a + .6)),
                  P(x + t * math.cos(a - .6), h, z + t * math.sin(a - .6)), c, .12)
        bola(x, h + t * .3, z, t * .3, 0xffd23d, .2, seg=5)

    def folhinha(x, h, z, t, c=VERDE):
        a = r.uniform(0, TAU); ca, sa = math.cos(a) * t, math.sin(a) * t
        for q in ((x + ca, z + sa), (x - ca, z - sa)):
            m.tri(P(x + sa * .5, h, z - ca * .5), P(q[0], h + .02, q[1]), P(x - sa * .5, h, z + ca * .5), c, 0)

    def buque(x, h, z, raio, n):
        for i in range(n):
            a, d = i * 2.39996, raio * math.sqrt((i + .5) / n)
            px, pz, ph = x + d * math.cos(a), z + d * math.sin(a), h + (raio - d) * .7 + r.uniform(-.03, .03)
            folhinha(px, ph - .05, pz, .1)
            flor(px, ph, pz, r.uniform(.07, .11), FLORES[i % len(FLORES)])

    def almofada(x, h, z, a, b, c_, ang, tomba, cores, pompom=OURO):
        """almofada estufada de verdade: quadrada de cantos macios, listrada, com pompons"""
        ca, sa, ct, st = math.cos(ang), math.sin(ang), math.cos(tomba), math.sin(tomba)
        def Q(lx, ly, lz):
            ly, lz = ly * ct - lz * st, ly * st + lz * ct
            return P(x + lx * ca - lz * sa, h + ly, z + lx * sa + lz * ca)
        sg = lambda v, e: math.copysign(abs(v) ** e, v)
        nu, nv = 8, 24
        def S(i, j):
            u, v = (i / nu - .5) * math.pi, j / nv * TAU
            cu = max(0.0, math.cos(u)) ** .6
            return Q(a * cu * sg(math.cos(v), .45), b * math.sin(u), c_ * cu * sg(math.sin(v), .45))
        for i in range(nu):
            for j in range(nv):
                cor = OURO if i in (3, 4) else cores[(j // 2) % len(cores)]
                m.quad(S(i, j), S(i + 1, j), S(i + 1, j + 1), S(i, j + 1), cor, 0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = Q(sx * a * .8, 0, sz * c_ * .8)
                m.bola(p[0], p[1], p[2], .07, pompom, 0, 6, 4)

    def tapete(w, d, h, fundo, barra, franja):
        cx(0, h, 0, w, .02, d, fundo)
        for k, c in ((0.0, barra), (.24, BRANCO), (.34, barra)):
            ww, dd, e = w / 2 - .1 - k, d / 2 - .1 - k, .08 if k != .24 else .04
            for s in (-1, 1):
                cx(0, h + .013, s * dd, 2 * ww, .006, e, c); cx(s * ww, h + .013, 0, e, .006, 2 * dd, c)
        for i in range(int(d / .12) + 1):
            for s in (-1, 1): cx(s * (w / 2 + .12), h, -d / 2 + i * .12, .24, .012, .045, franja)

    def losango(x, z, h, a, b, c):
        m.quad(P(x - a, h, z), P(x, h, z + b), P(x + a, h, z), P(x, h, z - b), c, 0)

    # ---- tapetes
    tapete(6.6, 4.9, .025, CREME, 0xb9785a, BRANCO)
    tapete(4.6, 3.3, .052, 0xc9607a, 0x7a3a55, CREME)
    for i in range(-3, 4):
        for j in range(-2, 3):
            x, z = i * .55, j * .5
            losango(x, z, .07, .25, .22, (ROSA, 0xe58098)[(i + j) % 2]); losango(x, z, .074, .11, .1, CREME)

    # ---- tenda: quatro mastros, cortinas amarradas, panos em curva, guirlanda, flores e luzinhas
    hx, hz, alt = 3.45, 2.6, 2.9
    cantos = ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))
    for x, z in cantos:
        cano([(x, 0, z), (x, alt, z)], .085, MADEIRA, 8)
        cil(x, 0, z, .2, .12, MADEIRA_E, seg=10); bola(x, alt + .06, z, .12, OURO)
        sx, sz = -1 if x > 0 else 1, -1 if z > 0 else 1
        for k in range(8):                                        # cortina presa no meio
            t = k / 7
            for h0, l0, h1, l1 in ((alt - .05, .62, 1.15, .1), (1.15, .1, .1, .34)):
                m.quad(P(x + sx * l0 * t, h0, z + sz * .02 * (k % 2)), P(x + sx * l1 * t, h1, z + sz * .07 * (k % 2)),
                       P(x + sx * l1 * (t + 1 / 7), h1, z + sz * .07 * ((k + 1) % 2)), P(x + sx * l0 * (t + 1 / 7), h0, z + sz * .02 * ((k + 1) % 2)),
                       (BRANCO, 0xf1e8e2)[k % 2], 0)
        cil(x + sx * .05, 1.1, z, .14, .12, ROSA_E, seg=8)
        buque(x, alt - .12, z, .36, 22)
    for n, (a, b) in enumerate(zip(cantos, cantos[1:] + cantos[:1])):
        if n == 2: continue                                       # a frente fica aberta, pra ver a mesa
        dx, dz = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dz)
        ox, oz = -dz / L * .2, dx / L * .2
        barriga = .55
        pt = lambda t, q=1.0: (a[0] + dx * t, alt - barriga * q * 4 * t * (1 - t), a[1] + dz * t)
        for k in range(16):
            p, q = pt(k / 16), pt((k + 1) / 16)
            for s, c in ((-1, BRANCO), (1, 0xfbd9e2)):
                A, B = P(p[0] + ox * s, p[1] - .05, p[2] + oz * s), P(q[0] + ox * s, q[1] - .05, q[2] + oz * s)
                C, D = P(q[0], q[1], q[2]), P(p[0], p[1], p[2])
                m.quad(A, B, C, D, c, 0); m.quad(D, C, B, A, c, 0)
        for k in range(1, 34):
            x, h, z = pt(k / 34)
            for _ in range(2): folhinha(x + r.uniform(-.07, .07), h + r.uniform(0, .07), z + r.uniform(-.07, .07), .11, r.choice((VERDE, 0x77b852)))
            if k % 4 == 0: flor(x, h + .1, z, .1, FLORES[k % 6])
        fio = [pt(k / 16, 1.55) for k in range(17)]
        cano([(x, h - .05, z) for x, h, z in fio], .008, 0x4a3a30, 3)
        for x, h, z in fio[1:-1:1]:
            bola(x, h - .12, z, .05, 0xffdf8a, .95, 1.3, 6)

    # ---- mesa baixa de tábuas com caminho de renda
    for k in range(5):
        cx(0, .42, -.4 + k * .2, 2.6, .08, .19, (MADEIRA, 0xb58256)[k % 2])
    for sx in (-1.15, 1.15):
        for sz in (-.36, .36): cil(sx, .06, sz, .07, .34, MADEIRA_E, seg=8)
    cx(0, .466, 0, 2.66, .01, .36, BRANCO)
    for i in range(27):
        for s in (-1, 1): losango(-1.3 + i * .1, s * .2, .473, .05, .05, BRANCO)
    for s in (-1, 1): cx(s * 1.35, .36, 0, .03, .2, .36, BRANCO)

    # bolo de três andares no centro
    cil(0, .47, 0, .12, .1, OURO, seg=10); cil(0, .57, 0, .38, .03, BRANCO, seg=18)
    for h, raio, c in ((.6, .31, ROSA), (.78, .23, BRANCO), (.94, .15, ROSA)):
        cil(0, h, 0, raio, .18 if raio > .25 else .16, c, seg=18)
        for i in range(int(raio * 40)):
            a = i * TAU / int(raio * 40); topo = h + (.18 if raio > .25 else .16)
            bola(raio * math.cos(a), topo, raio * math.sin(a), .038, BRANCO if c == ROSA else ROSA, seg=5)
            if i % 2 == 0: bola(raio * math.cos(a), topo - .09, raio * math.sin(a), .022, 0xd92d45, seg=5)
    buque(0, 1.12, 0, .11, 7)

    for s in (-1, 1):                                             # candelabros
        x = s * .52
        cil(x, .47, -.22, .11, .04, OURO, seg=10); cano([(x, .5, -.22), (x, .92, -.22)], .022, OURO)
        cano([(x - .18, .9, -.22), (x - .12, .78, -.22), (x + .12, .78, -.22), (x + .18, .9, -.22)], .016, OURO)
        for dx, h in ((-.18, .9), (0, .92), (.18, .9)):
            cil(x + dx, h, -.22, .028, .17, BRANCO, seg=7); bola(x + dx, h + .22, -.22, .032, 0xffc85a, .95, 1.8, 6)
    for x in (-1.12, 1.12):                                       # vasinhos
        torno(x, .47, -.24, [(.07, 0), (.12, .1), (.05, .22), (.08, .27), (0, .25)], 0x9fc4f0, .1, 10)
        buque(x, .76, -.24, .17, 11)
    for x, z in ((-.95, .24), (-.45, .27), (.45, .27), (.95, .24)):   # pratos, xícaras e croissants
        cil(x, .475, z, .17, .018, BRANCO); cil(x, .494, z, .12, .004, 0xf7c8d4)
        for k in range(5):
            t = k / 4 - .5
            bola(x + t * .17, .52, z + .06 * t * t * 3, .045 - .03 * abs(t), 0xd9994a, sy=.8, seg=6)
        torno(x + .2, .475, z - .1, [(.04, 0), (.068, .09), (0, .07)], (ROSA, LILAS)[x > 0], 0, 10)
    bola(.85, .6, -.02, .14, 0xbfe0f5, sy=.95, seg=12); cil(.85, .72, -.02, .06, .04, BRANCO); bola(.85, .78, -.02, .032, OURO)
    cano([(.95, .58, -.02), (1.06, .64, -.02), (1.1, .73, -.02)], .025, 0xbfe0f5)
    cano([(.74, .66, -.02), (.65, .65, -.02), (.66, .54, -.02), (.75, .53, -.02)], .018, 0xbfe0f5)
    cil(-.82, .475, -.03, .2, .02, MADEIRA_E)                     # fruteira da mesa
    for i in range(18):
        bola(-.82 + r.uniform(-.11, .11), .53 + r.uniform(0, .09), -.03 + r.uniform(-.11, .11), .045, (0x8a4fd0, 0xd92d45, 0x9bd24a)[i % 3], seg=6)

    # ---- almofadas: fileira encostada no fundo e assentos em volta
    for x, cores, an in ((-2.2, (LILAS, BRANCO), .12), (-.75, (ROSA, CREME), -.06), (.75, (0x8fd0c8, BRANCO), .08), (2.2, (0xffd078, CREME), -.12)):
        almofada(x, .5, -1.8, .55, .17, .45, an, 1.05, cores)
        almofada(x + .32, .3, -1.4, .32, .12, .28, an * 3 + .2, .75, cores[::-1], ROSA_E)
    for x, z, an, cores in ((-2.35, -.35, 1.45, (ROSA_E, ROSA)), (2.35, -.3, -1.45, (0x7a5fb8, LILAS)),
                            (-1.45, 1.25, .25, (0x5aa89a, 0x8fd0c8)), (.15, 1.4, -.1, (ROSA, BRANCO)), (1.7, 1.2, -.35, (LILAS, CREME))):
        almofada(x, .19, z, .46, .14, .46, an, 0, cores)

    # ---- cesta trançada com pano xadrez e pães
    bx, bz = -2.55, 1.35
    for k in range(6):
        h, raio = .08 + k * .09, .34 + k * .035
        for i in range(18):
            a, b = i * TAU / 18, (i + 1) * TAU / 18
            rr = raio + (.025 if (i + k) % 2 else 0)
            m.quad(P(bx + rr * math.cos(b), h, bz + rr * math.sin(b)), P(bx + rr * math.cos(a), h, bz + rr * math.sin(a)),
                   P(bx + rr * math.cos(a), h + .09, bz + rr * math.sin(a)), P(bx + rr * math.cos(b), h + .09, bz + rr * math.sin(b)),
                   VIME if (i + k) % 2 else VIME_E, 0)
    cil(bx, .5, bz, .52, .04, VIME_E, seg=18)
    for i in range(5):
        for j in range(5):
            cx(bx - .26 + i * .11, .55, bz + .14 + j * .11, .11, .02, .11, (BRANCO, 0xe0607a, 0xa83450)[(i % 2) + (j % 2)])
    for dx, inc in ((-.22, -.12), (0, .06), (.22, .16)):
        cano([(bx + dx, .45, bz - .1), (bx + dx + inc, 1.0, bz - .28)], .07, 0xdda45c)
    cano([(bx + .5 * math.cos(i * math.pi / 8), .55 + .55 * math.sin(i * math.pi / 8), bz) for i in range(9)], .04, VIME_E)

    # ---- caixote com livros e vaso; baldes de flores; lanternas
    qx, qz = 2.75, 1.45
    for h in (.12, .28, .44):
        for s in (-1, 1):
            cx(qx, h, qz + s * .34, .8, .12, .05, MADEIRA); cx(qx + s * .4, h, qz, .05, .12, .66, MADEIRA)
    cx(qx, .52, qz, .86, .05, .72, 0xb58256)
    for i, (c, an) in enumerate(((0x7a4fa0, .2), (0x3f7fa8, -.15), (0xc8506a, .05))):
        cx(qx - .15, .59 + i * .09, qz, .48, .08, .34, c, ang=an); cx(qx - .15, .59 + i * .09, qz + .02, .46, .055, .33, BRANCO, ang=an)
    torno(qx + .25, .545, qz - .12, [(.1, 0), (.15, .22), (0, .2)], 0xc8734a, 0, 10); buque(qx + .25, .8, qz - .12, .2, 13)
    for x, z in ((-3.0, -1.2), (3.0, -1.1), (-.9, 2.3), (1.1, 2.3)):
        torno(x, .03, z, [(.17, 0), (.25, .4), (.27, .43), (0, .37)], 0xaebfc9, 0, 12)
        buque(x, .5, z, .32, 20)
    for x, z in ((-3.85, 2.0), (3.85, 2.0), (-3.85, -1.9), (3.85, -1.9), (2.0, 2.85), (-2.1, 2.85)):
        cil(x, 0, z, .18, .06, 0x3f302a, seg=8); cil(x, .06, z, .11, .3, 0xffdf8a, .92, 8)
        for k in range(4):
            a = k * TAU / 4 + TAU / 8
            cx(x + .13 * math.cos(a), .21, z + .13 * math.sin(a), .03, .32, .03, 0x3f302a)
        torno(x, .36, z, [(.2, 0), (.05, .13), (0, .14)], 0x3f302a, 0, 8)
        cano([(x - .07, .48, z), (x, .59, z), (x + .07, .48, z)], .015, OURO, 4)

    # ---- violão apoiado perto das almofadas
    for x, z, raio in ((-3.95, .35, .34), (-3.93, .8, .26)):
        cil(x, .06, z, raio, .16, 0x8a4a24, seg=18); cil(x, .22, z, raio - .035, .012, 0xe0a458, seg=18)
    cil(-3.94, .232, .6, .09, .006, 0x2e1c12)
    cano([(-3.95, .22, .25), (-4.0, .24, -.6)], .045, 0x5a3820); cx(-4.0, .24, -.68, .13, .06, .2, 0x3a2418)
    for dx in (-.025, 0, .025): cano([(-3.93 + dx, .245, .92), (-4.0 + dx * .6, .295, -.6)], .004, BRANCO, 3)

    # ---- pétalas
    for i in range(220):
        x, z = r.uniform(-3.8, 3.8), r.uniform(-2.9, 2.9)
        cx(x, .078 if abs(x) < 2.3 and abs(z) < 1.65 else .05, z, .09, .005, .055,
           r.choice((0xffa9c9, 0xffd0e0, 0xc9a2ff, 0xf2697f)), ang=r.uniform(0, 3.1))
    LM.luz(PX, y + 1.6, PZ)
