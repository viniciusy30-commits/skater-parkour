# -*- coding: utf-8 -*-
"""Texturas dos planetas (mapas equiretangulares, sem emenda) -> assets/g/ceu_*.jpg. Uso: python3 ceu_texturas.py"""
import os, math, numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g')
W, H = 1024, 512
lon, lat = np.meshgrid((np.arange(W) / W) * 2 * np.pi, (0.5 - (np.arange(H) + .5) / H) * np.pi)
P = np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], -1).astype('f4')


def ruido(p, s):
    r = np.random.RandomState(s).rand(64, 64, 64).astype('f4')
    i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); v = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                v = v + w * r[(i[..., 0] + dx) & 63, (i[..., 1] + dy) & 63, (i[..., 2] + dz) & 63]
    return v


def fbm(p, oct=7, s=1):
    v, a, t = 0, .5, 0
    for o in range(oct):
        v = v + a * ruido(p * 2 ** o + o * 7.3, s + o); t += a; a *= .55
    return v / t


def rampa(v, *paradas):
    x = [a for a, _ in paradas]
    return np.stack([np.interp(v, x, [(c >> s) & 255 for _, c in paradas]) for s in (16, 8, 0)], -1)


def misturar(a, cor, m):
    m = np.clip(m, 0, 1)[..., None]
    return a * (1 - m) + np.array([(cor >> s) & 255 for s in (16, 8, 0)]) * m


def crateras(img, n, rmin, rmax, seed, raios=0):
    r = np.random.RandomState(seed)
    irr = (fbm(P * 14, 4, seed) - .5)
    for k in range(n):
        c = r.randn(3); c /= np.linalg.norm(c)
        rad = rmin * (rmax / rmin) ** (r.rand() ** 3)
        d = np.sqrt(np.maximum(0, 2 - 2 * (P @ c.astype('f4')))) / rad + irr * .5
        fundo = np.clip(1 - d, 0, 1) ** .3 * (d < 1)
        borda = np.exp(-((d - 1.05) / .16) ** 2)
        lado = np.tanh(((P - c) @ np.array((-.7, .6, .3), 'f4')) / rad * 1.5)        # relevo pintado
        img = img * (1 - .16 * fundo + .28 * borda * -lado + .2 * fundo * lado + .1 * borda)[..., None]
        if k < raios:
            u = np.cross(c, (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(c, u)
            ang = np.arctan2((P @ v.astype('f4')), (P @ u.astype('f4')))
            risco = np.clip(ruido(np.stack([np.cos(ang) * 9, np.sin(ang) * 9, d * .15], -1), k) - .52, 0, 1) * 2.2
            img = img + (risco * np.exp(-d / 6) * (d > 1) * 90)[..., None]
    return img


def salvar(nome, img):
    Image.fromarray(np.clip(img, 0, 255).astype('uint8')).save(os.path.join(OUT, 'ceu_%s.jpg' % nome), quality=90)
    print(nome)


def dobrar(esc, forca, s):
    q = np.stack([fbm(P * esc + k * 5.1, 5, s + k) for k in range(3)], -1) - .5
    return P + q * forca


# Lua: planaltos claros, mares escuros, crateras com raios
m = fbm(dobrar(2, .5, 3) * 1.7, 6, 11)
img = rampa(fbm(P * 9, 6, 2), (0, 0x8d8a86), (.5, 0xc2bfb8), (1, 0xece8df))
img = misturar(img, 0x5e6068, np.clip((.47 - m) * 14, 0, .85))
salvar('lua', crateras(img, 500, .008, .22, 4, 7))
# Mercúrio
img = rampa(fbm(dobrar(3, .4, 8) * 4, 7, 5), (.2, 0x66594f), (.5, 0x9a8d80), (.8, 0xc9bcae))
salvar('mercurio', crateras(img, 650, .007, .2, 9, 4))
# Vênus: nuvens espessas em redemoinho
q = dobrar(1.5, 1.1, 20); q = q * np.array((1.4, 4.0, 1.4), 'f4')
salvar('venus', rampa(fbm(q, 7, 21), (.3, 0xb87a3a), (.45, 0xdba95e), (.55, 0xf0cf8c), (.7, 0xfdf0c8)))
# Terra: oceanos, continentes, desertos, gelo e nuvens
h = fbm(dobrar(2.2, .65, 30) * 1.8, 8, 31)
terra = rampa(fbm(P * 6, 6, 32), (.3, 0x1f5a30), (.5, 0x4a7a38), (.62, 0x9a8a50), (.75, 0xc9aa72))
terra = terra * (.8 + .5 * fbm(P * 24, 5, 33))[..., None]
mar = rampa(h, (.3, 0x061d52), (.47, 0x0b3a86), (.505, 0x2390b8))
img = np.where((h > .51)[..., None], terra, mar)
gelo = np.clip((np.abs(lat) + (fbm(P * 8, 5, 34) - .5) * .6 - 1.17) * 12, 0, 1)
img = misturar(img, 0xf2f8ff, gelo)
n = fbm(dobrar(3.0, 1.2, 35) * np.array((2.2, 3.6, 2.2), 'f4'), 8, 36)
salvar('terra', misturar(img, 0xffffff, np.clip((n - .5) * 4.2, 0, .93)))
# Marte: ferrugem, planícies escuras, cânion, vulcões e calotas
a = fbm(dobrar(2, .7, 40) * 2.2, 8, 41)
img = rampa(a, (.3, 0x5e2f24), (.44, 0x9a4a2e), (.52, 0xc4683a), (.68, 0xe59a62))
img = img * (.82 + .4 * fbm(P * 20, 5, 42))[..., None]
canion = np.exp(-(((lat + .12 + (fbm(P * 5, 6, 43) - .5) * .5) / .022) ** 2)) * np.clip(np.sin(lon * 1.0 + 1) * 3 - 1.2, 0, 1)
img = misturar(img, 0x3d1c16, canion * .85)
img = crateras(img, 220, .008, .09, 44)
salvar('marte', misturar(img, 0xfaf2ea, np.clip((np.abs(lat) + (fbm(P * 11, 5, 45) - .5) * .35 - 1.22) * 16, 0, 1)))
# Júpiter: faixas turbulentas, tempestades ovais e a grande mancha
t = fbm(dobrar(4, .5, 50) * np.array((4, 14, 4), 'f4'), 7, 51) - .5
t2 = fbm(P * np.array((9, 3, 9), 'f4'), 6, 52) - .5
y = lat / (np.pi / 2)
ys = y + t * .11 + t2 * .025


def tempestade(y_, lo, la, rx, ry, giro):
    dx = np.angle(np.exp(1j * (lon - lo))) / rx; dy = (lat - la) / ry
    r = np.sqrt(dx * dx + dy * dy)
    ang = giro * np.exp(-r * r)
    return y_ + (dx * np.sin(ang) * ry + dy * (np.cos(ang) - 1) * ry) * 2.2 * np.exp(-r * r * .4), r


ys, rm = tempestade(ys, 1.6, -.38, .27, .12, 3.6)
img = rampa(ys, (-1, 0x5a5460), (-.72, 0x8a7a74), (-.56, 0xc7ab8e), (-.46, 0x9a6a4e), (-.36, 0xf0e2c8), (-.24, 0xf7ecd6), (-.17, 0xb8734a),
            (-.09, 0xd9a878), (-.01, 0xfaf0da), (.07, 0xe8cfa8), (.14, 0xa8603e), (.21, 0xc98e62), (.3, 0xf4e6cc), (.4, 0xc09a7c),
            (.48, 0xe0c8a8), (.58, 0x96786a), (.72, 0xa89080), (1, 0x585260))
img = img * (.9 + .22 * fbm(dobrar(8, .25, 53) * np.array((10, 34, 10), 'f4'), 5, 54))[..., None]
redem = fbm(np.stack([rm * 9, np.angle(np.exp(1j * (lon - 1.6))) * 3 + rm * 7, lat * 6], -1), 4, 55)
img = misturar(img, 0xb4492c, np.clip((1 - rm) * 3, 0, 1) * (.75 + redem * .5))
img = misturar(img, 0xf8ead2, np.exp(-((rm - 1.12) / .14) ** 2) * .8)
for i in range(9):
    _, r = tempestade(y, i * .7 + .3, -.72 + .03 * (i % 3), .06, .033, 3)
    img = misturar(img, 0xfbf2e2, np.clip((1 - r) * 3, 0, .9))
salvar('jupiter', img)
# Saturno: faixas suaves douradas
ys = y + t * .025
img = rampa(ys, (-1, 0x6a6a70), (-.7, 0xa89474), (-.5, 0xd4b786), (-.32, 0xc3a070), (-.18, 0xead3a4), (0, 0xf8e8c0), (.14, 0xd9bc88),
            (.24, 0xf0dcae), (.42, 0xc9a878), (.6, 0xd9c294), (.78, 0x9a9484), (1, 0x5c6a78))
salvar('saturno', img * (.95 + .11 * fbm(P * np.array((5, 40, 5), 'f4'), 5, 60))[..., None])
# Urano e Netuno
img = rampa(y + t * .03, (-1, 0x8ed0d8), (-.5, 0x9fe0e0), (0, 0xb4ece8), (.45, 0x9adce0), (.62, 0xc8f4f0), (1, 0x86c4d4))
salvar('urano', img * (.96 + .09 * fbm(P * np.array((3, 22, 3), 'f4'), 5, 61))[..., None])
img = rampa(y + t * .12, (-1, 0x1c2c7a), (-.55, 0x3152c0), (-.3, 0x2440a8), (0, 0x3f70dc), (.3, 0x2a4cb8), (.6, 0x4a80e4), (1, 0x1e3488))
_, r = tempestade(y, 2.0, -.35, .25, .13, 3)
img = misturar(img, 0x101c5c, np.clip((1 - r) * 2.5, 0, .85))
n = fbm(dobrar(3, .6, 62) * np.array((2.5, 16, 2.5), 'f4'), 6, 63)
salvar('netuno', misturar(img, 0xe4f2ff, np.clip((n - .6) * 5, 0, .8)))
# anéis de Saturno: uma linha, do raio interno ao externo, com as divisões
u = np.linspace(0, 1, 1024)
r = np.random.RandomState(5)
fino = sum(np.interp(u, np.linspace(0, 1, n), r.rand(n)) * a for n, a in ((24, .45), (90, .33), (330, .22)))
alfa = np.interp(u, (0, .05, .22, .26, .3, .62, .64, .66, .70, .72, .88, .90, .91, .98, 1), (0, .18, .25, .75, .95, 1, .75, .04, .04, .8, .7, .08, .65, .5, 0))
alfa = np.clip(alfa * (.45 + 1.05 * fino), 0, 1)
cor = rampa(u + (fino - .5) * .15, (0, 0x6e5c50), (.25, 0x9c846a), (.4, 0xead6b0), (.55, 0xfaeccc), (.72, 0xc8b294), (1, 0xa89a8c)) * (.8 + .4 * fino)[:, None]
a = np.dstack([np.clip(cor, 0, 255)[None], alfa[None] * 255]).astype('uint8')
Image.fromarray(np.repeat(a, 4, 0), 'RGBA').save(os.path.join(OUT, 'ceu_anel.png'))
