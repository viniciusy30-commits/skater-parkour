# -*- coding: utf-8 -*-
"""Ilha única do Meshy (v116): terreno gerado pelo Vinicius no Meshy a partir da imagem
de referência, decimado p/ ~800 mil triângulos (v117) com a textura corrigida amostrada por
vértice (ilha_meshy.bin). Andar de baixo y=0, terraço da casa y=9, topo y=18, platô ~20.
Chão andável: grade de plataformas amostrada da malha real (plataformas_meshy.json,
célula 0,75 m, gerada por meshy/work/converter.py e conferida por simulação de rotas).
Por cima: estufa (6 canteiros), torre do telescópio, cachoeira + água na cratera,
escadinha e escada do platô reconstruídas (as do modelo eram curtas demais)."""
import math, os, json, struct
import lar_moveis as LM

PI = math.pi
BASE = 9.0
TOPO = 18.0
ESTUFA = (-20.0, -1.0)     # terraço da casa, a oeste
TORRE = (44.0, 0.0)        # plataforma do topo
CRATERA = (22.0, 40.0)     # centro da cratera/lagoa

def construir(G, PLATAFORMAS, CANTEIROS):
    mundo = G['mundo']; bri = G['bri']; agua = G['agua']; vidro = G['vidro']
    col_ext = G['col_ext']; viga = G['viga']; cristal = G['cristal']
    aqui = os.path.dirname(os.path.abspath(__file__))
    # ---------- terreno do Meshy ----------
    # bin v117 quantizado (gz): uint32 n; por vertice xyz f32, normal i8, cor u8, emissao u8, camada u8
    import numpy as _np, gzip as _gz
    dados = _gz.open(os.path.join(aqui, 'ilha_meshy.bin.gz'), 'rb').read()
    n = struct.unpack_from('<I', dados, 0)[0]
    dt = _np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('c', 'u1', 3), ('e', 'u1'), ('k', 'u1')])
    rec = _np.frombuffer(dados, dtype=dt, count=n * 3, offset=4)
    arr = _np.empty((n * 3, 10), dtype='<f4')
    arr[:, :3] = rec['p']; arr[:, 3:6] = rec['n'] / 127.0; arr[:, 6:9] = rec['c'] / 255.0
    arr[:, 9] = _np.minimum(1.0, rec['e'] / 255.0 * .55)
    camadas = [mundo, bri, agua, vidro]
    for ci, camada in enumerate(camadas):
        sel = rec['k'] == ci
        if sel.any(): camada.raw.append(arr[sel])
    # ---------- física: plataformas da grade + paredes ----------
    fis = json.load(open(os.path.join(aqui, 'plataformas_meshy.json')))
    PLATAFORMAS += [tuple(p) for p in fis['plats']]
    cel = fis['cel']
    for x0, z0, h in fis['obs_parede']:
        col_ext(x0 + cel / 2, z0 + cel / 2, cel / 2, ytopo=h)
    # ---------- escadinha reconstruída (baixo -> terraço da casa) ----------
    # corredor x 0,3..3,7, z 15,5 (y=9) .. 30,5 (y=0): 20 degraus de 0,45
    for i in range(20):
        z = 30.5 - (i + .5) * .75; y = (i + 1) * .45
        mundo.caixa(2.0, y - .22, z, 3.4, .45, .78, 0x9a8f88)
        mundo.caixa(2.0, y + .02, z, 3.4, .06, .78, 0xb8aa9c)
    for sx in (0.15, 3.85):
        viga(mundo, (sx, .5, 30.8), (sx, 9.5, 15.2), .28, .5, 0x8a7f76)
        col_ext(sx, 23.0, .35, rz=8.0, ytopo=99.0)
    # ---------- escada do platô (topo -> platôzinho) ----------
    for i in range(6):
        t = (i + .5) / 6
        x, z, y = 36 - 5 * t, -4 - 7 * t, TOPO + 2.2 * t
        mundo.caixa(x, y - .18, z, 2.6, .4, 1.5, 0x9a8f88, ang=math.atan2(-5, -7))
    # ---------- estufa (terraço, 6 canteiros) ----------
    EX, EZ = ESTUFA
    mundo.caixa(EX, BASE + .15, EZ, 7.6, .3, 6.4, 0x8a7a68)                    # base
    for sx in (-3.7, 3.7):                                                     # paredes de vidro laterais
        vidro.caixa(EX + sx, BASE + 1.7, EZ, .08, 2.8, 6.2, 0xbfe8e0)
        col_ext(EX + sx, EZ, .25, rz=3.1, ytopo=BASE + 3.2)
    vidro.caixa(EX, BASE + 1.7, EZ - 3.1, 7.5, 2.8, .08, 0xbfe8e0)             # fundo
    col_ext(EX, EZ - 3.1, 3.75, rz=.25, ytopo=BASE + 3.2)
    for sx in (-2.6, 2.6):                                                     # frente com porta no meio
        vidro.caixa(EX + sx, BASE + 1.7, EZ + 3.1, 2.3, 2.8, .08, 0xbfe8e0)
        col_ext(EX + sx, EZ + 3.1, 1.15, rz=.25, ytopo=BASE + 3.2)
    for k in range(7):                                                         # armação do telhado
        x = EX - 3.6 + k * 1.2
        viga(mundo, (x, BASE + 3.1, EZ - 3.1), (x, BASE + 4.6, EZ), .09, .09, 0x1f7a72)
        viga(mundo, (x, BASE + 3.1, EZ + 3.1), (x, BASE + 4.6, EZ), .09, .09, 0x1f7a72)
    for s in (-1, 1):                                                          # vidros do telhado
        vidro.quad((EX - 3.8, BASE + 3.1, EZ + s * 3.2), (EX + 3.8, BASE + 3.1, EZ + s * 3.2),
                   (EX + 3.8, BASE + 4.65, EZ), (EX - 3.8, BASE + 4.65, EZ), 0xcfeee6)
    for dx in (-3.7, 3.7):
        for dz in (-3.1, 3.1):
            mundo.caixa(EX + dx, BASE + 1.6, EZ + dz, .22, 3.2, .22, 0x1f7a72)
    for bx in (-2.2, 0.0, 2.2):
        for bz in (-1.5, 1.5):
            mundo.caixa(EX + bx, BASE + .45, EZ + bz, 1.8, .5, 1.15, 0x7a5a40)
            mundo.caixa(EX + bx, BASE + .72, EZ + bz, 1.65, .08, 1.0, 0x4a3428)
            CANTEIROS.append((EX + bx, EZ + bz, BASE + .76))
    LM.luz(EX, BASE + 2.6, EZ)
    # ---------- torre do telescópio (topo) ----------
    TX, TZ = TORRE
    mundo.torno(TX, TOPO, TZ, [(3.6, 0), (3.45, 2.8), (3.2, 5.4), (3.75, 5.55), (3.75, 5.9), (0, 5.9)], 0x8a94a8, 0, 22)
    for i in range(8):
        a = i * 2 * PI / 8
        mundo.caixa(TX + math.cos(a) * 3.42, TOPO + 3.4, TZ + math.sin(a) * 3.42, .62, 1.15, .18, 0xffd890, .8, -a)
    vidro.bola(TX, TOPO + 5.9, TZ, 3.45, 0xbfe0f0, 0, 24, 12, .82)
    viga(mundo, (TX - 1.2, TOPO + 6.6, TZ + 1.2), (TX + 2.8, TOPO + 9.9, TZ - 2.8), .8, .8, 0xd8a840)
    viga(mundo, (TX + 2.8, TOPO + 9.9, TZ - 2.8), (TX + 3.9, TOPO + 10.9, TZ - 3.9), 1.05, 1.05, 0xc89830)
    mundo.torno(TX, TOPO + 5.7, TZ, [(.3, 0), (.3, 1.2), (0, 1.2)], 0xd8a840, 0, 10)
    col_ext(TX, TZ, 3.7, ytopo=TOPO + 5.9)
    LM.luz(TX, TOPO + 4.0, TZ)
    # praça das constelações + esfera armilar
    PX, PZ = 35.0, 11.0
    mundo.torno(PX, TOPO + .02, PZ, [(6.4, 0), (6.4, .14), (0, .14)], 0x6a7088, 0, 36)
    for r in (2.0, 3.8, 5.6):
        for i in range(40):
            a = i * 2 * PI / 40
            mundo.bola(PX + math.cos(a) * r, TOPO + .2, PZ + math.sin(a) * r, .09, 0xe8c060, .6, 5, 3)
    AX, AZ = 39.0, 6.0
    mundo.torno(AX, TOPO, AZ, [(.2, 0), (.2, 1.1), (0, 1.1)], 0xd8a840, 0, 10)
    for rot in (0, PI / 2):
        for i in range(28):
            a = i * 2 * PI / 28
            mundo.bola(AX + math.cos(a) * 1.3 * math.cos(rot), TOPO + 2.4 + math.sin(a) * 1.3,
                       AZ + math.cos(a) * 1.3 * math.sin(rot), .07, 0xe8c060, .5, 5, 3)
    mundo.bola(AX, TOPO + 2.4, AZ, .24, 0x50e0ff, .9, 8, 5)
    col_ext(AX, AZ, .5, ytopo=TOPO + 3.8)
    # ---------- cachoeira + água na cratera ----------
    CX, CZ = CRATERA
    agua.torno(CX, -0.12, CZ, [(15.5, 0), (0, 0)], 0x2a9ad8, 0, 40)          # lagoa
    # queda da parede grande (topo, y=18) até a lagoa: fita curva em 3 trechos
    queda = [(33.0, 23.5, TOPO - .5), (32.5, 27.0, 11.0), (32.0, 30.5, 4.0), (31.5, 33.5, -0.1)]
    for (x0, z0, y0), (x1, z1, y1) in zip(queda, queda[1:]):
        for larg, cor, e in ((2.6, 0x9adcff, .35), (1.5, 0xd8f4ff, .6)):
            agua.quad((x0 - larg * .97, y0, z0 - larg * .24), (x0 + larg * .97, y0, z0 + larg * .24), (x1 + larg * .97, y1, z1 + larg * .24), (x1 - larg * .97, y1, z1 - larg * .24), cor, e)
    for i in range(14):                                                        # espuma no pé
        a = i * 2 * PI / 14
        bri.leque((31.5 + math.cos(a) * 2.6, .15, 33.5 + math.sin(a) * 2.6), (1, 0, 0), (0, 1, 0), .9, 0x9adcff, 0, 10)
    LM.luz(31.5, 3.0, 33.5)
    # ---------- decoração: árvores roxas, cristais, postes ----------
    arvore = G.get('arvore'); poste = G.get('poste')
    if arvore:
        for x, y, z, k in ((-16, BASE, -14, 1.4), (-26, BASE, 8, 1.25), (14, BASE, -16, 1.3),
                           (52, TOPO, -8, 1.15), (-18, 0, 34, 1.35), (-10, 0, 58, 1.2), (58, 0, 58, 1.1)):
            arvore(x, y, z, k, [0x9a5ae0, 0xb478f0, 0x7a48c8])
    if poste:
        for x, y, z in ((6, BASE, -12), (-14, BASE, 12), (40, TOPO, 16), (54, TOPO, 4),
                        (-6, 0, 44), (12, 0, 64), (44, 0, 60)):
            poste(x, z, y)
    for x, y, z, e in ((16, BASE, 10, 1.2), (-28, BASE, -12, 1.0), (56, TOPO, 12, 1.1),
                       (-24, 0, 52, .9), (62, 0, 40, .8)):
        cristal(x, y, z, 2.2 * e, 0x50e0ff)
        col_ext(x, z, .6 * e, ytopo=y + 2.2 * e)
