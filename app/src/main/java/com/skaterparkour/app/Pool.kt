package com.skaterparkour.app

import kotlin.math.*

/**
 * Água de formato livre: grade de células quadradas de [cell] m (origem em ([ox], [oz]), [nx] por [nz]); true = água.
 * Usada pelas piscinas com máscara (rios, baía, mar da cidade): o fundo é plano e as paredes seguem o contorno da grade.
 */
class WaterMask(val ox: Float, val oz: Float, val cell: Float, val nx: Int, val nz: Int, val bits: BooleanArray) {
    fun wet(i: Int, j: Int) = i >= 0 && j >= 0 && i < nx && j < nz && bits[j * nx + i]
    fun at(x: Float, z: Float) = wet(floor((x - ox) / cell).toInt(), floor((z - oz) / cell).toInt())
    /** água em (x, z) e num quadrado de meia largura [m] em volta */
    fun inner(x: Float, z: Float, m: Float) = at(x, z) && at(x - m, z - m) && at(x + m, z - m) && at(x - m, z + m) && at(x + m, z + m) && at(x - m, z) && at(x + m, z) && at(x, z - m) && at(x, z + m)
    /** há água em (x, z) ou a até [m] dele */
    fun near(x: Float, z: Float, m: Float) = at(x, z) || at(x - m, z) || at(x + m, z) || at(x, z - m) || at(x, z + m) || at(x - m, z - m) || at(x + m, z - m) || at(x - m, z + m) || at(x + m, z + m)
    /** distância andando de (x, z) no sentido (dx, dz) até sair da água, no máximo [max] */
    fun ray(x: Float, z: Float, dx: Float, dz: Float, max: Float): Float {
        var d = 0f
        while (d < max) { if (!at(x + dx * d, z + dz * d)) return d; d += 0.1f }
        return max
    }
    /** o ponto de dentro d'água ([inner] com [m]) mais perto de (x, z), até [reach] m; null se não houver */
    fun pushIn(x: Float, z: Float, m: Float, reach: Float): FloatArray? {
        var r = 0.1f
        while (r <= reach) {
            for (k in 0 until 16) {
                val a = k * (2f * PI.toFloat() / 16f); val px = x + cos(a) * r; val pz = z + sin(a) * r
                if (inner(px, pz, m)) return floatArrayOf(px, pz)
            }
            r += 0.1f
        }
        return null
    }
}

/**
 * Piscina afundada no chão da pista. O fundo só varia no sentido de z (perfil de profundidade);
 * [wl] é a altura da água em relação ao piso (negativa: a água fica um pouco abaixo da borda).
 * [lanes] > 0 divide a largura em raias com cordas de boias; [lock] fixa para onde o corpo olha.
 */
class Pool(
    val name: String, val x0: Float, val x1: Float, val z0: Float, val z1: Float,
    val prof: FloatArray,            // pares (z, profundidade)
    val wl: Float = -0.2f, val lanes: Int = 0, val lock: Float = Float.NaN,
    val respawnX: Float = (x0 + x1) / 2f, val respawnZ: Float = z0 - 3f,
    val mask: WaterMask? = null,     // água de formato livre: x0..z1 é só a caixa que a envolve
    val top: Float = 0f,             // altura do piso em volta (piscina num terraço elevado)
    val glass: Boolean = false,      // fundo de vidro: dá para ver (e andar) na sala que fica embaixo
    val fundo: ((Float, Float) -> Float)? = null   // fundo de formato livre (y do chão em x, z)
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
    fun floorAt(x: Float, z: Float) = fundo?.invoke(x, z) ?: floorAt(z)
    fun has(x: Float, z: Float, m: Float = 0f) = x >= x0 - m && x <= x1 + m && z >= z0 - m && z <= z1 + m && (mask == null || (if (m > 0f) mask.near(x, z, m) else mask.at(x, z)))
    /** (x, z) está dentro d'água com folga [m] até a borda */
    fun inside(x: Float, z: Float, m: Float) = if (mask == null) x > x0 + m && x < x1 - m && z > z0 + m && z < z1 - m else mask.inner(x, z, m)
    /** distância de (x, z) até a borda nos sentidos -x, +x, -z, +z */
    fun edgeDist(x: Float, z: Float): FloatArray = if (mask == null) floatArrayOf(x - x0, x1 - x, z - z0, z1 - z)
        else floatArrayOf(mask.ray(x, z, -1f, 0f, 2.5f), mask.ray(x, z, 1f, 0f, 2.5f), mask.ray(x, z, 0f, -1f, 2.5f), mask.ray(x, z, 0f, 1f, 2.5f))
    /** profundidade da água (acima do fundo) em (x, z); 0 fora da água */
    fun water(x: Float, z: Float): Float = if (has(x, z)) max(0f, wl - floorAt(x, z)) else 0f
    fun lane(x: Float): Int = if (lanes <= 0) -1 else ((x - x0) / ((x1 - x0) / lanes)).toInt().coerceIn(0, lanes - 1)
    /** o ponto está sobre uma parte da piscina em que o fundo fica abaixo da água */
    fun wet(x: Float, z: Float) = has(x, z) && floorAt(x, z) < wl
}

/** malhas da piscina: casca (fundo, paredes, borda, boias) e superfície da água */
object PoolMesh {
    const val STRIDE = 9
    /** posição(3) normal(3) (u, v, tipo): tipo 0 fundo, 1 parede, 2 borda, 3 boia vermelha, 4 boia branca */
    fun shell(p: Pool): FloatArray {
        if (p.mask != null) return shellMask(p)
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
            if (ya < p.top - 0.001f || yb < p.top - 0.001f) {
                quad(floatArrayOf(p.x0, p.top, za, za, 0f), floatArrayOf(p.x0, ya, za, za, ya), floatArrayOf(p.x0, yb, zb, zb, yb), floatArrayOf(p.x0, p.top, zb, zb, 0f), floatArrayOf(1f, 0f, 0f), 1f)
                quad(floatArrayOf(p.x1, p.top, zb, zb, 0f), floatArrayOf(p.x1, yb, zb, zb, yb), floatArrayOf(p.x1, ya, za, za, ya), floatArrayOf(p.x1, p.top, za, za, 0f), floatArrayOf(-1f, 0f, 0f), 1f)
            }
        }
        // paredes das pontas
        val f0 = p.floorAt(p.z0); val f1 = p.floorAt(p.z1)
        if (f0 < p.top - 0.001f) quad(floatArrayOf(p.x1, p.top, p.z0, p.x1, 0f), floatArrayOf(p.x1, f0, p.z0, p.x1, f0), floatArrayOf(p.x0, f0, p.z0, p.x0, f0), floatArrayOf(p.x0, p.top, p.z0, p.x0, 0f), floatArrayOf(0f, 0f, 1f), 1f)
        if (f1 < p.top - 0.001f) quad(floatArrayOf(p.x0, p.top, p.z1, p.x0, 0f), floatArrayOf(p.x0, f1, p.z1, p.x0, f1), floatArrayOf(p.x1, f1, p.z1, p.x1, f1), floatArrayOf(p.x1, p.top, p.z1, p.x1, 0f), floatArrayOf(0f, 0f, -1f), 1f)
        // borda (coping) em volta
        val e = 0.45f; val y = p.top + 0.012f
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

    /** junta as células de água em retângulos [i0, i1, j0, j1) (bem menos triângulos que uma célula por vez) */
    private fun rects(m: WaterMask): List<IntArray> {
        val out = ArrayList<IntArray>(); var open = HashMap<Long, IntArray>()
        for (j in 0 until m.nz) {
            val next = HashMap<Long, IntArray>()
            var i = 0
            while (i < m.nx) {
                if (!m.wet(i, j)) { i++; continue }
                var e = i; while (e < m.nx && m.wet(e, j)) e++
                val key = i.toLong() * 100000L + e
                val r = open[key]
                if (r != null) { r[3] = j + 1; next[key] = r } else { val nr = intArrayOf(i, e, j, j + 1); out.add(nr); next[key] = nr }
                i = e
            }
            open = next
        }
        return out
    }
    /** casca de uma piscina com máscara: fundo plano, paredes no contorno da água e uma borda de concreto em volta */
    private fun shellMask(p: Pool): FloatArray {
        val m = p.mask!!; val c = m.cell; val fy = p.floorAt(p.z0)
        val o = ArrayList<Float>()
        fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, u: Float, w: Float, k: Float) { o.add(x); o.add(y); o.add(z); o.add(nx); o.add(ny); o.add(nz); o.add(u); o.add(w); o.add(k) }
        fun quad(a: FloatArray, b: FloatArray, cc: FloatArray, d: FloatArray, n: FloatArray, k: Float) {
            for (q in arrayOf(a, b, cc, a, cc, d)) v(q[0], q[1], q[2], n[0], n[1], n[2], q[3], q[4], k)
        }
        for (r in rects(m)) {
            val xa = m.ox + r[0] * c; val xb = m.ox + r[1] * c; val za = m.oz + r[2] * c; val zb = m.oz + r[3] * c
            quad(floatArrayOf(xa, fy, za, xa, za), floatArrayOf(xb, fy, za, xb, za), floatArrayOf(xb, fy, zb, xb, zb), floatArrayOf(xa, fy, zb, xa, zb), floatArrayOf(0f, 1f, 0f), 0f)
        }
        val e = 0.45f; val y = 0.012f
        // paredes e borda: um trecho reto para cada sequência de células de água com terra ao lado
        for (di in intArrayOf(-1, 1)) for (i in 0 until m.nx) {
            var j = 0
            while (j < m.nz) {
                if (!(m.wet(i, j) && !m.wet(i + di, j))) { j++; continue }
                var j1 = j; while (j1 < m.nz && m.wet(i, j1) && !m.wet(i + di, j1)) j1++
                val x = m.ox + (if (di < 0) i else i + 1) * c; val za = m.oz + j * c; val zb = m.oz + j1 * c
                quad(floatArrayOf(x, 0f, za, za, 0f), floatArrayOf(x, fy, za, za, fy), floatArrayOf(x, fy, zb, zb, fy), floatArrayOf(x, 0f, zb, zb, 0f), floatArrayOf(-di.toFloat(), 0f, 0f), 1f)
                val xe = x + di * e
                quad(floatArrayOf(x, y, za, x, za), floatArrayOf(x, y, zb, x, zb), floatArrayOf(xe, y, zb, xe, zb), floatArrayOf(xe, y, za, xe, za), floatArrayOf(0f, 1f, 0f), 2f)
                j = j1
            }
        }
        for (dj in intArrayOf(-1, 1)) for (j in 0 until m.nz) {
            var i = 0
            while (i < m.nx) {
                if (!(m.wet(i, j) && !m.wet(i, j + dj))) { i++; continue }
                var i1 = i; while (i1 < m.nx && m.wet(i1, j) && !m.wet(i1, j + dj)) i1++
                val z = m.oz + (if (dj < 0) j else j + 1) * c; val xa = m.ox + i * c; val xb = m.ox + i1 * c
                quad(floatArrayOf(xa, 0f, z, xa, 0f), floatArrayOf(xa, fy, z, xa, fy), floatArrayOf(xb, fy, z, xb, fy), floatArrayOf(xb, 0f, z, xb, 0f), floatArrayOf(0f, 0f, -dj.toFloat()), 1f)
                val ze = z + dj * e
                quad(floatArrayOf(xa, y, z, xa, z), floatArrayOf(xb, y, z, xb, z), floatArrayOf(xb, y, ze, xb, ze), floatArrayOf(xa, y, ze, xa, ze), floatArrayOf(0f, 1f, 0f), 2f)
                i = i1
            }
        }
        return o.toFloatArray()
    }
    /** superfície da água de uma piscina com máscara (uma profundidade só, por isso sem espuma na margem) */
    private fun waterMask(p: Pool): FloatArray {
        val m = p.mask!!; val c = m.cell; val d = p.wl - p.floorAt(p.z0)
        val o = ArrayList<Float>()
        fun v(x: Float, z: Float) { o.add(x); o.add(p.wl); o.add(z); o.add(d) }
        for (r in rects(m)) {
            val xa = m.ox + r[0] * c; val xb = m.ox + r[1] * c; val za = m.oz + r[2] * c; val zb = m.oz + r[3] * c
            v(xa, za); v(xb, za); v(xb, zb); v(xa, za); v(xb, zb); v(xa, zb)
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
        if (p.mask != null) return waterMask(p)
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
