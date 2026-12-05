# Acrescenta níveis de detalhe (LOD) às cadeiras de um disco.dmsh já gerado (com ou sem a tabela CHNK/CHN2 no fim).
# Para cada lote chair_bistro / chair_bistro_m cria chair_bistro@1..@3 (mesma cadeira, menos triângulos), na mesma posição/giro/luz de cada cadeira.
# Uso: python3 lod_dmsh.py entrada.dmsh saida.dmsh   e depois   python3 chunk_dmsh.py saida.dmsh
import struct, sys, os, numpy as np
from scipy.spatial import cKDTree
D = os.path.dirname(os.path.abspath(__file__)); SC = .92
FILES = ('chair_bistro.npz', 'chair_bistro_l1.npz', 'chair_bistro_l2.npz', 'chair_bistro_l3.npz')
def main(src, dst):
    f = open(src, 'rb').read(); assert f[:4] == b'DMSH'
    nb = struct.unpack_from('<ii', f, 4)[1]; o = 12; B = []
    for _ in range(nb):
        ln = struct.unpack_from('<H', f, o)[0]; name = f[o + 2:o + 2 + ln].decode(); o2 = o + 2 + ln
        glow, nv, ni = struct.unpack_from('<fii', f, o2); o2 += 12
        V = np.frombuffer(f, '<f4', nv * 11, o2).reshape(nv, 11).copy(); o2 += nv * 44
        I = np.frombuffer(f, '<i4', ni, o2).reshape(-1, 3).copy(); o2 += ni * 4; o = o2
        B.append([name, glow, V, I])
    L = [np.load(os.path.join(D, x)) for x in FILES]; base = L[0]; nvc = len(base['P']); Pb = base['P'] * SC
    # mapa vértice do LOD -> vértice mais próximo da cadeira cheia (para herdar a luz)
    near = [cKDTree(Pb).query(l['P'] * SC)[1] for l in L[1:]]
    new = {}
    for name, glow, V, I in B:
        if name not in ('chair_bistro', 'chair_bistro_m'): continue
        n = len(V) // nvc; assert n * nvc == len(V) and len(I) % n == 0
        # devolve os triângulos à ordem por cadeira (o chunk_dmsh pode tê-los embaralhado por região)
        I2 = I[np.argsort(I[:, 0] // nvc, kind='stable')]; assert (I2[:, 0] // nvc == np.repeat(np.arange(n), len(I) // n)).all()
        I[:] = I2
        outs = [[], [], []]; res = 0; mir = []
        for k in range(n):
            W = V[k * nvc:(k + 1) * nvc]
            # posição = (x + sx*(px*dz + pz*dx), y + py, z - px*dx + pz*dz); sx = -1 nas cadeiras espelhadas (lado oeste): resolve x, z, dx, dz por mínimos quadrados
            m = len(Pb); best = None
            for sx in (1., -1.):
                A = np.zeros((2 * m, 4)); r = np.zeros(2 * m)
                A[:m, 0] = 1; A[:m, 2] = sx * Pb[:, 2]; A[:m, 3] = sx * Pb[:, 0]; r[:m] = W[:, 0]
                A[m:, 1] = 1; A[m:, 2] = -Pb[:, 0]; A[m:, 3] = Pb[:, 2]; r[m:] = W[:, 2]
                s_, *_ = np.linalg.lstsq(A, r, rcond=None); e = np.abs(A @ s_ - r).max()
                if best is None or e < best[0]: best = (e, sx, s_)
            e, sx, (x, z, dx, dz) = best
            res = max(res, e, np.abs(W[:, 1] - W[0, 1] - (Pb[:, 1] - Pb[0, 1])).max())
            mir.append(sx < 0); y0 = W[0, 1] - Pb[0, 1]
            for li, l in enumerate(L[1:]):
                P = l['P'] * SC; N = l['N']; UV = l['UV']
                v = np.zeros((len(P), 11), '<f4')
                v[:, 0] = x + sx * (P[:, 0] * dz + P[:, 2] * dx); v[:, 1] = y0 + P[:, 1]; v[:, 2] = z - P[:, 0] * dx + P[:, 2] * dz
                v[:, 3] = sx * (N[:, 0] * dz + N[:, 2] * dx); v[:, 4] = N[:, 1]; v[:, 5] = -N[:, 0] * dx + N[:, 2] * dz
                v[:, 6:8] = UV; v[:, 8:11] = W[near[li], 8:11]
                outs[li].append(v)
        assert res < 2e-3, ('encaixe ruim', name, res)
        for li, l in enumerate(L[1:]):
            vs = outs[li]; nvl = len(l['P']); Vl = np.concatenate(vs)
            Ik = np.where(np.array(mir)[:, None, None], l['I'][None][:, :, [0, 2, 1]], l['I'][None])      # espelhada = triângulos com sentido invertido
            Il = (np.arange(n)[:, None, None] * nvl + Ik).reshape(-1, 3).astype('<i4')
            new[(name, li)] = [name + '@%d' % (li + 1), glow, Vl, Il]
        print(name, 'cadeiras', n, 'ajuste máx %.5f' % res)
    # os lotes "+": somam luz e ficam por último; os LOD entram logo depois das cadeiras cheias (antes dos "+")
    firstadd = next((i for i, b in enumerate(B) if b[0].startswith('+')), len(B))
    out_b = B[:firstadd] + [new[k] for k in sorted(new, key=lambda k: (k[1], k[0]))] + B[firstadd:]
    out = bytearray(b'DMSH' + struct.pack('<ii', 2, len(out_b)))
    for name, glow, V, I in out_b:
        nm = name.encode(); out += struct.pack('<H', len(nm)) + nm + struct.pack('<fii', glow, len(V), I.size)
        out += np.ascontiguousarray(V, '<f4').tobytes() + np.ascontiguousarray(I, '<i4').tobytes()
    open(dst, 'wb').write(out); print('lotes', len(out_b), 'bytes', len(out))
main(sys.argv[1], sys.argv[2])
