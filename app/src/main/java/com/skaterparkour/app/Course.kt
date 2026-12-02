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
class Fence(val x: Float, val z: Float, val half: Float, val h: Float, val bar: Boolean = false)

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
    private val L = Arena.LOW
    private val H = Arena.HIGH
    /** degrau alto: a medida da subida de 1,70 m */
    private val STEP = 1.65f
    private val RAMP_TOP = Arena.HIGH * 3f
    private val TOWER = 2.4f   // distância entre as barras da torre

    private fun block(x: Float, z: Float, w: Float, d: Float, h: Float, style: Int = 0) { boxes.add(Box(x - w / 2, x + w / 2, z, z + d, h, style = style)) }
    /** mureta fina */
    private fun rail(x: Float, z: Float, w: Float = 4f, h: Float = L) = block(x, z, w, 0.3f, h, 3)
    /** barra na altura da pegada, com um poste de cada lado */
    private fun bar(x: Float, z: Float, half: Float = 2f, y: Float = Bar.HEIGHT, posts: Boolean = true) {
        bars.add(Bar(x, z, half, y))
        boxes.add(Box(x - half, x + half, z - 0.03f, z + 0.03f, y + 0.03f, y - 0.03f, 1, auto = false, solid = false))
        if (posts) for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * half - 0.07f, x + s * half + 0.07f, z - 0.07f, z + 0.07f, y + 0.12f, auto = false))
    }
    /** parede de 4 m com uma janela no meio */
    private fun window(x: Float, z: Float, kind: Int, sill: Float, top: Float, glazed: Boolean) {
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
    private fun fence(x: Float, z: Float, h: Float, half: Float = 2f) {
        fences.add(Fence(x, z, half, h))
        val first = boxes.size
        boxes.add(Box(x - half, x + half, z - 0.05f, z + 0.05f, h, style = if (h > 2f) 4 else 3, auto = false))
        for (s in intArrayOf(-1, 1)) boxes.add(Box(x + s * half - 0.07f, x + s * half + 0.07f, z - 0.07f, z + 0.07f, h + 0.1f, style = 1, auto = false))
        for (i in first until boxes.size) boxes[i].see = true
    }
    /** barra baixa para passar deslizando por baixo, com [d] de comprimento */
    private fun lowBar(x: Float, z: Float, d: Float = 0.4f, half: Float = 2f) {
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
    private fun pit(x: Float, z: Float) {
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
        for (i in 1..3) block(x + rx + 1.5f + (3 - i) * 3f, z - r, 3f, r * 2, L * i)
        parts.forEach { it.see = true; it.win = true }
        pits.add(Pit(x, z, h, top, parts))
    }
    /** duas plataformas com [n] tocos entre elas: [z0] é a beirada da primeira */
    private fun stiltLine(x: Float, z0: Float, n: Int) {
        val zs = FloatArray(n) { z0 + 0.95f + it * 1.85f }
        for (c in zs) boxes.add(Box(x - 0.18f, x + 0.18f, c - 0.21f, c + 0.15f, L, style = 4, auto = false).also { it.see = true })
        block(x, z0 - 4f, 4f, 4f, L); block(x, zs.last() + 0.95f, 4f, 4f, L)
        stilts.add(Stilts(x, zs, L))
    }
    /** escada de mão: as medidas são as da captura (o personagem fica a 0,50 da parede) */
    private fun ladder(x: Float, z: Float, h: Float) {
        fun part(x0: Float, x1: Float, z0: Float, z1: Float, y: Float, y0: Float) = boxes.add(Box(x0, x1, z0, z1, y, y0, 1, auto = false, solid = false).also { it.see = true; it.win = true })
        val a = z - 0.19f; val b = z - 0.135f
        for (s in floatArrayOf(-1f, 1f)) {
            val i = x + s * 0.2f; val o = x + s * 0.24f
            part(min(i, o), max(i, o), a, b + 0.005f, h + 0.55f, 0f)
            for (y in floatArrayOf(0.6f, h * 0.5f, h - 0.25f)) part(min(i, o), max(i, o), b, z, y, y - 0.05f)   // presilhas na parede
        }
        var y = Ladder.FIRST
        while (y < h - 0.05f) { if (y > 0.05f) part(x - 0.21f, x + 0.21f, a, b, y, y - 0.035f); y += Ladder.STEP }
        block(x, z, 4f, 7f, h)
        ladders.add(Ladder(x, z, h))
    }
    private fun slick(x: Float, z0: Float, z1: Float, half: Float = 1.5f) {
        slicks.add(Slick(x - half, x + half, z0, z1))
        boxes.add(Box(x - half, x + half, z0, z1, 0.012f, style = 7, auto = false, solid = false))
    }
    private fun ramp(x: Float, z: Float, top: Float, half: Float = 2f) {
        ramps.add(Ramp(x - half, x + half, z, top))
        // desenho: uma laje girada 45 graus em volta da quina de cima
        boxes.add(Box(x - half, x + half, z, z + top * 1.41421f, top, top - 0.18f, 3, auto = false, solid = false).also { it.angle = (PI / 4).toFloat(); it.pivY = top; it.pivZ = z })
    }
    private fun climbWall(x: Float, z: Float) {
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

    private fun spot(name: String, hint: String, x: Float, z: Float, y: Float = 0f, yaw: Float = 0f) { spots.add(Spot(if (city) CITY_NAMES[name] ?: name else name, hint, x, y, z, yaw)) }
    val CITY_NAMES = mapOf("INÍCIO" to "PRAÇA CENTRAL", "BARRAS DE BALANÇO" to "BECO DAS BARRAS", "TORRE DE BARRAS" to "TORRE DE ANTENAS", "BEIRADA" to "CORNIJA DO BANCO",
        "ESCALADA" to "PAREDÃO DA MEGACORP", "CORRIDA NA PAREDE" to "BECO ESTREITO", "MURETAS" to "AVENIDA DAS MURETAS", "BLOCOS" to "OBRA", "ESCADARIA" to "ESCADARIA DA ESTAÇÃO",
        "PAREDÕES" to "PÁTIO DE CONTÊINERES", "TELHADOS" to "TELHADOS DO DISTRITO", "SALTO E AGARRÃO" to "MARQUISE", "PULO PARA O ALTO" to "GARAGEM", "CERCAS" to "BECO DAS CERCAS",
        "DESLIZE" to "ESTACIONAMENTO", "PLATAFORMAS" to "DOCAS", "DESLIZE EM PÉ" to "RUA MOLHADA", "RAMPA 45°" to "RAMPA DO VIADUTO", "JANELAS" to "GALERIA", "JANELA ALTA" to "MEZANINO",
        "VIDRO NO ALTO" to "COBERTURA DE VIDRO", "BURACO" to "ARMAZÉM ABERTO", "SALTOS NUMA PERNA" to "PILARES DO CAIS", "ESCADA DE MÃO" to "ESCADA DE INCÊNDIO", "CIRCUITO" to "CIRCUITO URBANO",
        "PISCINA RASA" to "PRAIA ARTIFICIAL", "TORRE DE SALTO" to "TORRE DE SALTO", "RAIAS" to "CLUBE AQUÁTICO", "NADO LIVRE" to "BAÍA", "POÇO FUNDO" to "POÇO DO METRÔ")

    /** a cidade em volta: prédios de verdade nos quarteirões que sobram entre as áreas de treino, letreiros e uma avenida livre na frente */
    private fun dress() {
        val keep = ArrayList<FloatArray>()   // x0, x1, z0, z1 que têm de ficar livres
        for (b in boxes) keep.add(floatArrayOf(b.x0, b.x1, b.z0, b.z1))
        for (p in pools) keep.add(floatArrayOf(p.x0, p.x1, p.z0, p.z1))
        for (s in spots) keep.add(floatArrayOf(s.x - 5f, s.x + 5f, s.z - 7f, s.z + 17f))
        val gap = 5f
        fun hash(i: Int, j: Int, k: Int) = TechWall.hash(i, j, k)
        var n = 0
        var i = 0
        var x = -128f
        while (x < 276f) {
            var j = 0
            var z = -52f
            while (z < 178f) {
                val w = 11f + hash(i, j, 1) * 9f; val d = 11f + hash(i, j, 2) * 9f
                val x0 = x + hash(i, j, 3) * 8f; val z0 = z + hash(i, j, 4) * 8f
                val x1 = x0 + w; val z1 = z0 + d
                val street = z1 > -16f && z0 < 12f
                if (!street && keep.none { x1 + gap > it[0] && x0 - gap < it[1] && z1 + gap > it[2] && z0 - gap < it[3] }) {
                    val r = hash(i, j, 5)
                    if (r < 0.1f && w < 15f) {
                        // letreiro alto em vez de prédio
                        val sx = (x0 + x1) / 2f
                        boxes.add(Box(sx - 0.15f, sx + 0.15f, z0 + 2f, z0 + 2.3f, 7.2f, 0f, 1, auto = false, solid = false).also { it.see = true; it.win = true })
                        boxes.add(Box(sx - 0.25f, sx + 0.25f, z0, z0 + 4.6f, 12.5f, 7.2f, 11, auto = false, solid = false).also { it.see = true; it.win = true })
                    } else {
                        val dx = x0 - 70f; val dz = z0 - 50f
                        val core = max(0f, 1f - hypot(dx, dz) / 190f)
                        val hh = 14f + 40f * hash(i, j, 6).pow(1.5f) + 70f * core * hash(i, j, 7)
                        boxes.add(Box(x0, x1, z0, z1, hh.coerceAtMost(125f), 0f, 10, auto = false))
                    }
                    n++
                }
                z += 22f; j++
            }
            x += 22f; i++
        }
    }

    fun trackSpot(x: Float, z: Float) {
        val cur = spots[spot]
        if (hypot(x - cur.x, z - cur.z) < 9f) return
        var bd = 8f
        for ((i, s) in spots.withIndex()) { val d = hypot(x - s.x, z - s.z); if (d < bd) { bd = d; spot = i } }
    }

    init {
        spot("INÍCIO", "analógico até o fim: correr  •  PULAR perto de um obstáculo", 0f, 0f)

        // barras
        spot("BARRAS DE BALANÇO", "PULAR agarra  •  analógico: cima balança, lados anda, baixo vira  •  PULAR sobe na barra  •  cima + PULAR salta (de novo no ar: mortal)  •  AGACHAR desce", -38f, 6f)
        for (i in 0 until 4) bar(-38f, 17f + i * 3.8f, 3.6f)

        // torre: barras uma em cima da outra
        spot("TORRE DE BARRAS", "pendurado: PULAR sobe e agacha na barra  •  em cima: PULAR pula para a de cima, AGACHAR volta  •  pendurado: AGACHAR cai para a de baixo", -31f, 8f)
        for (i in 0 until 3) bar(-31f, 14f, 2.4f, Bar.HEIGHT + i * TOWER, posts = i == 2)

        // beirada
        spot("BEIRADA", "corra e PULAR: pisa na parede e agarra  •  de lado no analógico (também nas quinas)  •  PULAR sobe, AGACHAR solta  •  lá em cima, AGACHAR na borda se pendura", -52f, 6f)
        block(-52f, 14f, 9f, 5f, 3.0f)
        block(-55.5f, 11.8f, 2f, 2.2f, 3.0f)   // sai para a frente na ponta direita: quina para dentro

        // escalada
        spot("ESCALADA", "PULAR nas barras de neon  •  analógico escala (também na diagonal e nas quinas)  •  olhando para a outra parede, PULAR salta  •  na lateral, para baixo + PULAR salta para trás  •  AGACHAR solta (no topo, na borda: desce)", -66f, 6f)
        climbWall(-66f, 14f)
        climbPanel(walls.last())
        backPanel(walls.last())

        // correr pela parede: seis paredes alternando os lados, para ir saltando de uma para a outra
        spot("CORRIDA NA PAREDE", "corra ao lado da parede e PULAR  •  PULAR de novo salta para a parede do outro lado", -84f, 4f)
        for (i in 0 until 6) block(if (i % 2 == 0) -82.35f else -85.65f, 15f + i * 6f, 0.5f, 8f, 3.6f)

        // 1: muretas em sequência
        spot("MURETAS", "corra e toque PULAR antes de cada mureta", -24f, 8f)
        for (i in 0 until 5) rail(-24f, 15f + i * 7f)

        // 2: blocos para subir correndo
        spot("BLOCOS", "PULAR para subir  •  siga correndo para descer", -12f, 8f)
        for (i in 0 until 3) block(-12f, 15f + i * 10f, 4f, 4f, L)

        // 3: escadaria alta
        spot("ESCADARIA", "PULAR em cada degrau", 0f, 8f)
        for (i in 1..4) block(0f, 11f + i * 4f, 5f, 4f, L * i)
        block(0f, 31f, 5f, 4f, L * 4)
        for (i in 1..3) block(0f, 31f + i * 4f, 5f, 4f, L * (4 - i))   // descida do outro lado: dá para voltar subindo

        // 4: paredões
        spot("PAREDÕES", "PULAR de frente para escalar  •  duas vezes até o topo", 12f, 8f)
        block(12f, 14f, 6f, 6f, H)
        block(12f, 20f, 6f, 6f, H * 2)
        block(12f, 26f, 6f, 6f, H)   // degrau do outro lado: dá para voltar escalando

        // 5: telhados com vãos
        spot("TELHADOS", "suba, corra e PULAR na beirada para atravessar o vão", 26f, 6f)
        block(26f, 11f, 5f, 8f, H)
        block(26f, 21.5f, 5f, 8f, H)
        block(26f, 32.5f, 5f, 8f, H)
        rail(26f, 36.5f, 5f, H + L)
        block(26f, 43.5f, 5f, 6f, H)

        // 6: do alto para a mureta
        spot("SALTO E AGARRÃO", "do alto, corra e PULAR: ele agarra a beirada no ar", -24f, 56f)
        block(-24f, 60f, 5f, 5f, H)
        rail(-24f, 71.8f, 5f)

        // 7: bloco baixo para o alto
        spot("PULO PARA O ALTO", "suba no baixo e PULAR para o alto", -12f, 56f)
        block(-12f, 61f, 4f, 3f, L)
        block(-12f, 66.5f, 5f, 5f, H)

        // cercas: duas baixas, duas médias e uma alta
        spot("CERCAS", "corra e toque PULAR antes de cada cerca  •  na baixa, parado também dá", 40f, 6f)
        fence(40f, 17f, 0.84f); fence(40f, 29f, 0.84f); fence(40f, 41f, 1.22f); fence(40f, 53f, 1.22f); fence(40f, 66f, 3.35f)

        spot("DESLIZE", "correndo: AGACHAR desliza por baixo  •  PULAR passa por cima", 54f, 6f)
        lowBar(54f, 17f); lowBar(54f, 28f); lowBar(54f, 39f, 2.2f); lowBar(54f, 52f); lowBar(54f, 57f)

        // plataformas: vãos curtos (passo largo) e degraus de 1,65 m
        spot("PLATAFORMAS", "1º vão (curto): PULAR = passada larga  •  2º vão (grande): PULAR = salto  •  no muro alto: PULAR sobe", 70f, 6f)
        block(70f, 11f, 4f, 3f, L); block(70f, 14.9f, 4f, 4f, L); block(70f, 20.9f, 4f, 4f, L)
        block(70f, 33f, 5f, 4f, STEP); block(70f, 37f, 5f, 5f, STEP * 2)

        // deslizes: em pé no piso liso e numa rampa de 45°
        spot("DESLIZE EM PÉ", "corra pela faixa lisa: ele desliza em pé", 84f, 4f)
        slick(84f, 14f, 30f)
        spot("RAMPA 45°", "corra ou ande até a rampa para descer deslizando  •  segurando AGACHAR desce sentado", 98f, 8.5f, RAMP_TOP)
        block(98f, 6f, 5f, 8f, RAMP_TOP); ramp(98f, 14f, RAMP_TOP, 2.5f)

        // janelas
        spot("JANELAS", "PULAR perto da janela: passa por ela  •  com vidro, o primeiro PULAR quebra (segure para a frente que ele já atravessa)", 112f, 6f)
        window(112f, 15f, 0, 0.8f, 1.95f, false); window(112f, 26f, 0, 0.8f, 1.95f, true)
        spot("JANELA ALTA", "corra e PULAR antes da janela: salta com os pés na frente", 126f, 4f)
        window(126f, 20f, 1, 1.35f, 2.175f, false)
        spot("VIDRO NO ALTO", "corra e PULAR: balança na barra e arromba o vidro com os pés", 140f, 6f)
        window(140f, 18f, 2, 1.35f, 2.4f, true)

        spot("BURACO", "suba a escada e PULAR perto do buraco: ele salta para dentro  •  saia por baixo", 96f, 72f, 0f, -(PI / 2).toFloat())
        pit(80f, 72f)
        spot("SALTOS NUMA PERNA", "PULAR na beirada vai para o toco  •  segure para a frente ou PULAR para seguir  •  para trás: vira  •  AGACHAR desce", 112f, 62f)
        stiltLine(112f, 71f, 5)

        spot("ESCADA DE MÃO", "PULAR na escada: sobe  •  analógico para cima/baixo  •  AGACHAR escorrega  •  em cima, AGACHAR de frente para a beirada desce", 130f, 63f)
        ladder(130f, 70f, 4.26f)

        // 8: circuito
        spot("CIRCUITO", "tudo junto, sem parar", 4f, 54f)
        rail(4f, 61f)
        block(4f, 68f, 4f, 4f, L)
        rail(4f, 78f)
        block(4f, 85f, 5f, 5f, H)
        block(4f, 92.8f, 5f, 4f, H)
        rail(4f, 103f)

        // ---- parque aquático: piscinas afundadas (a água fica 20 cm abaixo da borda) ----
        // praia: entra andando, a água sobe até o peito, depois dá pé nenhum; torre e trampolim no fundo
        spot("PISCINA RASA", "ande ou corra na água: a rampa vai afundando  •  na parte funda ele nada  •  PULAR salta da água  •  AGACHAR mergulha", 180f, 6f)
        pools.add(Pool("praia", 168f, 192f, 12f, 52f, floatArrayOf(12f, 0f, 24f, 0.9f, 30f, 1.8f, 36f, 4.6f, 52f, 4.6f), respawnX = 180f, respawnZ = 8f))
        spot("TORRE DE SALTO", "suba a escada, corra e PULAR da ponta: salta de cabeça ou de pé na água  •  segure AGACHAR para afundar", 180f, 74f)
        block(180f, 52f, 6f, 4f, STEP * 2.09f)          // torre: 3,44 m
        block(172f, 52f, 4f, 4f, STEP * 1.04f)          // trampolim: 1,72 m
        block(180f, 56f, 6f, 4f, L * 3)
        block(180f, 60f, 6f, 4f, L * 2)
        block(180f, 64f, 6f, 4f, L)
        // raias: cinco estilos de nado, um por raia; o fundo desce na entrada e sobe na saída
        spot("RAIAS", "cada raia tem um nado (crawl, crawl rápido, costas)  •  PULAR na borda mergulha, AGACHAR afunda, PULAR embaixo sobe", 209f, 6f)
        pools.add(Pool("raias", 200f, 218f, 12f, 60f, floatArrayOf(12f, 0f, 17f, 3.8f, 55f, 3.8f, 60f, 0f), lanes = 5, respawnX = 209f, respawnZ = 8f))
        // nado livre: o corpo fica sempre de frente; costas e lados saem do analógico
        spot("NADO LIVRE", "o corpo fica olhando para a frente: analógico para trás nada de costas, para os lados nada de lado", 237f, 6f)
        pools.add(Pool("livre", 228f, 246f, 12f, 40f, floatArrayOf(12f, 0f, 16f, 3.5f, 36f, 3.5f, 40f, 0f), lock = 0f, respawnX = 237f, respawnZ = 8f))
        // poço fundo: ar contado, bolhas; saia pulando da água
        spot("POÇO FUNDO", "AGACHAR mergulha, PULAR sobe  •  sem ar ele se afoga  •  na beirada, PULAR salta para fora", 178f, 78f)
        pools.add(Pool("poco", 170f, 186f, 82f, 98f, floatArrayOf(82f, 12f, 98f, 12f), respawnX = 178f, respawnZ = 78f))
        if (city) dress()
    }
}
