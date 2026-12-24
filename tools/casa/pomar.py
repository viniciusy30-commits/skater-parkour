# -*- coding: utf-8 -*-
"""Gramado da árvore grande: cerejeiras menores, no mesmo estilo dela, espalhadas, com flores no pé."""
import math, random
import numpy as np

# x, z, tamanho, cor da copa (espalhadas sem padrão, longe do balanço, do piquenique e dos caminhos)
ARVORES = ((1.8, -21.0, 1.15, 0), (7.2, -22.0, .85, 2), (13.0, -20.6, 1.25, 1), (18.8, -18.0, .95, 0),
           (22.8, -12.8, 1.2, 3), (24.0, -6.2, .9, 1), (21.2, -1.0, 1.2, 0), (17.2, -13.8, .8, 2),
           (19.8, -7.6, .95, 3), (2.6, -16.4, .95, 1), (1.4, -9.6, .8, 2), (16.6, -1.6, .9, 3),
           (12.8, .2, .72, 1), (9.4, -17.4, .75, 3), (26.0, -.4, .75, 2), (14.6, -16.8, .7, 0),
           # jardins da casa: atrás (perto da cerca), no lado da fonte e no lado da frente
           (-29.8, -.9, .78, 0), (-30.7, -6.0, .7, 2), (-29.3, -11.8, .85, 1), (-25.2, -16.5, .9, 0), (-19.8, -20.2, .78, 3),
           (-9.2, -21.6, .85, 2), (-4.6, -19.6, .72, 1), (-20.4, 11.3, .8, 1), (-13.9, 12.0, .75, 0), (-8.1, 11.0, .68, 3))
TONS = ((0xd9679a, 0xf794bc, 0xffd0e2), (0x9a6fcb, 0xc39bee, 0xe8d6ff), (0xe59ab8, 0xffc9dc, 0xfff0f5), (0xcc5f8c, 0xee86ad, 0xffc2d8))
CASCA, CASCA_E = 0x6f4a3e, 0x54362c


def _unit(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / l, v[1] / l, v[2] / l)


def _icosfera():
    """icosaedro subdividido uma vez: 42 vértices, 80 faces"""
    t = (1 + 5 ** .5) / 2
    V = [_unit(v) for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                            (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
    F = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
         (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5),
         (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
    meio, faces = {}, []

    def M(i, j):
        k = (min(i, j), max(i, j))
        if k not in meio:
            meio[k] = len(V); V.append(_unit(tuple(V[i][n] + V[j][n] for n in range(3))))
        return meio[k]
    for i, j, k in F:
        a, b, c = M(i, j), M(j, k), M(k, i)
        faces += [(i, a, c), (j, b, a), (k, c, b), (a, b, c)]
    return V, faces


ICO_V, ICO_F = _icosfera()


def _mistura(a, b, t):
    t = min(1.0, max(0.0, t))
    return sum(int((a >> k & 255) * (1 - t) + (b >> k & 255) * t) << k for k in (0, 8, 16))


def _flor(m, p, n, t, miolo, petala, giro, e=.0392):
    """florzinha de cinco pétalas separadas, miolo mais forte e pontas claras"""
    n = _unit(n)
    u = _unit((-n[2], 0.0, n[0])) if abs(n[1]) < .9 else (1.0, 0.0, 0.0)
    w = (n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0])

    def q(a, d, sobe): return tuple(p[k] + d * (math.cos(a) * u[k] + math.sin(a) * w[k]) + sobe * n[k] for k in range(3))
    for i in range(5):
        a = giro + i * 6.283 / 5
        esq, ponta, dir_ = q(a - .5, t * .66, t * .2), q(a, t, t * .34), q(a + .5, t * .66, t * .2)
        for x, y_, z_ in (((p, miolo), (esq, petala), (ponta, petala)), ((p, miolo), (ponta, petala), (dir_, petala))):
            for v, c in (x, y_, z_): m.vert(v, c, e, n)


def _tufinho(m, r, c, raio, fora, base, escura, clara, e=.0392, corta=True):
    """tufo fofo e irregular: escuro na parte de dentro da copa, claro na parte de fora e de cima"""
    vs = []
    for d in ICO_V:
        k = raio * r.uniform(.8, 1.22)
        p = (c[0] + d[0] * k, c[1] + d[1] * k * .86, c[2] + d[2] * k)
        fr = d[0] * fora[0] + d[1] * fora[1] + d[2] * fora[2]
        cor = _mistura(base, escura, -fr * 1.1 + max(0.0, -d[1]) * .55)
        cor = _mistura(cor, clara, fr * .45 + d[1] * .35 + r.uniform(-.3, .3))
        vs.append((p, _unit((d[0] * .75 + fora[0] * .8, d[1] * .75 + fora[1] * .8 + .15, d[2] * .75 + fora[2] * .8)), cor))
    for f in ICO_F:
        if corta and sum(ICO_V[i][k] * fora[k] for i in f for k in range(3)) < -1.5: continue     # face escondida dentro da copa
        for i in f:
            p, n, cor = vs[i]; m.vert(p, cor, e, n)


def _copa(m, r, copas, tons, cy, s):
    """copa cheia como algodão-doce: muitos tufos pequenos na casca de cada volume, flores miúdas por cima e
    cachinhos colados na borda de baixo"""
    fundo, meio, claro = tons

    def tom(py):
        t = (py - (cy - .8 * s)) / (2.2 * s)
        return _mistura(fundo, meio, t * 2) if t < .5 else _mistura(meio, claro, (t - .5) * 1.5)

    def escondido(p, i, folga=.86):
        return any(j != i and (p[0] - o[0]) ** 2 + ((p[1] - o[1]) / .8) ** 2 + (p[2] - o[2]) ** 2 < (folga * o[3]) ** 2
                   for j, o in enumerate(copas))

    def flores(c, raio, fora, n):
        for _ in range(n):
            d = _unit((fora[0] + r.uniform(-.9, .9), fora[1] + r.uniform(-.5, 1.0), fora[2] + r.uniform(-.9, .9)))
            p = (c[0] + d[0] * raio * 1.16, c[1] + d[1] * raio, c[2] + d[2] * raio * 1.16)
            branca = r.random() < .42
            _flor(m, p, d, r.uniform(.075, .11) * (.5 + .5 * s), _mistura(tons[0], 0xd9486f, .35),
                  0xfff6fa if branca else _mistura(claro, 0xffffff, r.uniform(0, .35)), r.uniform(0, 6.28))

    for i, (x, py, z, R) in enumerate(copas):
        _tufinho(m, r, (x, py, z), R * .7, (0.0, .3, 0.0), _mistura(tom(py), fundo, .5), fundo, meio, corta=False)   # miolo que fecha os vãos
        total = 26
        for k in range(total):
            v = 1 - 1.72 * (k + .5) / total; h = math.sqrt(1 - v * v); a = k * 2.39996 + i * 1.3
            fora = (h * math.cos(a), v, h * math.sin(a))
            p = (x + R * .8 * fora[0], py + R * .7 * fora[1], z + R * .8 * fora[2])
            if escondido(p, i): continue
            raio = R * r.uniform(.23, .34)
            _tufinho(m, r, p, raio, fora, tom(p[1] + r.uniform(-.25, .25) * s), fundo, claro)
            flores(p, raio, fora, 2)
        for k in range(4):                                        # cachinhos: três tufos encostados, cada vez menores
            a = k * 6.283 / 4 + i + r.uniform(-.3, .3)
            px, ph, pz = x + R * .76 * math.cos(a), py - R * .42, z + R * .76 * math.sin(a)
            if escondido((px, ph - .1, pz), i, .98): continue
            raio = R * r.uniform(.13, .16)
            for j in range(3):
                q = (px + r.uniform(-.03, .03), ph, pz + r.uniform(-.03, .03))
                _tufinho(m, r, q, raio, (math.cos(a), -.1, math.sin(a)), tom(ph + .7 * s - j * .1), meio, claro)
                if j < 2: flores(q, raio, (math.cos(a), 0.0, math.sin(a)), 1)
                ph -= raio * 1.15; raio *= .74


def copa_grande(m, volumes, baixo, alto, semente=77):
    """copa da árvore gigante com os mesmos tufos, florzinhas e cachinhos das pequenas.
    volumes: (x, y, z, raio, tom); o que fica dentro do volume vizinho não é desenhado"""
    r = random.Random(semente)

    def dentro(p, i, folga):
        return any(j != i and (p[0] - o[0]) ** 2 + ((p[1] - o[1]) / .75) ** 2 + (p[2] - o[2]) ** 2 < (folga * o[3]) ** 2
                   for j, o in enumerate(volumes))

    for i, (x, py, z, R, c) in enumerate(volumes):
        fundo, meio, claro = TONS[c]

        def tom(h):
            t = (h - baixo) / (alto - baixo)
            return _mistura(fundo, meio, t * 2) if t < .5 else _mistura(meio, claro, (t - .5) * 1.5)

        def flores(q, raio, fora, n):
            for _ in range(n):
                d = _unit((fora[0] + r.uniform(-.9, .9), fora[1] + r.uniform(-.6, .9), fora[2] + r.uniform(-.9, .9)))
                p = (q[0] + d[0] * raio * 1.16, q[1] + d[1] * raio, q[2] + d[2] * raio * 1.16)
                _flor(m, p, d, r.uniform(.085, .12), _mistura(fundo, 0xd9486f, .35),
                      0xfff6fa if r.random() < .42 else _mistura(claro, 0xffffff, r.uniform(0, .35)), r.uniform(0, 6.28))

        if not dentro((x, py, z), i, .55):
            _tufinho(m, r, (x, py, z), R * .66, (0.0, .3, 0.0), _mistura(tom(py), fundo, .5), fundo, meio, corta=False)
        total = int(21 * R * R)
        for k in range(total):
            v = 1 - 1.8 * (k + .5) / total; h = math.sqrt(1 - v * v); a = k * 2.39996 + i * 1.3
            fora = (h * math.cos(a), v, h * math.sin(a))
            p = (x + R * .82 * fora[0], py + R * .66 * fora[1], z + R * .82 * fora[2])
            if dentro(p, i, .82): continue
            raio = r.uniform(.27, .39)
            _tufinho(m, r, p, raio, fora, tom(p[1] + r.uniform(-.3, .3)), fundo, claro)
            flores(p, raio, fora, 1 if k % 2 else 2)
        for k in range(3):                                        # cachinhos na borda de baixo
            a = k * 6.283 / 3 + i + r.uniform(-.3, .3)
            px, ph, pz = x + R * .76 * math.cos(a), py - R * .45, z + R * .76 * math.sin(a)
            if dentro((px, ph - .2, pz), i, .95): continue
            raio = r.uniform(.19, .24)
            for j in range(3):
                q = (px + r.uniform(-.04, .04), ph, pz + r.uniform(-.04, .04))
                _tufinho(m, r, q, raio, (math.cos(a), -.1, math.sin(a)), tom(ph + 1.0 - j * .15), meio, claro)
                if j < 2: flores(q, raio, (math.cos(a), 0.0, math.sin(a)), 1)
                ph -= raio * 1.15; raio *= .76


def arvores(m, I, y, tubo, bez, tufo, folha, col):
    """tronco e galhos no jeito da árvore grande; copa redonda e macia de florzinhas"""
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
        cy = y + 3.35 * s
        copas = [(x, cy + .95 * s, z, .95 * s)]                    # copa redonda: um tufo no alto, seis em volta em alturas diferentes
        for i in range(6):
            a = f + i * 6.283 / 6 + r.uniform(-.2, .2)
            alt = (.2 if i % 2 else -.3) + r.uniform(-.1, .1)
            copas.append((x + 1.08 * s * math.cos(a), cy + s * alt, z + 1.08 * s * math.sin(a), s * r.uniform(.74, .9)))
        for i in range(3):
            a = f + .5 + i * 6.283 / 3
            copas.append((x + .58 * s * math.cos(a), cy + .66 * s, z + .58 * s * math.sin(a), .8 * s))
        for p in copas[1:7:2] + copas[2:7:2]:                      # galhos entrando em cada tufo
            o = tronco[5 + int(r.random() * 4)]
            tubo(bez(o, (o[0], o[1] + .5 * s, o[2]), ((o[0] + p[0]) / 2, p[1] - .1 * s, (o[2] + p[2]) / 2), p[:3], 6),
                 [s * (.13 - .017 * j) for j in range(7)], CASCA, 5)
        n0 = len(m.v)
        _copa(m, r, copas, TONS[c], cy, s)
        m.raw.append(np.array(m.v[n0:], '<f4')); del m.v[n0:]     # guarda em bloco compacto (o gerador estourava a memória)
        for i in range(int(45 * s)):                              # pétalas no chão
            a, d = r.uniform(0, 6.28), math.sqrt(r.random()) * 2.3 * s
            folha(x + d * math.cos(a), y + .04, z + d * math.sin(a), .09, r.choice(TONS[c]), 0, 0)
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
        if x < -2: continue                                       # nos jardins da casa o canteiro já é cheio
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
