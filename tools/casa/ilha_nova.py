# -*- coding: utf-8 -*-
"""Ilha flutuante refeita do zero (v122), igual à imagem de referência e de poucos triângulos.

Substitui a malha do Meshy (600 mil triângulos, chão cheio de relevo). Aqui tudo é gerado por regras:
  * 4 níveis de chão PLANOS: ronda baixa (y=0, com a cratera e a trilha de pedras), terraço da casa (y=9),
    platô (y=18) e o pilar do telescópio (y=21,6);
  * penhascos verticais de "casca de árvore" com beiral de grama e franja de capim;
  * cratera redonda com lagoa, escadinha reta (terraço -> ronda), escadaria curva de pedra (ronda -> platô),
    cachoeira + riacho no platô;
  * por baixo, um cone de rocha facetada com cristais azuis brilhando, cipós pendurados e o cristal grande na ponta.
A colisão (plataformas e obstáculos) sai da MESMA função de nível que gera a malha, então o que se vê é o que se pisa.
"""
import math, random
import numpy as np

PI = math.pi
BASE = 9.0
TOPO = 18.0
PICO = 21.6
HN = [0.0, BASE, TOPO, PICO]        # altura de cada nível
SKIRT = -2.2                          # onde a parede da borda vira o cone de baixo
CRAT = (22.0, 40.0, 15.0, 12.0, 2.6)   # cx, cz, raio, profundidade, suavidade (igual a POCAS em gen_casa.py)
AGUA_Y = -0.12
CELULA = 1.5                          # grade dos topos
rnd = random.Random(122)


def suave(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def mulc(c, f):
    return (min(255, int((c >> 16 & 255) * f)) << 16) | (min(255, int((c >> 8 & 255) * f)) << 8) | min(255, int((c & 255) * f))


def mixc(a, b, t):
    return ((int((a >> 16 & 255) * (1 - t) + (b >> 16 & 255) * t) << 16) |
            (int((a >> 8 & 255) * (1 - t) + (b >> 8 & 255) * t) << 8) | int((a & 255) * (1 - t) + (b & 255) * t))


# ---------------------------------------------------------------- ruído determinístico
def _h(i, j=0, k=0):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vn(u, v=0.0, k=0):
    i = math.floor(u); j = math.floor(v); fu = u - i; fv = v - j
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    a = _h(i, j, k); b = _h(i + 1, j, k); c = _h(i, j + 1, k); d = _h(i + 1, j + 1, k)
    return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv


# ---------------------------------------------------------------- campos dos níveis (positivo = dentro)
def _lob(seed, amp, ks=(2, 3, 4, 6, 9)):
    r = random.Random(seed); ph = [r.uniform(0, 6.283) for _ in ks]; w = [amp / (i + 1) ** 0.7 for i in range(len(ks))]
    return lambda th: sum(wi * np.sin(k * th + p) for wi, k, p in zip(w, ks, ph))


def _supe(X, Z, cx, cz, a, b, e, lob):
    u = np.abs((X - cx) / a); v = np.abs((Z - cz) / b)
    R = (u ** e + v ** e) ** (1.0 / e)
    th = np.arctan2(Z - cz, X - cx)
    return (1 - R) * min(a, b) * 0.9 + lob(th)


_L0 = _lob(11, 0.8); _L1 = _lob(23, 0.55); _L2 = _lob(37, 0.4)
PIL = (30.0, 7.0, 3.3)    # pilar do telescópio: cx, cz, raio (em cima do platô)


def campos(X, Z):
    f0 = _supe(X, Z, 22.0, 25.0, 56.0, 52.0, 2.2, _L0)
    f1 = _supe(X, Z, -1.0, -4.0, 32.0, 20.5, 2.3, _L1)
    f2 = _supe(X, Z, 44.0, 17.0, 22.5, 19.5, 2.1, _L2)
    f3 = PIL[2] - np.hypot(X - PIL[0], Z - PIL[1])
    g3 = f3; g2 = np.maximum(f2, g3); g1 = np.maximum(f1, g2); g0 = np.maximum(f0, g1)
    fp = CRAT[2] - np.hypot(X - CRAT[0], Z - CRAT[1])
    fw = (CRAT[2] - 0.35) - np.hypot(X - CRAT[0], Z - CRAT[1])
    return g0, g1, g2, g3, fp, fw


def nivel(x, z):
    g = campos(np.float64(x), np.float64(z))
    return int(sum(1 for k in range(4) if g[k] > 0)) - 1     # -1 = vazio


def leito(x, z):
    return -CRAT[3] * suave((CRAT[2] - math.hypot(x - CRAT[0], z - CRAT[1])) / CRAT[4])


def chao_y(x, z):
    """altura do chão visível em (x, z) (sem escadas); VAZIO = None"""
    L = nivel(x, z)
    if L < 0: return None
    if L == 0 and math.hypot(x - CRAT[0], z - CRAT[1]) < CRAT[2]: return leito(x, z)
    return HN[L]


# ---------------------------------------------------------------- recorte P1 de polígonos
def _clip(poly, j, positivo):
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        va = a[2][j]; vb = b[2][j]
        ina = (va > 0) if positivo else (va < 0); inb = (vb > 0) if positivo else (vb < 0)
        if ina: out.append(a)
        if ina != inb:
            # ordem canônica para o ponto de corte ser idêntico nos dois triângulos vizinhos
            p, q = (a, b) if (a[0], a[1]) <= (b[0], b[1]) else (b, a)
            vp = p[2][j]; vq = q[2][j]
            t = vp / (vp - vq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t))
    return out


def _subdiv(tri, n):
    if n == 0: return [tri]
    a, b, c = tri
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    ab = mid(a, b); bc = mid(b, c); ca = mid(c, a)
    r = []
    for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)): r += _subdiv(t, n - 1)
    return r


class Ilha:
    pass


def construir_base():
    """grade, topos por nível (triângulos), segmentos de contorno e malha da cratera/água"""
    I = Ilha()
    xs = np.arange(-44.0, 96.0 + 1e-6, CELULA); zs = np.arange(-40.0, 92.0 + 1e-6, CELULA)
    X, Z = np.meshgrid(xs, zs)
    G = campos(X, Z)
    A = np.stack([np.where(np.abs(g) < 1e-9, 1e-7, g) for g in G], -1)      # (nz, nx, 6)
    I.topos = [[] for _ in range(4)]      # triângulos (p0,p1,p2) em x,z por nível (nível 0 sem a cratera)
    I.bacia = []                          # triângulos da cratera (x, z)
    I.agua = []                           # triângulos da superfície d'água
    I.segs = [[] for _ in range(4)]       # contornos g_k = 0: (p, q) com o fora à direita
    nz, nx = X.shape
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            v00 = (xs[ix], zs[iz], A[iz, ix]); v10 = (xs[ix + 1], zs[iz], A[iz, ix + 1])
            v01 = (xs[ix], zs[iz + 1], A[iz + 1, ix]); v11 = (xs[ix + 1], zs[iz + 1], A[iz + 1, ix + 1])
            tris = ((v00, v10, v11), (v00, v11, v01)) if (ix + iz) % 2 == 0 else ((v00, v10, v01), (v10, v11, v01))
            if A[iz:iz + 2, ix:ix + 2, 0].max() <= 0: continue
            for t in tris:
                _tri(I, t)
    return I


def _tri(I, t):
    # contornos
    for k in range(4):
        g = [v[2][k] for v in t]
        pos = [x > 0 for x in g]
        if all(pos) or not any(pos): continue
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if pos[a] != pos[b]:
                p, q = (t[a], t[b]) if (t[a][0], t[a][1]) <= (t[b][0], t[b][1]) else (t[b], t[a])
                s = p[2][k] / (p[2][k] - q[2][k])
                pts.append((p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s))
        if len(pts) != 2: continue
        # gradiente P1 -> normal de fora = -grad
        (x0, z0, a0), (x1, z1, a1), (x2, z2, a2) = t
        det = (x1 - x0) * (z2 - z0) - (x2 - x0) * (z1 - z0)
        if abs(det) < 1e-12: continue
        gx = ((a1[k] - a0[k]) * (z2 - z0) - (a2[k] - a0[k]) * (z1 - z0)) / det
        gz = ((a2[k] - a0[k]) * (x1 - x0) - (a1[k] - a0[k]) * (x2 - x0)) / det
        nx_, nz_ = -gx, -gz
        p, q = pts
        dx, dz = q[0] - p[0], q[1] - p[1]
        if dx * nx_ + dz * nz_ * 0 + (-dz) * 0 < 0 and False: pass
        # direita de (dx, dz) = (dz, -dx); precisa apontar para fora
        if dz * nx_ - dx * nz_ < 0: p, q = q, p
        I.segs[k].append((p, q))
    # topos
    for k in range(4):
        poly = list(t)
        poly = _clip(poly, k, True)
        if len(poly) < 3: continue
        if k < 3:
            poly = _clip(poly, k + 1, False)
            if len(poly) < 3: continue
        if k == 0:
            ring = _clip(list(poly), 4, False)      # fora da cratera
            bowl = _clip(list(poly), 4, True)       # dentro da cratera
            agua = _clip(list(bowl), 5, True) if len(bowl) >= 3 else []
            for P, dest in ((ring, I.topos[0]), (bowl, I.bacia), (agua, I.agua)):
                if len(P) >= 3:
                    for i in range(1, len(P) - 1): dest.append(((P[0][0], P[0][1]), (P[i][0], P[i][1]), (P[i + 1][0], P[i + 1][1])))
        else:
            for i in range(1, len(poly) - 1):
                I.topos[k].append(((poly[0][0], poly[0][1]), (poly[i][0], poly[i][1]), (poly[i + 1][0], poly[i + 1][1])))


def _chave(p): return (round(p[0] * 1e5), round(p[1] * 1e5))


def cadeias(segs):
    """liga os segmentos em polilinhas: lista de (pontos, fechada)"""
    ini = {}; fim = set()
    for i, (p, q) in enumerate(segs):
        ini.setdefault(_chave(p), []).append(i); fim.add(_chave(q))
    usado = [False] * len(segs); res = []
    def seguir(i0):
        pts = [segs[i0][0], segs[i0][1]]; usado[i0] = True
        while True:
            nxt = None
            for j in ini.get(_chave(pts[-1]), []):
                if not usado[j]: nxt = j; break
            if nxt is None: break
            usado[nxt] = True; pts.append(segs[nxt][1])
        return pts
    for i, (p, q) in enumerate(segs):
        if not usado[i] and _chave(p) not in fim:
            res.append((seguir(i), False))
    for i in range(len(segs)):
        if not usado[i]:
            pts = seguir(i)
            res.append((pts, _chave(pts[0]) == _chave(pts[-1])))
    return res


def reamostrar(pts, ds, fechada, n=None):
    P = np.array(pts, float)
    if fechada and np.allclose(P[0], P[-1]): P = P[:-1]
    Q = np.vstack([P, P[:1]]) if fechada else P
    d = np.hypot(*(Q[1:] - Q[:-1]).T); s = np.concatenate([[0], np.cumsum(d)]); L = s[-1]
    if L < 1e-6: return np.zeros((0, 2))
    if n is None: n = max(4 if fechada else 2, int(round(L / ds)) + (0 if fechada else 1))
    t = np.linspace(0, L, n, endpoint=not fechada)
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1)


def normais(P, fechada):
    n = len(P); N = np.zeros_like(P)
    for i in range(n):
        a = P[(i - 1) % n] if (fechada or i > 0) else P[i]
        b = P[(i + 1) % n] if (fechada or i < n - 1) else P[i]
        t = b - a; l = math.hypot(*t) or 1.0
        N[i] = (t[1] / l, -t[0] / l)
    return N


# ================================================================ malhas
GRAMA, CORTICA, PEDRA = 0.047, 0.094, 0.11
CASCA = [0x7b5a3a, 0x6a4c33, 0x8d6b45, 0x5d432f, 0x84613f, 0x724f36]
VERDE_A = 0x4f9d2c; VERDE_B = 0x82c940


def cor_grama(x, z, k=0):
    t = vn(x * 0.07, z * 0.07, 1) * 0.7 + vn(x * 0.31, z * 0.31, 2) * 0.3
    c = mixc(VERDE_A, VERDE_B, t)
    return mulc(c, 0.93 + 0.14 * vn(x * 0.9, z * 0.9, 3) + (0.05 if k >= 2 else 0.0))


def _orienta(a, b, c):
    """garante normal para cima (y>0) no triângulo 3D"""
    ux, uz = b[0] - a[0], b[2] - a[2]; vx, vz = c[0] - a[0], c[2] - a[2]
    return (a, b, c) if (uz * vx - ux * vz) > 0 else (a, c, b)


def _tri_cor(m, pts, cols, e=0.0):
    a, b, c = pts

    if (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]) <= 0:
        pts = (a, c, b); cols = (cols[0], cols[2], cols[1])
    m.tri3(pts[0], pts[1], pts[2], cols, e)


def desloc(s, y, k, A=0.6):
    """relevo da casca do penhasco (só para fora): faixas arredondadas separadas por sulcos"""
    u = s / 1.0; i0 = math.floor(u); f = u - i0
    ridge = 0.35 + 0.65 * _h(i0, k, 7)
    prof = ridge * math.sin(PI * f) ** 0.8
    return A * prof * (0.55 + 0.45 * vn(u * 0.9, y * 0.45, 3)), prof


def paredes(I, mundo, bri, saida):
    """paredes de casca de árvore em todos os contornos + beiral de grama; devolve o anel da base da silhueta"""
    sil = None
    for k in range(4):
        for pts, fechada in cadeias(I.segs[k]):
            if len(pts) < 5: continue
            if k == 0 and fechada:
                L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
                n = int(round(L / 0.55 / 32)) * 32
                P = reamostrar(pts, 0, True, n)
            else:
                P = reamostrar(pts, 0.5, fechada)
            if len(P) < 3: continue
            N = normais(P, fechada); n = len(P)
            d = np.hypot(*(np.roll(P, -1, 0) - P).T) if fechada else np.hypot(*(P[1:] - P[:-1]).T)
            S = np.concatenate([[0], np.cumsum(d)])
            ncol = n if fechada else n - 1
            ring0 = {}
            for i in range(ncol):

                j = (i + 1) % n
                M = (P[i] + P[j]) / 2; nm = N[i] + N[j]; nm = nm / (math.hypot(*nm) or 1)
                Lin = nivel(*(M - nm * 0.35)); Lout = nivel(*(M + nm * 0.35))
                if k == 0:
                    if Lin < 0 or Lout >= 0: continue
                    top = HN[Lin]; silh = True
                else:
                    if Lin != k or Lout < 0: continue
                    top = HN[k]; silh = False
                bots = []
                for v in (i, j):
                    if silh: bots.append(SKIRT)
                    else:
                        q = P[v] + N[v] * 0.35; cy = chao_y(*q); bots.append(SKIRT if cy is None else cy)
                nr = max(1, int(math.ceil((top - min(bots)) / 1.8)))
                verts = []
                for v, bot in zip((i, j), bots):
                    col = []
                    for r in range(nr + 1):
                        y = top + (bot - top) * r / nr
                        dd, prof = desloc(S[v], y, k)
                        if r == 0 or (r == nr and not silh): dd = 0.0
                        p = (P[v][0] + N[v][0] * dd, y, P[v][1] + N[v][1] * dd)
                        u = S[v] / 1.0; base = CASCA[int(_h(math.floor(u), k, 5) * len(CASCA)) % len(CASCA)]
                        sh = (0.62 + 0.55 * prof) * (0.88 + 0.24 * vn(u * 0.7, y * 0.3, 9)) * (0.80 + 0.25 * (1 - r / nr))
                        if y < 0.6: sh *= 0.88
                        col.append((p, mulc(base, sh)))
                    verts.append(col)
                for r in range(nr):
                    a, b = verts[0][r], verts[1][r]; c, dq = verts[1][r + 1], verts[0][r + 1]
                    mundo.tri3(a[0], b[0], c[0], (a[1], b[1], c[1]), CORTICA)
                    mundo.tri3(a[0], c[0], dq[0], (a[1], c[1], dq[1]), CORTICA)

                if silh:
                    saida.setdefault('ring0', {})[i] = verts[0][nr][0]
                    saida['ring0'][j] = verts[1][nr][0]
                    saida.setdefault('ring0c', {})[i] = verts[0][nr][1]; saida['ring0c'][j] = verts[1][nr][1]
                # beiral de grama + capim
                A0 = (P[i][0], top + 0.01, P[i][1]); A1 = (P[j][0], top + 0.01, P[j][1])
                B0 = (P[i][0] + N[i][0] * 0.30, top - 0.07, P[i][1] + N[i][1] * 0.30); B1 = (P[j][0] + N[j][0] * 0.30, top - 0.07, P[j][1] + N[j][1] * 0.30)
                C0 = (P[i][0] + N[i][0] * 0.20, top - 0.48, P[i][1] + N[i][1] * 0.20); C1 = (P[j][0] + N[j][0] * 0.20, top - 0.48, P[j][1] + N[j][1] * 0.20)
                g1 = cor_grama(M[0], M[1], k); g2 = mulc(g1, 0.78); g3 = mulc(g1, 0.55)
                mundo.tri3(A0, A1, B1, (g1, g1, g2), GRAMA); mundo.tri3(A0, B1, B0, (g1, g2, g2), GRAMA)
                mundo.tri3(B0, B1, C1, (g2, g2, g3), GRAMA); mundo.tri3(B0, C1, C0, (g2, g3, g3), GRAMA)
                if i % 2 == 0:
                    h = 0.55 + 0.5 * _h(i, k, 11)
                    mid = ((C0[0] + C1[0]) / 2 + N[i][0] * 0.05, top - 0.48 - h, (C0[2] + C1[2]) / 2 + N[i][1] * 0.05)
                    mundo.tri3(C0, C1, mid, (g3, g3, mulc(g1, 0.9)), 0.14)
            if k == 0 and fechada: saida['sil'] = (P, N, S, n)


# ================================================================ resto da ilha
def _borda2(th):
    """ponto da borda do platô (nível 2) no ângulo th"""
    lo, hi = 0.0, 40.0
    for _ in range(30):
        m = (lo + hi) / 2
        if campos(np.float64(44 + m * math.cos(th)), np.float64(17 + m * math.sin(th)))[2] > 0: lo = m
        else: hi = m
    return lo


def escadas():
    """lista de degraus (cx, cz, dirx, dirz, comprimento, largura, altura). Direção = sentido da subida"""
    z = 0.0
    while nivel(2.0, z) >= 1: z += 0.1
    reta = [(2.0, z - 0.2 + (19 - i + 0.5) * 0.7, 0.0, -1.0, 0.8, 3.0, (i + 1) * 0.45) for i in range(20)]
    pts = []
    for t in np.linspace(math.radians(88), math.radians(-8), 41):
        r = _borda2(t) + 1.7
        pts.append((44 + r * math.cos(t), 17 + r * math.sin(t)))
    curva = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz)
        curva.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, dx / l, dz / l, l + 0.25, 2.8, (i + 1) * 0.45))
    # patamar do topo, entrando no platô
    x, z2 = curva[-1][0], curva[-1][1]
    d = math.hypot(44 - x, 17 - z2)
    curva.append((x + (44 - x) / d * 1.8, z2 + (17 - z2) / d * 1.8, (44 - x) / d, (17 - z2) / d, 3.0, 3.0, TOPO))
    return reta, curva


def _pedra(v):
    return mulc(0x9d948a, 0.82 + 0.3 * v)


def _bloco(m, pts_base, y0, y1, cor, e=PEDRA):
    """prisma de 4 cantos (x, z) entre alturas que podem variar por canto"""
    A = [(x, y0[i], z) for i, (x, z) in enumerate(pts_base)]
    B = [(x, y1[i], z) for i, (x, z) in enumerate(pts_base)]
    for i in range(4):
        j = (i + 1) % 4
        m.quad(A[i], A[j], B[j], B[i], mulc(cor, 0.82 + 0.06 * i), e)
    m.quad(B[0], B[1], B[2], B[3], mulc(cor, 1.14), e)


def _orbe(m, x, y, z, r, c, e=0.85):
    v = [(x + r, y, z), (x, y, z + r), (x - r, y, z), (x, y, z - r)]
    for i in range(4):
        m.tri(v[i], v[(i + 1) % 4], (x, y + r * 1.5, z), c, e)
        m.tri(v[(i + 1) % 4], v[i], (x, y - r * 1.5, z), mulc(c, 0.75), e)


def _lanterna(mundo, x, y, z, c=0x5fe8ff):
    mundo.torno(x, y, z, [(0.42, 0), (0.34, 0.25), (0.22, 0.4), (0.2, 1.25), (0.38, 1.4), (0.3, 1.55), (0, 1.55)], 0xa79bb8, PEDRA, 8)
    _orbe(mundo, x, y + 1.98, z, 0.24, c)
    for i in range(4):
        q = i * PI / 2 + PI / 4
        _orbe(mundo, x + math.cos(q) * 0.55, y + 1.8 + 0.3 * (i % 2), z + math.sin(q) * 0.55, 0.05, c, 0.91)


def _degraus(mundo, lista):
    n = len(lista)
    W = [w + max(0, 4 - i) * 0.35 for i, (_, _, _, _, _, w, _) in enumerate(lista)]   # pé da escada alargado
    nos = []   # (x, z, lateral x, lateral z, altura do corrimão, meia largura)
    for i in range(n + 1):
        a = lista[max(0, i - 1)]; b = lista[min(n - 1, i)]
        dx, dz = a[2] + b[2], a[3] + b[3]; l = math.hypot(dx, dz) or 1; dx /= l; dz /= l
        if i == 0: x, z = b[0] - b[2] * b[4] / 2, b[1] - b[3] * b[4] / 2
        else: x, z = a[0] + a[2] * a[4] / 2, a[1] + a[3] * a[4] / 2
        h = lista[0][6] * 0.4 if i == 0 else a[6]
        nos.append((x, z, -dz, dx, h + 0.75, W[min(i, n - 1)] / 2))
    for i, (cx, cz, dx, dz, l, _, h) in enumerate(lista):
        w = W[i]; ang = math.atan2(dz, dx)
        mundo.caixa(cx, (h - 0.16) / 2, cz, l - 0.05, h - 0.16, w, 0x574f66, PEDRA, ang)
        # piso em 3 lajes com beiral saliente
        for k in (-1, 0, 1):
            off = k * w / 3
            mundo.caixa(cx - dz * off - dx * 0.07, h - 0.08 + 0.008 * _h(i, k + 2), cz + dx * off - dz * 0.07,
                        l + 0.12, 0.16, w / 3 - 0.05, mulc(0xc3b8cc, 0.84 + 0.25 * _h(i, k + 5)), PEDRA, ang)
        if i % 4 == 1:   # filete mágico sob o beiral
            mundo.caixa(cx - dx * (l / 2 + 0.02), h - 0.24, cz - dz * (l / 2 + 0.02), 0.03, 0.05, w * 0.55, 0x66e6ff, 0.85, ang)
    for i, (p, q) in enumerate(zip(nos, nos[1:])):
        for s_ in (-1, 1):
            def canto(no, extra): return (no[0] + no[2] * s_ * (no[5] + extra), no[1] + no[3] * s_ * (no[5] + extra))
            base = [canto(p, -0.02), canto(q, -0.02), canto(q, 0.45), canto(p, 0.45)]
            topo = [p[4], q[4], q[4], p[4]]
            y, f = 0.0, 0
            while y < min(p[4], q[4]) - 0.02:   # fiadas de pedra com junta e relevo
                alt = 0.62
                sai = 0.45 + 0.13 * _h(i, f, s_ + 3)
                bl = [canto(p, -0.02), canto(q, -0.02), canto(q, sai), canto(p, sai)]
                c = (0x8d829c, 0x766b88, 0x9a8ca0, 0x6f6a86)[int(_h(i, f, s_ + 9) * 4) % 4]
                _bloco(mundo, bl, [y] * 4, [min(y + alt - 0.05, t) for t in topo], c)
                y += alt; f += 1
            capa = [canto(p, -0.1), canto(q, -0.1), canto(q, 0.66), canto(p, 0.66)]
            _bloco(mundo, capa, [t - 0.04 for t in topo], [t + 0.2 for t in topo], 0xd2c6da)
    for no in (nos[0], nos[-1]):
        for s_ in (-1, 1):
            x, z = no[0] + no[2] * s_ * (no[5] + 0.3), no[1] + no[3] * s_ * (no[5] + 0.3)
            _lanterna(mundo, x, max(0.0, no[4] - 0.75), z, 0x5fe8ff if s_ > 0 else 0xc77dff)


def _caminho(curva):
    """curva suave (Catmull-Rom) bem afastada da cratera: pelo menos 6 m de grama entre as duas"""
    ret = escadas()[0]
    c = [(2.0, ret[0][1] + 0.9), (-2.0, 40), (0.5, 53), (9, 62), (22, 66), (35, 63), (44, 54), (curva[0][0] + 0.3, curva[0][1] + 1.0)]
    c = [c[0]] + c + [c[-1]]; pts = []
    for p0, p1, p2, p3 in zip(c, c[1:], c[2:], c[3:]):
        for i in range(8):
            t = i / 8
            pts.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                                    + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return pts + [c[-1]]


def _perto_caminho(x, z, pts):
    d = 1e9
    for a, b in zip(pts, pts[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
        d = min(d, math.hypot(x - a[0] - dx * t, z - a[1] - dz * t))
    return d


def _laje(m, pol, alt, cor, k):
    """laje esculpida: lateral, chanfro e topo levemente abaulado"""
    cx = sum(p[0] for p in pol) / len(pol); cz = sum(p[1] for p in pol) / len(pol)
    def anel(e, y): return [(cx + (x - cx) * e, y, cz + (z - cz) * e) for x, z in pol]
    a, b, c = anel(0.95, 0.0), anel(0.93, alt * 0.75), anel(0.82, alt)
    n = len(pol)
    for i in range(n):
        j = (i + 1) % n
        m.quad(a[i], a[j], b[j], b[i], mulc(cor, 0.6), PEDRA)
        m.quad(b[i], b[j], c[j], c[i], mulc(cor, 0.9), PEDRA)
        _tri_cor(m, (c[i], c[j], (cx, alt + 0.025 * _h(k, 3), cz)), (cor, cor, mulc(cor, 1.08)), PEDRA)


def _trilha(mundo, curva):
    pts = _caminho(curva)
    P = reamostrar(pts, 0.6, False); N = normais(P, False); n = len(P)
    for i in range(n - 1):     # leito de terra e meio-fio entalhado
        a, b, na, nb = P[i], P[i + 1], N[i], N[i + 1]
        q = lambda p, nn, d: (p[0] + nn[0] * d, p[1] + nn[1] * d)
        _bloco(mundo, [q(a, na, -1.75), q(b, nb, -1.75), q(b, nb, 1.75), q(a, na, 1.75)], [-0.05] * 4, [0.02] * 4, 0x4a3b4e)
        for s_ in (-1, 1):
            alt = 0.17 + 0.07 * _h(i, s_ + 5)
            _laje(mundo, [q(a, na, s_ * 1.62), q(b, nb, s_ * 1.62), q(b, nb, s_ * 2.02), q(a, na, s_ * 2.02)], alt, 0xd6c8c0, i)
            if i % 22 == 5:    # filete de luz e flores ao lado do caminho
                x, z = q(a, na, s_ * 2.45)
                _lanterna(mundo, x, 0.0, z, 0x6fe8ff if s_ > 0 else 0xd28cff)
    # lajes irregulares encaixadas (Voronoi no plano do caminho)
    comp = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    def mundo_de(u, v):
        x = np.interp(u, comp, P[:, 0]); z = np.interp(u, comp, P[:, 1])
        nx = np.interp(u, comp, N[:, 0]); nz = np.interp(u, comp, N[:, 1])
        return (x + nx * v, z + nz * v)
    sem = []
    for i in range(int(comp[-1] / 0.85)):
        for j, v in enumerate((-1.05, 0.0, 1.05)):
            sem.append((i * 0.85 + 0.42 * (j % 2) + (_h(i, j, 1) - 0.5) * 0.45, v + (_h(i, j, 2) - 0.5) * 0.4))
    for k, (su, sv) in enumerate(sem):
        pol = [(su - 1.3, -1.55), (su + 1.3, -1.55), (su + 1.3, 1.55), (su - 1.3, 1.55)]
        for ou, ov in sem[max(0, k - 9):k + 10]:
            if (ou, ov) == (su, sv): continue
            d = lambda p: (p[0] - (su + ou) / 2) * (ou - su) + (p[1] - (sv + ov) / 2) * (ov - sv)
            out = []
            for a, b in zip(pol, pol[1:] + pol[:1]):
                da, db = d(a), d(b)
                if da <= 0: out.append(a)
                if (da <= 0) != (db <= 0): t = da / (da - db); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            pol = out
            if len(pol) < 3: break
        if len(pol) < 3 or su < 0 or su > comp[-1]: continue
        cor = (0xe0d2c8, 0xbfb4cc, 0xd4bcb8, 0xaeb6c8)[int(_h(k, 4) * 4) % 4]
        _laje(mundo, [mundo_de(u, v) for u, v in pol], 0.09 + 0.05 * _h(k, 6), cor, k)


def _penhasco(mundo, I, reta, curva):
    """rochas em relevo e raízes grossas sobre as paredes"""
    for k in range(4):
        for pts, fechada in cadeias(I.segs[k]):
            if len(pts) < 5: continue
            P = reamostrar(pts, 0.95, fechada)
            if len(P) < 3: continue
            N = normais(P, fechada)
            for i, ((px, pz), (nx, nz)) in enumerate(zip(P, N)):
                if nivel(px - nx * 0.4, pz - nz * 0.4) != (k if k else max(0, nivel(px - nx * 0.4, pz - nz * 0.4))): continue
                if any(math.hypot(px - d[0], pz - d[1]) < 3.2 for d in reta + curva): continue
                fora = chao_y(px + nx * 0.5, pz + nz * 0.5)
                top = HN[max(0, nivel(px - nx * 0.4, pz - nz * 0.4))]
                if fora is not None and fora >= top: continue
                bot = SKIRT - 1.0 if fora is None else fora
                y, j = bot, 0
                while y < top - 1.2:
                    h = min(top - 0.55 - y, 1.8 + 3.0 * _h(i, j, k + 61))
                    r = 0.35 + 0.4 * _h(i, j, k + 62); sai = 0.2 + 0.3 * _h(i, j, k + 63)
                    aneis = []
                    for t, e in ((0, 0.45), (0.18, 1.0), (0.75, 0.85), (1.0, 0.3)):
                        ox = px + nx * (sai * e); oz = pz + nz * (sai * e)
                        aneis.append([(ox + math.cos(q * PI / 3 + i) * r * e * (0.8 + 0.4 * _h(i * 7 + q, j, 5)), y + h * t,
                                       oz + math.sin(q * PI / 3 + i) * r * e * (0.8 + 0.4 * _h(i * 7 + q, j, 6))) for q in range(6)])
                    cor = mulc(CASCA[int(_h(i, j, 64) * 6) % 6], 1.0 + 0.3 * _h(i, j, 65))
                    for a, b in zip(aneis, aneis[1:]):
                        for q in range(6):
                            w = (q + 1) % 6
                            mundo.quad(a[q], a[w], b[w], b[q], cor, CORTICA)
                    y += h * 0.8; j += 1
                if i % 9 == 4:   # raiz retorcida descendo da borda
                    tx, tz = -nz, nx; ant = None
                    comp = min(top - bot, 3.0 + 5.0 * _h(i, k, 66))
                    for st in range(15):
                        t = st / 14
                        d = 0.15 + 0.75 * math.sin(min(1, t * 3) * PI / 2) + 0.15 * math.sin(t * 11 + i)
                        lat = math.sin(t * 7 + i) * 0.45
                        c = (px + nx * d + tx * lat, top - 0.05 - t * comp, pz + nz * d + tz * lat)
                        rr = 0.2 * (1 - t) + 0.03
                        anel = [(c[0] + (tx * math.cos(q) + nx * math.sin(q)) * rr, c[1], c[2] + (tz * math.cos(q) + nz * math.sin(q)) * rr)
                                for q in (0, 1.57, 3.14, 4.71)]
                        if ant:
                            for q in range(4):
                                mundo.quad(ant[q], ant[(q + 1) % 4], anel[(q + 1) % 4], anel[q], 0x96704c, CORTICA)
                        ant = anel


def _agua(agua, I):
    """formato do AguaGfx: brilho = tipo; 'normal' = (profundidade, distância do impacto, 0)"""
    ix, iz = _impacto()
    for t in I.agua:
        for q in _subdiv(t, 1):
            for x, z in q:
                agua.vert((x, AGUA_Y, z), 0x808000, 0.0, (max(0.09, AGUA_Y - leito(x, z)), math.hypot(x - ix, z - iz), 0))


def _fita(agua, pts, larg, tipo):
    """fita de água: pts = [(x, y, z)]; lado perpendicular à direção geral"""
    dx, dz = pts[-1][0] - pts[0][0], pts[-1][2] - pts[0][2]; l = math.hypot(dx, dz)
    sx, sz = -dz / l, dx / l
    cor = int(min(1, larg / 3) * 255) << 16
    v = 0.0
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = math.dist(a, b); nq = len(pts) - 1
        def V(p, s, vv, bat): agua.vert((p[0] + sx * s * larg, p[1], p[2] + sz * s * larg), cor, tipo, (s, vv, bat))
        ba, bb = suave((i / nq - 0.8) * 5), suave(((i + 1) / nq - 0.8) * 5)
        for s0, s1 in ((-1, 0), (0, 1)):
            V(a, s0, v, ba); V(a, s1, v, ba); V(b, s1, v + d, bb)
            V(a, s0, v, ba); V(b, s1, v + d, bb); V(b, s0, v + d, bb)
        v += d


def _queda():
    th = math.atan2(CRAT[1] - 17, CRAT[0] - 44); r = _borda2(th)
    return th, r, math.cos(th), math.sin(th)


def _impacto():
    th, r, c, s = _queda()
    return 44 + c * (r + 3.2), 17 + s * (r + 3.2)


def _cachoeira(mundo, agua, G):
    th, r, c, s = _queda()
    P = lambda d, y: (44 + c * d, y, 17 + s * d)
    nasc = r - 7.5
    _fita(agua, [P(nasc + (r - nasc) * i / 8, TOPO + 0.09) for i in range(9)], 1.7, 0.2)
    curva = [P(r + 3.2 * t, TOPO + 0.09 - (TOPO + 0.2) * t * t) for t in (i / 28 for i in range(29))]
    _fita(agua, curva, 2.0, 0.2)
    _fita(agua, [(x + c * 0.25, y, z + s * 0.25) for x, y, z in curva], 1.3, 0.3)
    for i in range(7):
        a = th + PI + (i - 3) * 0.45
        _cristal(mundo, None, 44 + c * nasc + math.cos(a) * 2.0, TOPO + 1.0, 17 + s * nasc + math.sin(a) * 2.0, 0.55, 2.8 - abs(i - 3) * 0.5)
    ix, iz = _impacto()
    for i in range(90):         # respingos (tipo 0,5) e névoa (tipo 0,6)
        a = i * 2.4; rr = 1.9 * _h(i, 41)
        g = (ix + math.cos(a) * rr, AGUA_Y + 0.1, iz + math.sin(a) * rr)
        for dx, dy in ((-0.07, 0), (0.07, 0), (0, 0.14)):
            agua.vert((g[0] + dx, g[1] + dy, g[2]), 0xe8fbff, 0.5, (_h(i, 42), math.cos(a) * 1.6, math.sin(a) * 1.6))
    for i in range(34):
        x, z = ix + (_h(i, 43) - 0.5) * 6, iz + (_h(i, 44) - 0.5) * 4
        q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for k in (0, 1, 2, 0, 2, 3):
            a, b = q[k]
            agua.vert((x + a * 1.1, AGUA_Y + 0.7 + b * 1.1, z), 0xcfe8ff, 0.6, (a, b, _h(i, 45)))


def _magia(mundo, col_ext, G, reta, curva):
    pts = _caminho(curva)
    def livre(x, z, folga=0.0):
        if -12 - folga < x < 9 + folga and -9 - folga < z < 11 + folga: return False          # casa
        if -24 < x < -16 and -5 < z < 3: return False                                          # horta
        if math.hypot(x - CRAT[0], z - CRAT[1]) < CRAT[2] + 0.5 + folga: return False
        if _perto_caminho(x, z, pts) < 2.8 + folga: return False
        return all(math.hypot(x - d[0], z - d[1]) > 3.0 + folga for d in reta + curva)
    def borda(x, z, k): return any(nivel(x + a, z + b) != k for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    r = random.Random(9); tufos = cogu = flor = vaga = 0
    for i in range(16000):
        x, z = r.uniform(-34, 80), r.uniform(-26, 78)
        k = nivel(x, z)
        if k < 0 or borda(x, z, k) or not livre(x, z): continue
        y = HN[k]
        if tufos < 1300:
            tufos += 1; c = cor_grama(x, z)
            for j in range(3):
                a = j * 2.1 + i; h = r.uniform(0.18, 0.42)
                mundo.tri3((x + math.cos(a) * 0.1, y, z + math.sin(a) * 0.1), (x - math.sin(a) * 0.07, y, z + math.cos(a) * 0.07),
                           (x + math.cos(a) * 0.24, y + h, z + math.sin(a) * 0.24), (mulc(c, 0.8), mulc(c, 0.9), mulc(c, 1.35)), 0.14)
        elif flor < 420:
            flor += 1; c = (0xff8ad8, 0x8ad8ff, 0xc79aff, 0xfff0a0)[i % 4]
            mundo.tri((x - 0.015, y, z), (x + 0.015, y, z), (x, y + 0.28, z), 0x3f8a3a, 0.071)
            _orbe(mundo, x, y + 0.31, z, 0.07, c, 0.6)
    # moitas de cogumelos luminosos ao pé dos penhascos
    for i in range(9000):
        x, z = r.uniform(-34, 80), r.uniform(-26, 78)
        k = nivel(x, z)
        if k < 0 or cogu >= 55 or not livre(x, z, 0.8): continue
        viz = max(nivel(x + 1.6, z), nivel(x - 1.6, z), nivel(x, z + 1.6), nivel(x, z - 1.6))
        if viz <= k or max(nivel(x + 0.7, z), nivel(x - 0.7, z), nivel(x, z + 0.7), nivel(x, z - 0.7)) > k: continue
        cogu += 1; y = HN[k]; c = (0x45e0ff, 0xb66bff, 0xff6fc8)[cogu % 3]
        for j in range(3):
            mx, mz, h = x + math.cos(j * 2.3) * 0.4 * j / 2, z + math.sin(j * 2.3) * 0.4 * j / 2, r.uniform(0.3, 0.8) * (1 - j * 0.2)
            mundo.torno(mx, y, mz, [(0.09, 0), (0.06, h)], 0xe8dcf0, 0.3, 6)
            mundo.torno(mx, y + h, mz, [(h * 0.5, -0.04), (h * 0.36, h * 0.22), (0, h * 0.34)], c, 0.75, 9)
    # vagalumes
    for i in range(3000):
        x, z = r.uniform(-34, 80), r.uniform(-26, 78)
        k = nivel(x, z)
        if k < 0 or vaga >= 150 or not livre(x, z): continue
        vaga += 1
        _orbe(mundo, x, HN[k] + r.uniform(0.6, 3.0), z, 0.045, (0xaef8ff, 0xffe9a0, 0xe0b0ff)[vaga % 3], 0.91)
    # cristais nas paredes e base do futuro portal no fundo da cratera
    cx, cz, R, fundo = CRAT[0], CRAT[1], CRAT[2], CRAT[3]
    for i in range(46):
        a = i * 2.399; y = -1.8 - (fundo - 3) * _h(i, 51)
        d = R - CRAT[4] * min(1, -y / fundo) * 0.7 - 0.35
        _cristal(mundo, None, cx + math.cos(a) * d, y, cz + math.sin(a) * d, 0.2 + 0.35 * _h(i, 52), 0.8 + 1.4 * _h(i, 53))
    base = -fundo + 0.05
    mundo.torno(cx, base, cz, [(6.2, 0), (5.8, 0.5), (4.6, 0.5), (4.4, 0.25), (0, 0.25)], 0x7a6e9c, PEDRA, 24)
    for i in range(24):
        a = i * 2 * PI / 24
        mundo.caixa(cx + math.cos(a) * 5.2, base + 0.54, cz + math.sin(a) * 5.2, 0.7, 0.05, 0.25, 0x66f0ff, 0.85, a)


def _topos(mundo, I):
    for k in range(4):
        for t in I.topos[k]:
            pts = [(x, HN[k], z) for x, z in t]
            _tri_cor(mundo, pts, [cor_grama(x, z, k) for x, z in t], GRAMA)
    for t in I.bacia:
        for q in _subdiv(t, 2):
            pts = [(x, leito(x, z), z) for x, z in q]
            cols = []
            for x, y, z in pts:
                if y > -0.05: cols.append(cor_grama(x, z)); continue
                u = math.atan2(z - CRAT[1], x - CRAT[0]) * 19
                c = mulc(CASCA[int(_h(math.floor(u), 2) * 6) % 6], 0.6 + 0.5 * vn(u * 2, y * 0.8))
                cols.append(mixc(c, 0x1b2a55, suave(-y / 13)))
            _tri_cor(mundo, pts, cols, GRAMA if min(p[1] for p in pts) > -0.3 else CORTICA)


def _cristal(mundo, bri, x, y, z, r, h):
    anel = [(x + math.cos(i * PI / 3) * r, y, z + math.sin(i * PI / 3) * r) for i in range(6)]
    for i in range(6):
        a, b = anel[i], anel[(i + 1) % 6]
        mundo.tri(a, b, (x, y - h, z), mulc(0x40b8ff, 0.7 + 0.1 * i), 0.9)
        mundo.tri(b, a, (x, y + h * 0.4, z), mulc(0x90e0ff, 0.7 + 0.06 * i), 0.9)


def _baixo(mundo, bri, saida):
    """rocha facetada em cone, cristais azuis e cipós"""
    n = saida['sil'][3]
    topo = [saida['ring0'][i] for i in range(n) if i in saida['ring0']]
    n = len(topo)
    cx = sum(p[0] for p in topo) / n; cz = sum(p[2] for p in topo) / n

    def anel(m, esc, y, jit, k):
        r = []
        for i in range(m):
            p = topo[int((i + (0.5 if k % 2 else 0.0)) * n / m) % n]
            e = esc * (1 + (_h(i, k, 3) - 0.5) * jit)
            r.append((cx + (p[0] - cx) * e, y + (_h(i, k, 4) - 0.5) * jit * 14, cz + (p[2] - cz) * e))
        return r

    aneis = [topo]
    for k, (m, esc, y, jit) in enumerate(((96, 0.96, -7.0, 0.1), (72, 0.88, -15, 0.16), (56, 0.75, -24, 0.22),
                                          (44, 0.6, -34, 0.26), (32, 0.45, -44, 0.3), (20, 0.29, -55, 0.3), (12, 0.14, -66, 0.3))):
        aneis.append(anel(m, esc, y, jit, k + 1))
    aneis.append([(cx, -76.0, cz)] * 3)
    for k, (a, b) in enumerate(zip(aneis, aneis[1:])):
        i = j = 0; na, nb = len(a), len(b)
        while i < na or j < nb:
            if j >= nb or (i < na and (i + 1) / na <= (j + 1) / nb):
                t = (a[i % na], a[(i + 1) % na], b[j % nb]); i += 1
            else:
                t = (a[i % na], b[(j + 1) % nb], b[j % nb]); j += 1
            q = _h(i, j, k + 20)
            cor = mulc((0x514a55, 0x433d4c, 0x625a62)[int(q * 3) % 3], 0.5 + 1.1 * _h(j, i, k))
            e = PEDRA
            if k > 0 and q > 0.965: cor, e = 0x2a86e8, 0.75
            mundo.tri(*t, cor, e)
    for i in range(30):
        a = aneis[2 + i % 5]; p = a[int(_h(i, 8) * len(a)) % len(a)]
        h = 1.0 + 1.6 * _h(i, 9)
        _cristal(mundo, bri, cx + (p[0] - cx) * 1.04, p[1], cz + (p[2] - cz) * 1.04, h * 0.32, h)
    _cristal(mundo, bri, cx, -77.0, cz, 4.2, 12.0)
    for dx, dz in ((2.2, 1.0), (-1.8, 1.6), (0.3, -2.2)):
        _cristal(mundo, bri, cx + dx * 2, -72.0, cz + dz, 1.0, 3.6)
    # cipós pendurados na borda
    for i in range(0, n, 7):
        p = topo[i]; ox, oz = p[0] - cx, p[2] - cz; l = math.hypot(ox, oz)
        ox, oz = ox / l, oz / l
        x, z = p[0] + ox * 0.45, p[2] + oz * 0.45
        comp = 2.5 + 8.0 * _h(i, 31) ** 2
        for j in range(int(comp / 0.55)):
            y = 0.1 - j * 0.55
            sx = x + math.sin(j * 0.9 + i) * 0.12
            mundo.tri((sx - oz * 0.04, y, z + ox * 0.04), (sx + oz * 0.04, y, z - ox * 0.04), (sx, y - 0.6, z), 0x3f6a2c)
            s = 1 if j % 2 else -1
            w = 0.42 * (1 - j * 0.55 / comp * 0.5)
            mundo.tri((sx, y, z), (sx - oz * s * w, y - 0.1, z + ox * s * w), (sx - oz * s * w * 0.3 + ox * 0.15, y - w, z + ox * s * w * 0.3 + oz * 0.15),
                      mulc(0x5f9c38, 0.7 + 0.6 * _h(i, j)), 0.1)


def plataformas(reta, curva):
    """grade de 0,5 m amostrada da mesma função do desenho (chão + degraus), juntada em retângulos"""
    C = 0.5; X0, Z0 = -44.0, -40.0; NX, NZ = 280, 264
    xs = X0 + (np.arange(NX) + 0.5) * C; zs = Z0 + (np.arange(NZ) + 0.5) * C
    X, Z = np.meshgrid(xs, zs)
    G = campos(X, Z)
    lv = sum((G[k] > 0).astype(int) for k in range(4)) - 1
    H = np.full(X.shape, np.nan)
    for k in range(4): H[lv == k] = HN[k]
    H[(lv == 0) & (np.hypot(X - CRAT[0], Z - CRAT[1]) < CRAT[2])] = np.nan     # cratera: o jogo usa leito()
    for cx, cz, dx, dz, l, w, h in reta + curva:
        u = (X - cx) * dx + (Z - cz) * dz; v = -(X - cx) * dz + (Z - cz) * dx
        m = (np.abs(u) <= l / 2) & (np.abs(v) <= w / 2)
        H[m] = np.fmax(H[m], h)
    abertos = {}; res = []
    for iz in range(NZ + 1):
        runs = set(); ix = 0
        while iz < NZ and ix < NX:
            h = H[iz, ix]; j = ix + 1
            if not np.isnan(h):
                while j < NX and H[iz, j] == h: j += 1
                runs.add((ix, j, float(h)))
            ix = j
        for r in [r for r in abertos if r not in runs]:
            res.append((X0 + r[0] * C, X0 + r[1] * C, Z0 + abertos.pop(r) * C, Z0 + iz * C, r[2]))
        for r in runs: abertos.setdefault(r, iz)
    return res


def construir(G, PLATAFORMAS, CANTEIROS):
    import lar_moveis as LM
    mundo, bri, agua, col_ext, viga = G['mundo'], G['bri'], G['agua'], G['col_ext'], G['viga']
    I = construir_base(); saida = {}
    _topos(mundo, I)
    paredes(I, mundo, bri, saida)
    _baixo(mundo, bri, saida)
    reta, curva = escadas()
    _degraus(mundo, reta); _degraus(mundo, curva)
    _trilha(mundo, curva)
    _penhasco(mundo, I, reta, curva)
    _agua(agua, I)
    _cachoeira(mundo, agua, G)
    _magia(mundo, col_ext, G, reta, curva)
    PLATAFORMAS += plataformas(reta, curva)
    # horta ao ar livre no terraço (6 canteiros com borda de madeira)
    for bx in (-2.2, 0.0, 2.2):
        for bz in (-1.5, 1.5):
            x, z = -20.0 + bx, -1.0 + bz
            mundo.caixa(x, BASE + 0.2, z, 1.8, 0.4, 1.15, 0x8a6444)
            mundo.caixa(x, BASE + 0.42, z, 1.6, 0.05, 0.95, 0x4a3428)
            CANTEIROS.append((x, z, BASE + 0.46))
    # luneta em cima do pilar
    px, pz = PIL[0], PIL[1]
    mundo.torno(px, PICO, pz, [(0.2, 0), (0.15, 1.3), (0, 1.3)], 0x6a5238, 0, 8)
    viga(mundo, (px - 0.6, PICO + 1.2, pz + 0.6), (px + 0.9, PICO + 2.1, pz - 0.9), 0.4, 0.4, 0xd8a840)
    col_ext(px, pz, 0.4, ytopo=PICO + 2.0)
    for x, y, z in ((-14, BASE, 12), (40, TOPO, 30), (-6, 0, 44)):
        _lanterna(mundo, x, y, z); col_ext(x, z, 0.35, ytopo=y + 1.6)
    LM.luz(22.0, 2.0, 40.0); LM.luz(px, PICO + 2.0, pz)
