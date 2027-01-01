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
# ---------------------------------------------------------------- casa moderna (dois andares, com interior de verdade)
PAREDE, TRIM, MAD = 0xf6f1e8, 0xfffaf0, 0x8a5a3c
GRAF, RIPA, CONC, PISO, INOX = 0x34383f, (0xb07a4c, 0x9c6a41, 0xbd8758), 0xd8d3ca, (0xcfa77a, 0xc29a6e), 0xc9d0d6
HX, HZ, B = -7.0, 17.0, 9.0
F1, F2, TETO = 9.2, 12.6, 15.8
PISOS, PAREDES, CAIXAS = [], [], []          # andar de cima e móveis: colisão por caixas (x0,x1,y0,y1,z0,z1)
def bx(x0, x1, y0, y1, z0, z1, cor, mat=0): box((x0 + x1) / 2, y0, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, cor, mat)
def solido(x0, x1, y0, y1, z0, z1): PAREDES.append((x0, x1, y0, y1, z0, z1))
def parede(x0, x1, y0, y1, z0, z1, cor=PAREDE):
    bx(x0, x1, y0, y1, z0, z1, cor); solido(x0, x1, y0, y1, z0, z1); CAIXAS.append((x0, x1, y0, y1, z0, z1))
def movel(x0, x1, y0, y1, z0, z1, cor, mat=0): bx(x0, x1, y0, y1, z0, z1, cor, mat); solido(x0, x1, y0, y1, z0, z1)
def laje(x0, x1, z0, z1, y, cor=PISO, esp=.25):
    n = max(1, int((z1 - z0) / .45))
    bx(x0, x1, y - esp, y - .02, z0, z1, CONC)
    if y > F1 + 1: quad((x0, y - esp - .005, z0), (x1, y - esp - .005, z0), (x1, y - esp - .005, z1), (x0, y - esp - .005, z1), 0xffffff)
    for i in range(n): bx(x0, x1, y - .02, y, z0 + i * (z1 - z0) / n, z0 + (i + 1) * (z1 - z0) / n, cor[i % 2])     # tábuas
    PISOS.append((x0, x1, z0, z1, y))
    if y > F1 + 1: CAIXAS.append((x0, x1, y - esp, y, z0, z1))
def vidraca(x0, x1, z0, z1, y0, y1):
    """janelão: só a esquadria (dá para ver através), mas barra o personagem"""
    ax = (x1 - x0) > (z1 - z0); L = (x1 - x0) if ax else (z1 - z0); n = max(1, round(L / 1.35))
    for i in range(n + 1):
        t = i * L / n
        if ax: bx(x0 + t - .04, x0 + t + .04, y0, y1, z0 + .08, z1 - .08, GRAF)
        else: bx(x0 + .08, x1 - .08, y0, y1, z0 + t - .04, z0 + t + .04, GRAF)
    for yy in (y0, y1 - .1): bx(x0, x1, yy, yy + .1, z0 + .05, z1 - .05, GRAF)
    solido(x0, x1, y0, y1, z0, z1)
def guarda(x0, x1, z0, z1, y):
    ax = (x1 - x0) > (z1 - z0); L = (x1 - x0) if ax else (z1 - z0); n = max(1, round(L / 1.1))
    for i in range(n + 1):
        t = i * L / n
        x, z = (x0 + t, (z0 + z1) / 2) if ax else ((x0 + x1) / 2, z0 + t)
        bx(x - .03, x + .03, y, y + 1.0, z - .03, z + .03, GRAF)
    for yy in (.45, .72): bx(x0, x1, y + yy, y + yy + .03, z0 + .04, z1 - .04, INOX)
    bx(x0 - .04, x1 + .04, y + 1.0, y + 1.08, z0, z1, MAD); solido(x0, x1, y, y + 1.08, z0, z1)
def vaso(x, y, z, s=1.0):
    rev(x, y, z, [(.18 * s, 0), (.27 * s, .45 * s), (.24 * s, .48 * s), (0, .46 * s)], 0xe9e4da, 0, 10)
    for i in range(9): blob(x + U(-.16, .16) * s, y + U(.6, 1.15) * s, z + U(-.16, .16) * s, U(.13, .22) * s, (0x3f8a48, 0x57a552), 10)
    solido(x - .25 * s, x + .25 * s, y, y + 1.0 * s, z - .25 * s, z + .25 * s)
def luz(x, y, z, teto):
    bx(x - .012, x + .012, y + .2, teto, z - .012, z + .012, GRAF)
    rev(x, y, z, [(.28, 0), (.1, .2), (0, .22)], GRAF, 0, 10); blob(x, y + .02, z, .11, (0xffdf9a,), 255, .7, 0)

# térreo, deque da frente e andar de cima
laje(-16, 2, 12.5, 22.5, F1)
laje(-16, 2, 9.8, 12.5, F1, (0x9c6a41, 0x8d5f3a))
for r in ((-16, 2, 12.5, 20.9), (-16, -9.12, 20.9, 22.5), (-3, 2, 20.9, 22.5), (-9.12, -3, 22.3, 22.5)): laje(*r, F2)
# paredes do térreo: janelões na frente, porta larga aberta no meio
parede(-16.25, -16, F1, F2 - .25, 12.5, 22.75)
parede(2, 2.25, F1, F2 - .25, 12.5, 13.5); vidraca(2, 2.25, 13.5, 18.5, F1, F2 - .25); parede(2, 2.25, F1, F2 - .25, 18.5, 22.75)
for a, b in ((-16, -15.4), (-9.6, -9), (-5, -4.4), (1.4, 2)): parede(a, b, F1, F2 - .25, 12.5, 12.75)
vidraca(-15.4, -9.6, 12.5, 12.75, F1, F2 - .25); vidraca(-4.4, 1.4, 12.5, 12.75, F1, F2 - .25)
for x in (-9.0, -5.06): bx(x, x + .06, F1, F2 - .25, 12.45, 12.8, GRAF)      # batentes da porta
parede(-16, -12, F1, F2 - .25, 22.5, 22.75); vidraca(-12, -10, 22.5, 22.75, F1 + .9, F2 - .6)
parede(-12, -10, F1, F1 + .9, 22.5, 22.75); parede(-12, -10, F2 - .6, F2 - .25, 22.5, 22.75); parede(-10, 2, F1, F2 - .25, 22.5, 22.75)
for i in range(30): bx(-8.9 + i * .13, -8.84 + i * .13, F1, F2 - .25, 12.36, 12.5, RIPA[i % 3]) if i < 0 else None
for i in range(34): bx(-16.34, -16.25, F1, F2 - .25, 12.8 + i * .29, 12.98 + i * .29, RIPA[i % 3])    # ripado de madeira
# andar de cima
parede(-16.25, -16, F2, TETO, 14.5, 22.75)
parede(-16, -15, F2, TETO, 14.5, 14.75); vidraca(-15, -11.4, 14.5, 14.75, F2, TETO); parede(-11.4, -11, F2, TETO, 14.5, 14.75)
parede(-9, -8.5, F2, TETO, 14.5, 14.75); vidraca(-8.5, -3.5, 14.5, 14.75, F2, TETO); parede(-3.5, -3, F2, TETO, 14.5, 14.75)
parede(-11, -9, TETO - .6, TETO, 14.5, 14.75)
parede(-3.25, -3, F2, TETO, 14.75, 15.8); parede(-3.25, -3, F2, TETO, 18.0, 22.75); parede(-3.25, -3, TETO - .6, TETO, 15.8, 18.0)
parede(-16, -12.5, F2, TETO, 22.5, 22.75); vidraca(-12.5, -10, 22.5, 22.75, F2 + .9, TETO - .6)
parede(-12.5, -10, F2, F2 + .9, 22.5, 22.75); parede(-12.5, -10, TETO - .6, TETO, 22.5, 22.75); parede(-10, -3.25, F2, TETO, 22.5, 22.75)
bx(-16.8, -2.3, TETO, TETO + .32, 13.4, 23.1, TRIM); bx(-16.5, -2.6, TETO + .32, TETO + .4, 13.7, 22.8, GRAF)
CAIXAS.append((-16.8, -2.3, TETO, TETO + .32, 13.4, 23.1))
for x0 in (-15, -13.4, -11.8): quad((x0, TETO + .5, 16), (x0 + 1.4, TETO + .5, 16), (x0 + 1.4, TETO + 1.15, 17.6), (x0, TETO + 1.15, 17.6), 0x24406e)   # placas solares
for yy in (F2 - .27, TETO - .06): bx(-16.3, -3, yy, yy + .06, 14.44, 14.5, 0xffe3ad, 255)    # fitas de luz
bx(-16.35, 2.35, F2 - .3, F2 + .02, 12.35, 12.5, TRIM); bx(2.25, 2.35, F2 - .3, F2 + .02, 12.5, 22.75, TRIM)
guarda(-16, 2, 12.5, 12.6, F2); guarda(1.9, 2, 12.6, 22.5, F2); guarda(-16, -15.9, 12.6, 14.5, F2); guarda(-3, 2, 22.4, 22.5, F2)
# escada flutuante junto à parede dos fundos
for k in range(17):
    x1 = -3 - .36 * k; x0 = x1 - .36; y = F1 + .2 * (k + 1)
    bx(x0, x1, y - .09, y, 20.9, 22.3, RIPA[k % 3]); PISOS.append((x0, x1, 20.9, 22.3, y))
    if k > 1: solido(x0, x1, F1, y - .3, 20.9, 22.3)
    bx(x0 + .15, x0 + .19, y, y + .95, 20.93, 20.97, GRAF)
tubo((-3.05, F1 + 1.15, 20.95), (-9.1, F2 + .95, 20.95), .045, .045, GRAF, 6)
guarda(-9.12, -3, 20.8, 20.9, F2); guarda(-3.0, -2.9, 20.9, 22.3, F2)
# pilares finos do deque
for x in (-15.9, -9.3, -4.7, 1.9): movel(x - .07, x + .07, F1, F2 - .3, 10.0, 10.14, GRAF)
bx(-16.2, 2.2, F2 - .3, F2 - .18, 9.9, 12.4, TRIM)
for i in range(46): bx(-16 + i * .39, -15.82 + i * .39, F2 - .18, F2 - .12, 9.9, 12.4, RIPA[i % 3])

# ---- sala
bx(-14.6, -10.2, F1, F1 + .015, 14.2, 18.4, 0x9fb7c9); bx(-14.3, -10.5, F1 + .015, F1 + .022, 14.5, 18.1, 0xe7ecef)
movel(-15.9, -15.4, F1, F1 + .45, 14.4, 18.2, 0x5f4034); bx(-15.98, -15.9, F1 + .8, F1 + 2.35, 14.8, 17.8, GRAF); bx(-15.9, -15.88, F1 + .86, F1 + 2.29, 14.86, 17.74, 0x5a8fd0, 255)
movel(-11.1, -10.1, F1, F1 + .42, 14.2, 18.2, 0x4f6d7a); movel(-10.35, -10.1, F1 + .42, F1 + .95, 14.2, 18.2, 0x456170)
movel(-13.2, -11.1, F1, F1 + .42, 17.4, 18.4, 0x4f6d7a); movel(-13.2, -11.1, F1 + .42, F1 + .95, 18.15, 18.4, 0x456170)
for z, c in ((14.7, 0xf2c14e), (15.9, 0xf7f2ea), (17.1, 0xe98a7a)): bx(-10.6, -10.35, F1 + .42, F1 + .82, z, z + .65, c)
movel(-13.3, -12.2, F1 + .28, F1 + .38, 15.4, 16.8, 0x8a5a3c); bx(-13.2, -12.3, F1, F1 + .28, 15.9, 16.3, GRAF)
bx(-12.9, -12.6, F1 + .38, F1 + .42, 15.7, 16.1, 0x3f7f86); blob(-12.7, F1 + .52, 16.5, .12, (0xf48fb1, 0xffffff))
vaso(-15.4, F1, 13.4, 1.2); vaso(-15.4, F1, 19.4, 1.1)
movel(-15.95, -15.35, F1, F1 + 2.4, 20.2, 22.4, 0x6e4636)                                   # estante com livros
for s in range(4):
    z = 20.3
    while z < 22.2:
        w = U(.07, .14); bx(-15.36, -15.3, F1 + .18 + s * .56, F1 + .18 + s * .56 + U(.28, .42), z, z + w, (0xd9534f, 0x3f7f86, 0xf2c14e, 0xf7f2ea, 0x7a5a9a)[int(rng.integers(5))]); z += w + .02
# ---- jantar
bx(-8.4, -4.8, F1, F1 + .012, 15.3, 18.7, 0xd9b9a0)
def quadro_x(x, y, z, w, h, c1, c2):                      # quadro numa parede lateral
    s_ = .03 if x < HX else -.03
    bx(min(x, x + s_), max(x, x + s_), y, y + h, z, z + w, GRAF); x2 = x + s_ * 1.4
    bx(min(x, x2), max(x, x2), y + .07, y + h - .07, z + .07, z + w - .07, c1)
    bx(min(x, x2 + s_ * .2), max(x, x2 + s_ * .2), y + .07, y + h * .45, z + .07, z + w - .07, c2)
quadro_x(-16, F2 + 1.3, 20.0 - 4.9, 1.0, .75, 0x8fd0ff, 0x3f8a48); quadro_x(-16, F1 + 1.2, 19.0, .9, .9, 0xf2c14e, 0xe98a7a)
quadro_x(-3.25, F2 + 1.2, 19.0, 1.4, .9, 0xffa9c9, 0x4f6d7a)
for x, c1, c2 in ((-7.4, 0x8fd0ff, 0xf7f2ea), (-5.9, 0xf2c14e, 0xe86a4a)):
    bx(x, x + 1.1, F1 + 1.5, F1 + 2.4, 22.46, 22.5, GRAF); bx(x + .08, x + 1.02, F1 + 1.58, F1 + 2.32, 22.44, 22.46, c1); bx(x + .08, x + 1.02, F1 + 1.58, F1 + 1.9, 22.43, 22.44, c2)
movel(-7.9, -5.3, F1 + .72, F1 + .82, 16.3, 17.7, 0xa9744a); bx(-7.6, -7.45, F1, F1 + .72, 16.9, 17.1, GRAF); bx(-5.75, -5.6, F1, F1 + .72, 16.9, 17.1, GRAF)
for x in (-7.5, -6.6, -5.7):
    for z, e in ((15.85, -.22), (18.15, .22)):
        bx(x - .25, x + .25, F1 + .44, F1 + .52, z - .25, z + .25, 0xf1ebe0); bx(x - .25, x + .25, F1 + .52, F1 + 1.05, z + e - .03, z + e + .03, 0x4f6d7a)
        bx(x - .04, x + .04, F1, F1 + .44, z - .04, z + .04, GRAF)
    rev(x, F1 + .83, 16.65, [(.15, 0), (.17, .02)], 0xffffff, 0, 10); rev(x, F1 + .83, 17.35, [(.15, 0), (.17, .02)], 0xffffff, 0, 10)
for x in (-7.3, -5.9): luz(x, F1 + 2.0, 17.0, F2 - .25)
# ---- cozinha
movel(1.2, 1.95, F1, F1 + .9, 14.0, 19.6, 0x3f5560); bx(1.15, 1.98, F1 + .9, F1 + .96, 13.95, 19.65, 0xf4f1ec)
bx(1.65, 1.98, F1 + 1.75, F1 + 2.55, 14.0, 18.2, 0xf4f1ec)
for z in (14.9, 15.8, 16.7, 17.6): bx(1.19, 1.2, F1 + .12, F1 + .84, z, z + .02, INOX)
bx(1.3, 1.85, F1 + .96, F1 + .975, 15.0, 15.9, GRAF); tubo((1.75, F1 + .96, 17.2), (1.75, F1 + 1.35, 17.2), .03, .03, INOX, 6)
movel(.9, 1.95, F1, F1 + 2.25, 19.7, 20.7, INOX); bx(.86, .9, F1 + .9, F1 + 1.9, 19.8, 19.86, GRAF)
movel(-1.6, -.7, F1, F1 + .92, 14.6, 18.2, 0x8a5a3c); bx(-1.85, -.65, F1 + .92, F1 + 1.0, 14.5, 18.3, 0xf4f1ec)
for z in (15.1, 16.4, 17.7): rev(-2.2, F1, z, [(.2, 0), (.04, .04), (.04, .68), (.22, .7), (.22, .78), (0, .8)], 0xe0a458, 0, 10); solido(-2.4, -2.0, F1, F1 + .8, z - .2, z + .2)
for z in (15.4, 17.4): luz(-1.2, F1 + 2.1, z, F2 - .25)
for i in range(9): blob(-1.2 + U(-.2, .2), F1 + 1.08, 16.4 + U(-.25, .25), .09, (0xf2c14e, 0xe86a4a))
# ---- quarto
bx(-15.2, -11.4, F2, F2 + .015, 15.8, 19.4, 0xe8c9b5)
movel(-15.9, -13.4, F2, F2 + .42, 16.3, 18.9, 0x6e4636); bx(-15.85, -13.35, F2 + .42, F2 + .62, 16.35, 18.85, 0xfbf8f2); bx(-14.6, -13.33, F2 + .62, F2 + .68, 16.32, 18.88, 0x7fa7b8)
movel(-15.98, -15.82, F2, F2 + 1.4, 16.1, 19.1, 0x8a5a3c)
for z in (16.6, 17.8): bx(-15.75, -15.2, F2 + .62, F2 + .82, z, z + .8, 0xffffff)
for z in (15.7, 19.5): movel(-15.9, -15.35, F2, F2 + .5, z - .28, z + .28, 0x8a5a3c); blob(-15.62, F2 + .72, z, .16, (0xffdf9a,), 255, 1.1, 0)
movel(-11.2, -8.6, F2, F2 + 2.5, 21.8, 22.45, 0xf1ebe0)                                      # guarda-roupa
for x in (-10.35, -9.5): bx(x, x + .03, F2 + .1, F2 + 2.4, 21.77, 21.8, GRAF)
movel(-8.2, -5.8, F2 + .72, F2 + .8, 14.9, 15.7, 0xa9744a); bx(-8.15, -8.05, F2, F2 + .72, 15.0, 15.6, GRAF); bx(-5.95, -5.85, F2, F2 + .72, 15.0, 15.6, GRAF)
bx(-7.5, -6.5, F2 + .95, F2 + 1.55, 15.05, 15.1, GRAF); bx(-7.46, -6.54, F2 + .99, F2 + 1.51, 15.1, 15.11, 0x9ad0ff, 255)
movel(-7.3, -6.7, F2 + .4, F2 + .52, 15.9, 16.5, 0xe98a7a); bx(-7.3, -6.7, F2 + .52, F2 + 1.05, 16.45, 16.52, 0xe98a7a); bx(-7.04, -6.96, F2, F2 + .4, 16.16, 16.24, GRAF)
movel(-5.2, -3.3, F2, F2 + .4, 18.4, 20.4, 0xf2c14e); blob(-4.3, F2 + .75, 19.4, .45, (0xf7f2ea, 0xeee3d2), 0, .7)
vaso(-3.7, F2, 15.2, 1.1); luz(-9, F2 + 2.2, 17.8, TETO)
# ---- banheiro
parede(-13, -12.8, F2, TETO, 20.6, 22.5); parede(-16, -15.2, F2, TETO, 19.9, 20.1); parede(-13.9, -12.8, F2, TETO, 19.9, 20.1)
movel(-15.9, -14.2, F2, F2 + .62, 20.9, 22.4, 0xfbf8f2); quad((-15.75, F2 + .635, 21.05), (-14.35, F2 + .635, 21.05), (-14.35, F2 + .635, 22.25), (-15.75, F2 + .635, 22.25), 0x7fe0ee, 200)
movel(-13.55, -13.05, F2, F2 + .85, 20.9, 22.0, 0x8a5a3c); bx(-13.04, -13.01, F2 + 1.1, F2 + 2.1, 21.0, 21.9, 0xbfe6f2, 255)
# ---- terraço
for z in (15.0, 17.2):
    movel(-1.4, .6, F2 + .22, F2 + .4, z, z + .8, 0xf1ebe0); bx(.35, .65, F2 + .4, F2 + .95, z, z + .8, 0xf1ebe0); bx(-1.3, .5, F2, F2 + .22, z + .1, z + .7, MAD)
vaso(1.4, F2, 13.3); vaso(1.4, F2, 21.6); vaso(-2.3, F2, 13.3)
for i in range(24):
    x = -2.9 + i * .21; blob(x, F2 + 2.5 - .35 * sin(pi * i / 23), 13.0, .045, (0xffe09a,), 255, 1.2, 0)
for x in (-2.95, 1.95): bx(x - .03, x + .03, F2, F2 + 2.5, 12.97, 13.03, GRAF)
vaso(-9.8, F1, 11.9); vaso(-4.2, F1, 11.9)
for z in (10.6,):
    for x in (-14.6, -2.2):
        movel(x, x + 2.2, F1, F1 + .4, z, z + .85, 0x8a5a3c); bx(x + .05, x + 2.15, F1 + .4, F1 + .55, z + .05, z + .8, 0xf1ebe0); bx(x, x + 2.2, F1 + .4, F1 + .95, z + .75, z + .9, 0x4f6d7a)

# ---- piscina e pergolado
for r in ((3.6, 4.2, 13, 21), (8.8, 9.4, 13, 21), (4.2, 8.8, 13, 13.6), (4.2, 8.8, 20.4, 21)): bx(r[0], r[1], 9.0, 9.48, r[2], r[3], 0xece6da, 28)
quad((4.2, 9.4, 13.6), (8.8, 9.4, 13.6), (8.8, 9.4, 20.4), (4.2, 9.4, 20.4), 0x48cfe0, 200); solido(3.6, 9.4, 9.0, 10.2, 13, 21)
for z in (14.5, 17.8): bx(9.8, 11.6, 9.25, 9.4, z, z + .8, 0xf1ebe0); bx(11.3, 11.65, 9.4, 9.95, z, z + .8, 0xf1ebe0); bx(9.9, 11.5, 9.0, 9.25, z + .1, z + .7, MAD)
for x in (-21.2, -17.2):
    for z in (13.0, 19.0): movel(x - .09, x + .09, 9.0, 11.9, z - .09, z + .09, MAD)
for i in range(12): bx(-21.6, -16.8, 11.9, 12.02, 12.8 + i * .56, 12.98 + i * .56, RIPA[i % 3])
for i in range(260): blob(U(-21.5, -16.9), 12.05 + U(-.35, .12), U(12.8, 19.2), U(.08, .16), (0x4f9a3c, 0x3d8433) if i % 4 else (0xc39bf0, 0xb58cec), 10)
movel(-20.1, -18.3, 9.68, 9.78, 15.2, 16.8, 0xa9744a); bx(-19.3, -19.1, 9.0, 9.68, 15.9, 16.1, GRAF)
for z in (14.4, 17.2): movel(-20.1, -18.3, 9.0, 9.45, z, z + .45, 0x8a5a3c)
def flor_solta(x, y, z, cor): 
    h = U(.18, .38); flor(x, y, z, cor, h)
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
    if -22 < x < 12 and 8.4 < z < 24.4: return False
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
       (10, 24, 1.1), (-20, 4, .9), (-14, 27, .85))
def em_vale(x, z):
    a, d = polar(x, z); h = base(x, z)
    if not (.2 < h < 3.0): return False
    if d < rplato(a) + 2.5: return False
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
        if -16 < x - HX < 17 and -8 < z - HZ < 8: continue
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
        if not (-16 < cx - HX < 20 and -10 < cz - HZ < 9): break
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
GRANDES = ((28, -5, 1.0, True),)
def cerejeira(x, z, s):
    if any(hypot(x - gx, z - gz) < 9.5 * gs for gx, gz, gs, _ in GRANDES): return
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
        for q in range(17): blob(p[0] + U(-.9, .9) * s, p[1] + U(-.4, .8) * s, p[2] + U(-.9, .9) * s, U(.22, .42) * s, cor, 10, .8, .35)
    for q in range(30): blob(tronco[0] + U(-1.2, 1.2) * s, tronco[1] + U(.9, 2.3) * s, tronco[2] + U(-1.2, 1.2) * s, U(.25, .48) * s, cor, 10, .85, .35)
    miudo(True)
    for q in range(420):                                 # folhas miúdas em volta da copa (como a árvore grande)
        g = U(0, 6.28); v = U(-1, 1); rr = (1 - v * v) ** .5 * U(1.9, 2.5) * s
        px, py, pz = tronco[0] + rr * cos(g), tronco[1] + (1.35 + v * 1.25) * s, tronco[2] + rr * sin(g)
        tri((px - .1, py, pz), (px + .1, py + U(-.08, .1), pz + .03), (px, py + U(.08, .16), pz + U(-.1, .1)), cor[q % 3], 10)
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
cerejeira(9, .5, .8)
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

# ---------------------------------------------------------------- árvores de verdade, copiadas do mapa principal
import os, casabinz as cb
_C, _ = cb.ler(sys.argv[1]); _L = _C[cb.MUNDO]
_V = np.frombuffer(_L.vbo, cb.VDT); _I = np.frombuffer(_L.ibo, '<u4').astype(np.int64).reshape(-1, 3)
_c = _V['p'][_I].mean(1)
_arv = _I[(np.hypot(_c[:, 0] - 11, _c[:, 2] + 8) < 8) & (_c[:, 1] > 9.07)]
_bal = np.fromfile(os.path.join(os.path.dirname(sys.argv[1]), 'balanco.bin'), '<f4', offset=28).reshape(-1, 10)
def _por(P, C):
    miudinho = np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) < .004    # some só ao longe
    T.append(tuple(map(tuple, P))); K.append([tuple(int(q) for q in v) for v in C]); DET.append(bool(miudinho)); ESPECIAL.append(False)
def arvorona(x, z, s, balanco=False):
    o = np.array((11, 9.05, -8)); d = np.array((x, base(x, z) - .05, z))
    for t in _arv:
        C = _V['c'][t].astype(int); C[:, 3] = np.where(np.isin(C[:, 3], (10, 13)), 10, 0)
        _por((_V['p'][t] - o) * s + d, C)
    if balanco:
        for v in _bal.reshape(-1, 3, 10):
            _por((v[:, :3] - o) * s + d, [(*np.clip(q[6:9] * 255, 0, 255), 0) for q in v])
    TRONCOS.append((x, z, 1.2 * s, 4.0))
for x, z, s, b in GRANDES: arvorona(x, z, s, b)

# ---------------------------------------------------------------- canteiros, roseiras e piquenique
PAL = ((0xf48fb1, 0xffffff), (0xc39bf0, 0x8fb4ff), (0xffd45e, 0xff8a6a), (0xef5f7e, 0xffa9c9))
def moita_florida(x, y, z, i, r=.3):
    blob(x, y + r * .6, z, r, (0x3f8a48, 0x57a552), 10, .75)
    miudo(True)
    for q in range(10): blob(x + U(-r, r), y + r * .7 + U(0, r * .7), z + U(-r, r), .075, (PAL[i % 4][q % 2],), 36)
    miudo(False)
def canteiro(x0, x1, z0, z1, y=9.0):
    for r in ((x0, x1, z0, z0 + .1), (x0, x1, z1 - .1, z1), (x0, x0 + .1, z0, z1), (x1 - .1, x1, z0, z1)): bx(r[0], r[1], y, y + .2, r[2], r[3], 0xd8d3ca, 28)
    bx(x0 + .1, x1 - .1, y, y + .12, z0 + .1, z1 - .1, 0x6e4a36)
    ax = x1 - x0 > z1 - z0; L = max(x1 - x0, z1 - z0); n = int(L / .6)
    for i in range(n):
        t = (i + .5) * L / n
        x, z = (x0 + t, (z0 + z1) / 2) if ax else ((x0 + x1) / 2, z0 + t)
        moita_florida(x, y + .08, z, i // 2, U(.22, .32))
        miudo(True)
        for q in range(5): flor(x + U(-.35, .35), y + .1, z + U(-.35, .35), PAL[(i // 2 + 1) % 4][q % 2], U(.25, .45))
        miudo(False)
canteiro(-16, -9.4, 8.5, 9.6); canteiro(-4.6, 2, 8.5, 9.6); canteiro(-16, 2, 23.1, 24.2); canteiro(-17.3, -16.5, 20, 23)
canteiro(2.4, 3.4, 13, 22.5)
def no_chao(x, z): return 9.0 if polar(x, z)[1] <= rplato(polar(x, z)[0]) else base(x, z)
for cx, cz, rr, n in ((-6, 3, 3.1, 22), (28, -5, 3.6, 30), (-24, -14, 4.1, 30)):     # anéis em volta da fonte, da árvore e do gazebo
    for i in range(n):
        a = i * 2 * pi / n; x, z = cx + rr * cos(a), cz + rr * sin(a)
        if ((OC[:, 0] - x) ** 2 + (OC[:, 1] - z) ** 2).min() > 1.2: moita_florida(x, no_chao(x, z) - .03, z, i // 3, U(.22, .36))
for c, cam_ in enumerate(CAMINHOS):                                             # roseiras e hortênsias beirando os caminhos
    for i in range(3, len(cam_) - 2, 3):
        p, d = cam_[i], cam_[i + 1] - cam_[i - 1]; d = d / np.linalg.norm(d)
        s = 1 if (i // 3) % 2 else -1
        x, z = p[0] - d[1] * 1.35 * s, p[1] + d[0] * 1.35 * s
        if livre(x, z, 1.1) and na_escada(x, z) is None and no_chao(x, z) > .2 and not (-18 < x < 12 and 9 < z < 25): moita_florida(x, no_chao(x, z) - .03, z, i // 6 + c, U(.24, .4))
def copia_piquenique(x, z):
    import piquenique as pq
    sel = _I[(np.hypot(_c[:, 0] - pq.PX, _c[:, 2] - pq.PZ) < 2.3) & (_c[:, 1] > 9.02) & (_c[:, 1] < 10.9)]
    o = np.array((pq.PX, 9.0, pq.PZ)); d = np.array((x, 9.02, z))
    for t in sel:
        C = _V['c'][t].astype(int); C[:, 3] = 0; _por(_V['p'][t] - o + d, C)
    print('piquenique: triângulos', len(sel))
copia_piquenique(6.0, 2.5)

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
        if hypot(x - FX, z - FZ) < 2.22: h = t = B + .5
        if hypot(x - FX, z - FZ) < .55: t = B + 2.9
        if hypot(x - GX, z - GZ) < 3.25: h = t = gy + .12
        H[j, i] = h; Tp[j, i] = max(t, h)
XX, ZZ = np.meshgrid(cx_, cx_)
for x, z, r, alt in TRONCOS:
    m = (XX - x) ** 2 + (ZZ - z) ** 2 < r * r
    Tp[m] = np.maximum(Tp[m], H[m] + alt)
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
    dentro_ = (m_[:, 0] > -16.3) & (m_[:, 0] < 2.3) & (m_[:, 2] > 12.4) & (m_[:, 2] < 22.8) & (m_[:, 1] < TETO)
    f = np.where((sombra > 0) & chapado & ~dentro_ & ~esp_ & (mats != 255) & (mats != 200), 1.0, 0.0)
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
            + struct.pack('<i', len(CAIXAS)) + np.array(CAIXAS, '<f4').tobytes()
            + struct.pack('<i', len(PISOS)) + np.array(PISOS, '<f4').tobytes() + struct.pack('<i', len(PAREDES)) + np.array(PAREDES, '<f4').tobytes())
print('ilha do mar:', len(T), 'triângulos (', int(det.sum()), 'de detalhe ),', len(tab), 'pedaços')
