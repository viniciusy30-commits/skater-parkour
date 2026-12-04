# v23: texturas foscas para o piso do clube (carpete, mármore escuro, azulejo de banheiro)
import numpy as np, cv2
import tex4
from tex4 import save, pnoise, sm
tex4.OUT = '../../app/src/main/assets/g/'

def carpet():
    S = 256; r = np.random.RandomState(3)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), .7)
    n = (n - n.min()) / (n.max() - n.min())
    base = np.array([.075, .045, .13])[None, None, :] * (.7 + .6 * n[..., None])
    y, x = np.mgrid[0:S, 0:S]
    d = ((x // 32 + y // 32) % 2).astype(np.float32)           # losangos discretos
    dm = (np.abs((x % 64) - 32) + np.abs((y % 64) - 32)) < 14
    base = base * (1 + .25 * dm[..., None])
    base[(x % 64 == 0) | (y % 64 == 0)] *= 1.6
    save('carpet', base)

def marble():
    S = 512; a = pnoise(S, 40, 9); b = pnoise(S, 8, 4)
    v = np.abs(np.sin((a * 7 + b * 2.2) * np.pi))               # veios
    v = np.power(1 - v, 14)
    c = np.array([.055, .055, .085])[None, None, :] * (.8 + .5 * b[..., None])
    c = c + v[..., None] * np.array([.30, .20, .38])[None, None, :] * .55
    y, x = np.mgrid[0:S, 0:S]
    for p in (0, 256):                                          # juntas de placa 2x2
        c[(y == p) | (y == p + 1)] *= .35; c[:, (x[0] == p) | (x[0] == p + 1)] *= .35
    c[(y % 256 == 2)] *= 1.3
    save('marble', c)

def tile():
    S = 256; r = np.random.RandomState(8)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), 1.5); n = (n - n.min()) / (n.max() - n.min())
    c = np.array([.07, .16, .19])[None, None, :] * (.85 + .3 * n[..., None])
    y, x = np.mgrid[0:S, 0:S]
    g = ((x % 32) < 2) | ((y % 32) < 2)
    c[g] = (.02, .03, .05)
    hl = ((x % 32) == 2) | ((y % 32) == 2)
    c[hl] *= 1.6
    save('tile', c)
carpet(); marble(); tile(); print('tex ok')

def sign(name, text, col, sz=150, W=512, H=256):
    from tex4 import font, pil, arr
    im, d = pil(W, H, (4, 2, 14)); f = font(sz); tw = d.textlength(text, font=f)
    d.rectangle([6, 6, W - 7, H - 7], outline=tuple(int(c * 255) for c in col), width=5)
    d.text(((W - tw) / 2, H * .5 - sz * .62), text, font=f, fill=(255, 255, 255))
    a = arr(im); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text(((W - tw) / 2, H * .5 - sz * .62), text, font=f, fill=255)
    from tex4 import bloom
    a = a + bloom(np.asarray(m).astype(np.float32)[..., None] / 255 * np.array(col)[None, None, :], (3, 9, 20), (.9, .7, .5))
    save(name, a)
from PIL import Image, ImageDraw
sign('sign_vip', 'VIP', (1., .2, .85)); sign('sign_lounge', 'LOUNGE', (.2, .9, 1.), sz=100)
print('signs ok')
