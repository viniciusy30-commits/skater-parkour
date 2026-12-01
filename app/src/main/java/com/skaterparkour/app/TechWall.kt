package com.skaterparkour.app

import kotlin.math.*

/**
 * Malha da parede escalável no estilo cyberpunk (só desenho; a colisão é a dos blocos). Cada vértice: posição,
 * normal e cor; normal zerada = peça que brilha (neon).
 *
 * Fundo de chapas recuadas, tubos e saídas de ar; por cima, barras de pega na altura das passadas
 * ([ClimbWall.ROW]), que é onde a animação põe as mãos e os pés.
 */
object TechWall {
    const val STRIDE = 9
    private const val LIP0 = 0.59f        // alto da primeira barra (onde a mão apoia)
    private const val GRIP = 0.135f       // quanto a barra sai da face
    internal const val BACK = -0.1f        // fundo das frestas

    internal val CYAN = floatArrayOf(0.16f, 0.92f, 1f)
    internal val PINK = floatArrayOf(1f, 0.18f, 0.72f)
    internal val AMBER = floatArrayOf(1f, 0.66f, 0.14f)
    internal val PLATES = arrayOf(floatArrayOf(0.17f, 0.18f, 0.27f), floatArrayOf(0.22f, 0.17f, 0.33f),
        floatArrayOf(0.13f, 0.14f, 0.21f), floatArrayOf(0.25f, 0.27f, 0.37f))
    internal val DARK = floatArrayOf(0.06f, 0.06f, 0.1f)
    internal val STEEL = floatArrayOf(0.5f, 0.53f, 0.66f)
    internal val GRIPC = floatArrayOf(0.27f, 0.29f, 0.42f)
    internal val PIPE = floatArrayOf(0.34f, 0.3f, 0.46f)

    /** uma barra de pega: de [s0] a [s1] ao longo da face, com o alto em [y] */
    internal class Bar(val s0: Float, val s1: Float, val y: Float, val neon: FloatArray)

    /** uma face vertical: de (x0, z0) a (x1, z1), normal para fora; [inA]/[inB] = a ponta encosta numa quina de dentro */
    internal class Face(val x0: Float, val z0: Float, val x1: Float, val z1: Float, val nx: Float, val nz: Float,
                       val inA: Boolean = false, val inB: Boolean = false, val climbA: Float = 0f, val climbB: Float = 0f,
                       val grip: Float = 0f, val big: Float = 1f) {  // onde cai a passada 0 (as outras a cada [ClimbWall.HC])
        val len = hypot(x1 - x0, z1 - z0); val tx = (x1 - x0) / len; val tz = (z1 - z0) / len
        val bars = ArrayList<Bar>()
    }

    internal class Out {
        var data = FloatArray(1 shl 15); var n = 0
        fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, r: Float, g: Float, b: Float) {
            if (n + 9 > data.size) data = data.copyOf(data.size * 2)
            data[n++] = x; data[n++] = y; data[n++] = z; data[n++] = nx; data[n++] = ny; data[n++] = nz; data[n++] = r; data[n++] = g; data[n++] = b
        }
    }

    fun build(w: ClimbWall): FloatArray {
        val a = w.x - ClimbWall.EDGE_R; val b = w.x + ClimbWall.EDGE_L; val z = w.z; val h = ClimbWall.H
        val o = Out()
        val faces = listOf(
            Face(a, z, b, z, 0f, -1f, inA = true, climbB = b - a, grip = ClimbWall.EDGE_R),     // frente
            Face(b, z, b, z + 5f, 1f, 0f, climbB = 3.7f, grip = ClimbWall.OUT),                  // lateral escalável
            Face(b, z + 5f, a - 1.6f, z + 5f, 0f, 1f),                                           // fundo
            Face(a - 1.6f, z + 5f, a - 1.6f, z - 3.4f, -1f, 0f),
            Face(a - 1.6f, z - 3.4f, a, z - 3.4f, 0f, -1f),
            Face(a, z - 3.4f, a, z, 1f, 0f, inB = true, climbB = 3.4f, grip = 3.4f - ClimbWall.IN))   // parede que avança
        for ((i, f) in faces.withIndex()) face(o, f, i * 101 + 7)
        // colunas nas quinas de fora
        post(o, b, z, h, CYAN); post(o, a, z - 3.4f, h, PINK); post(o, a - 1.6f, z - 3.4f, h, CYAN); post(o, b, z + 5f, h, PINK)
        post(o, a - 1.6f, z + 5f, h, CYAN)
        deck(o, a, b, z, z + 5f, h, 3); deck(o, a - 1.6f, a, z - 3.4f, z + 5f, h - 0.002f, 5)
        return o.data.copyOf(o.n)
    }

    fun build(w: ClimbPanel): FloatArray {
        val h = ClimbWall.H; val len = w.z1 - w.z0; val x = w.x; val far = x - w.dir * ClimbPanel.DEPTH
        val a = min(x, far); val b = max(x, far)
        val o = Out()
        val faces = listOf(
            // a escalável vai da coluna 0 para a esquerda de quem escala
            if (w.dir > 0) Face(b, w.z0, b, w.z1, 1f, 0f, climbB = len, grip = ClimbPanel.EDGE)
            else Face(a, w.z1, a, w.z0, -1f, 0f, climbB = len, grip = ClimbPanel.EDGE),
            Face(b, w.z1, a, w.z1, 0f, 1f), Face(a, w.z0, b, w.z0, 0f, -1f),
            if (w.dir > 0) Face(a, w.z1, a, w.z0, -1f, 0f) else Face(b, w.z0, b, w.z1, 1f, 0f))
        for ((i, f) in faces.withIndex()) face(o, f, i * 101 + 911 + w.dir * 37)
        post(o, b, w.z0, h, PINK); post(o, b, w.z1, h, CYAN); post(o, a, w.z0, h, CYAN); post(o, a, w.z1, h, PINK)
        deck(o, a, b, w.z0, w.z1, h, 11 + w.dir)
        return o.data.copyOf(o.n)
    }

    internal fun hash(x: Int, y: Int, s: Int): Float {
        var h = x * 374761393 + y * 668265263 + s * 1442695041
        h = (h xor (h ushr 13)) * 1274126177
        return ((h xor (h ushr 16)) and 0xffffff) / 16777216f
    }

    // ---------- peças ----------
    /** um quadrilátero em coordenadas da face (ao longo, altura, para fora) */
    internal fun quad(o: Out, f: Face, p: Array<FloatArray>, ns: Float, ny: Float, nd: Float, c: FloatArray, glow: Boolean = false, lit: Boolean = true) {
        val l = if (glow) 0f else 1f / max(sqrt(ns * ns + ny * ny + nd * nd), 1e-6f)
        val nx = (f.tx * ns + f.nx * nd) * l; val nz = (f.tz * ns + f.nz * nd) * l
        for (i in intArrayOf(0, 1, 2, 0, 2, 3)) {
            val s = p[i][0]; val y = p[i][1]; val d = p[i][2]
            var r = c[0]; var g = c[1]; var b = c[2]
            if (!glow && lit) {
                // a luz do neon das barras pinta o que está logo abaixo e logo acima
                for (bar in f.bars) {
                    val dy = bar.y - 0.07f - y
                    if (dy < -0.12f || dy > 0.34f || s < bar.s0 - 0.12f || s > bar.s1 + 0.12f) continue
                    val k = if (dy >= 0f) 1f - dy / 0.34f else 1f + dy / 0.12f
                    val t = 0.34f * k * k
                    r += bar.neon[0] * t; g += bar.neon[1] * t; b += bar.neon[2] * t
                }
            }
            o.v(f.x0 + f.tx * s + f.nx * d, y, f.z0 + f.tz * s + f.nz * d, nx, ny * l, nz, r, g, b)
        }
    }
    internal fun p(s: Float, y: Float, d: Float) = floatArrayOf(s, y, d)

    /** bloco com a frente chanfrada: sai de [d0] até [d1] */
    internal fun slab(o: Out, f: Face, s0: Float, s1: Float, y0: Float, y1: Float, d0: Float, d1: Float, c: FloatArray, bev: Float = 0.018f, glow: Boolean = false) {
        if (s1 - s0 < 0.004f || y1 - y0 < 0.004f) return
        val bv = min(bev, min(s1 - s0, y1 - y0) * 0.3f)
        val dm = d1 - min(bv, abs(d1 - d0))
        val a = s0 + bv; val b = s1 - bv; val lo = y0 + bv; val hi = y1 - bv
        quad(o, f, arrayOf(p(a, lo, d1), p(b, lo, d1), p(b, hi, d1), p(a, hi, d1)), 0f, 0f, 1f, c, glow)
        // chanfro
        quad(o, f, arrayOf(p(s0, y0, dm), p(s1, y0, dm), p(b, lo, d1), p(a, lo, d1)), 0f, -1f, 1f, c, glow)
        quad(o, f, arrayOf(p(a, hi, d1), p(b, hi, d1), p(s1, y1, dm), p(s0, y1, dm)), 0f, 1f, 1f, c, glow)
        quad(o, f, arrayOf(p(s0, y0, dm), p(a, lo, d1), p(a, hi, d1), p(s0, y1, dm)), -1f, 0f, 1f, c, glow)
        quad(o, f, arrayOf(p(b, lo, d1), p(s1, y0, dm), p(s1, y1, dm), p(b, hi, d1)), 1f, 0f, 1f, c, glow)
        // lados
        quad(o, f, arrayOf(p(s0, y0, d0), p(s1, y0, d0), p(s1, y0, dm), p(s0, y0, dm)), 0f, -1f, 0f, c, glow)
        quad(o, f, arrayOf(p(s0, y1, dm), p(s1, y1, dm), p(s1, y1, d0), p(s0, y1, d0)), 0f, 1f, 0f, c, glow)
        quad(o, f, arrayOf(p(s0, y0, d0), p(s0, y0, dm), p(s0, y1, dm), p(s0, y1, d0)), -1f, 0f, 0f, c, glow)
        quad(o, f, arrayOf(p(s1, y0, dm), p(s1, y0, d0), p(s1, y1, d0), p(s1, y1, dm)), 1f, 0f, 0f, c, glow)
    }
    internal fun neon(o: Out, f: Face, s0: Float, s1: Float, y0: Float, y1: Float, d: Float, c: FloatArray) =
        quad(o, f, arrayOf(p(s0, y0, d), p(s1, y0, d), p(s1, y1, d), p(s0, y1, d)), 0f, 0f, 1f, c, true)

    /** tubo em pé: meio cilindro com abraçadeiras */
    internal fun pipe(o: Out, f: Face, s: Float, y0: Float, y1: Float, d: Float, r: Float, c: FloatArray) {
        val n = 6
        for (i in 0 until n) {
            val a0 = PI.toFloat() * i / n; val a1 = PI.toFloat() * (i + 1) / n; val am = (a0 + a1) / 2
            val s0 = s - cos(a0) * r; val s1 = s - cos(a1) * r; val d0 = d + sin(a0) * r; val d1 = d + sin(a1) * r
            quad(o, f, arrayOf(p(s0, y0, d0), p(s1, y0, d1), p(s1, y1, d1), p(s0, y1, d0)), -cos(am), 0f, sin(am), c)
        }
        var y = y0 + 0.18f
        while (y < y1 - 0.1f) { slab(o, f, s - r - 0.012f, s + r + 0.012f, y, y + 0.05f, d - 0.01f, d + r + 0.008f, STEEL, 0.012f); y += 0.93f }
    }

    // ---------- uma face ----------
    private fun face(o: Out, f: Face, seed: Int) {
        val climb = f.climbB > f.climbA
        if (climb) bars(f, seed)
        val h = ClimbWall.H
        quad(o, f, arrayOf(p(0f, 0f, BACK), p(f.len, 0f, BACK), p(f.len, h, BACK), p(0f, h, BACK)), 0f, 0f, 1f, DARK)
        // numa quina de dentro as chapas param antes, para não atravessar a outra face
        split(o, f, if (f.inA) 0.05f else 0f, f.len - if (f.inB) 0.05f else 0f, 0.14f, h - 0.1f, seed, 1, climb)
        // rodapé e faixa do alto
        slab(o, f, 0f, f.len, 0f, 0.13f, BACK, 0.025f, PLATES[2])
        neon(o, f, 0.04f, f.len - 0.04f, 0.098f, 0.112f, 0.027f, if (climb) PINK else CYAN)
        for (b in f.bars) bar(o, f, b)
        // beirada do alto: contínua e bem marcada
        val s0 = if (f.inA) GRIP else -GRIP; val s1 = if (f.inB) f.len - GRIP else f.len + GRIP
        slab(o, f, s0, s1, h - 0.1f, h + 0.0015f, BACK, 0.12f, STEEL, 0.016f)
        neon(o, f, s0 + 0.03f, s1 - 0.03f, h - 0.074f, h - 0.052f, 0.1215f, CYAN)
    }

    /** divide a face em chapas de tamanhos diferentes e enfeita cada uma */
    internal fun split(o: Out, f: Face, s0: Float, s1: Float, y0: Float, y1: Float, seed: Int, node: Int, climb: Boolean) {
        val w = s1 - s0; val h = y1 - y0
        val r = hash(node, 1, seed)
        val k = f.big
        if ((w > 1.5f * k || h > 1.7f * k || (w > 0.9f * k && h > 0.9f * k && r < 0.6f)) && node < 4000) {
            val c = 0.32f + 0.36f * hash(node, 2, seed)
            if (w / 1.5f > h / 1.7f) { val m = s0 + w * c; split(o, f, s0, m, y0, y1, seed, node * 2, climb); split(o, f, m, s1, y0, y1, seed, node * 2 + 1, climb) }
            else { val m = y0 + h * c; split(o, f, s0, s1, y0, m, seed, node * 2, climb); split(o, f, s0, s1, m, y1, seed, node * 2 + 1, climb) }
            return
        }
        val g = 0.016f
        val a = s0 + g; val b = s1 - g; val lo = y0 + g; val hi = y1 - g
        // na face escalável as chapas ficam recuadas, porque o corpo passa rente
        val d = if (climb) -0.07f + 0.05f * hash(node, 3, seed) else -0.06f + 0.11f * hash(node, 3, seed)
        val col = PLATES[(hash(node, 4, seed) * PLATES.size).toInt().coerceAtMost(PLATES.size - 1)]
        val kind = hash(node, 5, seed)
        val neonC = if (hash(node, 6, seed) < 0.55f) CYAN else PINK
        when {
            kind < 0.17f && b - a > 0.35f && hi - lo > 0.35f -> {        // saída de ar
                slab(o, f, a, b, lo, hi, BACK, d, col)
                slab(o, f, a + 0.07f, b - 0.07f, lo + 0.07f, hi - 0.07f, BACK, d + 0.004f, DARK, 0.002f)
                var y = lo + 0.1f
                while (y < hi - 0.12f) { slab(o, f, a + 0.09f, b - 0.09f, y, y + 0.035f, d, d + 0.022f, STEEL, 0.01f); y += 0.085f }
            }
            kind < 0.34f && b - a > 0.4f -> {                            // tubos
                slab(o, f, a, b, lo, hi, BACK, BACK + 0.012f, DARK)
                val n = max(2, ((b - a) / 0.17f).toInt().coerceAtMost(4))
                for (i in 0 until n) {
                    val s = a + (b - a) * (i + 0.5f) / n
                    val rad = min((b - a) / n * 0.34f, 0.055f) * (0.7f + 0.3f * hash(node, 20 + i, seed))
                    pipe(o, f, s, lo, hi, (if (climb) -0.085f else -0.05f), rad, if (hash(node, 30 + i, seed) < 0.5f) PIPE else PLATES[3])
                }
                slab(o, f, a, b, lo, lo + 0.07f, BACK, d, col); slab(o, f, a, b, hi - 0.07f, hi, BACK, d, col)
            }
            else -> {
                slab(o, f, a, b, lo, hi, BACK, d, col)
                // sobreposta menor
                if (kind > 0.72f && b - a > 0.45f && hi - lo > 0.4f) {
                    val ix = (b - a) * 0.16f; val iy = (hi - lo) * 0.18f
                    slab(o, f, a + ix, b - ix, lo + iy, hi - iy, d - 0.005f, d + 0.022f, PLATES[3], 0.02f)
                }
                // parafusos nos cantos
                if (b - a > 0.3f && hi - lo > 0.3f) for (i in 0..3) {
                    val bs = if (i % 2 == 0) a + 0.05f else b - 0.075f; val by = if (i < 2) lo + 0.05f else hi - 0.075f
                    slab(o, f, bs, bs + 0.025f, by, by + 0.025f, d - 0.004f, d + 0.012f, STEEL, 0.006f)
                }
                val deco = hash(node, 7, seed)
                val top = d + if (kind > 0.72f) 0.024f else 0.002f
                if (deco < 0.2f && b - a > 0.4f) {                       // fio de neon deitado, com um degrau
                    val y = lo + (hi - lo) * (0.3f + 0.4f * hash(node, 8, seed)); val m = a + (b - a) * (0.35f + 0.3f * hash(node, 9, seed))
                    neon(o, f, a + 0.09f, m, y, y + 0.016f, top, neonC)
                    neon(o, f, m - 0.016f, m, y, min(y + 0.1f, hi - 0.04f), top + 0.0005f, neonC)
                    neon(o, f, m - 0.016f, b - 0.09f, min(y + 0.084f, hi - 0.056f), min(y + 0.1f, hi - 0.04f), top, neonC)
                } else if (deco < 0.33f && hi - lo > 0.45f) {            // fio em pé
                    val s = a + (b - a) * (0.2f + 0.6f * hash(node, 8, seed))
                    neon(o, f, s, s + 0.018f, lo + 0.08f, hi - 0.08f, top, neonC)
                } else if (deco < 0.45f && b - a > 0.4f) {               // fileira de luzes
                    for (i in 0 until 4) neon(o, f, a + 0.1f + i * 0.055f, a + 0.13f + i * 0.055f, hi - 0.12f, hi - 0.095f, top, if (i == 3) AMBER else neonC)
                } else if (deco < 0.52f && b - a > 0.5f) {               // listras de aviso
                    var s = a + 0.1f
                    while (s < min(b - 0.14f, a + 0.55f)) {
                        quad(o, f, arrayOf(p(s, lo + 0.07f, top), p(s + 0.04f, lo + 0.07f, top), p(s + 0.09f, lo + 0.14f, top), p(s + 0.05f, lo + 0.14f, top)), 0f, 0f, 1f, AMBER, true)
                        s += 0.09f
                    }
                }
            }
        }
    }

    /** as barras de cada passada: comprimentos variados, com as emendas entre uma passada e outra */
    private fun bars(f: Face, seed: Int) {
        for (j in 0..6) {
            val y = LIP0 + j * ClimbWall.ROW
            var from = if (f.inA) GRIP else -GRIP
            val end = if (f.inB) f.len - GRIP else f.len + GRIP
            var i = floor((from - f.grip) / ClimbWall.HC).toInt() - 1
            var n = 0
            while (from < end - 0.05f) {
                i++
                var cut = f.grip + 0.01f + (i + 0.5f) * ClimbWall.HC
                if (cut >= end - 0.3f) cut = end
                else if (cut <= from + 0.3f || (hash(i, j, seed + 40) < 0.45f && n < 2)) { n++; continue }
                val half = 0.035f + 0.035f * hash(i, j, seed + 42)
                val s1 = if (cut < end) cut - half else end
                // a maioria ciano, para a pega ser lida de longe
                f.bars.add(Bar(from, s1, y, if (hash(i, j, seed + 41) < 0.74f) CYAN else PINK))
                from = cut + half; n = 0
            }
        }
    }

    private fun bar(o: Out, f: Face, b: Bar) {
        // o alto fica na altura exata da mão
        slab(o, f, b.s0, b.s1, b.y - 0.052f, b.y, 0.055f, GRIP, GRIPC, 0.014f)
        neon(o, f, b.s0 + 0.035f, b.s1 - 0.035f, b.y - 0.036f, b.y - 0.018f, GRIP + 0.0012f, b.neon)
        // ponteiras escuras separam bem uma barra da outra
        if (b.s0 > 0f) slab(o, f, b.s0 - 0.004f, b.s0 + 0.024f, b.y - 0.058f, b.y + 0.001f, 0.05f, GRIP + 0.004f, DARK, 0.008f)
        if (b.s1 < f.len) slab(o, f, b.s1 - 0.024f, b.s1 + 0.004f, b.y - 0.058f, b.y + 0.001f, 0.05f, GRIP + 0.004f, DARK, 0.008f)
        // suportes recuados que prendem a barra na parede
        for (s in floatArrayOf(b.s0 + 0.05f, b.s1 - 0.11f)) if (s > 0f && s + 0.06f < f.len)
            slab(o, f, s, s + 0.06f, b.y - 0.13f, b.y - 0.02f, BACK, 0.065f, PLATES[2], 0.014f)
    }

    private fun post(o: Out, x: Float, z: Float, h: Float, c: FloatArray) {
        val r = 0.07f
        val sides = listOf(Face(x - r, z - r, x + r, z - r, 0f, -1f), Face(x + r, z - r, x + r, z + r, 1f, 0f),
            Face(x + r, z + r, x - r, z + r, 0f, 1f), Face(x - r, z + r, x - r, z - r, -1f, 0f))
        for (f in sides) {
            slab(o, f, 0f, f.len, 0f, h - 0.101f, -0.03f, 0f, PLATES[3], 0.022f)
            neon(o, f, f.len / 2 - 0.008f, f.len / 2 + 0.008f, 0.2f, h - 0.3f, 0.0012f, c)
        }
    }

    /** o piso de cima: chapas com frestas e um filete de luz em volta */
    private fun deck(o: Out, x0: Float, x1: Float, z0: Float, z1: Float, y: Float, seed: Int) {
        fun flat(a: Float, b: Float, c: Float, d: Float, yy: Float, col: FloatArray, glow: Boolean = false) {
            val ny = if (glow) 0f else 1f
            for ((px, pz) in listOf(a to c, b to c, b to d, a to c, b to d, a to d)) o.v(px, yy, pz, 0f, ny, 0f, col[0], col[1], col[2])
        }
        flat(x0, x1, z0, z1, y - 0.004f, DARK)
        val nx = max(1, Math.round((x1 - x0) / 1.1f)); val nz = max(1, Math.round((z1 - z0) / 1.1f))
        for (i in 0 until nx) for (j in 0 until nz) {
            val a = x0 + (x1 - x0) * i / nx; val b = x0 + (x1 - x0) * (i + 1) / nx
            val c = z0 + (z1 - z0) * j / nz; val d = z0 + (z1 - z0) * (j + 1) / nz
            flat(a + 0.015f, b - 0.015f, c + 0.015f, d - 0.015f, y, PLATES[(hash(i, j, seed) * 4).toInt().coerceAtMost(3)])
            if (hash(i, j, seed + 1) < 0.25f) flat(a + 0.15f, b - 0.15f, c + 0.1f, c + 0.116f, y + 0.002f, if (hash(i, j, seed + 2) < 0.5f) CYAN else PINK, true)
        }
    }
}
