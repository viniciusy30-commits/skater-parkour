# v38: texturas do neon do caminho: tira (neon_path) bem clara e halo (halo_path) macio que ilumina o chão em volta
import numpy as np
from PIL import Image
OUT = '../../app/src/main/assets/g/'
def save(name, a): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), 'RGB').save(OUT + 't_%s.png' % name)
S = 64
# tira: ciano quase branco no meio do miolo, igual no resto (a tira é fina; o shader soma o brilho)
a = np.zeros((S, S, 3), np.float32) + np.array([.10, .80, .92], np.float32)
save('neon_path', a)
# halo: gradiente só no sentido v (largura da faixa), pico no meio, zero nas bordas
v = (np.arange(S, dtype=np.float32) + .5) / S
prof = np.exp(-((v - .5) / .20) ** 2) * .85 + np.exp(-((v - .5) / .08) ** 2) * .35
prof *= np.clip((.5 - np.abs(v - .5)) * 14, 0, 1)                      # fecha em zero nas bordas
h = np.zeros((S, S, 3), np.float32)
h[:, :, 0] = prof[:, None] * .10; h[:, :, 1] = prof[:, None] * .62; h[:, :, 2] = prof[:, None] * .78
save('halo_path', h)
print('ok')


a = np.zeros((S, S, 3), np.float32) + np.array([.95, .15, .80], np.float32)
save('neon_path_m', a)
hm = np.zeros((S, S, 3), np.float32)
hm[:, :, 0] = prof[:, None] * .62; hm[:, :, 1] = prof[:, None] * .10; hm[:, :, 2] = prof[:, None] * .52
save('halo_path_m', hm)
print('ok magenta')
