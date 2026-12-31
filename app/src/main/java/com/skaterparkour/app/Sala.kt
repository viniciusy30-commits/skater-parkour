package com.skaterparkour.app

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.opengl.GLES30.*
import android.opengl.Matrix
import android.view.MotionEvent
import android.view.View
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.util.concurrent.ConcurrentLinkedQueue
import kotlin.math.*

object Partida { val g = XadrezMotor(); var contraPc = true }

private const val CASA = 0.085f
private const val TAMPO = Casa.BASE + 0.74f   // a casa fica no alto do reino (BASE)
private const val CADEIRA = 0.68f
// jogo da velha desenhado no chão da sala
private const val VX = -6.2f
private const val VZ = 0.5f
private const val VC = 1.3f
// Coordenadas locais dos jogos (x,z) -> mundo: a casa gira 90° e fica em (-17.5,-4).
private fun mundoX(x: Float, z: Float) = -16.5f - z
private fun mundoZ(x: Float, z: Float) = x - 2f
private fun localX(x: Float, z: Float) = z + 2f
private fun localZ(x: Float, z: Float) = -16.5f - x
private fun mundoP(x: Float, z: Float) = floatArrayOf(mundoX(x, z), mundoZ(x, z))
private fun yawMundo(yaw: Float) = yaw - PI.toFloat() / 2f
private val LINHAS = arrayOf(intArrayOf(0, 1, 2), intArrayOf(3, 4, 5), intArrayOf(6, 7, 8), intArrayOf(0, 3, 6), intArrayOf(1, 4, 7), intArrayOf(2, 5, 8), intArrayOf(0, 4, 8), intArrayOf(2, 4, 6))
private fun vencedor(t: IntArray): IntArray? { for (l in LINHAS) if (t[l[0]] != 0 && t[l[0]] == t[l[1]] && t[l[1]] == t[l[2]]) return l; return null }

private fun casaX(q: Int) = ((q and 7) - 3.5f) * CASA
private fun casaZ(q: Int) = ((q shr 3) - 3.5f) * CASA

/** Malha simples: posição, normal, cor, brilho (10 floats por vértice). */
class Malha {
    private var a = FloatArray(1 shl 16)
    var n = 0; private set
    private fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, c: Int, e: Float) {
        if (n + 10 > a.size) a = a.copyOf(a.size * 2)
        for (f in floatArrayOf(x, y, z, nx, ny, nz, (c shr 16 and 255) / 255f, (c shr 8 and 255) / 255f, (c and 255) / 255f, e)) a[n++] = f
    }
    fun tri(p: FloatArray, c: Int, e: Float = 0f) {
        val ux = p[3] - p[0]; val uy = p[4] - p[1]; val uz = p[5] - p[2]
        val wx = p[6] - p[0]; val wy = p[7] - p[1]; val wz = p[8] - p[2]
        val nx = uy * wz - uz * wy; val ny = uz * wx - ux * wz; val nz = ux * wy - uy * wx
        val l = max(1e-6f, sqrt(nx * nx + ny * ny + nz * nz))
        for (i in 0..2) v(p[i * 3], p[i * 3 + 1], p[i * 3 + 2], nx / l, ny / l, nz / l, c, e)
    }
    fun quad(p: FloatArray, c: Int, e: Float = 0f) {
        tri(p.copyOfRange(0, 9), c, e)
        tri(floatArrayOf(p[0], p[1], p[2], p[6], p[7], p[8], p[9], p[10], p[11]), c, e)
    }
    fun caixa(x: Float, y: Float, z: Float, sx: Float, sy: Float, sz: Float, c: Int, e: Float = 0f) {
        val a0 = x - sx / 2; val a1 = x + sx / 2; val b0 = y - sy / 2; val b1 = y + sy / 2; val c0 = z - sz / 2; val c1 = z + sz / 2
        quad(floatArrayOf(a0, b0, c1, a1, b0, c1, a1, b1, c1, a0, b1, c1), c, e)
        quad(floatArrayOf(a1, b0, c0, a0, b0, c0, a0, b1, c0, a1, b1, c0), c, e)
        quad(floatArrayOf(a1, b0, c1, a1, b0, c0, a1, b1, c0, a1, b1, c1), c, e)
        quad(floatArrayOf(a0, b0, c0, a0, b0, c1, a0, b1, c1, a0, b1, c0), c, e)
        quad(floatArrayOf(a0, b1, c1, a1, b1, c1, a1, b1, c0, a0, b1, c0), c, e)
        quad(floatArrayOf(a0, b0, c0, a1, b0, c0, a1, b0, c1, a0, b0, c1), c, e)
    }
    /** caixa girada em torno do eixo vertical */
    fun caixaRot(x: Float, y: Float, z: Float, sx: Float, sy: Float, sz: Float, ang: Float, c: Int, e: Float = 0f) {
        val co = cos(ang); val si = sin(ang)
        val hx = sx / 2; val hz = sz / 2; val y0 = y - sy / 2; val y1 = y + sy / 2
        val ax = floatArrayOf(-hx, hx, hx, -hx); val az = floatArrayOf(-hz, -hz, hz, hz)
        fun wx(i: Int) = x + ax[i] * co - az[i] * si
        fun wz(i: Int) = z + ax[i] * si + az[i] * co
        quad(floatArrayOf(wx(0), y1, wz(0), wx(1), y1, wz(1), wx(2), y1, wz(2), wx(3), y1, wz(3)), c, e)
        for (i in 0..3) { val k = (i + 1) % 4
            quad(floatArrayOf(wx(i), y0, wz(i), wx(k), y0, wz(k), wx(k), y1, wz(k), wx(i), y1, wz(i)), c, e) }
    }
    /** sólido de revolução: perfil em pares (raio, altura), de baixo para cima */
    fun torno(x: Float, y: Float, z: Float, p: FloatArray, esc: Float, c: Int, e: Float = 0f, seg: Int = 20) {
        for (i in 0 until p.size / 2 - 1) {
            val r0 = p[i * 2] * esc; val y0 = y + p[i * 2 + 1] * esc
            val r1 = p[i * 2 + 2] * esc; val y1 = y + p[i * 2 + 3] * esc
            for (s in 0 until seg) {
                val t = s * 2f * PI.toFloat() / seg; val u = (s + 1) * 2f * PI.toFloat() / seg
                quad(floatArrayOf(x + r0 * cos(t), y0, z - r0 * sin(t), x + r0 * cos(u), y0, z - r0 * sin(u),
                    x + r1 * cos(u), y1, z - r1 * sin(u), x + r1 * cos(t), y1, z - r1 * sin(t)), c, e)
            }
        }
    }
    fun bola(x: Float, y: Float, z: Float, r: Float, c: Int, e: Float = 0f) {
        val p = FloatArray(18)
        for (i in 0..8) { val a = (i / 8f - 0.5f) * PI.toFloat(); p[i * 2] = cos(a); p[i * 2 + 1] = sin(a) }
        torno(x, y, z, p, r, c, e, 12)
    }
    /** Aplica a rotação/translação da casa aos vértices e normais do mobiliário dinâmico. */
    fun levarParaCasa() {
        var i = 0
        while (i < n) {
            val x = a[i]; val z = a[i + 2]
            val nx = a[i + 3]; val nz = a[i + 5]
            a[i] = -16.5f - z; a[i + 2] = x - 2f
            a[i + 3] = -nz; a[i + 5] = nx
            i += 10
        }
    }
    fun limpar() { n = 0 }
    /** copia para um buffer já existente quando couber (evita alocar memória nativa a cada quadro da animação) */
    fun preencher(b: FloatBuffer?): FloatBuffer {
        val r = if (b != null && b.capacity() >= n) b else ByteBuffer.allocateDirect((n * 5 / 4 + 16) * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
        r.clear(); r.put(a, 0, n); r.position(0); return r
    }
    fun buffer(): FloatBuffer = ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer().apply { put(a, 0, n); position(0) }
}

/** um movimento de mão: leva a peça de (ax,az) até (bx,bz) */
class Lance(val peca: Int, val casa: Int, val ax: Float, val az: Float, val bx: Float, val bz: Float)

/** A sala branca dentro do jogo: andar, sentar à mesa e jogar. Tudo roda na thread do GL. */
class SalaJogo(private val g: Game, val ilhaCasaRedonda: Boolean = false) {
    /** brilho (0..1) dos portais de chão durante o teletransporte */
    val tpPulso: Float get() = g.tpPulso
    enum class Fase { ANDANDO, INDO, SENTANDO, SENTADO, LEVANTANDO }
    @Volatile var fase = Fase.ANDANDO
    @Volatile var perto = false
    /** ao lado do telescópio do observatório (botão "Usar telescópio") e olhando por ele */
    @Volatile var pertoTel = false
    @Volatile var noTelescopio = false
    fun entrarTelescopio() { if (fase == Fase.ANDANDO && pertoTel) { Telescopio.entrar(); noTelescopio = true } }
    fun sairTelescopio() { noTelescopio = false; Telescopio.segurando = 0 }
    val torre = TorreGalaxia()
    /** os dois unicórnios do santuário (só no mapa MINHA CASA) */
    val unicornios = Unicornios()
    val montaria = Montaria(g, unicornios)
    private val galaxiaY get() = g.P.f.y - 3.2f
    fun chaoGalaxia() = galaxiaY
    val centroX get() = g.P.f.x
    val centroZ get() = g.P.f.z
    /** porta da biblioteca ao alcance do botão (índice) ou -1 */
    @Volatile var pertoPorta = -1
    fun alternarPorta() { val k = pertoPorta; if (k >= 0) Portas.alternar(k) }
    @Volatile var status = ""
    val cmds = ConcurrentLinkedQueue<() -> Unit>()
    private val m = Partida.g
    private var outro: Fighter? = null
    val adversario get() = if (ilhaCasaRedonda) null else outro
    private var k = 0f
    private var ix = 0f; private var iz = 0f
    var sel = -1; private set
    private val fila = ArrayList<Lance>()
    private var lanceT = 0f
    private var pendente = -1
    private var pensando = false
    private var geracao = 0
    /** muda sempre que a malha parada precisa ser refeita */
    var versao = 0; private set
    val invVP = FloatArray(16)
    private val camDe = FloatArray(6)

    val lanceAtual: Lance? get() = fila.firstOrNull()
    private val ocultas = HashSet<Int>()
    private var quemMove = 1
    val escondidas: Set<Int> get() = ocultas
    val sentado get() = fase != Fase.ANDANDO

    /** posição da peça em movimento (a mão segue a mesma curva) */
    fun posPeca(o: FloatArray) {
        val l = fila.firstOrNull() ?: return
        val s = suave(((lanceT - 0.45f) / 0.65f).coerceIn(0f, 1f))
        val x = l.ax + (l.bx - l.ax) * s; val z = l.az + (l.bz - l.az) * s
        o[0] = mundoX(x, z); o[1] = TAMPO + sin(s * PI.toFloat()) * 0.14f; o[2] = mundoZ(x, z)
    }

    private fun suave(x: Float) = x * x * (3 - 2 * x)

    fun sentar() {
        if (fase != Fase.ANDANDO || !perto) return
        ix = localX(g.P.f.x, g.P.f.z); iz = localZ(g.P.f.x, g.P.f.z); k = 0f; fase = Fase.INDO
        val f = g.P.f
        f.play(if (f.has("GS_Walk_Loop_F")) "GS_Walk_Loop_F" else "GS_Stand_Idle_Loop", 0.2f, loop = true)
        f.lockXZ = true
    }

    fun levantar() { if (fase == Fase.SENTADO) { fase = Fase.LEVANTANDO; k = 1f; sel = -1; versao++ } }
    fun novo() { geracao++; pensando = false; fila.clear(); ocultas.clear(); pendente = -1; sel = -1; m.reiniciar(); versao++ }
    fun desfazer() {
        geracao++; pensando = false; fila.clear(); ocultas.clear(); pendente = -1; sel = -1
        if (m.historico() > 0) m.desfazer()
        if (Partida.contraPc && m.lado == -1 && m.historico() > 0) m.desfazer()
        versao++
    }
    fun modo() { Partida.contraPc = !Partida.contraPc; geracao++; pensando = false }

    @Volatile var canteiro = -1
    fun plantar(t: Int) { Horta.plantar(canteiro, t) }
    fun colher() { Horta.colher(canteiro) }
    /** ponto que a câmera precisa enxergar: as paredes na frente dele abrem um buraco */
    fun foco(o: FloatArray): Boolean { o[0] = g.P.f.x; o[1] = g.P.f.y + 1f; o[2] = g.P.f.z; return fase == Fase.ANDANDO && velhaK <= 0f }

    // ---------- jogo da velha: a câmera sobe e você anda de verdade até o quadrado ----------
    @Volatile var velha = false
    @Volatile var pertoVelha = false
    @Volatile var velhaK = 0f
    val tab = IntArray(9)            // 1 = você (X), -1 = computador (O)
    @Volatile var fimVelha = 0       // 0 jogando, 1 você ganhou, -1 computador ganhou, 2 empate
    @Volatile var linhaVelha = IntArray(0)
    var celula = -1; private set
    private var pcPensa = -1f
    private var pcComeca = false

    private fun celulaDe(x: Float, z: Float): Int {
        val lx = localX(x, z); val lz = localZ(x, z)
        val c = floor((lx - VX) / VC + 1.5f).toInt(); val r = floor((lz - VZ) / VC + 1.5f).toInt()
        return if (c in 0..2 && r in 0..2) r * 3 + c else -1
    }
    fun entrarVelha() { if (fase != Fase.ANDANDO || !pertoVelha || velha) return; velha = true; novaVelha(false) }
    fun sairVelha() { velha = false; celula = -1; versao++ }
    fun novaVelha(alterna: Boolean = true) {
        if (alterna) pcComeca = !pcComeca
        tab.fill(0); fimVelha = 0; linhaVelha = IntArray(0); pcPensa = if (pcComeca) 0.7f else -1f; versao++
    }
    fun marcar() {
        if (!velha || fimVelha != 0 || pcPensa >= 0f) return
        val c = celula; if (c < 0 || tab[c] != 0) return
        tab[c] = 1; avaliarVelha(); if (fimVelha == 0) pcPensa = 0.7f
        versao++
    }
    private fun avaliarVelha() {
        val l = vencedor(tab)
        if (l != null) { linhaVelha = l; fimVelha = tab[l[0]] } else if (tab.all { it != 0 }) fimVelha = 2
    }
    private fun minimax(t: IntArray, vez: Int): Int {
        val l = vencedor(t); if (l != null) return if (t[l[0]] == -1) 1 else -1
        if (t.all { it != 0 }) return 0
        var melhor = if (vez == -1) -2 else 2
        for (i in 0..8) if (t[i] == 0) {
            t[i] = vez; val s = minimax(t, -vez); t[i] = 0
            melhor = if (vez == -1) max(melhor, s) else min(melhor, s)
        }
        return melhor
    }
    private fun jogaPc() {
        val livres = (0..8).filter { tab[it] == 0 }; if (livres.isEmpty()) return
        val escolha = when {
            livres.size == 9 -> listOf(0, 2, 4, 6, 8).random()
            kotlin.random.Random.nextFloat() < 0.2f -> livres.random()   // às vezes erra, para dar para ganhar
            else -> {
                val pont = livres.map { i -> tab[i] = -1; val s = minimax(tab, 1); tab[i] = 0; i to s }
                val top = pont.maxOf { it.second }
                pont.filter { it.second == top }.map { it.first }.random()
            }
        }
        tab[escolha] = -1; avaliarVelha(); versao++
    }
    private fun velhaTick(dt: Float) {
        val f = g.P.f
        velhaK = if (velha) min(1f, velhaK + dt / 0.9f) else max(0f, velhaK - dt / 0.7f)
        val nc = if (velha) celulaDe(f.x, f.z) else -1
        if (nc != celula) { celula = nc; versao++ }
        if (!velha) return
        // O vaso de chão em (-9.55, 1.6) tem colisão no retângulo oeste;
        // mantenha a arena fora dele (Casa.prender não roda enquanto o jogo está ativo).
        val lx = localX(f.x, f.z).coerceIn(VX - 2.6f, VX + 3.4f)
        val lz = localZ(f.x, f.z).coerceIn(VZ - 3.2f, VZ + 3.2f)
        f.x = mundoX(lx, lz); f.z = mundoZ(lx, lz)
        if (pcPensa >= 0f) { pcPensa -= dt; if (pcPensa < 0f) { pcPensa = -1f; if (fimVelha == 0) jogaPc() } }
        status = when {
            fimVelha == 1 -> "Você ganhou!"; fimVelha == -1 -> "O computador ganhou"; fimVelha == 2 -> "Empate"
            pcPensa >= 0f -> "Computador pensando…"; else -> "Sua vez (X)"
        }
    }

    /** toque em coordenadas normalizadas (-1..1): acha a casa no plano do tabuleiro */
    fun tocar(nx: Float, ny: Float) {
        if (fase != Fase.SENTADO || fila.isNotEmpty() || m.estado() != 0 || (Partida.contraPc && m.lado == -1)) return
        val a = FloatArray(4); val b = FloatArray(4)
        Matrix.multiplyMV(a, 0, invVP, 0, floatArrayOf(nx, ny, -1f, 1f), 0)
        Matrix.multiplyMV(b, 0, invVP, 0, floatArrayOf(nx, ny, 1f, 1f), 0)
        for (i in 0..2) { a[i] /= a[3]; b[i] /= b[3] }
        val t = (TAMPO + 0.02f - a[1]) / (b[1] - a[1])
        val wx = a[0] + (b[0] - a[0]) * t; val wz = a[2] + (b[2] - a[2]) * t
        val col = floor(localX(wx, wz) / CASA + 4f).toInt()
        val lin = floor(localZ(wx, wz) / CASA + 4f).toInt()
        if (col !in 0..7 || lin !in 0..7) return
        val q = lin * 8 + col
        val lance = m.legais().filter { XadrezMotor.de(it) == sel && XadrezMotor.para(it) == q }.maxByOrNull { XadrezMotor.promo(it) }
        if (lance != null) animar(lance) else sel = if (m.b[q] * m.lado > 0) q else -1
        versao++
    }

    private fun animar(mv: Int) {
        val de = XadrezMotor.de(mv); val para = XadrezMotor.para(mv); val fl = XadrezMotor.flag(mv)
        val cap = if (fl == 2) para + 8 * m.lado else para
        fila.clear()
        if (m.b[cap] != 0) {   // primeiro a mão tira a peça capturada para a borda
            val lado = if (m.lado == 1) 1f else -1f
            fila.add(Lance(m.b[cap], cap, casaX(cap), casaZ(cap), lado * 0.41f, casaZ(cap)))
        }
        fila.add(Lance(m.b[de], de, casaX(de), casaZ(de), casaX(para), casaZ(para)))
        if (fl == 3) {
            val torre = if (para > de) de + 3 else de - 4
            val dest = if (para > de) de + 1 else de - 1
            fila.add(Lance(m.b[torre], torre, casaX(torre), casaZ(torre), casaX(dest), casaZ(dest)))
        }
        ocultas.clear(); for (l in fila) ocultas.add(l.casa)
        quemMove = m.lado
        pendente = mv; lanceT = 0f; sel = -1
    }

    /** onde está quem pode assustar os peixes (nadando ou voando rente à água); null se ninguém */
    fun assustaPeixes(out: FloatArray): FloatArray? {
        val f = g.P.f
        if (f.y > 0.4f) return null
        out[0] = f.x; out[1] = f.y; out[2] = f.z
        return out
    }

    /** o personagem está com os pés dentro da água? devolve a posição em out */
    fun naAgua(out: FloatArray): Boolean {
        val f = g.P.f
        if (f.x > 2f || f.y > Casa.AGUA - 0.03f || g.inWater) return false
        out[0] = f.x; out[1] = f.y; out[2] = f.z
        return true
    }

    fun tick(dt: Float) {
        while (true) { val c = cmds.poll() ?: break; c() }
        Portas.tick(dt)
        val f = g.P.f
        val o = outro ?: Fighter(Skel(f.skel.md, f.skel.anims), false).also {
            outro = it; it.play("GS_Stand_Idle_Loop", 0f, loop = true); it.lockXZ = true
            it.x = mundoX(0f, -CADEIRA); it.y = Casa.BASE; it.z = mundoZ(0f, -CADEIRA); it.yaw = yawMundo(0f)
            it.ajuste = { sk -> posar(it, sk, 1f, m.lado == -1) }
        }
        o.update(dt); o.pose()
        if (!ilhaCasaRedonda) unicornios.tick(dt, f.x, f.y, f.z)
        if (!ilhaCasaRedonda && fase == Fase.ANDANDO && !velha) montaria.tick(dt, f.y)
        when (fase) {
            Fase.ANDANDO -> if (ilhaCasaRedonda) {   // Ilha do Mar: sem mesa, portas, horta ou torre
                perto = false; pertoVelha = false; pertoPorta = -1; pertoTel = false; torre.perto = false; canteiro = -1; status = ""
                Casa.prender(f)
            } else if (montaria.ativo) {
                perto = false; pertoVelha = false; pertoPorta = -1; pertoTel = false; torre.perto = false; canteiro = -1; status = ""
            } else {
                // não atravessa a mesa nem as cadeiras, e não some no vazio
                val lx = localX(f.x, f.z); val lz = localZ(f.x, f.z)
                val ex = lx / 0.75f; val ez = lz / 1.15f; val d = hypot(ex, ez)
                if (d < 1f && d > 0.001f && f.y < Casa.BASE + 0.7f) { f.x = mundoX(lx / d, lz / d); f.z = mundoZ(lx / d, lz / d) }
                Casa.prender(f)
                if (!ilhaCasaRedonda) unicornios.empurrar(f)
                canteiro = if (velha) -1 else Horta.perto(f.x, f.z)
                val px = localX(f.x, f.z); val pz = localZ(f.x, f.z)
                perto = !velha && hypot(px, pz) < 2.2f
                pertoVelha = !velha && velhaK <= 0f && hypot(px - VX, pz - VZ) < 3.6f
                pertoPorta = if (velha) -1 else Portas.perto(f.x, f.y, f.z)
                status = ""
                // o deque do observatório fica a 33 de altura, em volta de (44, 17)
                pertoTel = !velha && !ilhaCasaRedonda && f.y > 32.4f && f.y < 34.5f && hypot(f.x - 44f, f.z - 17f) < 5.5f &&
                    (g.P.st == St.LOCO || g.P.st == St.CROUCH)
                if (noTelescopio) Telescopio.tick(dt)
                torre.perto = !velha && !ilhaCasaRedonda && torre.detectar(f.x, f.y, f.z) && (g.P.st == St.LOCO || g.P.st == St.CROUCH)
                torre.tick(dt)
            }
            Fase.INDO -> {   // anda até a frente da cadeira, contornando a mesa
                pertoPorta = -1
                k = min(1f, k + dt / 0.9f)
                val s = suave(k)
                var lx = ix * (1 - s); val lz = iz * (1 - s) + CADEIRA * s
                if (iz < 0.4f) lx += sin(s * PI.toFloat()) * (if (ix < 0) -0.9f else 0.9f)
                f.x = mundoX(lx, lz); f.z = mundoZ(lx, lz)
                f.y = Casa.BASE; f.yaw += M.angDiff(yawMundo(PI.toFloat()), f.yaw) * min(1f, dt * 9f)
                if (k >= 1f) { k = 0f; fase = Fase.SENTANDO; f.play("GS_Stand_Idle_Loop", 0.25f, loop = true); f.ajuste = { sk -> posar(f, sk, suave(k), m.lado == 1) } }
            }
            Fase.SENTANDO -> { k = min(1f, k + dt / 1.0f); if (k >= 1f) fase = Fase.SENTADO }
            Fase.SENTADO -> jogo(dt)
            Fase.LEVANTANDO -> { k = max(0f, k - dt / 0.8f); if (k <= 0f) { fase = Fase.ANDANDO; f.ajuste = null; f.lockXZ = false; f.x = mundoX(0.75f, 1.15f); f.z = mundoZ(0.75f, 1.15f) } }
        }
        velhaTick(dt)
        if (sentado) { f.y = Casa.BASE; f.vx = 0f; f.vz = 0f; f.vy = 0f; if (fase != Fase.INDO) { f.x = mundoX(0f, CADEIRA); f.z = mundoZ(0f, CADEIRA); f.yaw = yawMundo(PI.toFloat()) } }
    }

    private fun jogo(dt: Float) {
        if (fila.isNotEmpty()) {
            val antes = lanceT
            lanceT += dt
            if (antes < 1.1f && lanceT >= 1.1f) versao++
            if (lanceT >= 1.45f) {
                // a captura fica fora do tabuleiro; as demais aparecem no destino quando o lance entra no motor
                fila.removeAt(0); lanceT = 0f
                if (fila.isEmpty() && pendente >= 0) { m.fazer(pendente); pendente = -1; ocultas.clear() }
                versao++
            }
        } else if (Partida.contraPc && m.lado == -1 && !pensando && m.estado() == 0) {
            pensando = true
            val gen = geracao
            val copia = m.copiar()
            Thread {
                val mv = XadrezIA(copia).pensar(5, 1500)
                cmds.add { if (gen == geracao) { pensando = false; if (mv >= 0 && fase == Fase.SENTADO) animar(mv); versao++ } }
            }.start()
        }
        val vez = if (m.lado == 1) "brancas" else "pretas"
        status = when (m.estado()) {
            1 -> "Xeque-mate!"; 2 -> "Empate (afogamento)"; 3 -> "Empate (50 lances)"; 4 -> "Empate (sem material)"
            else -> if (pensando) "Pensando…" else if (m.emXeque()) "Xeque nas $vez!" else "Vez das $vez"
        }
    }

    /** pose sentada por cima da animação parada: quadril na cadeira, pés no chão, mãos na mesa ou na peça */
    private fun posar(f: Fighter, sk: Skel, w: Float, minhaVez: Boolean) {
        val md = sk.md
        val c = cos(f.yaw); val s = sin(f.yaw)
        val p = FloatArray(3)
        fun alvo(wx: Float, wy: Float, wz: Float): FloatArray {
            val dx = wx - f.x; val dz = wz - f.z
            return floatArrayOf(c * dx - s * dz, wy - f.y, s * dx + c * dz)
        }
        fun alvoLocal(x: Float, y: Float, z: Float) = alvo(mundoX(x, z), y, mundoZ(x, z))
        val playerZ = localZ(f.x, f.z)
        val frente = if (playerZ > 0) -1f else 1f
        sk.local(md.node("Hips"), p)
        sk.shift(-p[0] * w, (0.56f - p[1]) * w, (-0.02f - p[2]) * w)
        // a mão ativa é a do lado de quem está jogando
        val l = fila.firstOrNull()
        val ativa = l != null && (quemMove == 1) == (playerZ > 0)
        val mao = FloatArray(3)
        var peso = 0f
        if (ativa) {
            posPeca(mao)
            peso = if (lanceT < 0.45f) suave(lanceT / 0.45f) else if (lanceT < 1.15f) 1f else suave(((1.45f - lanceT) / 0.3f).coerceIn(0f, 1f))
        }
        // inclina o tronco para alcançar as casas mais distantes
        val dist = if (ativa) ((localZ(mao[0], mao[2]) - playerZ) * frente).coerceIn(0.3f, 1f) else 0.3f
        val coluna = md.node("Spine")
        if (coluna >= 0) { sk.local(coluna, p); sk.rotate(coluna, p.copyOf(), 1f, 0f, 0f, (0.14f + (dist - 0.3f) * 0.75f * peso) * w) }
        for ((lado, sx) in listOf("Left" to 1f, "Right" to -1f)) {
            val pe = floatArrayOf(sx * 0.14f, 0.09f, 0.42f)
            sk.reach(md.node(lado + "UpLeg"), md.node(lado + "Leg"), md.node(lado + "Foot"), pe[0], pe[1], pe[2], w)
            // descanso: mãos na beirada da mesa
            val playerX = localX(f.x, f.z)
            var t = alvoLocal(playerX + sx * 0.2f, TAMPO + 0.04f, playerZ + frente * 0.3f)
            if (lado == "Right" && ativa) {
                val a = alvo(mao[0], mao[1] + 0.1f, mao[2])
                t = FloatArray(3) { t[it] + (a[it] - t[it]) * peso }
            }
            sk.reach(md.node(lado + "Arm"), md.node(lado + "ForeArm"), md.node(lado + "Hand"), t[0], t[1], t[2], w)
        }
    }

    private var camIn = 0f; private var camK = 1f; private var camT0 = 0L

    /**
     * câmera de terceira pessoa como a do GTA: dentro de casa fica curta e baixa, atrás do ombro, e as paredes não ficam
     * transparentes: se há parede, laje ou telhado no caminho, a câmera chega mais perto do personagem. Fora, usa a do jogo
     * (com a mesma proteção contra atravessar a casa).
     */
    private var montK = 0f; private var vooK = 0f
    private val tunP = FloatArray(3); private val tunD = FloatArray(3)
    private fun camCasa(cam: FloatArray) {
        val f = g.P.f
        val agora = System.nanoTime()
        val dt = if (camT0 == 0L) 0.016f else ((agora - camT0) / 1e9f).coerceIn(0.001f, 0.1f)
        camT0 = agora
        vooK += ((if (montaria.voando) 1f else 0f) - vooK) * min(1f, dt * 1.6f)
        val dentro = (Casa.dentro(f.x, f.z) && !montaria.voando && f.y > Casa.BASE - 2f && f.y < Casa.BASE + 5f) || Casa.naBiblioteca(f.x, f.y, f.z)
        camIn += ((if (dentro) 1f else 0f) - camIn) * min(1f, dt * 4f)
        // alvo: de fora o do jogo; dentro, a altura da cabeça
        val ox = cam[0] - cam[3]; val oy = cam[1] - cam[4]; val oz = cam[2] - cam[5]
        val tx = cam[3] + (f.x - cam[3]) * camIn
        val ty = cam[4] + (f.y + 1.5f - cam[4]) * camIn
        val tz = cam[5] + (f.z - cam[5]) * camIn
        // posição pedida: dentro, 3 m atrás e um pouco acima da cabeça (o arrastar do dedo sobe/desce um pouco)
        val yaw = atan2(ox, oz)
        montK += ((if (montaria.ativo) 1f else 0f) - montK) * min(1f, dt * 2.5f)
        val sobe = 0.7f + (g.camPitch - 0.24f).coerceIn(-0.2f, 0.7f) * 1.6f
        val ix = sin(yaw) * 3.0f; val iy = sobe; val iz = cos(yaw) * 3.0f
        val longe = 1f + .3f * montK + .65f * vooK      // voando a câmera abre, para as asas caberem
        var px = tx + ox * (longe + .22f * g.vooAberto) + (ix - ox) * camIn; var py = ty + oy * longe + .4f * montK + (iy - oy) * camIn; var pz = tz + oz * longe + (iz - oz) * camIn
        // nada de atravessar paredes, lajes, telhado ou escada
        val t = Casa.camLivre(tx, ty, tz, px, py, pz)
        if (t < camK) camK = t else camK += (t - camK) * min(1f, dt * 2.5f)
        val len = hypot(hypot(px - tx, py - ty), pz - tz)
        val minK = min(1f, 0.45f / max(len, 0.01f)); if (camK < minK) camK = minK
        px = tx + (px - tx) * camK; py = ty + (py - ty) * camK; pz = tz + (pz - tz) * camK
        // v39: no túnel a câmera fica dentro do arco, acompanhando o personagem. tunD = correção, que entra e sai suave
        tunP[0] = px; tunP[1] = py; tunP[2] = pz
        if (Casa.cameraTunel(f.x, f.y, f.z, tunP)) {
            // já no alto (em cima do chão da plataforma) não há transição: desce de uma vez
            val k = if (py > 6.5f) 1f else min(1f, dt * 12f)
            // apertada contra a lateral: gira devagar para o eixo do túnel, para não colar no personagem
            if (g.P.spd > 0.6f && hypot(tunP[0] - tx, tunP[2] - tz) < 2.2f)
                g.camYaw += M.angDiff(if (cos(g.camYaw) >= 0f) 0f else PI.toFloat(), g.camYaw) * min(1f, dt * 1.6f)
            tunD[0] += (tunP[0] - px - tunD[0]) * k; tunD[1] += (tunP[1] - py - tunD[1]) * k; tunD[2] += (tunP[2] - pz - tunD[2]) * k
        } else {
            val k = max(0f, 1f - dt * 6f)
            tunD[0] *= k; tunD[1] *= k; tunD[2] *= k
        }
        px += tunD[0]; py += tunD[1]; pz += tunD[2]
        cam[0] = px; cam[1] = py; cam[2] = pz; cam[3] = tx; cam[4] = ty; cam[5] = tz
    }

    /** câmera: a do jogo enquanto anda; sentado, sobe para ver o tabuleiro de cima */
    fun camera(cam: FloatArray) {
        if (noTelescopio) { Telescopio.camera(cam); g.fov = Telescopio.fov; return }
        if (torre.dentro) { torre.camera(cam, g.P.f.x, g.P.f.y, g.P.f.z); g.fov = 60f; return }
        if (fase == Fase.ANDANDO) {
            if (velhaK > 0f) {   // jogo da velha: a câmera afasta e sobe, olhando o tabuleiro de cima
                if (velhaK >= 1f) g.camYaw = 0f else g.camYaw += M.angDiff(0f, g.camYaw) * 0.15f
                val s = suave(velhaK)
                val origem = mundoP(VX, VZ); val camera = mundoP(VX, VZ + 3.2f)
                val alvo = floatArrayOf(camera[0], Casa.BASE + 10.5f, camera[1], origem[0], Casa.BASE, origem[1])
                for (i in 0..5) cam[i] += (alvo[i] - cam[i]) * s
            } else camCasa(cam)
            return
        }
        if (fase == Fase.INDO) { cam.copyInto(camDe); return }
        val s = suave(k)
        val posCam = mundoP(0f, 0.43f); val alvoTab = mundoP(0f, 0.02f)
        val cima = floatArrayOf(posCam[0], Casa.BASE + 1.78f, posCam[1], alvoTab[0], TAMPO, alvoTab[1])
        val de = if (fase == Fase.SENTADO) cima else camDe
        for (i in 0..5) cam[i] = de[i] + (cima[i] - de[i]) * s
    }
}

private val LUZES_GLSL: String = run {
    val l = CasaDados.LUZ; val sb = StringBuilder("luz+=vec3(.62,.40,.16)*(")
    var i = 0
    while (i < l.size) { if (i > 0) sb.append('+'); sb.append(String.format(java.util.Locale.US, "luzinha(vec3(%.2f,%.2f,%.2f))", l[i], l[i + 1], l[i + 2])); i += 3 }
    sb.append(");").toString()
}

private fun luzesFs(nl: Int): String {
    if (nl < 0) return LUZES_GLSL
    if (nl == 0) return ""
    val sb = StringBuilder("luz+=vec3(.62,.40,.16)*(")
    for (i in 0 until nl) { if (i > 0) sb.append('+'); sb.append("luzinha(uL[").append(i).append("])") }
    return sb.append(");").toString()
}

/** vertex shader do mapa da casa. anim = inclui o balanço de folhagem/capim/vagalumes/chamas/árvore/folhas
 *  (chunks sem esses vértices usam a variante sem animação, bem mais barata) */
private fun vsCasa(anim: Boolean): String =
            "uniform mat4 m;uniform vec3 desl;uniform float tv;uniform vec2 fl;uniform float flOn;attribute vec3 p,n;attribute vec4 c;varying vec3 P,N,T;varying vec4 C;" +
            "void main(){vec3 q=p+desl;T=q;float a=c.a;" +
            (if (anim) (
            // folhagem balança, ponta do capim balança mais, vagalumes flutuam
            "if(abs(a-.071)<.004){q.x+=.032*sin(tv*1.6+q.x*1.3+q.z*1.7+q.y*2.);q.z+=.024*cos(tv*1.3+q.x*1.9+q.z);}" +
            "else if(abs(a-.14)<.004){q.x+=.07*sin(tv*2.2+q.x*1.1+q.z*.9);q.z+=.05*sin(tv*1.7+q.z*1.4+q.x*.5);}" +
            "else if(abs(a-.91)<.004){q+=vec3(.22*sin(tv*.7+p.x*.9+p.z*.6),.2*sin(tv*1.1+p.x*.7+p.z*1.3),.22*cos(tv*.6+p.z*.8+p.x*.4));}" +
            // código de brilho .985 reservado às chamas: deformação contínua e barata por vértice
            "else if(abs(a-.985)<.003){float h=clamp((p.y-.45)/1.35,0.,1.);float f=tv*7.+p.x*13.+p.z*8.;q.x+=(.02+.055*h)*sin(f);q.y+=.018*sin(tv*11.+p.x*17.+p.z*9.)+.025*h*sin(tv*5.+p.x*7.);q.z+=.022*sin(tv*8.+p.x*9.+p.y*8.);}" +
            // capim mágico do santuário dos unicórnios (.651): ondula, mais na ponta; só naquela área
            "else if(abs(a-.651)<.002&&p.x<-6.&&p.z>30.&&p.y<2.){q.x+=.11*p.y*sin(tv*1.7+p.x*1.1+p.z*.9);q.z+=.08*p.y*sin(tv*1.3+p.z*1.4+p.x*.5);}" +
            // árvore mágica: copa ao vento (.0392) e folhas caindo (.0314)
            "if(abs(a-.0392)<.003){q.x+=.13*sin(tv*1.3+p.y*.6+p.z*.25);q.z+=.09*sin(tv*1.05+p.x*.3+p.y*.4);q.y+=.045*sin(tv*2.1+p.x*.8+p.z*.7);}" +
            "else if(abs(a-.0314)<.003){vec2 k=floor(p.xz*2.);float h=fract(sin(dot(k,vec2(12.9898,78.233)))*43758.5453);float f=fract(tv*(.07+.04*h)+h);" +
            "q.y-=f*(p.y-9.05);q.x+=.9*sin(f*9.+h*6.3)*f;q.z+=.7*cos(f*7.+h*6.3)*f;}"
            ) else "") +
            "if(flOn>.5)q.y+=(q.x<-23.8)?fl.x:fl.y;P=q;N=n;C=c;gl_Position=m*vec4(q,1.);}"

/** fragment shader do mapa da casa. nl < 0 = as 20 luzes fixas (legado); nl > 0 = só as nl luzes passadas em uL (as do chunk) */
private fun fsCasa(nl: Int, recorte: Boolean = true, vidro: Boolean = true): String =
            "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n" +
            "varying vec3 P,N,T;varying vec4 C;uniform vec3 olho,alvo;uniform float corta,sombra,esc,tf,modoVidro,alphaVidro,ilhaCircular;uniform sampler2D tg,tc,tp,tr;" +
            (if (nl > 0) "uniform vec3 uL[$nl];" else "") +
            "float luzinha(vec3 l){vec3 d=T-l;float d2=dot(d,d);if(d2>=25.)return 0.;float k=max(0.,1.-sqrt(d2)/5.);return k*k;}" +
            // ruído lido de uma textura 256x256 (1 leitura) em vez de calculado no pixel (4 hashes): mesmo desenho, muito mais barato
            "float vn(vec2 p){vec2 i=floor(p);vec2 f=fract(p);f=f*f*(3.-2.*f);return texture2D(tr,(i+f+.5)/256.).r;}" +
            "float campoCasa(vec2 q){vec2 u=abs((q-vec2(-1.,-4.))/vec2(32.,20.5));float r=pow(pow(u.x,2.3)+pow(u.y,2.3),.434782609);if(r<.91)return 1.;if(r>1.09)return -1.;float t=atan(q.y+4.,q.x+1.);" +
            "float l=.55*sin(2.*t+5.810928376)+.338564714*sin(3.*t+5.960090103)+.254904681*sin(4.*t+5.607158701)+.208411028*sin(6.*t+.524948903)+.178272226*sin(9.*t+3.719707067);return (1.-r)*18.45+l;}" +
            "float campoPlato(vec2 q){vec2 u=abs((q-vec2(44.,17.))/vec2(22.5,19.5));float r=pow(pow(u.x,2.1)+pow(u.y,2.1),.476190476);if(r<.93)return 1.;if(r>1.07)return -1.;float t=atan(q.y-17.,q.x-44.);" +
            "float l=.4*sin(2.*t+4.285034654)+.246228883*sin(3.*t+.575539187)+.185385223*sin(4.*t+3.881740120)+.151571657*sin(6.*t+5.289782760)+.129652528*sin(9.*t+5.243479463);return (1.-r)*17.55+l;}" +
            "void main(){" +
            // sem "discard" no programa, a GPU pula os pixels escondidos antes de pintar (early-Z)
            (if (recorte) "if(ilhaCircular>.5){vec2 q=T.xz;if(T.y<8.45||q.x< -36.||q.x>34.||q.y< -27.||q.y>19.||campoCasa(q)<0.||max(campoPlato(q),3.3-length(q-vec2(30.,7.)))>0.)discard;}" else "") +
            // Ilha da Casa: (1) some com o castelo vizinho e o arco antigo (ele foi para a entrada sul); (2) some com a cerca e a
            // borda antigas numa faixa de 1,15 m, que PlataformaCasa refaz inteira (só o caminho sul atravessa a faixa)
            (if (recorte) "if(ilhaCircular>.5){if((T.x>21.5&&T.y>10.85)||(T.x>22.8&&T.y>9.16)||(T.x>21.&&T.z>11.&&T.y>9.3)||(T.x>24.&&T.z<4.8&&T.y>9.015&&C.r<.45))discard;" +
            Lago.glsl() +
            "if(T.y>8.9&&!(abs(T.x+4.15)<1.8&&T.z>12.&&T.y<9.16)){vec2 o=T.xz-vec2(-1.,-4.);vec2 u=abs(o/vec2(32.,20.5));float r=pow(pow(u.x,2.3)+pow(u.y,2.3),.434782609);" +
            "if(r>.92&&campoCasa(T.xz)*length(o)/(18.45*r)<1.15)discard;}}" else "") +
            (if (vidro) "if(modoVidro<.5&&abs(C.a-.2745)<.003)discard;if(modoVidro>.5&&abs(C.a-.2745)>.003)discard;" else "") +
            "vec3 v=olho-P;float dist=length(v);if(C.a>.9999){vec3 cor=C.rgb;" +
            "if(sombra>.5&&abs(T.y-9.)<.03)cor*=mix(.72,1.,smoothstep(.25,1.6,length(T.xz*vec2(1.,.7))));" +
            "{float lm=dot(cor,vec3(.3,.59,.11));cor=mix(vec3(lm),cor,.8);cor=mix(cor,cor*vec3(1.04,1.0,.94),.5);}" +
            "cor=mix(cor,vec3(.05,.04,.11),smoothstep(70.,140.,dist)*.55);gl_FragColor=vec4(cor*esc,1.);return;}" +
            "vec3 n=normalize(N);if(dot(n,v)<0.)n=-n;" +
            "vec3 an=abs(n);vec2 uv=(an.y>.6)?T.xz:((an.x>an.z)?T.zy:T.xy);" +
            "float fade=1.-smoothstep(6.,22.,dist);" +
            "float tex=1.;if(fade>.003&&abs(C.a-.02353)>.0015){float g1=vn(uv*6.1);float g2=vn(uv*27.+3.7);tex=1.+((g1-.5)*.12+(g2-.5)*.05)*fade;}" +
            // veio de madeira nas superfícies horizontais amarronzadas (pisos, tampos)
            "if(fade>.003&&an.y>.6&&C.a<.5&&abs(C.a-.02353)>.0015&&C.r>C.g&&C.g>C.b&&C.r-C.b>.12){float gr=sin(uv.y*34.+vn(vec2(uv.x*1.6,uv.y*17.))*6.)*.5+.5;tex*=1.+(gr-.5)*.13*fade;}" +
            // oclusão falsa: cantos e pés de parede mais escuros
            "if(an.y<.5&&T.y>8.5&&T.y<15.4){float ay=T.y-9.-3.4*floor((T.y-8.98)/3.4);tex*=mix(.78,1.,smoothstep(0.,.5,ay));}" +
            "vec3 hemi=mix(vec3(.38,.35,.46),vec3(.64,.62,.80),n.y*.5+.5);" +
            "vec3 luz=hemi+vec3(.38,.35,.32)*max(dot(n,normalize(vec3(.35,1.,.45))),0.);" +
            luzesFs(nl) +
            "vec3 cor=mix(C.rgb*tex*luz,C.rgb,C.a);" +
            "if(sombra>.5&&abs(T.y-9.)<.03)cor*=mix(.72,1.,smoothstep(.25,1.6,length(T.xz*vec2(1.,.7))));" +
            // pedra do penhasco: estratos, granulado, musgo por cima e base molhada
            "if(abs(C.a-.03)<.004&&dist<64.){if(dist<40.){float e1=vn(vec2((T.x+T.z)*.5,T.y*2.4));float e2=vn(uv*3.5+1.3);float e3=vn(uv*1.3+7.);" +
            "cor*=1.-(1.-(.8+.14*e1+.07*e2+.06*e3))*(1.-smoothstep(10.,40.,dist));}" +
            "cor=mix(cor,vec3(.36,.52,.30)*luz,smoothstep(.45,.8,n.y)*smoothstep(.42,.62,vn(T.xz*1.2)));" +
            "cor*=mix(.68,1.,smoothstep(-.1,1.1,T.y));}" +
            // gramado: manchas claras/escuras e fios finos perto da câmera
            "if(abs(C.a-.02)<.002){float a1=vn(T.xz*.7);float a2=vn(T.xz*5.+2.);float detalhe=1.;" +
            "if(fade>0.)detalhe=1.+(vn(T.xz*vec2(23.,21.))-.5)*.3*fade;cor*=(.86+.2*a1+.12*a2)*detalhe;}" +
            // areia de desenho: cor pastel, manchas redondas, ondinhas e pintinhas (2 a 3 leituras de ruído por pixel)
            "if(abs(C.a-.02353)<.0015&&an.y>.6){float w=clamp((C.g-C.r+.09)/.30,0.,1.);" +
            "float m=vn(T.xz*.55);vec3 s=mix(vec3(.99,.84,.64),vec3(1.,.90,.73),smoothstep(.47,.55,m));" +
            "s*=1.+.045*smoothstep(.75,.95,sin(dot(T.xz,vec2(.82,.57))*4.+m*7.));" +
            "if(w<=0.){s=mix(s,vec3(.90,.72,.55),1.-smoothstep(.848,.882,C.r));" +   // beira molhada
            "if(dist<16.){vec2 q=T.xz*1.7;float h=texture2D(tr,(floor(q)+.5)/256.).r;" +
            "float p=step(.84,h)*(1.-smoothstep(.07,.11,length(fract(q)-.5)))*(1.-smoothstep(9.,16.,dist));" +
            "s=mix(s,h>.93?vec3(1.,.70,.74):vec3(1.,.98,.92),p);}}" +
            "else{float mg=smoothstep(-.05,.05,w*1.30-.15-vn(T.xz*1.6));" +   // beirada arredondada com a grama
            "s=mix(s,mix(vec3(.55,.80,.38),C.rgb,smoothstep(.6,1.,w))*(.93+.12*m),mg);}" +
            "cor=s*mix(luz,vec3(1.),.3);}" +
            // ilha estilo anime: texturas pintadas + luz em dois tons (sol quente, sombra azulada) e brilho de contorno
            "if(abs(C.a-.047)<.004||abs(C.a-.064)<.004||abs(C.a-.094)<.004||abs(C.a-.11)<.004){" +
            "float sol=smoothstep(-.02,.14,dot(n,normalize(vec3(.35,.8,.48))));" +
            "vec3 toon=mix(vec3(.76,.76,.93),vec3(1.07,1.03,.96),sol);" +
            // caminho da ilha: mesma pedra natural clara do piso, com placas maiores
            "if(C.a<.07){float s=abs(C.a-.064)<.004?.055:.11;vec3 g=texture2D(tg,T.xz*s,-.3).rgb;" +
            "cor=g*C.rgb*toon*1.3*(.9+.2*vn(T.xz*.11+4.));}" +
            "else if(C.a<.1){vec3 g;if(an.y>=.75)g=texture2D(tc,T.xz*.15).rgb;else{float w=smoothstep(.3,.7,an.x/(an.x+an.z+.001));" +
            "g=mix(texture2D(tc,vec2(T.x,-T.y)*.15,.3).rgb,texture2D(tc,vec2(T.z,-T.y)*.15+.5,.3).rgb,w);}" +
            "cor=g*C.rgb*toon*1.28;" +
            "cor=mix(cor,cor*vec3(.84,.84,.98),1.-smoothstep(-2.,7.,T.y));}" +
            "else{vec3 g=texture2D(tp,(an.y>.6?T.xz:vec2(an.x>an.z?T.z:T.x,T.y))*.17,.8).rgb;cor=C.rgb*g*toon*1.12;}" +
            "float aro=pow(1.-max(dot(n,v/max(dist,.001)),0.),4.);cor+=vec3(.45,.55,.7)*aro*.1*step(.07,C.a);}" +
            // v40: túnel: o tijolo da muralha enrolado no arco, com as luzes das lanternas (posições de tunel_arte.py)
            "if(abs(C.a-.17255)<.0015){" +
            "bool chao=an.y>.6&&T.y>-.5&&T.y<.3;" +
            "float sa=T.y>2.6?2.6+4.3*atan(T.y-2.6,max(abs(T.x-10.),.001)):T.y;" +
            "vec2 q=chao?T.xz:(an.z>.6?vec2(T.x,-T.y):vec2(T.z,-sa));" +
            "vec3 g=texture2D(tc,q*.15,-.3).rgb;" +
            "float dz=T.z-(-19.7+6.4*clamp(floor((T.z+19.7)/6.4+.5),0.,5.));float dy=sa-2.05;" +
            "float leque=exp(-dz*dz/(.10+.22*abs(dy)))*exp(-abs(dy)*(dy>0.?.42:.75));" +
            "float halo=exp(-(dz*dz+dy*dy)*.22);" +
            "float alto=sa-9.35;float teto=exp(-(alto*alto*.10+dz*dz*.30));" +
            "float quente=leque*1.45+halo*.6+teto*.85;" +
            "float r1=vn(q*1.1+vec2(tf*.22,tf*.17));float r2=vn(q*1.1+vec2(7.3-tf*.19,tf*.21));" +
            "float rede=(1.-smoothstep(0.,.24,abs(r1-r2)))*exp(-max(sa,0.)*.85);" +
            "float fundo=smoothstep(.2,4.5,min(T.z+23.6,16.-T.z));" +
            "vec3 lt=vec3(.50,.52,.72)+vec3(1.75,1.12,.52)*quente;" +
            "cor=g*C.rgb*1.28*mix(vec3(1.07,1.03,.96),lt,fundo)+vec3(.035,.13,.15)*rede*fundo;}" +
            // v37: leito do rio: rede de luz ondulando, como no fundo de água clara
            "if(abs(C.a-.0353)<.0015){float l1=vn(T.xz*1.5+vec2(tf*.33,tf*.25));float l2=vn(T.xz*1.5+vec2(7.3-tf*.29,tf*.31));" +
            "cor+=vec3(.30,.80,.85)*(1.-smoothstep(0.,.075,abs(l1-l2)))*.30*(.4+.6*max(n.y,0.));}" +
            // água: reflexos que correm nas lagoas; espuma descendo nas cachoeiras
            "if(abs(C.a-.53)<.006){if(an.y>.6){float w1=vn(T.xz*1.7+vec2(tf*.35,tf*.2));float w2=vn(T.xz*3.1-vec2(tf*.25,tf*.4));" +
            "cor=cor*(.9+.2*w1)+vec3(.16,.24,.3)*(1.-smoothstep(0.,.16,abs(w1-w2)));}" +
            "else{float q=vn(vec2(T.z*9.,(T.y-T.x)*1.7+tf*5.));cor+=vec3(.42,.5,.55)*smoothstep(.55,.9,q);}}" +
            // capim mágico: ondas de luz correndo pelo pasto
            "else if(abs(C.a-.651)<.002&&P.x<-6.&&P.z>30.&&P.y<2.)cor*=.88+.3*max(0.,sin(tf*2.1-T.x*1.1-T.z*.8));" +
            // cristais pulsam
            "else if(abs(C.a-.85)<.004)cor*=.9+.18*sin(tf*1.8+T.x+T.z);" +
            "{float lm=dot(cor,vec3(.3,.59,.11));cor=mix(vec3(lm),cor,.8);cor=mix(cor,cor*vec3(1.04,1.0,.94),.5);}" +
            "if(abs(C.a-.985)<.003)cor*=.91+.09*sin(tf*12.+T.x*9.+T.y*6.);" +
            "cor=mix(cor,vec3(.05,.04,.11),smoothstep(70.,140.,dist)*.55);" +
            "gl_FragColor=vec4(cor*esc,modoVidro>.5?alphaVidro:1.);}"

/** desenha o vazio branco, a mesa e as peças com a câmera do jogo (GLES 3) */
class SalaGfx(private val ctx: Context) {
    private val casa = CasaMalhas(ctx)
    init { IlhaFlutuante.carregar(ctx); Balanco.carregar(ctx); Jardins.carregar(ctx); Floresta.carregar(ctx); Telescopio.carregar(ctx); UniDados.carregar(ctx) }
    private val agua = AguaGfx()
    private val ilha = IlhaGfx(ctx)
    private val peixes = PeixesGfx()
    private val susto = FloatArray(3)
    private val mar = MarGfx()
    private var tempo = 0f
    private val foco = FloatArray(3)
    /** malha pequena, em primeiro plano dentro da cavidade da lareira; só a GPU anima os vértices */
    private val fogo = criarFogo()
    private val t0 = System.nanoTime()
    private var prog = 0
    /** programa completo (20 luzes + animação): ceú, casa, plantas, e os chunks que pegam mais de 4 luzes */
    private var progH = 0
    /** programas só para os chunks do MUNDO (sem a parte de vidro). Índice = tipo + 5 se precisa do recorte da ilha;
     *  tipo 0 = 20 luzes, 1 = 4 luzes sem animação de vértice, 2 = 4, 3 = 8 e 4 = 12 luzes com animação */
    private val progMundo = IntArray(10)
    private val uniformLocations = HashMap<Int, HashMap<String, Int>>()
    private val attributeLocations = HashMap<Int, HashMap<String, Int>>()

    private fun criarProg(anim: Boolean, nl: Int, recorte: Boolean = true, vidro: Boolean = true): Int {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); val ok = IntArray(1); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0); require(ok[0] != 0) { "shader casa: " + glGetShaderInfoLog(s) }; return s }
        val pr = glCreateProgram()
        glAttachShader(pr, sh(GL_VERTEX_SHADER, vsCasa(anim)))
        glAttachShader(pr, sh(GL_FRAGMENT_SHADER, fsCasa(nl, recorte, vidro)))
        glLinkProgram(pr); val okL = IntArray(1); glGetProgramiv(pr, GL_LINK_STATUS, okL, 0); require(okL[0] != 0) { "link casa: " + glGetProgramInfoLog(pr) }
        return pr
    }
    private fun usar(p: Int) { prog = p; glUseProgram(p) }
    private val cometas = arrayOf(
        floatArrayOf(-55f, 30f, -52f, 11f, 0f),
        floatArrayOf(-48f, 18f, -58f, 17f, 6f),
        floatArrayOf(-40f, 26f, 50f, 23f, 3f)
    )
    private val texIlha = IntArray(3)
    private val texRuido = IntArray(1)
    private fun amarrarIlha() {
        for (k in 0..2) { glActiveTexture(GL_TEXTURE0 + 6 + k); glBindTexture(GL_TEXTURE_2D, texIlha[k]) }
        glActiveTexture(GL_TEXTURE0 + 9); glBindTexture(GL_TEXTURE_2D, texRuido[0])
        glActiveTexture(GL_TEXTURE0)
    }
    private var fixa: FloatBuffer? = null; private var nFixa = 0
    private var movel: FloatBuffer? = null; private var nMovel = 0
    private var versao = -1; private var movendo: Lance? = null
    private val frente = Malha(); private var frenteBuf: FloatBuffer? = null
    private val portasBuf = arrayOfNulls<FloatBuffer>(Portas.N); private val nPortas = IntArray(Portas.N); private val portasVer = IntArray(Portas.N) { -1 }; private val portasMalha = Array(Portas.N) { Malha() }
    private val pos = FloatArray(3)
    private val planosMundo = FloatArray(24)
    var mundoTrianglesDrawn = 0; private set
    /** diagnóstico (linha do HUD): chunks totais, visíveis, níveis de detalhe no arquivo e triângulos desenhados por nível */
    var mundoChunksTotal = 0; private set
    var mundoChunksVisiveis = 0; private set
    var mundoNiveis = 0; private set
    val mundoTrisNivel = IntArray(5)
    var glassAlphaTrianglesSubmitted = 0; private set

    /** quadros das ondinhas: três anéis que abrem e somem */
    private val ondas: Array<Pair<FloatBuffer, Int>> = Array(8) { q ->
        val m = Malha()
        for (k in 0..2) {
            val t = (k + q / 8f) / 3f
            val r0 = 0.24f + t * 0.75f; val r1 = r0 + 0.035f
            val v = ((1f - t) * 150).toInt()
            val cor = ((v * 2 / 3) shl 16) or (v shl 8) or v
            for (i in 0 until 24) {
                val a = i * PI.toFloat() / 12f; val b = (i + 1) * PI.toFloat() / 12f
                m.quad(floatArrayOf(cos(a) * r0, 0f, sin(a) * r0, cos(a) * r1, 0f, sin(a) * r1,
                    cos(b) * r1, 0f, sin(b) * r1, cos(b) * r0, 0f, sin(b) * r0), cor, 1f)
            }
        }
        m.buffer() to m.n / 10
    }

    /** Fogo da lareira da biblioteca. O fundo escuro de biblioteca.py fica centrado em z local -0.62;
     * as chamas em .62..84 ficam à frente, ainda dentro do vão e antes da soleira/moldura. */
    private fun criarFogo(): Pair<FloatBuffer, Int> {
        val raios = CasaDados.BIB_R
        fun raio(a: Float): Float {
            var f = (a / (2f * PI.toFloat()) * raios.size) % raios.size
            if (f < 0f) f += raios.size
            val i = f.toInt(); val u = f - i
            return raios[i] * (1f - u) + raios[(i + 1) % raios.size] * u
        }
        // _lareira: centro em (CX, CZ + min(R(pi/2 + d)) - .15), voltada para o salão.
        val zParede = 17f + floatArrayOf(-0.12f, -0.06f, 0f, 0.06f, 0.12f)
            .minOf { raio(PI.toFloat() / 2f + it) } - 0.15f
        val m = Malha()
        val linguas = arrayOf(
            floatArrayOf(-0.55f, 0.30f), floatArrayOf(0.05f, 0.42f), floatArrayOf(0.60f, 0.27f),
            floatArrayOf(-0.20f, 0.22f), floatArrayOf(0.35f, 0.30f)
        )
        val fora = intArrayOf(0xE84A16, 0xFF6819, 0xFF9A22, 0xFFC33A)
        val dentro = intArrayOf(0xFF9A22, 0xFFC13B, 0xFFE66A, 0xFFF09A)
        fun p(lx: Float, y: Float, lz: Float) = floatArrayOf(44f - lx, y, zParede - lz)
        for ((i, lingua) in linguas.withIndex()) {
            val (cx, s) = lingua
            for (nucleo in 0..1) {
                val escala = if (nucleo == 0) 1f else 0.43f
                val meiaLargura = s * 0.60f * escala
                val altura = s * 3.2f * if (nucleo == 0) 1f else 0.67f
                val x0 = cx + if (nucleo == 0) 0f else 0.025f
                val desvio = if (i % 2 == 0) 0.10f else -0.09f
                val cores = if (nucleo == 0) fora else dentro
                for (plano in 0..1) {
                    val lz = if (plano == 0) 0.62f else 0.84f
                    for (faixa in 0 until 4) {
                        val t0 = faixa / 4f; val t1 = (faixa + 1) / 4f
                        fun largura(t: Float) = meiaLargura * (1f - t).pow(0.72f)
                        fun centro(t: Float) = x0 + desvio * t
                        val y0 = 0.45f + altura * t0; val y1 = 0.45f + altura * t1
                        val w0 = largura(t0); val w1 = largura(t1)
                        m.quad(floatArrayOf(
                            *p(centro(t0) - w0, y0, lz), *p(centro(t0) + w0, y0, lz),
                            *p(centro(t1) + w1, y1, lz), *p(centro(t1) - w1, y1, lz)
                        ), cores[faixa], 0.985f)
                    }
                }
            }
        }
        return m.buffer() to m.n / 10
    }

    init {
        prog = criarProg(true, -1); progH = prog
        for (r in 0..1) {
            progMundo[r * 5] = criarProg(true, -1, r == 1, false)
            progMundo[r * 5 + 1] = criarProg(false, 4, r == 1, false)
            for (t in 2..4) progMundo[r * 5 + t] = criarProg(true, 4 * (t - 1), r == 1, false)
        }
        // textura de ruído na unidade 9
        glGenTextures(1, texRuido, 0); glActiveTexture(GL_TEXTURE0 + 9); glBindTexture(GL_TEXTURE_2D, texRuido[0])
        val sorteio = java.util.Random(7L); val bytes = ByteArray(256 * 256); sorteio.nextBytes(bytes)
        val ruido = java.nio.ByteBuffer.allocateDirect(bytes.size); ruido.put(bytes); ruido.position(0)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, 256, 256, 0, GL_RED, GL_UNSIGNED_BYTE, ruido)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        // texturas da ilha, nas unidades 6, 7 e 8
        glUseProgram(prog); glGenTextures(3, texIlha, 0)
        glUniform1i(uni("tr"), 9)
        for ((k, nome) in arrayOf("grama", "casca", "pedra").withIndex()) {
            glActiveTexture(GL_TEXTURE0 + 6 + k); glBindTexture(GL_TEXTURE_2D, texIlha[k])
            // v42: 16 bits por pixel (metade da memória; nessas texturas de grão não se nota)
            val op = android.graphics.BitmapFactory.Options().apply { inPreferredConfig = android.graphics.Bitmap.Config.RGB_565 }
            val bmp = ctx.assets.open("g/t_ilha_$nome.jpg").use { android.graphics.BitmapFactory.decodeStream(it, null, op)!! }
            android.opengl.GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
            glGenerateMipmap(GL_TEXTURE_2D)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glUniform1i(uni(arrayOf("tg", "tc", "tp")[k]), 6 + k)
        }
        for (pp in progMundo) {
            glUseProgram(pp)
            glUniform1i(glGetUniformLocation(pp, "tr"), 9)
            for (k in 0..2) glUniform1i(glGetUniformLocation(pp, arrayOf("tg", "tc", "tp")[k]), 6 + k)
        }
        glUseProgram(prog)
        glActiveTexture(GL_TEXTURE0)
    }

    private fun montar(j: SalaJogo) {
        val m = Malha()
        val ouro = 0xD9B46A; val madeira = 0x6B4230
        m.torno(0f, Casa.BASE, 0f, floatArrayOf(0.3f, 0f, 0.28f, 0.05f, 0.07f, 0.12f, 0.06f, 0.62f, 0.24f, 0.68f), 1f, madeira)
        m.caixa(0f, TAMPO - 0.04f, 0f, 0.94f, 0.06f, 0.78f, madeira)
        m.caixa(0f, TAMPO - 0.008f, 0f, CASA * 8 + 0.04f, 0.008f, CASA * 8 + 0.04f, ouro, 0.25f)
        val alvos = if (j.sel >= 0) Partida.g.legais().filter { XadrezMotor.de(it) == j.sel }.map { XadrezMotor.para(it) }.toSet() else emptySet()
        val fora = j.escondidas
        for (i in 0 until 64) {
            val x = casaX(i); val z = casaZ(i)
            var cor = if (((i and 7) + (i shr 3)) and 1 == 0) 0xF0E4CC else 0x8467A8
            if (i == j.sel) cor = 0x4FD6FF
            m.caixa(x, TAMPO - 0.004f, z, CASA, 0.008f, CASA, cor)
            if (i in alvos) m.torno(x, TAMPO + 0.001f, z, floatArrayOf(0.022f, 0f, 0f, 0.003f), 1f, 0x22C58B, 1f, 12)
            val p = Partida.g.b[i]
            if (p != 0 && i !in fora) peca(m, x, TAMPO, z, abs(p), if (p > 0) 0xFFF6E0 else 0x2B2440)
        }
        for (s in floatArrayOf(-1f, 1f)) {
            val z = s * CADEIRA
            m.caixa(0f, Casa.BASE + 0.43f, z, 0.5f, 0.08f, 0.46f, 0x7B5FC0)
            m.caixa(0f, Casa.BASE + 0.82f, z + s * 0.24f, 0.5f, 0.74f, 0.06f, madeira)
            for (x in floatArrayOf(-0.21f, 0.21f)) for (d in floatArrayOf(-0.19f, 0.21f)) m.caixa(x, Casa.BASE + 0.2f, z + s * d, 0.05f, 0.4f, 0.05f, madeira)
        }
        // jogo da velha
        val tinta = 0x3B2D6B
        for (c in 0..8) {
            val cx = VX + ((c % 3) - 1) * VC; val cz = VZ + ((c / 3) - 1) * VC
            val cor = if (c in j.linhaVelha) 0x8FE3B5 else if (c == j.celula) 0x9FDFFF else 0xE3DCF4
            m.caixa(cx, Casa.BASE + 0.006f, cz, VC - 0.06f, 0.012f, VC - 0.06f, cor, 0.15f)
            when (j.tab[c]) {
                1 -> for (a in floatArrayOf(0.785f, -0.785f)) m.caixaRot(cx, Casa.BASE + 0.04f, cz, VC * 0.72f, 0.05f, 0.14f, a, 0xE8457B)
                -1 -> m.torno(cx, Casa.BASE + 0.012f, cz, floatArrayOf(0.34f, 0f, 0.34f, 0.05f, 0.23f, 0.05f, 0.23f, 0f), 1f, 0x2D9CDB, 0f, 28)
            }
        }
        for (i in floatArrayOf(-0.5f, 0.5f)) {
            m.caixa(VX, Casa.BASE + 0.018f, VZ + i * VC * 1f, VC * 3f + 0.08f, 0.03f, 0.07f, tinta)
            m.caixa(VX + i * VC, Casa.BASE + 0.018f, VZ, 0.07f, 0.03f, VC * 3f + 0.08f, tinta)
        }
        m.levarParaCasa()
        fixa = m.buffer(); nFixa = m.n / 10
    }

    /** Uma porta da biblioteca (v150, sóbria): duas folhas de nogueira escura, com travessas, painéis levantados e friso fino de bronze fosco,
     *  três ferragens de ferro e um puxador simples. Pivô dentro do vão e abertura de ~86° para dentro: a folha fica de lado,
     *  junto à ombreira, sem atravessar parede nenhuma. Nenhuma face coplanar: cada camada salta pelo menos 7 mm sobre a de baixo. */
    private fun montarPorta(m: Malha, k: Int) {
        val P = CasaDados.BIB_PORTAS
        val esp = CasaDados.BIB_MEDIDAS[0]
        val escuro = 0x3A281C; val moldura = 0x4A3222; val painelAlto = 0x5E402A
        val bronze = 0x86703F; val ferro = 0x2A2624
        val b = k * 7
        val px = P[b]; val pz = P[b + 1]; val ux = P[b + 2]; val uz = P[b + 3]; val meia = P[b + 4]; val y0 = P[b + 5]; val alt = P[b + 6]
        val lf = if (alt > 5f) alt - 1.9f else alt - 1.2f
        val lx = -uz; val lz = ux                                           // lateral
        val dobr = meia - 0.16f                                              // posição lateral da dobradiça
        val comp = dobr - 0.015f                                             // folha: 3 cm de fresta no meio quando fechada
        val rows = if (lf > 4f) 3 else 2
        val dep = esp / 2f
        val rb = 0.50f; val rt = 0.36f; val rm = 0.20f                       // travessas: de baixo, de cima e entre painéis
        val phh = ((lf - rt) - rb - rm * (rows - 1)) / rows
        val trilhos = ArrayList<Float>()                                      // alturas (centros) das travessas: ferragens e dobradiças ficam nelas
        trilhos.add((0.08f + rb) / 2f)
        for (i in 1 until rows) trilhos.add(rb + i * (phh + rm) - rm / 2f)
        trilhos.add(lf - rt / 2f)

        // batentes fixos (poste de madeira) com os tambores das dobradiças
        run {
            val angL = atan2(lz, lx)
            for (lado in floatArrayOf(-1f, 1f)) {
                val cx = px + ux * dep + lx * lado * (meia - 0.09f); val cz = pz + uz * dep + lz * lado * (meia - 0.09f)
                m.caixaRot(cx, y0 + 0.08f + (lf - 0.08f) / 2f, cz, 0.18f, lf - 0.08f, 0.15f, angL, escuro)
                for (r in trilhos) {
                    val tx = px + ux * dep + lx * lado * dobr; val tz = pz + uz * dep + lz * lado * dobr
                    m.caixaRot(tx, y0 + r, tz, 0.09f, 0.22f, 0.18f, angL, ferro)
                }
            }
        }

        for (lado in floatArrayOf(-1f, 1f)) {
            val a = Portas.angulo(k, lado.toInt())
            val cth = cos(a); val sth = sin(a)
            val hx = px + ux * dep + lx * lado * dobr
            val hz = pz + uz * dep + lz * lado * dobr
            val cxd = -lado * lx; val czd = -lado * lz                      // direção da folha fechada (para o centro)
            val dx = cxd * cth + (-ux) * sth; val dz = czd * cth + (-uz) * sth
            val nx = -dz; val nz = dx
            val ang = atan2(dz, dx)
            fun cx(al: Float, off: Float) = hx + dx * al + nx * off
            fun cz(al: Float, off: Float) = hz + dz * al + nz * off
            /** caixa na folha: a0..a1 ao longo da largura (0 = dobradiça), r0..r1 de altura (acima do piso do vão), espessura t, deslocada off */
            fun cai(a0: Float, a1: Float, r0: Float, r1: Float, t: Float, cor: Int, off: Float = 0f) {
                val am = (a0 + a1) / 2f
                m.caixaRot(cx(am, off), y0 + (r0 + r1) / 2f, cz(am, off), a1 - a0, r1 - r0, t, ang, cor, 0f)
            }
            // miolo da folha e moldura (travessas e montantes, mais grossos)
            cai(0f, comp, 0.08f, lf, 0.10f, escuro)
            val stile = 0.30f
            cai(0f, stile, 0.08f, lf, 0.13f, moldura)
            cai(comp - stile, comp, 0.08f, lf, 0.13f, moldura)
            cai(stile, comp - stile, 0.08f, rb, 0.13f, moldura)
            cai(stile, comp - stile, lf - rt, lf, 0.13f, moldura)
            // painéis levantados (uma peça só, vale para os dois lados) com um friso fino de bronze fosco em volta
            val ini = rb
            val pa0 = stile + 0.10f; val pa1 = comp - stile - 0.10f
            for (i in 0 until rows) {
                val r0 = ini + i * (phh + rm); val r1 = r0 + phh
                if (i > 0) cai(stile, comp - stile, r0 - rm, r0, 0.13f, moldura)               // travessa do meio
                cai(pa0 + 0.07f, pa1 - 0.07f, r0 + 0.07f, r1 - 0.07f, 0.112f, painelAlto)
                val fz = 0.122f; val w = 0.022f
                cai(pa0 + 0.03f, pa1 - 0.03f, r0 + 0.03f, r0 + 0.03f + w, fz, bronze)
                cai(pa0 + 0.03f, pa1 - 0.03f, r1 - 0.03f - w, r1 - 0.03f, fz, bronze)
                cai(pa0 + 0.03f, pa0 + 0.03f + w, r0 + 0.03f, r1 - 0.03f, fz, bronze)
                cai(pa1 - 0.03f - w, pa1 - 0.03f, r0 + 0.03f, r1 - 0.03f, fz, bronze)
            }
            // ferragens: três tiras de ferro finas saindo da dobradiça, sobre as travessas
            for (r in trilhos) cai(0.02f, comp * 0.40f, r - 0.05f, r + 0.05f, 0.145f, ferro)
            // puxador simples de bronze: barra vertical na travessa da ponta, em cima de dois calços
            val ap = comp - 0.15f
            val rp = if (lf > 4f) 1.55f else 1.25f
            for (f in floatArrayOf(-1f, 1f)) {
                cai(ap - 0.022f, ap + 0.022f, rp - 0.30f, rp + 0.30f, 0.034f, bronze, f * 0.125f)
                cai(ap - 0.02f, ap + 0.02f, rp - 0.26f, rp - 0.22f, 0.05f, bronze, f * 0.10f)
                cai(ap - 0.02f, ap + 0.02f, rp + 0.22f, rp + 0.26f, 0.05f, bronze, f * 0.10f)
            }
        }
    }

    private fun peca(m: Malha, x: Float, y: Float, z: Float, t: Int, c: Int) {
        val e = CASA / 100f
        m.torno(x, y, z, XadrezForma.perfil[t], e, c, 0f, 12)
        val o = XadrezForma.circulos[t]
        for (i in o.indices step 3) m.bola(x + o[i] * e, y + o[i + 1] * e, z, o[i + 2] * e, c)
        val q = XadrezForma.retangulos[t]
        for (i in q.indices step 4) m.caixa(x + (q[i] + q[i + 2]) / 2 * e, y + (q[i + 1] + q[i + 3]) / 2 * e, z,
            (q[i + 2] - q[i]) * e, (q[i + 3] - q[i + 1]) * e, 10f * e, c)
        if (t == 2) {
            val h = XadrezForma.cavalo; val n = h.size / 2
            for (i in 0 until n) {
                val j = (i + 1) % n
                for (d in floatArrayOf(-9f * e, 9f * e))
                    m.tri(floatArrayOf(x, y + 40 * e, z + d, x + h[i * 2] * e, y + h[i * 2 + 1] * e, z + d, x + h[j * 2] * e, y + h[j * 2 + 1] * e, z + d), c)
                m.quad(floatArrayOf(x + h[i * 2] * e, y + h[i * 2 + 1] * e, z - 9 * e, x + h[j * 2] * e, y + h[j * 2 + 1] * e, z - 9 * e,
                    x + h[j * 2] * e, y + h[j * 2 + 1] * e, z + 9 * e, x + h[i * 2] * e, y + h[i * 2 + 1] * e, z + 9 * e), c)
            }
        }
    }

    /** altura da câmera sem o sobe-e-desce da ilha, para o teste "atrás do piso da plataforma" */
    private var olhoY = 0f
    private var olhoX = 0f
    private var olhoZ = 0f

    /**
     * A plataforma da casa é um piso maciço em y = 9. Uma caixa inteira abaixo dele, cujos 8 cantos só se veem através
     * do piso, não aparece na tela: não precisa ser desenhada. A região (elipse) fica ~1,5 m para dentro da borda real.
     * O mesmo vale ao contrário: da praia e do rio (câmera abaixo do piso e FORA da plataforma), o que está em cima dela,
     * longe da beirada, fica escondido pelo próprio piso.
     */
    private fun atrasDoPiso(x0: Float, y0: Float, z0: Float, x1: Float, y1: Float, z1: Float): Boolean {
        if (olhoY < 8.8f && y0 >= 8.7f) return escondidoPorCima(x0, y0, z0, x1, y1, z1)
        if (olhoY < 9.2f || y1 >= 8.95f) return false
        for (k in 0..7) {
            val x = if (k and 1 == 0) x0 else x1
            val y = if (k and 2 == 0) y0 else y1
            val z = if (k and 4 == 0) z0 else z1
            val t = (olhoY - 9f) / (olhoY - y)
            val u = (olhoX + t * (x - olhoX) - PlataformaCasa.CENTRO_X) / 30f
            val v = (olhoZ + t * (z - olhoZ) - PlataformaCasa.CENTRO_Z) / 19f
            if (u * u + v * v > 1f) return false
        }
        return true
    }
    private fun atrasDoPiso(b: FloatArray): Boolean = atrasDoPiso(b[0], b[1], b[2], b[3], b[4], b[5])

    /** câmera embaixo: a caixa (em cima do piso) some quando a linha até cada um dos 8 cantos atravessa o piso */
    private fun escondidoPorCima(x0: Float, y0: Float, z0: Float, x1: Float, y1: Float, z1: Float): Boolean {
        val cu = (olhoX - PlataformaCasa.CENTRO_X) / 30f
        val cv = (olhoZ - PlataformaCasa.CENTRO_Z) / 19f
        if (cu * cu + cv * cv <= 1.15f) return false   // debaixo da própria plataforma (túneis): desenha tudo
        for (k in 0..7) {
            val x = if (k and 1 == 0) x0 else x1
            val y = max(if (k and 2 == 0) y0 else y1, 9.02f)
            val z = if (k and 4 == 0) z0 else z1
            val t = (9f - olhoY) / (y - olhoY)
            val u = (olhoX + t * (x - olhoX) - PlataformaCasa.CENTRO_X) / 30f
            val v = (olhoZ + t * (z - olhoZ) - PlataformaCasa.CENTRO_Z) / 19f
            if (u * u + v * v > 1f) return false
        }
        return true
    }

    private fun dist2(cam: FloatArray, b: FloatArray): Float {
        val dx = max(max(b[0] - cam[0], cam[0] - b[3]), 0f); val dy = max(max(b[1] - cam[1], cam[1] - b[4]), 0f); val dz = max(max(b[2] - cam[2], cam[2] - b[5]), 0f)
        return dx * dx + dy * dy + dz * dz
    }
    private fun camDentroDaCasa(cam: FloatArray): Boolean = cam[1] > 9f && cam[1] < 16f && Casa.dentro(cam[0], cam[2])
    /** nível de detalhe pela distância (0 = completo ... 4 = o mais leve, só para o que está muito longe) */
    private fun nivelPor(d2: Float, perto: Float, longe: Float, muitoLonge: Float, fim: Float = 1e6f): Int {
        val k = Config.distancia * zoomLod   // só muda quando o jogador troca o nível dos gráficos
        val k2 = k * k
        return if (d2 > fim * fim * k2) 4 else if (d2 > muitoLonge * muitoLonge * k2) 3 else if (d2 > longe * longe * k2) 2 else if (d2 > perto * perto * k2) 1 else 0
    }

    private val vboJardins = IntArray(2)
    private var jardinsDist = FloatArray(0)
    private var jardinsOrdem = IntArray(0)

    private fun subirJardins() {
        if (vboJardins[0] == 0) { glGenBuffers(2, vboJardins, 0); Jardins.subir(ctx, vboJardins[0], vboJardins[1]) }
    }

    /** jardins: malha parada na GPU. Só os pedaços visíveis, de perto para longe, com detalhe conforme a distância e o
     *  shader leve (só as luzes que alcançam o pedaço, sem "discard"): a imagem é a mesma do shader completo. */
    private fun desenharJardins(vp: FloatArray, cam: FloatArray, seg: Float) {
        val lista = Jardins.pedacos
        if (lista.isEmpty()) return
        subirJardins()
        if (jardinsDist.size != lista.size) { jardinsDist = FloatArray(lista.size); jardinsOrdem = IntArray(lista.size) }
        extrairPlanosMundo(vp)
        var n = 0
        for (k in lista.indices) {
            // visto da praia ou do rio, o jardim que fica atrás da beirada da plataforma não aparece
            if (!mundoVisivel(lista[k].caixa) || atrasDoPiso(lista[k].justa)) continue
            val d = dist2(cam, lista[k].justa); jardinsDist[k] = d
            var i = n++
            while (i > 0 && jardinsDist[jardinsOrdem[i - 1]] > d) { jardinsOrdem[i] = jardinsOrdem[i - 1]; i-- }
            jardinsOrdem[i] = k
        }
        val dentro = camDentroDaCasa(cam)
        glBindBuffer(GL_ARRAY_BUFFER, vboJardins[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vboJardins[1])
        var atual = -1
        var p = 0; var nr = 0; var c = 0
        for (q in 0 until n) {
            val pd = lista[jardinsOrdem[q]]
            val nivel = nivelPor(jardinsDist[jardinsOrdem[q]], if (dentro) 8f else 10f, if (dentro) 17f else 21f, if (dentro) 36f else 42f)
            if (pd.quantos[nivel] == 0) continue
            val tipo = if (pd.nLuz > 12) 0 else if (pd.nLuz > 8) 4 else if (pd.nLuz > 4) 3 else 2
            if (tipo != atual) {
                if (atual >= 0) { glDisableVertexAttribArray(p); glDisableVertexAttribArray(nr); glDisableVertexAttribArray(c) }
                atual = tipo
                programaLeve(progMundo[tipo], vp, cam, seg)
                p = attr("p"); nr = attr("n"); c = attr("c")
                glEnableVertexAttribArray(p); glEnableVertexAttribArray(nr); glEnableVertexAttribArray(c)
                glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
                glVertexAttribPointer(nr, 3, GL_BYTE, true, 20, 12)
                glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
            }
            if (tipo != 0) glUniform3fv(uni("uL"), 4 * (tipo - 1), pd.luzes, 0)
            glDrawRangeElements(GL_TRIANGLES, pd.menor[nivel], pd.maior[nivel], pd.quantos[nivel], GL_UNSIGNED_INT, pd.primeiro[nivel] * 4)
        }
        if (atual >= 0) { glDisableVertexAttribArray(p); glDisableVertexAttribArray(nr); glDisableVertexAttribArray(c) }
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    /** ativa um programa leve do cenário com os valores do quadro */
    private fun programaLeve(pr: Int, vp: FloatArray, cam: FloatArray, seg: Float) {
        usar(pr)
        glUniformMatrix4fv(uni("m"), 1, false, vp, 0)
        glUniform3f(uni("olho"), cam[0], cam[1], cam[2])
        glUniform1f(uni("sombra"), 0f); glUniform1f(uni("esc"), 1f); glUniform1f(uni("tf"), seg); glUniform1f(uni("tv"), seg)
        glUniform1f(uni("flOn"), 1f); glUniform2f(uni("fl"), Flutua.a(), Flutua.b())
        glUniform1f(uni("ilhaCircular"), 0f)
        glUniform3f(uni("desl"), 0f, 0f, 0f)
    }

    private val vboFloresta = IntArray(2)
    private val arvoresVisiveis = ArrayList<Floresta.Arvore>(320)
    private val chaoVisivel = ArrayList<Floresta.Pedaco>(128)

    /** as únicas luzes da casa que chegam ao térreo (as outras ficam altas demais) */
    private val luzesFloresta = floatArrayOf(22f, 2f, 40f, 36f, 6.5f, 22f, 50f, 6.5f, 22f, 100000f, 100000f, 100000f)

    /** folhagem cobre muitos pixels: usa o shader leve (4 luzes, sem "discard") em vez do completo (20 luzes); a imagem é a mesma */
    private fun programaFloresta(vp: FloatArray, cam: FloatArray, seg: Float) {
        programaLeve(progMundo[2], vp, cam, seg)
        glUniform3fv(uni("uL"), 4, luzesFloresta, 0)
    }

    /** deixa os buffers da floresta ligados (envia na primeira vez) */
    private fun ligarFloresta() {
        if (vboFloresta[0] == 0) { glGenBuffers(2, vboFloresta, 0); Floresta.subir(ctx, vboFloresta[0], vboFloresta[1]) }
        glBindBuffer(GL_ARRAY_BUFFER, vboFloresta[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vboFloresta[1])
    }

    private fun faixa(f: Floresta.Faixas, nivel: Int) {
        val o = nivel * 4
        if (f.v[o + 1] > 0) glDrawRangeElements(GL_TRIANGLES, f.v[o + 2], f.v[o + 3], f.v[o + 1], GL_UNSIGNED_INT, f.v[o] * 4)
    }

    /** nível com folga (histerese): só piora depois de passar 12% do limite, para não ficar piscando na fronteira */
    private fun nivelFirme(atual: Int, d2: Float, perto: Float, longe: Float): Int {
        val p = if (atual == 0) perto * 1.12f else perto
        val l = if (atual <= 1) longe * 1.12f else longe
        return if (d2 < p * p) 0 else if (d2 < l * l) 1 else 2
    }

    /** floresta: parada na GPU; de perto para longe, com menos detalhe conforme a distância. Nada some. */
    private fun desenharFloresta(vp: FloatArray, cam: FloatArray) {
        if (Floresta.pedacos.isEmpty()) return
        ligarFloresta()
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        val p = attr("p"); val n = attr("n"); val c = attr("c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
        glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
        glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
        extrairPlanosMundo(vp)
        val z2 = zoomLod * zoomLod
        val q = Config.distancia
        // árvores: um modelo repetido em vários lugares; as mais próximas com todos os detalhes
        arvoresVisiveis.clear()
        for (a in Floresta.arvores) if (mundoVisivel(a.caixa) && !atrasDoPiso(a.caixa)) {
            // distância até o meio da copa, contando a altura: vista do alto da plataforma, a árvore está mais longe
            val dx = a.x - cam[0]; val dy = a.caixa[4] * 0.6f - cam[1]; val dz = a.z - cam[2]; a.d = (dx * dx + dy * dy + dz * dz) / z2; arvoresVisiveis.add(a)
        }
        arvoresVisiveis.sortBy { it.d }
        var cheias = 0; var medias = 0
        for (a in arvoresVisiveis) {
            var nivel = nivelFirme(a.nivel, a.d, 20f * q, 44f * q)
            if (nivel == 0 && cheias >= Config.arvoresPerto) nivel = 1
            if (nivel == 1 && medias >= Config.arvoresMeio) nivel = 2
            if (nivel == 0) cheias++ else if (nivel == 1) medias++
            a.nivel = nivel
            glUniform3f(uni("desl"), a.x, 0f, a.z)
            faixa(Floresta.modelos[a.modelo], nivel)
        }
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        // chão: de perto para longe (a GPU pula os pixels escondidos)
        chaoVisivel.clear()
        for (pd in Floresta.pedacos) if (mundoVisivel(pd.caixa) && !atrasDoPiso(pd.caixa)) {
            pd.d = dist2(cam, pd.caixa) / z2; chaoVisivel.add(pd)
        }
        chaoVisivel.sortBy { it.d }
        for (pd in chaoVisivel) {
            pd.nivel = nivelFirme(pd.nivel, pd.d, 13f * q, 30f * q)
            faixa(pd.faixas, pd.nivel)
        }
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    private val vboBalanco = IntArray(1); private var balancoNaGpu = -1

    /** balanço: fica num VBO, reenviado só quando ele se mexe */
    private fun desenharBalanco() {
        val b = Balanco.malha()
        if (vboBalanco[0] == 0) glGenBuffers(1, vboBalanco, 0)
        glBindBuffer(GL_ARRAY_BUFFER, vboBalanco[0])
        if (balancoNaGpu != Balanco.versao) {
            balancoNaGpu = Balanco.versao
            b.position(0); glBufferData(GL_ARRAY_BUFFER, Balanco.vertices * 40, b, GL_DYNAMIC_DRAW)
        }
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        val p = attr("p"); val nrm = attr("n"); val c = attr("c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(nrm); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, 0)
        glVertexAttribPointer(nrm, 3, GL_FLOAT, false, 40, 12)
        glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, 24)
        glDrawArrays(GL_TRIANGLES, 0, Balanco.vertices)
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(nrm); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    private val vboTel = IntArray(1); private var telNaGpu = -1
    /** com o zoom, o que está longe precisa dos mesmos detalhes do que está perto */
    private var zoomLod = 1f

    /** garfo e tubo do telescópio: num VBO, reenviado só quando a mira muda */
    private val galaxia = GalaxiaGfx()
    private val torreMalha = Malha(); private var torreBuf: FloatBuffer? = null; private var torreN = 0; private var torreVer = -1f
    private fun desenharTelescopio() {
        val b = Telescopio.malha()
        if (vboTel[0] == 0) glGenBuffers(1, vboTel, 0)
        glBindBuffer(GL_ARRAY_BUFFER, vboTel[0])
        if (telNaGpu != Telescopio.versao) {
            telNaGpu = Telescopio.versao
            b.position(0); glBufferData(GL_ARRAY_BUFFER, Telescopio.vertices * 40, b, GL_DYNAMIC_DRAW)
        }
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        val p = attr("p"); val nrm = attr("n"); val c = attr("c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(nrm); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, 0)
        glVertexAttribPointer(nrm, 3, GL_FLOAT, false, 40, 12)
        glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, 24)
        glDrawArrays(GL_TRIANGLES, 0, Telescopio.vertices)
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(nrm); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    private fun desenhar(b: FloatBuffer, n: Int, x: Float, y: Float, z: Float) {
        glUniform3f(uni("desl"), x, y, z)
        val p = attr("p"); val nrm = attr("n"); val c = attr("c")
        b.position(0); glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, b); glEnableVertexAttribArray(p)
        b.position(3); glVertexAttribPointer(nrm, 3, GL_FLOAT, false, 40, b); glEnableVertexAttribArray(nrm)
        b.position(6); glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, b); glEnableVertexAttribArray(c)
        glDrawArrays(GL_TRIANGLES, 0, n)
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(nrm); glDisableVertexAttribArray(c)
    }

    private fun uni(nome: String): Int = uniformLocations.getOrPut(prog) { HashMap() }.getOrPut(nome) { glGetUniformLocation(prog, nome) }
    private fun attr(nome: String): Int = attributeLocations.getOrPut(prog) { HashMap() }.getOrPut(nome) { glGetAttribLocation(prog, nome) }

    private fun camada(i: Int, x: Float = 0f, y: Float = 0f, z: Float = 0f) {
        if (casa.n[i] == 0) return
        glUniform3f(uni("desl"), x, y, z)
        glBindBuffer(GL_ARRAY_BUFFER, casa.vbo[i])
        val p = attr("p"); val n = attr("n"); val c = attr("c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
        // vértice quantizado de 20 bytes (gen_casa.py): pos f32x3, normal i8x3, cor/brilho u8x4
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
        glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
        glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, casa.ibo[i])
        glDrawElements(GL_TRIANGLES, casa.n[i], GL_UNSIGNED_INT, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    private fun extrairPlanosMundo(vp: FloatArray) {
        for (i in 0..5) {
            val linha = i / 2; val sinal = if (i % 2 == 0) 1f else -1f; val o = i * 4
            var a = vp[3] + sinal * vp[linha]
            var b = vp[7] + sinal * vp[4 + linha]
            var c = vp[11] + sinal * vp[8 + linha]
            var d = vp[15] + sinal * vp[12 + linha]
            val tam = sqrt(a * a + b * b + c * c)
            if (tam > 1e-6f) { a /= tam; b /= tam; c /= tam; d /= tam }
            else { a = 0f; b = 0f; c = 0f; d = 1f }
            planosMundo[o] = a; planosMundo[o + 1] = b; planosMundo[o + 2] = c; planosMundo[o + 3] = d
        }
    }

    private fun mundoVisivel(bounds: FloatArray): Boolean {
        for (i in 0..5) {
            val o = i * 4; val a = planosMundo[o]; val b = planosMundo[o + 1]; val c = planosMundo[o + 2]; val d = planosMundo[o + 3]
            val x = if (a >= 0f) bounds[3] else bounds[0]
            val y = if (b >= 0f) bounds[4] else bounds[1]
            val z = if (c >= 0f) bounds[5] else bounds[2]
            if (a * x + b * y + c * z + d < -0.001f) return false
        }
        return true
    }

    private val caixaBicho = FloatArray(6)
    private var mundoDist = FloatArray(0)
    private var grupoIdx = Array(30) { IntArray(0) }
    private val grupoN = IntArray(30)

    /** MUNDO: só os chunks visíveis (frustum com folga), do mais perto para o mais longe (early-Z), com nível de detalhe
     *  pela distância e o programa mais barato que serve para cada chunk (4 luzes, com ou sem animação de vértice). */
    private fun camadaMundo(vp: FloatArray, cam: FloatArray, seg: Float, ilhaCircular: Float) {
        mundoTrianglesDrawn = 0
        if (casa.n[CasaMalhas.MUNDO] == 0) return
        if (casa.mundoChunks.isEmpty()) {
            camada(CasaMalhas.MUNDO) // compatibilidade com assets antigos sem trailer de chunks
            mundoTrianglesDrawn = casa.n[CasaMalhas.MUNDO] / 3
            return
        }
        extrairPlanosMundo(vp)
        val chunks = casa.mundoChunks
        if (mundoDist.size != chunks.size) { mundoDist = FloatArray(chunks.size); grupoIdx = Array(30) { IntArray(chunks.size) } }
        grupoN.fill(0)
        mundoChunksTotal = chunks.size; mundoNiveis = chunks[0].lodFirst.size - 1; mundoChunksVisiveis = 0
        for (q in 0..4) mundoTrisNivel[q] = 0
        val ex = cam[0]; val ey = cam[1]; val ez = cam[2]
        val dentroCasa = camDentroDaCasa(cam)
        for (k in chunks.indices) {
            val ch = chunks[k]
            if (!mundoVisivel(ch.pad) || atrasDoPiso(ch.pad)) continue
            // Ilha da Casa: tudo que fica fora da caixa da plataforma (mesma do recorte do shader) nem é enviado à GPU
            if (ilhaCircular > .5f && (ch.bounds[3] < -36f || ch.bounds[0] > 34f || ch.bounds[5] < -27f || ch.bounds[2] > 19f)) continue
            // chunks em que o recorte da ilha apagaria todos os pixels: nem vão para a GPU
            if (ilhaCircular > .5f && ch.foraIlha) continue
            val b = ch.bounds
            val dx = max(max(b[0] - ex, ex - b[3]), 0f); val dy = max(max(b[1] - ey, ey - b[4]), 0f); val dz = max(max(b[2] - ez, ez - b[5]), 0f)
            val d = dx * dx + dy * dy + dz * dz   // distância ao quadrado até a caixa
            mundoDist[k] = d
            val tipo = if (ch.nLuz > 12) 0 else if (ch.nLuz > 8) 4 else if (ch.nLuz > 4) 3 else if (ch.flags and 1 != 0) 2 else 1
            // três faixas de distância (até 6 m, até 14 m, resto): o que está perto é pintado primeiro, seja qual for o
            // programa, e a GPU pula os pixels escondidos atrás das paredes
            val faixa = if (d < 36f) 0 else if (d < 196f) 1 else 2
            val g = faixa * 10 + tipo + (if (ilhaCircular > .5f && ch.recorteIlha) 5 else 0)
            val lista = grupoIdx[g]; var i = grupoN[g]++
            while (i > 0 && mundoDist[lista[i - 1]] > d) { lista[i] = lista[i - 1]; i-- }   // inserção ordenada: poucas centenas
            lista[i] = k
            mundoChunksVisiveis++
        }
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        glDepthFunc(GL_LEQUAL)
        for (g in 0 until 30) {   // perto primeiro; dentro da faixa, antes os programas sem recorte
            if (grupoN[g] == 0) continue
            usar(progMundo[g % 10])
            glUniformMatrix4fv(uni("m"), 1, false, vp, 0)
            glUniform3f(uni("olho"), cam[0], cam[1], cam[2])
            glUniform3f(uni("alvo"), foco[0], foco[1], foco[2])
            glUniform1f(uni("corta"), 0f); glUniform1f(uni("sombra"), 0f); glUniform1f(uni("esc"), 1f)
            glUniform1f(uni("tv"), seg); glUniform1f(uni("tf"), seg); glUniform1f(uni("flOn"), 1f)
            glUniform2f(uni("fl"), Flutua.a(), Flutua.b())
            glUniform1f(uni("modoVidro"), 0f); glUniform1f(uni("alphaVidro"), 0.28f)
            glUniform1f(uni("ilhaCircular"), ilhaCircular)   // os programas S/A do mundo também precisam do recorte da ilha
            glUniform3f(uni("desl"), 0f, 0f, 0f)
            val tipoG = g % 5
            val locLuz = if (tipoG != 0) uni("uL") else -1
            val nLuzG = if (tipoG >= 3) 4 * (tipoG - 1) else 4
            glBindBuffer(GL_ARRAY_BUFFER, casa.vbo[CasaMalhas.MUNDO])
            val p = attr("p"); val n = attr("n"); val c = attr("c")
            glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
            glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
            glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
            glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, casa.ibo[CasaMalhas.MUNDO])
            val lista = grupoIdx[g]
            for (q in 0 until grupoN[g]) {
                val k = lista[q]; val ch = chunks[k]; val d2 = mundoDist[k]
                // longe da câmera entra a versão com erro de ~1 pixel (tools/casa/lod.py). De dentro da casa, o que está
                // lá fora só aparece pelas janelas e portas: os níveis leves entram antes
                val b = ch.bounds
                val fora = dentroCasa && (b[0] > -5.5f || b[3] < -26.5f || b[2] > 6.5f || b[5] < -13.5f)
                val nivel = min(nivelPor(d2, if (fora) 9f else 13f, if (fora) 19f else 28f, if (fora) 42f else 55f, if (fora) 62f else 80f), ch.lodCount.size - 1)
                val cnt = ch.lodCount[nivel]
                if (cnt == 0) continue
                if (locLuz >= 0) glUniform3fv(locLuz, nLuzG, ch.luzes, 0)
                if (nivel < ch.lodMin.size) glDrawRangeElements(GL_TRIANGLES, ch.lodMin[nivel], ch.lodMax[nivel], cnt, GL_UNSIGNED_INT, ch.lodFirst[nivel] * 4)
                else glDrawElements(GL_TRIANGLES, cnt, GL_UNSIGNED_INT, ch.lodFirst[nivel] * 4)
                mundoTrianglesDrawn += cnt / 3; mundoTrisNivel[min(nivel, 4)] += cnt / 3
            }
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
            glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        }
        glDepthFunc(GL_LESS)
        usar(progH)
    }

    private val vboBorda = IntArray(1); private var nBorda = 0
    private val vboDeque = IntArray(1); private var nDeque = 0
    private val vboPraia = IntArray(1); private var nPraia = 0
    private val vboFogo = IntArray(Praia.QUADROS); private val nFogo = IntArray(Praia.QUADROS)

    private fun enviar(id: IntArray, i: Int, m: Malha): Int {
        val b = m.buffer()
        glGenBuffers(1, id, i); glBindBuffer(GL_ARRAY_BUFFER, id[i])
        glBufferData(GL_ARRAY_BUFFER, m.n * 4, b, GL_STATIC_DRAW)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        return m.n / 10
    }

    /** Ilha da Casa: borda de pedra, cerca e o arco da entrada sul. Nenhuma luz da casa chega lá, então usa o
     *  programa mais barato (4 luzes, todas "longe") e a malha fica guardada na GPU. */
    private fun bordaEArco(vp: FloatArray, cam: FloatArray, seg: Float, soCasa: Boolean) {
        if (nDeque == 0) {   // o deque aparece no mapa completo e na Ilha da Casa
            val m = Malha(); DequeLago.construir(m, Casa.BASE); val b = m.buffer()
            glGenBuffers(1, vboDeque, 0); glBindBuffer(GL_ARRAY_BUFFER, vboDeque[0])
            glBufferData(GL_ARRAY_BUFFER, m.n * 4, b, GL_STATIC_DRAW)
            glBindBuffer(GL_ARRAY_BUFFER, 0); nDeque = m.n / 10
        }
        if (nPraia == 0) {
            val m = Malha(); Praia.construir(m); nPraia = enviar(vboPraia, 0, m)
            for (q in 0 until Praia.QUADROS) { val f = Malha(); Praia.fogo(f, q.toFloat() / Praia.QUADROS); nFogo[q] = enviar(vboFogo, q, f) }
        }
        if (nBorda == 0) {
            val (malha, vertices) = PlataformaCasa.criarMalha()
            glGenBuffers(1, vboBorda, 0); glBindBuffer(GL_ARRAY_BUFFER, vboBorda[0])
            malha.position(0); glBufferData(GL_ARRAY_BUFFER, vertices * 40, malha, GL_STATIC_DRAW)
            glBindBuffer(GL_ARRAY_BUFFER, 0); nBorda = vertices
        }
        usar(progMundo[2])   // com animação: juncos, plantas e vaga-lumes do lago se mexem
        glUniformMatrix4fv(uni("m"), 1, false, vp, 0)
        glUniform3f(uni("olho"), cam[0], cam[1], cam[2])
        glUniform1f(uni("sombra"), 0f); glUniform1f(uni("esc"), 1f); glUniform1f(uni("tf"), seg); glUniform1f(uni("tv"), seg)
        glUniform1f(uni("flOn"), 1f); glUniform2f(uni("fl"), Flutua.a(), Flutua.b())
        glUniform1f(uni("ilhaCircular"), 0f)
        glUniform3fv(uni("uL"), 4, FloatArray(12) { 100000f }, 0)
        glUniform3f(uni("desl"), 0f, 0f, 0f)
        val p = attr("p"); val n = attr("n"); val c = attr("c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
        val q = ((System.nanoTime() / 90_000_000L) % Praia.QUADROS).toInt()   // fogo a ~11 quadros por segundo
        for ((vbo, total) in listOf(vboDeque[0] to nDeque, vboBorda[0] to (if (soCasa) nBorda else 0),
                vboPraia[0] to (if (soCasa) 0 else nPraia), vboFogo[q] to (if (soCasa) 0 else nFogo[q]))) {
            if (total == 0) continue
            glBindBuffer(GL_ARRAY_BUFFER, vbo)
            glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, 0)
            glVertexAttribPointer(n, 3, GL_FLOAT, false, 40, 12)
            glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, 24)
            glDrawArrays(GL_TRIANGLES, 0, total)
        }
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        if (soCasa) camada(CasaMalhas.MOVEIS2)   // o arco (otimiza_casa.py guarda a cópia nesta camada)
        usar(progH)
    }

    private fun somar(liga: Boolean) {
        if (liga) { glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); glDepthMask(false) } else { glDisable(GL_BLEND); glDepthMask(true) }
    }

    /** céu antigo (malhas do casa.binz): só entra se o novo falhar neste aparelho */
    private fun ceuSimples(cam: FloatArray) {
        // desenhado DEPOIS do cenário, "no fundo de tudo" (profundidade 1): só pinta os pixels que sobraram
        glDepthRangef(1f, 1f); glDepthFunc(GL_LEQUAL); glDepthMask(false)
        camada(CasaMalhas.CEU, cam[0], cam[1], cam[2])
        somar(true)
        camada(CasaMalhas.CEU_BRILHO, cam[0], cam[1], cam[2])
        val t = ((System.nanoTime() - t0) / 1_000_000_000.0).toFloat()
        // x, y, z de partida, intervalo (s), atraso (s)
        for (k in cometas) {
            val d = ((t + k[4]) % k[3]) * 16f
            if (d < 110f) camada(CasaMalhas.COMETA, cam[0] + k[0] + d * 0.963f, cam[1] + k[1] - d * 0.27f, cam[2] + k[2])
        }
        somar(false)
        glDepthRangef(0f, 1f); glDepthFunc(GL_LESS)
    }

    private val ceuNovo = CeuGfx(ctx)
    private var ceuFalhou = false

    private fun anotarErroCeu(t: Throwable) {
        android.util.Log.e("CeuGfx", "céu novo falhou", t)
        try { java.io.File(ctx.getExternalFilesDir(null), "erro-ceu.txt").writeText(t.stackTraceToString().take(3000)) } catch (_: Throwable) {}
    }

    /** céu preso à câmera (ver CeuGfx): Via Láctea, aurora, galáxias, constelações, planetas e cometas */
    private fun ceu(vp: FloatArray, invVP: FloatArray, cam: FloatArray) {
        if (!ceuFalhou) {
            try {
                ceuNovo.desenhar(vp, invVP, cam, ((System.nanoTime() - t0) / 1_000_000_000.0).toFloat())
                glUseProgram(prog)
                return
            } catch (t: Throwable) {
                ceuFalhou = true
                anotarErroCeu(t)
                glDisable(GL_BLEND); glDepthMask(true); glDepthRangef(0f, 1f); glDepthFunc(GL_LESS)
                glBindVertexArray(0); glActiveTexture(GL_TEXTURE0); glUseProgram(prog)
            }
        }
        ceuSimples(cam)
    }

    private var aqueceuMundo = false
    private var aqueceuJardins = false

    /**
     * O driver do celular só termina de preparar uma malha ou um shader na primeira vez em que são desenhados; por isso
     * cada direção nova dava um tranco. Aqui o mapa inteiro é desenhado uma vez, em 1 pixel, antes do primeiro quadro
     * (que demora um pouco mais). Depois disso, virar a câmera não carrega nada novo.
     */
    private fun aquecer(vp: FloatArray, cam: FloatArray, comJardins: Boolean) {
        val mundo = !aqueceuMundo
        val jardins = comJardins && !aqueceuJardins
        if (!mundo && !jardins) return
        glEnable(GL_SCISSOR_TEST); glScissor(0, 0, 1, 1)
        fun ligar(vbo: Int) {
            glBindBuffer(GL_ARRAY_BUFFER, vbo)
            val p = attr("p"); val n = attr("n"); val c = attr("c")
            glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
            glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
            glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
            glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
        }
        fun desligar() {
            glDisableVertexAttribArray(attr("p")); glDisableVertexAttribArray(attr("n")); glDisableVertexAttribArray(attr("c"))
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        }
        if (mundo) {
            aqueceuMundo = true
            val chunks = casa.mundoChunks
            if (chunks.isNotEmpty()) {
                // os 10 programas do cenário, cada um desenhando um pedaço
                for (pr in progMundo) {
                    programaLeve(pr, vp, cam, 0f)
                    ligar(casa.vbo[CasaMalhas.MUNDO]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, casa.ibo[CasaMalhas.MUNDO])
                    glDrawElements(GL_TRIANGLES, chunks[0].indexCount, GL_UNSIGNED_INT, chunks[0].firstIndex * 4)
                    desligar()
                }
                // todos os pedaços, em todos os níveis de detalhe
                programaLeve(progMundo[1], vp, cam, 0f)
                ligar(casa.vbo[CasaMalhas.MUNDO]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, casa.ibo[CasaMalhas.MUNDO])
                for (ch in chunks) for (l in ch.lodCount.indices) if (ch.lodCount[l] > 0 && l < ch.lodMin.size)
                    glDrawRangeElements(GL_TRIANGLES, ch.lodMin[l], ch.lodMax[l], ch.lodCount[l], GL_UNSIGNED_INT, ch.lodFirst[l] * 4)
                desligar()
            }
            // o céu carrega as imagens agora, para não dar tranco no primeiro quadro
            try { ceuNovo.preparar() } catch (t: Throwable) { ceuFalhou = true; anotarErroCeu(t) }
            programaLeve(progH, vp, cam, 0f)
            for (i in casa.n.indices) if (i != CasaMalhas.MUNDO && i < CasaMalhas.AGUA) camada(i)
            glFlush()
        }
        if (jardins) {
            aqueceuJardins = true
            if (Jardins.pedacos.isNotEmpty()) {
                subirJardins()
                programaLeve(progMundo[2], vp, cam, 0f)
                ligar(vboJardins[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vboJardins[1])
                for (pd in Jardins.pedacos) for (l in pd.quantos.indices) if (pd.quantos[l] > 0)
                    glDrawRangeElements(GL_TRIANGLES, pd.menor[l], pd.maior[l], pd.quantos[l], GL_UNSIGNED_INT, pd.primeiro[l] * 4)
                desligar()
                glFlush()
            }
            if (Floresta.pedacos.isNotEmpty()) {
                programaFloresta(vp, cam, 0f)
                ligarFloresta(); ligar(vboFloresta[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vboFloresta[1])
                for (pd in Floresta.pedacos) for (l in 0..2) faixa(pd.faixas, l)
                for (m in Floresta.modelos) for (l in 0..2) faixa(m, l)
                desligar()
            }
        }
        glFinish()
        glDisable(GL_SCISSOR_TEST)
        usar(progH)
    }

    fun draw(j: SalaJogo, vp: FloatArray, cam: FloatArray) {
        zoomLod = if (j.noTelescopio) max(1f, Telescopio.zoom) else 1f
        Matrix.invertM(j.invVP, 0, vp, 0)
        if (j.ilhaCasaRedonda) {   // Ilha do Mar: céu, mar e ilha próprios; nada do mapa antigo é desenhado
            tempo = (((System.nanoTime() - t0) / 1_000_000L) % 600_000L) / 1000f
            mundoTrianglesDrawn = ilha.desenhar(vp, cam, tempo)
            return
        }
        if (j.torre.dentro) { galaxia.desenhar(j.invVP, j.torre.tempo, j.torre.clarao, j.chaoGalaxia(), j.centroX, j.centroZ); return }
        val l = j.lanceAtual
        if (versao != j.versao || movendo !== l) {
            versao = j.versao; movendo = l
            montar(j)
            nMovel = 0
            if (l != null) {
                val m = Malha()
                peca(m, 0f, 0f, 0f, abs(l.peca), if (l.peca > 0) 0xFFF6E0 else 0x2B2440)
                movel = m.buffer(); nMovel = m.n / 10
            }
        }
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        usar(progH); amarrarIlha()
        aquecer(vp, cam, !j.ilhaCasaRedonda)   // só trabalha na primeira vez; o glClear logo abaixo apaga o que ele fez
        glClearColor(0.022f, 0.016f, 0.06f, 1f); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        glUniformMatrix4fv(glGetUniformLocation(prog, "m"), 1, false, vp, 0)
        glUniform3f(glGetUniformLocation(prog, "olho"), cam[0], cam[1], cam[2])
        j.foco(foco)
        val corta = 0f   // paredes sempre sólidas: a câmera é que chega mais perto
        glUniform3f(uni("alvo"), foco[0], foco[1], foco[2])
        glUniform1f(uni("corta"), 0f); glUniform1f(uni("sombra"), 0f); glUniform1f(uni("esc"), 1f)
        val seg = (((System.nanoTime() - t0) / 1_000_000L) % 628_318L) / 1000f
        tempo = seg
        glUniform1f(uni("tv"), 0f); glUniform1f(uni("tf"), seg)
        glUniform1f(uni("flOn"), 0f)
        glUniform1f(uni("modoVidro"), 0f)
        glUniform1f(uni("ilhaCircular"), 0f)
        glUniform1f(uni("flOn"), 1f); glUniform2f(uni("fl"), Flutua.a(), Flutua.b())
        glUniform1f(uni("tv"), seg)
        olhoX = cam[0]; olhoY = cam[1] - Flutua.b(); olhoZ = cam[2]
        bordaEArco(vp, cam, seg, false)
        if (!Diag.desligado(Diag.MUNDO)) camadaMundo(vp, cam, seg, 0f)   // inclui paredes, 2º andar e telhado da casa
        // desenho separado para não tocar no asset gerado nem no fogo estático da cena
        desenhar(fogo.first, fogo.second, 0f, 0f, 0f)
        desenharBalanco()
        // olhando pela lente, o próprio telescópio não aparece
        if (!j.ilhaCasaRedonda && !j.noTelescopio) desenharTelescopio()
        if (!j.ilhaCasaRedonda) {
            if (!Diag.desligado(Diag.JARDINS)) desenharJardins(vp, cam, seg)
            if (!Diag.desligado(Diag.ARVORES)) {
            programaFloresta(vp, cam, seg)
            desenharFloresta(vp, cam)
            val nb = FlorestaBichos.montar(cam[0], cam[2], seg, j.unicornios) { x, y, z, r ->
                !mundoVisivel(caixaBicho.also { it[0] = x - r; it[1] = y - 1.5f; it[2] = z - r; it[3] = x + r; it[4] = y + 3f; it[5] = z + r }) ||
                    atrasDoPiso(x - 5f, y - 1f, z - 5f, x + 5f, y + 3f, z + 5f)
            }
            if (nb > 0) desenhar(FlorestaBichos.malha, nb, 0f, 0f, 0f)
            }
            usar(progH)
        }
        for (i in Horta.tipo.indices) { val f = Horta.fase(i); if (f >= 0) camada(CasaMalhas.PLANTAS + Horta.tipo[i] * 2 + f, Horta.x[i], Horta.y[i], Horta.z[i]) }
        // casa de dois andares: sólidos de dois lados, com recorte onde esconderiam o personagem
        glUniform1f(uni("esc"), 1f)
        glUniform1f(uni("corta"), corta)
        camada(CasaMalhas.PAREDES)
        camada(CasaMalhas.ANDAR2)
        glUniform1f(uni("corta"), 0f)
        // o telhado (e o forro de cima) some quando se está no andar de cima com a câmera alta
        camada(CasaMalhas.TELHADO)
        if (Abertura.camera && !j.ilhaCasaRedonda) {
            frente.limpar(); Abertura.porta(frente); frenteBuf = frente.preencher(frenteBuf)
            frenteBuf?.let { desenhar(it, frente.n / 10, 0f, 0f, 0f) }
        }
        if (!j.ilhaCasaRedonda) {
            if (torreVer != j.torre.abre || torreBuf == null) {
                torreVer = j.torre.abre; torreMalha.limpar(); j.torre.folhas(torreMalha)
                torreBuf = torreMalha.preencher(torreBuf); torreN = torreMalha.n / 10
            }
            torreBuf?.let { desenhar(it, torreN, 0f, 0f, 0f) }
        }
        // folhas das portas da biblioteca: cada porta tem a sua malha, refeita só quando ela se mexe
        for (k in 0 until (if (j.ilhaCasaRedonda) 0 else Portas.N)) {
            if (portasVer[k] != Portas.ver[k] || portasBuf[k] == null) {
                portasVer[k] = Portas.ver[k]
                val pm = portasMalha[k]; pm.limpar(); montarPorta(pm, k)
                portasBuf[k] = pm.preencher(portasBuf[k]); nPortas[k] = pm.n / 10
            }
            portasBuf[k]?.let { if (nPortas[k] > 0) desenhar(it, nPortas[k], 0f, 0f, 0f) }
        }
        glUniform1f(uni("sombra"), 1f)
        fixa?.let { desenhar(it, nFixa, 0f, 0f, 0f) }
        if (nMovel > 0) { j.posPeca(pos); movel?.let { desenhar(it, nMovel, pos[0], pos[1], pos[2]) } }
        glUniform1f(uni("sombra"), 0f)
        glUniform1f(uni("ilhaCircular"), 0f); glUniform1f(uni("flOn"), 0f); glUniform1f(uni("tv"), 0f) // céu inteiro e parado
        if (!Diag.desligado(Diag.CEU)) ceu(vp, j.invVP, cam)
        glUniform1f(uni("ilhaCircular"), 0f); glUniform1f(uni("flOn"), 1f); glUniform1f(uni("tv"), seg)
    }

    /** transparentes: depois dos personagens, para a água cobrir as pernas de quem toma banho */
    fun veu(k: Float) = agua.veu(k)

    /** clarão do teletransporte */
    fun flash(k: Float) = agua.flash(k)

    /** transparentes da água e brilhos */
    fun drawTransparente(j: SalaJogo, vp: FloatArray, cam: FloatArray, skipGlassAlpha: Boolean = false) {
        if (j.ilhaCasaRedonda) return
        glBindVertexArray(0)
        // peixes antes da água, para a lâmina transparente passar por cima deles
        if (!j.ilhaCasaRedonda && !Diag.desligado(Diag.AGUA)) peixes.draw(vp, cam, tempo, j.assustaPeixes(susto))
        if (!j.ilhaCasaRedonda && !Diag.desligado(Diag.AGUA)) agua.draw(casa.vbo, casa.nvert, vp, cam, tempo, j.tpPulso, j.ilhaCasaRedonda)
        glUseProgram(prog); amarrarIlha()
        glBindVertexArray(0)
        glUniform1f(uni("ilhaCircular"), 0f)
        glUniform1f(uni("flOn"), 1f); glUniform2f(uni("fl"), Flutua.a(), Flutua.b())
        glUniform1f(uni("corta"), 0f); glUniform1f(uni("sombra"), 0f); glUniform1f(uni("esc"), 1f)
        glUniform1f(uni("modoVidro"), 0f)
        somar(true); camada(CasaMalhas.BRILHO); glUniform1f(uni("esc"), 0.45f); camada(CasaMalhas.VIDRO); glUniform1f(uni("esc"), 1f)
        glassAlphaTrianglesSubmitted = 0
        // ondinhas em volta de quem está na água
        if (!j.ilhaCasaRedonda && j.naAgua(pos)) {
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            val fase = ((tempo * 9f).toInt() % ondas.size)
            desenhar(ondas[fase].first, ondas[fase].second, pos[0], Casa.AGUA + 0.035f, pos[2])
        }
        somar(false)
        // O alpha real fica restrito ao código de material exclusivo da biblioteca.
        // Outros vidros e brilhos continuam no passe aditivo legado acima.
        if (!skipGlassAlpha) {
            glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
            glUniform1f(uni("modoVidro"), 1f); glUniform1f(uni("alphaVidro"), 0.28f)
            glassAlphaTrianglesSubmitted = casa.n[CasaMalhas.VIDRO] / 3
            camada(CasaMalhas.VIDRO)
        }
        glDepthMask(true); glDisable(GL_BLEND); glUniform1f(uni("modoVidro"), 0f)
    }
}

/** botões da sala por cima do jogo */
class SalaHud(c: Context, private val jogo: () -> SalaJogo?, private val jogoHud: View) : View(c) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private var botoes = emptyList<String>()
    init { Horta.abrir(c); Casa.abrir(c) }

    private fun rect(b: String, i: Int, n: Int): FloatArray = when {
        b == "Marcar" -> floatArrayOf(width * 0.38f, height * 0.78f, width * 0.62f, height * 0.95f)
        b == "Reiniciar" -> floatArrayOf(width * 0.20f, height * 0.03f, width * 0.37f, height * 0.13f)
        b == "Sair" -> floatArrayOf(width * 0.63f, height * 0.03f, width * 0.80f, height * 0.13f)
        b.startsWith("Plantar") -> floatArrayOf(width * (0.24f + 0.18f * i), height * 0.04f, width * (0.40f + 0.18f * i), height * 0.15f)
        n == 1 -> floatArrayOf(width * 0.37f, height * 0.04f, width * 0.63f, height * 0.15f)
        else -> floatArrayOf(width * 0.015f, height * (0.2f + 0.18f * i), width * 0.2f, height * (0.34f + 0.18f * i))
    }

    override fun onTouchEvent(e: MotionEvent): Boolean {
        val j = jogo() ?: return false
        if (j.noTelescopio) return toqueTelescopio(j, e)
        if (j.torre.dentro) return toqueGalaxia(j, e)
        if (e.actionMasked != MotionEvent.ACTION_DOWN) return j.sentado || botoes.isNotEmpty()
        for (i in botoes.indices) {
            val r = rect(botoes[i], i, botoes.size)
            if (e.x in r[0]..r[2] && e.y in r[1]..r[3]) {
                val b = botoes[i]
                j.cmds.add { when (b) { "Montar" -> j.montaria.montar(); "Descer" -> j.montaria.descer(); "Pousar" -> j.montaria.pousar(); "Usar telescópio" -> j.entrarTelescopio(); "Abrir a torre" -> j.torre.entrar(); "Jogar xadrez" -> j.sentar(); "Jogo da velha" -> j.entrarVelha(); "Marcar" -> j.marcar(); "Reiniciar" -> j.novaVelha(); "Sair" -> j.sairVelha(); "Novo jogo" -> j.novo(); "Plantar cenoura" -> j.plantar(0); "Plantar tomate" -> j.plantar(1); "Plantar abóbora" -> j.plantar(2); "Colher" -> j.colher(); "Desfazer" -> j.desfazer(); "Levantar" -> j.levantar(); "Abrir porta", "Fechar porta" -> j.alternarPorta(); else -> j.modo() } }
                return true
            }
        }
        if (!j.sentado) return false
        val nx = e.x / width * 2 - 1; val ny = 1 - e.y / height * 2
        j.cmds.add { j.tocar(nx, ny) }
        return true
    }

    // ---------- olhando pelo telescópio: arrastar mira, pinça ou + e − dão zoom ----------
    private var dedoA = -1; private var dedoB = -1
    private var ultX = 0f; private var ultY = 0f; private var pinca = 0f
    private var dedoZoom = -1
    private val escuro = android.graphics.Path()

    private fun botoesLente(): List<Pair<String, FloatArray>> {
        val w = width.toFloat(); val h = height.toFloat(); val t = h * 0.15f
        return listOf(
            "Sair" to floatArrayOf(w - t * 1.9f, h * 0.04f, w - t * 0.3f, h * 0.04f + t * 0.8f),
            "+" to floatArrayOf(w - t * 1.5f, h * 0.36f, w - t * 0.3f, h * 0.36f + t * 1.2f),
            "−" to floatArrayOf(w - t * 1.5f, h * 0.60f, w - t * 0.3f, h * 0.60f + t * 1.2f),
            "◀ Astro" to floatArrayOf(t * 0.3f, h * 0.80f, t * 2.1f, h * 0.95f),
            "Astro ▶" to floatArrayOf(w - t * 2.1f, h * 0.80f, w - t * 0.3f, h * 0.95f))
    }

    private var dedoG = -1; private var gx = 0f; private var gy = 0f
    /** dentro da torre: arrastar gira a vista; o botão "Sair" volta para a praça */
    private fun toqueGalaxia(j: SalaJogo, e: MotionEvent): Boolean {
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN -> {
                val r = rect("Sair da torre", 0, 1)
                if (e.x in r[0]..r[2] && e.y in r[1]..r[3]) { dedoG = -1; j.cmds.add { j.torre.sair() } }
                else { dedoG = e.getPointerId(0); gx = e.x; gy = e.y }
            }
            MotionEvent.ACTION_MOVE -> {
                val i = e.findPointerIndex(dedoG)
                if (i >= 0) {
                    val dx = (e.getX(i) - gx) / max(1, height) * 3f; val dy = (e.getY(i) - gy) / max(1, height) * 2f
                    gx = e.getX(i); gy = e.getY(i)
                    j.cmds.add { j.torre.arrastar(dx, dy) }
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> dedoG = -1
        }
        return true
    }

    private fun toqueTelescopio(j: SalaJogo, e: MotionEvent): Boolean {
        val i = e.actionIndex; val id = e.getPointerId(i)
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
                if (e.actionMasked == MotionEvent.ACTION_DOWN) { dedoA = -1; dedoB = -1; dedoZoom = -1; Telescopio.segurando = 0 }
                val x = e.getX(i); val y = e.getY(i)
                val b = botoesLente().firstOrNull { x >= it.second[0] && x <= it.second[2] && y >= it.second[1] && y <= it.second[3] }?.first
                when (b) {
                    "Sair" -> j.cmds.add { j.sairTelescopio() }
                    "+" -> { dedoZoom = id; Telescopio.segurando = 1 }
                    "−" -> { dedoZoom = id; Telescopio.segurando = -1 }
                    "◀ Astro" -> Telescopio.procurar(-1)
                    "Astro ▶" -> Telescopio.procurar(1)
                    else -> if (dedoA < 0) { dedoA = id; ultX = x; ultY = y }
                        else if (dedoB < 0) { dedoB = id; pinca = distDedos(e) }
                }
            }
            MotionEvent.ACTION_MOVE -> {
                val a = e.findPointerIndex(dedoA)
                if (dedoB >= 0) {
                    val d = distDedos(e)
                    if (d > 20f && pinca > 20f) Telescopio.aproximar(d / pinca)
                    pinca = d
                } else if (a >= 0) {
                    // um dedo atravessando a tela na vertical gira mais ou menos o que se vê (menos quanto mais zoom)
                    val grau = Telescopio.fov / max(1, height) * 1.4f
                    Telescopio.arrastar((e.getX(a) - ultX) * grau, -(e.getY(a) - ultY) * grau)
                    ultX = e.getX(a); ultY = e.getY(a)
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP, MotionEvent.ACTION_CANCEL -> {
                val tudo = e.actionMasked != MotionEvent.ACTION_POINTER_UP
                if (tudo || id == dedoZoom) { dedoZoom = -1; Telescopio.segurando = 0 }
                if (tudo) { dedoA = -1; dedoB = -1 }
                else if (id == dedoA || id == dedoB) {
                    // sobrou um dedo: ele continua mirando, sem salto
                    val resta = if (id == dedoA) dedoB else dedoA
                    dedoB = -1; dedoA = resta
                    val k = e.findPointerIndex(resta)
                    if (k >= 0) { ultX = e.getX(k); ultY = e.getY(k) }
                }
            }
        }
        return true
    }

    private fun distDedos(e: MotionEvent): Float {
        val a = e.findPointerIndex(dedoA); val b = e.findPointerIndex(dedoB)
        return if (a >= 0 && b >= 0) hypot(e.getX(a) - e.getX(b), e.getY(a) - e.getY(b)) else 0f
    }

    private fun desenharLente(c: Canvas) {
        val w = width.toFloat(); val h = height.toFloat()
        val cx = w / 2; val cy = h / 2; val r = min(h * 0.485f, w * 0.34f)
        escuro.reset(); escuro.fillType = android.graphics.Path.FillType.EVEN_ODD
        escuro.addRect(0f, 0f, w, h, android.graphics.Path.Direction.CW)
        escuro.addCircle(cx, cy, r, android.graphics.Path.Direction.CW)
        p.style = Paint.Style.FILL; p.color = 0xF205030E.toInt(); c.drawPath(escuro, p)
        p.style = Paint.Style.STROKE
        p.strokeWidth = h * 0.022f; p.color = 0xFFB98F45.toInt(); c.drawCircle(cx, cy, r, p)
        p.strokeWidth = h * 0.005f; p.color = 0xFFF2D58C.toInt(); c.drawCircle(cx, cy, r - h * 0.014f, p)
        // retículo, aberto no meio para não tapar o astro
        p.strokeWidth = h * 0.0025f; p.color = 0x80F2D58C.toInt()
        val a = r * 0.13f; val b = r * 0.3f
        c.drawLine(cx - b, cy, cx - a, cy, p); c.drawLine(cx + a, cy, cx + b, cy, p)
        c.drawLine(cx, cy - b, cx, cy - a, p); c.drawLine(cx, cy + a, cx, cy + b, p)
        p.style = Paint.Style.FILL; p.textAlign = Paint.Align.CENTER
        for ((nome, q) in botoesLente()) {
            p.color = 0xDD3B2D6B.toInt(); c.drawRoundRect(q[0], q[1], q[2], q[3], 30f, 30f, p)
            p.color = -1; p.textSize = if (nome.length == 1) h * 0.09f else h * 0.042f
            c.drawText(nome, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2 + p.textSize / 3, p)
        }
        val alvo = Telescopio.vendo()
        if (alvo != null) {
            p.setShadowLayer(8f, 0f, 2f, 0xFF000000.toInt())
            p.color = 0xFFFFE6A8.toInt(); p.textSize = h * 0.062f; c.drawText(alvo.nome, cx, cy + r * 0.68f, p)
            p.color = -1; p.textSize = h * 0.036f; c.drawText(alvo.detalhe, cx, cy + r * 0.68f + h * 0.055f, p)
            p.clearShadowLayer()
        }
        p.textAlign = Paint.Align.LEFT; p.color = 0xFFD8D0F0.toInt(); p.textSize = h * 0.042f
        val rumo = ((Telescopio.az % 360f) + 360f) % 360f
        c.drawText("Zoom ${String.format(java.util.Locale.US, "%.1f", Telescopio.zoom)}×", h * 0.04f, h * 0.09f, p)
        c.drawText("Giro ${rumo.roundToInt()}°", h * 0.04f, h * 0.15f, p)
        c.drawText("Altura ${Telescopio.el.roundToInt()}°", h * 0.04f, h * 0.21f, p)
        p.textAlign = Paint.Align.CENTER
        p.textSize = h * 0.032f; p.color = 0x99FFFFFF.toInt()
        c.drawText("arraste para mirar · pinça para zoom", cx, h * 0.075f, p)
    }

    override fun onDraw(c: Canvas) {
        CrashCasa.erro?.let { e ->
            p.color = 0xEE200000.toInt(); c.drawRect(0f, 0f, width.toFloat(), height.toFloat(), p)
            p.color = -1; p.textAlign = Paint.Align.LEFT; p.textSize = height * 0.028f
            e.lines().take(28).forEachIndexed { i, l -> c.drawText(l.take(90), width * 0.03f, height * (0.06f + i * 0.033f), p) }
            postInvalidateDelayed(500); return
        }
        val j = jogo()
        jogoHud.visibility = if (j != null && (j.sentado || j.noTelescopio || j.torre.dentro || j.torre.abrindo)) INVISIBLE else VISIBLE
        if (j != null && j.noTelescopio) { desenharLente(c); postInvalidateOnAnimation(); return }
        botoes = when {
            j == null -> emptyList()
            j.montaria.fase == Montaria.Fase.MONTADO && j.montaria.voando -> listOf("Pousar")
            j.montaria.fase == Montaria.Fase.MONTADO -> if (j.montaria.podeDescer) listOf("Descer") else emptyList()
            j.montaria.ativo -> emptyList()
            j.fase == SalaJogo.Fase.ANDANDO && j.montaria.podeMontar -> listOf("Montar")
            j.fase == SalaJogo.Fase.SENTADO -> listOf("Novo jogo", "Desfazer", if (Partida.contraPc) "Contra: PC" else "2 jogadores", "Levantar")
            j.velha -> listOf("Marcar", "Reiniciar", "Sair")
            j.torre.dentro -> listOf("Sair da torre")
            j.torre.abrindo -> emptyList()
            j.fase == SalaJogo.Fase.ANDANDO && j.torre.perto -> listOf("Abrir a torre")
            j.fase == SalaJogo.Fase.ANDANDO && j.pertoTel -> listOf("Usar telescópio")
            j.fase == SalaJogo.Fase.ANDANDO && j.perto -> listOf("Jogar xadrez")
            j.fase == SalaJogo.Fase.ANDANDO && j.pertoVelha -> listOf("Jogo da velha")
            j.fase == SalaJogo.Fase.ANDANDO && j.pertoPorta >= 0 -> listOf(if (Portas.alvo[j.pertoPorta] > 0.5f) "Fechar porta" else "Abrir porta")
            j.fase == SalaJogo.Fase.ANDANDO && j.canteiro >= 0 -> when (Horta.fase(j.canteiro)) {
                -1 -> Horta.NOMES.map { "Plantar $it" }; 1 -> listOf("Colher"); else -> emptyList() }
            else -> emptyList()
        }
        p.textAlign = Paint.Align.CENTER; p.textSize = height * 0.045f
        if (j != null && j.montaria.fase == Montaria.Fase.MONTADO) {
            p.color = -1; p.textSize = height * 0.032f
            val dica = if (j.montaria.voando) "Analógico: voar  ·  segure PULAR: subir (parado: em espiral)  ·  segure AGACHAR: descer"
                else "Analógico: guiar  ·  PULAR: saltar  ·  SEGURE PULAR: voar  ·  AGACHAR (parado): empinar"
            c.drawText(dica, width / 2f, height * 0.19f, p)
            p.textSize = height * 0.045f
        }
        for (i in botoes.indices) {
            val r = rect(botoes[i], i, botoes.size)
            p.color = 0xDD3B2D6B.toInt(); c.drawRoundRect(r[0], r[1], r[2], r[3], 30f, 30f, p)
            p.color = -1; c.drawText(botoes[i], (r[0] + r[2]) / 2, (r[1] + r[3]) / 2 + p.textSize / 3, p)
        }
        if (j != null && (j.sentado || j.velhaK > 0f)) { p.color = -1; p.textSize = height * (if (j.velha) 0.045f else 0.06f); c.drawText(j.status, width / 2f, height * 0.09f, p) }
        val q = j?.canteiro ?: -1
        if (j != null && j.fase == SalaJogo.Fase.ANDANDO && q >= 0) {
            val fz = Horta.fase(q)
            val s = if (fz == 0) "${Horta.NOMES[Horta.tipo[q]]} crescendo: ${Horta.falta(q)} s" else if (fz == 1) "${Horta.NOMES[Horta.tipo[q]]} no ponto!  ·  colhidos: ${Horta.colhidos}" else "Canteiro vazio  ·  colhidos: ${Horta.colhidos}"
            p.color = -1; p.textSize = height * 0.042f; c.drawText(s, width / 2f, height * 0.21f, p)
        }
        postInvalidateDelayed(50)
    }
}
