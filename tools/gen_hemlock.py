#!/usr/bin/env python3
"""HEMLOCK: ESTAÇÃO DEVO (v81, refeito do zero).
Gera: app/src/main/assets/g/hemlock.dmsh (malha com textura e luz pré-calculada, como o Neon City),
      app/src/main/assets/g/hemlock.json (colisão, checkpoints, ondas de luta) e as texturas t_hm_*.png (hemlock_tex.py).
Mesmas mecânicas do jogo (ondas travadas, checkpoints, barras de grind, parkour); só o mapa é novo.
Cada peça sólida é declarada UMA vez (solid): vira colisão E malha, então o que se vê é o que se pisa.
Eixos: x largura (-24..24), z profundidade (-32..32, o palco fica em +z), y altura. Via = y 0; plataformas 1,1; palco/teto do trem 3,3."""
import json, math, os, struct, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'g')
R = random.Random(81)
BLO, PAR, MUR, PIL, RAM, BAR = 0, 1, 2, 3, 4, 5
PH, SK, CE = 1.1, 3.3, 9.5          # plataforma, palco/trem, teto
BAT = {}; LIGHTS = []; BLK = []

# ---------------- malha ----------------
def face(tex, o, a, b, n, su, sv, off=(0, 0)):
    o = np.array(o, float); a = np.array(a, float); b = np.array(b, float)
    la, lb = np.linalg.norm(a), np.linalg.norm(b)
    if la < 1e-4 or lb < 1e-4: return
    nu = max(1, math.ceil(la / 2.5)); nv = max(1, math.ceil(lb / 2.5))
    V, I = BAT.setdefault(tex, ([], [])); base = len(V)
    for j in range(nv + 1):
        for i in range(nu + 1):
            fa, fb = i / nu, j / nv; p = o + a * fa + b * fb
            V.append([*p, *n, off[0] + fa * la / su, off[1] + fb * lb / sv])
    flip = np.dot(np.cross(a, b), n) < 0
    for j in range(nv):
        for i in range(nu):
            q = base + j * (nu + 1) + i; t = [q, q + 1, q + nu + 2, q, q + nu + 2, q + nu + 1]
            if flip: t = [t[0], t[2], t[1], t[3], t[5], t[4]]
            I.extend(t)

def box(x0, x1, y0, y1, z0, z1, tex, s=3.0, local=False, bottom=False):
    """tex: str ou dict com 'top','side' e/ou 'x+','x-','z+','z-','bot'; s: metros por textura (número ou (u,v))"""
    if y1 - y0 < 1e-4: return
    T = tex if isinstance(tex, dict) else {'top': tex, 'side': tex}
    su, sv = (s, s) if not isinstance(s, tuple) else s
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    def tx(k): return T.get(k, T.get('side', T.get('top')))
    L = (lambda a, b: (0, 0)) if local else None
    # topo
    face(T.get('top', tx('x+')), (x0, y1, z0), (dx, 0, 0), (0, 0, dz), (0, 1, 0), su, sv, (0, 0) if local else (x0 / su, z0 / sv))
    if bottom: face(T.get('bot', tx('x+')), (x0, y0, z0), (dx, 0, 0), (0, 0, dz), (0, -1, 0), su, sv)
    for k, xx, nx in (('x+', x1, 1), ('x-', x0, -1)):
        face(tx(k), (xx, y0, z0), (0, 0, dz), (0, dy, 0), (nx, 0, 0), su, sv, (0, 0) if local else (z0 / su, y0 / sv))
    for k, zz, nz in (('z+', z1, 1), ('z-', z0, -1)):
        face(tx(k), (x0, y0, zz), (dx, 0, 0), (0, dy, 0), (0, 0, nz), su, sv, (0, 0) if local else (x0 / su, y0 / sv))

def blk(kind, x0, x1, z0, z1, top, base=0.0):
    BLK.append(dict(k=kind, x=round((x0 + x1) / 2, 3), z=round((z0 + z1) / 2, 3), w=round(x1 - x0, 3), d=round(z1 - z0, 3),
                    h=round(top, 3), y0=round(base, 3), c=-14540254, t=1, s=0, r=0))

def solid(x0, x1, z0, z1, top, base, tex, s=3.0, kind=BLO, **kw):
    blk(kind, x0, x1, z0, z1, top, base); box(x0, x1, base, top, z0, z1, tex, s, **kw)

def light(x, y, z, rgb, I=1.0, Rr=10.0): LIGHTS.append((x, y, z, rgb, I, Rr))

EMIT = ('hm_neon', 'hm_lamp', 'hm_led', 'hm_ad', 'hm_sign')
def emissive(n): return n.startswith(EMIT)
def glow_of(n): return 1.0 if n.startswith(('hm_neon', 'hm_led', 'hm_lamp')) else (0.35 if n.startswith(('hm_sign', 'hm_ad')) else 0.0)

AMB = np.array((.27, .29, .38))
def export_mesh(path):
    L = np.array([[l[0], l[1], l[2], *l[3], l[4], l[5]] for l in LIGHTS], float)
    names = list(BAT); out = bytearray(b'DMSH' + struct.pack('<ii', 2, len(names))); tot = 0
    for n in names:
        V, I = BAT[n]; a = np.array(V, np.float32); P = a[:, :3].astype(float); N = a[:, 3:6].astype(float)
        if emissive(n): K = np.ones((len(a), 3))
        else:
            K = np.tile(AMB * (.80 + .30 * np.clip(N[:, 1:2], 0, 1) - .10 * np.abs(N[:, 0:1])), (1, 1))
            K = np.broadcast_to(K, (len(a), 3)).copy()
            for c0 in range(0, len(a), 4000):
                d = L[None, :, :3] - P[c0:c0 + 4000, None, :]; dist = np.linalg.norm(d, axis=2) + 1e-3
                ndl = np.clip(np.einsum('vlk,vk->vl', d / dist[:, :, None], N[c0:c0 + 4000]), 0, 1) * .7 + .3
                att = L[None, :, 6] / (1 + (dist / L[None, :, 7]) ** 2) * np.clip(1.6 - dist / (L[None, :, 7] * 2.2), 0, 1)
                K[c0:c0 + 4000] += np.einsum('vl,lc->vc', att * ndl, L[:, 3:6])
            K = np.clip(K, 0, 1.6)
        arr = np.concatenate([a, K.astype(np.float32)], 1).astype('<f4'); nb = n.encode()
        out += struct.pack('<H', len(nb)) + nb + struct.pack('<f', glow_of(n)) + struct.pack('<ii', len(a), len(I))
        out += arr.tobytes() + np.array(I, '<i4').tobytes(); tot += len(a)
    open(path, 'wb').write(out); return tot, len(out)

# ---------------- mapa ----------------
W, D = 24, 32
HALL = -22.0                      # o saguão vai de z=-32 até aqui
PITX = 10.0                       # a via vai de x=-10 a 10
STG = 23.0                        # frente do palco
TRK = (-6.4, 6.4)                 # eixos das duas vias

def shell():
    # chão do saguão (sólido, ladrilho azul-petróleo) e plataformas laterais
    solid(-W, W, -D, HALL, PH, 0, {'top': 'hm_floor', 'side': 'hm_concrete'}, 3.0)
    for sx in (-1, 1):
        xa, xb = sorted((sx * PITX, sx * 17.4))
        solid(xa, xb, HALL, 22.0, PH, 0, {'top': 'hm_floor', 'side': 'hm_concrete'}, 3.0)
        # faixa tátil na borda da plataforma
        e0, e1 = (PITX - .8, PITX) if sx > 0 else (-PITX, -PITX + .8)
        face('hm_tactile', (e0, PH + .01, HALL), (e1 - e0, 0, 0), (0, 0, 22 - HALL), (0, 1, 0), .8, 1.0)
        # frente da plataforma voltada para a via
        # (já desenhada pelo solid)
    # arquibancadas (plateia) a 3,3, com escada de acesso em cada lado
    for sx in (-1, 1):
        xa, xb = sorted((sx * 17.4, sx * W))
        solid(xa, xb, HALL, 22.0, SK, 0, {'top': 'hm_concrete', 'side': 'hm_tile'}, 2.4)
        face('hm_neon_m', (17.4 * sx - (.12 if sx > 0 else 0), SK - .22, HALL), (.12, 0, 0), (0, 0, 44), (0, 1, 0), 1, 1)
    # degraus platafora -> arquibancada (a cada 1,1 m): z -8..-5 nos dois lados
    for sx in (-1, 1):
        xa, xb = sorted((sx * 15.6, sx * 17.4)); solid(xa, xb, -9.0, -5.0, 2.2, PH, 'hm_concrete', 3.0)
    # degraus platafora -> palco, perto do palco
    for sx in (-1, 1):
        xa, xb = sorted((sx * PITX, sx * 17.4)); solid(xa, xb, 20.0, STG, 2.2, PH, {'top': 'hm_tactile', 'side': 'hm_concrete'}, (1.0, 1.0))
    # palco
    solid(-W, W, STG, D, SK, 0, {'top': 'hm_stage', 'side': 'hm_concrete', 'z-': 'hm_concrete'}, 3.0)
    face('hm_neon_m', (-W, SK - .05, STG - .12), (2 * W, 0, 0), (0, .05 + 0.0, 0), (0, 0, -1), 1, 1)
    box(-W, W, SK - .35, SK - .15, STG - .1, STG, 'hm_neon_m', 1.0)
    # escadinha do saguão para a via (centro)
    solid(-4, 4, HALL, HALL + 1.4, .73, 0, 'hm_floor', 3.0); solid(-4, 4, HALL + 1.4, HALL + 2.8, .37, 0, 'hm_floor', 3.0)
    # chão da via (visual): concreto + 2 leitos de trilho
    box(-PITX, PITX, 0, .02, HALL, STG, 'hm_pit', 4.0)
    face('hm_pit', (-PITX, .02, HALL), (2 * PITX, 0, 0), (0, 0, STG - HALL), (0, 1, 0), 4.0, 4.0, (0, 0))
    for tx in TRK:
        face('hm_bed', (tx - 2.2, .035, HALL), (4.4, 0, 0), (0, 0, STG - HALL), (0, 1, 0), 4.4, 4.4)
        for dx in (-.72, .72): box(tx + dx - .07, tx + dx + .07, .035, .22, HALL, STG, 'hm_concrete', 1.0)
    box(-.2, .2, .0, .12, HALL, STG, 'hm_neon_y', 1.0)     # linha de aviso no meio da via
    # paredes, fundo e teto (só visual: o muro de colisão é o border)
    for sx in (-1, 1):
        x0, x1 = (W, W + 1) if sx > 0 else (-W - 1, -W)
        box(x0, x1, 0, 4.4, -D, D, 'hm_tile', 2.4); box(x0, x1, 4.4, CE + 1.5, -D, D, 'hm_teal', 4.0)
        box(x0 - (0.1 if sx < 0 else 0), x1 + (0 if sx < 0 else 0), 4.3, 4.5, -D, D, 'hm_neon_c', 1.0) if False else None
    box(-W - 1, W + 1, 0, 4.4, -D - 1, -D, 'hm_tile', 2.4); box(-W - 1, W + 1, 4.4, CE + 1.5, -D - 1, -D, 'hm_teal', 4.0)
    box(-W - 1, W + 1, 0, CE + 1.5, D, D + 1, 'hm_concrete', 4.0)
    box(-W - 1, W + 1, CE, CE + 1.5, -D - 1, D + 1, 'hm_concrete', 4.0, bottom=True)
    # vigas do teto e luminárias
    for z in range(-28, 31, 8):
        box(-W, W, CE - 1.1, CE, z - .5, z + .5, 'hm_concrete', 3.0, bottom=True)
        for x in (-16, -6, 6, 16):
            box(x - 1.4, x + 1.4, CE - 1.15, CE - 1.1, z - .12, z + .12, 'hm_lamp', 1.0, bottom=True)
            light(x, CE - 1.5, z, (1.0, .95, .82), .55, 12)
    for sx in (-1, 1):                                    # faixa neon corrida ao longo da parede
        box(sx * (W - .08) - .06, sx * (W - .08) + .06, 4.35, 4.55, -D, D, 'hm_neon_c' if sx < 0 else 'hm_neon_m', 1.0)
        light(sx * 21, 5.2, 0, (.2, .9, 1.0) if sx < 0 else (1.0, .2, .9), .8, 22)

def columns():
    for z in (-16, -8, 0, 8, 16):
        for sx in (-1, 1):
            x = sx * 10.7
            solid(x - .45, x + .45, z - .45, z + .45, CE, 0, 'hm_tile', 2.4, kind=PIL)
            box(x - .5, x + .5, PH, PH + .12, z - .5, z + .5, 'hm_concrete', 1.0)
            c = 'hm_neon_m' if (z // 8) % 2 == 0 else 'hm_neon_c'
            for dz in (-.46, .46): box(x - .08 + (-.45 if sx > 0 else .45) * 0, x + .08, 1.6, 6.2, z + dz - .03, z + dz + .03, c, 1.0)
            rgb = (1.0, .25, .9) if c == 'hm_neon_m' else (.2, .9, 1.0)
            light(x, 3.5, z, rgb, .7, 9)
    # colunas do saguão
    for x in (-18, -9, 9, 18):
        solid(x - .6, x + .6, -28.6, -27.4, CE, PH, 'hm_tile', 2.4, kind=PIL)
        box(x - .65, x + .65, PH + 3.0, PH + 3.15, -28.65, -27.35, 'hm_neon_c', 1.0)

def hall_props():
    # catracas (sólidas, dão para pular/passar): grupos separados por vãos de 3 m
    for x in (-10.5, -7.5, 7.5, 10.5, -15.5, 15.5):
        solid(x - .35, x + .35, -26.8, -25.2, PH + 1.0, PH, {'top': 'hm_neon_g', 'side': 'hm_concrete'}, 1.0)
        box(x - .3, x + .3, PH + 1.0, PH + 1.04, -26.3, -25.7, 'hm_lamp', 1.0)
    # máquinas de bilhete e cartazes na parede do fundo
    for i, x in enumerate((-20, -14, 14, 20)):
        solid(x - .7, x + .7, -31.4, -30.6, PH + 2.1, PH, {'top': 'hm_concrete', 'side': 'hm_concrete', 'z+': 'hm_ad%d' % (1 + i % 3)}, 1.4)
    for i, x in enumerate((-8, 8)):
        box(x - 1.3, x + 1.3, 3.2, 5.0, -31.95, -31.8, 'hm_ad%d' % (1 + i), 2.6); box(x - 1.4, x + 1.4, 3.1, 5.1, -31.9, -31.8, 'hm_neon_m', 1.0)
    box(-5.5, 5.5, 6.0, 8.8, -31.9, -31.8, 'hm_sign_main', (11, 2.8))
    box(-5.7, 5.7, 5.9, 8.9, -31.85, -31.8, 'hm_neon_c', 1.0)
    light(0, 7, -29, (.4, 1.0, .9), 1.1, 14)
    for x in (-21, 21): box(x - .8, x + .8, 5.2, 5.9, -31.9, -31.8, 'hm_sign_exit', (1.6, .7))
    # bancos
    for x in (-3.5, 3.5):
        solid(x - 1.1, x + 1.1, -30.0, -29.4, PH + .5, PH, {'top': 'hm_neon_w', 'side': 'hm_concrete'}, 1.0)
    # placa de plataforma pendurada
    for sx in (-1, 1):
        box(sx * 13 - 1.6, sx * 13 + 1.6, 6.6, 7.6, -21.9, -21.8, 'hm_sign_plat', (3.2, 1.0))
    light(0, 3.5, -24, (.5, .9, 1.0), .7, 14)

def graffiti_and_ads():
    # grafite e cartazes nas paredes laterais (acima da arquibancada) e no fundo
    g = ['hm_graf1', 'hm_graf2', 'hm_graf3', 'hm_graf4']
    for sx in (-1, 1):
        xw = sx * (W - .06)
        for i, z in enumerate((-17, -3, 11)):
            t = g[(i + (0 if sx > 0 else 2)) % 4]
            face(t, (xw, 4.9, z - 4 if sx < 0 else z + 4), (0, 0, 8 if sx < 0 else -8), (0, 4.0, 0), (-sx, 0, 0), 8.0, 4.0)
            light(sx * 20, 7.0, z, (1.0, .55, 1.0) if i % 2 == 0 else (.4, 1, .6), .45, 9)
        for i, z in enumerate((-10, 4, 18)):
            box(xw - (0 if sx < 0 else .2) - (0.0), xw + (0.2 if sx < 0 else 0), 1.2 + SK - 1.1, 2.1 + SK + .6, z - 1.0, z + 1.0, {'top': 'hm_neon_w', 'side': 'hm_ad%d' % (1 + (i + (sx > 0)) % 3), 'x+': 'hm_ad%d' % (1 + (i + 1) % 3), 'x-': 'hm_ad%d' % (1 + (i + 2) % 3)}, (2.0, 2.4)) if False else None
    # fundo atrás do palco: tubulação
    for x in range(-22, 23, 4):
        box(x - .15, x + .15, 0, 11, D - .35, D - .05, 'hm_concrete', 2.0)

def train():
    z = -20.0; cars = []
    for i in range(4):
        z0, z1 = z, z + 10.0; z = z1 + .7; cars.append((z0, z1))
        xa, xb = TRK[0] - 2.8, TRK[0] + 2.8
        # colisão: corpo inteiro; visual: lateral com janelas/porta + saia + teto
        blk(BLO, xa, xb, z0, z1, SK, 0)
        box(xa, xb, 0, .3, z0, z1, 'hm_concrete', 1.0)
        side = {'top': 'hm_roof', 'x+': 'hm_train', 'x-': 'hm_train', 'z+': 'hm_roof', 'z-': 'hm_roof'}
        # a lateral usa a textura inteira por vagão (u ao longo do vagão, v na altura)
        box(xa, xb, .3, SK, z0, z1, side, (10.0, SK - .3), local=True)
        box(xa - .02, xb + .02, SK - .02, SK + .0, z0, z1, 'hm_roof', 4.0)
        for dz in (2.5, 7.5): solid(TRK[0] - 1.0, TRK[0] + 1.0, z0 + dz - .7, z0 + dz + .7, SK + .4, SK, {'top': 'hm_vent', 'side': 'hm_vent'}, 1.4)
        box(TRK[0] - .05, TRK[0] + .05, SK, SK + .02, z0 + .2, z1 - .2, 'hm_neon_c', 1.0)
        for dz in (2.5, 7.5):
            light(xb + .8, 2.0, z0 + dz, (1.0, .85, .55), .7, 6); light(xa - .8, 2.0, z0 + dz, (1.0, .85, .55), .7, 6)
    # farol do último vagão virado para o palco
    box(TRK[0] - 1.0, TRK[0] + 1.0, 1.0, 1.4, cars[-1][1], cars[-1][1] + .05, 'hm_lamp', 1.0)
    # degraus para subir no trem: caixote a 2,2 em cima da plataforma esquerda
    solid(-11.4, -10.0, -14.0, -12.0, 2.2, PH, {'top': 'hm_tactile', 'side': 'hm_concrete'}, (1.0, 1.0))
    solid(-11.4, -10.0, 4.0, 6.0, 2.2, PH, {'top': 'hm_tactile', 'side': 'hm_concrete'}, (1.0, 1.0))

def rails():
    # barras de grind: colisão do jogo (BAR) + corrimão visível
    for (x, z, w) in ((2.0, -15.0, 5.0), (5.5, 3.0, 5.0), (2.0, 17.0, 5.0)):
        h = 1.0
        BLK.append(dict(k=BAR, x=x, z=z, w=w, d=.2, h=h, y0=0, c=-14540254, t=0, s=0, r=0))
        box(x - w / 2, x + w / 2, h - .10, h + .03, z - .06, z + .06, 'hm_neon_y', 1.0)
        for s in (-1, 1): box(x + s * w / 2 - .07, x + s * w / 2 + .07, 0, h + .12, z - .07, z + .07, 'hm_concrete', 1.0)
        light(x, h + .6, z, (1.0, .85, .3), .5, 6)

def crowd_and_stage():
    glow = ['hm_neon_g', 'hm_neon_y', 'hm_neon_m', 'hm_neon_c']
    for sx in (-1, 1):
        for row, xx in enumerate((18.8, 20.4, 22.0)):
            z = -20.0
            while z < 21:
                if not (abs(z + 7) < 2.2 and row == 0):            # deixa livre o acesso da escada
                    x = sx * xx + R.uniform(-.18, .18); zz = z + R.uniform(-.15, .15); h = R.uniform(1.55, 1.9)
                    box(x - .27, x + .27, SK, SK + h - .28, zz - .17, zz + .17, 'hm_crowd', 0.6)
                    box(x - .15, x + .15, SK + h - .28, SK + h + .02, zz - .15, zz + .15, 'hm_crowd', 0.6)
                    if R.random() < .26:
                        ax = x + R.choice((-.38, .38)); box(ax - .05, ax + .05, SK + h - .5, SK + h + .5, zz - .05, zz + .05, R.choice(glow), 1.0)
                z += R.uniform(.95, 1.25)
    for x, rgb in ((-18, (1, .2, 1)), (18, (.2, .9, 1)), (-20, (.6, .3, 1)), (20, (1, .3, .8))):
        for z in (-12, 4, 16): light(x, SK + 2.2, z, rgb, .6, 8)
    # palco: tela LED, treliça, caixas de som, bateria
    box(-11.2, 11.2, 4.3, 9.1, D - .22, D - .06, 'hm_led', (22.4, 4.8)); box(-11.5, 11.5, 4.1, 4.3, D - .3, D - .04, 'hm_neon_m', 1.0); box(-11.5, 11.5, 9.1, 9.3, D - .3, D - .04, 'hm_neon_c', 1.0)
    box(-22, 22, 8.6, 8.9, 26.0, 26.4, 'hm_truss', (2.0, 0.3)); box(-22, 22, 8.9, 9.0, 25.9, 26.5, 'hm_neon_m', 1.0, bottom=True)
    for x in (-21.5, 21.5): box(x - .2, x + .2, SK, 8.9, 25.9, 26.5, 'hm_truss', (.5, 2.0))
    for i, x in enumerate(range(-18, 19, 6)):
        box(x - .3, x + .3, 8.2, 8.6, 26.0, 26.4, 'hm_lamp', 1.0)
        light(x, 7.6, 26.2, [(1, .2, .9), (.3, .8, 1), (.7, .3, 1)][i % 3], 1.0, 13)
    for sx in (-1, 1):
        for k, (h0, h1) in enumerate(((SK, SK + 3.0), (SK + 3.0, SK + 5.4))):
            w = 2.4 - k * .3
            solid(sx * 14 - w / 2, sx * 14 + w / 2, 29.0, 31.0, h1, h0, {'top': 'hm_vent', 'side': 'hm_vent', 'z-': 'hm_vent'}, 1.2)
            box(sx * 14 - w / 2 + .15, sx * 14 + w / 2 - .15, h0 + .3, h1 - .3, 28.96, 29.0, 'hm_neon_m' if k == 0 else 'hm_neon_c', 1.0)
    solid(-3.0, 3.0, 28.6, 31.2, SK + .6, SK, {'top': 'hm_stage', 'side': 'hm_concrete'}, 2.0)
    for dx, dz, hh in ((-1.5, 0, .9), (1.5, 0, .9), (0, 1.0, 1.1), (-2.2, .8, .7), (2.2, .8, .7)):
        box(dx - .4, dx + .4, SK + .6, SK + .6 + hh, 29.4 + dz - .4, 29.4 + dz + .4, 'hm_neon_m', 1.0)
    box(-.05, .05, SK, SK + 1.7, 26.0, 26.1, 'hm_truss', 1.0)
    light(0, SK + 3, 27, (1, .35, .95), 1.3, 14); light(0, SK + 5, 30, (.3, .9, 1), 1.0, 14)
    box(-2.2, 2.2, 9.1, 9.8, D - .2, D - .06, 'hm_sign_hem', (4.4, 0.7))

def build():
    shell(); columns(); hall_props(); graffiti_and_ads(); train(); rails(); crowd_and_stage()
    # luz da via (arena): holofotes frios
    for z in (-14, -2, 10, 20): light(4, 6.5, z, (.55, .8, 1.0), .6, 13)
    lv = dict(name='HEMLOCK: ESTAÇÃO DEVO', floor=0, border=True, sizeW=2 * W, sizeD=2 * D, wallColor=-14540254, mesh='g/hemlock.dmsh', blocks=BLK,
              cps=[dict(x=3.5, z=-12.0, y=0, yaw=0), dict(x=3.5, z=12.0, y=0, yaw=0), dict(x=13.5, z=18.0, y=PH, yaw=0)],
              spawn=dict(x=0, z=-29.0, y=PH, yaw=0), goal=dict(x=0, z=28.0, y=SK, yaw=0), goalR=3.0,
              waves=[dict(x=3.5, z=-7.0, y=0, r=5.5, lock=True, rounds=[[2, 0], [3, 0], [2, 1]]),
                     dict(x=3.5, z=8.0, y=0, r=5.5, lock=True, rounds=[[3, 1], [2, 2]]),
                     dict(x=0, z=27.5, y=SK, r=5.0, lock=True, rounds=[[3, 1], [2, 2], [4, 2]])])
    return lv

if __name__ == '__main__':
    import hemlock_tex; hemlock_tex.build_all()
    lv = build(); os.makedirs(G, exist_ok=True)
    json.dump(lv, open(os.path.join(G, 'hemlock.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
    print('malha:', export_mesh(os.path.join(G, 'hemlock.dmsh')), 'colisão:', len(BLK), 'luzes:', len(LIGHTS), 'lotes:', len(BAT))
