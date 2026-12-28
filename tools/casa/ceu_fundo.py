# -*- coding: utf-8 -*-
"""Fundo do céu (cubemap com a Via Láctea), galáxias e nebulosas -> assets/g/ceu_*.jpg
Uso: python3 ceu_fundo.py [fundo|objetos]"""
import os, sys, math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g')
N = 1280                                     # lado de cada face do cubemap
f4 = np.float32
_TAB = np.random.RandomState(1).rand(128, 128, 128).astype(f4)


def ruido(x, y, z):
    xi = np.floor(x); yi = np.floor(y); zi = np.floor(z)
    fx = (x - xi).astype(f4); fy = (y - yi).astype(f4); fz = (z - zi).astype(f4)
    fx *= fx * (3 - 2 * fx); fy *= fy * (3 - 2 * fy); fz *= fz * (3 - 2 * fz)
    i = xi.astype(np.int32) & 127; j = yi.astype(np.int32) & 127; k = zi.astype(np.int32) & 127
    a = (i << 14) | (j << 7) | k
    i1 = (i + 1) & 127; j1 = (j + 1) & 127; k1 = (k + 1) & 127
    t = _TAB.ravel()
    def L(p, q, w): return p + (q - p) * w
    v00 = L(t[a], t[(i1 << 14) | (j << 7) | k], fx)
    v10 = L(t[(i << 14) | (j1 << 7) | k], t[(i1 << 14) | (j1 << 7) | k], fx)
    v01 = L(t[(i << 14) | (j << 7) | k1], t[(i1 << 14) | (j << 7) | k1], fx)
    v11 = L(t[(i << 14) | (j1 << 7) | k1], t[(i1 << 14) | (j1 << 7) | k1], fx)
    return L(L(v00, v10, fy), L(v01, v11, fy), fz)


def fbm(x, y, z, oct=6, ganho=.55):
    v = 0; a = 1.0; s = 0
    for o in range(oct):
        m = 2.03 ** o
        v = v + a * ruido(x * m + o * 17.3, y * m + o * 5.1, z * m + o * 11.7); s += a; a *= ganho
    return v / s


def cor(h):
    return np.array(((h >> 16) & 255, (h >> 8) & 255, h & 255), f4) / 255


def direcao(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array((math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)), f4)


# ---------------------------------------------------------------- cubemap
POLO = np.array((.35, .82, .45), f4); POLO /= np.linalg.norm(POLO)
CENTRO = direcao(350, -18); CENTRO -= POLO * float(CENTRO @ POLO); CENTRO /= np.linalg.norm(CENTRO)
LADO = np.cross(POLO, CENTRO).astype(f4)


def face_dirs(face):
    g = ((np.arange(N, dtype=f4) + .5) / N) * 2 - 1
    a, b = np.meshgrid(g, g); u = np.ones_like(a)
    d = [(u, -b, -a), (-u, -b, a), (a, u, b), (a, -u, -b), (a, -b, u), (-a, -b, -u)][face]
    r = np.sqrt(1 + a * a + b * b)
    return d[0] / r, d[1] / r, d[2] / r


def projetar(face, d):
    """direções (n,3) -> (coluna, linha, máscara) na face"""
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    ma, a, b = [(x, -z, -y), (-x, z, -y), (y, x, z), (-y, x, -z), (z, x, -y), (-z, -x, -y)][face]
    ok = (ma > 0) & (np.abs(a) <= ma) & (np.abs(b) <= ma)
    m = np.where(ok, ma, 1)
    return (a / m + 1) * .5 * N - .5, (b / m + 1) * .5 * N - .5, ok


def pontos(img, face, d, c):
    """soma pontinhos suaves (bilinear) numa face"""
    px, py, ok = projetar(face, d)
    px = px[ok]; py = py[ok]; c = c[ok]
    x0 = np.floor(px).astype(int); y0 = np.floor(py).astype(int); fx = px - x0; fy = py - y0
    for dx in (0, 1):
        for dy in (0, 1):
            w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy)
            xx = np.clip(x0 + dx, 0, N - 1); yy = np.clip(y0 + dy, 0, N - 1)
            np.add.at(img, (yy, xx), c * w[:, None].astype(f4))


def estrelas_fundo():
    r = np.random.RandomState(42)
    cores = np.array([cor(h) for h in (0xffffff, 0xbcd2ff, 0x9ab8ff, 0xfff0d0, 0xffd8a8, 0xffb890)], f4)
    # espalhadas pelo céu todo
    d = r.randn(90000, 3).astype(f4); d /= np.linalg.norm(d, axis=1)[:, None]
    # concentradas na faixa da galáxia (mais ainda perto do centro)
    ang = np.where(r.rand(260000) < .45, r.randn(260000) * .75, r.rand(260000) * 2 * np.pi).astype(f4)
    b = (r.laplace(0, .065, 260000) * (1 + .7 * np.exp(-(np.angle(np.exp(1j * ang)) / .5) ** 2))).astype(f4)
    b *= 1.15
    e = CENTRO[None] * np.cos(ang)[:, None] + LADO[None] * np.sin(ang)[:, None]
    e = e * np.cos(b)[:, None] + POLO[None] * np.sin(b)[:, None]
    d = np.concatenate([d, e]).astype(f4)
    br = (.10 + .75 * r.rand(len(d)) ** 7).astype(f4)
    br[90000:] *= .75
    return d, cores[r.randint(0, 6, len(d))] * br[:, None]


def galaxias_distantes():
    """milhares de galáxias minúsculas ao fundo: manchinhas inclinadas, cada uma de um jeito"""
    r = np.random.RandomState(9)
    D, C = [], []
    for _ in range(420):
        c = r.randn(3); c /= np.linalg.norm(c)
        if abs(c @ POLO) < .28: continue
        u = np.cross(c, r.randn(3)); u /= np.linalg.norm(u); v = np.cross(c, u)
        tam = .0016 + .0075 * r.rand() ** 4; ach = .18 + .6 * r.rand()
        n = int(30 + tam * 9000)
        g = r.randn(n, 2) * (tam * .5, tam * .5 * ach)
        D.append(c + g[:, :1] * u + g[:, 1:] * v)
        tom = cor((0xffd9b0, 0xb8ccff, 0xf0c8ff, 0xfff4e0)[r.randint(4)])
        C.append(np.tile(tom * (.07 + .10 * r.rand()), (n, 1)))
    d = np.concatenate(D).astype(f4); d /= np.linalg.norm(d, axis=1)[:, None]
    return d, np.concatenate(C).astype(f4)


def fundo():
    ed, ec = estrelas_fundo(); gd, gc = galaxias_distantes()
    for face in range(6):
        x, y, z = face_dirs(face)
        lat = np.arcsin(np.clip(x * POLO[0] + y * POLO[1] + z * POLO[2], -1, 1))
        lon = np.arctan2(x * LADO[0] + y * LADO[1] + z * LADO[2], x * CENTRO[0] + y * CENTRO[1] + z * CENTRO[2])
        perto = np.exp(-(lon / .9) ** 2)                       # perto do centro galáctico
        # distorção para nada ficar liso nem redondo
        wx = fbm(x * 3, y * 3, z * 3, 5) - .5; wy = fbm(x * 3 + 31, y * 3, z * 3, 5) - .5; wz = fbm(x * 3, y * 3 + 47, z * 3, 5) - .5
        qx, qy, qz = x + wx * .30, y + wy * .30, z + wz * .30
        # céu fundo: azul-noite com manchas violeta e petróleo muito suaves
        n1 = fbm(qx * 1.6, qy * 1.6, qz * 1.6, 6); n2 = fbm(qx * 2.3 + 9, qy * 2.3, qz * 2.3, 6)
        img = np.empty((N, N, 3), f4); img[:] = cor(0x03040c)
        img += cor(0x2a1250) * np.clip((n1 - .48) * 2.6, 0, 1)[..., None] ** 1.5
        img += cor(0x07364a) * np.clip((n2 - .52) * 2.8, 0, 1)[..., None] ** 1.5
        # filamentos finos de gás, só onde as manchas estão
        fil = 1 - np.abs(fbm(qx * 5, qy * 5, qz * 5, 6, .6) * 2 - 1)
        img += cor(0x4a2a78) * (np.clip(fil - .78, 0, 1) * 2.2 * np.clip((n1 - .5) * 4, 0, 1))[..., None]
        img += cor(0x14627a) * (np.clip(fil - .80, 0, 1) * 2.2 * np.clip((n2 - .54) * 4, 0, 1))[..., None]
        # ------------------------------------------------ Via Láctea
        b = lat + wy * .16
        larg = .13 + .11 * perto
        faixa = np.exp(-(b / larg) ** 2); halo = np.exp(-np.abs(b) / (larg * 1.7))
        nuvens = fbm(qx * 9, qy * 9, qz * 9, 7, .62)
        dens = np.clip((nuvens - .34) * 2.6, 0, 1.4) * (.35 + 1.3 * fbm(x * 42, y * 42, z * 42, 4, .7))
        luz = faixa * (.07 + .34 * dens ** 1.6) * (.6 + .6 * perto) + halo * .045
        tom = cor(0x8ea2d8)[None, None] * (1 - perto[..., None]) + cor(0xffd9a8)[None, None] * perto[..., None]
        img += tom * luz[..., None]
        bojo = np.exp(-((lon / .30) ** 2 + (b / .15) ** 2))
        img += cor(0xffc888) * (bojo * (.16 + .30 * dens))[..., None]
        # regiões rosadas (nascimento de estrelas) e azuis
        h1 = fbm(qx * 14 + 3, qy * 14, qz * 14, 5, .6); h2 = fbm(qx * 11, qy * 11 + 8, qz * 11, 5, .6)
        img += cor(0xff3f7a) * (np.clip((h1 - .63) * 6, 0, 1) * faixa * .55)[..., None]
        img += cor(0x3f9cff) * (np.clip((h2 - .64) * 6, 0, 1) * faixa * .35)[..., None]
        # fendas escuras de poeira: manchas e fios rasgando o meio da faixa
        p1 = fbm(qx * 7 + 20, qy * 7, qz * 7, 7, .62)
        p2 = 1 - np.abs(fbm(qx * 12, qy * 12 + 4, qz * 12, 6, .6) * 2 - 1)
        centro_po = np.exp(-((lat + wx * .22 - .008) / (.045 + .035 * perto)) ** 2)
        poeira = np.clip(np.clip((p1 - .47) * 5, 0, 1) * centro_po + np.clip((p2 - .82) * 6, 0, 1) * faixa * .8, 0, 1)
        fica = 1 - poeira[..., None] * np.array((.72, .80, .86), f4)        # a poeira avermelha o que passa
        img *= fica
        # grão de estrelas da faixa
        gr = np.random.RandomState(100 + face).rand(N, N).astype(f4)
        grao = np.clip((gr - .935) * 15.4, 0, 1) ** 2 * ((faixa * (.3 + dens) + halo * .12) * 1.25)
        img += tom * (grao * (1 - poeira * .85))[..., None]
        st = np.zeros_like(img)
        pontos(st, face, ed, ec); pontos(st, face, gd, gc)
        img += st * (1 - poeira[..., None] * .7)
        img = 1 - np.exp(-img * 1.12)
        img += (np.random.RandomState(face).rand(N, N, 1).astype(f4) - .5) / 255   # sem degraus no escuro
        Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype('uint8')).resize((896, 896), Image.LANCZOS).save(os.path.join(OUT, 'ceu_fundo%d.jpg' % face), quality=90)
        print('face', face, flush=True)


# ---------------------------------------------------------------- objetos (somados ao céu: fundo preto)
def grade(n):
    g = ((np.arange(n, dtype=f4) + .5) / n) * 2 - 1
    return np.meshgrid(g, g)


def salvar(nome, img, n):
    x, y = grade(n)
    janela = np.clip((1 - np.sqrt(x * x + y * y)) / .22, 0, 1)
    img = np.clip(1 - np.exp(-img * 1.25), 0, 1) * (janela * janela * (3 - 2 * janela))[..., None]
    Image.fromarray((img * 255 + .5).astype('uint8')).save(os.path.join(OUT, 'ceu_%s.jpg' % nome), quality=90)
    print(nome, flush=True)


def salpicar(img, px, py, c, sigma=0):
    """pontos em coordenadas -1..1"""
    n = img.shape[0]; cam = np.zeros_like(img)
    x = ((px + 1) * .5 * n - .5); y = ((py + 1) * .5 * n - .5)
    ok = (x >= 0) & (x < n - 1) & (y >= 0) & (y < n - 1); x, y, c = x[ok], y[ok], c[ok]
    x0 = x.astype(int); y0 = y.astype(int); fx = x - x0; fy = y - y0
    for dx in (0, 1):
        for dy in (0, 1):
            w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy)
            np.add.at(cam, (y0 + dy, x0 + dx), (c * w[:, None]).astype(f4))
    if sigma: cam = gaussian_filter(cam, (sigma, sigma, 0))
    img += cam


def brilhantes(img, lista):
    """estrelas em primeiro plano com halo e raios"""
    n = img.shape[0]; x, y = grade(n)
    for px, py, r, c in lista:
        dx = (x - px) / r; dy = (y - py) / r; q = dx * dx + dy * dy
        v = np.exp(-q) * 1.6 + .16 / (1 + q * .5) * np.exp(-q / 60)
        v += (np.exp(-(dx / .22) ** 2 - (dy / 7) ** 2) + np.exp(-(dy / .22) ** 2 - (dx / 7) ** 2)) * .45
        img += cor(c) * v[..., None]


def galaxia(nome, n, seed, bracos=2, giro=3.4, inclin=.62, pa=.5, nucleo=0xffdca8, braco=0x86a8ff, hii=0xff5590, barra=0.0, largura=2.6):
    r = np.random.RandomState(seed)
    x, y = grade(n)
    ca, sa = math.cos(pa), math.sin(pa)
    u = (x * ca + y * sa) / .86; v = (-x * sa + y * ca) / (.86 * inclin)
    rad = np.sqrt(u * u + v * v); th = np.arctan2(v, u)
    wx = fbm(u * 5 + seed, v * 5, u * 0 + 1.5, 5) - .5; wy = fbm(u * 5, v * 5 + seed, u * 0 + 7.5, 5) - .5
    lr = np.log(rad + .06)
    fase = bracos * (th - giro * lr) + wx * 2.6
    onda = (.5 + .5 * np.cos(fase)) ** largura
    env = np.exp(-(rad / .50) ** 2)
    nuv = fbm(u * 13 + wx * 3, v * 13 + wy * 3, u * 0 + seed, 6, .62)
    img = np.zeros((n, n, 3), f4)
    img += cor(braco) * (env * (.10 + 1.25 * onda * np.clip((nuv - .28) * 2.4, 0, 1.3)) * np.clip(rad / .14, 0, 1))[..., None]
    img += cor(nucleo) * (np.exp(-(rad / .50) ** 2) * .14)[..., None]
    img += cor(nucleo) * (np.exp(-(rad / .115) ** 1.6) * 1.1 + np.exp(-(rad / .035) ** 2) * 1.6)[..., None]
    if barra:
        img += cor(nucleo) * (np.exp(-(u / barra) ** 4 - (v / (barra * .22)) ** 2) * .75)[..., None]
    # faixas de poeira acompanhando a borda de dentro dos braços
    po = (.5 + .5 * np.cos(fase + 1.25)) ** 5
    fios = fbm(u * 24 + wy * 5, v * 24 + wx * 5, u * 0 + 3.3, 6, .65)
    poeira = np.clip(po * np.clip((fios - .40) * 4.5, 0, 1) * np.exp(-(rad / .62) ** 2) * np.clip((rad - .05) / .08, 0, 1), 0, 1)
    img *= 1 - poeira[..., None] * np.array((.62, .74, .80), f4)
    # milhares de estrelas e berçários presos aos braços
    def nos_bracos(q, espalha, rmax=.9):
        rr = .06 + rmax * r.rand(q) ** 1.35
        k = r.randint(bracos, size=q)
        t = giro * np.log(rr + .06) + k * 2 * np.pi / bracos + r.randn(q) * espalha / bracos
        a = rr * np.cos(t) * .86; b = rr * np.sin(t) * .86 * inclin
        return a * ca - b * sa, a * sa + b * ca, rr
    px, py, rr = nos_bracos(16000, .55)
    tons = np.array([cor(h) for h in (0xffffff, 0xa8c4ff, 0xd0e0ff, 0xffe8c8)], f4)
    salpicar(img, px, py, tons[r.randint(4, size=len(px))] * (.12 + 1.0 * r.rand(len(px)) ** 6)[:, None] * np.exp(-rr / .7)[:, None])
    cx, cy, _ = nos_bracos(70, .22, .66)
    for i in range(len(cx)):
        m = int(r.randint(25, 110)); s = .006 + .012 * r.rand()
        rosa = r.rand() < .65
        salpicar(img, cx[i] + r.randn(m) * s, cy[i] + r.randn(m) * s * .8, np.tile(cor(hii if rosa else 0x9ecbff) * .34, (m, 1)), 1.1)
    q = 9000; a = r.randn(q) * .27; b = r.randn(q) * .27
    px = a * ca - b * inclin * sa; py = a * sa + b * inclin * ca
    salpicar(img, px, py, np.tile(cor(nucleo) * .11, (q, 1)) * r.rand(q)[:, None])
    # estrelas da nossa galáxia passando na frente
    for _ in range(int(n / 90)):
        a = r.rand() * 7; d = .25 + .65 * r.rand()
        brilhantes(img, [(d * math.cos(a), d * math.sin(a), .0022 + .003 * r.rand() ** 3, (0xffffff, 0xbcd4ff, 0xffe0b0)[r.randint(3)])])
    salvar(nome, img, n)


def sombrero(n):
    r = np.random.RandomState(12); x, y = grade(n)
    pa = -.22; ca, sa = math.cos(pa), math.sin(pa)
    u = x * ca + y * sa; v = -x * sa + y * ca
    img = np.zeros((n, n, 3), f4)
    halo = np.sqrt((u / 1.0) ** 2 + (v / .62) ** 2)
    img += cor(0xffe2bc) * (np.exp(-halo / .17) * .55 + np.exp(-(halo / .09) ** 2) * .9)[..., None]
    disco = np.sqrt(u * u + (v / .19) ** 2)
    nuv = fbm(u * 16, v * 70, u * 0 + 2, 6, .62)
    img += cor(0xc8c0e8) * (np.exp(-((disco - .50) / .19) ** 2) * (.25 + .9 * np.clip((nuv - .35) * 2.5, 0, 1)))[..., None]
    # o aro de poeira escura, passando na frente do bojo
    frente = np.clip((v + .012) / .03, 0, 1)
    aro = np.exp(-((disco - .56) / .085) ** 2) * frente + np.exp(-((v - .03) / .018) ** 2 - (u / .52) ** 4) * .7
    fios = fbm(u * 22, v * 110, u * 0 + 9, 6, .65)
    img *= 1 - np.clip(aro * (.55 + 1.4 * np.clip(fios - .35, 0, 1)), 0, .96)[..., None] * np.array((.9, .95, .98), f4)
    q = 7000; d = r.randn(q, 2) * (.22, .15)
    salpicar(img, d[:, 0] * ca - d[:, 1] * sa, d[:, 0] * sa + d[:, 1] * ca, np.tile(cor(0xfff0d8) * .35, (q, 1)) * r.rand(q)[:, None] ** 3)
    for _ in range(6):
        a = r.rand() * 7; d = .35 + .5 * r.rand()
        brilhantes(img, [(d * math.cos(a), d * math.sin(a), .004, 0xd8e4ff)])
    salvar('sombrero', img, n)


def galaxia_anel(n):
    r = np.random.RandomState(33); x, y = grade(n)
    u = x / .9; v = y / .7; rad = np.sqrt(u * u + v * v); th = np.arctan2(v, u)
    w = fbm(x * 7, y * 7, x * 0 + 4, 6, .6) - .5
    img = np.zeros((n, n, 3), f4)
    aro = np.exp(-((rad + w * .13 - .58) / .085) ** 2)
    nuv = fbm(x * 18, y * 18, x * 0 + 8, 6, .65)
    img += cor(0x68b4ff) * (aro * (.2 + 1.3 * np.clip((nuv - .38) * 3, 0, 1)))[..., None]
    img += cor(0xffd090) * (np.exp(-(rad / .12) ** 2) * 1.5 + np.exp(-(rad / .26) ** 2) * .25)[..., None]
    img += cor(0x9a70d0) * (np.exp(-((rad - .34) / .2) ** 2) * np.clip(fbm(x * 9, y * 9, x * 0, 5) - .45, 0, 1) * .9)[..., None]
    q = 6000; a = r.rand(q) * 2 * np.pi; d = .58 + r.randn(q) * .06
    salpicar(img, d * np.cos(a) * .9, d * np.sin(a) * .7, np.tile(cor(0xd8ecff), (q, 1)) * (r.rand(q) ** 5)[:, None])
    brilhantes(img, [(-.62, -.5, .006, 0xffffff), (.55, .62, .004, 0xffe0b0)])
    salvar('anelgal', img, n)


def nebulosa(n):
    """nebulosa de emissão: cavidade dourada e rosa, véus azul-petróleo e poeira escura"""
    r = np.random.RandomState(21); x, y = grade(n)
    wx = fbm(x * 2.2, y * 2.2, x * 0 + .5, 6) - .5; wy = fbm(x * 2.2 + 13, y * 2.2, x * 0 + 2.5, 6) - .5
    qx = x + wx * .50; qy = y + wy * .50
    rad = np.sqrt((qx * 1.05) ** 2 + (qy * 1.3) ** 2)
    a = fbm(qx * 3, qy * 3, x * 0 + 1, 8, .6); b = fbm(qx * 4.4 + 7, qy * 4.4, x * 0 + 5, 8, .62)
    fil = (1 - np.abs(fbm(qx * 6, qy * 6, x * 0 + 9, 7, .6) * 2 - 1)) ** 7
    fil2 = (1 - np.abs(fbm(qx * 11 + 3, qy * 11, x * 0 + 4, 6, .6) * 2 - 1)) ** 9
    env = np.exp(-(rad / .60) ** 3)
    grao = .55 + .9 * fbm(qx * 22, qy * 22, x * 0 + 14, 5, .7)
    img = np.zeros((n, n, 3), f4)
    img += cor(0x0d7890) * (env * np.clip((a - .34) * 2.2, 0, 1.2) ** 1.6 * grao)[..., None]
    img += cor(0xd0245e) * (np.exp(-((rad - .36) / .24) ** 2) * np.clip((b - .38) * 2.4, 0, 1.3) ** 1.6 * grao)[..., None]
    img += cor(0x6a2ab0) * (env * np.clip((b - .50) * 2.2, 0, 1) * np.clip(qx + .2, 0, 1))[..., None]
    miolo = np.exp(-((qx + .06) ** 2 + (qy - .02) ** 2) / .055)
    img += cor(0xffc46a) * (miolo * (.35 + 1.5 * np.clip((a - .42) * 2.6, 0, 1)))[..., None]
    img += cor(0xfff0d8) * (np.exp(-((qx + .05) ** 2 + qy ** 2) / .007) * .9)[..., None]
    img += cor(0xffd8a0) * (fil * env * .8)[..., None] + cor(0x6ff0ff) * (fil2 * env * .5)[..., None]
    # poeira escura com a beirada acesa
    d = fbm(qx * 3.6 + 30, qy * 3.6, x * 0 + 6, 8, .63)
    po = np.clip((d - .52) * 4, 0, 1) * np.exp(-(rad / .7) ** 4)
    borda = np.exp(-((d - .515) / .018) ** 2) * env
    img *= 1 - po[..., None] * np.array((.80, .88, .90), f4)
    img += cor(0xff9a58) * (borda * (.08 + miolo * 1.2))[..., None]
    q = 2600; px = r.randn(q) * .34; py = r.randn(q) * .28
    salpicar(img, px, py, np.tile(cor(0xe8f0ff), (q, 1)) * (r.rand(q) ** 6)[:, None])
    brilhantes(img, [(-.08, .0, .008, 0xd8ecff), (-.02, .045, .006, 0xbfe0ff), (-.11, .06, .005, 0xffffff), (-.03, -.03, .0045, 0xffffff),
                     (.38, -.30, .006, 0xbcd4ff), (-.48, .28, .005, 0xffe0b0), (.22, .42, .004, 0xffffff)])
    salvar('nebulosa', img, n)


def pilares(n):
    """colunas escuras de poeira contra gás aceso, com beiradas douradas"""
    r = np.random.RandomState(8); x, y = grade(n)
    wx = fbm(x * 3, y * 3, x * 0 + .7, 7, .6) - .5; wy = fbm(x * 3 + 5, y * 3, x * 0 + 3.7, 7, .6) - .5
    qx = x + wx * .36; qy = y + wy * .36
    rad = np.sqrt(x * x + y * y)
    a = fbm(qx * 2.6, qy * 2.6, x * 0 + 2, 8, .6); b = fbm(qx * 5, qy * 5, x * 0 + 8, 8, .62)
    env = np.exp(-(rad / .66) ** 4)
    img = np.zeros((n, n, 3), f4)
    img += cor(0x1a8a8c) * (env * np.clip((a - .30) * 2.0, 0, 1))[..., None]
    img += cor(0x2a50c8) * (env * np.clip((b - .48) * 2.6, 0, 1) * np.clip(-qy + .3, 0, 1))[..., None]
    img += cor(0xe89a3c) * (env * np.clip((a - .46) * 3.2, 0, 1) * np.clip(qy + .35, 0, 1))[..., None]
    img += cor(0xc03068) * (env * np.clip((b - .57) * 4, 0, 1))[..., None]
    dist = np.full_like(x, 9)
    for x0, topo, larg in ((-.30, -.34, .095), (-.03, -.10, .075), (.22, .08, .060)):
        eixo = x0 + .09 * np.sin(y * 4 + x0 * 9)
        meia = larg * (1 + .9 * np.clip(y - topo, 0, 1)) + .035 * np.exp(-((y - topo - .04) / .06) ** 2)
        dx = np.abs(qx - eixo) - meia; dy = topo - qy
        d = np.where(dy > 0, np.sqrt(np.maximum(dx + meia, 0) ** 2 + dy ** 2) - meia * (dx + meia > 0), dx)
        dist = np.minimum(dist, d)
    dist = dist + (fbm(qx * 14, qy * 14, x * 0 + 1, 6, .65) - .5) * .09
    dentro = np.clip(-dist / .012 + .5, 0, 1)
    textura = fbm(qx * 16, qy * 7, x * 0 + 12, 6, .65)
    escuro = cor(0x1c0c08)[None, None] + cor(0x6a3418)[None, None] * np.clip((textura - .48) * 2.4, 0, 1)[..., None] * .8
    img = img * (1 - dentro[..., None]) + escuro * dentro[..., None] * np.clip((1 - rad) / .3, 0, 1)[..., None]
    beira = np.exp(-(dist / .011) ** 2) * np.clip((.55 - qy) * 1.6, 0, 1)
    img += cor(0xffd890) * (beira * .95 * env)[..., None] + cor(0x60e0d8) * (np.exp(-np.maximum(dist, 0) / .05) * (dist > 0) * .22 * env)[..., None]
    q = 3000
    salpicar(img, r.randn(q) * .4, r.randn(q) * .4, np.tile(cor(0xe0e8ff), (q, 1)) * (r.rand(q) ** 7)[:, None])
    brilhantes(img, [(-.45, -.45, .008, 0xcfe4ff), (.42, -.38, .006, 0xffffff), (.08, -.52, .005, 0xffe4c0), (.50, .20, .004, 0xbcd4ff)])
    salvar('pilares', img, n)


def nebulosa_olho(n):
    """nebulosa planetária: anel colorido em volta de uma estrela morrendo"""
    r = np.random.RandomState(4); x, y = grade(n)
    u = x / .92; v = y / .78; rad = np.sqrt(u * u + v * v); th = np.arctan2(v, u)
    radial = fbm(np.cos(th) * 14, np.sin(th) * 14, rad * 3, 6, .62)
    w = fbm(x * 8, y * 8, x * 0 + 2, 6, .6) - .5
    rr = rad + w * .09
    img = np.zeros((n, n, 3), f4)
    img += cor(0x1fb8c8) * (np.exp(-(rr / .34) ** 6) * (.28 + .4 * radial))[..., None]
    img += cor(0x8fe870) * (np.exp(-((rr - .37) / .07) ** 2) * (.35 + .8 * radial))[..., None]
    img += cor(0xff7a30) * (np.exp(-((rr - .46) / .065) ** 2) * (.3 + 1.0 * radial))[..., None]
    img += cor(0xd02848) * (np.exp(-((rr - .55) / .08) ** 2) * (.15 + .9 * radial))[..., None]
    raios = np.clip((radial - .55) * 5, 0, 1)
    img += cor(0xffc090) * (raios * np.exp(-((rr - .40) / .09) ** 2) * .6)[..., None]
    img *= 1 - (np.clip((fbm(x * 26, y * 26, x * 0 + 5, 5, .65) - .55) * 5, 0, 1) * np.exp(-((rr - .36) / .08) ** 2) * .55)[..., None]
    q = 900
    salpicar(img, r.randn(q) * .42, r.randn(q) * .42, np.tile(cor(0xe0e8ff), (q, 1)) * (r.rand(q) ** 6)[:, None])
    brilhantes(img, [(0, 0, .012, 0xd8f0ff), (.3, -.62, .006, 0xffe0b0), (-.66, .3, .005, 0xbcd4ff)])
    salvar('olho', img, n)


def plejades(n):
    r = np.random.RandomState(17); x, y = grade(n)
    estrelas = [(-.05, .02, .016), (.22, .12, .012), (-.30, -.12, .012), (-.12, -.26, .011), (.12, -.18, .010), (-.36, .14, .009),
                (.40, .16, .009), (-.22, .10, .008)]
    wx = fbm(x * 3, y * 3, x * 0 + 1, 4) - .5
    listras = fbm((x * .8 + y * .5 + wx * .12) * 34, (y * .8 - x * .5 + wx * .2) * 3.5, x * 0 + 3, 4, .5)
    img = np.zeros((n, n, 3), f4)
    for px, py, t in estrelas:
        q = (x - px) ** 2 + (y - py) ** 2
        img += cor(0x4a82e8) * (np.exp(-q / (t * 2.6)) * (.25 + 1.3 * np.clip((listras - .3) * 1.8, 0, 1)) * (t / .016) * .55)[..., None]
    q = 1500
    salpicar(img, r.randn(q) * .36, r.randn(q) * .33, np.tile(cor(0xd8e4ff), (q, 1)) * (r.rand(q) ** 5)[:, None])
    brilhantes(img, [(px, py, t * .75, 0xc4dcff) for px, py, t in estrelas])
    salvar('plejades', img, n)


def objetos():
    galaxia('galaxia', 1024, 5)
    galaxia('barrada', 1024, 14, bracos=2, giro=2.1, inclin=.78, pa=-.7, nucleo=0xffc890, braco=0x8fc8e8, barra=.26, largura=3.5)
    sombrero(768)
    galaxia_anel(512)
    nebulosa(1024)
    pilares(1024)
    nebulosa_olho(512)
    plejades(512)


if __name__ == '__main__':
    q = sys.argv[1] if len(sys.argv) > 1 else 'tudo'
    if q in ('tudo', 'objetos'): objetos()
    if q in ('tudo', 'fundo'): fundo()
