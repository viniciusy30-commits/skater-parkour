# -*- coding: utf-8 -*-
"""Santuário dos unicórnios (gramado de baixo, em volta da árvore encantada). Chamado por floresta.py.

Regras: o chão é a PRÓPRIA grama do térreo (nenhum tapete de outra cor por cima); muito espaço livre para
os dois andarem; só o que é grande tem colisão; nada abaixo da copa da árvore passa de ~5 m."""
import math

PI, TAU = math.pi, 2 * math.pi

ARVORE = (-19.0, 47.0)
LAGO = (-17.4, 33.6, 4.3, 5.4)                  # x, z, raio em x, raio em z
PASTO = (-12.8, 56.2, 4.8, 3.9)                 # o campo de capim mágico
NINHOS = ((-23.4, 28.8), (-7.4, 61.0))          # um em cada ponta: onde os unicórnios descansam (e de onde se monta)
CAPIM_MAGICO = 166 / 255                        # shader: balança e pulsa (só dentro desta área)

# o contorno acompanha a curva do gramado: (z, beirada oeste, beirada leste), já com a faixa de floresta descontada
Z0, Z1 = 24.5, 65.0
_Z = (24, 29, 35, 41, 47, 53, 59, 62, 65)
_O = (-28.8, -28.6, -27.8, -26.6, -24.8, -21.8, -16.8, -13.6, -10.2)
_L = (-9.4, -9.3, -9.0, -8.6, -7.8, -6.2, -3.8, -1.2, 2.4)


def _interp(v, z):
    z = min(max(z, _Z[0]), _Z[-1])
    for i in range(len(_Z) - 1):
        if z <= _Z[i + 1]:
            return v[i] + (v[i + 1] - v[i]) * (z - _Z[i]) / (_Z[i + 1] - _Z[i])
    return v[-1]


def faixa(z):
    """(x oeste, x leste) do santuário na altura z; as pontas são arredondadas"""
    o, l = _interp(_O, z), _interp(_L, z)
    e = min(1.0, max(0.0, min(z - Z0, Z1 - z) / 6.0))
    k = .45 + .55 * math.sqrt(1 - (1 - e) ** 2)
    m, h = (o + l) / 2, (l - o) / 2 * k
    h += .35 * math.sin(z * .55) * e
    return m - h, m + h


def dentro(x, z, margem=0.0):
    if not Z0 - margem < z < Z1 + margem: return False
    o, l = faixa(min(max(z, Z0), Z1))
    return o - margem < x < l + margem


def reservas():
    """círculos para as clareiras de bichos não caírem em cima"""
    return [((faixa(z)[0] + faixa(z)[1]) / 2, z, (faixa(z)[1] - faixa(z)[0]) / 2 + 1.0) for z in (30.0, 38.0, 46.0, 54.0, 60.0)]


def _contorno():
    zs = [Z0 + (Z1 - Z0) * i / 90 for i in range(91)]
    pts = [(faixa(z)[1], z) for z in zs]                                   # leste, descendo
    a, b = faixa(Z1); pts += [(b + (a - b) * i / 12, Z1) for i in range(1, 12)]
    pts += [(faixa(z)[0], z) for z in reversed(zs)]                        # oeste, subindo
    a, b = faixa(Z0); pts += [(a + (b - a) * i / 12, Z0) for i in range(1, 12)]
    pts.append(pts[0])
    acc = [0.0]
    for p, q in zip(pts, pts[1:]): acc.append(acc[-1] + math.dist(p, q))
    return pts, acc


def construir(F):
    R, MAT, J = F.R, F.MAT, F.J
    tri, quad, vara, elip, torno, roda, mul = F.tri, F.quad, F.vara, F.elip, F.torno, F.roda, F.mul
    entre, orbe, col, spot, D = F.torno_entre, F._orbe, F.col, F.spot, F.D
    CRIS, ORBE, SWAY, CHAMA, LUZ, BRILHO = F.CRIS, F.ORBE, F.SWAY, F.CHAMA, F.LUZ, F.BRILHO
    cx, cz = -16.3, 46.5
    lx, lz, lax, laz = LAGO
    px0, pz0, pax, paz = PASTO
    normal = lambda: (F.em(F.NORMAL), MAT.__setitem__(0, 0.0))
    detalhe = lambda: (F.em(F.DETALHE), MAT.__setitem__(0, 0.0))

    pts_c, acc = _contorno()
    PERIM = acc[-1]

    def borda(s_, recuo=0.0):
        """ponto a s_ metros ao longo do contorno, recuado para dentro; devolve (x, z, normal para fora)"""
        s_ %= PERIM
        i = 0
        while acc[i + 1] < s_: i += 1
        (ax, az), (bx, bz) = pts_c[i], pts_c[i + 1]
        u = (s_ - acc[i]) / max(1e-6, acc[i + 1] - acc[i])
        x, z = ax + (bx - ax) * u, az + (bz - az) * u
        tx, tz = bx - ax, bz - az; l = math.hypot(tx, tz) or 1
        nx, nz = tz / l, -tx / l
        if dentro(x + nx * .4, z + nz * .4, -.1): nx, nz = -nx, -nz
        x, z = x - nx * recuo, z - nz * recuo
        cx_ = sum(faixa(min(max(z, Z0), Z1))) / 2
        for _ in range(40):
            if D(x, z) >= .7: break
            x += (cx_ - x) * .06
        return x, z, (nx, nz)

    # onde o contorno cruza a entrada (leste, z = 46.5)
    S_ENTRA = min((i * .2 for i in range(int(PERIM * 5))), key=lambda v: math.dist(borda(v)[:2], (faixa(46.5)[1], 46.5)))

    def na_entrada(v, folga):
        return abs((v - S_ENTRA + PERIM / 2) % PERIM - PERIM / 2) < folga

    def raio_lago(t):
        d = math.atan2(math.sin(t), math.cos(t))                            # uma cintura no lado leste
        return 1 - .2 * math.exp(-(d / .55) ** 2) + .07 * math.sin(3 * t + .6) + .04 * math.sin(5 * t)

    def lago(t, k, y):
        r = raio_lago(t) * k
        return (lx + lax * r * math.cos(t), y, lz + laz * r * math.sin(t))

    def no_lago(x, z, m=0.0):
        t = math.atan2((z - lz) / laz, (x - lx) / lax)
        return math.hypot((x - lx) / lax, (z - lz) / laz) < raio_lago(t) + m / laz

    def cacho(x, y, z, comp, cor):
        glicinia(F, x, y, z, comp, cor)

    def curva(pts, r0, r1, cor, n=7):
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            u, v = i / (len(pts) - 1), (i + 1) / (len(pts) - 1)
            vara(a, b, r0 + (r1 - r0) * (u + v) / 2, cor, n)

    def buque(c, r, tons):
        """maciço de flores com os mesmos tufos e florzinhas das copas"""
        P = F.P
        F._bolha(c, r * .75, (0, .3, 0), tons[0], tons[2], tons[1], F._ICO20, False)
        for j in range(9):
            a = j * 2.39996 + c[1]; v = 1 - 1.75 * (j + .5) / 9; h = math.sqrt(1 - v * v)
            f = (h * math.cos(a), v, h * math.sin(a))
            q = (c[0] + r * .72 * f[0], c[1] + r * .6 * f[1], c[2] + r * .72 * f[2])
            F._bolha(q, r * .38, f, tons[j % 3], tons[2], tons[1], F._ICO20)
            P._flor(F._M(), tuple(q[i] + f[i] * r * .45 for i in range(3)), f, .11, tons[2], 0xfff6fa, a, F.COPA)
        MAT[0] = 0.0

    def musgo(x, y, z, r):
        for j in range(5):
            a = j * 2.39996 + x
            d = r * .55 * math.sqrt(j / 5)
            elip((x + d * math.cos(a), y - .05 * j / 5, z + d * math.sin(a)), r * .42, r * .2, r * .36, (0x6fa85a, 0x5f9a52, 0x82b866)[j % 3], a, 7, 4)

    # ---------------------------------------------------------- 1) a demarcação: calçadinha em mosaico
    normal()
    n = int(PERIM / .52)
    for i in range(n):
        v = i * PERIM / n
        if na_entrada(v, 2.2): continue
        for lado, recuo, rr in ((0, 0.0, .27), (1, .46, .13)):
            x, z, _ = borda(v + lado * .26, recuo)
            x += R.uniform(-.04, .04); z += R.uniform(-.04, .04)
            torno(x, 0, z, [(rr, 0), (rr * .9, .045), (0, .055)], R.choice((0xe9e0f2, 0xd9cde8, 0xf3ecdc)), 7)
        if i % 10 == 5:
            x, z, _ = borda(v)
            for j in range(4):
                a = j * PI / 2 + i
                tri((x + .25 * math.cos(a), .06, z + .25 * math.sin(a)), (x + .07 * math.cos(a - 1.2), .062, z + .07 * math.sin(a - 1.2)),
                    (x + .07 * math.cos(a + 1.2), .062, z + .07 * math.sin(a + 1.2)), 0xffd978, .85)
    n = int(PERIM / .6)
    for i in range(n):
        v = i * PERIM / n
        if na_entrada(v, 2.6): continue
        x, z, _ = borda(v, -.55)
        if D(x, z) < .35: continue
        detalhe()
        if i % 4 == 0: F.campanula_luz(x, z, CRIS[(i // 4) % 3])
        else: F.flores(x, z, (0xc9a6ff, 0xff9fd0, 0x8fe8ff)[(i // 9) % 3], 4, .24)

    # ---------------------------------------------------------- 2) as pedras rúnicas e o cordão de luz
    topos = []
    quantas = int((PERIM - 8.0) / 7.2)
    for k in range(quantas):
        normal()
        x, z, (ox, oz) = borda(S_ENTRA + 4.0 + k * (PERIM - 8.0) / (quantas - 1), .1)
        h = 1.55 + .45 * (k % 2)
        fx, fz = -ox, -oz
        sx, sz = -fz, fx
        for j in range(5):
            a = j * TAU / 5 + k
            elip((x + .42 * math.cos(a), .06, z + .42 * math.sin(a)), .2, .12, .17, (0x8d86a8, 0xa49dbd, 0x77718f)[j % 3], a, 7, 4)
        torno(x, 0, z, [(.34, 0), (.3, h * .35), (.24, h * .8), (.13, h), (0, h + .06)], (0x9a93b4, 0x8a83a6)[k % 2], 6)
        torno(x, h * .97, z, [(.15, 0), (.1, .08), (0, .1)], 0x6fa85a, 6)
        cor = CRIS[k % 3]
        for a_, b_ in (((-.1, .3), (.1, .46)), ((0, .42), (0, .74)), ((-.11, .72), (0, .6)), ((.11, .72), (0, .6))):
            def q(p):
                y = p[1] * h
                r = .31 - .09 * max(0, p[1] - .3) + .012
                return (x + fx * r + sx * p[0], y, z + fz * r + sz * p[0])
            vara(q(a_), q(b_), .022, cor, 4, .85)
        yc = h + .34
        torno(x, yc, z, [(0, 0), (.13, .2), (0, .48)], cor, 6, ORBE)
        col(x, z, .34, h)
        topos.append((x, yc, z))
        if k % 4 == 0: F.LUZES.append((x + fx * .5, 1.0, z + fz * .5))
        if k % 2:
            detalhe()
            F.cogumelos(x + sx * .75, z + sz * .75, True)
    normal()
    for a, b in zip(topos, topos[1:]):
        m = max(6, int(math.dist(a, b) / .38))
        for i in range(1, m):
            u = i / m
            orbe(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - .75 * 4 * u * (1 - u), a[2] + (b[2] - a[2]) * u,
                 .028 + .018 * (i % 3 == 0), (0xfff1b8, 0x9fe8ff, 0xffc4e4)[i % 3])

    # ---------------------------------------------------------- 3) o portal da lua, na entrada (lado da escada)
    normal()
    ex = faixa(46.5)[1] - .1
    cz = 46.5
    ALT = 4.7
    def arco(u, fio):
        a = PI * u
        tor = 16 * u + fio * TAU / 3
        r = .11 * (1 - .4 * math.sin(a))
        return (ex + r * math.cos(tor), ALT * math.sin(a) ** .62 if 0 < u < 1 else 0.0, cz - 2.35 * math.cos(a) + r * math.sin(tor))
    for fio in range(3):
        curva([arco(i / 36, fio) for i in range(37)], .115, .115, J.CASCA[fio % 3], 6)
    for lado in (-1, 1):
        z = cz + 2.35 * lado
        for j in range(5):
            a = j * TAU / 5 + lado
            entre((ex + .12 * math.cos(a), .55, z + .12 * math.sin(a)), (ex + .7 * math.cos(a), 0, z + .7 * math.sin(a)), .14, .03, J.CASCA[j % 2], 6)
        F._cristais(ex + .15, z + .95 * lado, 1.5, 0 if lado < 0 else 1, 5)
        F._cristais(ex - .55, z + .55 * lado, .85, 2, 4, False)
        col(ex, z, .34, 2.6)
    for i in range(5, 32, 2):
        u = i / 36
        p = arco(u, 0)
        if i % 4 == 1 and abs(u - .5) > .08:
            buque((p[0], p[1] + .08, p[2]), .36 + .08 * (i % 3 == 0), ((0xf29ac4, 0xffc4e4, 0xd977ad), (0xb79af0, 0xd8c6ff, 0x9a7ad8))[(i // 4) % 2])
        if p[1] > 3.1 and abs(u - .5) > .04:
            cacho(ex + .12 * (i % 2), p[1] - .15, p[2], .65 + .45 * ((i * .618) % 1), (0xffb6d9, 0xc9a6ff, 0x9fe8ff)[(i // 2) % 3])
    ly = ALT + .95                                                         # a lua crescente, no plano do portal
    ant = None
    for i in range(21):
        a = math.radians(55 + i * 250 / 20); g = math.sin(PI * i / 20)
        fora = (ex, ly + .72 * math.sin(a), cz + .72 * math.cos(a))
        dentro_ = (ex, ly + (.72 - .34 * g) * math.sin(a), cz + (.72 - .34 * g) * math.cos(a) + .06 * g)
        if ant:
            for dx in (-.07, .07):
                quad((ant[0][0] + dx, ant[0][1], ant[0][2]), (fora[0] + dx, fora[1], fora[2]),
                     (dentro_[0] + dx, dentro_[1], dentro_[2]), (ant[1][0] + dx, ant[1][1], ant[1][2]), 0xffe6a0, .85)
        ant = (fora, dentro_)
    for i in range(8):
        a = i * TAU / 8
        tri((ex, ly + .34 * math.sin(a), cz + .34 * math.cos(a)), (ex, ly + .08 * math.sin(a - 1.3), cz + .08 * math.cos(a - 1.3)),
            (ex, ly + .08 * math.sin(a + 1.3), cz + .08 * math.cos(a + 1.3)), 0xffffff, LUZ)
    for i in range(14):
        a = i * 2.39996
        orbe(ex + .3 * math.sin(a * 3), ly + 1.1 * math.sin(a), cz + 1.25 * math.cos(a), .032, 0xfff1b8)
    F.LUZES.append((ex, 3.2, cz))
    spot(F.VAGALUMES, ex, 1.8, cz, 0, 18)

    # ---------------------------------------------------------- 4) o lago: água em degradê, ilha, margem
    normal()
    N = 56
    cores_ = (0x2b63b4, 0x2f86c8, 0x45b6d8, 0x86e6e2)
    def degrade(u):
        i = min(2, int(u * 3)); f = u * 3 - i
        return sum(int((cores_[i] >> s_ & 255) * (1 - f) + (cores_[i + 1] >> s_ & 255) * f) << s_ for s_ in (16, 8, 0))
    faixas = [(j / 12, (j + 1) / 12, degrade(j / 11)) for j in range(12)]
    for i in range(N):
        t, u = i * TAU / N, (i + 1) * TAU / N
        for a, b, cor in faixas:
            if a == 0: tri((lx, .06, lz), lago(u, b, .06), lago(t, b, .06), cor, .53); continue
            quad(lago(t, a, .06), lago(u, a, .06), lago(u, b, .06), lago(t, b, .06), cor, .53)
        quad(lago(t, 1.0, .062), lago(u, 1.0, .062), lago(u, 1.05, .062), lago(t, 1.05, .062), 0xeefcff, .53)
        quad(lago(t, 1.05, .062), lago(u, 1.05, .062), lago(u, 1.17, .012), lago(t, 1.17, .012), 0xd9cfc0, 0.0)
    for i in range(84):                                                    # pedrinhas roliças, de vários tamanhos
        t = i * TAU / 84 + R.uniform(-.02, .02)
        p = lago(t, 1.1 + R.uniform(-.02, .05), 0)
        g = R.uniform(.12, .24) * (1.7 if i % 9 == 4 else 1.0)
        elip((p[0], g * .25, p[2]), g * 1.2, g * .7, g, R.choice((0xbdb6d0, 0xd6d0e3, 0x9d96b6, 0xc8b8c8)), R.uniform(0, PI), 7, 4)
        if i % 9 == 4: musgo(p[0], g * .9, p[2], g)
        if i % 3 == 1:                                                     # florzinhas e tufos entre as pedras
            q = lago(t, 1.3, 0)
            detalhe()
            if i % 2: F.flores(q[0], q[2], (0xffb0d8, 0xfffaf2, 0xc9a6ff)[i % 3], 4, .22)
            else: F.capim(q[0], q[2])
            normal()
        if i % 21 == 10:
            q = lago(t, 1.28, 0)
            F._cristais(q[0], q[2], .75, i, 4, False)
    for i in range(11):                                                    # juncos e taboas
        t = .2 + i * TAU / 11 + R.uniform(-.1, .1)
        if abs(math.sin(t)) < .35: continue                                  # as pontas da travessia
        p = lago(t, 1.02, 0)
        for j in range(9):
            x, z = p[0] + R.uniform(-.3, .3), p[2] + R.uniform(-.3, .3); h = R.uniform(.45, .95)
            MAT[0] = F.VENTO
            tri((x - .025, 0, z), (x + .025, 0, z), (x + R.uniform(-.1, .1), h, z + R.uniform(-.1, .1)), R.choice((0x4f9e58, 0x69b86a, 0x3c8a68)))
            if j % 3 == 0:
                torno(x, h * .72, z, [(0, 0), (.035, .03), (.035, .19), (0, .23)], 0x8a5a48, 6)
        MAT[0] = 0.0
    for i in range(20):                                                    # vitórias-régias e lótus acesas
        t = i * 2.39996 + .3; k = .25 + .6 * ((i * .618) % 1)
        p = lago(t, k, .085)
        if abs(p[2] - lz) < 1.0: continue
        a = i * 1.7
        r = .36 if i % 3 else .26
        for j in range(11):
            u, v = a + j * .52, a + (j + 1) * .52
            tri(p, (p[0] + r * math.cos(v), .085, p[2] + r * math.sin(v)), (p[0] + r * math.cos(u), .085, p[2] + r * math.sin(u)), 0x3f9a62 if j % 2 else 0x4aad6c)
        if i % 2:
            cor = (0xffb0d8, 0xd8b4ff, 0xfffaf2)[(i // 2) % 3]
            roda((p[0], .1, p[2]), 9, .28, .11, .1, cor, a)
            roda((p[0], .12, p[2]), 7, .2, .09, .19, mul(cor, 1.08), a + .4)
            torno(p[0], .12, p[2], [(0, 0), (.05, .06), (0, .15)], 0xfff1b8, 6, CHAMA)
    oeste, leste = lago(PI, 1.04, 0)[0], lago(0.0, 1.04, 0)[0]             # pedras de travessia pela cintura
    m = int((leste - oeste) / .82)
    for i in range(m + 1):
        x = oeste + (leste - oeste) * i / m
        torno(x, 0, lz + .28 * math.sin(i * 1.1), [(.35, 0), (.32, .11), (0, .125)], (0xe4dbec, 0xd5cbe0)[i % 2], 9)
    for i in range(14):
        a = i * 2.39996; r = .25 + .65 * ((i * .618) % 1)
        orbe(lx + lax * r * math.cos(a), .55 + .9 * ((i * .414) % 1), lz + laz * r * math.sin(a), .03, (0xfff1b8, 0x9fe8ff, 0xffc4e4)[i % 3])
    F.LUZES.append((lx, 1.0, lz - 2.4)); F.LUZES.append((lx, 1.0, lz + 2.4))
    for dz in (-2.7, 2.7):
        spot(7, lx, .07, lz + dz, 0.0, 1.6)                                # peixes (FlorestaBichos.kt)
    spot(F.BORBOLETA, lx + 2, 1.0, lz + 1, 0, 8); spot(F.VAGALUMES, lx, 1.0, lz, 0, 34)

    # ---------------------------------------------------------- 6) o pasto de capim mágico
    def tufo(x, z, alto, ponta):
        for i in range(7):
            a = i * 2.39996 + x * 3
            b = J.rumo((x, 0, z), a, R.uniform(0, .11))
            h = alto * R.uniform(.7, 1.15)
            m = J.rumo(b, a, .07, h * .62); p = J.rumo(b, a, R.uniform(.16, .3), h)
            MAT[0] = 0.0
            quad(J.rumo(b, a + PI / 2, .032), J.rumo(b, a - PI / 2, .032), J.rumo(m, a - PI / 2, .024), J.rumo(m, a + PI / 2, .024),
                 R.choice((0x2f9a78, 0x3bb08a, 0x2a8a86)), CAPIM_MAGICO if i % 2 else 0.0)
            tri(J.rumo(m, a + PI / 2, .024), J.rumo(m, a - PI / 2, .024), p, ponta, CAPIM_MAGICO)
    for i in range(330):
        a = i * 2.39996; r = math.sqrt((i + .5) / 330)
        x, z = px0 + pax * r * math.cos(a), pz0 + paz * r * math.sin(a)
        if D(x, z) < .4: continue
        F.em(F.NORMAL if i % 2 == 0 else F.DETALHE)
        ponta = (0x9ffff0, 0xc9b2ff, 0x8fe8ff, 0xffb8e6)[int(2 + 1.9 * math.sin(x * .9) * math.cos(z * .8)) % 4]
        tufo(x, z, .62 if i % 11 else .9, ponta)
        if i % 11 == 0:                                                    # espigas de estrela
            normal()
            for j in range(3):
                q = (x + .1 * math.cos(j * 2.1), .92 + .13 * j, z + .1 * math.sin(j * 2.1))
                vara((x, .1, z), q, .008, 0x3bb08a, 3)
                torno(q[0], q[1] - .05, q[2], [(0, 0), (.055, .06), (0, .14)], 0xfff1b8, 4, LUZ)
    normal()
    for i in range(22):
        a = i * 2.39996; r = math.sqrt((i + .5) / 22)
        orbe(px0 + pax * r * math.cos(a), .9 + 1.1 * ((i * .618) % 1), pz0 + paz * r * math.sin(a), .032, (0x9ffff0, 0xfff1b8, 0xd8b4ff)[i % 3])
    F.LUZES.append((px0, 1.0, pz0))
    spot(F.BORBOLETA, px0, .9, pz0, 0, 8); spot(F.VAGALUMES, px0, 1.1, pz0, 0, 30)

    # ---------------------------------------------------------- 7) os dois ninhos, com um arco de galho por trás
    for k, (nx, nz) in enumerate(NINHOS):
        normal()
        fora = math.atan2(nz - ARVORE[1], nx - ARVORE[0])
        tons = ((0xffc4e4, 0xffe3f1, 0xf29ac4), (0xbfe9ff, 0xe4f6ff, 0x9db8ff))[k]
        for fio in range(2):                                               # trança de cipó
            pts = []
            for i in range(49):
                t = i * TAU / 48
                r = 1.75 + .09 * math.sin(t * 9 + fio * PI)
                pts.append((nx + r * math.cos(t), .13 + .08 * math.cos(t * 9 + fio * PI), nz + r * math.sin(t)))
            curva(pts, .08, .08, J.CASCA[fio], 5)
        for i in range(26):
            a = i * TAU / 26
            p = (nx + 1.78 * math.cos(a), .2, nz + 1.78 * math.sin(a))
            J.folha(p, a + .9, .3, .1, .25, 0x4aa86a); J.folha(p, a - .8, .26, .09, .3, 0x5cb87a)
            if i % 2 == 0: roda((p[0], .27, p[2]), 6, .15, .08, .05, tons[(i // 2) % 3], a)
        for i in range(230):                                               # cama de pétalas macias
            a = R.uniform(0, TAU); d = 1.55 * math.sqrt(R.random())
            x, z = nx + d * math.cos(a), nz + d * math.sin(a); g = R.uniform(0, TAU); y = .02 + .07 * R.random()
            c, s = .14 * math.cos(g), .14 * math.sin(g)
            tri((x - c, y, z - s), (x + s * .6, y + .025, z - c * .6), (x + c, y + .01, z + s), R.choice(tons))
        def galho(u):
            a = fora + (u - .5) * 2.0
            return (nx + 2.2 * math.cos(a), .05 + 3.0 * math.sin(PI * u) ** .7 if 0 < u < 1 else .05, nz + 2.2 * math.sin(a))
        pts = [galho(i / 20) for i in range(21)]
        curva(pts, .11, .11, J.CASCA[1], 6)
        curva([(p[0] + .08 * math.sin(i * 1.3), p[1] + .09 * math.cos(i * 1.3), p[2]) for i, p in enumerate(pts)], .055, .055, J.CASCA[0], 5)
        for i in (5, 8, 12, 15):
            buque(pts[i], .36, tons)
        for i in (7, 9, 10, 11, 13):
            cacho(pts[i][0], pts[i][1] - .1, pts[i][2], .7 + .3 * ((i * .618) % 1), tons[i % 3])
        for u in (0, 20):
            p = pts[u]
            F._cristais(p[0], p[2], 1.2, k + u // 20, 5)
        orbe(nx + 2.2 * math.cos(fora), 3.75, nz + 2.2 * math.sin(fora), .16, tons[1])
        F.LUZES.append((nx, 1.4, nz))
        spot(F.VAGALUMES, nx, 1.2, nz, 0, 18)

    # ---------------------------------------------------------- 8) cogumelos gigantes e flores-lanterna
    def gigante(x, z, h, cor):
        normal()
        torno(x, 0, z, [(h * .17, 0), (h * .11, h * .3), (h * .09, h * .74)], 0xfff1e0, 10)
        torno(x, h * .66, z, [(h * .09, .06 * h), (h * .44, 0)], 0xf6e2f4, 16, .42)          # lamelas acesas
        torno(x, h * .66, z, [(h * .46, 0), (h * .43, h * .12), (h * .29, h * .27), (0, h * .34)], cor, 16, .36)
        for i in range(9):
            a = i * 2.39996; f = (i % 3) / 3
            r, y = h * (.4 - .2 * f), h * (.66 + .15 + .14 * f)
            elip((x + r * math.cos(a), y, z + r * math.sin(a)), h * .05, h * .025, h * .05, 0xfffaf2, a, 7, 3, BRILHO)
        for i in range(5):
            a = i * TAU / 5
            orbe(x + h * .5 * math.cos(a), h * (.3 + .08 * i), z + h * .5 * math.sin(a), .028, 0xfff1b8)
        col(x, z, h * .12, h * .7)
    for x, z, h, cor in ((-24.6, 40.2, 2.4, 0xb184f0), (-25.2, 42.0, 1.4, 0xff8fc4), (-23.4, 39.0, 1.0, 0x6fd8f0),
                         (-19.2, 58.0, 1.9, 0x6fd8f0), (-18.0, 59.2, 1.1, 0xb184f0), (-10.8, 27.2, 1.7, 0xff8fc4),
                         (-11.6, 28.6, 1.0, 0xb184f0), (-2.8, 59.6, 1.5, 0xb184f0)):
        if D(x, z) > .7: gigante(x, z, h, cor)

    def lanterna(x, z, h, cor, a):
        normal()
        pts = [(x, 0, z), J.rumo((x, 0, z), a, .05, h * .5), J.rumo((x, 0, z), a, .2, h * .85), J.rumo((x, 0, z), a, .48, h),
               J.rumo((x, 0, z), a, .72, h * .9)]
        curva(pts, .07, .035, 0x3f8a5a, 6)
        for j in range(3): J.folha((x, .05, z), a + j * TAU / 3, .8, .22, .45, (0x3f9a62, 0x4aa86a, 0x2f8a68)[j])
        J.folha(pts[1], a + 2.4, .45, .13, .35, 0x4aa86a)
        q = pts[-1]
        torno(q[0], q[1] - .46, q[2], [(.27, 0), (.2, .1), (.18, .28), (.09, .42), (0, .46)], cor, 9, BRILHO)
        for j in range(5):
            b = j * TAU / 5
            tri((q[0] + .27 * math.cos(b), q[1] - .46, q[2] + .27 * math.sin(b)), (q[0] + .27 * math.cos(b + 1.26), q[1] - .46, q[2] + .27 * math.sin(b + 1.26)),
                (q[0] + .34 * math.cos(b + .63), q[1] - .62, q[2] + .34 * math.sin(b + .63)), mul(cor, 1.1), BRILHO)
        torno(q[0], q[1] - .66, q[2], [(0, 0), (.07, .08), (0, .2)], 0xfff1b8, 6, CHAMA)
        col(x, z, .1, h)
    for i, (x, z, h) in enumerate(((-10.0, 42.8, 2.2), (-10.4, 41.4, 1.6), (-9.0, 50.4, 1.9), (-19.6, 55.0, 2.1), (-23.6, 52.0, 1.8),
                                   (-25.8, 34.0, 2.0), (-10.8, 34.6, 1.9), (-10.2, 63.0, 1.7))):
        if D(x, z) > .7: lanterna(x, z, h, (0xffa8d4, 0xc4a0ff, 0x8fe0ff)[i % 3], math.atan2(46.0 - z, -15.0 - x))

    # ---------------------------------------------------------- 9) caminhos de pedras-lua
    trechos = (((ex + 1.6, 46.5), (-10.0, 46.9), (-12.8, 46.2), (-15.6, 47.0)),
               ((-11.0, 46.4), (-11.4, 43.0), (-10.9, 39.0), (-11.6, 35.2), (-12.6, 33.8)),
               ((-22.0, 33.4), (-23.0, 31.4), (-23.3, 30.8)),
               ((-11.0, 46.9), (-11.4, 49.4), (-12.6, 51.6)),
               ((-8.4, 57.4), (-7.6, 59.0)))
    caminho = []
    for tr in trechos:
        for (ax, az), (bx, bz) in zip(tr, tr[1:]):
            n = max(1, round(math.hypot(bx - ax, bz - az) / .72))
            for i in range(n):
                u = i / n
                caminho.append((ax + (bx - ax) * u, az + (bz - az) * u))
    normal()
    for i, (x, z) in enumerate(caminho):
        if D(x, z) < .5: continue
        x += R.uniform(-.09, .09); z += R.uniform(-.09, .09)
        torno(x, 0, z, [(.34, 0), (.3, .045), (0, .052)], (0xe9e0f2, 0xd9cde8)[i % 2], 9)
        for j in range(2):
            a = R.uniform(0, TAU)
            torno(x + .46 * math.cos(a), 0, z + .46 * math.sin(a), [(.09, 0), (0, .04)], 0xcfc4e0, 6)

    # ---------------------------------------------------------- 10) o chão: a mesma grama e musgo de fora, com flores
    def vago(x, z, m=0.0):
        if not dentro(x, z, -.6) or D(x, z) < .3: return False
        if math.hypot(x - ARVORE[0], z - ARVORE[1]) < 1.9 + m or no_lago(x, z, .6 + m): return False
        if ((x - px0) / (pax + .3)) ** 2 + ((z - pz0) / (paz + .3)) ** 2 < 1: return False
        if any(math.hypot(x - a, z - b) < 1.95 + m for a, b in NINHOS): return False
        return all(math.hypot(x - a, z - b) > .5 + m for a, b in caminho)
    for x, z in F.poisson(2.7, lambda x, z: dentro(x, z) and D(x, z) > .5):
        normal()
        F.disco(x, z, min(R.uniform(.9, 1.6), D(x, z)), .012 + R.uniform(0, .006), R.choice((0x6da84e, 0x72ae52, 0x68a250)), F.GRAMA, 18, .2)
    cores = (0xf792b4, 0xfffaf2, 0x9d7ade, 0xc9a6ff, 0x8fe8ff, 0xff9fd0)
    for i, (x, z) in enumerate(F.poisson(1.1, lambda x, z: vago(x, z))):
        detalhe()
        mancha = int((math.sin(x * .55 + z * .2) + math.sin(z * .47 - x * .31) + 2.1) * 2.2) % len(cores)
        k = R.random()
        if k < .5:
            F.flores(x, z, cores[mancha], 4, R.uniform(.14, .26))
            for _ in range(3):
                qx_, qz_ = x + R.uniform(-.45, .45), z + R.uniform(-.45, .45)
                if vago(qx_, qz_, -.2): roda((qx_, .05, qz_), 5, .07, .042, .012, R.choice((cores[mancha], 0xfffaf2)), R.uniform(0, TAU))
        elif k < .86: F.capim(x, z)
        elif k < .9: F.lavanda(x, z, 0xb08cff)
        elif k < .925: F.cogumelos(x, z, True)
        else: F.samambaia(x, z, R.uniform(.45, .7))
    # ---------------------------------------------------------- 11) a floresta continua abraçando as duas beiradas
    plantadas = []
    v = 0.0
    while v < PERIM:
        x, z, (ox, oz) = borda(v)
        if not na_entrada(v, 5.0):
            for fora in (2.3, 2.0, 1.7):
                qx_, qz_ = x + ox * fora, z + oz * fora
                if D(qx_, qz_) > .9 and all(math.hypot(qx_ - a, qz_ - b) > 3.6 for a, b in plantadas):
                    normal()
                    leste_ = ox > .5                                          # do lado do caminho: baixas, para não tampar a vista
                    F.cerejeira(qx_, qz_, R.uniform(.5, .6) if leste_ else None)
                    plantadas.append((qx_, qz_))
                    break
        v += 2.2
    F.em(F.NORMAL); MAT[0] = 0.0


def glicinia(F, x, y, z, comp, cor):
    """cacho pendente e cheio (tufos que se sobrepõem e afinam), balança com o vento"""
    claro = F.P._mistura(cor, 0xffffff, .6); escuro = F.P._mistura(cor, 0x2a2060, .35)
    F.MAT[0] = F.COPA
    F.vara((x, y + .25, z), (x, y - comp * .7, z), .014, 0x6fae78, 3)
    n = max(4, int(comp / .16))
    for i in range(n):
        u = i / n
        r = .2 * (1 - u) + .055
        a = i * 2.4 + x * 3
        F._bolha((x + r * .35 * math.cos(a), y - comp * u, z + r * .35 * math.sin(a)), r, (math.cos(a) * .6, .3, math.sin(a) * .6),
                 F.P._mistura(cor, claro, u), escuro, claro, F._ICO20, False)
    F.torno(x, y - comp - .12, z, [(0, 0), (.04, .05), (0, .11)], 0xf4feff, 6, F.CHAMA)
    F.MAT[0] = 0.0


def arvore(F, x, z):
    """a árvore da lua: tronco prateado torcido com raízes que nascem dele, galhos abertos e uma copa larga azul e lilás"""
    R, MAT, J, P = F.R, F.MAT, F.J, F.P
    F.em(F.NORMAL); MAT[0] = 0.0
    CASCAS = (0xd9d0e8, 0xc4b8da, 0xe8e2f2, 0xb3a6cc)
    N, NH, H = 40, 26, 5.6

    def anel(j):
        h = H * (j / NH) ** 1.35
        base = .7 - .12 * min(1, h / 3) + .95 * math.exp(-h / .42) + .18 * max(0, (h - 3.8) / 1.8) ** 2
        if h > 5.0: base *= 1 - .6 * (h - 5.0) / .6
        pts = []
        for i in range(N):
            a = i * TAU / N
            lobo = math.cos(5 * (a - .42 * h))
            r = base * (1 + (.1 + .75 * math.exp(-h / .55)) * max(0.0, lobo) ** 2 - .07 * max(0.0, -lobo))
            pts.append((x + r * math.cos(a) + .14 * math.sin(h * .8), h - (.06 if j == 0 else 0), z + r * math.sin(a)))
        return h, pts
    ha, A = anel(0)
    for j in range(1, NH + 1):
        hb, B = anel(j)
        for i in range(N):
            k = (i + 1) % N
            lobo = math.cos(5 * ((i + .5) * TAU / N - .42 * (ha + hb) / 2))
            F.quad(A[i], A[k], B[k], B[i], CASCAS[(i // 2) % 3 if lobo > -.3 else 3], 0.0)
        ha, A = hb, B

    for k in range(5):                                                     # veias de luz: fitas lisas nos sulcos do tronco
        ant = None
        for j in range(41):
            h = .3 + 4.3 * j / 40
            a = .42 * h + (2 * k + 1) * PI / 5
            base = .7 - .12 * min(1, h / 3) + .95 * math.exp(-h / .42) + .18 * max(0, (h - 3.8) / 1.8) ** 2
            r = base * .93 + .03
            w = .045 * math.sin(PI * j / 40) + .006
            c = (x + r * math.cos(a) + .14 * math.sin(h * .8), h, z + r * math.sin(a))
            par = ((c[0] - w * math.sin(a), h, c[2] + w * math.cos(a)), (c[0] + w * math.sin(a), h, c[2] - w * math.cos(a)))
            if ant: F.quad(ant[0], ant[1], par[1], par[0], 0x8ff4ff, .85)
            ant = par

    def tubo(pts, r0, r1, n=9):
        aneis = []
        for i, c in enumerate(pts):
            a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            t = P._unit(tuple(b[k] - a[k] for k in range(3)))
            u = P._unit((-t[2], 0.0, t[0]))
            w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
            r = r0 + (r1 - r0) * i / (len(pts) - 1)
            aneis.append([tuple(c[k] + r * (u[k] * math.cos(j * TAU / n) + w[k] * math.sin(j * TAU / n)) for k in range(3)) for j in range(n)])
        for A_, B_ in zip(aneis, aneis[1:]):
            for j in range(n):
                F.quad(A_[j], A_[(j + 1) % n], B_[(j + 1) % n], B_[j], CASCAS[j % 3], 0.0)

    for i in range(7):                                                     # galhos principais, em curva
        a = i * TAU / 7 + .25
        d = 5.0 - .5 * (i % 2)
        def p(r, h, da=0.0): return (x + r * math.cos(a + da), h, z + r * math.sin(a + da))
        g = F._bez(p(.15, 3.5 + .25 * (i % 3)), p(.7, 5.6, -.15), p(2.6, 6.0 + .3 * (i % 2), .2), p(d, 7.3), 14)
        tubo(g, .36, .07)
        g2 = F._bez(g[7], p(2.4, 6.9, .45), p(3.0, 7.6, .55), p(3.4, 8.3, .6), 8)
        tubo(g2, .14, .04, 6)
    tubo(F._bez((x, 4.4, z), (x - .3, 6.4, z + .2), (x + .3, 7.6, z - .2), (x, 9.0, z), 10), .42, .1)
    F.col(x, z, 1.15, H)

    tons = P.TONS
    P.TONS = tons + ((0x5c9ce0, 0x78d0e6, 0xe4fdff), (0x8c7ad8, 0xb4a4f4, 0xf4efff))
    AZUL, LILAS = len(tons), len(tons) + 1
    vol = [((0, 9.5, 0), 2.5, LILAS)]
    for i in range(6):
        a = i * TAU / 6 + .5
        vol.append(((2.9 * math.cos(a), 8.55 + .3 * (i % 2), 2.9 * math.sin(a)), 2.0, AZUL if i % 3 else LILAS))
    for i in range(11):
        a = i * TAU / 11 + .25
        d = 5.0 + .35 * (i % 2)
        vol.append(((d * math.cos(a), 7.45 + .35 * ((i * 2) % 3) / 2, d * math.sin(a)), 1.45, LILAS if i % 4 == 1 else AZUL))
    antes = J.V
    vg = [(c[0], c[1], c[2], r, k) for c, r, k in vol]
    estado = R.getstate(); niveis = []
    for nivel in (0, 1):
        J.V = []; ico = (P.ICO_V, P.ICO_F); m = F._Mp()
        if nivel: P.ICO_V, P.ICO_F = F._ICO20
        P.copa_grande(m, vg, 6.2, 11.4)
        P.ICO_V, P.ICO_F = ico
        niveis.append(J.V)
    niveis.append(F._bolhas([v[:4] for v in vg], P.TONS[AZUL]))
    P.TONS = tons
    R.setstate(estado); J.V = antes
    F.MODELOS.append(tuple(niveis)); F.INST.append((x, z, len(F.MODELOS) - 1, 7.2, 12.5))

    F.em(F.NORMAL); MAT[0] = 0.0
    for i in range(46):                                                    # cortina de glicínias sob a copa
        a = i * 2.39996; d = 2.2 + 3.5 * math.sqrt((i + .5) / 46)
        topo = 7.7 - .2 * d
        comp = min(topo - 3.3, .9 + 1.7 * ((i * .618) % 1))
        glicinia(F, x + d * math.cos(a), topo, z + d * math.sin(a), comp, (0x8fe0ff, 0xb7a2f8, 0xdff8ff, 0x9fb8ff)[i % 4])
    for i in range(16):                                                    # cogumelinhos e florzinhas no pé
        a = i * TAU / 16 + .2; d = 2.3 + .35 * (i % 3)
        if i % 2: F.cogumelo(x + d * math.cos(a), z + d * math.sin(a), .2 + .08 * (i % 3), F.CRIS[i % 3], True)
        else: F.flores(x + d * math.cos(a), z + d * math.sin(a), (0xfffaf2, 0x8fe8ff, 0xc9a6ff)[i % 3], 5, .24)
        MAT[0] = 0.0
    for i in range(60):
        a = i * 2.39996; d = 1.7 + 4.8 * ((i * .618) % 1)
        F._orbe(x + d * math.cos(a), 1.2 + 3.0 * ((i * .414) % 1), z + d * math.sin(a), .03 + .025 * (i % 3 == 0), (0xfff1b8, 0x9fe8ff, 0xd8c6ff)[i % 3])
    F.petalas(x, z, 6.0, (0xd6fbff, 0x9fd8ff, 0xc9b8ff), 380)
    F.LUZES.append((x + 2.2, 2.0, z))
    F.spot(F.VAGALUMES, x, 2.4, z, 0, 50); F.spot(F.BORBOLETA, x + 3, 1.3, z, 0, 14); F.spot(F.PASSAROS, x, 12.0, z, 0, 6.0)
    F.conta('árvores'); F.conta('árvores gigantes')
