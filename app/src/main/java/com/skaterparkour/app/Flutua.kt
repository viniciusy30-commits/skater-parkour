package com.skaterparkour.app

import kotlin.math.sin

/**
 * As duas ilhas da casa flutuam no céu: sobem e descem devagar, cada uma no seu ritmo.
 * É só visual (a física continua no referencial fixo da ilha): o mapa, a água e o personagem são deslocados juntos pelo mesmo valor.
 */
object Flutua {
    /** x que separa a ilha da cachoeira (x menor) da ilha da casa */
    const val CORTE = -23.8f

    private fun seg(): Double = (System.nanoTime() / 1_000_000L) / 1000.0

    /** deslocamento vertical da ilha da cachoeira */
    fun a(): Float { val t = seg(); return (0.26 * sin(t * 0.62) + 0.06 * sin(t * 1.31 + 1.0)).toFloat() }

    /** deslocamento vertical da ilha da casa */
    fun b(): Float { val t = seg(); return (0.24 * sin(t * 0.54 + 2.1) + 0.05 * sin(t * 1.17 + 0.4)).toFloat() }

    fun em(x: Float): Float = if (x < CORTE) a() else b()
}
