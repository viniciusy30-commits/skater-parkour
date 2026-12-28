# -*- coding: utf-8 -*-
"""v40: o túnel da plataforma, de tijolo igual à muralha.

Paredes, abóbada, arcos e banquetas usam a textura e a cor da muralha (material TIJOLO, desenhado em Sala.kt, que
enrola as fiadas na curva do arco). A beleza é só luz: arandelas e lanternas quentes, um fio dourado na beira da água
e o reflexo da água dançando nos tijolos. As posições das luzes (LUZ_Z0, LUZ_DZ, N_LUZES) repetem as do shader.
"""
import math
import random
import numpy as np
import ilha_rio as IR

PI = math.pi
XT, HT, SPR, YT, RW, BED_Y, E_ARCO = IR.XT, IR.HT, IR.SPR, IR.YT, IR.RW, IR.BED_Y, IR.ARCO_E
CASCA, PEDRA, LEITO, FOLHA, VAG = IR.CASCA, IR.PEDRA, IR.LEITO, IR.FOLHA, IR.VAG
ACESO = 1.0                  # cor pura, sem luz (vidro das lanternas, fio da água)
TIJOLO = 44 / 255.0          # tijolo da muralha com as luzes do túnel (ramo próprio no shader de Sala.kt)
LUZ_Z0, LUZ_DZ, N_LUZES = -19.7, 6.4, 6


def c(r, g, b): return np.array((r, g, b), float) / 255.0


def sat(v): return np.clip(v, 0, 1)


class T:
    """coordenadas do túnel: u = x - XT, y, t = 0 (boca norte) .. 1 (boca sul); as bocas acompanham a parede"""
    zn = staticmethod(lambda u: float(IR.zfN(XT + u)))
    zs = staticmethod(lambda u: float(IR.zfS(XT + u)))

    @staticmethod
    def p(u, y, t):
        a, b = T.zn(u), T.zs(u)
        return (XT + u, y, a + (b - a) * t)


def tri(m, a, b, d, cores, e, out):
    """triângulo com cor por vértice, virado para 'out'"""
    n = np.cross(np.subtract(b, a), np.subtract(d, a))
    if float(np.dot(n, out)) < 0: b, d = d, b; cores = (cores[0], cores[2], cores[1])
    IR.emit(m, [(a, b, d)], np.array([[cores[0], cores[1], cores[2]]]), e)


def quad(m, p, cores, e, out):
    """p = 4 pontos em volta; cores = 1 cor ou 4"""
    if isinstance(cores, np.ndarray) and cores.ndim == 1: cores = (cores,) * 4
    tri(m, p[0], p[1], p[2], (cores[0], cores[1], cores[2]), e, out)
    tri(m, p[0], p[2], p[3], (cores[0], cores[2], cores[3]), e, out)


# ------------------------------------------------------------------ a boca: aduelas rentes à parede
def boca(m, lado):
    sg = -1 if lado == 'N' else 1
    zf = (lambda u: float(IR.zfN(XT + u))) if lado == 'N' else (lambda u: float(IR.zfS(XT + u)))
    out = (0, 0, sg)
    P = lambda u, y, d=0.0: (XT + u, y, zf(u) + sg * d)
    paleta = (0x6d7378, 0x697075, 0x71777c, 0x666d72, 0x747a7e, 0x6b7277)      # as MESMAS pedras da muralha
    R = random.Random(391 if lado == 'N' else 392)

    def cor(): k = R.choice(paleta); f = .9 + .14 * R.random(); return sat(np.array(IR.rgb(k)) * f)

    junta = np.array(IR.rgb(0x62696e))
    N = 36; ro = HT + E_ARCO
    pol = lambda r, i, d: P(r * math.cos(PI * i / N), SPR + r * math.sin(PI * i / N), d)
    for i in range(N):
        quad(m, (pol(HT, i, -.012), pol(HT, i + 1, -.012), pol(ro + .09, i + 1, -.022), pol(ro + .09, i, -.022)), junta, CASCA, out)   # passa por trás do corte: sem fresta
    # 12 aduelas de 3 segmentos cada, separadas por junta fina
    for k in range(12):
        col = cor()
        for q in range(3):
            i = k * 3 + q
            a0 = PI * i / N + (.006 if q == 0 else 0); a1 = PI * (i + 1) / N - (.006 if q == 2 else 0)
            v = lambda r, a: P(r * math.cos(a), SPR + r * math.sin(a))
            quad(m, (v(HT, a0), v(HT, a1), v(ro + .004, a1), v(ro + .004, a0)), col, CASCA, out)
    # jambas: as fiadas continuam até o chão
    for s in (-1, 1):
        ua, ub = sorted((s * HT, s * ro))
        cortes = np.linspace(ua, ub, 3)
        for x0, x1 in zip(cortes, cortes[1:]):
            xa = x0 - (.09 if s < 0 and x0 == ua else 0); xb = x1 + (.09 if s > 0 and x1 == ub else 0)
            quad(m, (P(xa, -.06, -.018), P(xb, -.06, -.018), P(xb, SPR, -.018), P(xa, SPR, -.018)), junta, CASCA, out)
        y = 0.0
        while y < SPR - .01:
            yn = min(SPR, y + SPR / 5)
            col = cor()
            for x0, x1 in zip(cortes, cortes[1:]):      # mesma divisão do fundo, para seguir a curva da parede
                a, b = x0, x1
                quad(m, (P(a, y + .018), P(b, y + .018), P(b, yn - .018), P(a, yn - .018)), col, CASCA, out)
            y = yn


# ------------------------------------------------------------------ interior
def construir(G):
    m = G['mundo']
    boca(m, 'N'); boca(m, 'S')
    tijolo = np.array(IR.rgb(0x62696e))          # a mesma cor da muralha
    aparelhada = np.array(IR.rgb(0x72797e))      # pedra dos arcos e da beirada, um tom acima
    ferro, latao = c(52, 46, 50), c(128, 98, 62)
    L = T.zs(0) - T.zn(0)
    NT = int(L / 1.6)

    # leito do canal
    for i in range(6):
        ua, ub = -RW + i * RW / 3, -RW + (i + 1) * RW / 3
        for k in range(NT):
            ta, tb = k / NT, (k + 1) / NT
            col = np.array(IR.rgb(IR.mulc(IR.BED_COL, .97 + .06 * (((i * 13 + k * 7) % 5) / 4))))
            quad(m, (T.p(ua, BED_Y, ta), T.p(ub, BED_Y, ta), T.p(ub, BED_Y, tb), T.p(ua, BED_Y, tb)), col, LEITO, (0, 1, 0))

    # paredes do canal, banquetas e paredes até o arranque da abóbada
    for s in (-1, 1):
        for k in range(NT):
            ta, tb = k / NT, (k + 1) / NT

            def faixa(u0, y0, u1, y1, col, e, out):
                quad(m, (T.p(u0, y0, ta), T.p(u0, y0, tb), T.p(u1, y1, tb), T.p(u1, y1, ta)), col, e, out)
            faixa(s * RW, BED_Y, s * RW, -.14, tijolo, TIJOLO, (-s, 0, 0))
            faixa(s * RW, -.14, s * RW, -.075, c(255, 198, 118), ACESO, (-s, 0, 0))      # fio de luz na beira da água
            faixa(s * RW, -.075, s * RW, .0, aparelhada, TIJOLO, (-s, 0, 0))
            faixa(s * RW, .0, s * (RW + .24), .0, aparelhada, TIJOLO, (0, 1, 0))
            faixa(s * (RW + .24), .0, s * HT, .0, tijolo, TIJOLO, (0, 1, 0))
            faixa(s * HT, -.05, s * HT, SPR, tijolo, TIJOLO, (-s, 0, 0))

    # abóbada
    NA = 32
    for i in range(NA):
        a0, a1 = PI * i / NA, PI * (i + 1) / NA
        inw = (-math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2), 0)
        for k in range(NT):
            ta, tb = k / NT, (k + 1) / NT
            v = lambda a, t: T.p(HT * math.cos(a), SPR + HT * math.sin(a), t)
            quad(m, (v(a0, ta), v(a1, ta), v(a1, tb), v(a0, tb)), tijolo, TIJOLO, inw)

    def em(u, y, z): return (XT + u, y, z)       # peças em z fixo (casam com as luzes do shader)

    def bloco(u0, u1, y0, y1, z0, z1, col, e):
        for u, o in ((u0, -1), (u1, 1)):
            quad(m, (em(u, y0, z0), em(u, y0, z1), em(u, y1, z1), em(u, y1, z0)), col, e, (o, 0, 0))
        for z, o in ((z0, -1), (z1, 1)):
            quad(m, (em(u0, y0, z), em(u1, y0, z), em(u1, y1, z), em(u0, y1, z)), col, e, (0, 0, o))
        for y, o in ((y0, -1), (y1, 1)):
            quad(m, (em(u0, y, z0), em(u1, y, z0), em(u1, y, z1), em(u0, y, z1)), col, e, (0, o, 0))

    def lanterna(u, y, z, r):
        aneis = [(y - .26, r * .35), (y - .17, r), (y + .17, r * 1.1), (y + .26, r * .25)]
        cores = (latao, c(255, 214, 142), latao)
        for j, ((ya, ra), (yb, rb)) in enumerate(zip(aneis, aneis[1:])):
            for i in range(6):
                a0, a1 = 2 * PI * i / 6, 2 * PI * (i + 1) / 6
                v = lambda rr, a, yy: em(u + rr * math.cos(a), yy, z + rr * math.sin(a))
                quad(m, (v(ra, a0, ya), v(ra, a1, ya), v(rb, a1, yb), v(rb, a0, yb)), cores[j], ACESO,
                     (math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2)))

    # arcos de reforço com pilastra, uma arandela de cada lado e uma lanterna pendurada no meio
    ri, NC = HT - .2, 32
    for k in range(N_LUZES):
        z = LUZ_Z0 + LUZ_DZ * k
        z0, z1 = z - .32, z + .32
        for i in range(NC):
            a0, a1 = PI * i / NC, PI * (i + 1) / NC
            v = lambda r, a, zz: em(r * math.cos(a), SPR + r * math.sin(a), zz)
            quad(m, (v(ri, a0, z0), v(ri, a1, z0), v(ri, a1, z1), v(ri, a0, z1)), aparelhada, TIJOLO,
                 (-math.cos((a0 + a1) / 2), -math.sin((a0 + a1) / 2), 0))
            for zz, o in ((z0, -1), (z1, 1)):
                quad(m, (v(ri, a0, zz), v(ri, a1, zz), v(HT, a1, zz), v(HT, a0, zz)), aparelhada * .9, TIJOLO, (0, 0, o))
        for s in (-1, 1):
            ua, ub = sorted((s * ri, s * HT))
            bloco(ua, ub, .0, SPR, z0, z1, aparelhada, TIJOLO)
            ua, ub = sorted((s * (ri - .24), s * ri))
            bloco(ua, ub, 1.72, 1.77, z - .03, z + .03, ferro, ACESO)           # braço
            lanterna(s * (ri - .22), 2.05, z, .13)
        bloco(-.012, .012, 5.95, SPR + ri, z - .012, z + .012, ferro, ACESO)    # corrente
        lanterna(0.0, 5.7, z, .2)
