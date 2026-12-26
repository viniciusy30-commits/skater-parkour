# -*- coding: utf-8 -*-
"""Cercas para bordas de plataformas da ilha; módulo isolado, sem editar ilha_nova.py.

Entrada geométrica: contornos como ``[(pontos_xz, fechada), ...]`` por nível,
no mesmo formato devolvido por ``ilha_nova.cadeias(I.segs[k])``. As aberturas são
fornecidas por callback para não fechar escadas, pontes ou a boca da cachoeira.
"""
import math


def _dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _interpolate_contour(points, closed, max_step):
    """Divide cada aresta em trechos curtos (só durante geração, não no jogo)."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-6:
        pts.pop()
        closed = True
    if len(pts) < 2:
        return []
    pairs = list(zip(pts, pts[1:]))
    if closed:
        pairs.append((pts[-1], pts[0]))
    segments = []
    for a, b in pairs:
        length = _dist(a, b)
        if length < 1e-8:
            continue
        n = max(1, int(math.ceil(length / max_step)))
        prev = a
        for j in range(1, n + 1):
            t = j / n
            nxt = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            segments.append((prev, nxt))
            prev = nxt
    return segments


def contornos_seguros(contornos_por_nivel, alturas, nivel, *, bloquear=None,
                      passo_amostragem=0.5, deslocamento_normal=0.35):
    """Retorna trechos seguros ``(pontos_xz, fechada, y)`` para as cercas.

    ``contornos_por_nivel[k]`` deve conter ``(pontos, fechada)`` de cada cadeia
    do contorno ``g_k=0``. A classificação reproduz a regra de ``paredes`` em
    ilha_nova.py: cercar apenas a borda em que o terreno existe no lado interno.
    ``bloquear(k, y, x, z)`` deve retornar True nos vãos (escadas, pontes etc.).
    """
    runs = []
    for k, chains in enumerate(contornos_por_nivel):
        for points, closed in chains:
            segs = _interpolate_contour(points, closed, passo_amostragem)
            records = []
            for a, b in segs:
                dx, dz = b[0] - a[0], b[1] - a[1]
                length = math.hypot(dx, dz)
                # Contornos de cadeias() têm o exterior à direita.
                nx, nz = dz / length, -dx / length
                mx, mz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
                inside = int(nivel(mx - nx * deslocamento_normal, mz - nz * deslocamento_normal))
                outside = int(nivel(mx + nx * deslocamento_normal, mz + nz * deslocamento_normal))
                if k == 0:
                    if inside < 0 or outside >= 0:
                        records.append((a, b, None)); continue
                    y = float(alturas[inside])
                else:
                    if inside != k or outside < 0:
                        records.append((a, b, None)); continue
                    y = float(alturas[k])
                if bloquear is not None and bloquear(k, y, mx, mz):
                    records.append((a, b, None)); continue
                records.append((a, b, y))

            # Mantém um loop fechado só quando não há vãos nem mudança de nível.
            ys = [r[2] for r in records]
            if closed and records and all(y is not None and abs(y - ys[0]) < 1e-5 for y in ys):
                runs.append(([r[0] for r in records], True, ys[0]))
                continue

            # Se a cadeia fecha, começar após a primeira quebra une os dois lados
            # do ponto inicial e evita uma emenda artificial nesse ponto.
            if closed and records:
                cut = next((i for i, r in enumerate(records) if r[2] is None), 0)
                records = records[cut + 1:] + records[:cut + 1]
            pts = []
            run_y = None
            for a, b, y in records:
                if y is None or (run_y is not None and abs(y - run_y) > 1e-5):
                    if len(pts) >= 2:
                        runs.append((pts, False, run_y))
                    pts = []; run_y = None
                    if y is None:
                        continue
                if not pts:
                    pts = [a, b]
                    run_y = y
                elif _dist(pts[-1], a) <= 1e-4:
                    pts.append(b)
                else:
                    if len(pts) >= 2:
                        runs.append((pts, False, run_y))
                    pts = [a, b]
                    run_y = y
            if len(pts) >= 2:
                runs.append((pts, False, run_y))
    return runs


def _point_at(points, distances, s, closed):
    total = distances[-1]
    if closed and s >= total:
        s %= total
    for i in range(len(points) - 1):
        if distances[i + 1] >= s:
            span = distances[i + 1] - distances[i]
            t = 0.0 if span <= 1e-9 else (s - distances[i]) / span
            a, b = points[i], points[i + 1]
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    if closed:
        a, b = points[-1], points[0]
        span = total - distances[-1]
        t = 0.0 if span <= 1e-9 else (s - distances[-1]) / span
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    return points[-1]


def _beam(m, a, b, width, height, color, emission):
    """Viga retangular de pedra, centrada entre os pilares e engastada nas pontas."""
    ax, ay, az = a; bx, by, bz = b
    d = (bx - ax, by - ay, bz - az)
    length = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) or 1.0
    d = tuple(v / length for v in d)
    # eixo lateral horizontal e eixo vertical; para trilhos quase horizontais
    l = (-d[2], 0.0, d[0])
    ln = math.hypot(l[0], l[2]) or 1.0
    l = (l[0] / ln, 0.0, l[2] / ln)
    u = (-d[1] * l[2], d[2] * l[0] - d[0] * l[2], d[1] * l[0])
    un = math.sqrt(sum(v * v for v in u)) or 1.0
    u = tuple(v / un for v in u)

    def corner(p, si, sj):
        return tuple(p[k] + l[k] * si * width * 0.5 + u[k] * sj * height * 0.5 for k in range(3))

    # Quatro faces laterais + tampos. Cada viga tem geometria fixa, sem objetos por frame.
    for (i0, j0), (i1, j1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)),
                                ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        m.quad(corner(a, i0, j0), corner(a, i1, j1), corner(b, i1, j1), corner(b, i0, j0), color, emission)
    for p in (a, b):
        m.quad(corner(p, -1, -1), corner(p, 1, -1), corner(p, 1, 1), corner(p, -1, 1), color, emission)


def _pillar(m, x, y, z, cor, pedra, pedra_esc, pedra_clara, bola_cor, rot=None):
    """Cópia dimensional/material do pilar de ilha_nova._pilar (alt=1.15)."""
    alt = 1.15
    for i in range(3):
        lado = 0.6 - 0.03 * (i % 2)
        m.caixa(x, y + alt * (i + 0.5) / 3, z, lado, alt / 3 - 0.035,
                lado, cor(int(x * 7), int(z * 7), i), pedra, 0.05 * (i - 1) if rot is None else rot)
    m.caixa(x, y + 0.1, z, 0.78, 0.2, 0.78, pedra_esc, pedra, rot or 0)
    m.torno(x, y + alt, z, [(0.34, 0), (0.45, 0.06), (0.45, 0.16),
                            (0.34, 0.22), (0, 0.22)], pedra_clara, pedra, 12)
    m.bola(x, y + alt + 0.38, z, 0.23, bola_cor, pedra, 12, 7)


def construir_cercas(mundo, runs, *, cor, pedra, pedra_esc, pedra_clara,
                      bola_cor, spacing=3.2, rail_heights=(0.40, 0.78),
                      rail_width=0.17, rail_height=0.14, anchors=(),
                      anchor_max_gap=2.4):
    """Acrescenta pilares e dois trilhos de pedra nos trechos seguros.

    ``anchors`` são ``(x, z, y_cerca)`` dos pilares que já existem nas saídas
    das escadarias. Pontas próximas são unidas a esses pilares, sem criar outro
    pilar sobreposto; cada âncora só pode receber uma ponta.
    """
    # Associa globalmente as pontas abertas mais próximas para não ligar duas
    # cercas ao mesmo pilar nem escolher associação dependente da ordem.
    candidates = []
    for ri, (points, closed, y) in enumerate(runs):
        if closed or len(points) < 2:
            continue
        for ei, p in ((0, points[0]), (1, points[-1])):
            for ai, anchor in enumerate(anchors):
                ax, az, ay = anchor
                if abs(float(y) - float(ay)) > 1e-5:
                    continue
                gap = _dist(p, (ax, az))
                if gap <= anchor_max_gap:
                    candidates.append((gap, ri, ei, ai))
    attached = {}
    used_anchors = set()
    used_ends = set()
    for gap, ri, ei, ai in sorted(candidates):
        if ai in used_anchors or (ri, ei) in used_ends:
            continue
        attached[(ri, ei)] = (float(anchors[ai][0]), float(anchors[ai][1]))
        used_anchors.add(ai)
        used_ends.add((ri, ei))

    for ri, (points, closed, y) in enumerate(runs):
        pts = [(float(p[0]), float(p[1])) for p in points]
        if len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-6:
            pts.pop(); closed = True
        if len(pts) < 2:
            continue
        # Os trilhos terminam no centro do pilar de escada já existente.
        if (ri, 0) in attached:
            pts[0] = attached[(ri, 0)]
        if (ri, 1) in attached:
            pts[-1] = attached[(ri, 1)]
        path = pts + ([pts[0]] if closed else [])
        dists = [0.0]
        for a, b in zip(path, path[1:]):
            dists.append(dists[-1] + _dist(a, b))
        total = dists[-1]
        if total < 0.8:
            continue
        intervals = max(1, int(math.ceil(total / spacing)))
        count = intervals if closed else intervals + 1
        posts = [_point_at(path, dists, total * i / intervals, closed) for i in range(count)]
        for pi, (x, z) in enumerate(posts):
            is_attached = (pi == 0 and (ri, 0) in attached) or (pi == len(posts) - 1 and (ri, 1) in attached)
            if not is_attached:
                _pillar(mundo, x, y, z, cor, pedra, pedra_esc, pedra_clara, bola_cor)
        pairs = [(i, (i + 1) % len(posts)) for i in range(len(posts) if closed else len(posts) - 1)]
        for i, j in pairs:
            a, b = posts[i], posts[j]
            midx, midz = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
            color = cor(int(midx * 7), int(midz * 7), 1)
            for rail_y in rail_heights:
                _beam(mundo, (a[0], y + rail_y, a[1]), (b[0], y + rail_y, b[1]),
                      rail_width, rail_height, color, pedra)
