"""Calçadas da parte baixa: uma só malha de pedra, com meio-fio que se abre sozinho nos encontros e
canteiros acompanhando as bordas. Executado por ilha_flutuante.py (depois de porto.py)."""
MEIA = 1.15                                    # meia largura das calçadas
PAVE = (0xe6dcc6, 0xdcd1b9, 0xeee6d4)
GUIA = 0xcbb595
ROTAS = [                                      # (u, z); espelhadas nos dois lados
    [(5.0, -31.0), (7.6, -30.6), (10.0, -29.0), (12.0, -27.3)],                       # lagoa -> pé da escada
    [(12.0, -27.3), (13.6, -29.6), (13.0, -33.0), (11.0, -36.6)],                     # pé da escada -> praça
    [(14.8, -39.6), (19.0, -39.0), (24.0, -36.4), (29.0, -32.2)],                     # praça -> gazebo / farol
    [(31.6, -28.4), (33.2, -22.0), (32.8, -12.0), (31.0, -4.0)]]                      # ponta -> jardim de trás
PRACINHAS = [(12.0, -27.3, 1.7), (31.0, -4.0, 1.7), (31.5, -31.0, 4.3)]
def _curva(pts, passo=.55):
    P = [np.array(p, float) for p in [pts[0]] + pts + [pts[-1]]]; fino = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(40):
            t = k / 40
            fino.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fino.append(P[-2]); out = [fino[0]]
    for p in fino[1:]:
        if np.hypot(*(p - out[-1])) >= passo: out.append(p)
    out[-1] = fino[-1]; return out
LINHAS = [_curva([(CCX + s * u, z) for u, z in r]) for s in (-1, 1) for r in ROTAS]
_SEG = np.array([(a[0], a[1], b[0], b[1]) for L in LINHAS for a, b in zip(L, L[1:])])
def _dist(x, z):
    ax, az, bx_, bz_ = _SEG.T; dx, dz = bx_ - ax, bz_ - az
    t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9), 0, 1)
    return np.hypot(x - ax - t * dx, z - az - t * dz)
def pav(x, z, f=0., fora=-1):
    """há calçamento a menos de f daqui? (fora = trecho a ignorar)"""
    u = abs(x - CCX)
    if u <= PW_ + f and PB_ <= z <= PZ + f: return True
    r = hypot(u, z - LGZ)
    if LGR + .25 - f <= r <= 5.6 + f: return True
    if u <= 3.2 + f and PZ - .1 <= z <= -34.6 + f: return True
    if any(hypot(u - a, z - b) <= c + f for a, b, c in PRACINHAS): return True
    d = _dist(x, z)
    if fora >= 0: d = np.where(_DONO == fora, 99, d)
    return bool(d.min() <= MEIA + f)
_DONO = np.concatenate([np.full(len(L) - 1, i) for i, L in enumerate(LINHAS)])
def _y(x, z, dy=.07): return base(x, z) + dy
def _guia(p, q):
    dx, dz = q[0] - p[0], q[1] - p[1]; x, z = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    box(x, _y(x, z, -.05), z, hypot(dx, dz) + .04, .2, .2, GUIA, 28, atan2(dz, dx))
def _canteiro(x, z, i):
    if terr(x, z) is not None or frac_costa(x, z) > .9 or pav(x, z, .25): return
    if any(hypot(x - ox, z - oz) < r for ox, oz, r in OBST): return
    y = base(x, z)
    blob(x, y + .14, z, U(.24, .31), (0x3f8a48, 0x57a552), 10, .7, .1)
    miudo(True)
    for k in range(5): blob(x + U(-.22, .22), y + U(.32, .44), z + U(-.22, .22), .08, ((0xf48fb1,), (0xffffff,), (0xc39bf0,), (0xffd45e,))[(i // 5) % 4], 36)
    miudo(False)
def desenhar_caminhos():
    for n, L in enumerate(LINHAS):
        normais = []
        for i, p in enumerate(L):
            d = L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]; d = d / np.linalg.norm(d)
            normais.append(np.array((-d[1], d[0])))
        for i in range(len(L) - 1):
            a, b, na, nb = L[i], L[i + 1], normais[i], normais[i + 1]
            for j, (o0, o1) in enumerate(((-MEIA, -.78), (-.76, -.01), (.01, .76), (.78, MEIA))):
                q = [a + na * o0, b + nb * o0, b + nb * o1, a + na * o1]
                cor = GUIA if j in (0, 3) else PAVE[(i // 2 + j + n) % 3]
                quad(*[(w[0], _y(*w, .055 + .002 * (n % 4)), w[1]) for w in q], cor, 28)
            for s in (-1, 1):
                p0, p1 = a + na * s * (MEIA + .08), b + nb * s * (MEIA + .08); m = (p0 + p1) / 2
                if not pav(m[0], m[1], .02, n):
                    _guia(p0, p1)
                    if i % 2 == 0: c = m + na * s * .5; _canteiro(c[0], c[1], i)
    for s in (-1, 1):                                            # pracinhas redondas nos encontros
        for u, z, r in PRACINHAS[:2]:
            x = CCX + s * u
            for k in range(28):
                g, h = k * pi / 14, (k + 1) * pi / 14
                P = lambda a, rr: (x + rr * cos(a), _y(x + rr * cos(a), z + rr * sin(a), .066), z + rr * sin(a))
                for j, (r0, r1) in enumerate(((.05, r * .45), (r * .47, r - .28), (r - .26, r))):
                    quad(P(g, r0), P(g, r1), P(h, r1), P(h, r0), GUIA if j == 2 else PAVE[(k + j) % 3], 28)
                m = P((g + h) / 2, r + .08)
                if not _dist(m[0], m[2]).min() <= MEIA + .05: _guia((P(g, r + .08)[0], P(g, r + .08)[2]), (P(h, r + .08)[0], P(h, r + .08)[2]))
    # ligação lagoa -> praça
    for i in range(7):
        for k in range(2):
            x0, z0 = CCX - 3.2 + i * .915, PZ - .05 + k * .75
            quad((x0, YP + .05, z0), (x0 + .89, YP + .05, z0), (x0 + .89, YP + .05, z0 + .73), (x0, YP + .05, z0 + .73), PAVE[(i + k) % 3], 28)
    # meio-fio e canteiros em volta da praça e da lagoa, abrindo onde chega calçada
    def borda(pts, fora_de):
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); o = fora_de(*m)
            fx, fz = m[0] + o[0] * .22, m[1] + o[1] * .22
            if pav(fx, fz, 0) : continue
            _guia(p, q); _canteiro(m[0] + o[0] * .55, m[1] + o[1] * .55, i)
    borda([(CCX - PW_ + k * PW_ / 24, PZ + .06) for k in range(49)], lambda x, z: (0, 1))
    for s in (-1, 1):
        borda([(CCX + s * (PW_ + .06), PZ - k * .6) for k in range(13)], lambda x, z, s=s: (s, 0))
    borda([(CCX + 5.68 * cos(k * pi / 36), LGZ + 5.68 * sin(k * pi / 36)) for k in range(73)],
          lambda x, z: ((x - CCX) / 5.68, (z - LGZ) / 5.68))
