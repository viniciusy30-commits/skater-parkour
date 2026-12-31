#!/usr/bin/env python3
"""Mapa "Ilha Flutuante": a casa e as árvores da plataforma numa ilha redonda nova, solta no espaço.
Lê o casa.binz já otimizado e grava o ilhaf.binz (pedaços com 2 níveis de detalhe), lido por IlhaFlutuante.kt."""
import gzip, struct, sys
from math import sin, cos, pi, sqrt
import numpy as np
import casabinz as cb

CX, CZ, R = -2.3, -4.6, 32.4          # os mesmos de IlhaFlutuante.kt
rng = np.random.default_rng(7)
d = gzip.open(sys.argv[1]).read()
camadas, tr = cb.ler(sys.argv[1])
L = camadas[cb.MUNDO]
V = np.frombuffer(L.vbo, dtype=cb.VDT); I = np.frombuffer(L.ibo, '<u4').astype(np.int64)

def da_plataforma(T):
    """o que estava EM CIMA da plataforma da casa (árvores, canteiros, enfeites); chão, cerca e resto ficam de fora"""
    c = V['p'][T].mean(1)
    r = (np.abs((c[:, 0] + 1) / 32) ** 2.3 + np.abs((c[:, 2] + 4) / 20.5) ** 2.3) ** (1 / 2.3)
    baixo = (c[:, 1] > 9.07) & (c[:, 2] > -22.5) & (r < .945)       # sem a cerca antiga (r ~ 0,97)
    copa = (c[:, 1] > 11.0) & (c[:, 2] > -26) & (r < 1.12)           # acima da cerca as copas ficam inteiras
    sobra = (np.abs(V['c'][T[:, 0], 3].astype(int) - 28) < 2) & (c[:, 0] > 14)   # travessas do castelo vizinho
    return T[(baixo | copa) & (c[:, 0] < 21.3) & ~sobra]

pedacos = []                           # (vértices VDT, índices perto, índices longe)
s = tr.find(b'MCH4'); nc, nl = struct.unpack_from('<ii', tr, s + 4); rec = 36 + nl * 8 + (nl + 1) * 8
for k in range(nc):
    o = s + 12 + k * rec + 36
    niveis = []
    for n in (0, 2):
        a, q = struct.unpack_from('<ii', tr, o + n * 8)
        niveis.append(da_plataforma(I[a:a + q].reshape(-1, 3)))
    if not len(niveis[0]): continue
    usados = np.unique(np.concatenate([t.ravel() for t in niveis]))
    novo = np.full(len(V), -1); novo[usados] = np.arange(len(usados))
    pedacos.append((V[usados], novo[niveis[0]], novo[niveis[1]]))

# ------------------------------------------------------------------ a ilha
T, K = [], []
def tri(a, b, c, cor, mat=0):
    T.append((a, b, c)); K.append(((cor >> 16) & 255, (cor >> 8) & 255, cor & 255, mat))
def quad(a, b, c, e, cor, mat=0): tri(a, b, c, cor, mat); tri(a, c, e, cor, mat)
def pol(r, a, y): return (CX + r * cos(a), y, CZ + r * sin(a))
def anel(r0, y0, r1, y1, cores, mat=0, n=72):
    for i in range(n):
        a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n
        quad(pol(r0, a, y0), pol(r0, b, y0), pol(r1, b, y1), pol(r1, a, y1), cores[(i * 5 + int(r0)) % len(cores)], mat)
def caixa(x, y, z, sx, sy, sz, cor, mat=0, ang=0.):
    co, si = cos(ang), sin(ang)
    v = [(x + a * sx / 2 * co - b * sz / 2 * si, y + h * sy / 2, z + a * sx / 2 * si + b * sz / 2 * co)
         for h in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    quad(*v[4:8], cor, mat)
    for i in range(4): quad(v[i], v[(i + 1) % 4], v[4 + (i + 1) % 4], v[4 + i], cor, mat)
def cone(x, y, z, r, h, cor, n=7, mat=0):
    for i in range(n):
        a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n
        tri((x + r * cos(a), y, z + r * sin(a)), (x + r * cos(b), y, z + r * sin(b)), (x, y + h, z), cor, mat)

PEDRA, RELVA = 28, 5
LAJE = (0xe6d8b6, 0xdccba8, 0xefe1c2, 0xd5c5a3)
raios = np.linspace(0, R - 1.4, 9)
for a, b in zip(raios[:-1], raios[1:]):
    anel(b, 8.99, a + 1e-3, 8.99, (0x7fbf55, 0x76b650, 0x88c65c), RELVA)
anel(R, 9.05, R - 1.4, 9.05, LAJE, PEDRA); anel(R, 8.55, R, 9.05, (0xc9bb9c,), PEDRA)
anel(R * .62, 9.02, R * .62 - 1.8, 9.02, LAJE, PEDRA)
for i in range(72):                                    # cerca de pedra em volta
    a = i * 2 * pi / 72; x, _, z = pol(R - .7, a, 9)
    if i % 3 == 0:
        caixa(x, 9.65, z, .55, 1.2, .55, 0xcbc2b2, PEDRA, a); cone(x, 10.25, z, .42, .4, 0xe0d6c5, 8, PEDRA)
    am = a + pi / 72; x, _, z = pol(R - .7, am, 9)
    for h in (9.45, 9.85): caixa(x, h, z, .14, .12, 2 * pi * (R - .7) / 72 + .03, 0xcbc2b2, PEDRA, am)
FLOR = (0xf4a6c8, 0xc3a0ee, 0xfff0f6, 0x9fb8ff, 0xffd45e)
for i in range(1100):
    r = sqrt(rng.random()) * (R - 1.7); a = rng.random() * 2 * pi
    x, _, z = pol(r, a, 9)
    if abs(r - (R * .62 - .9)) < 1.1 or (-27 < x < -8 and abs(z + 4) < 11): continue
    cone(x, 9.0, z, .14, .22, 0x4f8a3a, 4); cone(x, 9.2, z, .12, .07, FLOR[i % 5], 5)
# rocha por baixo
RO = (0x8d7b86, 0x7c6b78, 0x9b8993, 0x6f5f6e)
perfil = [(1.0, 8.6), (1.03, 7.2), (.93, 5.2), (.96, 3.6), (.72, .5), (.55, -3.5), (.30, -7), (.17, -12), (.01, -18)]
def volta(k, r, y):
    j = 0 if k == 0 else 1
    return [pol(R * r * (1 + j * (.06 * sin(7 * i + k * 1.7) + .04 * sin(11 * i + k))), i * 2 * pi / 48,
                y + j * .7 * sin(5 * i + k * 2.3) * (k < len(perfil) - 1)) for i in range(48)]
voltas = [volta(k, r, y) for k, (r, y) in enumerate(perfil)]
for k, (A, B) in enumerate(zip(voltas, voltas[1:])):
    for i in range(48):
        j = (i + 1) % 48; tri(A[i], A[j], B[j], RO[(i + k) % 4]); tri(A[i], B[j], B[i], RO[(i * 3 + k + 1) % 4])
anel(R * 1.02, 8.75, R, 8.55, (0x5f9c48, 0x4f8a3a))
for i in range(46):                                    # cristais que brilham e cipós
    a = rng.random() * 2 * pi; y = rng.uniform(-6, 6); r = R * np.interp(y, [-7, -3.5, .5, 3.6, 6], [.3, .55, .72, .96, .96])
    x, _, z = pol(r * .99, a, y); cone(x, y, z, .45, -rng.uniform(1.2, 2.8), (0x8fe8ff, 0xc9a0ff)[i % 2], 6, 255)
    x, _, z = pol(R * 1.01, rng.random() * 2 * pi, 8.6)
    for q in range(int(rng.integers(3, 9))): cone(x, 8.5 - q * .4, z, .22, -.35, 0x5f9c48, 4)
for i in range(16):                                    # ilhotas soltas
    x, y, z = pol(R + rng.uniform(5, 13), i * 2.4, rng.uniform(-4, 11)); r = rng.uniform(.6, 2)
    cone(x, y, z, r, r * .45, 0x9b8993); cone(x, y, z, r, -r * 1.5, 0x6f5f6e); cone(x, y + r * .3, z, r * .55, r * .3, 0x7fbf55)

# a ilha nova em 8 fatias (o que está fora da tela não é desenhado)
P = np.array(T, float); K = np.array(K, np.uint8)
m = P.mean(1); fatia = ((np.arctan2(m[:, 2] - CZ, m[:, 0] - CX) + pi) / (2 * pi) * 8).astype(int) % 8
for f in range(8):
    Q = P[fatia == f]
    n = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    n[n[:, 1] < 0] *= np.where(np.abs(n[n[:, 1] < 0, 1]) > .9, -1, 1)[:, None]
    v = np.zeros(len(Q) * 3, dtype=cb.VDT)
    v['p'] = Q.reshape(-1, 3); v['n'] = np.repeat(np.round(n * 127), 3, axis=0); v['c'] = np.repeat(K[fatia == f], 3, axis=0)
    t = np.arange(len(v)).reshape(-1, 3)
    pedacos.append((v, t, t))

vs, idx, tabela, nv, ni = [], [], [], 0, 0
for v, perto, longe in pedacos:
    lo, hi = v['p'].min(0), v['p'].max(0)
    reg = [*lo, *hi]
    for t in (perto, longe):
        reg += [ni, t.size]; idx.append((t + nv).astype('<u4').ravel()); ni += t.size
    tabela.append(struct.pack('<6f4i', *reg)); vs.append(v); nv += len(v)
saida = struct.pack('<iii', len(tabela), nv, ni) + b''.join(tabela) + np.concatenate(vs).tobytes() + np.concatenate(idx).tobytes()
with gzip.open(sys.argv[2], 'wb', 6) as f: f.write(saida)
print('ilha flutuante:', len(tabela), 'pedaços,', sum(p[1].size // 3 for p in pedacos), 'triângulos de perto,',
      sum(p[2].size // 3 for p in pedacos), 'de longe,', len(saida) // 1024, 'KB')
