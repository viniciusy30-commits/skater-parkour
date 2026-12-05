# Cadeira, banco de bar e mesa de bistrô feitos à mão (substituem os modelos do Tripo/Meshy).
# Medidas pensadas para o personagem (1,68 m): assento da cadeira a 0,46 m, tampo da mesa a 0,76 m (0,30 m acima do assento),
# assento do banco a 0,83 m (balcão do bar a 1,17 m). Origem de cada peça no chão, no centro; a frente da cadeira é +z.
# Gera os .npz (P,N,UV,I) em todos os níveis de detalhe + as texturas (atlas de cores lisas) das variantes ciano / magenta.
# Uso: python3 furn.py ../../app/src/main/assets/g
import sys, os, math
import numpy as np
from PIL import Image

MAT = {'steel': (0, 0), 'brass': (1, 0), 'velvet': (2, 0), 'neon': (3, 0), 'top': (0, 1), 'rubber': (1, 1)}
SEAT_H, TABLE_H, STOOL_H = .46, .76, .83


class Mesh:
    def __init__(s): s.P = []; s.N = []; s.U = []; s.I = []; s.n = 0

    def add(s, P, N, mat, I):
        P = np.asarray(P, float); N = np.asarray(N, float); I = np.asarray(I, int).reshape(-1, 3)
        a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; g = np.cross(b - a, c - a)
        ar = np.linalg.norm(g, axis=1); ok = ar > 1e-10; I = I[ok]; g = g[ok]
        flip = (g * N[I].sum(1)).sum(1) < 0; I[flip] = I[flip][:, [0, 2, 1]]       # sempre anti-horário visto de fora
        u, v = (MAT[mat][0] + .5) / 4, (MAT[mat][1] + .5) / 4
        s.P.append(P); s.N.append(N); s.U.append(np.tile([u, v], (len(P), 1))); s.I.append(I + s.n); s.n += len(P)

    def save(s, path):
        np.savez_compressed(path, P=np.concatenate(s.P).astype(np.float32), N=np.concatenate(s.N).astype(np.float32),
                            UV=np.concatenate(s.U).astype(np.float32), I=np.concatenate(s.I).astype(np.int32))

    def tris(s): return sum(len(i) for i in s.I)


def _unit(v):
    L = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.where(L < 1e-12, 1, L)


def loft(m, R, mat, hard=(), caps=(False, False), ref=None):
    """R: (rings, n, 3) anéis fechados; normais suaves entre faixas, exceto nos anéis em 'hard'.
    ref: vetor para as faixas planas (sem lado de fora óbvio) olharem para o mesmo lado dele"""
    R = np.asarray(R, float); K, n, _ = R.shape
    tl = np.roll(R, -1, 1) - np.roll(R, 1, 1)                       # tangente ao longo do anel
    cen = R.mean(1, keepdims=True)
    raw = []; sg = []
    for s in range(K - 1):
        t1 = (tl[s] + tl[s + 1]) / 2; t2 = R[s + 1] - R[s] + 1e-9
        nn = np.cross(t1, t2); mid = (R[s] + R[s + 1]) / 2 - (cen[s] + cen[s + 1]) / 2
        d = (nn * mid).sum(); sc = np.linalg.norm(nn, axis=1).sum() * (np.linalg.norm(mid, axis=1).sum() + 1e-12)
        raw.append(nn); sg.append((1.0 if d > 0 else -1.0) if abs(d) > 1e-6 * sc else 0.0)
    if ref is not None:
        ref = np.asarray(ref, float)
        for s in range(K - 1):
            if sg[s] == 0.0 or True:
                if sg[s] == 0.0: sg[s] = 1.0 if (raw[s] * ref).sum() > 0 else -1.0
    for s in range(K - 1):                                           # faixas sem referência herdam o lado da vizinha
        if sg[s] == 0.0:
            for dd in range(1, K):
                for q in (s - dd, s + dd):
                    if 0 <= q < K - 1 and sg[q] != 0.0: sg[s] = sg[q]; break
                if sg[s] != 0.0: break
            if sg[s] == 0.0: sg[s] = 1.0
    ns = [_unit(raw[s] * sg[s]) for s in range(K - 1)]
    for s in range(K - 1):
        n0 = ns[s] if (s == 0 or s in hard) else _unit(ns[s] + ns[s - 1])
        n1 = ns[s] if (s + 1 == K - 1 or (s + 1) in hard) else _unit(ns[s] + ns[s + 1])
        P = np.concatenate([R[s], R[s + 1]]); N = np.concatenate([n0, n1]); I = []
        for j in range(n):
            j1 = (j + 1) % n; I += [[j, j1, n + j1], [j, n + j1, n + j]]
        m.add(P, N, mat, I)
    for k, (flag, a, b) in enumerate(((caps[0], 0, 1), (caps[1], K - 1, K - 2))):
        if not flag: continue
        c = R[a].mean(0); nd = _unit(c - R[b].mean(0))
        P = np.vstack([R[a], c]); N = np.tile(nd, (n + 1, 1)); I = [[j, (j + 1) % n, n] for j in range(n)]
        m.add(P, N, mat, I)


def lathe(m, prof, seg, mat, cx=0., cz=0., hard=(), caps=(False, False), ref=None):
    th = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    R = np.array([[[cx + r * math.cos(t), y, cz + r * math.sin(t)] for t in th] for (r, y) in prof])
    loft(m, R, mat, hard, caps, ref)


def squircle(hx, hz, n, p=5.0):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t)
    return hx * np.sign(c) * np.abs(c) ** (2 / p), hz * np.sign(s) * np.abs(s) ** (2 / p)


def slab(m, secs, n, mat, cz=0., cx=0., zfun=None, p=5.0, hard=(), caps=(True, True)):
    """secs: (y, hx, hz); anéis de retângulo arredondado; zfun(x, y) desloca z (curvatura)"""
    R = []
    for (y, hx, hz) in secs:
        x, z = squircle(max(hx, 1e-4), max(hz, 1e-4), n, p)
        zz = z + cz + (zfun(x, y) if zfun else 0.)
        R.append(np.stack([x + cx, np.full(n, y), zz], 1))
    loft(m, np.array(R), mat, hard, caps)


def spline(pts, per):
    pts = np.asarray(pts, float)
    if len(pts) < 3 or per < 2: return pts if per < 2 else np.array([pts[0] + (pts[-1] - pts[0]) * t for t in np.linspace(0, 1, per + 1)])
    P = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]]); out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, per, endpoint=False):
            out.append(.5 * ((2 * P[i]) + (-P[i - 1] + P[i + 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t
                             + (-P[i - 1] + 3 * P[i] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    out.append(P[-2]); return np.array(out)


def tube(m, path, rad, sides, mat, caps=True, closed=False):
    path = np.asarray(path, float); K = len(path)
    rad = np.full(K, rad, float) if np.isscalar(rad) else np.interp(np.linspace(0, 1, K), np.linspace(0, 1, len(rad)), rad)
    if closed: path = np.vstack([path, path[0]]); rad = np.append(rad, rad[0]); K += 1
    T = np.zeros_like(path); T[1:-1] = path[2:] - path[:-2]; T[0] = path[1] - path[0]; T[-1] = path[-1] - path[-2]
    if closed: T[0] = T[-1] = path[1] - path[-2]
    T = _unit(T); R = []
    ph = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    for k in range(K):
        ref = np.array([0, 0, 1.]) if abs(T[k][2]) < .9 else np.array([1., 0, 0])
        u = _unit(np.cross(T[k], ref)); v = np.cross(T[k], u)
        R.append(np.array([path[k] + rad[k] * (math.cos(a) * u + math.sin(a) * v) for a in ph]))
    loft(m, np.array(R), mat, (), (caps and not closed, caps and not closed))


def ring3(cx, y, cz, r, k):
    t = np.linspace(0, 2 * math.pi, k, endpoint=False); return np.stack([cx + r * np.cos(t), np.full(k, y), cz + r * np.sin(t)], 1)


def torus(m, r, y, rad, seg, sides, mat, cx=0., cz=0.):
    tube(m, ring3(cx, y, cz, r, seg), rad, sides, mat, closed=True)


# --------------------------------------------------------------------------- cadeira
def chair(lv):
    m = Mesh(); n, ts, ks = lv['n'], lv['ts'], lv['ks']
    if lv.get('simple'): return chair_far(lv)
    # estrutura de aço sob o assento e friso de latão
    slab(m, [(.368, .190, .190), (.372, .198, .198), (.399, .198, .198), (.402, .190, .190)], n, 'steel')
    if lv['trim']: slab(m, [(.396, .200, .200), (.398, .207, .207), (.405, .207, .207), (.407, .200, .200)], n, 'brass')
    # almofada do assento (abaulada)
    slab(m, [(.405, .196, .198), (.413, .212, .214), (.436, .219, .221), (.452, .210, .212), (.461, .186, .190), (.466, .12, .125),
             (.4685, .0, .0)], n, 'velvet', cz=.008, hard=(0,))
    # pernas dianteiras (levemente abertas) com ponteiras de latão
    for sx in (-1, 1):
        a = np.array([sx * .170, .372, .170]); b = np.array([sx * .205, .030, .210])
        tube(m, [a, b], [.0165, .0115], ts, 'steel')
        tube(m, [b + [0, -.030, 0], b + [0, .004, 0]], .0135, ts, 'brass')
    # pernas traseiras: sobem e viram os montantes do encosto
    posts = []
    for sx in (-1, 1):
        pts = [[sx * .205, .030, -.215], [sx * .198, .20, -.205], [sx * .192, .42, -.200], [sx * .190, .62, -.225], [sx * .182, .855, -.277]]
        path = spline(pts, ks); posts.append(path)
        tube(m, path, [.0115, .0155, .0155, .0140, .0125], ts, 'steel')
        tube(m, [[sx * .205, 0., -.215], [sx * .205, .034, -.215]], .0135, ts, 'brass')
        if lv['trim']:
            tube(m, [[sx * .182, .850, -.277], [sx * .182, .872, -.2785]], .0185, ts, 'brass')
    # travessas
    tube(m, [[-.19, .862, -.2765], [.19, .862, -.2765]], .0105, ts, 'brass')
    tube(m, [[-.192, .50, -.2125], [.192, .50, -.2125]], .0085, ts, 'steel')
    if lv['stretch']:
        tube(m, [[-.1895, .18, .192], [.1895, .18, .192]], .0075, ts, 'steel')
        for sx in (-1, 1): tube(m, [[sx * .1895, .18, .192], [sx * .1995, .18, -.206]], .0075, ts, 'steel')

    def zc(y): return -.2125 - .208 * (y - .56)

    def warp(x, y): return .034 * (x / .175) ** 2                       # encosto envolve as costas
    slab(m, [(.560, .150, .016), (.575, .167, .022), (.60, .174, .026), (.72, .175, .026), (.80, .172, .025), (.83, .150, .019), (.845, .100, .011),
             (.8505, 0., 0.)], n, 'velvet', cz=0., zfun=lambda x, y: zc(y) + warp(x, y) + .004, hard=(0,))
    if lv['buttons']:
        for (bx, by) in ((-.09, .70), (0, .70), (.09, .70), (-.045, .63), (.045, .63), (-.045, .77), (.045, .77)):
            zf = zc(by) + warp(bx, by) + .004 + .027
            tube(m, [[bx, by, zf - .003], [bx, by + .0, zf + .006]], .0085, ts, 'brass')
    # fio de luz na frente da estrutura do assento
    tube(m, [[-.165, .385, .2], [.165, .385, .2]], .0058, max(ts - 1, 3), 'neon')
    return m



def chair_far(lv):
    """nível mais distante: assento, encosto e quatro pernas"""
    m = Mesh(); n, ts = lv['n'], lv['ts']
    slab(m, [(.368, .196, .196), (.405, .20, .20), (.44, .219, .221), (.466, .12, .125), (.4685, 0., 0.)], n, 'velvet', cz=.008)
    for sx in (-1, 1):
        tube(m, [[sx * .17, .37, .17], [sx * .205, .0, .21]], .013, ts, 'steel')
        tube(m, [[sx * .205, 0., -.215], [sx * .19, .42, -.20], [sx * .182, .86, -.277]], .0135, ts, 'steel')
    slab(m, [(.56, .15, .016), (.60, .174, .026), (.80, .172, .025), (.8505, 0., 0.)], n, 'velvet', zfun=lambda x, y: -.2125 - .208 * (y - .56) + .034 * (x / .175) ** 2 + .004)
    return m


# --------------------------------------------------------------------------- banco de bar
def stool(lv):
    m = Mesh(); seg, ts = lv['seg'], lv['ts']; H = STOOL_H
    yb = H - .078
    prof = [(0, yb), (.168, yb), (.188, yb + .006), (.200, yb + .022), (.2025, yb + .040), (.197, yb + .057), (.181, yb + .066), (.12, yb + .071), (.04, yb + .0725), (0, yb + .073)]
    lathe(m, prof, seg, 'velvet')
    lathe(m, [(0, yb - .014), (.170, yb - .014), (.173, yb - .010), (.171, yb), (0, yb)], seg, 'steel', caps=(False, False))
    if lv['trim']:
        torus(m, .1985, yb + .050, .0058, seg, 4, 'brass')
        torus(m, .174, yb - .006, .0052, seg, 4, 'neon')
    for k in range(4):
        a = math.radians(45 + 90 * k); ca, sa = math.cos(a), math.sin(a)
        top = np.array([.118 * ca, yb - .010, .118 * sa]); bot = np.array([.255 * ca, .030, .255 * sa])
        tube(m, [top, bot], [.0165, .0115], ts, 'steel')
        tube(m, [bot + [0, -.030, 0], bot + [0, .004, 0]], .0135, ts, 'brass')
        if lv['trim']: tube(m, [top + (bot - top) * .02, top + (bot - top) * .08], .0215, ts, 'brass')
    r_foot = .118 + (.255 - .118) * ((yb - .010) - .33) / ((yb - .010) - .030)
    torus(m, r_foot, .33, .0105, seg, max(ts - 1, 4), 'brass')
    return m


# --------------------------------------------------------------------------- mesa de bistrô
def table(lv):
    m = Mesh(); seg, ts = lv['seg'], lv['ts']; H = TABLE_H
    # tampo: miolo escuro, friso de latão elevado e fio de luz interno
    lathe(m, [(0, H), (.352, H), (.362, H + .0005)], seg, 'top', ref=(0, 1, 0))
    lathe(m, [(.345, H - .003), (.352, H - .003), (.352, H + .001), (.372, H + .001), (.380, H + .004)], seg, 'steel', hard=(1,), ref=(0, 1, 0))
    lathe(m, [(.372, H + .0), (.386, H + .014), (.393, H + .010), (.402, H - .004), (.402, H - .016), (.392, H - .030), (.370, H - .038), (.36, H - .038)], seg, 'brass',
          hard=())
    torus(m, .366, H + .003, .0058, seg, max(ts - 1, 4), 'neon')
    lathe(m, [(.36, H - .038), (.30, H - .046), (.12, H - .046), (.07, H - .062), (.05, H - .075)], seg, 'steel', ref=(0, -1, 0))       # prato sob o tampo
    # coluna com anéis de latão
    lathe(m, [(.036, .09), (.030, .13), (.030, H - .08), (.044, H - .07)], seg, 'steel')
    if lv['trim']:
        for (y0, y1, r) in ((.13, .17, .045), (.40, .425, .040), (H - .13, H - .10, .042)):
            lathe(m, [(r - .008, y0), (r, y0 + .006), (r, y1 - .006), (r - .008, y1)], seg, 'brass')
    # base pesada, com borda de latão e fio de luz
    lathe(m, [(0, 0.0), (.205, 0.0), (.225, .008), (.230, .022), (.215, .036), (.16, .052), (.09, .070), (.050, .095), (.036, .12)], seg, 'steel')
    if lv['trim']:
        torus(m, .226, .016, .0085, seg, ts + 1, 'brass')
        torus(m, .175, .049, .0052, seg, ts, 'neon')
    return m


LV = {
    'chair_bistro': [dict(n=16, ts=5, ks=5, trim=1, stretch=1, buttons=1), dict(n=10, ts=4, ks=3, trim=0, stretch=1, buttons=0),
                     dict(n=8, ts=4, ks=2, simple=1), dict(n=5, ts=3, ks=1, simple=1)],
    'stool_bar': [dict(seg=16, ts=4, trim=1), dict(seg=10, ts=3, trim=0), dict(seg=7, ts=3, trim=0)],
    'mesa_bistro': [dict(seg=20, ts=3, trim=1), dict(seg=9, ts=3, trim=0), dict(seg=6, ts=3, trim=0)],
}
BUILD = {'chair_bistro': chair, 'stool_bar': stool, 'mesa_bistro': table}
SUF = ['', '_l1', '_l2', '_l3']

COL = {  # (cor do estofado, cor do neon) de cada variante
    'c': ((.030, .135, .165), (.25, 1.0, 1.0)),
    'm': ((.205, .040, .170), (1.0, .25, .85)),
}


def atlas(var):
    vel, neon = COL[var]
    tile = {'steel': (.105, .115, .135), 'brass': (.30, .22, .095), 'velvet': vel, 'neon': neon, 'top': (.022, .026, .034), 'rubber': (.04, .04, .045)}
    a = np.zeros((4, 4, 3))
    for k, (c, r) in MAT.items():
        a[r, c] = tile[k]; a[3 - r, c] = tile[k]                       # linhas espelhadas: vale com o v invertido ou não
    for c in range(4):
        for r in range(4):
            if not a[r, c].any(): a[r, c] = tile['steel']
    img = np.kron(a, np.ones((64, 64, 1)))
    return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))


def main(out_geo, out_tex):
    for fam, lvs in LV.items():
        for i, lv in enumerate(lvs):
            m = BUILD[fam](lv); P = np.concatenate(m.P)
            m.save(os.path.join(out_geo, fam + SUF[i] + '.npz'))
            print(fam, 'nível', i, 'tri', m.tris(), 'alt', round(P[:, 1].max(), 3), 'larg', round(P[:, 0].max() - P[:, 0].min(), 3),
                  'prof', round(P[:, 2].max() - P[:, 2].min(), 3))
    for fam in LV:
        atlas('c').save(os.path.join(out_tex, 't_%s.png' % fam), optimize=True)
        atlas('m').save(os.path.join(out_tex, 't_%s_m.png' % fam), optimize=True)


if __name__ == '__main__':
    main('.', sys.argv[1] if len(sys.argv) > 1 else '.')
