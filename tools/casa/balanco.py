# -*- coding: utf-8 -*-
"""Galho baixo da cerejeira com o balanço de dois lugares, mais os detalhes da árvore."""
import math, os, random, struct
import numpy as np

BASE_Y = 9.0
PECA, PIVOS = [], []
CX, CZ = 6.0, -11.8                        # centro do balanço
DX, DZ = -.80, -.60                        # sentido do galho (e da largura do banco)
FX, FZ = -.60, .80                         # frente do banco (virado para o caminho)
AREA = [(CX, CZ, 1.6)]                     # sem tufos de grama embaixo
ROSAS = (0xff8fb4, 0xffd0e0, 0xfff6f0, 0xc9a2ff, 0xf58ab5)
CASCAS = (0x6e4a3c, 0x7d5647, 0x5f4034)


def galho_e_balanco(m, I, y, tubo, bez, tufo, pontas, escala, bx, bz, tons):
    r = random.Random(512)

    def P(lat, h, fr=0.0):                  # ponto no referencial do balanço
        return (CX + DX * lat + FX * fr, y + h, CZ + DZ * lat + FZ * fr)

    def flor(p, t, cor):
        x, h, z = p
        for j in range(5):
            a = j * math.tau / 5 + x * 3
            q = lambda b: (x + math.cos(b) * t, h, z + math.sin(b) * t)
            m.tri((x, h + .04, z), q(a + .55), q(a - .55), cor)
        m.bola(x, h + .04, z, t * .32, 0xffd86b, .3, 5, 3)

    # galho grande: sai do tronco, passa por cima do balanço e termina num tufo florido
    galho = bez((bx - .5, y + 5.2, bz - .3), (bx - 2.6, y + 6.9, bz - 1.6), P(-.3, 5.35), P(2.3, 5.7), 22)
    tubo(galho, [.72 - .56 * i / 22 for i in range(23)], CASCAS[0], 10)
    for k, fim in ((8, (-1.2, 7.4, -.9)), (14, (.6, 7.3, 1.3)), (19, (3.3, 7.0, -.5))):     # ramificações
        o, f = galho[k], P(*fim)
        tubo(bez(o, (o[0], o[1] + .9, o[2]), (f[0], f[1] - .7, f[2]), f, 8), [.24 - .024 * j for j in range(9)], CASCAS[1], 6)
        tufo(f[0], f[1] + .4, f[2], r.uniform(.9, 1.15), r.choice(tons))
    fim = galho[-1]
    tufo(fim[0], fim[1] + .35, fim[2], .95, r.choice(tons))

    # gravetos em todos os galhos da copa e brotos nas pontas
    for p in pontas[1:]:
        p = escala(p)
        for _ in range(3):
            a = r.uniform(0, math.tau)
            f = (p[0] + 1.5 * math.cos(a), p[1] + r.uniform(-.9, .5), p[2] + 1.5 * math.sin(a))
            curva = bez(p, (p[0], p[1] + .4, p[2]), (f[0], f[1] + .4, f[2]), f, 5)
            raios = [.13, .11, .09, .07, .05, .025]
            tubo(curva, raios, CASCAS[2], 5)
            for k in (2, 3, 4, 5):                                   # flores pousadas no próprio graveto
                c = curva[k]
                flor((c[0], c[1] + raios[k] * .6, c[2]), r.uniform(.13, .19), r.choice(tons))

    # cogumelos entre as raízes
    for _ in range(22):
        a, d = r.uniform(0, math.tau), r.uniform(2.6, 3.9)
        x, z, h = bx + d * math.cos(a), bz + d * math.sin(a), r.uniform(.12, .3)
        m.torno(x, y, z, [(h * .2, 0), (h * .16, h)], 0xfff1e0, 0, 6)
        m.torno(x, y + h, z, [(h * .6, 0), (h * .4, h * .3), (0, h * .45)], r.choice((0xf58ab5, 0xc9a2ff, 0xff9ab8)), .25, 9)

    pendurar(m, galho)


# ---------------------------------------------------------------- balanço (peça móvel: vai num arquivo próprio e o jogo balança)
def _v(a, b, k=1.0): return tuple(a[i] + b[i] * k for i in range(3))


def _norm(a):
    l = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / l for x in a)


def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class _Peca:
    def __init__(s): s.v = []

    def tri(s, a, b, c, cor):
        n = _norm(_cross(_v(b, a, -1), _v(c, a, -1)))
        for p in (a, b, c):
            s.v.append((*p, *n, (cor >> 16 & 255) / 255, (cor >> 8 & 255) / 255, (cor & 255) / 255, 0.0))

    def quad(s, a, b, c, d, cor): s.tri(a, b, c, cor); s.tri(a, c, d, cor)



def _tubo(m, pts, raio, cor, n=8):
    aneis, u = [], None
    for i, c in enumerate(pts):
        t = _norm(_v(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)], -1))
        if u is None: u = (1.0, 0.0, 0.0) if abs(t[0]) < .9 else (0.0, 0.0, 1.0)
        u = _norm(_v(u, t, -sum(u[k] * t[k] for k in range(3))))     # leva o referencial junto: o tubo não torce
        w = _cross(t, u)
        aneis.append([_v(_v(c, u, raio * math.cos(j * math.tau / n)), w, raio * math.sin(j * math.tau / n)) for j in range(n)])
    for A, B in zip(aneis, aneis[1:]):
        for j in range(n): m.quad(A[j], A[(j + 1) % n], B[(j + 1) % n], B[j], cor)


def _corda(m, a, b):
    """corda de dois cabos torcidos"""
    eixo = _v(b, a, -1); L = math.sqrt(sum(x * x for x in eixo)); t = _norm(eixo)
    u = _norm(_cross(t, (0.0, 0.0, 1.0))); w = _cross(t, u)
    n = max(8, int(L * 22))
    for fase, cor in ((0.0, 0xe9d5a8), (math.pi, 0xc4a873)):
        pts = []
        for i in range(n + 1):
            f = i / n; g = f * L * 15 + fase
            pts.append(_v(_v(_v(a, eixo, f), u, .028 * math.cos(g)), w, .028 * math.sin(g)))
        _tubo(m, pts, .032, cor, 6)


def _bolha(m, c, ex, ey, ez, cor, p=.5, nu=20, nv=10):
    """almofada fofa (superelipsoide) nos eixos ex, ey, ez (já com o meio-tamanho)"""
    f = lambda x, e: math.copysign(abs(x) ** e, x)
    def pt(i, j):
        a, b = i * math.tau / nu, -math.pi / 2 + j * math.pi / nv
        k = (f(math.cos(b), .9) * f(math.cos(a), p), f(math.sin(b), .9), f(math.cos(b), .9) * f(math.sin(a), p))
        return _v(_v(_v(c, ex, k[0]), ey, k[1]), ez, k[2])

    for j in range(nv):
        for i in range(nu): m.quad(pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j), cor)


def pendurar(m, galho):
    """laços fixos em volta do galho (entram no mapa) e a peça que balança (PECA / PIVOS)"""
    topos = []
    for lado in (-1.05, 1.05):
        alvo = (CX + DX * lado, CZ + DZ * lado)
        melhor = None
        for i, (a, b) in enumerate(zip(galho, galho[1:])):
            dx, dz = b[0] - a[0], b[2] - a[2]
            f = max(0.0, min(1.0, ((alvo[0] - a[0]) * dx + (alvo[1] - a[2]) * dz) / (dx * dx + dz * dz)))
            p = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
            d = math.hypot(p[0] - alvo[0], p[2] - alvo[1])
            if melhor is None or d < melhor[0]: melhor = (d, p, _norm(_v(b, a, -1)), .72 - .56 * (i + f) / 22)
        _, c, t, rg = melhor
        u = _norm(_cross(t, (0.0, 1.0, 0.0))); w = _norm(_cross(u, t))
        if w[1] < 0: w = (-w[0], -w[1], -w[2])
        for k in (-.09, 0.0, .09):                                   # três voltas justas em volta do galho
            volta = [_v(_v(_v(c, t, k), u, (rg + .015) * math.cos(a * math.tau / 20)), w, (rg + .015) * math.sin(a * math.tau / 20)) for a in range(21)]
            peca = _Peca(); _tubo(peca, volta, .042, 0xd9c08c, 6)
            for i in range(0, len(peca.v), 3):
                q = peca.v[i:i + 3]
                cor = sum(int(round(q[0][6 + j] * 255)) << (16 - 8 * j) for j in range(3))
                m.tri(q[0][:3], q[1][:3], q[2][:3], cor, 0)
        topos.append(_v(c, w, -(rg + .03)))                          # a corda nasce embaixo do laço

    meio = tuple((topos[0][i] + topos[1][i]) / 2 for i in range(3))
    lat = _norm((topos[1][0] - topos[0][0], 0.0, topos[1][2] - topos[0][2]))
    fr = (lat[2], 0.0, -lat[0])
    if fr[0] * FX + fr[2] * FZ < 0: fr = (-fr[0], 0.0, -fr[2])

    meia = math.hypot(topos[1][0] - topos[0][0], topos[1][2] - topos[0][2]) / 2
    Y = BASE_Y + .72

    def P(l, h, f=0.0):
        return (meio[0] + lat[0] * l + fr[0] * f, Y + h, meio[2] + lat[2] * l + fr[2] * f)

    s = _Peca()
    def barra(a, b, rr, cor, n=10):
        _tubo(s, [a, b], rr, cor, n)
        for p in (a, b): _bolha(s, p, (rr, 0, 0), (0, rr, 0), (0, 0, rr), cor, 1.0, 8, 6)
    def tabua(c, ml, mh, mf, cor):
        _bolha(s, c, tuple(x * ml for x in lat), (0, mh, 0), tuple(x * mf for x in fr), cor, .12, 24, 6)

    W = meia + .12
    for i, f in enumerate((-.34, -.115, .11, .335)):                 # assento em tábuas arredondadas
        tabua(P(0, 0, f), W, .06, .102, (0xb67c4e, 0xa96f45)[i % 2])
    barra(P(-W, -.09, .38), P(W, -.09, .38), .055, 0x6e4530)
    barra(P(-W, -.09, -.38), P(W, -.09, -.38), .055, 0x6e4530)
    # encosto: montantes, travessa arqueada e ripas
    alto = lambda l: .9 + .22 * math.cos(l / W * math.pi / 2)
    for l in (-W + .06, W - .06):
        barra(P(l, 0, -.4), P(l, alto(l) + .02, -.55), .06, 0x6e4530)
    _tubo(s, [P(l, alto(l), -.55) for l in (-W + .06 + i * (2 * W - .12) / 24 for i in range(25))], .065, 0x7d5036, 10)
    barra(P(-W + .06, .28, -.44), P(W - .06, .28, -.44), .045, 0x7d5036)
    for i in range(11):
        l = -W + .26 + i * (2 * W - .52) / 10
        barra(P(l, .28, -.44), P(l, alto(l), -.55), .03, 0xc9925f, 8)
    # braços curvos
    for l in (-W + .02, W - .02):
        _tubo(s, [P(l, .42 + .05 * math.sin(math.pi * k / 10), -.48 + .84 * k / 10) for k in range(11)], .055, 0x7d5036, 10)
        _bolha(s, P(l, .42, .36), (.085, 0, 0), (0, .085, 0), (0, 0, .085), 0x7d5036, 1.0, 12, 8)
        for f in (.28, -.08):

            barra(P(l, .02, f), P(l, .44, f), .032, 0xc9925f, 8)
    # colchonete e duas almofadas inclinadas no encosto, com viés e botão
    tabua(P(0, .12, -.01), W - .2, .075, .36, 0xf6ead8)
    _tubo(s, [P(l, .12, .345) for l in (-W + .24, W - .24)], .018, 0xd9628f, 6)
    ex = tuple(x * .36 for x in lat)
    cima = _norm(_v((0, 1.0, 0), fr, -.28)); frente = _norm(_cross(lat, cima))
    if frente[0] * fr[0] + frente[2] * fr[2] < 0: frente = tuple(-x for x in frente)
    for l, cor, vies in ((-.48, 0xf597bd, 0xfff0f6), (.48, 0xb795ee, 0xf1e6ff)):
        c = P(l, .48, -.27)
        ey = tuple(x * .3 for x in cima); ez = tuple(x * .13 for x in frente)
        _bolha(s, c, ex, ez, ey, cor, .45, 24, 10)
        sg = lambda x: math.copysign(abs(x) ** .45, x)
        _tubo(s, [_v(_v(c, ex, sg(math.cos(a * math.tau / 40))), ey, sg(math.sin(a * math.tau / 40))) for a in range(41)], .022, vies, 6)
        _bolha(s, _v(c, frente, .135), (.045, 0, 0), (0, .045, 0), (0, 0, .045), 0xffd86b, 1.0, 10, 6)
    # cordas: uma do galho até o nó; do nó abrem em V para a frente e para trás do assento
    for topo, l in zip(topos, (-meia, meia)):
        l *= 1.09
        no = (topo[0], Y + 1.75, topo[2])
        _corda(s, topo, no)
        _bolha(s, no, (.085, 0, 0), (0, .1, 0), (0, 0, .085), 0xc4a873, 1.0, 12, 8)
        for f in (-.38, .38):
            _corda(s, no, P(l, -.07, f))
            _bolha(s, P(l, -.14, f), (.065, 0, 0), (0, .065, 0), (0, 0, .065), 0xc4a873, 1.0, 10, 8)
    PECA[:] = s.v
    PIVOS[:] = [*topos[0], *topos[1]]


def salvar(pasta):
    """balanco.bin: 6 floats (os dois pontos de onde as cordas saem), int32 nvert, vértices float32x10"""
    with open(os.path.join(pasta, 'balanco.bin'), 'wb') as f:
        f.write(struct.pack('<6fi', *PIVOS, len(PECA)))
        f.write(np.array(PECA, '<f4').tobytes())

    print('balanço: triângulos', len(PECA) // 3)
