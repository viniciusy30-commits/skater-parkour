# pós-processa disco.dmsh: reordena os triângulos de cada lote em blocos espaciais (16 m) e acrescenta a tabela "CHNK"
# (início, quantidade, esfera, faixa de distância) no fim do arquivo (formato "CHN2"). O leitor antigo ignora o que sobra; o novo corta o que está fora da tela.
# Peças com níveis de detalhe (ver lod_cfg.py: cadeiras, bancos, mesas; @1.. feitos por lod_dmsh.py): cada peça é um bloco com faixa de distância (m).
# Uso: python3 lod_dmsh.py gerado.dmsh disco.dmsh && python3 chunk_dmsh.py disco.dmsh   (rode DEPOIS de gerar o arquivo; não roda duas vezes no mesmo arquivo)
import struct, sys, os, numpy as np
CELL = 16.0
from lod_cfg import FAMILIES, family, BIG
_D = os.path.dirname(os.path.abspath(__file__))
FAM_TRIS = {k: [len(np.load(os.path.join(_D, x))['I']) for x in v['files']] for k, v in FAMILIES.items()}     # triângulos de cada nível
def main(path):
    f = open(path, 'rb').read()
    assert f[:4] == b'DMSH'
    ver, nb = struct.unpack_from('<ii', f, 4); o = 12; out = bytearray(f[:12]); table = []
    for _ in range(nb):
        ln = struct.unpack_from('<H', f, o)[0]; name = f[o + 2:o + 2 + ln].decode(); o2 = o + 2 + ln
        glow, nv, ni = struct.unpack_from('<fii', f, o2); o2 += 12
        hdr_end = o2
        V = np.frombuffer(f, '<f4', nv * 11, o2).reshape(nv, 11); o2 += nv * 44
        I = np.frombuffer(f, '<i4', ni, o2).reshape(-1, 3); o2 += ni * 4
        n0 = name[1:] if name.startswith('+') else name
        anim = (name.startswith('+') and (n0.startswith('pool') or n0.startswith('beam') or n0.startswith('jato') or n0.startswith('peixe'))) or n0.startswith('mh')
        fm = family(name)
        if fm:
            T = FAM_TRIS[fm[0]][fm[1]]; dmin, dmax = FAMILIES[fm[0]]['ranges'][fm[1]]
            assert len(I) % T == 0, (name, len(I), T)
            Is = I; ch = []
            for a in range(0, len(I), T):
                Pt = V[I[a:a + T].ravel(), :3]; lo = Pt.min(0); hi = Pt.max(0); ctr = (lo + hi) / 2
                ch.append((a * 3, T * 3, float(ctr[0]), float(ctr[1]), float(ctr[2]), float(np.linalg.norm(hi - lo) / 2 + .05), dmin, dmax))
        elif anim or len(I) < 600:
            ch = [(0, len(I) * 3, 0., 0., 0., -1., 0., BIG)]; Is = I
        else:
            P = V[:, :3]; T = P[I]
            c = T.mean(1); key = np.floor(c / [CELL, 10.0, CELL]).astype(np.int64)
            kk = (key[:, 0] + 4096) * 1000003 + (key[:, 1] + 64) * 4099 + (key[:, 2] + 4096)
            order = np.argsort(kk, kind='stable'); Is = I[order]; ks = kk[order]; T = T[order]
            cuts = np.r_[0, np.nonzero(np.diff(ks))[0] + 1, len(Is)]; ch = []
            for a, b in zip(cuts[:-1], cuts[1:]):
                lo = T[a:b].reshape(-1, 3).min(0); hi = T[a:b].reshape(-1, 3).max(0); ctr = (lo + hi) / 2
                ch.append((int(a) * 3, int(b - a) * 3, float(ctr[0]), float(ctr[1]), float(ctr[2]), float(np.linalg.norm(hi - lo) / 2 + .05), 0., BIG))
        out += f[o:hdr_end] + V.tobytes() + np.ascontiguousarray(Is, '<i4').tobytes()
        table.append(ch); o = o2
    assert o == len(f), 'arquivo já tem blocos ou formato inesperado'
    out += b'CHN2' + struct.pack('<i', len(table))
    for ch in table:
        out += struct.pack('<i', len(ch))
        for (a, n, x, y, z, r, d0, d1) in ch: out += struct.pack('<ii6f', a, n, x, y, z, r, d0, d1)
    open(path, 'wb').write(out)
    print('lotes', nb, 'blocos', sum(len(c) for c in table), 'bytes', len(out))
main(sys.argv[1])
