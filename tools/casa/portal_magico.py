# -*- coding: utf-8 -*-
"""v38: a Gruta da Nascente. Um arco de blocos da MESMA pedra bege das muralhas (mesmo material e mesmas cores),
rochas, musgo, hera e flores claras; a água brota da gruta, enche uma bacia de rocha e cai em degrau na lagoa.
Sem ouro, asas, torres nem redemoinho. Chamado por ilha_rio.construir()."""
import math
import random

import ilha_rio as IR

PI = math.pi
R = random.Random(3801)

# cores iguais às de muralha.py: o material CASCA pinta com a textura bege das paredes
PEDRAS = (0x676e72, 0x6f767a, 0x5f666a, 0x757b7f, 0x636a6e, 0x6b7175)
CLARAS = (0x868a8e, 0x7b7f84)
MUSGO = (0x6fae45, 0x86c04a, 0x5da046)
HERA = (0x4f9a44, 0x6fb852, 0x3f8a44)
FLORES = (0xffb9d6, 0xffd8ea, 0xfff4f8)

PX, PZ = IR.PORT['x'], IR.PORT['z']
W = 2.8                   # meia largura do vão
Y0, YS = 5.0, 7.0         # soleira e onde o arco nasce
AP = 3.1                  # altura do arco acima de YS
Y1 = 2.35                 # água da bacia do meio
ZF = 1.05                 # frente das pedras do arco


def arco(a, d=0.0):
    """ponto (x, y) do arco, afastado d para fora; a = 0 (direita) .. PI (esquerda)"""
    return ((W + d) * math.cos(a), YS + (AP + d) * math.sin(a))


def pedra(m, frente, z0, z1, c=None, e=None):
    """bloco de pedra: contorno (x, y) relativo ao eixo, extrudado de z0 a z1, com a face da frente chanfrada"""
    c = R.choice(PEDRAS) if c is None else c
    c = IR.mulc(c, R.uniform(.93, 1.08))
    e = IR.CASCA if e is None else e
    cx = sum(p[0] for p in frente) / len(frente)
    cy = sum(p[1] for p in frente) / len(frente)
    zc = z1 - .12
    fora = [(PX + x, y, PZ + zc) for x, y in frente]
    dentro = [(PX + cx + (x - cx) * .84, cy + (y - cy) * .84, PZ + z1) for x, y in frente]
    fundo = [(PX + x, y, PZ + z0) for x, y in frente]
    n = len(frente)
    centro = (PX + cx, cy, PZ + z1 + .03)
    for i in range(n):
        j = (i + 1) % n
        m.tri(centro, dentro[i], dentro[j], c, e)
        m.quad(fora[i], fora[j], dentro[j], dentro[i], IR.mulc(c, 1.06), e)
        m.quad(fundo[i], fundo[j], fora[j], fora[i], IR.mulc(c, .84), e)


def moldura(m):
    # aduelas do arco (duas fiadas, a de fora recuada) e a pedra-chave
    for d0, d1, n, z1 in ((.0, 1.0, 13, ZF), (1.04, 1.75, 17, ZF - .45)):
        for i in range(n):
            a0, a1 = PI * i / n + .008, PI * (i + 1) / n - .008
            extra = R.uniform(-.1, .18)
            am = (a0 + a1) / 2
            pedra(m, [arco(a0, d0), arco(a0, d1 + extra), arco(am, d1 + extra + .06), arco(a1, d1 + extra), arco(a1, d0), arco(am, d0)],
                  -1.4, z1 + R.uniform(-.1, .1))
    pedra(m, [(-.42, YS + AP - .2), (.42, YS + AP - .2), (.62, YS + AP + 1.45), (0, YS + AP + 1.75), (-.62, YS + AP + 1.45)],
          -1.4, ZF + .25, CLARAS[0])
    # pilares de blocos empilhados
    for s in (-1, 1):
        y = Y1 - .6
        k = 0
        while y < YS - .05:
            h = min(R.uniform(.62, .9), YS - y)
            x0, x1 = W, W + 1.05 + (.35 if k % 2 == 0 else 0) + R.uniform(-.1, .15)
            pedra(m, [(s * x0, y + .03), (s * x1, y + .03), (s * x1, y + h - .03), (s * x0, y + h - .03)], -1.4, ZF + R.uniform(-.14, .1))
            y += h
            k += 1
        pedra(m, [(s * (W - .12), YS - .2), (s * (W + 1.6), YS - .2), (s * (W + 1.6), YS + .18), (s * (W - .12), YS + .18)], -1.4, ZF + .22, CLARAS[1])
    pedra(m, [(-W - .5, Y0 - .55), (-.95, Y0 - .5), (-1.0, Y0 - .05), (-W - .5, Y0 + .02)], -1.4, ZF + .35, CLARAS[0])   # soleira, aberta no meio
    pedra(m, [(.95, Y0 - .5), (W + .5, Y0 - .55), (W + .5, Y0 + .02), (1.0, Y0 - .05)], -1.4, ZF + .35, CLARAS[0])


def gruta(m):
    """o interior: túnel curto que escurece para o fundo, num azul-petróleo da cor da lagoa funda"""
    N = 24
    aneis = [(ZF - .15, 0x8a847a, .0), (.35, 0x4f8890, .3), (-.35, 0x2f6c86, .6), (-.62, 0x22506f, .8)]

    def contorno(z, k):
        pts = [(W * k, Y0 - .1)]
        pts += [(W * k * math.cos(PI * i / N), YS + AP * k * math.sin(PI * i / N)) for i in range(N + 1)]
        pts.append((-W * k, Y0 - .1))
        return [(PX + x, y, PZ + z) for x, y in pts]
    ant = None
    for i, (z, c, e) in enumerate(aneis):
        at = contorno(z, 1.02 - .06 * i)
        if ant:
            for j in range(len(at) - 1):
                m.quad(ant[0][j], ant[0][j + 1], at[j + 1], at[j], IR.mulc(c, R.uniform(.92, 1.08)), max(e, .15))
        ant = (at,)
    ult = ant[0] + [ant[0][0]]                                              # fecha também a parte de baixo
    for j in range(len(ult) - 1):
        m.tri((PX, 6.6, PZ - .66), ult[j], ult[j + 1], 0x62c6d2 if j % 2 else 0x5bbccb, .85)


def flancos(m, cristal):
    """rochas que emendam o arco no paredão, com capa de musgo"""
    for s in (-1, 1):
        for x, z, r, y1 in ((4.9, -.3, 1.6, 8.6), (6.6, .1, 1.7, 5.8), (5.2, 1.2, 1.5, 3.9), (7.5, 1.3, 1.3, 2.3),
                            (4.5, 2.5, 1.25, 2.4), (6.1, 2.8, 1.1, 1.2)):
            IR.bloco(m, PX + s * (x + R.uniform(-.15, .15)), PZ + z, r, -3.4, y1 + R.uniform(-.25, .25), R.choice(PEDRAS),
                     capa=R.choice(MUSGO), e=IR.CASCA)
        for x, y, z, r in ((4.4, 8.4, .5, .85), (5.9, 6.0, 1.0, .95), (4.3, 4.2, 1.7, .8), (6.9, 2.6, 2.1, .8), (5.0, 1.7, 3.4, .9),
                           (3.9, .5, 3.9, .75), (7.6, .5, 2.9, .8), (6.4, .4, 3.9, .6)):    # pedras arredondadas quebrando as quinas
            m.bola(PX + s * x, y, PZ + z, r, IR.mulc(R.choice(PEDRAS), R.uniform(.94, 1.08)), IR.CASCA, 8, 5, .75)
        cristal(PX + s * 3.95, Y1 - .1, PZ + 2.55, R.uniform(.65, .8), 0x8ff0ff)
    for x, y, z in ((-3.2, 10.6, .55), (3.5, 10.3, .55), (-1.6, 11.6, .5), (1.9, 11.4, .5), (0, 12.0, .4), (-4.3, 9.1, .5), (4.4, 9.0, .5)):
        for _ in range(7):                                                # tufos de musgo e folhagem por cima do arco
            m.bola(PX + x + R.uniform(-.5, .5), y + R.uniform(-.2, .25), PZ + z + R.uniform(-.2, .4), R.uniform(.22, .4),
                   R.choice(HERA + MUSGO[:1]), IR.FOLHA, 5, 3, .7)
        for _ in range(3):
            m.bola(PX + x + R.uniform(-.55, .55), y + R.uniform(0, .35), PZ + z + R.uniform(.25, .6), R.uniform(.07, .12),
                   R.choice(FLORES), .3, 6, 4)


def hera(m):
    for x, y, n in ((-2.7, 9.6, 9), (-3.9, 9.0, 13), (3.6, 9.3, 7), (4.6, 8.6, 12), (-5.9, 7.4, 8), (6.0, 7.3, 10), (1.5, 10.5, 4)):
        for k in range(n):
            px = PX + x + math.sin(k * .8 + x) * .14
            z = PZ + (ZF + .28 if abs(x) < 4.5 else 1.35)
            m.bola(px, y - k * .33, z, R.uniform(.12, .17), R.choice(HERA), IR.FOLHA, 5, 3, .65)
            if k % 4 == 3:
                m.bola(px + .12, y - k * .33, z + .1, .08, R.choice(FLORES), .3, 6, 4)


def _borda(a, k=1.0):
    return (PX + 3.5 * k * math.cos(a), PZ + .2 + 2.9 * k * math.sin(a))


def bacia(m):
    """degrau de rocha: parede de blocos até a lagoa, fundo de pedra molhada e pedras na beira (aberta na frente)"""
    N = 26
    for i in range(N):
        a0, a1 = PI * i / N, PI * (i + 1) / N
        for y0, y1, k0, k1 in ((-1.4, .5, .94, 1.0), (.5, 1.45, 1.0, 1.05), (1.45, Y1 - .12, 1.05, 1.0)):
            (x0, z0), (x1, z1) = _borda(a0, k0 + R.uniform(-.02, .03)), _borda(a1, k0)
            (x2, z2), (x3, z3) = _borda(a1, k1), _borda(a0, k1)
            m.quad((x0, y0, z0), (x1, y0, z1), (x2, y1, z2), (x3, y1, z3), IR.mulc(R.choice(PEDRAS), R.uniform(.86, 1.08)), IR.CASCA)
        (x0, z0), (x1, z1) = _borda(a0), _borda(a1)
        m.tri((PX, Y1 - .16, PZ + .1), (x0, Y1 - .12, z0), (x1, Y1 - .12, z1), 0x5f8f96, .12)
    for i in range(N + 1):
        a = PI * i / N
        if abs(a - PI / 2) < .62:
            continue
        x, z = _borda(a, 1.0)
        IR.bloco(m, x, z, R.uniform(.36, .55), Y1 - .8, Y1 + R.uniform(.08, .42), R.choice(PEDRAS),
                 capa=R.choice(MUSGO) if R.random() < .4 else None, e=IR.CASCA)
    # parede lisa que sustenta a soleira (escondida atrás da água) e o chão molhado da gruta, reto e sem pontas
    y = Y0 - .25
    for i in range(6):
        x0, x1 = PX - 2.95 + i * 5.9 / 6, PX - 2.95 + (i + 1) * 5.9 / 6
        m.quad((x0, -1.4, PZ + .8), (x1, -1.4, PZ + .8), (x1, y, PZ + .8), (x0, y, PZ + .8), IR.mulc(PEDRAS[i], .9), IR.CASCA)
        m.quad((x0, y, PZ + .8), (x1, y, PZ + .8), (x1, y, PZ - .65), (x0, y, PZ - .65), 0x4f8890, .3)


def margem(m):
    for x, z, r, y1 in ((-3.2, 3.1, .65, .65), (3.3, 3.0, .7, .75), (-6.6, 3.9, .5, .3), (6.8, 3.8, .55, .28), (-2.6, 4.6, .34, .12), (2.9, 4.7, .3, .1)):
        IR.bloco(m, PX + x, PZ + z, r, -2.6, y1, R.choice(PEDRAS), capa=R.choice(MUSGO) if r > .4 else None, e=IR.CASCA)


def construir(G):
    m, cristal, col = G['mundo'], G['cristal'], G['col_ext']
    gruta(m)
    moldura(m)
    flancos(m, cristal)
    bacia(m)
    margem(m)
    hera(m)
    col(PX, PZ + 1.4, 3.9, 1.7, ytopo=4.6)                                # não dá para atravessar a bacia nem as rochas
    for s in (-1, 1):
        col(PX + s * 5.4, PZ + .6, 1.9, 1.3, ytopo=9.0)


# ------------------------------------------------------------------ a água
def agua(A):
    def disco(rx, rz, z0, y, fundo_d):
        N = 24
        for i in range(N):
            a0, a1 = PI * i / N, PI * (i + 1) / N
            for x, z in ((0.0, 0.0), (math.cos(a0), math.sin(a0)), (math.cos(a1), math.sin(a1))):
                px, pz = PX + x * rx, PZ + z0 + z * rz
                A.vert((px, y, pz), 0x808000, .12, (fundo_d * (1.0 - .6 * math.hypot(x, z)), -math.hypot(x, z) * rz, px))

    def cortina(path, batida, ns, nv, espuma=True, fundo=True):
        IR.queda(A, path, [batida], ns=ns, nv=nv, bojo_k=.14)
        if espuma:
            IR.queda(A, path, [batida], ns=max(4, ns * 2 // 3), nv=nv * 3 // 4, extra=.13, tipo=IR.ESPUMA, larg=.9, bojo_k=.14)
        if fundo:
            IR.queda(A, path, [batida], ns=max(3, ns // 2), nv=nv // 2, extra=-.12, larg=.88, bojo_k=.14)
    P = lambda x, y, z, w: (PX + x, y, PZ + z, w)
    # cascata no fundo da gruta e a lâmina que vem até a soleira
    cortina([P(0, 9.3, -.55, .8), P(0, 8.9, -.3, 1.05), P(0, 7.0, -.15, 1.45), P(0, Y0 - .1, .1, 1.9)], (PZ + .1, Y0), 12, 24)
    cortina([P(0, Y0 - .1, -.1, 2.1), P(0, Y0 - .1, .5, 2.0), P(0, Y0 - .1, 1.0, 1.85), P(0, Y0 - .12, 1.45, 1.8)], (PZ + .4, Y0), 14, 8, True, False)
    # 1) da gruta para a bacia
    cortina([P(0, Y0 - .12, 1.45, 1.8), P(0, Y0 - .35, 1.8, 1.95), P(0, 4.0, 2.05, 2.15), P(0, 3.1, 2.2, 2.3), P(0, Y1, 2.3, 2.5)],
            (PZ + 2.3, Y1), 22, 30)
    disco(3.3, 2.75, .2, Y1, 1.7)
    # 2) da bacia para a lagoa: um véu largo
    cortina([P(0, Y1, 2.8, 2.5), P(0, Y1 - .05, 3.15, 2.6), P(0, 1.85, 3.5, 2.75), P(0, .85, 3.75, 2.95), P(0, IR.WL - .04, 3.95, 3.2)],
            (PZ + 3.95, -.1), 30, 28)
    for s in (-1, 1):                                                     # dois fios d'água entre as pedras
        cortina([P(s * 3.0, Y1 - .02, 1.6, .3), P(s * 3.6, Y1 - .12, 2.0, .34), P(s * 3.9, 1.3, 2.45, .42), P(s * 4.1, IR.WL - .04, 3.0, .6)],
                (PZ + 2.9, -.1), 4, 18, True, False)
    for _ in range(130):
        IR.gota(A, PX + R.uniform(-3.0, 3.0), IR.WL, PZ + R.uniform(3.8, 4.7), R.uniform(.02, .055))
    for _ in range(50):
        IR.gota(A, PX + R.uniform(-1.9, 1.9), Y1 + .03, PZ + R.uniform(2.1, 2.7), R.uniform(.02, .04))
    for _ in range(26):
        IR.puff(A, PX + R.uniform(-3.4, 3.4), IR.WL + R.uniform(.05, .7), PZ + R.uniform(3.7, 4.8), R.uniform(.4, .9))
    for _ in range(8):
        IR.puff(A, PX + R.uniform(-1.6, 1.6), Y1 + R.uniform(.05, .3), PZ + R.uniform(2.2, 2.7), R.uniform(.3, .6))
