"""Uma ÚNICA rocha sob a plataforma da casa + Ilha do Rio + muralha (substitui os dois cones separados)."""
import math, random
import numpy as np
import ilha_nova as IN
import ilha_rio as IR

C, Y0 = 1.0, -2.2
TERRA = (0x9c8a80, 0xc2b2a8, 0x8c766e, 0xac9a92, 0x7e6c86, 0x9a8aa6, 0x625a82, 0x7a72a0)
BRILHO = .42                                          # parte da cor que não depende da luz (senão o fundo fica preto)


def construir(G):
    m, cristal, R = G['mundo'], G['cristal'], random.Random(3131)
    xs = np.arange(-52.0, 102.0, C); zs = np.arange(-82.0, 98.0, C)
    X, Z = np.meshgrid(xs, zs)
    praca = np.where(IN.campos(X, Z)[0] > 0, 1.0, -1.0)
    dx, dz = X - IR.C0[0], Z - IR.C0[1]
    th = np.arctan2(dz, dx); deg = np.degrees(th) % 360
    rio = IR.raio(th) + np.where((deg >= 150) | (deg <= 30), 2.2, .2) - np.hypot(dx, dz)
    F = np.maximum(praca, np.clip(rio, -1, 1))
    for px, pz in G['RODAPE_MURALHA']:
        F = np.maximum(F, np.clip(1.3 - np.hypot(X - px, Z - pz), -1, 1))
    F[0, :] = F[-1, :] = F[:, 0] = F[:, -1] = -1

    tris, borda, arestas = [], {}, []
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            q = [(xs[a], zs[b], F[b, a]) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                pol, corte = [], []
                for a, b in zip(t, t[1:] + t[:1]):
                    if a[2] > 0: pol.append((float(a[0]), float(a[1])))
                    if (a[2] > 0) != (b[2] > 0):
                        k = a[2] / (a[2] - b[2])
                        p = (round(float(a[0] + (b[0] - a[0]) * k), 3), round(float(a[1] + (b[1] - a[1]) * k), 3))
                        pol.append(p); corte.append(p); borda[p] = 1
                if len(corte) == 2: arestas.append(corte)
                for k in range(1, len(pol) - 1): tris.append((pol[0], pol[k], pol[k + 1]))
    V = list({p for t in tris for p in t})
    A, B = np.array(V), np.array(list(borda))
    dist = np.concatenate([np.sqrt(((A[i:i + 500, None] - B[None]) ** 2).sum(2).min(1)) for i in range(0, len(A), 500)])
    dmax = dist.max(); peso = dist ** 2; centro = (A * peso[:, None]).sum(0) / peso.sum()

    def ruido(x, z, e):
        i, k = math.floor(x / e), math.floor(z / e); fx, fz = x / e - i, z / e - k
        h = lambda a, b: (math.sin(a * 127.1 + b * 311.7) * 43758.5453) % 1.0
        fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
        return (h(i, k) * (1 - fx) + h(i + 1, k) * fx) * (1 - fz) + (h(i, k + 1) * (1 - fx) + h(i + 1, k + 1) * fx) * fz

    P = {}
    for p, d in zip(V, dist):
        x, z = p
        if p in borda:
            P[p] = (x, Y0, z); continue
        f = min(1.0, d / 4.0)
        prof = 4.0 * min(1.0, d / 1.6) + 17.0 * (d / dmax) ** .9
        prof += 17.0 * max(0.0, 1 - math.hypot(x - centro[0], z - centro[1]) / 34.0) ** 1.6 * f   # ponta central
        prof += f * (7.0 * (1 - abs(2 * ruido(x, z, 7.5) - 1)) ** 2 + 2.6 * ruido(x + 40, z, 3.1) - 2.0)
        prof += .55 * ((math.floor(prof / 3.0) * 3.0 + 1.5) - prof) * f                               # degraus de rocha
        prof += f * .9 * (ruido(x, z + 17, 1.6) - .5)
        P[p] = (x + (ruido(x, z, 1.3) - .5) * .7 * f, Y0 - max(.3, prof), z + (ruido(z, x, 1.3) - .5) * .7 * f)

    for t in tris:
        a, b, c = (P[p] for p in t)
        y = (a[1] + b[1] + c[1]) / 3; cx, cz = (a[0] + c[0]) / 2, (a[2] + c[2]) / 2
        faixa = int((-y + 2.4 * ruido(cx, cz, 6.0)) / 2.3)
        cor = TERRA[min(faixa, 1)] if faixa < 2 else TERRA[2 + (faixa - 2) % 4 + (2 if y < -20 else 0)]
        n = np.cross(np.subtract(b, a), np.subtract(c, a)); n = n / max(1e-9, np.linalg.norm(n))
        face = .74 + .42 * abs(float(n @ (.66, .2, .72)))       # cada faceta com o seu tom
        m.tri(a, b, c, IR.mulc(cor, R.uniform(.9, 1.08) * face * max(.78, 1 + y * .005)), BRILHO)

    for p, q in arestas:                                  # lábio de grama e terra onde não há parede por cima
        x, z = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if IN.nivel(x - .9, z) >= 0 and IN.nivel(x + .9, z) >= 0: continue
        if float(IR.dentro(x, z, -.9)) and IN.nivel(x, z) < 0:
            y = IR.TOPO
            for y1, cor in ((-.35, 0x6cc062), (-.8, 0x3f8844), (-1.5, 0x8a7a6e), (Y0, 0x776a66)):
                a, b = (p[0], y, p[1]), (q[0], y, q[1]); c, d = (q[0], y1, q[1]), (p[0], y1, p[1])
                m.tri(a, b, c, IR.mulc(cor, R.uniform(.92, 1.08)), 0); m.tri(a, c, d, IR.mulc(cor, R.uniform(.88, 1.04)), 0); y = y1
        if R.random() < .3:                               # pedras encravadas
            m.bola(x, Y0 - R.uniform(0, .5), z, R.uniform(.35, .85), R.choice((0xa89a92, 0x8a7c7e, 0x9a8a80)), 0, 7, 4, .7)
        if R.random() < .13:                              # cipós com folhas e flores
            n = R.randint(6, 16); fase = R.uniform(0, 6)
            for k in range(n):
                xx, yy = x + .12 * math.sin(k * .7 + fase), Y0 - .3 - k * .32
                m.caixa(xx, yy, z, .04, .34, .04, 0x3f6a34)
                m.bola(xx + R.uniform(-.14, .14), yy, z + R.uniform(-.14, .14), R.uniform(.09, .16), R.choice((0x58a850, 0x3f8a44, 0x78c060)), IR.FOLHA, 5, 3, .5)
            m.bola(x, yy - .25, z, .12, R.choice((0xff9ac0, 0xb090ff)), .4, 6, 4)

    fundos = [P[p] for p, d in zip(V, dist) if d > 3.0]
    R.shuffle(fundos)
    for x, y, z in fundos[:150]:                          # estalactites de rocha
        h = R.uniform(1.2, 4.5); r = h * R.uniform(.2, .32)
        m.torno(x, y, z, [(0, -h), (r * .55, -h * .5), (r, .2), (0, .9)], R.choice(TERRA[2:]), BRILHO, 7, jit=.22)
    for x, y, z in fundos[150:220]:                       # cachos de cristais brilhando, pendurados para baixo
        cor = R.choice((0x70e0ff, 0x9af4ff, 0x8aa0ff, 0xc99aff))
        for k in range(R.randint(3, 6)):
            h = R.uniform(1.4, 3.6) * (1.0 if k else 1.5)
            xx, zz = x + R.uniform(-.9, .9) * (k > 0), z + R.uniform(-.9, .9) * (k > 0)
            m.torno(xx, y - .3, zz, [(0, -h), (h * .17, -h * .6), (h * .12, .3), (0, .6)], cor, .9, 6)
    print('rocha única: triângulos', len(tris), 'profundidade máx', round(-min(v[1] for v in P.values()), 1))
