# v26: aço cinza no lugar do dourado, piso grafite no lugar da madeira, paredes cyberpunk (painéis de aço escuro, vidro fumê)
import numpy as np, cv2
import tex4
from tex4 import save, pnoise
tex4.OUT = '../../app/src/main/assets/g/'

def steel():                     # aço escovado cinza (corrimões, molduras, pés de banco)
    S = 256; r = np.random.RandomState(4)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=18, sigmaY=.7); n = (n - n.min()) / (n.max() - n.min())
    c = np.array([.30, .32, .36])[None, None, :] * (.7 + .5 * n[..., None])
    save('gold', c)

def floor_graphite():            # piso grafite com juntas finas
    S = 512; r = np.random.RandomState(21)
    g = pnoise(S, 8, 5)
    c = np.array([.050, .052, .066])[None, None, :] * (.8 + .5 * g[..., None])
    y, x = np.mgrid[0:S, 0:S]
    for k in range(0, S, 128): c[(y >= k) & (y < k + 2)] *= .3; c[:, (x[0] >= k) & (x[0] < k + 2)] *= .3
    save('wood', c)

def wall_panel():                # painéis de aço escuro com juntas, parafusos e riscos de escova
    S = 512; r = np.random.RandomState(31)
    n = cv2.GaussianBlur(r.randn(S, S).astype(np.float32), (0, 0), sigmaX=30, sigmaY=.8); n = (n - n.min()) / (n.max() - n.min())
    c = np.array([.085, .095, .125])[None, None, :] * (.75 + .5 * n[..., None]) * (.9 + .2 * pnoise(S, 5, 4)[..., None])
    for k in range(0, S, 128):
        c[k:k + 3, :] *= .25; c[:, k:k + 3] *= .25
        c[k + 3:k + 5, :] *= 1.5; c[:, k + 3:k + 5] *= 1.5
        for ox in (10, 118):
            for oy in (10, 118): cv2.circle(c, (k + ox, ((k // 128) * 0) + oy), 2, (.03, .03, .04), -1)
    for ox in range(0, S, 128):
        for oy in range(0, S, 128):
            for dx in (10, 118):
                for dy in (10, 118): cv2.circle(c, (ox + dx, oy + dy), 2, (.20, .22, .27), -1)
    save('wall_slat', c)

def wall_carbon():
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    a = ((x // 8 + y // 8) % 2).astype(np.float32)
    c = np.array([.04, .045, .06])[None, None, :] * (.7 + .6 * a[..., None]) * (.8 + .4 * pnoise(S, 6, 3)[..., None])
    save('wall_leather', c)

def wall_glass():                # vidro fumê quase preto com reflexo diagonal fraco
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    base = np.zeros((S, S, 3), np.float32) + np.array([.018, .028, .05])
    d = (x + y * .6) % 128
    base += (np.exp(-((d - 40) / 9.) ** 2) * .07 + np.exp(-((d - 78) / 3.) ** 2) * .04)[..., None] * np.array([.5, .7, 1.])
    for k in (0, 128): base[k:k + 2, :] = np.array([.14, .16, .20]); base[:, k:k + 2] = np.array([.14, .16, .20])
    save('wall_mirror', base)

steel(); floor_graphite(); wall_panel(); wall_carbon(); wall_glass()
print('ok13')
