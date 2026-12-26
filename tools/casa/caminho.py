# -*- coding: utf-8 -*-
"""Caminhos de pedra: o mesmo piso nos dois níveis.

Plataforma da casa: da escada até a laje de entrada, com ramal até a porta de cima da biblioteca.
"""
import math, random
import numpy as np
PI = math.pi
PRAÇA_R = 3.0            # raio do piso da praça
MEIO_FIO_L = 0.27        # largura do meio-fio
Y_JUNTA, Y_LAJE = 0.020, 0.036
# pedra clara meio bege: a mesma das pedras soltas do jardim, usada em TODO o caminho
BEGE = (0xd9d0bf, 0xcfc8ba, 0xe0d6c3, 0xc9c4b8)
BEGE_CLARA = 0xe0d6c3
REJUNTE = 0x8f877a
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
    B.preparar(I)
    alto = B.portas()[1]
    F = B.fora(alto, B.ESP + .05)                   # logo na frente da porta de cima (face de fora da parede)
    d = (-alto['ux'], -alto['uz'])                  # sentido de entrada
    A = (F[0] - 3.4 * d[0], F[2] - 3.4 * d[1])
    # sai do tronco e segue o traçado do antigo caminho leste (o recorte da Ilha da Casa continua valendo)
    biblio = _cadeia([((-3.6, 6.2), (1, 0)), ((2.6, 6.4), (1, 0)), ((14.0, 3.8), (1, 0)), (A, d), ((F[0], F[2]), d),
                      ((F[0] + d[0], F[2] + d[1]), d)], n=30)
    return dict(tronco=tronco, casa=casa, biblio=biblio, F=(F[0], F[2]), U=(alto['ux'], alto['uz']), S=S, w_esc=w_esc)


FUNDOS_MEIA = 1.3        # meia largura do ramal dos fundos
FUNDOS_FIM = (-.2, -24.7)  # encosta na cerca, onde depois entra a escada


def rota_fundos():
    """ramal que sai da curva em frente à varanda e segue até a cerca dos fundos"""
    return _cadeia([((-3.2, .2), (-.3, -1)), ((-3.35, -5.0), (.1, -1)), ((-1.9, -13.0), (.22, -1)),
                    (FUNDOS_FIM, (.05, -1))], n=30)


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
    pal = BEGE + BEGE
    return I.mulc(rng.choice(pal), rng.uniform(.91, 1.02) + base_claro)


# ---------------------------------------------------------------- pavimento de uma via
def _pavimento(m, I, via, y, rng, ini=None, fim=None, tag=0, cortes=()):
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
            _peca(m, I, cantos, y + .004, h, cor, PEDRA, cortes)
            if rng.random() < .1:                                                     # musgo no canto
                cx = sum(p[0] for p in cantos) / 4; cz = sum(p[1] for p in cantos) / 4
                q = cantos[rng.randrange(4)]
                if any(f(*q) < .15 for f in cortes): q = None
                mx, mz = ((q[0] * 2 + cx) / 3, (q[1] * 2 + cz) / 3) if q else (0.0, 0.0)
                rr = rng.uniform(.07, .15) if q else 0.0
                _poly_chato(m, [(mx + rr * math.cos(t * PI / 3 + rng.random()), mz + rr * rng.uniform(.6, 1) * math.sin(t * PI / 3)) for t in range(6)],
                            y + .004 + h + .004, rng.choice(I.MUSGO), .02)


def _junta(m, I, via, y, margem=.05, ini=None, fim=None):
    """camada escura de rejunte sob as lajes (cobre toda a largura)"""
    L = via.L
    u0 = max(via.cruza(ini, -via.hw(0), True), via.cruza(ini, via.hw(0), True)) - .15 if ini else 0.0
    u1 = min(via.cruza(fim, -via.hw(L), False), via.cruza(fim, via.hw(L), False)) + .15 if fim else L
    n = max(2, int((u1 - u0) / .3))
    cor = REJUNTE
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


def _peca(m, I, q, y, h, cor, e, cortes=(), cham=.028):
    """laje ou bloco recortado onde encosta em outro caminho: fica só a parte em que todos os cortes são >= 0"""
    if not cortes: return _laje(m, I, q, y, h, cor, e, cham)
    fino = []
    for a, b in zip(q, q[1:] + q[:1]):
        n = max(1, int(math.dist(a, b) / .07))
        fino += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    if all(f(*p) >= 0 for f in cortes for p in fino): return _laje(m, I, q, y, h, cor, e, cham)
    for f in cortes:
        fino = _recorta(fino, f)
        if len(fino) < 3: return
    if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(fino, fino[1:] + fino[:1]))) / 2 < .012: return
    _laje_n(m, I, fino, y, h, cor, e, cham)


def _bloco(m, I, q, y, rng, cortes=()):
    _peca(m, I, q, y, .11 + rng.uniform(-.006, .008), I.mulc(rng.choice(BEGE + BEGE[:1]), rng.uniform(.7, .8)), I.PEDRA, cortes, .022)


def _meio_fio(m, I, via, y, rng, lado, ui, uo, cortes=()):
    """ui/uo = (início, fim) da borda de dentro e da de fora; as pontas saem em meia-esquadria"""
    n = max(1, int(round((ui[1] - ui[0]) / .72)))
    for k in range(n):
        g0 = .008 if k else 0.0; g1 = .008 if k < n - 1 else 0.0
        def ponto(u, fora, g):
            x = u[0] + (u[1] - u[0]) * (k + g) / n
            return via.pt(x, lado * (via.hw(x) + fora))
        meio_i = [ponto(ui, 0.0, (g0 + .5) / 1)]
        q = [ponto(ui, 0.0, g0 * 1), ponto(ui, 0.0, 1 - g1), ponto(uo, MEIO_FIO_L, 1 - g1), ponto(uo, MEIO_FIO_L, g0)]
        _bloco(m, I, q, y, rng, cortes)


# ---------------------------------------------------------------- ramal que nasce de outra via
def _recorta(pts, f):
    """parte do polígono onde f(x, z) >= 0"""
    out = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        a, b = f(*p), f(*q)
        if a >= 0: out.append(p)
        if (a >= 0) != (b >= 0):
            k = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def _laje_n(m, I, q, y, h, cor, e, cham=.028):
    """como _laje, mas com qualquer número de cantos"""
    cx = sum(p[0] for p in q) / len(q); cz = sum(p[1] for p in q) / len(q)
    top = []
    for x, z in q:
        d = math.hypot(x - cx, z - cz) or 1.0
        k = max(0.0, 1 - cham / d)
        top.append((cx + (x - cx) * k, cz + (z - cz) * k))
    for i in range(len(q)):
        j = (i + 1) % len(q)
        m.quad((q[i][0], y, q[i][1]), (q[j][0], y, q[j][1]), (top[j][0], y + h, top[j][1]), (top[i][0], y + h, top[i][1]),
               _mulc(I, cor, .74 + .05 * (i % 4)), e)
    for i in range(1, len(q) - 1):
        m.tri((top[0][0], y + h, top[0][1]), (top[i][0], y + h, top[i][1]), (top[i + 1][0], y + h, top[i + 1][1]),
              _mulc(I, cor, 1.07 if i % 2 else 1.02), e)


def _pavimento_ramal(m, I, via, y, rng, fora):
    """fora(x, z) >= 0 fora da via de onde o ramal sai"""
    u, junta = 0.0, .034
    while u < via.L - .02:
        v = min(via.L, u + rng.uniform(.55, .9))
        if via.L - v < .4: v = via.L
        n = rng.choice((3, 4, 4))
        pesos = [rng.uniform(.75, 1.25) for _ in range(n)]
        fs = [-1.0]
        for p in pesos: fs.append(fs[-1] + 2 * p / sum(pesos))
        for c in range(n):
            f0, f1 = fs[c], fs[c + 1]
            d0 = f0 * via.hw(u) + (junta / 2 if c else 0); d1 = f1 * via.hw(u) - (junta / 2 if c < n - 1 else 0)
            q = [via.pt(u + junta / 2, d0), via.pt(v - junta / 2, d0), via.pt(v - junta / 2, d1), via.pt(u + junta / 2, d1)]
            h = Y_LAJE + rng.uniform(-.006, .016)
            cor = _cor_laje(I, rng)
            q = _recorta(q, lambda x, z: fora(x, z) - .02)
            if len(q) >= 3:
                area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2
                if area > .03: _laje_n(m, I, q, y + .004, h, cor, I.PEDRA)
        rej = REJUNTE
        a = u
        while a < v - 1e-6:                                # rejunte, em tiras curtas
            b = min(v, a + .2)
            w = via.hw(a) + .05
            q = _recorta([via.pt(a, -w), via.pt(b, -w), via.pt(b, w), via.pt(a, w)], fora)
            for i in range(1, len(q) - 1):
                m.tri(*[(x, y + Y_JUNTA, z) for x, z in (q[0], q[i], q[i + 1])], rej, I.PEDRA)
            a = b
        u = v


def _encontro(va, oa, lado_a, vb, ob, lado_b):
    """onde a borda de va (afastada oa além de hw) cruza a borda de vb: devolve (u em va, u em vb)"""
    def linha(v, o, l, ate):
        us = [i * .04 for i in range(int(min(v.L, ate) / .04) + 1)]
        return us, [v.pt(u, l * (v.hw(u) + o)) for u in us]
    ua, A = linha(va, oa, lado_a, va.L)
    ub, B = linha(vb, ob, lado_b, 9.0)                    # o ramal só encosta no começo
    for j in range(len(B) - 1):
        p, r = B[j], (B[j + 1][0] - B[j][0], B[j + 1][1] - B[j][1])
        for i in range(len(A) - 1):
            q, s = A[i], (A[i + 1][0] - A[i][0], A[i + 1][1] - A[i][1])
            den = r[0] * s[1] - r[1] * s[0]
            if abs(den) < 1e-12: continue
            t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
            w = ((q[0] - p[0]) * r[1] - (q[1] - p[1]) * r[0]) / den
            if 0 <= t <= 1 and 0 <= w <= 1:
                return ua[i] + (ua[i + 1] - ua[i]) * w, ub[j] + (ub[j + 1] - ub[j]) * t
    raise RuntimeError('bordas não se cruzam')


# ---------------------------------------------------------------- praça redonda
def _praca(m, I, cx, cz, y, rng):
    """rosácea de pedra: medalhão com estrela, anel de luz, duas fiadas de pedras radiais e meio-fio em arco.
    (o meio-fio em arco é feito junto com o das vias, em construir)"""
    PEDRA = I.PEDRA
    R = PRAÇA_R
    m.torno(cx, y + Y_JUNTA, cz, [(R + .02, 0), (R + .02, .001), (0, .001)], REJUNTE, PEDRA, 40)     # rejunte
    # medalhão
    for i in range(16):
        a0, a1 = i * 2 * PI / 16, (i + 1) * 2 * PI / 16
        q = [(cx + .12 * math.cos(a0), cz + .12 * math.sin(a0)), (cx + .98 * math.cos(a0), cz + .98 * math.sin(a0)),
             (cx + .98 * math.cos(a1), cz + .98 * math.sin(a1)), (cx + .12 * math.cos(a1), cz + .12 * math.sin(a1))]
        cor = I.mulc(BEGE_CLARA, .98 + .05 * (i % 2))
        m.tri((q[0][0], y + .042, q[0][1]), (q[1][0], y + .042, q[1][1]), (q[2][0], y + .042, q[2][1]), cor, PEDRA)
        m.tri((q[0][0], y + .042, q[0][1]), (q[2][0], y + .042, q[2][1]), (q[3][0], y + .042, q[3][1]), I.mulc(cor, .97), PEDRA)
    m.tri((cx + .12, y + .042, cz), (cx - .06, y + .042, cz + .104), (cx - .06, y + .042, cz - .104), BEGE_CLARA, PEDRA)
    estrela = []
    for i in range(16):
        rr = .9 if i % 2 == 0 else .42
        a = i * PI / 8 + PI / 16
        estrela.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    for i in range(16):
        a, b = estrela[i], estrela[(i + 1) % 16]
        m.tri((cx, y + .05, cz), (a[0], y + .05, a[1]), (b[0], y + .05, b[1]), 0xb5a791 if i % 2 else 0x9d917e, PEDRA)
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


def _cristais(m, I, v, y, u, u1):
    """losangos de cristal no eixo da via"""
    while u < u1:
        for tam, alt, cor, e in ((.25, .064, 0x9a917f, I.PEDRA), (.16, .068, 0x8fe8ff, .55)):
            q = [v.pt(u + tam, 0), v.pt(u, tam * .6), v.pt(u - tam, 0), v.pt(u, -tam * .6)]
            _poly_chato(m, q, y + alt, cor, e)
        u += 2.1


# ---------------------------------------------------------------- tudo junto
def _fora_de(P, r):
    """f(x, z) >= 0 quando o ponto está a pelo menos r da polilinha P"""
    P = np.asarray(P, float); A = P[:-1]; D = P[1:] - A
    L = np.maximum((D * D).sum(1), 1e-12)
    def f(x, z):
        t = np.clip(((x - A[:, 0]) * D[:, 0] + (z - A[:, 1]) * D[:, 1]) / L, 0, 1)
        return float(np.sqrt(((A[:, 0] + D[:, 0] * t - x) ** 2 + (A[:, 1] + D[:, 1] * t - z) ** 2).min())) - r
    return f


def _fora_circulo(cx, cz, r):
    return lambda x, z: math.hypot(x - cx, z - cz) - r


def _anel(m, I, cx, cz, y, rng, r0, r1, cortes=()):
    """fiada redonda de lajes, com o rejunte por baixo"""
    n = max(5, int(round(PI * (r0 + r1) / .72)))
    for i in range(n * 3):
        a, b = i * 2 * PI / (n * 3), (i + 1) * 2 * PI / (n * 3)
        m.quad(*[(cx + r * math.cos(t), y + Y_JUNTA, cz + r * math.sin(t)) for r, t in ((r0, a), (r0, b), (r1, b), (r1, a))], REJUNTE, I.PEDRA)
    fase = rng.random()
    for i in range(n):
        a, b = (i + fase) * 2 * PI / n, (i + 1 + fase) * 2 * PI / n
        j0, j1 = .017 / max(r0, .1), .017 / r1
        q = [(cx + r * math.cos(t), cz + r * math.sin(t)) for r, t in ((r0 + .015, a + j0), (r1 - .015, a + j1), (r1 - .015, b - j1), (r0 + .015, b - j0))]
        _peca(m, I, q, y + .004, Y_LAJE + rng.uniform(-.006, .016), _cor_laje(I, rng), I.PEDRA, cortes)


def _meio_fio_redondo(m, I, cx, cz, y, rng, r, cortes):
    n = int(round(2 * PI * r / .6))
    for i in range(n):
        a, b = i * 2 * PI / n + .004, (i + 1) * 2 * PI / n - .004
        _bloco(m, I, [(cx + rr * math.cos(t), cz + rr * math.sin(t)) for rr, t in ((r, a), (r, b), (r + MEIO_FIO_L, b), (r + MEIO_FIO_L, a))], y, rng, cortes)


def _pedras_soltas(m, via, y, rng, cortes):
    """pedras grandes e irregulares, claras, separadas pela grama"""
    u, primeira = .55, True
    while u < via.L - .3:
        cx, cz = via.pt(u, rng.uniform(-.1, .1))
        a0, r = rng.uniform(0, 6.28), rng.uniform(.47, .56)
        q = []
        for i in range(9):
            a, k = a0 + i * 2 * math.pi / 9, r * rng.uniform(.84, 1.1)
            q.append((cx + k * math.cos(a), cz + k * math.sin(a)))
        for f in cortes:
            q = _recorta(q, f)
            if len(q) < 3: break
        if len(q) >= 3 and primeira:          # a pedra colada na calçada fica de fora
            primeira = False
        elif len(q) >= 3:
            cor = rng.choice(BEGE)
            mx, mz = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
            topo = [(mx + (x - mx) * .9, mz + (z - mz) * .9) for x, z in q]
            escuro = sum(int((cor >> s & 255) * .72) << s for s in (16, 8, 0))
            for i in range(len(q)):
                j = (i + 1) % len(q)
                a, b = (q[i][0], y, q[i][1]), (q[j][0], y, q[j][1])
                c, d = (topo[j][0], y + .06, topo[j][1]), (topo[i][0], y + .06, topo[i][1])
                for t in ((a, c, b), (a, d, c), ((mx, y + .065, mz), c, d)):
                    # face virada para cima/fora
                    p0, p1, p2 = t
                    ny = (p1[2] - p0[2]) * (p2[0] - p0[0]) - (p1[0] - p0[0]) * (p2[2] - p0[2])
                    if ny < 0: p1, p2 = p2, p1
                    m.tri(p0, p1, p2, cor if p0[1] > y + .061 else escuro if (b in t or a in t) else cor, 28 / 255)
        u += rng.uniform(1.22, 1.38)


def _jardim(m, y, I, linhas, centro, fundos_P):
    """trilhas do jardim e praça da fonte. Onde encontram a calçada (ou entre si) não há meio-fio."""
    import jardins as J, jardins_volta as V
    rng = random.Random(77)
    hw, mf = J.MEIA, MEIO_FIO_L
    fx, fz = V.FONTE
    PR = V.PRACA_R
    calc, fund = _fora_de(centro, 1.5), _fora_de(fundos_P, FUNDOS_MEIA)
    calc_b, fund_b = _fora_de(centro, 1.5 + mf), _fora_de(fundos_P, FUNDOS_MEIA + mf)
    praca, praca_b = _fora_circulo(fx, fz, PR), _fora_circulo(fx, fz, PR + mf)
    A, B_ = linhas[:2]
    for pts, piso, borda in ((A, [calc, praca], [calc_b, praca_b]), (B_, [fund, praca], [fund_b, praca_b])):   # a trilha da frente virou flores
        _pedras_soltas(m, Via(I, pts, hw), y, rng, piso)
    bocas = [_fora_de(l, hw) for l in (A, B_)]
    # praça da fonte: duas fiadas e o meio-fio aberto onde as trilhas chegam
    _anel(m, I, fx, fz, y, rng, 2.36, 2.94)
    _anel(m, I, fx, fz, y, rng, 2.94, PR)
    _meio_fio_redondo(m, I, fx, fz, y, rng, PR, bocas[:2])


def construir(m, y, I, B, col):
    """Plataforma da casa com o MESMO piso do nível de baixo (lajes, rejunte, meio-fio, cristais, canteiros):
    escada -> casa, com um ramal até a porta de cima da biblioteca. Devolve os corredores protegidos do quintal."""
    R = rotas(I, B)
    rng = random.Random(1422)
    S = R['S']
    (fx, fz), (ux, uz) = R['F'], R['U']
    linha = list(R['tronco']) + list(R['casa'][1:])
    ts = Via(I, linha, 1.5)
    Lr = Via(I, R['biblio'], 1.5).L
    def hw_porta(u):                                   # alarga num patamar na frente da porta, como na de baixo
        return 1.5 + (PAT_MEIA - 1.5) * _suave((u - (Lr - 1.0 - 4.2)) / 3.2)
    ramal = Via(I, R['biblio'], hw_porta)

    f_ts_ini = lambda x, z: S[1] - z
    f_ts_fim = lambda x, z: x + 6.5
    f_ramal_ini = lambda x, z: I._perto_caminho(x, z, linha) - 1.5 if x > -3.3 else -1.0
    f_ramal_ini_fio = lambda x, z: I._perto_caminho(x, z, linha) - (1.5 + MEIO_FIO_L) if x > -3.3 else -1.0
    f_ramal_fim = lambda x, z: (x - fx) * ux + (z - fz) * uz
    fundos = Via(I, rota_fundos(), FUNDOS_MEIA)
    f_fundos = lambda x, z: I._perto_caminho(x, z, linha) - 1.5 if z > -5.0 else 1.0
    rng_f = random.Random(2312)                        # semente própria: não mexe no desenho dos caminhos antigos
    _pavimento_ramal(m, I, fundos, y, rng_f, f_fundos)
    import jardins as J, jardins_volta as V
    trilhas = [J.alisar(l, .2) for l in (V.TRILHA_ATRAS, V.TRILHA_LESTE, J.TRILHA_FRENTE)]
    boca_c, boca_f = [], []                  # meio-fio contínuo: o jardim não abre o contorno da calçada
    _cristais(m, I, fundos, y, fundos.cruza(f_fundos, 0.0, True) + 1.6, fundos.L - 1.2)
    vias = [(ts, f_ts_ini, f_ts_fim), (ramal, f_ramal_ini, f_ramal_fim)]
    for via, ini, fim in vias:
        _junta(m, I, via, y, ini=ini, fim=fim)
        _pavimento(m, I, via, y, rng, ini=ini, fim=fim)

    _cristais(m, I, ts, y, ts.cruza(f_ts_ini, 0.0, True) + 1.5, ts.cruza(f_ts_fim, 0.0, False) - 1.5)
    _cristais(m, I, ramal, y, ramal.cruza(f_ramal_ini, 0.0, True) + 2.7, ramal.cruza(f_ramal_fim, 0.0, False) - 4.5)

    # bocas dos ramais: trechos do tronco (em u) sem meio-fio
    def boca_de(via, f, meia, longe):
        us = []
        for l in (-1, 1):
            x, z = via.pt(via.cruza(f, l * meia, True), l * meia)
            us.append(float(ts.comp[int(np.argmin(np.hypot(ts.P[:, 0] - x, ts.P[:, 1] - z)))]))
        ua, ub = sorted(us)
        a0, a1, alvo = ts.pt((ua + ub) / 2, 0.0), ts.pt((ua + ub) / 2, 1.0), via.pt(longe, 0.0)
        lado = 1 if (a1[0] - a0[0]) * (alvo[0] - a0[0]) + (a1[1] - a0[1]) * (alvo[1] - a0[1]) > 0 else -1
        return lado, ua, ub
    lado_r, ra, rb = boca_de(ramal, f_ramal_ini, 1.5, 6.0)
    # ramal da biblioteca: cantos calculados como os dos fundos, para os meios-fios se emendarem sem falha
    cantos_r = []
    for l in (-1, 1):
        d = _encontro(ts, 0.0, lado_r, ramal, 0.0, l); e = _encontro(ts, MEIO_FIO_L, lado_r, ramal, MEIO_FIO_L, l)
        cantos_r.append((l, (d[0], e[0]), (d[1], e[1])))
    ra, rb = sorted((c[1] for c in cantos_r))
    bocas = [(lado_r, ra, rb)]
    # ramal dos fundos: os dois meios-fios se encontram no MESMO ponto (borda de dentro e de fora)
    lado_f = boca_de(fundos, f_fundos, FUNDOS_MEIA, 8.0)[0]
    cantos = []                                            # [(lado do ramal, (u tronco dentro, fora), (u ramal dentro, fora))]
    for l in (-1, 1):
        d = _encontro(ts, 0.0, lado_f, fundos, 0.0, l); e = _encontro(ts, MEIO_FIO_L, lado_f, fundos, MEIO_FIO_L, l)
        cantos.append((l, (d[0], e[0]), (d[1], e[1])))
    ca, cb = sorted((c[1] for c in cantos))
    bocas.append((lado_f, ca, cb))
    for lado in (-1, 1):
        ini_u = [_cruzo(ts, f_ts_ini, lado, fora, True) for fora in (0.0, MEIO_FIO_L)]
        fim_u = [_cruzo(ts, f_ts_fim, lado, fora, False) for fora in (0.0, MEIO_FIO_L)]
        de = ini_u
        for _, ua, ub in sorted((b for b in bocas if b[0] == lado), key=lambda b: b[1]):
            if ua[0] - de[0] > .3: _meio_fio(m, I, ts, y, rng, lado, (de[0], ua[0]), (de[1], ua[1]), boca_c)
            de = [max(ub[0], de[0]), max(ub[1], de[1])]
        _meio_fio(m, I, ts, y, rng, lado, (de[0], fim_u[0]), (de[1], fim_u[1]), boca_c)
    for l, _, uf in cantos:
        _meio_fio(m, I, fundos, y, rng_f, l, (uf[0], fundos.L), (uf[1], fundos.L), boca_f)
    rng_r = random.Random(907)                         # semente própria: não mexe no desenho do resto
    for l, _, uf in cantos_r:                          # do caminho principal até a porta da biblioteca
        fim = [_cruzo(ramal, f_ramal_fim, l, fora, False) for fora in (0.0, MEIO_FIO_L)]
        _meio_fio(m, I, ramal, y, rng_r, l, (uf[0], fim[0]), (uf[1], fim[1]), boca_c)
    print('cantos', [(l, [round(a, 2) for a in t], [round(a, 2) for a in f]) for l, t, f in cantos])

    # canteiros de flores do lado de fora do meio-fio
    for via, ini, fim in vias:
        u = via.cruza(ini, 0.0, True) + (3.4 if via is ramal else 1.4)
        u1 = via.cruza(fim, 0.0, False) - (3.0 if via is ramal else 1.4)
        outra = R['biblio'] if via is ts else linha
        while u < u1:
            for lado in (-1, 1):
                if rng.random() < .8:
                    x, z = via.pt(u + rng.uniform(-.3, .3), lado * (via.hw(u) + MEIO_FIO_L + rng.uniform(.28, .5)))
                    if I.nivel(x, z) != 1 or I._perto_caminho(x, z, outra) < 2.3 or I._perto_caminho(x, z, fundos.linha_ref) < FUNDOS_MEIA + .7: continue
                    _canteiro(m, I, x, z, y, rng)
            u += rng.uniform(1.1, 2.1)

    _jardim(m, y, I, trilhas, ts.P, fundos.P)

    corredores = []
    for v in (ts, ramal, fundos):
        for i in range(0, len(v.P), 4):
            corredores.append((float(v.P[i][0]), float(v.P[i][1]), v.hw(float(v.comp[i])) + MEIO_FIO_L + .5))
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
    import rota_mata
    return [R['tronco_sul'], R['ramal'], R['porta'], R['leste'], rota_mata.ROTA]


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
        _cristais(m, I, v, y, u0, u1)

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
    mata, bocas_mata, cantos_mata = _juntas_mata(I, leste)
    for via, ini, fim in ((ramal, f_ramal_ini_fio, f_ramal_fim), (porta, f_porta_ini, f_porta_fim), (leste, f_leste_ini, f_leste_fim)):
        for lado in (-1, 1):
            u0 = (_cruzo(via, ini, lado, 0.0, True), _cruzo(via, fim, lado, 0.0, False))
            u1 = (_cruzo(via, ini, lado, MEIO_FIO_L, True), _cruzo(via, fim, lado, MEIO_FIO_L, False))
            boca = bocas_mata.get((via.linha_ref is R['porta'], via.linha_ref is R['leste'], lado))
            if boca:                                  # abre o meio-fio onde o caminho da floresta chega
                (ua_i, ua_f), (ub_i, ub_f) = boca
                _meio_fio(m, I, via, y, rng, lado, (u0[0], ua_i), (u1[0], ua_f))
                _meio_fio(m, I, via, y, rng, lado, (ub_i, u0[1]), (ub_f, u1[1]))
            else:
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
    outras = [R['tronco_sul'], R['ramal'], R['porta'], R['leste'], mata.linha_ref]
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

    _caminho_mata(m, I, y, mata, leste, cantos_mata)

    corredores = []
    for v in (ts, ramal, porta, leste, mata):
        for i in range(0, len(v.P), 4):
            corredores.append((float(v.P[i][0]), float(v.P[i][1]), v.hw(v.comp[i]) + MEIO_FIO_L + .5))
    return corredores


# =====================================================================================================================
# Caminho da floresta (traçado em rota_mata.py): MESMO piso do caminho principal. Sai do leste, dá a volta por trás da
# biblioteca e termina no norte da mata.
# =====================================================================================================================
def _via_mata(I):
    import rota_mata as M
    return Via(I, M.ROTA, M.MEIA)


def _juntas_mata(I, leste):
    """cantos da boca no leste (para os meios-fios se emendarem sem falha) e da ponta final"""
    mata = _via_mata(I)
    meio = mata.pt(7.0, 0.0)
    u = float(leste.comp[int(np.argmin(np.hypot(*(leste.P - mata.P[0]).T)))])
    a, b = leste.pt(u, 0.0), leste.pt(u, 1.0)
    lado = 1 if (b[0] - a[0]) * (meio[0] - a[0]) + (b[1] - a[1]) * (meio[1] - a[1]) > 0 else -1
    us, cantos = [], {}
    for l in (-1, 1):
        d = _encontro(leste, 0.0, lado, mata, 0.0, l)
        e = _encontro(leste, MEIO_FIO_L, lado, mata, MEIO_FIO_L, l)
        us.append((d[0], e[0]))
        cantos[(l, 0)] = (d[1], e[1])
        cantos[(l, 1)] = (mata.L, mata.L)
    return mata, {(False, True, lado): tuple(sorted(us))}, cantos


def _caminho_mata(m, I, y, mata, leste, cantos):
    import rota_mata as M
    rng = random.Random(2612)

    def dentro_da_via(via, junta):
        P = via.P

        def f(x, z):
            if math.dist((x, z), junta) > 6.0: return 1.0
            i = int(np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - z) ** 2))
            return math.hypot(x - P[i, 0], z - P[i, 1]) - via.hw(float(via.comp[i]))
        return f

    ini = dentro_da_via(leste, M.JUNTA_LESTE)
    coreto = _fora_circulo(M.CORETO[0], M.CORETO[1], M.RAIO_CORETO)
    lago = _fora_circulo(M.LAGO[0], M.LAGO[1], M.RAIO_LAGO)
    _junta(m, I, mata, y, ini=ini)
    _pavimento(m, I, mata, y, rng, ini=ini, cortes=(coreto,))
    for lado in (-1, 1):
        a, b = cantos[(lado, 0)], cantos[(lado, 1)]
        _meio_fio(m, I, mata, y, rng, lado, (a[0], b[0]), (a[1], b[1]), (coreto, lago))
    u = 3.0
    while u < mata.L - 4.5:                                    # losangos de cristal no eixo
        x, z = mata.pt(u, 0.0)
        if coreto(x, z) > .4: _cristais(m, I, mata, y, u, u + .1)
        u += 2.1
    # arremate da ponta: o meio-fio fecha o caminho de um lado ao outro
    (tx, tz), w = mata.tang(mata.L), mata.hw(mata.L) + MEIO_FIO_L
    n = int(round(2 * w / .72))

    def p(v, d):
        x, z = mata.pt(mata.L, v)
        return (x + tx * d, z + tz * d)
    for k in range(n):
        v0, v1 = -w + 2 * w * k / n + .008, -w + 2 * w * (k + 1) / n - .008
        _bloco(m, I, [p(v0, 0.0), p(v1, 0.0), p(v1, MEIO_FIO_L), p(v0, MEIO_FIO_L)], y, rng)
