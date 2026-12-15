package com.skaterparkour.app

import kotlin.math.*

/**
 * Obstáculo: caixa alinhada aos eixos, de y0 até h.
 * auto = o parkour normal (pular/escalar) pode usá-la; solid = bloqueia e serve de chão.
 * style: cor no desenho; angle/pivY/pivZ giram o desenho (rampa, porta caindo) e lift o levanta (portão).
 */
class Box(val x0: Float, val x1: Float, val z0: Float, val z1: Float, val h: Float, val y0: Float = 0f, val style: Int = 0, val auto: Boolean = true, var solid: Boolean = true) {
    var angle = 0f; var pivY = 0f; var pivZ = 0f; var lift = 0f; var visible = true
    /** peça fina: em vez de puxar a câmera para perto, ela olha por cima */
    var see = false
    /** barra alta com vão embaixo que também dá para subir ou saltar por cima */
    var deck = false
    /** parede com janela: a câmera passa por ela, que fica transparente quando está na frente do personagem */
    var win = false; var ghost = false
    /** peça que muda durante o jogo (portão, botão): desenhada à parte, não entra na malha fixa da cidade */
    var dyn = false
    /** cor própria (mapas do editor): só desenho */
    var tint: FloatArray? = null; var tex = 0
}

/** Morro suave: altura [h] no meio de (x, z), meia largura [rx] e meia profundidade [rz]; sobe e desce em cosseno. */
class Hill(val x: Float, val z: Float, val rx: Float, val rz: Float, val h: Float) {
    fun at(px: Float, pz: Float): Float {
        val dx = (px - x) / rx; val dz = (pz - z) / rz
        val d = sqrt(dx * dx + dz * dz)
        return if (d >= 1f) 0f else h * (0.5f + 0.5f * cos(PI.toFloat() * d))
    }
}

/** Rampa de 45° que desce para +Z: começa em [z0] na altura [top] e chega ao chão [top] metros adiante. */
class Ramp(val x0: Float, val x1: Float, val z0: Float, val top: Float) {
    val end get() = z0 + top
    fun surface(z: Float) = top - M.clamp(z - z0, 0f, top)
}

/** Beirada que o personagem pode transpor: ponto na face, direção para dentro, altura e profundidade. */
class Ledge(val box: Box, val ex: Float, val ez: Float, val nx: Float, val nz: Float, val dist: Float, val depth: Float)

object Arena {
    const val LOW = 0.86f
    const val HIGH = 2.14f
    val fight = listOf(
        // muretas finas (saltar por cima)
        Box(-9f, -4.5f, 6.0f, 6.3f, LOW), Box(4.5f, 9f, -6.3f, -6.0f, LOW), Box(-11.3f, -11f, -3f, 2f, LOW),
        // blocos baixos (subir em cima)
        Box(6f, 9.5f, 6f, 9.5f, LOW), Box(-9.5f, -6f, -9.5f, -6f, LOW),
        // blocos altos (escalar)
        Box(-2.5f, 2.5f, 11f, 15f, HIGH), Box(11.5f, 15f, -2f, 2.5f, HIGH), Box(-3f, 2f, -16f, -12f, HIGH),
        // alto ao lado de outro alto: pulo entre os dois, agarrando a beirada
        Box(4.2f, 7.4f, 11.2f, 15f, HIGH),
        // mureta logo adiante de um bloco alto: caindo de cima dele dá para agarrá-la no ar
        Box(-3f, 2f, -9.9f, -9.6f, LOW),
        // bloco perto de um alto: pular de um para o outro e agarrar a beirada
        Box(11.5f, 15f, 4.2f, 7f, LOW)
    )

    /** obstáculos em uso (arena de luta ou pista de parkour) */
    @Volatile var boxes: List<Box> = fight

    @Volatile var ramps: List<Ramp> = emptyList()

    /** altura do chão sob (x, z), considerando só o que está até um pouco acima dos pés */
    @Volatile var pools: List<Pool> = emptyList()

    /** piscina sob (x, z), se houver */
    @Volatile var refY = Float.NaN
    fun poolAt(x: Float, z: Float): Pool? { for (p in pools) if (p.has(x, z) && !(p.glass && refY < p.floorAt(z) - 0.45f)) return p; return null }

    /** morros do mapa em uso (a cidade tem ladeiras) */
    @Volatile var hills: List<Hill> = emptyList()
    /** na casa flutuante o chão tem camadas (varanda, escada, jardim) */
    @Volatile var naCasa = false
    fun terrain(x: Float, z: Float, y: Float = Float.NaN): Float { if (naCasa) return Casa.altura(x, z, y); var t = 0f; for (h in hills) t += h.at(x, z); return t }

    fun ground(x: Float, z: Float, y: Float): Float {
        var g = if (hills.isEmpty() && !naCasa) 0f else terrain(x, z, y)
        for (p in pools) if (p.has(x, z) && !(p.glass && y < p.floorAt(z) - 0.45f)) g = p.floorAt(x, z)
        for (b in boxes) if (b.solid && x >= b.x0 - 0.08f && x <= b.x1 + 0.08f && z >= b.z0 - 0.08f && z <= b.z1 + 0.08f && b.h <= y + 0.3f) g = max(g, b.h)
        for (r in ramps) if (x >= r.x0 && x <= r.x1 && z > r.z0 && z < r.end && r.surface(z) <= y + 0.3f) g = max(g, r.surface(z))
        return g
    }

    /** impede de atravessar as caixas; out = posição corrigida */
    fun push(x: Float, y: Float, z: Float, out: FloatArray, tall: Float = 1.5f): Box? {
        var px = x; var pz = z; var hit: Box? = null
        for (b in boxes) {
            if (!b.solid || y >= b.h - 0.25f || y + tall <= b.y0) continue
            val r = if (b.style == 6) 0.46f else 0.28f   // barra na altura do peito: para um pouco antes
            if (px <= b.x0 - r || px >= b.x1 + r || pz <= b.z0 - r || pz >= b.z1 + r) continue
            val l = px - (b.x0 - r); val rr = b.x1 + r - px; val d = pz - (b.z0 - r); val u = b.z1 + r - pz
            val m = min(min(l, rr), min(d, u)); hit = b
            if (m == l) px = b.x0 - r else if (m == rr) px = b.x1 + r else if (m == d) pz = b.z0 - r else pz = b.z1 + r
        }
        // debaixo da rampa não se entra: só se anda nela vindo de cima
        for (r in ramps) {
            if (px <= r.x0 - 0.28f || px >= r.x1 + 0.28f || pz <= r.z0 || pz >= r.end || y >= r.surface(pz) - 0.06f) continue
            val l = px - (r.x0 - 0.28f); val rr = r.x1 + 0.28f - px; val u = r.end - pz
            val m = min(u, min(l, rr))
            if (m == u) pz = r.end else if (m == l) px = r.x0 - 0.28f else px = r.x1 + 0.28f
        }
        out[0] = px; out[1] = pz
        return hit
    }

    /** beirada mais próxima à frente (direção fx, fz), até maxDist, com topo entre minRise e maxRise acima de y */
    fun ledge(x: Float, y: Float, z: Float, fx: Float, fz: Float, maxDist: Float, minRise: Float, maxRise: Float, any: Boolean = false): Ledge? {
        var best: Ledge? = null
        for (b in boxes) {
            if (!b.solid || (b.y0 > 0.1f && !b.deck) || (!b.auto && !any && !b.deck)) continue
            val rise = b.h - y
            if (rise < minRise || rise > maxRise) continue
            for (face in 0 until 4) {
                val nx = when (face) { 0 -> 1f; 1 -> -1f; else -> 0f }
                val nz = when (face) { 2 -> 1f; 3 -> -1f; else -> 0f }
                if (fx * nx + fz * nz < 0.68f) continue
                val d = when (face) { 0 -> b.x0 - x; 1 -> x - b.x1; 2 -> b.z0 - z; else -> z - b.z1 }
                if (d < -0.05f || d > maxDist) continue
                val side = if (face < 2) z else x
                val lo = if (face < 2) b.z0 else b.x0; val hi = if (face < 2) b.z1 else b.x1
                if (side < lo - 0.15f || side > hi + 0.15f) continue
                val s = M.clamp(side, lo + 0.3f, hi - 0.3f)
                val ex = when (face) { 0 -> b.x0; 1 -> b.x1; else -> s }
                val ez = when (face) { 2 -> b.z0; 3 -> b.z1; else -> s }
                val depth = if (face < 2) b.x1 - b.x0 else b.z1 - b.z0
                if (best == null || d < best.dist) best = Ledge(b, ex, ez, nx, nz, d, depth)
            }
        }
        return best
    }
}
