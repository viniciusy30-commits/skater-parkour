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
/** botão de chão do puzzle do mapa Telhados: pisar em cima aciona; [off] é o desenho apagado e [on] o aceso */
class Pad(val x: Float, val z: Float, val y: Float, val off: Box, val on: Box) { var active = false }
/** plataforma de checkpoint: acende quando o jogador sobe nela */
class Cp(val x: Float, val y: Float, val z: Float, val idx: Int, val off: Box, val on: Box, val fx: Box? = null)

class Course(val city: Boolean = false, val map: Int = 0, val level: LLevel? = null) {
    val boxes = ArrayList<Box>()
    /** escadas de degraus (usam as animações de escada) */
    val stairs = ArrayList<Escada>()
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
    /** escada de degraus: pé em (x, z) já no mundo, sobe [top] metros no rumo (dx, dz) */
    private fun escada(x: Float, z: Float, dx: Float, dz: Float, width: Float, top: Float) {
        val n = kotlin.math.round(top / 0.2f).toInt(); val rise = top / n
        for (i in 0 until n) {
            val a = i * Escada.PISADA; val b = a + Escada.PISADA; val h = (i + 1) * rise
            if (dx == 0f) boxes.add(Box(x - width / 2, x + width / 2, z + kotlin.math.min(a * dz, b * dz), z + kotlin.math.max(a * dz, b * dz), h, auto = false))
            else boxes.add(Box(x + kotlin.math.min(a * dx, b * dx), x + kotlin.math.max(a * dx, b * dx), z - width / 2, z + width / 2, h, auto = false))
        }
        stairs.add(EscadaReta(x, z, dx, dz, 0f, n, rise, width / 2))
    }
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
        escada(x + rx + kotlin.math.round(top / 0.2f) * Escada.PISADA, z, -1f, 0f, r * 2, top)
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


    // =====================================================================
    // MAPA 1: TELHADOS DA NIGHT CITY
    // Tudo olha para +Z e só usa medidas já testadas na pista (vão de 2,5–3 m entre telhados, parede de 3,6 m com corrida de 6 em 6 m,
    // barras a 2,75 m de espaço de 3,8 m, degraus de L e H, escada de 4,26 m, piscina de 3,5 m de fundo).
    // =====================================================================
    val pads = ArrayList<Pad>()
    val cps = ArrayList<Cp>()
    val lands = ArrayList<FloatArray>()
    var roomDoor: Box? = null; var roomStage = 0
    var gate: Box? = null; var door: Box? = null
    /** checkpoint mais longe que o jogador já alcançou e fase da praça: 0 antes, 1–3 ondas, 4 puzzle, 5 portão aberto */
    var reached = 0; var stage = 0; var gateOpen = false
    val plazaY = Arena.HIGH * 2f
    /** praça de combate: x0, x1, z0, z1 */
    val PLAZA = floatArrayOf(-14f, 14f, 231f, 267f)
    /** chão do beco (depois da escada), base da escada de mão, começo do canal e linha de chegada */
    val ALLEY_Z = 112f
    val LADDER_Z = 284.4f
    val FINISH_Z = 352.5f

    private fun roof(x0: Float, x1: Float, z0: Float, z1: Float, h: Float) { boxes.add(Box(x0, x1, z0, z1, h, 0f, 0, auto = true)) }
    private fun dynBox(x0: Float, x1: Float, z0: Float, z1: Float, h: Float, y0: Float, style: Int, solid: Boolean): Box =
        Box(x0, x1, z0, z1, h, y0, style, auto = false, solid = solid).also { it.dyn = true; it.see = true; boxes.add(it) }
    private fun fieldWall(x0: Float, x1: Float, z0: Float, z1: Float) { boxes.add(Box(x0, x1, z0, z1, plazaY + 5f, 0f, 3, auto = false).also { it.see = true }) }
    /** mureta de [h] de altura total (do chão), atravessando o telhado todo */
    private fun roofRail(z: Float, h: Float, w: Float = 8f) = rail(0f, z, w, h)

    /** trilho (mureta) de [x0] a [x1] */
    private fun railAt(x0: Float, x1: Float, z: Float, h: Float) = blockAbs((x0 + x1) / 2f, z, x1 - x0, 0.3f, h, 3)

    /** cenário só de desenho (sem colisão): 0 = contêiner, 15 = pilar de neon, 16 = arco, 17 = cristal flutuante */

    private fun deco(style: Int, x0: Float, x1: Float, z0: Float, z1: Float, h: Float, y0: Float = -4.9f) {
        boxes.add(Box(x0, x1, z0, z1, h, y0, style, auto = false, solid = false).also { it.see = true })
    }
    private fun pylonAt(x: Float, z: Float, h: Float, w: Float = 1.3f) = deco(15, x - w, x + w, z - w, z + w, h)
    private fun archAt(x0: Float, x1: Float, z: Float, h: Float) = deco(16, x0, x1, z - 0.25f, z + 0.25f, h)
    private fun crystalAt(x: Float, z: Float, y: Float, h: Float, w: Float = 2.2f) = deco(17, x - w, x + w, z - w, z + w, y + h, y)

    /** água do mapa Telhados: tudo é água, menos os trechos de chão (ilhas, beco) registrados em [lands] */
    private fun roofWater(): WaterMask {
        val nx = 200; val nz = 560; val ox0 = -100f; val oz0 = -100f
        val bits = BooleanArray(nx * nz) { true }
        for (l in lands) {
            for (j in 0 until nz) {
                val cz = oz0 + j + 0.5f
                if (cz < l[2] || cz > l[3]) continue
                for (i in 0 until nx) { val cx = ox0 + i + 0.5f; if (cx >= l[0] && cx <= l[1]) bits[j * nx + i] = false }
            }
        }
        return WaterMask(ox0, oz0, 1f, nx, nz, bits)
    }
    private fun land(x0: Float, x1: Float, z0: Float, z1: Float) { lands.add(floatArrayOf(x0, x1, z0, z1)) }
    /** conduto de cenário (só desenho): canos com anéis de luz */
    private fun conduitAt(x0: Float, x1: Float, z0: Float, z1: Float, y1: Float, y0: Float = -4.9f) = deco(22, x0, x1, z0, z1, y1, y0)

    /** fatias retas e invisíveis que formam um disco (a colisão do pedestal redondo; o desenho é do estilo 30) */
    private fun discSolid(cx: Float, cz: Float, r: Float, top: Float, base: Float) {
        val n = 16
        for (i in 0 until n) {
            val z0 = -r + 2f * r * i / n; val z1 = -r + 2f * r * (i + 1) / n
            val hw = sqrt(max(0f, r * r - max(z0 * z0, z1 * z1)))
            if (hw < 0.2f) continue
            boxes.add(Box(cx - hw, cx + hw, cz + z0, cz + z1, top, base, 9, auto = false))
        }
    }

    /** pedestal de partida no meio da água: três camadas redondas, disco hexagonal, emissor e oito pilares; o topo das camadas sobe de T até T + 0,5 */
    private fun startPedestal(cx: Float, cz: Float, r: Float, t: Float) {
        deco(30, cx - r, cx + r, cz - r, cz + r, t + 0.5f)
        discSolid(cx, cz, r, t, 0f); discSolid(cx, cz, r * 0.72f, t + 0.2f, t)
        discSolid(cx, cz, r * 0.46f, t + 0.4f, t + 0.2f); discSolid(cx, cz, r * 0.34f, t + 0.5f, t + 0.4f)
        for (k in 0 until 8) {
            val a = (k * PI / 4.0 + PI / 8.0).toFloat(); val pr = r * 0.72f - 0.9f
            val px = cx + cos(a) * pr; val pz = cz + sin(a) * pr
            boxes.add(Box(px - 0.4f, px + 0.4f, pz - 0.4f, pz + 0.4f, t + 5f, t + 0.2f, 9, auto = false).also { it.see = true })
        }
    }


    private fun buildRoofs() {
        val T = Arena.HIGH; val T2 = T * 2f; val T3 = T * 3f; val U = 4 * L   // U = 3,44 m: sobe 1,3 m sobre o telhado de 2,14
        // 1) plataforma de partida (grande, com portal, pilares e canos) e terraço em zigue-zague
        startPedestal(0f, -9f, 10f, T)   // o início: pedestal redondo no meio da água (no lugar da plataforma retangular)
        roof(-4f, 4f, -2f, 12f, T)
        blockAbs(0f, 5f, 8f, 3f, T + 3f)   // parede de 3 m na largura do terraço: agarrar a beirada e subir
        archAt(-3.6f, 3.6f, 1.6f, T + 4.6f)
        for (sx in floatArrayOf(-1f, 1f)) conduitAt(sx * 4.5f - 0.1f, sx * 4.5f + 0.1f, 11.9f, 12.2f, T - 0.3f, T - 3.5f)
        roof(-4f, 4f, 14.5f, 22f, T); railAt(-4f, 4f, 18f, T + L)
        roof(6.5f, 15f, 14.5f, 22f, T)
        roof(8f, 16f, 24.5f, 32f, T); railAt(8f, 16f, 28f, T + L)
        roof(8f, 16f, 34.5f, 42f, U)
        roof(-3f, 5.5f, 35f, 43f, U)
        // 2) corredor de neon: só o começo e o fim têm chão; no meio são quatro paredes sobre a água, alternando os lados
        roof(-4f, 4f, 45.5f, 63f, U)
        for (i in 0 until 4) { val x = if (i % 2 == 0) 1.65f else -1.65f; boxes.add(Box(x - 0.25f, x + 0.25f, 60f + i * 6f, 68f + i * 6f, U + 3.6f, 0f, 3, auto = false)) }
        roof(-4f, 4f, 81f, 100f, U); roofRail(91f, U + L); roofRail(96f, U + L)
        // rampa de 45° descendo: pegar embalo
        ramp(0f, 100f, U, 3f)
        land(-5f, 5f, 100f, 146f)
        val az = ALLEY_Z; val P = PLAZA
        val cz = P[2] - 13f
        // 3b) PAREDE PENDURADA: parede de 3 m sobre a água; o topo está tampado por uma viga de segurança até x = 9,
        // então só dá para subir no fim da parede: pendurar na beirada e ir andando pendurado para a direita
        val hz = 146f
        roof(-5f, 13f, hz, hz + 4f, 3.0f)
        boxes.add(Box(-5f, 9f, hz, hz + 4f, 5.4f, 3.14f, 6, auto = false).also { it.see = true })
        conduitAt(8.9f, 9.3f, hz, hz + 0.4f, 3.2f); conduitAt(8.9f, 9.3f, hz + 3.6f, hz + 4f, 3.2f)
        // rampa de volta ao chão: 3 m de descida direto para as barras
        ramp(11f, hz + 4f, 3.0f, 2f)
        land(7f, 19f, hz + 4f, 167.5f)
        // 3c) BARRAS EM DEGRAUS: as barras de cima só existem num canto; para descer há que andar pendurado até o outro canto
        fun upperBar(x: Float, z: Float, half: Float, y: Float) {
            bar(x, z, half, y, posts = false)
            for (s in intArrayOf(-1, 1)) conduitAt(x + s * half - 0.1f + ox, x + s * half + 0.1f + ox, z - 0.1f + oz, z + 0.1f + oz, y + 0.12f)
        }
        val BY = Bar.HEIGHT; val BY2 = Bar.HEIGHT + TOWER
        bar(13f, 168f, 3.0f); bar(13.6f, 171.8f, 3.6f)
        upperBar(17.8f, 171.8f, 2.0f, BY2)
        upperBar(18.4f, 175.6f, 2.6f, BY2)
        upperBar(16.4f, 179.4f, 3.4f, BY2)
        // viga de segurança na frente da barra alta: sem passagem por cima, só descendo
        boxes.add(Box(13f, 21f, 181.5f, 185.5f, 7.4f, 4.5f, 6, auto = false).also { it.see = true })
        bar(12.4f, 179.4f, 2.2f, BY)
        bar(12.8f, 183.2f, 2.8f)
        // subindo de novo pelo canto esquerdo, depois barras altas em curva até o quarto
        upperBar(9.2f, 183.2f, 2.2f, BY2)
        upperBar(9.4f, 187f, 2.4f, BY2)
        upperBar(9.6f, 190.8f, 2.2f, BY2)   // a barra do meio
        upperBar(9.6f, 194.8f, 2.2f, BY2)   // a da frente: PULAR de novo quebra o vidro com os pés
        // 3d) o quarto fechado: janela de vidro na frente, porta nos fundos que tranca durante a luta
        val rz0 = 197f; val rz1 = 209f; val wt = U + 3.3f
        roof(5f, 14f, rz0 + 0.05f, rz1, U)
        window(9.6f, rz0, 2, U, U + 2.6f, true)
        boxes.add(Box(5f, 7.6f, rz0 - 0.06f, rz0 + 0.06f, wt, 0f, 3, auto = false).also { it.see = true })
        boxes.add(Box(11.6f, 14f, rz0 - 0.06f, rz0 + 0.06f, wt, 0f, 3, auto = false).also { it.see = true })
        boxes.add(Box(4.7f, 5f, rz0, rz1 + 0.3f, wt, 0f, 3, auto = false).also { it.see = true })
        boxes.add(Box(14f, 14.3f, rz0, rz1 + 0.3f, wt, 0f, 3, auto = false).also { it.see = true })
        boxes.add(Box(5f, 14f, rz0, rz1 + 0.3f, wt + 0.3f, wt, 3, auto = false).also { it.see = true })
        boxes.add(Box(5f, 8.2f, rz1, rz1 + 0.3f, wt, 0f, 3, auto = false).also { it.see = true })
        boxes.add(Box(11f, 14f, rz1, rz1 + 0.3f, wt, 0f, 3, auto = false).also { it.see = true })
        roomDoor = dynBox(8.2f, 11f, rz1, rz1 + 0.3f, wt, 0f, 2, false).also { it.visible = false }
        roof(6f, 11.5f, rz1 + 0.3f, 219.5f, U)
        roof(-3f, 3f, cz, cz + 6f, T); roof(-3f, 3f, cz + 6f, P[2], T2)
        // 4) praça de combate, fechada por muros de energia; a porta de entrada só fecha quando a luta começa
        roof(P[0], P[1], P[2], P[3], T2)
        fieldWall(P[0] - 0.4f, P[0], P[2], P[3] + 0.4f); fieldWall(P[1], P[1] + 0.4f, P[2], P[3] + 0.4f)
        fieldWall(P[0], -3f, P[2], P[2] + 0.4f); fieldWall(3f, P[1], P[2], P[2] + 0.4f)
        fieldWall(P[0], -3f, P[3], P[3] + 0.4f); fieldWall(3f, P[1], P[3], P[3] + 0.4f)
        door = dynBox(-3f, 3f, P[2], P[2] + 0.4f, T2 + 5f, 0f, 2, false).also { it.visible = false }
        gate = dynBox(-3f, 3f, P[3], P[3] + 0.4f, T2 + 5f, 0f, 2, true)
        val pc = P[2] + 18f
        for ((px, pzz) in listOf(-8f to -8f, 8f to -8f, -8f to 8f, 8f to 8f)) blockAbs(px, pc + pzz, 3f, 3f, L)
        blockAbs(0f, pc - 6f, 5f, 4f, T)
        // 5) puzzle: dois botões em terraços altos nos cantos do fundo
        val pz0 = P[3] - 10f
        roof(-8f, -5.5f, pz0 + 1f, pz0 + 9f, T3)
        roof(-14f, -10.5f, pz0, P[3], 9 * L)
        roof(3.5f, 6.5f, pz0 + 1f, pz0 + 9f, T3); roof(9f, 14f, pz0, P[3], T3)
        for ((px, ph) in listOf(-12.2f to 9 * L, 11.5f to T3)) {
            val pzz = pz0 + 5f
            val off = dynBox(px - 0.7f, px + 0.7f, pzz - 0.7f, pzz + 0.7f, ph + 0.1f, ph, 6, false)
            val on = dynBox(px - 0.7f, px + 0.7f, pzz - 0.7f, pzz + 0.7f, ph + 0.1f, ph, 7, false).also { it.visible = false }
            pads.add(Pad(px, pzz, ph, off, on))
        }
        // 6) depois do portão: telhados altos em curva, muretas e a escada de mão pela fachada (4,26 m)
        val g0 = P[3] + 0.4f; val lz = LADDER_Z
        roof(-4f, 4f, g0, g0 + 8f, T2)
        roof(-4f, 4f, g0 + 11f, g0 + 18.6f, T2); roofRail(g0 + 15f, T2 + L)
        roof(-13f, -6.5f, g0 + 10f, g0 + 18f, T2)
        roof(-14f, -6.5f, g0 + 20.5f, g0 + 28f, T2); railAt(-14f, -6.5f, g0 + 24f, T2 + L)
        roof(-4f, 5f, g0 + 23f, g0 + 30.6f, T2)
        roof(7.5f, 16f, lz + 7f, lz + 16f, T2)
        ladder(13f, lz, 4.26f)
        land(9f, 29f, lz - 12.4f, lz + 1.6f)
        // 7) trecho final sobre a água: plataformas mais estreitas, degraus, curva em U e o cais
        val fz = lz + 4.1f
        roof(20f, 24.5f, fz, fz + 5.5f, L)
        roof(20f, 25f, fz + 8f, fz + 13.5f, T)
        roof(20f, 25.5f, fz + 16f, fz + 23.5f, U)
        roof(29.5f, 35f, fz + 16f, fz + 23.5f, U)
        roof(29.5f, 37f, fz + 26f, fz + 33.5f, U); railAt(29.5f, 37f, fz + 29.5f, U + L)
        roof(20f, 27f, fz + 28.5f, fz + 35.5f, T)
        roof(20f, 26.5f, fz + 38f, fz + 45.5f, T)
        roof(18f, 34f, fz + 48f, fz + 69.5f, T)
        dynBox(18f, 34f, FINISH_Z, FINISH_Z + 0.3f, T + 0.05f, T, 7, false)
        for (sx in floatArrayOf(18f, 33.8f)) boxes.add(Box(sx, sx + 0.2f, FINISH_Z, FINISH_Z + 0.3f, T + 3.2f, T, 1, auto = false).also { it.see = true })
        for (sx in floatArrayOf(18.5f, 33.5f)) pylonAt(sx, FINISH_Z + 3f, T + 7f, 0.6f)
        archAt(21f, 31f, FINISH_Z + 0.15f, T + 4.2f)
        // checkpoints: o último só vale depois que o jogador chega nele
        val s0 = spots.size
        spots.add(Spot("PEDESTAL", "desça do pedestal e siga pelo terraço  •  corra e PULAR na beirada para atravessar os vãos  •  caiu na água: volta ao checkpoint", 0f, T + 0.5f, -9f, 0f))
        spots.add(Spot("MIRANTE NEON", "o último salto sobe  •  depois volte para a esquerda e siga para o corredor", 12f, U, 38f, -1.5708f))
        spots.add(Spot("CORREDOR DE NEON", "corra ao lado da parede e PULAR  •  PULAR de novo salta para a parede do outro lado  •  só há chão no começo e no fim", 0f, U, 48f, 0f))
        spots.add(Spot("RAMPA E BECO", "desça a rampa com embalo  •  janela alta: corra e PULAR, pés na frente  •  janela de vidro: PULAR balança na barra e arromba com os pés", 0f, 0f, az + 3f, 0f))
        spots.add(Spot("PAREDE PENDURADA", "a viga tampa o topo: PULAR na parede, agarre a beirada e ande pendurado (analógico para a direita) até o fim da viga, depois PULAR sobe", -2f, 0f, 139f, 0f))
        spots.add(Spot("BARRAS EM DEGRAUS", "as barras de cima só existem num canto: ande pendurado até lá e PULAR sobe  •  AGACHAR pendurado desce para a de baixo  •  na última barra, cima + PULAR quebra o vidro com os pés", 13f, 0f, 160f, 0f))
        spots.add(Spot("QUARTO", "luta dentro do quarto: a porta dos fundos só abre quando todos caírem", 9.6f, U, 201.5f, 0f))
        spots.add(Spot("PRAÇA", "ao entrar a porta fecha: três ondas  •  depois acione os 2 botões nos terraços do fundo", 0f, T2, P[2] - 3f, 0f))
        spots.add(Spot("TELHADOS ALTOS", "siga a curva dos telhados, volte pela direita e AGACHAR na beirada da escada para descer pela fachada", 0f, T2, g0 + 1f, 0f))
        spots.add(Spot("DOCA", "pule da ilhota para as plataformas sobre a água, subindo a cada salto", 22f, 0f, lz - 4.4f, 0f))
        spots.add(Spot("TRECHO FINAL", "curva em U sobre a água até o cais: cruze a linha de chegada", 22.7f, U, fz + 19.5f, 1.5708f))
        for (i in s0 until spots.size) {
            val sp = spots[i]
            // o primeiro (a partida) fica no pedestal, que já tem o seu desenho: o pad dele vai para baixo da água, sem colisão
            val first = i == s0; val by = if (first) -50f else sp.y
            val off = dynBox(sp.x - 1.4f, sp.x + 1.4f, sp.z - 1.4f, sp.z + 1.4f, by + 0.22f, by, 18, !first)
            val on = dynBox(sp.x - 1.4f, sp.x + 1.4f, sp.z - 1.4f, sp.z + 1.4f, by + 0.22f, by, 19, !first).also { it.visible = false }
            val fx = dynBox(sp.x - 1.3f, sp.x + 1.3f, sp.z - 1.3f, sp.z + 1.3f, by + 3.8f, by + 0.22f, 20, false).also { it.visible = false }
            cps.add(Cp(sp.x, sp.y, sp.z, i - s0, off, on, fx))
        }
        pools.add(Pool("rio neon", -100f, 100f, -100f, 460f, floatArrayOf(-100f, 5f, 460f, 5f), wl = -0.05f, respawnX = 0f, respawnZ = 2f, mask = roofWater()))
    }



    // =====================================================================
    // MAPA 2: MAPA FEITO NO EDITOR (peças, checkpoints, ondas e chegada vêm do [LLevel])
    // =====================================================================
    class CWave(val src: LWave) { var round = 0; var ring: List<Box> = emptyList() }
    val cWaves = ArrayList<CWave>()
    var curWave = -1
    var goalPt: LPoint? = null; var goalR = 4f

    private fun tintOf(c: Int) = floatArrayOf(((c shr 16) and 255) / 255f, ((c shr 8) and 255) / 255f, (c and 255) / 255f)

    private fun buildCustom(L: LLevel) {
        val hw = L.sizeW / 2f; val hd = L.sizeD / 2f
        // muros em volta do mapa
        if (L.border) {
            val wt = tintOf(L.wallColor); val wh = 9f
            for (r in listOf(floatArrayOf(-hw - 1f, hw + 1f, -hd - 1f, -hd), floatArrayOf(-hw - 1f, hw + 1f, hd, hd + 1f),
                    floatArrayOf(-hw - 1f, -hw, -hd, hd), floatArrayOf(hw, hw + 1f, -hd, hd)))
                boxes.add(Box(r[0], r[1], r[2], r[3], wh, 0f, 3, auto = false).also { it.tint = wt; it.tex = 1; it.see = true })
        }
        // peças
        for (b in L.blocks) {
            val tn = tintOf(b.color)
            when (b.kind) {
                K.RAMPA -> {
                    ramp(b.x, b.z - b.h / 2f, b.h, b.w / 2f)
                    boxes.last().let { it.tint = tn }
                }
                K.BARRA -> bar(b.x, b.z, b.w / 2f, b.h)
                K.ESCORREGA -> slick(b.x, b.z - b.d / 2f, b.z + b.d / 2f, b.w / 2f)
                K.PISCINA -> {
                    val px0 = b.x - b.w / 2f; val px1 = b.x + b.w / 2f; val pz0 = b.z - b.d / 2f; val pz1 = b.z + b.d / 2f
                    val dep = max(1.5f, b.h)
                    pools.add(Pool("piscina", px0, px1, pz0, pz1, floatArrayOf(pz0, dep - b.y0, pz1, dep - b.y0), wl = b.y0 - 0.2f, respawnX = b.x, respawnZ = pz0 - 3f, top = b.y0, glass = b.y0 > 8f))
                }
                else -> for (p in b.also { it.escada()?.let { e -> stairs.add(e) } }.parts()) {
                    if (p[1] - p[0] < 0.05f || p[3] - p[2] < 0.05f || p[4] - p[5] < 0.05f) continue
                    val st = if (b.kind == K.MURETA) 3 else 0
                    boxes.add(Box(p[0], p[1], p[2], p[3], p[4], p[5], st, auto = b.kind != K.PILAR && b.escada() == null).also { it.tint = tn; it.tex = b.tex })
                }
            }
        }
        // chão de água: tudo fora das peças é água (cair volta ao último checkpoint)
        if (L.floor == 1) {
            val m = 30f
            pools.add(Pool("agua", -hw - m, hw + m, -hd - m, hd + m, floatArrayOf(-hd - m, 5f, hd + m, 5f), wl = -0.05f, respawnX = L.spawn.x, respawnZ = L.spawn.z - 2f))
        }
        // checkpoints: o primeiro é o ponto de partida
        val pts = ArrayList<LPoint>(); pts.add(L.spawn); pts.addAll(L.cps)
        val s0 = spots.size
        // na água, se o início não está sobre uma peça, ganha uma plataforma para não cair no começo
        var spawnY = max(L.spawn.y, 0f)
        if (L.floor == 1) {
            var cov = false
            for (b in L.blocks) {
                if (b.kind != K.BLOCO && b.kind != K.PAREDE && b.kind != K.PILAR && b.kind != K.MURETA) continue
                for (p in b.parts()) if (L.spawn.x >= p[0] && L.spawn.x <= p[1] && L.spawn.z >= p[2] && L.spawn.z <= p[3] && p[4] >= spawnY - 0.01f && p[4] <= spawnY + 0.3f) cov = true
            }
            if (!cov) {
                spawnY = 0.3f
                boxes.add(Box(L.spawn.x - 3f, L.spawn.x + 3f, L.spawn.z - 3f, L.spawn.z + 3f, 0.3f, 0f, 0, auto = true).also { it.tint = tintOf(L.wallColor); it.tex = 1 })
            }
        }
        for ((i, p) in pts.withIndex()) {
            val py = if (i == 0) spawnY else max(p.y, 0f)
            spots.add(Spot(if (i == 0) "INÍCIO" else "CHECKPOINT $i", "", p.x, py, p.z, p.yaw))
        }
        for (i in s0 until spots.size) {
            val sp = spots[i]
            if (L.floor == 1 && i == s0) {   // o início não tem plataforma: renasce direto no chão do mapa
                val ghost = Box(sp.x - 1.4f, sp.x + 1.4f, sp.z - 1.4f, sp.z + 1.4f, sp.y + 0.22f, sp.y, 18, auto = false, solid = false)
                cps.add(Cp(sp.x, sp.y, sp.z, 0, ghost, ghost)); continue
            }
            val off = dynBox(sp.x - 1.4f, sp.x + 1.4f, sp.z - 1.4f, sp.z + 1.4f, sp.y + 0.22f, sp.y, 18, true)
            val on = dynBox(sp.x - 1.4f, sp.x + 1.4f, sp.z - 1.4f, sp.z + 1.4f, sp.y + 0.22f, sp.y, 19, true).also { it.visible = false }
            val fx = dynBox(sp.x - 1.3f, sp.x + 1.3f, sp.z - 1.3f, sp.z + 1.3f, sp.y + 3.8f, sp.y + 0.22f, 20, false).also { it.visible = false }
            cps.add(Cp(sp.x, sp.y, sp.z, i - s0, off, on, fx))
        }
        // chegada
        L.goal?.let { g ->
            goalPt = g; goalR = L.goalR
            val gy = max(g.y, 0f); val r = L.goalR
            dynBox(g.x - r, g.x + r, g.z - r, g.z + r, gy + 0.06f, gy, 7, false)
            for (sx in floatArrayOf(g.x - r, g.x + r - 0.2f)) boxes.add(Box(sx, sx + 0.2f, g.z - 0.1f, g.z + 0.1f, gy + 3.2f, gy, 1, auto = false).also { it.see = true })
            archAt(g.x - r + 0.6f, g.x + r - 0.6f, g.z, gy + 4.2f)
        }
        // ondas
        for (w in L.waves) {
            val cw = CWave(w)
            if (w.lock) {
                val r = w.r; val y = max(w.y, 0f); val t = 0.6f
                cw.ring = listOf(
                    dynBox(w.x - r, w.x + r, w.z - r - t, w.z - r, y + 5f, y, 3, false), dynBox(w.x - r, w.x + r, w.z + r, w.z + r + t, y + 5f, y, 3, false),
                    dynBox(w.x - r - t, w.x - r, w.z - r, w.z + r, y + 5f, y, 3, false), dynBox(w.x + r, w.x + r + t, w.z - r, w.z + r, y + 5f, y, 3, false))
                for (b in cw.ring) { b.visible = false; b.solid = false }
            }
            cWaves.add(cw)
        }
    }

    /** liga ou desliga o cercado de uma onda com trava */
    fun ringOn(i: Int, on: Boolean) { if (i in cWaves.indices) for (b in cWaves[i].ring) { b.visible = on; b.solid = on } }

    /** volta o mapa do editor ao começo */
    fun resetCustom() {
        for (i in cWaves.indices) { cWaves[i].round = 0; ringOn(i, false) }
        curWave = -1; windows.forEach { it.reset() }
    }

    /** volta o mapa ao estado inicial (ou ao que o último checkpoint pede) */
    fun resetRoofs() {
        for (p in pads) { p.active = false; p.off.visible = true; p.on.visible = false }
        gate?.let { it.lift = 0f; it.visible = true; it.solid = true }
        door?.let { it.visible = false; it.solid = false }
        gateOpen = false; stage = 0; roomStage = 0
        roomDoor?.let { it.visible = false; it.solid = false }
        windows.forEach { it.reset() }
        if (reached >= 8) {
            for (p in pads) { p.active = true; p.off.visible = false; p.on.visible = true }
            openGate(true); stage = 5
        }
    }
    fun openGate(instant: Boolean = false) { gateOpen = true; gate?.let { it.solid = false; if (instant) it.visible = false } }
    fun closeDoor(shut: Boolean) { door?.let { it.visible = shut; it.solid = shut } }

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
        escada(154f + ox, 11f - kotlin.math.round(top / 0.2f) * Escada.PISADA + oz, 0f, 1f, 5f, top); bx(151.5f, 156.5f, 11f, 25.0f, top)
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
        escada(180f + ox, 56f + kotlin.math.round(STEP * 2.09f / 0.2f) * Escada.PISADA + oz, 0f, -1f, 6f, STEP * 2.09f)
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

    /** guindaste do porto: duas pernas e uma lança que avança para o sul, sobre a água (só cenário) */
    private fun craneS(x: Float, z: Float) {
        for (s in floatArrayOf(-4f, 4f)) boxes.add(Box(x + s - 0.7f, x + s + 0.7f, z - 0.7f, z + 0.7f, 26f, 0f, 1, auto = false))
        boxes.add(Box(x - 5f, x + 5f, z - 26f, z + 6f, 28f, 26f, 1, auto = false).also { it.see = true })
    }
    /** contêiner deitado no eixo X (2,14 m de altura cada); só o de baixo serve ao parkour */
    private fun containerX(x: Float, z: Float, stack: Int) {
        boxes.add(Box(x - 3.05f, x + 3.05f, z - 1.2f, z + 1.2f, H * stack, 0f, 0, auto = stack == 1))
    }
    /** água de formato livre (mar, baía, rios): uma piscina só, de fundo plano com [depth] m */
    private fun addMaskPool(name: String, m: WaterMask, depth: Float, respawnX: Float, respawnZ: Float) {
        var i0 = m.nx; var i1 = -1; var j0 = m.nz; var j1 = -1
        for (j in 0 until m.nz) for (i in 0 until m.nx) if (m.bits[j * m.nx + i]) { if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j }
        if (i1 < 0) return
        val za = m.oz + j0 * m.cell; val zb = m.oz + (j1 + 1) * m.cell
        pools.add(Pool(name, m.ox + i0 * m.cell, m.ox + (i1 + 1) * m.cell, za, zb, floatArrayOf(za, depth, zb, depth), respawnX = respawnX, respawnZ = respawnZ, mask = m))
    }

    /**
     * A Night City, no desenho da foto do mapa ([CityData]): mar, baía, rio do leste e lagos em água de formato livre; megaprédios a oeste,
     * torres do Downtown no centro, favela a leste, docas ao sul, ruas e avenidas livres. As áreas de treino de parkour e de nado ficam
     * numa zona própria ao norte, no fim da avenida central.
     */
    private fun buildCity() {
        val keep = ArrayList<FloatArray>()
        fun keepRect(x0: Float, x1: Float, z0: Float, z1: Float) { keep.add(floatArrayOf(x0, x1, z0, z1)) }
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
        fun corridor(cxc: Float, z0c: Float, names: List<String>) {
            var z = z0c
            for ((k, name) in names.withIndex()) {
                val bb = GB[name]!!; val w = bb[1] - bb[0]; val d = bb[3] - bb[2]
                val cxx = cxc + (hsh(ci, k, 3) - 0.5f) * 4f
                put(name, cxx - w / 2f, z)
                keepRect(cxx - max(w, 9f) / 2f - 2.5f, cxx + max(w, 9f) / 2f + 2.5f, z - 8f, z + d + 8f)
                z += d + 22f + hsh(ci, k, 5) * 8f
            }
            ci++
        }
        // zona de treino, ao norte da cidade: as mesmas áreas da pista de testes
        val zt = 345f
        corridor(-190f, zt, listOf("wallrun"))
        corridor(-150f, zt, listOf("beirada", "escalada", "bars", "torreBarras"))
        corridor(-115f, zt, listOf("telhados", "circuito"))
        corridor(-75f, zt, listOf("muretas", "blocos", "escadaria"))
        corridor(-35f, zt, listOf("paredoes", "janelas", "janelaAlta", "vidro"))
        corridor(5f, zt, listOf("cercas", "deslize"))
        corridor(45f, zt, listOf("slickG", "rampaG", "plataformas", "agarrao"))
        corridor(85f, zt, listOf("stiltsG", "ladderG", "queda"))
        corridor(125f, zt, listOf("pulo", "buraco"))
        put("praia", -170f, 600f); put("raias", -120f, 600f); put("livre", -40f, 600f); put("poco", 20f, 600f)

        // água
        val water = CityData.mask()
        addMaskPool("mar", water, 6f, CityData.x(512f), CityData.z(745f))

        // prédios principais, tirados da foto
        val hs = CityData.HEROES
        var k = 0
        while (k + 4 < hs.size) {
            val x0 = CityData.x(hs[k]); val x1 = CityData.x(hs[k + 2]); val z0 = CityData.z(hs[k + 3]); val z1 = CityData.z(hs[k + 1])
            tower(x0, x1, z0, z1, hs[k + 4]); keepRect(x0 - 3f, x1 + 3f, z0 - 3f, z1 + 3f)
            k += 5
        }
        // docas: pátios de contêineres, guindastes e navios
        val ct = CityData.CONT
        k = 0
        while (k + 3 < ct.size) {
            val x0 = CityData.x(ct[k]); val x1 = CityData.x(ct[k + 2]); val z0 = CityData.z(ct[k + 3]); val z1 = CityData.z(ct[k + 1])
            keepRect(x0 - 2f, x1 + 2f, z0 - 2f, z1 + 2f)
            var zz = z0 + 2f; var r = 0
            while (zz < z1 - 1.5f) {
                var xx = x0 + 3.5f; var c = 0
                while (xx < x1 - 3f) { if (hsh(r, c, 21 + k) < 0.85f) containerX(xx, zz, if (hsh(r, c, 22 + k) < 0.35f) 2 else 1); xx += 6.8f; c++ }
                zz += 5f; r++
            }
            k += 4
        }
        val cr = CityData.CRANES
        k = 0
        while (k + 1 < cr.size) { craneS(CityData.x(cr[k]), CityData.z(cr[k + 1])); k += 2 }
        val sh = CityData.SHIPS
        k = 0
        while (k + 4 < sh.size) { boxes.add(Box(CityData.x(sh[k]), CityData.x(sh[k + 2]), CityData.z(sh[k + 3]), CityData.z(sh[k + 1]), sh[k + 4], 0f, 10, auto = false)); k += 5 }

        // ruas e avenidas: faixas livres de prédios, com postes de luz
        val lamps = ArrayList<FloatArray>()
        for (r in CityData.ROADS) {
            val hw = r[0] * CityData.S / 2f + 2f
            var q = 1; var acc = 0f
            while (q + 3 < r.size) {
                val ax = CityData.x(r[q]); val az = CityData.z(r[q + 1]); val bx = CityData.x(r[q + 2]); val bz = CityData.z(r[q + 3])
                val len = hypot(bx - ax, bz - az); val n = max(1, (len / 3f).toInt())
                for (s in 0..n) {
                    val px = ax + (bx - ax) * s / n; val pz = az + (bz - az) * s / n
                    keepRect(px - hw, px + hw, pz - hw, pz + hw)
                    acc += len / n
                    if (acc > 28f) { acc = 0f; lamps.add(floatArrayOf(px + hw - 1.5f, pz)) }
                }
                q += 2
            }
        }
        spots.add(0, Spot("PRAÇA CENTRAL", "analógico até o fim: correr  •  PULAR perto de um obstáculo", CityData.x(512f), 0f, CityData.z(497f)))
        for (b in boxes) if (b.style != 11 && b.style != 14) keepRect(b.x0 - 3f, b.x1 + 3f, b.z0 - 3f, b.z1 + 3f)

        // quarteirões: grade de 2 m com o que já está ocupado; cada lote cresce no que sobra, deixando becos
        val cs = 2f; val gx0 = -330f; val gz0 = -330f
        val nxc = 330; val nzc = 330
        val occ = BooleanArray(nxc * nzc)
        fun mark(x0: Float, x1: Float, z0: Float, z1: Float) {
            for (jj in max(0, ((z0 - gz0) / cs).toInt())..min(nzc - 1, ((z1 - gz0) / cs).toInt())) for (ii in max(0, ((x0 - gx0) / cs).toInt())..min(nxc - 1, ((x1 - gx0) / cs).toInt())) occ[jj * nxc + ii] = true
        }
        fun free(x0: Float, x1: Float, z0: Float, z1: Float): Boolean {
            if (x0 < gx0 || z0 < gz0 || x1 > gx0 + nxc * cs || z1 > gz0 + nzc * cs) return false
            for (jj in ((z0 - gz0) / cs).toInt()..((z1 - gz0) / cs).toInt()) for (ii in ((x0 - gx0) / cs).toInt()..((x1 - gx0) / cs).toInt()) if (occ[jj * nxc + ii]) return false
            return true
        }
        for (kr in keep) mark(kr[0], kr[1], kr[2], kr[3])
        for (jj in 0 until nzc) for (ii in 0 until nxc) if (water.near(gx0 + ii * cs + 1f, gz0 + jj * cs + 1f, 3f)) occ[jj * nxc + ii] = true
        /** enche um polígono da foto de lotes: tamanho [wMin]+[wVar], becos [alMin]+[alVar], altura dada por [hf] (x, z, sorteio 0..1) */
        fun fill(poly: FloatArray, wMin: Float, wVar: Float, alMin: Float, alVar: Float, hf: (Float, Float, Float) -> Float) {
            var minX = 1e9f; var maxX = -1e9f; var minZ = 1e9f; var maxZ = -1e9f
            var q = 0
            while (q + 1 < poly.size) { val px = CityData.x(poly[q]); val pz = CityData.z(poly[q + 1]); minX = min(minX, px); maxX = max(maxX, px); minZ = min(minZ, pz); maxZ = max(maxZ, pz); q += 2 }
            val j0 = max(0, ((minZ - gz0) / cs).toInt() / 2 * 2); val j1 = min(nzc, ((maxZ - gz0) / cs).toInt())
            val i0 = max(0, ((minX - gx0) / cs).toInt() / 2 * 2); val i1 = min(nxc, ((maxX - gx0) / cs).toInt())
            var jj = j0
            while (jj < j1) {
                var ii = i0
                while (ii < i1) {
                    val x0 = gx0 + ii * cs; val z0 = gz0 + jj * cs
                    if (!occ[jj * nxc + ii] && CityData.inPoly(poly, x0 + wMin / 2f, z0 + wMin / 2f)) {
                        var w = wMin + wVar * hsh(ii, jj, 1); var d = wMin + wVar * hsh(ii, jj, 2)
                        var tries = 0
                        while (tries < 6 && !free(x0, x0 + w, z0, z0 + d)) { w *= 0.85f; d *= 0.85f; tries++ }
                        if (tries < 6 && w >= min(8f, wMin)) {
                            val alley = alMin + alVar * hsh(ii, jj, 3)
                            mark(x0 - alley, x0 + w + alley, z0 - alley, z0 + d + alley)
                            val mx = x0 + w / 2f; val mz = z0 + d / 2f
                            if (hsh(ii, jj, 5) < 0.05f && w < 14f) {
                                // letreiro luminoso em pé
                                boxes.add(Box(mx - 0.15f, mx + 0.15f, z0 + 2f, z0 + 2.3f, 7.2f, 0f, 1, auto = false, solid = false).also { it.see = true; it.win = true })
                                boxes.add(Box(mx - 0.25f, mx + 0.25f, z0, z0 + 4.6f, 12.5f, 7.2f, 11, auto = false, solid = false).also { it.see = true; it.win = true })
                            } else tower(x0, x0 + w, z0, z0 + d, hf(mx, mz, hsh(ii, jj, 6)).coerceAtMost(125f))
                        }
                    }
                    ii += 2
                }
                jj += 2
            }
        }
        // favela a leste: lotes pequenos e apertados, becos estreitos, tudo mais baixo
        fill(CityData.EAST, 7f, 7f, 2.5f, 1.5f) { _, _, s -> 8f + 26f * s.pow(1.2f) }
        fill(CityData.EAST, 5f, 3f, 2f, 1f) { _, _, s -> 6f + 16f * s }
        // Downtown: lotes maiores e mais altos
        for (dt in CityData.DOWNTOWN) {
            fill(dt, 11f, 9f, 4f, 2f) { _, _, s -> 35f + 40f * s.pow(1.4f) }
            fill(dt, 6f, 5f, 2.5f, 1.5f) { _, _, s -> 22f + 30f * s }
        }
        // vida de rua: carros junto dos prédios e postes de luz nas ruas
        for (n in 0 until 120) {
            val px = -300f + 600f * hsh(n, 1, 41); val pz = -300f + 600f * hsh(n, 2, 41)
            val along = hsh(n, 3, 41) < 0.5f
            val hw = if (along) 1.2f else 2.4f; val hd = if (along) 2.4f else 1.2f
            if (water.near(px, pz, 4f)) continue
            if (boxes.any { it.style != 10 && it.style != 12 && px + hw > it.x0 - 0.5f && px - hw < it.x1 + 0.5f && pz + hd > it.z0 - 0.5f && pz - hd < it.z1 + 0.5f }) continue
            if (boxes.any { it.style == 10 && px + hw + 0.4f > it.x0 - 1.8f && px - hw - 0.4f < it.x1 + 1.8f && pz + hd + 0.4f > it.z0 - 1.8f && pz - hd - 0.4f < it.z1 + 1.8f && !(px + hw > it.x0 && px - hw < it.x1 && pz + hd > it.z0 && pz - hd < it.z1) }) car(px, pz, along)
        }
        for (l in lamps) if (!water.near(l[0], l[1], 3f)) lamp(l[0], l[1])
    }

    init {
        if (map == 2 && level != null) buildCustom(level) else if (map == 1) buildRoofs() else if (city) buildCity() else {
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
