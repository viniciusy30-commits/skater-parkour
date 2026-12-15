# -*- coding: utf-8 -*-
"""Terceira ilha (v90): penhasco com cachoeira, lagoa de banho, rio, lagoa dos lírios, ponte de corda e jardim mágico.
Os números do leito (POCAS, RIO) vão para CasaDados.kt: o jogo afunda o personagem na água com a mesma conta."""
import math
import numpy as np

CASC = (-41.0, -1.0, 13.0, 12.0)     # cx, cz, a, b (superelipse, igual às outras ilhas)
WL = -.12                             # nível da água
# lagoas: cx, cz, raio, profundidade, suavidade da margem
POCAS = [(-47.0, -1.0, 3.8, .62, 1.6), (-47.6, -5.4, 1.5, .30, .9), (-47.6, 3.4, 1.5, .30, .9), (-33.0, 5.4, 3.1, .45, 1.3)]
RIO_PTS = [(-44.0, -.2), (-41.6, 1.3), (-39.2, .7), (-37.2, 2.2), (-35.6, 3.9), (-34.4, 4.8)]
RIO_W = .95; RIO_D = .30


def suave(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def catmull(p, n=7):
    out = []
    q = [p[0]] + list(p) + [p[-1]]
    for i in range(1, len(q) - 2):
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(.5 * ((2 * q[i][c]) + (-q[i - 1][c] + q[i + 1][c]) * t + (2 * q[i - 1][c] - 5 * q[i][c] + 4 * q[i + 1][c] - q[i + 2][c]) * t2 + (-q[i - 1][c] + 3 * q[i][c] - 3 * q[i + 1][c] + q[i + 2][c]) * t3) for c in (0, 1)))
    out.append(p[-1]); return out


RIO = catmull(RIO_PTS)


def dseg(px, pz, a, b):
    ax, az = a; bx, bz = b; dx, dz = bx - ax, bz - az
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz + 1e-9)))
    return math.hypot(px - ax - t * dx, pz - az - t * dz)


def leito(x, z):
    """profundidade do chão (<= 0) em (x, z): igual à função leito() do Casa.kt"""
    d = 0.0
    for cx, cz, r, dep, soft in POCAS:
        d = max(d, dep * suave((r - math.hypot(x - cx, z - cz)) / soft))
    m = min(dseg(x, z, RIO[i], RIO[i + 1]) for i in range(len(RIO) - 1))
    d = max(d, RIO_D * suave((RIO_W - m) / .7))
    return -d


def construir(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; mul = G['mul']; PI = math.pi
    ilha = G['ilha']; borda = G['borda']; beirada = G['beirada']; cristal = G['cristal']; viga = G['viga']
    col_ext = G['col_ext']; arvore = G['arvore']; moita = G['moita']; lampiao = G['lampiao']; tufos = G['tufos']
    pedra_grande = G['pedra_grande']; flor = G['flor']; blade = G['blade']; blob = G['blob']; mix = G['mix']
    TOPO = G['TOPO']; EXP = G['EXP']
    import lar_moveis as LM
    import detalhes as D
    AGUA = D.AGUA; FOLHA = D.FOLHA; VAG = D.VAGALUME

    G['CASC'] = CASC; G['POCAS'] = POCAS; G['RIO'] = RIO
    cx0, cz0, ca, cb = CASC
    ROSA = [0xf8a8c8, 0xf090b8, 0xffc0d8]; VERDE = [0x3f9a50, 0x55b060, 0x2f8048]

    def med(x, z): return abs((x - cx0) / ca) ** EXP + abs((z - cz0) / cb) ** EXP

    # ---------------- a ilha: laterais + topo escavado (malha polar) ----------------
    ilha(CASC, TOPO, 15, seg=140, fan=False)
    NR, NS = 40, 168
    T = [i * 2 * PI / NS for i in range(NS)]

    def pt(i, j):
        k = max(j / NR, .002); x, z = borda(CASC, T[i % NS], k)
        return (x, TOPO + (leito(x, z) if j < NR else 0.0), z)

    def cor_chao(yb, x, z):
        h = R.uniform(.93, 1.07)
        if yb < -.2: return mul(R.choice([0x6f7e90, 0x7a8696, 0x667488]), h)
        if yb < -.09: return mul(R.choice([0x9a9a8a, 0xa8a090, 0x8e9298]), h)
        if yb < -.025: return mul(0xcdbf8a, h)
        n = math.sin(x * .7) * math.cos(z * .6) + math.sin(x * 2.1 + z * 1.3) * .4
        return mul(mix(0x55a456, 0x4a9a50, .5 + n * .3), h)

    def tri_up(a, b, c, col):
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        if n[1] < 0: b, c = c, b
        mundo.tri(a, b, c, col)

    for j in range(NR):
        for i in range(NS):
            a, b, c, d = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
            ym = (a[1] + b[1] + c[1] + d[1]) / 4 - TOPO
            col = cor_chao(ym, a[0], a[2])
            if j == 0: tri_up(a, c, d, col)
            else: tri_up(a, b, c, col); tri_up(a, c, d, mul(col, R.uniform(.96, 1.04)))

    # ---------------- água: lagoas, rio e as quedas ----------------
    def disco(cx, cz, r, y, c1, c2):
        n = 26
        for i in range(n):
            a0, a1 = i * 2 * PI / n, (i + 1) * 2 * PI / n
            mundo.tri((cx, y, cz), (cx + math.cos(a0) * r, y, cz + math.sin(a0) * r), (cx + math.cos(a1) * r, y, cz + math.sin(a1) * r), c2, AGUA)
            mundo.quad((cx + math.cos(a0) * r * .62, y + .002, cz + math.sin(a0) * r * .62), (cx + math.cos(a0) * r, y + .002, cz + math.sin(a0) * r), (cx + math.cos(a1) * r, y + .002, cz + math.sin(a1) * r), (cx + math.cos(a1) * r * .62, y + .002, cz + math.sin(a1) * r * .62), c1, AGUA)
    for cx, cz, r, dep, soft in POCAS:
        disco(cx, cz, r - .3, WL, 0x4ab8e0, 0x2a86c0)
    w = RIO_W - .15
    bordas = []   # margens contínuas: a direção em cada ponto é a média dos trechos vizinhos
    for i, (x, z) in enumerate(RIO):
        ax, az = RIO[max(0, i - 1)]; bx, bz = RIO[min(len(RIO) - 1, i + 1)]
        l = math.hypot(bx - ax, bz - az); nx, nz = -(bz - az) / l, (bx - ax) / l
        bordas.append(((x + nx * w, WL, z + nz * w), (x - nx * w, WL, z - nz * w)))
    for (e0, d0), (e1, d1) in zip(bordas, bordas[1:]):
        mundo.quad(e0, e1, d1, d0, 0x3aa8d8, AGUA)
    # pedras ao redor das margens
    for cx, cz, r, dep, soft in POCAS:
        n = int(r * 9)
        for i in range(n):
            a = i * 2 * PI / n + R.uniform(-.1, .1); rr = r * R.uniform(.98, 1.1)
            x, z = cx + math.cos(a) * rr, cz + math.sin(a) * rr
            if x < -50.2: continue
            mundo.torno(x, TOPO - .02, z, [(R.uniform(.12, .3), 0), (R.uniform(.1, .26), R.uniform(.1, .22)), (0, R.uniform(.16, .3))], R.choice([0x8a8a96, 0x9a98a4, 0x7a7a88, 0xa8a0a8]), 0, 6, jit=.2)
    for i in range(len(RIO) - 1):
        for s in (-1, 1):
            (x0, z0), (x1, z1) = RIO[i], RIO[i + 1]
            dx, dz = x1 - x0, z1 - z0; l = math.hypot(dx, dz); nx, nz = -dz / l * s, dx / l * s
            for t in (.2, .7):
                x, z = x0 + dx * t + nx * (RIO_W + R.uniform(-.1, .25)), z0 + dz * t + nz * (RIO_W + R.uniform(-.1, .25))
                mundo.torno(x, TOPO - .02, z, [(R.uniform(.12, .26), 0), (R.uniform(.1, .22), R.uniform(.1, .18)), (0, R.uniform(.12, .24))], R.choice([0x8a8a96, 0x9a98a4, 0xa8a0a8]), 0, 6, jit=.2)

    # ---------------- o penhasco ----------------
    def xf(z): return -50.3 - .5 * abs(math.sin(.55 * z + .4))
    def alto(z):
        h = 6.4 + 1.3 * math.sin(.43 * z + 1.2) + .5 * math.sin(1.7 * z)
        if -2.0 < z < 0.0: h = 5.4
        if -5.9 < z < -4.5 or 2.9 < z < 4.3: h = min(h, 4.6)
        return h

    def rocha(x, y, z, r, c):
        mundo.torno(x, y, z, [(r * .55, -r * .5), (r * .95, -r * .2), (r, r * .15), (r * .8, r * .5), (0, r * .62)], c, 0, 8, jit=.22, sx=R.uniform(.9, 1.3), sz=R.uniform(.9, 1.3))
        mundo.torno(x, y + r * .05, z, [(r * .85, 0), (r * .7, r * .3), (0, r * .42)], mul(c, 1.14), 0, 8, jit=.2)

    ESTRATOS = [0x7a6a72, 0x8a7a80, 0x6a5c68, 0x9a8a8a, 0x76687a]
    def na_queda(z, f=0.0): return -2.3 - f < z < .3 + f or -6.0 - f < z < -4.4 + f or 2.8 - f < z < 4.4 + f
    for z in np.arange(-9.2, 7.6, .85):
        h = alto(z)
        for y in np.arange(.2, h + .5, 1.15):
            r = R.uniform(1.15, 1.7); c = mul(R.choice(ESTRATOS), .85 + .25 * min(1, y / 7))
            rocha(xf(z) - r * (1.25 if na_queda(z, .6) else .85) - (.35 if na_queda(z, .6) else 0) + R.uniform(-.2, .2), y, z + R.uniform(-.2, .2), r, c)
        # musgo e trepadeiras que descem
        for i in range(3):
            y = R.uniform(1, h)
            if na_queda(z, .5): continue
            blob(xf(z) - .1, y, z + R.uniform(-.3, .3), R.uniform(.25, .5), R.choice([0x4a9a50, 0x3f8a44, 0x5cae54]), .6)
    for z in np.arange(-8.5, 7.2, 1.7):
        if na_queda(z, .2): continue
        x = xf(z) + .3; h = R.uniform(2.5, alto(z) - .6)
        for i in range(int(h / .2)):
            yy = alto(z) - .3 - i * .2
            mundo.caixa(x + math.sin(i * .7 + z) * .05, yy, z, .035, .22, .035, 0x3f6a34)
            mundo.bola(x + R.uniform(-.1, .1), yy, z + R.uniform(-.1, .1), .08, R.choice([0x58a850, 0x3f8a44, 0x78c060]), FOLHA, 5, 3, .5)
        mundo.bola(x, alto(z) - .3 - h, z, .1, R.choice([0xff9ac0, 0xb090ff, 0x80e0ff]), .5, 6, 4)
    mundo.quad((-51.9, -.3, -9.0), (-51.9, -.3, 7.4), (-51.9, 4.5, 7.4), (-51.9, 4.5, -9.0), 0x54465a)
    # platô de grama no alto (com o canal da queda)
    def plato(z0, z1, y):
        mundo.quad((-54.2, y, z0), (-50.6, y, z0), (-50.6, y, z1), (-54.2, y, z1), 0x55a456)
    plato(-9.0, -2.0, alto(-6)); plato(0.0, 7.4, alto(4))
    for z0, z1, y in ((-2.0, 0.0, 5.2),):    # leito do canal e a água que corre até a beira
        mundo.quad((-54.2, y, z0), (-50.4, y, z0), (-50.4, y, z1), (-54.2, y, z1), 0x6a5c68)
        mundo.quad((-54.2, y + .12, z0 + .2), (-50.4, y + .12, z0 + .2), (-50.4, y + .12, z1 - .2), (-54.2, y + .12, z1 - .2), 0x5ac0e8, AGUA)
    # árvores e flores lá em cima
    for x, z, k, c in ((-52.4, -6.8, 1.1, ROSA), (-52.0, -4.0, .9, VERDE), (-52.6, 2.6, 1.0, VERDE), (-52.2, 5.4, 1.15, ROSA)):
        arvore(x, alto(z), z, k, c)
    for i in range(16): moita(R.uniform(-53.5, -51), alto(-6) if i % 2 else alto(4), R.uniform(-8, -2.4) if i % 2 else R.uniform(.4, 6.8), R.uniform(.6, .9))

    # ---------------- cachoeira principal e as laterais ----------------
    def queda(zc, y0, larg0, larg1, xlip=-50.4, alcance=1.1, n=16, c1=0xb0e8ff, c2=0x6cc4f0):
        h = y0 - WL
        for s in range(n):
            t0, t1 = s / n, (s + 1) / n
            def P(t, lado):
                y = y0 - t * h; x = xlip + alcance * math.sqrt(t)
                w = (larg0 + (larg1 - larg0) * t) / 2
                return (x, y, zc + lado * w)
            c = c1 if s % 2 == 0 else c2
            mundo.quad(P(t0, -1), P(t0, 1), P(t1, 1), P(t1, -1), c, AGUA)
        xs = xlip + alcance
        # espuma, névoa e brilho na base
        for k in range(6):
            bri.leque((xs + R.uniform(-.3, .5), WL + .05, zc + R.uniform(-.5, .5) * larg1), (1, 0, 0), (0, 0, 1), R.uniform(.9, 1.7), 0x4a6a78, 0, 16)
        for k in range(8):
            bri.leque((xs + R.uniform(-.1, .5), WL + R.uniform(.4, 2.6), zc + R.uniform(-.6, .6) * larg1), (0, 0, 1), (0, 1, 0), R.uniform(.7, 1.3), 0x28404c, 0, 14)
            bri.leque((xs + R.uniform(-.1, .5), WL + R.uniform(.4, 2.6), zc + R.uniform(-.6, .6) * larg1), (1, 0, 0), (0, 1, 0), R.uniform(.7, 1.3), 0x28404c, 0, 14)
    queda(-1.0, 5.3, 1.3, 2.1, n=18)
    queda(-5.2, 4.5, .55, .9, xlip=-50.2, alcance=.8, n=12)
    queda(3.6, 4.5, .55, .9, xlip=-50.2, alcance=.8, n=12)
    for zl in (-1.0, -5.2, 3.6):   # lábio de pedra por onde a água escorre
        for s in (-1, 1): rocha(-50.4, 4.9 if zl == -1.0 else 4.2, zl + s * (.85 if zl == -1.0 else .5), .55, mul(R.choice(ESTRATOS), 1.1))

    # arco-íris (aditivo): bandas no plano diante da queda
    cores = [0xff2020, 0xff9a20, 0xffe030, 0x40e040, 0x30b0ff, 0x4040ff, 0xa040e0]
    for bi, c in enumerate(cores):
        r0 = 3.2 + bi * .16; r1 = r0 + .16; cc = mul(c, .30)
        for s in range(30):
            a0 = .06 * PI + s * .88 * PI / 30; a1 = a0 + .88 * PI / 30
            q = lambda r, a: (-44.2, WL + 1.0 + r * math.sin(a), -1.0 + r * math.cos(a))
            bri.quad(q(r0, a0), q(r1, a0), q(r1, a1), q(r0, a1), cc, 1)

    # ---------------- ponte de corda e passarela ----------------
    BX0, BX1, BZ = -19.2, -28.6, -.8
    nt = 20
    for i in range(nt):
        x = BX0 + (BX1 - BX0) * (i + .5) / nt; w = abs(BX1 - BX0) / nt
        mundo.caixa(x, -.05 - .06 * math.sin(PI * (i + .5) / nt), BZ, w * .92, .05, 1.35, mul(R.choice([0x9a6a46, 0xa87850, 0x8a5c3c]), R.uniform(.92, 1.08)))
    for s in (-1, 1):
        viga(mundo, (BX0, -.13, BZ + s * .62), (BX1, -.13, BZ + s * .62), .08, .1, 0x5a3a28)
        for i in range(0, nt + 1, 2):
            x = BX0 + (BX1 - BX0) * i / nt; sag = .1 * math.sin(PI * i / nt)
            mundo.caixa(x, .45 - sag, BZ + s * .66, .07, .95, .07, 0x6b4230)
            mundo.bola(x, .98 - sag, BZ + s * .66, .06, 0xd8b060, 0, 6, 4)
            if i % 4 == 0: lampiao(x, 1.0 - sag, BZ + s * .66)
        for h in (.5, .86):
            pts = [(BX0 + (BX1 - BX0) * i / nt, h - .1 * math.sin(PI * i / nt), BZ + s * .66) for i in range(nt + 1)]
            for a, b in zip(pts, pts[1:]): viga(mundo, a, b, .035, .035, 0xd8c8a0)
    for i in range(0, nt + 1, 4):   # cristais pendurados sob a ponte
        x = BX0 + (BX1 - BX0) * i / nt; cristal(x, -.3, BZ + (.4 if i % 8 else -.4), .45, R.choice([0x50e0ff, 0xc070ff, 0xff70c0]))
    LM.luz(-24.0, 1.2, BZ)

    # ---------------- portal torii, lanternas de pedra, deck, pedras do rio ----------------
    TX, TZ = -30.6, BZ
    VERM = 0xc03a38
    for s in (-1, 1):
        z = TZ + s * 1.7
        mundo.torno(TX, TOPO, z, [(.26, 0), (.2, .12), (.17, 3.0), (0, 3.02)], VERM, 0, 10); col_ext(TX, z, .26)
        mundo.torno(TX, TOPO, z, [(.3, 0), (.3, .12), (.22, .14), (0, .14)], 0x2a2428, 0, 10)
    mundo.caixa(TX, 3.0, TZ, .34, .22, 4.4, 0x2a2428)
    mundo.caixa(TX, 3.28, TZ, .44, .12, 4.9, VERM)
    for s in (-1, 1): mundo.caixa(TX, 3.38, TZ + s * 2.5, .44, .22, .5, VERM, 0, 0)
    mundo.caixa(TX, 2.55, TZ, .2, .2, 3.4, VERM)
    for s in (-1, 1): bri.leque((TX, 2.4, TZ + s * 1.1), (1, 0, 0), (0, 1, 0), .5, 0x3a1210, 0, 10)
    mundo.torno(TX, 2.3, TZ, [(0, 0), (.03, 0), (.03, .35)], 0xd8b060, 0, 4)
    mundo.bola(TX, 2.15, TZ, .13, 0xffd890, .8, 8, 5)

    def toro(x, z, y=None):
        y = TOPO if y is None else y
        mundo.torno(x, y, z, [(.32, 0), (.3, .06), (.14, .1), (.12, .6), (.2, .64), (.2, .7), (0, .72)], 0x9a96a2, 0, 8, jit=.04)
        mundo.torno(x, y + .72, z, [(.17, 0), (.17, .04), (.05, .05), (.05, .1)], 0x8a8696, 0, 8)
        mundo.torno(x, y + .84, z, [(.2, 0), (.2, .26), (.23, .26)], 0x9a96a2, 0, 4, jit=.02)   # gaiola de luz
        mundo.caixa(x, y + .97, z, .17, .17, .17, 0xffd890, .8)
        mundo.torno(x, y + 1.1, z, [(.34, 0), (.26, .07), (.12, .14), (0, .18)], 0x8a8696, 0, 6)
        mundo.bola(x, y + 1.3, z, .05, 0xc8c0d0, 0, 6, 4)
        bri.leque((x, y + .97, z), (1, 0, 0), (0, 1, 0), 1.0, 0x5a3a14, 0, 12); bri.leque((x, y + .97, z), (0, 0, 1), (0, 1, 0), 1.0, 0x5a3a14, 0, 12)
        col_ext(x, z, .3); LM.luz(x, y + 1.0, z)
    toro(-43.0, -4.6); toro(-43.4, 3.0); toro(-30.0, 3.2); toro(-27.8, -3.2)
    LM.luz(-47.0, 1.5, -1.0); LM.luz(-33.0, 1.2, 5.4)

    # deck de banho
    for i in range(7): mundo.caixa(-41.5, .05, -5.1 + i * .3, 2.2, .06, .27, mul(R.choice([0xa87850, 0x9a6a46, 0xb88a5c]), R.uniform(.94, 1.06)))
    for x in (-42.5, -40.5):
        for z in (-5.2, -3.1): mundo.caixa(x, -.15, z, .12, .35, .12, 0x6b4230)
    mundo.caixa(-41.5, .48, -5.2, 1.4, .06, .42, 0x8a5c3c)
    mundo.caixa(-42.0, .26, -5.2, .08, .4, .36, 0x6b4230); mundo.caixa(-41.0, .26, -5.2, .08, .4, .36, 0x6b4230)
    mundo.caixa(-41.4, .6, -3.5, .5, .06, .34, 0xf4f0ea); mundo.caixa(-41.4, .56, -3.5, .52, .03, .36, 0x50b0d0)      # toalhas
    mundo.torno(-40.8, .08, -3.1, [(.13, 0), (.15, .24), (.13, .24)], 0xb98a5a, 0, 10)                                 # balde
    col_ext(-41.5, -4.1, 1.15, 1.1)
    # pedras para atravessar o rio e pedras grandes
    for i, z in enumerate((-.1, .7, 1.5, 2.3)): mundo.torno(-38.0 + .1 * i, WL - .06, z + 0.8, [(.34, 0), (.3, .22), (.2, .26), (0, .26)], R.choice([0x9a98a4, 0xa8a0a8, 0x8a8a96]), 0, 8, jit=.12)
    for x, z, r in ((-50.0, -8.2, .8), (-49.8, 6.6, .9), (-44.0, -8.4, .7), (-36.0, -9.2, .8), (-28.8, 8.4, .7), (-40.0, 9.2, .8)): pedra_grande(x, z, r)

    # ---------------- árvores, moitas, flores ----------------
    arvore(-31.8, TOPO, -6.4, 2.0, ROSA)                     # a grande cerejeira
    for x, z, k, c in ((-37.0, -6.8, 1.35, VERDE), (-44.5, -8.6, 1.25, ROSA), (-30.0, 10.0, 1.3, ROSA), (-37.5, 8.6, 1.2, VERDE), (-45.0, 7.4, 1.4, VERDE), (-29.4, 3.0, 1.0, ROSA), (-40.8, 5.0, 1.1, ROSA)):
        if med(x, z) > .8: print('árvore fora da ilha, pulada', x, z); continue
        arvore(x, TOPO, z, k, c)
        for i in range(3): moita(x + R.uniform(-1.1, 1.1), TOPO, z + R.uniform(-1.1, 1.1), R.uniform(.6, .9))
    for i in range(70):   # flores em volta das águas
        pc = R.choice(POCAS); a = R.uniform(0, 2 * PI); rr = pc[2] + R.uniform(.3, 1.6)
        x, z = pc[0] + math.cos(a) * rr, pc[1] + math.sin(a) * rr
        if x > -49.8 and med(x, z) < .85 and leito(x, z) > -.02: flor(x, TOPO, z, 1.0)
    tufos(CASC, TOPO, 1500, lambda x, z: leito(x, z) < -.02 or x < -50.0 or (abs(z - BZ) < 1.0 and x > -29))

    # lírios, lótus e juncos
    for cx, cz, r, dep, soft in (POCAS[3], POCAS[0]):
        for i in range(14 if r > 3.5 else 11):
            a = R.uniform(0, 2 * PI); rr = R.uniform(.2, .8) * (r - .5)
            px, pz = cx + math.cos(a) * rr, cz + math.sin(a) * rr
            if px < -49.0 and r > 3.5: continue
            mundo.torno(px, WL + .02, pz, [(.3, 0), (.29, .008), (0, .008)], R.choice([0x3f9a50, 0x4aa858, 0x35884a]), 0, 12)
            if i % 3 == 0:
                for j in range(8):
                    b = j * PI / 4
                    mundo.torno(px + math.cos(b) * .06, WL + .04, pz + math.sin(b) * .06, [(.035, 0), (.055, .07), (0, .16)], R.choice([0xff90c0, 0xffb0d8, 0xc890ff]), .55, 4)
                mundo.bola(px, WL + .08, pz, .05, 0xffe070, .9, 6, 4)
    for i in range(36):
        a = R.uniform(0, 2 * PI); pc = POCAS[3]; rr = pc[2] + R.uniform(-.1, .5); px, pz = pc[0] + math.cos(a) * rr, pc[1] + math.sin(a) * rr
        if med(px, pz) > .85: continue
        h = R.uniform(.6, 1.1); mundo.caixa(px, TOPO + h / 2, pz, .02, h, .02, 0x6a8a3a)
        if i % 3 == 0: mundo.bola(px, TOPO + h, pz, .04, 0x6a3a24, 0, 6, 4, 1.8)
        else: blade(mundo, px, TOPO, pz, h, 0x5a9a44, R.uniform(0, 6), .05)

    # ---------------- magia: cristais, cogumelos, vagalumes, lanternas flutuantes ----------------
    for x, z, h, c in ((-49.0, -3.6, 1.5, 0x50e0ff), (-49.2, 1.7, 1.2, 0xc070ff), (-45.8, -4.9, .8, 0xff70c0), (-44.0, 1.8, .7, 0x50e0ff), (-34.0, 8.9, 1.0, 0xc070ff),
                       (-36.2, 2.0, .6, 0x60ffc0), (-31.0, 7.9, .8, 0x50e0ff), (-39.5, -8.0, .9, 0xff70c0), (-47.5, 6.2, 1.1, 0x60ffc0), (-42.4, -2.6, .6, 0xc070ff)):
        cristal(x, TOPO, z, h, c); LM.luz(x, TOPO + h * .5, z) if h >= 1.4 else None
    for i in range(26):   # cogumelos que brilham
        a = R.uniform(0, 2 * PI); rr = R.uniform(.2, 1.5); px = R.choice([-49.0, -37.0, -45.0]) + math.cos(a) * rr; pz = R.choice([-7.4, 7.6, 5.4]) + math.sin(a) * rr
        if med(px, pz) > .85 or leito(px, pz) < -.02 or px < -50: continue
        h = R.uniform(.1, .26); c = R.choice([0x40d0ff, 0xb060ff, 0xff70c0])
        mundo.torno(px, TOPO, pz, [(.025, 0), (.022, h)], 0xe8e0d8, 0, 5)
        mundo.torno(px, TOPO + h - .02, pz, [(.1, 0), (.095, .04), (.04, .09), (0, .1)], c, .6, 8)
        bri.leque((px, TOPO + h, pz), (1, 0, 0), (0, 0, 1), .45, mul(c, .22), 0, 10)
    for i in range(64):   # vagalumes (o shader faz flutuarem)
        px, py, pz = R.uniform(-52, -29), R.uniform(.5, 3.2), R.uniform(-9, 9)
        if med(px, pz) > .9: continue
        c = R.choice([0xd0ff80, 0xa0f0ff, 0xffe090])
        mundo.bola(px, py, pz, .05, c, VAG, 5, 3)
        bri.leque((px, py, pz), (1, 0, 0), (0, 1, 0), .32, mul(c, .35), 0, 8, VAG); bri.leque((px, py, pz), (0, 0, 1), (0, 1, 0), .32, mul(c, .35), 0, 8, VAG)
    for i in range(10):   # lanternas de papel penduradas numa corda sobre o rio
        pass
    pol = [(-38.6, -2.9), (-38.6, 4.6)]
    for (x, z) in pol:
        mundo.torno(x, TOPO, z, [(.1, 0), (.07, 3.0), (0, 3.04)], 0x6b4230, 0, 7); col_ext(x, z, .1)
    for i in range(1, 9):
        t = i / 9; z = pol[0][1] + (pol[1][1] - pol[0][1]) * t; y = 2.95 - .5 * math.sin(PI * t)
        mundo.caixa(-38.6, y, z, .02, .02, (pol[1][1] - pol[0][1]) / 9 + .03, 0x3a2a24, 0, 0)
        c = R.choice([0xff8a6a, 0xffd070, 0xff90c0, 0x90e0ff])
        mundo.torno(-38.6, y - .42, z, [(.1, 0), (.17, .1), (.19, .22), (.12, .36), (.05, .4)], c, .75, 8)
        bri.leque((-38.6, y - .25, z), (1, 0, 0), (0, 1, 0), .7, mul(c, .2), 0, 10); bri.leque((-38.6, y - .25, z), (0, 0, 1), (0, 1, 0), .7, mul(c, .2), 0, 10)
    # cristais embaixo da ilha
    for t in beirada(CASC, 12):
        x, z = borda(CASC, t, .8); y = TOPO - R.uniform(4, 9)
        mundo.torno(x, y, z, [(0, 0), (.3, -.6), (0, -R.uniform(1.4, 2.6))], R.choice([0x50e0ff, 0xc070ff, 0xff70c0]), .85, 6)
    G['CASC_CAM'] = [(-54.6, -49.6, -2.0, 8.2, -9.5, 7.6)]
    horta_extra(G)


def horta_extra(G):
    """horta mais viva: poço com telhadinho, girassóis, colmeias, carrinho de mão e espantalho melhor"""
    R = G['R']; mundo = G['mundo']; bri = G['bri']; mul = G['mul']; PI = math.pi; col_ext = G['col_ext']; viga = G['viga']
    JY = -1.2; blob = G['blob']; blade = G['blade']
    # poço de pedra
    x, z = 17.4, 6.8
    mundo.torno(x, JY, z, [(.62, 0), (.62, .6), (.5, .64), (.5, .6), (0, .6)], 0x9a96a2, 0, 12, jit=.03)
    mundo.torno(x, JY + .6, z, [(.5, 0), (0, 0)], 0x2a86c0, .53, 12)
    for a in range(0, 360, 40):
        r = math.radians(a); mundo.caixa(x + math.cos(r) * .56, JY + .3, z + math.sin(r) * .56, .2, .5, .06, mul(R.choice([0xaaa6b2, 0x8a8696, 0x9a96a2]), 1), 0, -r)
    for s in (-1, 1):
        mundo.caixa(x, JY + 1.0, z + s * .55, .1, 1.0, .1, 0x6b4230)
    mundo.caixa(x, JY + 1.0, z, .08, .08, 1.1, 0x5a3a28)
    mundo.torno(x, JY + 1.0, z, [(.0, 0), (.05, 0), (.05, .02)], 0xd8b060, 0, 5)
    for s in (-1, 1):   # telhado de duas águas
        mundo.quad((x - .8, JY + 1.95, z), (x + .8, JY + 1.95, z), (x + .8, JY + 1.4, z + s * .8), (x - .8, JY + 1.4, z + s * .8), 0xb0503a if s > 0 else 0xa04834)

    mundo.caixa(x, JY + 1.97, z, 1.7, .06, .08, 0x6b4230)
    mundo.caixa(x, JY + .62, z, .04, .5, .04, 0x3a2c24); mundo.torno(x, JY + .22, z, [(.1, 0), (.12, .1), (.1, .2)], 0x8a6a40, 0, 8)  # balde
    col_ext(x, z, .75)
    # girassóis
    for i in range(26):
        gx, gz = R.uniform(14.6, 19.6), R.uniform(2.6, 5.0)
        if math.hypot(gx - 14.6, gz - 4.7) < .8: continue
        h = R.uniform(.9, 1.5)
        mundo.caixa(gx, JY + h / 2, gz, .035, h, .035, 0x4a8a3c)
        for sgn in (-1, 1): mundo.tri((gx, JY + h * .4, gz), (gx + sgn * .25, JY + h * .5, gz + .03), (gx, JY + h * .45, gz), 0x4a9a44)
        for k in range(10):
            a = k * 2 * PI / 10; mundo.tri((gx, JY + h, gz), (gx + math.cos(a) * .16, JY + h + math.sin(a) * .16 * 0, gz + math.sin(a) * .16 + .0), (gx + math.cos(a + .6) * .16, JY + h, gz + math.sin(a + .6) * .16), 0xffd020, .25)
        mundo.torno(gx, JY + h, gz, [(.07, 0), (.07, .03), (0, .03)], 0x5a3a20, 0, 7)
    # colmeias
    for hx, hz in ((21.4, 3.6), (20.5, 4.5)):
        mundo.caixa(hx, JY + .2, hz, .16, .4, .16, 0x6b4230)
        for k in range(4): mundo.caixa(hx, JY + .5 + k * .13, hz, .6, .12, .5, 0xf0d070 if k % 2 else 0xe8c050)
        mundo.caixa(hx, JY + 1.05, hz, .7, .05, .6, 0x8a4a34)
        for k in range(8): mundo.bola(hx + R.uniform(-.5, .5), JY + R.uniform(.5, 1.4), hz + R.uniform(-.5, .5), .025, 0xffe040, .5, 4, 3)
        col_ext(hx, hz, .4)
    # carrinho de mão com abóboras
    wx, wz = 14.8, 7.6
    mundo.caixa(wx, JY + .45, wz, .9, .05, .55, 0x6b4230); mundo.caixa(wx - .5, JY + .62, wz, .06, .36, .55, 0x6b4230); mundo.caixa(wx + .45, JY + .6, wz, .06, .3, .55, 0x6b4230)
    for s in (-1, 1): mundo.caixa(wx, JY + .6, wz + s * .27, .9, .3, .04, 0x7a5238); viga(mundo, (wx + .4, JY + .45, wz + s * .22), (wx + 1.3, JY + .55, wz + s * .18), .05, .05, 0x6b4230)
    mundo.torno(wx - .3, JY + .22, wz - .0, [(.22, 0), (.22, .06)], 0x2a2428, 0, 10, sx=.25)
    for k, (dx, dz) in enumerate(((-.15, -.1), (.1, .12), (.28, -.12))): mundo.bola(wx + dx, JY + .62, wz + dz, .17, 0xff9a20, .08, 8, 5, .75)
    col_ext(wx, wz, .7, .5)
    # abelhas e pétalas flutuando (vagalumes de dia): brilhos suaves sobre as flores
    for i in range(28):
        px, py, pz = R.uniform(12, 21), JY + R.uniform(.5, 1.8), R.uniform(-9, 8)
        c = R.choice([0xffe090, 0xffb0d0, 0xd0ffa0])
        mundo.bola(px, py, pz, .04, c, .91, 5, 3)

        bri.leque((px, py, pz), (1, 0, 0), (0, 1, 0), .28, mul(c, .3), 0, 8, .91)
