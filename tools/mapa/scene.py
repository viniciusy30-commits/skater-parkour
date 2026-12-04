from gen import *

# ============================================================
#  DECK PRINCIPAL (y=12): pista de dança + piscina em L + faixas
# ============================================================
POOL_A = (20, 40, -13.2, 12.5)  # piscina retangular (calibrada pela referência)
POOL_B = None
PF = 6.0                       # fundo da piscina
WL = 11.3                      # superfície da água

def deck():
    T = 'pool_tile'
    # tijolos do deck em volta dos buracos (parte de baixo concreta, parte de cima azulejada onde encosta na água)
    parts = [
        ((-16, 20, -14, 18), {'+x': T}),
        ((20, 46, -14, -13.2), {'+z': T}),
        ((40, 46, -13.2, 12.5), {'-x': T}),
        ((20, 46, 12.5, 18), {'-z': T}),
    ]
    for (x0, x1, z0, z1), ft in parts:
        box(x0, x1, 0, PF, z0, z1, 'concrete', top='concrete', s=6, sol=True, skip=('+y',))
        box(x0, x1, PF, DK, z0, z1, 'concrete', top='deck', s=6, sol=True, ft=ft, sv=6)
    # frente do deck (z=18) com faixas de janelas e neon
    # fundo da piscina
    for (x0, x1, z0, z1) in (POOL_A,):
        box(x0, x1, 0, PF, z0, z1, 'pool_tile', top='pool_tile', s=3, sol=True, skip=('+x', '-x', '+z', '-z'))
    # água (aditiva)
    for (x0, x1, z0, z1) in (POOL_A,):
        quad('+caustic', (x0, WL, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), (0, 1, 0), su=6, sv=6, ax=(0, 2), sub=6)
    # filete neon ciano em volta da borda da piscina
    h = .12
    neon(20, 40, DK, DK + h, -13.4, -13.2, 'cyan'); neon(40, 40.2, DK, DK + h, -13.2, 12.5, 'cyan')
    neon(20, 40, DK, DK + h, 12.5, 12.7, 'cyan'); neon(19.8, 20, DK, DK + h, -13.2, 12.5, 'cyan')
    # luzes
    light(30, 9, 0, CY, 2.8, 20); light(25, 9, 8, CY, 2.2, 12); light(35, 9, -8, CY, 2.0, 12); light(35, 9, 6, CY, 1.8, 10)

def pool_inside():
    T = 'pool_tile'
    # muretas baixas (compartimentos como na referência)
    box(22, 22.5, PF, PF + 1.8, -13.2, -5, T, s=3)
    box(22, 31, PF, PF + 1.8, -5.5, -5, T, s=3)
    box(34, 39.5, PF, PF + 1.8, -5.0, -4.5, T, s=3)
    box(38.5, 39, PF, PF + 1.8, -13.2, -7, T, s=3)
    box(20, 27, PF, PF + 1.8, 5.5, 6.0, T, s=3)
    box(27, 27.5, PF, PF + 1.8, 6.0, 12.5, T, s=3)
    # túneis (meio cano) como na referência
    cylx(24, 31, PF, -8.2, 2.0, 'pipe', 20, (0, 180)); box(24, 31, PF, PF + 1.9, -10.2, -6.2, 'pipe', sol=True, skip=('+x', '-x', '+z', '-z', '+y', '-y'))
    cylx(24, 24.15, PF, -8.2, 2.0, 'pipe', 20, (0, 180))
    for xx in (24, 31): neon(xx - .1, xx + .1, PF + 1.9, PF + 2.05, -8.9, -7.5, 'cyan', lt=False)
    cylz(35.5, PF, -2.0, 3.0, 1.9, 'pipe', 20, ang=(0, 180)); box(33.6, 37.4, PF, PF + 1.8, -2.0, 3.0, 'pipe', sol=True, skip=('+x', '-x', '+z', '-z', '+y', '-y'))
    cylx(21, 26.5, PF, 9.5, 1.7, 'pipe', 18, (0, 180)); box(21, 26.5, PF, PF + 1.7, 7.8, 11.2, 'pipe', sol=True, skip=('+x', '-x', '+z', '-z', '+y', '-y'))
    # ralo redondo no chão
    quad('ac', (26, PF + .02, 0), (4, 0, 0), (0, 0, 4), (0, 1, 0), fit=True, sub=4)
    # degrau/rampa para sair da piscina
    stairs(4.5, 9.5, 36.5, 40, PF, DK, axis='x', rail=False)
    stairs(19, 22.5, 9.0, 13, PF, DK, axis='z', rail=False) if False else None
    # escadas de mão nas paredes
    for (x, z, f, yb) in ((26, -13.2, '+z', DK + .9), (35, -13.2, '+z', DK + .9), (20, -6, '+x', DK + .9), (20, 9, '+x', DK + .9), (40, -2, '-x', DK + .9), (33, 12.5, '-z', DK + .9), (24, 12.5, '-z', DK + .9)):
        off = {'+z': (0, .05), '-z': (0, -.05), '+x': (.05, 0), '-x': (-.05, 0)}[f]
        ladder(x + off[0], z + off[1], f, PF, yb)
    # corrimãos na borda
    rail_line(21, -13.6, 39, -13.6, DK, 1.0, col='cyan'); rail_line(40.6, -12, 40.6, 11, DK, 1.0)
    rail_line(21, 13.1, 39, 13.1, DK, 1.0, col='cyan'); rail_line(19.4, -12, 19.4, 11, DK, 1.0)

# ============================================================
#  PISTA DE DANÇA
# ============================================================
def dance():
    x0, x1, z0, z1 = -11.5, 11.5, -10.5, 10.5
    box(x0, x1, DK, DK + .3, z0, z1, 'metal', top='led_floor', s=3, ft={'+y': 'led_floor'}, fit=('+y',), sub=3)
    neon(x0 - .2, x1 + .2, DK, DK + .34, z0 - .2, z0, 'mag'); neon(x0 - .2, x1 + .2, DK, DK + .34, z1, z1 + .2, 'mag')
    neon(x0 - .2, x0, DK, DK + .34, z0, z1, 'cyan'); neon(x1, x1 + .2, DK, DK + .34, z0, z1, 'cyan')
    # tapumes/placas de anúncio nas bordas da frente e da esquerda (como na referência)
    signs = ['sign_bar', 'sign_24', 'sign_dj', 'sign_exit']
    k = 0
    for xx in (-9.5, -6, -2.6, 2.6, 6, 9.5):
        panel(signs[k % 4], xx, DK + .8, 12.0, 2.6, 1.3, '+z', th=.2); k += 1
    for zz in (-6, -1.5, 3, 7.5):
        panel(signs[k % 4], -13.0, DK + .8, zz, 2.6, 1.3, '-x', th=.2); k += 1
    for zz in (-6, -1.5, 3, 7.5):
        panel(signs[k % 4], 13.0, DK + .8, zz, 2.6, 1.3, '+x', th=.2); k += 1
    # luzes
    light(0, DK + 1.5, 0, MG, 2.6, 16); light(-6, DK + 1.5, 5, CY, 1.8, 10); light(6, DK + 1.5, -5, PU, 1.8, 10)
    light(-8, DK + 1.5, -6, MG, 1.4, 9); light(8, DK + 1.5, 6, CY, 1.4, 9)

def stage():
    z0, z1 = -26.0, -14.0
    box(-13, 13, DK, DK + 2.5, z0, z1, 'metal', top='stage', s=4, ft={'+z': 'stage', '+y': 'stage'}, sv=4)
    neon(-13, 13, DK + 2.2, DK + 2.5, z1, z1 + .12, 'cyan'); neon(-13, 13, DK + .2, DK + .35, z1, z1 + .12, 'mag')
    stairs(-12.8, -10.4, -11.0, -14.0, DK, DK + 2.5, axis='z', rail=False)
    stairs(10.4, 12.8, -11.0, -14.0, DK, DK + 2.5, axis='z', rail=False)
    ys = DK + 2.5
    # pilhas de alto-falantes
    for (a, b) in ((-13, -8.2), (8.2, 13)):
        box(a, b, ys, ys + 12, -26, -23.3, 'speaker', s=2.5, sol=True)
        box(a, a + 3.4 if a < 0 else b - 3.4, ys, ys + 6, -23.3, -21.2, 'speaker', s=2.5, sol=True)
    # painel central com a tela grande
    box(-8.2, 8.2, ys, ys + 13.5, -26, -25.2, 'metal', s=3, sol=True)
    panel('screen_a', 0, ys + 8, -25.0, 15.6, 9.6, '+z', th=.3)
    # treliça de topo + torres de treliça
    box(-14.8, 14.8, ys + 13.5, ys + 15.6, -26, -23.2, 'truss', s=2.6, sol=False)
    box(-14.8, -13, ys, ys + 15.6, -26, -22.6, 'truss', s=2.6, sol=True)
    box(13, 14.8, ys, ys + 15.6, -26, -22.6, 'truss', s=2.6, sol=True)
    # telas acima do palco
    panel('screen_b', 0, ys + 20, -25.6, 14, 7, '+z', th=.4)
    panel('holo_a', -10.5, ys + 20.5, -25.6, 4.6, 9.2, '+z', th=.3)
    panel('holo_b', 10.5, ys + 20.5, -25.6, 4.6, 9.2, '+z', th=.3)
    box(-8, -7.6, ys + 15.6, ys + 17, -25.8, -25.4, 'truss', s=2, sol=False); box(7.6, 8, ys + 15.6, ys + 17, -25.8, -25.4, 'truss', s=2, sol=False)
    # telas verticais laterais na frente do palco
    panel('bb1', -16.6, ys + 5, -15, 3.4, 8.2, '+z', th=.3); box(-17.0, -16.2, DK, ys, -15.2, -14.8, 'truss', s=2, sol=False)
    panel('bb0', 16.6, ys + 6.5, -15, 3.4, 8.8, '+z', th=.3); box(16.2, 17.0, DK, ys, -15.2, -14.8, 'truss', s=2, sol=False)
    # cabine do DJ
    box(-4, 4, ys, ys + 1.2, -19, -17, 'metal', top='metal', s=2, ft={'+z': 'sign_dj'}, fit=('+z',), sol=True)
    box(-1.2, 1.2, ys + 1.2, ys + 1.5, -18.8, -17.4, 'metal', s=2, sol=False)
    # varal de luzes
    box(-13, 13, ys + 11, ys + 11.6, -22.3, -21.7, 'truss', s=2.2, sol=False)
    for i in range(14):
        xx = -12 + i * 24 / 13
        box(xx - .25, xx + .25, ys + 10.4, ys + 11, -22.2, -21.8, 'neon_cyan' if i % 2 else 'neon_mag', sol=False)
    # luzes
    light(0, 20, -19, MG, 2.2, 18); light(-9, 24, -21, CY, 1.8, 14); light(9, 24, -21, PU, 1.8, 14); light(0, 15, -15, CY, 1.6, 10)
    # feixes
    for i in range(10):
        sx = -11 + i * 22 / 9
        tx = -9 + ((i * 7) % 10) * 1.8; tz = -6 + ((i * 3) % 7) * 2.0
        name = '+beam_c' if i % 2 == 0 else '+beam_m'
        p0 = V((sx, ys + 10.5, -21.5)); p1 = V((tx, DK + .5, tz))
        d = p1 - p0; L = np.linalg.norm(d); d /= L
        e1 = np.cross(d, (0, 0, 1)); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1); e2 /= np.linalg.norm(e2)
        for e in (e1, e2):
            w0 = .6; w1 = 2.4
            verts, idx = B(name); base = len(verts)
            for (p, w, v) in ((p0, w0, 0), (p1, w1, 1)):
                verts.append([*(p - e * w), 0, 1, 0, 0, v]); verts.append([*(p + e * w), 0, 1, 0, 1, v])
            idx += [base, base + 1, base + 2, base + 1, base + 3, base + 2]

# ============================================================
#  TORRE A (esquerda), terraço baixo (M, C, T0)
# ============================================================
def lower_tier():
    # M (esquerda do deck), C (frente-esquerda), T0 (terraço baixo da esquerda): todos em y=10
    box(-32, -16, 0, 10, -14, 2, 'concrete', top='metal', s=5, ft={'+z': 'wall_cyan'}, sol=True)
    box(-31, -19, 0, 10, 2, 18, 'concrete', top='metal', s=5, ft={'+x': 'wall_cyan'}, sol=True)
    box(-52, -31, 0, 10, -2, 22, 'concrete', top='metal', s=5, sol=True)
    # degraus M -> deck e C -> deck
    stairs(-5.5, -3, -19, -16, 10, DK, axis='x', rail=False)
    stairs(12, 14.5, -19, -16, 10, DK, axis='x', rail=False)
    # degraus M -> telhado de A1
    stairs(-4, -1.5, -29, -32, 10, 13, axis='x', rail=False)
    # degraus T0 -> A1
    stairs(-41, -38.6, 2.5, -2, 10, 13, axis='z', rail=False)
    # corrimãos
    rail_line(-52, 22, -31, 22, 10, 1.0, col='cyan'); rail_line(-52, -2, -52, 22, 10, 1.0)
    rail_line(-31, 18, -19, 18, 10, 1.0); rail_line(-19, 4, -19, 11, 10, 1.0)
    # coisas no terraço
    ac(-49, 14, 10); ac(-46, 5, 10, 2.6, 2); ac(-35, 15, 10, 2, 2); tank(-48, 18, 10, 15, 1.6)
    crate(-44, 17, 10); crate(-42.6, 17.4, 10, 1.0); crate(-43.6, 17, 11.2, .9); crate(-34, 6, 10)
    box(-47, -41, 10, 13.4, 9, 14, 'corrug', top='corrug', s=3, sol=True)             # casinha de zinco
    panel('graffiti', -44, 11.6, 14.1, 5.4, 2.6, '+z', th=.15)
    # quiosque NEON BAR no terraço M
    box(-31, -27.5, 10, 14, -13, -8, 'wall_cyan', top='concrete', s=4, ft={'+z': 'wall_cyan'}, sol=True)
    panel('sign_bar', -29.25, 12.2, -7.85, 3.2, 1.6, '+z', th=.12)
    ac(-22, -10, 10, 2, 2); crate(-20, -3, 10); crate(-30, -1, 10, 1.0)
    # bloco C: torre baixa com tela na frente
    box(-27, -20, 10, 17.5, 6, 14, 'wall_win2', top='concrete', s=6, sol=True)
    panel('screen_b', -23.5, 14.2, 14.15, 5.6, 2.8, '+z', th=.12)
    panel('holo_b', -27.15, 14, 11, 4, 5.2, '-x', th=.12)
    box(-27.3, -19.7, 17.5, 18.1, 5.7, 14.3, 'metal', top='corrug', s=3, sol=False)
    light(-23, 13, 15, MG, 1.8, 9); light(-27, 12, -9, MG, 1.3, 7); light(-40, 12, 8, CY, 1.0, 7); light(-22, 11, 0, PU, 1.0, 7)
    # catwalk de grade inclinado de C até o nível baixo E (diagonal da referência)
    slope_catwalk(-34, -31.4, 18.0, 31.0, 10.0, 1.0)

def slope_catwalk(x0, x1, za, zb, ya, yb):
    # visual inclinado + colisão em degraus finos
    n = 24
    for i in range(n):
        f1 = (i + 1) / n
        zz0 = za + (zb - za) * i / n; zz1 = za + (zb - za) * f1
        ty = ya + (yb - ya) * f1
        solid(x0, x1, min(ya, yb), ty, min(zz0, zz1), max(zz0, zz1))
    quad('metal', (x0, ya + .0, za), (x1 - x0, 0, 0), (0, yb - ya, zb - za), (0, 1, 0), su=2, sv=2, ax=(0, 2), sub=2)
    beam((x0, ya - .15, za), (x0, yb - .15, zb), .15); beam((x1, ya - .15, za), (x1, yb - .15, zb), .15)
    for t in (0, .25, .5, .75, 1):
        beam((x0, ya + (yb - ya) * t - .15, za + (zb - za) * t), (x1, ya + (yb - ya) * t - .15, za + (zb - za) * t), .08)
    for xx in (x0, x1): rail_line(xx, za, xx, zb, ya, 1.0, ya, yb, col='cyan' if xx == x0 else None)

def tower_A():
    # A1
    box(-46, -32, 0, 13, -20, -2, 'wall_win2', top='concrete', s=7, sol=True)
    panel('graffiti', -39, 8.5, -1.9, 7, 5, '+z', th=.15)
    panel('graffiti2', -31.9, 8.0, -9, 7, 5, '+x', th=.15)
    box(-45, -43, 10, 12, -2.2, -1.9, 'neon_mag', sol=False)
    # telhado A1 com guarda-corpo
    rail_line(-46, -2, -32, -2, 13, 1.0, col='cyan'); rail_line(-32, -20, -32, -2, 13, 1.0, col='cyan'); rail_line(-46, -20, -46, -2, 13, 1.0)
    rail_line(-46, -20, -32, -20, 13, 1.0)
    ac(-45, -4.5, 13, 2, 2.2); crate(-43, -3.5, 13, 1.1)
    # A2
    box(-45, -35, 13, 19.5, -19, -3, 'wall_win', top='concrete', s=7, sol=True)
    box(-44.5, -38.2, 14.2, 17.8, -3.2, -2.95, 'neon_mag', sol=False)
    panel('holo_b', -41.5, 16, -2.9, 3.4, 4.4, '+z', th=.1)
    panel('sign_exit', -35.15, 17, -12, 2.4, 1.2, '+x', th=.1)
    rail_line(-45, -3, -35, -3, 19.5, 1.0, col='mag'); rail_line(-45, -19, -45, -3, 19.5, 1.0); rail_line(-45, -19, -35, -19, 19.5, 1.0)
    # A3
    box(-44, -37, 19.5, 25.5, -18, -8, 'wall_win2', top='corrug', s=6, sol=True)
    panel('sign_bar', -40.5, 23.4, -7.9, 5.2, 2.6, '+z', th=.12)
    box(-44.4, -36.6, 25.5, 26.0, -18.4, -7.6, 'corrug', s=3, sol=True)
    ac(-43, -17, 26); ac(-41, -14, 26, 1.6, 1.6, 1.0)
    box(-43.5, -38, 25.5, 31.5, -17.5, -11, 'wall_win', top='corrug', s=6, sol=True)
    panel('holo_a', -40.75, 28.5, -10.9, 3.2, 4.2, '+z', th=.1)
    box(-44, -37.5, 31.5, 32.0, -18, -10.5, 'corrug', s=3, sol=True)
    rail_line(-44, -8, -37, -8, 25.5, 1.0, col='cyan'); rail_line(-44, -18, -44, -8, 25.5, 1.0)
    light(-40, 29, -9, CY, 1.4, 8)
    # mastros e antenas
    for (x, z, hh) in ((-42, -16, 12), (-38, -10, 9), (-44, -6, 7)):
        box(x - .15, x + .15, 26, 26 + hh, z - .15, z + .15, 'metal', sol=False)
        box(x - .3, x + .3, 26 + hh, 26 + hh + .5, z - .3, z + .3, 'neon_mag', sol=False)
    # escadas A1 -> A2 -> A3 (ao longo das paredes)
    stairs(-35, -32.6, -3.0, -9.5, 13, 19.5, axis='z', rail=False)
    stairs(-37, -35.4, -3.0, -9.0, 19.5, 25.5, axis='z', rail=False) if False else None
    # A2 -> A3: escada no telhado de A2, junto à parede leste de A3
    stairs(-37, -35.3, -3.2, -9.2, 19.5, 25.5, axis='z', rail=False)
    # escadas de mão decorativas
    ladder(-42, -1.9, '+z', 13, 19.5); ladder(-40, -2.9, '+z', 10, 13)
    # luzes
    light(-39, 9, 0, CY, 1.6, 9); light(-39, 16, -1, MG, 1.8, 9); light(-33, 8, -12, OR, 1.5, 8); light(-40, 22, -6, MG, 1.4, 8)
    light(-31, 15, -12, OR, 1.0, 7)
    # ponte de tábuas A2 -> B (plataforma pendurada)
    box(-35, -31, 19.2, 19.5, -19, -16.5, 'crate', top='crate', s=1.5, sol=True)
    for t in (0, 1):
        zz = -19 if t == 0 else -16.5
        beam((-35, 19.5, zz), (-33, 24.5, zz), .04); beam((-31, 19.5, zz), (-33, 24.5, zz), .04)
    beam((-33, 24.5, -19), (-33, 24.5, -16.5), .06)

# ============================================================
#  ANDAIME B (atrás-esquerda)
# ============================================================
def scaffold_B():
    # base de concreto com neon (rampa de degraus na frente)
    box(-31, -15, 0, 16, -30, -14, 'concrete', top='deck', s=6, ft={'+z': 'wall_cyan', '+x': 'wall_cyan'}, sol=True)
    for xx in (-29, -24, -19):
        neon(xx - .1, xx + .1, 3, 15.4, -13.95, -13.85, 'cyan')
    neon(-31, -15, 15.4, 15.55, -13.95, -13.85, 'mag')
    for yy in (4, 8):
        neon(-31, -15, yy, yy + .12, -13.95, -13.85, 'cyan', lt=False)
    # degraus de M (y=10) até o topo da base (y=16)
    stairs(-26, -21, -8, -14, 10, 16, axis='z', rail=True)
    # painéis grafite na lateral da base
    panel('graffiti2', -15.1, 9, -22, 7, 6, '+x', th=.15)
    # pisos do andaime
    yb0 = 16
    L1, L2, L3 = 19.5, 24.5, 29.5
    box(-31, -15, L1 - .3, L1, -30, -17, 'metal', s=2.5, sol=True)
    box(-31, -19, L2 - .3, L2, -30, -20, 'metal', s=2.5, sol=True)
    box(-31, -19, L3 - .3, L3, -30, -25, 'metal', s=2.5, sol=True)
    # sustentação do L1 (blocos de base) para evitar vão
    # colunas
    for xx in (-31, -23, -15):
        for zz in (-30, -23.5, -17):
            top = L3 + 4.2 if (xx <= -19 and zz <= -25) else (L2 + 4.2 if xx <= -19 and zz <= -20 else L1 + 4.0)
            box(xx - .25, xx + .25, yb0, top, zz - .25, zz + .25, 'truss', s=2.5, sol=False)
    # contraventamento em X nas faces
    def xbrace(xa, xb, za, zb, ya, yb):
        beam((xa, ya, za), (xb, yb, zb), .08); beam((xa, yb, za), (xb, ya, zb), .08)
    for (ya, yb) in ((yb0, L1), (L1, L2), (L2, L3)):
        xbrace(-31, -23, -30, -30, ya, yb); xbrace(-23, -15, -30, -30, ya, yb) if ya == yb0 else None
        xbrace(-31, -31, -30, -23.5, ya, yb)
        if ya == yb0: xbrace(-23, -15, -17, -17, ya, yb) ; xbrace(-31, -23, -17, -17, ya, yb)
    # viga e guarda-corpos em cada piso
    for (yy, x0, x1, z0, z1) in ((L1, -31, -15, -30, -17), (L2, -31, -19, -30, -20), (L3, -31, -19, -30, -25)):
        rail_line(x0, z1, x1, z1, yy, 1.0); rail_line(x0, z0, x1, z0, yy, 1.0); rail_line(x0, z0, x0, z1, yy, 1.0); rail_line(x1, z0, x1, z1, yy, 1.0)
    # teto do L3
    box(-31.5, -18.5, L3 + 4.2, L3 + 4.6, -30.5, -24.5, 'corrug', s=3, sol=False)
    panel('sign_24', -25, L3 + 6.8, -24.4, 5.6, 2.8, '+z', th=.15)
    box(-24.6, -24.4, L3 + 4.6, L3 + 5.4, -24.8, -24.6, 'truss', s=2, sol=False)
    # escadas entre pisos
    stairs(-22, -19.5, -13.5, -17.0, 16, L1, axis='z', rail=False)
    stairs(-29, -27, -15.5, -19.0, L1, L2, axis='x', rail=False) if False else None
    stairs(-30, -28, -15.5, -19.0, L1, L2, axis='x', rail=False)    # sobe para -x, chega na borda x=-19 de L2 (z -30..-20)
    stairs(-22, -19.5, -20.0, -25.0, L2, L3, axis='z', rail=False)
    # coisas no andaime
    ac(-29, -29, L1, 2, 2); crate(-26, -28, L1, 1.2); crate(-28, -23, L2, 1.1)
    box(-30.8, -29.6, L2, L2 + 2.2, -29.8, -28.4, 'ac', sol=False)
    for (x, z) in ((-27, -19), (-28, -18)):
        ladder(x, z, '+z', yb0, L1) if False else None
    ladder(-20, -16.9, '+z', 12.2, 16)
    # luzes alaranjadas
    light(-23, 21, -25, OR, 1.8, 10); light(-26, 26, -27, OR, 1.4, 8); light(-22, 17, -16, CY, 1.2, 7); light(-25, 30, -27, CY, 1.4, 8)
    # cabos até a torre A / palco / prédio S
    cable((-40, 27, -14), (-27, 34, -28), 3.0); cable((-27, 34, -28), (-13, 30, -24), 2.0); cable((-44, 27, -6), (-31, 19.5, -17), 2.0)
    cable((-40, 26, -10), (-34, 30, -22), 3)

def cable(p0, p1, sag=2.0, n=8, th=.04):
    p0 = V(p0); p1 = V(p1)
    prev = p0
    for i in range(1, n + 1):
        t = i / n; p = p0 + (p1 - p0) * t; p = p + V((0, -sag * 4 * t * (1 - t), 0))
        beam(prev, p, th, 'metal'); prev = p

# ============================================================
#  PRÉDIO S (direita do palco), R1, R2 (direita), E (nível baixo da frente)
# ============================================================
def right_side():
    # S: prédio atrás da piscina
    box(16, 44, 0, 17, -32, -14, 'wall_win', top='concrete', s=8, ft={'+z': 'wall_win2'}, sol=True)
    neon(16, 44, 14.3, 14.45, -13.95, -13.85, 'mag'); neon(16, 44, 10.5, 10.62, -13.95, -13.85, 'cyan', lt=False)
    panel('graffiti', 38, 8, -13.9, 7, 5, '+z', th=.1)
    panel('holo_a', 24, 8, -13.9, 3.4, 5, '+z', th=.1)
    rails = rail_line
    rail_line(16, -14, 44, -14, 17, 1.0, col='mag'); rail_line(16, -32, 16, -14, 17, 1.0); rail_line(44, -32, 44, -14, 17, 1.0)
    stairs(41.2, 43.8, -6.5, -14.0, DK, 17, axis='z', rail=True)
    # cabine de controle no telhado
    box(33, 40, 17, 20.6, -26, -20, 'metal', top='corrug', s=3, ft={'+z': 'wall_cyan'}, sol=True)
    box(34, 39, 18.2, 19.6, -19.95, -19.85, 'neon_mag', sol=False)
    neon(33.5, 36, 19.0, 19.3, -19.9, -19.8, 'mag', lt=False)
    box(33, 40, 20.6, 21.2, -26.5, -19.5, 'corrug', s=3, sol=False)
    light(36.5, 19, -19, RD, 1.2, 6); light(30, 14, -12, MG, 1.5, 9)
    # telhado de zinco inclinado
    quad('corrug', (40, 18.4, -30), (4.5, 0, 0), (0, 2.6, 8), (0, 1, 0), su=4, sv=4, ax=(0, 2), sub=4)
    ac(18, -30, 17, 2.4, 2.4); ac(22, -22, 17); tank(26, -28, 17, 20.5, 1.6); crate(20, -18, 17, 1.2)
    for (x, z) in ((22, -29), (30, -30)):
        box(x - .15, x + .15, 17, 25, z - .15, z + .15, 'metal', sol=False); box(x - .25, x + .25, 25, 25.6, z - .25, z + .25, 'neon_mag', sol=False)
    pipe_run_v(17.5, -14.6, 0, 17, .45)

    # R1: prédio alto (direita atrás) y=18
    box(49, 65, 0, 18, -22, -6, 'wall_win2', top='corrug', s=7, ft={'-x': 'wall_win'}, sol=True)
    stairs(44, 49, 12.5 + .0, 18, 12.0, 18, axis='x', rail=True) if False else stairs(-11.5, -8.5, 44, 49, DK, 18, axis='x', rail=True)
    box(44, 49, 0, DK, -22, -6, 'concrete', s=6, sol=True) if False else None
    neon(49, 49.12, 14, 14.3, -22, -6, 'mag'); neon(49, 49.12, 8, 8.3, -22, -6, 'cyan', lt=False)
    box(50, 58, 18, 22, -20, -12, 'wall_cyan', top='corrug', s=4, sol=True)
    quad('corrug', (58, 20, -21), (6, 2.2, 0), (0, 0, 9), (0, 1, 0), su=4, sv=4, ax=(0, 2), sub=4)
    panel('graffiti2', 49.1, 12, -14, 6, 5, '-x', th=.15)
    # cano grosso
    cylv(48.6, -7, 0, 22, .9, 'pipe', 14)
    # R2: prédio frontal direito
    box(49, 65, 0, 14, 2, 28, 'wall_win', top='concrete', s=7, sol=True)
    stairs(8, 11, 44, 49, DK, 14, axis='x', rail=False) if True else None
    for (z0, z1) in ((4, 14), (16, 26)):
        quad('corrug', (49.2, 18.2, z0), (9, 3, 0), (0, 0, z1 - z0), (0, 1, 0), su=4, sv=4, ax=(0, 2), sub=4)
        for zz in (z0 + .4, z1 - .4): box(49.1, 49.3, 14, 17, zz - .08, zz + .08, 'metal', sol=False)
    cylv(46.8, 20, 4, 24, 1.1, 'pipe', 14); cylv(48.3, 16, 4, 20, .7, 'pipe', 12)
    ladder(48.95, 6, '-x', 4, 14.2); ladder(48.95, 24, '-x', 4, 14.2)
    neon(49, 49.12, 6, 6.3, 2, 28, 'cyan', lt=False)
    box(49.0, 49.1, 6.5, 10, 17, 19.6, 'neon_cyan', sol=False)
    # porta ciano
    box(48.95, 49.05, 4.2, 7.2, 12, 14.2, 'neon_cyan', sol=False)
    light(47, 9, 8, CY, 1.8, 9); light(47, 14, -14, MG, 1.5, 9); light(52, 16, 10, MG, 1.2, 8); light(47, 10, 20, CY, 1.4, 8)

def E_level():
    # nível baixo da frente (y=4)
    box(-30, 46, 0, 1.0, 18, 40, 'concrete', top='metal', s=6, sol=True)
    # parede frontal do deck: janelas + arcos com luz ciano
    for (ax, w) in ((-9, 5), (6, 5), (28, 6.5)):
        box(ax - w / 2 - .25, ax - w / 2, 1, 10.5, 17.9, 18.1, 'neon_cyan', sol=False)
        box(ax + w / 2, ax + w / 2 + .25, 1, 10.5, 17.9, 18.1, 'neon_cyan', sol=False)
        quad('+caustic', (ax - w / 2, 1, 18.03), (w, 0, 0), (0, 9, 0), (0, 0, 1), su=3, sv=3, ax=(0, 1), sub=3)
        cylz(ax, 10, 17.95, 18.1, w / 2, 'neon_cyan', 18, ang=(0, 180)) if False else None
        light(ax, 5, 20, CY, 2.0, 9)
    panel('sign_24', 18, 9.6, 18.1, 4.8, 2.4, '+z', th=.15)
    neon(-16, 46, 11.2, 11.35, 18, 18.12, 'mag'); neon(-16, 46, 3.0, 3.12, 18, 18.12, 'cyan', lt=False)
    # degraus E -> deck
    stairs(38, 41, 27.0, 18.4, 1, DK, axis='z', rail=True)
    stairs(-14, -11, 27.0, 18.4, 1, DK, axis='z', rail=True)
    # coisas
    ac(-26, 24, 1, 2.4, 2.4); ac(2, 30, 1, 2.4, 2.2); crate(-22, 32, 1, 1.3); crate(-20.6, 32.2, 1, 1.0); crate(24, 22, 1)
    tank(8, 22, 1, 5.5, 1.6); box(12, 16, 1, 3.5, 30, 36, 'corrug', s=3, sol=True)
    rail_line(-30, 40, 46, 40, 1, 1.0, col='cyan'); rail_line(-30, 18, -30, 40, 1, 1.0); rail_line(46, 18, 46, 40, 1, 1.0)
    ladder(-3, 18.0, '+z', 1, 12.2)
    light(10, 3, 30, CY, 1.2, 10); light(-14, 3, 28, MG, 1.2, 10)

# ============================================================
#  CIDADE AO FUNDO
# ============================================================
def city():
    tex = ['wall_win', 'wall_win2', 'sky_win']
    bb = ['bb0', 'bb1', 'bb2', 'bb3']
    def blk(x, z, w, d, h, i):
        box(x - w / 2, x + w / 2, 0, h, z - d / 2, z + d / 2, tex[i % 3], top='concrete', s=9, sol=False)
        if i % 4 == 0 and h > 14:
            fc = random.choice(['+z', '-z', '+x', '-x'])
            if fc in ('+z', '-z'): panel(random.choice(bb), x, h * .55, z + (d / 2 + .15) * (1 if fc == '+z' else -1), min(w * .5, 6), min(h * .4, 15), fc, th=.3)
            else: panel(random.choice(bb), x + (w / 2 + .15) * (1 if fc == '+x' else -1), h * .55, z, min(d * .5, 6), min(h * .4, 15), fc, th=.3)
        if i % 3 == 0 and h > 12: neon(x - w / 2, x + w / 2, h - .3, h, z + d / 2, z + d / 2 + .12, 'cyan' if i % 2 else 'mag', lt=False)
    # anel próximo (prédios mais baixos, para dar profundidade)
    near = [(-62, -30, 18, 16, 6), (-70, 8, 16, 20, 4), (-64, 44, 18, 18, 8), (-30, 56, 20, 16, 5), (0, 60, 22, 18, 9), (34, 60, 20, 20, 5),
            (62, 40, 18, 18, 7), (74, 10, 18, 22, 8), (74, -22, 16, 18, 5), (62, -50, 22, 18, 11), (24, -60, 20, 18, 8), (-8, -62, 22, 18, 6),
            (-40, -58, 20, 20, 9), (-70, -62, 18, 18, 12), (-84, -14, 18, 20, 7), (-84, 30, 16, 20, 9)]
    for i, (x, z, w, d, h) in enumerate(near): blk(x, z, w, d, h, i)
    # anel médio (mais alto, com outdoors)
    mid = [(-110, -40, 24, 24, 48), (-108, 10, 22, 24, 62), (-104, 58, 26, 22, 40), (-60, 96, 24, 22, 52), (0, 104, 26, 24, 70), (60, 100, 24, 22, 44),
           (104, 56, 24, 24, 58), (112, 6, 24, 26, 74), (108, -48, 24, 24, 50), (80, -90, 26, 22, 66), (30, -100, 24, 24, 80), (-24, -102, 26, 22, 56),
           (-70, -98, 24, 24, 72), (-104, -86, 26, 22, 46), (-40, -78, 22, 20, 36), (20, -80, 20, 20, 30), (66, -66, 20, 20, 34), (-86, -50, 20, 20, 30)]
    for i, (x, z, w, d, h) in enumerate(mid): blk(x, z, w, d, h, i + 1)
    # torres altíssimas bem ao fundo
    far = [(-140, -90, 28, 28, 110), (-60, -130, 30, 28, 130), (40, -135, 30, 30, 120), (130, -100, 28, 30, 105), (150, 0, 30, 30, 112), (-150, 0, 30, 30, 100),
           (-140, 90, 28, 28, 96), (130, 100, 30, 30, 104), (0, 140, 30, 28, 116)]
    for i, (x, z, w, d, h) in enumerate(far): blk(x, z, w, d, h, i + 2)
    # outdoors verticais gigantes (como na referência: painéis holo ao fundo à direita do palco)
    panel('holo_a', 64, 42, -40, 7, 22, '+z', th=.4); panel('holo_b', 78, 36, -40, 6, 18, '+z', th=.4)
    panel('bb2', 52, 34, -44, 6, 18, '+z', th=.4)
    panel('bb1', 12, 56, -90, 8, 24, '+z', th=.4)
    light(64, 42, -34, CY, 2.0, 24); light(52, 34, -38, MG, 1.8, 20)

def build():
    deck(); pool_inside(); dance(); stage(); lower_tier(); tower_A(); scaffold_B(); right_side(); E_level(); city()

# ============================================================
#  EXPORTAÇÃO (luz por vértice + DMSH + JSON)
# ============================================================
AMB = np.array((.30, .27, .45))
def export(dmsh_path, json_path, spawn=(-1.0, DK + .35, 7.0)):
    L = np.array([[l[0], l[1], l[2], *l[3], l[4], l[5]] for l in LIGHTS])   # x y z r g b I R
    out = bytearray(b'DMSH' + struct.pack('<i', 2) + struct.pack('<i', len(BAT)))
    tot = 0
    # ordem: opacos primeiro, aditivos por último
    names = sorted(BAT, key=lambda n: n.startswith('+'))
    out = bytearray(b'DMSH' + struct.pack('<i', 2) + struct.pack('<i', len(names)))
    for n in names:
        verts, idx = BAT[n]
        a = np.array(verts, np.float32)
        P = a[:, 0:3]; N = a[:, 3:6]
        if n.startswith('+') or n in ('led_floor',):
            K = np.ones((len(a), 3), np.float32)
        else:
            K = np.tile(AMB * (.85 + .25 * np.clip(N[:, 1:2], 0, 1)), (1, 1)).astype(np.float64)
            K = np.broadcast_to(K, (len(a), 3)).copy()
            d = L[None, :, 0:3] - P[:, None, :]
            dist = np.linalg.norm(d, axis=2) + 1e-3
            ndl = np.clip(np.einsum('vlk,vk->vl', d / dist[:, :, None], N), 0, 1) * .7 + .3
            att = L[None, :, 6] / (1 + (dist / L[None, :, 7]) ** 2) * np.clip(1.6 - dist / (L[None, :, 7] * 2.2), 0, 1)
            K += np.einsum('vl,vlc->vc', att * ndl, np.broadcast_to(L[None, :, 3:6], (len(a), len(L), 3)))
            if n.startswith(('neon', 'bb', 'screen', 'holo', 'sign')): K[:] = 1.0
            K = np.clip(K, 0, 1.7).astype(np.float32)
        arr = np.concatenate([a, K], axis=1).astype('<f4')
        nb = n.encode()
        out += struct.pack('<H', len(nb)) + nb + struct.pack('<f', GLOW[n]) + struct.pack('<ii', len(a), len(idx))
        out += arr.tobytes() + np.array(idx, '<i4').tobytes()
        tot += len(a)
    open(dmsh_path, 'wb').write(out)
    lvl = dict(name='NEON ROOFTOP DISTRICT', floor=1, border=False, sizeW=140.0, sizeD=120.0, wallColor=-16751361, mesh='g/disco.dmsh',
               blocks=BLK, cps=[], spawn=dict(x=spawn[0], z=spawn[2], y=spawn[1], yaw=3.14159), goalR=3.0, waves=[])
    json.dump(lvl, open(json_path, 'w'), separators=(',', ':'))
    return tot, len(BLK), len(out)

if __name__ == '__main__':
    import sys
    build()
    print(export('/home/claude/gen/out/disco.dmsh', '/home/claude/gen/out/neon_city.json'))
