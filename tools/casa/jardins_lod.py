#!/usr/bin/env python3
"""Roda no build (depois do mapa): converte o jardins.bin em malha indexada com 4 níveis de detalhe (lod.py).
A geometria de perto é exatamente a mesma; longe da câmera entram versões com erro de ~1 pixel.

Saída (no mesmo arquivo, comprimida com gzip): 'JLD3'; int32 ncol, ncol x 5 f32; int32 npedaços, por pedaço: caixa 6 f32 + 4 x (primeiro índice,
quantos, menor vértice, maior vértice); int32 nvert, vértices de 20 B; int32 nidx, índices uint32. Se o arquivo já está convertido, não faz nada."""
import gzip, os, struct, sys
import numpy as np
import lod

VDT = np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('pad', 'i1'), ('c', 'u1', 4)])
# mesmos campos de NIVEIS em otimiza_casa.py
# v43: até de perto os jardins entram reduzidos (menos florzinhas/folhas, um pouco maiores)
# v47: metade dos triângulos em todos os níveis (bolinhas viram sólidos de 20/8 faces; miudezas que ficam crescem um pouco)
PERTO = (0.045, 0.45, 0.3, 1.0, 0.3, 0.09, 0.9, 1, False, (0.2, 3.0), 2.3)
NIVEIS = ((0.06, 0.4, 0.2, 1.0, 0.25, 0.12, 0.85, 1, True, (0.8, 5.0), 2.3),
          (0.12, 0.6, 0.13, 1.3, 0.18, 0.2, 1.2, 1, True, (2.4, 6.0), 2.6),
          (0.3, 0.9, 0.1, 1.8, 0.12, 0.45, 1.8, 1, True, (3.5, 8.0), 2.8))


def unicos(a):
    _, prim, inv = np.unique(np.frombuffer(a.tobytes(), dtype='V20'), return_index=True, return_inverse=True)
    return a[prim], inv.reshape(-1)


def converter(caminho):
    b = open(caminho, 'rb').read()
    if b[:2] == b'\x1f\x8b': print('jardins: já tem níveis de detalhe'); return
    ncol = struct.unpack_from('<i', b, 0)[0]; o = 4 + ncol * 20
    col = b[4:o]
    m = struct.unpack_from('<i', b, o)[0]; o += 4
    ped = [struct.unpack_from('<6f2i', b, o + i * 32) for i in range(m)]; o += m * 32
    n = struct.unpack_from('<i', b, o)[0]; o += 4
    a = np.frombuffer(b, VDT, n, o)
    V, inv = unicos(a)
    T = inv.reshape(-1, 3)
    dono = np.zeros(len(T), np.int64)
    for k, p in enumerate(ped): dono[p[6] // 3:(p[6] + p[7]) // 3] = k
    # fronteira entre pedaços (posição usada por dois pedaços) não se mexe
    chave = np.round(V['p'].astype(np.float64) * 1000).astype(np.int64)
    _, pid = np.unique(chave, axis=0, return_inverse=True); pid = pid.reshape(-1)
    pares = np.unique(pid[T].reshape(-1) * m + np.repeat(dono, 3))
    trav = (np.bincount(pares // m, minlength=pid.max() + 1) > 1)[pid]

    malha = lod.Malha(V['p'], V['n'], V['c'], T, trav)
    niveis = []
    for nivel in (PERTO,) + NIVEIS:
        P, N, C, R, orig = malha.simplificar(*nivel)
        novo = np.zeros(len(P), VDT); novo['p'] = P; novo['n'] = N; novo['c'] = C
        base = len(V); V = np.concatenate([V, novo])
        tc = dono[orig]; ordem = np.argsort(tc, kind='stable')
        niveis.append((R[ordem] + base, tc[ordem]))

    # junta vértices repetidos e joga fora os que ninguém usa
    V, inv = unicos(V)
    todos = np.concatenate([inv[t.reshape(-1)] for t, _ in niveis])
    usados, todos = np.unique(todos, return_inverse=True)
    V = V[usados]; todos = todos.reshape(-1).astype('<u4')
    faixas = []; base = 0
    for t, tc in niveis:
        cont = np.bincount(tc, minlength=m) * 3; ini = base + np.r_[0, np.cumsum(cont)[:-1]]
        faixas.append((ini, cont)); base += t.size
    # vértices de cada pedaço juntos na memória (os índices ficam nas mesmas posições)
    V, idx, extremos = lod.agrupar_vertices(V, [[todos[ini[k]:ini[k] + cont[k]].astype(np.int64) for ini, cont in faixas] for k in range(m)])
    for k in range(m):
        for (ini, cont), t in zip(faixas, idx[k]): todos[ini[k]:ini[k] + cont[k]] = t

    with gzip.open(caminho + '.tmp', 'wb', compresslevel=6) as f:
        f.write(b'JLD3' + struct.pack('<i', ncol) + col + struct.pack('<i', m))
        for k, p in enumerate(ped):
            f.write(struct.pack('<6f', *p[:6]))
            for (ini, cont), e in zip(faixas, extremos[k]): f.write(struct.pack('<4i', int(ini[k]), int(cont[k]), *e))
        f.write(struct.pack('<i', len(V))); f.write(V.tobytes())
        f.write(struct.pack('<i', len(todos))); f.write(todos.tobytes())
    os.replace(caminho + '.tmp', caminho)
    tris = [len(t) for t, _ in niveis]
    print('jardins: triângulos por nível', tris, '| vértices', len(V), '| %.1f MB' % (os.path.getsize(caminho) / 1e6))


if __name__ == '__main__':
    converter(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g', 'jardins.bin'))
