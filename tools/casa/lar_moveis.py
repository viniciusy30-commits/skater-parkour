# -*- coding: utf-8 -*-
"""Móveis e objetos: quadro local (origem + giro), peças de sala, cozinha, quarto, escritório."""
import math
from lar_base import *
import lar_base as B

class L:
    """quadro local: tudo que se põe aqui é medido a partir de (x, y, z) girado em torno do eixo vertical"""
    def __init__(s, m, x, z, ang=0.0, y=0.0, col=None):
        s.m = m; s.x = x; s.z = z; s.a = ang; s.y = y; s.co = math.cos(ang); s.si = math.sin(ang)
        s.cx = lambda lx, lz: s.x + lx * s.co - lz * s.si
        s.cz = lambda lx, lz: s.z + lx * s.si + lz * s.co
    def p(s, lx, lz): return (s.x + lx * s.co - lz * s.si, s.z + lx * s.si + lz * s.co)
    def b(s, lx, ly, lz, sx, sy, sz, c, e=0, m=None):
        wx, wz = s.p(lx, lz); (m or s.m).caixa(wx, s.y + ly, wz, sx, sy, sz, c, e, s.a)
    def bb(s, x0, x1, y0, y1, z0, z1, c, e=0, m=None):
        s.b((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, x1 - x0, y1 - y0, z1 - z0, c, e, m)
    def t(s, lx, ly, lz, perfil, c, e=0, seg=14, m=None):
        wx, wz = s.p(lx, lz); (m or s.m).torno(wx, s.y + ly, wz, perfil, c, e, seg)
    def o(s, lx, ly, lz, r, c, e=0, sy=1, seg=10, stk=6, m=None):
        wx, wz = s.p(lx, lz); (m or s.m).bola(wx, s.y + ly, wz, r, c, e, seg, stk, sy)
    def aabb(s, x0, x1, z0, z1, andar=0):
        pts = [s.p(x, z) for x in (x0, x1) for z in (z0, z1)]
        colisao(min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts), andar)

def brilho(x, y, z, r, c, horizontal=True):
    bri = B.C.bri
    bri.leque((x, y, z), (1, 0, 0), (0, 1, 0), r, c, 0, 14); bri.leque((x, y, z), (0, 0, 1), (0, 1, 0), r, c, 0, 14)
    if horizontal: bri.leque((x, y, z), (1, 0, 0), (0, 0, 1), r * .8, B.C.mul(c, .6), 0, 14)

LUZES = []   # (x, y, z): luzes de dentro que vão para o shader

def luz(x, y, z):
    g = getattr(B.C, 'G', None)
    get = g.get if isinstance(g, dict) else (lambda k, d=0: d)
    LUZES.append((round(x + get('DX_ATUAL', 0.0), 2), round(y + get('DY_ATUAL', 0.0), 2), round(z + get('DZ_ATUAL', 0.0), 2)))

# ---------- peças ----------
def vaso(m, x, z, k=1.0, y=0.0, tipo=0, andar=None):
    R = B.C.R
    cor = [0xb9704c, 0xe6dccb, 0x3f4a56][tipo % 3]
    m.torno(x, y, z, [(0, 0), (.17 * k, 0), (.24 * k, .42 * k), (.27 * k, .46 * k), (.22 * k, .46 * k), (0, .42 * k)], cor, 0, 12)
    folhas = [0x3f8a4c, 0x55a05a, 0x2f7342, 0x6cb26a]
    for i in range(22):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(0, .3) * k; h = R.uniform(.6, 1.4) * k
        m.bola(x + math.cos(a) * r, y + h, z + math.sin(a) * r, R.uniform(.1, .2) * k, R.choice(folhas), 0, 6, 4, .75)
    if andar is not None: colisao(x - .25 * k, x + .25 * k, z - .25 * k, z + .25 * k, andar)

def lampada_chao(m, x, z, y=0.0, h=1.55, cor=0xffe0a8):
    m.torno(x, y, z, [(0, 0), (.2, 0), (.2, .03), (.025, .05), (.025, h)], 0x2e2a2c, 0, 10)
    m.torno(x, y + h - .08, z, [(.27, 0), (.17, .34), (0, .34)], cor, .85, 12)
    brilho(x, y + h + .05, z, 1.3, 0x5a3c14); luz(x, y + h, z)

def quadro_parede(m, eixo, c, s, y, w, h, lado, cores, moldura_c=0x4a3426):
    """quadro pendurado: eixo 'z' plano z=c; lado = +1/-1 para onde sai da parede"""
    e = .035
    def q(s0, s1, y0, y1, cc, col):
        if eixo == 'z': m.quad((s0, y0, cc), (s1, y0, cc), (s1, y1, cc), (s0, y1, cc), col)
        else: m.quad((cc, y0, s0), (cc, y0, s1), (cc, y1, s1), (cc, y1, s0), col)
    def b(s0, s1, y0, y1, c0, c1, col):
        if eixo == 'z': bx(m, s0, s1, y0, y1, min(c0, c1), max(c0, c1), col)
        else: bx(m, min(c0, c1), max(c0, c1), y0, y1, s0, s1, col)
    b(s - w / 2 - .06, s + w / 2 + .06, y - h / 2 - .06, y + h / 2 + .06, c, c + lado * e, moldura_c)
    n = len(cores)
    for i, col in enumerate(cores):
        q(s - w / 2, s + w / 2, y - h / 2 + h * i / n, y - h / 2 + h * (i + 1) / n, c + lado * (e + .004), col)


def sofa(m, x, z, ang, comp=2.3, prof=1.0, cor=0x6b7a8f, almof=(0xd9b38c, 0x8fa3b5), andar=None, alt=.88):
    l = L(m, x, z, ang)
    # base, assento, encosto, braços, almofadas
    l.b(0, .22, 0, prof, .26, comp, 0x3a2c24)
    l.b(0, .45, .08, prof - .22, .2, comp - .32, cor)
    l.b(-prof / 2 + .13, alt / 2 + .2, 0, .26, alt - .1, comp, cor)
    for sd in (-1, 1): l.b(0, .42, sd * (comp / 2 - .14), prof, .58, .28, mix(cor, 0, .12))
    n = max(1, int(comp / .85))
    for i in range(n):
        zz = -comp / 2 + .17 + .16 + (comp - .6) * (i + .5) / n
        l.b(.08, .56, zz, prof - .3, .12, (comp - .7) / n - .03, mix(cor, 0xffffff, .08))
        l.b(-prof / 2 + .32, .88, zz, .2, .46, (comp - .7) / n - .03, mix(cor, 0xffffff, .05))
    for sd, c in zip((-1, 1), almof):
        l.b(-prof / 2 + .3, .72, sd * (comp / 2 - .55), .12, .38, .38, c); 
    for sd in (-1, 1):
        for px in (-prof / 2 + .1, prof / 2 - .1): l.b(px, .05, sd * (comp / 2 - .1), .07, .1, .07, 0x2a1f1a)
    if andar is not None: l.aabb(-prof / 2, prof / 2, -comp / 2, comp / 2, andar)

def poltrona(m, x, z, ang, cor=0xb67a5e, andar=None, w=.95):
    l = L(m, x, z, ang)
    l.b(0, .25, 0, .9, .26, w, 0x3a2c24); l.b(0, .45, .05, .72, .18, w - .3, cor)
    l.b(-.36, .75, 0, .2, .75, w, cor)
    for sd in (-1, 1): l.b(0, .5, sd * (w / 2 - .09), .9, .4, .18, mix(cor, 0, .1))
    for sx in (-.36, .36):
        for sz in (-w / 2 + .08, w / 2 - .08): l.b(sx, .06, sz, .07, .12, .07, 0x2a1f1a)
    if andar is not None: l.aabb(-.45, .45, -w / 2, w / 2, andar)

def mesa_centro(m, x, z, ang=0, comp=1.4, larg=.8, andar=None, cor=0x6e4a33, vidro=True):
    l = L(m, x, z, ang)
    l.b(0, .42, 0, comp, .06, larg, cor)
    l.b(0, .33, 0, comp - .12, .04, larg - .12, mix(cor, 0, .2))
    for sx in (-1, 1):

        for sz in (-1, 1): l.b(sx * (comp / 2 - .08), .2, sz * (larg / 2 - .08), .07, .4, .07, mix(cor, 0, .25))
    if andar is not None: l.aabb(-comp / 2, comp / 2, -larg / 2, larg / 2, andar)
    return l

def livro(l, lx, ly, lz, ang=0, cor=0xd0605a):
    l.b(lx, ly + .015, lz, .22, .03, .16, cor)

def estante(m, eixo, c, a0, a1, y0, y1, lado, prof=.38, andar=None, cor=0x5e4030, prateleiras=5):
    """estante embutida encostada em uma parede"""
    R = B.C.R
    cs = [0xc95a52, 0x4f86a6, 0xe3b64e, 0x6aa56a, 0x8b72b8, 0xe9e0cd, 0x3a3f58, 0xd18a4a]
    def box(s0, s1, h0, h1, p0, p1, col):
        if eixo == 'z': bx(m, s0, s1, h0, h1, c + lado * p0 if lado > 0 else c - p1 * 1, c + lado * p1 if lado > 0 else c - p0 * 1, col) if False else None
    def B_(s0, s1, h0, h1, p0, p1, col):
        z0, z1 = sorted((c + lado * p0, c + lado * p1))
        if eixo == 'z': bx(m, s0, s1, h0, h1, z0, z1, col)
        else: bx(m, z0, z1, h0, h1, s0, s1, col)
    B_(a0, a1, y0, y1, 0, .03, mix(cor, 0, .3))
    B_(a0, a0 + .05, y0, y1, 0, prof, cor); B_(a1 - .05, a1, y0, y1, 0, prof, cor)
    esp = (y1 - y0 - .06) / prateleiras
    for k in range(prateleiras + 1):
        yy = y0 + k * esp
        B_(a0, a1, yy, yy + .05, 0, prof, cor)
        if k < prateleiras:
            s = a0 + .08
            while s < a1 - .12:
                w = R.uniform(.05, .13); h = min(esp - .1, R.uniform(.2, .36))
                if R.random() < .05: s += .25; continue
                B_(s, s + w - .01, yy + .05, yy + .05 + h, .05, prof - .08, R.choice(cs)); s += w
    if andar is not None:
        z0, z1 = sorted((c, c + lado * prof))
        if eixo == 'z': colisao(a0, a1, z0, z1, andar)

        else: colisao(z0, z1, a0, a1, andar)

def cama(m, x, z, ang, larg=2.0, comp=2.2, cor_col=0xdfe6ee, cor_man=0x56718f, cabeceira=0x6b4a35, andar=None):
    l = L(m, x, z, ang)    # cabeceira em lx = -comp/2
    l.b(0, .2, 0, comp, .28, larg, 0x4a3426)
    l.b(0, .42, 0, comp - .06, .22, larg - .06, 0xf1ede6)
    l.b(.12, .56, 0, comp - .5, .08, larg - .04, cor_col)
    l.b(.55, .6, 0, comp * .5, .05, larg - .02, cor_man)
    l.b(.5, .62, 0, .45, .02, larg - .02, mix(cor_man, 0xffffff, .2))
    for sd in (-1, 1):
        l.b(-comp / 2 + .45, .66, sd * larg * .22, .42, .18, larg * .4 - .08, 0xfbf8f2)
    l.b(-comp / 2 - .03, .78, 0, .12, 1.25, larg + .15, cabeceira)
    l.b(-comp / 2 + .03, 1.0, 0, .05, .75, larg - .2, mix(cabeceira, 0xb0a08c, .25))
    l.b(comp / 2 + .0, .52, 0, .08, .55, larg, mix(cabeceira, 0, .1))
    if andar is not None: l.aabb(-comp / 2 - .1, comp / 2 + .05, -larg / 2 - .05, larg / 2 + .05, andar)
    return l

def criado_mudo(m, x, z, ang, andar=None, lamp=True, cor=0x6b4a35):
    l = L(m, x, z, ang)
    l.b(0, .27, 0, .45, .5, .5, cor); l.b(0, .34, 0, .42, .14, .46, mix(cor, 0, .25)); l.b(0, .62, 0, .5, .04, .55, mix(cor, 0xffffff, .1))
    l.b(.225, .34, 0, .02, .04, .12, 0xd8b868)
    if lamp:
        wx, wz = l.p(0, 0)
        B.C.G['mundo']
        m.torno(wx, l.y + .64, wz, [(0, 0), (.1, 0), (.03, .04), (.03, .3)], 0x2e2a2c, 0, 8)
        m.torno(wx, l.y + .84, wz, [(.17, 0), (.1, .24), (0, .24)], 0xffe6b8, .85, 10)
        brilho(wx, l.y + .95, wz, 1.1, 0x4a3010); luz(wx, l.y + .95, wz)
    if andar is not None: l.aabb(-.25, .25, -.27, .27, andar)

def mesa_jantar(m, x, z, ang, comp, larg, andar=None, cor=0x7a5438):
    l = L(m, x, z, ang)
    l.b(0, .73, 0, comp, .06, larg, cor)

    for sx in (-1, 1):
        for sz in (-1, 1): l.b(sx * (comp / 2 - .12), .36, sz * (larg / 2 - .12), .09, .72, .09, mix(cor, 0, .2))
    if andar is not None: l.aabb(-comp / 2, comp / 2, -larg / 2, larg / 2, andar)

def cadeira(m, x, z, ang, cor=0x7a5438, est=0xcfc6b8, h=.46):
    l = L(m, x, z, ang)
    l.b(0, h, 0, .46, .06, .46, est)
    l.b(-.21, h + .4, 0, .05, .55, .44, cor)
    for sx in (-1, 1):
        for sz in (-1, 1): l.b(sx * .19, h / 2, sz * .19, .045, h, .045, cor)

def tv_tela(m, x, y, z, larg, alt, ang=0, e=1):
    l = L(m, x, z, ang, y)
    l.b(0, 0, 0, .06, alt + .06, larg + .06, 0x101014)
    l.b(.035, 0, 0, .01, alt, larg, 0x1c2a4a, e)
    # reflexo
    l.b(.04, alt * .25, -larg * .1, .005, alt * .35, larg * .55, 0x2f4478, e)

def arcade(m, x, z, ang, cor=0x2d3b78, tela=0x66d8ff, andar=None):
    l = L(m, x, z, ang)    # frente em +lx
    l.b(-.04, .85, 0, .75, 1.7, .78, cor)
    l.b(.16, .98, 0, .35, .06, .74, mix(cor, 0, .35))      # painel
    l.b(.2, 1.05, -.2, .08, .08, .08, 0xe84a5f); l.b(.2, 1.05, .2, .08, .08, .08, 0x58d68d); l.b(.2, 1.05, 0, .06, .1, .06, 0xf5c542)
    l.b(.31, 1.38, 0, .02, .6, .62, tela, 1)
    l.b(.31, 1.72, 0, .06, .16, .74, mix(cor, 0xffffff, .12)); l.b(.345, 1.72, 0, .01, .1, .5, 0xffd24a, 1)
    l.b(-.04, 1.75, 0, .76, .08, .8, mix(cor, 0, .3))
    wx, wz = l.p(.5, 0); brilho(wx, l.y + 1.3, wz, 1.4, mix(tela, 0, .78))
    if andar is not None: l.aabb(-.4, .4, -.42, .42, andar)

def mesa_escritorio(m, x, z, ang, comp=2.2, larg=.95, andar=None, cor=0x6e4a33):
    l = L(m, x, z, ang)
    l.b(0, .74, 0, larg, .05, comp, cor)

    for sz in (-1, 1):
        l.b(0, .37, sz * (comp / 2 - .22), larg - .1, .72, .42, mix(cor, 0, .15))
        l.b(.0, .52, sz * (comp / 2 - .22), larg - .06, .02, .44, mix(cor, 0xffffff, .1))
        l.b(larg / 2 - .04, .44, sz * (comp / 2 - .22), .02, .12, .22, 0xd8b868)
    l.b(0, .52, 0, .03, .38, comp - .9, mix(cor, 0, .35))
    if andar is not None: l.aabb(-larg / 2, larg / 2, -comp / 2, comp / 2, andar)
    return l

def cadeira_escritorio(m, x, z, ang, cor=0x2c2f38):
    l = L(m, x, z, ang)
    l.t(0, 0, 0, [(0, .05), (.28, .05), (.04, .1), (.04, .42)], 0x1f2024, 0, 8)
    l.b(0, .46, 0, .52, .1, .52, cor); l.b(-.24, .84, 0, .08, .68, .5, cor); l.b(-.26, 1.2, 0, .1, .2, .42, mix(cor, 0xffffff, .1))
    for sd in (-1, 1): l.b(0, .62, sd * .29, .34, .04, .05, 0x1f2024)
