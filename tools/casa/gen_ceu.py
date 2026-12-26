# -*- coding: utf-8 -*-
"""Disposição do céu -> assets/g/ceu.json (astros) e ceu.bin (estrelas e constelações). Uso: python3 gen_ceu.py"""
import os, math, json, struct
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g')
POLO = np.array((.35, .82, .45)); POLO /= np.linalg.norm(POLO)

# (imagem, azimute, elevação, raio angular em graus, rotação, brilho)
OBJETOS = [
    ('galaxia', 304.5, 7, 15, 0, 1.0), ('barrada', 75, -40, 16, .4, .95), ('sombrero', 215, -24, 13, 0, 1.0),
    ('anelgal', 5, 52, 6, .5, 1.0), ('nebulosa', 200, 48, 20, 0, 1.0), ('pilares', 265, -32, 19, 0, 1.0),
    ('olho', 125, 46, 4.6, -.4, .95), ('plejades', 35, 10, 8, 0, 1.0),
]
# nome, textura, az, el, raio, tipo (0 rochoso/gasoso, 1 Terra, 2 anéis), inclinação do eixo, rotação do eixo, giro rad/s, luz, atmosfera
def P(nome, tex, az, el, raio, tipo, inc, pa, giro, luz, atm):
    l = np.array(luz, float); l /= np.linalg.norm(l)
    return dict(nome=nome, tex=tex, az=az, el=el, raio=raio, tipo=tipo, inc=inc, pa=pa, giro=giro, luz=[round(float(v), 4) for v in l], atm=atm)


PLANETAS = [
    P('lua', 'lua', 55, 30, 5.8, 0, .12, -.15, .006, (-.72, .30, .62), (.10, .12, .18)),
    P('mercurio', 'mercurio', 325, 33, 1.3, 0, .05, 0, .02, (.85, .2, .48), (.10, .08, .06)),
    P('venus', 'venus', 285, 24, 2.0, 0, .05, .1, .05, (-.8, .1, .55), (.95, .72, .36)),
    P('terra', 'terra', 20, -26, 9.0, 1, .40, -.35, .025, (-.75, .35, .50), (.25, .55, 1.0)),
    P('marte', 'marte', 100, 20, 2.9, 0, .42, .3, .03, (.55, .25, .80), (.75, .35, .20)),
    P('jupiter', 'jupiter', 150, 27, 6.0, 0, .06, -.2, .05, (-.55, .2, .80), (.55, .42, .30)),
    P('saturno', 'saturno', 241.6, 13, 4.5, 2, .46, -.32, .045, (-.70, .42, .55), (.55, .46, .28)),
    P('urano', 'urano', 170, -20, 3.0, 0, 1.45, .35, .03, (.6, .3, .74), (.35, .80, .85)),
    P('netuno', 'netuno', 123, -30, 3.0, 0, .48, .25, .035, (-.6, .4, .7), (.20, .35, .95)),
]
# de qual planeta, distância (em raios dele), período (s), raio (graus), textura, cor, fase, achatamento da órbita
LUAS = [
    ('jupiter', 1.55, 38, .20, 'venus', (1.0, .86, .55), 0.4, .10), ('jupiter', 2.05, 61, .17, 'lua', (.92, .95, 1.0), 2.7, .11),
    ('jupiter', 2.75, 97, .27, 'mercurio', (1.0, .95, .88), 4.1, .12), ('jupiter', 3.60, 150, .24, 'mercurio', (.75, .70, .66), 5.6, .13),
    ('terra', 1.75, 120, 1.25, 'lua', (1.0, 1.0, 1.0), 2.4, .35), ('saturno', 2.85, 85, .30, 'venus', (1.0, .80, .50), 1.0, .28),
    ('marte', 1.9, 30, .16, 'mercurio', (.8, .72, .66), 3.3, .3), ('netuno', 2.0, 75, .30, 'lua', (.95, .86, .86), .8, .5),
]
# constelações: (nome, az, el, estrelas (AR em horas, declinação, magnitude), linhas)
CONST = [
    ('Órion', 8, 19, [(5.919, 7.41, .5), (5.242, -8.20, .1), (5.419, 6.35, 1.6), (5.796, -9.67, 2.1), (5.679, -1.94, 1.8), (5.604, -1.20, 1.7),
                      (5.533, -.30, 2.2), (5.586, 9.93, 3.4)], '0-7 7-2 0-4 2-6 4-5 5-6 4-3 6-1 3-1'),
    ('Cruzeiro do Sul', 185, 10, [(12.443, -63.10, .8), (12.795, -59.69, 1.3), (12.519, -57.11, 1.6), (12.252, -58.75, 2.8), (12.356, -60.40, 3.6)], '0-2 1-3'),
    ('Escorpião', 345, -14, [(16.091, -19.81, 2.6), (16.006, -22.62, 2.3), (15.981, -26.11, 2.9), (16.353, -25.59, 2.9), (16.490, -26.43, 1.0),
                             (16.598, -28.22, 2.8), (16.836, -34.29, 2.3), (16.865, -38.05, 3.0), (16.910, -42.36, 3.6), (17.203, -43.24, 3.3),
                             (17.622, -43.00, 1.9), (17.793, -40.13, 3.0), (17.708, -39.03, 2.4), (17.560, -37.10, 1.6), (17.513, -37.30, 2.7)],
     '0-1 1-2 1-3 3-4 4-5 5-6 6-7 7-8 8-9 9-10 10-11 11-12 12-13 13-14'),
    ('Ursa Maior', 80, 50, [(11.062, 61.75, 1.8), (11.031, 56.38, 2.4), (11.897, 53.69, 2.4), (12.257, 57.03, 3.3), (12.900, 55.96, 1.8),
                            (13.399, 54.93, 2.2), (13.792, 49.31, 1.9)], '0-1 1-2 2-3 3-0 3-4 4-5 5-6'),
    ('Cassiopeia', 255, 42, [(.153, 59.15, 2.3), (.675, 56.54, 2.2), (.945, 60.72, 2.5), (1.430, 60.24, 2.7), (1.907, 63.67, 3.4)], '0-1 1-2 2-3 3-4'),
    ('Cisne', 136, 16, [(20.690, 45.28, 1.25), (20.371, 40.26, 2.2), (20.770, 33.97, 2.5), (19.750, 45.13, 2.9), (19.512, 27.96, 3.1)], '0-1 1-4 3-1 1-2'),
    ('Leão', 222, 24, [(10.139, 11.97, 1.4), (10.122, 16.76, 3.5), (10.333, 19.84, 2.0), (10.278, 23.42, 3.4), (9.880, 26.01, 3.9), (9.764, 23.77, 3.0),
                       (11.235, 20.52, 2.6), (11.237, 15.43, 3.3), (11.818, 14.57, 2.1)], '0-1 1-2 2-3 3-4 4-5 2-6 6-8 8-7 7-0 6-7'),
    ('Gêmeos', 300, 46, [(7.577, 31.89, 1.6), (7.755, 28.03, 1.1), (6.629, 16.40, 1.9), (6.733, 25.13, 3.0), (6.383, 22.51, 2.9), (7.335, 21.98, 3.5),
                         (7.068, 20.57, 3.9), (6.248, 22.51, 3.3)], '0-1 0-3 3-4 4-7 1-5 5-6 6-2'),
]


def direcao(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array((math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)))


def base(d):
    r = np.cross(d, (0, 1, 0)); r /= np.linalg.norm(r)
    return r, np.cross(r, d)


def rgb(h):
    return np.array(((h >> 16) & 255, (h >> 8) & 255, h & 255)) / 255


def main():
    r = np.random.RandomState(7)
    est = []                                  # direção, cor, tamanho em px (tela de 1080), fase
    tons = [rgb(h) for h in (0xffffff, 0xbfd4ff, 0x9ab4ff, 0xfff2d8, 0xffd9a8, 0xffb088)]
    for i in range(15000):
        if i % 3 == 0:
            d = r.randn(3)
        else:                                 # dois terços na faixa da Via Láctea
            d = r.randn(3); d -= POLO * (d @ POLO); d /= np.linalg.norm(d); d += POLO * r.laplace(0, .09)
        d /= np.linalg.norm(d)
        m = r.rand()
        est.append((d, tons[r.randint(6)] * (.35 + .65 * m ** 2), 1.7 + 3.6 * m ** 7, r.rand() * 6.283))
    for i in range(70):                       # as mais brilhantes, com halo e raios
        d = r.randn(3); d /= np.linalg.norm(d)
        est.append((d, tons[r.randint(5)], 11 + 20 * r.rand() ** 3, r.rand() * 6.283))
    linhas = []
    nomes = []
    for nome, az, el, lista, lig in CONST:
        v = [direcao(ar * 15, dec) for ar, dec, _ in lista]     # aqui "az" é a ascensão reta
        c = sum(v); c /= np.linalg.norm(c)
        a = math.atan2(c[2], c[0])
        leste = np.array((-math.sin(a), 0, math.cos(a))); norte = np.cross(leste, c)
        if norte[1] < 0: norte = -norte
        d = direcao(az, el); dr, du = base(d)
        pos = []
        for k, p in enumerate(v):
            x = -(p @ leste) / (p @ c); y = (p @ norte) / (p @ c)    # visto de dentro: o leste fica à esquerda
            q = d + dr * x + du * y; q /= np.linalg.norm(q); pos.append(q)
            mag = lista[k][2]
            cor = rgb(0xffa878) if (nome == 'Órion' and k == 0) or (nome == 'Escorpião' and k == 4) else rgb(0xd8e8ff)
            est.append((q, cor, max(17.0, 38 - 7.0 * mag), r.rand() * 6.283))
        raio = max(math.degrees(math.acos(min(1, p @ d))) for p in pos)
        nomes.append((nome, az, el, round(raio, 2)))
        for par in lig.split():
            i, j = map(int, par.split('-'))
            A, B = pos[i], pos[j]
            lado = np.cross(A, B); lado /= np.linalg.norm(lado); lado *= math.radians(.15)
            corta = (B - A) * min(.2, math.radians(.7) / np.linalg.norm(B - A))   # não encosta nas estrelas
            a0, b0 = A + corta, B - corta
            q = [(a0 - lado, -1, 0), (a0 + lado, 1, 0), (b0 + lado, 1, 1), (a0 - lado, -1, 0), (b0 + lado, 1, 1), (b0 - lado, -1, 1)]
            linhas += q
    with open(os.path.join(OUT, 'ceu.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(est)))
        for d, c, s, fase in est:
            f.write(struct.pack('<8f', *d, *c, s, fase))
        f.write(struct.pack('<i', len(linhas)))
        for p, lado, ao in linhas:
            f.write(struct.pack('<5f', *p, lado, ao))
    j = dict(objetos=[dict(tex=t, az=a, el=e, raio=ra, rot=ro, brilho=b) for t, a, e, ra, ro, b in OBJETOS],
             planetas=PLANETAS,
             luas=[dict(de=[p['nome'] for p in PLANETAS].index(d), orbita=o, periodo=t, raio=round(ra * (1.6 if ra < 1 else 1.3), 3), tex=tx, cor=list(c), fase=fa, achata=ac)
                   for d, o, t, ra, tx, c, fa, ac in LUAS])
    with open(os.path.join(OUT, 'ceu.json'), 'w', encoding='utf-8') as f:
        json.dump(j, f, ensure_ascii=False, separators=(',', ':'))
    print(len(est), 'estrelas;', len(linhas) // 6, 'linhas')
    for n in nomes: print(n)


if __name__ == '__main__':
    main()
