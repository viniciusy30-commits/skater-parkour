# reduz o GLB do Tripo (445k triângulos) para ~2k triângulos: agrupa vértices por célula 3D + ilha de UV
# (posição igual nos dois lados da costura => sem rachaduras)
import numpy as np, sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
d = np.load(sys.argv[2] if len(sys.argv) > 2 else '/home/claude/ch/mesh.npz'); P, N, UV, I = d['P'], d['N'], d['UV'], d['I']
G = float(sys.argv[1]) if len(sys.argv) > 1 else .05
n0 = len(P)
g = coo_matrix((np.ones(len(I) * 2), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(n0, n0))
_, isl = connected_components(g, directed=False)
cell = np.floor(P / G).astype(np.int64)
_, cid = np.unique(cell, axis=0, return_inverse=True); cid = cid.ravel(); NC = cid.max() + 1
# posição do representante: erro quadrático por célula (compartilhado entre ilhas)
cnt = np.bincount(cid, minlength=NC).astype(float)
C = np.zeros((NC, 3)); np.add.at(C, cid, P); C /= cnt[:, None]
a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
cr = np.cross(b - a, c - a); ar = np.linalg.norm(cr, axis=1); ok = ar > 1e-12
nn = cr[ok] / ar[ok, None]; dd = -(nn * a[ok]).sum(1); w = ar[ok] / 2
pl = np.concatenate([nn, dd[:, None]], 1); Q = np.einsum('t,ti,tj->tij', w, pl, pl)
Qk = np.zeros((NC, 4, 4))
for k in range(3): np.add.at(Qk, cid[I[ok, k]], Q)
lam = w.mean() * 6e-2
X = np.linalg.solve(Qk[:, :3, :3] + lam * np.eye(3), (-Qk[:, :3, 3] + lam * C)[..., None])[..., 0]
X = np.clip(X, C - G * .8, C + G * .8)
# cluster = (célula, ilha)
_, vid = np.unique(np.stack([cid, isl], 1), axis=0, return_inverse=True); vid = vid.ravel(); K = vid.max() + 1
cell_of = np.zeros(K, int); cell_of[vid] = cid
ck = np.bincount(vid, minlength=K).astype(float)
U = np.zeros((K, 2)); np.add.at(U, vid, UV); U /= ck[:, None]
Nn = np.zeros((K, 3)); np.add.at(Nn, vid, N); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
T = vid[I]; good = (cid[I][:, 0] != cid[I][:, 1]) | (cid[I][:, 1] != cid[I][:, 2]) | (cid[I][:, 0] != cid[I][:, 2])
good &= (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T = T[good]
s = np.sort(T, 1); _, u = np.unique(s, axis=0, return_index=True); T = T[np.sort(u)]
used = np.unique(T); m = -np.ones(K, int); m[used] = np.arange(len(used))
Pk = X[cell_of][used]
Tm = m[T]; Pq = Pk
g_ = np.cross(Pq[Tm[:, 1]] - Pq[Tm[:, 0]], Pq[Tm[:, 2]] - Pq[Tm[:, 0]]); nv = Nn[used][Tm].sum(1)
bad = (g_ * nv).sum(1) < 0; Tm[bad] = Tm[bad][:, [0, 2, 1]]           # corrige triângulos virados do avesso
# remove triângulos mínimos (área ~0)
ar_ = np.linalg.norm(np.cross(Pq[Tm[:, 1]] - Pq[Tm[:, 0]], Pq[Tm[:, 2]] - Pq[Tm[:, 0]]), axis=1); Tm = Tm[ar_ > 1e-7]
print('virados corrigidos', bad.sum())
print('G', G, 'verts', len(used), 'tris', len(T))
np.savez('chair_bistro.npz', P=Pk.astype(np.float32), N=Nn[used].astype(np.float32), UV=U[used].astype(np.float32), I=Tm.astype(np.int32))
