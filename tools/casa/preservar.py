# -*- coding: utf-8 -*-
"""v42: marca o que NÃO pode perder triângulos (casa, árvores, flores e plantas; o telescópio tem arquivo próprio).

O gen_casa envolve as funções que fazem essas peças; cada vértice criado dentro delas é anotado. No fim a lista de
posições vai para tools/casa/.preserva.npy (fora dos assets) e o otimiza_casa.py só reduz o que não está nela."""
import importlib, os, re, types, functools
import numpy as np

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.preserva.npy')
INTEIROS = ('pomar', 'jardim', 'jardins', 'lar', 'lar_base', 'lar_interior', 'lar_mobilia', 'lar_moveis')
PARTES = ('quintal', 'caminho', 'ilha_nova', 'ilha_rio', 'ilha_unica', 'biblioteca', 'praca', 'balanco', 'deck',
          'santuario', 'reino', 'piquenique', 'cachoeira', 'trilha_ilha', 'rota_mata', 'lazer', 'magia_leste',
          'paredao', 'muralha', 'cidade', 'jardins_volta', 'lago', 'detalhes', 'fachada_biblioteca')
PLANTA = re.compile(r'folha|flor|arbusto|capim|hera|trepadeira|arvore|canteiro|moita|tufo|alga|talo|vinha|planta|'
                    r'copa|petala|musgo|vaso|cerejeira|galho|cogumelo', re.I)

nivel = 0

def _envolver(f):
    @functools.wraps(f)
    def g(*a, **k):
        global nivel
        nivel += 1
        try: return f(*a, **k)
        finally: nivel -= 1
    return g

def aplicar():
    for nome in INTEIROS + PARTES:
        m = importlib.import_module(nome)
        for k, f in list(vars(m).items()):
            if not isinstance(f, types.FunctionType) or f.__module__ != nome: continue
            if nome in INTEIROS or PLANTA.search(k): setattr(m, k, _envolver(f))

def chaves(p):
    """posição (m) -> um inteiro por vértice, com 1 cm de folga"""
    q = np.round(np.asarray(p, np.float64) * 100).astype(np.int64) + (1 << 20)
    return (q[:, 0] << 42) | (q[:, 1] << 21) | q[:, 2]

def salvar(posicoes):
    np.save(ARQUIVO, np.unique(chaves(np.array(posicoes, np.float64).reshape(-1, 3))))
