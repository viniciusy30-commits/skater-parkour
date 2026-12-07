#!/usr/bin/env python3
"""Texturas novas do HEMLOCK (estação de metrô). Tudo procedural (numpy + PIL), sem imagem emprestada.
Gera app/src/main/assets/g/t_hm_*.png. Ladrilhos repetem sem emenda; cartazes/placas/grafites são peças únicas."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'src', 'main', 'assets', 'g')
rng = np.random.default_rng(80)

def save(name, a):
    a = np.clip(a, 0, 1)
    Image.fromarray((a * 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, f't_hm_{name}.png'), optimize=True)

def tnoise(n, cells, oct=4):
    """ruído de valor que repete (ladrilhável)"""
    acc = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in range(oct):
        c = cells * 2 ** o
        g = rng.random((c, c))
        xs = np.linspace(0, c, n, endpoint=False)
        i0 = xs.astype(int); f = xs - i0; f = f * f * (3 - 2 * f); i1 = (i0 + 1) % c
        a = g[np.ix_(i0, i0)] * (1 - f)[None, :] + g[np.ix_(i0, i1)] * f[None, :]
        b = g[np.ix_(i1, i0)] * (1 - f)[None, :] + g[np.ix_(i1, i1)] * f[None, :]
        acc += (a * (1 - f)[:, None] + b * f[:, None]) * amp; tot += amp; amp *= .5
    return acc / tot

def col(rgb): return np.array(rgb, float) / 255
def tint(g, c): return g[..., None] * col(c)
def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

# ---------- ladrilho de parede (azulejo de metrô) ----------
def tile_wall(n=256):
    y, x = np.mgrid[0:n, 0:n]
    tw, th = 64, 32
    row = y // th; xo = (x + (row % 2) * (tw // 2)) % tw; yo = y % th
    gx = np.minimum(xo, tw - 1 - xo); gy = np.minimum(yo, th - 1 - yo)
    edge = np.minimum(gx, gy)
    body = np.clip(edge / 3.0, 0, 1)                 # junta escura nas bordas
    bevel = np.clip(1 - edge / 7.0, 0, 1) * .10      # chanfro claro
    cell = (row * 7 + (x + (row % 2) * 32) // tw * 13) % 11 / 11.0
    base = .80 + .06 * cell + .10 * tnoise(n, 4) - .05
    g = base * (.45 + .55 * body) + bevel * body
    img = np.stack([g * .93, g * 1.0, g * .97], -1)
    img *= (1 - .25 * np.clip(tnoise(n, 6) - .55, 0, 1) * 2)[..., None]   # manchas de umidade
    save('tile', img)

def tile_floor(n=256):     # piso do saguão: placas azul-petróleo grandes com junta
    y, x = np.mgrid[0:n, 0:n]; s = 128
    gx = np.minimum(x % s, s - 1 - x % s); gy = np.minimum(y % s, s - 1 - y % s)
    e = np.minimum(gx, gy); body = np.clip(e / 2.5, 0, 1)
    cid = ((x // s) + (y // s)) % 2
    base = np.where(cid == 0, .30, .26) + .05 * tnoise(n, 8) + .03 * tnoise(n, 32, 2)
    img = np.stack([base * .55, base * 1.0, base * 1.15], -1) * (.4 + .6 * body)[..., None]
    wear = np.clip(tnoise(n, 5) - .6, 0, 1) * 1.5
    img += wear[..., None] * .10
    save('floor', img)

def concrete(n=256):
    a = .20 + .22 * tnoise(n, 5) + .08 * tnoise(n, 24, 3)
    y, x = np.mgrid[0:n, 0:n]
    form = (np.abs((x % 128) - 64) > 62) * .09 + (np.abs((y % 128) - 64) > 62) * .09   # juntas de forma
    stain = np.clip(tnoise(n, 3) - .55, 0, 1) * 1.2
    g = a - form - stain * .10
    save('concrete', np.stack([g * .86, g * .92, g * .95], -1))

def wall_teal(n=256):      # parede pintada verde-petróleo com faixa escura e pintura descascada
    y, x = np.mgrid[0:n, 0:n]
    n1 = tnoise(n, 4); n2 = tnoise(n, 16, 3)
    base = .34 + .12 * n1 + .05 * n2
    img = np.stack([base * .35, base * 1.0, base * .85], -1)
    peel = np.clip(n2 - .62, 0, 1) * 3
    img = img * (1 - peel[..., None] * .6) + peel[..., None] * np.array([.30, .30, .28]) * .5
    drip = np.clip(tnoise(n, 10, 2) - .6, 0, 1) * np.clip(1 - y / n, 0, 1)[..., None].squeeze()
    img *= (1 - drip[..., None] * .8)
    band = (y > n * .78) & (y < n * .90)
    img[band] *= .55
    save('teal', img)

def track_bed(n=256):      # brita + dormentes; U vai ao longo dos trilhos (dormente a cada 64 px)
    y, x = np.mgrid[0:n, 0:n]
    gr = .20 + .30 * tnoise(n, 32, 3) + .20 * rng.random((n, n)) * (rng.random((n, n)) > .55)
    img = np.stack([gr * .95, gr * .92, gr * .9], -1)
    slp = (y % 64) < 22
    wood = (.20 + .08 * tnoise(n, 16, 2))[..., None] * np.array([.9, .65, .42]) * 1.8
    grain = (.9 + .1 * np.sin(x * .5 + tnoise(n, 8) * 6))[..., None]
    img = np.where(slp[..., None], wood * grain, img)
    for cx in (n * .31, n * .69):                    # trilhos
        r = np.abs(x - cx) < 5
        img = np.where(r[..., None], np.array([.62, .60, .58]) * (.8 + .2 * tnoise(n, 8))[..., None], img)
        img = np.where((np.abs(x - cx) < 1.5)[..., None], np.array([.92, .92, .90]), img)
    save('bed', img)

def pit_floor(n=256):      # concreto riscado da via de luta, com faixa amarela de segurança em duas bordas
    a = .16 + .15 * tnoise(n, 6) + .06 * tnoise(n, 28, 3)
    y, x = np.mgrid[0:n, 0:n]
    scuff = np.clip(tnoise(n, 20, 2) - .62, 0, 1) * 1.4
    img = np.stack([a * .85, a * .9, a * 1.0], -1) + scuff[..., None] * .06
    oil = np.clip(tnoise(n, 3) - .66, 0, 1) * 2.0
    img *= (1 - oil[..., None] * .5)
    save('pit', img)

def tactile(n=256):        # faixa tátil amarela com pontos + faixa preta de contraste (V é a largura)
    y, x = np.mgrid[0:n, 0:n]
    img = np.zeros((n, n, 3)); yel = col((255, 205, 40))
    img[:] = yel * (.78 + .12 * tnoise(n, 8))[..., None]
    dx = (x % 32) - 16; dy = (y % 32) - 16
    dome = np.clip(1 - np.hypot(dx, dy) / 8.5, 0, 1)
    img = img * (.72 + .45 * dome[..., None])
    img[y > n * .86] = col((18, 18, 20)) * (.9 + .2 * tnoise(n, 8))[y > n * .86][..., None]
    img *= (1 - .3 * np.clip(tnoise(n, 7) - .6, 0, 1) * 2)[..., None]
    save('tactile', img)

# ---------- trem ----------
def train_side(n=512):     # lateral de vagão: aço escovado, janelas iluminadas, porta, faixa neon
    y, x = np.mgrid[0:n, 0:n]
    metal = .50 + .08 * tnoise(n, 12, 3) + .05 * np.sin(x * .12)
    img = np.stack([metal * .85, metal * .92, metal], -1)
    img[(y > n * .66) & (y < n * .74)] = col((255, 40, 220)) * 1.0           # faixa magenta
    img[(y > n * .74) & (y < n * .765)] = col((30, 235, 255))
    img[y > n * .86] = col((38, 44, 52)) * (.9 + .2 * tnoise(n, 6))[y > n * .86][..., None]   # saia
    d = ImageDraw.Draw(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)))
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for i in range(4):                                                      # 4 janelas por módulo (2 por lado da porta)
        pass
    # porta central
    d.rectangle([n * .40, n * .10, n * .60, n * .84], fill=(70, 84, 96), outline=(20, 24, 30), width=4)
    d.rectangle([n * .425, n * .15, n * .495, n * .55], fill=(255, 226, 150)); d.rectangle([n * .505, n * .15, n * .575, n * .55], fill=(255, 226, 150))
    d.line([n * .50, n * .10, n * .50, n * .84], fill=(10, 12, 16), width=4)
    for wx in (.06, .22, .62, .78):                                         # janelas
        d.rounded_rectangle([n * wx, n * .16, n * (wx + .14), n * .50], 10, fill=(255, 220, 140), outline=(24, 28, 34), width=5)
        d.rectangle([n * wx + 6, n * .16 + 6, n * (wx + .14) - 6, n * .22], fill=(255, 245, 205))
    d.rectangle([n * .015, n * .20, n * .04, n * .44], fill=(70, 80, 90)); d.rectangle([n * .96, n * .20, n * .985, n * .44], fill=(70, 80, 90))
    a = np.asarray(im).astype(float) / 255
    a += (np.asarray(Image.fromarray((tnoise(n, 20, 2) * 255).astype(np.uint8))).astype(float) / 255 - .5)[..., None] * .05
    save('train', a)

def train_roof(n=256):
    y, x = np.mgrid[0:n, 0:n]
    m = .34 + .08 * tnoise(n, 10, 3)
    img = np.stack([m * .85, m * .9, m], -1)
    img[(x % 128) < 4] *= .5
    img[(np.abs(x - n / 2) < 3)] = col((30, 235, 255)) * .9
    save('roof', img)

def vent(n=128):           # grade de ar-condicionado
    y, x = np.mgrid[0:n, 0:n]
    g = .30 + .05 * tnoise(n, 6) + ((y % 8) < 3) * .18
    save('vent', np.stack([g * .9, g, g * 1.05], -1))

# ---------- neon (saturado = acende no jogo) ----------
def neon(name, rgb, n=64):
    y, x = np.mgrid[0:n, 0:n]
    k = 1 - .18 * np.abs(y / n - .5) * 2
    save(name, np.stack([k * rgb[0], k * rgb[1], k * rgb[2]], -1) / 255 * 1.0)

# ---------- cartaz de luz (propaganda do metrô) e placas ----------
def poster(name, c1, c2, word, n=256, seed=0):
    r = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n]
    t = (y / n)[..., None]
    img = (1 - t) * col(c1) + t * col(c2)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(7):
        cx, cy, rr = r.integers(20, n - 20, 2).tolist() + [int(r.integers(14, 70))]
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(255, 255, 255), width=int(r.integers(2, 6)))
    for i in range(0, n, 18):
        d.line([0, i, n, n - i], fill=tuple(int(v) for v in (np.array(c2) * .7)), width=2)
    f = font(int(n * .20)); w = d.textlength(word, font=f)
    d.rectangle([0, n * .38, n, n * .66], fill=(10, 8, 20)); d.text(((n - w) / 2, n * .395), word, font=f, fill=(255, 255, 255))
    d.rectangle([0, 0, n - 1, n - 1], outline=(240, 240, 255), width=6)
    a = np.asarray(im).astype(float) / 255
    save(name, a)

def sign(name, text, bg, fg, sub=None, w=512, h=128):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    d.rectangle([4, 4, w - 5, h - 5], outline=fg, width=4)
    f = font(int(h * (.46 if sub else .56))); tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, h * (.08 if sub else .17)), text, font=f, fill=fg)
    if sub:
        f2 = font(int(h * .22)); t2 = d.textlength(sub, font=f2); d.text(((w - t2) / 2, h * .68), sub, font=f2, fill=fg)
    save(name, np.asarray(im).astype(float) / 255)

def graffiti(name, word, c_fill, c_out, bg, seed, n=512):
    r = np.random.default_rng(seed)
    img = np.stack([np.ones((n, n)) * bg[0], np.ones((n, n)) * bg[1], np.ones((n, n)) * bg[2]], -1) / 255 * (.8 + .2 * tnoise(n, 6))[..., None]
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(5):                                                      # manchas de spray
        cx, cy = r.integers(0, n, 2); rr = int(r.integers(60, 190))
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=tuple(int(v) for v in np.array(c_out) * .35 + np.array(bg) * .65))
    im = im.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(im)
    f = font(int(n * .34)); tw = d.textlength(word, font=f)
    x0 = (n - tw) / 2; y0 = n * .30
    for off in range(14, 0, -2):                                            # sombra extrudada
        d.text((x0 + off, y0 + off), word, font=f, fill=tuple(int(v * .35) for v in c_out))
    d.text((x0, y0), word, font=f, fill=c_fill, stroke_width=8, stroke_fill=c_out)
    d.text((x0 - 4, y0 - 4), word, font=f, fill=None, stroke_width=1, stroke_fill=(255, 255, 255))
    for _ in range(26):                                                     # escorrido de tinta
        sx = int(r.integers(int(x0), int(x0 + tw))); sy = int(y0 + n * .30); ln = int(r.integers(8, 60))
        d.line([sx, sy, sx, sy + ln], fill=c_fill, width=3)
    a = np.asarray(im).astype(float) / 255
    a += (rng.random((n, n, 1)) - .5) * .06
    save(name, a)

def stage_deck(n=256):     # palco: tablado preto com juntas e linhas magenta
    y, x = np.mgrid[0:n, 0:n]
    g = .08 + .05 * tnoise(n, 16, 3)
    img = np.stack([g * 1.0, g * .9, g * 1.3], -1)
    for k in (0, n // 2):
        img[np.abs(x - k) < 2] = col((20, 14, 28))
        img[np.abs(y - k) < 2] = col((20, 14, 28))
    img[(np.abs(x - n // 4) < 2) | (np.abs(x - 3 * n // 4) < 2)] += col((90, 15, 85)) * .8
    save('stage', img)

def led_screen(n=512):     # telão LED do palco: ondas magenta/ciano e círculo "sol"
    y, x = np.mgrid[0:n, 0:n] / n
    base = np.stack([.10 + .25 * x, .02 + .1 * np.sin(x * 9) ** 2, .30 + .4 * (1 - y)], -1)
    rr = np.hypot(x - .5, y - .56)
    sun = np.clip(1 - rr / .30, 0, 1) ** .5
    stripes = np.where((y > .56) & (np.sin(y * 150) > -.1 + (y - .56) * 2.5), 1, 0.0) + (y <= .56)
    base += (sun * stripes)[..., None] * np.array([1.0, .35 + .5 * (1 - y.mean()), .55]) * 1.0
    base += np.stack([np.zeros_like(x), np.clip(1 - np.abs(y - .56) * 60, 0, 1) * .9, np.clip(1 - np.abs(y - .56) * 60, 0, 1)], -1)
    grid = ((np.abs((x * 32) % 1 - .5) > .46) | (np.abs((y * 18) % 1 - .5) > .45)) * .12
    base -= grid[..., None]
    save('led', base)

def crowd(n=128):          # silhueta de plateia: roxo escuro + contorno neon por cima (a malha pinta o resto)
    y, x = np.mgrid[0:n, 0:n]
    g = .12 + .08 * tnoise(n, 6)
    save('crowd', np.stack([g * 1.2, g * .55, g * 1.6], -1))

def truss(n=128):
    y, x = np.mgrid[0:n, 0:n]
    img = np.ones((n, n, 3)) * .08
    lines = (np.abs(((x + y) % 64) - 32) < 3) | (np.abs(((x - y) % 64) - 32) < 3) | (y < 6) | (y > n - 7)
    img[lines] = col((120, 130, 145))
    save('truss', img)

def column_tile(n=256):
    tile_wall(n)  # mesmo azulejo para colunas
    return

def build_all():
    os.makedirs(OUT, exist_ok=True)
    tile_wall(); tile_floor(); concrete(); wall_teal(); track_bed(); pit_floor(); tactile()
    train_side(); train_roof(); vent(); stage_deck(); led_screen(); crowd(); truss()
    neon('neon_m', (255, 36, 225)); neon('neon_c', (25, 235, 255)); neon('neon_y', (255, 215, 50)); neon('neon_g', (50, 255, 120)); neon('neon_w', (255, 250, 235))
    neon('lamp', (255, 245, 210))
    poster('ad1', (255, 60, 190), (60, 20, 160), 'DEVO', seed=1)
    poster('ad2', (20, 200, 220), (20, 60, 150), 'HEX', seed=2)
    poster('ad3', (255, 190, 40), (230, 50, 90), 'MANIAC', seed=3)
    sign('sign_main', 'ESTAÇÃO DEVO', (10, 70, 70), (255, 255, 255), 'HEMLOCK  •  LINHA NEON')
    sign('sign_exit', 'SAÍDA', (10, 90, 40), (255, 255, 255))
    sign('sign_hem', 'HEMLOCK', (14, 6, 26), (255, 60, 230), 'LIVE TONIGHT')
    sign('sign_plat', 'PLATAFORMA 1  →', (12, 30, 80), (255, 255, 255))
    graffiti('graf1', 'HEX', (255, 60, 220), (255, 235, 60), (28, 80, 74), 1)
    graffiti('graf2', 'DEVO', (60, 255, 140), (20, 20, 30), (50, 60, 90), 2)
    graffiti('graf3', 'MOSH', (255, 215, 50), (200, 30, 180), (30, 40, 56), 3)
    graffiti('graf4', 'NEON', (40, 230, 255), (30, 10, 80), (52, 30, 70), 4)

if __name__ == '__main__':
    build_all(); print('texturas ok')
