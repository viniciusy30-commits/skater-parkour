# -*- coding: utf-8 -*-
"""Modelos mais detalhados do jardim (v90). aplicar(G) redefine as funções do gerador.
Códigos de brilho (o 10º número do vértice) que o shader do jogo anima:
  .52-.54 água (ondula e brilha)      .069-.073 folhagem (balança)       .10-.14 ponta de capim (balança mais no alto)
  .85 cristal (pulsa)                 .905-.915 vagalume (flutua)"""
import math
import numpy as np

AGUA = .53; FOLHA = .071; CAPIM0 = .10; CAPIM1 = .14; CRISTAL = .85; VAGALUME = .91


def aplicar(G):
    R = G['R']; mundo = G['mundo']; bri = G['bri']; mul = G['mul']; PI = math.pi
    col_ext = G['col_ext']; viga = G['viga']; TOPO = G['TOPO']

    def mix(a, b, t):
        return (int((a >> 16 & 255) * (1 - t) + (b >> 16 & 255) * t) << 16) | (int((a >> 8 & 255) * (1 - t) + (b >> 8 & 255) * t) << 8) | int((a & 255) * (1 - t) + (b & 255) * t)

    def blob(x, y, z, r, c, sy=.82, e=FOLHA, seg=7):
        mundo.torno(x, y, z, [(max(0, r * math.cos((i / 4 - .5) * PI)) if 0 < i < 4 else 0, r * sy * math.sin((i / 4 - .5) * PI)) for i in range(5)], c, e, seg, jit=.13)

    def blade(m, x, y, z, h, c, ang, w=.03):
        """lâmina de capim: um triângulo, base presa ao chão e ponta que balança"""
        dx, dz = math.cos(ang), math.sin(ang)
        a = (x - dx * w, y, z - dz * w); b = (x + dx * w, y, z + dz * w)
        t = (x + math.cos(ang + 1.57) * h * .25, y + h, z + math.sin(ang + 1.57) * h * .25)
        m.vert(a, mul(c, .72), CAPIM0, (0, 1, 0)); m.vert(b, mul(c, .72), CAPIM0, (0, 1, 0)); m.vert(t, c, CAPIM1, (0, 1, 0))

    G['blade'] = blade; G['blob'] = blob; G['mix'] = mix

    # ---------------- árvore ----------------
    def arvore(x, y, z, k, cores, rosa=None):
        col_ext(x, z, .3 * k)
        if rosa is None: rosa = (cores[0] >> 16) > 200
        casca = [0x6a4034, 0x5c3628, 0x74483a]
        for i in range(6):   # raízes aparentes
            a = i * 2 * PI / 6 + R.uniform(-.3, .3)
            mundo.tri((x + math.cos(a) * .5 * k, y, z + math.sin(a) * .5 * k), (x + math.cos(a + .3) * .17 * k, y + .38 * k, z + math.sin(a + .3) * .17 * k),
                      (x + math.cos(a - .3) * .17 * k, y + .38 * k, z + math.sin(a - .3) * .17 * k), R.choice(casca))
        mundo.torno(x, y, z, [(.27 * k, 0), (.2 * k, .25 * k), (.15 * k, .8 * k), (.12 * k, 1.4 * k), (.1 * k, 1.8 * k), (0, 1.85 * k)], R.choice(casca), 0, 10, jit=.05)
        for i in range(7):   # veios da casca
            a = R.uniform(0, 2 * PI); h = R.uniform(.2, 1.2) * k
            mundo.caixa(x + math.cos(a) * .15 * k, y + h, z + math.sin(a) * .15 * k, .03 * k, R.uniform(.25, .5) * k, .03 * k, mul(0x6a4034, .72), 0, a)
        cx, cy, cz = x, y + 2.2 * k, z
        for i in range(3):   # galhos
            a = i * 2 * PI / 3 + R.uniform(-.4, .4)
            viga(mundo, (x, y + 1.35 * k, z), (x + math.cos(a) * .75 * k, y + 2.0 * k, z + math.sin(a) * .75 * k), .09 * k, .09 * k, 0x6a4034)
        # copa em camadas: sombra embaixo, luz em cima
        for n in range(16):
            a = R.uniform(0, 2 * PI); rr = R.uniform(0, .85) * k; dy = R.uniform(-.45, .75) * k
            t = (dy / k + .45) / 1.2
            c = mul(R.choice(cores), .78 + .34 * t)
            blob(cx + math.cos(a) * rr, cy + dy, cz + math.sin(a) * rr, R.uniform(.34, .6) * k, c)
        for i in range(3): blob(cx + R.uniform(-.3, .3) * k, cy + R.uniform(.7, 1.0) * k, cz + R.uniform(-.3, .3) * k, R.uniform(.3, .42) * k, mul(R.choice(cores), 1.12))
        if rosa:
            for i in range(20):   # flores de cerejeira que brilham de leve
                a = R.uniform(0, 2 * PI); b = R.uniform(-.2, 1.0); rr = (1 - b * .3) * .9 * k
                mundo.bola(cx + math.cos(a) * rr * R.uniform(.5, 1), cy + b * .8 * k, cz + math.sin(a) * rr * R.uniform(.5, 1), .07 * k, R.choice([0xffd0e4, 0xffe8f0, 0xff9cc4]), .4, 5, 3)
            for i in range(26):   # pétalas no chão
                a = R.uniform(0, 2 * PI); rr = R.uniform(.3, 1.5) * k
                mundo.caixa(x + math.cos(a) * rr, y + .012, z + math.sin(a) * rr, .08, .006, .05, R.choice([0xffc0d8, 0xffa8c8, 0xffe0ec]), 0, a)
        else:
            for i in range(7):   # frutinhas
                a = R.uniform(0, 2 * PI); rr = R.uniform(.35, .8) * k
                mundo.bola(cx + math.cos(a) * rr, cy + R.uniform(-.3, .4) * k, cz + math.sin(a) * rr, .06 * k, R.choice([0xf04040, 0xff9030, 0xffd040]), .15, 6, 4)

    # ---------------- moita com flores de verdade ----------------
    def flor(x, y, z, k=1.0, tipo=None):
        c = R.choice([0xff90b0, 0xffd860, 0xffffff, 0xb090ff, 0xff7a6a, 0x80c8ff])
        tipo = R.randint(0, 2) if tipo is None else tipo
        h = R.uniform(.22, .42) * k
        mundo.tri((x - .008 * k, y, z), (x + .008 * k, y, z), (x, y + h, z), 0x3f8a44)
        mundo.tri((x, y + h * .35, z), (x + .09 * k, y + h * .5, z + .03 * k), (x, y + h * .42, z), 0x4a9a4a)
        if tipo == 0:   # margarida: 6 pétalas em triângulo
            for i in range(6):
                a0 = i * PI / 3; a1 = a0 + PI / 3
                mundo.tri((x, y + h, z), (x + math.cos(a0) * .07 * k, y + h + .01, z + math.sin(a0) * .07 * k), (x + math.cos(a1) * .07 * k, y + h + .01, z + math.sin(a1) * .07 * k), c, .35)
            mundo.tri((x - .02 * k, y + h + .012, z), (x + .02 * k, y + h + .012, z), (x, y + h + .012, z + .025 * k), 0xffe070, .4)
        elif tipo == 1:   # sininho
            mundo.torno(x, y + h - .06 * k, z, [(0, .1 * k), (.05 * k, .1 * k), (.09 * k, 0)], c, .35, 5)
        else:   # tulipa
            mundo.torno(x, y + h - .02 * k, z, [(.015 * k, 0), (.06 * k, .05 * k), (0, .15 * k)], c, .35, 5)

    def moita(x, y, z, k=1, flor_=True):
        base = R.choice([[0x3f9a50, 0x55b060, 0x2f8048], [0x4aa858, 0x62bc6c, 0x378c4c]])
        for i in range(7):
            a = R.uniform(0, 2 * PI); rr = R.uniform(0, .3) * k
            blob(x + math.cos(a) * rr, y + R.uniform(.08, .3) * k, z + math.sin(a) * rr, R.uniform(.15, .27) * k, mul(R.choice(base), R.uniform(.9, 1.15)), .75, FOLHA, 6)
        for i in range(8): blade(mundo, x + R.uniform(-.3, .3) * k, y, z + R.uniform(-.3, .3) * k, R.uniform(.2, .4) * k, R.choice(base), R.uniform(0, 6.28), .035)
        if flor_:
            for i in range(R.randint(3, 6)):
                a = R.uniform(0, 2 * PI); flor(x + math.cos(a) * .3 * k, y + .12 * k, z + math.sin(a) * .3 * k, k)

    # ---------------- capim e flores soltas ----------------
    def tufos(I, y, n, evitar):
        cx, cz, a, b = I; EXP = G['EXP']; k = 0
        cores = [0x3f8a44, 0x4c9a4a, 0x5cae54, 0x3a7a3c, 0x72b85a]
        while k < n:
            x, z = cx + R.uniform(-a, a), cz + R.uniform(-b, b)
            if (abs((x - cx) / a) ** EXP + abs((z - cz) / b) ** EXP) > .8 or evitar(x, z): continue
            k += 1
            for j in range(4): blade(mundo, x + R.uniform(-.1, .1), y, z + R.uniform(-.1, .1), R.uniform(.1, .26), R.choice(cores), R.uniform(0, 6.28), R.uniform(.022, .04))
            if k % 4 == 0: flor(x, y, z, .8)

    # ---------------- pedra com musgo ----------------
    def pedra_grande(x, z, r, y=None):
        y = TOPO if y is None else y
        col_ext(x, z, r * .85)
        cor = R.choice([0x8a7a78, 0x7a6c6c, 0x9a8c88, 0x84788a])
        mundo.torno(x, y - .06, z, [(r * .86, 0), (r * 1.04, .35 * r), (r * .82, .88 * r), (r * .42, 1.18 * r), (0, 1.26 * r)], cor, 0, 7, jit=.16, sx=1.12, sz=.92)
        for i in range(3):   # facetas mais claras
            a = R.uniform(0, 2 * PI)
            mundo.bola(x + math.cos(a) * r * .5, y + r * R.uniform(.3, .8), z + math.sin(a) * r * .5, r * .42, mul(cor, R.uniform(1.05, 1.2)), 0, 6, 4, .7)
        mundo.torno(x, y + r * .72, z, [(r * .62, 0), (r * .5, .22 * r), (0, .3 * r)], 0x4f9a50, FOLHA, 8, jit=.2)   # musgo no topo
        for i in range(5): blade(mundo, x + R.uniform(-r, r) * .5, y + r * .8, z + R.uniform(-r, r) * .5, R.uniform(.1, .22), 0x5cae54, R.uniform(0, 6.28))
        for i in range(4):
            a = R.uniform(0, 2 * PI); rr = r * R.uniform(1.1, 1.6)
            mundo.bola(x + math.cos(a) * rr, y + .03, z + math.sin(a) * rr, R.uniform(.05, .11), R.choice([0xa89fb2, 0x8a8094, 0xb8b0c0]), 0, 5, 3, .6)

    def laje(x, z, r=.34, y=None):
        y = TOPO if y is None else y
        c = R.choice([0xb8b0c0, 0xa89fb2, 0xc4bccb])
        mundo.torno(x, y, z, [(r, 0), (r * .9, .05), (r * .86, .06), (0, .06)], c, 0, 9, jit=.1)
        mundo.torno(x, y, z, [(r * 1.05, -.03), (r, 0)], mul(c, .62), 0, 9, jit=.1)
        if R.random() < .5: blade(mundo, x + r * .7, y + .05, z, .09, 0x5cae54, R.uniform(0, 6))

    # ---------------- lampião e poste ----------------
    def lampiao(x, y, z):
        mundo.caixa(x, y + .05, z, .22, .06, .22, 0x2e2630)
        mundo.torno(x, y + .08, z, [(.1, 0), (.13, .03), (.1, .06)], 0x4a3a50, 0, 8)
        for sx in (-1, 1):
            for sz in (-1, 1): mundo.caixa(x + sx * .075, y + .19, z + sz * .075, .018, .2, .018, 0x2e2630)
        mundo.caixa(x, y + .19, z, .12, .18, .12, 0xffd890, .8)     # vidro aceso
        mundo.bola(x, y + .19, z, .05, 0xfff4c8, .9, 6, 4)
        mundo.torno(x, y + .28, z, [(.19, 0), (.15, .04), (.07, .11), (0, .15)], 0x2e2630, 0, 6)
        mundo.bola(x, y + .45, z, .03, 0xe8c060, .5, 5, 3)
        bri.leque((x, y + .19, z), (1, 0, 0), (0, 1, 0), .8, 0x5a3a14, 0, 12); bri.leque((x, y + .19, z), (0, 0, 1), (0, 1, 0), .8, 0x5a3a14, 0, 12)
        bri.leque((x, y + .19, z), (1, 0, 0), (0, 0, 1), .6, 0x3a260e, 0, 12)

    def poste(x, z, y=None):
        y = TOPO if y is None else y
        mundo.torno(x, y, z, [(.14, 0), (.14, .08), (.09, .14), (.055, .3), (.045, .5), (.04, 1.6), (.07, 1.64), (.07, 1.68), (0, 1.68)], 0x3a3040, 0, 8)
        for h in (.5, 1.0): mundo.torno(x, y + h, z, [(.06, 0), (.065, .03), (.045, .06)], 0xc8a060, 0, 8)
        mundo.caixa(x + .12, y + 1.62, z, .24, .035, .035, 0x3a3040)
        mundo.torno(x + .22, y + 1.52, z, [(0, 0), (.015, .06)], 0x3a3040, 0, 4)
        lampiao(x + .22, y + 1.32, z)
        # hera enrolada
        for i in range(10):
            h = .25 + i * .13
            mundo.bola(x + math.cos(i * 1.4) * .055, y + h, z + math.sin(i * 1.4) * .055, .035, R.choice([0x58a850, 0x3f8a44]), FOLHA, 5, 3, .6)
        col_ext(x, z, .12)

    def banco(x, z, ang=0, y=None):
        y = TOPO if y is None else y; co, si = math.cos(ang), math.sin(ang)
        P = lambda lx, lz: (x + lx * co - lz * si, z + lx * si + lz * co)
        for i in range(4):   # ripas do assento
            px, pz = P(0, -.16 + i * .105); mundo.caixa(px, y + .44, pz, 1.55, .04, .09, mul(0x9a6a46, R.uniform(.92, 1.08)), 0, ang)
        for j in range(3):   # ripas do encosto
            px, pz = P(0, -.2); mundo.caixa(px, y + .62 + j * .12, pz - 0, 1.55, .08, .035, mul(0x8a5a3c, R.uniform(.92, 1.08)), 0, ang)
        for sx in (-.68, .68):
            px, pz = P(sx, 0); mundo.caixa(px, y + .21, pz, .07, .42, .4, 0x2e2630, 0, ang)           # perna de ferro
            px, pz = P(sx, -.2); mundo.caixa(px, y + .62, pz, .06, .42, .05, 0x2e2630, 0, ang)
            px, pz = P(sx, 0); mundo.caixa(px, y + .58, pz, .07, .05, .38, 0x2e2630, 0, ang)          # braço
            mundo.bola(px, y + .62, pz + 0, .04, 0xc8a060, 0, 5, 3)
        px, pz = P(.35, .02); mundo.caixa(px, y + .48, pz, .4, .06, .3, 0xc0485a, 0, ang + .1)         # almofada
        if abs(math.sin(ang)) < .5: col_ext(x, z, .8, .3)
        else: col_ext(x, z, .3, .8)

    # ---------------- lago com lírios ----------------
    def lago(x, y, z, r):
        mundo.torno(x, y + .01, z, [(r, 0), (0, .004)], 0x3a9ccc, AGUA, 24)
        mundo.torno(x, y + .012, z, [(r * .55, 0), (0, .002)], 0x2a7ab0, AGUA, 18)
        n = int(r * 16)
        for i in range(n):
            a = i * 2 * PI / n + R.uniform(-.05, .05); rr = r * R.uniform(.98, 1.08)
            mundo.bola(x + math.cos(a) * rr, y + .05, z + math.sin(a) * rr, R.uniform(.1, .2), R.choice([0xb0a8b8, 0x908898, 0xc8c0cc, 0x9a90a2]), 0, 7, 4, .7)
        for i in range(4):
            a = R.uniform(0, 2 * PI); rr = R.uniform(.1, .6) * r
            px, pz = x + math.cos(a) * rr, z + math.sin(a) * rr
            mundo.torno(px, y + .03, pz, [(.2, 0), (.19, .006), (0, .006)], 0x3f9a50, 0, 10)
            if i % 2 == 0:
                for j in range(6):
                    b = j * PI / 3
                    mundo.torno(px + math.cos(b) * .05, y + .05, pz + math.sin(b) * .05, [(.03, 0), (.045, .06), (0, .12)], 0xff90c0, .45, 4)
        for i in range(5):   # taboas
            a = R.uniform(.3, 2 * PI - .3); px, pz = x + math.cos(a) * r * 1.05, z + math.sin(a) * r * 1.05
            for j in range(3): mundo.caixa(px + R.uniform(-.04, .04), y + .2 + j * .08, pz, .025, .45 + j * .08, .025, 0x6a8a3a)
            mundo.bola(px, y + .72, pz, .05, 0x6a3a24, 0, 6, 4, 1.8)

    for nome, f in dict(arvore=arvore, moita=moita, flor=flor, tufos=tufos, pedra_grande=pedra_grande, laje=laje, lampiao=lampiao, poste=poste, banco=banco, lago=lago).items():
        G[nome] = f
