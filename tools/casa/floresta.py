# -*- coding: utf-8 -*-
"""Floresta mágica nos gramados do térreo (mapa MINHA CASA). Saída: assets/g/floresta.bin
Área plantável: floresta_area.png (branco = gramado; 10 px por metro, canto em x=-40, z=-40).
Os bichos NÃO estão na malha: o arquivo só guarda onde cada um vive; FlorestaBichos.kt desenha e anima.
Uso: python3 floresta.py [pasta_de_saida]"""
import math, os, random, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import jardins as J

PI, TAU = math.pi, 2 * math.pi
J.Y = 0.0
R = random.Random(2612)
J.R.seed(2612)
tri, quad, vara, elip, torno, talo, folha, roda, miolo, mul = (J.tri, J.quad, J.vara, J.elip, J.torno, J.talo, J.folha,
                                                              J.roda, J.miolo, J.mul)
MAT = J.MAT
VENTO, COPA, GRAMA, PEDRA = 18 / 255, 10 / 255, .02, 28 / 255
BRILHO, LUZ = .62, .95

AQUI = os.path.dirname(os.path.abspath(__file__))
MASK = np.array(Image.open(os.path.join(AQUI, 'floresta_area.png')).convert('L')) > 127
DIST = nd.distance_transform_edt(np.pad(MASK, 1))[1:-1, 1:-1] / 10.0


def D(x, z):
    """distância (m) até a beira do gramado; 0 fora dele"""
    i, j = int((z + 40) * 10), int((x + 40) * 10)
    if 0 <= i < MASK.shape[0] and 0 <= j < MASK.shape[1]: return float(DIST[i, j])
    return 0.0


# ------------------------------------------------------------------ saída
NORMAL, DETALHE = [], []          # vértices: o "detalhe" só é desenhado perto da câmera
COL, SPOTS, LUZES = [], [], []
CONTA = {}
(COELHO, CORUJA, PASSAROS, BORBOLETA, VAGALUMES, VEADO, RAPOSA) = range(7)


def em(lista):
    J.V = lista


def col(x, z, r, alto):
    COL.append((x - r, x + r, z - r, z + r, alto))


def spot(tipo, x, y, z, ang=0.0, par=0.0):
    SPOTS.append((float(tipo), x, y, z, ang, par))


def conta(k):
    CONTA[k] = CONTA.get(k, 0) + 1


# ------------------------------------------------------------------ trilha
def trilhas():
    """segue o meio de cada gramado, dando a volta no lago, com curvas suaves"""
    cx, cz = 20.0, 27.0
    runs, atual = [], []
    for g in range(0, 720):
        t = g * PI / 360
        melhor, ini = None, None
        for k in range(20, 330):
            r = k * .2
            d = D(cx + r * math.cos(t), cz + r * math.sin(t))
            if d > .3 and ini is None: ini = r
            if d <= .3 and ini is not None:
                if melhor is None or r - ini > melhor[1] - melhor[0]: melhor = (ini, r)
                ini = None
        ok = melhor is not None and melhor[1] - melhor[0] >= 7
        if ok:
            r = (melhor[0] + melhor[1]) / 2
            if atual and abs(r - atual[-1][1]) > 2.5: runs.append(atual); atual = []
            atual.append((t, r, melhor[1] - melhor[0]))
        elif atual:
            runs.append(atual); atual = []
    if atual: runs.append(atual)
    saida = []
    for run in runs:
        if len(run) < 30: continue
        t = np.array([a[0] for a in run]); r = nd.uniform_filter1d(np.array([a[1] for a in run]), 31, mode='nearest')
        larg = np.array([a[2] for a in run])
        r = r + np.minimum(larg * .14, 2.2) * np.sin(t * 13.0)
        p = np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], 1)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        u = np.arange(0, s[-1], .45)
        q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
        q = [(float(x), float(z)) for x, z in q if D(x, z) > 1.0]
        if len(q) > 12: saida.append(q)
    return saida


TRILHAS = trilhas()
_TP = np.array([p for t in TRILHAS for p in t])


def dt(x, z):
    return float(np.min(np.hypot(_TP[:, 0] - x, _TP[:, 1] - z)))


def disco(x, z, r, y, cor, e, n=14, onda=.16, centro=None):
    f, f2 = R.uniform(0, TAU), R.uniform(0, TAU)
    pts = []
    for i in range(n):
        a = i * TAU / n
        k = r * (1 + onda * math.sin(3 * a + f) + onda * .6 * math.sin(5 * a + f2))
        k = min(k, max(.15, D(x + k * math.cos(a), z + k * math.sin(a)) + k - .05))
        px, pz = x + k * math.cos(a), z + k * math.sin(a)
        while D(px, pz) < .08 and k > .15:
            k *= .85; px, pz = x + k * math.cos(a), z + k * math.sin(a)
        pts.append((px, y, pz))
    c = (x, y + .002, z)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        tri(c, q, p, centro or cor, e)


def caminho_de_terra():
    MAT[0] = 0.0
    for t in TRILHAS:
        ant = None
        for i, (x, z) in enumerate(t):
            a, b = t[max(i - 1, 0)], t[min(i + 1, len(t) - 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dz) or 1
            nx, nz = -dz / l, dx / l
            w = .72 + .1 * math.sin(i * .37) + .06 * math.sin(i * .91)
            w = min(w, max(.25, D(x, z) - .25))
            sec = [(x + nx * w * k, .034 if abs(k) < 1 else .028, z + nz * w * k) for k in (-1, -.45, .45, 1)]
            if ant and math.hypot(x - t[i - 1][0], z - t[i - 1][1]) < 1.2:
                for k, cor in enumerate((0x8a6a48, 0xa8865c, 0x8a6a48)):
                    cor = mul(cor, .94 + .1 * R.random())
                    quad(ant[k], ant[k + 1], sec[k + 1], sec[k], cor, 0.0)
                # pedrinhas na beirada e passos de pedra clara no meio
                if i % 4 == 0:
                    elip((x + R.uniform(-.18, .18), .03, z + R.uniform(-.18, .18)), .24, .035, .19, R.choice(J.PEDRAS), R.random() * 3, 7, 3, PEDRA)
                for s in (-1, 1):
                    if R.random() < .3:
                        p = sec[0 if s < 0 else 3]
                        elip((p[0], .04, p[2]), .1, .06, .08, R.choice(J.PEDRAS), R.random() * 3, 5, 3, PEDRA)
            ant = sec
        # lanternas de poste ao longo da trilha
        for i in range(8, len(t) - 6, 22):
            x, z = t[i]
            dx, dz = t[i + 1][0] - x, t[i + 1][1] - z
            l = math.hypot(dx, dz) or 1
            s = 1 if (i // 22) % 2 else -1
            px, pz = x - dz / l * 1.15 * s, z + dx / l * 1.15 * s
            if D(px, pz) < .35: continue
            poste_lanterna(px, pz, -s * -dz / l, -s * dx / l)


def poste_lanterna(x, z, ux, uz):
    MAT[0] = 0.0
    vara((x, 0, z), (x, 1.5, z), .055, 0x5c3b2c, 6)
    vara((x, 1.5, z), (x + ux * .34, 1.62, z + uz * .34), .03, 0x5c3b2c, 4)
    px, pz = x + ux * .34, z + uz * .34
    vara((px, 1.61, pz), (px, 1.44, pz), .008, 0x4a3526, 3)
    torno(px, 1.40, pz, [(0, .06), (.13, 0)], 0x6d5230, 7)
    torno(px, 1.19, pz, [(.05, 0), (.105, .06), (.105, .15), (.075, .21)], 0xffdf8a, 7, LUZ)
    torno(px, 1.16, pz, [(0, 0), (.065, .03)], 0x6d5230, 7)
    disco(x, z, .55, .022, 0x6a9c4a, GRAMA, 10)
    LUZES.append((px, 1.25, pz))
    col(x, z, .09, 1.5)
    conta('lanternas')


# ------------------------------------------------------------------ árvores
def folhas_bola(c, rx, ry, n, comp, cor, baixo=-.75):
    """folhas grandes sobre uma bola: volume com pouco triângulo"""
    for i in range(n):
        v = 1 - (1 - baixo) * (i + .5) / n
        h = math.sqrt(max(0, 1 - v * v))
        a = i * 2.39996 + c[0]
        k = R.uniform(.86, 1.08)
        nr = (h * math.cos(a), v, h * math.sin(a))
        p = (c[0] + rx * k * nr[0], c[1] + ry * k * nr[1], c[2] + rx * k * nr[2])
        g = R.uniform(0, TAU)
        t1 = (-math.sin(a), 0.0, math.cos(a)); t2 = (-v * math.cos(a), h, -v * math.sin(a))
        d = tuple(t1[j] * math.cos(g) + t2[j] * math.sin(g) for j in range(3))
        e = tuple(-t1[j] * math.sin(g) + t2[j] * math.cos(g) for j in range(3))
        l = comp * R.uniform(.82, 1.18)
        rabo = tuple(p[j] - d[j] * l * .5 for j in range(3))
        ponta = tuple(p[j] + d[j] * l * .5 + nr[j] * l * .3 for j in range(3))
        e1 = tuple(p[j] + e[j] * l * .36 for j in range(3))
        e2 = tuple(p[j] - e[j] * l * .36 for j in range(3))
        k2 = mul(cor, R.uniform(.9, 1.1) * (.96 + .24 * v))
        tri(rabo, e1, ponta, k2); tri(rabo, ponta, e2, mul(k2, .88))


def tufo_copa(c, r, cor, flor=None, denso=1.0):
    MAT[0] = COPA
    elip(c, r * .68, r * .52, r * .68, mul(cor, .76), R.random(), 7, 4)
    folhas_bola(c, r * .93, r * .72, int((34 + 34 * r * r) * denso), .34, cor)
    if flor:
        for i in range(int(7 + 5 * r)):
            v = 1 - 1.4 * (i + .5) / (7 + 5 * r)
            h = math.sqrt(1 - v * v); a = i * 2.39996 + 1
            q = (c[0] + r * 1.03 * h * math.cos(a), c[1] + r * .8 * v, c[2] + r * 1.03 * h * math.sin(a))
            roda(q, 4, .12, .07, .02, flor, a)


def raizes(x, z, rt, n=5):
    f = R.uniform(0, TAU)
    for i in range(n):
        a = f + i * TAU / n + R.uniform(-.3, .3)
        c = R.uniform(.3, .6)
        m = J.rumo((x, .09, z), a, rt + c * .35)
        vara(J.rumo((x, .32, z), a, rt * .55), m, rt * .34, J.CASCA[i % 3], 4)
        p = J.rumo((x, 0, z), a + .2, min(rt + c, rt + max(0, D(x, z) - rt - .05)))
        vara(m, p, rt * .22, J.CASCA[(i + 1) % 3], 4)


VERDES = (0x3f9a52, 0x4aa84c, 0x2f8a5a, 0x5cb04a, 0x35865f)
MAGICAS = ((0xf29ac4, 0xffe0ef), (0xb79af0, 0xece0ff), (0x6fc7cf, 0xd8fbff), (0xf7b26b, 0xfff0c2))


def frondosa(x, z, magica=None, coruja=False):
    MAT[0] = 0.0
    h = R.uniform(2.7, 3.7); r = R.uniform(1.15, 1.6); rt = R.uniform(.17, .25)
    f = R.uniform(0, TAU)
    meio = (x + .14 * math.cos(f), h * .5, z + .14 * math.sin(f))
    topo = (x - .05 * math.cos(f), h, z - .05 * math.sin(f))
    vara((x, 0, z), meio, rt, J.CASCA[0], 7); vara(meio, topo, rt * .76, J.CASCA[1], 7)
    raizes(x, z, rt)
    cor, flor = (magica[0], magica[1]) if magica else (R.choice(VERDES), R.choice((None, None, None, 0xfff6fb, 0xffd86b)))
    copas = [((x, h + r * .72, z), r * .9)]
    for i in range(3):
        a = f + i * TAU / 3 + R.uniform(-.3, .3)
        c = (x + r * .95 * math.cos(a), h + r * R.uniform(.1, .45), z + r * .95 * math.sin(a))
        vara((meio[0], h * .72, meio[2]), c, rt * .34, J.CASCA[2], 5)
        copas.append((c, r * R.uniform(.62, .74)))
    for i, (c, rr) in enumerate(copas):
        MAT[0] = 0.0
        tufo_copa(c, rr, mul(cor, .94 + .05 * i), flor)
    if magica:                                  # gotinhas de luz penduradas
        MAT[0] = 0.0
        for c, rr in copas[1:]:
            for k in range(3):
                a = k * 2.1 + c[0]
                px, pz = c[0] + rr * .6 * math.cos(a), c[2] + rr * .6 * math.sin(a)
                comp = R.uniform(.3, .8); y = c[1] - rr * .6
                vara((px, y + .1, pz), (px, y - comp, pz), .006, mul(cor, .7), 3)
                torno(px, y - comp - .09, pz, [(0, 0), (.04, .045), (0, .11)], magica[1], 5, LUZ)
    if coruja:
        MAT[0] = 0.0
        a = math.atan2(_TP[np.argmin(np.hypot(_TP[:, 0] - x, _TP[:, 1] - z))][1] - z,
                       _TP[np.argmin(np.hypot(_TP[:, 0] - x, _TP[:, 1] - z))][0] - x)
        g0 = (x, 2.0, z); g1 = J.rumo((x, 2.12, z), a, 1.05)
        vara(g0, g1, .075, J.CASCA[1], 6)
        folha(g1, a + .7, .26, .1, .2, 0x5cb04a); folha(g1, a - .6, .22, .09, .3, 0x4aa84c)
        spot(CORUJA, J.rumo((x, 2.17, z), a, .82)[0], 2.175, J.rumo((x, 2.17, z), a, .82)[2], a, R.random())
        conta('corujas')
    col(x, z, rt + .04, h)
    MAT[0] = 0.0
    conta('árvores')


def pinheiro(x, z, h=None):
    MAT[0] = 0.0
    h = h or R.uniform(3.2, 5.4)
    vara((x, 0, z), (x, h * .45, z), .09 + h * .012, J.CASCA[2], 6)
    cor = R.choice((0x2f7a5a, 0x2a6e62, 0x3c8a52, 0x356f70))
    n = 5
    MAT[0] = COPA
    for k in range(n):
        f = k / n
        y = h * (.25 + .66 * f); rr = (1.25 - .9 * f) * (h / 4.6) + .12; alt = h * .24
        g = R.uniform(0, TAU); m = 16
        topo = (x, y + alt, z)
        pts = []
        for i in range(m):
            a = g + i * TAU / m
            q = rr * (1.0 if i % 2 == 0 else .68)
            pts.append((x + q * math.cos(a), y - (.12 if i % 2 == 0 else -.04), z + q * math.sin(a)))
        for i in range(m):
            p, q = pts[i], pts[(i + 1) % m]
            tri(topo, q, p, mul(cor, (1.12 if i % 2 else .96) * (.92 + .2 * f)))
            tri((x, y + alt * .2, z), p, q, mul(cor, .62))
    tri((x - .09, h * .93, z), (x + .09, h * .93, z), (x, h * 1.08, z), mul(cor, 1.3))
    tri((x, h * .93, z - .09), (x, h * .93, z + .09), (x, h * 1.08, z), mul(cor, 1.2))
    MAT[0] = 0.0
    col(x, z, .15 + h * .012, h)
    conta('árvores')


def betula(x, z):
    MAT[0] = 0.0
    h = R.uniform(2.9, 3.9)
    f = R.uniform(0, TAU)
    topo = (x + .2 * math.cos(f), h, z + .2 * math.sin(f))
    vara((x, 0, z), topo, .095, 0xe8e4da, 7)
    for k in range(7):
        t = .1 + .12 * k; a = k * 2.4
        px, pz = x + (topo[0] - x) * t, z + (topo[2] - z) * t
        elip((px + .088 * math.cos(a), h * t, pz + .088 * math.sin(a)), .035, .022, .035, 0x4a4540, a, 5, 3)
    cor = R.choice((0x8fcf5a, 0xb5d65c, 0x72c46a, 0xf0c95a))
    for c, rr in (((topo[0], h + .45, topo[2]), .8), ((topo[0] + .6 * math.cos(f + 2), h - .15, topo[2] + .6 * math.sin(f + 2)), .55),
                  ((topo[0] + .6 * math.cos(f - 2), h + .05, topo[2] + .6 * math.sin(f - 2)), .55)):
        MAT[0] = 0.0
        vara(topo, c, .03, 0xd8d2c4, 4)
        tufo_copa(c, rr, cor, None, .9)
    MAT[0] = 0.0
    col(x, z, .14, h)
    conta('árvores')


def arvore_mae(x, z, cor, flor):
    """a árvore gigante de cada lado: tronco grosso, casinha no pé, lampiões e copa enorme"""
    MAT[0] = 0.0
    h = 4.6
    pts = [(x, 0, z), (x + .18, 1.5, z - .1), (x - .12, 3.1, z + .12), (x, h, z)]
    raios = (.85, .62, .5, .4)
    for i in range(3):
        torno_entre(pts[i], pts[i + 1], raios[i], raios[i + 1], J.CASCA[i % 2], 11)
    for i in range(9):
        a = i * TAU / 9 + R.uniform(-.2, .2); c = R.uniform(.7, 1.3)
        m = J.rumo((x, .16, z), a, .8 + c * .45)
        vara(J.rumo((x, .75, z), a, .55), m, .2, J.CASCA[i % 3], 6)
        vara(m, J.rumo((x, 0, z), a + .22, .8 + c), .11, J.CASCA[(i + 1) % 3], 5)
    copas = [((x, h + 2.0, z), 2.2)]
    for i in range(7):
        a = i * TAU / 7
        c = (x + 2.7 * math.cos(a), h + R.uniform(.15, 1.1), z + 2.7 * math.sin(a))
        meio = (x + 1.2 * math.cos(a), h - .1, z + 1.2 * math.sin(a))
        MAT[0] = 0.0
        vara((x, h - 1.0, z), meio, .2, J.CASCA[2], 6); vara(meio, c, .12, J.CASCA[1], 5)
        copas.append((c, R.uniform(1.25, 1.55)))
    for i, (c, rr) in enumerate(copas):
        MAT[0] = 0.0
        tufo_copa(c, rr, mul(cor, .93 + .03 * (i % 4)), flor, 1.35)
    MAT[0] = 0.0
    for i in range(1, 8, 2):                          # lampiões pendurados
        c, rr = copas[i]
        y = c[1] - rr * .6
        low = 2.55 + .2 * (i % 3)
        vara((c[0], y, c[2]), (c[0], low + .3, c[2]), .009, 0x4a3526, 3)
        torno(c[0], low + .24, c[2], [(0, .07), (.16, 0)], 0x6d5230, 7)
        torno(c[0], low - .05, c[2], [(.06, 0), (.13, .08), (.13, .21), (.09, .29)], 0xffdf8a, 7, LUZ)
        LUZES.append((c[0], low + .08, c[2]))
    J.portinha(x + .0, z, h, math.atan2(27 - z, 20 - x))
    MAT[0] = 0.0
    LUZES.append((x + math.cos(math.atan2(27 - z, 20 - x)) * 1.1, .4, z + math.sin(math.atan2(27 - z, 20 - x)) * 1.1))
    for i, a in enumerate((.9, 3.6)):                  # duas corujas em galhos baixos
        g1 = J.rumo((x, 2.35 + .35 * i, z), a, 1.75)
        vara((x, 2.0 + .35 * i, z), g1, .11, J.CASCA[1], 6)
        folha(g1, a + .6, .32, .13, .2, 0x5cb04a); folha(g1, a - .7, .3, .12, .25, 0x4aa84c)
        p = J.rumo((x, 0, z), a, 1.45)
        spot(CORUJA, p[0], 2.0 + .35 * i + .35 * 1.45 / 1.75 + .1, p[2], a, i * .5)
        conta('corujas')
    col(x, z, .82, h)
    spot(PASSAROS, x, 8.3, z, 0, 5.0)
    spot(VAGALUMES, x, 1.6, z, 0, 26)
    conta('árvores'); conta('árvores gigantes')


def torno_entre(a, b, r0, r1, cor, n):
    for i in range(n):
        u, v = i * TAU / n, (i + 1) * TAU / n
        k = mul(cor, 1.0 if i % 2 else .86)
        quad((a[0] + r0 * math.cos(u), a[1], a[2] - r0 * math.sin(u)), (a[0] + r0 * math.cos(v), a[1], a[2] - r0 * math.sin(v)),
             (b[0] + r1 * math.cos(v), b[1], b[2] - r1 * math.sin(v)), (b[0] + r1 * math.cos(u), b[1], b[2] - r1 * math.sin(u)), k)


# ------------------------------------------------------------------ sub-bosque
def arbusto(x, z, r, flor=None):
    MAT[0] = VENTO
    cor = R.choice((0x2f7a45, 0x3f8f46, 0x2d6f55))
    elip((x, r * .5, z), r * .66, r * .55, r * .66, mul(cor, .8), R.random(), 7, 4)
    folhas_bola((x, r * .55, z), r * .84, r * .7, int(26 + 60 * r * r), .2, mul(cor, 1.12), -.6)
    if flor:
        for i in range(8):
            v = 1 - 1.1 * (i + .5) / 8; h = math.sqrt(1 - v * v); a = i * 2.39996
            roda((x + r * .95 * h * math.cos(a), r * .6 + r * .74 * v, z + r * .95 * h * math.sin(a)), 5, .075, .045, .012, flor, a)
    MAT[0] = 0.0
    if r > .42: col(x, z, r * .6, r * 1.2)


def samambaia(x, z, s=1.0):
    MAT[0] = VENTO
    cor = R.choice((0x4f9e48, 0x3f8a46, 0x5fae60, 0x2f8a68))
    f = R.uniform(0, TAU)
    for i in range(8):
        a = f + i * TAU / 8 + R.uniform(-.2, .2)
        p0 = (x, .02, z)
        p1 = J.rumo(p0, a, .26 * s, .34 * s)
        p2 = J.rumo(p0, a, .58 * s, .2 * s * R.uniform(.5, 1.4))
        k = mul(cor, R.uniform(.9, 1.15))
        tri(p0, J.rumo(p1, a + PI / 2, .11 * s), p1, k); tri(p0, p1, J.rumo(p1, a - PI / 2, .11 * s), mul(k, .85))
        tri(J.rumo(p1, a + PI / 2, .11 * s), p2, p1, mul(k, 1.1)); tri(p1, p2, J.rumo(p1, a - PI / 2, .11 * s), mul(k, .94))


def capim(x, z):
    MAT[0] = 30 / 255 + 6 / 255        # .14: ponta do capim balança
    k = R.choice((0x6fae47, 0x86bf55, 0x4f9440, 0x9cc75a))
    for i in range(7):
        a = i * 2.39996 + x
        b = J.rumo((x, 0, z), a, R.uniform(0, .09))
        tri(J.rumo(b, a + PI / 2, .025), J.rumo(b, a - PI / 2, .025), J.rumo(b, a, R.uniform(.05, .17), R.uniform(.18, .42)), mul(k, R.uniform(.9, 1.15)))


def flores(x, z, cor, n=4, alto=.3):
    MAT[0] = VENTO
    for i in range(n):
        a = i * 2.39996 + x; d = .07 * math.sqrt(i) * 2.0
        px, pz = x + d * math.cos(a), z + d * math.sin(a)
        if D(px, pz) < .12: continue
        h = alto * R.uniform(.65, 1.2)
        tri((px - .012, 0, pz), (px + .012, 0, pz), (px, h, pz), 0x4f8f3e)
        roda((px, h, pz), 5, .085, .052, .018, mul(cor, R.uniform(.92, 1.06)), a)
        miolo((px, h + .006, pz), .025, 0xffd86b if cor != 0xffd86b else 0xf59a3c, 3)
        folha((px, .02, pz), a, .14, .045, .5, 0x4f9e48)


def lavanda(x, z, cor=0x9f86e0):
    MAT[0] = VENTO
    for i in range(6):
        a = i * 2.39996 + z
        px, pz = x + .11 * math.cos(a), z + .11 * math.sin(a)
        h = R.uniform(.3, .55)
        tri((px - .01, 0, pz), (px + .01, 0, pz), (px, h, pz), 0x5a8a50)
        torno(px, h - .1, pz, [(0, 0), (.032, .05), (0, .19)], mul(cor, R.uniform(.9, 1.15)), 4)


def campanula_luz(x, z, cor):
    """flor mágica: haste curva com um sininho que brilha"""
    MAT[0] = 0.0
    for i in range(3):
        a = i * TAU / 3 + x
        p0 = (x, 0, z); p1 = J.rumo(p0, a, .08, .42 + .08 * i); p2 = J.rumo(p0, a, .24, .36 + .08 * i)
        talo(p0, p1, 0x3f7a4a, .012); talo(p1, p2, 0x3f7a4a, .009)
        torno(p2[0], p2[1] - .12, p2[2], [(.065, 0), (.045, .07), (0, .12)], cor, 6, LUZ)
        folha(p0, a, .24, .07, .55, 0x2f8a68)


def cogumelo(x, z, h, chapeu, brilha=False, pintas=True):
    MAT[0] = 0.0
    torno(x, 0, z, [(h * .2, 0), (h * .14, h * .78)], 0xfff1e0, 6, .4 if brilha else 0.0)
    torno(x, h * .7, z, [(0, .03 * h), (h * .62, 0), (h * .46, h * .28), (0, h * .46)], chapeu, 8, BRILHO if brilha else 0.0)
    if pintas:
        for k in range(4):
            a = k * TAU / 4 + x
            elip((x + h * .38 * math.cos(a), h * 1.03, z + h * .38 * math.sin(a)), h * .09, h * .05, h * .09, 0xfff8f0, 0, 4, 3, LUZ if brilha else 0.0)


def cogumelos(x, z, brilha):
    cor = R.choice((0x7fe3ff, 0xc9a6ff, 0x8dffd0)) if brilha else R.choice((0xe0556a, 0xf2884e, 0xd9a15c))
    for i in range(4):
        a = i * 2.39996 + x
        px, pz = x + .17 * i * .6 * math.cos(a), z + .17 * i * .6 * math.sin(a)
        if D(px, pz) > .15: cogumelo(px, pz, .3 - .05 * i, cor, brilha)


def rocha(x, z, r):
    MAT[0] = 0.0
    a = R.uniform(0, TAU)
    elip((x, r * .26, z), r, r * .7, r * .78, R.choice(J.PEDRAS), a, 8, 5, PEDRA)
    elip((x - r * .1, r * .7, z), r * .68, r * .3, r * .54, R.choice((0x5c8f45, 0x6a9c4a)), a, 7, 4, GRAMA)
    if r > .34: col(x, z, r * .72, r * .9)
    conta('pedras')


def tronco(x, z, a):
    for u in (-1.0, 0.0, 1.0):
        if D(x + u * math.cos(a), z + u * math.sin(a)) < .4: return False
    J.tronco_caido(x, z, a, R.uniform(1.8, 2.5))
    c = J.COL[-4:]
    for b in c: COL.append(b)
    del J.COL[-4:]
    conta('troncos caídos')
    return True


def toco(x, z):
    MAT[0] = 0.0
    torno(x, 0, z, [(.42, 0), (.3, .08), (.27, .4)], J.CASCA[0], 9)
    for i, (r, cor) in enumerate(((.27, 0xd2a878), (.19, 0xb8895a), (.11, 0xd2a878))):
        torno(x, .4 + i * .003, z, [(r, 0), (0, .001)], cor, 11)
    for i in range(5):
        a = i * TAU / 5 + x
        vara((x + .24 * math.cos(a), .18, z + .24 * math.sin(a)), J.rumo((x, 0, z), a, min(.6, D(x, z))), .06, J.CASCA[i % 3], 4)
    col(x, z, .3, .42)
    conta('tocos')


# ------------------------------------------------------------------ plantações
def cerca(cx, cz, ang, mw, ml):
    MAT[0] = 0.0
    c, s = math.cos(ang), math.sin(ang)
    q = lambda u, v: (cx + u * c - v * s, cz + u * s + v * c)
    cantos = [(-mw, -ml), (mw, -ml), (mw, ml), (-mw, ml)]
    for k in range(4):
        (u0, v0), (u1, v1) = cantos[k], cantos[(k + 1) % 4]
        n = max(2, int(math.hypot(u1 - u0, v1 - v0) / .8))
        ant = None
        for i in range(n + 1):
            u, v = u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * i / n
            if k == 2 and abs(u) < .8: ant = None; continue          # portão aberto
            x, z = q(u, v)
            if D(x, z) < .2: ant = None; continue
            vara((x, 0, z), (x, .55, z), .045, 0x8a6244, 5)
            torno(x, .55, z, [(.055, 0), (0, .08)], 0xd2a878, 5)
            if ant:
                for y in (.22, .42):
                    vara((ant[0], y, ant[1]), (x, y, z), .025, 0xa87c55, 4)
                col((x + ant[0]) / 2, (z + ant[1]) / 2, .14, .5)
            ant = (x, z)


def abobora(x, z, s):
    MAT[0] = 0.0
    for i in range(6):
        a = i * TAU / 6
        elip((x + .07 * s * math.cos(a), .15 * s, z + .07 * s * math.sin(a)), .14 * s, .15 * s, .12 * s, (0xf28c28, 0xe87a1e)[i % 2], a, 6, 4)
    vara((x, .27 * s, z), (x + .05 * s, .38 * s, z), .022 * s, 0x4f7a2e, 4)
    MAT[0] = VENTO
    for i in range(3):
        folha((x, .03, z), i * 2.1 + x, .34 * s, .14 * s, .25, 0x4a9a46)


def couve(x, z):
    MAT[0] = 0.0
    elip((x, .11, z), .11, .1, .11, 0xb9e58a, 0, 7, 4)
    MAT[0] = VENTO
    for i in range(7):
        folha((x, .03, z), i * TAU / 7 + z, .24, .11, .55, (0x5cab4c, 0x7cc25e)[i % 2])


def cenoura(x, z):
    MAT[0] = 0.0
    torno(x, 0, z, [(.035, 0), (.055, .06), (0, .075)], 0xf2872e, 6)
    MAT[0] = VENTO
    for i in range(5):
        folha((x, .06, z), i * TAU / 5 + x, .17, .032, 1.4, 0x52a843)


def girassol(x, z, ay):
    MAT[0] = VENTO
    h = R.uniform(1.0, 1.45)
    vara((x, 0, z), (x, h, z), .02, 0x5a8f3a, 4)
    for i in range(3):
        folha((x, h * (.25 + .2 * i), z), i * 2.3 + x, .26, .09, .25, 0x4f9e48)
    ux, uz = math.cos(ay), math.sin(ay)
    c = (x + ux * .05, h, z + uz * .05)
    def p(a, r, f=0.0):
        return (c[0] + ux * f - uz * r * math.cos(a), c[1] + r * math.sin(a), c[2] + uz * f + ux * r * math.cos(a))
    for i in range(11):
        a = i * TAU / 11
        tri(p(a - .24, .09), p(a, .26, .02), p(a + .24, .09), (0xffd23f, 0xffc21f)[i % 2], 0.0)
        tri(c, p(a - .3, .1, .02), p(a + .3, .1, .02), 0x6b4424, 0.0)


def trigo(x, z):
    MAT[0] = VENTO
    for i in range(6):
        a = i * 2.39996 + x
        px, pz = x + .12 * math.cos(a), z + .12 * math.sin(a)
        h = R.uniform(.5, .68)
        tri((px - .011, 0, pz), (px + .011, 0, pz), (px, h, pz), 0xc9b45a)
        torno(px, h - .04, pz, [(0, 0), (.028, .05), (0, .17)], 0xf2cf66, 4)


def milho(x, z):
    MAT[0] = VENTO
    h = R.uniform(.95, 1.25)
    vara((x, 0, z), (x, h, z), .022, 0x6a9c3a, 4)
    for i in range(6):
        folha((x, .15 + .15 * i, z), i * 2.4 + z, .4, .055, .35, (0x5cab4c, 0x78ba4a)[i % 2])
    for i in range(2):
        a = i * 3.1 + x
        torno(x + .06 * math.cos(a), .45 + .2 * i, z + .06 * math.sin(a), [(0, 0), (.04, .06), (0, .2)], 0xffd86b, 5)


def espantalho(x, z, a):
    MAT[0] = 0.0
    ux, uz = -math.sin(a), math.cos(a)
    vara((x, 0, z), (x, 1.45, z), .045, 0x8a6244, 5)
    vara((x - ux * .55, 1.12, z - uz * .55), (x + ux * .55, 1.12, z + uz * .55), .035, 0x8a6244, 4)
    torno(x, .6, z, [(.2, 0), (.15, .3), (.17, .58), (.05, .66)], 0x5b7fc4, 9)
    for s in (-1, 1):
        vara((x, 1.14, z), (x + ux * s * .42, 1.12, z + uz * s * .42), .07, 0xd9645a, 6)
        for k in range(5):
            tri((x + ux * s * .42, 1.14, z + uz * s * .42), (x + ux * s * .42, 1.08, z + uz * s * .42),
                (x + ux * s * (.56 + .02 * k), 1.0 + .06 * k, z + uz * s * (.56 + .02 * k)), 0xf2cf66)
    elip((x, 1.45, z), .16, .16, .16, 0xf1dcae, a, 9, 6)
    for s in (-1, 1):
        elip((x + math.cos(a) * .15 + ux * s * .055, 1.48, z + math.sin(a) * .15 + uz * s * .055), .022, .028, .022, 0x3a2b30, a, 5, 3)
    torno(x, 1.56, z, [(.3, 0), (.15, .03), (.11, .2), (0, .24)], 0xc99a4b, 11)
    col(x, z, .14, 1.6)


def cesta(x, z, cor):
    MAT[0] = 0.0
    torno(x, 0, z, [(.14, 0), (.22, .2), (.2, .21)], 0xb0814e, 9)
    for i in range(6):
        a = i * 2.39996
        elip((x + .1 * math.cos(a) * (i > 0), .2 + .03 * (i % 2), z + .1 * math.sin(a) * (i > 0)), .07, .065, .07, cor, a, 6, 4)
    col(x, z, .2, .3)


def plantacao(cx, cz, ang, mw, ml, tipos):
    """canteiros em fileiras sobre terra revirada, com cerca, espantalho e cestas"""
    c, s = math.cos(ang), math.sin(ang)
    q = lambda u, v: (cx + u * c - v * s, cz + u * s + v * c)
    n = len(tipos)
    for k, tipo in enumerate(tipos):
        v = -ml + .55 + (2 * ml - 1.1) * k / max(1, n - 1)
        em(NORMAL); MAT[0] = 0.0
        u = -mw + .3
        while u < mw - .5:
            a, b = q(u, v - .3), q(u + .4, v - .3); d, e = q(u, v + .3), q(u + .4, v + .3)
            if min(D(*a), D(*b), D(*d), D(*e)) > .15:
                m0, m1 = q(u, v), q(u + .4, v)
                for l, r_ in (((a, b), (m0, m1)), ((m0, m1), (d, e))):
                    ya = .03 if l[0] is a else .09
                    yb = .09 if l[0] is a else .03
                    quad((l[0][0], ya, l[0][1]), (l[1][0], ya, l[1][1]), (r_[1][0], yb, r_[1][1]), (r_[0][0], yb, r_[0][1]), mul(0x6e4a30, R.uniform(.9, 1.1)), 0.0)
            u += .4
        u = -mw + .55
        passo_u = {'abobora': .8, 'couve': .55, 'cenoura': .36, 'girassol': .5, 'trigo': .34, 'milho': .5, 'lavanda': .42, 'morango': .45}[tipo]
        while u < mw - .45:
            x, z = q(u + R.uniform(-.05, .05), v + R.uniform(-.06, .06))
            if D(x, z) > .35:
                em(NORMAL if tipo in ('abobora', 'girassol', 'milho') else DETALHE)
                if tipo == 'abobora': abobora(x, z, R.uniform(.8, 1.25))
                elif tipo == 'couve': couve(x, z)
                elif tipo == 'cenoura': cenoura(x, z)
                elif tipo == 'girassol': girassol(x, z, ang - PI / 2 + R.uniform(-.25, .25))
                elif tipo == 'trigo': trigo(x, z)
                elif tipo == 'milho': milho(x, z)
                elif tipo == 'lavanda': lavanda(x, z)
                else:
                    flores(x, z, 0xfffaf2, 2, .14)
                    for i in range(3):
                        elip((x + .09 * math.cos(i * 2.1), .06, z + .09 * math.sin(i * 2.1)), .03, .042, .03, 0xe5334f, 0, 5, 3)
                conta('mudas plantadas')
            u += passo_u
    em(NORMAL)
    cerca(cx, cz, ang, mw, ml)
    x, z = q(mw - .5, -ml + .35)
    if D(x, z) > .4: espantalho(x, z, ang + PI / 2)
    for k, cor in ((0, 0xf2872e), (1, 0xe5334f)):
        x, z = q(-.4 + k * .8 + 1.2, ml + .45)
        if D(x, z) > .35: cesta(x, z, cor)
    spot(BORBOLETA, cx, .9, cz, 0, 6)
    spot(COELHO, cx + 0, 0, cz, 0, min(mw, ml) * .7)      # um coelho beliscando a horta
    conta('plantações')


# ------------------------------------------------------------------ distribuição
def lugar(ax, az, raio, ocupados, folga_trilha=1.2, busca=11):
    """o melhor ponto perto de (ax, az) para uma clareira: longe da beira, da trilha e das outras"""
    melhor, nota = None, -1e9
    for i in range(-int(busca * 2), int(busca * 2) + 1):
        for j in range(-int(busca * 2), int(busca * 2) + 1):
            x, z = ax + i * .5, az + j * .5
            d = D(x, z)
            if d < 1.0: continue
            v = min(d, raio) + min(dt(x, z) - folga_trilha, raio) - .08 * math.hypot(x - ax, z - az)
            for ox, oz, orr in ocupados:
                g = math.hypot(x - ox, z - oz) - orr - raio
                if g < 0: v += g * 2
            if v > nota: nota, melhor = v, (x, z)
    return melhor


def poisson(passo_, aceita):
    pts, grade = [], {}
    cand = []
    nz, nx = MASK.shape
    z = -40.0
    while z < 80:
        x = -40.0
        while x < 80:
            px, pz = x + R.uniform(0, passo_ * .45), z + R.uniform(0, passo_ * .45)
            if D(px, pz) > 0: cand.append((px, pz))
            x += passo_ * .45
        z += passo_ * .45
    R.shuffle(cand)
    for x, z in cand:
        k = (int(x // passo_), int(z // passo_))
        if any(math.hypot(x - a, z - b) < passo_ for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grade.get((k[0] + i, k[1] + j), ())):
            continue
        if not aceita(x, z): continue
        grade.setdefault(k, []).append((x, z)); pts.append((x, z))
    return pts


def construir():
    em(NORMAL)
    MAT[0] = 0.0
    ocup = []          # (x, z, raio) das clareiras

    # 1) as duas árvores gigantes
    for (ax, az, cor, flor) in ((-19, 47, 0x4aa86a, 0xffe7a8), (61, 30, 0x8f7ad8, 0xf6e6ff)):
        x, z = lugar(ax, az, 3.6, ocup, 1.6)
        arvore_mae(x, z, cor, flor)
        disco(x, z, 3.4, .024, 0x4f9a46, GRAMA, 26, .12)
        for i in range(22):
            a = i * TAU / 22 + R.uniform(-.1, .1); d = R.uniform(1.9, 3.1)
            px, pz = x + d * math.cos(a), z + d * math.sin(a)
            if D(px, pz) < .3 or dt(px, pz) < .9: continue
            em(DETALHE)
            if i % 2: campanula_luz(px, pz, R.choice((0x8fe8ff, 0xd8b4ff, 0xffd9f0)))
            else: cogumelos(px, pz, True)
            em(NORMAL)
        ocup.append((x, z, 3.6))

    # 2) plantações (hortas com cerca)
    for ax, az, mw, ml, tipos in ((-23, 26, 3.4, 2.7, ('abobora', 'couve', 'cenoura', 'cenoura', 'morango', 'milho')),
                                  (55, 56, 3.8, 2.9, ('girassol', 'girassol', 'trigo', 'trigo', 'abobora', 'couve')),
                                  (58, -5, 3.2, 2.4, ('lavanda', 'lavanda', 'lavanda', 'morango', 'girassol')),
                                  (2, 70, 3.0, 2.0, ('milho', 'cenoura', 'couve', 'abobora'))):
        x, z = lugar(ax, az, 3.6, ocup, 1.0)
        ang = math.atan2(z - 27, x - 20) + PI / 2
        plantacao(x, z, ang, mw, ml, tipos)
        ocup.append((x, z, math.hypot(mw, ml) * .88))

    # 3) clareiras dos bichos
    for ax, az, r, o_que in ((-23, 63, 3.0, 'coelhos'), (48, 68, 3.0, 'veados'), (-26, 12, 2.6, 'cogumelos'),
                             (42, -17, 3.2, 'veados'), (70, 14, 2.8, 'coelhos'), (-6, 60, 2.6, 'raposa'),
                             (34, 71, 2.6, 'coelhos'), (66, 48, 2.6, 'cristais')):
        x, z = lugar(ax, az, r, ocup, .8)
        ocup.append((x, z, r))
        em(NORMAL); MAT[0] = 0.0
        disco(x, z, r * .98, .02, 0x7cbb55, GRAMA, 22, .12, 0x93cc62)
        raio = max(1.0, min(r * .75, D(x, z) - .3))
        if o_que == 'coelhos':
            for i in range(3): spot(COELHO, x, 0, z, i * 2.1, raio)
            toco(x + raio * .9, z)
        elif o_que == 'veados':
            spot(VEADO, x - .8, 0, z - .3, R.uniform(0, TAU), 1.0); spot(VEADO, x + .9, 0, z + .6, R.uniform(0, TAU), .72)
            col(x - .8, z - .3, .32, 1.2); col(x + .9, z + .6, .24, .9)
            spot(COELHO, x, 0, z, 1.0, raio)
        elif o_que == 'raposa':
            spot(RAPOSA, x, 0, z, R.uniform(0, TAU), raio)
        elif o_que == 'cristais':
            for i in range(7):
                a = i * TAU / 7; d = .5 + .9 * (i % 2)
                if D(x + d * math.cos(a), z + d * math.sin(a)) > .5:
                    J.cristais(x + d * math.cos(a), z + d * math.sin(a), R.uniform(1.0, 1.9)); MAT[0] = 0.0
            col(x, z, .7, .8)
            LUZES.append((x, .8, z))
        else:                                   # anel de cogumelos de fada
            for i in range(16):
                a = i * TAU / 16
                px, pz = x + raio * math.cos(a), z + raio * math.sin(a)
                if D(px, pz) > .2: cogumelo(px, pz, R.uniform(.22, .38), R.choice((0x7fe3ff, 0xc9a6ff, 0xff9fc8)), True)
            cogumelo(x, z, 1.15, 0xe0556a)
            col(x, z, .24, 1.0)
        for i in range(26):
            a = R.uniform(0, TAU); d = R.uniform(r * .65, r * 1.05)
            px, pz = x + d * math.cos(a), z + d * math.sin(a)
            if D(px, pz) > .25 and dt(px, pz) > .85:
                em(DETALHE)
                flores(px, pz, R.choice((0xfffaf2, 0xffb0cc, 0xffd86b, 0xc4a6f5)), 3, .2)
        em(NORMAL)
        spot(VAGALUMES, x, 1.1, z, 0, 16)
        spot(BORBOLETA, x, .8, z, 0, 4)

    def livre(x, z, folga=0.0):
        return all(math.hypot(x - a, z - b) > r + folga for a, b, r in ocup)

    # 4) trilha
    em(NORMAL)
    caminho_de_terra()
    postes = [(c[0] + .09, c[2] + .09) for c in COL if abs(c[4] - 1.5) < 1e-6]

    def longe_poste(x, z, d): return all(math.hypot(x - a, z - b) > d for a, b in postes)

    # 5) árvores: bosques por região, para ficar organizado
    def bosque(x, z):
        return math.sin(x * .13 + 1.3) + math.sin(z * .11 - .7) + math.sin((x + z) * .085 + 2.0)

    arvores = poisson(3.7, lambda x, z: D(x, z) > 1.15 and dt(x, z) > 2.0 and livre(x, z, .9) and longe_poste(x, z, 1.4))
    donos = 0
    donas = []
    for i, (x, z) in enumerate(arvores):
        em(NORMAL)
        b = bosque(x, z)
        coruja = (dt(x, z) < 3.6 and donos < 9 and all(math.hypot(x - a, z - c) > 13 for a, c in donas) and D(x, z) > 1.6)
        if coruja:
            frondosa(x, z, None, True); donos += 1; donas.append((x, z))
        elif R.random() < .14: frondosa(x, z, MAGICAS[int(abs(x * .09 + z * .07)) % 4])
        elif b < -.55: pinheiro(x, z)
        elif b > 1.05: betula(x, z)
        elif R.random() < .12: pinheiro(x, z)
        else: frondosa(x, z)
    # arvorezinhas na beirada, fechando o contorno
    for x, z in poisson(2.6, lambda x, z: .45 < D(x, z) < 1.15 and dt(x, z) > 1.5 and livre(x, z, .5)
                        and all(math.hypot(x - a, z - c) > 2.0 for a, c in arvores) and longe_poste(x, z, 1.0)):
        em(NORMAL)
        if R.random() < .55: pinheiro(x, z, R.uniform(1.3, 2.4))
        else: arbusto(x, z, R.uniform(.45, .62), R.choice((0xffb0cc, 0xfffaf2, 0xc4a6f5, None)))

    troncos_em = []
    def sem_tronco(x, z, d): return all(math.hypot(x - a, z - c) > d for a, c in arvores)

    # 6) troncos, tocos, pedras e arbustos
    meio = poisson(2.5, lambda x, z: D(x, z) > .6 and dt(x, z) > 1.35 and livre(x, z, .2) and sem_tronco(x, z, 1.25) and longe_poste(x, z, .8))
    for i, (x, z) in enumerate(meio):
        em(NORMAL)
        k = R.random()
        if k < .09 and D(x, z) > 1.3 and sem_tronco(x, z, 1.7) and len(troncos_em) < 26 and tronco(x, z, R.uniform(0, PI)):
            troncos_em.append((x, z))
        elif k < .16: toco(x, z)
        elif k < .30: rocha(x, z, R.uniform(.28, .55))
        elif k < .68: arbusto(x, z, R.uniform(.34, .55), R.choice((None, None, 0xffb0cc, 0xfffaf2, 0x9fb8ff, 0xffd86b)))
        else:
            em(DETALHE); samambaia(x, z, R.uniform(.9, 1.3))

    # 7) tapete: flores em manchas de cor, samambaias, capim, cogumelos
    def longe(x, z):
        return all(math.hypot(x - a, z - c) > .7 for a, c in meio) and all(math.hypot(x - a, z - c) > .45 for a, c in arvores)

    cores = (0xf792b4, 0xfffaf2, 0x9d7ade, 0xffd86b, 0x8fb4ff, 0xff8f7a)
    tapete = poisson(1.12, lambda x, z: D(x, z) > .18 and dt(x, z) > .92 and livre(x, z, -.2) and longe(x, z) and longe_poste(x, z, .4))
    for x, z in tapete:
        em(DETALHE)
        k = R.random()
        mancha = int((math.sin(x * .29 + z * .11) + math.sin(z * .23 - x * .17) + 2.2) * 2.1) % len(cores)
        if k < .30: flores(x, z, cores[mancha], 4, R.uniform(.22, .38))
        elif k < .50: capim(x, z)
        elif k < .66: samambaia(x, z, R.uniform(.55, .9))
        elif k < .72: lavanda(x, z, R.choice((0x9f86e0, 0x7fa8f0)))
        elif k < .76: cogumelos(x, z, True)
        elif k < .79: cogumelos(x, z, False)
        elif k < .815: campanula_luz(x, z, R.choice((0x8fe8ff, 0xd8b4ff, 0xfff0a8)))
        else: capim(x, z)
    # chão de floresta: manchas de musgo e folhas secas (visíveis de longe)
    for x, z in poisson(2.7, lambda x, z: D(x, z) > .5 and dt(x, z) > 1.3 and livre(x, z, 0)):
        em(NORMAL); MAT[0] = 0.0
        disco(x, z, min(R.uniform(.9, 1.6), D(x, z)), .012 + R.uniform(0, .006),
              R.choice((0x4f8f48, 0x5a9a44, 0x447f4c, 0x6fae4c)), GRAMA, 11, .22)
        for i in range(4):
            em(DETALHE)
            a = R.uniform(0, TAU); d = R.uniform(0, .9)
            px, pz = x + d * math.cos(a), z + d * math.sin(a)
            if D(px, pz) > .2:
                tri((px - .07, .03, pz), (px, .045, pz + .05), (px + .08, .03, pz - .02), R.choice((0xc98a4a, 0xd9a85a, 0xa9784a, 0xe0b46a)), 0.0)

    # 8) passarinhos, vagalumes e borboletas espalhados por toda a volta
    em(NORMAL)
    for t in TRILHAS:
        for i in range(10, len(t), 24):
            x, z = t[i]
            spot(VAGALUMES, x, 1.2, z, 0, 11)
            if (i // 24) % 2 == 0: spot(BORBOLETA, x, .9, z, 0, 3)
            if (i // 24) % 3 == 1: spot(PASSAROS, x, R.uniform(5.6, 7.6), z, R.uniform(0, TAU), R.uniform(3.5, 6.5))


CELULA = 9.0


def empacota(lista, detalhe, base):
    a = np.array(lista, '<f4')
    centro = a[:, :3].reshape(-1, 3, 3).mean(1)
    chave = np.floor(centro[:, 0] / CELULA).astype(int) * 1000 + np.floor(centro[:, 2] / CELULA).astype(int)
    ordem = np.argsort(chave, kind='stable')
    a = a.reshape(-1, 3, a.shape[1])[ordem].reshape(a.shape)
    _, inicio, quantos = np.unique(chave[ordem], return_index=True, return_counts=True)
    q = np.zeros((len(a), 20), np.uint8)
    q[:, :12] = a[:, :3].copy().view(np.uint8).reshape(len(a), 12)
    q[:, 12:15] = np.round(a[:, 3:6] * 127).astype(np.int8).view(np.uint8)
    q[:, 16:20] = np.clip(np.round(a[:, 6:10] * 255), 0, 255).astype(np.uint8)
    pedacos = []
    for i, n in zip(inicio, quantos):
        p = a[i * 3:(i + n) * 3, :3]
        pedacos.append(struct.pack('<6f3i', *p.min(0), *p.max(0), base + i * 3, n * 3, detalhe))
    return q.tobytes(), pedacos, len(a)


def salvar(pasta):
    """floresta.bin: int32 ncol, ncol x (x0,x1,z0,z1,teto); int32 npedaços x (6 f32 caixa, primeiro, quantos, detalhe);
    int32 nvert, vértices de 20 B; int32 nspots x (tipo,x,y,z,ang,par); int32 nluzes x (x,y,z)"""
    construir()
    v0, p0, n0 = empacota(NORMAL, 0, 0)
    v1, p1, n1 = empacota(DETALHE, 1, n0)
    with open(os.path.join(pasta, 'floresta.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(COL)))
        for c in COL: f.write(struct.pack('<5f', *c))
        f.write(struct.pack('<i', len(p0) + len(p1)))
        f.write(b''.join(p0 + p1))
        f.write(struct.pack('<i', n0 + n1))
        f.write(v0); f.write(v1)
        f.write(struct.pack('<i', len(SPOTS)))
        for s in SPOTS: f.write(struct.pack('<6f', *s))
        f.write(struct.pack('<i', len(LUZES)))
        for l in LUZES: f.write(struct.pack('<3f', *l))
    print('floresta: triângulos', n0 // 3, '+', n1 // 3, 'de detalhe | colisões', len(COL), '| pedaços', len(p0) + len(p1),
          '| bichos', len(SPOTS), '| luzes', len(LUZES))
    print(CONTA)


if __name__ == '__main__':
    salvar(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', '..', 'app', 'src', 'main', 'assets', 'g'))
