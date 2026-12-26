# -*- coding: utf-8 -*-
"""GLB do unicórnio (Meshy, 55 ossos, 19 animações) -> formatos do jogo:
  assets/g/unicornio.mdl  (NDM1: esqueleto + malha + textura da Luna)
  assets/g/unicornio.anm  (NDA1: clipes a 30 q/s; as 19 originais + as feitas aqui)
  assets/g/unicornio_astro.jpg  (textura do segundo unicórnio, azul-noite)
Uso: python3 conv.py arquivo.glb [pasta_de_assets]
"""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(s, caminho):
        d = open(caminho, 'rb').read()
        n = struct.unpack_from('<I', d, 12)[0]
        s.J = J = json.loads(d[20:20 + n]); s.BIN = d[20 + n + 8:]
        s.nodes = J['nodes']; s.N = len(s.nodes)
        s.names = [nd.get('name', 'malha%d' % i) for i, nd in enumerate(s.nodes)]
        s.parent = [-1] * s.N
        for i, nd in enumerate(s.nodes):
            for c in nd.get('children', []): s.parent[c] = i
        s.restT = np.array([nd.get('translation', [0, 0, 0]) for nd in s.nodes], float)
        s.restR = np.array([nd.get('rotation', [0, 0, 0, 1]) for nd in s.nodes], float)
        s.order = []
        def walk(i):
            s.order.append(i)
            for c in s.nodes[i].get('children', []): walk(c)
        for i in range(s.N):
            if s.parent[i] < 0: walk(i)
        s.ix = {n: i for i, n in enumerate(s.names)}
        s.HIPS = s.ix['hips']
        s.base_y = 0.0                                   # altura do nó acima do quadril (o H dos clipes é local a ele)
        i = s.parent[s.HIPS]
        while i >= 0: s.base_y += s.restT[i][1]; i = s.parent[i]

    def acc(s, i):
        a = s.J['accessors'][i]; bv = s.J['bufferViews'][a['bufferView']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); c = NC[a['type']]; t = CT[a['componentType']]
        st, sz = bv.get('byteStride', 0), np.dtype(t).itemsize * c
        if st and st != sz: x = np.stack([np.frombuffer(s.BIN, t, c, off + k * st) for k in range(a['count'])])
        else: x = np.frombuffer(s.BIN, t, a['count'] * c, off).reshape(a['count'], c)
        if a.get('normalized'): x = x.astype(np.float32) / np.iinfo(t).max
        return x

    def imagem(s, k):
        bv = s.J['bufferViews'][s.J['images'][k]['bufferView']]
        o = bv.get('byteOffset', 0)
        return Image.open(io.BytesIO(s.BIN[o:o + bv['byteLength']])).convert('RGB')


# ------------------------------------------------------------------ quaternions (x,y,z,w)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qeixo(eixo, graus):
    a = math.radians(graus) / 2
    v = np.zeros(4); v['xyz'.index(eixo)] = math.sin(a); v[3] = math.cos(a)
    return v


def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def fk(G, R, hips):
    W = [None] * G.N
    for i in G.order:
        M = np.eye(4); M[:3, :3] = qmat(R[i]); M[:3, 3] = hips if i == G.HIPS else G.restT[i]
        W[i] = M if G.parent[i] < 0 else W[G.parent[i]] @ M
    return W


# ------------------------------------------------------------------ clipes originais
def originais(G):
    out = {}
    for an in G.J['animations']:
        dur = max(float(G.acc(s['input'])[-1, 0]) for s in an['samplers'])
        nf = int(round(dur * 30)) + 1; ts = np.arange(nf) / 30
        R = np.tile(G.restR, (nf, 1, 1)); H = np.tile(G.restT[G.HIPS], (nf, 1))
        for ch in an['channels']:
            sm = an['samplers'][ch['sampler']]; t = G.acc(sm['input'])[:, 0]; v = np.array(G.acc(sm['output']), float)
            k, p = ch['target']['node'], ch['target']['path']
            if p == 'rotation':
                for f, tt in enumerate(ts):
                    a = min(max(np.searchsorted(t, tt, 'right') - 1, 0), len(t) - 1); b = min(a + 1, len(t) - 1)
                    u = 0 if a == b else min(max((tt - t[a]) / (t[b] - t[a]), 0), 1)
                    q0, q1 = v[a], v[b]
                    if q0 @ q1 < 0: q1 = -q1
                    q = q0 * (1 - u) + q1 * u; R[f, k] = q / np.linalg.norm(q)
            elif p == 'translation' and k == G.HIPS:
                for c in range(3): H[:, c] = np.interp(ts, t, v[:, c])
        out[an['name'].replace('horse_', '')] = (R, H)
    return out


def sem_avanco(H):
    """tira o deslocamento para a frente embutido no clipe (o jogo é que move o bicho)"""
    u = np.linspace(0, 1, len(H))
    for c in (0, 2): H[:, c] -= (H[-1, c] - H[0, c]) * u


def sem_giro(G, R, H):
    """os clipes de virar giram o corpo 90 graus: tira o giro daqui e devolve a curva (0..1), aplicada pelo jogo"""
    giro = []
    for f in range(len(H)):
        W = fk(G, R[f], H[f]); d = W[G.ix['chest']][:3, 3] - W[G.HIPS][:3, 3]
        giro.append(math.degrees(math.atan2(d[0], d[2])))
    giro = np.array(giro) - giro[0]
    pivo = np.array([0.0, 0.0, 0.058])
    for f in range(len(H)):
        q = qeixo('y', -giro[f])
        R[f, G.HIPS] = qmul(q, R[f, G.HIPS])
        H[f] = pivo + qmat(q) @ (H[f] - pivo)
    return giro / giro[-1]


# ------------------------------------------------------------------ poses feitas por código
FRENTE = {l: ('frontUpr.' + l, 'frontLwr.' + l, 'frontLeg.%s_04' % l, 'frontHorselink.' + l, 'frontToe.' + l) for l in 'LR'}
TRAS = {l: ('rearUpr.' + l, 'rearLwr.' + l, 'rearHorselink.' + l, 'rearFoot.' + l, 'rearToe.' + l) for l in 'LR'}
PESCOCO = ('neck_01', 'neck1', 'neck_03', 'neck2')
CAUDA = ('tail_01', 'tail_02', 'tail_03', 'tail1', 'tail_05', 'tail_06', 'tail2', 'tail_08', 'tail3', 'tail_10', 'tail_11',
         'tail4', 'tail_13', 'tail_14')


class Pose:
    def __init__(s, G, R, H):
        s.G, s.R, s.H = G, R.copy(), H.copy()

    def gira(s, nome, eixo, graus):
        i = s.G.ix[nome]; q = qmul(qeixo(eixo, graus), s.R[i]); s.R[i] = q / np.linalg.norm(q)

    def pos(s, nome):
        return fk(s.G, s.R, s.H)[s.G.ix[nome]][:3, 3]

    def inclina(s, graus, pivo_z, pivo_y):
        """inclina o corpo inteiro em torno de um ponto do modelo (positivo = frente para baixo)"""
        p = np.array([s.H[0], pivo_y - s.G.base_y, pivo_z]); m = qmat(qeixo('x', graus))
        s.H = p + m @ (s.H - p); s.gira('hips', 'x', graus)

    def ik(s, juntas, ponta, z, y, voltas=14):
        """CCD no plano do perfil: gira só em X até a ponta chegar em (z, y)"""
        for _ in range(voltas):
            for j in reversed(juntas):
                W = fk(s.G, s.R, s.H)
                o = W[s.G.ix[j]][:3, 3]; e = W[s.G.ix[ponta]][:3, 3]
                a = math.atan2(y - o[1], z - o[2]) - math.atan2(e[1] - o[1], e[2] - o[2])
                a = math.atan2(math.sin(a), math.cos(a))
                s.gira(j, 'x', -math.degrees(a) * .85)

    def pescoco(s, total, cabeca, pesos=(.34, .28, .23, .15)):
        for n, k in zip(PESCOCO, pesos): s.gira(n, 'x', total * k)
        s.gira('head', 'x', cabeca)

    def rabo(s, t, amp, levanta=0.0):
        s.gira('tail_01', 'x', levanta)
        for k, n in enumerate(CAUDA): s.gira(n, 'z', amp * math.sin(t * math.tau - k * .34) * (.4 + k / 14))

    def orelhas(s, v):
        s.gira('ear.L_01', 'x', v); s.gira('ear.R_01', 'x', -v * .6)


def suave(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def mistura(a, b, u):
    return a + (b - a) * u


def alvos_em_pe(G, base):
    p = Pose(G, *base)
    return {l: (p.pos(FRENTE[l][2])[[2, 1]], p.pos(FRENTE[l][4])[[2, 1]]) for l in 'LR'}, \
           {l: (p.pos(TRAS[l][2])[[2, 1]], p.pos(TRAS[l][4])[[2, 1]]) for l in 'LR'}


def planta_patas(p, frente, tras, df=(0.0, 0.0), dt=(0.0, 0.0)):
    """devolve as quatro patas ao chão depois de mexer no corpo (df/dt: avanço de cada pata)"""
    for k, l in enumerate('LR'):
        u, lw, c, h, toe = FRENTE[l]; (cz, cy), (tz, ty) = frente[l]
        p.ik((u, lw), c, cz + df[k], cy); p.ik((c, h), toe, tz + df[k], ty)
        u, lw, hk, ft, toe = TRAS[l]; (hz, hy), (tz, ty) = tras[l]
        p.ik((u, lw), hk, hz + dt[k], hy); p.ik((hk, ft), toe, tz + dt[k], ty)


BAIXAR = (.65, .3, .05, 0.0)     # para chegar no chão o pescoço dobra na base


def pastar(G, base, frente, tras, beber=False):
    """cabeça no chão: no capim (alto) ou na água (mais fundo, com as mãos abertas)"""
    dur = 4.8 if beber else 4.0
    n = int(dur * 30) + 1
    P0 = Pose(G, *base)
    P0.inclina(10, -.2, .40)
    for osso in ('spine_05', 'chest'): P0.gira(osso, 'x', 11 if beber else 10)
    planta_patas(P0, frente, tras, (.11, -.05) if beber else (.10, -.05), (0, 0))
    R, H = [], []
    for f in range(n):
        t = f / (n - 1); w = t * math.tau
        p = Pose(G, P0.R, P0.H)
        if beber:
            gole = math.sin(w * 6) * 2.2
            p.pescoco(103 + gole + 1.5 * math.sin(w), -60, BAIXAR)
            p.gira('jaw', 'x', 4 + 4 * max(0, math.sin(w * 6)))
        else:
            puxa = max(0.0, math.sin(w * 3)) ** 6                      # arranca um tufo e ergue um pouco
            p.pescoco(100 - 14 * puxa + 2 * math.sin(w * 9), -60 - 6 * puxa, BAIXAR)
            p.gira('neck_01', 'y', 9 * math.sin(w)); p.gira('head', 'y', 6 * math.sin(w * 2))
            p.gira('jaw', 'x', 7 + 7 * math.sin(w * 12))
        p.rabo(t * 2, 5.5); p.orelhas(9 * max(0, math.sin(w * 2 + 1)) ** 4)
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def deitado(G, base, frente, tras, u):
    """u: 0 em pé .. 1 deitado sobre o peito, com as pernas dobradas por baixo (dobra a frente primeiro)"""
    uf, ut = suave(u / .7), suave((u - .3) / .7)
    p = Pose(G, *base)
    p.H[1] -= mistura(0, .272, suave(u))
    p.inclina(10 * math.sin(math.pi * min(1, u)), 0.0, p.H[1] + G.base_y)
    for l in 'LR':
        a, b, c, h, toe = FRENTE[l]; (cz, cy), (tz, ty) = frente[l]
        arco = math.sin(math.pi * uf) * .05
        p.ik((a, b), c, mistura(cz, .285, uf), mistura(cy, .052, uf) + arco)
        p.ik((c, h), toe, mistura(tz, .10, uf), mistura(ty, .030, uf) + arco)
        a, b, hk, ft, toe = TRAS[l]; (hz, hy), (tz, ty) = tras[l]
        p.ik((a, b), hk, mistura(hz, -.235, ut), mistura(hy, .050, ut))
        p.ik((hk, ft), toe, mistura(tz, -.06, ut), mistura(ty, .030, ut))
    p.gira('tail_01', 'x', 40 * suave(u)); p.gira('tail1', 'x', -8 * suave(u)); p.gira('tail2', 'x', 16 * suave(u)); p.gira('tail3', 'x', 22 * suave(u))
    p.gira('tail_01', 'y', 24 * suave(u)); p.gira('tail1', 'y', 30 * suave(u)); p.gira('tail3', 'y', 26 * suave(u))
    return p


def deitar(G, base, frente, tras):
    n = int(2.4 * 30) + 1
    R, H = [], []
    for f in range(n):
        u = f / (n - 1)
        p = deitado(G, base, frente, tras, u)
        p.pescoco(14 * math.sin(math.pi * u), -6 * math.sin(math.pi * u))
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def descansar(G, base, frente, tras):
    n = int(8.0 * 30) + 1
    P0 = deitado(G, base, frente, tras, 1.0)
    R, H = [], []
    for f in range(n):
        t = f / (n - 1); w = t * math.tau
        p = Pose(G, P0.R, P0.H)
        ar = math.sin(w * 3)
        p.H[1] += .004 * ar; p.gira('chest', 'x', -1.2 * ar)
        cochilo = suave((t - .55) / .12) * suave((.92 - t) / .12)     # abaixa a cabeça e cochila um pouco
        olha = math.sin(w) * (1 - cochilo)
        p.pescoco(-6 + 46 * cochilo + 1.5 * ar, 4 - 14 * cochilo)
        p.gira('neck_01', 'y', 16 * olha); p.gira('neck_03', 'y', 10 * olha); p.gira('head', 'y', 12 * olha)
        p.orelhas(10 * max(0, math.sin(w * 4)) ** 6)
        p.gira('tail_13', 'y', 12 * max(0, math.sin(w * 2)) ** 3)
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def empinar(G, base, frente, tras):
    n = int(2.6 * 30) + 1
    R, H = [], []
    for f in range(n):
        t = f / (n - 1)
        u = suave((t - .06) / .28) * suave((.94 - t) / .26)
        ag = suave(t / .1) * suave((.2 - t) / .1)                       # agacha antes de subir
        p = Pose(G, *base)
        p.H[1] -= .045 * ag
        p.inclina(-42 * u, -.2, .40)
        for k, l in enumerate('LR'):
            a, b, hk, ft, toe = TRAS[l]; (hz, hy), (tz, ty) = tras[l]
            p.ik((a, b), hk, hz + .06 * u, hy); p.ik((hk, ft), toe, tz + .06 * u, ty)
            a, b, c, h, toe = FRENTE[l]
            if u < .02:
                (cz, cy), (z2, y2) = frente[l]
                p.ik((a, b), c, cz, cy); p.ik((c, h), toe, z2, y2)
            else:
                rema = math.sin(t * 17 + k * math.pi) * u
                p.gira(a, 'x', -18 * u - 16 * rema); p.gira(b, 'x', -28 * u - 10 * rema)
                p.gira(c, 'x', 100 * u + 30 * rema); p.gira(h, 'x', 18 * u)
        p.pescoco(14 * u, 16 * u + 7 * u * math.sin(t * 22))
        p.gira('jaw', 'x', 13 * u)                                      # relincha
        p.rabo(t * 2, 7 * u, -18 * u)
        p.orelhas(-12 * u)
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def reverencia(G, base, frente, tras):
    n = int(3.4 * 30) + 1
    R, H = [], []
    for f in range(n):
        t = f / (n - 1)
        u = suave((t - .04) / .3) * suave((.96 - t) / .28)
        p = Pose(G, *base)
        p.H[1] -= .045 * u
        p.inclina(20 * u, -.2, .40)
        for k, l in enumerate('LR'):
            a, b, c, h, toe = FRENTE[l]; (cz, cy), (tz, ty) = frente[l]
            if l == 'L':                                                 # uma mão estica para a frente
                p.ik((a, b), c, cz + .15 * u, cy - .01 * u); p.ik((c, h), toe, tz + .20 * u, ty)
            else:                                                        # a outra dobra o joelho até o chão
                p.ik((a, b), c, cz - .0 * u, mistura(cy, .05, u)); p.ik((c, h), toe, mistura(tz, -.01, u), mistura(ty, .04, u))
            a, b, hk, ft, toe = TRAS[l]; (hz, hy), (tz, ty) = tras[l]
            p.ik((a, b), hk, hz, hy); p.ik((hk, ft), toe, tz, ty)
        p.pescoco(64 * u, 6 * u)
        p.rabo(t, 6 * u, -10 * u)
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def sacudir(G, base):
    """sacode a crina"""
    n = int(1.8 * 30) + 1
    R, H = [], []
    for f in range(n):
        t = f / (n - 1)
        u = math.sin(math.pi * t) ** 1.5
        p = Pose(G, *base)
        p.pescoco(-10 * u, 8 * u)
        for k, nome in enumerate(PESCOCO + ('head',)):
            p.gira(nome, 'z', 11 * u * math.sin(t * math.tau * 4 - k * .7))
            p.gira(nome, 'y', 7 * u * math.sin(t * math.tau * 4 - k * .7 + 1.2))
        p.orelhas(14 * u * math.sin(t * 40))
        p.rabo(t * 3, 8 * u, -8 * u)
        R.append(p.R); H.append(p.H)
    return np.array(R), np.array(H)


def animacoes(G):
    clips = originais(G)
    sem_avanco(clips['Sprint'][1])
    curvas = {n: sem_giro(G, *clips[n]) for n in ('Turn_Left', 'Turn_Right')}
    base = (clips['Idle'][0][0], clips['Idle'][1][0])
    frente, tras = alvos_em_pe(G, base)
    clips['Pastar'] = pastar(G, base, frente, tras)
    clips['Beber'] = pastar(G, base, frente, tras, True)
    clips['Deitar'] = deitar(G, base, frente, tras)
    clips['Descansar'] = descansar(G, base, frente, tras)
    R, H = clips['Deitar']; clips['Levantar'] = (R[::-1].copy(), H[::-1].copy())
    clips['Empinar'] = empinar(G, base, frente, tras)
    clips['Reverencia'] = reverencia(G, base, frente, tras)
    clips['Sacudir'] = sacudir(G, base)
    return clips, curvas


# ------------------------------------------------------------------ texturas
def sangrar(img):
    """espalha a cor para os vãos pretos entre as ilhas do UV (senão aparecem riscos escuros de longe)"""
    a = np.array(img)
    vazio = a.max(2) < 14
    _, (i, j) = ndimage.distance_transform_edt(vazio, return_indices=True)
    return Image.fromarray(a[i, j])


def astro(img):
    """segundo unicórnio: pelo azul-noite, crina rosa/ciano viva, chifre e cascos dourados"""
    a = np.array(img).astype(np.float32) / 255
    hsv = np.array(img.convert('HSV')).astype(np.float32) / 255
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    ouro = ((h > .05) & (h < .19) & (s > .11)).astype(np.float32)
    crina = np.clip((s - .09) / .09, 0, 1) * (1 - ouro)
    lum = a @ np.array([.3, .59, .11], np.float32)
    # pelo: degradê do índigo ao violeta claro, mantendo o desenho (luz e sombra) da textura
    t = np.clip((lum - .25) / .7, 0, 1)[..., None]
    pelo = np.array([.05, .04, .16], np.float32) * (1 - t) + np.array([.30, .27, .62], np.float32) * t
    # crina: lilás vira magenta, azul-água vira ciano
    frio = np.clip((.62 - h) / .10, 0, 1)[..., None]
    rosa = np.array([1.0, .36, .78], np.float32); ciano = np.array([.30, .95, 1.0], np.float32)
    mane = (rosa * (1 - frio) + ciano * frio) * np.clip(lum * 1.25, 0, 1)[..., None]
    out = pelo * (1 - crina[..., None]) + mane * crina[..., None]
    out = out * (1 - ouro[..., None]) + np.clip(a * np.array([1.08, 1.0, .85], np.float32), 0, 1) * ouro[..., None]
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))


def jpg(img):
    b = io.BytesIO(); img.save(b, 'JPEG', quality=90); return b.getvalue()


# ------------------------------------------------------------------ saída
def texto(s):
    b = s.encode(); return struct.pack('<H', len(b)) + b


def salvar(glb, pasta):
    G = Glb(glb)
    clips, curvas = animacoes(G)
    J = G.J
    prim = J['meshes'][0]['primitives'][0]; at = prim['attributes']
    pos = np.array(G.acc(at['POSITION']), '<f4'); nrm = np.array(G.acc(at['NORMAL']), '<f4')
    uv = np.array(G.acc(at['TEXCOORD_0']), '<f4'); w = np.array(G.acc(at['WEIGHTS_0']), '<f4')
    jn = np.array(G.acc(at['JOINTS_0']), '<i2'); idx = np.array(G.acc(prim['indices']), '<i4').ravel()
    w /= w.sum(1, keepdims=True)
    skin = J['skins'][0]; joints = skin['joints']
    ibm = np.array(G.acc(skin['inverseBindMatrices']), '<f4')                 # já vem em coluna-maior
    cor = sangrar(G.imagem(0)).resize((1024, 1024), Image.LANCZOS)

    with open(os.path.join(pasta, 'unicornio.mdl'), 'wb') as f:
        f.write(b'NDM1'); f.write(struct.pack('<i', G.N))
        for i in range(G.N):
            f.write(struct.pack('<i', G.parent[i])); f.write(texto(G.names[i]))
            f.write(struct.pack('<10f', *G.restT[i], *G.restR[i], 1, 1, 1))
        f.write(struct.pack('<i', len(joints))); f.write(np.array(joints, '<i4').tobytes()); f.write(ibm.tobytes())
        f.write(struct.pack('<i', 1)); f.write(struct.pack('<3i', len(pos), len(idx), 0))
        for a in (pos, nrm, uv, w, jn, idx): f.write(a.tobytes())
        t = jpg(cor); f.write(struct.pack('<i', 1)); f.write(texto('luna')); f.write(struct.pack('<i', len(t))); f.write(t)
    with open(os.path.join(pasta, 'unicornio_astro.jpg'), 'wb') as f: f.write(jpg(astro(cor)))

    animados = [i for i in G.order if i in joints and G.names[i] != 'root']
    with open(os.path.join(pasta, 'unicornio.anm'), 'wb') as f:
        f.write(b'NDA1'); f.write(struct.pack('<i', len(animados))); f.write(np.array(animados, '<i4').tobytes())
        f.write(struct.pack('<i', G.HIPS)); f.write(struct.pack('<i', len(clips)))
        for nome, (R, H) in clips.items():
            nf = len(H)
            f.write(texto(nome)); f.write(struct.pack('<f', (nf - 1) / 30)); f.write(struct.pack('<i', nf))
            f.write(np.clip(np.round(R[:, animados] * 32767), -32767, 32767).astype('<i2').tobytes())
            f.write(np.array(H, '<f4').tobytes())
    for n, c in curvas.items():
        print('curva de giro', n, len(c), ' '.join('%.3f' % c[int(round(i * (len(c) - 1) / 16))] for i in range(17)))
    print('clipes:', len(clips), list(clips))


if __name__ == '__main__':
    pasta = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, '..', '..', 'app', 'src', 'main', 'assets', 'g')
    salvar(sys.argv[1], pasta)
