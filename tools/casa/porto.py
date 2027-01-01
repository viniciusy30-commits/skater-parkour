"""A orla da frente: praça do porto sobre um cais de pedra, escadaria até o píer de madeira em T,
coretos nas pontas, barcos atracados. Executado por ilha_flutuante.py."""
PZ, PB_, PW_ = -36.0, -45.6, 15.5            # fundo da praça, beira do cais, meia largura
YP, YD = 1.4, .05                            # piso da praça e do píer
ESCZ, NE = -49.1, 7                          # pé da escadaria e nº de degraus
def porto_em(x, z):
    """(altura do chão, altura que barra); None fora do porto"""
    u = abs(x - CCX)
    if u <= PW_ and PB_ <= z <= PZ:
        if z < PB_ + .45 and u > 3.1: return YP, YP + .9
        return YP, YP
    if u <= 3.1 and ESCZ <= z < PB_:
        y = YD + (YP - YD) * min(NE, int((z - ESCZ) / (PB_ - ESCZ) * NE) + 1) / NE
        return y, y + (.95 if u > 2.75 else 0)
    if (u <= 2.3 and -56.5 <= z < ESCZ) or (u <= 12.5 and -60.5 <= z < -56.5): return YD, YD
def area_porto(x, z, f=0.): return abs(x - CCX) < PW_ + .6 + f and -62 - f < z < PZ + .4 + f
def tabuas(u0, u1, z0, z1, y):
    n = int((z1 - z0) / .38)
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n - .035
        box(CCX + (u0 + u1) / 2, y - .14, (a + b) / 2, u1 - u0, .14, b - a, (0xb58458, 0xa6764c, 0xc09065, 0x9d6f47)[(i * 7 + int(u0)) % 4])
def estaca(u, z, topo=YD + .45):
    rev(CCX + u, -4.5, z, [(.2, 0), (.17, topo + 4.5), (0, topo + 4.55)], 0x6e4a32, 0, 9)
    rev(CCX + u, topo - .16, z, [(.21, 0), (.21, .09)], 0xe8d9b0, 0, 9)                    # corda
def corda(p, q):
    ant = None
    for k in range(7):
        t = k / 6; v = (p[0] + (q[0] - p[0]) * t, p[1] - .22 * sin(pi * t), p[2] + (q[2] - p[2]) * t)
        if ant: tubo(ant, v, .035, .035, 0xe8d9b0, 5)
        ant = v
def poste(x, y, z):
    rev(x, y, z, [(.24, 0), (.18, .2), (.07, .3), (.06, 2.2)], 0x2f3b48, 0, 8)
    tubo((x - .42, y + 2.15, z), (x + .42, y + 2.15, z), .035, .035, 0x2f3b48, 6)
    for s in (-.42, .42):
        box(x + s, y + 1.76, z, .24, .3, .24, 0xffd884, 255); rev(x + s, y + 2.06, z, [(.22, 0), (0, .16)], 0x2f3b48, 0, 8)
    TRONCOS.append((x, z, .22, 2.4))
def coreto(u, z, y, telha):
    x = CCX + u
    for i in (-1.4, 1.4):
        for j in (-1.4, 1.4):
            rev(x + i, y, z + j, [(.15, 0), (.09, .15), (.09, 2.3), (.15, 2.45)], 0xfffaf0, 0, 8); TRONCOS.append((x + i, z + j, .16, 2.4))
    for i in range(16):
        a, b = i * pi / 8, (i + 1) * pi / 8
        P = lambda g, r, h: (x + r * cos(g), y + h, z + r * sin(g))
        tri(P(a, 2.35, 2.45), P(b, 2.35, 2.45), (x, y + 3.75, z), (telha, 0xfff6e8)[i % 2])
        tri(P(a, 2.35, 2.45), P(b, 2.35, 2.45), P((a + b) / 2, 2.38, 2.15), (telha, 0xfff6e8)[i % 2])
    blob(x, y + 3.85, z, .14, (0xffd45e,), 255); blob(x, y + 2.3, z, .16, (0xffdf9a,), 255, 1.2, 0)
def barraca(u, z, cor):
    x = CCX + u
    box(x, YP, z, 2.2, .95, 1.0, 0x9c6a41); box(x, YP + .95, z, 2.4, .08, 1.2, 0xefe6d2)
    for i in (-1.12, 1.12):
        for j in (-.6, .6): tubo((x + i, YP, z + j), (x + i, YP + 2.4 + (j > 0) * .35, z + j), .05, .05, 0x6e4636, 6)
    for k in range(8):
        a, b = x - 1.35 + k * .3375, x - 1.35 + (k + 1) * .3375; c = (cor, 0xfff6e8)[k % 2]
        quad((a, YP + 2.3, z - .95), (b, YP + 2.3, z - .95), (b, YP + 2.85, z + .75), (a, YP + 2.85, z + .75), c)
        tri((a, YP + 2.3, z - .95), (b, YP + 2.3, z - .95), ((a + b) / 2, YP + 2.05, z - .96), c)
    for k in range(14): blob(x + U(-.9, .9), YP + 1.13, z + U(-.4, .4), .13, ((0xf2803a,), (0xe4463f,), (0xf2c94c,), (0x7dbb50,))[k % 4], 0)
    TRONCOS.append((x, z, 1.15, 1.2))
def barril(x, y, z):
    rev(x, y, z, [(.3, 0), (.4, .4), (.3, .8), (0, .82)], 0x8a5a36, 0, 12)
    for h in (.15, .62): rev(x, y + h, z, [(.365, 0), (.365, .06)], 0x39414c, 0, 12)
    TRONCOS.append((x, z, .4, .8))
def caixote(x, y, z, s=.65):
    box(x, y, z, s, s, s, 0xb58a58)
    for h in (0, s - .08): box(x, y + h, z, s + .06, .08, s + .06, 0x8a6238)
    TRONCOS.append((x, z, s * .6, s))
def veleiro(u, z, casco, s, vela):
    x, y = CCX + u, MAR
    # casco em gomos, proa para o mar
    sec = [(1.9, .55), (1.0, .95), (-.4, 1.0), (-1.4, .72), (-2.3, .04)]
    P = lambda i, l, h: (x + l * sec[i][1] * h[1] * s, y + h[0] * s, z + sec[i][0] * s)
    for i in range(len(sec) - 1):
        for l in (-1, 1):
            quad(P(i, l, (.75, 1)), P(i + 1, l, (.75, 1)), P(i + 1, l, (.25, .85)), P(i, l, (.25, .85)), casco)
            quad(P(i, l, (.25, .85)), P(i + 1, l, (.25, .85)), P(i + 1, l, (-.15, .45)), P(i, l, (-.15, .45)), 0xfff6e8)
            tubo(P(i, l, (.78, 1)), P(i + 1, l, (.78, 1)), .06 * s, .06 * s, 0x8a5a36, 5)
        quad(P(i, -1, (.62, .94)), P(i + 1, -1, (.62, .94)), P(i + 1, 1, (.62, .94)), P(i, 1, (.62, .94)), (0xc9975f, 0xbd8b55)[i % 2])
    quad(P(0, -1, (.75, 1)), P(0, 1, (.75, 1)), P(0, 1, (-.15, .45)), P(0, -1, (-.15, .45)), casco)
    box(x, y + .62 * s, z + .75 * s, 1.0 * s, .45 * s, .9 * s, 0xfff6e8)
    tubo((x, y + .6 * s, z - .3 * s), (x, y + 5.6 * s, z - .3 * s), .08 * s, .05 * s, 0x6e4a32, 7)
    tri((x, y + 5.4 * s, z - .36 * s), (x, y + 1.4 * s, z - .36 * s), (x + .15 * s, y + 1.5 * s, z - 2.2 * s), vela, 10)
    tri((x, y + 5.1 * s, z - .24 * s), (x, y + 1.5 * s, z - .24 * s), (x - .12 * s, y + 1.6 * s, z + 1.7 * s), 0xfff6e8, 10)
    tri((x, y + 5.6 * s, z - .3 * s), (x, y + 5.25 * s, z - .3 * s), (x, y + 5.45 * s, z + .35 * s), 0xe4463f, 10)
def palmeira_vaso(u, z):
    x = CCX + u
    box(x, YP, z, 1.5, .5, 1.5, 0xcdbfa6, 28); box(x, YP + .5, z, 1.66, .1, 1.66, 0xefe6d2, 28)
    ant = (x, YP + .55, z)
    for k in range(1, 7):
        p = (x + .09 * sin(k * .7), YP + .55 + k * .55, z); tubo(ant, p, .2 - k * .015, .19 - k * .015, (0x9c7a52, 0x87653f)[k % 2], 8); ant = p
    for f in range(11):
        g = f * 2 * pi / 11; e = np.array(ant, float); dx, dz = cos(g), sin(g)
        for k in range(1, 7):
            t = k / 6; q = np.array(ant) + np.array((dx * 1.9 * t, (1.5 if f % 2 else 1.1) * t - 1.5 * t * t, dz * 1.9 * t))
            for l in (-1, 1):
                tri(tuple(e), tuple(q), tuple((e + q) / 2 + np.array((-dz * l * .42 * (1 - t * .7), -.14, dx * l * .42 * (1 - t * .7)))), (0x3f9a4a, 0x5cba5e, 0x2f8240)[f % 3], 10)
            e = q
    miudo(True)
    for k in range(14): blob(x + .58 * cos(k * .45), YP + .7, z + .58 * sin(k * .45), .11, ((0xf48fb1,), (0xffffff,), (0xffd45e,))[k % 3], 36)
    miudo(False)
    TRONCOS.append((x, z, .85, 3.0))
def desenhar_porto():
    # calçamento em lajes; rosa dos ventos no eixo
    for i in range(-16, 16):
        for k in range(int((PZ - PB_) / .96)):
            u0, u1 = max(i + .02, -PW_), min(i + .98, PW_); z0 = PB_ + k * .96 + .02
            cor = (0xe6dcc6, 0xdcd1b9, 0xeee6d4)[(i * 5 + k * 3) % 3]
            if abs(i + .5) > PW_ - 1.5 or k == 0 or abs(abs(i + .5) - 3.5) < .6: cor = (0xbfa88a, 0xbfa688)[(i + k) % 2]
            quad((CCX + u0, YP + .03, z0), (CCX + u1, YP + .03, z0), (CCX + u1, YP + .03, z0 + .94), (CCX + u0, YP + .03, z0 + .94), cor, 28)
    quad((CCX - PW_, YP, PB_), (CCX + PW_, YP, PB_), (CCX + PW_, YP, PZ), (CCX - PW_, YP, PZ), 0xa8987f, 28)
    for i in range(32):
        a = i * pi / 16; r = 2.7 if i % 4 == 0 else (1.9 if i % 2 == 0 else 1.0)
        b, c = a - pi / 16, a + pi / 16
        P = lambda g, rr: (CCX + rr * cos(g), YP + .05, -40.6 + rr * sin(g))
        tri((CCX, YP + .055, -40.6), P(b, .9), P(a, r), (0x2f5f8a, 0xd9a441)[i % 2], 28)
        tri((CCX, YP + .055, -40.6), P(a, r), P(c, .9), (0x3f7fae, 0xf0c46a)[i % 2], 28)
        quad(P(a, 2.85), P(c + pi / 16, 2.85), P(c + pi / 16, 3.15), P(a, 3.15), 0x8f7f68, 28)
    # muro do cais e cabeceiras
    for s in (-1, 1):
        muro_pedra([(CCX + s * (3.1 + k * .775), PB_ - .1) for k in range(17)], -4.4, YP, True, False)
        muro_pedra([(CCX + s * PW_, PB_ - .1 + k * .8) for k in range(8)], -4.4, YP - .02, True, False)
        for k in range(9):                                       # pilaretes e correntes na beira
            u = 3.5 + k * 1.5; x = CCX + s * u
            rev(x, YP, PB_ + .18, [(.17, 0), (.12, .65), (.18, .72), (0, .92)], 0x2f3b48, 0, 10)
            if k < 8: corda((x, YP + .72, PB_ + .18), (x + s * 1.5, YP + .72, PB_ + .18))
        for u in (5.5, 11): blob(CCX + s * u, -1.2, PB_ - .45, .34, (0x2f3b48,), 0, 1.2, .05)
    for s in (-1, 1):                                            # paredão: pilastras, arcos, boias e floreiras
        for u in (3.5, 6.5, 9.5, 12.5, 15.35):
            box(CCX + s * u, -4.4, PB_ - .36, .55, 5.75, .34, 0xe4d8c0, 28); box(CCX + s * u, 1.25, PB_ - .4, .75, .2, .5, 0xefe6d2, 28)
        for u in (5.0, 8.0, 11.0, 13.9):
            x, z = CCX + s * u, PB_ - .35
            ant = None
            for k in range(11):                                  # arco de pedra com o fundo escuro
                g = pi * k / 10; p = (x + .85 * cos(g), -1.65 + .85 * sin(g), z - .04)
                if ant:
                    tubo(ant, p, .13, .13, 0xefe6d2, 6); tri((x, -1.65, z), ant, p, 0x2e3a44, 28)
                ant = p
            quad((x - .85, -3.2, z), (x + .85, -3.2, z), (x + .85, -1.65, z), (x - .85, -1.65, z), 0x2e3a44, 28)
            if u < 12:
                for k in range(12):
                    g, h = k * pi / 6, (k + 1) * pi / 6
                    tubo((x + .34 * cos(g), .28 + .34 * sin(g), z - .1), (x + .34 * cos(h), .28 + .34 * sin(h), z - .1), .085, .085, (0xd9534f, 0xfff6e8)[(k // 3) % 2], 7)
            box(x, .82, z - .08, 1.5, .24, .3, 0x9c6a41)
            for k in range(9):
                blob(x - .64 + k * .16, 1.13, z - .14, .12, (0x3f8a48, 0x57a552), 10, .8)
                blob(x - .64 + k * .16, 1.2 - (k % 3) * .22, z - .25, .075, ((0xf48fb1,), (0xffd45e,), (0xc39bf0,))[k % 3], 36)
    # escadaria larga
    for k in range(NE):
        y = YD + (YP - YD) * (k + 1) / NE; za = ESCZ + (PB_ - ESCZ) * k / NE; zb = ESCZ + (PB_ - ESCZ) * (k + 1) / NE
        box(CCX, -.6, (za + zb) / 2, 5.6, y + .6, zb - za, (0xe9dfc8, 0xded2b8)[k % 2], 28)
        box(CCX, y - .05, za + .05, 5.7, .07, .12, 0xfff6e0, 28)
        for s in (-1, 1): box(CCX + s * 2.98, -4.4, (za + zb) / 2, .42, y + 4.4 + .55, zb - za + .01, (0xcdbfa6, 0xbfae93)[k % 2], 28)
    for s in (-1, 1):
        for z, y in ((ESCZ + .2, YD), (PB_ + .15, YP)):
            box(CCX + s * 3.0, y, z, .6, 1.3, .6, 0xefe6d2, 28); blob(CCX + s * 3.0, y + 1.52, z, .2, (0xffd884,), 255, 1.3, 0)
    # píer em T
    tabuas(-2.3, 2.3, -56.5, ESCZ, YD); tabuas(-12.5, 0, -60.5, -56.5, YD); tabuas(0, 12.5, -60.5, -56.5, YD)
    for z in np.arange(ESCZ - .1, -56.6, -2.3):
        for s in (-2.35, 2.35): estaca(s, z)
    for z in (-56.5, -60.55):
        for u in np.arange(-12.5, 12.6, 2.5):
            if not (z > -57 and abs(u) < 2.4): estaca(float(u), z)
    for s in (-1, 1):
        for a, b in ((0, 2.5), (2.5, 5), (5, 7.5), (7.5, 10), (10, 12.5)):
            corda((CCX + s * a, YD + .4, -60.55), (CCX + s * b, YD + .4, -60.55))
        tubo((CCX + s * 2.35, YD + .4, ESCZ - .1), (CCX + s * 2.35, YD + .4, -56.0), .05, .05, 0xe8d9b0, 6)
        coreto(s * 10.4, -58.5, YD, (0xd9534f, 0x3f7f86)[s > 0])
        banco(CCX + s * 6.6, -59.6, pi, YD)
        poste(CCX + s * 4.4, YD, -59.9)
        veleiro(s * 6.0, -52.6, (0xd9534f, 0x2f6f8f)[s > 0], 1.15, (0xffd9a0, 0xbfe3f0)[s > 0])
        veleiro(s * 16.2, -57.5, (0x3f7f86, 0xe0a23c)[s > 0], .95, 0xfff6e8)
        corda((CCX + s * 2.35, YD + .4, -52.6), (CCX + s * 5.0, MAR + .9, -52.6))
        # praça: barracas, palmeiras em vaso, bancos, lampiões e carga do porto
        barraca(s * 12.4, -38.6, (0xe4685d, 0x4f9ab0)[s > 0])
        palmeira_vaso(s * 8.4, -38.2); palmeira_vaso(s * 14.0, -43.6)
        banco(CCX + s * 6.4, -43.8, pi, YP)
        for u in (3.9, 10.4): poste(CCX + s * u, YP, -43.6)
        for u, z in ((11.9, -43.5), (11.1, -43.9), (11.7, -42.6)): barril(CCX + s * u, YP, z)
        caixote(CCX + s * 14.4, YP, -40.9, .8); caixote(CCX + s * 13.6, YP, -41.2, .6); caixote(CCX + s * 1.7, YD, -55.6, .55)
