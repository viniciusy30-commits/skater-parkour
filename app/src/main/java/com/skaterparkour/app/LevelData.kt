package com.skaterparkour.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import kotlin.math.*

/** Tipos de peça do editor de mapas. */
object K {
    const val BLOCO = 0; const val PAREDE = 1; const val MURETA = 2; const val PILAR = 3
    const val RAMPA = 4; const val BARRA = 5; const val ESCORREGA = 6; const val PISCINA = 7
    val NOMES = arrayOf("BLOCO", "PAREDE", "MURETA", "PILAR", "RAMPA", "BARRA", "ESCORREGA", "PISCINA")
    val FORMAS = arrayOf("RETANGULO", "ESCADA", "SALA", "EM L")
    val TEXTURAS = arrayOf("PAINEIS", "LISO", "LISTRAS", "GRADE")
    /** cores prontas (neon) para escolher no editor */
    val CORES = intArrayOf(
        0xff2de2ff.toInt(), 0xffff3df0.toInt(), 0xffffd23d.toInt(), 0xff39ff88.toInt(), 0xffff6a2d.toInt(), 0xffb070ff.toInt(),
        0xffff3d4d.toInt(), 0xff3d7bff.toInt(), 0xffe8e8f0.toInt(), 0xff8a8fa8.toInt(), 0xff7a4a2a.toInt(), 0xff2a2f45.toInt())
}

/** Uma peça do mapa: (x, z) é o meio; [w] vai no eixo X, [d] no eixo Z, [h] é a altura do topo e [y0] a altura da base. */
class LBlock(
    var kind: Int, var x: Float, var z: Float, var w: Float, var d: Float, var h: Float,
    var y0: Float = 0f, var color: Int = K.CORES[0], var tex: Int = 0, var shape: Int = 0, var rot: Int = 0, var ang: Float = 0f
) {
    fun copy() = LBlock(kind, x, z, w, d, h, y0, color, tex, shape, rot, ang)

    /** a forma só vale para blocos e paredes */
    fun hasShape() = kind == K.BLOCO || kind == K.PAREDE

    private fun degraus(): Int = kotlin.math.max(1, kotlin.math.round((h - y0) / 0.2f).toInt())
    /** a peça em forma de ESCADA como escada animada; null se a peça for outra coisa */
    fun escada(): Escada? {
        if (kind == K.RAMPA || kind == K.BARRA || !hasShape() || shape != 1 || h - y0 < 0.3f) return null
        val dx = when (rot and 3) { 1 -> 1f; 3 -> -1f; else -> 0f }
        val dz = when (rot and 3) { 0 -> 1f; 2 -> -1f; else -> 0f }
        val n = degraus(); val meio = n * Escada.PISADA / 2f
        return EscadaReta(x - dx * meio, z - dz * meio, dx, dz, y0, n, (h - y0) / n, w / 2f)
    }

    /** caixas que formam a peça: x0, x1, z0, z1, topo, base */
    fun parts(): List<FloatArray> {
        val out = ArrayList<FloatArray>()
        val hw = w / 2f; val hd = d / 2f
        when (kind) {
            K.RAMPA -> { out.add(floatArrayOf(x - hw, x + hw, z - h / 2f, z + h / 2f, h, 0f)); return out }
            K.BARRA -> { out.add(floatArrayOf(x - hw, x + hw, z - 0.1f, z + 0.1f, h, h - 0.1f)); return out }
            else -> {}
        }
        if (ang != 0f && shape == 0 && (kind == K.BLOCO || kind == K.PAREDE || kind == K.MURETA || kind == K.PILAR)) return rotParts()
        if (!hasShape() || shape == 0) { out.add(floatArrayOf(x - hw, x + hw, z - hd, z + hd, h, y0)); return out }
        fun add(lx0: Float, lx1: Float, lz0: Float, lz1: Float, top: Float, base: Float) {
            var a0 = lx0; var a1 = lx1; var b0 = lz0; var b1 = lz1
            when (rot and 3) {
                1 -> { a0 = lz0; a1 = lz1; b0 = -lx1; b1 = -lx0 }
                2 -> { a0 = -lx1; a1 = -lx0; b0 = -lz1; b1 = -lz0 }
                3 -> { a0 = -lz1; a1 = -lz0; b0 = lx0; b1 = lx1 }
            }
            out.add(floatArrayOf(x + a0, x + a1, z + b0, z + b1, top, base))
        }
        when (shape) {
            1 -> {
                // degraus na medida das animações: o comprimento da escada sai da altura
                val n = degraus(); val meio = n * Escada.PISADA / 2f
                for (i in 0 until n) add(-hw, hw, -meio + i * Escada.PISADA, -meio + (i + 1) * Escada.PISADA, y0 + (h - y0) * (i + 1) / n, y0)
            }
            2 -> {
                val t = min(0.5f, min(hw, hd)); val g = min(1.5f, hw * 0.5f)
                add(-hw, hw, hd - t, hd, h, y0)
                add(-hw, -hw + t, -hd + t, hd - t, h, y0)
                add(hw - t, hw, -hd + t, hd - t, h, y0)
                add(-hw, -g, -hd, -hd + t, h, y0)
                add(g, hw, -hd, -hd + t, h, y0)
            }
            3 -> {
                add(-hw, hw, -hd, -hd + d * 0.4f, h, y0)
                add(-hw, -hw + w * 0.4f, -hd + d * 0.4f, hd, h, y0)
            }
            else -> add(-hw, hw, -hd, hd, h, y0)
        }
        return out
    }

    /** peça girada em qualquer ângulo: o jogo só tem caixas retas, então vira uma fileira de caixas pequenas ao longo do comprimento (escada fina) */
    private fun rotParts(): List<FloatArray> {
        val out = ArrayList<FloatArray>()
        val ca = cos(ang); val sa = sin(ang)
        val step = max(0.35f, w / 80f)
        val n = ceil(w / step).toInt().coerceIn(1, 80)
        val sl = w / n
        for (i in 0 until n) {
            val lx = -w / 2f + sl * (i + 0.5f)
            val px = x + lx * ca; val pz = z + lx * sa
            val hx = abs(ca) * sl / 2f + abs(sa) * d / 2f
            val hz = abs(sa) * sl / 2f + abs(ca) * d / 2f
            out.add(floatArrayOf(px - hx, px + hx, pz - hz, pz + hz, h, y0))
        }
        return out
    }

    /** retângulo que envolve a peça: x0, x1, z0, z1 */
    fun bbox(): FloatArray {
        var x0 = 1e9f; var x1 = -1e9f; var z0 = 1e9f; var z1 = -1e9f
        for (p in parts()) { x0 = min(x0, p[0]); x1 = max(x1, p[1]); z0 = min(z0, p[2]); z1 = max(z1, p[3]) }
        return floatArrayOf(x0, x1, z0, z1)
    }
}

class LPoint(var x: Float, var z: Float, var y: Float = 0f, var yaw: Float = 0f)

/** Gatilho de inimigos: ao chegar perto de ([x], [z]) vêm as rodadas, cada uma com (sentinelas, brutamontes). */
class LWave(var x: Float, var z: Float, var y: Float = 0f, var r: Float = 8f, var lock: Boolean = false,
            val rounds: ArrayList<IntArray> = arrayListOf(intArrayOf(2, 0))) {
    fun copy(): LWave { val l = ArrayList<IntArray>(); for (q in rounds) l.add(q.copyOf()); return LWave(x, z, y, r, lock, l) }
}

class LLevel {
    var name = "Meu mapa"
    /** 0 = chão, 1 = água embaixo de tudo (cair volta ao checkpoint) */
    var floor = 0
    var border = true
    var sizeW = 70f; var sizeD = 120f
    var wallColor = K.CORES[1]
    val blocks = ArrayList<LBlock>()
    val cps = ArrayList<LPoint>()
    var spawn = LPoint(0f, -55f, 0f, 0f)
    var goal: LPoint? = null
    var goalR = 4f
    /** cenário desenhado por malha pronta (assets); vazio = só caixas do editor */
    var mesh = ""
    val waves = ArrayList<LWave>()

    fun toJson(): JSONObject {
        val o = JSONObject()
        o.put("name", name); o.put("floor", floor); o.put("border", border)
        if (mesh.isNotEmpty()) o.put("mesh", mesh)
        o.put("sizeW", sizeW.toDouble()); o.put("sizeD", sizeD.toDouble()); o.put("wallColor", wallColor)
        val ba = JSONArray()
        for (b in blocks) {
            val j = JSONObject()
            j.put("k", b.kind); j.put("x", b.x.toDouble()); j.put("z", b.z.toDouble()); j.put("w", b.w.toDouble()); j.put("d", b.d.toDouble())
            j.put("h", b.h.toDouble()); j.put("y0", b.y0.toDouble()); j.put("c", b.color); j.put("t", b.tex); j.put("s", b.shape); j.put("r", b.rot); if (b.ang != 0f) j.put("a", b.ang.toDouble())
            ba.put(j)
        }
        o.put("blocks", ba)
        val ca = JSONArray()
        for (c in cps) ca.put(pt(c))
        o.put("cps", ca)
        o.put("spawn", pt(spawn))
        goal?.let { o.put("goal", pt(it)) }
        o.put("goalR", goalR.toDouble())
        val wa = JSONArray()
        for (w in waves) {
            val j = JSONObject()
            j.put("x", w.x.toDouble()); j.put("z", w.z.toDouble()); j.put("y", w.y.toDouble()); j.put("r", w.r.toDouble()); j.put("lock", w.lock)
            val ra = JSONArray()
            for (q in w.rounds) ra.put(JSONArray().put(q[0]).put(q[1]))
            j.put("rounds", ra)
            wa.put(j)
        }
        o.put("waves", wa)
        return o
    }

    private fun pt(p: LPoint): JSONObject {
        val j = JSONObject()
        j.put("x", p.x.toDouble()); j.put("z", p.z.toDouble()); j.put("y", p.y.toDouble()); j.put("yaw", p.yaw.toDouble())
        return j
    }

    companion object {
        private fun rpt(j: JSONObject?): LPoint? =
            if (j == null) null else LPoint(j.optDouble("x", 0.0).toFloat(), j.optDouble("z", 0.0).toFloat(), j.optDouble("y", 0.0).toFloat(), j.optDouble("yaw", 0.0).toFloat())

        fun fromJson(o: JSONObject): LLevel {
            val l = LLevel()
            l.name = o.optString("name", "Meu mapa"); l.floor = o.optInt("floor", 0); l.border = o.optBoolean("border", true)
            l.sizeW = o.optDouble("sizeW", 70.0).toFloat(); l.sizeD = o.optDouble("sizeD", 120.0).toFloat()
            l.wallColor = o.optInt("wallColor", K.CORES[1]); l.mesh = o.optString("mesh", "")
            val ba = o.optJSONArray("blocks")
            if (ba != null) for (i in 0 until ba.length()) {
                val j = ba.getJSONObject(i)
                l.blocks.add(LBlock(j.optInt("k", 0), j.optDouble("x", 0.0).toFloat(), j.optDouble("z", 0.0).toFloat(), j.optDouble("w", 2.0).toFloat(),
                    j.optDouble("d", 2.0).toFloat(), j.optDouble("h", 1.0).toFloat(), j.optDouble("y0", 0.0).toFloat(), j.optInt("c", K.CORES[0]),
                    j.optInt("t", 0), j.optInt("s", 0), j.optInt("r", 0), j.optDouble("a", 0.0).toFloat()))
            }
            val ca = o.optJSONArray("cps")
            if (ca != null) for (i in 0 until ca.length()) rpt(ca.getJSONObject(i))?.let { l.cps.add(it) }
            rpt(o.optJSONObject("spawn"))?.let { l.spawn = it }
            l.goal = rpt(o.optJSONObject("goal"))
            l.goalR = o.optDouble("goalR", 4.0).toFloat()
            val wa = o.optJSONArray("waves")
            if (wa != null) for (i in 0 until wa.length()) {
                val j = wa.getJSONObject(i)
                val rounds = ArrayList<IntArray>()
                val ra = j.optJSONArray("rounds")
                if (ra != null) for (k in 0 until ra.length()) { val q = ra.getJSONArray(k); rounds.add(intArrayOf(q.optInt(0, 0), q.optInt(1, 0))) }
                l.waves.add(LWave(j.optDouble("x", 0.0).toFloat(), j.optDouble("z", 0.0).toFloat(), j.optDouble("y", 0.0).toFloat(),
                    j.optDouble("r", 8.0).toFloat(), j.optBoolean("lock", false), rounds))
            }
            return l
        }

        fun copyOf(l: LLevel): LLevel = fromJson(l.toJson())
    }
}

/** Onde o mapa do editor fica guardado: 3 espaços no aparelho. */
object LevelStore {
    @Volatile var playNow = false
    fun slot(ctx: Context): Int = ctx.getSharedPreferences("editor", 0).getInt("slot", 1).coerceIn(1, 3)
    fun setSlot(ctx: Context, s: Int) { ctx.getSharedPreferences("editor", 0).edit().putInt("slot", s.coerceIn(1, 3)).apply() }
    private fun file(ctx: Context, s: Int) = File(ctx.filesDir, "mapa$s.json")

    fun load(ctx: Context, s: Int = slot(ctx)): LLevel {
        try {
            val f = file(ctx, s)
            if (f.exists()) return LLevel.fromJson(JSONObject(f.readText(Charsets.UTF_8)))
        } catch (_: Throwable) {}
        return sample()
    }

    fun save(ctx: Context, l: LLevel, s: Int = slot(ctx)): Boolean = try {
        file(ctx, s).writeText(l.toJson().toString(), Charsets.UTF_8); true
    } catch (_: Throwable) { false }

    /** mapa de exemplo que aparece na primeira vez */
    fun sample(): LLevel {
        val l = LLevel()
        l.name = "Mapa de exemplo"
        val c = K.CORES
        l.spawn = LPoint(0f, -52f, 0f, 0f)
        l.blocks.add(LBlock(K.BLOCO, 0f, -40f, 12f, 6f, 1.7f, 0f, c[0], 0))
        l.blocks.add(LBlock(K.MURETA, 0f, -32f, 8f, 0.3f, Arena.LOW, 0f, c[1], 1))
        l.blocks.add(LBlock(K.BLOCO, 0f, -24f, 8f, 5f, 2.0f, 0f, c[4], 0, 1, 0))
        l.blocks.add(LBlock(K.BLOCO, 0f, -12f, 10f, 6f, 3.4f, 0f, c[5], 3))
        l.blocks.add(LBlock(K.RAMPA, 0f, -4f, 5f, 3.4f, 3.4f, 0f, c[2], 0))
        l.blocks.add(LBlock(K.BARRA, 0f, 6f, 5f, 0.2f, Bar.HEIGHT, 0f, c[0], 0))
        l.blocks.add(LBlock(K.BLOCO, 0f, 20f, 16f, 16f, 3.0f, 0f, c[9], 2, 2, 0))
        l.blocks.add(LBlock(K.PILAR, -5f, 14f, 1.2f, 1.2f, 4f, 0f, c[3], 0))
        l.blocks.add(LBlock(K.PILAR, 5f, 14f, 1.2f, 1.2f, 4f, 0f, c[3], 0))
        l.blocks.add(LBlock(K.BLOCO, -9f, 40f, 6f, 6f, 1.7f, 0f, c[0], 0))
        l.blocks.add(LBlock(K.BLOCO, 9f, 48f, 6f, 6f, 3.4f, 0f, c[1], 0))
        l.cps.add(LPoint(0f, -12f, 3.4f))
        l.cps.add(LPoint(0f, 30f, 0f))
        l.waves.add(LWave(0f, 20f, 0f, 9f, true, arrayListOf(intArrayOf(2, 0), intArrayOf(2, 1))))
        l.goal = LPoint(0f, 56f, 0f)
        return l
    }
}
