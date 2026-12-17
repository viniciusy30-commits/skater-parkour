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
    AX, AZ = 11.0, -8.0                                   # árvore mágica, mais ao centro do canto
    VENTO, CAI, VAGA = 0.0392, 0.0314, 0.91               # canais de animação do shader

    def disco(x, z, rx, rz, h, cor, e=0.0, n=18):
        for i in range(n):
            a, b = i * 2 * PI / n, (i + 1) * 2 * PI / n
            m.tri((x, y + h, z), (x + math.cos(b) * rx, y + h, z + math.sin(b) * rz),
                  (x + math.cos(a) * rx, y + h, z + math.sin(a) * rz), cor, e)

    def folha(x, h, z, t, cor, e, tomba=.6):
        a = r.uniform(0, 6.28); c, s_ = math.cos(a) * t, math.sin(a) * t
        d = r.uniform(-tomba, tomba) * t
        p0, p1 = (x - c, h - d, z - s_), (x + c, h + d, z + s_)
        m.tri(p0, (x + s_ * .5, h, z - c * .5), p1, cor, e)
        m.tri(p0, p1, (x - s_ * .5, h, z + c * .5), cor, e)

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

    # tronco grosso e retorcido, com cordões de casca e raízes
    topo = (AX - .3, y + 6.4, AZ)
    tronco = bez((AX + .6, y - .5, AZ), (AX + .6, y + 2.3, AZ), (AX - 1.5, y + 4.2, AZ - .6), topo, 16)
    tubo(tronco, [1.65 - .95 * (i / 16) ** .6 for i in range(17)], CASCA, 12)
    # pé do tronco: a saia alarga até as raízes e o tronco atravessa a saia (a junção é um cruzamento limpo, sem borda solta)
    # pé do tronco: o MESMO tubo do tronco (mesma casca, mesmas faixas de cor), só que alargando perto do chão
    rt = [1.65 - .95 * (i / 16) ** .6 for i in range(17)]            # raio do tronco em cada ponto da curva
    def tr(yy):                                                      # centro e raio do tronco na altura yy (interpolado na própria curva)
        if yy <= tronco[0][1]: return tronco[0][0], tronco[0][2], rt[0]
        for i in range(16):
            if tronco[i + 1][1] >= yy:
                f = (yy - tronco[i][1]) / max(1e-6, tronco[i + 1][1] - tronco[i][1])
                return (tronco[i][0] + f * (tronco[i + 1][0] - tronco[i][0]), tronco[i][2] + f * (tronco[i + 1][2] - tronco[i][2]),
                        rt[i] + f * (rt[i + 1] - rt[i]))
        return tronco[16][0], tronco[16][2], rt[16]
    pe, rpe = [], []
    for i in range(15):
        yy = y - .6 + .2 * i; h = yy - (y - .6)
        cx_, cz_, r_ = tr(max(yy, tronco[0][1]))
        pe.append((cx_, yy, cz_)); rpe.append(r_ + 1.45 * math.exp(-h / .55))     # alarga só perto do chão e some no raio do tronco
    tubo(pe, rpe, CASCA, 12)
    for i in range(46):                                   # musgo e tufos abraçando o pé
        a = r.uniform(0, 6.28); d = r.uniform(2.3, 2.95)
        m.bola(AX + .6 + d * math.cos(a), y + .03, AZ + d * math.sin(a), r.uniform(.1, .24), r.choice((0x4f8f3e, 0x62a548, 0x77b852)), 0, 7, 4, .5)
    for k in range(5):                                    # veios em espiral, o último par brilha
        cord = [(c[0] + (1.58 - .9 * (i / 16) ** .6) * math.cos(k * 1.26 + i * .3), c[1],
                 c[2] + (1.58 - .9 * (i / 16) ** .6) * math.sin(k * 1.26 + i * .3)) for i, c in enumerate(tronco)]
        tubo(cord, [.13 - .08 * i / 16 if k < 3 else .045 for i in range(17)], CASCA, 5)
        if k >= 3:
            for c in cord[1::2]: m.bola(c[0], c[1], c[2], .07, 0x9ff2ff, .9, 5, 3)
    for i in range(8):
        a = i * PI / 4 + .3; ca, sa = math.cos(a), math.sin(a)
        tubo(bez((AX + .6, y + 1.0, AZ), (AX + .6 + ca, y + .25, AZ + sa), (AX + .6 + 1.7 * ca, y + .2, AZ + 1.7 * sa),
                 (AX + .6 + 3.1 * ca, y - .14, AZ + 3.1 * sa), 6), [.42, .34, .26, .2, .14, .09, .03], CASCA, 6)
    pontas = [topo[:1] + (y + 10.0,) + topo[2:]]
    for i in range(9):
        a = i * 2 * PI / 9; d = r.uniform(4.6, 6.4)
        p = (AX + d * math.cos(a), y + r.uniform(6.6, 8.6), AZ + d * math.sin(a))
        o = tronco[9 + i % 7]; meio = ((o[0] + p[0]) / 2, p[1] + .5, (o[2] + p[2]) / 2)
        tubo(bez(o, (o[0], o[1] + 1.4, o[2]), meio, p, 8), [.45 - .048 * j for j in range(9)], CASCA, 6)
        pontas.append(p)
    tons = (0xffb0cc, 0xffc8dc, 0xff9cc0, 0xffdbe8, 0xf58ab5, 0xd99cf5)
    def tufo(cx, cy, cz, R, cor):
        """miolo irregular (fecha os vãos) coberto de folhas soltas e florzinhas"""
        nu, nv = 9, 5
        G = []
        for j in range(nv + 1):
            f = (j / nv - .5) * PI
            anel = []
            for i in range(nu):
                t = i * 2 * PI / nu + j * .35; k = R * .72 * r.uniform(.72, 1.18) if 0 < j < nv else R * .72
                anel.append((cx + k * math.cos(f) * math.cos(t), cy + k * .72 * math.sin(f), cz + k * math.cos(f) * math.sin(t)))
            G.append(anel)
        for j in range(nv):
            fundo = I.mulc(cor, .78 + .2 * j / nv)
            for i in range(nu):
                m.quad(G[j][i], G[j][(i + 1) % nu], G[j + 1][(i + 1) % nu], G[j + 1][i], I.mulc(fundo, r.uniform(.93, 1.07)), VENTO)
        for n in range(int(95 * R)):
            t = r.uniform(0, 6.28); v = r.uniform(-.85, 1.0); h = math.sqrt(1 - v * v); k = R * r.uniform(.72, 1.12)
            x, yy, z = cx + k * h * math.cos(t), cy + k * .74 * v, cz + k * h * math.sin(t)
            folha(x, yy, z, r.uniform(.17, .28), I.mulc(cor, 1.08) if v > .45 else r.choice(tons), VENTO, 1.0)
            if n % 11 == 0 and v > -.2:                   # flor de cinco pétalas com miolo dourado
                for q in range(5):
                    a0 = q * 2 * PI / 5
                    P_ = lambda a_, d_: (x + d_ * math.cos(a_), yy + .07, z + d_ * math.sin(a_))
                    m.tri((x, yy + .1, z), P_(a0 + .55, .15), P_(a0 - .55, .15), 0xfff0f6, VENTO)
                m.bola(x, yy + .11, z, .045, 0xffd86b, VENTO, 5, 3)

    miolos = (0xf08fb8, 0xffa6c8, 0xe985b0, 0xd48fe8)
    centros = []
    for p in pontas:                                      # um tufo grande em cada galho e dois vizinhos
        centros.append((p[0], p[1] + .45, p[2], r.uniform(1.35, 1.65)))
        for _ in range(2):
            a = r.uniform(0, 6.28)
            centros.append((p[0] + 1.5 * math.cos(a), p[1] + r.uniform(-.3, .7), p[2] + 1.5 * math.sin(a), r.uniform(.9, 1.2)))
    for i in range(20):                                   # cúpula: fecha o alto e o meio da copa
        a = i * 2.39996; d = 4.6 * math.sqrt((i + .5) / 20)
        centros.append((AX + d * math.cos(a), y + 10.6 - .11 * d * d + r.uniform(-.35, .35), AZ + d * math.sin(a), r.uniform(1.25, 1.6)))
    for cx, cy, cz, R in centros:
        tufo(cx, cy, cz, R, r.choice(miolos))
    for cx, cy, cz, R in centros:                         # cachos pendentes na borda, como cerejeira chorona
        fora = math.hypot(cx - AX, cz - AZ)
        if fora < 3.4: continue
        for _ in range(3):
            a = math.atan2(cz - AZ, cx - AX) + r.uniform(-1.0, 1.0)
            x, z, alto = cx + R * .8 * math.cos(a), cz + R * .8 * math.sin(a), cy - R * .35
            comp = r.uniform(1.1, 2.4); cor = r.choice(tons)
            for j in range(int(comp / .13)):
                q = j * .13
                folha(x + r.uniform(-.09, .09), alto - q, z + r.uniform(-.09, .09), .17 - .07 * q / comp, cor, VENTO, 1.0)
            m.bola(x, alto - comp - .08, z, .07, 0xfff2a8, .9, 6, 4)     # lanterninha na ponta
    for i in range(170):                                  # folhas caindo: cada uma cabe numa célula de 0,5 m
        a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 7.8
        folha(math.floor((AX + d * math.cos(a)) * 2) / 2 + .25, y + r.uniform(5.8, 8.4),
              math.floor((AZ + d * math.sin(a)) * 2) / 2 + .25, .15, r.choice(tons), CAI, 0)
    for i in range(260):                                  # pétalas no chão
        a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 7.4
        folha(AX + d * math.cos(a), y + .04, AZ + d * math.sin(a), .1, r.choice(tons), 0, 0)
    col(AX + .5, AZ, 1.5, ytopo=y + 4)
    LM.luz(AX - 1, y + 3.8, AZ + 1)

    # piquenique: toalha com barra, almofadas, cesta, bolo, pratos, frutas, suco
    px, pz = AX - 4.2, AZ + 3.0
    m.caixa(px, y + .03, pz, 3.5, .03, 2.9, 0xb8324e)
    for i in range(8):
        for j in range(6):
            m.caixa(px - 1.4 + i * .4, y + .055, pz - 1.0 + j * .4, .4, .02, .4, 0xe8546a if (i + j) % 2 else 0xfff1e6)
    for i in range(29):
        for s_ in (-1, 1): m.caixa(px - 1.68 + i * .12, y + .03, pz + s_ * 1.53, .05, .02, .18, 0xfff1e6)
    for dx, dz, c in ((-1.3, -.9, 0xc9a2ff), (1.35, .85, 0x8fd8ff), (1.35, -.9, 0xff9ab8)):
        m.bola(px + dx, y + .2, pz + dz, .46, c, 0, 10, 6, .38); m.bola(px + dx, y + .37, pz + dz, .07, 0xfff6f0, 0, 6, 4)
    m.torno(px - .9, y + .07, pz + .6, [(.3, 0), (.44, .4), (.46, .46), (0, .4)], 0xa9713f, 0, 12)
    for h in (.14, .26, .38): m.torno(px - .9, y + h, pz + .6, [(.34 + h * .28, 0), (.36 + h * .28, .04)], 0x7a4c28, 0, 12)
    alca = [(px - .9 + .4 * math.cos(i * PI / 8), y + .5 + .42 * math.sin(i * PI / 8), pz + .6) for i in range(9)]
    tubo(alca, [.04] * 9, MADEIRA, 6)
    I.viga(m, (px - 1.0, y + .4, pz + .6), (px - .65, y + .85, pz + .75), .12, .12, 0xd9a35c)   # baguete
    for h, rr, c in ((.07, .3, 0xfff0d8), (.19, .31, 0xff8fb4), (.25, .29, 0xfff0d8)):
        m.torno(px + .2, y + h, pz - .1, [(rr, 0), (rr, .11), (0, .11)], c, 0, 14)
    for i in range(6): m.bola(px + .2 + .2 * math.cos(i * PI / 3), y + .39, pz - .1 + .2 * math.sin(i * PI / 3), .055, 0xd92d45, .15, 6, 4)
    m.caixa(px + .2, y + .46, pz - .1, .03, .18, .03, 0x8fd8ff); m.bola(px + .2, y + .59, pz - .1, .04, 0xffd36a, .95, 6, 4, 1.5)
    for dx, dz in ((-.35, -.55), (.8, .35)):
        disco(px + dx, pz + dz, .28, .28, .085, 0xf4f4fa, 0, 14)
        m.caixa(px + dx, y + .14, pz + dz, .22, .09, .18, 0xe8c27a, 0, .5); m.caixa(px + dx, y + .14, pz + dz, .24, .025, .2, 0x6db04a, 0, .5)
        m.torno(px + dx + .38, y + .07, pz + dz, [(.08, 0), (.11, .2), (0, .17)], 0x8fd8ff, .15, 10)
    m.torno(px + .75, y + .07, pz - .6, [(.15, 0), (.15, .4), (.06, .52), (.06, .65), (0, .66)], 0xffa63d, .2, 10)
    disco(px - .1, pz + .75, .32, .32, .08, MADEIRA, 0, 12)
    for i, c in enumerate((0xd92d45, 0xffb03d, 0xd92d45, 0x9bd24a, 0x8a4fd0, 0x8a4fd0)):
        m.bola(px - .1 + .17 * math.cos(i * 1.1), y + .17, pz + .75 + .17 * math.sin(i * 1.1), .09, c, 0, 7, 5)

    # v142: caminho de pedra novo (caminho.py): escada -> praça -> casa / biblioteca / piquenique
    import caminho
    corredores = caminho.construir(m, y, I, B, col)

    def livre(x, z):
        x0, x1, z0, z1 = CASA_BOX
        if x0 < x < x1 and z0 < z < z1: return False
        if any(I.nivel(x + a, z + b) != 1 for a, b in ((0, 0), (.7, 0), (-.7, 0), (0, .7), (0, -.7))): return False
        if abs(x - px) < 1.9 and abs(z - pz) < 1.7 or math.dist((x, z), (AX + .5, AZ)) < 2.0: return False
        return all(math.hypot(x - a, z - b) > rr for a, b, rr in corredores)

    n = tent = 0
    while n < 1500 and tent < 12000:
        tent += 1; x, z = r.uniform(-34, 32), r.uniform(-27, 19)
        if not livre(x, z): continue
        n += 1; c = r.choice((0x5a9e44, 0x69b04c, 0x7cbf55))
        for dx in (-.08, 0, .08):
            m.tri((x + dx - .025, y, z), (x + dx + .025, y, z), (x + dx * 1.6, y + r.uniform(.07, .14), z + r.uniform(-.05, .05)), c)
        if n % 4 == 0:                                    # florzinha rasteira de 5 pétalas
            fx, fz, cor = x + r.uniform(-.25, .25), z + r.uniform(-.25, .25), r.choice(FLORES + (0xffd23d, 0x8fd8ff))
            disco(fx, fz, .12, .12, .09, cor, .2, 5); disco(fx, fz, .04, .04, .1, 0xffd23d, .3, 4)
    n = tent = 0
    while n < 70 and tent < 2000:
        tent += 1; x, z = r.uniform(-6, 24), r.uniform(-22, 16)
        if I.nivel(x, z) != 1: continue
        n += 1
        m.bola(x, y + r.uniform(.5, 3.2), z, .055, (0xeaff9a, 0x8fd8ff, 0xff9ce0, 0xffd36a, 0xc9a2ff)[n % 5], VAGA, 5, 3)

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
        alto = p['y0'] > 1.0
        A, Bd = (1.6, .82) if alto else (2.0, .95)            # meia largura e meia profundidade da borda de ouro
        cu = 2.3 if alto else 2.55                            # centro do tapete, para fora da face de dentro da parede
        cx, cz = p['x'] + p['ux'] * cu, p['z'] + p['uz'] * cu
        yb = p['y0'] + (.075 if alto else .05)                # em cima do patamar de pedra (topo das lajes <= .06)
        ang = math.atan2(rt[1], rt[0])

        def bx(u0, u1, v0, v1, topo, h, cor, e=0.0):
            um, vm = (u0 + u1) / 2, (v0 + v1) / 2
            m.caixa(cx + rt[0] * um + d[0] * vm, yb + topo - h / 2, cz + rt[1] * um + d[1] * vm, u1 - u0, h, v1 - v0, cor, e, ang)

        # camadas empilhadas, cada topo 1,5 cm acima do anterior e cada caixa afundada na de baixo (nada coplanar, nada pisca)
        for ins, topo, cor in ((0.0, .030, 0xd8a840), (.12, .045, 0x8e2f45), (.24, .060, 0xf0d9a8), (.30, .075, 0xa33a52)):
            bx(-(A - ins), A - ins, -(Bd - ins), Bd - ins, topo, topo, cor)
        t = min(.058, 2 * (A - .42) / (6 * len(texto) - 1)); larg = (6 * len(texto) - 1) * t
        for k, ch in enumerate(texto):
            for lin, bits in enumerate(G.get(ch, "").split()):
                for col_, b_ in enumerate(bits):
                    if b_ == "1":
                        u = -larg / 2 + (6 * k + col_) * t; v = .50 - lin * t
                        bx(u, u + t, v - t, v, .095, .03, 0xfff6e0, .35)
        for lin, bits in enumerate("0110110 1111111 1111111 0111110 0011100 0001000".split()):
            for col_, b_ in enumerate(bits):
                if b_ == "1":
                    u = (col_ - 3.5) * .08; v = -.12 - lin * .08
                    bx(u, u + .08, v - .08, v, .095, .03, 0xff9ab8, .4)
        for i in range(int(2 * Bd / .09)):                    # franja nas duas pontas
            v = -Bd + .04 + i * .09
            for s_ in (-1, 1):
                a0, a1 = sorted((s_ * (A - .02), s_ * (A + .2)))
                bx(a0, a1, v, v + .035, .016, .016, 0xf0d9a8)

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
