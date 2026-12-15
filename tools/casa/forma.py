# -*- coding: utf-8 -*-
"""Contorno orgânico das ilhas: tabela de raios por ângulo (Catmull-Rom periódico). O Kotlin recebe a MESMA tabela (CasaDados),
então o que se vê e onde se pode andar são idênticos."""
import math
PI = math.pi; N = 72; EXP = 4.5
FORMAS = {}

def _super(I, phi, e=EXP):
    cx, cz, a, b = I
    c, s = abs(math.cos(phi)), abs(math.sin(phi))
    return 1.0 / ((c / a) ** e + (s / b) ** e) ** (1 / e)

def registrar(I, lobos, e=EXP):
    FORMAS[I] = [_super(I, i * 2 * PI / N, e) * lobos(i * 2 * PI / N) for i in range(N)]
    return FORMAS[I]

def raio(I, phi):
    T = FORMAS[I]; n = len(T)
    u = (phi % (2 * PI)) / (2 * PI) * n; i = int(u); f = u - i
    p0, p1, p2, p3 = T[(i - 1) % n], T[i % n], T[(i + 1) % n], T[(i + 2) % n]
    return .5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (-p0 + 3 * p1 - 3 * p2 + p3) * f ** 3)

def medida(I, x, z):
    """(distância / raio)^EXP: 1 na borda, igual ao medida() antigo da superelipse"""
    dx, dz = x - I[0], z - I[1]
    return (math.hypot(dx, dz) / raio(I, math.atan2(dz, dx))) ** EXP

def borda(I, t, k=1.0):
    r = raio(I, t) * k
    return (I[0] + r * math.cos(t), I[1] + r * math.sin(t))

def z_borda(I, x, sinal):
    """z da borda (lado +z se sinal>0) na vertical x"""
    lo, hi = 0.0, 60.0
    for _ in range(50):
        m = (lo + hi) / 2
        if medida(I, x, I[1] + sinal * m) < 1: lo = m
        else: hi = m
    return I[1] + sinal * lo

def kotlin(nome, I):
    T = FORMAS[I]
    s = '    /** contorno da ilha %s: raios a cada 360/%d graus (Catmull-Rom periódico) */\n    val FORMA_%s = floatArrayOf(\n' % (nome, N, nome)
    for i in range(0, N, 6): s += '        ' + ', '.join('%.3ff' % v for v in T[i:i + 6]) + ',\n'
    return s + '    )\n'

def registrar_raios(I, func):
    """contorno definido direto pelo raio em cada ângulo (ex.: o losango da ilha central)"""
    FORMAS[I] = [func(i * 2 * PI / N) for i in range(N)]
    return FORMAS[I]
