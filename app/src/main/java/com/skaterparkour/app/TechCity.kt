package com.skaterparkour.app

import com.skaterparkour.app.TechWall.YELLOW
import com.skaterparkour.app.TechWall.YPAINT
import com.skaterparkour.app.TechWall.PAINTS
import com.skaterparkour.app.TechWall.WARM
import com.skaterparkour.app.TechWall.STENCIL
import com.skaterparkour.app.TechWall.BACK
import com.skaterparkour.app.TechWall.CYAN
import com.skaterparkour.app.TechWall.DARK
import com.skaterparkour.app.TechWall.RED
import com.skaterparkour.app.TechWall.PLATES
import com.skaterparkour.app.TechWall.STEEL
import kotlin.math.*

/**
 * O resto da pista no mesmo estilo cyberpunk da parede de escalada (só desenho: as medidas e a colisão são as das
 * caixas). Cada caixa vira uma malha no formato da [TechWall]. Nada passa da face nem do topo da caixa em mais de
 * poucos milímetros, para mãos e pés continuarem assentando.
 */
object TechCity {
    private val METAL = floatArrayOf(0.2f, 0.195f, 0.185f)
    private val GLOSS = floatArrayOf(0.062f, 0.064f, 0.068f)

    /** os blocos que aparecem como malha (os da parede de escalada e o vidro são desenhados à parte) */
    fun has(b: Box) = b.style != 9 && b.style != 5 && !b.dyn

    fun build(b: Box, c: Course): FloatArray {
        val o = TechWall.Out()
        cyber = c.map == 1 || c.map == 2
        val y1 = b.h; val y0 = b.y0
        val w = b.x1 - b.x0; val d = b.z1 - b.z0; val h = y1 - y0
        val seed = (b.x0 * 31f + b.z0 * 17f + y1 * 7f).toInt() * 13 + 5
        val fence = d <= 0.12f && w > 1f && y0 == 0f && c.fences.any { !it.bar && abs(it.z - (b.z0 + b.z1) / 2f) < 0.01f && abs((b.x0 + b.x1) / 2f - it.x) < 0.01f }
        when {
            b.style == 10 || b.style == 12 -> building(o, b, seed, b.style == 12)
            b.style == 11 -> sign(o, b, seed)
            b.style == 13 -> car(o, b, seed)
            b.style == 14 -> lamp(o, b)
            b.style == 15 -> pylon(o, b, seed)
            b.style == 16 -> arch(o, b, seed)
            b.style == 17 -> crystal(o, b, seed)
            b.style == 22 -> conduit(o, b, seed)
            b.style == 30 -> pedestal(o, b)
            b.angle != 0f -> { ramp(o, b); rotate(o, b) }
            b.style == 7 -> slick(o, b)
            b.style == 6 -> hazard(o, b, seed)
            b.style == 1 && h <= 0.12f && w > 0.8f && d <= 0.12f -> rod(o, b)
            fence -> fence(o, b)
            b.win && w >= 0.3f && d <= 0.13f && h > 0.2f -> thinWall(o, b, seed)
            b.win && h <= 0.3f && w > 0.5f && d > 0.5f -> slabDeck(o, b, seed)
            b.style == 4 && w < 0.5f && d < 0.5f && h > 0.5f -> stilt(o, b)
            min(w, d) < 0.29f || h < 0.2f -> beam(o, b, b.tint?.let { glowOf(it) } ?: if (cyber) (if (b.style == 3) MAG else CYAN) else if (b.style == 3) RED else YELLOW)
            b.tint != null -> customBlock(o, b, seed)
            cyber -> cyberBlock(o, b, seed)
            else -> block(o, b, seed)
        }
        return o.data.copyOf(o.n)
    }


    // ---------- cidade: prédios e letreiros ----------
    private val MAG = floatArrayOf(1f, 0.16f, 0.78f)
    private val ORANGE = floatArrayOf(1f, 0.5f, 0.12f)
    private val ICE = floatArrayOf(0.72f, 0.9f, 1f)
    private val TONES = arrayOf(floatArrayOf(0.075f, 0.07f, 0.085f), floatArrayOf(0.06f, 0.07f, 0.09f), floatArrayOf(0.09f, 0.075f, 0.07f), floatArrayOf(0.05f, 0.055f, 0.065f))
    private val NEONS = arrayOf(CYAN, MAG, ORANGE, YELLOW, RED)

    private val CONCRETE = arrayOf(floatArrayOf(0.13f, 0.13f, 0.16f), floatArrayOf(0.1f, 0.12f, 0.16f), floatArrayOf(0.15f, 0.12f, 0.13f), floatArrayOf(0.11f, 0.13f, 0.13f))
    private val GLASS = floatArrayOf(0.02f, 0.035f, 0.055f)

    /**
     * prédio de cidade (versão nova): fachada de pilastras verticais com faixas de vidro, janelas em grade densa acesas por andar,
     * térreo comercial iluminado, andares-faixa de neon e coroa no topo com letreiro. Nada sai da caixa em mais de 0,3 m.
     */
    private fun building(o: TechWall.Out, b: Box, seed: Int, far: Boolean = false) {
        val y0 = b.y0; val y1 = b.h
        val tone = CONCRETE[(TechWall.hash(seed, 1, 8) * 4).toInt().coerceAtMost(3)]
        val accent = NEONS[(TechWall.hash(seed, 2, 8) * 5).toInt().coerceAtMost(4)]
        val accent2 = NEONS[(TechWall.hash(seed, 12, 8) * 5).toInt().coerceAtMost(4)]
        val tall = y1 - y0 > 24f
        val pier = if (far) 4.2f else 3.0f
        val storey = 3.3f
        for ((i, f) in sides(b.x0, b.x1, b.z0, b.z1).withIndex()) {
            val len = f.len; val sd = seed + i * 37
            // fundo de vidro escuro
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, y0, 0f), TechWall.p(len, y0, 0f), TechWall.p(len, y1, 0f), TechWall.p(0f, y1, 0f)), 0f, 0f, 1f, GLASS)
            val cols = max(1, ((len - 0.6f) / pier).toInt()); val cw = (len - 0.6f) / cols
            // pilastras verticais de concreto
            for (c in 0..cols) { val s = 0.3f + c * cw; TechWall.slab(o, f, max(0f, s - 0.22f), min(len, s + 0.22f), y0, y1, 0f, 0.14f, tone) }
            // janelas: uma por vão e andar, a maioria acesa em tons quentes, algumas coloridas
            var row = 0; var y = y0 + 4.2f
            while (y + 2.2f < y1 - 1.4f) {
                for (c in 0 until cols) {
                    val r = TechWall.hash(c + i * 91, row, sd)
                    if (r < (if (far) 0.45f else 0.62f)) {
                        val k = TechWall.hash(c, row + i * 17, sd + 5)
                        val col = if (k < 0.55f) WARM else if (k < 0.72f) CYAN else if (k < 0.84f) MAG else ICE
                        val e = 0.45f + 0.5f * TechWall.hash(row, c, sd + 9)
                        val s = 0.3f + c * cw
                        TechWall.neon(o, f, s + 0.35f, s + cw - 0.35f, y, y + 1.9f, 0.05f, floatArrayOf(col[0] * e, col[1] * e, col[2] * e))
                    }
                }
                // laje de cada andar
                if (!far) TechWall.slab(o, f, 0f, len, y - 0.45f, y - 0.25f, 0f, 0.1f, tone)
                y += storey; row++
            }
            // cinturas de neon a cada ~10 andares-pisos e faixa colorida em prédios altos
            var by = y0 + 9.9f
            while (!far && by < y1 - 3f) { TechWall.neon(o, f, 0.2f, len - 0.2f, by, by + 0.14f, 0.12f, if ((by / 9.9f).toInt() % 2 == 0) accent else accent2); by += 9.9f }
            // térreo: vitrine acesa, marquise e letreiro
            if (!far && len > 5f) {
                val tint = NEONS[(TechWall.hash(i, 3, sd) * 5).toInt().coerceAtMost(4)]
                val s0 = 0.9f; val s1 = len - 0.9f
                TechWall.slab(o, f, s0 - 0.3f, s1 + 0.3f, 3.2f, 3.45f, 0f, 0.3f, tone)
                TechWall.neon(o, f, s0 - 0.3f, s1 + 0.3f, 3.2f, 3.26f, 0.31f, tint)
                var s = s0
                while (s + 2.4f < s1) {
                    if (TechWall.hash(i, (s * 3f).toInt(), sd) < 0.75f) { val c2 = if (TechWall.hash(i, (s * 5f).toInt(), sd + 3) < 0.5f) WARM else tint; TechWall.neon(o, f, s, s + 2.4f, 0.4f, 2.9f, 0.06f, floatArrayOf(c2[0] * 0.55f, c2[1] * 0.55f, c2[2] * 0.55f)) }
                    s += 3.0f
                }
                TechWall.glyphs(o, f, s0 + 0.4f, min(s1, s0 + 9f), 3.6f, 4.2f, 0.08f, sd, tint, true)
            }
            // letreiro vertical que sai da fachada
            if (!far && tall && f.len > 9f && TechWall.hash(i, 6, seed) < 0.45f) {
                val cx = f.len * (0.25f + 0.5f * TechWall.hash(i, 7, seed)); val sc = NEONS[(TechWall.hash(i, 8, seed) * 5).toInt().coerceAtMost(4)]
                val ya = y0 + 8f + (y1 - y0 - 24f).coerceAtLeast(0f) * TechWall.hash(i, 9, seed)
                TechWall.slab(o, f, cx - 0.65f, cx + 0.65f, ya, ya + 9.6f, 0f, 0.5f, TONES[0])
                for (kq in 0 until 6) TechWall.glyphs(o, f, cx - 0.37f, cx + 0.37f, ya + 0.35f + kq * 1.5f, ya + 1.45f + kq * 1.5f, 0.53f, seed + kq * 7 + i, sc, true)
            }
            // coroa: friso com neon e platibanda
            TechWall.slab(o, f, 0f, len, y1 - 1.2f, y1 - 0.4f, 0f, 0.25f, tone)
            TechWall.neon(o, f, 0.1f, len - 0.1f, y1 - 0.9f, y1 - 0.8f, 0.27f, accent)
            TechWall.slab(o, f, 0f, len, y1 - 0.4f, y1 + 0.6f, 0f, 0.3f, tone)
        }
        flat(o, b.x0, b.x1, b.z0, b.z1, y1 + 0.6f, floatArrayOf(0.05f, 0.05f, 0.058f))
        // telhado: casa de máquinas, caixas de ar e antena com luz vermelha
        val w = b.x1 - b.x0; val d = b.z1 - b.z0
        val n = if (far) 0 else 1 + (TechWall.hash(seed, 4, 6) * 3f).toInt()
        for (k in 0 until n) {
            val cx = b.x0 + 1.5f + (w - 3f) * TechWall.hash(seed, k, 11); val cz = b.z0 + 1.5f + (d - 3f) * TechWall.hash(seed, k, 12)
            solid(o, cx - 1.2f, cx + 1.2f, y1 + 0.6f, y1 + 1.9f, cz - 0.9f, cz + 0.9f, METAL)
        }
        if (!far && w > 7f && d > 7f) {
            val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f
            solid(o, cx - w * 0.22f, cx + w * 0.22f, y1 + 0.6f, y1 + 2.8f, cz - d * 0.22f, cz + d * 0.22f, tone)
            solid(o, cx - w * 0.22f, cx + w * 0.22f, y1 + 2.8f, y1 + 2.9f, cz - d * 0.22f, cz + d * 0.22f, accent, true)
        }
        if (tall) {
            val ax = (b.x0 + b.x1) / 2f; val az = (b.z0 + b.z1) / 2f; val mh = 5f + 9f * TechWall.hash(seed, 7, 3)
            solid(o, ax - 0.12f, ax + 0.12f, y1 + 0.6f, y1 + 0.6f + mh, az - 0.12f, az + 0.12f, METAL)
            solid(o, ax - 0.2f, ax + 0.2f, y1 + 0.6f + mh, y1 + 1f + mh, az - 0.2f, az + 0.2f, RED, true)
        }
    }

    /** letreiro luminoso em pé (painel aceso nas duas faces, em cima de um poste) */
    private fun sign(o: TechWall.Out, b: Box, seed: Int) {
        val y0 = b.y0; val y1 = b.h
        val c = NEONS[(TechWall.hash(seed, 5, 8) * 5).toInt().coerceAtMost(4)]
        solid(o, b.x0, b.x1, y0, y1, b.z0, b.z1, floatArrayOf(0.04f, 0.04f, 0.05f))
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            if (f.len < 2f) continue
            TechWall.neon(o, f, 0.12f, f.len - 0.12f, y0 + 0.12f, y0 + 0.2f, 0.02f, c)
            TechWall.neon(o, f, 0.12f, f.len - 0.12f, y1 - 0.2f, y1 - 0.12f, 0.02f, c)
            TechWall.glyphs(o, f, 0.5f, f.len - 0.4f, y0 + (y1 - y0) * 0.28f, y1 - (y1 - y0) * 0.28f, 0.03f, seed, c, true)
        }
    }


    /** carro parado: carroceria escura, vidros, faróis acesos na frente e lanternas atrás */
    private fun car(o: TechWall.Out, b: Box, seed: Int) {
        val tone = TONES[(TechWall.hash(seed, 1, 13) * 4).toInt().coerceAtMost(3)]
        val c = floatArrayOf(tone[0] * 1.6f, tone[1] * 1.6f, tone[2] * 1.7f)
        val alongZ = (b.z1 - b.z0) > (b.x1 - b.x0)
        val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f
        val hx = (b.x1 - b.x0) / 2f; val hz = (b.z1 - b.z0) / 2f
        solid(o, cx - hx, cx + hx, 0.22f, 0.78f, cz - hz, cz + hz, c)
        if (alongZ) solid(o, cx - hx * 0.82f, cx + hx * 0.82f, 0.78f, 1.2f, cz - hz * 0.5f, cz + hz * 0.45f, floatArrayOf(0.02f, 0.04f, 0.06f))
        else solid(o, cx - hx * 0.5f, cx + hx * 0.45f, 0.78f, 1.2f, cz - hz * 0.82f, cz + hz * 0.82f, floatArrayOf(0.02f, 0.04f, 0.06f))
        val neon = NEONS[(TechWall.hash(seed, 2, 13) * 5).toInt().coerceAtMost(4)]
        if (alongZ) {
            solid(o, cx - hx * 0.8f, cx - hx * 0.35f, 0.5f, 0.62f, cz + hz - 0.02f, cz + hz + 0.02f, WARM, true); solid(o, cx + hx * 0.35f, cx + hx * 0.8f, 0.5f, 0.62f, cz + hz - 0.02f, cz + hz + 0.02f, WARM, true)
            solid(o, cx - hx, cx + hx, 0.5f, 0.6f, cz - hz - 0.02f, cz - hz + 0.02f, RED, true)
            solid(o, cx - hx - 0.02f, cx - hx + 0.02f, 0.2f, 0.26f, cz - hz * 0.7f, cz + hz * 0.7f, neon, true); solid(o, cx + hx - 0.02f, cx + hx + 0.02f, 0.2f, 0.26f, cz - hz * 0.7f, cz + hz * 0.7f, neon, true)
        } else {
            solid(o, cx + hx - 0.02f, cx + hx + 0.02f, 0.5f, 0.62f, cz - hz * 0.8f, cz - hz * 0.35f, WARM, true); solid(o, cx + hx - 0.02f, cx + hx + 0.02f, 0.5f, 0.62f, cz + hz * 0.35f, cz + hz * 0.8f, WARM, true)
            solid(o, cx - hx - 0.02f, cx - hx + 0.02f, 0.5f, 0.6f, cz - hz, cz + hz, RED, true)
            solid(o, cx - hx * 0.7f, cx + hx * 0.7f, 0.2f, 0.26f, cz - hz - 0.02f, cz - hz + 0.02f, neon, true); solid(o, cx - hx * 0.7f, cx + hx * 0.7f, 0.2f, 0.26f, cz + hz - 0.02f, cz + hz + 0.02f, neon, true)
        }
    }
    /** poste de luz: haste escura e lâmpada acesa */
    private fun lamp(o: TechWall.Out, b: Box) {
        val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f; val h = b.h
        solid(o, cx - 0.07f, cx + 0.07f, 0f, h, cz - 0.07f, cz + 0.07f, METAL)
        solid(o, cx - 0.5f, cx + 0.5f, h, h + 0.1f, cz - 0.12f, cz + 0.12f, METAL)
        solid(o, cx - 0.42f, cx + 0.42f, h - 0.02f, h + 0.02f, cz - 0.1f, cz + 0.1f, WARM, true)
        solid(o, cx - 0.06f, cx + 0.06f, 1.2f, 1.28f, cz - 0.09f, cz + 0.09f, CYAN, true)
    }


    private val LITE = arrayOf(floatArrayOf(0.42f, 0.1f, 0.09f), floatArrayOf(0.08f, 0.36f, 0.4f), floatArrayOf(0.55f, 0.4f, 0.06f), floatArrayOf(0.2f, 0.26f, 0.2f),
        floatArrayOf(0.2f, 0.22f, 0.27f), floatArrayOf(0.5f, 0.24f, 0.08f), floatArrayOf(0.12f, 0.2f, 0.34f), floatArrayOf(0.26f, 0.25f, 0.23f))
    /** versão leve do contêiner de cenário, usada de longe: painéis de cor chapada com fresta escura e uma faixa de neon */
    fun lite(b: Box): FloatArray {
        val o = TechWall.Out()
        val seed = (b.x0 * 31f + b.z0 * 17f + b.h * 7f).toInt() * 13 + 5
        solid(o, b.x0, b.x1, b.y0, b.h, b.z0, b.z1, floatArrayOf(0.035f, 0.035f, 0.045f), true)
        val c = pick(seed, 3)
        val top = b.h; val base = max(b.y0, 0f)
        val rows = max(1, Math.round((top - base) / 2.6f)); val rh = (top - base) / rows
        for ((fi, f) in sides(b.x0, b.x1, b.z0, b.z1).withIndex()) {
            if (f.len < 1f) continue
            val cols = max(1, Math.round(f.len / 2.4f)); val cw = f.len / cols
            for (i in 0 until cols) for (j in 0 until rows) {
                val col = LITE[(TechWall.hash(i + fi * 7, j, seed) * 8).toInt().coerceAtMost(7)]
                val s0 = i * cw + 0.05f; val s1 = (i + 1) * cw - 0.05f; val y0 = base + j * rh + 0.05f; val y1 = base + (j + 1) * rh - 0.05f
                TechWall.quad(o, f, arrayOf(TechWall.p(s0, y0, 0.012f), TechWall.p(s1, y0, 0.012f), TechWall.p(s1, y1, 0.012f), TechWall.p(s0, y1, 0.012f)), 0f, 0f, 1f, col, true)
            }
            TechWall.neon(o, f, 0.15f, f.len - 0.15f, top - 0.35f, top - 0.2f, 0.02f, c)
        }
        return o.data.copyOf(o.n)
    }

    // ---------- cenário cyberpunk: pilares, arcos e cristais (só desenho, sem colisão) ----------
    private fun pick(seed: Int, k: Int) = NEONS[(TechWall.hash(seed, k, 21) * 5).toInt().coerceAtMost(4)]
    private val PSTEEL = arrayOf(floatArrayOf(0.16f, 0.15f, 0.2f), floatArrayOf(0.12f, 0.15f, 0.19f), floatArrayOf(0.19f, 0.14f, 0.17f), floatArrayOf(0.13f, 0.13f, 0.15f))

    /** pilar em degraus que afina para cima: anéis e janelas de neon, antena com luz vermelha */
    private fun pylon(o: TechWall.Out, b: Box, seed: Int) {
        val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f; val w0 = (b.x1 - b.x0) / 2f
        val y0 = b.y0; val h = b.h - b.y0
        val c = pick(seed, 1); val c2 = pick(seed, 2)
        val n = 6
        for (k in 0 until n) {
            val half = w0 * (1f - 0.13f * k)
            val ya = y0 + h * 0.88f * k / n; val yb = y0 + h * 0.88f * (k + 1) / n
            solid(o, cx - half, cx + half, ya, yb, cz - half, cz + half, PSTEEL[(k + (seed and 3)) and 3])
            solid(o, cx - half - 0.03f, cx + half + 0.03f, yb - 0.16f, yb - 0.07f, cz - half - 0.03f, cz + half + 0.03f, if (k % 2 == 0) c else c2, true)
            if (k % 2 == 1) {
                solid(o, cx - half * 0.3f, cx + half * 0.3f, ya + 0.5f, yb - 0.5f, cz - half - 0.025f, cz - half + 0.01f, c2, true)
                solid(o, cx - half * 0.3f, cx + half * 0.3f, ya + 0.5f, yb - 0.5f, cz + half - 0.01f, cz + half + 0.025f, c2, true)
            }
        }
        val top = y0 + h * 0.88f
        solid(o, cx - 0.06f, cx + 0.06f, top, b.h, cz - 0.06f, cz + 0.06f, METAL)
        solid(o, cx - 0.12f, cx + 0.12f, b.h - 0.3f, b.h, cz - 0.12f, cz + 0.12f, RED, true)
    }


    /** arco-portal: dois montantes e uma viga com faixa de luz */
    private fun arch(o: TechWall.Out, b: Box, seed: Int) {
        val c = pick(seed, 3); val t = 0.4f
        val y0 = b.y0; val y1 = b.h; val m = (b.z0 + b.z1) / 2f
        solid(o, b.x0, b.x0 + t, y0, y1, b.z0, b.z1, METAL); solid(o, b.x1 - t, b.x1, y0, y1, b.z0, b.z1, METAL)
        solid(o, b.x0, b.x1, y1 - 0.6f, y1, b.z0, b.z1, METAL)
        solid(o, b.x0 + t, b.x1 - t, y1 - 0.78f, y1 - 0.62f, m - 0.05f, m + 0.05f, c, true)
        solid(o, b.x0 + t, b.x0 + t + 0.07f, y0, y1 - 0.62f, m - 0.05f, m + 0.05f, c, true)
        solid(o, b.x1 - t - 0.07f, b.x1 - t, y0, y1 - 0.62f, m - 0.05f, m + 0.05f, c, true)
    }

    /** cristal flutuante: camadas que crescem e encolhem, as do meio acesas */
    private fun crystal(o: TechWall.Out, b: Box, seed: Int) {
        val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f; val w0 = (b.x1 - b.x0) / 2f
        val y0 = b.y0; val h = b.h - b.y0; val c = pick(seed, 4)
        val n = 7
        for (k in 0 until n) {
            val half = w0 * (1f - Math.abs(k - 3) / 4f)
            solid(o, cx - half, cx + half, y0 + h * k / n, y0 + h * (k + 1) / n - 0.02f, cz - half, cz + half, if (k == 2 || k == 4) c else PSTEEL[k and 3], k == 2 || k == 4)
        }
    }

    // ---------- pedestal de partida (estilo 30): camadas redondas, anéis de neon, disco hexagonal, emissor e oito pilares ----------
    private val TAU = (2.0 * PI).toFloat()

    private fun cyl(o: TechWall.Out, cx: Float, cz: Float, r: Float, y0: Float, y1: Float, c: FloatArray, n: Int, ct: FloatArray) {
        for (i in 0 until n) {
            val a0 = TAU * i / n; val a1 = TAU * (i + 1) / n
            val c0 = cos(a0); val s0 = sin(a0); val c1 = cos(a1); val s1 = sin(a1)
            val x0 = cx + c0 * r; val z0 = cz + s0 * r; val x1 = cx + c1 * r; val z1 = cz + s1 * r
            o.v(x0, y0, z0, c0, 0f, s0, c[0], c[1], c[2]); o.v(x1, y0, z1, c1, 0f, s1, c[0], c[1], c[2]); o.v(x1, y1, z1, c1, 0f, s1, c[0], c[1], c[2])
            o.v(x0, y0, z0, c0, 0f, s0, c[0], c[1], c[2]); o.v(x1, y1, z1, c1, 0f, s1, c[0], c[1], c[2]); o.v(x0, y1, z0, c0, 0f, s0, c[0], c[1], c[2])
            o.v(cx, y1, cz, 0f, 1f, 0f, ct[0], ct[1], ct[2]); o.v(x0, y1, z0, 0f, 1f, 0f, ct[0], ct[1], ct[2]); o.v(x1, y1, z1, 0f, 1f, 0f, ct[0], ct[1], ct[2])
        }
    }

    /** anel plano (r0 a r1) na altura y; com [glow] brilha */
    private fun annulus(o: TechWall.Out, cx: Float, cz: Float, r0: Float, r1: Float, y: Float, c: FloatArray, glow: Boolean, n: Int = 56) {
        if (r1 - r0 < 0.003f) return
        val ny = if (glow) 0f else 1f
        for (i in 0 until n) {
            val a0 = TAU * i / n; val a1 = TAU * (i + 1) / n
            val ax = cx + cos(a0) * r0; val az = cz + sin(a0) * r0; val bx = cx + cos(a0) * r1; val bz = cz + sin(a0) * r1
            val dx = cx + cos(a1) * r0; val dz = cz + sin(a1) * r0; val ex = cx + cos(a1) * r1; val ez = cz + sin(a1) * r1
            o.v(ax, y, az, 0f, ny, 0f, c[0], c[1], c[2]); o.v(bx, y, bz, 0f, ny, 0f, c[0], c[1], c[2]); o.v(ex, y, ez, 0f, ny, 0f, c[0], c[1], c[2])

            o.v(ax, y, az, 0f, ny, 0f, c[0], c[1], c[2]); o.v(ex, y, ez, 0f, ny, 0f, c[0], c[1], c[2]); o.v(dx, y, dz, 0f, ny, 0f, c[0], c[1], c[2])
        }
    }

    /** faixa de luz em volta de um cilindro */
    private fun band(o: TechWall.Out, cx: Float, cz: Float, r: Float, y0: Float, y1: Float, c: FloatArray, n: Int = 56) {
        for (i in 0 until n) {
            val a0 = TAU * i / n; val a1 = TAU * (i + 1) / n
            val x0 = cx + cos(a0) * r; val z0 = cz + sin(a0) * r; val x1 = cx + cos(a1) * r; val z1 = cz + sin(a1) * r
            o.v(x0, y0, z0, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1, y0, z1, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1, y1, z1, 0f, 0f, 0f, c[0], c[1], c[2])
            o.v(x0, y0, z0, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1, y1, z1, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x0, y1, z0, 0f, 0f, 0f, c[0], c[1], c[2])
        }
    }

    /** caixa girada em volta do eixo vertical: eixo [ang] (s) e o perpendicular (t); meias medidas [hw] e [hd] */
    private fun obox(o: TechWall.Out, cx: Float, cz: Float, ang: Float, hw: Float, hd: Float, y0: Float, y1: Float, c: FloatArray, glow: Boolean = false) {
        val tx = cos(ang); val tz = sin(ang); val ux = -tz; val uz = tx
        val cs = floatArrayOf(-hw, hw, hw, -hw); val ct = floatArrayOf(-hd, -hd, hd, hd)
        for (k in 0 until 4) {
            val k2 = (k + 1) and 3
            val ds = cs[k2] - cs[k]; val dt = ct[k2] - ct[k]
            val l = hypot(ds, dt).coerceAtLeast(0.0001f); val ns = dt / l; val nt = -ds / l
            val nx = if (glow) 0f else tx * ns + ux * nt; val nz = if (glow) 0f else tz * ns + uz * nt
            val ax = cx + tx * cs[k] + ux * ct[k]; val az = cz + tz * cs[k] + uz * ct[k]
            val bx = cx + tx * cs[k2] + ux * ct[k2]; val bz = cz + tz * cs[k2] + uz * ct[k2]
            o.v(ax, y0, az, nx, 0f, nz, c[0], c[1], c[2]); o.v(bx, y0, bz, nx, 0f, nz, c[0], c[1], c[2]); o.v(bx, y1, bz, nx, 0f, nz, c[0], c[1], c[2])
            o.v(ax, y0, az, nx, 0f, nz, c[0], c[1], c[2]); o.v(bx, y1, bz, nx, 0f, nz, c[0], c[1], c[2]); o.v(ax, y1, az, nx, 0f, nz, c[0], c[1], c[2])
        }
        val ny = if (glow) 0f else 1f
        val px = FloatArray(4) { cx + tx * cs[it] + ux * ct[it] }; val pz = FloatArray(4) { cz + tz * cs[it] + uz * ct[it] }
        for (i in intArrayOf(0, 1, 2, 0, 2, 3)) o.v(px[i], y1, pz[i], 0f, ny, 0f, c[0], c[1], c[2])
    }


    /** filete de luz no chão, de (x0, z0) a (x1, z1) */
    private fun lineFlat(o: TechWall.Out, x0: Float, z0: Float, x1: Float, z1: Float, y: Float, w: Float, c: FloatArray) {
        val l = hypot(x1 - x0, z1 - z0).coerceAtLeast(0.0001f)
        val px = -(z1 - z0) / l * w / 2f; val pz = (x1 - x0) / l * w / 2f
        o.v(x0 + px, y, z0 + pz, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1 + px, y, z1 + pz, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1 - px, y, z1 - pz, 0f, 0f, 0f, c[0], c[1], c[2])
        o.v(x0 + px, y, z0 + pz, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x1 - px, y, z1 - pz, 0f, 0f, 0f, c[0], c[1], c[2]); o.v(x0 - px, y, z0 - pz, 0f, 0f, 0f, c[0], c[1], c[2])
    }

    /** grade de hexágonos acesos dentro do raio [rMax] */
    private fun hexGrid(o: TechWall.Out, cx: Float, cz: Float, rMax: Float, y: Float, c: FloatArray) {
        val s = 0.62f; val dx = s * sqrt(3f); val dz = s * 1.5f
        val rows = (rMax / dz).toInt() + 2
        for (j in -rows..rows) for (i in -rows..rows) {
            val x = (i + (if ((j and 1) != 0) 0.5f else 0f)) * dx; val z = j * dz
            if (hypot(x, z) > rMax - s) continue
            for (k in 0 until 6) {
                val a0 = (PI / 6.0 + k * PI / 3.0).toFloat(); val a1 = (PI / 6.0 + (k + 1) * PI / 3.0).toFloat()
                lineFlat(o, cx + x + cos(a0) * s, cz + z + sin(a0) * s, cx + x + cos(a1) * s, cz + z + sin(a1) * s, y, 0.05f, c)
            }
        }
    }

    private fun pedestal(o: TechWall.Out, b: Box) {
        val cx = (b.x0 + b.x1) / 2f; val cz = (b.z0 + b.z1) / 2f; val R = (b.x1 - b.x0) / 2f
        val top = b.h; val yb = b.y0
        val bt = top - 0.5f; val t2 = top - 0.3f; val t3 = top - 0.1f
        val r2 = R * 0.72f; val r3 = R * 0.46f; val r4 = R * 0.34f
        val gun = floatArrayOf(0.085f, 0.092f, 0.108f); val gun2 = floatArrayOf(0.055f, 0.06f, 0.075f); val plate = floatArrayOf(0.115f, 0.12f, 0.135f)
        val hexb = floatArrayOf(0.018f, 0.06f, 0.078f)
        val cy = TechWall.CYAN; val mg = MAG
        // corpo, descendo até abaixo da água

        cyl(o, cx, cz, R, yb, bt, gun, 64, plate)
        band(o, cx, cz, R + 0.02f, bt - 0.5f, bt - 0.38f, cy); band(o, cx, cz, R + 0.02f, bt - 0.95f, bt - 0.83f, mg)
        annulus(o, cx, cz, R - 1.1f, R - 0.4f, bt + 0.008f, gun2, false, 64)
        annulus(o, cx, cz, R - 0.36f, R - 0.24f, bt + 0.012f, mg, true, 64)
        // segunda camada
        cyl(o, cx, cz, r2, bt, t2, gun, 56, plate)
        annulus(o, cx, cz, r2 - 0.55f, r2 - 0.18f, t2 + 0.008f, gun2, false, 56)
        annulus(o, cx, cz, r2 - 0.16f, r2 - 0.05f, t2 + 0.012f, mg, true, 56)
        // terceira camada
        cyl(o, cx, cz, r3, t2, t3, gun, 48, plate)
        annulus(o, cx, cz, r3 - 0.4f, r3 - 0.14f, t3 + 0.008f, gun2, false, 48)
        annulus(o, cx, cz, r3 - 0.12f, r3 - 0.03f, t3 + 0.012f, cy, true, 48)
        // disco de grade hexagonal
        cyl(o, cx, cz, r4, t3, top, hexb, 48, hexb)
        hexGrid(o, cx, cz, r4 - 0.2f, top + 0.012f, cy)
        annulus(o, cx, cz, r4 - 0.12f, r4 - 0.02f, top + 0.014f, cy, true, 48)
        // emissor no centro: o personagem nasce aqui
        annulus(o, cx, cz, 0.98f, 1.32f, top + 0.016f, gun2, false, 40)
        annulus(o, cx, cz, 0f, 0.92f, top + 0.02f, floatArrayOf(0.55f, 0.97f, 1f), true, 40)
        annulus(o, cx, cz, 0f, 0.4f, top + 0.024f, floatArrayOf(1f, 1f, 1f), true, 32)
        // anéis de projeção flutuando sobre o emissor
        for (k in 0 until 3) annulus(o, cx, cz, 1.5f - 0.3f * k, 1.6f - 0.3f * k, top + 1.4f + 1.15f * k, cy, true, 40)
        // oito pilares com faixas de luz
        for (k in 0 until 8) {
            val a = (k * PI / 4.0 + PI / 8.0).toFloat(); val pr = r2 - 0.9f
            val px = cx + cos(a) * pr; val pz = cz + sin(a) * pr
            val ang = a + (PI / 2.0).toFloat()
            val col = if (k % 2 == 0) cy else mg
            val ix = -cos(a); val iz = -sin(a)   // para o centro
            obox(o, px, pz, ang, 0.46f, 0.37f, t2, t2 + 0.35f, gun2)
            obox(o, px, pz, ang, 0.34f, 0.26f, t2 + 0.35f, t2 + 5f, gun)
            obox(o, px + ix * 0.272f, pz + iz * 0.272f, ang, 0.07f, 0.02f, t2 + 0.9f, t2 + 4.5f, col, true)

            obox(o, px + ix * 0.272f, pz + iz * 0.272f, ang, 0.22f, 0.02f, t2 + 0.62f, t2 + 0.7f, col, true)
            obox(o, px, pz, ang, 0.36f, 0.28f, t2 + 5f, t2 + 5.12f, col, true)
        }
    }

    // ---------- estilo cyberpunk do mapa Telhados: aço azul-marinho, luz de neon nas bordas, canos e painéis ----------
    private var cyber = false
    private val NAVY = floatArrayOf(0.028f, 0.036f, 0.07f)
    private val NAVY2 = floatArrayOf(0.05f, 0.062f, 0.115f)
    private val NAVY3 = floatArrayOf(0.075f, 0.09f, 0.15f)
    private val CDECK = arrayOf(floatArrayOf(0.06f, 0.072f, 0.115f), floatArrayOf(0.048f, 0.058f, 0.098f), floatArrayOf(0.072f, 0.082f, 0.13f))

    private fun cyberBlock(o: TechWall.Out, b: Box, seed: Int) {
        val y0 = b.y0; val y1 = b.h; val h = y1 - y0
        val a = if (TechWall.hash(seed, 11, 3) < 0.5f) CYAN else MAG
        val c = if (a === CYAN) MAG else CYAN
        val rim = min(0.12f, h * 0.16f); val skirt = min(0.14f, h * 0.14f)
        for ((i, f) in sides(b.x0, b.x1, b.z0, b.z1, 1.2f).withIndex()) {
            val len = f.len
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, y0, BACK), TechWall.p(len, y0, BACK), TechWall.p(len, y1 - 0.005f, BACK), TechWall.p(0f, y1 - 0.005f, BACK)), 0f, 0f, 1f, NAVY)
            if (h > 0.5f && len > 0.5f) {
                val n = max(1, Math.round(len / 2.4f)); val pw = len / n
                for (j in 0 until n) {
                    TechWall.slab(o, f, j * pw + 0.07f, (j + 1) * pw - 0.07f, y0 + skirt + 0.04f, y1 - rim - 0.05f, BACK, 0.012f, if ((i + j) % 2 == 0) NAVY2 else NAVY3, 0.02f)
                    if (h > 1.2f && j > 0) TechWall.neon(o, f, j * pw - 0.012f, j * pw + 0.012f, y0 + skirt + 0.12f, y1 - rim - 0.14f, 0.02f, c)
                }
                // cano horizontal com anéis de luz
                if (h > 0.9f) {
                    val yp = y0 + h * 0.34f
                    TechWall.slab(o, f, 0.04f, len - 0.04f, yp, yp + 0.1f, BACK, 0.03f, NAVY3, 0.04f)
                    var s = 0.4f
                    while (s < len - 0.5f) { TechWall.neon(o, f, s, s + 0.045f, yp + 0.012f, yp + 0.088f, 0.0315f, c); s += 1.2f }
                }
            }
            TechWall.slab(o, f, 0f, len, y0, y0 + skirt, BACK, 0.004f, NAVY2)
            TechWall.neon(o, f, 0.04f, len - 0.04f, y0 + skirt * 0.55f, y0 + skirt * 0.55f + 0.022f, 0.0075f, a)
            TechWall.slab(o, f, 0f, len, y1 - rim, y1 + 0.0015f, BACK, 0.008f, NAVY3, 0.012f)
            TechWall.neon(o, f, 0.025f, len - 0.025f, y1 - rim * 0.66f, y1 - rim * 0.66f + 0.024f, 0.0092f, a)
        }
        // piso: chapas azuladas, borda de luz, faixa de pontos de luz no meio e lâmpadas nos cantos
        val x0 = b.x0; val x1 = b.x1; val z0 = b.z0; val z1 = b.z1
        flat(o, x0, x1, z0, z1, y1 - 0.004f, NAVY)
        val nx = max(1, Math.round((x1 - x0) / 1.25f)); val nz = max(1, Math.round((z1 - z0) / 1.25f))
        for (i in 0 until nx) for (j in 0 until nz) {
            val p0 = x0 + (x1 - x0) * i / nx; val p1 = x0 + (x1 - x0) * (i + 1) / nx
            val q0 = z0 + (z1 - z0) * j / nz; val q1 = z0 + (z1 - z0) * (j + 1) / nz
            val g = min(0.014f, min(p1 - p0, q1 - q0) * 0.08f)
            flat(o, p0 + g, p1 - g, q0 + g, q1 - g, y1, CDECK[(TechWall.hash(i, j, seed + 7) * 3).toInt().coerceAtMost(2)])
        }
        val w = x1 - x0; val d = z1 - z0
        if (w > 1.2f && d > 1.2f) {
            val e = 0.1f; val t = 0.035f; val yy = y1 + 0.003f
            flat(o, x0 + e, x1 - e, z0 + e, z0 + e + t, yy, a, true); flat(o, x0 + e, x1 - e, z1 - e - t, z1 - e, yy, a, true)
            flat(o, x0 + e, x0 + e + t, z0 + e, z1 - e, yy, a, true); flat(o, x1 - e - t, x1 - e, z0 + e, z1 - e, yy, a, true)
            if (w > 3f && d > 3f) {
                val cx = (x0 + x1) / 2f
                var z = z0 + 1.2f
                while (z < z1 - 1.4f) { flat(o, cx - 0.05f, cx + 0.05f, z, z + 0.7f, yy, c, true); z += 1.6f }
            }
            if (w > 2f && d > 2f) for ((px, pz) in listOf(x0 + 0.28f to z0 + 0.28f, x1 - 0.28f to z0 + 0.28f, x0 + 0.28f to z1 - 0.28f, x1 - 0.28f to z1 - 0.28f))
                flat(o, px - 0.07f, px + 0.07f, pz - 0.07f, pz + 0.07f, yy + 0.001f, WARM, true)
        }
        if (y0 > 0.05f) flat(o, x0, x1, z0, z1, y0, NAVY2, down = true)
    }


    // ---------- peças do editor de mapas: cor e textura escolhidas pelo jogador ----------
    private fun glowOf(t: FloatArray) = floatArrayOf(min(1f, t[0] * 1.2f + 0.04f), min(1f, t[1] * 1.2f + 0.04f), min(1f, t[2] * 1.2f + 0.04f))
    private fun shade(t: FloatArray, k: Float, add: Float = 0.01f) = floatArrayOf(t[0] * k + add, t[1] * k + add, t[2] * k + add)

    private fun customBlock(o: TechWall.Out, b: Box, seed: Int) {
        val t = b.tint ?: return
        val tex = b.tex
        val y0 = b.y0; val y1 = b.h; val h = y1 - y0
        val glow = glowOf(t); val dim = shade(t, 0.55f, 0f)
        val dark = shade(t, 0.14f); val mid = shade(t, 0.26f, 0.014f); val lite = shade(t, 0.4f, 0.02f)
        val rim = min(0.12f, h * 0.16f); val skirt = min(0.14f, h * 0.14f)
        for ((i, f) in sides(b.x0, b.x1, b.z0, b.z1, 1.2f).withIndex()) {
            val len = f.len
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, y0, BACK), TechWall.p(len, y0, BACK), TechWall.p(len, y1 - 0.005f, BACK), TechWall.p(0f, y1 - 0.005f, BACK)), 0f, 0f, 1f, dark)
            val dense = len * h < 320f
            if (h > 0.5f && len > 0.5f && dense) {
                when (tex) {
                    0 -> {   // painéis com frestas de luz
                        val n = max(1, Math.round(len / 2.4f)); val pw = len / n
                        for (j in 0 until n) {
                            TechWall.slab(o, f, j * pw + 0.07f, (j + 1) * pw - 0.07f, y0 + skirt + 0.04f, y1 - rim - 0.05f, BACK, 0.012f, if ((i + j) % 2 == 0) mid else lite, 0.02f)
                            if (h > 1.2f && j > 0) TechWall.neon(o, f, j * pw - 0.012f, j * pw + 0.012f, y0 + skirt + 0.12f, y1 - rim - 0.14f, 0.02f, dim)
                        }
                    }
                    1 -> {   // liso, com uma faixa de luz no meio
                        TechWall.slab(o, f, 0.05f, len - 0.05f, y0 + skirt + 0.04f, y1 - rim - 0.05f, BACK, 0.01f, mid, 0.02f)
                        if (h > 0.9f) TechWall.neon(o, f, 0.1f, len - 0.1f, y0 + h * 0.5f - 0.02f, y0 + h * 0.5f + 0.02f, 0.016f, dim)
                    }
                    2 -> {   // listras verticais
                        var s = 0.1f
                        while (s + 0.25f < len - 0.1f) {
                            TechWall.slab(o, f, s, s + 0.25f, y0 + skirt + 0.04f, y1 - rim - 0.05f, BACK, 0.012f, lite, 0.015f)
                            if (h > 0.9f) TechWall.neon(o, f, s + 0.1f, s + 0.15f, y0 + skirt + 0.1f, y1 - rim - 0.1f, 0.02f, dim)
                            s += 0.55f
                        }
                    }
                    else -> {   // grade de luzes (janelinhas)
                        TechWall.slab(o, f, 0.05f, len - 0.05f, y0 + skirt + 0.04f, y1 - rim - 0.05f, BACK, 0.008f, mid, 0.01f)
                        var yy = y0 + skirt + 0.25f
                        var row = 0
                        while (yy + 0.28f < y1 - rim - 0.15f) {
                            var s = 0.25f; var col = 0
                            while (s + 0.3f < len - 0.2f) {
                                if (TechWall.hash(col + i * 53, row, seed) < 0.62f) {
                                    val e = 0.55f + 0.45f * TechWall.hash(row, col, seed + 3)
                                    TechWall.neon(o, f, s, s + 0.3f, yy, yy + 0.28f, 0.02f, floatArrayOf(glow[0] * e, glow[1] * e, glow[2] * e))
                                }
                                s += 0.5f; col++
                            }
                            yy += 0.5f; row++
                        }
                    }
                }
            }
            TechWall.slab(o, f, 0f, len, y0, y0 + skirt, BACK, 0.004f, mid)
            TechWall.neon(o, f, 0.04f, len - 0.04f, y0 + skirt * 0.55f, y0 + skirt * 0.55f + 0.022f, 0.0075f, glow)
            TechWall.slab(o, f, 0f, len, y1 - rim, y1 + 0.0015f, BACK, 0.008f, lite, 0.012f)
            TechWall.neon(o, f, 0.025f, len - 0.025f, y1 - rim * 0.66f, y1 - rim * 0.66f + 0.024f, 0.0092f, glow)
        }
        // topo
        val x0 = b.x0; val x1 = b.x1; val z0 = b.z0; val z1 = b.z1
        flat(o, x0, x1, z0, z1, y1 - 0.004f, dark)
        val nx = max(1, min(60, Math.round((x1 - x0) / 1.25f))); val nz = max(1, min(60, Math.round((z1 - z0) / 1.25f)))
        for (i in 0 until nx) for (j in 0 until nz) {
            val p0 = x0 + (x1 - x0) * i / nx; val p1 = x0 + (x1 - x0) * (i + 1) / nx
            val q0 = z0 + (z1 - z0) * j / nz; val q1 = z0 + (z1 - z0) * (j + 1) / nz
            val g = min(0.014f, min(p1 - p0, q1 - q0) * 0.08f)
            val c = if (tex == 2 && (i + j) % 2 == 0) lite else if (tex == 3) mid else if (TechWall.hash(i, j, seed + 7) < 0.5f) mid else shade(t, 0.2f, 0.012f)
            flat(o, p0 + g, p1 - g, q0 + g, q1 - g, y1, c)
        }
        val w = x1 - x0; val d = z1 - z0
        if (w > 1.2f && d > 1.2f) {
            val e = 0.1f; val th = 0.035f; val yy = y1 + 0.003f
            flat(o, x0 + e, x1 - e, z0 + e, z0 + e + th, yy, glow, true); flat(o, x0 + e, x1 - e, z1 - e - th, z1 - e, yy, glow, true)
            flat(o, x0 + e, x0 + e + th, z0 + e, z1 - e, yy, glow, true); flat(o, x1 - e - th, x1 - e, z0 + e, z1 - e, yy, glow, true)
        }
        if (y0 > 0.05f) flat(o, x0, x1, z0, z1, y0, dark, down = true)
    }

    /** conduto: tubo escuro com anéis de luz ao comprido */
    private fun conduit(o: TechWall.Out, b: Box, seed: Int) {
        val c = pick(seed, 6)
        val w = b.x1 - b.x0; val d = b.z1 - b.z0; val hh = b.h - b.y0
        solid(o, b.x0, b.x1, b.y0, b.h, b.z0, b.z1, NAVY3)
        val e = 0.025f
        if (hh > max(w, d)) {
            var y = b.y0 + 0.5f
            while (y < b.h - 0.2f) { solid(o, b.x0 - e, b.x1 + e, y, y + 0.07f, b.z0 - e, b.z1 + e, c, true); y += 1.1f }
        } else if (w >= d) {
            var x = b.x0 + 0.4f
            while (x < b.x1 - 0.2f) { solid(o, x, x + 0.07f, b.y0 - e, b.h + e, b.z0 - e, b.z1 + e, c, true); x += 1.1f }
        } else {
            var z = b.z0 + 0.4f
            while (z < b.z1 - 0.2f) { solid(o, b.x0 - e, b.x1 + e, b.y0 - e, b.h + e, z, z + 0.07f, c, true); z += 1.1f }
        }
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
                if (r < 0.12f) flat(o, a + 0.15f, b - 0.15f, c + 0.1f, c + 0.15f, y + 0.002f, accent)
                else if (r < 0.32f) { var z = c + 0.18f; while (z < e - 0.2f) { flat(o, a + 0.18f, b - 0.18f, z, z + 0.035f, y + 0.002f, DARK); z += 0.1f } }
            }
        }
    }

    /** bloco cheio (plataformas, degraus, prédios, muretas) */
    private fun block(o: TechWall.Out, b: Box, seed: Int) {
        val y0 = b.y0; val y1 = b.h; val h = y1 - y0
        val rim = min(0.09f, h * 0.14f); val skirt = min(0.13f, h * 0.14f)
        val other = NEONS[(TechWall.hash(seed, 9, 4) * 5).toInt().coerceAtMost(4)]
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
            TechWall.slab(o, f, 0f, len, y1 - rim, y1 + 0.0015f, BACK, 0.008f, YPAINT, 0.012f)
            TechWall.neon(o, f, 0.025f, len - 0.025f, y1 - rim * 0.6f, y1 - rim * 0.6f + 0.01f, 0.0092f, YELLOW)
            // listras de aviso nas muretas
            if (h < 1.2f && len > 2f) hazardStripes(o, f, len * 0.5f - 0.45f, len * 0.5f + 0.45f, y0 + skirt + 0.04f, y0 + skirt + 0.1f, 0.002f)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, y1, seed + 7, YPAINT)
        if (y0 > 0.05f) flat(o, b.x0, b.x1, b.z0, b.z1, y0, PLATES[2], down = true)
    }

    private fun hazardStripes(o: TechWall.Out, f: TechWall.Face, s0: Float, s1: Float, y0: Float, y1: Float, d: Float) {
        val k = (y1 - y0) * 0.8f
        var s = s0
        while (s + k + 0.06f <= s1) {
            TechWall.quad(o, f, arrayOf(TechWall.p(s, y0, d), TechWall.p(s + 0.06f, y0, d), TechWall.p(s + 0.06f + k, y1, d), TechWall.p(s + k, y1, d)), 0f, 0f, 1f, YPAINT, false, false)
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
        for (e in floatArrayOf(b.x0 + 0.12f, b.x1 - 0.2f)) { tube(e, e + 0.08f, 1.25f, YELLOW, true) }
        for (e in floatArrayOf(b.x0 + len * 0.5f - 0.02f)) tube(e, e + 0.04f, 1.08f, RED, true)
    }

    /** cerca: quadro de metal com alambrado (dá para ver através) e o alto amarelo */
    private fun fence(o: TechWall.Out, b: Box) {
        val x0 = b.x0; val x1 = b.x1; val z0 = b.z0; val z1 = b.z1; val h = b.h; val zm = (z0 + z1) / 2f
        solid(o, x0, x1, h - 0.085f, h, z0, z1, YPAINT)
        solid(o, x0, x1, 0.06f, 0.15f, z0 + 0.01f, z1 - 0.01f, METAL)
        for (f in listOf(face(x0, z0 - 0.0015f, x1, z0 - 0.0015f, 0f, -1f), face(x1, z1 + 0.0015f, x0, z1 + 0.0015f, 0f, 1f))) {
            TechWall.neon(o, f, 0.03f, f.len - 0.03f, h - 0.05f, h - 0.04f, 0f, YELLOW)
            if (h > 0.8f) for (i in 0..1) TechWall.neon(o, f, if (i == 0) 0.015f else f.len - 0.045f, if (i == 0) 0.045f else f.len - 0.015f, h - 0.3f, h - 0.12f, 0f, RED)
        }
        val n = max(2, Math.round((x1 - x0) / 0.95f))
        for (i in 0..n) { val x = x0 + (x1 - x0 - 0.06f) * i / n; solid(o, x, x + 0.06f, 0f, h - 0.085f, z0 + 0.008f, z1 - 0.008f, METAL) }
        var y = 0.27f
        while (y < h - 0.13f) { solid(o, x0, x1, y, y + 0.012f, zm - 0.008f, zm + 0.008f, STEEL); y += 0.17f }
        var x = x0 + 0.17f
        while (x < x1 - 0.1f) { solid(o, x, x + 0.011f, 0.15f, h - 0.085f, zm - 0.006f, zm + 0.006f, STEEL); x += 0.17f }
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
                val pick = TechWall.hash(i, j, seed)
                val col = if (wood) METAL else if (pick < 0.22f) PAINTS[(seed and 0x7fff) % PAINTS.size] else PLATES[(pick * 4).toInt().coerceAtMost(3)]
                TechWall.slab(o, f, a + 0.008f, e - 0.008f, c + 0.008f, d - 0.008f, -0.012f, 0f, col, 0.008f)
                val r = TechWall.hash(i, j, seed + 3)
                if (!wood && e - a > 0.3f && d - c > 0.3f && r < 0.4f) {
                    if (r < 0.07f) TechWall.glyphs(o, f, a + 0.08f, e - 0.06f, c + 0.14f, c + 0.32f, 0.0012f, seed + i * 7 + j, if (r < 0.035f) CYAN else RED, true)
                    else if (r < 0.26f) TechWall.glyphs(o, f, a + 0.08f, e - 0.08f, d - 0.2f, d - 0.1f, 0.0012f, seed + i * 5 + j, STENCIL, false)
                }
            }
            if (wood) {   // peitoril: borda de aviso
                TechWall.neon(o, f, 0.02f, f.len - 0.02f, y1 - 0.04f, y1 - 0.02f, 0.0015f, YELLOW)
                if (y1 - y0 > 0.5f) hazardStripes(o, f, 0.08f, f.len - 0.06f, y1 - 0.17f, y1 - 0.09f, 0.0015f)
            }
        }
        // alto do muro
        if (y1 > 2.5f) for (f in listOf(face(x0, b.z0 - 0.004f, x1, b.z0 - 0.004f, 0f, -1f), face(x1, b.z1 + 0.004f, x0, b.z1 + 0.004f, 0f, 1f))) TechWall.neon(o, f, 0.02f, f.len - 0.02f, y1 - 0.06f, y1 - 0.035f, 0f, RED)
    }

    /** tablado do buraco: piso de chapas, lados e fundo */
    private fun slabDeck(o: TechWall.Out, b: Box, seed: Int) {
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            TechWall.quad(o, f, arrayOf(TechWall.p(0f, b.y0, -0.012f), TechWall.p(f.len, b.y0, -0.012f), TechWall.p(f.len, b.h - 0.005f, -0.012f), TechWall.p(0f, b.h - 0.005f, -0.012f)), 0f, 0f, 1f, DARK)
            TechWall.slab(o, f, 0f, f.len, b.y0, b.h + 0.0012f, -0.012f, 0f, PLATES[2], 0.006f)
            TechWall.neon(o, f, 0.05f, f.len - 0.05f, b.h - 0.08f, b.h - 0.062f, 0.0012f, YELLOW)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, b.h, seed, YPAINT)
        flat(o, b.x0, b.x1, b.z0, b.z1, b.y0, PLATES[2], down = true)
    }

    /** toco para saltar num pé só: pilar com o alto aceso */
    private fun stilt(o: TechWall.Out, b: Box) {
        val h = b.h
        solid(o, b.x0 + 0.03f, b.x1 - 0.03f, b.y0, h - 0.09f, b.z0 + 0.03f, b.z1 - 0.03f, METAL)
        solid(o, b.x0, b.x1, h - 0.09f, h - 0.002f, b.z0, b.z1, STEEL)
        solid(o, b.x0, b.x1, 0f, 0.07f, b.z0, b.z1, DARK)
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, h - 0.065f, h - 0.04f, 0.0015f, YELLOW)
            TechWall.neon(o, f, f.len / 2 - 0.008f, f.len / 2 + 0.008f, 0.14f, h - 0.17f, -0.028f, CYAN)
        }
        flat(o, b.x0 + 0.04f, b.x1 - 0.04f, b.z0 + 0.04f, b.z1 - 0.04f, h, PLATES[3])
        for (z in floatArrayOf(b.z0 + 0.07f, b.z1 - 0.085f)) flat(o, b.x0 + 0.08f, b.x1 - 0.08f, z, z + 0.015f, h + 0.001f, YPAINT)
    }

    /** barra baixa do deslize: viga com listras de aviso e luz embaixo */
    private fun hazard(o: TechWall.Out, b: Box, seed: Int) {
        solid(o, b.x0, b.x1, b.y0, b.h - 0.004f, b.z0, b.z1, METAL)
        for (f in sides(b.x0, b.x1, b.z0, b.z1)) {
            val hh = b.h - b.y0
            TechWall.slab(o, f, 0f, f.len, b.h - 0.08f, b.h + 0.0015f, -0.03f, 0.006f, STEEL, 0.01f)
            TechWall.slab(o, f, 0f, f.len, b.y0, b.y0 + 0.08f, -0.03f, 0.006f, DARK, 0.01f)
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, b.y0 + 0.022f, b.y0 + 0.044f, 0.0072f, RED)
            TechWall.neon(o, f, 0.02f, f.len - 0.02f, b.h - 0.052f, b.h - 0.034f, 0.0072f, YELLOW)
            if (f.len > 0.6f) hazardStripes(o, f, 0.1f, f.len - 0.08f, b.y0 + hh * 0.32f, b.y0 + hh * 0.7f, 0.0015f)
        }
        deck(o, b.x0, b.x1, b.z0, b.z1, b.h, seed, YPAINT)
        flat(o, b.x0 + 0.1f, b.x1 - 0.1f, (b.z0 + b.z1) / 2 - 0.012f, (b.z0 + b.z1) / 2 + 0.012f, b.y0 - 0.0015f, RED, true)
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
        for (x in floatArrayOf(b.x0 + 0.04f, b.x1 - 0.09f)) flat(o, x, x + 0.05f, b.z0, b.z1, b.h, YELLOW, true)
        var x = b.x0 + 0.5f
        while (x < b.x1 - 0.4f) { flat(o, x, x + 0.012f, b.z0 + 0.1f, b.z1 - 0.1f, b.h - 0.001f, floatArrayOf(0.16f, 0.16f, 0.15f), true); x += 0.5f }
        chevrons(o, (b.x0 + b.x1) / 2, (b.x1 - b.x0) * 0.22f, b.z0 + 0.5f, b.z1 - 0.3f, b.h + 0.001f, 1.6f, floatArrayOf(0.72f, 0.6f, 0.04f))
    }

    /** a rampa, montada deitada (o giro vem depois) */
    private fun ramp(o: TechWall.Out, b: Box) {
        solid(o, b.x0, b.x1, b.y0, b.h - 0.004f, b.z0, b.z1, METAL)
        flat(o, b.x0 + 0.02f, b.x1 - 0.02f, b.z0, b.z1, b.h - 0.002f, GLOSS)
        for (x in floatArrayOf(b.x0 + 0.05f, b.x1 - 0.11f)) flat(o, x, x + 0.06f, b.z0 + 0.04f, b.z1 - 0.04f, b.h, YELLOW, true)
        var z = b.z0 + 1.0f
        while (z < b.z1 - 0.2f) { flat(o, b.x0 + 0.14f, b.x1 - 0.14f, z, z + 0.014f, b.h - 0.001f, floatArrayOf(0.2f, 0.19f, 0.17f), true); z += 1.0f }
        chevrons(o, (b.x0 + b.x1) / 2, (b.x1 - b.x0) * 0.2f, b.z0 + 0.35f, b.z1 - 0.15f, b.h + 0.001f, 1.15f, floatArrayOf(0.72f, 0.6f, 0.04f))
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
    /** cor da fumaça no horizonte (o chão desbota para ela) e do céu lá em cima; iguais às do sombreador */
    private val HAZE = floatArrayOf(0.15f, 0.083f, 0.062f)
    val ZENITH = floatArrayOf(0.016f, 0.03f, 0.047f)

    /**
     * Céu poluído e megaprédios ao longe, em volta da câmera (desenhados primeiro, sem profundidade).
     * Cada vértice: posição, normal zerada e cor.
     */
    fun skyline(towers: Boolean = true): FloatArray {
        val o = TechWall.Out()
        val tau = 2 * PI.toFloat()
        fun mix(a: FloatArray, b: FloatArray, k: Float) = floatArrayOf(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)
        fun v(a: Float, r: Float, y: Float, c: FloatArray) = o.v(cos(a) * r, y, sin(a) * r, 0f, 0f, 0f, c[0], c[1], c[2])
        fun band(a0: Float, a1: Float, r: Float, y0: Float, y1: Float, c0: FloatArray, c1: FloatArray = c0) {
            v(a0, r, y0, c0); v(a1, r, y0, c0); v(a1, r, y1, c1); v(a0, r, y0, c0); v(a1, r, y1, c1); v(a0, r, y1, c1)
        }
        val ys = floatArrayOf(-12f, 0f, 5f, 13f, 27f, 44f, 64f)
        val n = 60
        for (i in 0 until n) {
            val a0 = i * tau / n; val a1 = (i + 1) * tau / n
            // o clarão laranja é mais forte de um lado da cidade
            fun glow(a: Float) = 0.75f + 0.45f * max(0f, cos(a - 1.2f))
            val base = arrayOf(HAZE, HAZE, floatArrayOf(0.4f, 0.17f, 0.075f), floatArrayOf(0.27f, 0.125f, 0.1f), floatArrayOf(0.09f, 0.075f, 0.095f), floatArrayOf(0.028f, 0.045f, 0.068f), ZENITH)
            for (k in 0 until ys.size - 1) {
                fun col(j: Int, a: Float) = if (j == 2 || j == 3) mix(HAZE, base[j], glow(a)) else base[j]
                v(a0, 112f, ys[k], col(k, a0)); v(a1, 112f, ys[k], col(k, a1)); v(a1, 112f, ys[k + 1], col(k + 1, a1))
                v(a0, 112f, ys[k], col(k, a0)); v(a1, 112f, ys[k + 1], col(k + 1, a1)); v(a0, 112f, ys[k + 1], col(k + 1, a0))
            }
        }
        // três fileiras de torres, as de trás mais apagadas pela fumaça
        val radius = floatArrayOf(108f, 96f, 82f)
        val body = arrayOf(floatArrayOf(0.17f, 0.095f, 0.085f), floatArrayOf(0.085f, 0.062f, 0.072f), floatArrayOf(0.032f, 0.032f, 0.042f))
        val strength = floatArrayOf(0.35f, 0.55f, 0.8f)
        for (layer in 0..(if (towers) 2 else -1)) {
            val r = radius[layer]
            var a = layer * 0.021f; var i = 0
            while (a < tau - 0.02f) {
                i++
                val h1 = TechWall.hash(i, layer, 301); val h2 = TechWall.hash(i, layer, 302); val h3 = TechWall.hash(i, layer, 303); val h4 = TechWall.hash(i, layer, 304)
                val a1 = min(a + (4.5f + 8f * h1) / r, tau)
                val top = when (layer) { 0 -> 16f + 30f * h2 * h2; 1 -> 9f + 24f * h2 * h2 + (if (h3 < 0.1f) 14f else 0f); else -> 3.5f + 11f * h2 * h2 + (if (h3 > 0.92f) 12f else 0f) }
                val dark = body[layer]
                fun tint(c: FloatArray, k: Float) = mix(dark, c, k * strength[layer])
                // torre em degraus, afinando para cima
                var y = -4f; var s0 = a; var s1 = a1
                val tiers = if (top > 15f) 3 else if (top > 8f) 2 else 1
                for (t in 0 until tiers) {
                    val yy = if (t == tiers - 1) top else top * (0.5f + 0.22f * t + 0.08f * h4)
                    if (t == 0) {   // o pé some na fumaça até acima da linha do horizonte, para emendar com o chão
                        val m0 = min(2.6f, yy); val m1 = min(9f, yy)
                        band(s0, s1, r, y, m0, HAZE); band(s0, s1, r, m0, m1, HAZE, dark); band(s0, s1, r, m1, yy, dark)
                    } else band(s0, s1, r, y, yy, dark)
                    band(s0 - 0.25f / r, s1 + 0.25f / r, r - 0.04f, yy - 0.28f, yy, mix(dark, HAZE, 0.55f))
                    // janelas: fileiras quentes, em trechos
                    val warm = if (h4 < 0.68f) WARM else if (h4 < 0.86f) CYAN else RED
                    val cols = max(2, ((s1 - s0) * r / 0.8f).toInt())
                    var wy = max(y + 0.9f, 1.6f); var row = 0
                    while (wy < yy - 0.8f) {
                        var c = 0
                        while (c < cols) {
                            val q = TechWall.hash(i * 61 + c, row * 7 + t, 310 + layer)
                            val run = 1 + (q * 17f).toInt() % 3
                            if (q < 0.3f) {
                                val e0 = s0 + (s1 - s0) * (c + 0.2f) / cols; val e1 = s0 + (s1 - s0) * min(cols.toFloat(), c + run - 0.15f) / cols
                                band(e0, e1, r - 0.06f, wy, wy + 0.24f, tint(warm, 0.3f + 3.2f * q))
                            }
                            c += run
                        }
                        wy += 0.82f; row++
                    }
                    y = yy; val shrink = (s1 - s0) * (0.12f + 0.1f * h3); s0 += shrink; s1 -= shrink * (0.5f + h1)
                    if (s1 - s0 < 1f / r) { s0 -= shrink * 0.6f; s1 += shrink * 0.6f }
                }
                // antena com luz de obstáculo
                if (h3 > 0.6f && layer < 2) {
                    val m = (s0 + s1) / 2
                    band(m, m + 0.16f / r, r, top, top + 4.5f * h1 + 1f, dark)
                    band(m - 0.12f / r, m + 0.3f / r, r - 0.08f, top + 4.5f * h1 + 1f, top + 4.5f * h1 + 1.35f, tint(RED, 1.2f))
                }
                // outdoor: painel colorido com letras inventadas
                if (layer > 0 && h4 > 0.55f && top > 8f && (a1 - a) * r > 5.5f) {
                    val vertical = h1 < 0.4f
                    val c = if (h2 < 0.34f) RED else if (h2 < 0.67f) CYAN else YELLOW
                    val w = (if (vertical) 1.5f else 4.4f) / r; val ht = if (vertical) 6.5f else 2.4f
                    val p0 = a + (a1 - a - w) * (0.2f + 0.6f * h3); val y0 = min(top * 0.34f + 2f, top - ht - 0.8f)
                    band(p0 - 0.14f / r, p0 + w + 0.14f / r, r - 0.12f, y0 - 0.14f, y0 + ht + 0.14f, tint(c, 0.9f))
                    band(p0, p0 + w, r - 0.18f, y0, y0 + ht, tint(c, 0.22f))
                    val gx = if (vertical) 1 else 3; val gy = if (vertical) 4 else 1
                    for (u in 0 until gx) for (q in 0 until gy) {
                        val bits = (TechWall.hash(i * 13 + u, q, 330 + layer) * 63f).toInt() or 9
                        val cw = w / gx; val ch = ht / gy
                        val x0 = p0 + cw * (u + 0.2f); val x1 = p0 + cw * (u + 0.8f); val b0 = y0 + ch * (q + 0.18f); val b1 = y0 + ch * (q + 0.82f)
                        val tx = (x1 - x0) * 0.2f; val ty = (b1 - b0) * 0.16f; val lit = tint(if (c === YELLOW) STENCIL else c, 1.25f); val rr = r - 0.24f
                        if (bits and 1 != 0) band(x0, x1, rr, b1 - ty, b1, lit)
                        if (bits and 2 != 0) band(x0, x1, rr, b0, b0 + ty, lit)
                        if (bits and 4 != 0) band(x0, x0 + tx, rr, b0, b1, lit)
                        if (bits and 8 != 0) band(x1 - tx, x1, rr - 0.01f, b0, b1, lit)
                        if (bits and 16 != 0) band(x0, x1, rr - 0.02f, (b0 + b1 - ty) / 2, (b0 + b1 + ty) / 2, lit)
                    }
                }
                // passarela até o vizinho
                if (layer == 1 && h2 > 0.45f && h1 > 0.5f) { val by = 3f + 6f * h3; band(a1 - 0.3f / r, a1 + 3f / r, r + 0.2f, by, by + 0.7f, dark); band(a1, a1 + 2.6f / r, r + 0.14f, by + 0.25f, by + 0.4f, tint(WARM, 0.5f)) }
                a = a1 + 0.3f * h3 / r
            }
        }
        // carros voadores: riscos de luz no céu
        if (towers) for (i in 0 until 14) {
            val a = TechWall.hash(i, 1, 401) * tau; val y = 19f + 20f * TechWall.hash(i, 2, 401); val len = (1.2f + 3f * TechWall.hash(i, 3, 401)) / 80f
            val c = if (i % 2 == 0) RED else WARM
            band(a, a + len, 80f, y, y + 0.09f, ZENITH, mix(ZENITH, c, 0.8f)); band(a + len, a + len + 0.35f / 80f, 80f, y - 0.03f, y + 0.14f, mix(ZENITH, c, 1f))
        }
        return o.data.copyOf(o.n)
    }
}
