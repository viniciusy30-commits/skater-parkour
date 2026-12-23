# -*- coding: utf-8 -*-
"""O bosque dando a volta na casa: atrás (oeste), o lado norte com a fonte e o rodapé florido da parede sul e da varanda.
Regras: perto da casa só planta baixa (não tampa janela); árvores do lado da cerca; nada flutua."""
import math
from jardins import *
import caminho
from jardins import macico

# caixa da casa (com a varanda): x0, x1, z0, z1
CASA = (-24.8, -6.5, -12.3, 4.3)
CHAMINE = (-20.15, -17.45, 4.2, 5.85)
FONTE = (-14.8, -17.9)

# contorno do trecho novo (a borda redonda da plataforma corta o resto, ver campo())
AREA_VOLTA = [(-22.3, 5.9), (-25.1, 4.6), (-25.1, -12.6), (-4.2, -12.9), (-2.6, -15.5), (-1.0, -18.5), (-1.5, -26), (-36, -26), (-36, 12), (-22.3, 12)]
# trilha contínua: sai do bosque da frente, contorna por trás e chega na fonte
PRACA_R = 3.52                            # raio do piso em volta da fonte (desenhado em caminho.py)
TRILHA_ATRAS = TRILHA_OESTE[:-1] + [(-22.3, 9.2), (-25.0, 7.6), (-27.2, 4.6), (-28.2, 1.0), (-28.5, -4.0), (-28.3, -9.0), (-27.0, -13.0), (-24.0, -15.4),
                (-21.0, -17.0), (FONTE[0] - 3.85, FONTE[1])]
TRILHA_LESTE = [(FONTE[0] + 3.85, FONTE[1]), (-9.0, -17.6), (-5.8, -17.3), (-2.75, -16.8)]


def campo(x, z):
    """mesma conta de PlataformaCasa.kt: distância (aprox.) para dentro da borda"""
    u, v = abs((x + 1) / 32), abs((z + 4) / 20.5)
    r = (u ** 2.3 + v ** 2.3) ** (1 / 2.3)
    t = math.atan2(z + 4, x + 1)
    o = sum(.55 / (i + 1) ** .7 * math.sin(f * t + p) for i, (f, p) in
            enumerate(zip((2, 3, 4, 6, 9), (5.8109284, 5.9600902, 5.6071587, .5249489, 3.719707))))
    return (1 - r) * 20.5 * .9 + o


def dist_caixa(c, x, z):
    return math.hypot(max(c[0] - x, 0, x - c[1]), max(c[2] - z, 0, z - c[3]))


# ------------------------------------------------------------------ fonte
AGUA, AGUA_E, ESPUMA = 0x52b4d6, .53, 0xd6f6ff           # .53 = material de água do shader (ondas e espuma)
PEDRA_C, PEDRA_E, PEDRA_B = 0xc6cacd, 0x9aa1a6, 0xdde0e0


def jorro(p0, p1, alto, larg=.05, n=9):
    """fio d'água em arco: duas fitas cruzadas de p0 até p1, subindo 'alto' no meio"""
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t + 4 * alto * t * (1 - t), p0[2] + (p1[2] - p0[2]) * t))
    a = math.atan2(p1[2] - p0[2], p1[0] - p0[0]) + PI / 2
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        w, w2 = larg * (.55 + .45 * i / n), larg * (.55 + .45 * (i + 1) / n)
        quad(rumo(p, a, -w), rumo(p, a, w), rumo(q, a, w2), rumo(q, a, -w2), ESPUMA if i % 3 == 1 else 0x9fe0f4, AGUA_E)
        quad((p[0], p[1] - w * .7, p[2]), (p[0], p[1] + w * .7, p[2]), (q[0], q[1] + w2 * .7, q[2]), (q[0], q[1] - w2 * .7, q[2]), 0x9fe0f4, AGUA_E)
    for k in range(7):                                    # respingos onde a água bate
        g = k * TAU / 7 + p1[0]
        tri(rumo(p1, g - .3, .05, .006), rumo(p1, g + .3, .05, .006), rumo(p1, g, .17, .012), ESPUMA, AGUA_E)


def nenufar(x, y, z, r, flor=None):
    a0 = R.uniform(0, TAU)
    for i in range(10):
        a, b = a0 + i * TAU / 11, a0 + (i + 1) * TAU / 11
        tri((x, y + .004, z), rumo((x, y, z), a, r), rumo((x, y, z), b, r), 0x4f9e48 if i % 2 else 0x5cab4c, 0.0)
    if flor:
        roda((x, y + .02, z), 9, r * .7, r * .2, .09, flor, a0)
        roda((x, y + .03, z), 6, r * .45, r * .16, .1, BRANCO, a0 + .3)
        miolo((x, y + .06, z), .035, AMARELO, 5)


def peixe(x, y, z, a, cor):
    elip((x, y, z), .16, .028, .06, cor, a, 8, 4)
    elip(rumo((x, y, z), a, .06, .012), .06, .02, .045, 0xfffaf2, a, 6, 4)
    c = rumo((x, y, z), a + PI, .14)
    tri(c, rumo(c, a + PI - .5, .13, .006), rumo(c, a + PI + .5, .13, .006), cor)


@solido
def sapo(x, y, z, a):
    q = lambda f, l, h: (x + f * math.cos(a) - l * math.sin(a), y + h, z + f * math.sin(a) + l * math.cos(a))
    elip(q(0, 0, .07), .13, .085, .11, 0x6fb556, a)
    elip(q(.09, 0, .13), .08, .065, .09, 0x7cc461, a)
    for s in (-1, 1):
        elip(q(.11, s * .05, .2), .033, .033, .033, 0xfffaf2, a, 6, 4)
        elip(q(.138, s * .05, .205), .015, .018, .018, 0x22301f, a, 6, 4)
        elip(q(-.04, s * .11, .035), .09, .035, .045, 0x5a9e46, a, 6, 4)


def anel(x, z, r0, r1, y, cor, n=32, e=None):
    for i in range(n):
        a, b = i * TAU / n, (i + 1) * TAU / n
        quad(rumo((x, y, z), a, r0), rumo((x, y, z), b, r0), rumo((x, y, z), b, r1), rumo((x, y, z), a, r1), cor, e)


@solido
def fonte(x, z):
    """fonte de três níveis: bacia com cristais, sapos que esguicham, duas taças, cristal no topo, vitórias-régias e carpas"""
    # bacia
    torno(x, Y, z, [(2.34, 0), (2.34, .1), (2.16, .16), (2.12, .44), (2.3, .48), (2.3, .58), (1.94, .6), (1.9, .46), (1.88, .12)], PEDRA_C, 32, PEDRA)
    for i in range(16):                                   # almofadas entalhadas com uma gema em cada
        a = i * TAU / 16 + PI / 16
        cx, cz = x + 2.15 * math.cos(a), z + 2.15 * math.sin(a)
        bloco(cx, Y + .19, cz, .06, .22, .5, PEDRA_E, a, PEDRA)
        g = rumo((cx, Y + .3, cz), a, .055)
        elip(g, .025, .075, .055, CIANO if i % 2 else 0xc9a2ff, a, 6, 4, .85)
        p = (x + 2.19 * math.cos(a + PI / 16), Y, z + 2.19 * math.sin(a + PI / 16))
        torno(p[0], p[1], p[2], [(.11, .1), (.09, .55), (.13, .6), (.1, .66), (0, .72)], PEDRA_B, 8, PEDRA)
    # água da bacia
    anel(x, z, .3, 1.9, Y + .4, AGUA, 40, AGUA_E)
    anel(x, z, 1.9, 1.91, Y + .4, 0x3a9cc4, 40, AGUA_E)
    # coluna e taças
    torno(x, Y + .1, z, [(.56, 0), (.56, .34), (.42, .4), (.24, .5), (.2, .82), (.3, .9), (.18, .96)], PEDRA_B, 16, PEDRA)
    torno(x, Y + 1.06, z, [(.18, 0), (.52, .08), (.92, .22), (1.02, .3), (1.02, .37), (.9, .37), (.78, .27)], PEDRA_C, 28, PEDRA)
    anel(x, z, .12, .92, Y + 1.37, AGUA, 28, AGUA_E)
    torno(x, Y + 1.3, z, [(.24, 0), (.14, .1), (.12, .42), (.2, .5), (.1, .56)], PEDRA_B, 12, PEDRA)
    torno(x, Y + 1.86, z, [(.1, 0), (.34, .06), (.56, .16), (.62, .22), (.62, .27), (.53, .27), (.44, .2)], PEDRA_C, 22, PEDRA)
    anel(x, z, .08, .54, Y + 2.09, AGUA, 22, AGUA_E)
    torno(x, Y + 2.05, z, [(.13, 0), (.08, .1), (.14, .18), (.05, .22)], PEDRA_B, 10, PEDRA)
    # cristal que brilha no topo
    torno(x, Y + 2.26, z, [(0, 0), (.13, .2), (0, .55)], CIANO, 6, .85)
    for i in range(4):
        a = i * TAU / 4 + .4
        torno(x + .12 * math.cos(a), Y + 2.24, z + .12 * math.sin(a), [(0, 0), (.055, .09), (0, .26)], 0xb9f3ff, 5, .85)
    # véus de água que transbordam
    for i in range(10):
        a = i * TAU / 10
        jorro(rumo((x, Y + 1.43, z), a, 1.0), rumo((x, Y + .41, z), a, 1.32), .06, .055)
    for i in range(7):
        a = i * TAU / 7 + .3
        jorro(rumo((x, Y + 2.13, z), a, .6), rumo((x, Y + 1.38, z), a, .77), .05, .04)
    # sapos na borda esguichando para dentro
    for i in range(4):
        a = i * TAU / 4 + PI / 4
        s = rumo((x, Y + .59, z), a, 2.12)
        sapo(s[0], s[1], s[2], a + PI)
        jorro(rumo((x, Y + .73, z), a, 1.98), rumo((x, Y + .41, z), a, 1.5), .4, .024)
    # vida na água
    for a, d, r, f in ((.1, 1.62, .19, PINK), (.38, 1.45, .12, None), (1.62, 1.66, .17, None), (1.85, 1.55, .14, ROSA),
                       (3.2, 1.6, .2, BRANCO), (3.45, 1.72, .11, None), (4.75, 1.58, .18, PINK), (5.0, 1.72, .12, None)):
        nenufar(x + d * math.cos(a), Y + .41, z + d * math.sin(a), r, f)
    for a, d, c in ((1.1, 1.55, 0xff8a3d), (1.3, 1.72, 0xfff1e0), (2.55, 1.5, 0xff6a3d), (4.1, 1.62, 0xffa63d), (5.75, 1.55, 0xfff1e0)):
        peixe(x + d * math.cos(a), Y + .425, z + d * math.sin(a), a + PI / 2, c)
    COL.extend((x - a, x + a, z - b, z + b, Y + .6) for a, b in ((2.3, .95), (.95, 2.3), (1.75, 1.75)))


@solido
def praca(x, z):
    """anel de lajes em volta da fonte, com duas fiadas desencontradas"""
    for r0, r1, n, fase in ((2.42, 2.95, 26, 0.0), (2.99, 3.52, 32, .1)):
        for i in range(n):
            a, b = fase + i * TAU / n + .012, fase + (i + 1) * TAU / n - .012
            cor = R.choice(PEDRAS)
            h = Y + .035 + R.uniform(0, .008)
            p = [rumo((x, h, z), a, r0), rumo((x, h, z), b, r0), rumo((x, h, z), b, r1), rumo((x, h, z), a, r1)]
            quad(*p, mul(cor, 1.12), PEDRA)
            for u, v in zip(p, p[1:] + p[:1]):
                quad((u[0], Y, u[2]), (v[0], Y, v[2]), v, u, mul(cor, .8), PEDRA)


@solido
def banco(x, z, a):
    """banco de jardim com encosto; quem senta olha na direção a"""
    q = lambda f, l, h=0.0: (x + f * math.cos(a) - l * math.sin(a), Y + h, z + f * math.sin(a) + l * math.cos(a))
    lado_ = a + PI / 2
    for k, f in enumerate((-.17, -.02, .13)):
        p = q(f, 0)
        bloco(p[0], Y + .4, p[2], 1.4, .05, .13, (0xb9824f, 0xa9713f)[k % 2], lado_)
    for k, (f, h) in enumerate(((-.28, .58), (-.32, .75))):
        p = q(f, 0)
        bloco(p[0], Y + h, p[2], 1.4, .12, .05, (0xb9824f, 0xa9713f)[k % 2], lado_)
    for l in (-.62, .62):
        vara(q(.15, l), q(.15, l, .4), .035, 0x4a3a44, 6)
        vara(q(-.2, l), q(-.22, l, .42), .035, 0x4a3a44, 6)
        vara(q(-.22, l, .42), q(-.34, l, .9), .03, 0x4a3a44, 6)
        for p0, p1 in ((q(-.22, l, .55), q(.02, l, .6)), (q(.02, l, .6), q(.18, l, .56)), (q(.18, l, .56), q(.19, l, .45))):
            vara(p0, p1, .025, 0x4a3a44, 5)
    for l, cor in ((-.4, 0xf597bd), (.38, 0xb795ee)):     # almofadas
        elip(q(-.14, l, .52), .08, .11, .17, cor, a, 9, 5)
    for l in (-.45, 0, .45):
        p = q(-.02, l)
        col(p[0], p[2], .24, .5)


@solido
def poste(x, z):
    """poste de ferro com lanterna acesa e flores no pé"""
    torno(x, Y, z, [(.17, 0), (.14, .1), (.07, .18), (.045, .24), (.035, 1.42), (.08, 1.47), (.04, 1.5)], 0x3f3a4a, 9)
    torno(x, Y + 1.5, z, [(.05, 0), (.13, .06), (.15, .28), (.09, .31)], 0xffe49a, 8, LUZ)
    for i in range(4):
        a = i * PI / 2 + PI / 4
        vara((x + .13 * math.cos(a), Y + 1.55, z + .13 * math.sin(a)), (x + .15 * math.cos(a), Y + 1.8, z + .15 * math.sin(a)), .01, 0x3f3a4a, 3)
    torno(x, Y + 1.8, z, [(.2, 0), (.1, .1), (.03, .13), (.04, .17), (0, .21)], 0x3f3a4a, 8)
    col(x, z, .12, 1.9)


def arco(x, z, a, meia=1.05):
    """arco de madeira coberto de trepadeira florida; a = direção da trilha"""
    l = a + PI / 2
    pts = [(x + meia * math.cos(l), Y, z + meia * math.sin(l))]
    for i in range(13):
        t = i * PI / 12
        d = meia * math.cos(t)
        pts.append((x + d * math.cos(l), Y + 1.75 + meia * .8 * math.sin(t), z + d * math.sin(l)))
    pts.append((x - meia * math.cos(l), Y, z - meia * math.sin(l)))
    for desloc in (-.16, .16):
        ps = [rumo(p, a, desloc) for p in pts]
        MAT[0] = 0.0
        for p, q in zip(ps, ps[1:]): vara(p, q, .04, 0x7a4f34, 6)
    MAT[0] = VENTO
    k = 0
    for p, q in zip(pts, pts[1:]):
        n = max(2, int(math.dist(p, q) / .09))
        for i in range(n):
            f = i / n
            c = tuple(p[j] + (q[j] - p[j]) * f for j in range(3))
            for _ in range(3):
                o = rumo(c, a, R.uniform(-.2, .2), R.uniform(-.09, .09))
                folha(o, R.uniform(0, TAU), R.uniform(.11, .17), .055, R.uniform(-.4, .5), R.choice(FOLHA))
            if k % 3 == 0:
                for s in (-1, 1):
                    roda(rumo(c, a, s * .23, R.uniform(-.06, .08)), 5, .07, .042, .012, (PINK, BRANCO, LILAS)[(k // 3) % 3], k)
            k += 1
    for s in (-1, 1):
        col(x + s * meia * math.cos(l), z + s * meia * math.sin(l), .16, 2.0)


# ------------------------------------------------------------------ plantinhas baixas (rodapé)
def mini(x, z, cor):
    """moitinha de flores miúdas, da altura de um palmo"""
    MAT[0] = VENTO
    folhagem(x, z, 6, .14, .042, .5)
    for _ in range(4):
        t = ponta_de_talo(x, z, R.uniform(.09, .19), .11)
        roda(t, 5, .044, .026, .008, cor, R.random() * 3)
        miolo(t, .013, AMARELO, 3)


def rodape():
    """canteiro encostado na casa: as MESMAS plantas, tamanhos e camadas do bosque ao lado (jardins.encher),
    só que com mais flor. Sem trilha nem pedrinhas contornando."""
    lin = caminho.rota_fundos()
    porta = [(-3.6, -.5), (-4.6, -1.65), (-5.7, -2.0), (-7.4, -2.0)]      # calçada que chega na porta da varanda

    def pode(x, z):
        return (dist_caixa(CHAMINE, x, z) > .25 and dist_linha(lin, x, z) > caminho.FUNDOS_MEIA + .55
                and dist_linha(porta, x, z) > 2.05)

    def canteiro(x0, x1, z0, z1, parede):
        """parede: 'z' = a casa fica em z0; 'x' = a varanda fica em x0"""
        z, j = z0 + .12, 0
        while z <= z1:
            x, i = x0 + .12 + (.27 if j % 2 else 0), 0
            while x <= x1:
                px, pz = x + R.uniform(-.1, .1), z + R.uniform(-.1, .1)
                x += .6
                i += 1
                if not pode(px, pz): continue
                d = pz - z0 if parede == 'z' else px - x0          # distância da casa
                largura = z1 - z0 if parede == 'z' else x1 - x0
                macico(px, pz, 3 if d < .55 else 1 if d > largura - .4 else 2)
            z += .45
            j += 1

    # emenda entre o plantio da parede sul e o do jardim: duas fiadas, sem faixa de grama sobrando
    for fz, faixa in ((5.66, 2), (6.05, 1)):
        x = -22.0
        while x <= -5.2:
            px, pz = x + R.uniform(-.1, .1), fz + R.uniform(-.1, .1)
            x += .5
            if pode(px, pz):
                macico(px, pz, faixa if R.random() < .7 else 2)
    canteiro(-22.1, -6.45, 4.42, 5.72, 'z')          # parede sul
    canteiro(-6.3, -5.05, -.1, 5.65, 'x')            # varanda, da porta até a frente
    canteiro(-6.3, -3.0, -12.8, -3.9, 'x')           # varanda, da porta até os fundos (encosta no bosque)


# ------------------------------------------------------------------ o bosque novo
def livre(x, z, folga=1.05):
    return dist_linha(caminho.rota_fundos(), x, z) > caminho.FUNDOS_MEIA + .65 and dentro(AREA_VOLTA, x, z) > .1 and campo(x, z) >= folga and dist_caixa(CASA, x, z) > .25


def plantar(ocupado):
    """mesmas camadas do bosque da frente; perto da casa só o que é baixo"""
    z, j = -25.0, 0
    linhas = (TRILHA_ATRAS, TRILHA_LESTE)
    while z <= 11.5:
        x = -34.0 + (.3 if j % 2 else 0)
        while x <= -1.0:
            px, pz = x + R.uniform(-.13, .13), z + R.uniform(-.13, .13)
            x += .62
            if not livre(px, pz): continue
            dt = min(dist_linha(l, px, pz) for l in linhas)
            df = math.hypot(px - FONTE[0], pz - FONTE[1])
            if dt < .52 or df < 3.72 or na_porta(px, pz) or any(math.hypot(px - ox, pz - oz) < r for ox, oz, r in ocupado): continue
            if any(math.hypot(px - ax, pz - az) < 1.2 for ax, az in ((-22.3, 9.2), (-22.3, 7.0))) and pz > 5.6 and px > -22.4: continue
            MAT[0] = VENTO
            onda = math.sin(px * 1.25 + math.sin(pz * .9) * 1.7) * math.cos(pz * 1.4 - px * .35)
            k = R.random()
            casa = dist_caixa(CASA, px, pz)
            if df < 4.35:                                   # coroa de flores em volta da praça, em gomos
                g = int((math.atan2(pz - FONTE[1], px - FONTE[0]) + PI) / TAU * 16) % 4
                mini(px, pz, (BRANCO, LILAS, BRANCO, ROSA)[g])
                if k < .35: trevos(px + .2, pz)
                continue
            if onda < -.68:
                if k < .4: trevos(px, pz)
                continue
            if R.random() < .36: musgo(px, pz, R.uniform(.34, .52))
            MAT[0] = VENTO
            if casa < 1.9:                                  # embaixo das janelas
                if k < .3: trevos(px, pz)
                elif k < .7: mini(px, pz, (BRANCO, ROSA, LILAS)[int((px + pz) * .5) % 3])
                elif k < .9: tufo(px, pz)
                else: rocha(px, pz, R.uniform(.1, .15), False)
            elif dt < 1.05:
                if k < .32: trevos(px, pz)
                elif k < .6: florzinhas(px, pz, BRANCO if onda < .3 else LILAS)
                elif k < .86: tufo(px, pz)
                else: rocha(px, pz, R.uniform(.11, .18), False)
            elif campo(px, pz) < 1.7:                       # beirada da cerca
                if k < .3: folhas_largas(px, pz)
                elif k < .5: samambaia(px, pz, R.choice(FOLHA))
                elif k < .66: florzinhas(px, pz, (BRANCO, ROSA, LILAS)[int((px - pz) * .5) % 3])
                elif k < .8: rocha(px, pz, R.uniform(.14, .24), False)
                else: capim_alto(px, pz)
            else:
                if k < .24: samambaia(px, pz, R.choice(FOLHA))
                elif k < .42: folhas_largas(px, pz)
                elif k < .55: arbusto(px, pz, R.uniform(.32, .46), ROSA if onda > .1 else BRANCO)
                elif k < .7: campainhas(px, pz, LILAS if px < -17 else ROSA)
                elif k < .8: capim_alto(px, pz)
                elif k < .93: florzinhas(px, pz, BRANCO)
                else: tufo(px, pz); trevos(px + .2, pz)
        z += .54
        j += 1


def encher_volta(ocupado):
    """atrás da casa e no lado da fonte: a trilha de pedras no meio e flores cheias em volta"""
    import ilha_nova
    fx, fz = FONTE
    trilhas = [alisar(t, .2) for t in (TRILHA_ATRAS, TRILHA_LESTE)]
    z, j = -26.0, 0
    while z <= 11.0:                                      # grade mais fechada: menos grama aparecendo
        x = -33.0 + (j % 2) * .29
        while x <= -1.0:
            px, pz = x + R.uniform(-.13, .13), z + R.uniform(-.13, .13)
            x += .59
            casa = dist_caixa(CASA, px, pz)
            d = min(dist_linha(t, px, pz) for t in trilhas)
            if ((px > -22.2 and pz > 4.2) or casa < .4 or dist_caixa(CHAMINE, px, pz) < .4 or d < .74
                    or math.hypot(px - fx, pz - fz) < PRACA_R + .38
                    or dist_linha(caminho.rota_fundos(), px, pz) < caminho.FUNDOS_MEIA + .62
                    or dist_linha(caminho.caminho_terraco(ilha_nova), px, pz) < 2.15
                    or (px > -4.0 and pz > -12.0)                          # dali em diante é o gramado da árvore
                    or any(ilha_nova.nivel(px + a, pz + b) != 1 for a, b in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1), (0, 0)))
                    or any(math.hypot(px - a, pz - b) < c + .15 for a, b, c in ocupado)):
                continue
            macico(px, pz, 1 if d < 1.05 or math.hypot(px - fx, pz - fz) < PRACA_R + .8 else 2 if d < 2.1 else 3)
        z += .54
        j += 1


def borda_casa(ocupado):
    """canteiro alto e cheio colado nas paredes (atrás, lado da fonte e canto sul): flores altas na parede,
    médias na frente e forração até quase a trilha"""
    import ilha_nova
    trilhas = [alisar(t, .2) for t in (TRILHA_ATRAS, TRILHA_LESTE)]
    x0, x1, z0, z1 = CASA
    paredes = (((x0, z0 - .5), (x0, z1 + .5), (-1, 0)),       # atrás
               ((x0 - .5, z0), (x1, z0), (0, -1)),            # lado da fonte
               ((x0 - .5, z1), (-22.2, z1), (0, 1)))          # canto sul, até o canteiro que já existia
    for (ax, az), (bx, bz), (nx, nz) in paredes:
        comp = math.hypot(bx - ax, bz - az)
        for fora, faixa, passo in ((.42, 3, .46), (.86, 3, .55), (1.25, 2, .46), (1.7, 2, .52)):
            u = R.uniform(0, .3)
            while u <= comp:
                px = ax + (bx - ax) * u / comp + nx * fora + R.uniform(-.08, .08)
                pz = az + (bz - az) * u / comp + nz * fora + R.uniform(-.08, .08)
                u += passo
                d = min(dist_linha(t, px, pz) for t in trilhas)
                if (d < .68 or dist_caixa(CASA, px, pz) < .3 or dist_caixa(CHAMINE, px, pz) < .3
                        or math.hypot(px - FONTE[0], pz - FONTE[1]) < PRACA_R + .4
                        or dist_linha(caminho.rota_fundos(), px, pz) < caminho.FUNDOS_MEIA + .6
                        or ilha_nova.nivel(px, pz) != 1
                        or any(math.hypot(px - a, pz - b) < c for a, b, c in ocupado)):
                    continue
                macico(px, pz, 1 if d < .95 else faixa)


def construir_volta():
    R.seed(1225)
    MAT[0] = VENTO
    fx, fz = FONTE
    ocupado = []
    fonte(fx, fz)

    tronco_caido(-30.2, -8.6, 1.75, 1.8)
    ocupado += [(-30.2 + u * math.cos(1.75), -8.6 + u * math.sin(1.75), .5) for u in (-.7, -.23, .23, .7)]
    toco(-26.3, 1.6); ocupado.append((-26.3, 1.6, .6))
    toco(-22.4, -18.4); ocupado.append((-22.4, -18.4, .6))
    for x, z, r in ((-26.9, -6.4, .3), (-22.0, -19.2, .4), (-18.6, -20.8, .36), (-6.6, -20.6, .44)):
        if campo(x, z) > 1.2:
            rocha(x, z, r); rocha(x + r * 1.2, z + r * .5, r * .5); ocupado.append((x, z, r + .1))
    for x, z, s in ((-26.4, 3.2, .9), (-30.4, -10.1, .75), (-23.5, -17.6, 1.0), (-7.4, -21.2, .7)):
        cristais(x, z, s); ocupado.append((x, z, .36))
    for x, z in ((-29.7, -7.0), (-25.4, -14.6), (-10.4, -21.2), (-3.4, -18.4)):
        cogumelos(x, z, 4); ocupado.append((x, z, .3))
    for x, z in ((-29.8, .9), (-21.55, -19.3), (-5.0, -20.6)):
        brilhantes(x, z); ocupado.append((x, z, .3))
    ocupado.append((fx, fz, PRACA_R + MEIO + .05))
    import pomar
    ocupado += [(x, z, .3 * s) for x, z, s, _ in pomar.ARVORES if x < -2]
    encher_volta(ocupado)
    borda_casa(ocupado)
    MAT[0] = VENTO
    rodape()
    for x, z in ((-27.6, 1.9), (-29.0, -7.0), (-27.5, -13.0), (-22.0, -18.5), (-18.0, -18.0), (-11.5, -18.0), (-6.0, -19.0), (-15.0, -15.0)):
        vagalumes(x, z, 8)
    for k, (x, z) in enumerate(((-27.0, 3.4), (-29.6, -8.0), (-21.5, -19.0), (-19.2, -16.0), (-10.2, -16.4), (-5.2, -19.0))):
        voando(x, z, (PINK, LILAS, AMARELO)[k % 3])
