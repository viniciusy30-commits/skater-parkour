#!/usr/bin/env python3
"""Otimiza a camada MUNDO do casa.binz do mapa "Minha Casa".

1) Reparte os triângulos em chunks espaciais pequenos (k-d tree): o frustum/distance culling do app só funciona
   quando cada chunk é pequeno (antes eram 65 chunks de até 45 mil triângulos, quase todos sempre visíveis).
2) Cada chunk recebe flags (bit 0 = tem vértices animados no vertex shader; bit 1 = tem folhas caindo), que deixam
   o app usar um shader sem animação nos chunks estáticos.
3) Gera níveis de detalhe (LOD) por agrupamento de vértices, travando os vértices de fronteira entre chunks
   (sem rachaduras) e mantendo o código de material do vértice.

Uso: python3 otimiza_casa.py entrada.binz saida.binz [max_tri=3000] [max_ext=14] [celulas_lod=0.5,1.0]
Trailer gravado: MCH3 (chunks, níveis extras; por chunk: first, count, bounds[6], flags, (first, count) por nível extra)."""
import sys, struct, os
import numpy as np
import casabinz as cb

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

def construir(layers, max_tri, max_ext):
    M = layers[cb.MUNDO]
    V, idx = dividir_grandes(*juntar_casa(layers))
    P = V['p']
    cent = (P[idx[:, 0]] + P[idx[:, 1]] + P[idx[:, 2]]) / 3.0
    folhas = []
    casa = na_casa(cent)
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

def representantes(V, travado, cell):
    """rep[v] = vértice que substitui v neste nível (travados representam a si mesmos; o representante tem o código de material majoritário)"""
    P = V['p'].astype(np.float64); code = V['c'][:, 3].astype(np.int64); nv = len(P)
    k = np.floor(P / cell).astype(np.int64); k -= k.min(0)
    s = k.max(0) + 1
    key = (k[:, 0] * s[1] + k[:, 1]) * s[2] + k[:, 2]
    key = np.where(travado, -(np.arange(nv, dtype=np.int64) + 1), key)
    u, cid = np.unique(key, return_inverse=True); cid = cid.reshape(-1); nc = len(u)
    cnt = np.bincount(cid, minlength=nc).astype(np.float64)
    cen = np.stack([np.bincount(cid, weights=P[:, i], minlength=nc) / cnt for i in range(3)], axis=1)
    d2 = ((P - cen[cid]) ** 2).sum(1)
    cc = cid * 256 + code
    uu, ci = np.unique(cc, return_counts=True)
    cl = uu // 256; cod = uu % 256
    o = np.lexsort((-ci, cl)); cl, cod, ci = cl[o], cod[o], ci[o]
    prim = np.r_[True, cl[1:] != cl[:-1]]
    maj = np.zeros(nc, np.int64); maj[cl[prim]] = cod[prim]
    ok = code == maj[cid]
    idx = np.nonzero(ok)[0]
    o = np.lexsort((d2[idx], cid[idx])); idx = idx[o]
    prim = np.r_[True, cid[idx][1:] != cid[idx][:-1]]
    repc = np.full(nc, -1, np.int64); repc[cid[idx][prim]] = idx[prim]
    assert (repc >= 0).all()
    return repc[cid]

def construir_lods(V2, I2, chunks, celulas):
    T = I2.reshape(-1, 3)
    tri_chunk = np.repeat(np.arange(len(chunks)), [c[1] // 3 for c in chunks])
    trav = vertices_travados(V2, T, tri_chunk)
    base = len(I2); blocos = []; niveis = []
    for cell in celulas:
        rep = representantes(V2, trav, cell)
        R = rep[T]
        ok = (R[:, 0] != R[:, 1]) & (R[:, 1] != R[:, 2]) & (R[:, 0] != R[:, 2])
        R = R[ok]; tc = tri_chunk[ok]
        chave = np.column_stack([tc, np.sort(R, axis=1)])
        _, first = np.unique(chave, axis=0, return_index=True)
        first.sort()                                   # mantém a ordem original (agrupada por chunk)
        R = R[first]; tc = tc[first]
        cont = np.bincount(tc, minlength=len(chunks))
        ini = np.concatenate([[0], np.cumsum(cont)[:-1]])
        # chunk que ficou sem nenhum triângulo no LOD: faixa vazia (o app desenha nada para ele nesse nível)
        niveis.append([(int(base + ini[k] * 3), int(cont[k] * 3)) for k in range(len(chunks))])
        blocos.append(R.reshape(-1).astype('<u4')); base += R.size
    return np.concatenate(blocos), niveis

def trailer_mch3(chunks, lods):
    b = bytearray(b'MCH3' + struct.pack('<ii', len(chunks), len(lods)))
    for k, (first, cnt, bd, fl) in enumerate(chunks):
        b += struct.pack('<ii6fi', first, cnt, *[float(x) for x in bd], fl)
        for nivel in lods: b += struct.pack('<ii', *nivel[k])
    return bytes(b)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    max_tri = int(sys.argv[3]) if len(sys.argv) > 3 else 3000
    max_ext = float(sys.argv[4]) if len(sys.argv) > 4 else 14.0
    # 5º argumento: tamanhos de célula dos níveis de detalhe, ou "none" (padrão) para não gerar nenhum (geometria sempre completa)
    celulas = [float(x) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 and sys.argv[5] != "none" else []
    layers, tr = cb.ler(src)
    copiar_arco(layers)
    construir_lago(layers)
    V2, I2, ch = construir(layers, max_tri, max_ext)
    M = layers[cb.MUNDO]
    assert len(I2) >= M.n, (len(I2), M.n)
    extra, niveis = construir_lods(V2, I2, ch, celulas) if celulas else (np.zeros(0, '<u4'), [])
    for k, c in enumerate(celulas):
        tot = sum(n[1] for n in niveis[k]) // 3
        print(f"  LOD{k+1} (celula {c}): {tot} tris ({100*tot/(len(I2)//3):.1f}% do LOD0)")
    M.ibo = np.concatenate([I2, extra]).tobytes(); M.n = len(M.ibo) // 4
    M.vbo = V2.tobytes(); M.nv = len(V2)
    cb.escrever(dst, layers, trailer_mch3(ch, niveis))
    tri = [c[1] // 3 for c in ch]
    print(f"chunks={len(ch)} verts={len(V2)} tris/chunk min={min(tri)} med={sorted(tri)[len(tri)//2]} max={max(tri)} bytes={os.path.getsize(dst)/1e6:.1f}MB")
