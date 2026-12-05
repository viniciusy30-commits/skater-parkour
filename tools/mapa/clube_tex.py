# estética de clube: escurece e tira a cor das texturas de ambiente (paredes, pisos, metais, estofados, cadeiras, bancos, mesas).
# Fica como estava: telões, billboards, hologramas, placas (sign_*), pista (led_floor), palco, feixes, luzes dos moving heads, janelas.
# RODE UMA VEZ sobre as texturas originais (cria o marcador .clube na pasta; não roda de novo).
# Uso: python3 clube_tex.py ../../app/src/main/assets/g
import sys, os, numpy as np
from PIL import Image
# nome: (cor do tom, saturação que sobra, luminância média alvo)  -- tom neutro frio / quente
NEU = (.92, .95, 1.0); WRM = (1.0, .82, .62); BRZ = (1.0, .80, .55)
REGRA = {}
for n in ('concrete', 'deck', 'corrug', 'wall_cyan', 'tile', 'trilha', 'rstep', 'rfront'): REGRA[n] = (NEU, .10, .095)
for n in ('metal', 'pipe', 'truss', 'rtruss', 'rpipe', 'rmetal', 'rfascia', 'ac', 'speaker', 'rspk', 'mhead'): REGRA[n] = (NEU, .10, .12)
REGRA['gold'] = (BRZ, .28, .14)                                     # latão escuro: único toque quente
for n in ('velvet', 'velvet_c'): REGRA[n] = (NEU, .10, .045)
for n in ('carpet', 'marble', 'wall_leather', 'wall_mirror', 'wall_slat', 'vidro'): REGRA[n] = (NEU, .10, .05)
REGRA['wood'] = (WRM, .35, .05); REGRA['wall_brick'] = (WRM, .30, .075); REGRA['crate'] = (WRM, .30, .09)
for n in ('graffiti', 'graffiti2'): REGRA[n] = (NEU, .25, .10)
for n in ('chair_bistro', 'chair_bistro_m', 'stool_bar', 'stool_bar_m', 'mesa_bistro', 'mesa_bistro_m'): REGRA[n] = (NEU, .12, .085)
for n in ('neon_cyan',): REGRA['trim_cyan'] = (NEU, .45, .09, 'neon_cyan')       # tira apagada (fora do salão)
REGRA['trim_mag'] = ((1.0, .9, .95), .45, .09, 'neon_mag')
REGRA['pool_tile'] = ((.75, .95, 1.0), .70, .30)                    # piscina continua azul, só mais fraca
GAIN = 1.3                                                           # nível geral (1,0 = bem preto; subir se ficar difícil de enxergar)
def grade(a, tom, sat, alvo):
    alvo = alvo * GAIN
    L = (a @ np.array([.299, .587, .114]))[..., None]
    c = L * np.array(tom) * (1 - sat) + a * sat * .9 + L * np.array(tom) * sat * .1
    k = min(1.0, alvo / max(float((c @ np.array([.299, .587, .114])).mean()), 1e-4))
    c = c * k
    return np.clip(np.minimum(c, .55 + .0 * c), 0, 1)
def main(d):
    if os.path.exists(os.path.join(d, '.clube')): print('já aplicado'); return
    for nome, r in REGRA.items():
        src = os.path.join(d, 't_%s.png' % (r[3] if len(r) > 3 else nome))
        if not os.path.exists(src): print('falta', src); continue
        im = Image.open(src); alfa = im.getchannel('A') if im.mode == 'RGBA' else None
        a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
        o = grade(a, np.array(r[0]), r[1], r[2]); out = Image.fromarray((o * 255 + .5).astype(np.uint8))
        if alfa is not None: out.putalpha(alfa)
        out.save(os.path.join(d, 't_%s.png' % nome), optimize=True)
    open(os.path.join(d, '.clube'), 'w').write('ok')
    print('texturas escurecidas:', len(REGRA))
main(sys.argv[1])
