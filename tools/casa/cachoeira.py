# -*- coding: utf-8 -*-
"""Terceira ilha (v90): penhasco com cachoeira, lagoa de banho, rio, lagoa dos lírios, ponte de corda e jardim mágico.
Os números do leito (POCAS, RIO) vão para CasaDados.kt: o jogo afunda o personagem na água com a mesma conta."""
import math
import numpy as np

CASC = (-41.0, -1.0, 13.0, 12.0)     # cx, cz, a, b (superelipse, igual às outras ilhas)
WL = -.12                             # nível da água
# lagoas: cx, cz, raio, profundidade, suavidade da margem (lagoa grande, poço da gruta, lago dos lírios)
POCAS = [(-46.0, -1.0, 6.0, 2.20, 2.2), (-51.4, -1.0, 2.8, 2.00, 1.4), (-32.6, 5.8, 4.4, 1.90, 1.8)]
RIO_PTS = [(-44.0, -.8), (-41.0, .4), (-38.6, 2.1), (-36.4, 3.6), (-34.4, 4.9), (-32.6, 5.8)]
RIO_W = 3.1; RIO_D = 1.90; RIO_S = 1.5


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
    d = max(d, RIO_D * suave((RIO_W - m) / RIO_S))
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
    NR, NS = 56, 224
    T = [i * 2 * PI / NS for i in range(NS)]

    def pt(i, j):
        k = max(j / NR, .002); x, z = borda(CASC, T[i % NS], k)
        return (x, TOPO + (leito(x, z) if j < NR else 0.0), z)

    def cor_chao(yb, x, z):
        h = R.uniform(.93, 1.07)
        if x < -50.7 and -5.4 < z < 3.4 and yb >= -.2: return mul(R.choice([0x6a6074, 0x74687e, 0x625a6c]), h)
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

    # ---------------- água: tudo vai para a camada própria (shader de água do jogo) ----------------
    agua = G['agua']
    POOL, FLUXO, ESPUMA, PORTAL, GOTA, NEVOA = .1, .2, .3, .4, .5, .6
    PZ = -1.0                                   # eixo do portal e da queda grande
    K, KW = 1.5, 1.3                             # a cachoeira ficou 50% mais alta e 30% mais larga

    def ponto(path, t):
        """curva suave (Catmull-Rom) pelos pontos (x, y, z, meia-largura)"""
        n = len(path) - 1; i = min(n - 1, int(t * n)); f = t * n - i
        p0, p1, p2, p3 = path[max(0, i - 1)], path[i], path[i + 1], path[min(n, i + 2)]
        return [.5 * (2 * p1[c] + (p2[c] - p0[c]) * f + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * f * f + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * f ** 3) for c in range(4)]

    def queda(path, impactos, ns=30, nv=90, extra=0.0, tipo=FLUXO, larg=1.0):
        pts = [ponto(path, i / nv) for i in range(nv + 1)]
        vs = [0.0]
        for a, b in zip(pts, pts[1:]): vs.append(vs[-1] + math.dist(a[:3], b[:3]))
        lados = []                                # direção da largura: atravessada em relação à corrente
        for i in range(nv + 1):
            a, b = pts[max(0, i - 3)], pts[min(nv, i + 3)]
            dx, dz = b[0] - a[0], b[2] - a[2]; l = math.hypot(dx, dz)
            lados.append((-dz / l, dx / l) if l > 1e-4 else (0.0, 1.0))
        def V(i, j):
            x, y, z, hw = pts[i]; s = j / ns * 2 - 1; lx, lz = lados[i]
            espuma = max([0.0] + [1 - math.hypot(x - ix, y - iy) / 1.3 for ix, iy in impactos])
            bojo = (1 - s * s) * .16                  # a lâmina é arredondada, não um papel
            return ((x + extra + bojo + s * hw * larg * lx, y + (extra * .3), z + s * hw * larg * lz), (s, vs[i], espuma), hw * larg)
        for i in range(nv):
            for j in range(ns):
                q = [V(i, j), V(i, j + 1), V(i + 1, j + 1), V(i + 1, j)]
                for k in (0, 1, 2, 0, 2, 3):
                    p, n, hw = q[k]
                    agua.vert(p, int(min(1, hw / 3) * 255) << 16, tipo, n)

    # ---- portal: disco em redemoinho ----
    PX, PY, PR = -53.2, 13.9, 2.7
    NA, NRr = 48, 8
    for j in range(NRr):
        for i in range(NA):
            def V(ii, jj):
                a = ii * 2 * PI / NA; r = jj / NRr
                return ((PX, PY + math.sin(a) * r * PR, PZ + math.cos(a) * r * PR), (math.cos(a) * r, math.sin(a) * r, 0))
            q = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3): agua.vert(q[k][0], 0, PORTAL, q[k][1])

    # ---- lagoas e rio: uma malha só (sem emendas), com a profundidade em cada vértice ----
    def impacto(x, z):
        return math.hypot(x + 49.3, z - max(PZ - 2.6, min(PZ + 2.6, z)))
    def fluxo(x, z):
        """direção da correnteza (já ponderada pela proximidade do rio) codificada em 0..255 nos canais r e g"""
        m, k = min((dseg(x, z, RIO[i], RIO[i + 1]), i) for i in range(len(RIO) - 1))
        (x0, z0), (x1, z1) = RIO[k], RIO[k + 1]; l = math.hypot(x1 - x0, z1 - z0) + 1e-9
        w = 1 - suave((m - RIO_W * .6) / 1.3)
        return (int((.5 + .5 * (x1 - x0) / l * w) * 255) << 16) | (int((.5 + .5 * (z1 - z0) / l * w) * 255) << 8)
    CEL = .2
    cache = {}
    def vp(i, k):
        if (i, k) not in cache:
            x, z = -55.2 + i * CEL, -9.0 + k * CEL
            cache[(i, k)] = (x, z, -leito(x, z))
        return cache[(i, k)]
    for i in range(int(27.2 / CEL)):
        for k in range(int(20.4 / CEL)):
            q = [vp(i, k), vp(i, k + 1), vp(i + 1, k + 1), vp(i + 1, k)]
            if max(v[2] for v in q) < .05 or max(v[0] for v in q) < -54.4: continue
            for c in (0, 1, 2, 0, 2, 3):
                x, z, d = q[c]
                agua.vert((x, WL, z), fluxo(x, z), POOL, (d, impacto(x, z), 0))

    # ---- uma cachoeira só: enche a parte de baixo do portal, transborda pelo bico de pedra e despenca na lagoa ----
    GRANDE = [(-53.05, 11.55, PZ, 1.45), (-52.3, 11.42, PZ, 1.5), (-51.5, 11.3, PZ, 1.65), (-50.75, 10.85, PZ, 1.85), (-50.15, 9.6, PZ, 2.05),
              (-49.75, 7.6, PZ, 2.3), (-49.5, 5.2, PZ, 2.55), (-49.38, 2.6, PZ, 2.8), (-49.3, -.16, PZ, 3.1)]
    BATE = [(-49.3, -.1)]
    queda(GRANDE, BATE, ns=48, nv=160)
    queda(GRANDE, BATE, ns=40, nv=140, extra=.17, tipo=ESPUMA, larg=.95)
    queda(GRANDE[2:], BATE, ns=30, nv=110, extra=-.14, larg=.93)     # segunda lâmina: a cortina tem corpo
    # a água brotando dentro do portal: meia-lua cheia até o bico
    for j in range(24):
        za, zb = -1.45 + j * 2.9 / 24, -1.45 + (j + 1) * 2.9 / 24
        def topo(z): return (PX + .12, 12.15 + .06 * math.cos(z * 3), PZ + z)
        def baixo(z): return (PX + .14, PY - math.sqrt(max(0, PR * PR - z * z)) * .97, PZ + z)
        q = [(baixo(za), za / 1.45, 0), (baixo(zb), zb / 1.45, 0), (topo(zb), zb / 1.45, 1.2), (topo(za), za / 1.45, 1.2)]
        for k in (0, 1, 2, 0, 2, 3):
            p, u, v = q[k]; agua.vert(p, int(1.45 / 3 * 255) << 16, FLUXO, (u, v, .35))
    # ---- respingos (pulam em arco no shader) e névoa ----
    def gota(x, y, z, r):
        n = (R.random(), R.uniform(-.2, 1.1), R.uniform(-.7, .7))
        P = [(x + r, y, z), (x - r, y, z), (x, y + r * 1.4, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
        for a, b, c in ((0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)):
            for k in (a, b, c): agua.vert(P[k], 0xd8f4ff, GOTA, n)
    for _ in range(360): gota(-49.3 + R.uniform(-.2, .4), WL, PZ + R.uniform(-3.4, 3.4), R.uniform(.02, .065))
    for _ in range(70): gota(-51.3 + R.uniform(-.2, .4), 11.0, PZ + R.uniform(-1.6, 1.6), R.uniform(.02, .04))
    def puff(x, y, z, r):
        fase = R.random()
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for k in (0, 1, 2, 0, 2, 3):
            a, b = q[k]; agua.vert((x, y + b * r, z + a * r), 0xcfe8ff, NEVOA, (a, b, fase))
    for _ in range(64): puff(-49.2 + R.uniform(-.1, 1.0), WL + R.uniform(.1, 1.3), PZ + R.uniform(-3.5, 3.5), R.uniform(.55, 1.25))
    for _ in range(10): puff(-50.4, 10.6, PZ + R.uniform(-1.6, 1.6), R.uniform(.4, .7))

    # pedras ao redor das margens
    for cx, cz, r, dep, soft in POCAS:
        n = int(r * 9)
        for i in range(n):
            a = i * 2 * PI / n + R.uniform(-.1, .1); rr = r * R.uniform(.98, 1.1)
            x, z = cx + math.cos(a) * rr, cz + math.sin(a) * rr
            if x < -49.6 or leito(x, z) < -.45: continue
            mundo.torno(x, TOPO - .02, z, [(R.uniform(.12, .3), 0), (R.uniform(.1, .26), R.uniform(.1, .22)), (0, R.uniform(.16, .3))], R.choice([0x8a8a96, 0x9a98a4, 0x7a7a88, 0xa8a0a8]), 0, 6, jit=.2)
    for i in range(len(RIO) - 1):
        for s in (-1, 1):
            (x0, z0), (x1, z1) = RIO[i], RIO[i + 1]
            dx, dz = x1 - x0, z1 - z0; l = math.hypot(dx, dz); nx, nz = -dz / l * s, dx / l * s
            for t in (.2, .7):
                x, z = x0 + dx * t + nx * (RIO_W + R.uniform(-.1, .25)), z0 + dz * t + nz * (RIO_W + R.uniform(-.1, .25))
                if leito(x, z) < -.45: continue
                mundo.torno(x, TOPO - .02, z, [(R.uniform(.12, .26), 0), (R.uniform(.1, .22), R.uniform(.1, .18)), (0, R.uniform(.12, .24))], R.choice([0x8a8a96, 0x9a98a4, 0xa8a0a8]), 0, 6, jit=.2)

    # ---------------- o penhasco: três patamares de pedra ----------------
    ESTRATOS = [0x6e6072, 0x7c6c7c, 0x63566a, 0x877786, 0x72647a]
    PEDRA = .03                                  # o shader dá textura e musgo

    # ---- pedras que emergem da lagoa, juncos e pétalas ----
    def pedra_agua(x, z, r, em):
        base = TOPO + leito(x, z) - .05; H = WL + em - base
        prof = [(r * .9, 0), (r * 1.02, H * .5), (r * .96, H * .82), (r * .7, H - .04), (r * .38, H), (0, H + .02)]
        mundo.torno(x, base, z, prof, mul(R.choice(ESTRATOS), R.uniform(.95, 1.15)), PEDRA, 8, jit=.12)
        mundo.torno(x, WL + .015, z, [(r * 1.02, 0), (r * 1.1, .02), (r * 1.1, .02)], 0xe8f6ff, .35, 10)   # anel de espuma
        col_ext(x, z, r * .85)
    for x, z, r, em in ((-44.4, -5.0, .75, .45), (-42.8, -4.2, .5, .3), (-45.0, 3.4, .65, .4), (-47.8, 3.2, .6, .35), (-47.6, -5.2, .55, .3),
                        (-36.6, 1.4, .5, .28), (-30.2, 7.6, .6, .35), (-34.2, 8.2, .45, .24)):
        pedra_agua(x, z, r, em)
    for cx, cz, r, dep, soft in POCAS:   # juncos e taboas na margem
        for i in range(int(r * 7)):
            a = R.uniform(0, 2 * PI); rr = r * R.uniform(1.0, 1.3); x, z = cx + math.cos(a) * rr, cz + math.sin(a) * rr
            if x < -49.4 or med(x, z) > .85 or leito(x, z) < -.35: continue
            h = R.uniform(.7, 1.4)
            mundo.torno(x, TOPO, z, [(.022, 0), (.014, h), (0, h + .03)], R.choice([0x4a8a40, 0x5a9a48, 0x3f7a3a]), 0, 4)
            if i % 4 == 0:
                mundo.torno(x, TOPO + h - .16, z, [(0, 0), (.045, .04), (.045, .24), (0, .3)], 0x6a4a30, 0, 6)
    for _ in range(70):   # pétalas boiando
        pc = R.choice((POCAS[0], POCAS[2])); a = R.uniform(0, 2 * PI); rr = R.uniform(.3, .92) * (pc[2] - .4)
        x, z = pc[0] + math.cos(a) * rr, pc[1] + math.sin(a) * rr
        if x < -47.6 and pc[2] > 5: continue
        if leito(x, z) > -.2: continue
        b = R.uniform(0, PI); u, v = math.cos(b) * .07, math.sin(b) * .07; c = R.choice([0xffb0d0, 0xffd0e0, 0xf8f0ff])
        mundo.quad((x - u, WL + .014, z - v), (x + v * .6, WL + .014, z - u * .6), (x + u, WL + .014, z + v), (x - v * .6, WL + .014, z + u * .6), c, .45)

    def coluna(x, z, r, y0, y1, c):
        """pilar facetado de pedra, com topo de musgo"""
        seg = R.randint(6, 8); g = R.uniform(0, 1)
        J = [R.uniform(.82, 1.18) for _ in range(seg)]
        niveis = [(y0, 1.0), (y0 + (y1 - y0) * R.uniform(.3, .45), R.uniform(.92, 1.08)), (y0 + (y1 - y0) * R.uniform(.65, .8), R.uniform(.85, 1.02)), (y1 - .16, .96), (y1, .74)]
        aneis = []
        for y, k in niveis:
            aneis.append([(x + math.cos(g + i * 2 * PI / seg) * r * k * J[i] * R.uniform(.94, 1.06), y + (R.uniform(-.07, .07) if y0 < y < y1 - .2 else 0),
                           z - math.sin(g + i * 2 * PI / seg) * r * k * J[i]) for i in range(seg)])
        for n in range(len(aneis) - 1):
            a, b = aneis[n], aneis[n + 1]
            cor = mul(c, R.uniform(.9, 1.1))
            for i in range(seg):
                j = (i + 1) % seg
                mundo.tri(a[i], a[j], b[j], mul(cor, R.uniform(.94, 1.06)), PEDRA); mundo.tri(a[i], b[j], b[i], cor, PEDRA)
        musgo = R.choice([0x4a8a4a, 0x559a50, 0x3f7a48, c])
        top = aneis[-1]
        for i in range(seg): mundo.tri((x, y1 + .04, z), top[i], top[(i + 1) % seg], musgo, PEDRA)

    PATAMARES = ((-51.35, 3.9, 3.7), (-51.9, 7.5, 3.7), (-52.6, 10.7, 6.3))   # (frente x, topo, base)
    for fx, ty, base in PATAMARES:
        z = -9.0
        while z < 7.4:
            r = R.uniform(.5, .85)
            atras = abs(z - PZ) < 4.0                  # atrás da queda: o pé da parede é a gruta
            b = base if atras else -.6
            topo = ty - R.uniform(.08, .2) if atras else ty + R.uniform(-.55, .55)
            f = fx - (.3 if atras else R.uniform(-.1, .3))
            if atras and ty > 10: topo = 10.55         # debaixo do bico
            coluna(f - r, z, r, b, topo, R.choice(ESTRATOS))
            coluna(f - r * 2.3, z + R.uniform(-.3, .3), r * 1.1, b if atras else b - .3, min(topo, ty) - .1, mul(R.choice(ESTRATOS), .85))
            z += r * 1.15
    # fundo maciço e pilares altos que emolduram o portal
    for z in np.arange(-8.8, 7.3, 1.25):
        if abs(z - PZ) < 3.6:
            coluna(-54.6, z, .9, 3.7, 10.4, mul(R.choice(ESTRATOS), .8))
        else:
            coluna(-54.1, z, 1.0, -.6, 11.4 + 1.5 * math.sin(z * 1.3), mul(R.choice(ESTRATOS), .8))
    for s in (-1, 1):
        for dz, h, r, x in ((3.9, 15.8, .85, -53.6), (4.9, 14.0, .8, -53.1), (5.9, 12.3, .75, -53.5)):
            coluna(x, PZ + s * dz, r, 8.2, h, R.choice(ESTRATOS))
    # pedras soltas na base, ladeando a queda
    for x, z, r, h in ((-50.3, PZ - 4.3, .85, 2.3), (-50.3, PZ + 4.3, .85, 2.0), (-50.1, -6.6, .7, 1.3), (-50.0, 5.2, .75, 1.0), (-49.8, -7.6, .55, .6)):
        coluna(x, z, r, -2.4, h, R.choice(ESTRATOS))
    # bico de pedra por onde o portal despeja
    mundo.caixa(-52.2, 11.02, PZ, 2.4, .42, 3.3, 0x564a70, PEDRA)
    mundo.caixa(-52.2, 10.55, PZ, 1.7, .55, 2.5, 0x4a3e62, PEDRA)
    for s in (-1, 1):
        viga(mundo, (-53.2, 11.55, PZ + s * 1.65), (-50.95, 11.3, PZ + s * 1.85), .36, .46, 0x4a3e62, PEDRA)
        cristal(-51.05, 11.45, PZ + s * 1.9, .55, 0x70e0ff)
        viga(mundo, (-51.15, 11.02, PZ + s * 1.45), (-52.6, 9.6, PZ + s * 1.45), .3, .3, 0x40365a, PEDRA)

    # ---------------- a gruta secreta atrás da cortina ----------------
    for s in (-1, 1):                                   # paredes laterais (até o teto)
        for x in np.arange(-56.6, -50.8, .95):
            coluna(x, PZ + s * R.uniform(3.85, 4.1), .85, -2.6, 4.2, R.choice(ESTRATOS))
    for z in np.arange(PZ - 3.6, PZ + 3.7, 1.0):        # fundo
        coluna(-57.3, z, .85, -2.6, 4.2, mul(R.choice(ESTRATOS), .75))
    for x in np.arange(-56.6, -51.2, 1.05):             # teto
        for z in np.arange(PZ - 3.3, PZ + 3.4, 1.1):
            coluna(x + R.uniform(-.1, .1), z + R.uniform(-.1, .1), .85, 3.55 + R.uniform(-.15, .2), 4.3, mul(R.choice(ESTRATOS), .8))
    mundo.caixa(-54.3, 3.98, PZ, 5.6, .3, 7.8, 0x514860, PEDRA)     # laje que fecha o teto
    for i in range(34):                                 # estalactites
        x, z = R.uniform(-55.8, -51.6), PZ + R.uniform(-3.0, 3.0); h = R.uniform(.2, .7)
        mundo.torno(x, 3.65, z, [(0, -h), (R.uniform(.07, .14), 0)], R.choice(ESTRATOS), PEDRA, 6)
    # patamar seco no fundo (chão em y=0), com degrau e altar do segredo
    mundo.caixa(-55.3, -1.3, PZ, 2.9, 2.5, 6.8, 0x5e5468, PEDRA)
    mundo.caixa(-55.3, -.04, PZ, 2.8, .06, 6.6, 0x8a7e96, PEDRA)
    for k in range(9): mundo.caixa(-53.95, -.03, PZ - 3.0 + k * .75, .24, .09, .68, mul(0xa89ab8, R.uniform(.9, 1.1)), PEDRA)
    mundo.torno(-55.5, 0, PZ, [(1.0, 0), (.95, .14), (.7, .16), (.68, .3), (0, .3)], 0x6a5e80, PEDRA, 10); col_ext(-55.5, PZ, .7)
    mundo.caixa(-55.5, .55, PZ, .7, .42, 1.05, 0x7a4a2c)                      # baú
    mundo.caixa(-55.5, .80, PZ, .74, .1, 1.09, 0x8a5634)
    mundo.caixa(-55.5, .74, PZ, .66, .06, .99, 0xffd860, .9)                  # luz escapando pela tampa
    for dz in (-.4, 0, .4): mundo.caixa(-55.14, .58, PZ + dz, .04, .5, .09, 0xe0b040, .25)
    cristal(-55.5, 1.55, PZ, .8, 0x80f0ff)
    bri.leque((-55.2, 1.0, PZ), (0, 0, 1), (0, 1, 0), .8, 0x2a1e08, 0, 16)
    for i in range(70):                                 # moedas
        a = R.uniform(0, 2 * PI); rr = R.uniform(.75, 1.5)
        mundo.torno(-55.5 + math.cos(a) * rr * .6, .005, PZ + math.sin(a) * rr, [(.06, 0), (.06, .025), (0, .025)], 0xffd040, .4, 7)
    for i, c in enumerate((0x50e0ff, 0xc070ff, 0xff70c0, 0x60ffc0)):
        for s in (-1, 1):
            cristal(-56.2 + i * .9, 0 if i < 2 else -.2, PZ + s * (2.9 - .1 * i), R.uniform(.7, 1.4), c)
    for i in range(14):                                 # runas na parede do fundo
        x, y, z = -56.45, 1.2 + 1.5 * math.sin(i / 13 * PI), PZ - 2.2 + i * .34
        c = 0x70f0ff if i % 2 else 0xd090ff
        mundo.quad((x, y + .16, z), (x, y, z - .09), (x, y - .16, z), (x, y, z + .09), c, .9)
    LM.luz(-55.0, 1.6, PZ); LM.luz(-52.2, 2.4, PZ)

    # trepadeiras e moitas penduradas
    for z in (-8.2, -6.9, -5.4, 3.6, 5.3, 6.6):
        for fx, ty, base in PATAMARES:
            if R.random() < .35: continue
            h = R.uniform(.8, 2.0)
            for i in range(int(h / .2)):
                yy = ty - i * .2; x = fx + .22 + math.sin(i * .7 + z) * .05
                mundo.caixa(x, yy, z, .03, .22, .03, 0x3f6a34)
                mundo.bola(x, yy, z + R.uniform(-.12, .12), .09, R.choice([0x58a850, 0x3f8a44, 0x78c060]), FOLHA, 5, 3, .5)
            mundo.bola(fx + .22, ty - h, z, .11, R.choice([0xff9ac0, 0xb090ff, 0x80e0ff]), .5, 6, 4)
            moita(fx - .3, ty + .1, z, .8, False)
    for x, z, k, c, y in ((-53.6, -7.4, 1.05, ROSA, 11.1), (-53.5, 5.6, 1.15, ROSA, 11.1), (-52.4, -7.9, .8, VERDE, 7.5), (-52.4, 6.3, .8, VERDE, 7.5)):
        arvore(x, y, z, k, c)

    # ---------------- o portal mágico ----------------
    N = 26
    anel = lambda i, rr, dx=0.0: (PX + dx, PY + math.sin(i * 2 * PI / N) * rr, PZ + math.cos(i * 2 * PI / N) * rr)
    for i in range(N):
        a, b = anel(i, PR + .22, .05), anel(i + .92, PR + .22, .05)
        if abs((i + .5) * 2 * PI / N - 1.5 * PI) < .6: continue
        viga(mundo, a, b, .74, .64, mul(R.choice([0x4a3e62, 0x564a70, 0x40365a]), R.uniform(.92, 1.1)), PEDRA)
        if abs((i + .5) * 2 * PI / N - 1.5 * PI) > .6: viga(mundo, anel(i, PR - .02, .28), anel(i + 1, PR - .02, .28), .07, .09, 0x60e8ff, .85)     # fio de luz por dentro
        if i % 2 == 0 and abs((i + .5) * 2 * PI / N - 1.5 * PI) > .7:   # runas
            x, y, z = anel(i + .46, PR + .24, .36)
            c = 0x70f0ff if i % 4 == 0 else 0xd090ff
            mundo.quad((x, y + .15, z), (x, y, z - .08), (x, y - .15, z), (x, y, z + .08), c, .85)
            bri.leque((x + .02, y, z), (0, 0, 1), (0, 1, 0), .32, mul(c, .35), 0, 10)
    for i in (1, 4, 6.5, 9, 12):   # pontas de cristal coroando o arco
        a = i * 2 * PI / N
        y, z = PY + math.sin(a) * (PR + .75), PZ + math.cos(a) * (PR + .75)
        cristal(PX + .05, y, z, 1.0 if i == 6.5 else .75, 0x70e0ff if i == 6.5 else 0xc080ff)
    bri.leque((PX + .15, PY, PZ), (0, 0, 1), (0, 1, 0), 5.4, 0x2a1458, 0, 36)
    bri.leque((PX + .2, PY, PZ), (0, 0, 1), (0, 1, 0), 3.6, 0x14304a, 0, 36)
    for i in range(34):   # estilhaços flutuando em volta
        a = R.uniform(-.2, PI + .2); rr = PR + R.uniform(.9, 1.8)
        x, y, z = PX + R.uniform(.1, .8), PY + math.sin(a) * rr, PZ + math.cos(a) * rr
        h = R.uniform(.08, .2); c = R.choice([0x80f0ff, 0xd0a0ff, 0xff90e0])
        mundo.torno(x, y, z, [(0, -h), (h * .45, 0), (0, h)], c, VAG, 5)
        bri.leque((x, y, z), (0, 0, 1), (0, 1, 0), h * 2.6, mul(c, .25), 0, 8, VAG)
    LM.luz(PX + 1.0, PY - .6, PZ); LM.luz(-49.0, 1.2, PZ); LM.luz(-51.5, 7.0, PZ)

    # arco-íris suave na névoa (aditivo)
    cores = [0xff3030, 0xffa030, 0xffe040, 0x50e050, 0x40b0ff, 0x6050ff, 0xb050e0]
    for bi, c in enumerate(cores):
        r0 = 4.6 + bi * .15; r1 = r0 + .15; cc = mul(c, .09)
        for s in range(36):
            a0 = .08 * PI + s * .84 * PI / 36; a1 = a0 + .84 * PI / 36
            q = lambda r, a: (-47.9, WL + r * math.sin(a), PZ + r * math.cos(a))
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
    toro(-40.2, -3.0); toro(-42.4, 6.4); toro(-29.0, 2.0); toro(-27.8, -3.2)
    LM.luz(-46.0, 1.5, -1.0); LM.luz(-33.0, 1.2, 5.4)

    # deck de banho
    for i in range(7): mundo.caixa(-40.0, .05, -5.9 + i * .3, 2.2, .06, .27, mul(R.choice([0xa87850, 0x9a6a46, 0xb88a5c]), R.uniform(.94, 1.06)))
    for x in (-41.0, -39.0):
        for z in (-6.0, -3.9): mundo.caixa(x, -.15, z, .12, .35, .12, 0x6b4230)
    mundo.caixa(-40.0, .48, -6.0, 1.4, .06, .42, 0x8a5c3c)
    mundo.caixa(-40.5, .26, -6.0, .08, .4, .36, 0x6b4230); mundo.caixa(-39.5, .26, -6.0, .08, .4, .36, 0x6b4230)
    mundo.caixa(-39.9, .6, -4.3, .5, .06, .34, 0xf4f0ea); mundo.caixa(-39.9, .56, -4.3, .52, .03, .36, 0x50b0d0)      # toalhas
    mundo.torno(-39.3, .08, -3.9, [(.13, 0), (.15, .24), (.13, .24)], 0xb98a5a, 0, 10)                                 # balde
    col_ext(-40.0, -4.9, 1.15, 1.1)
    # pedras grandes
    for x, z, r in ((-50.0, -8.2, .8), (-49.8, 6.6, .9), (-44.0, -8.4, .7), (-36.0, -9.2, .8), (-28.8, 8.4, .7), (-40.0, 9.2, .8)): pedra_grande(x, z, r)

    # ---------------- árvores, moitas, flores ----------------
    arvore(-31.8, TOPO, -6.4, 2.0, ROSA)                     # a grande cerejeira
    for x, z, k, c in ((-37.0, -6.8, 1.35, VERDE), (-44.5, -8.6, 1.25, ROSA), (-30.0, 10.0, 1.3, ROSA), (-38.6, 9.0, 1.2, VERDE), (-45.0, 7.4, 1.4, VERDE), (-29.4, 3.0, 1.0, ROSA), (-41.6, 7.0, 1.1, ROSA)):
        if med(x, z) > .8: print('árvore fora da ilha, pulada', x, z); continue
        arvore(x, TOPO, z, k, c)
        for i in range(3):
            mx, mz = x + R.uniform(-1.1, 1.1), z + R.uniform(-1.1, 1.1)
            if leito(mx, mz) > -.05: moita(mx, TOPO, mz, R.uniform(.6, .9))
    for i in range(90):   # flores em volta das águas
        pc = R.choice((POCAS[0], POCAS[2])); a = R.uniform(0, 2 * PI); rr = pc[2] + R.uniform(.3, 1.6)
        x, z = pc[0] + math.cos(a) * rr, pc[1] + math.sin(a) * rr
        if x > -49.6 and med(x, z) < .85 and leito(x, z) > -.02: flor(x, TOPO, z, 1.0)
    tufos(CASC, TOPO, 1500, lambda x, z: leito(x, z) < -.02 or x < -50.0 or (abs(z - BZ) < 1.0 and x > -29))

    # lírios, lótus e juncos
    for cx, cz, r, dep, soft in (POCAS[2], POCAS[0]):
        for i in range(24 if r > 5 else 16 if r > 3.5 else 11):
            a = R.uniform(0, 2 * PI); rr = R.uniform(.2, .8) * (r - .5)
            px, pz = cx + math.cos(a) * rr, cz + math.sin(a) * rr
            if px < -44.8 and r > 5: continue
            mundo.torno(px, WL + .045, pz, [(R.uniform(.28, .46), 0), (R.uniform(.27, .44), .008), (0, .008)], R.choice([0x3f9a50, 0x4aa858, 0x35884a]), 0, 12)
            if i % 3 == 0:
                for j in range(8):
                    b = j * PI / 4
                    mundo.torno(px + math.cos(b) * .06, WL + .04, pz + math.sin(b) * .06, [(.035, 0), (.055, .07), (0, .16)], R.choice([0xff90c0, 0xffb0d8, 0xc890ff]), .55, 4)
                mundo.bola(px, WL + .08, pz, .05, 0xffe070, .9, 6, 4)
    for i in range(36):
        a = R.uniform(0, 2 * PI); pc = POCAS[2]; rr = pc[2] + R.uniform(-.1, .5); px, pz = pc[0] + math.cos(a) * rr, pc[1] + math.sin(a) * rr
        if med(px, pz) > .85 or leito(px, pz) < -.3: continue
        h = R.uniform(.6, 1.1); mundo.caixa(px, TOPO + h / 2, pz, .02, h, .02, 0x6a8a3a)
        if i % 3 == 0: mundo.bola(px, TOPO + h, pz, .04, 0x6a3a24, 0, 6, 4, 1.8)
        else: blade(mundo, px, TOPO, pz, h, 0x5a9a44, R.uniform(0, 6), .05)

    # ---------------- magia: cristais, cogumelos, vagalumes, lanternas flutuantes ----------------
    for x, z, h, c in ((-49.0, -3.6, 1.5, 0x50e0ff), (-49.2, 1.7, 1.2, 0xc070ff), (-45.8, -4.9, .8, 0xff70c0), (-44.0, 1.8, .7, 0x50e0ff), (-34.0, 8.9, 1.0, 0xc070ff),
                       (-36.2, 2.0, .6, 0x60ffc0), (-31.0, 7.9, .8, 0x50e0ff), (-39.5, -8.0, .9, 0xff70c0), (-47.5, 6.2, 1.1, 0x60ffc0), (-42.4, -2.6, .6, 0xc070ff)):
        cristal(x, TOPO + min(0, leito(x, z)), z, h, c); LM.luz(x, TOPO + h * .5, z) if h >= 1.4 else None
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
    pol = [(-38.6, -2.8), (-38.6, 7.0)]
    for (x, z) in pol:
        mundo.torno(x, TOPO, z, [(.1, 0), (.07, 3.0), (0, 3.04)], 0x6b4230, 0, 7); col_ext(x, z, .1)
    corda = [(-38.6, 3.1 - .4 * math.sin(PI * i / 18), pol[0][1] + (pol[1][1] - pol[0][1]) * i / 18) for i in range(19)]
    for a, b in zip(corda, corda[1:]): viga(mundo, a, b, .025, .025, 0x3a2a24)
    for i in range(1, 9):
        t = i / 9; z = pol[0][1] + (pol[1][1] - pol[0][1]) * t; y = 3.1 - .4 * math.sin(PI * t)
        pass
        c = R.choice([0xff8a6a, 0xffd070, 0xff90c0, 0x90e0ff])
        mundo.torno(-38.6, y - .42, z, [(.1, 0), (.17, .1), (.19, .22), (.12, .36), (.05, .4)], c, .75, 8)
        bri.leque((-38.6, y - .25, z), (1, 0, 0), (0, 1, 0), .7, mul(c, .2), 0, 10); bri.leque((-38.6, y - .25, z), (0, 0, 1), (0, 1, 0), .7, mul(c, .2), 0, 10)
    # cristais embaixo da ilha
    for t in beirada(CASC, 12):
        x, z = borda(CASC, t, .8); y = TOPO - R.uniform(4, 9)
        mundo.torno(x, y, z, [(0, 0), (.3, -.6), (0, -R.uniform(1.4, 2.6))], R.choice([0x50e0ff, 0xc070ff, 0xff70c0]), .85, 6)
    G['CASC_CAM'] = [(-58.0, -51.5, 3.6, 17.5, -4.5, 2.5), (-58.0, -49.9, -3.0, 17.5, -9.5, -4.4), (-58.0, -49.9, -3.0, 17.5, 2.4, 7.6),
                     (-58.0, -56.7, -3.0, 3.6, -4.4, 2.4)]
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
