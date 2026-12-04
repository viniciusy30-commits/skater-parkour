# v24: neon mais suave, vidro, madeira, veludo, latão e placas novas
import numpy as np, cv2, math
import tex4
from tex4 import save, pnoise, sm, pil, arr, font, bloom
from PIL import Image, ImageDraw
tex4.OUT = '../../app/src/main/assets/g/'
G = tex4.OUT

def dim_neon():
    for n, o in (('neon_cyan', '/tmp/neon_cyan_orig.png'), ('neon_mag', '/tmp/neon_mag_orig.png')):
        a = cv2.imread(o).astype(np.float32)
        a = a * .60 + 8                       # ~40% menos brilho: o neon continua colorido mas não cansa a vista
        cv2.imwrite(G + 't_%s.png' % n, np.clip(a, 0, 255).astype(np.uint8))

def vidro():
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    base = np.zeros((S, S, 3), np.float32) + np.array([.015, .05, .075])
    d = (x + y * .55) % 128
    streak = np.exp(-((d - 30) / 5.) ** 2) * .20 + np.exp(-((d - 52) / 2.5) ** 2) * .10
    base += streak[..., None] * np.array([.55, .9, 1.])
    base += (pnoise(S, 20, 4)[..., None] - .5) * .02
    save('vidro', base)

def wood():
    S = 512; r = np.random.RandomState(21)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=40, sigmaY=1.1); n = (n - n.min()) / (n.max() - n.min())
    g = pnoise(S, 6, 5)
    c = np.array([.17, .085, .05])[None, None, :] * (.55 + .8 * n[..., None]) * (.85 + .3 * g[..., None])
    y, x = np.mgrid[0:S, 0:S]
    for k in range(0, S, 64): c[(y == k) | (y == k + 1)] *= .35            # tábuas
    for k in range(0, S, 128): c[:, (x[0] == k)] *= .5
    save('wood', c)

def velvet():
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = pnoise(S, 1.2, 8)
    cx = (x % 64) - 32; cy = (y % 64) - 32
    bump = np.exp(-(cx ** 2 + cy ** 2) / 220.)
    seam = (np.abs(((x + y) % 64) - 32) < 1.2) | (np.abs(((x - y) % 64) - 32) < 1.2)
    c = np.array([.16, .035, .16])[None, None, :] * (.65 + .55 * n[..., None]) * (.7 + .5 * bump[..., None])
    c[seam] *= .35
    save('velvet', c)

def gold():
    S = 256; r = np.random.RandomState(4)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=18, sigmaY=.7); n = (n - n.min()) / (n.max() - n.min())
    c = np.array([.50, .34, .12])[None, None, :] * (.6 + .6 * n[..., None])
    save('gold', c)

def sign(name, text, col, sz=120, W=512, H=256):
    im, d = pil(W, H, (4, 2, 14)); f = font(sz); tw = d.textlength(text, font=f)
    while tw > W - 40: sz -= 6; f = font(sz); tw = d.textlength(text, font=f)
    d.rectangle([6, 6, W - 7, H - 7], outline=tuple(int(c * 255 * .8) for c in col), width=5)
    d.text(((W - tw) / 2, H * .5 - sz * .62), text, font=f, fill=(235, 235, 240))
    a = arr(im); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text(((W - tw) / 2, H * .5 - sz * .62), text, font=f, fill=255)
    a = a + bloom(np.asarray(m).astype(np.float32)[..., None] / 255 * np.array(col)[None, None, :], (3, 9, 20), (.8, .6, .4)) * .85
    save(name, a)

def velvet_c():
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = pnoise(S, 1.2, 9)
    cx = (x % 64) - 32; cy = (y % 64) - 32
    bump = np.exp(-(cx ** 2 + cy ** 2) / 220.)
    seam = (np.abs(((x + y) % 64) - 32) < 1.2) | (np.abs(((x - y) % 64) - 32) < 1.2)
    c = np.array([.03, .15, .19])[None, None, :] * (.65 + .55 * n[..., None]) * (.7 + .5 * bump[..., None])
    c[seam] *= .35
    save('velvet_c', c)

def leaf():
    S = 128; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = pnoise(S, 3, 12)
    c = np.array([.04, .20, .12])[None, None, :] * (.6 + .8 * n[..., None])
    mid = np.exp(-((y - S / 2) / 3.) ** 2)
    c += mid[..., None] * np.array([.05, .18, .10])
    save('leaf', c)

dim_neon(); vidro(); wood(); velvet(); gold(); velvet_c(); leaf()
sign('sign_camarote', 'CAMAROTE', (1., .2, .85), sz=104)
sign('sign_sky', 'SKY LOUNGE', (.2, .9, 1.), sz=84)
sign('sign_backstage', 'BACKSTAGE', (.2, .9, 1.), sz=84)
sign('sign_champ', 'CHAMPAGNE', (1., .75, .3), sz=84)
print('ok')
