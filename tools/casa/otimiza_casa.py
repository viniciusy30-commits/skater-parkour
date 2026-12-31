#!/usr/bin/env python3
"""Otimiza a camada MUNDO do casa.binz do mapa "Minha Casa".

1) Reparte os triângulos em chunks espaciais pequenos (k-d tree): o frustum/distance culling do app só funciona
   quando cada chunk é pequeno (antes eram 65 chunks de até 45 mil triângulos, quase todos sempre visíveis).
2) Cada chunk recebe flags (bit 0 = tem vértices animados no vertex shader; bit 1 = tem folhas caindo), que deixam
   o app usar um shader sem animação nos chunks estáticos.
3) Gera níveis de detalhe (lod.py): erro de ~1 pixel na distância em que entram, fronteiras entre chunks travadas
   (sem rachaduras) e código de material do vértice preservado.

Uso: python3 otimiza_casa.py entrada.binz saida.binz [max_tri=3000] [max_ext=14] [lod|none]
Trailer gravado: MCH4 (chunks, níveis extras; por chunk: first, count, bounds[6], flags, (first, count) por nível extra,
(menor, maior) índice de vértice de cada nível, o completo primeiro)."""
import sys, struct, os
import numpy as np
import casabinz as cb
import lod
import preservar

def flags_anim(c_alpha):
    a = c_alpha.astype(np.float64) / 255.0
    anim = np.zeros(a.shape, bool); leaf = np.zeros(a.shape, bool)
    for v, tol in cb.ANIM_CODES:
        m = np.abs(a - v) < tol
        anim |= m
        if (v, tol) == cb.LEAF: leaf |= m
    return anim, leaf

def kd(cent, ids, max_tri, max_ext, out):
    n = len(ids)
    lo = cent[ids].min(0); hi = cent[ids].max(0); ext = hi - lo
    if n <= max_tri and ext.max() <= max_ext:
        out.append(ids); return
    ax = int(np.argmax(ext))
    if n < 2 or ext[ax] <= 1e-6:
        out.append(ids); return
    if ext.max() > max_ext and n <= max_tri * 2:      # grande demais no espaço: corta no meio do espaço
        cut = (lo[ax] + hi[ax]) / 2
        m = cent[ids, ax] < cut
        if not (m.all() or (~m).all()):
            kd(cent, ids[m], max_tri, max_ext, out); kd(cent, ids[~m], max_tri, max_ext, out); return
    order = np.argsort(cent[ids, ax], kind='stable'); h = n // 2   # pesado demais: corta na mediana
    val = cent[ids[order], ax]
    # não separa os triângulos de uma mesma peça (todos têm o mesmo centro): anda o corte até a troca de valor
    trocas = np.nonzero(val[1:] != val[:-1])[0] + 1
    if len(trocas):
        melhor = int(trocas[np.argmin(np.abs(trocas - h))])
        if n * 0.2 <= melhor <= n * 0.8: h = melhor
    kd(cent, ids[order[:h]], max_tri, max_ext, out); kd(cent, ids[order[h:]], max_tri, max_ext, out)

# camadas da casa (paredes, 2º andar, telhado) que entram no MUNDO: ganham pedaços pequenos, descarte fora da tela,
# ordem de perto para longe (o mapa atrás das paredes nem é pintado) e só as luzes que alcançam cada pedaço
CAMADAS_CASA = (4, 12, 14)
CASA_MIN = np.array([-26.5, 8.8, -13.5]); CASA_MAX = np.array([-5.5, 22.0, 6.5])
ARESTA_CASA = 2.5    # triângulo maior que isso dentro da casa é dividido (mesmo desenho, pedaços menores)
EXT_CASA = 3.5

def na_casa(cent):
    return ((cent >= CASA_MIN) & (cent <= CASA_MAX)).all(1)

def juntar_casa(layers):
    vs = []; ts = []; base = 0
    for i in (cb.MUNDO,) + CAMADAS_CASA:
        L = layers[i]
        if not L.n: continue
        v = np.frombuffer(L.vbo, dtype=cb.VDT); t = np.frombuffer(L.ibo, dtype='<u4').astype(np.int64).reshape(-1, 3)
        if i != cb.MUNDO: assert not (v['c'][:, 3] == 70).any(), 'vidro nas camadas da casa'
        vs.append(v); ts.append(t + base); base += len(v)
        if i != cb.MUNDO: L.vbo = b''; L.ibo = b''; L.n = 0; L.nv = 0
    return np.concatenate(vs), np.concatenate(ts)

def dividir_grandes(V, T):
    """bissecta toda aresta > ARESTA_CASA dos triângulos parados da casa; arestas vizinhas recebem o mesmo ponto médio"""
    anim, _ = flags_anim(V['c'][:, 3])
    meio = {}; novos = []; n = len(V)
    P = V['p']
    alvo = na_casa((P[T[:, 0]].astype(np.float64) + P[T[:, 1]] + P[T[:, 2]]) / 3) & ~anim[T].any(1)
    pos = [tuple(p) for p in P.astype(np.float64)]
    dados = [V[i] for i in range(n)]
    pilha = [tuple(int(x) for x in t) for t in T[alvo]]; prontos = []
    def d2(a, b): return sum((x - y) ** 2 for x, y in zip(pos[a], pos[b]))
    while pilha:
        t = pilha.pop()
        e = [d2(t[k], t[(k + 1) % 3]) for k in range(3)]; k = e.index(max(e))
        if e[k] <= ARESTA_CASA ** 2: prontos.append(t); continue
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        chave = (min(a, b), max(a, b))
        if chave not in meio:
            v = np.zeros((), dtype=cb.VDT)
            v['p'] = (dados[a]['p'] + dados[b]['p']) * np.float32(0.5)
            v['n'] = np.round((dados[a]['n'].astype(float) + dados[b]['n']) / 2)
            v['c'] = np.round((dados[a]['c'].astype(float) + dados[b]['c']) / 2)
            meio[chave] = len(dados); dados.append(v); pos.append(tuple(float(x) for x in v['p']))
        m = meio[chave]
        pilha.append((a, m, c)); pilha.append((m, b, c))
    if len(dados) > n:
        V = np.concatenate([V, np.array(dados[n:], dtype=cb.VDT)])
    return V, np.concatenate([T[~alvo], np.array(prontos, np.int64).reshape(-1, 3)])

# Ilha da Casa: o arco (portal) sai do fim do caminho leste e vai para a entrada sul, ao lado da casa. A cópia vai para a
# camada 13 (vazia), que o app só desenha na Ilha da Casa; no "Minha Casa" o arco continua onde sempre esteve.
CAMADA_ARCO = 13
from lago import construir_lago
ARCO_X, ARCO_Z = -4.0, 15.55     # meio da entrada sul, na linha da cerca (Casa.kt e PlataformaCasa.kt usam os mesmos números)

def copiar_arco(layers):
    M = layers[cb.MUNDO]; A = layers[CAMADA_ARCO]
    assert A.n == 0, 'camada do arco deveria estar vazia'
    V = np.frombuffer(M.vbo, dtype=cb.VDT)
    T = np.frombuffer(M.ibo, dtype='<u4')[:M.n].reshape(-1, 3).astype(np.int64)
    P = V['p'].astype(np.float64)[T]
    d = np.array([-0.41441, 0.91009]); n = np.array([0.91009, 0.41441])     # ao longo do arco / para fora
    rel = P[:, :, [0, 2]] - np.array([24.474, 7.935]); a = rel @ d; b = rel @ n
    x, y, z = P.mean(1).T
    c = V['c'][T[:, 0]]; rgb = c[:, :3] / 255.0
    claro = (rgb[:, 0] > .75) & (rgb[:, 1] > .62); azul = rgb[:, 2] > rgb[:, 0] + .12
    ymin = P[:, :, 1].min(1); ymax = P[:, :, 1].max(1)
    k = ((P[:, :, 0].min(1) > 22.0) & (P[:, :, 0].max(1) < 27.5) & (P[:, :, 2].min(1) > 4.4) & (P[:, :, 2].max(1) < 11.6)
         & (y < 17.2) & (ymin > 8.9) & (ymax > 9.2) & ((y <= 10.85) | claro | azul)
         & (np.abs(a).max(1) < 3.05) & (b.max(1) < .62) & ~((a.mean(1) < -2.66) & (ymax < 11.0)) & (c[:, 3] != 232)
         & ~((c[:, 3] == 24) & (rgb[:, 0] < .6) & (rgb[:, 2] > rgb[:, 0]) & (rgb[:, 2] - rgb[:, 0] < .06)))   # restos do trilho antigo
    assert k.sum() > 1000, ('arco não encontrado', int(k.sum()))
    v = V[T[k].reshape(-1)].copy()
    rel = v['p'][:, [0, 2]].astype(np.float64) - np.array([24.474, 7.935])
    v['p'][:, 0] = ARCO_X - (rel @ d + 0.04); v['p'][:, 2] = ARCO_Z + rel @ n
    nn = v['n'][:, [0, 2]].astype(np.float64)
    v['n'][:, 0] = np.clip(np.round(-(nn @ d)), -127, 127); v['n'][:, 2] = np.clip(np.round(nn @ n), -127, 127)
    A.vbo = v.tobytes(); A.nv = len(v); A.ibo = np.arange(len(v), dtype='<u4').tobytes(); A.n = len(v)
    print(f"arco copiado para a entrada sul: {int(k.sum())} triângulos")

def centros_por_peca(P, idx, cent):
    """peças pequenas (uma folha, um tufo, uma pedrinha) ficam inteiras no mesmo chunk: o lod.py pode simplificá-las
    sem esbarrar na fronteira travada entre chunks"""
    chave = np.round(P.astype(np.float64) * 1000).astype(np.int64)
    _, pid = np.unique(chave, axis=0, return_inverse=True); pid = pid.reshape(-1)
    M = lod.Malha.__new__(lod.Malha); M.P = np.zeros((pid.max() + 1, 3)); M.W = pid[idx]
    comp = M.componentes()[M.W[:, 0]]
    lo = np.full((len(M.P), 3), 1e9); hi = -lo
    for k in range(3):
        np.minimum.at(lo, comp, P[idx[:, k]]); np.maximum.at(hi, comp, P[idx[:, k]])
    tam = (hi - lo)[comp].max(1)
    return np.where((tam < 1.6)[:, None], (hi + lo)[comp] / 2, cent).astype(np.float32)

# v43: tudo perde triângulos, menos a casa e as árvores da plataforma dela (preservar.py).
# Mesmos campos de NIVEIS em lod.py: erro, miúdo, fica, copa, fica_copa, erro da copa, quadradinho.
BASE_LEVE = (0.11, 0.4, 0.36, 1.0, 0.42, 0.18, 0.65, 1, True, (1.3, 5.0), 2.2)
# v47: árvores da plataforma também aliviam, com erro mínimo: as bolas das copas viram 20 faces (mantendo o formato
# amassado) e ficam 7 de cada 10 florzinhas. A casa continua intacta.
ARVORE_LEVE = (0.012, 0.0, 0.55, 0.8, 0.68, 0.02, 0.45, 1, False, (0.16, 3.0), 1.7)

def e_hera(V):
    if not os.path.exists(preservar.ARQUIVO_HERA): return np.zeros(len(V), bool)
    return np.isin(preservar.chaves(V['p']), np.load(preservar.ARQUIVO_HERA))

def aliviar(V, T):
    if not os.path.exists(preservar.ARQUIVO):
        print('AVISO: sem a lista de peças preservadas (rode o gen_casa.py antes); mapa sem redução'); return V, T
    marcado = np.isin(preservar.chaves(V['p']), np.load(preservar.ARQUIVO))
    cent = V['p'][T].astype(np.float64).mean(1)
    _, folhas = flags_anim(V['c'][:, 3])
    hera = e_hera(V)[T].all(1)
    fica = na_casa(cent) | folhas[T].any(1)     # folha que cai depende da posição exata
    hera &= ~fica
    fica = fica | hera
    hera = np.zeros(len(T), bool)
    arvore = marcado[T].all(1) & ~fica & ~hera
    total = int(fica.sum()); partes = [T[fica]]
    for grupo, regra in ((arvore, ARVORE_LEVE), (~fica & ~arvore & ~hera, BASE_LEVE)):
        trav = np.zeros(len(V), bool); trav[T[~grupo].reshape(-1)] = True    # a emenda entre os grupos não se mexe
        P, N, C, R, _ = lod.Malha(V['p'], V['n'], V['c'], T[grupo], trav[:len(V)]).simplificar(*regra)
        novo = np.zeros(len(P), dtype=cb.VDT); novo['p'] = P; novo['n'] = N; novo['c'] = C
        partes.append(R + len(V)); total += len(R)
        print(f"  grupo: {int(grupo.sum())} -> {len(R)}")
        V = np.concatenate([V, novo]); marcado = np.zeros(len(V), bool)
    print(f"mapa leve: {len(T)} -> {total} tris (casa intacta {int(fica.sum())})")
    return V, np.concatenate(partes)

def construir(layers, max_tri, max_ext):
    M = layers[cb.MUNDO]
    V, idx = aliviar(*dividir_grandes(*juntar_casa(layers)))
    P = V['p']
    cent = (P[idx[:, 0]] + P[idx[:, 1]] + P[idx[:, 2]]) / 3.0
    folhas = []
    casa = na_casa(cent)
    cent = centros_por_peca(P, idx, cent)
    kd(cent, np.nonzero(~casa)[0], max_tri, max_ext, folhas)
    kd(cent, np.nonzero(casa)[0], max_tri, EXT_CASA, folhas)
    folhas.sort(key=lambda ids: (round(float(cent[ids, 0].mean()) / 20), round(float(cent[ids, 2].mean()) / 20), float(cent[ids, 1].mean())))
    novoV = []; novoI = []; chunks = []; base = 0; first = 0
    anim_v, leaf_v = flags_anim(V['c'][:, 3])
    for ids in folhas:
        t = idx[ids].reshape(-1)
        u, primeiro, inv = np.unique(t, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        ordem = np.argsort(primeiro, kind='stable')          # vértices na ordem do primeiro uso: boa localidade no cache
        rank = np.empty_like(ordem); rank[ordem] = np.arange(len(ordem))
        sel = u[ordem]
        vv = V[sel]
        ni = (rank[inv] + base).astype('<u4')
        pp = vv['p']
        bounds = list(pp.min(0)) + list(pp.max(0))
        fl = 0
        if anim_v[sel].any(): fl |= 1
        if leaf_v[sel].any(): fl |= 2
        chunks.append((first, len(ni), bounds, fl))
        novoV.append(vv); novoI.append(ni)
        base += len(vv); first += len(ni)
    return np.concatenate(novoV), np.concatenate(novoI), chunks

def vertices_travados(V, T, tri_chunk):
    """vértice travado = a posição aparece em triângulos de mais de um chunk (fronteira entre chunks)"""
    P = V['p'].astype(np.float64)
    pk = np.round(P / 1e-3).astype(np.int64)
    _, pid = np.unique(pk, axis=0, return_inverse=True)
    pid = pid.reshape(-1)
    pares = np.unique(np.stack([pid[T].reshape(-1), np.repeat(tri_chunk, 3)], axis=1), axis=0)
    cont = np.bincount(pares[:, 0], minlength=pid.max() + 1)
    return cont[pid] > 1

# (erro máximo em m, tamanho das miudezas, fração que fica, tamanho dos tufos de folhas, fração deles que fica,
#  erro máximo nas copas, quadradinho de agrupamento, semente, por cor, bolinhas (octaedro até, icosaedro até), quanto a
#  miudeza que fica pode crescer).
# O app usa o nível 1 além de ~13 m, o 2 além de ~28 m, o 3 além de ~55 m e o 4 além de ~80 m.
# No 3 e no 4 a casa repete o 2.
NIVEIS = ((0.05, 0.3, 0.3, 0.9, 0.36, 0.09, 0.7, 1, True, (1.3, 5.0), 2.2),
          (0.12, 0.6, 0.2, 1.3, 0.24, 0.2, 1.1, 1, True, (2.4, 7.0), 2.5),
          (0.3, 0.9, 0.16, 2.0, 0.17, 0.45, 1.6, 1, True, (4.5, 8.0), 2.7),
          # nível 4, só além de ~80 m
          (0.5, 1.2, 0.14, 2.6, 0.13, 0.8, 2.0, 1, True, (6.0, 9.0), 2.8))

NIVEIS_HERA = ((0.016, 0.12, 0.5, 0.34, 0.62, 0.042, 0.45, 1, False, (0.28, 1.3), 1.8),
               (0.05, 0.3, 0.3, 0.8, 0.34, 0.11, 0.7, 1, False, (1.3, 5.0), 2.0),
               (0.17, 0.6, 0.24, 1.3, 0.26, 0.3, 1.3, 1, False, (3.0, 7.0), 2.4),
               (0.3, 0.6, 0.24, 2.0, 0.18, 0.5, 1.3, 1, False, (4.5, 8.0), 2.4))

def construir_lods(V2, I2, chunks):
    """devolve (vértices com os novos no fim, índices extras, faixas por nível)"""
    T = I2.reshape(-1, 3).astype(np.int64)
    tri_chunk = np.repeat(np.arange(len(chunks)), [c[1] // 3 for c in chunks])
    trav = vertices_travados(V2, T, tri_chunk)
    q_ = V2['p']   # v50: o piso do deque também não se deforma de longe
    trav = trav | ((q_[:, 0] > -2.95) & (q_[:, 0] < 2.55) & (q_[:, 2] > -29.0) & (q_[:, 2] < -23.3) & (q_[:, 1] > 8.95) & (q_[:, 1] < 9.15))
    # v47: a hera é simplificada à parte, com os mesmos números de antes (v43), para não rarear
    eh = e_hera(V2)[T].all(1); ih = np.nonzero(eh)[0]; io = np.nonzero(~eh)[0]
    M = lod.Malha(V2['p'], V2['n'], V2['c'], T[io], trav)
    MH = lod.Malha(V2['p'], V2['n'], V2['c'], T[ih], trav)
    V = V2; base = len(I2); blocos = []; niveis = []
    # a casa (paredes, telhado, ripas) não usa o nível mais grosso: abria buracos. Nele ela repete o nível anterior
    casa = np.array([bool(na_casa((np.array(c[2][:3]) + np.array(c[2][3:]))[None] / 2)[0]) for c in chunks])
    for n_nivel, nivel in enumerate(NIVEIS):
        P, N, C, R, orig = M.simplificar(*nivel)
        PH, NH, CH_, RH, oh = MH.simplificar(*NIVEIS_HERA[n_nivel])
        R = np.concatenate([R, RH + len(P)]); orig = np.concatenate([io[orig], ih[oh]])
        P = np.concatenate([P, PH]); N = np.concatenate([N, NH]); C = np.concatenate([C, CH_])
        novo = np.zeros(len(P), dtype=cb.VDT); novo['p'] = P; novo['n'] = N; novo['c'] = C
        # reaproveita o vértice que já existe; só os que mudaram de lugar entram no fim
        nb = novo.dtype.itemsize
        tudo = np.concatenate([V, novo])
        _, prim, inv = np.unique(np.frombuffer(tudo.tobytes(), dtype='V%d' % nb), return_index=True, return_inverse=True)
        para = prim[inv.reshape(-1)][len(V):]
        extra = np.unique(para[para >= len(V)])
        final = para.copy(); m = para >= len(V)
        final[m] = len(V) + np.searchsorted(extra, para[m])
        V = np.concatenate([V, tudo[extra]])
        tc = tri_chunk[orig]
        R = final[R]
        if n_nivel >= 2:
            ant_R, ant_tc = anterior
            R = np.concatenate([R[~casa[tc]], ant_R[casa[ant_tc]]]); tc = np.concatenate([tc[~casa[tc]], ant_tc[casa[ant_tc]]])
        o = np.argsort(tc, kind='stable')
        R = R[o]; tc = tc[o]
        anterior = (R, tc)
        cont = np.bincount(tc, minlength=len(chunks))
        ini = np.concatenate([[0], np.cumsum(cont)[:-1]])
        niveis.append([(int(base + ini[k] * 3), int(cont[k] * 3)) for k in range(len(chunks))])
        blocos.append(R.reshape(-1).astype('<u4')); base += R.size
    return V, np.concatenate(blocos), niveis

def juntar_por_chunk(V, I, chunks, niveis):
    """reordena os vértices por chunk (lod.agrupar_vertices); os índices ficam nas mesmas posições do IBO"""
    onde = [[(c[0], c[1])] + [nivel[k] for nivel in niveis] for k, c in enumerate(chunks)]
    V2, idx, faixas = lod.agrupar_vertices(V, [[I[a:a + q].astype(np.int64) for a, q in o] for o in onde])
    I2 = np.zeros(len(I), '<u4')
    for o, partes in zip(onde, idx):
        for (a, q), t in zip(o, partes): I2[a:a + q] = t
    return V2, I2, faixas

def trailer_mch4(chunks, lods, faixas):
    b = bytearray(b'MCH4' + struct.pack('<ii', len(chunks), len(lods)))
    for k, (first, cnt, bd, fl) in enumerate(chunks):
        b += struct.pack('<ii6fi', first, cnt, *[float(x) for x in bd], fl)
        for nivel in lods: b += struct.pack('<ii', *nivel[k])
        for faixa in faixas[k]: b += struct.pack('<ii', *faixa)   # menor e maior vértice de cada nível
    return bytes(b)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    max_tri = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    max_ext = float(sys.argv[4]) if len(sys.argv) > 4 else 14.0
    # 5º argumento: "lod" gera os níveis de detalhe (lod.py); "none" (padrão) deixa só a geometria completa
    com_lod = len(sys.argv) > 5 and sys.argv[5] == "lod"
    layers, tr = cb.ler(src)
    copiar_arco(layers)
    construir_lago(layers)
    V2, I2, ch = construir(layers, max_tri, max_ext)
    M = layers[cb.MUNDO]
    n0 = len(I2) // 3
    V2, extra, niveis = construir_lods(V2, I2, ch) if com_lod else (V2, np.zeros(0, '<u4'), [])
    for k, nivel in enumerate(niveis):
        tot = sum(n[1] for n in nivel) // 3
        print(f"  LOD{k+1}: {tot} tris ({100*tot/n0:.1f}% do completo)")
    I2, extra_n = np.concatenate([I2, extra]).astype('<u4'), len(extra)
    V2, I2, faixas = juntar_por_chunk(V2, I2, ch, niveis)
    M.ibo = I2.tobytes(); M.n = len(I2)
    M.vbo = V2.tobytes(); M.nv = len(V2)
    cb.escrever(dst, layers, trailer_mch4(ch, niveis, faixas))
    tri = [c[1] // 3 for c in ch]
    print(f"chunks={len(ch)} verts={len(V2)} tris/chunk min={min(tri)} med={sorted(tri)[len(tri)//2]} max={max(tri)} bytes={os.path.getsize(dst)/1e6:.1f}MB")
