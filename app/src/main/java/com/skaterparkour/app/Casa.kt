package com.skaterparkour.app

import android.content.Context
import android.content.SharedPreferences
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

/** rede de segurança do mapa da casa: erro vira texto na tela + arquivo, em vez de fechar o jogo */
object CrashCasa {
    @Volatile var erro: String? = null; private set
    fun registrar(c: Context?, onde: String, t: Throwable) {
        val txt = "ERRO no mapa da casa ($onde):\n" + t.stackTraceToString().take(3000)
        erro = txt
        try { c?.let { java.io.File(it.getExternalFilesDir(null), "erro-casa.txt").writeText(txt) } } catch (_: Throwable) {}
        android.util.Log.e("CrashCasa", txt)
    }
}

/** O reino mágico no espaço: a casa numa ilha alta no centro, ligada por pontes de arco-íris à cachoeira,
 * aos cristais, à estufa e ao observatório. A malha vem de assets/g/casa.bin e as colisões de CasaDados.kt
 * (tools/casa/gen_casa.py + reino.py). */
object Casa {
    /** altura da ilha da casa (a mais alta do reino; as pontes descem dela) */
    const val BASE = CasaDados.BASE
    /** piso do andar de cima */
    const val UP = BASE + 3.4f
    // escada de dentro: sobe no sentido +z, de SZ0 (pé) até SZ1 (topo), encostada na parede leste
    private const val SX0 = 4.0f; private const val SX1 = 6.0f; private const val SZ0 = -3.1f; private const val SZ1 = 2.0f
    /** raio do corpo contra paredes e móveis */
    private const val RAIO = 0.17f
    // v130: a casa foi girada 90 graus e levada para o canto oeste (frente para leste). A lógica de dentro da casa segue no
    // referencial original dela (lx, lz); OBS, CAM e AREAS1 já vêm no mundo.
    private const val CAX = -17.5f; private const val CAZ = -4.0f
    private fun lx(x: Float, z: Float): Float = z - CAZ - 2f
    private fun lz(x: Float, z: Float): Float = 1f + CAX - x

    /** plataformas andáveis (x0, x1, z0, z1, y): milhares de entradas, vêm de assets/g/plataformas.bin
     *  (gerado por tools/casa/gen_casa.py). Como literal no CasaDados.kt estourava o limite de
     *  bytecode do inicializador do objeto e o build quebrava (v117). */
    @Volatile private var plataformas = FloatArray(0)

    /** carrega as plataformas do asset (idempotente; chamado na abertura do app e da sala) */
    fun abrir(c: Context) {
        Jardins.carregar(c)
        Floresta.carregar(c)
        if (plataformas.isNotEmpty()) return
        val bytes = c.assets.open("g/plataformas.bin").use { it.readBytes() }
        val buf = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val n = buf.int
        val arr = FloatArray(n * 5)
        buf.asFloatBuffer().get(arr)
        plataformas = arr
    }

    private fun degrau(z: Float): Float = if (z < SZ0) BASE else BASE + min(17, floor((z - SZ0) / Escada.PISADA).toInt() + 1) * 0.2f

    /** escadas da casa e da biblioteca, para as animações */
    val escadas: List<Escada> by lazy {
        val e = CasaDados.BIB_ESC
        listOf(
            EscadaReta(1f + CAX - SZ0, 5f + CAZ + 2f, -1f, 0f, BASE, 17, 0.2f, 1f),
            EscadaCurva(BCX, BCZ, e[0], e[2], { x, z -> raioBib(x, z) - 1.4f }, 0f, 45, 0.2f, 1.35f)) + escadasIlha
    }

    /** escadas da ilha (platô e caracol do observatório), vindas do gerador */
    private val escadasIlha: List<Escada> by lazy {
        val t = CasaDados.ILHA_ESC
        (t.indices step 9).map { i ->
            val n = t[i + 6].toInt()
            if (t[i] == 0f) EscadaReta(t[i + 1], t[i + 2], t[i + 3], t[i + 4], t[i + 5], n, t[i + 7], t[i + 8])
            else { val rm = t[i + 4]; EscadaCurva(t[i + 1], t[i + 2], t[i + 3], rm, { _, _ -> rm }, t[i + 5], n, t[i + 7], t[i + 8], 1f) }
        }
    }
    private val escIlhaQ = FloatArray(2)

    /** altura exata do degrau (ou patamar) da ilha sob os pés; NaN fora das escadas */
    private fun degrauIlha(x: Float, z: Float, y: Float): Float {
        for (e in escadasIlha) {
            e.local(x, z, escIlhaQ)
            if (escIlhaQ[0] < 0f || escIlhaQ[0] > e.len || abs(escIlhaQ[1]) > e.halfW) continue
            val d = e.degrau(escIlhaQ[0])
            if (abs(d - y) <= 1f) return d
        }
        return Float.NaN
    }

    /** existe piso do andar de cima em (x, z)? quartos, corredor e sacada; o vão da escada é vazado */
    private fun pisoCima(wx: Float, wz: Float): Boolean {
        val x = lx(wx, wz); val z = lz(wx, wz)
        if (z < -6.3f) return x > -10.3f && x < 6.3f && z > -10f      // sacada
        if (x < -10f || x > 6f || z > 8f) return false
        if (x > SX0 && z > -2f && z < 1.9f) return false              // vão da escada
        return true
    }

    // ilha da cachoeira (mesmos números de tools/casa/cachoeira.py)
    private const val CCX = CasaDados.CCX; private const val CCZ = CasaDados.CCZ; private const val CA = CasaDados.CA; private const val CB = CasaDados.CB
    /** nível da água das lagoas e do rio */
    const val AGUA = -0.12f
    private const val RIO_W = CasaDados.RIO_W; private const val RIO_D = CasaDados.RIO_D; private const val RIO_S = CasaDados.RIO_S

    /** a água da ilha da cachoeira como piscina de nado: máscara onde o chão fica abaixo do nível */
    fun piscina(): Pool {
        val cel = 0.25f; val ox = -30f; val oz = -72f; val nx = 280; val nz = 616   // v37: o rio inteiro, desde a lagoa do portal
        val bits = BooleanArray(nx * nz) { i ->
            val x = ox + (i % nx + 0.5f) * cel; val z = oz + (i / nx + 0.5f) * cel
            // a bacia e as rochas ao pé do portal não são água de nado
            val rocha = ((x - 4f) / 4.8f) * ((x - 4f) / 4.8f) + ((z + 69f) / 3.9f) * ((z + 69f) / 3.9f) < 1f
            !rocha && leito(x, z) < AGUA - 0.02f
        }
        return Pool("cachoeira", ox, ox + nx * cel, oz, oz + nz * cel, floatArrayOf(0f, RIO_D, 1f, RIO_D), AGUA,
            respawnX = CasaDados.RESP_X, respawnZ = CasaDados.RESP_Z, mask = WaterMask(ox, oz, cel, nx, nz, bits), fundo = { x, z -> leito(x, z) })
    }

    private fun suave(t: Float): Float { val s = t.coerceIn(0f, 1f); return s * s * (3f - 2f * s) }

    /** profundidade do chão (<= 0) na ilha da cachoeira: a mesma conta de leito() no gerador */
    fun leito(x: Float, z: Float): Float {
        // cratera funda + rio reto até a borda (mesma conta de tools/casa/ilha_nova.py)
        var d = 12f * suave((15f - hypot(x - 22f, z - 40f)) / 2.6f)
        if (z > 40f && z < RIO_FIM) d = max(d, 1.8f * suave((3.8f - abs(x - 22f)) / 1.2f))
        val dc = distCanal(x, z)
        if (dc < 0.1f) d = max(d, RioDados.FUNDO_TUNEL * suave((0.05f - dc) / 0.1f))   // v166: o nado acaba na borda visual da água do canal (antes a faixa de 0,8 m deixava nadar sobre a margem de pedra)
        d = max(d, RioDados.prof(x, z))   // v37: o rio da ilha, fundo
        return -d
    }
    private const val RIO_FIM = 76.70f
    fun naAgua(x: Float, z: Float): Boolean = !Arena.somentePlataformaCasa && (hypot(x - 22f, z - 40f) < 15.5f || (abs(x - 22f) < 3.8f && z > 40f && z < RIO_FIM) || distCanal(x, z) < 0.3f || RioDados.prof(x, z) > 0.15f)

    /** v157: distância (com sinal) até a borda da água do túnel e do canal (CasaDados.CANAL = x, z, meia largura); < 0 = dentro d'água */
    fun distCanal(x: Float, z: Float): Float {
        if (x < 3f || x > 24f || z < -29f || z > 37f) return 99f
        val c = CasaDados.CANAL
        var best = 99f
        var i = 0
        while (i + 5 < c.size) {
            val ax = c[i]; val az = c[i + 1]; val ah = c[i + 2]
            val dx = c[i + 3] - ax; val dz = c[i + 4] - az
            val t = (((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz + 1e-9f)).coerceIn(0f, 1f)
            val d = hypot(x - ax - t * dx, z - az - t * dz) - (ah + (c[i + 5] - ah) * t)
            if (d < best) best = d
            i += 3
        }
        return best
    }

    // ilhas novas do reino (CRIS, ESTU, OBS): centro e altura do topo em CasaDados.ILHAS, contorno em FORMA_*
    private val FORMAS = arrayOf(CasaDados.FORMA_CRIS, CasaDados.FORMA_ESTU, CasaDados.FORMA_OBS)
    private fun medidaNova(i: Int, x: Float, z: Float): Float {
        val d = CasaDados.ILHAS
        return medidaTab(FORMAS[i], d[i * 3], d[i * 3 + 1], x, z)
    }

    /** altura da ponte de arco-íris em (x, z), ou VAZIO se não estiver sobre nenhuma (a mesma conta de reino.py) */
    fun alturaPonte(x: Float, z: Float): Float {
        val p = CasaDados.PONTES
        var i = 0
        while (i < p.size) {
            val ax = p[i]; val az = p[i + 1]; val ay = p[i + 2]
            val dx = p[i + 3] - ax; val dz = p[i + 4] - az; val by = p[i + 5]
            val t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)
            if (t in -0.02f..1.02f) {
                val lat = hypot(x - ax - t * dx, z - az - t * dz)
                if (lat <= p[i + 7] / 2f + 0.12f) {
                    val tt = t.coerceIn(0f, 1f)
                    val s = sin(PI.toFloat() * tt)
                    return ay + (by - ay) * suave(tt) + p[i + 6] * s * s
                }
            }
            i += 8
        }
        return VAZIO
    }

    /** altura da plataforma (degrau, mirante, terraço da torre) em (x, z), ou VAZIO */
    private fun alturaPlataforma(x: Float, z: Float, y: Float = Float.NaN): Float {
        if (Arena.somentePlataformaCasa) {
            return if (PlataformaCasa.dentro(x, z)) Lago.chao(x, z) else if (DequeLago.em(x, z)) BASE else VAZIO
        }
        if (!y.isNaN()) { val d = degrauIlha(x, z, y); if (!d.isNaN()) return d }
        val p = plataformas
        var h = VAZIO; var alcance = VAZIO; var i = 0
        while (i < p.size) {
            if (x >= p[i] && x <= p[i + 1] && z >= p[i + 2] && z <= p[i + 3]) {
                h = max(h, p[i + 4])
                // pisos empilhados (escada em caracol e mirante sobre a praça): vale o mais alto ao alcance dos pés
                if (!y.isNaN() && p[i + 4] <= y + 1.0f) alcance = max(alcance, p[i + 4])
            }
            i += 5
        }
        return if (alcance > VAZIO) alcance else h
    }

    private fun chaoFora(x: Float, z: Float, y: Float): Float {
        // v116 (ilha do Meshy): o chão é a grade de plataformas amostrada da malha real
        var h = VAZIO
        // plataforma só conta se estiver ao alcance dos pés (senão o topo viraria chão de quem passa embaixo);
        // degrau de até 1 m: os degraus da escadaria espiral do modelo são altos
        val pl = alturaPlataforma(x, z, y)
        if (pl > VAZIO && (y.isNaN() || pl <= y + 1.0f)) h = max(h, pl)
        if (naAgua(x, z) && (pl <= VAZIO || (!y.isNaN() && y < pl - 0.8f))) h = max(h, leito(x, z))   // fundo da cratera (nado)
        return h
    }

    // ---- v136: biblioteca no miolo do platô (parede redonda, duas portas, mezanino na metade sul) ----
    private const val BCX = 44f
    private const val BCZ = 17f

    /** raio da parede de dentro na direção de (x, z) */
    private fun raioBib(x: Float, z: Float): Float {
        val t = CasaDados.BIB_R
        var f = atan2(z - BCZ, x - BCX) / (2f * PI.toFloat()) * t.size
        if (f < 0f) f += t.size
        val i = f.toInt() % t.size; val a = f - f.toInt()
        return t[i] * (1f - a) + t[(i + 1) % t.size] * a
    }

    /** índice (em BIB_PORTAS) da porta em cujo vão (x, y, z) está, ou -1 */
    private fun portaBib(x: Float, y: Float, z: Float, folga: Float): Int {
        val p = CasaDados.BIB_PORTAS
        var i = 0
        while (i < p.size) {
            val dx = x - p[i]; val dz = z - p[i + 1]
            val u = dx * p[i + 2] + dz * p[i + 3]; val v = -dx * p[i + 3] + dz * p[i + 2]
            if (u > -2.5f && u < CasaDados.BIB_MEDIDAS[0] + 1f && abs(v) < p[i + 4] + folga && y > p[i + 5] - 0.6f && y < p[i + 5] + p[i + 6]) return i
            i += 7
        }
        return -1
    }

    /** o ponto está no vão de uma porta que está aberta (porta fechada é parede) */
    private fun portaAberta(x: Float, y: Float, z: Float, folga: Float): Boolean {
        val i = portaBib(x, y, z, folga)
        return i >= 0 && Portas.livre(i / 7)
    }

    /** dentro do contorno de fora do platô e abaixo do forro (salão, parede ou vão das portas) */
    private fun noMioloBib(x: Float, y: Float, z: Float, folga: Float): Boolean =
        y < CasaDados.BIB_MEDIDAS[2] - 0.3f && hypot(x - BCX, z - BCZ) <= raioBib(x, z) + CasaDados.BIB_MEDIDAS[0] + folga

    /** piso da biblioteca mais alto ao alcance dos pés: térreo, mezanino ou degrau; VAZIO fora dela */
    private fun pisoBib(x: Float, z: Float, y: Float): Float {
        if (y < -1f || !noMioloBib(x, y, z, 0f)) return VAZIO
        var h = 0f
        val m = CasaDados.BIB_MEDIDAS
        if (m[1] <= y + 0.45f && z < m[3] && (hypot(x - BCX, z - BCZ) <= raioBib(x, z) || portaBib(x, y, z, 0f) >= 0)) h = m[1]
        // escada curva: degraus calculados (as caixas de BIB_PLAT se sobrepõem e adiantariam o degrau)
        val esc = escadas[1]
        val q = FloatArray(2); esc.local(x, z, q)
        if (q[0] >= 0f && q[0] <= esc.len && abs(q[1]) <= esc.halfW) { val d = esc.degrau(q[0]); if (d <= y + 0.45f) h = max(h, d) }
        return h
    }

    /** a parede redonda: sólida no chão e no ar; só se passa pelas portas */
    private fun paredeBib(f: Fighter) {
        if (f.y >= CasaDados.BIB_MEDIDAS[2] - 0.3f || f.y < -1.5f) return
        val dx = f.x - BCX; val dz = f.z - BCZ
        val rho = hypot(dx, dz)
        val dentro = raioBib(f.x, f.z) - 0.6f                       // as estantes ocupam 0,6 m
        val fora = raioBib(f.x, f.z) + CasaDados.BIB_MEDIDAS[0] + RAIO
        if (rho <= dentro || rho >= fora) return
        val i = portaBib(f.x, f.y, f.z, 0.45f)
        if (i >= 0 && Portas.livre(i / 7)) {                        // no vão com a porta aberta: só segura nas ombreiras
            val p = CasaDados.BIB_PORTAS
            val qx = f.x - p[i]; val qz = f.z - p[i + 1]
            val u = qx * p[i + 2] + qz * p[i + 3]
            val v = (-qx * p[i + 3] + qz * p[i + 2]).coerceIn(-(p[i + 4] - RAIO), p[i + 4] - RAIO)
            f.x = p[i] + u * p[i + 2] - v * p[i + 3]; f.z = p[i + 1] + u * p[i + 3] + v * p[i + 2]
            return
        }
        val novo = if (rho < (dentro + fora) * 0.5f) dentro else fora
        val k = novo / max(rho, 0.01f)
        f.x = BCX + dx * k; f.z = BCZ + dz * k
    }

    // ---------- voo do unicórnio ----------
    /** piso sólido para o unicórnio em (x, z), considerando plataformas até `alcance` acima de y; VAZIO se for o espaço aberto */
    fun pisoVoo(x: Float, z: Float, y: Float, alcance: Float): Float {
        var h = altura(x, z, y + alcance - 1f)
        // por cima do telhado da casa o piso é o telhado (nunca "atravessa" para o andar de cima)
        if (y > BASE + 5f && dentro(x, z)) h = max(h, BASE + 6.6f)
        return h
    }

    /** a plataforma mais baixa acima de `lim` em (x, z): o teto de quem voa por baixo dela (ou um valor enorme) */
    fun tetoVoo(x: Float, z: Float, lim: Float): Float {
        val p = plataformas
        var t = 1000f; var i = 0
        while (i < p.size) {
            if (p[i + 4] > lim && p[i + 4] < t && x >= p[i] && x <= p[i + 1] && z >= p[i + 2] && z <= p[i + 3]) t = p[i + 4]
            i += 5
        }
        return t
    }

    /** ponto de plataforma mais perto de (x, z), para o unicórnio pousar com segurança: x, y, z em out */
    fun pousoPerto(x: Float, z: Float, y: Float, out: FloatArray): Boolean {
        val p = plataformas
        var melhor = Float.MAX_VALUE; var i = 0
        while (i < p.size) {
            if (p[i + 4] <= y + 1f) {
                // um passo para dentro da borda, para as quatro patas caberem
                val mx = min(0.6f, (p[i + 1] - p[i]) / 2f); val mz = min(0.6f, (p[i + 3] - p[i + 2]) / 2f)
                val px = x.coerceIn(p[i] + mx, p[i + 1] - mx); val pz = z.coerceIn(p[i + 2] + mz, p[i + 3] - mz)
                val d = hypot(px - x, pz - z) + (y - p[i + 4]) * 0.15f
                if (d < melhor && !(naAgua(px, pz) && p[i + 4] < 0.05f)) { melhor = d; out[0] = px; out[1] = p[i + 4]; out[2] = pz }
            }
            i += 5
        }
        return melhor < Float.MAX_VALUE
    }

    /** no ar: não atravessa paredes, lajes, telhado nem a parede redonda da biblioteca. O corpo é uma esfera de raio r em (x, y + h, z). */
    fun paredesVoo(f: Fighter, h: Float, r: Float) {
        val c = CasaDados.CAM
        var i = 0
        while (i < c.size) {
            val x0 = c[i] - r; val x1 = c[i + 1] + r; val y0 = c[i + 2] - r; val y1 = c[i + 3] + r; val z0 = c[i + 4] - r; val z1 = c[i + 5] + r
            val cy = f.y + h
            if (f.x > x0 && f.x < x1 && cy > y0 && cy < y1 && f.z > z0 && f.z < z1) {
                val a = f.x - x0; val b = x1 - f.x; val d = cy - y0; val e = y1 - cy; val g = f.z - z0; val k = z1 - f.z
                val m = min(min(min(a, b), min(d, e)), min(g, k))
                if (m == e) f.y = y1 - h else if (m == a) f.x = x0 else if (m == b) f.x = x1 else if (m == g) f.z = z0 else if (m == k) f.z = z1 else f.y = y0 - h
            }
            i += 6
        }
        paredeBib(f)
    }

    /** dentro da biblioteca: câmera de dentro de casa */
    fun naBiblioteca(x: Float, y: Float, z: Float): Boolean =
        y > -1f && y < CasaDados.BIB_MEDIDAS[2] && hypot(x - BCX, z - BCZ) < raioBib(x, z)

    /** biblioteca ou junto dela: aqui o pulo é o normal (o lunar atravessaria o mezanino) */
    fun pertoDaBiblioteca(x: Float, y: Float, z: Float): Boolean = y > -1f && noMioloBib(x, y, z, 1.5f)

    /** altura do chão em (x, z) para quem está com os pés em y (sem y: só o terreno de fora) */
    fun altura(x: Float, z: Float, y: Float = Float.NaN): Float {
        if (!emIlha(x, z) && !(y > UP - 1f && !lunar)) return VAZIO
        var h = chaoFora(x, z, y)
        if (y.isNaN()) return h
        if (!Arena.somentePlataformaCasa) h = max(h, pisoBib(x, z, y))
        val ax = lx(x, z); val az = lz(x, z)
        if (ax >= SX0 - 0.05f && ax <= SX1 && az >= SZ0 && az <= SZ1) { val s = degrau(az); if (s <= y + 0.35f) h = max(h, s) }
        if (!lunar && UP <= y + 0.35f && pisoCima(x, z)) h = max(h, UP)
        return h
    }

    /** x, y: o personagem está dentro da casca da casa, já no andar de cima? (o telhado sai da frente da câmera) */
    fun noAndarDeCima(x: Float, y: Float, z: Float): Boolean { val a = lx(x, z); val b = lz(x, z); return !lunar && y > UP - 1f && a > -10.5f && a < 6.5f && b > -10.5f && b < 8.5f }

    // ilha de cima (superelipse, igual à do gerador) e áreas extras do térreo
    private const val ICX = CasaDados.HCX; private const val ICZ = CasaDados.HCZ; private const val IEXP = 4.5f
    private const val ILIM = 0.85f
    private const val TAU = 6.2831855f
    /** raio do contorno orgânico da ilha no ângulo phi (a mesma tabela e a mesma conta de tools/casa/forma.py) */
    private fun raioIlha(t: FloatArray, phi: Float): Float {
        val n = t.size
        val u = (((phi % TAU) + TAU) % TAU) / TAU * n
        val i = u.toInt(); val f = u - i
        val p0 = t[(i - 1 + n) % n]; val p1 = t[i % n]; val p2 = t[(i + 1) % n]; val p3 = t[(i + 2) % n]
        return 0.5f * (2f * p1 + (-p0 + p2) * f + (2f * p0 - 5f * p1 + 4f * p2 - p3) * f * f + (-p0 + 3f * p1 - 3f * p2 + p3) * f * f * f)
    }
    private fun medidaTab(t: FloatArray, cx: Float, cz: Float, x: Float, z: Float): Float {
        val dx = x - cx; val dz = z - cz
        return (hypot(dx, dz) / raioIlha(t, atan2(dz, dx))).pow(IEXP)
    }
    private fun medidaIlha(x: Float, z: Float): Float = medidaTab(CasaDados.FORMA_CASA, ICX, ICZ, x, z)
    private fun medidaCach(x: Float, z: Float): Float = medidaTab(CasaDados.FORMA_CACH, CCX, CCZ, x, z)
    private val AREAS0 = emptyArray<FloatArray>()
    private val AREAS1 = arrayOf(
        floatArrayOf(-24.2f, -10.8f, -11.7f, 3.7f),       // andar de cima (quartos, corredor, escritório)
        floatArrayOf(-10.85f, -10.15f, -8.3f, -5.7f),     // porta de vidro da sacada
        floatArrayOf(-10.2f, -6.75f, -11.95f, 3.95f))     // sacada

    // ---- portais de chão: pisar em um leva o personagem ao outro (ver Game.portalTick) ----
    const val PAD_R = 0.95f          // raio do portal de chão: pisou dentro, teletransporta
    const val VOO_T = 1.7f           // tempo de voo entre as ilhas (s)
    /** true enquanto o personagem voa entre as ilhas: o jogo não o prende às bordas */
    @Volatile var voo = false
    /** v104: sem portais (as ilhas se cruzam pulando). true devolve os portais de teleporte (e rode o gerador com PORTAIS = True) */
    const val PORTAIS = false
    /** no ar: pode passar da borda da ilha (pulo entre ilhas); no chão a borda segue sendo parede */
    @Volatile var noAr = false
    /** v107: pulo lunar lançado do chão lá fora. Mesmo bem alto, o personagem NÃO está no andar de cima (nada de prender nem de pousar no piso de cima) */
    @Volatile var lunar = false
    /** v107: pulo lançado da sacada do andar de cima. Enquanto está no ar, a borda da sacada não o prende (dá para saltar da varanda) */
    @Volatile var saida = false
    /** em cima da sacada (andar de cima, do lado de fora da porta de vidro)? */
    fun naSacada(x: Float, y: Float, z: Float): Boolean { val a = lx(x, z); val b = lz(x, z); return y > UP - 1f && b < -6.4f && a > -10.4f && a < 6.4f }
    const val VAZIO = -80f
    /** o ponto (x, z) tem chão de ilha (térreo)? fora disso é o espaço vazio */
    fun emIlha(x: Float, z: Float): Boolean {
        if (Arena.somentePlataformaCasa) return PlataformaCasa.dentro(x, z) || DequeLago.em(x, z)
        if (alturaPlataforma(x, z) > VAZIO) return true
        if (naAgua(x, z)) return true   // cratera/lagoa
        if (noMioloBib(x, 0f, z, 0f)) return true   // biblioteca
        val a = lx(x, z); val b = lz(x, z)
        return a > -11f && a < 7f && b > -7f && b < 9f   // casca da casa
    }
    /** 0 = plataforma da cachoeira, 1 = plataforma da casa, -1 = não está em nenhuma */
    fun padPerto(x: Float, z: Float): Int {
        if (!PORTAIS) return -1
        if (hypot(x - CasaDados.PAD_AX, z - CasaDados.PAD_AZ) < PAD_R) return 0
        if (hypot(x - CasaDados.PAD_BX, z - CasaDados.PAD_BZ) < PAD_R) return 1
        return -1
    }
    fun padDestinoX(i: Int) = if (i == 0) CasaDados.PAD_BX else CasaDados.PAD_AX
    fun padDestinoZ(i: Int) = if (i == 0) CasaDados.PAD_BZ else CasaDados.PAD_AZ

    /** tira o personagem de dentro das paredes e dos móveis e não deixa passar das bordas */
    fun prender(f: Fighter) {
        if (voo) return
        if (Arena.somentePlataformaCasa && !noAr) {
            val dx = f.x - PlataformaCasa.CENTRO_X; val dz = f.z - PlataformaCasa.CENTRO_Z
            val d = hypot(dx, dz); val angulo = atan2(dz, dx)
            val limite = PlataformaCasa.raio(angulo) - RAIO - 0.04f
            if (d > limite && d > 1e-4f && !DequeLago.prender(f)) { f.x = PlataformaCasa.CENTRO_X + dx / d * limite; f.z = PlataformaCasa.CENTRO_Z + dz / d * limite }
        }
        // Ilha da Casa: os dois pilares do arco na entrada sul
        if (Arena.somentePlataformaCasa && f.y < BASE + 4.4f) for (lado in intArrayOf(-1, 1)) {
            val cx = PlataformaCasa.ARCO_X + lado * 2.08f
            val x0 = cx - 0.63f - RAIO; val x1 = cx + 0.63f + RAIO
            val z0 = PlataformaCasa.ARCO_Z - 0.5f - RAIO; val z1 = PlataformaCasa.ARCO_Z + 0.45f + RAIO
            if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                val e = f.x - x0; val d = x1 - f.x; val perto = f.z - z0; val longe = z1 - f.z
                val m = min(min(e, d), min(perto, longe))
                if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == perto) f.z = z0 else f.z = z1
            }
        }
        // só é "andar de cima" dentro da área da casa e abaixo do telhado (antes, qualquer voo alto caía lá dentro)
        val fa = lx(f.x, f.z); val fb = lz(f.x, f.z)
        val cima = f.y > UP - 1f && f.y < BASE + 6.6f && !lunar && fa > -11f && fa < 7f && fb > -10.4f && fb < 8.8f
        // por baixo da escada não se entra (ela é maciça): sai pelo lado do fundo
        if (!cima && fa > SX0 - 0.1f && fa < SX1 + 0.3f && fb > SZ0 - 0.1f && fb < SZ1 && f.y < degrau(fb) - 0.7f) f.x = 1f + CAX - (SZ1 + 0.2f)
        if (!Arena.somentePlataformaCasa) {
        // v134: paredes, muretas e móveis da biblioteca (caixas 3D; valem no chão e no ar)
        paredeBib(f)
        if (hypot(f.x - BCX, f.z - BCZ) < 30f) {
            val q = CasaDados.BIB
            var i = 0
            while (i < q.size) {
                if (f.y + 1.2f > q[i + 4] && f.y < q[i + 5] - 0.35f) {
                    val x0 = q[i] - RAIO; val x1 = q[i + 1] + RAIO; val z0 = q[i + 2] - RAIO; val z1 = q[i + 3] + RAIO
                    if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                        val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
                        val m = min(min(e, d), min(c, g))
                        if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
                    }
                }
                i += 6
            }
        }
        }
        // jardins: vasos, lanternas, carrinhos... (dá para pular por cima do que é baixo)
        if (!Arena.somentePlataformaCasa && f.y > BASE - 1f) {
            val j = Jardins.colisao
            var i = 0
            while (i < j.size) {
                if (f.y < j[i + 4]) {
                    val x0 = j[i] - RAIO; val x1 = j[i + 1] + RAIO; val z0 = j[i + 2] - RAIO; val z1 = j[i + 3] + RAIO
                    if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                        val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
                        val m = min(min(e, d), min(c, g))
                        if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
                    }
                }
                i += 5
            }
        }
        // floresta do térreo: troncos, cercas, pedras... (só no mapa MINHA CASA)
        if (!Arena.somentePlataformaCasa && f.y > -1f && f.y < 6f) {
            val j = Floresta.colisao
            var i = 0
            while (i < j.size) {
                if (f.y < j[i + 4]) {
                    val x0 = j[i] - RAIO; val x1 = j[i + 1] + RAIO; val z0 = j[i + 2] - RAIO; val z1 = j[i + 3] + RAIO
                    if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                        val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
                        val m = min(min(e, d), min(c, g))
                        if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
                    }
                }
                i += 5
            }
        }
        val piso = altura(f.x, f.z, f.y)
        val o = CasaDados.OBS
        if ((!Arena.somentePlataformaCasa || PlataformaCasa.dentro(f.x, f.z)) && f.y < max(piso, AGUA - 1.3f) + 0.6f) {
            var i = 0
            while (i < o.size) {
                if ((o[i + 4] > 0.5f) == cima && f.y < o[i + 5]) {
                    val x0 = o[i] - RAIO; val x1 = o[i + 1] + RAIO; val z0 = o[i + 2] - RAIO; val z1 = o[i + 3] + RAIO
                    if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                        val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
                        val m = min(min(e, d), min(c, g))
                        if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
                    }
                }
                i += 6
            }
        }
        if (!cima) {
            // v116: livre onde há plataforma ao alcance dos pés (ou na cratera); fora disso, volta pra plataforma mais perto
            val pl = alturaPlataforma(f.x, f.z, f.y)
            val livre = pisoBib(f.x, f.z, f.y) > VAZIO || (pl > VAZIO && pl <= f.y + 1.0f) || (naAgua(f.x, f.z) && (pl <= VAZIO || f.y < pl - 0.8f))
            if (Arena.somentePlataformaCasa) return   // ilha: o contorno redondo acima já segura; o fundo do lago é livre
            if (!livre && noAr) return
            if (!livre) {
                val p = plataformas
                var bx = f.x; var bz = f.z; var melhor = Float.MAX_VALUE; var i = 0
                while (i < p.size) {
                    if (p[i + 4] <= f.y + 1.0f) {
                        val px = f.x.coerceIn(p[i], p[i + 1]); val pz = f.z.coerceIn(p[i + 2], p[i + 3])
                        val d = (px - f.x) * (px - f.x) + (pz - f.z) * (pz - f.z)
                        if (d < melhor) { melhor = d; bx = px; bz = pz }
                    }
                    i += 5
                }
                val b = CasaDados.BIB_PLAT
                i = 0
                while (i < b.size) {
                    if (b[i + 4] <= f.y + 0.45f) {
                        val px = f.x.coerceIn(b[i], b[i + 1]); val pz = f.z.coerceIn(b[i + 2], b[i + 3])
                        val d = (px - f.x) * (px - f.x) + (pz - f.z) * (pz - f.z)
                        if (d < melhor) { melhor = d; bx = px; bz = pz }
                    }
                    i += 5
                }
                if (melhor < Float.MAX_VALUE) { f.x = bx; f.z = bz }
            }
            return
        }
        if (saida && noAr) return      // saltou da sacada: voa livre, sem parede invisível
        var bx = f.x; var bz = f.z; var melhor = Float.MAX_VALUE
        for (a in AREAS1) {
            val px = f.x.coerceIn(a[0], a[1]); val pz = f.z.coerceIn(a[2], a[3])
            val d = (px - f.x) * (px - f.x) + (pz - f.z) * (pz - f.z)
            if (d < melhor) { melhor = d; bx = px; bz = pz }
        }
        f.x = bx; f.z = bz
    }

    /** o ponto (x, z) está dentro da casca da casa (paredes incluídas)? */
    /** perto da casa (com folga): aqui o pulo é o normal, para não subir pelo teto nem cair no andar de cima */
    fun pertoDaCasa(x: Float, z: Float): Boolean { val a = lx(x, z); val b = lz(x, z); return a > -12f && a < 8.5f && b > -8.2f && b < 10.2f }
    fun dentro(x: Float, z: Float): Boolean { val a = lx(x, z); val b = lz(x, z); return a > -10.4f && a < 6.4f && b > -6.4f && b < 8.4f }

    // ---- v39: túnel sob a plataforma (as medidas saem de tools/casa/ilha_rio.py) ----
    private const val TX = CasaDados.TUNEL_X; private const val TM = CasaDados.TUNEL_MEIA; private const val TA = CasaDados.TUNEL_ARCO

    /** z da parede de tijolo em x (p = x, z, x, z...) */
    private fun paredeTunel(p: FloatArray, x: Float): Float {
        if (x <= p[0]) return p[1]
        var i = 2
        while (i < p.size) {
            if (x <= p[i]) return p[i - 1] + (p[i + 1] - p[i - 1]) * (x - p[i - 2]) / (p[i] - p[i - 2])
            i += 2
        }
        return p[p.size - 1]
    }

    /** personagem dentro do túnel ou na frente de uma das bocas (abaixo da abóbada) */
    fun juntoDoTunel(x: Float, y: Float, z: Float): Boolean = !Arena.somentePlataformaCasa && abs(x - TX) < 6.5f && y < TA + TM - 1f &&
        z > paredeTunel(CasaDados.TUNEL_NORTE, x) - 8f && z < paredeTunel(CasaDados.TUNEL_SUL, x) + 8f

    private fun sobAPlataforma(x: Float, z: Float) = z > paredeTunel(CasaDados.TUNEL_NORTE, x) - 0.25f && z < paredeTunel(CasaDados.TUNEL_SUL, x) + 0.25f

    /**
     * câmera do túnel: com o personagem na linha do vão, a posição [p] é mantida dentro da seção do arco (assim a linha até ele
     * nunca cruza parede nem o chão de cima); na margem ao lado da boca, ela para antes de entrar na parede.
     * Devolve true se mexeu em [p].
     */
    fun cameraTunel(fx: Float, fy: Float, fz: Float, p: FloatArray): Boolean {
        if (!juntoDoTunel(fx, fy, fz)) return false
        val ox = p[0]; val oy = p[1]; val oz = p[2]
        // no vão = dentro da seção do arco (voando alto ao lado da boca não conta: aí vale a parede)
        val cab = fy + 1.15f
        if (abs(fx - TX) < TM - 0.05f && fy < TA + TM - 1.2f && (sobAPlataforma(fx, fz) || cab <= TA || hypot(fx - TX, cab - TA) < TM - 0.2f)) {
            if (!sobAPlataforma(fx, fz) && !sobAPlataforma(p[0], p[2])) return false
            val minY = if (fy < -0.8f) -2.0f else 0.4f          // mergulhando a câmera pode ir junto para baixo d'água
            var y = p[1].coerceIn(minY, 5.0f)
            val meia = if (y < -0.05f) 2.7f else TM - 0.6f      // abaixo da beira: entre as paredes do canal
            var u = (p[0] - TX).coerceIn(-meia, meia)
            if (y > TA) {
                val r = hypot(u, y - TA); val rMax = TM - 0.75f
                if (r > rMax) { u *= rMax / r; y = TA + (y - TA) * rMax / r }
            }
            p[0] = TX + u; p[1] = y
        } else if (!sobAPlataforma(fx, fz) && sobAPlataforma(p[0], p[2])) {
            // ao lado da boca: acha onde a linha personagem -> câmera bate na parede e para ali
            val ay = fy + 1.15f
            var a = 0f; var b = 1f
            for (k in 0 until 9) {
                val t = (a + b) / 2f
                if (sobAPlataforma(fx + (p[0] - fx) * t, fz + (p[2] - fz) * t)) b = t else a = t
            }
            val cx = fx + (p[0] - fx) * b - TX; val cy = ay + (p[1] - ay) * b
            val noVao = abs(cx) < TM - 0.4f && (cy < TA || hypot(cx, cy - TA) < TM - 0.4f)
            if (!noVao) {
                val t = max(0.12f, a - 0.04f)
                p[0] = fx + (p[0] - fx) * t; p[1] = ay + (p[1] - ay) * t; p[2] = fz + (p[2] - fz) * t
            }
        }
        return p[0] != ox || p[1] != oy || p[2] != oz
    }

    /**
     * câmera: que fração (0..1) do caminho de A até B dá para percorrer antes de bater em parede, laje, telhado ou escada
     * (caixas de CasaDados.CAM, engordadas pelo raio da câmera). Caixa que já contém A é ignorada.
     */
    fun camLivre(ax: Float, ay: Float, az: Float, bx: Float, by: Float, bz: Float): Float {
        val e = 0.15f
        val dx = bx - ax; val dy = by - ay; val dz = bz - az
        var t = 1f
        val c = CasaDados.CAM
        var i = 0
        while (i < c.size) {
            val x0 = c[i] - e; val x1 = c[i + 1] + e; val y0 = c[i + 2] - e; val y1 = c[i + 3] + e; val z0 = c[i + 4] - e; val z1 = c[i + 5] + e
            i += 6
            var tn = 0f; var tf = t
            var fora = false
            if (abs(dx) < 1e-6f) { if (ax < x0 || ax > x1) continue } else { var a = (x0 - ax) / dx; var b = (x1 - ax) / dx; if (a > b) { val q = a; a = b; b = q }; if (a > tn) tn = a; if (b < tf) tf = b }
            if (abs(dy) < 1e-6f) { if (ay < y0 || ay > y1) continue } else { var a = (y0 - ay) / dy; var b = (y1 - ay) / dy; if (a > b) { val q = a; a = b; b = q }; if (a > tn) tn = a; if (b < tf) tf = b }
            if (abs(dz) < 1e-6f) { if (az < z0 || az > z1) continue } else { var a = (z0 - az) / dz; var b = (z1 - az) / dz; if (a > b) { val q = a; a = b; b = q }; if (a > tn) tn = a; if (b < tf) tf = b }
            if (fora) continue
            if (tn > 0f && tn <= tf) t = tn
        }
        // v136: a parede redonda da biblioteca (e o forro) também barram a câmera, menos pelas portas
        fun dentroSalao(x: Float, y: Float, z: Float) = y > -0.2f && y < CasaDados.BIB_MEDIDAS[2] - 0.3f && hypot(x - BCX, z - BCZ) < raioBib(x, z)
        val ini = dentroSalao(ax, ay, az)
        if (ini || dentroSalao(bx, by, bz) || (hypot(ax - BCX, az - BCZ) < 30f && hypot(bx - BCX, bz - BCZ) < 30f)) {
            var k = 1
            while (k <= 16) {
                val q = t * k / 16f
                val px = ax + dx * q; val py = ay + dy * q; val pz = az + dz * q
                if (dentroSalao(px, py, pz) != ini && !portaAberta(px, py, pz, 0.3f)) { return max(0f, t * (k - 1) / 16f) }
                k++
            }
        }
        return t
    }
}

/** Canteiros ativos no mapa (zero quando a horta foi removida). */
object Horta {
    val NOMES = arrayOf("cenoura", "tomate", "abóbora")
    private const val CRESCE = 60_000L
    private val quantidade = CasaDados.CANTEIROS.size / 3
    val tipo = IntArray(quantidade)
    private val quando = LongArray(quantidade)
    @Volatile var colhidos = 0; private set
    private var prefs: SharedPreferences? = null
    val x = FloatArray(quantidade) { CasaDados.CANTEIROS[it * 3] }
    val z = FloatArray(quantidade) { CasaDados.CANTEIROS[it * 3 + 1] }
    val y = FloatArray(quantidade) { CasaDados.CANTEIROS[it * 3 + 2] }

    fun abrir(c: Context) {
        val p = c.getSharedPreferences("horta", Context.MODE_PRIVATE); prefs = p
        for (i in tipo.indices) { tipo[i] = p.getInt("t$i", 0); quando[i] = p.getLong("q$i", 0L) }
        colhidos = p.getInt("colhidos", 0)
    }
    private fun salvar() {
        val e = prefs?.edit() ?: return
        for (i in tipo.indices) { e.putInt("t$i", tipo[i]); e.putLong("q$i", quando[i]) }
        e.putInt("colhidos", colhidos).apply()
    }
    /** -1 vazio, 0 broto, 1 pronto */
    fun fase(i: Int) = if (quando[i] == 0L) -1 else if (System.currentTimeMillis() - quando[i] < CRESCE) 0 else 1
    fun falta(i: Int) = ((CRESCE - (System.currentTimeMillis() - quando[i])) / 1000L + 1).coerceIn(1L, 60L)
    fun plantar(i: Int, t: Int) { if (i in tipo.indices && fase(i) < 0) { tipo[i] = t; quando[i] = System.currentTimeMillis(); salvar() } }
    fun colher(i: Int) { if (i in tipo.indices && fase(i) == 1) { quando[i] = 0L; colhidos++; salvar() } }
    fun perto(px: Float, pz: Float): Int {
        for (i in x.indices) if (abs(px - x[i]) < 1.6f && abs(pz - z[i]) < 1.3f) return i
        return -1
    }
}

/** as camadas do casa.bin, cada uma num VBO */
class CasaMalhas(c: Context) {
    init { Casa.abrir(c) }
    val vbo = IntArray(19)
    val ibo = IntArray(19)
    /** índices por camada (geometria indexada, vértice quantizado de 20 bytes: pos f32x3,
     *  normal i8x3+pad, cor/brilho u8x4 — ver gen_casa.py). Antes era não-indexado a
     *  40 bytes/vértice: a camada MUNDO sozinha eram ~99 MB de VBO e o jogo fechava ao
     *  abrir o mapa; indexado+quantizado são ~24 MB no total. */
    val n = IntArray(19)
    val nvert = IntArray(19)
    /** Um pedaço espacial da camada MUNDO (gerado por tools/casa/otimiza_casa.py).
     *  lodFirst/lodCount: faixa de índices de cada nível de detalhe (0 = completo; 1 a 3 = simplificados para o que está longe).
     *  flags: bit 0 = tem vértices animados no vertex shader (balanço); bit 1 = tem folhas caindo. */
    class MundoChunk(val firstIndex: Int, val indexCount: Int, val bounds: FloatArray, val flags: Int = 0,
                     val lodFirst: IntArray = intArrayOf(firstIndex), val lodCount: IntArray = intArrayOf(indexCount),
                     /** menor e maior vértice de cada nível (para o glDrawRangeElements); vazio em assets antigos */
                     val lodMin: IntArray = IntArray(0), val lodMax: IntArray = IntArray(0)) {
        /** caixa com folga para tudo que o vertex shader desloca (flutuação do reino, balanço, folhas): só para o teste de visibilidade */
        val pad = FloatArray(6)
        /** quantas luzes pontuais (CasaDados.LUZ, raio 5) alcançam este chunk */
        val nLuz: Int
        /** Ilha da Casa: o chunk inteiro cai no recorte (não precisa desenhar) */
        val foraIlha: Boolean
        /** Ilha da Casa: o chunk encosta na borda do recorte e precisa do shader com "discard" */
        val recorteIlha: Boolean
        /** posições das 12 primeiras luzes que alcançam o chunk (as que sobram ficam longe, 1e5, e não somam nada) */
        val luzes = FloatArray(36) { 100000f }
        init {
            var gx = 0f; var gy = 0.3f
            if (flags and 1 != 0) { gx = 1f; gy = 0.8f }
            pad[0] = bounds[0] - gx; pad[1] = bounds[1] - gy; pad[2] = bounds[2] - gx
            pad[3] = bounds[3] + gx; pad[4] = bounds[4] + gy; pad[5] = bounds[5] + gx
            if (flags and 2 != 0) { pad[1] = min(pad[1], 8.5f); pad[4] = max(pad[4], 9.6f) }   // a folha cai até o chão (y = 9,05)
            val l = CasaDados.LUZ; var achadas = 0
            var i = 0
            while (i + 2 < l.size) {
                val dx = max(max(bounds[0] - 0.3f - l[i], l[i] - bounds[3] - 0.3f), 0f)
                val dy = max(max(bounds[1] - 0.3f - l[i + 1], l[i + 1] - bounds[4] - 0.3f), 0f)
                val dz = max(max(bounds[2] - 0.3f - l[i + 2], l[i + 2] - bounds[5] - 0.3f), 0f)
                if (dx * dx + dy * dy + dz * dz < 25f) {
                    if (achadas < 12) { luzes[achadas * 3] = l[i]; luzes[achadas * 3 + 1] = l[i + 1]; luzes[achadas * 3 + 2] = l[i + 2] }
                    achadas++
                }
                i += 3
            }
            nLuz = achadas
            // mesmas fórmulas do recorte no shader (Sala.kt, campoCasa/campoPlato), com folga, sobre a caixa toda
            val x0 = pad[0]; val y0 = pad[1]; val z0 = pad[2]; val x1 = pad[3]; val y1 = pad[4]; val z1 = pad[5]
            fun raio(dx: Float, dz: Float, a: Float, b: Float, e: Float) = (abs(dx / a).pow(e) + abs(dz / b).pow(e)).pow(1f / e)
            fun perto(c: Float, lo: Float, hi: Float) = c.coerceIn(lo, hi) - c
            fun longe(c: Float, lo: Float, hi: Float) = max(abs(lo - c), abs(hi - c))
            val casaMin = raio(perto(-1f, x0, x1), perto(-4f, z0, z1), 32f, 20.5f, 2.3f)
            val casaMax = raio(longe(-1f, x0, x1), longe(-4f, z0, z1), 32f, 20.5f, 2.3f)
            val platoMin = raio(perto(44f, x0, x1), perto(17f, z0, z1), 22.5f, 19.5f, 2.1f)
            val platoMax = raio(longe(44f, x0, x1), longe(17f, z0, z1), 22.5f, 19.5f, 2.1f)
            val castelo = x0 > 21.55f && y0 > 10.9f
            foraIlha = y1 < 8.45f || casaMin > 1.095f || platoMax < 0.925f || castelo
            val dentro = y0 >= 8.45f && x0 >= -36f && x1 <= 34f && z0 >= -27f && z1 <= 19f && casaMax < 0.905f && platoMin > 1.075f &&
                hypot(perto(30f, x0, x1), perto(7f, z0, z1)) > 3.35f &&
                !(x1 > 20.95f && y1 > 9.1f) &&
                !(x1 > Lago.X0 && x0 < Lago.X1 && z1 > Lago.Z0 && z0 < Lago.Z1 && y0 < 10.2f && y1 > 5.5f)
            recorteIlha = !dentro
        }
    }
    val mundoChunks = ArrayList<MundoChunk>()
    init {
        // O gerador escreve casa.binz como gzip interno; este é o único asset da casa.
        val fluxo = java.util.zip.GZIPInputStream(c.assets.open("g/casa.binz").buffered())
        DataInputStream(fluxo).use { s ->
            val total = Integer.reverseBytes(s.readInt())
            glGenBuffers(vbo.size, vbo, 0)
            glGenBuffers(ibo.size, ibo, 0)
            // sobe em pedaços de 1 MB direto pro buffer da GPU: nenhum ByteArray/buffer
            // direto gigante no heap (a leitura em pedaços da correção do Claude, levada
            // até o fim — nem a cópia nativa da camada inteira existe mais)
            val pedaco = ByteArray(1 shl 20)
            val direto = ByteBuffer.allocateDirect(pedaco.size).order(ByteOrder.nativeOrder())
            fun subir(alvo: Int, bytes: Int) {
                // null = só aloca na GPU; buffer vazio com size>0 lança
                // IllegalArgumentException remaining() < size (tela vermelha v121)
                glBufferData(alvo, bytes, null, GL_STATIC_DRAW)
                var falta = bytes; var pos = 0
                while (falta > 0) {
                    val k = min(falta, pedaco.size)
                    s.readFully(pedaco, 0, k)
                    direto.clear(); direto.put(pedaco, 0, k); direto.flip()
                    glBufferSubData(alvo, pos, k, direto)
                    pos += k; falta -= k
                }
            }
            for (i in 0 until min(total, vbo.size)) {
                nvert[i] = Integer.reverseBytes(s.readInt())
                n[i] = Integer.reverseBytes(s.readInt())
                val formato = Integer.reverseBytes(s.readInt())
                require(nvert[i] in 0..4_000_000 && n[i] in 0..24_000_000) { "camada $i contagem invalida v=${nvert[i]} idx=${n[i]}" }
                glBindBuffer(GL_ARRAY_BUFFER, vbo[i])
                if (formato == 1) { subir(GL_ARRAY_BUFFER, nvert[i] * 40) }  // agua float40 (AguaGfx)
                else { subir(GL_ARRAY_BUFFER, nvert[i] * 20)
                    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo[i]); subir(GL_ELEMENT_ARRAY_BUFFER, n[i] * 4) }
                val e = glGetError(); require(e == GL_NO_ERROR) { "glGetError=$e na camada $i" }
            }
            // Trailer opcional: chunks MUNDO para frustum culling e níveis de detalhe. Assets antigos não o têm.
            //   MCH4: como o MCH3, e depois de cada chunk (menor, maior) vértice de cada nível
            //   MCH3: chunks, níveis extras; por chunk: first, count, bounds[6], flags, (first, count) por nível extra
            //   MCH2: chunks; por chunk: first, count, bounds[6], flags
            //   MCH1: chunks; por chunk: first, count, bounds[6]
            try {
                val tag = ByteArray(4); s.readFully(tag)
                val versao = if (tag.contentEquals(byteArrayOf(77, 67, 72, 52))) 4 else if (tag.contentEquals(byteArrayOf(77, 67, 72, 51))) 3 else if (tag.contentEquals(byteArrayOf(77, 67, 72, 50))) 2 else if (tag.contentEquals(byteArrayOf(77, 67, 72, 49))) 1 else 0
                if (versao > 0) {
                    val quantidade = Integer.reverseBytes(s.readInt())
                    val niveis = if (versao >= 3) Integer.reverseBytes(s.readInt()) else 0
                    require(quantidade in 0..4096) { "MUNDO chunks invalidos: $quantidade" }
                    require(niveis in 0..4) { "MUNDO niveis invalidos: $niveis" }
                    repeat(quantidade) {
                        val inicio = Integer.reverseBytes(s.readInt())
                        val indices = Integer.reverseBytes(s.readInt())
                        val bounds = FloatArray(6) { java.lang.Float.intBitsToFloat(Integer.reverseBytes(s.readInt())) }
                        val flags = if (versao >= 2) Integer.reverseBytes(s.readInt()) else 0
                        val lodFirst = IntArray(niveis + 1); val lodCount = IntArray(niveis + 1)
                        lodFirst[0] = inicio; lodCount[0] = indices
                        for (l in 1..niveis) { lodFirst[l] = Integer.reverseBytes(s.readInt()); lodCount[l] = Integer.reverseBytes(s.readInt()) }
                        for (l in 0..niveis) require(lodFirst[l] >= 0 && lodCount[l] >= 0 && lodCount[l] % 3 == 0 && lodFirst[l] + lodCount[l] <= n[MUNDO]) { "range MUNDO invalido (nivel $l)" }
                        val lodMin = IntArray(if (versao >= 4) niveis + 1 else 0); val lodMax = IntArray(lodMin.size)
                        for (l in lodMin.indices) {
                            lodMin[l] = Integer.reverseBytes(s.readInt()); lodMax[l] = Integer.reverseBytes(s.readInt())
                            require(lodMin[l] >= 0 && lodMax[l] >= lodMin[l] && lodMax[l] < nvert[MUNDO]) { "vertices MUNDO invalidos (nivel $l)" }
                        }
                        require(indices > 0) { "range MUNDO invalido" }
                        require(bounds.none { it.isNaN() || it.isInfinite() } && bounds[0] <= bounds[3] && bounds[1] <= bounds[4] && bounds[2] <= bounds[5]) { "bounds MUNDO invalidos" }
                        mundoChunks.add(MundoChunk(inicio, indices, bounds, flags, lodFirst, lodCount, lodMin, lodMax))
                    }
                }
            } catch (_: java.io.EOFException) { mundoChunks.clear() }
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        }
    }
    companion object {
        const val CEU = 0; const val CEU_BRILHO = 1; const val COMETA = 2; const val MUNDO = 3; const val PAREDES = 4; const val BRILHO = 5; const val PLANTAS = 6
        const val ANDAR2 = 12; const val MOVEIS2 = 13; const val TELHADO = 14; const val VIDRO = 15; const val AGUA = 16; const val AGUA_QUEDA = 17; const val AGUA_PORTAL = 18
    }
}

/** As duas portas da biblioteca (v148): começam fechadas, abrem e fecham pelo botão quando se está perto.
 *  Animação de ~1,6 s: as duas folhas saem uma depois da outra, passam um pouco do ponto e assentam; ao fechar batem e voltam um tiquinho. */
object Portas {
    const val N = 2
    /** progresso linear no tempo: 0 = fechada, 1 = aberta */
    val aberta = FloatArray(N)
    val alvo = FloatArray(N)
    /** muda sempre que a pose da porta k muda (o desenho refaz só a malha dessa porta) */
    val ver = IntArray(N) { 1 }
    @Volatile var versao = 1; private set
    const val ABERTURA_MAX = 1.50f   // ~86°: a folha fica encostada de lado, sem tocar a parede

    /** passável: só com a porta quase toda aberta */
    fun livre(k: Int): Boolean = k in 0 until N && aberta[k] > 0.55f

    fun tick(dt: Float) {
        for (k in 0 until N) {
            val d = alvo[k] - aberta[k]
            if (abs(d) > 1e-4f) { aberta[k] += sign(d) * min(abs(d), dt * 0.62f); ver[k]++; versao++ }
        }
    }

    private fun lim(x: Float) = x.coerceIn(0f, 1f)

    /** ângulo (rad) da folha `lado` (-1 ou 1) da porta k; a folha -1 sai primeiro ao abrir e fecha por último */
    fun angulo(k: Int, lado: Int): Float {
        val p = aberta[k]
        val q = if (lado < 0) lim(p / 0.86f) else lim((p - 0.14f) / 0.86f)
        val s: Float
        if (alvo[k] > 0.5f || p >= 1f) {
            val t = q - 1f; val c1 = 1.0f; val c3 = c1 + 1f
            s = 1f + c3 * t * t * t + c1 * t * t              // passa uns 5% do ponto e assenta
        } else {
            val t = 1f - q                                    // progresso de fechar
            s = if (t < 0.9f) { val u = t / 0.9f; 1f - u * u * (3f - 2f * u) }
                else 0.05f * sin(PI.toFloat() * (t - 0.9f) / 0.1f)    // bate no batente e volta um tiquinho
        }
        return max(0f, s) * ABERTURA_MAX
    }

    /** coordenadas da posição na porta k: u para fora da parede, v para o lado */
    private fun uv(k: Int, x: Float, z: Float): FloatArray {
        val p = CasaDados.BIB_PORTAS; val b = k * 7
        val dx = x - p[b]; val dz = z - p[b + 1]
        return floatArrayOf(dx * p[b + 2] + dz * p[b + 3], -dx * p[b + 3] + dz * p[b + 2])
    }

    /** porta ao alcance do botão (de qualquer lado), ou -1; fechar não aparece com os pés dentro do vão */
    fun perto(x: Float, y: Float, z: Float): Int {
        val p = CasaDados.BIB_PORTAS
        var melhor = -1; var dist = 1e9f
        for (k in 0 until N) {
            val b = k * 7
            val q = uv(k, x, z)
            if (q[0] < -3.2f || q[0] > 4.6f || abs(q[1]) > p[b + 4] + 1.2f) continue
            if (y < p[b + 5] - 0.8f || y > p[b + 5] + p[b + 6]) continue
            if (alvo[k] > 0.5f && q[0] > -0.7f && q[0] < 2.1f && abs(q[1]) < p[b + 4]) continue
            val d = abs(q[0] - 0.6f) + abs(q[1]) * 0.3f
            if (d < dist) { dist = d; melhor = k }
        }
        return melhor
    }

    /** só inverte quando a porta já parou (sem solavanco no meio da animação) */
    fun alternar(k: Int) { if (k in 0 until N && abs(alvo[k] - aberta[k]) < 1e-3f) { alvo[k] = if (alvo[k] > 0.5f) 0f else 1f; ver[k]++; versao++ } }
}
