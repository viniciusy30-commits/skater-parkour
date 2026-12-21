# -*- coding: utf-8 -*-
"""Trilha de pedras espaçadas no quintal, com a grama entre elas.

Uma rota única, sem praça: do último degrau da escada até a laje de entrada,
com largura constante de 3 m e pedras facetadas em fiadas alternadas.
"""
import math, random
import numpy as np
PI = math.pi
PRAÇA_R = 3.0            # raio do piso da praça
MEIO_FIO_L = 0.27        # largura do meio-fio
Y_JUNTA, Y_LAJE = 0.020, 0.036
HUB = (-3.3, 7.0)
PAT_FIM = 0.95           # u (para fora da parede, a partir da face de dentro) onde o patamar da biblioteca termina
PAT_MEIA = 2.15          # meia largura do patamar da porta (vão 1,7 + folga)


# ---------------------------------------------------------------- geometria das rotas
def _fim_escada(I):
    reta, _ = I.escadas()
    cx, cz, dx, dz, l, w, _h = reta[-1]
    return (cx + dx * l / 2, cz + dz * l / 2), w


def rotas(I, B=None):
    """polilinhas (x, z) das rotas; a da biblioteca só existe quando B (biblioteca.py) já está preparada"""
    S, w_esc = _fim_escada(I)
    hx, hz = HUB
    tronco = I._catmull([(S[0], S[1] + 1.2), S, (S[0], S[1] - 2.7), (S[0] + .25, hz + 5.0), (hx, hz), (hx, hz - 1.5)], 14)
    casa = I._catmull([(hx, hz + 1.5), (hx, hz), (hx + .05, 3.6), (hx + .55, 1.4), (-3.6, -.5), (-4.6, -1.65),
                       (-5.7, -2.0), (-6.4, -2.0), (-7.4, -2.0)], 14)
    if B is None: return dict(tronco=tronco, casa=casa, S=S, w_esc=w_esc)
    baixo, alto = B.portas()
    E = B.fora(alto, PAT_FIM)                       # o patamar de pedra vai até a parede (a ponta fica escondida dentro dela)
    d = (-alto['ux'], -alto['uz'])
    biblio = I._catmull([(hx - 2.2, hz - .2), (hx, hz), (.9, 7.7), (4.9, 8.6), (9.3, 7.9), (13.4, 6.1), (17.0, 5.0),
                         (E[0] - 5.4 * d[0], E[2] - 5.4 * d[1]), (E[0] - 2.6 * d[0], E[2] - 2.6 * d[1]), (E[0], E[2]), (E[0] + d[0], E[2] + d[1])], 14)
    return dict(tronco=tronco, casa=casa, biblio=biblio, E=(E[0], E[2]), d=d, S=S, w_esc=w_esc)


def caminho_terraco(I):
    """Linha única e contínua da escada até a laje de entrada da casa."""
    R = rotas(I)
    return list(R['tronco']) + list(R['casa'][1:])


def caminho_biblioteca(I, B):
    return list(rotas(I, B)['biblio'])


# ---------------------------------------------------------------- uma via
class Via:
    def __init__(s, I, linha, hw):
        s.I = I
        s.linha_ref = linha
        P = I.reamostrar(linha, .12, False)
        T = np.gradient(P, axis=0)
        k = 6                                          # suaviza a tangente para as lajes não torcerem nas curvas
        Ts = np.array([T[max(0, i - k):i + k + 1].mean(0) for i in range(len(P))])
        Ts /= np.maximum(np.hypot(Ts[:, 0], Ts[:, 1]), 1e-9)[:, None]
        s.P, s.T = P, Ts
        s.N = np.stack([Ts[:, 1], -Ts[:, 0]], 1)
        s.comp = np.concatenate([[0], np.cumsum(np.hypot(*(P[1:] - P[:-1]).T))])
        s.L = float(s.comp[-1])
        s.hw = hw if callable(hw) else (lambda u, h=hw: h)

    def pt(s, u, v):
        u = min(max(u, 0.0), s.L)
        x = np.interp(u, s.comp, s.P[:, 0]); z = np.interp(u, s.comp, s.P[:, 1])
        nx = np.interp(u, s.comp, s.N[:, 0]); nz = np.interp(u, s.comp, s.N[:, 1])
        l = math.hypot(nx, nz) or 1.0
        return (float(x + nx / l * v), float(z + nz / l * v))

    def tang(s, u):
        u = min(max(u, 0.0), s.L)
        return (float(np.interp(u, s.comp, s.T[:, 0])), float(np.interp(u, s.comp, s.T[:, 1])))

    def cruza(s, f, v, inicio):
        """u em que a rota (deslocada de v) entra (inicio) ou sai (fim) da região f(x,z) >= 0, por bisseção"""
        lo, hi = 0.0, s.L
        if inicio:
            if f(*s.pt(hi, v)) < 0: return hi
            if f(*s.pt(lo, v)) >= 0: return lo
            for _ in range(40):
                mid = (lo + hi) / 2
                if f(*s.pt(mid, v)) >= 0: hi = mid
                else: lo = mid
            return hi
        if f(*s.pt(lo, v)) < 0: return lo
        if f(*s.pt(hi, v)) >= 0: return hi
        for _ in range(40):
            mid = (lo + hi) / 2
            if f(*s.pt(mid, v)) >= 0: lo = mid
            else: hi = mid
        return lo


# ---------------------------------------------------------------- peças
def _mulc(I, c, f): return I.mulc(c, f)


def _laje(m, I, q, y, h, cor, e, cham=.028):
    """laje de pedra: base em y, topo em y+h encolhido (chanfro) e com um leve abaulado"""
    cx = sum(p[0] for p in q) / 4; cz = sum(p[1] for p in q) / 4
    top = []
    for x, z in q:
        d = math.hypot(x - cx, z - cz) or 1.0
        k = max(0.0, 1 - cham / d)
        top.append((cx + (x - cx) * k, cz + (z - cz) * k))
    A = [(x, y, z) for x, z in q]; Bt = [(x, y + h, z) for x, z in top]
    for i in range(4):
        j = (i + 1) % 4
        m.quad(A[i], A[j], Bt[j], Bt[i], _mulc(I, cor, .74 + .05 * i), e)
    # topo em dois triângulos de brilhos levemente diferentes: dá aspecto de pedra lascada
    m.tri(Bt[0], Bt[1], Bt[2], _mulc(I, cor, 1.07), e)
    m.tri(Bt[0], Bt[2], Bt[3], _mulc(I, cor, 1.02), e)


def _poly_chato(m, pts, y, cor, e=0.0):
    for i in range(1, len(pts) - 1):
        m.tri((pts[0][0], y, pts[0][1]), (pts[i][0], y, pts[i][1]), (pts[i + 1][0], y, pts[i + 1][1]), cor, e)


def _cor_laje(I, rng, base_claro=0.0):
    pal = I.PEDRAS + (I.PEDRA_CLARA, I.PEDRAS[2], I.PEDRAS[0])
    return I.mulc(rng.choice(pal), rng.uniform(.93, 1.08) + base_claro)


# ---------------------------------------------------------------- pavimento de uma via
def _pavimento(m, I, via, y, rng, ini=None, fim=None, tag=0):
    """lajes irregulares em fiadas (juntas levemente inclinadas, fiadas desencontradas)"""
    PEDRA = I.PEDRA
    hw = via.hw
    junta = .034
    # fiada: [ (u0, inclinação) ... ]
    vs = (-1.0, 1.0)
    u_ini = [via.cruza(ini, f * hw(0.0), True) for f in vs] if ini else [0.0, 0.0]
    u_fim = [via.cruza(fim, f * hw(via.L), False) for f in vs] if fim else [via.L, via.L]
    a = max(u_ini); b = min(u_fim)
    if b - a < .5: return
    # fronteiras entre fiadas
    fr = [a]
    while fr[-1] < b - .01:
        passo = rng.uniform(.55, .95) if rng.random() > .18 else rng.uniform(.95, 1.25)
        fr.append(min(b, fr[-1] + passo))
    if len(fr) > 2 and fr[-1] - fr[-2] < .42: fr.pop(-2)
    incl = [rng.uniform(-.1, .1) for _ in fr]
    k = len(fr) - 1

    def borda(i, f):
        """u da fronteira i na posição lateral relativa f (-1..1)"""
        if i == 0 and ini: return via.cruza(ini, f * hw(fr[0]), True)
        if i == k and fim: return via.cruza(fim, f * hw(fr[-1]), False)
        return fr[i] + incl[i] * f

    for r in range(k):
        um = (fr[r] + fr[r + 1]) / 2
        larg = 2 * hw(um)
        n = max(2, int(round(larg / rng.uniform(.62, .8))))
        pesos = [rng.uniform(.7, 1.3) for _ in range(n)]
        if rng.random() < .16 and n > 3: pesos[1] += pesos[2]; pesos.pop(2); n -= 1      # laje grande
        soma = sum(pesos); acc = 0.0; fs = [-1.0]
        for p in pesos: acc += p; fs.append(-1 + 2 * acc / soma)
        for c in range(n):
            f0, f1 = fs[c], fs[c + 1]
            cantos = []
            for (f, i) in ((f0, r), (f0, r + 1), (f1, r + 1), (f1, r)):
                u = borda(i, f)
                if 0 < i < k: u += (-junta / 2 if i == r + 1 else junta / 2)
                hu = hw(u)
                dv = junta / 2 if abs(f) < .999 else 0.0
                v = f * hu - (dv if f > 0 and abs(f) < .999 else -dv if f < 0 and abs(f) < .999 else 0.0)
                # a junta lateral com a laje vizinha
                if c > 0 and f == f0: v += junta / 2
                if c < n - 1 and f == f1: v -= junta / 2
                cantos.append(via.pt(u, v))
            cantos = [cantos[0], cantos[1], cantos[2], cantos[3]]
            h = Y_LAJE + rng.uniform(-.006, .016)
            cor = _cor_laje(I, rng)
            if rng.random() < .07: cor = I.mixc(cor, 0xa6a08a, .35)              # laje envelhecida, mais quente
            _laje(m, I, cantos, y + .004, h, cor, PEDRA)
            if rng.random() < .1:                                                     # musgo no canto
                cx = sum(p[0] for p in cantos) / 4; cz = sum(p[1] for p in cantos) / 4
                q = cantos[rng.randrange(4)]
                mx, mz = (q[0] * 2 + cx) / 3, (q[1] * 2 + cz) / 3
                rr = rng.uniform(.07, .15)
                _poly_chato(m, [(mx + rr * math.cos(t * PI / 3 + rng.random()), mz + rr * rng.uniform(.6, 1) * math.sin(t * PI / 3)) for t in range(6)],
                            y + .004 + h + .004, rng.choice(I.MUSGO), .02)


def _junta(m, I, via, y, margem=.05, ini=None, fim=None):
    """camada escura de rejunte sob as lajes (cobre toda a largura)"""
    L = via.L
    u0 = max(via.cruza(ini, -via.hw(0), True), via.cruza(ini, via.hw(0), True)) - .15 if ini else 0.0
    u1 = min(via.cruza(fim, -via.hw(L), False), via.cruza(fim, via.hw(L), False)) + .15 if fim else L
    n = max(2, int((u1 - u0) / .3))
    cor = 0x4f565a
    for i in range(n):
        a = u0 + (u1 - u0) * i / n; b = u0 + (u1 - u0) * (i + 1) / n
        q = [via.pt(a, -via.hw(a) - margem), via.pt(b, -via.hw(b) - margem), via.pt(b, via.hw(b) + margem), via.pt(a, via.hw(a) + margem)]
        m.quad(*[(x, y + Y_JUNTA, z) for x, z in q], cor, I.PEDRA)


# ---------------------------------------------------------------- meio-fio contínuo (cantos emendados)
def _cruzo(via, f, lado, fora, inicio):
    """u em que a borda da via (hw(u) + fora, do lado dado) atravessa f(x,z) = 0"""
    g = lambda u: f(*via.pt(u, lado * (via.hw(u) + fora)))
    N = 600
    us = [via.L * i / N for i in range(N + 1)]
    if not inicio: us = us[::-1]
    a = us[0]                                   # procura a partir da outra ponta, até sair da região válida
    seq = us[::-1]
    prev = seq[0]
    for u in seq[1:]:
        if g(u) < 0:
            lo, hi = u, prev                    # g(lo) < 0 <= g(hi)
            for _ in range(30):
                mid = (lo + hi) / 2
                if g(mid) >= 0: hi = mid
                else: lo = mid
            return hi
        prev = u
    return a


def _bloco(m, I, q, y, rng):
    _laje(m, I, q, y, .11 + rng.uniform(-.006, .008), I.mulc(rng.choice(I.PEDRAS), rng.uniform(.7, .8)), I.PEDRA, cham=.022)


def _meio_fio(m, I, via, y, rng, lado, ui, uo):
    """ui/uo = (início, fim) da borda de dentro e da de fora; as pontas saem em meia-esquadria"""
    n = max(1, int(round((ui[1] - ui[0]) / .72)))
    for k in range(n):
        g0 = .008 if k else 0.0; g1 = .008 if k < n - 1 else 0.0
        def ponto(u, fora, g):
            x = u[0] + (u[1] - u[0]) * (k + g) / n
            return via.pt(x, lado * (via.hw(x) + fora))
        meio_i = [ponto(ui, 0.0, (g0 + .5) / 1)]
        q = [ponto(ui, 0.0, g0 * 1), ponto(ui, 0.0, 1 - g1), ponto(uo, MEIO_FIO_L, 1 - g1), ponto(uo, MEIO_FIO_L, g0)]
        _bloco(m, I, q, y, rng)


# ---------------------------------------------------------------- praça redonda
def _praca(m, I, cx, cz, y, rng):
    """rosácea de pedra: medalhão com estrela, anel de luz, duas fiadas de pedras radiais e meio-fio em arco.
    (o meio-fio em arco é feito junto com o das vias, em construir)"""
    PEDRA = I.PEDRA
    R = PRAÇA_R
    m.torno(cx, y + Y_JUNTA, cz, [(R + .02, 0), (R + .02, .001), (0, .001)], 0x4f565a, PEDRA, 40)     # rejunte
    # medalhão
    for i in range(16):
        a0, a1 = i * 2 * PI / 16, (i + 1) * 2 * PI / 16
        q = [(cx + .12 * math.cos(a0), cz + .12 * math.sin(a0)), (cx + .98 * math.cos(a0), cz + .98 * math.sin(a0)),
             (cx + .98 * math.cos(a1), cz + .98 * math.sin(a1)), (cx + .12 * math.cos(a1), cz + .12 * math.sin(a1))]
        cor = I.mulc(I.PEDRA_CLARA, 1.02 + .05 * (i % 2))
        m.tri((q[0][0], y + .042, q[0][1]), (q[1][0], y + .042, q[1][1]), (q[2][0], y + .042, q[2][1]), cor, PEDRA)
        m.tri((q[0][0], y + .042, q[0][1]), (q[2][0], y + .042, q[2][1]), (q[3][0], y + .042, q[3][1]), I.mulc(cor, .97), PEDRA)
    m.tri((cx + .12, y + .042, cz), (cx - .06, y + .042, cz + .104), (cx - .06, y + .042, cz - .104), I.PEDRA_CLARA, PEDRA)
    estrela = []
    for i in range(16):
        rr = .9 if i % 2 == 0 else .42
        a = i * PI / 8 + PI / 16
        estrela.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    for i in range(16):
        a, b = estrela[i], estrela[(i + 1) % 16]
        m.tri((cx, y + .05, cz), (a[0], y + .05, a[1]), (b[0], y + .05, b[1]), 0x6f777b if i % 2 else 0x5d6569, PEDRA)
    # anel de luz (fio fino, brilho suave)
    for i in range(40):
        a0, a1 = i * 2 * PI / 40, (i + 1) * 2 * PI / 40
        r0, r1 = 1.03, 1.12
        m.quad((cx + r0 * math.cos(a0), y + .046, cz + r0 * math.sin(a0)), (cx + r1 * math.cos(a0), y + .046, cz + r1 * math.sin(a0)),
               (cx + r1 * math.cos(a1), y + .046, cz + r1 * math.sin(a1)), (cx + r0 * math.cos(a1), y + .046, cz + r0 * math.sin(a1)), 0x8fe8ff, .55)
    # duas fiadas de pedras radiais, desencontradas
    for (r0, r1, n, fase) in ((1.2, 2.05, 15, 0.0), (2.08, R, 24, .5)):
        for i in range(n):
            a0 = (i + fase) * 2 * PI / n; a1 = (i + 1 + fase) * 2 * PI / n
            j0, j1 = .032 / r0, .032 / r1
            q = [(cx + r0 * math.cos(a0 + j0), cz + r0 * math.sin(a0 + j0)), (cx + r1 * math.cos(a0 + j1), cz + r1 * math.sin(a0 + j1)),
                 (cx + r1 * math.cos(a1 - j1), cz + r1 * math.sin(a1 - j1)), (cx + r0 * math.cos(a1 - j0), cz + r0 * math.sin(a1 - j0))]
            cor = _cor_laje(I, rng, .03 if r0 < 2 else 0.0)
            _laje(m, I, q, y + .004, Y_LAJE + .006 + rng.uniform(-.005, .012), cor, PEDRA)

# ---------------------------------------------------------------- enfeites
def _flor(m, x, y, z, r, cor, e=0.071):
    for j in range(6):
        a = j * PI / 3
        q = lambda b, rr: (x + math.cos(b) * rr, y + .012, z + math.sin(b) * rr)
        m.tri((x, y + .02, z), q(a + .5, r), q(a - .5, r), cor, e)
    m.bola(x, y + .035, z, r * .32, 0xffd23d, .3, 5, 3)


def _canteiro(m, I, x, z, y, rng, cor_base=None):
    """toquinho de flores: hastes finas e cabeças de seis pétalas, em cores pastel"""
    cores = (0xff8fb4, 0xfff6f0, 0xc9a2ff, 0xffd0e0, 0xffd23d, 0x8fd8ff)
    cor = cor_base or rng.choice(cores)
    for _ in range(rng.randint(4, 7)):
        fx, fz = x + rng.uniform(-.3, .3), z + rng.uniform(-.3, .3)
        h = rng.uniform(.14, .3)
        m.caixa(fx, y + h / 2, fz, .014, h, .014, 0x4f9e48, .071)
        _flor(m, fx, y + h, fz, rng.uniform(.07, .115), cor if rng.random() < .75 else rng.choice(cores))


def _hortensia(m, I, x, z, y, rng):
    cores = (0xc9a2ff, 0x8fd8ff, 0xffa8d0, 0xe3c6ff)
    for k in range(rng.randint(3, 4)):
        a = rng.uniform(0, 6.28); d = rng.uniform(0, .38)
        fx, fz = x + math.cos(a) * d, z + math.sin(a) * d
        m.bola(fx, y + .2 + rng.uniform(0, .12), fz, rng.uniform(.17, .25), rng.choice(cores), .071, 7, 4, .8)
    for k in range(5):
        a = k * 1.26 + rng.random()
        m.bola(x + math.cos(a) * .28, y + .08, z + math.sin(a) * .28, .13, 0x4f9e48, .071, 5, 3, .6)


def _lanterna(m, I, x, z, y, col):
    I._lanterna(m, x, y, z)
    col(x, z, .42, ytopo=y + 2.2)


# calçamento contínuo: lajes claras encaixadas (células de Voronoi), meio-fio de seixos, flores e lanternas
CLARAS = [0xe8dcc2, 0xdccfb4, 0xf0e6d0, 0xd3c6b0, 0xd9cdd2, 0xe4d3bd]

def _meio_plano(poly, ax, ay, c):
    """fica com a parte do polígono em que ax*x + ay*y <= c"""
    out = []
    for k, a in enumerate(poly):
        b = poly[(k+1) % len(poly)]
        fa, fb = ax*a[0]+ay*a[1]-c, ax*b[0]+ay*b[1]-c
        if fa <= 0: out.append(a)
        if (fa <= 0) != (fb <= 0):
            t = fa/(fa-fb); out.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t))
    return out

def _seixo(m, I, pts, y0, y1, cor, chanfro):
    """prisma baixo com as bordas chanfradas"""
    cx = sum(p[0] for p in pts)/len(pts); cz = sum(p[1] for p in pts)/len(pts)
    def enc(p, d):
        r = math.hypot(p[0]-cx, p[1]-cz); k = max(0.0, r-d)/max(r, 1e-6)
        return (cx+(p[0]-cx)*k, cz+(p[1]-cz)*k)
    base = [(p[0], y0, p[1]) for p in pts]
    topo = [(q[0], y1, q[1]) for q in (enc(p, chanfro) for p in pts)]
    for k in range(len(pts)):
        n = (k+1) % len(pts)
        for a, b, c in ((base[k], base[n], topo[n]), (base[k], topo[n], topo[k]), ((cx, y1, cz), topo[k], topo[n])):
            # face sempre virada para cima/fora
            ux, uy, uz = (b[i]-a[i] for i in range(3)); vx, vy, vz = (c[i]-a[i] for i in range(3))
            if uz*vx - ux*vz < 0: b, c = c, b
            m.tri(a, b, c, cor if a[1] == y1 else I.mulc(cor, .78), I.PEDRA)

def _calcamento(m, I, via, u0, u1, y, rng, col):
    LARG = 1.12
    ini, fim = u0 + .12, u1 - .05
    def mundo(u, v):
        x, z = via.pt(min(max(u, u0), u1), v); return (float(x), float(z))
    # rejunte de terra clara
    N = int((fim-ini)/.3)+1
    us = [ini+(fim-ini)*k/N for k in range(N+1)]
    for a, b in zip(us, us[1:]):
        q = [mundo(a, -LARG), mundo(b, -LARG), mundo(b, LARG), mundo(a, LARG)]
        _seixo(m, I, q, y+.004, y+.016, 0x9a8c70, 0.0)
    # sementes em grade desencontrada
    sem = []; u = ini+.25; fiada = 0
    while u < fim:
        for v in ((-.78, -.26, .26, .78) if fiada % 2 == 0 else (-.62, 0.0, .62)):
            sem.append((u+rng.uniform(-.13, .13), v+rng.uniform(-.09, .09)))
        u += .48; fiada += 1
    for su, sv in sem:
        poly = [(max(ini, su-.8), -LARG+.02), (min(fim, su+.8), -LARG+.02), (min(fim, su+.8), LARG-.02), (max(ini, su-.8), LARG-.02)]
        for ou, ov in sem:
            d = math.hypot(ou-su, ov-sv)
            if 1e-6 < d < 1.4:
                nx, ny = (ou-su)/d, (ov-sv)/d
                poly = _meio_plano(poly, nx, ny, nx*(su+ou)/2 + ny*(sv+ov)/2 - .028)   # junta entre as lajes
                if len(poly) < 3: break
        if len(poly) < 3: continue
        cor = I.mulc(rng.choice(CLARAS), rng.uniform(.93, 1.03))
        _seixo(m, I, [mundo(a, b) for a, b in poly], y+.012, y+rng.uniform(.036, .044), cor, .035)
    # meio-fio de seixos arredondados
    for lado in (-1, 1):
        u = ini+.1
        while u < fim:
            comp = rng.uniform(.26, .4); larg = rng.uniform(.17, .22)
            c = u+comp/2; v = lado*(LARG+.09)
            pts = [mundo(c+comp*.52*math.cos(a), v+larg*.55*math.sin(a)) for a in (k*math.tau/8 for k in range(8))]
            _seixo(m, I, pts, y+.004, y+rng.uniform(.07, .1), I.mulc(rng.choice((0xb9b4bc, 0xc9c2c4, 0xa9a6ae)), rng.uniform(.95, 1.05)), .06)
            u += comp+.05
    # tufos e flores juntinho das duas bordas
    u = ini+.5
    while u < fim-.5:
        for lado in (-1, 1):
            x, z = mundo(u+rng.uniform(-.25, .25), lado*(LARG+rng.uniform(.3, .46)))
            if x > -1.9 and z > .5: continue   # ali o gramado antigo é recortado pelo jogo
            for _ in range(5):
                a, b = x+rng.uniform(-.2, .2), z+rng.uniform(-.2, .2); h = rng.uniform(.09, .18)
                m.tri((a-.03, y, b), (a+.03, y, b), (a+rng.uniform(-.06, .06), y+h, b), 0x5f9e3c, 0)
                m.tri((a, y, b-.03), (a, y, b+.03), (a, y+h*.85, b+rng.uniform(-.06, .06)), 0x74b047, 0)
            cor = rng.choice((0xffb4d4, 0xc9a0ff, 0xfff0f6, 0x9fe4ff, 0xffd24a))
            for _ in range(4):
                m.bola(x+rng.uniform(-.22, .22), y+rng.uniform(.1, .17), z+rng.uniform(-.22, .22), .045, cor, 0, 6, 4)
        u += rng.uniform(1.0, 1.5)
    # lanternas baixas alternando os lados
    for k, f in enumerate((.13, .34, .56, .82)):
        u = ini+(fim-ini)*f
        for lado in ((-1, 1) if k == 0 else ((-1,) if k % 2 else (1,))):
            x, z = mundo(u, lado*(LARG+.55))
            if x > -1.9 and z > .5:
                x, z = mundo(u, -lado*(LARG+.55))
            m.torno(x, y, z, [(.17, 0), (.14, .08), (.06, .12), (.05, .62)], 0x8d8794, I.PEDRA, 8)
            m.caixa(x, y+.64, z, .28, .05, .28, 0x6e6878, I.PEDRA)
            m.caixa(x, y+.78, z, .19, .23, .19, 0xffd98a, .85)
            for dx in (-.1, .1):
                for dz in (-.1, .1): m.caixa(x+dx, y+.78, z+dz, .025, .24, .025, 0x6e6878, I.PEDRA)
            m.torno(x, y+.9, z, [(.22, 0), (.2, .04), (.05, .16), (0, .18)], 0x6e6878, I.PEDRA, 8)
            col(x, z, .16, ytopo=y+1.1)


# ---------------------------------------------------------------- tudo junto
def construir(m, y, I, B, col):
    """Gera pedras espaçadas em uma só rota e devolve os corredores protegidos do quintal."""
    R = rotas(I)
    rng = random.Random(1422)
    S = R['S']
    linha = list(R['tronco']) + list(R['casa'][1:])
    via = Via(I, linha, 1.5)  # 3 m constantes, incluindo o trecho junto à casa
    f_inicio = lambda x, z: S[1] - z
    f_fim = lambda x, z: x + 6.5
    u0 = via.cruza(f_inicio, 0.0, True)
    u1 = via.cruza(f_fim, 0.0, False)

    _calcamento(m, I, via, u0, u1, y, rng, col)

    corredores = []
    for i in range(0, len(via.P), 4):
        u = float(via.comp[i])
        corredores.append((float(via.P[i][0]), float(via.P[i][1]), via.hw(u) + .65))
    return corredores


# =====================================================================================================================
# v160: caminhos do nível de baixo (plataforma grande) com o MESMO piso da plataforma da casa:
# lajes irregulares em fiadas, rejunte, meio-fio de blocos, praça redonda com rosácea, losangos de cristal e canteiros.
# Rede: escada reta -> praça A -> (sul) ponte grande -> (leste) escada curva
#                                \-> (ramal) ponte do canal -> porta de baixo da biblioteca
# As curvas são Hermite com tangentes casadas (sem quinas) e foram escolhidas para o raio nunca ficar abaixo de ~2,6 m.
# =====================================================================================================================
HUB_A = (-4.0, 34.33)        # praça do pé da escada reta (a escada termina em z = 29,95)
LARG_PONTE = 1.28            # meia largura do caminho junto às pontes (entre os pilares)


def _hermite(p0, t0, p1, t1, n):
    out = []
    for i in range(n):
        s = i / n
        h00 = 2 * s ** 3 - 3 * s ** 2 + 1; h10 = s ** 3 - 2 * s ** 2 + s; h01 = -2 * s ** 3 + 3 * s ** 2; h11 = s ** 3 - s ** 2
        out.append((h00 * p0[0] + h10 * t0[0] + h01 * p1[0] + h11 * t1[0], h00 * p0[1] + h10 * t0[1] + h01 * p1[1] + h11 * t1[1]))
    return out


def _cadeia(nos, k=1.0, n=40):
    """nos = [((x, z), (dx, dz)), ...]: curva que passa por todos os nós com a tangente dada (G1)"""
    pts = []
    for (p, d), (q, e) in zip(nos, nos[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1]) * k
        pts += _hermite(p, (d[0] * L, d[1] * L), q, (e[0] * L, e[1] * L), n)
    pts.append(nos[-1][0])
    return pts


def _dir(graus):
    return (math.cos(math.radians(graus)), math.sin(math.radians(graus)))


def rotas_baixo(I):
    import ilha_rio as RIO
    CR, PM, PZ = I.CRAT, I.PONTE_M, I.PONTE_Z
    hx, hz = HUB_A
    oe, le = (CR[0] - PM, PZ), (CR[0] + PM, PZ)               # pontas da ponte grande
    S = I._pes()[0][0]                                          # pé da escada reta
    (b, db) = I._pes()[1]                                       # pé da escada curva e a direção de subida
    tronco = [(S[0], S[1] - 1.2), (S[0], S[1]), (hx, hz)]
    sul = I._bez((hx, hz), (hx, hz + 19.0), (2.5, PZ), oe, 70) + [oe, (oe[0] + 2.2, PZ)]
    xa = RIO.XT - RIO.BR_M                                      # ponta oeste da ponte do canal (x = 6)
    xb = RIO.XT + RIO.BR_M                                      # ponta leste (x = 14)
    # v164: o ramal sai RETO e perpendicular ao tronco e curva em ARCOS DE CÍRCULO (curvatura uniforme: lajes e meio-fio sem leque nem quina)
    def _arco(c, r, a0, a1, n=48):
        return [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    x0r, R1, R2 = hx + 1.0, 5.4, 3.6
    xN = x0r + R1
    ramal = _arco((x0r, hz - R1), R1, PI / 2, 0.0)                                  # leste -> norte (z diminui para o norte)
    z2 = RIO.BR_Z + R2
    ramal += [(xN, hz - R1 + (z2 - (hz - R1)) * k / 10) for k in range(1, 10)]      # reta para o norte
    ramal += _arco((xN + R2, z2), R2, PI, 1.5 * PI)                                 # norte -> leste, chega em z = BR_Z
    ramal += [(xN + R2 + (xa + 3.0 - (xN + R2)) * k / 8, RIO.BR_Z) for k in range(1, 9)]
    (fx, fz), (ux, uz) = I._porta_baixo()
    porta = _cadeia([((xb - 1.0, RIO.BR_Z), (1, 0)), ((fx + ux * 3.4, fz + uz * 3.4), (-ux, -uz)), ((fx, fz), (-ux, -uz)), ((fx - ux * 1.0, fz - uz * 1.0), (-ux, -uz))], k=1.0, n=24)
    Ne = (b[0] - 1.4 * db[0], b[1] - 1.4 * db[1])
    leste = [(le[0] - 2.2, PZ)] + _cadeia([(le, (1, 0)), ((39.0, 58.43), _dir(-32.1)), ((40.19, 47.03), _dir(-109.3)), (Ne, db), (b, db)], k=1.26, n=40) + [(b[0] + db[0] * 1.2, b[1] + db[1] * 1.2)]
    tronco_sul = tronco[:-1] + sul                              # v161: sem praça redonda; o tronco segue direto para o sul
    return dict(tronco=tronco, sul=sul, tronco_sul=tronco_sul, ramal=ramal, porta=porta, leste=leste, oe=oe, le=le, xa=xa, xb=xb, S=S, B=b, F=(fx, fz), U=(ux, uz))


def polilinhas_baixo(I):
    """para a vegetação e os rochedos desviarem: polilinhas do eixo de cada via"""
    R = rotas_baixo(I)
    return [R['tronco_sul'], R['ramal'], R['porta'], R['leste']]


def _suave(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def construir_baixo(m, I, y=0.006):
    """desenha a rede de baixo; devolve a lista de pontos (x, z, raio) que o resto do mapa deve deixar livres.
    v161: sem praça redonda. O tronco da escada segue direto para o sul (uma via só) e o ramal da ponte pequena sai dele
    como uma bifurcação: o piso do ramal começa na borda do tronco, sem meio-fio atravessando a boca"""
    R = rotas_baixo(I)
    rng = random.Random(1601)
    hx, hz = HUB_A
    oe, le, xa, xb, S, B = R['oe'], R['le'], R['xa'], R['xb'], R['S'], R['B']
    (fx, fz), (ux, uz) = R['F'], R['U']

    def estreita(L, ini=False, fim=False, base=1.5):
        """meia largura: base, mas só LARG_PONTE junto às pontas das pontes (entre os pilares)"""
        def hw(u):
            h = base
            if ini: h = min(h, LARG_PONTE + (base - LARG_PONTE) * _suave((u - .4) / 2.4))
            if fim: h = min(h, LARG_PONTE + (base - LARG_PONTE) * _suave((L - u - .4) / 2.4))
            return h
        return hw

    ts = Via(I, R['tronco_sul'], 1.5); ts = Via(I, R['tronco_sul'], estreita(ts.L, fim=True))
    ramal = Via(I, R['ramal'], 1.5); ramal = Via(I, R['ramal'], estreita(ramal.L, fim=True))
    p_tmp = Via(I, R['porta'], 1.5); Lp = p_tmp.L
    def hw_porta(u):
        h = LARG_PONTE + (1.5 - LARG_PONTE) * _suave((u - .4) / 2.4)
        return h + (2.2 - 1.5) * _suave((u - (Lp - 1.0 - 4.2)) / 3.2)
    porta = Via(I, R['porta'], hw_porta)
    l_tmp = Via(I, R['leste'], 1.5)
    leste = Via(I, R['leste'], estreita(l_tmp.L, ini=True))

    borda_L = hx + 1.5                                          # borda de leste do tronco (reto nesse trecho)
    f_tronco_ini = lambda x, z: z - S[1]
    f_sul_fim = lambda x, z: oe[0] - x
    f_ramal_ini = lambda x, z: x - borda_L                      # o piso do ramal começa na borda do tronco
    f_ramal_ini_fio = lambda x, z: x - (borda_L + MEIO_FIO_L)   # o meio-fio do ramal encosta no meio-fio do tronco
    f_ramal_fim = lambda x, z: xa - x
    f_porta_ini = lambda x, z: x - xb
    f_porta_fim = lambda x, z: (x - fx) * ux + (z - fz) * uz
    f_leste_ini = lambda x, z: x - le[0]
    f_leste_fim = lambda x, z: B[0] - x

    vias = [(ts, f_tronco_ini, f_sul_fim), (ramal, f_ramal_ini, f_ramal_fim),
            (porta, f_porta_ini, f_porta_fim), (leste, f_leste_ini, f_leste_fim)]
    for via, ini, fim in vias:
        _junta(m, I, via, y, ini=ini, fim=fim)
        _pavimento(m, I, via, y, rng, ini=ini, fim=fim)

    # losangos de cristal no eixo, como na casa
    for v, u0, u1 in ((ts, ts.cruza(lambda x, z: z - (hz + 3.3), 0.0, True) + .9, ts.cruza(f_sul_fim, 0.0, False) - 3.0),
                      (ramal, ramal.cruza(f_ramal_ini, 0.0, True) + 2.7, ramal.cruza(f_ramal_fim, 0.0, False) - 2.5),
                      (leste, leste.cruza(f_leste_ini, 0.0, True) + 3.0, leste.cruza(f_leste_fim, 0.0, False) - 3.0),
                      (porta, porta.cruza(f_porta_ini, 0.0, True) + 2.5, porta.cruza(f_porta_fim, 0.0, False) - 4.5)):
        u = u0
        while u < u1:
            for tam, alt, cor, e in ((.25, .064, 0x565e63, I.PEDRA), (.16, .068, 0x8fe8ff, .55)):
                q = [v.pt(u + tam, 0), v.pt(u, tam * .6), v.pt(u - tam, 0), v.pt(u, -tam * .6)]
                _poly_chato(m, q, y + alt, cor, e)
            u += 2.1

    # ---- meio-fio do tronco/sul: as duas bordas, com a boca do ramal aberta na borda de leste (lado +1)
    z_boca = sorted(ramal.pt(ramal.cruza(f_ramal_ini, l * ramal.hw(0.0), True), l * ramal.hw(0.0))[1] for l in (-1, 1))
    f_a = lambda x, z: z_boca[0] - z          # antes da boca (norte)
    f_b = lambda x, z: z - z_boca[1]          # depois da boca (sul)
    for lado in (-1, 1):
        ini_u = [_cruzo(ts, f_tronco_ini, lado, fora, True) for fora in (0.0, MEIO_FIO_L)]
        fim_u = [_cruzo(ts, f_sul_fim, lado, fora, False) for fora in (0.0, MEIO_FIO_L)]
        if lado == 1:
            ua = [_cruzo(ts, f_a, lado, fora, False) for fora in (0.0, MEIO_FIO_L)]
            ub = [_cruzo(ts, f_b, lado, fora, True) for fora in (0.0, MEIO_FIO_L)]
            _meio_fio(m, I, ts, y, rng, lado, (ini_u[0], ua[0]), (ini_u[1], ua[1]))
            _meio_fio(m, I, ts, y, rng, lado, (ub[0], fim_u[0]), (ub[1], fim_u[1]))
        else:
            _meio_fio(m, I, ts, y, rng, lado, (ini_u[0], fim_u[0]), (ini_u[1], fim_u[1]))

    # ---- meio-fio das outras vias (só as laterais; as pontas encostam nas pontes, no tronco e na parede da porta)
    for via, ini, fim in ((ramal, f_ramal_ini_fio, f_ramal_fim), (porta, f_porta_ini, f_porta_fim), (leste, f_leste_ini, f_leste_fim)):
        for lado in (-1, 1):
            u0 = (_cruzo(via, ini, lado, 0.0, True), _cruzo(via, fim, lado, 0.0, False))
            u1 = (_cruzo(via, ini, lado, MEIO_FIO_L, True), _cruzo(via, fim, lado, MEIO_FIO_L, False))
            _meio_fio(m, I, via, y, rng, lado, u0, u1)

    # ---- canteiros de flores do lado de fora do meio-fio (só em chão firme, longe da água, das pontes e da escada)
    import ilha_rio as RIO
    def livre(x, z):
        if I.nivel(x, z) != 0: return False
        if math.hypot(x - I.CRAT[0], z - I.CRAT[1]) < I.CRAT[2] + 2.0: return False
        if RIO.dist_corredor(x, z) < RIO.RW + 3.2: return False
        if abs(x - I.CRAT[0]) < I.PONTE_M + 3 and abs(z - I.PONTE_Z) < 5: return False
        if abs(x - RIO.XT) < RIO.BR_M + 2.5 and abs(z - RIO.BR_Z) < 5: return False
        if x < -6.5 and z < 31.5: return False                  # junto à escada reta
        return True
    outras = [R['tronco_sul'], R['ramal'], R['porta'], R['leste']]
    for via, ini, fim in vias:
        u0 = via.cruza(ini, 0.0, True) + 1.4
        u1 = via.cruza(fim, 0.0, False) - 1.4
        if via is ramal: u0 += 2.0                              # longe da boca do ramal
        if via is ts: u0 += 2.5
        u = u0
        while u < u1:
            for s in (-1, 1):
                if rng.random() < .8:
                    v = s * (via.hw(u) + MEIO_FIO_L + rng.uniform(.28, .5))
                    x, z = via.pt(u + rng.uniform(-.3, .3), v)
                    if not livre(x, z): continue
                    if min(I._perto_caminho(x, z, p) for p in outras if p is not via.linha_ref) < 2.3: continue
                    _canteiro(m, I, x, z, y, rng)
            u += rng.uniform(1.1, 2.1)

    corredores = []
    for v in (ts, ramal, porta, leste):
        for i in range(0, len(v.P), 4):
            corredores.append((float(v.P[i][0]), float(v.P[i][1]), v.hw(v.comp[i]) + MEIO_FIO_L + .5))
    return corredores
