# -*- coding: utf-8 -*-
"""Animações do personagem montado (assets/g/montaria.anm), no esqueleto do jogador.
As poses são resolvidas no espaço do unicórnio (mesma origem e direção), já em metros do jogo.
Rodar depois de conv.py:  python3 montaria.py"""
import math, os, struct
from scipy import ndimage
from scipy.interpolate import CubicSpline
import numpy as np

G_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'app', 'src', 'main', 'assets', 'g')
ESCALA = 3.0


class Bin:
    def __init__(s, nome):
        s.d = open(os.path.join(G_, nome), 'rb').read(); s.o = 4
    def i(s): v = struct.unpack_from('<i', s.d, s.o)[0]; s.o += 4; return v
    def f(s): v = struct.unpack_from('<f', s.d, s.o)[0]; s.o += 4; return v
    def s_(s): n = struct.unpack_from('<H', s.d, s.o)[0]; s.o += 2; v = s.d[s.o:s.o + n].decode(); s.o += n; return v
    def a(s, t, n): v = np.frombuffer(s.d, t, n, s.o).copy(); s.o += v.nbytes; return v


class Modelo:
    def __init__(s, nome):
        r = Bin(nome); s.N = r.i(); s.par, s.T, s.Q, s.S, s.nomes = [], [], [], [], []
        for _ in range(s.N):
            s.par.append(r.i()); s.nomes.append(r.s_()); v = r.a('<f4', 10).astype(float)
            s.T.append(v[:3]); s.Q.append(v[3:7]); s.S.append(v[7:])
        nj = r.i(); s.joints = r.a('<i4', nj); s.ibm = r.a('<f4', nj * 16).reshape(nj, 4, 4).transpose(0, 2, 1)
        r.i(); nv, ni, _ = r.i(), r.i(), r.i()
        s.pos = r.a('<f4', nv * 3).reshape(-1, 3); r.a('<f4', nv * 5); s.W = r.a('<f4', nv * 4).reshape(-1, 4)
        s.J = r.a('<i2', nv * 4).reshape(-1, 4)
        s.ix = {n: i for i, n in enumerate(s.nomes)}
        s.ordem = []
        filhos = [[] for _ in range(s.N)]
        for i, p in enumerate(s.par):
            if p >= 0: filhos[p].append(i)
        def anda(i):
            s.ordem.append(i)
            for c in filhos[i]: anda(c)
        for i, p in enumerate(s.par):
            if p < 0: anda(i)


class Anims:
    def __init__(s, nome):
        r = Bin(nome); n = r.i(); s.rn = r.a('<i4', n); s.hips = r.i(); s.clips = {}
        for _ in range(r.i()):
            nm = r.s_(); dur = r.f(); nf = r.i()
            rot = r.a('<i2', nf * n * 4).reshape(nf, n, 4) / 32767.0; hp = r.a('<f4', nf * 3).reshape(nf, 3)
            s.clips[nm] = (dur, rot, hp)


def qm(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def mq(m):
    w = math.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    x = math.sqrt(max(0, 1 + m[0, 0] - m[1, 1] - m[2, 2])) / 2
    y = math.sqrt(max(0, 1 - m[0, 0] + m[1, 1] - m[2, 2])) / 2
    z = math.sqrt(max(0, 1 - m[0, 0] - m[1, 1] + m[2, 2])) / 2
    x = math.copysign(x, m[2, 1] - m[1, 2]); y = math.copysign(y, m[0, 2] - m[2, 0]); z = math.copysign(z, m[1, 0] - m[0, 1])
    q = np.array([x, y, z, w]); return q / np.linalg.norm(q)


def rot(eixo, a):
    e = np.array(eixo, float); e /= np.linalg.norm(e); x, y, z = e
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def arco(u, v):
    u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); c = np.cross(u, v); l = np.linalg.norm(c)
    return np.eye(3) if l < 1e-9 else rot(c, math.atan2(l, u @ v))


class Pose:
    def __init__(s, M, R, hips):
        s.M, s.R, s.H = M, R.copy(), np.array(hips, float); s.calc()

    def calc(s):
        M = s.M; s.W = [None] * M.N
        for i in M.ordem:
            m = np.eye(4); m[:3, :3] = qm(s.R[i]) * M.S[i]; m[:3, 3] = s.H if i == HIPS else M.T[i]
            s.W[i] = m if M.par[i] < 0 else s.W[M.par[i]] @ m

    def p(s, n): return s.W[s.M.ix[n]][:3, 3].copy()

    def rw(s, i):
        m = s.W[i][:3, :3]; return m / np.linalg.norm(m, axis=0)

    def gira(s, nome, Rw):
        """gira a junta (e o que pende dela) por uma rotação dada no espaço do personagem"""
        i = s.M.ix[nome]; P = s.rw(s.M.par[i])
        s.R[i] = mq(P.T @ Rw @ s.rw(i)); s.calc()

    def membro(s, a, b, c, alvo, polo):
        A, B, C = s.p(a), s.p(b), s.p(c)
        l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B)
        T = np.array(alvo, float) - A; d = np.linalg.norm(T); u = T / d
        mx = (l1 + l2) * .999
        if d > mx * .95: d = mx - mx * .05 * math.exp(-(d - mx * .95) / (mx * .05))
        d = max(d, abs(l1 - l2) + .02)
        pl = np.array(polo, float); pl -= u * (pl @ u); pl /= np.linalg.norm(pl)
        cs = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
        K = A + u * cs * l1 + pl * math.sqrt(1 - cs * cs) * l1
        s.gira(a, arco(B - A, K - A))
        B, C = s.p(b), s.p(c)
        s.gira(b, arco(C - B, A + u * d - B))


M = Modelo('player_rebel.mdl')
PA = Anims('player.anm'); GA = Anims('gasp.anm')
HIPS = PA.hips
_, _r, _h = GA.clips['GS_Stand_Idle_Loop']
BASE = np.array(M.Q, float)
for k, i in enumerate(PA.rn): BASE[i] = _r[0, k]
EM_PE = Pose(M, BASE, _h[0])

# ---------------------------------------------------------------- o unicórnio parado (medidas da sela)
H = Modelo('unicornio.mdl'); HA = Anims('unicornio.anm')


def cavalo(clip='Idle', f=0):
    _, r, h = HA.clips[clip]
    R = np.array(H.Q, float)
    for k, i in enumerate(HA.rn): R[i] = r[f, k]
    W = [None] * H.N
    for i in H.ordem:
        m = np.eye(4); m[:3, :3] = qm(R[i]) * H.S[i]; m[:3, 3] = h[f] if i == HA.hips else H.T[i]
        W[i] = m if H.par[i] < 0 else W[H.par[i]] @ m
    J = np.array([W[H.joints[k]] @ H.ibm[k] for k in range(len(H.joints))])
    Sk = (J[H.J] * H.W[..., None, None]).sum(1)
    v = np.einsum('vij,vj->vi', Sk, np.c_[H.pos, np.ones(len(H.pos))])[:, :3] * ESCALA
    return {n: W[i][:3, 3] * ESCALA for n, i in H.ix.items()}, v


ossos, malha = cavalo()
SELA = ossos['spine_04']
SZ = SELA[2] + .02
faixa = malha[np.abs(malha[:, 2] - SZ) < .06]
DORSO = faixa[np.abs(faixa[:, 0]) < .08][:, 1].max()                       # altura do lombo
BARRIGA = faixa[:, 1].min()
MEIA = max(np.abs(faixa[(faixa[:, 1] > DORSO - d - .05) & (faixa[:, 1] < DORSO - d + .05)][:, 0]).max() for d in (.15, .25, .35))
pescoco = ossos['neck_01']
CRINA = faixa_c = malha[(np.abs(malha[:, 2] - (SZ + .38)) < .06)][:, 1].max()
SENTA = DORSO + .085                                                      # altura da junta do quadril sentado
L = 1.0 if ossos['frontToe.L'][0] > 0 else -1.0

# ---------------------------------------------------------------- uma pose a partir de poucos números
CAMPOS = ('hx', 'hy', 'hz', 'yaw', 'lean', 'cab', 'cabY', 'pex', 'pey', 'pez', 'pdx', 'pdy', 'pdz',
          'mex', 'mey', 'mez', 'mdx', 'mdy', 'mdz', 'abre', 'pontaE', 'pontaD', 'kpe', 'kpd')


def montar(c):
    yaw = math.radians(c['yaw']); Y = rot((0, 1, 0), yaw)
    p = Pose(M, BASE, (c['hx'], c['hy'], c['hz']))
    p.gira('Hips', rot((1, 0, 0), math.radians(c['lean'] * .35)))
    p.gira('Hips', Y)
    frente = Y @ np.array([0, 0, 1.]); lado = Y @ np.array([1., 0, 0])
    for osso, k in (('Spine', .25), ('Spine1', .22), ('Spine2', .18)):
        p.gira(osso, rot(lado, math.radians(c['lean'] * k)))
    p.gira('Neck', rot(lado, math.radians(-c['lean'] * .35 + c['cab'])))
    p.gira('Head', Y @ rot((0, 1, 0), math.radians(c['cabY'])) @ Y.T)
    for S, pre, sinal in (('Left', 'pe', 1), ('Right', 'pd', -1)):
        alvo = (c[pre + 'x'], c[pre + 'y'], c[pre + 'z'])
        k = c.get(f'k{pre}', 0.0)
        polo = frente * (1 - .7 * k) + lado * sinal * (c['abre'] + .5 * k) - np.array([0, 1.3 * k, 0])
        p.membro(S + 'UpLeg', S + 'Leg', S + 'Foot', alvo, polo)
        pe = p.p(S + 'ToeBase') - p.p(S + 'Foot')
        ponta = math.radians(c['pontaE' if sinal > 0 else 'pontaD'])
        quer = frente * math.cos(ponta) + np.array([0, -math.sin(ponta), 0]) + lado * sinal * .12
        p.gira(S + 'Foot', arco(pe, quer / np.linalg.norm(quer) * np.linalg.norm(pe)))
    for S, pre, sinal in (('Left', 'me', 1), ('Right', 'md', -1)):
        alvo = (c[pre + 'x'], c[pre + 'y'], c[pre + 'z'])
        p.membro(S + 'Arm', S + 'ForeArm', S + 'Hand', alvo, lado * sinal * 1.0 - frente * .35 - np.array([0, .6, 0]))
    return p


def sentado(lean=10, sobe=0.0, frente=0.0, maos_z=.34, maos_y=.06, cab=0.0, cabY=0.0):
    hy = SENTA + sobe; hz = SZ + frente
    d = dict(hx=0, hy=hy, hz=hz, yaw=0, lean=lean, cab=cab, cabY=cabY, abre=.75, pontaE=8, pontaD=8)
    for pre, s in (('pe', 1), ('pd', -1)):
        d[pre + 'x'] = s * (MEIA + .09); d[pre + 'y'] = SENTA - .60; d[pre + 'z'] = SZ + .10
    for pre, s in (('me', 1), ('md', -1)):
        d[pre + 'x'] = s * .09; d[pre + 'y'] = max(DORSO + maos_y, DORSO + .02); d[pre + 'z'] = SZ + maos_z
    return d


def em_pe():
    """de pé ao lado esquerdo do unicórnio, virado para ele"""
    x = MEIA + .42
    hy = EM_PE.H[1]
    d = dict(hx=x, hy=hy, hz=SZ, yaw=-90, lean=2, cab=0, cabY=0, abre=.12, pontaE=4, pontaD=4)
    for pre, S in (('pe', 'Left'), ('pd', 'Right'), ('me', 'Left'), ('md', 'Right')):
        osso = S + ('Foot' if pre[0] == 'p' else 'Hand')
        v = EM_PE.p(osso) - EM_PE.H * np.array([1, 0, 1]); v = rot((0, 1, 0), -math.pi / 2) @ v
        d[pre + 'x'], d[pre + 'y'], d[pre + 'z'] = x + v[0], v[1], SZ + v[2]
    return d


def muda(d, **k):
    d = dict(d); d.update(k); return d


def curva(chaves, t):
    """spline cúbica (velocidade e aceleração contínuas), parada só no começo e no fim"""
    ts = [c[0] for c in chaves]
    return {k: float(CubicSpline(ts, [c[1].get(k, 0.0) for c in chaves], bc_type='clamped')(min(1, max(0, t)))) for k in CAMPOS}


def subir():
    """pega a crina, agacha, salta de bruços sobre o lombo, passa a perna por cima da garupa e senta"""
    chao = em_pe(); x = chao['hx']
    pega = muda(chao, hx=x - .08, hy=chao['hy'] - .02, lean=10, cab=-4,
                mex=.10, mey=DORSO + .07, mez=SZ + .28, mdx=.16, mdy=DORSO + .02, mdz=SZ - .10)
    agacha = muda(pega, hx=x - .09, hy=chao['hy'] - .20, lean=24, cab=-10)
    salta = muda(pega, hx=MEIA + .20, hy=DORSO - .02, lean=28, yaw=-86,
                 pex=MEIA + .18, pey=DORSO - .72, pez=SZ + .09, pdx=MEIA + .24, pdy=DORSO - .70, pdz=SZ - .14,
                 pontaE=38, pontaD=38)
    apoia = muda(salta, hx=MEIA + .09, hy=DORSO + .17, lean=46, yaw=-72, abre=.3,
                 pex=MEIA + .14, pey=DORSO - .52, pez=SZ + .10, pdx=MEIA + .28, pdy=DORSO - .08, pdz=SZ - .46, kpd=.6)
    passa = muda(apoia, hx=.09, hy=SENTA + .20, lean=50, yaw=-40, abre=.55, mex=.08, mez=SZ + .33, mdx=-.10, mdz=SZ + .28,
                 pex=MEIA + .12, pey=DORSO - .50, pez=SZ + .13, pdx=-.04, pdy=DORSO + .30, pdz=SZ - .66, kpd=1.0)
    desce = muda(sentado(32, .11), yaw=-10, pdx=-MEIA - .22, pdy=DORSO - .02, pdz=SZ - .36, kpd=.5)
    assenta = sentado(18, -.012)
    return [(0, chao), (.15, pega), (.27, agacha), (.40, salta), (.52, apoia), (.66, passa), (.78, desce), (.90, assenta), (1.0, sentado(10))]


def espelha(d):
    """a mesma pose pelo lado direito"""
    o = dict(d); o['hx'] = -d['hx']; o['yaw'] = -d['yaw']; o['cabY'] = -d['cabY']
    for a, b in (('pe', 'pd'), ('me', 'md')):
        o[a + 'x'], o[b + 'x'] = -d[b + 'x'], -d[a + 'x']
        for e in 'yz': o[a + e], o[b + e] = d[b + e], d[a + e]
    o['pontaE'], o['pontaD'] = d['pontaD'], d['pontaE']
    o['kpe'], o['kpd'] = d.get('kpd', 0.0), d.get('kpe', 0.0)
    return o


def clip(dur, fn, liso=0):
    n = int(round(dur * 30)) + 1
    ps = [montar(fn(f / (n - 1))) for f in range(n)]
    R = np.array([[p.R[i] for i in PA.rn] for p in ps])
    for f in range(1, n):
        R[f][(R[f] * R[f - 1]).sum(1) < 0] *= -1
    H = np.array([p.H for p in ps])
    S = ndimage.gaussian_filter1d(R, 1.3, axis=0, mode='nearest')
    J = ndimage.gaussian_filter1d(H, 1.3, axis=0, mode='nearest')
    w = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 5.0, 0, 1)
    R = R + (S - R) * w[:, None, None]; H = H + (J - H) * w[:, None]
    R /= np.linalg.norm(R, axis=2, keepdims=True)
    return dur, R, H


def ciclo(dur, lean, sobe, frente, maos_z, amp=1.0):
    def fn(t):
        w = t * math.tau; s = math.sin(w)
        d = sentado(lean + 1.6 * amp * s, sobe + .006 * amp * math.sin(w * 2), frente, maos_z,
                    cab=1.5 * math.sin(w + .8), cabY=5 * math.sin(w) if lean < 14 else 0)
        return d
    return clip(dur, fn)


def animacoes():
    sobe = subir()
    out = {}
    out['Mont_Sentado'] = ciclo(3.2, 9, 0, 0, .34)
    out['Mont_Trote'] = ciclo(1.2, 18, .015, .02, .38, 1.6)
    out['Mont_Galope'] = ciclo(.66, 36, .085, .04, .46, 2.2)
    pulo = [(0, sentado(22, .02)), (.2, sentado(38, .03, .02, .46)), (.5, sentado(48, .17, .06, .50, cab=-8)),
            (.8, sentado(14, .08, -.03, .40)), (1.0, sentado(20, .01))]
    out['Mont_Pulo'] = clip(.8, lambda t: curva(pulo, t))
    emp = [(0, sentado(10)), (.1, sentado(24, .02, .01, .42)), (.34, sentado(34, .05, .01, .44, cab=-12)),
           (.68, sentado(32, .05, .01, .44, cab=-10)), (.9, sentado(14, 0, 0, .36)), (1.0, sentado(10))]
    out['Mont_Empinar'] = clip(2.6, lambda t: curva(emp, t))
    out['Mont_Subir'] = clip(2.1, lambda t: curva(sobe, t))
    desc = [(1 - t, p) for t, p in reversed(sobe)]
    out['Mont_Descer'] = clip(1.9, lambda t: curva(desc, t))
    dire = [(t, espelha(p)) for t, p in sobe]
    out['Mont_Subir_D'] = clip(2.1, lambda t: curva(dire, t))
    out['Mont_Descer_D'] = clip(1.9, lambda t: curva([(1 - t_, p) for t_, p in reversed(dire)], t))
    return out


def salvar(clips):
    with open(os.path.join(G_, 'montaria.anm'), 'wb') as f:
        f.write(b'NDA1'); f.write(struct.pack('<i', len(PA.rn))); f.write(np.asarray(PA.rn, '<i4').tobytes())
        f.write(struct.pack('<ii', HIPS, len(clips)))
        for nome, (dur, R, hp) in clips.items():
            b = nome.encode(); f.write(struct.pack('<H', len(b)) + b + struct.pack('<fi', dur, len(hp)))
            f.write(np.round(R * 32767).astype('<i2').tobytes()); f.write(hp.astype('<f4').tobytes())


if __name__ == '__main__':
    c = animacoes(); salvar(c)
    print('sela', np.round(SELA, 3), 'dorso %.3f meia %.3f barriga %.3f L %d' % (DORSO, MEIA, BARRIGA, L))
    print('arfagem', math.atan2(ossos['chest'][1] - ossos['hips'][1], ossos['chest'][2] - ossos['hips'][2]))
    print('lado do chao x=%.3f z=%.3f' % (em_pe()['hx'], SZ))
