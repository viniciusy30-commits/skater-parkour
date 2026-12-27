"""Fim do caminho da floresta: emenda nele, vai até o meio do portal de pedra e some debaixo da areia antes de passar."""
import math
import ilha_rio as IR
import rota_mata as M
import arco_caverna as AC

# traçado antigo (com a escada, já removida): só a muralha ainda usa, para manter o mesmo formato
_ANTIGO = IR._catmull([(39.9, -12.6), (35.5, -14.2), (30.0, -19.5), (26.0, -25.0), (23.5, -30.0), (23.0, -37.0), (22.0, -45.0),
                   (22.0, -52.0), (23.6, -58.5), (23.8, -62.8), (22.2, -65.2)])


def dist_muralha(x, z):
    d = min(math.hypot(x - a, z - b) for a, b in _ANTIGO)
    return min(d, math.hypot(x - min(max(x, 6.0), 22.2), z + 65.2))


def _bezier():
    import caminho as C, ilha_nova as IN
    mata = C._via_mata(IN)
    p0 = M.ROTA[-1]; d = mata.tang(mata.L); l = math.hypot(*d); d = (d[0] / l, d[1] / l)        # sai na mesma direção: sem quina
    cx, _, cz = AC.P(AC.UC, 0.0)                                   # meio do vão do portal
    fim = (cx - AC.DW[0] * 2.3, cz - AC.DW[1] * 2.3)
    P = [p0, (p0[0] + d[0] * 4.0, p0[1] + d[1] * 4.0), (fim[0] - AC.DW[0] * 6.5, fim[1] - AC.DW[1] * 6.5), fim]
    out = []
    for i in range(61):
        t = i / 60; u = 1 - t
        out.append(tuple(u ** 3 * P[0][j] + 3 * u * u * t * P[1][j] + 3 * u * t * t * P[2][j] + t ** 3 * P[3][j] for j in (0, 1)))
    return out


_pts = None


def pontos():
    global _pts
    if _pts is None: _pts = _bezier()
    return _pts


def dist(x, z):
    return min(math.hypot(x - a, z - b) for a, b in pontos())


def construir(G):
    import caminho as C, ilha_nova as IN, random
    m, rng = G['mundo'], random.Random(77)
    via = C.Via(IN, pontos(), M.MEIA)
    # emenda: o começo usa exatamente a mesma lateral do fim do caminho da floresta (senão abre uma fresta em cunha)
    mata = C._via_mata(IN)
    for i in range(12):
        k = (i / 12.0) ** 2
        for A, B in ((via.T, mata.T), (via.N, mata.N)):
            v = B[-1] * (1 - k) + A[i] * k
            A[i] = v / math.hypot(*v)
    # vão do portal livre de mureta/cerca
    pto = lambda u, w: (AC.P(u, 0.0, w)[0], AC.P(u, 0.0, w)[2])
    IR._tirar_quad(m, [pto(AC.UC - 3.7, -3.0), pto(AC.UC + 3.7, -3.0), pto(AC.UC + 3.7, 7.0), pto(AC.UC - 3.7, 7.0)], .06, 3.0)
    IR._tirar_quad(m, [(25.9, -27.0), (28.4, -27.0), (28.4, -26.2), (25.9, -26.2)], .06, 1.2)   # sobra de mureta no pé do portal
    u = 0.0
    while u < via.L:                                               # abre qualquer mureta/cerca atravessada
        a, b, w = via.pt(u, 0.0), via.pt(min(u + 3.0, via.L), 0.0), M.MEIA + .55
        (tx, tz) = via.tang(u); nx, nz = -tz * w, tx * w
        IR._tirar_quad(m, [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], .06, 3.0)
        u += 3.0
    def enterrar(i0, ini, larg, fundo):
        for k in range(i0, len(m.v)):
            v = m.v[k]
            t = min(1.0, max(0.0, (IR.areia_d(v[0], v[2]) - ini) / larg))
            if t > 0:
                t = t * t * (3 - 2 * t)
                m.v[k] = (v[0], min(v[1], v[1] * (1 - t) + fundo * t)) + tuple(v[2:])
    i0 = len(m.v)
    C._junta(m, IN, via, 0.0)
    C._pavimento(m, IN, via, 0.0, rng, retas=(True, False))
    enterrar(i0, -.75, .7, .008)                    # as lajes afundam debaixo da areia
    i0 = len(m.v)
    for lado in (-1, 1):
        C._meio_fio(m, IN, via, 0.0, rng, lado, (0.0, via.L), (0.0, via.L))
    enterrar(i0, -1.6, .75, -.03)                   # as duas bordas somem ANTES: nada fica espetado na areia
