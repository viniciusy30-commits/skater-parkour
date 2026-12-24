"""Leitura/escrita do casa.binz (formato do gen_casa.py).
Camadas: int32 total; por camada: nv, n, fmt (int32 x3); fmt 1 = vértices float de 40 bytes sem índices;
senão nv*20 bytes de vértice (pos f32x3, normal i8x3, pad, cor/brilho u8x4) + n*4 bytes de índices u32.
No fim, um trailer opcional (MCH1/MCH2/MCH3) com os chunks espaciais da camada MUNDO."""
import gzip, struct, numpy as np

VDT = np.dtype([('p', '<f4', 3), ('n', 'i1', 3), ('pad', 'i1'), ('c', 'u1', 4)])
assert VDT.itemsize == 20
MUNDO = 3
# códigos de brilho (alpha) animados no vertex shader (Sala.kt): folhagem, capim, vagalumes, chamas, copa, folhas
ANIM_CODES = [(.071, .004), (.14, .004), (.91, .004), (.985, .003), (.0392, .003), (.0314, .003)]
LEAF = (.0314, .003)

class Layer:
    __slots__ = ('nv', 'n', 'fmt', 'vbo', 'ibo')

def ler(path):
    d = gzip.open(path).read()
    pos = 0
    total = struct.unpack_from('<i', d, pos)[0]; pos += 4
    layers = []
    for _ in range(total):
        L = Layer()
        L.nv, L.n, L.fmt = struct.unpack_from('<iii', d, pos); pos += 12
        if L.fmt == 1:
            L.vbo = d[pos:pos + L.nv * 40]; pos += L.nv * 40; L.ibo = b''
        else:
            L.vbo = d[pos:pos + L.nv * 20]; pos += L.nv * 20
            L.ibo = d[pos:pos + L.n * 4]; pos += L.n * 4
        layers.append(L)
    return layers, d[pos:]

def escrever(path, layers, trailer):
    parts = [struct.pack('<i', len(layers))]
    for L in layers:
        parts.append(struct.pack('<iii', L.nv, L.n, L.fmt)); parts.append(L.vbo); parts.append(L.ibo)
    parts.append(trailer)
    raw = b''.join(parts)
    with open(path, 'wb') as f:
        with gzip.GzipFile(fileobj=f, mode='wb', compresslevel=9, mtime=0) as g:
            g.write(raw)

def chunks_mch1(trailer):
    if trailer[:4] != b'MCH1': return []
    q = struct.unpack_from('<i', trailer, 4)[0]; p = 8; out = []
    for _ in range(q):
        a, b = struct.unpack_from('<ii', trailer, p); bb = struct.unpack_from('<6f', trailer, p + 8); p += 32
        out.append((a, b, bb))
    return out

def chunks_mch3(trailer):
    if trailer[:4] not in (b'MCH3', b'MCH4'): return [], 0
    q, nl = struct.unpack_from('<ii', trailer, 4); p = 12; out = []
    for _ in range(q):
        a, b = struct.unpack_from('<ii', trailer, p); bb = struct.unpack_from('<6f', trailer, p + 8); fl = struct.unpack_from('<i', trailer, p + 32)[0]; p += 36
        lods = []
        for _ in range(nl):
            lods.append(struct.unpack_from('<ii', trailer, p)); p += 8
        if trailer[:4] == b'MCH4': p += 8 * (nl + 1)   # faixas de vértices
        out.append((a, b, bb, fl, lods))
    return out, nl
