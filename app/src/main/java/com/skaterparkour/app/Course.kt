package com.skaterparkour.app

import kotlin.math.*

/** Ponto de partida de uma área da pista (para os botões de ir à próxima/anterior). */
class Spot(val name: String, val hint: String, val x: Float, val y: Float, val z: Float, val yaw: Float = 0f)

/** Barra de balanço, atravessada no eixo X. */
class Bar(val x: Float, val z: Float, val half: Float, val y: Float = HEIGHT) { companion object { const val HEIGHT = 2.75f } }

/** Faixa de piso liso, no sentido do eixo Z: correndo nela se desliza em pé. */
class Slick(val x0: Float, val x1: Float, val z0: Float, val z1: Float)

/**
 * Janela numa parede atravessada no eixo X: meio [x], plano [z], meia largura do vão [half], peitoril [sill] e alto do vão [top].
 * [kind]: 0 = passar por cima do peitoril, 1 = salto com os pés na frente, 2 = balanço na barra e chute no vidro.
 */
class Win(val x: Float, val z: Float, val half: Float, val sill: Float, val top: Float, val kind: Int, val glass: Box?, val parts: List<Box>) {
    fun reset() { glass?.let { it.visible = true; it.solid = true } }
}

/** Buraco quadrado num tablado alto: meio ([x], [z]), meia largura [half] e altura do piso [top]; [parts] ficam transparentes para a câmera. */
class Pit(val x: Float, val z: Float, val half: Float, val top: Float, val parts: List<Box>)

/** Fileira de tocos ao longo do eixo Z, para saltar num pé só: [zs] são os meios, na altura [h]. */
class Stilts(val x: Float, val zs: FloatArray, val h: Float)

/** Escada de mão encostada numa parede virada para -Z: meio [x], face da parede [z] e altura do topo [h]. */
class Ladder(val x: Float, val z: Float, val h: Float) {
    companion object {
        /** altura (acima do chão) do alto de um degrau e distância entre eles */
        const val STEP = 0.1475f; const val FIRST = 0.43f - 2 * STEP
    }
}

/** Cerca atravessada no eixo X: face no meio [z], meia largura [half] e altura [h]. */
class Fence(val x: Float, val z: Float, val half: Float, val h: Float, val bar: Boolean = false, val drop: Boolean = false, val y0: Float = 0f, val box: Box? = null)

/**
 * Parede de escalada: só ela pode ser escalada. [x] é o meio, [z] a face (virada para -Z).
 * As barras de pega ficam onde as mãos e os pés da animação se apoiam.
 */
/**
 * Uma face escalável. ([x], [z]) é o ponto da parede na coluna 0 e [yaw] o lado para onde se olha escalando.
 * As colunas valem meia passada ([ClimbWall.HC]) e crescem para a esquerda do personagem.
 * [left]/[right] = face que continua depois da quina (e em que coluna se chega nela).
 */
class ClimbFace(val x: Float, val z: Float, val yaw: Float, val lo: Int, val hi: Int) {
    var left: ClimbFace? = null; var leftCol = 0; var leftIn = false
    var right: ClimbFace? = null; var rightCol = 0; var rightIn = false
    /** outra parede do outro lado de um vão: olhando para ela, PULAR salta */
    var leftGap: ClimbFace? = null; var leftGapCol = 0; var rightGap: ClimbFace? = null; var rightGapCol = 0
    /** parede de frente para esta, atrás de quem escala; saltando da coluna c chega-se na [backSum] - c */
    var back: ClimbFace? = null; var backSum = 0
    /** ângulo fixo da câmera (entre duas paredes ela olha de lado, sem entrar em nenhuma) */
    var camYaw = Float.NaN
    /** eixo "esquerda" e eixo "frente" no mundo */
    val lx = kotlin.math.cos(yaw); val lz = -kotlin.math.sin(yaw)
    val fx = kotlin.math.sin(yaw); val fz = kotlin.math.cos(yaw)
}
/**
 * Parede avulsa, só com uma face escalável, em [x], de [z0] a [z1]; [dir] = para que lado de X a face olha.
 */
class ClimbPanel(val x: Float, val z0: Float, val cols: Int = 4, val dir: Int = 1) {
    companion object { const val EDGE = 0.28f; const val DEPTH = 1.6f }
    val z1 = z0 + cols * ClimbWall.HC + 2 * EDGE
    val face = ClimbFace(x, if (dir > 0) z0 + EDGE else z1 - EDGE, (-dir * kotlin.math.PI / 2).toFloat(), 0, cols)
}

class ClimbWall(val x: Float, val z: Float) {
    companion object {
        const val Y0 = -0.08f; const val ROW = 0.66f; const val TOP_ROW = 5; const val HC = 0.505f
        const val H = Y0 + TOP_ROW * ROW + 2.02f
        const val BACK = 0.52f      // distância do corpo à face
        const val OUT = 0.28f       // da quina de fora até o centro do corpo
        const val IN = 0.86f        // da quina de dentro até o centro do corpo
        /** da coluna 0 até a quina de fora (esquerda) e até a parede da quina de dentro (direita) */
        const val EDGE_L = 4 * HC + OUT; const val EDGE_R = 4 * HC + IN
    }
    val front = ClimbFace(x, z, 0f, -4, 4)
    /** lateral esquerda: depois da quina de fora */
    val side = ClimbFace(x + EDGE_L, z + OUT, (-kotlin.math.PI / 2).toFloat(), 0, 6)
    /** parede que avança à direita: quina de dentro */
    val wing = ClimbFace(x - EDGE_R, z - IN, (-kotlin.math.PI / 2).toFloat(), -4, 0)
    val faces = listOf(front, side, wing)
    init {
        front.left = side; front.leftCol = 0; side.right = front; side.rightCol = 4
        front.right = wing; front.rightCol = 0; front.rightIn = true
        wing.left = front; wing.leftCol = -4; wing.leftIn = true
    }
}

/**
 * A Pista de Parkour: grande e sem inimigos. Usa só as medidas para as quais o parkour do jogo foi feito:
 * [L] (saltar por cima ou subir) e [H] (escalar), sempre em degraus de L ou de H.
 * Beirada fina (menos de 0,7) = salto por cima; funda = sobe em cima. Tudo é montado olhando para +Z.
 */
class Course(val city: Boolean = false) {
    val boxes = ArrayList<Box>()
    val spots = ArrayList<Spot>()
    var spot = 0
    val bars = ArrayList<Bar>()
    val walls = ArrayList<ClimbWall>()
    val panels = ArrayList<ClimbPanel>()
    /** todas as faces que dá para escalar */
    val faces by lazy { walls.flatMap { it.faces } + panels.map { it.face } }
    val fences = ArrayList<Fence>()
    val ramps = ArrayList<Ramp>()
    val slicks = ArrayList<Slick>()
    val windows = ArrayList<Win>()
    val pits = ArrayList<Pit>()
    val stilts = ArrayList<Stilts>()
    val ladders = ArrayList<Ladder>()
    val pools = ArrayList<Pool>()
    val hills = ArrayList<Hill>()
    private fun terr(x: Float, z: Float): Float { var t = 0f; for (h in hills) t += h.at(x, z); return t }
    private val L = Arena.LOW
    private val H = Arena.HIGH
    /** degrau alto: a medida da subida de 1,70 m */
    private val STEP = 1.65f
    private val RAMP_TOP = Arena.HIGH * 3f
    private val TOWER = 2.4f   // distância entre as barras da torre

    /** deslocamento em vigor: na cidade cada área da pista é posta num lugar diferente */
    private var ox = 0f; private var oz = 0f
    private fun block(x: Float, z: Float, w: Float, d: Float, h: Float, style: Int = 0) = blockAbs(x + ox, z + oz, w, d, h, style)
    private fun blockAbs(x: Float, z: Float, w: Float, d: Float, h: Float, style: Int = 0) { boxes.add(Box(x - w / 2, x + w / 2, z, z + d, h, style = style)) }
    /** mureta fina */
    private fun rail(x: Float, z: Float, w: Float = 4f, h: Float = L) = block(x, z, w, 0.3f, h, 3)
    /** barra na altura da pegada, com um poste de cada lado */
    private fun bar(xp: Float, zp: Float, half: Float = 2f, y: Float = Bar.HEIGHT, posts: Boolean = true) {
        val x = xp + ox; val z = zp + oz
        bars.add(Bar(x, z, half, y))
        boxes.add(Box(x - half, x + half, z - 0.03f, z + 0.03f, y + 0.03f, y - 0.03f, 1, auto = false, solid = false))
        if (posts) for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * half - 0.07f, x + s * half + 0.07f, z - 0.07f, z + 0.07f, y + 0.12f, auto = false))
    }
    /** parede de 4 m com uma janela no meio */
    private fun window(xp: Float, zp: Float, kind: Int, sill: Float, top: Float, glazed: Boolean) {
        val x = xp + ox; val z = zp + oz
        val half = if (kind == 0) 0.52f else 0.62f; val t = 0.06f; val high = max(3f, top + 0.65f)
        val parts = mutableListOf(
            Box(x - 2f, x - half, z - t, z + t, high, style = 3, auto = false), Box(x + half, x + 2f, z - t, z + t, high, style = 3, auto = false),
            Box(x - half, x + half, z - t, z + t, sill, style = 4, auto = false), Box(x - half, x + half, z - t, z + t, high, top, 3, auto = false))
        parts.forEach { it.win = true; it.see = true }
        boxes.addAll(parts)
        val glass = if (glazed) Box(x - half, x + half, z - 0.012f, z + 0.012f, top, sill, 5, auto = false).also { it.see = true; it.win = true; boxes.add(it) } else null
        if (kind == 1) {   // batente: moldura de madeira no alto do vão (dos dois lados), onde as mãos agarram
            fun frame(x0: Float, x1: Float, z0: Float, z1: Float, h: Float, y0: Float) = boxes.add(Box(x0, x1, z0, z1, h, y0, 4, auto = false, solid = false).also { it.see = true; it.win = true })
            for (side in floatArrayOf(-1f, 1f)) {
                val a = z + side * t; val b = z + side * (t + 0.08f)
                frame(x - half - 0.1f, x + half + 0.1f, min(a, b), max(a, b), top + 0.05f, top)
                val c = z + side * (t + 0.025f)
                for (e in floatArrayOf(-1f, 1f)) { val i = x + e * half; val o = x + e * (half + 0.08f); frame(min(i, o), max(i, o), min(a, c), max(a, c), top, sill); parts.add(boxes.last()) }   // as laterais somem junto com a parede
            }
        }
        if (kind == 2) for (side in floatArrayOf(-1.03f, 1.03f)) {   // barra de apoio dos dois lados do vidro
            val bz = z + side
            boxes.add(Box(x - 0.9f, x + 0.9f, bz - 0.025f, bz + 0.025f, 2.205f, 2.155f, 1, auto = false, solid = false).also { it.see = true; it.win = true })
            for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * 0.9f - 0.05f, x + s * 0.9f + 0.05f, bz - 0.05f, bz + 0.05f, 2.25f, style = 1, auto = false).also { it.see = true; it.win = true })
        }
        windows.add(Win(x, z, half, sill, top, kind, glass, parts))
    }
    /** cerca fina, com postes; o parkour dela tem animações próprias */
    private fun fence(xp: Float, zp: Float, h: Float, half: Float = 2f) {
        val x = xp + ox; val z = zp + oz
        fences.add(Fence(x, z, half, h))
        val first = boxes.size
        boxes.add(Box(x - half, x + half, z - 0.05f, z + 0.05f, h, style = if (h > 2f) 4 else 3, auto = false))
        for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * half - 0.07f, x + s * half + 0.07f, z - 0.07f, z + 0.07f, h + 0.1f, style = 1, auto = false))
        for (i in first until boxes.size) boxes[i].see = true
    }
    /** barra baixa para passar deslizando por baixo, com [d] de comprimento */
    private fun lowBar(xp: Float, zp: Float, d: Float = 0.4f, half: Float = 2f) {
        val x = xp + ox; val z = zp + oz
        val first = boxes.size
        val deep = d >= 1f
        boxes.add(Box(x - half, x + half, z, z + d, if (deep) DECK_TOP else BAR_TOP, SLIDE_GAP, 6, auto = false).also { it.deck = deep })
        // a barra fina se salta por cima; a funda se sobe e passa correndo
        if (!deep) fences.add(Fence(x, z + d / 2f, half, BAR_TOP, bar = true))
        for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * half - 0.08f, x + s * half + 0.08f, z, z + d, SLIDE_GAP, style = 1, auto = false))
        for (i in first until boxes.size) boxes[i].see = true
    }
    private val SLIDE_GAP = 0.76f
    private val BAR_TOP = 1.45f
    /** a funda tem a altura da escalada com pisada na parede, para os pés assentarem em cima */
    private val DECK_TOP = Arena.HIGH
    /** tablado alto com um buraco no meio, em cima de quatro pilares (aberto por baixo), com escada do lado +X */
    private fun pit(xp: Float, zp: Float) {
        val x = xp + ox; val z = zp + oz
        val top = L * 4; val under = top - 0.25f; val h = 0.62f; val r = 2f
        val rx = 3.6f   // do lado da escada o tablado é mais comprido: dá para chegar correndo e saltar
        val parts = listOf(
            Box(x - r, x + rx, z - r, z - h, top, under, 3, auto = false), Box(x - r, x + rx, z + h, z + r, top, under, 3, auto = false),
            Box(x - r, x - h, z - h, z + h, top, under, 3, auto = false), Box(x + h, x + rx, z - h, z + h, top, under, 3, auto = false))
        boxes.addAll(parts)
        // borda de madeira em volta do buraco
        val e = 0.07f; val y = top + 0.012f
        for (s in floatArrayOf(-1f, 1f)) {
            val a = z + s * h; val b = z + s * (h + e); boxes.add(Box(x - h - e, x + h + e, min(a, b), max(a, b), y, top - 0.02f, 4, auto = false, solid = false))
            val c = x + s * h; val d = x + s * (h + e); boxes.add(Box(min(c, d), max(c, d), z - h, z + h, y, top - 0.02f, 4, auto = false, solid = false))
        }
        for (cx in floatArrayOf(x - r + 0.16f, x + rx - 0.16f)) for (sz in floatArrayOf(-1f, 1f)) {
            val cz = z + sz * (r - 0.16f)
            boxes.add(Box(cx - 0.14f, cx + 0.14f, cz - 0.14f, cz + 0.14f, under, style = 1, auto = false).also { it.see = true })
        }
        for (i in 1..3) blockAbs(x + rx + 1.5f + (3 - i) * 3f, z - r, 3f, r * 2, L * i)
        parts.forEach { it.see = true; it.win = true }
        pits.add(Pit(x, z, h, top, parts))
    }
    /** duas plataformas com [n] tocos entre elas: [z0] é a beirada da primeira */
    private fun stiltLine(xp: Float, zp: Float, n: Int) {
        val x = xp + ox; val z0 = zp + oz
        val zs = FloatArray(n) { z0 + 0.95f + it * 1.85f }
        for (c in zs) boxes.add(Box(x - 0.18f, x + 0.18f, c - 0.21f, c + 0.15f, L, style = 4, auto = false).also { it.see = true })
        blockAbs(x, z0 - 4f, 4f, 4f, L); blockAbs(x, zs.last() + 0.95f, 4f, 4f, L)
        stilts.add(Stilts(x, zs, L))
    }
    /** escada de mão: as medidas são as da captura (o personagem fica a 0,50 da parede) */
    private fun ladder(xp: Float, zp: Float, h: Float) {
        val x = xp + ox; val z = zp + oz
        fun part(x0: Float, x1: Float, z0: Float, z1: Float, y: Float, y0: Float) = boxes.add(Box(x0, x1, z0, z1, y, y0, 1, auto = false, solid = false).also { it.see = true; it.win = true })
        val a = z - 0.19f; val b = z - 0.135f
        for (s in floatArrayOf(-1f, 1f)) {
            val i = x + s * 0.2f; val o = x + s * 0.24f
            part(min(i, o), max(i, o), a, b + 0.005f, h + 0.55f, 0f)
            for (y in floatArrayOf(0.6f, h * 0.5f, h - 0.25f)) part(min(i, o), max(i, o), b, z, y, y - 0.05f)   // presilhas na parede
        }
        var y = Ladder.FIRST
        while (y < h - 0.05f) { if (y > 0.05f) part(x - 0.21f, x + 0.21f, a, b, y, y - 0.035f); y += Ladder.STEP }
        blockAbs(x, z, 4f, 7f, h)
        ladders.add(Ladder(x, z, h))
    }
    private fun slick(xp: Float, zp0: Float, zp1: Float, half: Float = 1.5f) {
        val x = xp + ox; val z0 = zp0 + oz; val z1 = zp1 + oz
        slicks.add(Slick(x - half, x + half, z0, z1))
        boxes.add(Box(x - half, x + half, z0, z1, 0.012f, style = 7, auto = false, solid = false))
    }
    private fun ramp(xp: Float, zp: Float, top: Float, half: Float = 2f) {
        val x = xp + ox; val z = zp + oz
        ramps.add(Ramp(x - half, x + half, z, top))
        // desenho: uma laje girada 45 graus em volta da quina de cima
        boxes.add(Box(x - half, x + half, z, z + top * 1.41421f, top, top - 0.18f, 3, auto = false, solid = false).also { it.angle = (PI / 4).toFloat(); it.pivY = top; it.pivZ = z })
    }
    private fun climbWall(xp: Float, zp: Float) {
        val x = xp + ox; val z = zp + oz
        walls.add(ClimbWall(x, z))
        val a = x - ClimbWall.EDGE_R; val b = x + ClimbWall.EDGE_L
        // estilo 9: só colisão; quem aparece é a parede detalhada (TechWall)
        boxes.add(Box(a, b, z, z + 5f, ClimbWall.H, style = 9))
        boxes.add(Box(a - 1.6f, a, z - 3.4f, z + 5f, ClimbWall.H, style = 9))
    }

    /** parede avulsa em linha com a parede que avança de [w], depois de um vão: salta-se de uma para a outra */
    private fun climbPanel(w: ClimbWall) {
        val wing = w.wing; val jump = 5     // distância do salto, em meias passadas
        // coluna da ponta da parede que avança e onde ela cai no mundo
        val endZ = wing.z + wing.lz * wing.lo * ClimbWall.HC
        val cols = 4
        val p = ClimbPanel(wing.x, endZ - (jump + cols) * ClimbWall.HC - ClimbPanel.EDGE, cols)
        wing.rightGap = p.face; wing.rightGapCol = cols
        p.face.leftGap = wing; p.face.leftGapCol = wing.lo
        panels.add(p)
        panelBox(p)
    }
    private fun panelBox(p: ClimbPanel) {
        val far = p.x - p.dir * ClimbPanel.DEPTH
        boxes.add(Box(min(p.x, far), max(p.x, far), p.z0, p.z1, ClimbWall.H, style = 9))
    }

    /** parede de frente para a lateral de [w]: salta-se de uma para a outra, para trás */
    private fun backPanel(w: ClimbWall) {
        val a = w.side
        val gap = 2 * ClimbWall.BACK + 2.85f      // o tamanho do salto para trás da animação
        val p = ClimbPanel(a.x - a.fx * gap, a.z - ClimbPanel.EDGE, a.hi, -1)
        a.back = p.face; a.backSum = a.hi; p.face.back = a; p.face.backSum = a.hi
        // a câmera olha as duas de lado, pelo lado aberto
        a.camYaw = 2.45f; p.face.camYaw = -2.45f
        panels.add(p); panelBox(p)
    }

    private fun addPool(name: String, x0: Float, x1: Float, z0: Float, z1: Float, prof: FloatArray, lanes: Int = 0, lock: Float = Float.NaN, respawnX: Float, respawnZ: Float) {
        val pr = FloatArray(prof.size) { if (it % 2 == 0) prof[it] + oz else prof[it] }
        pools.add(Pool(name, x0 + ox, x1 + ox, z0 + oz, z1 + oz, pr, lanes = lanes, lock = lock, respawnX = respawnX + ox, respawnZ = respawnZ + oz))
    }
    private fun spot(name: String, hint: String, x: Float, z: Float, y: Float = 0f, yaw: Float = 0f) { spots.add(Spot(if (city) CITY_NAMES[name] ?: name else name, hint, x + ox, y, z + oz, yaw)) }
    val CITY_NAMES = mapOf("QUEDA" to "MIRANTE DA MURETA", "INÍCIO" to "PRAÇA CENTRAL", "BARRAS DE BALANÇO" to "BECO DAS BARRAS", "TORRE DE BARRAS" to "TORRE DE ANTENAS", "BEIRADA" to "CORNIJA DO BANCO",
        "ESCALADA" to "PAREDÃO DA MEGACORP", "CORRIDA NA PAREDE" to "BECO ESTREITO", "MURETAS" to "AVENIDA DAS MURETAS", "BLOCOS" to "OBRA", "ESCADARIA" to "ESCADARIA DA ESTAÇÃO",
        "PAREDÕES" to "PÁTIO DE CONTÊINERES", "TELHADOS" to "TELHADOS DO DISTRITO", "SALTO E AGARRÃO" to "MARQUISE", "PULO PARA O ALTO" to "GARAGEM", "CERCAS" to "BECO DAS CERCAS",
        "DESLIZE" to "ESTACIONAMENTO", "PLATAFORMAS" to "DOCAS", "DESLIZE EM PÉ" to "RUA MOLHADA", "RAMPA 45°" to "RAMPA DO VIADUTO", "JANELAS" to "GALERIA", "JANELA ALTA" to "MEZANINO",
        "VIDRO NO ALTO" to "COBERTURA DE VIDRO", "BURACO" to "ARMAZÉM ABERTO", "SALTOS NUMA PERNA" to "PILARES DO CAIS", "ESCADA DE MÃO" to "ESCADA DE INCÊNDIO", "CIRCUITO" to "CIRCUITO URBANO",
        "PISCINA RASA" to "PRAIA ARTIFICIAL", "TORRE DE SALTO" to "TORRE DE SALTO", "RAIAS" to "CLUBE AQUÁTICO", "NADO LIVRE" to "BAÍA", "POÇO FUNDO" to "POÇO DO METRÔ")

    /** a cidade em volta: prédios de verdade nos quarteirões que sobram entre as áreas de treino, letreiros e uma avenida livre na frente */

    /** retângulo ocupado por cada área da pista (para montar a cidade): x0, x1, z0, z1 */
    val groupBox = LinkedHashMap<String, FloatArray>()
    private fun grp(name: String, f: () -> Unit) {
        val b0 = boxes.size; val p0 = pools.size; val s0 = spots.size
        f()
        var x0 = 1e9f; var x1 = -1e9f; var z0 = 1e9f; var z1 = -1e9f
        fun add(a: Float, b: Float, c: Float, d: Float) { x0 = min(x0, a); x1 = max(x1, b); z0 = min(z0, c); z1 = max(z1, d) }
        for (i in b0 until boxes.size) boxes[i].let { add(it.x0, it.x1, it.z0, it.z1) }
        for (i in p0 until pools.size) pools[i].let { add(it.x0, it.x1, it.z0, it.z1) }
        for (i in s0 until spots.size) spots[i].let { add(it.x - 2f, it.x + 2f, it.z, it.z) }
        if (x1 > x0) groupBox[name] = floatArrayOf(x0, x1, z0, z1)
    }
    fun trackSpot(x: Float, z: Float) {
        val cur = spots[spot]
        if (hypot(x - cur.x, z - cur.z) < 9f) return
        var bd = 8f
        for ((i, s) in spots.withIndex()) { val d = hypot(x - s.x, z - s.z); if (d < bd) { bd = d; spot = i } }
    }

    private fun g_inicio() {
        spot("INÍCIO", "analógico até o fim: correr  •  PULAR perto de um obstáculo", 0f, 0f)

    }
    private fun g_bars() {
        // barras
        spot("BARRAS DE BALANÇO", "PULAR agarra  •  analógico: cima balança, lados anda, baixo vira  •  PULAR sobe na barra  •  cima + PULAR salta (de novo no ar: mortal)  •  AGACHAR desce", -38f, 6f)
        for (i in 0 until 4) bar(-38f, 17f + i * 3.8f, 3.6f)

    }
    private fun g_torreBarras() {
        // torre: barras uma em cima da outra
        spot("TORRE DE BARRAS", "pendurado: PULAR sobe e agacha na barra  •  em cima: PULAR pula para a de cima, AGACHAR volta  •  pendurado: AGACHAR cai para a de baixo", -31f, 8f)
        for (i in 0 until 3) bar(-31f, 14f, 2.4f, Bar.HEIGHT + i * TOWER, posts = i == 2)

    }
    private fun g_beirada() {
        // beirada
        spot("BEIRADA", "corra e PULAR: pisa na parede e agarra  •  de lado no analógico (também nas quinas)  •  PULAR sobe, AGACHAR solta  •  lá em cima, AGACHAR na borda se pendura", -52f, 6f)
        block(-52f, 14f, 9f, 5f, 3.0f)
        block(-55.5f, 11.8f, 2f, 2.2f, 3.0f)   // sai para a frente na ponta direita: quina para dentro

    }
    private fun g_escalada() {
        // escalada
        spot("ESCALADA", "PULAR nas barras de neon  •  analógico escala (também na diagonal e nas quinas)  •  olhando para a outra parede, PULAR salta  •  na lateral, para baixo + PULAR salta para trás  •  AGACHAR solta (no topo, na borda: desce)", -66f, 6f)
        climbWall(-66f, 14f)
        climbPanel(walls.last())
        backPanel(walls.last())

    }
    private fun g_wallrun() {
        // correr pela parede: seis paredes alternando os lados, para ir saltando de uma para a outra
        spot("CORRIDA NA PAREDE", "corra ao lado da parede e PULAR  •  PULAR de novo salta para a parede do outro lado", -84f, 4f)
        for (i in 0 until 6) block(if (i % 2 == 0) -82.35f else -85.65f, 15f + i * 6f, 0.5f, 8f, 3.6f)

    }
    private fun g_muretas() {
        // 1: muretas em sequência
        spot("MURETAS", "corra e toque PULAR antes de cada mureta", -24f, 8f)
        for (i in 0 until 5) rail(-24f, 15f + i * 7f)

    }
    private fun g_blocos() {
        // 2: blocos para subir correndo
        spot("BLOCOS", "PULAR para subir  •  siga correndo para descer", -12f, 8f)
        for (i in 0 until 3) block(-12f, 15f + i * 10f, 4f, 4f, L)

    }
    private fun g_escadaria() {
        // 3: escadaria alta
        spot("ESCADARIA", "PULAR em cada degrau", 0f, 8f)
        for (i in 1..4) block(0f, 11f + i * 4f, 5f, 4f, L * i)
        block(0f, 31f, 5f, 4f, L * 4)
        for (i in 1..3) block(0f, 31f + i * 4f, 5f, 4f, L * (4 - i))   // descida do outro lado: dá para voltar subindo

    }
    private fun g_paredoes() {
        // 4: paredões
        spot("PAREDÕES", "PULAR de frente para escalar  •  duas vezes até o topo", 12f, 8f)
        block(12f, 14f, 6f, 6f, H)
        block(12f, 20f, 6f, 6f, H * 2)
        block(12f, 26f, 6f, 6f, H)   // degrau do outro lado: dá para voltar escalando

    }
    private fun g_telhados() {
        // 5: telhados com vãos
        spot("TELHADOS", "suba, corra e PULAR na beirada para atravessar o vão", 26f, 6f)
        block(26f, 11f, 5f, 8f, H)
        block(26f, 21.5f, 5f, 8f, H)
        block(26f, 32.5f, 5f, 8f, H)
        rail(26f, 36.5f, 5f, H + L)
        block(26f, 43.5f, 5f, 6f, H)

    }
    private fun g_agarrao() {
        // 6: do alto para a mureta
        spot("SALTO E AGARRÃO", "do alto, corra e PULAR: ele agarra a beirada no ar", -24f, 56f)
        block(-24f, 60f, 5f, 5f, H)
        rail(-24f, 71.8f, 5f)

    }
    private fun g_pulo() {
        // 7: bloco baixo para o alto
        spot("PULO PARA O ALTO", "suba no baixo e PULAR para o alto", -12f, 56f)
        block(-12f, 61f, 4f, 3f, L)
        block(-12f, 66.5f, 5f, 5f, H)

    }
    private fun g_cercas() {
        // cercas: duas baixas, duas médias e uma alta
        spot("CERCAS", "corra e toque PULAR antes de cada cerca  •  na baixa, parado também dá", 40f, 6f)
        fence(40f, 17f, 0.84f); fence(40f, 29f, 0.84f); fence(40f, 41f, 1.22f); fence(40f, 53f, 1.22f); fence(40f, 66f, 3.35f)

    }
    private fun g_queda() {
        // mureta de 91 cm na beirada de uma plataforma alta: correndo, PULAR passa por cima, cai do outro lado e fica pendurado na mureta
        spot("QUEDA", "suba a escada e corra até a mureta  •  PULAR: salta, cai e fica pendurado", 154f, 4f)
        fun bx(x0: Float, x1: Float, z0: Float, z1: Float, h: Float, st: Int = 3): Box { val b = Box(x0 + ox, x1 + ox, z0 + oz, z1 + oz, h, 0f, st, auto = true); boxes.add(b); b.see = true; return b }
        val top = 3f * L
        bx(151.5f, 156.5f, 7f, 9f, L); bx(151.5f, 156.5f, 9f, 11f, 2f * L); bx(151.5f, 156.5f, 11f, 25.0f, top)
        val par = Box(151.5f + ox, 156.5f + ox, 24.8f + oz, 25.0f + oz, top + 0.91f, top, 3, auto = false); boxes.add(par); par.see = true
        for (sx in floatArrayOf(151.5f, 156.5f)) bx(sx - 0.07f, sx + 0.07f, 24.75f, 25.05f, top + 1.01f, 1).let { it.solid = true }
        fences.add(Fence(154f + ox, 24.9f + oz, 2.5f, 0.91f, drop = true, y0 = top, box = par))
    }
    private fun g_deslize() {
        spot("DESLIZE", "correndo: AGACHAR desliza por baixo  •  PULAR passa por cima", 54f, 6f)
        lowBar(54f, 17f); lowBar(54f, 28f); lowBar(54f, 39f, 2.2f); lowBar(54f, 52f); lowBar(54f, 57f)

    }
    private fun g_plataformas() {
        // plataformas: vãos curtos (passo largo) e degraus de 1,65 m
        spot("PLATAFORMAS", "1º vão (curto): PULAR = passada larga  •  2º vão (grande): PULAR = salto  •  no muro alto: PULAR sobe", 70f, 6f)
        block(70f, 11f, 4f, 3f, L); block(70f, 14.9f, 4f, 4f, L); block(70f, 20.9f, 4f, 4f, L)
        block(70f, 33f, 5f, 4f, STEP); block(70f, 37f, 5f, 5f, STEP * 2)

    }
    private fun g_slickG() {
        // deslizes: em pé no piso liso e numa rampa de 45°
        spot("DESLIZE EM PÉ", "corra pela faixa lisa: ele desliza em pé", 84f, 4f)
        slick(84f, 14f, 30f)
    }
    private fun g_rampaG() {
        spot("RAMPA 45°", "corra ou ande até a rampa para descer deslizando  •  segurando AGACHAR desce sentado", 98f, 8.5f, RAMP_TOP)
        block(98f, 6f, 5f, 8f, RAMP_TOP); ramp(98f, 14f, RAMP_TOP, 2.5f)

    }
    private fun g_janelas() {
        // janelas
        spot("JANELAS", "PULAR perto da janela: passa por ela  •  com vidro, o primeiro PULAR quebra (segure para a frente que ele já atravessa)", 112f, 6f)
        window(112f, 15f, 0, 0.8f, 1.95f, false); window(112f, 26f, 0, 0.8f, 1.95f, true)
    }
    private fun g_janelaAlta() {
        spot("JANELA ALTA", "corra e PULAR antes da janela: salta com os pés na frente", 126f, 4f)
        window(126f, 20f, 1, 1.35f, 2.175f, false)
    }
    private fun g_vidro() {
        spot("VIDRO NO ALTO", "corra e PULAR: balança na barra e arromba o vidro com os pés", 140f, 6f)
        window(140f, 18f, 2, 1.35f, 2.4f, true)

    }
    private fun g_buraco() {
        spot("BURACO", "suba a escada e PULAR perto do buraco: ele salta para dentro  •  saia por baixo", 96f, 72f, 0f, -(PI / 2).toFloat())
        pit(80f, 72f)
    }
    private fun g_stiltsG() {
        spot("SALTOS NUMA PERNA", "PULAR na beirada vai para o toco  •  segure para a frente ou PULAR para seguir  •  para trás: vira  •  AGACHAR desce", 112f, 62f)
        stiltLine(112f, 71f, 5)

    }
    private fun g_ladderG() {
        spot("ESCADA DE MÃO", "PULAR na escada: sobe  •  analógico para cima/baixo  •  AGACHAR escorrega  •  em cima, AGACHAR de frente para a beirada desce", 130f, 63f)
        ladder(130f, 70f, 4.26f)

    }
    private fun g_circuito() {
        // 8: circuito
        spot("CIRCUITO", "tudo junto, sem parar", 4f, 54f)
        rail(4f, 61f)
        block(4f, 68f, 4f, 4f, L)
        rail(4f, 78f)
        block(4f, 85f, 5f, 5f, H)
        block(4f, 92.8f, 5f, 4f, H)
        rail(4f, 103f)

    }
    private fun g_praia() {
        // ---- parque aquático: piscinas afundadas (a água fica 20 cm abaixo da borda) ----
        // praia: entra andando, a água sobe até o peito, depois dá pé nenhum; torre e trampolim no fundo
        spot("PISCINA RASA", "ande ou corra na água: a rampa vai afundando  •  na parte funda ele nada  •  PULAR salta da água  •  AGACHAR mergulha", 180f, 6f)
        addPool("praia", 168f, 192f, 12f, 52f, floatArrayOf(12f, 0f, 24f, 0.9f, 30f, 1.8f, 36f, 4.6f, 52f, 4.6f), respawnX = 180f, respawnZ = 8f)
        spot("TORRE DE SALTO", "suba a escada, corra e PULAR da ponta: salta de cabeça ou de pé na água  •  segure AGACHAR para afundar", 180f, 74f)
        block(180f, 52f, 6f, 4f, STEP * 2.09f)          // torre: 3,44 m
        block(172f, 52f, 4f, 4f, STEP * 1.04f)          // trampolim: 1,72 m
        block(180f, 56f, 6f, 4f, L * 3)
        block(180f, 60f, 6f, 4f, L * 2)
        block(180f, 64f, 6f, 4f, L)
    }
    private fun g_raias() {
        // raias: cinco estilos de nado, um por raia; o fundo desce na entrada e sobe na saída
        spot("RAIAS", "cada raia tem um nado (crawl, crawl rápido, costas)  •  PULAR na borda mergulha, AGACHAR afunda, PULAR embaixo sobe", 209f, 6f)
        addPool("raias", 200f, 218f, 12f, 60f, floatArrayOf(12f, 0f, 17f, 3.8f, 55f, 3.8f, 60f, 0f), lanes = 5, respawnX = 209f, respawnZ = 8f)
    }
    private fun g_livre() {
        // nado livre: o corpo fica sempre de frente; costas e lados saem do analógico
        spot("NADO LIVRE", "o corpo fica olhando para a frente: analógico para trás nada de costas, para os lados nada de lado", 237f, 6f)
        addPool("livre", 228f, 246f, 12f, 40f, floatArrayOf(12f, 0f, 16f, 3.5f, 36f, 3.5f, 40f, 0f), lock = 0f, respawnX = 237f, respawnZ = 8f)
    }
    private fun g_poco() {
        // poço fundo: ar contado, bolhas; saia pulando da água
        spot("POÇO FUNDO", "AGACHAR mergulha, PULAR sobe  •  sem ar ele se afoga  •  na beirada, PULAR salta para fora", 178f, 78f)
        addPool("poco", 170f, 186f, 82f, 98f, floatArrayOf(82f, 12f, 98f, 12f), respawnX = 178f, respawnZ = 78f)
    }
    /** o que cada área ocupa (x0, x1, z0, z1), medido na pista de testes */
    private val GB = mapOf(
        "bars" to floatArrayOf(-41.7f, -34.3f, 6.0f, 28.5f),
        "torreBarras" to floatArrayOf(-33.5f, -28.5f, 8.0f, 14.1f),
        "beirada" to floatArrayOf(-56.5f, -47.5f, 6.0f, 19.0f),
        "escalada" to floatArrayOf(-70.5f, -58.2f, 6.0f, 19.0f),
        "wallrun" to floatArrayOf(-86.0f, -82.0f, 4.0f, 53.0f),
        "muretas" to floatArrayOf(-26.0f, -22.0f, 8.0f, 43.3f),
        "blocos" to floatArrayOf(-14.0f, -10.0f, 8.0f, 39.0f),
        "escadaria" to floatArrayOf(-2.5f, 2.5f, 8.0f, 47.0f),
        "paredoes" to floatArrayOf(9.0f, 15.0f, 8.0f, 32.0f),
        "telhados" to floatArrayOf(23.5f, 28.5f, 6.0f, 49.5f),
        "agarrao" to floatArrayOf(-26.5f, -21.5f, 56.0f, 72.1f),
        "pulo" to floatArrayOf(-14.5f, -9.5f, 56.0f, 71.5f),
        "cercas" to floatArrayOf(37.9f, 42.1f, 6.0f, 66.1f),
        "queda" to floatArrayOf(150.0f, 158.0f, 4.0f, 25.1f),
        "deslize" to floatArrayOf(51.9f, 56.1f, 6.0f, 57.4f),
        "plataformas" to floatArrayOf(67.5f, 72.5f, 6.0f, 42.0f),
        "slickG" to floatArrayOf(82.0f, 86.0f, 4.0f, 30.0f),
        "rampaG" to floatArrayOf(95.5f, 100.5f, 6.0f, 23.1f),
        "janelas" to floatArrayOf(110.0f, 114.0f, 6.0f, 26.1f),
        "janelaAlta" to floatArrayOf(124.0f, 128.0f, 4.0f, 20.1f),
        "vidro" to floatArrayOf(138.0f, 142.0f, 6.0f, 19.1f),
        "buraco" to floatArrayOf(78.0f, 98.0f, 70.0f, 74.0f),
        "stiltsG" to floatArrayOf(110.0f, 114.0f, 62.0f, 84.3f),
        "ladderG" to floatArrayOf(128.0f, 132.0f, 63.0f, 77.0f),
        "circuito" to floatArrayOf(1.5f, 6.5f, 54.0f, 103.3f),
        "praia" to floatArrayOf(168.0f, 192.0f, 6.0f, 74.0f),
        "raias" to floatArrayOf(200.0f, 218.0f, 6.0f, 60.0f),
        "livre" to floatArrayOf(228.0f, 246.0f, 6.0f, 40.0f),
        "poco" to floatArrayOf(170.0f, 186.0f, 78.0f, 98.0f)
    )
    private fun place(name: String) { when (name) {
        "bars" -> g_bars(); "torreBarras" -> g_torreBarras(); "beirada" -> g_beirada(); "escalada" -> g_escalada(); "wallrun" -> g_wallrun(); "muretas" -> g_muretas()
        "blocos" -> g_blocos(); "escadaria" -> g_escadaria(); "paredoes" -> g_paredoes(); "telhados" -> g_telhados(); "agarrao" -> g_agarrao(); "pulo" -> g_pulo()
        "cercas" -> g_cercas(); "deslize" -> g_deslize(); "plataformas" -> g_plataformas(); "slickG" -> g_slickG(); "rampaG" -> g_rampaG(); "janelas" -> g_janelas()
        "janelaAlta" -> g_janelaAlta(); "vidro" -> g_vidro(); "buraco" -> g_buraco(); "stiltsG" -> g_stiltsG(); "ladderG" -> g_ladderG(); "circuito" -> g_circuito()
        "queda" -> g_queda(); "praia" -> g_praia(); "raias" -> g_raias(); "livre" -> g_livre(); "poco" -> g_poco()
    } }

    /** prédio de cidade num lote */
    private fun tower(x0: Float, x1: Float, z0: Float, z1: Float, h: Float, far: Boolean = false) {
        if (x1 - x0 <= 4f || z1 - z0 <= 4f) return
        // em morro, a base acompanha o ponto mais baixo do terreno e o prédio sobe a partir dali
        var lo = 1e9f
        for (px in floatArrayOf(x0, (x0 + x1) / 2f, x1)) for (pz in floatArrayOf(z0, (z0 + z1) / 2f, z1)) lo = min(lo, terr(px, pz))
        boxes.add(Box(x0, x1, z0, z1, lo + h, lo, if (far) 12 else 10, auto = false))
    }
    /** prédios encostados nas áreas de parkour (x0, x1, z0, z1, altura), nas medidas originais da pista: viram as fachadas onde as manobras acontecem */
    private val ATT = mapOf(
        "escalada" to listOf(floatArrayOf(-74f, -56f, 19.6f, 38f, 36f)),
        "beirada" to listOf(floatArrayOf(-58f, -46f, 19.4f, 40f, 28f)),
        "bars" to listOf(floatArrayOf(-56f, -45.5f, 8f, 34f, 24f)),
        "paredoes" to listOf(floatArrayOf(7f, 17f, 32.4f, 52f, 30f)),
        "janelas" to listOf(floatArrayOf(98f, 109.8f, 8f, 30f, 22f), floatArrayOf(114.2f, 126f, 8f, 30f, 22f)),
        "janelaAlta" to listOf(floatArrayOf(112f, 123.8f, 8f, 22f, 20f), floatArrayOf(128.2f, 140f, 8f, 22f, 20f)),
        "vidro" to listOf(floatArrayOf(126f, 137.8f, 8f, 20f, 18f), floatArrayOf(142.2f, 154f, 8f, 20f, 18f)),
        "ladderG" to listOf(floatArrayOf(123f, 137f, 77.4f, 96f, 30f)),
        "wallrun" to listOf(floatArrayOf(-100f, -86.3f, 10f, 55f, 45f), floatArrayOf(-81.7f, -68f, 10f, 55f, 45f)),
        "telhados" to listOf(floatArrayOf(20f, 32f, 50.2f, 70f, 34f)),
        "circuito" to listOf(floatArrayOf(-2f, 10f, 103.8f, 120f, 40f)),
        "agarrao" to listOf(floatArrayOf(-31f, -18f, 72.6f, 90f, 28f)),
        "pulo" to listOf(floatArrayOf(-19f, -7f, 72f, 90f, 26f)),
        "praia" to listOf(floatArrayOf(150f, 166f, 12f, 60f, 36f)),
        "raias" to listOf(floatArrayOf(219f, 234f, 10f, 58f, 34f)),
        "livre" to listOf(floatArrayOf(210f, 226f, 12f, 40f, 30f), floatArrayOf(248f, 262f, 12f, 40f, 30f), floatArrayOf(228f, 246f, 42f, 60f, 34f)),
        "poco" to listOf(floatArrayOf(186.2f, 200f, 80f, 98f, 24f), floatArrayOf(156f, 169.8f, 80f, 98f, 24f)),
        "slickG" to listOf(floatArrayOf(76f, 81.8f, 8f, 32f, 18f), floatArrayOf(86.2f, 92f, 8f, 32f, 18f)),
        "rampaG" to listOf(floatArrayOf(93f, 103f, 22.8f, 42f, 20f)),
        "cercas" to listOf(floatArrayOf(30f, 37.4f, 8f, 68f, 26f), floatArrayOf(42.6f, 50f, 8f, 68f, 26f)),
        "deslize" to listOf(floatArrayOf(44f, 51.4f, 8f, 60f, 22f), floatArrayOf(56.6f, 64f, 8f, 60f, 22f)),
        "buraco" to listOf(floatArrayOf(78f, 98f, 74.4f, 92f, 26f)),
        "stiltsG" to listOf(floatArrayOf(100f, 109.6f, 62f, 84f, 20f), floatArrayOf(114.4f, 124f, 62f, 84f, 20f)),
        "escadaria" to listOf(floatArrayOf(-9f, -3.2f, 8f, 48f, 24f), floatArrayOf(3.2f, 10f, 8f, 48f, 24f)),
        "muretas" to listOf(floatArrayOf(-34f, -26.6f, 8f, 44f, 18f), floatArrayOf(-21.4f, -14f, 8f, 44f, 18f)),
        "plataformas" to listOf(floatArrayOf(60f, 67.2f, 6f, 42f, 20f), floatArrayOf(72.8f, 80f, 6f, 42f, 20f)))
    private fun hsh(a: Int, b: Int, c: Int) = TechWall.hash(a, b, c)

    /** praça elevada com degraus nos lados (relevo da cidade): altura [h] em múltiplos de L */
    private fun plaza(x: Float, z: Float, w: Float, d: Float, h: Float) {
        boxes.add(Box(x - w / 2, x + w / 2, z, z + d, h, 0f, 0))
        val n = (h / L).toInt()
        for (i in 1 until n) { val sd = 3f; blockAbs(x, z - sd * (n - i), w * 0.5f, sd, L * i); blockAbs(x, z + d, w * 0.5f, sd * (n - i), L * i).let { } }
    }
    /** viaduto: pista elevada (3,44 m) sobre quatro pilares, aberta por baixo, com degraus nas duas pontas */
    private fun overpass(x: Float, z0: Float, z1: Float, w: Float = 6f) {
        val top = L * 4; val under = top - 0.35f
        boxes.add(Box(x - w / 2, x + w / 2, z0, z1, top, under, 3, auto = false))
        for (zz in floatArrayOf(z0 + 1f, z1 - 1f)) for (s in floatArrayOf(-1f, 1f)) boxes.add(Box(x + s * (w / 2 - 0.4f) - 0.35f, x + s * (w / 2 - 0.4f) + 0.35f, zz - 0.35f, zz + 0.35f, under, style = 1, auto = false).also { it.see = true })
        for (i in 1..3) { blockAbs(x, z0 - 4f * (4 - i), w, 4f, L * i); blockAbs(x, z1 + 4f * (4 - i), w, 4f, L * i) }
    }
    private fun car(x: Float, z: Float, along: Boolean) {
        val w = if (along) 2.0f else 4.4f; val d = if (along) 4.4f else 2.0f
        boxes.add(Box(x - w / 2, x + w / 2, z - d / 2, z + d / 2, 1.2f, 0f, 13, auto = false))
    }
    private fun lamp(x: Float, z: Float, h: Float = 5.5f) { boxes.add(Box(x - 0.1f, x + 0.1f, z - 0.1f, z + 0.1f, h, 0f, 14, auto = false, solid = false).also { it.see = true; it.win = true }) }

    /**
     * A cidade: bairros irregulares ao longo de ruas que serpenteiam, becos entre os prédios, praças elevadas, viaduto, carros e postes.
     * As áreas de parkour e de nado são as mesmas, postas em corredores tortos; o resto é preenchido com prédios sem tapar as ruas.
     */
    private fun buildCity() {
        val keep = ArrayList<FloatArray>()
        fun keepRect(x0: Float, x1: Float, z0: Float, z1: Float) { keep.add(floatArrayOf(x0, x1, z0, z1)) }
        val cors = listOf(
            Triple(-78f, 52f, listOf("wallrun", "beirada", "escalada", "bars", "torreBarras")),
            Triple(-26f, 16f, listOf("muretas", "blocos", "escadaria", "paredoes", "circuito")),
            Triple(28f, 30f, listOf("cercas", "deslize", "slickG", "rampaG", "plataformas", "telhados")),
            Triple(82f, 6f, listOf("janelas", "janelaAlta", "vidro", "agarrao", "pulo", "buraco")),
            Triple(142f, 150f, listOf("stiltsG", "ladderG", "queda")))
        val placed = ArrayList<Pair<String, FloatArray>>()
        fun put(name: String, left: Float, bottom: Float) {
            val bb = GB[name]!!
            ox = left - bb[0]; oz = bottom - bb[2]
            place(name)
            for (a in ATT[name] ?: emptyList()) { boxes.add(Box(a[0] + ox, a[1] + ox, a[2] + oz, a[3] + oz, a[4], 0f, 10, auto = false)); keepRect(a[0] + ox - 3f, a[1] + ox + 3f, a[2] + oz - 3f, a[3] + oz + 3f) }
            ox = 0f; oz = 0f
            placed.add(name to floatArrayOf(left, left + bb[1] - bb[0], bottom, bottom + bb[3] - bb[2]))
        }
        var ci = 0
        for ((cxc, z0c, names) in cors) {
            var z = z0c
            val phase = ci * 1.7f
            for ((k, name) in names.withIndex()) {
                val bb = GB[name]!!; val w = bb[1] - bb[0]; val d = bb[3] - bb[2]
                val cxx = cxc + 13f * sin(z / 62f + phase) + (hsh(ci, k, 3) - 0.5f) * 10f
                put(name, cxx - w / 2f, z)
                // a viela segue o corredor inteiro (sem prédio na frente nem atrás)
                keepRect(cxx - max(w, 9f) / 2f - 2.5f, cxx + max(w, 9f) / 2f + 2.5f, z - 10f, z + d + 10f)
                z += d + 20f + hsh(ci, k, 5) * 18f
            }
            ci++
        }
        // orla: as piscinas, espalhadas numa baía
        put("praia", 150f, 20f); put("raias", 196f, 52f); put("livre", 236f, 118f); put("poco", 168f, 126f)
        // avenida principal ao sul e duas ruas tortas atravessando
        val ave = ArrayList<FloatArray>()
        run { var x = -110f; while (x < 270f) { val zc = -2f + 7f * sin(x / 48f); ave.add(floatArrayOf(x, x + 12f, zc - 7f, zc + 7f)); x += 10f } }
        for ((n, zc0) in listOf(130f, 215f).withIndex()) { var x = -110f; while (x < 270f) { val zc = zc0 + 14f * sin(x / 55f + n * 2f); ave.add(floatArrayOf(x, x + 12f, zc - 3.5f, zc + 3.5f)); x += 10f } }
        keep.addAll(ave)
        for (p in placed) keepRect(p.second[0] - 4.5f, p.second[1] + 4.5f, p.second[2] - 4.5f, p.second[3] + 4.5f)
        // praça de partida
        spots.add(0, Spot("PRAÇA CENTRAL", "analógico até o fim: correr  •  PULAR perto de um obstáculo", 2f, 0f, 2f))
        // relevo: praças elevadas e viaduto sobre a avenida do meio
        plaza(-56f, 125f, 14f, 12f, L * 2)
        plaza(60f, 168f, 16f, 10f, STEP)
        plaza(112f, 96f, 12f, 12f, L * 2)
        overpass(2f, 200f, 238f)
        keepRect(-64f, 4f, 118f, 140f); keepRect(50f, 78f, 158f, 182f); keepRect(104f, 126f, 88f, 112f); keepRect(-8f, 12f, 190f, 250f)
        // ladeiras: morros suaves nas avenidas e nas bordas (sem nenhuma área de parkour em cima)
        hills.add(Hill(-100f, 0f, 40f, 26f, 5.5f)); hills.add(Hill(150f, -30f, 45f, 28f, 4.5f)); hills.add(Hill(2f, -52f, 55f, 40f, 6.5f))
        hills.add(Hill(-150f, 110f, 60f, 80f, 9f)); hills.add(Hill(300f, 60f, 50f, 60f, 8f))
        for (b in boxes) if (b.style != 11 && b.style != 14) keepRect(b.x0 - 3f, b.x1 + 3f, b.z0 - 3f, b.z1 + 3f)
        // quarteirões: grade de 2 m com o que já está ocupado; cada lote cresce no que sobra, deixando becos de 3 a 6 m
        val cs = 2f; val gx0 = -150f; val gz0 = -80f
        val nxc = ((320f - gx0) / cs).toInt(); val nzc = ((290f - gz0) / cs).toInt()
        val occ = BooleanArray(nxc * nzc)
        fun mark(x0: Float, x1: Float, z0: Float, z1: Float) {
            for (jj in max(0, ((z0 - gz0) / cs).toInt())..min(nzc - 1, ((z1 - gz0) / cs).toInt())) for (ii in max(0, ((x0 - gx0) / cs).toInt())..min(nxc - 1, ((x1 - gx0) / cs).toInt())) occ[jj * nxc + ii] = true
        }
        fun free(x0: Float, x1: Float, z0: Float, z1: Float): Boolean {
            if (x0 < gx0 || z0 < gz0 || x1 > gx0 + nxc * cs || z1 > gz0 + nzc * cs) return false
            for (jj in ((z0 - gz0) / cs).toInt()..((z1 - gz0) / cs).toInt()) for (ii in ((x0 - gx0) / cs).toInt()..((x1 - gx0) / cs).toInt()) if (occ[jj * nxc + ii]) return false
            return true
        }
        for (k in keep) mark(k[0], k[1], k[2], k[3])
        val cx = 100f; val cz = 120f
        fun inside(x: Float, z: Float, k: Float = 1f): Boolean {
            val ang = atan2(z - cz, x - cx)
            val n = 0.72f + 0.2f * sin(ang * 3f + 1f) + 0.16f * sin(ang * 5f + 2f) + 0.1f * sin(ang * 9f + 0.5f) + 0.06f * sin(ang * 14f)
            val dx = (x - cx) / (215f * n * k); val dz = (z - cz) / (170f * n * k)
            return dx * dx + dz * dz < 1f
        }
        var cnt = 0
        for (jj in 0 until nzc step 2) for (ii in 0 until nxc step 2) {
            val x0 = gx0 + ii * cs; val z0 = gz0 + jj * cs
            if (occ[jj * nxc + ii]) continue
            val inn = inside(x0 + 8f, z0 + 8f)
            if (!inn && (!inside(x0 + 8f, z0 + 8f, 1.22f) || hsh(ii, jj, 9) > 0.6f)) continue
            var w = 10f + hsh(ii, jj, 1) * 14f; var d = 10f + hsh(ii, jj, 2) * 14f
            var tries = 0
            while (tries < 6 && !free(x0, x0 + w, z0, z0 + d)) { w *= 0.85f; d *= 0.85f; tries++ }
            if (tries >= 6 || w < 8f) continue
            val alley = 3f + hsh(ii, jj, 3) * 3f
            mark(x0 - alley, x0 + w + alley, z0 - alley, z0 + d + alley)
            val mx = x0 + w / 2f; val mz = z0 + d / 2f
            val core = max(0f, 1f - hypot(mx - cx, mz - cz) / 190f)
            if (inn) {
                val r = hsh(ii, jj, 5)
                if (r < 0.06f && w < 14f && terr(x0, z0) < 0.2f) {
                    val sx = x0 + w / 2f
                    boxes.add(Box(sx - 0.15f, sx + 0.15f, z0 + 2f, z0 + 2.3f, 7.2f, 0f, 1, auto = false, solid = false).also { it.see = true; it.win = true })
                    boxes.add(Box(sx - 0.25f, sx + 0.25f, z0, z0 + 4.6f, 12.5f, 7.2f, 11, auto = false, solid = false).also { it.see = true; it.win = true })
                } else {
                    val h = 14f + 36f * hsh(ii, jj, 6).pow(1.4f) + 85f * core * hsh(ii, jj, 7)
                    tower(x0, x0 + w, z0, z0 + d, h.coerceAtMost(125f)); cnt++
                }
            } else tower(x0, x0 + w, z0, z0 + d, (16f + 55f * hsh(ii, jj, 6).pow(1.3f)).coerceAtMost(110f), true)
        }
        // vida de rua: carros junto dos prédios, postes de luz nas vielas e na avenida
        for (n in 0 until 70) {
            val px = -100f + 340f * hsh(n, 1, 41); val pz = -9f + 250f * hsh(n, 2, 41)
            if (!inside(px, pz)) continue
            if (terr(px, pz) > 0.2f) continue
            val along = hsh(n, 3, 41) < 0.5f
            val hw = if (along) 1.2f else 2.4f; val hd = if (along) 2.4f else 1.2f
            if (placed.any { px + hw + 3f > it.second[0] && px - hw - 3f < it.second[1] && pz + hd + 3f > it.second[2] && pz - hd - 3f < it.second[3] }) continue
            // só onde há prédio ao lado (encostado na parede) para não fechar passagem: perto da borda de um lote
            if (boxes.any { it.style == 10 && px + hw + 0.4f > it.x0 - 1.8f && px - hw - 0.4f < it.x1 + 1.8f && pz + hd + 0.4f > it.z0 - 1.8f && pz - hd - 0.4f < it.z1 + 1.8f && !(px + hw > it.x0 && px - hw < it.x1 && pz + hd > it.z0 && pz - hd < it.z1) }) car(px, pz, along)
        }
        for (a in ave) if (hsh((a[0] * 3f).toInt(), (a[2] * 3f).toInt(), 17) < 0.35f && terr(a[0], a[2]) < 0.2f) { lamp(a[0] + 2f, a[2] + 0.5f); lamp(a[0] + 8f, a[3] - 0.5f) }
        // o que está além da mancha: sem janelas detalhadas
    }

    init {
        if (city) buildCity() else {
            grp("inicio") { g_inicio() }
            grp("bars") { g_bars() }
            grp("torreBarras") { g_torreBarras() }
            grp("beirada") { g_beirada() }
            grp("escalada") { g_escalada() }
            grp("wallrun") { g_wallrun() }
            grp("muretas") { g_muretas() }
            grp("blocos") { g_blocos() }
            grp("escadaria") { g_escadaria() }
            grp("paredoes") { g_paredoes() }
            grp("telhados") { g_telhados() }
            grp("agarrao") { g_agarrao() }
            grp("pulo") { g_pulo() }
            grp("cercas") { g_cercas() }
            grp("deslize") { g_deslize() }
            grp("plataformas") { g_plataformas() }
            grp("slickG") { g_slickG() }
            grp("rampaG") { g_rampaG() }
            grp("janelas") { g_janelas() }
            grp("janelaAlta") { g_janelaAlta() }
            grp("vidro") { g_vidro() }
            grp("queda") { g_queda() }
            grp("buraco") { g_buraco() }
            grp("stiltsG") { g_stiltsG() }
            grp("ladderG") { g_ladderG() }
            grp("circuito") { g_circuito() }
            grp("praia") { g_praia() }
            grp("raias") { g_raias() }
            grp("livre") { g_livre() }
            grp("poco") { g_poco() }
        }
    }
}
