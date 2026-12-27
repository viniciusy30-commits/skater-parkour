"""Muralha de pedra natural em volta da ilha, com o portal encaixado num grande aro entalhado."""
import math, random
import numpy as np
import ilha_rio as IR
import trilha_ilha as TI
import ilha_nova as IN

A0, A1, NA, NV = 150.0, 390.0, 170, 12
CORES = (0x676e72, 0x6f767a, 0x5f666a, 0x757b7f, 0x636a6e, 0x6b7175)   # o gerador converte no bege das paredes de tijolo
CORNIJA = (0x868a8e, 0x7b7f84)


ALT_FORA = (0.0, .1, .16, .34, .52, .68, .76, .84, .93)   # alturas (0 a 1) da face de fora


def construir(G):
    m, col, cristal = G['mundo'], G['col_ext'], G['cristal']
    R = random.Random(909)
    px, pz, py = IR.PORT['x'], IR.PORT['z'], IR.PORT['y']
    cx, cz = IR.C0
    colunas, hs = [], []
    # linha da face: (x, z, nx, nz); n aponta para fora da ilha
    face, fora = [], []
    for i in range(NA + 1):
        th = math.radians(A0 + (A1 - A0) * i / NA); c, s = math.cos(th), math.sin(th)
        raio = float(IR.raio(th))
        r = raio - 2.6 + .5 * math.sin(i * .37) + R.uniform(-.35, .35)
        if s < -.7:                                   # ao norte avança até atrás do portal
            z_face = pz - .75
            if abs(cx + r * c - px) < 8.0 and cz + r * s < z_face: r = (z_face - cz) / s
        while TI.dist_muralha(cx + r * c, cz + r * s) < 2.3 and r < raio + .6: r += .3
        face.append((cx + r * c, cz + r * s, c, s)); fora.append(max(raio + 1.8 - r, 3.0))

    def ponta(de, alvo):                               # trecho reto (e ondulado) do fim do arco até a plataforma
        x0, z0 = de[0], de[1]; x1, z1 = alvo
        d = math.hypot(x1 - x0, z1 - z0); n = int(d / .7) + 1
        nx, nz = -(z1 - z0) / d, (x1 - x0) / d
        if nx * (x0 - cx) + nz * (z0 - cz) < 0: nx, nz = -nx, -nz
        out = []
        for k in range(1, n + 1):
            t = k / n; o = .45 * math.sin(k * .9) + R.uniform(-.25, .25) * (k < n)
            out.append((x0 + (x1 - x0) * t + nx * o, z0 + (z1 - z0) * t + nz * o, nx, nz))
        return out
    # a face de FORA termina exatamente na parede da praça (antes passava ~2 m para fora)
    a_, b_ = -34.0, -18.0
    for _ in range(30):
        k_ = (a_ + b_) / 2
        a_, b_ = (a_, k_) if IN.nivel(k_, -18.5) >= 0 else (k_, b_)
    d_ = math.hypot(b_ - face[0][0], -18.5 - face[0][1])
    nx_, nz_ = -(-18.5 - face[0][1]) / d_, (b_ - face[0][0]) / d_
    if nx_ > 0: nx_, nz_ = -nx_, -nz_
    O = ponta(face[0], (b_ - nx_ * 2.85, -18.5 - nz_ * 2.85))[::-1]
    L = ponta(face[-1], (28.6, -26.3))                                  # encosta na mureta, por fora do caminho
    for p, q in zip([face[0]] + O[::-1], O[::-1]): _chao(G, p, q, cx, cz)
    for p, q in zip([face[-1]] + L, L): _chao(G, p, q, cx, cz)
    fora = [3.0] * len(O) + fora + [2.2] * len(L)
    face = O + face + L
    N = len(face) - 1
    for i, ((fx, fz, c, s), larg) in enumerate(zip(face, fora)):
        t = i / N
        u = float(IR.suave(1 - i / 12.0))             # 1 = encostado na praça: liso e na mesma altura (9 m)
        pilar = (1.0 if (i // 5) % 2 else 0.0) * (1 - u)           # contrafortes: avanços e recuos
        h = 9.0 + 9.0 * IR.suave(min(t, 1 - t) / .3) + 2.2 * pilar + 1.3 * math.sin(i * .23) + R.uniform(-.7, .9)
        if fz > -24.0 and fx < 0: h = min(h, 9.0)      # não passa do terraço da praça
        h += (9.0 - h) * u
        nicho = abs(fx - px) < 6.5 and s < -.7
        niveis = []
        for k in range(NV + 1):
            v = k / NV
            rr = 1.9 * v ** 1.5 + .55 * (k % 3 == 0) - .7 * pilar * (1 - v) + R.uniform(-.38, .38) * (1 - u)
            rr *= 1 - u
            if nicho: rr = R.uniform(-.1, .1)          # nicho liso do portal
            y = -.4 + (h + .4) * v + (R.uniform(-.35, .35) * (1 - u) if 0 < k < NV else 0)
            niveis.append((fx + rr * c, y, fz + rr * s))
        ht = h - R.uniform(.3, 1.2) * (1 - u) - .01
        topo = (fx + larg * c, ht, fz + larg * s)
        # lado de fora: contrafortes, cornija clara, degraus e base alargada (nada de parede lisa)
        contra = (1.0 if i % 9 in (0, 1) else 0.0) * (1 - u)
        fora_n = []
        for j, v in enumerate(ALT_FORA):
            base_ = -3.0 + .8 * u
            y = base_ + (ht - base_) * v + (R.uniform(-.22, .22) * (1 - u) if j not in (0, 1, 2, len(ALT_FORA) - 1) else 0)
            sai = (0.0, .55, .55, .05, .2, .38, .12, .3, .75)[::-1][j]
            if j < len(ALT_FORA) - 3: sai += 1.0 * contra * (1.1 - v) + R.uniform(-.22, .28) * (1 - u)
            sai *= 1 - .85 * u
            fora_n.append((fx + (larg + sai) * c, y, fz + (larg + sai) * s))
        G.setdefault('RODAPE_MURALHA', []).extend([(fx, fz), (fx + larg * c * .5, fz + larg * s * .5), (fx + larg * c, fz + larg * s)])
        colunas.append(niveis + [topo] + fora_n[::-1]); hs.append((fx, fz, c, s, h))
    for i in range(N):
        a, b = colunas[i], colunas[i + 1]
        for k in range(len(a) - 1):
            cor = IR.mulc(CORES[(k // 2 + (i // 7) % 2) % len(CORES)], R.uniform(.92, 1.07))
            mat = IR.CASCA
            if k in (NV + 2, NV + 3): cor, mat = CORNIJA[i % 2], IR.PEDRA                 # cornija do lado de fora
            if k == NV: cor = IR.mulc(R.choice((0x6fae45, 0x86c04a, 0x5da046)), R.uniform(.9, 1.08))   # capa de grama
            elif k != NV + 2 and k != NV + 3 and R.random() < .035: cor, mat = IR.mulc(R.choice((0x86a86a, 0x93a874)), R.uniform(.92, 1.08)), IR.CASCA   # tijolo com limo
            if k == NV: mat = 0
            m.tri(a[k], b[k], b[k + 1], cor, mat); m.tri(a[k], b[k + 1], a[k + 1], IR.mulc(cor, .93), mat)
    for e in (colunas[0], colunas[-1]):                # tampas das pontas
        for k in range(len(e) - 1): m.tri(e[-1], e[k], e[k + 1], CORES[2], IR.CASCA)
    for i, (fx, fz, c, s, h) in enumerate(hs):
        col(fx + c, fz + s, .85, ytopo=min(h, 8.5) if fz > -24.0 else h)
        x, z = fx - .35 * c, fz - .35 * s
        if abs(x - px) < 8 and s < -.7 or TI.dist_muralha(x, z) < 2.6: continue
        if i % 4 == 0: IR.bloco(m, x, z, R.uniform(.5, 1.15), -.3, R.uniform(.5, 2.0), R.choice(CORES), e=IR.CASCA)
        if i % 9 == 3:                                  # hera pendurada
            y = h
            for j in range(R.randint(7, 13)):
                m.bola(x + c * .9 + R.uniform(-.2, .2), y - j * .55, z + s * .9 + R.uniform(-.2, .2), .28, R.choice((0x4f9a44, 0x6fb852)), 0, 5, 3)
        larg = fora[i]
        topo = colunas[i][NV + 1]
        if i < 8: continue                              # junto da praça: parede limpa e reta no topo
        if i % 3 == 1:                                  # pedras da crista, na beira de fora
            IR.bloco(m, topo[0] - .35 * c, topo[2] - .35 * s, R.uniform(.4, .62), topo[1] - .5, topo[1] + R.uniform(.35, .9), R.choice(CORNIJA), e=IR.PEDRA)
        pf = colunas[i][NV + 4]                          # dentes de pedra sob a cornija
        IR.bloco(m, pf[0] + .08 * c, pf[2] + .08 * s, .26, pf[1] - .55, pf[1] + .05, CORNIJA[0], e=IR.PEDRA)
        if i % 7 == 4:                                  # hera do lado de fora
            y = topo[1] - 1.0
            for j in range(R.randint(6, 15)):
                m.bola(topo[0] + c * .72 + R.uniform(-.2, .2), y - j * .48, topo[2] + s * .72 + R.uniform(-.2, .2), R.uniform(.2, .32),
                       R.choice((0x4f9a44, 0x6fb852, 0x3f8a44)), IR.FOLHA, 5, 3)

    def pedra(q, z0, z1, cor, e=IR.CASCA):              # peça entalhada: quadrilátero em (x, y) com espessura
        f = [(x, y, z1) for x, y in q]; t = [(x, y, z0) for x, y in q]
        for tri in ((0, 1, 2), (0, 2, 3)): m.tri(*[f[k] for k in tri], cor, e)
        for k in range(4):
            j = (k + 1) % 4
            m.tri(t[k], t[j], f[j], IR.mulc(cor, .72), e); m.tri(t[k], f[j], f[k], IR.mulc(cor, .72), e)

    def aro(r0, r1, n, z0, z1, cores, ini=-38.0, fim=218.0, folga=.8, e=IR.CASCA):
        for i in range(n):
            a = math.radians(ini + (fim - ini) * i / n); b = math.radians(ini + (fim - ini) * i / n + folga * (fim - ini) / n * 1.15)
            P = lambda rr, g: (px + rr * math.cos(g), py + rr * math.sin(g))
            pedra([P(r0, a), P(r1, a), P(r1, b), P(r0, b)], z0, z1, cores[i % len(cores)], e)

    aro(3.75, 4.25, 36, pz - .7, pz + .75, (0xd9b867, 0xc9a552), e=0)         # filete dourado
    aro(4.3, 5.7, 17, pz - .8, pz + .55, (0x646b6f, 0x737a7e))                # grandes aduelas
    aro(5.8, 6.25, 30, pz - .8, pz + .9, (0x868a8e, 0x7b7f84), e=IR.PEDRA)    # moldura de fora
    for g in (-20, 25, 90, 155, 200):                                          # joias
        a = math.radians(g)
        cristal(px + 5.0 * math.cos(a), py + 5.0 * math.sin(a), pz + .65, 1.3 if g == 90 else .8, 0x70f0ff)
    for s in (-1, 1):
        for i, (w, y0, y1) in enumerate(((1.5, -.6, 1.2), (1.0, 1.2, 8.0), (1.35, 8.0, 8.9))):   # colunas que sustentam o aro
            x = px + s * 5.3
            pedra([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y1), (x - w / 2, y1)], pz - .8, pz + .5 + .1 * (i != 1), (0x646b6f, 0x6f767a, 0x868a8e)[i])
    pedra([(px - .8, py + 5.6), (px + .8, py + 5.6), (px + 1.2, py + 7.6), (px - 1.2, py + 7.6)], pz - .8, pz + 1.1, 0xd9b867, 0)   # fecho
    cristal(px, py + 8.4, pz + .2, 1.6, 0xa8f8ff)


def _chao(G, p, q, cx, cz):
    """grama (e chão andável) entre a borda da ilha e a muralha, onde sobrava vão"""
    def dentro(a):
        dx, dz = a[0] - cx, a[1] - cz; d = math.hypot(dx, dz)
        k = min(1.0, (float(IR.raio(math.atan2(dz, dx))) - 1.5) / d)
        return cx + dx * k, cz + dz * k
    a, b = dentro(p), dentro(q)
    v = lambda t: (t[0], -.05, t[1])
    cor = lambda t: IR.mixc(0xeed39c, 0xe3c488, .5 + .5 * math.sin(t[0] * 1.3 + t[1] * .9))
    G['mundo'].tri(v(p), v(q), v(b), cor(p), IR.AREIA); G['mundo'].tri(v(p), v(b), v(a), cor(a), IR.AREIA)
    n = int(math.hypot(p[0] - a[0], p[1] - a[1]) / .8) + 1
    for k in range(n + 1):
        x, z = a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n
        if not bool(IR.dentro(x, z, .35)):
            G['reino'].PLATAFORMAS.append((x - .6, x + .6, z - .6, z + .6, -.03))
