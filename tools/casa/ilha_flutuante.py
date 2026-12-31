#!/usr/bin/env python3
"""Ilha do Mar: mansão no alto, escadaria curva, vale das flores e mar em volta.
Grava ilhaf.binz = pedaços da malha + grade de alturas para o personagem (lido por IlhaFlutuante.kt)."""
import gzip, struct, sys
from math import sin, cos, pi, sqrt, atan2, hypot, floor
import numpy as np

rng = np.random.default_rng(12)
U = rng.uniform
MAR = -3.0
PC = (-6.0, 12.0)                 # centro do platô
RS, A0, A1, N_DEG = 20.2, -1.95, -0.3, 38      # escadaria
T, K = [], []

def quad(a, b, c, d, cor, mat=0): tri(a, b, c, cor, mat); tri(a, c, d, cor, mat)
def box(x, y, z, sx, sy, sz, cor, mat=0, ang=0.):          # y = base
    co, si = cos(ang), sin(ang)
    v = [(x + a * sx / 2 * co - b * sz / 2 * si, y + h * sy, z + a * sx / 2 * si + b * sz / 2 * co)
         for h in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    quad(*v[4:], cor, mat); quad(*v[:4], cor, mat)
    for i in range(4): quad(v[i], v[(i + 1) % 4], v[4 + (i + 1) % 4], v[4 + i], cor, mat)
def rev(x, y, z, perfil, cor, mat=0, n=10, liso=True):     # perfil [(raio, altura)]
    for (r0, h0), (r1, h1) in zip(perfil, perfil[1:]):
        for i in range(n):
            a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n
            quad((x + r0 * cos(a), y + h0, z + r0 * sin(a)), (x + r0 * cos(b), y + h0, z + r0 * sin(b)),
                 (x + r1 * cos(b), y + h1, z + r1 * sin(b)), (x + r1 * cos(a), y + h1, z + r1 * sin(a)), cor, mat)
F = (1 + sqrt(5)) / 2
ICO = [np.array(v) / sqrt(1 + F * F) for v in ((-1,F,0),(1,F,0),(-1,-F,0),(1,-F,0),(0,-1,F),(0,1,F),(0,-1,-F),(0,1,-F),(F,0,-1),(F,0,1),(-F,0,-1),(-F,0,1))]

IF = ((0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1))
def blob(x, y, z, r, cores, mat=0, achat=1.0, ruido=.22):
    p = [(x + v[0] * r * k, y + v[1] * r * k * achat, z + v[2] * r * k) for v, k in ((v, 1 + U(-ruido, ruido)) for v in ICO)]
    for i, f in enumerate(IF): tri(p[f[0]], p[f[1]], p[f[2]], cores[i % len(cores)], mat)
def tubo(a, b, r0, r1, cor, n=7):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, (0.3, 0, 1)); s /= np.linalg.norm(s); u = np.cross(d, s)
    for i in range(n):
        p, q = i * 2 * pi / n, (i + 1) * 2 * pi / n
        e, f = s * cos(p) + u * sin(p), s * cos(q) + u * sin(q)
        quad(tuple(a + e * r0), tuple(a + f * r0), tuple(b + f * r1), tuple(b + e * r1), cor)

# ---------------------------------------------------------------- detalhe miúdo (só perto) e cor por vértice
DET, ESPECIAL = [], []          # DET: some ao longe; ESPECIAL: pedaços animados com caixa gigante (gaivotas)
_det, _esp = [False], [False]
def tri(a, b, c, cor, mat=0):
    mats = mat if isinstance(mat, tuple) else (mat, mat, mat)
    T.append((a, b, c)); K.append([((cor >> 16) & 255, (cor >> 8) & 255, cor & 255, m) for m in mats])
    DET.append(_det[0]); ESPECIAL.append(_esp[0])
def miudo(v): _det[0] = v

# ---------------------------------------------------------------- relevo
def suave(a, b, v):
    t = min(1, max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t)
def costa(a): return 47 + 5.5 * sin(3 * a + 1) + 3 * sin(5 * a) + 1.6 * sin(9 * a + 2)     # igual no shader do mar
def longe_escada(a):
    m = (A0 + A1) / 2
    return suave(.0, .45, abs(atan2(sin(a - m), cos(a - m))) - (A1 - A0) / 2 - .04)
def rplato(a):
    k = longe_escada(a)
    return 18.95 + k * (.6 + 1.6 * sin(4 * a) + .9 * sin(7 * a + 1))
def base(x, z):
    h = 1.4 + .35 * sin(x * .17 + 1) * cos(z * .13) + .2 * sin((x + z) * .31)
    c = hypot(x, z) / costa(atan2(z, x))
    return h + (-4.6 - h) * suave(.78, 1.04, c)
def polar(x, z): return atan2(z - PC[1], x - PC[0]), hypot(x - PC[0], z - PC[1])
def degrau_y(a): return 9.0 - min(N_DEG, floor((a - A0) / (A1 - A0) * N_DEG)) * .2
def na_escada(x, z):
    a, d = polar(x, z)
    if A0 <= a <= A1 and abs(d - RS) <= 1.15: return degrau_y(a)
def chao(x, z):
    a, d = polar(x, z)
    if A0 <= a <= A1 and abs(d - RS) <= 1.15: return degrau_y(a)
    if d <= rplato(a) + .35 + .85 * longe_escada(a): return 9.0
    return base(x, z)

GRAMA = (0x6fb04a, 0x78b84f, 0x68a846, 0x81bf55)
ROCHA = (0x9a8a7e, 0x877769, 0xa89886, 0x7d7068)
ESTRATO = (0xb7a48f, 0xa38f7c, 0x8d7a6c, 0xae9a86, 0x978374, 0x7f6e63, 0x8a776a, 0x6f625a)
AREIA = (0xf0d9a4, 0xe8cd94, 0xf5e2b4)
PEDRA = (0xf0e4c6, 0xe3d4b2, 0xd8c9a8)

FAIXAS = (0xa978e8, 0xf472ad, 0xffd23f, 0xffffff, 0x8f6ad6, 0xff7a59, 0x6f9bff, 0xffa9c9)
def onda_(x, z): return z + 3.2 * sin(x * .13) + 1.3 * sin(x * .31 + 1)
def z_campo(x, z):
    h = base(x, z); a, d = polar(x, z)
    dens = sin(x * .21 + 2) * sin(z * .17) + sin((x - z) * .11)
    return .2 < h < 3.0 and d > rplato(a) + 2.5 and dens >= (.1 if z > 4 else -.9)

# vale: grade com vértices deslocados (nada reto)
PASSO = .95
xs = np.arange(-60, 60.1, PASSO); n = len(xs)
V = [[None] * n for _ in range(n)]
for i, x in enumerate(xs):
    for j, z in enumerate(xs):
        px, pz = x + U(-.28, .28), z + U(-.28, .28)
        V[i][j] = (px, base(px, pz), pz)
for i in range(n - 1):
    for j in range(n - 1):
        a, b, c, d = V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]
        for t in ((a, b, c), (a, c, d)):
            hs = [p[1] for p in t]; m = sum(hs) / 3
            if max(hs) < -3.5: continue
            if all(polar(p[0], p[2])[1] < rplato(polar(p[0], p[2])[0]) - .5 for p in t): continue   # sob o platô
            mx, mz = sum(p[0] for p in t) / 3, sum(p[2] for p in t) / 3
            k = int((sin(mx * .23) * cos(mz * .19) + 1) * 1.6 + U(0, 1.3)) % 4
            if m < -1.6: tri(*t, AREIA[k % 3])
            else:
                cg = GRAMA[k]
                if z_campo(mx, mz):                      # o chão puxa para a cor da faixa de flores (vê-se de longe)
                    fc = FAIXAS[int(floor(onda_(mx, mz) / 2.9)) % 8]; w = .06
                    cg = sum(int(((cg >> sh) & 255) * (1 - w) + ((fc >> sh) & 255) * w) << sh for sh in (16, 8, 0))
                tri(*t, cg, 5)

# platô: anéis até a borda orgânica
NS = 120
def noplato(i, f):
    a = -pi + i * 2 * pi / NS; r = rplato(a) * f
    return (PC[0] + r * cos(a), 9.0, PC[1] + r * sin(a))
AN = [0, .08, .17, .27, .37, .47, .57, .66, .74, .82, .89, .95, 1.0]
for f0, f1 in zip(AN, AN[1:]):
    for i in range(NS):
        cor = GRAMA[int((sin(i * .41 + f1 * 9) + 1) * 1.6 + U(0, 1.4)) % 4]
        if f0 == 0: tri(noplato(i, 0), noplato(i, f1), noplato(i + 1, f1), cor, 5)
        else: quad(noplato(i, f0), noplato(i, f1), noplato(i + 1, f1), noplato(i + 1, f0), cor, 5)

# penhasco em camadas: saliências, prateleiras com capim, hera pendurada
NC, NL = 190, 11
RUIDO = rng.uniform(-1, 1, (NC, NL))
def penhasco(i, l):
    a = -pi + (i % NC) * 2 * pi / NC; k = longe_escada(a); t = l / (NL - 1)
    r = rplato(a) + .05 + (.15 + 1.9 * k) * t ** .8
    if l:
        r += (.12 + .55 * k) * RUIDO[i % NC, l] + k * (.45 if l in (3, 7) else 0) + k * .35 * sin(a * 23 + l * .7)
    r2 = rplato(a) + 2.2
    y0 = base(PC[0] + r2 * cos(a), PC[1] + r2 * sin(a)) - .5
    y = 9.0 + (y0 - 9.0) * t + (.3 * RUIDO[i % NC, (l * 3) % NL] if 0 < l < NL - 1 else 0)
    return (PC[0] + r * cos(a), y, PC[1] + r * sin(a))
for i in range(NC):
    for l in range(NL - 1):
        a, b, c, d = penhasco(i, l), penhasco(i + 1, l), penhasco(i + 1, l + 1), penhasco(i, l + 1)
        band = ESTRATO[(l + (1 if RUIDO[i, l] > .55 else 0)) % 8]
        tri(a, b, c, band, 28); tri(a, c, d, ESTRATO[(l + (1 if RUIDO[i, l] < -.5 else 0)) % 8], 28)
    a0 = -pi + i * 2 * pi / NC; a1 = a0 + 2 * pi / NC
    def lab(a, dr, y): r = rplato(a) + dr; return (PC[0] + r * cos(a), y, PC[1] + r * sin(a))
    if not (A0 - .02 < a0 < A0 + .16):
        quad(lab(a0, -.25, 9.04), lab(a1, -.25, 9.04), lab(a1, .28, 8.82), lab(a0, .28, 8.82), GRAMA[i % 4], 5)   # beiral de grama
        h = U(.15, .75)
        tri(lab(a0, .27, 8.84), lab(a1, .27, 8.84), lab((a0 + a1) / 2, .36, 8.84 - h), (0x5f9c48, 0x4f8f3c)[i % 2], 10)
    if longe_escada(a0) > .6:
        miudo(True)
        for l in (3, 7):                                   # capim nas prateleiras
            p = penhasco(i, l)
            if RUIDO[i, l] > -.3: blob(p[0], p[1] + .05, p[2], U(.18, .42), (0x5f9c48, 0x6fb04a, 0x4f8f3c), 10, .6, .4)
        if i % 5 == 0:                                     # hera
            for q in range(int(rng.integers(5, 15))):
                p = lab(a0 + U(-.012, .012), .45 + q * .09, 8.7 - q * .34)
                blob(*p, .2 - q * .006, (0x4f9a3c, 0x3d8433, 0x62ab46) if i % 10 else (0x4f9a3c, 0xb58cec), 10)
        miudo(False)
for i in range(150):                                       # pedras caídas no pé do penhasco
    a = U(-pi, pi)
    if longe_escada(a) < .9: continue
    r = rplato(a) + U(2.0, 2.9); x, z = PC[0] + r * cos(a), PC[1] + r * sin(a)
    blob(x, base(x, z) - .1, z, U(.25, .85), ROCHA, 28, U(.5, .9), .4)
# praia: rochas, conchas
for i in range(150):
    a = i * 2 * pi / 150 + U(-.01, .01); r = costa(a) * U(.94, 1.01)
    x, z = r * cos(a), r * sin(a)
    if abs(x - 1.0) < 3.5 and z < -36: continue
    if i % 3 == 0: blob(x, MAR + .2, z, U(.5, 1.7), ROCHA, 28, .75, .4)
    miudo(True)
    for q in range(5):
        rr = costa(a) * U(.88, .92); aa = a + U(-.02, .02); px, pz = rr * cos(aa), rr * sin(aa); py = base(px, pz) + .04
        tri((px, py, pz), (px + .17, py, pz + .05), (px + .06, py + .02, pz + .16), (0xfff3e0, 0xf7b7a3, 0xffffff)[q % 3])
    miudo(False)

# ---------------------------------------------------------------- escadaria, alvenaria com arcos e corrimão
def arco(a, r, y): return (PC[0] + r * cos(a), y, PC[1] + r * sin(a))
def abaixo(a, r): p = arco(a, r, 0); return min(base(p[0], p[2]) - .35, 9)
for k in range(N_DEG):
    a, b = A0 + (A1 - A0) * k / N_DEG, A0 + (A1 - A0) * (k + 1) / N_DEG; y = 9.0 - k * .2
    quad(arco(a, RS - 1.15, y), arco(a, RS + 1.15, y), arco(b, RS + 1.15, y), arco(b, RS - 1.15, y), PEDRA[k % 2], 28)
    quad(arco(a, RS - 1.15, y + .2), arco(a, RS + 1.15, y + .2), arco(a, RS + 1.15, y), arco(a, RS - 1.15, y), PEDRA[2], 28)
    am = (a + b) / 2; x, _, z = arco(am, RS + 1.3, 0)
    rev(x, y, z, [(.09, 0), (.15, .25), (.07, .55), (.1, .8)], PEDRA[0], 28, 6)
    quad(arco(a, RS + 1.18, y + .8), arco(a, RS + 1.45, y + .8), arco(b, RS + 1.45, y + .6), arco(b, RS + 1.18, y + .6), PEDRA[1], 28)
    if k % 7 == 0:
        box(x, y, z, .45, 1.25, .45, PEDRA[2], 28, am); blob(x, y + 1.5, z, .2, (0xffe09a,), 255, 1.3, 0)
        rev(x, y + 1.72, z, [(.3, 0), (.02, .28)], 0x6b4a6e, 0, 8)

for k in range(N_DEG):                                  # base de alvenaria sob a escada
    a, b = A0 + (A1 - A0) * k / N_DEG, A0 + (A1 - A0) * (k + 1) / N_DEG; y = 9.0 - k * .2 + .05
    ba, bb = abaixo(a, RS + 1.2), abaixo(b, RS + 1.2)
    nf = max(1, int((y - ba) / .55))
    for f in range(nf):
        t0, t1 = f / nf, (f + 1) / nf
        quad(arco(a, RS + 1.2, y + (ba - y) * t0), arco(b, RS + 1.2, y + (bb - y) * t0),
             arco(b, RS + 1.2, y + (bb - y) * t1), arco(a, RS + 1.2, y + (ba - y) * t1), (0xc9b99c, 0xbcab8f, 0xd2c3a6)[(k // 2 + f) % 3], 28)
    quad(arco(a, RS + 1.3, y - .22), arco(b, RS + 1.3, y - .22), arco(b, RS + 1.3, y - .38), arco(a, RS + 1.3, y - .38), PEDRA[0], 28)
for k in range(2, N_DEG - 8, 5):                        # arcos (nichos escuros com hera)
    a, b = A0 + (A1 - A0) * k / N_DEG, A0 + (A1 - A0) * (k + 3.4) / N_DEG
    am, meia = (a + b) / 2, (b - a) / 2
    pe = abaixo(am, RS + 1.2); topo_ = 9.0 - (k + 4) * .2 - .55
    if topo_ - pe < 1.6: continue
    raio = meia * (RS + 1.2); mola = max(pe + .4, topo_ - raio)
    for i in range(10):
        p, q = pi * i / 10, pi * (i + 1) / 10
        u0, u1 = am - meia * cos(p), am - meia * cos(q)
        v0, v1 = mola + (topo_ - mola) * sin(p), mola + (topo_ - mola) * sin(q)
        quad(arco(u0, RS + 1.23, pe), arco(u1, RS + 1.23, pe), arco(u1, RS + 1.23, v1), arco(u0, RS + 1.23, v0), 0x4d4048)
        tubo(arco(u0, RS + 1.26, v0), arco(u1, RS + 1.26, v1), .1, .1, PEDRA[0], 5)
    for s in (a, b): tubo(arco(s, RS + 1.26, pe), arco(s, RS + 1.26, mola), .12, .12, PEDRA[1], 5)
    p = arco(am, RS + 1.3, mola - .1); box(p[0], p[1], p[2], .2, .34, .2, 0xffd36e, 255, am)
# ---------------------------------------------------------------- mansão
PAREDE, TRIM, MAD, VIDRO, TELHA = 0xf7ead2, 0xfffaf0, 0x7a4a34, 0xffd98a, (0x8e3f5a, 0x7c344e, 0x9d4b64)
HX, HZ, B = -7.0, 17.0, 9.0
def janela(x, y, z, nx, nz, larg=1.0, alt=1.5, flores=True):
    ang = atan2(nx, -nz) if True else 0
    tx, tz = -nz, nx                                  # direção ao longo da parede
    def P(u, v, f): return (x + tx * u + nx * f, y + v, z + tz * u + nz * f)
    def placa(u0, u1, v0, v1, f, cor, mat=0): quad(P(u0, v0, f), P(u1, v0, f), P(u1, v1, f), P(u0, v1, f), cor, mat)
    w = larg / 2
    placa(-w - .12, w + .12, -.12, alt + .12, .04, TRIM); placa(-w, w, 0, alt, .06, VIDRO, 255)

    placa(-.04, .04, 0, alt, .08, TRIM); placa(-w, w, alt * .55, alt * .55 + .07, .08, TRIM)
    for i in range(6):                                # arco em cima
        a, b = pi * i / 6, pi * (i + 1) / 6
        tri(P(0, alt, .06), P(w * cos(a), alt + w * .7 * sin(a), .06), P(w * cos(b), alt + w * .7 * sin(b), .06), VIDRO, 255)
        quad(P(w * cos(a), alt + w * .7 * sin(a), .1), P(w * cos(b), alt + w * .7 * sin(b), .1),
             P((w + .14) * cos(b), alt + (w * .7 + .14) * sin(b), .1), P((w + .14) * cos(a), alt + (w * .7 + .14) * sin(a), .1), TRIM)
    for s in (-1, 1):                                 # venezianas
        placa(s * (w + .14), s * (w + .5), 0, alt, .09, 0x3f7f86)
        for q in range(5): placa(s * (w + .18), s * (w + .46), .14 + q * .27, .2 + q * .27, .11, 0x5aa0a4)
    if flores:
        px, _, pz = P(0, 0, .22); box(px, y - .38, pz, larg + .2, .24, .26, MAD, 0, atan2(tz, tx))
        for q in range(9):
            fx, _, fz = P(-w + q * larg / 8, 0, .24)
            blob(fx, y - .08 + U(-.03, .06), fz, .11, ((0xf48fb1,), (0xc39bf0,), (0x5f9c48,))[q % 3])
def telhado(x, y, z, sx, sz, h, eixo='x', fiadas=7):
    def P(u, v, w): return (x + u, y + v, z + w) if eixo == 'x' else (x + w, y + v, z + u)
    comp, meia = (sx, sz / 2) if eixo == 'x' else (sz, sx / 2)
    for s in (-1, 1):
        for k in range(fiadas):                       # telhas em fiadas, levemente curvas na beira
            t0, t1 = k / fiadas, (k + 1) / fiadas
            w0, w1 = s * (meia + .55) * (1 - t0), s * (meia + .55) * (1 - t1)
            v0, v1 = h * t0 ** 1.18 + .07, h * t1 ** 1.18
            for q in range(int(comp) + 1):
                u0, u1 = -comp / 2 - .4 + q * (comp + .8) / (int(comp) + 1), -comp / 2 - .4 + (q + 1) * (comp + .8) / (int(comp) + 1)
                quad(P(u0, v0, w0), P(u1, v0, w0), P(u1, v1, w1), P(u0, v1, w1), TELHA[(k + q) % 3])
                quad(P(u0, v1, w1), P(u1, v1, w1), P(u1, v1 + .085, w1), P(u0, v1 + .085, w1), 0x6b2c45)
    for u in (-comp / 2, comp / 2):
        tri(P(u, 0, -meia), P(u, 0, meia), P(u, h * .93, 0), PAREDE)
        for s in (-1, 1):
            tubo(P(u * 1.06, .05, s * (meia + .5)), P(u * 1.06, h + .05, 0), .11, .11, TRIM, 5)
        rev(*P(u * 1.06, h, 0), [(.1, 0), (.18, .25), (.02, .8)], 0xe6bd62, 0, 6)
    tubo(P(-comp / 2 - .45, h + .02, 0), P(comp / 2 + .45, h + .02, 0), .13, .13, 0x5e2a3e, 6)
# embasamento de pedra

box(HX, B - .2, HZ, 19, 1.0, 10.4, 0xc9b99c, 28)
for k in range(4): box(HX, B, HZ - 5.2 - .3 - (3 - k) * .4, 3.6 + (3 - k) * .4, .2 * (k + 1), .45, PEDRA[k % 2], 28)
y0 = B + .8
box(HX, y0, HZ, 10, 6.4, 7.4, PAREDE)                 # corpo central
for yy in (y0, y0 + 3.1, y0 + 6.25): box(HX, yy, HZ, 10.3, .22, 7.7, TRIM)
for sx in (-1, 1):
    for sz in (-1, 1): box(HX + sx * 5, y0, HZ + sz * 3.7, .42, 6.4, .42, TRIM)
    wx = HX + sx * 7.1
    box(wx, y0, HZ + .4, 4.4, 4.2, 6.2, PAREDE); box(wx, y0 + 4.1, HZ + .4, 4.7, .22, 6.5, TRIM)
    box(wx, y0, HZ + .4, 4.55, .9, 6.35, 0xb9a78b, 28)
    telhado(wx, y0 + 4.3, HZ + .4, 4.4, 6.2, 3.1, 'z')
    for dx in (-1.05, 1.05): janela(wx + dx, y0 + 1.2, HZ - 2.7, 0, -1, .9)
    janela(wx, y0 + 4.55, HZ - 2.7, 0, -1, .8, .9, False)
    for dz in (-1.2, 1.8):
        janela(wx + sx * 2.2, y0 + 1.2, HZ + dz, sx, 0, .9)
telhado(HX, y0 + 6.45, HZ, 10, 7.4, 4.2, 'x', 9)
for dx in (-3.3, 0, 3.3): janela(HX + dx, y0 + 4.1, HZ - 3.7, 0, -1, 1.1, 1.4, dx != 0)
for dx in (-3.4, 3.4): janela(HX + dx, y0 + .9, HZ - 3.7, 0, -1, 1.1, 1.5)
for dx in (-3, 0, 3): janela(HX + dx, y0 + 4.1, HZ + 3.7, 0, 1, 1.0); janela(HX + dx, y0 + .9, HZ + 3.7, 0, 1, 1.0)
box(HX, y0 + 6.6, HZ - 2.9, 3.0, 2.0, 2.4, PAREDE); telhado(HX, y0 + 8.6, HZ - 2.9, 3.0, 2.6, 1.8, 'z', 5)
janela(HX, y0 + 7.0, HZ - 4.1, 0, -1, 1.0, 1.0, False)
for dx in (-3.8, 3.9):                                # chaminés
    box(HX + dx, y0 + 7, HZ + 1.2, 1.0, 4.4, 1.0, 0xa9675a, 28); box(HX + dx, y0 + 11.3, HZ + 1.2, 1.3, .3, 1.3, PEDRA[1], 28)
    for q in (-.25, .25): rev(HX + dx + q, y0 + 11.6, HZ + 1.2, [(.16, 0), (.13, .5)], 0x8a4a3e, 0, 7)
for i in range(7):                                    # porta dupla em arco
    a, b = pi * i / 7, pi * (i + 1) / 7
    tri((HX, y0 + 2.2, HZ - 3.76), (HX + 1.1 * cos(a), y0 + 2.2 + .9 * sin(a), HZ - 3.76), (HX + 1.1 * cos(b), y0 + 2.2 + .9 * sin(b), HZ - 3.76), VIDRO, 255)
    tubo((HX + 1.2 * cos(a), y0 + 2.2 + 1.0 * sin(a), HZ - 3.8), (HX + 1.2 * cos(b), y0 + 2.2 + 1.0 * sin(b), HZ - 3.8), .12, .12, TRIM, 5)
for s in (-1, 1):
    box(HX + s * .55, y0, HZ - 3.75, 1.06, 2.2, .1, MAD)
    for yy in (.25, 1.25): box(HX + s * .55, y0 + yy, HZ - 3.82, .7, .75, .05, 0x95603f)
    blob(HX + s * .14, y0 + 1.1, HZ - 3.9, .09, (0xe6bd62,))

    box(HX + s * 1.45, y0 + 1.7, HZ - 3.9, .22, .36, .22, 0xffd36e, 255)
# varanda com colunas, arcos e sacada em cima
COL = (-4.7, -2.35, 2.35, 4.7)
for dx in COL:
    rev(HX + dx, y0, HZ - 5.0, [(.3, 0), (.3, .18), (.17, .3), (.14, 2.45), (.27, 2.6), (.3, 2.72)], TRIM, 0, 10)
for a, b in zip(COL, COL[1:]):
    m, r = HX + (a + b) / 2, (b - a) / 2 - .15
    for i in range(8):
        p, q = pi * i / 8, pi * (i + 1) / 8
        tubo((m + r * cos(p), y0 + 2.3 + .55 * sin(p), HZ - 5.0), (m + r * cos(q), y0 + 2.3 + .55 * sin(q), HZ - 5.0), .09, .09, TRIM, 5)
box(HX, y0 + 2.85, HZ - 4.45, 10.2, .28, 1.6, TRIM)
box(HX, y0 + 3.95, HZ - 5.15, 10.2, .12, .18, MAD)
for i in range(31):
    rev(HX - 5 + i / 3, y0 + 3.13, HZ - 5.15, [(.05, 0), (.1, .25), (.04, .6), (.06, .82)], TRIM, 0, 6)
# torre redonda com pináculo
TX, TZ = HX + 9.4, HZ - 2.4
rev(TX, B - .2, TZ, [(2.75, 0), (2.7, 1.0), (2.35, 1.1), (2.35, 8.6), (2.6, 8.75), (2.6, 9.1), (2.4, 9.2)], PAREDE, 0, 16)
for yy in (3.9, 6.8): rev(TX, B + yy, TZ, [(2.36, 0), (2.55, .1), (2.36, .25)], TRIM, 0, 16)
for k in range(9):
    r0, r1 = 3.0 * (1 - k / 9) ** 1.25 + .04, 3.0 * (1 - (k + 1) / 9) ** 1.25 + .03
    rev(TX, B + 9.0 + k * .58, TZ, [(r0, 0), (r1, .62)], TELHA[k % 3], 0, 16)
rev(TX, B + 14.2, TZ, [(.08, 0), (.3, .35), (.06, .6), (.02, 1.9)], 0xe6bd62, 0, 8)
tri((TX, B + 16.0, TZ), (TX + 1.3, B + 15.75, TZ), (TX, B + 15.45, TZ), 0x5ad0d8)
for yy in (1.7, 4.6, 7.2):
    for a in (-pi / 2, -.45, -2.7):
        janela(TX + 2.34 * cos(a), B + yy, TZ + 2.34 * sin(a), cos(a), sin(a), .75, 1.1, yy > 2 and yy < 5)
for i in range(520):                                  # hera e glicínias subindo pela fachada
    a = U(1.9, 4.4); yy = U(0, 1) ** 1.7 * 6.5
    blob(TX + 2.42 * cos(a), B + yy + .6 * sin(a * 3), TZ + 2.42 * sin(a), U(.09, .2), (0x4f9a3c, 0x3d8433) if i % 6 else (0xb58cec,))

# cantos de pedra, cornija, vasos e trepadeira de rosas na mansão
for sx in (-1, 1):
    for i in range(16):
        w = .62 if i % 2 else .42
        box(HX + sx * (5.02 - w / 2 + .05), y0 + .05 + i * .39, HZ - 3.73, w, .34, .1, 0xe0d0b0, 28)
for i in range(34):
    x = HX - 4.9 + i * .297
    box(x, y0 + 6.05, HZ - 3.82, .14, .2, .2, TRIM)
for sx in (-1, 1):
    for dz in (-1, 1):
        x = HX + sx * 2.35; z = HZ - 5.9 - (dz > 0) * .75
    rev(HX + sx * 2.45, B, HZ - 6.35, [(.28, 0), (.2, .25), (.42, .7), (.46, .8)], 0xc98a6a, 28, 9)
    for k in range(3): blob(HX + sx * 2.45, B + 1.05 + k * .42, HZ - 6.35, .46 - k * .12, (0x3f7d34, 0x4f9a3c), 10, 1.0, .1)
for i in range(420):                                   # rosas na ala direita
    x = HX + 9.25 - U(0, 1) ** 1.6 * 2.2 - .05 * sin(i); yy = U(0, 1) ** 1.3 * 3.6
    blob(x, y0 + yy, HZ - 2.82, U(.07, .14), (0x4f9a3c, 0x3d8433) if i % 4 else (0xef5f7e, 0xff8fa8), 10)
for sx in (-1, 1):
    for i in range(16):
        w = .62 if i % 2 else .42
        box(HX + sx * (5.02 - w / 2 + .05), y0 + .05 + i * .39, HZ + 3.73, w, .34, .1, 0xe0d0b0, 28)
for i in range(34): box(HX - 4.9 + i * .297, y0 + 6.05, HZ + 3.82, .14, .2, .2, TRIM)
box(HX, y0 + 3.05, HZ + 3.76, 9.6, .14, .12, TRIM)
for s_ in (-1, 1): box(HX + s_ * .42, y0, HZ + 3.77, .8, 2.3, .08, 0x3f7f86); blob(HX + s_ * .12, y0 + 1.1, HZ + 3.86, .07, (0xe6bd62,), 255, 1.0, 0)
for i in range(12):                                    # toldo listrado
    x0_, x1_ = HX - 1.5 + i * .25, HX - 1.25 + i * .25
    quad((x0_, y0 + 2.9, HZ + 3.75), (x1_, y0 + 2.9, HZ + 3.75), (x1_, y0 + 2.45, HZ + 4.9), (x0_, y0 + 2.45, HZ + 4.9), (0xfff6e8, 0xd9667f)[i % 2])
for dx in (-3.4, 3.4):                                  # mesinhas com guarda-sol
    rev(HX + dx, y0, HZ + 4.5, [(.3, 0), (.05, .06), (.05, .72), (.6, .76), (.6, .82), (0, .83)], TRIM, 0, 12)
    tubo((HX + dx, y0 + .8, HZ + 4.5), (HX + dx, y0 + 2.3, HZ + 4.5), .03, .03, 0x7a4a34, 5)
    for i in range(10):
        a, b = i * pi / 5, (i + 1) * pi / 5
        tri((HX + dx, y0 + 2.45, HZ + 4.5), (HX + dx + .95 * cos(a), y0 + 2.05, HZ + 4.5 + .95 * sin(a)), (HX + dx + .95 * cos(b), y0 + 2.05, HZ + 4.5 + .95 * sin(b)), (0xfff6e8, 0x5aa9b0)[i % 2])
for i in range(520):                                    # hera nos fundos
    x = HX - 5.0 + abs(rng.normal(0, .8)); yy = U(0, 1) ** 1.4 * 5.5
    blob(x, y0 + yy, HZ + 3.78, U(.07, .15), (0x4f9a3c, 0x3d8433) if i % 5 else (0xb58cec,), 10)

# cata-vento na lucarna
tubo((HX, y0 + 10.4, HZ - 4.0), (HX, y0 + 11.6, HZ - 4.0), .04, .03, 0x6b4a6e, 5)
tri((HX, y0 + 11.5, HZ - 4.0), (HX + .7, y0 + 11.35, HZ - 4.0), (HX, y0 + 11.2, HZ - 4.0), 0xe6bd62, 10)

# ---------------------------------------------------------------- balaustrada na beira do platô, arcos de rosas no alto da escada
def na_entrada(a): return A0 - .03 < a < A0 + .17
NB = 150
for i in range(NB):
    a, b = -pi + i * 2 * pi / NB, -pi + (i + 1) * 2 * pi / NB
    if na_entrada(a) or na_entrada(b): continue
    def lb(a, y): r = rplato(a) - .35; return (PC[0] + r * cos(a), y, PC[1] + r * sin(a))
    rev(*lb(a, 9.0), [(.14, 0), (.07, .15), (.13, .38), (.06, .62), (.1, .72)], PEDRA[0], 28, 6)
    tubo(lb(a, 9.76), lb(b, 9.76), .08, .08, PEDRA[1], 5)
    if i % 10 == 0:
        box(*lb(a, 9.0), .36, .95, .36, PEDRA[2], 28, a); blob(*lb(a, 10.12), .17, (0xffe09a,), 255, 1.2, 0)
def arco_de_rosas(a):
    r0, r1 = RS - 1.1, RS + 1.1; y = degrau_y(a)
    for r in (r0, r1):
        p = arco(a, r, y); rev(*p, [(.2, 0), (.11, .2), (.09, 2.3), (.16, 2.45)], TRIM, 0, 8)
    ant = arco(a, r0, y + 2.4)
    for i in range(1, 13):
        u = pi * i / 12; q = arco(a, RS - 1.1 * cos(u), y + 2.4 + .95 * sin(u))
        tubo(ant, q, .07, .07, TRIM, 5); ant = q
        for k in range(9):
            blob(q[0] + U(-.2, .2), q[1] + U(-.15, .2), q[2] + U(-.2, .2), U(.08, .16),
                 (0x4f9a3c, 0x3d8433) if k % 3 else (0xff8fa8, 0xef5f7e, 0xffffff), 10)
arco_de_rosas(A0 + .03); arco_de_rosas(A0 + .16)
# ---------------------------------------------------------------- jardins, caminhos, árvores
def spline(pts, n=14):

    P = [np.array(p, float) for p in [pts[0]] + pts + [pts[-1]]]; out = []
    for i in range(1, len(P) - 2):
        for k in range(n):
            t = k / n; a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out
pe = arco(A1 + .04, RS, 0); topo = arco(A0 - .03, RS - .6, 0)
CAMINHOS = [spline([(HX, HZ - 7.4), (-6, 4), (-13, -2), (-12, -6), (topo[0], topo[2])]),
            spline([(pe[0], pe[2]), (19, 3), (20, -8), (10, -15), (-3, -20), (-4, -30), (1, -38)]),
            spline([(10, -15), (-10, -12), (-24, -14)])]
ocupado = []
for c in CAMINHOS:
    ant = c[0]
    for p in c:
        if np.hypot(*(p - ant)) < .62: continue
        d = p - ant; ang = atan2(d[1], d[0]); ant = p
        for s in (-.55, .05, .6):
            x, z = p[0] - sin(ang) * (s + U(-.1, .1)), p[1] + cos(ang) * (s + U(-.1, .1))
            y = chao(x, z)
            if na_escada(x, z) is None and y > -1.6:
                rev(x, y - .12, z, [(U(.34, .44), 0), (U(.28, .36), .19), (0, .2)], PEDRA[int(rng.integers(3))], 28, int(rng.integers(5, 8)))
        ocupado.append((p[0], p[1]))
OC = np.array(ocupado)
def livre(x, z, f=1.3):
    if (OC[:, 0] - x).__pow__(2).__add__((OC[:, 1] - z) ** 2).min() < f * f: return False
    if -18 < x - (HX + 8) < 5 and 9.5 < z < 23.5: return False
    a, d = polar(x, z)
    return not (A0 - .12 < a < A1 + .12 and abs(d - RS) < 1.7)
# flores em manchas de cor
CORES = (0xf48fb1, 0xc39bf0, 0xffffff, 0xffd45e, 0x8fb4ff, 0xff8a6a)
def flor(x, y, z, cor, h):
    tri((x - .04, y, z), (x + .04, y, z), (x, y + h, z), 0x3f7533)
    for k in range(5):

        a = k * 1.2566 + x
        tri((x, y + h, z), (x + .15 * cos(a - .4), y + h + .05, z + .15 * sin(a - .4)), (x + .15 * cos(a + .4), y + h + .05, z + .15 * sin(a + .4)), cor)
    tri((x - .04, y + h + .03, z - .02), (x + .04, y + h + .03, z - .02), (x, y + h + .03, z + .05), 0xffe27a)
    tri((x, y + .02, z), (x + .2, y + h * .4, z + .05), (x + .08, y + h * .15, z - .08), 0x5f9c48)

# ---------------------------------------------------------------- campo de flores em faixas onduladas
OBST = [(-28, -22, 2.2), (-24, -14, 3.6), (-6.0, 3.0, 2.6)]
ARV = ((26, 10, 1.25), (29, -2, 1.0), (24, -16, 1.15), (14, -6, .95), (8, -28, 1.2), (-16, -24, 1.35), (-28, -8, 1.1),
       (-32, 8, 1.2), (-27, 26, 1.0), (30, 22, .95), (15, -27, .9), (-10, -33, 1.0), (13, -10, .8), (-20, -36, .9),
       (-22, 16, 1.3), (10, 24, 1.1), (-20, 4, .9), (-14, 27, .85))
def em_vale(x, z):
    a, d = polar(x, z); h = base(x, z)
    if not (.2 < h < 3.0): return False
    if d < rplato(a) + 2.5: return False
    if hypot(x + 32.6, z - 23) < 3.6: return False      # lago da cascata
    return True
miudo(True)
_n = 0
for gx in np.arange(-46, 46, .53):
    for gz in np.arange(-46, 46, .53):
        x, z = gx + U(-.25, .25), gz + U(-.25, .25)
        if not em_vale(x, z): continue
        onda = onda_(x, z)
        dens = sin(x * .21 + 2) * sin(z * .17) + sin((x - z) * .11)
        if z > 4 and dens < .1: continue                 # atrás da casa o campo é mais ralo
        if dens < -.9 or not livre(x, z, .95): continue
        if any(hypot(x - ox, z - oz) < r for ox, oz, r in OBST): continue
        k = int(floor(onda / 2.9)) % 8; cor = FAIXAS[k]; y = base(x, z) - .02
        h = U(.24, .42); g = U(0, 6.28); co, si = cos(g), sin(g)
        _n += 1
        if _n % 2 == 0:
            miudo(False); yt = y + h * (1.3 if k in (0, 4) else 1.0) + .02
            tri((x - .27 * co, yt, z - .27 * si), (x + .27 * co, yt, z + .27 * si), (x - .25 * si, yt + .04, z + .25 * co), cor, 36)
            miudo(True)
        if k in (0, 4):                                  # lavanda: espigas
            h *= 1.35
            tri((x - .025, y, z), (x + .025, y, z), (x, y + h, z), 0x5f8a4a, (5, 5, 36))
            for q, c2 in ((0, cor), (1, 0xc9a6f2)):
                yy = y + h - .06 + q * .11
                tri((x - .07 * co, yy, z - .07 * si), (x + .07 * co, yy, z + .07 * si), (x, yy + .17, z), c2, 36)
                tri((x - .07 * si, yy + .05, z + .07 * co), (x + .07 * si, yy + .05, z - .07 * co), (x, yy - .07, z), c2, 36)
        else:
            tri((x - .025, y, z), (x + .025, y, z), (x, y + h, z), 0x4c8a3a, (5, 5, 36))
            r = U(.1, .15); t = y + h
            p = [(x + r * cos(g + i * 1.571), t + .05 + .02 * (i % 2), z + r * sin(g + i * 1.571)) for i in range(4)]
            tri((x, t, z), p[0], p[1], cor, 36); tri((x, t, z), p[2], p[3], cor, 36)
            tri((x, t, z), p[1], p[2], cor if k != 3 else 0xfff3c4, 36)
            tri((x - .045, t + .065, z - .03), (x + .045, t + .065, z - .03), (x, t + .065, z + .05), 0xffe27a if k != 2 else 0xe87722, 36)
# capim em tufos
for i in range(5200):
    a = U(-pi, pi); r = sqrt(U(0, 1)) * costa(a) * .9
    x, z = r * cos(a), r * sin(a)
    if i % 5 == 0:
        a2 = U(-pi, pi); r2 = sqrt(U(0, 1)) * (rplato(a2) - .8); x, z = PC[0] + r2 * cos(a2), PC[1] + r2 * sin(a2); y = 9.0
        if -17 < x - HX < 13 and -6 < z - HZ < 8: continue
    else:
        if not em_vale(x, z): continue
        y = base(x, z)
    if not livre(x, z, .8): continue
    for q in range(3):
        g = U(0, 6.28)
        tri((x - .06 * cos(g), y - .02, z - .06 * sin(g)), (x + .06 * cos(g), y - .02, z + .06 * sin(g)),
            (x + U(-.2, .2), y + U(.18, .36), z + U(-.2, .2)), GRAMA[(i + q) % 4], (5, 5, 36))
# flores maiores no jardim do alto e à beira dos caminhos
CORES = (0xf48fb1, 0xc39bf0, 0xffffff, 0xffd45e, 0x8fb4ff, 0xff8a6a)
for m in range(46):
    while True:
        a = U(-pi, pi); r = sqrt(U(0, 1)) * (rplato(a) - 1.0); cx, cz = PC[0] + r * cos(a), PC[1] + r * sin(a)
        if not (-12 < cx - HX < 13 and -6 < cz - HZ < 8): break
    for q in range(14):
        x, z = cx + U(-1.2, 1.2), cz + U(-1.2, 1.2)
        a2, d2 = polar(x, z)
        if d2 < rplato(a2) - .7 and livre(x, z, .9) and hypot(x + 6, z - 3) > 2.6: flor(x, 9.0, z, CORES[m % 6] if q % 6 else 0xffffff, U(.18, .4))
miudo(False)
for i in range(130):                                    # moitas
    a = U(-pi, pi); r = sqrt(U(0, 1)) * costa(a) * .86; x, z = r * cos(a), r * sin(a)
    if not em_vale(x, z) or not livre(x, z, 1.5): continue
    y = base(x, z)
    blob(x, y + .2, z, U(.35, .65), (0x4f8f3c, 0x61a648), 10, .75)
    miudo(True)
    for q in range(9):
        g = U(0, 6.28); blob(x + .45 * cos(g), y + U(.3, .65), z + .45 * sin(g), .08, ((0xffffff,), (0xf7a8c6,), (0x8fb4ff,))[i % 3], 36)
    miudo(False)

# ---------------------------------------------------------------- árvores
TRONCOS = []          # (x, z, raio, altura que bloqueia)
def cerejeira(x, z, s):
    y = base(x, z) if polar(x, z)[1] > rplato(polar(x, z)[0]) else 9.0
    y -= .1
    tronco = (x + U(-.4, .4) * s, y + 2.1 * s, z + U(-.4, .4) * s)
    meio = (x + U(-.3, .3), y + 1.1 * s, z + U(-.3, .3))
    tubo((x, y, z), meio, .34 * s, .24 * s, 0x6e4636); tubo(meio, tronco, .24 * s, .17 * s, 0x7a4f3c)
    for k in range(5): tubo((x, y + .25, z), (x + .7 * s * cos(k * 1.3), y, z + .7 * s * sin(k * 1.3)), .14 * s, .03, 0x6e4636, 5)
    cor = ((0xf7a8c6, 0xf08fb5, 0xfcc3d8), (0xc9a6f2, 0xb690ea, 0xdcc4fa), (0xfde0ea, 0xf9c9da, 0xffffff))[int(rng.integers(3))]
    for k in range(5):
        a = k * 1.256 + U(-.4, .4)
        p = (tronco[0] + 1.5 * s * cos(a), tronco[1] + U(.4, 1.3) * s, tronco[2] + 1.5 * s * sin(a))
        tubo(tronco, p, .13 * s, .05 * s, 0x6e4636, 5)
        for q in range(5): blob(p[0] + U(-.7, .7) * s, p[1] + U(-.3, .7) * s, p[2] + U(-.7, .7) * s, U(.5, .82) * s, cor, 10, .8, .3)
    for q in range(6): blob(tronco[0] + U(-.8, .8) * s, tronco[1] + U(1.0, 2.0) * s, tronco[2] + U(-.8, .8) * s, U(.65, .95) * s, cor, 10, .85, .3)
    miudo(True)
    for q in range(60):                                  # pétalas no chão
        px, pz = x + U(-2.8, 2.8) * s, z + U(-2.8, 2.8) * s
        py = (y + .1 if y > 8 else base(px, pz)) + .04
        tri((px, py, pz), (px + .13, py, pz + .03), (px + .05, py, pz + .11), cor[q % 3])
    for q in range(16):                                  # pétalas caindo (animadas)
        px, pz = x + U(-2.0, 2.0) * s, z + U(-2.0, 2.0) * s; py = y + 3.3 * s; fase = 100 + int(rng.integers(32))
        tri((px, py, pz), (px + .12, py + .03, pz + .02), (px + .03, py - .02, pz + .11), cor[q % 3], fase)
    miudo(False)
    TRONCOS.append((x, z, .42 * s, 3.0))
for x, z, s in ARV: cerejeira(x, z, s)
cerejeira(7, 2, .8)
def salgueiro(x, z):
    y = base(x, z); tubo((x, y - .2, z), (x + .6, y + 3.2, z), .55, .3, 0x6b4a34)
    for k in range(9):
        a = k * .698; p = (x + .6 + 2.2 * cos(a), y + 4.2 + U(-.3, .5), z + 2.2 * sin(a))
        tubo((x + .6, y + 3.0, z), p, .18, .07, 0x6b4a34, 5); blob(*p, 1.0, (0x8cc85a, 0x7dbb50), 10, .6)
        for q in range(9):
            fx, fz = p[0] + U(-.9, .9), p[2] + U(-.9, .9)
            for i in range(int(rng.integers(6, 12))):
                yy = p[1] - i * .27
                tri((fx - .09, yy, fz), (fx + .09, yy - .05, fz + .06), (fx + .03 * sin(i), yy - .36, fz), (0x9ad061, 0x7dbb50)[i % 2], 10)
    TRONCOS.append((x, z, .7, 3.0))
salgueiro(-28, -22)
def pinheiro(x, z, s):
    y = base(x, z) - .1
    rev(x, y, z, [(.3 * s, 0), (.18 * s, 1.5 * s)], 0x6e4636, 0, 7)
    for k in range(5):
        r = (1.7 - k * .3) * s; yy = y + (1.0 + k * .78) * s
        cor = (0x2f6f4a, 0x39805a, 0x2a6343)[k % 3]; g = U(0, 6)
        for i in range(10):
            a, b = g + i * pi / 5, g + (i + 1) * pi / 5
            ra, rb = r * (1 if i % 2 else .72), r * (.72 if i % 2 else 1)
            tri((x + ra * cos(a), yy, z + ra * sin(a)), (x + rb * cos(b), yy, z + rb * sin(b)), (x, yy + 1.35 * s, z), cor, 10)
    TRONCOS.append((x, z, .4 * s, 3.0))
for x, z, s in ((-2, 38, 1.2), (3, 39.5, .95), (6.5, 36.5, 1.05), (-7, 39, .9), (18, 33, 1.25), (22, 31, .9), (21, 36, 1.0),
                (-38, -6, 1.1), (-39, -1, .8), (37, -6, 1.0), (36, -11, 1.3), (-21, 35, 1.0)):
    if base(x, z) > .3: pinheiro(x, z, s)

# ---------------------------------------------------------------- fonte, gazebo, bancos e lampiões
FX, FZ = -6.0, 3.0
rev(FX, B - .1, FZ, [(2.2, 0), (2.25, .55), (1.95, .6), (1.9, .3), (.5, .3), (.3, 1.3), (1.0, 1.55), (1.05, 1.75), (.2, 1.7), (.14, 2.4), (.4, 2.55), (.06, 3.0)], PEDRA[0], 28, 20)
rev(FX, B + .42, FZ, [(1.92, 0), (.1, .02)], 0x7fe0ee, 200, 20)
for i in range(96):
    a = (i % 12) * 2 * pi / 12; t = (i // 12) / 8
    blob(FX + (1.0 + t * .8) * cos(a), B + 1.72 + .5 * t - 1.75 * t * t, FZ + (1.0 + t * .8) * sin(a), .055, (0xc8f6ff,), 200, 1.8)
GX, GZ = -24.0, -14.0; gy = base(GX, GZ)
rev(GX, gy - .5, GZ, [(3.3, 0), (3.25, .6), (0, .62)], PEDRA[1], 28, 16)
for k in range(8):
    a = k * pi / 4 + .39; x, z = GX + 2.7 * cos(a), GZ + 2.7 * sin(a)
    rev(x, gy + .1, z, [(.25, 0), (.14, .2), (.11, 2.7), (.22, 2.9)], TRIM, 0, 8); TRONCOS.append((x, z, .22, 3.0))
    b = a + pi / 4
    for i in range(6):                                   # arco rendado entre colunas
        u, v = i / 6, (i + 1) / 6
        def pa(u): return (x + (GX + 2.7 * cos(b) - x) * u, gy + 2.55 + .42 * sin(pi * u), z + (GZ + 2.7 * sin(b) - z) * u)
        tubo(pa(u), pa(v), .06, .06, TRIM, 5)
rev(GX, gy + 3.0, GZ, [(3.0, 0), (3.1, .3), (2.9, .45), (2.6, 1.2), (1.8, 1.9), (.7, 2.3), (.1, 2.5), (.3, 2.8), (.02, 3.4)], 0x5aa9b0, 0, 16)
blob(GX, gy + 2.6, GZ, .25, (0xffe09a,), 255, 1.4, 0)
def banco(x, z, ang):
    y = base(x, z) if polar(x, z)[1] > rplato(polar(x, z)[0]) else 9.0
    co, si = cos(ang), sin(ang)
    for s in (-.65, .65): box(x + s * co, y, z + s * si, .14, .42, .5, 0x4a3a52, 0, ang)
    for k in (-.17, 0, .17): box(x - k * si, y + .42, z + k * co, 1.6, .07, .14, 0xb78255, 0, ang)
    for k in (.62, .84): box(x - .26 * si, y + k, z + .26 * co, 1.6, .14, .06, 0xa9744a, 0, ang)
    for s in (-.5, 0, .5): TRONCOS.append((x + s * co, z + s * si, .32, .5))
for x, z, a in ((-12, 3, 1.57), (.5, 3, 1.57), (-19.6, -14.5, 1.57), (4, -34, 0), (17, -4, 1.0)): banco(x, z, a)
for x, z in ((-8.6, 8.2), (-3.4, 8.2), (15.5, 6.8), (18.5, -5), (12, -13.5), (-1, -22), (-2.4, -35), (-11, -13.5), (-21, -12)):
    y = base(x, z) if polar(x, z)[1] > rplato(polar(x, z)[0]) else 9.0
    rev(x, y - .1, z, [(.22, 0), (.08, .25), (.06, 2.1), (.14, 2.2)], 0x4a3a52, 0, 8)
    box(x, y + 2.1, z, .3, .34, .3, 0xffd36e, 255); rev(x, y + 2.44, z, [(.3, 0), (.02, .24)], 0x4a3a52, 0, 8)
    TRONCOS.append((x, z, .15, 2.4))

# ---------------------------------------------------------------- cascata, lago de pedras e riacho até o mar
AC = 2.75
def casc(t, s):
    k = longe_escada(AC); a = AC + s * (.04 + .022 * t)
    r = rplato(a) + .45 + (.25 + 2.3 * k) * t ** .75
    p = PC[0] + r * cos(a), PC[1] + r * sin(a)
    yb = base(*p) + .12
    return (p[0], 9.08 + (yb - 9.08) * t ** 1.15, p[1])
for k in range(30):
    t, t1 = k / 30, (k + 1) / 30
    for s in range(-4, 4):
        quad(casc(t, s / 4), casc(t, (s + 1) / 4), casc(t1, (s + 1) / 4), casc(t1, s / 4), (0x8fe4f2, 0xc4f4ff, 0x6fd0ea, 0xa6ecf7)[(s + 4 + k // 7) % 4], 200)
def disco(cx, cz, r, y, n=22):
    for i in range(n):
        a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n
        tri((cx, y, cz), (cx + r * cos(a), y, cz + r * sin(a)), (cx + r * cos(b), y, cz + r * sin(b)), 0x55c3df, 200)
# nascente no alto
r0 = rplato(AC) - 1.7; sx_, sz_ = PC[0] + r0 * cos(AC), PC[1] + r0 * sin(AC)
disco(sx_, sz_, 1.25, 9.06)
quad(casc(0, -1), casc(0, 1), (sx_ + .5 * sin(AC), 9.07, sz_ - .5 * cos(AC)), (sx_ - .5 * sin(AC), 9.07, sz_ + .5 * cos(AC)), 0x8fe4f2, 200)
for i in range(16):
    a = i * 2 * pi / 16
    if abs(atan2(sin(a - AC), cos(a - AC))) > .6: blob(sx_ + 1.4 * cos(a), 9.05, sz_ + 1.4 * sin(a), U(.18, .34), ROCHA, 28, .7, .35)
pe = casc(1, 0); LX, LZ = pe[0] + 1.2 * cos(AC), pe[2] + 1.2 * sin(AC); ly = base(LX, LZ) + .14
disco(LX, LZ, 2.7, ly)
for i in range(30):
    a = i * 2 * pi / 30; blob(LX + 2.85 * cos(a), base(LX + 2.85 * cos(a), LZ + 2.85 * sin(a)) + .1, LZ + 2.85 * sin(a), U(.22, .5), ROCHA, 28, .7, .35)
for i in range(90): blob(pe[0] + U(-1.3, 1.3), pe[1] + U(0, .45), pe[2] + U(-1.3, 1.3), U(.08, .24), (0xffffff, 0xd9fbff), 200, .7)
def riacho(u):
    a = AC - .06; fim = (costa(a) * .97 * cos(a), costa(a) * .97 * sin(a))
    x = LX + (fim[0] - LX) * u - 1.4 * sin(u * 7) * sin(u * pi); z = LZ + (fim[1] - LZ) * u + .9 * sin(u * 9) * sin(u * pi)
    return x, z
for i in range(40):
    u, v = i / 40, (i + 1) / 40
    (x0_, z0_), (x1_, z1_) = riacho(u), riacho(v)
    dx, dz = x1_ - x0_, z1_ - z0_; l = hypot(dx, dz) + 1e-6; nx, nz = -dz / l * .85, dx / l * .85
    q = [(x0_ + nx, z0_ + nz), (x0_ - nx, z0_ - nz), (x1_ - nx, z1_ - nz), (x1_ + nx, z1_ + nz)]
    quad(*[(px, max(base(px, pz) + .11, MAR + .03), pz) for px, pz in q], (0x55c3df, 0x62cbe4)[i % 2], 200)
    for s in (-1.1, 1.1):
        px, pz = x0_ + nx * s, z0_ + nz * s
        if base(px, pz) > MAR: blob(px, base(px, pz) + .05, pz, U(.14, .34), ROCHA, 28, .65, .35)
PX = 1.0
for k in range(30):
    z = -37.5 - k * .5
    box(PX + U(-.04, .04), 1.0 - min(k, 12) * .22, z, 2.4, .12, .46, (0xa9744a, 0x966440, 0xb78255)[k % 3])
    if k % 5 == 0:
        for s in (-1.25, 1.25): rev(PX + s, -4.4, z, [(.14, 0), (.12, 6.0 - min(k, 12) * .22), (0, 6.1 - min(k, 12) * .22)], 0x6e4a32, 0, 7)
for s in (-1, 1):
    pts = [(4.6, -2.75, -47.0), (5.6 , -2.45, -49.0), (4.6 + 0, -2.45, -51.6)]
    quad((4.6, MAR - .2, -47), (4.6 + s * .2, MAR + .55, -46.6), (4.6 + s * 1.05, MAR + .55, -49.2), (4.6 + s * .6, MAR - .2, -49.2), 0xd9534f)
    quad((4.6 + s * .6, MAR - .2, -49.2), (4.6 + s * 1.05, MAR + .55, -49.2), (4.6 + s * .5, MAR + .6, -51.2), (4.6 + s * .25, MAR - .2, -51), 0xc94a46)
box(4.6, MAR + .15, -49.2, 1.7, .1, .35, 0xe8cd94); tubo((4.6, MAR, -49), (4.6, MAR + 3, -49), .06, .04, 0x6e4a32)
tri((4.62, MAR + 3, -49), (4.62, MAR + .9, -49), (4.62, MAR + 1.0, -50.8), 0xfff6e8)
# barco a remo, veleiros ao longe, farol, ilhotas, borboletas e gaivotas
def barco(x, z, ang, casco, s=1.0):
    co, si = cos(ang), sin(ang)
    def P(u, v, w): return (x + (u * co - w * si) * s, MAR + v * s, z + (u * si + w * co) * s)
    for l in (-1, 1):
        quad(P(-1.3, .45, l * .6), P(.7, .45, l * .65), P(.6, -.1, l * .35), P(-1.1, -.1, l * .35), casco)
        tri(P(.7, .45, l * .65), P(1.8, .65, 0), P(.6, -.1, l * .35), casco); tri(P(.6, -.1, l * .35), P(1.8, .65, 0), P(1.4, -.1, 0), casco)
    quad(P(-1.3, .45, -.6), P(-1.3, .45, .6), P(-1.1, -.1, .35), P(-1.1, -.1, -.35), casco)
    quad(P(-1.1, .12, -.45), P(.7, .12, -.5), P(.7, .12, .5), P(-1.1, .12, .45), 0xb78255)
    for u in (-.6, .25): quad(P(u, .34, -.58), P(u + .25, .34, -.6), P(u + .25, .34, .6), P(u, .34, .58), 0xe8cd94)
barco(-2.4, -48.5, 1.4, 0x3f7f86)
for x, z, a in ((-70, -52, .6), (84, 30, 2.4), (-40, 82, 4.0), (30, -88, 1.0)):
    barco(x, z, a, 0xf7ead2, 1.7)
    tubo((x, MAR, z), (x, MAR + 6.2, z), .1, .07, 0x6e4a32, 5)
    for s, c in ((1, 0xfff6e8), (-1, 0xffb3a0)):
        tri((x, MAR + 6.0, z), (x, MAR + 1.3, z), (x + s * 2.7 * cos(a), MAR + 1.5, z + s * 2.7 * sin(a)), c, 10)
for i in range(10):                                     # ilhotas no horizonte
    a = i * .64 + .3; d = U(70, 100); x, z = d * cos(a), d * sin(a); r = U(3, 7)
    if hypot(x - 58, z + 46) < 14: continue
    blob(x, MAR, z, r, ROCHA, 28, .7, .3); blob(x, MAR + r * .55, z, r * .66, GRAMA, 5, .5)
    for q in range(int(rng.integers(2, 6))):
        px, pz = x + U(-.4, .4) * r, z + U(-.4, .4) * r
        rev(px, MAR + r * .75, pz, [(.9, 0), (.05, 2.6)], 0x39805a, 10, 7)
FA, FB = 58.0, -46.0                                     # farol
blob(FA, MAR, FB, 6.5, ROCHA, 28, .55, .3); blob(FA, MAR + 2.6, FB, 4.2, GRAMA, 5, .35)
for k in range(7):
    r0_, r1_ = 2.0 - k * .14, 2.0 - (k + 1) * .14
    rev(FA, MAR + 3.3 + k * 1.6, FB, [(r0_, 0), (r1_, 1.6)], (0xfffaf0, 0xd9534f)[k % 2], 0, 14)
yf = MAR + 14.5
rev(FA, yf, FB, [(1.5, 0), (1.55, .3), (1.1, .35)], 0x4a3a52, 0, 14)
rev(FA, yf + .35, FB, [(.85, 0), (.85, 1.3)], 0xffe59a, 255, 10)
rev(FA, yf + 1.65, FB, [(1.2, 0), (.7, .7), (.05, 1.5)], 0x8e3f5a, 0, 14)
miudo(True)
for i in range(70):                                     # borboletas: corpo (91) e pontas das asas (92)
    while True:
        a = U(-pi, pi); r = sqrt(U(0, 1)) * costa(a) * .8; x, z = r * cos(a), r * sin(a)
        if em_vale(x, z): break
    y = base(x, z) + U(.5, 1.3); c = (0xffd45e, 0xff8fa8, 0x8fd0ff, 0xffffff, 0xc39bf0)[i % 5]
    for s in (-1, 1):
        tri((x, y, z - .08), (x, y, z + .08), (x + s * .19, y, z + .1), c, (91, 91, 92))
        tri((x, y, z), (x + s * .19, y, z - .02), (x + s * .13, y, z - .14), c, (91, 92, 92))
miudo(False)
_esp[0] = True
for i in range(16):                                     # gaivotas rodando em volta da ilha
    a = U(-pi, pi); r = U(22, 60); x, z = r * cos(a), r * sin(a); y = U(20, 31)
    tx, tz = -sin(a), cos(a); ox, oz = cos(a), sin(a)
    tri((x + tx * .28, y, z + tz * .28), (x - tx * .22, y, z - tz * .22), (x, y - .09, z), 0xffffff, 93)
    for s in (-1, 1):
        tri((x + tx * .1, y, z + tz * .1), (x - tx * .13, y, z - tz * .13), (x + s * ox * .62 - tx * .14, y, z + s * oz * .62 - tz * .14), 0xeef4ff, (93, 93, 94))
_esp[0] = False

# ---------------------------------------------------------------- grades do personagem (0,25 m)
# chao = onde ele pisa; topo = altura que barra o caminho (só passa quem estiver acima; em cima dele dá para ficar)
CEL, G0, NG = .25, -60.0, 480
H = np.zeros((NG, NG)); Tp = np.zeros((NG, NG))
cx_ = G0 + (np.arange(NG) + .5) * CEL
for j, z in enumerate(cx_):
    for i, x in enumerate(cx_):
        h = chao(x, z); t = h
        a, d = polar(x, z)
        if h < MAR - .15: h = MAR; t = 99.0
        if A0 - .01 < a < A1 and RS + 1.15 < d < RS + 1.5: t = degrau_y(a) + .85
        if d < 19.9 + 1.6 and not na_entrada(a) and abs(d - (rplato(a) - .35)) < .18 and h > 8.9: t = 9.82
        if d >= 19.9 + 1.6 and abs(d - (rplato(a) - .35)) < .18 and h > 8.9 and not na_entrada(a): t = 9.82
        if abs(x - PX) < 1.2 and -52 < z < -37: h = t = 1.12 - min((-37.5 - z) / .5, 12) * .22
        ex = abs(x - HX)
        if ex < 9.5 and abs(z - HZ) < 5.25: h = t = y0                          # embasamento e varanda
        elif ex < 2.2 and HZ - 6.9 < z <= HZ - 5.25: h = t = B + .2 + min(3, max(0, floor((z - (HZ - 6.9)) / .4))) * .2
        # casa: paredes barram; por cima, anda-se no telhado
        if ex < 5.05 and abs(z - HZ) < 3.75: t = y0 + 6.5 + 4.15 * max(0, 1 - abs(z - HZ) / 4.25)
        elif abs(ex - 7.1) < 2.25 and abs(z - HZ - .4) < 3.15: t = y0 + 4.35 + 3.1 * max(0, 1 - abs(ex - 7.1) / 2.75)
        rt = hypot(x - TX, z - TZ)
        if rt < 2.55: t = B + 9.0 + 5.2 * max(0, 1 - rt / 2.9)
        if ex < 4.9 and abs(z - (HZ - 5.0)) < .3 and min(abs(x - HX - c) for c in COL) < .28: t = y0 + 2.8
        if hypot(x - FX, z - FZ) < 2.22: h = t = B + .5
        if hypot(x - FX, z - FZ) < .55: t = B + 2.9
        if hypot(x - GX, z - GZ) < 3.25: h = t = gy + .12
        H[j, i] = h; Tp[j, i] = max(t, h)
XX, ZZ = np.meshgrid(cx_, cx_)
for x, z, r, alt in TRONCOS:
    m = (XX - x) ** 2 + (ZZ - z) ** 2 < r * r
    Tp[m] = np.maximum(Tp[m], H[m] + alt)
# caixas sólidas que a câmera não atravessa: x0, x1, y0, y1, z0, z1
CAIXAS = [(HX - 5.1, HX + 5.1, B, y0 + 6.5, HZ - 3.8, HZ + 3.8), (HX - 9.45, HX - 4.9, B, y0 + 4.4, HZ - 2.75, HZ + 3.55),
          (HX + 4.9, HX + 9.45, B, y0 + 4.4, HZ - 2.75, HZ + 3.55), (TX - 2.4, TX + 2.4, B, B + 12.0, TZ - 2.4, TZ + 2.4),
          (HX - 3.6, HX + 3.6, y0 + 6.5, y0 + 9.6, HZ - 2.4, HZ + 2.4), (HX - 5.1, HX + 5.1, y0 + 2.75, y0 + 3.15, HZ - 5.25, HZ - 3.7)]

# ---------------------------------------------------------------- sombras do sol assadas na cor
SOL = np.array((-.50, .62, -.60)); SOL /= np.linalg.norm(SOL)          # igual no IlhaFlutuante.kt
def assar_sombras():
    P_ = np.array(T, float); C_ = np.array(K, float); det_ = np.array(DET); esp_ = np.array(ESPECIAL)
    R, O, N_ = .4, -62.0, 310
    alt = np.full((N_, N_), -99.0)
    mats = C_[:, 0, 3]
    solido = ~det_ & ~esp_ & (mats != 200)
    Q = P_[solido]
    a_, b_, c_ = Q[:, 0], Q[:, 1], Q[:, 2]
    for u in np.linspace(0, 1, 7):                       # altura máxima do que existe em cada célula
        for v in np.linspace(0, 1 - u, 7):
            p = a_ + (b_ - a_) * u + (c_ - a_) * v
            i = ((p[:, 0] - O) / R).astype(int); j = ((p[:, 2] - O) / R).astype(int)
            ok = (i >= 0) & (i < N_) & (j >= 0) & (j < N_)
            np.maximum.at(alt, (j[ok], i[ok]), p[ok, 1])
    m_ = P_.mean(1)
    nr = np.cross(P_[:, 1] - P_[:, 0], P_[:, 2] - P_[:, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
    chapado = (np.abs(nr[:, 1]) > .55) | det_
    sombra = np.zeros(len(P_))
    for k in range(1, 46):
        d = .5 + k * .45
        q = m_ + SOL * d
        i = ((q[:, 0] - O) / R).astype(int); j = ((q[:, 2] - O) / R).astype(int)
        ok = (i >= 0) & (i < N_) & (j >= 0) & (j < N_)
        h = np.full(len(P_), -99.0); h[ok] = alt[j[ok], i[ok]]
        sombra = np.maximum(sombra, ((h > q[:, 1] + .35) & (h < q[:, 1] + 14)).astype(float))
    f = np.where((sombra > 0) & chapado & ~esp_ & (mats != 255) & (mats != 200), 1.0, 0.0)
    tom = np.array((.66, .68, .80))
    for t in np.nonzero(f)[0]:
        for v in range(3):
            c = K[t][v]; K[t][v] = (int(c[0] * tom[0]), int(c[1] * tom[1]), int(c[2] * tom[2]), c[3])
    return int(f.sum())
print('triângulos na sombra:', assar_sombras())

# ---------------------------------------------------------------- arquivo
P = np.array(T, float); C = np.array(K, np.uint8); det = np.array(DET); esp = np.array(ESPECIAL)
m = P.mean(1); chave = np.floor(m[:, 0] / 14).astype(int) * 1000 + np.floor(m[:, 2] / 14).astype(int)
chave[esp] = 10 ** 6
VDT = np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('pad', 'i1'), ('c', 'u1', 4)])
tab, vs, nv = [], [], 0
for k in np.unique(chave):
    ids = np.nonzero(chave == k)[0]
    ids = np.concatenate([ids[~det[ids]], ids[det[ids]]])        # estrutura primeiro: ao longe desenha só ela
    Q = P[ids]; longe = int((~det[ids]).sum()) * 3
    nr = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-9
    nr[(np.abs(nr[:, 1]) > .5) & (nr[:, 1] < 0)] *= -1
    v = np.zeros(len(Q) * 3, VDT); v['p'] = Q.reshape(-1, 3); v['n'] = np.repeat(np.round(nr * 127), 3, 0); v['c'] = C[ids].reshape(-1, 4)
    lo, hi = v['p'].min(0), v['p'].max(0)
    if k == 10 ** 6: lo, hi = (-70, 15, -70), (70, 35, 70); longe = len(v)
    else: lo, hi = lo - (.3, 0, .3), hi + (.3, .3, .3)
    tab.append(struct.pack('<6f4i', *lo, *hi, nv, len(v), nv, longe)); vs.append(v); nv += len(v)
def cm(G): return np.round(G * 100).astype('<i2').tobytes()
with gzip.open(sys.argv[-1], 'wb', 6) as f:
    f.write(struct.pack('<iii', len(tab), nv, nv) + b''.join(tab) + np.concatenate(vs).tobytes() + np.arange(nv, dtype='<u4').tobytes()
            + struct.pack('<iff', NG, G0, CEL) + cm(H) + cm(Tp)
            + struct.pack('<i', len(CAIXAS)) + np.array(CAIXAS, '<f4').tobytes())
print('ilha do mar:', len(T), 'triângulos (', int(det.sum()), 'de detalhe ),', len(tab), 'pedaços')
