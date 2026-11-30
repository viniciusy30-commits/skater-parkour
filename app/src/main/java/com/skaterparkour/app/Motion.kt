package com.skaterparkour.app

import kotlin.math.*

/** Trilha do root de um clipe, a 30 quadros/s: x, altura, z, giro (no referencial do início do clipe). */
class MTrack(val name: String, val n: Int, val loop: Boolean, val data: FloatArray) {
    /** posição/giro num tempo; em loops o deslocamento acumula a cada volta */
    fun at(time: Float, o: FloatArray) {
        var f = max(0f, time * 30f); var cycles = 0
        val last = n - 1
        if (loop && last > 0) { cycles = (f / last).toInt(); f -= cycles * last }
        if (f > last) f = last.toFloat()
        val i0 = f.toInt(); val i1 = min(i0 + 1, last); val a = f - i0
        for (k in 0 until 4) {
            var v = data[i0 * 4 + k] * (1f - a) + data[i1 * 4 + k] * a
            if (cycles > 0) v += cycles * (data[last * 4 + k] - data[k])
            o[k] = v
        }
    }
}

/**
 * Busca de movimento (motion matching): cada quadro das animações de andar/correr/sprint/agachar/parado
 * tem as posições dos pés, velocidades e a trajetória dos próximos 1 s. A cada instante o jogo procura o
 * quadro que melhor combina com a pose atual e com o caminho que o jogador está pedindo.
 */
class MotionDB(bytes: ByteArray) {
    companion object {
        const val D = 27
        /** grupos: início, tamanho, peso — pés, velocidade dos pés, velocidade do quadril, trajetória, direção */
        private val GROUPS = arrayOf(intArrayOf(0, 6), intArrayOf(6, 6), intArrayOf(12, 3), intArrayOf(15, 6), intArrayOf(21, 6))
        private val WEIGHT = floatArrayOf(0.7f, 0.5f, 0.8f, 1.35f, 1.5f)
    }
    val tracks = HashMap<String, MTrack>()
    private val names = ArrayList<String>()
    private val first = HashMap<String, Int>()
    private val valid = HashMap<String, Int>()
    private var feat = FloatArray(0)
    private var clipOf = IntArray(0)
    private var loopOf = BooleanArray(0)
    private var crouchOf = BooleanArray(0)
    private val scale = FloatArray(D)
    var size = 0; private set
    /** quando cada clipe tocou pela última vez: os que acabaram de tocar custam um pouco mais, para variar */
    private var playedAt = FloatArray(0); private var bias = FloatArray(0)
    fun played(name: String, now: Float) { val a = first[name] ?: return; playedAt[clipOf[a]] = now }

    init {
        val r = Bin(bytes); r.magic("NDT1")
        val nc = r.i()
        // 1ª passada: lê trilhas e blocos de características
        val blocks = ArrayList<Triple<String, Boolean, FloatArray>>()
        repeat(nc) {
            val name = r.str(); val n = r.i(); val loop = r.i() == 1; val nv = r.i()
            tracks[name] = MTrack(name, n, loop, r.floats(n * 4))
            if (nv > 0) { val crouch = r.i() == 1; blocks.add(Triple(name, crouch, r.floats(nv * D))) }
        }
        size = blocks.sumOf { it.third.size / D }
        feat = FloatArray(size * D); clipOf = IntArray(size); crouchOf = BooleanArray(size)
        var k = 0
        for ((name, crouch, f) in blocks) {
            val nv = f.size / D
            first[name] = k; valid[name] = nv
            System.arraycopy(f, 0, feat, k * D, f.size)
            for (i in 0 until nv) { clipOf[k + i] = names.size; crouchOf[k + i] = crouch }
            names.add(name); k += nv
        }
        loopOf = BooleanArray(names.size) { tracks[names[it]]!!.loop }
        playedAt = FloatArray(names.size) { -1e6f }; bias = FloatArray(names.size)
        // normaliza cada grupo pelo desvio médio, depois aplica o peso
        val mean = DoubleArray(D); val sq = DoubleArray(D)
        for (i in 0 until size) for (d in 0 until D) { val v = feat[i * D + d].toDouble(); mean[d] += v; sq[d] += v * v }
        for ((g, gr) in GROUPS.withIndex()) {
            var s = 0.0
            for (d in gr[0] until gr[0] + gr[1]) { val m = mean[d] / max(1, size); s += sqrt(max(0.0, sq[d] / max(1, size) - m * m)) }
            s /= gr[1]
            for (d in gr[0] until gr[0] + gr[1]) scale[d] = (WEIGHT[g] / max(0.05, s)).toFloat()
        }
        for (i in 0 until size) for (d in 0 until D) feat[i * D + d] *= scale[d]
    }

    /** índice no banco do quadro atual de um clipe (−1 se o clipe não está no banco) */
    fun entry(name: String, time: Float): Int {
        val a = first[name] ?: return -1
        val nv = valid[name]!!
        var i = (time * 30f + 0.5f).toInt()
        val t = tracks[name]!!
        if (t.loop && t.n > 1) i %= (t.n - 1)
        return if (i < 0 || i >= nv) -1 else a + i
    }
    /** instante de um ciclo cuja pose mais se parece com a da consulta */
    fun phase(name: String, q: FloatArray): Float {
        val a = first[name] ?: return 0f
        var bi = 0; var bc = Float.MAX_VALUE
        for (i in 0 until valid[name]!!) {
            var c = 0f; val o = (a + i) * D
            for (d in 0 until 15) { val x = feat[o + d] - q[d]; c += x * x }
            if (c < bc) { bc = c; bi = i }
        }
        return bi / 30f
    }
    fun isCrouch(e: Int) = crouchOf[e]
    /** copia as características (já em escala) de uma entrada */
    fun pose(e: Int, o: FloatArray) { for (d in 0 until 15) o[d] = feat[e * D + d] }
    /** põe a trajetória pedida (valores em metros) na consulta */
    fun setTrajectory(q: FloatArray, raw: FloatArray) { for (d in 15 until D) q[d] = raw[d - 15] * scale[d] }

    fun cost(q: FloatArray, e: Int, usePose: Boolean): Float {
        var c = 0f; val o = e * D
        for (d in (if (usePose) 0 else 15) until D) { val x = feat[o + d] - q[d]; c += x * x }
        return c
    }

    class Hit { var name = ""; var time = 0f; var cost = 0f; var entry = -1 }
    val best = Hit()

    /** procura o melhor quadro; devolve false se não há candidato */
    fun search(q: FloatArray, crouch: Boolean, usePose: Boolean, now: Float, loopsOnly: Boolean): Boolean {
        for (i in bias.indices) bias[i] = 0.9f * exp(-max(0f, now - playedAt[i]) / 60f)
        var bc = Float.MAX_VALUE; var bi = -1
        val start = if (usePose) 0 else 15
        var i = 0
        while (i < size) {
            if (crouchOf[i] == crouch && (!loopsOnly || loopOf[clipOf[i]])) {
                val o = i * D; var c = bias[clipOf[i]]; var d = D - 1
                // a trajetória primeiro: descarta cedo quem já passou do melhor
                while (d >= start) { val x = feat[o + d] - q[d]; c += x * x; d--; if (c >= bc) break }
                if (c < bc) { bc = c; bi = i }
            }
            i++
        }
        if (bi < 0) return false
        best.name = names[clipOf[bi]]; best.time = (bi - first[best.name]!!) / 30f; best.cost = bc; best.entry = bi
        return true
    }
}

/** Cabeça e tronco seguindo a câmera: usa as poses de mira (AimOffset) do pacote como diferença sobre a animação. */
class AimSet(skel: Skel) {
    private val xs = intArrayOf(-135, -90, -45, 0, 45, 90, 135)
    private val ys = intArrayOf(-90, 0, 90)
    private val bones = arrayOf("Spine", "Spine1", "Spine2", "Neck", "Head").mapNotNull { n -> skel.anims.rnodes.indexOf(skel.md.node(n)).takeIf { it >= 0 } }.toIntArray()
    /** [pose em pé/agachado][y][x] -> rotações-diferença dos ossos */
    private val delta = Array(2) { s ->
        val stance = if (s == 0) "Stand" else "Crouch"
        fun num(v: Int, plus: Boolean) = if (v > 0 && plus) "p$v" else "$v"
        val ref = Pose(skel.n)
        val rc = skel.anims["GS_AO_${stance}_X0_Y0"]
        if (rc != null) skel.sample(rc, 0f, false, ref)
        Array(ys.size) { j -> Array(xs.size) { i ->
            val out = FloatArray(bones.size * 4) { if (it % 4 == 3) 1f else 0f }
            val c = skel.anims["GS_AO_${stance}_X${num(xs[i], true)}_Y${num(ys[j], true)}"]
            if (c != null && rc != null) {
                val p = Pose(skel.n); skel.sample(c, 0f, false, p)
                for ((b, k) in bones.withIndex()) {
                    val o = k * 4
                    mulQ(-ref.r[o], -ref.r[o + 1], -ref.r[o + 2], ref.r[o + 3], p.r[o], p.r[o + 1], p.r[o + 2], p.r[o + 3], out, b * 4)
                }
            }
            out
        } }
    }
    val ready = skel.anims["GS_AO_Stand_X0_Y0"] != null
    private val a = FloatArray(4); private val b = FloatArray(4); private val d = FloatArray(4)
    private val identity = floatArrayOf(0f, 0f, 0f, 1f)

    private fun mulQ(ax: Float, ay: Float, az: Float, aw: Float, bx: Float, by: Float, bz: Float, bw: Float, o: FloatArray, oi: Int) {
        o[oi] = aw * bx + ax * bw + ay * bz - az * by
        o[oi + 1] = aw * by - ax * bz + ay * bw + az * bx
        o[oi + 2] = aw * bz + ax * by - ay * bx + az * bw
        o[oi + 3] = aw * bw - ax * bx - ay * by - az * bz
    }

    /** x em graus (positivo = direita), y em graus (positivo = cima), w = intensidade 0..1 */
    fun apply(p: Pose, x: Float, y: Float, w: Float, crouch: Float) {
        val cx = M.clamp(x, -135f, 135f); val cy = M.clamp(y, -90f, 90f)
        val fx = (cx + 135f) / 45f; val i = min(fx.toInt(), xs.size - 2); val tx = fx - i
        val fy = (cy + 90f) / 90f; val j = min(fy.toInt(), ys.size - 2); val ty = fy - j
        val g = delta[if (crouch > 0.5f) 1 else 0]
        for ((n, k) in bones.withIndex()) {
            M.nlerp(g[j][i], n * 4, g[j][i + 1], n * 4, tx, a, 0)
            M.nlerp(g[j + 1][i], n * 4, g[j + 1][i + 1], n * 4, tx, b, 0)
            M.nlerp(a, 0, b, 0, ty, d, 0)
            M.nlerp(identity, 0, d, 0, w, d, 0)
            val o = k * 4
            mulQ(p.r[o], p.r[o + 1], p.r[o + 2], p.r[o + 3], d[0], d[1], d[2], d[3], p.r, o)
        }
    }
}

/**
 * Inclinação do tronco nas curvas e na arrancada: as poses Lean do pacote viram diferenças sobre a pose base.
 * Ordem dos pesos: 0 arrancada, 1 entrando à esquerda, 2 curva à esquerda, 3 saindo da esquerda, 4–6 o mesmo à direita.
 */
class LeanSet(skel: Skel) {
    companion object {
        val RUN = arrayOf("GS_Run_Pose_F_hold", "GS_Run_Lean_Pose_Left_into", "GS_Run_Lean_Pose_Left", "GS_Run_Lean_Pose_Left_out",
            "GS_Run_Lean_Pose_Right_into", "GS_Run_Lean_Pose_Right", "GS_Run_Lean_Pose_Right_out")
        val SPRINT = arrayOf("", "GS_Sprint_Pose_Lean_L_into", "GS_Sprint_Pose_Lean_L_hold", "GS_Sprint_Pose_Lean_L_out",
            "GS_Sprint_Pose_Lean_R_into", "GS_Sprint_Pose_Lean_R_hold", "GS_Sprint_Pose_Lean_R_out")
    }
    private val bones = arrayOf("Spine", "Spine1", "Spine2", "Neck", "Head").map { skel.anims.rnodes.indexOf(skel.md.node(it)) }.toIntArray()
    private val delta = Array(2) { s ->
        val names = if (s == 0) RUN else SPRINT
        val base = skel.anims[if (s == 0) "GS_Run_Lean_Pose_Base" else "GS_Sprint_Pose_Lean_base"]
        val ref = Pose(skel.n); if (base != null) skel.sample(base, 0f, false, ref)
        val hips = skel.anims.rnodes.indexOf(skel.md.node("Hips"))
        Array(names.size) { n ->
            val c = skel.anims[names[n]]
            if (c == null || base == null || bones.any { it < 0 }) null else {
                val p = Pose(skel.n); skel.sample(c, 0f, false, p)
                val out = FloatArray(bones.size * 4)
                val a = FloatArray(4); val b = FloatArray(4); val t = FloatArray(4)
                for ((i, k) in bones.withIndex()) {
                    val o = k * 4
                    ref.r.copyInto(a, 0, o, o + 4); p.r.copyInto(b, 0, o, o + 4)
                    // o primeiro osso da coluna leva também a inclinação do quadril (as pernas ficam como estão)
                    if (i == 0 && hips >= 0) {
                        ref.r.copyInto(t, 0, hips * 4, hips * 4 + 4); Quat.mul(t, a, a)
                        p.r.copyInto(t, 0, hips * 4, hips * 4 + 4); Quat.mul(t, b, b)
                    }
                    a[0] = -a[0]; a[1] = -a[1]; a[2] = -a[2]
                    Quat.mul(a, b, t)
                    if (t[3] < 0f) for (j in 0 until 4) t[j] = -t[j]
                    t.copyInto(out, i * 4)
                }
                out
            }
        }
    }
    private val identity = floatArrayOf(0f, 0f, 0f, 1f); private val d = FloatArray(4); private val q = FloatArray(4)

    fun apply(p: Pose, w: FloatArray, sprint: Boolean) {
        val set = delta[if (sprint) 1 else 0]
        for (n in set.indices) {
            val g = set[n] ?: continue
            if (w[n] < 0.001f) continue
            for ((i, k) in bones.withIndex()) {
                M.nlerp(identity, 0, g, i * 4, w[n], d, 0)
                p.r.copyInto(q, 0, k * 4, k * 4 + 4); Quat.mul(q, d, q); q.copyInto(p.r, k * 4)
            }
        }
    }
}

object Quat {
    /** o = a * b (pode reaproveitar os vetores de entrada) */
    fun mul(a: FloatArray, b: FloatArray, o: FloatArray) {
        val ax = a[0]; val ay = a[1]; val az = a[2]; val aw = a[3]; val bx = b[0]; val by = b[1]; val bz = b[2]; val bw = b[3]
        o[0] = aw * bx + ax * bw + ay * bz - az * by
        o[1] = aw * by - ax * bz + ay * bw + az * bx
        o[2] = aw * bz + ax * by - ay * bx + az * bw
        o[3] = aw * bw - ax * bx - ay * by - az * bz
    }
}
