# -*- coding: utf-8 -*-
"""Mapa de onde os unicórnios podem pisar (assets/g/unicornio.nav), tirado do santuário e das colisões de floresta.bin.
Rodar de novo sempre que o santuário mudar:  python3 nav.py"""
import math, os, struct, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'casa'))
import santuario as S

G = os.path.join(AQUI, '..', '..', 'app', 'src', 'main', 'assets', 'g')
X0, Z0, CEL, W, H = -31.0, 22.0, 0.4, 90, 112
FOLGA = 0.85                        # meia largura do unicórnio, com um pouco de sobra


def colisoes():
    d = open(os.path.join(G, 'floresta.bin'), 'rb').read()
    n = struct.unpack_from('<i', d, 0)[0]
    return [struct.unpack_from('<5f', d, 4 + i * 20) for i in range(n)]


def raio_lago(t):                   # a mesma margem de santuario.construir
    d = math.atan2(math.sin(t), math.cos(t))
    return 1 - .2 * math.exp(-(d / .55) ** 2) + .07 * math.sin(3 * t + .6) + .04 * math.sin(5 * t)


def arcos():                        # os galhos floridos atrás dos ninhos não têm colisão, mas o bicho não passa por dentro
    pts = []
    for nx, nz in S.NINHOS:
        fora = math.atan2(nz - S.ARVORE[1], nx - S.ARVORE[0])
        for i in range(21):
            a = fora + (i / 20 - .5) * 2.0
            pts.append((nx + 2.2 * math.cos(a), nz + 2.2 * math.sin(a)))
    return pts


def mapa():
    col = [c for c in colisoes() if c[4] > .25 and c[0] < 6 and c[1] > -33 and c[2] < 70 and c[3] > 18]
    lx, lz, lax, laz = S.LAGO
    arco = arcos()
    m = bytearray(W * H)
    for j in range(H):
        for i in range(W):
            x, z = X0 + (i + .5) * CEL, Z0 + (j + .5) * CEL
            if not S.dentro(x, z, -.9): continue
            if any(math.hypot(max(c[0] - x, 0, x - c[1]), max(c[2] - z, 0, z - c[3])) < FOLGA for c in col): continue
            t = math.atan2((z - lz) / laz, (x - lx) / lax)
            if math.hypot((x - lx) / lax, (z - lz) / laz) < raio_lago(t) * 1.17 + .35 / min(lax, laz): continue
            if math.hypot(x - S.ARVORE[0], z - S.ARVORE[1]) < 2.6: continue
            if any(math.hypot(x - a, z - b) < .75 for a, b in arco): continue
            m[j * W + i] = 1
    # só fica o maior pedaço ligado (nada de ilhas onde o bicho ficaria preso)
    visto, grupos = set(), []
    for k in range(W * H):
        if m[k] and k not in visto:
            pilha, g = [k], [k]; visto.add(k)
            while pilha:
                a = pilha.pop(); i, j = a % W, a // W
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = i + di, j + dj; b = v * W + u
                    if 0 <= u < W and 0 <= v < H and m[b] and b not in visto: visto.add(b); pilha.append(b); g.append(b)
            grupos.append(g)
    maior = max(grupos, key=len)
    out = bytearray(W * H)
    for k in maior: out[k] = 1
    print('livres', len(maior), 'de', sum(m), '| área %.0f m²' % (len(maior) * CEL * CEL))
    return out, col


if __name__ == '__main__':
    m, _ = mapa()
    with open(os.path.join(G, 'unicornio.nav'), 'wb') as f:
        f.write(struct.pack('<3f2i', X0, Z0, CEL, W, H)); f.write(m)
