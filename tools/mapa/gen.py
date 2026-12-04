import struct, math, json, random
import numpy as np
random.seed(11)

# ===================== infraestrutura =====================
BAT = {}        # tex -> [verts list(list of 8 floats pos/nrm/uv), idx list]
GLOW = {}
BLK = []
LIGHTS = []     # (x,y,z,(r,g,b),I,R)
NEONLIGHT_BUDGET = [0]

def glow(t):
    if t.startswith('+'): return 1.0
    if t.startswith(('neon', 'bb', 'screen', 'holo', 'sign', 'wall_cyan')): return 1.0
    if t in ('wall_win', 'wall_win2', 'sky_win'): return .85
    if t in ('pool_tile', ): return .9
    if t in ('graffiti', 'graffiti2'): return .7
    if t == 'stage': return .6
    if t == 'speaker': return .5
    if t == 'led_floor': return 1.0
    return 0.0

def B(t):
    if t not in BAT:
        BAT[t] = [[], []]; GLOW[t] = glow(t)
    return BAT[t]

def V(a): return np.array(a, float)

def quad(tex, o, eu, ev, n, su=4.0, sv=4.0, ax=None, fit=False, sub=4.0, flipv=False):
    """quad subdividido (para luz por vértice). ax=(i,j): UV de mundo; fit: UV 0..1."""
    o = V(o); eu = V(eu); ev = V(ev); n = V(n)
    L1 = np.linalg.norm(eu); L2 = np.linalg.norm(ev)
    if L1 < 1e-4 or L2 < 1e-4: return
    nu = max(1, int(math.ceil(L1 / sub))); nv = max(1, int(math.ceil(L2 / sub)))
    verts, idx = B(tex)
    base = len(verts)
    for j in range(nv + 1):
        for i in range(nu + 1):
            p = o + eu * (i / nu) + ev * (j / nv)
            if fit:
                u = i / nu; v = 1 - j / nv
                if flipv: v = 1 - v
            else:
                u = p[ax[0]] / su; v = p[ax[1]] / sv
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], u, v])
    cr = np.cross(eu, ev)
    flip = np.dot(cr, n) < 0
    for j in range(nv):
        for i in range(nu):
            a = base + j * (nu + 1) + i; b = a + 1; c = a + (nu + 1); d = c + 1
            if flip: idx += [a, c, b, b, c, d]
            else: idx += [a, b, c, b, d, c]

def solid(x0, x1, y0, y1, z0, z1):
    if x1 - x0 < .04 or z1 - z0 < .04 or y1 - y0 < .04: return
    BLK.append(dict(k=0, x=round((x0 + x1) / 2, 3), z=round((z0 + z1) / 2, 3), w=round(x1 - x0, 3), d=round(z1 - z0, 3),
                    h=round(y1, 3), y0=round(y0, 3), c=-16751361, t=0, s=0, r=0))

def box(x0, x1, y0, y1, z0, z1, side='concrete', top=None, bot=None, s=6.0, sol=True, ft=None, fit=(), skip=(), sub=4.0, sv=None):
    """ft: {'+z':tex,...} textura por face; fit: faces com UV 0..1"""
    if x1 <= x0 or y1 <= y0 or z1 <= z0: return
    top = top or side
    ft = ft or {}
    sv = sv or s
    faces = {
        '+x': ((x1, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), (1, 0, 0), (2, 1)),
        '-x': ((x0, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), (-1, 0, 0), (2, 1)),
        '+z': ((x0, y0, z1), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, 1), (0, 1)),
        '-z': ((x0, y0, z0), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, -1), (0, 1)),
        '+y': ((x0, y1, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0), (0, 2)),
        '-y': ((x0, y0, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, -1, 0), (0, 2)),
    }
    for f, (o, eu, ev, n, ax) in faces.items():
        if f in skip: continue
        if f == '-y' and (bot is None and y0 < 1.0): continue
        t = ft.get(f, top if f == '+y' else (bot or side) if f == '-y' else side)
        if f in fit: quad(t, o, eu, ev, n, fit=True, sub=sub)
        else: quad(t, o, eu, ev, n, su=s, sv=sv, ax=ax, sub=sub)
    if sol: solid(x0, x1, y0, y1, z0, z1)

def light(x, y, z, col, I=1.0, R=8.0): LIGHTS.append((x, y, z, col, I, R))
CY = (.2, .9, 1.0); MG = (1.0, .25, .85); OR = (1.0, .6, .2); PU = (.6, .35, 1.0); YE = (1., .85, .3); RD = (1., .2, .2); GR = (.3, 1., .5)

def neon(x0, x1, y0, y1, z0, z1, col='cyan', lt=True):
    t = 'neon_cyan' if col == 'cyan' else 'neon_mag'
    box(x0, x1, y0, y1, z0, z1, t, sol=False, s=4, sub=6)
    L = max(x1 - x0, z1 - z0)
    if lt and L > 3 and NEONLIGHT_BUDGET[0] < 90:
        NEONLIGHT_BUDGET[0] += 1
        light((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, CY if col == 'cyan' else MG, .55, min(7, 3 + L / 4))

def beam(p0, p1, th=.15, tex='metal', th2=None):
    """barra oblíqua (só visual)"""
    p0 = V(p0); p1 = V(p1); d = p1 - p0; L = np.linalg.norm(d)
    if L < 1e-3: return
    d = d / L
    up = V((0, 1, 0)) if abs(d[1]) < .9 else V((1, 0, 0))
    a = np.cross(d, up); a /= np.linalg.norm(a); b = np.cross(d, a)
    th2 = th2 or th
    c = [p0 + a * sx * th + b * sy * th2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ctr = p0 + d * L / 2
    for i in range(4):
        j = (i + 1) % 4
        eu = c[j] - c[i]; ev = d * L
        nrm = np.cross(eu, ev); nn = np.linalg.norm(nrm)
        if nn < 1e-9: continue
        nrm = nrm / nn
        if np.dot(nrm, (c[i] + c[j]) / 2 + ev / 2 - ctr) < 0: nrm = -nrm
        quad(tex, c[i], eu, ev, nrm, su=3, sv=3, ax=(0, 1) if abs(nrm[2]) > .5 else (2, 1), sub=12)

def cylz(cx, cy, cz0, cz1, r, tex='pipe', seg=18, sol=False, s=4.0, ang=(0, 360), caps=False):
    """cilindro (ou arco) ao longo de z"""
    a0, a1 = ang; n = max(4, int(seg * (a1 - a0) / 360))
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n); t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        p0 = (cx + r * math.cos(t0), cy + r * math.sin(t0)); p1 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        tm = (t0 + t1) / 2; nrm = (math.cos(tm), math.sin(tm), 0)
        quad(tex, (p0[0], p0[1], cz0), (p1[0] - p0[0], p1[1] - p0[1], 0), (0, 0, cz1 - cz0), nrm, su=s, sv=s, ax=(0, 2), sub=6)

def cylx(cx0, cx1, cy, cz, r, tex='pipe', seg=18, ang=(0, 360), s=4.0):
    a0, a1 = ang; n = max(4, int(seg * (a1 - a0) / 360))
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n); t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        p0 = (cy + r * math.sin(t0), cz + r * math.cos(t0)); p1 = (cy + r * math.sin(t1), cz + r * math.cos(t1))
        tm = (t0 + t1) / 2; nrm = (0, math.sin(tm), math.cos(tm))
        quad(tex, (cx0, p0[0], p0[1]), (0, p1[0] - p0[0], p1[1] - p0[1]), (cx1 - cx0, 0, 0), nrm, su=s, sv=s, ax=(0, 2), sub=6)

def cylv(cx, cz, y0, y1, r, tex='pipe', seg=14, s=4.0):
    for i in range(seg):
        t0 = 2 * math.pi * i / seg; t1 = 2 * math.pi * (i + 1) / seg
        p0 = (cx + r * math.cos(t0), cz + r * math.sin(t0)); p1 = (cx + r * math.cos(t1), cz + r * math.sin(t1))
        tm = (t0 + t1) / 2
        quad(tex, (p0[0], y0, p0[1]), (p1[0] - p0[0], 0, p1[1] - p0[1]), (0, y1 - y0, 0), (math.cos(tm), 0, math.sin(tm)), su=s, sv=s, ax=(0, 1), sub=8)

# ---------- peças compostas ----------
def stairs(x0, x1, za, zb, ya, yb, axis='z', tex='concrete', top='metal', n=None, rail=True, vis=True):
    """degraus de (za,ya) até (zb,yb) ao longo de z (ou x, quando axis='x'; então x0/x1 = faixa em z)."""
    n = n or max(2, int(round(abs(yb - ya) / .5)))
    lo_y = min(ya, yb)
    for i in range(n):
        f0 = i / n; f1 = (i + 1) / n
        c0 = za + (zb - za) * f0; c1 = za + (zb - za) * f1
        lo, hi = min(c0, c1), max(c0, c1)
        ty = ya + (yb - ya) * f1
        if axis == 'z': box(x0, x1, lo_y, ty, lo, hi, tex, top=top, s=3, sol=True, skip=() if vis else ('+x','-x','+z','-z','+y','-y'))
        else: box(lo, hi, lo_y, ty, x0, x1, tex, top=top, s=3, sol=True, skip=() if vis else ('+x','-x','+z','-z','+y','-y'))
    if rail:
        if axis == 'z':
            for xx in (x0, x1): rail_line(xx, za, xx, zb, ya, 1.0, ya, yb)
        else:
            for zz in (x0, x1): rail_line(za, zz, zb, zz, ya, 1.0, ya, yb)

def rail_line(xa, za, xb, zb, y, h=1.0, ya=None, yb=None, col=None, post=3.0):
    """corrimão: barra de cima + barra do meio + postes; (ya,yb) para rampas"""
    ya = y if ya is None else ya; yb = y if yb is None else yb
    L = math.hypot(xb - xa, zb - za)
    if L < .1: return
    n = max(1, int(L / post))
    tex = 'metal'
    for i in range(n + 1):
        f = i / n; px = xa + (xb - xa) * f; pz = za + (zb - za) * f; py = ya + (yb - ya) * f
        box(px - .05, px + .05, py, py + h, pz - .05, pz + .05, 'metal', sol=False, s=2, sub=9)
    beam((xa, ya + h, za), (xb, yb + h, zb), .05, 'metal')
    beam((xa, ya + h * .5, za), (xb, yb + h * .5, zb), .035, 'metal')
    if col:
        beam((xa, ya + h + .08, za), (xb, yb + h + .08, zb), .03, 'neon_cyan' if col == 'cyan' else 'neon_mag')

def rails_box(x0, x1, z0, z1, y, h=1.0, sides='nsew', col=None, gaps=()):
    if 'n' in sides: rail_line(x0, z0, x1, z0, y, h, col=col)
    if 's' in sides: rail_line(x0, z1, x1, z1, y, h, col=col)
    if 'w' in sides: rail_line(x0, z0, x0, z1, y, h, col=col)
    if 'e' in sides: rail_line(x1, z0, x1, z1, y, h, col=col)

def ladder(x, z, face, y0, y1, w=.8):
    """escada de mão visual presa à parede. face: '+x','-x','+z','-z' = direção para onde a escada olha"""
    th = .05
    if face in ('+z', '-z'):
        for dx in (-w / 2, w / 2): box(x + dx - th, x + dx + th, y0, y1, z - .08, z + .08, 'metal', sol=False, s=2, sub=9)
        y = y0 + .4
        while y < y1: box(x - w / 2, x + w / 2, y - .03, y + .03, z - .05, z + .05, 'metal', sol=False, s=2, sub=9); y += .45
    else:
        for dz in (-w / 2, w / 2): box(x - .08, x + .08, y0, y1, z + dz - th, z + dz + th, 'metal', sol=False, s=2, sub=9)
        y = y0 + .4
        while y < y1: box(x - .05, x + .05, y - .03, y + .03, z - w / 2, z + w / 2, 'metal', sol=False, s=2, sub=9); y += .45

def panel(tex, cx, cy, cz, w, h, face='+z', th=.25, col_back='metal'):
    """painel luminoso de textura única (UV 0..1) numa face"""
    if face in ('+z', '-z'):
        box(cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, cz - th / 2, cz + th / 2, col_back, sol=False, ft={face: tex}, fit=(face,), s=2, sub=3)
    else:
        box(cx - th / 2, cx + th / 2, cy - h / 2, cy + h / 2, cz - w / 2, cz + w / 2, col_back, sol=False, ft={face: tex}, fit=(face,), s=2, sub=3)

def win_wall(x0, x1, y0, y1, z0, z1, tex='wall_win', s=8, sol=True, top='concrete'):
    box(x0, x1, y0, y1, z0, z1, tex, top=top, s=s, sol=sol)

def ac(x, z, y, w=2.2, d=2.2, h=1.4):
    box(x, x + w, y, y + h, z, z + d, 'metal', top='ac', s=2.2, sol=True)
    light(x + w / 2, y + h + .5, z + d / 2, (.5, .55, .8), .15, 4)

def crate(x, z, y, s=1.2):
    box(x, x + s, y, y + s, z, z + s, 'crate', s=s, sol=True)

def tank(cx, cz, y0, y1, r):
    cylv(cx, cz, y0, y1, r, 'pipe')
    quad('metal', (cx - r, y1, cz - r), (2 * r, 0, 0), (0, 0, 2 * r), (0, 1, 0), su=3, sv=3, ax=(0, 2))
    solid(cx - r * .8, cx + r * .8, y0, y1, cz - r * .8, cz + r * .8)

def pipe_run_v(x, z, y0, y1, r=.35): cylv(x, z, y0, y1, r, 'pipe', 10)

def glow_edge_deck(x0, x1, z0, z1, y, col='cyan', t=.12, w=.14):
    """filete neon na borda do piso"""
    neon(x0, x1, y, y + t, z0, z0 + w, col); neon(x0, x1, y, y + t, z1 - w, z1, col)
    neon(x0, x0 + w, y, y + t, z0 + w, z1 - w, col, lt=False); neon(x1 - w, x1, y, y + t, z0 + w, z1 - w, col, lt=False)

def gap_neon_v(x, z, y0, y1, col='cyan', face='+z', w=.18):
    if face in ('+z', '-z'): neon(x - w / 2, x + w / 2, y0, y1, z - .05, z + .05, col)
    else: neon(x - .05, x + .05, y0, y1, z - w / 2, z + w / 2, col)

DK = 12.0   # nível do deck principal
