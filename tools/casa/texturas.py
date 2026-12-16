# -*- coding: utf-8 -*-
"""Texturas sem emenda da ilha (grama, casca de penhasco, pedra), geradas por código com relevo iluminado."""
import numpy as np, os
from PIL import Image
N = 1024
rng = np.random.RandomState(7)


def ruido(fx, fy, X, Y):
    """ruído de valor periódico (fx, fy células na textura)"""
    g = rng.rand(fy, fx)
    x = (X * fx) % fx; y = (Y * fy) % fy
    i = x.astype(int); j = y.astype(int); u = x - i; v = y - j
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
    i1 = (i + 1) % fx; j1 = (j + 1) % fy
    return (g[j, i] * (1 - u) + g[j, i1] * u) * (1 - v) + (g[j1, i] * (1 - u) + g[j1, i1] * u) * v


def fbm(fx, fy, X, Y, oit=5):
    s = 0; a = 0.5
    for o in range(oit):
        s += a * ruido(fx << o, fy << o, X, Y); a *= 0.5
    return s / (1 - a * 2 * 0.5)


def celulas(nx, ny, X, Y):
    """Voronoi periódico: (distância à fissura, id aleatório da placa)"""
    px = rng.rand(ny, nx); py = rng.rand(ny, nx); ids = rng.rand(ny, nx)
    x = X * nx; y = Y * ny; ix = x.astype(int); iy = y.astype(int)
    d1 = np.full(X.shape, 9.0); d2 = d1.copy(); q = np.zeros(X.shape)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a = (ix + di) % nx; b = (iy + dj) % ny
            d = np.hypot(ix + di + px[b, a] - x, iy + dj + py[b, a] - y)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d)); q = np.where(m, ids[b, a], q); d1 = np.minimum(d1, d)
    return d2 - d1, q


def luz(h, forca):
    """sombreia o relevo com luz vinda de cima/esquerda"""
    gx = (np.roll(h, -2, 1) - np.roll(h, 2, 1)) * forca; gy = (np.roll(h, -2, 0) - np.roll(h, 2, 0)) * forca
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(n @ np.array([-0.45, -0.65, 0.62]), 0, 1)


def rampa(v, cores):
    p = np.linspace(0, 1, len(cores))
    return np.stack([np.interp(v, p, [c[k] for c in cores]) for k in range(3)], -1)


def salvar(img, nome, pasta):
    Image.fromarray(np.clip(img, 0, 255).astype('u1')).save(os.path.join(pasta, nome), quality=90)


def gerar(pasta):
    """estilo anime: manchas chapadas e macias, sem grão realista"""
    y, x = np.mgrid[0:N, 0:N] / N

    wx = x + (fbm(6, 6, x, y, 3) - 0.5) * 0.07; wy = y + (fbm(6, 6, x, y, 3) - 0.5) * 0.07
    def degrau(v, e=0.03): return np.clip((v + e) / (2 * e), 0, 1)[..., None]
    # rocha pintada: camadas horizontais, facetas com quina de luz, sombra arroxeada e musgo escorrido
    wob = (fbm(3, 3, x, y, 3) - 0.5) * 0.12
    faixa = ((y + wob) * 6) % 1
    idx = (np.floor((y + wob) * 6).astype(int)) % 6
    tons = np.array([(206, 160, 112), (222, 184, 130), (188, 138, 108), (230, 198, 146), (200, 152, 110), (214, 170, 122)], float)
    cor = tons[idx].copy()
    d, q = celulas(11, 3, wx % 1, (y + wob * 0.6) % 1)
    cor *= (0.88 + 0.24 * q)[..., None]
    quina = (1 - degrau(np.roll(d, -10, 0) - 0.07, 0.025)) * degrau(d - 0.07, 0.02)
    cor += quina * np.array([34, 30, 20])
    fenda = 1 - degrau(d - 0.035, 0.014)
    cor = cor * (1 - fenda * 0.45) + np.array([112, 72, 100]) * fenda * 0.45
    sombra = np.clip((faixa - 0.62) / 0.38, 0, 1)[..., None]
    cor = cor * (1 - sombra * 0.3) + np.array([128, 86, 118]) * sombra * 0.3
    cor += (1 - degrau(faixa - 0.09, 0.03)) * np.array([30, 28, 20])
    cor += degrau(fbm(30, 4, wx % 1, y, 3) - 0.6, 0.02) * 10
    cor -= degrau(fbm(22, 3, wx % 1, y, 3) - 0.66, 0.015) * 16
    musgo = degrau(fbm(5, 4, wx % 1, wy % 1, 4) - 0.66, 0.02)
    tom = rampa(fbm(16, 16, x, y, 3), [(82, 130, 70), (128, 172, 76), (172, 196, 92)])
    cor = cor * (1 - musgo) + tom * musgo
    salvar(cor, 't_ilha_casca.jpg', pasta)
    # pedra pintada à mão: manchas quentes e frias, quinas lascadas com luz, trincas finas e um pouco de líquen
    v = fbm(4, 4, wx % 1, wy % 1, 4)
    cor = rampa(np.clip((v - 0.5) * 2.0 + 0.5, 0, 1), [(186, 182, 196), (214, 206, 198), (236, 228, 208), (250, 242, 220)])
    for (nx, ny, forca) in ((5, 5, 1.0), (11, 11, 0.5)):
        d, q = celulas(nx, ny, wx % 1, wy % 1)
        cor += ((q - 0.5) * 22 * forca)[..., None]                               # facetas
        trinca = (1 - degrau(d - 0.022, 0.012)) * degrau(fbm(6, 6, x, y, 3) - 0.52, 0.04)
        luzinha = (1 - degrau(np.roll(d, 7, 0) - 0.03, 0.015)) * degrau(fbm(6, 6, x, y, 3) - 0.52, 0.04)
        cor += luzinha * 26 * forca
        cor = cor * (1 - trinca * 0.8 * forca) + np.array([122, 104, 120]) * trinca * 0.8 * forca
    pinta = degrau(fbm(48, 48, x, y, 2) - 0.68, 0.015)
    cor -= pinta * np.array([26, 30, 24])
    liquen = degrau(fbm(7, 7, wy % 1, wx % 1, 4) - 0.66, 0.015)
    cor = cor * (1 - liquen * 0.7) + np.array([166, 190, 122]) * liquen * 0.7
    salvar(cor, 't_ilha_pedra.jpg', pasta)
    # grama pintada: manchas macias verde-azulado → verde-limão, tufos de lâminas com base escura e ponta clara
    v = fbm(3, 3, wx % 1, wy % 1, 4)
    g = rampa(np.clip((v - 0.5) * 2.4 + 0.5, 0, 1), [(78, 146, 82), (102, 168, 70), (128, 186, 68), (168, 200, 74)])
    def laminas(n, comp0, comp1, quantas):
        for _ in range(n):
            cx, cy = rng.randint(0, N, 2)
            base = g[cy, cx].copy()
            for b in range(quantas):
                px = cx + rng.randint(-9, 10); py = cy + rng.randint(-4, 5)
                ang = -1.5708 + (rng.rand() - 0.5) * 1.5
                comp = rng.randint(comp0, comp1); curva = (rng.rand() - 0.5) * 0.04
                for k in range(comp):
                    t_ = k / comp
                    a = ang + curva * k
                    ix = int(px + np.cos(a) * k); iy = int(py + np.sin(a) * k)
                    r = max(1, int(round(3.2 * (1 - t_))))
                    cor_ = base * (0.82 + 0.34 * t_) + np.array([22, 20, -8]) * t_ * t_
                    g[np.ix_(np.arange(iy - 1, iy + 2) % N, np.arange(ix - r // 1, ix + r) % N)] = cor_
    laminas(1500, 12, 24, 4)
    laminas(350, 22, 36, 5)
    for _ in range(45):
        px, py = rng.randint(16, N - 16, 2); c = [(255, 250, 236), (255, 226, 120), (214, 224, 255)][rng.randint(3)]
        for _f in range(3):
            fx = px + rng.randint(-8, 9); fy = py + rng.randint(-8, 9)
            yy, xx = np.ogrid[-4:5, -4:5]
            alvo = g[(fy + yy) % N, (fx + xx) % N]
            alvo[(xx * xx + yy * yy) <= 12] = c
            alvo[(xx * xx + yy * yy) <= 2] = (240, 170, 44)
            g[(fy + yy) % N, (fx + xx) % N] = alvo
    salvar(g, 't_ilha_grama.jpg', pasta)


if __name__ == '__main__':
    import sys; gerar(sys.argv[1])
