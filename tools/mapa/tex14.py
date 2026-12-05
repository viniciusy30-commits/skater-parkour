# v27: placas dos banheiros só com símbolo (homem / mulher) + piso do caminho (trilha) escuro e fosco
import numpy as np, cv2
from PIL import Image, ImageDraw
import tex4
OUT = '../../app/src/main/assets/g/'
CY = (60, 230, 255); MG = (255, 70, 220)

def sym(name, col, woman, S=512):
    sc = 2
    im = Image.new('RGB', (S, S), (10, 6, 22))
    g = Image.new('RGB', (S, S), (0, 0, 0)); d = ImageDraw.Draw(g)
    d.rounded_rectangle((8, 8, S - 9, S - 9), radius=44, outline=col, width=8)
    d.rounded_rectangle((26, 26, S - 27, S - 27), radius=32, outline=tuple(int(c * .45) for c in col), width=3)
    cx = S // 2; c = col; w = 20
    d.ellipse((cx - 44, 92, cx + 44, 180), fill=c)                       # cabeça
    if not woman:
        d.rounded_rectangle((cx - 74, 200, cx + 74, 330), radius=26, fill=c)   # tronco
        d.rounded_rectangle((cx - 112, 204, cx - 84, 340), radius=14, fill=c)  # braços
        d.rounded_rectangle((cx + 84, 204, cx + 112, 340), radius=14, fill=c)
        d.rounded_rectangle((cx - 66, 312, cx - 8, 440), radius=16, fill=c)    # pernas
        d.rounded_rectangle((cx + 8, 312, cx + 66, 440), radius=16, fill=c)
    else:
        d.polygon([(cx - 56, 200), (cx + 56, 200), (cx + 116, 350), (cx - 116, 350)], fill=c)  # vestido
        d.rounded_rectangle((cx - 100, 206, cx - 74, 320), radius=13, fill=c)
        d.rounded_rectangle((cx + 74, 206, cx + 100, 320), radius=13, fill=c)
        d.rounded_rectangle((cx - 48, 336, cx - 12, 444), radius=14, fill=c)
        d.rounded_rectangle((cx + 12, 336, cx + 48, 444), radius=14, fill=c)
    a = np.asarray(g).astype(np.float32) / 255
    b = cv2.GaussianBlur(a, (0, 0), 8) * 1.1 + cv2.GaussianBlur(a, (0, 0), 2) * .3
    o = np.clip(np.asarray(im).astype(np.float32) / 255 + a + b, 0, 1)
    cv2.imwrite(OUT + 't_%s.png' % name, cv2.cvtColor((o * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))

def trilha(S=256):
    r = np.random.RandomState(7)
    im = np.zeros((S, S, 3), np.float32) + np.array([.085, .08, .115], np.float32)
    im += (r.rand(S, S, 1).astype(np.float32) - .5) * .018
    T = 64
    for k in range(0, S, T):                                             # placas com junta e chanfro (emendam sem faixa)
        im[k:k + 2, :] *= .45; im[:, k:k + 2] *= .45
        im[k + 2:k + 4, :] += .02; im[:, k + 2:k + 4] += .02
    for y in range(0, S, T):
        for x in range(0, S, T):
            for dy, dx in ((8, 8), (8, T - 9), (T - 9, 8), (T - 9, T - 9)): cv2.circle(im, (x + dx, y + dy), 2, (.2, .2, .26), -1)
    cv2.imwrite(OUT + 't_trilha.png', cv2.cvtColor((np.clip(im, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR))

sym('sign_wm', CY, False); sym('sign_wf', MG, True); trilha(); print('ok')
