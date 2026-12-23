# -*- coding: utf-8 -*-
"""Piquenique simples e caprichado para duas pessoas: toalha xadrez, tábua baixa de madeira com o lanche,
duas almofadas, cesta aberta, frutas, violão, livros e chapéu. Sem tenda: o charme está nos detalhes."""
import math, random

PX, PZ = 5.4, -1.4
BRANCO, CREME, AZUL_C, AZUL = 0xfbf7ee, 0xf2e9d3, 0xa8c3da, 0x5d84ad
MADEIRA, MADEIRA_C, MADEIRA_E, VIME, VIME_E = 0xb07c4c, 0xc9975f, 0x754a2c, 0xd3a35f, 0x9a6b38
MOSTARDA, TERRA, VERDE, VERDE_C, VERMELHO, AMARELO, PAO, PAO_E = 0xe0a83a, 0xc0653d, 0x4f8a42, 0x86b85c, 0xcc3b32, 0xf6cd4c, 0xe0ab62, 0xb47a39
TAU = 2 * math.pi


def montar(m, I, y, tubo, LM):
    r = random.Random(2024)
    P = lambda x, h, z: (PX + x, y + h, PZ + z)

    def cx(x, h, z, sx, sy, sz, c, e=0.0, ang=0.0): m.caixa(PX + x, y + h, PZ + z, sx, sy, sz, c, e, ang)
    def torno(x, h, z, perfil, c, e=0.0, seg=18): m.torno(PX + x, y + h, PZ + z, perfil, c, e, seg)
    def cil(x, h, z, raio, alt, c, e=0.0, seg=18): torno(x, h, z, [(raio, 0), (raio, alt), (0, alt)], c, e, seg)
    def bola(x, h, z, raio, c, e=0.0, sy=1.0, seg=9): m.bola(PX + x, y + h, PZ + z, raio, c, e, seg, 6, sy)
    def quad2(a, b, c, d, cor, e=0.0):
        m.quad(P(*a), P(*b), P(*c), P(*d), cor, e); m.quad(P(*d), P(*c), P(*b), P(*a), cor, e)
    def tri2(a, b, c, cor, e=0.0): m.tri(P(*a), P(*b), P(*c), cor, e); m.tri(P(*c), P(*b), P(*a), cor, e)

    def cano(pts, raio, c, seg=6):
        aneis = []
        for i, q in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            t = [b[k] - a[k] for k in range(3)]; l = math.hypot(*t) or 1.0; t = [v / l for v in t]
            u = (-t[1], t[0], 0.0) if abs(t[2]) < .9 else (0.0, -t[2], t[1])
            l = math.hypot(*u) or 1.0; u = [v / l for v in u]
            w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
            aneis.append([P(*(q[k] + raio * (u[k] * math.cos(j * TAU / seg) + w[k] * math.sin(j * TAU / seg)) for k in range(3)))
                          for j in range(seg)])
        for A, B in zip(aneis, aneis[1:]):
            for j in range(seg):
                m.quad(A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j], c)

    def aro(x, h, z, raio, grosso, c, n=24): cano([(x + raio * math.cos(i * TAU / n), h, z + raio * math.sin(i * TAU / n)) for i in range(n + 1)], grosso, c, 5)

    def prisma(pts, h0, h1, lado, topo):
        """bloco a partir de um contorno (x, z): queijo, fatias, livros, sanduíches"""
        n = len(pts); mx, mz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
        for i in range(n):
            (ax, az), (bx, bz) = pts[i], pts[(i + 1) % n]
            quad2((ax, h0, az), (bx, h0, bz), (bx, h1, bz), (ax, h1, az), lado)
            tri2((mx, h1, mz), (ax, h1, az), (bx, h1, bz), topo)

    def gira(x, z, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        return lambda a, b: (x + a * ca - b * sa, z + a * sa + b * ca)

    def folha(x, h, z, t, c, a, sobe=.02):
        ca, sa = math.cos(a) * t, math.sin(a) * t
        meio = (x + ca * .5, h + sobe, z + sa * .5)
        tri2((x, h, z), (meio[0] - sa * .3, meio[1], meio[2] + ca * .3), (x + ca, h, z + sa), c)
        tri2((x, h, z), (x + ca, h, z + sa), (meio[0] + sa * .3, meio[1], meio[2] - ca * .3), I.mulc(c, .88))

    def margarida(x, h, z, t, miolo=AMARELO, petala=BRANCO):
        for i in range(9):
            folha(x, h, z, t, petala, i * TAU / 9 + x * 9, t * .25)
        bola(x, h + t * .15, z, t * .28, miolo, 0, .6, 7)

    def maca(x, h, z, raio, c=VERMELHO):
        torno(x, h, z, [(0, raio * .25), (raio * .7, 0), (raio, raio * .7), (raio * .9, raio * 1.45), (raio * .45, raio * 1.75), (0, raio * 1.55)], c, 0, 12)
        cano([(x, h + raio * 1.55, z), (x + raio * .18, h + raio * 2.1, z)], raio * .08, MADEIRA_E, 4)
        folha(x + raio * .1, h + raio * 1.85, z, raio * .9, VERDE_C, .6)

    # ---------------- toalha xadrez azul com bainha e franja
    W, D, N, M_ = 5.6, 4.0, 28, 20
    cw, cd = W / N, D / M_
    for i in range(N):
        for j in range(M_):
            a, b = (i // 2) % 2, (j // 2) % 2
            c = (CREME, AZUL_C, AZUL)[a + b]
            if (i + j) % 2: c = I.mulc(c, .965)                    # trama do tecido
            x0, z0 = -W / 2 + i * cw, -D / 2 + j * cd
            m.quad(P(x0, .03, z0), P(x0, .03, z0 + cd), P(x0 + cw, .03, z0 + cd), P(x0 + cw, .03, z0), c)
    for s in (-1, 1):
        cx(0, .028, s * (D / 2 + .05), W + .2, .02, .1, CREME); cx(s * (W / 2 + .05), .028, 0, .1, .02, D, CREME)
        for i in range(W and int(W / .08) + 1):
            cx(-W / 2 + i * .08, .018, s * (D / 2 + .17), .028, .012, .15 + r.random() * .04, CREME, ang=r.uniform(-.12, .12))
        for i in range(int(D / .08) + 1):
            cx(s * (W / 2 + .17), .018, -D / 2 + i * .08, .15 + r.random() * .04, .012, .028, CREME, ang=r.uniform(-.12, .12))

    # ---------------- tábua baixa de madeira, em ripas, com pés e alças
    TW, TD, H = 1.9, 1.0, .27
    for k in range(5):
        cx(0, H - .025, -TD / 2 + (k + .5) * TD / 5, TW, .05, TD / 5 - .012, (MADEIRA_C, MADEIRA, 0xbc8955)[k % 3])
    for s in (-1, 1):
        cx(s * (TW / 2 - .12), H - .07, 0, .1, .04, TD - .06, MADEIRA_E)
        for t in (-1, 1): cano([(s * (TW / 2 - .12), H - .08, t * .38), (s * (TW / 2 - .06), .03, t * .42)], .035, MADEIRA_E, 8)
        cano([(s * TW / 2, H - .02, -.18), (s * (TW / 2 + .09), H - .01, -.12), (s * (TW / 2 + .09), H - .01, .12), (s * TW / 2, H - .02, .18)], .018, MADEIRA_E)
        for t in (-1, 1): bola(s * (TW / 2 - .05), H + .002, t * (TD / 2 - .06), .012, 0x6a5a4a, 0, .4, 6)

    # dois lugares: guardanapo, prato com sanduíche, copo de suco
    for s in (-1, 1):
        x, z = s * .58, -.14
        g = gira(x - s * .02, z, s * .12)
        prisma([g(-.27, -.21), g(.27, -.21), g(.27, .21), g(-.27, .21)], H, H + .008, MOSTARDA if s < 0 else TERRA, MOSTARDA if s < 0 else TERRA)
        torno(x, H + .008, z, [(.12, 0), (.19, .022), (.2, .03), (.175, .03), (.11, .014), (0, .014)], BRANCO, 0, 26)
        aro(x, H + .037, z, .178, .004, AZUL)
        for k, (dx, dz, a) in enumerate(((-.035, -.015, .3), (.04, .03, -.5))):   # sanduíche em dois triângulos
            f = gira(x + dx, z + dz, a)
            tri = [f(-.085, -.06), f(.085, -.06), f(-.01, .085)]
            h = H + .024 + k * .004
            for esp, lado in ((.022, PAO_E), (.012, VERDE_C), (.01, VERMELHO), (.012, AMARELO), (.022, PAO_E)):
                prisma(tri, h, h + esp, lado, 0xf4d9a4 if lado == PAO_E else lado); h += esp
            cano([(x + dx, h - .01, z + dz), (x + dx, h + .06, z + dz)], .004, MADEIRA_C, 4)
            bola(x + dx, h + .065, z + dz, .016, VERDE if k else VERMELHO, 0, 1, 7)
        tx, tz = x + s * .28, z - .12
        torno(tx, H, tz, [(.055, 0), (.066, .17), (.07, .175), (.062, .175), (.058, .13), (0, .13)], 0xdbeef2, .05, 16)
        cil(tx, H + .012, tz, .0605, .105, 0xf7a92c, .08, 16)
        cano([(tx, H + .06, tz), (tx + s * .035, H + .27, tz - .02)], .007, TERRA, 5)
        cil(tx - s * .058, H + .17, tz + .02, .03, .01, 0xf9b640, .05, 12)    # rodela de laranja na borda
        for k in range(3): cx(x + s * (-.27) , H + .016, z - .07 + k * .022, .006, .006, .06, 0xc8ccd2)   # garfo
        cx(x - s * .27, H + .016, z + .045, .012, .006, .17, 0xc8ccd2)

    # jarra de suco atrás, no meio
    torno(0, H, -.3, [(.1, 0), (.135, .07), (.125, .2), (.08, .29), (.095, .36), (.08, .36), (0, .33)], 0xdbeef2, .05, 22)
    torno(0, H + .012, -.3, [(.098, 0), (.1352, .062), (.127, .19), (0, .19)], 0xf7a92c, .08, 22)
    cano([(.11, H + .28, -.3), (.2, H + .27, -.3), (.21, H + .17, -.3), (.125, H + .11, -.3)], .015, 0xdbeef2)
    for a in (0, 2.2, 4.1):
        cil(.128 * math.cos(a), H + .1, -.3 + .128 * math.sin(a), .032, .012, 0xfbd070, .1, 12)

    # vasinho de vidro com margaridas e lavanda
    vx, vz = -.25, -.33
    torno(vx, H, vz, [(.05, 0), (.08, .06), (.045, .13), (.055, .16), (0, .14)], 0x9fc9c0, .05, 16)
    aro(vx, H + .135, vz, .05, .008, VIME)
    for i in range(7):
        a, d = i * 2.4, .03 + .018 * i
        fx, fz, fh = vx + d * math.cos(a), vz + d * math.sin(a) * .7, H + .34 - i * .016
        cano([(vx, H + .1, vz), (fx, fh, fz)], .005, VERDE, 4)
        margarida(fx, fh, fz, .05)
        if i % 2: folha(vx, H + .17, vz, .12, VERDE_C, a + 1, .04)
    for i in range(5):
        a = i * 1.3 + 2; tip = (vx + .1 * math.cos(a), H + .38 + .015 * (i % 2), vz + .07 * math.sin(a))
        cano([(vx, H + .1, vz), tip], .004, VERDE, 4)
        for k in range(5): bola(tip[0], tip[1] + k * .016, tip[2], .013 - k * .0015, 0x8b7fd0, 0, 1, 6)

    # torta com massa trançada, à direita da jarra
    tx, tz = .29, -.3
    torno(tx, H, tz, [(.11, 0), (.155, .06), (.165, .065), (0, .065)], 0xc5c9cf, 0, 26)
    cil(tx, H + .06, tz, .14, .016, 0x9c2f45, 0, 26)
    for k in range(-2, 3):
        o = k * .052; l = math.sqrt(max(0, .14 ** 2 - o * o))
        cx(tx + o, H + .082, tz, .024, .012, 2 * l, PAO); cx(tx, H + .086, tz + o, 2 * l, .012, .024, 0xecbc74)
    aro(tx, H + .078, tz, .145, .022, PAO, 30)
    for i in range(20): bola(tx + .145 * math.cos(i * TAU / 20), H + .097, tz + .145 * math.sin(i * TAU / 20), .014, PAO_E, 0, .7, 6)

    # tábua de frios na frente: queijo furado, uvas, biscoitos e morangos
    g = gira(0, .26, 0)
    prisma([g(-.36, -.14), g(.36, -.14), g(.39, -.1), g(.39, .1), g(.36, .14), g(-.36, .14), g(-.39, .1), g(-.39, -.1)], H, H + .03, MADEIRA_E, 0xd9ad74)
    q = [(-.31, .2), (-.08, .24), (-.3, .34)]
    prisma(q, H + .03, H + .12, 0xf2c24a, 0xfbd768)
    for bx, bz in ((-.25, .24), (-.2, .25), (-.27, .29)): cil(bx, H + .119, bz, .016, .003, 0xd9a02e, 0, 10)
    for i in range(26):                                          # cacho de uvas
        t = r.random(); a = r.uniform(0, 6.28); w = .065 * (1 - t * .7)
        bola(.02 + t * .14 + w * math.cos(a) * .4, H + .056 + .028 * r.random() * (1 - t), .24 + w * math.sin(a), .026, (0x6d3f8c, 0x81499e, 0x5c3478)[i % 3], 0, 1, 7)
    cano([(.0, H + .08, .24), (-.04, H + .11, .23)], .006, MADEIRA_E, 4); folha(-.01, H + .09, .24, .09, VERDE, 2.4)
    for i in range(5):                                           # biscoitos com gotas
        bx, bz, bh = .25 + (i % 2) * .065, .19 + i * .024, H + .032 + i * .008
        cil(bx, bh, bz, .05, .014, 0xd59a55, 0, 14)
        for k in range(4): bola(bx + .028 * math.cos(k * 1.7 + i), bh + .014, bz + .028 * math.sin(k * 1.7 + i), .008, 0x5a3420, 0, .6, 6)
    for bx, bz in ((-.04, .35), (.04, .365), (-.11, .37)):
        torno(bx, H + .03, bz, [(0, 0), (.022, .02), (.028, .038), (.014, .052), (0, .052)], VERMELHO, 0, 10)
        for k in range(4): folha(bx, H + .083, bz, .026, VERDE, k * 1.57, .004)

    # ---------------- duas almofadas, atrás da tábua
    def almofada(x, z, ang, cor, vivo):
        f = gira(x, z, ang)
        sg = lambda v, e: math.copysign(abs(v) ** e, v)
        nu, nv = 10, 40
        def S(i, j):
            u, v = (i / nu - .5) * math.pi, j / nv * TAU
            cu = max(0.0, math.cos(u)) ** .5
            px, pz = f(.4 * cu * sg(math.cos(v), .45), .38 * cu * sg(math.sin(v), .45))
            return (px, .13 + .095 * sg(math.sin(u), .9), pz)
        for i in range(nu):
            for j in range(nv):
                k = cor if j % 5 else I.mulc(cor, .9)
                m.quad(P(*S(i, j)), P(*S(i + 1, j)), P(*S(i + 1, j + 1)), P(*S(i, j + 1)), k)
        cano([S(nu // 2, j) for j in range(nv + 1)], .014, vivo, 5)
        bola(x, .225, z, .035, vivo, 0, .45)
        for i in range(8):                                       # pesponto em volta do botão
            a = i * TAU / 8
            cx(x + .1 * math.cos(a), .224, z + .1 * math.sin(a), .045, .006, .01, vivo, ang=a + 1.57)
    almofada(-.62, -1.02, .1, MOSTARDA, CREME)
    almofada(.62, -1.02, -.1, TERRA, CREME)

    # ---------------- cesta de vime aberta, à esquerda
    bx, bz = -1.85, .05
    def oval(a, h, k=1.0): return (bx + .4 * k * math.cos(a), h, bz + .3 * k * math.sin(a))
    n = 28
    for k in range(8):
        h, e = .035 + k * .045, .92 + k * .014
        for i in range(n):
            a, b = i * TAU / n, (i + 1) * TAU / n
            o = e + (.03 if (i + k) % 2 else 0)
            quad2(oval(a, h, o), oval(b, h, o), oval(b, h + .043, o), oval(a, h + .043, o), (VIME, VIME_E)[(i + k) % 2])
    for h, e, g_ in ((.04, .93, .022), (.395, 1.06, .03)):
        cano([oval(i * TAU / n, h, e) for i in range(n + 1)], g_, VIME_E, 6)
    for i in range(n): tri2((bx, .34, bz), oval(i * TAU / n, .34, 1.0), oval((i + 1) * TAU / n, .34, 1.0), 0x6e4a28)
    cano([(bx, .39 + .42 * math.sin(i * math.pi / 14), bz + .31 * math.cos(i * math.pi / 14)) for i in range(15)], .025, VIME_E, 7)
    for i in range(6):                                           # pano xadrez caindo pela frente
        for j in range(5):
            def pano(u, v):
                x = bx - .22 + u * .073
                pts = ((bz + .1, .385), (bz + .22, .425), (bz + .32, .44), (bz + .355, .36), (bz + .37, .27), (bz + .375, .19 - .02 * (u % 2)))
                z, h = pts[v]; return (x, h, z)
            quad2(pano(i, j), pano(i + 1, j), pano(i + 1, j + 1), pano(i, j + 1), (BRANCO, 0xe08a62, TERRA)[(i % 2) + (j % 2)])
    for dx, dz, inc in ((-.2, -.05, -.12), (-.1, -.14, -.04)):    # baguetes com cortes
        a, b = (bx + dx, .3, bz + dz), (bx + dx + inc, .82, bz + dz - .08)
        cano([a, b], .055, PAO, 10); bola(*b, .055, PAO, 0, 1, 10)
        for t in (.5, .68, .85):
            px, ph, pz = (a[k] + (b[k] - a[k]) * t for k in range(3))
            cano([(px - .04, ph - .012, pz + .045), (px + .035, ph + .035, pz + .045)], .011, 0xf3d29a, 5)
    torno(bx + .17, .28, bz - .07, [(.075, 0), (.075, .28), (.03, .37), (.03, .44), (0, .44)], 0x5e9a6a, .05, 16)
    cil(bx + .17, .72, bz - .07, .034, .04, MADEIRA_C, 0, 12); cil(bx + .17, .39, bz - .07, .0765, .1, CREME, 0, 16)
    for dx, dz, c in ((.06, .1, VERMELHO), (.2, .08, 0x9cc247), (-.05, .09, AMARELO)): maca(bx + dx, .34, bz + dz, .07, c)

    # ---------------- fatias de melancia e tigela de frutas, à direita
    px, pz = 1.55, .45
    torno(px, .032, pz, [(.3, 0), (.36, .035), (.33, .035), (0, .025)], BRANCO, 0, 28); aro(px, .07, pz, .343, .006, AZUL, 30)
    for k in range(3):
        f = gira(px + .06 * (k - 1), pz - .15 + k * .15, .22 * (k - 1))
        def fatia(a, raio, lado): x, z = f(raio * math.cos(a), lado); return (x, .07 + raio * math.sin(a), z)
        for lado in (-.035, .035):
            for i in range(10):
                a, b = i * math.pi / 10, (i + 1) * math.pi / 10
                for r0, r1, c in ((0, .17, 0xe8483f), (.17, .188, 0xf1f4d8), (.188, .22, 0x3f8a3a)):
                    quad2(fatia(a, r0, lado), fatia(a, r1, lado), fatia(b, r1, lado), fatia(b, r0, lado), c)
            for a, raio in ((.8, .1), (1.6, .12), (2.3, .09), (1.3, .06), (2.0, .14)):
                bola(*fatia(a, raio, lado * 1.08), .011, 0x2d1c18, 0, 1.3, 6)
        for i in range(10):
            a, b = i * math.pi / 10, (i + 1) * math.pi / 10
            quad2(fatia(a, .22, -.035), fatia(a, .22, .035), fatia(b, .22, .035), fatia(b, .22, -.035), 0x34772f)
    ux, uz = 1.95, -.25
    torno(ux, .032, uz, [(.13, 0), (.27, .12), (.29, .16), (.26, .16), (0, .08)], 0x6f9fb0, 0, 24); aro(ux, .192, uz, .275, .012, CREME, 26)
    for dx, dz, c in ((-.12, .02, VERMELHO), (.02, -.1, 0x9cc247), (.11, .05, VERMELHO), (-.01, .1, 0xf39a2b)): maca(ux + dx, .13, uz + dz, .085, c)
    maca(ux, .22, uz, .08, AMARELO)
    cano([(ux - .06, .25, uz + .12), (ux + .08, .3, uz + .18), (ux + .22, .23, uz + .12)], .035, AMARELO, 7)
    maca(1.25, .032, .95, .08)

    # ---------------- violão deitado, atrás à direita
    g = gira(1.75, -1.2, -.5)
    corpo = []
    for i in range(36):
        a = i * TAU / 36; c, s = math.cos(a), math.sin(a)
        x = .42 * c
        larg = (.27 if c < 0 else .22) * (1 - .24 * math.exp(-((c - .12) / .28) ** 2))
        corpo.append(g(x, larg * math.copysign(abs(s) ** .8, s)))
    prisma(corpo, .035, .15, MADEIRA_E, 0xe3a95c)
    cano([(x, .152, z) for x, z in corpo + corpo[:1]], .011, CREME, 5)
    bx_, bz_ = g(.08, 0)
    cil(bx_, .15, bz_, .085, .004, MADEIRA_E, 0, 22); cil(bx_, .154, bz_, .068, .002, 0x2a1a12, 0, 22)
    def braco(a0, a1, l, h0, h1, c): prisma([g(a0, -l), g(a1, -l), g(a1, l), g(a0, l)], h0, h1, c, c)
    braco(.38, .86, .038, .11, .165, MADEIRA_E); braco(.85, 1.04, .062, .11, .17, 0xc98e4c); braco(-.24, -.19, .09, .15, .168, MADEIRA_E)
    for k in range(9): braco(.4 + k * .05, .406 + k * .05, .038, .165, .169, 0xd8d8d8)
    for s in (-.024, -.008, .008, .024):
        (ax, az), (cx_, cz_) = g(-.215, s), g(.98, s)
        cano([(ax, .173, az), (cx_, .178, cz_)], .0022, 0xf0f0ea, 3)
    for a in (.9, .97):
        for s in (-1, 1):
            x, z = g(a, s * .085); bola(x, .14, z, .019, 0xd8d8d8, 0, .8, 7)

    # ---------------- livros e chapéu de palha, atrás à esquerda
    h = .032
    for k, (c, ang, w, d) in enumerate(((0x3f6b5a, .25, .46, .33), (TERRA, -.12, .42, .3), (MOSTARDA, .4, .36, .26))):
        f = gira(-1.55, -1.3, ang)
        def bloco(a, b, h0, h1, cor, a0=None): prisma([f(-a if a0 is None else a0, -b), f(a, -b), f(a, b), f(-a if a0 is None else a0, b)], h0, h1, cor, cor)
        bloco(w / 2, d / 2, h, h + .016, c); bloco(w / 2 - .012, d / 2 - .014, h + .016, h + .066, BRANCO, -w / 2 + .01)
        bloco(w / 2, d / 2, h + .066, h + .082, c); bloco(-w / 2 + .03, d / 2, h, h + .082, I.mulc(c, .85), -w / 2)
        h += .083
    x, z = f(.05, .02); cx(x, h + .004, z + .12, .03, .006, .22, VERMELHO, ang=.4)
    x, z = -2.1, 1.0
    torno(x, .033, z, [(.34, 0), (.345, .018), (.2, .03), (.17, .05), (.16, .17), (.11, .21), (0, .22)], 0xe8c67a, 0, 32)
    for raio in (.23, .275, .32): aro(x, .056 - (raio - .2) * .1, z, raio, .004, 0xc9a258, 36)
    cil(x, .085, z, .171, .045, AZUL, 0, 32)
    for s in (-1, 1): tri2((x + .12, .11, z + .125), (x + .12 + s * .08 + .1, .05, z + .28), (x + .12 + s * .08, .05, z + .3), AZUL)
    margarida(x + .14, .13, z + .13, .075)

    # garrafa térmica e canecas
    x, z = -1.3, .75
    torno(x, .032, z, [(.085, 0), (.09, .3), (.07, .34), (0, .34)], 0x3f6b5a, 0, 18)
    for hh in (.06, .27): aro(x, hh, z, .092, .01, 0xd8d8d8, 20)
    cil(x, .37, z, .06, .08, 0xd8d8d8, 0, 16); cano([(x + .085, .29, z), (x + .15, .26, z), (x + .15, .15, z), (x + .088, .11, z)], .016, MADEIRA_E)
    torno(x + .22, .032, z + .08, [(.055, 0), (.065, .11), (.052, .11), (0, .09)], BRANCO, 0, 16); aro(x + .22, .1, z + .08, .064, .008, AZUL, 16)
    cano([(x + .28, .12, z + .08), (x + .33, .1, z + .08), (x + .28, .06, z + .08)], .01, BRANCO)

    # lampião num canto e florzinhas colhidas na toalha
    x, z = 2.35, 1.4
    cil(x, .032, z, .13, .05, MADEIRA_E, 0, 8); cil(x, .082, z, .07, .2, 0xffe29a, .93, 10)
    for i in range(4):
        a = i * TAU / 4 + .4; cano([(x + .1 * math.cos(a), .08, z + .1 * math.sin(a)), (x + .1 * math.cos(a), .29, z + .1 * math.sin(a))], .012, MADEIRA_E, 4)
    torno(x, .29, z, [(.14, 0), (.05, .08), (0, .09)], MADEIRA_E, 0, 8)
    cano([(x - .06, .36, z), (x - .04, .46, z), (x + .04, .46, z), (x + .06, .36, z)], .01, 0x555a60, 4)
    for i in range(7):
        x, z = -.85 + r.uniform(-.22, .22), 1.45 + r.uniform(-.16, .16)
        cano([(x, .045, z), (x + .2, .045, z - .08)], .006, VERDE, 4)
        margarida(x, .06, z, .06, petala=(BRANCO, BRANCO, 0xffe27a)[i % 3])
    for x, z, a in ((-.9, 1.5, 1), (.7, 1.2, 4), (2.2, .6, 2), (-.5, -1.7, 5)):
        folha(x, .04, z, .12, VERDE_C, a)

    LM.luz(PX, y + 1.7, PZ)
