# -*- coding: utf-8 -*-
"""Níveis de detalhe que não se notam (só numpy, roda no build).

Cada nível só entra longe da câmera, onde o erro dele é da ordem de 1 pixel:
  1) peças grandes: colapso de arestas com erro máximo `erro` (metros); bordas e trocas de cor são preservadas;
  2) miudezas soltas (folhinhas, pétalas, capim): fica uma parte delas, aumentadas para cobrir a mesma área.
Vértices "travados" (fronteira entre pedaços) nunca saem do lugar: pedaços em níveis diferentes não abrem fresta."""
import numpy as np

COPA = 10              # tufos de folhas das árvores
FOLHA_CAI = 8          # código de material das folhas que caem: o shader depende da posição exata (não mexer)


def _solidos():
    """octaedro (8 triângulos) e icosaedro (20), raio 1, faces para fora"""
    o = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    of = np.array([(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)])
    f = (1 + 5 ** .5) / 2
    i = np.array([(-1, f, 0), (1, f, 0), (-1, -f, 0), (1, -f, 0), (0, -1, f), (0, 1, f), (0, -1, -f), (0, 1, -f),
                  (f, 0, -1), (f, 0, 1), (-f, 0, -1), (-f, 0, 1)], float) / (1 + f * f) ** .5
    jf = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                   (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    return (o, of), (i, jf)


OCTA, ICOSA = _solidos()


def _ids(chave):
    """id denso por linha igual"""
    o = np.lexsort(chave.T[::-1]); s = chave[o]
    novo = np.r_[True, (s[1:] != s[:-1]).any(1)]
    ids = np.empty(len(o), np.int64); ids[o] = np.cumsum(novo) - 1
    return ids, o[novo]


class Malha:
    def __init__(self, P, N, C, T, travado):
        """P (n,3) float, N (n,3) int8, C (n,4) uint8, T (t,3) índices, travado (n,) bool"""
        self.P0, self.N0, self.C0 = P.astype(np.float64), N.astype(np.float64), C
        chave = np.column_stack([np.round(self.P0 * 1000).astype(np.int64), C[:, 3].astype(np.int64), (C[:, :3] >> 3).astype(np.int64)])
        wid, prim = _ids(chave)
        self.P = self.P0[prim]
        self.code = C[prim, 3].astype(np.int64)
        self.rep = prim
        n = len(prim)
        self.trav = np.zeros(n, bool); np.logical_or.at(self.trav, wid, travado)
        self.trav |= self.code == FOLHA_CAI
        W = wid[T]
        ok = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])
        self.tri_orig = np.nonzero(ok)[0]
        self.W = W[ok]
        # vértices originais de cada vértice soldado (para recuperar a normal certa nas quinas)
        o = np.argsort(wid, kind='stable')
        self.ini = np.searchsorted(wid[o], np.arange(n)); self.qt = np.bincount(wid, minlength=n); self.orig = o

    def componentes(self):
        n = len(self.P); r = np.arange(n)
        a = self.W[:, [0, 1, 2]].reshape(-1); b = self.W[:, [1, 2, 0]].reshape(-1)
        while True:
            ra, rb = r[a], r[b]
            m = np.minimum(ra, rb)
            novo = r.copy()
            np.minimum.at(novo, ra, m); np.minimum.at(novo, rb, m)
            while True:
                q = novo[novo]
                if np.array_equal(q, novo): break
                novo = q
            if np.array_equal(novo, r): return r
            r = novo

    def simplificar(self, erro, miudo, fica, copa=0.0, fica_copa=1.0, erro_copa=None, celula=0.45, semente=1, por_cor=False,
                    bolas=None, cresce=1.8):
        """copa/fica_copa: o mesmo das miudezas, mas para os tufos de folhas das árvores (material 10)"""
        P = self.P; W = self.W; n = len(P)
        comp = self.componentes()
        usados = np.zeros(n, bool); usados[W.reshape(-1)] = True
        lo = np.full((n, 3), np.inf); hi = np.full((n, 3), -np.inf)
        np.minimum.at(lo, comp[usados], P[usados]); np.maximum.at(hi, comp[usados], P[usados])
        diag = np.linalg.norm(np.where(np.isfinite(hi - lo), hi - lo, 0), axis=1)
        tc = comp[W[:, 0]]
        preso = np.zeros(n, bool); np.logical_or.at(preso, comp, self.trav)
        area = np.linalg.norm(np.cross(P[W[:, 1]] - P[W[:, 0]], P[W[:, 2]] - P[W[:, 0]]), axis=1) / 2

        # ---- miudezas: agrupa por quadradinho e material, fica uma parte, do mesmo tamanho de área total
        folha = self.code[W[:, 0]] == COPA
        fino = (diag[tc] < np.where(folha, max(copa, miudo), miudo)) & ~preso[tc]
        escala = np.ones(n); descarta = np.zeros(n, bool); centro = np.zeros((n, 3))
        cs = np.unique(tc[fino])
        if len(cs):
            ac = np.bincount(tc[fino], weights=area[fino], minlength=n)
            centro[cs] = (lo[cs] + hi[cs]) / 2
            chaves = [np.floor(centro[cs] / celula).astype(np.int64), self.code[cs]]
            if por_cor: chaves.append(self.C0[self.rep[cs], :3].astype(np.int64) >> 6)   # pétala não some no lugar do caule
            grupo, _ = _ids(np.column_stack(chaves))
            sorte = np.random.RandomState(semente).rand(len(cs))
            o = np.lexsort((sorte, grupo)); g = grupo[o]
            qtd = np.bincount(g); ini = np.r_[0, np.cumsum(qtd)[:-1]]
            posto = np.arange(len(o)) - ini[g]
            cod = np.zeros(len(qtd), np.int64); cod[g] = self.code[cs[o]]
            parte = np.where(cod == COPA, fica_copa, fica)
            manter = posto < np.maximum(1, np.round(qtd * parte))[g]
            at = np.bincount(g, weights=ac[cs[o]]); am = np.bincount(g, weights=ac[cs[o]] * manter)
            esc = np.clip(np.sqrt(at / np.maximum(am, 1e-12)), 1.0, cresce)
            descarta[cs[o][~manter]] = True
            escala[cs[o][manter]] = esc[g[manter]]

        # ---- bolinhas (folhagem, pedrinhas, hera): ao longe viram um sólido de poucas faces com o mesmo tamanho
        bola = np.zeros(n, bool)
        extra = None
        if bolas:
            bola = self._achar_bolas(comp, usados, lo, hi, tc, preso) & (diag < bolas[1]) & ~descarta
        vivos = ~(descarta[tc])
        if bola.any():
            extra = self._trocar_bolas(bola, comp, usados, lo, hi, diag, escala, tc, bolas)
            vivos &= ~bola[tc]
        W = W[vivos]; orig = self.tri_orig[vivos]; fino = fino[vivos]

        # ---- peças maiores: colapso de arestas
        Wg = W[~fino]; og = orig[~fino]
        limite = np.where(self.code == COPA, erro_copa or erro, erro)     # folhagem aceita um pouco mais
        if len(Wg): Wg, og = self._colapsar(Wg, og, limite)

        Wf = W[fino]; of = orig[fino]
        nP = P.copy()
        v = np.unique(Wf.reshape(-1))
        if len(v):
            c = comp[v]
            nP[v] = centro[c] + (P[v] - centro[c]) * escala[c][:, None]
        W = np.concatenate([Wg, Wf]); orig = np.concatenate([og, of])

        # normal original mais parecida com a da face (mantém quinas vivas)
        face = np.cross(nP[W[:, 1]] - nP[W[:, 0]], nP[W[:, 2]] - nP[W[:, 0]])
        face /= np.maximum(np.linalg.norm(face, axis=1), 1e-12)[:, None]
        v = W.reshape(-1); f = np.repeat(face, 3, axis=0)
        melhor = self.rep[v].copy()
        nn = self.N0 / np.maximum(np.linalg.norm(self.N0, axis=1), 1e-9)[:, None]
        nota = np.abs((nn[melhor] * f).sum(1))
        for k in range(1, 6):
            tem = self.qt[v] > k
            if not tem.any(): break
            i = np.nonzero(tem)[0]
            cand = self.orig[self.ini[v[i]] + k]
            s = np.abs((nn[cand] * f[i]).sum(1))
            sim = s > nota[i] + 0.02
            melhor[i[sim]] = cand[sim]; nota[i[sim]] = s[sim]
        # vértices de saída: (vértice soldado, vértice original de onde vêm os atributos)
        chave = v * (len(self.P0) + 1) + melhor
        u, prim, inv = np.unique(chave, return_index=True, return_inverse=True)
        Ps = nP[v[prim]].astype('<f4'); src = melhor[prim]
        Ns, Cs, R = self.N0[src], self.C0[src], inv.reshape(-1, 3)
        if extra is not None:
            EP, EN, EC, ER, eo = extra
            R = np.concatenate([R, ER + len(Ps)]); orig = np.concatenate([orig, eo])
            Ps = np.concatenate([Ps, EP]); Ns = np.concatenate([Ns, EN]); Cs = np.concatenate([Cs, EC])
        return Ps, Ns, Cs, R, orig

    def _achar_bolas(self, comp, usados, lo, hi, tc, preso):
        """peça solta com todos os vértices na casca de um elipsoide (m.bola do gerador); caixas e cilindros não passam"""
        n = len(self.P)
        v = np.nonzero(usados)[0]; c = comp[v]
        meio = np.zeros((n, 3)); meia = np.ones((n, 3))
        meio[c] = (lo[c] + hi[c]) / 2; meia[c] = np.maximum((hi[c] - lo[c]) / 2, 1e-4)
        r = np.linalg.norm((self.P[v] - meio[c]) / meia[c], axis=1)
        rmin = np.full(n, np.inf); rmax = np.zeros(n)
        np.minimum.at(rmin, c, r); np.maximum.at(rmax, c, r)
        nv = np.bincount(c, minlength=n); nt = np.bincount(tc, minlength=n)
        finos = np.zeros(n, bool); finos[c] = ((hi[c] - lo[c]).min(1) > .03)
        # copas das cerejeiras: bolas "amassadas" (raio irregular), que o teste de bola lisa não pegava
        copa = np.zeros(n, bool); copa[c] = self.code[v] == COPA
        casca = np.where(copa, (rmin > .5) & (rmax < 1.42), (rmin > .8) & (rmax < 1.12))
        return (nv >= 12) & (nt > 8) & (nt <= 220) & casca & finos & ~preso

    def _trocar_bolas(self, bola, comp, usados, lo, hi, diag, escala, tc, faixas):
        """faixas = (tamanho até onde vira octaedro, tamanho até onde vira icosaedro), em metros de diagonal"""
        P = self.P; n = len(P)
        v = np.nonzero(usados)[0]; v = v[bola[comp[v]]]
        v = v[np.argsort(comp[v], kind='stable')]
        ids, ini, qt = np.unique(comp[v], return_index=True, return_counts=True)
        nt = np.bincount(tc, minlength=n)[ids]
        o1 = np.zeros(n, np.int64); o1[tc] = np.arange(len(tc))          # um triângulo de cada peça (diz o pedaço)
        usa_octa = diag[ids] < faixas[0]
        EP, EN, EC, ER, EO = [], [], [], [], []
        base = 0
        for grupo, (dirs, faces), infla in ((usa_octa, OCTA, 1.22), (~usa_octa, ICOSA, 1.08)):
            sel = np.nonzero(grupo & (nt > len(faces)))[0]
            if len(sel):
                k = ids[sel]; K, D = len(sel), len(dirs)
                meio = (lo[k] + hi[k]) / 2; meia = (hi[k] - lo[k]) / 2 * (escala[k] * infla)[:, None]
                pos = meio[:, None, :] + dirs[None] * meia[:, None, :]
                raio = np.ones((K, D))
                fonte = np.zeros((K, D), np.int64)          # vértice original na direção mais parecida (cor e material)
                for q, s in enumerate(sel):
                    vv = v[ini[s]:ini[s] + qt[s]]
                    d = (P[vv] - meio[q]) / np.maximum((hi[k[q]] - lo[k[q]]) / 2, 1e-4)
                    perto_ = np.argmax((dirs @ d.T) / np.maximum(np.linalg.norm(d, axis=1), 1e-6), axis=1)
                    fonte[q] = self.rep[vv[perto_]]
                    if self.code[vv[0]] == COPA: raio[q] = np.clip(np.linalg.norm(d[perto_], axis=1), .78, 1.18)
                pos = meio[:, None, :] + dirs[None] * meia[:, None, :] * raio[:, :, None]
                nor = dirs[None] / np.maximum(meia[:, None, :], 1e-4)
                nor /= np.linalg.norm(nor, axis=2)[:, :, None]
                EP.append(pos.reshape(-1, 3)); EN.append(np.round(nor.reshape(-1, 3) * 127)); EC.append(self.C0[fonte.reshape(-1)])
                ER.append((faces[None] + (np.arange(K) * D)[:, None, None]).reshape(-1, 3) + base)
                EO.append(np.repeat(self.tri_orig[o1[k]], len(faces)))
                base += K * D
            # peça já mais simples que o sólido: fica como está
            fica = ids[np.nonzero(grupo & (nt <= len(faces)))[0]]
            bola[fica] = False
        if not EP: return None
        return (np.concatenate(EP).astype('<f4'), np.concatenate(EN).astype(np.int8), np.concatenate(EC).astype(np.uint8),
                np.concatenate(ER).astype(np.int64), np.concatenate(EO))

    def _colapsar(self, W, orig, erro):
        P = self.P; n = len(P)
        Q = np.zeros((n, 10))

        def planos(idx, nor, ponto, peso):
            d = -(nor * ponto).sum(1)
            p = np.column_stack([nor, d])
            k = 0
            for i in range(4):
                for j in range(i, 4):
                    np.add.at(Q[:, k], idx, p[:, i] * p[:, j] * peso); k += 1

        fn = np.cross(P[W[:, 1]] - P[W[:, 0]], P[W[:, 2]] - P[W[:, 0]])
        fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        for k in range(3): planos(W[:, k], fn, P[W[:, 0]], 1.0)
        # arestas de borda: um plano em pé ao longo delas, para o contorno não encolher
        E = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); F = np.tile(np.arange(len(W)), 3)
        ch = np.minimum(E[:, 0], E[:, 1]) * n + np.maximum(E[:, 0], E[:, 1])
        _, inv, cont = np.unique(ch, return_inverse=True, return_counts=True)
        borda = cont[inv.reshape(-1)] == 1
        e = E[borda]
        if len(e):
            d = P[e[:, 1]] - P[e[:, 0]]
            m = np.cross(d, fn[F[borda]]); m /= np.maximum(np.linalg.norm(m, axis=1), 1e-12)[:, None]
            planos(e[:, 0], m, P[e[:, 0]], 1.0); planos(e[:, 1], m, P[e[:, 0]], 1.0)

        rng = np.random.RandomState(7)
        proibido = self.trav.copy()
        for rodada in range(24):
            a = W[:, [0, 1, 2, 1, 2, 0]].reshape(-1); b = W[:, [1, 2, 0, 0, 1, 2]].reshape(-1)
            ok = ~proibido[a]
            a, b = a[ok], b[ok]
            if not len(a): break
            q = Q[a] + Q[b]; x, y, z = P[b].T
            custo = (q[:, 0] * x * x + 2 * q[:, 1] * x * y + 2 * q[:, 2] * x * z + 2 * q[:, 3] * x + q[:, 4] * y * y +
                     2 * q[:, 5] * y * z + 2 * q[:, 6] * y + q[:, 7] * z * z + 2 * q[:, 8] * z + q[:, 9])
            ok = custo <= erro[a] * erro[a]
            a, b, custo = a[ok], b[ok], custo[ok]
            if not len(a): break
            o = np.lexsort((custo, a)); a, b = a[o], b[o]
            prim = np.r_[True, a[1:] != a[:-1]]
            a, b = a[prim], b[prim]
            posto = np.full(n, len(a) + 1, np.int64); posto[a] = rng.permutation(len(a))
            mt = posto[W].min(1)
            bom = np.zeros(n, bool); bom[a] = True
            for k in range(3): bom[W[mt != posto[W[:, k]], k]] = False
            alvo = np.arange(n); alvo[a] = b
            # não deixa triângulo virar do avesso
            muda = bom[W]
            i = np.nonzero(muda.any(1))[0]
            R = np.where(muda[i], alvo[W[i]], W[i])
            deg = (R[:, 0] == R[:, 1]) | (R[:, 1] == R[:, 2]) | (R[:, 0] == R[:, 2])
            antes = np.cross(P[W[i, 1]] - P[W[i, 0]], P[W[i, 2]] - P[W[i, 0]])
            depois = np.cross(P[R[:, 1]] - P[R[:, 0]], P[R[:, 2]] - P[R[:, 0]])
            la = np.linalg.norm(antes, axis=1); ld = np.linalg.norm(depois, axis=1)
            vira = ~deg & ((antes * depois).sum(1) < 0.25 * la * ld)
            ruim = W[i][vira][muda[i][vira]]
            bom[ruim] = False
            proibido[ruim] = True
            u = np.nonzero(bom)[0]
            if not len(u): continue
            np.add.at(Q, alvo[u], Q[u])
            mapa = np.arange(n); mapa[u] = alvo[u]
            W = mapa[W]
            vivo = (W[:, 0] != W[:, 1]) & (W[:, 1] != W[:, 2]) & (W[:, 0] != W[:, 2])
            W, orig = W[vivo], orig[vivo]
            if len(u) < n * 0.002 and rodada > 8: break
        return W, orig


def agrupar_vertices(V, grupos):
    """Junta na memória os vértices de cada pedaço, para cada desenho ler um trecho curto e contínuo do buffer.
    Sem isso um pedaço longe lia vértices espalhados por dezenas de MB, e o celular travava ao virar a câmera.
    grupos: por pedaço, uma lista (nível 0, 1, 2) de arrays de índices em V.
    Devolve (V novo, por pedaço a lista de índices novos, por pedaço a lista de (menor, maior) índice de cada nível).
    Dentro do pedaço vêm primeiro os vértices do nível mais grosso, depois os que os níveis finos acrescentam."""
    blocos = []; idx = []; faixas = []; base = 0
    for niveis in grupos:
        todos = np.concatenate(niveis[::-1])
        u, prim, inv = np.unique(todos, return_index=True, return_inverse=True)
        ordem = np.argsort(prim, kind='stable')
        rank = np.empty_like(ordem); rank[ordem] = np.arange(len(ordem))
        novos = rank[inv.reshape(-1)] + base
        partes = np.split(novos, np.cumsum([len(t) for t in niveis[::-1]])[:-1])[::-1]
        idx.append(partes)
        faixas.append([(int(p.min()), int(p.max())) if len(p) else (0, 0) for p in partes])
        blocos.append(u[ordem]); base += len(u)
    return V[np.concatenate(blocos)], idx, faixas
