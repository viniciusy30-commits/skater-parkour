# v54: bebidas de verdade para o bar: garrafas com formas e cores variadas (corpo, ombro, gargalo, tampa, rótulo),
# taças e copos, balde de gelo, coqueteleira, cesta de limões. Cada peça é pouco poligonal (poucos lados), mas tem silhueta própria.
import math, random
import numpy as np
import gen
from f11 import fl

GL = .40                                  # brilho próprio do vidro/rótulo (o clube é escuro)
_CACHE = {}

# nome: (cor do vidro, raio, altura do corpo, altura do ombro, raio do gargalo, altura do gargalo, altura da tampa, raio da tampa, tampa, faixa do rótulo)
KINDS = {
    'whisky':    ('amber', .040, .150, .035, .017, .028, .022, .021, 'gold',   (.030, .120)),
    'bourbon':   ('amber', .036, .190, .040, .016, .030, .020, .019, 'rmetal', (.040, .150)),
    'vodka':     ('clear', .033, .205, .035, .014, .035, .016, .017, 'rmetal', (.060, .160)),
    'gin':       ('green', .031, .190, .032, .013, .045, .016, .016, 'gold',   (.050, .150)),
    'bluegin':   ('blue',  .031, .190, .032, .013, .045, .016, .016, 'gold',   (.050, .150)),
    'wine':      ('green', .037, .215, .050, .0135, .050, .028, .0165, 'gold', (.050, .160)),
    'wine2':     ('black', .037, .215, .050, .0135, .050, .028, .0165, 'gold', (.050, .160)),
    'rum':       ('black', .038, .160, .030, .018, .030, .020, .020, 'gold',   (.030, .125)),
    'curacao':   ('blue',  .044, .130, .040, .016, .040, .020, .019, 'gold',   (.030, .105)),
    'amaretto':  ('pink',  .042, .140, .040, .016, .035, .020, .019, 'gold',   (.030, .110)),
    'limoncello': ('yellow', .040, .160, .040, .016, .035, .020, .019, 'gold', (.030, .130)),
    'campari':   ('red',   .037, .180, .040, .017, .025, .018, .020, 'rmetal', (.040, .150)),
    'champagne': ('green', .045, .200, .060, .019, .040, .050, .020, 'gold',   (.050, .170)),
    'tequila':   ('clear', .042, .170, .035, .016, .040, .018, .018, 'gold',   (.030, .140)),
    'bitters':   ('black', .022, .100, .020, .010, .020, .012, .012, 'rmetal', (.020, .080)),
}
LABELS = ('cream', 'black', 'red', 'blue', 'green')
# o que fica em cada prateleira (de baixo para cima): pesos por tipo
TIERS = (
    ('whisky', 'bourbon', 'rum', 'wine', 'wine2', 'whisky', 'bourbon', 'champagne'),
    ('vodka', 'tequila', 'gin', 'whisky', 'rum', 'campari', 'bluegin', 'wine'),
    ('curacao', 'amaretto', 'limoncello', 'campari', 'gin', 'bluegin', 'vodka', 'bitters'),
    ('champagne', 'wine', 'wine2', 'vodka', 'gin', 'tequila', 'curacao', 'amaretto', 'limoncello'),
)


def _batch(t):
    v, i = gen.B(t); gen.GLOW[t] = 1.0 if t.startswith('+') else GL
    return v, i


def _frustum(parts, tex, y0, y1, r0, r1, seg, a0=0., a1=2 * math.pi, vv=(0., 1.)):
    """tronco de cone (arco de a0 a a1); guarda vértices relativos em parts[tex]"""
    V, I = parts.setdefault(tex, ([], []))
    base = len(V); sl = (r0 - r1) / max(1e-6, y1 - y0)
    for k in range(seg + 1):
        a = a0 + (a1 - a0) * k / seg; c, s = math.cos(a), math.sin(a)
        n = np.array((c, sl, s)); n /= np.linalg.norm(n); u = k / seg
        V.append((r0 * c, y0, r0 * s, n[0], n[1], n[2], u, vv[0]))
        V.append((r1 * c, y1, r1 * s, n[0], n[1], n[2], u, vv[1]))
    for k in range(seg):
        a = base + 2 * k; b = a + 1; c2 = a + 2; d = a + 3
        # fica voltado para fora
        p0 = np.array(V[a][:3]); p1 = np.array(V[c2][:3]); p2 = np.array(V[b][:3]); nn = np.array(V[a][3:6])
        if np.dot(np.cross(p1 - p0, p2 - p0), nn) < 0: I += [a, b, c2, b, d, c2]
        else: I += [a, c2, b, b, c2, d]


def _template(kind, face):
    key = ('b', kind, round(face, 2))
    if key in _CACHE: return _CACHE[key]
    g, r, h, sh, nr, nh, ch, cr, cap, lab = KINDS[kind]
    P = {}
    sg = 5
    _frustum(P, 'gl_' + g, 0, h, r, r, sg)
    _frustum(P, 'gl_' + g, h, h + sh, r, nr, sg)
    _frustum(P, 'gl_' + g, h + sh, h + sh + nh, nr, nr, 4)
    _frustum(P, cap, h + sh + nh - .004, h + sh + nh + ch, cr, cr, 4)
    _CACHE[key] = P
    return P


def _label(kind, face, lbl):
    key = ('l', kind, round(face, 2), lbl)
    if key in _CACHE: return _CACHE[key]
    g, r, h, sh, nr, nh, ch, cr, cap, lab = KINDS[kind]
    P = {}
    _frustum(P, 'lb_' + lbl, lab[0], lab[1], r * 1.04, r * 1.04, 2, face - 1.0, face + 1.0)
    _CACHE[key] = P
    return P


def _put(P, x, y, z, sx=1., sy=1., sz=None):
    for tex, (V, I) in P.items():
        v, i = _batch(tex); b = len(v)
        for p in V: v.append([x + p[0] * sx, y + p[1] * sy, z + p[2] * sx, p[3], p[4], p[5], p[6], p[7]])
        i.extend(b + k for k in I)


def bottle(kind, x, y, z, face, rng, sr=1., sy=1., lbl=None, label=True):
    """face = ângulo (rad) para onde o rótulo olha: cos -> x, sen -> z"""
    _put(_template(kind, face), x, y, z, sr, sy)
    if label: _put(_label(kind, face, lbl or rng.choice(LABELS)), x, y, z, sr, sy)
    return KINDS[kind][1] * sr


# ---------------------------------------------------------------- copos e taças
def _glass(parts_fn, x, y, z):
    P = {}; parts_fn(P); _put(P, x, y, z)


def tumbler(x, y, z, drink='amber', h=.09, r=.034):
    def f(P):
        _frustum(P, '+vidro', 0, h, r * .85, r, 8)
        if drink: _frustum(P, 'gl_' + drink, .006, h * .66, r * .78, r * .9, 8)
    _glass(f, x, y, z)


def highball(x, y, z, drink='blue'):
    tumbler(x, y, z, drink, .15, .030)


def shot(x, y, z, drink='amber'):
    tumbler(x, y, z, drink, .05, .017)


def martini(x, y, z, drink='pink'):
    def f(P):
        _frustum(P, 'rmetal', 0, .004, .032, .032, 8)
        _frustum(P, 'rmetal', .004, .066, .004, .004, 4)
        _frustum(P, '+vidro', .066, .13, .006, .062, 8)
        if drink: _frustum(P, 'gl_' + drink, .076, .120, .012, .052, 8)
    _glass(f, x, y, z)


def wineglass(x, y, z, drink='red'):
    def f(P):
        _frustum(P, 'rmetal', 0, .004, .034, .034, 8)
        _frustum(P, 'rmetal', .004, .09, .004, .004, 4)
        _frustum(P, '+vidro', .09, .135, .008, .045, 8)
        _frustum(P, '+vidro', .135, .185, .045, .032, 8)
        if drink: _frustum(P, 'gl_' + drink, .10, .14, .012, .042, 8)
    _glass(f, x, y, z)


def coaster(x, y, z):
    P = {}; _frustum(P, 'rstage', 0, .005, .05, .05, 8); _put(P, x, y, z)


DRINKS = (
    lambda x, y, z: (coaster(x, y, z), tumbler(x, y + .005, z, 'amber')),
    lambda x, y, z: (coaster(x, y, z), martini(x, y + .005, z, 'pink')),
    lambda x, y, z: (coaster(x, y, z), wineglass(x, y + .005, z, 'red')),
    lambda x, y, z: (coaster(x, y, z), highball(x, y + .005, z, 'blue')),
    lambda x, y, z: (coaster(x, y, z), tumbler(x, y + .005, z, 'yellow')),
    lambda x, y, z: (coaster(x, y, z), martini(x, y + .005, z, 'green')),
    lambda x, y, z: (coaster(x, y, z), highball(x, y + .005, z, 'pink')),
    lambda x, y, z: (coaster(x, y, z), tumbler(x, y + .005, z, 'red')),
)


# ---------------------------------------------------------------- objetos de balcão
def ice_bucket(x, y, z):
    P = {}
    _frustum(P, 'rmetal', 0, .22, .11, .14, 10)
    _frustum(P, 'gold', .22, .235, .145, .145, 10)
    _frustum(P, 'gl_clear', .2, .23, .125, .125, 10)
    _put(P, x, y, z)
    for k in range(5):
        a = k * 1.26; fl(x + .06 * math.cos(a) - .025, x + .06 * math.cos(a) + .025, y + .22, y + .27, z + .06 * math.sin(a) - .025, z + .06 * math.sin(a) + .025, 'gl_clear', s=1)
    for dx in (-.05, .05): bottle('champagne', x + dx, y + .1, z + dx * .3, 0, random.Random(5), label=False)


def shaker(x, y, z):
    P = {}
    _frustum(P, 'rmetal', 0, .14, .032, .042, 8)
    _frustum(P, 'rmetal', .14, .19, .042, .03, 8)
    _frustum(P, 'gold', .19, .215, .018, .018, 6)
    _put(P, x, y, z)


def citrus_bowl(x, y, z):
    P = {}
    _frustum(P, 'rmetal', 0, .07, .07, .12, 10)
    _frustum(P, 'gold', .07, .08, .125, .125, 10)
    _put(P, x, y, z)
    for k, t in enumerate(('gl_yellow', 'gl_green', 'gl_yellow', 'gl_green', 'gl_yellow')):
        a = k * 1.26; Q = {}; _frustum(Q, t, 0, .05, .03, .026, 6); _put(Q, x + .055 * math.cos(a), y + .06, z + .055 * math.sin(a))


# ---------------------------------------------------------------- prateleiras e balcões
def shelf_row(axis, w, u0, u1, y, depth, seed, tier):
    """fileira de garrafas numa prateleira. axis 'z': parede em z = w, corre em x, clientes em +z; axis 'x': parede em x = w, corre em z, clientes em -x"""
    rng = random.Random(seed * 131 + tier)
    face = math.pi / 2 if axis == 'z' else math.pi
    pool = TIERS[tier % 4]
    u = u0
    while u < u1 - .06:
        kind = rng.choice(pool); n = rng.choice((1, 2, 2, 3, 3, 4, 5)); lbl = rng.choice(LABELS)
        if rng.random() < .07 and u < u1 - .5:                       # grupo de taças de cabeça para cima
            for j in range(rng.choice((3, 4, 5))):
                d = depth + rng.uniform(-.04, .04); x, z = (u, w + d) if axis == 'z' else (w - d, u)
                (wineglass if rng.random() < .6 else tumbler)(x, y, z, None); u += .085
            u += .06; continue
        for j in range(n):
            r = KINDS[kind][1] * rng.uniform(.95, 1.08)
            if u + r > u1 - .03: break
            d = depth + rng.uniform(-.03, .03); x, z = (u + r, w + d) if axis == 'z' else (w - d, u + r)
            bottle(kind, x, y, z, face + rng.uniform(-.35, .35) * (axis == 'z' or True), rng, r / KINDS[kind][1], rng.uniform(.93, 1.1), lbl)
            u += 2 * r + rng.uniform(.008, .03)
        u += rng.choice((0, 0, .02, .06, .12))


def counter_top(axis, edge_c, u0, u1, y, seats, seed, back_c, avoid=()):
    """coisas em cima do balcão. axis 'z': o balcão corre em x, a frente (clientes) em z = edge_c (+z) e o lado de quem serve em z = back_c;
    axis 'x': corre em z, frente em x = edge_c (clientes em -x) e lado de quem serve em x = back_c"""
    rng = random.Random(seed)
    sgn = 1 if (axis == 'z') else -1          # direção para os clientes
    P = lambda u, c: (u, c) if axis == 'z' else (c, u)
    face = math.pi / 2 if axis == 'z' else math.pi
    # um drink na frente de cada banqueta
    for s in seats:
        if rng.random() < .8:
            x, z = P(s, edge_c - sgn * .30); rng.choice(DRINKS)(x, y, z)
    # trilho de garrafas do lado de quem serve (garrafas de pronto uso) e coqueteleiras
    u = u0 + .3
    while u < u1 - .3:
        kind = rng.choice(('vodka', 'whisky', 'gin', 'rum', 'campari', 'tequila', 'bourbon', 'curacao', 'amaretto', 'limoncello'))
        x, z = P(u, back_c + sgn * .20); bottle(kind, x, y, z, face, rng, 1., rng.uniform(.95, 1.08))
        u += rng.uniform(.22, .34)
    # estações: balde de gelo, coqueteleiras, cesta de limões
    u = u0 + 2.2
    mid = (edge_c + back_c) / 2
    while u < u1 - 1.5:
        if any(abs(u + k - a) < .7 for a in avoid for k in (0, .45, .75, 1.25)): u += 1.0; continue
        x, z = P(u, mid); ice_bucket(x, y, z)
        x, z = P(u + .45, mid + sgn * .05); shaker(x, y, z)
        x, z = P(u + .75, mid - sgn * .05); shaker(x, y, z)
        x, z = P(u + 1.25, mid + sgn * .02); citrus_bowl(x, y, z)
        u += rng.uniform(4.6, 5.8)


def cabinet_top(axis, w, u0, u1, y, seed):
    """em cima do armário baixo da parede: fileiras de copos e algumas garrafas"""
    rng = random.Random(seed + 7); u = u0 + .3
    face = math.pi / 2 if axis == 'z' else math.pi
    while u < u1 - .3:
        d = .28; x, z = (u, w + d) if axis == 'z' else (w - d, u)
        t = rng.random()
        if t < .5:
            for j in range(rng.choice((3, 4, 5))):
                x, z = (u, w + d) if axis == 'z' else (w - d, u)
                (wineglass if rng.random() < .5 else tumbler)(x, y, z, None); u += .11
            u += .15
        elif t < .8:
            bottle(rng.choice(('whisky', 'vodka', 'wine', 'rum')), x, y, z, face, rng); u += .35
        else:
            u += .4
