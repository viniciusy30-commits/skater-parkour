# -*- coding: utf-8 -*-
"""Traçado do caminho da floresta: UM só, usado pelo piso (caminho.py, no casa.binz) e pela mata (magia_leste.py).

Sai do caminho leste, dá a volta por trás da biblioteca e termina no norte da mata, junto ao arco de flores.
Só depende de math."""
import math

CX, EIXO = 44.0, 17.0
JUNTA_LESTE = (40.10, 46.70)          # no eixo do caminho leste
MEIA = 1.5                            # a mesma meia largura do caminho principal
# trecho no gramado (do caminho leste até o norte)
BOSQUE = [
    (43.30, 47.06), (46.30, 47.48), (49.09, 47.96), (52.24, 48.17), (54.80, 46.67), (57.60, 46.62),
    (60.13, 45.70), (62.82, 44.90), (64.92, 43.15), (66.32, 40.66), (67.48, 38.14), (68.73, 35.87),
    (69.86, 33.58), (71.08, 31.40), (72.17, 29.15), (72.98, 26.79), (73.46, 24.35), (73.65, 21.87),
    (73.57, 19.41), (73.34, 17.00), (72.74, 14.66), (72.07, 12.39), (71.03, 9.59), (69.72, 6.61),
    (68.62, 3.54), (67.88, 1.29), (66.71, -0.74), (65.06, -2.41), (62.68, -4.49), (60.13, -6.04),
    (57.09, -7.62), (54.64, -9.34), (52.69, -10.84), (50.49, -11.89), (48.16, -12.60), (45.77, -13.36),
    (43.29, -13.56), (40.85, -13.00), (38.55, -11.94), (35.98, -10.98)]
def _curva(W, passo=.4):
    """Catmull-Rom por todos os pontos, reamostrada a cada `passo` metros"""
    W = [(2 * W[0][0] - W[1][0], 2 * W[0][1] - W[1][1])] + W + [(2 * W[-1][0] - W[-2][0], 2 * W[-1][1] - W[-2][1])]
    fino = [W[1]]
    for i in range(1, len(W) - 2):
        p0, p1, p2, p3 = W[i - 1:i + 3]
        n = int(math.dist(p1, p2) / passo) + 1
        for k in range(1, n + 1):
            t = k / n
            fino.append(tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    return fino


FIM_X = 40.0                          # onde o caminho termina, no norte
_TODA = _curva([JUNTA_LESTE] + BOSQUE)
_F = next(i for i, p in enumerate(_TODA) if p[1] < 0 and p[0] <= FIM_X)
ROTA = _TODA[:_F + 1]


# o miolo da mata, do norte para o sul (onde ficam árvores, lanternas e as peças do passeio)
_J = min(range(len(ROTA)), key=lambda i: math.dist(ROTA[i], BOSQUE[0]))
MATA = ROTA[_J:][::-1]


def na_mata(graus):
    """ponto do eixo da mata no ângulo dado (em volta do centro da biblioteca)"""
    t = math.radians(graus)
    return min(MATA, key=lambda p: abs(math.atan2(p[1] - EIXO, p[0] - CX) - t))


LAGO = na_mata(-58)                   # ponte sobre o lago: sem meio-fio (tem guarda-corpo)
CORETO = na_mata(0)                   # o coreto tem piso próprio: o caminho chega e para na borda
RAIO_LAGO, RAIO_CORETO = 3.55, 2.48
