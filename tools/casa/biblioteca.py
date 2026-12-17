# -*- coding: utf-8 -*-
"""Biblioteca dentro do platô redondo da cachoeira (v136).

A casca de fora do platô NÃO muda: o salão ocupa o miolo (contorno do nível 2 recuado ESP metros).
Duas portas na parede curva: embaixo (y 0, oeste) e em cima (y 9, pelo terraço da casa). O andar de cima é um
mezanino na metade sul (z < MEZ_Z) com cercado, escada reta descendo para o norte. No forro, dois portais
alimentam dois canos que se juntam em um só e seguem até a boca da cachoeira.
As aberturas das portas são recortadas na malha publicada (ver portas()).
"""
import math
import numpy as np

CX, CZ = 44.0, 17.0
ESP = 1.2
F1, LAJE, TETO = 9.0, 0.4, 16.8
MEZ_Z = 16.0
ESC_X, ESC_LARG, NDEG, PISADA = 52.0, 3.0, 23, 0.5
SUB = F1 / (NDEG + 1)
N_R = 180
BASE_Y = 9.0

PEDRA = 0.11; CORTICA = 0.094; GRAMA = 0.047


def _mulc(c, f):
    return (min(255, int((c >> 16 & 255) * f)) << 16) | (min(255, int((c >> 8 & 255) * f)) << 8) | min(255, int((c & 255) * f))


def _h(i, j=0, k=0):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def box(m, x0, x1, y0, y1, z0, z1, c, e=0.0):
    m.caixa((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, c, e)


def qy(m, y, x0, x1, z0, z1, c, e=PEDRA):
    """painel horizontal no plano y = const"""
    m.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), c, e)


class Dados:
    """o que o gerador exporta (limpo a cada construção)"""
    def __init__(s): s.limpar()
    def limpar(s):
        s.plat = []     # x0, x1, z0, z1, y
        s.bib = []      # x0, x1, z0, z1, y0, y1
        s.cam = []      # x0, x1, y0, y1, z0, z1
        s.luzes = []    # x, y, z
        s.degraus = []  # lista para plataformas() (cx, cz, dx, dz, l, w, h)


D = Dados()


def _col(x0, x1, z0, z1, y0, y1):
    D.bib.append((round(x0, 3), round(x1, 3), round(z0, 3), round(z1, 3), round(y0, 3), round(y1, 3)))


def _plat(x0, x1, z0, z1, y):
    D.plat.append((round(x0, 3), round(x1, 3), round(z0, 3), round(z1, 3), round(y, 3)))


LIVROS = (0x8e3b32, 0x2f5d7a, 0x4a6b3a, 0x7a5a2c, 0xb0894a, 0x5b3f6e, 0x9a4b3a, 0x2c4a52, 0x6c7a3a, 0xc2a05a, 0x3f3f5e, 0xa5613f)


def _mesa(m, cx, cz, y0, comp, larg, ang_x=True, seed=0, cadeiras=(1, -1)):
    """mesa de leitura com tampo de madeira, abajur e cadeiras"""
    mad, mad2 = 0x8a5a36, 0x6a4529
    sx, sz = (comp, larg) if ang_x else (larg, comp)
    box(m, cx - sx / 2, cx + sx / 2, y0 + 0.74, y0 + 0.8, cz - sz / 2, cz + sz / 2, mad, 0.0)
    for dx in (-1, 1):
        for dz in (-1, 1):
            box(m, cx + dx * (sx / 2 - 0.1) - 0.04, cx + dx * (sx / 2 - 0.1) + 0.04, y0, y0 + 0.74, cz + dz * (sz / 2 - 0.1) - 0.04, cz + dz * (sz / 2 - 0.1) + 0.04, mad2, 0.0)
    # abajur de leitura no meio
    m.torno(cx, y0 + 0.8, cz, [(0.01, 0), (0.12, 0), (0.12, 0.03), (0.02, 0.05), (0.02, 0.36)], 0x3a2e24, 0.0, 8)
    m.torno(cx, y0 + 0.8 + 0.26, cz, [(0.19, 0), (0.1, 0.17), (0.0, 0.17)], 0x2f6a4a, 0.0, 10)
    IN_orbe(m, cx, y0 + 1.04, cz, 0.07, 0xffe2a8, 0.95)
    D.luzes.append((round(cx, 2), round(y0 + 1.1, 2), round(cz, 2)))
    # livros abertos
    for k, off in enumerate((-0.45, 0.45)):
        px, pz = (cx + off * (comp / 2 - 0.45) / 0.45 * 0.6, cz + (0.15 if k else -0.15)) if ang_x else (cx + (0.15 if k else -0.15), cz + off * (comp / 2 - 0.45) / 0.45 * 0.6)
        box(m, px - 0.13, px + 0.13, y0 + 0.8, y0 + 0.83, pz - 0.09, pz + 0.09, LIVROS[(seed + k) % len(LIVROS)], 0.0)
    _col(cx - sx / 2, cx + sx / 2, cz - sz / 2, cz + sz / 2, y0, y0 + 0.82)
    # cadeiras nos dois lados compridos
    n = max(1, int(comp // 1.2))
    for lado in cadeiras:
        for k in range(n):
            t = (k + 0.5) / n - 0.5
            if ang_x:
                _cadeira(m, cx + t * comp, cz + lado * (sz / 2 + 0.34), y0, 0.0 if lado < 0 else math.pi)
            else:
                _cadeira(m, cx + lado * (sx / 2 + 0.34), cz + t * comp, y0, math.pi / 2 if lado < 0 else -math.pi / 2)


def IN_orbe(m, x, y, z, r, c, e):
    import ilha_nova as IN
    IN._orbe(m, x, y, z, r, c, e)


def _cadeira(m, x, z, y0, ang):
    """cadeira simples: assento, pernas e encosto; ang = direção para onde olha quem senta (0: -z)"""
    co, si = math.cos(ang), math.sin(ang)
    P = lambda lx, lz: (x + lx * co - lz * si, z + lx * si + lz * co)
    mad, est = 0x6a4529, 0x6a3a58
    for lx in (-0.19, 0.19):
        for lz in (-0.19, 0.19):
            px, pz = P(lx, lz); m.caixa(px, y0 + 0.22, pz, 0.05, 0.44, 0.05, mad, 0.0, ang)
    m.caixa(x, y0 + 0.46, z, 0.46, 0.06, 0.46, est, 0.0, ang)
    px, pz = P(0, 0.21); m.caixa(px, y0 + 0.78, pz, 0.46, 0.6, 0.05, mad, 0.0, ang)
    xs = [P(a, b) for a in (-0.3, 0.3) for b in (-0.3, 0.3)]
    _col(min(p[0] for p in xs), max(p[0] for p in xs), min(p[1] for p in xs), max(p[1] for p in xs), y0, y0 + 0.9)


def _lustre(m, x, y_forro, z, r=0.55, n=6):
    """lustre de ferro com velas: pendurado no forro"""
    box(m, x - 0.02, x + 0.02, y_forro - 0.9, y_forro, z - 0.02, z + 0.02, 0x2e2a2c, 0.0)
    ya = y_forro - 0.9
    m.torno(x, ya, z, [(r, 0), (r + 0.05, 0.03), (r + 0.05, 0.08), (r - 0.02, 0.1), (0, 0.1)], 0x3a322c, 0.0, 16)
    for i in range(n):
        a = i * 2 * math.pi / n
        px, pz = x + math.cos(a) * r, z + math.sin(a) * r
        m.torno(px, ya + 0.1, pz, [(0.03, 0), (0.03, 0.14)], 0xf2ead8, 0.0, 6)
        IN_orbe(m, px, ya + 0.3, pz, 0.065, 0xffe2a8, 0.95)
    D.luzes.append((round(x, 2), round(ya + 0.1, 2), round(z, 2)))


def _vaso(m, x, y, z, r, k):
    import ilha_nova as IN
    IN._rochedo(m, x, y, z, r, k)
    _col(x - r, x + r, z - r, z + r, y, y + r * 1.0)



# ---------------------------------------------------------------- contorno e portas
_IN = None
_R = []


def preparar(IN):
    global _IN
    _IN = IN
    _R[:] = [round(IN._borda2(2 * math.pi * i / N_R) - ESP, 3) for i in range(N_R)]


def R(th):
    f = (th % (2 * math.pi)) / (2 * math.pi) * N_R
    i = int(f); a = f - i
    return _R[i % N_R] * (1 - a) + _R[(i + 1) % N_R] * a


def pol(th, r, y):
    return (CX + r * math.cos(th), y, CZ + r * math.sin(th))


def _porta(th, meia, y0, alt):
    r = R(th)
    return dict(th=th, x=CX + r * math.cos(th), z=CZ + r * math.sin(th), ux=math.cos(th), uz=math.sin(th), meia=meia, y0=y0, alt=alt)


def portas():
    th = math.radians(172)
    for _ in range(8):                                  # porta de baixo alinhada em z = 20
        th = math.pi - math.asin(3.0 / (R(th) + ESP))
    return [_porta(th, 2.2, 0.0, 6.0), _porta(math.radians(205), 1.7, F1, 4.4)]



def fora(p, d, y=None, lat=0.0):
    return (p['x'] + p['ux'] * d - p['uz'] * lat, p['y0'] if y is None else y, p['z'] + p['uz'] * d + p['ux'] * lat)


def quad(m, a, b, c, d, cor, e=0.0, canal=None):
    m.quad(a, b, c, d, cor, e if canal is None else canal)


def obox(m, cx, cy, cz, sx, sy, sz, cor, ang, e=0.0):
    m.caixa(cx, cy, cz, sx, sy, sz, cor, e, ang)


# ---------------------------------------------------------------- casca
def _paredes(m):
    n = 240
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for y0, y1, c in ((0.0, 1.2, 0xb9ad99), (1.2, 8.6, 0xe6dcc8), (8.6, 9.3, 0xa89b86), (9.3, TETO, 0xddd2bd)):
            quad(m, pol(a, R(a), y0), pol(b, R(b), y0), pol(b, R(b), y1), pol(a, R(a), y1), c, canal=PEDRA)
        if i % 12 == 0:                                  # pilastras
            p = pol(a, R(a) - 0.14, TETO / 2)
            obox(m, p[0], p[1], p[2], 0.7, TETO, 0.34, 0xcbbfa8, a + math.pi / 2)


def _disco(m, y, z_min, z_max, cores, passo, canal):
    """piso/forro em faixas ao longo de z, recortado no contorno"""
    z = max(z_min, CZ - 23.0); k = 0
    while z < min(z_max, CZ + 23.0) - 1e-6:
        zb = min(z + passo, z_max)
        x = 18.0; j = 0
        while x < 70.0:

            pts = []
            for px, pz in ((x, z), (x + passo, z), (x + passo, zb), (x, zb)):
                th = math.atan2(pz - CZ, px - CX); r = math.hypot(px - CX, pz - CZ); lim = R(th)
                if r > lim: px, pz = CX + lim * math.cos(th), CZ + lim * math.sin(th)
                pts.append((px, y, pz))
            th = math.atan2((z + zb) / 2 - CZ, x + passo / 2 - CX)
            if math.hypot(x + passo / 2 - CX, (z + zb) / 2 - CZ) < R(th) + passo * 0.75:
                m.quad(pts[0], pts[1], pts[2], pts[3], cores[(j + k) % len(cores)], canal)
            x += passo; j += 1
        z = zb; k += 1


def _pisos(m):
    _disco(m, 0.03, -10, 45, (0xe0d6c3, 0xcfc3ab), 1.4, 0.047)
    _disco(m, F1 + 0.004, -10, MEZ_Z, (0x9a6b43, 0x8d6039, 0xa4744a), 0.8, 0.0)
    _disco(m, F1 - LAJE, -10, MEZ_Z, (0xcfc6b4,), 1.6, PEDRA)
    _disco(m, TETO, -10, 45, (0xd8cdb8,), 1.6, PEDRA)
    # borda do mezanino e vigas do forro
    meio = math.sqrt(max(0.0, R(math.atan2(MEZ_Z - CZ, -20.0)) ** 2 - 1.0))
    x0, x1 = CX - meio, CX + math.sqrt(max(0.0, R(math.atan2(MEZ_Z - CZ, 20.0)) ** 2 - 1.0))
    box(m, x0, x1, F1 - LAJE - 0.05, F1 + 0.02, MEZ_Z - 0.3, MEZ_Z + 0.04, 0x6a4a30)
    for x in (30.0, 37.0, 44.0, 58.0):
        box(m, x - 0.35, x + 0.35, 0.0, F1 - LAJE, MEZ_Z - 0.75, MEZ_Z - 0.05, 0xd5cab4)
        box(m, x - 0.5, x + 0.5, 0.0, 0.5, MEZ_Z - 0.9, MEZ_Z + 0.1, 0xbfb29a)
        box(m, x - 0.5, x + 0.5, F1 - LAJE - 0.4, F1 - LAJE, MEZ_Z - 0.9, MEZ_Z + 0.1, 0xbfb29a)
        _col(x - 0.35, x + 0.35, MEZ_Z - 0.75, MEZ_Z - 0.05, 0.0, F1 - LAJE)
    # cercado do mezanino, com o vão da escada
    g0, g1 = ESC_X - ESC_LARG / 2, ESC_X + ESC_LARG / 2
    for a, b in ((x0, g0), (g1, x1)):
        n = max(2, int((b - a) / 0.45))
        for k in range(n + 1):
            x = a + (b - a) * k / n

            box(m, x - 0.045, x + 0.045, F1, F1 + 1.0, MEZ_Z - 0.17, MEZ_Z - 0.08, 0x5a3e28)
        box(m, a, b, F1 + 1.0, F1 + 1.14, MEZ_Z - 0.22, MEZ_Z - 0.03, 0x7a5233)
        _col(a, b, MEZ_Z - 0.18, MEZ_Z - 0.02, F1 - 0.6, F1 + 1.4)
    for x in np.arange(29.0, 62.0, 5.0):
        th = math.asin(0)
        meia = math.sqrt(max(0.0, (R(0.0 if x > CX else math.pi) - 0.6) ** 2 - (x - CX) ** 2))
        box(m, x - 0.2, x + 0.2, TETO - 0.45, TETO - 0.02, CZ - meia, CZ + meia, 0x6a4a30)


def _escada(m):
    g0, g1 = ESC_X - ESC_LARG / 2, ESC_X + ESC_LARG / 2
    for i in range(1, NDEG + 1):
        h = SUB * i; z0 = MEZ_Z + (NDEG - i) * PISADA; z1 = z0 + PISADA
        box(m, g0, g1, max(0.0, h - 0.6), h - 0.08, z0, z1, 0xcfc6b4)
        box(m, g0, g1, h - 0.08, h, z0, z1 + 0.06, 0x8d6039)
        box(m, ESC_X - 0.6, ESC_X + 0.6, h, h + 0.006, z0, z1, 0x7a2f3a)
        _plat(g0, g1, z0 - 0.12, z1 + 0.12, h)
        _col(g0, g1, z0, z1, 0.0, h - 0.5)
        for x in (g0 - 0.1, g1 + 0.1):
            box(m, x - 0.04, x + 0.04, h - 0.4, h + 0.95, z0 + 0.2, z0 + 0.3, 0x5a3e28)
            box(m, x - 0.08, x + 0.08, h + 0.95, h + 1.07, z0, z1 + 0.02, 0x7a5233)
            _col(x - 0.08, x + 0.08, z0, z1, h - 0.6, h + 1.1)


# ---------------------------------------------------------------- portas
def _molduras(m):
    for p in portas():
        y0, h, w = p['y0'], p['alt'], p['meia']
        ang = math.atan2(p['ux'], -p['uz'])
        # túnel pela rocha
        for s in (-1, 1):
            quad(m, fora(p, -0.2, y0, s * w), fora(p, ESP + 0.15, y0, s * w), fora(p, ESP + 0.15, y0 + h, s * w), fora(p, -0.2, y0 + h, s * w), 0xcfc5b3, canal=PEDRA)

        quad(m, fora(p, -0.2, y0 + h, -w), fora(p, ESP + 0.15, y0 + h, -w), fora(p, ESP + 0.15, y0 + h, w), fora(p, -0.2, y0 + h, w), 0xc9bfae, canal=PEDRA)
        quad(m, fora(p, -0.2, y0 + 0.035, -w), fora(p, ESP + 0.4, y0 + 0.035, -w), fora(p, ESP + 0.4, y0 + 0.035, w), fora(p, -0.2, y0 + 0.035, w), 0xd6ccb8, canal=0.047)
        for d in (-0.1, ESP + 0.25):                    # moldura dentro e fora
            for s in (-1, 1):
                c = fora(p, d, y0 + h / 2, s * (w + 0.3))
                obox(m, c[0], c[1], c[2], 0.6, h, 0.45, 0xe4ded2, ang)
                c = fora(p, d, y0 + 0.2, s * (w + 0.3)); obox(m, c[0], c[1], c[2], 0.8, 0.4, 0.62, 0xcdc6b8, ang)
                c = fora(p, d, y0 + h * 0.66, s * (w + 1.0)); _IN._orbe(m, c[0], c[1], c[2], 0.2, 0xffd890, 0.95)
            c = fora(p, d, y0 + h + 0.3); obox(m, c[0], c[1], c[2], 2 * w + 1.3, 0.6, 0.5, 0xe4ded2, ang)
            c = fora(p, d, y0 + h + 0.72); obox(m, c[0], c[1], c[2], 2 * w + 1.7, 0.24, 0.7, 0xcdc6b8, ang)
            c = fora(p, d, y0 + h + 1.05); _IN._orbe(m, c[0], c[1], c[2], 0.28, 0x7fe8ff, 0.95)
        for s in (-1, 1):                               # folhas abertas, encostadas para dentro
            c = fora(p, -0.2 - w / 2, y0 + (h - 0.2) / 2, s * (w + 0.12))
            a2 = math.atan2(p['uz'], p['ux'])
            obox(m, c[0], c[1], c[2], w, h - 0.2, 0.14, 0x6a4529, a2)
            for yy in (0.6, h * 0.5, h - 0.8):
                obox(m, c[0], y0 + yy, c[2], w - 0.1, 0.1, 0.2, 0xb08a3e, a2)


# ---------------------------------------------------------------- estantes curvas e móveis
def _perto_porta(th, r, y0, y1):
    x, z = CX + r * math.cos(th), CZ + r * math.sin(th)
    for p in portas():
        if y1 > p['y0'] and y0 < p['y0'] + p['alt'] + 1.0:
            dx, dz = x - p['x'], z - p['z']
            if abs(-p['uz'] * dx + p['ux'] * dz) < p['meia'] + 2.4 and dx * p['ux'] + dz * p['uz'] > -4: return True
    return False


def _estantes_parede(m, y0, alt, filtro):
    larg = 2.3
    n = int(2 * math.pi * 20.5 / (larg + 0.15))

    for i in range(n):
        th = 2 * math.pi * i / n
        r = R(th) - 0.3
        x, z = CX + r * math.cos(th), CZ + r * math.sin(th)
        if _perto_porta(th, r, y0, y0 + alt) or not filtro(x, z) or i % (n // 20) == 0: continue
        ang = th + math.pi / 2
        t = (math.cos(ang), math.sin(ang)); ci = (-math.cos(th), -math.sin(th))
        def pos(u, d): return x + t[0] * u + ci[0] * d, z + t[1] * u + ci[1] * d
        px, pz = pos(0, -0.2); obox(m, px, y0 + alt / 2, pz, larg, alt, 0.06, 0x4f3420, ang)
        for u in (-larg / 2, larg / 2):
            px, pz = pos(u, 0); obox(m, px, y0 + alt / 2, pz, 0.09, alt, 0.48, 0x7a5233, ang)
        nl = int(alt / 0.75); vao = alt / nl
        for k in range(nl + 1):
            px, pz = pos(0, 0); obox(m, px, y0 + k * vao + 0.03, pz, larg, 0.07, 0.48, 0x6a4529, ang)
        for k in range(nl):
            u = -larg / 2 + 0.1; j = 0
            while u < larg / 2 - 0.2:
                w = 0.13 + 0.2 * _h(i, k, j)
                w = min(w, larg / 2 - 0.08 - u)
                hh = vao * (0.55 + 0.33 * _h(j, i, k + 9))
                px, pz = pos(u + w / 2, 0.02)
                obox(m, px, y0 + k * vao + 0.065 + hh / 2, pz, w * 0.9, hh, 0.32, LIVROS[int(_h(k, j, i) * 97) % len(LIVROS)], ang)
                u += w; j += 1


def _mobilia(m):
    baixo = portas()[0]
    # tapete da porta de baixo até o centro
    quad(m, fora(baixo, -0.5, 0.045, -1.3), fora(baixo, -15, 0.045, -1.3), fora(baixo, -15, 0.045, 1.3), fora(baixo, -0.5, 0.045, 1.3), 0x7a2f3a)
    for s in (-1.3, 1.3):
        quad(m, fora(baixo, -0.5, 0.05, s - 0.08), fora(baixo, -15, 0.05, s - 0.08), fora(baixo, -15, 0.05, s + 0.08), fora(baixo, -0.5, 0.05, s + 0.08), 0xd8b45a)
    escada = lambda x, z: not (abs(x - ESC_X) < 3.5 and z > MEZ_Z - 1 and z < 29)

    _estantes_parede(m, 0.03, 5.2, escada)
    _estantes_parede(m, F1, 4.2, lambda x, z: z < MEZ_Z - 0.6)
    for x, z in ((33.0, 27.0), (40.0, 29.0), (45.0, 26.0), (37.0, 9.0), (46.0, 7.0), (55.0, 10.0)):
        _mesa(m, x, z, 0.03, 2.8, 1.1, True, int(x))
    for x, z in ((33.0, 9.0), (46.0, 4.0), (57.0, 11.0)):
        _mesa(m, x, z, F1, 2.4, 1.0, True, int(z))
    for x, z in ((45.0, 32.0), (58.0, 24.0), (28.0, 14.0), (60.0, 14.0)):
        _vaso(m, x, 0.03, z, 0.7, int(x))
    for x, z in ((36.0, 22.0), (46.0, 22.0), (58.0, 19.0), (43.0, 30.0)):
        box(m, x - 0.02, x + 0.02, TETO - 4.0, TETO, z - 0.02, z + 0.02, 0x2e2a2c)
        _lustre(m, x, TETO - 3.1, z, 1.2, 10)
    for x, z in ((32.0, 11.0), (47.0, 8.0), (57.0, 10.0)):
        _lustre(m, x, TETO, z, 0.9, 8)
    for x, z in ((34.0, 8.0), (46.0, 10.0), (55.0, 8.0)):
        _lustre(m, x, F1 - LAJE, z, 0.7, 6)


# ---------------------------------------------------------------- canos e portais
def _tubo(m, pts, r, cor, lados=14, e=0.0):
    P = [np.array(p, float) for p in pts]
    aneis = []
    for i, p in enumerate(P):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; t /= np.linalg.norm(t)
        ref = np.array((0.0, 0.0, 1.0)) if abs(t[2]) < 0.9 else np.array((1.0, 0.0, 0.0))
        a = np.cross(t, ref); a /= np.linalg.norm(a); b = np.cross(t, a)
        aneis.append([tuple(float(v) for v in p + r * (math.cos(k * 2 * math.pi / lados) * a + math.sin(k * 2 * math.pi / lados) * b)) for k in range(lados)])
    for A, B in zip(aneis, aneis[1:]):
        for k in range(lados):
            l = (k + 1) % lados
            quad(m, A[k], A[l], B[l], B[k], _mulc(cor, 0.82 + 0.3 * abs(math.sin(k * math.pi / lados))), canal=e)



def _bez(a, b, c, d, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append(tuple(u ** 3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t ** 3 * d[k] for k in range(3)))
    return out


def _cano(m, curva, r):
    _tubo(m, curva, r, 0x8d94a6)
    n = len(curva)
    for i in range(3, n - 1, 5):                        # flanges de latão e anéis de energia
        _tubo(m, curva[i - 1:i + 1], r * 1.18, 0xc79a48)
    for i in range(5, n - 1, 5):
        _tubo(m, curva[i:i + 2], r * 1.06, 0x5ff0ff, e=0.95)


def _portal(m, x, z, cor, cor2):
    y = TETO - 0.12
    ring = lambda rr, yy: [(x + rr * math.cos(a), yy, z + rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)]
    _tubo(m, ring(2.3, y - 0.1), 0.26, 0x6a5a9a, 10)
    _tubo(m, ring(2.0, y - 0.3), 0.1, cor, 8, 0.95)
    cores = (cor, 0x241a4a, cor2, 0x1a1238, cor, 0xf4fbff)
    for k, c in enumerate(cores):
        a, b = ring(2.2 - k * 0.36, y - k * 0.004), ring(max(0.02, 2.2 - (k + 1) * 0.36), y - k * 0.004)
        for i in range(40):
            quad(m, a[i], a[i + 1], b[i + 1], b[i], c, canal=0.95 if k % 2 == 0 or k == 5 else 0.0)
    for i in range(8):                                  # cristais runicos em volta
        a = i * math.pi / 4
        _IN._orbe(m, x + 2.75 * math.cos(a), y - 0.35, z + 2.75 * math.sin(a), 0.17, cor2, 0.95)



def _canos(m):
    junta = (40.0, 12.6, 27.0)
    _portal(m, 38.0, 20.0, 0xc070ff, 0x5ff0ff)
    _portal(m, 49.0, 27.0, 0x5ff0ff, 0xc070ff)
    _cano(m, _bez((38.0, TETO - 0.15, 20.0), (38.0, 13.0, 20.0), (40.0, 12.6, 23.0), junta), 0.75)
    _cano(m, _bez((49.0, TETO - 0.15, 27.0), (49.0, 12.6, 27.0), (44.0, 12.6, 27.0), junta), 0.75)
    th = math.atan2(32.9 - CZ, 28.8 - CX)
    fim = pol(th, R(th) + 0.5, 15.5)
    _cano(m, _bez(junta, (36.0, 12.6, 27.6), (fim[0] + 3.5, 15.5, fim[2] - 2.6), fim), 1.15)
    for rr in (1.55, 1.35):                             # nó de união e boca na parede
        _IN._orbe(m, junta[0], junta[1], junta[2], rr, 0x7a80a0 if rr > 1.4 else 0x5ff0ff, 0.0)
    d = (math.cos(th), math.sin(th))
    _tubo(m, [(fim[0] - d[0] * 0.8, 15.5, fim[2] - d[1] * 0.8), (fim[0] - d[0] * 0.3, 15.5, fim[2] - d[1] * 0.3)], 1.55, 0xc79a48, 18)


# ---------------------------------------------------------------- caminhos
def _faixa(mundo, pts, y):
    IN = _IN
    P = IN.reamostrar(pts, 0.5, False); N = IN.normais(P, False)
    for cor, dy in ((0x4d4741, 0.0), (0xb9aa91, 0.0)):
        for i in range(len(P) - 1):
            q = []
            for j, s in ((i, -1), (i + 1, -1), (i + 1, 1), (i, 1)):
                l = math.hypot(*N[j]) or 1.0
                q.append((float(P[j][0] + N[j][0] / l * 1.6 * s), y + dy, float(P[j][1] + N[j][1] / l * 1.6 * s)))
            for t in ((0, 1, 2), (0, 2, 3)):
                for v in t: mundo.vert(q[v], cor, IN.PISO_CAMINHO, (0.0, 1.0, 0.0))


def caminhos(IN):
    baixo, alto = portas()
    trilha = IN._caminho(IN.escadas()[1])

    alvo = next(p for p in trilha if p[1] >= 36.0)
    a, b = fora(baixo, ESP + 0.2), fora(baixo, ESP + 3.0)
    curva = IN._bez((b[0], b[2]), (13.0, b[2]), (3.0, 27.5), alvo, 60)
    p1 = [(a[0], a[2])] + [tuple(p) for p in curva]
    c, d = fora(alto, ESP + 0.2), fora(alto, ESP + 3.2)
    p2 = IN._catmull([(-4.0, 3.0), (-1.3, 4.5), (4.0, 9.0), (11.0, 11.0), (17.0, 10.3), (d[0], d[2]), (c[0], c[2]), (c[0] + 2, c[2] + 1)], 14)
    return p1, [tuple(p) for p in p2]


# ---------------------------------------------------------------- tudo junto
_FAIXA = [0, 0]


def construir(mundo, IN):
    preparar(IN)
    D.limpar()
    _FAIXA[0] = len(mundo.v)
    _paredes(mundo); _pisos(mundo); _escada(mundo); _molduras(mundo); _mobilia(mundo); _canos(mundo)
    p1, p2 = caminhos(IN)
    _faixa(mundo, p1, 0.025)
    _faixa(mundo, p2, BASE_Y + 0.025)
    _FAIXA[1] = len(mundo.v)
    return []


# ---------------------------------------------------------------- limpeza da casca antiga
def _cortar_poligono(poly, n, d):
    """divide um polígono convexo (vértices de 10 valores) pelo plano n.p = d: devolve (fora, dentro)"""
    fora, dentro = [], []
    k = len(poly)
    for i in range(k):
        a, b = poly[i], poly[(i + 1) % k]
        sa = n[0] * a[0] + n[1] * a[1] + n[2] * a[2] - d
        sb = n[0] * b[0] + n[1] * b[1] + n[2] * b[2] - d
        (fora if sa > 1e-9 else dentro).append(a)
        if (sa > 1e-9 and sb < -1e-9) or (sa < -1e-9 and sb > 1e-9):
            t = sa / (sa - sb)
            q = tuple(a[j] + (b[j] - a[j]) * t for j in range(10))
            fora.append(q); dentro.append(q)
    return fora, dentro


def _planos_porta(p):
    ux, uz = p['ux'], p['uz']
    pu = p['x'] * ux + p['z'] * uz
    pv = -p['x'] * uz + p['z'] * ux
    u0, u1 = -0.35, ESP + 1.2
    return [((ux, 0.0, uz), u1 + pu), ((-ux, 0.0, -uz), -(u0 + pu)),
            ((-uz, 0.0, ux), p['meia'] + pv), ((uz, 0.0, -ux), p['meia'] - pv),
            ((0.0, 1.0, 0.0), p['y0'] + p['alt']), ((0.0, -1.0, 0.0), -(p['y0'] + 0.04))]


def finalizar(mundo):
    """chamado no fim de ilha_nova.construir: tira da casca antiga o que ficou DENTRO do salão (a casca de fora não muda)
    e abre, na parede de pedra, o vão das duas portas. A malha da biblioteca (construir) não é tocada."""
    i0, i1 = _FAIXA
    base = mundo.v[:i0] + mundo.v[i1:]
    lib = mundo.v[i0:i1]
    A = np.array(base, dtype=float).reshape(-1, 3, 10)
    c = A[:, :, :3].mean(1)
    r = np.hypot(c[:, 0] - CX, c[:, 2] - CZ)
    th = np.arctan2(c[:, 2] - CZ, c[:, 0] - CX)
    Rr = np.array([R(t) for t in th])
    dentro = (r - Rr < -0.05) & (c[:, 1] > 0.06) & (c[:, 1] < TETO - 0.05)
    A = A[~dentro]
    out = []
    pls = [(_planos_porta(p), p) for p in portas()]
    caixas = []
    for planos, p in pls:
        ex = [(p['x'] + p['ux'] * u - p['uz'] * v, p['z'] + p['uz'] * u + p['ux'] * v) for u in (-0.35, ESP + 1.2) for v in (-p['meia'], p['meia'])]
        caixas.append((min(e[0] for e in ex), max(e[0] for e in ex), min(e[1] for e in ex), max(e[1] for e in ex), p['y0'], p['y0'] + p['alt']))
    mn, mx = A[:, :, :3].min(1), A[:, :, :3].max(1)
    toca = np.zeros(len(A), bool); quais = np.full(len(A), -1)
    for k, (x0, x1, z0, z1, y0, y1) in enumerate(caixas):
        t = (mx[:, 0] >= x0) & (mn[:, 0] <= x1) & (mx[:, 2] >= z0) & (mn[:, 2] <= z1) & (mx[:, 1] >= y0) & (mn[:, 1] <= y1) & ~toca
        quais[t] = k; toca |= t
    cortados = 0
    for i in np.where(toca)[0]:
        cur = [tuple(float(x) for x in v) for v in A[i]]
        for n, d in pls[quais[i]][0]:
            f, di = _cortar_poligono(cur, n, d)
            if len(f) >= 3: out.append(f)
            cur = di
            if len(cur) < 3: break
        cortados += 1
    keepmask = ~toca
    nova = [tuple(v) for t in A[keepmask] for v in t]
    for poly in out:
        for j in range(1, len(poly) - 1):
            nova += [poly[0], poly[j], poly[j + 1]]
    mundo.v[:] = nova + lib
    print('biblioteca: tirados de dentro', int(dentro.sum()), '| triângulos cortados nas portas', cortados)


def luzes_forcadas():
    return [(36.0, 6.5, 22.0), (50.0, 6.5, 22.0), (40.0, 13.0, 9.0), (44.0, 14.0, 24.0)]


def _arr(nome, doc, v, k):
    s = '    /** %s */\n    val %s = floatArrayOf(\n' % (doc, nome)
    for i in range(0, len(v), k):
        s += '        ' + ', '.join('%.3ff' % a for a in v[i:i + k]) + ',\n'
    return s + '    )\n'


def kotlin_consts():

    ps = []
    for p in portas(): ps += [p['x'], p['z'], p['ux'], p['uz'], p['meia'], p['y0'], p['alt']]
    s = _arr('BIB_R', 'biblioteca: raio da parede de dentro, de 2 em 2 graus em volta de (44, 17)', _R, 10)
    s += _arr('BIB_PORTAS', 'biblioteca: portas x, z, ux, uz, meia-largura, piso, altura', ps, 7)
    s += _arr('BIB_MEDIDAS', 'biblioteca: espessura da parede, piso de cima, forro, borda do mezanino (z), laje', [ESP, F1, TETO, MEZ_Z, LAJE], 5)
    s += _arr('BIB_PLAT', 'biblioteca: degraus da escada x0, x1, z0, z1, y', [a for p in D.plat for a in p], 5)
    s += _arr('BIB', 'biblioteca: caixas de colisão x0, x1, z0, z1, y0, y1', [a for p in D.bib for a in p], 6)
    return s
