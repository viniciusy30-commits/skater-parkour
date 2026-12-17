# -*- coding: utf-8 -*-
"""Visual de cidade de pedra (v131): muralhas entalhadas, cornijas, beiral de cantaria e rosáceas no piso."""
import math
import numpy as np
import ilha_nova as I_

PI = math.pi
# tons (o shader multiplica a textura de pedra por estas cores)
PISO = (0x969b9a, 0x999e9d, 0x929796, 0x9ca09f)      # Fortaleza cinza: piso externo, variação baixa
CORPO = (0x6d7378, 0x70767b, 0x697075)              # paredes exteriores em pedra cinza fosca
RODAPE, PILAR, CORNIJA = 0x626b70, 0x6d7378, 0x838989
FRISO, ENTALHE, NICHO, MOLDURA, OURO = 0x626b70, 0x777d81, 0x626b70, 0x838989, 0x747b80


class Parede:
    """coordenadas (s ao longo do contorno, d para fora, y) sobre um trecho de muralha"""
    def __init__(self, m, P, N, idx):
        n = len(P)
        cols = idx + [(idx[-1] + 1) % n]
        self.m = m; self.P = P[cols]; self.N = N[cols]
        self.S = np.concatenate([[0], np.cumsum(np.hypot(*(self.P[1:] - self.P[:-1]).T))])
        self.L = float(self.S[-1])

    def pt(self, s, d, y):
        x = np.interp(s, self.S, self.P[:, 0]); z = np.interp(s, self.S, self.P[:, 1])
        nx = np.interp(s, self.S, self.N[:, 0]); nz = np.interp(s, self.S, self.N[:, 1])
        l = math.hypot(nx, nz) or 1
        return (float(x + nx / l * d), float(y), float(z + nz / l * d))

    def q(self, a, b, c, d, cor):
        """quad por 4 pontos (s, d, y)"""

        self.m.quad(self.pt(*a), self.pt(*b), self.pt(*c), self.pt(*d), cor, I_.CORTICA)

    def cortes(self, a, b):
        return [a] + [float(v) for v in self.S if a + 0.05 < v < b - 0.05] + [b]

    def perfil(self, pf, a, b, cores):
        """varre o perfil [(d, y)] de s=a até s=b e fecha as pontas"""
        xs = self.cortes(a, b)
        for s0, s1 in zip(xs, xs[1:]):
            for (d0, y0), (d1, y1), c in zip(pf, pf[1:], cores):
                self.q((s0, d0, y0), (s1, d0, y0), (s1, d1, y1), (s0, d1, y1), c)
        for s in (a, b):
            for (d0, y0), (d1, y1) in zip(pf, pf[1:]):
                self.q((s, 0, y0), (s, d0, y0), (s, d1, y1), (s, 0, y1), I_.mulc(cores[0], 0.82))

    def bloco(self, s0, s1, y0, y1, d, cor, ch=0.05):
        """pedra saliente com chanfro"""
        a, b, c, e = (s0, 0, y0), (s1, 0, y0), (s1, 0, y1), (s0, 0, y1)
        f = [(s0 + ch, d, y0 + ch), (s1 - ch, d, y0 + ch), (s1 - ch, d, y1 - ch), (s0 + ch, d, y1 - ch)]
        self.q(*f, cor)
        for u, v, x, w, luz in ((a, b, f[1], f[0], 0.66), (b, c, f[2], f[1], 0.86), (c, e, f[3], f[2], 1.12), (e, a, f[0], f[3], 0.78)):
            self.q(u, v, x, w, I_.mulc(cor, luz))

    def disco(self, s, y, r, d, cor, lados=16, ponta=1.0):
        pts = []
        for i in range(lados):
            a = i * 2 * PI / lados; rr = r * (1.0 if i % 2 == 0 else ponta)
            pts.append((s + math.cos(a) * rr, y + math.sin(a) * rr))
        c = self.pt(s, d + r * 0.12, y)
        for (a, b), (e, f) in zip(pts, pts[1:] + pts[:1]):
            self.m.tri(self.pt(a, d, b), self.pt(e, d, f), c, cor, I_.CORTICA)
            self.q((a, 0, b), (e, 0, f), (e, d, f), (a, d, b), I_.mulc(cor, 0.62))


    def rosacea(self, s, y, r, d):
        self.disco(s, y, r, d * 0.45, MOLDURA)
        self.disco(s, y, r * 0.82, d * 0.6, FRISO)
        self.disco(s, y, r * 0.74, d * 0.85, ENTALHE, 16, 0.45)
        self.disco(s, y, r * 0.22, d * 1.25, OURO, 10)

    def losango(self, s, y, rx, ry, d, cor):
        p = [(s - rx, y), (s, y - ry), (s + rx, y), (s, y + ry)]
        c = self.pt(s, d, y)
        for i, ((a, b), (e, f)) in enumerate(zip(p, p[1:] + p[:1])):
            self.m.tri(self.pt(a, 0.02, b), self.pt(e, 0.02, f), c, I_.mulc(cor, (0.7, 0.85, 1.12, 0.98)[i]), I_.CORTICA)

    def arco(self, s, meio, y0, y1, d):
        """nicho em arco: fundo de ardósia, moldura de aduelas e fecho; devolve a altura do centro"""
        r = min(meio, (y1 - y0) * 0.55); arr = y1 - r; e = 0.28
        def curva(esc):
            return [(s - meio - esc, y0)] + [(s - (meio + esc) * math.cos(t), arr + (r + esc) * math.sin(t))
                                            for t in np.linspace(0, PI, 13)] + [(s + meio + esc, y0)]
        dentro, fora = curva(0.0), curva(e)
        c = self.pt(s, 0.03, (y0 + arr) / 2)
        for (a, b), (x, z) in zip(dentro, dentro[1:] + dentro[:1]):
            self.m.tri(self.pt(a, 0.03, b), self.pt(x, 0.03, z), c, NICHO, I_.CORTICA)
        for i in range(len(dentro) - 1):
            (a, b), (x, z), (u, v), (w, t) = dentro[i], dentro[i + 1], fora[i + 1], fora[i]
            cor = I_.mulc(MOLDURA, 1.06 if i % 2 else 0.9)
            self.q((a, d, b), (x, d, z), (u, d, v), (w, d, t), cor)
            self.q((a, 0, b), (x, 0, z), (x, d, z), (a, d, b), I_.mulc(cor, 0.6))
            self.q((w, 0, t), (u, 0, v), (u, d, v), (w, d, t), I_.mulc(cor, 0.82))
        self.bloco(s - 0.2, s + 0.2, y1 - 0.1, y1 + e + 0.16, d + 0.08, OURO)
        self.bloco(s - meio - e - 0.08, s + meio + e + 0.08, y0 - 0.2, y0, d + 0.1, CORNIJA)
        return (y0 + arr) / 2 + r * 0.25, r



def _andar(w, a, b, k, esc):
    """um pavimento (y de a até b): pilastras, nichos em arco alternados com painéis entalhados"""
    h = b - a
    n = max(1, int(round(w.L / 4.2))); vao = w.L / n
    for i in range(n + 1):
        s = i * vao; s0, s1 = max(0.0, s - 0.34), min(w.L, s + 0.34)
        d = 0.3 * esc
        w.bloco(s0, s1, a + 0.35, b - 0.3, d, PILAR)
        w.bloco(max(0, s - 0.44), min(w.L, s + 0.44), a, a + 0.38, d + 0.1 * esc, RODAPE)
        w.bloco(max(0, s - 0.46), min(w.L, s + 0.46), b - 0.34, b, d + 0.14 * esc, CORNIJA)
        if h > 2.6 and s1 - s0 > 0.6:
            for dx in (-0.12, 0.12):          # caneluras
                w.q((s + dx - 0.045, d + 0.012, a + 0.65), (s + dx + 0.045, d + 0.012, a + 0.65),
                    (s + dx + 0.045, d + 0.012, b - 0.65), (s + dx - 0.045, d + 0.012, b - 0.65), I_.mulc(PILAR, 0.66))
    for i in range(n):
        s = (i + 0.5) * vao; meio = min(1.25, vao / 2 - 0.85)
        if meio < 0.4 or h < 1.5:
            w.losango(s, (a + b) / 2, min(0.55, vao * 0.3), min(0.45, h * 0.3), 0.14 * esc, ENTALHE)
            continue
        if h >= 2.8 and (i + k) % 2 == 0:
            yc, r = w.arco(s, meio, a + 0.75, b - 0.95, 0.2 * esc)
            w.rosacea(s, yc, min(r, meio) * 0.62, 0.14 * esc)
        else:
            y0, y1 = a + 0.6, b - 0.7
            if y1 - y0 < 0.6: continue
            yc = (y0 + y1) / 2
            for u0, u1, v0, v1 in ((s - meio, s + meio, y1 - 0.14, y1), (s - meio, s + meio, y0, y0 + 0.14),
                                  (s - meio, s - meio + 0.14, y0 + 0.14, y1 - 0.14), (s + meio - 0.14, s + meio, y0 + 0.14, y1 - 0.14)):
                w.bloco(u0, u1, v0, v1, 0.13 * esc, MOLDURA, 0.035)
            r = min(meio - 0.25, (y1 - y0) / 2 - 0.2)

            if r > 0.25:
                w.rosacea(s, yc, r, 0.17 * esc)
                for lado in (-1, 1):
                    if meio - r > 0.4: w.losango(s + lado * (meio + r) / 2, yc, 0.14, r * 0.7, 0.1 * esc, OURO)


def muralha(m, P, N, n, info, perto_escada):
    """paredes entalhadas em todos os trechos de contorno (info: coluna -> (topo, base, silhueta))"""
    trechos = []
    for i in range(n):
        if i not in info: continue
        top, bot, _ = info[i]
        esc = 0.3 if perto_escada(P[i]) else 1.0
        t = trechos[-1] if trechos else None
        if t and t[0][-1] == i - 1 and t[1] == top and abs(t[2] - bot) < 0.3 and t[3] == esc:
            t[0].append(i); t[2] = max(t[2], bot)
        else:
            trechos.append([[i], top, bot, esc])
    for k, (idx, top, bot, esc) in enumerate(trechos):
        H = top - bot
        if H < 0.9: continue
        w = Parede(m, P, N, idx)
        if w.L < 0.3: continue
        base = max(bot, -1.9)
        e = esc
        # rodapé em dois degraus
        w.perfil([(0.42 * e, bot), (0.42 * e, base + 0.42), (0.24 * e, base + 0.56), (0.24 * e, base + 0.7), (0.0, base + 0.8)],
                 0, w.L, (RODAPE, I_.mulc(RODAPE, 1.2), RODAPE, I_.mulc(RODAPE, 1.12)))
        # cornija e friso no alto
        alto = top - 0.3
        w.perfil([(0.0, alto - 0.42), (0.2 * e, alto - 0.3), (0.2 * e, alto - 0.2), (0.46 * e, alto - 0.08), (0.46 * e, alto + 0.08), (0.0, alto + 0.12)],
                 0, w.L, (I_.mulc(CORNIJA, 0.7), CORNIJA, I_.mulc(CORNIJA, 0.8), CORNIJA, I_.mulc(CORNIJA, 1.08)))

        fim = alto - 0.42
        if fim - (base + 0.8) > 2.2:
            w.perfil([(0.05 * e, fim - 0.62), (0.05 * e, fim)], 0, w.L, (FRISO,))
            w.perfil([(0.0, fim - 0.76), (0.16 * e, fim - 0.69), (0.0, fim - 0.62)], 0, w.L, (CORNIJA, CORNIJA))
            q = max(1, int(w.L / 0.85))
            for j in range(q):
                s = (j + 0.5) * w.L / q
                w.losango(s, fim - 0.31, 0.3, 0.24, 0.17 * e, ENTALHE if j % 2 else OURO)
                w.bloco(s - 0.13, s + 0.13, fim, fim + 0.17, 0.2 * e, CORNIJA, 0.03)      # dentículos
            fim -= 0.76
        a0 = base + 0.8
        H2 = fim - a0
        if H2 < 0.8: continue
        andares = max(1, int(round(H2 / 4.6)))
        for q in range(andares):
            a = a0 + H2 * q / andares; b = a0 + H2 * (q + 1) / andares
            if q < andares - 1:
                w.perfil([(0.0, b - 0.3), (0.34 * e, b - 0.16), (0.34 * e, b), (0.0, b + 0.06)], 0, w.L,
                         (I_.mulc(CORNIJA, 0.68), CORNIJA, I_.mulc(CORNIJA, 1.1)))
                b -= 0.3
            _andar(w, a, b, q + k, e)


def rosacea_piso(m, x, z, y, r, k):
    """mosaico redondo no chão: anéis de pedra e estrela de oito pontas"""
    def p(a, rr, h): return (x + math.cos(a) * rr, y + h, z + math.sin(a) * rr)
    def anel(r0, r1, c0, c1, h, seg=48):
        for i in range(seg):
            a, b = i * 2 * PI / seg, (i + 1) * 2 * PI / seg
            m.quad(p(a, r0, h), p(b, r0, h), p(b, r1, h), p(a, r1, h), c0 if i % 2 else c1, I_.PEDRA)
    anel(r * 0.86, r, 0x7b766d, 0x6f6a62, 0.014)
    anel(r * 0.62, r * 0.86, 0xb9b09c, 0xada48f, 0.012)

    anel(r * 0.55, r * 0.62, 0x8d8268, 0x8d8268, 0.016)
    anel(0.0, r * 0.55, 0x5f5c58, 0x55524e, 0.012, 32)
    for i in range(8):
        a = i * PI / 4 + k * 0.2; longo = r * (0.84 if i % 2 == 0 else 0.6)
        for lado, cor in ((-1, 0x9a907a), (1, 0xc8bea6)):
            m.tri((x, y + 0.03, z), p(a + lado * 0.32, r * 0.24, 0.026), p(a, longo, 0.022), cor, I_.PEDRA)
    anel(0.0, r * 0.12, 0x8d8268, 0x7a7058, 0.034, 16)


def piso_decorado(m, caminhos, degraus):
    """espalha rosáceas onde há praça livre, longe de caminhos, escadas, casa e lagoa"""
    import jardim
    feitas = []
    for i in range(9000):
        x = -40 + 104 * I_._h(i, 201); z = -30 + 108 * I_._h(i, 202)
        r = 2.0 + 1.8 * I_._h(i, 203)
        k = I_.nivel(x, z)
        if k < 0 or any(I_.nivel(x + math.cos(a) * (r + 0.8), z + math.sin(a) * (r + 0.8)) != k for a in np.linspace(0, 2 * PI, 16)): continue
        if -33 - r < x < 8 + r and -15 - r < z < 11 + r: continue
        if k == 1 and jardim.dentro(x, z, r): continue
        if math.hypot(x - I_.CRAT[0], z - I_.CRAT[1]) < I_.CRAT[2] + r + 1 or (abs(x - I_.CRAT[0]) < 4.5 + r and z > 40 - r): continue
        if any(I_._perto_caminho(x, z, c) < r + 2.4 for c in caminhos): continue
        if any(math.hypot(x - d[0], z - d[1]) < r + 2.0 for d in degraus): continue
        if any(math.hypot(x - a, z - b) < r + c + 7 for a, b, c in feitas): continue
        feitas.append((x, z, r)); rosacea_piso(m, x, z, I_.HN[k], r, len(feitas))
        if len(feitas) >= 11: break
    print('rosáceas', len(feitas))
