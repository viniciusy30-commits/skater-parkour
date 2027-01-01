"""Casa do casal, piscina e jardim organizado do alto da ilha.
Executado por ilha_flutuante.py (usa tri, box, rev, blob, tubo, PISOS, PAREDES, CAIXAS... de lá)."""
from math import radians, degrees
PXC, PZC = -13.0, 5.0
FGX, FGZ = 1.4, 6.0
PB, MADC, PEDRAC = 0xf7f4ee, (0xb98457, 0xa97248, 0xc59265), (0xb9aa96, 0xa8998a, 0xcbbca6, 0x9a8c80)
VIDRO = 0x9fd8e6

def rpisc(f): return .9 * (4.15 + .72 * cos(2 * f + .5) + .38 * sin(3 * f))
def na_piscina(x, z, folga=0.): d = hypot(x - PXC, z - PZC); return d < rpisc(atan2(z - PZC, x - PXC)) + folga

def solidos_obb(x, z, su, sv, ang, y0, y1, camera=False):
    co, si = cos(ang), sin(ang)
    nu, nv = max(1, int(su / .45 + .99)), max(1, int(sv / .45 + .99))
    for i in range(nu):
        for j in range(nv):
            u, v = (i + .5) * su / nu - su / 2, (j + .5) * sv / nv - sv / 2
            cx, cz = x + u * co - v * si, z + u * si + v * co
            hx = (abs(co) * su / nu + abs(si) * sv / nv) / 2; hz = (abs(si) * su / nu + abs(co) * sv / nv) / 2
            c = (cx - hx, cx + hx, y0, y1, cz - hz, cz + hz)
            PAREDES.append(c)
            if camera: CAIXAS.append(c)
def seg(p, q): d = hypot(q[0] - p[0], q[1] - p[1]); return d, atan2(q[1] - p[1], q[0] - p[0])
def barra(p, q, y0, y1, esp, cor, mat=0):
    L, a = seg(p, q); box((p[0] + q[0]) / 2, y0, (p[1] + q[1]) / 2, L, y1 - y0, esp, cor, mat, a)
def lerp2(p, q, k): return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
def muro(p, q, y0, y1, cor=PB, esp=.26, mat=0):
    L, a = seg(p, q); barra(p, q, y0, y1, esp, cor, mat)
    solidos_obb((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, L, esp, a, y0, y1, True)
def guarda_r(p, q, y):
    L, a = seg(p, q); n = max(1, round(L / 1.2))
    for i in range(n + 1):
        c = lerp2(p, q, i / n); box(c[0], y, c[1], .05, 1.0, .05, GRAF, 0, a)
    for h in (.35, .62): barra(p, q, y + h, y + h + .025, .025, INOX)
    barra(p, q, y + 1.0, y + 1.07, .1, MAD)
    solidos_obb((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, L, .08, a, y, y + 1.07)
def ripas(p, q, y0, y1, passo=.24):
    L, a = seg(p, q)
    for i in range(int(L / passo)):
        c = lerp2(p, q, (i + .5) * passo / L); box(c[0], y0, c[1], .1, y1 - y0, .12, MADC[i % 3], 0, a)
def planta(x, y, z, s=1.0, flores=None):
    rev(x, y, z, [(.17 * s, 0), (.26 * s, .42 * s), (.23 * s, .45 * s), (0, .43 * s)], 0xe9e4da, 0, 8)
    for i in range(6):
        g = i * 1.05 + x
        tri((x, y + .4 * s, z), (x + .45 * s * cos(g), y + U(.75, 1.2) * s, z + .45 * s * sin(g)),
            (x + .3 * s * cos(g + .6), y + .6 * s, z + .3 * s * sin(g + .6)), (0x3f8a48, 0x57a552, 0x2f7040)[i % 3], 10)
    blob(x, y + .72 * s, z, .22 * s, (0x3f8a48, 0x57a552), 10)
    if flores:
        miudo(True)
        for i in range(7): blob(x + U(-.22, .22) * s, y + U(.75, 1.05) * s, z + U(-.22, .22) * s, .06 * s, (flores,), 36)
        miudo(False)
    solidos_obb(x, z, .4 * s, .4 * s, 0, y, y + .9 * s)
def floreira(p, q, y, cor=0xf48fb1):
    L, a = seg(p, q); barra(p, q, y, y + .38, .42, 0x4a4d55)
    for i in range(int(L / .35)):
        c = lerp2(p, q, (i + .5) * .35 / L)
        blob(c[0], y + .45, c[1], U(.16, .23), (0x3f8a48, 0x57a552), 10, .8)
        miudo(True)
        for k in range(4): blob(c[0] + U(-.18, .18), y + U(.5, .7), c[1] + U(-.18, .18), .055, (cor if k % 3 else 0xffffff,), 36)
        miudo(False)
    solidos_obb((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, L, .42, a, y, y + .6)
def luzinhas(p, q, y, barriga=.35):
    ant = None; era = _det[0]; miudo(True)
    for i in range(15):
        k = i / 14; c = lerp2(p, q, k); v = (c[0], y - barriga * sin(pi * k), c[1])
        if ant: tubo(ant, v, .008, .008, GRAF, 3)
        blob(v[0], v[1] - .06, v[2], .045, (0xffe09a,), 255, 1.2, 0); ant = v
    miudo(era)
def espreguicadeira(x, z, y, a, cor=0xf7f2ea):
    co, si = cos(a), sin(a)
    def P(u): return (x + u * co, z + u * si)
    box(*((P(0)[0]), y + .22, P(0)[1]), 1.35, .12, .7, cor, 0, a)
    for u in (-.55, .55): box(P(u)[0], y, P(u)[1], .09, .22, .66, MAD, 0, a)
    for k in range(4): c = P(.74 + k * .13); box(c[0], y + .24 + k * .13, c[1], .17, .12, .7, cor, 0, a)
    c = P(.9); box(c[0], y + .58, c[1], .22, .12, .42, 0x5fb7c9, 0, a)
def guardasol(x, z, y, cor):
    tubo((x, y, z), (x, y + 2.25, z), .035, .035, 0xe8e2d8, 6)
    for i in range(12):
        a, b = i * pi / 6, (i + 1) * pi / 6
        tri((x, y + 2.55, z), (x + 1.25 * cos(a), y + 2.05, z + 1.25 * sin(a)), (x + 1.25 * cos(b), y + 2.05, z + 1.25 * sin(b)), (cor, 0xfff6e8)[i % 2])
    blob(x, y + 2.6, z, .06, (cor,))
def mesa_redonda(x, z, y, n=4, cor=0xa9744a):
    rev(x, y, z, [(.3, 0), (.06, .05), (.06, .68), (.65, .7), (.65, .76), (0, .77)], cor, 0, 14)
    for i in range(n):
        a = i * 2 * pi / n + .4; cx, cz = x + cos(a), z + sin(a)
        rev(cx, y, cz, [(.14, 0), (.05, .06), (.05, .4), (.24, .42), (.24, .5), (0, .52)], 0xf1ebe0, 0, 10)
        box(x + 1.22 * cos(a), y + .48, z + 1.22 * sin(a), .07, .5, .42, 0x4f6d7a, 0, a)
    rev(x, y + .77, z, [(.07, 0), (.1, .16), (0, .17)], 0xffffff, 0, 8)
    for i in range(5): blob(x + U(-.08, .08), y + U(1.0, 1.15), z + U(-.08, .08), .065, (0xf48fb1, 0xffd45e, 0xffffff), 36)
    solidos_obb(x, z, 1.3, 1.3, 0, y, y + .8)
def pendente(x, z, y, teto):
    tubo((x, y + .2, z), (x, teto, z), .01, .01, GRAF, 4)
    rev(x, y, z, [(.26, 0), (.2, .14), (.05, .24)], GRAF, 0, 12); blob(x, y + .03, z, .1, (0xffdf9a,), 255, .7, 0)
def topiaria(x, z, s=1.0):
    rev(x, 9.0, z, [(.3 * s, 0), (.38 * s, .34 * s), (0, .32 * s)], 0x4a4d55, 0, 10)
    tubo((x, 9.3, z), (x, 9.0 + 1.5 * s, z), .05, .04, 0x6e4636, 5)
    blob(x, 9.0 + .8 * s, z, .34 * s, (0x3d8433, 0x4f9a3c), 10, 1, .06); blob(x, 9.0 + 1.5 * s, z, .25 * s, (0x4f9a3c, 0x62ab46), 10, 1, .06)
    TRONCOS.append((x, z, .36 * s, 1.6))
def lanterna(x, z):
    rev(x, 9.0, z, [(.24, 0), (.1, .12), (.09, .55), (.25, .64), (.25, .7)], 0xcfc6b4, 28, 8)
    box(x, 9.7, z, .24, .24, .24, 0xffd36e, 255); rev(x, 9.94, z, [(.34, 0), (.1, .14), (0, .26)], 0x8f8478, 28, 8)
    TRONCOS.append((x, z, .22, 1.2))
# ================================================================ a casa do casal: 26 x 13 m, simétrica no eixo x = -6
EX = -6.0
X0, X1, Z0, Z1 = EX - 13, EX + 13, 15.0, 28.0
ZV, ZU, RAIOC = 12.0, 18.0, 3.0               # sacada vai de ZV a ZU (6 m) na largura toda
ESC = (EX + 1.3, EX + 2.8, 19.4, 25.52)       # vão da escada
def caixa(x0, x1, y0, y1, z0, z1, cor, mat=0, s=False):
    bx(x0, x1, y0, y1, z0, z1, cor, mat)
    if s: solido(x0, x1, y0, y1, z0, z1)
def parede_v(p, q, y0, y1, vaos=(), cor=PB, fora=0, ripado=False):
    """parede cheia com vãos (ini, fim, peitoril, verga, tipo) medidos em metros a partir de p; tipo 'j' janela, 'p' porta"""
    L, a = seg(p, q); P = lambda s: lerp2(p, q, s / L); s = 0.
    def cheio(a0, a1):
        if a1 - a0 < .02: return
        muro(P(a0), P(a1), y0, y1, cor)
        if ripado: ripas(offs(P(a0), a, fora * .17), offs(P(a1), a, fora * .17), y0, y1, .2)
    for i0, i1, peit, verga, tipo in sorted(vaos):
        cheio(s, i0); s = i1
        u, v = P(i0), P(i1)
        if peit > 0: muro(u, v, y0, y0 + peit, cor)
        muro(u, v, y0 + verga, y1, cor)
        h0, h1 = y0 + peit, y0 + verga
        for c in (u, v): box(c[0], h0, c[1], .09, h1 - h0, .38, GRAF, 0, a)
        barra(u, v, h1 - .08, h1, .38, GRAF)
        if tipo == 'j':
            barra(u, v, h0 - .06, h0 + .05, .46, 0xe4dccd)
            n = max(1, round((i1 - i0) / .9))
            for k in range(1, n): c = lerp2(u, v, k / n); box(c[0], h0, c[1], .05, h1 - h0, .07, GRAF, 0, a)
            barra(u, v, h0 + (h1 - h0) * .68, h0 + (h1 - h0) * .68 + .04, .06, GRAF)
            miudo(True)
            for k in range(n):
                c, d = lerp2(u, v, (k + .2) / n), lerp2(u, v, (k + .55) / n)
                tubo((c[0], h0 + .2, c[1]), (d[0], h1 - .25, d[1]), .012, .012, VIDRO, 3)
            miudo(False)
            solidos_obb((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, i1 - i0, .14, a, h0, h1)
    cheio(s, L)
def offs(p, a, d): return (p[0] - sin(a) * d, p[1] + cos(a) * d)
def canto(cx, cz, r, a0, a1, n=6): return [(cx + r * cos(radians(a0 + (a1 - a0) * i / n)), cz + r * sin(radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def canto_parede(pts, y0, y1, janela):
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        L = seg(p, q)[0]
        parede_v(p, q, y0, y1, [(.06, L - .06, janela[0], janela[1], 'j')] if i in (2, 3) else [])
def contorno(x0, x1, z0, z1, r, folga=0.):
    """retângulo com os dois cantos da frente arredondados"""
    f = folga
    return canto(x0 + r, z0 + r, r + f, 180, 270, 8) + canto(x1 - r, z0 + r, r + f, 270, 360, 8) + [(x1 + f, z1 + f), (x0 - f, z1 + f)]
def dentro_forma(x, z, x0, x1, z0, z1, r):
    if not (x0 <= x <= x1 and z0 <= z <= z1): return False
    for cx in (x0 + r, x1 - r):
        if z < z0 + r and (x - cx) * (1 if cx > (x0 + x1) / 2 else -1) > 0: return hypot(x - cx, z - z0 - r) <= r
    return True
def placa(pts, y0, y1, cor, lado=PB, mat=0):
    cx = sum(p[0] for p in pts) / len(pts); cz = sum(p[1] for p in pts) / len(pts)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        tri((cx, y1, cz), (p[0], y1, p[1]), (q[0], y1, q[1]), cor, mat); tri((cx, y0, cz), (p[0], y0, p[1]), (q[0], y0, q[1]), 0xffffff)
        quad((p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1]), lado)
def tabuado(x0, x1, z0, z1, y, cores, dentro=None, larg=.4):
    nz = round((z1 - z0) / larg); nx = round((x1 - x0) / .5)
    for j in range(nz):
        a, b = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz - .015
        for i in range(nx):
            c, d = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            if dentro and not dentro((c + d) / 2, (a + b) / 2): continue
            quad((c, y, a), (d, y, a), (d, y, b), (c, y, b), cores[(j + (i + j * 2) // 5) % len(cores)])
def no_vao(x, z): return ESC[0] < x < ESC[1] and ESC[2] < z < ESC[3]
def pisos_forma(dentro, y, camera):
    for z in np.arange(ZV - 1.4, Z1 + 1.8, .2):
        ini = None
        for x in np.arange(X0 - 1, X1 + 1.01, .2):
            d = x < X1 + .8 and dentro(x + .1, z + .1)
            if d and ini is None: ini = x
            elif not d and ini is not None:
                PISOS.append((ini, x, z, z + .2, y))
                if camera: CAIXAS.append((ini, x, y - .25, y, z, z + .2))
                ini = None

def mv(x0, x1, y0, y1, z0, z1, cor, mat=0): caixa(x0, x1, y0, y1, z0, z1, cor, mat, True)
def cadeira(x, z, y, dz, cor=0x4f6d7a):
    bx(x - .26, x + .26, y + .44, y + .52, z - .26, z + .26, 0xf1ebe0); bx(x - .26, x + .26, y + .52, y + 1.05, z + dz * .22, z + dz * .28, cor)
    for i in (-.2, .2):
        for j in (-.2, .2): bx(x + i - .025, x + i + .025, y, y + .44, z + j - .025, z + j + .025, GRAF)
def cama(x, z, y):
    bx(x - 2.0, x + 2.0, y, y + .014, z - 1.9, z + 1.6, 0xe8c9b5)
    mv(x - 1.1, x + 1.1, y + .08, y + .42, z - 1.2, z + 1.15, 0x6e4636); bx(x - 1.04, x + 1.04, y + .42, y + .62, z - 1.14, z + 1.09, 0xfbf8f2)
    bx(x - 1.07, x + 1.07, y + .62, y + .68, z - 1.17, z + .35, 0x7fa7b8); bx(x - 1.08, x + 1.08, y + .68, y + .72, z - 1.0, z - .65, 0xe98a7a)
    mv(x - 1.25, x + 1.25, y, y + 1.35, z + 1.15, z + 1.3, 0x8a5a3c)
    for s in (-.5, .5): bx(x + s - .37, x + s + .37, y + .62, y + .82, z + .6, z + 1.05, 0xffffff)
    for s in (-1.6, 1.6):
        mv(x + s - .26, x + s + .26, y, y + .5, z + .7, z + 1.2, 0x8a5a3c); blob(x + s, y + .72, z + .95, .17, (0xffdf9a,), 255, 1.1, 0)

def escada():
    x0, x1, z0, z1 = ESC
    for k in range(17):
        a, b = z0 + .36 * k, z0 + .36 * (k + 1); y = F1 + .2 * (k + 1)
        bx(x0, x1, y - .09, y, a, b, MADC[k % 3]); PISOS.append((x0, x1, a, b, y))
        if k > 1: solido(x0, x1, F1, y - .3, a, b); bx(x0, x1, F1, y - .09, a, b, PB)
        bx(x0 + .03, x0 + .07, y, y + .95, a + .15, a + .19, GRAF)
    tubo((x0 + .05, F1 + 1.15, z0), (x0 + .05, F2 + .95, z1), .045, .045, GRAF, 6)
    guarda_r((x0 - .06, z0), (x0 - .06, z1 - .5), F2); guarda_r((x0, z0 - .06), (x1, z0 - .06), F2)

def faixa_flores(pts, larg, cor, passo=.55):
    """canteiro contínuo: borda de pedra, terra e touceiras iguais, uma cor só, espaçadas por igual"""
    for p, q in zip(pts, pts[1:]):
        L, a = seg(p, q)
        barra(p, q, 9.0, 9.07, larg, 0x5a4030)
        for s in (-1, 1): barra(offs(p, a, s * larg / 2), offs(q, a, s * larg / 2), 9.0, 9.17, .11, 0xe4dccd, 28)
    for p in (pts[0], pts[-1]): rev(p[0], 9.0, p[1], [(larg / 2 + .06, 0), (larg / 2 + .05, .17), (0, .18)], 0xe4dccd, 28, 10)
    sobra = passo / 2
    for p, q in zip(pts, pts[1:]):
        L, a = seg(p, q)
        while sobra < L:
            c = lerp2(p, q, sobra / L); sobra += passo
            blob(c[0], 9.22, c[1], larg * .36, (0x3f8a48, 0x4f9a3c), 10, .75, .08)
            miudo(True)
            for k in range(6):
                g = k * 1.047; r = larg * .24
                blob(c[0] + r * cos(g), 9.43, c[1] + r * sin(g), .085, (cor,), 36, .8, .05)
            blob(c[0], 9.51, c[1], .09, (0xffffff,), 36, .8, .05)
            miudo(False)
        sobra -= L
def arvore_canteiro(x, z, s, tom):
    rev(x, 9.0, z, [(1.05, 0), (1.02, .22), (.86, .23), (.84, .1), (0, .1)], 0xe4dccd, 28, 18)
    for i in range(12):
        g = i * pi / 6; blob(x + .6 * cos(g), 9.24, z + .6 * sin(g), .17, (0x3f8a48, 0x57a552), 10, .7, .05)
        blob(x + .6 * cos(g + .26), 9.36, z + .6 * sin(g + .26), .07, ((0xffffff,), (0xf48fb1,))[i % 2], 36)
    cerejeira(x, z, s, tom); solidos_obb(x, z, 1.9, 1.9, 0, 9.0, 9.4)
def banco_jardim(x, z, a):
    co, si = cos(a), sin(a)
    box(x, 9.4, z, 1.7, .09, .55, MADC[0], 0, a); box(x - si * .28, 9.55, z + co * .28, 1.7, .5, .08, MADC[1], 0, a)
    for s in (-.72, .72): box(x + co * s, 9.0, z + si * s, .1, .4, .5, GRAF, 0, a)
    solidos_obb(x, z, 1.7, .6, a, 9.0, 9.6)
def balanco_casal(x, z):
    for s in (-1.35, 1.35):
        for d in (-.55, .55): tubo((x + s, 9.0, z + d), (x + s, 11.5, z), .07, .06, MAD, 7)
        solidos_obb(x + s, z, .2, 1.0, 0, 9.0, 11.5)
    tubo((x - 1.55, 11.5, z), (x + 1.55, 11.5, z), .09, .09, MAD, 8)
    bx(x - .9, x + .9, 9.5, 9.6, z - .3, z + .35, MADC[0]); bx(x - .9, x + .9, 9.6, 10.25, z - .38, z - .3, MADC[1])
    for s in (-.7, -.05): bx(x + s, x + s + .75, 9.6, 9.72, z - .28, z + .25, (0xf7f2ea))
    for s in (-.85, .85): tubo((x + s, 9.6, z), (x + s, 11.5, z), .018, .018, GRAF, 4)
    for i in range(44): blob(x + U(-1.5, 1.5), 11.55 + U(-.1, .12), z + U(-.14, .14), U(.08, .14), (0x4f9a3c, 0x3d8433) if i % 3 else (0xf48fb1,), 10)
    solidos_obb(x, z, 1.8, .7, 0, 9.0, 10.2)


def casa():
    forro = F2 - .25
    base = lambda x, z: dentro_forma(x, z, X0, X1, Z0, Z1, RAIOC)
    cima = lambda x, z: dentro_forma(x, z, X0, X1, ZV, Z1, RAIOC)
    placa(contorno(X0, X1, Z0, Z1, RAIOC, .22), 8.98, F1 - .02, 0xb7a58f, 0x8f8478)
    tabuado(X0, X1, Z0, Z1, F1, (0xd8b48a, 0xcda77c, 0xe0bf97), base, .34)
    for z0, z1, x0, x1 in ((ZV, Z0, X0, X1), (Z1, Z1 + 1.4, EX - 3, EX + 3)):          # varanda térrea e degrau dos fundos
        caixa(x0, x1, 8.98, F1, z0, z1, 0x8d5f3a); tabuado(x0, x1, z0, z1, F1 + .006, (0x9c6a41, 0x8d5f3a, 0xa87449), None, .3)
    pisos_forma(lambda x, z: base(x, z) or (X0 <= x <= X1 and ZV <= z <= Z0 + RAIOC) or (abs(x - EX) <= 3 and Z1 <= z <= Z1 + 1.4), F1, False)
    for i in range(52):                                                               # forro do térreo
        for j in range(32):
            a, b, c, d = X0 + i * .5, X0 + (i + 1) * .5, ZV + j * .5, ZV + (j + 1) * .5
            mx, mz = (a + b) / 2, (c + d) / 2
            if no_vao(mx, mz) or not cima(mx, mz): continue
            quad((a, forro, c), (b, forro, c), (b, forro, d), (a, forro, d), 0xffffff if mz > Z0 else MADC[2])
    tabuado(X0, X1, ZV, Z1, F2, (0xcfa77a, 0xc29a6e, 0xd6b186), lambda x, z: cima(x, z) and not no_vao(x, z), .34)
    pisos_forma(lambda x, z: cima(x, z) and not no_vao(x, z), F2, True)
    pts = contorno(X0, X1, ZV, Z1, RAIOC, .22)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        barra(p, q, forro - .04, F2 + .03, .18, TRIM); barra(p, q, forro - .12, forro - .04, .09, 0xffe3ad, 255)
    # ---- térreo: janelões simétricos
    J = (.6, 2.7)
    parede_v((X0 + RAIOC, Z0), (EX - 3, Z0), F1, forro, [(.8, 6.2, .35, 2.75, 'j')])
    parede_v((EX - 3, Z0), (EX + 3, Z0), F1, forro, [(.55, 1.5, .35, 2.75, 'j'), (1.8, 4.2, 0, 2.75, 'p'), (4.5, 5.45, .35, 2.75, 'j')], MADC[1], -1, True)
    parede_v((EX + 3, Z0), (X1 - RAIOC, Z0), F1, forro, [(.8, 6.2, .35, 2.75, 'j')])
    canto_parede(canto(X0 + RAIOC, Z0 + RAIOC, RAIOC, 180, 270), F1, forro, J)
    canto_parede(canto(X1 - RAIOC, Z0 + RAIOC, RAIOC, 270, 360), F1, forro, J)
    for x in (X0, X1): parede_v((x, Z0 + RAIOC), (x, Z1), F1, forro, [(1.2, 4.2) + J + ('j',), (5.8, 8.8) + J + ('j',)])
    parede_v((X0, Z1), (EX - 3, Z1), F1, forro, [(1.4, 4.4) + J + ('j',), (5.6, 8.6) + J + ('j',)])
    parede_v((EX - 3, Z1), (EX + 3, Z1), F1, forro, [(1.9, 4.1, 0, 2.7, 'p')], MADC[1], 1, True)
    parede_v((EX + 3, Z1), (X1, Z1), F1, forro, [(1.4, 4.4) + J + ('j',), (5.6, 8.6) + J + ('j',)])
    for x in (EX - 3, EX + 3): parede_v((x, Z0), (x, Z1), F1, forro, [(1.0, 4.6, 0, 2.8, 'p')])   # sala | hall | cozinha, vãos largos
    caixa(EX - 1.17, EX - 1.09, F1, F1 + 2.7, Z0 + .15, Z0 + 1.35, 0x6e4636)
    for s in (-1, 1):
        for x in (EX + s * 3.0, EX + s * 8.0, EX + s * 12.4):                          # colunas da sacada
            z = ZV + (.9 if abs(x - EX) > 12 else .35)
            rev(x, F1, z, [(.2, 0), (.2, .25), (.11, .3), (.11, forro - F1 - .25), (.2, forro - F1 - .2), (.2, forro - F1)], TRIM, 0, 12)
            solidos_obb(x, z, .24, .24, 0, F1, forro)
        caixa(EX + s * 1.5 - .08, EX + s * 1.5 + .08, F1 + 1.75, F1 + 2.2, Z0 - .24, Z0 - .15, 0xffd36e, 255)
        planta(EX + s * 2.4, F1, 14.4, 1.2, 0xffffff)
        floreira((EX + s * 4.0, Z0 - .45), (EX + s * 9.0, Z0 - .45), F1 - .02, 0xf48fb1)
    # acabamento: rodapé de pedra e ripados espelhados
    for s in (-1, 1):
        x = EX + s * 13
        for yy in (F1, F2):
            for z0, z1 in ((22.6, 23.4), (27.2, 27.8)): ripas((x + s * .19, z0), (x + s * .19, z1), yy + .05, yy + 3.0, .2)
            for a, b in ((.3, 1.1), (4.7, 5.3), (8.9, 9.7)): ripas((EX + s * (3 + a), Z1 + .19), (EX + s * (3 + b), Z1 + .19), yy + .05, yy + 3.0, .2)
        bx(x + s * .13, x + s * .2, F1, F1 + .55, Z0 + RAIOC, Z1, 0x8f8478, 28)
        bx(min(EX + s * 3, x), max(EX + s * 3, x), F1, F1 + .55, Z1 + .13, Z1 + .2, 0x8f8478, 28)
    for yy in (forro, TETO):
        for dx in (-10.5, -7, -3.5, 0, 3.5, 7, 10.5):
            for z in (13.4, 16.8, 20.8, 25.6):
                if (no_vao(EX + dx, z) and yy == forro) or (yy == TETO and z < ZU): continue
                rev(EX + dx, yy - .015, z, [(.3, 0), (0, .004)], 0xfff1cc, 255, 12)
    escada()
    mobilia_terreo(forro)
    decoracao(forro)
    andar_de_cima()
    telhado()

def cortina(eixo, fixo, a, b, y0, y1, cor):
    """duas folhas pregueadas nas pontas da janela + varão"""
    for ini, s in ((a - .25, 1), (b + .25, -1)):
        for i in range(6):
            c = ini + s * (i * .11 + .055); prof = .07 if i % 2 else 0
            if eixo == 'x': bx(c - .058, c + .058, y0 + .06, y1, fixo - .04 + prof, fixo + .03 + prof, cor if i % 2 else 0xfbf6ee)
            else: bx(fixo - .04 + prof, fixo + .03 + prof, y0 + .06, y1, c - .058, c + .058, cor if i % 2 else 0xfbf6ee)
    v = (lambda c: (c, y1 + .06, fixo)) if eixo == 'x' else (lambda c: (fixo, y1 + .06, c))
    tubo(v(a - .35), v(b + .35), .022, .022, 0x8a6a3c, 8)
    for c in (a - .35, b + .35): blob(*v(c), .05, (0xd9b45a,))
def quadro(x, z0, z1, y0, y1, s, cor):
    """quadro na parede x, virado para o lado s: moldura, paspatur e paisagem"""
    def pl(d, a, b, c, e, k, mat=0): bx(min(x, x + s * d), max(x, x + s * d), c, e, a, b, k, mat)
    pl(.05, z0, z1, y0, y1, 0x6e4636); pl(.056, z0 + .07, z1 - .07, y0 + .07, y1 - .07, 0xfbf6ee)
    pl(.062, z0 + .16, z1 - .16, y0 + .16, y1 - .16, cor); pl(.066, z0 + .16, z1 - .16, y0 + .16, y0 + (y1 - y0) * .42, 0x5f9c6a)
    pl(.07, (z0 + z1) / 2 + .1, (z0 + z1) / 2 + .36, y1 - .52, y1 - .28, 0xffd45e, 255)
def almofada(x, y, z, cor): blob(x, y, z, .2, (cor,), 0, .72, .05)
def decoracao(forro):
    for y, topo in ((F1, 2.82), (F2, 2.78)):
        cor = 0x7fa7b8 if y == F1 else 0xe9b7a8
        jan = ((-9.2, -3.8), (3.8, 9.2)) if y == F1 else ((-9.5, -3.9), (3.9, 9.5))
        zf = (Z0 if y == F1 else ZU) + .3
        for a, b in jan: cortina('x', zf, EX + a, EX + b, y, y + topo, cor)
        for a, b in ((-11.6, -8.6), (-7.4, -4.4), (4.4, 7.4), (8.6, 11.6)): cortina('x', Z1 - .3, EX + a, EX + b, y, y + topo, cor)
    for z0 in (19.2, 23.8):
        for s in (-1, 1): cortina('z', EX + s * 12.7, z0, z0 + 3.0, F1, F1 + 2.82, 0x7fa7b8)
    quadro(EX - 3.14, 21.0, 24.0, F1 + 1.2, F1 + 2.7, -1, 0x8fd0ee); quadro(EX + 3.14, 20.4, 22.6, F1 + 1.3, F1 + 2.6, 1, 0xf6b7a8)
    quadro(EX - 3.14, 22.6, 25.4, F2 + 1.2, F2 + 2.6, -1, 0xf6b7a8); quadro(EX + 2.86, 20.0, 22.4, F2 + 1.2, F2 + 2.5, -1, 0xc9b6f2)
    quadro(EX - 2.86, 21.0, 23.4, F1 + 1.2, F1 + 2.5, 1, 0x8fd0ee)
    for i, (x, z) in enumerate(((-6.0, 19.0), (-6.0, 21.6), (-7.4, 23.4), (-9.0, 23.4))): almofada(EX + x, F1 + .62, z, (0xf2c14e, 0x4f8f8a, 0xe98a7a, 0xc39bf0)[i])
    for x, c in ((-10.4, 0xe98a7a), (-9.0, 0x5fb7c9)): almofada(EX + x, F2 + .6, 19.7, c)
    for z in (17.9, 23.9):                                   # listras dos tapetes
        for k in range(3): bx(EX - 11.0, EX - 5.8, F1 + .02, F1 + .024, z + k * .14, z + k * .14 + .06, 0x4f6d7a)
    # banheiro: vaso, box de vidro com chuveiro, toalhas
    y = F2
    mv(EX + 4.0, EX + 4.6, y, y + .45, 18.35, 19.0, 0xfbf8f2); bx(EX + 3.98, EX + 4.62, y + .45, y + .95, 18.2, 18.42, 0xfbf8f2)
    bx(EX + 10.9, EX + 12.8, y, y + .05, 21.3, 23.05, 0xcfd6da)
    for a in (10.9, 11.5, 12.1): bx(EX + a, EX + a + .04, y, y + 2.2, 21.3, 21.34, INOX)
    bx(EX + 10.9, EX + 12.8, y + 2.2, y + 2.24, 21.3, 21.34, INOX); tubo((EX + 12.75, y + 2.1, 22.2), (EX + 12.3, y + 2.2, 22.2), .025, .025, INOX, 6); rev(EX + 12.3, y + 2.15, 22.2, [(.16, 0), (.05, .06)], INOX, 0, 12)
    for i, c in enumerate((0x5fb7c9, 0xf7f2ea, 0xe98a7a)): bx(EX + 5.9 + i * .34, EX + 6.18 + i * .34, y + .85, y + .97, 22.4, 22.8, c)
    # escritório: tapete, poltrona de leitura e luminária
    tapete(EX + 6.0, EX + 10.0, 23.8, 25.8, y, 0x9fb7c9, 0xe7ecef); sofa(EX + 3.4, EX + 4.5, 24.2, 25.8, y, 'x0', 0xf2e2c4); almofada(EX + 3.95, y + .62, 25.0, 0x4f8f8a)
    tubo((EX + 3.7, y, 26.6), (EX + 3.7, y + 1.7, 26.6), .025, .025, GRAF, 6); rev(EX + 3.7, y + 1.55, 26.6, [(.28, 0), (.16, .3)], 0xffe6b0, 255, 14)
    # quarto: banco aos pés da cama, mantas e lustre
    mv(EX - 8.8, EX - 7.2, y + .05, y + .46, 23.4, 23.9, 0xe9b7a8)
def sofa(x0, x1, z0, z1, y, encosto, cor=0xe9e2d4):
    mv(x0, x1, y + .08, y + .44, z0, z1, cor)
    ex = {'x0': (x0, x0 + .25, z0, z1), 'x1': (x1 - .25, x1, z0, z1), 'z0': (x0, x1, z0, z0 + .25), 'z1': (x0, x1, z1 - .25, z1)}[encosto]
    mv(ex[0], ex[1], y + .44, y + .98, ex[2], ex[3], 0xd8cfc0)
def tapete(x0, x1, z0, z1, y, a, b):
    bx(x0, x1, y, y + .012, z0, z1, a); bx(x0 + .25, x1 - .25, y + .012, y + .02, z0 + .25, z1 - .25, b)
def estante(x, z0, z1, y, s):
    mv(x - .22, x + .22, y, y + 2.3, z0, z1, 0x6e4636)
    for k in range(4):
        z = z0 + .1
        while z < z1 - .2:
            w = U(.08, .15); bx(x + s * .22, x + s * .25, y + .18 + k * .54, y + .18 + k * .54 + U(.26, .42), z, z + w, (0xd9534f, 0x3f7f86, 0xf2c14e, 0xf7f2ea, 0x7a5a9a)[int(rng.integers(5))]); z += w + .025
def mobilia_terreo(forro):
    y = F1
    # sala (esquerda): TV na parede lateral, sofá em L, poltrona, mesa de centro, estante e lareira
    tapete(EX - 11.4, EX - 5.4, 17.6, 24.4, y, 0x9fb7c9, 0xe7ecef)
    sofa(EX - 6.6, EX - 5.5, 17.8, 24.0, y, 'x1'); sofa(EX - 9.8, EX - 6.6, 23.0, 24.0, y, 'z1')
    for z, c in ((18.2, 0xf2c14e), (20.4, 0x4f8f8a), (22.2, 0xe98a7a)): bx(EX - 6.06, EX - 5.75, y + .46, y + .92, z, z + .65, c)
    mv(EX - 9.0, EX - 7.7, y + .3, y + .4, 20.0, 21.9, 0x8a5a3c); bx(EX - 8.8, EX - 7.9, y, y + .3, 20.6, 21.3, GRAF); blob(EX - 8.35, y + .52, 21.0, .14, (0xf48fb1, 0xffffff))
    mv(EX - 12.84, EX - 12.3, y, y + .45, 18.6, 23.4, 0x5f4034); bx(EX - 12.85, EX - 12.79, y + .8, y + 2.5, 19.2, 22.8, GRAF); bx(EX - 12.79, EX - 12.77, y + .87, y + 2.43, 19.28, 22.72, 0x5a8fd0, 255)
    estante(EX - 3.4, 24.9, 27.4, y, -1)
    planta(EX - 12.2, y, 26.9, 1.3); planta(EX - 11.8, y, 17.0, 1.2); planta(EX - 4.2, y, 16.2, 1.1)
    # cozinha grande (direita): armários em L, ilha com banquetas, mesa de jantar
    mv(EX + 12.05, EX + 12.84, y, y + .9, 19.0, 27.84, 0x33555c); bx(EX + 12.0, EX + 12.86, y + .9, y + .96, 18.95, 27.86, 0xf4f1ec)
    mv(EX + 6.0, EX + 12.05, y, y + .9, 27.05, 27.84, 0x33555c); bx(EX + 5.95, EX + 12.0, y + .9, y + .96, 27.0, 27.86, 0xf4f1ec)
    mv(EX + 4.8, EX + 5.95, y, y + 2.4, 26.9, 27.84, INOX); bx(EX + 5.2, EX + 5.24, y + .9, y + 2.0, 26.86, 26.9, GRAF)
    bx(EX + 12.5, EX + 12.86, y + 1.75, y + 2.6, 19.0, 21.6, 0xf4f1ec); bx(EX + 12.5, EX + 12.86, y + 1.75, y + 2.6, 24.6, 27.86, 0xf4f1ec)
    bx(EX + 12.2, EX + 12.75, y + .96, y + .975, 22.6, 23.6, GRAF); bx(EX + 12.35, EX + 12.86, y + 2.1, y + 2.45, 22.6, 23.6, INOX)
    tubo((EX + 9.0, y + .96, 27.65), (EX + 9.0, y + 1.4, 27.65), .03, .03, INOX, 6)
    mv(EX + 8.0, EX + 9.3, y, y + .92, 21.0, 24.8, 0xa9744a); bx(EX + 7.7, EX + 9.4, y + .92, y + 1.0, 20.9, 24.9, 0xf4f1ec)
    for z in (21.8, 22.9, 24.0):
        x = EX + 7.15
        rev(x, y, z, [(.22, 0), (.04, .04), (.04, .66), (.23, .68), (.23, .78), (0, .8)], 0xe0a458, 0, 10); solidos_obb(x, z, .4, .4, 0, y, y + .8); pendente(EX + 8.6, z, y + 2.05, forro)
    for i in range(10): blob(EX + 8.6 + U(-.2, .2), y + 1.08, 23.4 + U(-.2, .2), .085, (0xf2c14e, 0xe86a4a, 0x8cc85a))
    tapete(EX + 5.6, EX + 9.6, 16.0, 19.4, y, 0xd9c4ae, 0xefe4d6)
    mesa_redonda(EX + 7.6, 17.7, y, 2); pendente(EX + 7.6, 17.7, y + 2.1, forro)
    planta(EX + 12.2, y, 17.2, 1.2); planta(EX + 4.0, y, 16.0, 1.0)
    # hall
    tapete(EX - .9, EX + .9, 16.6, 27.2, y, 0xd9c4ae, 0xefe4d6)
    mv(EX - 2.84, EX - 2.4, y, y + .8, 25.2, 27.4, 0x8a5a3c); planta(EX - 2.6, y + .8, 25.8, .55); bx(EX - 2.86, EX - 2.83, y + 1.1, y + 2.3, 25.7, 27.0, 0xbfe6f2, 255)

def andar_de_cima():
    y, teto = F2, TETO
    r = 2.6; J = (.6, 2.65); mad = MADC[1]
    parede_v((X0 + r, ZU), (EX - 3, ZU), y, teto, [(.9, 6.5, 0, 2.7, 'j')])
    parede_v((EX - 3, ZU), (EX + 3, ZU), y, teto, [(1.8, 4.2, 0, 2.7, 'p')], mad, -1, True)
    parede_v((EX + 3, ZU), (X1 - r, ZU), y, teto, [(.9, 6.5, 0, 2.7, 'j')])
    canto_parede(canto(X0 + r, ZU + r, r, 180, 270), y, teto, J)
    canto_parede(canto(X1 - r, ZU + r, r, 270, 360), y, teto, J)
    parede_v((X0, ZU + r), (X0, Z1), y, teto, [(1.6, 5.4) + J + ('j',)])
    parede_v((X1, ZU + r), (X1, Z1), y, teto, [(.6, 2.4) + J + ('j',), (4.4, 6.6) + J + ('j',)])
    parede_v((X0, Z1), (EX - 3, Z1), y, teto, [(1.4, 4.4) + J + ('j',), (5.6, 8.6) + J + ('j',)])
    parede_v((EX - 3, Z1), (EX + 3, Z1), y, teto, [(1.6, 4.4) + J + ('j',)])
    parede_v((EX + 3, Z1), (X1, Z1), y, teto, [(1.4, 4.4) + J + ('j',), (5.6, 8.6) + J + ('j',)])
    parede_v((EX - 3, ZU), (EX - 3, Z1), y, teto, [(.8, 3.0, 0, 2.7, 'p')])
    parede_v((EX + 3, ZU), (EX + 3, Z1), y, teto, [(.5, 1.2 + .9, 0, 2.7, 'p'), (7.6, 9.4, 0, 2.7, 'p')])
    parede_v((EX + 3, 23.2), (X1, 23.2), y, teto)
    # quarto de casal 10 x 10: cama no centro da parede lateral, closet, penteadeira e cantinho de leitura
    cama(EX - 8.0, 25.4, y)
    mv(X0 + .16, X0 + .85, y, y + 2.6, 24.6, 27.8, 0xf1ebe0)
    for z in (25.4, 26.2, 27.0): bx(X0 + .85, X0 + .88, y + .1, y + 2.5, z, z + .03, GRAF)
    mv(EX - 3.9, EX - 3.15, y, y + .75, 24.6, 26.8, 0xf2e2c4); bx(EX - 3.18, EX - 3.15, y + .9, y + 2.0, 25.0, 26.4, 0xbfe6f2, 255)
    tapete(EX - 11.4, EX - 8.0, 19.0, 21.8, y, 0xe8c9b5, 0xf7ecdf)
    sofa(EX - 11.0, EX - 8.4, 19.2, 20.2, y, 'z0', 0xf2e2c4); mesa_redonda(EX - 9.7, 21.2, y, 0)
    planta(EX - 12.2, y, 22.2, 1.2); planta(EX - 4.0, y, 18.8, 1.0); pendente(EX - 8.0, 23.4, y + 2.4, teto)
    # banheiro (direita, frente)
    mv(EX + 9.6, EX + 12.2, y, y + .64, 19.2, 20.9, 0xfbf8f2); quad((EX + 9.75, y + .655, 19.35), (EX + 12.05, y + .655, 19.35), (EX + 12.05, y + .655, 20.75), (EX + 9.75, y + .655, 20.75), 0x7fe0ee, 200)
    mv(EX + 5.6, EX + 8.4, y, y + .85, 22.3, 23.05, 0x8a5a3c); bx(EX + 6.0, EX + 8.0, y + 1.1, y + 2.2, 23.03, 23.06, 0xbfe6f2, 255)
    planta(EX + 12.2, y, 22.5, 1.0); tapete(EX + 6.0, EX + 8.6, 19.6, 21.4, y, 0x9fb7c9, 0xe7ecef)
    # escritório do casal (direita, fundo)
    mv(EX + 5.2, EX + 10.2, y + .72, y + .8, 26.9, 27.75, 0xa9744a)
    for x in (EX + 5.3, EX + 10.1): bx(x - .04, x + .04, y, y + .72, 27.0, 27.65, GRAF)
    for x in (EX + 6.5, EX + 8.9):
        bx(x - .42, x + .42, y + .95, y + 1.45, 27.6, 27.65, GRAF); bx(x - .38, x + .38, y + .99, y + 1.41, 27.58, 27.6, 0x9ad0ff, 255)
        cadeira(x, 26.3, y, -1, 0xe98a7a)
    estante(EX + 12.6, 24.0, 26.6, y, -1); planta(EX + 12.2, y, 27.3, 1.0)
    # sacada grande: guarda-corpo em toda a volta, sofás, espreguiçadeiras, mesa e floreiras espelhadas
    pts = contorno(X0, X1, ZV, Z1, RAIOC, .02)
    for p, q in zip(pts[:18], pts[1:18]): guarda_r(p, q, y)
    for x in (X0, X1): guarda_r((x, ZV + RAIOC), (x, ZU + 2.6), y)
    for s in (-1, 1):
        floreira((EX + s * 3.5, ZV + .45), (EX + s * 9.5, ZV + .45), y, 0xf48fb1)
        espreguicadeira(EX + s * 10.2, 14.4, y, radians(-90))
        solidos_obb(EX + s * 10.2, 14.4, .8, 1.6, 0, y, y + .55)
        planta(EX + s * 12.0, y, 15.6, 1.1, 0xf48fb1)
    sofa(EX - 7.6, EX - 5.0, 16.4, 17.4, y, 'z1'); mesa_redonda(EX - 6.3, 14.6, y, 0)
    mesa_redonda(EX + 6.3, 15.2, y, 2)
    luzinhas((X0 + 2, ZU - .25), (EX, ZU - .25), TETO - .15, .25); luzinhas((EX, ZU - .25), (X1 - 2, ZU - .25), TETO - .15, .25)

def telhado():
    r = 2.6
    pts = contorno(X0, X1, ZU - .8, Z1, r, .6)
    placa(pts, TETO, TETO + .3, 0xe6e0d4, TRIM)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        barra(p, q, TETO + .3, TETO + .55, .2, TRIM); barra(p, q, TETO - .05, TETO, .08, 0xffe3ad, 255)
    for z in np.arange(ZU - 1.4, Z1 + .6, .6): CAIXAS.append((X0 - .6, X1 + .6, TETO, TETO + .35, z, z + .6))
    for s in (-1, 1):
        cx = EX + s * 7.5
        for k in range(4):
            x = cx - 2.4 + k * 1.6
            quad((x - .7, TETO + .36, 20.0), (x + .7, TETO + .36, 20.0), (x + .7, TETO + .9, 22.4), (x - .7, TETO + .9, 22.4), 0x24406e)
        bx(cx - 3.2, cx + 3.2, TETO + .3, TETO + .58, 24.6, 26.4, MADC[2])
        for i in range(19): blob(cx - 3.0 + i * .33, TETO + .68, 25.5 + U(-.6, .6), U(.22, .34), (0x57a552, 0x6fb04a), 10, .7)
    rev(EX, TETO + .3, 22.5, [(1.7, 0), (1.7, .2), (1.45, .22)], TRIM, 0, 24); rev(EX, TETO + .5, 22.5, [(1.45, 0), (.8, .42), (0, .55)], 0xa9e4f0, 0, 24)

# ================================================================ piscina e cantinhos
PU, PZ0, PZ1 = 6.0, 2.0, 9.0                     # piscina: 12 x 7 m, centrada no eixo
def na_piscina(x, z, folga=0.): return abs(x - EX) < PU + .4 + folga and PZ0 - .4 - folga < z < PZ1 + .4 + folga
PADS = ((EX - 14.0, 4.0, 3.4), (EX + 14.0, 4.0, 3.4), (EX - 16.0, 22.0, 2.7), (EX + 16.0, 22.0, 2.7))
def lazer():
    def agua(x0, x1, z0, z1, y, cor):
        nx, nz = max(1, int(x1 - x0)), max(1, int(z1 - z0))
        for i in range(nx):
            for j in range(nz):
                a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                quad((a, y, c), (b, y, c), (b, y, d), (a, y, d), cor, 200)
    x0, x1 = EX - PU, EX + PU
    agua(x0, x1, PZ0, PZ1, 9.14, 0x35bcd8)
    agua(x0 + 1.2, x1 - 1.2, PZ0 + 1.2, PZ1 - 1.2, 9.142, 0x1f9fc9)
    for a, b, c, d in ((x0 - .5, x1 + .5, PZ0 - .5, PZ0), (x0 - .5, x1 + .5, PZ1, PZ1 + .5), (x0 - .5, x0, PZ0, PZ1), (x1, x1 + .5, PZ0, PZ1)):   # borda de travertino
        n = max(1, int(max(b - a, d - c)))
        for i in range(n):
            if b - a > d - c: bx(a + (b - a) * i / n, a + (b - a) * (i + 1) / n - .02, 9.0, 9.24, c, d, (0xf2ede2, 0xe9e2d2)[i % 2], 28)
            else: bx(a, b, 9.0, 9.24, c + (d - c) * i / n, c + (d - c) * (i + 1) / n - .02, (0xf2ede2, 0xe9e2d2)[i % 2], 28)
    for k, w in enumerate((1.6, 1.1, .6)):       # degraus submersos nos dois cantos da frente
        for s in (-1, 1): agua(min(EX + s * PU, EX + s * (PU - w)), max(EX + s * PU, EX + s * (PU - w)), PZ0, PZ0 + w, 9.15 + k * .004, (0x6fdde2, 0x86e4e8, 0x9debee)[k])
    rev(EX, 9.0, PZ1 - .6, [(1.6, 0), (1.55, .42), (1.3, .44), (1.25, .3)], 0xece6da, 28, 28); rev(EX, 9.36, PZ1 - .6, [(1.28, 0), (0, .01)], 0x7fe9f2, 200, 28)   # spa para dois
    for i in range(20): blob(EX + U(-.9, .9), 9.39, PZ1 - .6 + U(-.9, .9), U(.04, .08), (0xffffff,), 200, .6)
    fx, fz = EX - 2.6, 4.6                       # boia de flamingo
    for i in range(14): blob(fx + .55 * cos(i * pi / 7), 9.24, fz + .55 * sin(i * pi / 7), .19, (0xff8fb3,), 0, .8, .05)
    for k in range(6): blob(fx + .55 + .04 * k, 9.34 + k * .13, fz, .11, (0xff8fb3,), 0, 1, .03)
    blob(fx + .9, 10.06, fz, .17, (0xff8fb3,), 0, .9, .03)
    for s in (-1, 1):
        x = EX + s * 7.8
        for z in (3.8, 6.4): espreguicadeira(x, z, 9.04, 0 if s > 0 else pi); solidos_obb(x, z, 1.6, .8, 0, 9.0, 9.6)
        guardasol(x, 5.1, 9.04, 0xef5f7e); solidos_obb(x, 5.1, .1, .1, 0, 9.0, 11.5)

def fogueira(x, z):
    rev(x, 9.06, z, [(.75, 0), (.7, .34), (.5, .36), (.46, .14), (0, .14)], 0x8f8478, 28, 20)
    for i in range(12): blob(x + U(-.25, .25), 9.3 + U(0, .35), z + U(-.25, .25), U(.05, .12), (0xffb347, 0xff7a3c, 0xffe07a), 255, 1.7, .3)
    solidos_obb(x, z, 1.2, 1.2, 0, 9.0, 9.5)
    for base_ang in (pi / 2, -pi / 2):                # dois sofazinhos curvos, um de cada lado
        for i in range(3):
            f = base_ang + (i - 1) * .36
            px, pz = x + 2.0 * cos(f), z + 2.0 * sin(f)
            box(px, 9.06, pz, .74, .36, .66, 0xece6da, 0, f + pi / 2); box(x + 2.36 * cos(f), 9.4, z + 2.36 * sin(f), .8, .5, .18, 0x4f8f8a, 0, f + pi / 2)
            if i == 1: box(x + 2.18 * cos(f), 9.43, z + 2.18 * sin(f), .36, .3, .14, 0xe98a7a, 0, f + pi / 2)
            solidos_obb(px, pz, .6, .6, 0, 9.0, 9.6)
def pergola(x, z):
    for sx in (-1.9, 1.9):
        for sz in (-1.9, 1.9):
            box(x + sx, 9.0, z + sz, .2, 2.9, .2, MADC[1], 0); solidos_obb(x + sx, z + sz, .22, .22, 0, 9.0, 11.9)
    for sz in (-1.9, 1.9): box(x, 11.9, z + sz, 4.6, .18, .2, MADC[0], 0)
    for i in range(11): box(x - 2.0 + i * .4, 12.08, z, .12, .1, 4.4, MADC[2], 0)
    for i in range(70): blob(x + U(-2.2, 2.2), 12.18 + U(0, .2), z + U(-2.2, 2.2), U(.1, .2), (0x4f9a3c, 0x3d8433) if i % 4 else (0xc39bf0, 0xffffff), 10, .7)
    bx(x - 1.15, x + 1.15, 9.06, 9.4, z - .95, z + .95, MADC[0]); bx(x - 1.1, x + 1.1, 9.4, 9.62, z - .9, z + .9, 0xf7f2ea); bx(x - 1.15, x + 1.15, 9.4, 10.2, z + .95, z + 1.1, MADC[1])
    for s, c in ((-.55, 0xe98a7a), (.55, 0x5fb7c9)): bx(x + s - .38, x + s + .38, 9.62, 9.82, z + .45, z + .88, c)
    solidos_obb(x, z, 2.3, 2.0, 0, 9.0, 9.7)
    for sx in (-1.9, 1.9): luzinhas((x + sx, z - 1.9), (x + sx, z + 1.9), 11.8, .25)

# ================================================================ jardim: caminhos numa grade de 1 m (sempre ligados)
PEDRAS_C = (0xe3dccd, 0xdbd3c2, 0xe8e2d5)
TRAV = (0xeee3cc, 0xe6d9bf)
def R(u0, u1, z0, z1): return (EX + u0, EX + u1, z0, z1)
DECK_PISCINA = R(-10, 10, 0, 12)
RUAS = [R(-21, 21, -10, -8), R(-21, 21, 32, 34), R(-21, -19, -10, 34), R(19, 21, -10, 34),   # passeio em volta
        R(-2, 2, -12, 0), R(-6, -4, -13, -8), R(4, 6, -13, -8), DECK_PISCINA, R(-19, -10, 3, 5), R(10, 19, 3, 5),                 # eixo da escada, piscina, travessas
        R(-19, -17, 21, 23), R(17, 19, 21, 23), R(-2, 2, 29, 32)]                           # balanço, piquenique, fundos
CASA_R = R(-13, 13, ZV, Z1)
def dentro_r(r, x, z): return r[0] < x < r[1] and r[2] < z < r[3]
def pavimentado(x, z): return any(dentro_r(r, x, z) for r in RUAS) and not na_piscina(x, z, .1)
def no_pad(x, z, f=0.): return any(hypot(x - a, z - b) < r + f for a, b, r in PADS)
def caminhos():
    for i in range(-26, 26):
        for k in range(-15, 37):
            x, z = EX + i + .5, k + .5
            if not pavimentado(x, z): continue
            a, b, c, d = EX + i, EX + i + 1, k, k + 1
            trav = dentro_r(DECK_PISCINA, x, z)
            quad((a, 9.025, c), (b, 9.025, c), (b, 9.025, d), (a, 9.025, d), 0xb3a793, 28)
            cor = TRAV[(i + k) % 2] if trav else PEDRAS_C[(i * 7 + k * 3) % 3]
            g = .025
            quad((a + g, 9.045, c + g), (b - g, 9.045, c + g), (b - g, 9.045, d - g), (a + g, 9.045, d - g), cor, 28)
            for dx, dz, p, q in ((-1, 0, (a, c), (a, d)), (1, 0, (b, c), (b, d)), (0, -1, (a, c), (b, c)), (0, 1, (a, d), (b, d))):
                v = (x + dx, z + dz)
                if not pavimentado(*v) and not na_piscina(*v, .1) and not dentro_r(CASA_R, *v) and not no_pad(x + dx * .55, z + dz * .55) and not (3.8 < abs(v[0] - EX) < 6.2 and v[1] < -12) and not (abs(v[0] - EX) < 3 and 28 < v[1] < 29.5):
                    barra(p, q, 9.0, 9.11, .16, 0x9d907c, 28)
    for a, b, r in PADS:
        n = 40
        for i in range(n):
            u, v = i * 2 * pi / n, (i + 1) * 2 * pi / n
            P = lambda t, rr: (a + rr * cos(t), b + rr * sin(t))
            for j in range(3):
                r0, r1 = r * j / 3, r * (j + 1) / 3 - .03
                q = [P(u, r0), P(u, r1), P(v - .012, r1), P(v - .012, r0)]
                quad(*[(w[0], 9.058, w[1]) for w in q], PEDRAS_C[(i // 2 + j) % 3], 28)
            quad(*[(w[0], 9.035, w[1]) for w in (P(u, 0), P(u, r), P(v, r), P(v, 0))], 0xb3a793, 28)
            m = P((u + v) / 2, r + .1)
            if not pavimentado(*m): barra(P(u, r + .06), P(v, r + .06), 9.0, 9.11, .14, 0x9d907c, 28)

# ---- inventário dos objetos do jardim: o inspetor confere que nada encosta em nada
OBJ = []          # (nome, x0, x1, z0, z1, pode_no_caminho)
def reg(nome, x, z, sx, sz, caminho=False): OBJ.append((nome, x - sx / 2, x + sx / 2, z - sz / 2, z + sz / 2, caminho))
def bed(u0, z0, u1, z1, cor):
    """canteiro reto de (u0,z0) a (u1,z1)"""
    p, q = (EX + u0, z0), (EX + u1, z1)
    faixa_flores([p, q], .8, cor)
    OBJ.append(('canteiro', min(p[0], q[0]) - .4, max(p[0], q[0]) + .4, min(p[1], q[1]) - .4, max(p[1], q[1]) + .4, False))
def arco_rosas(z):
    for s in (-1, 1): tubo((EX + s * 2.3, 9.0, z), (EX + s * 2.3, 11.4, z), .09, .09, TRIM, 10); solidos_obb(EX + s * 2.3, z, .2, .2, 0, 9.0, 11.4)
    ant = None
    for i in range(25):
        u = pi * i / 24; p = (EX - 2.3 * cos(u), 11.4 + 1.2 * sin(u), z)
        if ant: tubo(ant, p, .07, .07, TRIM, 8)
        ant = p
        for k in range(10): blob(p[0] + U(-.14, .14), p[1] + U(-.1, .16), p[2] + U(-.16, .16), U(.055, .1), (0x4f9a3c, 0x3d8433) if k % 3 else (0xff8fa8, 0xffffff, 0xef5f7e), 10)
def jardim_alto():
    caminhos()
    for s in (-1, 1):
        cor = 0xf48fb1
        bed(s * 3.0, -7.0, s * 3.0, -1.2, cor)                       # eixo de entrada
        
        bed(s * 11.0, -7.0, s * 17.0, -7.0, 0xc39bf0)                # quadrantes da frente
        bed(s * 17.4, -5.6, s * 17.4, 1.2, 0xffd45e)
        bed(s * 17.4, 7.2, s * 17.4, 11.0, 0xffd45e)
        arvore_canteiro(EX + s * 7.0, -4.0, .55, 0); reg('cerejeira', EX + s * 7.0, -4.0, 2.2, 2.2)
        arvore_canteiro(EX + s * 16.2, 13.8, .55, 2); reg('cerejeira', EX + s * 16.2, 13.8, 2.2, 2.2)
        bed(s * 13.5, 16.6, s * 13.5, 19.2, cor)                     # junto às laterais da casa
        bed(s * 13.5, 24.8, s * 13.5, 27.6, cor)
        bed(s * 17.6, 25.6, s * 17.6, 30.6, 0x8fb4ff)
        bed(s * 4.0, 29.4, s * 11.6, 29.4, 0xffa9c9)                 # fundos
        bed(s * 4.0, 31.0, s * 11.6, 31.0, 0xffffff)
        bed(s * 22.4, -6.0, s * 22.4, 9.0, cor)                      # borda junto à balaustrada
        bed(s * 22.4, 13.0, s * 22.4, 30.0, 0xc39bf0)
        bed(s * 7.0, -11.2, s * 17.5, -11.2, 0x8fb4ff)
        bed(s * 3.0, 35.2, s * 19.0, 35.2, 0xffa9c9)
        topiaria(EX + s * 2.7, 30.2, 1.1); reg('topiaria', EX + s * 2.7, 30.2, .8, .8)
        for u, z in ((9.4, -5.4), (11.6, 11.0), (15.2, 30.6)):
            topiaria(EX + s * u, z, 1.0); reg('topiaria', EX + s * u, z, .75, .75)
        for z in (-7.4, -1.0, 9.0, 16.0, 27.0, 31.4):                # luminárias espelhadas no passeio
            lanterna(EX + s * 18.45, z); reg('lanterna', EX + s * 18.45, z, .5, .5)
        banco_jardim(EX + s * 12.6, 9.6, 0); reg('banco', EX + s * 12.6, 9.6, 1.7, .6)
    fogueira(PADS[0][0], PADS[0][1]); reg('fogueira', PADS[0][0], PADS[0][1], 4.9, 4.9, True)
    pergola(PADS[1][0], PADS[1][1]); reg('pergola', PADS[1][0], PADS[1][1], 4.6, 4.6, True)
    balanco_casal(PADS[2][0], 22.0); reg('balanco', PADS[2][0], 22.0, 3.2, 1.2, True)
    copia_piquenique(PADS[3][0], 22.0); reg('piquenique', PADS[3][0], 22.0, 4.4, 4.4, True)
    arco_rosas(-10.9)
    # capim em tufos só onde há gramado livre
    miudo(True)
    n = 0
    for gx in np.arange(EX - 24, EX + 24, .42):
        for gz in np.arange(-12.5, 36.5, .42):
            x, z = gx + U(-.18, .18), gz + U(-.18, .18)
            a, d = polar(x, z)
            if d > rplato(a) - .9 or pavimentado(x, z) or no_pad(x, z, .25) or na_piscina(x, z, .5) or dentro_r((CASA_R[0] - .4, CASA_R[1] + .4, CASA_R[2] - .2, CASA_R[3] + .4), x, z) or (abs(x - EX) < 3.2 and 28 <= z < 29.6): continue
            if any(o[1] - .1 < x < o[2] + .1 and o[3] - .1 < z < o[4] + .1 for o in OBJ): continue
            g = U(0, 6.28); co, si = cos(g), sin(g); cg = (0x5da63f, 0x79bd4e, 0x8ccb5a)[n % 3]; n += 1
            for s in (-1, 1):
                bx_, bz_ = x + s * .07 * co, z + s * .07 * si
                tri((bx_ - .028 * si, 9.0, bz_ + .028 * co), (bx_ + .028 * si, 9.0, bz_ - .028 * co), (bx_ + s * .07 * co, 9.0 + U(.09, .17), bz_ + s * .07 * si), cg, (5, 5, 36))
    miudo(False)
    print('tufos de grama', n)
def ocupado_alto(x, z, f=0.):
    return (dentro_r((CASA_R[0] - .3 - f, CASA_R[1] + .3 + f, CASA_R[2] - .3 - f, CASA_R[3] + .3 + f), x, z) or na_piscina(x, z, 1.2 + f) or no_pad(x, z, f))
