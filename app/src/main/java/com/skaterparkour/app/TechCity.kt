package com.skaterparkour.app

import com.skaterparkour.app.TechWall.AMBER
import com.skaterparkour.app.TechWall.BACK
import com.skaterparkour.app.TechWall.CYAN
import com.skaterparkour.app.TechWall.DARK
import com.skaterparkour.app.TechWall.PINK
import com.skaterparkour.app.TechWall.PLATES
import com.skaterparkour.app.TechWall.STEEL
import kotlin.math.*

/**
 * O resto da pista no mesmo estilo cyberpunk da parede de escalada (só desenho: as medidas e a colisão são as das
 * caixas). Cada caixa vira uma malha no formato da [TechWall]. Nada passa da face nem do topo da caixa em mais de
 * poucos milímetros, para mãos e pés continuarem assentando.
 */
object TechCity {
    private val METAL = floatArrayOf(0.2f, 0.21f, 0.31f)
    private val GLOSS = floatArrayOf(0.07f, 0.1f, 0.17f)

    /** os blocos que aparecem como malha (os da parede de escalada e o vidro são desenhados à parte) */
    fun has(b: Box) = b.style != 9 && b.style != 5

    fun build(b: Box, c: Course): FloatArray {
        val o = TechWall.Out()
        val y1 = b.h; val y0 = b.y0
        val w = b.x1 - b.x0; val d = b.z1 - b.z0; val h = y1 - y0
        val seed = (b.x0 * 31f + b.z0 * 17f + y1 * 7f).toInt() * 13 + 5
        val fence = d <= 0.12f && w > 1f && y0 == 0f && c.fences.any { !it.bar && abs(it.z - (b.z0 + b.z1) / 2f) < 0.01f && abs((b.x0 + b.x1) / 2f - it.x) < 0.01f }
        when {
            b.angle != 0f -> { ramp(o, b); rotate(o, b) }
            b.style == 7 -> slick(o, b)
            b.style == 6 -> hazard(o, b, seed)
            b.style == 1 && h <= 0.12f && w > 0.8f && d <= 0.12f -> rod(o, b)
            fence -> fence(o, b, if (b.style == 4) AMBER else if (b.h < 1f) PINK else CYAN)
            b.win && w >= 0.3f && d <= 0.13f && h > 0.2f -> thinWall(o, b, seed)
            b.win && h <= 0.3f && w > 0.5f && d > 0.5f -> slabDeck(o, b, seed)
            b.style == 4 && w < 0.5f && d < 0.5f && h > 0.5f -> stilt(o, b)
            min(w, d) < 0.29f || h < 0.2f -> beam(o, b, if (b.style == 4) AMBER else if (b.style == 3) PINK else CYAN)
            else -> block(o, b, seed)
        }
        return o.data.copyOf(o.n)
    }

    // ---------- peças básicas ----------
    private fun face(x0: Float, z0: Float, x1: Float, z1: Float, nx: Float, nz: Float, big: Float = 1f) =
        TechWall.Face(x0, z0, x1, z1, nx, nz, big = big)

    /** as quatro faces em pé de uma caixa */
    private fun sides(x0: Float, x1: Float, z0: Float, z1: Float, big: Float = 1f) = listOf(
        face(x0, z0, x1, z0, 0f, -1f, big), face(x1, z0, x1, z1, 1f, 0f, big),
        face(x1, z1, x0, z1, 0f, 1f, big), face(x0, z1, x0, z0, -1f, 0f, big))

    private fun flat(o: TechWall.Out, x0: Float, x1: Float, z0: Float, z1: Float, y: Float, c: FloatArray, glow: Boolean = false, down: Boolean = false) {
        if (x1 - x0 < 0.003f || z1 - z0 < 0.003f) return
        val ny = if (glow) 0f else if (down) -1f else 1f
        for ((px, pz) in listOf(x0 to z0, x1 to z0, x1 to z1, x0 to z0, x1 to z1, x0 to z1)) o.v(px, y, pz, 0f, ny, 0f, c[0], c[1], c[2])
    }

    /** caixa simples, todas as seis faces */
    private fun solid(o: TechWall.Out, x0: Float, x1: Float, y0: Float, y1: Float, z0: Float, z1: Float, c: FloatArray, glow: Boolean = false) {
        for (f in sides(x0, x1, z0, z1)) TechWall.quad(o, f, arrayOf(floatArrayOf(0f, y0, 0f), floatArrayOf(f.len, y0, 0f), floatArrayOf(f.len, y1, 0f), floatArrayOf(0f, y1, 0f)), 0f, 0f, 1f, c, glow)
        flat(o, x0, x1, z0, z1, y1, c, glow); flat(o, x0, x1, z0, z1, y0, c, glow, true)
    }

    /** piso de cima: chapas com frestas e filetes de luz */
    private fun deck(o: TechWall.Out, x0: Float, x1: Float, z0: Float, z1: Float, y: Float, seed: Int, accent: FloatArray) {
        flat(o, x0, x1, z0, z1, y - 0.004f, DARK)
        val nx = max(1, Math.round((x1 - x0) / 1.25f)); val nz = max(1, Math.round((z1 - z0) / 1.25f))
        for (i in 0 until nx) for (j in 0 until nz) {
            val a = x0 + (x1 - x0) * i / nx; val b = x0 + (x1 - x0) * (i + 1) / nx
            val c = z0 + (z1 - z0) * j / nz; val e = z0 + (z1 - z0) * (j + 1) / nz
            val g = min(0.015f, min(b - a, e - c) * 0.08f)
            flat(o, a + g, b - g, c + g, e - g, y, PLATES[(TechWall.hash(i, j, seed) * 4).toInt().coerceAtMost(3)])
            val r = TechWall.hash(i, j, seed + 1)
            if (b - a > 0.5f && e - c > 0.5f) {
                if (r < 0.2f) flat(o, a + 0.15f, b - 0.15f, c + 0.1f, c + 0.116f, y + 0.002f, accent, true)
                else if (r < 0.32f) { var z = c + 0.18f; while (z < e - 0.2f) { flat(o, a + 0.18f, b - 0.18f, z, z + 0.035f, y + 0.002f, DARK); z += 0.1f } }
            }
        }
    }

    /** bloco cheio (plataformas, degraus, prédios, muretas) */
    private fun block(o: TechWall.Out, b: Box, seed: Int) {
        val y0 = b.y0; val y1 = b.h; val h = y1 - y0
        val rim = min(0.09f, h * 0.14f); val skirt = min(0.13f, h * 0.14f)
        val accent = if (b.style == 4) AMBER else if (h < 1.2f || b.style == 3) PINK else CYAN
        val other = if (accent === CYAN) PINK else CYAN
        for ((i, f) in sides(b.x0, b.x1, b.z0, b.z1, 1.2f).withIndex()) {
            val len = f.len
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, y0, BACK), TechWall.p(len, y0, BACK), TechWall.p(len, y1 - 0.005f, BACK), TechWall.p(0f, y1 - 0.005f, BACK)), 0f, 0f, 1f, DARK)
            val post = min(0.07f, len * 0.2f)
            TechWall.split(o, f, post, len - post, y0 + skirt, y1 - rim, seed + i * 101, 1, true)
            // cantoneiras
            for (s in floatArrayOf(0f, len - post)) TechWall.slab(o, f, s, s + post, y0, y1 - rim, BACK, 0f, METAL, 0.014f)
            if (len > 0.5f && h > 1.4f) TechWall.neon(o, f, post * 0.4f, post * 0.4f + 0.012f, y0 + skirt + 0.1f, y1 - rim - 0.12f, 0.0012f, other)
            // rodapé
            TechWall.slab(o, f, 0f, len, y0, y0 + skirt, BACK, 0.004f, PLATES[2])
            TechWall.neon(o, f, 0.05f, len - 0.05f, y0 + skirt * 0.68f, y0 + skirt * 0.68f + 0.012f, 0.0052f, other)
            // beirada: bem marcada, para se ler de longe
            TechWall.slab(o, f, 0f, len, y1 - rim, y1 + 0.0015f, BACK, 0.008f, STEEL, 0.012f)
            TechWall.neon(o, f, 0.025f, len - 0.025f, y1 - rim * 0.72f, y1 - rim * 0.72f + 0.022f, 0.0092f, accent)
            // listras de aviso nas muretas
            if (h < 1.2f && len > 2f) hazardStripes(o, f, len * 0.5f - 0.45f, len * 0.5f + 0.45f, y0 + skirt + 0.04f, y0 + skirt + 0.1f, 0.002f)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, y1, seed + 7, accent)
        if (y0 > 0.05f) flat(o, b.x0, b.x1, b.z0, b.z1, y0, PLATES[2], down = true)
    }

    private fun hazardStripes(o: TechWall.Out, f: TechWall.Face, s0: Float, s1: Float, y0: Float, y1: Float, d: Float) {
        val k = (y1 - y0) * 0.8f
        var s = s0
        while (s + k + 0.06f <= s1) {
            TechWall.quad(o, f, arrayOf(TechWall.p(s, y0, d), TechWall.p(s + 0.06f, y0, d), TechWall.p(s + 0.06f + k, y1, d), TechWall.p(s + k, y1, d)), 0f, 0f, 1f, AMBER, true)
            s += 0.13f
        }
    }

    /** viga ou poste fino: metal com um filete de luz ao comprido */
    private fun beam(o: TechWall.Out, b: Box, c: FloatArray) {
        val y0 = b.y0; val y1 = b.h; val h = y1 - y0; val w = b.x1 - b.x0; val d = b.z1 - b.z0
        solid(o, b.x0, b.x1, y0, y1, b.z0, b.z1, METAL)
        val upright = h > max(w, d)
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            if (upright) {
                if (f.len < 0.03f) continue
                val t = min(0.014f, f.len * 0.2f)
                TechWall.neon(o, f, f.len / 2 - t / 2, f.len / 2 + t / 2, y0 + min(0.08f, h * 0.1f), y1 - min(0.08f, h * 0.1f), 0.0015f, c)
                if (h > 0.8f && f.len >= 0.1f) { TechWall.slab(o, f, -0.008f, f.len + 0.008f, y0, y0 + 0.09f, -0.02f, 0.012f, DARK, 0.006f); TechWall.slab(o, f, -0.008f, f.len + 0.008f, y1 - 0.06f, y1 + 0.001f, -0.02f, 0.01f, STEEL, 0.006f) }
            } else if (f.len > 0.12f) {
                val t = min(0.012f, h * 0.3f)
                TechWall.neon(o, f, 0.02f, f.len - 0.02f, (y0 + y1) / 2 - t / 2, (y0 + y1) / 2 + t / 2, 0.0015f, c)
            }
        }
    }

    /** barra de balanço: cano de metal com anéis de luz */
    private fun rod(o: TechWall.Out, b: Box) {
        val cy = (b.y0 + b.h) / 2f; val cz = (b.z0 + b.z1) / 2f; val r = (b.z1 - b.z0) / 2f; val ry = (b.h - b.y0) / 2f
        fun tube(x0: Float, x1: Float, k: Float, c: FloatArray, glow: Boolean) {
            val n = 10
            for (i in 0 until n) {
                val a0 = 2 * PI.toFloat() * i / n; val a1 = 2 * PI.toFloat() * (i + 1) / n; val am = (a0 + a1) / 2
                val ny = if (glow) 0f else sin(am); val nz = if (glow) 0f else cos(am)
                for ((x, a) in listOf(x0 to a0, x1 to a0, x1 to a1, x0 to a0, x1 to a1, x0 to a1))
                    o.v(x, cy + sin(a) * ry * k, cz + cos(a) * r * k, 0f, ny, nz, c[0], c[1], c[2])
            }
        }
        tube(b.x0, b.x1, 1f, STEEL, false)
        val len = b.x1 - b.x0
        for (e in floatArrayOf(b.x0 + 0.12f, b.x1 - 0.2f)) { tube(e, e + 0.08f, 1.25f, CYAN, true) }
        for (e in floatArrayOf(b.x0 + len * 0.5f - 0.02f)) tube(e, e + 0.04f, 1.08f, PINK, true)
    }

    /** cerca: quadro de metal com tela de energia (dá para ver através) */
    private fun fence(o: TechWall.Out, b: Box, c: FloatArray) {
        val x0 = b.x0; val x1 = b.x1; val z0 = b.z0; val z1 = b.z1; val h = b.h; val zm = (z0 + z1) / 2f
        solid(o, x0, x1, h - 0.085f, h, z0, z1, STEEL)
        solid(o, x0, x1, 0.06f, 0.15f, z0 + 0.01f, z1 - 0.01f, METAL)
        for (z in floatArrayOf(z0 - 0.0015f, z1 + 0.0015f)) {
            val f = if (z < zm) face(x0, z, x1, z, 0f, -1f) else face(x1, z, x0, z, 0f, 1f)
            TechWall.neon(o, f, 0.03f, f.len - 0.03f, h - 0.058f, h - 0.034f, 0f, c)
            TechWall.neon(o, f, 0.03f, f.len - 0.03f, 0.098f, 0.11f, if (z < zm) 0.0f - 0.008f else -0.008f, c)
        }
        val n = max(2, Math.round((x1 - x0) / 0.95f))
        for (i in 0..n) { val x = x0 + (x1 - x0 - 0.06f) * i / n; solid(o, x, x + 0.06f, 0f, h - 0.085f, z0 + 0.008f, z1 - 0.008f, METAL) }
        // tela: ripas escuras deitadas e fios de luz em pé
        var y = 0.28f
        while (y < h - 0.16f) { solid(o, x0, x1, y, y + 0.035f, zm - 0.016f, zm + 0.016f, PLATES[3]); y += 0.22f }
        var x = x0 + 0.19f
        while (x < x1 - 0.1f) { solid(o, x, x + 0.008f, 0.15f, h - 0.085f, zm - 0.004f, zm + 0.004f, floatArrayOf(c[0] * 0.7f, c[1] * 0.7f, c[2] * 0.7f), true); x += 0.24f }
    }

    /** parede fina com janela: chapas rasas dos dois lados */
    private fun thinWall(o: TechWall.Out, b: Box, seed: Int) {
        val x0 = b.x0; val x1 = b.x1; val y0 = b.y0; val y1 = b.h
        val wood = b.style == 4
        solid(o, x0, x1, y0, y1, b.z0 + 0.012f, b.z1 - 0.012f, DARK)
        for (f in listOf(face(x0, b.z0, x1, b.z0, 0f, -1f), face(x1, b.z1, x0, b.z1, 0f, 1f))) {
            val nx = max(1, Math.round(f.len / 0.75f)); val ny = max(1, Math.round((y1 - y0) / 0.75f))
            for (i in 0 until nx) for (j in 0 until ny) {
                val a = f.len * i / nx; val e = f.len * (i + 1) / nx
                val c = y0 + (y1 - y0) * j / ny; val d = y0 + (y1 - y0) * (j + 1) / ny
                val col = if (wood) METAL else PLATES[(TechWall.hash(i, j, seed) * 4).toInt().coerceAtMost(3)]
                TechWall.slab(o, f, a + 0.008f, e - 0.008f, c + 0.008f, d - 0.008f, -0.012f, 0f, col, 0.008f)
                val r = TechWall.hash(i, j, seed + 3)
                if (!wood && e - a > 0.3f && d - c > 0.3f && r < 0.4f) {
                    val nc = if (r < 0.22f) CYAN else PINK
                    if (r < 0.1f || r > 0.3f) TechWall.neon(o, f, a + 0.1f, a + 0.114f, c + 0.1f, d - 0.1f, 0.0012f, nc)
                    else TechWall.neon(o, f, a + 0.1f, e - 0.1f, d - 0.14f, d - 0.126f, 0.0012f, nc)
                }
            }
            if (wood) {   // peitoril: borda de aviso
                TechWall.neon(o, f, 0.02f, f.len - 0.02f, y1 - 0.04f, y1 - 0.02f, 0.0015f, AMBER)
                if (y1 - y0 > 0.5f) hazardStripes(o, f, 0.08f, f.len - 0.06f, y1 - 0.17f, y1 - 0.09f, 0.0015f)
            }
        }
        // alto do muro
        if (y1 > 2.5f) for (f in listOf(face(x0, b.z0 - 0.004f, x1, b.z0 - 0.004f, 0f, -1f), face(x1, b.z1 + 0.004f, x0, b.z1 + 0.004f, 0f, 1f))) TechWall.neon(o, f, 0.02f, f.len - 0.02f, y1 - 0.06f, y1 - 0.035f, 0f, CYAN)
    }

    /** tablado do buraco: piso de chapas, lados e fundo */
    private fun slabDeck(o: TechWall.Out, b: Box, seed: Int) {
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, b.y0, -0.012f), TechWall.p(f.len, b.y0, -0.012f), TechWall.p(f.len, b.h - 0.005f, -0.012f), TechWall.p(0f, b.h - 0.005f, -0.012f)), 0f, 0f, 1f, DARK)
            TechWall.slab(o, f, 0f, f.len, b.y0, b.h + 0.0012f, -0.012f, 0f, PLATES[2], 0.006f)
            TechWall.neon(o, f, 0.05f, f.len - 0.05f, b.h - 0.08f, b.h - 0.062f, 0.0012f, PINK)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, b.h, seed, CYAN)
        flat(o, b.x0, b.x1, b.z0, b.z1, b.y0, PLATES[2], down = true)
    }

    /** toco para saltar num pé só: pilar com o alto aceso */
    private fun stilt(o: TechWall.Out, b: Box) {
        val h = b.h
        solid(o, b.x0 + 0.03f, b.x1 - 0.03f, b.y0, h - 0.09f, b.z0 + 0.03f, b.z1 - 0.03f, METAL)
        solid(o, b.x0, b.x1, h - 0.09f, h - 0.002f, b.z0, b.z1, STEEL)
        solid(o, b.x0, b.x1, 0f, 0.07f, b.z0, b.z1, DARK)
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, h - 0.065f, h - 0.04f, 0.0015f, AMBER)
            TechWall.neon(o, f, f.len / 2 - 0.008f, f.len / 2 + 0.008f, 0.14f, h - 0.17f, -0.028f, CYAN)
        }
        flat(o, b.x0 + 0.04f, b.x1 - 0.04f, b.z0 + 0.04f, b.z1 - 0.04f, h, PLATES[3])
        for (z in floatArrayOf(b.z0 + 0.07f, b.z1 - 0.085f)) flat(o, b.x0 + 0.08f, b.x1 - 0.08f, z, z + 0.015f, h + 0.001f, AMBER, true)
    }

    /** barra baixa do deslize: viga com listras de aviso e luz embaixo */
    private fun hazard(o: TechWall.Out, b: Box, seed: Int) {
        solid(o, b.x0, b.x1, b.y0, b.h - 0.004f, b.z0, b.z1, METAL)
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            val hh = b.h - b.y0
            TechWall.slab(o, f, 0f, f.len, b.h - 0.08f, b.h + 0.0015f, -0.03f, 0.006f, STEEL, 0.01f)
            TechWall.slab(o, f, 0f, f.len, b.y0, b.y0 + 0.08f, -0.03f, 0.006f, DARK, 0.01f)
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, b.y0 + 0.022f, b.y0 + 0.044f, 0.0072f, PINK)
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, b.h - 0.052f, b.h - 0.034f, 0.0072f, AMBER)
            if (f.len > 0.6f) hazardStripes(o, f, 0.1f, f.len - 0.08f, b.y0 + hh * 0.32f, b.y0 + hh * 0.7f, 0.0015f)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, b.h, seed, AMBER)
        flat(o, b.x0 + 0.1f, b.x1 - 0.1f, (b.z0 + b.z1) / 2 - 0.012f, (b.z0 + b.z1) / 2 + 0.012f, b.y0 - 0.0015f, PINK, true)
    }

    /** setas apontando para +Z, no plano y */
    private fun chevrons(o: TechWall.Out, cx: Float, half: Float, z0: Float, z1: Float, y: Float, step: Float, c: FloatArray) {
        var z = z0
        while (z + half * 0.6f + 0.12f <= z1) {
            for (s in floatArrayOf(-1f, 1f)) {
                val p = arrayOf(cx + s * half to z, cx to z + half * 0.6f, cx to z + half * 0.6f + 0.1f, cx + s * half to z + 0.1f)
                for (i in intArrayOf(0, 1, 2, 0, 2, 3)) o.v(p[i].first, y, p[i].second, 0f, 0f, 0f, c[0], c[1], c[2])
            }
            z += step
        }
    }

    /** faixa lisa: chapa escura brilhante com setas */
    private fun slick(o: TechWall.Out, b: Box) {
        flat(o, b.x0, b.x1, b.z0, b.z1, b.h - 0.003f, GLOSS)
        for (x in floatArrayOf(b.x0 + 0.04f, b.x1 - 0.09f)) flat(o, x, x + 0.05f, b.z0, b.z1, b.h, CYAN, true)
        var x = b.x0 + 0.5f
        while (x < b.x1 - 0.4f) { flat(o, x, x + 0.012f, b.z0 + 0.1f, b.z1 - 0.1f, b.h - 0.001f, floatArrayOf(0.1f, 0.3f, 0.45f), true); x += 0.5f }
        chevrons(o, (b.x0 + b.x1) / 2, (b.x1 - b.x0) * 0.22f, b.z0 + 0.5f, b.z1 - 0.3f, b.h + 0.001f, 1.6f, floatArrayOf(0.1f, 0.65f, 0.8f))
    }

    /** a rampa, montada deitada (o giro vem depois) */
    private fun ramp(o: TechWall.Out, b: Box) {
        solid(o, b.x0, b.x1, b.y0, b.h - 0.004f, b.z0, b.z1, METAL)
        flat(o, b.x0 + 0.02f, b.x1 - 0.02f, b.z0, b.z1, b.h - 0.002f, GLOSS)
        for (x in floatArrayOf(b.x0 + 0.05f, b.x1 - 0.11f)) flat(o, x, x + 0.06f, b.z0 + 0.04f, b.z1 - 0.04f, b.h, PINK, true)
        var z = b.z0 + 1.0f
        while (z < b.z1 - 0.2f) { flat(o, b.x0 + 0.14f, b.x1 - 0.14f, z, z + 0.014f, b.h - 0.001f, floatArrayOf(0.28f, 0.2f, 0.45f), true); z += 1.0f }
        chevrons(o, (b.x0 + b.x1) / 2, (b.x1 - b.x0) * 0.2f, b.z0 + 0.35f, b.z1 - 0.15f, b.h + 0.001f, 1.15f, floatArrayOf(0.1f, 0.65f, 0.8f))
        for (f in listOf(face(b.x1, b.z0, b.x1, b.z1, 1f, 0f), face(b.x0, b.z1, b.x0, b.z0, -1f, 0f)))
            TechWall.neon(o, f, 0.04f, f.len - 0.04f, (b.y0 + b.h) / 2 - 0.012f, (b.y0 + b.h) / 2 + 0.012f, 0.0015f, CYAN)
    }

    private fun rotate(o: TechWall.Out, b: Box) {
        val c = cos(b.angle); val s = sin(b.angle); val a = o.data
        var i = 0
        while (i < o.n) {
            val ry = a[i + 1] - b.pivY; val rz = a[i + 2] - b.pivZ
            a[i + 1] = b.pivY + ry * c - rz * s; a[i + 2] = b.pivZ + ry * s + rz * c
            val ny = a[i + 4]; val nz = a[i + 5]
            a[i + 4] = ny * c - nz * s; a[i + 5] = ny * s + nz * c
            i += TechWall.STRIDE
        }
    }

    // ---------- fundo ----------
    /**
     * Céu e cidade ao longe, em volta da câmera (desenhados primeiro, sem profundidade).
     * Cada vértice: posição, normal zerada e cor.
     */
    fun skyline(): FloatArray {
        val o = TechWall.Out()
        val base = floatArrayOf(0.028f, 0.018f, 0.062f)
        fun v(a: Float, r: Float, y: Float, c: FloatArray) = o.v(cos(a) * r, y, sin(a) * r, 0f, 0f, 0f, c[0], c[1], c[2])
        fun band(a0: Float, a1: Float, r: Float, y0: Float, y1: Float, c0: FloatArray, c1: FloatArray) {
            v(a0, r, y0, c0); v(a1, r, y0, c0); v(a1, r, y1, c1); v(a0, r, y0, c0); v(a1, r, y1, c1); v(a0, r, y1, c1)
        }
        val ys = floatArrayOf(-12f, 0f, 5f, 14f, 30f, 62f)
        val cs = arrayOf(base, floatArrayOf(0.2f, 0.06f, 0.27f), floatArrayOf(0.17f, 0.06f, 0.28f), floatArrayOf(0.075f, 0.045f, 0.17f), floatArrayOf(0.04f, 0.025f, 0.095f), base)
        val n = 48
        for (i in 0 until n) for (k in 0 until ys.size - 1) band(i * 2 * PI.toFloat() / n, (i + 1) * 2 * PI.toFloat() / n, 112f, ys[k], ys[k + 1], cs[k], cs[k + 1])
        // duas fileiras de prédios, a de trás mais apagada
        for (layer in 0..1) {
            val r = if (layer == 0) 104f else 88f
            var a = 0f; var i = 0
            while (a < 2 * PI.toFloat() - 0.02f) {
                i++
                val h1 = TechWall.hash(i, layer, 301); val h2 = TechWall.hash(i, layer, 302); val h3 = TechWall.hash(i, layer, 303)
                val wd = (4f + 7f * h1) / r
                val a1 = min(a + wd, 2 * PI.toFloat())
                val top = if (layer == 0) 10f + 24f * h2 * h2 + (if (h3 < 0.12f) 12f else 0f) else 4f + 15f * h2 * h2 + (if (h3 > 0.9f) 9f else 0f)
                val body = if (layer == 0) floatArrayOf(0.085f, 0.05f, 0.17f) else floatArrayOf(0.045f, 0.028f, 0.1f)
                band(a, a1, r, -4f, top, base, body)
                val nc = if (h3 < 0.5f) CYAN else if (h3 < 0.85f) PINK else AMBER
                val dim = if (layer == 0) 0.38f else 0.55f
                val lit = floatArrayOf(base[0] + nc[0] * dim, base[1] + nc[1] * dim, base[2] + nc[2] * dim)
                // janelas acesas
                val cols = max(2, ((a1 - a) * r / 1.0f).toInt())
                var y = 2.2f; var row = 0
                while (y < top - 1f) {
                    for (c in 0 until cols) {
                        val q = TechWall.hash(i * 61 + c, row, 310 + layer)
                        if (q > 0.2f) continue
                        val s = a + (a1 - a) * (c + 0.25f) / cols; val e = a + (a1 - a) * (c + 0.68f) / cols
                        val k = 0.45f + 2.6f * q
                        val col = floatArrayOf(base[0] + (lit[0] - base[0]) * k, base[1] + (lit[1] - base[1]) * k, base[2] + (lit[2] - base[2]) * k)
                        band(s, e, r - 0.05f, y, y + 0.42f, col, col)
                    }
                    y += 1.15f; row++
                }
                // filete no alto, letreiro em pé e antena
                if (h1 > 0.55f) band(a, a1, r - 0.1f, top - 0.22f, top, lit, lit)
                if (h2 > 0.62f && top > 9f) { val s = a + (a1 - a) * 0.78f; band(s, s + 0.55f / r, r - 0.15f, top * 0.35f, top * 0.82f, lit, lit) }
                if (h3 > 0.72f) { val m = (a + a1) / 2; band(m, m + 0.12f / r, r, top, top + 3.5f, body, body); band(m - 0.08f / r, m + 0.2f / r, r - 0.1f, top + 3.4f, top + 3.75f, PINK, PINK) }
                a = a1 + 0.35f * h3 / r
            }
        }
        return o.data.copyOf(o.n)
    }
}
