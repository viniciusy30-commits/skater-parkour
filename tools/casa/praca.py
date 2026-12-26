# -*- coding: utf-8 -*-
"""Praça-jardim e torre-observatório no topo da biblioteca. Usa a pedra, a balaustrada,
as árvores e as flores do resto do mapa (o cinza com textura de pedra sai creme na gravação)."""
import math

CX, CZ, Y = 44.0, 17.0, 18.0          # centro da plataforma: a torre fica exatamente no meio
ALT, N, ARCO = 15.0, 75, 330          # altura do observatório, degraus de 20 cm, volta da escada
VAO0 = 200                            # o piso do observatório abre de VAO0 até ARCO para a escada chegar
R = 3.4                               # raio (nos cantos) do fuste octogonal
C = math.cos(math.radians(22.5))
RI, RE = R * C, 5.9                   # escada: raio de dentro e de fora
RB = 9.0                              # beiral do observatório (céu aberto, sem teto)
E0 = -12.0                            # meio do vão da cerca (-16 a -8), onde a escadaria desemboca: a praça é simétrica a partir dele
B = E0 - 120                          # começo da escada da torre (a porta fica livre por baixo)
AZ, EL = E0 + 90, 30
PEDRA, PISO, RELVA = 0.11, 0.064, 0.02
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


def face(ang, r, y):
    """ponto na face do octógono: v = lado, h = altura, d = saliência"""
    t = math.radians(ang)
    return lambda v, h, d=0.0: (CX + (r + d) * math.cos(t) - v * math.sin(t), y + h, CZ + (r + d) * math.sin(t) + v * math.cos(t))


def estrelinha(m, Q, v, h, s, d, cor=OURO_C):
    c = Q(v, h, d + .02)
    for k in range(4):
        a = k * math.pi / 2
        p = Q(v + s * math.cos(a), h + s * math.sin(a), d)
        for g in (.8, -.8):
            m.tri(c, p, Q(v + s * .3 * math.cos(a + g), h + s * .3 * math.sin(a + g), d), cor, .55)



def nicho(m, ang, r, y, larg, alto, k):
    """painel entalhado: arco cego de pedra clara com uma constelação dourada em relevo (não parece janela)"""
    Q = face(ang, r, y)
    w, reto = larg / 2, alto - larg * .8
    topo = arco(m, Q(-w, reto, .09), Q(w, reto, .09), larg * .8, .11, C2)
    m.quad(Q(-w, 0, .03), Q(w, 0, .03), Q(w, reto, .03), Q(-w, reto, .03), C0, PEDRA)
    for a, b in zip(topo, topo[1:]):
        recua = lambda p: tuple(p[j] - (math.cos(math.radians(ang)), 0, math.sin(math.radians(ang)))[j] * .06 for j in range(3))
        m.tri(Q(0, reto, .03), recua(a), recua(b), C0, PEDRA)
    arco(m, Q(-w + .14, reto, .07), Q(w - .14, reto, .07), larg * .62, .025, OURO, 0)
    for v in (-w, w):
        cil(m, Q(v, 0, .09), Q(v, reto, .09), .11, .11, C2, PEDRA, 8)
        cil(m, Q(v, reto - .12, .09), Q(v, reto + .06, .09), .15, .15, OURO, 0, 8)
    for h, e, cor, d in ((-.08, .13, P1, .12), (-.27, .07, OURO, .1)):
        cil(m, Q(-w - .2, h, d), Q(w + .2, h, d), e, e, cor, 0 if cor == OURO else PEDRA, 8)
    ch = reto * .62                                               # medalhão: estrela de oito pontas num aro
    def aro_painel(raio, esp):
        pts = [Q(raio * math.cos(i * math.pi / 12), ch + raio * math.sin(i * math.pi / 12), .06) for i in range(25)]
        for p, q in zip(pts, pts[1:]):
            cil(m, p, q, esp, esp, OURO, 0, 5)
    aro_painel(.52, .03)
    aro_painel(.45, .014)
    for i in range(8):
        t, comp = i * math.pi / 4, .42 if i % 2 == 0 else .27
        ponta = Q(comp * math.cos(t), ch + comp * math.sin(t), .055)
        for lado, cor in ((-1, OURO_C), (1, OURO)):
            u = t + lado * math.pi / 8
            m.tri(Q(0, ch, .11), ponta, Q(.11 * math.cos(u), ch + .11 * math.sin(u), .055), cor, 0)
    m.bola(*Q(0, ch, .11), .06, OURO_C, 0, 8, 5)


def astro(m, ang, r, y, raio, tipo):
    Q = face(ang, r, y)
    def aro_(rr, esp, d, cor=OURO_C):
        aro(m, [Q(rr * math.cos(u), rr * math.sin(u), d) for u in (j * math.pi / 14 for j in range(29))], esp, cor)
    def disco_(rr, d, cor, e=0.0):
        for j in range(24):

            a, b = j * math.pi / 12, (j + 1) * math.pi / 12
            m.tri(Q(0, 0, d), Q(rr * math.cos(a), rr * math.sin(a), d), Q(rr * math.cos(b), rr * math.sin(b), d), cor, e)
    disco_(raio, .04, AZUL)
    aro_(raio, .055, .08); aro_(raio * .8, .022, .07, OURO)
    if tipo == 0:                                              # sol
        for j in range(12):
            a = j * math.pi / 6
            L = raio * (.72 if j % 2 == 0 else .55)
            m.tri(Q(L * math.cos(a), L * math.sin(a), .09), Q(raio * .3 * math.cos(a - .3), raio * .3 * math.sin(a - .3), .09),
                  Q(raio * .3 * math.cos(a + .3), raio * .3 * math.sin(a + .3), .09), OURO_C, .5)
        m.bola(*Q(0, 0, .06), raio * .3, LUZ, .93, 14, 8)
    elif tipo == 1:                                            # lua crescente e estrelas
        disco_(raio * .52, .09, MARFIM, .5)
        for j in range(24):
            a, b = j * math.pi / 12, (j + 1) * math.pi / 12
            m.tri(Q(raio * .22, raio * .12, .11), Q(raio * .22 + raio * .43 * math.cos(a), raio * .12 + raio * .43 * math.sin(a), .11),
                  Q(raio * .22 + raio * .43 * math.cos(b), raio * .12 + raio * .43 * math.sin(b), .11), AZUL, 0)
        estrelinha(m, Q, raio * .35, raio * .25, raio * .16, .13)
        estrelinha(m, Q, raio * .12, -raio * .42, raio * .1, .13)
    else:                                                      # planeta com anel
        m.bola(*Q(0, 0, .06), raio * .34, CRISTAL, .7, 14, 9)
        aro(m, [Q(raio * .66 * math.cos(u), raio * .2 * math.sin(u) + raio * .22 * math.cos(u), .12 + .14 * math.sin(u) * -1 if math.sin(u) < 0 else .12)
                for u in (j * math.pi / 14 for j in range(29))], .028, OURO_C)
        for v, h in ((-.45, .42), (.46, -.4), (.1, .6)):
            estrelinha(m, Q, raio * v, raio * h, raio * .1, .09)


def fases(m, ang, r, y):
    """as fases da lua, em cinco contas"""
    Q = face(ang, r, y)
    cil(m, Q(-.85, 0, .05), Q(.85, 0, .05), .025, .025, OURO, 0, 5)
    for j, raio in enumerate((.09, .12, .17, .12, .09)):

        m.bola(*Q((j - 2) * .38, 0, .07), raio, LUZ if j == 2 else (OURO_C if j in (1, 3) else OURO), .93 if j == 2 else 0, 10, 7)


def porta_torre(m, rf):
    """vão em arco com a galáxia ao fundo; as folhas de madeira são desenhadas e abertas pelo app (TorreGalaxia.kt)"""
    Q = face(E0, rf, Y + .32)
    w, reto = .8, 2.0
    topo = arco(m, Q(-w, reto, .11), Q(w, reto, .11), 1.2, .13, C2)
    AZUL_G = 0x171238
    m.quad(Q(-w, 0, .05), Q(w, 0, .05), Q(w, reto, .05), Q(-w, reto, .05), AZUL_G, .9)
    for a, b in zip(topo, topo[1:]):
        m.tri(Q(0, reto, .05), (a[0], a[1], a[2]), (b[0], b[1], b[2]), AZUL_G, .9)
    for i in range(46):                                           # espiral de estrelas no fundo do vão
        t = i * .42; d = .06 + i * .0145
        m.bola(*Q(d * math.cos(t) * .8, 1.45 + d * math.sin(t) * 1.3, .06), .03 - i * .0003,
               (0xfff0c4, 0xf7a8cc, 0x9fd9e5)[i % 3], .93, 5, 3)
    for v in (-w, w):
        cil(m, Q(v, 0, .11), Q(v, reto, .11), .13, .13, C2, PEDRA, 8)
        cil(m, Q(v * 1.55, 1.75, .25), Q(v * 1.55, 2.1, .25), .1, .15, LUZ, .93, 8)
        cil(m, Q(v * 1.55, 2.1, .25), Q(v * 1.55, 2.3, .25), .2, 0, OURO, 0, 8)
        cil(m, Q(v * 1.55, 1.9, 0), Q(v * 1.55, 1.75, .25), .03, .03, OURO, 0, 5)
    astro(m, E0, rf, Y + 4.25, .42, 1)


def pecas_caracol():
    """5 lances de 15 degraus (30 cm de fundo no meio da largura, 20 cm de altura) com 4 patamares: (a0, a1, altura, é patamar)"""
    grau = math.degrees(0.3 / ((RI + RE) / 2))
    patamar = (ARCO - N * grau) / 4
    out, a = [], B
    for k in range(5):
        for j in range(15):
            out.append((a, a + grau, Y + (k * 15 + j + 1) * 0.2, False)); a += grau
        if k < 4:
            out.append((a, a + patamar, Y + (k + 1) * 3.0, True)); a += patamar
    return out


def escadas_jogo():
    """mesmo formato de ilha_nova.escadas_jogo (tipo 1 = em curva: centro x, z, ângulo do pé, raio do meio)"""
    rm, meia = (RI + RE) / 2, (RE - RI) / 2
    pecas = pecas_caracol()
    lances = [(1, CX, CZ, math.radians(pecas[i][0]), rm, pecas[i][2] - 0.2, 15, 0.2, meia)
              for i in range(0, len(pecas), 16)]
    patamares = [(1, CX, CZ, math.radians(a0), rm, h, math.ceil(math.radians(a1 - a0) * rm / 0.3), 0.0, meia)
                 for a0, a1, h, p in pecas if p]
    return lances, patamares


def trepadeira(m, ang, k):
    """ramo em hélice na coluna, com folhas e florzinhas; some onde a escada passa, para nada atravessar"""
    ant = None
    flor = (0xf7a8cc, 0xfff0f8, 0xc9a6ff)[k % 3]
    for j in range(150):
        h = j * ALT / 150

        u = k + h * 2.1
        c = P(R, ang, Y + h)
        t = math.radians(ang)
        fora = .42 * max(0.0, math.cos(u))
        lado = .42 * math.sin(u)
        p = (c[0] + math.cos(t) * fora - math.sin(t) * lado, c[1], c[2] + math.sin(t) * fora + math.cos(t) * lado)
        passo = (ang - B) % 360
        degrau = Y + ALT * passo / ARCO if passo < ARCO else -99
        livre = not degrau - .7 < p[1] < degrau + 2.2 and math.cos(u) > -.2
        if not livre:
            ant = None; continue
        if ant:
            cil(m, ant, p, .025, .025, 0x4f7a34, 0, 4)
        ant = p
        for q in range(2):
            a = j * 2.4 + q * 3.1
            d = (p[0] + .13 * math.cos(a), p[1] + .09 * math.sin(a * 1.7), p[2] + .13 * math.sin(a))
            m.tri(p, (d[0], d[1] + .06, d[2]), (d[0] + .05, d[1] - .06, d[2] + .03), (FOLHA, 0x74b04e, 0x4f8f3e)[(j + q) % 3], 0)
        if j % 4 == 1:
            m.bola(p[0] + math.cos(t) * .06, p[1], p[2] + math.sin(t) * .06, .07, flor, .25, 7, 4)


def urna(m, col, r, g):
    """vaso de pedra em taça na beira das avenidas (as flores entram em jardim())"""
    x, z = xz(r, g)
    for y0, y1, r0, r1, cor in ((0, .12, .42, .42, P0), (.12, .2, .3, .2, P2), (.2, .55, .13, .11, C1), (.55, .66, .2, .26, OURO),
                                (.66, 1.0, .28, .52, C2), (1.0, 1.08, .57, .57, P2)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, 0 if cor == OURO else PEDRA, 14)
    col(x - .45, x + .45, z - .45, z + .45, Y, Y + 1.1)


URNAS = [(r, E0 + k * 90 + s * math.degrees(2.35 / r)) for k in range(4) for s in (-1, 1) for r in (12.4, 15.2)]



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
    """piso limpo: uma rosa dos ventos em volta da torre, quatro avenidas e a moldura da beirada"""
    y = Y + .012
    for r0, r1, cor in ((7.75, 7.9, OURO), (10.5, 10.62, OURO), (10.62, 10.9, C0), (15.9, 16.0, OURO)):
        anel(m, r0, r1, y, cor, e=PISO, n=96)
    for k in range(8):
        grande = k % 2 == 0
        estrela(m, E0 + k * 45, 7.9, 10.5 if grande else 9.4, 10 if grande else 7, y + .012,
                OURO_C if grande else 0x8ea1a6, OURO if grande else C3)
    for k in range(4):                                            # avenidas: dois filetes e três losangos
        eixo = E0 + k * 90
        fim = borda(eixo) - 1.5                                   # o passeio vai até a moldura da beirada
        for s in (-1.5, 1.5):                                     # mesma largura do vão da cerca
            def q(r, o):
                return P(math.hypot(r, o), eixo + math.degrees(math.atan2(o, r)), y)
            m.quad(q(11.0, s - .06), q(fim, s - .06), q(fim, s + .06), q(11.0, s + .06), OURO, PISO)
        for r, c in ((12.4, .8), (14.6, 1.1), (16.9, .8)):
            losango(m, eixo, r, c, c * .6, y, C3)
            losango(m, eixo, r, c * .5, c * .3, y + .012, OURO_C)
    for i in range(120):
        a, b = i * 3, (i + 1) * 3
        ra, rb = borda(a), borda(b)
        for d0, d1, cor in ((1.5, 1.35, OURO), (1.35, 1.0, C0)):
            m.quad(P(ra - d0, a, y), P(ra - d1, a, y), P(rb - d1, b, y), P(rb - d0, b, y), cor, PISO)


def poste(m, col, r, g, alto=3.0):
    x, z = xz(r, g)
    for y0, y1, r0, r1, cor in ((0, .18, .36, .34, P0), (.18, .55, .24, .17, P2), (.55, alto, .1, .075, P1),
                                (alto, alto + .14, .08, .27, OURO), (alto + .14, alto + .66, .19, .27, LUZ),
                                (alto + .66, alto + 1.05, .36, .0, OURO)):
        cil(m, (x, Y + y0, z), (x, Y + y1, z), r0, r1, cor, .93 if cor == LUZ else (0 if cor == OURO else PEDRA), 8)
    m.bola(x, Y + alto + 1.12, z, .07, OURO_C, 0, 6, 4)
    col(x - .2, x + .2, z - .2, z + .2, Y, Y + 3)


def grade(m, r, a0, a1, y):
    """balaustrada baixa e fina: não atrapalha a vista nem o giro do telescópio"""
    n = max(2, int(math.radians(a1 - a0) * r / .55))
    ant = None
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        topo = P(r, a, y + 1.05)
        cil(m, P(r, a, y), topo, .075, .05, C2, PEDRA, 6)
        m.bola(*P(r, a, y + .45), .11, C1, PEDRA, 7, 4)
        if ant:
            cil(m, ant, topo, .085, .085, OURO_C, 0, 6)
        ant = topo


def torre(m, col, plats):
    for r, a, cor in ((7.6, .16, C0), (7.0, .32, C2)):
        anel(m, 0, r, Y + a, cor, e=PISO, n=64)
        parede(m, r, 0, 360, Y, Y + a, P0, n=64)
        parede(m, r + .01, 0, 360, Y + a - .05, Y + a - .02, OURO, 0, 64)
        chao_redondo(plats, r - .1, Y + a)
    # fuste octogonal com a porta virada para a chegada
    niveis, rf = (0, 5.0, 10.0, ALT), R * C
    for i in range(8):
        f = E0 + i * 45
        a = f + 22.5
        x0, z0 = xz(R, f - 22.5)
        x1, z1 = xz(R, a)
        m.quad((x0, Y, z0), (x1, Y, z1), (x1, Y + ALT, z1), (x0, Y + ALT, z0), P1, PEDRA)
        for j, rr in enumerate((.36, .3, .25)):
            h0, h1 = niveis[j], niveis[j + 1]
            cil(m, P(R, a, Y + h0), P(R, a, Y + h1), rr, rr * .9, P2, PEDRA, 10)
            cil(m, P(R, a, Y + h0), P(R, a, Y + h0 + .4), rr * 1.35, rr * 1.15, P0, PEDRA, 10)
            cil(m, P(R, a, Y + h1 - .45), P(R, a, Y + h1 - .2), rr, rr * 1.4, OURO, 0, 10)
        porta = i == 0
        if not porta:
            nicho(m, f, rf, Y + .9, 1.5, 3.3, i)                  # constelação em relevo num nicho cego
        astro(m, f, rf, Y + 7.45, .72, i % 3)                     # sol, lua ou planeta em ouro
        fases(m, f, rf, Y + 12.1)
        astro(m, f, rf, Y + 13.75, .5, 0)
    porta_torre(m, rf)
    for i in range(8):                                            # trepadeiras floridas subindo pelas colunas
        trepadeira(m, E0 + i * 45 + 22.5, i)
    for h in (4.9, 9.9, 14.2):
        cornija(m, R, Y + h, 8, .28)
    s = R / 2.3
    for dx, dz in ((2.15, .9), (.9, 2.15), (1.65, 1.65)):
        col(CX - dx * s, CX + dx * s, CZ - dz * s, CZ + dz * s, Y, Y + ALT - .5)
    # escada em caracol
    ant = None
    for i, (a0, a1, h, _patamar) in enumerate(pecas_caracol()):
        anel(m, RI, RE, h, C2, a0, a1, PISO, 2)
        anel(m, RI, RE, h - .4, ESC, a0, a1, PEDRA, 2)
        parede(m, RE, a0, a1, h - .4, h, P1, n=2)
        for a in (a0, a1):
            m.quad(P(RI, a, h - .4), P(RE, a, h - .4), P(RE, a, h), P(RI, a, h), P0, PEDRA)
        parede(m, RE + .03, a0, a1, h - .09, h - .02, OURO, 0, 2)
        x, z = xz((RI + RE) / 2, (a0 + a1) / 2)
        plats.append((x - 0.6, x + 0.6, z - 0.6, z + 0.6, round(h, 3)))
        topo = P(RE - .15, a1, h + 1.05)
        cil(m, P(RE - .15, a1, h), topo, .07, .05, C2, PEDRA, 6)
        if ant:
            cil(m, ant, topo, .085, .085, OURO_C, 0, 6)
        ant = topo
        if i % 15 == 7:
            m.bola(topo[0], topo[1] + .2, topo[2], .15, LUZ, .93, 10, 6)
    # mirante a céu aberto, sobre mísulas curvas
    h = Y + ALT
    for i in range(16):
        a = E0 + i * 22.5 + 11.25
        passa = (a - B) % 360 > 195                               # a escada passa por baixo aqui
        pts = ((RE, h - .95), (7.4, h - .8), (RB - .4, h - .45)) if passa else \
              ((R, h - 3.6), (4.5, h - 2.0), (6.5, h - 1.0), (RB - .4, h - .45))
        for (r0, y0), (r1, y1) in zip(pts, pts[1:]):
            cil(m, P(r0, a, y0), P(r1, a, y1), .19, .19, P2, PEDRA, 8)
        m.bola(*P(RB - .4, a, h - .55), .24, OURO, 0, 10, 6)
    fim, vao = B + ARCO, B + VAO0
    for r0, r1, a0, a1 in ((0, RI, 0, 360), (RI, RE, fim, vao + 360), (RE, RB, 0, 360)):
        anel(m, r0, r1, h + .01, C1, a0, a1, PISO, max(8, int((a1 - a0) / 5)))
        anel(m, r0, r1, h - .45, ESC, a0, a1)
    for r0, r1, cor in ((7.0, 7.7, AZUL), (6.9, 7.0, OURO), (7.7, 7.8, OURO)):
        anel(m, r0, r1, h + .022, cor, e=PISO, n=72)
    for k in range(72):                                           # limbo de 360 graus
        g = k % 6 == 0
        losango(m, E0 + k * 5, 7.35, .28 if g else .1, .09 if g else .035, h + .032, OURO_C)
    parede(m, RB, 0, 360, h - .45, h, P1, n=72)
    cornija(m, RB - .2, h - .55, 72, .26)
    grade(m, RB - .2, 0, 360, h)
    grade(m, RE - .15, vao, fim, h)                               # vão da escada: guarda nos três lados,
    grade(m, RI - .05, vao, fim, h)                               # aberto só onde o último degrau chega
    for k in range(int((RE - RI) / .5) + 1):
        x, y, z = P(RI + k * .5, vao, h)
        cil(m, (x, y, z), (x, y + 1.05, z), .07, .05, C2, PEDRA, 6)
    cil(m, P(RI - .05, vao, h + 1.05), P(RE - .15, vao, h + 1.05), .085, .085, OURO_C, 0, 6)
    for k in range(8):
        a = E0 + 22.5 + k * 45
        cil(m, P(RB - .2, a, h), P(RB - .2, a, h + 1.25), .2, .15, P2, PEDRA, 8)
        m.bola(*P(RB - .2, a, h + 1.45), .2, LUZ, .93, 12, 8)
    n = int(2 * RB / .5)
    z = -RB
    while z < RB - 1e-6:
        ini = None
        for k in range(n + 1):
            x = -RB + k * .5
            r = math.hypot(x + .25, z + .25)
            g = (math.degrees(math.atan2(z + .25, x + .25)) - B) % 360
            ok = k < n and r <= RB and not (RI < r < RE and VAO0 <= g < ARCO - 4)
            if ok and ini is None:
                ini = x
            elif not ok and ini is not None:
                plats.append((CX + ini, CX + x, CZ + z, CZ + z + .5, h)); ini = None
        z += .5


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
    col(CX - 1.3, CX + 1.3, CZ - 1.3, CZ + 1.3, h, h + 2.2)


def garfo(m, h, az):
    """garfo, eixo e rodas laterais: giram junto com o azimute (desenhados pelo jogo, ver Telescopio.kt)"""
    g = math.radians(az)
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


def salvar(pasta, Malha):
    """assets/g/telescopio.bin: o garfo (só azimute) e o tubo (azimute e elevação), montados a 0 graus e relativos
    ao centro de giro. Formato: 3 floats (pivô), 2 int32 (vértices de cada parte) e vértices float32 x 10."""
    import os, struct
    import numpy as np
    import pedra_bege
    h = Y + ALT
    pivo = (CX, h + 3.4, CZ)
    a, b = Malha(), Malha()
    garfo(a, h, 0.0)
    tubo_telescopio(b, h, 0.0, 0.0)
    partes = []
    for m in (a, b):
        v = np.array(m.v, '<f4').reshape(-1, 10)
        v[:, :3] -= np.array(pivo, '<f4')
        cor = np.clip(np.round(v[:, 6:10] * 255), 0, 255).astype(np.uint8)
        pedra_bege.aplicar(cor)                    # mesmo tom do resto do mapa
        v[:, 6:10] = cor.astype('<f4') / 255
        partes.append(v)
    with open(os.path.join(pasta, 'telescopio.bin'), 'wb') as f:
        f.write(struct.pack('<3f2i', *pivo, len(partes[0]), len(partes[1])))
        for v in partes:
            f.write(v.tobytes())
    print('telescópio: triângulos', [len(v) // 3 for v in partes])


CANTOS = [E0 + 45 + 90 * k for k in range(4)]


def canteiros_e_bancos(m, col):
    for c in CANTOS:
        a0, a1 = c - 22, c + 22
        anel(m, 11.6, 14.8, Y + .3, 0x79b552, a0, a1, RELVA, 10)
        for k in range(420):                                      # tufos de capim: a grama deixa de ser uma chapa lisa
            r = 11.95 + 2.5 * ((k * .6180339) % 1); a = a0 + 1 + 42 * ((k * .7548777) % 1)
            x, z = xz(r, a); y = Y + .3
            for q in range(3):
                t = k + q * 2.1
                m.tri((x - .03 * math.sin(t), y, z + .03 * math.cos(t)), (x + .03 * math.sin(t), y, z - .03 * math.cos(t)),
                      (x + .08 * math.cos(t), y + .12 + .04 * (k % 3), z + .08 * math.sin(t)), (0x8ecb5e, 0x6aa848, 0xa4d870)[q], 0)
        for r in (11.6, 14.8):
            parede(m, r - .18, a0, a1, Y, Y + .42, P1, n=10); parede(m, r + .18, a0, a1, Y, Y + .42, P1, n=10)
            anel(m, r - .24, r + .24, Y + .42, P2, a0, a1, n=10)
            for d in (-.2, .2):                                   # filetes dourados na mureta
                parede(m, r + d, a0, a1, Y + .2, Y + .25, OURO, 0, 10)
        for a in (a0, a1):
            cil(m, P(11.6, a, Y + .3), P(14.8, a, Y + .3), .2, .2, P2, PEDRA, 8)
            for r in (11.6, 14.8):                                # cada canto ganha um lampião
                cil(m, P(r, a, Y), P(r, a, Y + .65), .3, .25, P0, PEDRA, 10)
                cil(m, P(r, a, Y + .65), P(r, a, Y + .72), .28, .28, OURO, 0, 10)
                cil(m, P(r, a, Y + .72), P(r, a, Y + 1.05), .13, .18, LUZ, .93, 8)
                cil(m, P(r, a, Y + 1.05), P(r, a, Y + 1.26), .26, 0, OURO, 0, 8)
                m.bola(*P(r, a, Y + 1.3), .055, OURO_C, 0, 6, 4)
        for r in (12.2, 13.3, 14.3):
            for d in (-14, -5, 5, 14):
                x, z = xz(r, c + d)
                col(x - .7, x + .7, z - .7, z + .7, Y, Y + .42)



def arvores_praca(m, I, col):
    """a mesma cerejeira fofa da plataforma da casa, uma por canteiro"""
    import pomar
    CASCA = 0x6f4a3e

    def tubo(p, rr, cor, n=10):
        aneis = []
        for i, c in enumerate(p):
            a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
            t = [b[k] - a[k] for k in range(3)]; l = math.hypot(*t); t = [v / l for v in t]
            u = (-t[1], t[0], 0.0); l = math.hypot(*u) or 1; u = [v / l for v in u]
            w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
            aneis.append([tuple(c[k] + rr[i] * (u[k] * math.cos(j * 2 * math.pi / n) + w[k] * math.sin(j * 2 * math.pi / n)) for k in range(3)) for j in range(n)])
        for A, B_ in zip(aneis, aneis[1:]):
            for j in range(n):
                m.quad(A[j], A[(j + 1) % n], B_[(j + 1) % n], B_[j], (CASCA, 0x7d5647, 0x5f4034)[j % 3])

    def bez(a, b, c, d, n=14):
        return [tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t ** 3 * d[k] for k in range(3))
                for t in (i / n for i in range(n + 1))]

    def folha(x, h, z, t, cor, e, tomba=.6):
        a = x * 7 + z * 3; c, s_ = math.cos(a) * t, math.sin(a) * t
        p0, p1 = (x - c, h, z - s_), (x + c, h, z + s_)
        m.tri(p0, (x + s_ * .5, h + .005, z - c * .5), p1, cor, e)
        m.tri(p0, p1, (x - s_ * .5, h + .005, z + c * .5), cor, e)

    antes = pomar.ARVORES
    pomar.ARVORES = tuple((*xz(13.2, c), 1.2, (0, 1, 2, 1)[i]) for i, c in enumerate(CANTOS))
    pomar.arvores(m, I, Y + .31, tubo, bez, None, folha,
                  lambda x, z, r, ytopo=Y + 3: col(x - r, x + r, z - r, z + r, Y, ytopo))
    pomar.ARVORES = antes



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
    fora = type(m)()                  # o que gira não entra no mapa fixo; montado à parte só para o sorteio não mudar
    garfo(fora, h, AZ)
    tubo_telescopio(fora, h, AZ, EL)
    canteiros_e_bancos(m, col)
    arvores_praca(m, I, col)
    for r, g in URNAS:
        urna(m, col, r, g)
    for a in (E0 - 9, E0 + 9, E0 + 90, E0 + 180, E0 + 270):      # o par marca a chegada
        poste(m, col, 18.0, a)
    for a in CANTOS:
        luz(*P(8.0, a, Y + 4.0))
    for a in (E0 + 60, E0 + 240):
        luz(*P(5.0, a, h + 3.0))


def jardim(J):
    """canteiros cheios (três fileiras de touceiras e flores miúdas) e as flores das urnas"""
    antes, J.Y = J.Y, Y + .31
    J.R.seed(1225)
    for i, c in enumerate(CANTOS):
        for f, r in enumerate((12.15, 13.2, 14.25)):
            for k in range(14):
                a = c - 20 + k * 3.08 + f * 1.1
                if f == 1 and abs(a - c) < 4.5:                # pé da árvore
                    continue
                x, z = xz(r + J.R.uniform(-.14, .14), a)
                J.canteiro(x, z, i + f * 3 + k // 3)
    J.Y = Y + 1.08                                                # em cima da boca do vaso, sem passar da borda
    for i, (r, g) in enumerate(URNAS):
        x, z = xz(r, g)
        planta, cor = J.ESPECIES[(1, 3, 4, 7)[i % 4]]
        planta(x, z, cor)
        for k in range(5):
            t = k * math.tau / 5 + i
            J.rasteira(x + .26 * math.cos(t), z + .26 * math.sin(t), i + k)
    J.Y = antes
