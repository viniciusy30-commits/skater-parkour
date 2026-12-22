# -*- coding: utf-8 -*-
"""Os dois jardins da plataforma da casa, um de cada lado do caminho da escada: SÓ plantas e flores,
cobrindo as áreas inteiras. Plantio em manchas (cada mancha uma espécie e uma cor), bordadura baixa nas
beiradas e as plantas altas no miolo. Sem colisão: o personagem anda por dentro.
Saída: assets/g/jardins.bin. Regra da casa: NADA flutua."""
import math, os, random, struct
import numpy as np

PI = math.pi
TAU = 2 * PI
Y = 9.0                                   # terraço (mesmo BASE do gen_casa)
VENTO = 18 / 255                          # código de material que o shader balança de leve

# contorno das duas áreas (x, z): entre a casa / caminho leste, o caminho da escada e o parapeito
OESTE = [(-22.4, 5.5), (-5.2, 5.5), (-5.35, 8.0), (-5.55, 11.0), (-5.9, 14.9), (-9.3, 14.85), (-13.3, 14.35),
         (-17.3, 13.5), (-20.6, 12.25), (-22.4, 11.0)]
LESTE = [(-1.45, 8.35), (3.6, 8.35), (5.6, 8.15), (8.2, 7.35), (10.9, 6.65), (13.6, 5.9), (16.0, 6.1), (16.8, 7.0),
         (16.8, 12.9), (15.8, 13.55), (13.5, 14.35), (10.3, 15.15), (7.1, 15.45), (4.1, 15.15), (0.9, 14.75), (-1.75, 14.4)]
AREA = []                                 # o quintal continua igual por baixo

V = []
R = random.Random(2212)

FOLHA = (0x3f8a46, 0x4f9e48, 0x62b354, 0x35803f, 0x75c25e)
BRANCO, ROSA, PINK, LILAS, ROXO, AZUL, AMARELO, CORAL, VERMELHO = (
    0xfffaf2, 0xffa8c8, 0xff5f9e, 0xc6a0ff, 0x8f66dd, 0x7fb2ff, 0xffd23d, 0xff8466, 0xe8364f)


def mul(c, f):
    return sum(min(255, int((c >> s & 255) * f)) << s for s in (16, 8, 0))


def tri(a, b, c, cor):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    l = math.sqrt(nx * nx + ny * ny + nz * nz)
    if l < 1e-10: return
    if ny < 0: l = -l                     # normal sempre para cima: pétala e folha finas não ficam pretas
    n = (nx / l, ny / l, nz / l)
    rgb = ((cor >> 16 & 255) / 255, (cor >> 8 & 255) / 255, (cor & 255) / 255, VENTO)
    for p in (a, b, c):
        V.append((*p, *n, *rgb))


def quad(a, b, c, d, cor):
    tri(a, b, c, cor); tri(a, c, d, cor)


def rumo(p, ang, r, h=0.0):
    return (p[0] + r * math.cos(ang), p[1] + h, p[2] + r * math.sin(ang))


def folha(p, ang, comp, larg, sobe, cor):
    meio = rumo(p, ang, comp * .5, comp * sobe * .7)
    ponta = rumo(p, ang, comp, comp * sobe)
    tri(p, rumo(meio, ang + PI / 2, larg), ponta, cor)
    tri(p, ponta, rumo(meio, ang - PI / 2, larg), mul(cor, .85))


def talo(a, b, cor=0x4f8f3e, e=.012):
    tri((a[0] - e, a[1], a[2]), (a[0] + e, a[1], a[2]), b, cor)
    tri((a[0], a[1], a[2] - e), (a[0], a[1], a[2] + e), b, mul(cor, .85))


def roda(c, n, comp, larg, sobe, cor, fase=0.0):
    """coroa de pétalas pontudas saindo de c"""
    for j in range(n):
        a = fase + j * TAU / n
        m = rumo(c, a, comp * .62, sobe * .6)
        t = rumo(c, a, comp, sobe)
        k = mul(cor, 1.0 if j % 2 else .91)
        tri(c, rumo(m, a + PI / 2, larg), t, k)
        tri(c, t, rumo(m, a - PI / 2, larg), k)


def miolo(c, r, cor, n=5):
    topo = (c[0], c[1] + r * .9, c[2])
    for j in range(n):
        tri(rumo(c, j * TAU / n, r), rumo(c, (j + 1) * TAU / n, r), topo, cor)


def folhagem(x, z, n, comp, larg, sobe, h=0.0):
    f0 = R.uniform(0, TAU)
    cor = R.choice(FOLHA)
    for i in range(n):
        folha((x, Y + h, z), f0 + i * TAU / n + R.uniform(-.3, .3), comp * R.uniform(.8, 1.15), larg,
              sobe * R.uniform(.7, 1.3), mul(cor, R.uniform(.9, 1.12)))


def ponta_de_talo(x, z, h, raio):
    a, d = R.uniform(0, TAU), R.uniform(0, raio)
    base = (x + d * .35 * math.cos(a), Y, z + d * .35 * math.sin(a))
    t = (x + d * math.cos(a), Y + h * R.uniform(.8, 1.15), z + d * math.sin(a))
    talo(base, t)
    return t


# ------------------------------------------------------------------ espécies (x, z, cor)
def forracao(x, z, cor):
    """almofada baixa coberta de florzinhas: a bordadura"""
    folhagem(x, z, 8, .24, .065, .35)
    for _ in range(9):
        a, d = R.uniform(0, TAU), math.sqrt(R.random()) * .23
        h = .16 - d * .3 + R.uniform(-.015, .02)
        p = (x + d * math.cos(a), Y + h, z + d * math.sin(a))
        talo((p[0], Y, p[2]), p, 0x4f8f3e, .007)
        roda(p, 5, R.uniform(.062, .08), .04, .008, mul(cor, R.uniform(.94, 1.08)), a)
        miolo(p, .014, 0xffdd55, 3)


def margaridas(x, z, cor):
    folhagem(x, z, 7, .25, .06, .5)
    for _ in range(6):
        t = ponta_de_talo(x, z, .32, .24)
        roda(t, 10, R.uniform(.085, .11), .024, .02, cor, R.random())
        miolo(t, .032, 0xffb81f)


def tulipas(x, z, cor):
    folhagem(x, z, 6, .26, .05, 1.1)
    for _ in range(6):
        t = ponta_de_talo(x, z, .42, .22)
        for j in range(5):
            a = j * TAU / 5
            quad(t, rumo(t, a - .65, .058, .06), rumo(t, a, .05, .14), rumo(t, a + .65, .058, .06), mul(cor, 1.08 - .09 * (j % 3)))


def espigas(x, z, cor, h=.62, n=7):
    """lavanda, sálvia, delfínio, tremoço: hastes cobertas de florzinhas"""
    folhagem(x, z, 8, .28, .04, .7)
    for _ in range(n):
        t = ponta_de_talo(x, z, h, .23)
        for k in range(5):
            p = (t[0], t[1] - .22 + k * .052, t[2])
            a = k * 2.4
            r = .065 - k * .008
            k2 = mul(cor, .86 + .06 * k)
            quad(rumo(p, a, r), rumo(p, a + PI / 2, r * .45, .03), rumo(p, a + PI, r), rumo(p, a - PI / 2, r * .45, -.015), k2)


def rosas(x, z, cor):
    for i in range(16):
        a, v = i * 2.39996, (i + .5) / 16
        d = .27 * math.sqrt(1 - v * v * .7)
        folha((x + d * math.cos(a), Y + .06 + .34 * v, z + d * math.sin(a)), a + R.uniform(-.6, .6), R.uniform(.15, .21), .075, R.uniform(.1, .5), R.choice(FOLHA))
    folhagem(x, z, 6, .28, .08, .5)
    for i in range(8):
        a, v = i * 2.39996, (i + .5) / 8
        d = .3 * math.sqrt(1 - v * v * .75)
        p = (x + d * math.cos(a), Y + .25 + .3 * v, z + d * math.sin(a))
        t = R.uniform(.095, .12)
        talo((x, Y, z), p)
        roda(p, 6, t, t * .6, t * .28, cor, a)
        roda((p[0], p[1] + t * .2, p[2]), 5, t * .66, t * .42, t * .45, mul(cor, .9), a + .6)
        roda((p[0], p[1] + t * .36, p[2]), 3, t * .34, t * .25, t * .42, mul(cor, .78), a)


def hortensia(x, z, cor):
    folhagem(x, z, 9, .34, .12, .55)
    folhagem(x, z, 6, .26, .1, .5, .18)
    f0 = R.uniform(0, TAU)
    for i in range(3):
        c = (x + .17 * math.cos(f0 + i * TAU / 3), Y + .4 + R.uniform(-.04, .08), z + .17 * math.sin(f0 + i * TAU / 3))
        talo((x, Y, z), c)
        for k in range(15):
            v = 1 - 1.05 * (k + .5) / 15
            h = math.sqrt(1 - v * v)
            p = (c[0] + .15 * h * math.cos(k * 2.39996), c[1] + .12 * v, c[2] + .15 * h * math.sin(k * 2.39996))
            roda(p, 4, .07, .042, .006, mul(cor, R.uniform(.86, 1.13)), k)


def lirios(x, z, cor):
    folhagem(x, z, 9, .36, .038, 1.3)
    for _ in range(4):
        t = ponta_de_talo(x, z, .66, .2)
        roda(t, 6, .15, .045, .065, cor, R.random())
        roda((t[0], t[1] + .012, t[2]), 3, .065, .016, .05, mul(cor, .7), R.random())
        for j in range(3):
            p = rumo(t, j * 2.1, .045, .12)
            talo(t, p, 0xf2e08a, .006)
            miolo(p, .017, 0xc9762b, 3)


def gerberas(x, z, cor):
    """flor grande de duas coroas (gérbera / equinácea)"""
    folhagem(x, z, 8, .3, .09, .6)
    for _ in range(4):
        t = ponta_de_talo(x, z, .5, .24)
        roda(t, 12, .145, .03, .012, cor, R.random())
        roda((t[0], t[1] + .016, t[2]), 9, .09, .024, .025, mul(cor, 1.14), R.random())
        miolo((t[0], t[1] + .02, t[2]), .045, 0x8a4a22, 7)


def peonias(x, z, cor):
    folhagem(x, z, 10, .34, .1, .7)
    for _ in range(4):
        t = ponta_de_talo(x, z, .43, .25)
        for n, r, h, f in ((8, .14, .02, 1.0), (7, .105, .06, 1.08), (6, .07, .085, .9), (4, .038, .08, 1.15)):
            roda(t, n, r, r * .45, h, mul(cor, f), R.random())


def capim(x, z, cor):
    """capim ornamental com plumas"""
    for i in range(18):
        a = i * 2.39996
        base = (x + R.uniform(-.08, .08), Y, z + R.uniform(-.08, .08))
        meio = rumo(base, a, R.uniform(.06, .16), R.uniform(.3, .55))
        ponta = rumo(meio, a, R.uniform(.08, .2), R.uniform(-.08, .1))
        k = R.choice((0x7fbf4f, 0x9ccc65, 0x5fa047))
        quad(rumo(base, a + PI / 2, .018), rumo(base, a - PI / 2, .018), rumo(meio, a - PI / 2, .012), rumo(meio, a + PI / 2, .012), k)
        tri(rumo(meio, a + PI / 2, .012), rumo(meio, a - PI / 2, .012), ponta, mul(k, 1.12))
    for _ in range(7):
        t = ponta_de_talo(x, z, .72, .24)
        for k in range(3):
            roda((t[0], t[1] - k * .05, t[2]), 4, .045, .016, .08, cor, k)


def samambaia(x, z, cor):
    f0 = R.uniform(0, TAU)
    for i in range(8):
        a = f0 + i * TAU / 8
        ant = (x, Y + .03, z)
        for k in range(1, 6):
            f = k / 5
            p = rumo((x, Y, z), a, .42 * f, .04 + .3 * math.sin(f * 2.4))
            talo(ant, p, 0x3b7a36, .007)
            for s in (-1, 1):
                folha(p, a + s * 1.15, .13 * (1.1 - f * .6), .03, .12, mul(cor, .9 + .2 * f))
            ant = p


# ------------------------------------------------------------------ plantio
BORDA = [(forracao, BRANCO), (forracao, ROSA), (forracao, LILAS), (forracao, AZUL), (forracao, AMARELO), (forracao, PINK)]
MEIO = [(margaridas, BRANCO), (tulipas, PINK), (espigas, ROXO), (gerberas, CORAL), (tulipas, AMARELO), (margaridas, AZUL),
        (peonias, ROSA), (samambaia, 0x5cab4c), (margaridas, ROSA), (tulipas, VERMELHO), (espigas, BRANCO), (gerberas, PINK),
        (tulipas, LILAS), (margaridas, AMARELO)]
MIOLO = [(rosas, PINK), (espigas, AZUL), (hortensia, 0x9fc4ff), (lirios, BRANCO), (peonias, LILAS), (rosas, VERMELHO),
         (capim, 0xf3dfc0), (hortensia, 0xc9a2ff), (lirios, CORAL), (espigas, PINK), (rosas, BRANCO), (hortensia, 0xffa8d0),
         (gerberas, AMARELO), (capim, 0xffb8cc)]


def dentro(p, x, z):
    d, k = 1e9, False
    for (ax, az), (bx, bz) in zip(p, p[1:] + p[:1]):
        dx, dz = bx - ax, bz - az
        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        d = min(d, math.hypot(x - ax - dx * t, z - az - dz * t))
        if (az > z) != (bz > z) and x < ax + dx * (z - az) / dz: k = not k
    return d if k else -d


def grade(p, passo, folga):
    """pontos em colmeia, levemente desalinhados, dentro do contorno: (x, z, distância da beirada)"""
    xs, zs = [a for a, _ in p], [b for _, b in p]
    z, j = min(zs), 0
    while z <= max(zs):
        x = min(xs) + (passo / 2 if j % 2 else 0)
        while x <= max(xs):
            px, pz = x + R.uniform(-.06, .06), z + R.uniform(-.06, .06)
            d = dentro(p, px, pz)
            if d >= folga: yield px, pz, d
            x += passo
        z += passo * .866
        j += 1


def borboleta(p, cor, a):
    """pousada: o corpo encosta na flor"""
    talo(rumo(p, a + PI, .05, .012), rumo(p, a, .06, .012), 0x3a2b30, .012)
    for l in (-1, 1):
        o = a + l * PI / 2
        quad(rumo(p, a, .01, .015), rumo(rumo(p, a, .1), o, .07, .09), rumo(rumo(p, a, .04), o, .13, .11), rumo(p, o, .04, .05), cor)
        quad(rumo(p, a, -.01, .015), rumo(p, o, .06, .07), rumo(rumo(p, a, -.09), o, .08, .065), rumo(p, a, -.06, .02), mul(cor, .82))


def plantar(p, fase):
    # manchas: sementes numa grade folgada; cada planta herda a espécie da semente mais próxima
    sementes = [(x + R.uniform(-.3, .3), z + R.uniform(-.3, .3)) for x, z, _ in grade(p, 1.45, -.8)]
    for x, z, d in grade(p, .49, .14):
        i = min(range(len(sementes)), key=lambda k: (sementes[k][0] - x) ** 2 + (sementes[k][1] - z) ** 2)
        if d < .5:                       # bordadura contínua, trocando de cor em trechos
            f, cor = BORDA[(int((x * .75 - z * .6) // 1) + fase) % len(BORDA)]
        else:
            lista = MEIO if d < 1.45 else MIOLO
            f, cor = lista[(i * 5 + fase) % len(lista)]
        f(x, z, cor)
    for x, z, d in grade(p, .45, .08):   # tapete de folhas e florzinhas: não sobra grama aparecendo
        folhagem(x, z, 5, .3, .1, R.uniform(.15, .45))
        if R.random() < .22:
            t = ponta_de_talo(x, z, .14, .12)
            roda(t, 5, .045, .024, .008, R.choice((BRANCO, ROSA, LILAS, AMARELO, AZUL)), R.random())


def construir():
    del V[:]
    R.seed(2212)
    plantar(OESTE, 0)
    plantar(LESTE, 3)
    for k, (x, z) in enumerate(((-18.6, 8.6), (-14.2, 11.3), (-9.7, 8.0), (-7.4, 12.4), (1.3, 11.6), (6.0, 10.4), (10.2, 12.6), (13.6, 9.4))):
        t = ponta_de_talo(x, z, .85, .02)
        roda(t, 11, .15, .034, .015, BRANCO)
        miolo(t, .045, 0xffb81f, 7)
        borboleta((t[0], t[1] + .04, t[2]), (AMARELO, AZUL, PINK, LILAS, CORAL)[k % 5], k * 1.7)


def salvar(pasta):
    """jardins.bin: int32 nvert, depois vértices de 20 B (pos f32x3, normal i8x3, cor/material u8x4)"""
    construir()
    a = np.array(V, '<f4')
    q = np.zeros((len(a), 20), np.uint8)
    q[:, :12] = a[:, :3].copy().view(np.uint8).reshape(len(a), 12)
    q[:, 12:15] = np.round(a[:, 3:6] * 127).astype(np.int8).view(np.uint8)
    q[:, 16:20] = np.clip(np.round(a[:, 6:10] * 255), 0, 255).astype(np.uint8)
    with open(os.path.join(pasta, 'jardins.bin'), 'wb') as f:
        f.write(struct.pack('<i', len(a)))
        f.write(q.tobytes())
    print('jardins: triângulos', len(a) // 3)
