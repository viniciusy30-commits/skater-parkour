# -*- coding: utf-8 -*-
"""Peças básicas da casa de dois andares: planos de parede com vãos, janelas, portas, caixas com rotação."""
import math, numpy as np

# ---------- medidas da casa (interior) ----------
X0, X1, Z0, Z1 = -10.0, 6.0, -6.0, 8.0      # faces de dentro das paredes de fora
T = 0.30                                     # espessura das paredes de fora
XE0, XE1, ZE0, ZE1 = X0 - T, X1 + T, Z0 - T, Z1 + T
UP = 3.4                                     # piso do andar de cima
TETO0 = 3.1                                  # forro do térreo (embaixo da laje)
TETO1 = UP + 3.0                             # forro do andar de cima
PLACA = 6.5                                  # topo das paredes (onde assenta o telhado)
# escada: sobe de z=SZ0 (pé) até z=SZ1 (topo), encostada na parede leste
SX0, SX1, SZ0, SZ1 = 4.0, 6.0, -3.1, 2.0     # 17 degraus de 20 x 30 cm (medida das animações)
SN = 17
def escada_h(z): return UP * min(1.0, max(0.0, (z - SZ0) / (SZ1 - SZ0)))

BRANCO = 0xf3efe6; MARFIM = 0xe6dccb; CREME = 0xeadfcc

class Ctx: pass
C = Ctx()   # preenchido por iniciar()

def iniciar(G):
    C.G = G; C.R = G['R']; C.mul = G['mul']
    for k in ('mundo', 'par', 'bri', 'andar2', 'movel2', 'telhado', 'vidro'): setattr(C, k, G[k])
    C.col = []   # caixas de colisão (x0,x1,z0,z1,andar)
    C.camw = []  # sólidos que a câmera não atravessa (x0,x1,y0,y1,z0,z1)

def jc(c, a=.04): return C.mul(c, 1 + C.R.uniform(-a, a))
def mix(c1, c2, t):
    a = [(c1 >> 16 & 255), (c1 >> 8 & 255), (c1 & 255)]; b = [(c2 >> 16 & 255), (c2 >> 8 & 255), (c2 & 255)]
    r = [int(a[i] + (b[i] - a[i]) * t) for i in range(3)]

    return (r[0] << 16) | (r[1] << 8) | r[2]

def pt(eixo, s, y, c): return (s, y, c) if eixo == 'z' else (c, y, s)
def wq(m, eixo, c, s0, s1, y0, y1, col, e=0):
    m.quad(pt(eixo, s0, y0, c), pt(eixo, s1, y0, c), pt(eixo, s1, y1, c), pt(eixo, s0, y1, c), col, e)

def bx(m, x0, x1, y0, y1, z0, z1, c, e=0):
    m.caixa((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, c, e)

def colisao(x0, x1, z0, z1, andar=0):
    C.col.append((round(x0, 2), round(x1, 2), round(z0, 2), round(z1, 2), andar))

def faixa(m, eixo, c, a0, a1, y0, y1, cor, holes=(), h=None, sh=0., base=0., ps=None):
    """preenche um plano de parede (eixo 'z': plano z=c, a=x; eixo 'x': plano x=c, a=z) deixando os vãos livres.
    h: altura da tábua; sh: faixa de sombra no pé de cada tábua; ps: comprimento aleatório das peças."""
    R = C.R
    ys = {round(y0, 4), round(y1, 4)}
    if h:
        yy = base + math.floor((y0 - base) / h) * h
        while yy < y1:
            for e in (yy, yy + sh):
                if y0 < e < y1: ys.add(round(e, 4))
            yy += h
    for ho in holes:
        for e in (ho[2], ho[3]):
            if y0 < e < y1: ys.add(round(e, 4))
    ys = sorted(ys)
    for ya, yb in zip(ys, ys[1:]):
        if yb - ya < 1e-4: continue
        ym = (ya + yb) / 2
        k = math.floor((ym - base) / h) if h else 0
        som = bool(h and sh and (ym - base - k * h) < sh)

        livres = [(a0, a1)]
        for ho in holes:
            if ho[2] < ym < ho[3]:
                nv = []
                for (u, v) in livres:
                    if ho[1] <= u or ho[0] >= v: nv.append((u, v)); continue
                    if ho[0] > u: nv.append((u, ho[0]))
                    if ho[1] < v: nv.append((ho[1], v))
                livres = nv
        for (u, v) in livres:
            if v - u < 1e-4: continue
            cortes = [u]
            if ps:
                p = u
                while True:
                    p += R.uniform(*ps)
                    if p >= v - 0.3: break
                    cortes.append(p)
            cortes.append(v)
            for i, (s0, s1) in enumerate(zip(cortes, cortes[1:])):
                wq(m, eixo, c, s0, s1, ya, yb, cor(k, som, i))

def vao(m, eixo, ci, co, s0, s1, y0, y1, cor):
    """as quatro faces dentro da espessura da parede (batentes)"""
    for (a, b, d, e) in ((s0, s0, y0, y1), (s1, s1, y0, y1)):
        m.quad(pt(eixo, a, d, ci), pt(eixo, a, d, co), pt(eixo, a, e, co), pt(eixo, a, e, ci), cor)
    for y in (y0, y1):
        if y > 0.01: m.quad(pt(eixo, s0, y, ci), pt(eixo, s1, y, ci), pt(eixo, s1, y, co), pt(eixo, s0, y, co), cor)

def moldura(m, eixo, c, s0, s1, y0, y1, larg, prof, cor, lado):
    """guarnição em volta de um vão, no plano c, projetando para o lado (+1/-1) do plano"""
    cc = c + lado * prof / 2

    def b(sa, sb, ya, yb):
        if eixo == 'z': bx(m, sa, sb, ya, yb, cc - prof / 2, cc + prof / 2, cor)
        else: bx(m, cc - prof / 2, cc + prof / 2, ya, yb, sa, sb, cor)
    b(s0 - larg, s0, y0 - (larg if y0 > 0.01 else 0), y1 + larg); b(s1, s1 + larg, y0 - (larg if y0 > 0.01 else 0), y1 + larg)
    b(s0 - larg, s1 + larg, y1, y1 + larg)
    if y0 > 0.01: b(s0 - larg, s1 + larg, y0 - larg, y0)

def janela(m, mv, eixo, ci, co, s0, s1, y0, y1, lado_ext, cor_int=MARFIM, divis=(2, 3), persiana=None, cortina=None, fosca=False, banco=True):
    """janela completa: batentes, caixilho, vidro, guarnição de fora e de dentro, peitoril, persianas opcionais"""
    cm = (ci + co) / 2
    vao(m, eixo, ci, co, s0, s1, y0, y1, cor_int)
    # caixilho
    f = 0.06; pr = 0.08
    def cx(sa, sb, ya, yb):
        if eixo == 'z': bx(m, sa, sb, ya, yb, cm - pr / 2, cm + pr / 2, BRANCO)
        else: bx(m, cm - pr / 2, cm + pr / 2, ya, yb, sa, sb, BRANCO)
    cx(s0, s0 + f, y0, y1); cx(s1 - f, s1, y0, y1); cx(s0, s1, y0, y0 + f); cx(s0, s1, y1 - f, y1)
    nv, nh = divis
    for i in range(1, nv): sm = s0 + (s1 - s0) * i / nv; cx(sm - .022, sm + .022, y0, y1)
    for j in range(1, nh): ym = y0 + (y1 - y0) * j / nh; cx(s0, s1, ym - .022, ym + .022)
    # vidro
    cv = (0x6d7f96 if not fosca else 0xb8c4cc)
    mv.quad(pt(eixo, s0, y0, cm), pt(eixo, s1, y0, cm), pt(eixo, s1, y1, cm), pt(eixo, s0, y1, cm), cv)
    # guarnição de fora (mais larga) e de dentro
    moldura(m, eixo, co, s0, s1, y0, y1, .13, .05, BRANCO, lado_ext)
    moldura(m, eixo, ci, s0, s1, y0, y1, .09, .03, BRANCO, -lado_ext)
    if y0 > 0.01:
        # peitoril de fora
        cc = co + lado_ext * .11
        if eixo == 'z': bx(m, s0 - .17, s1 + .17, y0 - .2, y0 - .13, cc - .11, cc + .11, BRANCO)
        else: bx(m, cc - .11, cc + .11, y0 - .2, y0 - .13, s0 - .17, s1 + .17, BRANCO)
        if banco:

            cc = ci - lado_ext * .06
            if eixo == 'z': bx(m, s0 - .12, s1 + .12, y0 - .02, y0 + .02, cc - .06, cc + .06, BRANCO)
            else: bx(m, cc - .06, cc + .06, y0 - .02, y0 + .02, s0 - .12, s1 + .12, BRANCO)
    if persiana:
        w = (s1 - s0) / 2 - .02
        for lado in (-1, 1):
            sa = (s0 - .1 - w) if lado < 0 else (s1 + .1)
            cc = co + lado_ext * .045
            for k in range(int((y1 - y0 + .2) / .075)):
                yy = y0 - .1 + k * .075
                if eixo == 'z': bx(m, sa, sa + w, yy, yy + .055, cc - .02, cc + .02, jc(persiana, .03))
                else: bx(m, cc - .02, cc + .02, yy, yy + .055, sa, sa + w, jc(persiana, .03))
    if cortina:
        cc = ci - lado_ext * .1
        for lado in (-1, 1):
            sa = (s0 - .35) if lado < 0 else (s1 + .02)
            if eixo == 'z': bx(m, sa, sa + .33, y0 - .1, y1 + .22, cc - .05, cc + .05, jc(cortina, .05))
            else: bx(m, cc - .05, cc + .05, y0 - .1, y1 + .22, sa, sa + .33, jc(cortina, .05))
        if eixo == 'z': bx(m, s0 - .4, s1 + .4, y1 + .2, y1 + .24, cc - .06, cc + .06, 0x3a2a22)
        else: bx(m, cc - .06, cc + .06, y1 + .2, y1 + .24, s0 - .4, s1 + .4, 0x3a2a22)

def porta_vao(m, mv, eixo, ci, co, s0, s1, y1, lado_ext, cor_int=MARFIM, folhas=None, ext=True):
    """vão de porta (do chão até y1) com guarnição; folhas: cor para pôr uma porta de duas folhas de vidro"""
    vao(m, eixo, ci, co, s0, s1, 0, y1, cor_int)
    if ext: moldura(m, eixo, co, s0, s1, 0, y1, .14, .05, BRANCO, lado_ext)
    moldura(m, eixo, ci, s0, s1, 0, y1, .09, .03, BRANCO, -lado_ext)
