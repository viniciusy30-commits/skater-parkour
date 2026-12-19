package com.skaterparkour.app

import kotlin.math.*

/** Pose de animação: rotações locais dos nós animados + posição do quadril (espaço do clipe). */
class Pose(n: Int) {
    val r = FloatArray(n * 4)
    val hips = FloatArray(3)
    fun copyFrom(o: Pose) { System.arraycopy(o.r, 0, r, 0, r.size); System.arraycopy(o.hips, 0, hips, 0, 3) }
}

/** Esqueleto instanciado: amostra clipes, faz FK e gera matrizes de skin. */
class Skel(val md: ModelData, val anims: AnimSet) {
    val n = anims.rnodes.size
    private val rIndex = IntArray(md.nodeCount) { -1 }.also { a -> anims.rnodes.forEachIndexed { k, nd -> a[nd] = k } }
    val world = FloatArray(md.nodeCount * 16)
    val jointMats = FloatArray(md.joints.size * 16)
    private val tmp = FloatArray(16)
    private val tq = FloatArray(4)
    private val th = FloatArray(3)
    private val reachS = FloatArray(3)
    private val reachE = FloatArray(3)
    private val reachH = FloatArray(3)
    val hips = anims.hipsNode

    /** Amostra o clipe no tempo t (segundos). Se loop, o tempo dá a volta. */
    fun sample(c: Clip, time: Float, loop: Boolean, out: Pose) {
        var t = time
        if (loop && c.dur > 0f) { t %= c.dur; if (t < 0) t += c.dur } else t = M.clamp(t, 0f, c.dur)
        val f = if (c.frames <= 1) 0f else t * 30f
        var i0 = f.toInt(); if (i0 > c.frames - 1) i0 = c.frames - 1
        val i1 = min(i0 + 1, c.frames - 1)
        val a = M.clamp(f - i0, 0f, 1f)
        val inv = 1f / 32767f
        val b0 = i0 * n * 4; val b1 = i1 * n * 4
        for (k in 0 until n) {
            val o = k * 4
            var x0 = c.rot[b0 + o] * inv; var y0 = c.rot[b0 + o + 1] * inv; var z0 = c.rot[b0 + o + 2] * inv; var w0 = c.rot[b0 + o + 3] * inv
            var x1 = c.rot[b1 + o] * inv; var y1 = c.rot[b1 + o + 1] * inv; var z1 = c.rot[b1 + o + 2] * inv; var w1 = c.rot[b1 + o + 3] * inv
            if (x0 * x1 + y0 * y1 + z0 * z1 + w0 * w1 < 0f) { x1 = -x1; y1 = -y1; z1 = -z1; w1 = -w1 }
            val s = 1f - a
            x0 = x0 * s + x1 * a; y0 = y0 * s + y1 * a; z0 = z0 * s + z1 * a; w0 = w0 * s + w1 * a
            val l = sqrt(x0 * x0 + y0 * y0 + z0 * z0 + w0 * w0).let { if (it < 1e-9f) 1f else it }
            out.r[o] = x0 / l; out.r[o + 1] = y0 / l; out.r[o + 2] = z0 / l; out.r[o + 3] = w0 / l
        }
        for (k in 0 until 3) out.hips[k] = c.hips[i0 * 3 + k] * (1f - a) + c.hips[i1 * 3 + k] * a
    }

    /** posição do quadril do clipe num tempo (para root motion) */
    fun hipsAt(c: Clip, time: Float, loop: Boolean, out: FloatArray) {
        var t = time
        if (loop && c.dur > 0f) { t %= c.dur; if (t < 0) t += c.dur } else t = M.clamp(t, 0f, c.dur)
        val f = if (c.frames <= 1) 0f else t * 30f
        var i0 = f.toInt(); if (i0 > c.frames - 1) i0 = c.frames - 1
        val i1 = min(i0 + 1, c.frames - 1); val a = M.clamp(f - i0, 0f, 1f)
        for (k in 0 until 3) out[k] = c.hips[i0 * 3 + k] * (1f - a) + c.hips[i1 * 3 + k] * a
    }

    fun blend(a: Pose, b: Pose, t: Float, out: Pose) {
        for (k in 0 until n) M.nlerp(a.r, k * 4, b.r, k * 4, t, out.r, k * 4)
        for (k in 0 until 3) out.hips[k] = a.hips[k] + (b.hips[k] - a.hips[k]) * t
    }

    /** Cinemática direta: world[] (espaço do personagem). */
    fun fk(p: Pose) {
        for (i in md.order) {
            val k = rIndex[i]
            if (k >= 0) { tq[0] = p.r[k * 4]; tq[1] = p.r[k * 4 + 1]; tq[2] = p.r[k * 4 + 2]; tq[3] = p.r[k * 4 + 3] }
            else System.arraycopy(md.restR, i * 4, tq, 0, 4)
            if (i == hips) System.arraycopy(p.hips, 0, th, 0, 3) else System.arraycopy(md.restT, i * 3, th, 0, 3)
            val par = md.parent[i]
            if (par < 0) M.compose(th, 0, tq, 0, md.restS, i * 3, world, i * 16)
            else { M.compose(th, 0, tq, 0, md.restS, i * 3, tmp, 0); M.mul(world, par * 16, tmp, 0, world, i * 16) }
        }
    }

    /**
     * IK de dois ossos sobre world[]: dobra o cotovelo e gira o ombro até a ponta (end) chegar ao alvo,
     * levando junto todos os nós abaixo (mão e dedos mantêm a forma).
     */
    fun reach(root: Int, mid: Int, end: Int, tx: Float, ty: Float, tz: Float, w: Float) {
        val s = reachS; val e = reachE; val h = reachH; local(root, s); local(mid, e); local(end, h)
        val gx = h[0] + (tx - h[0]) * w; val gy = h[1] + (ty - h[1]) * w; val gz = h[2] + (tz - h[2]) * w
        val ux = s[0] - e[0]; val uy = s[1] - e[1]; val uz = s[2] - e[2]
        val vx = h[0] - e[0]; val vy = h[1] - e[1]; val vz = h[2] - e[2]
        val a = sqrt(ux * ux + uy * uy + uz * uz); val b = sqrt(vx * vx + vy * vy + vz * vz)
        if (a < 1e-4f || b < 1e-4f) return
        val d = M.clamp(sqrt((gx - s[0]).pow(2) + (gy - s[1]).pow(2) + (gz - s[2]).pow(2)), abs(a - b) + 0.002f, a + b - 0.002f)
        val now = acos(M.clamp((ux * vx + uy * vy + uz * vz) / (a * b), -1f, 1f))
        val want = acos(M.clamp((a * a + b * b - d * d) / (2f * a * b), -1f, 1f))
        rotate(mid, e, uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx, want - now)
        local(end, h)
        val px = h[0] - s[0]; val py = h[1] - s[1]; val pz = h[2] - s[2]
        val qx = gx - s[0]; val qy = gy - s[1]; val qz = gz - s[2]
        val cx = py * qz - pz * qy; val cy = pz * qx - px * qz; val cz = px * qy - py * qx
        rotate(root, s, cx, cy, cz, atan2(sqrt(cx * cx + cy * cy + cz * cz), px * qx + py * qy + pz * qz))
    }

    /** gira o nó e seus descendentes (top < 0: o corpo inteiro) em torno de um ponto (eixo ax, ay, az) */
    fun rotate(top: Int, c: FloatArray, ax: Float, ay: Float, az: Float, ang: Float) {
        val l = sqrt(ax * ax + ay * ay + az * az); if (l < 1e-7f || abs(ang) < 1e-5f) return
        val x = ax / l; val y = ay / l; val z = az / l; val co = cos(ang); val si = sin(ang)
        for (n in md.order) {
            if (top >= 0) { var p = n; while (p >= 0 && p != top) p = md.parent[p]; if (p < 0) continue }
            for (col in 0 until 4) {
                val o = n * 16 + col * 4; val k = if (col == 3) 1f else 0f
                val vx = world[o] - c[0] * k; val vy = world[o + 1] - c[1] * k; val vz = world[o + 2] - c[2] * k
                val dot = (x * vx + y * vy + z * vz) * (1f - co)
                world[o] = vx * co + (y * vz - z * vy) * si + x * dot + c[0] * k
                world[o + 1] = vy * co + (z * vx - x * vz) * si + y * dot + c[1] * k
                world[o + 2] = vz * co + (x * vy - y * vx) * si + z * dot + c[2] * k
            }
        }
    }

    /** desloca o corpo inteiro */
    fun shift(x: Float, y: Float, z: Float) { for (n in md.order) { world[n * 16 + 12] += x; world[n * 16 + 13] += y; world[n * 16 + 14] += z } }

    fun skin() {
        val j = md.joints
        for (k in j.indices) M.mul(world, j[k] * 16, md.ibm, k * 16, jointMats, k * 16)
    }

    /** posição de um nó no espaço do personagem */
    fun local(node: Int, out: FloatArray) { out[0] = world[node * 16 + 12]; out[1] = world[node * 16 + 13]; out[2] = world[node * 16 + 14] }

    /** Direção para onde o corpo aponta (yaw no espaço do personagem), pelas coxas; deitado usa quadril->pescoço. */
    fun heading(lying: Boolean = false): Float {
        val l = md.node("LeftUpLeg"); val r = md.node("RightUpLeg"); val h = md.node("Hips"); val nk = md.node("Neck")
        if (lying) {
            val dx = world[nk * 16 + 12] - world[h * 16 + 12]; val dz = world[nk * 16 + 14] - world[h * 16 + 14]
            if (sqrt(dx * dx + dz * dz) > 0.22f) return atan2(dx, dz)
        }
        val ax = world[l * 16 + 12] - world[r * 16 + 12]; val az = world[l * 16 + 14] - world[r * 16 + 14]
        // vetor esquerda->direita girado: frente = (-az... ) mesma convenção do protótipo
        return atan2(-az, ax) + 0f
    }
}
