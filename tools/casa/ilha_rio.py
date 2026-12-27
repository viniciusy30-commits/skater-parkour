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
RELVA, ROCHA, PEDRA, CASCA = .02, .0275, .11, .094     # v153: ROCHA era .03 = mesmo byte das folhas caindo (.0314) no shader: a rocha virava espinhos
FOLHA, VAG, CRIST = .071, .91, .85
LEITO = 9.0 / 255     # v37: leito do rio (no shader da casa ganha luz ondulando, como no fundo de água clara)
POOL, FLUXO, ESPUMA, PORTAL, GOTA, NEVOA = .1, .2, .3, .4, .5, .6

WL = -.12            # nível da água da ilha
TOPO = -.03          # chão da ilha (3 cm abaixo da praça para não brigar com ela onde se encostam)
XT = 10.0            # eixo do túnel e do canal (x)
C0 = (4.0, -48.0)    # centro da ilha
LAG = (4.0, -63.0, 7.4, 3.2, 2.8)       # lagoa da cachoeira: cx, cz, raio, profundidade, suavidade
BED = 2.4            # v37: rio fundo, dá para mergulhar
BED_FIM = 2.4        # o mesmo fundo até a boca do túnel (sem degrau)
PORT = dict(x=4.0, z=-69.0, y=11.4, r=3.1, bico=8.0)     # portal mágico e o bico de pedra por onde a água sai
QUEDA_Z = -64.6      # onde a cortina bate na lagoa

ZN_TUNEL = -25.0     # (referência) onde começa o túnel no norte: a frente real é a reta enviesada zfN(x)
ZS_TUNEL = 17.3      # (referência) onde termina o túnel no sul: a frente real é zfS(x)
HT = 4.3             # meia largura do túnel (8,6 m)
SPR = 2.6            # altura onde o arco começa
YT = SPR + HT        # altura da abóbada (6,9 m)
RW = 3.0             # meia largura da água (túnel, canal e boca do rio); sobra 1,3 m de banqueta de cada lado
BED_Y = -2.43        # fundo do túnel e do canal (= chão da ilha - BED_FIM)
Z_JUNTA = -26.9      # onde a água da ilha termina e a do túnel começa (borda exata da grade d'água)
R_LAGOA = 14.96      # raio (em torno de CRAT) onde o plano d'água da lagoa da praça começa

# ------------------------------------------------------------------ a frente (enviesada) das duas bocas do túnel
def zfN(x):
    """z da frente do portal norte em x: acompanha a curva da plataforma (a parede de pedra não é reta)"""
    return -25.91 + .1766 * (np.asarray(x, float) - 3.8)   # v165


def zfS(x):
    # v158: a parede real da boca sul fica ~1,5 m atrás do plano antigo (18 - .13 (x - 5)): o portal ficava "afastado" da parede
    return 16.8 - .1548 * (np.asarray(x, float) - 3.8)   # v165


# ------------------------------------------------------------------ utilidades
def _nada(*a, **k):
    """v153: leques de brilho removidos do túnel e do portal (apareciam como espinhos escuros)"""
    return None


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


RIO_PTS = [(4.0, -59.0), (.5, -54.5), (-3.0, -49.0), (-.5, -43.5), (5.5, -40.0), (12.5, -38.0), (15.0, -33.0), (13.0, -29.5), (XT + 1.0, -27.0), (XT, -24.5), (XT, -21.0)]
RIO = _catmull(RIO_PTS)
_A = np.array(RIO[:-1]); _B = np.array(RIO[1:])
_L = np.hypot(*(_B - _A).T); _S0 = np.concatenate([[0], np.cumsum(_L)])[:-1]; S_FIM = float(_L.sum())


DV = 2.7          # v154: profundidade visual única (rio, túnel, canal e lagoa saturam no mesmo azul)
BED_COL = 0x3d4f94   # v154: leito igual no túnel e no canal (antes o tabuleiro de cores aparecia como listras)


def dprof(u, h):
    """v153: profundidade visual da água (a mesma do rio da ilha: BED_FIM*2,9 no meio, suave até a margem)"""
    return float(DV * suave((1 - abs(u)) * h / 1.5)) + .1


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
    """rio largo (6,5 a 8 m), mais largo ainda perto da lagoa, e fechando em RW na boca do túnel"""
    w = 4.8 + .5 * np.sin(s * .13) + .7 * (1 - suave(s / 14.0))
    t = suave((s - (S_FIM - 12.0)) / 9.0)
    return w * (1 - t) + RW * t


def prof_rio(s):
    """profundidade do leito: BED no rio todo e sobe até BED_FIM perto do túnel (o fundo casa com o do túnel)"""
    return BED + (BED_FIM - BED) * suave((s - (S_FIM - 14.0)) / 11.0)


def leito(X, Z):
    """profundidade do chão (<= 0) em relação ao gramado: lagoa + rio"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    cx, cz, r, dep, soft = LAG
    lag = dep * suave((r - np.hypot(X - cx, Z - cz)) / soft)
    m, s = _rio_dist(X, Z)
    margem = 1.5 - 1.35 * suave((s - (S_FIM - 9.0)) / 6.0)          # v37: na boca do túnel as margens ficam retas, como as dele
    rio = prof_rio(s) * suave((meia_largura(s) - m) / margem)
    # a margem oeste vira água até a muralha; só a margem leste (a do caminho) continua de grama
    leste = np.interp(Z, (-70, -63, -59, -54.5, -49, -43.5, -40, -38, -33, -29), (11.8, 11.8, 9.5, 5.6, 2.6, 5.0, 11.0, 17.0, 19.2, 18.0))
    largo = BED * suave((leste - X) / 1.6) * suave((Z_JUNTA - Z) / 2.4)   # v38: a oeste da boca vai reto até o canal (sem língua de terra no fundo)
    # v38: água do lado da cachoeira, até o paredão leste (a beira segue o risco do usuário)
    beira = np.interp(X, (2.0, 5.0, 10.0, 16.0, 22.0, 28.0, 34.0), (-49.5, -53.5, -57.5, -60.6, -63.4, -66.0, -68.0)) + .35 * np.sin(X * .7)
    nova = BED * suave((beira - Z) / 2.0) * suave((X - 1.0) / 2.0)
    fundo = np.maximum(np.maximum(lag, rio), np.maximum(largo, nova))
    # v37: chegando na boca do túnel as duas margens vão fechando até a largura do canal (RW), sem degrau nem buraco
    t = suave((Z - (Z_JUNTA - 5.0)) / 5.0)
    dx = X - XT
    abre = np.where(dx > 0, 7.0 * (1 - t) / (t + .001), 100.0)          # v38: só a margem leste afunila          # longe da boca não muda nada
    fundo = fundo * suave((RW + .45 * (1 - t) + .02 + abre - np.abs(dx)) / (.45 * (1 - t) + .02))
    return -np.maximum(fundo, BED_FIM * t * suave((RW + .02 - np.abs(dx)) / .02))


def fluxo(X, Z):
    """direção da correnteza (x, z) em 0..1 para os canais r e g da água"""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    m, s = _rio_dist(X, Z)
    idx = np.clip(np.searchsorted(_S0, s, side='right') - 1, 0, len(_A) - 1)
    d = (_B - _A)[idx]; d = d / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
    w = 1 - suave((m - (meia_largura(s) + .6)) / 1.6)   # v153: corre ao longo do rio por toda a largura
    return .5 + .5 * d[:, 0] * w, .5 + .5 * d[:, 1] * w


# ------------------------------------------------------------------ areia
# a areia começa a aparecer no gramado em AREIA_A (sobre o caminho) e cobre tudo AREIA_RAMPA metros adiante
AREIA_A, AREIA_DIR, AREIA_RAMPA = (34.4, -12.9), (-.76, -.65), 7.5


AREIA = 6.0 / 255                    # material próprio no shader (Sala.kt): ondas de vento, grãos, brilho e mistura com a grama


def areia_d(x, z):
    """distância (m) até a beira da areia: > 0 dentro da areia, < 0 na grama. A beira é uma curva suave e ondulada."""
    if not (12.0 < x < 49.0 and -30.0 < z < -6.0): return -9.0
    if z < -23.0 and x < 34.0: return 9.0
    t = (x - AREIA_A[0]) * AREIA_DIR[0] + (z - AREIA_A[1]) * AREIA_DIR[1]
    s = (x - AREIA_A[0]) * -AREIA_DIR[1] + (z - AREIA_A[1]) * AREIA_DIR[0]
    return t - 3.3 + .48 * math.sin(s * 1.15 + .6) + .24 * math.sin(s * 2.7 + 1.7) + .09 * math.sin(s * 5.9)


def areia_cobertura(x, z):
    """0 = gramado, 1 = só areia (gramado entre a parede da plataforma e a mureta, antes do portal de pedra)"""
    return float(suave((areia_d(x, z) + .6) / 2.0))


def cor_areia(X, Z):
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    n = np.sin(X * .31 + 1.0) * np.cos(Z * .27) + .5 * np.sin(X * .83 + Z * .59)
    t = np.clip(.5 + n * .4, 0, 1)[..., None]
    cor = np.array(rgb(0xf0d8a2)) * (1 - t) + np.array(rgb(0xe2c387)) * t
    onda = np.sin((X * .8 + Z * .55) * 3.1 + 2.0 * np.sin(Z * .45 - X * .3))       # marcas de vento
    return cor * (1 + 0.0 * onda)[..., None]


def _chao_areia(x, z):
    """há chão aqui? (nível 0, encostando nos paredões, ou a parte seca da ilha)"""
    if any(IN.nivel(x + a, z + b) == 0 for a in (-.4, 0.0, .4) for b in (-.4, 0.0, .4)): return True
    return bool(dentro(x, z, .3)) and float(leito(x, z)) > -.01


def _grama_local(m):
    """cor do gramado que está POR BAIXO de cada ponto: a emenda usa a mesma cor e não aparece mancha em quina"""
    assert len(m.v) % 3 == 0
    V = np.array(m.v, dtype=float).reshape(-1, 3, 10)
    cen = V[:, :, :3].mean(1)
    sel = (np.abs(V[:, 0, 9] - RELVA) < 1e-4) & (np.abs(cen[:, 1]) < .03) & (cen[:, 0] > 9) & (cen[:, 0] < 52) & (cen[:, 2] > -33) & (cen[:, 2] < -3)
    V = V[sel]
    P = V[:, :, [0, 2]]; K = V[:, :, 6:9]
    lo, hi = P.min(1) - 1e-3, P.max(1) + 1e-3
    padrao = np.array(rgb(0x87c254)).reshape(3)

    def em(x, z):
        ids = np.nonzero((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= z) & (hi[:, 1] >= z))[0]
        for i in ids[::-1]:
            a, b, c = P[i]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-9: continue
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (z - c[1])) / d
            v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (z - c[1])) / d
            if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0001:
                return u * K[i, 0] + v * K[i, 1] + (1 - u - v) * K[i, 2]
        return padrao
    return em


def areia_transicao(m):
    """areia que vai tomando o gramado e o caminho: a cor passa de grama para areia aos poucos (o shader quebra em grãos)"""
    import trilha_ilha as TI
    import rota_mata as M
    C, Y = .22, .036
    xs = np.arange(12.0, 49.0, C); zs = np.arange(-30.0, -6.0, C)
    def seco(x, z):
        d = max(abs(x - XT) - RW - .02, Z_JUNTA - z)                 # fora do canal da boca do túnel
        if bool(dentro(x, z, 0.0)): d = min(d, (float(leito(x, z)) + .06) * 6.0)
        return d
    F = [[min((areia_d(float(x), float(z)) + .85) if _chao_areia(float(x), float(z)) else -1.0, seco(float(x), float(z))) for z in zs] for x in xs]

    grama = _grama_local(m)

    def cor(x, z):
        d = areia_d(x, z)
        verde = 1.0 - float(suave((d + .9) / 2.5))                       # 1 = cor da grama
        perto = float(suave((TI.dist(x, z) - M.MEIA - .25) / .8))          # em cima do caminho é areia pura
        w = max(verde * perto, 1.0 - float(suave((d + .85) / .45)))
        a = np.array(cor_areia(x, z)).reshape(3); g = grama(x, z)
        return a * (1 - w) + g * w
    T, K, cache = [], [], {}
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            q = [(xs[i], zs[j], F[i][j]), (xs[i + 1], zs[j], F[i + 1][j]), (xs[i + 1], zs[j + 1], F[i + 1][j + 1]), (xs[i], zs[j + 1], F[i][j + 1])]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                pol = []
                for a, b in zip(tri, tri[1:] + tri[:1]):
                    if a[2] > 0: pol.append((float(a[0]), float(a[1])))
                    if (a[2] > 0) != (b[2] > 0):
                        k = a[2] / (a[2] - b[2]); pol.append((float(a[0] + (b[0] - a[0]) * k), float(a[1] + (b[1] - a[1]) * k)))
                for k in range(1, len(pol) - 1):
                    t3 = (pol[0], pol[k], pol[k + 1])
                    T.append([(p[0], Y, p[1]) for p in t3])
                    for p in t3:
                        if p not in cache: cache[p] = cor(*p)
                    K.append([cache[p] for p in t3])
    emit(m, np.array(T), np.array(K), AREIA, True)
    areia_sobre_caminho(m)
    areia_enfeites(m)
    print('areia: triângulos da transição', len(T))


def _cor_int(c):
    return (int(c[0] * 255) << 16) | (int(c[1] * 255) << 8) | int(c[2] * 255)


def _mancha(m, x, z, r, y, R_):
    """montinho irregular de areia (cobre o caminho e a beira)"""
    cor = _cor_int(np.array(cor_areia(x, z)).reshape(3))
    a0 = R_.uniform(0, 2 * PI); n = 11
    pts = [(x + math.cos(a0 + i * 2 * PI / n) * r * k, z + math.sin(a0 + i * 2 * PI / n) * r * .7 * k) for i, k in ((i, R_.uniform(.65, 1.25)) for i in range(n))]
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        m.tri((x, y + .012, z), (b[0], y, b[1]), (a[0], y, a[1]), cor, AREIA)


def areia_sobre_caminho(m):
    """línguas e respingos de areia avançando sobre as lajes antes de o caminho sumir"""
    import trilha_ilha as TI
    R_ = random.Random(515)
    pts = TI.pontos()
    import rota_mata as M
    for i in range(1, len(pts)):                    # montinhos de areia em cima das DUAS bordas, onde elas somem
        (ax, az), (bx, bz) = pts[i - 1], pts[i]
        l = math.hypot(bx - ax, bz - az) or 1.0
        for lado in (-1, 1):
            for _ in range(3):
                v = lado * (M.MEIA + R_.uniform(-.22, .24))
                x, z = bx - (bz - az) / l * v + R_.uniform(-.14, .14), bz + (bx - ax) / l * v + R_.uniform(-.14, .14)
                d = areia_d(x, z)
                if -1.55 < d < -.55:
                    forca = min(1.0, (d + 1.55) / .7)
                    if R_.random() < .25 + .75 * forca: _mancha(m, x, z, R_.uniform(.07, .14) + .2 * forca, .128 if d < -1.0 else .095, R_)
    for _ in range(900):
        px, pz = R_.choice(pts)
        x, z = px + R_.uniform(-1.9, 1.9), pz + R_.uniform(-1.9, 1.9)
        d = areia_d(x, z)
        if not (-2.3 < d < .1) or TI.dist(x, z) > 1.85: continue
        forca = min(1.0, (d + 2.3) / 1.7)
        if R_.random() > forca ** 1.6: continue
        beira = max(0.0, TI.dist(x, z) - .9)                                # mais areia junto das duas bordas
        r = R_.uniform(.04, .1) + R_.uniform(0, .34) * forca ** 2 + .12 * beira * forca
        _mancha(m, x, z, r, .074 + R_.uniform(0, .006) if d < -.45 else .045, R_)


def _capim_duna(m, x, z, R_, s=1.0, cores=None):
    cores = cores or (0xd9e27c, 0xbfd566, 0xf0df8e, 0xa9cc5a)
    for _ in range(R_.randint(14, 22)):
        a = R_.uniform(0, 2 * PI); b = R_.uniform(0, .1) * s; h = R_.uniform(.18, .46) * s; inc = R_.uniform(.07, .24) * s
        bx, bz = x + math.cos(a) * b, z + math.sin(a) * b
        ux, uz = -math.sin(a) * .024 * s, math.cos(a) * .024 * s
        meio = (bx + math.cos(a) * inc * .35, .03 + h * .72, bz + math.sin(a) * inc * .35)
        ponta = (bx + math.cos(a) * inc, .03 + h, bz + math.sin(a) * inc)
        c = R_.choice(cores)
        e0, d0 = (bx - ux, .03, bz - uz), (bx + ux, .03, bz + uz)
        e1, d1 = (meio[0] - ux * .6, meio[1], meio[2] - uz * .6), (meio[0] + ux * .6, meio[1], meio[2] + uz * .6)
        m.tri(e0, d0, d1, mulc(c, .86), .3); m.tri(e0, d1, e1, mulc(c, .86), .3); m.tri(e1, d1, ponta, c, .36)


def _concha(m, x, z, R_, y=.04):
    r, c, a = R_.uniform(.12, .22), R_.choice((0xfff1e6, 0xffc9c0, 0xead6ff, 0xfbe0a8)), R_.uniform(0, 2 * PI)
    for i in range(7):
        g0, g1 = a - 1.15 + i * .33, a - 1.15 + (i + 1) * .33
        m.tri((x, y + .07, z), (x + r * math.cos(g1), y, z + r * math.sin(g1)), (x + r * math.cos(g0), y, z + r * math.sin(g0)), mulc(c, 1.0 if i % 2 else .82), .25)


def _estrela(m, x, z, R_, y=.04):
    r, c, a = R_.uniform(.15, .24), R_.choice((0xf7865c, 0xee6f80, 0xf9a843)), R_.uniform(0, 2 * PI)
    for i in range(5):
        g = a + i * 2 * PI / 5
        p = lambda rr, gg, h=0.0: (x + rr * math.cos(gg), y + h, z + rr * math.sin(gg))
        m.tri(p(0, 0, .06), p(r, g), p(r * .36, g - .63), c, 0); m.tri(p(0, 0, .06), p(r * .36, g + .63), p(r, g), mulc(c, .84), 0)
        m.tri(p(r * .25, g - .15, .062), p(r * .55, g, .045), p(r * .25, g + .15, .062), 0xffe2b0, 0)


def _florzinha(m, x, z, R_):
    h = R_.uniform(.07, .14); c = R_.choice((0xff8fb8, 0xfff6ee, 0xc9a2ff, 0xffd35c))
    m.tri((x - .008, .03, z), (x + .008, .03, z), (x, .03 + h, z), 0x6f9a45, 0)
    y = .03 + h
    for i in range(5):
        a = i * 2 * PI / 5
        m.tri((x, y, z), (x + math.cos(a + .5) * .045, y + .012, z + math.sin(a + .5) * .045), (x + math.cos(a - .5) * .045, y + .012, z + math.sin(a - .5) * .045), c, 0)


def areia_enfeites(m):
    """vida na areia: touceiras de capim dourado, pedrinhas em grupos, conchas, estrelas-do-mar e florzinhas na beira"""
    import trilha_ilha as TI
    R_ = random.Random(909)

    def sorteia(n, ok, faz, afastar=.6, dist_cam=1.75, tentativas=60):
        postos, k = [], 0
        for _ in range(n * tentativas):
            if k >= n: break
            x, z = R_.uniform(13, 46), R_.uniform(-29.5, -9)
            d = areia_d(x, z)
            if not ok(x, z, d) or not _chao_areia(x, z) or TI.dist(x, z) < dist_cam or IN.nivel(x, z) > 0: continue
            if any(math.hypot(x - a, z - b) < afastar for a, b in postos): continue
            postos.append((x, z)); faz(x, z); k += 1
    aberto = lambda x, z, m_=.3: all(IN.nivel(x + a, z + b) <= 0 for a in (-m_, m_) for b in (-m_, m_))
    junto = lambda x, z: not aberto(x, z, 1.0)                                  # ao pé dos paredões e da mureta
    sorteia(42, lambda x, z, d: -.7 < d < .7 and aberto(x, z), lambda x, z: _capim_duna(m, x, z, R_, R_.uniform(.6, 1.0)), .55)
    sorteia(34, lambda x, z, d: d > .5 and junto(x, z) and aberto(x, z), lambda x, z: _capim_duna(m, x, z, R_, R_.uniform(.8, 1.25)), .7)

    def pedras(x, z):
        for i in range(R_.randint(2, 6)):
            r = R_.uniform(.035, .15) if i else R_.uniform(.11, .2)
            px, pz = x + R_.uniform(-.3, .3) * (i > 0), z + R_.uniform(-.3, .3) * (i > 0)
            m.bola(px, .036 + r * .2, pz, r, R_.choice((0xfff1dc, 0xf6d9d0, 0xe9def5, 0xfbe6c4)), 0, 7, 4, .55)
    sorteia(8, lambda x, z, d: d > -.2 and aberto(x, z), pedras, 2.5)
    sorteia(30, lambda x, z, d: d > .2 and aberto(x, z), lambda x, z: _concha(m, x, z, R_), .85)
    sorteia(13, lambda x, z, d: d > 1.0 and aberto(x, z), lambda x, z: _estrela(m, x, z, R_), 2.2)
    # capim verde do gramado entrando na areia (costura a junção)
    sorteia(95, lambda x, z, d: -.6 < d < .9 and aberto(x, z), lambda x, z: _capim_duna(m, x, z, R_, R_.uniform(.28, .55), (0x9ed866, 0x86c652, 0xb4e272)), .38, 1.75)

    def flores(x, z):
        for _ in range(R_.randint(3, 7)): _florzinha(m, x + R_.uniform(-.25, .25), z + R_.uniform(-.25, .25), R_)
    sorteia(30, lambda x, z, d: -1.0 < d < .2 and aberto(x, z), flores, .9)


def enfeites_praia(m):
    """conchas, estrelas-do-mar e pedrinhas espalhadas na areia"""
    R_ = random.Random(808)
    n = 0
    for _ in range(2500):
        x, z = R_.uniform(-26, 34), R_.uniform(-66, -27)
        if n >= 150 or not dentro(x, z, 2.5) or IN.nivel(x, z) >= 0 or float(leito(x, z)) < -.01: continue
        import trilha_ilha as TI
        n += 1; k = R_.random(); a = R_.uniform(0, 2 * PI); y = TOPO + .03
        if k < .14:                                              # estrela-do-mar
            r, c = R_.uniform(.16, .28), R_.choice((0xf28a62, 0xe86f7c, 0xf7a94b))
            for i in range(5):
                g = a + i * 2 * PI / 5
                p = lambda rr, gg, h=0.0: (x + rr * math.cos(gg), y + h, z + rr * math.sin(gg))
                m.tri(p(0, 0, .07), p(r * .34, g - .63), p(r, g), c, 0); m.tri(p(0, 0, .07), p(r, g), p(r * .34, g + .63), mulc(c, .86), 0)
        elif k < .45:                                            # concha em leque
            r, c = R_.uniform(.1, .2), R_.choice((0xfff1e6, 0xffd9d0, 0xf3e3ff, 0xfbe6b8))
            for i in range(6):
                g0, g1 = a - 1.1 + i * .37, a - 1.1 + (i + 1) * .37
                m.tri((x, y + .06, z), (x + r * math.cos(g0), y, z + r * math.sin(g0)), (x + r * math.cos(g1), y, z + r * math.sin(g1)), mulc(c, 1.0 if i % 2 else .88), 0)
        elif k > .9:                                             # poucas pedrinhas claras
            m.bola(x, TOPO + .03, z, R_.uniform(.06, .12), R_.choice((0xfff1dc, 0xf6d9d0, 0xe9def5)), 0, 6, 3, .55)


# ------------------------------------------------------------------ chão da ilha (areia)
def _cor_chao(X, Z, Y):
    verde = cor_areia(X, Z)
    # areia na margem e fundo azulado
    perto = np.minimum.reduce([leito(X + dx, Z + dz) for dx, dz in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1), (.8, .8), (-.8, -.8), (.8, -.8), (-.8, .8))])
    praia = np.where(perto < -.12, .85, np.where(perto < -.05, .5, 0.0))[..., None]
    areia = np.array(rgb(0xd3b47c))        # areia molhada na beira
    verde = verde * (1 - praia) + areia * praia
    fund = np.clip((-Y - .02) / 2.3, 0, 1)[..., None]                    # raso dourado -> turquesa -> azul-violeta no fundo
    t1 = np.clip(fund * 2.6, 0, 1); t2 = np.clip((fund - .38) / .62, 0, 1)
    sub = np.array(rgb(0xe6cf9c)) * (1 - t1) + np.array(rgb(0x4fb3b4)) * t1
    sub = sub * (1 - t2) + np.array(rgb(0x3d4f94)) * t2
    sub = sub * (.9 + .2 * NP.random(sub.shape[:-1]))[..., None]
    q = np.where(Y < -.02, 1.0, 0.0)[..., None]
    cor = sub * q + verde * (1 - q)
    return cor * (1.0 + 0.0 * NP.random(cor.shape[:-1]))[..., None]


def _partir(tri, f):
    """tri = 3 vetores (x, y, z, r, g, b); f(v) >= 0 de um lado. Devolve (lado de f>=0, lado de f<0) em triângulos"""
    pos, neg = [], []
    for i in range(3):
        a, b = tri[i], tri[(i + 1) % 3]; fa, fb = f(a), f(b)
        (pos if fa >= 0 else neg).append(a)
        if (fa >= 0) != (fb >= 0):
            p = a + (b - a) * (fa / (fa - fb)); pos.append(p); neg.append(p)
    leque = lambda P: [(P[0], P[k], P[k + 1]) for k in range(1, len(P) - 1)]
    return leque(pos), leque(neg)


def chao(m):
    NS, NR = 360, 72
    th = np.arange(NS) * 2 * PI / NS
    Ri = raio(th)
    k = np.arange(NR + 1) / NR
    X = C0[0] + Ri[:, None] * k[None, :] * np.cos(th)[:, None]
    Z = C0[1] + Ri[:, None] * k[None, :] * np.sin(th)[:, None]
    L = leito(X, Z); Y = TOPO + L
    C = _cor_chao(X, Z, L)
    V = np.concatenate([np.stack([X, Y, Z], -1), C], -1)
    i1 = (np.arange(NS) + 1) % NS
    seco, molhado = [], []
    LINHA = TOPO - .03
    for i in range(NS):
        for j in range(NR):
            a, b, c, d = V[i, j], V[i1[i], j], V[i1[i], j + 1], V[i, j + 1]
            for tri in ((a, b, c), (a, c, d)):
                xs = [v[0] for v in tri]; zs = [v[2] for v in tri]
                pecas = [tri]
                if min(abs(x - XT) for x in xs) < HT + 1.0 and max(zs) > Z_JUNTA:          # v37: perto da boca do túnel
                    norte, sul = _partir(tri, lambda v: Z_JUNTA - v[2])
                    pecas = list(norte)
                    for t in sul:
                        margens = []
                        for lado in (-1, 1):
                            margens += _partir(t, lambda v: lado * (v[0] - XT) - RW)[0]
                        for u in margens:
                            u = [np.concatenate([v[:1], [TOPO], v[2:]]) for v in u]
                            fica, dentro_ = _partir(u, lambda v: float(zfN(v[0])) - .05 - v[2])   # fora o que fica dentro do túnel
                            pecas += fica
                            for d_ in dentro_:
                                for l2 in (-1, 1):
                                    pecas += _partir(d_, lambda v: l2 * (v[0] - XT) - HT)[0]
                for t in pecas:
                    s_, m_ = _partir(t, lambda v: v[1] - LINHA)
                    seco += s_; molhado += m_
    for lista, mat in ((seco, AREIA), (molhado, LEITO)):
        T = np.array(lista, float)
        emit(m, T[:, :, :3], T[:, :, 3:], mat, True)


def entrada_canal(m):
    """v37: o trecho do canal entre o rio e a frente do túnel: fundo e duas paredes de pedra"""
    for i in range(6):
        xa, xb = XT - RW + i * 2 * RW / 6, XT - RW + (i + 1) * 2 * RW / 6
        _qo(m, (xa, BED_Y, Z_JUNTA), (xb, BED_Y, Z_JUNTA), (xb, BED_Y, float(zfN(xb))), (xa, BED_Y, float(zfN(xa))),
            mulc(BED_COL, .97 + .02 * (i % 3)), LEITO, (0, 1, 0))
    for lado in (-1, 1):
        x = XT + lado * RW; z1 = float(zfN(x))
        for k in range(4):
            za, zb = Z_JUNTA + (z1 - Z_JUNTA) * k / 4, Z_JUNTA + (z1 - Z_JUNTA) * (k + 1) / 4
            for r, (y0, y1) in enumerate(((BED_Y, BED_Y / 2), (BED_Y / 2, TOPO))):
                _qo(m, (x, y0, za), (x, y0, zb), (x, y1, zb), (x, y1, za), _pc(k, r + 3, .8), PEDRA, (-lado, 0, 0))


# ------------------------------------------------------------------ o corpo de terra e rocha por baixo
class _Descarte:
    def __init__(s): s.v, s.raw = [], []
    def __getattr__(s, nome): return lambda *a, **k: None


def corpo(m):
    real, m = m, _Descarte()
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
    m = real
    for i in range(170):
        t = i * 2 * PI / 170; x = C0[0] + raio(t) * 1.02 * math.cos(t); z = C0[1] + raio(t) * 1.02 * math.sin(t)
        if IN.nivel(x, z) >= 0 or IN.nivel(x - 1.5 * math.cos(t), z - 1.5 * math.sin(t)) >= 0: continue
        x2 = C0[0] + raio(t + .03) * 1.02 * math.cos(t + .03); z2 = C0[1] + raio(t + .03) * 1.02 * math.sin(t + .03)
        h = RR.uniform(.25, .7)
        m.tri((x, TOPO - .12, z), (x2, TOPO - .12, z2), ((x + x2) / 2, TOPO - h, (z + z2) / 2), RR.choice([0x4c9a4a, 0x5cae54, 0x3f8844]))
    m = _Descarte()
    for i in range(40):
        t = RR.uniform(0, 2 * PI); k = RR.uniform(.9, .975); x = C0[0] + raio(t) * k * math.cos(t); z = C0[1] + raio(t) * k * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        m.bola(x, TOPO - RR.uniform(.8, 4.5), z, RR.uniform(.3, .95), RR.choice([0xa08070, 0x8a6858, 0x9a7a68, 0x7a6a72]), 0, 7, 4, .75)
    m = real
    for i in range(34):
        t = RR.uniform(0, 2 * PI); x = C0[0] + raio(t) * 1.035 * math.cos(t); z = C0[1] + raio(t) * 1.035 * math.sin(t)
        if IN.nivel(x, z) >= 0 or IN.nivel(x - 2 * math.cos(t), z - 2 * math.sin(t)) >= 0: continue
        h = RR.uniform(.8, 3.0)
        for q in range(int(h / .22)):
            yy = TOPO - .2 - q * .22; dx = math.sin(q * .8 + t * 7) * .06
            m.caixa(x + dx, yy - .11, z, .035, .24, .035, 0x3f6a34)
            m.bola(x + dx + RR.uniform(-.09, .09), yy - .1, z + RR.uniform(-.09, .09), .075, RR.choice([0x58a850, 0x3f8a44, 0x78c060]), FOLHA, 5, 3, .5)
        if RR.random() < .4: m.bola(x, TOPO - h - .2, z, .09, RR.choice([0xff9ac0, 0xb090ff]), .4, 6, 4)
    m = _Descarte()
    for i in range(26):
        t = RR.uniform(0, 2 * PI); k = RR.uniform(.15, .6); x = C0[0] + raio(t) * k * math.cos(t); z = C0[1] + raio(t) * k * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        y = TOPO - FUNDO * (.95 - k * .75); h = RR.uniform(1, 2.6)
        m.torno(x, y, z, [(0, -h), (RR.uniform(.4, .9), 0), (0, .6)], RR.choice([0x6a4c3c, 0x5a4034, 0x7a5642]), 0, 7, jit=.2)
    # cristais azuis brilhando por baixo
    for i in range(14):
        t = i * 2 * PI / 14 + .2; x = C0[0] + raio(t) * .78 * math.cos(t); z = C0[1] + raio(t) * .78 * math.sin(t)
        if IN.nivel(x, z) >= 0: continue
        _args = (x, TOPO - RR.uniform(4, 9), z, [(0, 0), (.34, -.65), (0, -RR.uniform(1.6, 3.0))], RR.choice([0x50e0ff, 0x70f0ff, 0x9af4ff]), CRIST, 6)   # v165: cristais removidos


# ------------------------------------------------------------------ água
def agua_chao(A):
    """lagoa + rio: uma malha só, com a profundidade em cada vértice"""
    CEL = .45
    xs = np.arange(-30.0, 36.0, CEL); zs = np.append(np.arange(-71.0, Z_JUNTA - .05, CEL), Z_JUNTA)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    D = -leito(X, Z)
    D = np.where(dentro(X, Z, .2), D, 0.0)
    quads = []
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if max(D[i, j], D[i + 1, j], D[i + 1, j + 1], D[i, j + 1]) < .05: continue
            quads.append((i, j))
    qi = np.array([q[0] for q in quads]); qj = np.array([q[1] for q in quads])
    cor = []
    for di, dj in ((0, 0), (0, 1), (1, 1), (0, 0), (1, 1), (1, 0)):
        i, j = qi + di, qj + dj
        x, z = X[i, j], Z[i, j]; d = DV * suave(D[i, j] / 1.5)
        t = suave((z - (Z_JUNTA - 5.0)) / 5.0)                          # v37: na boca, a mesma cor de margem do canal
        borda = DV * suave((1 - np.clip(np.abs(x - XT) / RW, 0, 1)) * RW / 1.5) + .1
        t = np.where(x < XT, suave((z - (Z_JUNTA - 1.2)) / 1.2) * suave((x - (XT - RW - .5)) / .5), t)   # v38: a oeste não clareia
        d = d * (1 - t) + np.minimum(d, borda) * t     # profundidade 'visual': o shader pinta por ela, igual à lagoa central
        fx, fz = fluxo(x, z)
        imp = np.maximum(.12, np.hypot(z - QUEDA_Z, x - PORT['x']) - 2.5)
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


# ------------------------------------------------------------------ penhasco, portal mágico e bico de pedra
ESTRATOS = [0x93a6ba, 0x9fb2c6, 0x8a9db2, 0xa8bacb, 0x98abc0, 0xa2b5c8]


def verde():
    return mixc(RR.choice([0x86c04a, 0x74b246, 0x92c850]), 0x5da046, RR.random() * .4)


def bloco(m, x, z, r, y0, y1, c, capa=None, e=ROCHA):
    """bloco hexagonal largo de pedra, topo chanfrado; capa = cor da grama no topo"""
    seg = 6; g = RR.uniform(0, 1.05)
    J = [RR.uniform(.94, 1.08) for _ in range(seg)]
    niveis = [(y0, 1.0), (y0 + (y1 - y0) * .55, RR.uniform(.98, 1.05)), (y1 - .32, .99), (y1, .8)]
    aneis = [[(x + math.cos(g + i * 2 * PI / seg) * r * k * J[i], y, z - math.sin(g + i * 2 * PI / seg) * r * k * J[i]) for i in range(seg)] for y, k in niveis]
    for n in range(len(aneis) - 1):
        a, b = aneis[n], aneis[n + 1]
        for i in range(seg):
            j = (i + 1) % seg; cor = mulc(c, RR.uniform(.9, 1.1))
            m.tri(a[i], a[j], b[j], cor, e); m.tri(a[i], b[j], b[i], mulc(cor, .94), e)
    top = aneis[-1]; cc = capa if capa is not None else mulc(c, 1.1)
    for i in range(seg): m.tri((x, y1 + .06, z), top[i], top[(i + 1) % seg], cc, ROCHA if capa is not None else e)



# ------------------------------------------------------------------ penhasco (relevo de verdade: paredão em patamares, musgo e grama)
def _relevo(X, Z):
    """altura do paredão atrás do portal: uma montanha larga que abraça a lagoa, com a crista mais alta atrás do portal"""
    px = PORT['x']; dx = X - px
    zf = PORT['z'] - .35 + .011 * dx * dx
    topo = 2.6 + 10.0 * np.exp(-(dx / 15.5) ** 2) + 9.5 * np.exp(-(dx / 5.8) ** 2)
    ruga = .6 * np.sin(X * .55 + Z * .31) + .45 * np.sin(X * 1.3 - Z * .8) + .3 * np.sin(X * 2.7 + Z * 1.9)
    s = np.clip((zf - Z) / 3.4 + ruga * .045, 0, 1.6)
    t = 1 - (1 - np.minimum(s, 1.0)) ** 2.3
    y = topo * t + np.where(s > 1.0, ruga * .35, 0.0)
    f = y / 1.7; fl = np.floor(f)
    y = 1.7 * (fl + suave(np.clip((f - fl - .42) / .58, 0, 1)))
    th = np.arctan2(Z - C0[1], X - C0[0]); dr = raio(th) - np.hypot(X - C0[0], Z - C0[1])
    return y * suave(dr / 5.5)


def penhasco(G):
    import muralha; muralha.construir(G)


def decorar_leito(m):
    """vida no fundo do rio: algas que balançam, pedras redondas e cristais que brilham debaixo d'água"""
    R_ = random.Random(3737)

    def alga(x, y, z, h, cor):
        for _ in range(R_.randint(3, 5)):
            a = R_.uniform(0, 2 * PI); px, pz = x + R_.uniform(-.2, .2), z + R_.uniform(-.2, .2)
            ux, uz = math.cos(a) * .07, math.sin(a) * .07
            alt = h * R_.uniform(.6, 1.15); tx, tz = px + R_.uniform(-.25, .25), pz + R_.uniform(-.25, .25)
            mx, mz = (px + tx) / 2 + uz, (pz + tz) / 2 - ux
            m.tri((px - ux, y, pz - uz), (px + ux, y, pz + uz), (mx, y + alt * .55, mz), mulc(cor, .75), FOLHA)
            m.tri((mx - ux, y + alt * .55, mz - uz), (tx, y + alt, tz), (mx + ux, y + alt * .55, mz + uz), cor, FOLHA)

    def cristais(x, y, z, cor):
        for i in range(R_.randint(3, 4)):
            a = R_.uniform(0, 2 * PI); d = 0 if i == 0 else R_.uniform(.12, .3)
            h = R_.uniform(.45, .75) if i == 0 else R_.uniform(.2, .45)
            m.torno(x + math.cos(a) * d, y, z + math.sin(a) * d, [(h * .2, 0), (h * .16, h * .7), (0, h)], cor, CRIST, 5)

    pontos = []
    for x in np.arange(-24.0, 30.0, 1.0):
        for z in np.arange(-70.0, Z_JUNTA - 1.0, 1.0):
            pontos.append((float(x) + R_.uniform(-.45, .45), float(z) + R_.uniform(-.45, .45)))
    R_.shuffle(pontos)
    nalga = ncri = npedra = 0
    for x, z in pontos:
        d = -float(leito(x, z))
        if d < 1.0 or not bool(dentro(x, z, .8)) or math.hypot(x - PORT['x'], z - QUEDA_Z) < 2.5: continue
        y = TOPO - d - .03; q = R_.random()
        if q < .34 and nalga < 130:
            alga(x, y, z, R_.uniform(.5, 1.25), R_.choice((0x4fbf8a, 0x6fd07a, 0x3aa6a0, 0xb46fd0, 0xf07fb0))); nalga += 1
        elif q < .42 and ncri < 36:
            cristais(x, y, z, R_.choice((0x6ff6ff, 0xb08cff, 0xff8fd8, 0x8fffd0))); ncri += 1
        elif q < .7 and npedra < 110:
            r = R_.uniform(.12, .38)
            m.bola(x, y + r * .25, z, r, R_.choice((0x7f8fb8, 0x9a86b8, 0x5f9aa8, 0xc2b29a)), 0, 6, 4, .55); npedra += 1
    # ao longo do túnel e do canal: cristais junto das paredes, iluminando o fundo
    for i, z in enumerate(np.arange(Z_JUNTA + 1.5, 16.0, 2.6)):
        lado = 1 if i % 2 else -1
        cristais(XT + lado * (RW - .35), BED_Y, float(z), R_.choice((0x6ff6ff, 0xb08cff, 0x8fffd0)))
        alga(XT - lado * (RW - .3), BED_Y, float(z) + 1.1, R_.uniform(.6, 1.1), R_.choice((0x4fbf8a, 0x3aa6a0, 0xb46fd0)))
    print('leito: algas', nalga, 'cristais', ncri, 'pedras', npedra)


# ------------------------------------------------------------------ cortes na casca antiga (malha base)
def _pedacos(A, fn):
    """A (n,3,10) -> aplica fn e devolve (m,3,10)"""
    return fn(A)


def _arr(lista):
    return np.array(lista, dtype=np.float32).reshape(-1, 3, 10) if len(lista) else np.zeros((0, 3, 10), np.float32)


def _em_todas_as_camadas(m, fn):
    """aplica fn(A (n,3,10)) -> A' na malha em lista (m.v) e nas matrizes cruas (m.raw)"""
    A = _arr(m.v)
    A = fn(A)
    m.v[:] = [tuple(float(x) for x in v) for tr in A for v in tr]
    for i, r in enumerate(m.raw):
        m.raw[i] = fn(np.asarray(r, np.float32).reshape(-1, 3, 10)).reshape(-1, 10).astype(np.float32)


def _dividir(poly, a, b):
    """divide um polígono convexo (lista de vetores de 10 valores, no plano xz) pela reta a->b: devolve (esquerda=dentro, direita=fora)"""
    ins, out = [], []
    k = len(poly)
    f = lambda p: (b[0] - a[0]) * (p[2] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    for i in range(k):
        p, q = poly[i], poly[(i + 1) % k]
        fp, fq = f(p), f(q)
        (ins if fp >= 0 else out).append(p)
        if (fp > 1e-9 and fq < -1e-9) or (fp < -1e-9 and fq > 1e-9):
            t = fp / (fp - fq); r = p + (q - p) * t
            ins.append(r); out.append(r)
    return ins, out


def _tirar_quad(m, quad, ylo=-.5, yhi=.5):
    """recorta do piso (triângulos a ~y=0) a região do quadrilátero convexo quad [(x,z)...]; o que sobra do lado de fora fica"""
    q = list(quad)
    ar = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
    if ar < 0: q = q[::-1]
    xs = [p[0] for p in q]; zs = [p[1] for p in q]
    def fn(A):
        c = A[:, :, :3].astype(float)

        cand = ((c[:, :, 0].max(1) > min(xs)) & (c[:, :, 0].min(1) < max(xs)) & (c[:, :, 2].max(1) > min(zs)) & (c[:, :, 2].min(1) < max(zs))
                & (c[:, :, 1].min(1) > ylo) & (c[:, :, 1].max(1) < yhi))
        idx = np.where(cand)[0]
        if not len(idx): return A
        novos = []
        for i in idx:
            rem = [A[i, 0].astype(float), A[i, 1].astype(float), A[i, 2].astype(float)]
            fora = []
            for e in range(4):
                a, b = q[e], q[(e + 1) % 4]
                ins, out = _dividir(rem, a, b)
                if len(out) >= 3: fora.append(out)
                rem = ins
                if len(rem) < 3: break
            for pol in fora:
                for t in range(1, len(pol) - 1):
                    novos.append(np.stack([pol[0], pol[t], pol[t + 1]]))
        keep = np.ones(len(A), bool); keep[idx] = False
        out = A[keep]
        if novos: out = np.concatenate([out, np.array(novos, np.float32)], 0)
        return out
    _em_todas_as_camadas(m, fn)


def _abrir_vao(m):
    """abre o vão do arco DENTRO da parede (faces norte e sul da plataforma da casa): tira os triângulos da casca que passam pelo vão
    (testa uma malha de pontos dentro de cada triângulo: faixas compridas e finas que atravessam a abertura também saem)"""
    tot = [0]
    n = 9
    bar = np.array([(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)])      # (K, 3)
    def fn(A):
        c = A[:, :, :3].astype(float)
        xmin, xmax = c[:, :, 0].min(1), c[:, :, 0].max(1)
        zmin, zmax = c[:, :, 2].min(1), c[:, :, 2].max(1)
        cand = (xmax > XT - HT) & (xmin < XT + HT) & (((zmax > -26.8) & (zmin < -22.2)) | ((zmax > 14.0) & (zmin < 18.8)))
        idx = np.where(cand)[0]
        if not len(idx): return A
        Pt = np.einsum('kv,tvd->tkd', bar, c[idx])                      # (T, K, 3) pontos dentro de cada triângulo
        dx = np.abs(Pt[:, :, 0] - XT)
        arco_y = SPR + np.sqrt(np.maximum(0.0, (HT + .02) ** 2 - np.minimum(dx, HT + .02) ** 2))
        dentro_ = (dx < HT + .02) & (Pt[:, :, 1] > BED_Y - .08) & (Pt[:, :, 1] < arco_y - .02)
        zn = zfN(Pt[:, :, 0]); zs = zfS(Pt[:, :, 0])
        r = (dentro_ & (Pt[:, :, 2] > zn - .7) & (Pt[:, :, 2] < -22.2)).any(1) | (dentro_ & (Pt[:, :, 2] > 14.0) & (Pt[:, :, 2] < zs + 2.4)).any(1)
        rem = np.zeros(len(A), bool); rem[idx[r]] = True
        tot[0] += int(rem.sum())
        return A[~rem]
    _em_todas_as_camadas(m, fn)
    return tot[0]


def _cortar_piso(m, quads, ylo=-.5, yhi=.5):
    """tira do piso (triângulos com y entre ylo e yhi) tudo o que cai dentro de algum dos quadriláteros convexos (x, z)"""
    Q = []
    for q in quads:
        q = list(q)
        ar = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
        if ar < 0: q = q[::-1]
        Q.append((q, min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)))
    X0 = min(q[1] for q in Q); X1 = max(q[2] for q in Q); Z0 = min(q[3] for q in Q); Z1 = max(q[4] for q in Q)
    cont = [0]
    def fn(A):
        c = A[:, :, :3].astype(float)
        cand = ((c[:, :, 0].max(1) > X0) & (c[:, :, 0].min(1) < X1) & (c[:, :, 2].max(1) > Z0) & (c[:, :, 2].min(1) < Z1)
                & (c[:, :, 1].min(1) > ylo) & (c[:, :, 1].max(1) < yhi))
        idx = np.where(cand)[0]
        if not len(idx): return A
        novos = []
        for i in idx:
            pecas = [[A[i, 0].astype(float), A[i, 1].astype(float), A[i, 2].astype(float)]]
            for q, qx0, qx1, qz0, qz1 in Q:
                prox = []
                for pc in pecas:
                    px = [v[0] for v in pc]; pz = [v[2] for v in pc]
                    if max(px) <= qx0 or min(px) >= qx1 or max(pz) <= qz0 or min(pz) >= qz1:
                        prox.append(pc); continue
                    rem = pc; fora = []
                    for e in range(4):
                        a, b = q[e], q[(e + 1) % 4]
                        ins, out = _dividir(rem, a, b)
                        if len(out) >= 3: fora.append(out)
                        rem = ins
                        if len(rem) < 3: break
                    for pol in fora:
                        for t in range(1, len(pol) - 1): prox.append([pol[0], pol[t], pol[t + 1]])
                pecas = prox
                if not pecas: break
            novos += pecas
        keep = np.ones(len(A), bool); keep[idx] = False
        cont[0] += len(idx)
        out = A[keep]
        if novos: out = np.concatenate([out, np.array([np.stack(p) for p in novos], np.float32)], 0)
        return out
    _em_todas_as_camadas(m, fn)
    return cont[0]


# ------------------------------------------------------------------ geometria orientada (as normais sempre para onde se vê a face)
PEDRAS = (0x838989, 0x808687, 0x878d8e, 0x7d8385, 0x8a9091, 0x929a9c)
CLARA, ESCURA, JUNTA = 0xaab2b4, 0x5f676b, 0x474f54
FUNDOS = (0x7d8690, 0x8c8f88, 0x6f7a84, 0x93957f, 0x76808a)


def _qo(m, p0, p1, p2, p3, col, e, out):
    """quadrilátero com a normal voltada para 'out'"""
    n = np.cross(np.subtract(p1, p0), np.subtract(p2, p0))
    if float(np.dot(n, out)) < 0: p0, p1, p2, p3 = p3, p2, p1, p0
    m.quad(tuple(p0), tuple(p1), tuple(p2), tuple(p3), col, e)


def _caixa(m, x0, x1, y0, y1, z0, z1, col, e=PEDRA, topo=True, base=False):
    """caixa alinhada aos eixos, com as normais para fora"""
    for q, o in ((((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), (0, 0, 1)),
                 (((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)), (0, 0, -1)),
                 (((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)), (1, 0, 0)),
                 (((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)), (-1, 0, 0))):
        _qo(m, *q, col, e, o)
    if topo: _qo(m, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), col, e, (0, 1, 0))
    if base: _qo(m, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), col, e, (0, -1, 0))


def _pc(i, j, f=1.0):
    """cor de pedra (determinística) para a pedra (i, j)"""
    return mulc(PEDRAS[(i * 7 + j * 13) % len(PEDRAS)], f * (.93 + .1 * (((i * 31 + j * 17) % 5) / 4)))


def _arco_y(u):
    a = abs(u)
    return SPR + math.sqrt(max(0.0, HT * HT - a * a)) if a < HT else None


# ------------------------------------------------------------------ fachada: o arco aberto NA parede, com os adornos
def fachada(G, lado):
    m = G['mundo']; cristal = G['cristal']
    sg = -1 if lado == 'N' else 1
    zf = (lambda x: float(zfN(x))) if lado == 'N' else (lambda x: float(zfS(x)))
    out = (0, 0, sg)
    W = HT + 1.9                 # meia largura do pavilhão da fachada
    YC = 8.2                     # onde começa a cornija
    yb0 = -.6 if lado == 'N' else -.1
    PL = 0.75                    # altura do plinto
    K = .15          # v158: com o plano na parede real, o portal sul sai 60% do que saía (v155: 30% com o plano ainda 1,5 m à frente)
    P = lambda u, y, d=0.0: (XT + u, y, zf(XT + u) + sg * d * K)     # ponto na face; d = quanto sai da parede

    def bloco_face(u0, u1, y0, y1, d, col, e=PEDRA, bot=False):
        a0, a1, a2, a3 = P(u0, y0, d), P(u1, y0, d), P(u1, y1, d), P(u0, y1, d)
        b0, b1, b2, b3 = P(u0, y0), P(u1, y0), P(u1, y1), P(u0, y1)
        _qo(m, a0, a1, a2, a3, col, e, out)
        _qo(m, a1, b1, b2, a2, mulc(col, .86), e, (1, 0, 0))
        _qo(m, b0, a0, a3, b3, mulc(col, .86), e, (-1, 0, 0))
        _qo(m, a3, a2, b2, b3, mulc(col, 1.08), e, (0, 1, 0))
        if bot: _qo(m, a0, a1, b1, b0, mulc(col, .7), e, (0, -1, 0))

    # 1) alvenaria lisa em fiadas, com o vão do arco recortado
    ys = [yb0, PL]
    while ys[-1] < YC - 1e-6: ys.append(min(YC, ys[-1] + .5))
    for r, (ya, yb) in enumerate(zip(ys, ys[1:])):
        off = 0.0 if r % 2 == 0 else .5
        cortes = [-W] + [u for u in np.arange(-W - 1.0 + off, W + 1e-6, 1.0) if -W + .2 < u < W - .2] + [W]
        for k, (ua, ub) in enumerate(zip(cortes, cortes[1:])):
            col = _pc(r, k)
            sub = max(1, int(math.ceil((ub - ua) / .25)))
            for q in range(sub):
                sa, sb = ua + (ub - ua) * q / sub, ua + (ub - ua) * (q + 1) / sub
                um = (sa + sb) / 2; ay = _arco_y(um)
                low = ya if (ay is None or abs(um) > HT) else max(ya, ay)
                if low >= yb - .01: continue
                _qo(m, P(sa, low), P(sb, low), P(sb, yb), P(sa, yb), col, PEDRA, out)
            # junta vertical
            if k > 0:
                ay = _arco_y(ua)
                if ay is None or ya > ay + .02:
                    _qo(m, P(ua - .018, ya), P(ua + .018, ya), P(ua + .018, yb), P(ua - .018, yb), JUNTA, PEDRA, out) if False else \
                        _qo(m, P(ua - .018, ya, .012), P(ua + .018, ya, .012), P(ua + .018, yb, .012), P(ua - .018, yb, .012), JUNTA, PEDRA, out)
        # junta horizontal (acima do arco)
        if r > 0:
            for q in range(int(2 * W / .5)):
                sa, sb = -W + q * .5, -W + (q + 1) * .5; um = (sa + sb) / 2; ay = _arco_y(um)
                if ay is not None and abs(um) < HT + .05 and ya < ay + .1: continue
                _qo(m, P(sa, ya - .018, .012), P(sb, ya - .018, .012), P(sb, ya + .018, .012), P(sa, ya + .018, .012), JUNTA, PEDRA, out)
    # lados do pavilhão que entram na parede
    for s in (-1, 1):
        _qo(m, P(s * W, yb0), P(s * W, YC + .4), P(s * W, YC + .4, -1.6), P(s * W, yb0, -1.6), mulc(PEDRAS[2], .8), PEDRA, (s, 0, 0))
    # 2) plinto e pilastras
    for s in (-1, 1):
        u0, u1 = (HT + .62, W + .12) if s > 0 else (-W - .12, -HT - .62)
        bloco_face(u0, u1, yb0, PL, .18, mulc(PEDRAS[3], .9))
        a, b = (W - .9, W - .05) if s > 0 else (-W + .05, -W + .9)
        bloco_face(a, b, PL, YC - .42, .22, _pc(3, 5, 1.04))                       # fuste
        bloco_face(a - .1, b + .1, PL, PL + .34, .32, CLARA)                      # base
        bloco_face(a - .1, b + .1, YC - .42, YC - .08, .34, CLARA)                # capitel
        # v166: friso de cristal no fuste removido (o arco fica só de pedra)
        # v154: lanterna (pilar com cristal azul) removida
    # 3) arco: aduelas alternadas, pedra-chave, moldura e jambas
    N = 15
    for k in range(N):
        t0, t1 = PI * k / N + .008, PI * (k + 1) / N - .008
        q = lambda r, t, d: P(r * math.cos(t), SPR + r * math.sin(t), d)
        a0, a1, a2, a3 = q(HT, t0, .2), q(HT, t1, .2), q(HT + .62, t1, .2), q(HT + .62, t0, .2)
        col = CLARA if k % 2 == 0 else mulc(PEDRAS[k % 6], 1.0)
        if k == N // 2: continue
        _qo(m, a0, a1, a2, a3, col, PEDRA, out)
        _qo(m, q(HT, t0, 0), q(HT, t1, 0), a1, a0, mulc(col, .7), PEDRA, ((-math.cos((t0 + t1) / 2)), -math.sin((t0 + t1) / 2), 0))
        _qo(m, q(HT + .62, t0, 0), q(HT + .62, t1, 0), a2, a3, mulc(col, 1.05), PEDRA, (math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2), 0))
        for tt, dd in ((t0, (-math.sin(t0), math.cos(t0), 0)), (t1, (math.sin(t1), -math.cos(t1), 0))):
            _qo(m, q(HT, tt, 0), q(HT, tt, .2), q(HT + .62, tt, .2), q(HT + .62, tt, 0), mulc(col, .8), PEDRA, dd)
    # pedra-chave (trapézio maior) com cristal
    yk0, yk1 = SPR + HT - .05, SPR + HT + 1.02
    kc = [P(-.36, yk0, .36), P(.36, yk0, .36), P(.52, yk1, .36), P(-.52, yk1, .36)]
    kb = [P(-.36, yk0), P(.36, yk0), P(.52, yk1), P(-.52, yk1)]
    _qo(m, *kc, 0xc4cccd, PEDRA, out)
    _qo(m, kb[1], kb[2], kc[2], kc[1], 0x8e9698, PEDRA, (1, 0, 0)); _qo(m, kb[0], kb[3], kc[3], kc[0], 0x8e9698, PEDRA, (-1, 0, 0))
    _qo(m, kc[3], kc[2], kb[2], kb[3], 0xd8dfe0, PEDRA, (0, 1, 0))
    _qo(m, P(0, yk0 + .55, .39), P(.17, yk0 + .83, .39), P(0, yk0 + 1.11 - .05, .39), P(-.17, yk0 + .83, .39), 0x80f4ff, CRIST, out)
    # moldura externa do arco
    NM = 36
    for k in range(NM):
        t0, t1 = PI * k / NM, PI * (k + 1) / NM
        q = lambda r, t, d: P(r * math.cos(t), SPR + r * math.sin(t), d)
        _qo(m, q(HT + .64, t0, .1), q(HT + .64, t1, .1), q(HT + .9, t1, .1), q(HT + .9, t0, .1), mulc(CLARA, .93 + .06 * (k % 2)), PEDRA, out)
    # jambas: pedras empilhadas continuando as aduelas abaixo da linha do arco
    for s in (-1, 1):
        ua, ub = (HT, HT + .62) if s > 0 else (-HT - .62, -HT)
        y = 0.0; i = 0
        while y < SPR - 1e-6:
            yn = min(SPR, y + .52)
            bloco_face(ua, ub, y, yn - .012, .2, CLARA if i % 2 == 0 else _pc(i, 9, 1.02))
            y = yn; i += 1
        # imposta (onde o arco nasce): bloco saliente
        bloco_face(ua - .12, ub + .2, SPR - .02, SPR + .24, .36, 0xb9c1c3)
    # painéis esculpidos acima das aduelas, com cristal
    for s in (-1, 1):
        a, b = (3.7, 5.1) if s > 0 else (-5.1, -3.7)
        bloco_face(a, b, 6.75, 7.85, .12, mulc(CLARA, .98))
        bloco_face(a + .14, b - .14, 6.89, 7.71, .2, 0x6e777b)
        uc = (a + b) / 2
        # v166: cristal do painel removido
        for yy, ww in ((6.98, .36), (7.62, .36)):
            pass
    # 4) cornija com dentículos
    bloco_face(-W - .3, W + .3, YC - .05, YC + .4, .52, CLARA)
    bloco_face(-W - .2, W + .2, YC + .4, YC + .52, .3, mulc(CLARA, .9))
    for q in range(int((2 * W) / .5)):
        u = -W + .25 + q * .5
        bloco_face(u - .1, u + .1, YC - .3, YC - .05, .3, mulc(CLARA, .82))
    # tampa da cornija (entra na parede)
    _qo(m, P(-W - .3, YC + .52, .3), P(W + .3, YC + .52, .3), P(W + .3, YC + .52, -1.6), P(-W - .3, YC + .52, -1.6), 0xc4cccd, PEDRA, (0, 1, 0))
    # v166: cristais ao pé das pilastras removidos


# ------------------------------------------------------------------ o túnel por dentro
def tunel(G):
    m = G['mundo']; cristal = G['cristal']; bri = G['bri']
    zN = lambda x: float(zfN(x)); zS = lambda x: float(zfS(x))
    zz = lambda x, t: zN(x) + (zS(x) - zN(x)) * t
    L = zS(XT) - zN(XT)
    NT = int(L / 1.5)                                  # fatias ao longo do túnel
    # ---- leito (fundo da água): pedras e seixos
    for i in range(6):
        xa, xb = XT - RW + i * 2 * RW / 6, XT - RW + (i + 1) * 2 * RW / 6
        for k in range(NT):
            ta, tb = k / NT, (k + 1) / NT
            c = BED_COL
            _qo(m, (xa, BED_Y, zz(xa, ta)), (xb, BED_Y, zz(xb, ta)), (xb, BED_Y, zz(xb, tb)), (xa, BED_Y, zz(xa, tb)), mulc(c, .97 + .06 * (((i * 13 + k * 7) % 5) / 4)), LEITO, (0, 1, 0))
    # ---- banquetas (caminho de pedra dos dois lados), frente da banqueta e paredes
    for s in (-1, 1):
        xin, xout = XT + s * RW, XT + s * HT
        xa, xb = min(xin, xout), max(xin, xout)
        for k in range(NT):
            ta, tb = k / NT, (k + 1) / NT
            c = _pc(k, 2, 1.1)
            _qo(m, (xa, 0.0, zz(xa, ta)), (xb, 0.0, zz(xb, ta)), (xb, 0.0, zz(xb, tb)), (xa, 0.0, zz(xa, tb)), c, PEDRA, (0, 1, 0))
            # borda da banqueta (friso mais claro) e frente que desce até o leito
            _qo(m, (xin, 0.0, zz(xin, ta)), (xin, 0.0, zz(xin, tb)), (xin - s * .2, 0.0, zz(xin - s * .2, tb)), (xin - s * .2, 0.0, zz(xin - s * .2, ta)), 0, PEDRA, (0, 1, 0)) if False else None
            for r, (y0, y1) in enumerate(((BED_Y, BED_Y / 2), (BED_Y / 2, 0.0))):
                _qo(m, (xin, y0, zz(xin, ta)), (xin, y0, zz(xin, tb)), (xin, y1, zz(xin, tb)), (xin, y1, zz(xin, ta)), _pc(k, r + 3, .8), PEDRA, (-s, 0, 0))
        # parede: fiadas de pedra até o começo do arco
        x = XT + s * HT
        ys = [0.0] + [min(SPR, .5 * (j + 1)) for j in range(int(math.ceil(SPR / .5)))]
        NW = int(L / 1.1)
        for r, (ya, yb) in enumerate(zip(ys, ys[1:])):
            for k in range(NW):
                ta, tb = (k + (.5 if r % 2 else 0)) / NW, (k + 1 + (.5 if r % 2 else 0)) / NW
                ta, tb = max(0, ta), min(1, tb)
                if tb - ta < .01: continue
                _qo(m, (x, ya, zz(x, ta)), (x, ya, zz(x, tb)), (x, yb, zz(x, tb)), (x, yb, zz(x, ta)), _pc(r, k, .92 if r < 1 else 1.0), PEDRA, (-s, 0, 0))
    # ---- abóbada: faixas de pedra, claras e escuras
    NTH = 18
    for i in range(NTH):
        t0, t1 = PI * i / NTH, PI * (i + 1) / NTH
        xa, xb = XT + HT * math.cos(t0), XT + HT * math.cos(t1)
        ya, yb = SPR + HT * math.sin(t0), SPR + HT * math.sin(t1)
        tm = (t0 + t1) / 2; inw = (-math.cos(tm), -math.sin(tm), 0)
        NV = int(L / 1.6)
        for k in range(NV):
            ta, tb = k / NV, (k + 1) / NV
            c = _pc(i, k, .98 + .06 * ((i + k) % 2))
            _qo(m, (xa, ya, zz(xa, ta)), (xa, ya, zz(xa, tb)), (xb, yb, zz(xb, tb)), (xb, yb, zz(xb, ta)), c, PEDRA, inw)
    # ---- nervuras (arcos de pedra) a cada 4 m, com pilastras, bases, capitéis e lanternas de cristal
    zc0 = zN(XT) + 3.2
    nerv = [zc0 + 4.0 * k for k in range(int((L - 6.0) / 4.0) + 1)]
    cores_l = (0x5fe8ff, 0x7ff0ff, 0x6ffff0)
    for kk, z in enumerate(nerv):
        w = .28
        for i in range(NTH):
            t0, t1 = PI * i / NTH, PI * (i + 1) / NTH
            tm = (t0 + t1) / 2
            pi_ = lambda r, t, zq: (XT + r * math.cos(t), SPR + r * math.sin(t), zq)
            r1 = HT - .3
            _qo(m, pi_(r1, t0, z - w), pi_(r1, t1, z - w), pi_(r1, t1, z + w), pi_(r1, t0, z + w), CLARA if i % 2 == 0 else mulc(CLARA, .9), PEDRA, (-math.cos(tm), -math.sin(tm), 0))
            for zq, sgz in ((z - w, -1), (z + w, 1)):
                _qo(m, pi_(r1, t0, zq), pi_(r1, t1, zq), pi_(HT, t1, zq), pi_(HT, t0, zq), mulc(CLARA, .8), PEDRA, (0, 0, sgz))
        # pedra-chave da nervura
        _caixa(m, XT - .32, XT + .32, YT - .62, YT - .0, z - .34, z + .34, 0xc4cccd, PEDRA)
        for s in (-1, 1):
            xa, xb = (XT + s * (HT - .3), XT + s * HT)
            _caixa(m, min(xa, xb), max(xa, xb), 0.0, SPR, z - w, z + w, mulc(CLARA, .95), PEDRA, topo=False)
            xa2, xb2 = (XT + s * (HT - .42), XT + s * HT)
            _caixa(m, min(xa2, xb2), max(xa2, xb2), 0.0, .42, z - w - .1, z + w + .1, mulc(CLARA, .85), PEDRA)         # base
            _caixa(m, min(xa2, xb2), max(xa2, xb2), SPR - .36, SPR, z - w - .1, z + w + .1, mulc(CLARA, 1.02), PEDRA)  # capitel
            # cristal brilhante no meio da pilastra
            cx = XT + s * (HT - .31)
            _qo(m, (cx, 2.0, z - .13), (cx, 2.0, z + .13), (cx, 1.55, z + .13), (cx, 1.55, z - .13), 0x80f4ff, CRIST, (-s, 0, 0)) if False else \
                _qo(m, (cx, 1.9, z), (cx, 1.6, z + .14), (cx, 1.3, z), (cx, 1.6, z - .14), 0x80f4ff, CRIST, (-s, 0, 0))
        # lanterna suspensa no centro, entre as nervuras (e halo de luz)
    for kk in range(len(nerv) - 1):
        z = (nerv[kk] + nerv[kk + 1]) / 2
        c = cores_l[kk % 3]
        _caixa(m, XT - .02, XT + .02, YT - 1.2, YT - .0, z - .02, z + .02, 0x3a4248, 0)
        IN._orbe(m, XT, YT - 1.4, z, .26, c)
        _nada((XT, YT - 1.4, z), (1, 0, 0), (0, 1, 0), 1.5, mulc(c, .22), 0, 16)
        _nada((XT, YT - 1.4, z), (0, 0, 1), (0, 1, 0), 1.5, mulc(c, .22), 0, 16)
    # ---- cristais sobre as banquetas, alternando os lados
    cores = (0x50e0ff, 0x70f0ff, 0x9af4ff, 0x60ffd8)
    for kk in range(len(nerv) - 1):
        z = (nerv[kk] + nerv[kk + 1]) / 2
        for s in (-1, 1):
            if (kk + (s > 0)) % 2: continue
            c = cores[(kk + (s > 0)) % 4]; h = .7 + .3 * ((kk * 7 + (s > 0)) % 4) / 3
            cristal(XT + s * (HT - .6), .02, z + .5, h, c)
            cristal(XT + s * (HT - .75), .02, z - .1, h * .6, mulc(c, .9) if False else c)
            _nada((XT + s * (HT - 1.2), .05, z + .2), (0, 0, 1), (1, 0, 0), 1.9, mulc(c, .14), 0, 14)
    # ---- degraus de pedra no fundo da banqueta, perto de cada boca (entrada/saída da água): soleira clara
    for lado, zb in (('N', zN), ('S', zS)):
        for s in (-1, 1):
            xa, xb = sorted((XT + s * RW, XT + s * HT))
            if lado == 'N':
                _qo(m, (xa, .0, zb(xa) + .0), (xb, .0, zb(xb)), (xb, .0, zb(xb) + .001), (xa, .0, zb(xa) + .001), 0, PEDRA, (0, 1, 0)) if False else None


# ------------------------------------------------------------------ o canal (rebaixado na praça, no mesmo nível da lagoa)
def _amostra(ctrl, ds=.25):
    pts = _catmull(ctrl, 14)
    out = [pts[0]]; acc = 0.0
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        while acc + d >= ds:
            t = (ds - acc) / d; a = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); out.append(a); d = math.hypot(b[0] - a[0], b[1] - a[1]); acc = 0.0
        acc += d
    return out


def _raio_lagoa(x, z):
    return math.hypot(x - IN.CRAT[0], z - IN.CRAT[1])


_CP = []
def canal_pts():
    """eixo do canal em passos de 25 cm: do fim do túnel (reto), curva suave e entra de frente na lagoa da praça.
    Vai um pouco além da borda d'água (r = R_LAGOA) para a água, o leito e o corte do piso serem recortados no círculo."""
    if _CP: return _CP
    ctrl = [(XT, 15.0), (XT, 20.0), (XT, 24.2), (XT + .7, 26.9), (XT + 2.0, 29.2), (XT + 3.4, 31.2), (XT + 5.2, 33.2), (XT + 7.2, 35.0)]
    _CP.extend(_amostra(ctrl))
    return _CP


def _normais(P):
    out = []
    for i in range(len(P)):
        a = P[max(0, i - 1)]; b = P[min(len(P) - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]; l = math.hypot(tx, tz) or 1.0
        out.append((-tz / l, tx / l, tx / l, tz / l))      # (nx, nz, tx, tz)
    return out


def _cruza(P):
    """índice do primeiro ponto que já está dentro do círculo da lagoa"""
    for i, (x, z) in enumerate(P):
        if _raio_lagoa(x, z) < R_LAGOA: return i
    return len(P) - 1


def meia_canal(i, k):
    """meia largura da água na amostra i (k = índice onde cruza a borda da lagoa): constante, abre um pouco perto da lagoa"""
    return RW + .9 * float(suave((i - (k - 16)) / 16.0))


def corredor_quads(extra=0.0):
    """quadriláteros convexos (x, z) que cobrem a água do canal; usados no corte do piso e das plataformas"""
    P = canal_pts(); N = _normais(P); k = _cruza(P)
    q = []
    for i in range(max(0, 0), min(len(P) - 1, k + 8)):
        if P[i][1] < 16.9: continue
        a, b = P[i], P[i + 1]; na, nb = N[i], N[i + 1]
        ha, hb = meia_canal(i, k) + extra, meia_canal(i + 1, k) + extra
        q.append([(a[0] - na[0] * ha, a[1] - na[1] * ha), (a[0] + na[0] * ha, a[1] + na[1] * ha), (b[0] + nb[0] * hb, b[1] + nb[1] * hb), (b[0] - nb[0] * hb, b[1] - nb[1] * hb)])
    return q


def _circulo_poly(n=120, r=R_LAGOA):
    return [(IN.CRAT[0] + r * math.cos(2 * PI * i / n), IN.CRAT[1] + r * math.sin(2 * PI * i / n)) for i in range(n)]


def canal_tan(x, z):
    """v155: (tx, tz, distância) do ponto mais próximo do eixo do canal"""
    P = canal_pts(); best = 1e9; tg = (0.0, 1.0)
    for (ax, az), (bx, bz) in zip(P, P[1:]):
        dx, dz = bx - ax, bz - az; l = math.hypot(dx, dz) or 1.0
        t = min(1.0, max(0.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-12)))
        d = math.hypot(x - ax - t * dx, z - az - t * dz)
        if d < best: best = d; tg = (dx / l, dz / l)
    return tg[0], tg[1], best


def dist_corredor(x, z):
    """distância ao eixo do canal (só o trecho depois do túnel)"""
    P = canal_pts(); best = 1e9
    for (ax, az), (bx, bz) in zip(P, P[1:]):
        dx, dz = bx - ax, bz - az
        t = min(1.0, max(0.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-12)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def _clip_fora_circulo(tris, r=R_LAGOA):
    """tris: lista de triângulos [3 vetores de 10 números]; devolve só o que está FORA do círculo de raio r em torno da lagoa (x = v[0], z = v[2])"""
    circ = _circulo_poly(r=r)
    res = []
    for tri in tris:
        rem = [np.asarray(v, float) for v in tri]
        c = np.mean([(v[0] - IN.CRAT[0]) ** 2 + (v[2] - IN.CRAT[1]) ** 2 for v in rem])
        if min((v[0] - IN.CRAT[0]) ** 2 + (v[2] - IN.CRAT[1]) ** 2 for v in rem) > (r + .2) ** 2:
            res.append(rem); continue
        fora = []
        for e in range(len(circ)):
            a, b = circ[e], circ[(e + 1) % len(circ)]
            ins, outp = _dividir(rem, a, b)
            if len(outp) >= 3: fora.append(outp)
            rem = ins
            if len(rem) < 3: break
        for pol in fora:
            for t in range(1, len(pol) - 1): res.append([pol[0], pol[t], pol[t + 1]])
    return res


def _raio_fundo_canal():
    """v166: raio (a partir do centro da lagoa) em que o fundo da lagoa (IN.leito) chega ao fundo do canal (BED_Y): daí para dentro a lagoa é mais funda"""
    lo, hi = R_LAGOA - 3.0, R_LAGOA
    for _ in range(40):
        md = (lo + hi) / 2
        if IN.leito(IN.CRAT[0] + md, IN.CRAT[1]) < BED_Y: lo = md
        else: hi = md
    return (lo + hi) / 2


def _achatar_labio(m, k):
    """v166: na boca do canal o fundo da lagoa sobe até y = 0 na borda (leito) e furava a água do canal como uma faixa de terra.
    Dentro do corredor do canal (encolhido 15 cm para não pegar as paredes) todo vértice acima do fundo do canal desce até ele."""
    quads = corredor_quads(-.15)
    cx, cz = IN.CRAT[0], IN.CRAT[1]; tot = [0]
    def fn(A):
        V = A[:, :, :3].astype(float)
        rr = np.hypot(V[:, :, 0] - cx, V[:, :, 2] - cz)
        cand = (V[:, :, 1] > BED_Y + 1e-3) & (V[:, :, 1] < .45) & (rr > R_LAGOA - 3.0) & (rr < R_LAGOA + 1.2) & (V[:, :, 2] > 24.0) & (V[:, :, 2] < 38.0)
        if not cand.any(): return A
        dentro = np.zeros(cand.shape, bool)
        for q in quads:
            a = np.array(q); sg = 1.0 if sum(a[i][0] * a[(i + 1) % 4][1] - a[(i + 1) % 4][0] * a[i][1] for i in range(4)) >= 0 else -1.0
            ok = cand.copy()
            for e in range(4):
                p0, p1 = a[e], a[(e + 1) % 4]
                ok &= sg * ((p1[0] - p0[0]) * (V[:, :, 2] - p0[1]) - (p1[1] - p0[1]) * (V[:, :, 0] - p0[0])) >= 0
            dentro |= ok
        if not dentro.any(): return A
        tot[0] += int(dentro.sum())
        B = A.copy(); Y = B[:, :, 1]; Y[dentro] = BED_Y
        return B
    _em_todas_as_camadas(m, fn)
    return tot[0]


def canal(G):
    m = G['mundo']; agua = G['agua']
    P = canal_pts(); N = _normais(P); k = _cruza(P)
    r_bed = _raio_fundo_canal()
    print('ilha do rio: raio em que o fundo da lagoa encosta no do canal', round(r_bed, 3), '| vértices do lábio achatados', _achatar_labio(m, k))
    # ---- paredes de pedra dos dois lados (do fundo até o nível do piso, que desce junto com a borda da lagoa) e coping
    cops = {}
    for s in (-1, 1):
        z_ini = float(zfS(XT + s * RW)) + .2
        pb = []
        for i in range(0, k + 1):
            x, z = P[i]; h = meia_canal(i, k)
            if z < z_ini: continue
            bx, bz = x + s * N[i][0] * h, z + s * N[i][1] * h
            topo = max(BED_Y, .02 + float(IN.leito(bx, bz)))
            pb.append((bx, bz, topo, i))
        # v162: pontos da borda (coping) para a faixa contínua de coping_lagoa. Só DEPOIS da ponte do canal (sem borda na entrada do túnel)
        cop = []
        for (bx_, bz_, ta_, i_) in pb:
            if P[i_][1] < BR_Z + 2.5 or ta_ <= .0: continue
            cop.append(((bx_ - s * N[i_][0] * .08, bz_ - s * N[i_][1] * .08), (bx_ + s * N[i_][0] * .5, bz_ + s * N[i_][1] * .5)))
        cops[s] = cop
        for (ax, az, ta, i), (bx, bz, tb, j) in zip(pb, pb[1:]):
            if ta - BED_Y < .02 and tb - BED_Y < .02: continue
            ym = ((BED_Y + ta) / 2, (BED_Y + tb) / 2)
            c = _pc(i // 2, 5, .9)
            tai, tbi = BED_Y + (ta - BED_Y) / 2, BED_Y + (tb - BED_Y) / 2
            _qo(m, (ax, BED_Y, az), (bx, BED_Y, bz), (bx, tbi, bz), (ax, tai, az), c, PEDRA, (-s * N[i][0], 0, -s * N[i][1]))
            _qo(m, (ax, tai, az), (bx, tbi, bz), (bx, tb, bz), (ax, ta, az), mulc(c, 1.1), PEDRA, (-s * N[i][0], 0, -s * N[i][1]))
        # fecha a ponta da parede (onde ela chega à borda da lagoa)
        if pb:
            ax, az, ta, i = pb[-1]
            if ta - BED_Y > .03:
                _qo(m, (ax, BED_Y, az), (ax, ta, az), (ax - s * N[i][0] * .3, ta, az - s * N[i][1] * .3), (ax - s * N[i][0] * .3, BED_Y, az - s * N[i][1] * .3), 0x707a7e, PEDRA, (N[i][2], 0, N[i][3]))
    G['canal_cop'] = cops
    # ---- leito e água (estendidos para dentro da lagoa e recortados no círculo)
    kk = min(len(P) - 1, k + 8)
    cols = np.linspace(-1.0, 1.0, 9)
    tris_leito, tris_agua = [], []
    def Vb(i, u, y=BED_Y):
        x, z = P[i]; nx, nz, tx, tz = N[i]; h = meia_canal(i, k)
        return np.array([x + nx * u * h, y, z + nz * u * h, 0, 1, 0, *rgb(mulc(BED_COL, .97 + .06 * (((i // 3) * 7 + int((u + 1) * 4) * 3) % 5) / 4)), LEITO], float)
    def Va(i, u):
        x, z = P[i]; nx, nz, tx, tz = N[i]; h = meia_canal(i, k)
        r = _raio_lagoa(x + nx * u * h, z + nz * u * h)
        d = dprof(u, h)
        return np.array([x + nx * u * h, WL, z + nz * u * h, d, 99.0, 0.0, .5 + .5 * tx, .5 + .5 * tz, 0.0, POOL], float)
    i0 = ZW0_I()
    for i in range(i0, kk):
        for a, b in zip(cols, cols[1:]):
            tris_leito += [[Vb(i, a), Vb(i, b), Vb(i + 1, b)], [Vb(i, a), Vb(i + 1, b), Vb(i + 1, a)]]
            tris_agua += [[Va(i, a), Va(i, b), Va(i + 1, b)], [Va(i, a), Va(i + 1, b), Va(i + 1, a)]]
    tl = _clip_fora_circulo(tris_leito, r_bed + .01); ta_ = _clip_fora_circulo(tris_agua)   # v166: o leito vai até onde a lagoa chega ao mesmo fundo (sem fresta)
    if tl:
        A = np.array([np.stack(t) for t in tl], np.float32).reshape(-1, 10)
        m.raw.append(A)
    if ta_:
        A = np.array([np.stack(t) for t in ta_], np.float32).reshape(-1, 10)
        agua.raw.append(A)
    print('ilha do rio: canal', len(P[:k + 1]), 'amostras até a lagoa; triângulos de água', len(ta_))
    return P[k]


def _suave(P, w=1.8):
    """v163: arredonda as quinas da polilinha (média por comprimento de arco, janela que encolhe nas pontas: as pontas ficam fixas)"""
    n = len(P)
    if n < 3: return list(P)
    sc = [0.0]
    for a, b in zip(P, P[1:]): sc.append(sc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    S = sc[-1]; out = []
    for i in range(n):
        ww = min(w, sc[i], S - sc[i])
        if ww < 1e-6: out.append(P[i]); continue
        xs = zs = 0.0; k = 0
        for j in range(n):
            if abs(sc[j] - sc[i]) <= ww: xs += P[j][0]; zs += P[j][1]; k += 1
        out.append((xs / k, zs / k))
    return out


def _fita(m, ini, ext, ybf, y_top, cor):
    """v162: faixa de pedra CONTÍNUA e lisa (uma peça só, sem emendas): ini/ext = polilinhas (x, z) do lado da água e do lado de fora,
    com o mesmo número de pontos; ybf(x, z) = altura da base. Mesmo material e cor da ponte"""
    ini, ext = _suave(ini), _suave(ext)
    n = len(ini)
    yb = lambda p: ybf(p[0], p[1])
    for i in range(n - 1):
        a0, a1, b0, b1 = ini[i], ini[i + 1], ext[i], ext[i + 1]
        _qo(m, (a0[0], y_top, a0[1]), (a1[0], y_top, a1[1]), (b1[0], y_top, b1[1]), (b0[0], y_top, b0[1]), mulc(cor, 1.14), PEDRA, (0, 1, 0))
        o_in = ((a0[0] - b0[0]) + (a1[0] - b1[0]), 0, (a0[1] - b0[1]) + (a1[1] - b1[1]))

        _qo(m, (a0[0], yb(a0), a0[1]), (a1[0], yb(a1), a1[1]), (a1[0], y_top, a1[1]), (a0[0], y_top, a0[1]), mulc(cor, .86), PEDRA, o_in)
        o_ex = (-o_in[0], 0, -o_in[2])
        _qo(m, (b0[0], yb(b0), b0[1]), (b1[0], yb(b1), b1[1]), (b1[0], y_top, b1[1]), (b0[0], y_top, b0[1]), mulc(cor, .9), PEDRA, o_ex)
    for k, k2 in ((0, 1), (n - 1, n - 2)):                       # tampas das pontas
        a, b = ini[k], ext[k]
        _qo(m, (a[0], yb(a), a[1]), (b[0], yb(b), b[1]), (b[0], y_top, b[1]), (a[0], y_top, a[1]), mulc(cor, .8), PEDRA,
            (ini[k][0] - ini[k2][0], 0, ini[k][1] - ini[k2][1]))


def _r_muro(cx, cz, a):
    """raio (a partir do centro da lagoa) em que o chão do nível 0 acaba no ângulo a, isto é, onde começa o muro da biblioteca; None se não há muro"""
    lim = R_LAGOA + .62
    r = 4.0
    while r <= lim:
        if IN.nivel(cx + r * math.cos(a), cz + r * math.sin(a)) != 0:
            lo, hi = r - .1, r
            for _ in range(18):
                md = (lo + hi) / 2
                if IN.nivel(cx + md * math.cos(a), cz + md * math.sin(a)) != 0: hi = md
                else: lo = md
            return hi
        r += .1
    return None


def coping_lagoa(G):
    """v162: a borda de pedra é UMA faixa contínua e lisa (mesmo material e cor da ponte), sem blocos separados:
    margem do rio do sul (depois da ponte grande até a borda da ilha) -> volta da lagoa (colada no pé do muro da biblioteca,
    arredondada na emenda) -> borda do canal, só depois da ponte do canal (sem borda na entrada do túnel).
    Duas faixas pelo lado oeste/leste + as duas margens do rio depois da ponte grande."""
    m = G['mundo']
    cx, cz = IN.CRAT[0], IN.CRAT[1]

    r_in0, r_out0, larg = R_LAGOA - .16, R_LAGOA + .62, .78
    y_top = .20
    HB, HBo = 3.64, 4.42                                   # margem do rio: borda de dentro e de fora (|x - cx|)
    cor = IN.PONTE_BASE
    ybot = lambda x, z: min(-.55, float(IN.leito(x, z)) - .25)
    ang = lambda x, z: math.atan2(z - cz, x - cx) % (2 * PI)
    P_ = lambda r, a: (cx + r * math.cos(a), cz + r * math.sin(a))
    a_rio = math.atan2(math.sqrt(r_in0 ** 2 - HB ** 2), HB)           # onde a margem de dentro do rio cruza o anel (~76°)

    # raio de fora do anel por ângulo: limitado pelo muro da biblioteca, depois suavizado (a borda de dentro fica lisa na emenda)
    NA = 720; da = 2 * PI / NA
    raw = []
    for i in range(NA):
        rw = _r_muro(cx, cz, i * da)
        raw.append(r_out0 if rw is None else min(r_out0, rw + .04))
    W = 6
    sm = [sum(raw[(i + k) % NA] for k in range(-W, W + 1)) / (2 * W + 1) for i in range(NA)]
    def interp(arr, a):
        t = (a % (2 * PI)) / da; i0 = int(t) % NA; f = t - int(t)
        return arr[i0] * (1 - f) + arr[(i0 + 1) % NA] * f
    def par(a):                                              # (raio de dentro, raio de fora) no ângulo a
        s_ = interp(sm, a)
        return s_ - larg, max(s_, interp(raw, a))
    def arco(aA, aB):
        n = max(2, int(math.ceil((aB - aA) / da)))
        ini, ext = [], []
        for i in range(n + 1):
            a = aA + (aB - aA) * i / n
            ri, ro = par(a)
            ini.append(P_(ri, a)); ext.append(P_(ro, a))
        return ini, ext
    def liga(p, q, n=10):                                    # emenda suave (smoothstep) entre dois pares de pontos

        out = []
        for k in range(1, n):
            t = k / n; t = t * t * (3 - 2 * t)
            out.append(tuple((p[j][0] + (q[j][0] - p[j][0]) * t, p[j][1] + (q[j][1] - p[j][1]) * t) for j in (0, 1)))
        return out

    cops = G.get('canal_cop', {})
    ok_canal = len(cops) == 2 and all(len(v) > 1 for v in cops.values())
    if ok_canal:
        # lado oeste = o de menor ângulo na lagoa
        fim_ang = {s: ang((v[-1][0][0] + v[-1][1][0]) / 2, (v[-1][0][1] + v[-1][1][1]) / 2) for s, v in cops.items()}
        s_w, s_e = sorted(cops, key=lambda s: fim_ang[s])
        a_cw, a_ce = fim_ang[s_w], fim_ang[s_e]
    else:
        a_cw, a_ce = math.radians(213), math.radians(244)

    def margem(s, z0, z1, ini0=None, ext0=None):
        """margem do rio (lado s) entre z0 e z1; ini0/ext0 = pontos finais do anel, para a emenda sair do anel sem degrau"""
        n = max(2, int(round((z1 - z0) / .2)))
        ini, ext = [], []
        dx0 = abs(ext0[0] - cx) if ext0 else HBo
        zo0 = ext0[1] if ext0 else z0
        for k in range(n + 1):
            t = k / n
            zi = z0 + (z1 - z0) * t
            zo = zo0 + (z1 - zo0) * t
            w = max(0.0, 1.0 - (zo - zo0) / 1.6); w = w * w * (3 - 2 * w)
            ini.append((cx + s * HB, zi)); ext.append((cx + s * (HBo + (dx0 - HBo) * w), zo))
        return ini, ext

    z_pn = IN.PONTE_Z - 2.35; z_ps = IN.PONTE_Z + 2.35; z_fim = IN.RIO_FIM - .05
    # ---- faixa A: margem oeste do rio (norte da ponte) -> anel pelo oeste -> borda oeste do canal (do lago até a ponte do canal)

    ring1_i, ring1_e = arco(PI - a_rio, a_cw)
    ini_b, ext_b = margem(-1, ring1_i[0][1], z_pn, ring1_i[0], ring1_e[0])
    # a margem vai de cima (lago) para baixo (ponte): inverte para ficar do sul para o norte e emendar no anel
    ini_b, ext_b = ini_b[::-1], ext_b[::-1]
    ini_A = ini_b + ring1_i[1:]; ext_A = ext_b + ring1_e[1:]
    if ok_canal:
        cw = cops[s_w]
        pI, pE = ini_A[-1], ext_A[-1]
        j = liga((pI, pE), (cw[-1][0], cw[-1][1]))
        ini_A += [q[0] for q in j] + [cw[-1 - k][0] for k in range(len(cw))]
        ext_A += [q[1] for q in j] + [cw[-1 - k][1] for k in range(len(cw))]
    _fita(m, ini_A, ext_A, ybot, y_top, cor)

    # ---- faixa B: borda leste do canal (da ponte do canal até o lago) -> anel pelo norte e leste -> margem leste do rio
    ring2_i, ring2_e = arco(a_ce, 2 * PI + a_rio)
    ini_B, ext_B = [], []
    if ok_canal:
        ce = cops[s_e]
        ini_B = [c[0] for c in ce]; ext_B = [c[1] for c in ce]
        j = liga((ce[-1][0], ce[-1][1]), (ring2_i[0], ring2_e[0]))
        ini_B += [q[0] for q in j]; ext_B += [q[1] for q in j]
    ini_B += ring2_i; ext_B += ring2_e
    mi, me = margem(1, ring2_i[-1][1], z_pn, ring2_i[-1], ring2_e[-1])
    ini_B += mi[1:]; ext_B += me[1:]
    _fita(m, ini_B, ext_B, ybot, y_top, cor)

    # ---- margens do rio depois da ponte grande, até a borda da ilha (cachoeira)
    for s in (-1, 1):
        mi, me = margem(s, z_ps, z_fim)
        _fita(m, mi, me, ybot, y_top, cor)
    print('ilha do rio: borda da lagoa em faixas contínuas; pontos', len(ini_A) + len(ini_B))

def ZW0_I():
    """v154: primeira amostra do canal (z >= 16,7): a água do túnel termina exatamente nela (sem faixa dupla nem fresta)"""
    return next(i for i, p in enumerate(canal_pts()) if p[1] >= 16.7)


def agua_tunel(G):
    """a água do túnel: uma faixa só, do fim do rio da ilha até o começo do canal (mesma pintura e mesma correnteza)"""
    agua = G['agua']
    z0 = Z_JUNTA; z1 = canal_pts()[ZW0_I()][1]
    zs = np.arange(z0, z1 + 1e-6, 1.0)
    if zs[-1] < z1: zs = np.append(zs, z1)
    cols = np.linspace(-1.0, 1.0, 9)
    def V(z, u):
        d = dprof(u, RW)
        return (XT + u * RW, WL, z, d, 99.0, 0.0, .5, 1.0, 0.0, POOL)
    rows = []
    for a_, b_ in zip(zs, zs[1:]):
        for ua, ub in zip(cols, cols[1:]):
            q = [V(a_, ua), V(a_, ub), V(b_, ub), V(b_, ua)]
            for t in (0, 1, 2, 0, 2, 3): rows.append(q[t])
    agua.raw.append(np.array(rows, np.float32))




# ------------------------------------------------------------------ vegetação e detalhes da ilha
def _longe_da_agua(x, z, folga=2.2):
    return float(leito(x, z)) > -.001 and all(float(leito(x + dx, z + dz)) > -.001 for dx, dz in
                                              ((folga, 0), (-folga, 0), (0, folga), (0, -folga), (folga * .7, folga * .7), (-folga * .7, -folga * .7)))


def _livre(x, z):
    """ponto de gramado onde pode crescer algo: dentro da ilha, longe da água, do penhasco, do corredor do túnel e da beira da plataforma"""
    import trilha_ilha as TI
    if not dentro(x, z, 3.0) or TI.dist(x, z) < 2.0: return False
    if z < -66.0: return False
    if IN.nivel(x, z) >= 0 or IN.nivel(x, z + 3.0) >= 0 or IN.nivel(x + 2.5, z) >= 0 or IN.nivel(x - 2.5, z) >= 0: return False
    if abs(x - XT) < HT + 1.6 and z > -34.0: return False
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
        pos.append((x, z)); feitas += 1          # as árvores (cerejeiras) agora vêm de floresta.py
        if feitas >= 18: break
    enfeites_praia(m)
    # juncos e pedrinhas na beira do rio
    for s in np.arange(0, S_FIM - 4.0, 1.7):
        i = min(len(RIO) - 2, int(s / (S_FIM / (len(RIO) - 1))))
        (ax, az), (bx, bz) = RIO[i], RIO[i + 1]
        dx, dz = bx - ax, bz - az; l = math.hypot(dx, dz) + 1e-9; nx, nz = -dz / l, dx / l
        for lado in (-1, 1):
            if RR.random() < .55: continue
            w = meia_largura(s) + RR.uniform(.35, .9)
            x, z = ax + nx * w * lado, az + nz * w * lado

            if not dentro(x, z, 1.5) or IN.nivel(x, z) >= 0 or z < -64.5 or float(leito(x, z)) < -.1: continue
            if RR.random() < .45:
                m.bola(x, TOPO + .05, z, RR.uniform(.18, .38), RR.choice([0xfff1dc, 0xf6d9d0, 0xe9def5]), 0, 6, 4, .7)
    print('ilha do rio: árvores', feitas)


BRIDGE_PL = []
BR_Z, BR_M, BR_H = 20.4, 4.0, 1.3       # v154: eixo na altura da porta da biblioteca (z = 20), meio vão e altura do arco


def _alt_ponte(x):
    return BR_H * (1 - ((x - XT) / BR_M) ** 2)


def ponte_canal(G):
    """v154: a MESMA ponte de pedra em arco da ilha nova (tabuleiro em 3 faixas, meio-fio, mureta e balaústres), reta e alinhada com a porta"""
    m = G['mundo']; z = BR_Z; M = BR_M; H = BR_H
    n = 26; passo = 2 * M / n
    pecas = []
    for i in range(n):
        a = -M + i * passo; b = a + passo
        pecas.append((XT + a, XT + b, H * (1 - (a / M) ** 2), H * (1 - (b / M) ** 2)))
    for i, (x0, x1, y0, y1) in enumerate(pecas):
        q = lambda za, zb: [(x0, za), (x1, za), (x1, zb), (x0, zb)]
        ys = [y0, y1, y1, y0]
        IN._bloco(m, q(z - 1.9, z + 1.9), [y - 0.45 for y in ys], [y - 0.03 for y in ys], IN.PONTE_BASE)
        larg = [-1.85, -0.75 + 0.35 * (i % 2), 0.45 + 0.35 * (i % 2), 1.85]
        for j, (za, zb) in enumerate(zip(larg, larg[1:])):
            IN._bloco(m, q(z + za + 0.002, z + zb - 0.002), [y - 0.1 for y in ys], [y + 0.04 for y in ys], IN._cor_ponte(i, j, 21))
        for s_, (za, zb) in enumerate(((z - 2.25, z - 1.85), (z + 1.85, z + 2.25))):
            IN._bloco(m, q(za, zb), [y - 0.6 for y in ys], [y + 0.2 for y in ys], IN._cor_ponte(i, s_, 22))
            IN._bloco(m, q(za - 0.03, zb + 0.03), [y + 0.78 for y in ys], [y + 0.98 for y in ys], IN._cor_ponte(i // 2, s_, 23))
        if i % 3 == 0:
            for s_ in (-2.05, 2.05):
                m.torno(x0, y0, z + s_, [(0.17, 0), (0.1, 0.25), (0.15, 0.55), (0.11, 0.82)], IN.PONTE_BASE, PEDRA, 10)
    for sx in (-1, 1):
        for sz in (-2.05, 2.05):
            IN._pilar(m, XT + sx * M, 0.0, z + sz, 1.0, IN.PONTE_PEDRAS, IN.PONTE_BASE, IN.PONTE_BASE)
    # chão andável: fatias de 25 cm (registradas DEPOIS do corte do canal, ver construir)
    BRIDGE_PL.clear()
    xf = np.arange(XT - M, XT + M - 1e-6, .25)
    for a in xf:
        b = a + .25
        BRIDGE_PL.append((float(a), float(b), z - 1.85, z + 1.85, round(_alt_ponte((a + b) / 2) + .03, 3)))
    # as muretas seguram quem anda
    for sg in (-1, 1):
        G['col_ext'](XT, z + sg * 2.05, M, .2, ytopo=H + 1.0)
    return XT, z


# ------------------------------------------------------------------ chão andável da ilha (o que se vê é o que se pisa)
def plataformas_ilha(PL):
    n0 = len(PL)
    def y_at(x, z): return TOPO + float(leito(x, z))
    def tem(x, z): return dentro(x, z, .35) and z > -67.2 and IN.nivel(x, z) < 0 and z < float(zfN(x)) - .05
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
    n1 = len(PL)
    # o túnel: leito (dá para vadear) e banquetas de pedra dos dois lados
    z0 = min(float(zfN(XT - HT)), float(zfN(XT + HT))) - .02; z1 = max(float(zfS(XT - HT)), float(zfS(XT + HT))) + .02
    PL.append((XT - RW, XT + RW, z0, z1, round(BED_Y + .02, 3)))
    for s_ in (-1, 1):
        xa, xb = sorted((XT + s_ * RW, XT + s_ * HT))
        PL.append((xa, xb, z0, z1, 0.0))
    # o canal: tira do piso da praça o que cai na água e põe o leito andável no lugar
    P = canal_pts(); N = _normais(P); k = _cruza(P)
    cortadas = 0
    out = []
    for (x0, x1, za, zb, y) in PL[:n0]:
        # só o chão de BAIXO (y ~ 0) é cortado pelo canal. Os andares de cima passam POR CIMA do túnel: cortá-los
        # também deixava buracos sem colisão na plataforma da casa
        if y < -.45 or y > .5 or zb < float(zfS(XT)) - .5: out.append((x0, x1, za, zb, y)); continue
        lo, hi = 1e9, -1e9
        for i in range(0, min(len(P), k + 8)):
            xp, zp = P[i]
            if zp < za - .4 or zp > zb + .4: continue
            hx = (meia_canal(i, k) + .55) / max(abs(N[i][3]), .35)
            lo = min(lo, xp - hx); hi = max(hi, xp + hx)
        if lo > hi or hi <= x0 or lo >= x1: out.append((x0, x1, za, zb, y)); continue
        cortadas += 1
        if lo - x0 > .05: out.append((x0, lo, za, zb, y))
        if x1 - hi > .05: out.append((hi, x1, za, zb, y))
    PL[:n0] = out
    for i in range(0, k):
        (xa_, za_), (xb_, zb_) = P[i], P[i + 1]
        if za_ < float(zfS(XT)) - .3: continue
        h = meia_canal(i, k) - .05
        PL.append((min(xa_, xb_) - h, max(xa_, xb_) + h, za_, zb_ + .01, round(BED_Y + .02, 3)))
    print('ilha do rio: plataformas', len(PL) - n0, '| plataformas da praça cortadas no canal', cortadas)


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


PAREDE = (103 / 255, 110 / 255, 114 / 255)      # cor da parede da praça ao redor do arco (código CASCA)


def _igualar_parede(m, i0):
    """v154: o arco/portal da fachada tinha pedra clara e outro material; agora usa a cor e o material da parede ao redor"""
    A = np.array(m.v[i0:], dtype=float).reshape(-1, 3, 10)
    if not len(A): return
    pedra = np.abs(A[:, 0, 9] - PEDRA) < .003
    lum = (A[:, :, 6:9] * np.array([.3, .59, .11])).sum(2).mean(1)
    f = np.clip(1 + .45 * (lum / .54 - 1), .78, 1.22)
    for k in np.nonzero(pedra)[0]:
        for v in range(3):
            A[k, v, 6:9] = np.clip(np.array(PAREDE) * f[k], 0, 1); A[k, v, 9] = CASCA
    m.v[i0:] = [tuple(v) for tr in A for v in tr]
    print('ilha do rio: triângulos da fachada com a cor da parede', int(pedra.sum()))


REMENDOS = [(5.3, 6.9, 19.6), (13.0, 15.2, 18.7), (15.2, 18.6, None)]


def _remendos_piso(m):
    """v154/v160: buracos no piso da praça ao lado da boca sul do túnel (dava para ver por dentro).
    v160: os remendos agora começam na própria frente enviesada da boca (zfS), sem fresta entre a pedra e a grama"""
    for x0, x1, zmax in REMENDOS:
        za, zb = float(zfS(x0)) - .15, float(zfS(x1)) - .15
        zc = (float(zfS(x1)) + .9) if zmax is None else zmax            # a última faixa é só a beira do piso, depois do canto direito
        zd = (float(zfS(x0)) + .9) if zmax is None else zmax
        cx, cz = (x0 + x1) / 2, (min(za, zb) + max(zc, zd)) / 2
        _qo(m, (x0, 0.0, za), (x1, 0.0, zb), (x1, 0.0, zc), (x0, 0.0, zd), IN._cor_relva(cx, cz), RELVA, (0, 1, 0))     # v159: gramado


def construir(G):
    """chamado por gen_casa.py no fim de tudo (depois de finalizar a biblioteca)"""
    m = G['mundo']; agua = G['agua']
    antes = len(m.v)
    # 1) casca antiga: abre o vão do arco DENTRO da parede (norte e sul), tira a cerca da ronda e abre o canal no piso da praça
    print('ilha do rio: triângulos da parede abertos no vão', _abrir_vao(m))
    print('ilha do rio: triângulos de cerca tirados', _abrir_cerca(m))
    print('ilha do rio: triângulos de piso cortados no canal', _cortar_piso(m, corredor_quads(0.0), BED_Y - .2, .5))
    # 2) a ilha
    import portal_magico
    chao(m); entrada_canal(m); corpo(m); agua_chao(agua); portal_magico.agua(agua)
    penhasco(G); portal_magico.construir(G)
    decorar_leito(m)
    import rocha_unica; rocha_unica.construir(G)
    vegetacao(G)
    i_f = len(m.v)
    fachada(G, 'N'); fachada(G, 'S')
    _igualar_parede(m, i_f)
    _remendos_piso(m)
    tunel(G)
    canal(G)
    coping_lagoa(G)
    agua_tunel(G)
    ponte_canal(G)
    # as paredes do túnel seguram quem anda (sem grade nas bocas: dá para entrar e sair livremente)
    zc = (float(zfN(XT)) + float(zfS(XT))) / 2; meio = (float(zfS(XT)) - float(zfN(XT))) / 2
    for s_ in (-1, 1):
        G['col_ext'](XT + s_ * (HT + .45), zc, .45, meio, ytopo=6.5)
    plataformas_ilha(G['reino'].PLATAFORMAS)
    import trilha_ilha; trilha_ilha.construir(G)
    areia_transicao(m)
    import fluxo_rio
    campo = fluxo_rio.Campo(); print('correnteza: vértices de água marcados', campo.marcar(agua))
    fluxo_rio.gravar_kotlin()
    import arco_caverna; arco_caverna.construir(G)     # portal de pedra entre a plataforma e a muralha
    G['reino'].PLATAFORMAS.extend(BRIDGE_PL)      # v153: a ponte entra DEPOIS dos cortes do canal (antes eles a apagavam: o boneco atravessava)
    print('ilha do rio: triângulos extras', (len(m.v) - antes) // 3 + sum(len(r) for r in m.raw) // 3)
