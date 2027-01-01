"""Subida da ilha em terraços: dois degraus de pedra em arco na frente da plataforma, três lances curtos
encostados nos muros (em zigue-zague, espelhados dos dois lados) e, no meio, cascata até a lagoa.
Também define a costa (a MESMA fórmula está no shader do mar em IlhaFlutuante.kt).
Executado por ilha_flutuante.py (usa tri, quad, box, rev, blob, tubo, miudo, U, TRONCOS...)."""
CCX, CCZ = -6.0, 6.0                       # centro da ilha = eixo da casa
def costa_r(a):
    co, si = cos(a), sin(a); b = 46 + 8 * max(0, -si)
    r = (abs(co / 48) ** 2.4 + abs(si / b) ** 2.4) ** (-1 / 2.4)
    s = atan2(co, -si)                     # 0 = frente (sul)
    r += 20 * np.exp(-((abs(s) - .72) / .23) ** 2) + np.exp(-(s / .34) ** 2)     # duas pontas abraçando a baía
    r -= 7.5 * np.exp(-((abs(s) - 1.5) / .25) ** 2) + 5.5 * np.exp(-((abs(s) - 2.75) / .18) ** 2)   # enseadas
    return float(r + 1.3 * cos(6 * a) + .7 * cos(14 * a))
def na_costa(a, f): r = costa_r(a) * f; return CCX + r * cos(a), CCZ + r * sin(a)
def frac_costa(x, z): return hypot(x - CCX, z - CCZ) / costa_r(atan2(z - CCZ, x - CCX))

ZP = -13.0                                 # beira da frente da plataforma
H0, H1, H2, H3 = 1.4, 3.9, 6.4, 9.0
W1, W2, LARG, NP = 18.5, 17.0, 2.2, 13
LGZ, LGR = -30.8, 3.6                      # lagoa
def fundo2(u): return 0 if u >= W2 else (6.6 + 1.2 * (1 - (u / W2) ** 2)) * sqrt(1 - (u / W2) ** 8)
def fundo1(u): return 0 if u >= W1 else fundo2(u) + 6.2 * sqrt(1 - (u / W1) ** 8)
# (frente do muro, u do pé, u do alto, u do fim do patamar, y de baixo, y de cima)
LANCES = ((lambda u: ZP - fundo1(u), 11.1, 5.6, 3.6, H0, H1),
          (lambda u: ZP - fundo2(u), 4.0, 9.5, 11.5, H1, H2),
          (lambda u: ZP, 11.5, 6.0, 3.8, H2, H3))
def no_lance(u, z):
    for i, (fr, pe, alto, fim, y0, y1) in enumerate(LANCES):
        zf = fr(u)
        if not (zf - LARG <= z < zf) or not (min(pe, fim) <= u <= max(pe, fim)): continue
        if min(pe, alto) <= u <= max(pe, alto):
            k = min(NP, int(abs(u - pe) / abs(alto - pe) * NP) + 1); return i, y0 + (y1 - y0) * k / NP, zf
        return i, y1, zf
PONTES = ((-18.6, -17.0, H2), (-25.6, -24.0, H1))           # z0, z1, y
def agua_em(u, z):
    """cascata no eixo: (y do piso) se ali é água"""
    if hypot(u, z - LGZ) < LGR: return H0
    for y, za, zb in ((H2, ZP - fundo2(0), ZP), (H1, ZP - fundo1(0), ZP - fundo2(0))):
        if za <= z < zb and u < (2.4 if z > zb - 2.6 else 1.1): return y
def terr(x, z):
    """(altura do chão, altura que barra) na área dos terraços; None fora dela"""
    u = abs(x - CCX)
    if hypot(u, z - LGZ) < LGR + .25: return H0, H0 + .9
    if z >= ZP or u > W1: return None
    ln = no_lance(u, z)
    if ln:
        i, h, zf = ln; fim = LANCES[i][3]
        borda = z < zf - LARG + .3 or abs(u - fim) < .25
        return h, h + (.95 if borda else 0)
    h = None
    if z >= ZP - fundo2(u): h, fr = H2, ZP - fundo2(u)
    elif z >= ZP - fundo1(u): h, fr = H1, ZP - fundo1(u)
    if h is None: return None
    if agua_em(u, z) is not None:
        if any(a <= z <= b and y == h for a, b, y in PONTES): return h, h
        return h, h + 1.0
    junto_patamar = any(y1 == h and min(a, f) <= u <= max(a, f) and abs(f_(u) - fr) < .01 for f_, p, a, f, y0, y1 in LANCES)
    return h, h + (.85 if z < fr + .35 and not junto_patamar else 0)
def area_obra(x, z, f=0.):
    u = abs(x - CCX)
    if u < W1 + 1 + f and ZP - fundo1(min(u, W1 - 1.5)) - 3.0 - f < z <= ZP + 1: return True
    if hypot(u, z - LGZ) < LGR + 2.2 + f: return True
    return u < 1.8 + f and z < LGZ

MURO = (0xcdbfa6, 0xbfae93, 0xd8ccb4, 0xb3a28a, 0xc6b79d)
CAPA, DEGRAU = 0xefe6d2, (0xe9dfc8, 0xded2b8)
def curva(fr, W, passo=.75):
    """pontos (x, z) do muro, espaçados por igual"""
    P = [(CCX + u, fr(abs(u))) for u in np.linspace(-W, W, 900)]; out = [P[0]]
    for p in P[1:]:
        if hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= passo: out.append(p)
    return out + [P[-1]]
def muro_pedra(pts, y0, y1, capa=True, vinha=True):
    nf = max(1, round((y1 - y0) / .42)); hf = (y1 - y0) / nf
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        dx, dz = q[0] - p[0], q[1] - p[1]; L = hypot(dx, dz) + 1e-9; a = atan2(dz, dx)
        mx, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        for f in range(nf):
            s = .5 * (f % 2)                                   # fiadas desencontradas
            cx, cz = mx + dx * (s - .25), mz + dz * (s - .25)
            box(cx, y0 + f * hf, cz, L - .03, hf - .025, .42 + U(-.06, .06), MURO[int(rng.integers(5))], 28, a)
        if capa: box(mx, y1 - .02, mz, L + .04, .14, .62, CAPA, 28, a)
        if vinha and i % 5 == 2:
            miudo(True)
            nx, nz = dz / L, -dx / L
            if nz > 0: nx, nz = -nx, -nz
            for k in range(int(rng.integers(5, 11))):
                blob(mx + nx * .32 + U(-.15, .15), y1 - .1 - k * .22, mz + nz * .32, .19 - k * .008, (0x4f9a3c, 0x3d8433, 0x62ab46), 10, .8)
                if k % 3 == 1: blob(mx + nx * .45, y1 - .1 - k * .22, mz + nz * .45, .07, (0xf48fb1 if i % 2 else 0xc39bf0,), 36)
            miudo(False)
def piso_terraco(fr, fr_fundo, W, y):
    us = np.linspace(-W, W, 74)
    for a, b in zip(us, us[1:]):
        f0, f1, g0, g1 = fr(abs(a)), fr(abs(b)), fr_fundo(abs(a)), fr_fundo(abs(b))
        xa, xb = CCX + a, CCX + b
        quad((xa, y, f0), (xb, y, f1), (xb, y, g1), (xa, y, g0), 0x6dae47, 5)
        for j in range(2):                                      # passeio de pedra acompanhando a beira
            r0, r1 = .35 + j * .65, .97 + j * .65
            if min(g0 - f0, g1 - f1) > r1:
                quad((xa + .02, y + .03, f0 + r0), (xb - .02, y + .03, f1 + r0), (xb - .02, y + .03, f1 + r1), (xa + .02, y + .03, f0 + r1),
                     (0xe3dccd, 0xd6cdba, 0xeae4d6)[int(rng.integers(3))], 28)
def lance(i):
    fr, pe, alto, fim, y0, y1 = LANCES[i]
    for s in (-1, 1):
        marcos = [pe + (alto - pe) * k / NP for k in range(NP + 1)] + [alto + (fim - alto) * k / 5 for k in range(1, 6)]
        for k, (a, b) in enumerate(zip(marcos, marcos[1:])):
            y = y0 + (y1 - y0) * min(NP, k + 1) / NP
            xa, xb, za, zb = CCX + s * a, CCX + s * b, fr(a), fr(b)
            A, B, Cc, D = (xa, y, za - LARG), (xb, y, zb - LARG), (xb, y, zb), (xa, y, za)
            quad(A, B, Cc, D, DEGRAU[k % 2], 28)
            quad((xa, y - .22, za - LARG), (xa, y, za - LARG), (xa, y, za), (xa, y - .22, za), 0xb8a88c, 28)       # espelho
            tubo((xa, y + .012, za - LARG), (xa, y + .012, za), .035, .035, 0xfff8e8, 5)
            if k % 2 == 0:
                tubo((xa, y, za - LARG + .14), (xa, y + .95, za - LARG + .14), .05, .045, 0x5b4636, 6)
        for a, b in zip(marcos, marcos[1:]):
            k = marcos.index(a)
            yy = lambda n: y0 + (y1 - y0) * min(NP, n + .5) / NP
            tubo((CCX + s * a, yy(k - .5) + .95, fr(a) - LARG + .14), (CCX + s * b, yy(k + .5) + .95, fr(b) - LARG + .14), .065, .065, 0x9c6a41, 7)
        # muro de pedra por fora, subindo junto com os degraus
        for k, (a, b) in enumerate(zip(marcos, marcos[1:])):
            y = y0 + (y1 - y0) * min(NP, k + 1) / NP
            muro_pedra([(CCX + s * a, fr(a) - LARG), (CCX + s * b, fr(b) - LARG)], y0 - .1, y - .06, False, False)
        muro_pedra([(CCX + s * fim, fr(fim) - LARG), (CCX + s * fim, fr(fim))], y0 - .1, y1 - .06, False, False)
        for u_, y_ in ((pe, y0), (fim, y1)):                     # lampiões no pé e no alto
            x, z = CCX + s * u_, fr(u_) - LARG + .14
            box(x, y_, z, .34, 1.15, .34, CAPA, 28); blob(x, y_ + 1.36, z, .18, (0xffe09a,), 255, 1.3, 0)
            rev(x, y_ + 1.55, z, [(.3, 0), (.02, .24)], 0x6b4a6e, 0, 8)
def lamina(y, x0, x1, z0, z1, cor=0x35bcd8):
    for i in range(4):
        a, b = x0 + (x1 - x0) * i / 4, x0 + (x1 - x0) * (i + 1) / 4
        quad((a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1), cor, 200)
def queda(z, y0, y1, larg):
    """cortina d'água: sai da beira e cai num arco"""
    n, m = 8, 7
    P = lambda i, j: (CCX - larg + 2 * larg * i / m, y1 - (y1 - y0) * (j / n) ** 1.5, z - .15 - .55 * (j / n) ** .7)
    for i in range(m):
        for j in range(n): quad(P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1), (0x8fe3f0, 0xbdf0f8)[i % 2], 200)
    for _ in range(26): blob(CCX + U(-larg - .2, larg + .2), y0 + .08, z - .7 + U(-.35, .3), U(.07, .17), (0xffffff, 0xe4fbff), 200, .7)
def desenhar_terracos():
    f1 = lambda u: ZP - fundo1(u); f2 = lambda u: ZP - fundo2(u); f3 = lambda u: ZP - .3
    piso_terraco(f1, f2, W1, H1); piso_terraco(f2, lambda u: ZP, W2, H2)
    muro_pedra(curva(f1, W1), H0 - .5, H1); muro_pedra(curva(f2, W2), H1, H2)
    muro_pedra(curva(f3, 18.0), H0 - .2, H3 - .08, True, False)
    for i in range(3): lance(i)
    # cascata: bica no alto, dois tanques, canal e três quedas
    box(CCX, 8.25, ZP - .45, 3.0, .5, .5, CAPA, 28)
    queda(ZP - .55, H2 + .14, 8.3, 1.1)
    for y, fr, topo in ((H2, f2(0), ZP - .6), (H1, f1(0), f2(0) - .3)):
        zi = topo - 2.4
        lamina(y + .12, CCX - 2.3, CCX + 2.3, zi, topo); lamina(y + .118, CCX - 1.0, CCX + 1.0, fr, zi)
        for s in (-1, 1):
            muro_pedra([(CCX + s * 2.45, topo), (CCX + s * 2.45, zi)], y, y + .3, True, False)
            muro_pedra([(CCX + s * 2.45, zi), (CCX + s * 1.15, zi)], y, y + .3, True, False)
            muro_pedra([(CCX + s * 1.15, zi), (CCX + s * 1.15, fr + .2)], y, y + .3, True, False)
    queda(f2(0) - .1, H1 + .14, H2 + .14, .95)
    queda(f1(0) - .1, H0 + .14, H1 + .14, .95)
    for za, zb, y in PONTES:                                    # pontezinhas de madeira
        for k in range(12):
            x = CCX - 1.8 + k * .3
            box(x + .15, y + .28 + .1 * sin(pi * (k + .5) / 12), (za + zb) / 2, .28, .09, zb - za, (0xa9744a, 0x966440, 0xb78255)[k % 3], 0)
        for z in (za + .08, zb - .08):
            ant = None
            for k in range(9):
                x = CCX - 1.9 + k * .475; yy = y + .38 + .35 * sin(pi * k / 8); p = (x, yy + .6, z)
                tubo((x, yy - .1, z), p, .04, .04, 0x5b4636, 5)
                if ant: tubo(ant, p, .06, .06, 0x9c6a41, 6)
                ant = p
    # lagoa com borda de pedra, vitórias-régias e carpas
    N = 40
    def R(i, r, y): g = i * 2 * pi / N; return (CCX + r * cos(g), y, LGZ + r * sin(g))
    for i in range(N):
        tri((CCX, H0 + .14, LGZ), R(i, LGR * .55, H0 + .14), R(i + 1, LGR * .55, H0 + .14), 0x1f9fc9, 200)
        quad(R(i, LGR * .55, H0 + .14), R(i, LGR, H0 + .14), R(i + 1, LGR, H0 + .14), R(i + 1, LGR * .55, H0 + .14), 0x45c6dc, 200)
        a, b = R(i + .5, LGR + .15, 0), R(i + .5, LGR + .15, 0)
        box(a[0], H0 - .1, a[2], .36, U(.34, .46), LGR * 2 * pi / N * 1.05, MURO[i % 5], 28, (i + .5) * 2 * pi / N)
    for i in range(11):
        g, r = U(0, 6.28), U(1.2, LGR - .6); x, z = CCX + r * cos(g), LGZ + r * sin(g)
        rev(x, H0 + .15, z, [(U(.22, .38), 0), (0, .02)], 0x4f9a3c, 10, 9)
        if i % 2: blob(x, H0 + .25, z, .13, ((0xffa9c9, 0xffffff)), 36, .6)
    for i in range(5):
        g = i * 1.3; x, z = CCX + 1.9 * cos(g), LGZ + 1.9 * sin(g)
        tri((x, H0 + .16, z), (x - .35 * sin(g) + .1, H0 + .16, z + .35 * cos(g)), (x - .35 * sin(g) - .1, H0 + .16, z + .35 * cos(g)), (0xff7a3c, 0xffffff)[i % 2])
    for i in range(56):                                         # calçadão contínuo em volta
        g, h = i * 2 * pi / 56, (i + 1) * 2 * pi / 56
        P = lambda a, r: (CCX + r * cos(a), H0 + .06, LGZ + r * sin(a))
        for j, (r0, r1) in enumerate(((3.85, 4.15), (4.17, 5.25), (5.27, 5.6))):
            quad(P(g, r0), P(g, r1), P(h, r1), P(h, r0), (0xbfa88a, 0xbfa688)[i % 2] if j != 1 else (0xe6dcc6, 0xdcd1b9, 0xeee6d4)[i % 3], 28)
def palmeira(x, z, s, incl):
    y = base(x, z) - .15; ant = np.array((x, y, z), float)
    for k in range(1, 8):
        p = np.array((x + incl * s * (k / 7) ** 2 * 1.6, y + 5.2 * s * k / 7, z), float)
        tubo(tuple(ant), tuple(p), (.26 - k * .018) * s, (.23 - k * .018) * s, (0x9c7a52, 0x87653f)[k % 2], 8); ant = p
    for f in range(9):
        g = f * .698 + x; dx, dz = cos(g), sin(g); e = ant
        for k in range(1, 8):
            t = k / 7
            q = ant + np.array((dx * 2.7 * s * t, s * (1.3 * t - 1.9 * t * t), dz * 2.7 * s * t))
            w = .55 * s * (1 - t * .8)
            for l in (-1, 1):
                tri(tuple(e), tuple(q), tuple((e + q) / 2 + np.array((-dz * w * l - dx * .15, -.18, dx * w * l - dz * .15))), (0x3f9a4a, 0x57b35a, 0x2f8240)[f % 3], 10)
            e = q
    for k in range(3): blob(ant[0] + .22 * cos(k * 2.1), ant[1] - .2, ant[2] + .22 * sin(k * 2.1), .17 * s, (0x8a5a2c,), 0)
    TRONCOS.append((x, z, .3 * s, 3.0))
def jardim_terracos():
    for s in (-1, 1):
        for u, y, z, tom in ((13.8, H2, ZP - 3.6, 0), (14.6, H1, ZP - fundo1(14.6) + 2.9, 2), (7.2, H1, ZP - fundo2(7.2) - 3.4, 1), (8.6, H2, ZP - 4.4, 2)):
            x = CCX + s * u
            rev(x, y, z, [(.8, 0), (.76, .24), (.62, .25), (0, .2)], CAPA, 28, 14)
            tubo((x, y, z), (x, y + 1.7, z), .13, .09, 0x6e4636, 6)
            cor = ((0xf7a8c6, 0xf08fb5, 0xfcc3d8), (0xc9a6f2, 0xb690ea, 0xdcc4fa), (0xfde0ea, 0xf9c9da, 0xffffff))[tom]
            for q in range(34): blob(x + U(-.75, .75), y + U(1.6, 2.6), z + U(-.75, .75), U(.2, .36), cor, 10, .85, .3)
            miudo(True)
            for q in range(14): blob(x + .5 * cos(q * .45), y + .34, z + .5 * sin(q * .45), .11, ((0x57a552,), (0xffffff,), (0xffd45e,))[q % 3], 36)
            miudo(False)
            TRONCOS.append((x, z, .8, 1.6))
        # floreiras compridas ao pé do muro de cima, onde não há escada
        for u0, u1, y, fr in ((12.4, 15.2, H2, lambda u: ZP), (12.4, 15.8, H1, lambda u: ZP - fundo2(u)), (1.6, 3.2, H1, lambda u: ZP - fundo2(u) - 2.6)):
            n = int((u1 - u0) / .42)
            for k in range(n + 1):
                u = u0 + k * .42; x, z = CCX + s * u, fr(u) - .65
                if y == H1 and u < 3.3: continue
                box(x, y, z, .44, .22, .55, 0xb9aa92, 28); blob(x, y + .34, z, .24, (0x3f8a48, 0x57a552), 10, .75)
                miudo(True)
                for q in range(5): blob(x + U(-.2, .2), y + U(.45, .6), z + U(-.2, .2), .075, ((0xf48fb1,), (0xc39bf0,), (0xffd45e,), (0x8fb4ff,))[(k // 2) % 4], 36)
                miudo(False)
                TRONCOS.append((x, z, .3, .6))
