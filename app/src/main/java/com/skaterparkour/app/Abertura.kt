package com.skaterparkour.app

import kotlin.math.*

/** Troque para true para reativar os outros mapas e modos no menu de pausa. */
const val MOSTRAR_OUTROS_MAPAS = false
val MODOS_OCULTOS = setOf("ilha_casa", "parkour", "neon", "custom", "editor", "fight", "train", "train2", "viewer")

/** Câmera do menu inicial e da entrada em casa. fase: 0 = jogo, 1 = menu, 2 = voo até a porta, 3 = clarão sumindo */
object Abertura {
    @Volatile var fase = 1
    @Volatile var flash = 0f
    private var t = 0f
    private var ang = 0f

    fun menu() { fase = 1; t = 0f; ang = 0f; flash = 0f }
    fun entrar() { if (fase == 1) { fase = 2; t = 0f } }
    val camera get() = fase == 1 || fase == 2

    private fun suave(x: Float): Float { val u = x.coerceIn(0f, 1f); return u * u * (3f - 2f * u) }

    fun tick(dt: Float, cam: FloatArray) {
        if (fase == 0) return
        t += dt
        if (fase == 3) { flash = 1f - suave(t / 1.1f); if (t > 1.1f) fase = 0; return }
        val balanco = if (fase == 1) sin(t * 0.15f) * 0.06f else 0f
        val y = 0.72f + balanco
        // olho (x,y,z) e alvo (x,y,z) da vista do menu
        val de = floatArrayOf(-12.77f + sin(y) * 40f, 28.5f, 0.93f + cos(y) * 40f, -12.77f, 11.5f, 0.93f)
        if (fase == 1) { de.copyInto(cam); return }
        val porta = floatArrayOf(-4.6f, 10.75f, -2f, -10.4f, 10.3f, -2f)
        val dentro = floatArrayOf(-8.7f, 10.45f, -2f, -12f, 10.3f, -2f)
        val a = suave(t / 2.6f); val b = suave((t - 2.6f) / 1.2f)
        for (i in 0..5) { val p = de[i] + (porta[i] - de[i]) * a; cam[i] = p + (dentro[i] - p) * b }
        ang = suave((t - 2.0f) / 1.2f) * 1.5f
        flash = suave((t - 2.7f) / 1.1f)
        if (t > 4.0f) { fase = 3; t = 0f; flash = 1f }
    }

    /** porta de duas folhas da frente (só aparece no menu e no voo) */
    fun porta(m: Malha) {
        for (lado in floatArrayOf(-1f, 1f)) {
            val dx = -sin(ang); val dz = -lado * cos(ang); val a = atan2(dz, dx)
            fun peca(u0: Float, u1: Float, y0: Float, y1: Float, esp: Float, cor: Int, e: Float = 0f) {
                val u = (u0 + u1) / 2f
                m.caixaRot(-10.36f + dx * u, Casa.BASE + (y0 + y1) / 2f, -2f + lado * 1.15f + dz * u, u1 - u0, y1 - y0, esp, a, cor, e)
            }
            peca(0f, 1.14f, 0f, 2.53f, 0.08f, 0x26706A)
            peca(0.16f, 0.98f, 0.16f, 1.00f, 0.13f, 0x348A80)
            peca(0.26f, 0.88f, 0.26f, 0.90f, 0.15f, 0x2E7D74)
            peca(0.16f, 0.98f, 1.14f, 1.34f, 0.13f, 0x348A80)
            peca(0.16f, 0.98f, 1.48f, 2.34f, 0.13f, 0xFFCE80, 0.85f)
            peca(0.55f, 0.59f, 1.48f, 2.34f, 0.16f, 0x26706A)
            peca(0.16f, 0.98f, 1.90f, 1.94f, 0.16f, 0x26706A)
            peca(0.98f, 1.05f, 1.00f, 1.12f, 0.28f, 0xF0BE5A, 0.5f)
        }
    }
}
