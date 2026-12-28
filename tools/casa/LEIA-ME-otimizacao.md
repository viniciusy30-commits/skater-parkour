# Otimização do mapa "Minha Casa" / "Ilha da Casa"

`casa.binz` é gerado por `gen_casa.py` e depois reorganizado por `otimiza_casa.py` (o build roda os dois):

    python3 tools/casa/otimiza_casa.py entrada.binz saida.binz 3000 14 lod
    python3 tools/casa/jardins_lod.py   # o build roda também; converte o jardins.bin (gzip, indexado, 3 níveis)

- Chunks espaciais pequenos (~1200 triângulos): o app descarta o que está fora da tela (e, na Ilha da Casa, fora da plataforma).
- Flags por chunk: sem vértices animados usa shader sem animação; até 4 luzes por perto usa shader de 4 luzes.
- Níveis de detalhe (`lod.py`): perto é a geometria completa; longe, versões com erro de ~1 pixel.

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

## Lag na plataforma (depois da floresta)
- MUNDO com 3 níveis (16 m / 38 m) e jardins com 3 níveis (12 m / 27 m); de dentro da casa entram antes.
- Jardins no shader leve (luzes por pedaço, sem `discard`), de perto para longe.
- Nada é desenhado quando está inteiro atrás do piso da plataforma (`atrasDoPiso`, Sala.kt). Se abrir um buraco
  grande no piso da casa (y = 9), revise essa elipse.
- MUNDO ordenado em faixas de distância; céu desenhado por último, só nos pixels vazios.

## Trancos ao virar a câmera
- Cada desenho precisa ler um trecho curto e contínuo de vértices: `lod.agrupar_vertices` (casa e jardins). Vértices novos
  no fim do buffer fazem um pedaço distante varrer dezenas de MB.
- O app usa `glDrawRangeElements` com as faixas gravadas nos arquivos (trailer MCH4 e JLD2).
- `SalaGfx.aquecer` desenha o mapa inteiro uma vez, em 1 pixel, antes do primeiro quadro. Malha nova: inclua lá.

## Voo, floresta e flores (FPS)
- `floresta_lod.py` (roda no build): floresta indexada com 3 níveis. Chão 12 m / 27 m, árvores 18 m / 40 m, com histerese.
  O miúdo não some mais ao longe. Quem muda o formato do floresta.bin muda também `Floresta.kt`.
- Detalhe fixo (sem "fôlego" automático). Bichos fora da tela não são montados; longe usam esferas simples.
- 3D com no máximo 900 linhas no lado menor (`MainActivity`).

## Lag na praia
- Occlusion query por pedaço foi testada e RETIRADA: no celular deixou o jogo mais lento. Não voltar com ela.
- `lod.py`: ao longe, cada bolinha (folhagem, hera, pedrinha) vira um sólido de 20 ou 8 triângulos.
- Areia (Sala.kt): estilo desenho, 2 a 3 leituras de ruído por pixel (antes mais de 10).

## Triângulos olhando para a casa (v36)
- MUNDO ganhou o nível 3 (além de ~55 m; a casa repete o nível 2, porque as ripas e o telhado abriam buracos).
- Copas das cerejeiras são bolas amassadas: `lod._achar_bolas` agora as reconhece e troca por sólidos de 20/8 faces.
- Jardins têm 4 níveis (formato JLD3; `Jardins.NIVEIS` e `jardins_lod.NIVEIS` mudam juntos). Floresta usa as bolas também.
- `atrasDoPiso` vale também de baixo para cima (praia/rio, câmera fora da elipse da plataforma).
- Distâncias (gráfico médio multiplica por 0,9): MUNDO 13/28/55 m, jardins 10/21/42 m.

## v42: mapa leve
- `preservar.py` anota no gen_casa o que é casa, árvore, flor e planta; `otimiza_casa.aliviar` reduz à metade o resto do MUNDO.
  Peça nova que não pode perder forma: inclua o módulo ou o nome da função no `preservar.py`.
- Texturas: ilha 512 px em RGB565; fundo do céu 896 px por face. Planetas e nebulosas (vistos no telescópio) não mudaram.
