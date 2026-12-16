# -*- coding: utf-8 -*-
"""Ilha única v125: imitação LITERAL do modelo Meshy (v116-v122) — mesmo contorno,
proporções e posições — reconstruída a partir da grade de altura/cor amostrada da
própria malha (grade_meshy.bin, extraída de meshy/ilha-meshy.glb nas coordenadas
do jogo). Só muda o que o Vinicius pediu: CHÃOS RETOS/nivelados em cada andar
(baixo y=0, terraço y=9, topo y=18, platô y=20,2, fundo da cratera plano),
acabamento/cor mais bonitos e triângulos otimizados na origem. Os penhascos ficam
nas mesmas faixas do modelo (inpainting entre os níveis), a escadaria segue a
linha de centro amostrada da escadaria do modelo e o caminho de pedrinhas segue
a máscara do caminho da textura do modelo. Física: plataformas da grade nivelada."""
import math, os, random, struct
import numpy as np
import lar_moveis as LM

PI = math.pi
BASE = 9.0
TOPO = 18.0
PLATO = 20.2
ESTUFA = (-20.0, -1.0)
TORRE = (44.0, 0.0)
CRATERA = (22.0, 40.0)
PONTA = (26.4, -23.9, 40.8)   # ponta de cristal do modelo
R = random.Random(124)

# ---------- grade amostrada do modelo Meshy ----------
def _carregar_grade():
    aqui = os.path.dirname(os.path.abspath(__file__))
    dados = open(os.path.join(aqui, 'grade_meshy.bin'), 'rb').read()
    magic, nx, nz, cel, x0, z0 = struct.unpack_from('<4s2i3f', dados, 0)
    off = struct.calcsize('<4s2i3f')
    H = np.frombuffer(dados, '<i2', nx * nz, off).reshape(nz, nx).astype(float) / 100.0; off += nx * nz * 2
    H[H < -300] = np.nan
    NY = np.frombuffer(dados, np.uint8, nx * nz, off).reshape(nz, nx).astype(float) / 255.0; off += nx * nz
    RGB = np.frombuffer(dados, np.uint8, nx * nz * 3, off).reshape(nz, nx, 3).astype(float) / 255.0
    return H, NY, RGB, cel, x0, z0

_H0, _NY0, _RGB0, _CEL0, _X0, _Z0 = _carregar_grade()

def _upsample(A, k=2):
    return np.repeat(np.repeat(A, k, axis=0), k, axis=1)

def _nivelar():
    """níveis fixos por andar a partir das alturas do modelo; penhasco = inpainting"""
    H = _upsample(_H0); NY = _upsample(_NY0)
    nz, nx = H.shape; cel = _CEL0 / 2
    xs = _X0 + np.arange(nx) * cel; zs = _Z0 + np.arange(nz) * cel
    X, Z = np.meshgrid(xs, zs)
    dentro = np.isfinite(H)
    fixo = np.zeros_like(dentro); nivel = np.zeros_like(H)
    def marca(m, y):
        fixo[m] = True; nivel[m] = y
    marca(dentro & (H >= 19.3), PLATO)
    marca(dentro & (H >= 15.8) & (H < 19.3), TOPO)
    marca(dentro & (H >= 6.8) & (H < 12.5) & (X < 30), BASE)
    marca(dentro & (H >= -1.8) & (H <= 2.2), 0.0)
    marca(dentro & (H < -2.6), -3.6)
    # corredores das escadas reconstruídas: livres (o inpainting faz a encosta)
    livre_esc = ((X > 43) & (Z > 18) & (Z < 56) & (H > 2) & (H < 17)) | ((X > -1) & (X < 5) & (Z > 13) & (Z < 32))
    fixo &= ~livre_esc
    Y = np.where(fixo, nivel, np.clip(np.nan_to_num(H), -3.6, PLATO))
    for _ in range(700):
        viz = (np.roll(Y, 1, 0) + np.roll(Y, -1, 0) + np.roll(Y, 1, 1) + np.roll(Y, -1, 1)) / 4
        Y = np.where(fixo | ~dentro, Y, viz)
    return Y, dentro, NY, xs, zs, cel

_Y, _DENTRO, _NY, _XS, _ZS, _CEL = _nivelar()
_RGB = _upsample(_RGB0)

def _amostra(A, x, z, fora=np.nan):
    j = int(round((x - _X0) / _CEL)); i = int(round((z - _Z0) / _CEL))
    if 0 <= i < A.shape[0] and 0 <= j < A.shape[1]:
        return A[i, j]
    return fora

def altura(x, z):
    x = np.asarray(x, float); z = np.asarray(z, float)
    j = np.clip(np.round((x - _X0) / _CEL).astype(int), 0, len(_XS) - 1)
    i = np.clip(np.round((z - _Z0) / _CEL).astype(int), 0, len(_ZS) - 1)
    return _Y[i, j]

def _h1(x, z):
    return float(altura(np.array([x]), np.array([z]))[0])

def contorno(x, z):
    """< 1 dentro do footprint literal do modelo"""
    j = int(round((float(np.ravel(x)[0]) - _X0) / _CEL)); i = int(round((float(np.ravel(z)[0]) - _Z0) / _CEL))
    if 0 <= i < _DENTRO.shape[0] and 0 <= j < _DENTRO.shape[1] and _DENTRO[i, j]:
        return np.array([0.9])
    return np.array([1.1])

def _mascara_caminho():
    mx = _RGB.max(axis=2); mn = _RGB.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return _DENTRO & (sat < .20) & (mx > .30) & (mx < .82) & (_NY > .55) & (np.abs(_Y - np.round(_Y)) < .3)

_CAMINHO = _mascara_caminho()

def _dist_caminho(x, z):
    j = int(round((float(np.ravel(x)[0]) - _X0) / _CEL)); i = int(round((float(np.ravel(z)[0]) - _Z0) / _CEL))
    if 0 <= i < _CAMINHO.shape[0] and 0 <= j < _CAMINHO.shape[1]:
        janela = _CAMINHO[max(0, i - 4):i + 5, max(0, j - 4):j + 5]
        return np.array([0.0 if janela.any() else 9.0])
    return np.array([9.0])

def _rgb(c):
    return np.array([(c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255])

def _mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]

def _hash2(i, j):
    v = np.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - np.floor(v)

def _vnoise(x, z, cel, seed=0.0):
    gx, gz = x / cel + seed * 17.0, z / cel + seed * 29.0
    i, j = np.floor(gx), np.floor(gz)
    fx, fz = gx - i, gz - j
    fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz)
    a = _hash2(i, j); b = _hash2(i + 1, j); c = _hash2(i, j + 1); d = _hash2(i + 1, j + 1)
    return a + (b - a) * fx + (c - a) * fz + (a - b - c + d) * fx * fz

PEDRAS = [_rgb(c) for c in (0x8a7a68, 0x77685c, 0x97836c, 0x6b5d52, 0xa08a70, 0x7d6a58)]

def _cores(inclin):
    """cor do modelo realçada: grama mais viva, estratos no penhasco, terra na cratera"""
    X, Z = np.meshgrid(_XS, _ZS)
    cor = _RGB.copy()
    lum = (cor @ np.array([.299, .587, .114]))[..., None]
    cor = np.clip(lum + (cor - lum) * 1.28, 0, 1) * 1.06          # saturação/brilho
    grama = (cor[:, :, 1] > cor[:, :, 0]) & (cor[:, :, 1] > cor[:, :, 2]) & (inclin < .38)
    n = _vnoise(X, Z, 5.5, 2.0)
    viva = _rgb(0x5da244) * (0.93 + 0.14 * n)[..., None]
    cor = np.where(grama[..., None], cor * .35 + viva * .65, cor)
    faixa = np.floor((_Y + _vnoise(X, Z, 2.2, 8.0) * 3.4) / 1.55).astype(int)
    pedra = np.stack([PEDRAS[i % len(PEDRAS)] for i in range(64)])[np.mod(faixa, 64)]
    pedra = pedra * (0.72 + 0.55 * _vnoise(X, Z, 1.4, 9.0))[..., None]
    cor = _mix(cor, pedra, np.clip((inclin - .38) / .35, 0, 1) * .85)
    cor = np.where(_CAMINHO[..., None], cor * .45 + _rgb(0xa89878) * .55, cor)   # leito claro do caminho
    return np.clip(cor, 0, 1)

def _terreno(mundo):
    """malha da grade nivelada (0,375 m), footprint literal do modelo, faceta por face"""
    Y = _Y
    gy, gx = np.gradient(Y, _CEL)
    inclin = np.hypot(gx, gy)
    COR = _cores(inclin)
    X, Z = np.meshgrid(_XS, _ZS)
    cel_mask = _DENTRO[:-1, :-1] & _DENTRO[:-1, 1:] & _DENTRO[1:, :-1] & _DENTRO[1:, 1:]
    ii, jj = np.where(cel_mask)
    P = np.stack([X, Y, Z], -1)
    verts = []
    for idx in (((0, 0), (1, 1), (0, 1)), ((0, 0), (1, 0), (1, 1))):  # winding CCW visto de cima: normal +Y
        a, b, c = (P[ii + di, jj + dj] for di, dj in idx)
        n = np.cross(b - a, c - a)
        n /= np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True))
        for di, dj in idx:
            v = np.empty((len(ii), 10), '<f4')
            v[:, :3] = P[ii + di, jj + dj]; v[:, 3:6] = n; v[:, 6:9] = COR[ii + di, jj + dj]; v[:, 9] = 0
            verts.append(v)
    mundo.raw.append(np.concatenate(verts))
    # saia de pedra na borda do footprint (fecha o vão até a parte de baixo)
    borda = _DENTRO & ~np.roll(_DENTRO, 1, 0) | _DENTRO & ~np.roll(_DENTRO, -1, 0) | \
            _DENTRO & ~np.roll(_DENTRO, 1, 1) | _DENTRO & ~np.roll(_DENTRO, -1, 1)
    ii, jj = np.where(borda)
    for i, j in zip(ii[::2], jj[::2]):
        x, z, y = float(_XS[j]), float(_ZS[i]), float(Y[i, j])
        mundo.caixa(x, y - .55, z, _CEL * 1.9, 1.2, _CEL * 1.9, 0x6b5d52)
    return len(ii)

def _contorno_pts(n=220):
    """contorno literal: último ponto dentro do footprint por raio do centro"""
    pts = []
    for i in range(n):
        a = i * 2 * PI / n
        ultimo = (18.0, 26.0)
        r = 0.0
        while r < 85.0:
            x, z = 18.0 + r * math.cos(a), 26.0 + r * math.sin(a)
            if contorno(x, z) < 1.0:
                ultimo = (x, z)
            r += .4
        pts.append(ultimo)
    return pts

def _embaixo(mundo, bri):
    """parte de baixo facetada afinando até a ponta de cristal do modelo"""
    borda = _contorno_pts()
    aneis = [(1.0, 0.0), (.965, -2.6), (.90, -6.0), (.79, -10.0), (.64, -14.5),
             (.46, -19.0), (.28, -22.0), (.13, -23.2)]
    cx, cz = PONTA[0], PONTA[2]
    anterior = None
    for k, (esc, dy) in enumerate(aneis):
        anel = []
        for i, (x, z) in enumerate(borda):
            jit = 1.0 + (R.uniform(-.02, .02) if k else 0.0)
            px, pz = cx + (x - cx) * esc * jit, cz + (z - cz) * esc * jit
            py = (_h1(x, z) - .25) if k == 0 else dy + R.uniform(-.5, .5)
            anel.append((px, py, pz))
        if anterior:
            for i in range(len(borda)):
                j = (i + 1) % len(borda)
                cor = PEDRAS[(k + (i // 7)) % len(PEDRAS)]
                f = R.uniform(.78, 1.08)
                hexcor = int(min(255, cor[0] * 255 * f)) << 16 | int(min(255, cor[1] * 255 * f)) << 8 | int(min(255, cor[2] * 255 * f))
                mundo.tri(anel[i], anel[j], anterior[j], hexcor)
                mundo.tri(anel[i], anterior[j], anterior[i], hexcor)
        anterior = anel
    for (px, pz, topo, comp, raio) in ((PONTA[0], PONTA[2], -22.8, 4.5, 2.4), (PONTA[0] - 9, PONTA[2] + 6, -19.0, 4.0, 1.3),
                                       (PONTA[0] + 11, PONTA[2] - 4, -17.5, 3.4, 1.1), (PONTA[0] + 3, PONTA[2] + 14, -20.0, 4.4, 1.4)):
        seg = 7
        for i in range(seg):
            a0, a1 = i * 2 * PI / seg, (i + 1) * 2 * PI / seg
            p0 = (px + raio * math.cos(a0), topo, pz + raio * math.sin(a0))
            p1 = (px + raio * math.cos(a1), topo, pz + raio * math.sin(a1))
            mundo.tri(p0, p1, (px, topo - comp, pz), 0x3fc8f0 if i % 2 else 0x1e8fd8, .9)
        bri.leque((px, topo - comp * .45, pz), (1, 0, 0), (0, 1, 0), comp * .8, 0x0e4a66, 0, 14)
    for i in range(0, len(borda), 5):
        x, z = borda[i]
        y = _h1(x, z)
        if y > 2.0 or R.random() < .4:
            continue
        comp = R.uniform(1.2, 3.2)
        for s in range(int(comp / .3)):
            mundo.bola(x + math.sin(s * .9 + i) * .08, y - .3 - s * .3, z, .11,
                       R.choice([0x3f8a44, 0x58a850, 0x2e7a34]), 0, 5, 3, .6)

def _linha_escadaria():
    """linha de centro da escadaria do modelo: centroide das células por faixa de altura"""
    pts = []
    X, Z = np.meshgrid(_XS, _ZS)
    H = _upsample(_H0)
    for k in range(30):
        alvo = TOPO * k / 29
        m = _DENTRO & (X > 43) & (Z > 18) & (Z < 56) & (np.abs(H - alvo) < .9) & (_NY > .25)
        if m.sum() >= 3:
            pts.append((float(X[m].mean()), float(Z[m].mean()), alvo))
    # suaviza e garante extremos
    suave = []
    for i, p in enumerate(pts):
        viz = pts[max(0, i - 4):i + 5]
        suave.append((sum(q[0] for q in viz) / len(viz), sum(q[1] for q in viz) / len(viz), p[2]))
    return suave

def _escadaria(mundo, col_ext, PLATAFORMAS):
    """escadaria refeita sobre a linha do modelo, degraus regulares com parapeito"""
    bruta = _linha_escadaria()
    # reamostra por comprimento de arco (o centroide empilha amostras no pe da escada)
    arco = [0.0]
    for a, b in zip(bruta, bruta[1:]):
        arco.append(arco[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    amostras = []
    for k in range(61):
        alvo = arco[-1] * k / 60
        i = max(0, min(len(arco) - 2, next((i for i in range(len(arco) - 1) if arco[i + 1] >= alvo), len(arco) - 2)))
        t = (alvo - arco[i]) / max(1e-6, arco[i + 1] - arco[i])
        amostras.append((bruta[i][0] + (bruta[i + 1][0] - bruta[i][0]) * t,
                         bruta[i][1] + (bruta[i + 1][1] - bruta[i][1]) * t, TOPO * k / 60))
    for _ in range(24):   # suaviza a curva (media movel) sem mover os extremos
        amostras = [amostras[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4, b[2])
                                    for a, b, c in zip(amostras, amostras[1:], amostras[2:])] + [amostras[-1]]
    PLATAFORMAS.append((50.0, 57.0, 43.0, 49.0, 0.0))   # patamar do pe, no chao
    for i in range(len(amostras) - 1):
        x, z, y = amostras[i]
        xn, zn, yn = amostras[i + 1]
        ang = math.atan2(xn - x, zn - z)
        comp = max(.8, math.hypot(xn - x, zn - z) + .45)
        base = min(_h1(x, z), yn - .5)
        mundo.caixa(x, (yn + base) / 2 - .06, z, 4.4, yn - base, comp, 0x8a7a68, 0, ang)
        mundo.caixa(x, yn - .03, z, 4.5, .12, comp + .06, 0xcabfa8, 0, ang)
        for s in (-1, 1):
            px, pz = x + math.cos(ang) * 2.35 * s, z - math.sin(ang) * 2.35 * s
            mundo.caixa(px, yn + .42, pz, .5, 1.0, comp + .1, 0x77685c, 0, ang)
            mundo.caixa(px, yn + .95, pz, .62, .14, comp + .16, 0x97836c, 0, ang)
            if i % 10 == 4:
                mundo.bola(px, yn + 1.25, pz, .17, 0xffd890, .9, 8, 5)
    # plataformas de rampa continuas (sem buraco entre degraus p/ a fisica)
    for (ax, az, ay), (bx, bz, by) in zip(amostras, amostras[1:]):
        passos = max(2, int(math.hypot(bx - ax, bz - az) / .3))
        for k in range(passos + 1):
            t = k / passos
            px, pz, py = ax + (bx - ax) * t, az + (bz - az) * t, ay + (by - ay) * t
            PLATAFORMAS.append((px - 1.2, px + 1.2, pz - .45, pz + .45, round(py, 2)))
    for px, pz, py in ((57.2, 28.6, 16.3), (56.8, 27.6, 17.1), (56.5, 26.8, 17.7)):
        PLATAFORMAS.append((px - 1.6, px + 1.6, pz - .6, pz + .6, py))
    x, z, _ = amostras[-1]
    mundo.caixa(x, TOPO - .25, z, 8.0, .5, 6.5, 0x9a8a74)
    PLATAFORMAS.append((x - 4, x + 4, z - 3.25, z + .5, TOPO))

def _fisica(PLATAFORMAS, col_ext):
    """plataformas fundidas da grade nivelada + paredes do penhasco"""
    cel = _CEL
    gy, gx = np.gradient(_Y, cel)
    inclin = np.hypot(gx, gy)
    andavel = _DENTRO & (inclin < .85)
    X, Z = np.meshgrid(_XS, _ZS)
    for (x0, x1, z0, z1) in ((-10.6, 6.6, -6.6, 8.6), (-24.2, -15.8, -4.4, 2.4), (40.0, 48.0, -4.0, 4.0)):
        andavel &= ~((X > x0) & (X < x1) & (Z > z0) & (Z < z1))
    # corredores das escadas: quem manda é a plataforma do degrau, não a encosta
    andavel &= ~((X > 49) & (Z > 20) & (Z < 50) & (_Y > .4) & (_Y < 17.6))
    andavel &= ~((X > -1) & (X < 5) & (Z > 13) & (Z < 32) & (_Y > .4) & (_Y < 8.6))
    Yr = np.round(_Y, 2)
    retangulos = {}; fechados = []
    for i in range(len(_ZS)):
        j = 0; vistos = set()
        while j < len(_XS):
            if not andavel[i, j]:
                j += 1; continue
            j0 = j
            while j + 1 < len(_XS) and andavel[i, j + 1] and Yr[i, j + 1] == Yr[i, j0]:
                j += 1
            chave = (j0, j, float(Yr[i, j0])); vistos.add(chave)
            if chave in retangulos:
                retangulos[chave][1] = i
            else:
                retangulos[chave] = [i, i]
            j += 1
        for chave in list(retangulos):
            if chave not in vistos:
                fechados.append((chave, retangulos.pop(chave)))
    fechados += [(c, v) for c, v in retangulos.items()]
    for (j0, j1, y), (i0, i1) in fechados:
        PLATAFORMAS.append((round(float(_XS[j0] - cel / 2), 2), round(float(_XS[j1] + cel / 2), 2),
                            round(float(_ZS[i0] - cel / 2), 2), round(float(_ZS[i1] + cel / 2), 2), y))
    parede = _DENTRO & ~andavel & (inclin >= .85)
    viz = np.zeros_like(parede)
    viz[1:, :] |= andavel[:-1, :]; viz[:-1, :] |= andavel[1:, :]
    viz[:, 1:] |= andavel[:, :-1]; viz[:, :-1] |= andavel[:, 1:]
    ii, jj = np.where(parede & viz)
    for i, j in zip(ii, jj):
        if (i + j) % 3 == 0:
            col_ext(float(_XS[j]), float(_ZS[i]), cel, ytopo=float(_Y[i, j]) + .4)

def _decoracao(G, mundo, bri, col_ext, cristal):
    arvore = G.get('arvore'); poste = G.get('poste')
    if arvore:
        for x, y, z, k in ((-16, BASE, -14, 1.4), (-26, BASE, 8, 1.25), (10, BASE, -13, 1.3),
                           (52, TOPO, -8, 1.15), (-18, 0, 34, 1.35), (-10, 0, 58, 1.2), (58, 0, 58, 1.1)):
            arvore(x, y, z, k, [0x9a5ae0, 0xb478f0, 0x7a48c8])
            col_ext(x, z, .45, ytopo=y + 3.0)
    if poste:
        for x, y, z in ((6, BASE, -12), (-14, BASE, 12), (40, TOPO, 16), (54, TOPO, 4),
                        (-6, 0, 44), (12, 0, 64), (44, 0, 60)):
            poste(x, z, y)
    for x, y, z, e in ((12, BASE, 8, 1.2), (-24, BASE, -10, 1.0), (56, TOPO, 12, 1.1),
                       (-24, 0, 52, .9), (62, 0, 40, .8)):
        cristal(x, y, z, 2.2 * e, 0x50e0ff)
        col_ext(x, z, .6 * e, ytopo=y + 2.2 * e)
    # flores, tufos e pedras espalhados só onde o chão é plano e fora do caminho
    flores = [0xff9ac0, 0xffd166, 0xb090ff, 0xff7a6a, 0xffffff]
    postas = 0; tentativas = 0
    while postas < 520 and tentativas < 6000:
        tentativas += 1
        x = R.uniform(-32, 68); z = R.uniform(-24, 74)
        if float(contorno(np.array([x]), np.array([z]))[0]) > .96:
            continue
        y = _h1(x, z)
        if abs(y - round(y)) > .06 and y > -0.5:    # só platô plano (0/9/18/20,2)
            continue
        if y < -0.5 or math.hypot(x - CRATERA[0], z - CRATERA[1]) < 18.5:
            continue
        if float(_dist_caminho(np.array([x]), np.array([z]))[0]) < 2.3:
            continue
        if -12 < x < 8 and -8 < z < 10:             # casa
            continue
        if -25 < x < -15 and -5 < z < 3:            # estufa
            continue
        if math.hypot(x - 35, z - 11) < 7.5 or math.hypot(x - TORRE[0], z - TORRE[1]) < 5:
            continue
        postas += 1
        r = R.random()
        if r < .45:      # florzinha com caule
            mundo.caixa(x, y + .14, z, .035, .28, .035, 0x3f8a44)
            mundo.bola(x, y + .32, z, .11, R.choice(flores), .25, 6, 4, .7)
        elif r < .85:    # tufo de capim
            for k in range(3):
                a = R.uniform(0, PI)
                dx, dz = math.cos(a) * .16, math.sin(a) * .16
                mundo.tri((x - dx, y, z - dz), (x + dx, y, z + dz),
                          (x + R.uniform(-.08, .08), y + R.uniform(.35, .6), z + R.uniform(-.08, .08)),
                          R.choice([0x4c9a4a, 0x5cae54, 0x74c255]))
        else:            # pedrinha
            mundo.bola(x, y + .08, z, R.uniform(.18, .42), R.choice([0xa89a88, 0x97836c, 0xb8aa98]), 0, 7, 4, .62)
    # pedras grandes encostadas no pé dos penhascos
    for _ in range(46):
        x = R.uniform(-30, 66); z = R.uniform(-22, 72)
        y = _h1(x, z)
        if float(contorno(np.array([x]), np.array([z]))[0]) > .98 or y < -0.5:
            continue
        gy = abs(_h1(x + 1.2, z) - _h1(x - 1.2, z)) + abs(_h1(x, z + 1.2) - _h1(x, z - 1.2))
        if gy < 1.2:
            continue
        mundo.bola(x, y + .25, z, R.uniform(.5, 1.1), R.choice([0x8a7a68, 0x77685c, 0x97836c]), 0, 7, 4, .75)


def construir(G, PLATAFORMAS, CANTEIROS):
    mundo = G['mundo']; bri = G['bri']; agua = G['agua']; vidro = G['vidro']
    col_ext = G['col_ext']; viga = G['viga']; cristal = G['cristal']
    # ---------- terreno procedural (chãos retos) ----------
    _terreno(mundo)
    _embaixo(mundo, bri)
    _fisica(PLATAFORMAS, col_ext)
    # ---------- escadinha reconstruída (baixo -> terraço da casa) ----------
    for i in range(20):
        z = 30.5 - (i + .5) * .75; y = (i + 1) * .45
        mundo.caixa(2.0, y - .22, z, 3.4, .45, .78, 0x9a8f88)
        mundo.caixa(2.0, y + .02, z, 3.4, .06, .78, 0xcabfa8)
        PLATAFORMAS.append((.3, 3.7, round(z - .45, 2), round(z + .45, 2), round(y + .05, 2)))
    PLATAFORMAS.append((.3, 3.7, 13.2, 16.2, BASE))   # patamar do topo da escadinha
    for sx in (0.15, 3.85):
        viga(mundo, (sx, .5, 30.8), (sx, 9.5, 15.2), .28, .5, 0x8a7f76)
        col_ext(sx, 23.0, .35, rz=8.0, ytopo=99.0)
    # ---------- escadaria espiral do leste (baixo -> topo) ----------
    _escadaria(mundo, col_ext, PLATAFORMAS)
    # ---------- escada do platô (topo -> platôzinho) ----------
    for i in range(8):
        t = (i + .5) / 8
        x, z, y = 37.5 - 5.5 * t, -3.5 - 6.5 * t, TOPO + 2.2 * t
        mundo.caixa(x, y - .18, z, 2.6, .4, 1.4, 0x9a8f88, 0, math.atan2(-5.5, -6.5))
        mundo.caixa(x, y + .04, z, 2.6, .08, 1.4, 0xcabfa8, 0, math.atan2(-5.5, -6.5))
        PLATAFORMAS.append((round(x - 1.3, 2), round(x + 1.3, 2), round(z - 1.1, 2), round(z + 1.1, 2), round(y + .08, 2)))
    # ---------- estufa (terraço, 6 canteiros) ----------
    EX, EZ = ESTUFA
    mundo.caixa(EX, BASE + .15, EZ, 7.6, .3, 6.4, 0x8a7a68)
    for sx in (-3.7, 3.7):
        vidro.caixa(EX + sx, BASE + 1.7, EZ, .08, 2.8, 6.2, 0xbfe8e0)
        col_ext(EX + sx, EZ, .25, rz=3.1, ytopo=BASE + 3.2)
    vidro.caixa(EX, BASE + 1.7, EZ - 3.1, 7.5, 2.8, .08, 0xbfe8e0)
    col_ext(EX, EZ - 3.1, 3.75, rz=.25, ytopo=BASE + 3.2)
    for sx in (-2.6, 2.6):
        vidro.caixa(EX + sx, BASE + 1.7, EZ + 3.1, 2.3, 2.8, .08, 0xbfe8e0)
        col_ext(EX + sx, EZ + 3.1, 1.15, rz=.25, ytopo=BASE + 3.2)
    for k in range(7):
        x = EX - 3.6 + k * 1.2
        viga(mundo, (x, BASE + 3.1, EZ - 3.1), (x, BASE + 4.6, EZ), .09, .09, 0x1f7a72)
        viga(mundo, (x, BASE + 3.1, EZ + 3.1), (x, BASE + 4.6, EZ), .09, .09, 0x1f7a72)
    for s in (-1, 1):
        vidro.quad((EX - 3.8, BASE + 3.1, EZ + s * 3.2), (EX + 3.8, BASE + 3.1, EZ + s * 3.2),
                   (EX + 3.8, BASE + 4.65, EZ), (EX - 3.8, BASE + 4.65, EZ), 0xcfeee6)
    for dx in (-3.7, 3.7):
        for dz in (-3.1, 3.1):
            mundo.caixa(EX + dx, BASE + 1.6, EZ + dz, .22, 3.2, .22, 0x1f7a72)
    for bx in (-2.2, 0.0, 2.2):
        for bz in (-1.5, 1.5):
            mundo.caixa(EX + bx, BASE + .45, EZ + bz, 1.8, .5, 1.15, 0x7a5a40)
            mundo.caixa(EX + bx, BASE + .72, EZ + bz, 1.65, .08, 1.0, 0x4a3428)
            CANTEIROS.append((EX + bx, EZ + bz, BASE + .76))
    LM.luz(EX, BASE + 2.6, EZ)
    # ---------- torre do telescópio (topo) ----------
    TX, TZ = TORRE
    mundo.torno(TX, TOPO, TZ, [(3.6, 0), (3.45, 2.8), (3.2, 5.4), (3.75, 5.55), (3.75, 5.9), (0, 5.9)], 0x8a94a8, 0, 22)
    for i in range(8):
        a = i * 2 * PI / 8
        mundo.caixa(TX + math.cos(a) * 3.42, TOPO + 3.4, TZ + math.sin(a) * 3.42, .62, 1.15, .18, 0xffd890, .8, -a)
    vidro.bola(TX, TOPO + 5.9, TZ, 3.45, 0xbfe0f0, 0, 24, 12, .82)
    viga(mundo, (TX - 1.2, TOPO + 6.6, TZ + 1.2), (TX + 2.8, TOPO + 9.9, TZ - 2.8), .8, .8, 0xd8a840)
    viga(mundo, (TX + 2.8, TOPO + 9.9, TZ - 2.8), (TX + 3.9, TOPO + 10.9, TZ - 3.9), 1.05, 1.05, 0xc89830)
    mundo.torno(TX, TOPO + 5.7, TZ, [(.3, 0), (.3, 1.2), (0, 1.2)], 0xd8a840, 0, 10)
    col_ext(TX, TZ, 3.7, ytopo=TOPO + 5.9)
    LM.luz(TX, TOPO + 4.0, TZ)
    # praça das constelações + esfera armilar
    PX, PZ = 35.0, 11.0
    mundo.torno(PX, TOPO + .02, PZ, [(6.4, 0), (6.4, .14), (0, .14)], 0x6a7088, 0, 36)
    for r in (2.0, 3.8, 5.6):
        for i in range(40):
            a = i * 2 * PI / 40
            mundo.bola(PX + math.cos(a) * r, TOPO + .2, PZ + math.sin(a) * r, .09, 0xe8c060, .6, 5, 3)
    AX, AZ = 39.0, 6.0
    mundo.torno(AX, TOPO, AZ, [(.2, 0), (.2, 1.1), (0, 1.1)], 0xd8a840, 0, 10)
    for rot in (0, PI / 2):
        for i in range(28):
            a = i * 2 * PI / 28
            mundo.bola(AX + math.cos(a) * 1.3 * math.cos(rot), TOPO + 2.4 + math.sin(a) * 1.3,
                       AZ + math.cos(a) * 1.3 * math.sin(rot), .07, 0xe8c060, .5, 5, 3)
    mundo.bola(AX, TOPO + 2.4, AZ, .24, 0x50e0ff, .9, 8, 5)
    col_ext(AX, AZ, .5, ytopo=TOPO + 3.8)
    # ---------- cachoeira + água na cratera e no riacho ----------
    CX, CZ = CRATERA
    agua.torno(CX, -0.12, CZ, [(15.5, 0), (0, 0)], 0x2a9ad8, 0, 40)
    agua.quad((28.6, -0.32, 52.0), (31.4, -0.32, 52.0), (36.4, -0.32, 71.0), (33.6, -0.32, 71.0), 0x2a9ad8, .15)
    queda = [(33.0, 23.5, TOPO - .5), (32.5, 27.0, 11.0), (32.0, 30.5, 4.0), (31.5, 33.5, -0.1)]
    for (x0, z0, y0), (x1, z1, y1) in zip(queda, queda[1:]):
        for larg, cor, e in ((2.0, 0x9adcff, .35), (1.15, 0xd8f4ff, .6)):
            agua.quad((x0 - larg * .97, y0, z0 - larg * .24), (x0 + larg * .97, y0, z0 + larg * .24),
                      (x1 + larg * .97, y1, z1 + larg * .24), (x1 - larg * .97, y1, z1 - larg * .24), cor, e)
    for i in range(14):
        a = i * 2 * PI / 14
        bri.leque((31.5 + math.cos(a) * 2.6, .15, 33.5 + math.sin(a) * 2.6), (1, 0, 0), (0, 1, 0), .9, 0x9adcff, 0, 10)
    LM.luz(31.5, 3.0, 33.5)
    # ---------- pedrinhas no caminho do modelo (máscara da textura), grama nos vãos ----------
    ii, jj = np.where(_CAMINHO)
    for i, j in zip(ii, jj):
        if R.random() < .38:
            continue
        x = float(_XS[j]) + R.uniform(-.12, .12); z = float(_ZS[i]) + R.uniform(-.12, .12)
        y = float(_Y[i, j])
        if y < -0.5:
            continue
        mundo.torno(x, y + .015, z, [(.24, 0), (.28, .05), (.19, .09), (0, .10)],
                    R.choice([0xd0c2ac, 0xbfb09a, 0xdccdb4, 0xb2a28c, 0xc8b8a0]), 0, 7, jit=.18)
    # ---------- decoração ----------
    _decoracao(G, mundo, bri, col_ext, cristal)
