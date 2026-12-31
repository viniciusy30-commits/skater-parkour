# -*- coding: utf-8 -*-
"""v37: a correnteza do rio, num sentido só, da cachoeira do portal até a queda no fim do mapa.

Para cada ponto da água calcula  s = distância andando PELA ÁGUA desde a cachoeira  e  u = posição atravessada ao rio.
O shader desenha em (u, s - tempo): o desenho desce o rio acompanhando as curvas, sem torcer nem andar de lado.
Também grava RioDados.kt (profundidade para o nado e o eixo por onde os peixes nadam). Só usa numpy."""
import base64, heapq, math, os
import numpy as np

import ilha_nova as IN
import ilha_rio as IR

CEL = .4
X0, X1, Z0, Z1 = -30.0, 40.0, -72.0, 82.0
RIO_X, RIO_FIM = 22.0, 76.7          # o rio do sul (ilha_nova.py)
TIPO_RIO = .12                       # água deste rio no shader (AguaGfx): n = (profundidade, s, u)


def _agua():
    """máscara (i = x, j = z) de onde há água no percurso todo"""
    xs = np.arange(X0, X1 + 1e-6, CEL); zs = np.arange(Z0, Z1 + 1e-6, CEL)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    W = (Z <= IR.Z_JUNTA) & (IR.leito(X, Z) < -.04) & IR.dentro(X, Z, .2)
    fim_tunel = IR.canal_pts()[IR.ZW0_I()][1]
    W |= (np.abs(X - IR.XT) <= IR.RW) & (Z >= IR.Z_JUNTA - CEL) & (Z <= fim_tunel + CEL)
    P = IR.canal_pts(); k = IR._cruza(P)
    for i in range(IR.ZW0_I(), min(len(P), k + 9)):
        W |= np.hypot(X - P[i][0], Z - P[i][1]) <= IR.meia_canal(i, k)
    W |= np.hypot(X - IN.CRAT[0], Z - IN.CRAT[1]) <= 15.2
    W |= (np.abs(X - RIO_X) <= 3.8) & (Z > IN.CRAT[1]) & (Z <= RIO_FIM + CEL)
    return xs, zs, X, Z, W


def _distancia(X, Z, W):
    """distância geodésica (dentro da água) a partir de onde a cachoeira bate"""
    ni, nj = W.shape
    D = np.full(W.shape, np.inf)
    fonte = W & (np.hypot(X - IR.PORT['x'], (Z - IR.QUEDA_Z) * 1.6) < 3.2)
    fila = [(0.0, int(i), int(j)) for i, j in zip(*np.nonzero(fonte))]
    for _, i, j in fila: D[i, j] = 0.0
    viz = [(a, b, math.hypot(a, b) * CEL) for a in range(-2, 3) for b in range(-2, 3) if (a or b) and math.gcd(abs(a), abs(b)) == 1]
    heapq.heapify(fila)
    molhado = W.tolist(); d = D.tolist()
    while fila:
        v, i, j = heapq.heappop(fila)
        if v > d[i][j]: continue
        for a, b, c in viz:
            p, q = i + a, j + b
            if 0 <= p < ni and 0 <= q < nj and molhado[p][q] and v + c < d[p][q]:
                d[p][q] = v + c; heapq.heappush(fila, (v + c, p, q))
    D = np.array(d)
    D[~np.isfinite(D)] = 0.0
    return D


def _viz(A, eixo, passo):
    return np.roll(A, -passo, eixo)


def _alisar(A, W, vezes):
    A = A.copy()
    for _ in range(vezes):
        soma = np.zeros_like(A); n = np.zeros_like(A)
        for e in (0, 1):
            for p in (1, -1):
                w = _viz(W, e, p); soma += np.where(w, _viz(A, e, p), 0); n += w
        A = np.where(W & (n > 0), .5 * A + .5 * soma / np.maximum(n, 1), A)
    return A


def _atravessado(S, W):
    """u com gradiente = gradiente de s girado 90 graus (mínimos quadrados, gradiente conjugado)"""
    ar = [W & _viz(W, e, 1) for e in (0, 1)]          # arestas entre duas células molhadas
    for e in (0, 1):                                   # sem dar a volta pela borda da grade
        ar[e][(-1, slice(None)) if e == 0 else (slice(None), -1)] = False
    dif = lambda A, e: np.where(ar[e], _viz(A, e, 1) - A, 0.0)
    meio = [np.where(ar[e], .5 * (dif(S, e) + _viz(dif(S, e), e, 1)), 0) for e in (0, 1)]

    def media_perp(e):                                 # diferença de s na direção perpendicular, na altura da aresta e
        o = 1 - e
        soma = np.zeros_like(S); n = np.zeros_like(S)
        for a in (S.copy(),):
            for base_i in (0, 1):
                for base_o in (0, -1):
                    d = dif(a, o); w = ar[o].astype(float)
                    d = _viz(_viz(d, e, base_i), o, base_o); w = _viz(_viz(w, e, base_i), o, base_o)
                    soma += d * w; n += w
        return soma / np.maximum(n, 1)
    alvo = [np.where(ar[0], -media_perp(0), 0.0), np.where(ar[1], media_perp(1), 0.0)]

    def div(F):
        r = np.zeros_like(S)
        for e in (0, 1): r += -F[e] + _viz(F[e], e, -1)
        return r
    A = lambda v: div([dif(v, 0), dif(v, 1)]) + 1e-5 * np.where(W, v, 0)
    b = div(alvo)
    x = np.zeros_like(S); r = b.copy(); p = r.copy(); rr = float((r * r).sum())
    for _ in range(1400):
        if rr < 1e-7: break
        Ap = A(p); a = rr / float((p * Ap).sum())
        x += a * p; r -= a * Ap
        r2 = float((r * r).sum()); p = r + (r2 / rr) * p; rr = r2
    return np.where(W, x, 0.0)


def _espalhar(A, W, vezes=8):
    """copia o valor para as células secas em volta (para interpolar nas margens sem erro)"""
    A = A.copy(); W = W.copy()
    for _ in range(vezes):
        soma = np.zeros_like(A); n = np.zeros_like(A)
        for e in (0, 1):
            for p in (1, -1):
                w = _viz(W, e, p); soma += np.where(w, _viz(A, e, p), 0); n += w
        novo = ~W & (n > 0)
        A[novo] = soma[novo] / n[novo]; W = W | novo
    return A


class Campo:
    def __init__(s):
        xs, zs, X, Z, W = _agua()
        S = _alisar(_distancia(X, Z, W), W, 30)
        U = _atravessado(S, W)
        s.S, s.U, s.W = _espalhar(S, W), _espalhar(U, W), W

    def _em(s, A, x, z):
        fi = np.clip((x - X0) / CEL, 0, A.shape[0] - 1.001); fj = np.clip((z - Z0) / CEL, 0, A.shape[1] - 1.001)
        i = fi.astype(int); j = fj.astype(int); a = fi - i; b = fj - j
        return (A[i, j] * (1 - a) + A[i + 1, j] * a) * (1 - b) + (A[i, j + 1] * (1 - a) + A[i + 1, j + 1] * a) * b

    def marcar(s, camada):
        """troca (n, tipo) dos vértices de água POOL que estão no percurso"""
        def fn(A):
            x, z = A[:, 0].astype(float), A[:, 2].astype(float)
            sel = (np.abs(A[:, 9] - IR.POOL) < .005) & (x > -30) & (x < 40) & (z > -72) & (z < 78) & (np.abs(A[:, 1]) < .5)
            if not sel.any(): return 0
            A[sel, 4] = s._em(s.S, x[sel], z[sel]); A[sel, 5] = s._em(s.U, x[sel], z[sel]); A[sel, 9] = TIPO_RIO
            return int(sel.sum())
        n = 0
        if camada.v:
            V = np.array(camada.v, np.float32); n += fn(V); camada.v[:] = [tuple(float(q) for q in r) for r in V]
        for k, r in enumerate(camada.raw):
            V = np.array(r, np.float32).reshape(-1, 10); n += fn(V); camada.raw[k] = V
        return n


def eixo_peixes():
    """linha por onde os peixes nadam: (x, z, meia largura funda, fundo), a cada ~0,8 m, da lagoa até o fim do rio do sul"""
    out = []
    for i in range(0, len(IR.RIO) - 2):
        x, z = IR.RIO[i]
        if z > IR.Z_JUNTA - .5: break
        s = float(IR._rio_dist(np.array(x), np.array(z))[1])
        out.append((x, z, float(IR.meia_largura(s)) - 1.5, IR.BED_Y))
    for z in np.arange(IR.Z_JUNTA, 16.5, 1.6): out.append((IR.XT, float(z), IR.RW - .8, IR.BED_Y))
    P = IR.canal_pts(); k = IR._cruza(P)
    for i in range(IR.ZW0_I(), k + 1, 4): out.append((P[i][0], P[i][1], IR.RW - .8, IR.BED_Y))
    a = out[-1]; c = IN.CRAT
    for t in np.linspace(.2, 1, 6): out.append((a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, 2.0 + 5.0 * t, IR.BED_Y - 1.5 * t))
    for z in np.arange(c[1] + 1.5, RIO_FIM - 2.0, 1.6): out.append((RIO_X, float(z), 2.2 if z > c[1] + 14 else 4.0, -1.75))
    limpo = [out[0]]
    for p in out[1:]:
        if math.hypot(p[0] - limpo[-1][0], p[1] - limpo[-1][1]) > .7: limpo.append(p)
    return limpo


def gravar_kotlin():
    """RioDados.kt: profundidade do rio da ilha (grade de 0,3 m, um byte = 2 cm) e o eixo dos peixes"""
    cel, ox, oz = .3, -30.0, -72.0
    nx, nz = int(66 / cel), int((-22.0 - oz) / cel) + 1
    xs = ox + (np.arange(nx) + .5) * cel; zs = oz + (np.arange(nz) + .5) * cel
    X, Z = np.meshgrid(xs, zs, indexing='xy')
    D = np.where(IR.dentro(X, Z, .2) & ((Z <= IR.Z_JUNTA + cel) | ((X < IR.XT - IR.RW + .3) & (Z <= IR.zw(X) + 1.0))), -IR.leito(X, Z), 0.0)
    b = base64.b64encode(np.clip(np.round(D * 50), 0, 255).astype(np.uint8).tobytes()).decode()
    raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'java', 'com', 'skaterparkour', 'app')
    partes = [b[i:i + 12000] for i in range(0, len(b), 12000)]
    with open(os.path.join(raiz, 'RioDados.kt'), 'w', encoding='utf-8') as f:
        f.write('package com.skaterparkour.app\n\n/** GERADO por tools/casa/fluxo_rio.py: não editar à mão. */\nobject RioDados {\n')
        f.write('    const val CEL = %.2ff\n    const val OX = %.2ff\n    const val OZ = %.2ff\n    const val NX = %d\n    const val NZ = %d\n' % (cel, ox, oz, nx, nz))
        f.write('    const val FUNDO_TUNEL = %.3ff\n' % -IR.BED_Y)
        f.write('    /** profundidade em passos de 2 cm */\n    val PROF: ByteArray by lazy {\n        android.util.Base64.decode(listOf(\n')
        for p in partes: f.write('            "%s",\n' % p)
        f.write('        ).joinToString(""), android.util.Base64.DEFAULT)\n    }\n')
        f.write('    /** x, z, meia largura funda, y do fundo */\n    val EIXO = floatArrayOf(\n')
        E = eixo_peixes()
        for i in range(0, len(E), 4): f.write('        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff' % p for p in E[i:i + 4]) + ',\n')
        f.write('    )\n\n    /** profundidade do rio da ilha em (x, z); 0 fora dele */\n')
        f.write('    fun prof(x: Float, z: Float): Float {\n        val i = ((x - OX) / CEL).toInt(); val j = ((z - OZ) / CEL).toInt()\n')
        f.write('        if (x < OX || z < OZ || i >= NX || j >= NZ) return 0f\n        return (PROF[j * NX + i].toInt() and 255) * 0.02f\n    }\n}\n')
