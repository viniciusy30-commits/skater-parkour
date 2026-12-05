# v61: texturas dos sofás (veludo capitonê e veludo liso), mais claras que as antigas para o sofá aparecer no escuro
import numpy as np, cv2, os
from scipy.ndimage import gaussian_filter
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../app/src/main/assets/g/')
def save(name, a): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), 'RGB').save(OUT + 't_%s.png' % name, optimize=True)
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def noise(S, sig, seed):
    r = np.random.RandomState(seed); n = gaussian_filter(r.randn(S, S).astype(np.float32), sig, mode='wrap')
    return (n - n.mean()) / (n.std() + 1e-6)
GAIN = .46                                                                  # nível geral do veludo (1,0 = vivo demais para o clube escuro)
COL = {'plum': (.17 * GAIN, .17 * GAIN, .19 * GAIN), 'teal': (.21 * GAIN, .21 * GAIN, .23 * GAIN)}   # v62: TODOS os sofás pretos (plum e teal), sem ciano/magenta/cinza
def tufted(name, base, S=256):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) + .5
    a = (x + y) / S; b = (x - y) / S                                    # linhas de dobra a 45 graus; botões nas interseções
    da = np.abs((a + .5) % 1 - .5) * 2; db = np.abs((b + .5) % 1 - .5) * 2   # 0 na dobra, 1 no meio do losango
    h = sm(da * 1.15) * sm(db * 1.15)                                    # almofada estofada
    fold = np.exp(-(np.minimum(da, db) / .09) ** 2)                      # vinco escuro
    # botão: nos pontos onde da=db=0
    dist = np.sqrt((da * S / 2) ** 2 + (db * S / 2) ** 2) / 1.0
    btn = np.exp(-(dist / 5.5) ** 2); rim = np.exp(-((dist - 8.0) / 3.0) ** 2)
    n = noise(S, 1.1, 3) * .035 + noise(S, 6, 4) * .03
    sheen = np.exp(-((h - .72) / .22) ** 2) * .16                         # brilho de veludo nas curvas
    k = (.50 + .62 * h + sheen + n) * (1 - .62 * fold) * (1 - .55 * rim * (1 - btn)) + btn * .18
    c = np.array(base, np.float32)[None, None, :] * k[..., None]
    c += btn[..., None] * np.array((.55, .42, .18), np.float32) * .55    # botão de latão
    save(name, c)
def plain(name, base, S=128):
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = noise(S, .9, 7) * .05 + noise(S, 8, 8) * .06
    k = .82 + n + .06 * np.sin(x / S * 2 * np.pi * 4)[...] * 0           # veludo liso com ruído de fibra
    c = np.array(base, np.float32)[None, None, :] * k[..., None]
    save(name, c)
for nm, bc in COL.items():
    tufted('sofa_%s' % nm, bc); plain('sofa_%s_p' % nm, bc)
print('texturas dos sofás ok')
