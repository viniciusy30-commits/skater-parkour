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
    y, x = np.mgrid[0:N, 0:N] / N
    wx = x + (fbm(8, 8, x, y) - 0.5) * 0.06; wy = y + (fbm(8, 8, x, y) - 0.5) * 0.06
    # casca: placas compridas na vertical, separadas por fendas fundas, com veios finos
    d, q = celulas(9, 3, wx % 1, wy % 1); d2, q2 = celulas(26, 9, wx % 1, wy % 1)
    veio = np.abs(fbm(48, 5, wx % 1, wy % 1) - 0.5)
    h = np.clip(d * 2.6, 0, 1) ** 0.5 * (0.7 + 0.3 * q) + 0.35 * np.clip(d2 * 3, 0, 1) + 0.9 * veio + 0.2 * fbm(64, 64, x, y)
    tom = np.clip(h * 0.42 + (q - 0.5) * 0.3 + (fbm(5, 5, x, y) - 0.5) * 0.5, 0, 1)
    cor = rampa(tom, [(24, 13, 14), (66, 40, 30), (122, 82, 52), (176, 132, 86)])
    cor *= (0.45 + 0.85 * luz(h, 5.0))[..., None] * np.clip(d * 7 + 0.35, 0, 1)[..., None]
    musgo = np.clip((fbm(7, 7, x, y) - 0.64) * 6, 0, 1) * np.clip(d * 4, 0, 1)
    cor = cor * (1 - musgo[..., None]) + rampa(fbm(90, 90, x, y), [(30, 66, 34), (74, 128, 48), (148, 186, 80)]) * musgo[..., None]
    salvar(cor, 't_ilha_casca.jpg', pasta)
    # pedra: granito facetado com trincas, líquen e grão
    d, q = celulas(6, 6, wx % 1, wy % 1)
    h = fbm(6, 6, x, y, 6) * 1.6 + np.clip(d * 3, 0, 1) * 0.5 + 0.18 * ruido(256, 256, x, y)
    cor = rampa(np.clip(fbm(4, 4, x, y) * 1.3 - 0.15 + (q - 0.5) * 0.35, 0, 1), [(100, 96, 122), (150, 138, 148), (182, 170, 162)])
    cor *= (0.5 + 0.75 * luz(h, 7.0))[..., None] * (0.55 + 0.45 * np.clip(d * 14, 0, 1))[..., None]
    cor += ((ruido(340, 340, x, y) - 0.5) * 55)[..., None]
    lq = np.clip((fbm(9, 9, x, y) - 0.6) * 8, 0, 1)[..., None]
    cor = cor * (1 - lq * 0.7) + np.array([98, 142, 92]) * lq * 0.7
    salvar(cor, 't_ilha_pedra.jpg', pasta)
    # grama: milhares de folhas pintadas uma a uma sobre terra escura, com flores miúdas
    g = rampa(fbm(6, 6, x, y), [(34, 72, 30), (62, 112, 38)])
    def risco(px, py, ang, comp, c):
        for k in range(comp):
            t = k / comp
            ix = (px + (np.cos(ang) * k).astype(int)) % N; iy = (py + (np.sin(ang) * k).astype(int)) % N
            g[iy, ix] = c * (0.62 + 0.6 * t)
            g[iy, (ix + 1) % N] = c * (0.5 + 0.55 * t)
    for camada, (qt, comp) in enumerate(((9000, 22), (8000, 18), (6000, 15))):
        px = rng.randint(0, N, qt); py = rng.randint(0, N, qt); ang = -np.pi / 2 + rng.randn(qt) * 0.9
        cores = np.array([(70, 128, 36), (104, 166, 46), (140, 190, 54), (58, 134, 70), (166, 196, 70)], float)
        c = cores[rng.randint(0, 5, qt)] * (0.8 + 0.15 * camada)
        risco(px, py, ang, comp, c)
    for _ in range(330):
        px, py = rng.randint(4, N - 4, 2); c = [(255, 244, 250), (255, 170, 222), (150, 222, 255), (255, 226, 110)][rng.randint(4)]
        for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3)):
            g[py + dy - 1:py + dy + 2, px + dx - 1:px + dx + 2] = c
        g[py - 1:py + 2, px - 1:px + 2] = (255, 200, 60)
    g *= (0.82 + 0.36 * fbm(5, 5, x, y))[..., None]
    salvar(g, 't_ilha_grama.jpg', pasta)


if __name__ == '__main__':
    import sys; gerar(sys.argv[1])
