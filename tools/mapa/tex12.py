# v25: paredes (ripado, couro, espelho, tijolo), bronze fosco no lugar do dourado e madeira mais escura
import numpy as np, cv2, math
import tex4
from tex4 import save, pnoise, sm
tex4.OUT = '../../app/src/main/assets/g/'

def gold():                      # bronze escovado escuro (antes era amarelo vivo)
    S = 256; r = np.random.RandomState(4)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=18, sigmaY=.7); n = (n - n.min()) / (n.max() - n.min())
    c = np.array([.30, .215, .125])[None, None, :] * (.6 + .6 * n[..., None])
    save('gold', c)

def wood():                      # nogueira escura
    S = 512; r = np.random.RandomState(21)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=40, sigmaY=1.1); n = (n - n.min()) / (n.max() - n.min())
    g = pnoise(S, 6, 5)
    c = np.array([.115, .058, .038])[None, None, :] * (.55 + .8 * n[..., None]) * (.85 + .3 * g[..., None])
    y, x = np.mgrid[0:S, 0:S]
    for k in range(0, S, 64): c[(y == k) | (y == k + 1)] *= .35
    for k in range(0, S, 128): c[:, (x[0] == k)] *= .5
    save('wood', c)

def wall_slat():                 # ripado acústico vertical (nogueira) com frestas escuras
    S = 512; r = np.random.RandomState(31); W = 32
    c = np.zeros((S, S, 3), np.float32)
    grain = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=.8, sigmaY=40); grain = (grain - grain.min()) / (grain.max() - grain.min())
    for i in range(S // W):
        tone = .75 + .5 * r.rand()
        x0 = i * W
        col = np.array([.26, .135, .08]) * tone
        c[:, x0:x0 + W] = col[None, None, :] * (.6 + .8 * grain[:, x0:x0 + W, None])
        c[:, x0:x0 + 3] *= .15; c[:, x0 + W - 3:x0 + W] *= .15           # fresta entre ripas
        c[:, x0 + 3:x0 + 7] *= 1.25                                      # brilho da quina
    save('wall_slat', c)

def wall_leather():              # couro capitonê grafite com botões
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = pnoise(S, 1.4, 12)
    cx = (x % 64) - 32; cy = (y % 64) - 32
    bump = np.exp(-(cx ** 2 + cy ** 2) / 300.)
    seam = (np.abs(((x + y) % 64) - 32) < 1.4) | (np.abs(((x - y) % 64) - 32) < 1.4)
    c = np.array([.19, .17, .25])[None, None, :] * (.6 + .6 * n[..., None]) * (.65 + .6 * bump[..., None])
    c[seam] *= .28
    for ox in range(0, S, 64):
        for oy in range(0, S, 64):
            cv2.circle(c, (ox, oy), 4, (.05, .05, .07), -1); cv2.circle(c, (ox - 1, oy - 1), 2, (.55, .55, .65), -1)
    save('wall_leather', c)

def wall_mirror():               # espelho fumê com reflexos diagonais e juntas
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    base = np.zeros((S, S, 3), np.float32) + np.array([.11, .14, .22])
    d = (x + y * .6) % 128
    base += (np.exp(-((d - 40) / 9.) ** 2) * .30 + np.exp(-((d - 78) / 3.) ** 2) * .16)[..., None] * np.array([.55, .70, 1.])
    base += (pnoise(S, 14, 4)[..., None] - .5) * .05
    for k in (0, 128):
        base[k:k + 2, :] = np.array([.55, .45, .30]); base[:, k:k + 2] = np.array([.55, .45, .30])
    save('wall_mirror', base)

def wall_brick():                # tijolo pintado escuro, industrial
    S = 512; r = np.random.RandomState(44)
    c = np.zeros((S, S, 3), np.float32); bw, bh = 64, 32
    nz = pnoise(S, 3, 6)
    for row in range(S // bh):
        off = (bw // 2) * (row % 2)
        for col in range(-1, S // bw + 1):
            x0 = col * bw + off; y0 = row * bh
            t = .65 + .7 * r.rand()
            colr = np.array([.20, .095, .12]) * t
            xa, xb = max(0, x0 + 2), min(S, x0 + bw - 2)
            if xb > xa: c[y0 + 2:y0 + bh - 2, xa:xb] = colr
    mortar = (c.sum(2) == 0)
    c[mortar] = np.array([.06, .05, .08])
    c *= (.75 + .5 * nz[..., None])
    save('wall_brick', c)

gold(); wood(); wall_slat(); wall_leather(); wall_mirror(); wall_brick()
print('ok12')
