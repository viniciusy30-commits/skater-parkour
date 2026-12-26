package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import java.util.PriorityQueue
import kotlin.math.*
import kotlin.random.Random

/** tamanho do modelo no mundo (o GLB tem 0,75 de altura: aqui fica com ~2,25 m até a ponta do chifre) */
private const val ESCALA = 3.0f
private const val TAU = 6.2831855f
/** velocidade no chão de cada marcha com o clipe em 1x (medida pelas patas, já na escala do jogo) */
private const val V_PASSO = 1.63f
private const val V_GALOPE = 8.0f
private const val V_DISPARADA = 10.0f
/** quanto do giro de 90 graus já foi feito ao longo dos clipes Turn_Left / Turn_Right */
private val CURVA_GIRO = floatArrayOf(0f, .073f, .151f, .268f, .450f, .604f, .721f, .819f, .898f, .939f, .989f, 1.029f, 1.050f, 1.048f, 1.035f, 1.017f, 1f)

/** Dados lidos uma vez (tools/unicornio/conv.py e nav.py geram os arquivos). */
object UniDados {
    class Tudo(val md: ModelData, val anims: AnimSet, val astro: ByteArray, val nav: Nav)
    @Volatile var dados: Tudo? = null; private set
    private var tentou = false

    fun carregar(c: Context) {
        if (tentou) return
        tentou = true
        try {
            val am = c.assets
            dados = Tudo(ModelData(am.readAll("g/unicornio.mdl")), AnimSet(am.readAll("g/unicornio.anm")),
                am.readAll("g/unicornio_astro.jpg"), Nav(am.readAll("g/unicornio.nav")))
        } catch (t: Throwable) {   // sem os unicórnios o mapa continua funcionando
            android.util.Log.e("Unicornios", "não carregou", t)
        }
    }
}

/** Onde dá para pisar no santuário, e o caminho até lá (A* numa grade). */
class Nav(bytes: ByteArray) {
    private val x0: Float; private val z0: Float; private val cel: Float
    private val w: Int; private val h: Int
    private val livre: ByteArray

    init {
        val r = Bin(bytes)
        x0 = r.f(); z0 = r.f(); cel = r.f(); w = r.i(); h = r.i()
        livre = r.bytes(w * h)
    }

    private fun ci(x: Float) = floor((x - x0) / cel).toInt()
    private fun cj(z: Float) = floor((z - z0) / cel).toInt()
    private fun cx(k: Int) = x0 + (k % w + .5f) * cel
    private fun cz(k: Int) = z0 + (k / w + .5f) * cel
    private fun ok(i: Int, j: Int) = i >= 0 && j >= 0 && i < w && j < h && livre[j * w + i].toInt() != 0

    fun pode(x: Float, z: Float) = ok(ci(x), cj(z))

    /** célula livre mais perto do ponto */
    private fun perto(x: Float, z: Float): Int {
        val i = ci(x); val j = cj(z)
        if (ok(i, j)) return j * w + i
        var melhor = -1; var d = Float.MAX_VALUE
        for (k in livre.indices) if (livre[k].toInt() != 0) {
            val q = (cx(k) - x) * (cx(k) - x) + (cz(k) - z) * (cz(k) - z)
            if (q < d) { d = q; melhor = k }
        }
        return melhor
    }

    fun ajustar(x: Float, z: Float): FloatArray {
        if (pode(x, z)) return floatArrayOf(x, z)
        val k = perto(x, z)
        return floatArrayOf(cx(k), cz(k))
    }

    fun qualquer(): FloatArray {
        while (true) { val k = Random.nextInt(livre.size); if (livre[k].toInt() != 0) return floatArrayOf(cx(k), cz(k)) }
    }

    fun reto(ax: Float, az: Float, bx: Float, bz: Float): Boolean {
        val n = max(1, (hypot(bx - ax, bz - az) / (cel * .5f)).toInt())
        for (k in 0..n) if (!pode(ax + (bx - ax) * k / n, az + (bz - az) * k / n)) return false
        return true
    }

    /** pontos do caminho (sem a origem), já sem as quinas desnecessárias */
    fun caminho(ax: Float, az: Float, bx: Float, bz: Float): ArrayList<FloatArray> {
        val de = perto(ax, az); val ate = perto(bx, bz)
        val custo = FloatArray(w * h) { Float.MAX_VALUE }
        val veio = IntArray(w * h) { -1 }
        val fila = PriorityQueue<Pair<Float, Int>> { a, b -> a.first.compareTo(b.first) }
        custo[de] = 0f; fila.add(0f to de)
        while (fila.isNotEmpty()) {
            val k = fila.poll()!!.second
            if (k == ate) break
            val i = k % w; val j = k / w
            for (di in -1..1) for (dj in -1..1) {
                if ((di == 0 && dj == 0) || !ok(i + di, j + dj)) continue
                val v = (j + dj) * w + i + di
                val c = custo[k] + if (di != 0 && dj != 0) 1.414f else 1f
                if (c < custo[v]) {
                    custo[v] = c; veio[v] = k
                    fila.add((c + hypot((i + di - ate % w).toFloat(), (j + dj - ate / w).toFloat())) to v)
                }
            }
        }
        val bruto = ArrayList<FloatArray>()
        var k = ate
        while (k >= 0 && k != de) { bruto.add(floatArrayOf(cx(k), cz(k))); k = veio[k] }
        bruto.reverse()
        val liso = ArrayList<FloatArray>()
        var px = ax; var pz = az; var n = 0
        while (n < bruto.size) {
            var m = bruto.size - 1
            while (m > n && !reto(px, pz, bruto[m][0], bruto[m][1])) m--
            liso.add(bruto[m]); px = bruto[m][0]; pz = bruto[m][1]; n = m + 1
        }
        if (liso.isEmpty()) liso.add(ajustar(bx, bz))
        return liso
    }
}

private enum class Atv { PARADO, INDO, VIRANDO, PASTANDO, BEBENDO, DEITANDO, DESCANSANDO, LEVANTANDO, GESTO, OLHANDO, MONTADO, ESPERANDO }
private enum class Plano { PASTAR, BEBER, DESCANSAR, PASSEAR, CORRER, BRINCAR }

/** meio do corpo (m): o bicho inclina em volta deste ponto */
private const val CENTRO = 1.2f

/** Um unicórnio: onde está, o que está fazendo e a pose do momento. */
class Unicornio(val id: Int, dados: UniDados.Tudo) {
    private val nav = dados.nav
    val skel = Skel(dados.md, dados.anims)
    private val cur = Pose(skel.n); private val lado = Pose(skel.n); private val de = Pose(skel.n)
    private val saida = Pose(skel.n); private val mostrada = Pose(skel.n)
    private val pescoco = intArrayOf(dados.md.node("neck1"), dados.md.node("neck_03"), dados.md.node("head"))
        .map { dados.anims.rnodes.indexOf(it) }.filter { it >= 0 }.toIntArray()
    private var clip: Clip = dados.anims["Idle"]!!
    private var t = 0f; private var vel = 1f; private var repete = true
    private var mistura = 1f; private var tempoMistura = .3f
    /** clipe que está saindo: continua andando durante a troca, para a pose não "congelar" */
    private var saindo: Clip? = null; private var saindoT = 0f; private var saindoVel = 1f; private var saindoRepete = true
    // comandos do jogador quando está montado
    private var cmdForca = 0f; private var cmdRumo = 0f; private var querPular = false; private var querEmpinar = false

    var x = 0f; var z = 0f; var yaw = 0f
    /** altura dos pés no mundo (sem a flutuação das ilhas) */
    var y = 0f
    var v = 0f; private set

    // ---------- voo (só montado) ----------
    var voando = false; private set
    var subindo = false; private set
    var pousando = false; private set
    var vy = 0f; private set
    /** nariz para cima / inclinado na curva (radianos) */
    var arfagem = 0f; private set
    var rolagem = 0f; private set
    /** asas: 0 guardadas (invisíveis) .. 1 abertas; fase e força da batida */
    var asas = 0f; private set
    var asaFase = 0f; private set
    var asaForca = 1f; private set
    var decolagens = 0; private set
    var pousos = 0; private set
    var sombraY = 0f; private set
    /** animação atual e em que ponto dela (0..1): é o que marca a pisada de cada pata */
    val passada: String get() = clip.name
    val fasePassada: Float get() = if (clip.dur > 0f) (t / clip.dur) % 1f else 0f
    /** boneco invisível usado para as colisões do mapa (as mesmas do jogador) */
    var sonda: Fighter? = null
    private var cmdSobe = false; private var cmdDesce = false; private var querVoar = false
    private var segurando = 0f; private var tVoo = 0f; private var tSubida = 0f; private var sentido = 1f
    private var longe = 0f
    private val alvoPouso = FloatArray(3); private val corr = FloatArray(2)
    val ossoPeito: Int = dados.md.node("chest")
    private var inclina = 0f
    private var olhar = 0f
    private var atv = Atv.PARADO
    private var resta = 2f
    private var plano = Plano.PASSEAR
    private var anterior = Plano.PASSEAR
    private var caminho = ArrayList<FloatArray>()
    private var rumoFinal = Float.NaN
    private var travado = 0f; private var andando = 0f
    private var giroDe = 0f; private var giro = 0f
    private var depois: (() -> Unit)? = null
    private var salto = 0f; private var descansoSalto = 3f
    private var saudade = 4f
    private var atraso = 0f

    val correndo get() = atv == Atv.INDO && plano == Plano.CORRER
    val destino: FloatArray? get() = caminho.lastOrNull()
    val parado get() = atv != Atv.INDO
    val comendo get() = atv == Atv.PASTANDO
    val empinando get() = atv == Atv.GESTO && clip.name == "Empinar"
    private val disponivel get() = atv == Atv.PARADO || atv == Atv.PASTANDO || atv == Atv.BEBENDO

    private fun tocar(nome: String, fade: Float = .35f, velocidade: Float = 1f, loop: Boolean = true, mesmaFase: Boolean = false) {
        if (clip.name == nome && repete && loop) { vel = velocidade; return }
        val c = skel.anims[nome] ?: return
        val fase = if (mesmaFase && clip.dur > 0f) (t / clip.dur) % 1f else 0f
        de.copyFrom(saida)
        saindo = if (mistura >= 1f) clip else null; saindoT = t; saindoVel = vel; saindoRepete = repete
        clip = c; t = fase * c.dur; vel = velocidade; repete = loop
        mistura = 0f; tempoMistura = max(.01f, fade * 1.25f)
    }

    /** começa direto num estado (usado ao abrir o mapa) */
    fun nascer(px: Float, pz: Float, rumo: Float, pastando: Boolean) {
        val p = nav.ajustar(px, pz); x = p[0]; z = p[1]; y = 0f; yaw = rumo
        if (pastando) { atv = Atv.PASTANDO; resta = 14f; tocar("Pastar", .01f) }
        else { atv = Atv.PARADO; resta = 7f; tocar("Idle", .01f) }
        skel.sample(clip, 0f, true, saida); de.copyFrom(saida); mistura = 1f
    }

    private fun parar(segundos: Float) {
        atv = Atv.PARADO; resta = segundos; v = 0f; caminho.clear()
        tocar(if (Random.nextInt(3) == 0) "Idle1" else "Idle", .45f)
    }

    private fun gesto(nome: String, entao: () -> Unit) {
        atv = Atv.GESTO; v = 0f; depois = entao
        tocar(nome, .25f, 1f, false)
    }

    private fun virar(para: Float, entao: () -> Unit) {
        val d = M.angDiff(para, yaw)
        if (abs(d) < .6f) { entao(); return }
        atv = Atv.VIRANDO; giroDe = yaw; giro = d; depois = entao; v = 0f
        tocar(if (d > 0f) "Turn_Left" else "Turn_Right", .2f, 1.25f, false)
    }

    fun irPara(px: Float, pz: Float, rumo: Float = Float.NaN) {
        caminho = nav.caminho(x, z, px, pz); rumoFinal = rumo
        atv = Atv.INDO; travado = 0f; andando = 0f; salto = 0f
    }

    /** volta correndo em torno da árvore */
    fun correr(sentido: Int, espera: Float) {
        plano = Plano.CORRER; atraso = espera
        val volta = arrayOf(floatArrayOf(-13f, 41.5f), floatArrayOf(-18f, 40.8f), floatArrayOf(-22.6f, 43f), floatArrayOf(-22.3f, 49.5f),
            floatArrayOf(-17f, 53.5f), floatArrayOf(-13f, 56f), floatArrayOf(-11f, 51f), floatArrayOf(-11.5f, 45f))
        var k = 0
        for (i in volta.indices) if (hypot(volta[i][0] - x, volta[i][1] - z) < hypot(volta[k][0] - x, volta[k][1] - z)) k = i
        val rota = ArrayList<FloatArray>()
        var px = x; var pz = z
        repeat(12) { n ->
            val p = volta[Math.floorMod(k + sentido * (n + 1), volta.size)]
            rota.addAll(nav.caminho(px, pz, p[0], p[1]))
            px = p[0]; pz = p[1]
        }
        caminho = rota; rumoFinal = Float.NaN; atv = Atv.INDO; travado = 0f; andando = 0f; salto = 0f
    }

    private fun longeDe(o: Unicornio, px: Float, pz: Float): Boolean {
        val d = o.destino
        return hypot(px - o.x, pz - o.z) > 4f && (d == null || hypot(px - d[0], pz - d[1]) > 4f)
    }

    private fun escolher(o: Unicornio) {
        val pesos = intArrayOf(28, 17, 13, 17, 15, 10)
        pesos[anterior.ordinal] /= 4
        var r = Random.nextInt(pesos.sum()); var k = 0
        while (r >= pesos[k]) { r -= pesos[k]; k++ }
        plano = Plano.values()[k]; anterior = plano; atraso = 0f
        when (plano) {
            Plano.PASTAR -> {
                for (n in 0 until 8) {   // um lugar no campo de capim mágico, longe do outro
                    val a = Random.nextFloat() * TAU; val q = sqrt(Random.nextFloat()) * .8f
                    val px = -12.8f + 4.8f * q * cos(a); val pz = 56.2f + 3.9f * q * sin(a)
                    if (nav.pode(px, pz) && longeDe(o, px, pz)) { irPara(px, pz); return }
                }
                parar(3f)
            }
            Plano.BEBER -> {
                // beiras do lago (o bicho para olhando para a água)
                val beiras = arrayOf(floatArrayOf(-17.4f, 40.5f, PI.toFloat()), floatArrayOf(-23f, 33.4f, PI.toFloat() / 2f),
                    floatArrayOf(-12.2f, 33.8f, -PI.toFloat() / 2f))
                val livres = beiras.filter { longeDe(o, it[0], it[1]) }
                if (livres.isEmpty()) parar(3f) else { val b = livres.random(); irPara(b[0], b[1], b[2]) }
            }
            Plano.DESCANSAR -> {
                // nos dois ninhos ou ao lado da árvore
                val camas = arrayOf(floatArrayOf(-23.4f, 29.2f, .35f), floatArrayOf(-8.2f, 60.3f, -2.4f), floatArrayOf(-15.2f, 47.6f, 1.6f))
                val livres = camas.filter { longeDe(o, it[0], it[1]) }
                if (livres.isEmpty()) parar(3f) else { val c = livres.random(); irPara(c[0], c[1], c[2]) }
            }
            Plano.PASSEAR -> {
                for (n in 0 until 12) {
                    val p = nav.qualquer()
                    if (hypot(p[0] - x, p[1] - z) > 6f && longeDe(o, p[0], p[1])) { irPara(p[0], p[1]); return }
                }
                parar(3f)
            }
            Plano.CORRER -> {
                val sentido = if (Random.nextBoolean()) 1 else -1
                correr(sentido, 0f)
                // o outro às vezes entra na brincadeira e corre atrás
                if (o.disponivel && Random.nextInt(3) != 0) o.correr(sentido, 1.1f)
            }
            Plano.BRINCAR -> gesto(if (Random.nextBoolean()) "Empinar" else "Sacudir") { parar(3f) }
        }
    }

    private fun chegou() {
        v = 0f; caminho.clear()
        val fim = {
            when (plano) {
                Plano.PASTAR -> { atv = Atv.PASTANDO; resta = 11f + Random.nextFloat() * 14f; tocar("Pastar", 1.1f) }
                Plano.BEBER -> { atv = Atv.BEBENDO; resta = 7f + Random.nextFloat() * 6f; tocar("Beber", 1.3f) }
                Plano.DESCANSAR -> { atv = Atv.DEITANDO; tocar("Deitar", .3f, 1f, false) }
                Plano.CORRER -> gesto(if (Random.nextBoolean()) "Empinar" else "Sacudir") { parar(4f) }
                else -> parar(3f + Random.nextFloat() * 5f)
            }
        }
        if (rumoFinal.isNaN()) fim() else virar(rumoFinal, fim)
    }

    private fun aFrente(px: Float, pz: Float, alcance: Float): Boolean {
        val dx = px - x; val dz = pz - z; val d = hypot(dx, dz)
        return d < alcance && d > .01f && (dx * sin(yaw) + dz * cos(yaw)) / d > .6f
    }

    fun tick(dt: Float, o: Unicornio, jx: Float, jy: Float, jz: Float) {
        val dx = jx - x; val dz = jz - z
        val dist = hypot(dx, dz)
        val visivel = abs(jy - y) < 3f && dist < 7.5f
        val rumoJogador = atan2(dx, dz)
        saudade -= dt; descansoSalto -= dt
        var recuando = false

        // o jogador chegou perto: vira para ele e cumprimenta
        if (visivel && dist < 5.2f && dist > 1.6f && saudade <= 0f && (disponivel || (atv == Atv.INDO && plano != Plano.CORRER))) {
            saudade = 28f; caminho.clear()
            virar(rumoJogador) {
                gesto(if (id == 0) "Reverencia" else "Empinar") { atv = Atv.OLHANDO; resta = 8f; tocar("Idle", .5f) }
            }
        }

        when (atv) {
            Atv.PARADO -> { resta -= dt; if (resta <= 0f) escolher(o) }
            Atv.PASTANDO, Atv.BEBENDO -> {
                resta -= dt
                if (resta <= 0f) {
                    if (Random.nextInt(4) == 0) { tocar("Idle", .9f); gesto("Sacudir") { parar(2f) } }
                    else { parar(2.5f); tocar("Idle", 1f) }
                }
            }
            Atv.DEITANDO -> if (t >= clip.dur) { atv = Atv.DESCANSANDO; resta = 18f + Random.nextFloat() * 20f; tocar("Descansar", .5f) }
            Atv.DESCANSANDO -> { resta -= dt; if (resta <= 0f) { atv = Atv.LEVANTANDO; tocar("Levantar", .5f, 1f, false) } }
            Atv.LEVANTANDO -> if (t >= clip.dur) {
                if (Random.nextBoolean()) gesto("Sacudir") { parar(2f) } else parar(3f)
            }
            Atv.GESTO -> if (t >= clip.dur) { val d = depois; depois = null; d?.invoke() }
            Atv.VIRANDO -> {
                val u = M.clamp(t / clip.dur, 0f, 1f) * (CURVA_GIRO.size - 1)
                val i = min(u.toInt(), CURVA_GIRO.size - 2)
                yaw = giroDe + giro * M.lerp(CURVA_GIRO[i], CURVA_GIRO[i + 1], u - i)
                if (t >= clip.dur) { yaw = giroDe + giro; val d = depois; depois = null; d?.invoke() }
            }
            Atv.OLHANDO -> {
                resta -= dt
                val d = M.angDiff(rumoJogador, yaw)
                if (visivel && dist < 2.4f && abs(d) < 1.3f && nav.pode(x - sin(yaw) * .5f, z - cos(yaw) * .5f)) {
                    // muito em cima: dá uns passos para trás, sem tirar os olhos
                    recuando = true
                    x -= sin(yaw) * 1.1f * dt; z -= cos(yaw) * 1.1f * dt
                    yaw += M.clamp(d, -.6f * dt, .6f * dt)
                    tocar(if (d > .35f) "Walk_Back_Left" else if (d < -.35f) "Walk_Back_Right" else "Walk_Back", .3f, .55f)
                } else {
                    if (visivel && abs(d) > 1.2f) virar(rumoJogador) { atv = Atv.OLHANDO; tocar("Idle", .3f) }
                    else tocar("Idle", .35f)
                }
                if (atv == Atv.OLHANDO && !recuando && (resta <= 0f || dist > 9f)) parar(1f)
            }
            Atv.INDO -> mover(dt, o, jx, jy, jz)
            Atv.MONTADO -> montado(dt, o)
            Atv.ESPERANDO -> {   // deixado longe de casa: espera ali; se ninguém voltar, some para o santuário
                v = 0f
                longe = if (dist > 30f) longe + dt else 0f
                if (longe > 8f) {
                    val p = nav.qualquer(); x = p[0]; z = p[1]; y = 0f; sombraY = 0f
                    parar(3f)
                }
            }
        }
        if (atv != Atv.MONTADO) sombraY = y
        asasTick(dt)

        // cabeça acompanha o jogador (menos comendo, bebendo ou no meio de um gesto)
        val olha = visivel && atv != Atv.MONTADO && atv != Atv.PASTANDO && atv != Atv.BEBENDO && atv != Atv.GESTO && atv != Atv.VIRANDO && !correndo
        val alvo = if (olha) M.clamp(M.angDiff(rumoJogador, yaw), -1.15f, 1.15f) else 0f
        olhar += (alvo - olhar) * min(1f, dt * 3f)
        posar(dt)
    }

    private fun mover(dt: Float, o: Unicornio, jx: Float, jy: Float, jz: Float) {
        if (atraso > 0f) { atraso -= dt; tocar("Idle", .3f); return }
        val p = caminho.firstOrNull() ?: run { chegou(); return }
        val corre = plano == Plano.CORRER
        val dx = p[0] - x; val dz = p[1] - z; val d = hypot(dx, dz)
        val ultimo = caminho.size == 1
        if (!ultimo && d < (if (corre) 2.0f else .9f)) { caminho.removeAt(0); return }
        if (ultimo && d < .45f) { chegou(); return }
        andando += dt
        if (andando > 45f) { parar(1f); return }

        val rumo = atan2(dx, dz)
        val falta = M.angDiff(rumo, yaw)
        if (v < .2f && abs(falta) > 1.9f && d > 1f) { virar(rumo) { atv = Atv.INDO }; return }
        val taxa = if (corre) 2.8f else 2.1f
        val gira = M.clamp(falta, -taxa * dt, taxa * dt)
        yaw += gira

        val reta = abs(falta) < .25f
        var alvo = if (corre) { if (reta && d > 8f) 7.4f else 5.4f } else if (plano == Plano.PASSEAR && d > 9f) 2.7f else 1.6f
        alvo *= max(.15f, cos(falta))
        if (abs(falta) > 1.3f) alvo = .5f
        if (ultimo) alvo = min(alvo, max(.7f, d * 1.1f))
        if (abs(jy - y) < 2.2f && aFrente(jx, jz, if (corre) 3.6f else 2.6f)) alvo = 0f          // não passa por cima do jogador
        if (aFrente(o.x, o.z, 3.2f) && (id == 1 || o.parado)) alvo = 0f                  // nem do outro
        v += M.clamp(alvo - v, -9f * dt, (if (corre) 4f else 2.2f) * dt)

        var nx = x + sin(yaw) * v * dt; var nz = z + cos(yaw) * v * dt
        if (!nav.pode(nx, nz)) { nx = x + sin(rumo) * v * dt; nz = z + cos(rumo) * v * dt }
        if (nav.pode(nx, nz)) { x = nx; z = nz } else v = 0f
        travado = if (v < .15f) travado + dt else max(0f, travado - dt)
        if (travado > 2.5f) { parar(.5f); return }

        inclina += (M.clamp(gira / max(1e-4f, taxa * dt), -1f, 1f) - inclina) * min(1f, dt * 4f)

        // saltinhos no meio da corrida
        if (salto > 0f) { salto -= dt; return }
        if (descansoSalto <= 0f && reta && v > 1.3f &&
            nav.reto(x, z, x + sin(yaw) * 5f, z + cos(yaw) * 5f) && (corre || Random.nextInt(600) == 0)) {
            val nome = if (v > 6.4f) "Jump_Sprint" else if (v > 3.3f) "Jump_Canter" else "Jump_Walk"
            val rapidez = if (v > 3.3f) .8f else 1f
            tocar(nome, .12f, rapidez, false)
            salto = (skel.anims[nome]?.dur ?: .7f) / rapidez - .06f
            descansoSalto = 2.5f + Random.nextFloat() * 4f
            return
        }
        marcha()
    }

    /** escolhe andar, galope ou disparada pela velocidade (com folga para não ficar trocando na fronteira) */
    private fun marcha() {
        val agora = clip.name
        val galope = if (agora == "Canter" || agora == "Sprint") v > 3.0f else v > 3.5f
        val disparada = if (agora == "Sprint") v > 6.0f else v > 6.6f
        when {
            v < .12f -> tocar("Idle", .3f)
            disparada -> tocar("Sprint", .25f, M.clamp(v / V_DISPARADA, .6f, .9f), mesmaFase = agora == "Canter")
            galope -> tocar("Canter", .25f, M.clamp(v / V_GALOPE, .5f, .9f), mesmaFase = agora == "Sprint")
            else -> tocar("Walk", .3f, M.clamp(v / V_PASSO, .6f, 1.8f))
        }
    }

    // ------------------------------------------------------------ montado
    val podeSerMontado get() = atv != Atv.DEITANDO && atv != Atv.DESCANSANDO && atv != Atv.LEVANTANDO && atv != Atv.MONTADO
    val pulando get() = atv == Atv.MONTADO && !voando && salto > 0f
    val empinandoMontado get() = atv == Atv.MONTADO && !voando && clip.name == "Empinar" && t < clip.dur
    var duracaoPulo = .7f; private set

    /** parado em chão de verdade (não no ar nem sobre a água): dá para descer */
    val noChaoSolido get() = !voando && !(Casa.naAgua(x, z) && y <= Casa.AGUA + .05f)
    /** cada casco solta um passo de arco-íris: voando ou galopando sobre a água */
    val pisaMagia get() = atv == Atv.MONTADO && !noChaoSolido

    fun segurar() {
        atv = Atv.MONTADO; v = 0f; vy = 0f; caminho.clear(); depois = null; atraso = 0f; salto = 0f; inclina = 0f
        voando = false; subindo = false; pousando = false; querVoar = false; segurando = 0f
        cmdForca = 0f; cmdSobe = false; cmdDesce = false; querPular = false; querEmpinar = false
        tocar("Idle", .6f)
    }

    fun soltar() {
        salto = 0f; saudade = 12f; longe = 0f
        if (abs(y) < .5f && nav.pode(x, z)) { y = 0f; parar(4f) }
        else { atv = Atv.ESPERANDO; v = 0f; caminho.clear(); tocar("Idle", .45f) }
    }

    fun comandar(forca: Float, rumo: Float, sobe: Boolean, desce: Boolean) { cmdForca = forca; cmdRumo = rumo; cmdSobe = sobe; cmdDesce = desce }
    fun pular() { if (!voando) querPular = true }
    fun empinar() { if (!voando) querEmpinar = true }
    fun pousar() { if (voando) { pousando = true; subindo = false } }
    fun alternarVoo() { if (voando) pousar() else querVoar = true }

    private fun montado(dt: Float, o: Unicornio) {
        val pulo = querPular; val empina = querEmpinar
        querPular = false; querEmpinar = false
        val yawAntes = yaw
        segurando = if (cmdSobe) segurando + dt else 0f
        if (!voando && (querVoar || segurando > .3f)) decolar()
        querVoar = false
        if (voando) voar(dt) else noChao(dt, o, pulo, empina)

        // o corpo aponta o nariz para onde sobe e deita nas curvas
        val giroV = M.angDiff(yaw, yawAntes) / max(dt, 1e-3f)
        val querArfagem = if (!voando) 0f else if (subindo) .22f else M.clamp(atan2(vy, max(v, 6f)) * .8f, -.36f, .36f)
        val querRolagem = if (voando) M.clamp(giroV * .2f, -.42f, .42f) else 0f
        arfagem += (querArfagem - arfagem) * min(1f, dt * 3.5f)
        rolagem += (querRolagem - rolagem) * min(1f, dt * 3.5f)
        sombraY = if (voando) Casa.pisoVoo(x, z, y, .5f) else y
    }

    /** dentro das paredes da casa (e não por baixo da plataforma nem acima do telhado) */
    private fun naCasaComTeto() = Casa.dentro(x, z) && y > Casa.BASE - 1f && y < Casa.BASE + 5f

    private fun decolar() {
        // dentro de casa e da biblioteca tem teto: ali não decola
        if (naCasaComTeto() || Casa.naBiblioteca(x, y, z)) return
        voando = true; subindo = true; pousando = false; tSubida = 0f; tVoo = 0f; vy = 1.6f; salto = 0f
        sentido = if (cmdForca > .15f && M.angDiff(cmdRumo, yaw) < 0f) -1f else 1f
        decolagens++
    }

    private fun aterrissar(chao: Float) {
        voando = false; subindo = false; pousando = false; y = chao; vy = 0f; v = min(v, 3f); segurando = 0f
        pousos++
    }

    private fun pisoAbaixo(): Float {
        var h = if (naCasaComTeto() || Casa.naBiblioteca(x, y, z)) Casa.altura(x, z, y) else Casa.pisoVoo(x, z, y, 4.5f)
        if (Casa.naAgua(x, z) && h < Casa.AGUA) h = Casa.AGUA      // o unicórnio anda por cima da água
        return h
    }

    private fun solido(h: Float) = h > Casa.VAZIO + 1f && !(Casa.naAgua(x, z) && h <= Casa.AGUA + .05f)

    private fun voar(dt: Float) {
        tVoo += dt
        if (pousando && cmdSobe) pousando = false
        val anda = cmdForca > .15f
        var alvo = 0f; var alvoVy = 0f
        if (subindo) {             // passos em espiral, subindo
            tSubida += dt
            yaw += sentido * 1.75f * dt
            alvo = 3.7f; alvoVy = if (tSubida < .4f) 1.7f else 2.5f
            if (!cmdSobe && (tSubida > 2.4f || (cmdForca > .6f && tSubida > 1f))) subindo = false
        } else if (pousando) {
            val chao = pisoAbaixo()
            if (!solido(chao) && Casa.pousoPerto(x, z, y, alvoPouso)) {   // sobre o vazio: vai até o chão mais perto
                val dx = alvoPouso[0] - x; val dz = alvoPouso[2] - z; val d = hypot(dx, dz)
                yaw += M.clamp(M.angDiff(atan2(dx, dz), yaw), -2.4f * dt, 2.4f * dt)
                alvo = M.clamp(d, 1.2f, 8f)
                alvoVy = if (y < alvoPouso[1] + 1.2f && d > 1f) 3f else if (d < 4f) -2.5f else -.5f
            } else {               // desce em círculos, cada vez mais suave
                yaw += sentido * .9f * dt
                alvo = if (y - chao < 2.5f) 1f else 2.4f   // perto do chão quase para, para não sair da beirada
                alvoVy = -M.clamp((y - chao) * 1.3f, 1f, 3.8f)
            }
        } else {                   // voo livre
            if (anda) {
                val falta = M.angDiff(cmdRumo, yaw)
                yaw += M.clamp(falta, -2.2f * dt, 2.2f * dt)
                alvo = (if (cmdForca < .6f) 4.5f else if (cmdForca < .95f) 8.5f else 13f) * max(.35f, cos(falta))
            }
            // descida: mansa e freando perto do chão; só despenca se já vinha voando rápido
            val descida = if (!cmdDesce) 0f else if (v > 10.5f) 9f else {
                val piso = pisoAbaixo()
                if (solido(piso)) M.clamp(1f + (y - piso) * 1.2f, 1f, 4.5f) else 4.5f
            }
            alvoVy = (if (cmdSobe) 4.5f else 0f) - descida
            if (cmdSobe && !anda) { subindo = true; tSubida = 1.5f }
        }
        v += M.clamp(alvo - v, -6f * dt, 6f * dt)
        vy += (alvoVy - vy) * min(1f, dt * 5f)

        var nx = x + sin(yaw) * v * dt; var nz = z + cos(yaw) * v * dt
        val r = hypot(nx - 10f, nz - 5f)
        if (r > 85f) { nx = 10f + (nx - 10f) * 85f / r; nz = 5f + (nz - 5f) * 85f / r }   // o céu do reino tem fim
        var ny = y + vy * dt
        ny = min(ny, max(y, Casa.tetoVoo(nx, nz, y + 4.5f) - 4.6f))                   // por baixo de uma plataforma
        sonda?.let { f ->
            f.x = nx; f.y = ny; f.z = nz
            Casa.paredesVoo(f, 1.3f, .55f)
            nx = f.x; ny = f.y; nz = f.z
        }
        x = nx; z = nz; y = min(ny, 55f)
        val chao = pisoAbaixo()
        val minimo = if (chao > Casa.VAZIO + 1f) chao else Casa.AGUA
        if (y < minimo) { y = min(minimo, y + 9f * dt); if (vy < 0f) vy = 0f }
        if (!subindo && (cmdDesce || pousando) && tVoo > .6f && solido(chao) && abs(y - chao) < .15f) { aterrissar(chao); return }

        inclina += (M.clamp(rolagem * 3f, -1f, 1f) - inclina) * min(1f, dt * 4f)
        when {                     // passos na subida, galope pelo céu
            subindo -> tocar("Walk", .35f, 1.6f)
            v > 10.5f -> tocar("Sprint", .35f, .75f)
            v > 3f -> tocar("Canter", .35f, M.clamp(v / V_GALOPE, .6f, .95f))
            else -> tocar("Walk", .4f, if (pousando) 1.15f else .85f)
        }
    }

    /** anda no chão com as mesmas paredes, escadas e pisos do jogador; out = x e z depois das colisões */
    private fun colidir(nx: Float, nz: Float, out: FloatArray) {
        out[0] = nx; out[1] = nz
        val f = sonda ?: return
        f.x = nx; f.y = y; f.z = nz; Casa.prender(f)
        val cx = f.x; val cz = f.z
        val px = cx + sin(yaw) * .8f; val pz = cz + cos(yaw) * .8f      // o peito, à frente
        f.x = px; f.y = y; f.z = pz; Casa.prender(f)
        var ax = f.x - px; var az = f.z - pz
        if (hypot(ax, az) > 1f) { ax = 0f; az = 0f }
        out[0] = cx + ax; out[1] = cz + az
    }

    private fun noChao(dt: Float, o: Unicornio, pulo: Boolean, empina: Boolean) {
        if (empinandoMontado) { v = 0f; return }
        val anda = cmdForca > .15f
        var alvo = when {
            !anda -> 0f
            cmdForca < .6f -> 1.6f
            cmdForca < .95f -> 5f
            else -> 8.5f
        }
        var gira = 0f; val taxa = if (v < 2f) 3f else 2.3f
        if (anda) {
            val falta = M.angDiff(cmdRumo, yaw)
            gira = M.clamp(falta, -taxa * dt, taxa * dt)
            if (salto <= 0f) yaw += gira
            alvo *= max(.25f, cos(falta))
            if (v < .3f && abs(falta) > 1.6f) alvo = .6f   // vira andando no lugar
        }
        if (abs(o.y - y) < 2f && aFrente(o.x, o.z, 2.2f)) alvo = 0f
        if (salto <= 0f) v += M.clamp(alvo - v, -8f * dt, 3.6f * dt)

        if (pulo && salto <= 0f) {
            val nome = if (v > 6.4f) "Jump_Sprint" else if (v > 3.3f) "Jump_Canter" else "Jump_Walk"
            val rapidez = if (v > 3.3f) .8f else 1f
            v = max(v, 1.8f)
            tocar(nome, .14f, rapidez, false)
            duracaoPulo = (skel.anims[nome]?.dur ?: .7f) / rapidez
            salto = duracaoPulo - .05f
        }
        if (v > 0f) {
            val nx = x + sin(yaw) * v * dt; val nz = z + cos(yaw) * v * dt
            colidir(nx, nz, corr)
            // contra uma parede perde a velocidade
            val andou = hypot(corr[0] - x, corr[1] - z)
            if (andou < v * dt * .4f) v *= max(0f, 1f - dt * 6f)
            x = corr[0]; z = corr[1]
        }
        var chao = Casa.altura(x, z, y)
        if (Casa.naAgua(x, z) && chao < Casa.AGUA) chao = Casa.AGUA
        // beirada alta ou vazio: as asas abrem sozinhas e ele plana até o chão
        if (chao < y - 1.4f) { decolar(); if (voando) { subindo = false; pousando = true; vy = 0f; return } }
        if (chao > Casa.VAZIO + 1f) y += (chao - y) * min(1f, dt * 14f)

        inclina += (M.clamp(gira / max(1e-4f, taxa * dt), -1f, 1f) - inclina) * min(1f, dt * 4f)
        if (salto > 0f) { salto -= dt; return }
        if (empina && v < .5f) { v = 0f; tocar("Empinar", .2f, 1f, false); return }
        marcha()
    }

    private fun asasTick(dt: Float) {
        val quer = atv == Atv.MONTADO && voando
        asas = if (quer) min(1f, asas + dt / 1.2f) else max(0f, asas - dt / .9f)
        if (asas <= 0f) return
        val ritmo = if (subindo || vy > 1.2f) 1.45f else if (v > 9f) 1.0f else 1.15f
        asaFase = (asaFase + dt * ritmo * TAU) % TAU
        val forca = if (vy < -1f) .3f else if (subindo || vy > 1.2f) 1.1f else if (v > 9f) .7f else .9f
        asaForca += (forca - asaForca) * min(1f, dt * 2.5f)
    }

    /** ponto no espaço do unicórnio (metros, a partir dos pés) já inclinado e no mundo, sem a flutuação das ilhas */
    fun mundo(lx: Float, ly: Float, lz: Float, out: FloatArray) {
        val dy = ly - CENTRO
        val cr = cos(-rolagem); val sr = sin(-rolagem)
        val x1 = lx * cr - dy * sr; val y1 = lx * sr + dy * cr
        val ca = cos(-arfagem); val sa = sin(-arfagem)
        val y2 = y1 * ca - lz * sa; val z2 = y1 * sa + lz * ca
        val c = cos(yaw); val s = sin(yaw)
        out[0] = x + c * x1 + s * z2
        out[1] = y + CENTRO + y2
        out[2] = z - s * x1 + c * z2
    }

    /** onde está a sela (espaço do unicórnio, em metros) e quanto o dorso está empinado */
    fun sela(out: FloatArray) {
        val w = skel.world; val s = ossoSela * 16
        out[0] = w[s + 12] * ESCALA - SELA_X; out[1] = w[s + 13] * ESCALA - SELA_Y; out[2] = w[s + 14] * ESCALA - SELA_Z
        val a = ossoPeito * 16; val b = ossoAnca * 16
        out[3] = atan2(w[a + 13] - w[b + 13], w[a + 14] - w[b + 14]) - ARFAGEM
    }

    private fun posar(dt: Float) {
        t += dt * vel
        skel.sample(clip, t, repete, cur)
        // nas curvas, mistura com a variante Left/Right da marcha (Left = yaw crescendo)
        val n = clip.name
        if (repete && (atv == Atv.INDO || atv == Atv.MONTADO) && abs(inclina) > .05f && (n == "Walk" || n == "Canter" || n == "Sprint")) {
            val c = skel.anims[n + if (inclina > 0f) "_Left" else "_Right"]
            if (c != null) { skel.sample(c, t, true, lado); skel.blend(cur, lado, abs(inclina) * .5f, cur) }
        }
        if (mistura < 1f) {
            mistura = min(1f, mistura + dt / tempoMistura)
            saindo?.let { saindoT += dt * saindoVel; skel.sample(it, saindoT, saindoRepete, de) }
            skel.blend(de, cur, M.smooth(mistura), saida)
        } else saida.copyFrom(cur)
        mostrada.copyFrom(saida)
        if (abs(olhar) > .01f) for (k in pescoco) M.preRotY(olhar * .31f, mostrada.r, k * 4)
        skel.fk(mostrada)
        skel.skin()
    }

    private val tmp = FloatArray(3)
    private val ossoSela = dados.md.node("spine_04"); private val ossoAnca = dados.md.node("hips")

    /** ponto preso a um osso (deslocamento no espaço do modelo), já no mundo, sem a flutuação das ilhas */
    fun ponto(osso: Int, ox: Float, oy: Float, oz: Float, out: FloatArray) {
        val w = skel.world; val k = osso * 16
        tmp[0] = w[k] * ox + w[k + 4] * oy + w[k + 8] * oz + w[k + 12]
        tmp[1] = w[k + 1] * ox + w[k + 5] * oy + w[k + 9] * oz + w[k + 13]
        tmp[2] = w[k + 2] * ox + w[k + 6] * oy + w[k + 10] * oz + w[k + 14]
        mundo(tmp[0] * ESCALA, tmp[1] * ESCALA, tmp[2] * ESCALA, out)
    }

    private val o0 = FloatArray(3); private val oe = FloatArray(3)
    fun matriz(o: FloatArray, sobe: Float) {
        o.fill(0f)
        mundo(0f, 0f, 0f, o0)
        for (col in 0..2) {
            mundo(if (col == 0) 1f else 0f, if (col == 1) 1f else 0f, if (col == 2) 1f else 0f, oe)
            for (i in 0..2) o[col * 4 + i] = (oe[i] - o0[i]) * ESCALA
        }
        o[12] = o0[0]; o[13] = o0[1] + sobe; o[14] = o0[2]; o[15] = 1f
    }

    /** o jogador não atravessa o corpo */
    fun empurrar(f: Fighter) {
        if (abs(f.y - y) > 2.2f) return
        val fx = sin(yaw); val fz = cos(yaw)
        val a = M.clamp((f.x - x) * fx + (f.z - z) * fz, -.75f, .85f)
        val px = x + fx * a; val pz = z + fz * a
        val dx = f.x - px; val dz = f.z - pz; val d = hypot(dx, dz)
        val r = .72f
        if (d < r && d > .001f) { f.x = px + dx / d * r; f.z = pz + dz / d * r }
    }
}

/** Os dois unicórnios do santuário: Luna (branca) e Astro (azul-noite), e o rastro de brilhos deles. */
class Unicornios {
    private var lista: List<Unicornio> = emptyList()
    val todos: List<Unicornio> get() = lista

    // brilhos soltos: x, y, z, vy, idade, vida, cor, tamanho
    private val MAX = 140
    private val br = FloatArray(MAX * 8)
    private var prox = 0
    private var passo = 0f
    private var tempo = 0f
    private val p = FloatArray(3)
    private var cabeca = -1; private var casco = IntArray(0); private var rabo = IntArray(0)
    /** asas, passos de arco-íris e rastro do voo */
    val magia = MagiaVoo()

    private fun criar() {
        val d = UniDados.dados ?: return
        val a = Unicornio(0, d); val b = Unicornio(1, d)
        a.nascer(-12.4f, 54.2f, -.7f, true)
        b.nascer(-12.8f, 42.6f, .9f, false)
        rabo = intArrayOf(d.md.node("tail_05"), d.md.node("tail_08"), d.md.node("tail_11"), d.md.node("tail_14")).filter { it >= 0 }.toIntArray()
        cabeca = d.md.node("head"); casco = intArrayOf(d.md.node("rearToe.L"), d.md.node("rearToe.R"), d.md.node("frontToe.L"), d.md.node("frontToe.R"))
        lista = listOf(a, b)
    }

    fun tick(dt0: Float, jx: Float, jy: Float, jz: Float) {
        if (lista.isEmpty()) { criar(); if (lista.isEmpty()) return }
        val dt = min(dt0, .05f)
        if (dt <= 0f) return
        tempo += dt
        for (u in lista) u.tick(dt, lista[1 - u.id], jx, jy, jz)
        magia.tick(dt, lista, casco, rabo)
        for (i in 0 until MAX) { val k = i * 8; if (br[k + 4] < br[k + 5]) { br[k + 4] += dt; br[k + 1] += br[k + 3] * dt } }
        passo -= dt
        if (passo <= 0f) {
            passo = .06f
            for (u in lista) {
                val cores = if (u.id == 0) intArrayOf(0xfff1b8, 0xffc4e4, 0xd8b4ff) else intArrayOf(0x8ff6ff, 0xff7fd8, 0xb08cff)
                if (u.v > 3.3f && !u.voando) for (c in casco) {                       // poeira de estrela nos cascos
                    if (Random.nextInt(2) != 0) continue
                    u.ponto(c, 0f, 0f, 0f, p)
                    solta(p[0], p[1] + .08f, p[2], .25f, .9f + Random.nextFloat() * .7f, cores.random(), .045f, .2f)
                }
                if (u.comendo && Random.nextInt(4) == 0) {               // o capim mágico solta luz quando é comido
                    u.ponto(cabeca, 0f, -.12f, .16f, p)
                    solta(p[0], p[1], p[2], .45f, 1.3f, intArrayOf(0x9ffff0, 0xc9b2ff, 0xfff1b8).random(), .032f, .35f)
                }
                if (u.empinando) {
                    u.ponto(cabeca, 0f, .12f, .14f, p)
                    solta(p[0], p[1], p[2], -.2f, 1.1f, cores.random(), .05f, .5f)
                }
            }
        }
    }

    private fun solta(x: Float, y: Float, z: Float, vy: Float, vida: Float, cor: Int, tam: Float, espalha: Float) {
        val k = prox * 8; prox = (prox + 1) % MAX
        br[k] = x + (Random.nextFloat() - .5f) * espalha; br[k + 1] = y + (Random.nextFloat() - .3f) * espalha
        br[k + 2] = z + (Random.nextFloat() - .5f) * espalha
        br[k + 3] = vy; br[k + 4] = 0f; br[k + 5] = vida; br[k + 6] = cor.toFloat(); br[k + 7] = tam
    }

    /** entrega cada brilho (entra na mesma malha dos vaga-lumes) */
    fun brilhos(desenha: (Float, Float, Float, Float, Int) -> Unit) {
        for (i in 0 until MAX) {
            val k = i * 8
            if (br[k + 4] >= br[k + 5]) continue
            val resto = 1f - br[k + 4] / br[k + 5]
            desenha(br[k], br[k + 1], br[k + 2], br[k + 7] * resto, br[k + 6].toInt())
        }
        for (u in lista) {   // cintilar na ponta do chifre
            u.ponto(cabeca, 0f, .121f, .142f, p)
            val s = max(0f, sin(tempo * 2.3f + u.id * 2f))
            desenha(p[0], p[1], p[2], .012f + .045f * s * s * s * s, if (u.id == 0) 0xfff6c8 else 0xbdf6ff)
        }
    }

    fun empurrar(f: Fighter) { for (u in lista) u.empurrar(f) }
}

/** Desenho: o mesmo vértice com esqueleto do personagem, luz suave própria e a sombra no chão. */
class UnicornioGfx {
    private var prog: Gl.Prog? = null
    private var sombra: Gl.Prog? = null
    private var modelos: List<GpuModel> = emptyList()
    private var disco = 0
    private val m = FloatArray(16)
    private var magia: MagiaGfx? = null

    /** asas e passos: translúcidos, desenhados depois do cavaleiro */
    fun desenharMagia(us: Unicornios, vp: FloatArray, cam: FloatArray) {
        if (us.todos.isEmpty()) return
        (magia ?: MagiaGfx().also { magia = it }).desenhar(us, vp, cam)
    }

    private fun preparar(d: UniDados.Tudo) {
        prog = Gl.Prog(Shaders.SKIN_VS, FS)
        sombra = Gl.Prog(SOMBRA_VS, SOMBRA_FS)
        modelos = listOf(GpuModel(d.md.joints.size, d.md.textures, d.md.prims), GpuModel(d.md.joints.size, listOf(d.astro), d.md.prims))
        val n = 24
        val v = FloatArray((n + 2) * 2)
        for (i in 0..n) { val a = i * TAU / n; v[(i + 1) * 2] = cos(a); v[(i + 1) * 2 + 1] = sin(a) }
        val ids = IntArray(1); glGenVertexArrays(1, ids, 0); disco = ids[0]
        glBindVertexArray(disco)
        Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(v), v.size * 4)
        glEnableVertexAttribArray(0); glVertexAttribPointer(0, 2, GL_FLOAT, false, 0, 0)
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    fun desenhar(us: Unicornios, vp: FloatArray, cam: FloatArray) {
        val d = UniDados.dados ?: return
        if (us.todos.isEmpty()) return
        if (prog == null) preparar(d)
        val sobe = Flutua.a()
        // só o que está perto e na frente da câmera
        val vistos = us.todos.filter { u ->
            val h = sobe + u.y + 1f
            val w = vp[3] * u.x + vp[7] * h + vp[11] * u.z + vp[15]
            val x = vp[0] * u.x + vp[4] * h + vp[8] * u.z + vp[12]
            w > -2.5f && abs(x) < abs(w) + 5f && hypot(u.x - cam[0], u.z - cam[2]) < 75f
        }
        if (vistos.isEmpty()) return

        val s = sombra!!
        glUseProgram(s.id); glUniformMatrix4fv(s.u("uVP"), 1, false, vp, 0)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        glBindVertexArray(disco)
        for (u in vistos) {
            // no voo a sombra fica no chão lá embaixo e some com a altura
            val forca = if (u.sombraY < Casa.VAZIO + 1f) 0f else (1f - (u.y - u.sombraY) / 9f).coerceIn(0f, 1f)
            if (forca <= 0f) continue
            glUniform1f(s.u("uF"), forca)
            glUniform4f(s.u("uC"), u.x, sobe + u.sombraY + .075f, u.z, u.yaw)
            glDrawArrays(GL_TRIANGLE_FAN, 0, 26)
        }
        glDisable(GL_BLEND); glDepthMask(true)

        val p = prog!!
        glUseProgram(p.id)
        glUniformMatrix4fv(p.u("uVP"), 1, false, vp, 0)
        glUniform3f(p.u("uEye"), cam[0], cam[1], cam[2])
        glUniform1i(p.u("uT"), 0); glUniform1i(p.u("uJ"), 1)
        for (u in vistos) {
            val gm = modelos[u.id]
            glActiveTexture(GL_TEXTURE1); gm.uploadJoints(u.skel.jointMats)
            u.matriz(m, sobe)
            glUniformMatrix4fv(p.u("uM"), 1, false, m, 0)
            if (u.id == 0) glUniform4f(p.u("uMagia"), .72f, .60f, 1f, .12f) else glUniform4f(p.u("uMagia"), .35f, .85f, 1f, .42f)
            glActiveTexture(GL_TEXTURE0)
            for (q in gm.prims) { glBindTexture(GL_TEXTURE_2D, q.tex); glBindVertexArray(q.vao); glDrawElements(GL_TRIANGLES, q.count, GL_UNSIGNED_INT, 0) }
        }
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0); glActiveTexture(GL_TEXTURE0)
    }

    private companion object {
        /** uMagia: cor do contorno (rgb) e quanto a crina colorida acende sozinha (a) */
        const val FS = """in vec3 vN,vW;in vec2 vT;uniform sampler2D uT;uniform vec3 uEye;uniform vec4 uMagia;out vec4 o;
void main(){vec3 n=normalize(vN),v=normalize(uEye-vW);if(!gl_FrontFacing)n=-n;vec3 t=texture(uT,vT).rgb;
 float cima=n.y*.5+.5;vec3 luz=mix(vec3(.55,.47,.66),vec3(.86,.86,.93),cima)+vec3(.26,.23,.19)*max(dot(n,normalize(vec3(.4,.8,.5))),0.);
 vec3 c=t*luz;
 float vivo=smoothstep(.12,.45,max(t.r,max(t.g,t.b))-min(t.r,min(t.g,t.b)));c+=t*vivo*uMagia.a;
 float f=pow(1.-clamp(dot(n,v),0.,1.),3.);c+=uMagia.rgb*f*.38;
 o=vec4(min(c,vec3(1.)),1.);}"""
        const val SOMBRA_VS = """layout(location=0)in vec2 P;uniform mat4 uVP;uniform vec4 uC;out vec2 q;
void main(){q=P;float s=sin(uC.w),c=cos(uC.w);vec2 l=P*vec2(.72,1.45);
 gl_Position=uVP*vec4(uC.x+c*l.x+s*l.y,uC.y,uC.z-s*l.x+c*l.y,1.);}"""
        const val SOMBRA_FS = """in vec2 q;uniform float uF;out vec4 o;
void main(){float a=1.-smoothstep(.15,1.,length(q));o=vec4(.06,.03,.12,a*.42*uF);}"""
    }
}

/** medidas da sela (tools/unicornio/montaria.py) */
private const val SELA_X = .001f
private const val SELA_Y = 1.316f
private const val SELA_Z = .023f
private const val ARFAGEM = -.1578f
