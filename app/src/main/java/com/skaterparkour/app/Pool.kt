package com.skaterparkour.app

import kotlin.math.*

/**
 * Piscina afundada no chão da pista. O fundo só varia no sentido de z (perfil de profundidade);
 * [wl] é a altura da água em relação ao piso (negativa: a água fica um pouco abaixo da borda).
 * [lanes] > 0 divide a largura em raias com cordas de boias; [lock] fixa para onde o corpo olha.
 */
class Pool(
    val name: String, val x0: Float, val x1: Float, val z0: Float, val z1: Float,
    val prof: FloatArray,            // pares (z, profundidade)
    val wl: Float = -0.2f, val lanes: Int = 0, val lock: Float = Float.NaN,
    val respawnX: Float = (x0 + x1) / 2f, val respawnZ: Float = z0 - 3f
) {
    /** altura do fundo em (z): negativa */
    fun depthAt(z: Float): Float {
        val n = prof.size / 2
        if (z <= prof[0]) return prof[1]
        for (i in 1 until n) {
            val za = prof[i * 2 - 2]; val zb = prof[i * 2]
            if (z <= zb) { val k = (z - za) / max(1e-4f, zb - za); return prof[i * 2 - 1] + (prof[i * 2 + 1] - prof[i * 2 - 1]) * k }
        }
        return prof[n * 2 - 1]
    }
    fun floorAt(z: Float) = -depthAt(z)
    fun has(x: Float, z: Float, m: Float = 0f) = x >= x0 - m && x <= x1 + m && z >= z0 - m && z <= z1 + m
    /** profundidade da água (acima do fundo) em (x, z); 0 fora da água */
    fun water(x: Float, z: Float): Float = if (has(x, z)) max(0f, wl - floorAt(z)) else 0f
    fun lane(x: Float): Int = if (lanes <= 0) -1 else ((x - x0) / ((x1 - x0) / lanes)).toInt().coerceIn(0, lanes - 1)
    /** o ponto está sobre uma parte da piscina em que o fundo fica abaixo da água */
    fun wet(x: Float, z: Float) = has(x, z) && floorAt(z) < wl
}

/** malhas da piscina: casca (fundo, paredes, borda, boias) e superfície da água */
object PoolMesh {
    const val STRIDE = 9
    /** posição(3) normal(3) (u, v, tipo): tipo 0 fundo, 1 parede, 2 borda, 3 boia vermelha, 4 boia branca */
    fun shell(p: Pool): FloatArray {
        val o = ArrayList<Float>()
        fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, u: Float, w: Float, k: Float) { o.add(x); o.add(y); o.add(z); o.add(nx); o.add(ny); o.add(nz); o.add(u); o.add(w); o.add(k) }
        fun quad(a: FloatArray, b: FloatArray, c: FloatArray, d: FloatArray, n: FloatArray, k: Float) {
            for (q in arrayOf(a, b, c, a, c, d)) v(q[0], q[1], q[2], n[0], n[1], n[2], q[3], q[4], k)
        }
        // z de cada degrau do perfil, mais um ponto a cada metro
        val zs = ArrayList<Float>(); zs.add(p.z0)
        var z = p.z0
        while (z < p.z1 - 1e-3f) { z = min(p.z1, z + 1f); zs.add(z) }
        for (i in 0 until p.prof.size / 2) { val pz = p.prof[i * 2]; if (pz > p.z0 + 0.01f && pz < p.z1 - 0.01f) zs.add(pz) }
        zs.sort()
        for (i in 0 until zs.size - 1) {
            val za = zs[i]; val zb = zs[i + 1]; if (zb - za < 1e-3f) continue
            val ya = p.floorAt(za); val yb = p.floorAt(zb)
            val sl = (yb - ya) / (zb - za); val nl = sqrt(1f + sl * sl); val ny = 1f / nl; val nz = -sl / nl
            quad(floatArrayOf(p.x0, ya, za, p.x0, za), floatArrayOf(p.x1, ya, za, p.x1, za), floatArrayOf(p.x1, yb, zb, p.x1, zb), floatArrayOf(p.x0, yb, zb, p.x0, zb), floatArrayOf(0f, ny, nz), 0f)
            // paredes laterais: do piso até o fundo
            if (ya < -0.001f || yb < -0.001f) {
                quad(floatArrayOf(p.x0, 0f, za, za, 0f), floatArrayOf(p.x0, ya, za, za, ya), floatArrayOf(p.x0, yb, zb, zb, yb), floatArrayOf(p.x0, 0f, zb, zb, 0f), floatArrayOf(1f, 0f, 0f), 1f)
                quad(floatArrayOf(p.x1, 0f, zb, zb, 0f), floatArrayOf(p.x1, yb, zb, zb, yb), floatArrayOf(p.x1, ya, za, za, ya), floatArrayOf(p.x1, 0f, za, za, 0f), floatArrayOf(-1f, 0f, 0f), 1f)
            }
        }
        // paredes das pontas
        val f0 = p.floorAt(p.z0); val f1 = p.floorAt(p.z1)
        if (f0 < -0.001f) quad(floatArrayOf(p.x1, 0f, p.z0, p.x1, 0f), floatArrayOf(p.x1, f0, p.z0, p.x1, f0), floatArrayOf(p.x0, f0, p.z0, p.x0, f0), floatArrayOf(p.x0, 0f, p.z0, p.x0, 0f), floatArrayOf(0f, 0f, 1f), 1f)
        if (f1 < -0.001f) quad(floatArrayOf(p.x0, 0f, p.z1, p.x0, 0f), floatArrayOf(p.x0, f1, p.z1, p.x0, f1), floatArrayOf(p.x1, f1, p.z1, p.x1, f1), floatArrayOf(p.x1, 0f, p.z1, p.x1, 0f), floatArrayOf(0f, 0f, -1f), 1f)
        // borda (coping) em volta
        val e = 0.45f; val y = 0.012f
        fun flat(xa: Float, xb: Float, za: Float, zb: Float) = quad(floatArrayOf(xa, y, za, xa, za), floatArrayOf(xa, y, zb, xa, zb), floatArrayOf(xb, y, zb, xb, zb), floatArrayOf(xb, y, za, xb, za), floatArrayOf(0f, 1f, 0f), 2f)
        flat(p.x0 - e, p.x1 + e, p.z0 - e, p.z0); flat(p.x0 - e, p.x1 + e, p.z1, p.z1 + e)
        flat(p.x0 - e, p.x0, p.z0, p.z1); flat(p.x1, p.x1 + e, p.z0, p.z1)
        // cordas de raia: boias de 1 m, vermelha e branca, na linha d'água
        if (p.lanes > 1) {
            val w = (p.x1 - p.x0) / p.lanes
            for (l in 1 until p.lanes) {
                val x = p.x0 + l * w; var zz = p.z0 + 0.5f; var k = 0
                while (zz < p.z1 - 0.5f) {
                    if (p.wet(x, zz) && p.wl - p.floorAt(zz) > 0.5f) cube(o, x, p.wl, zz + 0.5f, 0.09f, 0.5f, if (k % 2 == 0) 3f else 4f)
                    zz += 1f; k++
                }
            }
        }
        return o.toFloatArray()
    }
    private fun cube(o: ArrayList<Float>, cx: Float, cy: Float, cz: Float, hx: Float, hz: Float, k: Float) {
        val hy = 0.06f
        fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float) { o.add(x); o.add(y); o.add(z); o.add(nx); o.add(ny); o.add(nz); o.add(0f); o.add(0f); o.add(k) }
        for (axis in 0 until 3) for (side in 0..1) {
            for ((u, w) in listOf(0 to 0, 1 to 0, 0 to 1, 0 to 1, 1 to 0, 1 to 1)) {
                val q = FloatArray(3); q[axis] = side.toFloat(); q[(axis + 1) % 3] = u.toFloat(); q[(axis + 2) % 3] = w.toFloat()
                val n = FloatArray(3) { if (it == axis) side * 2f - 1f else 0f }
                v(cx + (q[0] * 2f - 1f) * hx, cy + (q[1] * 2f - 1f) * hy, cz + (q[2] * 2f - 1f) * hz, n[0], n[1], n[2])
            }
        }
    }
    /** superfície: grade de 0,5 m; cada vértice leva a profundidade da água embaixo dele */
    fun water(p: Pool): FloatArray {
        val o = ArrayList<Float>(); val st = if ((p.x1 - p.x0) * (p.z1 - p.z0) > 3000f) 1.5f else 0.5f   // baía grande: grade mais larga (menos vértices)
        val nx = ceil((p.x1 - p.x0) / st).toInt(); val nz = ceil((p.z1 - p.z0) / st).toInt()
        fun v(x: Float, z: Float) { o.add(x); o.add(p.wl); o.add(z); o.add(p.wl - p.floorAt(z)) }
        for (i in 0 until nx) for (j in 0 until nz) {
            val xa = p.x0 + i * st; val xb = min(p.x1, xa + st); val za = p.z0 + j * st; val zb = min(p.z1, za + st)
            v(xa, za); v(xb, za); v(xb, zb); v(xa, za); v(xb, zb); v(xa, zb)
        }
        return o.toFloatArray()
    }
}
