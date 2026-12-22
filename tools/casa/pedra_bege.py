# -*- coding: utf-8 -*-
"""Toda pedra cinza (escadas, cercas, ponte, paredes, pisos) sai no bege claro do caminho.

Roda na hora de gravar o mapa, sobre os vértices já quantizados, para pegar de uma vez as várias
paletas espalhadas pelo gerador. O sombreado relativo é mantido (rodapé e juntas seguem mais escuros).
"""
import numpy as np

# canais de brilho (alpha) usados pelas pedras: textura de pedra, paredes e topo da biblioteca
CANAIS = (28, 24, 12)
TOM = np.array([1.057, 1.013, 0.930])      # proporção do bege 0xd9d0bf


def aplicar(cor):
    """cor: (n, 4) uint8 RGBA, alterada no lugar"""
    c = cor[:, :3].astype(float)
    media = c.mean(1)
    cinza = (np.isin(cor[:, 3], CANAIS)
             & (c.max(1) - c.min(1) <= 26) & (c[:, 2] >= c[:, 0])      # neutro ou puxando para o azul
             & (c[:, 1] >= c[:, 0] - 1)                                # a rocha arroxeada fica como está
             & (media > 55) & (media < 215))
    v = media[cinza] * 1.75
    v = np.where(v > 200, 200 + (v - 200) * .2, v)                     # sem estourar para branco
    cor[cinza, :3] = np.clip(np.round(v[:, None] * TOM), 0, 255).astype(np.uint8)
