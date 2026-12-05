# v54: texturas de vidro colorido (gl_*) e rótulos (lb_*) das garrafas do bar
import numpy as np
from PIL import Image
OUT = '../../app/src/main/assets/g/'
def save(name, a): Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), 'RGB').save(OUT + 't_%s.png' % name)
S = 32
GL = {'amber': (.80, .42, .08), 'clear': (.70, .86, .92), 'green': (.10, .55, .22), 'blue': (.10, .30, .90),
      'red': (.80, .10, .12), 'yellow': (.92, .80, .15), 'pink': (.95, .40, .65), 'black': (.14, .12, .15)}
u = (np.arange(S, dtype=np.float32) + .5) / S
for n, c in GL.items():
    c = np.array(c, np.float32)
    lum = .75 + .45 * np.exp(-((u - .28) / .09) ** 2) - .25 * (u > .7)           # reflexo vertical no vidro
    a = np.ones((S, S, 3), np.float32) * c * lum[None, :, None]
    save('gl_' + n, a)
LB = {'cream': (.92, .86, .68), 'black': (.10, .10, .12), 'red': (.75, .10, .10), 'blue': (.12, .25, .65), 'green': (.10, .45, .22)}
v = (np.arange(S, dtype=np.float32) + .5) / S
for n, c in LB.items():
    a = np.ones((S, S, 3), np.float32) * np.array(c, np.float32)
    band = ((v > .18) & (v < .30)) | ((v > .72) & (v < .80))                    # filetes dourados
    a[band, :, :] = np.array((.85, .68, .25), np.float32)
    mid = (v > .42) & (v < .58)
    dark = np.array((.1, .1, .1), np.float32) if n == 'cream' else np.array((.92, .88, .75), np.float32)
    a[np.ix_(mid, np.arange(8, 24))] = dark                                     # "nome" da marca
    save('lb_' + n, a)
print('ok')
