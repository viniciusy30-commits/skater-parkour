# -*- coding: utf-8 -*-
"""Interior da casa de dois andares: paredes de divisão do andar de cima, portas, escada, varanda de baixo e sacada de cima."""
import math
from lar_base import *
import lar_base as B
from lar_moveis import *
import lar_moveis as MV

DH = 2.15                 # altura das portas internas
WOOD = 0x6b4a35
OAK = [0xb48a5a, 0xbc9262, 0xa98050, 0xb28758]


# ---------------------------------------------------------------- portas e batentes
def batente(m, eixo, c, s0, s1, yb, yt, lado, larg=.09, prof=.025, cor=BRANCO):
    """guarnição de uma porta, no plano c, saindo para o lado (+1/-1)"""
    cc = c + lado * prof / 2

    def b(sa, sb, ya, yb_):
        if eixo == 'z': bx(B.C.andar2 if yb >= UP - .01 else B.C.par, sa, sb, ya, yb_, cc - prof / 2, cc + prof / 2, cor)
        else: bx(B.C.andar2 if yb >= UP - .01 else B.C.par, cc - prof / 2, cc + prof / 2, ya, yb_, sa, sb, cor)
    b(s0 - larg, s0, yb, yt + larg); b(s1, s1 + larg, yb, yt + larg); b(s0 - larg, s1 + larg, yt, yt + larg)


def folha(m, eixo, c, s_dobradica, s_outra, yb, yt, lado, ang=1.45, cor=BRANCO, vidro=False, esp=.045):
    """folha de porta aberta: gira em torno da dobradiça para o lado (+1/-1) do plano"""
    w = abs(s_outra - s_dobradica); h = yt - yb
    sg = 1 if s_outra > s_dobradica else -1
    if eixo == 'z':
        hx, hz = s_dobradica, c
        dx, dz = sg * math.cos(ang), lado * math.sin(ang)
    else:
        hx, hz = c, s_dobradica
        dx, dz = lado * math.sin(ang), sg * math.cos(ang)
    a = math.atan2(dz, dx)
    cx, cz = hx + dx * w / 2, hz + dz * w / 2
    if not vidro:
        m.caixa(cx, yb + h / 2, cz, w, h, esp, cor, 0, a)
        # almofadas
        for (u0, u1, v0, v1) in ((.12, .88, .06, .46), (.12, .88, .54, .94)):
            for lado2 in (-1, 1):
                px = hx + dx * w * (u0 + u1) / 2 + (-dz) * lado2 * (esp / 2 + .006)
                pz = hz + dz * w * (u0 + u1) / 2 + dx * lado2 * (esp / 2 + .006)
                m.caixa(px, yb + h * (v0 + v1) / 2, pz, w * (u1 - u0), h * (v1 - v0), .012, mix(cor, 0, .06), 0, a)
    else:
        f = .07
        for (u0, u1, v0, v1) in ((0, f / w, 0, 1), (1 - f / w, 1, 0, 1), (0, 1, 0, f / h), (0, 1, 1 - f / h, 1), (0, 1, .5 - .01, .5 + .01)):
            px = hx + dx * w * (u0 + u1) / 2; pz = hz + dz * w * (u0 + u1) / 2
            m.caixa(px, yb + h * (v0 + v1) / 2, pz, max(.02, w * (u1 - u0)), max(.02, h * (v1 - v0)), esp, cor, 0, a)
        px = hx + dx * w / 2; pz = hz + dz * w / 2
        B.C.vidro.caixa(px, yb + h / 2, pz, w - .1, h - .12, .01, 0x8fa8c0, 0, a)
    # maçaneta
    kx = hx + dx * w * .9; kz = hz + dz * w * .9
    m.caixa(kx + (-dz) * (esp / 2 + .03), yb + h * .44, kz + dx * (esp / 2 + .03), .06, .035, .035, 0xd8b868, 0, a)
    m.caixa(kx - (-dz) * (esp / 2 + .03), yb + h * .44, kz - dx * (esp / 2 + .03), .06, .035, .035, 0xd8b868, 0, a)


def rodape_face(m, eixo, c, lado, a0, a1, y0, y1, portas, cor=BRANCO):
    """rodapé e sanca numa face de parede (lado: para onde fica o ambiente)"""
    cx = c + lado * .0175
    livres = [(a0, a1)]
    for (s0, s1, sw) in portas:
        nv = []
        for (u, v) in livres:
            if s1 + .09 <= u or s0 - .09 >= v: nv.append((u, v)); continue
            if s0 - .09 > u: nv.append((u, s0 - .09))
            if s1 + .09 < v: nv.append((s1 + .09, v))
        livres = nv
    for (u, v) in livres:
        if v - u < .05: continue
        if eixo == 'z': bx(m, u, v, y0, y0 + .15, cx - .0175, cx + .0175, cor)
        else: bx(m, cx - .0175, cx + .0175, y0, y0 + .15, u, v, cor)
    if eixo == 'z': bx(m, a0, a1, y1 - .12, y1, cx - .0175, cx + .0175, cor)
    else: bx(m, cx - .0175, cx + .0175, y1 - .12, y1, a0, a1, cor)


def parede_int(m, eixo, c, a0, a1, y0, y1, esp, corA, corB, portas=(), capas=(True, True), col=True, andar=1, rodapes=(True, True)):
    """parede de divisão. eixo 'z': plano z=c, a=x.  A é o lado de menor coordenada. portas: (s0, s1, lado_da_folha)"""
    cA, cB = c - esp / 2, c + esp / 2
    holes = [(s0, s1, y0, y0 + DH) for (s0, s1, sw) in portas]
    faixa(m, eixo, cA, a0, a1, y0, y1, lambda k, s, i: corA, holes)
    faixa(m, eixo, cB, a0, a1, y0, y1, lambda k, s, i: corB, holes)
    # batentes dentro do vão
    for (s0, s1, sw) in portas:
        for s in (s0, s1):
            m.quad(pt(eixo, s, y0, cA), pt(eixo, s, y0, cB), pt(eixo, s, y0 + DH, cB), pt(eixo, s, y0 + DH, cA), mix(BRANCO, 0, .04))
        m.quad(pt(eixo, s0, y0 + DH, cA), pt(eixo, s1, y0 + DH, cA), pt(eixo, s1, y0 + DH, cB), pt(eixo, s0, y0 + DH, cB), mix(BRANCO, 0, .04))
        batente(m, eixo, cA, s0, s1, y0, y0 + DH, -1)
        batente(m, eixo, cB, s0, s1, y0, y0 + DH, +1)
        hd = s0 if sw >= 0 else s1       # dobradiça
        ot = s1 if sw >= 0 else s0
        folha(m, eixo, cB + .0 if True else cA, hd, ot, y0 + .01, y0 + DH - .02, +1, ang=1.5)
    # pontas
    if capas[0]: m.quad(pt(eixo, a0, y0, cA), pt(eixo, a0, y0, cB), pt(eixo, a0, y1, cB), pt(eixo, a0, y1, cA), mix(corA, corB, .5))
    if capas[1]: m.quad(pt(eixo, a1, y0, cA), pt(eixo, a1, y0, cB), pt(eixo, a1, y1, cB), pt(eixo, a1, y1, cA), mix(corA, corB, .5))
    if rodapes[0]: rodape_face(m, eixo, cA, -1, a0, a1, y0, y1, portas)
    if rodapes[1]: rodape_face(m, eixo, cB, +1, a0, a1, y0, y1, portas)
    # câmera: trechos entre as portas e a verga sobre cada porta
    segs_c = [(a0, a1)]
    for (s0, s1, sw) in portas:
        nv = []
        for (u, v) in segs_c:
            if s1 <= u or s0 >= v: nv.append((u, v)); continue
            if s0 > u: nv.append((u, s0))
            if s1 < v: nv.append((s1, v))
        segs_c = nv
    def _cw(u, v, ya, yb):
        if eixo == 'z': B.C.camw.append((u, v, ya, yb, cA, cB))
        else: B.C.camw.append((cA, cB, ya, yb, u, v))
    for (u, v) in segs_c: _cw(u, v, y0, y1)
    for (s0, s1, sw) in portas: _cw(s0, s1, y0 + DH, y1)
    if col:
        # colisão: um bloco por trecho entre portas
        segs = [(a0, a1)]
        for (s0, s1, sw) in portas:
            nv = []
            for (u, v) in segs:
                if s1 <= u or s0 >= v: nv.append((u, v)); continue
                if s0 > u: nv.append((u, s0))
                if s1 < v: nv.append((s1, v))
            segs = nv
        for (u, v) in segs:
            if eixo == 'z': colisao(u, v, cA, cB, andar)
            else: colisao(cA, cB, u, v, andar)


# ---------------------------------------------------------------- paredes do andar de cima
def paredes_andar2():
    m = B.C.andar2
    y0, y1 = UP, TETO1
    AZ = 0xb9c6d2; BAN = 0xd5e3e2; COR = 0xeadfcc; ESC = 0x4d6c70; HOS = 0xcbc4d6
    # quarto x corredor (z = 1.9), de X0 até a parede do closet
    parede_int(m, 'z', 1.9, X0, 3.9, y0, y1, .12, AZ, COR, portas=[(-2.5, -1.6, +1)], capas=(False, True))
    # quarto | banheiro (x = 0.1)
    parede_int(m, 'x', 0.1, Z0, -2.0, y0, y1, .12, AZ, BAN, portas=[(-4.7, -3.8, -1)], capas=(False, False))
    # quarto | closet (x = 0.1)
    parede_int(m, 'x', 0.1, -2.0, 1.9, y0, y1, .12, AZ, COR, portas=[(0.2, 1.1, +1)], capas=(False, False))
    # banheiro | closet e escada (z = -2.0)
    parede_int(m, 'z', -2.0, 0.1, X1, y0, y1, .2, BAN, COR, capas=(False, False))
    # closet | vazio da escada (x = 3.9)
    parede_int(m, 'x', 3.9, -2.0, 1.9, y0, y1, .2, COR, COR, capas=(False, True))
    # corredor | escritório e hóspedes (z = 4.0)
    parede_int(m, 'z', 4.0, X0, -0.5, y0, y1, .12, COR, ESC, portas=[(-4.1, -3.2, -1)], capas=(False, False))
    parede_int(m, 'z', 4.0, -0.5, X1, y0, y1, .12, COR, HOS, portas=[(2.6, 3.5, +1)], capas=(False, False))
    # escritório | hóspedes (x = -0.5)
    parede_int(m, 'x', -0.5, 4.0, Z1, y0, y1, .12, ESC, HOS, capas=(False, False))


# ---------------------------------------------------------------- escada
def escada():
    m = B.C.mundo; viga = B.C.G['viga']; R = B.C.R
    run = (SZ1 - SZ0) / SN; rise = UP / SN
    for i in range(SN):
        z0 = SZ0 + i * run; z1 = z0 + run; top = (i + .5) * rise
        bx(m, SX0, SX1, 0, top - .045, z0, z1, 0xeee6d6)
        B.C.camw.append((SX0, SX1, 0, top, z0, z1))
        bx(m, SX0, SX1, top - .045, top, z0 - .035, z1, jc(OAK[i % 4], .03))
        bx(m, 4.55, 5.45, top, top + .012, z0 - .02, z1, 0x7a2f3a)      # tapete de escada
        if i % 1 == 0:
            bx(m, 4.55, 5.45, top - rise + .01, top, z0 - .035, z0 - .02, 0x6a2631)
    # faixa lateral (cortina) escura embaixo, para fechar o vão sob a escada
    viga(m, (SX0 - .02, .12, SZ0), (SX0 - .02, UP - .05, SZ1), .05, .24, WOOD)
    # balaústres e corrimão do lado do salão (x = 4.1)
    rise_ = rise
    z0n = lambda i: SZ0 + i * run + .02
    for i in range(SN):
        zc = SZ0 + (i + .5) * run; top = (i + .5) * rise
        m.torno(4.105, top, zc, [(0, 0), (.032, 0), (.03, .06), (.018, .12), (.026, .22), (.017, .4), (.017, .62), (.03, .7), (.03, .76), (.02, .8), (.02, .92), (0, .92)], 0xf2eadb, 0, 7)
        bx(m, 4.55, 5.45, top + .012, top + .03, z0n(i) - .01, z0n(i) + .01, 0xd8b060)   # varão de latão do tapete
        bx(m, 4.0, 4.04, top - rise_ - .09, top - .02, z0n(i) - .03, z0n(i) + .03, mix(WOOD, 0xffffff, .08))   # mão-francesa sob o degrau
    viga(m, (4.105, .95 + .08, SZ0 + .05), (4.105, UP + .95 - .02, SZ1 - .05), .085, .065, WOOD)
    # corrimão do lado da parede
    viga(m, (5.93, .86, SZ0 + .1), (5.93, UP + .86, SZ1 - .1), .04, .04, mix(WOOD, 0xffffff, .1))
    for k in range(5):
        t = (k + .5) / 5; zc = SZ0 + .1 + (SZ1 - SZ0 - .2) * t
        bx(m, 5.9, 5.96, UP * t + .5, UP * t + .86, zc - .02, zc + .02, 0x3a2c24)
    # pilares do começo e do fim
    for z, yb in ((SZ0 - .02, 0.0), (SZ1, UP)):
        bx(m, 4.04, 4.2, yb, yb + 1.12, z - .08, z + .08, WOOD)
        bx(m, 4.0, 4.24, yb + 1.12, yb + 1.18, z - .1, z + .1, mix(WOOD, 0xffffff, .12))
        m.bola(4.12, yb + 1.26, z, .07, mix(WOOD, 0xffffff, .2))
    # frontão: rodapé da escada no começo
    bx(m, SX0, SX1, 0, .16, SZ0 - .06, SZ0 - .02, BRANCO)
    # colisão: o corrimão do salão fecha o lado de oeste (pelo andar 0); o resto é parede
    colisao(3.95, 4.15, SZ0 - .1, SZ1 + .05, 0)


# ---------------------------------------------------------------- varanda de baixo e sacada de cima
def pilar(m, x, z, y0, y1, c=BRANCO):
    bx(m, x - .16, x + .16, y0, y0 + .22, z - .16, z + .16, 0xb9b2a6)
    bx(m, x - .12, x + .12, y0 + .22, y1 - .18, z - .12, z + .12, c)
    bx(m, x - .15, x + .15, y0 + .22, y0 + .3, z - .15, z + .15, c)
    bx(m, x - .17, x + .17, y1 - .22, y1, z - .17, z + .17, c)


def grade(m, a, b, y, alt, c=BRANCO, passo=.15, topo=WOOD, ps=.03):
    """grade de balaústres entre os pontos a e b (x,z) apoiada em y"""
    ax, az = a; bx_, bz = b
    L_ = math.hypot(bx_ - ax, bz - az); n = max(1, int(L_ / passo)); ang = math.atan2(bz - az, bx_ - ax)
    for i in range(n + 1):
        t = i / n; x = ax + (bx_ - ax) * t; z = az + (bz - az) * t
        m.caixa(x, y + alt / 2 - .02, z, ps, alt - .08, ps, c)
    mx, mz = (ax + bx_) / 2, (az + bz) / 2
    m.caixa(mx, y + alt, mz, L_ + .06, .05, .12, topo, 0, ang)
    m.caixa(mx, y + .1, mz, L_, .05, .06, c, 0, ang)
    m.caixa(mx, y + alt - .14, mz, L_, .035, .05, c, 0, ang)


def varanda():
    mundo = B.C.mundo; and2 = B.C.andar2; R = B.C.R
    zf = -9.88
    xs = [XE0 + .17, -6.0, -2.0, 2.0, XE1 - .17]
    for x in xs:
        pilar(mundo, x, zf, 0.0, TETO0)
        # lampião no pilar
        mundo.caixa(x, 1.34, zf - .0, .24, .05, .24, 0x3a2830)
    # corrimão de baixo (frente, oeste, e leste com abertura para o caminho)
    grade(mundo, (XE0 + .17, zf), (-1.83, zf), 0.0, .92)       # a frente tem uma abertura no meio: é a saída para o jardim
    grade(mundo, (1.83, zf), (XE1 - .17, zf), 0.0, .92)
    grade(mundo, (XE0 + .17, zf), (XE0 + .17, ZE0 - .02), 0.0, .92)
    grade(mundo, (XE1 - .17, zf), (XE1 - .17, -8.95), 0.0, .92)
    grade(mundo, (XE1 - .17, -6.9), (XE1 - .17, ZE0 - .02), 0.0, .92)
    mundo.caixa(0, -.02, zf - .35, 3.2, .03, .7, 0xb8b0c0)   # laje de entrada
    # sacada de cima
    pilar(and2, XE0 + .17, zf, UP, UP + .95)
    pilar(and2, XE1 - .17, zf, UP, UP + .95)
    for x in (-6.0, -2.0, 2.0):
        and2.caixa(x, UP + .5, zf, .14, 1.0, .14, BRANCO); and2.caixa(x, UP + 1.03, zf, .2, .06, .2, WOOD)
    grade(and2, (XE0 + .17, zf), (XE1 - .17, zf), UP, .98)
    grade(and2, (XE0 + .17, zf), (XE0 + .17, ZE0 - .02), UP, .98)
    grade(and2, (XE1 - .17, zf), (XE1 - .17, ZE0 - .02), UP, .98)
    # cantoneira da laje da sacada
    bx(and2, XE0, XE1, UP - .34, UP, zf - .12, zf + .02, 0xf3efe6)
    for z in (-10.0 + .12,):
        pass
    # colisão
    for x in xs: colisao(x - .17, x + .17, zf - .17, zf + .17, 0)
    # corrimãos de baixo
    colisao(XE0 + .1, -1.83, zf - .07, zf + .07, 0); colisao(1.83, XE1 - .1, zf - .07, zf + .07, 0)
    colisao(XE0 + .1, XE0 + .24, zf, ZE0, 0)
    colisao(XE1 - .24, XE1 - .1, zf, -8.95, 0); colisao(XE1 - .24, XE1 - .1, -6.9, ZE0, 0)


# ---------------------------------------------------------------- portas de fora
def portas_de_fora():
    mundo = B.C.mundo; and2 = B.C.andar2
    PORTA = 0x7a2d2d
    # porta da frente: duas folhas abertas para dentro
    for (hd, ot) in ((-1.15, 0.0), (1.15, 0.0)):
        folha(mundo, 'z', -6.15, hd, ot, .01, 2.52, +1, ang=1.35 if hd < 0 else 1.2, cor=PORTA)
    # porta de vidro da sacada (abre para fora)
    for (hd, ot) in ((-6.4, -5.0), (-3.6, -5.0)):
        folha(and2, 'z', -6.15, hd, ot, UP + .01, 5.93, -1, ang=1.3, cor=BRANCO, vidro=True)


def tudo():
    B.C.dy = 0.0
    paredes_andar2()
    escada()
    varanda()
    portas_de_fora()
    import lar_mobilia as MB
    MB.tudo()
