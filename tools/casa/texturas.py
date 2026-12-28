# -*- coding: utf-8 -*-
"""Texturas sem emenda da ilha (grama, casca de penhasco, pedra), geradas por código com relevo iluminado."""
import numpy as np, os, math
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
    Image.fromarray(np.clip(img, 0, 255).astype('u1')).resize((512, 512), Image.LANCZOS).save(os.path.join(pasta, nome), quality=90)


def suave(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def borrar(img, r):
    """desfoque gaussiano periódico (a textura continua sem emenda); tira o serrilhado que 'treme' na tela"""
    k = np.exp(-0.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2); k /= k.sum()
    o = np.zeros_like(img)
    for i_, w in enumerate(k):
        o += w * np.roll(img, i_ - 3 * r, 1)
    img = o; o = np.zeros_like(img)
    for i_, w in enumerate(k):
        o += w * np.roll(img, i_ - 3 * r, 0)
    return o


def blocos(linhas, minw, maxw, folga):
    """tijolos de pedra em fiadas: lista de (x0, x1, y0, y1) que fecha a textura sem emenda"""
    alt = rng.uniform(0.8, 1.25, linhas); alt = alt / alt.sum() * N
    out = []; y = 0.0
    for j in range(linhas):
        n = max(2, int(N / rng.uniform(minw, maxw))); larg = rng.uniform(0.7, 1.3, n); larg = larg / larg.sum() * N
        x = rng.uniform(0, N)
        for w in larg:
            out.append((x, x + w, y, y + alt[j]))
            x += w
        y += alt[j]
    return out


def pintar_blocos(lista, paleta, bisel, junta, sombra_base):
    """desenha cada pedra com cor própria, quina clara em cima, sombra embaixo e junta macia (sem rachadura)"""
    y, x = np.mgrid[0:N, 0:N].astype(float)
    cor = np.zeros((N, N, 3)); id_ = np.zeros((N, N)); dist = np.full((N, N), 999.0)
    for (x0, x1, y0, y1) in lista:
        for dx in (-N, 0, N):
            xa, xb = x0 + dx, x1 + dx
            if xb < 0 or xa > N: continue
            ia, ib = max(0, int(xa) - 1), min(N, int(xb) + 2); ja, jb = max(0, int(y0) - 1), min(N, int(y1) + 2)
            if ib <= ia or jb <= ja: continue
            gx = x[ja:jb, ia:ib]; gy = y[ja:jb, ia:ib]
            u = (gx - xa) / (xb - xa); v = (gy - y0) / (y1 - y0)
            dentro = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
            if not dentro.any(): continue
            d = np.minimum.reduce([gx - xa, xb - gx, gy - y0, y1 - gy])
            # cantos arredondados
            cx = np.clip(np.minimum(gx - xa, xb - gx), 0, 12); cy = np.clip(np.minimum(gy - y0, y1 - gy), 0, 12)
            d = np.where((cx < 12) & (cy < 12), np.minimum(d, 12 - np.hypot(12 - cx, 12 - cy) + 0.0), d)
            c = paleta[rng.randint(len(paleta))] * rng.uniform(0.94, 1.06)
            # leve degradê: mais claro em cima, mais escuro embaixo
            grad = 1.04 - 0.1 * v
            m = dentro
            sub = cor[ja:jb, ia:ib]; sd = dist[ja:jb, ia:ib]; si = id_[ja:jb, ia:ib]
            sub[m] = (c[None, :] * grad[m][:, None])
            sd[m] = d[m]; si[m] = rng.rand()
    bis = suave(dist, 0, bisel)[..., None]
    topo = np.roll(dist, 6, 0)                                              # luz de cima: borda de cima clareia
    quina = (1 - suave(dist, 0, bisel * 1.2)) * suave(np.roll(dist, -7, 0) - dist, -2, 6)
    cor = cor * (0.8 + 0.2 * bis) + np.array([20, 18, 14]) * (1 - bis) * 0.6
    j = 1 - suave(dist, 0.5, junta)
    cor = cor * (1 - j[..., None] * 0.34) + np.array([92, 80, 76]) * j[..., None] * 0.34
    return cor, dist


def gerar(pasta):
    """estilo Genshin: cores suaves e pouco saturadas, formas grandes e limpas, quinas com luz, nada de trinca fininha"""
    y, x = np.mgrid[0:N, 0:N] / N
    wx = x + (fbm(4, 4, x, y, 3) - 0.5) * 0.02; wy = y + (fbm(4, 4, x, y, 3) - 0.5) * 0.02

    # ---------- muralha: cantaria em fiadas, cada pedra com seu tom, veios suaves e quinas com luz
    # Tijolos de pedra em tons próximos às escadas: creme, cinza quente e areia.
    pal = np.array([(205, 195, 179), (195, 187, 177), (218, 207, 188), (190, 188, 183), (211, 198, 185), (203, 199, 190), (223, 213, 195)], float)
    cor, dist = pintar_blocos(blocos(14, 100, 190, 0), pal, 7, 4, 0)
    cor *= (0.9 + 0.2 * fbm(6, 6, x, y, 4))[..., None]
    cor += ((fbm(40, 40, x, y, 2) - 0.5) * 22)[..., None]
    j = (1 - suave(dist, 1.0, 5.0))[..., None]
    cor = cor * (1 - j * 0.45) + np.array([150, 140, 128]) * j * 0.45
    salvar(borrar(cor, 1), 't_ilha_casca.jpg', pasta)

    # ---------- pedra clara das escadas, ponte, muretas e pilares: lisa, uniforme, SEM trincas (multiplica a cor do vértice)
    v = fbm(3, 3, wx % 1, wy % 1, 3)
    cor = rampa(np.clip((v - 0.5) * 1.6 + 0.5, 0, 1), [(214, 210, 204), (228, 224, 214), (238, 233, 220)])
    cor += ((fbm(9, 9, x, y, 3) - 0.5) * 10)[..., None]                                   # nuvens suaves
    pontos = suave(fbm(24, 24, x, y, 2), 0.64, 0.74)                                       # pintas bem discretas e macias
    cor -= pontos[..., None] * np.array([10, 11, 12])
    cor = borrar(cor, 2)
    salvar(cor, 't_ilha_pedra.jpg', pasta)

    # ---------- piso da praça: opção 2 escolhida pelo jogador, pedra natural clara.
    # A compressão é a mesma da amostra aprovada; a textura das escadas continua separada.
    piso = pedra_natural_clara(x, y)
    Image.fromarray(np.clip(piso, 0, 255).astype('uint8'), 'RGB').resize((512, 512), Image.LANCZOS).save(
        os.path.join(pasta, 't_ilha_grama.jpg'), quality=94, subsampling=0)


def pedra_natural_clara(x, y):
    """Lajes naturais grandes, claras e periódicas, com juntas finas e sem sujeira."""
    local = np.random.RandomState(23)
    nx = ny = 7
    X, Y = x * nx, y * ny
    ix, iy = X.astype(int), Y.astype(int)
    px = local.uniform(.28, .72, (ny, nx)); py = local.uniform(.28, .72, (ny, nx))
    ids = local.uniform(-1, 1, (ny, nx))
    d1 = np.full(x.shape, 10.0); d2 = d1.copy(); cor_id = np.zeros(x.shape)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a, b = (ix + i) % nx, (iy + j) % ny
            d = np.hypot(ix + i + px[b, a] - X, iy + j + py[b, a] - Y)
            m = d < d1
            d2 = np.where(m, d1, np.minimum(d2, d))
            cor_id = np.where(m, ids[b, a], cor_id)
            d1 = np.minimum(d1, d)
    junta = np.clip((5 - (d2 - d1) * N / nx) / 4, 0, 1)[..., None]
    r = np.random.RandomState(17)
    detalhe = (np.sin(2*np.pi*(2*x+y)+r.rand()*6) + np.sin(2*np.pi*(x-3*y)+r.rand()*6)
               + np.cos(2*np.pi*(4*x+3*y)+r.rand()*6)) / 3 * 2.3
    cor = np.empty((*x.shape, 3)); cor[:] = [211, 206, 195]
    cor += cor_id[..., None] * 4 + detalhe[..., None]
    return cor * (1 - junta) + np.array([171, 167, 159]) * junta


def paralelepipedo(x, y):
    """pedras arredondadas e desencontradas (Voronoi periódico), cada uma com tom cinza/bege/ardósia, quina clara em cima,
    junta escura com um fiozinho de musgo apagado e grão fino. Sem cor berrante."""
    d, q = celulas(17, 17, x, y)                                   # d = distância até a fissura, q = id da pedra
    d = d * 17.0 * 0.5
    dome = suave(d, 0.0, 0.30)                                     # pedra abaulada
    junta = 1 - suave(d, 0.05, 0.17)                              # fenda entre pedras
    h = dome * (0.82 + 0.18 * fbm(60, 60, x, y, 2)) + 0.05 * fbm(30, 30, x, y, 3)
    pal = np.array([(153, 150, 145), (163, 156, 146), (140, 142, 143), (172, 163, 150), (150, 146, 139),
                    (160, 157, 153), (137, 136, 132), (166, 156, 144)], float)
    idx = (q * 8).astype(int) % 8
    cor = pal[idx] * (0.9 + 0.2 * ((q * 91) % 1))[..., None]
    cor *= (0.88 + 0.24 * fbm(7, 7, x, y, 3))[..., None]                        # manchas largas
    cor += ((fbm(70, 70, x, y, 2) - 0.5) * 26)[..., None]                       # grão
    cor -= (suave(fbm(26, 26, x, y, 2), 0.62, 0.78) * 16)[..., None]            # pintas escuras
    L = luz(h, 14.0)
    cor *= (0.62 + 0.62 * L)[..., None]                                          # relevo iluminado
    cor *= (0.80 + 0.20 * suave(d, 0.0, 0.16))[..., None]                       # borda mais escura
    musgo = suave(fbm(12, 12, x, y, 3), 0.55, 0.8) * junta
    mort = np.array([58, 53, 47], float)[None, None, :] * (1 - musgo[..., None]) + np.array([66, 70, 48], float) * musgo[..., None]
    mort = mort * (0.9 + 0.2 * fbm(40, 40, x, y, 2))[..., None]
    cor = cor * (1 - junta[..., None]) + mort * junta[..., None]
    return borrar(cor, 1)


if __name__ == '__main__':
    import sys; gerar(sys.argv[1])
