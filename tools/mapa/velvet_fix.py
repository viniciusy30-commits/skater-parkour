# v62: veludos antigos (velvet / velvet_c) em preto e cinza, mesmo padrão capitonê do tex11
import numpy as np, os
import tex4
from tex4 import pnoise
tex4.OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../app/src/main/assets/g/')
os.makedirs(tex4.OUT, exist_ok=True)

def velvet(name, base, seed):
    S = 256; y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    n = pnoise(S, 1.2, seed)
    cx = (x % 64) - 32; cy = (y % 64) - 32
    bump = np.exp(-(cx ** 2 + cy ** 2) / 220.)
    seam = (np.abs(((x + y) % 64) - 32) < 1.2) | (np.abs(((x - y) % 64) - 32) < 1.2)
    c = np.array(base)[None, None, :] * (.65 + .55 * n[..., None]) * (.7 + .5 * bump[..., None])
    c[seam] *= .35
    tex4.save(name, c)

velvet('velvet', (.050, .050, .055), 8)      # preto (era magenta)
velvet('velvet_c', (.055, .055, .060), 9)     # preto (era ciano)
print('veludos ok')
