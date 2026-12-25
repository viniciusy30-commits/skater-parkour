# -*- coding: utf-8 -*-
"""Praça-jardim e torre-observatório no topo da biblioteca. Usa a pedra, a balaustrada,
as árvores e as flores do resto do mapa (o cinza com textura de pedra sai creme na gravação)."""
import math

CX, CZ, Y = 44.0, 17.0, 18.0
ALT, N, ARCO = 10.0, 30, 330          # altura do mirante, degraus, volta da escada (graus)
VAO0 = 190                            # o piso do mirante abre de VAO0 até ARCO para a escada chegar
PEDRA, PISO, GRAMA = 0.11, 0.064, 0.047
P0, P1, P2, ESC = 0x838989, 0x8a9091, 0x929796, 0x747a7e     # viram tons de creme
OURO, OURO_C, MADEIRA, VIDRO = 0xc79a48, 0xe6c06a, 0x7a5232, 0x4a5a66
# pisos usam as cores finais (o canal PISO não passa pelo tingimento das pedras)
C0, C1, C2, C3, AZUL = 0xc5beae, 0xdbd2c1, 0xe2dccd, 0x6f858c, 0x2d3a55
EIXOS = [(-12 + 45 * i) % 360 for i in range(8)]             # caminhos (o primeiro vem da escada)


def P(r, g, y):
    t = math.radians(g)
    return (CX + r * math.cos(t), y, CZ + r * math.sin(t))


def anel(m, r0, r1, y, cor, a0=0, a1=360, e=PEDRA, n=None):
    n = n or max(3, int((a1 - a0) / 6))
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        m.quad(P(r0, a, y), P(r1, a, y), P(r1, b, y), P(r0, b, y), cor, e)


def parede(m, r, a0, a1, y0, y1, cor, e=PEDRA, n=1):
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        m.quad(P(r, a, y0), P(r, b, y0), P(r, b, y1), P(r, a, y1), cor, e)


def cornija(m, r, y, n=8, fora=.28):
    """moldura em degraus com filete dourado"""
    for dr, y0, y1, cor, e in ((fora * .5, 0, .14, P0, PEDRA), (fora, .14, .34, P2, PEDRA), (fora + .03, .19, .25, OURO, 0)):
        parede(m, r + dr, 0, 360, y + y0, y + y1, cor, e, n)
        anel(m, r - .1, r + dr, y + y1, cor, e=e, n=n)
        anel(m, r - .1, r + dr, y + y0, ESC, n=n)


def cil(m, a, b, ra, rb, cor, e=0.0, n=14):
    """cilindro/cone entre dois pontos, com tampas"""
    d = [b[k] - a[k] for k in range(3)]
    L = math.sqrt(sum(v * v for v in d)) or 1
    d = [v / L for v in d]
    u = (-d[2], 0, d[0]) if abs(d[1]) < .99 else (1, 0, 0)
    ul = math.sqrt(sum(v * v for v in u)); u = [v / ul for v in u]
    w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    def q(p, r, i):
        t = 2 * math.pi * i / n
        return tuple(p[k] + r * (u[k] * math.cos(t) + w[k] * math.sin(t)) for k in range(3))
    for i in range(n):
        m.quad(q(a, ra, i), q(a, ra, i + 1), q(b, rb, i + 1), q(b, rb, i), cor, e)
        m.tri(a, q(a, ra, i + 1), q(a, ra, i), cor, e)
        m.tri(b, q(b, rb, i), q(b, rb, i + 1), cor, e)


def arco(m, A, B, sobe, esp, cor, e=PEDRA):
    """arco ogival entre os pontos A e B (na altura do arranque)"""
    pts = []
    for i in range(13):
        t = i / 12
        s = t * 2 if t <= .5 else (1 - t) * 2
        h = sobe * math.sin(s * math.pi / 2) ** .8
        pts.append((A[0] + (B[0] - A[0]) * t, A[1] + h, A[2] + (B[2] - A[2]) * t))
    for p, q in zip(pts, pts[1:]):
        cil(m, p, q, esp, esp, cor, e, 6)
    return pts


def janela(m, ang, r, y, larg, alto):
    """janela ogival numa face do octógono: vidro escuro, caixilho dourado, moldura e peitoril"""
    t = math.radians(ang)
    def Q(v, h, d=0.0):
        return (CX + (r + d) * math.cos(t) - v * math.sin(t), y + h, CZ + (r + d) * math.sin(t) + v * math.cos(t))
    w, reto = larg / 2, alto - larg * .8
    topo = arco(m, Q(-w, reto, .1), Q(w, reto, .1), larg * .8, .09, P2)
    m.quad(Q(-w, 0, .02), Q(w, 0, .02), Q(w, reto, .02), Q(-w, reto, .02), VIDRO, 0)
    c = Q(0, reto, .02)
    base = [(Q(-w, reto, .03), Q(w, reto, .03))]
    for i in range(12):
        a, b = topo[i], topo[i + 1]
        recua = lambda p: tuple(p[k] - (math.cos(t), 0, math.sin(t))[k] * .07 for k in range(3))
        m.tri(c, recua(a), recua(b), VIDRO, 0)
    for s in (-w, w):
        cil(m, Q(s, -.05, .1), Q(s, reto, .1), .09, .09, P2, PEDRA, 6)
    cil(m, Q(0, 0, .06), Q(0, alto - .1, .06), .028, .028, OURO, 0, 5)
    for h in (reto * .5, reto):
        cil(m, Q(-w, h, .06), Q(w, h, .06), .024, .024, OURO, 0, 5)
    cil(m, Q(-w - .18, -.08, .12), Q(w + .18, -.08, .12), .11, .11, P1, PEDRA, 6)
    m.bola(*Q(0, alto + .2, .12), .09, OURO_C, 0, 8, 5)


def estrela(m, g, r0, r1, meia, y, claro, escuro):
    """ponta de rosa dos ventos: duas metades em tons diferentes"""
    base_e, base_d, ponta, meio = P(r0, g - meia, y), P(r0, g + meia, y), P(r1, g, y), P(r0, g, y)
    m.tri(base_e, ponta, meio, claro, PISO)
    m.tri(meio, ponta, base_d, escuro, PISO)


def losango(m, g, r, comp, larg, y, cor):
    t = math.radians(g)
    def q(a, l):
        return (CX + (r + a) * math.cos(t) - l * math.sin(t), y, CZ + (r + a) * math.sin(t) + l * math.cos(t))
    m.tri(q(-comp, 0), q(0, -larg), q(comp, 0), cor, PISO)
    m.tri(q(-comp, 0), q(comp, 0), q(0, larg), cor, PISO)


def mosaico(m, plats):
    """piso desenhado: rosa dos ventos ao pé da torre, faixas nos caminhos e anéis na borda"""
    y = Y + .012
    for r0, r1, cor in ((5.0, 5.3, C3), (5.3, 5.42, OURO), (6.95, 7.0, C0), (7.75, 7.95, C0),
                        (12.75, 12.95, C0), (13.0, 13.12, OURO), (14.05, 14.3, C3)):
        anel(m, r0, r1, y, cor, e=PISO, n=72)
    for i, eixo in enumerate(EIXOS):
        estrela(m, eixo, 5.42, 7.6, 9, y + .012, OURO_C, OURO)
        estrela(m, eixo + 22.5, 5.42, 6.75, 7, y + .012, 0x8ea1a6, C3)
        for k, r in enumerate((8.5, 9.6, 10.7, 11.8)):
            losango(m, eixo, r, .46, .34, y, C3 if k % 2 else C0)
            losango(m, eixo, r, .22, .16, y + .01, OURO_C if k % 2 else C2)
        for k in range(8):                                  # pedrinhas alternadas na borda
            losango(m, eixo + k * 5.625, 13.55, .28, .28, y, C3 if k % 2 else C0)


def cupula_por_dentro(m, h, hc, az):
    """céu estrelado pintado no forro, com a fenda do telescópio aberta"""
    def D(a, f, k=1.0):
        t = f * math.pi / 2
        return P(4.45 * k * math.cos(t), a, h + hc + 1.0 + 2.86 * k * math.sin(t))
    aberto = lambda a: abs((a - az + 180) % 360 - 180) < 34
    for i in range(32):
        a, b = i * 11.25, (i + 1) * 11.25
        if aberto(a + 5.6):
            continue
        for j in range(7):
            m.quad(D(b, j / 8), D(a, j / 8), D(a, (j + 1) / 8), D(b, (j + 1) / 8), AZUL, 0)
    for k in range(70):
        a, f = (k * .7548776662 % 1) * 360, .08 + .76 * (k * .5698402909 % 1)
        if not aberto(a):
            m.bola(*D(a, f, .975), .075 if k % 9 == 0 else .042, 0xffe9a0 if k % 3 else 0xbdefff, .93, 6, 4)


def lua(m, y):
    cil(m, (CX, y, CZ), (CX, y + .06, CZ), 1.2, 1.2, AZUL, 0, 24)
    m.bola(CX, y - .02, CZ, .3, 0xffe9a0, .93, 12, 8)


def esfera_armilar(m, y):
    """três aros dourados cruzados no alto do pináculo"""
    R_ = .72
    for plano in range(3):
        def q(i):
            t = 2 * math.pi * i / 20
            c, s = R_ * math.cos(t), R_ * math.sin(t)
            if plano == 0: return (CX + c, y, CZ + s)
            if plano == 1: return (CX + c, y + s, CZ + c * .35)
            return (CX + c * .35, y + s, CZ + c)
        for i in range(20):
            cil(m, q(i), q(i + 1), .035, .035, OURO_C, 0, 5)


def construir(m, viga, luz, col, plats):
    import cercas_plataforma as CP, ilha_nova as I
    cerca = lambda runs, esp: CP.construir_cercas(m, runs, cor=I._cor_cerca, pedra=PEDRA, pedra_esc=ESC,
                                                  pedra_clara=P2, bola_cor=P1, spacing=esp)
    C = math.cos(math.radians(22.5))
    R = 2.3                                   # raio (nos cantos) do fuste octogonal
    # ---------------- embasamento em dois degraus
    for r, h in ((5.0, .16), (4.6, .32)):
        anel(m, 0, r, Y + h, C2 if h > .2 else C0, e=PISO, n=32)
        parede(m, r, 0, 360, Y, Y + h, P0, n=32)
        plats.append((CX - r * .7, CX + r * .7, CZ - r * .7, CZ + r * .7, Y + h))
    mosaico(m, plats)
    # ---------------- fuste: blocos, pilastras de canto, janelas, cornijas e losangos
    parede(m, R, 0, 360, Y, Y + ALT, P1, n=8)
    for i in range(8):
        a = i * 45
        for h0, h1, rr in ((0, 3.3, .30), (3.3, 6.6, .24), (6.6, ALT, .19)):
            cil(m, P(R, a, Y + h0), P(R, a, Y + h1), rr, rr * .92, P2, PEDRA, 8)
            m.bola(*P(R + rr * .6, a, Y + h1 - .25), .13, OURO, 0, 8, 5)
        f, rf = a + 22.5, R * C
        for k, (h, alto) in enumerate(((1.0, 1.7), (4.2, 1.7), (7.4, 1.8))):
            if (i + k) % 2 == 0:
                janela(m, f, rf, Y + h, .85, alto)
            else:
                c = P(rf + .05, f, Y + h + .85)
                s = P(rf + .05, f + 7, Y + h + .85); o = P(rf + .05, f - 7, Y + h + .85)
                alto_ = (c[0], c[1] + .42, c[2]); baixo = (c[0], c[1] - .42, c[2])
                m.tri(o, alto_, s, OURO, 0); m.tri(o, s, baixo, OURO, 0)
    for h in (3.2, 6.5):
        cornija(m, R, Y + h)
    for dx, dz in ((2.15, .9), (.9, 2.15), (1.65, 1.65)):
        col(CX - dx, CX + dx, CZ - dz, CZ + dz, Y, Y + ALT - .5)
    # ---------------- escada de pedra em volta, com balaustrada
    ant = None
    for i in range(N):
        a0, a1, h = i * ARCO / N, (i + 1) * ARCO / N, Y + ALT * (i + 1) / N
        anel(m, R * C, 4.4, h, C2 if i % 2 else C1, a0, a1, PISO, 2)
        anel(m, R * C, 4.4, h - .42, ESC, a0, a1, PEDRA, 2)
        parede(m, 4.4, a0, a1, h - .42, h, P1, n=2)
        for a in (a0, a1):
            m.quad(P(R * C, a, h - .42), P(4.4, a, h - .42), P(4.4, a, h), P(R * C, a, h), P0, PEDRA)
        parede(m, 4.43, a0, a1, h - .09, h - .03, OURO, 0, 2)
        x, _, z = P(3.3, (a0 + a1) / 2, 0)
        plats.append((x - .75, x + .75, z - .75, z + .75, round(h, 3)))
        topo = P(4.25, a1, h + 1.05)
        cil(m, P(4.25, a1, h), topo, .08, .06, P2, PEDRA, 8)
        m.bola(*P(4.25, a1, h + .5), .12, P1, PEDRA, 8, 5)
        if ant:
            cil(m, ant, topo, .09, .09, P2, PEDRA, 8)
        ant = topo
        if i % 5 == 1:
            m.bola(topo[0], topo[1] + .2, topo[2], .16, 0xffd98a, .93, 10, 6)
    # ---------------- mirante sobre mísulas em arco
    h = Y + ALT
    for i in range(16):
        a = i * 22.5 + 11
        cil(m, P(R, a, h - 2.0), P(3.6, a, h - .9), .14, .18, P0, PEDRA, 6)
        cil(m, P(3.6, a, h - .9), P(5.4, a, h - .45), .18, .2, P2, PEDRA, 6)
    for r0, r1, a0, a1 in ((0, R * C, 0, 360), (R * C, 4.4, 0, VAO0), (R * C, 4.4, ARCO, 360), (4.4, 5.8, 0, 360)):
        anel(m, r0, r1, h + .01, C1, a0, a1, PISO)
        anel(m, r0, r1, h - .42, ESC, a0, a1)
    parede(m, 5.8, 0, 360, h - .42, h, P1, n=60)
    cornija(m, 5.6, h - .5, 60, .22)
    z = CZ - 5.6
    while z < CZ + 5.6:
        ini = None
        for k in range(24):
            x = CX - 5.75 + k * .5
            r = math.hypot(x + .25 - CX, z + .25 - CZ)
            g = math.degrees(math.atan2(z + .25 - CZ, x + .25 - CX)) % 360
            ok = k < 23 and r <= 5.8 and not (2.25 < r < 4.4 and VAO0 <= g < ARCO - 4)
            if ok and ini is None:
                ini = x
            elif not ok and ini is not None:
                plats.append((ini, x, z, z + .5, h)); ini = None
        z += .5
    cerca([([(P(5.5, a, 0)[0], P(5.5, a, 0)[2]) for a in range(0, 360, 6)], True, h)], 2.45)
    # ---------------- arcada, cúpula de pedra com nervuras douradas e fenda para o telescópio
    AZ, RC, HC = 325, 4.75, 3.4
    cols = [22.5 + 45 * i for i in range(8)]
    for a in cols:
        cil(m, P(RC, a, h), P(RC, a, h + .35), .34, .28, P0, PEDRA, 10)
        cil(m, P(RC, a, h + .35), P(RC, a, h + HC), .2, .16, P2, PEDRA, 10)
        cil(m, P(RC, a, h + HC - .2), P(RC, a, h + HC), .18, .32, OURO, 0, 10)
        cil(m, P(RC, a, h + HC + .9), P(RC, a, h + HC + 2.1), .22, .0, P2, PEDRA, 8)     # pináculo
        cil(m, P(RC, a, h + HC), P(RC, a, h + HC + .95), .24, .24, P1, PEDRA, 8)
        m.bola(*P(RC, a, h + HC + 2.15), .13, OURO_C, 0, 8, 5)
    for a in cols:
        if not abs((a + 22.5 - AZ + 180) % 360 - 180) < 30:
            arco(m, P(RC, a, h + HC - .9), P(RC, a + 45, h + HC - .9), .85, .11, P2)
    def D(a, f):
        t = f * math.pi / 2
        return P(4.6 * math.cos(t), a, h + HC + 1.0 + 3.0 * math.sin(t))
    livre = lambda a: abs((a - AZ + 180) % 360 - 180) < 34
    for i in range(32):
        a, b = i * 11.25, (i + 1) * 11.25
        if livre(a + 5.6):
            continue
        for j in range(7):
            m.quad(D(a, j / 8), D(b, j / 8), D(b, (j + 1) / 8), D(a, (j + 1) / 8), P2 if (i // 4) % 2 else P1, PEDRA)
        cil(m, D(a, 0), D(b, 0), .2, .2, P0, PEDRA, 6)
        cil(m, D(a, .05), D(b, .05), .1, .1, OURO, 0, 6)
        if i % 4 == 2 or livre(a - 5.6) or livre(b + 5.6):
            for j in range(7):
                cil(m, D(a, j / 8), D(a, (j + 1) / 8), .09, .09, OURO_C, 0, 6)
    topo = h + HC + 3.95
    for y0, y1, r0, r1, cor in ((0, .25, 1.0, .85, P0), (.25, 1.0, .5, .5, P2), (1.0, 2.4, .65, .0, P1), (2.3, 3.2, .05, .02, OURO)):
        cil(m, (CX, topo + y0, CZ), (CX, topo + y1, CZ), r0, r1, cor, 0 if cor == OURO else PEDRA)
    m.bola(CX, topo + 3.3, CZ, .24, 0xffe9a0, .93, 12, 8)
    cupula_por_dentro(m, h, HC, AZ)
    lua(m, h + HC + 3.72)
    esfera_armilar(m, topo + 3.3)
    # ---------------- o grande telescópio
    for r0, r1, y0, y1, cor in ((1.3, 1.2, 0, .25, P0), (.8, .5, .25, .5, P2), (.42, .34, .5, 1.6, P1)):
        cil(m, (CX, h + y0, CZ), (CX, h + y1, CZ), r0, r1, cor, PEDRA, 16)
    g, el = math.radians(AZ), math.radians(24)
    d = (math.cos(el) * math.cos(g), math.sin(el), math.cos(el) * math.sin(g))
    lado = (-math.sin(g), 0, math.cos(g))
    T = lambda s, o=0.0, v=0.0: (CX + d[0] * s + lado[0] * o, h + 2.3 + d[1] * s + v, CZ + d[2] * s + lado[2] * o)
    for o in (-.75, .75):
        cil(m, (T(0, o)[0], h + 1.45, T(0, o)[2]), T(0, o), .14, .11, OURO, 0, 10)
        cil(m, T(0, o * .9), T(0, o * 1.25), .34, .34, OURO_C, 0, 18)
    cil(m, T(0, -.75, -.85), T(0, .75, -.85), .12, .12, MADEIRA)
    for s0, s1, r0, r1, cor in ((-2.3, -1.9, .13, .13, MADEIRA), (-1.9, -1.2, .24, .3, OURO), (-1.2, 1.0, .46, .5, OURO_C),
                                (1.0, 3.0, .54, .6, OURO_C), (3.0, 4.6, .66, .74, OURO), (4.6, 4.75, .86, .86, OURO_C)):
        cil(m, T(s0), T(s1), r0, r1, cor, 0, 20)
    for s, r in ((-1.2, .56), (-.3, .57), (1.0, .66), (2.0, .66), (3.0, .80), (3.8, .77)):
        cil(m, T(s), T(s + .14), r, r, MADEIRA, 0, 20)
    cil(m, T(4.75), T(4.77), .7, .7, 0x9fd9e5, .93, 20)
    cil(m, T(-.8, .1, .72), T(1.6, .1, .72), .13, .17, OURO, 0, 10)
    cil(m, T(1.6, .1, .72), T(1.65, .1, .72), .15, .15, 0x9fd9e5, .93, 10)
    col(CX - .9, CX + .9, CZ - .9, CZ + .9, h, h + 2.0)
    for a in (110, 200):
        luz(*P(3.0, a, h + 3.0))
    # ---------------- oito canteiros com mureta, bancos, fontes e postes
    for i, eixo in enumerate(EIXOS):
        a0, a1 = eixo + 8, eixo + 37
        anel(m, 8.0, 12.4, Y + .26, 0x8fbc62, a0, a1, GRAMA)
        for r in (8.0, 12.4):
            parede(m, r - .18, a0, a1, Y, Y + .42, P1, n=6); parede(m, r + .18, a0, a1, Y, Y + .42, P1, n=6)
            anel(m, r - .18, r + .18, Y + .42, P2, a0, a1)
        for a in (a0, a1):
            cil(m, P(8.0, a, Y + .3), P(12.4, a, Y + .3), .17, .17, P2, PEDRA, 6)
            for r in (8.0, 12.4):
                cil(m, P(r, a, Y), P(r, a, Y + .7), .27, .24, P0, PEDRA, 10)
                m.bola(*P(r, a, Y + .9), .22, P2, PEDRA, 12, 7)
        for k in range(4):                                # banco de pedra com encosto
            b0, b1 = eixo + 12 + k * 5.3, eixo + 16.6 + k * 5.3
            anel(m, 7.0, 7.6, Y + .5, P2, b0, b1); parede(m, 7.0, b0, b1, Y + .34, Y + .5, P1)
            parede(m, 7.62, b0, b1, Y + .5, Y + 1.05, P1); cil(m, P(7.62, b0, Y + 1.07), P(7.62, b1, Y + 1.07), .08, .08, OURO, 0, 6)
            cil(m, P(7.3, b0 + 1, Y), P(7.3, b0 + 1, Y + .46), .16, .12, P0, PEDRA, 8)
        col(*(lambda p: (p[0] - 1.6, p[0] + 1.6, p[2] - 1.6, p[2] + 1.6))(P(10.2, eixo + 22.5, 0)), Y, Y + .45)
        x, _, z = P(13.4, eixo + 7, 0)                    # poste
        cil(m, (x, Y, z), (x, Y + .5, z), .3, .2, P0, PEDRA, 10)
        cil(m, (x, Y + .5, z), (x, Y + 2.9, z), .11, .08, P2, PEDRA, 10)
        cil(m, (x, Y + 2.9, z), (x, Y + 3.05, z), .08, .26, OURO, 0, 8)
        cil(m, (x, Y + 3.05, z), (x, Y + 3.55, z), .2, .27, 0xffd98a, .93, 8)
        cil(m, (x, Y + 3.55, z), (x, Y + 3.95, z), .36, .0, OURO, 0, 8)
        col(x - .2, x + .2, z - .2, z + .2, Y, Y + 3)
        if i % 2 == 1:                                    # fonte de três bacias
            x, _, z = P(10.2, eixo, 0)
            for y0, y1, r0, r1, cor in ((0, .5, 1.35, 1.5, P1), (.5, 1.25, .34, .2, P2), (1.25, 1.5, .25, .85, P1),
                                        (1.5, 2.1, .16, .12, P2), (2.1, 2.3, .14, .46, P1), (2.3, 2.75, .08, .03, OURO)):
                cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0 if cor == OURO else PEDRA, 16)
            for y, r in ((.52, 1.38), (1.52, .76), (2.32, .4)):
                cil(m, (x, Y + y, z), (x, Y + y + .01, z), r, r, 0x6fc4e8, .55, 16)
            for k in range(10):
                t = k * .628
                q = lambda r, y: (x + math.cos(t) * r, Y + y, z + math.sin(t) * r)
                cil(m, q(.82, 1.5), q(1.05, .55), .025, .02, 0xbdefff, .6, 5)
            col(x - 1.3, x + 1.3, z - 1.3, z + 1.3, Y, Y + .5)
    # ---------------- balaustrada em volta da praça, aberta nos caminhos, e pórtico de entrada
    runs = []
    for eixo in EIXOS:
        runs.append(([(P(14.6, a, 0)[0], P(14.6, a, 0)[2]) for a in range(int(eixo) + 7, int(eixo) + 39, 3)], False, Y))
    cerca(runs, 2.6)
    for a in (-19, -5):
        cil(m, P(14.6, a, Y), P(14.6, a, Y + .6), .55, .45, P0, PEDRA, 8)
        cil(m, P(14.6, a, Y + .6), P(14.6, a, Y + 3.4), .34, .28, P2, PEDRA, 8)
        cil(m, P(14.6, a, Y + 3.4), P(14.6, a, Y + 3.75), .3, .48, OURO, 0, 8)
        cil(m, P(14.6, a, Y + 3.75), P(14.6, a, Y + 5.1), .3, 0, P1, PEDRA, 8)
        m.bola(*P(14.6, a, Y + 5.2), .17, OURO_C, 0, 8, 5)
    arco(m, P(14.6, -19, Y + 3.2), P(14.6, -5, Y + 3.2), 1.7, .2, P2)
    arco(m, P(14.6, -19, Y + 3.0), P(14.6, -5, Y + 3.0), 1.5, .07, OURO, 0)


def jardim(J):
    """árvores floridas e flores nos canteiros, com as mesmas plantas dos jardins do térreo"""
    antes, J.Y = J.Y, Y + .27
    J.R.seed(1225)
    for i, eixo in enumerate(EIXOS):
        t = P(10.4, eixo + 22.5, 0)
        J.arvore(t[0], t[2], 2.5, 1.35, J.PINK if i % 2 else J.LILAS, J.ROSA if i % 2 else J.ROXO, luzes=1)
        for k in range(22):
            r = (8.6, 9.5, 11.4, 11.9)[k % 4]
            x, _, z = P(r, eixo + 11 + (k * 7.3) % 23, 0)
            J.canteiro(x, z, i + k // 3)
    J.Y = antes
