# Mapa de distância ao caminho de pedra (vista de cima): o shader usa para espalhar uma luz suave, na cor do neon, ao redor do caminho.
# Cobre x e z de -60 a 60 m (0,25 m por pixel); valor = distância em metros / 8 (0..255). Fora do alcance (>= 8 m) = 255.
# Uso: python3 pathdf.py ../../app/src/main/assets/g/t_path_df.png
import sys, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
import scene14 as S
S.build()
R = 120.0; N = 480; PX = R / N
m = np.zeros((N, N), bool)                         # linha = z, coluna = x
for (x0, x1, z0, z1) in S.NET:
    i0 = int(round((min(z0, z1) + 60) / PX)); i1 = int(round((max(z0, z1) + 60) / PX))
    j0 = int(round((min(x0, x1) + 60) / PX)); j1 = int(round((max(x0, x1) + 60) / PX))
    m[i0:i1 + 1, j0:j1 + 1] = True
d = distance_transform_edt(~m) * PX
img = (np.clip(d / 8.0, 0, 1) * 255 + .5).astype(np.uint8)
Image.fromarray(img, 'L').save(sys.argv[1], optimize=True)
print('retângulos', len(S.NET), 'pixels do caminho', int(m.sum()), 'arquivo', sys.argv[1])
