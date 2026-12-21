# Otimização do mapa "Minha Casa" / "Ilha da Casa"

`casa.binz` é gerado por `gen_casa.py` e depois reorganizado por `otimiza_casa.py` (o build roda os dois):

    python3 tools/casa/otimiza_casa.py entrada.binz saida.binz 3000 14 none

- Chunks espaciais pequenos (~1200 triângulos): o app descarta o que está fora da tela (e, na Ilha da Casa, fora da plataforma).
- Flags por chunk: sem vértices animados usa shader sem animação; até 4 luzes por perto usa shader de 4 luzes.
- SEM níveis de detalhe: a geometria é sempre completa. (O 5º argumento aceita tamanhos de célula, ex. `0.2,0.45,1.0`,
  se um dia quiser LOD de novo; o app lê os níveis automaticamente.)

## v176
- Resolução fixa em 100% (sem redução automática) e sem MSAA.
- Ruído do shader lido de textura 256x256.
- Programas do MUNDO sem `discard` (early-Z); só os chunks da borda da Ilha da Casa usam o recorte.
- Chunks totalmente recortados não são enviados à GPU. Se mudar o recorte no shader (Sala.kt), mude também `MundoChunk` (Casa.kt).
- O MUNDO não pode ter vidro (alpha .2745): os programas dele não tratam vidro.

## v177 (lag dentro da casa)
- Camadas 4, 12 e 14 (casa) entram no MUNDO no `otimiza_casa.py`; dentro da casa os pedaços têm no máximo ~3,5 m.
- Cada pedaço calcula só as luzes que o alcançam (4, 8, 12 ou 20).

## v178 (Ilha da Casa)
- O arco foi para a entrada sul: cópia na camada 13 (`copiar_arco`), desenhada só na Ilha da Casa.
- Borda e cerca são uma peça só (PlataformaCasa.kt); o shader apaga a antiga numa faixa de 1,15 m.
