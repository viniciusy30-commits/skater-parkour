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
import functools
import math, random, sys
import numpy as np
import biblioteca as BIB

PI = math.pi
BASE = 9.0
TOPO = 18.0
PICO = 21.6
HN = [0.0, BASE, TOPO, PICO]        # altura de cada nível
SKIRT = -2.2                          # onde a parede da borda vira o cone de baixo
CRAT = (22.0, 40.0, 15.0, 12.0, 2.6)   # cx, cz, raio, profundidade, suavidade (igual a POCAS em gen_casa.py)
AGUA_Y = -0.12
XR = -4.0                             # centro da escadaria reta (terraço -> ronda): fica onde era a horta, no lado oeste
CELULA = 1.5                          # grade dos topos
# Boca rebaixada na muralha do platô; fica inteiramente abaixo do topo (y=18).
# A calha desce do piso até essa abertura e continua como cortina d'água.
CASC_BOCA_Y = 16.48
CASC_BOCA_ALT = (14.65, 16.55)
CASC_BOCA_MEIA = 7.5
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
PIL = (30.0, 7.0, -1.0)   # antigo pilar da luneta (raio negativo = não existe; a praça ocupa o topo todo)


def campos(X, Z):
    f0 = _supe(X, Z, 22.0, 25.0, 56.0, 52.0, 2.2, _L0)
    f1 = _supe(X, Z, -1.0, -4.0, 32.0, 20.5, 2.3, _L1)
    f2 = _supe(X, Z, 44.0, 17.0, 22.5, 19.5, 2.1, _L2)
    f3 = PIL[2] - np.hypot(X - PIL[0], Z - PIL[1])
    g3 = f3; g2 = np.maximum(f2, g3); g1 = np.maximum(f1, g2); g0 = np.maximum(f0, g1)
    rio = np.minimum(3.8 - np.abs(X - CRAT[0]), Z - 40.0)
    fp = np.maximum(CRAT[2] - np.hypot(X - CRAT[0], Z - CRAT[1]), rio)
    fw = np.maximum((CRAT[2] - 0.0) - np.hypot(X - CRAT[0], Z - CRAT[1]), rio - 0.3)     # v155: a água vai até a borda da cratera
    return g0, g1, g2, g3, fp, fw


def nivel(x, z):
    g = campos(np.float64(x), np.float64(z))
    return int(sum(1 for k in range(4) if g[k] > 0)) - 1     # -1 = vazio


def _fim_rio():
    z = 60.0
    while campos(np.float64(CRAT[0]), np.float64(z))[0] > 0: z += 0.05
    return round(z, 2)


def leito(x, z):
    d = CRAT[3] * suave((CRAT[2] - math.hypot(x - CRAT[0], z - CRAT[1])) / CRAT[4])
    if 40 < z < RIO_FIM: d = max(d, 1.8 * suave((3.8 - abs(x - CRAT[0])) / 1.2))
    return -d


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


RIO_FIM = _fim_rio()
PONTE_Z, PONTE_M, PONTE_H = 65.5, 6.5, 1.5    # ponte em arco: z, meio vão, altura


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
RELVA = 0.02
CASCA = [0xb8916c, 0xa67f62, 0xc7a278, 0x96705e, 0xbd9670, 0xa98468]
VERDE_A = 0x5f9a42; VERDE_B = 0x8cbf56


def cor_grama(x, z, k=0):
    """cor do piso de pedra (o nome antigo ficou): um tom por nível, com manchas largas"""
    import cidade
    t = vn(x * 0.09, z * 0.09, 1) * 0.7 + vn(x * 0.31, z * 0.31, 2) * 0.3
    return mulc(cidade.PISO[max(0, min(3, k))], 0.9 + 0.18 * t)


def _orienta(a, b, c):
    """garante normal para cima (y>0) no triângulo 3D"""
    ux, uz = b[0] - a[0], b[2] - a[2]; vx, vz = c[0] - a[0], c[2] - a[2]
    return (a, b, c) if (uz * vx - ux * vz) > 0 else (a, c, b)


def _tri_cor(m, pts, cols, e=0.0):
    a, b, c = pts

    if (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]) <= 0:
        pts = (a, c, b); cols = (cols[0], cols[2], cols[1])
    m.tri3(pts[0], pts[1], pts[2], cols, e)


def desloc(s, y, k, A=0.62):
    """relevo da rocha (só para fora): contrafortes largos + blocos irregulares separados por fendas"""
    w = 2.6
    u = s / w + _h(y, k, 71) * 3 + (vn(s * 0.6, y * 3.3, 79) - 0.5) * 0.35; c = math.floor(u); f = u - c
    quina = suave(min(1.0, min(f, 1 - f) * w / 0.45))
    bloco = _h(c, y, k + 72)
    pilar = suave((vn(s * 0.21, k * 9.0, 80) - 0.45) * 3.2)        # contraforte que atravessa as camadas
    prof = (0.55 * pilar + 0.45 * bloco) * (0.25 + 0.75 * quina)
    return A * 1.35 * prof, prof


ROCHA = (0xc7ac86, 0xb9a07e, 0xd0b894, 0xad9279, 0xc3a98a)


def _camadas(sv, top, bot, nb, k):
    """anéis de uma coluna do paredão: (y, camada ou -1 na fenda, brilho)"""
    r = [(top, 0, 1.0)]; alt = (top - bot) / nb; ya = top
    for c in range(nb):
        yb = bot if c == nb - 1 else top - alt * (c + 1) + (vn(sv * 0.42, c * 7.1, 73) - 0.5) * min(2.1, alt * 0.85)
        h = ya - yb
        r += [(ya - 0.07, c, 1.22), (ya - h * 0.3, c, 1.02), (yb + 0.08, c, 0.78)]
        if c < nb - 1: r.append((yb, -1, 0.52))
        ya = yb
    r.append((bot, -1, 0.6))
    return r


def _folha(m, p, d, comp, larg, c0, c1, e=0.071):
    """folha em losango saindo de p na direção d"""
    l = math.sqrt(sum(v * v for v in d)) or 1; d = [v / l for v in d]
    lx, lz = -d[2], d[0]; ll = math.hypot(lx, lz)
    if ll < 0.2: lx, lz, ll = 1.0, 0.0, 1.0
    lx /= ll; lz /= ll
    q = lambda t, o: (p[0] + d[0] * comp * t + lx * larg * o, p[1] + d[1] * comp * t, p[2] + d[2] * comp * t + lz * larg * o)
    a, b, c, dd = q(0, 0), q(0.45, 0.5), q(1, 0), q(0.45, -0.5)
    meio = mixc(c0, c1, 0.5)
    m.tri3(a, b, c, (c0, meio, c1), e); m.tri3(a, c, dd, (c0, c1, meio), e)


def _franja(m, P, N, i, j, top, k):
    """capim em tufos pontudos caindo pela borda, com um ou outro cipó"""
    for t, camada in ((0.1, 0), (0.6, 0), (0.35, 1), (0.85, 1)):
        x = P[i][0] + (P[j][0] - P[i][0]) * t; z = P[i][1] + (P[j][1] - P[i][1]) * t
        nx, nz = N[i]; h = _h(i, camada + int(t * 10), k + 74)
        fora = 0.3 if camada == 0 else 0.4
        g = cor_grama(x, z, k)
        _folha(m, (x + nx * (fora - 0.12), top - 0.02 - 0.06 * camada, z + nz * (fora - 0.12)),
               (nx * 0.28, -1.0, nz * 0.28), 0.34 + 0.55 * h * h, 0.34, mulc(g, 0.72 + 0.2 * camada), mulc(g, 1.08), 0.071)
    if _h(i, k, 75) < 0.045:
        x, z = P[i][0] + N[i][0] * 0.68, P[i][1] + N[i][1] * 0.68
        comp = 1.2 + 3.2 * _h(i, k, 76); n = int(comp / 0.22)
        for q in range(n):
            y = top - 0.25 - q * 0.22; bal = math.sin(q * 0.7 + i) * 0.09
            px, pz = x - N[i][1] * bal, z + N[i][0] * bal
            lado = 1 if q % 2 else -1
            _folha(m, (px, y, pz), (-N[i][1] * lado + N[i][0] * 0.4, -0.5, N[i][0] * lado + N[i][1] * 0.4), 0.27, 0.19, 0x3f7f3a, 0x97c64a)


def _arbusto(m, x, y, z, r, k):
    """moita redonda feita de folhas, escura embaixo e clara em cima"""
    m.bola(x, y + r * 0.45, z, r * 0.68, 0x3c7240, 0.071, 9, 6, 0.8)
    for i in range(110):
        v = 1 - (i + 0.5) / 110 * 1.15
        a = i * 2.39996 + k; rr = math.sqrt(max(0.0, 1 - v * v))
        n = (math.cos(a) * rr, v, math.sin(a) * rr)
        p = (x + n[0] * r * 0.72, y + r * 0.45 + n[1] * r * 0.62, z + n[2] * r * 0.72)
        claro = mixc(0x4f8c3c, 0xb4da58, max(0.0, min(1.0, v * 0.8 + 0.35 + (_h(i, k, 77) - 0.5) * 0.3)))
        _folha(m, p, (n[0], n[1] * 0.6 + 0.25, n[2]), r * 0.42, r * 0.3, mulc(claro, 0.82), claro)
    if _h(k, 78) < 0.45:
        for i in range(9):
            a = i * 2.39996; v = 0.35 + 0.6 * _h(i, k, 79); rr = math.sqrt(1 - v * v)
            _florzinha(m, x + math.cos(a) * rr * r, y + r * 0.45 + v * r * 0.85, z + math.sin(a) * rr * r, k + i)


def _rochedo(m, x, y, z, r, k):
    """floreira de cantaria com um arbusto aparado"""
    m.torno(x, y, z, [(r * 0.8, 0), (r, r * 0.12), (r * 0.82, r * 0.3), (r * 1.05, r * 0.75), (r * 1.15, r * 0.9), (r * 0.9, r * 0.9), (0, r * 0.78)], 0xd6c8ae, PEDRA, 8)
    _arbusto(m, x, y + r * 0.6, z, r * 0.8, k)


def _blocos(m, P, N, S, n, fechada, info, k, perto_escada):
    """paredão de rocha: blocos largos e chanfrados, de alturas e saliências diferentes"""
    i, b = 0, 0
    ncol = n if fechada else n - 1
    while i < ncol:
        if i not in info: i += 1; continue
        top, bot, silh = info[i]
        larg = 1.2 + 2.8 * _h(b, k, 91) ** 1.6
        f = i
        while f + 1 < ncol and f + 1 in info and info[f + 1][0] == top and S[f + 1] - S[i] < larg: f += 1
        fim = (f + 1) % n
        bot = max(info[c][1] for c in range(i, f + 1))
        if top - bot > 0.8:
            cols = [i, (i + 1) % n if f > i else i, f, fim]
            meio = i + (f + 1 - i) // 2
            cols = [i, meio % n, fim]
            perto = any(perto_escada(P[c]) for c in cols)
            alt = top - bot
            partes = 1 if alt < 3 else 2 if alt < 6.5 else 3
            cortes = [bot] + [bot + alt * (q + 1) / partes + (_h(b, q, 92) - 0.5) * alt * 0.22 for q in range(partes - 1)] + [top - 0.3 - 0.9 * _h(b, k, 93) ** 2]
            for q in range(partes):
                y0, y1 = cortes[q] - 0.15, cortes[q + 1]
                if y1 - y0 < 0.5: continue
                prof = (0.18 + 0.5 * _h(b, q, 94 + k)) * (1.0 - 0.22 * q)
                if perto: prof = min(prof, 0.2)
                cor = ROCHA[int(_h(b, q, 95) * len(ROCHA)) % len(ROCHA)]
                def pt(c, d, y, lado=0.0):
                    tx, tz = -N[c][1], N[c][0]
                    sinal = 1 if (P[(c + 1) % n][0] - P[c][0]) * tx + (P[(c + 1) % n][1] - P[c][1]) * tz > 0 else -1
                    return (P[c][0] + N[c][0] * d + tx * sinal * lado, y, P[c][1] + N[c][1] * d + tz * sinal * lado)
                c0, c1, c2 = cols
                ch = min(0.3, (S[f] - S[i] + 0.5) * 0.18)
                inc = (_h(b, q, 96) - 0.5) * 0.5                  # topo levemente inclinado
                xs = [(c0, 0.0, 0.0, -inc), (c0, prof * 0.8, ch, -inc), (c1, prof, 0.0, 0.08), (c2, prof * 0.8, -ch, inc), (c2, 0.0, 0.0, inc)]
                baixo = [pt(c, d, y0, l) for c, d, l, _ in xs]
                ombro = [pt(c, d, y1 - 0.22 + h, l) for c, d, l, h in xs]
                cima = [pt(c, d * 0.55, y1 + h, l) for c, d, l, h in xs]
                escuro = mixc(mulc(cor, 0.74), 0x7a6670, 0.3)
                for u in range(4):
                    luz = (0.86, 1.05, 0.95, 0.76)[u]
                    a0, a1 = mulc(escuro, luz), mulc(cor, luz * 1.06)
                    m.tri3(baixo[u], baixo[u + 1], ombro[u + 1], (a0, a0, a1), CORTICA)
                    m.tri3(baixo[u], ombro[u + 1], ombro[u], (a0, a1, a1), CORTICA)
                    quina = mulc(cor, 1.22)
                    m.quad(ombro[u], ombro[u + 1], cima[u + 1], cima[u], quina, CORTICA)
                grama = _h(b, q, 97) < 0.35 and q < partes - 1
                tampa = cor_grama(P[c1][0], P[c1][1], k) if grama else mulc(cor, 1.12)
                fundo_ = pt(c1, 0.0, y1 + 0.02)
                for u in range(4):
                    _tri_cor(m, (cima[u], cima[u + 1], fundo_), (tampa,) * 3, GRAMA if grama else CORTICA)
                if grama and _h(b, q, 99) < 0.5 and not perto:
                    x, y_, z = pt(c1, prof * 0.45, y1)
                    _arbusto(m, x, y_ - 0.12, z, 0.34, b * 3 + q)
                if grama:
                    for u in (1, 2, 3):
                        for t in (0.0, 0.5):
                            p0 = tuple(cima[u - 1][w] * t + cima[u][w] * (1 - t) for w in range(3))
                            _folha(m, p0, (N[c1][0] * 0.4, -1.0, N[c1][1] * 0.4), 0.2 + 0.35 * _h(b, u, 98), 0.24, mulc(tampa, 0.75), tampa)
        i = f + 1; b += 1


def _alvenaria_pedra(mundo, P, N, S, info, fechada, abertura=None, aberturas=None):
    """revestimento de cantaria em fiadas irregulares, sem nichos que leiam como janelas"""
    n = len(P); ncol = n if fechada else n - 1
    runs = []
    for i in range(ncol):
        if i not in info: continue
        top, bot, _ = info[i]
        run = runs[-1] if runs and runs[-1][-1] == i - 1 else None
        if run is None: runs.append([i])
        else: run.append(i)
    # Paleta única em todos os níveis: variação somente entre blocos, sem trocar de cor por plataforma.
    paleta = (0x6d7378, 0x697075, 0x71777c, 0x666d72, 0x747a7e, 0x6b7277)
    PS = np.vstack((P, P[0])) if fechada else P
    NS = np.vstack((N, N[0])) if fechada else N

    def ponto(s, d, y):
        x = float(np.interp(s, S, PS[:, 0])); z = float(np.interp(s, S, PS[:, 1]))
        nx = float(np.interp(s, S, NS[:, 0])); nz = float(np.interp(s, S, NS[:, 1]))
        ll = math.hypot(nx, nz) or 1.0
        return (x + nx / ll * d, y, z + nz / ll * d)

    for ri, idx in enumerate(runs):
        s0, s1 = float(S[idx[0]]), float(S[idx[-1] + 1])
        top = max(info[i][0] for i in idx)
        bot = max(info[i][1] for i in idx)
        if s1 - s0 < 0.55 or top - bot < 1.0: continue
        y = bot + 0.08; row = 0
        while y + 0.42 < top - 0.06:
            hh = 0.78 + 0.2 * _h(ri, row, 301)
            y1 = min(top - 0.06, y + hh)
            shift = 0.85 if row % 2 else 0.0
            s = s0 - shift
            bi = 0
            while s < s1:
                width = 1.45 + 1.1 * _h(ri, row, bi + 302)
                a, b = max(s, s0), min(s + width, s1)
                ya, yb = y + 0.035, y1 - 0.035
                cruza_abertura = (abertura is not None and b > abertura[0] - abertura[1]
                                  and a < abertura[0] + abertura[1]
                                  and yb > abertura[2] and ya < abertura[3])
                cruza_janela = False
                for q in (aberturas or ()):
                    centros = (q['s'] - S[-1], q['s'], q['s'] + S[-1]) if fechada else (q['s'],)
                    if yb > q['y0'] and ya < q['y1'] and any(b > cc - q['meia'] and a < cc + q['meia'] for cc in centros):
                        cruza_janela = True; break
                if b - a > 0.34 and yb - ya > 0.28 and not cruza_abertura and not cruza_janela:
                    inset = 0.035
                    # pedra ligeiramente chanfrada, avançando pouco sobre a junta escura
                    base_a, base_b = ponto(a, 0.008, ya), ponto(b, 0.008, ya)
                    base_c, base_d = ponto(b, 0.008, yb), ponto(a, 0.008, yb)
                    fa, fb = ponto(a + inset, 0.014, ya + inset), ponto(b - inset, 0.014, ya + inset)   # v165: relevo da cantaria achatado (sem frisos claros)
                    fc, fd = ponto(b - inset, 0.014, yb - inset), ponto(a + inset, 0.014, yb - inset)
                    col = paleta[int(_h(ri, row, bi + 303) * len(paleta)) % len(paleta)]
                    mcol = mulc(col, 0.88 + 0.18 * _h(ri, row, bi + 304))
                    # A face extrudada deve apontar para fora: com a cadeia orientada
                    # pelo normal direito, a ordem ao longo de s e depois de y aponta para dentro.
                    mundo.quad(fa, fd, fc, fb, mcol, CORTICA)
                    mundo.quad(base_a, fa, fb, base_b, mulc(col, 0.72), CORTICA)
                    mundo.quad(base_b, base_c, fc, fb, mulc(col, 0.82), CORTICA)
                    mundo.quad(base_c, base_d, fd, fc, mulc(col, 1.08), CORTICA)
                    mundo.quad(base_d, base_a, fa, fd, mulc(col, 0.78), CORTICA)
                s += width; bi += 1
            y = y1; row += 1


def _localizar_janelas_bib(P, S, d, fechada, janelas):
    """projeta cada vão da biblioteca na estação exata da parede de nível 2"""
    if not janelas: return []
    import fachada_biblioteca as FB
    n = len(P); ncol = n if fechada else n - 1
    perimetro = float(S[-1]); res = []
    for q in janelas:
        # Recortar as duas fileiras; sem isto, o paredão externo bloqueia os vãos baixos.
        th = q['th']; r = BIB.R(th) + BIB.ESP
        alvo = np.array((BIB.CX + r * math.cos(th), BIB.CZ + r * math.sin(th)))
        melhor = None
        for i in range(ncol):
            j = (i + 1) % n; v = P[j] - P[i]
            t = min(1.0, max(0.0, float(np.dot(alvo - P[i], v) / (np.dot(v, v) or 1.0))))
            p = P[i] + t * v; erro = float(np.linalg.norm(alvo - p))
            if melhor is None or erro < melhor[0]: melhor = (erro, float(S[i] + t * d[i]))
        if melhor is None: continue
        meia = q['r'] if q['kind'] == 'circular' else q['w']
        y0 = q['cy'] - q['r'] if q['kind'] == 'circular' else q['sill']
        y1 = q['cy'] + q['r'] if q['kind'] == 'circular' else q['sill'] + q['h_reta'] + math.sqrt(3.0) * q['w']
        res.append({'s': melhor[1], 'spec': q, 'meia': meia + 0.32, 'y0': y0 - 0.08, 'y1': y1 + 0.08})
    return res


def paredes(I, mundo, bri, saida, janelas=None):
    """muralhas de pedra em todos os contornos + beiral; devolve o anel da base da silhueta"""
    import cidade
    import fachada_biblioteca as FB
    sil = None
    deg = [(d[0], d[1]) for l in escadas() for d in l]
    def perto_escada(p): return any(math.hypot(p[0] - a, p[1] - b) < 3.0 for a, b in deg)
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
            perimetro = float(S[-1])
            ncol = n if fechada else n - 1
            aberturas_janela = _localizar_janelas_bib(P, S, d, fechada, janelas) if k == 2 and fechada else []

            def dist_station(a, b):
                v = abs(a - b)
                return min(v, perimetro - v) if fechada else v

            ring0 = {}; info = {}; abertura = None; omitidos = set()
            if k == 2 and fechada:
                # Ancorar a boca na mesma borda analítica usada pela queda. Se o
                # contorno real não coincidir, interromper a geração em vez de
                # deixar água e vão desalinhados.
                th, rb, cb, sb = _queda()
                alvo = np.array((44.0 + cb * rb, 17.0 + sb * rb))
                melhor = None
                for ii in range(n):
                    jj = (ii + 1) % n
                    v = P[jj] - P[ii]; vv = float(np.dot(v, v))
                    u = min(1.0, max(0.0, float(np.dot(alvo - P[ii], v) / (vv or 1.0))))
                    q = P[ii] + u * v; erro = float(np.linalg.norm(alvo - q))
                    if melhor is None or erro < melhor[0]: melhor = (erro, ii, u)
                if melhor is not None and melhor[0] <= 0.75:
                    sc = float(S[melhor[1]] + melhor[2] * d[melhor[1]])
                    if not (CASC_BOCA_MEIA < sc < S[-1] - CASC_BOCA_MEIA):
                        raise RuntimeError('Abertura da cachoeira cruza o início da cadeia da parede')
                    abertura = None      # v152: a cachoeira da biblioteca saiu; a parede fica inteira (sem buraco)
                else:
                    raise RuntimeError('A borda do platô não coincide com a saída prevista da cachoeira')
            for i in range(ncol):

                j = (i + 1) % n
                M = (P[i] + P[j]) / 2; nm = N[i] + N[j]; nm = nm / (math.hypot(*nm) or 1)
                Lin = nivel(*(M - nm * 0.35)); Lout = nivel(*(M + nm * 0.35))
                if k == 0:
                    if Lin < 0 or Lout >= 0: continue
                    top = HN[Lin]; silh = True
                    boca = abs(M[0] - CRAT[0]) < 3.6 and M[1] > 55
                    if boca: top = -1.9
                else:
                    if Lin != k or Lout < 0: continue
                    top = HN[k]; silh = False
                bots = []
                for v in (i, j):
                    if silh: bots.append(SKIRT)
                    else:
                        q = P[v] + N[v] * 0.35; cy = chao_y(*q); bots.append(SKIRT if cy is None else cy)
                omitir = False
                if silh and boca: pass
                else: info[i] = (top, max(bots), silh)
                # Fundo claro de argamassa sob a cantaria; na boca, deixa um vão
                # real entre ombreira e lintel em vez de pintar água sobre a parede.
                # Argamassa contínua e clara: a cantaria é relevo sobre esta face,
                # então o fundo não deve ler como faixa escura quando pedra não cobre.
                junta = 0x62696e if k in (1, 2, 3) else cidade.CORPO[k % 3]
                if k == 2 and abertura is not None:
                    sa, sb = float(S[i]), float(S[i + 1])
                    cortes = sorted(set([sa, sb] + [x for x in (abertura[0] - abertura[1], abertura[0] + abertura[1]) if sa < x < sb]))
                    def p_s(ss):
                        t = (ss - sa) / (sb - sa or 1.0)
                        return P[i] * (1.0 - t) + P[j] * t
                    def bot_s(ss):
                        t = (ss - sa) / (sb - sa or 1.0)
                        return bots[0] * (1.0 - t) + bots[1] * t
                    for aa, bb in zip(cortes, cortes[1:]):
                        pa, pb = p_s(aa), p_s(bb)
                        dentro = abertura[0] - abertura[1] <= (aa + bb) * 0.5 <= abertura[0] + abertura[1]
                        ba, bbott = bot_s(aa), bot_s(bb)
                        if dentro:
                            spans = ((ba, min(top, abertura[2]), bbott, min(top, abertura[2])),
                                     (max(ba, abertura[3]), top, max(bbott, abertura[3]), top))
                        else:
                            spans = ((ba, top, bbott, top),)
                        for ya, yta, yb, ytb in spans:
                            if min(yta - ya, ytb - yb) < 0.05: continue
                            a3 = (pa[0], ya, pa[1]); b3 = (pb[0], yb, pb[1])
                            c3 = (pb[0], ytb, pb[1]); d3 = (pa[0], yta, pa[1])
                            ca = cb = mulc(junta, 1.0)
                            if not omitir:
                                mundo.tri3(a3, b3, c3, (ca, ca, cb), CORTICA)
                                mundo.tri3(a3, c3, d3, (ca, cb, cb), CORTICA)
                else:
                    sm = (S[i] + S[i + 1]) * 0.5
                    perto_janela = k == 2 and any(dist_station(sm, q['s']) < q['meia'] + 0.65 for q in aberturas_janela)
                    if perto_janela:
                        ya = min(bots); passo_y = 0.12
                        while ya < top - 1e-6:
                            yb = min(top, ya + passo_y); ym = (ya + yb) * 0.5
                            # só conta como vão onde a janela tem largura: antes, a coluna do eixo sumia do chão ao beiral (fresta)
                            aberto = any(FB.largura_abertura(q['spec'], ym) > 0 and dist_station(sm, q['s']) < FB.largura_abertura(q['spec'], ym) + 0.035 for q in aberturas_janela)
                            if not aberto and not omitir:
                                a0, b0 = max(ya, bots[0]), max(ya, bots[1])
                                a1, b1 = min(yb, top), min(yb, top)
                                if a1 > a0 + 1e-5 and b1 > b0 + 1e-5:
                                    a3 = (P[i][0], a0, P[i][1]); b3 = (P[j][0], b0, P[j][1])
                                    c3 = (P[j][0], b1, P[j][1]); d3 = (P[i][0], a1, P[i][1])
                                    col = mulc(junta, 1.0)
                                    mundo.tri3(a3, b3, c3, (col, col, col), CORTICA)
                                    mundo.tri3(a3, c3, d3, (col, col, col), CORTICA)
                            ya = yb
                    else:
                        verts = [[((P[v][0], y, P[v][1]), mulc(junta, sh)) for y, sh in (((top, 1.0), (bot, 1.0)) if k in (1, 2, 3) else ((top, 1.05), (bot, 0.82)))] for v, bot in zip((i, j), bots)]
                        nr = len(verts[0]) - 1
                        for r in range(nr):
                            a, b = verts[0][r], verts[1][r]; c, dq = verts[1][r + 1], verts[0][r + 1]
                            if omitir: continue
                            mundo.tri3(a[0], b[0], c[0], (a[1], b[1], c[1]), CORTICA)
                            mundo.tri3(a[0], c[0], dq[0], (a[1], c[1], dq[1]), CORTICA)

                if silh:
                    saida.setdefault('ring0', {})[i] = verts[0][nr][0]
                    saida['ring0'][j] = verts[1][nr][0]
                    saida.setdefault('ring0c', {})[i] = verts[0][nr][1]; saida['ring0c'][j] = verts[1][nr][1]
                # beiral de cantaria + faixa clara no piso junto à borda
                if silh and boca: continue
                def pb(v, d, y): return (P[v][0] + N[v][0] * d, y, P[v][1] + N[v][1] * d)
                par = int(S[i] / 1.0) % 2
                pedra_ = 0x969b9a if par else 0x999e9d
                # Remover os filetes turquesa e dourado da plataforma da casa.
                faixa_acento = 0x838989 if k in (1, 2, 3) else pedra_
                filete = pedra_
                # v166: base de grama sob o piso junto ao beiral. A malha do piso tem borda serrilhada e deixava
                # vãos escuros ao lado da faixa de pedra; esta tira fica 3 cm abaixo do piso e só aparece nos vãos.
                _in = [pb(v, d, top - 0.03) for d in (-2.2, -0.9) for v in (i, j)]
                _ch = [chao_y(q[0], q[2]) for q in _in]
                if all(c_ is not None and abs(float(c_) - top) < 0.12 for c_ in _ch):
                    mundo.quad(_in[0], _in[1], _in[3], _in[2], cor_grama(M[0], M[1], k), GRAMA)
                for (d0, y0), (d1, y1), c, br in (((-0.95, 0.016), (-0.75, 0.016), faixa_acento, PEDRA), ((-0.75, 0.016), (-0.1, 0.016), pedra_, PEDRA),
                                                  ((-0.1, 0.016), (0.0, 0.03), filete, PEDRA), ((0.0, 0.03), (0.38, -0.02), pedra_, PEDRA),
                                                  ((0.38, -0.02), (0.36, -0.28), mulc(pedra_, 0.82), PEDRA), ((0.36, -0.28), (0.0, -0.36), mulc(pedra_, 0.6), PEDRA)):
                    mundo.quad(pb(i, d0, top + y0), pb(j, d0, top + y0), pb(j, d1, top + y1), pb(i, d1, top + y1), c, br)
            # Fechar cada ponta de um trecho de parede realmente desenhado,
            # não apenas as pontas da polilinha. Os contornos do terreno são
            # ciclos fechados; ainda assim, a seleção por nível pode interromper
            # uma parede no meio do ciclo (p.ex. junto a uma junção/escada).
            # A tampa é uma face transversal: ela fecha a espessura no fim do
            # pano, mas não substitui um painel que atravesse uma distância entre
            # dois extremos desencontrados.
            if k in (1, 2, 3):
                def fechar_ponta(idx, v):
                    cap_top, _, silh_cap = info[idx]
                    if silh_cap: return
                    q = P[v] + N[v] * 0.35
                    cy = chao_y(float(q[0]), float(q[1]))
                    cap_bot = SKIRT if cy is None else cy
                    if cap_top - cap_bot < 0.05: return
                    px, pz = float(P[v][0]), float(P[v][1])
                    nx, nz = float(N[v][0]), float(N[v][1])
                    def cap_pt(off, yy): return (px + nx * off, yy, pz + nz * off)
                    mundo.quad(cap_pt(-0.38, cap_bot), cap_pt(0.38, cap_bot),
                               cap_pt(0.38, cap_top), cap_pt(-0.38, cap_top),
                               0x62696e, CORTICA)   # v165: tampa da cor da parede (era bege)
                    # v166: remendo de grama sob o piso na ponta da parede (vão escuro entre a faixa de pedra e a muralha)
                    cxp, czp = px - nx * 0.9, pz - nz * 0.9
                    chp = chao_y(cxp, czp)
                    if chp is not None and abs(float(chp) - cap_top) < 0.12:
                        yy = cap_top - 0.035; hw = 1.4
                        mundo.quad((cxp - hw, yy, czp + hw), (cxp + hw, yy, czp + hw), (cxp + hw, yy, czp - hw),
                                   (cxp - hw, yy, czp - hw), cor_grama(cxp, czp, k), GRAMA)
                for idx in tuple(info):
                    prev = idx - 1 if idx > 0 else (ncol - 1 if fechada else None)
                    nxt = idx + 1 if idx + 1 < ncol else (0 if fechada else None)
                    if prev not in info and prev not in omitidos: fechar_ponta(idx, idx)
                    v_end = (idx + 1) % n
                    if nxt not in info and nxt not in omitidos: fechar_ponta(idx, v_end)
            # Os panos vizinhos já partilham as mesmas arestas de contorno; não
            # adicionar tiras verticais sobrepostas, que podem z-fightar na curva.
            if abertura is not None:
                # Laje de pedra contínua sobre o vão, acompanhando a curva do muro.
                PS = np.vstack((P, P[0])); NS = np.vstack((N, N[0]))
                def boca_ponto(ss, dd, yy):
                    xx = float(np.interp(ss, S, PS[:, 0])); zz = float(np.interp(ss, S, PS[:, 1]))
                    nnx = float(np.interp(ss, S, NS[:, 0])); nnz = float(np.interp(ss, S, NS[:, 1]))
                    ll = math.hypot(nnx, nnz) or 1.0
                    return (xx + nnx / ll * dd, yy, zz + nnz / ll * dd)
                a0, a1 = abertura[0] - abertura[1], abertura[0] + abertura[1]
                laje_baixo, laje_cima = abertura[3], abertura[3] + 0.42
                ss = a0
                while ss < a1 - 1e-5:
                    tt = min(a1, ss + 0.65)
                    mundo.quad(boca_ponto(ss, -0.65, laje_cima), boca_ponto(tt, -0.65, laje_cima),
                               boca_ponto(tt, 0.95, laje_cima), boca_ponto(ss, 0.95, laje_cima), 0x838989, PEDRA)
                    mundo.quad(boca_ponto(ss, -0.65, laje_baixo), boca_ponto(ss, 0.95, laje_baixo),
                               boca_ponto(tt, 0.95, laje_baixo), boca_ponto(tt, -0.65, laje_baixo), 0x626b70, CORTICA)
                    mundo.quad(boca_ponto(ss, 0.95, laje_baixo), boca_ponto(ss, 0.95, laje_cima),
                               boca_ponto(tt, 0.95, laje_cima), boca_ponto(tt, 0.95, laje_baixo), 0x737a7e, CORTICA)
                    ss = tt
                for ss in (a0, a1):
                    mundo.quad(boca_ponto(ss, -0.65, abertura[2]), boca_ponto(ss, 0.55, abertura[2]),
                               boca_ponto(ss, 0.55, abertura[3]), boca_ponto(ss, -0.65, abertura[3]), 0x626b70, CORTICA)
            elif k == 2 and fechada:
                pass    # parede da biblioteca: sem blocos soltos sorteados; o relevo simétrico vem de fachada_biblioteca
            elif k in (1, 2, 3):
                _alvenaria_pedra(mundo, P, N, S, info, fechada, aberturas=aberturas_janela)
            else:
                cidade.muralha(mundo, P, N, n, info, perto_escada)
            if k == 0 and fechada: saida['sil'] = (P, N, S, n)

    # Painéis curtos de ligação entre contornos vizinhos. As âncoras são
    # coordenadas do modelo medido; cada uma é projetada na polilinha REAL que
    # este gerador desenha, e as cotas verticais vêm da mesma regra de paredes.
    # São três junções de borda (não passagens): dois encontros 1↔2 e um 2↔3.
    def ancorar_parede(nivel_muro, alvo):
        melhor = None
        for cadeia, fech in cadeias(I.segs[nivel_muro]):
            if len(cadeia) < 5: continue
            pp = reamostrar(cadeia, 0.5, fech)
            nn = normais(pp, fech)
            nc = len(pp) if fech else len(pp) - 1
            for ii in range(nc):
                jj = (ii + 1) % len(pp)
                a, b = pp[ii], pp[jj]
                v = b - a
                t = min(1.0, max(0.0, float(np.dot(np.asarray(alvo) - a, v) / (np.dot(v, v) or 1.0))))
                q = a + t * v
                erro = float(np.linalg.norm(np.asarray(alvo) - q))
                # Só aceitar segmentos que paredes() efetivamente desenha.
                meio = (a + b) * 0.5
                nm = nn[ii] + nn[jj]
                nm /= math.hypot(*nm) or 1.0
                if nivel(*(meio - nm * 0.35)) != nivel_muro or nivel(*(meio + nm * 0.35)) < 0:
                    continue
                if melhor is None or erro < melhor[0]:
                    # A cota inferior reproduz bots[] do segmento de parede.
                    def bot(vv):
                        ch = chao_y(*(pp[vv] + nn[vv] * 0.35))
                        return SKIRT if ch is None else float(ch)
                    base = bot(ii) * (1.0 - t) + bot(jj) * t
                    nor = nn[ii] * (1.0 - t) + nn[jj] * t
                    nor /= math.hypot(*nor) or 1.0
                    melhor = (erro, q.copy(), float(base), float(HN[nivel_muro]), nor.copy())
        if melhor is None or melhor[0] > 0.06:
            raise RuntimeError(f'Âncora sem parede nível {nivel_muro}: {alvo}; erro={None if melhor is None else melhor[0]:.3f}m')
        return melhor

    def distancia_segmentos(a, b, c, d):
        # Distância 2D entre segmentos, incluindo cruzamentos.
        def ponto_segmento(p, x, y):
            v = y - x
            t = min(1.0, max(0.0, float(np.dot(p - x, v) / (np.dot(v, v) or 1.0))))
            return float(np.linalg.norm(p - (x + t * v)))
        # Caso os segmentos se cruzem (orientações com sinais opostos).
        def orient(x, y, z):
            u, v = y - x, z - x
            return float(u[0] * v[1] - u[1] * v[0])
        def em_segmento(x, p, y):
            return (min(x[0], y[0]) - 1e-10 <= p[0] <= max(x[0], y[0]) + 1e-10 and
                    min(x[1], y[1]) - 1e-10 <= p[1] <= max(x[1], y[1]) + 1e-10)
        o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
        if o1 * o2 < 0 and o3 * o4 < 0: return 0.0
        if (abs(o1) < 1e-10 and em_segmento(a, c, b) or
            abs(o2) < 1e-10 and em_segmento(a, d, b) or
            abs(o3) < 1e-10 and em_segmento(c, a, d) or
            abs(o4) < 1e-10 and em_segmento(c, b, d)):
            return 0.0
        return min(ponto_segmento(a, c, d), ponto_segmento(b, c, d),
                   ponto_segmento(c, a, b), ponto_segmento(d, a, b))

    def distancia_cachoeira(a, b):
        # Amostra a calha de pedra e a cortina d'água; inclui sua largura real.
        th, rb, cb, sb = _queda()
        melhor = float('inf')
        def testa(t, meia, d):
            nonlocal melhor
            pontas = []
            for lat in (-meia, meia):
                t2 = th + math.atan2(lat, rb)
                rr = _borda_c(t2)
                pontas.append(np.array((44.0 + (rr + d) * math.cos(t2),
                                        17.0 + (rr + d) * math.sin(t2))))
            melhor = min(melhor, distancia_segmentos(a, b, pontas[0], pontas[1]))
        for t in np.linspace(0.0, 1.0, 81):
            meia = 0.68 + 1.67 * t + 4.55 * suave((t - 0.72) / 0.28) + 0.55
            testa(t, meia, -17.5 + 18.3 * t)
            # Cortina principal (a mais larga); o véu frontal fica dentro dela.
            larg = 6.9 * (1.0 + 0.3 * t ** 3)
            testa(t, larg, -0.25 + 3.5 * t)
        return melhor

    # P1–P3: duas pontas de nível 1 para o contorno 2, e a junção 2–3.
    # As coordenadas do segundo encontro 1–2 vêm da ponta medida e da sua
    # projeção sobre o contorno 2; a primeira e a última repetem as âncoras
    # observadas no levantamento anterior.
    ligacoes = (
        (1, (30.6879096, 0.63998054), 2, (30.889, 0.956), '1-2 leste'),
        (1, (22.32437267, 12.91142522), 2, (23.01277037, 13.07545337), '1-2 norte'),
    )
    reta, curva = escadas()
    trilhas_protegidas = (_caminho_terraco(), *_polilinhas(curva))
    for nivel_a, alvo_a, nivel_b, alvo_b, nome in ligacoes:
        aa = ancorar_parede(nivel_a, alvo_a)
        bb = ancorar_parede(nivel_b, alvo_b)
        if aa[0] > 0.06 or bb[0] > 0.06:
            raise RuntimeError(f'Âncora fora da muralha em {nome}')
        a, b = aa[1], bb[1]
        vao = float(np.linalg.norm(b - a))
        if not 0.20 <= vao <= 1.0:
            raise RuntimeError(f'Vão inesperado em {nome}: {vao:.3f}m')
        # O painel é um prisma estreito, com cotas inferior/superior próprias
        # em cada ponta. Sobrepõe 4 cm às tampas para não deixar junta visível.
        u = (b - a) / vao
        nvec = np.array((-u[1], u[0]))
        ext = 0.04
        half = 0.02
        pa, pb_ = a - u * ext, b + u * ext
        def canto(p, side, y):
            return (float(p[0] + side * nvec[0] * half), float(y),
                    float(p[1] + side * nvec[1] * half))
        ba, bbott = aa[2], bb[2]
        ta, tb = aa[3], bb[3]
        am, ap = canto(pa, -1, ba), canto(pa, 1, ba)
        bm, bp = canto(pb_, -1, bbott), canto(pb_, 1, bbott)
        at_m, at_p = canto(pa, -1, ta), canto(pa, 1, ta)
        bt_m, bt_p = canto(pb_, -1, tb), canto(pb_, 1, tb)
        pedra_painel = 0x62696e   # v168: exatamente a cor da argamassa da muralha (sem faixa clara)
        # v167: a ligação volta como parede lisa (sem relevo), fechando o vão entre as muralhas.
        # Faces desenhadas nos dois sentidos para não haver lado transparente.
        for q_ in ((am, at_m, bt_m, bm), (ap, bp, bt_p, at_p)):
            mundo.quad(*q_, pedra_painel, CORTICA)
            mundo.quad(*q_[::-1], pedra_painel, CORTICA)

        # Cobertura geométrica: o painel acompanha o piso local, sem flutuar nem
        # ficar enterrado acima dele; e deve ficar fora das escadas e da calha.
        for t in np.linspace(0.0, 1.0, 17):
            centro = a * (1.0 - t) + b * t
            baixo = ba * (1.0 - t) + bbott * t
            cima = ta * (1.0 - t) + tb * t
            for lado in (-half, 0.0, half):
                p = centro + nvec * lado
                ch = chao_y(float(p[0]), float(p[1]))
                if ch is not None and not (baixo - 0.06 <= ch <= cima + 0.06):
                    raise RuntimeError(f'Painel {nome} não cobre o piso em t={t:.2f}, lado={lado:+.3f}: '
                                       f'chão={ch}, painel={baixo:.2f}..{cima:.2f}')
        # Limite conservador: distância dos degraus menos o raio circunscrito
        # de cada pisada; e afastamento da faixa completa da cachoeira.
        folga_escada = float('inf')
        for deg in reta + curva:
            c = np.array((deg[0], deg[1])); dvec = b - a
            t = min(1.0, max(0.0, float(np.dot(c - a, dvec) / (np.dot(dvec, dvec) or 1.0))))
            dcenter = float(np.linalg.norm(c - (a + t * dvec)))
            folga_escada = min(folga_escada, dcenter - math.hypot(deg[4] / 2, deg[5] / 2))
        folga_agua = distancia_cachoeira(a, b)
        folga_trilha = min(
            distancia_segmentos(a, b, np.asarray(c), np.asarray(d))
            for trilha in trilhas_protegidas for c, d in zip(trilha, trilha[1:]))
        if folga_escada < 2.0 or folga_agua < 1.0 or folga_trilha < 2.0:
            raise RuntimeError(f'Painel {nome} invade escada/água/caminho: '
                               f'escada={folga_escada:.2f}m, água={folga_agua:.2f}m, caminho={folga_trilha:.2f}m')


# ================================================================ resto da ilha
def _borda2(th):
    """ponto da borda do platô (nível 2) no ângulo th"""
    lo, hi = 0.0, 40.0
    for _ in range(30):
        m = (lo + hi) / 2
        if campos(np.float64(44 + m * math.cos(th)), np.float64(17 + m * math.sin(th)))[2] > 0: lo = m
        else: hi = m
    return lo


@functools.lru_cache(None)
def _lances_curva():
    """escada do platô: 9 lances retos de 10 degraus (0,3 x 0,2) com patamares, no mesmo traçado de antes.
    Devolve (cx, cz, dx, dz, comprimento, altura, lance) por peça; lance = (pé x, pé z) nos degraus 0 de cada peça"""
    pts = []
    for t in np.linspace(math.radians(88), math.radians(-8), 241):
        r = _borda2(t) + 1.7
        pts.append((44 + r * math.cos(t), 17 + r * math.sin(t)))
    px = np.array([p[0] for p in pts]); pz = np.array([p[1] for p in pts])
    arco = np.r_[0.0, np.cumsum(np.hypot(np.diff(px), np.diff(pz)))]
    folga = (arco[-1] - 27.0) / 8
    ponto = lambda a: (float(np.interp(a, arco, px)), float(np.interp(a, arco, pz)))
    out = []
    for k in range(9):
        a0 = k * (3.0 + folga)
        p0, p1 = ponto(a0), ponto(a0 + 3.0)
        l = math.dist(p0, p1); dx, dz = (p1[0] - p0[0]) / l, (p1[1] - p0[1]) / l
        for j in range(10):
            out.append((p0[0] + dx * (j + 0.5) * 0.3, p0[1] + dz * (j + 0.5) * 0.3, dx, dz, 0.3, (k * 10 + j + 1) * 0.2,
                        (p0[0], p0[1]) if j == 0 else None))
        if k < 8:
            a = (p0[0] + dx * 3.0, p0[1] + dz * 3.0); b = ponto(a0 + 3.0 + folga)
            g = math.dist(a, b); ex, ez = (b[0] - a[0]) / g, (b[1] - a[1]) / g
            out.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ex, ez, g + 0.1, (k + 1) * 2.0, a))
    return out


def escadas():
    reta, curva = _escadas()
    return list(reta), list(curva)


def escadas_jogo():
    """escadas da ilha para o jogo: tipo, a, b, c, d, altura do pé, degraus, altura do degrau, meia largura"""
    reta, _c = escadas()
    cx, cz = reta[0][0], reta[0][1]
    lances = [(0, XR, cz + 0.15, 0.0, -1.0, 0.0, 45, 0.2, 1.5)]
    patamares = []
    pecas = _lances_curva()
    for i, (x, z, dx, dz, comp, h, p) in enumerate(pecas):
        if p is None: continue
        if comp == 0.3: lances.append((0, p[0], p[1], dx, dz, h - 0.2, 10, 0.2, 1.4))
        else: patamares.append((0, p[0], p[1], dx, dz, h, math.ceil((comp - 0.1) / 0.3), 0.0, 1.4))
    return lances, patamares


@functools.lru_cache(None)
def _escadas():
    """lista de degraus (cx, cz, dirx, dirz, comprimento, largura, altura). Direção = sentido da subida"""
    z = 0.0
    while nivel(XR, z) >= 1: z += 0.1
    # degraus na medida das animações: 20 cm de altura e 30 cm de fundo
    reta = [(XR, z - 0.2 + (44 - i + 0.5) * 0.3, 0.0, -1.0, 0.3, 3.0, (i + 1) * 0.2) for i in range(45)]
    curva = [(cx, cz, dx, dz, comp, 2.8, h) for cx, cz, dx, dz, comp, h, _p in _lances_curva()]
    # patamar do topo, entrando no platô
    x, z2 = curva[-1][0], curva[-1][1]
    d = math.hypot(44 - x, 17 - z2)
    curva.append((x + (44 - x) / d * 1.8, z2 + (17 - z2) / d * 1.8, (44 - x) / d, (17 - z2) / d, 3.0, 3.0, TOPO))
    return reta, curva


def _pedra(v):
    return mulc(0x838989, 0.88 + 0.2 * v)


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


# Caminho com lajes claras; o topo usa a textura natural do piso em escala maior.
LAJES = (0xddd3c3, 0xd5cbbc, 0xe4dbcc, 0xcfc5b7, 0xdad0c1)
MEIOFIO = (0x838989, 0x7a8185, 0x8a9092)  # pedra cinza discreta
PISO_CAMINHO = 0.064  # canal próprio: textura natural do piso, repetição mais larga que nas praças
PEDRAS = (0x838989, 0x808687, 0x878d8e, 0x7d8385, 0x8a9091)     # pedra cinza das escadas
PEDRA_CLARA, PEDRA_ESC = 0x929796, 0x747a7e
PONTE_PEDRAS = (0x626b70, 0x666e73, 0x5d666b, 0x697176, 0x60696e)
PONTE_BASE = 0x626b70
CERCA_PEDRAS = (0x626b70, 0x666e73, 0x5d666b, 0x697176, 0x60696e)
CERCA_BASE = 0x626b70
MUSGO = (0x7fa860, 0x92b868, 0x6a9456)


def _cor(*k):
    return PEDRAS[int(_h(*k) * len(PEDRAS)) % len(PEDRAS)]

def _cor_ponte(*k):
    return PONTE_PEDRAS[int(_h(*k) * len(PONTE_PEDRAS)) % len(PONTE_PEDRAS)]

def _cor_cerca(*k):
    return CERCA_PEDRAS[int(_h(*k) * len(CERCA_PEDRAS)) % len(CERCA_PEDRAS)]


def _tufo(m, x, y, z, k, t=1.0):
    """v131: cidade de pedra, sem tufos de grama"""


def _florzinha(m, x, y, z, k):
    c = (0xfff6e6, 0xffd9ee, 0xffe98a)[k % 3]
    for j in range(5):
        a = j * 2 * PI / 5
        q = lambda b, r: (x + math.cos(b) * r, y + 0.015, z + math.sin(b) * r)
        m.tri((x, y, z), q(a + 0.55, 0.075), q(a - 0.55, 0.075), c, 0.3)
    m.bola(x, y + 0.02, z, 0.028, 0xffc23c, 0.3, 6, 3)


def _pilar(m, x, y, z, alt=1.15, paleta=PEDRAS, pedra_esc=PEDRA_ESC, pedra_clara=PEDRA_CLARA):
    """pilar de blocos empilhados com capitel arredondado e musgo"""
    n = 3
    for i in range(n):
        l = 0.6 - 0.03 * (i % 2)
        m.caixa(x, y + alt * (i + 0.5) / n, z, l, alt / n - 0.035, l, paleta[int(_h(int(x * 7), int(z * 7), i) * len(paleta)) % len(paleta)], PEDRA, 0.05 * (i - 1))
    m.caixa(x, y + 0.1, z, 0.78, 0.2, 0.78, pedra_esc, PEDRA)
    m.torno(x, y + alt, z, [(0.34, 0), (0.45, 0.06), (0.45, 0.16), (0.34, 0.22), (0, 0.22)], pedra_clara, PEDRA, 12)
    m.bola(x, y + alt + 0.38, z, 0.23, paleta[1], PEDRA, 12, 7)
    for i in range(5):
        a = i * 1.26 + x
        _tufo(m, x + math.cos(a) * 0.42, y, z + math.sin(a) * 0.42, i + int(z), 1.3)


def _degraus(mundo, lista, curva=False):
    nos = []
    n = len(lista)
    for i in range(n + 1):
        a = lista[max(0, i - 1)]; b = lista[min(n - 1, i)]
        dx, dz = a[2] + b[2], a[3] + b[3]; l = math.hypot(dx, dz) or 1; dx /= l; dz /= l
        if i == 0: x, z = b[0] - b[2] * b[4] / 2, b[1] - b[3] * b[4] / 2
        else: x, z = a[0] + a[2] * a[4] / 2, a[1] + a[3] * a[4] / 2
        nos.append((x, z, -dz, dx, (0.2 if i == 0 else a[6]) + 0.55, a[5] / 2))
    for i, (cx, cz, dx, dz, l, w, h) in enumerate(lista[:-1] if curva else lista):
        ang = math.atan2(dz, dx); lx, lz = -dz, dx
        mundo.caixa(cx, (h - 0.14) / 2, cz, l - 0.04, h - 0.14, w, PEDRA_ESC, PEDRA, ang)
        # piso de cada degrau: 3 ou 4 pedras de larguras diferentes, com junta
        q = 3 + (i % 2)
        pesos = [0.7 + _h(i, j, 11) for j in range(q)]; soma = sum(pesos); v = -w / 2
        for j, pe in enumerate(pesos):
            lw = w * pe / soma; vm = v + lw / 2; v += lw
            av = 0.008 * _h(i, j, 12)               # beirada quase reta: o pé cai na medida do degrau
            x, z = cx + lx * vm - dx * av, cz + lz * vm - dz * av
            mundo.caixa(x, h - 0.07, z, l + 0.04, 0.14, lw - 0.004, _cor(i, j, 13), PEDRA, ang)
            mundo.caixa(x - dx * (l / 2 + 0.02), h - 0.035, z - dz * (l / 2 + 0.02), 0.07, 0.07, lw - 0.07, 0x929796, PEDRA, ang)
        for j in range(2):                          # grama nos cantos e em algumas juntas
            if _h(i, j, 14) < 0.55:
                vm = (w / 2 - 0.12) * (1 if j else -1)
                _tufo(mundo, cx + lx * vm + dx * l * 0.3, h, cz + lz * vm + dz * l * 0.3, i * 3 + j, 0.8)
    # muretas em fiadas de blocos, com capa de pedra
    for i, (p, q) in enumerate([] if curva else zip(nos, nos[1:])):
        for s_ in (-1, 1):
            def c(no, e): return (no[0] + no[2] * s_ * (no[5] + e), no[1] + no[3] * s_ * (no[5] + e))
            topo = [p[4], q[4], q[4], p[4]]
            y = 0.0; f = 0
            while y < min(topo) - 0.05:
                y1 = y + 0.9
                ult = y1 >= min(topo) - 0.25
                sai = 0.4 + 0.1 * _h(i, f, s_ + 9)      # cada pedra salta um pouco diferente
                junta = lambda u, v, k: (u[0] + (v[0] - u[0]) * k * 0.2, u[1] + (v[1] - u[1]) * k * 0.2)
                _bloco(mundo, [junta(c(p, 0), c(q, 0), 0.04), junta(c(q, 0), c(p, 0), 0.04),
                               junta(c(q, sai), c(p, sai), 0.04), junta(c(p, sai), c(q, sai), 0.04)], [y + 0.07] * 4,
                       topo if ult else [y1] * 4, _cor(i, f, s_ + 3))
                if ult: break
                y = y1; f += 1
            _bloco(mundo, [c(p, -0.07), c(q, -0.07), c(q, 0.52), c(p, 0.52)], topo, [t + 0.19 for t in topo], _cor(i, 77, s_ + 3))
            _bloco(mundo, [c(p, -0.02), c(q, -0.02), c(q, 0.36), c(p, 0.36)], [0] * 4, [t - 0.02 for t in topo], 0x737a7e)
            if _h(i, s_ + 3, 16) < 0.7:
                x, z = c(q, 0.62); _tufo(mundo, x, max(0.0, p[4] - 40), z, i + 90, 1.5)
            if _h(i, s_ + 3, 15) < 0.3:
                x, z = c(q, 0.25); _tufo(mundo, x, q[4] + 0.19, z, i, 0.9)
    for no in ((nos[0],) if curva else (nos[0], nos[-1])):
        for s_ in (-1, 1):
            x, z = no[0] + no[2] * s_ * (no[5] + 0.25), no[1] + no[3] * s_ * (no[5] + 0.25)
            _pilar(mundo, x, max(0.0, no[4] - 1.0), z)


def _pes():
    """pé de cada escada e a direção de quem sobe"""
    ret, cur = escadas()
    return [((d[0] - d[2] * d[4] / 2, d[1] - d[3] * d[4] / 2), (d[2], d[3])) for d in (ret[0], cur[0])]



def _bez(p0, p1, p2, p3, n):
    return [tuple((1 - t) ** 3 * p0[k] + 3 * t * (1 - t) ** 2 * p1[k] + 3 * t * t * (1 - t) * p2[k] + t ** 3 * p3[k]
                  for k in (0, 1)) for t in (i / n for i in range(n))]


def _caminho(curva):
    """sai reto de cada escada e faz curvas suaves até a ponte"""
    (a, da), (b, db) = _pes()
    oe, le = (CRAT[0] - PONTE_M, PONTE_Z), (CRAT[0] + PONTE_M, PONTE_Z)
    meio = (42.0, 53.0)
    pts = _bez(a, (a[0], a[1] + 20), (2.5, PONTE_Z), oe, 60)
    pts += _bez(oe, (oe[0] + 4, PONTE_Z), (le[0] - 4, PONTE_Z), le, 20)
    pts += _bez(le, (36.0, PONTE_Z), (meio[0], 60.5), meio, 40)
    pts += _bez(meio, (meio[0], 45.0), (b[0] - db[0] * 5, b[1] - db[1] * 5), b, 40)
    return pts + [b]


def _catmull(W, n=14):
    """curva suave que passa por todos os pontos W (Catmull-Rom centrípeta simplificada); W[0] e W[-1] são só direção"""
    out = []
    for i in range(1, len(W) - 2):
        p0, p1, p2, p3 = W[i - 1], W[i], W[i + 1], W[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(W[-2])
    return out


# Centro do patamar frontal da casa no referencial da ilha. A transformação
# de gen_casa.py leva a soleira (z local=-10.23, x local=0) a x=-6.27,
# z=-2; este ponto cai dentro da laje de entrada, não fora da varanda.
PORTA = (-6.4, -2.0)


def _caminho_terraco():
    """v142: escada -> praça -> laje de entrada (a rota inteira vem de caminho.py, para tudo se encaixar)"""
    import caminho
    return caminho.caminho_terraco(sys.modules[__name__])


def _trilha_terraco(mundo):
    _faixa(mundo, _caminho_terraco(), BASE, False)


def _na_ponte(x, z):
    return abs(x - CRAT[0]) < PONTE_M and abs(z - PONTE_Z) < 4


def ponte():
    """pedaços do tabuleiro: (x0, x1, y0, y1)"""
    r = []
    for i in range(26):
        a = -PONTE_M + i * PONTE_M / 13; b = a + PONTE_M / 13
        r.append((CRAT[0] + a, CRAT[0] + b, PONTE_H * (1 - (a / PONTE_M) ** 2), PONTE_H * (1 - (b / PONTE_M) ** 2)))
    return r


def _ponte(mundo):
    z = PONTE_Z
    for i, (x0, x1, y0, y1) in enumerate(ponte()):
        q = lambda za, zb: [(x0, za), (x1, za), (x1, zb), (x0, zb)]
        ys = [y0, y1, y1, y0]
        _bloco(mundo, q(z - 1.9, z + 1.9), [y - 0.45 for y in ys], [y - 0.03 for y in ys], PONTE_BASE)
        larg = [-1.85, -0.75 + 0.35 * (i % 2), 0.45 + 0.35 * (i % 2), 1.85]
        for j, (za, zb) in enumerate(zip(larg, larg[1:])):
            _bloco(mundo, q(z + za + 0.002, z + zb - 0.002), [y - 0.1 for y in ys], [y + 0.04 for y in ys], _cor_ponte(i, j, 21))
        for s_, (za, zb) in enumerate(((z - 2.25, z - 1.85), (z + 1.85, z + 2.25))):
            _bloco(mundo, q(za, zb), [y - 0.6 for y in ys], [y + 0.2 for y in ys], _cor_ponte(i, s_, 22))
            _bloco(mundo, q(za - 0.03, zb + 0.03), [y + 0.78 for y in ys], [y + 0.98 for y in ys], _cor_ponte(i // 2, s_, 23))
        if i % 3 == 0:
            for s_ in (-2.05, 2.05):
                mundo.torno(x0, y0, z + s_, [(0.17, 0), (0.1, 0.25), (0.15, 0.55), (0.11, 0.82)], PONTE_BASE, PEDRA, 10)
    for sx in (-1, 1):
        for sz in (-2.05, 2.05):
            _pilar(mundo, CRAT[0] + sx * PONTE_M, 0.0, z + sz, 1.0, PONTE_PEDRAS, PONTE_BASE, PONTE_BASE)


def _perto_caminho(x, z, pts):
    if pts and isinstance(pts[0][0], (tuple, list)):          # v159: rede = lista de polilinhas
        return min(_perto_caminho(x, z, p) for p in pts)
    d = 1e9
    for a, b in zip(pts, pts[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
        d = min(d, math.hypot(x - a[0] - dx * t, z - a[1] - dz * t))
    return d


def _laje(m, pol, alt, cor, k, y0=0.0):
    """laje esculpida: lateral, chanfro e topo levemente abaulado"""
    cx = sum(p[0] for p in pol) / len(pol); cz = sum(p[1] for p in pol) / len(pol)
    def anel(e, y): return [(cx + (x - cx) * e, y + y0, cz + (z - cz) * e) for x, z in pol]
    a, b, c = anel(0.95, 0.0), anel(0.93, alt * 0.75), anel(0.82, alt)
    n = len(pol)
    for i in range(n):
        j = (i + 1) % n
        m.quad(a[i], a[j], b[j], b[i], mulc(cor, 0.6), PEDRA)
        m.quad(b[i], b[j], c[j], c[i], mulc(cor, 0.9), PEDRA)
        _tri_cor(m, (c[i], c[j], (cx, alt + y0 + 0.025 * _h(k, 3), cz)), (cor, cor, mulc(cor, 1.08)), PISO_CAMINHO)


_REDE = {}


def _porta_baixo():
    """(x, z) logo na frente da porta de baixo da biblioteca e a direção (ux, uz) para fora da parede"""
    import biblioteca as BIB
    BIB.preparar(sys.modules[__name__])
    p = BIB.portas()[0]
    f = BIB.fora(p, BIB.ESP + 0.05)
    return (f[0], f[2]), (p['ux'], p['uz'])


def _rede(curva):
    """v159: caminhos de pedra do nível de baixo (gramado). Devolve dict nome -> (polilinha, meia largura, deslocamento y).
    tronco   escada reta -> ponte grande -> escada curva (o antigo _caminho)
    ponte_a  junto ao pé da escada reta -> ponte do canal (a pequena, ao lado da boca do túnel)
    porta    ponte do canal -> porta de baixo da biblioteca (patamar largo na frente da porta)"""
    if 'r' in _REDE: return _REDE['r']
    tronco = _caminho(curva)
    P = np.array(tronco); comp = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    j = int(np.searchsorted(comp, 4.0)); J = tuple(P[j])
    br_z = 20.4; xt = 10.0; bm = 4.0
    ponte_a = _catmull([(J[0] - 0.2, J[1] - 1.0), J, (-1.0, 30.2), (1.9, 26.0), (3.7, 22.4), (5.0, br_z), (xt - bm - 0.15, br_z), (xt - bm + 1.0, br_z)], 14)
    (fx, fz), (ux, uz) = _porta_baixo()
    porta = [(xt + bm + 0.2, br_z), (xt + bm + 1.4, br_z), (fx + ux * 3.2, fz + uz * 3.2), (fx + ux * 1.6, fz + uz * 1.6)]
    porta = _catmull([(porta[0][0] - 1.0, porta[0][1])] + porta + [(fx, fz)], 10)
    patamar = [(fx + ux * 2.6, fz + uz * 2.6), (fx, fz)]
    _REDE['r'] = dict(tronco=(tronco, 1.5, 0.0), ponte_a=(ponte_a, 1.5, 0.012), porta=(porta, 1.5, 0.006), patamar=(patamar, 2.2, 0.018))
    return _REDE['r']


def _polilinhas(curva):
    """v160: eixos dos caminhos do nível de baixo (rede nova de caminho.py), para a vegetação e os rochedos desviarem"""
    import caminho
    return caminho.polilinhas_baixo(sys.modules[__name__])


def _trilha(mundo, curva):
    """v160: o nível de baixo usa o MESMO caminho da plataforma da casa (lajes em fiadas, meio-fio, praça), com curvas suaves"""
    import caminho
    caminho.construir_baixo(mundo, sys.modules[__name__])
    _ponte(mundo)


def _faixa(mundo, pts, y0=0.0, ponte=True, meia=1.5, dy=0.0):
    nb = _na_ponte if ponte else (lambda x, z: False)
    P = reamostrar(pts, 0.4, False); N = normais(P, False); n = len(P)
    comp = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
    meia_largura = meia  # 3,0 m (padrão), igual à largura das escadas
    y0 = y0 + dy

    def mundo_de(u, v):
        x = np.interp(u, comp, P[:, 0]); z = np.interp(u, comp, P[:, 1])
        nx = np.interp(u, comp, N[:, 0]); nz = np.interp(u, comp, N[:, 1])
        nl = math.hypot(nx, nz) or 1.0
        return (float(x + nx / nl * v), float(z + nz / nl * v))

    # O rejunte é o próprio tom do piso do nível, não uma faixa escura pintada.
    nivel_piso = 1 if y0 >= BASE * 0.5 else 0
    for i in range(n - 1):
        a, b = comp[i], comp[i + 1]
        if nb(*P[i]) or nb(*P[i + 1]): continue
        q = [mundo_de(a, -meia_largura), mundo_de(b, -meia_largura),
             mundo_de(b, meia_largura), mundo_de(a, meia_largura)]
        v = [(x, y0 + 0.014, z) for x, z in q]      # v159: sobre a grama (antes 0,006 sobre pedra)
        cols = [cor_grama(x, z, nivel_piso) for x, _, z in v]
        for t in ((0, 1, 2), (0, 2, 3)):
            _tri_cor(mundo, tuple(v[j] for j in t), tuple(cols[j] for j in t), PISO_CAMINHO)

    # Lajes claras, regulares e largas como os degraus; intervalos igualmente
    # distribuídos evitam uma sobra minúscula ou uma junta aberta no destino.
    passo, junta = 2.2, 0.03
    n_lajes = max(1, int(round(comp[-1] / passo)))
    limites = np.linspace(0.0, float(comp[-1]), n_lajes + 1)
    placas = (0x969b9a, 0x929796, 0x999e9d, 0x8e9495, 0x9ca09f)
    y_base, y_topo, chanfro = y0 + 0.016, y0 + 0.040, 0.035
    for k, (u0, u1) in enumerate(zip(limites, limites[1:])):
        if nb(*mundo_de((u0 + u1) * 0.5, 0.0)): continue
        a = float(u0) + (0.0 if k == 0 else junta / 2)
        b = float(u1) - (0.0 if k == n_lajes - 1 else junta / 2)
        if b - a <= 2 * chanfro: continue
        wa = meia_largura - chanfro
        wb = meia_largura - chanfro
        base_q = [mundo_de(a, -meia_largura), mundo_de(b, -meia_largura),
                  mundo_de(b, meia_largura), mundo_de(a, meia_largura)]
        topo_q = [mundo_de(a + chanfro, -wa), mundo_de(b - chanfro, -wb),
                  mundo_de(b - chanfro, wb), mundo_de(a + chanfro, wa)]
        base = [(x, y_base, z) for x, z in base_q]
        topo = [(x, y_topo, z) for x, z in topo_q]
        cor = placas[int(_h(k, 4, 52) * len(placas)) % len(placas)]
        for j in range(4):
            k1 = (j + 1) % 4
            mundo.quad(base[j], base[k1], topo[k1], topo[j], mulc(cor, 0.96), PISO_CAMINHO)
        mundo.quad(topo[0], topo[1], topo[2], topo[3], mulc(cor, 1.04), PISO_CAMINHO)
    if ponte: _ponte(mundo)


def _penhasco(mundo, I, reta, curva):
    """saliências com grama, pedras ao pé e raízes sobre as paredes"""
    for k in range(4):
        for pts, fechada in cadeias(I.segs[k]):
            if len(pts) < 5: continue
            P = reamostrar(pts, 1.35, fechada)
            if len(P) < 3: continue
            N = normais(P, fechada)
            for i, ((px, pz), (nx, nz)) in enumerate(zip(P, N)):
                if nivel(px - nx * 0.4, pz - nz * 0.4) != (k if k else max(0, nivel(px - nx * 0.4, pz - nz * 0.4))): continue
                if any(math.hypot(px - d[0], pz - d[1]) < 3.2 for d in reta + curva): continue
                fora = chao_y(px + nx * 0.5, pz + nz * 0.5)
                top = HN[max(0, nivel(px - nx * 0.4, pz - nz * 0.4))]
                if fora is not None and fora >= top: continue
                if abs(px - CRAT[0]) < 5 and pz > 55: continue
                bot = SKIRT - 1.0 if fora is None else fora
                tx, tz = -nz, nx
                if i % 5 == 2 and fora is not None:     # pedra grande facetada ao pé do paredão
                    r = 0.5 + 0.35 * _h(i, k, 67)
                    x, z = px + nx * 0.45, pz + nz * 0.45
                    if _perto_caminho(x, z, _polilinhas(curva)) > 3.0:
                        _rochedo(mundo, x, fora, z, r, i + k)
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
    """formato do AguaGfx: brilho = tipo; 'normal' = (profundidade, distância do impacto, 0); cor R,G = correnteza"""
    ix, iz = _impacto()
    for t in I.agua:

        for q in _subdiv(t, 1):
            for x, z in q:
                fx, fz = CRAT[0] - x, max(z + 6, 58) - z
                if z > 52: fx *= 0.15
                l = math.hypot(fx, fz) or 1
                import ilha_rio as _R2
                tx_, tz_, dc_ = _R2.canal_tan(x, z)
                w_ = 1 - float(_R2.suave((dc_ - 3.5) / 7.0))      # v155: perto do canal a correnteza da lagoa segue a do canal (uma só corrente)
                fx, fz = fx / l * (1 - w_) + tx_ * w_, fz / l * (1 - w_) + tz_ * w_
                l = math.hypot(fx, fz) or 1
                cor = (int((fx / l + 1) * 127.5) << 16) | (int((fz / l + 1) * 127.5) << 8)     # v156: mesma escala de correnteza do canal e do túnel (antes /1.15 = corrente 13% mais fraca na lagoa)
                dd = max(0.09, AGUA_Y - leito(x, z))
                import ilha_rio as _R
                dd = max(dd, (1 - float(_R.suave((_R.dist_corredor(x, z) - 2.6) / 2.2))) * _R.DV)    # v154: na boca do canal a lagoa tem a mesma profundidade (cor e sem linha branca)
                agua.vert((x, AGUA_Y, z), cor, 0.1, (dd, 99.0, 0))   # v153: a cachoeira antiga saiu: sem anéis nem ondas de impacto


def _fita(agua, pts, larg, tipo):
    """fita de água: pts = [(x, y, z)]; lado perpendicular à direção geral"""
    dx, dz = pts[-1][0] - pts[0][0], pts[-1][2] - pts[0][2]; l = math.hypot(dx, dz)
    sx, sz = -dz / l, dx / l
    nq = len(pts) - 1
    def f(t, s):
        i = min(nq - 1, int(t * nq + 1e-9)); u = t * nq - i
        p = tuple(pts[i][k] + (pts[i + 1][k] - pts[i][k]) * u for k in range(3))
        return (p[0] + sx * s * larg, p[1], p[2] + sz * s * larg)
    _fita_f(agua, f, nq, tipo, larg)


def _fita_f(agua, f, n, tipo, larg, bat0=0.8):
    """fita de água genérica: f(t, s) -> (x, y, z), t de 0 a 1 ao longo da água e s de -1 a 1 de lado a lado.
    O 'larg' só dá a frequência dos filetes no shader (R = larg / 8); o 'bat' liga a espuma no fim do trecho."""
    cor = int(min(1, larg / 8) * 255) << 16
    v = 0.0
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        d = math.dist(f(t0, 0), f(t1, 0))
        ba, bb = suave((t0 - bat0) * 5), suave((t1 - bat0) * 5)
        def V(t, s, vv, bat): agua.vert(f(t, s), cor, tipo, (s, vv, bat))
        for s0, s1 in ((-1, 0), (0, 1)):
            V(t0, s0, v, ba); V(t0, s1, v, ba); V(t1, s1, v + d, bb)
            V(t0, s0, v, ba); V(t1, s1, v + d, bb); V(t1, s0, v + d, bb)
        v += d


def _queda():
    th = math.atan2(CRAT[1] - 17, CRAT[0] - 44); r = _borda2(th)
    return th, r, math.cos(th), math.sin(th)


def _impacto():
    th, r, c, s = _queda()
    return 44 + c * (r + 3.2), 17 + s * (r + 3.2)


_BORDA_CACHE = {}


def _borda_c(th):
    k = round(th, 4)
    if k not in _BORDA_CACHE: _BORDA_CACHE[k] = _borda2(k)
    return _BORDA_CACHE[k]


def _cachoeira(mundo, agua, G):
    """v152: a cachoeira da plataforma da biblioteca foi retirada (a água agora vem da Ilha do Rio, por túnel e canal);
    sobra só o rio que escorre da lagoa até o fim do mundo."""
    cx = CRAT[0]
    queda_fim = [(cx, AGUA_Y, RIO_FIM - 0.6)] + [(cx, AGUA_Y - 190 * t ** 2, RIO_FIM + 9 * math.sqrt(t)) for t in (i / 36 for i in range(1, 37))]
    _fita(agua, queda_fim, 3.5, 0.2)
    _fita(agua, [(x, y, z + 0.4) for x, y, z in queda_fim], 2.2, 0.3)


def _cachoeira_antiga(mundo, agua, G):
    """v128: cachoeira de verdade. Um rio largo vem do fundo do platô, abre em leque, passa o beiral (que acompanha a borda
    curva do platô) e despenca em véus sobrepostos: cortina principal, cortina da frente, filetes brilhantes e cascatinhas
    nas laterais, com névoa e espuma grande na lagoa."""
    th, r, c, s = _queda()
    CX, CZ = 44.0, 17.0
    def lado(lat):                      # ângulo e raio da borda do platô para um deslocamento lateral
        t2 = th + math.atan2(lat, r)
        return t2, _borda_c(t2)
    def pos(lat, d_off, y):             # d_off medido a partir da borda real, para fora
        t2, rr = lado(lat)
        return (CX + (rr + d_off) * math.cos(t2), y, CZ + (rr + d_off) * math.sin(t2))
    # Calha rebaixada: parte do piso, desce até a boca baixa e cruza a muralha
    # como um canal aberto, com fundo contínuo e laterais de pedra fechadas.
    def canal_y(t): return 17.90 - 1.42 * suave(t)
    def canal_meia(t):
        # Alarga o canal nos metros finais para a água atravessar a parede
        # com a mesma largura da cortina, sem uma quebra estreita na boca.
        return 0.68 + 1.67 * t + 4.55 * suave((t - 0.72) / 0.28)
    def canal(t, sv):
        meia = canal_meia(t)
        lat = sv * meia
        t2, rr = lado(lat)
        d = -17.5 + 18.3 * t
        return (CX + (rr + d) * math.cos(t2), canal_y(t), CZ + (rr + d) * math.sin(t2))
    _fita_f(agua, canal, 44, 0.2, 4.7, bat0=1.0)
    for q in range(44):
        t0, t1 = q / 44, (q + 1) / 44
        d0, d1 = -17.5 + 18.3 * t0, -17.5 + 18.3 * t1
        w0, w1 = canal_meia(t0), canal_meia(t1)
        yb0, yb1 = canal_y(t0) - 0.22, canal_y(t1) - 0.22
        # Fundo fechado sob a água; elimina qualquer vista para o interior do canal.
        f0 = (pos(-w0 - 0.12, d0, yb0), pos(w0 + 0.12, d0, yb0))
        f1 = (pos(-w1 - 0.12, d1, yb1), pos(w1 + 0.12, d1, yb1))
        mundo.quad(f0[0], f1[0], f1[1], f0[1], 0x8f877a, CORTICA)
        for sign in (-1, 1):
            il0, il1 = pos(sign * (w0 + 0.12), d0, yb0), pos(sign * (w1 + 0.12), d1, yb1)
            ol0, ol1 = pos(sign * (w0 + 0.55), d0, yb0), pos(sign * (w1 + 0.55), d1, yb1)
            teto0, teto1 = 18.12 - 1.54 * suave(t0), 18.12 - 1.54 * suave(t1)
            it0, it1 = (il0[0], teto0, il0[2]), (il1[0], teto1, il1[2])
            ot0, ot1 = (ol0[0], teto0, ol0[2]), (ol1[0], teto1, ol1[2])
            # Faces interna, topo e externa: a seção é um U de pedra, não só pintura lateral.
            mundo.quad(il0, il1, it1, it0, 0xaaa092, CORTICA)
            mundo.quad(it0, it1, ot1, ot0, 0xc9c0b1, CORTICA)
            mundo.quad(ol0, ol1, ot1, ot0, 0x9c9386, CORTICA)
    # Fundo cego no lado interno da boca: fecha a vista do túnel, sem tampar a água à frente.
    mundo.quad(pos(-7.42, -0.72, CASC_BOCA_ALT[0] + 0.03),
               pos(7.42, -0.72, CASC_BOCA_ALT[0] + 0.03),
               pos(7.42, -0.72, CASC_BOCA_ALT[1] - 0.03),
               pos(-7.42, -0.72, CASC_BOCA_ALT[1] - 0.03), 0x514d49, CORTICA)
    # A cortina nasce dentro da faixa livre da boca, já alinhada à queda.
    def queda(larg, off, av, flare=0.3, dy=0.0):
        def f(t, sv):
            lat = sv * larg * (1 + flare * t ** 3)
            t2, rr = lado(lat)
            d = -0.25 + off + av * t
            y = CASC_BOCA_Y + dy - (CASC_BOCA_Y + 0.28 + dy) * t * t
            return (CX + (rr + d) * math.cos(t2), y, CZ + (rr + d) * math.sin(t2))
        return f
    _fita_f(agua, queda(6.9, 0.0, 3.5), 34, 0.2, 6.9)             # cortina principal: largura recuperada
    _fita_f(agua, queda(5.3, 0.55, 4.2, 0.35), 34, 0.2, 5.3)     # véu frontal amplo
    for lat, w in ((-6.2, 1.0), (-3.4, 1.1), (-1.0, 1.3), (1.6, 1.0), (4.0, 1.2), (6.3, 1.0)):
        def fil(t, sv, lat=lat, w=w):
            return _fil_pos(lat, w, t, sv)
        _fita_f(agua, fil, 40, 0.3, w)                              # filetes brilhantes dentro da boca
    for lat, w, av in ((-6.0, 1.0, 3.0), (6.0, 1.0, 3.0)):
        def lat_f(t, sv, lat=lat, w=w, av=av):
            t2, rr = lado(lat + sv * w)
            d = -0.25 + av * t
            y = CASC_BOCA_Y - (CASC_BOCA_Y + 0.28) * t * t
            return (CX + (rr + d) * math.cos(t2), y, CZ + (rr + d) * math.sin(t2))
        _fita_f(agua, lat_f, 40, 0.2, w)                             # filetes laterais dentro da abertura
    # A calha em U alimenta a queda sem arco de pedras nem interior exposto.
    # rio até o fim do mundo: a água cai no espaço
    cx = CRAT[0]
    queda_fim = [(cx, AGUA_Y, RIO_FIM - 0.6)] + [(cx, AGUA_Y - 190 * t ** 2, RIO_FIM + 9 * math.sqrt(t)) for t in (i / 36 for i in range(1, 37))]
    _fita(agua, queda_fim, 3.5, 0.2)
    _fita(agua, [(x, y, z + 0.4) for x, y, z in queda_fim], 2.2, 0.3)
    ix, iz = _impacto()
    ux, uz = -s, c                                               # direção lateral
    # respingos: gotas que sobem e caem numa área larga na base
    for i in range(620):
        a = i * 2.399; rr = 7.5 * math.sqrt(_h(i, 41))
        lat = (_h(i, 46) - 0.5) * 19
        g = (ix + c * (rr * 0.45) + ux * lat * (0.55 + 0.45 * _h(i, 47)), AGUA_Y + 0.1, iz + s * (rr * 0.45) + uz * lat * (0.55 + 0.45 * _h(i, 47)))
        tam = 0.11 + 0.1 * _h(i, 48)
        for dx, dy in ((-tam, 0), (tam, 0), (0, tam * 2)):
            agua.vert((g[0] + dx, g[1] + dy, g[2]), 0xf4ffff, 0.5, (_h(i, 42), math.cos(a) * 3.2, math.sin(a) * 3.2))
    # névoa: duas lâminas cruzadas por nuvem, subindo da base e se abrindo
    for i in range(120):
        lat = (_h(i, 43) - 0.5) * 21; fr = -1.2 + 5.0 * _h(i, 44)
        x, z = ix + c * fr + ux * lat, iz + s * fr + uz * lat
        tam = 1.9 + 1.7 * _h(i, 49)
        q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for k in (0, 1, 2, 0, 2, 3):
            a_, b_ = q[k]
            agua.vert((x + a_ * tam, AGUA_Y + 0.6 + b_ * tam, z), 0xe8f6ff, 0.6, (a_, b_, _h(i, 45)))
        for k in (0, 1, 2, 0, 2, 3):
            a_, b_ = q[k]
            agua.vert((x, AGUA_Y + 0.6 + b_ * tam, z + a_ * tam), 0xe8f6ff, 0.6, (a_, b_, _h(i, 50)))


def _fil_pos(lat, w, t, sv):
    th, r, c, s = _queda()
    t2 = th + math.atan2(lat + sv * w, r)
    rr = _borda_c(t2)
    d = -0.25 + 4.6 * t
    y = CASC_BOCA_Y - (CASC_BOCA_Y + 0.28) * t * t
    return (44.0 + (rr + d) * math.cos(t2), y, 17.0 + (rr + d) * math.sin(t2))


def _magia(mundo, col_ext, G, reta, curva):
    import jardim
    pts = _polilinhas(curva)
    import caminho
    TERR = [_caminho_terraco(), caminho.caminho_biblioteca(sys.modules[__name__], BIB)]
    def livre(x, z, folga=0.0):
        if nivel(x, z) == 2 and math.hypot(x - 44, z - 17) < 15.0 + folga: return False       # praça da torre
        if -31 - folga < x < -5 + folga and -14 - folga < z < 6.5 + folga: return False          # casa
        if nivel(x, z) == 1 and jardim.dentro(x, z, folga): return False                          # jardim
        if y_terraco(x, z) < 2.6: return False                                                   # caminho do terraço
        if math.hypot(x - CRAT[0], z - CRAT[1]) < CRAT[2] + 0.5 + folga: return False
        if _perto_caminho(x, z, pts) < 2.8 + folga: return False
        if abs(x - CRAT[0]) < 4.6 + folga and z > 40: return False
        return all(math.hypot(x - d[0], z - d[1]) > 3.0 + folga for d in reta + curva)
    def y_terraco(x, z): return _perto_caminho(x, z, TERR) if nivel(x, z) == 1 else 99.0
    def borda(x, z, k): return any(nivel(x + a, z + b) != k for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    r = random.Random(9); tufos = cogu = flor = vaga = 0
    for i in range(16000):
        x, z = r.uniform(-34, 80), r.uniform(-26, 78)
        k = nivel(x, z)
        if k < 0 or borda(x, z, k) or not livre(x, z): continue
        y = HN[k]
    # vagalumes
    for i in range(3000):
        x, z = r.uniform(-34, 80), r.uniform(-26, 78)
        k = nivel(x, z)
        if k < 0 or vaga >= 150 or not livre(x, z): continue
        vaga += 1
        _orbe(mundo, x, HN[k] + r.uniform(0.6, 3.0), z, 0.045, (0xaef8ff, 0xffe9a0, 0xe0b0ff)[vaga % 3], 0.91)
    cx, cz, fundo = CRAT[0], CRAT[1], CRAT[3]
    base = -fundo + 0.05
    mundo.torno(cx, base, cz, [(6.2, 0), (5.8, 0.5), (4.6, 0.5), (4.4, 0.25), (0, 0.25)], 0x7a6e9c, PEDRA, 24)
    for i in range(24):
        a = i * 2 * PI / 24
        mundo.caixa(cx + math.cos(a) * 5.2, base + 0.54, cz + math.sin(a) * 5.2, 0.7, 0.05, 0.25, 0x66f0ff, 0.85, a)


# pegada do piso da casa no mundo (varanda + paredes + salas): x -24.8..-6.5, z -12.3..4.3 (gen_casa: CASAC=(-17.5,-4))
CASA_PEGADA = (-24.8, -6.5, -12.3, 4.3)


def _cor_relva(x, z):
    return mixc(0x5fa647, 0x8cc95a, suave(vn(x * .22, z * .22, 7) * 1.6 - .3))


def _corta_semiplano(poly, eixo, valor, mantem_menor):
    """Sutherland-Hodgman em 2D: guarda o lado de eixo<=valor (mantem_menor) ou eixo>=valor"""
    sai = []
    n = len(poly)
    dentro = (lambda p: p[eixo] <= valor) if mantem_menor else (lambda p: p[eixo] >= valor)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]

        da, db = dentro(a), dentro(b)
        if da: sai.append(a)
        if da != db:
            t = (valor - a[eixo]) / (b[eixo] - a[eixo])
            sai.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return sai


def _fora_da_casa(q):
    """triângulo (x, z) -> lista de triângulos que ficam FORA da pegada da casa"""
    x0, x1, z0, z1 = CASA_PEGADA
    xs = [p[0] for p in q]; zs = [p[1] for p in q]
    if max(xs) <= x0 or min(xs) >= x1 or max(zs) <= z0 or min(zs) >= z1: return [q]
    if min(xs) >= x0 and max(xs) <= x1 and min(zs) >= z0 and max(zs) <= z1: return []
    resto = list(q); pedacos = []
    for eixo, v, menor in ((0, x0, True), (0, x1, False), (1, z0, True), (1, z1, False)):
        fora = _corta_semiplano(resto, eixo, v, menor)
        if len(fora) >= 3: pedacos.append(fora)
        resto = _corta_semiplano(resto, eixo, v, not menor)
        if len(resto) < 3: break
    tris = []
    for poly in pedacos:
        for j in range(1, len(poly) - 1):
            a, b, c = poly[0], poly[j], poly[j + 1]
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > 1e-9: tris.append([a, b, c])
    return tris



def _cerca_terraco(mundo):
    """cerca do terraço da biblioteca: um pilar no eixo de cada coluna da parede e um no meio de cada vão,
    trilhos acompanhando a curva da borda. Abre na chegada da escada e no deck (que têm os próprios pilares)."""
    import cercas_plataforma as CP, fachada_biblioteca as FB, deck
    D0, D1 = deck.limites()
    pil = sorted(FB.planta(math.degrees(BIB.portas()[0]['th']))[0])
    escada0, escada1 = 344.0, 352.0                 # pilares do vão da escada, já feitos pela fachada
    marcos = sorted([p for p in pil if not escada0 - 2.0 < p < escada1 and not D0 + 0.5 < p < D1 - 0.5] + [escada0, escada1])

    def ponto(g):
        t = math.radians(g); r = _borda2(t) - (0.05 if min(abs(g % 360 - escada0), abs(g % 360 - escada1)) < 0.01 else 0.0)
        return 44 + r * math.cos(t), 17 + r * math.sin(t)

    def pilar(g):
        x, z = ponto(g)
        CP._pillar(mundo, x, TOPO, z, _cor_cerca, PEDRA, CERCA_BASE, CERCA_BASE, CERCA_PEDRAS[1], rot=math.radians(g))

    proprios = (escada0, escada1, D0, D1)
    for g0, g1 in zip(marcos, marcos[1:] + [marcos[0] + 360.0]):
        if abs(g0 - escada0) < 0.01 or abs(g0 - D0) < 0.5: continue      # vão da escada e deck
        x0, z0 = ponto(g0); x1, z1 = ponto(g1)
        n = max(1, int(round(math.hypot(x1 - x0, z1 - z0) / 3.5)))
        for i in range(n):
            a = g0 + (g1 - g0) * i / n; b = g0 + (g1 - g0) * (i + 1) / n
            if not any(abs(a % 360 - q) < 0.5 for q in proprios): pilar(a)
            for k in range(4):                        # trilho em quatro trechos, na curva
                p = ponto(a + (b - a) * k / 4); q = ponto(a + (b - a) * (k + 1) / 4)
                for alt in (0.40, 0.78):
                    CP._beam(mundo, (p[0], TOPO + alt, p[1]), (q[0], TOPO + alt, q[1]), 0.17, 0.14, CERCA_BASE, PEDRA)


def _topos(mundo, I):
    for k in range(4):
        for t in I.topos[k]:
            pts = [(x, HN[k], z) for x, z in t]
            if k <= 1:                      # plataforma da casa e praça de baixo (v159): gramado
                for q0 in _subdiv(t, 2 if k == 1 else 1):      # v159: nível 0 com malha mais leve (cor suave a cada 0,75 m)
                    # v142: a grama não passa por baixo da casa (o assoalho está exatamente na altura dela e piscava)
                    for q in (_fora_da_casa(q0) if k == 1 else [q0]):
                        pq = [(x, HN[k], z) for x, z in q]
                        _tri_cor(mundo, pq, [_cor_relva(x, z) for x, z in q], RELVA)
            else:
                _tri_cor(mundo, pts, [cor_grama(x, z, k) for x, z in t], GRAMA)
    for t in I.bacia:
        for q in _subdiv(t, 3):       # v166: malha mais fina na parede da lagoa (antes 2): a encosta íngreme saía em espinhos longos
            pts = [(x, leito(x, z), z) for x, z in q]
            cols = []
            for x, y, z in pts:
                # v166: cor contínua do gramado da margem para a rocha (antes: troca seca em y = -0,05 e faixas por floor(u): espinhos verdes e mosaico de blocos)
                u = math.atan2(z - CRAT[1], x - CRAT[0]) * 19
                t3 = vn(u * 0.35, 4.7) * 2.0
                c = mixc(mixc(0xc9b196, 0xa99aa6, suave(t3)), 0x93a3ad, suave(t3 - 1.0))
                c = mulc(c, 0.85 + 0.2 * vn(u * 0.8, y * 0.5))
                c = mixc(c, 0x1b2a55, suave(-y / 13))
                cols.append(mixc(_cor_relva(x, z), c, suave((-y - 0.02) / 0.45)))
            _tri_cor(mundo, pts, cols, RELVA if min(p[1] for p in pts) > -0.3 else CORTICA)


def _cristal(mundo, bri, x, y, z, r, h):
    return   # v165: cristais removidos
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
    C = 0.25; X0, Z0 = -44.0, -40.0; NX, NZ = 560, 528
    xs = X0 + (np.arange(NX) + 0.5) * C; zs = Z0 + (np.arange(NZ) + 0.5) * C
    X, Z = np.meshgrid(xs, zs)
    G = campos(X, Z)
    lv = sum((G[k] > 0).astype(int) for k in range(4)) - 1
    H = np.full(X.shape, np.nan)
    for k in range(4): H[lv == k] = HN[k]
    H[(lv == 0) & ((np.hypot(X - CRAT[0], Z - CRAT[1]) < CRAT[2]) | ((np.abs(X - CRAT[0]) < 3.8) & (Z > 40)))] = np.nan     # cratera: o jogo usa leito()
    for cx, cz, dx, dz, l, w, h in reta + curva:
        u = (X - cx) * dx + (Z - cz) * dz; v = -(X - cx) * dz + (Z - cz) * dx
        m = (np.abs(u) <= l / 2 + 0.12) & (np.abs(v) <= w / 2)
        H[m] = np.fmax(H[m], h)
    ang_ = np.degrees(np.arctan2(Z - 17, X - 44)); raio_ = np.hypot(X - 44, Z - 17)
    borda_ = _borda2(math.radians(-12.0))
    m = (ang_ >= -16.0) & (ang_ <= -6.0) & (raio_ >= borda_ - 0.6) & (raio_ <= borda_ + 3.05)
    H[m] = np.fmax(H[m], TOPO)
    for x0, x1, y0, y1 in ponte():
        m = (X >= x0) & (X <= x1) & (np.abs(Z - PONTE_Z) <= 1.9)
        H[m] = np.fmax(H[m], max(y0, y1) + 0.04)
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


def sys_eu():
    import sys
    return sys.modules[__name__]


def _vegetacao(m, I, reta, curva):
    """capim em moitas no gramado de baixo; arbustos e rochedos ao pé dos paredões"""
    cam = _polilinhas(curva); degraus = [(d[0], d[1]) for d in reta + curva]

    def livre(x, z, f):
        if nivel(x, z) != 0 or _perto_caminho(x, z, cam) < 2.6 + f: return False
        if math.hypot(x - CRAT[0], z - CRAT[1]) < CRAT[2] + 0.5 + f: return False
        if abs(x - CRAT[0]) < 4.4 + f and z > 40: return False
        if -12 - f < x < 8 + f and -8 - f < z < 10 + f: return False
        return all(math.hypot(x - a, z - b) > 2.6 + f for a, b in degraus)

    feitas = 0
    # arbustos e rochedos encostados nos paredões
    usados = []
    for n in range(1, 4):
        for a, b in I.segs[n]:
            x, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if any(math.hypot(x - u, z - v) < 3.4 for u, v in usados): continue
            dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz) or 1
            for s_ in (1, -1):
                px, pz = x - dz / l * s_ * 1.25, z + dx / l * s_ * 1.25
                if not livre(px, pz, 0.3): continue
                if 11.0 < px < 27.0 and 9.0 < pz < 31.0: continue      # entrada de baixo da biblioteca: ali ficam os canteiros
                usados.append((x, z)); k = len(usados)
                import ilha_rio as IR
                if IR.areia_cobertura(px, pz) > .22: break             # na areia não nasce moita
                if k % 3 == 0:
                    _rochedo(m, px, 0.0, pz, 0.55 + 0.4 * _h(k, 87), k)
                    _arbusto(m, px + dz / l * 0.9, 0.0, pz - dx / l * 0.9, 0.45, k + 50)
                else:
                    _arbusto(m, px, 0.0, pz, 0.6 + 0.4 * _h(k, 88), k)
                break
    print('moitas', feitas, 'arbustos', len(usados))


def construir(G, PLATAFORMAS, CANTEIROS):
    import lar_moveis as LM
    mundo, bri, agua, col_ext, viga = G['mundo'], G['bri'], G['agua'], G['col_ext'], G['viga']
    globals()['viga'] = viga
    I = construir_base(); saida = {}
    BIB.preparar(sys.modules[__name__])
    janelas_bib = BIB.especificacoes_janelas(sys.modules[__name__])
    _topos(mundo, I)
    paredes(I, mundo, bri, saida, janelas_bib)
    _baixo(mundo, bri, saida)
    reta, curva = escadas()
    _degraus(mundo, reta); _degraus(mundo, curva, curva=True)
    import cercas_plataforma as CP
    import deck
    contornos = [cadeias(I.segs[k]) for k in range(4)]

    # A boca da cachoeira fica toda abaixo do piso do topo: a cerca passa direto por cima dela.
    # Só interromper a cerca onde cada escadaria desemboca no nível superior.
    # Usar todos os degraus abria dezenas de metros de muro ao longo do traçado.
    def bloquear_cerca(k, y, x, z):
        if k == 1 and math.hypot(x-reta[-1][0], z-reta[-1][1]) < 2.25: return True
        # a borda redonda do terraço da biblioteca tem cerca própria (_cerca_terraco)
        if k == 2 and abs(math.hypot(x - 44, z - 17) - _borda2(math.atan2(z - 17, x - 44))) < 1.5: return True
        if abs(z-PONTE_Z) < 3.0 and abs(x-CRAT[0]) < PONTE_M+1.8: return True
        return False

    # Mesmas coordenadas de nos[-1] em _degraus(): os quatro pilares de
    # extremidade já existentes recebem diretamente as duas extremidades da cerca.
    ancoras_cerca = []
    for degrau, nivel_cerca in ((reta[-1], HN[1]),):
        dx, dz = degrau[2], degrau[3]
        fim_x = degrau[0] + dx * degrau[4] / 2
        fim_z = degrau[1] + dz * degrau[4] / 2
        lado_x, lado_z = -dz, dx
        desloc_lado = degrau[5] / 2 + 0.25
        for sinal in (-1, 1):
            ancoras_cerca.append((fim_x + lado_x * sinal * desloc_lado,
                                  fim_z + lado_z * sinal * desloc_lado,
                                  nivel_cerca))
    runs = CP.contornos_seguros(contornos, HN, nivel, bloquear=bloquear_cerca)
    CP.construir_cercas(mundo, runs, cor=_cor_cerca, pedra=PEDRA, pedra_esc=CERCA_BASE,
                        pedra_clara=CERCA_BASE, bola_cor=CERCA_PEDRAS[1], anchors=ancoras_cerca)
    _cerca_terraco(mundo)
    # v159: gramado de baixo com caminhos de pedra ligando escadas, pontes e a porta da biblioteca (a ponte grande vem junto)
    _trilha(mundo, curva)
    # v136: biblioteca dentro do platô redondo (a casca de fora não muda)
    BIB.construir(mundo, sys.modules[__name__], vidro=G['vidro'], janelas=janelas_bib)
    _vegetacao(mundo, I, reta, curva)
    import cidade
    # Rosáceas de piso removidas a pedido; mantém caminhos e escadas inalterados.
    _agua(agua, I)
    _cachoeira(mundo, agua, G)
    _magia(mundo, col_ext, G, reta, curva)
    import quintal
    quintal.construir(mundo, bri, col_ext, I.segs[1])
    PLATAFORMAS += plataformas(reta, curva)
    import praca, lar_moveis
    praca.construir(mundo, viga, lar_moveis.luz, BIB._col, PLATAFORMAS)
    deck.construir(mundo, sys.modules[__name__], lar_moveis.luz, BIB._col, PLATAFORMAS)
    # Jardim e canteiros removidos da ilha; CANTEIROS fica vazio no export gerado.
    LM.luz(22.0, 2.0, 40.0)
