package com.skaterparkour.app

/**
 * Formas das peças, usadas na tela 2D (XadrezView) e nas peças 3D em cima da mesa da sala.
 * Medidas em centésimos de casa. Perfil = meio-perfil (raio, altura) de baixo para cima; o último ponto fica no eixo.
 * Tipos: 1 peão, 2 cavalo, 3 bispo, 4 torre, 5 dama, 6 rei.
 */
object XadrezForma {
    val perfil: Array<FloatArray> = arrayOf(
        floatArrayOf(),
        floatArrayOf(30f, 0f, 30f, 7f, 21f, 12f, 12f, 30f, 19f, 34f, 0f, 34f),
        floatArrayOf(30f, 0f, 30f, 8f, 22f, 14f, 18f, 22f, 0f, 22f),
        floatArrayOf(31f, 0f, 31f, 7f, 20f, 13f, 11f, 40f, 19f, 44f, 19f, 48f, 12f, 54f, 0f, 54f),
        floatArrayOf(32f, 0f, 32f, 8f, 22f, 14f, 18f, 44f, 27f, 48f, 27f, 62f, 0f, 62f),
        floatArrayOf(33f, 0f, 33f, 8f, 22f, 14f, 12f, 52f, 24f, 60f, 24f, 64f, 0f, 64f),
        floatArrayOf(33f, 0f, 33f, 8f, 22f, 14f, 12f, 52f, 24f, 60f, 24f, 64f, 0f, 64f)
    )

    /** círculos extras: x, y, raio */
    val circulos: Array<FloatArray> = arrayOf(
        floatArrayOf(),
        floatArrayOf(0f, 44f, 13f),
        floatArrayOf(),
        floatArrayOf(0f, 62f, 13f, 0f, 80f, 4.5f),
        floatArrayOf(),
        floatArrayOf(-20f, 70f, 5f, -10f, 73f, 5f, 0f, 75f, 5.5f, 10f, 73f, 5f, 20f, 70f, 5f),
        floatArrayOf()
    )

    /** retângulos extras: x0, y0, x1, y1 */
    val retangulos: Array<FloatArray> = arrayOf(

        floatArrayOf(),
        floatArrayOf(),
        floatArrayOf(),
        floatArrayOf(),
        floatArrayOf(-26f, 62f, -16f, 72f, -5f, 62f, 5f, 72f, 16f, 62f, 26f, 72f),
        floatArrayOf(),
        floatArrayOf(-4f, 64f, 4f, 88f, -11f, 74f, 11f, 81f)
    )

    /** silhueta da cabeça do cavalo (olhando para a esquerda): pares x, y */
    val cavalo = floatArrayOf(-26f, 8f, -18f, 38f, -28f, 50f, -26f, 58f, -8f, 76f, 2f, 82f, 8f, 70f, 20f, 60f, 26f, 30f, 28f, 8f)
}
