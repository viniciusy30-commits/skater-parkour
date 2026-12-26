# -*- coding: utf-8 -*-
"""Biblioteca dentro do platô redondo da cachoeira (v136).

A casca de fora do platô NÃO muda: o salão ocupa o miolo (contorno do nível 2 recuado ESP metros).
Duas portas na parede curva: embaixo (y 0, oeste) e em cima (y 9, pelo terraço da casa). O andar de cima é um
mezanino na metade sul (z < MEZ_Z) com cercado, escada reta descendo para o norte. No forro, dois portais
alimentam dois canos que se juntam em um só e seguem até a boca da cachoeira.
As aberturas das portas são recortadas na malha publicada (ver portas()).
"""
import math
import sys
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


def especificacoes_janelas(IN=None):
    """retorna a planta compartilhada das janelas da biblioteca"""
    import fachada_biblioteca as FB
    IN = IN or _IN
    F = FB.Fachada(None, IN, sys.modules[__name__])
    todos = [(FB.BAY_OFF + FB.BAY_STEP * k) % 360.0 for k in range(FB.N_BAYS)]
    return FB.especificacoes_janelas(F, todos)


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
    # a porta de cima fica no meio do trecho onde a plataforma da casa encosta na torre
    import fachada_biblioteca as FB
    return [_porta(th, 2.2, 0.0, 6.0), _porta(th + math.radians(FB.MEIO_CONEXAO), 1.7, F1, 4.4)]



def fora(p, d, y=None, lat=0.0):
    return (p['x'] + p['ux'] * d - p['uz'] * lat, p['y0'] if y is None else y, p['z'] + p['uz'] * d + p['ux'] * lat)


def quad(m, a, b, c, d, cor, e=0.0, canal=None):
    m.quad(a, b, c, d, cor, e if canal is None else canal)


def obox(m, cx, cy, cz, sx, sy, sz, cor, ang, e=0.0):
    m.caixa(cx, cy, cz, sx, sy, sz, cor, e, ang)


# ---------------------------------------------------------------- casca
def _paredes(m, janelas=None):
    import fachada_biblioteca as FB
    janelas = janelas if janelas is not None else especificacoes_janelas()
    def abertura(th, y):
        for q in janelas:
            lateral = abs((th - q['th'] + math.pi) % (2 * math.pi) - math.pi) * (R(th) + ESP)
            if lateral < FB.largura_abertura(q, y): return True
        return False
    n = 240
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        th = (a + b) / 2
        perto = any(abs((th - q['th'] + math.pi) % (2 * math.pi) - math.pi) * (R(th) + ESP) < 1.5 for q in janelas)
        for y0, y1, c in ((0.0, 1.2, 0xb9ad99), (1.2, 8.6, 0xe6dcc8), (8.6, 9.3, 0xa89b86), (9.3, TETO, 0xddd2bd)):
            if not perto:
                quad(m, pol(a, R(a), y0), pol(b, R(b), y0), pol(b, R(b), y1), pol(a, R(a), y1), c, canal=PEDRA)
                continue
            y = y0
            while y < y1 - 1e-6:
                yy = min(y1, y + 0.12)
                ym = (y + yy) / 2
                if not abertura(th, ym):
                    quad(m, pol(a, R(a), y), pol(b, R(b), y), pol(b, R(b), yy), pol(a, R(a), yy), c, canal=PEDRA)
                y = yy
    for ang in FB.planta(math.degrees(portas()[0]['th']))[0]:   # pilastras no ângulo exato das da fachada
        a = math.radians(ang)
        p = pol(a, R(a) - 0.14, TETO / 2)
        obox(m, p[0], p[1], p[2], 0.72, TETO, 0.34, 0xc5beae, a + math.pi / 2)


def _molduras_janelas(m, janelas):
    """caixilhos internos, peitoris de madeira e montantes alinhados ao vão"""
    import fachada_biblioteca as FB
    F = FB.Fachada(m, _IN, sys.modules[__name__])
    d0, d1 = -ESP - 0.24, -ESP + 0.03
    for q in janelas:
        th = q['th']
        if q['kind'] == 'circular':
            n = 24; r = q['r']; cy = q['cy']
            for i in range(n):
                a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                F.prisma_vy(th, [((r - 0.03) * math.cos(a0), cy + (r - 0.03) * math.sin(a0)),
                                 ((r - 0.03) * math.cos(a1), cy + (r - 0.03) * math.sin(a1)),
                                 ((r + 0.15) * math.cos(a1), cy + (r + 0.15) * math.sin(a1)),
                                 ((r + 0.15) * math.cos(a0), cy + (r + 0.15) * math.sin(a0))], d0, d1, 0x72563c, e=0.0)
            F.caixa_c(th, -0.035, 0.035, cy - r + 0.12, cy + r - 0.12, d0, d1, 0x49382a, e=0.0)
            F.caixa_c(th, -r + 0.08, r - 0.08, cy - 0.035, cy + 0.035, d0, d1, 0x49382a, e=0.0)
            continue
        sill, h, w = q['sill'], q['h_reta'], q['w']
        dentro = FB._arco_ogival(w, h)
        fora_ = FB._arco_ogival(w + 0.15, h + 0.04)
        for i in range(len(dentro) - 1):
            pts = [(dentro[i][0], sill + dentro[i][1]), (fora_[i][0], sill + fora_[i][1]),
                   (fora_[i + 1][0], sill + fora_[i + 1][1]), (dentro[i + 1][0], sill + dentro[i + 1][1])]
            F.prisma_vy(th, pts, d0, d1, (0x72563c, 0x84674a)[i % 2], e=0.0)
        F.caixa_c(th, -w - 0.15, w + 0.15, sill - 0.15, sill - 0.04, d0 - 0.08, d1, 0x77563b, e=0.0)
        F.caixa_c(th, -0.035, 0.035, sill + 0.08, sill + h + math.sqrt(3) * w - 0.12, d0, d1, 0x49382a, e=0.0)
        F.caixa_c(th, -w + 0.04, w - 0.04, sill + h - 0.035, sill + h + 0.035, d0, d1, 0x49382a, e=0.0)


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
    # Térreo em carpete vinho uniforme; a faixa de entrada/caminhos é aplicada por cima.
    _disco(m, 0.03, -10, 45, (0x7d2738, 0x812b3c), 1.4, 0.0)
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
    for a, b in ((x0, CX + R(0.0) - ESC_W - 0.15),):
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


# ---------------------------------------------------------------- escada curva encostada na parede leste
ESC_N, ESC_W = 45, 2.7     # 45 degraus de 20 cm; 30 cm de fundo no meio da largura


def _th_topo():
    return math.asin(-1.0 / (R(0.0) - 1.4))


def _esc_rm():
    return R(_th_topo() + 0.4) - 1.4


def _esc_th0():
    return _th_topo() + ESC_N * 0.3 / _esc_rm()


def _viga(m, p, q, w, h, c, e=0.0):
    """barra inclinada contínua de p até q (p, q: centro da face de baixo)"""
    dx, dz = q[0] - p[0], q[2] - p[2]; l = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / l * w / 2, dx / l * w / 2
    A = [(p[0] + nx, p[1], p[2] + nz), (p[0] - nx, p[1], p[2] - nz), (p[0] - nx, p[1] + h, p[2] - nz), (p[0] + nx, p[1] + h, p[2] + nz)]
    B = [(q[0] + nx, q[1], q[2] + nz), (q[0] - nx, q[1], q[2] - nz), (q[0] - nx, q[1] + h, q[2] - nz), (q[0] + nx, q[1] + h, q[2] + nz)]
    for i in range(4):
        j = (i + 1) % 4
        m.quad(A[i], A[j], B[j], B[i], c, e)
    m.quad(A[0], A[1], A[2], A[3], c, e); m.quad(B[0], B[1], B[2], B[3], c, e)


def _escada(m):
    top = _th_topo(); dth = (_esc_th0() - top) / ESC_N; sub = F1 / ESC_N
    def P(th, dr, y):                                   # dr: quanto para dentro a partir da parede
        return pol(th, R(th) - dr, y)
    ant = None
    for i in range(ESC_N):
        a, b = _esc_th0() - i * dth, _esc_th0() - (i + 1) * dth
        h = sub * (i + 1); o, n = 0.05, 0.05 + ESC_W
        # Madeira detalhada e fechamento completo até o chão.
        th = (a + b) / 2; ang = th + math.pi / 2
        m.quad(P(a, o, h), P(b, o, h), P(b, n + 0.1, h), P(a, n + 0.1, h), 0x926640)
        borda = a + (b - a) * 0.12
        m.quad(P(a, o, h + 0.005), P(borda, o, h + 0.005), P(borda, n + 0.1, h + 0.005), P(a, n + 0.1, h + 0.005), 0xb18456)
        for d in (0.48, 1.05, 1.63, 2.22):
            m.quad(P(borda, d, h + 0.006), P(b, d, h + 0.006), P(b, d + 0.018, h + 0.006), P(borda, d + 0.018, h + 0.006), 0x76502f)
        m.quad(P(a, o, h), P(a, n, h), P(a, n, h - sub), P(a, o, h - sub), 0x765032)
        m.quad(P(a, n, h), P(b, n, h), P(b, n, 0.0), P(a, n, 0.0), 0x67462e)
        m.quad(P(a, o, 0.0), P(b, o, 0.0), P(b, o, h), P(a, o, h), 0x67462e)
        if i == ESC_N - 1:
            m.quad(P(b, o, 0.0), P(b, n, 0.0), P(b, n, h), P(b, o, h), 0x67462e)
        if h > 0.18:
            m.quad(P(a, n + 0.025, 0.16), P(b, n + 0.025, 0.16), P(b, n + 0.025, 0.025), P(a, n + 0.025, 0.025), 0x4e3423)
        if i % 3 == 0 and h > 0.55:
            c = P(th, n + 0.05, 0)
            obox(m, c[0], h / 2, c[2], 0.09, h - 0.18, 0.08, 0x80583a, ang)
        for d in (0.6, 1.45, 2.3):                                             # colisão e apoio dos pés
            c = P(th, d, 0); meio = 0.52
            _plat(c[0] - meio, c[0] + meio, c[2] - meio, c[2] + meio, h)
        c = P(th, n - 0.5, 0)
        if h > 1.4: _col(c[0] - 0.4, c[0] + 0.4, c[2] - 0.4, c[2] + 0.4, 0.0, h - 1.2)
        # guarda-corpo do lado de dentro: balaústres torneados e corrimão contínuo
        c = P(th, n - 0.05, h)
        m.torno(c[0], h, c[2], [(0.07, 0), (0.035, 0.12), (0.075, 0.42), (0.03, 0.75), (0.05, 1.0)], 0x5a3e28, 0.0, 8)
        _col(c[0] - 0.14, c[0] + 0.14, c[2] - 0.14, c[2] + 0.14, h - 0.3, h + 1.1)
        r0, r1 = P(a, n - 0.05, h - sub / 2 + 1.0), P(b, n - 0.05, h + sub / 2 + 1.0)
        _viga(m, r0, r1, 0.17, 0.12, 0x7a5233)
        _viga(m, (r0[0], r0[1] + 0.12, r0[2]), (r1[0], r1[1] + 0.12, r1[2]), 0.09, 0.03, 0xc79a48)
        _viga(m, P(a, n + 0.02, h - sub / 2 - 0.06), P(b, n + 0.02, h + sub / 2 - 0.06), 0.06, 0.09, 0xc79a48)
        if i % 7 == 3:                                                          # arandelas na parede
            c = P(th, 0.18, 0); obox(m, c[0], h + 1.9, c[2], 0.3, 0.45, 0.18, 0x6a4a30, ang)
            c = P(th, 0.38, 0); _IN._orbe(m, c[0], h + 2.25, c[2], 0.17, 0xffd890, 0.95); D.luzes.append((round(c[0], 2), round(h + 2.25, 2), round(c[2], 2)))
        elif i % 4 == 1:                                                        # quadros subindo junto
            c = P(th, 0.1, 0); obox(m, c[0], h + 2.3, c[2], 1.0, 1.25, 0.08, 0xc79a48, ang)
            c = P(th, 0.16, 0); obox(m, c[0], h + 2.3, c[2], 0.82, 1.07, 0.05, (0x2f5d7a, 0x4a6b3a, 0x5b3f6e)[i % 3], ang)
            c = P(th, 0.2, 0); obox(m, c[0], h + 2.05, c[2], 0.82, 0.45, 0.03, 0x39503a, ang)
            _IN._orbe(m, c[0], h + 2.55, c[2], 0.09, 0xfff0c0, 0.6)
    for th, y in ((_esc_th0(), sub), (top, F1)):                                   # pilares de início e de chegada
        c = P(th, ESC_W, 0)
        m.torno(c[0], y - sub, c[2], [(0.22, 0), (0.16, 0.2), (0.14, 1.15), (0.22, 1.25), (0.0, 1.35)], 0x6a4529, 0.0, 10)
        _IN._orbe(m, c[0], y - sub + 1.6, c[2], 0.2, 0xffe2a8, 0.95)


# ---------------------------------------------------------------- portas
def alt_folha(h):
    """altura (a partir do piso do vão) da folha da porta; acima dela fica a bandeira fixa (o Kotlin usa a mesma conta)"""
    return h - 1.9 if h > 5.0 else h - 1.2


def _portal_fora(m, p):
    """Portal de fora (v146): pilastras caneladas com base e capitel, entablamento com friso, dentículos e cornija,
    arco de aduelas com fecho dourado e um sol de raios dourados no tímpano. Tudo acompanha a curva da parede
    (cada peça é medida a partir da face de fora, em cada ponto) e nenhuma face fica no mesmo plano de outra:
    cada camada salta pelo menos 1,5 cm sobre a de baixo."""
    y0, h, w = p['y0'], p['alt'], p['meia']
    R0 = R(p['th']); RO = R0 + ESP
    tang = math.atan2(p['ux'], -p['uz'])
    PED, OURO, OURO_E = 0xe4ded2, 0xc79a48, 0xf2d27a

    def OF(v): return math.sqrt(max(RO * RO - v * v, 1.0)) - R0
    def phi(v): return math.asin(max(-.95, min(.95, v / RO)))

    def B(v0, v1, ya, yb, d0, d1, cor, e=0.0):
        """caixa entre as laterais v0..v1 e as alturas ya..yb (relativas ao piso do vão); d0..d1 medidos a partir da face de fora"""
        vc = (v0 + v1) / 2
        c = fora(p, OF(vc) + (d0 + d1) / 2, y0 + (ya + yb) / 2, vc)
        obox(m, c[0], c[1], c[2], v1 - v0, yb - ya, d1 - d0, cor, tang + phi(vc), e)

    def BL(v0, v1, ya, yb, d0, d1, cor, e=0.0, passo=.45):
        """faixa comprida: pedaços que seguem a curva, com 3 cm de sobreposição para não abrir fresta"""
        n = max(1, int(math.ceil((v1 - v0) / passo)))
        for i in range(n):
            B(v0 + (v1 - v0) * i / n - .03, v0 + (v1 - v0) * (i + 1) / n + .03, ya, yb, d0, d1, cor, e)

    def LR(a, b): return [(min(s_ * a, s_ * b), max(s_ * a, s_ * b)) for s_ in (-1, 1)]

    def bola(v, y, d, r, cor, e):
        c = fora(p, OF(v) + d, y0 + y, v)
        m.bola(c[0], c[1], c[2], r, cor, e, 8, 5)

    def EX(pts, d0, d1, cor, e=0.0):
        """prisma convexo extrudado para fora; pts = [(v, y relativo)]; a frente e o fundo acompanham a curva"""
        P1 = [fora(p, OF(v) + d1, y0 + y, v) for v, y in pts]
        P0 = [fora(p, OF(v) + d0, y0 + y, v) for v, y in pts]
        u = np.array((p['ux'], 0.0, p['uz']))
        ctr = np.mean(P1, axis=0)

        def T(a, b, c, out):
            n = np.cross(np.subtract(b, a), np.subtract(c, a))
            if np.dot(n, out) < 0: b, c = c, b
            m.tri(a, b, c, cor, e)
        for i in range(1, len(pts) - 1): T(P1[0], P1[i], P1[i + 1], u)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            out = (np.array(P1[i]) + np.array(P1[j])) / 2 - ctr; out[1] *= 1.0
            T(P1[i], P1[j], P0[j], out); T(P1[i], P0[j], P0[i], out)

    sw = w + 0.95

    # placa de fundo e moldura do vão (ombreiras + verga, com friso dourado)
    for v0, v1 in LR(w - .05, sw): B(v0, v1, 0, h, -.12, .10, 0xd6cfc0)
    for v0, v1 in LR(w - .26, w - .04):
        B(v0, v1, .05, h - .06, -.10, .30, PED)
        B((v0 + v1) / 2 - .02, (v0 + v1) / 2 + .02, .12, h - .30, .30, .325, OURO)
    BL(-(w - .04), w - .04, h - .30, h - .06, -.10, .30, PED)
    BL(-(w - .5), w - .5, h - .19, h - .15, .30, .325, OURO)

    # pilastras: plinto, base, fuste com caneluras, colarino e capitel
    for s_ in (-1, 1):
        L = lambda a, b: (min(s_ * a, s_ * b), max(s_ * a, s_ * b))
        B(*L(w + .12, w + .88), 0, .55, .04, .50, 0xc4bcab)
        B(*L(w + .08, w + .92), .55, .66, .04, .53, 0xd9d2c3)
        B(*L(w + .14, w + .86), .66, .70, .20, .545, OURO)
        B(*L(w + .22, w + .78), .70, h - .26, .06, .36, 0xcfc7b6)
        for k in range(3):                                            # caneluras: três frisos claros e sulcos escuros entre eles
            vc = s_ * (w + .30 + .20 * k)
            B(vc - .045, vc + .045, .78, h - .34, .36, .385, 0xf1ebdd)
        for k in range(2):
            vc = s_ * (w + .40 + .20 * k)
            B(vc - .028, vc + .028, .78, h - .34, .36, .375, 0x8d8576)
        B(*L(w + .17, w + .83), h - .26, h - .12, .06, .44, 0xe0d9ca)
        B(*L(w + .09, w + .91), h - .12, h, .04, .50, 0xece6d8)
        B(*L(w + .13, w + .87), h - .085, h - .045, .20, .515, OURO)
        bola(s_ * (w + .5), h - .19, .46, .06, OURO_E, .3)

    # entablamento: arquitrave, friso azul com rosetas douradas, dentículos, cornija e cimácio
    BL(-sw, sw, h, h + .28, -.06, .44, PED)
    BL(-sw + .06, sw - .06, h + .28, h + .31, .44, .465, OURO)
    BL(-sw, sw, h + .31, h + .76, -.06, .34, 0x2d3a55)
    k = 0
    while -sw + .35 + .40 * k < sw - .25:
        bola(-sw + .35 + .40 * k, h + .535, .36, .075, OURO_E, .35); k += 1
    BL(-sw, sw, h + .76, h + .90, -.06, .32, 0xcbc3b2)
    k = 0
    while -sw + .10 + .26 * k < sw - .05:
        v = -sw + .10 + .26 * k
        B(v - .06, v + .06, h + .76, h + .90, .32, .50, 0xe9e2d2); k += 1
    BL(-(sw + .15), sw + .15, h + .90, h + 1.12, -.06, .66, 0xece6d8)
    BL(-(sw + .12), sw + .12, h + 1.12, h + 1.22, .12, .62, OURO)

    # arco de aduelas sobre o entablamento, com fecho e tímpano em sol
    yc = h + 1.22; sa = sw + .05; ry = .5 * sa; bw = .52; bwy = bw * .8
    ai, bi = sa - bw, ry - bwy
    n = 15
    for i in range(n):
        if i == n // 2: continue
        t0, t1 = math.pi * i / n + .006, math.pi * (i + 1) / n - .006
        q = [(sa * math.cos(t0), yc + ry * math.sin(t0)), (sa * math.cos(t1), yc + ry * math.sin(t1)),
             (ai * math.cos(t1), yc + bi * math.sin(t1)), (ai * math.cos(t0), yc + bi * math.sin(t0))]
        EX(q, -.06, .34, (0xdcd5c6, 0xe9e3d6)[i % 2])
    EX([(.21, yc + ry + .2), (-.21, yc + ry + .2), (-.15, yc + bi - .12), (.15, yc + bi - .12)], -.06, .46, 0xf0eadc)
    B(-.09, .09, yc + ry + .02, yc + ry + .14, .46, .48, OURO)
    for i in range(14):                                               # tímpano azul em leque
        t0, t1 = math.pi * i / 14, math.pi * (i + 1) / 14
        EX([(0, yc), ((ai + .02) * math.cos(t0), yc + (bi + .02) * math.sin(t0)), ((ai + .02) * math.cos(t1), yc + (bi + .02) * math.sin(t1))],
           -.06, .10, 0x253250)
    for i in range(9):                                                # raios dourados
        t = .24 + (math.pi - .48) * i / 8
        dv, dy = math.cos(t), math.sin(t)
        re = 1.0 / math.sqrt((dv / ai) ** 2 + (dy / bi) ** 2) - .18
        r1 = .42; nv, ny = -dy, dv
        EX([(dv * r1 + nv * .035, yc + dy * r1 + ny * .035), (dv * re + nv * .12, yc + dy * re + ny * .12),
            (dv * re - nv * .12, yc + dy * re - ny * .12), (dv * r1 - nv * .035, yc + dy * r1 - ny * .035)], .10, .17, OURO_E, .45)
    c = fora(p, OF(0) + .22, y0 + yc + .02, 0)
    m.bola(c[0], c[1], c[2], .27, OURO_E, .5, 10, 6, .85)
    for i in range(9):                                                # pérolas em volta do medalhão
        t = .2 + (math.pi - .4) * i / 8
        bola(.50 * math.cos(t), yc + .50 * math.sin(t), .19, .04, 0xfff2c8, .35)


def _molduras(m):
    """Portais refeitos (v145). Nada coplanar: cada peça decorativa é uma caixa afundada na vizinha e salta pelo menos 1,5 cm,
    senão o arco piscava (as faces da faixa dourada e da ombreira ficavam no mesmo plano). As folhas das portas NÃO estão aqui:
    abrem e fecham no jogo (Sala.kt). Aqui ficam o túnel, a moldura de fora, o requadro de dentro, a soleira e a bandeira fixa."""
    for p in portas():
        y0, h, w = p['y0'], p['alt'], p['meia']
        tang = math.atan2(p['ux'], -p['uz'])
        lf = alt_folha(h)
        R0 = R(p['th'])

        # túnel: laterais, forro e piso (quatro quadros que não se sobrepõem)
        for s_ in (-1, 1):
            quad(m, fora(p, -0.20, y0, s_ * w), fora(p, ESP + 0.15, y0, s_ * w),
                 fora(p, ESP + 0.15, y0 + h, s_ * w), fora(p, -0.20, y0 + h, s_ * w), 0xcfc5b3, canal=PEDRA)
        quad(m, fora(p, -0.20, y0 + h - 0.015, -w), fora(p, ESP + 0.15, y0 + h - 0.015, -w),
             fora(p, ESP + 0.15, y0 + h - 0.015, w), fora(p, -0.20, y0 + h - 0.015, w), 0xc9bfae, canal=PEDRA)
        quad(m, fora(p, -0.20, y0 + 0.035, -w), fora(p, ESP + 0.40, y0 + 0.035, -w),
             fora(p, ESP + 0.40, y0 + 0.035, w), fora(p, -0.20, y0 + 0.035, w), 0xd6ccb8, canal=0.047)

        _portal_fora(m, p)

        # requadro de dentro: fica na face da parede (fora do vão), acompanha a curva da parede
        def face(v):
            return math.sqrt(max(R0 * R0 - v * v, 1.0)) - R0
        for s_ in (-1, 1):
            v = s_ * (w + 0.13); c = fora(p, face(v) + 0.01, y0 + 0.05 + (h + 0.28 - 0.05) / 2, v)
            obox(m, c[0], c[1], c[2], 0.26, h + 0.23, 0.10, 0xe4ded2, tang)
        nseg = 7; larg = 2 * (w + 0.26)
        for i in range(nseg):
            v = -(w + 0.26) + larg * (i + 0.5) / nseg
            c = fora(p, face(v) + 0.01, y0 + h + 0.13, v)
            obox(m, c[0], c[1], c[2], larg / nseg + 0.04, 0.26, 0.10, 0xe4ded2, tang)

        # soleira de pedra (1,5 cm acima do piso do túnel)
        c = fora(p, ESP / 2, y0 + 0.025, 0.0)
        obox(m, c[0], c[1], c[2], 2 * w - 0.10, 0.05, 0.56, 0xb9b0a2, tang)

        # bandeira fixa acima das folhas: faixa de madeira, travessa que cobre o topo das folhas e vidraças acesas
        yb, yt = y0 + lf, y0 + h - 0.14
        c = fora(p, ESP / 2, (yb + yt) / 2, 0.0)
        obox(m, c[0], c[1], c[2], 2 * w - 0.04, yt - yb, 0.12, 0x6a4529, tang)
        c = fora(p, ESP / 2, yb + 0.04, 0.0)
        obox(m, c[0], c[1], c[2], 2 * w - 0.04, 0.16, 0.20, 0x4a2f1c, tang)                  # travessa (cobre o topo das folhas)
        c = fora(p, ESP / 2, yt - 0.04, 0.0)
        obox(m, c[0], c[1], c[2], 2 * w - 0.04, 0.16, 0.20, 0x4a2f1c, tang)
        n = 5 if w < 2.0 else 6
        pw = (2 * w - 0.5 - 0.12 * (n - 1)) / n
        for i in range(n):
            v = -(w - 0.25) + pw / 2 + i * (pw + 0.12)
            c = fora(p, ESP / 2, (yb + yt) / 2 + 0.0, v)
            obox(m, c[0], c[1], c[2], pw, yt - yb - 0.5, 0.16, 0xe6cd9a, tang, 0.22)
        c = fora(p, ESP / 2, (yb + yt) / 2, 0.0)
        obox(m, c[0], c[1], c[2], 2 * w - 0.46, 0.04, 0.19, 0x9a7a40, tang)                  # travessa dourada no meio das vidraças
        for i in range(1, n):
            c = fora(p, ESP / 2, (yb + yt) / 2, -(w - 0.25) + i * (pw + 0.12) - 0.06)
            obox(m, c[0], c[1], c[2], 0.05, yt - yb - 0.34, 0.19, 0x9a7a40, tang)           # montantes dourados entre as vidraças


# ---------------------------------------------------------------- estantes curvas e móveis
def _perto_porta(th, r, y0, y1):
    x, z = CX + r * math.cos(th), CZ + r * math.sin(th)
    for p in portas():
        if y1 > p['y0'] and y0 < p['y0'] + p['alt'] + 1.0:
            dx, dz = x - p['x'], z - p['z']
            if abs(-p['uz'] * dx + p['ux'] * dz) < p['meia'] + 2.4 and dx * p['ux'] + dz * p['uz'] > -4: return True
    return False


def _estante(m, x, z, a, y0, alt, larg, seed, dep=0.9, escada=False):
    """estante gigante de madeira entalhada. (x, z): centro da face de trás; a: ângulo da tangente (o lado de dentro é (-sen a, cos a))"""
    ci = (-math.sin(a), math.cos(a)); t = (math.cos(a), math.sin(a))
    def put(u, d, yc, sx, sy, sz, cor):
        obox(m, x + t[0] * u + ci[0] * d, yc, z + t[1] * u + ci[1] * d, sx, sy, sz, cor, a)
    escura, media, clara, latao = 0x3b2616, 0x6b4426, 0x8a5a36, 0xc79a48
    put(0, 0.03, y0 + alt / 2, larg, alt, 0.06, escura)                       # fundo
    for lado in (-1, 1):
        u = lado * (larg / 2 - 0.14)
        put(u, dep / 2, y0 + alt / 2, 0.28, alt, dep, media)                   # pilastras
        put(u, dep / 2, y0 + alt - 0.12, 0.42, 0.24, dep + 0.1, clara)         # capitel
        put(u, dep + 0.03, y0 + alt / 2, 0.05, alt - 0.7, 0.05, latao)         # friso de latão
    # Soco corrido apoiado no piso: sem pés nem vão sob a estante.
    put(0, dep / 2 + 0.02, y0 + 0.045, larg, 0.09, dep + 0.14, media)
    nl = max(3, int(alt / 0.95)); vao = (alt - 0.55) / nl
    for k in range(nl + 1):
        yb = y0 + 0.32 + k * vao
        put(0, dep / 2 + 0.03, yb, larg - 0.56, 0.07, dep - 0.06, 0x7a4f2e)
    for k in range(nl):
        yb = y0 + 0.32 + k * vao + 0.035
        u = -(larg / 2 - 0.28) + 0.05; j = 0
        fim = larg / 2 - 0.28 - 0.05
        while u < fim - 0.1:
            w = min(0.1 + 0.2 * _h(seed, k, j), fim - u)
            hh = min(vao - 0.14, vao * (0.5 + 0.42 * _h(j, seed, k + 9)))
            dp = 0.5 + 0.2 * _h(k, j, seed + 3)
            cor = LIVROS[int(_h(k, j, seed) * 97) % len(LIVROS)]
            put(u + w / 2, dep - 0.1 - dp / 2, yb + hh / 2, w * 0.92, hh, dp, cor)
            if _h(j, k, seed + 5) < 0.42:                                      # lombada com faixa dourada

                put(u + w / 2, dep - 0.095, yb + hh * (0.55 + 0.25 * _h(j, k, seed + 7)), w * 0.94, 0.03, 0.012, 0xd9b45e)
            u += w + 0.012; j += 1
    put(0, dep / 2 + 0.05, y0 + alt + 0.14, larg + 0.1, 0.28, dep + 0.2, clara)    # cornija
    put(0, dep / 2 + 0.08, y0 + alt + 0.34, larg + 0.24, 0.12, dep + 0.34, media)
    put(0, dep / 2 + 0.05, y0 + alt + 0.46, larg - 0.3, 0.14, dep + 0.1, escura)
    put(0, dep + 0.1, y0 + alt * 0.8, larg - 0.35, 0.045, 0.045, latao)           # trilho da escada
    if escada:
        for lado in (-1, 1):
            put(-0.2 + lado * 0.32, dep + 0.34, y0 + alt * 0.4, 0.06, alt * 0.8, 0.06, 0x7a5233)
        for k in range(int(alt * 0.8 / 0.42)):
            put(-0.2, dep + 0.34, y0 + 0.3 + k * 0.42, 0.7, 0.05, 0.07, 0x9a6b43)
        put(-0.2, dep + 0.22, y0 + alt * 0.8, 0.8, 0.07, 0.07, latao)
    if seed % 3 == 0:
        px, pz = x + t[0] * (larg / 2 - 0.14) + ci[0] * (dep + 0.15), z + t[1] * (larg / 2 - 0.14) + ci[1] * (dep + 0.15)
        _IN._orbe(m, px, y0 + alt - 0.55, pz, 0.15, 0xffe2a8, 0.95)
        D.luzes.append((round(px, 2), round(y0 + alt - 0.55, 2), round(pz, 2)))


def _estantes_parede(m, y0, alt, filtro, janelas=None):
    import fachada_biblioteca as FB
    # Cada módulo ocupa um eixo estrutural da mesma grade usada pela fachada.
    larg = 3.15
    for i, ang_div in enumerate(FB.planta(math.degrees(portas()[0]['th']))[0]):
        th = math.radians(ang_div)
        meio = (larg / 2 + 0.15) / R(th)
        e0, e1 = pol(th - meio, R(th - meio) - 0.1, 0), pol(th + meio, R(th + meio) - 0.1, 0)
        a = math.atan2(e1[2] - e0[2], e1[0] - e0[0])                           # alinhada à parede de verdade
        ci = (-math.sin(a), math.cos(a))
        x, z = (e0[0] + e1[0]) / 2, (e0[2] + e1[2]) / 2
        recuo = 0.0                                                            # nenhum ponto das costas atravessa a parede
        for k in range(13):
            q = pol(th - meio + meio * k / 6, R(th - meio + meio * k / 6) - 0.1, 0)
            recuo = max(recuo, (q[0] - x) * ci[0] + (q[2] - z) * ci[1])
        if recuo > 0.6: continue
        x, z = x + ci[0] * recuo, z + ci[1] * recuo
        r = math.hypot(x - CX, z - CZ)
        # Libera o módulo isolado junto ao pé da escada; os nichos sob os degraus
        # são gerados separadamente em _escada() e permanecem intactos.
        inicio = pol(_esc_th0(), R(_esc_th0()) - 0.1, 0.0)
        estante_no_pe = y0 < 1.0 and math.hypot(x - inicio[0], z - inicio[2]) < 2.5
        janela_na_frente = False
        for q in janelas or ():
            amostras = (y0, y0 + alt * 0.25, y0 + alt * 0.5, y0 + alt * 0.75, y0 + alt)
            meia = max(FB.largura_abertura(q, yy) for yy in amostras)
            dist = abs((th - q['th'] + math.pi) % (2 * math.pi) - math.pi) * (R(th) + ESP)
            if meia > 0 and dist < meia + larg * 0.5 + 0.18:
                janela_na_frente = True; break
        if _perto_porta(th, R(th), y0, y0 + alt) or janela_na_frente or not filtro(x, z) or estante_no_pe: continue
        _estante(m, x, z, a, y0, alt, larg, i * 7 + int(y0), escada=(i % 5 == 0 and y0 < 1.0))
        for u in (-0.75, 0.75):                                                 # não dá para atravessar a estante
            px, pz = x + math.cos(a) * u - math.sin(a) * 0.45, z + math.sin(a) * u + math.cos(a) * 0.45
            _col(px - 0.7, px + 0.7, pz - 0.6, pz + 0.6, y0, y0 + alt)


def _poltrona(m, x, z, y0, ang):
    """poltrona de leitura (ang: direção para onde olha quem senta)"""
    co, si = math.cos(ang), math.sin(ang)
    P = lambda lx, lz: (x + lx * co - lz * si, z + lx * si + lz * co)
    obox(m, x, y0 + 0.22, z, 0.9, 0.3, 0.9, 0x5a3a24, ang)
    obox(m, x, y0 + 0.46, z, 0.8, 0.2, 0.8, 0x7a2f3a, ang)
    px, pz = P(0, 0.4); obox(m, px, y0 + 0.85, pz, 0.9, 0.9, 0.2, 0x6a2a36, ang)
    for s in (-1, 1):
        px, pz = P(s * 0.46, 0.0); obox(m, px, y0 + 0.55, pz, 0.14, 0.4, 0.9, 0x5a3a24, ang)
    _col(x - 0.5, x + 0.5, z - 0.5, z + 0.5, y0, y0 + 1.0)


# ---------------------------------------------------------------- decoração viva
def _local(m, x, z, ang, y0=0.0):
    """devolve b(lx, y, lz, sx, sy, sz, cor, giro, brilho) no referencial do móvel; lz aponta para a frente"""
    co, si = math.cos(ang), math.sin(ang)
    P = lambda lx, lz: (x + lx * co - lz * si, z + lx * si + lz * co)
    def b(lx, y, lz, sx, sy, sz, cor, giro=0.0, e=0.0):
        px, pz = P(lx, lz); m.caixa(px, y0 + y, pz, sx, sy, sz, cor, e, ang + giro)
    return b, P


def _colr(x, z, r, y0, h):
    _col(x - r, x + r, z - r, z + r, y0, y0 + h)


def _tapete(m, x, z, y, r, c1, c2, c3=0xd8b45a):
    for i, (rr, c) in enumerate(((r, c3), (r - 0.14, c1), (r * 0.72, c3), (r * 0.67, c2), (r * 0.3, c3), (r * 0.24, c1))):
        yy = y + 0.004 * i
        for k in range(36):
            a, b = 2 * math.pi * k / 36, 2 * math.pi * (k + 1) / 36
            m.tri((x, yy, z), (x + rr * math.cos(a), yy, z + rr * math.sin(a)), (x + rr * math.cos(b), yy, z + rr * math.sin(b)), c)


def _vela(m, x, y, z, h=0.22):
    m.torno(x, y, z, [(0.07, 0), (0.07, 0.02), (0.028, 0.03), (0.028, h), (0.0, h)], 0xf2e6c8, 0.0, 6)
    _IN._orbe(m, x, y + h + 0.07, z, 0.045, 0xffc860, 0.98)


def _pilha(m, x, y, z, n, seed):
    for k in range(n):
        m.caixa(x, y + 0.05 + 0.1 * k, z, 0.42 - 0.02 * k, 0.09, 0.3, LIVROS[(seed + k * 5) % len(LIVROS)], 0.0, _h(seed, k) * 0.9)
        m.caixa(x, y + 0.05 + 0.1 * k, z, 0.38 - 0.02 * k, 0.06, 0.31, 0xf2ead8, 0.0, _h(seed, k) * 0.9)


def _folhas(m, x, y, z, r, k):
    for i in range(9):
        a = i * 2.4 + k; d = r * (0.25 + 0.7 * _h(i, k)); yy = y + r * 0.55 * (_h(k, i) - 0.5)
        rr = r * (0.38 + 0.22 * _h(i, i, k))
        m.torno(x + d * math.cos(a), yy - rr * 0.6, z + d * math.sin(a), [(0.0, 0), (rr * 0.85, rr * 0.25), (rr, rr * 0.65), (rr * 0.6, rr * 1.05), (0.0, rr * 1.25)],
                (0x4f8a3c, 0x3f7a35, 0x67a046, 0x2f6a36)[(i + k) % 4], 0.0, 7)


def _planta(m, x, y, z, k, alta=1.0):
    m.torno(x, y, z, [(0.22, 0), (0.34, 0.5), (0.38, 0.55), (0.3, 0.58), (0.0, 0.56)], 0xb5653c, 0.0, 12)
    _folhas(m, x, y + 0.6 + 0.45 * alta, z, 0.5, k)
    if alta > 0.6: _folhas(m, x, y + 0.6 + 1.0 * alta, z, 0.36, k + 3)
    _colr(x, z, 0.35, y, 1.0)


def _cipo(m, x, y, z, n, k):
    for i in range(n):
        px = x + 0.05 * math.sin(i * 1.7 + k)
        m.caixa(px, y - 0.14 * i - 0.07, z, 0.025, 0.14, 0.025, 0x3f6a30)
        m.caixa(px + (0.07 if i % 2 else -0.07), y - 0.14 * i - 0.08, z, 0.13, 0.07, 0.05, (0x5a9440, 0x437c34)[i % 2], 0.0, i * 0.8)


def _livro_voando(m, x, y, z, a, cor):
    b, P = _local(m, x, z, a, y)
    for s in (-1, 1):
        b(s * 0.19, 0.05, 0, 0.38, 0.03, 0.5, cor); b(s * 0.17, 0.085, 0, 0.32, 0.035, 0.45, 0xf8f0da)
    for i in range(3):
        px, pz = P(0.25 * (i - 1), -0.4 - 0.2 * i); _IN._orbe(m, px, y - 0.15 * i, pz, 0.035, 0xffe9a0, 0.98)


def _arvore(m, x, z):
    """a árvore viva no meio do salão: banco redondo, lanternas e livros voando em volta"""
    _tapete(m, x, z, 0.04, 4.4, 0x2f5a46, 0x7a2f3a)
    m.torno(x, 0.0, z, [(1.75, 0), (1.75, 0.42), (1.9, 0.46), (1.9, 0.56), (1.15, 0.58), (1.15, 0.5), (1.0, 0.5)], 0x7a4f2e, 0.0, 24)   # banco-canteiro
    m.torno(x, 0.45, z, [(1.05, 0), (0.0, 0.12)], 0x3f6a30, 0.0, 24)
    m.torno(x, 0.4, z, [(0.85, 0), (0.5, 0.5), (0.36, 1.6), (0.42, 2.8), (0.3, 3.9), (0.18, 5.2), (0.05, 6.4)], 0x6a4a30, 0.0, 15)
    # Raízes esculturais e veios de casca para dar volume ao tronco.
    for i in range(9):
        a = i * 2 * math.pi / 9; end = (x + 1.12 * math.cos(a), 0.16, z + 1.12 * math.sin(a))
        _viga(m, (x + 0.26 * math.cos(a), 0.38, z + 0.26 * math.sin(a)), end, 0.20, 0.15, 0x765236)
    for i in range(9):
        a = i * 2 * math.pi / 9 + 0.12
        _viga(m, (x + 0.35 * math.cos(a), 0.75, z + 0.35 * math.sin(a)),
              (x + 0.13 * math.cos(a + 0.18), 5.9, z + 0.13 * math.sin(a + 0.18)), 0.055, 0.045, (0x76563a, 0x59402d)[i % 2])
    for i in range(6):
        a = i * 2 * math.pi / 6; y = 3.0 + 0.45 * (i % 3); d = 2.35
        fim = (x + d * math.cos(a), y + 1.5, z + d * math.sin(a))
        _viga(m, (x, y, z), fim, 0.2, 0.18, 0x6a4a30)
        _folhas(m, fim[0], fim[1] + 0.3, fim[2], 1.25, i)
        box(m, fim[0] - 0.012, fim[0] + 0.012, fim[1] - 1.3, fim[1], fim[2] - 0.012, fim[2] + 0.012, 0x3a2e24)
        _IN._orbe(m, fim[0], fim[1] - 1.45, fim[2], 0.17, (0xffd890, 0x8ff0e0, 0xffb0d0)[i % 3], 0.95)
    # Copa com massas espelhadas em torno do tronco central.
    for i, (dx, dy, dz, r) in enumerate(((0, 6.8, 0, 1.7), (1.15, 5.9, 0, 1.15), (-1.15, 5.9, 0, 1.15),
                                         (0, 5.9, 1.15, 1.1), (0, 5.9, -1.15, 1.1), (0, 7.8, 0, 1.05),
                                         (1.65, 5.3, 0, 0.9), (-1.65, 5.3, 0, 0.9))):
        _folhas(m, x + dx, dy, z + dz, r, i + 7)
    D.luzes.append((round(x, 2), 3.6, round(z + 2.0, 2)))
    for i in range(6):
        a = 2 * math.pi * i / 6
        _livro_voando(m, x + 3.15 * math.cos(a), 2.9, z + 3.15 * math.sin(a), a + math.pi / 2, LIVROS[(i * 2) % len(LIVROS)])
    for i in range(24):                                                        # anel regular de vaga-lumes
        a = 2 * math.pi * i / 24
        _IN._orbe(m, x + 3.05 * math.cos(a), 2.0 + 1.4 * (i % 2), z + 3.05 * math.sin(a), 0.035, 0xfff2a0, 0.98)
    for i in range(3):
        a = 2 * math.pi * i / 3; _pilha(m, x + 1.5 * math.cos(a), 0.56, z + 1.5 * math.sin(a), 3, i * 4)
    _colr(x, z, 1.55, 0.0, 6.0)


def fogo_lareira():
    """Âncora mundial do fogo estático: x,y,z, largura, altura, profundidade, frente x,z."""
    th = math.pi / 2
    x = CX
    z = CZ + min(R(th + d) for d in (-0.12, -0.06, 0.0, 0.06, 0.12)) - 0.15
    # O centro das chamas fica já dentro da sala, não atrás da parede norte.
    return (round(x, 3), 0.32, round(z - 0.46, 3), 2.0, 1.65, 0.48, 0.0, -1.0)


def _lareira(m):
    th = math.pi / 2
    x, z = CX, CZ + min(R(th + d) for d in (-0.12, -0.06, 0.0, 0.06, 0.12)) - 0.15
    b, P = _local(m, x, z, math.pi, 0.0)  # boca voltada para o salão (-Z)
    pedra, clara = 0x8e857a, 0xc9bfae
    # Lareira de pedra com lareira/soleira projetada e profundidade real de caixa.
    b(0, 0.13, 0.78, 5.25, 0.26, 1.65, 0x6e665e)
    b(0, 0.31, 0.12, 3.5, 0.18, 0.92, 0x776a5b)
    for side in (-1, 1):
        for k in range(6):
            b(side * 1.78, 0.48 + 0.42 * k, 0.46, 0.9 - 0.08 * (k % 2), 0.4, 0.9, pedra if k % 2 else 0x9d9488)
        # retorno lateral interno da caixa, sem fechar a abertura
        b(side * 1.30, 1.47, 0.45, 0.16, 2.40, 0.82, 0x51453b)
        b(side * 1.40, 1.48, 0.48, 0.11, 2.48, 0.15, clara)
    b(0, 1.47, 0.12, 2.62, 2.38, 0.13, 0x17110e)  # fundo escuro recuado, no interior
    b(0, 2.70, 0.47, 2.62, 0.16, 0.82, 0x51453b)  # intradorso
    b(0, 2.95, 0.45, 4.8, 0.42, 1.2, clara)
    b(0, 3.23, 0.62, 5.05, 0.16, 1.42, 0x6a4529)
    # Alvenaria afunilada até o alto da parede, com fiadas alternadas.
    for k in range(5):
        b(0, 3.65 + 0.78 * k, 0.35, 3.6 - 0.34 * k, 0.72, 0.68, pedra if k % 2 else 0x968d82)
    # Grelha e toras ficam dentro da cavidade, atrás do plano da boca.
    for g in (-0.42, 0.42): b(0, 0.38, 0.36, 1.50, 0.13, 0.15, 0x4a2e1c, g)
    for lx in (-0.72, -0.36, 0.0, 0.36, 0.72):
        px, pz = P(lx, 0.40); m.caixa(px, 0.48, pz, 0.055, 0.55, 0.055, 0x51453b)
    # Línguas estáticas de malha; a animação posterior pode substituí-las usando fogo_lareira().
    tongues = ((-0.72, 0.44, 0.82), (-0.36, 0.44, 1.12), (0.0, 0.44, 1.42), (0.36, 0.44, 1.12), (0.72, 0.44, 0.82))
    for i, (lx, base, h) in enumerate(tongues):
        px, pz = P(lx, 0.46 + 0.025 * (i % 2))
        m.torno(px, base, pz, [(0.12, 0), (0.19, 0.18), (0.14, h * 0.62), (0.075, h * 0.84), (0.0, h)],
                (0xff6320, 0xff8120, 0xff9b24, 0xffb030, 0xff7620)[i], 0.98, 8)
    for i in range(8):
        px, pz = P(-0.78 + i * 0.22, 0.56)
        _IN._orbe(m, px, 0.36 + 0.04 * (i % 3), pz, 0.045, (0xff4d18, 0xff821c, 0xffc044)[i % 3], 0.98)
    fx, fy, fz, *_ = fogo_lareira()
    D.luzes.append((fx, 1.15, fz))
    # Moldura e retrato centrados acima do manto.
    b(0, 4.45, 0.82, 1.9, 1.5, 0.1, 0xc79a48); b(0, 4.45, 0.89, 1.66, 1.26, 0.06, 0x2c4a62)
    b(0, 4.20, 0.93, 0.50, 0.55, 0.03, 0x2e2a30); b(0, 4.61, 0.93, 0.34, 0.30, 0.03, 0x2e2a30)
    for side in (-1, 1):
        b(side * 0.12, 4.80, 0.93, 0.09, 0.14, 0.03, 0x2e2a30)
        b(side * 0.08, 4.63, 0.95, 0.05, 0.04, 0.02, 0xffd040, 0.0, 0.9)
    _col(x - 2.6, x + 2.6, z - 1.3, z + 0.2, 0.0, 3.3)


def _sofa(m, x, z, y0, ang, cor):
    """sofá de dois lugares; frente = +lz"""
    b, P = _local(m, x, z, ang, y0)
    esc = _mulc(cor, 0.75)
    b(0, 0.25, 0, 2.3, 0.3, 0.95, esc); b(0, 0.78, -0.42, 2.3, 0.8, 0.22, cor); b(0, 1.2, -0.42, 1.9, 0.12, 0.26, cor)
    for s in (-1, 1):
        b(s * 0.52, 0.47, 0.06, 1.0, 0.18, 0.8, _mulc(cor, 1.12)); b(s * 1.18, 0.55, 0, 0.24, 0.45, 1.0, esc)
        b(s * 0.72, 0.75, -0.2, 0.45, 0.4, 0.16, (0xd8b45a, 0x9a4b3a)[s > 0], s * 0.25)
        for t in (-1, 1): b(s * 1.1, 0.05, t * 0.4, 0.1, 0.1, 0.1, 0x3a2418)
    _colr(x, z, 0.9, y0, 1.1)


def _mesinha(m, x, z, y0):
    m.torno(x, y0, z, [(0.3, 0), (0.08, 0.06), (0.08, 0.42), (0.75, 0.44), (0.75, 0.52), (0.0, 0.52)], 0x6a4529, 0.0, 16)
    y = y0 + 0.52
    m.torno(x, y, z, [(0.07, 0), (0.17, 0.09), (0.15, 0.2), (0.05, 0.24), (0.04, 0.29), (0.0, 0.3)], 0xe8eef0, 0.0, 12)
    m.caixa(x + 0.19, y + 0.14, z, 0.16, 0.04, 0.04, 0xe8eef0, 0.0, -0.3)
    for s in (-1, 1): m.torno(x + s * 0.4, y, z + 0.12, [(0.1, 0), (0.05, 0.02), (0.08, 0.11), (0.0, 0.09)], (0xe89ab0, 0x8fc0e8)[s > 0], 0.0, 10)
    _vela(m, x, y, z - 0.45)
    _colr(x, z, 0.6, y0, 0.55)


def _globo(m, x, z, y0, r=1.0):
    m.torno(x, y0, z, [(0.75, 0), (0.65, 0.12), (0.14, 0.2), (0.11, 0.85), (0.3, 0.95), (0.0, 1.0)], 0x5a3a24, 0.0, 14)
    cy = y0 + 1.05 + r
    for j in range(10):
        for i in range(18):
            def V(ii, jj):
                a, b = 2 * math.pi * ii / 18, math.pi * jj / 10 - math.pi / 2
                return (x + r * math.cos(b) * math.cos(a), cy + r * math.sin(b), z + r * math.cos(b) * math.sin(a))
            terra = _h(i // 3, j // 2, 5) < 0.42 and 1 <= j <= 8
            m.quad(V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1), (0x8aa050 if (i + j) % 2 else 0xa89454) if terra else (0x2f6a90 if (i + j) % 2 else 0x357498))
    for k in range(20):                                                        # meridiano de latão
        a, b = 2 * math.pi * k / 20, 2 * math.pi * (k + 1) / 20; rr = r + 0.14
        _viga(m, (x + rr * math.cos(a), cy + rr * math.sin(a), z), (x + rr * math.cos(b), cy + rr * math.sin(b), z), 0.07, 0.07, 0xc79a48)
    _colr(x, z, r, y0, 2.8)


def _telescopio(m, x, z, y0, ang):
    b, P = _local(m, x, z, ang, y0)
    for i in range(3):
        a = i * 2.09
        _viga(m, (x + 0.5 * math.cos(a), y0, z + 0.5 * math.sin(a)), (x, y0 + 1.15, z), 0.07, 0.07, 0x6a4529)
    p0, p1 = P(0, -0.6), P(0, 0.8)
    _viga(m, (p0[0], y0 + 1.05, p0[1]), (p1[0], y0 + 1.7, p1[1]), 0.22, 0.22, 0xc79a48)
    for t in (0.0, 0.5, 0.95):
        px, pz = P(0, -0.6 + 1.4 * t); m.caixa(px, y0 + 1.16 + 0.65 * t, pz, 0.3, 0.3, 0.09, 0x8a6a2c, 0.0, ang)
    _colr(x, z, 0.5, y0, 1.7)


def _ficheiro(m, x, z, ang):
    """gaveteiro de fichas com coisas em cima; frente = +lz"""
    b, P = _local(m, x, z, ang)
    b(0, 0.72, 0, 2.2, 1.3, 0.7, 0x6b4426); b(0, 1.41, 0, 2.36, 0.08, 0.82, 0x9a6b43); b(0, 0.04, 0, 2.1, 0.08, 0.6, 0x2f1d12)
    for i in range(6):
        for j in range(4):
            b(-0.9 + 0.36 * i, 0.3 + 0.3 * j, 0.36, 0.32, 0.25, 0.03, 0x8a5a36); b(-0.9 + 0.36 * i, 0.3 + 0.3 * j, 0.39, 0.1, 0.05, 0.03, 0xd8b45a)
    px, pz = P(-0.7, 0); _pilha(m, px, 1.45, pz, 4, 3)
    px, pz = P(0.7, 0); _vela(m, px, 1.45, pz, 0.3)
    px, pz = P(0.1, 0); m.torno(px, 1.45, pz, [(0.12, 0), (0.2, 0.18), (0.08, 0.34), (0.11, 0.4), (0.0, 0.36)], 0x3a78a0, 0.0, 12); _folhas(m, px, 2.0, pz, 0.25, 4)
    _colr(x, z, 0.85, 0.0, 1.45)


def _balcao(m):
    """balcão reto, centrado em um módulo de parede e com detalhes espelhados"""
    th = math.radians(315.0)
    rr = R(th) - 3.7
    c = pol(th, rr, 0.0)
    ang = th + math.pi / 2
    b, P = _local(m, c[0], c[2], ang)
    b(0, 0.54, 0.0, 5.6, 0.98, 0.92, 0x6b4426)
    b(0, 1.08, 0.06, 5.9, 0.14, 1.08, 0x9a6b43)
    b(0, 0.58, 0.48, 3.8, 0.62, 0.08, 0x3b2616)
    b(0, 0.58, 0.54, 3.3, 0.06, 0.03, 0xc79a48)
    for side in (-1, 1):
        b(side * 1.65, 0.59, 0.58, 0.12, 0.50, 0.04, 0xd8b45a)
        px, pz = P(side * 1.25, 0.08)
        _pilha(m, px, 1.16, pz, 4, 6)
    b(0, 1.26, 0.12, 1.25, 0.07, 0.58, 0xc79a48)
    b(0, 1.26, 0.15, 0.98, 0.04, 0.42, 0x3b2616)
    b(0, 1.36, 0.18, 0.24, 0.15, 0.04, 0xd8b45a)
    sign = pol(th, R(th) - 1.45, 0.0)
    obox(m, sign[0], 3.55, sign[2], 2.4, 0.72, 0.14, 0x6a4529, ang)
    obox(m, sign[0], 3.55, sign[2], 2.08, 0.48, 0.18, 0xc79a48, ang)
    obox(m, sign[0], 3.55, sign[2], 1.9, 0.32, 0.2, 0x3b2616, ang)
    D.luzes.append((round(c[0], 2), 3.0, round(c[2], 2)))
    _colr(c[0], c[2], 2.9, 0.0, 1.25)


def _estante_ilha(m, x, z, ang, larg, seed):
    """estante baixa de dois lados (forma corredores)"""
    for s in (0.0, math.pi):
        _estante(m, x, z, ang + s, 0.03, 2.9, larg, seed + int(s * 7), dep=0.5)
    b, P = _local(m, x, z, ang, 0.03)
    for i, lx in enumerate((-larg * 0.3, larg * 0.28)):
        px, pz = P(lx, 0)
        if i: _pilha(m, px, 3.5, pz, 3, seed)
        else: _folhas(m, px, 3.75, pz, 0.4, seed); m.torno(px, 3.5, pz, [(0.12, 0), (0.2, 0.22), (0.0, 0.2)], 0xb5653c, 0.0, 10)
    for k in range(-3, 4):
        px, pz = P(k * larg / 7, 0); _colr(px, pz, 0.55, 0.0, 3.6)


def _estatua_gato(m, x, z, y0):
    m.torno(x, y0, z, [(0.55, 0), (0.45, 0.15), (0.36, 0.9), (0.5, 1.02), (0.0, 1.04)], 0xc9bfae, 0.0, 12)
    m.torno(x, y0 + 1.04, z, [(0.3, 0), (0.34, 0.25), (0.18, 0.65), (0.12, 0.75)], 0x2e2a30, 0.0, 12)
    m.torno(x, y0 + 1.76, z, [(0.1, 0), (0.24, 0.12), (0.22, 0.3), (0.0, 0.36)], 0x2e2a30, 0.0, 12)
    for s in (-1, 1):
        m.torno(x + s * 0.14, y0 + 2.06, z, [(0.09, 0), (0.0, 0.2)], 0x2e2a30, 0.0, 4)
        _IN._orbe(m, x + s * 0.08, y0 + 1.98, z + 0.22, 0.03, 0xffd040, 0.98)
    _colr(x, z, 0.5, y0, 2.2)


def _mesa_longa(m, x, z, ang):
    """mesa comprida de estudo com dois bancos, velas e livros"""
    b, P = _local(m, x, z, ang, 0.03)
    b(0, 0.8, 0, 4.6, 0.12, 1.3, 0x7a4f2e)
    for lx in (-2.0, 2.0): b(lx, 0.37, 0, 0.18, 0.74, 1.0, 0x5a3a24)
    b(0, 0.867, 0, 4.2, 0.012, 0.45, 0x2f5a46)
    for s in (-1, 1):
        b(0, 0.45, s * 1.05, 4.2, 0.1, 0.4, 0x6b4426)
        for lx in (-1.9, 1.9): b(lx, 0.2, s * 1.05, 0.12, 0.4, 0.34, 0x3b2616)
    for i, lx in enumerate((-1.8, -0.7, 0.5, 1.7)):
        px, pz = P(lx, 0.05); _vela(m, px, 0.9, pz, 0.2 + 0.08 * (i % 3))
        px, pz = P(lx + 0.45, -0.3 if i % 2 else 0.3)
        if i % 2: _pilha(m, px, 0.89, pz, 2 + i % 3, i * 5)
        else: b(lx + 0.3, 0.89, 0.34, 0.3, 0.04, 0.42, 0xf2ead8, 0.12); b(lx + 0.62, 0.89, 0.34, 0.3, 0.04, 0.42, 0xf2ead8, -0.12)
    for k in range(-2, 3): px, pz = P(k * 1.05, 0); _colr(px, pz, 0.65, 0.0, 0.9)


def _planetas(m):
    """móbile do sistema solar centrado e distribuído em órbitas regulares"""
    cx, cz, y = 44.0, 25.0, 13.3
    box(m, cx - 0.02, cx + 0.02, y, TETO, cz - 0.02, cz + 0.02, 0x2e2a2c)
    _IN._orbe(m, cx, y, cz, 0.75, 0xffc040, 0.97)
    d = 3.7
    for i, (r, c) in enumerate(((0.22, 0xb08a70), (0.30, 0xe0b060), (0.34, 0x4a90d0), (0.27, 0xd06040), (0.42, 0xd8b890), (0.24, 0x8fc0e8))):
        a = 2 * math.pi * i / 6 - math.pi / 2
        _viga(m, (cx, y + 0.1, cz), (cx + d * math.cos(a), y + 0.1, cz + d * math.sin(a)), 0.05, 0.05, 0xc79a48)
        _IN._orbe(m, cx + d * math.cos(a), y - 0.2, cz + d * math.sin(a), r, c, 0.5)
    for k in range(48):
        a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
        _viga(m, (cx + d * math.cos(a0), y - 0.2, cz + d * math.sin(a0)), (cx + d * math.cos(a1), y - 0.2, cz + d * math.sin(a1)), 0.025, 0.025, 0x8a6a2c)


def _extras(m):
    """mobiliário em pares espelhados, alinhados nos eixos x/z da sala"""
    _mesa_longa(m, 36.5, 25.0, 0.0)
    _mesa_longa(m, 51.5, 25.0, math.pi)
    _estante_ilha(m, 36.5, 11.5, 0.0, 3.2, 11)
    _estante_ilha(m, 51.5, 11.5, math.pi, 3.2, 11)
    _estatua_gato(m, 36.5, 32.0, 0.03); _estatua_gato(m, 51.5, 32.0, 0.03)
    for x, z in ((36.5, 20.0), (51.5, 20.0)):
        m.torno(x, 0.03, z, [(0.34, 0), (0.08, 0.12), (0.05, 2.0), (0.16, 2.08), (0.0, 2.1)], 0xc79a48, 0.0, 10)
        _IN._orbe(m, x, 2.45, z, 0.27, 0xffe2a8, 0.95); _colr(x, z, 0.25, 0.0, 2.6)
    for i in range(16):                                                        # velas em anel regular
        a = 2 * math.pi * i / 16
        x, z = 44.0 + 7.6 * math.cos(a), 25.0 + 7.6 * math.sin(a)
        _vela(m, x, 6.2, z, 0.3)
    _planetas(m)


def _mobilia(m, janelas=None):
    baixo = portas()[0]
    # Passadeira alinhada ao eixo do portal, com tapete de chegada centrado sobre ela.
    quad(m, fora(baixo, -0.5, 0.045, -1.35), fora(baixo, -16.0, 0.045, -1.35), fora(baixo, -16.0, 0.045, 1.35), fora(baixo, -0.5, 0.045, 1.35), 0x7a2f3a)
    chegada = fora(baixo, -9.0, 0.052)
    _tapete(m, chegada[0], chegada[2], 0.052, 1.75, 0x2f4a62, 0x8e3b32)

    def livre(x, z):
        th = math.atan2(z - CZ, x - CX)
        # Vãos somente para portas, escada e lareira; as demais paredes são estantes.
        return not (math.radians(-4) < th < math.radians(69) or abs(th - math.pi / 2) < 0.17)
    _estantes_parede(m, 0.03, 8.0, livre, janelas)
    _estantes_parede(m, F1, 6.9, lambda x, z: z < MEZ_Z - 0.6 and not (x > 57 and z > 11.5), janelas)

    # Foco central e marcos da sala seguem os mesmos eixos da fachada.
    _balcao(m)
    _arvore(m, 44.0, 25.0)
    _lareira(m)
    _extras(m)

    # Quatro lustres superiores em grade 2×2 e um par alinhado sob o mezanino.
    for x, z in ((38.0, 20.0), (50.0, 20.0), (38.0, 30.0), (50.0, 30.0)):
        box(m, x - 0.02, x + 0.02, TETO - 4.0, TETO, z - 0.02, z + 0.02, 0x2e2a2c); _lustre(m, x, TETO - 3.1, z, 1.0, 8)
    for x, z in ((38.0, 10.0), (50.0, 10.0)):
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
    e = fora(baixo, -0.6)                                # entra pela porta até o tapete
    p1 = [(e[0], e[2]), (a[0], a[2])] + [tuple(p) for p in curva]
    import caminho
    return p1, caminho.caminho_biblioteca(IN, sys.modules[__name__])


# ---------------------------------------------------------------- tudo junto
_FAIXA = [0, 0]


def construir(mundo, IN, vidro=None, janelas=None):
    preparar(IN)
    janelas = janelas if janelas is not None else especificacoes_janelas(IN)
    D.limpar()
    _FAIXA[0] = len(mundo.v)
    w0 = len(mundo.v)
    _paredes(mundo, janelas)
    w1 = len(mundo.v)
    _abrir_portas_lista(mundo, w0, w1)                  # a parede de dentro também tem os vãos das portas
    i0 = len(mundo.v); _pisos(mundo); _escada(mundo); _recolher(mundo, i0, len(mundo.v))
    _molduras(mundo); _molduras_janelas(mundo, janelas)
    i0 = len(mundo.v); _mobilia(mundo, janelas); _recolher(mundo, i0, len(mundo.v))
    import fachada_biblioteca as _FB
    _FB.construir(mundo, IN, sys.modules[__name__], vidro, janelas)  # fachada e vãos usam a mesma planta
    # Piso original de pedra uniforme até as duas entradas.
    _FAIXA[1] = len(mundo.v)
    return []


def _recolher(mundo, i0, i1):
    """pontas de vigas e enfeites do salão que atravessavam a parede e apareciam do lado de fora voltam para dentro dela"""
    for i in range(i0, i1):
        v = mundo.v[i]
        dx, dz = v[0] - CX, v[2] - CZ
        d = math.hypot(dx, dz)
        if d < 15.0 or not 0.5 < v[1] < TETO + 0.1: continue
        lim = R(math.atan2(dz, dx)) + ESP - 0.3
        if d > lim:
            mundo.v[i] = (CX + dx * lim / d, v[1], CZ + dz * lim / d) + tuple(v[3:])


def _abrir_portas_lista(mundo, i0, i1):
    A = np.array(mundo.v[i0:i1], dtype=float).reshape(-1, 3, 10)
    nova = _recortar(A, [_planos_porta(p) for p in portas()], portas())
    mundo.v[i0:i1] = nova


def _recortar(A, planos_portas, ports):
    """tira de cada triângulo de A o que cai dentro do vão de alguma porta; devolve a lista de vértices"""
    sai = []; manter = np.ones(len(A), bool)
    for planos, p in zip(planos_portas, ports):
        ex = [(p['x'] + p['ux'] * u - p['uz'] * v, p['z'] + p['uz'] * u + p['ux'] * v) for u in (-0.35, ESP + 1.2) for v in (-p['meia'], p['meia'])]
        x0, x1 = min(e[0] for e in ex), max(e[0] for e in ex); z0, z1 = min(e[1] for e in ex), max(e[1] for e in ex)
        y0, y1 = p['y0'], p['y0'] + p['alt']
        mn, mx = A[:, :, :3].min(1), A[:, :, :3].max(1)
        t = (mx[:, 0] >= x0) & (mn[:, 0] <= x1) & (mx[:, 2] >= z0) & (mn[:, 2] <= z1) & (mx[:, 1] >= y0) & (mn[:, 1] <= y1) & manter
        t &= mx[:, 1] > y0 + 0.25                     # v142: piso e tapete ficam (cortados, a grama aparecia por baixo)
        for i in np.where(t)[0]:
            cur = [tuple(float(v) for v in r) for r in A[i]]
            for n, d in planos:
                f, di = _cortar_poligono(cur, n, d)
                if len(f) >= 3: sai.append(f)
                cur = di
                if len(cur) < 3: break
            manter[i] = False
    nova = [tuple(v) for tr in A[manter] for v in tr]
    for poly in sai:
        for j in range(1, len(poly) - 1): nova += [poly[0], poly[j], poly[j + 1]]
    return nova



def filtrar_agua(agua):
    """a água do reservatório que ficava dentro do platô some: só a lâmina que sai pela boca fica (a casca de fora não muda)"""
    A = np.array(agua.v, dtype=float).reshape(-1, 3, 10)
    if len(A) == 0: return
    c = A[:, :, :3].mean(1)
    th = np.arctan2(c[:, 2] - CZ, c[:, 0] - CX)
    Rr = np.array([R(t) for t in th])
    dentro = (np.hypot(c[:, 0] - CX, c[:, 2] - CZ) < Rr + 0.15) & (c[:, 1] > 5.0)
    agua.v[:] = [tuple(v) for tr in A[~dentro] for v in tr]
    print('biblioteca: água de dentro removida', int(dentro.sum()))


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
        t &= mx[:, 1] > y0 + 0.25                     # v142: não recorta o tapete/soleira rente ao chão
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
    B = np.array(nova, dtype=float).reshape(-1, 3, 10)                  # sem moitas em cima do caminho até a porta
    cb = B[:, :, :3].mean(1); rgb = B[:, :, 6:9].mean(1)
    verde = (rgb[:, 1] > rgb[:, 0] * 1.08) & (rgb[:, 1] > rgb[:, 2] * 1.08)
    no_caminho = np.zeros(len(B), bool)
    for pts, py in zip(caminhos(_IN), (0.0, BASE_Y)):
        for x, z in _IN.reamostrar(pts, 0.5, False):
            no_caminho |= (np.hypot(cb[:, 0] - x, cb[:, 2] - z) < 1.7) & (cb[:, 1] > py + 0.07) & (cb[:, 1] < py + 1.3)
    # v148: sem musgo/cipó pendurado na frente dos portais (folhas verdes numa caixa em volta de cada portal)
    perto_portal = np.zeros(len(B), bool)
    for p in portas():
        dxx = cb[:, 0] - p['x']; dzz = cb[:, 2] - p['z']
        uu = dxx * p['ux'] + dzz * p['uz']; vv = -dxx * p['uz'] + dzz * p['ux']
        perto_portal |= (uu > -1.5) & (uu < ESP + 4.0) & (np.abs(vv) < p['meia'] + 5.5) & (cb[:, 1] > p['y0'] + 0.25) & (cb[:, 1] < p['y0'] + p['alt'] + 7.0)
    tira = verde & (no_caminho | perto_portal)
    nova = [tuple(v) for t in B[~tira] for v in t]
    print('biblioteca: folhas tiradas do caminho/portais', int(tira.sum()))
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
    s += _arr('BIB_ESC', 'biblioteca: escada curva: angulo do pe, angulo do topo, raio do meio', [_esc_th0(), _th_topo(), _esc_rm()], 3)
    import ilha_nova as IN, praca as PR
    (l1, p1), (l2, p2) = IN.escadas_jogo(), PR.escadas_jogo()
    s += _arr('ILHA_ESC', 'escadas da ilha (lances primeiro): tipo, a, b, c, d, pé, degraus, altura do degrau, meia largura',
              [v for e in l1 + l2 + p1 + p2 for v in e], 9)
    s += _arr('BIB_PLAT', 'biblioteca: degraus da escada x0, x1, z0, z1, y', [a for p in D.plat for a in p], 5)
    s += _arr('BIB', 'biblioteca: caixas de colisão x0, x1, z0, z1, y0, y1', [a for p in D.bib for a in p], 6)
    s += _arr('BIB_FOGO', 'lareira estática: x, y-base, z, largura, altura, profundidade, frente-x, frente-z', fogo_lareira(), 8)
    return s
