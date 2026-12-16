# -*- coding: utf-8 -*-
"""Jardim do casal (v132): horta, fonte do coração, estufa, gazebo com balanço e arcos de rosas (lado leste)."""
import math, random
import ilha_nova as I

PI = math.pi
PEROLA, CREME, OURO, TURQ = 0xeee8de, 0xf6ead2, 0xe8b85a, 0x45c4bc
FOLHAS = (0x57b070, 0x6cc47e, 0x46a06a)
ROSAS = (0xff8fb4, 0xffc4d6, 0xfff4f0, 0xf0607c, 0xc9a2ff)
AREA = (1.5, 27.0, -18.5, 5.5)      # x0, x1, z0, z1 (o resto do mapa não planta nada aqui)


def dentro(x, z, f=0.0):
    return AREA[0] - f < x < AREA[1] + f and AREA[2] - f < z < AREA[3] + f


def construir(G, CANTEIROS):
    m, bri, vidro, col = G['mundo'], G['bri'], G['vidro'], G['col_ext']
    y, P, r = I.BASE, I.PEDRA, random.Random(132)

    def anel(cx, cz, r0, r1, cor, h, seg=40, alt=None):
        for i in range(seg):
            a, b = i * 2 * PI / seg, (i + 1) * 2 * PI / seg
            q = lambda t, k: (cx + math.cos(t) * k, y + h, cz + math.sin(t) * k)
            m.quad(q(a, r0), q(b, r0), q(b, r1), q(a, r1), alt if alt and i % 2 else cor, P)

    def flor(x, h, z, t=.07):
        m.bola(x, h, z, t, r.choice(ROSAS), .12, 6, 4, .75)

    def moita(x, z, t=.3):
        m.bola(x, y + t * .6, z, t, r.choice(FOLHAS), 0, 7, 5, .75)
        for _ in range(4):
            a = r.uniform(0, 6.28); flor(x + math.cos(a) * t * .7, y + t * r.uniform(.8, 1.1), z + math.sin(a) * t * .7)

    def lanterna(x, z):
        m.torno(x, y, z, [(.14, 0), (.07, .12), (.045, 1.5), (0, 1.5)], PEROLA, 0, 8)
        m.bola(x, y + 1.66, z, .15, 0xffe2a8, .9, 8, 5)
        m.torno(x, y + 1.78, z, [(.2, 0), (0, .18)], OURO, 0, 8)
        bri.leque((x, y + 1.66, z), (1, 0, 0), (0, 1, 0), .7, 0x4a3418, 0, 12)
        col(x, z, .12, ytopo=y + 2)

    def laje(x0, x1, z0, z1, h, cor):
        m.quad((x0, y + h, z0), (x0, y + h, z1), (x1, y + h, z1), (x1, y + h, z0), cor, P)

    # caminhos de pérola com filete dourado: porta -> fonte -> estufa, e fonte -> gazebo
    for x0, x1, z0, z1 in ((-.8, 9.0, -4.8, -3.2), (15.0, 19.0, -4.8, -3.2), (11.2, 12.8, -12.0, -7.0)):
        laje(x0, x1, z0, z1, .02, 0xe3d3b0)
        if x1 - x0 > 2:
            for z in (z0, z1 - .1): laje(x0, x1, z, z + .1, .03, 0x5c5853)
        else:
            for x in (x0, x1 - .1): laje(x, x + .1, z0, z1, .03, 0x5c5853)
    # gramados floridos entre os caminhos
    for gx0, gz0, rx, rz in ((5.0, -10.5, 3.2, 3.0), (5.2, 1.5, 3.4, 2.6), (18.8, -12.2, 3.4, 3.0), (19.8, 1.6, 3.8, 2.6)):
        for i in range(28):
            a, b = i * 2 * PI / 28, (i + 1) * 2 * PI / 28
            m.tri((gx0, y + .018, gz0), (gx0 + math.cos(b) * rx, y + .018, gz0 + math.sin(b) * rz),
                  (gx0 + math.cos(a) * rx, y + .018, gz0 + math.sin(a) * rz), 0x86c97c if i % 2 else 0x7ec276, 0)
        for _ in range(70):
            a, d = r.uniform(0, 2 * PI), math.sqrt(r.random()) * .92
            x, z = gx0 + math.cos(a) * rx * d, gz0 + math.sin(a) * rz * d
            m.caixa(x, y + .08, z, .02, .14, .02, 0x4f9a52); flor(x, y + .16, z, r.uniform(.05, .09))
    # praça redonda com mosaico
    cx, cz = 12.0, -4.0
    anel(cx, cz, 2.9, 3.2, 0x5c5853, .032)
    anel(cx, cz, 2.3, 2.9, 0xe3d3b0, .03, alt=0xd9c9a4)
    anel(cx, cz, 2.0, 2.3, 0x6a6762, .034, alt=0x5f5c58)
    anel(cx, cz, 0.0, 2.0, 0xd2c3a0, .028)
    # fonte de três andares com coração de cristal
    m.torno(cx, y, cz, [(1.45, 0), (1.55, .42), (1.38, .46), (1.3, .24), (0, .24)], PEROLA, 0, 24)
    anel(cx, cz, 0, 1.33, 0x6fe0e0, .36, 24)
    m.torno(cx, y + .24, cz, [(.3, 0), (.16, .7), (.7, .95), (.62, 1.0), (.12, .92), (.1, 1.5), (.38, 1.66), (.32, 1.7), (0, 1.62)], CREME, 0, 16)
    m.torno(cx, y + .5, cz, [(.34, 0), (.34, .07)], OURO, .2, 16)
    for dx in (-.14, .14): m.bola(cx + dx, y + 2.3, cz, .19, 0xff7fae, .75, 10, 7)
    m.torno(cx, y + 1.93, cz, [(0, 0), (.31, .34), (0, .34)], 0xff7fae, .75, 12, 1, .55)
    bri.leque((cx, y + 2.25, cz), (1, 0, 0), (0, 1, 0), 1.1, 0x50203a, 0, 20)
    for i in range(20):                                  # fios d'água
        a = i * 2 * PI / 20
        for k in range(5):
            d = .68 + k * .09
            m.bola(cx + math.cos(a) * d, y + 1.2 - .84 * (k / 4) ** 2, cz + math.sin(a) * d, .028, 0xbff6ff, .85, 4, 3, 1.8)
    col(cx, cz, 1.3, ytopo=y + 2.4)
    # seis canteiros: moldura de pérola, friso dourado, flores nos cantos
    for bz in (-9.0, 1.0):
        for x in (9.0, 12.0, 15.0) if bz > 0 else (7.8, 15.0, 17.6):
            m.caixa(x, y + .13, bz, 1.9, .26, 1.25, PEROLA)
            m.caixa(x, y + .25, bz, 1.96, .05, 1.31, OURO)
            m.caixa(x, y + .28, bz, 1.72, .04, 1.07, 0x6a4636)
            for sx in (-.95, .95):
                for sz in (-.62, .62):
                    m.bola(x + sx, y + .34, bz + sz, .08, TURQ, .3, 8, 5)
            CANTEIROS.append((x, bz, y + .30 - .16))      # as plantas nascem 0,16 acima
    # arcos de rosas na entrada
    for ax in (3.0, 6.0):
        for s in (-1.05, 1.05):
            m.caixa(ax, y + .9, cz + s, .1, 1.8, .1, PEROLA); col(ax, cz + s, .08, ytopo=y + 2)
        for i in range(25):
            a = i * PI / 24
            px, py, pz = ax, y + 1.8 + math.sin(a) * .85, cz + math.cos(a) * 1.05
            m.bola(px, py, pz, .13, r.choice(FOLHAS), 0, 6, 4)
            flor(px + r.uniform(-.15, .15), py + r.uniform(-.08, .1), pz, .08)
    # estufa de vidro (aberta para a fonte)
    ex, ez = 21.5, -4.0
    m.caixa(ex, y + .02, ez, 5.0, .04, 5.6, CREME)
    xs, zs = (19.0, 24.0), (-6.8, -1.2)
    for x in (19.0, 21.5, 24.0):
        for z in zs: m.caixa(x, y + 1.35, z, .14, 2.7, .14, PEROLA); col(x, z, .1, ytopo=y + 3)
    for z in zs:
        m.caixa(ex, y + 2.7, z, 5.14, .14, .14, OURO)
        vidro.quad((19, y + .5, z), (24, y + .5, z), (24, y + 2.65, z), (19, y + 2.65, z), 0xbfeee8, 0)
        m.caixa(ex, y + .25, z, 5.0, .5, .12, PEROLA); col(ex, z, 2.5, .1, ytopo=y + 3)
    vidro.quad((24, y + .5, zs[0]), (24, y + .5, zs[1]), (24, y + 2.65, zs[1]), (24, y + 2.65, zs[0]), 0xbfeee8, 0)
    m.caixa(24, y + .25, ez, .12, .5, 5.6, PEROLA); col(24, ez, .1, 2.8, ytopo=y + 3)
    for x in xs: m.caixa(x, y + 2.7, ez, .14, .14, 5.74, OURO)
    for z, o in zip(zs, (-6.8, -1.2)):
        vidro.quad((19, y + 2.75, o), (24, y + 2.75, o), (24, y + 3.8, ez), (19, y + 3.8, ez), 0xbfeee8, 0)
    m.caixa(ex, y + 3.8, ez, 5.2, .14, .14, OURO)
    for x in (19.0, 21.5, 24.0):
        for z in zs: G['viga'](m, (x, y + 2.75, z), (x, y + 3.8, ez), .09, .09, PEROLA)
        flor(x, y + 3.98, ez, .14)
    for z in (-6.2, -1.8):                                # vasos floridos
        for i in range(5):
            x = 19.8 + i * .95
            m.torno(x, y + .04, z, [(.18, 0), (.26, .34), (0, .32)], 0xd98a6a, 0, 8)
            m.bola(x, y + .5, z, .23, r.choice(FOLHAS), 0, 7, 5)
            for _ in range(4): flor(x + r.uniform(-.18, .18), y + r.uniform(.6, .72), z + r.uniform(-.18, .18))
    # gazebo com cúpula turquesa e balanço para dois
    gx, gz = 12.0, -14.5
    m.torno(gx, y, gz, [(2.7, 0), (2.6, .08), (0, .08)], PEROLA, P, 24)
    for i in range(8):
        a = i * PI / 4 + PI / 8
        x, z = gx + math.cos(a) * 2.35, gz + math.sin(a) * 2.35
        m.torno(x, y + .08, z, [(.18, 0), (.1, .2), (.09, 2.6), (.17, 2.8), (0, 2.8)], PEROLA, 0, 10)
        col(x, z, .14, ytopo=y + 3)
        for k in range(8): flor(x + math.cos(k * 1.7) * .13, y + .5 + k * .28, z + math.sin(k * 1.7) * .13)
    m.torno(gx, y + 2.85, gz, [(2.75, 0), (2.8, .2), (2.5, .28)], OURO, 0, 24)
    m.torno(gx, y + 3.1, gz, [(2.6, 0), (2.3, .65), (1.6, 1.2), (.7, 1.55), (0, 1.65)], TURQ, .05, 24)
    m.torno(gx, y + 4.7, gz, [(.14, 0), (.2, .18), (.04, .35), (0, .7)], OURO, .3, 10)
    for dx in (-.8, .8): m.caixa(gx + dx, y + 1.85, gz - .5, .035, 2.1, .035, OURO)
    m.caixa(gx, y + .8, gz - .4, 1.8, .1, .6, 0xc9925f)
    m.caixa(gx, y + 1.2, gz - .68, 1.8, .6, .08, 0xc9925f)
    for dx, c in ((-.4, 0xff9ab8), (.4, 0x8fd8ff)): m.caixa(gx + dx, y + .98, gz - .56, .45, .3, .18, c)
    col(gx, gz - .5, .9, .35, ytopo=y + 1.4)
    for i in range(14):                                   # varal de luzinhas
        t = i / 13
        m.bola(gx - 2.1 + 4.2 * t, y + 2.75 - math.sin(t * PI) * .35, gz + 1.0, .05, 0xffe2a8, .92, 6, 4)
    # cerejeiras, lanternas e bordas floridas
    for x, z in ((4.0, -12.5), (4.0, 3.0), (20.0, -13.5), (24.5, 3.0)):
        m.torno(x, y, z, [(.34, 0), (.18, .5), (.14, 1.9), (0, 2.0)], 0x7a5248, 0, 9)
        for _ in range(16):
            m.bola(x + r.uniform(-1.2, 1.2), y + r.uniform(2.1, 3.2), z + r.uniform(-1.2, 1.2),
                   r.uniform(.45, .75), r.choice((0xffb0cc, 0xffc8dc, 0xff98bc)), .06, 8, 5, .8)
        for _ in range(30):                               # pétalas no chão
            a, d = r.uniform(0, 6.28), r.uniform(.4, 1.9)
            m.bola(x + math.cos(a) * d, y + .04, z + math.sin(a) * d, .05, 0xffc0d4, .1, 5, 3, .25)
        col(x, z, .25, ytopo=y + 3)
    for x, z in ((1.8, -6.0), (1.8, -2.0), (8.7, -6.8), (8.7, -1.2), (15.3, -6.8), (15.3, -1.2), (10.4, -11.0), (13.6, -11.0)):
        lanterna(x, z)
    for i in range(60):
        x = 5.5 + i * .34
        if not 19 < x < 24.5: moita(x, 4.6, r.uniform(.22, .36))
        if not 9 < x < 15: moita(x, -17.4, r.uniform(.22, .36))
