# -*- coding: utf-8 -*-
"""Praça-jardim e torre-observatório no topo da biblioteca. Usa a pedra, a balaustrada,
as árvores e as flores do resto do mapa (o cinza com textura de pedra sai creme na gravação)."""
import math

CX, CZ, Y = 44.0, 17.0, 18.0          # centro da plataforma: a torre fica exatamente no meio
ALT, N, ARCO = 14.0, 42, 330          # altura do observatório, degraus, volta da escada (graus)
VAO0 = 200                            # o piso do observatório abre de VAO0 até ARCO para a escada chegar
R = 3.6                               # raio (nos cantos) do fuste octogonal
C = math.cos(math.radians(22.5))
RI, RE = R * C, 5.9                   # escada: raio de dentro e de fora
RB, RC, HC = 9.0, 7.6, 4.8            # beiral do observatório, raio e altura das colunas
AZ, EL = 325, 28                      # para onde o telescópio aponta (azimute, elevação)
PEDRA, PISO, GRAMA = 0.11, 0.064, 0.047
P0, P1, P2, ESC = 0x838989, 0x8a9091, 0x929796, 0x747a7e     # viram tons de creme
OURO, OURO_C, MADEIRA, VIDRO = 0xc79a48, 0xe6c06a, 0x7a5232, 0x4a5a66
C0, C1, C2, C3, AZUL = 0xc5beae, 0xdbd2c1, 0xe2dccd, 0x6f858c, 0x2d3a55
MARFIM, LUZ, CRISTAL, FOLHA = 0xeadfc4, 0xffd98a, 0x9fd9e5, 0x5f9c48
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


def xz(r, g):
    x, _, z = P(r, g, 0)

    return x, z


def caixa(m, r, g, y0, y1, ra, ta, cor, e=PEDRA):
    """bloco orientado: ra = meia medida radial, ta = meia medida tangencial"""
    t = math.radians(g)
    def q(a, l, y):
        return (CX + (r + a) * math.cos(t) - l * math.sin(t), y, CZ + (r + a) * math.sin(t) + l * math.cos(t))
    c = [(-ra, -ta), (ra, -ta), (ra, ta), (-ra, ta)]
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        m.quad(q(*a, y0), q(*b, y0), q(*b, y1), q(*a, y1), cor, e)
    m.quad(*[q(a, l, y1) for a, l in c], cor, e)


def disco(m, x, y, z, r, cor, e=PISO, n=20):
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        m.tri((x, y, z), (x + r * math.cos(a), y, z + r * math.sin(a)), (x + r * math.cos(b), y, z + r * math.sin(b)), cor, e)


def aro(m, pts, esp, cor, e=0.0, n=5):
    for a, b in zip(pts, pts[1:]):
        cil(m, a, b, esp, esp, cor, e, n)


def circulo(cx, y, cz, r, n=24, plano='h', giro=0.0):
    out = []
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        c, s = r * math.cos(t), r * math.sin(t)
        if plano == 'h':

            out.append((cx + c, y, cz + s))
        else:
            out.append((cx + c * math.cos(giro), y + s, cz + c * math.sin(giro)))
    return out


def chao_redondo(plats, r, y):
    """plataforma física de um disco, em faixas de 0,5 m"""
    z = -r
    while z < r - 1e-6:
        w = math.sqrt(max(0.0, r * r - (z + .25) ** 2))
        plats.append((CX - w, CX + w, CZ + z, CZ + z + .5, round(y, 3)))
        z += .5


# estrelas (x, y entre -1 e 1) e as ligações de oito constelações do piso
CONSTEL = [
    ([(-.7, .2), (-.3, .35), (0, .1), (.35, .05), (.4, -.45), (.75, -.35), (.7, .15)], "01122334455663"),
    ([(-.6, -.6), (-.3, -.1), (0, .25), (.3, -.1), (.65, .5)], "01122334"),
    ([(0, .75), (0, .2), (0, -.7), (-.6, .1), (.6, .3)], "01123114"),
    ([(-.7, .4), (-.35, -.2), (0, .2), (.35, -.3), (.7, .25)], "01122334"),
    ([(-.45, .55), (.4, .65), (-.12, .05), (0, 0), (.13, -.05), (-.35, -.65), (.5, -.55)], "0213243546"),
    ([(-.6, .0), (-.2, .45), (.4, .4), (.55, -.1), (.1, -.35), (-.1, -.75)], "011223344045"),
    ([(-.75, -.1), (-.25, .0), (.15, .35), (.55, .55), (.2, -.35), (.65, -.55)], "0112231445"),
    ([(-.3, .7), (.2, .45), (-.1, .0), (.35, -.25), (.0, -.65), (.55, -.7)], "0112233445"),
]


def constelacao(m, x, z, k, y):
    disco(m, x, y, z, 1.08, OURO, n=28)
    disco(m, x, y + .006, z, .98, AZUL, n=28)
    estrelas, lig = CONSTEL[k]

    pt = [(x + a * .72, y + .012, z + b * .72) for a, b in estrelas]
    for i in range(0, len(lig), 2):
        a, b = pt[int(lig[i])], pt[int(lig[i + 1])]
        dx, dz = b[0] - a[0], b[2] - a[2]
        l = math.hypot(dx, dz) or 1
        ox, oz = -dz / l * .018, dx / l * .018
        m.quad((a[0] + ox, a[1], a[2] + oz), (a[0] - ox, a[1], a[2] - oz), (b[0] - ox, b[1], b[2] - oz), (b[0] + ox, b[1], b[2] + oz), C2, PISO)
    for n, (a, _, c) in enumerate(pt):
        s = .13 if n % 3 == 0 else .085
        for g in (0, 90, 180, 270):
            t = math.radians(g)
            m.tri((a + s * math.cos(t), y + .018, c + s * math.sin(t)),
                  (a + s * .3 * math.cos(t + .8), y + .018, c + s * .3 * math.sin(t + .8)),
                  (a, y + .018, c), OURO_C, .55)
            m.tri((a + s * math.cos(t), y + .018, c + s * math.sin(t)), (a, y + .018, c),
                  (a + s * .3 * math.cos(t - .8), y + .018, c + s * .3 * math.sin(t - .8)), OURO_C, .55)


def mosaico(m, borda):
    """piso da plataforma inteira: rosa dos ventos, passeios, constelações e moldura que segue a beirada"""
    y = Y + .012
    for r0, r1, cor in ((8.0, 8.25, C3), (8.25, 8.36, OURO), (10.1, 10.18, OURO), (10.18, 10.42, C0),
                        (14.65, 14.8, C0), (14.8, 14.9, OURO), (16.8, 16.9, OURO), (16.9, 17.1, C3)):
        anel(m, r0, r1, y, cor, e=PISO, n=96)
    for i, eixo in enumerate(EIXOS):
        estrela(m, eixo, 8.36, 10.1, 9, y + .012, OURO_C, OURO)
        estrela(m, eixo + 22.5, 8.36, 9.6, 8, y + .012, 0x8ea1a6, C3)
        for k, r in enumerate((11.0, 12.2, 13.4, 14.2)):          # passeios
            losango(m, eixo, r, .5, .42, y, C3 if k % 2 else C0)
            losango(m, eixo, r, .24, .2, y + .01, OURO_C if k % 2 else C2)
        for s in (-1, 1):
            for k in range(9):

                losango(m, eixo + s * math.degrees(1.25 / (10.8 + k * .45)), 10.8 + k * .45, .17, .09, y, C0)
        estrela(m, eixo, 15.0, 16.6, 3, y + .012, OURO_C, OURO)
        x, z = xz(15.75, eixo + 22.5)
        constelacao(m, x, z, i, y)
        for k in (8, 11, 34, 37):
            losango(m, eixo + k, 15.75, .34, .26, y, C3)
    for i in range(120):                                           # moldura na beirada
        a, b = i * 3, (i + 1) * 3
        ra, rb = borda(a), borda(b)
        for d0, d1, cor, h in ((1.45, 1.3, OURO, .0), (1.3, .95, C3 if i % 2 else C0, .002)):
            m.quad(P(ra - d0, a, y + h), P(ra - d1, a, y + h), P(rb - d1, b, y + h), P(rb - d0, b, y + h), cor, PISO)
        if i % 2 == 0:
            r = borda(a + 3)
            losango(m, a + 3, r - 2.0, .3, .3, y, C3 if i % 4 else OURO)


def poste(m, col, r, g, alto=3.0):
    x, z = xz(r, g)
    for y0, y1, r0, r1, cor in ((0, .18, .36, .34, P0), (.18, .55, .24, .17, P2), (.55, alto, .1, .075, P1),
                                (alto, alto + .14, .08, .27, OURO), (alto + .14, alto + .66, .19, .27, LUZ),
                                (alto + .66, alto + 1.05, .36, .0, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, .93 if cor == LUZ else (0 if cor == OURO else PEDRA), 8)
    m.bola(x, Y + alto + 1.12, z, .07, OURO_C, 0, 6, 4)
    col(x - .2, x + .2, z - .2, z + .2, Y, Y + 3)


def vaso(m, col, r, g):
    x, z = xz(r, g)
    for y0, y1, r0, r1, cor in ((0, .14, .42, .38, P0), (.14, .4, .2, .16, P1), (.4, .95, .2, .52, P2), (.95, 1.05, .58, .58, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0 if cor == OURO else PEDRA, 12)
    for k in range(14):
        t, rr = k * 2.4, .12 + .3 * ((k * .618) % 1)

        m.bola(x + rr * math.cos(t), Y + 1.14 + .22 * (1 - rr * 2), z + rr * math.sin(t), .13,
               (FOLHA, 0xf58ab0, FOLHA, 0xc4a6f5, 0xfffaf2)[k % 5], 0, 6, 4)
    col(x - .5, x + .5, z - .5, z + .5, Y, Y + 1.1)


def canteiros_e_bancos(m, col):
    for i, eixo in enumerate(EIXOS):
        a0, a1 = eixo + 7.5, eixo + 37.5
        anel(m, 10.7, 14.4, Y + .3, 0x8fbc62, a0, a1, GRAMA, 8)
        for r in (10.7, 14.4):
            parede(m, r - .2, a0, a1, Y, Y + .46, P1, n=8); parede(m, r + .2, a0, a1, Y, Y + .46, P1, n=8)
            anel(m, r - .24, r + .24, Y + .46, P2, a0, a1, n=8)
            parede(m, r + (.205 if r > 12 else -.205), a0, a1, Y + .3, Y + .35, OURO, 0, 8)
        for a in (a0, a1):
            cil(m, P(10.7, a, Y + .34), P(14.4, a, Y + .34), .2, .2, P2, PEDRA, 6)
            for r in (10.7, 14.4):
                cil(m, P(r, a, Y), P(r, a, Y + .8), .32, .27, P0, PEDRA, 10)
                cil(m, P(r, a, Y + .8), P(r, a, Y + .9), .38, .38, P2, PEDRA, 10)
                m.bola(*P(r, a, Y + 1.12), .24, OURO_C if r < 12 else P2, 0 if r < 12 else PEDRA, 12, 7)
        for k in range(12):                                   # cerca-viva junto à mureta de fora
            m.bola(*P(13.95, a0 + 2 + k * 2.36, Y + .5), .3, FOLHA if k % 2 else 0x6fae52, 0, 7, 5)
        anel(m, 11.9, 12.05, Y + .315, C2, a0 + 3, a1 - 3, PISO, 8)
        for r in (11.3, 12.8, 14.0):                          # colisão do canteiro
            for d in (13, 22.5, 32):
                x, z = xz(r, eixo + d)
                col(x - .65, x + .65, z - .65, z + .65, Y, Y + .45)
        for k in range(5):                                    # banco curvo de frente para a torre
            b0, b1 = eixo + 14 + k * 3.4, eixo + 17.2 + k * 3.4
            anel(m, 17.45, 18.05, Y + .5, P2, b0, b1, n=1); parede(m, 17.45, b0, b1, Y + .36, Y + .5, P1)
            parede(m, 18.07, b0, b1, Y + .5, Y + 1.1, P1); parede(m, 18.17, b0, b1, Y + .5, Y + 1.1, P1)
            cil(m, P(18.12, b0, Y + 1.14), P(18.12, b1, Y + 1.14), .11, .11, OURO, 0, 6)
            caixa(m, 17.75, b0 + .3, Y, Y + .46, .24, .1, P0)

        caixa(m, 17.75, eixo + 30.7, Y, Y + .7, .34, .16, P2)
        caixa(m, 17.75, eixo + 14, Y, Y + .7, .34, .16, P2)
        for d in (16.5, 22.5, 28.5):
            x, z = xz(17.8, eixo + d)
            col(x - .5, x + .5, z - .5, z + .5, Y, Y + .55)
        vaso(m, col, 17.8, eixo + 10.5)
        vaso(m, col, 17.8, eixo + 34.5)
        poste(m, col, 17.0, eixo - 6.2)
        poste(m, col, 17.0, eixo + 6.2)


def pergola(m, col, eixo):
    """caramanchão com glicínias lilases no fim do passeio"""
    for s in (-5, 5):
        for r in (16.9, 18.5):
            x, z = xz(r, eixo + s)
            cil(m, (x, Y, z), (x, Y + .35, z), .28, .22, P0, PEDRA, 8)
            cil(m, (x, Y + .35, z), (x, Y + 3.0, z), .14, .12, P2, PEDRA, 10)
            cil(m, (x, Y + 2.9, z), (x, Y + 3.1, z), .14, .25, OURO, 0, 8)
            col(x - .2, x + .2, z - .2, z + .2, Y, Y + 3)
    for r in (16.9, 18.5):
        arco(m, P(r, eixo - 5, Y + 3.05), P(r, eixo + 5, Y + 3.05), .8, .1, P2)
    for k in range(7):
        a = eixo - 5.6 + k * 1.87
        alt = 3.2 + .72 * math.sin(math.pi * k / 6)
        cil(m, P(16.6, a, Y + alt), P(18.8, a, Y + alt), .06, .06, MADEIRA, 0, 5)
        for j in range(5):
            r = 16.8 + j * .45
            for q in range(3 + (k + j) % 3):
                m.bola(*P(r, a + .5 * math.sin(q + j), Y + alt - .05 - q * .2), .2 - q * .025,
                       (0xc4a6f5, 0x9d7ade, 0xdcc4ff)[(k + j + q) % 3], 0, 6, 4)



def planetario(m, col, eixo):
    """sistema solar de latão sobre pedestal"""
    x, z = xz(17.6, eixo)
    for y0, y1, r0, r1, cor in ((0, .25, 1.15, 1.1, P0), (.25, .45, .85, .8, P2), (.45, 1.3, .4, .28, P1), (1.3, 1.45, .28, .55, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0 if cor == OURO else PEDRA, 16)
    cil(m, (x, Y + 1.45, z), (x, Y + 2.3, z), .05, .05, OURO, 0, 6)
    m.bola(x, Y + 2.4, z, .32, 0xffcf60, .93, 14, 9)
    for k, (r, cor, s) in enumerate(((.55, 0xc9a27a, .08), (.85, 0x6fc4e8, .12), (1.15, 0xe07a60, .1), (1.45, 0xdcc4ff, .17))):
        aro(m, circulo(x, Y + 1.75 + k * .06, z, r, 24), .018, OURO_C)
        a = k * 2.1 + .5
        cil(m, (x + r * math.cos(a), Y + 1.75 + k * .06, z + r * math.sin(a)), (x + r * math.cos(a), Y + 2.3, z + r * math.sin(a)), .015, .015, OURO, 0, 4)
        m.bola(x + r * math.cos(a), Y + 2.38, z + r * math.sin(a), s, cor, .25, 10, 7)
    col(x - 1.1, x + 1.1, z - 1.1, z + 1.1, Y, Y + 1.4)


def obelisco(m, col, eixo):
    x, z = xz(17.6, eixo)
    for y0, y1, r0, r1, cor in ((0, .3, .8, .76, P0), (.3, .8, .55, .5, P2), (.8, .9, .62, .62, OURO), (.9, 3.6, .38, .22, P1), (3.6, 3.75, .3, .3, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0 if cor == OURO else PEDRA, 4 if y0 == .9 else 12)
    for g in (0, 1.05, 2.1):
        aro(m, circulo(x, Y + 4.3, z, .52, 20, 'v', g), .028, OURO_C)
    aro(m, circulo(x, Y + 4.3, z, .52, 20), .028, OURO)
    m.bola(x, Y + 4.3, z, .17, CRISTAL, .93, 10, 7)
    col(x - .7, x + .7, z - .7, z + .7, Y, Y + 1.0)


def portico(m, col):
    for a in (-18, -6):
        cil(m, P(18.6, a, Y), P(18.6, a, Y + .7), .7, .6, P0, PEDRA, 8)
        cil(m, P(18.6, a, Y + .7), P(18.6, a, Y + 4.6), .42, .34, P2, PEDRA, 12)
        for y in (1.6, 2.6, 3.6):

            cil(m, P(18.6, a, Y + y), P(18.6, a, Y + y + .1), .46, .46, OURO, 0, 12)
        cil(m, P(18.6, a, Y + 4.6), P(18.6, a, Y + 5.0), .38, .62, OURO, 0, 8)
        cil(m, P(18.6, a, Y + 5.0), P(18.6, a, Y + 6.6), .4, 0, P1, PEDRA, 8)
        m.bola(*P(18.6, a, Y + 6.75), .2, OURO_C, 0, 8, 5)
        x, z = xz(18.6, a)
        col(x - .5, x + .5, z - .5, z + .5, Y, Y + 4)
    for h, sobe, esp, cor in ((4.4, 2.1, .24, P2), (4.1, 1.85, .08, OURO)):
        pts = arco(m, P(18.6, -18, Y + h), P(18.6, -6, Y + h), sobe, esp, cor, 0 if cor == OURO else PEDRA)
    m.bola(*P(18.6, -12, Y + 6.55), .34, LUZ, .93, 12, 8)
    for g in (0, 90, 45, 135):
        t = math.radians(g)
        x, y, z = P(18.6, -12, Y + 6.55)
        lx, lz = -math.sin(math.radians(-12)), math.cos(math.radians(-12))
        L = .75 if g % 90 == 0 else .5
        cil(m, (x - lx * L * math.cos(t), y - L * math.sin(t), z - lz * L * math.cos(t)),
            (x + lx * L * math.cos(t), y + L * math.sin(t), z + lz * L * math.cos(t)), .04, .04, OURO_C, 0, 5)


def cupula_por_dentro(m, h):
    """céu estrelado no forro, com constelações e a fenda do telescópio aberta"""
    def D(a, f, k=1.0):
        t = f * math.pi / 2
        return P(7.25 * k * math.cos(t), a, h + HC + 1.0 + 4.45 * k * math.sin(t))
    aberto = lambda a: abs((a - AZ + 180) % 360 - 180) < 25
    for i in range(32):
        a, b = i * 11.25, (i + 1) * 11.25
        if aberto(a + 5.6):
            continue
        for j in range(7):
            m.quad(D(b, j / 8), D(a, j / 8), D(a, (j + 1) / 8), D(b, (j + 1) / 8), AZUL, 0)
    for k in range(150):
        a, f = (k * .7548776662 % 1) * 360, .06 + .8 * (k * .5698402909 % 1)

        if not aberto(a):
            m.bola(*D(a, f, .975), .1 if k % 11 == 0 else .048, 0xffe9a0 if k % 3 else 0xbdefff, .93, 6, 4)
    for k in range(6):
        a0 = 20 + 47 * k
        if aberto(a0) or aberto(a0 + 22):
            continue
        estrelas, lig = CONSTEL[k]
        pt = [D(a0 + e[0] * 12, .34 + .2 * (k % 2) + e[1] * .13, .968) for e in estrelas]
        for i in range(0, len(lig), 2):
            cil(m, pt[int(lig[i])], pt[int(lig[i + 1])], .016, .016, 0xbdefff, .8, 4)
        for p in pt:
            m.bola(*p, .11, 0xffe9a0, .93, 7, 5)


def torre(m, col, plats):
    import cercas_plataforma as CP, ilha_nova as I
    # ---------------- embasamento em dois degraus
    for r, a, cor in ((8.0, .16, C0), (7.4, .32, C2)):
        anel(m, 0, r, Y + a, cor, e=PISO, n=64)
        parede(m, r, 0, 360, Y, Y + a, P0, n=64)
        parede(m, r + .01, 0, 360, Y + a - .05, Y + a - .02, OURO, 0, 64)
        chao_redondo(plats, r - .1, Y + a)
    # ---------------- fuste: pilastras, contrafortes, janelas, porta, cornijas
    parede(m, R, 0, 360, Y, Y + ALT, P1, n=8)
    niveis = (0, 4.6, 9.2, ALT)
    for i in range(8):
        a, f, rf = i * 45, i * 45 + 22.5, R * C
        for j, rr in enumerate((.42, .34, .27)):
            h0, h1 = niveis[j], niveis[j + 1]
            cil(m, P(R, a, Y + h0), P(R, a, Y + h1), rr, rr * .92, P2, PEDRA, 8)
            cil(m, P(R, a, Y + h0 + .32), P(R, a, Y + h0 + .55), rr * 1.3, rr * 1.15, P0, PEDRA, 8)
            m.bola(*P(R + rr * .7, a, Y + h1 - .4), .17, OURO, 0, 8, 5)

        for k, (h, alto) in enumerate(((1.2, 2.5), (5.6, 2.5), (10.0, 2.7))):
            if k == 0 and i == 0:
                continue
            janela(m, f, rf, Y + h, 1.25, alto)
    # porta de entrada (virada para o pórtico)
    janela(m, -22.5 + 360, R * C, Y + .34, 1.5, 3.1)
    caixa(m, R * C + .06, -22.5, Y + .32, Y + 2.3, .04, .6, MADEIRA, 0)
    for h in (4.45, 9.05):
        cornija(m, R, Y + h, 8, .34)
    s = R / 2.3
    for dx, dz in ((2.15, .9), (.9, 2.15), (1.65, 1.65)):
        col(CX - dx * s, CX + dx * s, CZ - dz * s, CZ + dz * s, Y, Y + ALT - .5)
    # ---------------- escada de pedra em volta, com balaustrada
    ant = None
    for i in range(N):
        a0, a1, h = i * ARCO / N, (i + 1) * ARCO / N, Y + ALT * (i + 1) / N
        anel(m, RI, RE, h, C2 if i % 2 else C1, a0, a1, PISO, 2)
        anel(m, RI, RE, h - .45, ESC, a0, a1, PEDRA, 2)
        parede(m, RE, a0, a1, h - .45, h, P1, n=2)
        for a in (a0, a1):
            m.quad(P(RI, a, h - .45), P(RE, a, h - .45), P(RE, a, h), P(RI, a, h), P0, PEDRA)
        parede(m, RE + .03, a0, a1, h - .1, h - .03, OURO, 0, 2)
        x, z = xz((RI + RE) / 2, (a0 + a1) / 2)
        plats.append((x - 1.0, x + 1.0, z - 1.0, z + 1.0, round(h, 3)))
        topo = P(RE - .15, a1, h + 1.1)
        cil(m, P(RE - .15, a1, h), topo, .09, .065, P2, PEDRA, 8)
        m.bola(*P(RE - .15, a1, h + .5), .13, P1, PEDRA, 8, 5)
        if ant:
            cil(m, ant, topo, .1, .1, P2, PEDRA, 8)
        ant = topo
        if i % 6 == 2:
            m.bola(topo[0], topo[1] + .22, topo[2], .18, LUZ, .93, 10, 6)

    # ---------------- observatório sobre mísulas
    h = Y + ALT
    for i in range(16):
        a = i * 22.5 + 11
        if 225 < a < 345:
            cil(m, P(RE, a, h - 1.0), P(RB - .5, a, h - .45), .2, .24, P2, PEDRA, 6)
            continue
        cil(m, P(R, a, h - 3.2), P(5.9, a, h - 1.4), .18, .24, P0, PEDRA, 6)
        cil(m, P(5.9, a, h - 1.4), P(RB - .5, a, h - .45), .24, .28, P2, PEDRA, 6)
        m.bola(*P(5.9, a, h - 1.5), .3, OURO, 0, 10, 6)
    for r0, r1, a0, a1 in ((0, RI, 0, 360), (RI, RE, 0, VAO0), (RI, RE, ARCO, 360), (RE, RB, 0, 360)):
        anel(m, r0, r1, h + .01, C1, a0, a1, PISO, max(8, int((a1 - a0) / 5)))
        anel(m, r0, r1, h - .45, ESC, a0, a1)
    for a0, a1 in ((0, VAO0), (ARCO, 360)):                      # céu no piso
        for r0, r1, cor in ((3.75, 3.9, OURO), (5.5, 5.65, C3)):
            anel(m, r0, r1, h + .022, cor, a0, a1, PISO)
    for r0, r1, cor in ((6.5, 7.15, AZUL), (6.4, 6.5, OURO), (7.15, 7.25, OURO), (8.1, 8.3, C3)):
        anel(m, r0, r1, h + .022, cor, e=PISO, n=72)
    for k in range(72):
        losango(m, k * 5, 6.82, .22 if k % 6 == 0 else .07, .07 if k % 6 == 0 else .04, h + .032, OURO_C)
    parede(m, RB, 0, 360, h - .45, h, P1, n=72)
    cornija(m, RB - .2, h - .55, 72, .26)
    z = -RB
    while z < RB - 1e-6:
        ini = None
        for k in range(int(2 * RB / .5) + 1):
            x = -RB + k * .5
            r = math.hypot(x + .25, z + .25)
            g = math.degrees(math.atan2(z + .25, x + .25)) % 360
            ok = k < int(2 * RB / .5) and r <= RB and not (RI < r < RE and VAO0 <= g < ARCO - 4)
            if ok and ini is None:
                ini = x

            elif not ok and ini is not None:
                plats.append((CX + ini, CX + x, CZ + z, CZ + z + .5, h)); ini = None
        z += .5
    CP.construir_cercas(m, [([xz(RB - .3, a) for a in range(0, 360, 5)], True, h)], cor=I._cor_cerca,
                        pedra=PEDRA, pedra_esc=ESC, pedra_clara=P2, bola_cor=P1, spacing=2.3)
    # ---------------- arcada e cúpula com fenda
    cols = [22.5 + 45 * i for i in range(8)]
    for a in cols:
        for d in (-2.4, 2.4):
            cil(m, P(RC, a + d, h + .35), P(RC, a + d, h + HC - .2), .17, .14, P2, PEDRA, 12)
            cil(m, P(RC, a + d, h + HC - .3), P(RC, a + d, h + HC), .15, .28, OURO, 0, 10)
        caixa(m, RC, a, h, h + .35, .32, .62, P0)
        caixa(m, RC, a, h + HC, h + HC + .9, .34, .6, P1)
        cil(m, P(RC, a, h + HC + .9), P(RC, a, h + HC + 1.3), .3, .3, P2, PEDRA, 8)
        cil(m, P(RC, a, h + HC + 1.3), P(RC, a, h + HC + 2.9), .3, 0, P1, PEDRA, 8)
        m.bola(*P(RC, a, h + HC + 3.0), .16, OURO_C, 0, 8, 5)
        x, z = xz(RC, a)
        col(x - .35, x + .35, z - .35, z + .35, h, h + HC)
    for a in cols:
        if not abs((a + 22.5 - AZ + 180) % 360 - 180) < 30:
            arco(m, P(RC, a + 2.4, h + HC - 1.3), P(RC, a + 42.6, h + HC - 1.3), 1.25, .14, P2)
            arco(m, P(RC, a + 2.4, h + HC - 1.5), P(RC, a + 42.6, h + HC - 1.5), 1.1, .05, OURO, 0)

    def D(a, f, k=1.0):
        t = f * math.pi / 2
        return P(7.45 * k * math.cos(t), a, h + HC + 1.0 + 4.6 * k * math.sin(t))
    livre = lambda a: abs((a - AZ + 180) % 360 - 180) < 25
    for i in range(32):
        a, b = i * 11.25, (i + 1) * 11.25
        if livre(a + 5.6):
            continue
        for j in range(7):

            m.quad(D(a, j / 8), D(b, j / 8), D(b, (j + 1) / 8), D(a, (j + 1) / 8), P2 if (i // 4) % 2 else P1, PEDRA)
        cil(m, D(a, 0), D(b, 0), .26, .26, P0, PEDRA, 6)
        cil(m, D(a, .06), D(b, .06), .12, .12, OURO, 0, 6)
        cil(m, D(a, .62, 1.01), D(b, .62, 1.01), .07, .07, OURO, 0, 5)
        if i % 2 == 0 or livre(a - 5.6):
            for j in range(7):
                cil(m, D(a, j / 8, 1.01), D(a, (j + 1) / 8, 1.01), .09, .09, OURO_C, 0, 5)
        if livre(b + 5.6):
            for j in range(7):
                cil(m, D(b, j / 8, 1.01), D(b, (j + 1) / 8, 1.01), .14, .14, OURO_C, 0, 6)
    topo = h + HC + 5.55
    for y0, y1, r0, r1, cor in ((0, .35, 1.55, 1.3, P0), (.35, 1.4, .8, .8, P2), (1.4, 3.0, 1.05, .0, P1), (2.8, 4.1, .08, .03, OURO)):
        cil(m, (CX, topo + y0, CZ), (CX, topo + y1, CZ), r0, r1, cor, 0 if cor == OURO else PEDRA)
    m.bola(CX, topo + 4.2, CZ, .34, 0xffe9a0, .93, 12, 8)
    for g in (0, 1.05, 2.1):
        aro(m, circulo(CX, topo + 4.2, CZ, 1.0, 20, 'v', g), .045, OURO_C)
    cupula_por_dentro(m, h)


def tubo_telescopio(m, h, az, el):
    """parte móvel (gira em volta do eixo do garfo, a 3,4 m do piso); separada da montagem para a mecânica futura"""
    g, e = math.radians(az), math.radians(el)
    d = (math.cos(e) * math.cos(g), math.sin(e), math.cos(e) * math.sin(g))
    lado = (-math.sin(g), 0, math.cos(g))
    cima = (-math.sin(e) * math.cos(g), math.cos(e), -math.sin(e) * math.sin(g))
    def T(s, o=0.0, v=0.0):
        return tuple((CX, h + 3.4, CZ)[k] + d[k] * s + lado[k] * o + cima[k] * v for k in range(3))
    for s0, s1, r0, r1, cor in ((-3.1, -2.8, .2, .45, OURO), (-2.8, -2.45, .5, .5, OURO_C), (-2.45, -.7, .5, .55, MARFIM),
                                (-.7, .7, .66, .66, OURO), (.7, 4.0, .6, .72, MARFIM), (4.0, 5.3, .78, .82, OURO_C),
                                (5.3, 6.3, .95, 1.0, MARFIM), (6.3, 6.45, 1.08, 1.08, OURO)):
        cil(m, T(s0), T(s1), r0, r1, cor, 0, 28)
    for s, r in ((-2.45, .55), (-1.6, .56), (-.75, .7), (.62, .71), (1.7, .67), (2.8, .7), (3.9, .76), (5.28, .99), (6.2, 1.05)):

        cil(m, T(s), T(s + .14), r, r, OURO, 0, 28)
        for k in range(14):                                   # rebites
            t = 2 * math.pi * k / 14
            m.bola(*T(s + .07, r * math.cos(t), r * math.sin(t)), .045, OURO_C, 0, 5, 3)
    for k in range(6):                                        # frisos de madeira
        t = 2 * math.pi * k / 6 + .5
        cil(m, T(.85, .63 * math.cos(t), .63 * math.sin(t)), T(3.85, .73 * math.cos(t), .73 * math.sin(t)), .03, .03, MADEIRA, 0, 5)
    cil(m, T(6.46), T(6.47), .9, .9, 0x1c2438, 0, 28)        # boca e lente
    cil(m, T(6.47), T(6.5), .72, .66, CRISTAL, .93, 28)
    cil(m, T(6.5), T(6.52), .24, .2, 0xeaffff, .93, 20)
    for s in (.0, 2.6):                                       # luneta buscadora
        cil(m, T(s, 0, .62), T(s, 0, 1.05), .07, .06, OURO, 0, 8)
    cil(m, T(-.8, 0, 1.12), T(3.0, 0, 1.12), .15, .19, OURO_C, 0, 14)
    cil(m, T(3.0, 0, 1.12), T(3.35, 0, 1.12), .25, .25, OURO, 0, 14)
    cil(m, T(3.36, 0, 1.12), T(3.37, 0, 1.12), .19, .19, CRISTAL, .93, 14)
    cil(m, T(-1.15, 0, 1.12), T(-.8, 0, 1.12), .09, .13, MADEIRA, 0, 10)
    cil(m, T(-3.1), T(-3.5), .17, .17, OURO, 0, 12)           # prisma e ocular
    cil(m, T(-3.45), T(-3.45, 0, .55), .14, .11, OURO_C, 0, 12)
    cil(m, T(-3.45, 0, .55), T(-3.45, 0, .78), .17, .17, MADEIRA, 0, 12)
    cil(m, T(-3.45, 0, .78), T(-3.45, 0, .8), .09, .09, CRISTAL, .93, 12)
    for s in (-1, 1):                                         # botões de foco
        cil(m, T(-2.65, s * .48), T(-2.65, s * .72), .07, .07, OURO, 0, 8)
        cil(m, T(-2.65, s * .72), T(-2.65, s * .86), .18, .18, MADEIRA, 0, 12)
    cil(m, T(-1.3, 0, -.5), T(-1.3, 0, -1.7), .07, .07, OURO, 0, 8)  # contrapeso
    for v, r in ((-1.25, .34), (-1.45, .42), (-1.66, .3)):
        cil(m, T(-1.3, 0, v), T(-1.3, 0, v - .15), r, r, MADEIRA if r > .4 else OURO, 0, 18)


def engrenagem(m, centro, u, v, r, dentes, cor, esp=.07, raios=6):
    """roda dentada no plano (u, v)"""
    def q(rr, t):
        return tuple(centro[k] + rr * (u[k] * math.cos(t) + v[k] * math.sin(t)) for k in range(3))

    for i in range(32):
        cil(m, q(r, i * math.pi / 16), q(r, (i + 1) * math.pi / 16), esp, esp, cor, 0, 6)
    for i in range(dentes):
        t = 2 * math.pi * i / dentes
        cil(m, q(r, t), q(r + esp * 2.3, t), esp * .75, esp * .45, cor, 0, 5)
    for i in range(raios):
        cil(m, centro, q(r, 2 * math.pi * i / raios), esp * .6, esp * .6, OURO, 0, 5)
    m.bola(*centro, esp * 1.9, OURO_C, 0, 8, 5)


def montagem(m, col, h):
    """base giratória graduada, coluna, coroa dentada e garfo"""
    for r0, r1, y0, y1, cor in ((2.6, 2.55, 0, .14, P0), (2.3, 2.25, .14, .26, P2), (1.25, 1.1, .26, .55, P0),
                                (.75, .55, .55, 1.6, P2), (.66, .66, .9, 1.02, OURO), (.55, 1.0, 1.6, 1.9, OURO)):
        cil(m, (CX, h + y0, CZ), (CX, h + y1, CZ), r0, r1, cor, 0 if cor == OURO else PEDRA, 28)
    aro(m, circulo(CX, h + .29, CZ, 2.02, 48), .05, OURO)
    aro(m, circulo(CX, h + .29, CZ, 1.6, 48), .035, OURO_C)
    for k in range(72):
        a = k * 5
        cil(m, P(1.68 if k % 6 == 0 else 1.86, a, h + .28), P(1.97, a, h + .28), .025, .025, OURO_C, 0, 4)
    for k in range(8):
        m.bola(*P(2.42, k * 45, h + .2), .1, OURO, 0, 7, 5)
    for k in range(4):                                        # mãos-francesas
        a = 45 + 90 * k
        cil(m, P(1.5, a, h + .3), P(.58, a, h + 1.35), .11, .08, OURO, 0, 8)
        m.bola(*P(1.5, a, h + .36), .17, OURO_C, 0, 8, 5)
    engrenagem(m, (CX, h + 1.98, CZ), (1, 0, 0), (0, 0, 1), 1.1, 36, OURO_C, .08, 8)
    g = math.radians(AZ)
    d, lado = (math.cos(g), 0, math.sin(g)), (-math.sin(g), 0, math.cos(g))
    def Q(s, o, v):
        return (CX + d[0] * s + lado[0] * o, h + v, CZ + d[2] * s + lado[2] * o)
    cil(m, Q(0, -1.0, 2.15), Q(0, 1.0, 2.15), .24, .24, OURO, 0, 14)

    for o in (-1, 1):                                         # garfo
        for s in (-.45, .45):
            cil(m, Q(s, o * .95, 2.15), Q(s * .35, o * .95, 3.4), .17, .12, OURO, 0, 10)
        cil(m, Q(0, o * .95, 2.15), Q(0, o * .95, 3.4), .1, .1, MADEIRA, 0, 8)
        cil(m, Q(0, o * .62, 3.4), Q(0, o * 1.12, 3.4), .36, .36, OURO_C, 0, 20)
        m.bola(*Q(0, o * 1.16, 3.4), .2, CRISTAL, .93, 10, 7)
    engrenagem(m, Q(0, 1.24, 3.4), d, (0, 1, 0), .78, 24, OURO, .055)
    engrenagem(m, Q(.85, 1.3, 2.45), d, (0, 1, 0), .3, 10, OURO_C, .05, 4)
    volante = Q(-.2, -1.45, 2.7)
    cil(m, Q(-.2, -.9, 2.7), volante, .06, .06, OURO, 0, 8)
    engrenagem(m, volante, d, (0, 1, 0), .46, 0, MADEIRA, .055)
    col(CX - 1.3, CX + 1.3, CZ - 1.3, CZ + 1.3, h, h + 2.2)


def mobilia(m, col, h):
    """poltrona do observador, mesa de cartas celestes, globo, planetário, estante e astrolábio"""
    # poltrona atrás da ocular
    a = AZ - 180
    cil(m, P(4.9, a, h), P(4.9, a, h + .45), .16, .12, OURO, 0, 10)
    caixa(m, 4.9, a, h + .45, h + .7, .48, .5, 0x6a4a8a, 0)
    caixa(m, 5.36, a, h + .7, h + 1.75, .1, .52, 0x7a589c, 0)
    for s in (-1, 1):
        caixa(m, 4.9, a + s * 6.4, h + .7, h + 1.0, .44, .08, MADEIRA, 0)
    cil(m, P(5.4, a - 6, h + 1.82), P(5.4, a + 6, h + 1.82), .08, .08, OURO, 0, 8)
    # mesa com carta celeste, livros e lampião
    cil(m, P(6.0, 112, h), P(6.0, 112, h + .9), .2, .12, MADEIRA, 0, 10)
    cil(m, P(6.0, 112, h + .9), P(6.0, 112, h + 1.02), .95, .95, MADEIRA, 0, 24)
    x, z = xz(6.0, 112)
    disco(m, x, h + 1.03, z, .72, AZUL, 0)
    for r in (.3, .52):
        aro(m, circulo(x, h + 1.045, z, r, 24), .01, OURO_C)
    for k in range(16):

        t, rr = k * 2.39, .12 + .55 * ((k * .618) % 1)
        m.bola(x + rr * math.cos(t), h + 1.05, z + rr * math.sin(t), .028, 0xffe9a0, .9, 5, 3)
    for k, cor in enumerate((0x9a4a50, 0x4a6a8a, 0x5a7a4a)):
        caixa(m, 6.55, 110 + k * .6, h + 1.03 + k * .09, h + 1.11 + k * .09, .17, .24, cor, 0)
    m.bola(*P(5.5, 115, h + 1.22), .14, LUZ, .93, 10, 7)
    col(x - .95, x + .95, z - .95, z + .95, h, h + 1.0)
    # globo celeste
    x, z = xz(6.0, 40)
    cil(m, (x, h, z), (x, h + .12, z), .55, .5, MADEIRA, 0, 14)
    cil(m, (x, h + .12, z), (x, h + .75, z), .09, .07, OURO, 0, 8)
    m.bola(x, h + 1.45, z, .6, 0x3a5080, .15, 20, 14)
    aro(m, circulo(x, h + 1.45, z, .7, 28), .03, OURO_C)
    aro(m, circulo(x, h + 1.45, z, .7, 28, 'v', .7), .03, OURO)
    for k in range(34):
        u, t = -1 + 2 * ((k + .5) / 34), k * 2.39996
        s = math.sqrt(1 - u * u)
        m.bola(x + .61 * s * math.cos(t), h + 1.45 + .61 * u, z + .61 * s * math.sin(t), .028, 0xffe9a0, .93, 5, 3)
    col(x - .65, x + .65, z - .65, z + .65, h, h + 2.0)
    # planetário pequeno
    x, z = xz(6.0, 75)
    cil(m, (x, h, z), (x, h + .8, z), .18, .1, MADEIRA, 0, 10)
    m.bola(x, h + 1.05, z, .19, 0xffcf60, .93, 10, 7)
    for k, cor in enumerate((0x6fc4e8, 0xe07a60, 0xdcc4ff)):
        r, t = .38 + k * .2, k * 2.2
        aro(m, circulo(x, h + .85 + k * .05, z, r, 20), .012, OURO_C)
        m.bola(x + r * math.cos(t), h + 1.0, z + r * math.sin(t), .07 + k * .015, cor, .2, 8, 5)
    col(x - .5, x + .5, z - .5, z + .5, h, h + 1.0)
    # estante curva com livros e rolos
    cores = (0x9a4a50, 0x4a6a8a, 0x5a7a4a, 0xc79a48, 0x6a4a8a, 0xe8dcc0)
    for s, a in enumerate((172, 180, 188)):
        caixa(m, 6.3, a, h, h + .14, .28, .46, MADEIRA, 0)
        for dy in (.75, 1.45, 2.15):

            caixa(m, 6.3, a, h + dy, h + dy + .09, .28, .46, MADEIRA, 0)
        for d in (-4, 4):
            caixa(m, 6.3, a + d, h, h + 2.24, .28, .04, MADEIRA, 0)
        for j, dy in enumerate((.14, .84, 1.54)):
            for k in range(8):
                caixa(m, 6.3, a - 3.1 + k * .88, h + dy, h + dy + .36 + .2 * ((k * 3 + j + s) % 4) / 4, .2, .045,
                      cores[(k + j * 2 + s) % 6], 0)
        x, z = xz(6.3, a)
        col(x - .45, x + .45, z - .45, z + .45, h, h + 2.2)
    # astrolábio em pedestal
    x, z = xz(6.5, 262)
    cil(m, (x, h, z), (x, h + 1.0, z), .28, .12, P2, PEDRA, 10)
    for g in (0, 1.05, 2.1):
        aro(m, circulo(x, h + 1.65, z, .6, 24, 'v', g), .03, OURO_C)
    aro(m, circulo(x, h + 1.65, z, .6, 24), .03, OURO)
    m.bola(x, h + 1.65, z, .16, CRISTAL, .93, 10, 7)
    col(x - .5, x + .5, z - .5, z + .5, h, h + 2.0)


def construir(m, viga, luz, col, plats):
    import ilha_nova as I
    cache = {}
    def borda(g):
        g %= 360
        if g not in cache:
            cache[g] = I._borda2(math.radians(g))
        return cache[g]
    h = Y + ALT
    mosaico(m, borda)
    torre(m, col, plats)
    montagem(m, col, h)
    tubo_telescopio(m, h, AZ, EL)

    mobilia(m, col, h)
    canteiros_e_bancos(m, col)
    portico(m, col)
    pergola(m, col, EIXOS[2])
    pergola(m, col, EIXOS[6])
    planetario(m, col, EIXOS[4])
    for i in (1, 3, 5, 7):
        obelisco(m, col, EIXOS[i])
    for a in (60, 200, 325):
        luz(*P(4.5, a, h + 3.5))
    for a in (33, 213):
        luz(*P(13.0, a, Y + 3.5))


def jardim(J):
    """árvores floridas, topiarias e flores, com as mesmas plantas dos jardins do térreo"""
    antes, J.Y = J.Y, Y + .31
    J.R.seed(1225)
    for i, eixo in enumerate(EIXOS):
        x, z = xz(12.6, eixo + 22.5)
        J.arvore(x, z, 3.4, 1.85, J.PINK if i % 2 else J.LILAS, J.ROSA if i % 2 else J.ROXO, luzes=1)
        for d in (13.5, 31.5):
            x, z = xz(12.7, eixo + d)
            J.arvore(x, z, 1.3, .62, J.LILAS if i % 2 else J.PINK, J.BRANCO, luzes=0)
        for k in range(26):
            r = (11.15, 11.55, 13.35, 11.2)[k % 4]
            x, z = xz(r, eixo + 11 + (k * 7.3) % 23)
            J.canteiro(x, z, i + k // 3)
    J.Y = antes
