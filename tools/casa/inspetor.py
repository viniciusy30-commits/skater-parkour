#!/usr/bin/env python3
"""Confere o mapa da ilha: nada atravessando nada e tudo alcançável a pé (mesmas regras de IlhaFlutuante.kt).
Uso (dentro de tools/casa): python3 inspetor.py ../../app/src/main/assets/g/casa.binz /tmp/ilhaf.binz"""
import runpy, sys, os
from collections import deque
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '.')
g = runpy.run_path('ilha_flutuante.py', run_name='__main__')
EX, OBJ, RUAS, CASA_R = g['EX'], g['OBJ'], g['RUAS'], g['CASA_R']
erros = []
def cruza(a, b): return min(a[1], b[1]) - max(a[0], b[0]) > .02 and min(a[3], b[3]) - max(a[2], b[2]) > .02
for i, o in enumerate(OBJ):
    n, r = o[0], o[1:5]
    for p in OBJ[i + 1:]:
        if cruza(r, p[1:5]): erros.append(f'{n} {tuple(round(v,1) for v in r)} encosta em {p[0]} {tuple(round(v,1) for v in p[1:5])}')
    if cruza(r, CASA_R): erros.append(f'{n} entra na casa {r}')
    if not o[5] and n != 'lanterna':
        for ru in RUAS:
            if cruza(r, ru): erros.append(f'{n} {tuple(round(v,1) for v in r)} em cima do caminho {ru}'); break
    for x in (r[0], r[1]):
        for z in (r[2], r[3]):
            a, d = g['polar'](x, z)
            if d > g['rplato'](a) - .45: erros.append(f'{n} passa da balaustrada {r}')
print('objetos conferidos:', len(OBJ), '| problemas:', len(erros))
for e in sorted(set(erros)): print('  ', e)

# ---- andar pelo mapa
H, Tp, CEL, G0, NG = g['H'], g['Tp'], g['CEL'], g['G0'], g['NG']
PASSO, R = .45, .17
pisos, paredes = g['PISOS'], g['PAREDES']
BALDE = {}
for w in paredes:
    for i in range(int((w[0] - R) // 2), int((w[1] + R) // 2) + 1):
        for k in range(int((w[4] - R) // 2), int((w[5] + R) // 2) + 1): BALDE.setdefault((i, k), []).append(w)
PB = {}
for p in pisos:
    for i in range(int(p[0] // 2), int(p[1] // 2) + 1):
        for k in range(int(p[2] // 2), int(p[3] // 2) + 1): PB.setdefault((i, k), []).append(p)
def cel(x, z): return int((z - G0) // CEL), int((x - G0) // CEL)
def altura(x, z, y):
    j, i = cel(x, z); c, t = H[j, i], Tp[j, i]
    h = t if (t < 90 and t > c + .03 and y + PASSO >= t) else c
    for p in PB.get((int(x // 2), int(z // 2)), ()):
        if p[0] <= x <= p[1] and p[2] <= z <= p[3] and h < p[4] <= y + PASSO: h = p[4]
    return h
def livre(x, z, y):
    lim = y + PASSO
    for w in BALDE.get((int(x // 2), int(z // 2)), ()):
        if w[3] > lim and w[2] < y + 1.5 and w[0] - R < x < w[1] + R and w[4] - R < z < w[5] + R: return False
    return all(Tp[cel(a, b)] <= lim for a, b in ((x, z), (x - R, z), (x + R, z), (x, z - R), (x, z + R)))
import numpy as np
D = .2
def andar(x, z, y):
    vis = {(int(np.floor(x / D + .25)), int(np.floor(z / D + .25)), round(y * 2))}; fila = deque([(x, z, y)]); pts = []
    while fila:
        x, z, y = fila.popleft(); pts.append((x, z, y))
        for dx, dz in ((D, 0), (-D, 0), (0, D), (0, -D)):
            a, b = x + dx, z + dz
            if not (-75 < a < 65 and -70 < b < 68) or not livre(a, b, y): continue
            h = altura(a, b, y)
            if h > y + PASSO or h < y - 1.0: continue
            k = (int(np.floor(a / D + .25)), int(np.floor(b / D + .25)), round(h * 2))
            if k not in vis: vis.add(k); fila.append((a, b, h))
    return pts
import numpy as np
P = np.array(andar(EX, -38.4, altura(EX, -38.4, 2.0)))
alvos = {'mirante da cascata': (0, -11.6, 9), 'chegada esquerda': (-5, -12, 9), 'chegada direita': (5, -12, 9),
         'terraço alto esq': (-13, -17, 6.4), 'terraço alto dir': (13, -17, 6.4), 'ponte alta': (0, -17.8, 6.4),
         'terraço baixo esq': (-14, -23, 3.9), 'terraço baixo dir': (14, -23, 3.9), 'ponte baixa': (0, -24.8, 3.9),
         'calçadão da lagoa': (-5, -30.8, 1.4), 'píer esquerda': (-7, -57.5, .05), 'píer direita': (7, -57.5, .05), 'praça do porto': (10, -41, 1.4), 'gazebo': (-31.5, -31, 1.2), 'farol': (28, -31, 1.4),
         'passeio frente': (-12, -9, 9), 'passeio fundos': (10, 33, 9), 'fogueira': (-11.8, 4, 9),
         'pérgola': (14, 1.4, 9), 'balanço': (-16, 20.8, 9), 'piquenique': (16, 19.6, 9), 'deque piscina': (-9, 10.5, 9), 'porta da frente': (0, 14.4, 9.2),
         'sala': (-5, 18, 9.2), 'cozinha': (5.5, 20, 9.2), 'porta dos fundos': (0, 28.8, 9.2), 'pé da escada interna': (2, 18.8, 9.2),
         'quarto': (-9, 22, 12.6), 'sacada esquerda': (-11, 13.4, 12.6), 'sacada direita': (11, 13.4, 12.6), 'banheiro': (6, 20.5, 12.6), 'escritório': (5, 24.8, 12.6)}
falhas = 0
for n, (u, z, y) in alvos.items():
    ok = bool(((abs(P[:, 0] - (EX + u)) < .7) & (abs(P[:, 1] - z) < .7) & (abs(P[:, 2] - y) < .25)).any())
    falhas += not ok
    print(('OK    ' if ok else 'FALHA ') + n)
print('caminhada a partir do cais:', len(P), 'posições |', 'falhas:', falhas)
if '--mapa' in sys.argv or falhas:
    from PIL import Image
    im = np.zeros((520, 520, 3), np.uint8)
    for x, z, y in P:
        i, j = int((x - EX + 26) * 5) , int((z + 45) * 5)
        if 0 <= i < 519 and 0 <= j < 519: im[518 - j:520 - j, i:i + 2] = (90, 220, 90) if y < 10 else (90, 150, 255)
    Image.fromarray(im).save('/tmp/andar.png')
