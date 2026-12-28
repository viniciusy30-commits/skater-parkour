# -*- coding: utf-8 -*-
"""v43: marca as ÚNICAS peças que não perdem triângulos: a casa (módulos lar*, mais a caixa da casa no otimiza_casa)
as árvores da plataforma da casa (árvore grande e pomar, marcadas no quintal.py) e a hera dos muros
(pouquíssimos triângulos, e o corte a apagaria).

A lista de posições vai para tools/casa/.preserva.npy (fora dos assets) e o otimiza_casa.py reduz todo o resto."""
import contextlib, importlib, os, types, functools
from array import array
import numpy as np

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.preserva.npy')
CASA = ('lar', 'lar_base', 'lar_interior', 'lar_mobilia', 'lar_moveis')
HERA = (('quintal', '_hera'), ('portal_magico', 'hera'))   # folhinhas soltas: o corte as apaga; são poucas
LISTA = array('f')     # x, y, z dos vértices intactos
nivel = 0              # > 0: todo vértice criado agora é intacto
ARQUIVO_HERA = os.path.join(os.path.dirname(ARQUIVO), '.hera.npy')
LISTA_HERA = array('f')  # v47: a hera tem lista própria (não perde nenhum triângulo, nem de longe)

@contextlib.contextmanager
def intacto():
    global nivel
    nivel += 1
    try: yield
    finally: nivel -= 1

def marcar(vertices):
    """para peças movidas depois de criadas (a árvore grande é ampliada no fim)"""
    for v in vertices: LISTA.extend(v[:3])

def _envolver(f):
    @functools.wraps(f)
    def g(*a, **k):
        with intacto(): return f(*a, **k)
    return g

def _envolver_hera(f):
    @functools.wraps(f)
    def g(*a, **k):
        global LISTA
        antes = LISTA; LISTA = LISTA_HERA
        try:
            with intacto(): return f(*a, **k)
        finally: LISTA = antes
    return g

def aplicar():
    for nome in CASA:
        m = importlib.import_module(nome)
        for k, f in list(vars(m).items()):
            if isinstance(f, types.FunctionType) and f.__module__ == nome: setattr(m, k, _envolver(f))

    for nome, funcao in HERA:
        m = importlib.import_module(nome)
        setattr(m, funcao, _envolver_hera(getattr(m, funcao)))

def chaves(p):
    """posição (m) -> um inteiro por vértice, com 1 cm de folga"""
    q = np.round(np.asarray(p, np.float64) * 100).astype(np.int64) + (1 << 20)
    return (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]

def salvar():
    np.save(ARQUIVO_HERA, np.unique(chaves(np.array(LISTA_HERA, np.float64).reshape(-1, 3))))
    np.save(ARQUIVO, np.unique(chaves(np.array(LISTA, np.float64).reshape(-1, 3))))
