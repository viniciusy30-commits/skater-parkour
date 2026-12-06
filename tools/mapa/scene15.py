# v75: tanque ate a curva do caminho, cerca baixa e fina, jatos de gotas animadas, agua original. v72 (sobre a v68): SEM pilares, SEM escultura e SEM nevoa — em cada faixa da entrada, um TANQUE RETANGULAR de agua (lote 'agua', shader uAnim 18)
#  ao longo da parede, com chao sobrando em volta, mureta de LED, CERCA com corrimao de neon e JATOS de agua neon (lote '+jato', uAnim 19). TANQUE = False volta aos pilares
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
        # v77: sem puffs dentro dos booths (atrapalhavam a passagem)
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
    # v77: José mandou tirar as lâmpadas de cima dos sofás — sai o pendente E a luz dele dos booths
    ('pendant(IX + .3, z, CLs, y + 3.0, cc[i % 2]); light(IX + .3, y + 2.7, z, (1.0, .8, .55), .45, 5)', 'pass'),
    ('pendant(OX + .3, z, CLs, y + 3.0, cc[(i + 1) % 2]); light(OX + .3, y + 2.7, z, (1.0, .8, .55), .45, 5)', 'pass'),
    # v67/v68: os booths pequenos da entrada saem e a faixa vira a fileira de pilares de neon com esferas
    ("for i, xx in enumerate((29.0, 33.2)): booth(xx, 38.4, cc[i % 2], y, '-z', hw=1.8)", "colonnade(26.9, 35.3, 36.1, 41.5, 'cyan')"),
    ("for i, xx in enumerate((42.4, 46.4)): booth(xx, 38.4, cc[(i + 1) % 2], y, '-z', hw=1.8)", "colonnade(42.3, 47.1, 36.1, 41.5, 'mag')"),
])
# v77: lâmpadas do bar — o "foco" era um quadrado de neon_warm vazando pra fora da luminária redonda;
# vira um disco REDONDO embutido na boca dela + luz quente mais forte e mais baixa (ilumina o balcão de verdade)
_patch(S14.pendant_down, [
    ('light(x, y + 2.8, z, (1.0, .8, .55), 1.0, 6.0)', 'light(x, y + 2.5, z, (1.0, .82, .58), 1.8, 9.0)'),
    ("fl(x - .26, x + .26, y + 3.265, y + 3.295, z - .26, z + .26, 'neon_warm', s=1)", "cylv(x, z, y + 3.22, y + 3.30, .27, 'neon_warm', 20, s=1)"),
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
    stair_wall_ext()    # v76: parede da escadaria prolongada ate a fachada sul

check = S14.check


# ---------------------------------------------------------------- v72: tanque de agua com cerca e jatos neon na entrada
TANQUE = True
BEDS = []
_in_zone_v68 = S14._in_zone
S14._in_zone = lambda x, z: _in_zone_v68(x, z) or any(a <= x <= b and c <= z <= d for (a, b, c, d) in BEDS)   # neon do tanque fica aceso
S14.colonnade_v68 = S14.colonnade
PX0, PX1, PZ0, PZ1 = 10.8, 34.9, 36.6, 40.0     # v75: tanque (|x|, z) vai ate um pouco antes da curva do caminho (que comeca em |x| = 36,4); sobra ~1,5 m de chao ate a curva
JC = (PX0 + PX1) / 2; JZ = (PZ0 + PZ1) / 2; JP = 2.4        # centro dos jatos (|x|), z, passo
WL = DK + .27                                    # nivel da agua


def tanque(x0, x1, z0, z1, col):
    """v72: tanque retangular elevado (mureta com LED), agua animada, 6 jatos neon e cerca em volta"""
    if x1 - x0 < 10: return                                   # so o par do foyer
    sg = -1 if x1 <= 0 else 1
    ax0, ax1 = (sg * PX0, sg * PX1); xa, xb = min(ax0, ax1), max(ax0, ax1)
    BEDS.append((xa - .5, xb + .5, PZ0 - .5, PZ1 + .5))
    acc = 'neon_cyan' if sg < 0 else 'neon_mag'; acc2 = 'neon_mag' if sg < 0 else 'neon_cyan'
    T = .22; Hc = .40
    # mureta (4 paredes, a agua fica dentro) + LED no topo (animado) e filete na cor do lado por dentro
    box(xa, xb, DK, DK + Hc, PZ0, PZ0 + T, 'rfascia', top='rmetal', s=1, sol=False)
    box(xa, xb, DK, DK + Hc, PZ1 - T, PZ1, 'rfascia', top='rmetal', s=1, sol=False)
    box(xa, xa + T, DK, DK + Hc, PZ0 + T, PZ1 - T, 'rfascia', top='rmetal', s=1, sol=False)
    box(xb - T, xb, DK, DK + Hc, PZ0 + T, PZ1 - T, 'rfascia', top='rmetal', s=1, sol=False)
    e = .05; y = DK + Hc
    for (a, b, c, d) in ((xa, xb, PZ0, PZ0 + e), (xa, xb, PZ1 - e, PZ1), (xa, xa + e, PZ0 + e, PZ1 - e), (xb - e, xb, PZ0 + e, PZ1 - e)):
        fl(a, b, y, y + .02, c, d, 'neon_path', s=1)
    for (a, b, c, d) in ((xa + T, xb - T, PZ0 + T, PZ0 + T + e), (xa + T, xb - T, PZ1 - T - e, PZ1 - T),
                         (xa + T, xa + T + e, PZ0 + T + e, PZ1 - T - e), (xb - T - e, xb - T, PZ0 + T + e, PZ1 - T - e)):
        fl(a, b, y, y + .02, c, d, acc, s=1)
    # filete de LED no pe da mureta
    for (a, b, c, d) in ((xa - .05, xb + .05, PZ0 - .05, PZ0), (xa - .05, xb + .05, PZ1, PZ1 + .05), (xa - .05, xa, PZ0, PZ1), (xb, xb + .05, PZ0, PZ1)):
        fl(a, b, DK + .02, DK + .08, c, d, 'neon_path', s=1)
    # agua (shader proprio; textura so serve de reserva) — um pouco abaixo da borda
    gen.quad('agua', (xa + T, WL, PZ0 + T), (xb - xa - 2 * T, 0, 0), (0, 0, PZ1 - PZ0 - 2 * T), (0, 1, 0), fit=True, sub=20.0)
    # jatos (v75): bocal metalico + gotas de verdade (cada quad e uma gota; a parabola e calculada no shader, uAnim 19)
    NJ = 10; NP = 120
    for k in range(NJ):
        jx = sg * (JC + (k - (NJ - 1) / 2) * JP)
        cylv(jx, JZ, WL, WL + .07, .16, 'rmetal', 12, s=1); cylv(jx, JZ, WL + .07, WL + .10, .10, acc if k % 2 == 0 else acc2, 12, s=1)
        rs = np.random.RandomState(1000 + k + (50 if sg > 0 else 0))
        verts, idx = gen.B('+jato')
        for q in range(NP):
            sa, sb, sc = rs.rand(), rs.rand(), rs.rand()
            if q < NP // 3: sa = (q + .5) / (NP // 3) * .999                 # o primeiro terco forma o fio central, em fases regulares
            b0 = len(verts)
            for (cu, cv) in ((0, 0), (1, 0), (0, 1), (1, 1)):
                verts.append([jx, WL + .1, JZ, sa, sb, sc, cu, cv, float(k + (NJ if sg > 0 else 0)), 0., 0.])
            idx += [b0, b0 + 1, b0 + 2, b0 + 1, b0 + 3, b0 + 2]
        light(jx, WL + 1.2, JZ, CY if (k + (sg > 0)) % 2 == 0 else MG, .45, 4.5)
    # cerca (v75): baixa e fina — postes finos a cada ~2,4 m, uma barra metalica e um fio de LED no alto
    yb = DK + Hc; yh = yb + .55
    def poste(px, pz):
        fl(px - .02, px + .02, yb, yh, pz - .02, pz + .02, 'rmetal', s=1)
        fl(px - .035, px + .035, yh, yh + .03, pz - .035, pz + .035, 'neon_warm', s=1)
    fx0, fx1, fz0, fz1 = xa + .11, xb - .11, PZ0 + .11, PZ1 - .11
    nx = int(round((fx1 - fx0) / 2.4)); nz = 1
    xs = [fx0 + i * (fx1 - fx0) / nx for i in range(nx + 1)]; zs = [fz0 + i * (fz1 - fz0) / nz for i in range(nz + 1)]
    pts = [(x, fz0) for x in xs] + [(x, fz1) for x in xs] + [(fx0, z) for z in zs[1:-1]] + [(fx1, z) for z in zs[1:-1]]
    for (px, pz) in pts: poste(px, pz)
    for (a, b) in (((fx0, fz0), (fx1, fz0)), ((fx0, fz1), (fx1, fz1)), ((fx0, fz0), (fx0, fz1)), ((fx1, fz0), (fx1, fz1))):
        beam((a[0], yb + .26, a[1]), (b[0], yb + .26, b[1]), .012, 'rmetal')
        beam((a[0], yh, a[1]), (b[0], yh, b[1]), .02, 'neon_path')
    solid(xa, xb, DK, DK + 1.2, PZ0, PZ1)                      # ninguem cai nem entra no tanque


if TANQUE: S14.colonnade = tanque


# ---------------------------------------------------------------- v77: AQUARIO gigante e detalhado no lugar do lounge ao lado do tanque
AQUARIO = True
MOVER_AQUARIO = True   # v78: tudo como esta; so o aquario do lado leste muda de lugar, pro ponto onde o Jose pos o personagem (area livre do leste, perto do corredor)
AX, AZ, AR, AH = 24.3, 27.45, 2.9, 4.6         # centro (|x|, z) = meio da area livre (x 12,2..36,4; z 23..31,9), raio interno, altura do vidro
_lounge_old = S14.lounge_pod
def _lounge_sem_aquario(cx, cz, *a, **k):
    if AQUARIO and abs(abs(cx) - 19.8) < .01 and abs(cz - 26.6) < .01: return
    return _lounge_old(cx, cz, *a, **k)
S14.lounge_pod = _lounge_sem_aquario
_foyer3_old = S14.foyer3


def _anel(cx, cz, y, r, tex, th, n=40):
    for i in range(n):
        a0 = i * 6.2832 / n; a1 = (i + 1) * 6.2832 / n
        beam((cx + math.cos(a0) * r, y, cz + math.sin(a0) * r), (cx + math.cos(a1) * r, y, cz + math.sin(a1) * r), th, tex)


def aquario(sg, cx_=None, cz_=None):
    cx = sg * AX if cx_ is None else cx_; cz = AZ if cz_ is None else cz_; c1 = 'neon_cyan' if sg < 0 else 'neon_mag'; c2 = 'neon_mag' if sg < 0 else 'neon_cyan'
    y0 = DK + .55; y1 = y0 + AH
    BEDS.append((cx - AR - 1.7, cx + AR + 1.7, cz - AR - 1.7, cz + AR + 1.7))
    # base em degraus com LED, colunas de luz no pedestal
    cylv(cx, cz, DK, DK + .03, AR + 1.3, c1, 44, s=1)
    cylv(cx, cz, DK + .03, DK + .16, AR + 1.15, 'rmetal', 44, s=1)
    cylv(cx, cz, DK + .16, DK + .21, AR + 1.0, c2, 44, s=1)
    cylv(cx, cz, DK + .21, DK + .36, AR + .85, 'rmetal', 44, s=1)
    cylv(cx, cz, DK + .36, y0 - .08, AR + .6, 'rfascia', 44, s=1)
    cylv(cx, cz, y0 - .08, y0, AR + .66, 'neon_path', 44, s=1)
    for i in range(32):
        a = i * 6.2832 / 32; rr = AR + .61
        beam((cx + math.cos(a) * rr, DK + .42, cz + math.sin(a) * rr), (cx + math.cos(a) * rr, y0 - .16, cz + math.sin(a) * rr), .028, c1 if i % 2 == 0 else c2)
    # fundo: areia, anel de LED embutido, rochas e monte central
    cylv(cx, cz, y0, y0 + .14, AR, 'rdeck', 36, s=1)
    cylv(cx, cz, y0 + .14, y0 + .155, AR - .22, c1, 36, s=1)
    cylv(cx, cz, y0 + .155, y0 + .17, AR - .36, 'rdeck', 36, s=1)
    rs = np.random.RandomState(91 + (3 if sg > 0 else 0))
    cylv(cx, cz, y0 + .17, y0 + .55, .95, 'rmetal', 14, s=1); cylv(cx, cz, y0 + .55, y0 + .95, .62, 'rmetal', 12, s=1); cylv(cx, cz, y0 + .95, y0 + 1.25, .34, 'rmetal', 10, s=1)
    for i in range(10):
        a = rs.rand() * 6.283; r = 1.2 + rs.rand() * (AR - 1.5); rr = .16 + rs.rand() * .32
        cylv(cx + math.cos(a) * r, cz + math.sin(a) * r, y0 + .17, y0 + .17 + rr * (.9 + rs.rand()), rr, 'rmetal', 8, s=1)
    cols = ('neon_cyan', 'neon_mag', 'neon_warm')
    # corais: tronco, ramos e pontas luminosas
    for k in range(9):
        a = k * 6.2832 / 9 + rs.rand() * .3; r = 1.6 + rs.rand() * (AR - 2.1); bx, bz = cx + math.cos(a) * r, cz + math.sin(a) * r
        cc_ = cols[k % 3]; h = 1.0 + rs.rand() * 1.3
        tx, tz = bx + (rs.rand() - .5) * .4, bz + (rs.rand() - .5) * .4
        beam((bx, y0 + .17, bz), (tx, y0 + .17 + h, tz), .05, cc_)
        cylv(tx, tz, y0 + .17 + h, y0 + .17 + h + .1, .07, 'neon_warm', 8, s=1)
        for j in range(3):
            f = .35 + j * .22; ox, oz = bx + (tx - bx) * f, bz + (tz - bz) * f; oy = y0 + .17 + h * f
            ang = rs.rand() * 6.283; L = .35 + rs.rand() * .4
            ex, ez, ey = ox + math.cos(ang) * L, oz + math.sin(ang) * L, oy + .3 + rs.rand() * .3
            beam((ox, oy, oz), (ex, ey, ez), .032, cc_)
            cylv(ex, ez, ey, ey + .08, .055, cols[(k + j + 1) % 3], 8, s=1)
    # algas: hastes em zigue-zague
    for k in range(18):
        a = rs.rand() * 6.283; r = .9 + rs.rand() * (AR - 1.3); px, pz = cx + math.cos(a) * r, cz + math.sin(a) * r
        py = y0 + .17; col_ = 'neon_cyan' if k % 2 == 0 else 'neon_mag'
        for j in range(4):
            nx_, nz_ = px + (rs.rand() - .5) * .22, pz + (rs.rand() - .5) * .22
            beam((px, py, pz), (nx_, py + .32, nz_), .022, col_); px, pz, py = nx_, nz_, py + .32
    # arco de neon por onde os peixes passam
    vring(cx, y0 + 1.9, cz, 1.15, c2, 32, .05); vring(cx, y0 + 1.9, cz, .95, c1, 28, .035)
    # colunas e aneis do vidro
    for i in range(8):
        a = i * 6.2832 / 8; rr = AR + .07
        beam((cx + math.cos(a) * rr, y0, cz + math.sin(a) * rr), (cx + math.cos(a) * rr, y1, cz + math.sin(a) * rr), .09, 'rmetal')
        rr2 = AR - .02
        beam((cx + math.cos(a) * rr2, y0 + .1, cz + math.sin(a) * rr2), (cx + math.cos(a) * rr2, y1 - .1, cz + math.sin(a) * rr2), .035, c1 if i % 2 == 0 else c2)
    for fy in (.33, .66): _anel(cx, cz, y0 + AH * fy, AR + .05, 'rmetal', .05); _anel(cx, cz, y0 + AH * fy, AR + .0, c1 if fy < .5 else c2, .02)
    # tampa em duas camadas com anel de LED
    cylv(cx, cz, y1, y1 + .24, AR + .4, 'rmetal', 44, s=1)
    cylv(cx, cz, y1 - .03, y1, AR + .44, c1, 44, s=1)
    cylv(cx, cz, y1 + .24, y1 + .3, AR + .12, c2, 44, s=1)
    cylv(cx, cz, y1 + .3, y1 + .62, AR - .5, 'rfascia', 36, s=1)
    cylv(cx, cz, y1 + .62, y1 + .68, AR - .7, c1, 36, s=1)
    for k in range(6):
        a = k * 1.0472; cylv(cx + math.cos(a) * (AR - .1), cz + math.sin(a) * (AR - .1), y1 + .24, y1 + .5, .1, 'rmetal', 8, s=1)
    # vidro: casca aditiva azulada (duas faces)
    N = 32
    for i in range(N):
        a0 = i * 6.2832 / N; a1 = (i + 1) * 6.2832 / N
        p0 = (cx + math.cos(a0) * AR, y0, cz + math.sin(a0) * AR); p1 = (cx + math.cos(a1) * AR, y0, cz + math.sin(a1) * AR)
        nm = (math.cos((a0 + a1) / 2), 0, math.sin((a0 + a1) / 2))
        eu = (p1[0] - p0[0], 0, p1[2] - p0[2])
        gen.quad('+vidroaq', p0, eu, (0, AH, 0), nm, fit=True, sub=8.0)
        gen.quad('+vidroaq', p0, eu, (0, AH, 0), (-nm[0], 0, -nm[2]), fit=True, sub=8.0)
    # bichos: cada quad e um peixe/agua-viva/bolha; o nado e calculado no shader (uAnim 20). K = (tipo, numero, grupo)
    verts, idx = gen.B('+peixe')
    def bicho(kind, fid, grp):
        b0 = len(verts); sa, sb, sc = rs.rand(), rs.rand(), rs.rand()
        for (cu, cv) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            verts.append([cx, y0, cz, sa, sb, sc, cu, cv, float(kind), float(fid), float(grp)])
        idx.extend([b0, b0 + 1, b0 + 2, b0 + 1, b0 + 3, b0 + 2])
    off = 0 if sg < 0 else 40
    n = 0
    for g in range(8):
        for f in range(12): bicho(0, n, g + off); n += 1       # 8 cardumes de 12 peixes neon
    for f in range(4): bicho(3, n, 20 + f + off); n += 1       # 4 peixes grandes
    for f in range(10): bicho(1, n, f + off); n += 1           # aguas-vivas
    for f in range(80): bicho(2, n, f + off); n += 1           # bolhas
    light(cx, y0 + 2.3, cz, CY if sg < 0 else MG, 1.5, 11); light(cx, y0 + .5, cz, MG if sg < 0 else CY, 1.0, 7); light(cx, y1 + .9, cz, CY if sg < 0 else MG, .6, 6)
    solid(cx - AR - .55, cx + AR + .55, DK, y1 + .7, cz - AR - .55, cz + AR + .55)


def aquario_espelhado(cx, cz):
    """v77/v78: o aquário do OESTE vira o espelho EXATO do leste — decoração E posição.
    O defeito: aquario() sorteava a decoração com semente diferente por lado (91 + 3 se sg>0),
    então os dois tinham rochas/corais diferentes; e o do oeste ficava noutra posição.
    Aqui o gêmeo é construído na posição do leste (cx, cz) com a MESMA semente e tudo
    (geometria, luzes, sólido, BEDS) é espelhado em x -> 0 para (-cx, cz). Sem troca de cores:
    espelho de verdade, igualzinho ao da direita, só invertido."""
    snap = {k: (len(v[0]), len(v[1])) for k, v in gen.BAT.items()}
    nb, nl, nd = len(gen.BLK), len(gen.LIGHTS), len(BEDS)
    aquario(1, cx, cz)
    for k in list(gen.BAT.keys()):
        verts, idx = gen.BAT[k]; v0, i0 = snap.get(k, (0, 0))
        if len(verts) <= v0: continue
        newv, newi = verts[v0:], idx[i0:]
        del verts[v0:]; del idx[i0:]
        base = len(verts)
        for p in newv:
            q = list(p); q[0] = -q[0]; q[3] = -q[3]
            verts.append(q)
        for t in range(0, len(newi), 3):
            idx += [newi[t] - v0 + base, newi[t + 2] - v0 + base, newi[t + 1] - v0 + base]
    novos = gen.BLK[nb:]; del gen.BLK[nb:]
    for b in novos:
        c = dict(b); c['x'] = -c['x']; gen.BLK.append(c)
    novas = gen.LIGHTS[nl:]; del gen.LIGHTS[nl:]
    for l in novas: gen.LIGHTS.append((-l[0], l[1], l[2], l[3], l[4], l[5]))
    beds = BEDS[nd:]; del BEDS[nd:]
    for (a, b, c, d) in beds: BEDS.append((-b, -a, c, d))


def foyer3_aq():
    _foyer3_old()
    if AQUARIO:
        if MOVER_AQUARIO: aquario_espelhado(16.5, 26.3); aquario(1, 16.5, 26.3)   # v78: oeste = espelho exato do leste, decoração E posição (-16.5, 26.3)
        else:
            for sg in (-1, 1): aquario(sg)
S14.foyer3 = foyer3_aq


# ---------------------------------------------------------------- v76: aneis do teto pulsando + bola de balada + parede da escadaria
# aneis do teto da pista (shell3 do S14): neon estatico -> neon_path (pulsa com a batida, igual ao caminho)
_patch(S14.shell3, [
    ("((0, 3, 9, 'neon_cyan'), (0, 3, 14, 'neon_mag'), (0, 3, 19, 'neon_cyan'))",
     "((0, 3, 9, 'neon_path'), (0, 3, 14, 'neon_path'), (0, 3, 19, 'neon_path'))"),
])

# bola pendurada sobre a pista: vira bola de balada — textura de espelhinhos (lote 'bola', uAnim 21 no
# DiscoMesh: gira em torno do pivo = centro da bola e faisca no fragment shader)
def _ball_disco(x, y, z, r=1.8):
    def _mk():
        nl, ns = 12, 22
        for i in range(nl):
            a0 = -math.pi / 2 + math.pi * i / nl; a1 = -math.pi / 2 + math.pi * (i + 1) / nl
            ya, yb = y + r * math.sin(a0), y + r * math.sin(a1); ra, rb = r * math.cos(a0), r * math.cos(a1)
            for j in range(ns):
                t0 = 2 * math.pi * j / ns; t1 = 2 * math.pi * (j + 1) / ns
                p00 = S10.V((x + ra * math.cos(t0), ya, z + ra * math.sin(t0))); p10 = S10.V((x + ra * math.cos(t1), ya, z + ra * math.sin(t1)))
                p01 = S10.V((x + rb * math.cos(t0), yb, z + rb * math.sin(t0)))
                cc = (p00 + p10 + p01) / 3 - S10.V((x, y, z)); nn = cc / (np.linalg.norm(cc) + 1e-9)
                S10.quad('bola', p00, p10 - p00, p01 - p00, nn, su=1, sv=1, ax=(0, 1), sub=9)
    S10.pivoted('bola', (x, y, z), _mk)
    gen.GLOW['bola'] = 1.0
    S10.tube(x, z, y + r, S10.RT, .04, 'rpipe', 6)
    S10.light(x, y - 1.5, z, (1., .95, 1.), 1.8, 22)
S10.ball = _ball_disco

# parede da escadaria: prolonga a parede lateral da escada (x = ±46,7) do fim do lance (z = 19)
# ate a fachada sul (z = 42), na altura do teto do andar de baixo (CLs), dos dois lados (simetria)
def stair_wall_ext():
    for s in (-1, 1):
        a, b = sorted((s * 46.6, s * 46.95))
        box(a, b, DK, CLs, 19.0, 42.0, 'rmetal', top='rmetal', s=2)   # v77: s=2 = mesma escala de painel da parede da escada (s=3 deixava os painéis maiores)
        solid(a, b, DK, CLs, 19.0, 42.0)


# ---------------------------------------------------------------- v77: banheiros refeitos
# Interior organizado: cabines em fileira com PORTA QUE ABRE (uAnim 23 no DiscoMesh: a porta gira no
# pivô K quando o jogador chega perto, via uEye no VS), pias com ESPELHO de verdade (uAnim 22: reflexo
# do ambiente e do neon), luz branca de verdade (painéis 'luzwc' uAnim 24 + luzes brancas) e PORTA DE
# NEON que abre na entrada dos dois banheiros (lote 'portan', mesmo uAnim 23).
# O sentido de abertura vai codificado no UV: u em [0,1] = sentido +, u em [2,3] = sentido -.

def _porta(lote, pivo, sgn, monta):
    verts, idx = gen.B(lote); v0 = len(verts)
    S10.pivoted(lote, pivo, monta)
    nv = verts[v0:]
    if not nv: return
    us = [q[6] for q in nv]; vs = [q[7] for q in nv]
    u0, u1, w0, w1 = min(us), max(us), min(vs), max(vs)
    off = 0.0 if sgn > 0 else 2.0
    for q in nv:
        q[6] = off + .03 + .94 * ((q[6] - u0) / (u1 - u0) if u1 > u0 else .5)
        q[7] = .03 + .94 * ((q[7] - w0) / (w1 - w0) if w1 > w0 else .5)


def _wc_sala(sg):
    X = lambda u: sg * (7.4 + u)          # u = distância da parede do hall (0..14,2)
    def BX(a, b, y0, y1, z0, z1, tex, **kw):
        return box(min(X(a), X(b)), max(X(a), X(b)), y0, y1, z0, z1, tex, **kw)
    acc = 'cyan' if sg > 0 else 'mag'
    S10.floor(min(X(0), X(14.2)), max(X(0), X(14.2)), -55.94, -40.4, 'tile', h=.04, s=3)
    # teto: painéis de luz branca + luz branca de verdade
    for u in (2.6, 7.1, 11.6):
        for z in (-44.5, -51.5):
            BX(u - .9, u + .9, HC - .09, HC - .02, z - .35, z + .35, 'luzwc', s=1, sol=False)
            light(X(u), HC - .55, z, (1.0, 1.0, 1.0), 1.05, 10.5)
    # cabines na parede do fundo (z -55,94..-54,04): 6 cabines de 1,38 m
    zf = -54.04
    for i in range(7):
        u = .7 + i * 1.38
        BX(u - .03, u + .03, DK, DK + 2.25, -55.94, zf, 'rfascia', s=1.5)
    BX(.67, 9.01, DK + 2.12, HC, zf - .04, zf + .02, 'tile', s=2)
    for i in range(6):
        ua, ub = .7 + i * 1.38, .7 + (i + 1) * 1.38
        cx = X((ua + ub) / 2)
        BX(ua + .22, ub - .22, DK + .52, DK + .98, -55.92, -55.66, 'rmetal', s=1, sol=False)   # caixa de descarga
        cylv(cx, -55.42, DK + .02, DK + .38, .20, 'tile', 14, s=1)                            # bacia
        cylv(cx, -55.42, DK + .38, DK + .44, .25, 'rfascia', 14, s=1)                         # assento
        BX(ua + .06, ua + .3, DK + .95, DK + 1.2, -55.5, -55.44, 'rmetal', s=1, sol=False)     # porta-papel
        solid(min(X(ua + .1), X(ub - .1)), max(X(ua + .1), X(ub - .1)), DK, DK + .5, -55.94, -55.2)
        hx = X(ua + .03)
        def _mk(hx=hx, sg=sg):
            a, b = sorted((hx, hx + sg * 1.26))
            box(a, b, DK + .12, DK + 2.1, zf - .025, zf + .025, 'porta', s=1, sol=False)
        _porta('porta', (hx, DK, zf), sg, _mk)                                                # abre pra dentro da cabine
    # pias na parede da frente (z=-40,4): bancada, cubas, torneiras e espelhos
    BX(1.0, 9.5, DK, DK + .82, -40.98, -40.4, 'rfascia', s=2)
    BX(.9, 9.6, DK + .82, DK + .94, -41.04, -40.34, 'rfascia', top='rstage', s=2)
    for i in range(5):
        u = 1.85 + i * 1.7; cx = X(u)
        cylv(cx, -40.69, DK + .90, DK + .97, .21, 'tile', 14, s=1)
        tube(cx, -40.44, DK + .94, DK + 1.22, .022, 'gold', 6)
        BX(u - .54, u + .54, DK + 1.44, DK + 2.84, -40.41, -40.355, 'gold', s=1, sol=False)    # moldura
        BX(u - .48, u + .48, DK + 1.5, DK + 2.78, -40.40, -40.325, 'espelho', s=1, sol=False)  # espelho
        BX(u - .45, u + .45, DK + 2.92, DK + 3.0, -40.44, -40.33, 'luzwc', s=1, sol=False)     # luz branca sobre o espelho
    # parede externa: mictórios (masculino) / penteadeira com espelhos (feminino)
    if sg > 0:
        for i in range(4):
            z = -53.4 + i * 1.55
            box(21.14, 21.58, DK + .48, DK + 1.28, z - .27, z + .27, 'tile', s=1, sol=False)
            box(21.22, 21.56, DK + .58, DK + 1.1, z - .18, z + .18, 'rpipe', s=1, sol=False)
            cylv(21.36, z, DK + 1.28, DK + 1.42, .05, 'rmetal', 8, s=1)
            if i < 3: box(20.98, 21.58, DK + .35, DK + 1.7, z + .755, z + .795, 'rfascia', s=1)
        solid(21.05, 21.62, DK, DK + 1.35, -54.0, -48.2)
        box(21.5, 21.6, DK + 1.9, DK + 1.98, -54.2, -48.0, 'luzwc', s=1, sol=False)
    else:
        box(-21.58, -20.92, DK, DK + .82, -47.6, -44.2, 'rfascia', s=2)
        box(-21.64, -20.86, DK + .82, DK + .92, -47.7, -44.1, 'rfascia', top='rstage', s=2)
        for z in (-46.9, -45.9, -44.9):
            box(-21.60, -21.545, DK + 1.35, DK + 2.6, z - .46, z + .46, 'gold', s=1, sol=False)
            box(-21.545, -21.47, DK + 1.4, DK + 2.55, z - .42, z + .42, 'espelho', s=1, sol=False)
            box(-21.62, -21.5, DK + 2.68, DK + 2.76, z - .4, z + .4, 'luzwc', s=1, sol=False)
            cylv(-20.55, z, DK, DK + .5, .26, 'velvet', 12, s=1); cylv(-20.55, z, DK, DK + .08, .05, 'gold', 6, s=1)
        solid(-21.62, -20.9, DK, DK + .92, -47.7, -44.1)
    BX(10.6, 13.4, DK + .05, DK + .5, -42.6, -42.0, 'velvet', s=1)                            # banco
    # porta de entrada: moldura e placa (lado do hall)
    a, b = sorted((sg * 6.9, sg * 7.0))
    for zz in (-47.7, -44.3): N(a, b, DK, DK + 3.22, zz - .05, zz + .05, acc)
    N(a, b, DK + 3.14, DK + 3.22, -47.7, -44.3, acc)
    pic('sign_wm' if sg > 0 else 'sign_wf', sg * 6.9, DK + 4.3, -46.0, 2.6, 1.3, '-x' if sg > 0 else '+x', th=.1)
    light(sg * 6.0, DK + 3.4, -46.0, CY if sg > 0 else MG, 1.1, 9)
    # porta de NEON que abre (dois painéis, dobradiças nas bordas do vão, abrem pra dentro da sala)
    xw = sg * 7.0
    def _mkA(xw=xw):
        box(min(xw - .035, xw + .035), max(xw - .035, xw + .035), DK + .03, DK + 3.05, -47.58, -46.02, 'portan', s=1, sol=False)
    _porta('portan', (xw, DK, -47.58), sg, _mkA)
    def _mkB(xw=xw):
        box(min(xw - .035, xw + .035), max(xw - .035, xw + .035), DK + .03, DK + 3.05, -45.98, -44.42, 'portan', s=1, sol=False)
    _porta('portan', (xw, DK, -44.42), -sg, _mkB)


def wc_novo():
    _wc_sala(1); _wc_sala(-1)
    gen.GLOW['portan'] = 1.0; gen.GLOW['luzwc'] = 1.0   # depois de criar os lotes (criar o lote zera o GLOW dele)


_patch(S14.build, [
    ('wc_shell3(); mirror_copy(wc_room_e); wc_male_extra(); wc_female_extra(); wc_hall()', 'wc_shell3(); wc_hall(); wc_novo()'),
])
S14.wc_novo = wc_novo
