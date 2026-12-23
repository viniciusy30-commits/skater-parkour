# -*- coding: utf-8 -*-
"""Gramado da árvore grande: cerejeiras menores, no mesmo estilo dela, espalhadas, com flores no pé."""
import math, random

# x, z, tamanho, cor da copa (espalhadas sem padrão, longe do balanço, do piquenique e dos caminhos)
ARVORES = ((1.8, -21.0, 1.15, 0), (7.2, -22.0, .85, 2), (13.0, -20.6, 1.25, 1), (18.8, -18.0, .95, 0),
           (22.8, -12.8, 1.2, 3), (24.0, -6.2, .9, 1), (21.2, -1.0, 1.2, 0), (17.2, -13.8, .8, 2),
           (19.8, -7.6, .95, 3), (2.6, -16.4, .95, 1), (1.4, -9.6, .8, 2), (16.6, -1.6, .9, 3),
           (12.8, .2, .72, 1), (9.4, -17.4, .75, 3), (23.4, 3.0, .75, 2), (14.6, -16.8, .7, 0))
MIOLOS = ((0xf08fb8, 0xffa6c8), (0xd48fe8, 0xc9a2ff), (0xffe3ee, 0xffd0e4), (0xe985b0, 0xf58ab5))
CASCA, CASCA_E = 0x6f4a3e, 0x54362c


def arvores(m, I, y, tubo, bez, tufo, folha, col):
    """usa as mesmas peças da árvore grande (casca com sulcos, copa de folhas e flores, cachos com lanterninha)"""
    r = random.Random(3131)
    VENTO = 0.0392
    for x, z, s, c in ARVORES:
        f = r.uniform(0, 6.28)
        topo = (x + .25 * s * math.cos(f), y + 2.5 * s, z + .25 * s * math.sin(f))
        tronco = bez((x, y - .1, z), (x - .25 * s * math.cos(f), y + .9 * s, z - .25 * s * math.sin(f)),
                     (x + .4 * s * math.cos(f), y + 1.7 * s, z + .4 * s * math.sin(f)), topo, 9)
        tubo(tronco, [s * (.34 - .2 * (i / 9) ** .6) for i in range(10)], CASCA, 9)
        for i in range(5):                                        # raízes
            a = f + i * 6.283 / 5
            tubo(bez((x, y + .45 * s, z), (x + .2 * s * math.cos(a), y + .1, z + .2 * s * math.sin(a)),
                     (x + .45 * s * math.cos(a), y + .08, z + .45 * s * math.sin(a)),
                     (x + .75 * s * math.cos(a), y - .05, z + .75 * s * math.sin(a)), 4), [.15 * s, .11 * s, .08 * s, .05 * s, .02], CASCA_E, 5)
        copas = [(topo[0], y + 3.55 * s, topo[2], 1.15 * s)]
        for i in range(5):
            a = f + i * 6.283 / 5 + r.uniform(-.3, .3); d = s * r.uniform(1.2, 1.6)
            p = (x + d * math.cos(a), y + s * r.uniform(2.6, 3.1), z + d * math.sin(a))
            o = tronco[5 + i % 4]
            tubo(bez(o, (o[0], o[1] + .5 * s, o[2]), ((o[0] + p[0]) / 2, p[1] + .2 * s, (o[2] + p[2]) / 2), p, 6),
                 [s * (.13 - .016 * j) for j in range(7)], CASCA, 5)
            copas.append((p[0], p[1] + .2 * s, p[2], s * r.uniform(.82, 1.0)))
        for cx, cy, cz, R in copas:
            tufo(cx, cy, cz, R, r.choice(MIOLOS[c]))
        for cx, cy, cz, R in copas[1:]:                           # cachos pendentes
            for _ in range(3):
                a = math.atan2(cz - z, cx - x) + r.uniform(-1.0, 1.0)
                px, pz, alto = cx + R * .75 * math.cos(a), cz + R * .75 * math.sin(a), cy - R * .3
                comp = s * r.uniform(.5, 1.2); cor = r.choice(MIOLOS[c])
                for ex, ez in ((.012, 0), (0, .012)):
                    m.quad((px - ex, alto, pz - ez), (px + ex, alto, pz + ez),
                           (px + ex, alto - comp, pz + ez), (px - ex, alto - comp, pz - ez), 0x8a5a4c, VENTO)
                for j in range(int(comp / .12)):
                    folha(px + r.uniform(-.07, .07), alto - j * .12, pz + r.uniform(-.07, .07), .13 - .04 * j * .12 / comp, cor, VENTO, 1.0)
                if r.random() < .6: m.bola(px, alto - comp - .04, pz, .055, 0xfff2a8, .9, 5, 3)
        for i in range(int(45 * s)):                              # pétalas no chão
            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 2.3 * s
            folha(x + d * math.cos(a), y + .04, z + d * math.sin(a), .09, r.choice(MIOLOS[c]), 0, 0)
        col(x, z, .34 * s, ytopo=y + 2.5 * s)


def corredores():
    """sem capim do quintal dentro do tronco"""
    return [(x, z, .5 * s) for x, z, s, _ in ARVORES]


def plantar(J):
    """J = módulo jardins: flores no pé das árvores e touceiras soltas pelo gramado"""
    import caminho, biblioteca, ilha_nova, balanco, piquenique
    R = J.R
    rotas = caminho.rotas(ilha_nova, biblioteca)
    vias = (rotas['biblio'], list(rotas['tronco']) + list(rotas['casa'][1:]), caminho.rota_fundos())

    def livre(x, z):
        return (all(J.dist_linha(v, x, z) > 1.5 + caminho.MEIO_FIO_L + .35 for v in vias)
                and all(ilha_nova.nivel(x + a, z + b) == 1 for a, b in ((1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)))
                and not (abs(x - piquenique.PX) < 4.0 and abs(z - piquenique.PZ) < 3.2)
                and math.hypot(x - balanco.CX, z - balanco.CZ) > 2.4 and math.hypot(x - 11.6, z + 8.0) > 3.5
                and math.hypot(x - biblioteca.CX, z - biblioteca.CZ) > 21.5)

    for x, z, s, _ in ARVORES:
        for k in range(14):
            a = k * 6.283 / 14 + R.uniform(-.25, .25); d = s * R.uniform(.7, 1.9)
            px, pz = x + d * math.cos(a), z + d * math.sin(a)
            if livre(px, pz): J.macico(px, pz, 1 if k % 3 else 2)
    feitas, tent = [], 0                                          # touceiras espalhadas
    while len(feitas) < 34 and tent < 3000:
        tent += 1
        x, z = R.uniform(-.5, 26.0), R.uniform(-23.0, 3.0)
        if not livre(x, z) or any(math.hypot(x - a, z - b) < 2.6 for a, b in feitas): continue
        if any(math.hypot(x - a, z - b) < 1.8 for a, b, _, _ in ARVORES): continue
        feitas.append((x, z))
        for k in range(R.randint(4, 8)):
            px, pz = x + R.uniform(-.8, .8), z + R.uniform(-.7, .7)
            if livre(px, pz): J.macico(px, pz, 1 if k else 2)
