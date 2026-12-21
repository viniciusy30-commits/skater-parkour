package com.skaterparkour.app

import kotlin.math.*

/** Paredão da cachoeira (Ilha da Casa). Os mesmos números estão em tools/casa/paredao.py. */
object Paredao {
    const val TOPO = 14f
    private const val X0 = -13f
    private const val X1 = 10f
    private const val Z0 = -26f
    private const val Z1 = -20f

    fun noTopo(x: Float, z: Float) = x in X0..X1 && z in Z0..Z1
    private fun naEscada(x: Float, z: Float) = x > X1 && x <= 17.1f && z in -23f..-21f
    private fun degrau(x: Float) = Casa.BASE + (min(12, ((17.1f - x) / 0.55f).toInt()) + 1) * 5f / 13f
    fun chao(x: Float, z: Float): Float = when {
        naEscada(x, z) -> degrau(x)
        noTopo(x, z) -> TOPO
        else -> Casa.VAZIO
    }

    /** em cima do paredão ou na escada: ali a borda redonda da ilha não segura */
    fun foraDaBorda(x: Float, y: Float, z: Float) =
        (naEscada(x, z) && y >= degrau(x) - 0.6f) || (noTopo(x, z) && y >= TOPO - 0.6f)

    /** a rocha é maciça por baixo do topo; pilares, árvores e parapeito seguram em cima */
    fun prender(f: Fighter, raio: Float) {
        if (f.y >= TOPO - 0.45f) {
            // parapeito invisível nas beiradas que dão para o mar
            if (f.y < TOPO + 1.2f && f.z < -23f && f.z > Z0 - 1f && f.x > X0 - 1f && f.x < X1 + 1f) {
                f.x = f.x.coerceIn(X0 + raio, X1 - raio); f.z = max(f.z, Z0 + raio)
            }
            if (f.y < TOPO + 2.2f) {
                val s = floatArrayOf(-5f, -23.2f, 0.35f, 1.6f, -23.2f, 0.35f, -11.3f, -24.3f, 0.25f,
                    -7.6f, -21.6f, 0.25f, 4.6f, -24.6f, 0.25f, 8.4f, -21.3f, 0.25f)
                var i = 0
                while (i < s.size) { empurrar(f, s[i], s[i + 1], s[i + 2] + raio); i += 3 }
                // arco do portal
                if (f.x > -4.3f && f.x < 0.9f && abs(f.z + 23.2f) < 0.4f + raio) f.z = if (f.z > -23.2f) -22.8f + raio else -23.6f - raio
            }
            return
        }
        // lado da escada: mais alto que um passo vira parede
        if (naEscada(f.x, f.z)) {
            if (f.y < degrau(f.x) - 0.6f && f.y > Casa.BASE - 1f) f.z = if (f.z > -22f) -21f + raio else -23f - raio
            return
        }
        if (f.x <= X0 - raio || f.x >= X1 + raio || f.z <= Z0 - raio || f.z >= Z1 + raio) return
        val o = f.x - (X0 - raio); val l = X1 + raio - f.x; val s = f.z - (Z0 - raio); val n = Z1 + raio - f.z
        val m = min(min(o, l), min(s, n))
        if (m == n) f.z = Z1 + raio else if (m == s) f.z = Z0 - raio else if (m == o) f.x = X0 - raio else f.x = X1 + raio
    }

    private fun empurrar(f: Fighter, x: Float, z: Float, m: Float) {
        val dx = f.x - x; val dz = f.z - z; val d = hypot(dx, dz)
        if (d < m && d > 1e-4f) { f.x = x + dx / d * m; f.z = z + dz / d * m }
    }
}
