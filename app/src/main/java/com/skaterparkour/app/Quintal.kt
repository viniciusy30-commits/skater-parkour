package com.skaterparkour.app

import kotlin.math.*

/** Mirante, fontes termais e pomar (Ilha da Casa). Os mesmos números estão em tools/casa/lazer.py. */
object Quintal {
    private const val X0 = -39f
    private const val Z0 = -9f
    private const val Z1 = 1f


    fun noDeck(x: Float, z: Float) = x >= X0 && x <= -31.5f && z >= Z0 && z <= Z1
    fun chao(x: Float, z: Float): Float = if (noDeck(x, z)) Casa.BASE else Casa.VAZIO

    /** troncos, postes, fogueira, bancos e lanternas: x, z, raio */
    private val SOLIDOS = floatArrayOf(
        -35.6f,-4f,0.85f, -37.6f,-4.5f,0.3f, -37.6f,-3.5f,0.3f,
        -36.1f,-6f,0.3f, -35.1f,-6f,0.3f, -36.1f,-2f,0.3f, -35.1f,-2f,0.3f,
        -25f,7.9f,0.25f, -19.6f,10.4f,0.25f, -13.8f,7.8f,0.25f,
        -18f,12.2f,0.25f, -15.6f,12.2f,0.25f,
        -12.2f,9.6f,0.15f, -9f,9.6f,0.15f, -12.2f,12.6f,0.15f, -9f,12.6f,0.15f,
        -11.1f,11.9f,0.35f, -10.1f,11.9f,0.35f,
        -24.6f,-16f,0.3f, -20.5f,-16f,0.3f, -17f,-16.2f,0.3f, -20.6f,-19.2f,0.2f)

    fun prender(f: Fighter, raio: Float, noAr: Boolean) {
        if (f.y > Casa.BASE + 1.2f || f.y < Casa.BASE - 1.5f) return
        // guarda-corpo do mirante
        if (!noAr && f.x < -32.5f && f.x > X0 - 1f && f.z > Z0 - 1f && f.z < Z1 + 1f) {
            f.x = max(f.x, X0 + raio); f.z = f.z.coerceIn(Z0 + raio, Z1 - raio)
        }
        var i = 0
        while (i < SOLIDOS.size) {
            val dx = f.x - SOLIDOS[i]; val dz = f.z - SOLIDOS[i + 1]; val d = hypot(dx, dz); val m = SOLIDOS[i + 2] + raio
            if (d < m && d > 1e-4f) { f.x = SOLIDOS[i] + dx / d * m; f.z = SOLIDOS[i + 1] + dz / d * m }
            i += 3
        }
    }
}
