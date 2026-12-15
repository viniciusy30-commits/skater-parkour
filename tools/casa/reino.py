# -*- coding: utf-8 -*-
"""O reino mágico no espaço (v108): a casa numa ilha alta no centro, ligada por pontes de arco-íris
(tipo Bifrost) a quatro ilhas mais baixas: cachoeira (oeste, em cachoeira.py), cristais (leste),
estufa (norte, onde se planta e cuida) e observatório (sul). Coordenadas absolutas (dy=0).
Os números que o jogo precisa (ilhas, pontes, plataformas, canteiros) vão para CasaDados.kt."""
import math
import numpy as np

import forma

BASE = 6.0
# ilhas novas: nome, (cx, cz, a, b), altura do topo
ILHAS = [
    ('CRIS', (50.0, 5.0, 15.0, 13.0), -2.0),
    ('ESTU', (-2.0, -50.0, 14.5, 12.5), -1.5),
    ('OBS', (-2.0, 51.0, 14.0, 13.0), -3.0),
]
def _lobos(f1, f2, f3):
    return lambda p: 1.0 + .06 * math.sin(3 * p + f1) + .05 * math.sin(5 * p + f2) + .03 * math.sin(7 * p + f3)
for _nome, _I, _topo in ILHAS:
    forma.registrar(_I, _lobos(hash(_nome) % 6, hash(_nome) % 4, hash(_nome) % 5), 3.8)
CRIS, ESTU, OBS = [I for _, I, _ in ILHAS]
TOPO_CRIS, TOPO_ESTU, TOPO_OBS = [t for _, _, t in ILHAS]

# pontes: ax, az, ay (ilha da casa), bx, bz, by (ilha de destino), altura do arco, largura
PONTES = [
    (-16.0, -1.0, BASE, -32.0, -1.0, 0.0, 1.7, 3.6),          # cachoeira
    (15.5, 2.0, BASE, 38.0, 4.0, TOPO_CRIS, 2.0, 3.6),        # cristais
    (-2.0, -14.5, BASE, -2.0, -39.5, TOPO_ESTU, 2.0, 3.6),    # estufa
    (-2.0, 13.0, BASE, -2.0, 40.0, TOPO_OBS, 2.2, 3.6),       # observatório
]
PLATAFORMAS = []    # x0, x1, z0, z1, y (degraus e mirantes: o jogo anda em cima)
CANTEIROS = []      # x, z, y dos seis canteiros da estufa (plantar/colher)
RESGATE = [(-16.0, -1.0), (-32.0, -1.0), (38.0, 4.0), (-2.0, -39.5), (-2.0, 40.0)]


def suave(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def ponte_y(p, t):
    """altura da ponte no parâmetro t (0 na casa, 1 no destino): a mesma conta do Casa.kt"""
    return p[2] + (p[5] - p[2]) * suave(t) + p[6] * math.sin(math.pi * t) ** 2


def kotlin_consts():
    s = '    /** ilhas novas do reino: cx, cz, altura do topo (CRIS, ESTU, OBS) */\n    val ILHAS = floatArrayOf(\n'
    for _, I, topo in ILHAS:
        s += '        %.2ff, %.2ff, %.2ff,\n' % (I[0], I[1], topo)
    s += '    )\n'
    for nome, I, _ in ILHAS:
        s += forma.kotlin(nome, I)
    s += '    /** pontes de arco-íris: ax, az, ay, bx, bz, by, arco, largura */\n    val PONTES = floatArrayOf(\n'
    for p in PONTES:
        s += '        ' + ', '.join('%.2ff' % v for v in p) + ',\n'
    s += '    )\n    /** plataformas andáveis: x0, x1, z0, z1, y */\n    val PLATAFORMAS = floatArrayOf(\n'
    for p in PLATAFORMAS:
        s += '        ' + ', '.join('%.2ff' % v for v in p) + ',\n'
    s += '    )\n    /** canteiros da estufa: x, z, y */\n    val CANTEIROS = floatArrayOf(\n'
    for c in CANTEIROS:
        s += '        %.2ff, %.2ff, %.2ff,\n' % c
    s += '    )\n    /** pontos de pouso do resgate (casa, cachoeira, cristais, estufa, observatório): x, z */\n    val RESGATE = floatArrayOf(\n'
    for r in RESGATE:
        s += '        %.2ff, %.2ff,\n' % r
    return s + '    )\n'


def construir(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; vidro = G['vidro']; agua2 = G['agua2']
    mul = G['mul']; mix = G['mix']; PI = math.pi
    ilha = G['ilha']; borda = G['borda']; beirada = G['beirada']; cristal = G['cristal']; viga = G['viga']
    col_ext = G['col_ext']; CASA = G['CASA']
    import detalhes; detalhes.aplicar(G)   # devolve moita/flor/tufos/pedra/laje/poste/banco/lago originais
    moita = G['moita']; flor = G['flor']; tufos = G['tufos']; pedra_grande = G['pedra_grande']
    laje = G['laje']; lampiao = G['lampiao']; poste = G['poste']; banco = G['banco']; lago = G['lago']
    arvore = G['arvore']; blade = G['blade']; blob = G['blob']
    import lar_moveis as LM
    G['REINO_CAM'] = []
    CAM = G['REINO_CAM']

    PEDRA = [0x9a92b8, 0x8a82a8, 0xaaa2c8, 0x7e76a0]
    OURO = 0xd8b060; TEAL = 0x2a7a7a; TEAL2 = 0x35a0a0

    def orb(x, y, z, r, c, halo=True):
        mundo.bola(x, y, z, r, c, .92, 8, 5)
        if halo:
            bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), r * 3.2, mul(c, .30), 0, 12)
            bri.leque((x, y, z), (0, 0, 1), (0, 1, 0), r * 3.2, mul(c, .30), 0, 12)

    def estrela(x, y, z, r, c):
        """estrelinha de quatro pontas flutuando (o shader balança: código .91)"""
        mundo.torno(x, y, z, [(0, -r), (r * .38, 0), (0, r)], c, .91, 4)
        bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), r * 2.4, mul(c, .28), 0, 8, .91)

    def shard(x, y, z, h, r, c, lean=(0.0, 0.0), seg=6):
        """ponta de cristal inclinada, facetada, com brilho na base"""
        niveis = [(0.0, 1.0), (.45, .82), (.78, .55), (1.0, 0.0)]
        aneis = []
        for t, k in niveis:
            cx, cz = x + lean[0] * h * t, z + lean[1] * h * t
            aneis.append([(cx + math.cos(i * 2 * PI / seg + .3) * r * k, y + h * t,
                           cz - math.sin(i * 2 * PI / seg + .3) * r * k) for i in range(seg)])
        for n in range(len(aneis) - 1):
            a, b = aneis[n], aneis[n + 1]
            for i in range(seg):
                j = (i + 1) % seg; cor = mul(c, R.uniform(.82, 1.12))
                if niveis[n][1] > 0: mundo.tri(a[i], a[j], b[j], cor, .85)
                if niveis[n + 1][1] > 0: mundo.tri(a[i], b[j], b[i], mul(cor, .92), .85)
        bri.leque((x, y + h * .25, z), (1, 0, 0), (0, 1, 0), h * .55, mul(c, .20), 0, 12)
        bri.leque((x, y + h * .25, z), (0, 0, 1), (0, 1, 0), h * .55, mul(c, .20), 0, 12)

    def cluster(x, y, z, escala, cores, colide=True):
        """aglomerado de cristais: um grande no meio, menores em volta"""
        shard(x, y, z, 3.4 * escala, .55 * escala, cores[0], (R.uniform(-.06, .06), R.uniform(-.06, .06)))
        for i in range(5):
            a = i * 2 * PI / 5 + R.uniform(-.3, .3); d = R.uniform(.7, 1.15) * escala
            shard(x + math.cos(a) * d, y, z + math.sin(a) * d, R.uniform(1.1, 2.1) * escala,
                  R.uniform(.26, .4) * escala, R.choice(cores),
                  (math.cos(a) * R.uniform(.12, .3), math.sin(a) * R.uniform(.12, .3)))
        for i in range(7):
            a = R.uniform(0, 2 * PI); d = R.uniform(1.1, 1.7) * escala
            shard(x + math.cos(a) * d, y, z + math.sin(a) * d, R.uniform(.4, .9) * escala,
                  .16 * escala, R.choice(cores), (math.cos(a) * .35, math.sin(a) * .35))
        if colide: col_ext(x, z, 1.05 * escala, ytopo=y + 3.4 * escala)
        orb(x, y + 3.55 * escala, z, .09 * escala, 0xb8f8ff)

    def plaza(x, y, z, r, tema):
        """praça redonda de pedra com anel de arco-íris e runas, onde a ponte pousa"""
        mundo.torno(x, y - .06, z, [(r + .25, 0), (r + .25, .1), (r, .16), (0, .16)], 0x8a82a8, 0, 36)
        mundo.torno(x, y + .155, z, [(r * .86, 0), (r * .8, .012), (r * .68, .012), (r * .62, 0)], tema, .55, 36)
        mundo.torno(x, y + .155, z, [(r * .4, 0), (r * .34, .012), (0, .012)], mul(tema, .8), .55, 28)
        for k in range(12):
            a = k * PI / 6
            mundo.caixa(x + math.cos(a) * r * .74, y + .17, z + math.sin(a) * r * .74,
                        .3 if k % 2 == 0 else .14, .02, .08, 0xb8f8ff, .9, -a)

    def portal(x, y, z, dx, dz, tema):
        """arco de pedra e cristal sobre a entrada da ponte"""
        px, pz = -dz, dx
        for s in (-1, 1):
            cx, cz = x + px * 2.15 * s, z + pz * 2.15 * s
            mundo.caixa(cx, y + .25, cz, .85, .5, .85, 0x7e76a0)
            mundo.caixa(cx, y + 1.85, cz, .55, 2.9, .55, R.choice(PEDRA))
            mundo.caixa(cx, y + 3.38, cz, .75, .22, .75, 0x8a82a8)
            shard(cx, y + 3.45, cz, .95, .2, tema, (px * .1 * s, pz * .1 * s))
            for h in (.9, 1.7, 2.5):
                mundo.caixa(cx - dx * .3, y + h, cz - dz * .3, .16, .16, .05, 0x70f0ff, .9, math.atan2(dz, dx))
            col_ext(cx, cz, .42, ytopo=y + 3.5)
        ant = None
        for i in range(13):
            a = PI * i / 12
            p = (x + px * math.cos(a) * 2.15, y + 3.45 + math.sin(a) * 1.35, z + pz * math.cos(a) * 2.15)
            if ant: viga(mundo, ant, p, .34, .4, 0x8a82a8)
            ant = p
        orb(x, y + 4.35, z, .17, tema)
        estrela(x, y + 3.6, z, .22, 0xffe8b0)
        LM.luz(x, y + 2.6, z)

    def caminho(x0, z0, x1, z1, y, passo=.85):
        n = max(2, int(math.hypot(x1 - x0, z1 - z0) / passo))
        for i in range(n + 1):
            t = i / n
            laje(x0 + (x1 - x0) * t + R.uniform(-.08, .08), z0 + (z1 - z0) * t + R.uniform(-.08, .08),
                 R.uniform(.3, .42), y)

    def queda(x, y, z, dx, dz, larg=1.1, fundo=-60.0):
        """fio d'água caindo da borda da ilha para o espaço (camada da água, tipo fluxo)"""
        px, pz = -dz, dx
        niveis = [(0, 0), (.7, -.5), (1.15, -1.6), (1.35, -4.5), (1.4, -12), (1.4, fundo)]
        vs = [0.0]
        for (o0, y0), (o1, y1) in zip(niveis, niveis[1:]):
            vs.append(vs[-1] + math.hypot(o1 - o0, y1 - y0))
        NS = 10
        for n in range(len(niveis) - 1):
            for j in range(NS):
                s0, s1 = j / NS * 2 - 1, (j + 1) / NS * 2 - 1
                q = []
                for (o, yy), s, vv in ((niveis[n], s0, vs[n]), (niveis[n], s1, vs[n]),
                                       (niveis[n + 1], s1, vs[n + 1]), (niveis[n + 1], s0, vs[n + 1])):
                    q.append(((x + dx * o + px * s * larg, y + yy, z + dz * o + pz * s * larg), (s, vv, 0)))
                for k in (0, 1, 2, 0, 2, 3):
                    agua2.vert(q[k][0], int(min(1, larg / 3) * 255) << 16, .2, q[k][1])
        for _ in range(16):
            bri.leque((x + dx * R.uniform(.6, 1.6) + px * R.uniform(-larg, larg), y + R.uniform(-3.5, -.2),
                       z + dz * R.uniform(.6, 1.6) + pz * R.uniform(-larg, larg)),
                      (1, 0, 0), (0, 1, 0), R.uniform(.25, .5), 0x1a4a6a, 0, 8, .91)

    # ================= PONTES DE ARCO-ÍRIS (Bifrost): corre e desliza por cima =================
    ARCO = [0xff5a5a, 0xffa53a, 0xffe45a, 0x5ae08a, 0x4ab8ff, 0x7a6aff, 0xc86aff]
    TEMAS = [0x50e0ff, 0xc86aff, 0x5ae08a, 0x7a9aff]
    for pi, p in enumerate(PONTES):
        ax, az, ay, bx, bz, by, arco, larg = p
        dx, dz = bx - ax, bz - az; L = math.hypot(dx, dz); ux, uz = dx / L, dz / L; px, pz = -uz, ux
        SEG = 46
        def ponto(t, s=0.0, dy=0.0):
            return (ax + dx * t + px * s, ponte_y(p, t) + dy, az + dz * t + pz * s)
        # pista: sete faixas de arco-íris brilhando
        for i in range(SEG):
            t0, t1 = i / SEG, (i + 1) / SEG
            for k in range(7):
                s0 = -larg / 2 + larg * k / 7; s1 = -larg / 2 + larg * (k + 1) / 7
                c = mul(ARCO[k], .92 + .08 * math.sin(i * .7 + k))
                mundo.quad(ponto(t0, s0), ponto(t0, s1), ponto(t1, s1), ponto(t1, s0), c, .96)
            # barriga e laterais escuras de cristal
            mundo.quad(ponto(t0, -larg / 2, -.3), ponto(t1, -larg / 2, -.3), ponto(t1, larg / 2, -.3), ponto(t0, larg / 2, -.3), 0x3a2a6a, .4)
            for s in (-larg / 2, larg / 2):
                mundo.quad(ponto(t0, s), ponto(t1, s), ponto(t1, s, -.3), ponto(t0, s, -.3), 0x5a3a9a, .7)
            if i % 4 == 0:   # brilho por baixo da ponte
                x, y, z = ponto((t0 + t1) / 2, 0, -.55)
                bri.leque((x, y, z), (1, 0, 0), (0, 0, 1), 2.6, mul(TEMAS[pi], .16), 0, 14)
        # corrimão de luz: postes de cristal com orbes, ligados por um fio brilhante
        for s in (-1, 1):
            ant = None
            for i in range(0, SEG + 1, 4):
                t = i / SEG; x, y, z = ponto(t, s * (larg / 2 + .12))
                shard(x, y - .1, z, .95, .13, TEMAS[pi], (px * s * .18, pz * s * .18), seg=5)
                orb(x + px * s * .16, y + .92, z + pz * s * .16, .085, 0xfff0d0, halo=False)
                topo = (x + px * s * .16, y + .92, z + pz * s * .16)
                if ant: viga(mundo, ant, topo, .035, .035, 0xb8f8ff, .92)
                ant = topo
        # estrelas e faíscas flutuando em volta da ponte
        for _ in range(46):
            t = R.random(); s = R.uniform(-3.2, 3.2); x, y, z = ponto(t, s, R.uniform(-2.4, 1.6))
            if R.random() < .4: estrela(x, y, z, R.uniform(.09, .2), R.choice([0xffe8b0, 0xb8f8ff, 0xffc8e8]))
            else: mundo.bola(x, y, z, R.uniform(.03, .06), R.choice(ARCO), .91, 5, 3)
        plaza(ax, ay, az, 2.7, TEMAS[pi]); plaza(bx, by, bz, 2.7, TEMAS[pi])
        portal(ax + ux * 1.2, ay, az + uz * 1.2, ux, uz, TEMAS[pi])
        portal(bx - ux * 1.2, by, bz - uz * 1.2, -ux, -uz, TEMAS[pi])
        LM.luz(ax, ay + 2.2, az); LM.luz(bx, by + 2.2, bz)

    # ================= ILHA DA CASA: terraços, árvore de cristal, caminhos e coroa de luz =================
    for escala, y, cor in ((1.035, BASE - 1.5, 0x5cae54), (1.075, BASE - 3.3, 0x55a456), (1.12, BASE - 5.2, 0x4d9d57)):
        pts = [borda(CASA, t, escala) for t in beirada(CASA, 110)]
        dentro = [borda(CASA, t, escala - .045) for t in beirada(CASA, 110)]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            mundo.quad((dentro[i][0], y + .55, dentro[i][1]), (dentro[j][0], y + .55, dentro[j][1]),
                       (pts[j][0], y, pts[j][1]), (pts[i][0], y, pts[i][1]), mul(cor, R.uniform(.94, 1.06)))
            mundo.quad((pts[i][0], y, pts[i][1]), (pts[j][0], y, pts[j][1]),
                       (pts[j][0], y - .8, pts[j][1]), (pts[i][0], y - .8, pts[i][1]), mul(0x8a6a52, R.uniform(.9, 1.05)))
        for t in beirada(CASA, 26):
            x, z = borda(CASA, t, escala - .01)
            if R.random() < .45: cristal(x, y, z, R.uniform(.5, 1.0), R.choice([0x50e0ff, 0xc070ff, 0x70ffd8]))
            elif R.random() < .5: orb(x, y + .55, z, .09, 0xffd890)
    # caminhos de lajes da casa até cada ponte
    caminho(0, -7.2, -2, -13.2, BASE); caminho(7.2, 2, 14.2, 2, BASE)
    caminho(-11.2, -1, -14.8, -1, BASE); caminho(0, 9.2, -2, 11.8, BASE)
    for x, z in ((2.6, -10.5), (-6.4, -11), (10.5, 4.4), (10.5, -.4), (-13, 1.6), (1.8, 11.2)):
        poste(x, z, y=BASE)
    banco(9.5, -6.5, -.6, y=BASE); banco(-13.5, -6, .9, y=BASE); banco(8.5, 8.5, 2.6, y=BASE)
    for x, z, k in ((12.5, -4.5, 1.1), (12, 7.5, 1.0), (-15, 5.5, 1.1), (-6, 12.3, .9), (5.5, -13, .9)):
        moita(x, BASE, z, k)
    # árvore mágica atrás da casa: tronco retorcido, copa rosa/menta e lanternas penduradas
    TX, TZ = 3.6, 11.9
    ant = (TX, BASE - .2, TZ)
    for i in range(6):
        t = (i + 1) / 6
        p = (TX + math.sin(t * 2.4) * .55, BASE + t * 4.6, TZ + math.cos(t * 1.8) * .3)
        viga(mundo, ant, p, .85 - t * .5, .85 - t * .5, 0x6a4632); ant = p
    for i in range(7):
        a = i * 2 * PI / 7
        viga(mundo, (TX, BASE + .15, TZ), (TX + math.cos(a) * 1.15, BASE - .05, TZ + math.sin(a) * 1.15), .3, .22, 0x5c3a2a)
        galho = (TX + math.cos(a) * R.uniform(1.6, 2.3), BASE + R.uniform(5.2, 6.1), TZ + math.sin(a) * R.uniform(1.6, 2.3))
        viga(mundo, ant, galho, .2, .2, 0x6a4632)
        orb(galho[0], galho[1] - .55, galho[2], .11, R.choice([0xffd890, 0xffb0d0, 0x9af4ff]))
        mundo.caixa(galho[0], galho[1] - .28, galho[2], .025, .5, .025, 0x3a2c24)
    for i in range(42):
        a = R.uniform(0, 2 * PI); rr = R.uniform(0, 2.5); dy = R.uniform(-.7, 1.15)
        c = R.choice([0xf8a8c8, 0xffc0d8, 0x9ad8b8, 0xc8a8f0, 0xf090b8])
        blob(ant[0] + math.cos(a) * rr, ant[1] + .75 + dy, ant[2] + math.sin(a) * rr, R.uniform(.5, .95), mul(c, R.uniform(.9, 1.1)))
    for i in range(26):
        a = R.uniform(0, 2 * PI); rr = R.uniform(1.2, 2.9)
        estrela(ant[0] + math.cos(a) * rr, ant[1] + R.uniform(-.4, 1.6), ant[2] + math.sin(a) * rr,
                R.uniform(.08, .16), R.choice([0xffe8b0, 0xffc8e8, 0xb8f8ff]))
    col_ext(TX, TZ, .75, ytopo=BASE + 4.6); LM.luz(TX, BASE + 3.4, TZ)
    cluster(-8.6, BASE, 11.6, .85, [0xc070ff, 0x50e0ff, 0xff90c8])
    cluster(13.8, BASE, 11.2, .65, [0x50e0ff, 0x70ffd8, 0xc070ff])
    cluster(-15.6, BASE, -8.6, .6, [0x70ffd8, 0x50e0ff, 0xb8f8ff])
    # coroa de luz flutuando sobre a casa
    ant = None
    for i in range(49):
        a = i * 2 * PI / 48
        p = (-2 + math.cos(a) * 10.5, BASE + 11.6 + math.sin(a * 2) * .8, 1 + math.sin(a) * 10.5)
        if ant: viga(mundo, ant, p, .07, .07, 0xffd890, .9)
        if i % 4 == 0:
            shard(p[0], p[1] - 1.15, p[2], 1.0, .17, R.choice([0x50e0ff, 0xc070ff, 0xff90c8]), seg=5)
            orb(p[0], p[1] + .3, p[2], .09, 0xfff0d0, halo=False)
        ant = p
    bri.leque((-2, BASE + 11.6, 1), (1, 0, 0), (0, 0, 1), 11.5, 0x2a1a4a, 0, 40)


    # jardim leste da casa (onde ficava a horta): pérgola com balanço e canteiros de flores
    GX, GZ = 11.5, -8.6
    for dx in (-1.7, 1.7):
        for dz in (-1.15, 1.15):
            mundo.caixa(GX + dx, BASE + 1.3, GZ + dz, .16, 2.6, .16, 0x7a5238)
            col_ext(GX + dx, GZ + dz, .2, ytopo=BASE + 2.6)
    for dz in (-1.15, 1.15): mundo.caixa(GX, BASE + 2.68, GZ + dz, 4.1, .13, .16, 0x8a6242)
    for k in range(7): mundo.caixa(GX - 1.8 + k * .6, BASE + 2.82, GZ, .1, .09, 2.9, 0x8a6242)
    for dx in (-.55, .55): mundo.caixa(GX + dx, BASE + 1.95, GZ, .025, 1.35, .025, 0x4a3a30)
    mundo.caixa(GX, BASE + 1.22, GZ, 1.45, .09, .48, 0xa8744c)
    mundo.caixa(GX, BASE + 1.5, GZ - .28, 1.45, .5, .07, 0xa8744c)
    for _ in range(46):
        x = GX + R.uniform(-1.9, 1.9); z = GZ + R.choice((-1.15, 1.15)) + R.uniform(-.16, .16)
        blob(x, BASE + R.uniform(2.55, 3.0), z, R.uniform(.14, .24), R.choice([0x3f8a44, 0x55b060, 0xf8a8c8]))
        if R.random() < .5: mundo.bola(x, BASE + 2.95, z, .055, R.choice([0xff90b0, 0xffd860, 0xc89aff]), .35, 6, 4)
    for cx, cz, r in ((8.6, -12.3, 1.5), (14.6, -12.0, 1.3), (14.8, -5.2, 1.2)):
        mundo.torno(cx, BASE + .01, cz, [(r, 0), (r * .92, .14), (0, .14)], 0x5a3a2c, 0, 20)
        for _ in range(26):
            a = R.uniform(0, 2 * PI); rr = r * math.sqrt(R.random()) * .85
            flor(cx + math.cos(a) * rr, BASE + .14, cz + math.sin(a) * rr, R.uniform(.9, 1.3))
    caminho(7.0, -6.4, 10.2, -8.2, BASE); lampiao(13.9, -10.9, BASE)

    # ================= CÉU: lua gigante e aurora (coordenadas relativas à câmera) =================
    ceu = G['ceu']; cbri = G['cbri']; esfera = G['esfera']
    esfera(ceu, (34., 26., -52.), 7.0, [0xf4ecd8, 0xe2d8c2, 0xefe4cc, 0xd8ccb2], luz=(.5, .6, .4), seg=36, stk=24)
    for dx, dy, r in ((-2.2, 1.4, 1.1), (1.8, -1.2, .8), (.4, 2.6, .6), (2.8, 1.8, .5)):
        cbri.leque((34 + dx, 26 + dy, -45.2), (1, 0, 0), (0, 1, 0), r, 0x8a8068, 0, 18)
    cbri.leque((34, 26, -53), (1, 0, 0), (0, 1, 0), 12.5, 0x3a3458, 0, 36)
    for faixa, cor in enumerate((0x1a6a4a, 0x2a8a6a, 0x3a5a9a, 0x6a3a8a)):
        for i in range(46):
            t0, t1 = i / 46, (i + 1) / 46
            def A(t, dy):
                a = -2.5 + t * 2.4
                return (math.sin(a) * 66, 26 + math.sin(t * 9 + faixa) * 3.2 + dy, -math.cos(a) * 66)
            cbri.quad(A(t0, faixa * 1.7), A(t1, faixa * 1.7), A(t1, faixa * 1.7 + 2.6), A(t0, faixa * 1.7 + 2.6),
                      mul(cor, .30), 1)
    # ilhotas flutuando em volta do reino
    for x, y, z, r in ((-30, 2, -24, 1.7), (-28, -3, 18, 1.2), (26, 1, -22, 1.5), (30, -4, 20, 1.1),
                       (-24, 5, 30, 1.4), (22, 4, 32, 1.6), (58, 2, -14, 1.3), (-58, 3, 16, 1.5),
                       (14, -6, -34, 1.0), (-16, -5, 38, 1.2), (44, 6, 26, .9), (-42, 7, -30, 1.1)):
        mundo.torno(x, y, z, [(0, -r * 1.7), (r * .45, -r), (r * .82, -r * .45), (r, 0)], 0x7a5a68, 0, 11, jit=.2)
        mundo.torno(x, y, z, [(r * 1.03, -.04), (r * .62, .13 * r), (0, .2 * r)], 0x55a456, 0, 11, jit=.16)
        if r > 1.15: cristal(x + r * .25, y + .25, z, r * .55, R.choice([0x50e0ff, 0xc070ff, 0x70ffd8]))
        if R.random() < .6: orb(x - r * .4, y + .75, z + r * .3, .09, 0xffd890)
        estrela(x + R.uniform(-1.6, 1.6), y + R.uniform(.8, 2.0), z + R.uniform(-1.6, 1.6), .13, 0xffe8b0)

    # ================= base das ilhas novas =================
    def topo_ilha(I, topo, cores, fundo=16, cor_grama=(0x6cc062, 0x3f8844)):
        ilha(I, topo, fundo, seg=104, fan=False, alt=lambda x, z: topo,
             cor_topo=cores[0], cor_grama=cor_grama)
        NR, NS = 20, 104
        T = [i * 2 * PI / NS for i in range(NS)]
        def pt(i, j):
            k = max(j / NR, .002); x, z = borda(I, T[i % NS], k)
            return (x, topo, z)
        for j in range(NR):
            for i in range(NS):
                a, b, c, d = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
                n = math.sin(a[0] * .23) * math.cos(a[2] * .19) + .6 * math.sin(a[0] * .61 + a[2] * .47)
                col = mul(mix(cores[0], cores[1], .5 + n * .32), R.uniform(.96, 1.04))
                tris = ((a, c, d),) if j == 0 else ((a, b, c), (a, c, d))
                for tri in tris:
                    nn = np.cross(np.subtract(tri[1], tri[0]), np.subtract(tri[2], tri[0]))
                    t = tri if nn[1] >= 0 else (tri[0], tri[2], tri[1])
                    mundo.tri(t[0], t[1], t[2], col)
        for t in beirada(I, 14):   # cristais pendurados embaixo da ilha
            x, z = borda(I, t, .8); y = topo - R.uniform(3.5, 8.5)
            mundo.torno(x, y, z, [(0, 0), (.3, -.6), (0, -R.uniform(1.4, 2.6))],
                        R.choice([0x50e0ff, 0xc070ff, 0x70ffd8]), .85, 6)

    def espalhar(I, topo, evitar, n_moita=7, n_flor=60, cores_flor=None):
        """moitas, flores e vagalumes longe das construções"""
        def livre(x, z):
            return forma.medida(I, x, z) < .78 and all(math.hypot(x - ex, z - ez) > er for ex, ez, er in evitar)
        feitas = 0
        for _ in range(n_moita * 14):
            if feitas >= n_moita: break
            x, z = I[0] + R.uniform(-I[2], I[2]) * .85, I[1] + R.uniform(-I[3], I[3]) * .85
            if livre(x, z): moita(x, topo, z, R.uniform(.8, 1.25)); feitas += 1
        feitas = 0
        for _ in range(n_flor * 12):
            if feitas >= n_flor: break
            x, z = I[0] + R.uniform(-I[2], I[2]) * .88, I[1] + R.uniform(-I[3], I[3]) * .88
            if livre(x, z): flor(x, topo, z, R.uniform(.8, 1.25)); feitas += 1
        for _ in range(22):
            x, z = I[0] + R.uniform(-I[2], I[2]) * .8, I[1] + R.uniform(-I[3], I[3]) * .8
            if forma.medida(I, x, z) < .85:
                c = R.choice([0xffe090, 0xd0ffa0, 0xb8f8ff, 0xffc8e8])
                mundo.bola(x, topo + R.uniform(.5, 2.2), z, .04, c, .91, 5, 3)
                bri.leque((x, topo + 1.2, z), (1, 0, 0), (0, 1, 0), .3, mul(c, .3), 0, 8, .91)
        tufos(I, topo, 520, lambda x, z: not livre(x, z))

    # ================= ILHA DOS CRISTAIS (leste) =================
    topo_ilha(CRIS, TOPO_CRIS, (0x7ac8a8, 0x5aa88e), cor_grama=(0x8ad8b8, 0x4a9878))
    caminho(39.5, 4.2, 49, 5, TOPO_CRIS)
    plaza(50, TOPO_CRIS, 5, 3.1, 0xc86aff)
    cluster(52.5, TOPO_CRIS, -2.5, 2.6, [0xc070ff, 0x50e0ff, 0xff90c8])
    cluster(43, TOPO_CRIS, 11.5, 1.5, [0x50e0ff, 0x70ffd8, 0xc070ff])
    cluster(58.5, TOPO_CRIS, 13, 1.25, [0xff90c8, 0xc070ff, 0x50e0ff])
    cluster(45.5, TOPO_CRIS, -4.5, 1.0, [0x70ffd8, 0x50e0ff, 0xb8f8ff])
    cluster(60, TOPO_CRIS, -3.5, .9, [0x50e0ff, 0xc070ff, 0x70ffd8])
    # arco de cristais sobre a praça
    ant = None
    for i in range(15):
        a = PI * i / 14
        p = (50 + math.cos(a) * 3.6, TOPO_CRIS + math.sin(a) * 3.4, 5)
        if ant: viga(mundo, ant, p, .3, .36, 0x9a6ad8, .5)
        if i % 3 == 0: shard(p[0], p[1], p[2], .8, .16, R.choice([0xc070ff, 0x50e0ff]), seg=5)
        ant = p
    orb(50, TOPO_CRIS + 3.9, 5, .2, 0xc8a8ff); LM.luz(50, TOPO_CRIS + 2.6, 5)
    # escada de cristal até o mirante
    for i in range(6):
        x, z, y = 54.2 + i * .85, 8.6 + i * .5, TOPO_CRIS + .58 * (i + 1)
        mundo.caixa(x, y - .3, z, 1.7, .6, 1.7, R.choice(PEDRA))
        mundo.caixa(x, y + .02, z, 1.78, .08, 1.78, 0x9ad8e8, .55)
        shard(x + .95, y - .55, z - .6, .8, .15, 0xc070ff, seg=5)
        PLATAFORMAS.append((x - .85, x + .85, z - .85, z + .85, y + .06))
    MX, MZ, MY = 59.6, 11.8, TOPO_CRIS + 3.9
    mundo.caixa(MX, MY - .35, MZ, 3.8, .7, 3.8, 0x8a82a8)
    mundo.torno(MX, MY, MZ, [(1.85, 0), (1.7, .07), (0, .07)], 0xb8a8d8, .3, 24)
    PLATAFORMAS.append((MX - 1.9, MX + 1.9, MZ - 1.9, MZ + 1.9, MY + .07))
    cluster(MX + 1.25, MY + .05, MZ - 1.2, .55, [0xc070ff, 0xff90c8, 0x50e0ff])
    banco(MX - .7, MZ + .6, 2.4, y=MY + .07)
    for s in (-1, 1):
        orb(MX + s * 1.75, MY + .85, MZ + 1.75, .1, 0xffd890)
        mundo.caixa(MX + s * 1.75, MY + .4, MZ + 1.75, .09, .8, .09, 0x4a4060)
    LM.luz(MX, MY + 1.6, MZ)
    lago(45.5, TOPO_CRIS, 13.5, 1.7); col_ext(45.5, 13.5, 1.8, ytopo=TOPO_CRIS + .4)
    zb = forma.z_borda(CRIS, 45.5, 1)
    queda(45.5, TOPO_CRIS + .05, zb - .4, 0, 1, larg=1.0)
    banco(46.5, 1.2, .5, y=TOPO_CRIS); banco(55, 6.5, -2.2, y=TOPO_CRIS)
    poste(42, 7.5, y=TOPO_CRIS); poste(53.5, 1.5, y=TOPO_CRIS)
    espalhar(CRIS, TOPO_CRIS, [(38, 4, 4), (50, 5, 4.6), (52.5, -2.5, 4.2), (59.6, 11.8, 3.4), (45.5, 13.5, 2.6), (43, 11.5, 2.6)])

    # ================= ILHA DA ESTUFA (norte): plantar, cuidar, colher =================
    topo_ilha(ESTU, TOPO_ESTU, (0x6cb85a, 0x4f9d4c))
    EX, EZ = -2.0, -52.0; ERX, ERZ = 7.2, 6.2; PAREDE = 2.6; CUPULA = 3.3
    caminho(-2, -40.8, -2, -45.4, TOPO_ESTU)
    # treliça florida na entrada
    for s in (-1, 1):
        mundo.caixa(-2 + s * 1.35, TOPO_ESTU + 1.35, -45.2, .14, 2.7, .14, 0x7a5238)
        col_ext(-2 + s * 1.35, -45.2, .2, ytopo=TOPO_ESTU + 2.7)
    ant = None
    for i in range(11):
        a = PI * i / 10
        p = (-2 + math.cos(a) * 1.35, TOPO_ESTU + 2.7 + math.sin(a) * .8, -45.2)
        if ant: viga(mundo, ant, p, .09, .09, 0x7a5238)
        ant = p
    for _ in range(34):
        a = R.uniform(0, PI); x = -2 + math.cos(a) * 1.4; y = TOPO_ESTU + 2.55 + math.sin(a) * .85
        blob(x, y, -45.2 + R.uniform(-.14, .14), R.uniform(.13, .22), R.choice([0x3f8a44, 0x55b060, 0x4c9a4a]))
        if R.random() < .55: mundo.bola(x, y + .08, -45.2 + .16, .06, R.choice([0xff90b0, 0xffd860, 0xc89aff]), .35, 6, 4)
    # base de pedra e paredes de vidro (com vão da porta ao sul)
    mundo.torno(EX, TOPO_ESTU - .05, EZ, [(1.02, 0), (1.02, .34), (.99, .4)], 0xa8a2b8, 0, 36, sx=ERX, sz=ERZ)
    SEG = 40
    def anel(a, k=1.0, dy=0.0):
        return (EX + math.cos(a) * ERX * k, TOPO_ESTU + dy, EZ + math.sin(a) * ERZ * k)
    for i in range(SEG):
        a0, a1 = i * 2 * PI / SEG, (i + 1) * 2 * PI / SEG
        am = (a0 + a1) / 2
        porta = abs((am - PI / 2 + PI) % (2 * PI) - PI) < .17
        if not porta:
            vidro.quad(anel(a0, 1, .35), anel(a1, 1, .35), anel(a1, 1, PAREDE), anel(a0, 1, PAREDE), 0x9ad8c8)
            x, z = anel(am)[0], anel(am)[2]
            col_ext(x, z, .42, ytopo=TOPO_ESTU + PAREDE)
        viga(mundo, anel(a0, 1, .35), anel(a0, 1, PAREDE), .09, .09, TEAL)
        viga(mundo, anel(a0, 1.005, PAREDE), anel(a1, 1.005, PAREDE), .12, .14, TEAL2)
        viga(mundo, anel(a0, 1.005, 1.5), anel(a1, 1.005, 1.5), .06, .07, TEAL)
    # cúpula de vidro com nervuras
    ANEIS = 7
    for j in range(ANEIS):
        f0, f1 = j / ANEIS, (j + 1) / ANEIS
        k0, k1 = math.cos(f0 * PI / 2), math.cos(f1 * PI / 2)
        y0, y1 = PAREDE + math.sin(f0 * PI / 2) * CUPULA, PAREDE + math.sin(f1 * PI / 2) * CUPULA
        for i in range(SEG):
            a0, a1 = i * 2 * PI / SEG, (i + 1) * 2 * PI / SEG
            if j < ANEIS - 1:
                vidro.quad(anel(a0, k0, y0), anel(a1, k0, y0), anel(a1, k1, y1), anel(a0, k1, y1), 0xa8e0d0)
            if i % 2 == 0:
                viga(mundo, anel(a0, k0, y0), anel(a0, k1, y1), .07, .07, TEAL)
            if j in (2, 4):
                viga(mundo, anel(a0, k0, y0), anel(a1, k0, y0), .06, .06, TEAL2)
    orb(EX, TOPO_ESTU + PAREDE + CUPULA + .55, EZ, .2, 0x9af4c8)
    shard(EX, TOPO_ESTU + PAREDE + CUPULA - .1, EZ, .8, .18, 0x70ffd8, seg=5)
    CAM.append((EX - ERX, EX + ERX, TOPO_ESTU, TOPO_ESTU + PAREDE + CUPULA, EZ - ERZ, EZ + ERZ))
    LM.luz(EX, TOPO_ESTU + 3.6, EZ)
    # seis canteiros dentro da estufa (os mesmos de plantar/colher)
    for bx in (-5.2, -2.0, 1.2):
        for bz in (-49.8, -54.2):
            CANTEIROS.append((bx, bz, TOPO_ESTU))
            mundo.caixa(bx, TOPO_ESTU + .07, bz, 2.4, .14, 1.6, 0x5a3a2c)
            for dz in (-.45, 0, .45): mundo.caixa(bx, TOPO_ESTU + .15, bz + dz, 2.2, .05, .2, 0x6e4834)
            for y, c in ((.06, 0xe8e0d0), (.18, 0x9ad8b8)):
                for dz in (-.85, .85): mundo.caixa(bx, TOPO_ESTU + y, bz + dz, 2.6, .11, .1, c)
                for dx in (-1.25, 1.25): mundo.caixa(bx + dx, TOPO_ESTU + y, bz, .1, .11, 1.7, c)
            for dx in (-1.26, 1.26):
                for dz in (-.86, .86):
                    mundo.caixa(bx + dx, TOPO_ESTU + .15, bz + dz, .15, .34, .15, TEAL)
                    mundo.bola(bx + dx, TOPO_ESTU + .37, bz + dz, .07, OURO, .3, 6, 4)
            mundo.caixa(bx, TOPO_ESTU + .2, bz + .98, .05, .3, .05, 0x6b4230)
            mundo.caixa(bx, TOPO_ESTU + .36, bz + .98, .36, .2, .04, 0xf6ead0)
            col_ext(bx, bz, 1.32, .92, ytopo=TOPO_ESTU + .5)
    # fonte central, prateleiras com vasinhos, plantas penduradas e luzinhas
    mundo.torno(EX, TOPO_ESTU, -52, [(.75, 0), (.75, .42), (.62, .48), (.62, .42), (0, .42)], 0xa8a2b8, 0, 20)
    mundo.torno(EX, TOPO_ESTU + .44, -52, [(.58, 0), (0, .01)], 0x3a9ccc, .53, 20)
    mundo.torno(EX, TOPO_ESTU + .42, -52, [(.09, 0), (.07, .55), (.3, .68), (.3, .74), (0, .74)], 0x8a82a8, 0, 12)
    orb(EX, TOPO_ESTU + 1.35, -52, .1, 0x9af4ff)
    col_ext(EX, -52, .82, ytopo=TOPO_ESTU + .8)
    for sx in (-6.2, 2.2):
        for nivel in (.55, 1.15):
            mundo.caixa(sx, TOPO_ESTU + nivel, -52, .55, .06, 5.6, 0x8a6a46)
            for k in range(7):
                z = -54.4 + k * .8
                mundo.torno(sx, TOPO_ESTU + nivel + .03, z, [(.13, 0), (.17, .2), (.15, .22)], 0xc8603c, 0, 8)
                blob(sx, TOPO_ESTU + nivel + .36, z, .17, R.choice([0x3f9a50, 0x55b060, 0x7ac86a]))
                if R.random() < .6: mundo.bola(sx, TOPO_ESTU + nivel + .5, z, .055, R.choice([0xff90b0, 0xffd860, 0xc89aff]), .35, 6, 4)
        for dz in (-2.7, 2.7): mundo.caixa(sx, TOPO_ESTU + .62, -52 + dz, .08, 1.25, .08, 0x6b4230)
        col_ext(sx, -52, .34, 2.85, ytopo=TOPO_ESTU + 1.4)
    for i in range(12):
        a = i * 2 * PI / 12 + .26
        x, z = EX + math.cos(a) * ERX * .62, EZ + math.sin(a) * ERZ * .62
        y = TOPO_ESTU + PAREDE + 1.15
        mundo.caixa(x, y + .45, z, .02, .9, .02, 0x4a6a4a)
        mundo.torno(x, y - .28, z, [(.05, 0), (.2, .14), (.22, .28)], 0xc8603c, 0, 9)
        blob(x, y + .12, z, .3, R.choice([0x3f9a50, 0x55b060, 0x9ad8b8]))
        for k in range(4):
            mundo.bola(x + R.uniform(-.25, .25), y - R.uniform(.05, .4), z + R.uniform(-.25, .25), .05,
                       R.choice([0xff90b0, 0xffd860, 0xffffff]), .35, 6, 4)
    for i in range(26):
        a = i * 2 * PI / 26
        x, z = EX + math.cos(a) * ERX * .8, EZ + math.sin(a) * ERZ * .8
        mundo.bola(x, TOPO_ESTU + PAREDE + .35 + math.sin(a * 6) * .18, z, .045, 0xfff0b0, .92, 6, 4)
    banco(-2, -47.3, PI, y=TOPO_ESTU)
    # fora da estufa: poço, colmeias, girassóis, regador, lago e árvores frutíferas
    WX, WZ = 7.5, -47.5
    mundo.torno(WX, TOPO_ESTU, WZ, [(.62, 0), (.62, .6), (.5, .64), (.5, .6), (0, .6)], 0x9a96a2, 0, 12, jit=.03)
    mundo.torno(WX, TOPO_ESTU + .6, WZ, [(.5, 0), (0, 0)], 0x2a86c0, .53, 12)
    for s in (-1, 1): mundo.caixa(WX, TOPO_ESTU + 1.0, WZ + s * .55, .1, 1.0, .1, 0x6b4230)
    mundo.caixa(WX, TOPO_ESTU + 1.0, WZ, .08, .08, 1.1, 0x5a3a28)
    for s in (-1, 1):
        mundo.quad((WX - .8, TOPO_ESTU + 1.95, WZ), (WX + .8, TOPO_ESTU + 1.95, WZ),
                   (WX + .8, TOPO_ESTU + 1.4, WZ + s * .8), (WX - .8, TOPO_ESTU + 1.4, WZ + s * .8),
                   0x35a0a0 if s > 0 else 0x2a8080)
    col_ext(WX, WZ, .75, ytopo=TOPO_ESTU + 1.0)
    for hx, hz in ((-11.5, -46.5), (-12.4, -48.2)):
        mundo.caixa(hx, TOPO_ESTU + .2, hz, .16, .4, .16, 0x6b4230)
        for k in range(4): mundo.caixa(hx, TOPO_ESTU + .5 + k * .13, hz, .6, .12, .5, 0xf0d070 if k % 2 else 0xe8c050)
        mundo.caixa(hx, TOPO_ESTU + 1.05, hz, .7, .05, .6, TEAL)
        for k in range(7): mundo.bola(hx + R.uniform(-.55, .55), TOPO_ESTU + R.uniform(.5, 1.45), hz + R.uniform(-.55, .55), .025, 0xffe040, .91, 4, 3)
        col_ext(hx, hz, .42, ytopo=TOPO_ESTU + 1.1)
    for i in range(24):
        gx, gz = R.uniform(-13.5, -10.5), R.uniform(-52, -45)
        if forma.medida(ESTU, gx, gz) > .82: continue
        h = R.uniform(.95, 1.55)
        mundo.caixa(gx, TOPO_ESTU + h / 2, gz, .035, h, .035, 0x4a8a3c)
        for sgn in (-1, 1):
            mundo.tri((gx, TOPO_ESTU + h * .42, gz), (gx + sgn * .26, TOPO_ESTU + h * .54, gz + .03),
                      (gx, TOPO_ESTU + h * .47, gz), 0x4a9a44)
        for k in range(10):
            a = k * 2 * PI / 10
            mundo.tri((gx, TOPO_ESTU + h, gz), (gx + math.cos(a) * .17, TOPO_ESTU + h + math.sin(a) * .05, gz + math.sin(a) * .17),
                      (gx + math.cos(a + .6) * .17, TOPO_ESTU + h, gz + math.sin(a + .6) * .17), 0xffd020, .25)
        mundo.bola(gx, TOPO_ESTU + h, gz, .075, 0x5a3a20, 0, 7, 5, .6)
    mundo.torno(4.6, TOPO_ESTU, -45.6, [(0, 0), (.2, 0), (.18, .34), (0, .34)], 0x60b0d0, 0, 12)
    viga(mundo, (4.75, TOPO_ESTU + .18, -45.6), (5.1, TOPO_ESTU + .42, -45.6), .05, .05, 0x60b0d0)
    lago(7.8, TOPO_ESTU, -54.5, 1.6); col_ext(7.8, -54.5, 1.7, ytopo=TOPO_ESTU + .4)
    zb = forma.z_borda(ESTU, 7.8, -1)
    queda(7.8, TOPO_ESTU + .05, zb + .4, 0, -1, larg=.9)
    arvore(-11, TOPO_ESTU, -55.5, 1.15, [0xf8a8c8, 0xf090b8, 0xffc0d8])
    arvore(9.5, TOPO_ESTU, -44.8, 1.0, [0x3f9a50, 0x55b060, 0x2f8048])
    banco(5.6, -43.8, -.8, y=TOPO_ESTU); poste(-6.5, -43.5, y=TOPO_ESTU); poste(3.2, -43.5, y=TOPO_ESTU)
    espalhar(ESTU, TOPO_ESTU, [(-2, -52, 8.6), (-2, -39.5, 4), (7.5, -47.5, 2), (7.8, -54.5, 2.6), (-11.8, -47.4, 2.4)])

    # ================= ILHA DO OBSERVATÓRIO (sul) =================
    topo_ilha(OBS, TOPO_OBS, (0x4a7a8e, 0x3a6478), cor_grama=(0x5a8a9e, 0x2f5468))
    caminho(-2, 41.2, -2, 47.5, TOPO_OBS)
    OX, OZ, ORR, OALT = -2.0, 53.0, 3.4, 6.5
    # praça das constelações
    mundo.torno(-2, TOPO_OBS + .02, 44.6, [(3.3, 0), (3.15, .09), (0, .09)], 0x2a3468, .25, 36)
    estrelas_praca = [(-4.2, 43.4), (-3.1, 44.9), (-2.2, 43.9), (-1.1, 45.3), (.1, 44.2), (-3.6, 46.1), (-.4, 46.3)]
    for (x0, z0), (x1, z1) in zip(estrelas_praca, estrelas_praca[1:]):
        viga(mundo, (x0, TOPO_OBS + .13, z0), (x1, TOPO_OBS + .13, z1), .045, .02, 0x9ac8ff, .8)
    for x, z in estrelas_praca:
        mundo.bola(x, TOPO_OBS + .16, z, .09, 0xfff0d0, .92, 7, 5)
        bri.leque((x, TOPO_OBS + .18, z), (1, 0, 0), (0, 0, 1), .5, 0x2a4a7a, 0, 10)
    LM.luz(-2, TOPO_OBS + 1.8, 44.6)
    # torre de pedra azulada com janelas acesas
    mundo.torno(OX, TOPO_OBS - .1, OZ, [(ORR + .35, 0), (ORR + .3, .5), (ORR, 1.1), (ORR * .94, OALT - .5),
                                       (ORR * 1.02, OALT - .25), (ORR * 1.02, OALT)], 0x6a7a9e, 0, 28, jit=.015)
    for nivel in (1.6, 3.2, 4.8):
        mundo.torno(OX, TOPO_OBS + nivel, OZ, [(ORR * .99, 0), (ORR * 1.01, .09), (ORR * .99, .18)], 0x8a9ab8, 0, 28)
    for k in range(8):
        a = k * PI / 4 + .4
        for nivel in (2.3, 4.1, 5.7):
            if k == 2 and nivel < 3: continue   # aqui fica a porta
            x, z = OX + math.cos(a) * (ORR * .965), OZ + math.sin(a) * (ORR * .965)
            mundo.caixa(x, TOPO_OBS + nivel, z, .52, .85, .1, 0xffd890, .85, -a + PI / 2)
            mundo.caixa(x, TOPO_OBS + nivel + .48, z, .62, .1, .13, 0x4a5a7e, 0, -a + PI / 2)
    # porta em arco voltada para a praça (norte)
    mundo.caixa(OX, TOPO_OBS + 1.15, OZ - ORR + .12, 1.25, 2.3, .3, 0x3a2c4a)
    mundo.torno(OX, TOPO_OBS + 2.3, OZ - ORR + .12, [(.62, 0), (.62, .3), (0, .62)], 0x3a2c4a, 0, 14, sz=.28)
    for s in (-1, 1):
        mundo.caixa(OX + s * .78, TOPO_OBS + 1.2, OZ - ORR + .05, .28, 2.4, .42, 0x8a9ab8)
        orb(OX + s * .78, TOPO_OBS + 2.65, OZ - ORR - .15, .1, 0xffd890)
    col_ext(OX, OZ, ORR + .15, ytopo=TOPO_OBS + OALT - .6)
    CAM.append((OX - ORR - .3, OX + ORR + .3, TOPO_OBS, TOPO_OBS + OALT + 3.2, OZ - ORR - .3, OZ + ORR + .3))
    # terraço no topo da torre + cúpula de vidro e telescópio
    DY = TOPO_OBS + OALT
    mundo.torno(OX, DY - .18, OZ, [(4.65, 0), (4.65, .18), (4.45, .26), (0, .26)], 0x7a8ab0, 0, 36)
    PLATAFORMAS.append((OX - 4.5, OX + 4.5, OZ - 1.7, OZ + 1.7, DY + .08))
    PLATAFORMAS.append((OX - 1.7, OX + 1.7, OZ - 4.5, OZ + 4.5, DY + .08))
    for sx in (-1, 1):
        for sz in (-1, 1):
            PLATAFORMAS.append((OX + sx * 3.1 - 1.25, OX + sx * 3.1 + 1.25, OZ + sz * 3.1 - 1.25, OZ + sz * 3.1 + 1.25, DY + .08))
    for k in range(28):
        a = k * 2 * PI / 28
        x, z = OX + math.cos(a) * 4.5, OZ + math.sin(a) * 4.5
        mundo.caixa(x, DY + .55, z, .07, .85, .07, 0x4a5a7e)
        if k % 4 == 0: orb(x, DY + 1.1, z, .085, 0x9ac8ff, halo=False)
        a1 = (k + 1) * 2 * PI / 28
        viga(mundo, (x, DY + .95, z), (OX + math.cos(a1) * 4.5, DY + .95, OZ + math.sin(a1) * 4.5), .05, .06, OURO)
    for j in range(6):
        f0, f1 = j / 6, (j + 1) / 6
        k0, k1 = math.cos(f0 * PI / 2), math.cos(f1 * PI / 2)
        y0, y1 = math.sin(f0 * PI / 2) * 3.1, math.sin(f1 * PI / 2) * 3.1
        for i in range(28):
            a0, a1 = i * 2 * PI / 28, (i + 1) * 2 * PI / 28
            am = (a0 + a1) / 2
            fenda = abs((am - PI / 4 + PI) % (2 * PI) - PI) < .16   # fenda do telescópio (sudeste)
            if not fenda and j < 5:
                vidro.quad((OX + math.cos(a0) * 3.25 * k0, DY + .1 + y0, OZ + math.sin(a0) * 3.25 * k0),
                           (OX + math.cos(a1) * 3.25 * k0, DY + .1 + y0, OZ + math.sin(a1) * 3.25 * k0),
                           (OX + math.cos(a1) * 3.25 * k1, DY + .1 + y1, OZ + math.sin(a1) * 3.25 * k1),
                           (OX + math.cos(a0) * 3.25 * k1, DY + .1 + y1, OZ + math.sin(a0) * 3.25 * k1), 0x8ab8e8)
            if i % 2 == 0 and not fenda:
                viga(mundo, (OX + math.cos(a0) * 3.28 * k0, DY + .1 + y0, OZ + math.sin(a0) * 3.28 * k0),
                     (OX + math.cos(a0) * 3.28 * k1, DY + .1 + y1, OZ + math.sin(a0) * 3.28 * k1), .07, .07, 0x4a5a7e)
    for k in range(14):
        a = k * 2 * PI / 14
        x, z = OX + math.cos(a) * 3.3, OZ + math.sin(a) * 3.3
        col_ext(x, z, .4, ytopo=DY + 2.6)
    orb(OX, DY + 3.75, OZ, .18, 0x9ac8ff); LM.luz(OX, DY + 2.2, OZ)
    # telescópio apontado para o céu, saindo pela fenda
    tx, tz = OX + 1.5, OZ + 1.5
    mundo.torno(tx, DY + .05, tz, [(.55, 0), (.42, .5), (.3, 1.0)], 0x4a5a7e, 0, 12)
    col_ext(tx, tz, .55, ytopo=DY + 1.1)
    dirx, dirz = .62, .62
    viga(mundo, (tx - dirx * .8, DY + .95, tz - dirz * .8), (tx + dirx * 2.6, DY + 3.1, tz + dirz * 2.6), .52, .52, 0xb8c4dc)
    viga(mundo, (tx + dirx * 1.9, DY + 2.62, tz + dirz * 1.9), (tx + dirx * 2.75, DY + 3.22, tz + dirz * 2.75), .66, .66, OURO)
    orb(tx + dirx * 2.85, DY + 3.3, tz + dirz * 2.85, .2, 0x9af4ff)
    viga(mundo, (tx - dirx * .8, DY + .95, tz - dirz * .8), (tx - dirx * 1.25, DY + .68, tz - dirz * 1.25), .2, .2, 0x4a5a7e)
    banco(OX - 3.4, OZ + 2.6, 2.2, y=DY + .08)
    # escada em espiral por fora da torre até o terraço
    for i in range(13):
        a = PI * .95 + i * .42
        x, z = OX + math.cos(a) * 4.35, OZ + math.sin(a) * 4.35
        y = TOPO_OBS + .55 * (i + 1)
        mundo.caixa(x, y - .28, z, 1.65, .56, 1.65, R.choice([0x7a8ab0, 0x6a7a9e, 0x8a9ab8]))
        mundo.caixa(x, y + .02, z, 1.72, .07, 1.72, 0xaab8d4, .3)
        PLATAFORMAS.append((x - .85, x + .85, z - .85, z + .85, y + .06))
        if i % 3 == 0:
            xo, zo = OX + math.cos(a) * 5.25, OZ + math.sin(a) * 5.25
            mundo.caixa(xo, y + .45, zo, .08, .9, .08, 0x4a5a7e)
            orb(xo, y + 1.0, zo, .085, 0xffd890, halo=False)
    # esfera armilar, fogueira, lago e árvores de cristal
    AX, AZ = 6.5, 46.5
    mundo.torno(AX, TOPO_OBS, AZ, [(.7, 0), (.5, .35), (.22, 1.0), (.3, 1.15)], 0x8a9ab8, 0, 14)
    col_ext(AX, AZ, .72, ytopo=TOPO_OBS + 1.2)
    for eixo, cor in (((1, 0, 0), OURO), ((0, 0, 1), 0x9ac8ff), ((.7, 0, .7), 0xc8a8ff)):
        ant = None
        for i in range(25):
            a = i * 2 * PI / 24
            p = (AX + eixo[0] * math.cos(a) * 1.05, TOPO_OBS + 2.25 + math.sin(a) * 1.05, AZ + eixo[2] * math.cos(a) * 1.05)
            if ant: viga(mundo, ant, p, .05, .05, cor, .6)
            ant = p
    orb(AX, TOPO_OBS + 2.25, AZ, .24, 0xffe8b0); LM.luz(AX, TOPO_OBS + 2.4, AZ)
    FX, FZ = -9.5, 46.5
    for i in range(10):
        a = i * PI / 5
        mundo.bola(FX + math.cos(a) * .5, TOPO_OBS + .08, FZ + math.sin(a) * .5, .14, 0x8a92a8, seg=6, stk=4)
    for a in (0, 1.05, 2.1): mundo.caixa(FX, TOPO_OBS + .11, FZ, .78, .1, .12, 0x5a3428, ang=a)
    for h, r, c in ((.8, .23, 0xff6020), (.58, .17, 0xffa030), (.38, .11, 0xffe070)):
        mundo.torno(FX, TOPO_OBS + .1, FZ, [(r * .6, 0), (r, .1), (0, h)], c, 1, 7, jit=.2)
    bri.leque((FX, TOPO_OBS + .5, FZ), (1, 0, 0), (0, 1, 0), 1.6, 0x6a2c08, 0)
    bri.leque((FX, TOPO_OBS + .05, FZ), (1, 0, 0), (0, 0, 1), 2.5, 0x401c08, 0, 24)
    for x, z, a in ((-10.7, 47.6, -.8), (-8.2, 47.7, .8)):
        mundo.caixa(x, TOPO_OBS + .23, z, 1.25, .3, .36, 0x7a4a34, ang=a)
    col_ext(FX, FZ, .62, ytopo=TOPO_OBS + .8); LM.luz(FX, TOPO_OBS + .9, FZ)
    lago(-10, TOPO_OBS, 56.5, 1.55); col_ext(-10, 56.5, 1.65, ytopo=TOPO_OBS + .4)
    zb = forma.z_borda(OBS, -10, 1)
    queda(-10, TOPO_OBS + .05, zb - .4, 0, 1, larg=.85)
    cluster(7.5, TOPO_OBS, 57.5, 1.15, [0x7a9aff, 0x50e0ff, 0xc8a8ff])
    cluster(-11.5, TOPO_OBS, 51, .85, [0x50e0ff, 0x7a9aff, 0xb8f8ff])
    arvore(8.5, TOPO_OBS, 51.5, 1.05, [0x3a7a8e, 0x4a8aae, 0x2f6478])
    banco(3.5, 43.2, 2.8, y=TOPO_OBS); poste(-6.8, 42.8, y=TOPO_OBS); poste(2.8, 47.8, y=TOPO_OBS)
    espalhar(OBS, TOPO_OBS, [(-2, 53, 6.4), (-2, 44.6, 4.2), (-2, 40, 4), (6.5, 46.5, 2.2), (-9.5, 46.5, 2.2), (-10, 56.5, 2.6)])
