package com.skaterparkour.app

import kotlin.math.sin

/**
 * O reino mágico inteiro flutua no espaço: todas as ilhas e as pontes de arco-íris sobem e descem juntas,
 * no mesmo ritmo, para as pontes nunca descolarem das ilhas.
 * É só visual (a física continua no referencial fixo do reino): o mapa, a água e o personagem são deslocados juntos pelo mesmo valor.
 */
object Flutua {
    /** x que separava as duas ilhas antigas (mantido só para os shaders, que agora usam o mesmo valor dos dois lados) */
    const val CORTE = -23.8f

    private fun seg(): Double = (System.nanoTime() / 1_000_000L) / 1000.0

    /** deslocamento vertical do reino inteiro */
    fun a(): Float { val t = seg(); return (0.24 * sin(t * 0.56) + 0.05 * sin(t * 1.23 + 1.0)).toFloat() }

    fun b(): Float = a()

    fun em(x: Float): Float = a()
}
