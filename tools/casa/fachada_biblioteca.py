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

# A plataforma da casa encosta na torre em duas paredes (medidas na malha, em graus a partir da porta principal).
# Toda a fachada é montada a partir delas: cada emenda some atrás de uma pilastra e nenhum vão passa por cima.
CONEXAO = (18.4, 59.2)
MEIO_CONEXAO = (CONEXAO[0] + CONEXAO[1]) / 2       # eixo da porta de cima
FLANCO = 13.1                                      # janelas de cada lado das duas portas
N_LIVRES = 15                                      # vãos iguais no resto da volta


def planta(eixo):
    """(pilastras, vãos) em graus absolutos. vãos = (ângulo, tipo): 'porta', 'porta_cima', 'flanco' ou 'livre'"""
    a, b = CONEXAO
    passo = (360.0 - (b - (-a))) / N_LIVRES
    pil = [a] + [b + passo * k for k in range(N_LIVRES + 1)]          # o último é o espelho de +18,4 (-18,4)
    vaos = [(0.0, 'porta'), (-FLANCO, 'flanco'), (FLANCO, 'flanco'), (MEIO_CONEXAO, 'porta_cima'),
            (MEIO_CONEXAO - FLANCO, 'flanco'), (MEIO_CONEXAO + FLANCO, 'flanco')]
    vaos += [(b + passo * (k + 0.5), 'livre') for k in range(N_LIVRES)]
    return [(eixo + p) % 360.0 for p in pil], [((eixo + v) % 360.0, t) for v, t in vaos]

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

    # ------------------------------------------------------------ escada curva do lado de fora
    def altura_escada(self, ang, meia=0.0):
        """altura do degrau mais alto entre ang-meia e ang+meia (graus); 0 onde não há escada"""
        if not hasattr(self, '_degraus'):
            curva = self.IN.escadas()[1]
            self._degraus = []
            for i, (x, z, dx, dz, comp, larg, h) in enumerate(curva):
                a = math.degrees(math.atan2(z - CZ, x - CX))
                tam = max(comp, larg) if i == len(curva) - 1 else comp       # o patamar do topo entra no platô
                self._degraus.append((a, math.degrees(tam / 2 / math.hypot(x - CX, z - CZ)), h))
        return max([h for a, m, h in self._degraus if _dif(ang, a) < m + meia], default=0.0)

    def saia(self, ang, meia=0.0):
        """topo do soco da escada (o ponto mais alto) entre ang-meia e ang+meia; 0 onde não há escada"""
        a = _ang(ang)
        if a + meia < -8.0 or a - meia > 93.0: return 0.0
        return min(16.45, _rampa(max(-8.0, a - meia)) + SOCO)

    def saia_baixa(self, ang, meia=0.0):
        """topo do soco no lado mais baixo do trecho"""
        a = _ang(ang)
        if a - meia > 93.0 or a + meia < -8.0: return 0.0
        return min(16.45, _rampa(min(93.0, a + meia)) + SOCO)

    def livre_da_escada(self, ang, meia, y_base):
        """a peça inteira (meia largura em graus, a partir de y_base) fica acima do soco?"""
        h = self.saia(ang, meia)
        return h == 0.0 or y_base >= h + 0.12

    def perto_porta(self, ang, folga):
        return any(_dif(ang, math.degrees(p['th'])) < folga for p in self.B.portas())

    def perto_porta_larga(self, ang, f1, f2):
        ps = self.B.portas()
        return _dif(ang, math.degrees(ps[0]['th'])) < f1 or _dif(ang, math.degrees(ps[1]['th'])) < f2


# ===================================================================== peças
def _anel(F, y0, y1, d0, d1, cor, e=PEDRA, fora=(), cor_topo=None, escada=True):
    """faixa contínua em volta da torre, em fatias alinhadas à porta de baixo (cortes espelhados).
    fora = [(ângulo em graus, meia-abertura em graus)]"""
    eixo = math.degrees(F.B.portas()[0]['th'])
    passo = 1.5
    for k in range(int(360 / passo)):
        a0 = eixo + k * passo
        meio = a0 + passo / 2
        baixa = F.saia_baixa(meio, passo / 2)
        if baixa and y1 <= baixa: continue            # some inteira dentro do soco
        pedacos = [(0.0, passo)]                      # corta no ângulo exato, igual dos dois lados do vão
        for c, f in fora:
            ini = _ang(c - f - a0); fim = ini + 2 * f
            pedacos = [q for x, y in pedacos for q in ((x, min(y, ini)), (max(x, fim), y)) if q[1] - q[0] > 0.02]
        # perto dos degraus (abaixo da altura da cabeça) a faixa fica rasa, para não avançar sobre a escada
        h = F.saia(meio, passo / 2)
        f1 = min(d1, 0.27) if h and y0 < h + 1.4 else d1
        for x, y in pedacos:
            if h:
                _acima_do_batente(F, a0 + x, a0 + y, y0, y1, min(d0, f1 - 0.03), f1, cor, e)
                continue
            F.faixa(a0 + x, a0 + y, y0, y1, min(d0, f1 - 0.03), f1, cor, e=e, passo=passo, cor_topo=cor_topo)


def _porta_ang(F, i):
    return math.degrees(F.B.portas()[i]['th'])


def _embasamento(F):
    """plinto que ancora a torre, aberto só na porta de baixo"""
    eixo = _porta_ang(F, 0)
    passo = 3.0
    for k in range(int(360 / passo)):
        a0 = eixo + k * passo
        meio = a0 + passo / 2
        if _dif(meio, eixo) < 9.0: continue
        yb = F.nivel_base(math.radians(meio))
        if F.saia(meio, passo / 2): continue                  # quem faz a base ali é o batente
        fundo = 9.0
        if yb > 8.0 and _dif(meio, _porta_ang(F, 1)) < 8.5: continue      # a base virava um degrau na porta de cima
        F.faixa(a0, a0 + passo, yb - 0.18, yb + 0.72, -0.18, min(0.48, fundo), P_BASE, passo=passo, cor_topo=P_MEIO)
        F.faixa(a0, a0 + passo, yb + 0.72, yb + 0.88, -0.16, min(0.42, fundo), P_CLARA, passo=passo)


def _cornija_media(F):
    """faixa contínua entre os dois pavimentos (só a porta de cima a interrompe)"""
    fora = [(_porta_ang(F, 1), 7.5)]
    _anel(F, 9.16, 9.30, -0.18, 0.40, P_MEIO, fora=fora)
    _anel(F, 9.30, 9.52, -0.18, 0.56, P_PALIDA, fora=fora)
    _anel(F, 9.52, 9.62, 0.47, 0.55, OURO, e=0.3, fora=fora)


def _contrafortes(F, angs):
    """pilastras iguais nas divisas dos vãos; as duas da conexão descem até o gramado e cobrem a emenda"""
    eixo = _porta_ang(F, 0)
    for ang in angs:
        th = math.radians(ang)
        emenda = any(_dif(ang, eixo + c) < 0.1 for c in CONEXAO)
        base = min(F.nivel_base(th + math.radians(o)) for o in ((-3.0, 0.0, 3.0) if emenda else (0.0,)))
        if base >= TOPO - 1.0: continue
        if F.saia(ang, 1.3):
            if F.saia(ang, 1.3) < 15.2: _pilastra_escada(F, ang)
            continue
        F.caixa_c(th, -0.38, 0.38, base - 0.08, TOPO - 0.10, -0.18, 0.56, P_CLARA)
        F.caixa_c(th, -0.56, 0.56, base - 0.08, base + 0.55, -0.20, 0.74, P_BASE)
        F.caixa_c(th, -0.48, 0.48, base + 0.55, base + 0.90, -0.20, 0.66, P_MEIO)
        for y in (8.72, 15.98):                                   # capitel em três degraus
            F.caixa_c(th, -0.43, 0.43, y, y + 0.14, -0.20, 0.64, P_PALIDA)
            F.caixa_c(th, -0.50, 0.50, y + 0.14, y + 0.30, -0.20, 0.72, P_PALIDA)
            F.caixa_c(th, -0.55, 0.55, y + 0.30, y + 0.46, -0.20, 0.78, P_CLARA)
        for y0, y1 in ((max(base + 1.1, 1.1), 8.55), (9.95, 15.80)):
            if y1 - y0 < 0.6: continue
            for s in (-1, 1):                                     # caneluras em par
                F.caixa_c(th, s * 0.20 - 0.07, s * 0.20 + 0.07, y0, y1, 0.56, 0.62, P_PALIDA)
            F.caixa_c(th, -0.035, 0.035, y0, y1, 0.56, 0.61, OURO, e=0.3)
        if not -19.0 <= _ang(math.degrees(th)) <= -5.0:          # o vão de chegada da escada fica livre
            F.caixa_c(th, -0.34, 0.34, TOPO + 0.60, TOPO + 0.95, 0.06, 0.40, P_CLARA)
        if not -19.0 <= _ang(math.degrees(th)) <= -5.0:          # o vão de chegada da escada fica livre
            F.esfera(th, 0.0, 0.23, TOPO + 1.20, 0.27, P_PALIDA, PEDRA)


def _topo_batente(t):
    return min(16.45, _rampa(t) + SOCO)


def _em_pe(F, ang, v0, v1, ya, yb, d0, d1, cor, e=PEDRA):
    """peça vertical da pilastra (lateral v0..v1 em metros): o pé acompanha o batente e nada desce além dele"""
    th = math.radians(ang)
    pe0, pe1 = (max(ya, _topo_batente(ang + math.degrees(v / F.RO(th)))) for v in (v0, v1))
    if max(pe0, pe1) >= yb - 0.05: return
    F.prisma_vy(th, [(v0, pe0), (v1, pe1), (v1, yb), (v0, yb)], d0, d1, cor, e=e)


def _acima_do_batente(F, a0, a1, y0, y1, d0, d1, cor, e):
    """trecho de faixa horizontal que termina em bisel no batente"""
    cortes = [a0, a1]
    for y in (y0, y1):
        t = 88.0 - (y - SOCO - 0.45) / 0.45 * 2.4          # onde o batente cruza essa altura
        for x in (t, t + 360.0, t - 360.0):
            if a0 < x < a1: cortes.append(x)
    cortes.sort()
    for t0, t1 in zip(cortes, cortes[1:]):
        base = lambda t: max(y0, _topo_batente(_ang(t)))
        if t1 - t0 < 0.02 or y1 - (base(t0) + base(t1)) / 2 < 0.01: continue
        _fita(F, t0, t1, lambda t: min(y1, base(t)), lambda t: y1, d0, d1, cor, e=e)


def _pilastra_escada(F, ang):
    """a mesma pilastra dos outros lados, apoiada em cima do batente da escada"""
    th = math.radians(ang)
    a = _ang(ang)
    meia = math.degrees(0.48 / F.RO(th))
    _fita(F, a - meia, a + meia, _topo_batente, lambda t: _topo_batente(t) + 0.24, -0.16, 0.30, P_PALIDA)
    pe = _rampa(a) + SOCO - 0.45                                # abaixo do batente: _em_pe corta
    _em_pe(F, a, -0.38, 0.38, pe, TOPO - 0.10, -0.18, 0.26, P_CLARA)
    topo_soco = F.saia(ang, 1.3)
    for y in (8.72, 15.98):
        if y < topo_soco + 0.45: continue
        alto = y >= topo_soco + 1.4
        for k, (m, fundo) in enumerate(((0.43, 0.64), (0.50, 0.72), (0.55, 0.78))):
            F.caixa_c(th, -m, m, y + k * 0.15, y + (k + 1) * 0.15, -0.20, fundo if alto else 0.285 + k * 0.005, P_PALIDA if k < 2 else P_CLARA)
    for ya, yb in ((pe, 8.55), (max(pe, 9.95), 15.80)):
        for lado in (-1, 1):
            _em_pe(F, a, lado * 0.20 - 0.07, lado * 0.20 + 0.07, ya, yb, 0.22, 0.29, P_PALIDA)
        _em_pe(F, a, -0.035, 0.035, ya, yb, 0.22, 0.285, OURO, e=0.3)
    if not -19.0 <= _ang(math.degrees(th)) <= -5.0:          # o vão de chegada da escada fica livre
        F.caixa_c(th, -0.34, 0.34, TOPO + 0.60, TOPO + 0.95, 0.06, 0.40, P_CLARA)
    if not -19.0 <= _ang(math.degrees(th)) <= -5.0:          # o vão de chegada da escada fica livre
        F.esfera(th, 0.0, 0.23, TOPO + 1.20, 0.27, P_PALIDA, PEDRA)


SOCO = 0.9          # quanto o soco sobe acima da linha dos degraus


def _rampa(t):
    """altura da linha inclinada dos degraus no ângulo t (graus, 88 = pé da escada, -8 = chegada)"""
    return max(0.45, min(TOPO, (88.0 - t) / 2.4 * 0.45 + 0.45))


def _fita(F, t0, t1, ya, yb, d0, d1, cor, e=PEDRA):
    """trecho de moldura inclinada: ya e yb são funções do ângulo (graus)"""
    meio = (t0 + t1) / 2
    th = math.radians(meio)
    v = math.radians((t1 - t0) / 2 + 0.03) * F.RO(th)
    F.prisma_vy(th, [(-v, ya(t0)), (v, ya(t1)), (v, yb(t1)), (-v, yb(t0))], d0, d1, cor, e=e)


def _achatar_na_escada(F, inicio):
    """peitoris, mísulas, aduelas e cimalha que passam na altura de quem sobe ficam quase rentes à parede,
    sem mudar o desenho visto de frente (0,30 m é a folga até a escada)"""
    v = F.m.v
    for i in range(inicio, len(v)):
        x, y, z = v[i][0], v[i][1], v[i][2]
        dx, dz = x - CX, z - CZ
        r = math.hypot(dx, dz)
        th = math.atan2(dz, dx)
        d = r - F.RO(th)
        if not 0.24 < d < 1.5: continue
        h = F.saia(math.degrees(th), 3.0)
        if not h or y > h + 1.4: continue
        k = (F.RO(th) + 0.24 + (d - 0.24) * 0.12) / r
        v[i] = (CX + dx * k, y, CZ + dz * k) + tuple(v[i][3:])


def _rodape_escada(F):
    """soco de pedra encostado na torre, subindo com os degraus: ocupa a folga até a escada (0,30 m);
    pilastras e faixas saem de dentro dele"""
    t = -8.0
    while t < 86.9:
        t1 = min(87.0, t + 2.0)
        topo = lambda a: min(16.45, _rampa(a) + SOCO)
        _fita(F, t, t1, lambda a: min(16.2, _rampa(a) - 0.8), lambda a: topo(a) - 0.16, -0.16, 0.30, P_CLARA)
        _fita(F, t, t1, lambda a: topo(a) - 0.16, topo, -0.16, 0.315, P_PALIDA)
        _fita(F, t, t1, lambda a: topo(a) - 0.25, lambda a: topo(a) - 0.19, 0.28, 0.335, OURO, e=0.3)
        t = t1


def _escada_fora(F):
    """lado de fora da escada em tijolo (o mesmo material da parede da torre), patamar de chegada fechado
    e a mesma cerca do topo acompanhando os degraus até emendar nela"""
    from cercas_plataforma import _pillar, _beam
    cor = F.IN._cor_cerca
    base = F.IN.CERCA_BASE

    def topo(t): return min(TOPO + 0.2, (88.0 - t) / 2.4 * 0.45 + 0.65)

    # parede lisa de tijolo + capa de pedra
    t = -16.0
    while t < 87.0:
        t1 = min(87.2, t + 2.0 if t + 2.0 < -8.0 or t >= -8.0 else -8.0)
        _fita(F, t, t1, lambda a: -0.1, topo, 3.02, 3.50, 0x62696e, e=0.094)
        _fita(F, t, t1, topo, lambda a: topo(a) + 0.15, 2.96, 3.58, base)
        t = t1

    # patamar de chegada: piso inteiro da borda do terraço até a parede de fora, sem vão
    _fita(F, -16.0, -12.0, lambda a: TOPO - 0.4, lambda a: TOPO - 0.005, -0.5, 3.04, 0x838989)
    _fita(F, -12.0, -8.0, lambda a: TOPO - 0.4, lambda a: TOPO - 0.005, -0.5, 3.04, 0x838989)
    # nos degraus do alto o batente já acabou: tapa a folga de 30 cm entre o degrau e a torre
    for x, z, dx, dz, comp, larg, h in F.IN.escadas()[1][:-1]:
        if h < 16.0: continue
        a = math.degrees(math.atan2(z - CZ, x - CX))
        _fita(F, a - 1.25, a + 1.25, lambda t: h - 0.4, lambda t: h - 0.01, -0.2, 0.34, 0x838989)

    def ponto(a, d): return F.pt(math.radians(a), d)

    # parede que fecha o fim do patamar
    cantos = [ponto(-16.0, -0.2), ponto(-16.0, 3.5), ponto(-14.8, 3.5), ponto(-14.8, -0.2)]
    b = [(p[0], -0.1, p[1]) for p in cantos]
    F.solido(b, [(p[0], TOPO - 0.01, p[1]) for p in cantos], 0x62696e, 0.094)

    # cerca: mesmos pilares e dois trilhos da cerca do terraço
    MEIO = 3.27
    trechos = 14
    postes = []
    for i in range(trechos + 1):
        a = 87.2 - (87.2 + 8.0) * i / trechos
        x, z = ponto(a, MEIO)
        postes.append((x, topo(a) + 0.08, z, i > 0))
    # no pé, o trilho entra no pilar que já existe
    deg = F.IN.escadas()[1][0]
    ix, iz = deg[0] - deg[2] * deg[4] / 2, deg[1] - deg[3] * deg[4] / 2
    lado = max(((ix - deg[3] * s_ * 1.65, iz + deg[2] * s_ * 1.65) for s_ in (-1, 1)),
               key=lambda p: math.hypot(p[0] - CX, p[1] - CZ))
    postes[0] = (lado[0], 0.0, lado[1], False)
    x, z = ponto(-15.4, MEIO); postes.append((x, TOPO, z, True))        # canto do patamar
    x, z = ponto(-16.0, -0.05); postes.append((x, TOPO, z, True))       # emenda na cerca do terraço
    for x, y, z, novo in postes:
        if novo: _pillar(F.m, x, y, z, cor, PEDRA, base, base, F.IN.CERCA_PEDRAS[1])
    for p, q in zip(postes, postes[1:]):
        for alt in (0.40, 0.78):
            _beam(F.m, (p[0], p[1] + alt, p[2]), (q[0], q[1] + alt, q[2]), 0.17, 0.14, base, PEDRA)
    x, z = ponto(-8.0, -0.05)                                           # outro lado do vão de entrada
    _pillar(F.m, x, TOPO, z, cor, PEDRA, base, base, F.IN.CERCA_PEDRAS[1])


def _almofada(F, th, meia, y0, y1):
    """painel em relevo: moldura, fundo azul-ardósia e losango dourado no eixo"""
    F.prisma_vy(th, [(-meia, y0), (meia, y0), (meia, y1), (-meia, y1)], -0.2, 0.08, P_MEIO)
    for v0, v1, ya, yb in ((-meia, meia, y0, y0 + 0.14), (-meia, meia, y1 - 0.14, y1),
                           (-meia, -meia + 0.14, y0 + 0.14, y1 - 0.14), (meia - 0.14, meia, y0 + 0.14, y1 - 0.14)):
        F.caixa_c(th, v0, v1, ya, yb, -0.2, 0.22, P_PALIDA)
    yc, r = (y0 + y1) / 2, (y1 - y0) * 0.27
    F.prisma_vy(th, [(-r * 1.3, yc), (0.0, yc - r), (r * 1.3, yc), (0.0, yc + r)], -0.1, 0.20, OURO, e=0.3)
    for s in (-1, 1):
        F.caixa_c(th, s * (r * 1.3 + 0.16), s * (meia - 0.26), yc - 0.025, yc + 0.025, -0.1, 0.13, OURO, e=0.3)


def _paineis(F):
    """um painel igual no eixo de cada vão, nos dois pavimentos"""
    _, vaos = planta(_porta_ang(F, 0))
    for ang, tipo in vaos:
        th = math.radians(ang)
        meia = 1.45 if tipo in ('livre', 'porta') else 1.15
        baixo = tipo != 'porta' and F.livre_da_escada(ang, 4.0, 1.22) and (tipo != 'livre' or F.nivel_base(th) < 0.6)
        if tipo != 'porta_cima' and F.livre_da_escada(ang, 4.0, 9.86): _almofada(F, th, meia, 9.86, 10.82)
        if baixo: _almofada(F, th, meia, 1.22, 2.55)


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
    ps = F.B.portas()
    _, vaos = planta(math.degrees(ps[0]['th']))
    specs = []
    for k, (ang, tipo) in enumerate(vaos):
        if tipo == 'porta': continue                       # o vão da porta principal recebe a rosácea
        th = math.radians(ang)
        w = 1.05 if tipo == 'livre' else 0.90
        yb = F.nivel_base(th)
        # o topo dos arcos é o mesmo em toda a volta; sobre a escada o peitoril sobe junto com os degraus
        for sill, h_reta, semente, fiada in ((3.5, 3.1, k, 'baixa'), (11.7, 1.9, k + 50, 'alta')):
            if fiada == 'alta' and tipo == 'porta_cima': continue
            apice = sill + h_reta + math.sqrt(3.0) * w
            for meia in (w, 0.75, 0.55):
                h = F.saia(ang, math.degrees((meia + 0.45) / F.RO(th)))
                if h == 0.0:                               # longe da escada: a janela padrão
                    if fiada == 'alta' or tipo != 'livre' or yb < 3.0:
                        specs.append(dict(kind='ogival', th=th, sill=sill, h_reta=h_reta, w=w, seed=semente))
                    break
                base = max(sill, h + 0.95)                  # as mísulas descem 0,8 m abaixo do peitoril
                reto = apice - math.sqrt(3.0) * meia - base
                if reto >= (0.7 if meia > 0.6 else 0.3):
                    specs.append(dict(kind='ogival', th=th, sill=base, h_reta=reto, w=meia, seed=semente))
                    break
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
    """coroamento contínuo: duas cornijas, friso escuro com losango no eixo de cada vão e modilhões iguais"""
    _anel(F, 16.45, 16.64, -0.18, 0.42, P_PALIDA)
    _anel(F, 16.64, 16.72, 0.36, 0.45, OURO, e=0.3)
    _anel(F, 16.72, 17.24, -0.18, 0.12, AZUL)
    _anel(F, 17.24, 17.42, -0.18, 0.40, P_CLARA)
    _anel(F, 17.42, 17.70, -0.18, 0.66, P_PALIDA)
    pil, vaos = planta(_porta_ang(F, 0))
    for ang, _t in vaos:                                  # losango no eixo de cada vão
        if not F.livre_da_escada(ang, 1.0, 16.74): continue
        F.prisma_vy(math.radians(ang), [(-0.34, 16.98), (0.0, 16.74), (0.34, 16.98), (0.0, 17.22)], 0.0, 0.22, OURO, e=0.3)
    ordem = sorted(pil)
    for a0, a1 in zip(ordem, ordem[1:] + [ordem[0] + 360.0]):  # modilhões repartidos por igual entre as pilastras
        n = max(1, int(round((a1 - a0) / 3.1)))
        for i in range(n):
            ang = (a0 + (a1 - a0) * (i + 0.5) / n) % 360.0
            if not F.livre_da_escada(ang, 0.4, 17.20): continue
            F.caixa_c(math.radians(ang), -0.11, 0.11, 17.20, 17.44, -0.14, 0.54, P_CLARA)


def _ameias(F):
    """merlões baixos, alinhados com as pilastras da fachada"""
    IN = F.IN
    try:
        _, rb, cb, sb = IN._queda()
        casc = (CX + cb * rb, CZ + sb * rb)
    except Exception:
        casc = None
    for ang, _t in planta(_porta_ang(F, 0))[1]:
        th = math.radians(ang)
        if -19.0 <= _ang(ang) <= -5.0 or F.altura_escada(ang, 2.0) >= TOPO - 0.5: continue      # a chegada da escada fica aberta
        pt = F.pt(th, 0.0)
        if casc and math.hypot(pt[0] - casc[0], pt[1] - casc[1]) < IN.CASC_BOCA_MEIA + 1.0: continue
        F.caixa_c(th, -0.62, 0.62, TOPO - 0.02, TOPO + 0.52, 0.04, 0.42, P_CLARA)
        F.caixa_c(th, -0.70, 0.70, TOPO + 0.52, TOPO + 0.60, 0.02, 0.44, P_PALIDA)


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


def _fundo(F, specs):
    """pano de parede contínuo, 9 cm atrás da face: tapa as frestas verticais que sobravam no meio dos vãos.
    Recorta exatamente as janelas e as portas; pedaços baixos para o corte das portas não levar a coluna inteira."""
    portas = F.B.portas()
    passo, dy = math.radians(0.75), 0.24
    for i in range(480):
        a, b = i * passo, (i + 1) * passo
        th = (a + b) / 2
        def lat(t): return abs((th - t + math.pi) % (2 * math.pi) - math.pi) * F.RO(th)
        jan = [(q, lat(q['th'])) for q in specs]
        jan = [(q, d) for q, d in jan if d < 2.0]
        pts = [(F.pt(t, -0.09)) for t in (a, b)]
        (x0, z0), (x1, z1) = pts
        def pano(ya, yb): F.m.quad((x0, ya, z0), (x0, yb, z0), (x1, yb, z1), (x1, ya, z1), 0x62696e, 0.094)
        y, ini = -0.5, None
        while y < TOPO - 0.03:
            yy = min(TOPO - 0.02, y + dy)
            ym = (y + yy) / 2
            vazio = any(largura_abertura(q, ym) > 0 and d < largura_abertura(q, ym) + 0.03 for q, d in jan) or \
                any(lat(p['th']) < p['meia'] + 0.12 and p['y0'] - 0.12 < ym < p['y0'] + p['alt'] + 0.12 for p in portas)
            if ini is not None and (vazio or y - ini >= 1.4): pano(ini, y); ini = None
            if not vazio and ini is None: ini = y
            y = yy
        if ini is not None: pano(ini, y)


# ===================================================================== entrada
def construir(m, IN, BIB, vidro=None, specs=None):
    F = Fachada(m, IN, BIB)
    vidro = vidro or m
    n0 = len(m.v)
    angs = [a for a in planta(math.degrees(BIB.portas()[0]['th']))[0] if F.saia(a, 1.3) < 15.2]
    # Todos os detalhes usam o mesmo passo e o mesmo deslocamento da grade.
    todos = [(BAY_OFF + BAY_STEP * k) % 360.0 for k in range(N_BAYS)]
    specs = specs if specs is not None else especificacoes_janelas(F, todos)
    _fundo(F, specs)
    _embasamento(F)
    _cornija_media(F)
    _contrafortes(F, angs)
    i0 = len(F.m.v)
    _paineis(F)
    _janelas(F, todos, vidro, specs)
    _rosacea(F, math.degrees(BIB.portas()[0]['th']), 13.0, 1.45, vidro)
    _achatar_na_escada(F, i0)
    _rodape_escada(F)
    _escada_fora(F)
    i0 = len(F.m.v)
    _coroa(F)
    _achatar_na_escada(F, i0)
    _ameias(F)
    _portas(F)
    print('biblioteca fachada: contrafortes', len(angs), '| triângulos', (len(m.v) - n0) // 3)
