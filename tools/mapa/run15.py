import scene15 as S
S.S14.S5.__name__
S.build(); print(S.S14.S5.export('out/disco.dmsh','out/neon_city.json'), len(S.gen.LIGHTS))
pr = S.check(); print(len(pr), 'problemas')
for p in pr: print(' ', p)
# depois: python3 lod_dmsh.py out/disco.dmsh out/disco_lod.dmsh && python3 chunk_dmsh.py out/disco_lod.dmsh ; usar out/disco_lod.dmsh como g/disco.dmsh
