#!/usr/bin/env python3
"""Roda no build: converte o floresta.bin em malha indexada com 3 níveis de detalhe (lod.py).
De perto é exatamente a mesma geometria. Antes o miúdo (flores, capim) SUMIA além de 30 m e reaparecia ao chegar;
agora cada quadrado do chão tem perto/meio/longe e nada some: longe ficam menos peças, um pouco maiores.

Saída (mesmo arquivo, gzip): 'FLD2'; int32 ncol, ncol x 5 f32; int32 npedaços, por pedaço: caixa 6 f32 + 3 x (primeiro índice,
quantos, menor vértice, maior vértice); int32 nspots x 6 f32; int32 nluzes x 3 f32; int32 nmodelos x 3 níveis x 4 int32;
int32 nárvores x (x, z, modelo, raio, altura); int32 nvert, vértices de 20 B; int32 nidx, índices uint32.
Se o arquivo já está convertido, não faz nada."""
import gzip, os, struct, sys
import numpy as np
import lod

VDT = np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('pad', 'i1'), ('c', 'u1', 4)])
CELULA = 9.0
# (erro, miúdo, fica, copa, fica_copa, erro da copa, quadradinho)
CHAO = ((0.04, 0.35, 0.40, 0.7, 0.50, None, 0.7), (0.10, 0.75, 0.27, 1.3, 0.34, None, 1.2))
# copas e moitas em forma de bolinha: ao longe viram sólidos de 20 ou 8 faces (lod.py)
BOLAS_CHAO = ((0.3, 1.2), (1.4, 4.0))
ARVORE_PERTO = (0.030, 0.25, 0.55, 0.8, 0.55)
# v43: o chão de perto também entra reduzido
CHAO_PERTO = (0.035, 0.28, 0.45, 0.65, 0.55, None, 0.65)
ARVORE_MEIO = (0.035, 0.30, 0.60, 0.9, 0.70)


def unicos(a):
    _, prim, inv = np.unique(np.frombuffer(a.tobytes(), dtype='V20'), return_index=True, return_inverse=True)
    return a[prim], inv.reshape(-1)


def simplificar(V, T, trav, nivel, bolas=None):
    """devolve (vértices novos, triângulos, triângulo de origem)"""
    m = lod.Malha(V['p'], V['n'], V['c'], T, trav)
    P, N, C, R, orig = m.simplificar(*nivel, por_cor=True, bolas=bolas)
    novo = np.zeros(len(P), VDT); novo['p'] = P; novo['n'] = N; novo['c'] = C
    return novo, R, orig


def converter(caminho):
    b = open(caminho, 'rb').read()
    if b[:2] == b'\x1f\x8b': print('floresta: já tem níveis de detalhe'); return
    o = 0
    def le(f):
        nonlocal o
        r = struct.unpack_from('<' + f, b, o); o += struct.calcsize('<' + f); return r
    ncol = le('i')[0]; col = b[o:o + ncol * 20]; o += ncol * 20
    ped = [le('6f3i') for _ in range(le('i')[0])]
    total = le('i')[0]; A = np.frombuffer(b, VDT, total, o); o += total * 20
    ini = o; ns = le('i')[0]; o += ns * 24; nl = le('i')[0]; o += nl * 12; meio = b[ini:o]
    modelos = [le('6i') for _ in range(le('i')[0])]
    arvores = b[o:]

    # ---- chão: junta o "sempre" e o "detalhe" do mesmo quadrado
    celulas = {}
    for p in ped:
        if p[8] == 2: continue
        k = (int((p[0] + p[3]) / 2 // CELULA), int((p[2] + p[5]) / 2 // CELULA))
        celulas.setdefault(k, []).append(p)
    chaves = sorted(celulas); m = len(chaves)
    partes = [np.concatenate([A[p[6]:p[6] + p[7]] for p in celulas[k]]) for k in chaves]
    caixas = [np.r_[a['p'].min(0), a['p'].max(0)] for a in partes]
    dono = np.repeat(np.arange(m), [len(a) // 3 for a in partes])
    V, inv = unicos(np.concatenate(partes)); T = inv.reshape(-1, 3)
    chave = np.round(V['p'].astype(np.float64) * 1000).astype(np.int64)
    _, pid = np.unique(chave, axis=0, return_inverse=True); pid = pid.reshape(-1)
    pares = np.unique(pid[T].reshape(-1) * m + np.repeat(dono, 3))
    trav = (np.bincount(pares // m, minlength=pid.max() + 1) > 1)[pid]
    niveis = []
    V0, T0 = V, T
    for nivel, bolas in zip((CHAO_PERTO,) + CHAO, ((0.3, 1.2),) + BOLAS_CHAO):
        novo, R, orig = simplificar(V0, T0, trav, nivel, bolas)
        base = len(V); V = np.concatenate([V, novo])
        tc = dono[orig]; ordem = np.argsort(tc, kind='stable')
        niveis.append((R[ordem] + base, tc[ordem]))
    V, inv = unicos(V)
    idx = [inv[t] for t, _ in niveis]
    grupos = []
    cortes = [np.r_[0, np.cumsum(np.bincount(tc, minlength=m))] for _, tc in niveis]
    for k in range(m):
        grupos.append([t[c[k]:c[k + 1]].reshape(-1) for t, c in zip(idx, cortes)])
    contagem = [sum(len(g[n]) for g in grupos) // 3 for n in range(3)]

    # ---- árvores: cada modelo, em 3 níveis, é um "grupo" a mais
    cont_arv = []
    for f in modelos:
        lv = []
        for n, regra in ((0, ARVORE_PERTO), (1, ARVORE_MEIO), (2, None)):
            a = A[f[n * 2]:f[n * 2] + f[n * 2 + 1]]
            Va, inv = unicos(a); Ta = inv.reshape(-1, 3)
            if regra: Va, Ta, _ = simplificar(Va, Ta, np.zeros(len(Va), bool), regra, (0.3, 1.2))
            base = len(V); V = np.concatenate([V, Va]); lv.append(Ta.reshape(-1) + base)
        grupos.append(lv); cont_arv.append([len(x) // 3 for x in lv])

    # vértices de cada pedaço/modelo juntos na memória (lod.py)
    V, novos, extremos = lod.agrupar_vertices(V, grupos)
    todos = []; faixas = []; base = 0
    for g in novos:
        f = []
        for t in g:
            f.append((base, len(t))); base += len(t); todos.append(t)
        faixas.append(f)
    todos = np.concatenate(todos).astype('<u4')

    def quatro(i):
        return b''.join(struct.pack('<4i', ini_, n_, *e) for (ini_, n_), e in zip(faixas[i], extremos[i]))
    with gzip.open(caminho + '.tmp', 'wb', compresslevel=6) as f:
        f.write(b'FLD2' + struct.pack('<i', ncol) + col + struct.pack('<i', m))
        for k in range(m): f.write(struct.pack('<6f', *caixas[k]) + quatro(k))
        f.write(meio)
        f.write(struct.pack('<i', len(modelos)))
        for i in range(len(modelos)): f.write(quatro(m + i))
        f.write(arvores)
        f.write(struct.pack('<i', len(V))); f.write(V.tobytes())
        f.write(struct.pack('<i', len(todos))); f.write(todos.tobytes())
    os.replace(caminho + '.tmp', caminho)
    print('floresta: chão por nível', contagem, '| árvores por modelo', cont_arv[:3],
          '| vértices', len(V), '| %.1f MB' % (os.path.getsize(caminho) / 1e6))


if __name__ == '__main__':
    converter(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g', 'floresta.bin'))
