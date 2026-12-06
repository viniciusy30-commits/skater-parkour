# v71 (sobre a v68): SEM pilares e SEM orbe simples — escultura-skate de neon (deck em pe com aneis, helice de orbes e pedestal) de cada lado
#  + painel de FURINHOS na parede da entrada que solta NEVOA (lote aditivo '+fumaca', shader uAnim 17 em DiscoMesh.kt). ESCULTURA = False volta aos pilares
# v68 (sobre a v67): o jardim de flores foi rejeitado pelo José ("tá horrível") — no lugar, fileira de pilares
#  altos de LED (neon_path) com esferas brilhantes (scene14 colonnade) nas mesmas faixas da entrada
# v67 (sobre a v66): mural da divisória vira synthwave (sol listrado + ondas + estrelas, em scene14 divider) e
#  a entrada vira um jardim de flores neon na faixa toda (scene14 garden/neon_flower): saem as esculturas
#  (monument2 aposentado), os booths do foyer e os booths pequenos do ground_east (viram canteiros)
# v66 (sobre a v65): entrada refeita — muro/divisória e fachada da porta em neon detalhado (scene14 divider +
#  entrance_facade), esculturas novas grandes ocupando a faixa dos sofás removidos (scene14 monument2) e
#  booths da entrada com modelo novo sem U apertado (booth_entry, no foyer e no ground_east)
# v65 (sobre a v64): lustres REMOVIDOS de todo o clube (chandelier virou no-op) e área dos sofás escurecida
#  (pendentes e luzes coloridas do lounge mais fracas em scene14, halo dos tapetes mais estreito em f11.rug)
# v64 (sobre a v61): lustre novo simétrico com globos quentes; mesa de centro redonda refeita; canto do sofá
#  em U fechado em L; colunas de booths alinhadas na mesma lista de z e banquetas no mesmo ritmo, sem a
#  mesinha espremida entre os pares (nem no térreo nem no mezanino)
# v61 (sobre a v60): SEM PLANTAS e TODOS OS SOFÁS REFEITOS
#  - plantas dos vãos, vasos atrás das banquetas e plantinhas das mesinhas: removidas
#  - sofá novo (biblioteca abaixo): pés de latão, caixa escura com friso dourado, almofadas de assento com borda,
#    encosto inclinado em capitonê (losangos com botões), rolo no topo, braços redondos, almofadas soltas inclinadas
#  - texturas novas de veludo (tex17.py), mais claras que as antigas: o sofá aparece no escuro do clube
#  - booths em U, lounges (sofá + 2 poltronas viradas um pouco para a mesa), banquetas, camarotes, bancos da entrada e do banheiro
#    passam a usar o mesmo sofá; tudo virado para a pista / palco / centro e espelhado leste <-> oeste
#  - espaçamento regular entre os booths do andar de baixo; tapetes das banquetas centralizados (mesma folga nos 4 lados)
import sys, os, math, inspect
import numpy as np
import scene14 as S14
import scene13 as S13, scene12 as S12, scene11 as S11, scene11b as S11b, f11 as F11
import gen
from scene14 import *

# ---------------------------------------------------------------- texturas
def tuf(col): return 'sofa_plum' if col in ('mag', 'MG') else 'sofa_teal'
def pln(col): return tuf(col) + '_p'
S11.SWAP.update({'sofa_plum': 'sofa_teal', 'sofa_teal': 'sofa_plum', 'sofa_plum_p': 'sofa_teal_p', 'sofa_teal_p': 'sofa_plum_p'})


# ---------------------------------------------------------------- quadro local (l = lateral, d = da frente para o fundo, y = altura do piso)
class Fr:
    def __init__(s, x, z, el, ed, y=0.0):
        s.o = np.array((x, y, z), float)
        s.el = np.array((el[0], 0, el[1]), float); s.ed = np.array((ed[0], 0, ed[1]), float)

    def P(s, l, y, d): return s.o + s.el * l + s.ed * d + np.array((0, y, 0.0))
    def Vv(s, l, y, d): return s.el * l + s.ed * d + np.array((0, y, 0.0))

    def sub(s, ol, od, el, ed):
        o = s.P(ol, 0, od); n = Fr(o[0], o[2], (0, 0), (0, 0), s.o[1])
        n.el = s.el * el[0] + s.ed * el[1]; n.ed = s.el * ed[0] + s.ed * ed[1]
        return n


def frame_for(face, cx, cz, y=0.0):
    """face = para onde a FRENTE do móvel olha; o fundo (encosto) fica do lado oposto"""
    if face == '-x': return Fr(cx, cz, (0, 1), (1, 0), y)
    if face == '+x': return Fr(cx, cz, (0, 1), (-1, 0), y)
    if face == '-z': return Fr(cx, cz, (1, 0), (0, 1), y)
    return Fr(cx, cz, (1, 0), (0, -1), y)


BACK2FACE = {'n': '+z', 's': '-z', 'e': '-x', 'w': '+x'}


# ---------------------------------------------------------------- primitivas (peças inclinadas / redondas)
def _emit(tex, o, eu, ev, n, tsu, tsv, sub=.8):
    o = np.array(o, float); eu = np.array(eu, float); ev = np.array(ev, float); n = np.array(n, float)
    ln = np.linalg.norm(n)
    if ln < 1e-9: return
    n = n / ln
    L1 = np.linalg.norm(eu); L2 = np.linalg.norm(ev)
    if L1 < 1e-4 or L2 < 1e-4: return
    nu = max(1, int(math.ceil(L1 / sub))); nv = max(1, int(math.ceil(L2 / sub)))
    verts, idx = gen.B(tex); base = len(verts)
    for j in range(nv + 1):
        for i in range(nu + 1):
            p = o + eu * (i / nu) + ev * (j / nv)
            verts.append([p[0], p[1], p[2], n[0], n[1], n[2], (i / nu) * L1 / tsu, (j / nv) * L2 / tsv])
    flip = np.dot(np.cross(eu, ev), n) < 0
    for j in range(nv):
        for i in range(nu):
            a = base + j * (nu + 1) + i; b = a + 1; c = a + (nu + 1); d = c + 1
            if flip: idx += [a, c, b, b, c, d]
            else: idx += [a, b, c, b, d, c]


def pb(F, o, e1, e2, e3, tex, ts=.5, sub=.8):
    """paralelepípedo em coordenadas locais (l, y, d). tex: nome ou {'*': padrão, '-3': ...} (faces -1,+1,-2,+2,-3,+3 = lados de e1, e2, e3)"""
    texd = tex if isinstance(tex, dict) else {}
    dft = tex if isinstance(tex, str) else texd.get('*', 'rfascia')
    O = np.array(o, float); E = [np.array(e, float) for e in (e1, e2, e3)]
    ctr = O + (E[0] + E[1] + E[2]) / 2
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for sg in (-1, 1):
            org = O + (E[a] if sg > 0 else 0)
            n = np.cross(E[b], E[c]); fc = org + (E[b] + E[c]) / 2
            if np.dot(n, fc - ctr) < 0: n = -n
            t = texd.get(('+' if sg > 0 else '-') + str(a + 1), dft)
            _emit(t, F.P(*org), F.Vv(*E[b]), F.Vv(*E[c]), F.Vv(*n), ts, ts, sub)


def _cap(F, tex, C, p, q, r, seg, nrm):
    verts, idx = gen.B(tex); base = len(verts)
    n = F.Vv(*nrm); n = n / np.linalg.norm(n)
    c = F.P(*C); verts.append([c[0], c[1], c[2], n[0], n[1], n[2], .5, .5])
    pts = []
    for k in range(seg + 1):
        t = 2 * math.pi * k / seg; pt = F.P(*(np.array(C, float) + r * (math.cos(t) * p + math.sin(t) * q))); pts.append(pt)
        verts.append([pt[0], pt[1], pt[2], n[0], n[1], n[2], .5 + .5 * math.cos(t), .5 + .5 * math.sin(t)])
    flip = np.dot(np.cross(pts[0] - c, pts[1] - c), n) < 0
    for k in range(seg):
        if flip: idx += [base, base + 2 + k, base + 1 + k]
        else: idx += [base, base + 1 + k, base + 2 + k]


def cyl(F, a, b, r, tex, seg=8, ts=.5, sub=.8, caps=()):
    """cilindro entre dois pontos locais (a, b). caps: 'a' e/ou 'b' fecham as pontas"""
    A = np.array(a, float); Bp = np.array(b, float); w = Bp - A; w = w / np.linalg.norm(w)
    p = np.cross(w, np.array((0, 1, 0.)))
    if np.linalg.norm(p) < .1: p = np.cross(w, np.array((1, 0, 0.)))
    p = p / np.linalg.norm(p); q = np.cross(w, p)
    for k in range(seg):
        t0 = 2 * math.pi * k / seg; t1 = 2 * math.pi * (k + 1) / seg; tm = (t0 + t1) / 2
        d0 = math.cos(t0) * p + math.sin(t0) * q; d1 = math.cos(t1) * p + math.sin(t1) * q; dm = math.cos(tm) * p + math.sin(tm) * q
        _emit(tex, F.P(*(A + r * d0)), F.Vv(*(r * (d1 - d0))), F.Vv(*(Bp - A)), F.Vv(*dm), ts, ts, sub)
    if 'a' in caps: _cap(F, tex, A, p, q, r, seg, -w)
    if 'b' in caps: _cap(F, tex, Bp, p, q, r, seg, w)


# ---------------------------------------------------------------- o sofá
def seg(F, l0, l1, d0, d1, col, back='+d', arms=(True, True), bh=.90, pillows=True, solid_=True, AW=.19, BKt=.22, tilt=.11, cush=.85):
    """sofá reto no retângulo (l0..l1, d0..d1) do quadro F (a frente fica em d0). back: '+d' (encosto no fundo), '+l' ou '-l' (encosto na lateral).
    arms = (extremo de d0/l0, outro extremo). O piso é F.o[1]."""
    if back == '+d': G = F.sub(l0, d0, (1, 0), (0, 1)); A = l1 - l0; D = d1 - d0
    elif back == '+l': G = F.sub(l0, d0, (0, 1), (1, 0)); A = d1 - d0; D = l1 - l0
    else: G = F.sub(l1, d0, (0, 1), (-1, 0)); A = d1 - d0; D = l1 - l0
    if D < .85: BKt = .17; AW = .16
    pl = pln(col); tf = tuf(col); ap = pln('cyan' if col == 'mag' else 'mag'); nc = 'neon_' + ('cyan' if col == 'mag' else 'mag')
    aw0 = AW if arms[0] else 0.0; aw1 = AW if arms[1] else 0.0
    SY = .31                                                                   # topo da estrutura (onde apoiam as almofadas)
    # ---- pés de latão
    xs = [.13, A - .13] + ([A / 2] if A > 2.6 else [])
    for a_ in xs:
        for d_ in (.11, D - .11): cyl(G, (a_, 0, d_), (a_, .14, d_), .027, 'gold', 6, ts=.2)
    # ---- caixa escura, trilho de aço e friso dourado na frente
    pb(G, (.012, .12, .012), (A - .024, 0, 0), (0, .17, 0), (0, 0, D - .024), 'rfascia', ts=1.0)
    pb(G, (0, .27, 0), (A, 0, 0), (0, .04, 0), (0, 0, D), 'rmetal', ts=1.0)
    pb(G, (.02, .275, -.01), (A - .04, 0, 0), (0, .016, 0), (0, 0, .01), 'gold', ts=.3)
    pb(G, (.14, .15, -.004), (A - .28, 0, 0), (0, .022, 0), (0, 0, .004), nc, ts=1.0)       # LED fraco embaixo, na frente
    # ---- almofadas do assento
    ax0, ax1 = aw0, A - aw1; Ls = ax1 - ax0; n = max(1, int(round(Ls / cush))); w = Ls / n
    dd1 = D - BKt
    for i in range(n):
        a0 = ax0 + i * w + .01; a1 = ax0 + (i + 1) * w - .01
        pb(G, (a0, SY, .025), (a1 - a0, 0, 0), (0, .13, 0), (0, 0, dd1 - .03), pl, ts=.6)
        pb(G, (a0 + .02, SY + .13, .05), (a1 - a0 - .04, 0, 0), (0, .05, 0), (0, 0, dd1 - .09), pl, ts=.6)
        cyl(G, (a0 + .012, SY + .12, .045), (a1 - .012, SY + .12, .045), .055, pl, 8, ts=.6, caps=('a', 'b'))     # nariz arredondado
    # ---- encosto inclinado em capitonê + rolo no topo
    H = bh - SY - BKt / 2
    pb(G, (ax0, SY, dd1), (Ls, 0, 0), (0, H, tilt), (0, 0, BKt), {'*': pl, '-3': tf}, ts=.40)
    cyl(G, (ax0 + .004, SY + H, dd1 + BKt / 2 + tilt), (ax1 - .004, SY + H, dd1 + BKt / 2 + tilt), BKt / 2 + .004, pl, 8, ts=.6, caps=('a', 'b'))
    # ---- braços redondos
    for (a_, on) in ((0.0, arms[0]), (A - AW, arms[1])):
        if not on: continue
        pb(G, (a_, SY, 0), (AW, 0, 0), (0, .31, 0), (0, 0, D), pl, ts=.8)
        cyl(G, (a_ + AW / 2, SY + .31, 0.004), (a_ + AW / 2, SY + .31, D), AW / 2 + .016, pl, 8, ts=.6, caps=('a',))
        pb(G, (a_ + .025, SY + .09, -.01), (AW - .05, 0, 0), (0, .018, 0), (0, 0, .01), 'gold', ts=.3)
        pb(G, (a_ + .025, SY + .2, -.01), (AW - .05, 0, 0), (0, .018, 0), (0, 0, .01), 'gold', ts=.3)
    # ---- almofadas soltas, inclinadas no encosto
    if pillows and Ls > .85:
        rate = tilt / H
        def dback(y): return dd1 + (y - SY) * rate
        pos = [ax0 + Ls / 2 - .19] if Ls < 1.7 else [ax0 + .1, ax1 - .1 - .38]
        for k, pa in enumerate(pos):
            yb = SY + .13 + .06; do = dback(yb) - .004 - .126
            pb(G, (pa, yb + .03, do), (.38, 0, 0), (0, .35, .083), (0, -.03, .126), ap, ts=.5)
            pb(G, (pa + .01, yb + .03 + .17, do + .06), (.36, 0, 0), (0, .006, 0), (0, 0, .004), 'gold', ts=.3)
    if solid_:
        pts = [G.P(0, 0, 0), G.P(A, 0, D)]
        solid(min(p[0] for p in pts), max(p[0] for p in pts), F.o[1], F.o[1] + .5, min(p[2] for p in pts), max(p[2] for p in pts))


def usofa(F, W, df, db, col, Dback=1.0, Dwing=.95, bh=.86, pillows=True):
    """sofá em U: encosto no fundo (d = db) e dois braços longos, abertos para a frente (d = df)"""
    seg(F, -W, W, db - Dback, db, col, '+d', arms=(False, False), bh=bh, pillows=pillows)
    seg(F, W - Dwing, W, df, db - Dback, col, '+l', arms=(True, False), bh=bh, pillows=False)
    seg(F, -W, -W + Dwing, df, db - Dback, col, '-l', arms=(True, False), bh=bh, pillows=False)
    # v64: prolonga o encosto das laterais até o encosto do fundo, fechando o canto em L (sem o vão aberto)
    pl = pln(col); tf = tuf(col); SY = .31; BKt = .22; H = bh - SY - BKt / 2
    for s in (1, -1):
        l0 = (W - BKt) if s > 0 else -W
        fc = '-1' if s > 0 else '+1'
        pb(F, (l0, SY, db - Dback), (BKt, 0, 0), (0, H, 0), (0, 0, Dback), {'*': pl, fc: tf}, ts=.40)
        lc = (W - BKt / 2) if s > 0 else (-W + BKt / 2)
        cyl(F, (lc, SY + H, db - Dback), (lc, SY + H, db), BKt / 2 + .004, pl, 8, ts=.6, caps=('a', 'b'))


def sofa2(x0, x1, z0, z1, col, back='n', y=DK, solid_=True, pill=True, arms=True, leg='gold'):
    """substitui o sofá antigo em TODO o jogo: mesmo retângulo e mesmo lado do encosto, agora com o sofá novo"""
    face = BACK2FACE[back]; cx = (x0 + x1) / 2; cz = (z0 + z1) / 2
    L, D = ((x1 - x0), (z1 - z0)) if back in ('n', 's') else ((z1 - z0), (x1 - x0))
    F = frame_for(face, cx, cz, y)
    seg(F, -L / 2, L / 2, -D / 2, D / 2, col, '+d', arms=(arms, arms), pillows=pill, solid_=solid_)


# ---------------------------------------------------------------- peças que acompanham os sofás
def pouf(x, z, y, col, r=.27, h=.4):
    """pufe redondo de veludo, topo capitonê, base escura e friso dourado"""
    pl = pln(col)
    for a_ in range(3):
        t = a_ * 2.094 + .5; cylv(x + (r - .08) * math.cos(t), z + (r - .08) * math.sin(t), y, y + .07, .022, 'gold', 6, s=.3)
    cylv(x, z, y + .06, y + .12, r - .03, 'rfascia', 12, s=1); cylv(x, z, y + .12, y + h - .03, r, pl, 14, s=.6)
    cylv(x, z, y + h - .06, y + h - .035, r + .006, 'gold', 14, s=1); cylv(x, z, y + h - .035, y + h, r - .012, pl, 14, s=.6)
    v, i = gen.B(tuf(col)); b = len(v); seg_ = 14
    v.append([x, y + h, z, 0, 1, 0, .5, .5])
    for k in range(seg_ + 1):
        a_ = 2 * math.pi * k / seg_; v.append([x + (r - .012) * math.cos(a_), y + h, z + (r - .012) * math.sin(a_), 0, 1, 0, .5 + .5 * math.cos(a_), .5 + .5 * math.sin(a_)])
    for k in range(seg_): i.extend((b, b + 2 + k, b + 1 + k))
    solid(x - r, x + r, y, y + h, z - r, z + r)


def table_side(x, z, y, col):
    """mesinha redonda baixa entre dois sofás (sem plantas)"""
    nc = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    cylv(x, z, y, y + .05, .16, 'rfascia', 12, s=1); cylv(x, z, y + .05, y + .36, .04, 'rmetal', 8, s=1)
    cylv(x, z, y + .36, y + .42, .27, 'rstage', 14, s=1); cylv(x, z, y + .415, y + .43, .275, 'gold', 14, s=1); disc(x, z, y + .42, .27, 'rstage', 14)
    cylv(x, z, y + .30, y + .34, .23, nc, 14, s=1)
    DR.tumbler(x - .1, y + .425, z + .04, 'amber'); DR.martini(x + .1, y + .425, z - .05, 'pink')
    solid(x - .27, x + .27, y, y + .43, z - .27, z + .27)


def table_round(x, z, y, tr, col):
    """v64: mesa de centro redonda refeita — base pesada em dois níveis com friso dourado, coluna com colar,
    anel de LED sob o tampo, tampo de pedra grosso com aro dourado e platô central com balde de gelo e copos"""
    nc = 'neon_' + ('mag' if col == 'mag' else 'cyan')
    cylv(x, z, y, y + .05, tr * .78, 'rfascia', 18, s=1)
    cylv(x, z, y + .05, y + .075, tr * .8, 'gold', 18, s=1)
    cylv(x, z, y + .075, y + .3, tr * .3, 'rfascia', 14, s=1)
    cylv(x, z, y + .18, y + .21, tr * .36, 'gold', 14, s=1)
    cylv(x, z, y + .28, y + .315, tr * .92, nc, 18, s=1)
    cylv(x, z, y + .315, y + .40, tr, 'rstage', 18, s=1)
    cylv(x, z, y + .40, y + .425, tr + .012, 'gold', 18, s=1)
    disc(x, z, y + .425, tr, 'rstage', 18)
    cylv(x, z, y + .425, y + .46, tr * .42, 'rmetal', 14, s=1)
    cylv(x, z, y + .46, y + .475, tr * .44, 'gold', 14, s=1)
    disc(x, z, y + .475, tr * .42, 'rmetal', 14)
    DR.ice_bucket(x, y + .475, z)
    DR.tumbler(x - tr * .62, y + .425, z + tr * .3, 'amber'); DR.tumbler(x + tr * .55, y + .425, z - tr * .42, 'amber')
    DR.martini(x + tr * .3, y + .425, z + tr * .58, 'pink')
    solid(x - tr, x + tr, y, y + .48, z - tr, z + tr)


def chandelier(x, z, y, r=2.0, col='mag', y_top=None):
    """v65: SEM lustres — José mandou tirar todos (achou os modelos horríveis). Função vazia de propósito:
    o setattr no fim deste arquivo espalha este no-op para todos os módulos, então nenhuma chamada desenha nada."""
    pass


def banquette(cx, cz, y, col, L=2.5):
    """sofá de 2 lugares virado para a pista, centrado em (cx, cz)"""
    seg(frame_for('-x', cx, cz, y), -L / 2, L / 2, -.475, .475, col, '+d', arms=(True, True), bh=.84)


# ---------------------------------------------------------------- booth em U (andar de baixo e mezanino)
def booth(cx, cz, col, y0, face='-x', track=True, hw=HW, style=0, lift=0.0):
    """booth em U baixo (encosto ~0,86 m) virado para a pista. style 0: mesa redonda de pedra; 1: mesa retangular; 2: mesa redonda + 2 pufes.
    lift>0: plataforma elevada com degrau na frente"""
    B, Nn, S, mp = S14._W(face, cx, cz)
    px0, px1, pz0, pz1 = S14._fr(face, cx, cz, -1.35, 2.6, -hw, hw)
    nc = 'cyan' if col == 'mag' else 'mag'
    if lift:
        box(px0, px1, y0, y0 + lift, pz0, pz1, 'rfascia', top='rmetal', s=2)
        box(px0 - .6, px0, y0, y0 + lift, pz0, pz1, 'rfascia', top='rmetal', s=2)
        N(px0 - .62, px0 - .6, y0 + .07, y0 + .1, pz0 + .2, pz1 - .2, nc)
        y0 = y0 + lift
    box(px0, px1, y0, y0 + .22, pz0, pz1, 'rfascia', top='rmetal', s=2)
    rug(px0 + .12, px1 - .12, pz0 + .12, pz1 - .12, y0 + .22, 'carpet')
    y = y0 + .26
    W = hw - .3
    if not lift: Nn(-hw + .1, hw - .1, y0 + .05, y0 + .08, -1.38, -1.35, nc)
    F = frame_for(face, cx, cz, y)
    usofa(F, W, -1.0, 2.3, col, Dback=1.0, Dwing=.95, bh=.86)
    gap = 2 * (W - .95)
    if style == 1:                                           # mesa retangular em dois niveis (tampo de pedra, aço, LED por baixo)
        for lx in (-.62, .62):
            for dz in (.08, .66): B(lx - .035, lx + .035, y, y + .34, dz - .035, dz + .035, 'rmetal')
        B(-.55, .55, y + .06, y + .3, .12, .62, 'rfascia')
        Nn(-.5, .5, y + .27, y + .30, .1, .12, nc); Nn(-.5, .5, y + .27, y + .30, .62, .64, nc)
        B(-.7, .7, y + .34, y + .4, .02, .72, 'rstage', top='rstage'); B(-.71, .71, y + .395, y + .415, .01, .73, 'gold')
        B(-.34, .34, y + .415, y + .47, .2, .54, 'rstage', top='rstage'); B(-.35, .35, y + .465, y + .48, .19, .55, 'gold')
        S(-.7, .7, y, y + .47, .02, .72)
        p = mp(-.46, -.46, .37, .37); DR.ice_bucket(p[0], y + .415, p[2])
        for (l, d, k) in ((.5, .2, 'amber'), (.52, .5, 'amber')): p = mp(l, l, d, d); DR.tumbler(p[0], y + .425, p[2], k)
        p = mp(.0, .0, .37, .37); DR.martini(p[0], y + .48, p[2], 'pink')
    else:
        x0, x1, z0, z1 = mp(0, 0, .35, .35)
        table_round(x0, z0, y, min(.5, gap / 2 - .3), col)
        if style == 2:
            for lx in (-.62, .62): p = mp(lx, lx, -.55, -.55); pouf(p[0], p[2], y, nc)
    if track: reg('booth', px0 - (.6 if lift else 0), px1, pz0, pz1)


# ---------------------------------------------------------------- booth da entrada (v66)
def booth_entry(cx, cz, col, y0, face='-z'):
    """v66: booth da entrada SEM as laterais do U apertando a mesa — sofá comprido no fundo, duas poltronas
    viradas para a mesa redonda e respiro de verdade (mais de 0,4 m) entre assentos e mesa"""
    B, Nn, S, mp = S14._W(face, cx, cz)
    px0, px1, pz0, pz1 = S14._fr(face, cx, cz, -1.35, 2.6, -1.8, 1.8)
    nc = 'cyan' if col == 'mag' else 'mag'
    box(px0, px1, y0, y0 + .22, pz0, pz1, 'rfascia', top='rmetal', s=2)
    rug(px0 + .12, px1 - .12, pz0 + .12, pz1 - .12, y0 + .22, 'carpet')
    y = y0 + .26
    Nn(-1.7, 1.7, y0 + .05, y0 + .08, -1.38, -1.35, nc)
    F = frame_for(face, cx, cz, y)
    seg(F, -1.5, 1.5, 1.5, 2.5, col, '+d', arms=(True, True), bh=.9)          # sofá comprido no fundo
    T = F.P(0, 0, .5)
    table_round(T[0], T[2], y, .55, col)                                       # mesa redonda com folga
    for s in (-1, 1):                                                          # poltronas viradas para a mesa
        C = F.P(s * .98, 0, -.62)
        f = np.array((T[0] - C[0], T[2] - C[2])); f /= np.linalg.norm(f)
        G = Fr(C[0] + f[0] * .5, C[2] + f[1] * .5, (-f[1], f[0]), (-f[0], -f[1]), y)
        seg(G, -.58, .58, 0, 1.0, nc, '+d', arms=(True, True), bh=.86, pillows=False)
    reg('booth', px0, px1, pz0, pz1)


def entrance_facade():
    """v66: neon na fachada de vidro da entrada (parede z=42, porta x -5..5): pilares e letreiro de LED
    animado em volta da porta, para a entrada ter a cara do clube já do lado de dentro"""
    zf = 41.86
    for s in (-1, 1):
        fl(s * 5.7 - .09, s * 5.7 + .09, DK + .2, DK + 7.6, zf - .04, zf + .04, 'neon_path', s=1)
        light(s * 5.7, DK + 4.0, 41.2, CY if s < 0 else MG, .7, 8)
    fl(-6.2, 6.2, DK + 7.72, DK + 7.88, zf - .04, zf + .04, 'neon_path', s=1)
    fl(-6.2, 6.2, DK + 7.34, DK + 7.46, zf - .04, zf + .04, 'neon_mag', s=1)
    for k in range(9):
        xx = -4.0 + k * 1.0
        fl(xx - .11, xx + .11, DK + 6.9, DK + 7.12, zf - .04, zf + .04, 'neon_' + ('cyan' if k % 2 == 0 else 'mag'), s=1)


# ---------------------------------------------------------------- lounge: sofá + 2 poltronas viradas um pouco para a mesa
def lounge_pod(cx, cz, col, y, face, span=3.4, hs=1.65, lamps=False, trk=True):
    """tapete e conjunto centralizados em (cx, cz): sofá no fundo, duas poltronas viradas um pouco para a mesa redonda"""
    F = frame_for(face, cx, cz, y)
    RL = hs + 1.55; RD = 2.2                                           # meio-tapete: lateral e profundidade
    if face in ('+x', '-x'): rx, rz = RD, RL
    else: rx, rz = RL, RD
    rug(cx - rx, cx + rx, cz - rz, cz + rz, y, 'carpet')
    oc = 'cyan' if col == 'mag' else 'mag'; y = y + .04; F.o[1] = y
    sh = -1.6                                                           # o conjunto vai de d=-1,4 (mesa) a d=+1,45 (fundo do sofá): centro em 0
    seg(F, -hs, hs, 2.0 + sh, 3.05 + sh, col, '+d', arms=(True, True), bh=.90)
    T = np.array((0.0, .7 + sh))
    for s in (-1, 1):
        C = F.P(s * (hs + .5), 0, 1.3 + sh); Tw = F.P(T[0], 0, T[1]); f = np.array((Tw[0] - C[0], Tw[2] - C[2])); f /= np.linalg.norm(f)
        G = Fr(C[0] + f[0] * .5, C[2] + f[1] * .5, (-f[1], f[0]), (-f[0], -f[1]), y)
        seg(G, -.55, .55, 0, 1.0, oc, '+d', arms=(True, True), bh=.86, pillows=False)
    p = F.P(0, 0, .7 + sh); table_round(p[0], p[2], y, .52, col)
    if lamps:
        for s in (-1, 1):
            q = F.P(s * (RL - .35), 0, -(RD - .35)); F11.lamp_floor(q[0], q[2], y, col)
    if trk: reg('pod', cx - rx, cx + rx, cz - rz, cz + rz)


def pod_vip(cx, cz, col, y=DK, face='+x', span=3.4):
    """camarote: mesmo lounge, sofá comprido (4,4 m) no fundo e luminárias de chão nos cantos da frente"""
    lounge_pod(cx, cz, col, y, face, span, hs=2.2, lamps=True, trk=False)


# ---------------------------------------------------------------- remendos nos módulos do jogo
def noop(*a, **k): pass


for _m in (S14, S13, S12, S11, S11b, F11):
    for nm, fn in (('sofa2', sofa2),):
        if hasattr(_m, nm): setattr(_m, nm, fn)
    if hasattr(_m, 'pod'): _m.pod = pod_vip
for _m in (S14,):
    _m.booth = booth; _m.lounge_pod = lounge_pod; _m.banquette = banquette; _m.table_side = table_side; _m.pouf = pouf
    _m.booth_entry = booth_entry   # v66
    _m.planta = noop; _m.mini_planta = noop
for _m in (S14, S13, S12, S11, S11b, F11):
    if hasattr(_m, 'chandelier'): setattr(_m, 'chandelier', chandelier)   # v65: espalha o no-op (sem lustres)
globals().update(booth=booth, lounge_pod=lounge_pod, banquette=banquette, table_side=table_side, pouf=pouf, planta=noop, mini_planta=noop)


def _patch(fn, pairs):
    """reescreve uma função do scene14 trocando trechos do código (e confere que cada troca aconteceu)"""
    src = inspect.getsource(fn)
    for a, b in pairs:
        assert a in src, 'trecho não encontrado em %s: %s' % (fn.__name__, a[:70])
        src = src.replace(a, b)
    exec(src, S14.__dict__)


# andar de baixo (lado leste): espaçamento regular, tapetes centralizados, sem plantas
# v64: as DUAS colunas de booths usam a MESMA lista de z (fileiras alinhadas, passo regular de 5,8 m,
# com um vão maior só na travessia do caminho) e as banquetas da pista seguem o mesmo ritmo, sem a mesinha espremida
_patch(S14.ground_east, [
    ('inner = (-19.7, -13.9, -8.1, -2.3, 7.4, 13.3, 22.7, 28.6)', 'inner = (-20.2, -14.4, -8.6, 8.8, 14.6, 20.4, 26.2)'),
    ('outer = (-20.2, -14.4, -9.1, 0.15, 5.95, 11.75, 17.55, 23.35, 29.15)', 'outer = (-20.2, -14.4, -8.6, 8.8, 14.6, 20.4, 26.2)'),
    ('ST_IN = (0, 1, 2, 1, 2, 0, 1, 2)', 'ST_IN = (0, 1, 2, 0, 1, 2, 0, 1)'),
    ("k = 0; z = -21.6\n    while z + 2.5 <= 31.0:", "for k, (zc, n2) in enumerate(((-20.2, 2), (-14.4, 1), (-8.6, 2), (8.8, 2), (14.6, 1), (20.4, 2), (26.2, 1))):\n        z, z1 = zc - 2.8, zc + 2.8"),
    ('if z + 5.6 > 0.0 and z < 5.8: z = 5.8; continue', 'pass'),
    ('n2 = 2 if z + 5.6 <= 31.2 else 1', 'pass'),
    ('z1 = z + (5.6 if n2 == 2 else 2.5)', 'pass'),
    ("rug(XC - 1.2, XC + 1.2, z - .35, z1 + .35, y, 'carpet')", "rug(XC - .98, XC + .98, (z - .5) if n2 == 2 else (zc - 1.75), (z1 + .5) if n2 == 2 else (zc + 1.75), y, 'carpet')"),
    ('banquette(XC - .375, z + q * 3.1 + 1.25, y, col)', 'banquette(XC, (zc + q * 3.1 - 1.55) if n2 == 2 else zc, y, col)'),
    ('if n2 == 2: table_side(XC, z + 2.8, y, col)', 'pass'),
    ("reg('banq%d' % k, XC - 1.2, XC + 1.2, z - .35, z1 + .35)", "reg('banq%d' % k, XC - .98, XC + .98, (z - .5) if n2 == 2 else (zc - 1.75), (z1 + .5) if n2 == 2 else (zc + 1.75))"),
    ('planta(30.95, (z + z1) / 2, y, kind=(0, 2, 1)[k % 3], r=.22, h=.34, seed=k)    # vaso atrás do conjunto, centralizado', 'pass'),
    ('z += 5.6 + 1.7', 'pass'),
    # v65: sem lustres, TODOS os booths ganham o pendente simples sobre a mesa (uniforme, sem xadrez de teto)
    ('if i % 2: pendant(IX + .3', 'pendant(IX + .3'),
    ('if i % 2 == 0: pendant(OX + .3', 'pendant(OX + .3'),
    # v67/v68: os booths pequenos da entrada saem e a faixa vira a fileira de pilares de neon com esferas
    ("for i, xx in enumerate((29.0, 33.2)): booth(xx, 38.4, cc[i % 2], y, '-z', hw=1.8)", "colonnade(26.9, 35.3, 36.1, 41.5, 'cyan')"),
    ("for i, xx in enumerate((42.4, 46.4)): booth(xx, 38.4, cc[(i + 1) % 2], y, '-z', hw=1.8)", "colonnade(42.3, 47.1, 36.1, 41.5, 'mag')"),
])
# mezanino: os dois sofás junto da parede do bar viram 2 sofás por lado, com uma mesinha no meio (simétrico)
_patch(S14.mezz_props4, [
    ("    for (x0, x1) in ((-21.5, -14.5), (14.5, 21.5)): sofa2(x0, x1, 38.6, 40.8, 'cyan', 's', y)\n",
     "    for sg in (-1, 1):\n"
     "        for (a, b) in ((14.5, 17.7), (18.3, 21.5)): sofa2(sg * a if sg > 0 else -b, sg * b if sg > 0 else -a, 39.8, 40.85, 'cyan', 's', y)\n"),
])
# v66: os sofás atrás das esculturas da entrada saíram (a escultura nova ocupa a faixa toda — monument2 em scene14)

def build():
    S14.build()
    entrance_facade()   # v66: neon em volta da porta principal (fachada de vidro da entrada)

check = S14.check


# ---------------------------------------------------------------- v71: escultura-skate + painel de nevoa na parede da entrada
ESCULTURA = True
BEDS = []
_in_zone_v68 = S14._in_zone
S14._in_zone = lambda x, z: _in_zone_v68(x, z) or any(a <= x <= b and c <= z <= d for (a, b, c, d) in BEDS)   # neon da escultura fica aceso
S14.colonnade_v68 = S14.colonnade
ZP = 41.5            # frente do painel de nevoa (parede de vidro em z=42)


def vring_z(x, y, z, r, tex, n=44, th=.05):
    """anel vertical no plano y-z"""
    for i in range(n):
        a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n
        beam((x, y + r * math.sin(a0), z + r * math.cos(a0)), (x, y + r * math.sin(a1), z + r * math.cos(a1)), th, tex)


def _orb(cx, cy, cz, k, tex):
    """esfera de pixel (discos empilhados, igual as esferas dos pilares), centrada em cy"""
    prof = (.17, .31, .40, .43, .40, .31, .17); h = .14 * k; y = cy - h * len(prof) / 2
    for i, r in enumerate(prof): cylv(cx, cz, y + i * h, y + (i + 1) * h, r * k, tex, 14, s=1)


def vent_bank(sg, x0, x1):
    """painel baixo na parede com grupos de furinhos (3x3) cercados de LED; a nevoa sai deles (lote '+fumaca')"""
    xa, xb = x0 + .5, x1 - .5
    box(xa, xb, DK, DK + 1.15, ZP, 41.86, 'rfascia', top='rmetal', s=2, sol=False)
    fl(xa - .06, xb + .06, DK + 1.15, DK + 1.22, ZP - .04, 41.86, 'rmetal', 'gold', s=1)
    fl(xa, xb, DK + .02, DK + .08, ZP - .03, ZP, 'neon_path', s=1)
    fl(xa, xb, DK + 1.04, DK + 1.1, ZP - .03, ZP, 'neon_path', s=1)
    for k in range(6):
        gx = sg * (11.35 + 2.5 * k); rim = 'neon_cyan' if (k % 2 == 0) == (sg < 0) else 'neon_mag'
        for hy in (DK + .3, DK + .58, DK + .86):
            for hx in (gx - .3, gx, gx + .3):
                fl(hx - .1, hx + .1, hy - .1, hy + .1, ZP - .02, ZP, rim, s=1)                 # aro de LED
                fl(hx - .065, hx + .065, hy - .065, hy + .065, ZP - .035, ZP - .02, 'gl_black', s=1)   # furinho escuro
        light(gx, DK + .6, ZP - .8, (.55, .8, 1.0), .22, 4)
    # nevoa: 3 laminas rasteiras (saem da parede ate a escultura) + 1 cortina na parede; o desenho e o movimento ficam no shader
    for yy in (.10, .32, .58):
        gen.quad('+fumaca', (xa, DK + yy, ZP - .03), (xb - xa, 0, 0), (0, 0, -3.9), (0, 1, 0), fit=True, sub=8.0)
    gen.quad('+fumaca', (xa, DK + .15, ZP - .05), (xb - xa, 0, 0), (0, 3.4, 0), (0, 0, -1), fit=True, sub=8.0)


def escultura(x0, x1, z0, z1, col):
    """v71: deck de skate de neon EM PE (capsula de LED, grip com chevrons, trucks e rodas) sobre pedestal baixo,
    cercado por 2 aneis e uma helice de orbes; mais o painel de furinhos com nevoa na parede."""
    if x1 - x0 < 10: return                                   # so o par do foyer; as faixas da ala de baixo ficam livres
    sg = -1 if x1 <= 0 else 1
    cx = (x0 + x1) / 2; cz = 38.2
    BEDS.append((cx - 2.6, cx + 2.6, cz - 2.6, cz + 2.6)); BEDS.append((-cx - 2.6, -cx + 2.6, cz - 2.6, cz + 2.6))
    vent_bank(sg, x0, x1)
    acc = 'neon_cyan' if col == 'cyan' else 'neon_mag'; acc2 = 'neon_mag' if col == 'cyan' else 'neon_cyan'
    # pedestal em 2 degraus com LED animado
    box(cx - 1.05, cx + 1.05, DK, DK + .26, cz - 1.05, cz + 1.05, 'rfascia', top='rmetal', s=1, sol=False)
    box(cx - .72, cx + .72, DK + .26, DK + .5, cz - .72, cz + .72, 'rmetal', top='rmetal', s=1, sol=False)
    e = .06
    for (yy, h) in ((DK + .26, 1.05), (DK + .5, .72)):
        for (a, b, c, d) in ((cx - h, cx + h, cz - h, cz - h + e), (cx - h, cx + h, cz + h - e, cz + h),
                             (cx - h, cx - h + e, cz - h + e, cz + h - e), (cx + h - e, cx + h, cz - h + e, cz + h - e)):
            fl(a, b, yy, yy + .025, c, d, 'neon_path', s=1)
    ring(cx, cz, DK + .05, 1.6, acc, 52, .035); ring(cx, cz, DK + .05, 1.85, 'neon_path', 56, .03)
    # pilar de LED ate o deck + colarinho dourado
    yb = DK + 1.0; H = 3.1; W = .86; yc = yb + H / 2
    fl(cx - .1, cx + .1, DK + .5, yb, cz - .1, cz + .1, 'neon_path', s=1)
    fl(cx - .22, cx + .22, DK + 1.0 - .12, DK + 1.0, cz - .12, cz + .12, 'rmetal', 'gold', s=1)
    # deck: capsula em pixel (retangulo + degraus nas pontas), face para o jogador (-z)
    r = W / 2; yl = yb + r; yt = yb + H - r; zf = cz - .05
    fl(cx - r, cx + r, yl, yt, cz - .05, cz + .05, 'rfascia', 'rmetal', s=1)
    for sy in (-1, 1):
        y0 = yl if sy < 0 else yt
        for i in range(5):
            dy = (i + .5) * r / 5; hw = math.sqrt(max(r * r - dy * dy, 0))
            ya, yb2 = (y0 - (i + 1) * r / 5, y0 - i * r / 5) if sy < 0 else (y0 + i * r / 5, y0 + (i + 1) * r / 5)
            fl(cx - hw, cx + hw, ya, yb2, cz - .05, cz + .05, 'rfascia', 'rmetal', s=1)
    # contorno de LED (cor do lado) + contorno interno animado
    def outline(rr, tex, th, zz):
        n = 10
        for sy in (-1, 1):
            yy0 = yl if sy < 0 else yt
            for i in range(n):
                a0 = math.pi * i / n; a1 = math.pi * (i + 1) / n
                p0 = (cx + rr * math.cos(a0), yy0 + sy * rr * math.sin(a0), zz); p1 = (cx + rr * math.cos(a1), yy0 + sy * rr * math.sin(a1), zz)
                beam(p0, p1, th, tex)
        beam((cx - rr, yl, zz), (cx - rr, yt, zz), th, tex); beam((cx + rr, yl, zz), (cx + rr, yt, zz), th, tex)
    outline(r, acc, .07, zf - .02); outline(r - .12, 'neon_path', .035, zf - .03)
    # grip: chevrons alternando as cores + linha central
    for k in range(6):
        yy = yl + .1 + k * (yt - yl - .1) / 5.0; tx = acc2 if k % 2 == 0 else acc
        beam((cx - .26, yy + .16, zf - .03), (cx, yy, zf - .03), .05, tx); beam((cx + .26, yy + .16, zf - .03), (cx, yy, zf - .03), .05, tx)
    # trucks (parafusos dourados) e rodas de pixel saindo pelas laterais
    for yy in (yb + .58, yb + H - .58):
        fl(cx - .3, cx + .3, yy - .035, yy + .035, zf - .06, zf - .02, 'rmetal', 'gold', s=1)
        for sx in (-1, 1):
            xw = cx + sx * (r + .02)
            fl(min(xw, xw + sx * .16), max(xw, xw + sx * .16), yy - .17, yy + .17, cz - .13, cz + .13, 'neon_warm', s=1)
            for bz in (-1, 1): fl(cx + sx * .24 - .03, cx + sx * .24 + .03, yy - .1, yy + .1, zf - .06, zf - .02, 'gold', s=1)
    # aneis: vertical grande (plano do deck), horizontal no meio e pequeno em cima
    vring(cx, yc, cz + .02, 1.78, acc2, 60, .045)
    ring(cx, cz, yc, 1.05, acc, 44, .04)
    ring(cx, cz, yb + H + .35, .5, 'neon_path', 28, .03); _orb(cx, yb + H + .35, cz, .45, 'neon_warm')
    # helice de orbes subindo em volta do deck
    for i in range(14):
        a = i * 0.9; hh = yb - .15 + i * (H + .3) / 13.0; rr = 1.15 + .12 * math.sin(i * 1.3)
        _orb(cx + rr * math.cos(a), hh, cz + rr * math.sin(a), .2 + .03 * (i % 3), (acc, acc2, 'neon_warm')[i % 3])
    light(cx, yc, cz - 1.2, CY if col == 'cyan' else MG, .9, 9)
    light(cx, yc + .6, cz + .8, (1.0, .8, .55), .5, 8)
    solid(cx - 1.05, cx + 1.05, DK, DK + .5, cz - 1.05, cz + 1.05)


if ESCULTURA: S14.colonnade = escultura
