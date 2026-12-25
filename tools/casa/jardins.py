# -*- coding: utf-8 -*-
"""Bosque encantado nas duas áreas do jardim, um de cada lado do caminho da escada (só no mapa MINHA CASA).
Arvorezinhas com raízes, trepadeiras e lanternas, trilha de pedras, pedras com musgo, samambaias, troncos caídos,
cogumelos, cristais, coelhos, corujas e vagalumes. Saída: assets/g/jardins.bin (caixas de colisão + triângulos).
Regra da casa: nada flutua (só os vagalumes e as borboletas, que voam)."""
import math, os, random, struct
import numpy as np

PI = math.pi
TAU = 2 * PI
Y = 9.0                                   # terraço (mesmo BASE do gen_casa)
VENTO = 18 / 255                          # código de material que o shader balança de leve
PEDRA = 28 / 255                          # pedra com textura
GRAMA = .02                               # gramado manchado (musgo)
VAGA = .91                                # vagalume: o shader faz voar
LUZ = .95
AREA = [(-14.8, -17.9, 3.65)]             # praça da fonte: sem o capim e as florzinhas soltas do quintal

V, COL = [], []
MAT = [VENTO]
R = random.Random(2212)


FOLHA = (0x3f8a46, 0x4f9e48, 0x5cab4c, 0x35803f)
VERDE_E = (0x2b6b3a, 0x357a40, 0x3f8a46)
BRANCO, ROSA, PINK, LILAS, ROXO, AMARELO = 0xfffaf2, 0xffb0cc, 0xf58ab0, 0xc4a6f5, 0x9d7ade, 0xffd86b
PEDRAS = (0x8a9196, 0x969ca1, 0x7f868c)
CASCA = (0x6b4634, 0x7a5240, 0x5c3b2c)
CIANO = 0x8fe8ff
GUIA = PEDRAS

# contorno das duas áreas (x, z): entre a casa / caminho leste, o caminho da escada e o parapeito
OESTE = [(-22.2, 5.8), (-5.5, 5.8), (-5.65, 8.0), (-5.85, 11.0), (-6.15, 14.7), (-9.3, 14.65), (-13.3, 14.15),
         (-17.3, 13.3), (-20.4, 12.05), (-22.2, 10.8)]
LESTE = [(-1.25, 8.55), (3.6, 8.55), (5.6, 8.35), (8.2, 7.55), (10.9, 6.85), (13.6, 6.15), (15.9, 6.35), (16.6, 7.2),
         (16.6, 12.75), (15.7, 13.35), (13.5, 14.15), (10.3, 14.95), (7.1, 15.25), (4.1, 14.95), (0.9, 14.55), (-1.55, 14.2)]


def mul(c, f):
    return sum(min(255, int((c >> s & 255) * f)) << s for s in (16, 8, 0))


def tri(a, b, c, cor, e=None):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    l = math.sqrt(nx * nx + ny * ny + nz * nz)
    if l < 1e-10: return
    e = MAT[0] if e is None else e
    if e == VENTO and ny < 0: l = -l      # pétala e folha finas: normal para cima para não ficarem pretas
    n = (nx / l, ny / l, nz / l)
    rgb = ((cor >> 16 & 255) / 255, (cor >> 8 & 255) / 255, (cor & 255) / 255, e)
    for p in (a, b, c):
        V.append((*p, *n, *rgb))


def quad(a, b, c, d, cor, e=None):
    tri(a, b, c, cor, e); tri(a, c, d, cor, e)


def rumo(p, ang, r, h=0.0):
    return (p[0] + r * math.cos(ang), p[1] + h, p[2] + r * math.sin(ang))


def folha(p, ang, comp, larg, sobe, cor):
    meio = rumo(p, ang, comp * .5, comp * sobe * .7)
    ponta = rumo(p, ang, comp, comp * sobe)
    tri(p, rumo(meio, ang + PI / 2, larg), ponta, cor)
    tri(p, ponta, rumo(meio, ang - PI / 2, larg), mul(cor, .85))


def talo(a, b, cor=0x4f8f3e, e=.012):
    tri((a[0] - e, a[1], a[2]), (a[0] + e, a[1], a[2]), b, cor)
    tri((a[0], a[1], a[2] - e), (a[0], a[1], a[2] + e), b, mul(cor, .85))


def roda(c, n, comp, larg, sobe, cor, fase=0.0):
    """coroa de pétalas pontudas saindo de c"""
    for j in range(n):
        a = fase + j * TAU / n
        m = rumo(c, a, comp * .62, sobe * .6)
        t = rumo(c, a, comp, sobe)
        k = mul(cor, 1.0 if j % 2 else .91)
        tri(c, rumo(m, a + PI / 2, larg), t, k)
        tri(c, t, rumo(m, a - PI / 2, larg), k)


def miolo(c, r, cor, n=5):
    topo = (c[0], c[1] + r * .9, c[2])
    for j in range(n):
        tri(rumo(c, j * TAU / n, r), rumo(c, (j + 1) * TAU / n, r), topo, cor)


def folhagem(x, z, n, comp, larg, sobe, h=0.0):
    f0 = R.uniform(0, TAU)
    cor = R.choice(FOLHA)
    for i in range(n):
        folha((x, Y + h, z), f0 + i * TAU / n + R.uniform(-.3, .3), comp * R.uniform(.8, 1.15), larg,
              sobe * R.uniform(.7, 1.3), mul(cor, R.uniform(.9, 1.12)))


def ponta_de_talo(x, z, h, raio):
    a, d = R.uniform(0, TAU), R.uniform(0, raio)
    base = (x + d * .35 * math.cos(a), Y, z + d * .35 * math.sin(a))
    t = (x + d * math.cos(a), Y + h * R.uniform(.8, 1.15), z + d * math.sin(a))
    talo(base, t)
    return t


def samambaia(x, z, cor):
    f0 = R.uniform(0, TAU)
    for i in range(8):
        a = f0 + i * TAU / 8
        ant = (x, Y + .03, z)
        for k in range(1, 6):
            f = k / 5
            p = rumo((x, Y, z), a, .42 * f, .04 + .3 * math.sin(f * 2.4))
            talo(ant, p, 0x3b7a36, .007)
            for s in (-1, 1):
                folha(p, a + s * 1.15, .13 * (1.1 - f * .6), .03, .12, mul(cor, .9 + .2 * f))
            ant = p


def solido(f):
    """objetos não balançam ao vento"""
    def g(*a, **k):
        antes = MAT[0]; MAT[0] = 0.0
        try: return f(*a, **k)
        finally: MAT[0] = antes
    return g


def col(x, z, r, alto):
    COL.append((x - r, x + r, z - r, z + r, Y + alto))


def torno(x, y, z, perfil, cor, seg=10, e=None):
    p = lambda r, h, i: (x + r * math.cos(i * TAU / seg), y + h, z - r * math.sin(i * TAU / seg))
    for (r0, h0), (r1, h1) in zip(perfil, perfil[1:]):
        for i in range(seg):
            quad(p(r0, h0, i), p(r0, h0, i + 1), p(r1, h1, i + 1), p(r1, h1, i), cor, e)


def elip(c, rx, ry, rz, cor, yaw=0.0, seg=9, stk=6, e=None):
    """elipsoide; rx é o comprimento na direção yaw"""
    cs, sn = math.cos(yaw), math.sin(yaw)
    def p(i, j):
        v = (j / stk - .5) * PI
        u = i * TAU / seg
        a, b = rx * math.cos(v) * math.cos(u), rz * math.cos(v) * math.sin(u)
        return (c[0] + a * cs - b * sn, c[1] + ry * math.sin(v), c[2] + a * sn + b * cs)
    for j in range(stk):
        for i in range(seg):
            quad(p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1), cor, e)


def vara(a, b, r, cor, seg=5, e=None):
    d = [b[k] - a[k] for k in range(3)]
    l = math.sqrt(sum(x * x for x in d)) or 1
    d = [x / l for x in d]
    u = (1.0, 0.0, 0.0) if abs(d[0]) < .9 else (0.0, 0.0, 1.0)
    k = sum(u[i] * d[i] for i in range(3))
    u = [u[i] - d[i] * k for i in range(3)]
    l = math.sqrt(sum(x * x for x in u)); u = [x / l for x in u]
    w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    p = lambda c, i: tuple(c[n] + r * (u[n] * math.cos(i * TAU / seg) + w[n] * math.sin(i * TAU / seg)) for n in range(3))
    for i in range(seg):
        quad(p(a, i), p(a, i + 1), p(b, i + 1), p(b, i), cor, e)


def bloco(x, y, z, comp, alt, larg, cor, ang=0.0, e=None):
    """caixa apoiada em y; comp na direção ang"""
    c, s = math.cos(ang), math.sin(ang)
    p = lambda i, j, k: (x + i * comp / 2 * c - k * larg / 2 * s, y + j * alt, z + i * comp / 2 * s + k * larg / 2 * c)
    for f in (((-1, 0, 1), (1, 0, 1), (1, 1, 1), (-1, 1, 1)), ((1, 0, -1), (-1, 0, -1), (-1, 1, -1), (1, 1, -1)),
              ((1, 0, 1), (1, 0, -1), (1, 1, -1), (1, 1, 1)), ((-1, 0, -1), (-1, 0, 1), (-1, 1, 1), (-1, 1, -1)),
              ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1))):
        quad(*[p(*q) for q in f], cor, e)


@solido
def passo(x, z, r=.3):
    """pedra de passo chata"""
    a0 = R.uniform(0, TAU)
    pts = [(x + r * R.uniform(.82, 1.12) * math.cos(a0 + i * TAU / 7), z + r * R.uniform(.82, 1.12) * math.sin(a0 + i * TAU / 7)) for i in range(7)]
    cor = R.choice(GUIA)
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        quad((ax, Y, az), (bx, Y, bz), (bx, Y + .045, bz), (ax, Y + .045, az), mul(cor, .8), PEDRA)
        tri((x, Y + .045, z), (ax, Y + .045, az), (bx, Y + .045, bz), mul(cor, 1.08), PEDRA)


@solido
def cogumelos(x, z, n=3):
    for i in range(n):
        px, pz, h = x + .2 * math.cos(i * 2.4) * (i > 0), z + .2 * math.sin(i * 2.4) * (i > 0), .2 - .045 * i
        torno(px, Y, pz, [(h * .24, 0), (h * .17, h)], 0xfff1e0, 8)
        torno(px, Y + h * .9, pz, [(0, .02), (h * .68, 0), (h * .55, h * .3), (h * .28, h * .5), (0, h * .55)], 0xee6a80, 11)
        for k in range(5):
            a = k * TAU / 5 + i
            elip((px + h * .46 * math.cos(a), Y + h * 1.3, pz + h * .46 * math.sin(a)), h * .09, h * .06, h * .09, 0xfff8f0, 0, 6, 4)


def tufo(x, z):
    """moitinha solta no gramado"""
    folhagem(x, z, 9, .2, .045, .9)
    for _ in range(3):
        t = ponta_de_talo(x, z, .2, .13)
        roda(t, 6, .05, .024, .008, BRANCO, R.random())
        miolo(t, .016, AMARELO, 4)


@solido
def coelho(x, z, a, cor=0xfdf6ee):
    """coelhinho sentado olhando na direção a"""
    q = lambda f, l, h: (x + f * math.cos(a) - l * math.sin(a), Y + h, z + f * math.sin(a) + l * math.cos(a))
    elip(q(-.03, 0, .17), .2, .17, .15, cor, a)
    elip(q(.1, 0, .2), .11, .15, .11, cor, a)
    elip(q(.17, 0, .38), .125, .115, .11, cor, a)
    elip(q(-.23, 0, .14), .07, .07, .07, 0xffffff, a, 7, 4)
    for s in (-1, 1):
        elip(q(.13, s * .055, .57), .03, .14, .042, cor, a, 7, 5)
        elip(q(.152, s * .055, .575), .014, .105, .022, 0xffb0c4, a, 6, 4)
        elip(q(.27, s * .058, .41), .017, .022, .017, 0x2b2024, a, 6, 4)
        elip(q(.255, s * .085, .355), .016, .016, .025, 0xffb0c4, a, 6, 4)
        elip(q(.19, s * .075, .035), .085, .035, .042, cor, a, 7, 4)
        elip(q(-.02, s * .13, .09), .13, .085, .05, cor, a, 7, 4)
    elip(q(.292, 0, .37), .016, .013, .022, 0xe86a8a, a, 6, 4)


def borboleta(p, cor, a):
    """pousada: o corpo encosta na flor"""
    talo(rumo(p, a + PI, .05, .012), rumo(p, a, .06, .012), 0x3a2b30, .012)
    for l in (-1, 1):
        o = a + l * PI / 2
        quad(rumo(p, a, .01, .015), rumo(rumo(p, a, .1), o, .07, .09), rumo(rumo(p, a, .04), o, .13, .11), rumo(p, o, .04, .05), cor)
        quad(rumo(p, a, -.01, .015), rumo(p, o, .06, .07), rumo(rumo(p, a, -.09), o, .08, .065), rumo(p, a, -.06, .02), mul(cor, .82))


# ------------------------------------------------------------------ árvores
def casca_de_folhas(c, rx, ry, n, comp, cor, baixo=-1.0):
    """folhas deitadas sobre a superfície de uma bola (como telhas): cobrem o miolo e dão volume"""
    for i in range(n):
        v = 1 - (1 - baixo) * (i + .5) / n
        h = math.sqrt(max(0, 1 - v * v))
        a = i * 2.39996
        k = R.uniform(.8, 1.05)
        nr = (h * math.cos(a), v, h * math.sin(a))
        p = (c[0] + rx * k * nr[0], c[1] + ry * k * nr[1], c[2] + rx * k * nr[2])
        t1 = (-math.sin(a), 0.0, math.cos(a))
        t2 = (-v * math.cos(a), h, -v * math.sin(a))
        g = R.uniform(0, TAU)
        d = tuple(t1[j] * math.cos(g) + t2[j] * math.sin(g) for j in range(3))
        e = tuple(-t1[j] * math.sin(g) + t2[j] * math.cos(g) for j in range(3))
        l = comp * R.uniform(.8, 1.15)
        rabo = tuple(p[j] - d[j] * l * .5 for j in range(3))
        ponta = tuple(p[j] + d[j] * l * .5 + nr[j] * l * .28 for j in range(3))
        e1 = tuple(p[j] + e[j] * l * .32 for j in range(3))
        e2 = tuple(p[j] - e[j] * l * .32 for j in range(3))
        k2 = mul(cor, R.uniform(.88, 1.14) * (.98 + .2 * v))
        tri(rabo, e1, ponta, k2)
        tri(rabo, ponta, e2, mul(k2, .86))


def cacho(c, r, cor, flor=None):
    """um tufo da copa: miolo escondido sob duas camadas de folhas"""
    MAT[0] = VENTO
    elip(c, r * .56, r * .42, r * .56, mul(cor, .74), 0, 8, 5)
    casca_de_folhas(c, r * .74, r * .54, int(90 * r * r) + 24, .25, mul(cor, .82))
    casca_de_folhas(c, r * .98, r * .72, int(250 * r * r) + 50, .23, cor)
    if flor:
        n = int(34 * r * r) + 8
        for i in range(n):
            v = 1 - 1.6 * (i + .5) / n
            h = math.sqrt(1 - v * v)
            a = i * 2.39996 + 1
            q = (c[0] + r * 1.02 * h * math.cos(a), c[1] + r * .76 * v, c[2] + r * 1.02 * h * math.sin(a))
            roda(q, 5, .085, .05, .012, flor, a)
            miolo(q, .02, AMARELO, 3)


def galho(pts, r0, r1, seg=7):
    MAT[0] = 0.0
    n = len(pts) - 1
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        vara(a, b, r0 + (r1 - r0) * i / n, CASCA[i % 2], seg)
    MAT[0] = VENTO


def lampiao(p, comp):
    """lampião de vidro pendurado num cordão preso no galho"""
    x, y, z = p
    MAT[0] = 0.0
    vara(p, (x, y - comp, z), .009, 0x4a3526, 4)
    y -= comp
    torno(x, y - .03, z, [(0, .03), (.1, 0), (.03, -.02)], 0x6d5230, 8)
    torno(x, y - .23, z, [(.03, 0), (.095, .05), (.095, .15), (.06, .19)], 0xffdf8a, 8, LUZ)
    torno(x, y - .25, z, [(0, 0), (.055, .005), (.03, .025)], 0x6d5230, 8)
    for i in range(4):
        a = i * TAU / 4
        vara((x + .092 * math.cos(a), y - .19, z + .092 * math.sin(a)), (x + .085 * math.cos(a), y - .05, z + .085 * math.sin(a)), .008, 0x6d5230, 3)
    MAT[0] = VENTO



def arvore(x, z, h, r, cor, flor=None, chorona=None, luzes=2):
    """tronco torto com raízes e trepadeira, galhos e copa em vários tufos"""
    f = R.uniform(0, TAU)
    tronco = [(x, Y, z), (x + .1 * math.cos(f), Y + h * .25, z + .1 * math.sin(f)), (x + .04 * math.cos(f + 2), Y + h * .5, z + .04 * math.sin(f + 2)),
              (x - .09 * math.cos(f), Y + h * .75, z - .09 * math.sin(f)), (x, Y + h, z)]
    rt = .13 + r * .07
    galho(tronco, rt, rt * .55, 9)
    for i in range(6):                                   # raízes agarrando o chão
        a = f + i * TAU / 6 + R.uniform(-.3, .3)
        c = R.uniform(.45, .75)
        if any(px == x and pz == z and abs(math.remainder(a - d, TAU)) < .8 for px, pz, _, d in PORTAS + PORTAS_VOLTA):
            continue                                     # raiz não passa na frente da portinha
        galho([rumo((x, Y + .28, z), a, rt * .5), rumo((x, Y + .07, z), a, rt + c * .4), rumo((x, Y + .005, z), a + .25, rt + c)], rt * .42, .025, 6)
    topo = tronco[-1]
    copas = [((x, Y + h + r * .55, z), r * .82)]
    for i in range(5):
        a = f + i * TAU / 5
        d = r * R.uniform(.8, 1.0)
        c = (x + d * math.cos(a), Y + h + r * R.uniform(0, .35), z + d * math.sin(a))
        base = tronco[3]
        meio = ((base[0] + c[0]) / 2, (base[1] + c[1]) / 2 + .15, (base[2] + c[2]) / 2)
        galho([base, meio, c], rt * .5, .035, 6)
        copas.append((c, r * R.uniform(.55, .66)))
    galho([topo, copas[0][0]], rt * .5, .04, 6)
    for i, (c, rr) in enumerate(copas):
        cacho(c, rr, mul(cor, .93 + .05 * (i % 3)), flor)
    pts = [(x + (rt + .02) * math.cos(f + i * .5), Y + .05 + i * h * .7 / 24, z + (rt + .02) * math.sin(f + i * .5)) for i in range(25)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):       # trepadeira no tronco
        talo(a, b, 0x3b7a36, .014)
        folha(b, f + (i + 1) * .5 + R.uniform(-.8, .8), .13, .05, R.uniform(0, .5), R.choice(FOLHA))
        if i % 6 == 2: roda(rumo(b, f + (i + 1) * .5, .035), 5, .055, .033, .01, BRANCO, i)
    if chorona:                                          # cachos pendurados, tipo glicínia
        for c, rr in copas[1:]:
            for k in range(11):

                a = k * 2.39996
                d = rr * math.sqrt(R.uniform(.25, 1))
                px, pz = c[0] + d * math.cos(a), c[2] + d * math.sin(a)
                py = c[1] - rr * .42
                comp = R.uniform(.3, .75)
                talo((px, py + .12, pz), (px, py - comp, pz), 0x3f7a3a, .006)
                m = int(comp / .065)
                for j in range(m):
                    s = 1 - j / (m + 1)
                    roda((px, py - j * .065, pz), 4, .075 * s + .022, .035 * s + .01, -.04, mul(chorona, .9 + .25 * j / m), k + j)
    for i in range(luzes):
        c, rr = copas[1 + (i * 2) % 5]
        lampiao(c, rr * .7 + R.uniform(.25, .5) + (.4 if chorona else 0))      # o cordão nasce na ponta do galho
    musgo(x, z, rt + .75)
    MAT[0] = VENTO
    col(x, z, rt + .08, h)


# ------------------------------------------------------------------ chão
def musgo(x, z, r, cor=None):
    """mancha irregular de musgo rente ao chão"""
    cor = cor or R.choice((0x3f7d3a, 0x477f36, 0x3a7440))
    f, f2 = R.uniform(0, TAU), R.uniform(0, TAU)
    n = 16
    y = Y + .006 + R.uniform(0, .008)
    pts = []
    for i in range(n):
        a = i * TAU / n
        k = r * (1 + .22 * math.sin(3 * a + f) + .14 * math.sin(5 * a + f2))
        pts.append((x + k * math.cos(a), y, z + k * math.sin(a)))
    for p, q in zip(pts, pts[1:] + pts[:1]):
        tri((x, y + .004, z), q, p, cor, GRAMA)



def trevos(x, z):
    MAT[0] = VENTO
    for _ in range(9):
        p = (x + R.uniform(-.22, .22), Y + R.uniform(.035, .09), z + R.uniform(-.22, .22))
        talo((p[0], Y, p[2]), p, 0x4f8f3e, .005)
        roda(p, 3, .06, .045, .004, R.choice((0x4f9e48, 0x62b354, 0x75c25e)), R.random() * 3)


def florzinhas(x, z, cor):
    folhagem(x, z, 6, .17, .048, .45)
    for _ in range(6):
        t = ponta_de_talo(x, z, .15, .2)
        roda(t, 5, .052, .03, .01, cor, R.random())
        miolo(t, .015, AMARELO, 3)


def campainhas(x, z, cor):
    """hastes arqueadas com sininhos pendurados"""
    folhagem(x, z, 8, .28, .06, .65)
    for i in range(4):
        a = R.uniform(0, TAU)
        p0 = (x, Y, z)
        p1 = rumo(p0, a, .06, .34)
        p2 = rumo(p0, a, .18, .46)
        p3 = rumo(p0, a, .3, .38)
        talo(p0, p1); talo(p1, p2); talo(p2, p3)
        for p in (p2, p3, ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2)):
            for j in range(5):
                q = j * TAU / 5
                tri((p[0], p[1] - .005, p[2]), rumo(p, q, .045, -.085), rumo(p, q + TAU / 5, .045, -.085), mul(cor, .92 + .1 * (j % 2)))



def folhas_largas(x, z):
    """tufo de folhas grandes (hosta), com nervura clara"""
    cor = R.choice(VERDE_E)
    folhagem(x, z, 7, .42, .13, .42, .02)
    f = R.uniform(0, TAU)
    for i in range(6):
        folha((x, Y + .08, z), f + i * TAU / 6, .3, .1, .85, mul(cor, 1.2))
        talo((x, Y + .1, z), rumo((x, Y + .1, z), f + i * TAU / 6, .2, .18), 0xa9d58a, .006)


def arbusto(x, z, r, flor):
    MAT[0] = VENTO
    cor = R.choice(VERDE_E)
    c = (x, Y + r * .55, z)
    elip(c, r * .52, r * .44, r * .52, mul(cor, .85), 0, 7, 4)
    casca_de_folhas(c, r * .82, r * .66, int(r * r * 620), .15, mul(cor, 1.12), -.8)
    n = int(r * 30)
    for i in range(n):
        v = 1 - 1.2 * (i + .5) / n
        h = math.sqrt(max(0, 1 - v * v))
        a = i * 2.39996
        roda((x + r * .93 * h * math.cos(a), Y + r * .57 + r * .76 * v, z + r * .93 * h * math.sin(a)), 5, .062, .038, .012, flor, a)


def capim_alto(x, z):
    for i in range(16):
        a = i * 2.39996
        base = rumo((x, Y, z), a, R.uniform(0, .08))
        meio = rumo(base, a, R.uniform(.05, .13), R.uniform(.22, .4))

        k = R.choice((0x6fae47, 0x86bf55, 0x4f9440))
        quad(rumo(base, a + PI / 2, .02), rumo(base, a - PI / 2, .02), rumo(meio, a - PI / 2, .013), rumo(meio, a + PI / 2, .013), k)
        tri(rumo(meio, a + PI / 2, .013), rumo(meio, a - PI / 2, .013), rumo(meio, a, R.uniform(.1, .2), R.uniform(-.06, .1)), mul(k, 1.15))


def rocha(x, z, r, solida=True):
    """pedra arredondada com capa de musgo"""
    MAT[0] = 0.0
    a = R.uniform(0, TAU)
    cor = R.choice(PEDRAS)
    elip((x, Y + r * .28, z), r, r * .72, r * .78, cor, a, 9, 6, PEDRA)
    elip((x - r * .1, Y + r * .74, z), r * .68, r * .3, r * .52, R.choice((0x5c8f45, 0x6a9c4a)), a, 9, 5, GRAMA)
    MAT[0] = VENTO
    for _ in range(int(r * 22)):
        q = R.uniform(0, TAU)
        folha((x + r * .5 * math.cos(q), Y + r * .86, z + r * .4 * math.sin(q)), q, .09, .035, -.35, R.choice(FOLHA))
    if solida and r > .25: col(x, z, r * .75, r)


@solido
def cristais(x, z, s=1.0):
    musgo(x, z, .38 * s)
    for i, (d, h) in enumerate(((0, .58), (.17, .38), (.19, .27), (.15, .2), (.24, .15))):
        a = i * 1.7 + x
        px, pz = x + d * s * math.cos(a), z + d * s * math.sin(a)
        tx, tz = px + d * s * .45 * math.cos(a), pz + d * s * .45 * math.sin(a)
        w = (.075 - .009 * i) * s
        cor = (CIANO, 0xb9f3ff, 0x76cfff, 0xc6b8ff, CIANO)[i]
        for j in range(6):
            q, q2 = j * TAU / 6, (j + 1) * TAU / 6
            b0, b1 = (px + w * math.cos(q), Y, pz + w * math.sin(q)), (px + w * math.cos(q2), Y, pz + w * math.sin(q2))
            m0, m1 = (tx + w * math.cos(q), Y + h * s * .75, tz + w * math.sin(q)), (tx + w * math.cos(q2), Y + h * s * .75, tz + w * math.sin(q2))

            quad(b0, b1, m1, m0, mul(cor, .85 + .15 * (j % 2)), .7)
            tri(m0, m1, (tx + (tx - px) * .25, Y + h * s, tz + (tz - pz) * .25), mul(cor, .92 + .08 * (j % 2)), .8)


@solido
def brilhantes(x, z):
    """cogumelos que brilham"""
    for i in range(6):
        a = i * 2.39996
        d = .06 + .045 * i
        h = .24 - .026 * i
        px, pz = x + d * math.cos(a), z + d * math.sin(a)
        torno(px, Y, pz, [(.018, 0), (.012, h)], 0xe9e2ff, 6, .5)
        torno(px, Y + h - .01, pz, [(0, .012), (.085 - .007 * i, 0), (.055, .05), (0, .075 - .004 * i)], (0xa9e9ff, 0xd3bcff)[i % 2], 9, .75)


@solido
def tronco_caido(x, z, a, comp=2.0):
    """tronco oco deitado, com musgo, cogumelos e um brotinho"""
    r = .27
    c, s = math.cos(a), math.sin(a)
    q = lambda u, v, h: (x + u * c - v * s, Y + h, z + u * s + v * c)
    n = 12
    def anel(u, rr):
        return [q(u, rr * math.cos(i * TAU / n), r * .92 + rr * math.sin(i * TAU / n)) for i in range(n + 1)]
    A, B, Ai, Bi = anel(-comp / 2, r), anel(comp / 2, r * .9), anel(-comp / 2, r * .68), anel(comp / 2, r * .6)
    for i in range(n):
        quad(A[i], A[i + 1], B[i + 1], B[i], CASCA[i % 3])
        quad(Ai[i + 1], Ai[i], Bi[i], Bi[i + 1], 0x2f2019)
        quad(A[i], Ai[i], Ai[i + 1], A[i + 1], 0xd2a878)
        quad(B[i + 1], Bi[i + 1], Bi[i], B[i], 0xd2a878)
    for i in range(int(comp * 9)):

        u = -comp * .45 + comp * .9 * i / (comp * 9)
        elip(q(u, R.uniform(-.1, .1), r * 1.82), .14, .045, .1, R.choice((0x5c8f45, 0x6a9c4a, 0x4f8240)), a, 7, 4, GRAMA)
    for u, v in ((-.3, .24), (-.15, .27), (.02, .25), (.45, -.25)):
        p = q(u * comp / 2, v, .2 + abs(u) * .2)
        torno(p[0], p[1], p[2], [(0, -.02), (.1, 0), (.06, .045), (0, .06)], 0xf2a35e, 9)
    vara(q(.35, 0, r * 1.8), q(.4, .03, r * 1.8 + .26), .018, 0x6fa84a, 4)
    for k in range(3): folha(q(.4, .03, r * 1.8 + .26), k * 2.1, .14, .06, .3, 0x75c25e)
    for u in (-.62, -.21, .21, .62):
        p = q(u * comp / 2 * 1.5, 0, 0)
        col(p[0], p[2], .26, .52)


@solido
def toco(x, z):
    torno(x, Y, z, [(.55, 0), (.4, .08), (.34, .24), (.33, .44)], CASCA[0], 14)
    for i, (r, cor) in enumerate(((.33, 0xd2a878), (.25, 0xb8895a), (.17, 0xd2a878), (.09, 0xb8895a))):
        torno(x, Y + .44 + i * .002, z, [(r, 0), (0, .001)], cor, 18)
    for i in range(6):
        a = i * TAU / 6 + .4
        vara((x + .3 * math.cos(a), Y + .2, z + .3 * math.sin(a)), (x + .75 * math.cos(a), Y + .01, z + .75 * math.sin(a)), .07, CASCA[i % 3], 6)
    musgo(x, z, .9)
    col(x, z, .38, .46)


@solido
def portinha(x, z, h, a):
    """casinha de fada no pé do tronco: porta redonda, janelinhas acesas e degraus"""
    r = .13 + h * .0 + .1
    c, s = math.cos(a), math.sin(a)
    q = lambda u, v, y: (x + u * c - v * s, Y + y, z + u * s + v * c)
    porta = [q(r + .045, .12 * math.cos(t), .27 + .15 * math.sin(t)) for t in (i * PI / 10 for i in range(11))] + [q(r + .045, -.12, .03), q(r + .045, .12, .03)]
    for p, p2 in zip(porta, porta[1:] + porta[:1]):

        tri(q(r + .046, 0, .2), p, p2, 0xb0523f)
        vara(p, p2, .02, 0xd9b48a, 4)
    elip(q(r + .065, .06, .2), .016, .016, .016, AMARELO, a, 6, 4, LUZ)
    for v, y in ((-.1, .6), (.11, .72)):
        elip(q(r - .02, v, y), .035, .055, .055, 0xffdf8a, a, 8, 5, LUZ)
        vara(q(r + .02, v - .055, y), q(r + .02, v + .055, y), .007, 0x6d5230, 3)
        vara(q(r + .02, v, y - .055), q(r + .02, v, y + .055), .007, 0x6d5230, 3)
    for k in range(3):
        p = q(r + .2 + k * .17, .03 * (-1) ** k, 0)
        passo(p[0], p[2], .09)


@solido
def coruja(x, y, z, a):
    q = lambda f, l, h: (x + f * math.cos(a) - l * math.sin(a), y + h, z + f * math.sin(a) + l * math.cos(a))
    elip(q(0, 0, .16), .12, .17, .13, 0xa9774f, a)
    elip(q(.05, 0, .13), .09, .12, .1, 0xf1dcc0, a)
    elip(q(.02, 0, .36), .11, .105, .13, 0xa9774f, a)
    for s in (-1, 1):
        elip(q(.11, s * .052, .375), .025, .05, .05, 0xfff6e4, a, 8, 5)
        elip(q(.135, s * .05, .375), .012, .025, .025, 0x2b2024, a, 6, 4)
        tri(q(.02, s * .045, .45), q(.02, s * .12, .53), q(.02, s * .115, .42), 0x8a5c3c)
        elip(q(-.02, s * .12, .16), .07, .14, .035, 0x8a5c3c, a, 7, 5)
        elip(q(.07, s * .05, .005), .035, .018, .022, 0xffb02e, a, 6, 4)
    tri(q(.14, -.022, .34), q(.14, .022, .34), q(.165, 0, .3), 0xffb02e)


def vagalumes(x, z, n):
    antes = MAT[0]; MAT[0] = VAGA
    for _ in range(n):
        p = (x + R.uniform(-1.4, 1.4), Y + R.uniform(.45, 1.7), z + R.uniform(-1.4, 1.4))
        elip(p, .022, .022, .022, R.choice((0xfff3a0, 0xd8ffb0, 0xbdf3ff)), 0, 5, 3)

    MAT[0] = antes


def voando(x, z, cor):
    t = ponta_de_talo(x, z, .45, .02)
    roda(t, 9, .1, .03, .015, BRANCO)
    miolo(t, .032, AMARELO, 5)
    borboleta((t[0], t[1] + .033, t[2]), cor, R.uniform(0, TAU))


# ------------------------------------------------------------------ plantio
def dist_linha(linha, x, z):
    d = 1e9
    for (ax, az), (bx, bz) in zip(linha, linha[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        d = min(d, math.hypot(x - ax - dx * t, z - az - dz * t))
    return d


def dentro(p, x, z):
    k = False
    for (ax, az), (bx, bz) in zip(p, p[1:] + p[:1]):
        if (az > z) != (bz > z) and x < ax + (bx - ax) * (z - az) / (bz - az): k = not k
    d = dist_linha(p + p[:1], x, z)
    return d if k else -d


def trilha(linha):
    sobra = .25
    for (ax, az), (bx, bz) in zip(linha, linha[1:]):
        l = math.hypot(bx - ax, bz - az)

        while sobra < l:
            f = sobra / l
            passo(ax + (bx - ax) * f + R.uniform(-.06, .06), az + (bz - az) * f + R.uniform(-.06, .06), R.uniform(.27, .34))
            sobra += .64
        sobra -= l


def encher(poly, linha, ocupado):
    """cobre a área em camadas: baixo junto da trilha, alto longe dela; sobram só pequenas clareiras de grama"""
    xs, zs = [a for a, _ in poly], [b for _, b in poly]
    z, j = min(zs), 0
    while z <= max(zs):
        x = min(xs) + (.3 if j % 2 else 0)
        while x <= max(xs):
            px, pz = x + R.uniform(-.12, .12), z + R.uniform(-.12, .12)
            x += .54
            d = dentro(poly, px, pz)
            if d < .18: continue
            dt = dist_linha(linha, px, pz)
            if dt < .5 or na_porta(px, pz) or any(math.hypot(px - ox, pz - oz) < orr for ox, oz, orr in ocupado): continue
            onda = math.sin(px * 1.25 + math.sin(pz * .9) * 1.7) * math.cos(pz * 1.4 - px * .35)   # manchas
            MAT[0] = VENTO
            k = R.random()
            if onda < -.68:                                  # clareira
                if k < .35: trevos(px, pz)
                continue
            if R.random() < .4: musgo(px, pz, R.uniform(.34, .52))
            MAT[0] = VENTO
            if dt < 1.05:
                if k < .34: trevos(px, pz)
                elif k < .6: florzinhas(px, pz, BRANCO if onda < .3 else LILAS)
                elif k < .86: tufo(px, pz)

                else: rocha(px, pz, R.uniform(.11, .18), False)
            elif d < .65:                                    # beirada: emenda com o caminho e o parapeito
                if k < .28: folhas_largas(px, pz)
                elif k < .5: samambaia(px, pz, R.choice(FOLHA))
                elif k < .66: florzinhas(px, pz, (BRANCO, ROSA, LILAS)[int((px + pz) * .5) % 3])
                elif k < .8: rocha(px, pz, R.uniform(.14, .24), False)
                else: capim_alto(px, pz)
            else:
                if k < .3: samambaia(px, pz, R.choice(FOLHA))
                elif k < .46: folhas_largas(px, pz)
                elif k < .57: arbusto(px, pz, R.uniform(.34, .5), ROSA if onda > .1 else BRANCO)
                elif k < .71: campainhas(px, pz, LILAS if px < -12 or px > 6 else ROSA)
                elif k < .83: capim_alto(px, pz)
                elif k < .93: florzinhas(px, pz, BRANCO)
                else: tufo(px, pz); trevos(px + .2, pz)
        z += .47
        j += 1


# portinhas de fada: (x, z, altura da árvore, direção para onde a porta olha)
PORTAS = ((-19.3, 7.8, 1.9, 1.15), (14.2, 8.4, 1.9, 2.0))
PORTAS_VOLTA = ((-30.4, -1.3, 1.8, 0.0), (-3.9, -20.0, 1.8, 2.2))     # as do bosque de trás e do lado da fonte


def na_porta(x, z):
    return False


MEIA, MEIO = .75, .27                      # lajes e meio-fio das trilhas (piso em caminho.py)
TRILHA_OESTE = [(-3.6, 10.1), (-5.3, 10.0), (-8.0, 9.6), (-10.8, 10.5), (-13.6, 10.3), (-16.0, 9.4), (-18.4, 10.2), (-20.0, 10.0), (-22.3, 9.2)]
TRILHA_FRENTE = [(-3.4, 11.4), (-1.6, 11.4), (1.2, 11.0), (4.2, 11.8), (7.4, 11.7), (10.2, 10.7), (12.2, 11.0)]
RECANTO = (13.4, 11.0, 1.5)
CALCADA = [(-4.05, 16.0), (-3.9, 13.5), (-3.74, 12.0), (-3.55, 10.0), (-3.47, 9.0), (-3.3, 7.0), (-3.25, 5.0)]
CALCADA_MEIA = 1.77


def alisar(pts, passo_=.08):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        n = max(1, int(math.dist(b, c) / passo_))
        for i in range(n):
            t = i / n
            out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
                                   + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


# sem capim do quintal por baixo do piso das trilhas
for _l in (TRILHA_OESTE, TRILHA_FRENTE):
    AREA += [(x, z, 1.1) for x, z in alisar(_l, .7)]
AREA.append(RECANTO)


def hortensia(x, z, cor):
    MAT[0] = VENTO
    elip((x, Y + .2, z), .24, .18, .24, 0x2f6a38, 0, 9, 6)
    casca_de_folhas((x, Y + .2, z), .3, .22, 34, .14, 0x418a43, -.5)
    for i in range(7):
        a, d = i * 2.39996 + x, .23 * math.sqrt(i / 6)
        cx, cy, cz = x + d * math.cos(a), Y + .48 - d * .5, z + d * math.sin(a)
        for j in range(14):
            v = 1 - 1.1 * (j + .5) / 14
            h, g = math.sqrt(1 - v * v), j * 2.39996
            roda((cx + .1 * h * math.cos(g), cy + .085 * v, cz + .1 * h * math.sin(g)), 4, .045, .028, .007, mul(cor, R.uniform(.92, 1.08)), g)


def espiga(x, z, cor, alto=.6, n=11):
    MAT[0] = VENTO
    folhagem(x, z, 9, .22, .05, .6)
    for i in range(n):
        a, d = i * 2.39996 + z, .24 * math.sqrt(i / n)
        h = alto * R.uniform(.75, 1.1)
        px, pz = x + d * math.cos(a), z + d * math.sin(a)
        talo((x + d * .4 * math.cos(a), Y, z + d * .4 * math.sin(a)), (px, Y + h, pz), 0x4f8f3e, .01)
        for j in range(6):
            roda((px, Y + h - j * .045, pz), 4, .022 + j * .006, .018, .012, mul(cor, 1.12 - j * .04), j * .8)


def tulipas(x, z, cor):
    MAT[0] = VENTO
    for i in range(12):
        a, d = i * 2.39996 + x, .3 * math.sqrt((i + .5) / 12)
        px, pz, h = x + d * math.cos(a), z + d * math.sin(a), R.uniform(.28, .4)
        talo((px, Y, pz), (px, Y + h, pz), 0x4f8f3e, .011)
        roda((px, Y + h, pz), 6, .055, .032, .085, mul(cor, R.uniform(.93, 1.07)), a)
        folha((px, Y, pz), a, .24, .05, .9, R.choice(FOLHA))


def margaridas(x, z, cor):
    MAT[0] = VENTO
    folhagem(x, z, 12, .3, .06, .45)
    for i in range(15):
        a, d = i * 2.39996 + z, .33 * math.sqrt((i + .5) / 15)
        p = (x + d * math.cos(a), Y + .3 - d * .4 + R.uniform(0, .04), z + d * math.sin(a))
        roda(p, 8, .065, .022, .008, cor, a)
        miolo((p[0], p[1] + .008, p[2]), .022, AMARELO, 5)


ESPECIES = ((hortensia, 0xa9bdf7), (tulipas, 0xf792b4), (espiga, 0x9f86e0), (margaridas, BRANCO),
            (hortensia, 0xffb6d2), (espiga, 0x8ea6f5), (tulipas, 0xffc857), (hortensia, BRANCO))


def canteiro(x, z, k):
    """maciço solto, sem círculo de terra: uma flor principal cercada de miúdas"""
    planta, cor = ESPECIES[k % len(ESPECIES)]
    planta(x, z, cor)
    for i in range(3):
        a = i * TAU / 3 + k
        rasteira(x + .46 * math.cos(a), z + .46 * math.sin(a), k + 1)


def rasteira(x, z, k):
    MAT[0] = VENTO
    cor = (BRANCO, 0xffb6d2, 0xbfa0f5, 0xfff0c4)[k % 4]
    folhagem(x, z, 7, .17, .045, .5)
    for i in range(6):
        a, d = i * 2.39996 + x * 3, .16 * math.sqrt((i + .5) / 6)
        roda((x + d * math.cos(a), Y + .12 - d * .3, z + d * math.sin(a)), 5, .048, .028, .009, cor, R.random())


@solido
def vaso(x, z, cor):
    """taça de pedra transbordando de flores"""
    torno(x, Y, z, [(.25, 0), (.25, .08), (.16, .13), (.11, .34), (.15, .4), (.13, .44), (.31, .6), (.34, .7), (.37, .72), (.33, .75), (0, .7)], 0xc6cacd, 14, PEDRA)
    MAT[0] = VENTO
    for i in range(34):
        v = 1 - .85 * (i + .5) / 34
        h, a = math.sqrt(1 - v * v), i * 2.39996
        p = (x + .33 * h * math.cos(a), Y + .72 + .24 * v, z + .33 * h * math.sin(a))
        roda(p, 5, .072, .044, .014, mul(cor, R.uniform(.93, 1.07)), a)
        miolo(p, .018, AMARELO, 3)
    col(x, z, .3, .75)


def macico(px, pz, faixa):
    """uma planta do jardim; faixa 1 = forração, 2 = flores médias, 3 = altas"""
    # manchas grandes de uma cor só
    g = int((math.sin(px * .9 + math.sin(pz * .7)) + math.cos(pz * 1.1 - px * .3) + 2) * 1.6) % 4
    cor = (BRANCO, ROSA, LILAS, 0xffd86b)[g]
    MAT[0] = VENTO
    k = R.random()
    if faixa == 1:
        rasteira(px, pz, g) if k < .75 else trevos(px, pz)
    elif faixa == 2:
        if k < .35: margaridas(px, pz, cor)
        elif k < .55: tulipas(px, pz, (0xf792b4, ROSA, 0xbfa0f5, 0xffc857)[g])
        elif k < .7: espiga(px, pz, 0x9f86e0, .45, 8)
        else: rasteira(px, pz, g); folhas_largas(px + .2, pz)
    else:
        if k < .16: hortensia(px, pz, (BRANCO, 0xffb6d2, 0xa9bdf7, 0xc4a6f5)[g])
        elif k < .34: espiga(px, pz, (0x9f86e0, 0x8ea6f5)[g % 2], .65, 9)
        elif k < .52: campainhas(px, pz, (ROSA, LILAS)[g % 2])
        elif k < .66: samambaia(px, pz, R.choice(FOLHA))
        elif k < .82: folhas_largas(px, pz); rasteira(px + .15, pz + .1, g)
        else: margaridas(px, pz, cor)


def jardinar(livre_, trilhas, ocupado, alcance=99, poly=None):
    """maciços densos em camadas: forração junto das pedras, flores médias no meio, altas ao fundo"""
    todas = [alisar(t, .2) for t in trilhas]
    xs = [p[0] for p in (poly or sum(todas, []))]
    zs = [p[1] for p in (poly or sum(todas, []))]
    folga = 0 if poly else 4.6
    z, j = min(zs) - folga, 0
    while z <= max(zs) + folga:
        x = min(xs) - folga + (j % 2) * .34
        while x <= max(xs) + folga:
            px, pz = x + R.uniform(-.14, .14), z + R.uniform(-.14, .14)
            x += .68
            dt = min(dist_linha(t, px, pz) for t in todas)
            if (dt < .68 or dt > alcance or not livre_(px, pz, .22) or dist_linha(CALCADA, px, pz) < CALCADA_MEIA + .3
                    or any(math.hypot(px - a, pz - b) < c + .1 for a, b, c in ocupado)):
                continue
            macico(px, pz, 1 if dt < 1.15 else 2 if dt < 2.3 else 3)
        z += .6
        j += 1


def encher_frente(ocupado):
    """todo o chão entre a calçada, o ramal da porta da biblioteca e a cerca, sem trilha no meio"""
    import caminho, biblioteca, ilha_nova
    rotas = caminho.rotas(ilha_nova, biblioteca)
    ramal = rotas['biblio']
    calcada = list(rotas['tronco']) + list(rotas['casa'][1:])
    # o ramal como ele é desenhado (mesma largura do patamar da porta em caminho.construir)
    Lr = caminho.Via(ilha_nova, ramal, 1.5).L
    via = caminho.Via(ilha_nova, ramal, lambda u: 1.5 + (caminho.PAT_MEIA - 1.5) * caminho._suave((u - (Lr - 5.2)) / 3.2))
    beira = [(float(via.P[i][0]), float(via.P[i][1]), via.hw(float(via.comp[i])) + caminho.MEIO_FIO_L) for i in range(len(via.P))]
    def ao_meio_fio(x, z): return min(math.hypot(x - a, z - b) - h for a, b, h in beira)

    def cabe(px, pz):
        return (pz > float(np.interp(px, [p[0] for p in ramal], [p[1] for p in ramal]))      # só o lado da cerca
                and dist_linha(calcada, px, pz) >= 1.5 + caminho.MEIO_FIO_L + .28
                and ilha_nova.nivel(px, pz + 1.3) == 1 and ilha_nova.nivel(px + .5, pz + 1.0) == 1   # folga da cerca
                and math.hypot(px - biblioteca.CX, pz - biblioteca.CZ) >= 21.0                  # parede da biblioteca
                and not any(math.hypot(px - a, pz - b) < c + .1 for a, b, c in ocupado))

    # fiada de forração rente ao meio-fio, sem fita de grama entre o caminho e as flores
    u = 0.0
    while u < via.L:
        x, z = via.pt(u, via.hw(u) + caminho.MEIO_FIO_L + .22)
        if z < float(np.interp(x, [p[0] for p in ramal], [p[1] for p in ramal])):
            x, z = via.pt(u, -(via.hw(u) + caminho.MEIO_FIO_L + .22))
        if cabe(x, z) and ao_meio_fio(x, z) > .15: macico(x, z, 1)
        u += .36
    z, j = 5.0, 0
    while z <= 17.0:
        x = -2.4 + (j % 2) * .3
        while x <= 26.0:
            px, pz = x + R.uniform(-.12, .12), z + R.uniform(-.12, .12)
            x += .6
            d = ao_meio_fio(px, pz)                                          # distância até o meio-fio
            if d < .42 or not cabe(px, pz): continue
            faixa = 1 if d < .75 else 2 if d < 1.8 else 3
            macico(px, pz, faixa)
        z += .52
        j += 1


def encher_baixo():
    """canteiros no térreo, no mesmo jeito dos jardins de cima: dos dois lados da porta de baixo da biblioteca
    e na tira de grama ao lado da escada reta"""
    global Y
    import caminho, biblioteca, ilha_nova, ilha_rio
    rotas = caminho.rotas_baixo(ilha_nova)
    vias = [caminho.Via(ilha_nova, rotas[n], 1.5) for n in ('porta', 'tronco_sul', 'ramal', 'leste')]
    linhas = [[(float(x), float(z)) for x, z in v.P] for v in vias]
    porta = biblioteca.portas()[0]
    raio_torre = biblioteca.R(porta['th']) + biblioteca.ESP

    def folga_via(x, z):
        """distância até o meio-fio mais próximo (a via da porta alarga num patamar na chegada)"""
        menor = 99.0
        for i, linha in enumerate(linhas):
            larg = 2.2 if i == 0 and math.hypot(x - porta['x'], z - porta['z']) < 6.0 else 1.5
            menor = min(menor, dist_linha(linha, x, z) - larg - caminho.MEIO_FIO_L)
        return menor

    def cabe(x, z):
        return (all(ilha_nova.nivel(x + a, z + b) == 0 for a, b in ((0, 0), (.45, 0), (-.45, 0), (0, .45), (0, -.45)))
                and math.hypot(x - biblioteca.CX, z - biblioteca.CZ) > raio_torre + 1.0
                and ilha_rio.dist_corredor(x, z) > ilha_rio.RW + 1.2
                and math.hypot(x - ilha_nova.CRAT[0], z - ilha_nova.CRAT[1]) > ilha_nova.CRAT[2] + 1.0)

    antes, Y = Y, 0.0
    R.seed(6161)
    n = 0
    # (x0, x1, z0, z1): entrada da biblioteca; tira ao lado da escada
    for x0, x1, z0, z1 in ((11.0, 24.0, 10.0, 29.0), (-2.0, 1.6, 17.0, 30.0)):
        z, j = z0, 0
        while z <= z1:
            x = x0 + (j % 2) * .3
            while x <= x1:
                px, pz = x + R.uniform(-.12, .12), z + R.uniform(-.12, .12)
                x += .6
                d = folga_via(px, pz)
                if d < .28 or d > 4.5 or not cabe(px, pz): continue
                macico(px, pz, 1 if d < .7 else 2 if d < 1.9 else 3)
                n += 1
            z += .52
            j += 1
    Y = antes
    print('jardins do térreo: plantas', n)


def construir():
    del V[:], COL[:]
    MAT[0] = VENTO
    R.seed(2212)
    for poly, trilha_, vasos in (
            (OESTE, TRILHA_OESTE, ((-6.15, 8.45, 0xf792b4), (-6.25, 11.6, 0xbfa0f5))),
            (LESTE, TRILHA_FRENTE, ())):                                        # na frente, só flores
        ocup = []
        for vx, vz, cor in vasos:
            vaso(vx, vz, cor)
            ocup.append((vx, vz, .45))
        if poly is LESTE: encher_frente(ocup)
        else: jardinar(lambda x, z, r: dentro(poly, x, z) > r * .6, [trilha_], ocup, poly=poly)
    for k, (x, z) in enumerate(((-19.0, 9.0), (-15.0, 11.0), (-10.5, 8.8), (-7.8, 11.8), (2.0, 11.8), (6.0, 10.6), (10.6, 12.0), (13.6, 9.6))):
        vagalumes(x, z, 9)
        voando(x + 1.4, z + .5, (PINK, LILAS, AMARELO)[k % 3])


CELULA = 8.0                              # o app desenha só os pedaços que a câmera enxerga


def salvar(pasta):
    """jardins.bin: int32 ncol, ncol x (x0, x1, z0, z1, teto); int32 npedaços, npedaços x (x0, y0, z0, x1, y1, z1 f32,
    primeiro int32, quantos int32); int32 nvert, vértices de 20 B (pos f32x3, normal i8x3, cor/material u8x4)"""
    construir()
    import jardins_volta
    jardins_volta.construir_volta()
    import jardins, pomar
    jardins.R.seed(4747); pomar.plantar(jardins)
    jardins.encher_baixo()
    import praca
    praca.jardim(jardins)
    a = np.array(V, '<f4')
    # agrupa os triângulos por quadrado do chão (mantendo a ordem dentro de cada um)
    centro = a[:, :3].reshape(-1, 3, 3).mean(1)
    chave = np.floor(centro[:, 0] / CELULA).astype(int) * 1000 + np.floor(centro[:, 2] / CELULA).astype(int)
    ordem = np.argsort(chave, kind='stable')
    a = a.reshape(-1, 3, a.shape[1])[ordem].reshape(a.shape)
    _, inicio, quantos = np.unique(chave[ordem], return_index=True, return_counts=True)
    q = np.zeros((len(a), 20), np.uint8)
    q[:, :12] = a[:, :3].copy().view(np.uint8).reshape(len(a), 12)
    q[:, 12:15] = np.round(a[:, 3:6] * 127).astype(np.int8).view(np.uint8)
    q[:, 16:20] = np.clip(np.round(a[:, 6:10] * 255), 0, 255).astype(np.uint8)
    import pedra_bege; pedra_bege.aplicar(q[:, 16:20])
    with open(os.path.join(pasta, 'jardins.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(COL)))
        for c in COL: f.write(struct.pack('<5f', *c))
        f.write(struct.pack('<i', len(inicio)))
        for i, n in zip(inicio, quantos):
            p = a[i * 3:(i + n) * 3, :3]
            f.write(struct.pack('<6f2i', *p.min(0), *p.max(0), i * 3, n * 3))
        f.write(struct.pack('<i', len(a)))
        f.write(q.tobytes())
    print('jardins: triângulos', len(a) // 3, '| colisões', len(COL), '| pedaços', len(inicio))
