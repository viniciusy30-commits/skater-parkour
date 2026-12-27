"""Portal de entrada da caverna: arco de pedra que une a parede de tijolo da plataforma à ponta da muralha."""
import math, random
import ilha_rio as IR

E = (28.8, -26.3)            # ponta da muralha (leste)
W = (20.3, -20.3)            # direção da parede de tijolo da plataforma (oeste)
_L = math.hypot(W[0] - E[0], W[1] - E[1])
DU = ((W[0] - E[0]) / _L, (W[1] - E[1]) / _L)     # u: da muralha para a parede
DW = (-DU[1], DU[0])                              # w: profundidade (+ = lado do portal mágico)
UC, A, SPR, B = 5.2, 4.0, 4.5, 4.4                # centro, meia largura do vão, altura do arranque, flecha
PROF = 1.9                                        # meia profundidade
CASCA, PEDRA, CRIST, LUZ, FOLHA = IR.CASCA, IR.PEDRA, IR.CRIST, .95, IR.FOLHA
TIJOLO = (0x676e72, 0x6f767a, 0x5f666a, 0x747a7e, 0x636a6f)   # cinza que o gerador converte no bege das paredes
CLARA, CLARA2 = 0x868a8e, 0x787c81                             # pedra entalhada (sai creme)
OURO = 0xd9b867
GRAMA = (0x6fae45, 0x86c04a, 0x5da046)


def P(u, y, w=0.0):
    return (E[0] + DU[0] * u + DW[0] * w, y, E[1] + DU[1] * u + DW[1] * w)


def dist(x, z):
    """distância no chão até a massa do arco (os dois pés e o vão)"""
    rx, rz = x - E[0], z - E[1]
    u, w = rx * DU[0] + rz * DU[1], rx * DW[0] + rz * DW[1]
    return math.hypot(max(-2.0 - u, 0.0, u - 12.0), max(abs(w) - PROF, 0.0))


def curva(s):
    """vão do arco, s de 0 (pé leste) a 1 (pé oeste): devolve (u, y) e a normal para fora"""
    perna = SPR + .4; meia = math.pi * math.sqrt((A * A + B * B) / 2); tot = 2 * perna + meia
    d = s * tot
    if d < perna: return (UC - A, -.4 + d), (-1.0, 0.0)
    if d > tot - perna: return (UC + A, -.4 + (tot - d)), (1.0, 0.0)
    a = math.pi - (d - perna) / meia * math.pi
    u, y = UC + A * math.cos(a), SPR + B * math.sin(a)
    nu, ny = math.cos(a) / A, math.sin(a) / B; l = math.hypot(nu, ny)
    return (u, y), (nu / l, ny / l)


def construir(G):
    m, col = G['mundo'], G['col_ext']
    R = random.Random(4117)
    NS = 46
    WS = (-PROF, -1.25, -.45, .45, 1.25, PROF)
    T = []                                          # espessura da rocha em cada ponto do arco
    for i in range(NS + 1):
        s = i / NS
        (u, y), _ = curva(s)
        base = 2.1 if u < UC else 3.0
        T.append(base + .75 * math.sin(math.pi * s) ** 2 + R.uniform(-.3, .45) + (.55 if i % 5 == 2 else 0))

    def pt(i, k, w, jr=0.0, jw=0.0):
        (u, y), (nu, ny) = curva(i / NS)
        o = T[i] * k + jr
        return P(u + nu * o, y + ny * o, w + jw)

    def tri(a, b, c, cor, e=CASCA): m.tri(a, b, c, cor, e)

    def malha(g, cor_de):
        for i in range(len(g) - 1):
            for j in range(len(g[0]) - 1):
                a, b, c, d = g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]
                cor = cor_de(i, j)
                tri(a, b, c, cor); tri(a, c, d, IR.mulc(cor, .93))

    tom = lambda f=1.0: IR.mulc(R.choice(TIJOLO), f * R.uniform(.95, 1.06))
    # ---- as duas faces rochosas (relevo irregular), a abóbada de dentro e o lombo de cima
    K = (0.0, .28, .55, .8, 1.0)
    faces = {}
    for sg in (-1, 1):
        g = []
        for i in range(NS + 1):
            linha = []
            for j, k in enumerate(K):
                sali = 0.0 if j == 0 else R.uniform(-.1, .5) + (.3 if (i // 4 + j) % 3 == 0 else 0)
                if j == len(K) - 1: sali = R.uniform(-.55, -.1)
                linha.append(pt(i, k, sg * PROF, R.uniform(-.18, .18) if 0 < j < 4 else 0, sg * sali))
            g.append(linha)
        faces[sg] = g
        malha(g, lambda i, j: tom(1.0 if (i // 3 + j) % 2 else .91))
    for kk, lado, fator in ((0, 'dentro', .80), (len(K) - 1, 'cima', 1.0)):
        g = []
        for i in range(NS + 1):
            linha = [faces[-1][i][kk]]
            for w in WS[1:-1]:
                jr = R.uniform(0, .32) if lado == 'dentro' else R.uniform(-.25, .6)     # por dentro só para fora: o vão fica livre
                linha.append(pt(i, K[kk], w, jr, R.uniform(-.15, .15)))
            linha.append(faces[1][i][kk]); g.append(linha)
        if lado == 'dentro':
            malha(g, lambda i, j: tom(fator * (.9 if (i + j) % 3 == 0 else 1.0)))
        else:
            for i in range(NS):
                for j in range(len(g[0]) - 1):
                    a, b, c, d = g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]
                    alto = 9 / NS < 1 and curva((i + .5) / NS)[1][1] > .55
                    cor = IR.mulc(R.choice(GRAMA), R.uniform(.9, 1.08)) if alto else tom(.93)
                    e = 0 if alto else CASCA
                    tri(a, b, c, cor, e); tri(a, c, d, IR.mulc(cor, .93), e)
    for i in (0, NS):                               # fecha os pés
        anel = [faces[-1][i][j] for j in range(len(K))] + [faces[1][i][j] for j in range(len(K) - 1, -1, -1)]
        for j in range(1, len(anel) - 1): tri(anel[0], anel[j], anel[j + 1], tom(.85))

    # ---- moldura entalhada nas duas faces: aduelas, filete dourado e fio de luz
    def solido(q, w0, w1, cor, e=PEDRA):
        """q = 4 pontos (u, y); w0 = fundo, w1 = frente"""
        f = [P(u, y, w1) for u, y in q]; t = [P(u, y, w0) for u, y in q]
        tri(f[0], f[1], f[2], cor, e); tri(f[0], f[2], f[3], cor, e)
        for k in range(4):
            j = (k + 1) % 4
            tri(t[k], t[j], f[j], IR.mulc(cor, .74), e); tri(t[k], f[j], f[k], IR.mulc(cor, .74), e)

    def off(s, o):
        (u, y), (nu, ny) = curva(s); return (u + nu * o, y + ny * o)

    def faixa(s0, s1, o0, o1, w0, w1, cor, e=PEDRA):
        solido([off(s0, o0), off(s1, o0), off(s1, o1), off(s0, o1)], w0, w1, cor, e)

    N = 31
    for sg in (-1, 1):
        fr = lambda d: sg * (PROF + d)
        for i in range(N):
            s0, s1 = (i + .04) / N, (i + .96) / N
            par = i % 2 == 0
            faixa(s0, s1, .12, .98 if par else .82, fr(-.2), fr(.62 if par else .5), CLARA if par else CLARA2)
            faixa(i / N, (i + 1) / N, -.02, .14, fr(.1), fr(.72), OURO, 0)
            faixa(i / N, (i + 1) / N, 1.04, 1.16, fr(-.2), fr(.58), OURO, 0)
            if par and i != N // 2:                                      # runa brilhante
                sm = (i + .5) / N
                (u, y), (nu, ny) = curva(sm); u, y = u + nu * .52, y + ny * .52; tu, ty = -ny, nu
                for a, b in (((.19, 0), (0, .09)), ((0, .09), (-.19, 0)), ((-.19, 0), (0, -.09)), ((0, -.09), (.19, 0))):
                    tri(P(u, y, fr(.65)), P(u + nu * a[0] + tu * a[1], y + ny * a[0] + ty * a[1], fr(.65)),
                        P(u + nu * b[0] + tu * b[1], y + ny * b[0] + ty * b[1], fr(.65)), 0x70f0ff, CRIST)
        for i in range(62):                                              # fio de luz por dentro da moldura
            faixa(i / 62, (i + 1) / 62, -.06, .01, fr(.36), fr(.46), 0x60e8ff, CRIST)
        # impostas e bases
        for lu, sinal in ((UC - A, -1), (UC + A, 1)):
            for y0, y1, larg, d, cor in ((-.35, .45, 1.45, .9, CLARA2), (.45, .7, 1.25, .8, CLARA),
                                         (SPR - .35, SPR - .12, 1.25, .82, CLARA), (SPR - .12, SPR + .22, 1.5, .95, CLARA2)):
                a, b = sorted((lu - sinal * .12, lu + sinal * larg))
                solido([(a, y0), (b, y0), (b, y1), (a, y1)], fr(-.3), fr(d), cor)
        # fecho dourado com joia
        top = SPR + B
        solido([(UC - .55, top - .15), (UC + .55, top - .15), (UC + .92, top + 1.55), (UC - .92, top + 1.55)], fr(-.2), fr(.85), OURO, 0)
        solido([(UC - .36, top + .08), (UC + .36, top + .08), (UC + .62, top + 1.32), (UC - .62, top + 1.32)], fr(.7), fr(.95), CLARA)
        solido([(UC - 1.12, top + 1.55), (UC + 1.12, top + 1.55), (UC + .9, top + 1.86), (UC - .9, top + 1.86)], fr(-.2), fr(.98), CLARA2)
        c = P(UC, top + .72, fr(1.22))
        gem = [P(UC, top + 1.18, fr(.95)), P(UC + .33, top + .72, fr(.95)), P(UC, top + .26, fr(.95)), P(UC - .33, top + .72, fr(.95))]
        for k in range(4): tri(c, gem[k], gem[(k + 1) % 4], (0xa8f8ff, 0x60d8ff, 0x50c0f0, 0x80ecff)[k], CRIST)
        # lampiões nos pilares
        for lu, sinal in ((UC - A, -1), (UC + A, 1)):
            u = lu + sinal * .55
            solido([(u - .06, 3.55), (u + .06, 3.55), (u + .06, 3.67), (u - .06, 3.67)], fr(.2), fr(1.15), 0x3a3238, 0)
            x, y, z = P(u, 3.05, fr(1.08))
            m.torno(x, y, z, [(0, -.1), (.14, 0)], OURO, 0, 7)
            m.torno(x, y, z, [(.14, 0), (.2, .1), (.19, .34), (.12, .42)], 0xffdf8a, LUZ, 7)
            m.torno(x, y + .42, z, [(.24, 0), (0, .18)], OURO, 0, 7)

    # ---- dentro: lanternas penduradas na abóbada, estalactites e cogumelos
    for w in (-1.0, 1.0):
        x, y, z = P(UC, SPR + B - 1.35, w)
        m.caixa(x, y + .92, z, .04, 1.1, .04, 0x3a3238, 0)
        m.torno(x, y - .16, z, [(0, 0), (.2, .14)], OURO, 0, 8)
        m.torno(x, y - .02, z, [(.2, 0), (.3, .16), (.26, .42), (.14, .5)], 0xffdf8a, LUZ, 8)
        m.torno(x, y + .48, z, [(.3, 0), (0, .24)], OURO, 0, 8)
    for _ in range(46):
        s = R.uniform(.3, .7); w = R.uniform(-1.35, 1.35)
        (u, y), (nu, ny) = curva(s)
        x, yy, z = P(u + nu * .12, y + ny * .12, w)
        h = R.uniform(.25, .85)
        if abs(u - UC) < .7 and abs(abs(w) - 1.0) < .6: continue
        m.torno(x, yy - h, z, [(0, 0), (.06, h * .45), (R.uniform(.14, .23), h + .15)], tom(.82), CASCA, 6)
    for lu, sinal in ((UC - A, 1), (UC + A, -1)):
        for _ in range(11):
            x, y, z = P(lu + sinal * R.uniform(-.1, .35), -.03, R.uniform(-1.5, 1.5))
            h = R.uniform(.14, .34); c = R.choice((0x7fe3ff, 0xc9a6ff, 0x8dffd0))
            m.torno(x, y, z, [(h * .2, 0), (h * .13, h * .8)], 0xfff1e0, 0, 5)
            m.torno(x, y + h * .7, z, [(h * .6, 0), (h * .44, h * .27), (0, h * .45)], c, CRIST, 7)

    # ---- pedras no pé, blocos no alto, hera e flores
    for u, w, r, h in ((-.2, 2.6, .85, 1.3), (.9, 2.75, .45, .6), (-.5, -2.6, .75, 1.1), (10.0, 2.7, .8, 1.5), (9.3, -2.75, .55, .8), (10.6, -2.6, .9, 1.7)):
        x, _, z = P(u, 0, w); IR.bloco(m, x, z, r, -.3, h, R.choice(TIJOLO), e=CASCA)
    for i in range(5, NS - 3, 3):
        (u, y), (nu, ny) = curva(i / NS)
        if ny < .45 or abs(u - UC) < 1.5: continue
        x, yy, z = P(u + nu * (T[i] - .15), y + ny * (T[i] - .15), R.uniform(-1.0, 1.0))
        IR.bloco(m, x, z, R.uniform(.45, .8), yy - .5, yy + R.uniform(.35, 1.0), R.choice(TIJOLO), IR.mulc(R.choice(GRAMA), 1.0), e=CASCA)
    folhas = (0x3f8a44, 0x58a850, 0x78c060, 0x2f7a40)

    def folha(x, y, z, r, c):
        a, b = (x + DU[0] * r, y, z + DU[1] * r), (x - DU[0] * r, y, z - DU[1] * r)
        t, d = (x, y + r * 1.2, z), (x, y - r * 1.5, z)
        tri(a, t, b, c, FOLHA); tri(a, b, d, IR.mulc(c, .85), FOLHA)

    for sg in (-1, 1):
        for s in (.16, .22, .29, .35, .42, .58, .64, .72, .78, .85):
            (u, y), (nu, ny) = curva(s + R.uniform(-.02, .02))
            o = T[int(s * NS)] - R.uniform(.25, .7)
            u, y = u + nu * o, y + ny * o
            comp = R.uniform(1.2, 3.4)
            for q in range(int(comp / .24)):
                x, yy, z = P(u + math.sin(q * .7 + s * 40) * .1, y - q * .24, sg * (PROF + .68))
                folha(x + R.uniform(-.1, .1), yy, z + R.uniform(-.1, .1), R.uniform(.11, .18), R.choice(folhas))
        for _ in range(16):                                               # cachos floridos no alto
            i = R.randint(int(NS * .24), int(NS * .76))
            if abs(curva(i / NS)[0][0] - UC) < 1.4: continue
            (u, y), (nu, ny) = curva(i / NS)
            o = T[i] - R.uniform(0, .35)
            x, yy, z = P(u + nu * o, y + ny * o, sg * (PROF + R.uniform(.05, .35)))
            m.bola(x, yy, z, R.uniform(.2, .38), R.choice((0xff9ec4, 0xffb6d2, 0xc4a6f5, 0xf07eae)), FOLHA, 7, 4, .8)

    # ---- os pés seguram quem anda (o vão fica livre)
    for u in (-.6, 0.0, .45):
        for w in (-1.3, 0.0, 1.3):
            x, _, z = P(u, 0, w); col(x, z, .7, ytopo=8.5)
    for u in (9.95, 10.7, 11.4):
        for w in (-1.3, 0.0, 1.3):
            x, _, z = P(u, 0, w); col(x, z, .72, ytopo=8.5)
