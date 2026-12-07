#!/usr/bin/env python3
"""Prévia em software do Hemlock (mesma malha/luz que o jogo lê). Uso: python3 hemlock_preview.py saida_prefixo"""
import sys, os, struct, numpy as np
from PIL import Image
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'src', 'main', 'assets', 'g')
def load(path):
    b = open(path, 'rb').read(); o = 12; nb = struct.unpack('<i', b[8:12])[0]; out = []
    for _ in range(nb):
        l = struct.unpack('<H', b[o:o + 2])[0]; o += 2; name = b[o:o + l].decode(); o += l
        glow, nv, ni = struct.unpack('<fii', b[o:o + 12]); o += 12
        v = np.frombuffer(b, '<f4', nv * 11, o).reshape(nv, 11); o += nv * 44
        i = np.frombuffer(b, '<i4', ni, o); o += ni * 4; out.append((name, glow, v, i))
    return out
def render(batches, eye, tgt, W=960, H=540, fov=70):
    eye = np.array(eye, float); f = np.array(tgt, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    asp = W / H; th = np.tan(np.radians(fov) / 2)
    img = np.zeros((H, W, 3)); img[:] = (.02, .02, .03); zb = np.full((H, W), 1e9)
    for name, glow, v, idx in batches:
        tex = np.asarray(Image.open(os.path.join(G, f't_{name}.png')).convert('RGB')).astype(float) / 255; th_, tw_ = tex.shape[:2]
        P = v[:, :3].astype(float) - eye; xc = P @ r; yc = P @ u; zc = P @ f
        ok = zc > .1
        sx = np.where(ok, (xc / np.maximum(zc, .1) / (th * asp) * .5 + .5) * W, 0); sy = np.where(ok, (.5 - yc / np.maximum(zc, .1) / th * .5) * H, 0)
        tri = idx.reshape(-1, 3)
        for t in tri:
            if not ok[t].all(): continue
            xs, ys = sx[t], sy[t]
            x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, W)); y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, H))
            if x1 <= x0 or y1 <= y0 or (x1 - x0) * (y1 - y0) > 400000: continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            c = 1 - a - b; m = (a >= 0) & (b >= 0) & (c >= 0)
            if not m.any(): continue
            z = 1 / (a / zc[t[0]] + b / zc[t[1]] + c / zc[t[2]])
            m &= z < zb[y0:y1, x0:x1]
            if not m.any(): continue
            w0, w1, w2 = a * z / zc[t[0]], b * z / zc[t[1]], c * z / zc[t[2]]
            uv = v[t][:, 6:8]; uu = (w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0]); vv = (w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1])
            tx = tex[(((1 - vv) * th_).astype(int) % th_), ((uu * tw_).astype(int) % tw_)]
            K = np.stack([w0 * v[t[0], 8] + w1 * v[t[1], 8] + w2 * v[t[2], 8], w0 * v[t[0], 9] + w1 * v[t[1], 9] + w2 * v[t[2], 9], w0 * v[t[0], 10] + w1 * v[t[1], 10] + w2 * v[t[2], 10]], -1)
            sat = tx.max(-1) - tx.min(-1); gl = np.clip((tx.max(-1) - .5) / .35, 0, 1) * np.clip((sat - .25) / .35, 0, 1) * glow
            col = np.where(gl[..., None] > 0, tx * (1 - gl[..., None]) * K * .8 + tx * 1.2 * gl[..., None], tx * K * .8)
            fog = np.clip((z - 30) / 60, 0, .6)[..., None]; col = col * (1 - fog) + .03 * fog
            sub = img[y0:y1, x0:x1]; sub[m] = col[m]; zb[y0:y1, x0:x1][m] = z[m]
    a = np.clip(img, 0, 1.4); a = a / (1 + .15 * a)  # tonemap leve
    return Image.fromarray((np.clip(a * 1.1, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8))
if __name__ == '__main__':
    pre = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out/previa'
    B = load(os.path.join(G, 'hemlock.dmsh'))
    views = {'1-saguao': ((0, 2.6, -30.5), (0, 2.2, -10)), '2-via-e-trem': ((8, 2.4, -17), (-3, 2.0, 8)), '3-palco': ((6, 2.6, 8), (0, 4.5, 28)), '4-de-cima': ((0, 22, -34), (0, 0, 6))}
    for k, (e, t) in views.items():
        render(B, e, t, fov=(90 if k.startswith('4') else 72)).save(f'{pre}-{k}.png'); print(k)
