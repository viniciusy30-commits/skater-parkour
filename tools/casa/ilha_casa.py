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
# ================================================================ a casa do casal: x -16..4, z 12..22, eixo em x = -6
X0, X1, Z0, Z1, ZU, EX, RAIOC = -16.0, 4.0, 12.0, 22.0, 14.0, -6.0, 2.6
ESC = (-5.4, -4.14, 14.6, 20.72)                 # vão da escada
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
    for z in np.arange(Z0 - 2.4, Z1 + .5, .2):
        ini = None
        for x in np.arange(X0 - 1, X1 + 1.01, .2):
            d = x < X1 + .8 and dentro(x + .1, z + .1)
            if d and ini is None: ini = x
            elif not d and ini is not None:
                PISOS.append((ini, x, z, z + .2, y))
                if camera: CAIXAS.append((ini, x, y - .25, y, z, z + .2))
                ini = None

def casa():
    y1, y2, teto = F1, F2, TETO
    forro = F2 - .25
    base = lambda x, z: dentro_forma(x, z, X0, X1, Z0, Z1, RAIOC)
    # ---- pisos e lajes
    placa(contorno(X0, X1, Z0, Z1, RAIOC, .22), 8.98, F1 - .02, 0xb7a58f, 0x8f8478)       # baldrame de pedra
    tabuado(X0, X1, Z0, Z1, F1, (0xd8b48a, 0xcda77c, 0xe0bf97), base, .34)
    caixa(X0, X1, 8.98, F1, 9.6, Z0, 0x8d5f3a); tabuado(X0, X1, 9.6, Z0, F1 + .006, (0x9c6a41, 0x8d5f3a, 0xa87449))
    caixa(-9, -3, 8.98, F1, Z1, Z1 + 1.4, 0x8d5f3a); tabuado(-9, -3, Z1, Z1 + 1.4, F1 + .006, (0x9c6a41, 0xa87449))
    pisos_forma(lambda x, z: base(x, z) or (X0 <= x <= X1 and 9.6 <= z <= Z0 + RAIOC) or (-9 <= x <= -3 and Z1 <= z <= Z1 + 1.4), F1, False)
    for j in range(40):                  # laje do andar de cima (forro claro, vão da escada)
        for i in range(40):
            a, b, c, d = X0 + i * .5, X0 + (i + 1) * .5, Z0 + j * .25, Z0 + (j + 1) * .25
            if no_vao((a + b) / 2, (c + d) / 2) or not base((a + b) / 2, (c + d) / 2): continue
            quad((a, forro, c), (b, forro, c), (b, forro, d), (a, forro, d), 0xffffff)
    tabuado(X0, X1, Z0, Z1, F2, (0xcfa77a, 0xc29a6e, 0xd6b186), lambda x, z: base(x, z) and not no_vao(x, z), .34)
    pts = contorno(X0, X1, Z0, Z1, RAIOC, .22)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        barra(p, q, forro - .04, F2 + .03, .16, TRIM); barra(p, q, forro - .1, forro - .04, .08, 0xffe3ad, 255)
    pisos_forma(lambda x, z: base(x, z) and not no_vao(x, z), F2, True)
    # ---- térreo: fachada
    J = (.85, 2.5)
    parede_v((X0 + RAIOC, Z0), (-8, Z0), y1, forro, [(1.0, 4.4, .55, 2.55, 'j')])
    parede_v((-8, Z0), (-4, Z0), y1, forro, [(.9, 3.1, 0, 2.6, 'p')], MADC[1], -1, True)
    parede_v((-4, Z0), (X1 - RAIOC, Z0), y1, forro, [(1.0, 4.4, .55, 2.55, 'j')])
    canto_parede(canto(X0 + RAIOC, Z0 + RAIOC, RAIOC, 180, 270), y1, forro, J)
    canto_parede(canto(X1 - RAIOC, Z0 + RAIOC, RAIOC, 270, 360), y1, forro, J)
    parede_v((X0, Z0 + RAIOC), (X0, Z1), y1, forro, [(2.4, 4.6) + J + ('j',)])
    parede_v((X1, Z0 + RAIOC), (X1, Z1), y1, forro, [(2.4, 4.6) + J + ('j',)])
    parede_v((X0, Z1), (-8, Z1), y1, forro, [(2.6, 5.4) + J + ('j',)])
    parede_v((-8, Z1), (-4, Z1), y1, forro, [(.5, 2.1, 0, 2.6, 'p')])
    parede_v((-4, Z1), (X1, Z1), y1, forro, [(2.6, 5.4) + J + ('j',)])
    # divisórias: sala | hall | cozinha
    parede_v((-8, Z0), (-8, Z1), y1, forro, [(2.2, 6.0, 0, 2.7, 'p')])
    parede_v((-4, Z0), (-4, Z1), y1, forro, [(.4, 2.5, 0, 2.7, 'p')])
    # porta da frente aberta e marquise curva
    caixa(-7.06, -6.98, F1, F1 + 2.55, Z0 + .15, Z0 + 1.2, 0x6e4636); caixa(-6.98, -6.95, F1 + 1.0, F1 + 1.5, Z0 + 1.0, Z0 + 1.06, INOX)
    mq = [(EX + 2.7 * cos(pi + pi * i / 16), Z0 + 1.7 * sin(pi + pi * i / 16)) for i in range(17)]
    placa(mq, forro - .12, forro + .08, TRIM, TRIM)
    for s in (-1, 1):
        x = EX + s * 2.15
        tubo((x, F1, 11.0), (x, forro - .1, 11.0), .07, .07, GRAF, 8); solidos_obb(x, 11.0, .16, .16, 0, F1, forro)
        caixa(EX + s * 1.55 - .08, EX + s * 1.55 + .08, F1 + 1.75, F1 + 2.15, Z0 - .24, Z0 - .15, 0xffd36e, 255)
        planta(EX + s * 2.7, F1, 11.4, 1.15, 0xffffff)
    # floreiras sob as janelas da frente
    for a, b in ((-12.4, -9.0), (-3.0, .4)): floreira((a, Z0 - .4), (b, Z0 - .4), F1 - .02, 0xf48fb1)
    # acabamento: rodapé de pedra, painéis ripados nos fundos e laterais, luzes no forro
    for p, q, fora in (((X0, Z0 + RAIOC), (X0, Z1), 1), ((X1, Z1), (X1, Z0 + RAIOC), 1), ((X0, Z1), (-8, Z1), -1), ((-4, Z1), (X1, Z1), -1)):
        L, a = seg(p, q)
        for yy in (F1, F2):
            for k0, k1 in ((.01, .17), (.83, .99)) if abs(a) > .1 and abs(abs(a) - pi) > .1 else ((.03, .24), (.76, .97)):
                u, v = lerp2(p, q, k0), lerp2(p, q, k1); d = .19 if (q[0] - p[0] < 0 or (abs(q[0] - p[0]) < .01 and (p[0] > EX) == (q[1] > p[1]))) else -.19
                if abs(q[0] - p[0]) < .01: d = .19 if (p[0] < EX) == (q[1] > p[1]) else -.19
                else: d = .19
                ripas(offs(u, a, d), offs(v, a, d), yy + .05, yy + 3.0, .2)
    for a0, a1 in ((X0, -8), (-4, X1)): bx(a0, a1, F1, F1 + .55, Z1 + .13, Z1 + .2, 0x8f8478, 28)
    for xx in (X0 - .2, X1 + .13): bx(xx, xx + .07, F1, F1 + .55, Z0 + RAIOC, Z1, 0x8f8478, 28)
    for yy in (forro, TETO):
        for x in (-14.5, -11.5, -6.0, -2.0, 1.8):
            for z in (14.6, 17.4, 20.2):
                if yy == forro and no_vao(x, z): continue
                rev(x, yy - .015, z, [(.3, 0), (0, .004)], 0xfff1cc, 255, 12)
    escada()
    mobilia_terreo(forro)
    andar_de_cima()
    telhado()

def escada():
    x0, x1, z0, z1 = ESC
    for k in range(17):
        a, b = z0 + .36 * k, z0 + .36 * (k + 1); y = F1 + .2 * (k + 1)
        bx(x0, x1, y - .09, y, a, b, MADC[k % 3]); PISOS.append((x0, x1, a, b, y))
        if k > 1: solido(x0, x1, F1, y - .3, a, b); bx(x0, x1, F1, y - .09, a, b, PB)
        bx(x0 + .03, x0 + .07, y, y + .95, a + .15, a + .19, GRAF)
    tubo((x0 + .05, F1 + 1.15, z0), (x0 + .05, F2 + .95, z1), .045, .045, GRAF, 6)
    guarda_r((x0 - .06, z0), (x0 - .06, z1 - .5), F2); guarda_r((x0, z0 - .06), (x1, z0 - .06), F2)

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

def mobilia_terreo(forro):
    y = F1
    # sala: sofá em L de frente para a TV (parede da esquerda)
    bx(-14.6, -10.2, y, y + .014, 14.4, 19.4, 0x9fb7c9); bx(-14.3, -10.5, y + .014, y + .022, 14.7, 19.1, 0xe7ecef)
    mv(-10.6, -9.6, y + .08, y + .42, 14.6, 19.2, 0xe9e2d4); mv(-9.85, -9.6, y + .42, y + .95, 14.6, 19.2, 0xd8cfc0)
    mv(-12.6, -10.6, y + .08, y + .42, 18.2, 19.2, 0xe9e2d4); mv(-12.6, -10.6, y + .42, y + .95, 18.95, 19.2, 0xd8cfc0)
    for z, c in ((15.1, 0xf2c14e), (16.5, 0x4f8f8a), (17.9, 0xe98a7a)): bx(-10.08, -9.86, y + .45, y + .88, z, z + .65, c)
    mv(-13.0, -11.7, y + .28, y + .38, 16.0, 17.6, 0x8a5a3c); bx(-12.8, -11.9, y, y + .28, 16.6, 17.0, GRAF); blob(-12.35, y + .5, 16.8, .13, (0xf48fb1, 0xffffff))
    mv(-15.85, -15.3, y, y + .45, 14.9, 19.3, 0x5f4034); bx(-15.86, -15.8, y + .8, y + 2.4, 15.5, 18.7, GRAF); bx(-15.8, -15.78, y + .87, y + 2.33, 15.57, 18.63, 0x5a8fd0, 255)
    planta(-15.2, y, 20.8, 1.3); planta(-9.0, y, 21.2, 1.1); planta(-14.4, y, 13.3, 1.1)
    # cozinha: bancada em L, ilha com dois bancos e mesa para dois
    mv(3.05, 3.84, y, y + .9, 15.0, 21.84, 0x33555c); bx(3.0, 3.86, y + .9, y + .96, 14.95, 21.86, 0xf4f1ec)
    mv(-1.0, 3.05, y, y + .9, 21.06, 21.84, 0x33555c); bx(-1.05, 3.0, y + .9, y + .96, 21.0, 21.86, 0xf4f1ec)
    mv(-2.1, -1.1, y, y + 2.3, 21.0, 21.84, INOX); bx(-1.9, -1.86, y + .9, y + 1.9, 20.96, 21.0, GRAF)
    bx(3.5, 3.86, y + 1.75, y + 2.5, 15.0, 17.6, 0xf4f1ec); bx(3.5, 3.86, y + 1.75, y + 2.5, 19.4, 21.86, 0xf4f1ec)
    bx(3.2, 3.75, y + .96, y + .975, 18.1, 19.0, GRAF); bx(3.35, 3.86, y + 2.0, y + 2.3, 18.1, 19.0, INOX)
    tubo((1.0, y + .96, 21.65), (1.0, y + 1.35, 21.65), .03, .03, INOX, 6)
    mv(-.1, .9, y, y + .92, 16.2, 19.4, 0xa9744a); bx(-.35, 1.0, y + .92, y + 1.0, 16.1, 19.5, 0xf4f1ec)
    for z in (17.0, 18.6):
        rev(-.75, y, z, [(.22, 0), (.04, .04), (.04, .66), (.23, .68), (.23, .78), (0, .8)], 0xe0a458, 0, 10); solidos_obb(-.75, z, .4, .4, 0, y, y + .8); pendente(.35, z, y + 2.05, forro)
    mesa_redonda(-1.2, 13.9, y, 2); pendente(-1.2, 13.9, y + 2.1, forro)
    for i in range(8): blob(.35 + U(-.18, .18), y + 1.08, 17.8 + U(-.18, .18), .085, (0xf2c14e, 0xe86a4a, 0x8cc85a))
    planta(3.2, y, 13.6, 1.1)
    # hall: aparador, espelho, quadro e tapete
    bx(-7.4, -6.0, y, y + .012, 13.4, 20.4, 0xd9c4ae)
    mv(-7.84, -7.45, y, y + .8, 19.0, 20.8, 0x8a5a3c); planta(-7.62, y + .8, 20.4, .5); bx(-7.86, -7.83, y + 1.1, y + 2.2, 19.3, 20.5, 0xbfe6f2, 255)

def andar_de_cima():
    y, teto = F2, TETO
    r = 2.2; J = (.75, 2.45)
    mad = MADC[1]
    parede_v((X0 + r, ZU), (-8, ZU), y, teto, [(.8, 5.0, 0, 2.55, 'j')], mad, -1, True)
    parede_v((-8, ZU), (-4, ZU), y, teto, [(1.2, 2.8, 0, 2.55, 'p')])
    parede_v((-4, ZU), (X1 - r, ZU), y, teto, [(1.6, 4.2, .9, 2.45, 'j')])
    canto_parede(canto(X0 + r, ZU + r, r, 180, 270), y, teto, J)
    canto_parede(canto(X1 - r, ZU + r, r, 270, 360), y, teto, J)
    parede_v((X0, ZU + r), (X0, Z1), y, teto, [(1.6, 3.8) + J + ('j',)])
    parede_v((X1, ZU + r), (X1, Z1), y, teto, [(1.0, 2.6) + J + ('j',), (4.0, 5.4) + J + ('j',)])
    parede_v((X0, Z1), (-8, Z1), y, teto, [(2.6, 5.4) + J + ('j',)])
    parede_v((-8, Z1), (-4, Z1), y, teto, [(.6, 2.2) + J + ('j',)])
    parede_v((-4, Z1), (X1, Z1), y, teto, [(2.6, 5.4) + J + ('j',)])
    parede_v((-8, ZU), (-8, Z1), y, teto, [(1.0, 3.0, 0, 2.6, 'p')])
    parede_v((-4, ZU), (-4, Z1), y, teto, [(6.8, 7.75, 0, 2.6, 'p')])
    parede_v((-4, 18.2), (X1, 18.2), y, teto, [(1.6, 3.2, 0, 2.6, 'p')])
    # quarto de casal: cama, guarda-roupa, poltrona
    cama(-12.4, 19.3, y)
    mv(X0 + .16, X0 + .8, y, y + 2.5, 16.2 + 3.9, 21.8, 0xf1ebe0)
    mv(-9.0, -8.18, y, y + 2.5, 19.2, 21.8, 0xf1ebe0)
    for z in (19.9, 20.5, 21.1): bx(-9.03, -9.0, y + .1, y + 2.4, z, z + .03, GRAF)
    mv(-15.4, -14.4, y, y + .45, 15.6, 16.6, 0xf2e2c4); planta(-9.0, y, 14.8, 1.0); pendente(-12.4, 18.0, y + 2.4, teto)
    # banheiro (frente, direita): banheira e pia
    mv(1.4, 3.6, y, y + .62, 14.6, 16.0, 0xfbf8f2); quad((1.55, y + .635, 14.75), (3.45, y + .635, 14.75), (3.45, y + .635, 15.85), (1.55, y + .635, 15.85), 0x7fe0ee, 200)
    mv(-3.84, -3.3, y, y + .85, 15.4, 17.4, 0x8a5a3c); bx(-3.86, -3.83, y + 1.1, y + 2.1, 15.6, 17.2, 0xbfe6f2, 255); planta(3.2, y, 17.5, .9)
    # escritório do casal (fundo, direita): mesa longa com duas cadeiras e estante
    mv(-1.6, 2.4, y + .72, y + .8, 20.9, 21.7, 0xa9744a)
    for x in (-1.5, 2.3): bx(x - .04, x + .04, y, y + .72, 21.0, 21.6, GRAF)
    for x in (-.6, 1.4):
        bx(x - .42, x + .42, y + .95, y + 1.45, 21.55, 21.6, GRAF); bx(x - .38, x + .38, y + .99, y + 1.41, 21.53, 21.55, 0x9ad0ff, 255)
        cadeira(x, 20.35, y, -1, 0xe98a7a)
    mv(3.4, 3.84, y, y + 2.2, 18.5, 20.6, 0x6e4636)
    for s in range(4):
        z = 18.6
        while z < 20.45:
            w = U(.08, .15); bx(3.37, 3.4, y + .16 + s * .52, y + .16 + s * .52 + U(.26, .4), z, z + w, (0xd9534f, 0x3f7f86, 0xf2c14e, 0xf7f2ea, 0x7a5a9a)[int(rng.integers(5))]); z += w + .025
    # sacada: guarda-corpo, floreiras e duas poltronas
    pts = contorno(X0, X1, Z0, Z1, RAIOC, .02)
    for p, q in zip(pts[:18], pts[1:18]): guarda_r(p, q, y)
    guarda_r((X0, Z0 + RAIOC), (X0, ZU + 2.2), y); guarda_r((X1, Z0 + RAIOC), (X1, ZU + 2.2), y)
    for a, b, c in ((-13.0, -10.0, 0xf48fb1), (-2.0, 1.0, 0xc39bf0)): floreira((a, Z0 + .4), (b, Z0 + .4), y, c)
    for x in (-8.6, -3.4): espreguicadeira(x, 13.0, y, radians(-90))
    mesa_redonda(-1.0, 13.1, y, 0)
    luzinhas((X0 + 2, ZU - .25), (EX, ZU - .25), TETO - .15, .25); luzinhas((EX, ZU - .25), (X1 - 2, ZU - .25), TETO - .15, .25)

def telhado():
    r = 2.2
    pts = contorno(X0, X1, ZU, Z1, r, .6)
    placa(pts, TETO, TETO + .3, 0xe6e0d4, TRIM)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        barra(p, q, TETO + .3, TETO + .5, .18, TRIM); barra(p, q, TETO - .05, TETO, .07, 0xffe3ad, 255)
    for z in np.arange(ZU - .6, Z1 + .6, .6): CAIXAS.append((X0 - .6, X1 + .6, TETO, TETO + .35, z, z + .6))
    for s in (-1, 1):                     # volumes e placas solares, espelhados
        cx = EX + s * 5.5
        for k in range(3):
            x = cx - 1.6 + k * 1.6
            quad((x - .7, TETO + .36, 17.0), (x + .7, TETO + .36, 17.0), (x + .7, TETO + .9, 18.8), (x - .7, TETO + .9, 18.8), 0x24406e)
        bx(cx - 2.4, cx + 2.4, TETO + .3, TETO + .55, 20.0, 21.4, MADC[2])
        for i in range(14): blob(cx - 2.2 + i * .34, TETO + .65, 20.7 + U(-.4, .4), U(.2, .32), (0x57a552, 0x6fb04a), 10, .7)
    rev(EX, TETO + .3, 17.6, [(1.3, 0), (1.3, .18), (1.1, .2)], TRIM, 0, 24); rev(EX, TETO + .46, 17.6, [(1.1, 0), (.6, .3), (0, .4)], 0xa9e4f0, 0, 24)

# ================================================================ piscina, fogueira
def lazer():
    N = 72
    def pp(i, e=0.0, k=1.0):
        f = i * 2 * pi / N; r = rpisc(f) * k + e; return (PXC + r * cos(f), PZC + r * sin(f))
    def anel(k0, e0, k1, e1, y0, y1, cor, mat=0):
        for i in range(N):
            a, b, c, d = pp(i, e0, k0), pp(i + 1, e0, k0), pp(i + 1, e1, k1), pp(i, e1, k1)
            quad((a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y1, c[1]), (d[0], y1, d[1]), cor(i) if callable(cor) else cor, mat)
    for i in range(N):
        a, b = pp(i, 0, .5), pp(i + 1, 0, .5); tri((PXC, 9.13, PZC), (a[0], 9.13, a[1]), (b[0], 9.13, b[1]), 0x1f9fc9, 200)
    anel(.5, 0, .76, 0, 9.13, 9.13, 0x35bcd8, 200); anel(.76, 0, 1, 0, 9.13, 9.13, 0x6fdde2, 200)
    anel(1, -.06, 1, -.06, 9.0, 9.22, 0x2a8fb0)
    anel(1, -.06, 1, .4, 9.22, 9.22, lambda i: (0xf2ede2, 0xe9e2d2)[i % 2], 28)
    anel(1, .4, 1, .4, 9.22, 9.05, 0xd8d0c0, 28)
    anel(1, .4, 1, 1.1, 9.05, 9.05, lambda i: (0xd9d1c1, 0xd3cab9)[(i // 2) % 2], 28)      # calçada contínua em volta
    anel(1, 1.1, 1, 1.22, 9.07, 9.07, 0xa8998a, 28)
    anel(1, -.02, 1, .02, 9.23, 9.23, 0xbdf6ff, 255)
    sx, sz = pp(27, -.3)                 # hidromassagem para dois
    rev(sx, 9.0, sz, [(1.3, 0), (1.25, .5), (1.0, .52), (.95, .3)], 0xece6da, 28, 22); rev(sx, 9.44, sz, [(1.0, 0), (0, .01)], 0x7fe9f2, 200, 22)
    for i in range(16): blob(sx + U(-.7, .7), 9.47, sz + U(-.7, .7), U(.04, .08), (0xffffff,), 200, .6)
    fx, fz = PXC + .4, PZC + .4
    for i in range(14): blob(fx + .55 * cos(i * pi / 7), 9.24, fz + .55 * sin(i * pi / 7), .19, (0xff8fb3,), 0, .8, .05)
    for k in range(6): blob(fx + .55 + .04 * k, 9.34 + k * .13, fz, .11, (0xff8fb3,), 0, 1, .03)
    blob(fx + .9, 10.06, fz, .17, (0xff8fb3,), 0, .9, .03)
    for x in (-14.4, -12.2): espreguicadeira(x, 10.9, F1, radians(90)); solidos_obb(x, 11.0, .8, 1.6, 0, F1, F1 + .55)
    guardasol(-13.3, 11.2, F1, 0xef5f7e)
    # fogueira com sofá curvo
    rev(FGX, 8.94, FGZ, [(3.0, 0), (2.95, .11), (0, .12)], 0xd9d1c1, 28, 36)
    rev(FGX, 9.0, FGZ, [(3.14, 0), (3.12, .09), (3.0, .09)], 0xa8998a, 28, 36)
    rev(FGX, 9.06, FGZ, [(.85, 0), (.8, .38), (.58, .4), (.54, .16), (0, .16)], 0x8f8478, 28, 18)
    for i in range(16): blob(FGX + U(-.35, .35), 9.34 + U(0, .42), FGZ + U(-.35, .35), U(.06, .15), (0xffb347, 0xff7a3c, 0xffe07a), 255, 1.7, .3)
    solidos_obb(FGX, FGZ, 1.5, 1.5, 0, 9.0, 9.5)
    for i in range(11):
        f = -1.5 + i * .3; x, z = FGX + 2.25 * cos(f), FGZ + 2.25 * sin(f)
        box(x, 9.06, z, .7, .38, .72, 0xece6da, 0, f + pi / 2); box(FGX + 2.62 * cos(f), 9.44, FGZ + 2.62 * sin(f), .74, .45, .2, 0x4f8f8a, 0, f + pi / 2)
        if i in (2, 8): box(FGX + 2.4 * cos(f), 9.46, FGZ + 2.4 * sin(f), .4, .32, .16, 0xe98a7a, 0, f + pi / 2)
        solidos_obb(x, z, .6, .6, 0, 9.0, 9.6)

# ================================================================ jardim organizado
ANEL_R, ANEL_L = 16.4, 1.7
PEDRAS_C = (0xe3dccd, 0xdbd3c2, 0xe8e2d5)
def ocupado_alto(x, z, f=0.):
    return ((X0 - .3 - f <= x <= X1 + .3 + f and 9.4 - f <= z <= Z1 + .3 + f) or na_piscina(x, z, 1.25 + f)
            or hypot(x - FGX, z - FGZ) < 3.2 + f)
def ponto(a, r): return (PC[0] + r * cos(a), PC[1] + r * sin(a))
def caminho_reto(p, q, larg, y=9.045):
    L, a = seg(p, q); n = max(1, round(L / .8)); nw = max(2, round(larg / .8))
    for i in range(n):
        for j in range(nw):
            u0, u1 = i / n, (i + 1) / n - .03 / L
            w0, w1 = -larg / 2 + j * larg / nw, -larg / 2 + (j + 1) * larg / nw - .03
            c = [offs(lerp2(p, q, u), a, w) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
            quad(*[(v[0], y, v[1]) for v in c], PEDRAS_C[(i + j) % 2], 28)
    for s in (-1, 1): barra(offs(p, a, s * (larg / 2 + .08)), offs(q, a, s * (larg / 2 + .08)), 9.0, 9.09, .16, 0xa8998a, 28)
def anel_calcado():
    n = 150
    for i in range(n):
        a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n - .002
        for j in range(2):
            r0 = ANEL_R - ANEL_L / 2 + j * ANEL_L / 2; r1 = r0 + ANEL_L / 2 - .03
            quad(*[(v[0], 9.04, v[1]) for v in (ponto(a, r0), ponto(b, r0), ponto(b, r1), ponto(a, r1))], PEDRAS_C[(i + j) % 2], 28)
        for r in (ANEL_R - ANEL_L / 2 - .08, ANEL_R + ANEL_L / 2 + .08):
            barra(ponto(a, r), ponto((i + 1) * 2 * pi / n, r), 9.0, 9.09, .16, 0xa8998a, 28)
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

def jardim_alto():
    anel_calcado()
    eixo_topo = ponto(A0, ANEL_R + .6)
    caminho_reto(arco(A0 - .02, RS - .4, 0)[::2], eixo_topo, 2.2)      # da escada ao anel
    caminho_reto((EX, -3.6), (EX, 9.6), 2.6, 9.05)                     # eixo da frente
    caminho_reto((EX, 23.4), (EX, 27.8), 2.0, 9.05)                    # eixo do fundo
    caminho_reto((-8.4, 1.0), (EX - 1.4, 1.0), 1.4, 9.048)             # até a piscina
    caminho_reto((EX + 1.4, 1.0), (.4, 3.4), 1.4, 9.048)               # até a fogueira
    # borda florida contínua junto à balaustrada, em oito trechos espelhados
    cores = (0xf48fb1, 0xc39bf0, 0xffa9c9, 0x8fb4ff)
    for k in range(8):
        a0 = -pi / 2 + k * pi / 4 + .05; a1 = a0 + pi / 4 - .1
        pts = [ponto(a0 + (a1 - a0) * i / 9, 18.05) for i in range(10)]
        pts = [p for p in pts if not (A0 - .08 < polar(*p)[0] < A0 + .3)]
        if len(pts) > 2: faixa_flores(pts, .8, cores[min(k, 7 - k)])
    # luminárias iguais por dentro do anel
    for k in range(16):
        a = -pi / 2 + (k + .5) * pi / 8; x, z = ponto(a, ANEL_R - 1.25)
        if not ocupado_alto(x, z, .2) and not (A0 - .15 < a < A0 + .2): lanterna(x, z)
    # eixo da frente: canteiros espelhados
    for s in (-1, 1):
        x = EX + s * 1.95
        faixa_flores([(x, -2.8), (x, -.2)], .7, 0xf48fb1); faixa_flores([(x, 2.4 if s < 0 else 3.6), (x, 8.6)], .7, 0xf48fb1)
        faixa_flores([(EX + s * 1.6, 23.9), (EX + s * 1.6, 27.0)], .6, 0xffd45e)
    faixa_flores([(-2.6, 9.0), (3.8, 9.0)], .7, 0xffffff)
    # cerejeiras em canteiros redondos, em pares espelhados
    for s in (-1, 1):
        arvore_canteiro(EX + s * 4.6, -1.4, .5, 0)
        arvore_canteiro(EX + s * 12.6, 15.0, .52, 0 if s < 0 else 2)
        faixa_flores([(EX + s * 10.8, 13.0), (EX + s * 10.8, 20.6)], .75, 0xc39bf0)
        topiaria(EX + s * 2.4, 23.6, 1.0)
        banco_jardim(EX + s * 12.2, 10.0, pi / 2 * s)
    for s_ in (-1, 1):                  # arcos de canteiro nos gramados da frente e canteiros junto aos fundos
        pts = [ponto(-pi / 2 + s_ * b, 14.55) for b in (.36, .47, .58, .69, .80, .91, 1.02, 1.13)]
        trecho = []
        for p in pts + [None]:
            if p is not None and not ocupado_alto(p[0], p[1], .35): trecho.append(p); continue
            if len(trecho) > 1: faixa_flores(trecho, .85, 0xffd45e if len(trecho) < 4 else 0xffa9c9)
            trecho = []
        faixa_flores([(EX + s_ * 3.3, 22.7), (EX + s_ * 9.4, 22.7)], .6, 0xf48fb1)
        topiaria(EX + s_ * 10.8, 22.2, 1.0); topiaria(EX + s_ * 10.8, 11.9, 1.0)
        topiaria(EX + s_ * 1.9, -3.4, 1.0)
    for i in range(12):                  # arco de rosas na entrada do eixo
        u, v = pi * i / 12, pi * (i + 1) / 12
        p = (EX - 1.75 * cos(u), 11.0 + 1.1 * sin(u), -3.0); q = (EX - 1.75 * cos(v), 11.0 + 1.1 * sin(v), -3.0)
        tubo(p, q, .07, .07, TRIM, 6)
        for k in range(11): blob(p[0] + U(-.16, .16), p[1] + U(-.12, .15), p[2] + U(-.16, .16), U(.06, .11), (0x4f9a3c, 0x3d8433) if k % 3 else (0xff8fa8, 0xffffff), 10)
    for x in (EX - 1.75, EX + 1.75): tubo((x, 9.0, -3.0), (x, 11.0, -3.0), .08, .08, TRIM, 8); solidos_obb(x, -3.0, .18, .18, 0, 9.0, 11.0)
    balanco_casal(-11.4, 24.0)
    copia_piquenique(-1.3, 24.4)
