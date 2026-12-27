"""Continuação do caminho da floresta (MESMO piso) pela ilha, até a escada do paredão e o portal."""
import math
import ilha_rio as IR

PTS = IR._catmull([(39.9, -12.6), (35.5, -14.2), (30.0, -19.5), (26.0, -25.0), (23.5, -30.0), (23.0, -37.0), (22.0, -45.0),
                   (22.0, -52.0), (23.6, -58.5), (23.8, -62.8), (22.2, -65.2)])
X0, Z, N, PISO, SOBE = 22.2, -65.2, 40, .3, .2          # escada: 40 degraus, sobe para oeste até y = 8 (soleira do portal)


def dist(x, z):
    d = min(math.hypot(x - a, z - b) for a, b in PTS)
    return min(d, math.hypot(x - min(max(x, 6.0), X0), z - Z))


def construir(G):
    import caminho as C, rota_mata as M, ilha_nova as IN, random
    m, col, PL, rng = G['mundo'], G['col_ext'], G['reino'].PLATAFORMAS, random.Random(77)
    via = C.Via(IN, PTS, M.MEIA)
    u = 0.0
    while u < via.L:                                       # abre qualquer mureta/cerca atravessada
        a, b, w = via.pt(u, 0.0), via.pt(min(u + 3.0, via.L), 0.0), M.MEIA + .55
        (tx, tz) = via.tang(u); nx, nz = -tz * w, tx * w
        if a[1] > -36: IR._tirar_quad(m, [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], .06, 3.0)
        u += 3.0
    C._junta(m, IN, via, 0.0)
    C._pavimento(m, IN, via, 0.0, rng)
    for lado in (-1, 1):
        C._meio_fio(m, IN, via, 0.0, rng, lado, (0.0, via.L), (0.0, via.L))
    def laje(x0, x1, z0, z1, y0, y1, c):
        IN._bloco(m, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [y0] * 4, [y1] * 4, c)
    for i in range(N):
        x1 = X0 - i * PISO; x0 = x1 - PISO; y = (i + 1) * SOBE
        laje(x0, x1, Z - 1.3, Z + 1.3, -.1, y - .06, IN.PONTE_BASE)
        laje(x0, x1 + .04, Z - 1.3, Z + 1.3, y - .06, y, IN._cor_ponte(i, i % 3, 21))
        PL.append((x0, x1, Z - 1.3, Z + 1.3, round(y, 3)))
        for s in (-1, 1):
            laje(x0, x1, Z + s * 1.3, Z + s * 1.55, -.1, y + .45, IN.PONTE_BASE)
        if i > 2: col((x0 + x1) / 2, Z + 1.45, PISO / 2, .15, ytopo=y - .5)      # não atravessa a escada por baixo
    top, xt = N * SOBE, X0 - N * PISO
    laje(7.9, xt, Z - 2.8, Z + 1.3, top - .5, top, IN.PONTE_BASE)               # mirante em frente ao portal
    PL.append((7.9, xt, Z - 2.8, Z + 1.3, top))
    for x in (8.3, xt - .3):
        laje(x - .25, x + .25, Z + .7, Z + 1.2, -.1, top - .5, IN.PONTE_BASE)   # pilares
    laje(7.9, xt, Z + 1.1, Z + 1.3, top + .6, top + .75, IN.PONTE_BASE)         # corrimão do mirante
    for k in range(5):
        x = 8.0 + k * (xt - 8.1) / 4
        laje(x - .08, x + .08, Z + 1.12, Z + 1.28, top, top + .6, IN.PONTE_BASE)
