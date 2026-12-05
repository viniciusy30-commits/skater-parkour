import scene14 as S
S.build(); print(S.S5.export('out/disco.dmsh','out/neon_city.json'), len(S.gen.LIGHTS))
pr = S.check(); print(len(pr), 'problemas')
for p in pr: print(' ', p)

# IMPORTANTE: depois de gerar o disco.dmsh, rode NESTA ORDEM:
#   python3 lod_dmsh.py out/disco.dmsh out/disco_lod.dmsh   (cadeiras em 4 níveis de detalhe)
#   python3 chunk_dmsh.py out/disco_lod.dmsh               (blocos para o jogo desenhar só o que está na tela e na distância certa)
# e use out/disco_lod.dmsh como g/disco.dmsh
