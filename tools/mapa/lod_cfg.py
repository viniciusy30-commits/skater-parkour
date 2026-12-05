# famílias de peças com níveis de detalhe (LOD): arquivos .npz (do nível 0 ao mais leve), escala usada na cena e faixa de distância (m) de cada nível.
# O lote "<família>" é o nível 0; "<família>_m" é a variante magenta; "@1", "@2"... são os níveis mais leves (criados por lod_dmsh.py).
BIG = 1e30
FAMILIES = {
    'chair_bistro': dict(files=('chair_bistro.npz', 'chair_bistro_l1.npz', 'chair_bistro_l2.npz', 'chair_bistro_l3.npz'), sc=.92,
                         ranges=((0., 8.), (8., 18.), (18., 40.), (40., BIG))),
    'stool_bar': dict(files=('stool_bar.npz', 'stool_bar_l1.npz', 'stool_bar_l2.npz'), sc=.8, ranges=((0., 8.), (8., 20.), (20., BIG))),
    'mesa_bistro': dict(files=('mesa_bistro.npz', 'mesa_bistro_l1.npz', 'mesa_bistro_l2.npz'), sc=.907, ranges=((0., 8.), (8., 20.), (20., BIG))),
}
def family(name):
    """nome do lote -> (família, nível) ou None"""
    n0 = name[1:] if name.startswith('+') else name
    base, _, lv = n0.partition('@')
    fam = base[:-2] if base.endswith('_m') else base
    return (fam, int(lv) if lv else 0) if fam in FAMILIES else None
