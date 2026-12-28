package com.skaterparkour.app

import kotlin.math.*

/** Deque-mirante sobre o lago, no fim do caminho dos fundos da plataforma da casa. */
object DequeLago {
    const val X0 = -2.9f
    const val X1 = 2.5f
    const val ZA = -24.67f          // onde a cerca encontra o lado X0
    const val ZB = -24.11f          // onde a cerca encontra o lado X1
    private const val Z1 = -28.9f   // ponta sobre o lago
    private const val CH = 1.3f     // canto chanfrado
    private const val CX = (X0 + X1) / 2f

    private val MADEIRA = intArrayOf(0xa9744a, 0x966440, 0xb78255, 0x9e6b45)
    private const val ESCURA = 0x553522
    private const val CLARA = 0xe8d7b4
    private const val OURO = 0xe6bd62
    private const val LUZ = 0xffdc8c
    private const val AZUL = 0x8fdcff
    private const val FOLHA = 0x5f9c48
    private val FLORES = intArrayOf(0xf4a6c8, 0xc3a0ee, 0xfff0f6, 0x9fb8ff)

    fun em(x: Float, z: Float, folga: Float = 0.25f): Boolean =
        x > X0 + folga && x < X1 - folga && z > Z1 + folga && z < -23.8f &&
            (x - X0) + (z - Z1) > CH + folga && (X1 - x) + (z - Z1) > CH + folga

    /** o guarda-corpo segura quem está no deque */
    fun prender(f: Fighter): Boolean {
        if (f.z > ZB || f.z < Z1 - 1f || f.x < X0 - 0.8f || f.x > X1 + 0.8f) return false
        f.z = max(f.z, Z1 + 0.35f)
        val corte = max(0f, CH + 0.35f - (f.z - Z1))
        f.x = f.x.coerceIn(X0 + 0.3f + corte, X1 - 0.3f - corte)
        return true
    }

    /** viga reta entre dois pontos quaisquer (escoras, cordões, galhos) */
    private fun viga(m: Malha, a: FloatArray, b: FloatArray, w: Float, c: Int, e: Float = 0f) {
        val dx = b[0] - a[0]; val dy = b[1] - a[1]; val dz = b[2] - a[2]
        val h = hypot(dx, dz)
        val sx = if (h > 1e-4f) -dz / h * w / 2 else w / 2
        val sz = if (h > 1e-4f) dx / h * w / 2 else 0f
        val l = max(1e-4f, sqrt(dx * dx + dy * dy + dz * dz))
        // segunda direção = eixo x lado
        val ux = (dy * sz) / l; val uy = (dz * sx - dx * sz) / l; val uz = (-dy * sx) / l
        val o = arrayOf(floatArrayOf(sx, 0f, sz), floatArrayOf(ux, uy, uz), floatArrayOf(-sx, 0f, -sz), floatArrayOf(-ux, -uy, -uz))
        for (i in 0..3) {
            val p = o[i]; val q = o[(i + 1) % 4]
            val v = floatArrayOf(a[0] + p[0], a[1] + p[1], a[2] + p[2], a[0] + q[0], a[1] + q[1], a[2] + q[2],
                b[0] + q[0], b[1] + q[1], b[2] + q[2], b[0] + p[0], b[1] + p[1], b[2] + p[2])
            m.quad(v, c, e)
        }
    }

    private fun flor(m: Malha, x: Float, y: Float, z: Float, r: Float, c: Int) {
        m.torno(x, y, z, floatArrayOf(0f, -0.7f, 0.8f, -0.35f, 1f, 0.15f, 0.65f, 0.6f, 0f, 0.75f), r, c, 0f, 5)
    }

    /** vaso de pedra com arbusto florido */
    private fun vaso(m: Malha, x: Float, y: Float, z: Float) {
        m.torno(x, y, z, floatArrayOf(0f, 0f, 0.22f, 0f, 0.34f, 0.42f, 0.38f, 0.5f, 0f, 0.48f), 1f, CLARA, 0f, 10)
        flor(m, x, y + 0.72f, z, 0.36f, FOLHA)
        for (k in 0..8) {
            val t = k * 2.4f; val r = 0.1f + 0.03f * (k % 4) * 2
            flor(m, x + r * cos(t), y + 0.78f + 0.045f * (k % 5), z + r * sin(t), 0.14f, FLORES[k % 2])
        }
    }

    fun construir(m: Malha, y: Float) {
        // tábuas
        var z = -24.45f; var k = 0
        while (z - 0.34f >= Z1 - 0.01f) {
            val zc = z - 0.17f
            val corte = max(0f, CH - (zc - Z1))
            val meio = CX + ((k * 7) % 5 - 2) * 0.35f          // emendas desencontradas
            val a = X0 + corte; val b = X1 - corte
            m.caixa((a + meio - 0.012f) / 2f, y - 0.02f, zc, meio - 0.012f - a, 0.14f, 0.31f, MADEIRA[k % 4])
            m.caixa((meio + 0.012f + b) / 2f, y - 0.02f, zc, b - meio - 0.012f, 0.14f, 0.31f, MADEIRA[(k + 2) % 4])
            z -= 0.34f; k++
        }
        // soleira de pedra com três losangos azuis, continuando o caminho
        m.caixa(CX, y + 0.02f, -24.25f, X1 - X0 - 0.3f, 0.12f, 0.45f, CLARA)
        fun losango(x: Float, z: Float, r: Float, h: Float, c: Int, e: Float) =
            m.quad(floatArrayOf(x, h, z + r, x + r * 0.7f, h, z, x, h, z - r, x - r * 0.7f, h, z), c, e)
        for (i in -1..1) { losango(CX + i * 1.3f, -24.25f, 0.19f, y + 0.085f, OURO, 0f); losango(CX + i * 1.3f, -24.25f, 0.13f, y + 0.09f, AZUL, 0.5f) }
        // rosa dos ventos embutida no centro
        val rz = -26.6f
        m.torno(CX, y + 0.055f, rz, floatArrayOf(1.12f, 0f, 1.0f, 0.012f), 1f, OURO, 0f, 32)
        for (i in 0..7) {
            val t = i * PI.toFloat() / 4f; val r = if (i % 2 == 0) 0.96f else 0.6f
            val p = floatArrayOf(CX + r * cos(t), y + 0.064f + i * 0.0004f, rz + r * sin(t))
            val e1 = floatArrayOf(CX + 0.19f * cos(t + 0.8f), p[1], rz + 0.19f * sin(t + 0.8f))
            val e2 = floatArrayOf(CX + 0.19f * cos(t - 0.8f), p[1], rz + 0.19f * sin(t - 0.8f))
            val o = floatArrayOf(CX, p[1], rz)
            m.tri(o + e1 + p, CLARA); m.tri(o + p + e2, OURO)
        }
        losango(CX, rz, 0.24f, y + 0.075f, AZUL, 0.6f)

        // contorno do deque
        val c = arrayOf(floatArrayOf(X0, ZA), floatArrayOf(X0, Z1 + CH), floatArrayOf(X0 + CH, Z1),
            floatArrayOf(X1 - CH, Z1), floatArrayOf(X1, Z1 + CH), floatArrayOf(X1, ZB))
        for (i in 0 until c.size - 1) {
            val a = c[i]; val b = c[i + 1]
            val dx = b[0] - a[0]; val dz = b[1] - a[1]
            val comp = hypot(dx, dz); val ang = atan2(dz, dx)
            val mx = (a[0] + b[0]) / 2f; val mz = (a[1] + b[1]) / 2f
            m.caixaRot(mx, y - 0.13f, mz, comp + 0.14f, 0.36f, 0.18f, ang, ESCURA)   // viga de borda
            m.caixaRot(mx, y - 0.02f, mz, comp + 0.2f, 0.05f, 0.21f, ang, OURO)      // filete dourado
            m.caixaRot(mx, y + 1.02f, mz, comp + 0.1f, 0.12f, 0.2f, ang, ESCURA)     // corrimão
            m.caixaRot(mx, y + 0.24f, mz, comp, 0.08f, 0.09f, ang, ESCURA)
            // balaústres torneados
            val n = max(1, (comp / 0.36f).toInt())
            for (j in 1 until n) {
                val u = j.toFloat() / n
                m.torno(a[0] + dx * u, y + 0.26f, a[1] + dz * u,
                    floatArrayOf(0.03f, 0f, 0.065f, 0.2f, 0.03f, 0.45f, 0.04f, 0.72f), 1f, CLARA, 0f, 6)
            }
            // cordão de luzinhas pendurado por fora
            val fx = dz / comp * 0.14f; val fz = -dx / comp * 0.14f
            val sinal = if ((mx + fx - CX) * (mx - CX) + (mz + fz + 26.4f) * (mz + 26.4f) > (mx - CX) * (mx - CX) + (mz + 26.4f) * (mz + 26.4f)) 1f else -1f
            var antes: FloatArray? = null
            for (j in 0..8) {
                val u = j / 8f
                val p = floatArrayOf(a[0] + dx * u + fx * sinal, y + 0.93f - 0.32f * 4f * u * (1f - u), a[1] + dz * u + fz * sinal)
                antes?.let { viga(m, it, p, 0.025f, ESCURA) }
                if (j in 1..7) m.caixa(p[0], p[1] - 0.07f, p[2], 0.07f, 0.09f, 0.07f, LUZ, 1f)
                antes = p
            }
            // trepadeira florida caindo da borda
            for (j in 0 until (comp / 0.45f).toInt()) {
                val u = (j + 0.5f) * 0.45f / comp
                val x = a[0] + dx * u + fx * sinal; val zz = a[1] + dz * u + fz * sinal
                for (q in 0..(2 + (j * 5 + i) % 5)) {
                    val yy = y - 0.2f - q * 0.2f
                    flor(m, x + 0.05f * sin(q * 2f + j), yy, zz, 0.12f - q * 0.009f, FOLHA)
                    if ((q + j) % 3 == 0) flor(m, x + fx * sinal * 0.5f, yy, zz + fz * sinal * 0.5f, 0.07f, FLORES[(j + q) % 4])
                }
            }
        }
        // pilares com lanternas
        for ((i, p) in c.withIndex()) {
            val x = p[0]; val zz = p[1]
            m.caixa(x, y + 0.55f, zz, 0.26f, 1.3f, 0.26f, ESCURA)
            m.caixa(x, y + 1.22f, zz, 0.38f, 0.08f, 0.38f, OURO)
            if (i == 1 || i == 4 || i == 0 || i == 5) {
                m.caixa(x, y + 1.46f, zz, 0.24f, 0.36f, 0.24f, LUZ, 1f)
                for (sx in intArrayOf(-1, 1)) for (sz in intArrayOf(-1, 1))
                    m.caixa(x + sx * 0.13f, y + 1.46f, zz + sz * 0.13f, 0.04f, 0.4f, 0.04f, ESCURA)
                m.torno(x, y + 1.66f, zz, floatArrayOf(0.26f, 0f, 0.08f, 0.16f, 0f, 0.3f), 1f, OURO, 0f, 8)
            } else flor(m, x, y + 1.38f, zz, 0.15f, OURO)
        }
        // banco virado para o caminho, encostado na ponta, com almofadas
        val bz = Z1 + 0.55f
        m.caixa(CX, y + 0.45f, bz, 1.9f, 0.12f, 0.6f, MADEIRA[2])
        m.caixa(CX, y + 0.88f, bz - 0.27f, 1.9f, 0.3f, 0.09f, MADEIRA[0])
        for (s in intArrayOf(-1, 1)) {
            m.caixa(CX + s * 0.86f, y + 0.24f, bz, 0.12f, 0.42f, 0.55f, ESCURA)
            m.caixa(CX + s * 0.86f, y + 0.68f, bz - 0.27f, 0.09f, 0.45f, 0.09f, ESCURA)
            m.caixa(CX + s * 0.48f, y + 0.57f, bz, 0.7f, 0.13f, 0.48f, FLORES[if (s < 0) 0 else 1])
        }
        vaso(m, X0 + 0.55f, y + 0.05f, -25.2f)
        vaso(m, X1 - 0.55f, y + 0.05f, -24.95f)
        // vigas de baixo e mãos-francesas presas na parede
        for (x in floatArrayOf(X0 + 0.35f, CX, X1 - 0.35f)) {
            val ponta = if (x == CX) Z1 + 0.3f else Z1 + 1.1f
            viga(m, floatArrayOf(x, y - 0.22f, -24.3f), floatArrayOf(x, y - 0.22f, ponta), 0.22f, ESCURA)
            viga(m, floatArrayOf(x, y - 3.1f, -24.3f), floatArrayOf(x, y - 0.3f, ponta + 0.5f), 0.24f, MADEIRA[1])
            viga(m, floatArrayOf(x, y - 1.6f, -24.3f), floatArrayOf(x, y - 1.6f, -25.9f), 0.14f, ESCURA)
            m.caixa(x, y - 3.15f, -24.35f, 0.45f, 0.35f, 0.25f, CLARA)
        }
    }
}
