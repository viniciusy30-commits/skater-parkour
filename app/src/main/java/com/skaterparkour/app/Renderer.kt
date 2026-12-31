package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import android.opengl.GLSurfaceView
import java.nio.ByteBuffer
import java.nio.ByteOrder
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.opengles.GL10
import kotlin.math.*

class Renderer(val ctx: Context, val input: Input, val hud: HudState, val audio: Audio) : GLSurfaceView.Renderer {
    var game: Game? = null; private set
    @Volatile var paused = false
    /** resolução do 3D em relação à tela (%), definida pela MainActivity */
    @Volatile var escalaImagem = 100
    @Volatile private var pendingAction: String? = "sala"
    private var gP: GpuModel? = null; private var gE: GpuModel? = null
    private lateinit var boxP: Gl.Prog; private var boxVao = 0
    private lateinit var wallP: Gl.Prog; private var wallVao = 0; private var wallN = 0; private var wallBuilt = false
    private lateinit var skyP: Gl.Prog; private var skyVao = 0; private var skyN = 0; private var skyVao2 = 0; private var skyN2 = 0
    /** malha de uma caixa da pista, com o centro e o raio para não desenhar o que está longe */
    private class CityMesh(val box: Box, val vao: Int, val n: Int, val x: Float, val z: Float, val r: Float, val lvao: Int = 0, val ln: Int = 0) { var key = 0f }
    private var cityOrder = ArrayList<CityMesh>(); private var cityOrderSrc: List<CityMesh>? = null; private var sortN = 0
    private var city = emptyList<CityMesh>(); private var cityFor = -1; private var cityBuilt = -1
    private var neon: DiscoMesh? = null; private var neonFail = false
    private val rip = FloatArray(16)
    private val shBuf = FloatArray(16); private val haBuf = FloatArray(32); private val hbBuf = FloatArray(32)
    // Medidor sem glFinish: não força a sincronização da fila nem altera o pacing do quadro.
    private var pfAcc = 0f; private var pfN = 0; private var pfWorst = 0f; private var pfStep = 0L; private var pfDraw = 0L
    private var msaaSamples = 0; private var cityTriangles = 0; private var wallTriangles = 0; private var neonTriangles = 0
    private var poolP: Gl.Prog? = null; private var waterP: Gl.Prog? = null; private var uwP: Gl.Prog? = null
    private var poolFail = false
    private class PoolGpu(val pool: Pool, val shell: Int, val shellN: Int, val water: Int, val waterN: Int)
    private var poolGpu = emptyList<PoolGpu>(); private var poolsFor = -1
    private var uwVao = 0
    /** piscinas retangulares (recortam o chão por retângulo) e a de água livre (recorta por textura de máscara) */
    private var rectPools = emptyList<Pool>(); private var maskPool: Pool? = null; private var maskTex = 0
    private val poolRect = FloatArray(48); private val rip8 = FloatArray(32)
    /** programas e malhas das piscinas, criados na primeira vez que o mapa tem água; se algo falhar, o jogo segue sem elas */
    private fun poolsReady(): Boolean {
        if (poolFail || Arena.pools.isEmpty()) return false
        try {
            if (poolP == null) { poolP = Gl.Prog(Shaders.POOL_VS, Shaders.POOL_FS); waterP = Gl.Prog(Shaders.WATER_VS, Shaders.WATER_FS); uwP = Gl.Prog(Shaders.UW_VS, Shaders.UW_FS)
                val v = IntArray(1); glGenVertexArrays(1, v, 0); uwVao = v[0] }
            if (poolsFor != Arena.pools.size) {
                poolGpu = Arena.pools.map { p -> val sh = PoolMesh.shell(p); val wt = PoolMesh.water(p)
                    PoolGpu(p, vao(sh, intArrayOf(3, 3, 3)), sh.size / PoolMesh.STRIDE, vao(wt, intArrayOf(3, 1)), wt.size / 4) }
                poolsFor = Arena.pools.size
                rectPools = Arena.pools.filter { it.mask == null }.take(12)
                if (maskTex != 0) { glDeleteTextures(1, intArrayOf(maskTex), 0); maskTex = 0 }
                maskPool = Arena.pools.firstOrNull { it.mask != null }
                maskPool?.mask?.let { m ->
                    val bb = ByteBuffer.allocateDirect(m.nx * m.nz).order(ByteOrder.nativeOrder())
                    for (k in 0 until m.nx * m.nz) bb.put(if (m.bits[k]) (-1).toByte() else 0.toByte())
                    bb.position(0)
                    val t = IntArray(1); glGenTextures(1, t, 0); maskTex = t[0]
                    glBindTexture(GL_TEXTURE_2D, maskTex); glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
                    glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, m.nx, m.nz, 0, GL_RED, GL_UNSIGNED_BYTE, bb)
                    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
                    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
                }
            }
        } catch (e: Throwable) { poolFail = true; return false }
        return true
    }
    private lateinit var skinP: Gl.Prog; private lateinit var floorP: Gl.Prog; private lateinit var barP: Gl.Prog; private lateinit var fxP: Gl.Prog
    private var gridVao = 0; private var gridN = 0
    private var floorVao = 0; private var barVao = 0; private var barN = 0; private var fxVao = 0; private var fxBuf = 0
    private var fxData = ByteBuffer.allocateDirect(4096 * 8 * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
    private val PM = FloatArray(16); private val VM = FloatArray(16); private val VP = FloatArray(16)
    private val salaModel = FloatArray(16)
    private var w = 1; private var h = 1
    private var last = 0L
    @Volatile private var loaded = false
    /** os dois modelos usam o mesmo esqueleto: dá para trocar o corpo inteiro ou misturar as peças */
    @Volatile private var modelos: List<ModelData> = emptyList()
    @Volatile private var pecas: Pecas? = null
    /** peça escolhida em cada parte (0 = clássica, 1 = rebel); a lista nunca é alterada, só trocada */
    @Volatile var look: IntArray = lookSalvo(); private set
    @Volatile private var lookMudou = false
    /** tela de personalização: desenha só o personagem */
    @Volatile var provador = false
    @Volatile var provaGiro = 0f
    @Volatile var provaZoom = false
    private var provaSkel: Skel? = null; private var provaPose: Pose? = null; private var provaT = 0f
    private val provaM = FloatArray(16)

    fun vestir(novo: IntArray) {
        look = novo.clone(); lookMudou = true
        ctx.getSharedPreferences("skin", 0).edit().putString("pecas", look.joinToString("")).apply()
    }

    private fun lookSalvo(): IntArray {
        val prefs = ctx.getSharedPreferences("skin", 0)
        val s = prefs.getString("pecas", null)
        if (s != null && s.length == Pecas.TOTAL && s.all { it == '0' || it == '1' }) return IntArray(Pecas.TOTAL) { s[it] - '0' }
        // quem ainda não personalizou continua com a skin que já usava
        val antes = if (prefs.getBoolean("idx_v2", false)) prefs.getInt("idx", 0).coerceIn(0, 1)
            else if (prefs.getInt("idx", 0) == 2) 1 else 0
        return IntArray(Pecas.TOTAL) { antes }
    }

    private fun aplicarLook() {
        val m = modelos; if (m.isEmpty()) return
        lookMudou = false
        val l = look
        val p = pecas
        gP?.release()
        // tudo do mesmo modelo: usa a malha original, sem nenhum corte
        gP = if (p == null || l.all { it == l[0] }) GpuModel(m[l[0]]) else p.montar(l, m)
    }

    private fun desenharProvador(d: Triple<ModelData, AnimSet, Pair<ModelData, AnimSet>>, dt: Float) {
        val gm = gP ?: return
        val sk = provaSkel ?: Skel(d.first, d.second).also { provaSkel = it; provaPose = Pose(it.n) }
        val pose = provaPose!!
        provaT += dt
        sk.anims["MAP_Idle"]?.let { sk.sample(it, provaT, true, pose) }
        sk.fk(pose); sk.skin()
        val quadril = FloatArray(3); sk.local(sk.hips, quadril)
        val a = provaGiro - sk.heading()
        val co = cos(a); val se = sin(a)
        provaM.fill(0f)
        provaM[0] = co; provaM[2] = -se; provaM[5] = 1f; provaM[8] = se; provaM[10] = co; provaM[15] = 1f
        provaM[12] = -(co * quadril[0] + se * quadril[2]); provaM[14] = -(-se * quadril[0] + co * quadril[2])
        val asp = w / h.toFloat()
        val fov = 30f * PI.toFloat() / 180f
        val alto = if (provaZoom) 0.62f else 2.05f
        val alvoY = if (provaZoom) quadril[1] + 0.58f else 0.88f
        val dist = alto / 2f / tan(fov / 2f)
        // a câmera anda para a direita, para o personagem ficar no espaço livre à esquerda do painel
        val k = min(w / 844f, h / 390f)
        val meioLivre = ((w / k - 396f) / 2f) / (w / k) * 2f - 1f
        val lado = -meioLivre * alto / 2f * asp
        M.perspective(fov, asp, 0.1f, 30f, PM)
        M.lookAt(lado, alvoY, dist, lado, alvoY, 0f, VM); M.mul(PM, VM, VP)
        glClearColor(0.20f, 0.13f, 0.22f, 1f); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        glEnable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDepthMask(true)
        glUseProgram(skinP.id)
        glUniformMatrix4fv(skinP.u("uVP"), 1, false, VP, 0); glUniformMatrix4fv(skinP.u("uM"), 1, false, provaM, 0)
        glUniform3f(skinP.u("uEye"), lado, alvoY, dist)
        glUniform1i(skinP.u("uT"), 0); glUniform1i(skinP.u("uJ"), 1); glUniform1f(skinP.u("uBeat"), 0f)
        glUniform1f(skinP.u("uRobot"), 0f); glUniform1f(skinP.u("uFlash"), 0f); glUniform2f(skinP.u("uHolo"), -1f, 0f)
        glUniform1f(skinP.u("uHoloD"), 0f); glUniform1f(skinP.u("uPower"), 1f); glUniform3f(skinP.u("uGlow"), 0f, 0f, 0f)
        glActiveTexture(GL_TEXTURE1); gm.uploadJoints(sk.jointMats)
        glActiveTexture(GL_TEXTURE0)
        for (p in gm.prims) { glBindTexture(GL_TEXTURE_2D, p.tex); glBindVertexArray(p.vao); glDrawElements(GL_TRIANGLES, p.count, GL_UNSIGNED_INT, 0) }
        glBindVertexArray(0)
    }
    @Volatile private var data: Triple<ModelData, AnimSet, Pair<ModelData, AnimSet>>? = null
    private var gameJson = ""
    private var gaspJson = ""
    private var motion: ByteArray? = null
    private var barTrack: ByteArray? = null
    private var ledgeTrack: ByteArray? = null
    private var stTrack: ByteArray? = null
    private var wallTrack: ByteArray? = null
    private var pkTrack: ByteArray? = null
    private var fxTrack: ByteArray? = null
    private var plTrack: ByteArray? = null
    private var glTrack: ByteArray? = null
    private var bfTrack: ByteArray? = null
    private var p4Track: ByteArray? = null
    private var paTrack: ByteArray? = null
    private var wcTrack: ByteArray? = null
    private var lcTrack: ByteArray? = null
    private var bmTrack: ByteArray? = null
    private var ldTrack: ByteArray? = null
    private var wnTrack: ByteArray? = null
    @Volatile var error: String? = null

    fun action(a: String) { pendingAction = a }
    val sala: SalaJogo? get() = game?.takeIf { it.mode == 3 && !it.viewer && !it.editing }?.sala

    override fun onSurfaceCreated(gl: GL10?, cfg: EGLConfig?) {
        // Nomes GL e caches pertencem ao contexto anterior; não podem ser reutilizados.
        vaoBuf.clear()
        gP = null; gE = null; salaGfx = null; uniGfx = null
        city = emptyList(); cityFor = -1; cityBuilt = -1
        cityOrder = ArrayList(); cityOrderSrc = null; sortN = 0
        wallVao = 0; wallN = 0; wallBuilt = false
        neon = null; neonFail = false
        poolP = null; waterP = null; uwP = null; poolFail = false
        poolGpu = emptyList(); poolsFor = -1; rectPools = emptyList(); maskPool = null; maskTex = 0; uwVao = 0
        last = 0L
        skinP = Gl.Prog(Shaders.SKIN_VS, Shaders.SKIN_FS)
        floorP = Gl.Prog(Shaders.FLOOR_VS, Shaders.FLOOR_FS)
        barP = Gl.Prog(Shaders.BAR_VS, Shaders.BAR_FS)
        fxP = Gl.Prog(Shaders.FX_VS, Shaders.FX_FS)
        val samples = IntArray(1); glGetIntegerv(GL_SAMPLES, samples, 0); msaaSamples = samples[0]
        // caixas do parkour: cubo unitário com normais
        boxP = Gl.Prog(Shaders.BOX_VS, Shaders.BOX_FS)
        val cube = ArrayList<Float>()
        for (axis in 0 until 3) for (side in 0..1) {
            for ((u, v) in listOf(0 to 0, 1 to 0, 0 to 1, 0 to 1, 1 to 0, 1 to 1)) {
                val p = FloatArray(3); p[axis] = side.toFloat(); p[(axis + 1) % 3] = u.toFloat(); p[(axis + 2) % 3] = v.toFloat()
                p.forEach { cube.add(it) }
                for (k in 0 until 3) cube.add(if (k == axis) side * 2f - 1f else 0f)
            }
        }
        boxVao = vao(cube.toFloatArray(), intArrayOf(3, 3))
        wallP = Gl.Prog(Shaders.WALL_VS, Shaders.WALL_FS); wallVao = 0; wallN = 0; wallBuilt = false; city = emptyList()
        skyP = Gl.Prog(Shaders.SKY_VS, Shaders.SKY_FS)
        TechCity.skyline().let { skyVao = vao(it, intArrayOf(3, 3, 3)); skyN = it.size / TechWall.STRIDE }
        TechCity.skyline(false).let { skyVao2 = vao(it, intArrayOf(3, 3, 3)); skyN2 = it.size / TechWall.STRIDE }
        // chão
        run { val n = 40; val c = 3f; val v = ArrayList<Float>()
            for (i in -n until n) for (j in -n until n) { val x0 = i * c; val z0 = j * c; val x1 = x0 + c; val z1 = z0 + c
                for (p in listOf(x0 to z0, x1 to z0, x0 to z1, x1 to z0, x1 to z1, x0 to z1)) { v.add(p.first); v.add(0f); v.add(p.second) } }
            gridN = v.size / 3; gridVao = vao(v.toFloatArray(), intArrayOf(3)) }
        floorVao = vao(floatArrayOf(-260f, 0f, -260f, -260f, 0f, 260f, 260f, 0f, -260f, 260f, 0f, -260f, -260f, 0f, 260f, 260f, 0f, 260f), intArrayOf(3))
        // barras de som em anel
        val d = ArrayList<Float>(); val N = 96
        for (i in 0 until N) {
            val a = i / N.toFloat() * 6.2832f; val wd = 0.028f; val r = 16f; val c = if (i % 24 < 12) 0f else 1f
            fun q(da: Float, y: Float) { d.add(cos(a + da) * r); d.add(y); d.add(sin(a + da) * r); d.add(i.toFloat()); d.add(c); d.add(0f) }
            q(-wd, 0f); q(wd, 0f); q(-wd, 1f); q(-wd, 1f); q(wd, 0f); q(wd, 1f)
        }
        barN = d.size / 6; barVao = vao(d.toFloatArray(), intArrayOf(3, 3))
        val v = IntArray(1); glGenVertexArrays(1, v, 0); fxVao = v[0]; glBindVertexArray(fxVao)
        val b = IntArray(1); glGenBuffers(1, b, 0); fxBuf = b[0]; glBindBuffer(GL_ARRAY_BUFFER, fxBuf)
        glBufferData(GL_ARRAY_BUFFER, 4096 * 8 * 4, null, GL_DYNAMIC_DRAW)
        glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, false, 32, 0)
        glEnableVertexAttribArray(1); glVertexAttribPointer(1, 4, GL_FLOAT, false, 32, 12)
        glEnableVertexAttribArray(2); glVertexAttribPointer(2, 1, GL_FLOAT, false, 32, 28)
        glBindVertexArray(0)
        // recarrega GPU (o contexto pode ter sido recriado)
        if (data == null) startLoading()
    }

    /** buffer de cada malha criada por [vao], para poder apagar as malhas antigas quando o mapa é refeito */
    private val vaoBuf = HashMap<Int, Int>()
    private fun freeVao(id: Int) {
        if (id == 0) return
        glDeleteVertexArrays(1, intArrayOf(id), 0)
        vaoBuf.remove(id)?.let { glDeleteBuffers(1, intArrayOf(it), 0) }
    }
    private fun vao(a: FloatArray, layout: IntArray): Int {
        val v = IntArray(1); glGenVertexArrays(1, v, 0); glBindVertexArray(v[0])
        vaoBuf[v[0]] = Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(a), a.size * 4)
        val stride = layout.sum() * 4; var off = 0
        layout.forEachIndexed { i, n -> glEnableVertexAttribArray(i); glVertexAttribPointer(i, n, GL_FLOAT, false, stride, off); off += n * 4 }
        glBindVertexArray(0); return v[0]
    }

    private fun startLoading() {
        Thread {
            try {
                val am = ctx.assets
                hud.loadMsg = "Carregando o Neon Drift…"
                val mp = ModelData(am.readAll("g/player_rebel.mdl")); val ap = AnimSet(am.readAll("g/player.anm"))
                hud.loadMsg = "Carregando as animações…"
                ap.merge(AnimSet(am.readAll("g/gasp.anm")))
                ap.merge(AnimSet(am.readAll("g/bar.anm")))
                barTrack = am.readAll("g/bar.trk")
                ap.merge(AnimSet(am.readAll("g/ledge.anm")))
                ledgeTrack = am.readAll("g/ledge.trk")
                ap.merge(AnimSet(am.readAll("g/st.anm")))
                stTrack = am.readAll("g/st.trk")
                ap.merge(AnimSet(am.readAll("g/wall.anm")))
                wallTrack = am.readAll("g/wall.trk")
                ap.merge(AnimSet(am.readAll("g/pk.anm")))
                pkTrack = am.readAll("g/pk.trk")
                ap.merge(AnimSet(am.readAll("g/fx.anm")))
                fxTrack = am.readAll("g/fx.trk")
                ap.merge(AnimSet(am.readAll("g/pl.anm")))
                plTrack = am.readAll("g/pl.trk")
                ap.merge(AnimSet(am.readAll("g/gl.anm")))
                glTrack = am.readAll("g/gl.trk")
                ap.merge(AnimSet(am.readAll("g/wn.anm")))
                wnTrack = am.readAll("g/wn.trk")
                ap.merge(AnimSet(am.readAll("g/bf.anm")))
                bfTrack = am.readAll("g/bf.trk")
                ap.merge(AnimSet(am.readAll("g/p4.anm")))
                p4Track = am.readAll("g/p4.trk")
                ap.merge(AnimSet(am.readAll("g/ld.anm")))
                ldTrack = am.readAll("g/ld.trk")
                ap.merge(AnimSet(am.readAll("g/wc.anm")))
                wcTrack = am.readAll("g/wc.trk")
                ap.merge(AnimSet(am.readAll("g/lc.anm")))
                lcTrack = am.readAll("g/lc.trk")
                ap.merge(AnimSet(am.readAll("g/bm.anm")))
                bmTrack = am.readAll("g/bm.trk")
                ap.merge(AnimSet(am.readAll("g/pa.anm")))
                paTrack = am.readAll("g/pa.trk")
                ap.merge(AnimSet(am.readAll("g/ps.anm")))
                try { ap.merge(AnimSet(am.readAll("g/montaria.anm"))) } catch (t: Throwable) { android.util.Log.e("Montaria", "animações", t) }
                try { ap.merge(AnimSet(am.readAll("g/voo.anm"))) } catch (t: Throwable) { android.util.Log.e("Voo", "animações", t) }
                gaspJson = String(am.readAll("g/gasp.json"), Charsets.UTF_8)
                motion = am.readAll("g/gasp.mm")
                hud.loadMsg = "Carregando o Cyan Sentinel…"
                val me = ModelData(am.readAll("g/enemy.mdl")); val ae = AnimSet(am.readAll("g/enemy.anm"))
                gameJson = String(am.readAll("g/gamedata.json"), Charsets.UTF_8)
                val classic = ModelData(am.readAll("g/player_classic.mdl"))
                modelos = listOf(classic, mp)
                // se o arquivo das peças faltar ou estiver ruim, o jogo abre igual e troca só o corpo inteiro
                pecas = try { Pecas(am.readAll("g/pecas.bin")) } catch (_: Throwable) { null }
                data = Triple(mp, ap, me to ae)
                hud.loadMsg = "Preparando a arena…"
            } catch (e: Throwable) { error = e.toString(); hud.loadMsg = "Erro ao carregar: " + e.message }
        }.start()
    }

    override fun onSurfaceChanged(gl: GL10?, width: Int, height: Int) { w = width; h = height; glViewport(0, 0, w, h) }
    // a resolução é fixa (ver MainActivity): não há redução automática de qualidade durante o jogo

    private var proximoQuadro = 0L
    /** segura o quadro até a hora dele, conforme o FPS escolhido no menu (a folga de 3 ms deixa a tela sincronizar) */
    private fun limitarFps() {
        val intervalo = 1_000_000_000L / Config.fps
        val agora = System.nanoTime()
        proximoQuadro += intervalo
        // atrasado (ou voltando de uma pausa): recomeça daqui, sem tentar "recuperar" quadros
        if (proximoQuadro < agora - intervalo || proximoQuadro > agora + intervalo * 2) proximoQuadro = agora
        val espera = proximoQuadro - agora - 3_000_000L
        if (espera > 0) try { Thread.sleep(espera / 1_000_000L, (espera % 1_000_000L).toInt()) } catch (_: InterruptedException) {}
    }

    override fun onDrawFrame(gl: GL10?) {
        limitarFps()
        val now = System.nanoTime()
        val rawDt = if (last == 0L) 0.016f else (now - last) / 1e9f
        last = now
        // Ignora intervalos de inatividade/retomada; o jogo continua usando dt limitado para não saltar a simulação.
        val sampleDt = if (rawDt in 0f..0.25f) rawDt else 0f
        val dt = rawDt.coerceIn(0.001f, 0.05f)
        val d = data
        if (d != null && (gP == null || game == null)) {
            gP = null; aplicarLook(); gE = GpuModel(d.third.first)
            if (game == null) {
                val g = Game(audio, input, hud); g.load(gameJson); g.loadGasp(gaspJson); motion?.let { g.loadMotion(it) }; motion = null
                barTrack?.let { g.loadBar(it) }; barTrack = null
                ledgeTrack?.let { g.loadLedge(it) }; ledgeTrack = null
                stTrack?.let { g.loadLedge(it) }; stTrack = null
                wallTrack?.let { g.loadLedge(it) }; wallTrack = null
                pkTrack?.let { g.loadLedge(it) }; pkTrack = null
                fxTrack?.let { g.loadLedge(it) }; fxTrack = null
                plTrack?.let { g.loadLedge(it) }; plTrack = null
                glTrack?.let { g.loadLedge(it) }; glTrack = null
                wnTrack?.let { g.loadLedge(it) }; wnTrack = null
                bfTrack?.let { g.loadLedge(it) }; bfTrack = null
                p4Track?.let { g.loadLedge(it) }; p4Track = null
                paTrack?.let { g.loadLedge(it) }; paTrack = null
                ldTrack?.let { g.loadLedge(it) }; ldTrack = null
                wcTrack?.let { g.loadLedge(it) }; wcTrack = null
                lcTrack?.let { g.loadLedge(it) }; lcTrack = null
            bmTrack?.let { g.loadLedge(it) }; bmTrack = null
                g.init(Fighter(Skel(d.first, d.second), true), List(Game.MAX_E) { Fighter(Skel(d.third.first, d.third.second), false) })
                game = g; audio.start()
            }
            hud.loading = false
        }
        val g = game
        glClearColor(0.028f, 0.018f, 0.062f, 1f); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        if (g == null) return
        if (lookMudou) aplicarLook()
        if (provador && d != null) { desenharProvador(d, dt); return }
        pendingAction?.let { a ->
            pendingAction = null
            if (a != "editor") g.stopEditor()
            when (a) {
                "sala" -> try { g.openSala() } catch (t: Throwable) { CrashCasa.registrar(ctx, "openSala", t) }
                "ilha_casa" -> try { g.openSala(circular = true) } catch (t: Throwable) { CrashCasa.registrar(ctx, "ilhaCasa", t) }
                "restart" -> g.reset()
                "dance" -> g.startParty()
                "fight" -> g.startFight()
                "train" -> g.startTraining(false)
                "train2" -> g.startTraining(true)
                "viewer" -> g.startViewer()
                "parkour" -> g.openParkour(false)
                "editor" -> g.startEditor(ctx)
                "custom" -> g.openCustom(LevelStore.load(ctx))
                "neon" -> g.openCustom(LLevel.fromJson(org.json.JSONObject(String(ctx.assets.readAll("g/neon_city.json"), Charsets.UTF_8))))
                else -> if (a.startsWith("v:")) g.viewerCmd(a)
            }
        }
        val t1 = System.nanoTime()
        if (!paused) g.step(dt) else {
            g.P.f.pose()
            for (i in g.enemies.indices) { val e = g.enemies[i]; if (e.active) e.f.pose() }
        }
        val t2 = System.nanoTime()
        draw(g)
        if (!paused && g.sala != null && sampleDt > 0f) Diag.quadro(sampleDt, (System.nanoTime() - t1) / 1e6f)
        if (sampleDt == 0f) { pfAcc = 0f; pfN = 0; pfWorst = 0f; pfStep = 0L; pfDraw = 0L }
        if (hud.showPerf && sampleDt > 0f) {
            val t3 = System.nanoTime()
            pfAcc += sampleDt; pfN++; if (sampleDt > pfWorst) pfWorst = sampleDt; pfStep += t2 - t1; pfDraw += t3 - t2
            if (pfAcc >= 0.5f) {
                val n = pfN.coerceAtLeast(1)
                hud.perf = String.format("%.0f fps · quadro %.1f ms · pico %.0f ms · lógica %.1f · desenho CPU %.1f ms", n / pfAcc, pfAcc / n * 1000f, pfWorst * 1000f, pfStep / n / 1e6f, pfDraw / n / 1e6f)
                val imageScale = escalaImagem
                hud.perf2 = if (g.sala != null) {
                    String.format("imagem %d%% · MSAA %dx · MUNDO %dk [pedaços %d/%d · níveis %d · por nível %d/%d/%d/%d/%dk] · vidro alpha %s %d tri", imageScale, msaaSamples, (salaGfx?.mundoTrianglesDrawn ?: 0) / 1000, salaGfx?.mundoChunksVisiveis ?: 0, salaGfx?.mundoChunksTotal ?: 0, salaGfx?.mundoNiveis ?: 0, (salaGfx?.mundoTrisNivel?.get(0) ?: 0) / 1000, (salaGfx?.mundoTrisNivel?.get(1) ?: 0) / 1000, (salaGfx?.mundoTrisNivel?.get(2) ?: 0) / 1000, (salaGfx?.mundoTrisNivel?.get(3) ?: 0) / 1000, (salaGfx?.mundoTrisNivel?.get(4) ?: 0) / 1000, if (hud.skipGlassAlphaForTest) "OFF" else "ON", salaGfx?.glassAlphaTrianglesSubmitted ?: 0)
                } else {
                    String.format("imagem %d%% · MSAA %dx · MUNDO %dk + cidade %dk + paredes %dk + DMSH %dk tri", imageScale, msaaSamples, (salaGfx?.mundoTrianglesDrawn ?: 0) / 1000, cityTriangles / 1000, wallTriangles / 1000, neonTriangles / 1000)
                }
                pfAcc = 0f; pfN = 0; pfWorst = 0f; pfStep = 0L; pfDraw = 0L
            }
        }
    }

    private var salaGfx: SalaGfx? = null
    private var uniGfx: UnicornioGfx? = null
    private var uniFalhou = false
    private fun desenharSala(g: Game, s: SalaJogo) {
        if (CrashCasa.erro != null) { glClearColor(0.1f, 0f, 0f, 1f); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT); return }
        try { desenharSalaOk(g, s) } catch (t: Throwable) { CrashCasa.registrar(ctx, "desenharSala", t) }
    }
    private fun desenharSalaOk(g: Game, s: SalaJogo) {
        glEnable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDepthMask(true)
        val gfx = salaGfx ?: SalaGfx(ctx).also { salaGfx = it }
        gfx.draw(s, VP, g.cam)
        if (!s.ilhaCasaRedonda && !s.torre.dentro && !uniFalhou) try {
            (uniGfx ?: UnicornioGfx().also { uniGfx = it }).desenhar(s.unicornios, VP, g.cam)
        } catch (t: Throwable) {   // se o aparelho não aguentar, o mapa segue sem eles
            uniFalhou = true
            android.util.Log.e("Unicornios", "desenho", t)
            try { java.io.File(ctx.getExternalFilesDir(null), "erro-unicornios.txt").writeText(t.stackTraceToString()) } catch (_: Throwable) {}
            glDisable(GL_BLEND); glDepthMask(true); glBindVertexArray(0); glActiveTexture(GL_TEXTURE0)
        }
        glUseProgram(skinP.id)
        glUniformMatrix4fv(skinP.u("uVP"), 1, false, VP, 0)
        glUniform3f(skinP.u("uEye"), g.cam[0], g.cam[1], g.cam[2])
        glUniform1i(skinP.u("uT"), 0); glUniform1i(skinP.u("uJ"), 1); glUniform1f(skinP.u("uBeat"), 0f)
        glUniform1f(skinP.u("uRobot"), 0f); glUniform2f(skinP.u("uHolo"), -1f, 0f); glUniform1f(skinP.u("uHoloD"), 0f); glUniform1f(skinP.u("uPower"), 1f)
        val gm = gP!!
        // o adversário é uma figura branca, da cor do lugar
        if (!s.noTelescopio && !Diag.desligado(Diag.PERSONAGEM)) desenharPersonagemSala(g.P.f, gm, 0f)
        s.adversario?.let { desenharPersonagemSala(it, gm, 0.75f) }
        glBindVertexArray(0)
        if (!s.torre.dentro) gfx.drawTransparente(s, VP, g.cam, hud.skipGlassAlphaForTest)
        if (!s.ilhaCasaRedonda && !s.torre.dentro && !uniFalhou) try {
            uniGfx?.desenharMagia(s.unicornios, VP, g.cam)
        } catch (t: Throwable) {
            uniFalhou = true
            android.util.Log.e("Unicornios", "asas", t)
            try { java.io.File(ctx.getExternalFilesDir(null), "erro-unicornios.txt").writeText(t.stackTraceToString()) } catch (_: Throwable) {}
            glDisable(GL_BLEND); glDepthMask(true); glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        }
        // respingos, gotas e bolhas do nado
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE); glDepthMask(false)
        desenharPartes(g, true)
        glDisable(GL_BLEND); glDepthMask(true); glBindVertexArray(0)
        gfx.veu(g.camUnder)
        gfx.flash(g.tpFlash)
    }

    private fun desenharPersonagemSala(f: Fighter, gm: GpuModel, flash: Float) {
        glActiveTexture(GL_TEXTURE1); gm.uploadJoints(f.skel.jointMats)
        // as ilhas flutuam: o personagem sobe e desce junto com o chão onde pisa
        System.arraycopy(f.model, 0, salaModel, 0, 16)
        salaModel[13] += if (Arena.somentePlataformaCasa) 0f else Flutua.em(f.x)   // a ilha do mar não flutua
        glUniformMatrix4fv(skinP.u("uM"), 1, false, salaModel, 0)
        glUniform1f(skinP.u("uFlash"), flash)
        glActiveTexture(GL_TEXTURE0)
        for (p in gm.prims) { glBindTexture(GL_TEXTURE_2D, p.tex); glBindVertexArray(p.vao); glDrawElements(GL_TRIANGLES, p.count, GL_UNSIGNED_INT, 0) }
    }

    private fun desenharPartes(g: Game, naCasa: Boolean = false) {
        val n = min(g.parts.size, 4096)
        if (n > 0) {
            fxData.position(0)
            for (i in 0 until n) { val q = g.parts[i]; fxData.put(q.x); fxData.put(q.y); fxData.put(q.z); fxData.put(q.r); fxData.put(q.g); fxData.put(q.b); fxData.put(min(1f, q.life / q.max * 1.6f)); fxData.put(q.s) }
            fxData.position(0)
            glUseProgram(fxP.id); glUniformMatrix4fv(fxP.u("uVP"), 1, false, VP, 0); glUniform1f(fxP.u("uH"), h * 1.25f)
            glBindVertexArray(fxVao); glBindBuffer(GL_ARRAY_BUFFER, fxBuf); glBufferSubData(GL_ARRAY_BUFFER, 0, n * 32, fxData)
            if (naCasa) glEnable(GL_DEPTH_TEST) else glDisable(GL_DEPTH_TEST); glDrawArrays(GL_POINTS, 0, n)
        }
    }

    private fun draw(g: Game) {
        cityTriangles = 0; wallTriangles = 0; neonTriangles = 0
        val asp = w / h.toFloat()
        val naSala = g.sala != null   // dentro da casa: plano de corte mais longe => o chão e as paredes não piscam
        M.perspective((if (Abertura.camera) 46f else g.fov) * PI.toFloat() / 180f, asp, if (naSala) 0.14f else 0.08f, if (g.sala?.ilhaCasaRedonda == true) 420f else if (naSala) 150f else 110f, PM)
        M.lookAt(g.cam[0], g.cam[1], g.cam[2], g.cam[3], g.cam[4], g.cam[5], VM); M.mul(PM, VM, VP)
        g.sala?.let { desenharSala(g, it); return }
        val bt = (g.t / Audio.BEAT) % 1f; val beat = (1f - bt).pow(3)
        glEnable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDepthMask(true)
        if (cityFor != g.courseVer) {
            neon?.release(); neon = null; neonFail = false
            if (cityFor >= 0) {   // libera a GPU das malhas do mapa anterior
                for (m in city) { freeVao(m.vao); freeVao(m.lvao) }
                if (wallVao != 0) freeVao(wallVao)
                for (pg in poolGpu) { freeVao(pg.shell); freeVao(pg.water) }
                cityOrder = ArrayList(); cityOrderSrc = null
            }
            cityFor = g.courseVer; city = emptyList(); wallVao = 0; wallN = 0; wallBuilt = false; poolsFor = -1; poolGpu = emptyList()
        }
        val street = g.mode == 3 && !g.viewer
        if (street) {   // céu e cidade ao fundo
            glClearColor(TechCity.ZENITH[0], TechCity.ZENITH[1], TechCity.ZENITH[2], 1f); glClear(GL_COLOR_BUFFER_BIT)
            glDisable(GL_DEPTH_TEST); glUseProgram(skyP.id); glUniformMatrix4fv(skyP.u("uVP"), 1, false, VP, 0)
            glUniform3f(skyP.u("uOff"), g.cam[0], 0f, g.cam[2]); if (g.course.map >= 1) { glBindVertexArray(skyVao2); glDrawArrays(GL_TRIANGLES, 0, skyN2) } else { glBindVertexArray(skyVao); glDrawArrays(GL_TRIANGLES, 0, skyN) }; glEnable(GL_DEPTH_TEST)
            val meshLvl = g.course.level?.mesh?.isNotEmpty() == true
            if (city.isEmpty() && cityBuilt != g.courseVer) { cityBuilt = g.courseVer; city = g.course.boxes.filter { TechCity.has(it) && !(meshLvl && it.tint != null) }.map { b ->
                val detailed = TechCity.build(b, g.course)
                val lowDetail = if (b.style == 10 || b.style == 12) TechCity.lite(b) else null
                CityMesh(b, vao(detailed, intArrayOf(3, 3, 3)), detailed.size / TechWall.STRIDE,
                    (b.x0 + b.x1) / 2f, (b.z0 + b.z1) / 2f, hypot(b.x1 - b.x0, b.z1 - b.z0) / 2f + 1f,
                    lowDetail?.let { vao(it, intArrayOf(3, 3, 3)) } ?: 0, lowDetail?.size?.div(TechWall.STRIDE) ?: 0)
            } }
        }
        // chão
        glUseProgram(floorP.id)
        glUniformMatrix4fv(floorP.u("uVP"), 1, false, VP, 0)
        glUniform3f(floorP.u("uEye"), g.cam[0], g.cam[1], g.cam[2]); glUniform2f(floorP.u("uA"), g.bodyX, g.bodyZ); glUniform2f(floorP.u("uB"), g.warnX, g.warnZ)
        val sh = shBuf; java.util.Arrays.fill(sh, 0f); var ns = 0
        for (i in g.enemies.indices) {
            if (ns >= 8) break
            val e = g.enemies[i]
            if (!e.active) continue
            sh[ns * 2] = e.f.x; sh[ns * 2 + 1] = e.f.z; ns++
        }
        glUniform2fv(floorP.u("uS"), 8, sh, 0); glUniform1i(floorP.u("uN"), ns)
        glUniform2f(floorP.u("uRing"), g.warnPhase, 0f); glUniform1f(floorP.u("uWarn"), g.warn)
        glUniform1f(floorP.u("uBeat"), beat); glUniform1f(floorP.u("uBar"), floor(g.t / Audio.BEAT))
        val pk = g.mode == 3 && !g.viewer
        glUniform2f(floorP.u("uC"), if (pk) g.bodyX else 0f, if (pk) g.bodyZ else 0f); glUniform1f(floorP.u("uPk"), if (pk) 1f else 0f)
        for (i in 0 until 4) { val q = g.rips.getOrNull(i); rip[i * 4] = q?.x ?: 0f; rip[i * 4 + 1] = q?.z ?: 0f; rip[i * 4 + 2] = if (q != null) g.t - q.t0 else -1f; rip[i * 4 + 3] = q?.k ?: 0f }
        glUniform4fv(floorP.u("uRip"), 4, rip, 0)
        val pools = pk && poolsReady()
        val np = if (pools) rectPools.size else 0
        for (i in 0 until np) { val p = rectPools[i]; poolRect[i * 4] = p.x0; poolRect[i * 4 + 1] = p.x1; poolRect[i * 4 + 2] = p.z0; poolRect[i * 4 + 3] = p.z1 }
        glUniform1i(floorP.u("uNP"), np); if (np > 0) glUniform4fv(floorP.u("uPool"), np, poolRect, 0)
        val mk = if (pools) maskPool?.mask else null
        glUniform1i(floorP.u("uMask"), 5)
        if (mk != null && maskTex != 0) {
            glActiveTexture(GL_TEXTURE5); glBindTexture(GL_TEXTURE_2D, maskTex); glActiveTexture(GL_TEXTURE0)
            glUniform1f(floorP.u("uMaskOn"), 1f); glUniform4f(floorP.u("uMaskR"), mk.ox, mk.oz, mk.nx * mk.cell, mk.nz * mk.cell)
        } else glUniform1f(floorP.u("uMaskOn"), 0f)
        // morros: os mesmos do Arena.terrain; o chão da pista é uma malha que acompanha a câmera
        val hl = Arena.hills
        val nh = if (pk) min(8, hl.size) else 0
        glUniform1i(floorP.u("uNH"), nh)
        if (nh > 0) {
            val ha = haBuf; val hb = hbBuf; java.util.Arrays.fill(ha, 0f); java.util.Arrays.fill(hb, 0f)
            for (i in 0 until nh) { val h = hl[i]; ha[i * 4] = h.x; ha[i * 4 + 1] = h.z; ha[i * 4 + 2] = h.rx; ha[i * 4 + 3] = h.rz; hb[i * 4] = h.h }
            glUniform4fv(floorP.u("uHA"), 8, ha, 0); glUniform4fv(floorP.u("uHB"), 8, hb, 0)
        }
        // o chão tem o shader mais pesado: desenhado depois das paredes, o teste de profundidade descarta o que elas cobrem
        var floorDone = false
        fun drawFloor() {
            if (floorDone) return
            floorDone = true
            glUseProgram(floorP.id)
            if (pk) {
                glUniform2f(floorP.u("uOff"), Math.round(g.cam[0] / 3f) * 3f, Math.round(g.cam[2] / 3f) * 3f)
                glBindVertexArray(gridVao); glDrawArrays(GL_TRIANGLES, 0, gridN)
            } else { glUniform2f(floorP.u("uOff"), 0f, 0f); glBindVertexArray(floorVao); glDrawArrays(GL_TRIANGLES, 0, 6) }
        }
        if (pools) {   // casca das piscinas (fundo, paredes, borda, boias)
            val pp = poolP!!
            glUseProgram(pp.id); glUniformMatrix4fv(pp.u("uVP"), 1, false, VP, 0)
            glUniform3f(pp.u("uEye"), g.cam[0], g.cam[1], g.cam[2]); glUniform2f(pp.u("uC"), g.bodyX, g.bodyZ)
            glUniform1f(pp.u("uT"), g.t); glUniform1f(pp.u("uBeat"), beat)
            for (pg in poolGpu) { val p = pg.pool
                glUniform4f(pp.u("uInfo"), p.x0, p.x1, p.z0, p.z1); glUniform1f(pp.u("uWl"), p.wl); glUniform1f(pp.u("uLane"), p.lanes.toFloat()); glUniform1f(pp.u("uGlass"), if (p.glass) 1f else 0f)
                glBindVertexArray(pg.shell); glDrawArrays(GL_TRIANGLES, 0, pg.shellN) }
        }
        // obstáculos (o vidro, transparente, por último)
        if (!g.viewer) {
            if (g.mode == 3) {
                if (!wallBuilt) {
                    wallBuilt = true
                    val meshes = ArrayList<FloatArray>(g.course.walls.size + g.course.panels.size)
                    for (wall in g.course.walls) meshes.add(TechWall.build(wall))
                    for (panel in g.course.panels) meshes.add(TechWall.build(panel))
                    var total = 0
                    for (mesh in meshes) total += mesh.size
                    if (total > 0) {
                        val merged = FloatArray(total); var offset = 0
                        for (mesh in meshes) { System.arraycopy(mesh, 0, merged, offset, mesh.size); offset += mesh.size }
                        wallVao = vao(merged, intArrayOf(3, 3, 3)); wallN = total / TechWall.STRIDE
                    }
                }
                glUseProgram(wallP.id); glUniformMatrix4fv(wallP.u("uVP"), 1, false, VP, 0); glUniform1f(wallP.u("uBeat"), beat)
                glUniform3f(wallP.u("uEye"), g.cam[0], g.cam[1], g.cam[2])
                if (wallVao != 0) { wallTriangles = wallN / 3; glBindVertexArray(wallVao); glDrawArrays(GL_TRIANGLES, 0, wallN) }
                // corte: atrás da câmera, fora do campo de visão e longe demais (distância fixa: a qualidade não cai quando o quadro demora)
                val far = 90f
                val cx = g.cam[0]; val cz = g.cam[2]
                var fx = g.cam[3] - cx; var fz = g.cam[5] - cz
                val hl = hypot(fx, fz)
                val cull = hl > 0.5f && abs(g.cam[4] - g.cam[1]) < hl * 0.6f
                if (cull) { fx /= hl; fz /= hl }
                val tanH = tan(g.fov * PI.toFloat() / 360f) * asp * 1.2f
                val detailRange = 34f
                // do mais perto para o mais longe: o que fica atrás de uma parede é descartado antes de rodar o shader caro
                if (cityOrderSrc !== city) { cityOrder = ArrayList(city); cityOrderSrc = city }
                if (++sortN % 6 == 0) {
                    for (m in cityOrder) { val ddx = m.x - cx; val ddz = m.z - cz; m.key = ddx * ddx + ddz * ddz }
                    cityOrder.sortBy { it.key }
                }
                for (m in cityOrder) {
                    if (!m.box.visible || m.box.ghost) continue
                    val dx = m.x - cx; val dz = m.z - cz
                    val dist = hypot(dx, dz) - m.r
                    if (dist > far) continue
                    if (cull && dist > 3f) {
                        val fw = dx * fx + dz * fz; val lat = abs(-dx * fz + dz * fx)
                        if (fw < -m.r - 1f || lat - m.r > max(fw, 0f) * tanH + 4f) continue
                    }
                    val low = m.lvao != 0 && dist > detailRange
                    val count = if (low) m.ln else m.n
                    cityTriangles += count / 3
                    glBindVertexArray(if (low) m.lvao else m.vao); glDrawArrays(GL_TRIANGLES, 0, count)
                }
                val lm = g.course.level?.mesh
                if (!lm.isNullOrEmpty()) {
                    if (neon == null && !neonFail) try { neon = DiscoMesh(ctx.assets, lm) } catch (_: Throwable) { neonFail = true }
                    neon?.let { n ->
                        // luzes de passo da pista de dança: jogador e inimigos
                        n.feet(0, g.P.f.x, g.P.f.y, g.P.f.z, g.P.st == St.DANCE)
                        for (i in 0 until g.enemies.size) { val e = g.enemies[i]; if (e.active && e.alive) n.feet(i + 1, e.f.x, e.f.y, e.f.z, e.st == St.DANCE) }
                    }
                    neon?.draw(VP, g.cam[0], g.cam[1], g.cam[2], beat)
                    neonTriangles = neon?.trisDrawn ?: 0
                }
            }
            glUseProgram(boxP.id); glUniformMatrix4fv(boxP.u("uVP"), 1, false, VP, 0); glUniform1f(boxP.u("uBeat"), beat)
            glBindVertexArray(boxVao)
            val boxes = Arena.boxes
            for (pass in 0..1) {
                if (pass == 1) { drawFloor(); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false) }
                for (b in boxes) {
                    if (!b.visible || b.style == 9 || (b.style == 5 || b.style == 20 || b.ghost) != (pass == 1)) continue
                    if (street && pass == 0 && !b.dyn) continue   // na pista os sólidos são as malhas detalhadas
                    glUniform3f(boxP.u("uMin"), b.x0, b.y0 + b.lift, b.z0); glUniform3f(boxP.u("uSize"), b.x1 - b.x0, b.h - b.y0, b.z1 - b.z0)
                    glUniform3f(boxP.u("uRot"), b.angle, b.pivY, b.pivZ); glUniform1i(boxP.u("uStyle"), if (b.ghost && b.style != 5 && b.style < 22) 8 else b.style)
                    glDrawArrays(GL_TRIANGLES, 0, 36)
                }
            }
            glDisable(GL_BLEND); glDepthMask(true)
        }
        drawFloor()
        // lutadores
        glUseProgram(skinP.id)
        glUniformMatrix4fv(skinP.u("uVP"), 1, false, VP, 0)
        glUniform3f(skinP.u("uEye"), g.cam[0], g.cam[1], g.cam[2])
        glUniform1i(skinP.u("uT"), 0); glUniform1i(skinP.u("uJ"), 1); glUniform1f(skinP.u("uBeat"), beat)
        if (!g.editing) {
            desenharAtor(g, g.P)
            for (i in g.enemies.indices) { val a = g.enemies[i]; if (a.active) desenharAtor(g, a) }
        }
        if (pools) {   // superfície da água, com transparência
            val wp = waterP!!
            glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
            glUseProgram(wp.id); glUniformMatrix4fv(wp.u("uVP"), 1, false, VP, 0)
            glUniform3f(wp.u("uEye"), g.cam[0], g.cam[1], g.cam[2]); glUniform2f(wp.u("uC"), g.bodyX, g.bodyZ)
            glUniform1f(wp.u("uT"), g.t); glUniform1f(wp.u("uBeat"), beat)
            glUniform1f(wp.u("uNeon"), if (g.mode == 3 && g.course.map >= 1) 1f else 0f)
            for (i in 0 until 8) { val q = g.wrips.getOrNull(i); rip8[i * 4] = q?.x ?: 0f; rip8[i * 4 + 1] = q?.z ?: 0f; rip8[i * 4 + 2] = if (q != null) g.t - q.t0 else -1f; rip8[i * 4 + 3] = q?.k ?: 0f }
            glUniform4fv(wp.u("uRip"), 8, rip8, 0)
            for (pg in poolGpu) { val p = pg.pool
                glUniform4f(wp.u("uInfo"), p.x0, p.x1, p.z0, p.z1); glUniform1f(wp.u("uWl"), p.wl); glUniform1f(wp.u("uDy"), 0f); glUniform1f(wp.u("uVol"), 0f)
                glBindVertexArray(pg.water); glDrawArrays(GL_TRIANGLES, 0, pg.waterN) }
            // piscina de vidro: plano no fundo que mostra a massa d'água vista de dentro da sala
            for (pg in poolGpu) { val p = pg.pool; if (!p.glass) continue
                val dy = p.floorAt(p.z0) - p.wl + 0.02f
                glUniform4f(wp.u("uInfo"), p.x0, p.x1, p.z0, p.z1); glUniform1f(wp.u("uWl"), p.wl + dy); glUniform1f(wp.u("uDy"), dy); glUniform1f(wp.u("uVol"), 1f)
                glBindVertexArray(pg.water); glDrawArrays(GL_TRIANGLES, 0, pg.waterN) }
            glUniform1f(wp.u("uDy"), 0f); glUniform1f(wp.u("uVol"), 0f)
            // câmera embaixo d'água: véu azul na tela toda
            val ex = g.cam[0]; val ey = g.cam[1]; val ez = g.cam[2]
            poolGpu.firstOrNull { ey < it.pool.wl && it.pool.has(ex, ez) && !(it.pool.glass && ey < it.pool.floorAt(ez)) }?.let { pg ->
                val up = uwP!!; glUseProgram(up.id); glUniform1f(up.u("uT"), g.t); glUniform1f(up.u("uDepth"), pg.pool.wl - ey)
                glDisable(GL_DEPTH_TEST); glBindVertexArray(uwVao); glDrawArrays(GL_TRIANGLES, 0, 3); glEnable(GL_DEPTH_TEST) }
            glDisable(GL_BLEND); glDepthMask(true)
        }
        // barras + partículas (aditivo)
        glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); glDepthMask(false)
        glUseProgram(barP.id); glUniformMatrix4fv(barP.u("uVP"), 1, false, VP, 0); glUniform1f(barP.u("uT"), g.t); glUniform1f(barP.u("uBeat"), beat)
        if (g.mode != 3 || g.viewer) { glBindVertexArray(barVao); glDrawArrays(GL_TRIANGLES, 0, barN) }
        desenharPartes(g)
        glDepthMask(true); glBindVertexArray(0)
    }

    private fun desenharAtor(g: Game, a: Actor) {
        val gm = if (a.isPlayer) gP!! else gE!!
        glActiveTexture(GL_TEXTURE1); gm.uploadJoints(a.f.skel.jointMats)
        glUniformMatrix4fv(skinP.u("uM"), 1, false, a.f.model, 0)
        val robot = !a.isPlayer
        glUniform1f(skinP.u("uRobot"), if (robot) 1f else 0f); glUniform1f(skinP.u("uFlash"), a.f.flash)
        val tele = robot && a.teleK > 0f
        glUniform3f(skinP.u("uGlow"), a.glow[0], a.glow[1], a.glow[2])
        val tpH = a.isPlayer && g.tpHolo > -5f
        glUniform2f(skinP.u("uHolo"), if (tpH) g.tpHolo else if (a.isPlayer && g.holoP >= 0f && g.mode == 3) g.holoP else -1f, a.f.y)
        glUniform1f(skinP.u("uHoloD"), if (tpH) g.tpHoloD else 0f)
        glUniform1f(skinP.u("uPower"), if (a.st == St.DOWN) 0.05f else if (tele) 1.25f + a.teleK * 0.9f else 1f)
        glActiveTexture(GL_TEXTURE0)
        for (p in gm.prims) { glBindTexture(GL_TEXTURE_2D, p.tex); glBindVertexArray(p.vao); glDrawElements(GL_TRIANGLES, p.count, GL_UNSIGNED_INT, 0) }
    }
}
