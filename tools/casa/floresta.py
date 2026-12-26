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
import pomar as P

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
NORMAL, DETALHE, LONGE = [], [], []          # vértices: o "detalhe" só é desenhado perto da câmera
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
    """não há mais caminhos no chão: nada precisa se afastar deles"""
    return 99.0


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


# ------------------------------------------------------------------ copas (mesmo estilo das cerejeiras da plataforma)
_ICO80 = (P.ICO_V, P.ICO_F)
_t = (1 + 5 ** .5) / 2
_ICO20 = ([P._unit(v) for v in ((-1, _t, 0), (1, _t, 0), (-1, -_t, 0), (1, -_t, 0), (0, -1, _t), (0, 1, _t),
                               (0, -1, -_t), (0, 1, -_t), (_t, 0, -1), (_t, 0, 1), (-_t, 0, -1), (-_t, 0, 1))],
          ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
           (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)))


class _M:
    def vert(self, p, cor, e, n):
        J.V.append((p[0], p[1], p[2], n[0], n[1], n[2], (cor >> 16 & 255) / 255, (cor >> 8 & 255) / 255, (cor & 255) / 255, e))


def _bolha(c, raio, fora, base, escura, clara, ico, corta=True):
    P.ICO_V, P.ICO_F = ico
    P._tufinho(_M(), R, c, raio, fora, base, escura, clara, COPA, corta)
    P.ICO_V, P.ICO_F = _ICO80


def copa_fofa(volumes, tons, denso=1.0):
    """volumes: (x, y, z, raio). Perto: tufos, florzinhas e cachinhos; longe: uma bolha leve por volume"""
    fundo, meio, claro = tons
    antes = J.V
    baixo = min(v[1] - v[3] for v in volumes); alto = max(v[1] + v[3] for v in volumes)

    def tom(h):
        t = (h - baixo) / max(.1, alto - baixo)
        return P._mistura(fundo, meio, t * 2) if t < .5 else P._mistura(meio, claro, (t - .5) * 1.5)
    for i, (x, y, z, r) in enumerate(volumes):
        em(LONGE)
        _bolha((x, y, z), r * .98, (0, .3, 0), tom(y), fundo, claro, _ICO20, False)
        em(DETALHE)
        _bolha((x, y, z), r * .72, (0, .3, 0), P._mistura(tom(y), fundo, .4), fundo, meio, _ICO20, False)
        n = int(7 * denso)
        for k in range(n):
            v = 1 - 1.75 * (k + .5) / n; h = math.sqrt(1 - v * v); a = k * 2.39996 + i * 1.3
            f = (h * math.cos(a), v, h * math.sin(a))
            q = (x + r * .76 * f[0], y + r * .66 * f[1], z + r * .76 * f[2])
            rr = r * R.uniform(.3, .42)
            _bolha(q, rr, f, tom(q[1] + R.uniform(-.25, .25)), fundo, claro, _ICO20)
            d = P._unit((f[0] + R.uniform(-.5, .5), f[1] + R.uniform(-.2, .7), f[2] + R.uniform(-.5, .5)))
            P._flor(_M(), tuple(q[j] + d[j] * rr * 1.1 for j in range(3)), d, R.uniform(.09, .14), P._mistura(fundo, 0xd9486f, .35),
                    0xfff6fa if R.random() < .45 else P._mistura(claro, 0xffffff, .2), R.uniform(0, 6.28), COPA)
        for k in range(1):                                        # cachinho pendurado
            a = i * 1.9 + k * PI + R.uniform(-.4, .4)
            px, ph, pz = x + r * .7 * math.cos(a), y - r * .55, z + r * .7 * math.sin(a)
            raio = r * .17
            for j in range(3):
                _bolha((px, ph, pz), raio, (math.cos(a), -.1, math.sin(a)), tom(ph + .8), meio, claro, _ICO20)
                ph -= raio * 1.15; raio *= .74
    J.V = antes


def petalas(x, z, raio, tons, n):
    antes = J.V
    em(DETALHE); MAT[0] = 0.0
    for _ in range(n):
        a, d = R.uniform(0, TAU), math.sqrt(R.random()) * raio
        px, pz = x + d * math.cos(a), z + d * math.sin(a)
        if D(px, pz) > .12:
            g = R.uniform(0, TAU); c, s_ = .08 * math.cos(g), .08 * math.sin(g)
            tri((px - c, .035, pz - s_), (px + s_ * .5, .04, pz - c * .5), (px + c, .045, pz + s_), R.choice(tons), 0.0)
    J.V = antes


# ------------------------------------------------------------------ modelos: a MESMA cerejeira da plataforma (pomar.arvores)
MODELOS, INST, _CHAVE = [], [], {}


class _Mp(_M):
    def __init__(s): s.v, s.raw = J.V, []


def _tubo(pts, rr, cor, n=10):
    n = min(n, 9); aneis = []
    for i, c in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        t = P._unit(tuple(b[k] - a[k] for k in range(3)))
        u = P._unit((-t[1], t[0], 0.0)) if abs(t[2]) < .99 else (1.0, 0.0, 0.0)
        w = (t[1] * u[2] - t[2] * u[1], t[2] * u[0] - t[0] * u[2], t[0] * u[1] - t[1] * u[0])
        aneis.append([tuple(c[k] + rr[i] * (u[k] * math.cos(j * TAU / n) + w[k] * math.sin(j * TAU / n)) for k in range(3)) for j in range(n)])
    for A, B in zip(aneis, aneis[1:]):
        for j in range(n): quad(A[j], A[(j + 1) % n], B[(j + 1) % n], B[j], (0x6f4a3e, 0x7d5647, 0x5f4034)[j % 3], 0.0)


def _bez(a, b, c, d, n=14):
    return [tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t ** 3 * d[k] for k in range(3))
            for t in (i / n for i in range(n + 1))]


def _geometria(s, c, nivel):
    J.V = []; MAT[0] = 0.0
    flor, arv, ico = P._flor, P.ARVORES, (P.ICO_V, P.ICO_F)
    if nivel == 1:                      # meia distância: mesma forma, tufos de 20 faces e metade das flores
        P.ICO_V, P.ICO_F = _ICO20

        k = [0]

        def meia(*a, **kw):
            k[0] += 1
            if k[0] % 2: flor(*a, **kw)
        P._flor = meia
    P.ARVORES = ((0.0, 0.0, s, c),)
    m = _Mp()
    P.arvores(m, None, 0.0, _tubo, _bez, None, lambda *a: None, lambda *a, **kw: None)
    P._flor, P.ARVORES = flor, arv
    P.ICO_V, P.ICO_F = ico
    return J.V + [tuple(v) for bloco in m.raw for v in bloco]


def _bolhas(volumes, tons):
    """bem longe: poucas bolhas por volume, com o mesmo contorno fofo"""
    J.V = []
    for i, (x, y, z, r) in enumerate(volumes):
        _bolha((x, y, z), r * .72, (0, .3, 0), tons[0], tons[0], tons[1], _ICO20, False)
        for k in range(7):
            v = 1 - 1.7 * (k + .5) / 7; h = math.sqrt(1 - v * v); a = k * 2.39996 + i
            f = (h * math.cos(a), v, h * math.sin(a))
            _bolha((x + r * .7 * f[0], y + r * .6 * f[1], z + r * .7 * f[2]), r * .46, f, tons[1], tons[0], tons[2], _ICO20)
    return J.V


def modelo(s, c):
    if (s, c) not in _CHAVE:
        antes = J.V
        estado = R.getstate()
        cy = 3.35 * s
        vol = [(0, cy + .95 * s, 0, .95 * s)] + [(1.05 * s * math.cos(i * TAU / 6), cy + s * (.2 if i % 2 else -.3),

                                                  1.05 * s * math.sin(i * TAU / 6), .8 * s) for i in range(6)]
        J.V = []; raizes_ = P.CASCA
        longe = _bolhas(vol, P.TONS[c])
        _tubo([(0, 0, 0), (0, 2.6 * s, 0)], [.28 * s, .14 * s], raizes_, 5)
        _CHAVE[(s, c)] = len(MODELOS)
        MODELOS.append((_geometria(s, c, 0), _geometria(s, c, 1), longe))
        R.setstate(estado); J.V = antes
    return _CHAVE[(s, c)]


def cerejeira(x, z, s=None, c=None, coruja=False):
    pequena = s is not None
    s = .55 if pequena else R.choice((.95, 1.1))
    c = int(abs(math.sin(x * .12 + 1) + math.sin(z * .1) + R.uniform(0, 1.3)) * 1.9) % 4
    INST.append((x, z, modelo(s, c), 2.6 * s, 5.6 * s))
    petalas(x, z, 1.9 * s, P.TONS[c], int(30 * s))
    if coruja:
        a = math.atan2(27 - z, 20 - x); em(NORMAL); MAT[0] = 0.0
        vara((x, 1.8 * s, z), J.rumo((x, 1.95, z), a, 1.0), .07, J.CASCA[1], 6)
        q = J.rumo((x, 2.0, z), a, .8)
        spot(CORUJA, q[0], 2.03, q[2], a, R.random()); conta('corujas')
    MAT[0] = 0.0
    col(x, z, .34 * s, 2.5 * s)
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
    tons = P.TONS[1 if x > 20 else 0]
    antes = J.V

    cor_ = 1 if x > 20 else 0
    vol = [(c[0] - x, c[1], c[2] - z, rr * 1.08) for c, rr in copas]
    vg = [(*v, cor_) for v in vol]
    estado = R.getstate()
    niveis = []
    for nivel in (0, 1):
        J.V = []; ico = (P.ICO_V, P.ICO_F); m = _Mp()
        if nivel: P.ICO_V, P.ICO_F = _ICO20
        P.copa_grande(m, vg, h - 1, h + 4)
        P.ICO_V, P.ICO_F = ico
        niveis.append(J.V)
    niveis.append(_bolhas(vol, P.TONS[cor_]))
    R.setstate(estado); J.V = antes
    MODELOS.append(tuple(niveis)); INST.append((x, z, len(MODELOS) - 1, 5.0, 9.0))
    petalas(x, z, 4.2, tons, 220)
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


# ------------------------------------------------------------------ clareira dos unicórnios (gramado de baixo, lado da escada)
CLAREIRA = (-16.0, 47.0, 8.5)
UNICORNIOS = ((-12.2, 52.0), (-17.5, 40.6))        # onde os dois vão ficar (e de onde se monta)
LAGO = (-11.6, 42.8, 2.5)


# v3: a árvore encantada é o centro. Regras: nenhuma camada de chão empilhada (piscava), nada solto
# parecendo peça quebrada, e tudo abaixo de 5 m fica fora da copa (que começa a ~5,6 m).
CRIS = (0x8fe8ff, 0xc9a6ff, 0xff9fd0)
SWAY, ORBE, CHAMA = 10 / 255, 232 / 255, 251 / 255          # animações do shader: galho ao vento, flutuar, tremular


def _cristais(x, z, alto, k, n=6, colide=True):
    """maciço preso numa base de rocha: um prisma grande e vários inclinados saindo dele"""
    MAT[0] = 0.0
    torno(x, 0, z, [(alto * .36, 0), (alto * .27, alto * .09), (0, alto * .14)], 0x7d7690, 8)
    torno(x, .02, z, [(alto * .1, 0), (alto * .14, alto * .2), (alto * .11, alto * .78), (0, alto)], CRIS[k % 3], 6, BRILHO)
    for i in range(n):
        t = i * TAU / n + k
        r, h = alto * .13, alto * (.3 + .09 * (i % 3))
        p = (x + r * math.cos(t), .03, z + r * math.sin(t))
        m = (p[0] + h * .34 * math.cos(t), h * .72, p[2] + h * .34 * math.sin(t))
        q = (p[0] + h * .48 * math.cos(t), h, p[2] + h * .48 * math.sin(t))
        cor = CRIS[(k + i % 2) % 3]
        torno_entre(p, m, alto * .055, alto * .07, cor, 6); torno_entre(m, q, alto * .07, .004, cor, 6)
        torno(q[0], q[1] - .03, q[2], [(0, 0), (.03, .03), (0, .06)], 0xffffff, 4, LUZ)
    if colide: col(x, z, alto * .24, alto * .8)


def _orbe(x, y, z, r, cor):
    torno(x, y - r, z, [(0, 0), (r * .8, r * .4), (r, r), (r * .8, r * 1.6), (0, 2 * r)], cor, 7, ORBE)


def arvore_encantada(x, z):
    """tronco de quatro troncos trançados, coração de cristal, cipós floridos que balançam e copa enorme"""
    em(NORMAL); MAT[0] = 0.0
    frente = 0.0                                             # +x: o lado do arco
    H = 6.2
    def fio(k, f):
        t = k * TAU / 4 + .8 + f * 3.6
        r = .95 - .6 * math.sin(f * PI * .62)
        return (x + r * math.cos(t), f * H, z + r * math.sin(t))
    torno(x, 0, z, [(.75, 0), (.55, 1.2), (.42, 3.0), (.5, H)], J.CASCA[2], 10)
    for k in range(4):
        for i in range(12):
            f, g = i / 12, (i + 1) / 12
            torno_entre(fio(k, f), fio(k, g), .5 - .3 * f, .5 - .3 * g, J.CASCA[k % 2], 8)
        for i in range(1, 30):                               # runas vivas subindo por dois dos fios
            if k % 2: continue
            f = i / 31
            p = fio(k, f); t = math.atan2(p[2] - z, p[0] - x); rr = .5 - .3 * f + .015
            torno(p[0] + rr * math.cos(t), p[1], p[2] + rr * math.sin(t), [(0, 0), (.045, .06), (0, .12)], CRIS[(i // 5) % 3], 4, LUZ)
    for i in range(9):                                       # raízes grossas que entram no chão
        a = i * TAU / 9 + .35
        p0 = J.rumo((x, 1.0, z), a, .65); p1 = J.rumo((x, .28, z), a + .12, 1.7); p2 = J.rumo((x, -.05, z), a - .05, 2.6 + .4 * (i % 2))
        torno_entre(p0, p1, .3, .17, J.CASCA[i % 2], 8); torno_entre(p1, p2, .17, .03, J.CASCA[(i + 1) % 2], 7)
    col(x, z, 1.15, H)
    # coração de cristal preso na frente do tronco, com aro de ouro
    hx = x + 1.12
    torno(hx, 1.25, z, [(0, 0), (.3, .5), (.24, 1.0), (0, 1.45)], 0x9ff4ff, 6, .72)
    ant = None
    for i in range(25):
        t = i * TAU / 24
        p = (hx - .06, 1.97 + .95 * math.sin(t), z + .55 * math.cos(t))
        if ant: torno_entre(ant, p, .07, .07, 0xf0c764, 6)
        ant = p
    for i in range(5):
        t = i * TAU / 5
        _orbe(hx + .35, 2.0 + .8 * math.sin(t), z + .75 * math.cos(t), .06, 0xfff1b8)
    # galhos e copa
    vol = [((0, 9.9, 0), 2.7, 1)]
    for i in range(8):
        a = i * TAU / 8 + .2; d = 3.7 if i % 2 == 0 else 3.1
        c = (d * math.cos(a), 7.3 + .9 * (i % 3) / 2 + (.5 if i % 2 else 0), d * math.sin(a))
        vol.append((c, 1.95 if i % 2 == 0 else 1.7, (0, 1)[i % 2]))
        meio = (x + 1.6 * math.cos(a), 6.1, z + 1.6 * math.sin(a))
        torno_entre((x, 4.8, z), meio, .3, .2, J.CASCA[1], 7); torno_entre(meio, (x + c[0], c[1], z + c[2]), .2, .08, J.CASCA[0], 6)
    antes = J.V
    vg = [(c[0], c[1], c[2], r * 1.08, k) for c, r, k in vol]
    estado = R.getstate(); niveis = []
    for nivel in (0, 1):
        J.V = []; ico = (P.ICO_V, P.ICO_F); m = _Mp()
        if nivel: P.ICO_V, P.ICO_F = _ICO20
        P.copa_grande(m, vg, H - 1, H + 5)
        P.ICO_V, P.ICO_F = ico
        niveis.append(J.V)
    niveis.append(_bolhas([v[:4] for v in vg], P.TONS[1]))
    R.setstate(estado); J.V = antes
    MODELOS.append(tuple(niveis)); INST.append((x, z, len(MODELOS) - 1, 6.0, 13.0))
    # cipós floridos (balançam) com uma gota de luz na ponta
    for i in range(64):
        a = i * 2.39996; d = 2.0 + 3.2 * math.sqrt((i + .5) / 64)
        px, pz = x + d * math.cos(a), z + d * math.sin(a)
        topo = 6.9; baixo = 3.3 + 1.5 * ((i * .618) % 1)
        cor = (0xffb6d9, 0xc9a6ff, 0x9fe8ff, 0xfff0fa)[i % 4]
        MAT[0] = SWAY; vara((px, topo, pz), (px, baixo, pz), .012, 0x6fae78, 3)
        y = baixo + .12; raio = .06
        while y < topo - .9:
            torno(px + .03 * math.sin(y * 9), y, pz, [(0, 0), (raio, raio), (0, raio * 1.8)], cor, 5, SWAY)
            y += .2; raio = min(.14, raio + .009)
        torno(px, baixo - .14, pz, [(0, 0), (.065, .07), (0, .17)], 0xfff1b8, 6, CHAMA)
    MAT[0] = 0.0
    # maciços e cogumelos entre as raízes
    for k, (g, d, alt) in enumerate(((55, 2.7, 1.5), (135, 2.9, 2.0), (215, 2.8, 1.7), (305, 2.7, 1.3))):
        a = math.radians(g); px, pz = x + d * math.cos(a), z + d * math.sin(a)
        if D(px, pz) > .6: _cristais(px, pz, alt, k)
    for i in range(14):
        a = i * TAU / 14 + .15; d = 2.1 + .55 * (i % 3)
        if abs(math.sin(a)) < .35 and math.cos(a) > 0: continue
        MAT[0] = 0.0; cogumelo(x + d * math.cos(a), z + d * math.sin(a), .25 + .14 * (i % 3), CRIS[i % 3], True)
    for i in range(90):                                      # orbes de luz flutuando
        a = i * 2.39996; d = 1.6 + 5.0 * ((i * .618) % 1)
        _orbe(x + d * math.cos(a), 1.3 + 3.6 * ((i * .414) % 1), z + d * math.sin(a), .035 + .035 * (i % 3 == 0), (0xfff1b8, 0x9fe8ff, 0xffc4e4)[i % 3])
    petalas(x, z, 6.0, P.TONS[1], 260); petalas(x, z, 6.0, P.TONS[0], 200)
    LUZES.append((hx + .6, 2.0, z))
    spot(VAGALUMES, x, 2.4, z, 0, 60); spot(BORBOLETA, x + 3, 1.3, z, 0, 14); spot(PASSAROS, x, 11.5, z, 0, 6.0)
    conta('árvores'); conta('árvores gigantes')


def clareira_unicornios(ocup):
    cx, cz, cr = CLAREIRA
    ocup.append((cx, cz, cr + 1.5))
    ocup.append((cx + cr + 2.6, cz, 3.4))
    for i in range(1, 6):
        x, z = cx - 2.4 * i - 3.0, cz + 2.4 * i + 3.0
        if D(x, z) > .3: ocup.append((x, z, 2.6))
    em(NORMAL); MAT[0] = 0.0
    disco(cx, cz, cr * .96, .02, 0x3f9a78, GRAMA, 64, .05, 0x8fe0ac)      # um único tapete de relva encantada
    lx, lz, lr = LAGO
    disco(lx, lz, lr, .06, 0x4fd6f0, .5, 36, .07, 0x35309a)
    for i in range(30):                                                   # margem de pedras
        a = i * TAU / 30
        torno(lx + (lr + .12) * math.cos(a), 0, lz + (lr + .12) * math.sin(a), [(.3, 0), (.24, .14 + .05 * (i % 3)), (0, .22 + .05 * (i % 3))],
              (0xbfb8ce, 0xd8d0e2, 0xa9a0bd)[i % 3], 7)
    for i in range(6):                                                    # lótus acesas
        a = i * 1.15 + .4; d = lr * (.25 + .11 * i)
        px, pz = lx + d * math.cos(a), lz + d * math.sin(a)
        roda((px, .085, pz), 9, .27, .12, .0, 0x3f9a62, a)
        for n_, comp, alt in ((8, .2, .12), (5, .12, .18)):
            roda((px, .11, pz), n_, comp, .07, alt, (0xffb0d8, 0xc9a6ff, 0xfffaf2)[i % 3], a)
        torno(px, .12, pz, [(0, 0), (.045, .05), (0, .11)], 0xfff1b8, 6, CHAMA)
    for i in range(16): _orbe(lx + 1.9 * math.cos(i * 2.4) * (.3 + .7 * (i % 4) / 3), .5 + .13 * i, lz + 1.9 * math.sin(i * 2.4) * (.3 + .7 * (i % 4) / 3), .045, CRIS[i % 3])
    LUZES.append((lx, .6, lz)); spot(VAGALUMES, lx, 1.0, lz, 0, 30); spot(BORBOLETA, lx, .9, lz, 0, 8)
    # o santuário de cada unicórnio: estrado de pedra com estrela e uma meia-lua de cristais atrás
    for k, (ux, uz) in enumerate(UNICORNIOS):
        MAT[0] = 0.0
        torno(ux, 0, uz, [(1.95, 0), (1.85, .09), (1.6, .11), (0, .11)], (0xe9def2, 0xdcecf6)[k], 28)
        ant = None
        for i in range(37):
            t = i * TAU / 36; p = (ux + 1.72 * math.cos(t), .13, uz + 1.72 * math.sin(t))
            if ant: torno_entre(ant, p, .04, .04, 0xf0c764, 5)
            ant = p
        for i in range(8):
            a = i * TAU / 8; L = 1.3 if i % 2 == 0 else .7
            tri((ux + L * math.cos(a), .135, uz + L * math.sin(a)), (ux + .26 * math.cos(a - 1.2), .135, uz + .26 * math.sin(a - 1.2)),
                (ux + .26 * math.cos(a + 1.2), .135, uz + .26 * math.sin(a + 1.2)), (0xffc4e4, 0x9fe8ff)[k], BRILHO)
        fora = math.atan2(uz - cz, ux - cx)
        for i in range(-2, 3):
            a = fora + i * .42
            px, pz = ux + 2.35 * math.cos(a), uz + 2.35 * math.sin(a)
            if D(px, pz) > .5 and dt(px, pz) > .9: _cristais(px, pz, 2.3 - .5 * abs(i), k + abs(i), 4)
        for i in range(10): _orbe(ux + 1.7 * math.cos(i * .63), .7 + .22 * i, uz + 1.7 * math.sin(i * .63), .05, (0xffc4e4, 0x9fe8ff)[k])
        spot(VAGALUMES, ux, 1.3, uz, 0, 20); LUZES.append((ux, 1.0, uz))
    # tapete de flores, fora do tronco, lago, santuários, caminho do arco e decolagem
    def vago(x, z, r=.3):
        a = math.atan2(z - cz, x - cx) % TAU; d = math.hypot(x - cx, z - cz)
        if D(x, z) < r + .25 or dt(x, z) < .9 or math.hypot(x + 19, z - 47) < 3.2: return False
        if math.hypot(x - lx, z - lz) < lr + .5 + r or (x > cx - 2 and abs(z - cz) < 1.1): return False
        if any(math.hypot(x - ux, z - uz) < 2.1 + r for ux, uz in UNICORNIOS): return False
        return not (d > 5 and 1.9 < a < 2.8)
    feitos = 0
    for i in range(900):
        a = i * 2.39996; r = cr * 1.02 * math.sqrt((i + .5) / 900)
        x, z = cx + r * math.cos(a), cz + r * math.sin(a)
        if not vago(x, z): continue
        em(DETALHE)
        if i % 7 == 0: campanula_luz(x, z, CRIS[i % 3])
        elif i % 7 == 1: lavanda(x, z, 0xb08cff)
        elif i % 23 == 2: cogumelos(x, z, True)
        else: flores(x, z, (0xff9fd0, 0xc9a6ff, 0x8fe8ff, 0xfffaf2)[i % 4], 5, .3)
        feitos += 1
        if feitos == 300: break
    em(NORMAL)
    for k, g in enumerate((35, 72, 190, 255, 335)):                       # cristais na borda
        a = math.radians(g); x, z = cx + 7.9 * math.cos(a), cz + 7.9 * math.sin(a)
        if vago(x, z, .5): _cristais(x, z, 1.5 + .4 * (k % 2), k)
    # arco florido na entrada
    MAT[0] = 0.0
    ax = cx + cr - .4
    arco = [(ax + .12 * math.sin(3 * PI * i / 14), 2.0 + 1.6 * math.sin(PI * i / 14), cz - 1.8 * math.cos(PI * i / 14)) for i in range(15)]
    for lado, p in ((-1, arco[0]), (1, arco[-1])):
        torno_entre((p[0], 0, p[2] + .25 * lado), p, .3, .17, J.CASCA[0], 9)
        col(p[0], p[2] + .15 * lado, .26, 2.4)
        _cristais(p[0] + .2, p[2] + .75 * lado, .9, 0 if lado < 0 else 1, 4, False)
    for p, q in zip(arco, arco[1:]):
        MAT[0] = 0.0; torno_entre(p, q, .15, .15, J.CASCA[1], 7)
    for i, p in enumerate(arco):
        tufo_copa(p, .36 + .09 * (i % 3), P.TONS[i % 2][1], P.TONS[i % 2][2], .7)
    for i in (3, 5, 7, 9, 11):
        x, y, z = arco[i]; MAT[0] = 0.0
        vara((x, y, z), (x, y - .5, z), .008, 0x4a3526, 3)
        torno(x, y - .76, z, [(0, 0), (.1, .09), (.1, .16), (0, .26)], 0xffe39a, 8, CHAMA)
    LUZES.append((ax, 2.6, cz))
    x = ax - 2.4; i = 0
    while x < ax + 6 and D(x, cz) > .35:
        MAT[0] = 0.0
        torno(x, 0, cz + .25 * math.sin(i * 1.7), [(.52, 0), (.46, .05), (0, .055)], (0xe4dbec, 0xd5cbe0)[i % 2], 9)
        x += 1.15; i += 1


def construir():
    em(NORMAL)
    MAT[0] = 0.0
    ocup = []          # (x, z, raio) das clareiras

    # 1) as duas árvores gigantes
    for (ax, az, cor, flor) in ((-19, 47, 0x4aa86a, 0xffe7a8), (61, 30, 0x8f7ad8, 0xf6e6ff)):
        x, z = lugar(ax, az, 3.6, ocup, 1.6)
        if ax < 0:
            arvore_encantada(x, z); ocup.append((x, z, 3.6)); clareira_unicornios(ocup); continue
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

    # 4) lanternas soltas entre as árvores
    em(NORMAL)
    postes = []
    for x, z in poisson(14.0, lambda x, z: D(x, z) > 1.0 and livre(x, z, .8))[:3]:
        a = R.uniform(0, TAU); em(NORMAL)
        poste_lanterna(x, z, math.cos(a), math.sin(a)); postes.append((x, z))

    def longe_poste(x, z, d): return all(math.hypot(x - a, z - b) > d for a, b in postes)

    # 5) árvores: bosques por região, para ficar organizado
    def bosque(x, z):
        return math.sin(x * .13 + 1.3) + math.sin(z * .11 - .7) + math.sin((x + z) * .085 + 2.0)

    arvores = poisson(4.8, lambda x, z: D(x, z) > 1.0 and livre(x, z, .7) and longe_poste(x, z, 1.2))
    donas = []
    for x, z in arvores:
        em(NORMAL)
        coruja = len(donas) < 9 and all(math.hypot(x - a, z - c) > 13 for a, c in donas) and D(x, z) > 1.6
        if coruja: donas.append((x, z))
        cerejeira(x, z, None, None, coruja)
    # cerejeirinhas e arbustos floridos na beirada, fechando o contorno
    for x, z in poisson(3.5, lambda x, z: .45 < D(x, z) < 1.0 and livre(x, z, .5)
                        and all(math.hypot(x - a, z - c) > 2.4 for a, c in arvores) and longe_poste(x, z, 1.0)):
        em(NORMAL)
        if R.random() < .35: cerejeira(x, z, R.uniform(.4, .52))
        else: arbusto(x, z, R.uniform(.45, .62), R.choice((0xffb0cc, 0xfffaf2, 0xc4a6f5)))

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
    tapete = poisson(1.05, lambda x, z: D(x, z) > .18 and dt(x, z) > .92 and livre(x, z, -.2) and longe(x, z) and longe_poste(x, z, .4))
    for x, z in tapete:
        em(DETALHE)
        k = R.random()
        mancha = int((math.sin(x * .29 + z * .11) + math.sin(z * .23 - x * .17) + 2.2) * 2.1) % len(cores)
        if k < .52:
            flores(x, z, cores[mancha], 5, R.uniform(.2, .36))
            for _ in range(3):                                    # florzinhas rasteiras
                px, pz = x + R.uniform(-.55, .55), z + R.uniform(-.55, .55)
                if D(px, pz) > .2: roda((px, .05, pz), 5, .075, .045, .012, R.choice((cores[mancha], 0xfffaf2)), R.uniform(0, TAU))
        elif k < .62: capim(x, z)
        elif k < .72: samambaia(x, z, R.uniform(.55, .9))
        elif k < .77: lavanda(x, z, R.choice((0x9f86e0, 0x7fa8f0)))
        elif k < .80: cogumelos(x, z, True)
        elif k < .82: cogumelos(x, z, False)
        elif k < .85: campanula_luz(x, z, R.choice((0x8fe8ff, 0xd8b4ff, 0xfff0a8)))
        else: capim(x, z)
    # chão de floresta: manchas de musgo e folhas secas (visíveis de longe)
    for x, z in poisson(2.7, lambda x, z: D(x, z) > .5 and dt(x, z) > 1.3 and livre(x, z, 0)):
        em(NORMAL); MAT[0] = 0.0
        disco(x, z, min(R.uniform(.9, 1.6), D(x, z)), .012 + R.uniform(0, .006),
              R.choice((0x6da84e, 0x72ae52, 0x68a250)), GRAMA, 18, .2)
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
    if not lista: return b'', [], 0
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
    v2, p2, n2 = empacota(LONGE, 2, n0 + n1)
    # perto e longe do mesmo quadrado usam a MESMA caixa, para trocar sem buraco
    cel = lambda p: tuple(int(v // CELULA) for v in ((p[0] + p[3]) / 2, (p[2] + p[5]) / 2))
    D1 = [list(struct.unpack('<6f3i', p)) for p in p1]; D2 = [list(struct.unpack('<6f3i', p)) for p in p2]
    caixa = {}
    for p in D1 + D2:
        k = cel(p); c = caixa.get(k, p[:6])
        caixa[k] = [min(c[i], p[i]) for i in range(3)] + [max(c[i], p[i]) for i in range(3, 6)]
    p1, p2 = ([struct.pack('<6f3i', *caixa[cel(p)], *p[6:]) for p in L] for L in (D1, D2))
    base = n0 + n1 + n2; vm = []; faixas = []
    for niveis in MODELOS:
        f = []
        for g in niveis:
            a = np.array(g, '<f4')
            q = np.zeros((len(a), 20), np.uint8)
            q[:, :12] = a[:, :3].copy().view(np.uint8).reshape(len(a), 12)
            q[:, 12:15] = np.round(a[:, 3:6] * 127).astype(np.int8).view(np.uint8)
            q[:, 16:20] = np.clip(np.round(a[:, 6:10] * 255), 0, 255).astype(np.uint8)
            vm.append(q.tobytes()); f += [base, len(a)]; base += len(a)
        faixas.append(f)
    vm = b''.join(vm)
    with open(os.path.join(pasta, 'floresta.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(COL)))
        for c in COL: f.write(struct.pack('<5f', *c))
        f.write(struct.pack('<i', len(p0) + len(p1) + len(p2)))
        f.write(b''.join(p0 + p1 + p2))
        f.write(struct.pack('<i', base))
        f.write(v0); f.write(v1); f.write(v2); f.write(vm)
        f.write(struct.pack('<i', len(SPOTS)))
        for s in SPOTS: f.write(struct.pack('<6f', *s))
        f.write(struct.pack('<i', len(LUZES)))
        for l in LUZES: f.write(struct.pack('<3f', *l))
        f.write(struct.pack('<i', len(faixas)))
        for x in faixas: f.write(struct.pack('<6i', *x))
        f.write(struct.pack('<i', len(INST)))
        for x, z, m, r, h in INST: f.write(struct.pack('<2fi2f', x, z, m, r, h))
    print('modelos', len(MODELOS), 'triângulos por nível', [[x[1] // 3, x[3] // 3, x[5] // 3] for x in faixas], '| árvores', len(INST))
    print('floresta: triângulos', n0 // 3, '+', n1 // 3, 'de detalhe +', n2 // 3, 'de longe | colisões', len(COL), '| pedaços', len(p0) + len(p1) + len(p2),
          '| bichos', len(SPOTS), '| luzes', len(LUZES))
    print(CONTA)


if __name__ == '__main__':
    salvar(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', '..', 'app', 'src', 'main', 'assets', 'g'))
