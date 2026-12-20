# Otimização do mapa "Minha Casa" (v169)

`casa.binz` agora é gerado por `otimiza_casa.py` (a partir do arquivo antigo):

    python3 tools/casa/otimiza_casa.py entrada.binz saida.binz 3000 14 0.6,1.5,3.0

- 547 chunks espaciais de ~1200 triângulos (antes 65 chunks de até 45 mil) → o culling por frustum passa a descartar de verdade.
- LOD por distância (agrupamento de vértices com os vértices de fronteira travados, sem rachaduras): 4 níveis: completo até 10 m, depois 20 m, 40 m e simplificado além.
- Flags por chunk: chunks sem vértices animados usam shader sem animação; chunks com até 4 luzes por perto usam shader de 4 luzes (antes 20 luzes em todo fragmento).
- Ordem frente→trás dentro de cada programa (early-Z).
- Resolução dinâmica ganhou mais um degrau (54%).

Trailer do arquivo: MCH3 (lido em Casa.kt). Arquivos antigos (MCH1/MCH2) continuam funcionando.
