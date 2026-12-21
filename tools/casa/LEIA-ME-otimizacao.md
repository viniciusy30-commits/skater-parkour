# Otimização do mapa "Minha Casa" / "Ilha da Casa"

`casa.binz` é gerado por `gen_casa.py` e depois reorganizado por `otimiza_casa.py` (o build roda os dois):

    python3 tools/casa/otimiza_casa.py entrada.binz saida.binz 3000 14 none

- Chunks espaciais pequenos (~1200 triângulos): o app descarta o que está fora da tela (e, na Ilha da Casa, fora da plataforma).
- Flags por chunk: sem vértices animados usa shader sem animação; até 4 luzes por perto usa shader de 4 luzes.
- SEM níveis de detalhe: a geometria é sempre completa. (O 5º argumento aceita tamanhos de célula, ex. `0.2,0.45,1.0`,
  se um dia quiser LOD de novo; o app lê os níveis automaticamente.)
