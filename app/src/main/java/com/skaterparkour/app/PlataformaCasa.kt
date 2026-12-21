package com.skaterparkour.app

import java.nio.FloatBuffer
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Ilha isolada da casa: disco contínuo, borda de pedra em camadas e anel de passeio. */
object PlataformaCasa {
    const val CENTRO_X = -17.5f
    const val CENTRO_Z = -4.0f
    const val RAIO = 18.06f
    private const val SEG = 96

    fun criarMalha(): Pair<FloatBuffer, Int> {
        val m = Malha()
        val y = Casa.BASE + 0.012f
        val angStep = 2f * PI.toFloat() / SEG

        fun p(r: Float, h: Float, a: Float): FloatArray = floatArrayOf(
            CENTRO_X + r * cos(a), h, CENTRO_Z - r * sin(a)
        )
        fun pontos(a: Float, b: Float, r0: Float, h0: Float, r1: Float, h1: Float): FloatArray {
            val q0 = p(r0, h0, a); val q1 = p(r1, h1, a)
            val q2 = p(r1, h1, b); val q3 = p(r0, h0, b)
            return floatArrayOf(
                q0[0], q0[1], q0[2], q1[0], q1[1], q1[2],
                q2[0], q2[1], q2[2], q3[0], q3[1], q3[2]
            )
        }
        fun anel(r0: Float, r1: Float, altura: Float, cor: Int, material: Float) {
            for (i in 0 until SEG) {
                val a = i * angStep; val b = (i + 1) * angStep
                m.quad(pontos(a, b, r0, altura, r1, altura), cor, material)
            }
        }
        fun faixa(r0: Float, h0: Float, r1: Float, h1: Float, cor: Int, material: Float) {
            for (i in 0 until SEG) {
                val a = i * angStep; val b = (i + 1) * angStep
                // A ordem original mantém as normais voltadas para fora, mesmo nas faixas descendentes.
                m.quad(pontos(a, b, r0, h0, r1, h1), cor, material)
            }
        }

        // Gramado liso e completo; a malha fan fecha o disco sem emendas nem buracos.
        val centro = p(0f, y, 0f)
        for (i in 0 until SEG) {
            val a = i * angStep; val b = (i + 1) * angStep
            val a0 = p(17.05f, y, a); val b0 = p(17.05f, y, b)
            m.tri(floatArrayOf(
                centro[0], centro[1], centro[2],
                a0[0], a0[1], a0[2], b0[0], b0[1], b0[2]
            ), 0x659C4E, 0.047f)
        }

        // Dois anéis baixos de passeio em pedra dão acabamento circular ao gramado.
        anel(14.55f, 14.82f, y + 0.008f, 0x9F927C, 0.11f)
        anel(17.05f, 17.74f, y + 0.008f, 0xB5A587, 0.11f)
        anel(17.74f, 18.06f, y + 0.008f, 0xD0BD93, 0.11f)

        // Casca facetada e afunilada: a borda permanece redonda de qualquer ângulo.
        faixa(18.06f, y, 18.35f, Casa.BASE - 0.34f, 0x817766, 0.094f)
        faixa(18.35f, Casa.BASE - 0.34f, 18.12f, Casa.BASE - 1.15f, 0x65717A, 0.11f)
        faixa(18.12f, Casa.BASE - 1.15f, 17.20f, Casa.BASE - 2.35f, 0x81735F, 0.094f)
        faixa(17.20f, Casa.BASE - 2.35f, 15.55f, Casa.BASE - 4.05f, 0x596871, 0.11f)
        faixa(15.55f, Casa.BASE - 4.05f, 12.45f, Casa.BASE - 5.85f, 0x736650, 0.094f)
        faixa(12.45f, Casa.BASE - 5.85f, 8.30f, Casa.BASE - 7.35f, 0x4F5B66, 0.11f)
        faixa(8.30f, Casa.BASE - 7.35f, 3.10f, Casa.BASE - 8.55f, 0x645A51, 0.094f)
        faixa(3.10f, Casa.BASE - 8.55f, 0f, Casa.BASE - 9.15f, 0x414950, 0.11f)

        return m.buffer() to (m.n / 10)
    }
}
