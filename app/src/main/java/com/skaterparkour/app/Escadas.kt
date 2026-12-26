package com.skaterparkour.app

import kotlin.math.*

/**
 * Escada na medida das animações: degraus de [PISADA] de fundo e cerca de 20 cm de altura.
 * s = distância no plano desde o pé da escada (sobe com s); u = desvio para o lado.
 */
abstract class Escada(val y0: Float, val n: Int, val rise: Float, val halfW: Float) {
    companion object { const val PISADA = 0.3f }
    val len = n * PISADA
    /** grava em [out] s e u do ponto (x, z) */
    abstract fun local(x: Float, z: Float, out: FloatArray)
    /** grava em [out] o ponto (x, z) do mundo */
    abstract fun world(s: Float, u: Float, out: FloatArray)
    /** rumo de quem sobe */
    abstract fun yawUp(s: Float): Float
    /** altura do degrau em s */
    fun degrau(s: Float): Float = if (s < 0f) y0 else y0 + min(n, floor(s / PISADA).toInt() + 1) * rise
    /** altura da raiz da animação em s; [base] é o ajuste medido em cada ciclo */
    fun linha(s: Float, base: Float): Float = y0 + (base + s * 2f / 3f) * (rise / 0.2f)
}

/** escada reta: pé em (ox, oz), sobe no rumo (dx, dz) */
class EscadaReta(private val ox: Float, private val oz: Float, private val dx: Float, private val dz: Float,
                 y0: Float, n: Int, rise: Float, halfW: Float) : Escada(y0, n, rise, halfW) {
    override fun local(x: Float, z: Float, out: FloatArray) { out[0] = (x - ox) * dx + (z - oz) * dz; out[1] = (x - ox) * dz - (z - oz) * dx }
    override fun world(s: Float, u: Float, out: FloatArray) { out[0] = ox + dx * s + dz * u; out[1] = oz + dz * s - dx * u }
    override fun yawUp(s: Float) = atan2(dx, dz)
}

/** escada em curva a partir do ângulo th0; [sentido] -1 = sobe com o ângulo diminuindo, +1 aumentando */
class EscadaCurva(private val cx: Float, private val cz: Float, private val th0: Float, private val rm: Float,
                  private val raioMeio: (Float, Float) -> Float, y0: Float, n: Int, rise: Float, halfW: Float,
                  private val sentido: Float = -1f) : Escada(y0, n, rise, halfW) {
    override fun local(x: Float, z: Float, out: FloatArray) {
        val th = atan2(z - cz, x - cx)
        out[0] = sentido * M.angDiff(th, th0) * rm
        out[1] = hypot(x - cx, z - cz) - raioMeio(x, z)
    }
    override fun world(s: Float, u: Float, out: FloatArray) {
        val th = th0 + sentido * s / rm; val c = cos(th); val sn = sin(th)
        val r = raioMeio(cx + c, cz + sn) + u
        out[0] = cx + c * r; out[1] = cz + sn * r
    }
    override fun yawUp(s: Float): Float { val th = th0 + sentido * s / rm; return atan2(-sentido * sin(th), sentido * cos(th)) }
}
