# -*- coding: utf-8 -*-
"""A casa americana de dois andares (formas, sem texturas): casca, pisos, telhado.  Chamada por gen_casa.py: lar.construir(globals())."""
import math, numpy as np
from lar_base import *
import lar_base as B

SID = 0xe6d7bc            # tábuas de fora (creme quente, como o chalé da referência)
PEDRA = 0xcbc2b0
SKIRT = 0.85
TELHA = [0x6a4a52, 0x75525a, 0x5f424c, 0x7d5a5e, 0x654650]
PORTA = 0x1f7a72

# ---------- tinta das paredes de dentro, por andar ----------
def tinta0(eixo, a):
    return MARFIM
def segs_int(nome):
    """trechos de cor da face de dentro de cada parede de fora: (a0, a1, cor, andar)"""
    return {
        'frente': [(XE0, XE1, 0xe8decd, 0)],
        'fundo':  [(XE0, -3.0, 0xc9d3c4, 0), (-3.0, XE1, 0xe8decd, 0)],
        'oeste':  [(Z0, 3.6, 0xe8decd, 0), (3.6, Z1, 0xc9d3c4, 0)],
        'leste':  [(Z0, Z1, 0xe8decd, 0)],
    }[nome]
def segs_int2(nome):
    return {
        'frente': [(XE0, 0.0, 0xb9c6d2, 1), (0.0, XE1, 0xd5e3e2, 1)],
        'fundo':  [(XE0, -0.5, 0x4d6c70, 1), (-0.5, XE1, 0xcbc4d6, 1)],
        'oeste':  [(Z0, 1.9, 0xb9c6d2, 1), (1.9, 4.0, 0xeadfcc, 1), (4.0, Z1, 0x4d6c70, 1)],
        'leste':  [(Z0, -1.9, 0xd5e3e2, 1), (-1.9, 4.0, 0xeadfcc, 1), (4.0, Z1, 0xcbc4d6, 1)],
    }[nome]


def rodape_teto(m, eixo, ci, a0, a1, y0, y1, lado_int, holes):
    """rodapé e sanca ao longo de uma parede (lado_int: para onde fica o quarto)"""
    cc = ci + lado_int * .02
    def seg(ya, yb, pr):
        livres = [(a0, a1)]
        if ya < 0.5 + y0:
            for ho in holes:
                if ho[2] <= y0 + .01:
                    nv = []
                    for (u, v) in livres:
                        if ho[1] <= u or ho[0] >= v: nv.append((u, v)); continue
                        if ho[0] > u: nv.append((u, ho[0]))
                        if ho[1] < v: nv.append((ho[1], v))
                    livres = nv
        for (u, v) in livres:
            if v - u < .05: continue
            cx = ci + lado_int * pr / 2
            if eixo == 'z': bx(m, u, v, ya, yb, cx - pr / 2, cx + pr / 2, BRANCO)
            else: bx(m, cx - pr / 2, cx + pr / 2, ya, yb, u, v, BRANCO)
    seg(y0, y0 + .16, .035)
    seg(y0 + .16, y0 + .185, .055)
    # sanca
    cx = ci + lado_int * .035
    if eixo == 'z': bx(m, a0, a1, y1 - .13, y1, cx - .035, cx + .035, BRANCO)
    else: bx(m, cx - .035, cx + .035, y1 - .13, y1, a0, a1, BRANCO)

# ---------- paredes de fora ----------
def parede_externa(nome, eixo, ci, co, a0, a1, lado, itens):
    """itens: ('j', s0,s1,y0,y1, kw) janelas; ('p', s0,s1,y1, kw) portas"""
    R = B.C.R; par = B.C.par; and2 = B.C.andar2; vid = B.C.vidro
    holes = []
    for it in itens:

        if it[0] == 'j': holes.append((it[1], it[2], it[3], it[4]))
        else: holes.append((it[1], it[2], 0.0, it[3]))
    def sid(k, som, i):
        base = SID if (k // 7) % 2 == 0 else mul_(SID, 1.0)
        c = jc(SID, .035)
        return mul_(c, .62) if som else c
    def mul_(c, f): return B.C.mul(c, f)
    # lado de fora
    for (ya, yb, m) in ((0, UP, par), (UP, PLACA, and2)):
        hl = [h for h in holes if h[3] > ya and h[2] < yb]
        faixa(m, eixo, co + lado * 0.0, a0, a1, max(ya, SKIRT), yb, sid, hl, h=.19, sh=.035, base=0.0, ps=(1.4, 3.2))
        # saia de pedra
        if ya == 0:
            def ped(k, som, i): return mul_(jc(PEDRA, .08), .6 if som else 1)
            faixa(m, eixo, co + lado * .05, a0, a1, 0, SKIRT, ped, [h for h in hl if h[2] < SKIRT], h=.28, sh=.03, ps=(.35, .85))
            cc = co + lado * .05
            if eixo == 'z': bx(m, a0 - .04, a1 + .04, SKIRT, SKIRT + .06, cc - .05 + (.0), cc + .05, BRANCO)
            else: bx(m, cc - .05, cc + .05, SKIRT, SKIRT + .06, a0 - .04, a1 + .04, BRANCO)
        # lado de dentro
        for (sa, sb, cor, andar) in (segs_int(nome) if ya == 0 else segs_int2(nome)):
            u = max(sa, a0); v = min(sb, a1)
            if v - u < 1e-3: continue
            faixa(m, eixo, ci, u, v, ya, yb, (lambda c_: (lambda k, s, i: c_))(cor), hl)
            hh = [(max(h[0], u), min(h[1], v), h[2], h[3]) for h in hl if h[1] > u and h[0] < v]
            rodape_teto(m, eixo, ci, u, v, ya if ya else 0, yb if ya == UP else TETO0, -lado, hh)
    # cinta entre andares (de fora)
    cc = co + lado * .03
    if eixo == 'z': bx(par, a0 - .06, a1 + .06, UP - .26, UP - .02, cc - .04, cc + .04, BRANCO)
    else: bx(par, cc - .04, cc + .04, UP - .26, UP - .02, a0 - .06, a1 + .06, BRANCO)
    # vãos
    for it in itens:
        if it[0] == 'j':

            _, s0, s1, y0, y1, kw = it
            m = par if y1 <= UP else and2
            janela(m, vid, eixo, ci, co, s0, s1, y0, y1, lado, **kw)
        else:
            _, s0, s1, y1, kw = it
            m = par if y1 <= UP else and2
            porta_vao(m, vid, eixo, ci, co, s0, s1, y1, lado, **kw)

def casca_externa():
    par = B.C.par; and2 = B.C.andar2
    NAVY = 0x2b3a55
    # frente (z=-6): térreo e andar de cima
    parede_externa('frente', 'z', Z0, ZE0, XE0, XE1, -1, [
        ('j', -5.6, -3.4, 0.95, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('p', -1.15, 1.15, 2.55, dict()),
        ('j', -2.15, -1.55, 0.45, 2.5, dict(divis=(1, 4), banco=False)),
        ('j', 1.55, 2.15, 0.45, 2.5, dict(divis=(1, 4), banco=False)),
        ('j', 3.4, 5.6, 0.95, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('j', -8.9, -6.9, 0.95, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('p', -6.4, -3.6, 5.95, dict()),
        ('j', -9.3, -7.3, 4.5, 5.85, dict(persiana=NAVY, cortina=0xcfd6dc)),
        ('j', -2.5, -0.9, 4.5, 5.85, dict(persiana=NAVY, cortina=0xcfd6dc)),
        ('j', 2.3, 3.9, 4.5, 5.85, dict(persiana=NAVY, cortina=0xcfd6dc)),
    ])
    # fundos (z=8)
    parede_externa('fundo', 'z', Z1, ZE1, XE0, XE1, +1, [
        ('j', -8.6, -5.2, 1.15, 2.45, dict(persiana=NAVY)),
        ('j', -3.9, -2.5, 1.15, 2.45, dict(persiana=NAVY)),
        ('j', 0.4, 4.4, 0.55, 2.75, dict(divis=(3, 3), cortina=0xd9c7a0)),
        ('j', -8.8, -5.4, 4.5, 5.85, dict(persiana=NAVY, cortina=0x7e9c9f)),
        ('j', -4.0, -1.8, 4.5, 5.85, dict(persiana=NAVY, cortina=0x7e9c9f)),
        ('j', 0.8, 4.0, 4.5, 5.85, dict(persiana=NAVY, cortina=0xb7b0c9)),
    ])

    # oeste (x=-10): eixo 'x', a = z
    parede_externa('oeste', 'x', X0, XE0, Z0, Z1, -1, [
        ('j', -4.8, -2.4, 0.95, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('j', 1.2, 3.8, 0.95, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('j', 5.2, 6.8, 1.15, 2.45, dict(persiana=NAVY)),
        ('j', -3.4, -1.2, 4.5, 5.85, dict(persiana=NAVY, cortina=0xcfd6dc)),
        ('j', 2.6, 3.3, 4.3, 5.85, dict(divis=(1, 3))),
        ('j', 5.0, 7.0, 4.5, 5.85, dict(persiana=NAVY, cortina=0x7e9c9f)),
    ])
    # leste (x=6)
    parede_externa('leste', 'x', X1, XE1, Z0, Z1, +1, [
        ('j', -4.6, -3.2, 1.0, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('j', 4.6, 6.6, 1.0, 2.45, dict(persiana=NAVY, cortina=0xb88a8a)),
        ('j', 4.6, 6.6, 4.5, 5.85, dict(persiana=NAVY, cortina=0xb7b0c9)),
        ('j', -4.6, -3.2, 4.5, 5.85, dict(persiana=NAVY, cortina=0xcfd6dc)),
    ])
    # quinas
    for x in (XE0, XE1):
        for z in (ZE0, ZE1):
            sx = -1 if x < 0 else 1; sz = -1 if z < 0 else 1
            bx(par, x - .09 + (0 if sx < 0 else -.0), x + .09, 0, UP, z - .09, z + .09, BRANCO)
            bx(and2, x - .09, x + .09, UP, PLACA, z - .09, z + .09, BRANCO)

# ---------- pisos e forros ----------
def tabuas(m, x0, x1, z0, z1, y, larg, cores, comp=(1.2, 2.6), dire='x', base=0x3a2418, gap=.0):
    R = B.C.R
    if dire == 'x':
        bx(m, x0, x1, y - .05, y - .026, z0, z1, base)
        z = z0
        while z < z1 - 1e-3:
            h = min(larg, z1 - z); x = x0 + (R.uniform(0, comp[1]) if True else 0) * (-1) if False else x0

            x = x0; c = R.uniform(*comp) * R.uniform(.35, 1)
            while x < x1 - 1e-3:
                c = min(c, x1 - x)
                m.quad((x + gap, y, z + h - gap), (x + c - gap, y, z + h - gap), (x + c - gap, y, z + gap), (x + gap, y, z + gap), jc(R.choice(cores), .075))
                x += c; c = R.uniform(*comp)
            z += h
    else:
        bx(m, x0, x1, y - .05, y - .026, z0, z1, base)
        x = x0
        while x < x1 - 1e-3:
            w = min(larg, x1 - x); z = z0; c = R.uniform(*comp) * R.uniform(.35, 1)
            while z < z1 - 1e-3:
                c = min(c, z1 - z)
                m.quad((x + gap, y, z + c - gap), (x + w - gap, y, z + c - gap), (x + w - gap, y, z + gap), (x + gap, y, z + gap), jc(R.choice(cores), .075))
                z += c; c = R.uniform(*comp)
            x += w

def ladrilho(m, x0, x1, z0, z1, y, lado, c1, c2, rejunte=0x6a645e):
    # O rejunte fica bem abaixo das placas (2 mm ainda piscava de longe); antes a tampa do bx e cada placa
    # ocupavam exatamente y, causando z-fighting em toda a área ladrilhada.
    bx(m, x0, x1, y - .034, y - .024, z0, z1, rejunte)
    i = 0; x = x0
    while x < x1 - 1e-3:
        w = min(lado, x1 - x); j = 0; z = z0
        while z < z1 - 1e-3:
            d = min(lado, z1 - z)
            m.quad((x + .005, y, z + d - .005), (x + w - .005, y, z + d - .005), (x + w - .005, y, z + .005), (x + .005, y, z + .005), jc(c1 if (i + j) % 2 == 0 else c2, .02))
            z += d; j += 1
        x += w; i += 1

def tapete(m, x, z, sx, sz, c1, c2, y=0.0, borda=.28, franja=True, anti_zfight=False):
    """Tapete. anti_zfight é reservado às peças interiores sobre o piso."""
    if anti_zfight:
        # Uma única caixa forma a base; motivos são faces superiores elevadas,
        # evitando interfaces coincidentes entre caixas e com o piso estrutural.
        y0 = y + .006
        bx(m, x - sx / 2, x + sx / 2, y0, y0 + .012, z - sz / 2, z + sz / 2, c1)
        def topo(x0, x1, z0, z1, yy, cor):
            m.quad((x0, yy, z1), (x1, yy, z1), (x1, yy, z0), (x0, yy, z0), cor)
        topo(x - sx / 2 + borda * .5, x + sx / 2 - borda * .5,
             z - sz / 2 + borda * .5, z + sz / 2 - borda * .5, y0 + .016, c2)
        topo(x - sx / 2 + borda, x + sx / 2 - borda,
             z - sz / 2 + borda, z + sz / 2 - borda, y0 + .020, mix(c1, c2, .45))
        if franja:
            for side in (-1, 1):
                for k in range(int(sz / .12)):
                    zz = z - sz / 2 + .06 + k * .12
                    bx(m, x + side * (sx / 2 + .06) - .06, x + side * (sx / 2 + .06) + .06,
                       y0, y0 + .006, zz - .02, zz + .02, c2)
        return
    # Mantém intacto o tapete de varanda/exterior.
    bx(m, x - sx / 2, x + sx / 2, y, y + .012, z - sz / 2, z + sz / 2, c1)
    bx(m, x - sx / 2 + borda * .5, x + sx / 2 - borda * .5, y + .012, y + .016,
       z - sz / 2 + borda * .5, z + sz / 2 - borda * .5, c2)
    bx(m, x - sx / 2 + borda, x + sx / 2 - borda, y + .016, y + .02,
       z - sz / 2 + borda, z + sz / 2 - borda, mix(c1, c2, .45))
    if franja:
        for side in (-1, 1):
            for k in range(int(sz / .12)):
                zz = z - sz / 2 + .06 + k * .12
                bx(m, x + side * (sx / 2 + .06) - .06, x + side * (sx / 2 + .06) + .06,
                   y, y + .006, zz - .02, zz + .02, c2)

def pisos_forros():
    R = B.C.R; mundo = B.C.mundo; and2 = B.C.andar2; mul = B.C.mul
    OAK = [0xb48a5a, 0xbc9262, 0xa98050, 0xb28758]
    # térreo
    tabuas(mundo, X0, -3.0, Z0, -3.9, 0.0, .2, OAK)
    ladrilho(mundo, -3.0, 3.0, Z0, -3.9, 0.0, .5, 0x4a4a52, 0x5c5c64)
    tabuas(mundo, 3.0, X1, Z0, -3.9, 0.0, .2, OAK)
    tabuas(mundo, X0, X1, -3.9, 3.6, 0.0, .2, OAK)
    ladrilho(mundo, X0, -3.0, 3.6, Z1, 0.0, .6, 0xd8d2c6, 0xb9b2a4)
    tabuas(mundo, -3.0, X1, 3.6, Z1, 0.0, .2, OAK)
    # varanda de baixo (deck)
    tabuas(mundo, XE0, XE1, -10.0, ZE0, 0.0, .16, [0x8a6a4c, 0x7e6044, 0x927254], comp=(1.5, 3.0), base=0x2c1c12)
    # forro do térreo (com abertura da escada)
    def forro(x0, x1, z0, z1):
        and2.quad((x0, TETO0, z1), (x1, TETO0, z1), (x1, TETO0, z0), (x0, TETO0, z0), 0xf1ece2)
    forro(X0, SX0 - .1, Z0, Z1); forro(SX0 - .1, X1, Z0, -1.9); forro(SX0 - .1, X1, 2.0, Z1)
    # forro azul-claro da varanda
    for i in range(int(16.6 / .14)):
        x = XE0 + i * .14
        and2.quad((x + .004, TETO0, -10.0), (x + .136, TETO0, -10.0), (x + .136, TETO0, ZE0), (x + .004, TETO0, ZE0), jc(0x9ec3d6, .03))
    # vigas aparentes na sala
    for z in (-1.4, 3.6):
        bx(and2, X0, SX0 - .1, TETO0 - .22, TETO0, z - .15, z + .15, 0x5b3d2b)
    # piso do andar de cima: abertura da escada
    OA2 = [0xb89060, 0xc09a68, 0xaf8556]

    # quarto (carpete)
    bx(and2, X0, 0.1, UP - .03, UP - .008, Z0, 1.9, 0x8a8074)
    and2.quad((X0, UP, 1.9), (0.1, UP, 1.9), (0.1, UP, Z0), (X0, UP, Z0), 0xb9aea0)
    # banheiro e closet
    ladrilho(and2, 0.1, X1, Z0, -2.1, UP, .45, 0xe0e4e4, 0xc2cacb)
    bx(and2, 0.1, SX0 - .2, UP - .03, UP - .008, -1.9, 1.9, 0x8a8074)
    and2.quad((0.1, UP, 1.9), (SX0 - .2, UP, 1.9), (SX0 - .2, UP, -1.9), (0.1, UP, -1.9), 0xb9aea0)
    # corredor
    tabuas(and2, X0, X1, 1.9, 4.0, UP, .18, OA2)
    # escritório e quarto de hóspedes
    tabuas(and2, X0, -0.5, 4.0, Z1, UP, .18, [0x6e4a33, 0x76503a, 0x684630])
    tabuas(and2, -0.5, X1, 4.0, Z1, UP, .18, OA2)
    # faixa sob as paredes de partição e sobre a abertura da escada
    and2.quad((SX0 - .2, UP, 1.9), (SX0, UP, 1.9), (SX0, UP, -1.9), (SX0 - .2, UP, -1.9), 0x6b4a35)
    # varanda de cima
    tabuas(and2, XE0, XE1, -10.0, ZE0, UP, .16, [0x9b8468, 0x8f785d, 0xa48c70], comp=(1.5, 3.0), base=0x2c1c12)
    # forro do andar de cima
    B.C.telhado.quad((X0, TETO1, Z1), (X1, TETO1, Z1), (X1, TETO1, Z0), (X0, TETO1, Z0), 0xf1ece2)   # o forro de cima vai junto com o telhado (some quando a câmera sobe acima dele)
    # borda da laje (aparece na abertura da escada)
    for (a, b) in (((SX0 - .1, -1.9), (X1, -1.9)), ((SX0 - .1, 2.0), (X1, 2.0))):
        and2.quad((a[0], TETO0, a[1]), (b[0], TETO0, b[1]), (b[0], UP, b[1]), (a[0], UP, a[1]), 0xeadfcc)
    and2.quad((SX0 - .1, TETO0, -1.9), (SX0 - .1, TETO0, 2.0), (SX0 - .1, UP, 2.0), (SX0 - .1, UP, -1.9), 0xeadfcc)
    # laje da varanda de cima: espessura visível (borda)
    bx(and2, XE0, XE1, TETO0 - .02, UP, -10.0 - .05, -10.0, 0xf3efe6)

# ---------- telhado ----------
def telhado_():
    R = B.C.R; tel = B.C.telhado; and2 = B.C.andar2; mul = B.C.mul
    ZC = (ZE0 + ZE1) / 2; HS = (ZE1 - ZE0) / 2
    PITCH = .5            # tangente
    OV = .95; RK = .5
    xa, xb = XE0 - RK, XE1 + RK
    def ycum(z): return PLACA + (HS - abs(z - ZC)) * PITCH
    zf, zb = ZE0 - OV, ZE1 + OV

    cs = math.cos(math.atan(PITCH))
    for lado in (-1, 1):
        zbeira = zf if lado < 0 else zb
        zr = ZC
        L = abs(zbeira - zr)
        rows = int(L / cs / .24)
        zs = [zbeira + (zr - zbeira) * i / rows for i in range(rows + 1)]
        for r in range(rows):
            za, zb_ = zs[r], zs[r + 1]; ya, yb = ycum(za), ycum(zb_)
            x = xa; off = (r % 2) * .22
            cortes = [xa]
            p = xa + .24 + off
            while p < xb - .2: cortes.append(p); p += R.uniform(.38, .5)
            cortes.append(xb)
            for (u, v) in zip(cortes, cortes[1:]):
                c = jc(R.choice(TELHA), .05)
                tel.quad((u, ya, za), (v, ya, za), (v, yb, zb_), (u, yb, zb_), c)
            # sombra no pé de cada fileira
            tel.quad((xa, ya + .003, za), (xb, ya + .003, za), (xb, ya + .0 + .035 * PITCH + .003, za + lado * .035), (xa, ya + .0 + .035 * PITCH + .003, za + lado * .035), 0x1d1816)
        # sub-beiral
        zin = ZE0 if lado < 0 else ZE1
        tel.quad((xa, ycum(zbeira) - .16, zbeira), (xb, ycum(zbeira) - .16, zbeira), (xb, ycum(zin) - .16, zin), (xa, ycum(zin) - .16, zin), 0xe9e2d6)
        # fascia e calha
        bx(tel, xa, xb, ycum(zbeira) - .24, ycum(zbeira) + .03, zbeira - .04 * (-lado) - .02, zbeira + .02 * (-lado) + .02, BRANCO)
        bx(tel, xa, xb, ycum(zbeira) - .04, ycum(zbeira) + .08, zbeira - .08 * (1 if lado > 0 else -1), zbeira, 0x2f2b2a)
    # cumeeira
    bx(tel, xa - .05, xb + .05, ycum(ZC) - .02, ycum(ZC) + .18, ZC - .22, ZC + .22, 0x3a3331)
    # empenas (triângulos de tábua) nas duas pontas
    for x, lado in ((XE0, -1), (XE1, 1)):
        ymax = ycum(ZC)
        alt = ymax - PLACA
        n = int(alt / .19) + 1

        for k in range(n):
            ya = PLACA + k * .19; yb = min(ya + .19, ymax)
            fa = 1 - (ya - PLACA) / alt; fb = 1 - (yb - PLACA) / alt
            za, zb2 = ZC - HS * fa, ZC + HS * fa
            za2, zb3 = ZC - HS * fb, ZC + HS * fb
            c = jc(SID, .035)
            for (p0, p1, q0, q1) in ((za, ZC, za2, ZC), (ZC, zb2, ZC, zb3)):
                and2.quad((x, ya + .035, p0), (x, ya + .035, p1), (x, yb, q1), (x, yb, q0), c)
        # empena: guarnição inclinada
        for s in (-1, 1):
            bx2 = x + lado * .02
            a = (bx2, PLACA, ZC + s * HS); b = (bx2, ymax, ZC)
        # rodapé da empena + bolacha de ventilação
        cx = x + lado * .03
        bx(and2, cx - .03, cx + .03, PLACA - .02, PLACA + .12, ZE0, ZE1, BRANCO)
        for s in (-1, 1):
            n = int(HS / .5)
            for k in range(n):
                zz = ZC + s * (HS * k / n); zz2 = ZC + s * (HS * (k + 1) / n)
                tel.quad((cx, PLACA + .06 + (HS - abs(zz - ZC)) * PITCH - .0, zz), (cx, PLACA + .06 + (HS - abs(zz - ZC)) * PITCH + .13, zz),
                         (cx, PLACA + .06 + (HS - abs(zz2 - ZC)) * PITCH + .13, zz2), (cx, PLACA + .06 + (HS - abs(zz2 - ZC)) * PITCH, zz2), BRANCO)
        # janela redonda de sótão
        yv = PLACA + 1.5
        for k in range(14):
            a0 = k * 2 * math.pi / 14; a1 = (k + 1) * 2 * math.pi / 14
            r0 = .42; r1 = .31
            and2.quad((cx, yv + math.sin(a0) * r0, ZC + math.cos(a0) * r0), (cx, yv + math.sin(a1) * r0, ZC + math.cos(a1) * r0),
                      (cx, yv + math.sin(a1) * r1, ZC + math.cos(a1) * r1), (cx, yv + math.sin(a0) * r1, ZC + math.cos(a0) * r1), BRANCO)
            B.C.vidro.vert((cx + lado * .005, yv, ZC), 0x56677d, 0); B.C.vidro.vert((cx + lado * .005, yv + math.sin(a0) * r1, ZC + math.cos(a0) * r1), 0x56677d, 0); B.C.vidro.vert((cx + lado * .005, yv + math.sin(a1) * r1, ZC + math.cos(a1) * r1), 0x56677d, 0)
    # beirais de lado (rake): tábua branca acompanhando a água do telhado
    for x in (xa, xb):
        for lado in (-1, 1):

            zbeira = zf if lado < 0 else zb
            a = (x, ycum(zbeira) - .2, zbeira); b = (x, ycum(ZC) + .0, ZC)
            tel.quad((x - .04, a[1], a[2]), (x + .04, a[1], a[2]), (x + .04, b[1] + .02, b[2]), (x - .04, b[1] + .02, b[2]), BRANCO)
    return ycum

def chamine(ycum):
    R = B.C.R; tel = B.C.telhado; mundo = B.C.mundo; par = B.C.par; and2 = B.C.andar2
    x0, x1, z0, z1 = XE1, XE1 + 1.35, 1.2, 3.4
    ytop = ycum((ZE0 + ZE1) / 2) + 1.3
    def pedras(m, y0, y1):
        # quatro faces em fiadas de pedra
        for (eixo, c, a0, a1) in (('x', x1, z0, z1), ('z', z0, x0, x1), ('z', z1, x0, x1)):
            faixa(m, eixo, c, a0, a1, y0, y1, lambda k, s, i: B.C.mul(jc(0xd1c8b6, .06), .6 if s else 1), (), h=.3, sh=.03, ps=(.4, .9))
    pedras(par, 0, UP); pedras(and2, UP, PLACA); pedras(tel, PLACA, ytop)
    # base mais larga e capelo
    bx(tel, x0 - .0, x1 + .12, ytop, ytop + .14, z0 - .12, z1 + .12, 0x6d675f)
    bx(tel, x0 + .25, x1 - .1, ytop + .14, ytop + .6, z0 + .35, z1 - .35, 0x7a7168)
    for z in (z0 + .55, z1 - .55):
        B.C.mundo  # (sem uso)
        B.C.telhado.caixa(x0 + .75, ytop + .8, z, .3, .5, .3, 0x4a3f3a)
    # beirada onde a chaminé encontra o terreno
    bx(par, x0, x1 + .12, 0, .22, z0 - .12, z1 + .12, 0x7a7168)

def fachada():
    """frente identificável: frontão sobre a entrada, lanternas, floreiras e dormers simétricos"""
    par = B.C.par; and2 = B.C.andar2; tel = B.C.telhado; vid = B.C.vidro
    # frontão triangular sobre a porta, na borda da varanda
    for (x0, x1) in ((-2.3, 0.0), (0.0, 2.3)):
        and2.tri((x0, TETO0 + .1, -10.15), (x1, TETO0 + .1, -10.15), (0.0, TETO0 + 1.25, -10.15), SID)
    bx(and2, -2.45, 2.45, TETO0 - .02, TETO0 + .14, -10.3, -9.95, BRANCO)
    # lanternas acesas dos dois lados da porta
    for sx in (-1.65, 1.65):
        bx(par, sx - .11, sx + .11, 2.15, 2.55, ZE0 - .22, ZE0 - .02, 0x3a3230)
        par.caixa(sx, 2.35, ZE0 - .12, .15, .3, .15, 0xffd890, .92)
    # floreiras sob as janelas da frente (térreo e andar de cima)
    for (x0, x1, y) in ((-5.6, -3.4, .95), (3.4, 5.6, .95), (-8.9, -6.9, .95), (-2.5, -0.9, 4.5), (2.3, 3.9, 4.5)):
        m = par if y < UP else and2
        bx(m, x0 - .05, x1 + .05, y - .34, y - .06, ZE0 - .34, ZE0 - .02, 0x7a5238)
        x = x0 + .18
        while x < x1:
            m.bola(x, y - .02, ZE0 - .18, .15, B.C.R.choice([0x3f8a44, 0xf8a8c8, 0xff90c8, 0xc8a8f0]), .12, 6, 4, .7)
            x += .34
    # dormers simétricos na água da frente do telhado
    ZC = (ZE0 + ZE1) / 2; HS = (ZE1 - ZE0) / 2
    def ycum(z): return PLACA + (HS - abs(z - ZC)) * .5
    for cx in (-4.5, 4.5):
        zf, zb = -5.6, -2.6
        yf = ycum(zf)
        bx(and2, cx - .85, cx + .85, yf - .7, yf + 1.25, zf, zb, SID)
        bx(and2, cx - .55, cx + .55, yf - .05, yf + 1.0, zf - .06, zf, BRANCO)
        vid.quad((cx - .45, yf + .05, zf - .07), (cx + .45, yf + .05, zf - .07),
                 (cx + .45, yf + .9, zf - .07), (cx - .45, yf + .9, zf - .07), 0xffd890, .75)
        for sx in (-1, 1):
            tel.tri((cx + sx * 1.0, yf + 1.25, zf - .25), (cx, yf + 1.95, zf - .25), (cx, yf + 1.95, zb + .3), TELHA[0])
            tel.tri((cx + sx * 1.0, yf + 1.25, zf - .25), (cx, yf + 1.95, zb + .3), (cx + sx * 1.0, yf + 1.25, zb + .3), TELHA[1])
        and2.tri((cx - .85, yf + 1.25, zf - .02), (cx + .85, yf + 1.25, zf - .02), (cx, yf + 1.88, zf - .02), SID)


def construir(G):
    iniciar(G)
    casca_externa()
    pisos_forros()
    yc = telhado_()
    chamine(yc)
    fachada()
    import lar_interior as LI
    LI.tudo()
