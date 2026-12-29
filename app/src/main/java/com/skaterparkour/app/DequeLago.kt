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

    // as mesmas pedras bege da cerca e do caminho
    private val LAJES = intArrayOf(0xe6d8b6, 0xdccba8, 0xefe1c2, 0xd5c5a3)
    private const val REJUNTE = 0x9d917e
    private const val PEDRA_CLARA = 0xe0d6c5
    private const val PEDRA_MEDIA = 0xd6cdbc
    private const val PEDRA_FUSTE = 0xcbc2b2
    private const val OURO = 0xe6bd62
    private const val LUZ = 0xffdc8c
    private const val AZUL = 0x8fe8ff
    private const val FOLHA = 0x5f9c48
    private const val P = 28f / 255f   // material de pedra, o mesmo da cerca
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
    internal fun viga(m: Malha, a: FloatArray, b: FloatArray, w: Float, c: Int, e: Float = 0f) {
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
        m.torno(x, y, z, floatArrayOf(0f, 0f, 0.22f, 0f, 0.34f, 0.42f, 0.38f, 0.5f, 0f, 0.48f), 1f, PEDRA_CLARA, P, 10)
        flor(m, x, y + 0.72f, z, 0.36f, FOLHA)
        for (k in 0..8) {
            val t = k * 2.4f; val r = 0.1f + 0.03f * (k % 4) * 2
            flor(m, x + r * cos(t), y + 0.78f + 0.045f * (k % 5), z + r * sin(t), 0.14f, FLORES[k % 2])
        }
    }

    fun construir(m: Malha, y: Float) {
        // piso: rejunte embaixo e lajes por cima, como as do caminho
        var z = -24.45f; var k = 0
        while (z - 0.55f >= Z1 - 0.2f) {
            val fundo = max(Z1, z - 0.62f); val zc = (z + fundo) / 2f
            val corte = max(0f, CH - (zc - Z1))
            val a = X0 + corte; val b = X1 - corte
            m.caixa(CX, y - 0.1f, zc, b - a, 0.2f, z - fundo, REJUNTE, P)
            var x = a
            var larg = if (k % 2 == 0) 0.85f else 0.48f
            while (x < b - 0.05f) {
                val fim = if (b - (x + larg) < 0.3f) b else x + larg
                m.caixa((x + fim) / 2f, y + 0.005f, zc, fim - x - 0.04f, 0.05f, z - fundo - 0.04f, LAJES[(k * 3 + (x * 5).toInt() + 40) % 4], P)
                x = fim; larg = 0.85f
            }
            z = fundo; k++
        }
        fun losango(x: Float, z: Float, r: Float, h: Float, c: Int, e: Float) =
            m.quad(floatArrayOf(x, h, z + r, x + r * 0.7f, h, z, x, h, z - r, x - r * 0.7f, h, z), c, e)
        fun cristal(x: Float, z: Float, r: Float) {
            losango(x, z, r * 1.5f, y + 0.042f, REJUNTE, P); losango(x, z, r, y + 0.048f, AZUL, 0.55f)
        }
        cristal(CX, -24.8f, 0.16f); cristal(CX, -25.45f, 0.16f); cristal(CX, -28.15f, 0.14f)
        // mandala de pedra no centro
        val rz = -26.75f
        m.torno(CX, y + 0.036f, rz, floatArrayOf(1.14f, 0f, 1.04f, 0.012f, 0f, 0.012f), 1f, REJUNTE, P, 32)
        m.torno(CX, y + 0.052f, rz, floatArrayOf(0.98f, 0f, 0f, 0.004f), 1f, PEDRA_CLARA, P, 32)
        for (i in 0..7) {
            val t = i * PI.toFloat() / 4f; val r = if (i % 2 == 0) 0.92f else 0.6f
            val h = y + 0.062f + i * 0.0004f
            val o = floatArrayOf(CX, h, rz); val p = floatArrayOf(CX + r * cos(t), h, rz + r * sin(t))
            val e1 = floatArrayOf(CX + 0.2f * cos(t + 0.8f), h, rz + 0.2f * sin(t + 0.8f))
            val e2 = floatArrayOf(CX + 0.2f * cos(t - 0.8f), h, rz + 0.2f * sin(t - 0.8f))
            m.tri(o + e1 + p, 0xb5a791, P); m.tri(o + p + e2, 0x8f877a, P)
        }
        losango(CX, rz, 0.24f, y + 0.072f, AZUL, 0.6f)

        // cerca de pedra: os mesmos postes e as duas travessas da cerca da plataforma
        val c = arrayOf(floatArrayOf(X0, ZA), floatArrayOf(X0, Z1 + CH), floatArrayOf(X0 + CH, Z1),
            floatArrayOf(X1 - CH, Z1), floatArrayOf(X1, Z1 + CH), floatArrayOf(X1, ZB))
        for (i in 0 until c.size - 1) {
            val a = c[i]; val b = c[i + 1]
            val dx = b[0] - a[0]; val dz = b[1] - a[1]
            val comp = hypot(dx, dz); val ang = atan2(dz, dx)
            val mx = (a[0] + b[0]) / 2f; val mz = (a[1] + b[1]) / 2f
            m.caixaRot(mx, y - 0.2f, mz, comp + 0.3f, 0.32f, 0.34f, ang, PEDRA_MEDIA, P)    // moldura do piso
            m.caixaRot(mx, y + 0.02f, mz, comp + 0.36f, 0.1f, 0.42f, ang, PEDRA_CLARA, P)
            for (alt in floatArrayOf(0.40f, 0.78f)) m.caixaRot(mx, y + alt, mz, comp, 0.14f, 0.17f, ang, PEDRA_FUSTE, P)
            // flores caindo pela borda
            val fx = dz / comp; val fz = -dx / comp
            val s = if ((mx - CX) * fx + (mz + 26.4f) * fz > 0f) 0.24f else -0.24f
            for (j in 0 until (comp / 0.8f).toInt()) {
                val u = (j + 0.5f) * 0.8f / comp
                val x = a[0] + dx * u + fx * s; val zz = a[1] + dz * u + fz * s
                for (q in 0..(1 + (j * 3 + i) % 4)) {
                    val yy = y - 0.3f - q * 0.2f
                    flor(m, x + 0.05f * sin(q * 2f + j), yy, zz, 0.12f - q * 0.01f, FOLHA)
                    if ((q + j) % 3 == 0) flor(m, x + fx * s * 0.3f, yy, zz + fz * s * 0.3f, 0.07f, FLORES[(j + q) % 4])
                }
            }
        }
        val bola = floatArrayOf(0f, -0.23f, 0.15f, -0.17f, 0.23f, 0f, 0.15f, 0.17f, 0f, 0.23f)
        val capa = floatArrayOf(0.34f, 0f, 0.45f, 0.06f, 0.45f, 0.16f, 0.34f, 0.22f, 0f, 0.22f)
        for ((i, p) in c.withIndex()) {
            val x = p[0]; val zz = p[1]
            m.caixa(x, y + 0.575f, zz, 0.6f, 1.15f, 0.6f, PEDRA_FUSTE, P)
            m.caixa(x, y + 0.1f, zz, 0.78f, 0.2f, 0.78f, PEDRA_MEDIA, P)
            m.torno(x, y + 1.15f, zz, capa, 1f, PEDRA_CLARA, P, 12)
            if (i == 2 || i == 3) {                       // lanternas de pedra na ponta
                m.caixa(x, y + 1.55f, zz, 0.26f, 0.36f, 0.26f, LUZ, 1f)
                for (sx in intArrayOf(-1, 1)) for (sz in intArrayOf(-1, 1))
                    m.caixa(x + sx * 0.15f, y + 1.55f, zz + sz * 0.15f, 0.07f, 0.4f, 0.07f, PEDRA_MEDIA, P)
                m.torno(x, y + 1.74f, zz, floatArrayOf(0.3f, 0f, 0.1f, 0.18f, 0f, 0.3f), 1f, PEDRA_CLARA, P, 8)
            } else m.torno(x, y + 1.53f, zz, bola, 1f, PEDRA_FUSTE, P, 12)
        }
        // banco de pedra com almofadas, virado para o caminho
        val bz = Z1 + 0.62f
        m.caixa(CX, y + 0.44f, bz, 1.9f, 0.14f, 0.6f, PEDRA_CLARA, P)
        m.caixa(CX, y + 0.86f, bz - 0.28f, 1.9f, 0.32f, 0.14f, PEDRA_MEDIA, P)
        for (s in intArrayOf(-1, 1)) {
            m.caixa(CX + s * 0.8f, y + 0.2f, bz, 0.26f, 0.38f, 0.56f, PEDRA_FUSTE, P)
            m.caixa(CX + s * 0.8f, y + 0.66f, bz - 0.28f, 0.16f, 0.32f, 0.14f, PEDRA_FUSTE, P)
            m.caixa(CX + s * 0.45f, y + 0.55f, bz + 0.02f, 0.68f, 0.1f, 0.46f, FLORES[if (s < 0) 0 else 1])
        }
        vaso(m, X0 + 0.65f, y + 0.03f, -25.3f)
        vaso(m, X1 - 0.65f, y + 0.03f, -25.0f)
        // mísulas de pedra em degraus, presas na muralha
        for (x in floatArrayOf(X0 + 0.4f, CX, X1 - 0.4f)) {
            val ate = if (x == CX) 4.2f else 3.3f
            for (j in 0..4) {
                val comp = ate * (1f - j * 0.19f)
                m.caixa(x, y - 0.45f - j * 0.42f, -24.3f - comp / 2f, 0.5f - j * 0.03f, 0.42f, comp, if (j % 2 == 0) PEDRA_MEDIA else PEDRA_FUSTE, P)
            }
        }
    }
}
