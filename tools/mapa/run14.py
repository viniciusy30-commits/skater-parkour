import scene14 as S
S.build(); print(S.S5.export('out/disco.dmsh','out/neon_city.json'), len(S.gen.LIGHTS))
pr = S.check(); print(len(pr), 'problemas')
for p in pr: print(' ', p)

# IMPORTANTE: depois de gerar o disco.dmsh, rode:  python3 chunk_dmsh.py <caminho>/disco.dmsh  (cria os blocos para o jogo desenhar só o que está na tela)
