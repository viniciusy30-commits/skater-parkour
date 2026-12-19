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

# paleta: pedra clara e quente sobre a cantaria cinza-azulada da muralha; dourado discreto
P_BASE = 0x6f777a
P_MEIO = 0x8a9091
P_CLARA = 0xb8b2a4
P_PALIDA = 0xd0cabb
P_SOMBRA = 0x555c60
OURO = 0xc79a48
OURO_E = 0xe6c06a
AZUL = 0x2d3a55
FERRO = 0x3a3f46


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
    """plinto em duas fiadas, sem passar pela escada nem pelas portas"""
    ang = 0.0
    passo = 2.5
    while ang < 360.0:
        a0, a1 = ang, ang + passo
        ang += passo
        meio = (a0 + a1) / 2
        if F.em_escada(meio, 2.0) or F.perto_porta_larga(meio, 9.0, 8.5): continue
        ys = [F.nivel_base(math.radians(a)) for a in (a0, meio, a1)]
        if max(ys) - min(ys) > 0.2: continue
        yb = ys[1]
        cor = _mulc(P_BASE, 0.94 + 0.12 * _h(int(a0 / passo), 1))
        F.faixa(a0, a1, yb - 0.6, yb + 1.0, -0.2, 0.40, cor, passo=passo, cor_topo=_mulc(cor, 1.1))
        F.faixa(a0, a1, yb + 1.0, yb + 1.28, -0.2, 0.30, _mulc(P_CLARA, 0.92), passo=passo)


def _cornija_media(F):
    """cornija entre térreo e andar de cima (y 9,8..10,15): faixa, cimácio e filete dourado"""
    passo = 2.5
    ang = 0.0
    while ang < 360.0:
        a0, a1 = ang, ang + passo
        ang += passo
        meio = (a0 + a1) / 2
        if -24.0 <= _ang(meio) <= 46.0: continue                       # a escada sobe junto da parede até aqui
        if _dif(meio, math.degrees(F.B.portas()[1]['th'])) < 10.5: continue   # portal de cima chega a y 16
        if any((F.chao(math.radians(a), o) or 0.0) > 3.0 for a in (a0, meio, a1) for o in (0.4, 1.5, 3.0)): continue
        k = int(a0 / passo)
        F.faixa(a0, a1, 9.70, 9.78, -0.2, 0.33, OURO, passo=passo)
        F.faixa(a0, a1, 9.78, 9.98, -0.2, 0.30, _mulc(P_CLARA, 0.96), passo=passo)
        F.faixa(a0, a1, 9.98, 10.14, -0.2, 0.40, _mulc(P_PALIDA, 0.94), passo=passo)
        # dentículos: um a cada fatia, logo sob a faixa clara
        th = math.radians(meio)
        F.caixa_c(th, -0.12, 0.12, 9.50, 9.70, -0.2, 0.28, _mulc(P_CLARA, 0.85))


def _contrafortes(F, angs):
    """pilar escalonado: 3 fiadas de blocos; cobertura inclinada; segundo lance mais fino; capa piramidal"""
    for k, ang in enumerate(angs):
        th = math.radians(ang)
        yb = F.nivel_base(th)
        base = yb - 0.6
        cor0 = 0x858a8a
        # lance inferior: v ±0,80, d até 0,98, até y = 12,6
        alt1 = 12.6
        n1 = max(3, int(round((alt1 - base) / 0.85)))
        for b in range(n1):
            ya = base + (alt1 - base) * b / n1
            yb2 = base + (alt1 - base) * (b + 1) / n1
            cor = _mulc(cor0, 0.9 + 0.2 * _h(k, b, 3))
            desl = 0.06 * (_h(k, b, 4) - 0.5)
            F.caixa_c(th, -0.80 + desl, 0.80 + desl, ya + 0.02, yb2 - 0.02, -0.2, 0.98, cor)
        # quinas claras (silhares alternados) em cada lado
        for b in range(n1):
            ya = base + (alt1 - base) * b / n1
            yb2 = base + (alt1 - base) * (b + 1) / n1
            for s in (-1, 1):
                larg = 0.34 + 0.18 * (b % 2)
                v0, v1 = (s * (0.80 - larg), s * 0.80) if s > 0 else (-0.80, -0.80 + larg)
                F.caixa_c(th, v0, v1, ya + 0.02, yb2 - 0.02, 0.96 - 0.0, 1.02, _mulc(P_CLARA, 0.88 + 0.1 * (b % 2)))
        # cobertura inclinada (lance inferior -> lance superior)
        tb = [F.P(th, v, d, alt1) for v, d in ((-0.80, -0.2), (0.80, -0.2), (0.80, 0.98), (-0.80, 0.98))]
        tt = [F.P(th, v, d, alt1 + 0.5) for v, d in ((-0.58, -0.2), (0.58, -0.2), (0.58, 0.66), (-0.58, 0.66))]
        F.solido(tb, tt, _mulc(P_CLARA, 0.95), cor_topo=_mulc(P_PALIDA, 0.9))
        F.caixa_c(th, -0.66, 0.66, alt1 + 0.5, alt1 + 0.58, -0.2, 0.74, _mulc(P_PALIDA, 0.9))
        # lance superior: v ±0,58, d até 0,66, de 13,1 a 16,0
        a2, b2 = alt1 + 0.58, 16.0
        n2 = int(round((b2 - a2) / 0.8))
        for b in range(n2):
            ya = a2 + (b2 - a2) * b / n2
            yb2 = a2 + (b2 - a2) * (b + 1) / n2
            cor = _mulc(cor0, 0.95 + 0.2 * _h(k, b, 9))
            F.caixa_c(th, -0.58, 0.58, ya + 0.02, yb2 - 0.02, -0.2, 0.66, cor)
        # capa: tronco inclinado e pirâmide baixa sob a coroa
        c0 = [F.P(th, v, d, 16.0) for v, d in ((-0.58, -0.2), (0.58, -0.2), (0.58, 0.66), (-0.58, 0.66))]
        c1 = [F.P(th, v, d, 16.45) for v, d in ((-0.42, -0.2), (0.42, -0.2), (0.42, 0.46), (-0.42, 0.46))]
        F.solido(c0, c1, _mulc(P_CLARA, 0.98), cor_topo=_mulc(P_PALIDA, 0.9))
        F.caixa_c(th, -0.50, 0.50, 16.45, 16.52, -0.2, 0.54, _mulc(P_PALIDA, 0.92))
        # filete dourado na face do lance superior (discreto)
        F.caixa_c(th, -0.02, 0.02, 13.35, 15.7, 0.66, 0.685, OURO, e=0.3)
        F.esfera(th, 0.0, 0.69, 15.85, 0.065, OURO_E, 0.45)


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


def _janela(F, ang, sill, h_reta, w=0.80, brilho=BRILHO, semente=0):
    th = math.radians(ang)
    r = 2 * w
    apice = h_reta + math.sqrt(3) * w
    # placa de fundo escura e vidro aceso (fan a partir do centro)
    contorno = [(v, y + sill) for v, y in _arco_ogival(w, h_reta)]
    F.prisma_vy(th, contorno_hull(contorno), -0.2, 0.03, 0x3a3f46)
    centro = (0.0, sill + h_reta * 0.55)
    quente = 0xffe3a6
    borda = 0xe0a14e
    seq = contorno + [contorno[0]]
    for (v0, y0), (v1, y1) in zip(seq, seq[1:]):
        a = F.P(th, centro[0], 0.07, centro[1])
        b = F.P(th, v0, 0.07, y0)
        c = F.P(th, v1, 0.07, y1)
        nrm = np.cross(np.subtract(b, a), np.subtract(c, a))
        out = np.array(F.P(th, 0, 1.0, centro[1])) - np.array(a)
        if np.dot(nrm, out) < 0: b, c = c, b
        F.m.tri3(a, b, c, (quente, borda, borda), brilho)
    # chumbo em losangos na parte reta
    esp = 0.62
    k = -int((2 * w + h_reta) / esp) - 1
    while k <= int((2 * w + h_reta) / esp) + 1:
        for s in (-1, 1):
            # y' = s*v + k*esp
            seg = _recorta(s, k * esp, -w + 0.04, w - 0.04, 0.05, h_reta - 0.02)
            if seg:
                (va, ya), (vb, yb) = seg
                dv, dy = vb - va, yb - ya
                l = math.hypot(dv, dy) or 1.0
                nv, ny = -dy / l * 0.022, dv / l * 0.022
                F.prisma_vy(th, [(va + nv, sill + ya + ny), (vb + nv, sill + yb + ny), (vb - nv, sill + yb - ny), (va - nv, sill + ya - ny)],
                            0.045, 0.085, FERRO)
        k += 1
    # travessa horizontal e montante central
    F.caixa_c(th, -w + 0.02, w - 0.02, sill + h_reta - 0.05, sill + h_reta + 0.04, 0.0, 0.11, FERRO)
    F.caixa_c(th, -0.04, 0.04, sill + 0.04, sill + apice - 0.55, 0.0, 0.12, FERRO)
    # rosácea no cabeçalho do arco: anel de 12 pedras e miolo
    cy = sill + h_reta + 0.52
    rr = 0.25
    for i in range(12):
        a0, a1 = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        pts = [((rr + 0.045) * math.cos(a0), cy + (rr + 0.045) * math.sin(a0)), ((rr + 0.045) * math.cos(a1), cy + (rr + 0.045) * math.sin(a1)),
               ((rr - 0.03) * math.cos(a1), cy + (rr - 0.03) * math.sin(a1)), ((rr - 0.03) * math.cos(a0), cy + (rr - 0.03) * math.sin(a0))]
        F.prisma_vy(th, pts, 0.045, 0.10, _mulc(P_CLARA, 1.0))
    F.esfera(th, 0.0, 0.12, cy, 0.05, OURO_E, 0.45)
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
    # fecho do arco: pedra clara e uma conta dourada
    ap = sill + apice
    F.prisma_vy(th, [(-0.13, ap + 0.04), (0.13, ap + 0.04), (0.10, ap + 0.34), (-0.10, ap + 0.34)], -0.2, 0.36, _mulc(P_PALIDA, 1.0))
    F.esfera(th, 0.0, 0.37, ap + 0.2, 0.045, OURO_E, 0.45)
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


def _janelas(F, todos):
    """uma janela no meio de cada vão entre contrafortes teóricos; duas fiadas onde o chão é baixo.
    Junto da escada (que é uma massa de pedra subindo rente à parede) só a fiada de cima, e só onde a escada ainda está baixa."""
    ordem = sorted(todos)
    ps = F.B.portas()
    for k, (a, b) in enumerate(zip(ordem, ordem[1:] + [ordem[0] + 360.0])):
        meio = ((a + b) / 2) % 360.0
        if _dif(meio, math.degrees(ps[0]['th'])) < 19.0 or _dif(meio, math.degrees(ps[1]['th'])) < 20.0: continue
        t = _ang(meio)
        if -30.0 < t < 44.0: continue                     # escada alta demais
        yb = F.nivel_base(math.radians(meio))
        if yb < 3.0 and not (-30.0 < t < 96.0):
            _janela(F, meio, 3.5, 3.1, 0.78, semente=k)
        _janela(F, meio, 11.7, 2.3, 0.78, semente=k + 50)


def _rosacea(F, ang, yc, R):
    """rosácea acima da porta de baixo: vidro aceso em leque, 12 raios de pedra, anel interno com contas douradas,
    moldura de aduelas e capialço"""
    th = math.radians(ang)
    N = 24
    def pv(r, a): return (r * math.cos(a), yc + r * math.sin(a))
    # fundo escuro (polígono convexo) e vidro em leque com gradiente do centro para a borda
    F.prisma_vy(th, [pv(R - 0.02, 2 * math.pi * i / N) for i in range(N)], -0.2, 0.03, 0x3a3f46)
    for i in range(N):
        a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        c0 = F.P(th, 0.0, 0.07, yc)
        b = F.P(th, pv(R - 0.02, a0)[0], 0.07, pv(R - 0.02, a0)[1])
        c = F.P(th, pv(R - 0.02, a1)[0], 0.07, pv(R - 0.02, a1)[1])
        nrm = np.cross(np.subtract(b, c0), np.subtract(c, c0))
        if np.dot(nrm, np.array(F.P(th, 0, 1.0, yc)) - np.array(c0)) < 0: b, c = c, b
        borda = (0xe0a14e, 0xd49440)[i % 2]
        F.m.tri3(c0, b, c, (0xffe8b8, borda, borda), BRILHO)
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
    """friso, cornija de modilhões e capa; ameias sobre o beiral"""
    passo = 2.4
    ang = 0.0
    while ang < 360.0:
        a0, a1 = ang, ang + passo
        ang += passo
        meio = (a0 + a1) / 2
        k = int(a0 / passo)
        if -24.0 <= _ang(meio) <= 14.0: continue                         # chegada da escada ao topo
        # a portada de cima chega perto da coroa: deixa um respiro
        pcima = F.B.portas()[1]
        if _dif(meio, math.degrees(pcima['th'])) < 9.5: continue
        th = math.radians(meio)
        F.faixa(a0, a1, 16.30, 16.42, -0.2, 0.28, _mulc(P_CLARA, 0.92), passo=passo)       # cordão
        F.faixa(a0, a1, 16.42, 16.86, -0.2, 0.17, _mulc(P_PALIDA, 0.9), passo=passo)       # friso
        F.faixa(a0, a1, 16.60, 16.67, 0.17, 0.19, OURO, e=0.3, passo=passo)                 # filete dourado
        F.faixa(a0, a1, 17.50, 17.70, -0.2, 0.72, _mulc(P_PALIDA, 0.95), passo=passo)      # capa
        # modilhão em três degraus
        F.caixa_c(th, -0.19, 0.19, 17.30, 17.50, -0.2, 0.60, _mulc(P_CLARA, 0.88))
        F.caixa_c(th, -0.16, 0.16, 17.08, 17.30, -0.2, 0.42, _mulc(P_CLARA, 0.82))
        F.caixa_c(th, -0.13, 0.13, 16.86, 17.08, -0.2, 0.26, _mulc(P_CLARA, 0.76))
        # losango dourado no friso, de dois em dois
        if k % 2 == 0:
            F.prisma_vy(th, [(0.0, 16.64 - 0.15), (0.15, 16.64), (0.0, 16.64 + 0.15), (-0.15, 16.64)], 0.17, 0.205, OURO, e=0.3)


def _ameias(F):
    """merlões baixos sobre o beiral de cantaria (por fora da cerca), com pausa na saída da escada e na boca da cachoeira"""
    IN = F.IN
    try:
        _, rb, cb, sb = IN._queda()
        casc = (CX + cb * rb, CZ + sb * rb)
    except Exception:
        casc = None
    passo = 1.0                                 # metros de arco por merlão+vão
    ang = 0.0
    i = 0
    while ang < 360.0:
        th = math.radians(ang)
        r = F.RO(th)
        da = math.degrees(passo / r)
        meio = ang + da / 2
        ang += da
        i += 1
        if -14.0 <= _ang(meio) <= 8.0: continue
        pt = F.pt(math.radians(meio), 0.0)
        if casc and math.hypot(pt[0] - casc[0], pt[1] - casc[1]) < IN.CASC_BOCA_MEIA + 1.0: continue
        thm = math.radians(meio)
        F.caixa_c(thm, -0.30, 0.30, TOPO - 0.05, TOPO + 0.62, 0.06, 0.37, _mulc(P_CLARA, 0.9 + 0.12 * _h(i, 5)), cor_topo=_mulc(P_PALIDA, 0.95))
        F.caixa_c(thm, -0.33, 0.33, TOPO + 0.62, TOPO + 0.70, 0.04, 0.39, _mulc(P_PALIDA, 0.92))


def _portas(F):
    """lanternas e estandartes em volta das duas portas (azul-marinho e dourado, como o friso dos portais)"""
    for pi, p in enumerate(F.B.portas()):
        th = p['th']
        w = p['meia']
        sw = w + 0.95
        y0 = p['y0']
        h = p['alt']
        for s in (-1, 1):
            # lanterna: console de ferro, caixa de vidro quente e tampa dourada
            v = s * (sw + 0.95)
            ya = y0 + (h * 0.62)
            F.caixa_c(th, v - 0.04, v + 0.04, ya - 0.05, ya + 0.04, -0.15, 0.42, FERRO)
            F.caixa_c(th, v - 0.07, v + 0.07, ya - 0.34, ya - 0.22, 0.30, 0.50, FERRO)
            F.caixa_c(th, v - 0.12, v + 0.12, ya - 0.22, ya + 0.20, 0.27, 0.53, 0xffd88a, e=BRILHO)
            for q in (-1, 1):
                F.caixa_c(th, v + q * 0.12 - 0.015, v + q * 0.12 + 0.015, ya - 0.22, ya + 0.20, 0.26, 0.54, FERRO)
            F.prisma_vy(th, [(v - 0.16, ya + 0.20), (v + 0.16, ya + 0.20), (v + 0.05, ya + 0.34), (v - 0.05, ya + 0.34)], 0.24, 0.56, OURO, e=0.3)
            F.esfera(th, v, 0.40, ya + 0.40, 0.04, OURO_E, 0.45)
            # estandarte: barra, tecido azul com orla dourada, rabo de andorinha e losango no centro
            vb = s * (sw + 2.05)
            topo = y0 + h + 0.6
            comp = 2.7 if pi == 0 else 2.4
            F.caixa_c(th, vb - 0.50, vb + 0.50, topo, topo + 0.08, 0.08, 0.20, OURO, e=0.3)
            for q in (-1, 1): F.esfera(th, vb + q * 0.52, 0.14, topo + 0.04, 0.05, OURO_E, 0.45)
            F.prisma_vy(th, [(vb - 0.42, topo), (vb + 0.42, topo), (vb + 0.42, topo - comp), (vb, topo - comp + 0.42), (vb - 0.42, topo - comp)], 0.03, 0.075, AZUL, e=PEDRA)
            F.prisma_vy(th, [(vb - 0.36, topo - 0.10), (vb + 0.36, topo - 0.10), (vb + 0.36, topo - 0.15), (vb - 0.36, topo - 0.15)], 0.075, 0.095, OURO, e=0.3)
            F.prisma_vy(th, [(vb, topo - comp * 0.5 - 0.22), (vb + 0.18, topo - comp * 0.5), (vb, topo - comp * 0.5 + 0.22), (vb - 0.18, topo - comp * 0.5)], 0.075, 0.10, OURO, e=0.3)


# ===================================================================== entrada
def construir(m, IN, BIB):
    F = Fachada(m, IN, BIB)
    n0 = len(m.v)
    # contrafortes: 20 em volta; tira os que caem na escada ou em frente às portas
    N = 20
    off = 3.0
    angs = []
    for k in range(N):
        a = off + 360.0 * k / N
        if F.em_escada(a, 4.0): continue
        if F.perto_porta_larga(a, 14.5, 12.5): continue
        angs.append(a % 360.0)
    # vãos: precisamos dos ângulos de TODOS os contrafortes teóricos para posicionar as janelas entre eles
    todos = [(off + 360.0 * k / N) % 360.0 for k in range(N)]
    _embasamento(F)
    _cornija_media(F)
    _contrafortes(F, angs)
    # janelas só nos vãos cujos DOIS contrafortes vizinhos existem ou que estão longe da escada/portas
    _janelas(F, todos)
    _rosacea(F, math.degrees(BIB.portas()[0]['th']), 13.0, 1.45)
    _coroa(F)
    _ameias(F)
    _portas(F)
    print('biblioteca fachada: contrafortes', len(angs), '| triângulos', (len(m.v) - n0) // 3)
