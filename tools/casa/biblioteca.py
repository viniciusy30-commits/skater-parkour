# -*- coding: utf-8 -*-
"""Biblioteca escavada na face OESTE do platô da cachoeira (nível 2 de ilha_nova.py).  (v134)

Planta (x leste, z norte, y para cima; tudo alinhado aos eixos, eixo de simetria z = ZC):

   ronda (y 0) -> boca do pátio (x ~ 23,5) -> pátio escavado no platô -> fachada x = XB
                                                  |                       portas: baixa (y 0) e alta (y 4,8)
   duas escadas retas (11 degraus de 0,4 m) -> sacada (y 4,8)   -> túnel de 0,8 m -> salão de dois andares

* Pátio: recorte retangular (ZC +- PM) subtraído do campo do platô (campos() em ilha_nova.py). O contorno do
  recorte vem do mesmo campo que gera muralhas, cercas, piso e colisão, então tudo fica coerente sem remendo.
* Fachada: a parede do fundo do pátio é desenhada aqui (aberturas reais, ombreiras, verga, lanternas); em
  ilha_nova.paredes() os trechos retos dela são omitidos para não haver painel fechado atrás das portas.
* Salão: 13,2 x 13,0 m, dois andares de 4,4 m livres, laje de 0,4 m, escada interna reta junto à parede norte,
  prateleiras, mesas, luminárias. Piso do térreo y 0, do andar de cima y 4,8, forro em y 9,2.
* Colisão: PLAT (pisos sobrepostos, lidos por Casa.kt com "o piso mais alto ao alcance dos pés" dentro da
  zona ZONA), BIB (caixas 3D x0,x1,z0,z1,y0,y1), CAM (sólidos de câmera) e LUZES.

Nada aqui usa o gerador aleatório global: é tudo determinístico e não desloca as outras camadas.
"""
import math
import numpy as np

# ---------------------------------------------------------------- medidas (metros)
ZC = 20.0                 # eixo do pátio e do salão
PM = 4.5                  # meia-largura do pátio (z de 15,5 a 24,5)
RC = 0.6                  # raio dos cantos do recorte
XB = 35.0                 # fachada (parede do fundo do pátio, face voltada para oeste)
ESP = 0.8                 # espessura da rocha entre o pátio e o salão (túnel das portas)
RAIZ_X0 = 21.0            # o recorte começa aqui (a face do platô fica em x ~ 23,5): atravessa a face inteira
F1 = 4.8                  # piso do andar de cima
LAJE = 0.4                # espessura da laje (face inferior em 4,4)
TETO = 9.2                # forro do andar de cima
PORTA_L = 2.6             # largura das portas
PORTA_H = 3.6             # altura das portas acima do piso de cada andar

# salão (face interna das paredes)
SX0, SX1 = XB + ESP, 49.0
SZ0, SZ1 = ZC - 6.5, ZC + 6.5

# escadas do pátio: 11 degraus de 0,4 m + a sacada (12º nível = 4,8)
SUBIDA, NDEG, PISADA = 0.4, 11, 0.55
SAC_PROF = 2.4
SAC_X0 = XB - SAC_PROF                    # 32,6
ESC_X0 = SAC_X0 - NDEG * PISADA           # 26,55: pé da escada
ESC_LARG = 2.0
MUR = 0.52                                # espessura das muretas de _degraus()
ESC_ZS = ZC - (PM - MUR - ESC_LARG / 2)   # 17,02: eixo da escada sul
ESC_ZN = ZC + (PM - MUR - ESC_LARG / 2)   # 22,98: eixo da escada norte
CORR_MEIA = ESC_ZN - ESC_LARG / 2 - MUR - ZC     # meia-largura do corredor entre as muretas (1,46)

# escada interna: junto à parede norte, sobe para leste; o andar de cima continua depois do último degrau
INT_LARG = 2.2
INT_Z0, INT_Z1 = SZ1 - INT_LARG, SZ1      # 24,3 a 26,5
INT_X0 = SX0 + 1.5                        # 37,3: pé da escada
INT_X1 = INT_X0 + NDEG * PISADA           # 43,35: topo (12º nível = andar de cima)

# zona em que há pisos sobrepostos (Casa.kt escolhe o piso mais alto ao alcance dos pés)
ZONA = (SAC_X0 - 0.3, SX1 + 0.6, SZ0 - 0.6, SZ1 + 0.6)

# caminho: do boca do pátio até a trilha que já existia
BOCA = (23.2, ZC)

PEDRA = 0.11; CORTICA = 0.094; GRAMA = 0.047


def sdf_patio(X, Z):
    """distância com sinal ao pátio (negativa dentro); retângulo de cantos levemente arredondados"""
    cx = (RAIZ_X0 + XB) / 2.0; hx = (XB - RAIZ_X0) / 2.0 - RC
    hz = PM - RC + 0.012          # fora da linha da grade de 1,5 m (evita contornos degenerados)
    qx = np.abs(X - cx) - hx; qz = np.abs(Z - ZC) - hz
    ext = np.hypot(np.maximum(qx, 0.0), np.maximum(qz, 0.0))
    inn = np.minimum(np.maximum(qx, qz), 0.0)
    return ext + inn - RC


def na_fachada(m):
    """o ponto m (x, z) do contorno está num trecho reto da fachada (que o módulo desenha)?"""
    return abs(m[0] - XB) < 0.02 and abs(m[1] - ZC) < PM - RC + 0.02


# ---------------------------------------------------------------- utilidades de desenho
def _mulc(c, f):
    return (min(255, int((c >> 16 & 255) * f)) << 16) | (min(255, int((c >> 8 & 255) * f)) << 8) | min(255, int((c & 255) * f))


def _h(i, j=0, k=0):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def box(m, x0, x1, y0, y1, z0, z1, c, e=0.0):
    m.caixa((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, c, e)


def qx(m, x, z0, z1, y0, y1, c, e=PEDRA):
    """painel no plano x = const"""
    m.quad((x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0), c, e)


def qz(m, z, x0, x1, y0, y1, c, e=PEDRA):
    """painel no plano z = const"""
    m.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), c, e)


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


def _cam(x0, x1, y0, y1, z0, z1):
    D.cam.append((round(x0, 3), round(x1, 3), round(y0, 3), round(y1, 3), round(z0, 3), round(z1, 3)))


def _plat(x0, x1, z0, z1, y):
    D.plat.append((round(x0, 3), round(x1, 3), round(z0, 3), round(z1, 3), round(y, 3)))


# ---------------------------------------------------------------- escadas do pátio
def degraus_patio():
    """duas escadas retas, sentido da subida = +x; (cx, cz, dx, dz, comprimento, largura, altura do topo)"""
    out = []
    for zc in (ESC_ZS, ESC_ZN):
        for i in range(NDEG):
            out.append([(ESC_X0 + (i + 0.5) * PISADA, zc, 1.0, 0.0, PISADA + 0.05, ESC_LARG, SUBIDA * (i + 1))][0])
    return out


def _lista_escada(zc):
    return [(ESC_X0 + (i + 0.5) * PISADA, zc, 1.0, 0.0, PISADA + 0.05, ESC_LARG, SUBIDA * (i + 1)) for i in range(NDEG)]


# ---------------------------------------------------------------- fachada
def _fachada(m, IN):
    za, zb = ZC - PM + RC, ZC + PM - RC
    H = 18.0
    meia = PORTA_L / 2
    junta = 0xb8b1a5
    # painel de fundo (argamassa) em volta das duas aberturas
    for z0, z1, y0, y1 in ((za, ZC - meia, 0.0, H), (ZC + meia, zb, 0.0, H),
                           (ZC - meia, ZC + meia, PORTA_H, F1), (ZC - meia, ZC + meia, F1 + PORTA_H, H)):
        qx(m, XB, z0, z1, y0, y1, junta, CORTICA)
    # cantaria em fiadas, sem cobrir as ombreiras
    livres = []
    for y0 in (0.0, F1):
        livres.append((ZC - meia - 0.42, ZC + meia + 0.42, y0 - 0.1, y0 + PORTA_H + 0.62))
    paleta = (0xbeb5a6, 0xc9c0b1, 0xada69a, 0xd2c8b7, 0xb5ada1, 0xc2b9aa)
    y = 0.08; row = 0
    while y + 0.42 < H - 0.06:
        hh = 0.78 + 0.2 * _h(0, row, 301)
        y1 = min(H - 0.06, y + hh)
        s = za - (0.85 if row % 2 else 0.0); bi = 0
        while s < zb:
            w = 1.45 + 1.1 * _h(0, row, bi + 302)
            a, b = max(s, za), min(s + w, zb)
            ya, yb = y + 0.035, y1 - 0.035
            cruza = any(b > l[0] and a < l[1] and yb > l[2] and ya < l[3] for l in livres)
            if b - a > 0.34 and yb - ya > 0.28 and not cruza:
                ins = 0.035; d0, d1 = 0.018, 0.105
                col = paleta[int(_h(0, row, bi + 303) * len(paleta)) % len(paleta)]
                mc = _mulc(col, 0.88 + 0.18 * _h(0, row, bi + 304))
                fa, fb = (XB - d1, ya + ins, a + ins), (XB - d1, ya + ins, b - ins)
                fc, fd = (XB - d1, yb - ins, b - ins), (XB - d1, yb - ins, a + ins)
                ba, bb = (XB - d0, ya, a), (XB - d0, ya, b)
                bc, bd = (XB - d0, yb, b), (XB - d0, yb, a)
                m.quad(fa, fd, fc, fb, mc, CORTICA)
                m.quad(ba, fa, fb, bb, _mulc(col, 0.72), CORTICA)
                m.quad(bb, bc, fc, fb, _mulc(col, 0.82), CORTICA)
                m.quad(bc, bd, fd, fc, _mulc(col, 1.08), CORTICA)
                m.quad(bd, ba, fa, fd, _mulc(col, 0.78), CORTICA)
            s += w; bi += 1
        y = y1; row += 1
    clara, escura = 0xe4ded2, 0xcdc6b8
    for y0 in (0.0, F1):
        yt = y0 + PORTA_H
        # ombreiras, verga, cornija
        for lado in (-1, 1):
            zi = ZC + lado * meia
            za_, zb_ = sorted((zi, zi + lado * 0.42))
            box(m, XB - 0.32, XB, y0, yt + 0.42, za_, zb_, clara, PEDRA)
            box(m, XB - 0.4, XB - 0.3, y0, y0 + 0.28, za_ - (0.06 if lado < 0 else 0), zb_ + (0.06 if lado > 0 else 0), escura, PEDRA)
        box(m, XB - 0.38, XB, yt, yt + 0.42, ZC - meia - 0.5, ZC + meia + 0.5, clara, PEDRA)
        box(m, XB - 0.56, XB - 0.3, yt + 0.42, yt + 0.6, ZC - meia - 0.62, ZC + meia + 0.62, escura, PEDRA)
        # pedra-chave
        m.quad((XB - 0.42, yt - 0.02, ZC - 0.22), (XB - 0.42, yt - 0.02, ZC + 0.22), (XB - 0.42, yt + 0.5, ZC + 0.3), (XB - 0.42, yt + 0.5, ZC - 0.3), escura, PEDRA)
        # soleira
        box(m, XB - 0.34, XB + ESP, y0 - 0.02, y0 + 0.05, ZC - meia - 0.1, ZC + meia + 0.1, 0xd2c8b6, GRAMA)
    # túnel das portas: piso, forro e laterais
    for y0 in (0.0, F1):
        yt = y0 + PORTA_H
        qy(m, y0 + 0.012, XB, XB + ESP, ZC - meia, ZC + meia, 0xd6ccb8, GRAMA)
        qy(m, yt, XB, XB + ESP, ZC - meia, ZC + meia, 0xc9bfae, PEDRA)
        qz(m, ZC - meia, XB, XB + ESP, y0, yt, 0xcfc5b3, PEDRA)
        qz(m, ZC + meia, XB, XB + ESP, y0, yt, 0xcfc5b3, PEDRA)
    # brasão: um livro aberto em relevo sobre a porta alta
    yb = F1 + PORTA_H + 1.25
    for lado in (-1, 1):
        m.quad((XB - 0.45, yb, ZC), (XB - 0.45, yb + 0.12, ZC + lado * 0.05), (XB - 0.45, yb + 0.95, ZC + lado * 0.55), (XB - 0.45, yb + 0.62, ZC + lado * 0.58), 0xe9d9a0, 0.3)
        m.quad((XB - 0.45, yb, ZC), (XB - 0.45, yb + 0.12, ZC + lado * 0.05), (XB - 0.45, yb - 0.4, ZC + lado * 0.6), (XB - 0.45, yb - 0.34, ZC + lado * 0.52), 0xcdb878, 0.3)
    # lampiões de parede ao lado da porta alta
    for lado in (-1, 1):
        z = ZC + lado * (meia + 1.15)
        box(m, XB - 0.34, XB - 0.04, F1 + 2.35, F1 + 2.45, z - 0.06, z + 0.06, 0x4a3a2e, 0.0)
        IN._orbe(m, XB - 0.5, F1 + 2.65, z, 0.17, 0xffd890, 0.95)
        IN._orbe(m, XB - 0.5, 2.65, z, 0.17, 0xffd890, 0.95)
        box(m, XB - 0.34, XB - 0.04, 2.35, 2.45, z - 0.06, z + 0.06, 0x4a3a2e, 0.0)


# ---------------------------------------------------------------- sacada
def _sacada(m, IN):
    clara, escura = 0xe4ded2, 0xcdc6b8
    zi0, zi1 = ZC - CORR_MEIA, ZC + CORR_MEIA        # vão central (pórtico)
    zs0, zs1 = ZC - PM, ZC + PM
    # blocos maciços dos dois lados (continuação das escadas) e laje sobre o pórtico
    for z0, z1 in ((zs0 + 0.02, zi0), (zi1, zs1 - 0.02)):
        box(m, SAC_X0, XB, 0.0, F1 - 0.03, z0, z1, 0xc5bcad, CORTICA)
        qx(m, SAC_X0 - 0.01, z0, z1, 0.0, F1, 0xc7beaf, CORTICA)
        _col(SAC_X0, XB, z0, z1, 0.0, F1 - 0.45)        # o último degrau (4,4) entra na sacada sem esbarrar
    box(m, SAC_X0, XB, F1 - LAJE, F1 - 0.03, zi0 - 0.01, zi1 + 0.01, 0xcfc6b6, PEDRA)
    qy(m, F1 - LAJE - 0.0, SAC_X0, XB, zi0, zi1, 0xcfc6b6, PEDRA)       # forro do pórtico
    # piso da sacada (laje clara) e friso na beirada
    for z0, z1 in ((zs0 + 0.02, zi0), (zi0, zi1), (zi1, zs1 - 0.02)):
        qy(m, F1 + 0.004, SAC_X0, XB, z0, z1, 0xe2d8c6, GRAMA)
    box(m, SAC_X0 - 0.12, SAC_X0 + 0.02, F1 - 0.2, F1 + 0.04, zi0 - 0.05, zi1 + 0.05, clara, PEDRA)   # beiral do pórtico
    box(m, SAC_X0 - 0.1, SAC_X0 + 0.02, F1 - 0.62, F1 - 0.2, zi0, zi1, escura, PEDRA)
    # balaustrada na frente do pórtico: duas pilastras e balaústres
    for z in (zi0 + 0.2, zi1 - 0.2):
        IN._pilar(m, SAC_X0 + 0.18, F1, z, 1.0)
    n = 9
    zz = np.linspace(zi0 + 0.62, zi1 - 0.62, n)
    for z in zz:
        m.torno(SAC_X0 + 0.18, F1 + 0.12, z, [(0.07, 0), (0.1, 0.08), (0.06, 0.2), (0.06, 0.55), (0.09, 0.68), (0.07, 0.74), (0, 0.74)], clara, PEDRA, 8)
    box(m, SAC_X0 + 0.04, SAC_X0 + 0.32, F1 + 0.8, F1 + 0.94, zi0 + 0.1, zi1 - 0.1, clara, PEDRA)
    box(m, SAC_X0 + 0.06, SAC_X0 + 0.3, F1 + 0.04, F1 + 0.14, zi0 + 0.3, zi1 - 0.3, escura, PEDRA)
    _col(SAC_X0, SAC_X0 + 0.4, zi0, zi1, F1, F1 + 1.15)
    # lampiões do pórtico (forro) e arandelas
    for z in (ZC - 0.85, ZC + 0.85):
        m.torno(SAC_X0 + 1.1, F1 - LAJE, z, [(0.01, 0), (0.01, -0.35), (0.12, -0.35), (0.14, -0.5), (0.0, -0.58)], 0x4a3a2e, 0.0, 8)
        IN._orbe(m, SAC_X0 + 1.1, F1 - LAJE - 0.52, z, 0.14, 0xffd890, 0.95)
    # colisão: o vão do pórtico fica livre embaixo; em cima é piso
    for z0, z1 in ((zs0 + 0.1, zi0), (zi0, zi1), (zi1, zs1 - 0.1)):
        _plat(SAC_X0, XB + 0.1, z0, z1, F1)
    # câmera
    for z0, z1 in ((zs0, zi0), (zi1, zs1)):
        _cam(SAC_X0, XB, 0.0, F1, z0, z1)
    _cam(SAC_X0, XB, F1 - LAJE, F1, zi0, zi1)
    _cam(SAC_X0, SAC_X0 + 0.4, F1, F1 + 1.15, zi0, zi1)


# ---------------------------------------------------------------- escadas do pátio e o que as rodeia
def _escadas_patio(m, IN):
    for zc in (ESC_ZS, ESC_ZN):
        IN._degraus(m, _lista_escada(zc))
    # colisão das muretas (a escada em si é andável: ver plataformas)
    x0, x1 = ESC_X0 - 0.35, SAC_X0 + 0.3
    for zc in (ESC_ZS, ESC_ZN):
        for lado in (-1, 1):
            a = zc + lado * ESC_LARG / 2; b = a + lado * MUR
            _col(x0, x1, min(a, b), max(a, b), 0.0, 5.3)
    # câmera: degraus em blocos de três
    for zc in (ESC_ZS, ESC_ZN):
        for g in range(0, NDEG, 3):
            fim = min(NDEG, g + 3)
            _cam(ESC_X0 + g * PISADA, ESC_X0 + fim * PISADA, 0.0, SUBIDA * fim, zc - ESC_LARG / 2 - MUR, zc + ESC_LARG / 2 + MUR)
    # lampiões de pedra na boca do pátio, um de cada lado do caminho
    for z in (ZC - 2.2, ZC + 2.2):
        IN._lanterna(m, 24.7, 0.0, z, 0xffd890)
        _col(24.7 - 0.45, 24.7 + 0.45, z - 0.45, z + 0.45, 0.0, 2.2)


# ---------------------------------------------------------------- salão: casca
def _casca(m, IN):
    cr, escuro = 0xe8dfcc, 0xb9ad99
    meia = PORTA_L / 2
    # piso do térreo: ladrilhos de pedra em xadrez
    n = 0
    xs = np.arange(SX0, SX1 - 1e-6, 1.1); zs = np.arange(SZ0, SZ1 - 1e-6, 1.1)
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            x1 = min(SX1, x + 1.1); z1 = min(SZ1, z + 1.1)
            c = 0xe0d6c3 if (i + j) % 2 else 0xd0c4ad
            qy(m, 0.004, x, x1, z, z1, c, GRAMA)
    # piso do andar de cima: tábuas de madeira (sem o vão da escada)
    def tabuas(x0, x1, z0, z1):
        z = z0; k = 0
        while z < z1 - 1e-6:
            zb = min(z1, z + 0.42)
            c = (0x9a6b43, 0x8d6039, 0xa4744a, 0x946640)[int(_h(int(x0 * 7), k, int(z0 * 5)) * 4) % 4]
            qy(m, F1 + 0.004, x0, x1, z + 0.012, zb - 0.012, c, 0.0)
            z = zb; k += 1
    lajes = ((SX0, SX1, SZ0, INT_Z0), (SX0, INT_X0, INT_Z0, SZ1), (INT_X1, SX1, INT_Z0, SZ1))
    for x0, x1, z0, z1 in lajes:
        tabuas(x0, x1, z0, z1)
        qy(m, F1 - LAJE, x0, x1, z0, z1, 0xd8cfbd, PEDRA)                     # forro do térreo
        # borda da laje no vão da escada
    qz(m, INT_Z0, INT_X0, INT_X1, F1 - LAJE, F1, 0xcdc4b2, PEDRA)
    qx(m, INT_X0, INT_Z0, SZ1, F1 - LAJE, F1, 0xcdc4b2, PEDRA)
    qx(m, INT_X1, INT_Z0, SZ1, F1 - LAJE, F1, 0xcdc4b2, PEDRA)
    # paredes (face de dentro): meia-parede de pedra escura e reboco claro
    def parede_x(x, z0, z1, y0, y1, c, ce):
        qx(m, x, z0, z1, y0, y1, c, PEDRA)
    for (a, b) in ((0.0, F1 - LAJE), (F1, TETO)):
        alt = b - a
        base = a + 1.1
        # sul e norte
        for z in (SZ0, SZ1):
            qz(m, z, SX0, SX1, a, base, escuro, PEDRA); qz(m, z, SX0, SX1, base, b, cr, PEDRA)
            qz(m, z + (0.04 if z == SZ0 else -0.04), SX0, SX1, base - 0.05, base + 0.07, 0xa89b86, PEDRA)
        # leste
        qx(m, SX1, SZ0, SZ1, a, base, escuro, PEDRA); qx(m, SX1, SZ0, SZ1, base, b, cr, PEDRA)
    # oeste (com as duas aberturas do túnel)
    for (a, b, base) in ((0.0, F1 - LAJE, 1.1), (F1, TETO, F1 + 1.1)):
        for z0, z1 in ((SZ0, ZC - meia), (ZC + meia, SZ1)):
            qx(m, SX0, z0, z1, a, min(b, base), escuro, PEDRA)
            qx(m, SX0, z0, z1, min(b, base), b, cr, PEDRA)
    qx(m, SX0, ZC - meia, ZC + meia, PORTA_H, F1 - LAJE, cr, PEDRA)          # entre as portas: sob a laje
    qx(m, SX0, ZC - meia, ZC + meia, F1 + PORTA_H, TETO, cr, PEDRA)
    # laje: espelho do andar de cima na parede oeste e na leste (faixa de pedra)
    for (x, s) in ((SX0, 1), (SX1, -1)):
        pass
    # moldura das portas por dentro
    for y0 in (0.0, F1):
        for lado in (-1, 1):
            zi = ZC + lado * meia
            za_, zb_ = sorted((zi, zi + lado * 0.28))
            box(m, SX0, SX0 + 0.1, y0, y0 + PORTA_H + 0.18, za_, zb_, 0xdcd2bf, PEDRA)
        box(m, SX0, SX0 + 0.1, y0 + PORTA_H, y0 + PORTA_H + 0.18, ZC - meia - 0.28, ZC + meia + 0.28, 0xdcd2bf, PEDRA)
    # forro do andar de cima: vigas de madeira
    qy(m, TETO, SX0, SX1, SZ0, SZ1, 0xded4c0, PEDRA)
    for x in (38.2, 41.9, 45.6, 48.6):
        box(m, x - 0.17, x + 0.17, TETO - 0.42, TETO, SZ0, SZ1, 0x6a4a30, 0.0)
    for z in (ZC - 4.2, ZC, ZC + 4.2):
        box(m, SX0, SX1, TETO - 0.3, TETO - 0.06, z - 0.13, z + 0.13, 0x75533a, 0.0)
    # vigas aparentes sob a laje
    for x in (38.2, 41.9, 45.6, 48.6):
        zi = INT_Z0 if x < INT_X1 and x > INT_X0 else SZ1
        box(m, x - 0.17, x + 0.17, F1 - LAJE - 0.34, F1 - LAJE, SZ0, min(zi, INT_Z0) if INT_X0 < x < INT_X1 else SZ1, 0x6a4a30, 0.0)
    # rodapé de madeira
    for (a, y0) in ((0.0, 0.0), (F1, F1)):
        qz(m, SZ0 + 0.0, SX0, SX1, y0, y0 + 0.001, escuro, PEDRA)
    # ---- colisão e câmera da casca
    # paredes sólidas (valem também no ar: não se atravessa pulando)
    for z0, z1 in ((SZ0 - 1.0, ZC - meia), (ZC + meia, SZ1 + 1.0)):
        _col(XB, SX0, z0, z1, 0.0, 17.0)                       # fachada + oeste do salão
    _col(SX0, SX1 + 1.0, SZ0 - 1.0, SZ0, 0.0, TETO)
    _col(SX0, SX1 + 1.0, SZ1, SZ1 + 1.0, 0.0, TETO)
    _col(SX1, SX1 + 1.0, SZ0, SZ1, 0.0, TETO)
    # (as paredes são o limite dos pisos; as sólidos abaixo são só para a câmera)
    _cam(SX0 - 0.8, SX1 + 2.0, -0.6, 0.0, SZ0 - 2.0, SZ1 + 2.0)                       # chão
    _cam(SX0, SX1, TETO, TETO + 0.6, SZ0, SZ1)                                       # forro
    _cam(SX0 - 0.8, SX1 + 2.0, -0.6, TETO + 0.6, SZ0 - 2.0, SZ0)                      # parede sul
    _cam(SX0 - 0.8, SX1 + 2.0, -0.6, TETO + 0.6, SZ1, SZ1 + 2.0)                      # parede norte
    _cam(SX1, SX1 + 2.0, -0.6, TETO + 0.6, SZ0, SZ1)                                 # parede leste
    for z0, z1 in ((SZ0, ZC - meia), (ZC + meia, SZ1)):
        _cam(XB, SX0, -0.6, TETO + 0.6, z0, z1)                                       # parede oeste (rocha das portas)
    _cam(XB, SX0, PORTA_H, F1, ZC - meia, ZC + meia)
    _cam(XB, SX0, F1 + PORTA_H, TETO + 0.6, ZC - meia, ZC + meia)
    for x0, x1, z0, z1 in lajes:
        _cam(x0, x1, F1 - LAJE, F1, z0, z1)
    # pátio: as paredes de rocha dos lados e a fachada
    _cam(23.0, XB + 0.2, -0.6, 18.8, ZC - PM - 2.0, ZC - PM)
    _cam(23.0, XB + 0.2, -0.6, 18.8, ZC + PM, ZC + PM + 2.0)
    for z0, z1 in ((ZC - PM, ZC - meia), (ZC + meia, ZC + PM)):
        _cam(XB - 0.3, XB + 0.2, -0.6, 18.8, z0, z1)
    _cam(XB - 0.3, XB + 0.2, PORTA_H, F1 - LAJE, ZC - meia, ZC + meia)
    _cam(XB - 0.3, XB + 0.2, F1 + PORTA_H, 18.8, ZC - meia, ZC + meia)


# ---------------------------------------------------------------- escada interna
def _escada_interna(m, IN):
    pedra, topo = 0xcfc6b4, 0xe2d8c6
    for i in range(NDEG):
        x0 = INT_X0 + i * PISADA; h = SUBIDA * (i + 1)
        box(m, x0, x0 + PISADA, 0.0, h - 0.07, INT_Z0, INT_Z1, pedra, PEDRA)
        box(m, x0 - 0.03, x0 + PISADA, h - 0.07, h, INT_Z0, INT_Z1, topo, GRAMA)
        _plat(x0 - 0.12, x0 + PISADA + 0.12, INT_Z0 + 0.1, INT_Z1 - 0.1, h)
        # mureta que acompanha a subida (lado do vão)
        box(m, x0, x0 + PISADA, 0.0, h + 0.85, INT_Z0 - 0.3, INT_Z0, 0xbfb5a2, PEDRA)
        box(m, x0 - 0.01, x0 + PISADA + 0.01, h + 0.85, h + 0.97, INT_Z0 - 0.36, INT_Z0 + 0.06, 0x6a4a30, 0.0)
    # face leste, sob o último degrau
    box(m, INT_X1, INT_X1 + 0.25, 0.0, F1 - LAJE, INT_Z0 - 0.3, INT_Z1, 0xbfb5a2, PEDRA)
    # guarda-corpo do vão no andar de cima: lado sul e lado oeste
    def corrimao_x(x0, x1, z, y0):
        n = max(2, int((x1 - x0) / 0.32))
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            box(m, x - 0.03, x + 0.03, y0, y0 + 0.92, z - 0.03, z + 0.03, 0x5a3e28, 0.0)
        box(m, x0, x1, y0 + 0.92, y0 + 1.02, z - 0.06, z + 0.06, 0x6a4a30, 0.0)
        box(m, x0, x1, y0 + 0.4, y0 + 0.46, z - 0.025, z + 0.025, 0x5a3e28, 0.0)
    def corrimao_z(z0, z1, x, y0):
        n = max(2, int((z1 - z0) / 0.32))
        for k in range(n + 1):
            z = z0 + (z1 - z0) * k / n
            box(m, x - 0.03, x + 0.03, y0, y0 + 0.92, z - 0.03, z + 0.03, 0x5a3e28, 0.0)
        box(m, x - 0.06, x + 0.06, y0 + 0.92, y0 + 1.02, z0, z1, 0x6a4a30, 0.0)
    corrimao_x(INT_X0, INT_X1, INT_Z0 - 0.15, F1 + 0.0) if False else None
    corrimao_z(INT_Z0, INT_Z1, INT_X0, F1)
    # colisão
    _col(INT_X0 - 0.05, INT_X1 + 0.3, INT_Z0 - 0.3, INT_Z0, 0.0, F1 + 1.15)           # mureta + guarda-corpo (lado sul)
    _col(INT_X1, INT_X1 + 0.3, INT_Z0 - 0.3, INT_Z1, 0.0, F1 - LAJE)                  # face leste sob o patamar
    _col(INT_X0 - 0.06, INT_X0 + 0.06, INT_Z0, INT_Z1, F1 - 0.2, F1 + 1.15)           # guarda-corpo oeste
    # câmera: degraus em blocos de três e a mureta
    for g in range(0, NDEG, 3):
        fim = min(NDEG, g + 3)
        _cam(INT_X0 + g * PISADA, INT_X0 + fim * PISADA, 0.0, SUBIDA * fim, INT_Z0, INT_Z1)
    _cam(INT_X0, INT_X1 + 0.25, 0.0, F1 + 1.0, INT_Z0 - 0.3, INT_Z0)
    _cam(INT_X1, INT_X1 + 0.25, 0.0, F1 - LAJE, INT_Z0 - 0.3, INT_Z1)
    # pisos andáveis do salão
    p = 0.2
    _plat(XB, SX0 + 1.1, ZC - meia_p(), ZC + meia_p(), 0.0)                              # túnel de baixo
    _plat(XB, SX0 + 1.1, ZC - meia_p(), ZC + meia_p(), F1)                               # túnel de cima
    _plat(SX0 + p, SX1 - p, SZ0 + p, SZ1 - p, 0.0)                                       # térreo
    _plat(SX0 + p, SX1 - p, SZ0 + p, INT_Z0, F1)                                         # andar de cima (parte sul)
    _plat(SX0 + p, INT_X0, INT_Z0, SZ1 - p, F1)                                          # (oeste do vão)
    _plat(INT_X1, SX1 - p, INT_Z0, SZ1 - p, F1)                                          # (leste do vão)


def meia_p():
    return PORTA_L / 2 - 0.15


# ---------------------------------------------------------------- mobília
LIVROS = (0x8e3b32, 0x2f5d7a, 0x4a6b3a, 0x7a5a2c, 0xb0894a, 0x5b3f6e, 0x9a4b3a, 0x2c4a52, 0x6c7a3a, 0xc2a05a, 0x3f3f5e, 0xa5613f)


def _estante(m, x0, x1, z0, z1, y0, frente, alt=3.9, seed=0, lados=1):
    """estante de madeira; frente = '+x', '-x', '+z' ou '-z' (de onde se pegam os livros)"""
    mad, mad2 = 0x7a5233, 0x6a4529
    ax = frente[1] == 'x'
    L = (z1 - z0) if ax else (x1 - x0)
    prof = (x1 - x0) if ax else (z1 - z0)
    box(m, x0, x1, y0, y0 + 0.14, z0, z1, mad2, 0.0)
    box(m, x0, x1, y0 + alt - 0.1, x1 if False else x1, y0 + alt, z0, z1, mad2, 0.0) if False else None
    box(m, x0 - 0.04 if ax else x0, x1 + 0.04 if ax else x1, y0 + alt, y0 + alt + 0.1, z0 if ax else z0 - 0.04, z1 if ax else z1 + 0.04, mad2, 0.0)
    nl = 5
    esp = (alt - 0.14) / nl
    # painéis laterais e fundo
    if ax:
        for z in (z0, z1 - 0.06):
            box(m, x0, x1, y0, y0 + alt, z, z + 0.06, mad, 0.0)
        if lados == 1:
            fundo = x0 if frente[0] == '+' else x1 - 0.05
            box(m, fundo, fundo + 0.05, y0, y0 + alt, z0, z1, mad2, 0.0)
    else:
        for x in (x0, x1 - 0.06):
            box(m, x, x + 0.06, y0, y0 + alt, z0, z1, mad, 0.0)
        if lados == 1:
            fundo = z0 if frente[0] == '+' else z1 - 0.05
            box(m, x0, x1, y0, y0 + alt, fundo, fundo + 0.05, mad2, 0.0)
    if lados == 2:
        if ax: box(m, (x0 + x1) / 2 - 0.025, (x0 + x1) / 2 + 0.025, y0, y0 + alt, z0, z1, mad2, 0.0)
        else: box(m, x0, x1, y0, y0 + alt, (z0 + z1) / 2 - 0.025, (z0 + z1) / 2 + 0.025, mad2, 0.0)
    faces = [frente] if lados == 1 else [('+', frente[1]), ('-', frente[1])]
    for r in range(nl):
        ya = y0 + 0.14 + r * esp
        if r:
            box(m, x0, x1, ya - 0.04, ya, z0, z1, mad, 0.0)
        for fi, fr in enumerate(faces):
            # livros enfileirados ao longo da prateleira
            pos = 0.08; k = 0
            while pos < L - 0.14:
                w = 0.09 + 0.09 * _h(seed, r * 7 + fi, k + 1)
                if _h(seed, r * 11 + fi, k + 500) < 0.06: pos += 0.22; k += 1; continue
                h = (esp - 0.16) * (0.62 + 0.38 * _h(seed, r * 5 + fi, k + 900))
                d = min(prof if lados == 1 else prof / 2, 0.5) - 0.12
                c = LIVROS[int(_h(seed, r * 3 + fi, k + 40) * len(LIVROS)) % len(LIVROS)]
                if _h(seed, r, k + 70) < 0.25: c = _mulc(c, 0.8)
                if ax:
                    zc = z0 + pos + w / 2
                    if fr[0] == '+': xa = (x1 - 0.06 - d) if lados == 1 else (x0 + prof / 2 + 0.03 + 0.0)
                    else: xa = x0 + 0.06 if lados == 1 else x0 + 0.06
                    if lados == 1:
                        xa = (x1 - 0.06 - d) if fr[0] == '+' else (x0 + 0.06)
                    else:
                        xa = (x0 + prof / 2 + 0.03) if fr[0] == '+' else (x0 + prof / 2 - 0.03 - d)
                    box(m, xa, xa + d, ya, ya + h, zc - w / 2, zc + w / 2, c, 0.0)
                else:
                    xc = x0 + pos + w / 2
                    if lados == 1:
                        za = (z1 - 0.06 - d) if fr[0] == '+' else (z0 + 0.06)
                    else:
                        za = (z0 + prof / 2 + 0.03) if fr[0] == '+' else (z0 + prof / 2 - 0.03 - d)
                    box(m, xc - w / 2, xc + w / 2, ya, ya + h, za, za + d, c, 0.0)
                pos += w + 0.012; k += 1
    _col(x0, x1, z0, z1, y0, y0 + alt)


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


def _mobilia(m, IN):
    # ================= térreo
    # estantes ao longo das paredes sul, leste e norte (depois do bloco da escada)
    xs = np.arange(SX0 + 0.5, SX1 - 0.4, 2.45)
    for k, x in enumerate(xs[:-1]):
        _estante(m, x, x + 2.4, SZ0, SZ0 + 0.6, 0.0, '+z', 3.9, k + 1)
    for k, z in enumerate(np.arange(SZ0 + 0.7, SZ1 - 0.7, 2.4)):
        if z + 2.4 > SZ1 - 0.7 + 0.05: break
        _estante(m, SX1 - 0.6, SX1, z, z + 2.4, 0.0, '-x', 3.9, 20 + k)
    for k, x in enumerate((INT_X1 + 0.8, INT_X1 + 3.25)):
        if x + 2.4 <= SX1 - 0.65:
            _estante(m, x, x + 2.4, SZ1 - 0.6, SZ1, 0.0, '-z', 3.9, 40 + k)
    # duas fileiras de estantes de meio de salão (dupla face) no lado sul e no norte do corredor central
    _estante(m, 41.0, 47.0, ZC - 3.2 - 0.6, ZC - 3.2, 0.0, '+z', 2.3, 60, lados=2)
    _estante(m, 41.0, 47.0, ZC + 3.2, ZC + 3.2 + 0.6, 0.0, '+z', 2.3, 70, lados=2)
    # mesas de leitura a oeste
    _mesa(m, 39.2, ZC - 3.9, 0.0, 2.8, 1.0, True, 1)
    _mesa(m, 39.2, ZC + 3.1, 0.0, 2.8, 1.0, True, 3)
    # balcão da bibliotecária no fundo do corredor central
    box(m, 46.6, 48.2, 0.0, 1.05, ZC - 1.4, ZC + 1.4, 0x7a5233, 0.0)
    box(m, 46.5, 48.3, 1.05, 1.12, ZC - 1.5, ZC + 1.5, 0x8a5a36, 0.0)
    box(m, 47.3, 47.9, 1.12, 1.2, ZC - 0.5, ZC + 0.5, 0xc2a05a, 0.0)
    IN._orbe(m, 47.4, 1.45, ZC + 1.1, 0.09, 0xffe2a8, 0.95)
    m.torno(47.4, 1.12, ZC + 1.1, [(0.01, 0), (0.1, 0), (0.02, 0.05), (0.02, 0.22)], 0x3a2e24, 0.0, 8)
    _col(46.5, 48.3, ZC - 1.5, ZC + 1.5, 0.0, 1.15)
    # tapete comprido no corredor central
    box(m, 37.3, 46.0, 0.004, 0.02, ZC - 1.15, ZC + 1.15, 0x7a2f3a, 0.0)
    box(m, 37.5, 45.8, 0.02, 0.026, ZC - 0.95, ZC + 0.95, 0xc7a15a, 0.0)
    box(m, 37.8, 45.5, 0.026, 0.03, ZC - 0.75, ZC + 0.75, 0x7a2f3a, 0.0)
    # vasos nos cantos livres
    _vaso(m, SX0 + 0.75, 0.0, SZ0 + 0.9, 0.5, 5)
    _vaso(m, SX1 - 0.9, 0.0, SZ0 + 0.9, 0.5, 6)
    # lustres do térreo (penduram da laje)
    for x in (39.5, 43.6, 47.0):
        _lustre(m, x, F1 - LAJE, ZC, 0.55)
    # ================= andar de cima
    y = F1
    for k, x in enumerate(xs[:-1]):
        _estante(m, x, x + 2.4, SZ0, SZ0 + 0.6, y, '+z', 3.9, 100 + k)
    for k, z in enumerate(np.arange(SZ0 + 0.7, SZ1 - 0.7, 2.4)):
        if z + 2.4 > SZ1 - 0.7 + 0.05: break
        _estante(m, SX1 - 0.6, SX1, z, z + 2.4, y, '-x', 3.9, 120 + k)
    for k, x in enumerate((INT_X1 + 0.8, INT_X1 + 3.25)):
        if x + 2.4 <= SX1 - 0.65:
            _estante(m, x, x + 2.4, SZ1 - 0.6, SZ1, y, '-z', 3.9, 140 + k)
    _estante(m, SX0 + 0.5, SX0 + 2.9, SZ1 - 0.6, SZ1, y, '-z', 3.9, 150) if False else None
    _estante(m, 41.0, 47.0, ZC + 3.2, ZC + 3.8, y, '+z', 2.3, 160, lados=2)
    # recanto de leitura: duas poltronas e uma mesinha no canto sudoeste
    _mesa(m, 39.0, ZC - 3.9, y, 2.4, 1.0, True, 5)
    _poltrona(m, 37.6, ZC + 2.2, y, 0.0)
    _poltrona(m, 40.3, ZC + 2.2, y, 0.0)
    box(m, 38.5, 39.4, y + 0.38, y + 0.44, ZC + 2.0, ZC + 2.6, 0x8a5a36, 0.0)
    box(m, 38.9, 39.0, y, y + 0.38, ZC + 2.28, ZC + 2.32, 0x6a4529, 0.0)
    _col(38.5, 39.4, ZC + 2.0, ZC + 2.6, y, y + 0.46)
    # globo terrestre num suporte
    gx, gz = 46.2, ZC - 2.4
    m.torno(gx, y, gz, [(0.0, 0), (0.28, 0), (0.28, 0.04), (0.04, 0.08), (0.04, 0.85)], 0x4a3a2e, 0.0, 10)
    m.bola(gx, y + 1.15, gz, 0.32, 0x3f78b0, 0.0, 14, 9)
    for i in range(5):
        a = i * 1.3
        m.bola(gx + math.cos(a) * 0.2, y + 1.15 + math.sin(a * 1.7) * 0.18, gz + math.sin(a) * 0.2, 0.12, 0x5a9a4a, 0.0, 6, 4, 0.7)
    _col(gx - 0.3, gx + 0.3, gz - 0.3, gz + 0.3, y, y + 1.5)
    # escada de rolar encostada nas estantes do sul
    for dz in (0.0, 0.62):
        box(m, 43.2 - 0.02, 43.2 + 0.02, y, y + 3.2, SZ0 + 0.64 + dz * 0.1, SZ0 + 0.68 + dz * 0.1, 0x9a7a4a, 0.0) if False else None
    for x in (43.0, 43.7):
        box(m, x, x + 0.05, y, y + 3.3, SZ0 + 0.62, SZ0 + 0.7, 0x9a7a4a, 0.0)
    for k in range(10):
        box(m, 43.0, 43.75, y + 0.35 + k * 0.32, y + 0.39 + k * 0.32, SZ0 + 0.62, SZ0 + 0.72, 0x9a7a4a, 0.0)
    _col(43.0, 43.75, SZ0 + 0.6, SZ0 + 0.72, y, y + 3.3)
    # tapete e vaso
    box(m, 37.0, 42.0, y + 0.004, y + 0.02, ZC + 0.9, ZC + 3.8, 0x3a5a7a, 0.0)
    _vaso(m, SX1 - 0.9, y, SZ0 + 0.9, 0.5, 8)
    for x in (39.5, 43.6, 47.0):
        _lustre(m, x, TETO, ZC, 0.6)


def _poltrona(m, x, z, y0, ang):
    m.caixa(x, y0 + 0.25, z, 0.85, 0.5, 0.8, 0x6a3a58, 0.0, ang)
    m.caixa(x, y0 + 0.62, z + 0.33, 0.85, 0.7, 0.16, 0x74425f, 0.0, ang)
    for dx in (-0.46, 0.46):
        m.caixa(x + dx, y0 + 0.42, z, 0.12, 0.4, 0.8, 0x74425f, 0.0, ang)
    _col(x - 0.5, x + 0.5, z - 0.45, z + 0.5, y0, y0 + 0.95)


# ---------------------------------------------------------------- caminho até a trilha existente
def caminho_pts(IN, trilha):
    """pontos (x, z) do caminho que liga a boca do pátio à trilha que já existia, e daí à porta de baixo"""
    # ponto da trilha existente onde o novo caminho encontra o antigo
    alvo = None
    for p in trilha:
        if p[1] >= 36.0: alvo = p; break
    a = BOCA
    fim = (XB - 0.6, ZC)
    pts = [fim, (28.0, ZC), a]
    pts = [fim, (27.0, ZC), (a[0] - 0.2, ZC)]
    ponta = IN._bez((a[0] - 0.2, ZC), (14.0, ZC), (3.0, 27.5), alvo, 60)
    return [fim] + [(x, z) for x, z in [(27.0, ZC)]] + [(a[0] - 0.2, ZC)] + ponta[1:]


def _caminho_medieval(mundo, IN, pts):
    """caminho no mesmo estilo do chão medieval (v133): duas faixas em y 0,025, canal de textura do caminho"""
    P = IN.reamostrar(pts, 0.5, False); N = IN.normais(P, False)
    for cor in (0x4d4741, 0xb9aa91):                  # mesma ordem de desenho do mapa publicado
        for i in range(len(P) - 1):
            meia = 1.72
            q = []
            for j, s in ((i, -1), (i + 1, -1), (i + 1, 1), (i, 1)):
                l = math.hypot(*N[j]) or 1.0
                q.append((float(P[j][0] + N[j][0] / l * meia * s), 0.025, float(P[j][1] + N[j][1] / l * meia * s)))
            for t in ((0, 1, 2), (0, 2, 3)):
                a, b, c = (q[k] for k in t)
                for v in (a, b, c): mundo.vert(v, cor, IN.PISO_CAMINHO, (0.0, 1.0, 0.0))


# ---------------------------------------------------------------- tudo junto
def construir(mundo, IN):
    """chamado ao final de ilha_nova.construir(); devolve os degraus extras para plataformas()"""
    D.limpar()
    _fachada(mundo, IN)
    _sacada(mundo, IN)
    _escadas_patio(mundo, IN)
    _casca(mundo, IN)
    _escada_interna(mundo, IN)
    _mobilia(mundo, IN)
    _caminho_medieval(mundo, IN, caminho_pts(IN, IN._caminho(IN.escadas()[1])))
    # luzes: duas lâmpadas fixas por andar além dos lustres
    D.luzes[:] = [(x, y, z) for (x, y, z) in D.luzes]
    return _lista_escada(ESC_ZS) + _lista_escada(ESC_ZN)


def luzes_forcadas():
    """as luzes da biblioteca que o shader deve receber, no máximo cinco, espalhadas"""
    cand = [(39.5, 3.45, ZC), (47.0, 3.45, ZC), (39.5, 8.25, ZC), (47.0, 8.25, ZC), (30.0, 3.4, ZC)]
    return cand


def kotlin_consts():
    s = '    /** biblioteca (tools/casa/biblioteca.py): zona de pisos sobrepostos x0, x1, z0, z1 */\n    val BIB_ZONA = floatArrayOf(%.2ff, %.2ff, %.2ff, %.2ff)\n' % ZONA
    s += '    /** biblioteca: pisos sobrepostos x0, x1, z0, z1, y */\n    val BIB_PLAT = floatArrayOf(\n'
    for p in D.plat:
        s += '        %.2ff, %.2ff, %.2ff, %.2ff, %.2ff,\n' % p
    s += '    )\n'
    s += '    /** biblioteca: pátio (x0, x1, z0, z1) */\n    val BIB_PATIO = floatArrayOf(%.2ff, %.2ff, %.2ff, %.2ff)\n' % (23.5, XB, ZC - PM, ZC + PM)
    s += '    /** biblioteca: caixas 3D de colisão x0, x1, z0, z1, y0, y1 */\n    val BIB = floatArrayOf(\n'
    for i in range(0, len(D.bib), 2):
        s += '        ' + ', '.join('%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %.2ff' % tuple(b) for b in D.bib[i:i + 2]) + ',\n'
    s += '    )\n'
    s += '    /** biblioteca: salão (x0, x1, z0, z1) e alturas (piso de cima, forro de cima) para a câmera e o teto */\n'
    s += '    val BIB_SALAO = floatArrayOf(%.2ff, %.2ff, %.2ff, %.2ff, %.2ff, %.2ff)\n' % (SX0, SX1, SZ0, SZ1, F1, TETO)
    s += '    /** biblioteca: vão da escada interna (x0, x1, z0, z1): ali não há laje */\n'
    s += '    val BIB_VAO = floatArrayOf(%.2ff, %.2ff, %.2ff, %.2ff)\n' % (INT_X0, INT_X1, INT_Z0, INT_Z1)
    return s
