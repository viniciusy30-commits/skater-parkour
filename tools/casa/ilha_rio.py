# -*- coding: utf-8 -*-
"""v151: a Ilha do Rio.

Uma ilha de GRAMA atrás da plataforma da casa (lado norte), com um rio bonito que nasce numa cachoeira
(portal mágico no alto de um penhasco), corre pelo gramado, entra por um TÚNEL que atravessa a plataforma da casa
por baixo (do norte para o sul) e sai do outro lado num canal de pedra que deságua na lagoa da praça central.
Só o lado da casa: a plataforma da biblioteca não muda.

Tudo é gerado aqui (nada do que já existia é refeito); gen_casa.py chama construir(globals()) no fim, depois de
tudo. O chão andável vai para reino.PLATAFORMAS (assets/g/plataformas.bin): o que se vê é o que se pisa.
A água é só visual (rasa: dá para atravessar a pé), no mesmo shader das outras lagoas.
"""
import math
import random
import numpy as np

import ilha_nova as IN

PI = math.pi
RR = random.Random(1217)                      # sorteio próprio: o resto do mapa não muda
NP = np.random.default_rng(1217)

# códigos de material do shader (e)
RELVA, ROCHA, PEDRA, CASCA = .02, .03, .11, .094
FOLHA, VAG, CRIST = .071, .91, .85
POOL, FLUXO, ESPUMA, PORTAL, GOTA, NEVOA = .1, .2, .3, .4, .5, .6

WL = -.12            # nível da água da ilha
TOPO = -.03          # chão da ilha (3 cm abaixo da praça para não brigar com ela onde se encostam)
XT = 10.0            # eixo do túnel e do canal (x)
C0 = (4.0, -48.0)    # centro da ilha
LAG = (4.0, -63.0, 5.9, 1.0, 2.6)       # lagoa da cachoeira: cx, cz, raio, profundidade, suavidade
BED = .62            # profundidade do rio
PORT = dict(x=4.0, z=-69.0, y=11.4, r=3.1, bico=8.0)     # portal mágico e o bico de pedra por onde a água sai
QUEDA_Z = -64.6      # onde a cortina bate na lagoa

ZN_TUNEL = -26.6     # frente do portal norte
ZS_TUNEL = 19.4      # frente do portal sul
HT = 2.6             # meia largura do túnel
YT = 4.6             # altura do túnel
CANAL_FIM = 30.7     # z onde o canal despeja na lagoa da praça

# ------------------------------------------------------------------ utilidades
def suave(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)


def rgb(c):
    return ((c >> 16 & 255) / 255.0, (c >> 8 & 255) / 255.0, (c & 255) / 255.0)


def mulc(c, f):
    return (min(255, int((c >> 16 & 255) * f)) << 16) | (min(255, int((c >> 8 & 255) * f)) << 8) | min(255, int((c & 255) * f))


def mixc(a, b, t):
    return ((int((a >> 16 & 255) * (1 - t) + (b >> 16 & 255) * t) << 16) | (int((a >> 8 & 255) * (1 - t) + (b >> 8 & 255) * t) << 8)
            | int((a & 255) * (1 - t) + (b & 255) * t))


def emit(m, T, cols, e, subir=False):
    """triângulos numpy direto na camada: T (n,3,3); cols (n,3) rgb 0..1 ou (n,3,3) por vértice; e = material"""
    T = np.asarray(T, float).reshape(-1, 3, 3)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(n, axis=1)
    ok = l > 1e-9
    T = T[ok]; n = n[ok] / l[ok][:, None]
    cols = np.asarray(cols, float)
    if cols.ndim == 2 and cols.shape[0] != ok.shape[0]: cols = np.broadcast_to(cols, (ok.shape[0], 3))
    cols = cols[ok]
    if subir:
        inv = n[:, 1] < 0
        T[inv] = T[inv][:, [0, 2, 1]]; n[inv] = -n[inv]
        if cols.ndim == 3: cols[inv] = cols[inv][:, [0, 2, 1]]
    cv = cols if cols.ndim == 3 else np.repeat(cols[:, None, :], 3, 1)
    a = np.concatenate([T.reshape(-1, 3), np.repeat(n, 3, 0), cv.reshape(-1, 3), np.full((len(T) * 3, 1), float(e))], 1)
    m.raw.append(a.astype('<f4'))


def quad_np(m, a, b, c, d, col, e):
    emit(m, [(a, b, c), (a, c, d)], [rgb(col)] * 2 if isinstance(col, int) else [col] * 2, e)


def box_q(m, x0, x1, y0, y1, z0, z1, c, e=PEDRA, faces='all'):
    """caixa alinhada aos eixos feita de quads (sem rotação)"""
    P = lambda x, y, z: (x, y, z)
    for q in (((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)),
              ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)), ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)),
              ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0))):
        m.quad(*q, c, e)


# ------------------------------------------------------------------ o contorno da ilha
def _rb(th):
    a, b, e = 29.0, 27.0, 2.7
    c, s = abs(math.cos(th)), abs(math.sin(th))
    r = 1.0 / ((c / a) ** e + (s / b) ** e) ** (1 / e)
    return r * (1 + .06 * math.sin(3 * th + .4) + .045 * math.sin(5 * th + 1.7) + .025 * math.sin(8 * th + .9))


def _tabela(n=360):
    """raio por ângulo: a ilha termina na própria borda, ou entra 1,6 m por baixo da plataforma da casa / praça (fica encostada nelas)"""
    T = []
    for i in range(n):
        th = i * 2 * PI / n; rb = _rb(th); r = rb; rr = 2.0
        c, s = math.cos(th), math.sin(th)
        while rr < rb:
            if IN.nivel(C0[0] + rr * c, C0[1] + rr * s) >= 0:
                r = min(rb, rr + 1.6); break
            rr += .25
        T.append(r)
    return np.array(T)


TAB = _tabela()


def raio(th):
    th = np.asarray(th, float)
    u = (th % (2 * PI)) / (2 * PI) * len(TAB); i = np.floor(u).astype(int); f = u - i
    n = len(TAB)
    return TAB[i % n] * (1 - f) + TAB[(i + 1) % n] * f


def dentro(x, z, folga=0.0):
    dx, dz = np.asarray(x) - C0[0], np.asarray(z) - C0[1]
    return np.hypot(dx, dz) < raio(np.arctan2(dz, dx)) - folga


# ------------------------------------------------------------------ o rio
def _catmull(p, n=8):
    out = []; q = [p[0]] + list(p) + [p[-1]]
    for i in range(1, len(q) - 2):
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(.5 * ((2 * q[i][c]) + (-q[i - 1][c] + q[i + 1][c]) * t + (2 * q[i - 1][c] - 5 * q[i][c] + 4 * q[i + 1][c] - q[i + 2][c]) * t2
                                   + (-q[i - 1][c] + 3 * q[i][c] - 3 * q[i + 1][c] + q[i + 2][c]) * t3) for c in (0, 1)))
    out.append(p[-1]); return out


RIO_PTS = [(4.0, -59.0), (3.0, -54.5), (.8, -50.4), (1.6, -46.0), (5.4, -42.3), (9.3, -38.6), (11.3, -34.3), (10.5, -30.3), (XT, -27.2), (XT, -24.0), (XT, -20.0)]
RIO = _catmull(RIO_PTS)
_A = np.array(RIO[:-1]); _B = np.array(RIO[1:])
_L = np.hypot(*(_B - _A).T); _S0 = np.concatenate([[0], np.cumsum(_L)])[:-1]; S_FIM = float(_L.sum())


def _rio_dist(X, Z):
    """distância ao eixo do rio e posição (m desde o início) do ponto mais próximo"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    best = np.full(X.shape, 1e9); bs = np.zeros(X.shape)
    for (ax, az), (bx, bz), s0, l in zip(_A, _B, _S0, _L):
        dx, dz = bx - ax, bz - az
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / (dx * dx + dz * dz + 1e-12), 0, 1)
        d = np.hypot(X - ax - t * dx, Z - az - t * dz)
        m = d < best; best = np.where(m, d, best); bs = np.where(m, s0 + t * l, bs)
    return best, bs


def meia_largura(s):
    """o rio alarga um pouco antes de entrar no túnel (o vão é de 5,2 m)"""
    return 2.15 + .62 * suave((s - (S_FIM - 10.0)) / 6.0)


def leito(X, Z):
    """profundidade do chão (<= 0) em relação ao gramado: lagoa + rio"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    cx, cz, r, dep, soft = LAG
    lag = dep * suave((r - np.hypot(X - cx, Z - cz)) / soft)
    m, s = _rio_dist(X, Z)
    rio = BED * suave((meia_largura(s) - m) / 1.5)
    return -np.maximum(lag, rio)


def fluxo(X, Z):
    """direção da correnteza (x, z) em 0..1 para os canais r e g da água"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    m, s = _rio_dist(X, Z)
    idx = np.clip(np.searchsorted(_S0, s, side='right') - 1, 0, len(_A) - 1)
    d = (_B - _A)[idx]; d = d / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
    w = 1 - suave((m - 2.0) / 1.6)
    return .5 + .5 * d[:, 0] * w, .5 + .5 * d[:, 1] * w


# ------------------------------------------------------------------ chão de grama
def _cor_chao(X, Z, Y):
    n = np.sin(X * .23) * np.cos(Z * .19) + .6 * np.sin(X * .61 + Z * .47)
    t1 = np.clip(.5 + n * .35, 0, 1)[..., None]
    a = np.array(rgb(0x8cc24c)); b = np.array(rgb(0x6fae45)); c = np.array(rgb(0x5da046))
    verde = a * (1 - t1) + b * t1
    t2 = np.clip(np.maximum(0.0, np.sin(X * .09 + 1.3) * np.cos(Z * .08)) * .6, 0, 1)[..., None]
    verde = verde * (1 - t2) + c * t2
    # areia na margem e fundo azulado
    perto = np.minimum.reduce([leito(X + dx, Z + dz) for dx, dz in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1), (.8, .8), (-.8, -.8), (.8, -.8), (-.8, .8))])
    praia = np.where(perto < -.12, .85, np.where(perto < -.05, .5, 0.0))[..., None]
    areia = np.array(rgb(0xecd9a0))
    verde = verde * (1 - praia) + areia * praia
    fund = np.clip((-Y - .02) / .9, 0, 1)[..., None]
    sub = np.array(rgb(0xe6d9a6)) * (1 - np.minimum(1, fund * 3)) + np.array(rgb(0x7fb8b0)) * np.minimum(1, fund * 3)
    sub = sub * (1 - np.clip(fund - .35, 0, 1) / .65 * .8) + np.array(rgb(0x4f90b4)) * (np.clip(fund - .35, 0, 1) / .65 * .8)
    q = np.where(Y < -.02, 1.0, 0.0)[..., None]
    cor = sub * q + verde * (1 - q)
    return cor * (.97 + .06 * NP.random(cor.shape[:-1]))[..., None]


def chao(m):
    NS, NR = 360, 72
    th = np.arange(NS) * 2 * PI / NS
    Ri = raio(th)
    k = np.arange(NR + 1) / NR
    X = C0[0] + Ri[:, None] * k[None, :] * np.cos(th)[:, None]
    Z = C0[1] + Ri[:, None] * k[None, :] * np.sin(th)[:, None]
    Y = TOPO + leito(X, Z)
    i1 = (np.arange(NS) + 1) % NS
    P = lambda i, j: np.stack([X[i, j], Y[i, j], Z[i, j]], -1)
    ii, jj = np.meshgrid(np.arange(NS), np.arange(NR), indexing='ij')
    a, b, c, d = P(ii, jj), P(i1[ii], jj), P(i1[ii], jj + 1), P(ii, jj + 1)
    cx = (a[..., 0] + b[..., 0] + c[..., 0] + d[..., 0]) / 4; cz = (a[..., 2] + b[..., 2] + c[..., 2] + d[..., 2]) / 4
    cy = (a[..., 1] + b[..., 1] + c[..., 1] + d[..., 1]) / 4 - TOPO
    col = _cor_chao(cx, cz, cy)
    ok = ~((np.abs(cx - XT) < HT + .02) & (cz > ZN_TUNEL))          # dentro da boca do túnel o chão é o do próprio túnel
    T1 = np.stack([a, b, c], -2)[ok].reshape(-1, 3, 3); T2 = np.stack([a, c, d], -2)[ok].reshape(-1, 3, 3)
    col = col[ok]
    emit(m, T1, col.reshape(-1, 3), RELVA, True)
    emit(m, T2, (col * (.97 + .06 * NP.random(col.shape[:-1]))[..., None]).reshape(-1, 3), RELVA, True)


# ------------------------------------------------------------------ o corpo de terra e rocha por baixo
def corpo(m):
    FUNDO = 17.0
    NS = 180
    th = np.arange(NS) * 2 * PI / NS
    Ri = raio(th)
    an = [(1.0, 0, None, 0), (1.025, -.22, 0x6cc062, .01), (.995, -.5, 0x3f8844, .016), (.985, -1.1, 0x8a7a6a, .035), (.97, -2.0, 0x7a6a5c, .05),
          (.955, -3.1, 0x8f7a64, .06), (.93, -4.4, 0x75604e, .07), (.89, -FUNDO * .30, 0x84705c, .08), (.82, -FUNDO * .42, 0x6e5846, .09),
          (.72, -FUNDO * .54, 0x7d6852, .09), (.60, -FUNDO * .66, 0x64503e, .09), (.46, -FUNDO * .78, 0x594636, .08), (.30, -FUNDO * .88, 0x4e3e32, .07),
          (.15, -FUNDO * .95, 0x44362c, .05), (.03, -FUNDO, 0x3e322a, .02)]
    ant = None
    for k, y, cor, jit in an:
        s = k * (1 + NP.uniform(-jit, jit, NS))
        X = C0[0] + Ri * s * np.cos(th); Z = C0[1] + Ri * s * np.sin(th)
        Y = TOPO + y + NP.uniform(-jit, jit, NS) * 4
        anel = np.stack([X, Y, Z], -1)
        if ant is not None:
            j = (np.arange(NS) + 1) % NS
            f = NP.uniform(.8, 1.16, NS)[:, None]
            c1 = np.array(rgb(cor)) * f
            emit(m, np.stack([anel, anel[j], ant[j]], 1), c1, 0)
            emit(m, np.stack([anel, ant[j], ant], 1), c1 * .9, 0)
        ant = anel
    # franja de capim na borda, pedras encravadas, cipós e raízes
    for i in range(170):
        t = i * 2 * PI / 170; x = C0[0] + raio(t) * 1.02 * math.cos(t); z = C0[1] + raio(t) * 1.02 * math.sin(t)
        if IN.nivel(x, z) >= 0 or IN.nivel(x - 1.5 * math.cos(t), z - 1.5 * math.sin(t)) >= 0: continue
        x2 = C0[0] + raio(t + .03) * 1.02 * math.cos(t + .03); z2 = C0[1] + raio(t + .03) * 1.02 * math.sin(t + .03)
        h = RR.uniform(.25, .7)
        m.tri((x, TOPO - .12, z), (x2, TOPO - .12, z2), ((x + x2) / 2, TOPO - h, (z + z2) / 2), RR.choice([0x4c9a4a, 0x5cae54, 0x3f8844]))
    for i in range(40):
        t = RR.uniform(0, 2 * PI); k = RR.uniform(.9, .975); x = C0[0] + raio(t) * k * math.cos(t); z = C0[1] + raio(t) * k * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        m.bola(x, TOPO - RR.uniform(.8, 4.5), z, RR.uniform(.3, .95), RR.choice([0xa08070, 0x8a6858, 0x9a7a68, 0x7a6a72]), 0, 7, 4, .75)
    for i in range(34):
        t = RR.uniform(0, 2 * PI); x = C0[0] + raio(t) * 1.035 * math.cos(t); z = C0[1] + raio(t) * 1.035 * math.sin(t)
        if IN.nivel(x, z) >= 0 or IN.nivel(x - 2 * math.cos(t), z - 2 * math.sin(t)) >= 0: continue
        h = RR.uniform(.8, 3.0)
        for q in range(int(h / .22)):
            yy = TOPO - .2 - q * .22; dx = math.sin(q * .8 + t * 7) * .06
            m.caixa(x + dx, yy - .11, z, .035, .24, .035, 0x3f6a34)
            m.bola(x + dx + RR.uniform(-.09, .09), yy - .1, z + RR.uniform(-.09, .09), .075, RR.choice([0x58a850, 0x3f8a44, 0x78c060]), FOLHA, 5, 3, .5)
        if RR.random() < .4: m.bola(x, TOPO - h - .2, z, .09, RR.choice([0xff9ac0, 0xb090ff]), .4, 6, 4)
    for i in range(26):
        t = RR.uniform(0, 2 * PI); k = RR.uniform(.15, .6); x = C0[0] + raio(t) * k * math.cos(t); z = C0[1] + raio(t) * k * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        y = TOPO - FUNDO * (.95 - k * .75); h = RR.uniform(1, 2.6)
        m.torno(x, y, z, [(0, -h), (RR.uniform(.4, .9), 0), (0, .6)], RR.choice([0x6a4c3c, 0x5a4034, 0x7a5642]), 0, 7, jit=.2)
    # cristais azuis brilhando por baixo
    for i in range(14):
        t = i * 2 * PI / 14 + .2; x = C0[0] + raio(t) * .78 * math.cos(t); z = C0[1] + raio(t) * .78 * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        m.torno(x, TOPO - RR.uniform(4, 9), z, [(0, 0), (.34, -.65), (0, -RR.uniform(1.6, 3.0))], RR.choice([0x50e0ff, 0x70f0ff, 0x9af4ff]), CRIST, 6)


# ------------------------------------------------------------------ água
def agua_chao(A):
    """lagoa + rio: uma malha só, com a profundidade em cada vértice"""
    CEL = .3
    xs = np.arange(-4.0, 15.0, CEL); zs = np.arange(-71.0, -20.0, CEL)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    D = -leito(X, Z)
    D = np.where(dentro(X, Z, .2), D, 0.0)
    quads = []
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if max(D[i, j], D[i + 1, j], D[i + 1, j + 1], D[i, j + 1]) < .05: continue
            if (zs[j] + zs[j + 1]) / 2 > ZN_TUNEL - .2: continue            # daqui em diante a água é a do túnel
            quads.append((i, j))
    qi = np.array([q[0] for q in quads]); qj = np.array([q[1] for q in quads])
    cor = []
    for di, dj in ((0, 0), (0, 1), (1, 1), (0, 0), (1, 1), (1, 0)):
        i, j = qi + di, qj + dj
        x, z, d = X[i, j], Z[i, j], D[i, j]
        fx, fz = fluxo(x, z)
        imp = np.hypot(z - QUEDA_Z, np.maximum(0, np.abs(x - PORT['x']) - 4.3))
        cor.append(np.stack([x, np.full_like(x, WL), z, d, imp, np.zeros_like(x), fx, fz, np.zeros_like(x), np.full_like(x, POOL)], 1))
    n = len(qi)
    a = np.stack(cor, 1).reshape(-1, 10)
    A.raw.append(a.astype('<f4'))


def ponto(path, t):
    n = len(path) - 1; i = min(n - 1, int(t * n)); f = t * n - i
    p0, p1, p2, p3 = path[max(0, i - 1)], path[i], path[i + 1], path[min(n, i + 2)]
    return [.5 * (2 * p1[c] + (p2[c] - p0[c]) * f + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * f * f + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * f ** 3) for c in range(4)]


def queda(A, path, impactos, ns=30, nv=90, extra=0.0, tipo=FLUXO, larg=1.0, bojo_k=.2, v0=0.0, eixo=(0.0, 1.0)):
    """cortina d'água: path = (x, y, z, meia largura); a lâmina se abre para os lados (perpendicular ao eixo) e estufa para 'eixo'"""
    pts = [ponto(path, i / nv) for i in range(nv + 1)]
    vs = [v0]
    for a, b in zip(pts, pts[1:]): vs.append(vs[-1] + math.dist(a[:3], b[:3]))
    lx, lz = -eixo[1], eixo[0]
    def V(i, j):
        x, y, z, hw = pts[i]; s = j / ns * 2 - 1
        esp = max([0.0] + [1 - math.hypot(z - iz, y - iy) / 1.6 for iz, iy in impactos])
        bojo = (1 - s * s) * bojo_k
        d = extra + bojo
        return ((x + eixo[0] * d + s * hw * larg * lx, y + extra * .3, z + eixo[1] * d + s * hw * larg * lz), (s, vs[i], esp), hw * larg)
    for i in range(nv):
        for j in range(ns):
            q = [V(i, j), V(i, j + 1), V(i + 1, j + 1), V(i + 1, j)]
            for k in (0, 1, 2, 0, 2, 3):
                p, n, hw = q[k]
                A.vert(p, int(min(1, hw / 3) * 255) << 16, tipo, n)
    return vs[-1]


def gota(A, x, y, z, r):
    n = (RR.random(), RR.uniform(-.2, 1.1), RR.uniform(-.7, .7))
    P = [(x + r, y, z), (x - r, y, z), (x, y + r * 1.4, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
    for a, b, c in ((0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)):
        for k in (a, b, c): A.vert(P[k], 0xd8f4ff, GOTA, n)


def puff(A, x, y, z, r):
    fase = RR.random(); q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for k in (0, 1, 2, 0, 2, 3):
        a, b = q[k]; A.vert((x + a * r, y + b * r, z), 0xcfe8ff, NEVOA, (a, b, fase))


def cachoeira_agua(A):
    px, pz, py, pr, bico = PORT['x'], PORT['z'], PORT['y'], PORT['r'], PORT['bico']
    lip = bico + .55
    GRANDE = [(px, lip + .2, pz + .1, 2.0), (px, lip + .15, pz + .9, 2.35), (px, lip + .1, pz + 1.8, 2.7), (px, lip - .05, pz + 2.5, 3.05),
              (px, lip - .9, pz + 3.0, 3.35), (px, lip - 2.6, pz + 3.3, 3.6), (px, lip - 4.7, pz + 3.6, 3.85), (px, lip - 7.2, pz + 3.9, 4.05),
              (px, lip - 8.4, pz + 4.2, 4.2), (px, WL - .04, QUEDA_Z, 4.3)]
    BATE = [(QUEDA_Z, -.1)]
    queda(A, GRANDE, BATE, ns=56, nv=190)
    queda(A, GRANDE, BATE, ns=44, nv=170, extra=.2, tipo=ESPUMA, larg=.95)
    queda(A, GRANDE[2:], BATE, ns=36, nv=130, extra=-.16, larg=.93)
    # a água brotando dentro do portal
    TOPW = py - pr + 1.15
    for j in range(28):
        xa, xb = -2.1 + j * 4.2 / 28, -2.1 + (j + 1) * 4.2 / 28
        def topo(x): return (px + x, TOPW + .06 * math.cos(x * 3), pz + .12)
        def baixo(x): return (px + x, py - math.sqrt(max(0, pr * pr - x * x)) * .97, pz + .14)
        q = [(baixo(xa), xa / 2.1, 0), (baixo(xb), xb / 2.1, 0), (topo(xb), xb / 2.1, 1.4), (topo(xa), xa / 2.1, 1.4)]
        for k in (0, 1, 2, 0, 2, 3):
            p, u, v = q[k]; A.vert(p, int(2.1 / 3 * 255) << 16, FLUXO, (u, v, .35))
    # disco em redemoinho
    NA, NRr = 56, 9
    for j in range(NRr):
        for i in range(NA):
            def V(ii, jj):
                a = ii * 2 * PI / NA; r = jj / NRr
                return ((px + math.cos(a) * r * pr, py + math.sin(a) * r * pr, pz), (math.cos(a) * r, math.sin(a) * r, 0))
            q = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3): A.vert(q[k][0], 0, PORTAL, q[k][1])
    for _ in range(260): gota(A, px + RR.uniform(-4.6, 4.6), WL, QUEDA_Z + RR.uniform(-.4, .8), RR.uniform(.02, .07))
    for _ in range(90): gota(A, px + RR.uniform(-2.6, 2.6), lip - .3, pz + 2.6 + RR.uniform(-.2, .5), RR.uniform(.02, .045))
    for _ in range(46): puff(A, px + RR.uniform(-4.6, 4.6), WL + RR.uniform(.1, 1.7), QUEDA_Z + RR.uniform(-.5, 1.4), RR.uniform(.7, 1.4))
    for _ in range(8): puff(A, px + RR.uniform(-2.6, 2.6), lip - .5, pz + 2.7, RR.uniform(.5, .9))



# ------------------------------------------------------------------ penhasco, portal mágico e bico de pedra
ESTRATOS = [0x93a6ba, 0x9fb2c6, 0x8a9db2, 0xa8bacb, 0x98abc0, 0xa2b5c8]


def verde():
    return mixc(RR.choice([0x86c04a, 0x74b246, 0x92c850]), 0x5da046, RR.random() * .4)


def bloco(m, x, z, r, y0, y1, c, capa=None):
    """bloco hexagonal largo de pedra, topo chanfrado; capa = cor da grama no topo"""
    seg = 6; g = RR.uniform(0, 1.05)
    J = [RR.uniform(.94, 1.08) for _ in range(seg)]
    niveis = [(y0, 1.0), (y0 + (y1 - y0) * .55, RR.uniform(.98, 1.05)), (y1 - .32, .99), (y1, .8)]
    aneis = [[(x + math.cos(g + i * 2 * PI / seg) * r * k * J[i], y, z - math.sin(g + i * 2 * PI / seg) * r * k * J[i]) for i in range(seg)] for y, k in niveis]
    for n in range(len(aneis) - 1):
        a, b = aneis[n], aneis[n + 1]
        for i in range(seg):
            j = (i + 1) % seg; cor = mulc(c, RR.uniform(.9, 1.1))
            m.tri(a[i], a[j], b[j], cor, ROCHA); m.tri(a[i], b[j], b[i], mulc(cor, .94), ROCHA)
    top = aneis[-1]; cc = capa if capa is not None else mulc(c, 1.1)
    for i in range(seg): m.tri((x, y1 + .06, z), top[i], top[(i + 1) % seg], cc, ROCHA)



def penhasco(G):
    m = G['mundo']
    px, pz = PORT['x'], PORT['z']
    y0 = TOPO - .6
    # a massa de trás: sobe como uma montanha, mais alta atrás do portal
    for row, zc, rr in ((0, -71.2, 1.75), (1, -73.1, 1.85)):
        x = -16.0
        while x < 24.5:
            dx = x - px
            alto = 12.5 + 1.2 * math.sin(x * .7 + row) + 8.5 * math.exp(-(dx / 6.5) ** 2) - (1.4 if row else 0.0) - .16 * abs(dx)
            bloco(m, x + RR.uniform(-.2, .2), zc + RR.uniform(-.25, .25), RR.uniform(rr - .2, rr + .15), y0, alto, mulc(RR.choice(ESTRATOS), .92 - .05 * row), verde() if abs(dx) > 5 else None)
            x += 2.05
    # ombros: pedras que abraçam a lagoa dos dois lados, descendo para o gramado
    for s in (-1, 1):
        for i, d in enumerate((5.9, 7.6, 9.5, 11.5, 13.6, 15.8, 18.0)):
            h = max(2.2, 10.6 - i * 1.35 + RR.uniform(-.4, .4))
            z = -69.4 + i * .55
            bloco(m, px + s * d, z, RR.uniform(1.35, 1.7), y0, h, RR.choice(ESTRATOS), verde() if i > 1 else None)
            if i < 5: bloco(m, px + s * (d + 1.0), z - 1.6, RR.uniform(1.4, 1.8), y0, h + 1.4, mulc(RR.choice(ESTRATOS), .92), verde())
    # pedras redondas no pé do penhasco, de cada lado da lagoa
    for s in (-1, 1):
        for i in range(9):
            d = 6.6 + i * 1.5; z = -67.6 + i * .5 + RR.uniform(-.3, .3); rr = RR.uniform(.5, 1.0)
            bloco(m, px + s * d, z, rr, y0, rr * RR.uniform(1.0, 1.8), mulc(RR.choice(ESTRATOS), 1.02))
    # bico de pedra por onde o portal despeja
    b = PORT['bico']
    box_q(m, px - 3.0, px + 3.0, b - .5, b, -69.6, -66.1, 0x4f6a82, ROCHA)
    box_q(m, px - 2.5, px + 2.5, b - 1.6, b - .5, -69.6, -66.5, 0x436078, ROCHA)
    box_q(m, px - 2.0, px + 2.0, b - 3.1, b - 1.6, -69.6, -67.0, 0x3a566e, ROCHA)
    viga = G['viga']; cristal = G['cristal']
    for s in (-1, 1):
        viga(m, (px + s * 2.15, b + .45, -69.2), (px + s * 3.15, b + .2, -66.5), .5, .62, 0x436078, ROCHA)

        cristal(px + s * 3.25, b + .3, -66.6, .75, 0x70e0ff)
        cristal(px + s * 2.7, b + .2, -68.0, .5, 0xa8f0ff)


def portal(G):
    m = G['mundo']; bri = G['bri']; viga = G['viga']; cristal = G['cristal']
    px, pz, py, pr = PORT['x'], PORT['z'], PORT['y'], PORT['r']
    N = 30
    anel = lambda i, rr, dz=0.0: (px + math.cos(i * 2 * PI / N) * rr, py + math.sin(i * 2 * PI / N) * rr, pz + dz)
    for i in range(N):
        ang = (i + .5) * 2 * PI / N
        if abs(ang - 1.5 * PI) < .6: continue                             # embaixo fica a saída da água
        a, b = anel(i, pr + .28, -.05), anel(i + .92, pr + .28, -.05)
        viga(m, a, b, .96, .84, mulc(RR.choice([0x436078, 0x4f6a82, 0x3a566e]), RR.uniform(.92, 1.1)), ROCHA)
        viga(m, anel(i, pr - .02, -.36), anel(i + 1, pr - .02, -.36), .09, .11, 0x60e8ff, CRIST)    # fio de luz por dentro
        if i % 2 == 0:                                                     # runas
            x, y, z = anel(i + .46, pr + .3, -.46)
            c = 0x70f0ff if i % 4 == 0 else 0xb8f8ff
            m.quad((x, y + .19, z), (x - .1, y, z), (x, y - .19, z), (x + .1, y, z), c, CRIST)
            bri.leque((x, y, z - .02), (1, 0, 0), (0, 1, 0), .4, mulc(c, .35), 0, 10)
    for i in (1, 4, 7.5, 11, 14):                                          # pontas de cristal coroando o arco
        a = i * 2 * PI / N
        cristal(px + math.cos(a) * (pr + .95), py + math.sin(a) * (pr + .95), pz - .05, 1.4 if i == 7.5 else 1.0, 0x70e0ff if i == 7.5 else 0xa8f0ff)
    bri.leque((px, py, pz - .15), (1, 0, 0), (0, 1, 0), 7.0, 0x0e3a5a, 0, 40)
    bri.leque((px, py, pz - .2), (1, 0, 0), (0, 1, 0), 4.6, 0x14507a, 0, 40)
    for i in range(44):                                                    # estilhaços flutuando em volta
        a = RR.uniform(-.2, PI + .2); rr = pr + RR.uniform(1.1, 2.4)
        x, y, z = px + math.cos(a) * rr, py + math.sin(a) * rr * 1.1, pz - RR.uniform(.1, 1.0)
        h = RR.uniform(.1, .26); c = RR.choice([0x80f0ff, 0xb8f8ff, 0x60d8ff])
        m.torno(x, y, z, [(0, -h), (h * .45, 0), (0, h)], c, VAG, 5)
        bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), h * 2.6, mulc(c, .25), 0, 8, VAG)
    # arco-íris suave na névoa (aditivo)

    cores = [0xff3030, 0xffa030, 0xffe040, 0x50e050, 0x40b0ff, 0x6050ff, 0xb050e0]
    for bi, c in enumerate(cores):
        r0 = 5.8 + bi * .18; r1 = r0 + .18; cc = mulc(c, .09)
        for s_ in range(40):
            a0 = .08 * PI + s_ * .84 * PI / 40; a1 = a0 + .84 * PI / 40
            q = lambda r, a: (px + r * math.cos(a) * 1.0 - 3.2, WL + r * math.sin(a), QUEDA_Z + 3.4)
            bri.quad(q(r0, a0), q(r1, a0), q(r1, a1), q(r0, a1), cc, 1)


# ------------------------------------------------------------------ túnel e portais (norte e sul)
def arco(x):
    """altura do vão em x (relativo ao eixo): reto até 2,0 e meio círculo de raio 2,6 por cima"""
    a = abs(x)
    return 2.0 + math.sqrt(max(0.0, HT * HT - a * a)) if a < HT else 2.0


def _yf(z):                      # chão do túnel: sobe do leito do rio (norte) até o nível da praça (sul), e fica reto nos últimos metros
    t = min(1.0, max(0.0, (z - ZN_TUNEL) / (15.0 - ZN_TUNEL)))
    return -.65 + .67 * t


def _yw(z):                      # água dentro do túnel (sobe de leve até a altura da água do canal)
    return WL + (z - ZN_TUNEL) / (ZS_TUNEL - ZN_TUNEL) * .22


PEDRAS = (0x838989, 0x808687, 0x878d8e, 0x7d8385, 0x8a9091, 0x929a9c)


def boca(G, zf, sgn, ybase):
    """portal de pedra na face da plataforma: zf = face de fora, sgn = -1 (norte, fora é -z) ou +1 (sul, fora é +z)"""
    m = G['mundo']; viga = G['viga']
    zb = zf - sgn * 1.2                      # fundo da placa (para dentro)
    W = 4.3; top = 5.5

    xs = np.arange(-W, W + 1e-6, .2)
    for xa, xb in zip(xs, xs[1:]):
        xm = (xa + xb) / 2; ar = arco(xm) if abs(xm) < HT else None
        yb = ar if ar is not None else ybase - .9
        # fiadas de pedra
        y = yb
        while y < top - 1e-6:
            yn = min(top, (math.floor((y - ybase) / .62) + 1) * .62 + ybase) if y >= ybase else min(top, y + .62)
            if yn - y < .05: yn = min(top, y + .62)
            c = mulc(PEDRAS[int(abs(xm * 5 + y * 3)) % len(PEDRAS)], .9 + .12 * ((int(xm * 5) + int(y * 1.6)) % 3) / 2)
            m.quad((XT + xa, y, zf), (XT + xb, y, zf), (XT + xb, yn, zf), (XT + xa, yn, zf), c, PEDRA) if sgn > 0 else \
                m.quad((XT + xb, y, zf), (XT + xa, y, zf), (XT + xa, yn, zf), (XT + xb, yn, zf), c, PEDRA)
            y = yn
        # fundo do vão (a parte de baixo do arco, vista de dentro) e topo da placa
        if ar is not None:
            m.quad((XT + xa, arco(xa), zf), (XT + xb, arco(xb), zf), (XT + xb, arco(xb), zb), (XT + xa, arco(xa), zb), 0x6b7378, PEDRA)
        m.quad((XT + xa, top, zf), (XT + xb, top, zf), (XT + xb, top, zb), (XT + xa, top, zb), 0x9aa2a4, PEDRA)
    for s in (-1, 1):
        # jambas (lados do vão) e laterais da placa
        m.quad((XT + s * HT, ybase, zf), (XT + s * HT, ybase, zb), (XT + s * HT, 2.0, zb), (XT + s * HT, 2.0, zf), 0x6b7378, PEDRA)
        m.quad((XT + s * W, ybase - .9, zf), (XT + s * W, ybase - .9, zb), (XT + s * W, top, zb), (XT + s * W, top, zf), 0x7d8385, PEDRA)
    # aduelas do arco (blocos saindo da face) e pedra-chave
    n = 11
    for k in range(n):
        t = PI * (k + .5) / n; r = HT + .52
        cx, cy = XT + math.cos(t) * r, 2.0 + math.sin(t) * r
        tx, ty = -math.sin(t), math.cos(t); L = PI * r / n * .5 - .02
        zc = zf + sgn * .36
        viga(m, (cx - tx * L, cy - ty * L, zc), (cx + tx * L, cy + ty * L, zc), 1.1, .95, mulc(PEDRAS[k % len(PEDRAS)], 1.05), PEDRA)
    viga(m, (XT - .5, 2.0 + HT + .55, zf + sgn * .5), (XT + .5, 2.0 + HT + .55, zf + sgn * .5), 1.3, 1.15, 0xb4bcbe, PEDRA)
    # cornija e pilares laterais salientes
    m.caixa(XT, top + .14, zf + sgn * .25, 2 * W + .9, .28, 1.9, 0xa0a8aa, PEDRA)

    for s in (-1, 1):
        m.caixa(XT + s * (W - .35), (ybase - .9 + top) / 2, zf + sgn * .55, .7, top - ybase + .9, 1.0, 0x8a9294, PEDRA)
        m.caixa(XT + s * (W - .35), top + .45, zf + sgn * .55, .9, .3, 1.2, 0xa8b0b2, PEDRA)
        IN._lanterna(m, XT + s * (W - .35), top + .6, zf + sgn * .55)
    # grade de ferro no vão: barras finas, vê-se o túnel escuro por trás
    zg = zf - sgn * .35
    k = -HT + .3
    while k < HT - .2:
        h = arco(k) - .08
        m.caixa(XT + k, (ybase + h) / 2, zg, .06, h - ybase, .06, 0x2c3138, 0)
        k += .42
    for yy in (ybase + .5, ybase + 1.6, 3.0):
        m.caixa(XT, yy, zg, 2 * HT, .07, .07, 0x2c3138, 0)


def tunel(G):
    m = G['mundo']; cristal = G['cristal']; bri = G['bri']; agua = G['agua']
    z0, z1 = ZN_TUNEL + .01, ZS_TUNEL - .01
    cor_p, cor_t, cor_c = 0x3b4658, 0x343e4e, 0x2e3744
    passos = np.linspace(z0, z1, int((z1 - z0) / 4.0) + 1)
    for a, b in zip(passos, passos[1:]):
        # paredes, teto, chão (a rampa sobe 0,6 m do norte para o sul)
        for s in (-1, 1):
            x = XT + s * HT
            q = [(x, _yf(a), a), (x, _yf(b), b), (x, YT, b), (x, YT, a)]
            m.quad(*q, cor_p, ROCHA)
        m.quad((XT - HT, YT, a), (XT + HT, YT, a), (XT + HT, YT, b), (XT - HT, YT, b), cor_t, ROCHA)
        m.quad((XT - HT, _yf(a), a), (XT + HT, _yf(a), a), (XT + HT, _yf(b), b), (XT - HT, _yf(b), b), cor_c, ROCHA)
    # nervuras de pedra a cada 5 m, com pilaretes e viga no teto
    z = z0 + 2.5
    while z < z1 - 1.5:
        for s in (-1, 1):

            m.caixa(XT + s * (HT - .18), (_yf(z) + YT) / 2, z, .36, YT - _yf(z), .7, 0x56627a, ROCHA)
        m.caixa(XT, YT - .2, z, 2 * HT, .4, .7, 0x56627a, ROCHA)
        z += 5.0
    # cristais que acendem o túnel
    cores = (0x50e0ff, 0x70f0ff, 0x9af4ff, 0x60ffd8)
    for i, z in enumerate(np.arange(z0 + 4.0, z1 - 3.0, 4.5)):
        for s in (-1, 1):
            if (i + (s > 0)) % 2: continue
            c = cores[(i + (s > 0)) % 4]; h = RR.uniform(.5, 1.0)
            cristal(XT + s * (HT - .45), _yf(z) + .05, z, h, c)
            bri.leque((XT + s * (HT - 1.4), _yf(z) + .25, z), (0, 0, 1), (1, 0, 0), 1.8, mulc(c, .14), 0, 14)
    # água do túnel: uma faixa que sobe de leve até a saída
    for a, b in zip(passos, passos[1:]):
        for (za, zb) in ((a, b),):
            for k in (0, 1, 2, 0, 2, 3):
                pass
        q = [(XT - HT, _yw(a), a), (XT + HT, _yw(a), a), (XT + HT, _yw(b), b), (XT - HT, _yw(b), b)]
        for k in (0, 1, 2, 0, 2, 3):
            x, y, z = q[k]
            d = .5 + .0 * x
            agua.vert((x, y, z), (int(.5 * 255) << 16) | (int(1.0 * 255) << 8), POOL, (d, 99.0, 0))


# ------------------------------------------------------------------ canal de pedra no lado sul
def canal_pts():
    pts = []
    z = ZS_TUNEL
    while z <= CANAL_FIM + 1e-6:
        f = float(suave((z - ZS_TUNEL - 1.5) / 5.0))
        pts.append((XT + .9 * math.sin((z - ZS_TUNEL) * .36) * f, z))
        z += .5
    return pts



def canal(G):
    m = G['mundo']; agua = G['agua']
    P = canal_pts()
    def hw(z): return 2.6 - .35 * float(suave((z - ZS_TUNEL - 2.0) / 4.0))
    Y0, YC = .02, .36
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        a, b = hw(z0), hw(z1)
        # leito escuro de pedra
        m.quad((x0 - a, Y0, z0), (x0 + a, Y0, z0), (x1 + b, Y0, z1), (x1 - b, Y0, z1), 0x4c6070, PEDRA)
        for s in (-1, 1):
            w0, w1 = a, b; e = .42
            xi0, xi1 = x0 + s * w0, x1 + s * w1; xo0, xo1 = x0 + s * (w0 + e), x1 + s * (w1 + e)
            c = PEDRAS[int(abs(z0) * 2) % len(PEDRAS)]
            m.quad((xi0, Y0, z0), (xi1, Y0, z1), (xi1, YC, z1), (xi0, YC, z0), mulc(c, .85), PEDRA)      # lado de dentro
            m.quad((xo0, YC, z0), (xo1, YC, z1), (xi1, YC, z1), (xi0, YC, z0), mulc(c, 1.12), PEDRA)     # topo
            m.quad((xo0, 0.0, z0), (xo1, 0.0, z1), (xo1, YC, z1), (xo0, YC, z0), mulc(c, .9), PEDRA)     # lado de fora
    # água do canal, rasa, com a correnteza para o sul
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        a, b = hw(z0) - .05, hw(z1) - .05
        q = [(x0 - a, z0), (x0 + a, z0), (x1 + b, z1), (x1 - b, z1)]
        for k in (0, 1, 2, 0, 2, 3):
            x, z = q[k]
            agua.vert((x, .1, z), (int(.5 * 255) << 16) | (int(1.0 * 255) << 8), POOL, (.55, 99.0, 0))
    # ponta do canal: um degrau de pedra e uma cortininha caindo na lagoa
    xe, ze = P[-1]
    m.caixa(xe, YC / 2, ze + .25, 2 * hw(ze) + 1.0, YC, .5, 0x929a9c, PEDRA)
    A = agua
    queda(A, [(xe, .1, ze - .1, hw(ze) - .1), (xe, .02, ze + .4, hw(ze) - .1), (xe, -.14, ze + .75, hw(ze) - .05)], [(ze + .8, -.12)], ns=18, nv=8, tipo=FLUXO)
    for _ in range(26): gota(A, xe + RR.uniform(-2.0, 2.0), -.1, ze + RR.uniform(.7, 1.1), RR.uniform(.02, .05))
    for _ in range(5): puff(A, xe + RR.uniform(-1.8, 1.8), RR.uniform(.1, .5), ze + 1.0, RR.uniform(.35, .6))



# ------------------------------------------------------------------ vegetação e detalhes da ilha
def _longe_da_agua(x, z, folga=2.2):
    return float(leito(x, z)) > -.001 and all(float(leito(x + dx, z + dz)) > -.001 for dx, dz in
                                              ((folga, 0), (-folga, 0), (0, folga), (0, -folga), (folga * .7, folga * .7), (-folga * .7, -folga * .7)))


def _livre(x, z):
    """ponto de gramado onde pode crescer algo: dentro da ilha, longe da água, do penhasco, do corredor do túnel e da beira da plataforma"""
    if not dentro(x, z, 3.0): return False
    if z < -66.0: return False
    if IN.nivel(x, z) >= 0 or IN.nivel(x, z + 3.0) >= 0 or IN.nivel(x + 2.5, z) >= 0 or IN.nivel(x - 2.5, z) >= 0: return False
    if abs(x - XT) < 5.2 and z > -34.0: return False
    return _longe_da_agua(x, z)


def arvore_ilha(G, x, z, k=1.0, rosa=False):
    m = G['mundo']
    h = RR.uniform(2.2, 3.0) * k
    m.torno(x, TOPO - .1, z, [(.34 * k, 0), (.22 * k, h * .55), (.16 * k, h)], 0x7a5a3e, CASCA, 7, jit=.08)
    base = TOPO + h * .85
    cores = (0xff9ec4, 0xffb6d2, 0xf07eae) if rosa else (0x58a850, 0x6cbc58, 0x4a9a4a)
    for q in range(4):
        a = q * PI / 2 + RR.uniform(-.4, .4); d = RR.uniform(.5, 1.1) * k
        m.bola(x + math.cos(a) * d, base + RR.uniform(-.1, .7) * k, z + math.sin(a) * d, RR.uniform(1.0, 1.45) * k, RR.choice(cores), FOLHA, 8, 5, .8)
    m.bola(x, base + 1.1 * k, z, 1.55 * k, RR.choice(cores), FOLHA, 9, 6, .8)
    G['col_ext'](x, z, .38 * k)


def vegetacao(G):

    m = G['mundo']
    feitas = 0; pos = []
    for _ in range(900):
        x = RR.uniform(-24, 32); z = RR.uniform(-66, -22)
        if not _livre(x, z): continue
        if any(math.hypot(x - a, z - b) < 5.2 for a, b in pos): continue
        pos.append((x, z)); arvore_ilha(G, x, z, RR.uniform(.85, 1.25), rosa=(feitas % 4 == 1)); feitas += 1
        if feitas >= 18: break
    # flores e tufos de capim espalhados
    for _ in range(420):
        x = RR.uniform(-26, 34); z = RR.uniform(-66, -22)
        if not _livre(x, z) or any(math.hypot(x - a, z - b) < 1.0 for a, b in pos): continue
        c = RR.choice([0xfff0a0, 0xffffff, 0xff9ac0, 0xc0a0ff, 0xffc070])
        m.caixa(x, TOPO + .12, z, .02, .24, .02, 0x4f9a44)
        m.bola(x, TOPO + .27, z, .07, c, .4, 6, 4)
    for _ in range(260):
        x = RR.uniform(-26, 34); z = RR.uniform(-66, -22)
        if not _livre(x, z, ) : continue
        h = RR.uniform(.25, .5); a = RR.uniform(0, PI)
        for q in range(3):
            aa = a + q * 1.05
            m.tri((x - math.cos(aa) * .06, TOPO, z - math.sin(aa) * .06), (x + math.cos(aa) * .06, TOPO, z + math.sin(aa) * .06),
                  (x + math.cos(aa + .6) * .05, TOPO + h, z + math.sin(aa + .6) * .05), RR.choice([0x5fb04a, 0x7ac45a, 0x4c9a44]), 0)
    # juncos e pedrinhas na beira do rio
    for s in np.arange(0, S_FIM - 4.0, 1.7):
        i = min(len(RIO) - 2, int(s / (S_FIM / (len(RIO) - 1))))
        (ax, az), (bx, bz) = RIO[i], RIO[i + 1]
        dx, dz = bx - ax, bz - az; l = math.hypot(dx, dz) + 1e-9; nx, nz = -dz / l, dx / l
        for lado in (-1, 1):
            if RR.random() < .55: continue
            w = meia_largura(s) + RR.uniform(.35, .9)
            x, z = ax + nx * w * lado, az + nz * w * lado

            if not dentro(x, z, 1.5) or IN.nivel(x, z) >= 0 or z < -64.5: continue
            if RR.random() < .5:
                for q in range(RR.randint(3, 5)):
                    xx, zz = x + RR.uniform(-.2, .2), z + RR.uniform(-.2, .2)
                    m.torno(xx, TOPO - .04, zz, [(.025, 0), (.018, RR.uniform(.7, 1.1))], 0x5aa04a, FOLHA, 4)
            else:
                m.bola(x, TOPO + .05, z, RR.uniform(.18, .38), RR.choice([0x9aa6b0, 0x8a96a2, 0xa8b2ba]), 0, 6, 4, .7)
    print('ilha do rio: árvores', feitas)


def ponte_canal(G):
    """pequena ponte de pedra sobre o canal sul, para quem vem da escada da casa em direção à biblioteca"""
    m = G['mundo']; viga = G['viga']
    z = 25.0
    P = canal_pts(); xc = min(P, key=lambda p: abs(p[1] - z))[0]
    W = 2.4; L = 6.8
    n = 12
    xs = np.linspace(xc - L, xc + L, n + 1)
    def alt(x): return .06 + .78 * float(suave(1 - abs(x - xc) / L)) ** .8
    for a, b in zip(xs, xs[1:]):
        ya, yb = alt(a), alt(b)
        m.quad((a, ya, z - W / 2), (b, yb, z - W / 2), (b, yb, z + W / 2), (a, ya, z + W / 2), mulc(PEDRAS[int(a * 3) % len(PEDRAS)], 1.12), PEDRA)
        for s in (-1, 1):
            zz = z + s * W / 2
            if s > 0: m.quad((a, ya - .35, zz), (b, yb - .35, zz), (b, yb, zz), (a, ya, zz), 0x7d8385, PEDRA)
            else: m.quad((b, yb - .35, zz), (a, ya - .35, zz), (a, ya, zz), (b, yb, zz), 0x7d8385, PEDRA)
        m.quad((b, yb - .3, z - W / 2), (a, ya - .3, z - W / 2), (a, ya - .3, z + W / 2), (b, yb - .3, z + W / 2), 0x4c5058, PEDRA)
    for s in (-1, 1):
        zz = z + s * (W / 2 + .1)
        for x in xs[::2]:
            m.caixa(x, alt(x) + .35, zz, .22, .7, .22, 0x939a9c, PEDRA)
        for a, b in zip(xs[::2], xs[2::2]):

            viga(m, (a, alt(a) + .62, zz), (b, alt(b) + .62, zz), .12, .12, 0x8a9294, PEDRA)
    IN._lanterna(m, xc - L + .1, .9, z - W / 2 - .1); IN._lanterna(m, xc + L - .1, .9, z + W / 2 + .1)
    # chão andável: rampa dos dois lados, sobre a água
    PL = G['reino'].PLATAFORMAS
    for a, b in zip(xs, xs[1:]):
        PL.append((float(a), float(b), z - W / 2, z + W / 2, round(max(alt(a), alt(b)) - .04, 3)))
    return xc, z


# ------------------------------------------------------------------ chão andável da ilha (o que se vê é o que se pisa)
def plataformas_ilha(PL):
    n0 = len(PL)
    def y_at(x, z): return TOPO + float(leito(x, z))
    def tem(x, z): return dentro(x, z, .35) and z > -67.2 and IN.nivel(x, z) < 0
    cel = 1.5
    for x in np.arange(-26.0, 34.0, cel):
        for z in np.arange(-76.0, -19.0, cel):
            cx, cz = x + cel / 2, z + cel / 2
            if not tem(cx, cz): continue
            ys = [y_at(x + a * cel, z + b * cel) for a in (0, .5, 1) for b in (0, .5, 1)]
            if max(ys) - min(ys) < .04:
                PL.append((float(x), float(x + cel), float(z), float(z + cel), round(sum(ys) / 9, 3)))
            else:
                h = cel / 3
                for i in range(3):
                    for j in range(3):
                        x0, z0 = x + i * h, z + j * h
                        if tem(x0 + h / 2, z0 + h / 2): PL.append((float(x0), float(x0 + h), float(z0), float(z0 + h), round(y_at(x0 + h / 2, z0 + h / 2), 3)))
    # o túnel (rampa suave por baixo da plataforma da casa) e o canal de pedra
    z = ZN_TUNEL
    while z < ZS_TUNEL:
        PL.append((XT - HT, XT + HT, z, z + 1.0, round(_yf(z + .5) + .02, 3))); z += 1.0

    for (x0, z0), (x1, z1) in zip(canal_pts(), canal_pts()[1:]):
        w = 2.6 - .35 * float(suave((z0 - ZS_TUNEL - 2.0) / 4.0))
        PL.append((min(x0, x1) - w, max(x0, x1) + w, z0, z1 + .01, .02))
    print('ilha do rio: plataformas', len(PL) - n0)


# ------------------------------------------------------------------ recortes na casca antiga e montagem
def _recortar(m, caixas):
    """tira de m.v os triângulos cujo centro cai dentro de alguma caixa (x0, x1, y0, y1, z0, z1)"""
    A = np.array(m.v, dtype=float).reshape(-1, 3, 10)
    c = A[:, :, :3].mean(1)
    for (x0, x1, y0, y1, z0, z1) in caixas:
        k = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        A = A[~k]; c = c[~k]
    m.v[:] = [tuple(v) for tr in A for v in tr]


def _abrir_cerca(m):
    """tira a cerca da borda norte da ronda no trecho em que a ilha encosta nela (dá para andar direto de uma para a outra)"""
    A = np.array(m.v, dtype=float).reshape(-1, 3, 10)
    c = A[:, :, :3].mean(1)
    cand = (c[:, 0] > 12.0) & (c[:, 0] < 40.0) & (c[:, 2] < -22.0) & (c[:, 2] > -29.0) & (c[:, 1] > .04) & (c[:, 1] < 2.6)
    idx = np.where(cand)[0]
    xq = np.round(c[idx, 0]); tira = np.zeros(len(A), bool)
    for k, i in enumerate(idx):
        if dentro(xq[k], c[i, 2] - 1.0, .3): tira[i] = True
    A = A[~tira]
    m.v[:] = [tuple(v) for tr in A for v in tr]
    return int(tira.sum())


def construir(G):
    """chamado por gen_casa.py no fim de tudo (depois de finalizar a biblioteca)"""
    m = G['mundo']; agua = G['agua']
    antes = len(m.v)
    # 1) recortes na casca antiga: vão do túnel nas duas faces da plataforma e a cerca da ronda
    _recortar(m, [(XT - HT - .12, XT + HT + .12, -.7, YT + .15, ZN_TUNEL + .2, -22.2),        # face norte
                  (XT - HT - .12, XT + HT + .12, .03, YT + .15, 14.0, ZS_TUNEL - .2)])         # face sul (acima do chão da praça)
    print('ilha do rio: triângulos de cerca tirados', _abrir_cerca(m))
    # 2) a ilha
    chao(m); corpo(m); agua_chao(agua); cachoeira_agua(agua)
    penhasco(G); portal(G)
    vegetacao(G)
    tunel(G); boca(G, ZN_TUNEL, -1, _yf(ZN_TUNEL)); boca(G, ZS_TUNEL, 1, .02)
    canal(G)
    ponte_canal(G)
    # as grades das duas bocas seguram quem anda (a água passa pelas barras; o túnel é só para ver)
    G['col_ext'](XT, ZN_TUNEL + .35, HT + .3, .25, ytopo=6.0); G['col_ext'](XT, ZS_TUNEL - .35, HT + .3, .25, ytopo=6.0)
    plataformas_ilha(G['reino'].PLATAFORMAS)
    print('ilha do rio: triângulos extras', (len(m.v) - antes) // 3 + sum(len(r) for r in m.raw) // 3)
