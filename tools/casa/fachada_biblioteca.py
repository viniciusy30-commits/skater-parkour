# -*- coding: utf-8 -*-
"""Fachada externa da biblioteca (v169): a torre redonda deixa de ser um paredão liso.

Tudo em tons de pedra, com dourado só em filetes e losangos. Peças, de baixo para cima:
  * embasamento (plinto) em volta de toda a torre;
  * cornija intermediária separando o térreo do andar de cima;
  * contrafortes escalonados, com cobertura inclinada, que sobem até a coroa;
  * janelas em arco ogival (duas fiadas) com vidro aceso, chumbo em losangos, rosácea, ombreiras,
    aduelas, moldura externa e peitoril;
  * friso com losangos dourados, cornija de modilhões e capa sob o beiral do topo;
  * ameias (merlões) sobre o beiral do platô;
  * lanternas e estandartes azul-marinho com franja dourada ao lado das duas portas.

Só malha visual: nenhuma colisão nova. As peças ficam a partir de 20 cm DENTRO da parede (o contorno real
fica até 5 cm para dentro do raio analítico) e saltam para fora dela; nada é coplanar com a cantaria.
"""
import math
import numpy as np

CX, CZ = 44.0, 17.0
TOPO = 18.0                     # topo da parede do nível 2 (o beiral de cantaria fica aqui)
PEDRA = 0.11                    # canal de textura de pedra (igual ao resto da biblioteca)
BRILHO = 0.8                    # canal de brilho: vidro das janelas e lanternas
VIDRO_ALPHA = 0.273             # código exclusivo da biblioteca para o passe alfa, sem misturar os outros vidros
N_BAYS = 20                     # grade única compartilhada com as estantes internas
BAY_OFF = 3.0
BAY_STEP = 360.0 / N_BAYS

# paleta curta: base ardósia, cantaria clara, metal escuro e um único acento
P_BASE = 0x59666c
P_MEIO = 0x818b8d
P_CLARA = 0xc5beae
P_PALIDA = 0xe2dccd
P_SOMBRA = 0x49545a
OURO = 0xc79a48
OURO_E = 0xe6c06a
AZUL = 0x2d3a55
FERRO = 0x34414a


def _mulc(c, f):
    return (min(255, int((c >> 16 & 255) * f)) << 16) | (min(255, int((c >> 8 & 255) * f)) << 8) | min(255, int((c & 255) * f))


def _h(i, j=0, k=0):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _ang(a):
    return (a + 180.0) % 360.0 - 180.0


def _dif(a, b):
    return abs(_ang(a - b))


class Fachada:
    def __init__(self, m, IN, BIB):
        self.m, self.IN, self.B = m, IN, BIB
        self.ESP = BIB.ESP

    # ------------------------------------------------------------ geometria base
    def RO(self, th):
        return self.B.R(th) + self.ESP

    def normal(self, th):
        e = 1e-3
        p0, p1 = self.pt(th - e, 0.0), self.pt(th + e, 0.0)
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        l = math.hypot(tx, tz) or 1.0
        return (tz / l, -tx / l)                      # exterior

    def pt(self, th, d):
        """ponto (x, z) à distância d da face de fora, na direção do normal, no ângulo th (rad)"""
        r = self.RO(th)
        x, z = CX + r * math.cos(th), CZ + r * math.sin(th)
        if d == 0.0 and False: return (x, z)
        e = 1e-3
        a = (CX + self.RO(th - e) * math.cos(th - e), CZ + self.RO(th - e) * math.sin(th - e))
        b = (CX + self.RO(th + e) * math.cos(th + e), CZ + self.RO(th + e) * math.sin(th + e))
        tx, tz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, tz) or 1.0
        return (x + tz / l * d, z - tx / l * d)

    def P(self, th0, v, d, y):
        """ponto 3D: ângulo central th0 (rad), lateral v em metros ao longo da parede, d para fora, altura y"""
        th = th0 + v / self.RO(th0)
        x, z = self.pt(th, d)
        return (x, y, z)

    def chao(self, th, o=0.5):
        c = self.IN.chao_y(CX + (self.RO(th) + o) * math.cos(th), CZ + (self.RO(th) + o) * math.sin(th))
        return None if c is None else float(c)

    def nivel_base(self, th):
        """altura em que a peça começa: chão do lado de fora (a água e a cratera valem -0,5)"""
        c = self.chao(th, 0.5)
        return -0.5 if c is None or c < -0.5 else c

    # ------------------------------------------------------------ sólidos
    def solido(self, base, topo, cor, e=PEDRA, cor_topo=None, tampa=True):
        """prisma/tronco convexo: base e topo = listas de pontos 3D correspondentes (mesmo número)"""
        m = self.m
        n = len(base)
        todos = np.array(base + topo, dtype=float)
        c = todos.mean(0)

        def Q(a, b, cc, d, col):
            nrm = np.cross(np.subtract(b, a), np.subtract(cc, a))
            ctr = (np.array(a) + np.array(b) + np.array(cc) + np.array(d)) / 4
            if np.dot(nrm, ctr - c) < 0: a, b, cc, d = d, cc, b, a
            m.quad(a, b, cc, d, col, e)

        def T(a, b, cc, col):
            nrm = np.cross(np.subtract(b, a), np.subtract(cc, a))
            ctr = (np.array(a) + np.array(b) + np.array(cc)) / 3
            if np.dot(nrm, ctr - c) < 0: b, cc = cc, b
            m.tri(a, b, cc, col, e)

        for i in range(n):
            j = (i + 1) % n
            Q(base[i], base[j], topo[j], topo[i], _mulc(cor, 0.82 + 0.07 * (i % 3)))
        if tampa:
            for k in range(1, n - 1):
                T(topo[0], topo[k], topo[k + 1], cor_topo or _mulc(cor, 1.12))
                T(base[0], base[k], base[k + 1], _mulc(cor, 0.7))

    def caixa_c(self, th0, v0, v1, y0, y1, d0, d1, cor, e=PEDRA, cor_topo=None):
        """caixa que acompanha a curva: cantos medidos pela parede"""
        b = [self.P(th0, v0, d0, y0), self.P(th0, v1, d0, y0), self.P(th0, v1, d1, y0), self.P(th0, v0, d1, y0)]
        t = [(p[0], y1, p[2]) for p in b]
        self.solido(b, t, cor, e, cor_topo)

    def faixa(self, a0, a1, y0, y1, d0, d1, cor, e=PEDRA, passo=2.5, cor_topo=None):
        """anel parcial entre os ângulos a0..a1 (graus), em fatias de `passo` graus, com 0,05 graus de sobreposição"""
        n = max(1, int(math.ceil(abs(a1 - a0) / passo)))
        for i in range(n):
            t0 = math.radians(a0 + (a1 - a0) * i / n - 0.04)
            t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n + 0.04)
            b = [(self.pt(t, d)[0], y0, self.pt(t, d)[1]) for t, d in ((t0, d0), (t1, d0), (t1, d1), (t0, d1))]
            t_ = [(p[0], y1, p[2]) for p in b]
            self.solido(b, t_, cor, e, cor_topo)

    def prisma_vy(self, th0, pts, d0, d1, cor, e=PEDRA, cor_topo=None):
        """polígono convexo no plano (v, y) extrudado de d0 a d1 (acompanha a curva em cada vértice)"""
        b = [self.P(th0, v, d0, y) for v, y in pts]
        t = [self.P(th0, v, d1, y) for v, y in pts]
        self.solido(b, t, cor, e, cor_topo)

    def esfera(self, th0, v, d, y, r, cor, e):
        p = self.P(th0, v, d, y)
        self.m.bola(p[0], p[1], p[2], r, cor, e, 8, 5)

    # ------------------------------------------------------------ zonas proibidas
    def em_escada(self, ang, folga=0.0):
        return -16.0 - folga <= _ang(ang) <= 100.0 + folga

    def perto_porta(self, ang, folga):
        return any(_dif(ang, math.degrees(p['th'])) < folga for p in self.B.portas())

    def perto_porta_larga(self, ang, f1, f2):
        ps = self.B.portas()
        return _dif(ang, math.degrees(ps[0]['th'])) < f1 or _dif(ang, math.degrees(ps[1]['th'])) < f2


# ===================================================================== peças
def _embasamento(F):
    """plinto uniforme que ancora a torre sem invadir escada ou entradas"""
    passo = 3.0
    for k in range(int(360 / passo)):
        a0, a1 = k * passo, (k + 1) * passo
        meio = (a0 + a1) * 0.5
        if F.em_escada(meio, 2.0) or F.perto_porta_larga(meio, 10.0, 10.0): continue
        th = math.radians(meio)
        yb = F.nivel_base(th)
        F.faixa(a0, a1, yb - 0.18, yb + 0.72, -0.18, 0.48, P_BASE, passo=passo, cor_topo=P_MEIO)
        F.faixa(a0, a1, yb + 0.72, yb + 0.88, -0.16, 0.42, P_CLARA, passo=passo)


def _cornija_media(F):
    """faixa horizontal contínua e nivelada entre os dois pavimentos"""
    passo = 3.0
    for k in range(int(360 / passo)):
        a0, a1 = k * passo, (k + 1) * passo
        meio = (a0 + a1) * 0.5
        if F.em_escada(meio, 3.0) or F.perto_porta_larga(meio, 8.0, 11.0): continue
        F.faixa(a0, a1, 9.30, 9.52, -0.18, 0.52, P_CLARA, passo=passo)
        F.faixa(a0, a1, 9.52, 9.60, 0.43, 0.50, OURO, e=0.3, passo=passo)


def _contrafortes(F, angs):
    """pilastras limpas e verticais, centradas nos mesmos eixos dos módulos internos"""
    for k, ang in enumerate(angs):
        th = math.radians(ang)
        base = F.nivel_base(th)
        if base >= TOPO - 1.0: continue
        F.caixa_c(th, -0.38, 0.38, base - 0.08, TOPO - 0.10, -0.18, 0.56, P_MEIO)
        F.caixa_c(th, -0.52, 0.52, base - 0.08, base + 0.34, -0.20, 0.66, P_BASE)
        for y in (9.18, 16.28):
            F.caixa_c(th, -0.50, 0.50, y, y + 0.22, -0.20, 0.70, P_CLARA)
        F.caixa_c(th, -0.045, 0.045, max(base + 0.5, 0.9), 16.25, 0.56, 0.61, OURO, e=0.3)


def _arco_ogival(w, h_reta, n=9):
    """pontos (v, y) do contorno de um arco ogival equilátero de meia-largura w: da base esquerda, pelo vértice, à direita.
    Arcos de raio 2w centrados no ponto de partida oposto."""
    y0 = 0.0
    pts = [(-w, y0), (-w, y0 + h_reta)]
    r = 2 * w
    # arco esquerdo: centro em (+w, h_reta), do ângulo 180° ao ângulo 120°
    for i in range(1, n + 1):
        a = math.pi - (math.pi / 3) * i / n
        pts.append((w + r * math.cos(a), h_reta + r * math.sin(a)))
    # arco direito: centro em (-w, h_reta), do ângulo 60° ao ângulo 0°
    for i in range(1, n):
        a = math.pi / 3 - (math.pi / 3) * i / n
        pts.append((-w + r * math.cos(a), h_reta + r * math.sin(a)))
    pts += [(w, y0 + h_reta), (w, y0)]
    return pts


def especificacoes_janelas(F, todos=None):
    """planta única das aberturas, reutilizada no exterior, na casca interna e no vidro"""
    if todos is None:
        todos = [(BAY_OFF + BAY_STEP * k) % 360.0 for k in range(N_BAYS)]
    ordem = sorted(todos)
    ps = F.B.portas()
    specs = []
    for k, (a, b) in enumerate(zip(ordem, ordem[1:] + [ordem[0] + 360.0])):
        meio = ((a + b) / 2) % 360.0
        if _dif(meio, math.degrees(ps[0]['th'])) < 19.0 or _dif(meio, math.degrees(ps[1]['th'])) < 20.0: continue
        t = _ang(meio)
        yb = F.nivel_base(math.radians(meio))
        # A fiada baixa respeita terreno e escada; a alta mantém a cadência mesmo acima dela.
        if yb < 3.0 and not F.em_escada(meio, 5.0):
            specs.append(dict(kind='ogival', th=math.radians(meio), sill=3.5, h_reta=3.1, w=0.90, seed=k))
        specs.append(dict(kind='ogival', th=math.radians(meio), sill=11.7, h_reta=2.3, w=0.90, seed=k + 50))
    # rosácea central da entrada: também é um vão real, não uma placa sobre a parede.
    specs.append(dict(kind='circular', th=ps[0]['th'], cy=13.0, r=1.45, sill=11.55, seed=900))
    return specs


def largura_abertura(spec, y):
    """meia-largura do vão na altura y; zero fora do contorno ogival/circular"""
    if spec['kind'] == 'circular':
        dy = y - spec['cy']
        return math.sqrt(max(0.0, spec['r'] * spec['r'] - dy * dy)) if abs(dy) < spec['r'] else 0.0
    dy = y - spec['sill']
    h, w = spec['h_reta'], spec['w']
    if dy < 0.0 or dy > h + math.sqrt(3.0) * w: return 0.0
    if dy <= h: return w
    return max(0.0, w - math.sqrt(max(0.0, 4.0 * w * w - (dy - h) ** 2)))


def _janela(F, spec, vidro):
    th = spec['th']
    sill, h_reta, w = spec['sill'], spec['h_reta'], spec['w']
    r = 2 * w
    apice = h_reta + math.sqrt(3) * w
    # Sem placa atrás: o vidro fica na camada alfa e revela o interior/exterior.
    contorno = [(v, y + sill) for v, y in _arco_ogival(w, h_reta)]
    centro = (0.0, sill + h_reta * 0.55)
    quente = 0x9fd9e5
    borda = 0x6daebe
    seq = contorno + [contorno[0]]
    for (v0, y0), (v1, y1) in zip(seq, seq[1:]):
        a = F.P(th, centro[0], 0.07, centro[1])
        b = F.P(th, v0, 0.07, y0)
        c = F.P(th, v1, 0.07, y1)
        nrm = np.cross(np.subtract(b, a), np.subtract(c, a))
        out = np.array(F.P(th, 0, 1.0, centro[1])) - np.array(a)
        if np.dot(nrm, out) < 0: b, c = c, b
        vidro.tri3(a, b, c, (quente, borda, borda), VIDRO_ALPHA)
    # Grade mínima de montantes: deixa o vidro legível e ainda transparente.
    F.caixa_c(th, -0.045, 0.045, sill + 0.04, sill + apice - 0.10, 0.0, 0.12, FERRO)
    F.caixa_c(th, -w + 0.02, w - 0.02, sill + h_reta - 0.05, sill + h_reta + 0.04, 0.0, 0.12, FERRO)
    # ombreiras (jambas)
    F.caixa_c(th, -w - 0.26, -w - 0.02, sill - 0.02, sill + h_reta, -0.2, 0.30, _mulc(P_CLARA, 0.95))
    F.caixa_c(th, w + 0.02, w + 0.26, sill - 0.02, sill + h_reta, -0.2, 0.30, _mulc(P_CLARA, 0.95))
    # aduelas do arco (moldura) e capialço externo
    n = 9
    for lado in (0, 1):
        for i in range(n):
            a0 = math.pi - (math.pi / 3) * i / n
            a1 = math.pi - (math.pi / 3) * (i + 1) / n
            def pto(a, rad):
                v = (w + rad * math.cos(a)) if lado == 0 else -(w + rad * math.cos(a))
                return (v, sill + h_reta + rad * math.sin(a))
            qd = [pto(a0, r + 0.02), pto(a1, r + 0.02), pto(a1, r + 0.28), pto(a0, r + 0.28)]
            F.prisma_vy(th, qd, -0.2, 0.30, (P_CLARA, _mulc(P_PALIDA, 0.92))[(i + lado) % 2])
            qh = [pto(a0, r + 0.28), pto(a1, r + 0.28), pto(a1, r + 0.40), pto(a0, r + 0.40)]
            F.prisma_vy(th, qh, -0.2, 0.18, _mulc(P_PALIDA, 0.88))
    # fecho central do arco
    ap = sill + apice
    F.prisma_vy(th, [(-0.12, ap + 0.03), (0.12, ap + 0.03), (0.09, ap + 0.28), (-0.09, ap + 0.28)], -0.2, 0.36, P_PALIDA)
    # peitoril com dois cachorros
    F.caixa_c(th, -w - 0.40, w + 0.40, sill - 0.20, sill - 0.04, -0.2, 0.50, _mulc(P_CLARA, 0.9), cor_topo=_mulc(P_PALIDA, 0.95))
    for s in (-1, 1):
        F.caixa_c(th, s * (w + 0.12) - 0.10, s * (w + 0.12) + 0.10, sill - 0.52, sill - 0.20, -0.2, 0.40, _mulc(P_MEIO, 1.0))
        F.caixa_c(th, s * (w + 0.12) - 0.07, s * (w + 0.12) + 0.07, sill - 0.78, sill - 0.52, -0.2, 0.26, _mulc(P_MEIO, 0.92))


def _recorta(s, c, va, vb, ya, yb):
    """segmento da reta y = s*v + c dentro do retângulo [va,vb] x [ya,yb]; None se vazio"""
    ts = []
    lo, hi = va, vb
    # em v: restringe com y
    if s != 0:
        v1, v2 = (ya - c) / s, (yb - c) / s
        lo, hi = max(lo, min(v1, v2)), min(hi, max(v1, v2))
    if hi - lo < 0.06: return None
    return ((lo, s * lo + c), (hi, s * hi + c))


def contorno_hull(pts):
    """envoltória convexa (o arco ogival é convexo), em ordem anti-horária"""
    P = sorted(set((round(a, 6), round(b, 6)) for a, b in pts))
    if len(P) <= 2: return P

    def cruz(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    low = []
    for p in P:
        while len(low) >= 2 and cruz(low[-2], low[-1], p) <= 0: low.pop()
        low.append(p)
    up = []
    for p in reversed(P):
        while len(up) >= 2 and cruz(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return low[:-1] + up[:-1]


def _janelas(F, todos, vidro, specs=None):
    """janelas centradas nos vãos, com a mesma planta usada para cortar as paredes"""
    for spec in specs if specs is not None else especificacoes_janelas(F, todos):
        if spec['kind'] == 'ogival': _janela(F, spec, vidro)


def _rosacea(F, ang, yc, R, vidro):
    """rosácea acima da porta de baixo: vidro aceso em leque, 12 raios de pedra, anel interno com contas douradas,
    moldura de aduelas e capialço"""
    th = math.radians(ang)
    N = 24
    def pv(r, a): return (r * math.cos(a), yc + r * math.sin(a))
    # O leque colorido também é vidro; o fundo escuro foi removido para não tapar a vista.
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        c0 = F.P(th, 0.0, 0.07, yc)
        b = F.P(th, pv(R - 0.02, a0)[0], 0.07, pv(R - 0.02, a0)[1])
        c = F.P(th, pv(R - 0.02, a1)[0], 0.07, pv(R - 0.02, a1)[1])
        nrm = np.cross(np.subtract(b, c0), np.subtract(c, c0))
        if np.dot(nrm, np.array(F.P(th, 0, 1.0, yc)) - np.array(c0)) < 0: b, c = c, b
        borda = (0x8ecad8, 0x5f9fb0)[i % 2]
        vidro.tri3(c0, b, c, (0xc1e8ec, borda, borda), VIDRO_ALPHA)
    # raios de pedra
    for i in range(12):
        a = 2 * math.pi * i / 12 + math.pi / 12
        dv, dy = math.cos(a), math.sin(a)
        nv, ny = -dy * 0.045, dv * 0.045
        r0, r1 = 0.50, R - 0.12
        F.prisma_vy(th, [(dv * r0 + nv, yc + dy * r0 + ny), (dv * r1 + nv, yc + dy * r1 + ny), (dv * r1 - nv, yc + dy * r1 - ny), (dv * r0 - nv, yc + dy * r0 - ny)],
                    0.045, 0.12, _mulc(P_CLARA, 1.0))
        F.esfera(th, dv * (R - 0.26) * 1.0, 0.13, yc + dy * (R - 0.26), 0.05, _mulc(P_PALIDA, 1.0), PEDRA)
    # anel interno com 12 contas douradas e miolo
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        F.prisma_vy(th, [pv(0.58, a0), pv(0.58, a1), pv(0.46, a1), pv(0.46, a0)], 0.045, 0.14, _mulc(P_CLARA, 1.0))
    for i in range(12):
        a = 2 * math.pi * i / 12
        F.esfera(th, 0.52 * math.cos(a), 0.17, yc + 0.52 * math.sin(a), 0.035, OURO_E, 0.45)
    F.esfera(th, 0.0, 0.16, yc, 0.15, OURO_E, 0.5)
    # moldura: aduelas alternadas e capialço
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N + 0.004, 2 * math.pi * (i + 1) / N - 0.004
        F.prisma_vy(th, [pv(R - 0.01, a0), pv(R - 0.01, a1), pv(R + 0.30, a1), pv(R + 0.30, a0)], -0.2, 0.30, (P_CLARA, _mulc(P_PALIDA, 0.92))[i % 2])
        F.prisma_vy(th, [pv(R + 0.30, a0), pv(R + 0.30, a1), pv(R + 0.43, a1), pv(R + 0.43, a0)], -0.2, 0.18, _mulc(P_PALIDA, 0.88))
    for i in range(0, N, 2):
        a = 2 * math.pi * i / N
        F.esfera(th, (R + 0.37) * math.cos(a), 0.20, yc + (R + 0.37) * math.sin(a), 0.04, OURO_E, 0.45)


def _coroa(F):
    """coroamento em três linhas niveladas e acento repetido em cada módulo"""
    passo = 3.0
    for k in range(int(360 / passo)):
        a0, a1 = k * passo, (k + 1) * passo
        meio = (a0 + a1) * 0.5
        if F.em_escada(meio, 3.0) or F.perto_porta_larga(meio, 6.0, 10.0): continue
        F.faixa(a0, a1, 16.45, 16.62, -0.18, 0.38, P_CLARA, passo=passo)
        F.faixa(a0, a1, 16.62, 16.72, 0.36, 0.42, OURO, e=0.3, passo=passo)
        F.faixa(a0, a1, 17.42, 17.68, -0.18, 0.62, P_PALIDA, passo=passo)
    for k in range(N_BAYS):
        ang = (BAY_OFF + BAY_STEP * k) % 360.0
        if F.em_escada(ang, 4.0) or F.perto_porta_larga(ang, 8.0, 9.0): continue
        th = math.radians(ang)
        F.caixa_c(th, -0.22, 0.22, 16.92, 17.42, -0.14, 0.48, P_MEIO)


def _ameias(F):
    """merlões baixos, alinhados com as pilastras da fachada"""
    IN = F.IN
    try:
        _, rb, cb, sb = IN._queda()
        casc = (CX + cb * rb, CZ + sb * rb)
    except Exception:
        casc = None
    for k in range(N_BAYS):
        ang = (BAY_OFF + BAY_STEP * k) % 360.0
        th = math.radians(ang)
        if F.em_escada(ang, 4.0) or F.perto_porta_larga(ang, 8.0, 9.0): continue
        pt = F.pt(th, 0.0)
        if casc and math.hypot(pt[0] - casc[0], pt[1] - casc[1]) < IN.CASC_BOCA_MEIA + 1.0: continue
        F.caixa_c(th, -0.28, 0.28, TOPO - 0.02, TOPO + 0.52, 0.04, 0.42, P_CLARA)
        F.caixa_c(th, -0.32, 0.32, TOPO + 0.52, TOPO + 0.60, 0.02, 0.44, P_PALIDA)


def _portas(F):
    """pares de lanternas e emblema central: mesmos offsets nos dois portais"""
    for p in F.B.portas():
        th = p['th']
        w = p['meia']
        y0 = p['y0']
        h = p['alt']
        for s in (-1, 1):
            v = s * (w + 0.82)
            ya = y0 + h * 0.64
            F.caixa_c(th, v - 0.15, v + 0.15, ya - 0.20, ya + 0.20, 0.24, 0.52, FERRO)
            F.caixa_c(th, v - 0.10, v + 0.10, ya - 0.15, ya + 0.15, 0.52, 0.63, 0xffd88a, e=BRILHO)
            F.caixa_c(th, v - 0.18, v + 0.18, ya + 0.20, ya + 0.28, 0.22, 0.61, OURO, e=0.3)
        topo = y0 + h + 0.28
        F.prisma_vy(th, [(-0.22, topo), (0.0, topo + 0.22), (0.22, topo), (0.0, topo - 0.22)], 0.25, 0.40, OURO, e=0.3)


# ===================================================================== entrada
def construir(m, IN, BIB, vidro=None, specs=None):
    F = Fachada(m, IN, BIB)
    vidro = vidro or m
    n0 = len(m.v)
    angs = []
    for k in range(N_BAYS):
        a = BAY_OFF + BAY_STEP * k
        if F.em_escada(a, 4.0): continue
        if F.perto_porta_larga(a, 14.5, 12.5): continue
        angs.append(a % 360.0)
    # Todos os detalhes usam o mesmo passo e o mesmo deslocamento da grade.
    todos = [(BAY_OFF + BAY_STEP * k) % 360.0 for k in range(N_BAYS)]
    _embasamento(F)
    _cornija_media(F)
    _contrafortes(F, angs)
    specs = specs if specs is not None else especificacoes_janelas(F, todos)
    _janelas(F, todos, vidro, specs)
    _rosacea(F, math.degrees(BIB.portas()[0]['th']), 13.0, 1.45, vidro)
    _coroa(F)
    _ameias(F)
    _portas(F)
    print('biblioteca fachada: contrafortes', len(angs), '| triângulos', (len(m.v) - n0) // 3)
