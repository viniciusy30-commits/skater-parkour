# -*- coding: utf-8 -*-
"""Mobília dos dois andares, cozinha, lareira, escritório com minigames e luzes."""
import math
from lar_base import *
import lar_base as B
from lar_moveis import *
import lar_moveis as MV

WOOD = 0x6b4a35
PI = math.pi

def tampo(l, lx, ly, lz, sx, sz, c=0xe9e4dc, h=.04):
    l.b(lx, ly, lz, sx, h, sz, c)

def armario_base(m, x0, x1, z0, z1, frente, c=0xeee8dc, pedra=0xe9e4dc, alt=.9, andar=0, tiradores=0xb9bec4, rodape=True):
    """balcão baixo. frente = direção (+x,-x,+z,-z) para onde abrem as portas: 'x+','x-','z+','z-'"""
    bx(m, x0, x1, .1, alt - .04, z0, z1, c)
    bx(m, x0 - .02, x1 + .02, alt - .04, alt, z0 - .02, z1 + .02, pedra)
    bx(m, x0 + .02, x1 - .02, 0, .1, z0 + .02, z1 - .02, 0x2e2a2c)
    # portas e puxadores
    if frente[0] == 'z':
        n = max(1, int((x1 - x0) / .6)); w = (x1 - x0) / n
        zf = z1 if frente[1] == '+' else z0; sg = 1 if frente[1] == '+' else -1
        for i in range(n):
            xa = x0 + i * w
            bx(m, xa + .02, xa + w - .02, .14, alt - .08, zf if sg > 0 else zf - .02, zf + .02 if sg > 0 else zf, mix(c, 0, .05))
            bx(m, xa + w / 2 - .08, xa + w / 2 + .08, alt - .2, alt - .17, zf + sg * .02 - .015, zf + sg * .02 + .015, tiradores)
    else:
        n = max(1, int((z1 - z0) / .6)); w = (z1 - z0) / n
        xf = x1 if frente[1] == '+' else x0; sg = 1 if frente[1] == '+' else -1
        for i in range(n):
            za = z0 + i * w
            bx(m, xf if sg > 0 else xf - .02, xf + .02 if sg > 0 else xf, .14, alt - .08, za + .02, za + w - .02, mix(c, 0, .05))
            bx(m, xf + sg * .02 - .015, xf + sg * .02 + .015, alt - .2, alt - .17, za + w / 2 - .08, za + w / 2 + .08, tiradores)
    colisao(x0, x1, z0, z1, andar)

def armario_alto(m, x0, x1, z0, z1, y0=1.55, y1=2.35, c=0xeee8dc, frente='z+'):
    bx(m, x0, x1, y0, y1, z0, z1, c)
    n = max(1, int(((x1 - x0) if frente[0] == 'z' else (z1 - z0)) / .55))
    if frente[0] == 'z':
        w = (x1 - x0) / n; zf = z1 if frente[1] == '+' else z0; sg = 1 if frente[1] == '+' else -1
        for i in range(n):
            xa = x0 + i * w
            bx(m, xa + .02, xa + w - .02, y0 + .03, y1 - .03, zf if sg > 0 else zf - .018, zf + .018 if sg > 0 else zf, mix(c, 0, .05))
            bx(m, xa + w - .08, xa + w - .06, y0 + .08, y0 + .3, zf + sg * .018 - .012, zf + sg * .018 + .012, 0xb9bec4)
    else:
        w = (z1 - z0) / n; xf = x1 if frente[1] == '+' else x0; sg = 1 if frente[1] == '+' else -1
        for i in range(n):
            za = z0 + i * w
            bx(m, xf if sg > 0 else xf - .018, xf + .018 if sg > 0 else xf, y0 + .03, y1 - .03, za + .02, za + w - .02, mix(c, 0, .05))
            bx(m, xf + sg * .018 - .012, xf + sg * .018 + .012, y0 + .08, y0 + .3, za + w - .08, za + w - .06, 0xb9bec4)

def geladeira(m, x, z, ang, andar=0):
    l = L(m, x, z, ang)    # frente em +lx
    l.b(0, .95, 0, .75, 1.9, .8, 0xc9cdd1)
    l.b(.376, 1.35, 0, .01, 1.1, .78, 0xd8dcdf); l.b(.376, .5, 0, .01, .85, .78, 0xd8dcdf)
    l.b(.386, 1.2, .3, .03, .5, .03, 0x7d838a); l.b(.386, .75, .3, .03, .35, .03, 0x7d838a)
    l.b(.378, .91, 0, .006, .02, .78, 0x7d838a)
    if andar is not None: l.aabb(-.4, .45, -.4, .4, andar)

def fogao(m, x, z, ang, andar=0):
    l = L(m, x, z, ang)
    l.b(0, .45, 0, .62, .9, .78, 0xc9cdd1)
    l.b(.0, .91, 0, .64, .03, .8, 0x24262b)
    for dx, dz in ((-.14, -.18), (-.14, .18), (.14, -.18), (.14, .18)):
        l.t(dx, .925, dz, [(.09, 0), (.09, .012), (0, .012)], 0x101114, 0, 12)
    l.b(.32, .5, 0, .02, .5, .66, 0x1e1f23, 0); l.b(.33, .5, 0, .01, .38, .56, 0x4a5258)
    l.b(.335, .76, 0, .01, .03, .6, 0x7d838a)
    for k in range(4): l.b(.335, .84, -.24 + k * .16, .03, .04, .03, 0x7d838a)
    if andar is not None: l.aabb(-.35, .38, -.4, .4, andar)

def pia(m, x, z, ang, andar=0):
    l = L(m, x, z, ang)
    l.b(0, .83, 0, .46, .02, .8, 0xaeb4ba)
    l.b(0, .75, 0, .4, .14, .7, 0x8f969c)
    l.b(-.15, 1.0, 0, .03, .3, .03, 0x9aa0a6); l.b(-.06, 1.16, 0, .22, .03, .03, 0x9aa0a6)

def coifa(m, x, z, ang):
    l = L(m, x, z, ang, 1.9)
    l.b(0, .1, 0, .6, .12, .9, 0xc9cdd1); l.b(.08, .4, 0, .24, .5, .5, 0xb9bec4)

def banqueta(m, x, z, h=.68):
    m.caixa(x, h, z, .38, .06, .38, 0x2f3f5a)
    for sx in (-1, 1):
        for sz in (-1, 1): m.caixa(x + sx * .14, h / 2, z + sz * .14, .04, h, .04, 0x2e2a2c)
    m.caixa(x, h * .45, z, .3, .02, .3, 0x2e2a2c)

def luminaria(m, x, y, z, cor=0xffe6b8, r=.28, cabo=0):
    m.torno(x, y, z, [(.05, 0), (.34 * r / .28, -.0), (.3 * r / .28, -.0)], 0x2e2a2c, 0, 12) if False else None
    m.torno(x, y, z, [(r, 0), (r * .8, .18), (r * .15, .28), (0, .28)], cor, .8, 14)
    m.caixa(x, y + .28 + cabo / 2 + .02, z, .02, cabo + .04, .02, 0x2e2a2c)
    brilho(x, y - .05, z, 1.7, 0x4a3010); luz(x, y, z)

def tv_cena(m, x, y, z, ang, larg=1.6, alt=.9):
    tv_tela(m, x, y, z, larg, alt, ang)

def lareira(x_parede, z0, z1):
    """lareira de pedra encostada na parede leste (x = X1), dentro da casa"""
    m = B.C.mundo; R = B.C.R
    def pedras(x0, x1, y0, y1, za, zb):
        n = int((y1 - y0) / .22)
        for k in range(n):
            ya = y0 + k * .22; yb = min(y1, ya + .22)
            z = za
            while z < zb - 1e-3:
                w = min(R.uniform(.3, .6), zb - z)
                bx(m, x0, x1, ya + .008, yb - .008, z + .008, z + w - .008, jc(0x9a9184, .1)); z += w
    zc = (z0 + z1) / 2
    pedras(x_parede - .5, x_parede, 0, 2.6, z0, z1)
    # boca
    bx(m, x_parede - .5, x_parede - .02, .0, .12, z0 - .1, z1 + .1, 0x6d675f)        # soleira
    bx(m, x_parede - .45, x_parede - .1, .0, 1.0, zc - .6, zc + .6, 0x16110f)       # caixa de fogo
    bx(m, x_parede - .55, x_parede - .1, 1.02, 1.12, zc - .8, zc + .8, 0x5e4030)    # verga
    bx(m, x_parede - .62, x_parede - .05, 1.12, 1.2, z0 - .12, z1 + .12, WOOD)      # prateleira
    # fogo e brasas
    for h, r, c in ((.62, .2, 0xff6020), (.46, .15, 0xffa030), (.3, .09, 0xffe070)):
        m.torno(x_parede - .28, .06, zc, [(r * .7, 0), (r, .1), (0, h)], c, 1, 7, jit=.2) if False else None
    for a in (0, 1.1, 2.2):
        m.caixa(x_parede - .28, .13, zc, .7, .12, .1, 0x3a2418, 0, a)
    for h, r, c in ((.55, .2, 0xff6020), (.4, .14, 0xffa030), (.26, .08, 0xffe070)):
        m.torno(x_parede - .28, .14, zc, [(r * .7, 0), (r, .08), (0, h)], c, 1, 7)
    brilho(x_parede - .3, .45, zc, 2.0, 0x6a2c08); luz(x_parede - .45, .6, zc)
    colisao(x_parede - .55, x_parede, z0, z1, 0)
    # quadro sobre a lareira
    quadro_parede(m, 'x', x_parede - .5, zc, 1.9, 1.5, .85, -1, [0x1a2a48, 0x2a5a86, 0x6fb7b0, 0xf0d9a0, 0xe08a60])

def tapete_(m, x, z, sx, sz, c1, c2, y=0.0):
    from lar import tapete
    tapete(m, x, z, sx, sz, c1, c2, y=y, anti_zfight=True)

# =================================================================== TÉRREO
def terreo():
    m = B.C.mundo; R = B.C.R
    B.C.dy = 0.0
    # ---------- hall de entrada ----------
    tapete_(m, 0, -4.9, 2.6, 1.4, 0x7a2f3a, 0xe0c9a8)
    l = L(m, 3.4, -5.62, 0)       # aparador sob a janela da frente
    l.b(0, .46, 0, 1.3, .06, .42, WOOD); l.b(0, .22, 0, 1.2, .38, .38, mix(WOOD, 0, .1))
    for sx in (-.4, .4): l.b(sx, .22, .196, .5, .32, .01, mix(WOOD, 0xffffff, .12))
    l.o(-.4, .64, 0, .1, 0xe6dccb, 0, 1, 10, 6)
    l.t(.3, .49, 0, [(.0, 0), (.07, 0), (.05, .2), (.03, .24), (0, .24)], 0x3f4a56, 0, 12)
    l.aabb(-.65, .65, -.21, .21, 0)
    # banco com almofada ao lado da porta
    l = L(m, -3.4, -5.55, 0)
    l.b(0, .45, 0, 1.2, .08, .42, WOOD)
    for sx in (-1, 1): l.b(sx * .5, .22, 0, .08, .44, .36, mix(WOOD, 0, .15))
    l.b(0, .53, 0, 1.1, .08, .38, 0x56718f)
    l.aabb(-.62, .62, -.22, .22, 0)
    # cabideiro de parede e sapatos
    cx = X0 + .06
    mm = m
    vaso(m, 5.35, -5.4, .9, 0, 1, andar=0)
    lampada_chao(m, -5.3, -5.4)
    # ---------- sala: estante embutida e cantinho de leitura ----------
    estante(m, 'x', X0, -2.2, 1.0, 0, 2.55, +1, prof=.42, andar=0, prateleiras=6)
    poltrona(m, -8.7, -4.55, -PI / 2 + .5, cor=0xb67a5e, andar=0)
    l = L(m, -9.5, -5.45, 0); l.b(0, .3, 0, .5, .6, .5, 0x8a5a3c); l.aabb(-.25, .25, -.25, .25, 0)
    lampada_chao(m, -9.45, -3.7)
    vaso(m, -9.55, 1.6, 1.15, 0, 2, andar=0)
    # tapete embaixo da mesa de xadrez
    tapete_(m, 0, 0, 3.6, 4.2, 0x3b4a8a, 0xd8d2c6)
    # banco ao lado da mesa de jogo e jogo da velha tem tinta no chão (desenhado pelo jogo)
    # ---------- lareira e sala de estar ----------
    lareira(X1, 4.4, 6.4)
    tapete_(m, 3.0, 5.4, 3.8, 3.6, 0xc8567a, 0xf0d8c0)
    sofa(m, 1.5, 5.4, 0, comp=2.6, prof=1.0, cor=0x5f6f8a, andar=0)
    poltrona(m, 3.7, 3.55, -PI / 2 - .35, cor=0xc08a5a, andar=0)
    poltrona(m, 3.9, 7.25, PI / 2 + .45, cor=0xc08a5a, andar=0)
    mesa_centro(m, 3.1, 5.4, 0, comp=1.3, larg=.75, andar=0)
    l = L(m, 3.1, 5.4, 0); l.t(0, .45, -.15, [(0, 0), (.06, 0), (.07, .12), (0, .12)], 0xe6dccb, 0, 10); l.b(.1, .46, .2, .3, .03, .22, 0x4a90c0)
    lampada_chao(m, 1.0, 7.4)
    lampada_chao(m, 5.2, 3.3) if False else None
    vaso(m, 5.45, 7.5, 1.1, 0, 0, andar=0)
    # ---------- sala de jantar ----------
    tapete_(m, -1.7, 5.4, 3.4, 2.6, 0x3a8a80, 0xe6dccb)
    mesa_jantar(m, -1.7, 5.4, 0, 2.2, 1.0, andar=0)
    for i, x in enumerate((-2.4, -1.7, -1.0)):
        cadeira(m, x, 4.7, PI / 2); cadeira(m, x, 6.1, -PI / 2)
    cadeira(m, -3.05, 5.4, 0); cadeira(m, -.35, 5.4, PI)
    l = L(m, -1.7, 5.4, 0)
    l.t(0, .76, 0, [(.0, 0), (.12, 0), (.13, .06), (.0, .06)], 0xe6dccb, 0, 14)
    for a in range(3): l.o(math.cos(a * 2.1) * .06, .88, math.sin(a * 2.1) * .06, .05, [0xe8a24a, 0xd95a5a, 0x7ac070][a], 0, 1, 8, 5)
    luminaria(m, -1.7, 2.3, 5.4, cabo=.8)
    # aparador de jantar na parede dos fundos
    l = L(m, -2.35, 7.62, PI / 2)    # de frente para -z? (frente em +lx -> +z... ) mantém simples
    armario_base(m, -3.0, -1.7, 7.35, 7.9, 'z-', c=mix(WOOD, 0xffffff, .1), pedra=0x8a5a3c, alt=.85)
    # ---------- cozinha ----------
    # balcão ao longo da parede dos fundos (z = 8) e da parede oeste (x = -10)
    armario_base(m, -9.1, -5.9, 7.3, 8.0, 'z-')
    pia(m, -7.3, 7.65, -PI / 2) if False else None
    # fogão entre o fundo e o oeste
    geladeira(m, -9.6, 7.5, 0)
    fogao(m, -5.55, 7.62, -PI / 2)
    armario_base(m, -5.2, -3.1, 7.3, 8.0, 'z-')
    # pia embaixo da janela do fundo (x -8.6..-5.2): dentro do primeiro balcão
    l = L(m, -7.4, 7.62, 0)
    l.b(0, .92, 0, .9, .02, .5, 0xaeb4ba); l.b(0, .86, 0, .8, .1, .42, 0x8f969c)
    l.b(0, 1.02, .18, .03, .22, .03, 0x9aa0a6); l.b(0, 1.12, .12, .03, .03, .14, 0x9aa0a6)
    # balcão da parede oeste
    armario_base(m, -10.0, -9.35, 3.9, 7.0, 'x+')
    # armários de cima
    armario_alto(m, -9.98, -9.6, 3.9, 5.1, frente='x+')
    armario_alto(m, -5.1, -4.0, 7.62, 8.0, frente='z-')
    armario_alto(m, -9.4, -8.7, 7.62, 8.0, frente='z-')
    coifa(m, -5.55, 7.6, -PI / 2) if False else None
    # ilha com banquetas
    l = L(m, -6.2, 5.35, 0)
    l.b(0, .45, 0, 2.7, .9, .95, 0x2f3f5a)
    l.b(0, .92, 0, 2.8, .05, 1.05, 0xe9e4dc)
    for k in range(5): l.b(-1.1 + k * .55, .5, .48, .45, .7, .02, mix(0x2f3f5a, 0xffffff, .12))
    l.o(-.5, .98, 0, .12, 0xe8a24a, 0, 1, 10, 6); l.b(.6, .96, .1, .35, .02, .25, 0x8a5a3c)
    l.aabb(-1.4, 1.4, -.52, .52, 0)
    for x in (-7.1, -6.2, -5.3): banqueta(m, x, 4.55)
    luminaria(m, -6.7, 2.4, 5.35, cor=0xffd9a0, cabo=.7); luminaria(m, -5.7, 2.4, 5.35, cor=0xffd9a0, cabo=.7) if False else None
    # relógio na parede e quadros na sala
    quadro_parede(m, 'z', 8.0 - .0, -.5, 1.9, 1.1, .8, -1, [0x2a2050, 0x5a3a80, 0xd06a90, 0xf0b070])
    quadro_parede(m, 'z', Z0, -6.2 + 0, 1.8, 1.4, .9, +1, [0x1a3050, 0x2a608a, 0x70c0b0, 0xf0e0b0]) if False else None
    quadro_parede(m, 'x', X1, -1.2 - 1.2, 1.9, .9, .7, -1, [0x3a2a58, 0xb05a7a, 0xf0c070]) if False else None
    # luz da sala (a da mesa de xadrez) e do hall
    luminaria(m, 0, 2.55, 0, cor=0xffe6b8, r=.34, cabo=.5) if False else None
    luminaria(m, 0, 2.5, -4.9, cabo=.6)
    luz(-4.6, 2.2, 0.2)
    # colisões da escada já estão em escada()
    # plantas do corredor da casa

# =================================================================== ANDAR DE CIMA
def andar2():
    m = B.C.movel2
    B.C.dy = UP
    A = 1
    # ---------- quarto do casal ----------
    tapete_(m, -6.5, -0.2, 3.6, 3.0, 0x3a4a6a, 0xe0d8c8, y=UP)
    cama(m, -6.2, -3.3, -PI / 2 + PI, larg=2.1, comp=2.3, andar=A) if False else None
    # cabeceira na parede norte do quarto (z = 1.9): cabeça em +z
    cama(m, -6.5, 0.55, -PI / 2, larg=2.1, comp=2.3, andar=A)
    criado_mudo(m, -8.0, 1.55, -PI / 2, andar=A)
    criado_mudo(m, -5.0, 1.55, -PI / 2, andar=A)
    l = L(m, -9.6, -1.0, 0)     # cômoda na parede oeste
    l.b(0, .45, 0, .5, .9, 1.6, mix(WOOD, 0xffffff, .05)); l.b(.255, .5, 0, .01, .8, 1.5, mix(WOOD, 0, .15))
    for k in range(3): l.b(.262, .2 + k * .27, 0, .01, .02, .4, 0xd8b868)
    l.aabb(-.27, .27, -.82, .82, A)
    quadro_parede(m, 'x', X0, -1.0, UP + 1.7, 1.0, .75, +1, [0x1a3050, 0x2a608a, 0x70c0b0, 0xf0e0b0]) if False else None
    # poltrona de leitura ao lado da porta da sacada
    poltrona(m, -8.5, -4.8, -PI / 2 - .6, cor=0x7e9c9f, andar=A)
    lampada_chao(m, -9.35, -3.5, y=UP)
    vaso(m, -1.0, -5.4, 1.0, UP, 2, andar=A)
    vaso(m, -9.5, 1.3, 1.0, UP, 0, andar=A)
    estante(m, 'x', 0.1 - .06, -5.5, -3.6, UP, UP + 2.2, -1, prof=.3, andar=None, prateleiras=4) if False else None
    quadro_parede(m, 'z', 1.9 - .06, -7.0 + .5, UP + 1.9, 1.3, .9, -1, [0x2a2050, 0x5a3a80, 0xd06a90, 0xf0b070])
    luminaria(m, -6.0, UP + 2.4, -.5, cabo=1.9) if False else luminaria(m, -6.5, TETO1 - 1.5, -1.5, cabo=1.1)
    # ---------- closet ----------
    l = L(m, 1.9, 0.0, 0)
    for z, h0, h1 in ((-1.7, 0, 0),):
        pass
    cores = [0xd9d2c4, 0x4a5a78, 0xb86a5a, 0x7a9a7a, 0x2c2f38, 0xe0c37a, 0xa7b3c4]
    # araras
    for (lx, lz0, lz1, hh) in ((.1, -1.85, 1.85, 1.7),):
        pass
    for z in (-1.75, 1.75):
        pass
    bx(m, .24, .62, UP + .0, UP + 2.2, -1.85, 1.85, 0x8a7766) if False else None
    # prateleiras e barra de roupas na parede de baixo (z = -2.0) e na do fundo (z = 1.9)
    for (z, lado) in ((-1.78, 1), (1.78, -1)):
        bx(m, .3, 3.7, UP + 1.78, UP + 1.82, z - .02, z + .02, 0x8a7766) if False else None
        bx(m, .3, 3.7, UP + 1.65, UP + 1.69, z - .02 * lado, z + .35 * lado, 0x8a7766)
        bx(m, .3, 3.7, UP + 1.9, UP + 1.94, z - .02 * lado, z + .35 * lado, 0x8a7766)
        for k in range(18):
            xx = .45 + k * .18
            bx(m, xx, xx + .06, UP + .75, UP + 1.6, z + lado * .15 - .13, z + lado * .15 + .13, cores[(k * 3) % len(cores)])
            bx(m, xx - .0, xx + .0 + .0, UP + 1.62, UP + 1.66, z + lado * .15 - .01, z + lado * .15 + .01, 0x2a2a2a)
        for k in range(3): bx(m, .3, 3.7, UP + .45 + k * .0, UP + .47, z + lado * .15 - .17, z + lado * .15 + .17, 0x8a7766) if False else None
    colisao(.2, 3.8, -1.9, -1.45, A); colisao(.2, 3.8, 1.45, 1.9, A)
    luminaria(m, 2.0, TETO1 - .7, 0, cor=0xfff0d0, r=.2, cabo=.3)
    # ---------- banheiro ----------
    # banheira de frente para o fundo (parede da frente z = -6)
    l = L(m, 4.95, -5.45, 0)
    l.b(0, .3, 0, 1.75, .6, .8, 0xf3efe6); l.b(0, .62, 0, 1.55, .02, .6, 0xcfe3e8)
    l.b(0, .55, .1, 1.5, .06, .5, 0xaed2dc) if False else None
    l.b(.7, .85, -.3, .06, .22, .06, 0xb9bec4); l.b(.7, .95, -.2, .03, .03, .22, 0xb9bec4)
    l.aabb(-.9, .9, -.4, .4, A)
    # vaso sanitário no canto leste
    l = L(m, 5.5, -3.0, PI)
    l.b(-.05, .2, 0, .42, .4, .34, 0xf3efe6); l.b(-.25, .55, 0, .16, .5, .38, 0xf3efe6); l.b(-.05, .42, 0, .4, .04, .36, 0xe6e2da)
    l.aabb(-.3, .25, -.25, .25, A)
    # bancada da pia com espelho (parede z = -2.1)
    l = L(m, 2.1, -2.35, 0)
    l.b(0, .42, 0, 1.6, .84, .5, mix(WOOD, 0xffffff, .1)); l.b(0, .86, 0, 1.7, .05, .55, 0xe9e4dc)
    l.b(0, .91, 0, .45, .02, .32, 0xf3efe6); l.b(0, 1.08, -.17, .03, .3, .03, 0xb9bec4)
    l.b(0, 1.5, -.23, 1.3, 1.0, .03, 0xcfe3ee, 1) if False else None
    l.aabb(-.85, .85, -.28, .28, A)
    # espelho na parede (z = -2.1 face sul/norte)
    wallm = B.C.movel2
    wallm.quad((1.3, UP + 1.2, -2.17), (2.9, UP + 1.2, -2.17), (2.9, UP + 2.3, -2.17), (1.3, UP + 2.3, -2.17), 0xcfe3ee)
    bx(wallm, 1.25, 2.95, UP + 1.15, UP + 1.2, -2.2, -2.17, WOOD); bx(wallm, 1.25, 2.95, UP + 2.3, UP + 2.35, -2.2, -2.17, WOOD)
    # tapete de banheiro
    tapete_(m, 3.0, -4.0, 1.4, .8, 0x6fa0b0, 0xe6f0f0, y=UP)
    luminaria(m, 3.0, TETO1 - .9, -4.0, cor=0xfff6e0, r=.2, cabo=.5)
    # ---------- corredor ----------
    tapete_(m, 0.0, 2.95, 9.0, 1.0, 0x7a2f3a, 0xe0c9a8, y=UP)
    l = L(m, 5.5, 3.5, PI)
    vaso(m, -9.4, 3.5, .9, UP, 1, andar=A)
    vaso(m, 5.4, 3.6, .9, UP, 0, andar=A)
    l = L(m, -6.8, 3.7, 0)  # aparador encostado na parede do escritório
    l.b(0, .45, 0, 1.2, .06, .34, WOOD); l.b(0, .22, 0, 1.12, .38, .3, mix(WOOD, 0, .1)); l.aabb(-.6, .6, -.18, .18, A)
    quadro_parede(m, 'z', 3.94, -6.8, UP + 1.5, 1.2, .8, -1, [0x1a3050, 0x2a608a, 0x70c0b0, 0xf0e0b0])
    quadro_parede(m, 'z', 3.94, 0.6, UP + 1.6, .9, .9, -1, [0x3a2a58, 0xb05a7a, 0xf0c070])
    luminaria(m, 0.0, TETO1 - 1.4, 2.95, cabo=1.2)
    luminaria(m, -6.0, TETO1 - 1.4, 2.95, cabo=1.2) if False else None
    # ---------- escritório + minigames ----------
    # piso de tapete e escrivaninha com computador (configurações)
    tapete_(m, -5.2, 6.0, 4.6, 3.4, 0x2a3a4a, 0x5a7a8a, y=UP)
    mesa_escritorio(m, -9.0, 7.1, 0, comp=2.2, larg=.95, andar=A) if False else None
    mesa_escritorio(m, -8.9, 6.8, PI, comp=2.2, larg=.95, andar=A) if False else None
    mesa_escritorio(m, -9.15, 6.8, 0, comp=2.2, larg=.95, andar=A)
    cadeira_escritorio(m, -8.1, 6.8, PI)
    # monitor + teclado na mesa
    l = L(m, -9.4, 6.8, 0)
    l.b(0, .83, 0, .04, .42, .9, 0x101014); l.b(.025, .83, 0, .01, .36, .84, 0x2a68b0, 1); l.b(-.0, .78, 0, .1, .06, .16, 0x24262b)
    l.b(.3, .775, 0, .2, .015, .55, 0xd9d6cf)
    # ---------- fliperamas e minigames ----------
    arcade(m, -6.3, 7.55, -PI / 2, cor=0x2d3b78, tela=0x66d8ff, andar=A)
    arcade(m, -5.1, 7.55, -PI / 2, cor=0x7a2d4a, tela=0xff80b0, andar=A)
    arcade(m, -3.9, 7.55, -PI / 2, cor=0x2a6a50, tela=0x80ffb0, andar=A)
    # placar de recordes (parede leste do escritório, x = -0.5)
    wallm.quad((-.62, UP + 1.0, 5.0), (-.62, UP + 1.0, 7.0), (-.62, UP + 2.2, 7.0), (-.62, UP + 2.2, 5.0), 0x14182a)
    for k in range(6):
        for (zz, cc) in ((5.2, 0xffd24a), (5.9, 0x66d8ff), (6.5, 0xff80b0)):
            wallm.quad((-.615, UP + 1.9 - k * .14, zz), (-.615, UP + 1.9 - k * .14, zz + .35), (-.615, UP + 1.82 - k * .14, zz + .35), (-.615, UP + 1.82 - k * .14, zz), cc, 1)
    bx(wallm, -.64, -.6, UP + .95, UP + 1.0, 4.95, 7.05, WOOD); bx(wallm, -.64, -.6, UP + 2.2, UP + 2.25, 4.95, 7.05, WOOD)
    # prateleira de troféus
    l = L(m, -1.0, 7.65, -PI / 2)
    l.b(0, .5, 0, .35, .04, 2.0, WOOD)
    for k in range(5):
        c = (0xffd24a, 0xc0c4cc, 0xd0884a, 0xffd24a, 0x66d8ff)[k]
        zz = -.8 + k * .4
        l.t(0, .53, zz, [(.07, 0), (.07, .03), (.025, .05), (.025, .14), (.08, .2), (.08, .24), (.0, .24)], c, 0, 10)
    colisao(-1.2, -.8, 6.6, 8.0, A)
    # sofá-cama / pufe de descanso e luminária
    sofa(m, -2.2, 4.8, PI / 2, comp=1.8, prof=.85, cor=0x4a5a78, andar=A) if False else None
    poltrona(m, -1.6, 4.9, -PI / 4, cor=0xd0806a, andar=A)
    lampada_chao(m, -1.2, 7.4, y=UP)
    luminaria(m, -5.0, TETO1 - 1.2, 6.0, cabo=1.0)
    estante(m, 'z', Z1, -9.3, -8.0, UP, UP + 2.2, -1, prof=.3, andar=A, prateleiras=4) if False else None
    estante(m, 'x', X0, 4.1, 5.4, UP, UP + 2.2, +1, prof=.3, andar=A, prateleiras=4)
    # ---------- quarto de hóspedes ----------
    cama(m, 4.75, 6.0, PI, larg=1.7, comp=2.1, cor_man=0x7e9c9f, andar=A)
    criado_mudo(m, 5.6, 4.7, PI, andar=A)
    criado_mudo(m, 5.6, 7.3, PI, andar=A)
    tapete_(m, 3.2, 6.0, 2.6, 2.8, 0x7e9c9f, 0xe6dccb, y=UP)
    l = L(m, 1.4, 7.6, 0)
    l.b(0, .5, 0, 1.3, 1.0, .5, mix(WOOD, 0xffffff, .05)); l.b(0, .5, -.255, 1.2, .9, .01, mix(WOOD, 0, .15)); l.aabb(-.65, .65, -.25, .25, A)
    quadro_parede(m, 'z', 7.99 - .0, 1.4, UP + 1.7, 1.0, .75, -1, [0x1a3050, 0x2a608a, 0x70c0b0, 0xf0e0b0])
    luminaria(m, 3.2, TETO1 - 1.3, 6.0, cabo=1.1)
    # ---------- sacada ----------
    l = L(m, -1.3, -8.4, 0)
    l.b(0, .72, 0, .8, .04, .8, 0xb9b2a6); l.b(0, .36, 0, .06, .72, .06, 0x3a2c24)
    for (cx, cz, a) in ((-1.3, -7.7, -PI / 2), (-1.3, -9.1, PI / 2)):
        l2 = L(m, cx, cz, a)
        l2.b(0, .42, 0, .5, .06, .5, WOOD)
        l2.b(-.22, .75, 0, .05, .7, .5, WOOD)
        for sx in (-1, 1):
            for sz in (-1, 1): l2.b(sx * .2, .21, sz * .2, .04, .42, .04, 0x3a2c24)
    colisao(-1.75, -.85, -8.8, -8.0, A)
    vaso(m, -9.8, -9.5, 1.0, UP, 0, andar=A)
    vaso(m, 5.8, -9.5, 1.0, UP, 2, andar=A)
    vaso(m, -9.8, -6.7, .9, UP, 1, andar=A)
    # rede de dormir na sacada
    luminaria(m, -3.0, UP + 2.6, -8.6, cabo=.0) if False else None

# =================================================================== VARANDA DE BAIXO (móveis)
def varanda_baixo():
    """varanda da frente (v90): balanço florido, cadeiras de balanço, chá, cestas penduradas, luzinhas e vasos"""
    m = B.C.mundo; R = B.C.R
    B.C.dy = 0.0
    VERM = 0xc0485a
    from lar import tapete
    mul = B.C.mul
    # balanço (namoradeira) pendurado no forro por correntes, com almofadas
    l = L(m, -5.6, -8.55, PI / 2)
    l.b(0, .47, 0, .75, .07, 2.0, 0xa06a48)
    for k in range(5): l.b(0, .5, -.8 + k * .4, .7, .02, .06, mix(0xa06a48, 0xffffff, .12))
    l.b(-.34, .86, 0, .07, .72, 2.0, 0xa06a48)
    for k in range(7): l.b(-.36, .86, -.85 + k * .28, .03, .66, .07, mix(0xa06a48, 0xffffff, .15))
    for sd in (-1, 1):
        l.b(0, .64, sd * .98, .75, .05, .08, mix(0xa06a48, 0, .2)); l.b(.0, 1.84, sd * .98, .025, 2.6, .025, 0x3a2c24)
        for k in range(6): l.o(0, .55 + k * .2, sd * .98, .022, 0x6a5a50, 0, 1, 5, 3)
    l.b(0, .56, -.1, .7, .1, 1.7, 0x3aa090); l.b(0, .62, -.1, .62, .03, 1.62, 0x4cc0aa)
    l.o(-.2, .9, .55, .2, 0xf0b050, 0, .55, 8, 5); l.o(-.2, .9, -.45, .19, VERM, 0, .55, 8, 5); l.o(-.2, .88, -.95, .17, 0x8ab0e0, 0, .55, 8, 5)
    l.aabb(-.45, .45, -1.05, 1.05, 0)
    # cadeiras de balanço e mesinha de chá
    for (x, z, a) in ((3.0, -8.45, PI / 2 + .45), (5.0, -8.45, PI / 2 - .45)):
        l = L(m, x, z, a)
        l.b(0, .42, 0, .56, .05, .56, 0xe6dccb)
        for k in range(4): l.b(-.27 + k * .001, .5 + k * .1, 0, .04, .1, .52, 0xe6dccb)
        l.b(-.27, .86, 0, .05, .5, .52, mix(0xe6dccb, 0xffffff, .1))
        for sd in (-1, 1):
            l.b(0, .62, sd * .3, .46, .04, .06, 0xd6ccbb); l.b(0, .22, sd * .26, .5, .04, .04, 0xd6ccbb)
            l.b(.0, .06, sd * .26, .95, .04, .05, WOOD); l.b(-.3, .26, sd * .26, .04, .42, .04, 0xd6ccbb); l.b(.3, .24, sd * .26, .04, .38, .04, 0xd6ccbb)
        l.b(0, .47, 0, .5, .05, .5, VERM if x < 4 else 0x40a090)
        l.aabb(-.4, .4, -.4, .4, 0)
    l = L(m, 4.0, -8.7, 0)

    l.t(0, 0, 0, [(0, 0), (.14, 0), (.04, .06), (.04, .5), (.3, .52), (.3, .56), (0, .56)], 0xb9b2a6, 0, 14)
    l.t(0, .56, 0, [(.2, 0), (.2, .01), (0, .01)], 0xf4eee4, 0, 12)
    l.t(.0, .57, 0, [(0, 0), (.07, 0), (.06, .09), (.04, .12), (0, .12)], 0xf4eee4, 0, 10)        # bule
    l.o(.0, .72, 0, .025, 0xe8c060, 0, 1, 6, 4)
    for sd in (-1, 1): l.t(.15, .57, sd * .1, [(0, 0), (.035, 0), (.03, .04), (0, .04)], 0xf4eee4, 0, 8)
    l.aabb(-.32, .32, -.32, .32, 0)
    # banco de parede com almofadas
    l = L(m, -8.0, -6.8, 0)
    l.b(0, .42, 0, 1.6, .06, .46, 0x9a6a46); l.b(0, .62, -.2, 1.6, .38, .05, 0x8a5a3c)
    for sx in (-.74, .74): l.b(sx, .2, 0, .08, .4, .4, 0x6b4230)
    l.b(-.35, .5, 0, .46, .1, .36, 0xc0485a); l.b(.35, .5, 0, .46, .1, .36, 0xf0b050); l.b(-.3, .7, -.1, .34, .3, .08, 0x3aa090)
    l.aabb(-.85, .85, -.28, .28, 0)
    # telescópio (mais para o canto)
    l = L(m, -8.9, -8.9, 0)
    for a in (0, 2.1, 4.2):
        for i in range(8):
            t = i / 8; l.b(math.cos(a) * .4 * (1 - t), t * 1.0 + .06, math.sin(a) * .4 * (1 - t), .05, .14, .05, 0x3a2a3c)
    for i in range(12):
        t = i / 11; l.o(-.1 + t * .5, 1.0 + t * .5, -.2 - t * .7, .09 + .04 * t, 0xd8b060 if i not in (0, 11) else 0x2a2440, 0, 1, 8, 5)
    l.aabb(-.45, .45, -.5, .5, 0)
    # vasos grandes nos cantos
    vaso(m, -9.7, -9.5, 1.1, 0, 0, andar=0); vaso(m, 5.7, -9.5, 1.0, 0, 2, andar=0)
    vaso(m, -9.7, -6.9, 1.0, 0, 1, andar=0); vaso(m, 5.7, -6.9, .9, 0, 0, andar=0)
    vaso(m, -2.4, -6.75, .8, 0, 1, andar=0); vaso(m, 2.4, -6.75, .8, 0, 1, andar=0)
    # cestas penduradas com flores e trepadeiras caindo
    for x in (-7.6, -3.0, 1.2, 4.8):
        y = 2.5; z = -9.2
        m.torno(x, y, z, [(.04, .22), (.2, .1), (.24, 0), (.14, -.12), (0, -.12)], 0x8a6a40, 0, 12)
        for sx, sz in ((.2, 0), (-.2, 0), (0, .2), (0, -.2)): m.caixa(x + sx * .5, y + .35, z + sz * .5, .01, .56, .01, 0x3a2c24)
        for i in range(8): m.bola(x + R.uniform(-.2, .2), y + R.uniform(.02, .2), z + R.uniform(-.2, .2), R.uniform(.09, .15), R.choice([0x3f9a50, 0x55b060, 0x2f8048]), .071, 7, 4, .8)
        for i in range(6): m.bola(x + R.uniform(-.2, .2), y + R.uniform(.1, .26), z + R.uniform(-.2, .2), .05, R.choice([0xff90b0, 0xffd860, 0xb090ff, 0xff7a6a]), .4, 5, 3)
        for k in range(3):

            xx = x + R.uniform(-.15, .15); zz = z + R.uniform(-.15, .15)
            for j in range(int(R.uniform(3, 6))): m.bola(xx, y - .1 - j * .13, zz, .04, 0x4aa858, .071, 5, 3, .8)
    # varal de luzinhas ao longo da viga da frente
    n = 34
    for i in range(n + 1):
        t = i / n; x = -9.8 + 15.6 * t; y = 2.95 - .28 * math.sin(PI * ((i % 8) / 8.0))
        m.caixa(x, y + .04, -9.62, .46, .012, .012, 0x3a2a24)
        c = [0xffd890, 0xffb0a0, 0xa0e0ff, 0xd0ffa0][i % 4]
        m.bola(x, y - .02, -9.62, .045, c, .8, 6, 4)
        if i % 3 == 0: brilho(x, y - .02, -9.62, .5, B.C.mul(c, .18), False)
    for x in (-8.2, -4.0, 0.0, 4.0): luz(x, 2.6, -9.0)
    # guirlanda na porta, capacho e lanternas
    for i in range(26):
        a = i * 2 * PI / 26
        m.bola(math.cos(a) * .36, 1.95 + math.sin(a) * .36, -6.36, .06, R.choice([0x3f8a44, 0x55a05a, 0x2f7342]), .071, 5, 3)
    for c, (dx, dy) in zip((0xff7a6a, 0xffd860, 0xffffff, 0xff90b0), ((.36, 0), (-.25, .25), (-.1, -.36), (.2, .3))): m.bola(dx, 1.95 + dy, -6.4, .055, c, .4, 5, 3)
    m.bola(0, 1.6, -6.38, .09, VERM, 0, 6, 4, .6)
    tapete(m, 0, -7.2, 1.5, .9, 0x4a6a58, 0xe6dccb, y=0.0, franja=False)
    for sx in (-1.45, 1.45):
        m.caixa(sx, .35, -6.5, .26, .7, .26, 0x4a3a38); luminaria(m, sx, .72, -6.5, cor=0xffe0a8, r=.18, cabo=0)
    # sinos de vento
    m.torno(3.0, 2.55, -9.3, [(.1, 0), (.1, .03), (0, .03)], 0xc8a060, 0, 8)
    for k in range(5):
        a = k * 2 * PI / 5; m.torno(3.0 + math.cos(a) * .06, 2.2 - k % 2 * .08, -9.3 + math.sin(a) * .06, [(.012, 0), (.012, .3)], 0xd8d0e0, 0, 4)
    luz(-3.5, 2.6, -4.0); luz(3.5, 2.6, -4.0)

def interior_vazio():
    """sem móveis (v90): só as luzes que iluminam os cômodos"""
    for p in ((-3.5, 2.6, 0.0), (1.5, 2.6, 4.0), (-6.5, 2.6, 5.0), (-6.0, 6.0, 0.0), (0.5, 6.0, 4.5), (-5.0, 6.0, -3.0)): luz(*p)

def tudo():
    interior_vazio()

    varanda_baixo()
    B.C.dy = 0.0
