import scene14 as S
S.build(); print(S.S5.export('out/disco.dmsh','out/neon_city.json'), len(S.gen.LIGHTS))
pr = S.check(); print(len(pr), 'problemas')
for p in pr: print(' ', p)
