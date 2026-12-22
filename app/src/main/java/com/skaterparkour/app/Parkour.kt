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
    private const val CELL_SIZE = 8f
    private const val MAX_CELLS_PER_ITEM = 256L
    private const val MAX_CELLS_PER_QUERY = 256L

    private data class Bounds(val x0: Float, val x1: Float, val z0: Float, val z1: Float) {
        fun valid() = x0.isFinite() && x1.isFinite() && z0.isFinite() && z1.isFinite() && x0 <= x1 && z0 <= z1
    }

    private class QueryScratch(size: Int) {
        var indices = IntArray(size)
        private var marks = IntArray(size)
        private var generation = 0
        var count = 0
            private set

        fun begin(size: Int) {
            if (indices.size < size) indices = IntArray(size)
            if (marks.size < size) marks = IntArray(size)
            count = 0
            if (generation == Int.MAX_VALUE) { marks.fill(0); generation = 1 } else generation++
        }

        fun add(index: Int) {
            if (marks[index] == generation) return
            marks[index] = generation
            indices[count++] = index
        }
    }

    /** Grade imutável por mapa; scratch é por thread para não alocar listas a cada consulta. */
    private class SpatialIndex<T>(private val items: List<T>, boundsOf: (T) -> Bounds) {
        private val cellKeys: LongArray
        private val cellValues: Array<IntArray>
        private val broad: IntArray
        private val scratch = object : ThreadLocal<QueryScratch>() {
            override fun initialValue() = QueryScratch(items.size)
        }

        init {
            val building = HashMap<Long, ArrayList<Int>>()
            val broadItems = ArrayList<Int>()
            for (i in items.indices) {
                val b = boundsOf(items[i])
                if (!b.valid()) { broadItems.add(i); continue }
                val x0 = cell(b.x0); val x1 = cell(b.x1); val z0 = cell(b.z0); val z1 = cell(b.z1)
                val nx = x1.toLong() - x0 + 1L; val nz = z1.toLong() - z0 + 1L
                if (nx <= 0L || nz <= 0L || nx > Arena.MAX_CELLS_PER_ITEM || nz > Arena.MAX_CELLS_PER_ITEM || nx * nz > Arena.MAX_CELLS_PER_ITEM) {
                    broadItems.add(i)
                    continue
                }
                for (cx in x0..x1) for (cz in z0..z1) {
                    building.getOrPut(key(cx, cz)) { ArrayList() }.add(i)
                }
            }
            cellKeys = building.keys.toLongArray()
            java.util.Arrays.sort(cellKeys)
            cellValues = Array(cellKeys.size) { i -> building.getValue(cellKeys[i]).toIntArray() }
            broad = broadItems.toIntArray()
        }

        fun query(x0: Float, x1: Float, z0: Float, z1: Float): QueryScratch {
            val out = scratch.get()
            out.begin(items.size)
            if (!x0.isFinite() || !x1.isFinite() || !z0.isFinite() || !z1.isFinite()) return all(out)
            val loX = min(x0, x1); val hiX = max(x0, x1); val loZ = min(z0, z1); val hiZ = max(z0, z1)
            val cx0 = cell(loX); val cx1 = cell(hiX); val cz0 = cell(loZ); val cz1 = cell(hiZ)
            val nx = cx1.toLong() - cx0 + 1L; val nz = cz1.toLong() - cz0 + 1L
            if (nx <= 0L || nz <= 0L || nx > Arena.MAX_CELLS_PER_QUERY || nz > Arena.MAX_CELLS_PER_QUERY || nx * nz > Arena.MAX_CELLS_PER_QUERY) return all(out)
            for (i in broad) out.add(i)
            for (cx in cx0..cx1) for (cz in cz0..cz1) {
                val bucket = java.util.Arrays.binarySearch(cellKeys, key(cx, cz))
                if (bucket >= 0) for (i in cellValues[bucket]) out.add(i)
            }
            java.util.Arrays.sort(out.indices, 0, out.count)
            return out
        }

        private fun all(out: QueryScratch): QueryScratch {
            for (i in items.indices) out.add(i)
            return out
        }

        private fun cell(v: Float) = floor(v / Arena.CELL_SIZE).toInt()
        private fun key(x: Int, z: Int) = (x.toLong() shl 32) xor (z.toLong() and 0xffffffffL)
    }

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

    private class BoxSnapshot(items: List<Box>) {
        val items = items.toList()
        val spatial = SpatialIndex(this.items) { Bounds(it.x0, it.x1, it.z0, it.z1) }
    }
    @Volatile private var boxSnapshot = BoxSnapshot(fight)

    /** obstáculos em uso (arena de luta ou pista de parkour) */
    var boxes: List<Box>
        get() = boxSnapshot.items
        set(value) { boxSnapshot = BoxSnapshot(value) }

    @Volatile var ramps: List<Ramp> = emptyList()

    /** altura do chão sob (x, z), considerando só o que está até um pouco acima dos pés */
    @Volatile var pools: List<Pool> = emptyList()

    /** piscina sob (x, z), se houver */
    @Volatile var refY = Float.NaN
    fun poolAt(x: Float, z: Float): Pool? { for (p in pools) if (p.has(x, z) && !(p.glass && refY < p.floorAt(z) - 0.45f) && !tampada(p, x, z, refY)) return p; return null }
    /** há um piso firme ACIMA desta água, ao alcance dos pés (terraço da casa sobre o túnel)? então para quem está em cima ela não existe */
    private fun tampada(p: Pool, x: Float, z: Float, y: Float): Boolean = naCasa && y > p.top + 1f && terrain(x, z, y) > p.top + 1f

    private class HillSnapshot(items: List<Hill>) {
        val items = items.toList()
        val spatial = SpatialIndex(this.items) { Bounds(it.x - abs(it.rx), it.x + abs(it.rx), it.z - abs(it.rz), it.z + abs(it.rz)) }
    }
    @Volatile private var hillSnapshot = HillSnapshot(emptyList())

    /** morros do mapa em uso (a cidade tem ladeiras) */
    var hills: List<Hill>
        get() = hillSnapshot.items
        set(value) { hillSnapshot = HillSnapshot(value) }
    /** na casa flutuante o chão tem camadas (varanda, escada, jardim) */
    @Volatile var naCasa = false
    /** mapa alternativo: só existe o disco circular sob a casa, sem outras ilhas ou pontes */
    @Volatile var somentePlataformaCasa = false
    fun terrain(x: Float, z: Float, y: Float = Float.NaN): Float {
        if (naCasa) return Casa.altura(x, z, y)
        val snapshot = hillSnapshot
        val candidates = snapshot.spatial.query(x, x, z, z)
        var t = 0f
        for (i in 0 until candidates.count) t += snapshot.items[candidates.indices[i]].at(x, z)
        return t
    }

    fun ground(x: Float, z: Float, y: Float): Float {
        var g = if (hills.isEmpty() && !naCasa) 0f else terrain(x, z, y)
        for (p in pools) if (p.has(x, z) && !(p.glass && y < p.floorAt(z) - 0.45f) && !tampada(p, x, z, y)) g = p.floorAt(x, z)
        val boxState = boxSnapshot
        val boxCandidates = boxState.spatial.query(x - 0.08f, x + 0.08f, z - 0.08f, z + 0.08f)
        for (i in 0 until boxCandidates.count) {
            val b = boxState.items[boxCandidates.indices[i]]
            if (b.solid && x >= b.x0 - 0.08f && x <= b.x1 + 0.08f && z >= b.z0 - 0.08f && z <= b.z1 + 0.08f && b.h <= y + 0.3f) g = max(g, b.h)
        }
        for (r in ramps) if (x >= r.x0 && x <= r.x1 && z > r.z0 && z < r.end && r.surface(z) <= y + 0.3f) g = max(g, r.surface(z))
        return g
    }

    private fun pushBox(b: Box, y: Float, tall: Float, pos: FloatArray): Boolean {
        if (!b.solid || y >= b.h - 0.25f || y + tall <= b.y0) return false
        val px = pos[0]; val pz = pos[1]
        val r = if (b.style == 6) 0.46f else 0.28f
        if (px <= b.x0 - r || px >= b.x1 + r || pz <= b.z0 - r || pz >= b.z1 + r) return false
        val l = px - (b.x0 - r); val rr = b.x1 + r - px; val d = pz - (b.z0 - r); val u = b.z1 + r - pz
        val m = min(min(l, rr), min(d, u))
        if (m == l) pos[0] = b.x0 - r else if (m == rr) pos[0] = b.x1 + r else if (m == d) pos[1] = b.z0 - r else pos[1] = b.z1 + r
        return true
    }

    /** impede de atravessar as caixas; out = posição corrigida */
    fun push(x: Float, y: Float, z: Float, out: FloatArray, tall: Float = 1.5f): Box? {
        val boxState = boxSnapshot
        out[0] = x; out[1] = z
        val nearby = boxState.spatial.query(x - 0.46f, x + 0.46f, z - 0.46f, z + 0.46f)
        var hit: Box? = null
        for (i in 0 until nearby.count) {
            val index = nearby.indices[i]
            val b = boxState.items[index]
            if (!pushBox(b, y, tall, out)) continue
            hit = b
            // Ao primeiro contato, percorre a cauda original em ordem para preservar colisões encadeadas.
            for (j in index + 1 until boxState.items.size) {
                val next = boxState.items[j]
                if (pushBox(next, y, tall, out)) hit = next
            }
            break
        }
        var px = out[0]; var pz = out[1]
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
        val boxState = boxSnapshot
        val range = max(0f, maxDist) + 0.2f
        val candidates = boxState.spatial.query(x - range, x + range, z - range, z + range)
        for (i in 0 until candidates.count) {
            val b = boxState.items[candidates.indices[i]]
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
