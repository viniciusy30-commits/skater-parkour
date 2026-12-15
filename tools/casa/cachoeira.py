# -*- coding: utf-8 -*-
"""Terceira ilha (v95): vale com penhasco, UMA cachoeira enorme saindo do portal, lagoa, rio largo no meio, lago dos lírios,
gruta secreta (vazia) atrás da cortina d'água, pavilhão, caminhos, lanternas e jardim mágico. Sem árvores.
Todos os números que o jogo precisa (leito d'água, limites do penhasco e da gruta) vão para CasaDados.kt (exportar_kotlin):
o Kotlin não repete nenhum deles."""
import math
import numpy as np

import forma
CASC = (-48.5, -1.0, 21.5, 19.0)      # cx, cz, a, b (base do contorno; o contorno final é orgânico: forma.py)
def _wE(p):
    t = min(1.0, max(0.0, (math.cos(p) + .2) / .6)); return t * t * (3 - 2 * t)
def _lobos(p):   # o lado do penhasco (oeste) fica reto; o resto ganha baías e penínsulas
    return 1.0 + _wE(p) * (.09 * math.sin(3 * p + .4) + .07 * math.sin(5 * p + 1.7) + .03 * math.sin(7 * p + .5))
forma.registrar(CASC, _lobos, 3.6)
WL = -.12                              # nível da água
PZ = -1.0                              # eixo da cachoeira, do portal e da gruta
XF = -58.5                             # frente do penhasco (1º patamar)
# lagoas: cx, cz, raio, profundidade, suavidade da margem (lagoa da cachoeira, poço da gruta, lago dos lírios)
POCAS = [(-52.6, -1.0, 5.6, 2.60, 3.0), (-58.6, -1.0, 3.0, 2.20, 1.3), (-45.4, 8.0, 3.5, 1.80, 1.7)]   # lagoa da cachoeira e poço da gruta
XR = -46.2; ZR = forma.z_borda(CASC, XR, 1) - .2                              # onde o rio despenca pela borda sul
RIO_PTS = [(-50.0, 3.2), (-43.4, 6.4), (-48.0, 10.6), (-46.0, 13.6), (XR, ZR)]   # rio sinuoso: sai da lagoa e cai pela borda
RIO_W = 4.2; RIO_D = 1.9; RIO_S = 2.3
ZF0 = ZR - 5.0; ZF1 = ZR + .2          # perto da borda o leito sobe: a água fica rasa e transborda
# limites andáveis (o Kotlin prende o personagem aqui)
PENH = -57.4        # pé do penhasco: de x < PENH só se entra pela boca da gruta
GSALA = -61.5       # a boca vira salão
GFUNDO = -69.2      # parede do fundo do salão
BOCA = 3.7          # meia largura da boca
SALA = 5.6          # meia largura do salão
RESP = (-35.0, -12.0)
PORTAIS = False         # v104: sem portais; as ilhas se cruzam pulando (gravidade baixa). True devolve os portais de teleporte
PAD_A = (-32.0, -1.0)    # portal de chão na ilha da cachoeira
PAD_B = (-15.6, 0.5)    # o da ilha da casa   # onde o personagem reaparece depois de nadar demais
MASK = (-66.0, -14.0, 190, 170)   # ox, oz, nx, nz da máscara d'água (célula 0,2)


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
    if x > -28.0: return 0.0
    d = 0.0
    for cx, cz, r, dep, soft in POCAS:
        d = max(d, dep * suave((r - math.hypot(x - cx, z - cz)) / soft))
    m = min(dseg(x, z, RIO[i], RIO[i + 1]) for i in range(len(RIO) - 1))
    d = max(d, RIO_D * suave((RIO_W - m) / RIO_S) * (1.0 - .45 * suave((z - ZF0) / (ZF1 - ZF0))))
    return -d


def kotlin_consts():
    """linhas 'const val' para o CasaDados.kt"""
    cx, cz, a, b = CASC
    L = [('CCX', cx), ('CCZ', cz), ('CA', a), ('CB', b), ('PENH', PENH), ('GZ', PZ), ('BOCA', BOCA), ('SALA', SALA), ('GSALA', GSALA), ('GFUNDO', GFUNDO),
         ('RIO_W', RIO_W), ('RIO_D', RIO_D), ('RIO_S', RIO_S), ('RESP_X', RESP[0]), ('RESP_Z', RESP[1]), ('MASK_OX', MASK[0]), ('MASK_OZ', MASK[1]),
         ('ZF0', ZF0), ('ZF1', ZF1), ('PAD_AX', PAD_A[0]), ('PAD_AZ', PAD_A[1]), ('PAD_BX', PAD_B[0]), ('PAD_BZ', PAD_B[1])]
    s = ''.join('    const val %s = %.3ff\n' % (n, v) for n, v in L)
    s += '    const val MASK_NX = %d\n    const val MASK_NZ = %d\n' % (MASK[2], MASK[3])
    return s


def construir(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; mul = G['mul']; PI = math.pi
    ilha = G['ilha']; borda = G['borda']; beirada = G['beirada']; cristal = G['cristal']; viga = G['viga']
    col_ext = G['col_ext']; moita = G['moita']; lampiao = G['lampiao']; tufos = G['tufos']
    pedra_grande = G['pedra_grande']; flor = G['flor']; blade = G['blade']; mix = G['mix']; laje = G['laje']
    TOPO = G['TOPO']; EXP = G['EXP']
    import lar_moveis as LM
    import detalhes as D
    FOLHA = D.FOLHA; VAG = D.VAGALUME

    G['CASC'] = CASC; G['POCAS'] = POCAS; G['RIO'] = RIO
    cx0, cz0, ca, cb = CASC

    def med(x, z): return forma.medida(CASC, x, z)

    def terra(x, z, m=0.0):
        """ponto de chão firme, dentro da ilha, fora d'água, longe do penhasco"""
        return med(x, z) < .83 and leito(x, z) > -.02 - m and x > PENH + .5

    # ---------------- a ilha: laterais + topo escavado (malha polar) ----------------
    def corte(x, z):
        """na boca do rio a borda da ilha afunda (suave), para o chão ficar POR BAIXO da água e a água passar por cima"""
        wx = 1.0 - suave((abs(x - XR) - (RIO_W + .9)) / 2.8)
        wz = suave((z - (cz0 + 8.0)) / 5.0)
        return -.62 * wx * wz
    ilha(CASC, TOPO, 20, seg=170, fan=False, alt=lambda x, z: TOPO + corte(x, z), sem=lambda x, z: corte(x, z) < -.04)
    NR, NS = 76, 280
    T = [i * 2 * PI / NS for i in range(NS)]

    def pt(i, j):
        k = max(j / NR, .002); x, z = borda(CASC, T[i % NS], k)
        kk = j / NR; ramp = max(0.0, min(1.0, (kk - .93) / .07))
        return (x, TOPO + (leito(x, z) if j < NR else 0.0) + corte(x, z) * ramp, z)

    def cor_chao(yb, x, z):
        h = R.uniform(.97, 1.03)
        if x < XF + .6 and abs(z - PZ) < SALA + 1.6 and yb >= -.2: return mul(R.choice([0x6a6074, 0x74687e, 0x625a6c]), h)
        if yb < -.02:                                           # dentro d'água: areia clara -> azul profundo
            t = min(1.0, (-yb - .02) / 1.6)
            return mul(mix(mix(0xe6d9a6, 0x7fb8b0, min(1.0, t * 3.0)), 0x4f90b4, max(0.0, t - .35) / .65), h)
        perto = min(leito(x + dx_, z + dz_) for dx_, dz_ in ((1.1, 0), (-1.1, 0), (0, 1.1), (0, -1.1), (.8, .8), (-.8, -.8), (.8, -.8), (-.8, .8)))
        n = math.sin(x * .23) * math.cos(z * .19) + .6 * math.sin(x * .61 + z * .47)
        verde = mix(mix(0x8cc24c, 0x6fae45, .5 + n * .35), 0x5da046, max(0.0, math.sin(x * .09 + 1.3) * math.cos(z * .08)) * .6)
        if perto < -.05: verde = mix(verde, 0xecd9a0, .85 if perto < -.12 else .5)   # praia de areia na margem
        if x < PENH - .5: verde = mix(verde, 0x6a6a74, .55)          # sob o penhasco o chão é pedra
        return mul(verde, h)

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
    POOL, FLUXO, ESPUMA, PORTAL, GOTA, NEVOA, DISCO, FAISCA, FEIXE = .1, .2, .3, .4, .5, .6, .7, .8, .9

    def ponto(path, t):
        """curva suave (Catmull-Rom) pelos pontos (x, y, z, meia-largura)"""
        n = len(path) - 1; i = min(n - 1, int(t * n)); f = t * n - i
        p0, p1, p2, p3 = path[max(0, i - 1)], path[i], path[i + 1], path[min(n, i + 2)]
        return [.5 * (2 * p1[c] + (p2[c] - p0[c]) * f + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * f * f + (3 * p1[c] - p0[c] - 3 * p2[c] + p3[c]) * f ** 3) for c in range(4)]

    def queda(path, impactos, ns=30, nv=90, extra=0.0, tipo=FLUXO, larg=1.0, bojo_k=.2, v0=0.0, dest=None, lado=None, grudar=None):
        alvo = dest if dest is not None else agua
        pts = [ponto(path, i / nv) for i in range(nv + 1)]
        vs = [v0]
        for a, b in zip(pts, pts[1:]): vs.append(vs[-1] + math.dist(a[:3], b[:3]))
        lados = []
        for i in range(nv + 1):
            a, b = pts[max(0, i - 3)], pts[min(nv, i + 3)]
            dx, dz = b[0] - a[0], b[2] - a[2]; l = math.hypot(dx, dz)
            lados.append(lado if lado else ((-dz / l, dx / l) if l > 1e-4 else (0.0, 1.0)))
        def V(i, j):
            x, y, z, hw = pts[i]; s = j / ns * 2 - 1; lx, lz = lados[i]
            espuma = max([0.0] + [1 - math.hypot(x - ix, y - iy) / 1.6 for ix, iy in impactos])
            bojo = (1 - s * s) * bojo_k              # a lâmina é arredondada, não um papel
            xf = x + extra + bojo + s * hw * larg * lx; zf = z + s * hw * larg * lz
            if grudar: zf = grudar(xf, y, z)
            return ((xf, y + (extra * .3), zf), (s, vs[i], espuma), hw * larg)
        for i in range(nv):
            for j in range(ns):
                q = [V(i, j), V(i, j + 1), V(i + 1, j + 1), V(i + 1, j)]
                for k in (0, 1, 2, 0, 2, 3):
                    p, n, hw = q[k]
                    alvo.vert(p, int(min(1, hw / 3) * 255) << 16, tipo, n)
        return vs[-1]

    # ---- portal: disco em redemoinho ----
    PX, PY, PR = -61.2, 16.1, 3.5
    NA, NRr = 56, 9
    for j in range(NRr):
        for i in range(NA):
            def V(ii, jj):
                a = ii * 2 * PI / NA; r = jj / NRr
                return ((PX, PY + math.sin(a) * r * PR, PZ + math.cos(a) * r * PR), (math.cos(a) * r, math.sin(a) * r, 0))
            q = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3): agua.vert(q[k][0], 0, PORTAL, q[k][1])

    # ---- lagoas e rio: uma malha só (sem emendas), com a profundidade em cada vértice ----
    XI = -56.0                                   # onde a cortina bate na água
    def impacto(x, z):
        return math.hypot(x - XI, z - max(PZ - 4.2, min(PZ + 4.2, z)))
    def fluxo(x, z):
        """direção da correnteza (já ponderada pela proximidade do rio) codificada em 0..255 nos canais r e g"""
        m, k = min((dseg(x, z, RIO[i], RIO[i + 1]), i) for i in range(len(RIO) - 1))
        (x0, z0), (x1, z1) = RIO[k], RIO[k + 1]; l = math.hypot(x1 - x0, z1 - z0) + 1e-9
        w = 1 - suave((m - RIO_W * .6) / 1.6)
        return (int((.5 + .5 * (x1 - x0) / l * w) * 255) << 16) | (int((.5 + .5 * (z1 - z0) / l * w) * 255) << 8)
    CEL = .26
    cache = {}
    def vp(i, k):
        if (i, k) not in cache:
            x, z = -66.0 + i * CEL, -14.0 + k * CEL
            cache[(i, k)] = (x, z, -leito(x, z) if med(x, z) < .985 else 0.0)
        return cache[(i, k)]
    for i in range(int(40.0 / CEL)):
        for k in range(int(34.0 / CEL)):
            q = [vp(i, k), vp(i, k + 1), vp(i + 1, k + 1), vp(i + 1, k)]
            if max(v[2] for v in q) < .05: continue
            for c in (0, 1, 2, 0, 2, 3):
                x, z, d = q[c]
                agua.vert((x, WL, z), fluxo(x, z), POOL, (d, impacto(x, z), 0))

    # ---- uma cachoeira só: enche a parte de baixo do portal, transborda pelo bico de pedra e despenca na lagoa ----
    GRANDE = [(-61.1, 12.75, PZ, 2.0), (-60.0, 12.7, PZ, 2.35), (-59.1, 12.62, PZ, 2.7), (-58.4, 12.4, PZ, 3.05), (-57.9, 11.5, PZ, 3.35),
              (-57.55, 9.7, PZ, 3.6), (-57.2, 7.5, PZ, 3.85), (-56.8, 5.0, PZ, 4.05), (-56.4, 2.6, PZ, 4.2), (XI, -.16, PZ, 4.3)]
    BATE = [(XI, -.1)]
    queda(GRANDE, BATE, ns=56, nv=190)
    queda(GRANDE, BATE, ns=44, nv=170, extra=.2, tipo=ESPUMA, larg=.95)
    queda(GRANDE[2:], BATE, ns=36, nv=130, extra=-.16, larg=.93)     # segunda lâmina: a cortina tem corpo
    # a água brotando dentro do portal: meia-lua cheia até o bico
    TOPW = PY - PR + 1.2
    for j in range(28):
        za, zb = -2.1 + j * 4.2 / 28, -2.1 + (j + 1) * 4.2 / 28
        def topo(z): return (PX + .12, TOPW + .06 * math.cos(z * 3), PZ + z)
        def baixo(z): return (PX + .14, PY - math.sqrt(max(0, PR * PR - z * z)) * .97, PZ + z)
        q = [(baixo(za), za / 2.1, 0), (baixo(zb), zb / 2.1, 0), (topo(zb), zb / 2.1, 1.4), (topo(za), za / 2.1, 1.4)]
        for k in (0, 1, 2, 0, 2, 3):
            p, u, v = q[k]; agua.vert(p, int(2.1 / 3 * 255) << 16, FLUXO, (u, v, .35))
    # ---- respingos (pulam em arco no shader) e névoa ----
    def gota(x, y, z, r):
        n = (R.random(), R.uniform(-.2, 1.1), R.uniform(-.7, .7))
        P = [(x + r, y, z), (x - r, y, z), (x, y + r * 1.4, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]
        for a, b, c in ((0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)):
            for k in (a, b, c): agua.vert(P[k], 0xd8f4ff, GOTA, n)
    for _ in range(240): gota(XI + R.uniform(-.4, .6), WL, PZ + R.uniform(-4.6, 4.6), R.uniform(.02, .07))
    for _ in range(90): gota(-58.2 + R.uniform(-.2, .4), 12.2, PZ + R.uniform(-2.6, 2.6), R.uniform(.02, .045))
    def puff(x, y, z, r):
        fase = R.random()
        q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for k in (0, 1, 2, 0, 2, 3):
            a, b = q[k]; agua.vert((x, y + b * r, z + a * r), 0xcfe8ff, NEVOA, (a, b, fase))
    for _ in range(44): puff(XI + R.uniform(-.4, 1.4), WL + R.uniform(.1, 1.6), PZ + R.uniform(-4.6, 4.6), R.uniform(.7, 1.4))
    for _ in range(8): puff(-58.6, 11.9, PZ + R.uniform(-2.6, 2.6), R.uniform(.5, .9))

    # ---------------- pedras e plantas dentro d'água ----------------
    ESTRATOS = [0x93a6ba, 0x9fb2c6, 0x8a9db2, 0xa8bacb, 0x98abc0, 0xa2b5c8]
    PEDRA = .03                                  # o shader dá textura e musgo

    def pedra_agua(x, z, r, em):
        base = TOPO + leito(x, z) - .05; H = WL + em - base
        prof = [(r * .9, 0), (r * 1.02, H * .5), (r * .96, H * .82), (r * .7, H - .04), (r * .38, H), (0, H + .02)]
        mundo.torno(x, base, z, prof, mul(R.choice(ESTRATOS), R.uniform(.95, 1.15)), PEDRA, 8, jit=.12)
        mundo.torno(x, WL + .015, z, [(r * 1.02, 0), (r * 1.1, .02), (r * 1.1, .02)], 0xe8f6ff, .35, 10)   # anel de espuma
        col_ext(x, z, r * .85)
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
        musgo = mul(c, 1.14)
        top = aneis[-1]
        for i in range(seg): mundo.tri((x, y1 + .04, z), top[i], top[(i + 1) % seg], musgo, PEDRA)

    def bowl(z):
        """o penhasco abraça o vale: as pontas avançam um pouco"""
        return min(.012 * (z - PZ) ** 2, 1.2)

    # ---------------- o penhasco (v99): blocos largos de pedra clara em 3 patamares com terraços de grama, como na referência ----------------
    def bloco(x, z, r, y0, y1, c, capa=None):
        """bloco hexagonal largo de pedra, topo chanfrado; capa = cor da grama no topo"""
        seg = 6; g = R.uniform(0, 1.05)
        J = [R.uniform(.94, 1.08) for _ in range(seg)]
        niveis = [(y0, 1.0), (y0 + (y1 - y0) * .55, R.uniform(.98, 1.05)), (y1 - .32, .99), (y1, .8)]
        aneis = [[(x + math.cos(g + i * 2 * PI / seg) * r * k * J[i], y, z - math.sin(g + i * 2 * PI / seg) * r * k * J[i]) for i in range(seg)] for y, k in niveis]
        for n in range(len(aneis) - 1):
            a, b = aneis[n], aneis[n + 1]
            for i in range(seg):
                j = (i + 1) % seg; cor = mul(c, R.uniform(.9, 1.1))
                mundo.tri(a[i], a[j], b[j], cor, PEDRA); mundo.tri(a[i], b[j], b[i], mul(cor, .94), PEDRA)
        top = aneis[-1]; cc = capa if capa is not None else mul(c, 1.1)
        for i in range(seg): mundo.tri((x, y1 + .06, z), top[i], top[(i + 1) % seg], cc, PEDRA)

    def verde_():
        return mix(R.choice([0x86c04a, 0x74b246, 0x92c850]), 0x5da046, R.random() * .4)

    TIER = ((XF, 5.2), (XF - 1.8, 9.4), (XF - 3.4, 12.8))
    BASE_BOCA = 4.3                                # em cima da boca da gruta
    ARCOS = ()                                     # v101: as grutas de enfeite foram trocadas por rocha
    for ti, (fx, ty) in enumerate(TIER):
        z = -17.2
        while z < 15.4:
            r = R.uniform(.95, 1.55); dz = z - PZ
            boca = ti == 0 and abs(dz) < BOCA + .6
            if ti == 0 and any(abs(z - za) < 2.3 for za in ARCOS): z += r * 1.7; continue      # aqui ficam os arcos das grutas
            f = fx + bowl(z) - R.uniform(0, .35)
            c = R.choice(ESTRATOS)
            if boca: b0, top = BASE_BOCA, ty - R.uniform(.1, .25)
            else:
                b0 = -.6 if ti == 0 else TIER[ti - 1][1] - 1.6; top = ty + R.uniform(-.5, .5)
            if ti > 0 and abs(dz) < 4.6: f -= 1.2; top = ty                                     # canal da água: parede recuada
            bloco(f - r, z, r, b0, top, c, capa=(verde_() if R.random() < .3 and not boca and abs(dz) > 4.6 else None))
            z += r * 1.7
    for ti, (fx, ty) in enumerate(TIER):                                                         # terraços de grama no alto de cada patamar
        nx = TIER[ti + 1][0] if ti + 1 < len(TIER) else -64.8
        for z0 in np.arange(-17.2, 15.4, 1.7):
            zc = z0 + .85
            if abs(zc - PZ) < (5.6 if ti == 0 else 4.8): continue
            if ti == 0 and any(abs(zc - za) < 2.4 for za in ARCOS): continue
            xa = fx + bowl(zc) - 2.5; xb = nx - 1.0
            mundo.caixa((xa + xb) / 2, ty + .12, zc, xa - xb, .6, 1.76, verde_())
    # a massa de trás: blocos que sobem como uma montanha, mais alta perto do portal, com grama no topo
    for z in np.arange(-17.0, 15.4, 1.9):
        dz = abs(z - PZ)
        h = 14.6 + 1.6 * math.sin(z * .8) + max(0.0, 8.5 - dz) * .62
        bloco(-65.6, z + R.uniform(-.2, .2), R.uniform(1.5, 1.9), 8.0, h, mul(R.choice(ESTRATOS), .92), capa=verde_() if dz > 4.6 else None)
    for z in np.arange(-16.5, 14.8, 2.1):
        bloco(-68.6, z + 1.0, R.uniform(1.6, 2.0), -3.0, 11.5 + 2.0 * math.sin(z * .6), mul(R.choice(ESTRATOS), .85), capa=verde_())
    # pedras que emolduram o portal: degraus de blocos dos dois lados
    for s_ in (-1, 1):
        for dz_, h_, r_ in ((4.6, 19.8, 1.15), (6.1, 18.0, 1.2), (7.7, 16.2, 1.25), (9.3, 14.4, 1.3)):
            bloco(-63.0, PZ + s_ * dz_, r_, 11.0, h_, R.choice(ESTRATOS), capa=verde_() if dz_ > 5 else None)
    bloco(-63.4, PZ, 1.7, 14.0, 21.6, R.choice(ESTRATOS), capa=verde_())                         # sobre o arco
    # fileira de pedras redondas no pé do penhasco
    for z in np.arange(-17.0, 15.6, 1.35):
        dz = abs(z - PZ)
        if dz < 6.2 or any(abs(z - za) < 2.7 for za in ARCOS): continue
        rr = R.uniform(.55, 1.05); x = XF + .9 + bowl(z) + R.uniform(0, .8) + rr
        bloco(x, z, rr, -.5, rr * R.uniform(1.0, 1.9), mul(R.choice(ESTRATOS), 1.02))
    # bico de pedra por onde o portal despeja
    BICO = 12.4
    mundo.caixa(-59.85, BICO - .25, PZ, 3.5, .5, 6.0, 0x4f6a82, PEDRA)
    mundo.caixa(-59.95, BICO - 1.05, PZ, 2.8, 1.1, 5.0, 0x436078, PEDRA)
    mundo.caixa(-60.2, BICO - 2.3, PZ, 2.4, 1.5, 4.0, 0x3a566e, PEDRA)
    for s in (-1, 1):
        viga(mundo, (-61.2, BICO + .45, PZ + s * 2.15), (-58.3, BICO + .2, PZ + s * 3.15), .5, .62, 0x436078, PEDRA)       # muretas do bico
        cristal(-58.7, BICO + .3, PZ + s * 3.25, .75, 0x70e0ff)
        cristal(-60.0, BICO + .2, PZ + s * 2.7, .5, 0xa8f0ff)

    # ---------------- a gruta secreta atrás da cortina d'água: grande e VAZIA ----------------
    ZB, ZS = BOCA + .55, SALA + .55
    for s in (-1, 1):
        for x in np.arange(XF + .2, GSALA - .1, -.85):                         # paredes da boca
            coluna(x, PZ + s * (ZB + R.uniform(0, .25)), .8, -2.6, 4.7, R.choice(ESTRATOS))
        for z in np.arange(ZB, ZS + .4, .85):                                  # ombro: onde a boca se abre no salão
            coluna(GSALA - .3, PZ + s * z, .8, -2.6, 6.8, R.choice(ESTRATOS))
        for x in np.arange(GSALA - 1.0, GFUNDO - 1.6, -.95):                   # paredes do salão
            coluna(x, PZ + s * (ZS + R.uniform(0, .3)), .9, -2.6, 7.0, R.choice(ESTRATOS))
    for z in np.arange(PZ - ZS - .4, PZ + ZS + .5, .9):                        # parede do fundo
        coluna(GFUNDO - 1.1, z, .95, -2.6, 7.0, mul(R.choice(ESTRATOS), .75))
    for x in np.arange(XF - .6, GSALA, -1.0):                                  # teto da boca
        for z in np.arange(PZ - BOCA, PZ + BOCA + .1, 1.0):
            coluna(x + R.uniform(-.1, .1), z + R.uniform(-.1, .1), .85, 4.0 + R.uniform(-.15, .2), 5.0, mul(R.choice(ESTRATOS), .85))
    for x in np.arange(GSALA - .4, GFUNDO - 1.3, -1.1):                        # teto do salão: abóbada de pedra
        for z in np.arange(PZ - ZS - .6, PZ + ZS + .7, 1.1):
            alto = 5.5 + .9 * (1 - ((z - PZ) / (ZS + .6)) ** 2)                # mais alto no meio
            coluna(x + R.uniform(-.1, .1), z + R.uniform(-.1, .1), .95, alto + R.uniform(-.2, .15), 7.4, mul(R.choice(ESTRATOS), .8))
    mundo.caixa(-66.2, 7.2, PZ, 10.4, .5, 2 * ZS + 2.6, 0x45596e, PEDRA)       # laje que fecha o teto do salão
    mundo.caixa(-60.0, 5.1, PZ, 3.8, .35, 2 * ZB + 1.2, 0x45596e, PEDRA)       # e a da boca
    for i in range(54):                                                         # estalactites do salão
        x, z = R.uniform(-68.8, -62.0), PZ + R.uniform(-5.0, 5.0)
        alto = 5.5 + .9 * (1 - ((z - PZ) / (ZS + .6)) ** 2); h = R.uniform(.3, 1.5) * (1.4 if i % 9 == 0 else 1.0)
        mundo.torno(x, alto + .15, z, [(0, -h), (R.uniform(.09, .22) * (1.5 if h > 1 else 1), 0)], R.choice(ESTRATOS), PEDRA, 6)
    for i in range(14):                                                         # e as da boca
        x, z = R.uniform(-61.0, -58.8), PZ + R.uniform(-3.2, 3.2); h = R.uniform(.2, .8)
        mundo.torno(x, 4.1, z, [(0, -h), (R.uniform(.07, .15), 0)], R.choice(ESTRATOS), PEDRA, 6)
    for i in range(12):                                                         # estalagmites só junto das paredes: o meio do salão fica livre
        lado = R.choice((-1, 1)); x = R.uniform(-68.6, -62.4); z = PZ + lado * R.uniform(SALA - .9, SALA - .2); h = R.uniform(.3, 1.1)
        mundo.torno(x, 0, z, [(R.uniform(.16, .3), -.1), (0, h)], R.choice(ESTRATOS), PEDRA, 6)
    # luz do salão: cristais nas paredes (nada no chão) e halos no piso
    CORES = (0x50e0ff, 0x70f0ff, 0x9af4ff, 0x60ffd8)
    for i, x in enumerate(np.linspace(-62.6, -68.4, 7)):
        for s in (-1, 1):
            c = CORES[(i + (s > 0)) % 4]; h = R.uniform(.8, 1.7)
            cristal(x, 0, PZ + s * (SALA - .35), h, c)
            bri.leque((x, .03, PZ + s * (SALA - 1.3)), (1, 0, 0), (0, 0, 1), 1.5, mul(c, .17), 0, 14)
    for i, z in enumerate(np.linspace(PZ - 4.4, PZ + 4.4, 5)):
        c = CORES[i % 4]; cristal(GFUNDO - .15, 0, z, R.uniform(1.0, 1.9), c)
        bri.leque((GFUNDO + 1.0, .03, z), (1, 0, 0), (0, 0, 1), 1.6, mul(c, .15), 0, 14)
    for i in range(9):                                                          # cristais que pendem do teto
        x, z = R.uniform(-68.4, -62.6), PZ + R.uniform(-4.6, 4.6); h = R.uniform(.6, 1.3); c = R.choice(CORES)
        mundo.torno(x, 6.1, z, [(0, -h), (h * .17, -h * .35), (h * .15, 0)], c, .85, 6)
        bri.leque((x, 6.1 - h * .5, z), (1, 0, 0), (0, 1, 0), h * 1.2, mul(c, .26), 0, 12); bri.leque((x, 6.1 - h * .5, z), (0, 0, 1), (0, 1, 0), h * 1.2, mul(c, .26), 0, 12)
    LM.luz(-63.0, 2.8, PZ); LM.luz(-67.4, 3.0, PZ); LM.luz(-59.2, 2.4, PZ)

    # ---------------- o portal mágico ----------------
    N = 30
    anel = lambda i, rr, dx=0.0: (PX + dx, PY + math.sin(i * 2 * PI / N) * rr, PZ + math.cos(i * 2 * PI / N) * rr)
    for i in range(N):
        ang = (i + .5) * 2 * PI / N
        if abs(ang - 1.5 * PI) < .6: continue                                   # embaixo fica a saída da água
        a, b = anel(i, PR + .28, .05), anel(i + .92, PR + .28, .05)
        viga(mundo, a, b, .96, .84, mul(R.choice([0x436078, 0x4f6a82, 0x3a566e]), R.uniform(.92, 1.1)), PEDRA)
        viga(mundo, anel(i, PR - .02, .36), anel(i + 1, PR - .02, .36), .09, .11, 0x60e8ff, .85)     # fio de luz por dentro
        if i % 2 == 0 and abs(ang - 1.5 * PI) > .7:                             # runas
            x, y, z = anel(i + .46, PR + .3, .46)
            c = 0x70f0ff if i % 4 == 0 else 0xb8f8ff
            mundo.quad((x, y + .19, z), (x, y, z - .1), (x, y - .19, z), (x, y, z + .1), c, .85)
            bri.leque((x + .02, y, z), (0, 0, 1), (0, 1, 0), .4, mul(c, .35), 0, 10)
    for i in (1, 4, 7.5, 11, 14):                                               # pontas de cristal coroando o arco
        a = i * 2 * PI / N
        y, z = PY + math.sin(a) * (PR + .95), PZ + math.cos(a) * (PR + .95)
        cristal(PX + .05, y, z, 1.4 if i == 7.5 else 1.0, 0x70e0ff if i == 7.5 else 0xa8f0ff)
    bri.leque((PX + .15, PY, PZ), (0, 0, 1), (0, 1, 0), 7.0, 0x0e3a5a, 0, 40)
    bri.leque((PX + .2, PY, PZ), (0, 0, 1), (0, 1, 0), 4.6, 0x14507a, 0, 40)
    for i in range(44):                                                         # estilhaços flutuando em volta
        a = R.uniform(-.2, PI + .2); rr = PR + R.uniform(1.1, 2.4)
        x, y, z = PX + R.uniform(.1, 1.0), PY + math.sin(a) * rr, PZ + math.cos(a) * rr
        h = R.uniform(.1, .26); c = R.choice([0x80f0ff, 0xb8f8ff, 0x60d8ff])
        mundo.torno(x, y, z, [(0, -h), (h * .45, 0), (0, h)], c, VAG, 5)
        bri.leque((x, y, z), (0, 0, 1), (0, 1, 0), h * 2.6, mul(c, .25), 0, 8, VAG)
    LM.luz(PX + 1.0, PY - .6, PZ); LM.luz(XI + .6, 1.4, PZ); LM.luz(-59.5, 7.6, PZ)

    # ---------------- portais de chão: uma em cada ilha; pisar nele teletransporta para o outro ----------------
    def portal_chao(px, pz, dest):
        """anel de pedra com runas, disco em redemoinho, coluna de luz e faíscas subindo; sem plataforma: é só pisar"""
        y0 = TOPO
        mundo.torno(px, y0 - .03, pz, [(.98, .03), (1.0, .13), (1.12, .19), (1.32, .15), (1.42, .05), (1.44, -.02)], 0x4f6a82, PEDRA, 32)       # anel de pedra
        mundo.torno(px, y0 + .02, pz, [(1.0, 0), (0, 0)], 0x061a30, 0, 32)                                                                       # fundo escuro do disco
        for k in range(12):                                                                                                                       # runas acesas sobre o anel
            a = k * 2 * PI / 12 + .12
            c = 0x70f0ff if k % 2 == 0 else 0xb8f8ff
            mundo.caixa(px + math.cos(a) * 1.2, y0 + .205, pz + math.sin(a) * 1.2, .22 if k % 2 == 0 else .1, .02, .07, c, .9, -a)
        for k in range(6):                                                                                                                        # cristais pequenos em volta
            a = k * 2 * PI / 6 + .5
            cristal(px + math.cos(a) * 1.62, y0, pz + math.sin(a) * 1.62, .42 + .2 * (k % 2), R.choice([0x70e0ff, 0x9af4ff, 0xb8f8ff]))
        bri.leque((px, y0 + .08, pz), (1, 0, 0), (0, 0, 1), 3.4, 0x14587e, 0, 30)                                                                 # brilho no chão
        bri.leque((px, y0 + 1.6, pz), (1, 0, 0), (0, 1, 0), 1.7, 0x0e4a70, 0, 20); bri.leque((px, y0 + 1.6, pz), (0, 0, 1), (0, 1, 0), 1.7, 0x0e4a70, 0, 20)
        LM.luz(px, y0 + 1.1, pz)
        # camada da água: disco, coluna de luz e faíscas (o shader anima)
        NA, NR_ = 36, 4
        for j in range(NR_):
            for i in range(NA):
                def V(ii, jj):
                    a_ = ii * 2 * PI / NA; r_ = jj / NR_
                    return ((px + math.cos(a_) * r_ * 1.0, y0 + .075, pz + math.sin(a_) * r_ * 1.0), (math.cos(a_) * r_, math.sin(a_) * r_, 0))
                q = [V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)]
                for k in (0, 1, 2, 0, 2, 3): dest.vert(q[k][0], 0, DISCO, q[k][1])
        for raio, alt, u0 in ((.98, 3.4, 0.0), (.55, 2.6, .5)):

            NS_ = 28
            for i in range(NS_):
                a0, a1 = i * 2 * PI / NS_, (i + 1) * 2 * PI / NS_
                P0 = (px + math.cos(a0) * raio, y0 + .1, pz + math.sin(a0) * raio); P1 = (px + math.cos(a1) * raio, y0 + .1, pz + math.sin(a1) * raio)
                T0 = (P0[0], y0 + .1 + alt, P0[2]); T1 = (P1[0], y0 + .1 + alt, P1[2])
                u_a, u_b = i / NS_ + u0, (i + 1) / NS_ + u0
                for p_, uu, hh in ((P0, u_a, 0), (P1, u_b, 0), (T1, u_b, 1), (P0, u_a, 0), (T1, u_b, 1), (T0, u_a, 1)):
                    dest.vert(p_, 0, FEIXE, (uu * 6.0, hh, 1.0 if raio > .8 else .6))
        for _ in range(30):                                                                                                                       # faíscas que sobem em espiral
            r_ = R.uniform(.15, .95); fz = R.uniform(.025, .055); n = (R.random(), r_, R.uniform(0, 2 * PI))
            c0 = (px, y0 + .1, pz)
            P = [(c0[0] + fz, c0[1], c0[2]), (c0[0] - fz, c0[1], c0[2]), (c0[0], c0[1] + fz * 1.5, c0[2]), (c0[0], c0[1] - fz, c0[2]), (c0[0], c0[1], c0[2] + fz), (c0[0], c0[1], c0[2] - fz)]
            for a_, b_, c_ in ((0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)):
                for k in (a_, b_, c_): dest.vert(P[k], 0xb8f8ff, FAISCA, n)
    if PORTAIS:
        portal_chao(PAD_A[0], PAD_A[1], agua)               # na ilha da cachoeira
        portal_chao(PAD_B[0], PAD_B[1], G['agua3'])         # na ilha da casa

    # arco-íris suave na névoa (aditivo)
    cores = [0xff3030, 0xffa030, 0xffe040, 0x50e050, 0x40b0ff, 0x6050ff, 0xb050e0]
    for bi, c in enumerate(cores):
        r0 = 5.8 + bi * .18; r1 = r0 + .18; cc = mul(c, .09)
        for s_ in range(40):
            a0 = .08 * PI + s_ * .84 * PI / 40; a1 = a0 + .84 * PI / 40
            q = lambda r, a: (XI + 3.2, WL + r * math.sin(a), PZ + r * math.cos(a))
            bri.quad(q(r0, a0), q(r1, a0), q(r1, a1), q(r0, a1), cc, 1)

    # ---- o rio despenca pela borda sul da ilha e cai até o infinito (camada própria; some devagar com a profundidade) ----
    xr = XR
    zb0 = forma.z_borda(CASC, xr, 1)
    HW = RIO_W - .05
    A2 = G['agua2']
    _zc = {}
    def zb(x):
        k = round(x, 2)
        if k not in _zc: _zc[k] = forma.z_borda(CASC, k, 1)
        return _zc[k]
    def grudar(x, y, off):
        """a lâmina acompanha a curva da borda da ilha (sem atravessar o chão); mais fundo, volta a ficar reta"""
        w = suave((-y - 8.0) / 26.0)
        return zb(x) * (1 - w) + zb0 * w + off
    # (x, y, afastamento da borda, meia largura): passa por cima da grama e cai solta, bem fora da parede de terra
    BORDA = [(xr, WL - .01, -.25, HW), (xr, WL - .1, .12, HW), (xr, -.55, .5, HW + .05), (xr, -1.6, 1.0, HW + .1), (xr, -4.0, 1.4, HW + .1), (xr, -8.5, 1.6, HW - .1), (xr, -14.5, 1.6, HW - .3)]
    LONGE = [(xr, -14.5, 1.6, HW - .3), (xr, -70.0, 1.6, HW - .6), (xr, -200.0, 1.6, HW - 1.0), (xr, -480.0, 1.6, HW - 1.6)]
    SEM = [(xr, -1e4)]                           # sem ponto de impacto: a água não bate em nada, segue caindo
    def gr(x, y, z): return grudar(x, y, z)       # o 3º valor do ponto agora é o afastamento da borda
    kw = dict(dest=A2, lado=(1.0, 0.0), grudar=gr)
    v1 = queda(BORDA, SEM, ns=44, nv=120, **kw)
    v2 = queda(BORDA, SEM, ns=36, nv=100, extra=.18, tipo=ESPUMA, larg=.95, **kw)
    v3 = queda(BORDA[1:], SEM, ns=30, nv=90, extra=-.14, larg=.9, **kw)
    queda(LONGE, SEM, ns=44, nv=70, v0=v1, **kw)
    queda(LONGE, SEM, ns=36, nv=60, extra=.18, tipo=ESPUMA, larg=.95, v0=v2, **kw)
    queda(LONGE, SEM, ns=30, nv=50, extra=-.14, larg=.9, v0=v3, **kw)
    zl = zb0 - .3

    def puff2(x, y, z, r):
        fase = R.random(); q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for k in (0, 1, 2, 0, 2, 3):
            a_, b_ = q[k]; A2.vert((x, y + b_ * r, z + a_ * r), 0xcfe8ff, NEVOA, (a_, b_, fase))
    for i in range(26):                         # névoa ao longo da queda, mais rala quanto mais fundo
        puff2(xr + R.uniform(-HW * .7, HW * .7), -5.5 - i * 2.6 - i * i * .16, zl + R.uniform(.4, 1.9), 1.3 + i * .05)
    for _ in range(60): gota(xr + R.uniform(-HW * .9, HW * .9), R.uniform(-1.5, WL), zl + R.uniform(.2, 1.3), R.uniform(.02, .06))

    # ---------------- margens do rio: juncos, vitórias-régias, flores, pedras, cristais e luzinhas ----------------
    def junco(x, z, h):
        y = TOPO + leito(x, z)
        c = R.choice([0x3f8a44, 0x4c9a4a, 0x5cae54, 0x72b85a])
        blade(mundo, x, y - .02, z, h, c, R.uniform(0, 6.28), R.uniform(.03, .05))
        if h > .9 and R.random() < .5:           # espiga marrom de taboa
            mundo.torno(x, y + h * .72, z, [(0, 0), (.04, .02), (.04, .3), (0, .34)], 0x6a4326, 0, 6)
    NJ = 0

    for q_ in range(0, len(RIO) - 1):
        (xa, za), (xb_, zb_) = RIO[q_], RIO[q_ + 1]; l_ = math.hypot(xb_ - xa, zb_ - za) + 1e-9
        for lado in (-1, 1):
            if False:
                of_ = lado * (RIO_W * R.uniform(.78, 1.25))
                x0, z0 = xa - (zb_ - za) / l_ * of_, za + (xb_ - xa) / l_ * of_
                for _ in range(R.randint(4, 8)):
                    x_, z_ = x0 + R.uniform(-.5, .5), z0 + R.uniform(-.5, .5)
                    if med(x_, z_) < .8 and x_ > PENH + .5 and -.5 < leito(x_, z_) < .02: junco(x_, z_, R.uniform(.55, 1.5)); NJ += 1
    def vitoria(x, z, r, flor_=False):
        c = R.choice([0x3f9a4a, 0x4fae55, 0x58b860, 0x378c4c]); y = WL + .03
        mundo.torno(x, y, z, [(0, .018), (r * .55, .012), (r, 0)], c, 0, 9, jit=.05)
        mundo.torno(x, y - .004, z, [(r * 1.01, 0), (r * 1.01, .006)], mul(c, .72), 0, 9)
        if flor_:                                # lótus: pétalas rosa e miolo amarelo
            cp = R.choice([0xffb0d0, 0xff90b8, 0xffffff, 0xe8b8ff])
            for k in range(8):
                a0 = k * PI / 4
                mundo.tri((x, y + .03, z), (x + math.cos(a0 - .3) * .2, y + .05, z + math.sin(a0 - .3) * .2), (x + math.cos(a0 + .3) * .2, y + .05, z + math.sin(a0 + .3) * .2), cp, .35)
                mundo.tri((x + math.cos(a0) * .1, y + .13, z + math.sin(a0) * .1), (x + math.cos(a0 - .3) * .2, y + .05, z + math.sin(a0 - .3) * .2), (x + math.cos(a0 + .3) * .2, y + .05, z + math.sin(a0 + .3) * .2), mul(cp, .92), .35)
            mundo.torno(x, y + .03, z, [(0, 0), (.05, 0), (.04, .06), (0, .07)], 0xffd860, .5, 6)
    NV = 0
    for _ in range(420):                         # a lagoa do meio do rio fica cheia delas; no resto do rio, em grupinhos
        if NV >= 0: break
        if R.random() < .55: cx_, cz_ = -45.4, 8.0; ang = R.uniform(0, 2 * PI); rr_ = R.uniform(.4, 3.0) ** .95; x_, z_ = cx_ + math.cos(ang) * rr_, cz_ + math.sin(ang) * rr_
        else:
            k_ = R.randint(0, len(RIO) - 2); (xa, za), (xb_, zb_) = RIO[k_], RIO[k_ + 1]; t_ = R.random(); of_ = R.uniform(-RIO_W * .7, RIO_W * .7); l_ = math.hypot(xb_ - xa, zb_ - za) + 1e-9
            x_, z_ = xa + (xb_ - xa) * t_ - (zb_ - za) / l_ * of_, za + (zb_ - za) * t_ + (xb_ - xa) / l_ * of_
        if leito(x_, z_) < -.4 and z_ < ZR - 4.5 and med(x_, z_) < .9:
            vitoria(x_, z_, R.uniform(.28, .55), R.random() < .22); NV += 1
    # pedras lisas dentro e na beira d'água
    NP = 0
    for _ in range(300):

        if NP >= 0: break
        k_ = R.randint(0, len(RIO) - 2); (xa, za), (xb_, zb_) = RIO[k_], RIO[k_ + 1]; t_ = R.random(); l_ = math.hypot(xb_ - xa, zb_ - za) + 1e-9
        of_ = R.choice((-1, 1)) * RIO_W * R.uniform(.55, 1.1)
        x_, z_ = xa + (xb_ - xa) * t_ - (zb_ - za) / l_ * of_, za + (zb_ - za) * t_ + (xb_ - xa) / l_ * of_
        if leito(x_, z_) < -.45 and z_ < ZR - 3.5 and med(x_, z_) < .9: pedra_agua(x_, z_, R.uniform(.4, .8), R.uniform(.22, .42)); NP += 1
    # flores, moitas e cristais na margem
    NF = 0
    for _ in range(900):
        if NF >= 0: break
        k_ = R.randint(0, len(RIO) - 2); (xa, za), (xb_, zb_) = RIO[k_], RIO[k_ + 1]; t_ = R.random(); l_ = math.hypot(xb_ - xa, zb_ - za) + 1e-9
        of_ = R.choice((-1, 1)) * RIO_W * R.uniform(1.15, 1.9)
        x_, z_ = xa + (xb_ - xa) * t_ - (zb_ - za) / l_ * of_, za + (zb_ - za) * t_ + (xb_ - xa) / l_ * of_
        if terra(x_, z_) and z_ < ZR - 2.0:
            if NF % 5 == 0: moita(x_, TOPO, z_, R.uniform(.9, 1.4))
            elif NF % 11 == 3: cristal(x_, TOPO, z_, R.uniform(.5, 1.0), R.choice([0x70e0ff, 0x9af4ff, 0xb8f8ff]))
            else:
                for _j in range(3): flor(x_ + R.uniform(-.3, .3), TOPO, z_ + R.uniform(-.3, .3), R.uniform(.8, 1.2))
            NF += 1
    # luzinhas mágicas que pairam sobre a água
    NL = 0
    for _ in range(300):
        if NL >= 36: break
        k_ = R.randint(0, len(RIO) - 2); (xa, za), (xb_, zb_) = RIO[k_], RIO[k_ + 1]; t_ = R.random(); l_ = math.hypot(xb_ - xa, zb_ - za) + 1e-9
        of_ = R.uniform(-RIO_W * 1.2, RIO_W * 1.2)
        px_, pz_ = xa + (xb_ - xa) * t_ - (zb_ - za) / l_ * of_, za + (zb_ - za) * t_ + (xb_ - xa) / l_ * of_
        if med(px_, pz_) < .9 and pz_ < ZR - 3:
            py_ = WL + R.uniform(.5, 2.0); c_ = R.choice([0x80f0ff, 0xb8f8ff, 0xffe8b0, 0xd0ffe0])
            mundo.bola(px_, py_, pz_, .035, c_, VAG, 5, 3)
            bri.leque((px_, py_, pz_), (1, 0, 0), (0, 1, 0), .3, mul(c_, .3), 0, 8, VAG)
            NL += 1

    # cristais embaixo da ilha
    for t in beirada(CASC, 16):
        x, z = borda(CASC, t, .8); y = TOPO - R.uniform(4, 10)
        mundo.torno(x, y, z, [(0, 0), (.34, -.65), (0, -R.uniform(1.6, 3.0))], R.choice([0x50e0ff, 0x70f0ff, 0x9af4ff]), .85, 6)
    UPY0 = 21.0
    G['CASC_CAM'] = [(-61.6, -58.4, 4.3, UPY0, PZ - BOCA, PZ + BOCA),
                     (-70.8, -61.5, 5.7, UPY0, PZ - SALA - .3, PZ + SALA + .3),
                     (-61.6, -57.5, -3.0, UPY0, -17.8, PZ - BOCA - .1), (-61.6, -57.5, -3.0, UPY0, PZ + BOCA + .1, 15.8),
                     (-71.0, -61.5, -3.0, UPY0, -17.8, PZ - SALA - .3), (-71.0, -61.5, -3.0, UPY0, PZ + SALA + .3, 15.8),
                     (-71.4, -69.6, -3.0, UPY0, PZ - SALA - .4, PZ + SALA + .4)]
    horta_extra(G)
    piquenique(G)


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



# ---------------- área de piquenique (v105): deque redondo com caramanchão, mesa posta, lençol com guarda-sol, canteiros ----------------
PIQ = (-40.0, -5.6)      # centro do conjunto
def piquenique(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; mul = G['mul']; PI = math.pi; col_ext = G['col_ext']; TOPO = G['TOPO']
    ox, oz = PIQ; y0 = TOPO + leito(ox, oz); ANG = .32
    co, si = math.cos(ANG), math.sin(ANG)
    def W(lx, lz): return (ox + lx * co - lz * si, oz + lx * si + lz * co)
    def B(lx, ly, lz, sx, sy, sz, c, e=0, la=0.0):
        x, z = W(lx, lz); mundo.caixa(x, y0 + ly, z, sx, sy, sz, c, e, ANG + la)
    def T(lx, ly, lz, perfil, c, e=0, seg=14, sx=1, sz=1):
        x, z = W(lx, lz); mundo.torno(x, y0 + ly, z, perfil, c, e, seg, sx, sz)
    def Bo(lx, ly, lz, r, c, e=0, seg=8, stk=5, sy=1):
        x, z = W(lx, lz); mundo.bola(x, y0 + ly, z, r, c, e, seg, stk, sy)
    MAD = 0xb07a44; MAD2 = 0x7a4f2c; MAD3 = 0x946035; BRANCO = 0xf8f2e8; ROSA = 0xf4a0b8; CORAL = 0xe8604a; MENTA = 0x9ad8b8; MANT = 0xf6dc8a; LIL = 0xc8a8f0; VERM = 0xd8453a
    FLORES = [0xff7aa8, 0xffd860, 0xffffff, 0xc89aff, 0xff9a50, 0xff6a6a, 0x8ac8ff]
    DX, DZ, DR = 1.6, 0.0, 3.3                      # deque redondo
    DY = .12
    def D(lx, lz): return (DX + lx, DZ + lz)
    # ---- deque: disco de madeira com tábuas e borda de pedrinhas ----
    T(DX, 0, DZ, [(0, .06), (DR, .06), (DR + .08, .03), (DR + .08, 0)], MAD2, 0, 40)
    for k in range(-8, 9):
        zz = k * .38
        if abs(zz) >= DR - .1: continue
        ch = math.sqrt(DR * DR - zz * zz) - .06
        B(DX, DY - .02, DZ + zz, ch * 2, .06, .34, MAD if k % 2 else mul(MAD, .9))
    for k in range(34):
        a = k * 2 * PI / 34 + R.uniform(-.04, .04); rr = DR + .22 + R.uniform(-.06, .08)
        Bo(DX + math.cos(a) * rr, 0, DZ + math.sin(a) * rr, R.uniform(.12, .2), R.choice([0xaaa6b2, 0x9a96a2, 0xbab6c0, 0x8a8696]), 0, 7, 4, .6)
    # ---- caramanchão: 4 postes, vigas, caibros, trepadeira e luzinhas ----
    PH = 2.9; PO = 2.55
    posts = [(-PO, -PO), (PO, -PO), (PO, PO), (-PO, PO)]
    for (a, b) in posts:
        B(DX + a, PH / 2 + DY, DZ + b, .16, PH, .16, MAD2)
        T(DX + a, DY, DZ + b, [(.0, 0), (.16, 0), (.14, .12), (.0, .12)], MAD3, 0, 8)
        px, pz = W(DX + a, DZ + b); col_ext(px, pz, .2)
    for b in (-PO, PO): B(DX, PH + DY + .08, DZ + b, 2 * PO + .5, .14, .12, MAD3)
    for a in (-PO, PO): B(DX + a, PH + DY + .22, DZ, .12, .14, 2 * PO + .5, MAD2)
    for k in range(-5, 6): B(DX + k * .5, PH + DY + .34, DZ, .07, .07, 2 * PO + .7, MAD3)
    # trepadeira: fios verdes pendurados com flores nas pontas
    for _ in range(46):
        lx = DX + R.uniform(-PO, PO); lz = DZ + R.choice([-PO, PO, R.uniform(-PO, PO)])
        if R.random() < .4: lx = DX + R.choice([-PO, PO]); lz = DZ + R.uniform(-PO, PO)
        h = R.uniform(.25, .9)
        for q in range(3): Bo(lx, PH + DY - q * h / 3, lz + R.uniform(-.03, .03), R.uniform(.05, .09), R.choice([0x3f8a44, 0x4c9a4a, 0x5cae54]), 0, 5, 3)
        if R.random() < .6: Bo(lx, PH + DY - h, lz, .07, R.choice(FLORES), .3, 6, 4)
    for _ in range(30): Bo(DX + R.uniform(-PO, PO), PH + DY + .1, DZ + R.uniform(-PO, PO), R.uniform(.12, .2), R.choice([0x3f8a44, 0x4c9a4a, 0x5cae54]), 0, 6, 4, .6)
    # luzinhas em catenária entre as vigas
    def fio(a, b, n=14, sag=.35):
        for i in range(1, n):
            t = i / n; lx = a[0] + (b[0] - a[0]) * t; lz = a[1] + (b[1] - a[1]) * t; ly = PH + DY - .05 - sag * math.sin(PI * t)
            Bo(lx, ly, lz, .03, 0xfff0b0, .9, 5, 3)
            if i % 3 == 0:
                x, z = W(lx, lz); bri.leque((x, y0 + ly, z), (1, 0, 0), (0, 1, 0), .38, mul(0xffe090, .3), 0, 8, .91)
    c0 = D(-PO, -PO); c1 = D(PO, -PO); c2 = D(PO, PO); c3 = D(-PO, PO)
    fio(c0, c1); fio(c1, c2); fio(c2, c3); fio(c3, c0); fio(c0, c2, 18, .55); fio(c1, c3, 18, .55)
    # ---- mesa redonda posta ----
    mx, mz = W(*D(0, 0)); col_ext(mx, mz, .78)
    T(DX, DY, DZ, [(.0, 0), (.3, 0), (.3, .03), (.06, .08), (.06, .66), (.0, .66)], MAD2, 0, 12)
    T(DX, DY + .68, DZ, [(.0, 0), (.78, 0), (.78, .05), (.0, .05)], MAD, 0, 28)
    T(DX, DY + .72, DZ, [(.0, 0), (.8, 0), (.84, -.12), (.86, -.3), (.8, -.3), (.0, .0)], BRANCO, 0, 28)   # toalha com caimento
    T(DX, DY + .735, DZ, [(.0, 0), (.45, 0), (.45, .005)], ROSA, 0, 24)                                  # caminho de mesa
    T(DX, DY + .735, DZ, [(.0, 0), (.1, 0), (.1, .004)], BRANCO, 0, 12)
    # centro: jarro com flores
    T(DX - .1, DY + .74, DZ - .05, [(.0, 0), (.07, 0), (.1, .09), (.07, .19), (.05, .22)], 0x7ab8e8, .1, 12)
    for k in range(9):
        a = k * 2 * PI / 9; Bo(DX - .1 + math.cos(a) * .08, DY + .98 + R.uniform(0, .1), DZ - .05 + math.sin(a) * .08, .06, R.choice(FLORES), .3, 6, 4)
    # bolo em suporte alto
    T(DX + .3, DY + .74, DZ + .22, [(.0, 0), (.1, 0), (.03, .03), (.03, .2), (.17, .22), (.0, .22)], BRANCO, 0, 14)
    T(DX + .3, DY + .96, DZ + .22, [(.0, 0), (.14, 0), (.14, .08), (.0, .08)], ROSA, 0, 16)
    T(DX + .3, DY + 1.04, DZ + .22, [(.0, 0), (.14, 0), (.14, .02), (.0, .02)], BRANCO, 0, 16)
    for k in range(7):
        a = k * 2 * PI / 7; Bo(DX + .3 + math.cos(a) * .09, DY + 1.09, DZ + .22 + math.sin(a) * .09, .028, CORAL, .15, 6, 4)
    Bo(DX + .3, DY + 1.1, DZ + .22, .032, 0xc01830, .2, 6, 4)
    # bule e duas xícaras
    T(DX - .3, DY + .74, DZ + .3, [(.0, 0), (.08, 0), (.1, .07), (.085, .14), (.035, .16), (.0, .16)], MENTA, .1, 12)
    B(DX - .21, DY + .84, DZ + .3, .11, .03, .03, MENTA); T(DX - .3, DY + .9, DZ + .3, [(.0, 0), (.03, 0), (.025, .025)], MENTA, .1, 6)
    for dx_, dz_ in ((-.35, -.3), (.05, .45)):
        T(DX + dx_, DY + .74, DZ + dz_, [(.0, 0), (.12, 0), (.14, .01)], BRANCO, 0, 12)
        T(DX + dx_, DY + .75, DZ + dz_, [(.0, 0), (.04, 0), (.05, .07), (.0, .07)], 0xf2e8da, 0, 8)
    # frutas, vela-lanterna, guardanapos
    T(DX + .35, DY + .74, DZ - .32, [(.0, 0), (.12, 0), (.18, .08), (.0, .08)], 0xd89a50, 0, 12)
    for dx_, dz_, c_ in ((0, 0, 0xe83a2a), (.07, .06, 0xf0c030), (-.05, .06, 0x8acb3a), (.03, -.06, 0xf08020)): Bo(DX + .35 + dx_, DY + .86, DZ - .32 + dz_, .055, c_, .1, 7, 5)
    T(DX - .45, DY + .74, DZ - .28, [(.0, 0), (.06, 0), (.06, .02), (.05, .02), (.05, .13), (.0, .13)], 0x3a2c24, 0, 8)
    Bo(DX - .45, DY + .84, DZ - .28, .04, 0xffe090, .9, 6, 4)
    x, z = W(DX - .45, DZ - .28); bri.leque((x, y0 + DY + .86, z), (1, 0, 0), (0, 1, 0), .3, mul(0xffd890, .3), 0, 8, .91)
    # ---- cadeiras de vime com almofada ----
    def cadeira(cx, cz, cor_almof):
        f = math.atan2(cx - DX, -(cz - DZ))
        cf, sf = math.cos(f), math.sin(f)
        def C(dx, dy, dz, sx, sy, sz, c, ee=0):
            B(cx + dx * cf - dz * sf, DY + dy, cz + dx * sf + dz * cf, sx, sy, sz, c, ee, f)
        C(0, .44, 0, .5, .06, .5, 0xd8b070)
        for a_ in (-1, 1):
            for b_ in (-1, 1): C(a_ * .22, .22, b_ * .22, .05, .44, .05, MAD2)
        for k in range(-2, 3): C(k * .1, .78, -.24, .05, .6, .035, 0xd8b070)
        C(0, 1.08, -.24, .52, .05, .06, 0xc09858); C(0, .6, -.24, .5, .05, .06, 0xc09858)
        a_, b_ = W(cx + 0, cz + 0)
        mundo.torno(a_, y0 + DY + .47, b_, [(.0, 0), (.25, 0), (.27, .05), (.0, .07)], cor_almof, 0, 14)
        bx_, bz_ = W(cx + .2 * sf, cz - .2 * cf)
        mundo.bola(bx_, y0 + DY + .86, bz_, .2, cor_almof, 0, 10, 6, .5)
        col_ext(a_, b_, .36)
    cadeira(DX - 1.25, DZ + .1, ROSA); cadeira(DX + 1.25, DZ - .1, MENTA)
    # vasos nos pés do caramanchão
    for (a, b) in posts:
        lx, lz = DX + a * 1.12, DZ + b * 1.12
        T(lx, 0, lz, [(.0, 0), (.2, 0), (.26, .32), (.27, .36), (.22, .36), (.0, .3)], 0xc8603c, 0, 10)
        for _ in range(5): Bo(lx + R.uniform(-.12, .12), .42 + R.uniform(0, .15), lz + R.uniform(-.12, .12), R.uniform(.12, .18), R.choice([0x3f8a44, 0x4c9a4a, 0x5cae54]), 0, 6, 4)
        for _ in range(4): Bo(lx + R.uniform(-.14, .14), .55 + R.uniform(0, .18), lz + R.uniform(-.14, .14), .06, R.choice(FLORES), .3, 6, 4)
    # ---- lençol grande com franja, almofadas, cesta, livro, chapéu, frutas e limonada ----
    BX, BZ = -3.5, .4
    for i in range(10):
        for j in range(7):
            B(BX + (i - 4.5) * .4, .02, BZ + (j - 3) * .4, .4, .034, .4, VERM if (i + j) % 2 == 0 else BRANCO)
    for i in range(10):                                  # franjinha nas duas pontas
        for sgn in (-1, 1): B(BX + (i - 4.5) * .4, .02, BZ + sgn * (3.5 * .4 + .05), .07, .02, .12, BRANCO if i % 2 else VERM)
    for lx, lz, c_, an in ((BX - 1.2, BZ - .8, ROSA, .3), (BX - 1.5, BZ + .1, MANT, -.2), (BX - 1.0, BZ + .85, MENTA, .5)):
        Bo(lx, .08, lz, .3, c_, 0, 10, 6, .45)
    x, z = W(BX + .5, BZ - .9); mundo.torno(x, y0 + .035, z, [(.0, 0), (.3, 0), (.36, .24), (.34, .27), (.0, .27)], 0xc08a48, 0, 14)      # cesta
    B(BX + .5, .3, BZ - .9, .72, .03, .06, 0x9a6a38); B(BX + .5, .3, BZ - .9, .06, .03, .6, 0x9a6a38)
    for dx_, c_ in ((-.1, 0xf0e0b0), (.1, 0xe8c070)): T(BX + .5 + dx_, .26, BZ - .9, [(.0, 0), (.06, 0), (.07, .2), (.0, .22)], c_, 0, 8)
    Bo(BX + .35, .42, BZ - .88, .09, CORAL, .2, 7, 5); Bo(BX + .62, .4, BZ - .84, .07, MANT, .3, 7, 5)
    x, z = W(BX + 1.1, BZ + .2); mundo.torno(x, y0 + .035, z, [(.0, 0), (.055, 0), (.06, .3), (.025, .38), (.025, .44), (0, .44)], 0x2a7a3a, .1, 8)   # garrafa
    for k, (lx, lz) in enumerate(((BX + .9, BZ + .7), (BX + 1.3, BZ + .6))):                                                       # copos de limonada
        T(lx, .035, lz, [(.0, 0), (.04, 0), (.05, .13), (.045, .13), (.04, .02), (.0, .02)], 0xf8fcff, 0, 8); T(lx, .045, lz, [(.0, 0), (.042, 0), (.042, .09), (0, .09)], 0xf6e880, .1, 8)
    B(BX - .3, .05, BZ + .4, .34, .04, .26, 0x3a6aa8, 0, .3); B(BX - .3, .08, BZ + .4, .3, .03, .22, 0xf4ecd8, 0, .3)               # livro
    T(BX - .5, .035, BZ - .3, [(.0, 0), (.3, 0), (.3, .02), (.17, .02), (.16, .14), (.0, .16)], 0xe8c878, 0, 14)                    # chapéu de palha
    T(BX - .5, .08, BZ - .3, [(.17, 0), (.175, 0), (.175, .03), (.17, .03)], ROSA, 0, 14)
    x, z = W(BX + .15, BZ + .95); mundo.torno(x, y0 + .035, z, [(.0, 0), (.18, 0), (.2, .03)], BRANCO, 0, 14)                      # prato de melancia
    for k in range(3):
        a = k * 2.1; wx, wz = W(BX + .15 + math.cos(a) * .07, BZ + .95 + math.sin(a) * .07)
        mundo.tri((wx - .07, y0 + .06, wz), (wx + .07, y0 + .06, wz), (wx, y0 + .16, wz + .03), 0xe83a50, .1)
        mundo.tri((wx + .07, y0 + .06, wz), (wx - .07, y0 + .06, wz), (wx, y0 + .16, wz - .03), 0x3a8a3a, 0)
    # guarda-sol grande com barra recortada
    ux, uz = W(BX - .2, BZ - .2)
    mundo.caixa(ux, y0 + 1.3, uz, .06, 2.6, .06, 0xf0ece2); col_ext(ux, uz, .14)
    NS = 16; RR = 2.0
    for k in range(NS):
        a0 = k * 2 * PI / NS; a1 = (k + 1) * 2 * PI / NS; am = (a0 + a1) / 2; cc = ROSA if k % 2 == 0 else BRANCO
        p0 = (ux + math.cos(a0) * RR, y0 + 2.2, uz + math.sin(a0) * RR); p1 = (ux + math.cos(a1) * RR, y0 + 2.2, uz + math.sin(a1) * RR)
        pm = (ux + math.cos(am) * RR * .5, y0 + 2.62, uz + math.sin(am) * RR * .5)
        mundo.tri((ux, y0 + 2.78, uz), p1, p0, cc, 0)
        pb = (ux + math.cos(am) * (RR + .02), y0 + 2.04, uz + math.sin(am) * (RR + .02))                           # babado
        mundo.tri(p0, p1, pb, mul(cc, .96), 0); mundo.tri(p1, p0, pb, mul(cc, .9), 0)
    Bo(BX - .2, 2.78, BZ - .2, .07, 0xf0d070, .3, 8, 5)
    # ---- canteiros de flores, lavanda, tufos e moitas ao redor ----
    def flor(x, z, h=None, c=None):
        if leito(x, z) < -.01 or med(x, z) > .85: return
        h = h or R.uniform(.16, .34); c = c or R.choice(FLORES); yb = y0
        mundo.caixa(x, yb + h / 2, z, .014, h, .014, 0x4a8a3c)
        mundo.bola(x, yb + h + .02, z, R.uniform(.05, .075), c, .25, 6, 4)
        mundo.tri((x, yb + h * .35, z), (x + .09, yb + h * .5, z + .02), (x, yb + h * .42, z), 0x4a9a44)
    def med(x, z): return forma.medida(CASC, x, z)
    def lavanda(x, z):
        if leito(x, z) < -.01 or med(x, z) > .85: return
        for k in range(4):
            dx, dz = R.uniform(-.06, .06), R.uniform(-.06, .06); h = R.uniform(.22, .38)
            mundo.caixa(x + dx, y0 + h / 2, z + dz, .012, h, .012, 0x4a8a3c)
            mundo.caixa(x + dx, y0 + h + .04, z + dz, .035, .12, .035, R.choice([0x9a70d8, 0xb090e8, 0x8a60c8]), .15)
    def moita(x, z, r):
        if leito(x, z) < -.01 or med(x, z) > .85: return
        for _ in range(7):
            mundo.bola(x + R.uniform(-r, r) * .6, y0 + r * .5 + R.uniform(0, r * .3), z + R.uniform(-r, r) * .6, r * R.uniform(.5, .8), R.choice([0x3f8a44, 0x4c9a4a, 0x5cae54, 0x6cbc5c]), 0, 7, 4, .8)
        for _ in range(5): mundo.bola(x + R.uniform(-r, r) * .7, y0 + r * R.uniform(.5, 1.0), z + R.uniform(-r, r) * .7, .05, R.choice(FLORES), .3, 5, 3)
    for _ in range(150):                                  # anel de flores em volta de tudo
        a = R.uniform(0, 2 * PI); r = R.uniform(5.6, 7.4)
        x, z = W(DX - 1.6 + math.cos(a) * r * 1.05, math.sin(a) * r * .8)
        if R.random() < .3: lavanda(x, z)
        else: flor(x, z)
    for k in range(8):
        a = k * 2 * PI / 8 + .3; x, z = W(DX - 1.6 + math.cos(a) * 6.8, math.sin(a) * 5.2); moita(x, z, R.uniform(.35, .55))
    # caminho de pedras lisas do deque até a lagoa (oeste)
    for k in range(7):
        lx = DX - DR - .6 - k * .85 - 0; lz = 1.4 + math.sin(k * .8) * .5
        x, z = W(lx, lz)
        if leito(x, z) < -.01 or med(x, z) > .85: continue
        mundo.torno(x, y0, z, [(.0, .035), (.36, .03), (.4, 0)], R.choice([0xb4b0bc, 0xa8a4b0, 0xc0bcc8]), 0, 9, 1, .8) if False else mundo.torno(x, y0, z, [(.0, .035), (.36, .03), (.4, 0)], R.choice([0xb4b0bc, 0xa8a4b0, 0xc0bcc8]), 0, 9)
    # lanternas em estacas e vagalumes
    for lx, lz in ((DX + 3.6, -3.4), (DX + 3.9, 3.0), (DX - 3.0, 4.3), (BX - 2.4, BZ - 2.6), (BX + 2.5, BZ + 2.7)):
        x, z = W(lx, lz)
        if leito(x, z) < -.01 or med(x, z) > .85: continue
        mundo.caixa(x, y0 + .55, z, .05, 1.1, .05, MAD2)
        mundo.torno(x, y0 + 1.1, z, [(.0, 0), (.09, 0), (.1, .06), (.1, .2), (.0, .24)], 0x3a2c24, 0, 8)
        mundo.bola(x, y0 + 1.22, z, .075, 0xffe3a0, .9, 8, 5)
        bri.leque((x, y0 + 1.22, z), (1, 0, 0), (0, 1, 0), .5, mul(0xffd890, .3), 0, 10, .91)
        col_ext(x, z, .1)
    for _ in range(26):
        x, z = W(R.uniform(-8, 6), R.uniform(-5, 5)); y = y0 + R.uniform(.6, 2.4); c_ = R.choice([0xffe090, 0xd0ffa0, 0xffd0f0])
        mundo.bola(x, y, z, .035, c_, .91, 5, 3); bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), .24, mul(c_, .3), 0, 8, .91)
    for _ in range(5):
        x, z = W(R.uniform(-6, 5), R.uniform(-4, 4)); y = y0 + R.uniform(.9, 1.9); c_ = R.choice([0xffb0d0, 0xffe070, 0x90e0ff])
        bri.leque((x, y, z), (1, 0, 0), (0, 0, 1), .12, mul(c_, .5), 0, 6, .91)
