# -*- coding: utf-8 -*-
"""O reino mágico no espaço (v108): a casa numa ilha alta no centro, ligada por pontes de arco-íris
(tipo Bifrost) a quatro ilhas mais baixas: cachoeira (oeste, em cachoeira.py), cristais (leste),
estufa (norte, onde se planta e cuida) e observatório (sul). Coordenadas absolutas (dy=0).
Os números que o jogo precisa (ilhas, pontes, plataformas, canteiros) vão para CasaDados.kt."""
import math
import numpy as np

import forma

BASE = 9.0
# ilhas novas: nome, (cx, cz, a, b), altura do topo
ILHAS = [
    ('CRIS', (50.0, 5.0, 15.0, 13.0), -2.0),
    ('ESTU', (-2.0, -50.0, 14.5, 12.5), -1.5),
    ('OBS', (-2.0, 51.0, 14.0, 13.0), -3.0),
]
def _lobos(f1, f2, f3):
    return lambda p: 1.0 + .06 * math.sin(3 * p + f1) + .05 * math.sin(5 * p + f2) + .03 * math.sin(7 * p + f3)
def _fase_estavel(nome, modulo):
    """Hash estável: hash() do Python muda entre processos (PYTHONHASHSEED)."""
    return sum((i + 1) * ord(c) for i, c in enumerate(nome)) % modulo

for _nome, _I, _topo in ILHAS:
    forma.registrar(_I, _lobos(_fase_estavel(_nome, 6), _fase_estavel(_nome, 4), _fase_estavel(_nome, 5)), 3.8)
CRIS, ESTU, OBS = [I for _, I, _ in ILHAS]
TOPO_CRIS, TOPO_ESTU, TOPO_OBS = [t for _, _, t in ILHAS]

# pontes: ax, az, ay (ilha da casa), bx, bz, by (ilha de destino), altura do arco, largura
# as ilhas novas foram afastadas e levantadas para o mesmo nível da central (v109):
# a geometria continua nas coordenadas antigas e é deslocada na construção; aqui vão as finais
DESLOC = [(-52.0, 0.0, 15.0), (-15.0, 10.5, 37.0), (20.0, 21.0, -63.0)]   # ESTU no terraço da casa, OBS na plataforma do topo
TOPOS = [-50.0, 9.0, 18.0]
PONTES = []   # ilha única: sem pontes, os andares se ligam por escadarias
PLATAFORMAS = []    # x0, x1, z0, z1, y (degraus e mirantes: o jogo anda em cima)
CANTEIROS = []      # x, z, y dos seis canteiros da estufa (plantar/colher)
RESGATE = [(-2.0, -12.0), (-20.0, 31.5), (6.0, 60.0), (-16.0, 44.0), (48.0, 58.0)]   # terraco, pe da escadinha, borda da cratera, baixo oeste/leste


def suave(t):
    t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def ponte_y(p, t):
    """altura da ponte no parâmetro t (0 na casa, 1 no destino): a mesma conta do Casa.kt"""
    return p[2] + (p[5] - p[2]) * suave(t) + p[6] * math.sin(math.pi * t) ** 2


def kotlin_consts():
    s = '    /** ilhas novas do reino: cx, cz, altura do topo (CRIS, ESTU, OBS) */\n    val ILHAS = floatArrayOf(\n'
    for (_, I, _), (dx, dy, dz), topo in zip(ILHAS, DESLOC, TOPOS):
        s += '        %.2ff, %.2ff, %.2ff,\n' % (I[0] + dx, I[1] + dz, topo)
    s += '    )\n'
    for nome, I, _ in ILHAS:
        s += forma.kotlin(nome, I)
    s += '    /** pontes de arco-íris: ax, az, ay, bx, bz, by, arco, largura */\n    val PONTES = floatArrayOf(\n'
    for p in PONTES:
        s += '        ' + ', '.join('%.2ff' % v for v in p) + ',\n'
    # plataformas andáveis (milhares) vão em assets/g/plataformas.bin, gerado pelo gen_casa.py:
    # como literal floatArrayOf no CasaDados.kt estourava o limite de bytecode do inicializador (build v117)
    s += '    )\n    /** plataformas andáveis em assets/g/plataformas.bin: x0, x1, z0, z1, y */\n'
    s += '    const val PLATAFORMAS_N = %d\n' % len(PLATAFORMAS)
    s += '    /** canteiros da estufa: x, z, y */\n    val CANTEIROS = floatArrayOf(\n'
    for c in CANTEIROS:
        s += '        %.2ff, %.2ff, %.2ff,\n' % c
    s += '    )\n    /** pontos de pouso do resgate (casa, cachoeira, cristais, estufa, observatório): x, z */\n    val RESGATE = floatArrayOf(\n'
    for r in RESGATE:
        s += '        %.2ff, %.2ff,\n' % r
    return s + '    )\n'


def construir(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; vidro = G['vidro']; agua2 = G['agua2']
    mul = G['mul']; mix = G['mix']; PI = math.pi
    ilha = G['ilha']; borda = G['borda']; beirada = G['beirada']; cristal = G['cristal']; viga = G['viga']
    col_ext = G['col_ext']; CASA = G['CASA']
    import detalhes; detalhes.aplicar(G)   # devolve moita/flor/tufos/pedra/laje/poste/banco/lago originais
    moita = G['moita']; flor = G['flor']; tufos = G['tufos']; pedra_grande = G['pedra_grande']
    laje = G['laje']; lampiao = G['lampiao']; poste = G['poste']; banco = G['banco']; lago = G['lago']
    arvore = G['arvore']; blade = G['blade']; blob = G['blob']
    import lar_moveis as LM
    G['REINO_CAM'] = []
    CAM = G['REINO_CAM']
    import ilha_nova; ilha_nova.construir(G, PLATAFORMAS, CANTEIROS)
    def orb(x, y, z, r, c):
        mundo.bola(x, y, z, r, c, .95, 8, 5)
        bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), r * 4.2, mul(c, .3), 0, 12)
    def estrela(x, y, z, r, c):
        mundo.torno(x, y, z, [(0, -r), (r * .45, 0), (0, r)], c, .95, 4)
    # ================= CÉU: lua gigante e aurora (coordenadas relativas à câmera) =================
    ceu = G['ceu']; cbri = G['cbri']; esfera = G['esfera']
    esfera(ceu, (34., 26., -52.), 7.0, [0xf4ecd8, 0xe2d8c2, 0xefe4cc, 0xd8ccb2], luz=(.5, .6, .4), seg=36, stk=24)
    for dx, dy, r in ((-2.2, 1.4, 1.1), (1.8, -1.2, .8), (.4, 2.6, .6), (2.8, 1.8, .5)):
        cbri.leque((34 + dx, 26 + dy, -45.2), (1, 0, 0), (0, 1, 0), r, 0x8a8068, 0, 18)
    cbri.leque((34, 26, -53), (1, 0, 0), (0, 1, 0), 12.5, 0x3a3458, 0, 36)
    for faixa, cor in enumerate((0x1a6a4a, 0x2a8a6a, 0x3a5a9a, 0x6a3a8a)):
        for i in range(46):
            t0, t1 = i / 46, (i + 1) / 46
            def A(t, dy):
                a = -2.5 + t * 2.4
                return (math.sin(a) * 66, 26 + math.sin(t * 9 + faixa) * 3.2 + dy, -math.cos(a) * 66)
            cbri.quad(A(t0, faixa * 1.7), A(t1, faixa * 1.7), A(t1, faixa * 1.7 + 2.6), A(t0, faixa * 1.7 + 2.6),
                      mul(cor, .30), 1)
    # Ilhotas decorativas removidas; ilhas principais e caminhos jogáveis permanecem.
    # Avança um RNG isolado como a antiga decoração para manter intacta a sequência
    # determinística usada por conteúdo gerado depois desta função.
    _decor_rng = R.__class__()
    _decor_rng.setstate(R.getstate())
    for _x, _y, _z, _r in ((-30, 2, -24, 1.7), (-28, -3, 18, 1.2), (26, 1, -22, 1.5), (30, -4, 20, 1.1),
                           (-24, 5, 30, 1.4), (58, 2, -14, 1.3), (-58, 3, 16, 1.5),
                           (14, -6, -34, 1.0), (-16, -5, 38, 1.2), (44, 6, 26, .9), (-42, 7, -30, 1.1)):
        for _ in range(11): _decor_rng.uniform(-.2, .2)
        for _ in range(11): _decor_rng.uniform(-.16, .16)
        if _r > 1.15:
            _decor_rng.choice([0x50e0ff, 0xc070ff, 0x70ffd8])
            for _ in range(18): _decor_rng.uniform(0.0, 0.0)
        _decor_rng.random()
        _decor_rng.uniform(-1.6, 1.6)
        _decor_rng.uniform(.8, 2.0)
        _decor_rng.uniform(-1.6, 1.6)
        for _ in range(4): _decor_rng.uniform(0.0, 0.0)
    R.setstate(_decor_rng.getstate())
