package com.skaterparkour.app

import android.graphics.Color
import org.json.JSONObject
import kotlin.math.*

/** Dados de um golpe (instantes de impacto medidos na exportação). */
class Hit(val t: Float, val limb: String, val reach: Float, val y: Float)
class Move(val name: String, val dur: Float, val hits: List<Hit>) {
    val mid: Boolean get() = hits.firstOrNull()?.let { it.y < 1.2f } ?: false
}
class PairDef(val name: String, val p: String, val e: String, val imp: FloatArray, val finisher: Boolean)
/** golpe do inimigo do pack Counter Attack: ataque solto, reação de quem apanha e os contra-ataques */
/** dados de um clipe do pacote GASP (velocidade e instantes importantes, em segundos) */
class Gs(val cat: String, val loop: Boolean, val land: Float, val takeoff: Float, val edge: Float)
class CAtk(val atk: String, val attack: String, val hit: String, val strike: Float, val pairs: List<PairDef>, val wantDist: Float = 0.9f)

enum class St { LOCO, CROUCH, AIR, TRAV, ATTACK, LUNGE, DODGE, BLOCK, HURT, STUN, PAIR, DOWN, GETUP, DANCE, SLIDE, SWING, HANG, WALLRUN, SWIM }

/** Personagem + estado de jogo. */
class Actor(val f: Fighter, val isPlayer: Boolean) {
    var st = St.LOCO; var stT = 0f
    var move: Move? = null; var hitIdx = 0; var t0 = 0f; var sp = 1f; var impact0 = 0f; var grade = 0
    var invulnFrom = 0f; var invulnTo = -1f
    var blockFrom = 0f; var blockTo = -1f; var holdBlock = false
    var until = 0f; var cancelAt = 0f; var magnet = true; var heavyHit = false
    var tgt: Actor? = null
    var locoClip = ""; var spd = 0f
    var lastMove = ""
    // inimigo
    var active = false; var alive = true; var kind = 0; var hpMax = 100f; var getupAt = -1f
    var orbit = 1f; var orbitR = 3f; var orbitT = 0f
    var ect: CAtk? = null; var ectStrike = 0f; var ectTeleEnd = 0f; var ectStruck = false
    var unblock = false        // golpe vermelho: só esquiva
    var charge = false; var chargeHeavy = false   // correndo até o jogador para atacar
    var teleK = 0f             // 0..1 intensidade do aviso (para o brilho)
    val glow = floatArrayOf(0.08f, 0.8f, 1f)
    var name = ""
    fun set(s: St, now: Float) { st = s; stT = now }
    val telegraphing get() = (ect != null && !ectStruck) || (unblock && st == St.ATTACK && hitIdx == 0)
    var detourUntil = 0f; var wayI = 0; var way = FloatArray(4)
    val targetable get() = active && alive && st != St.DOWN && st != St.GETUP && st != St.PAIR
}

class Game(val audio: Audio, val input: Input, val hud: HudState) {
    companion object { const val MAX_E = 6 }
    lateinit var P: Actor
    val enemies = ArrayList<Actor>()
    val active: List<Actor> get() = enemies.filter { it.active }
    fun drawList(): List<Actor> = if (editing) emptyList() else listOf(P) + active
    /** editor de mapas em 3D (câmera voando): ligado, o jogo só roda o editor */
    @Volatile var editing = false
    var ed: MapEditor? = null
    fun startEditor(ctx: android.content.Context) {
        viewer = false; mode = 3; editing = true; combat = false
        enemies.forEach { it.active = false; it.alive = false }
        hud.editing = true
        val e = MapEditor(this, ctx, input, hud); ed = e
        e.begin()
    }
    fun stopEditor() {
        if (!editing && ed == null) return
        ed?.saveNow()
        editing = false; ed = null; hud.editing = false; hud.ed = null; hud.edCmds.clear()
        input.stickX = 0f; input.stickY = 0f; input.camDX = 0f; input.camDY = 0f
    }
    val moves = HashMap<String, Move>()
    val finishers = ArrayList<PairDef>(); val counters = ArrayList<PairDef>(); val cas = ArrayList<CAtk>()
    var t = 0f; private var offset = 0f
    val BEAT = Audio.BEAT
    private val rnd = java.util.Random()
    // câmera
    var camYaw = 0f; var camPitch = 0.24f; var camDist = 4.8f; var fov = 54f; var fovKick = 0f; private var lastDrag = -9f
    private val piv = FloatArray(3); private var camSnap = true
    var bodyX = 0f; var bodyZ = 0f   // onde está o corpo (quadril) no chão: sombra e câmera
    val cam = FloatArray(6)
    // efeitos
    class Part(var x: Float, var y: Float, var z: Float, var vx: Float, var vy: Float, var vz: Float, var life: Float, var max: Float, var r: Float, var g: Float, var b: Float, var s: Float, var grav: Float = 6f)
    val parts = ArrayList<Part>()
    private val recycledParts = ArrayDeque<Part>()
    private fun emitPart(x: Float, y: Float, z: Float, vx: Float, vy: Float, vz: Float, life: Float, max: Float, r: Float, g: Float, b: Float, s: Float, grav: Float = 6f) {
        val part = if (recycledParts.isEmpty()) Part(x, y, z, vx, vy, vz, life, max, r, g, b, s, grav) else recycledParts.removeLast().apply {
            this.x = x; this.y = y; this.z = z; this.vx = vx; this.vy = vy; this.vz = vz
            this.life = life; this.max = max; this.r = r; this.g = g; this.b = b; this.s = s; this.grav = grav
        }
        parts.add(part)
    }
    private fun clearParts() {
        for (part in parts) if (recycledParts.size < 4096) recycledParts.addLast(part)
        parts.clear()
    }
    var shake = 0f; var slow = 1f; var slowUntil = 0f
    // ritmo / combo
    var combo = 0; var chain = 0; var lastAtkT = -9f; var comboT = -9f
    var groove = 0f; var fever = false; var feverUntil = 0f
    private val queued = ArrayDeque<Pair<Btn, Float>>()
    private var lastDodgeTap = -9f
    // aviso no chão
    var warn = 0f; var warnPhase = 0f; var warnX = 0f; var warnZ = 0f
    // diretor de ataques (estilo Arkham: poucos atacam por vez)
    private var nextAtk = 3f
    // par
    private var pair: PairDef? = null; private var pairE: Actor? = null; private var pairT = 0f; private var pairK = 0; private val pairOrig = FloatArray(6)
    private var pairOX = 0f; private var pairOZ = 0f; private var pairYaw = 0f
    // ondas
    var wave = 1; private var waveClearT = -1f; private var playerDownT = -1f
    var party = false
    var lockMode = false
    /** 0 = ondas, 1 = treino com boneco parado, 2 = treino com boneco que ataca, 3 = pista de parkour */
    var mode = 0
    var viewer = false

    fun load(json: String) {
        val j = JSONObject(json)
        val mv = j.getJSONObject("moves")
        for (k in mv.keys()) {
            val o = mv.getJSONObject(k); val hs = o.getJSONArray("hits")
            moves[k] = Move(k, o.getDouble("dur").toFloat(), (0 until hs.length()).map { val h = hs.getJSONObject(it); Hit(h.getDouble("t").toFloat(), h.getString("limb"), h.getDouble("reach").toFloat(), h.getDouble("y").toFloat()) })
        }
        fun pairs(a: org.json.JSONArray, fin: Boolean, out: ArrayList<PairDef>) {
            for (i in 0 until a.length()) { val o = a.getJSONObject(i); val im = o.getJSONArray("imp")
                out.add(PairDef(o.optString("name", "CONTRA-ATAQUE"), o.getString("p"), o.getString("e"), FloatArray(im.length()) { im.getDouble(it).toFloat() }, fin)) }
        }
        pairs(j.getJSONArray("finishers"), true, finishers); pairs(j.getJSONArray("counters"), false, counters)
        // só as finalizações do pack Counter/Finisher (as KB_FIN_* saem)
        finishers.removeAll { !it.p.startsWith("A_") }
        for (c in counters) cas.add(CAtk(c.name, c.e, "", 0.28f, listOf(c), 1.45f))
        if (false) j.optJSONArray("ca")?.let { a -> for (i in 0 until a.length()) { val o = a.getJSONObject(i); val ps = ArrayList<PairDef>()
            pairs(o.getJSONArray("pairs"), false, ps)
            cas.add(CAtk(o.getString("atk"), o.getString("attack"), o.getString("hit"), o.getDouble("strike").toFloat(), ps)) } }
    }

    private val gs = HashMap<String, Gs>()
    fun loadGasp(json: String) {
        val j = JSONObject(json)
        for (k in j.keys()) {
            val o = j.getJSONObject(k)
            fun n(s: String) = o.optDouble(s, 0.0).toFloat()
            gs[k] = Gs(o.getString("cat"), o.getBoolean("loop"), n("land"), n("takeoff"), n("edge"))
        }
    }

    private var db: MotionDB? = null
    var course = Course()
    /** muda a cada troca de mapa: o desenho guardado (malhas, piscinas) é refeito */
    @Volatile var courseVer = 0

    /** nos mapas desenhados: combate liberado (praça) e controle de queda e tempo */
    var combat = false
    private var fallT = 0f; private var mapT0 = 0f; private var doneAt = -1f
    /** abre a pista de testes ou a cidade (Night City) */
    fun openParkour(city: Boolean) { Arena.somentePlataformaCasa = false; if (course.city != city || course.map != 0 || courseVer == 0) { course = Course(city); courseVer++ }; startParkour(0) }
    /** abre um mapa desenhado (1 = Telhados da Night City) */
    fun openMap(id: Int) { Arena.somentePlataformaCasa = false; course = Course(false, id); courseVer++; startParkour(0) }
    /** abre o mapa feito no editor */
    fun openCustom(l: LLevel) { Arena.somentePlataformaCasa = false; course = Course(false, 2, l); courseVer++; startParkour(0) }
    /** pista de parkour: grande, sem inimigos */
    fun startParkour(at: Int = 0) {
        viewer = false; mode = 3; Arena.boxes = course.boxes; Arena.ramps = course.ramps; Arena.pools = course.pools; Arena.hills = course.hills
        startWave(true)
        enemies.forEach { it.active = false; it.alive = false }
        combat = false; fallT = 0f; mapT0 = t; doneAt = -1f
        if (course.map == 1) course.resetRoofs() else if (course.map == 2) course.resetCustom()
        goSpot(at)
        if (course.map == 1 && at == 0) { introT = 0f; introYaw = camYaw; holoDur = 2.6f; breakName = ""; say("SISTEMA ONLINE", Color.rgb(45, 226, 255)) }
        else say(if (course.map == 2) (course.level?.name ?: "MEU MAPA").uppercase() else if (course.map == 1) "TELHADOS DA NIGHT CITY" else if (course.city) "NIGHT CITY" else "PISTA DE PARKOUR", Color.rgb(45, 226, 255))
    }
    /** leva o jogador ao começo de uma área da pista */
    /** holograma de nascimento: 0..1 = varredura de baixo para cima; -1 = desligado */
    var holoP = -1f; private var holoT0 = 0f; private var holoDur = 1.2f
    /** cena de abertura do mapa Telhados: o personagem se materializa em holograma e faz uma pose; -1 = desligada */
    private var introT = -1f; private var introYaw = 0f
    private fun introTick(dt: Float) {
        introT += dt
        input.stickX = 0f; input.stickY = 0f; input.camDX = 0f; input.camDY = 0f
        val k = M.clamp(introT / 4.4f, 0f, 1f); val e = 1f - (1f - k) * (1f - k) * (1f - k)
        camYaw = introYaw + 2.5f * (1f - e); camPitch = 0.1f + 0.18f * e
        if (introT > 1.5f && breakName.isEmpty()) {
            val list = gs.keys.filter { it.startsWith("GS_Stand_Idle_Break_") }.sorted()
            if (list.isNotEmpty()) { breakName = list[0]; idleFor = 0f; playGs(breakName, 0.3f) }
        }
        if (introT > 4.6f) { introT = -1f; breakName = ""; idleFor = 0f; say("VAI!", Color.rgb(45, 226, 255)) }
    }
    fun goSpot(i: Int) {
        val n = course.spots.size; course.spot = ((i % n) + n) % n
        val s = course.spots[course.spot]
        pararVoo(); resetLoco(); queued.clear(); clearParts(); P.f.gripW = 0f
        P.st = St.LOCO; P.stT = t; P.move = null; P.spd = 0f; P.f.vx = 0f; P.f.vz = 0f
        P.f.swTilt = 0f; swPhase = 0; swAir = 1f; swClip = ""; swTrans = ""; svx = 0f; svz = 0f
        P.f.x = s.x; P.f.y = max(s.y, Arena.terrain(s.x, s.z)); P.f.z = s.z; P.f.yaw = s.yaw
        P.f.play("GS_Stand_Idle_Loop", 0f, loop = true)
        db?.let { P.f.playInPlace("GS_Stand_Idle_Loop", it.tracks["GS_Stand_Idle_Loop"], 0f, true) }
        camYaw = s.yaw + PI.toFloat(); camPitch = 0.28f; camSnap = true
        if (course.map >= 1) { holoP = 0f; holoT0 = t; holoDur = 1.2f; introT = -1f }
    }
    fun loadMotion(bytes: ByteArray) { db = MotionDB(bytes) }

    fun init(pf: Fighter, efs: List<Fighter>) {
        P = Actor(pf, true)
        for (f in efs) enemies.add(Actor(f, false))
        pf.aim = AimSet(pf.skel); pf.lean = LeanSet(pf.skel)
        reset()
    }

    /** reinicia a partida a partir da onda 1 */
    /** sala branca: mapa vazio, mesmo personagem e controles */
    @Volatile var sala: SalaJogo? = null
    fun openSala(circular: Boolean = false) {
        openCustom(LLevel().also { it.name = if (circular) "Ilha do Mar" else "Minha Casa"; it.border = false })
        P.f.x = -19.7f; P.f.y = Casa.BASE; P.f.z = -2f;   // local (0, 3.2) transformado para a casa girada em (-17.5, -4)
        P.f.yaw = PI.toFloat() / 2f; camYaw = -PI.toFloat() / 2f
        sala = SalaJogo(this, circular); Arena.somentePlataformaCasa = circular; padEnd()
        if (circular) {   // Ilha do Mar: chega no jardim do alto, de frente para a mansão
            IlhaFlutuante.reiniciar()
            P.f.x = IlhaFlutuante.SPAWN_X; P.f.y = Casa.BASE; P.f.z = IlhaFlutuante.SPAWN_Z
            P.f.yaw = 0f; camYaw = PI.toFloat()
        }
        Arena.pools = if (circular) emptyList() else listOf(Casa.piscina())   // lagoa, rio e gruta: água funda, dá para nadar
    }
    fun reset() { if (sala != null) { openSala(sala?.ilhaCasaRedonda == true); return }; if (mode == 3) { startParkour(course.spot); return }; if (mode != 0) { startTraining(mode == 2); return }; wave = 1; startWave(true) }

    fun startFight() { Arena.somentePlataformaCasa = false; viewer = false; Arena.boxes = Arena.fight; Arena.ramps = emptyList(); Arena.pools = emptyList(); Arena.hills = emptyList(); mode = 0; wave = 1; startWave(true) }

    fun startTraining(attacks: Boolean) {
        Arena.somentePlataformaCasa = false
        viewer = false; Arena.boxes = Arena.fight; Arena.ramps = emptyList(); Arena.pools = emptyList(); Arena.hills = emptyList(); mode = if (attacks) 2 else 1
        startWave(true)
        enemies.forEachIndexed { i, e ->
            e.active = i == 0
            if (i != 0) return@forEachIndexed
            e.kind = 2; e.hpMax = 400f; e.f.hp = 400f; e.name = "BONECO DE TREINO"
            e.glow[0] = 0.95f; e.glow[1] = 0.9f; e.glow[2] = 1f
            e.f.x = 0f; e.f.z = 2.2f; e.f.yaw = PI.toFloat(); e.orbitR = 2.4f
            e.f.play("KB_Idle_3", 0.2f, loop = true); e.locoClip = "KB_Idle_3"
        }
        nextAtk = t + BEAT * 4
        say(if (attacks) "TREINO: BONECO ATACA" else "TREINO", Color.rgb(45, 226, 255))
    }
    private fun pretty(n: String) = n.removePrefix("T_").removePrefix("GS_").removePrefix("KB_").removePrefix("CA_").removePrefix("DG_").removePrefix("DN_").removePrefix("MAP_")
        .replace(Regex("^(p|m)_"), "").replace('_', ' ').uppercase()


    // =====================================================================
    // MAPA TELHADOS: checkpoints, queda, praça de combate, puzzle e chegada
    // =====================================================================
    private fun roofsTick(dt: Float) {
        val c = course; val f = P.f
        // checkpoints liberados conforme o jogador chega neles
        val pz = c.PLAZA
        if (holoP >= 0f) { holoP = (t - holoT0) / holoDur; if (holoP > 1.15f) holoP = -1f }
        for (cp in c.cps) {
            if (cp.idx > c.reached && abs(f.y - cp.y) < 0.8f && hypot(f.x - cp.x, f.z - cp.z) < 1.4f) {
                c.reached = cp.idx; audio.whoosh(); say("CHECKPOINT", Color.rgb(45, 226, 255))
            }
            val lit = cp.idx <= c.reached
            cp.on.visible = lit; cp.off.visible = !lit; cp.fx?.visible = lit && cp.idx > 0
        }
        // caiu na água: volta ao último checkpoint
        val wet = f.y < -0.25f && Arena.poolAt(f.x, f.z) != null
        if (wet) {
            fallT += dt
            if (fallT > 0.8f) {
                fallT = 0f
                say("CAIU NA ÁGUA: VOLTANDO AO CHECKPOINT", Color.rgb(255, 61, 240))
                goSpot(c.reached)
                return
            }
        } else fallT = 0f
        // quarto: ao quebrar o vidro e entrar, a porta dos fundos tranca e vêm os inimigos
        val rg = c.windows.firstOrNull { it.kind == 2 }
        if (c.roomStage == 0 && rg != null && rg.glass?.visible == false && f.z > rg.z + 0.6f && f.z < 209f && f.y > 4 * Arena.LOW - 0.5f) {
            c.roomStage = 1; c.roomDoor?.let { it.visible = true; it.solid = true }; combat = true
            spawnRoofWave(2, 1, true); say("LIMPE O QUARTO", Color.rgb(255, 61, 240))
        } else if (c.roomStage == 1 && pair == null && P.st != St.DOWN && enemies.none { it.active && it.alive }) {
            c.roomStage = 2; combat = false; c.roomDoor?.let { it.visible = false; it.solid = false }; P.f.hp = min(100f, P.f.hp + 25f)
            say("PORTA ABERTA", Color.rgb(45, 226, 255))
        }
        // praça: ao entrar a porta fecha e vêm três ondas
        val inPlaza = f.x > pz[0] && f.x < pz[1] && f.z > pz[2] + 3f && f.z < pz[3] && f.y > c.plazaY - 0.5f
        if (c.stage == 0 && inPlaza) {
            c.stage = 1; c.closeDoor(true); combat = true
            spawnRoofWave(3, 0); say("ONDA 1", Color.rgb(255, 61, 240))
        } else if (c.stage in 1..3 && pair == null && P.st != St.DOWN && enemies.none { it.active && it.alive }) {
            when (c.stage) {
                1 -> { c.stage = 2; spawnRoofWave(2, 1); say("ONDA 2", Color.rgb(255, 61, 240)) }
                2 -> { c.stage = 3; spawnRoofWave(3, 2); say("ONDA FINAL", Color.rgb(255, 61, 240)) }
                else -> {
                    c.stage = 4; combat = false; c.closeDoor(false); P.f.hp = min(100f, P.f.hp + 35f)
                    say("ACIONE OS 2 BOTÕES NOS TERRAÇOS DO FUNDO", Color.rgb(45, 226, 255))
                }
            }
        }
        // botões do puzzle
        if (c.stage == 4) {
            for (p in c.pads) if (!p.active && abs(f.y - p.y) < 0.6f && hypot(f.x - p.x, f.z - p.z) < 1.0f) {
                p.active = true; p.off.visible = false; p.on.visible = true
                audio.whoosh()
                say("BOTÃO ${c.pads.count { it.active }}/2", Color.rgb(45, 226, 255))
            }
            if (c.pads.all { it.active }) { c.stage = 5; c.openGate(); say("PORTÃO ABERTO", Color.rgb(45, 226, 255)) }
        }
        c.gate?.let { if (c.gateOpen && it.visible) { it.lift += dt * 3f; if (it.lift > 6f) it.visible = false } }
        // linha de chegada
        if (doneAt < 0f && f.z > c.FINISH_Z && f.x > 16f && f.x < 36f && f.y > 1.5f) {
            doneAt = t - mapT0
            val s = doneAt.toInt()
            say("CHEGADA!  %d:%02d".format(s / 60, s % 60), Color.rgb(255, 210, 61))
        }
    }


    // =====================================================================
    // MAPA DO EDITOR: checkpoints, queda, ondas de inimigos e chegada
    // =====================================================================
    private fun customTick(dt: Float) {
        val c = course; val f = P.f
        if (holoP >= 0f) { holoP = (t - holoT0) / holoDur; if (holoP > 1.15f) holoP = -1f }
        for (cp in c.cps) {
            if (cp.idx > c.reached && abs(f.y - cp.y) < 0.8f && hypot(f.x - cp.x, f.z - cp.z) < 1.4f) {
                c.reached = cp.idx; audio.whoosh(); say("CHECKPOINT", Color.rgb(45, 226, 255))
            }
            val lit = cp.idx <= c.reached
            cp.on.visible = lit; cp.off.visible = !lit; cp.fx?.visible = lit && cp.idx > 0
        }
        // caiu na água do chão ou saiu do mundo: volta ao último checkpoint
        val lv = c.level
        val wet = lv != null && lv.floor == 1 && f.y < -0.25f && Arena.poolAt(f.x, f.z) != null
        if (wet || f.y < -25f) {
            fallT += dt
            if (fallT > 0.8f) {
                fallT = 0f
                say("CAIU: VOLTANDO AO CHECKPOINT", Color.rgb(255, 61, 240))
                goSpot(c.reached)
                return
            }
        } else fallT = 0f
        // ondas de inimigos
        val cw = c.curWave
        if (cw < 0) {
            for ((i, w) in c.cWaves.withIndex()) {
                val s = w.src
                val trig = if (s.lock) s.r * 0.55f else s.r
                if (w.round == 0 && s.rounds.isNotEmpty() && hypot(f.x - s.x, f.z - s.z) < trig && abs(f.y - s.y) < 3.5f) {
                    c.curWave = i; w.round = 1; combat = true; c.ringOn(i, true)
                    spawnCustomWave(s, 0); say(if (s.rounds.size == 1) "ONDA FINAL" else "ONDA 1", Color.rgb(255, 61, 240))
                    break
                }
            }
        } else {
            val w = c.cWaves[cw]; val s = w.src
            if (pair == null && P.st != St.DOWN && enemies.none { it.active && it.alive }) {
                if (w.round < s.rounds.size) {
                    w.round++
                    spawnCustomWave(s, w.round - 1)
                    say(if (w.round == s.rounds.size) "ONDA FINAL" else "ONDA ${w.round}", Color.rgb(255, 61, 240))
                } else {
                    w.round = -1; c.curWave = -1; combat = false; c.ringOn(cw, false)
                    P.f.hp = min(100f, P.f.hp + 30f); say("ÁREA LIMPA", Color.rgb(45, 226, 255))
                }
            }
        }
        // chegada
        val g = c.goalPt
        if (g != null && doneAt < 0f && hypot(f.x - g.x, f.z - g.z) < c.goalR && abs(f.y - max(g.y, 0f)) < 2.5f) {
            doneAt = t - mapT0
            val sec = doneAt.toInt()
            say("CHEGADA!  %d:%02d".format(sec / 60, sec % 60), Color.rgb(255, 210, 61))
        }
    }

    /** uma rodada (sentinelas, brutamontes) de uma onda do editor, em volta do gatilho */
    private fun spawnCustomWave(s: LWave, round: Int) {
        val q = s.rounds[round.coerceIn(0, s.rounds.size - 1)]
        val n = q[0]; val b = q[1]
        val rad = M.clamp(s.r * 0.7f, 2.5f, 7f)
        combo = 0; chain = 0; pair = null; pairE = null; party = false
        val total = min(MAX_E, n + b)
        enemies.forEachIndexed { i, e ->
            e.active = i < total
            if (!e.active) return@forEachIndexed
            e.kind = if (i < b) 1 else 0
            e.hpMax = if (e.kind == 1) 90f else 40f
            e.name = if (e.kind == 1) "BRUTAMONTES" else "CYAN SENTINEL"
            if (e.kind == 1) { e.glow[0] = 1f; e.glow[1] = 0.45f; e.glow[2] = 0.05f } else { e.glow[0] = 0.08f; e.glow[1] = 0.8f; e.glow[2] = 1f }
            e.f.hp = e.hpMax; e.alive = true; e.st = St.LOCO; e.move = null; e.ect = null; e.unblock = false; e.getupAt = -1f
            val a = i / max(1, total).toFloat() * 6.283f + 0.6f
            e.f.vx = 0f; e.f.vz = 0f; e.teleK = 0f
            e.f.x = s.x + sin(a) * rad; e.f.z = s.z + cos(a) * rad; e.f.y = max(s.y, Arena.terrain(e.f.x, e.f.z)); e.f.yaw = a + PI.toFloat()
            e.orbit = if (rnd.nextBoolean()) 1f else -1f; e.orbitR = 2.7f + rnd.nextFloat() * 1.5f
            e.f.play("KB_Idle_3", 0.2f, loop = true); e.locoClip = "KB_Idle_3"
        }
        nextAtk = t + BEAT * 5
    }

    /** onda de [n] sentinelas e [b] brutamontes dentro da praça do mapa Telhados */
    private fun spawnRoofWave(n: Int, b: Int, room: Boolean = false) {
        val c = course; val pz = c.PLAZA
        val cx = if (room) 9.5f else (pz[0] + pz[1]) / 2f; val cz = if (room) 204f else (pz[2] + pz[3]) / 2f + 5f
        val rad = if (room) 3f else 6.5f; val ey = if (room) 4 * Arena.LOW else c.plazaY
        combo = 0; chain = 0; pair = null; pairE = null; party = false
        val total = min(MAX_E, n + b)
        enemies.forEachIndexed { i, e ->
            e.active = i < total
            if (!e.active) return@forEachIndexed
            e.kind = if (i < b) 1 else 0
            e.hpMax = if (e.kind == 1) 90f else 40f
            e.name = if (e.kind == 1) "BRUTAMONTES" else "CYAN SENTINEL"
            if (e.kind == 1) { e.glow[0] = 1f; e.glow[1] = 0.45f; e.glow[2] = 0.05f } else { e.glow[0] = 0.08f; e.glow[1] = 0.8f; e.glow[2] = 1f }
            e.f.hp = e.hpMax; e.alive = true; e.st = St.LOCO; e.move = null; e.ect = null; e.unblock = false; e.getupAt = -1f
            val a = i / total.toFloat() * 6.283f + 0.6f
            e.f.vx = 0f; e.f.vz = 0f; e.teleK = 0f
            e.f.x = cx + sin(a) * rad; e.f.z = cz + cos(a) * rad; e.f.y = ey; e.f.yaw = a + PI.toFloat()
            e.orbit = if (rnd.nextBoolean()) 1f else -1f; e.orbitR = 2.7f + rnd.nextFloat() * 1.5f
            e.f.play("KB_Idle_3", 0.2f, loop = true); e.locoClip = "KB_Idle_3"
        }
        nextAtk = t + BEAT * 5
    }

    private fun startWave(resetPlayer: Boolean) {
        if (resetPlayer) { sala = null; Arena.naCasa = false; Arena.somentePlataformaCasa = false; if (::P.isInitialized) { P.f.ajuste = null; P.f.lockXZ = false } }
        if (resetPlayer) resetLoco()
        if (resetPlayer) {
            P.invulnFrom = 0f; P.invulnTo = 0f
            P.f.hp = 100f; P.st = St.LOCO; P.move = null; P.f.vx = 0f; P.f.vz = 0f; P.f.y = 0f
            P.f.x = 0f; P.f.z = 0f; P.f.yaw = 0f
            P.f.play("KB_Idle_2", 0.2f, loop = true); P.locoClip = "KB_Idle_2"
            camYaw = PI.toFloat(); camSnap = true
        }
        combo = 0; chain = 0; pair = null; pairE = null; party = false; waveClearT = -1f; playerDownT = -1f
        val n = min(MAX_E, 2 + wave)
        val brutes = if (wave >= 2) min(n - 1, wave / 2) else 0
        enemies.forEachIndexed { i, e ->
            e.active = i < n
            if (!e.active) return@forEachIndexed
            e.kind = if (i < brutes) 1 else 0
            e.hpMax = if (e.kind == 1) 90f else 40f
            e.name = if (e.kind == 1) "BRUTAMONTES" else "CYAN SENTINEL"
            if (e.kind == 1) { e.glow[0] = 1f; e.glow[1] = 0.45f; e.glow[2] = 0.05f } else { e.glow[0] = 0.08f; e.glow[1] = 0.8f; e.glow[2] = 1f }
            e.f.hp = e.hpMax; e.alive = true; e.st = St.LOCO; e.move = null; e.ect = null; e.unblock = false; e.getupAt = -1f
            e.f.vx = 0f; e.f.vz = 0f; e.f.y = 0f; e.teleK = 0f
            val a = i / n.toFloat() * 6.283f + rnd.nextFloat() * 0.5f
            e.f.x = P.f.x + sin(a) * 7.5f; e.f.z = P.f.z + cos(a) * 7.5f; e.f.yaw = a + PI.toFloat()
            e.orbit = if (rnd.nextBoolean()) 1f else -1f; e.orbitR = 2.7f + rnd.nextFloat() * 1.5f
            e.f.play("KB_Idle_3", 0.2f, loop = true); e.locoClip = "KB_Idle_3"
        }
        nextAtk = t + BEAT * 5
        if (mode == 0) say("ONDA $wave", Color.rgb(255, 61, 240))
    }

    // ---------- relógio musical ----------
    private fun beatTime() = t + offset
    private fun beatGrade(): Int { val h = BEAT / 2; val bt = beatTime(); val off = abs(bt - Math.round(bt / h) * h); return if (off < 0.075f) 2 else if (off < 0.125f) 1 else 0 }

    private fun say(s: String, c: Int) = hud.say(s, c)
    private fun dist(a: Actor, b: Actor) = hypot(b.f.x - a.f.x, b.f.z - a.f.z)
    private fun faceYaw(a: Actor, b: Actor) = atan2(b.f.x - a.f.x, b.f.z - a.f.z)
    private fun idleName(a: Actor) = if (a.isPlayer) "KB_Idle_2" else "KB_Idle_3"
    private fun stickMag() = min(1f, hypot(input.stickX, input.stickY))
    private fun stickYaw() = camFwd() - atan2(input.stickX, input.stickY)
    /** direção para onde a câmera olha (frente do analógico) */
    fun camFwd() = camYaw + PI.toFloat()
    /** o dedo mexeu na câmera há pouco: nada de girar sozinha por cima */
    val arrastandoCamera get() = t - lastDrag < 1.5f

    fun neutral(a: Actor, fade: Float = 0.25f) {
        a.st = St.LOCO; a.move = null; a.stT = t; a.locoClip = idleName(a); a.unblock = false
        a.f.play(a.locoClip, fade, loop = true)
    }

    // =====================================================================
    fun step(dtReal: Float) {
        val target = audio.musicTime.toFloat() - t
        offset += (target - offset) * min(1f, dtReal * 2f)
        if (t < slowUntil) slow = M.lerp(slow, 0.35f, min(1f, dtReal * 14f)) else slow = M.lerp(slow, 1f, min(1f, dtReal * 5f))
        val dt = dtReal
        t += dt
        Arena.naCasa = sala != null && mode == 3 && !viewer && !editing
        if (padFly && (P.st != St.AIR || sala == null)) padEnd()   // saiu do voo entre as ilhas (água, queda...): volta a prender nas bordas
        if (viewer) { viewerStep(dt); return }
        if (editing) { ed?.step(dt); return }
        Arena.refY = P.f.y
        if (introT >= 0f && mode == 3 && course.map == 1) introTick(dt)
        if (Abertura.camera) { input.events.clear(); input.stickX = 0f; input.stickY = 0f; input.camDX = 0f; input.camDY = 0f }
        val sl = sala
        Casa.noAr = Arena.naCasa && P.st == St.AIR
        if (P.st != St.AIR) { Casa.saida = false; Casa.lunar = false }
        val tp = portalTick(dt) || resgateTick(dt)
        if (tp) input.events.clear()
        if (sl != null && (sl.sentado || sl.noTelescopio || sl.torre.dentro || sl.torre.abrindo)) { input.events.clear(); input.camDX = 0f; input.camDY = 0f; if (!sl.sentado) { input.stickX = 0f; input.stickY = 0f } } else if (sl != null && sl.montaria.ativo) montadoInput(sl.montaria) else { if (sl != null && sl.velhaK > 0f) { input.camDX = 0f; input.camDY = 0f }; if (!tp) processInput() }
        val montado = sl?.montaria?.ativo == true
        if (!party && sl?.sentado != true && !tp && !montado) { playerLoco(dt); director(); for (e in enemies) if (e.active) enemyAI(e, dt) }
        updatePair()
        if (!montado) actorTick(P, dt); for (e in enemies) if (e.active) actorTick(e, dt)
        separate()
        P.f.update(dt * slow); for (e in enemies) if (e.active) e.f.update(dt * slow)
        if (Arena.naCasa && !Arena.somentePlataformaCasa) Balanco.tick(dt * slow, P.f.x, P.f.y, P.f.z)
        if (mode == 3) course.trackSpot(P.f.x, P.f.z)
        if (mode == 3 && course.map == 1) roofsTick(dt)
        if (mode == 3 && course.map == 2) customTick(dt)
        try { sl?.tick(dt) } catch (t: Throwable) { CrashCasa.registrar(null, "sala.tick", t) }
        if (sl?.sentado != true && !montado) { if ((sl?.velhaK ?: 0f) <= 0f) lookAtCamera(dt); leanTick(dt * slow) }
        P.f.pose(); for (e in enemies) if (e.active) e.f.pose()
        pairImpacts()
        waves()
        tickParts(dt, integrate = true)
        puddleTick()
        shake = max(0f, shake - dt * 4.5f)
        if (fever && t > feverUntil) { fever = false; groove = 0.25f; say("FIM DO FEVER", Color.rgb(176, 112, 255)) }
        if (!fever) groove = max(0f, groove - dt * 0.012f)
        if (combo > 0 && t - comboT > 3.5f) combo = 0
        if (t < dashTrailUntil) trail()
        camera(dt)
        sala?.camera(cam)
        Abertura.tick(dtReal, cam)
        markers()
        publish()
    }

    private fun tickParts(dt: Float, integrate: Boolean) {
        var write = 0
        val size = parts.size
        for (i in 0 until size) {
            val p = parts[i]
            p.life -= dt
            if (integrate) { p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.vy -= p.grav * dt }
            if (p.life <= 0f) {
                if (recycledParts.size < 4096) recycledParts.addLast(p)
                continue
            }
            if (write != i) parts[write] = p
            write++
        }
        while (parts.size > write) parts.removeAt(parts.lastIndex)
    }

    private val trailBones = arrayOf("Head", "Spine1", "Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot")
    private fun trail() {
        for (b in trailBones) {
            P.f.bone(b, tmpA); emitPart(tmpA[0], tmpA[1], tmpA[2], 0f, 0.15f, 0f, 0.28f, 0.28f, 1f, 0.24f, 0.9f, if (b == "Spine1" || b == "Hips") 0.3f else 0.17f)
        }
    }

    // =====================================================================
    // VISUALIZADOR de animações (o antigo HTML, agora dentro do jogo)
    class VItem(val label: String, val p: String, val e: String?, val dummy: Boolean, val loop: Boolean)
    private val vCats = ArrayList<Pair<String, List<VItem>>>()
    private var vCat = 0; private var vIdx = 0; private var vSpeed = 1f; private var vEnd = -1f; private var vPrevMode = 0
    private fun buildViewer() {
        if (vCats.isNotEmpty()) return
        val pn = P.f.skel.anims.clips.keys.sorted()
        val en = enemies[0].f.skel.anims.clips.keys
        fun single(f: (String) -> Boolean, dummy: Boolean = false, loop: Boolean = false) = pn.filter(f).map { VItem(pretty(it), it, null, dummy, loop) }
        vCats.add("Finalizações" to finishers.filter { P.f.has(it.p) && it.e in en }.map { VItem(it.name, it.p, it.e, false, false) })
        vCats.add("Golpes" to single({ moves[it]?.hits?.isNotEmpty() == true }, dummy = true))
        vCats.add("Esquivas" to single({ it.startsWith("DG_") }))
        vCats.add("Danças" to single({ it.startsWith("DN_") }, loop = true))
        vCats.add("Movimento" to single({ it.startsWith("MAP_") || it.startsWith("KB_Walk") || it.startsWith("KB_Idle") }, loop = true))
        vCats.add("Reações e quedas" to single({ it.startsWith("KB_Hit") || it.contains("KO") || it.startsWith("KB_GetUp") }))
        vCats.add(1, "Contra-ataques" to counters.filter { P.f.has(it.p) && it.e in en }.map { VItem(it.name, it.p, it.e, false, false) })
        // pacote GASP, uma categoria por pasta
        for ((cat, title) in listOf("Idle" to "Parado", "Walk" to "Andar", "Run" to "Correr", "Sprint" to "Sprint", "Crouch" to "Agachar",
            "Jump" to "Pulo", "Traversal" to "Parkour", "AimOffset" to "Mira", "ExperimentalStateMachineData" to "Experimental")) {
            vCats.add("GASP: $title" to pn.filter { gs[it]?.cat == cat }.map { VItem(pretty(it), it, null, false, gs[it]!!.loop) })
        }
        // pacote ParkourAnimations completo, uma categoria por pasta
        val pa = pn.filter { it.startsWith("PA_") }.groupBy { it.substring(3).substringBefore('/') }
        for ((folder, list) in pa.toSortedMap())
            vCats.add("Parkour: $folder" to list.map { VItem(it.substringAfter('/').replace('_', ' '), it, null, false, it.contains("Idle") || it.contains("Loop")) })
        // pacote de natação (Swimming Animation Pack), uma categoria por pasta
        val ps = pn.filter { it.startsWith("PS_") }.groupBy { it.substring(3).substringBefore('/') }
        for ((folder, list) in ps.toSortedMap())
            vCats.add("Natação: $folder" to list.map { nm ->
                val lp = listOf("idle", "Loop", "forward", "backward", "left", "right", "walk", "Run", "floating").any { nm.contains(it) } && !nm.contains("transition")
                VItem(nm.substringAfter('/').replace('_', ' '), nm, null, false, lp) })
        vCats.removeAll { it.second.isEmpty() }
    }
    fun startViewer() {
        buildViewer(); if (vCats.isEmpty()) return
        if (!viewer) vPrevMode = mode
        P.f.aimW = 0f; P.f.gripW = 0f; P.f.leanW.fill(0f)
        viewer = true; party = false; pair = null; pairE = null; queued.clear(); warn = 0f; clearParts()
        for (e in enemies) { e.active = false; e.ect = null }
        vPlay()
    }
    private fun vPlay() {
        val it = vCats[vCat].second[vIdx]
        val e = enemies[0]
        P.st = St.DANCE; P.move = null; P.f.vx = 0f; P.f.vz = 0f; P.f.x = 0f; P.f.z = 0f; P.f.y = 0f; P.f.yaw = 0f
        P.f.play(it.p, 0.12f, loop = it.loop, speed = vSpeed, pair = it.e != null)
        e.active = it.e != null || it.dummy
        if (e.active) {
            e.st = St.DANCE; e.ect = null; e.f.vx = 0f; e.f.vz = 0f; e.f.y = 0f; e.glow[0] = 0.08f; e.glow[1] = 0.8f; e.glow[2] = 1f; e.teleK = 0f
            if (it.e != null) { e.f.x = 0f; e.f.z = 0f; e.f.yaw = 0f; e.f.play(it.e, 0.12f, speed = vSpeed, pair = true) }
            else { e.f.x = 0f; e.f.z = 1.25f; e.f.yaw = PI.toFloat(); e.f.play("KB_Idle_3", 0.12f, loop = true) }
        }
        vEnd = -1f
    }
    fun viewerCmd(c: String) {
        if (!viewer) return
        val cat = vCats[vCat].second
        when (c) {
            "v:c-" -> { vCat = (vCat - 1 + vCats.size) % vCats.size; vIdx = 0 }
            "v:c+" -> { vCat = (vCat + 1) % vCats.size; vIdx = 0 }
            "v:a-" -> vIdx = (vIdx - 1 + cat.size) % cat.size
            "v:a+" -> vIdx = (vIdx + 1) % cat.size
            "v:a-10" -> vIdx = ((vIdx - 10) % cat.size + cat.size) % cat.size
            "v:a+10" -> vIdx = (vIdx + 10) % cat.size
            "v:spd" -> vSpeed = when (vSpeed) { 1f -> 0.5f; 0.5f -> 0.25f; else -> 1f }
            "v:exit" -> { viewer = false; when (vPrevMode) { 0 -> startFight(); 3 -> startParkour(course.spot); else -> startTraining(vPrevMode == 2) }; return }
        }
        vPlay()
    }
    private fun viewerStep(dt: Float) {
        while (input.events.poll() != null) {}
        val e = enemies[0]
        P.f.update(dt); if (e.active) e.f.update(dt)
        P.f.pose(); if (e.active) e.f.pose()
        val it = vCats[vCat].second[vIdx]
        if (!it.loop && P.f.done && vEnd < 0f) vEnd = t
        if (vEnd > 0f && t - vEnd > 0.7f) vPlay()
        tickParts(dt, integrate = false)
        // câmera orbital livre (arraste para girar)
        camYaw -= input.camDX * 0.006f; input.camDX = 0f
        camPitch = M.clamp(camPitch + input.camDY * 0.003f, 0.02f, 1.2f); input.camDY = 0f
        P.f.bone("Hips", tmpA)
        var cx = tmpA[0]; var cz = tmpA[2]
        if (e.active) { e.f.bone("Hips", tmpB); cx = (cx + tmpB[0]) / 2; cz = (cz + tmpB[2]) / 2 }
        piv[0] += (cx - piv[0]) * min(1f, dt * 6f); piv[2] += (cz - piv[2]) * min(1f, dt * 6f); piv[1] += (max(0.95f, tmpA[1]) - piv[1]) * min(1f, dt * 6f)
        camDist += (4f - camDist) * min(1f, dt * 4f); fov = 50f
        val cp = cos(camPitch)
        cam[3] = piv[0]; cam[4] = piv[1]; cam[5] = piv[2]
        cam[0] = piv[0] + sin(camYaw) * cp * camDist; cam[1] = piv[1] + sin(camPitch) * camDist; cam[2] = piv[2] + cos(camYaw) * cp * camDist
        hud.viewer = true
        hud.vCat = vCats[vCat].first; hud.vClip = it.label; hud.vInfo = "${vIdx + 1}/${vCats[vCat].second.size}"
        hud.vSpeed = if (vSpeed == 1f) "1x" else if (vSpeed == 0.5f) "0.5x" else "0.25x"
        hud.vTime = "%.2f / %.2f s".format(P.f.time, P.f.clip?.dur ?: 0f)
    }

    private fun publish() {
        hud.viewer = false; hud.training = mode != 0
        hud.parkour = mode == 3; hud.combat = mode == 3 && combat; hud.voando = mode == 3 && fly
        hud.swim = mode == 3 && P.st == St.SWIM; hud.air = swAir
        if (mode == 3) {
            hud.spot = course.spots[course.spot].name
            hud.hint = course.spots[course.spot].hint
        }
        hud.hpP = P.f.hp / 100f
        val tg = P.tgt?.takeIf { it.active && it.alive } ?: nearest(9f)
        hud.hpE = tg?.let { it.f.hp / it.hpMax } ?: 0f; hud.targetName = tg?.name ?: ""
        hud.groove = if (fever) ((feverUntil - t) / 9f).coerceIn(0f, 1f) else groove; hud.fever = fever
        hud.combo = combo; hud.wave = wave; hud.left = enemies.count { it.active && it.alive }
        val bt = beatTime(); hud.beatPhase = ((bt % BEAT) / BEAT).let { if (it < 0) it + 1 else it }
        // golpe mais próximo de chegar
        var best: Actor? = null; var bl = 9f
        for (e in enemies) if (e.active && e.telegraphing) { val l = strikeAt(e) - t; if (l in 0f..bl) { bl = l; best = e } }
        hud.incoming = if (best != null) bl else -1f
        hud.finisherReady = enemies.any { it.active && it.st == St.STUN } && pair == null
        hud.counterHint = best != null && !best.unblock && bl < 0.45f
        hud.lockOn = lockMode
        warn = if (best != null && bl < BEAT * 2) 1f else 0f
        warnPhase = if (warn > 0f) M.clamp(bl / (BEAT * 2), 0f, 1f) else 0f
        if (best != null) { warnX = best.f.x; warnZ = best.f.z }
    }

    private fun strikeAt(e: Actor) = if (e.ect != null) e.ectStrike else e.impact0

    private fun nearestThreat(): Actor? {
        var best: Actor? = null; var bestStrike = Float.POSITIVE_INFINITY
        for (e in enemies) if (e.active && e.telegraphing) {
            val strike = strikeAt(e)
            if (strike < bestStrike) { best = e; bestStrike = strike }
        }
        return best
    }

    /** ícones sobre a cabeça (contra-ataque / vermelho = esquive) e marcador do alvo */
    private fun markers() {
        for (e in enemies) {
            if (!e.active) continue
            if (e.telegraphing) {
                val l = strikeAt(e) - t
                e.teleK = M.clamp(1f - l / (BEAT * 2), 0f, 1f)
                e.f.bone("Head", tmpA)
                val window = l < 0.45f
                val pulse = 0.5f + 0.5f * sin(t * 30f)
                val red: Float; val green: Float; val blue: Float
                when {
                    e.unblock -> { red = 1f; green = 0.12f; blue = 0.15f }
                    window -> { red = 0.2f; green = 0.95f; blue = 1f }
                    else -> { red = 1f; green = 0.85f; blue = 0.2f }
                }
                val s = if (window) 0.55f + pulse * 0.2f else 0.38f
                emitPart(tmpA[0], tmpA[1] + 0.42f, tmpA[2], 0f, 0f, 0f, 0.02f, 0.02f, red, green, blue, s)
                emitPart(tmpA[0], tmpA[1] + 0.42f, tmpA[2], 0f, 0f, 0f, 0.02f, 0.02f, 1f, 1f, 1f, s * 0.35f)
            } else e.teleK = max(0f, e.teleK - 0.1f)
            if (e.st == St.STUN) { e.f.bone("Head", tmpA); emitPart(tmpA[0] + sin(t * 6f) * 0.25f, tmpA[1] + 0.3f, tmpA[2] + cos(t * 6f) * 0.25f, 0f, 0f, 0f, 0.02f, 0.02f, 1f, 0.85f, 0.2f, 0.18f) }
        }
        val tg = P.tgt
        if (tg != null && tg.targetable && dist(P, tg) < 8f && P.st != St.PAIR)
            emitPart(tg.f.x, 0.04f, tg.f.z, 0f, 0f, 0f, 0.02f, 0.02f, 1f, 0.24f, 0.9f, 0.55f)
    }

    // =====================================================================
    // ENTRADA
    /** montado num unicórnio, os controles guiam o bicho */
    private fun montadoInput(m: Montaria) {
        while (true) {
            val ev = input.events.poll() ?: break
            if (ev.down && ev.b == Btn.PULAR) m.pular()
            if (ev.down && ev.b == Btn.AGACHAR) m.empinar()
            if (ev.down && ev.b == Btn.VOAR) m.alternarVoo()
        }
        // segurando PULAR decola e sobe; AGACHAR desce
        m.comandar(stickMag(), stickYaw(), input.held[Btn.PULAR.ordinal], input.held[Btn.AGACHAR.ordinal])
    }

    /** ao montar: desliga o voo livre do personagem, para não sobrar ligado depois de descer */
    fun pararVoo() { fly = false; vooVy = 0f; vy = 0f; vooRapido = false; vooEsqT = 0f; vooPitch = 0f; vooClip = ""; P.f.flip = 0f }
    fun aviso(texto: String, cor: Int) = say(texto, cor)

    private fun processInput() {
        while (true) {
            val ev = input.events.poll() ?: break
            if (!ev.down) {
                if (ev.b == Btn.DEFESA && P.st == St.BLOCK && P.holdBlock) { P.holdBlock = false; P.f.play("KB_Block_End", 0.12f); P.until = t + 0.3f }
                continue
            }
            if (party) { if (ev.b != Btn.PAUSA) stopParty(); continue }
            press(ev.b)
        }
        while (queued.isNotEmpty() && t - queued.first().second > 0.5f) queued.removeFirst()
        if (queued.isNotEmpty() && canAct(P)) press(queued.removeFirst().first)
        if (input.held[Btn.DEFESA.ordinal] && P.st == St.BLOCK && !P.holdBlock && t - P.stT > 0.32f && t > P.blockTo) {
            P.holdBlock = true; P.f.play("KB_Block_Loop", 0.12f, loop = true)
        }
    }

    private fun canAct(a: Actor): Boolean = when (a.st) {
        St.LOCO, St.CROUCH -> true
        St.ATTACK -> t >= a.cancelAt
        St.BLOCK -> !a.holdBlock && t > a.blockTo
        St.DODGE -> t > a.until - 0.1f
        St.SLIDE -> !slPk && a.f.time > 1.75f
        else -> false
    }

    private fun press(b: Btn) {
        if (introT >= 0f && b != Btn.PAUSA) { if (introT > 1f && b == Btn.PULAR) introT = 99f; return }
        if (playerDownT > 0f || waveClearT > 0f && b != Btn.PAUSA) return
        if (mode == 3 && (b == Btn.PULAR || b == Btn.AGACHAR) && recovering() && stickMag() > 0.3f) cutRecovery()
        if (fly && (b == Btn.PULAR || b == Btn.AGACHAR)) return   // voando, PULAR/AGACHAR são o sobe/desce do voo
        if (fly && (b == Btn.SOCO || b == Btn.CHUTE || b == Btn.DEFESA)) return
        if (fly && b == Btn.ESQUIVA) { vooEsquiva(); return }
        when (b) {
            Btn.VOAR -> if (mode == 3) toggleFly()
            Btn.ESTILO -> if (fly) vooProximoEstilo()
            Btn.ANTERIOR -> if (mode == 3) goSpot(if (course.map >= 1) max(0, course.spot - 1) else course.spot - 1)
            Btn.PROXIMA -> if (mode == 3) { if (course.map < 1 || course.spot + 1 <= course.reached) goSpot(course.spot + 1) else say("AINDA TRANCADO", Color.rgb(255, 61, 240)) }
            Btn.SOCO, Btn.CHUTE -> {
                if (mode == 3 && !combat) return
                if (P.st == St.PAIR || P.st == St.DOWN || P.st == St.GETUP || P.st == St.AIR || P.st == St.TRAV || P.st == St.SWING || P.st == St.WALLRUN) return
                if (b == Btn.SOCO) { val s = enemies.firstOrNull { it.active && it.st == St.STUN && level(it) && dist(P, it) < 4.5f }; if (s != null && pair == null) { startFinisher(s); return } }
                if (!canAct(P)) { if (queued.isEmpty()) queued.addLast(b to t); return }
                playerAttack(if (b == Btn.SOCO) 'S' else 'C')
            }
            Btn.DEFESA -> if (mode != 3 || combat) defend()
            Btn.ESQUIVA -> if (mode != 3 || combat) dodge()
            Btn.PULAR -> if (P.st == St.SWIM) swimAction() else if (P.st == St.TRAV && skOn > 0) skWant = true else if (P.st == St.TRAV && ldOn > 0) ldWant = t + 0.5f else if (P.st == St.HANG) { if (wall != null) wallJump() else climbHang() } else if (padFly || !(mode == 3 && (wallRunPress() || barAgain() || trySwing()))) jump()
            Btn.AGACHAR -> if (P.st == St.SWIM) Unit else if (P.st == St.TRAV && skOn > 0) stiltDrop() else if (P.st == St.TRAV && ldOn > 0) ldSlide = t + 0.5f else if (P.st == St.WALLRUN) dropWallRun() else if (P.st == St.SWING) dropBar() else if (P.st == St.HANG) { if (wall != null) dropWall() else dropHang() } else if (mode == 3 && (tryWallDown() || tryLadder(top = true) || tryLedgeDown())) Unit else if (mode == 3 && (rampNear() || (glOn && glPhase == 0))) glSitWant = t + 0.7f else if (P.st == St.LOCO && P.spd > 3.8f) startSlide()
            Btn.PAUSA -> {}
            Btn.MIRA -> {
                lockMode = !lockMode
                if (lockMode && P.tgt?.targetable != true) P.tgt = nearest(10f)
                say(if (lockMode) "MIRA TRAVADA" else "MIRA LIVRE", Color.rgb(45, 226, 255))
            }
        }
    }

    private fun nearest(maxD: Float): Actor? {
        var best: Actor? = null; var bestDist = maxD
        for (e in enemies) {
            if (!e.targetable || !level(e)) continue
            val d = dist(P, e)
            if (d < bestDist) { best = e; bestDist = d }
        }
        return best
    }

    /** alvo estilo free flow: direção do analógico manda; sem analógico, continua no alvo atual ou o mais perto */
    private fun pickTarget(): Actor? {
        if (lockMode) { val l = P.tgt; if (l != null && l.targetable) return l }
        val moving = stickMag() > 0.35f
        val sy = if (moving) stickYaw() else 0f
        var found = false; var best: Actor? = null; var bestScore = Float.POSITIVE_INFINITY
        for (e in enemies) {
            if (!e.targetable || !level(e)) continue
            val d = dist(P, e)
            if (d >= 8.5f) continue
            found = true
            val score = if (moving) abs(M.angDiff(faceYaw(P, e), sy)) * 2.4f + d * 0.28f
                else d + abs(M.angDiff(faceYaw(P, e), P.f.yaw)) * 0.6f
            if (score < bestScore) { best = e; bestScore = score }
        }
        if (!found) return null
        if (moving) { val target = best ?: return null; return if (abs(M.angDiff(faceYaw(P, target), sy)) < 1.15f) target else null }
        val cur = P.tgt
        if (cur != null && cur.targetable && dist(P, cur) < 3.5f) return cur
        return best
    }

    // =====================================================================
    // GOLPES — escolhidos por contexto (posição no combo, distância, lado), sem repetir os últimos
    private val S_LIGHT = arrayOf("KB_p_Jab_L_1", "KB_p_Jab_R_1", "KB_m_Jab_L", "KB_m_Jab_R", "KB_p_Hook_L", "KB_p_Hook_R", "KB_p_MidJab_L", "KB_p_MidJab_R", "KB_p_Uppercut_L", "KB_p_Uppercut_R", "KB_p_Elbow_L", "KB_p_Elbow_R")
    private val S_MID = arrayOf("KB_m_Hook_L", "KB_m_Hook_R", "KB_p_MidHook_L", "KB_p_MidHook_R", "KB_p_MidUppercut_L", "KB_p_MidUppercut_R", "KB_m_Overhand_L", "KB_m_Uppercut_L", "KB_m_Uppercut_R", "KB_p_Elbow_Top_L", "KB_p_Elbow_Top_R", "KB_m_Backswing_R")
    private val S_HEAVY = arrayOf("KB_m_Overhand_R", "KB_m_BackfistRound_R", "KB_m_Backswing_L", "KB_m_Backelbow_Uppercut_R", "KB_m_BackfistRound_L", "KB_m_Uppercut_R", "KB_m_ElbowRound_R")
    private val S_LUNGE = arrayOf("KB_JumpPunch", "KB_p_Jab_R_1", "KB_m_Overhand_L", "KB_p_Hook_R", "KB_p_Uppercut_R")
    private val C_LIGHT = arrayOf("KB_p_LowKick_L_1", "KB_p_LowKick_R_1", "KB_p_LowKick_R_2", "KB_p_MidKickFront_L", "KB_p_MidKickFront_R", "KB_p_HighKickStraight_R", "KB_p_MidKickStraight_R")
    private val C_MID = arrayOf("KB_m_MidKick_R", "KB_m_MidKick_L_2", "KB_m_MidKickRoud_R_1", "KB_m_KneeLeft", "KB_m_KneeRight", "KB_p_HighKick_R_1", "KB_m_MidKickStraight_R", "KB_m_SideKickLeft", "KB_p_MidKick_R_1")
    private val C_HEAVY = arrayOf("KB_m_RoundhouseKickRight", "KB_m_HighKickRound_R_1", "KB_m_HighKickRound_L_1", "KB_m_HighKick_R", "KB_AxeKick", "KB_m_KickUppercut_R", "KB_m_BackKick_R", "KB_m_HighKick_R_2")
    private val C_LUNGE = arrayOf("KB_MidKickStraightLong", "KB_p_MidKickStraight_R", "KB_m_SideKickLeft", "KB_p_HighKickStraight_R")
    private val recent = ArrayDeque<String>()
    private var lastSide = 'R'

    private fun chooseMove(pool: Array<String>): Move? {
        val ok = pool.filter { moves[it]?.hits?.isNotEmpty() == true && P.f.has(it) }
        if (ok.isEmpty()) return null
        val fresh = ok.filter { it !in recent }.ifEmpty { ok }
        // alterna lados (esquerda/direita) para o combo fluir
        val other = fresh.filter { side(it) != lastSide }.ifEmpty { fresh }
        val n = other[rnd.nextInt(other.size)]
        recent.addLast(n); while (recent.size > 5) recent.removeFirst()
        lastSide = side(n)
        return moves[n]
    }
    private fun side(n: String): Char { val l = moves[n]?.hits?.firstOrNull()?.limb ?: return 'R'; return if (l.startsWith("Left")) 'L' else 'R' }

    private fun playerAttack(kind: Char) {
        if (t - lastAtkT > 1.0f) chain = 0
        val tg = pickTarget()
        P.tgt = tg ?: P.tgt
        if (tg != null && dist(P, tg) > 2.1f) { startLunge(tg, kind); return }
        doAttack(tg, kind, false)
    }

    private var lungeKind = 'S'
    private fun startLunge(tg: Actor, kind: Char) {
        P.set(St.LUNGE, t); P.move = null; P.tgt = tg; lungeKind = kind
        P.f.yaw = faceYaw(P, tg)
        P.f.playInPlace("GS_Sprint_Loop_F", db?.tracks?.get("GS_Sprint_Loop_F"), 0.08f, loop = true, speed = 1.5f)
        P.invulnFrom = t; P.invulnTo = t + 0.6f
        P.until = t + 0.6f
        audio.whoosh()
    }
    private fun lungeTick(dt: Float) {
        val tg = P.tgt
        if (tg == null || !tg.targetable) { neutral(P, 0.15f); return }
        val d = dist(P, tg); val face = faceYaw(P, tg)
        P.f.yaw += M.angDiff(face, P.f.yaw) * min(1f, dt * 20f)
        val step = min(15f * dt, max(0f, d - 1.25f))
        P.f.x += sin(face) * step; P.f.z += cos(face) * step
        if (rnd.nextFloat() < 0.8f) { P.f.bone("Spine1", tmpA); emitPart(tmpA[0], tmpA[1], tmpA[2], 0f, 0.2f, 0f, 0.22f, 0.22f, 1f, 0.24f, 0.9f, 0.16f) }
        if (d <= 1.35f || t >= P.until) doAttack(tg, lungeKind, true)
    }

    private fun doAttack(tg: Actor?, kind: Char, lunge: Boolean) {
        val grade = beatGrade()
        val crouch = input.held[Btn.AGACHAR.ordinal]
        val pos = chain % 4
        val heavy = pos == 3 || (fever && pos == 1)
        // FEVER: o golpe pesado vira uma finalização cinematográfica
        if (fever && pos == 3 && tg != null && tg.targetable && dist(P, tg) < 3f && pair == null && rnd.nextFloat() < 0.6f) { startFinisher(tg); chain++; lastAtkT = t; return }
        val pool = when {
            crouch -> if (kind == 'S') arrayOf("KB_crouch_p_Jab_L", "KB_crouch_p_Uppercut_R", "KB_crouch_m_Uppercut_R") else arrayOf("KB_crouch_m_LowKickRound_R", "KB_m_LowKickRound_R", "KB_m_LowKickL_Special")
            lunge && !heavy -> if (kind == 'S') S_LUNGE else C_LUNGE
            heavy -> if (kind == 'S') S_HEAVY else C_HEAVY
            pos == 2 -> if (kind == 'S') S_MID else C_MID
            else -> if (kind == 'S') S_LIGHT else C_LIGHT
        }
        val mv = chooseMove(pool) ?: return
        P.heavyHit = heavy
        chain++; lastAtkT = t
        if (tg != null) {
            P.magnet = true; P.tgt = tg
        } else {
            P.magnet = false
            if (stickMag() > 0.35f) P.f.yaw = stickYaw()
        }
        startAttack(P, tg, mv, grade, if (heavy) 1.05f else 1.2f, immediate = true)
    }

    private fun startAttack(a: Actor, target: Actor?, mv: Move, grade: Int, maxSp: Float, impactAt: Float = -1f, immediate: Boolean = false) {
        val h0 = mv.hits[0].t
        val sp = if (immediate || impactAt <= 0f) maxSp else M.clamp(h0 / max(0.1f, impactAt - t), 0.6f, 1.2f)
        val skip = if (immediate) max(0f, h0 - (if (a.heavyHit) 0.3f else 0.22f)) else 0f
        val imp = if (impactAt > 0) impactAt else t + (h0 - skip) / sp
        val wasAttacking = a.st == St.ATTACK || a.st == St.LUNGE
        a.move = mv; a.hitIdx = 0; a.sp = sp; a.grade = grade; a.lastMove = mv.name; a.tgt = target
        a.t0 = imp - h0 / sp; a.impact0 = imp
        a.until = a.t0 + mv.dur / sp
        a.cancelAt = a.t0 + (mv.hits.last().t + 0.2f) / sp
        if (immediate) a.until = min(a.until, a.cancelAt + 0.42f)
        a.set(St.ATTACK, t)
        if (a.t0 <= t + 0.01f) a.f.play(mv.name, if (wasAttacking) 0.13f else 0.1f, speed = sp, at = max(0f, (t - a.t0) * sp))
        else if (!a.isPlayer) a.f.play("KB_Block_Start".takeIf { a.f.has(it) } ?: idleName(a), 0.2f)
        if (a.heavyHit || !a.isPlayer) audio.whoosh()
    }

    private fun attackTick(a: Actor, dt: Float) {
        val mv = a.move ?: return
        val target = a.tgt
        if (a.f.name != mv.name && t >= a.t0) a.f.play(mv.name, 0.1f, speed = a.sp, at = max(0f, (t - a.t0) * a.sp))
        if (a.hitIdx < mv.hits.size) {
            val h = mv.hits[a.hitIdx]
            val hitAt = a.t0 + h.t / a.sp
            if (a.magnet && target != null && target.st != St.DOWN && target.active) {
                val dx = target.f.x - a.f.x; val dz = target.f.z - a.f.z; val d = max(1e-3f, hypot(dx, dz))
                val left = max(hitAt - t, 0f); val w = if (left <= dt) 1f else M.clamp(dt / left, 0f, 1f)
                a.f.yaw += M.angDiff(atan2(dx, dz), a.f.yaw) * min(1f, w * 2.5f)
                val reach = max(h.reach + 0.2f, 0.62f)
                if (d < (if (a.isPlayer) 3.4f else 8f)) { val cap = (if (a.isPlayer) 6f else 1.2f) * dt; val m = M.clamp((d - reach) * w, -cap, cap); a.f.x += dx / d * m; a.f.z += dz / d * m }
            }
            if (t >= hitAt - 1e-4f) {
                if (target != null) impact(a, target, mv, h)
                else if (a.isPlayer) { val o = enemies.filter { it.targetable }.minByOrNull { dist(a, it) }; if (o != null && dist(a, o) < 1.6f) impact(a, o, mv, h) }
                a.hitIdx++
            }
        }
        if (a.isPlayer && t >= a.cancelAt && stickMag() > 0.5f) { neutral(a, 0.15f); return }
        if (t >= a.until - 0.02f || (a.hitIdx >= mv.hits.size && a.f.done)) { a.unblock = false; neutral(a, 0.18f) }
    }

    private val tmpA = FloatArray(3); private val tmpB = FloatArray(3)

    // ---------- poças: ondulação e gotinhas quando o pé pisa ----------
    /** ondulação na poça: posição, instante e força */
    class Rip(val x: Float, val z: Float, val t0: Float, val k: Float)
    val rips = ArrayList<Rip>()
    private val footUp = booleanArrayOf(true, true); private val footPos = FloatArray(3)
    private fun fract(v: Float) = v - floor(v)
    private fun hs2(qx: Float, qy: Float): Float {
        var kx = fract(qx * 0.1031f); var ky = fract(qy * 0.1031f); var kz = fract(qx * 0.1031f)
        val d = kx * (ky + 33.33f) + ky * (kz + 33.33f) + kz * (kx + 33.33f)
        kx += d; ky += d; kz += d
        return fract((kx + ky) * kz)
    }
    private fun vn2(px: Float, py: Float): Float {
        val ix = floor(px); val iy = floor(py); var fx = px - ix; var fy = py - iy
        fx = fx * fx * (3f - 2f * fx); fy = fy * fy * (3f - 2f * fy)
        val a = hs2(ix, iy); val b = hs2(ix + 1f, iy); val c = hs2(ix, iy + 1f); val d = hs2(ix + 1f, iy + 1f)
        return (a + (b - a) * fx) * (1f - fy) + (c + (d - c) * fx) * fy
    }
    /** a mesma máscara de poça do chão (Gfx.FLOOR_FS): 0 seco, 1 dentro da poça */
    fun puddle(x: Float, z: Float): Float {
        val v = vn2(x * 0.21f + 3f, z * 0.21f + 3f) * 0.72f + vn2(x * 0.9f, z * 0.9f) * 0.28f
        val u = M.clamp((v - 0.5f) / 0.12f, 0f, 1f)
        return u * u * (3f - 2f * u)
    }
    private fun puddleTick() {
        if (mode != 3 || viewer) { if (rips.isNotEmpty()) rips.clear(); return }
        wrips.removeAll { t - it.t0 > 2.4f }
        if (P.st == St.SWIM || Arena.poolAt(P.f.x, P.f.z) != null) return
        rips.removeAll { t - it.t0 > 1.1f }
        val f = P.f
        if (f.y > 0.4f) { footUp[0] = false; footUp[1] = false; return }
        for (i in 0..1) {
            f.bone(if (i == 0) "LeftToeBase" else "RightToeBase", footPos)
            val y = footPos[1]
            if (y > 0.13f) { footUp[i] = true; continue }
            if (y > 0.06f || !footUp[i]) continue
            footUp[i] = false
            val x = footPos[0]; val z = footPos[2]
            if (Arena.ground(x, z, f.y) > 0.05f || puddle(x, z) < 0.55f) continue
            val e = M.clamp(0.35f + P.spd * 0.11f, 0.35f, 1f)
            if (rips.size >= 4) rips.removeAt(0)
            rips.add(Rip(x, z, t, e))
            repeat(2 + (e * 5f).toInt()) {
                val a = rnd.nextFloat() * 6.283f; val v = (0.25f + rnd.nextFloat() * 0.5f) * (0.5f + e)
                emitPart(x, 0.03f, z, cos(a) * v, 0.9f + rnd.nextFloat() * 0.9f * e, sin(a) * v, 0.38f + rnd.nextFloat() * 0.12f, 0.5f, 0.55f, 0.82f, 1f, 0.028f + rnd.nextFloat() * 0.022f)
            }
        }
    }
    private fun impact(a: Actor, o: Actor, mv: Move, h: Hit) {
        if (o.st == St.DOWN || o.st == St.PAIR || !o.active) return
        a.f.pose(); a.f.bone(h.limb, tmpA)
        val reachD = hypot(tmpA[0] - o.f.x, tmpA[2] - o.f.z)
        if (reachD > (if (a.magnet) 1.7f else 1.05f)) return
        if (t in o.invulnFrom..o.invulnTo) {
            audio.whoosh()
            if (o.isPlayer) perfectDodge()
            return
        }
        val blocked = !a.unblock && (t in o.blockFrom..o.blockTo || (o.st == St.BLOCK && o.holdBlock))
        if (blocked) {
            audio.block(); burst(tmpA, 0.3f, 0.85f, 1f, 18, 2.6f); a.f.freeze = 0.08f; o.f.freeze = 0.08f; shake = 0.4f
            if (o.isPlayer) { addGroove(0.04f); say("DEFENDEU", Color.rgb(45, 226, 255)); o.f.hp -= 1f }
            return
        }
        if (a.isPlayer) playerHits(o, mv, h) else enemyHits(a, mv)
    }

    /** o jogador acerta um inimigo */
    private fun playerHits(o: Actor, mv: Move, h: Hit) {
        val heavy = P.heavyHit
        val g = P.grade
        val dmg = (if (heavy) 15f else 8f) * floatArrayOf(0.75f, 0.9f, 1.15f)[g] * (if (fever) 1.6f else 1f)
        o.f.hp = max(0f, o.f.hp - dmg)
        if (mode != 0) { if (o.f.hp < 60f) o.f.hp = o.hpMax; if (g < 2) say(pretty(mv.name), Color.WHITE) }
        // brutamontes não para com golpe leve no meio do ataque (só toma dano)
        val armored = o.kind == 1 && !heavy && o.st == St.ATTACK && o.f.hp > 0f
        val stop = if (heavy) 0.19f else 0.1f
        P.f.freeze = stop; o.f.freeze = stop + 0.03f
        if (P.st == St.ATTACK) { P.t0 += stop; P.cancelAt += stop; P.until += stop }
        if (heavy) slowUntil = t + 0.22f
        audio.hit(heavy); burst(tmpA, 1f, 0.25f, 0.85f, if (heavy) 46 else 24, if (heavy) 4.8f else 3f)
        shake = if (heavy) 1.6f else 0.7f; fovKick = if (heavy) -7f else -2.5f; o.f.flash = if (heavy) 1f else 0.6f
        hud.flash = if (heavy) 0.35f else 0.12f; hud.flashAt = System.currentTimeMillis()
        combo++; comboT = t
        addGroove(floatArrayOf(0.025f, 0.045f, 0.07f)[g] + (if (heavy) 0.03f else 0f))
        if (g == 2) { audio.perfect(); say("PERFEITO!", Color.rgb(255, 210, 61)) }
        else if (combo % 10 == 0) say("$combo HITS!", Color.rgb(255, 61, 240))
        // empurrão do alvo e de quem estiver colado nele
        val dx = o.f.x - P.f.x; val dz = o.f.z - P.f.z; val l = max(1e-3f, hypot(dx, dz)); val push = if (heavy) 7.5f else 1.6f
        P.f.vx += dx / l * (if (heavy) 1.2f else 0.6f); P.f.vz += dz / l * (if (heavy) 1.2f else 0.6f)
        o.f.vx = dx / l * push; o.f.vz = dz / l * push
        if (heavy) for (e in enemies) if (e !== o && e.targetable && hypot(e.f.x - o.f.x, e.f.z - o.f.z) < 1.8f) { e.f.vx += dx / l * 2.5f; e.f.vz += dz / l * 2.5f }
        if (o.f.hp <= 0f) { knockdown(o, mv, lethal = true); return }
        if (armored) return
        if (o.ect != null) { o.ect = null; say("INTERROMPEU", Color.rgb(255, 157, 245)) }
        if (o.kind == 1 && o.f.hp < o.hpMax * 0.3f && o.st != St.STUN) { stun(o); return }
        if (heavy && o.kind == 0) { knockdown(o, mv, lethal = false); return }
        hurt(o, P, heavy, h)
        nextAtk = max(nextAtk, t + BEAT * 0.5f)
    }

    /** um inimigo acerta o jogador (golpe comum ou vermelho) */
    private fun enemyHits(a: Actor, mv: Move) {
        val dmg = if (a.unblock) 18f else 10f
        damagePlayer(a, dmg, a.unblock)
    }

    private fun damagePlayer(a: Actor, dmg: Float, heavy: Boolean) {
        if (P.st == St.PAIR || P.st == St.DOWN) return
        P.f.hp = max(if (mode != 0) 1f else 0f, P.f.hp - dmg); combo = 0; chain = 0; groove = max(0f, groove - 0.12f)
        P.f.bone("Spine2", tmpB)
        audio.hit(heavy); burst(tmpB, 0.25f, 0.9f, 1f, 26, 3f); P.f.freeze = 0.09f; a.f.freeze = 0.09f; shake = if (heavy) 1f else 0.7f; P.f.flash = 0.6f
        say("ATINGIDO", Color.rgb(255, 91, 109))
        val dx = P.f.x - a.f.x; val dz = P.f.z - a.f.z; val l = max(1e-3f, hypot(dx, dz)); P.f.vx = dx / l * (if (heavy) 3.5f else 1.4f); P.f.vz = dz / l * (if (heavy) 3.5f else 1.4f)
        if (P.f.hp <= 0f) {
            P.move = null; P.set(St.DOWN, t); P.f.play("KB_HighKO_Powerful".takeIf { P.f.has(it) } ?: "KB_MidKO", 0.08f)
            playerDownT = t; slowUntil = t + 1f; say("K.O.", Color.rgb(255, 91, 109)); return
        }
        P.move = null; P.set(St.HURT, t); P.until = t + if (heavy) 0.45f else 0.3f
        P.f.yaw = faceYaw(P, a)
        P.f.play(if (heavy) "KB_Hit_m_HighFront_Stagger" else "KB_Hit_m_HighFront_Med", 0.07f, speed = 1.2f, at = 0.04f)
        queued.clear()
    }

    private fun hurt(o: Actor, a: Actor, heavy: Boolean, h: Hit) {
        val rel = M.angDiff(atan2(a.f.x - o.f.x, a.f.z - o.f.z), o.f.yaw)
        val side = if (abs(rel) < 0.7f) "Front" else if (abs(rel) > 2.4f) "Back" else if (rel > 0) "Left" else "Right"
        val lvl = if (h.y < 0.7f) "Low" else if (h.y < 1.2f) "Mid" else "High"
        val cands = if (heavy) listOf("KB_Hit_m_${lvl}${side}_Stagger", "KB_Hit_m_${lvl}${side}_Med", "KB_Hit_m_MidFront_Stagger", "KB_Hit_m_HighFront_Stagger")
                    else listOf("KB_Hit_p_${lvl}${side}_Weak", "KB_Hit_m_${lvl}${side}_Weak", "KB_Hit_m_${lvl}${side}_Med", "KB_Hit_p_${lvl}Front_Weak", "KB_Hit_p_HighFront_Weak")
        val n = cands.firstOrNull { o.f.has(it) } ?: "KB_Hit_p_HighFront_Weak"
        o.move = null; o.unblock = false; o.set(St.HURT, t); o.until = t + if (heavy) 0.75f else 0.48f
        o.f.play(n, 0.06f, speed = 1.2f, at = 0.03f)
    }

    private fun stun(o: Actor) {
        o.move = null; o.ect = null; o.unblock = false; o.set(St.STUN, t); o.until = t + BEAT * 8
        o.f.play("KB_Hit_m_HighFront_Stagger", 0.1f); say("ATORDOADO! (SOCO)", Color.rgb(255, 210, 61))
    }

    private fun knockdown(o: Actor, mv: Move, lethal: Boolean) {
        val n = when { mv.name.contains("Uppercut") -> "KB_UpperKO"; mv.mid -> "KB_MidKO_Powerful"; side(mv.name) == 'L' -> "KB_HighKO_L"; else -> "KB_HighKO_R" }
        o.move = null; o.ect = null; o.unblock = false; o.set(St.DOWN, t)
        o.f.play(if (o.f.has(n)) n else "KB_MidKO", 0.05f); o.f.freeze = 0.22f
        // é lançado para trás
        val dx = o.f.x - P.f.x; val dz = o.f.z - P.f.z; val l = max(1e-3f, hypot(dx, dz)); o.f.vx = dx / l * 9f; o.f.vz = dz / l * 9f
        shake = 1.8f; fovKick = -8f; slowUntil = t + 0.4f; hud.flash = 0.45f; hud.flashAt = System.currentTimeMillis()
        if (lethal) { o.alive = false; o.getupAt = -1f; say(if (enemies.none { it.active && it.alive }) "ONDA LIMPA!" else "K.O.!", Color.rgb(255, 210, 61)); addGroove(0.08f) }
        else o.getupAt = t + (o.f.clip?.dur ?: 1.5f) + 0.5f
    }

    fun addGroove(v: Float) {
        if (fever) return
        groove = min(1f, groove + v)
        if (groove >= 1f) { fever = true; feverUntil = t + 9f; say("FEVER!", Color.rgb(255, 210, 61)); audio.perfect(); slowUntil = t + 0.4f }
    }

    // =====================================================================
    // DEFESA / CONTRA-ATAQUE (Arkham: o golpe dele vira a animação em par)
    private fun defend() {
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR || P.st == St.TRAV || P.st == St.SWING || P.st == St.HANG || P.st == St.WALLRUN || P.st == St.HURT && t < P.until) return
        var best: Actor? = null; var bl = 9f
        for (e in enemies) if (e.active && e.ect != null && !e.ectStruck && dist(P, e) < 3.2f) { val l = e.ectStrike - t; if (l < 0.45f && l < bl) { bl = l; best = e } }
        val e = best
        if (e != null && pair == null) {
            val ca = e.ect!!
            val opts = ca.pairs.filter { P.f.has(it.p) && e.f.has(it.e) }
            val cd = opts[rnd.nextInt(opts.size)]
            val at = min(e.f.time, ca.strike)
            val y = e.f.yaw; val c = cos(y); val s = sin(y)
            e.f.x -= c * e.f.stripX + s * e.f.stripZ; e.f.z -= -s * e.f.stripX + c * e.f.stripZ
            e.f.stripX = 0f; e.f.stripZ = 0f
            e.ect = null
            startPair(cd, e, at, y)
            say(if (bl < 0.18f) "CONTRA PERFEITO!" else "CONTRA-ATAQUE!", Color.rgb(45, 226, 255)); addGroove(if (bl < 0.18f) 0.2f else 0.14f); audio.perfect()
            combo++; comboT = t
            return
        }
        // vermelho chegando: defender não adianta
        if (enemies.any { it.active && it.unblock && it.st == St.ATTACK && it.impact0 - t in 0f..0.6f }) say("ESQUIVE!", Color.rgb(255, 59, 92))
        P.move = null; P.set(St.BLOCK, t); P.holdBlock = false
        P.blockFrom = t; P.blockTo = t + 0.35f; P.until = t + 0.45f
        P.tgt?.let { if (it.targetable && dist(P, it) < 4f) P.f.yaw = faceYaw(P, it) }
        P.f.play("KB_Block_Single", 0.07f, speed = 1.4f, at = 0.08f)
    }

    // =====================================================================
    // ESQUIVA: sai na hora de qualquer estado (menos par/queda), vai pra direção do analógico
    // AGACHAR correndo: rolamento de parkour que já sai na corrida (o corpo anda junto com o root da animação)
    private var slideYaw = 0f
    private fun startSlide() {
        P.set(St.SLIDE, t); P.move = null
        slideYaw = P.f.yaw
        slPk = false
        if (mode == 3 && P.f.has(SL_IN) && ledgeTracks.containsKey(SL_IN)) {
            // alinhado com a pista quando já vem quase reto
            if (abs(sin(slideYaw)) < 0.26f) slideYaw = if (cos(slideYaw) > 0f) 0f else PI.toFloat()
            // apertou já em cima de uma barra: pula o começo em pé e vai direto para a descida
            var d = 0.2f
            while (d < 2.6f && !lowAhead(-d, d)) d += 0.1f
            val from = if (d >= 2.6f) 6f else M.clamp(17f - (d - 0.2f) / 0.17f, 6f, 14.5f)
            slPk = true; slPhase = 0; slPrev = from / 30f
            P.f.liveNext = true
            playGs(SL_IN, if (from > 9f) 0.14f else 0.22f, speed = 1.15f, at = slPrev)
            slV = max(5.8f, P.spd)
            audio.whoosh()
            return
        }
        playGs("GS_Jump_F_Land_Roll_${foot()}", 0.12f, speed = ROLL_SPEED, at = ROLL_IN)
        rootPrev = ROLL_IN
        P.spd = max(P.spd, 5f)
        P.invulnFrom = t; P.invulnTo = t + 0.55f
        audio.whoosh()
    }
    private val ROLL_IN = 1.0f; private val ROLL_OUT = 2.2f; private val ROLL_SPEED = 1.4f
    private fun slideTick(dt: Float) {
        if (slPk) { slidePkTick(dt); return }
        val f = P.f
        f.yaw = slideYaw
        moveByRoot(1f)
        if (f.time >= ROLL_OUT) {
            P.spd = if (stickMag() > 0.3f) 4.5f else 0f
            P.st = St.LOCO; P.stT = t; mmT = 0f; hold = 0f; idleFor = 0f
        }
    }
    private fun lockTarget(): Actor? = if (lockMode) P.tgt?.takeIf { it.targetable && dist(P, it) < 12f } else null

    private fun dodge() {
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR || P.st == St.TRAV || P.st == St.SWING || P.st == St.HANG || P.st == St.WALLRUN || (P.st == St.HURT && t - P.stT < 0.15f)) return
        val doubleTap = t - lastDodgeTap < 0.3f; lastDodgeTap = t
        if (P.st == St.DODGE && t < P.until - 0.1f) { if (queued.isEmpty()) queued.addLast(Btn.ESQUIVA to t); return }
                P.move = null; queued.clear()
        val m = stickMag()
        // alvo de referência: quem está atacando (ou o mais perto)
        val threat = nearestThreat() ?: nearest(6f)
        val lock = lockTarget() ?: threat
        val faceY = if (lock != null && dist(P, lock) < 6f) faceYaw(P, lock) else P.f.yaw
        val dir: String; val moveYaw: Float
        if (m < 0.35f) { dir = "Back"; moveYaw = faceY + PI.toFloat() }
        else { moveYaw = stickYaw(); val rel = M.angDiff(moveYaw, faceY); dir = when { abs(rel) < 0.8f -> "Forward"; abs(rel) > 2.35f -> "Back"; rel > 0 -> "Left"; else -> "Right" } }
        val big = false
        val name = (if (rnd.nextBoolean()) "DG_EvadeStep_" else "DG_SmallStep_") + dir
        val n = if (P.f.has(name)) name else "DG_SmallStep_$dir"
        val sp = if (big) 1.7f else 2.1f
        P.set(St.DODGE, t)
        // o clipe já desloca na direção certa; o corpo fica virado pro inimigo
        P.f.yaw = faceY
        P.f.play(n, 0.03f, speed = sp, at = 0.08f, rm = true)
        val c = P.f.clip!!
        // impulso extra (dash com rastro, estilo Dead as Disco): ~1.5 m a mais, na hora
        val burst = if (big) 7f else 9f
        P.f.vx = sin(moveYaw) * burst; P.f.vz = cos(moveYaw) * burst
        dashTrailUntil = t + 0.22f
        P.invulnFrom = t; P.invulnTo = t + (if (big) 0.45f else 0.3f)
        P.until = t + min(if (big) 0.5f else 0.26f, (c.dur * (if (big) 0.78f else 0.55f) - 0.08f) / sp)
        audio.whoosh()
        // esquiva perfeita: um golpe ia chegar agora
        if (threat != null && threat.telegraphing && strikeAt(threat) - t in 0f..0.35f) { P.invulnTo = max(P.invulnTo, strikeAt(threat) + 0.12f) }
    }
    private var dashTrailUntil = 0f
    private fun perfectDodge() {
        addGroove(0.1f); say("ESQUIVA PERFEITA", Color.rgb(140, 255, 210)); slowUntil = t + 0.3f; audio.perfect()
    }

    // =====================================================================
    // PULO, QUEDA E PARKOUR
    private var airKind = "Stand"; private var airDir = "F"; private var airPhase = 0; private var vy = 0f; private var peakY = 0f
    private var fly = false; private var vooVy = 0f   // voo livre (botão VOAR): sem colisão nem gravidade
    private var landT = 0f; private var landLen = 0f; private var landRoot = false; private var takeoffT = 0f
    private var leftFoot = false; private var vaultTurn = false
    private fun foot(): String { leftFoot = !leftFoot; return if (leftFoot) "Lfoot" else "Rfoot" }
    private val trk = FloatArray(4); private val trk0 = FloatArray(4)
    private fun level(e: Actor) = abs(e.f.y - P.f.y) < 0.5f
    private fun playGs(n: String, fade: Float, loop: Boolean = false, speed: Float = 1f, at: Float = 0f) {
        used.add(n); P.f.playInPlace(n, db?.tracks?.get(n), fade, loop, speed, at)
    }
    /** primeiro nome que existe entre as opções */
    private fun firstOf(vararg n: String): String? = n.firstOrNull { gs.containsKey(it) }

    // ---- portais de chão entre as ilhas: pisar neles dissolve o personagem em holograma azul (de cima para baixo), na MESMA pose;
    //      no outro portal ele se materializa de baixo para cima. Sem girar, sem subir, sem trocar de animação. ----
    @Volatile var tpPulso = 0f      // brilho dos portais (0..1), lido pelo desenho da água
    @Volatile var tpFlash = 0f      // clarão por cima da tela (0..1)
    @Volatile var tpHolo = -9f      // altura (0..1 do corpo) da linha do holograma; <= -5 = efeito desligado
    @Volatile var tpHoloD = 0f      // 0..1: apaga de vez o que já virou holograma
    private var padFly = false; private var padFlip = false
    private var tpFase = 0          // 0 livre, 1 dissolvendo no portal de saída, 2 materializando no portal de chegada
    private var tpT = 0f; private var tpDest = 0; private var tpTrava = true; private var tpYaw0 = 0f
    private var tpX0 = 0f; private var tpZ0 = 0f
    private val TP_SOBE = 1.25f; private val TP_DESCE = 1.25f; private val TP_VAZIO = 0.3f
    private fun tpFim() { P.f.hold = false; tpHolo = -9f; tpHoloD = 0f; tpFlash = 0f }
    /** partículas ciano na altura da linha do holograma (sobem e esvaem) */
    private fun tpFagulhas(f: Fighter, linha: Float, dt: Float, sobe: Float) {
        val n = (dt * 110f + rnd.nextFloat()).toInt().coerceAtMost(6)
        repeat(n) {
            val a = rnd.nextFloat() * 6.283f; val r = 0.12f + rnd.nextFloat() * 0.5f
            emitPart(f.x + cos(a) * r, f.y + 2.1f * linha.coerceIn(0f, 1.05f) + (rnd.nextFloat() - 0.5f) * 0.12f, f.z + sin(a) * r,
                cos(a) * 0.25f, sobe * (0.5f + rnd.nextFloat() * 0.9f), sin(a) * 0.25f, 0.5f + rnd.nextFloat() * 0.5f, 0.9f, 0.25f, 0.9f, 1f, 0.03f + rnd.nextFloat() * 0.035f, 0f)
        }
    }

    /** true enquanto o personagem está no meio do teletransporte (sem controle) */
    private fun portalTick(dt: Float): Boolean {
        val f = P.f
        if (sala == null || !Arena.naCasa) { if (tpFase != 0) tpFim(); tpFase = 0; tpPulso = 0f; tpFlash = 0f; tpTrava = true; return false }
        when (tpFase) {
            0 -> {
                tpPulso = max(0f, tpPulso - dt * 1.6f); tpFlash = max(0f, tpFlash - dt * 3f)
                val i = Casa.padPerto(f.x, f.z)
                if (tpTrava) { if (i < 0) tpTrava = false; return false }      // acabou de chegar: só vale de novo depois de sair do portal
                if (i < 0 || (P.st != St.LOCO && P.st != St.CROUCH)) return false
                if (f.y > Arena.ground(f.x, f.z, f.y) + 0.3f) return false
                tpFase = 1; tpT = 0f; tpDest = i; tpYaw0 = f.yaw; tpX0 = f.x; tpZ0 = f.z
                svx = 0f; svz = 0f; P.spd = 0f
                f.hold = true                      // congela a pose em que ele pisou no portal
                tpHolo = 1.12f; tpHoloD = 0f
                audio.whoosh(); shake = max(shake, 0.1f)
                return true
            }

            1 -> {
                tpT += dt
                val k = (tpT / TP_SOBE).coerceIn(0f, 1f)
                val e = k * k * (3f - 2f * k)
                val cx = if (tpDest == 0) CasaDados.PAD_AX else CasaDados.PAD_BX
                val cz = if (tpDest == 0) CasaDados.PAD_AZ else CasaDados.PAD_BZ
                f.x = tpX0 + (cx - tpX0) * min(1f, tpT / 0.2f); f.z = tpZ0 + (cz - tpZ0) * min(1f, tpT / 0.2f)
                f.y = Arena.ground(f.x, f.z, f.y.coerceAtMost(Casa.BASE + 0.5f)); f.yaw = tpYaw0
                f.hold = true
                tpHolo = 1.12f - 1.27f * e                          // a linha desce da cabeça aos pés: o que fica acima vira holograma e some
                tpHoloD = ((k - 0.8f) / 0.2f).coerceIn(0f, 1f).let { it * it * (3f - 2f * it) }
                if (tpT >= TP_SOBE) { tpHolo = -0.2f; tpHoloD = 1f }
                else tpFagulhas(f, tpHolo, dt, 1.1f)
                tpPulso = min(1f, tpT / 0.3f)
                tpFlash = 0f
                shake = max(shake, 0.03f + 0.05f * k)
                if (tpT >= TP_SOBE + TP_VAZIO) {
                    // chega ao outro portal, ainda invisível; mesma pose, mesma direção
                    val dx = Casa.padDestinoX(tpDest); val dz = Casa.padDestinoZ(tpDest)
                    f.x = dx; f.z = dz
                    f.y = Arena.ground(dx, dz, Casa.BASE + 0.5f)
                    tpFase = 2; tpT = 0f; tpDest = 1 - tpDest; camSnap = true
                    tpHolo = -0.05f; tpHoloD = 0f; tpPulso = 1f
                    audio.whoosh(); shake = max(shake, 0.12f)
                }
                return true
            }
            else -> {
                tpT += dt
                val k = (tpT / TP_DESCE).coerceIn(0f, 1f)
                val e = k * k * (3f - 2f * k)
                f.y = Arena.ground(f.x, f.z, Casa.BASE + 0.5f); f.yaw = tpYaw0
                f.hold = true
                tpHolo = -0.05f + 1.3f * e                          // a linha sobe dos pés à cabeça: o corpo se forma de baixo para cima
                tpHoloD = 0f
                if (k < 1f) tpFagulhas(f, tpHolo, dt, 0.9f)
                tpFlash = 0f
                tpPulso = max(tpPulso - dt * 0.7f, 0f)
                if (tpT >= TP_DESCE) {
                    tpFim(); tpFase = 0; tpTrava = true
                    f.y = Arena.ground(f.x, f.z, Casa.BASE + 0.5f)
                    neutral(P, 0.3f)
                }
                return true
            }
        }
    }
    // ---- caiu no espaço: depois de um tempo caindo, alguém o pega e o leva voando de volta para a ilha mais perto ----
    private var rgFase = 0; private var rgT = 0f
    private var rgX0 = 0f; private var rgY0 = 0f; private var rgZ0 = 0f; private var rgX1 = 0f; private var rgZ1 = 0f; private var rgG = 0f
    private val RG_VOO = 3.2f; private val RG_POUSO = 0.9f; private val RG_ALTO = 1.7f
    private fun resgateTick(dt: Float): Boolean {
        val f = P.f
        if (sala == null || !Arena.naCasa || fly) { rgFase = 0; return false }
        when (rgFase) {
            0 -> {
                if (P.st != St.AIR || f.y > -9f || Arena.ground(f.x, f.z, f.y) > Casa.VAZIO + 1f) return false
                // ponto de pouso: a praça da ponte da ilha mais perto de onde ele caiu
                var melhor = Float.MAX_VALUE
                var i = 0
                while (i < CasaDados.RESGATE.size) {
                    val d = hypot(f.x - CasaDados.RESGATE[i], f.z - CasaDados.RESGATE[i + 1])
                    if (d < melhor) { melhor = d; rgX1 = CasaDados.RESGATE[i]; rgZ1 = CasaDados.RESGATE[i + 1] }
                    i += 2
                }
                rgG = Arena.ground(rgX1, rgZ1, Casa.BASE + 0.5f)
                rgX0 = f.x; rgY0 = f.y; rgZ0 = f.z; rgFase = 1; rgT = 0f
                svx = 0f; svz = 0f; P.spd = 0f
                playGs("GS_Jump_Loop_Fall", 0.3f, loop = true)
                tpFlash = 0.5f; audio.whoosh(); shake = max(shake, 0.2f)
                return true
            }
            1 -> {
                rgT += dt
                val k = (rgT / RG_VOO).coerceIn(0f, 1f); val e = k * k * (3f - 2f * k)
                val nx = rgX0 + (rgX1 - rgX0) * e; val nz = rgZ0 + (rgZ1 - rgZ0) * e
                if (k < 0.97f) f.yaw += M.angDiff(atan2(nx - f.x, nz - f.z), f.yaw) * min(1f, dt * 4f)
                f.x = nx; f.z = nz
                f.y = rgY0 + (rgG + RG_ALTO - rgY0) * e + sin(k * 3.14159f) * 2.5f
                tpFlash = max(0f, tpFlash - dt * 1.5f)
                tpFagulhas(f, 0.5f, dt, 0.4f)
                if (rgT >= RG_VOO) { rgFase = 2; rgT = 0f }
                return true
            }
            else -> {
                rgT += dt
                val k = (rgT / RG_POUSO).coerceIn(0f, 1f); val e = k * k * (3f - 2f * k)
                f.y = rgG + RG_ALTO * (1f - e)
                tpFagulhas(f, 0.1f, dt, 0.2f)
                if (rgT >= RG_POUSO) {
                    f.y = Arena.ground(f.x, f.z, Casa.BASE + 0.5f); rgFase = 0
                    P.st = St.LOCO; svx = 0f; svz = 0f; P.spd = 0f; airPhase = 0
                    neutral(P, 0.3f); camSnap = true; shake = max(shake, 0.1f)
                }
                return true
            }
        }
    }
    private fun padEnd() { padFly = false; padFlip = false; Casa.voo = false }

    private fun jump() {
        if (mode == 3 && P.st == St.AIR && tryAirDive()) return
        if (P.st != St.LOCO && P.st != St.CROUCH) return
        if (mode == 3 && tryWall()) return
        if (mode == 3 && tryFence()) return
        if (tryWindow()) return
        if (tryLadder()) return
        if (tryPit()) return
        if (mode == 3 && tryPoolDive()) return
        if (tryStilts()) return
        if (tryPlatform()) return
        if (tryTraversal()) return
        if (mode == 3 && tryHang()) return
        ledgeWant = 0f
        airKind = when { P.spd < 0.5f -> "Stand"; P.spd < 2.5f -> "Walk"; P.spd < 4.8f -> "Run"; else -> "Sprint" }
        airDir = "F"
        // com a mira travada o pulo segue a direção do analógico (trás e lados)
        if (lockTarget() != null && stickMag() > 0.3f) {
            val rel = M.angDiff(stickYaw(), P.f.yaw)
            airDir = if (abs(rel) < 0.8f) "F" else if (abs(rel) > 2.35f) "B" else if (rel > 0) "LL" else "RL"
        }
        // parado (ou acabando de empurrar o analógico) o pulo para trás/lados é o "pulo parado"
        if (airDir != "F" && (P.spd < 0.5f || t - moveSince < 0.35f)) {
            airKind = "Stand"
            val a = stickYaw(); svx = sin(a) * 1.8f; svz = cos(a) * 1.8f; P.spd = 1.8f
        }
        val ft = foot()
        // pulo na direção de uma caixa mais alta do outro lado de um vão: impulso suficiente para chegar nela
        val high = if (airDir == "F") higherAcross() else null
        if (high != null) {
            P.f.yaw = atan2(high.nx, high.nz)
            val need = M.clamp((high.dist - 0.35f) / 0.55f, 1.5f, 5.5f)
            val v = max(hypot(svx, svz), need); svx = sin(P.f.yaw) * v; svz = cos(P.f.yaw) * v; P.spd = v
        }
        // correndo em cima de uma caixa na direção de um vão: salto entre plataformas ou salto do penhasco
        val longKind = if (airDir == "F" && P.spd > 2.5f) gapAhead() else null
        val n = (if (longKind != null) firstOf("GS_Jump_F_Start_${longKind}_$ft") else null)
            ?: firstOf("GS_Jump_${airDir}_Start_${airKind}_$ft", "GS_Jump_${airDir}_Start_$ft") ?: return
        if (longKind != null) {
            val boost = max(hypot(svx, svz), if (longKind == "Cliff") 4.6f else 3.4f)
            svx = sin(P.f.yaw) * boost; svz = cos(P.f.yaw) * boost; P.spd = boost
        }
        val m = gs[n]!!
        P.set(St.AIR, t); airPhase = 0; idleFor = 0f
        takeoffT = if (m.takeoff > 0f) m.takeoff else 0.3f
        playGs(n, 0.08f, speed = 1.15f, at = max(0f, takeoffT - 0.1f))
        audio.whoosh()
    }

    /** há um vão (chão mais baixo) entre o jogador e a beirada? */
    private fun gapBefore(l: Ledge): Boolean {
        val f = P.f; var d = 0.2f
        while (d < l.dist - 0.1f) {
            val k = d / max(0.01f, l.dist)
            if (Arena.ground(M.lerp(f.x, l.ex, k), M.lerp(f.z, l.ez, k), f.y) < f.y - 0.4f) return true
            d += 0.2f
        }
        return false
    }
    private fun higherAcross(): Ledge? {
        val f = P.f
        if (f.y < 0.5f) return null
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        return Arena.ledge(f.x, f.y, f.z, sin(a), cos(a), 3.2f, 0.5f, 1.7f)?.takeIf { gapBefore(it) }
    }

    /** no ar, perto de uma beirada um pouco acima: agarra e sobe */
    private fun tryAirClimb(reach: Float = 1.0f, minRise: Float = 0.3f, maxRise: Float = 1.7f, pre: (() -> Unit)? = null): Boolean {
        val f = P.f
        val l = Arena.ledge(f.x, f.y, f.z, sin(f.yaw), cos(f.yaw), reach, minRise, maxRise) ?: return false
        if (l.box.h < 1.5f || l.depth < 0.7f) return false
        val list = gs.keys.filter { it.startsWith("GS_Traversal_Climb_Start_2_5_stand") }.sorted()
        if (list.isEmpty()) return false
        val n = list[rnd.nextInt(list.size)]
        val tr = db?.tracks?.get(n) ?: return false
        pre?.invoke()
        // entra na animação no quadro em que o corpo está na mesma altura
        val base = l.box.h - CLIMB_H
        val want = M.clamp(f.y - base, 0.7f, 1.6f)
        var at = 0f
        for (i in 0 until tr.n) if (tr.data[i * 4 + 1] >= want) { at = i / 30f; break }
        startTraversal(l, n, base, 0f, at)
        return true
    }
    private val CLIMB_H = 2.14f

    /** olha o chão à frente: "Across" se há um vão com plataforma do outro lado, "Cliff" se é uma queda alta */
    private fun gapAhead(): String? {
        val f = P.f
        if (f.y < 0.5f) return null
        var gap = -1f; var d = 0.3f
        while (d < 5f) {
            val g = Arena.ground(f.x + sin(f.yaw) * d, f.z + cos(f.yaw) * d, f.y)
            if (gap < 0f) { if (g < f.y - 0.4f) { if (d > 2f) return null; gap = d } }
            else if (g > f.y - 0.35f) return "Across"
            d += 0.25f
        }
        return if (gap >= 0f && f.y > 1.5f) "Cliff" else null
    }

    private fun startFall() {
        airKind = if (P.spd < 2.5f) "Walk" else "Run"; airDir = "F"
        val n = "GS_Jump_F_Off_${airKind}_${foot()}"
        P.set(St.AIR, t); airPhase = 1; vy = 0f; peakY = P.f.y
        if (gs.containsKey(n)) playGs(n, 0.12f, at = 0.62f) else playGs("GS_Jump_Loop_Fall", 0.2f, loop = true)
    }

    // ---------- voo de herói (pack Superhero Flight) ----------
    // fases: decolando, voando, mergulhando para pousar, pousando
    private val V_SOBE = 0; private val V_VOA = 1; private val V_MERGULHO = 2; private val V_POUSO = 3
    private var vooFase = 0; private var vooT = 0f; private var vooEstilo = 4   // A..E (começa no estilo Superman)
    private var vooRapido = false; private var vooVert = 0f; private var vooClip = ""; private var vooPitch = 0f
    private var vooEsqT = 0f; private var vooEsqDir = 'L'; private var vooEsqLado = false; private var vooRastro = 0f
    private var vooY0 = 0f; private var vooG = 0f; private var vooAlto = 0f; private var vooFov = 0f
    /** 0..1: quanto o voo está em alta velocidade (a câmera abre) */
    val vooAberto get() = vooFov / 16f
    private val V_DECOLA = 0.95f; private val V_ESQ = 1.15f
    private val VOO_NOMES = arrayOf("HERÓI", "LIVRE", "SERENO", "BRAÇOS CRUZADOS", "SUPERMAN")

    private fun vooNome(k: String) = "VF_" + "ABCDE"[vooEstilo] + "_" + k
    private fun vooPlay(k: String, fade: Float, loop: Boolean = true, speed: Float = 1f, at: Float = 0f) {
        val n = vooNome(k)
        if (vooClip == n && P.f.name == n) return
        vooClip = n; used.add(n); P.f.playInPlace(n, null, fade, loop, speed, at)
    }

    /** botão VOAR: decola ou pousa. No alto ele mergulha e faz o pouso de herói. */
    private fun toggleFly() {
        val f = P.f
        if (fly && (vooFase == V_SOBE || vooFase == V_VOA)) { vooDescer(); return }
        if (P.st == St.SWIM) return
        val noChao = (!fly && P.st != St.AIR) || (fly && vooFase == V_POUSO)
        fly = true; padEnd()
        P.set(St.AIR, t); airPhase = 1; vy = 0f; peakY = f.y; vooVy = 0f
        f.gripW = 0f; f.handW = 0f; f.pinW = 0f; f.bodyW = 0f; f.tilt = 0f
        vooRapido = false; vooVert = 0f; vooEsqT = 0f; vooClip = ""; vooT = 0f
        if (noChao && f.has(vooNome("hstart"))) { vooFase = V_SOBE; vooPlay("hstart", 0.18f, false, 1.35f) }
        else { vooFase = V_VOA; vooPlay("idle", 0.3f) }
        audio.whoosh()
        say("VOO ATIVADO", Color.rgb(45, 226, 255))
    }

    private fun vooDescer() {
        val f = P.f
        say("VOO DESATIVADO", Color.rgb(45, 226, 255))
        val g = Arena.ground(f.x, f.z, f.y)
        val agua = Arena.poolAt(f.x, f.z) != null
        // sobre o vazio ou a água vale a queda normal (nado e resgate cuidam do resto)
        if (agua || (Arena.naCasa && g <= Casa.VAZIO + 1f)) { pararVoo(); startFall(); return }
        // já perto do chão: cai na pose de herói sem teleportar até ele
        if (f.y - g < 1.6f) { vooAlto = f.y - g; vooRapido = false; vooEsqT = 0f; vooClip = ""; vooPlay("land", 0.12f, false, 1.2f); vooImpacto(g); return }
        vooFase = V_MERGULHO; vooT = 0f; vooVy = min(vooVy, -5f); vooRapido = false; vooEsqT = 0f; vooAlto = f.y - g
        vooClip = ""; vooPlay("land", 0.28f, false, 0f)
    }

    /** pousa suave: volta direto para o chão */
    private fun vooSair() {
        val f = P.f
        val g = Arena.ground(f.x, f.z, f.y + 0.3f)
        pararVoo()
        if (f.y > g + 0.6f) { startFall(); return }
        f.y = g; P.st = St.LOCO; P.stT = t; svx = 0f; svz = 0f; P.spd = 0f; airPhase = 0; mmT = 0f
        playGs("GS_Stand_Idle_Loop", 0.35f, loop = true)
    }

    private fun vooImpacto(g: Float) {
        val f = P.f
        vooFase = V_POUSO; vooT = 0f; vooY0 = f.y; vooG = g; vooVy = 0f
        P.f.speed = 1.2f
    }

    /** esquiva no ar (giro em parafuso): o analógico escolhe o lado; PULAR/AGACHAR, por cima ou por baixo */
    private fun vooEsquiva() {
        if (vooFase != V_VOA || vooEsqT > 0f) return
        val rel = if (stickMag() > 0.3f) M.angDiff(stickYaw(), P.f.yaw) else 0f
        vooEsqDir = when {
            input.held[Btn.PULAR.ordinal] -> 'U'
            input.held[Btn.AGACHAR.ordinal] -> 'D'
            rel > 0.25f -> 'L'
            rel < -0.25f -> 'R'
            else -> { vooEsqLado = !vooEsqLado; if (vooEsqLado) 'L' else 'R' }
        }
        vooEsqT = V_ESQ; vooClip = ""; vooPlay("dodge$vooEsqDir", 0.14f, false, 1.6f)
        audio.whoosh()
    }

    private fun vooProximoEstilo() {
        vooEstilo = (vooEstilo + 1) % 5; vooClip = ""
        say("ESTILO: " + VOO_NOMES[vooEstilo], Color.rgb(255, 210, 61))
    }

    /**
     * Voo (atravessa paredes, sem gravidade). Analógico de leve: paira e desliza; no máximo: voo rápido.
     * PULAR sobe (parado e segurando, dispara para cima). AGACHAR desce manso e pousa; só desce rápido em alta velocidade.
     */
    private fun vooTick(dt: Float, moving: Boolean, moveYaw: Float, m: Float) {
        val a = P; val f = a.f
        if (a.st != St.AIR) { a.set(St.AIR, t); airPhase = 1 }
        vooT += dt
        val vivo = vooFase == V_SOBE || vooFase == V_VOA
        val mv = moving && vivo
        val up = vivo && input.held[Btn.PULAR.ordinal]
        val dn = vivo && input.held[Btn.AGACHAR.ordinal]
        if (!mv) vooRapido = false else if (m > 0.86f) vooRapido = true else if (m < 0.7f) vooRapido = false
        vooVert = if (!mv && up && !dn) vooVert + dt else 0f
        val foguete = vooVert > 0.45f   // disparo na vertical só para CIMA
        // DESCER só despenca se você já vinha em alta velocidade; parado ou devagar, desce manso
        val mergulhoRapido = dn && !up && (vooRapido || a.spd > 13f)
        val virar = if (mv) M.angDiff(moveYaw, f.yaw) else 0f
        if (mv) f.yaw += virar * min(1f, dt * (if (vooRapido) 4.5f else 7f))

        // velocidade no plano
        var target = 0f
        if (mv) target = if (vooRapido) 21f else 9f * min(1f, m / 0.8f)
        if (vooFase == V_SOBE && vooT < 0.2f) target = 0f
        val dir = if (vooRapido) f.yaw else moveYaw
        val e = exp(-(if (vooRapido) 2.6f else if (mv) 5f else 3.2f) * dt)
        svx = sin(dir) * target + (svx - sin(dir) * target) * e; svz = cos(dir) * target + (svz - cos(dir) * target) * e
        var esqX = 0f; var esqZ = 0f; var esqY = 0f
        if (vooEsqT > 0f) {
            val k = sin(((V_ESQ - vooEsqT) / V_ESQ).coerceIn(0f, 1f) * PI.toFloat())
            when (vooEsqDir) {
                'L' -> { esqX = cos(f.yaw) * 9f * k; esqZ = -sin(f.yaw) * 9f * k }
                'R' -> { esqX = -cos(f.yaw) * 9f * k; esqZ = sin(f.yaw) * 9f * k }
                'U' -> esqY = 6f * k
                else -> esqY = -6f * k
            }
            vooEsqT -= dt
            if (vooEsqT <= 0f) vooClip = ""
        }
        f.x += (svx + esqX) * dt; f.z += (svz + esqZ) * dt
        a.spd = hypot(svx, svz)

        // altura
        when (vooFase) {
            V_SOBE -> vooVy = M.lerp(vooVy, if (vooT > 0.22f && vooT < 0.75f) 4.2f else 0f, min(1f, dt * 9f))
            V_VOA -> {
                val alvo = when {
                    up && !dn -> if (foguete) 17f else 9f
                    mergulhoRapido -> -16f
                    dn && !up -> {
                        // desce a no máximo 5 m/s e vai freando perto do chão, para encostar de leve
                        val piso = Arena.ground(f.x, f.z, f.y)
                        val solido = !(Arena.naCasa && piso <= Casa.VAZIO + 1f) && Arena.poolAt(f.x, f.z) == null
                        if (solido) -min(5f, 1.1f + max(0f, f.y - piso) * 1.6f) else -5f
                    }
                    else -> 0f
                }
                vooVy = M.lerp(vooVy, alvo, min(1f, dt * (if (foguete) 3f else if (alvo < 0f) 3.5f else 6f)))
            }
            V_MERGULHO -> vooVy = max(-34f, vooVy - 42f * dt)
        }
        if (vooFase != V_POUSO) f.y = M.clamp(f.y + (vooVy + esqY) * dt, -2f, 80f)
        peakY = max(peakY, f.y)

        val g = Arena.ground(f.x, f.z, f.y - min(0f, vooVy) * dt * 2f)
        val temChao = !(Arena.naCasa && g <= Casa.VAZIO + 1f) && Arena.poolAt(f.x, f.z) == null
        var pitch = 0f
        when (vooFase) {
            V_SOBE -> if (vooT > V_DECOLA || (vooT > 0.45f && (vooRapido || up))) { vooFase = V_VOA; vooClip = "" }
            V_VOA -> {
                // desceu até o chão: pousa (forte vira pouso de herói)
                val folga = if (vooVy < -7f) 0.35f - vooVy * 0.04f else 0.08f - vooVy * 0.02f
                if (dn && vooVy < -0.3f && temChao && f.y - g < folga) {
                    if (vooVy < -11f) { vooAlto = 6f; vooClip = ""; vooPlay("land", 0.1f, false, 1.2f); vooImpacto(g) } else { f.y = g; vooSair() }
                    return
                }
                if (vooRapido) pitch = M.clamp(atan2(vooVy, max(a.spd, 6f)), -0.95f, 0.95f)
                if (vooEsqT <= 0f) {
                    val atual = vooClip.substringAfterLast('_')
                    when {
                        foguete -> vooPlay("fastU", 0.4f)
                        vooRapido -> {
                            val rapido = atual.startsWith("fast") && atual != "fastU" && atual != "fastD" || atual == "fstart"
                            if (!rapido) vooPlay("fstart", 0.18f, false, 1.5f)
                            else if (atual != "fstart" || f.remaining < 0.12f) {
                                // inclina para dentro da curva, com folga para não ficar trocando
                                val lim = if (atual == "fastL" || atual == "fastR") 0.14f else 0.32f
                                vooPlay(if (virar > lim) "fastL" else if (virar < -lim) "fastR" else "fast", if (atual == "fstart") 0.2f else 0.35f)
                            }
                        }
                        mv && a.spd > 2.5f && m > 0.35f -> vooPlay("fwd", 0.4f)
                        mv -> vooPlay("hover", 0.4f)
                        up && !dn -> vooPlay("up", 0.3f)
                        dn && !up -> vooPlay("down", 0.3f)
                        else -> vooPlay("idle", 0.45f)
                    }
                }
            }
            V_MERGULHO -> {
                if (!temChao) { pararVoo(); startFall(); return }
                if (f.y - g <= max(0.5f, -vooVy * 0.05f)) vooImpacto(g)
                else if (vooT > 6f) { pararVoo(); startFall(); return }
            }
            V_POUSO -> {
                val antes = f.y
                f.y = M.lerp(vooY0, vooG, min(1f, vooT / 0.14f))
                if (antes > vooG + 0.001f && f.y <= vooG + 0.001f) {
                    // batida no chão: tremor e poeira em anel
                    shake = max(shake, if (vooAlto > 5f) 1.4f else 0.6f); audio.block()
                    repeat(if (vooAlto > 5f) 36 else 16) { i ->
                        val an = i * 0.618f * 6.283f; val v = 2.2f + (i % 5) * 0.7f
                        emitPart(f.x, f.y + 0.06f, f.z, cos(an) * v, 0.5f + (i % 3) * 0.4f, sin(an) * v, 0.55f, 0.6f, 0.75f, 0.7f, 0.62f, 0.07f)
                    }
                }
                // depois do impacto dá para sair andando sem esperar o clipe inteiro
                if ((f.done && vooT > 0.3f) || (vooT > 0.75f && moving)) { pararVoo(); vooSair(); return }
                svx *= exp(-9f * dt); svz *= exp(-9f * dt)
            }
        }
        vooPitch += (pitch - vooPitch) * min(1f, dt * 6f)
        f.flip = if (vooEsqT > 0f) 0f else vooPitch
        // rastro de vento na alta velocidade
        if ((vooRapido && a.spd > 13f) || (foguete && abs(vooVy) > 11f) || vooFase == V_MERGULHO) {
            vooRastro -= dt
            if (vooRastro <= 0f) {
                vooRastro = 0.022f
                val ox = (rnd.nextFloat() - 0.5f) * 1.3f; val oy = 0.6f + rnd.nextFloat()
                emitPart(f.x + cos(f.yaw) * ox - sin(f.yaw) * 0.4f, f.y + oy, f.z - sin(f.yaw) * ox - cos(f.yaw) * 0.4f,
                    svx * 0.15f, vooVy * 0.15f, svz * 0.15f, 0.3f, 0.35f, 0.75f, 0.92f, 1f, 0.028f, 0f)
            }
        }
    }

    /** pulo lunar: só do lado de fora da casa e do térreo; dentro e perto dela o pulo é o normal */
    private var moonJ = false
    private fun moonNow() = Arena.naCasa && ((P.f.y < Casa.UP - 1f && !Casa.pertoDaCasa(P.f.x, P.f.z) && !Casa.pertoDaBiblioteca(P.f.x, P.f.y, P.f.z)) || Casa.naSacada(P.f.x, P.f.y, P.f.z))
    private fun airTick(dt: Float, moving: Boolean, moveYaw: Float, m: Float) {
        val a = P; val f = a.f
        if (f.gripW > 0f) f.gripW = max(0f, f.gripW - dt * 7f)   // mãos largando a barra
        if (airPhase < 2) {
            if (moving && airDir == "F" && !padFly) {
                f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 4f)
                val want = max(hypot(svx, svz), (if (if (airPhase == 0) moonNow() else moonJ) 3.8f else 2.6f) * m)
                svx = M.lerp(svx, sin(moveYaw) * want, min(1f, dt * 3f)); svz = M.lerp(svz, cos(moveYaw) * want, min(1f, dt * 3f))
            }
            val ox = f.x; val oz = f.z
            f.x += svx * dt; f.z += svz * dt; a.spd = hypot(svx, svz)
            // pulo lunar de fora: a casa é sólida, não dá para entrar nela voando (quica na parede em vez de teleportar)
            if (airPhase == 1 && moonJ && Casa.lunar && Casa.dentro(f.x, f.z)) {
                if (!Casa.dentro(ox, f.z)) { f.x = ox; svx = 0f } else if (!Casa.dentro(f.x, oz)) { f.z = oz; svz = 0f } else { f.x = ox; f.z = oz; svx = 0f; svz = 0f }
            }
        }
        if (airPhase == 0) {
            if (f.time < takeoffT) return
            airPhase = 1; moonJ = moonNow(); vy = if (moonJ) 5.6f else 4.15f; peakY = f.y
            Casa.lunar = moonJ && f.y < Casa.UP - 1f; Casa.saida = moonJ && f.y >= Casa.UP - 1f
        }
        if (airPhase == 1) {
            if (moonJ && !Casa.lunar && Casa.dentro(f.x, f.z)) { moonJ = false; if (vy > 0f) vy = 0f }   // entrou no vão da casa: gravidade normal
            vy -= (if (moonJ) 3.6f else 9f) * dt; f.y += vy * dt; peakY = max(peakY, f.y)
            if (!padFly && vy < 0.5f && tryCatch()) return
            if (!padFly && vy < 1.2f && airDir == "F" && tryAirClimb()) return
            val g = Arena.ground(f.x, f.z, f.y - min(0f, vy) * dt)
            if (vy <= 0f && f.y <= g) { if (padFly) { svx *= 0.35f; svz *= 0.35f }; land(g); return }
            if (padFly && padFlip && f.name == BF_FLIP) { if (f.time * 30f >= 25f) playGs(BF_FALL, 0.3f, loop = true) }
            else if (f.name.startsWith(W_FALL)) { if (f.done) playGs(W_FALL + "Loop", 0.1f, loop = true) }
            else if (f.name != "GS_Jump_Loop_Fall" && f.name != BF_FALL && (f.done || vy < -4.5f)) playGs("GS_Jump_Loop_Fall", 0.25f, loop = true)
            return
        }
        // no chão, terminando a aterrissagem
        if (landRoot) moveByRoot(1f) else { f.x += svx * dt; f.z += svz * dt }
        f.y = Arena.ground(f.x, f.z, f.y)
        if (t - landT < landLen) return
        if (!moving) { svx = 0f; svz = 0f; a.spd = 0f }
        a.st = St.LOCO; mmT = 0f; hold = if (!moving) 0.6f else 0f
    }

    private val BIG_FALL = 3.4f   // de mais alto que isso ele amortece rolando
    private var bfTop = 0f

    private fun land(g: Float) {
        val f = P.f
        padEnd()
        val fall = peakY - g
        f.y = g
        val bars = t - barFreeT < 1.8f && barFreeT > 0f   // saindo da barra a queda é amortecida e segue correndo
        val spd = hypot(svx, svz)
        val ft = if (leftFoot) "Lfoot" else "Rfoot"
        val moon = moonJ      // gravidade baixa (só fora da casa): pouso leve, nunca rolando
        moonJ = false; Casa.lunar = false; Casa.saida = false
        val roll = !moon && airDir == "F" && ((spd > 2.5f && (input.held[Btn.AGACHAR.ordinal] || fall > 2.6f)) || fall > BIG_FALL)
        val heavy = !moon && fall > 1.5f && !(bars && fall < 2.6f)
        val stumble = heavy && !roll && airDir == "F" && spd > 3f && rnd.nextFloat() < 0.35f
        val w = if (heavy) "Heavy" else "Light"
        val kind = if (airKind == "Sprint" && airDir != "F") "Run" else airKind
        val n = when {
            roll -> "GS_Jump_F_Land_Roll_$ft"
            stumble -> "GS_Jump_F_Land_Stumble_$ft"
            else -> firstOf("GS_Jump_${airDir}_Land_${kind}_${w}_$ft", "GS_Jump_${airDir}_Land_${kind}_$w", "GS_Jump_${airDir}_Land_Stand_${w}_$ft") ?: "GS_Jump_F_Land_Stand_Light_$ft"
        }
        val lm = gs[n]
        playGs(n, 0.08f, speed = if (roll) 1.35f else 1.15f, at = max(0f, (lm?.land ?: 0.5f) - 0.03f))
        airPhase = 2; landT = t; landRoot = roll || stumble
        landLen = if (roll) 0.65f else if (stumble) 0.75f else if (heavy) 0.45f else if (spd > 0.5f) 0.16f else 0.4f
        if (heavy && !landRoot) { svx *= 0.55f; svz *= 0.55f; shake = max(shake, 0.5f) }
        P.spd = hypot(svx, svz)
    }

    /** move o personagem exatamente como o root da animação atual andou neste quadro */
    private var rootPrev = 0f
    private fun moveByRoot(k: Float) {
        val f = P.f; val tr = f.track ?: return
        if (rootPrev > f.time || f.time - rootPrev > 0.25f) rootPrev = f.time - 0.016f * f.speed
        tr.at(rootPrev, trk0); tr.at(f.time, trk)
        val dx = trk[0] - trk0[0]; val dz = trk[2] - trk0[2]
        val c = cos(trk[3]); val s = sin(trk[3])
        val lx = c * dx - s * dz; val lz = s * dx + c * dz
        f.x += (cos(f.yaw) * lx + sin(f.yaw) * lz) * k; f.z += (-sin(f.yaw) * lx + cos(f.yaw) * lz) * k
        rootPrev = f.time
    }

    // ---------- parkour ----------
    private var ledge: Ledge? = null; private var travBase = 0f; private var travEnd = 0f; private var travT0 = 0f; private var travRef = 0f; private var travBlend = 0.25f; private var travHang = false
    private var travOX = 0f; private var travOZ = 0f; private var travOY = 0f; private var travOYaw = 0f; private var travRun = false; private var travOver = false

    private fun clipsLike(prefix: String, gait: String) = gs.keys.filter { it.startsWith(prefix) && it.contains("_${gait}") }.sorted()

    private fun tryTraversal(): Boolean {
        val f = P.f
        val yawDir = if (stickMag() > 0.3f) stickYaw() else f.yaw
        val gait = when { P.spd < 0.6f -> "stand"; P.spd < 2.5f -> "walk"; else -> "run" }
        val reach = when (gait) { "stand" -> 1.1f; "walk" -> 1.7f; else -> 2.9f }
        val l = Arena.ledge(f.x, f.y, f.z, sin(yawDir), cos(yawDir), reach, 0.5f, 2.35f) ?: return false
        val rise = l.box.h - f.y
        // com um vão no meio não dá para ir "andando": pula e agarra no ar
        if (gapBefore(l)) return false
        val type = when {
            rise > 1.15f -> return false   // da altura dele para cima nunca sobe sozinho: pendura (parede baixa, uma ou duas pisadas)
            l.depth < 0.7f -> { vaultTurn = !vaultTurn; if (vaultTurn) "Vault_1_0" else "Hurdle_1_0" }
            else -> "Mantle_1_0"
        }
        // colado num obstáculo baixo não há espaço para a passada: usa o clipe mais curto, com a mão apoiando
        val use = if (rise <= 1.15f && l.dist < 0.75f) "stand" else gait
        var list = clipsLike("GS_Traversal_${type}_", use)
        if (list.isEmpty()) list = clipsLike("GS_Traversal_Hurdle_1_0_", use)
        // essa variação da escalada enfia a perna na parede (medido): na pista fica de fora
        if (mode == 3) list = list.filterNot { it == "GS_Traversal_Climb_Start_2_5_run_F_Rfoot" }.ifEmpty { list }
        if (list.isEmpty()) return false
        startTraversal(l, list[rnd.nextInt(list.size)], f.y, 0f)
        if (gait == "run") travRun = true   // quem vinha correndo continua correndo na saída
        return true
    }

    /** agarrar uma beirada no ar */
    private fun tryCatch(): Boolean {
        val f = P.f
        val l = Arena.ledge(f.x, f.y, f.z, sin(f.yaw), cos(f.yaw), 1.1f, -1.0f, 0.35f) ?: return false
        if (l.box.h < 0.5f || peakY - l.box.h < 0.45f || f.y - l.box.h > 0.55f) return false
        val type = when { l.box.h > 1.5f -> "Cliff"; l.depth < 0.7f -> if (rnd.nextBoolean()) "Hurdle" else "Vault"; else -> "Mantle" }
        // devagar, vale tanto a pegada de caminhada quanto a parada
        val gait = if (P.spd >= 2.5f) "run" else if (P.spd < 0.6f || rnd.nextBoolean()) "stand" else "walk"
        val all = gs.keys.filter { it.startsWith("GS_Traversal_Catch_${type}_") }.sorted()
        val list = all.filter { it.endsWith("_$gait") }.ifEmpty { all }
        if (list.isEmpty()) return false
        // nos clipes de mureta o topo do obstáculo fica 0,86 acima do chão da animação
        val over = type == "Hurdle" || type == "Vault"
        startTraversal(l, list[rnd.nextInt(list.size)], l.box.h, if (over) CATCH_H + Arena.LOW else CATCH_H)
        return true
    }
    private val CATCH_H = 2.57f

    /** base = altura do chão da animação no mundo; ref = altura do clipe que corresponde a ela */
    private fun startTraversal(l: Ledge, n: String, base: Float, ref: Float, from: Float = -1f) {
        val info = gs[n] ?: return
        val tr = db?.tracks?.get(n) ?: return
        val f = P.f
        val catching = ref > 0f
        // escolhe o quadro em que a animação está à mesma distância (e altura) da beirada
        var at = 0f
        if (from >= 0f) at = from
        else if (!catching) {
            for (i in 0 until tr.n) if (tr.data[i * 4 + 2] - info.edge >= -l.dist) { at = i / 30f; break }
            // obstáculo baixo: nunca pula o apoio da mão (senão o corpo só desliza para cima)
            if (l.box.h - f.y <= 1.15f) {
                var lift = 0
                while (lift < tr.n - 1 && tr.data[lift * 4 + 1] < 0.08f) lift++
                var back = 0
                while (back < tr.n - 1 && tr.data[back * 4 + 2] - info.edge < -l.dist - 0.55f) back++
                at = min(at, max(back, lift - 8) / 30f)
            }
        } else {
            var bc = 1e9f
            for (i in 0 until tr.n) {
                val rz = tr.data[i * 4 + 2] - info.edge; if (rz > 0f) break
                val c = abs(rz + l.dist) + abs((tr.data[i * 4 + 1] - ref) - (f.y - base))
                if (c < bc) { bc = c; at = i / 30f }
            }
        }
        // fim: já passou o obstáculo e voltou a ficar estável
        var top = 0f; var iTop = 0
        for (i in 0 until tr.n) if (tr.data[i * 4 + 1] > top) { top = tr.data[i * 4 + 1]; iTop = i }
        val last = tr.data[(tr.n - 1) * 4 + 1]; val lastZ = tr.data[(tr.n - 1) * 4 + 2] - info.edge
        var end = (tr.n - 1) / 30f
        val over = n.contains("Vault") || n.contains("Hurdle")
        // altura (no clipe) do chão depois do obstáculo
        val floorY = if (catching) ref - l.box.h else 0f
        for (i in max((at * 30).toInt() + 6, if (catching) 0 else iTop) until tr.n) {
            val ry = tr.data[i * 4 + 1]; val rz = tr.data[i * 4 + 2] - info.edge
            val done = if (over) ry <= floorY + 0.04f && rz >= l.depth + 0.3f
                else if (catching) abs(ry - ref) < 0.04f && rz >= min(lastZ, 0.4f) - 0.02f
                else ry >= last - 0.02f && rz >= min(lastZ, 0.45f) - 0.02f
            if (done) { end = i / 30f; break }
        }
        P.set(St.TRAV, t); P.move = null; P.f.vx = 0f; P.f.vz = 0f; idleFor = 0f; queued.clear()
        travOver = over; ledge = l; travBase = base; travRef = ref; travEnd = min((tr.n - 1) / 30f, end + 0.1f); travRun = n.contains("run")
        tr.at(at, trk)
        val yaw = atan2(l.nx, l.nz)
        val rz = trk[2] - info.edge
        // quem está colado recua um pouco enquanto a mão procura o apoio
        travBlend = if (!catching && from < 0f && -rz > l.dist + 0.15f) 0.35f else 0.25f
        travHang = false
        travT0 = t; travOX = f.x - (l.ex + l.nx * rz); travOZ = f.z - (l.ez + l.nz * rz)
        travOY = f.y - travY(trk[1]); travOYaw = M.angDiff(f.yaw, yaw)
        playGs(n, 0.15f, speed = 1.2f, at = at)
        P.invulnFrom = t; P.invulnTo = t + (travEnd - at) / 1.2f + 0.2f
        audio.whoosh()
    }
    private fun travY(ry: Float) = max(if (travRef > 0f) 0f else travBase, travBase + ry - travRef)

    private fun travTick(moving: Boolean, dt: Float) {
        if (fx != null) { fxTick(moving, dt); return }
        if (pl.isNotEmpty()) { plTick(moving); return }
        if (wn.isNotEmpty()) { winTick(moving); return }
        if (glOn) { glideTick(moving, dt); return }
        if (holeOn > 0) { pitTick(moving); return }
        if (skOn > 0) { stiltTick(); return }
        if (ldOn > 0) { ladderTick(dt); return }
        val f = P.f; val l = ledge; val info = gs[f.name]; val tr = f.track
        if (f.gripW > 0f && !travHang) f.gripW = max(0f, f.gripW - 0.045f)   // mãos empurrando a quina enquanto o corpo sobe
        if (l == null || info == null || tr == null) { P.st = St.LOCO; return }
        tr.at(f.time, trk)
        // algumas escaladas terminam bem na quina: dá um passo a mais para dentro
        val endZ = tr.data[(tr.n - 1) * 4 + 2] - info.edge
        val nudge = if (f.name.contains("Climb")) max(0f, 0.3f - endZ) * M.smooth(M.clamp(1f - (travEnd - f.time) / 0.4f, 0f, 1f)) else 0f
        val k = 1f - M.smooth(M.clamp((t - travT0) / travBlend, 0f, 1f))
        // subindo a partir da beirada, o corpo fica um pouco afastado da parede até passar dela
        val out = if (travHang) 0.14f * (1f - M.smooth(M.clamp((trk[1] - 1.2f) / 0.8f, 0f, 1f))) * (1f - k) else 0f
        val rz = trk[2] - info.edge + nudge - out
        f.x = l.ex + l.nx * rz + travOX * k; f.z = l.ez + l.nz * rz + travOZ * k
        f.y = travY(trk[1]) + travOY * k
        f.yaw = atan2(l.nx, l.nz) + travOYaw * k
        // vindo da beirada, as mãos ficam apoiadas na quina até o corpo passar por cima dela
        if (travHang && f.gripW > 0f) f.gripW = min(f.gripW, 1f - M.smooth(M.clamp((f.y - (l.box.h - 0.65f)) / 0.5f, 0f, 1f)))
        if (f.time >= travEnd || f.done) {
            val sp = if (!moving) 0f else if (travRun) 3.8f else 1.7f
            svx = l.nx * sp; svz = l.nz * sp; P.spd = sp
            P.st = St.LOCO; mmT = 0f; hold = if (!moving) 0.7f else 0f
            val g = Arena.ground(f.x, f.z, f.y)
            if (abs(f.y - g) < 0.3f) f.y = g
        }
    }

    /** saindo de um movimento já correndo: emenda direto no ciclo da corrida */
    /** até quando a corrida ainda está retomando o embalo depois de um movimento */
    private var easeUntil = 0f
    private fun resumeRun(runFrame: Float, fade: Float) {
        val loop = "GS_Run_Loop_F"
        if (db?.tracks?.containsKey(loop) != true) return
        // entra na corrida média, na passada que combina, enquanto a captura antiga segue andando; depois cresce até o pique
        P.f.liveNext = true
        playGs(loop, fade, loop = true, at = runFrame / 30f)
        easeUntil = t + 1.1f
        P.locoClip = loop; mmSince = 0f; mmT = fade; steadyT = 1f; steadyYaw = stickYaw(); steadySpd = 5.9f
        lastVX = sin(steadyYaw) * steadySpd; lastVZ = cos(steadyYaw) * steadySpd
    }

    // ---------- cercas ----------
    /*
     * Cada captura sabe onde está a cerca dela ([at], em metros desde o começo). O salto começa no quadro
     * que combina com a distância até a cerca de verdade; apertando cedo, o comando espera a passada certa.
     * [maxFrom]: último quadro em que ainda dá para entrar; [out]: quadro em que já voltou a correr.
     */
    private class Fx(val clip: String, val at: Float, val maxFrom: Int, val land: Int, val out: Int, val rate: Float, val runFrame: Float)
    private val FX_LOW = listOf(Fx("T_Fence_91cm_JumpOver_FromRunToRun", 2.56f, 14, 34, 40, 1.22f, 7f), Fx("T_Fence_91cm_SitSpin_fromRunToRun", 2.75f, 14, 38, 44, 1.2f, 6f), Fx("T_Fence_91cm_CatJump", 4.85f, 14, 44, 46, 1.12f, 5f))
    private val FX_STAND = Fx("T_Fence_91cm_JumpOver", 1.45f, 12, 40, 52, 1.15f, 2f)
    private val FX_DROP = Fx("T_Fence_91cm_JumpOver_to_Wall_Climb_HangingIdle", 2.65f, 14, 999, 999, 1.55f, 7f)
    private var fxN: Fence? = null
    private val FX_MID = Fx("T_Fence_130cm_JumpOver_FromRunToRun", 2.65f, 12, 34, 40, 1.2f, 6f)
    private val FX_TALL = Fx("T_Fence_345cm_ClimbOver_SitSpin", 2.75f, 12, 62, 74, 1.12f, 2f)
    /** barra alta e vazada: o mesmo salto com uma mão, passando mais alto */
    private val FX_BAR = Fx("T_Fence_130cm_JumpOver_FromRunToRun", 2.7f, 12, 34, 40, 1.15f, 6f)
    private var fxH = 0f; private var fxEx = 0f; private var fxPrevZ = 0f; private var fxV = 0f
    private var fx: Fx? = null; private var fxTurn = 0; private var fxWant = 0f
    private var fxX = 0f; private var fxZ = 0f; private var fxY = 0f; private var fxDir = 1f
    private var fxOX = 0f; private var fxOZ = 0f; private var fxOYaw = 0f; private var fxT0 = 0f

    private fun tryFence(): Boolean {
        val f = P.f
        if (P.st != St.LOCO) return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        if (abs(cos(a)) < 0.8f) return false
        val s = if (cos(a) > 0f) 1f else -1f
        // barra funda correndo: apertando cedo, espera chegar na distância de subir nela
        if (P.spd >= 3.0f && stickMag() > 0.3f && f.y < 0.3f) {
            for (it in Arena.boxes) if (it.deck && it.z1 - it.z0 >= 1f && f.x > it.x0 + 0.3f && f.x < it.x1 - 0.3f) {
                val dd = if (s > 0f) it.z0 - f.z else f.z - it.z1
                if (dd in 2.7f..4.6f) { fxWant = t + 0.5f; return true }
                if (dd in 0.9f..2.7f && fxWant > t) { fxWant = 0f; return tryTraversal() }
            }
        }
        val n = course.fences.filter { abs(f.x - it.x) < it.half - 0.35f && (it.z - f.z) * s > 0.35f && (it.z - f.z) * s < 4.6f && f.y - it.y0 < 0.3f && f.y - it.y0 > -0.6f }
            .minByOrNull { (it.z - f.z) * s } ?: return false
        val d = (n.z - f.z) * s
        val run = P.spd >= 3.0f
        var move = when {
            n.drop -> if (run && f.has(FX_DROP.clip)) FX_DROP else return false
            !run -> if (n.h < 1f && d < 1.9f) FX_STAND else return false
            n.bar -> FX_BAR
            n.h < 1f -> FX_LOW[fxTurn % FX_LOW.size]
            n.h < 2f -> FX_MID
            else -> FX_TALL
        }
        // o salto de mãos precisa de mais distância: em cima da hora entra o pulo com apoio de uma mão
        if (move.clip.contains("CatJump") && d < 3.0f) move = FX_LOW[0]
        val tr = ledgeTracks[move.clip] ?: return false
        if (!f.has(move.clip)) return false
        if (d > move.at + 0.1f) {
            if (!run || stickMag() <= 0.3f) return false
            fxWant = t + 0.5f; return true       // um pouco cedo: salta quando chegar na distância certa
        }
        fxWant = 0f; if (n.h < 1f && run) fxTurn++
        var from = 0
        while (from < move.maxFrom && tr.data[from * 4 + 2] < move.at - d) from++
        fx = move; fxN = n; fxH = n.h; fxDir = s; fxX = f.x; fxZ = n.z - s * move.at; fxY = n.y0; fxT0 = t
        fxOX = 0f; fxOZ = f.z - (fxZ + s * tr.data[from * 4 + 2])
        fxEx = 0f; fxPrevZ = tr.data[from * 4 + 2]; fxV = P.spd
        val yaw = if (s > 0f) 0f else PI.toFloat()
        fxOYaw = M.angDiff(f.yaw, yaw)
        P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
        if (run) f.liveNext = true
        playGs(move.clip, 0.22f, speed = move.rate, at = from / 30f)
        audio.whoosh()
        return true
    }

    private fun fxTick(moving: Boolean, dt: Float) {
        val f = P.f; val m = fx!!; val tr = ledgeTracks[m.clip]
        if (tr == null || f.name != m.clip) { f.gripW = 0f; f.gripFlat = false; f.gripOne = null; fx = null; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        val k = 1f - M.smooth(M.clamp((t - fxT0) / 0.35f, 0f, 1f))
        f.x = fxX + fxDir * trk[0] + fxOX * k
        // depois de tocar o chão o corpo não perde o embalo enquanto a captura se recompõe
        val fr = f.time * 30f
        val dz = max(0f, trk[2] - fxPrevZ); fxPrevZ = trk[2]
        if (moving && fr >= m.land) {
            val floor = if (m === FX_TALL) 3f * M.smooth(M.clamp((fr - 65f) / 9f, 0f, 1f)) else 3.9f
            fxEx += max(0f, floor * dt - dz)
        }
        if (dt > 0f) fxV = fxV + (max(dz / dt, 0f) - fxV) * min(1f, dt * 10f)
        f.z = fxZ + fxDir * (trk[2] + fxEx) + fxOZ * k
        f.y = fxY + trk[1]
        f.yaw = (if (fxDir > 0f) 0f else PI.toFloat()) + fxOYaw * k
        // o giro sentado é lento na captura: um pouco mais rápido só nesse trecho
        if (m.clip.contains("SitSpin_from")) f.speed += ((if (fr > 16f && fr < 34f) 1.5f else m.rate) - f.speed) * min(1f, dt * 8f)
        // na cerca alta o corpo encosta na grade enquanto sobe
        if (m === FX_TALL) f.z += fxDir * 0.18f * M.smooth(M.clamp((fr - 9f) / 6f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 29f) / 8f, 0f, 1f)))
        // salto de mãos: o corpo mergulha um pouco mais baixo e as duas mãos apoiam em cima da cerca
        if (m.clip.contains("CatJump")) {
            f.y -= 0.2f * M.smooth(M.clamp((fr - 22f) / 7f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 35f) / 6f, 0f, 1f)))
            f.gripW = M.smooth(M.clamp((fr - 23f) / 6f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 35f) / 3.5f, 0f, 1f)))
            f.gripFace = false; f.gripFlat = true; f.gripIn = fxDir; f.gripRest = 99f; f.gripY = fxY + fxH + 0.04f; f.gripZ = fxZ + fxDir * (m.at - 0.01f)
        }
        if (m === FX_BAR) {
            // sobe um pouco mais na chegada (pernas livram a quina) e assenta para a mão apoiar
            f.y += 0.18f * M.smooth(M.clamp((fr - 12f) / 6f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 29f) / 5f, 0f, 1f))) +
                0.16f * M.smooth(M.clamp((fr - 13f) / 5f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 19f) / 4f, 0f, 1f)))
            f.gripW = M.smooth(M.clamp((fr - 16f) / 4f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 26f) / 3f, 0f, 1f)))
            f.clearY = fxY + fxH + 0.05f; f.clearZ0 = fxZ + fxDir * m.at - 0.3f; f.clearZ1 = fxZ + fxDir * m.at + 0.3f
            f.gripFace = false; f.gripOne = "Left"; f.gripFlat = true; f.gripIn = fxDir; f.gripRest = 99f; f.gripY = fxY + fxH + 0.05f; f.gripZ = fxZ + fxDir * (m.at - 0.18f)
        }
        if (m === FX_DROP) {
            // as mãos agarram o topo da mureta enquanto o corpo cai do outro lado
            f.gripW = M.smooth(M.clamp((fr - 37f) / 7f, 0f, 1f))
            f.gripFace = false; f.gripFlat = true; f.gripIn = fxDir; f.gripOne = null; f.gripRest = 99f
            f.gripY = fxY + fxH + 0.04f; f.gripZ = fxZ + fxDir * (m.at + 0.05f)
            if (f.done || fr >= tr.n - 2f) fxToHang()
            return
        }
        if (f.done || fr >= tr.n - 1.5f || (moving && fr >= m.out)) fxEnd(moving)
    }

    /** fim do salto da mureta: quem caiu do outro lado fica pendurado na borda dela (mesmo pendurado da parede baixa) */
    private var fdT = 0f; private var fdX0 = 0f; private var fdZ0 = 0f; private var fdHip = 0f
    private fun fxToHang() {
        val f = P.f; val n = fxN ?: return; val b = n.box ?: return
        val s = fxDir
        val l = Ledge(b, n.x, if (s > 0f) b.z1 else b.z0, 0f, -s, 0f, b.z1 - b.z0)
        fx = null; fxN = null
        f.bone("Hips", laHip); fdHip = laHip[1]; fdX0 = f.x; fdZ0 = f.z
        lowH = true; hangU = M.clamp(f.x, b.x0 + 0.1f, b.x1 - 0.1f); lowTurn = 0f
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        hang = l; wall = null; hangUp = false; mounted = true; mountedAt = t; mountOff[0] = 0f; arcT = -1f; downT = -1f; lcClip = null; plWant = 0f
        downFrom.fill(0f); settleT = t - 9f; lowAnim = 0
        f.legW = 0f; f.footW = 0f; f.handW = 0f; f.gripOne = null
        f.gripFlat = true; f.gripFace = true; faceGrip(l); f.gripRest = 99f; f.gripW = 1f
        f.play(LOW_IDLE, 0.45f, true)
        fdT = t
    }
    private fun fdTick(dt: Float) {
        val f = P.f; val l = hang ?: run { fdT = 0f; return }
        val u = M.smooth(M.clamp((t - fdT) / 0.5f, 0f, 1f))
        lowPos(l, -hb(), lw0)
        val yH = l.box.h - HANG_LOW
        f.x = fdX0 + (lw0[0] - fdX0) * u; f.z = fdZ0 + (lw0[1] - fdZ0) * u
        f.yaw = atan2(l.nx, l.nz)
        f.pinYon = true; f.pinZon = false; f.pinXon = false; f.pinW = 1f; f.pinY = fdHip + (yH + 0.32f - fdHip) * u
        f.gripW = 1f
        camYaw += M.angDiff(f.yaw + PI.toFloat(), camYaw) * min(1f, dt * 3.5f)
        if (t - fdT >= 0.5f) { fdT = 0f; f.pinW = 0f; f.pinZon = true; f.pinXon = false; f.x = lw0[0]; f.z = lw0[1]; f.y = yH; lowDone() }
    }

    private fun fxEnd(moving: Boolean) {
        val f = P.f; val m = fx ?: return
        val sp = if (!moving) 0f else if (m === FX_TALL) 3f else M.clamp(fxV, 3.8f, 5f)
        svx = 0f; svz = fxDir * sp; P.spd = sp; f.y = Arena.ground(f.x, f.z, f.y)
        f.gripW = 0f; f.gripFlat = false; f.gripOne = null
        fx = null; P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.25f
        if (moving) resumeRun(m.runFrame, 0.42f)
    }

    /** na recuperação (já de pé no chão) um novo comando pode cortar o final */
    private fun recovering(): Boolean {
        val m = fx
        if (P.st == St.TRAV && m != null) return P.f.time * 30f >= m.land + 3
        return P.st == St.SLIDE && slPk && slPhase == 3 && P.f.time * 30f >= 42f
    }
    private fun cutRecovery() {
        if (P.st == St.SLIDE) slideEnd(true) else fxEnd(true)
    }

    // ---------- plataformas: passo largo e subida de 1,70 m ----------
    private val PL_STEP = "T_Platform_StepAcross"; private val PL_UP = "T_Platform_170cm_ClimbOver_fromRun"
    private val PL_JUMP = "T_Platform_JumpAcross_WholeSequence"
    /** no clipe do salto: até onde vai o último apoio, onde começa a aterrissagem, e o maior vão que ele cobre */
    private val J_NEAR = 1.33f; private val J_FAR = 3.95f; private val J_GAP = 2.55f
    /** no clipe: meio do vão do passo largo e face do muro da subida (metros a partir do começo) */
    // faixas de altura (do pé ao topo): até 1,15 sobe sozinho; parede baixa; uma pisada; duas pisadas
    private val LOW_MIN = 1.2f; private val LOW_MAX = 2.18f; private val ONE_MAX = 2.9f; private val TWO_MAX = 3.46f
    private val STEP_MID = 1.0f; private val UP_FACE = 2.95f; private val UP_RISE = 1.65f
    private var pl = ""; private var plFace = 0f; private var plX = 0f; private var plZ = 0f; private var plY = 0f; private var plH = 0f; private var plYaw = 0f
    /** o salto do pack foi capturado para um vão grande: nos vãos curtos ele encolhe (distância) e abaixa (altura) */
    private var plRun = false; private var plKz = 1f; private var plKy = 1f
    private var plFrom = 0; private var plOff = 0f; private var plSide = 0f; private var plOYaw = 0f; private var plT0 = 0f; private var plNear = 0f; private var plWant = 0f

    private fun tryPlatform(): Boolean {
        if (P.st != St.LOCO || mode != 3) return false
        val f = P.f
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        return tryClimbUp(a) || tryStepAcross(a)
    }

    /** muro de uns 1,70 m à frente: sobe correndo (ou parado, perto dele) */
    private fun tryClimbUp(a: Float): Boolean {
        val f = P.f
        val tr = ledgeTracks[PL_UP] ?: return false
        if (!f.has(PL_UP)) return false
        val run = P.spd >= 3.0f && stickMag() > 0.3f
        val l = Arena.ledge(f.x, f.y, f.z, sin(a), cos(a), if (run) 4.6f else 1.9f, LOW_MIN, LOW_MAX) ?: return false
        if (l.depth < 0.7f || gapBefore(l)) return false
        // com um degrau ou obstáculo antes (escadaria), quem decide é o parkour normal
        val first = Arena.ledge(f.x, f.y, f.z, sin(a), cos(a), l.dist, 0.3f, 4f, true)
        if (first != null && first.box !== l.box && first.dist < l.dist - 0.05f) return false
        // parede baixa em que dá para ficar pendurado: agarra a borda (e PULAR de novo sobe), em vez de subir direto
        if (lowHangable(l)) {
            if (l.dist > LOW_ATT_DIST) { if (!run) return false; plWant = t + 0.5f; return true }
            return startLowAttach(l)
        }
        return false   // sem subida automática da altura dele para cima: só pendura (a de 1,70 m do pack saiu)
    }

    /** vão à frente entre duas plataformas da mesma altura: passada larga nos curtos, salto do pack nos maiores */
    private fun tryStepAcross(a: Float): Boolean {
        val f = P.f
        if (f.y < 0.3f) return false
        val sx = sin(a); val sz = cos(a)
        val ax = if (abs(sz) > 0.8f) 0 else if (abs(sx) > 0.8f) 1 else return false
        val s = if ((if (ax == 0) sz else sx) > 0f) 1f else -1f
        val u = if (ax == 0) f.z else f.x; val v = if (ax == 0) f.x else f.z
        fun lo(b: Box) = if (ax == 0) b.z0 else b.x0
        fun hi(b: Box) = if (ax == 0) b.z1 else b.x1
        fun across(b: Box) = if (ax == 0) v > b.x0 + 0.25f && v < b.x1 - 0.25f else v > b.z0 + 0.25f && v < b.z1 - 0.25f
        fun level(b: Box) = b.solid && abs(b.h - f.y) <= 0.05f && across(b)
        for (b in Arena.boxes) {
            if (!level(b) || u < lo(b) - 0.1f || u > hi(b) + 0.1f) continue
            val edge = if (s > 0f) hi(b) else lo(b)
            val d = (edge - u) * s
            var n: Box? = null; var gap = 1e9f
            for (o in Arena.boxes) {
                if (o === b || !level(o)) continue
                if (((if (s > 0f) hi(o) else lo(o)) - edge) * s <= 0.05f) continue
                val g = ((if (s > 0f) lo(o) else hi(o)) - edge) * s
                if (g < gap) { gap = g; n = o }
            }
            val far = n ?: continue
            if (gap < 0.35f || gap > J_GAP) continue
            val len = hi(far) - lo(far)
            val yaw = if (ax == 0) (if (s > 0f) 0f else PI.toFloat()) else (PI.toFloat() / 2f) * s
            val run = P.spd >= 3.0f && stickMag() > 0.3f
            // vão curto: passada larga (correndo, a mesma passada acelerada); o salto fica para os vãos grandes
            if (gap <= 1.05f) {
                val tr = ledgeTracks[PL_STEP] ?: return false
                if (!f.has(PL_STEP) || len < 0.9f || d > 1.5f) continue
                // correndo, a passada começa mais perto da beirada (o corpo não precisa dar um tranco para alcançar a captura)
                if (d > (if (run) 0.65f else 1.0f)) { if (P.spd < 0.6f || (run && d > 3.5f)) return false; plWant = t + 0.5f; return true }
                val from = if (run) 4 else 0
                val mid = edge + s * gap / 2f
                plNear = 0f
                // o personagem está a (d + gap/2) do meio do vão; no clipe ele começa a STEP_MID
                startPlatform(PL_STEP, from, yaw, if (ax == 0) f.x else mid, if (ax == 0) mid else f.z, STEP_MID, 0f, STEP_MID - (d + gap / 2f) - tr.data[from * 4 + 2], 0f, 0f)
                return true
            }
            val tr = ledgeTracks[PL_JUMP] ?: return false
            if (!f.has(PL_JUMP)) return false
            // correndo entra já na passada do impulso; devagar, começa um pouco antes
            val from = if (run) 14 else 6
            val z0 = tr.data[from * 4 + 2]
            val kz = M.clamp((gap + 0.75f) / (J_FAR - J_NEAR), 0.55f, 1f)
            val short = (J_FAR - J_NEAR) * (1f - kz)
            val nearMax = J_FAR - short - gap - (if (kz < 1f) 0.1f else 0f)
            if (d > nearMax - z0) {
                if (!run && d > nearMax - z0 + 0.4f) continue
                if (run) { if (d > 4.5f) continue; plWant = t + 0.5f; return true }
            }
            // onde a borda cai dentro do clipe (e a plataforma do outro lado tem de comportar a aterrissagem)
            val near = M.clamp(z0 + d, J_NEAR, nearMax)
            if (near + gap + len < 5.2f - short) continue
            if (!clearPath(f.x, f.z, f.y, sin(yaw), cos(yaw), d + gap, d + gap + 5.9f - short - near - gap)) continue
            val ex = if (ax == 0) f.x else edge; val ez = if (ax == 0) edge else f.z
            plNear = 0f; plKz = kz; plKy = M.clamp(0.3f + 0.35f * (gap - 0.5f), 0.3f, 1f)
            startPlatform(PL_JUMP, from, yaw, ex, ez, near, 0f, near - d - z0, 0f, 0f)
            return true
        }
        return false
    }

    /** nada mais alto no caminho depois do vão */
    private fun clearPath(x: Float, z: Float, y: Float, sx: Float, sz: Float, a: Float, b: Float): Boolean {
        var d = a
        while (d <= b + 0.2f) {
            val px = x + sx * d; val pz = z + sz * d
            if (Arena.boxes.any { it.solid && it.h > y + 0.3f && it.y0 < y + 1.8f && px > it.x0 - 0.3f && px < it.x1 + 0.3f && pz > it.z0 - 0.3f && pz < it.z1 + 0.3f }) return false
            d += 0.25f
        }
        return true
    }

    /** (x, z) = ponto do mundo que corresponde ao quadro [face] do clipe; off = quanto o jogador está adiante da captura */
    private fun startPlatform(clip: String, from: Int, yaw: Float, x: Float, z: Float, face: Float, rise: Float, off: Float, ox: Float, side: Float) {
        val f = P.f
        pl = clip; plFrom = from; plYaw = yaw; plX = x; plZ = z; plFace = face; plY = f.y; plH = rise
        plOff = off; plSide = side; plT0 = t; plWant = 0f; plOYaw = M.angDiff(f.yaw, yaw)
        val run = P.spd >= 3.0f; plRun = run
        P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
        if (run) f.liveNext = true
        playGs(clip, if (run) 0.2f else 0.25f, speed = if (clip == PL_UP) 1.1f else if (clip == PL_JUMP) 1.2f else if (run) 1.65f else 1.15f, at = from / 30f)
        audio.whoosh()
    }

    private fun plTick(moving: Boolean) {
        val f = P.f; val tr = ledgeTracks[pl]
        if (tr == null || f.name != pl) { pl = ""; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        val fr = f.time * 30f
        val up = pl == PL_UP; val jp = pl == PL_JUMP
        val z0 = tr.data[plFrom * 4 + 2]
        // a diferença de posição some junto com o avanço da própria captura, sem o corpo escorregar para trás
        val far = tr.data[(if (up) 18 else if (jp) 22 else 14) * 4 + 2]
        val k = 1f - M.clamp((trk[2] - z0) / max(0.2f, far - z0), 0f, 1f)
        // saindo de colado no muro: o quadril recua um pouco enquanto a perna sobe
        val back = if (up) plNear * M.smooth(M.clamp((fr - 11f) / 4f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 17f) / 4f, 0f, 1f))) else 0f
        var cut = 0f
        if (jp) {
            val u = M.clamp((trk[2] - J_NEAR) / (J_FAR - J_NEAR), 0f, 1f)
            cut = (J_FAR - J_NEAR) * (1f - plKz) * 0.5f * (u + M.smooth(u))
            // pulo mais baixo fica menos tempo no ar
            val air = M.smooth(M.clamp((fr - 22f) / 5f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 41f) / 6f, 0f, 1f)))
            f.speed = 1.2f * (1f + (1f / sqrt(plKy) - 1f) * 0.7f * air)
        }
        val along = trk[2] - cut - plFace + plOff * k - back
        val blend = 1f - M.smooth(M.clamp((t - plT0) / 0.35f, 0f, 1f))
        val side = trk[0] * (if (jp) 0.3f else 1f) + plSide
        val s = sin(plYaw); val c = cos(plYaw)
        f.x = plX + c * side + s * along; f.z = plZ - s * side + c * along
        f.yaw = plYaw + plOYaw * blend
        f.y = if (up) plY + trk[1] * (plH / UP_RISE) + 0.065f * M.smooth(M.clamp((fr - 21f) / 5f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 35f) / 6f, 0f, 1f)))
            else if (jp) plY + trk[1] * plKy
            else plY + trk[1] + 0.04f * M.smooth(M.clamp((fr - 11f) / 4f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 24f) / 8f, 0f, 1f)))
        // os dedos passam por cima da quina em vez de entrar nela
        if (up) f.y += 0.05f * M.smooth(M.clamp((fr - 13f) / 5f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 20f) / 4f, 0f, 1f)))
        val out = if (up) 34f else if (jp) 52f else 22f
        if (f.done || fr >= tr.n - 1.5f || (moving && fr >= out)) {
            val sp = if (!moving) 0f else if (up) 2.6f else if (jp) 4.2f else if (plRun) 5f else 1.7f
            svx = s * sp; svz = c * sp; P.spd = sp; f.y = Arena.ground(f.x, f.z, plY + plH + 0.05f)
            P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.5f
            val wasUp = up; pl = ""
            if (moving && stickMag() > 0.93f) resumeRun(if (wasUp) 3f else 6f, 0.42f)
        }
    }

    // ---------- buraco ----------
    private val HOLE_A = "T_Hole_JumpDown_Start"; private val HOLE_B = "T_Hole_JumpDown_End"
    /** o salto avança isto até o meio do buraco; a queda da segunda captura mede [HOLE_DROP] */
    private val HOLE_REACH = 0.99f; private val HOLE_DROP = 1.28f
    private var holeOn = 0; private var holeWant = 0f; private var hoX = 0f; private var hoZ = 0f; private var hoX1 = 0f; private var hoZ1 = 0f
    private var hoY = 0f; private var hoK = 1f; private var hoYaw = 0f; private var hoOY = 0f; private var hoFrom = 0; private var hoT = 0f; private var hoThud = false

    private fun tryPit(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || mode != 3) return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        val sx = sin(a); val sz = cos(a)
        val alongX = abs(sx) > 0.76f
        if (!alongX && abs(sz) <= 0.76f) return false
        val tr = ledgeTracks[HOLE_A] ?: return false
        if (!f.has(HOLE_A) || !f.has(HOLE_B)) return false
        for (p in course.pits) {
            if (abs(f.y - p.top) > 0.1f) continue
            val s = if ((if (alongX) sx else sz) > 0f) 1f else -1f
            val u = (if (alongX) p.x - f.x else p.z - f.z) * s     // até o meio do buraco
            val side = abs(if (alongX) f.z - p.z else f.x - p.x)
            val d = u - p.half                                     // até a borda
            if (d < -0.02f || side > p.half + 0.45f + max(0f, d - 0.5f) * 0.4f) continue
            val run = P.spd >= 3.0f && stickMag() > 0.3f
            if (d > (if (run) 0.8f else 1.25f)) { if (P.spd < 0.6f || d > (if (run) 4.5f else 2.6f)) continue; holeWant = t + 0.6f; return true }
            holeWant = 0f
            hoYaw = if (alongX) (PI.toFloat() / 2f) * s else if (s > 0f) 0f else PI.toFloat()
            hoOY = M.angDiff(f.yaw, hoYaw); hoFrom = if (run) 6 else 0; hoT = t; hoThud = false
            val c = cos(hoYaw); val n = sin(hoYaw)
            val rx = tr.data[hoFrom * 4]; val rz = tr.data[hoFrom * 4 + 2]
            hoX = f.x - (c * rx + n * rz); hoZ = f.z - (-n * rx + c * rz)
            hoX1 = p.x - n * HOLE_REACH; hoZ1 = p.z - c * HOLE_REACH
            hoY = p.top; holeOn = 1
            P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
            if (run) f.liveNext = true
            playGs(HOLE_A, if (run) 0.2f else 0.25f, speed = 1.15f, at = hoFrom / 30f)
            audio.whoosh()
            return true
        }
        return false
    }

    private fun pitTick(moving: Boolean) {
        val f = P.f; val name = if (holeOn == 1) HOLE_A else HOLE_B
        val tr = ledgeTracks[name]
        if (tr == null || f.name != name) { holeOn = 0; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        val fr = f.time * 30f
        val c = cos(hoYaw); val n = sin(hoYaw)
        // os passos até a borda corrigem a distância; no ar o corpo já está no rumo do meio do buraco
        val w = if (holeOn == 1) M.smooth(M.clamp((fr - hoFrom) / (17f - hoFrom), 0f, 1f)) else 1f
        val ox = M.lerp(hoX, hoX1, w); val oz = M.lerp(hoZ, hoZ1, w)
        f.x = ox + c * trk[0] + n * trk[2]; f.z = oz - n * trk[0] + c * trk[2]
        f.yaw = hoYaw + hoOY * (1f - M.smooth(M.clamp((t - hoT) / 0.3f, 0f, 1f)))
        if (holeOn == 1) {
            f.y = hoY + trk[1]
            if (fr >= tr.n - 1.5f || f.done) {
                // emenda a segunda captura no mesmo ponto e estica a queda até o chão
                val last = tr.n - 1
                val g = Arena.ground(f.x, f.z, 0.1f)
                hoY = f.y; hoK = (f.y - g) / HOLE_DROP
                hoX1 = f.x; hoZ1 = f.z; holeOn = 2
                playGs(HOLE_B, 0.06f, speed = 1.15f)
            }
            return
        }
        f.y = max(0f, hoY + trk[1] * hoK)
        if (!hoThud && fr >= 6.5f) { hoThud = true; shake = max(shake, 0.45f); audio.whoosh() }
        if (f.done || (moving && fr >= 18f)) {
            holeOn = 0; f.y = Arena.ground(f.x, f.z, f.y + 0.05f)
            val sp = if (moving) 1.8f else 0f
            svx = n * sp; svz = c * sp; P.spd = sp; P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.4f
            if (moving && stickMag() > 0.93f) resumeRun(3f, 0.45f)
        }
    }

    /** o tablado fica transparente quando o personagem está embaixo dele ou caindo por dentro */
    private fun pitView() {
        for (p in course.pits) {
            val under = P.f.y < p.top - 0.5f && abs(P.f.x - p.x) < 6f && abs(P.f.z - p.z) < 6f
            p.parts.forEach { it.ghost = under }
        }
    }

    // ---------- saltos numa perna ----------
    /*
     * Cada captura é presa pelo pé de apoio: (ax, az) é onde ele está no começo e (bx, bz) onde ele
     * assenta no fim. Entre os quadros [air0] e [air1] o corpo passa de um apoio para o outro.
     */
    private class SkHop(val clip: String, val ax: Float, val az: Float, val bx: Float, val bz: Float, val air0: Float, val air1: Float, val chain: Float)
    private val SK = "T_SingleLegJumps_"
    private val SK_START = SkHop(SK + "LeftLeg_Start", 0f, 0f, 0.05f, 1.41f, 3f, 12f, 20f)
    private val SK_LR = SkHop(SK + "LeftLeg_JumpForward_RightLegLand", 0f, 0.13f, -0.11f, 1.97f, 7f, 21f, 25f)
    private val SK_RL = SkHop(SK + "RightLeg_JumpForward_LeftLegLand", 0f, 0.13f, 0.11f, 1.96f, 7f, 21f, 25f)
    private val SK_END_L = SkHop(SK + "LeftLeg_End", 0f, 0.13f, 0f, 0.13f, 7f, 21f, 25f)
    private val SK_END_R = SkHop(SK + "RightLeg_End", 0f, 0.13f, 0f, 0.13f, 7f, 21f, 25f)
    private val SK_TURN_L = SkHop(SK + "LeftLeg_Turn_Right90", 0f, 0.14f, -0.06f, 0.19f, 11f, 21f, 24f)
    private val SK_TURN_R = SkHop(SK + "RightLeg_Turn_Left90", 0f, 0.13f, 0.07f, 0.18f, 11f, 21f, 24f)
    /** 0 = fora; 1 = saindo da plataforma ou entre tocos; 2 = parado num pé; 3 = virando; 4 = descendo na plataforma */
    private var skOn = 0; private var skBuf = 0f; private var skWant = false; private var skLine: Stilts? = null
    private var skI = 0; private var skDir = 1; private var skLeft = true; private var skHop = SK_START
    private var skX0 = 0f; private var skZ0 = 0f; private var skX1 = 0f; private var skZ1 = 0f; private var skYaw = 0f; private var skOYaw = 0f
    private var skCX = 0f; private var skCZ = 0f; private var skFade = 0.2f
    private var skT = 0f; private var skTurns = 0; private var skPush = 0f

    private fun tryStilts(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || mode != 3) return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        if (abs(cos(a)) < 0.76f || !f.has(SK_START.clip)) return false
        val dir = if (cos(a) > 0f) 1 else -1
        for (l in course.stilts) {
            if (abs(f.y - l.h) > 0.08f) continue
            val i = if (dir > 0) 0 else l.zs.size - 1
            val d = (l.zs[i] - f.z) * dir
            val side = abs(f.x - l.x)
            if (d < 0.95f || side > 0.9f + max(0f, d - 2f) * 0.4f) continue
            val run = P.spd >= 3.0f && stickMag() > 0.3f
            if (d > (if (run) 1.75f else 2.1f)) { if (P.spd < 0.6f || d > (if (run) 5.5f else 3.4f)) continue; skBuf = t + 0.6f; return true }
            skBuf = 0f; skLine = l; skI = i; skDir = dir; skLeft = true; skWant = false; skPush = 0f
            val yaw = if (dir > 0) 0f else PI.toFloat()
            skOYaw = M.angDiff(f.yaw, yaw); skYaw = yaw
            P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
            skHop = SK_START; skOn = 1; skT = t
            skX0 = f.x; skZ0 = f.z; skCX = 0f; skCZ = 0f; skFade = 0.2f; skAim(l.x, l.zs[i])
            if (run) f.liveNext = true
            playGs(SK_START.clip, if (run) 0.2f else 0.25f, speed = 1.15f)
            audio.whoosh()
            return true
        }
        return false
    }

    /** a origem do fim põe o pé de apoio em cima de (px, pz) */
    private fun skAim(px: Float, pz: Float) {
        val c = cos(skYaw); val n = sin(skYaw); val h = skHop
        skX1 = px - (c * h.bx + n * h.bz); skZ1 = pz - (-n * h.bx + c * h.bz)
    }

    private fun skPlay(h: SkHop, mode: Int, fade: Float) {
        val l = skLine ?: return
        val c = cos(skYaw); val n = sin(skYaw)
        skHop = h; skOn = mode; skT = t; skOYaw = 0f; skFade = fade + 0.03f
        skX0 = l.x - (c * h.ax + n * h.az); skZ0 = l.zs[skI] - (-n * h.ax + c * h.az)
        if (mode == 1) { skI += skDir; skAim(l.x, l.zs[skI]) } else if (mode == 4) { skX1 = skX0; skZ1 = skZ0 } else skAim(l.x, l.zs[skI])
        // a diferença entre as duas capturas some junto com a emenda, sem o pé pular de lugar
        skCX = P.f.x - skX0; skCZ = P.f.z - skZ0
        playGs(h.clip, fade, speed = if (mode == 3) 1.35f else 1.15f)
        if (mode != 3) audio.whoosh()
    }

    /** próximo movimento a partir do toco: virar, saltar para o seguinte ou descer na plataforma */
    private fun skNext(fade: Float): Boolean {
        val l = skLine ?: return false
        val m = stickMag(); val rel = if (m > 0.5f) cos(M.angDiff(stickYaw(), skYaw)) else 0f
        if (rel < -0.6f) { skWant = false; skTurns = 2; skPlay(if (skLeft) SK_TURN_L else SK_TURN_R, 3, fade); return true }
        if (!skWant && rel < 0.6f) return false
        skWant = false
        if (skI + skDir in l.zs.indices) { val h = if (skLeft) SK_LR else SK_RL; skLeft = !skLeft; skPlay(h, 1, fade) }
        else skPlay(if (skLeft) SK_END_L else SK_END_R, 4, fade)
        return true
    }

    private fun stiltTick() {
        val f = P.f; val l = skLine
        if (skOn == 5) {
            val dt = t - skT; skT = t
            vy -= 9f * dt; f.x += svx * dt; f.z += svz * dt; f.y += vy * dt
            if (l == null || hypot(f.x - l.x, f.z - l.zs[skI]) > 0.6f) { skOn = 0; P.st = St.AIR }
            return
        }
        val idle = SK + (if (skLeft) "Left" else "Right") + "Leg_Idle"
        val name = if (skOn == 2) idle else skHop.clip
        val tr = ledgeTracks[name]
        if (l == null || tr == null || f.name != name) { skOn = 0; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        val fr = f.time * 30f; val c = cos(skYaw); val n = sin(skYaw)
        if (skOn == 2) {
            val ax = if (skLeft) 0f else -0.06f; val az = if (skLeft) 0.12f else 0.01f
            val w = M.smooth(M.clamp((t - skT) / 0.25f, 0f, 1f))
            f.x = M.lerp(skX0, l.x - (c * ax + n * az), w); f.z = M.lerp(skZ0, l.zs[skI] - (-n * ax + c * az), w)
            f.y = l.h; f.yaw = skYaw
            if (t - skT > 0.1f) skNext(0.18f)
            return
        }
        val h = skHop
        val w = M.smooth(M.clamp((fr - h.air0) / (h.air1 - h.air0), 0f, 1f))
        val k = 1f - M.smooth(M.clamp((t - skT) / skFade, 0f, 1f))
        f.x = M.lerp(skX0, skX1, w) + c * trk[0] + n * trk[2] + skCX * k; f.z = M.lerp(skZ0, skZ1, w) - n * trk[0] + c * trk[2] + skCZ * k
        f.y = l.h + trk[1]
        f.yaw = skYaw + trk[3] + skOYaw * (1f - M.smooth(M.clamp((t - skT) / 0.3f, 0f, 1f)))
        val end = f.done || fr >= tr.n - 1.5f
        when (skOn) {
            1 -> if (fr >= h.chain && skNext(0.2f)) return else if (end) {
                // fica num pé só, sem o corpo sair do lugar
                skX0 = f.x; skZ0 = f.z; skOn = 2; skT = t
                playGs(idle, 0.25f, loop = true)
            }
            3 -> if (end) {
                skYaw += trk[3]; skTurns--
                if (skTurns > 0) { skPlay(h, 3, 0.08f) }
                else { skDir = -skDir; skYaw = if (skDir > 0) 0f else PI.toFloat(); skX0 = f.x; skZ0 = f.z; skOn = 2; skT = t; skWant = false; playGs(idle, 0.2f, loop = true) }
            }
            4 -> {
                val moving = stickMag() > 0.3f
                if (end || (moving && fr >= 24f)) {
                    skOn = 0; f.y = Arena.ground(f.x, f.z, l.h + 0.05f); f.yaw = skYaw
                    val sp = if (moving) 2f else 0f
                    svx = n * sp; svz = c * sp; P.spd = sp; P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.4f
                    if (moving && stickMag() > 0.93f) resumeRun(3f, 0.45f)
                }
            }
        }
    }

    /** AGACHAR em cima de um toco: desce dele pelo lado */
    private fun stiltDrop() {
        if (skOn != 2) return
        val f = P.f
        skWant = false; skT = t
        val m = stickMag(); val a = if (m > 0.3f) stickYaw() else f.yaw + PI.toFloat() / 2f
        svx = sin(a) * 2.4f; svz = cos(a) * 2.4f; P.spd = 2.4f
        startFall()
        P.st = St.TRAV; skOn = 5     // até sair de cima do toco; depois é uma queda normal
    }

    // ---------- escada de mão ----------
    private val LD = "T_Ladder_Climb_"; private val LDS = "T_Ladder_Slide_Down_"
    /** altura do corpo parado no degrau de baixo, quanto sobe em cada passada completa e meia, e quanto as saídas medem */
    private val LD_LOW = 0.38f; private val LD_CYCLE = 0.59f; private val LD_HALF_UP = 0.27f; private val LD_HALF_DOWN = 0.31f
    private val LD_TOP = 1.52f; private val LD_IN = 1.81f
    /** distância do corpo até a parede, na escada */
    private val LD_OFF = 0.50f
    /** 0 fora; 1 subindo do chão; 2 parado; 3 passada para cima; 4 para baixo; 5 saindo no topo; 6 entrando por cima; 7/8/9 escorregando; 10 descendo para o chão */
    private var ldOn = 0; private var ldAt: Ladder? = null; private var ldY = 0f; private var ldHalf = false; private var ldBuf = 0f; private var ldWant = 0f; private var ldSlide = 0f
    /** entrou agachando: o AGACHAR só vira escorregar depois de ser solto */
    private var ldDuckLock = false
    private var ldOX = 0f; private var ldOZ = 0f; private var ldOYaw = 0f; private var ldT = 0f; private var ldV = 0f; private var ldStopY = 0f

    private fun tryLadder(top: Boolean = false): Boolean {
        val f = P.f
        if (P.st != St.LOCO || mode != 3 || !f.has(LD + "Up_Start")) return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        val run = P.spd >= 3.0f && stickMag() > 0.3f
        for (l in course.ladders) {
            val side = abs(f.x - l.x)
            val up = abs(f.y) < 0.1f && cos(a) > 0.7f
            val down = abs(f.y - l.h) < 0.1f && cos(a) < -0.5f
            // PULAR sobe por baixo; AGACHAR desce por cima
            if (if (top) !down else !up) continue
            if (up) {
                val d = l.z - LD_OFF - f.z
                if (d < -0.3f || side > 0.8f + max(0f, d - 1f) * 0.4f) continue
                if (d > 1.1f) { if (P.spd < 0.6f || d > (if (run) 4.5f else 2.6f)) continue; ldBuf = t + 0.6f; return true }
                ladderEnter(l, 1, 0f, f.x - l.x, f.z - (l.z - LD_OFF + 0.02f), M.angDiff(f.yaw, 0f), LD + "Up_Start", run)
            } else {
                val d = f.z - l.z
                if (d < -0.05f || side > 0.9f || d > 1.5f) continue
                ladderEnter(l, 6, l.h, f.x - l.x, f.z - (l.z + LD_IN_Z), M.angDiff(f.yaw, PI.toFloat()), LD + "Down_Start", run)
            }
            ldBuf = 0f
            return true
        }
        return false
    }
    /** onde a captura que entra por cima começa, medido para dentro da beirada */
    private val LD_IN_Z = 0.39f

    private fun ladderEnter(l: Ladder, mode: Int, y: Float, ox: Float, oz: Float, oyaw: Float, clip: String, run: Boolean) {
        val f = P.f
        ldAt = l; ldOn = mode; ldY = y; ldOX = ox; ldOZ = oz; ldOYaw = oyaw; ldT = t; ldWant = 0f; ldSlide = 0f; ldHalf = false; ldDuckLock = mode == 6
        P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        if (run) f.liveNext = true
        playGs(clip, if (run) 0.2f else 0.25f, speed = 1.3f)
        audio.whoosh()
    }

    private fun ladderPlay(mode: Int, clip: String, fade: Float, speed: Float = 1.35f, loop: Boolean = false) { ldOn = mode; ldT = t; playGs(clip, fade, loop = loop, speed = speed) }

    /** parado no degrau: decide o próximo movimento */
    private fun ladderNext(fade: Float): Boolean {
        val l = ldAt ?: return false
        val held = input.held
        val slide = ldSlide > t || (held[Btn.AGACHAR.ordinal] && !ldDuckLock)
        val up = !slide && (input.stickY > 0.4f || ldWant > t)
        val down = !slide && input.stickY < -0.4f
        val top = l.h - LD_TOP
        if (slide) {
            ldSlide = 0f
            if (ldY > LD_LOW + 0.15f) { ldV = 0f; ladderPlay(7, LDS + "Start", fade, 1.2f) } else ladderPlay(10, LD + "Down_End", 0.2f)
            return true
        }
        if (up) {
            ldWant = 0f
            when {
                ldY > top - 0.15f -> ladderPlay(5, LD + "End_toPlatform", fade, 1.3f)
                ldY + LD_CYCLE > top + 0.1f -> { ldHalf = true; ladderPlay(3, LD + "Up_Loop", fade) }
                else -> { ldHalf = false; ladderPlay(3, LD + "Up_Loop", fade) }
            }
            return true
        }
        if (down) {
            when {
                ldY < LD_LOW + 0.15f -> ladderPlay(10, LD + "Down_End", fade)
                ldY - LD_CYCLE < LD_LOW - 0.1f -> { ldHalf = true; ladderPlay(4, LD + "Down_Loop", fade) }
                else -> { ldHalf = false; ladderPlay(4, LD + "Down_Loop", fade) }
            }
            return true
        }
        return false
    }

    private fun ladderTick(dt: Float) {
        val f = P.f; val l = ldAt
        val tr = ledgeTracks[f.name]
        if (l == null || tr == null) { ldOn = 0; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        if (!input.held[Btn.AGACHAR.ordinal]) ldDuckLock = false
        // escorregando, as mãos e os pés vão para as laterais; some ao voltar para os degraus
        f.railW = when (ldOn) {
            7 -> M.smooth(M.clamp(f.time * 30f / (tr.n - 2f), 0f, 1f))
            8 -> 1f
            9 -> 1f - M.smooth(M.clamp(f.time * 30f / (tr.n - 2f), 0f, 1f))
            else -> 0f
        }
        f.railX = l.x; f.railZ = l.z - 0.1625f
        val fr = f.time * 30f
        val z = l.z - LD_OFF
        val end = f.done || fr >= tr.n - 1.5f
        when (ldOn) {
            1 -> {   // do chão para a escada
                val k = 1f - M.smooth(M.clamp((t - ldT) / 0.3f, 0f, 1f))
                f.x = l.x + trk[0] + ldOX * k; f.z = z + 0.02f + trk[2] + ldOZ * k; f.y = trk[1]; f.yaw = ldOYaw * k
                if (end) { ldY = LD_LOW; if (!ladderNext(0.06f)) ladderPlay(2, LD + "Idle", 0.15f, 1f, true) }
            }
            6 -> {   // de cima da plataforma para a escada (a captura começa de costas para a parede)
                val k = 1f - M.smooth(M.clamp((t - ldT) / 0.35f, 0f, 1f))
                f.x = l.x - trk[0] + ldOX * k; f.z = l.z + LD_IN_Z - trk[2] + ldOZ * k; f.y = l.h + trk[1]
                f.yaw = PI.toFloat() + trk[3] + ldOYaw * k
                if (end) { ldY = l.h - LD_IN; f.y = ldY; f.z = z; f.yaw = 0f; if (!ladderNext(0.15f)) ladderPlay(2, LD + "Idle", 0.2f, 1f, true) }
            }
            2 -> { f.x = l.x; f.z = z; f.y = ldY; f.yaw = 0f; if (t - ldT > 0.05f) ladderNext(0.12f) }
            3, 4 -> {
                val dir = if (ldOn == 3) 1f else -1f
                f.x = l.x; f.z = z + trk[2]; f.y = ldY + trk[1]; f.yaw = 0f
                // meia passada: para no quadro 10, para chegar certo ao último degrau
                if (end || (ldHalf && fr >= 10f)) {
                    ldY += if (ldHalf) (if (dir > 0f) LD_HALF_UP else -LD_HALF_DOWN) else dir * LD_CYCLE
                    val half = ldHalf; ldHalf = false
                    if (!ladderNext(if (half) 0.25f else 0.06f)) ladderPlay(2, LD + "Idle", if (half) 0.3f else 0.15f, 1f, true)
                }
            }
            5 -> {
                f.x = l.x + trk[0]; f.z = z + trk[2]; f.y = ldY + trk[1] + (l.h - LD_TOP - ldY) * M.smooth(M.clamp(fr / 14f, 0f, 1f)); f.yaw = 0f
                val moving = stickMag() > 0.3f
                if (end || (moving && fr >= 26f)) ladderLeave(l.h, if (moving) 1.6f else 0f)
            }
            7 -> {
                f.x = l.x; f.z = z + trk[2]; f.y = ldY + trk[1]; f.yaw = 0f
                if (end) { ldY += trk[1]; ldStopY = -1f; ladderPlay(8, LDS + "Loop", 0.05f, 1f, true) }
            }
            8 -> {
                ldV = min(2.9f, ldV + 9f * dt); ldY -= ldV * dt
                // soltando o AGACHAR, para no próximo degrau; senão vai até embaixo
                val low = LD_LOW - 0.11f
                if (!input.held[Btn.AGACHAR.ordinal] && ldStopY < 0f) {
                    var s = low; while (s + 0.295f <= ldY - 0.08f) s += 0.295f
                    ldStopY = s
                }
                val stop = max(low, ldStopY)
                if (ldY <= stop) { ldY = stop; ladderPlay(9, LDS + "End", 0.08f, 1.2f) }
                f.x = l.x; f.z = z; f.y = ldY; f.yaw = 0f
                if (ldOn == 9) shake = max(shake, 0.12f)
            }
            9 -> {
                f.x = l.x; f.z = z + trk[2] * (1f - M.smooth(M.clamp(fr / 15f, 0f, 1f))); f.y = ldY + trk[1]; f.yaw = 0f
                if (end) { ldY += trk[1]; if (!ladderNext(0.12f)) ladderPlay(2, LD + "Idle", 0.15f, 1f, true) }
            }
            10 -> {
                f.x = l.x + trk[0]; f.z = z + 0.02f + trk[2]; f.y = max(0f, trk[1] + (ldY - LD_LOW) * (1f - M.smooth(M.clamp(fr / 14f, 0f, 1f)))); f.yaw = 0f
                if (end) ladderLeave(0f, 0f)
            }
        }
    }

    private fun ladderLeave(y: Float, sp: Float) {
        val f = P.f
        ldOn = 0; ldWant = 0f; ldSlide = 0f; f.y = y; f.railW = 0f
        svx = sin(f.yaw) * sp; svz = cos(f.yaw) * sp; P.spd = sp; P.st = St.LOCO; mmT = 0f; hold = if (sp > 0f) 0f else 0.35f
    }

    // ---------- janelas ----------
    private val WN_CLIMB = "T_Window_ClimbThrough"; private val WN_JUMP = "T_Window_JumpThrough_FeetFirst"
    private val WN_BUST = "T_Window_BustThrough_FeetFirst"; private val WN_BREAK = "T_Window_BreakGlass"
    private var wn = ""; private var wnW: Win? = null; private var wnS = 1f; private var wnZ = 0f; private var wnT0 = 0f; private var wnDur = 0.3f; private var wnDurX = 0.3f
    private var wnOff = 0f; private var wnX = 0f; private var wnOY = 0f; private var wnRun = false; private var wnWant = 0f

    /** onde a parede fica dentro de cada captura (metros a partir do começo) */
    private fun wnWall(c: String) = if (c == WN_CLIMB) 0.52f else if (c == WN_JUMP) 3.6f else if (c == WN_BUST) 1.1f else 1.16f

    private fun tryWindow(): Boolean {
        if (P.st != St.LOCO || mode != 3) return false
        val f = P.f
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        if (abs(cos(a)) < 0.72f) return false
        val s = if (cos(a) > 0f) 1f else -1f
        val run = P.spd >= 3.0f && stickMag() > 0.3f
        for (w in course.windows) {
            val d = (w.z - f.z) * s
            if (f.y > 0.2f || d < 0.15f || d > 6.5f) continue
            // voltando é difícil chegar bem no meio: quanto mais longe, mais ele aceita estar de lado e se ajeita no caminho
            val side = abs(f.x - w.x)
            if (side > min(w.half + 0.65f, w.half + 0.25f + max(0f, d - 0.6f) * 0.5f)) continue
            if (side > w.half + 0.25f && abs(f.x + sin(a) / abs(cos(a)) * d - w.x) > w.half + 0.6f) continue
            val broken = w.glass == null || !w.glass.visible
            fun later(reach: Float): Boolean {
                if (d > reach || P.spd < 0.6f) return false
                // enquanto espera a distância certa, vai se alinhando com o meio do vão
                f.x += M.clamp(w.x - f.x, -0.03f, 0.03f)
                wnWant = t + 0.5f; return true
            }
            when {
                w.kind == 0 -> {
                    val clip = if (broken) WN_CLIMB else WN_BREAK
                    val near = if (!broken) 1.9f else if (run) 1.15f else 1.0f
                    if (d > near) return later(near + 2.6f)
                    startWin(w, clip, 0, s, d, run); return true
                }
                w.kind == 1 -> {
                    // o salto precisa de corrida; entra na passada que está à mesma distância da parede
                    if (!run || d < 2.1f) continue
                    if (d > 3.6f) return later(6.4f)
                    val tr = ledgeTracks[WN_JUMP] ?: return false
                    var from = 0
                    while (from < 8 && tr.data[from * 4 + 2] < 3.6f - d) from++
                    startWin(w, WN_JUMP, from, s, d, true); return true
                }
                else -> {
                    // com o vidro já quebrado o chute também serve para passar de novo
                    if (d < 1.4f) continue
                    if (d > 2.5f) return later(5.5f)
                    startWin(w, WN_BUST, 6, s, d, run); return true
                }
            }
        }
        return false
    }

    private fun startWin(w: Win, clip: String, from: Int, s: Float, d: Float, run: Boolean) {
        val f = P.f; val tr = ledgeTracks[clip] ?: return
        if (!f.has(clip)) return
        f.gripW = 0f
        wn = clip; wnW = w; wnS = s; wnZ = wnWall(clip); wnT0 = t; wnRun = run; wnWant = 0f
        // diferença entre onde o personagem está e onde a captura começaria: some aos poucos
        wnOff = -d - (tr.data[from * 4 + 2] - wnZ)
        wnX = f.x - (w.x + s * tr.data[from * 4])
        wnOY = M.angDiff(f.yaw, if (s > 0f) 0f else PI.toFloat())
        // colado demais no peitoril: recua depressa, antes de a perna subir
        wnDur = if (clip == WN_BUST) 0.45f else if (clip == WN_JUMP) 0.45f else if (wnOff > 0.05f) 0.14f else 0.35f
        // o acerto de lado termina antes de o corpo chegar no vão, sem arrancão quando está perto
        wnDurX = if (abs(wnX) > 0.25f) M.clamp((d - 0.4f) / 4f, wnDur, 0.6f) else wnDur
        P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
        if (run) f.liveNext = true
        val rate = if (clip == WN_CLIMB) (if (run) 1.45f else 1.25f) else if (clip == WN_BREAK) 1.35f else 1.1f
        playGs(clip, if (clip == WN_BUST) 0.32f else if (run) 0.2f else 0.25f, speed = rate, at = from / 30f)
        audio.whoosh()
    }

    private fun shatter(w: Win) {
        val g = w.glass ?: return
        if (!g.visible) return
        g.visible = false; g.solid = false
        for (i in -1..1) for (j in 0..2) {
            tmpA[0] = w.x + i * w.half * 0.6f; tmpA[1] = w.sill + (j + 0.5f) * (w.top - w.sill) / 3f; tmpA[2] = w.z
            burst(tmpA, 0.55f, 0.85f, 1f, 7, 2.4f)
        }
        shake = max(shake, 0.3f); audio.hit(true)
    }

    private fun winTick(moving: Boolean) {
        val f = P.f; val tr = ledgeTracks[wn]; val w = wnW
        if (tr == null || w == null || f.name != wn) { wn = ""; P.st = St.LOCO; return }
        tr.at(f.time, trk)
        val fr = f.time * 30f
        val blend = 1f - M.smooth(M.clamp((t - wnT0) / wnDur, 0f, 1f))
        fun bump(a: Float, b: Float, c: Float, d: Float) = M.smooth(M.clamp((fr - a) / (b - a), 0f, 1f)) * (1f - M.smooth(M.clamp((fr - c) / (d - c), 0f, 1f)))
        f.x = w.x + wnS * trk[0] + wnX * (1f - M.smooth(M.clamp((t - wnT0) / wnDurX, 0f, 1f)))
        // salto alto: o corpo se ajeita para as mãos ficarem no batente enquanto passa por baixo dele
        val reach = if (wn == WN_JUMP) gripShift(fr) else 0f
        f.z = w.z + wnS * (trk[2] - wnZ + wnOff * blend + reach)
        if (wn == WN_JUMP) {
            f.gripFlat = false; f.gripOne = null; f.gripY = 2.2f; f.gripZ = w.z - wnS * 0.11f
            f.gripW = M.smooth(M.clamp((fr - 15f) / 5f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - 29.5f) / 3f, 0f, 1f)))
        }
        f.yaw = (if (wnS > 0f) 0f else PI.toFloat()) + wnOY * blend
        f.y = when (wn) {
            // os pés passam por cima da quina do peitoril
            WN_CLIMB -> trk[1] + 0.12f * bump(3f, 7f, 10f, 14f) + 0.12f * bump(18f, 21f, 23f, 26f)
            // o pulo até a barra sobe mais depressa que o ajuste de distância: as pernas chegam altas ao vidro
            WN_BUST -> (trk[1] + 0.21f) * M.smooth(M.clamp((t - wnT0) / 0.24f, 0f, 1f))
            else -> trk[1]
        }
        if (wn == WN_BREAK && fr >= 22f) shatter(w)
        if (wn == WN_BUST && fr >= 12f && (w.z - f.z) * wnS < 1.1f) shatter(w)
        val out = when (wn) { WN_CLIMB -> 28f; WN_JUMP -> 50f; WN_BUST -> 35f; else -> 40f }
        // depois de quebrar o vidro, quem continua empurrando para a frente já atravessa
        if (wn == WN_BREAK) {
            if (fr >= out) {
                val on = moving && cos(stickYaw()) * wnS > 0.5f
                val d = (w.z - f.z) * wnS
                wn = ""; P.st = St.LOCO; P.spd = 0f; svx = 0f; svz = 0f; mmT = 0f
                if (on) startWin(w, WN_CLIMB, 0, wnS, d, false) else { f.y = 0f; hold = 0.4f }
            }
            return
        }
        if (f.done || fr >= tr.n - 1.5f || (moving && fr >= out)) {
            val sp = if (!moving) 0f else if (wn == WN_JUMP) 5f else if (wn == WN_BUST) 3f else 1.7f
            svx = 0f; svz = wnS * sp; P.spd = sp; f.y = 0f
            f.gripW = 0f
            val wasJump = wn == WN_JUMP
            wn = ""; P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.5f
            if (moving && stickMag() > 0.93f) resumeRun(if (wasJump) 6f else 3f, 0.42f)
        }
    }

    /** quanto o corpo avança além da captura para a mão (que escorrega ~30 cm nela) ficar parada no batente */
    private fun gripShift(fr: Float): Float {
        if (fr <= 11f || fr >= 38f) return 0f
        if (fr < 20f) return GRIP_SHIFT[0] * M.smooth((fr - 11f) / 9f)
        if (fr < 30f) { val k = ((fr - 20f) / 2f).toInt(); val u = (fr - 20f) / 2f - k; return GRIP_SHIFT[k] + (GRIP_SHIFT[k + 1] - GRIP_SHIFT[k]) * u }
        return GRIP_SHIFT[5] * (1f - M.smooth((fr - 30f) / 8f))
    }
    private val GRIP_SHIFT = floatArrayOf(0.245f, 0.175f, 0.105f, 0.025f, -0.03f, -0.08f)

    /** a parede fica transparente quando está entre a câmera e o personagem; o vidro volta quando se vai embora */
    private fun windowsView() {
        for (w in course.windows) {
            val a = cam[2] - w.z; val b = cam[5] - w.z
            var hide = abs(a) < 0.35f && abs(cam[0] - w.x) < 2.2f && cam[1] < w.top + 1f
            if (!hide && a * b < 0f) {
                val k = a / (a - b)
                val x = cam[0] + (cam[3] - cam[0]) * k - w.x; val y = cam[1] + (cam[4] - cam[1]) * k
                hide = abs(x) < 2.4f && y < w.top + 1.1f
            }
            w.parts.forEach { it.ghost = hide }
            if (w.glass != null && !w.glass.visible && wn.isEmpty() && abs(P.f.z - w.z) + abs(P.f.x - w.x) > 9f) w.reset()
        }
    }

    // ---------- deslize em pé: piso liso e rampa de 45° ----------
    /** no clipe: onde começa a descida e quanto a saída ainda anda na rampa */
    private val GL_EDGE = 1.23f; private val GL_TAIL = 3.17f; private val GL_DROP = 3.21f
    private var glOn = false; private var glRamp: Ramp? = null; private var glSit = false; private var glPhase = 0; private var glA = 0f
    private var glPrev = 0f; private var glX = 0f; private var glDir = 1f; private var glZ = 0f; private var glEnd = 0f
    private var glT = 0f; private var glDY = 0f; private var glDA = 0f; private var glOYaw = 0f; private var glSitWant = 0f
    private fun glClip(ph: Int) = "T_Slide_" + (if (glRamp == null) "Floor_Standing_" else if (glSit) "45Degree_Slope_Sitting_" else "45Degree_Slope_") + (if (ph == 0) "Start" else if (ph == 1) "Loop" else "End")

    /** rampa logo à frente (para o AGACHAR escolher descer sentado em vez do deslize rasteiro) */
    private fun rampNear(): Boolean = Arena.ramps.any { P.f.x > it.x0 && P.f.x < it.x1 && abs(P.f.y - it.top) < 0.1f && it.z0 - P.f.z in -0.05f..3.2f && cos(P.f.yaw) > 0.5f }

    private fun tryGlide(moving: Boolean, moveYaw: Float): Boolean {
        val f = P.f
        if (mode != 3 || !ledgeTracks.containsKey("T_Slide_45Degree_Slope_Start")) return false
        val sit = input.held[Btn.AGACHAR.ordinal] || glSitWant > t
        val fwd = if (moving) cos(moveYaw) else cos(f.yaw)
        for (r in Arena.ramps) {
            if (f.x < r.x0 + 0.1f || f.x > r.x1 - 0.1f) continue
            val x = M.clamp(f.x, r.x0 + 0.45f, r.x1 - 0.45f)
            val d = r.z0 - f.z
            // chegando por cima, de frente para a descida
            if (abs(f.y - r.top) < 0.1f && d > -0.12f && d < 1.1f && moving && fwd > 0.5f && P.spd > 0.6f) {
                glRamp = r; glSit = sit
                val tr = ledgeTracks[glClip(0)] ?: return false
                var from = 0
                while (from < 8 && tr.data[from * 4 + 2] < GL_EDGE - d) from++
                startGlide(x, 0, from, (tr.data[from * 4 + 2] - GL_EDGE), -d, 1f)
                return true
            }
            // já em cima da rampa (caiu ou andou para ela): entra direto no deslize
            val a = f.z - r.z0
            if (a > 0.05f && a < r.top - 0.7f && abs(f.y - r.surface(f.z)) < 0.2f) {
                glRamp = r; glSit = sit
                val tail = r.top - GL_TAIL
                if (a < tail) startGlide(x, 1, 0, a, a, 1f)
                else {
                    val tr = ledgeTracks[glClip(2)] ?: return false
                    var from = 0
                    while (from < 22 && tr.data[from * 4 + 2] < a - tail) from++
                    startGlide(x, 2, from, tail + tr.data[from * 4 + 2], a, 1f)
                }
                return true
            }
        }
        if (moving && P.spd >= 3.8f && f.y < 0.05f) for (k in course.slicks) {
            if (f.x < k.x0 + 0.2f || f.x > k.x1 - 0.2f || abs(cos(moveYaw)) < 0.85f || cos(f.yaw) * cos(moveYaw) < 0f) continue
            val dir = if (cos(moveYaw) > 0f) 1f else -1f
            val inZ = (f.z - (if (dir > 0f) k.z0 else k.z1)) * dir
            val left = ((if (dir > 0f) k.z1 else k.z0) - f.z) * dir
            if (inZ < 0f || left < 4.5f) continue
            glRamp = null; glSit = false
            glDir = dir; glZ = f.z; glEnd = left
            startGlide(M.clamp(f.x, k.x0 + 0.45f, k.x1 - 0.45f), 0, 3, 0f, 0f, dir)
            return true
        }
        return false
    }

    /** [along] = posição na pista que a captura pede; [real] = onde o corpo está (a diferença some em um instante) */
    private fun startGlide(x: Float, ph: Int, from: Int, along: Float, real: Float, dir: Float) {
        val f = P.f
        glOn = true; glX = x - f.x; glDir = dir; glPhase = ph; glA = along; glT = t; glDA = real - along; glSitWant = 0f
        glOYaw = M.angDiff(f.yaw, if (dir > 0f) 0f else PI.toFloat())
        val tr = ledgeTracks[glClip(ph)]!!
        glPrev = tr.data[from * 4 + 2]
        glDY = f.y - glY(tr.data[from * 4 + 1], tr.data[from * 4 + 2], ph, from.toFloat())
        glX0 = x
        P.set(St.TRAV, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
        f.liveNext = true
        playGs(glClip(ph), 0.22f, loop = ph == 1, speed = 1.1f, at = from / 30f)
        audio.whoosh()
    }
    private var glX0 = 0f

    /** altura do personagem para o quadro atual (as capturas encostam na superfície exatamente nesta altura) */
    private fun glY(ry: Float, rz: Float, ph: Int, fr: Float): Float {
        val r = glRamp ?: return 0f
        val seat = if (glSit) 1f else 0f
        return when (ph) {
            0 -> r.top + ry + 0.12f * seat * M.smooth(M.clamp((fr - 9f) / 5f, 0f, 1f))
            1 -> r.top - glA + ry + rz + 0.12f + 0.12f * seat
            else -> GL_DROP + ry + 0.12f * seat * (1f - M.smooth(M.clamp(fr / 6f, 0f, 1f)))
        }
    }

    private fun glideTick(moving: Boolean, dt: Float) {
        val f = P.f; val tr = ledgeTracks[glClip(glPhase)]
        if (tr == null || f.name != glClip(glPhase)) { glOn = false; P.st = St.LOCO; return }
        // apertou AGACHAR ainda no começo: desce sentado
        if (glPhase == 0 && glRamp != null && !glSit && (input.held[Btn.AGACHAR.ordinal] || glSitWant > t) && f.time * 30f < 9f) {
            glSit = true; glSitWant = 0f
            playGs(glClip(0), 0.1f, speed = 1.1f, at = f.time)
            return
        }
        // a trilha do ciclo não repete sozinha: dá a volta aqui junto com a pose
        tr.at(if (glPhase == 1) f.time % ((tr.n - 1) / 30f) else f.time, trk)
        val fr = f.time * 30f
        var dz = trk[2] - glPrev
        if (glPhase == 1 && dz < -0.5f) dz += tr.data[(tr.n - 1) * 4 + 2] - tr.data[2]   // o ciclo recomeçou
        glPrev = trk[2]
        glA += dz
        val blend = 1f - M.smooth(M.clamp((t - glT) / 0.3f, 0f, 1f))
        val along = glA + glDA * blend
        val r = glRamp
        f.x = glX0 - glX * blend + glDir * trk[0] * 0.3f
        f.z = if (r != null) r.z0 + along else glZ + glDir * along
        f.y = (if (glPhase == 1 && r != null) r.top - along + trk[1] + trk[2] + 0.12f + (if (glSit) 0.12f else 0f) else glY(trk[1], trk[2], glPhase, fr)) + glDY * blend
        if (r != null && f.z > r.end) f.y = max(f.y, 0f)
        // na entrada o pé passa rente à quina enquanto a corrida vira deslize: um leve respiro evita afundar
        if (glPhase == 0 && r != null) f.y += 0.065f * sin(PI.toFloat() * M.clamp((t - glT) / 0.28f, 0f, 1f))
        f.yaw = (if (glDir > 0f) 0f else PI.toFloat()) + glOYaw * blend
        when (glPhase) {
            0 -> if (f.done || fr >= tr.n - 1.5f) glNext(1)
            1 -> if (if (r != null) glA >= r.top - GL_TAIL else glEnd - glA <= 2.6f) glNext(2)
            else -> {
                val out = if (r != null) 31f else 15f
                if (f.done || fr >= (if (r != null) 46f else 40f) || (moving && fr >= out)) {
                    val sp = if (!moving) 0f else 3.8f
                    svx = 0f; svz = glDir * sp; P.spd = sp; f.y = Arena.ground(f.x, f.z, f.y + 0.2f)
                    glOn = false; P.st = St.LOCO; mmT = 0f; hold = if (moving) 0f else 0.5f
                    if (moving) resumeRun(6f, 0.45f)
                }
            }
        }
    }
    private fun glNext(ph: Int) {
        val f = P.f; val r = glRamp
        val before = f.y
        glPhase = ph; glT = t
        // a saída da rampa é amarrada ao pé dela; a pequena diferença some em um instante
        if (ph == 2 && r != null) { glDA = glA - (r.top - GL_TAIL); glA = r.top - GL_TAIL } else glDA = 0f
        glX = 0f; glOYaw = 0f
        val tr = ledgeTracks[glClip(ph)]!!
        glPrev = tr.data[2]
        glDY = before - (if (ph == 1) (if (r != null) r.top - glA + 0.12f + (if (glSit) 0.12f else 0f) else 0f) else glY(tr.data[1], tr.data[2], ph, 0f))
        playGs(glClip(ph), 0.15f, loop = ph == 1, speed = 1.1f)
    }

    // ---------- deslize ----------
    private val SL_IN = "T_Movement_Run_n_Slide_Start"; private val SL_LOOP = "T_Movement_Run_n_Slide_Loop"; private val SL_OUT = "T_Movement_Run_n_Slide_End"
    private val SL_TALL = 0.65f
    private val SL_RISE = "GS_Jump_F_Land_Sprint_Heavy_Lfoot"; private val SL_RISE_AT = 31f; private val SL_RISE_OUT = 52f
    private var slPk = false; private var slPhase = 0; private var slPrev = 0f; private var slV = 0f; private var slT = 0f

    /** há barra baixa por perto (um pouco atrás ou no caminho)? então ainda não dá para levantar */
    private fun lowAhead(back: Float, front: Float): Boolean {
        val f = P.f; val s = cos(slideYaw); val c = sin(slideYaw)
        var d = -back
        while (d <= front) {
            val x = f.x + c * d; val z = f.z + s * d
            if (Arena.boxes.any { it.solid && it.y0 > f.y + 0.3f && it.y0 < f.y + 1.6f && x > it.x0 - 0.25f && x < it.x1 + 0.25f && z > it.z0 - 0.05f && z < it.z1 + 0.05f }) return true
            d += 0.2f
        }
        return false
    }

    private fun slidePkTick(dt: Float) {
        val f = P.f
        f.yaw += M.angDiff(slideYaw, f.yaw) * min(1f, dt * 14f)
        if (slPhase < 3 && ledgeTracks[f.name] == null) { slPk = false; P.st = St.LOCO; return }
        var step = 0f
        when (slPhase) {
            // o deslize ganha velocidade na descida e vai perdendo devagar
            0 -> { step = slV * dt; if (f.time * 30f >= 19f) { slPhase = 1; slT = t; playGs(SL_LOOP, 0.12f, loop = true) } }
            1 -> {
                val under = lowAhead(1.0f, 4.4f)
                slV = max(if (under) 5.4f else 4.2f, slV - dt * 1.5f)
                step = slV * dt
                val keep = input.held[Btn.AGACHAR.ordinal] && slV > 4.4f
                if (t - slT > 0.12f && !keep && !under) { slPhase = 2; slT = t; P.f.liveNext = true; playGs(SL_OUT, 0.25f, speed = 0.72f) }
            }
            2 -> {
                // levantando: apoia a mão e sobe até o agachado, perdendo um pouco de embalo;
                // correndo, o pé planta e arranca (captura de aterrissagem agachada saindo em corrida)
                val go = stickMag() > 0.3f
                f.speed += (0.75f - f.speed) * min(1f, dt * 6f)
                slV = if (go) (if (slV > 3.6f) max(3.6f, slV - dt * 4f) else min(3.6f, slV + dt * 3f)) else max(0f, slV - dt * 11f)
                step = slV * dt
                if (go && f.time * 30f >= 7f && db?.tracks?.containsKey(SL_RISE) == true) {
                    slPhase = 3; slT = t; slPrev = SL_RISE_AT / 30f
                    P.f.liveNext = true; playGs(SL_RISE, 0.34f, at = slPrev)
                }
            }
            else -> {
                // o corpo anda junto com os pés da captura, acelerando da arrancada até a corrida
                val rt = db!!.tracks[SL_RISE]!!
                rt.at(slPrev, trk0); rt.at(f.time, trk); slPrev = f.time
                val d = max(0f, trk[2] - trk0[2])
                // entra suave a partir da velocidade que vinha
                val w = M.clamp((t - slT) / 0.2f, 0f, 1f)
                step = slV * dt * (1f - w) + d * w
                if (w >= 1f && dt > 0f) slV = M.clamp(d / dt, 0f, 6f)
            }
        }
        f.x += sin(slideYaw) * step; f.z += cos(slideYaw) * step
        P.spd = if (dt > 0f) step / dt else P.spd
        // bateu em algo no caminho: para ali
        val g = Arena.ground(f.x, f.z, f.y)
        if (f.y > g + 0.25f) { slPk = false; startFall(); return }
        f.y = g
        if (slPhase == 2) {
            val run = stickMag() > 0.3f
            if (f.done) slideEnd(run)
        } else if (slPhase == 3) {
            if (f.done || f.time * 30f >= SL_RISE_OUT || (stickMag() <= 0.3f && f.time * 30f >= 44f)) slideEnd(stickMag() > 0.3f)
        }
    }

    private fun slideEnd(run: Boolean) {
        slPk = false; P.spd = if (!run) 0f else M.clamp(slV, 3.8f, 5f)
        svx = sin(slideYaw) * P.spd; svz = cos(slideYaw) * P.spd
        P.st = St.LOCO; P.stT = t; mmT = 0f; hold = if (run) 0f else 0.2f; idleFor = 0f
        if (run) resumeRun(4f, 0.45f)
    }

    // ---------- barra de balanço ----------
    private val SWING = "T_Bar_Swing_Run"
    private var swingTrack: MTrack? = null
    fun loadBar(bytes: ByteArray) { val r = Bin(bytes); r.magic("NDK1"); repeat(r.i()) { val n = r.str(); val k = r.i(); swingTrack = MTrack(n, k, false, r.floats(k * 4)) } }
    /*
     * Pendurado de verdade: pula e agarra, fica parado, ganha balanço enquanto o analógico está empurrado
     * (como um pêndulo, pernas à frente na ida e atrás na volta) e solta na hora certa da ida.
     * O salto até a barra seguinte só alcança a vizinha e só com balanço forte.
     */
    private val BAR_IDLE = "P_Hanging_Idle"; private val BAR_SWING = "P_Hanging_Jump_F"; private val BAR_CATCH = "P_Hanging_Attach"; private val BAR_FLY = "P_Fly_Hanging_Jump_F"
    private enum class Bm { REACH, SETTLE, HANG, LEAP, FLY, LAND, MOVE, TOP }
    // andar pendurado, virar, subir agachado em cima da barra e voltar (capturas dos packs)
    private enum class Mv { SHIM_L, SHIM_R, TURN, UP, DOWN, WIND }
    private val MV_CLIP = mapOf(Mv.SHIM_L to "P_Hanging_Move_L", Mv.SHIM_R to "P_Hanging_Move_R", Mv.TURN to "P_Hanging_180_L",
        Mv.UP to "T_BarSwing_ForwardAcross_KipUp", Mv.DOWN to "T_BarSwing_ForwardAcross_KipUpIdle_To_HangingIdle", Mv.WIND to "T_BarSwing_ForwardAcross_KipUpIdle_JumpUpTo_NextBar")
    private val TOP_IDLE = "T_BarSwing_ForwardAcross_KipUp_Idle"; private val PERCH_JUMP = "T_Climb_LeapForward_fromSquat"
    private val PERCH_LEAN = 0f; private val PERCH_TOE = 0.08f; private val PERCH_SPREAD = 0f
    private val PERCH_Y = 0.05f; private val PERCH_HIP = 0.4f
    private var mv = Mv.UP; private var mvTo: Bar? = null; private var mvLock = false
    private var pend = 0; private var pendT = 0f      // botão apertado no meio de um movimento: vale assim que der
    private var mvYaw = 0f; private var mvPrevYaw = 0f; private var mvBody = 0f; private var mvT = 0f
    private val mvO = FloatArray(3); private val mvErr = FloatArray(3); private val mvTrk = FloatArray(4); private val mvHand = FloatArray(3)
    private val wHip = FloatArray(3); private var wHipY1 = 0f; private var wVy = 0f; private var wDt = 0.016f
    private var leapV = 0; private var leapFrom: Bar? = null; private var leapVy1 = -2.8f; private var leapVz1 = 0f
    // salto solto da barra: capturas do pack (soltura, queda, aterrissagem e o mortal)
    private val BF_JUMP = "T_BarSwing_ForwardAcross_SwingJump"; private val BF_FALL = "T_BarSwing_ForwardAcross_SwingJump_FallingLoop"
    private val BF_LAND = "T_BarSwing_ForwardAcross_SwingJump_Fall_Landing"; private val BF_FLIP = "T_Movement_FrontFlipJump_fromRuntoRun"
    private var bfY = 0f; private var bfZ = 0f; private var bfVy = 0f; private var bfVz = 0f; private var bfWant = false; private var bfFlip = false; private var bfRun = false
    private var bfPY = 0f; private var bfPZ = 0f; private var bfVy0 = 0f; private var bfVz0 = 0f
    private var bfA0 = 0f; private var bfW0 = 0f; private var bfPA = 0f
    private var barM = Bm.HANG; private var bar: Bar? = null; private var barDir = 1f
    private var barClip = ""; private var barFr = 0f; private var barFr0 = 0f; private var barEnd = 0f
    private var barT0 = 0f; private var barDur = 0.5f; private val barFrom = FloatArray(3); private var barArc = 0f
    private var barPhase = 0f; private var barAmp = 0f; private var barLet = false; private var barNext = false; private var barX = 0f
    private var barWant = 0f; private var barFree = 0f; private var barFreeT = 0f
    private val barOff = FloatArray(3); private var barPow = 0f
    // voo: de onde o quadril sai, com que velocidade, e onde chega
    private var flyY0 = 0f; private var flyZ0 = 0f; private var flyVz = 0f; private var flyVy = 0f; private var flyY1 = 0f; private var flyZ1 = 0f
    private var flyL0 = 0f; private var flyL1 = 0f; private val handTmp = FloatArray(3)
    private val SWING_T = 1.6f          // vai e volta parado
    private val LET_T = 1.15f           // vai e volta quando está pegando embalo para saltar
    private val SW_BACK = 7f; private val SW_FRONT = 17f   // quadros da captura: pernas atrás / pernas à frente
    private val CATCH_FR = 9f
    private val SWING_ANG = 0.72f       // abertura do pêndulo (rad)
    private val LEGS = 0.5f             // quanto das pernas da captura entra no balanço
    private val SWING_BOOST = 0.24f     // abertura a mais no embalo que antecede o salto
    private val CATCH_ANG = -0.56f      // chega na barra seguinte com o corpo atrás dela
    private val LEG_SWING = 0.5f
    private val UP_ANG = -0.12f; private val UP_CATCH = 5.2f
    private val FLY_CATCH = 8.5f        // quadro da captura em que as mãos fecham na barra

    private fun barUnder(x: Float, z: Float, dir: Float, near: Float, far: Float) =
        course.bars.filter { abs(x - it.x) < it.half - 0.3f && abs(it.y - Bar.HEIGHT) < 0.1f && (it.z - z) * dir in near..far }.minByOrNull { abs(it.z - z) }

    /** PULAR perto de uma barra: salta e se pendura nela */
    private fun trySwing(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || !f.has(BAR_SWING) || !f.has(BAR_IDLE) || abs(cos(f.yaw)) < 0.7f || abs(f.y) > 0.3f) return false
        val dir = if (cos(f.yaw) > 0f) 1f else -1f
        val run = P.spd >= 2.5f
        val b = barUnder(f.x, f.z, dir, if (run) -0.4f else -1.0f, if (run) 2.3f else 1.0f)
        if (b == null) {
            // apertou um pouco cedo na corrida: guarda o comando
            if (run && stickMag() > 0.3f && barUnder(f.x, f.z, dir, 2.3f, 3.8f) != null) { barWant = t + 0.4f; return true }
            return false
        }
        barWant = 0f; barDir = dir
        // correndo: salto que chega balançando; parado: pulo curto direto para a posição pendurada
        if (run) reachBar(b, BAR_CATCH, 0f, 0.42f, 0.28f) else reachBar(b, BAR_IDLE, 0f, 0.5f, 0.16f)
        return true
    }

    private fun barSet(clip: String, fr: Float, fade: Float) {
        val f = P.f
        barClip = clip; barFr = fr
        f.playInPlace(clip, null, fade, clip == BAR_IDLE, if (clip == BAR_IDLE) 1f else 0f, fr / 30f)
    }

    /** voo até a barra: o clipe vai do quadro [from] até o quadro em que as mãos chegam nela */
    private fun reachBar(b: Bar, clip: String, from: Float, dur: Float, arc: Float) {
        val f = P.f
        val fromGround = P.st == St.LOCO
        bar = b; barM = Bm.REACH; pend = 0; mvLock = false; f.anchorFoot = 0f; f.perchW = 0f; f.gripSpread = 0f; f.legSwing = 0f; barT0 = t; barDur = dur; barArc = arc; barLet = false; barNext = false; barFree = 0f
        barFr0 = from; barEnd = if (clip == BAR_IDLE) 0f else CATCH_FR; barClip = clip; barFr = from
        barFrom[0] = f.x; barFrom[1] = f.y; barFrom[2] = f.z; barX = M.clamp(f.x, b.x - b.half + 0.4f, b.x + b.half - 0.4f)
        P.set(St.SWING, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        f.yaw = if (barDir > 0f) 0f else PI.toFloat(); f.gripFlat = false; f.gripW = 0f; f.footW = 0f; f.anchorW = 0f; f.bodyW = 0f; f.tilt = 0f; f.flip = 0f; f.pinW = 0f; barPow = 0f
        f.handsAt(clip, barEnd / 30f, barOff)
        val jump = firstOf("GS_Jump_F_Start_Stand_${foot()}")
        if (fromGround && clip == BAR_IDLE && jump != null) playGs(jump, 0.1f, speed = 1.2f, at = max(0f, (gs[jump]?.takeoff ?: 0.4f) - 0.14f))
        else barSet(clip, from, if (fromGround) 0.16f else 0.2f)
        P.invulnFrom = t; P.invulnTo = t + 2.5f
        audio.whoosh()
    }

    private fun nextBar(b: Bar) = course.bars.filter { abs(barX - it.x) < it.half - 0.3f && abs(it.y - b.y) < 0.1f && (it.z - b.z - barDir * 0.5f) * barDir in 0.5f..5.5f }.minByOrNull { abs(it.z - b.z) }
    /** barra logo acima (up = 1) ou logo abaixo (up = -1) desta */
    private fun stacked(b: Bar, up: Float) = course.bars.filter { abs(it.z - b.z) < 0.2f && abs(barX - it.x) < it.half - 0.3f && (it.y - b.y) * up in 2.0f..2.8f }.minByOrNull { abs(it.y - b.y) }
    /** analógico empurrado para a frente: segue direto para a próxima barra */
    private fun pushingOn() = stickMag() > 0.5f && cos(M.angDiff(stickYaw(), P.f.yaw)) > 0.5f

    /** pêndulo: quadro da captura para esta fase (0 = atrás, começando a ida) */
    private fun swingFr(phase: Float) = M.lerp(SW_BACK, SW_FRONT, 0.5f - 0.5f * cos(phase))
    private fun swingAngle(phase: Float, amp: Float) = -cos(phase) * amp * (SWING_ANG + SWING_BOOST * barPow)

    private fun swingPose(phase: Float, amp: Float) {
        val f = P.f
        if (f.name != BAR_SWING) barSet(BAR_SWING, swingFr(phase), 0.5f)
        barFr = swingFr(phase); f.time = barFr / 30f
        f.mix = BAR_IDLE; f.mixW = 1f - LEGS * M.smooth(amp)
    }

    private fun hangAt(phase: Float, amp: Float) {
        barM = Bm.HANG; barPhase = phase; barAmp = amp; barT0 = t
        swingPose(phase, amp)
        P.f.bodyAng = swingAngle(phase, amp)
    }

    /**
     * Solta no fim da ida e se joga: o quadril descreve um arco até a barra seguinte, o corpo encolhe as pernas,
     * estica os braços à frente, agarra por cima e já continua balançando com o mesmo embalo.
     */
    private fun leapBar(next: Bar, vert: Int = 0) {
        val f = P.f
        leapV = vert; leapFrom = bar; if (vert <= 0) f.anchorFoot = 0f; f.perchW = 0f; f.gripSpread = 0f; f.legSwing = 0f; f.yaw = if (barDir > 0f) 0f else PI.toFloat()
        f.bone("Hips", boneTmp); flyY0 = boneTmp[1]; flyZ0 = boneTmp[2]
        if (vert > 0 && mv == Mv.WIND) flyY0 += wVy * wDt     // a pose lida tem um quadro de atraso: o quadril já subiu mais um passo
        flyL0 = f.bodyApplied; barFrom[0] = f.x
        bar = next; barM = Bm.LEAP; barT0 = t; barLet = false; barNext = false
        barX = M.clamp(f.x, next.x - next.half + 0.4f, next.x + next.half - 0.4f)
        // onde o quadril precisa estar quando as mãos fecharem na barra
        val sk = f.skel
        f.handsAt(BAR_FLY, (if (vert > 0) UP_CATCH else FLY_CATCH) / 30f, barOff)
        sk.local(sk.md.node("Hips"), handTmp)
        val dy = handTmp[1] - barOff[1]; val dz = handTmp[2] - barOff[2]
        val len = hypot(dy, dz); val natural = atan2(dz, -dy)
        val ang = if (vert > 0) UP_ANG else CATCH_ANG       // para cima o corpo chega quase reto embaixo da barra
        flyL1 = ang - natural
        flyY1 = next.y - len * cos(ang); flyZ1 = next.z + barDir * len * sin(ang)
        if (vert == 0) {
            barDur = M.clamp(abs(flyZ1 - flyZ0) / 6.4f, 0.5f, 0.66f)
            flyVz = (flyZ1 - flyZ0) / barDur * 1.12f          // sai forte e vai freando de leve
            flyVy = 2.6f; leapVz1 = (flyZ1 - flyZ0) / barDur * 0.8f; leapVy1 = -2.8f
        } else if (vert > 0) {      // para a barra de cima: impulso forte que vai morrendo, o corpo passa por trás dela
            barDur = 0.5f
            flyVz = (flyZ1 - flyZ0) / barDur * 1.1f; leapVz1 = 0f
            flyVy = max((flyY1 - flyY0) / barDur * 2.0f, min(wVy, 3.2f)); leapVy1 = (flyY1 - flyY0) / barDur * 0.2f
        } else {                    // para a de baixo: joga o quadril para trás e cai acelerando até agarrar
            barDur = 0.6f
            flyVz = (flyZ1 - flyZ0) / barDur * 2.4f; leapVz1 = 0f
            flyVy = 0.6f; leapVy1 = (flyY1 - flyY0) / barDur * 1.7f
        }
        P.invulnFrom = t; P.invulnTo = t + 2.5f
        audio.whoosh()
    }

    private fun swingTick(moving: Boolean, dt: Float) {
        val f = P.f; val b = bar
        if (barM != Bm.LEAP && f.legSwing != 0f) f.legSwing *= exp(-dt * 7f)
        if (b == null) { P.st = St.LOCO; f.anchorW = 0f; f.bodyW = 0f; return }
        f.gripY = b.y; f.gripZ = b.z; f.anchorY = b.y; f.anchorZ = b.z
        when (barM) {
            Bm.REACH -> {
                val u = M.clamp((t - barT0) / barDur, 0f, 1f)
                if (barClip == BAR_IDLE) { if (f.name != BAR_IDLE && u > 0.3f) barSet(BAR_IDLE, 0f, barDur * 0.6f) }
                else { barFr = M.lerp(barFr0, barEnd, u); f.time = barFr / 30f }
                val e = M.smooth(u)
                val ty = b.y - barOff[1]; val tz = b.z - barDir * barOff[2]
                val running = barClip != BAR_IDLE
                f.x = M.lerp(barFrom[0], barX, e); f.z = M.lerp(barFrom[2], tz, if (running) u else e)
                f.y = M.lerp(barFrom[1], ty, e) + barArc * 4f * u * (1f - u)
                f.gripW = M.smooth(M.clamp((u - 0.7f) / 0.3f, 0f, 1f))
                f.anchorW = M.smooth(M.clamp((u - 0.8f) / 0.2f, 0f, 1f))
                if (u >= 1f) {
                    f.gripW = 1f; f.anchorW = 1f; audio.whoosh()
                    if (barClip == BAR_IDLE) hangAt(0f, 0f) else barM = Bm.SETTLE
                }
            }
            Bm.SETTLE -> {
                // agarrou correndo: o corpo passa por baixo da barra e segue no embalo
                f.x = barX; f.gripW = 1f; f.anchorW = 1f
                barFr += dt * 30f; f.time = barFr / 30f
                val more = nextBar(b) != null && (barNext || pushingOn())
                if (pend != 0 && !more && barFr >= 10f) { hangAt(PI.toFloat() * 0.8f, 0.5f); runPending() }
                else if (more && barFr >= 11f) { hangAt(PI.toFloat() * 0.4f, 0.9f); barNext = false; barLet = true }
                else if (barFr >= 10f) hangAt(1.16f, 0.7f)   // pernas da captura estão atrás e paradas (quadro 10): o pêndulo começa daí, mesma pose e velocidade zero
            }
            Bm.HANG -> {
                // pêndulo: o analógico dá impulso; sem ele o balanço vai morrendo
                // com outra barra à frente ele pega embalo sozinho para alcançar; solto no ar, a força é a do balanço
                val next = nextBar(b)
                val reachOn = barLet && next != null
                // para a frente pega embalo; para os lados ou para trás o balanço morre e ele anda ou vira
                val sd = barStick(); val pump = sd == 1
                if (sd != 4) mvLock = false
                // para os lados anda e para baixo vira na mesma hora, mesmo no meio do balanço
                if (!barLet) {
                    if (sd == 4 && !mvLock) { mvLock = true; if (startMove(Mv.TURN)) return }
                    if ((sd == 2 || sd == 3) && startMove(if (sd == 2) Mv.SHIM_L else Mv.SHIM_R)) return
                }
                barAmp = M.clamp(barAmp + dt * (if (reachOn) 1.1f else if (pump) 0.7f else if (barLet) 0f else -0.55f), 0f, 1f)
                val before = barPhase
                barPow = M.lerp(barPow, if (reachOn) 1f else if (barAmp > 0.97f && next == null) 1f else 0f, min(1f, dt * 2.5f))
                if (barAmp < 0.02f && !pump) barPhase = 0f
                else barPhase = (barPhase + dt * 2f * PI.toFloat() / (if (reachOn) LET_T else SWING_T)) % (2f * PI.toFloat())
                swingPose(barPhase, barAmp)
                f.bodyAng = swingAngle(barPhase, barAmp); f.bodyW = min(1f, f.bodyW + dt / 0.3f)
                f.x = barX; f.gripW = 1f; f.anchorW = min(1f, f.anchorW + dt / 0.28f)
                // solta na ida, quando o corpo já está à frente
                val p = PI.toFloat()
                val front = barPhase in p * 0.72f..p * 0.98f && before < barPhase
                // para o salto solto, larga um pouco antes do fim da ida, com o corpo ainda ganhando a frente
                val go = barPhase in p * 0.64f..p * 0.9f && before < barPhase
                // velocidade atual do quadril: o voo parte dela, sem tranco
                f.bone("Hips", boneTmp)
                if (dt > 0f) { bfVy0 = (boneTmp[1] - bfPY) / dt; bfVz0 = (boneTmp[2] - bfPZ) * barDir / dt }
                bfPY = boneTmp[1]; bfPZ = boneTmp[2]
                if (dt > 0f) bfW0 = (f.bodyApplied - bfPA) / dt
                bfPA = f.bodyApplied
                if (reachOn) { if (barAmp >= 0.6f && f.bodyW >= 1f && front) leapBar(next!!) }
                else if (barLet && (barAmp < 0.2f || (f.bodyW >= 1f && go))) flyOff()
            }
            Bm.MOVE -> moveTick(dt)
            Bm.TOP -> { f.x = barX; f.gripY = b.y; f.gripZ = b.z; f.anchorY = b.y; f.anchorZ = b.z; f.gripW = 1f; f.anchorW = 1f; f.anchorFoot = 0f; f.perchLean = 0f; f.perchW = 0f; f.gripSpread = 0f; f.bodyW = 0f; f.legSwing = 0.11f * sin(t * 1.7f) + 0.05f * sin(t * 0.83f + 1.3f) }
            Bm.FLY -> flyTick(dt)
            Bm.LAND -> flyLandTick(dt)
            Bm.LEAP -> {
                val u = M.clamp((t - barT0) / barDur, 0f, 1f)
                if (u > 0f) f.anchorFoot = 0f; f.perchW = 0f; f.gripSpread = 0f; f.legSwing = 0f
                if (f.name != BAR_FLY) { barSet(BAR_FLY, if (leapV < 0) 5.6f else 3f, if (leapV < 0) 0.24f else if (leapV > 0) 0.25f else 0.17f); if (leapV <= 0) f.mix = null }
                // encolhe, abre os braços à frente e estica para agarrar
                barFr = if (leapV < 0) M.lerp(5.6f, FLY_CATCH, M.smooth(u)) else if (leapV > 0) (if (u < 0.45f) M.lerp(3f, 4.4f, M.smooth(u / 0.45f)) else M.lerp(4.4f, UP_CATCH, M.smooth((u - 0.45f) / 0.55f))) else if (u < 0.22f) M.lerp(3f, 3.8f, u / 0.22f) else if (u < 0.7f) M.lerp(3.8f, 6.4f, (u - 0.22f) / 0.48f) else M.lerp(6.4f, FLY_CATCH, (u - 0.7f) / 0.3f)
                f.time = barFr / 30f
                // arco: sai para cima e para a frente e cai por cima da barra
                val u2 = u * u; val u3 = u2 * u
                val h0 = 2f * u3 - 3f * u2 + 1f; val h1 = u3 - 2f * u2 + u; val h2 = -2f * u3 + 3f * u2; val h3 = u3 - u2
                val vz1 = leapVz1; val vy1 = leapVy1
                f.pinZ = h0 * flyZ0 + h1 * barDur * flyVz + h2 * flyZ1 + h3 * barDur * vz1
                f.pinY = h0 * flyY0 + h1 * barDur * flyVy + h2 * flyY1 + h3 * barDur * vy1 + (if (leapV == 0) 0.2f * 16f * u2 * (1f - u) * (1f - u) else 0f)
                f.legSwing = LEG_SWING * sin(u * PI.toFloat() * 1.25f) * (if (leapV < 0) -0.6f else 1f)
                f.pinW = 1f; f.bodyW = 0f; f.gripW = M.smooth(M.clamp((u - 0.74f) / 0.26f, 0f, 1f))
                f.flip = M.lerp(flyL0, flyL1, M.smooth(M.clamp(u / 0.85f, 0f, 1f)))
                f.anchorW = M.smooth(M.clamp((u - 0.84f) / 0.16f, 0f, 1f))
                // as mãos soltam a barra de onde saiu aos poucos, sem estalo
                val old = leapFrom
                if (leapV < 0 && old != null && u < 0.14f) { val k = 1f - u / 0.14f; f.gripY = old.y; f.gripZ = old.z; f.anchorY = old.y; f.anchorZ = old.z; f.gripW = M.smooth(k); if (leapV < 0) f.anchorW = M.smooth(k) }
                f.x = M.lerp(barFrom[0], barX, M.smooth(u)); f.z = f.pinZ; f.y = f.pinY - 1f
                if (u >= 1f) {
                    f.gripW = 1f; f.anchorW = 1f; f.pinW = 0f; f.flip = 0f; audio.whoosh()
                    val more = nextBar(b) != null && (barNext || pushingOn())
                    barNext = false; barLet = more; barPow = if (more) 0.85f else 0.45f
                    // continua a ida a partir do ângulo em que chegou
                    var amp = 1f
                    if (leapV != 0) { barLet = false; barPow = 0f; amp = if (leapV > 0) 0.3f else 0.85f }
                    val ph = acos(M.clamp(-(if (leapV > 0) UP_ANG else CATCH_ANG) / (amp * (SWING_ANG + SWING_BOOST * barPow)), -1f, 1f))
                    hangAt(ph, amp); f.bodyW = 1f
                    if (!barLet) runPending()
                }
            }
        }
    }

    /*
     * Sem outra barra à frente: solta no fim da ida e voa. A distância e a altura acompanham o tamanho do balanço;
     * PULAR de novo no ar dá um mortal. O quadril segue a parábola e as capturas cuidam do corpo.
     */
    private fun flyOff(perch: Boolean = false) {
        val f = P.f; f.anchorFoot = 0f; f.perchW = 0f; f.gripSpread = 0f; f.legSwing = 0f
        var kick = false
        bar?.let { b0 -> if (!perch) course.windows.firstOrNull { it.kind == 2 && it.glass?.visible == true && (it.z - b0.z) * barDir in 1f..6f && abs(it.x - barX) < it.half + 0.5f }?.let { shatter(it); kick = true } }
        if (!f.has(BF_JUMP) || !f.has(BF_FLIP) || !ledgeTracks.containsKey(BF_JUMP)) { leaveBar(4.4f, 1.8f, "Sprint"); return }
        val k = M.clamp((barAmp - 0.1f) / 0.9f, 0f, 1f).pow(1.25f)
        f.bone("Hips", boneTmp); bfY = boneTmp[1]; bfZ = boneTmp[2]
        bfVz = if (perch) 3.6f else 1.3f + 5.5f * k; bfVy = if (perch) 2.8f else 0.5f + 4.4f * k
        if (kick) { bfVz = max(bfVz, 5.4f); bfVy = max(bfVy, 1.2f) }
        bfTop = bfY; bfWant = barNext; bfFlip = false; barNext = false; barLet = false; barM = Bm.FLY; barT0 = t
        // o corpo continua girando como vinha no balanço e vai se aprumando
        bfA0 = f.bodyApplied; bfW0 = M.clamp(bfW0, -7f, 7f); f.tiltHeld = true
        f.tilt = bfA0; f.mix = null; f.gripW = 0f; f.anchorW = 0f; f.bodyW = 0f; f.flip = 0f
        // a soltura dura até o alto do arco
        val rise = max(0.28f, bfVy / 9f)
        if (perch) { bfVy0 = bfVy; bfVz0 = bfVz; bfW0 = 0f; playGs(BF_JUMP, 0.2f, speed = 1.0f, at = 4f / 30f) }
        else playGs(BF_JUMP, 0.26f, speed = M.clamp(10f / 30f / rise, 0.55f, 1.2f), at = 4f / 30f)
        f.pinW = 1f; f.pinY = bfY; f.pinZ = bfZ
        P.invulnFrom = t; P.invulnTo = t + 2.5f
        audio.whoosh()
    }

    private fun flyTick(dt: Float) {
        val f = P.f
        bfVy -= 9f * dt
        // nos primeiros instantes passa da velocidade do balanço para a do voo
        val ramp = M.smooth(M.clamp((t - barT0) / 0.2f, 0f, 1f))
        bfY += M.lerp(bfVy0, bfVy, ramp) * dt; bfTop = max(bfTop, bfY)
        // bateu em alguma coisa: perde o avanço e cai ali
        val ax = bfZ + barDir * 0.4f
        if (Arena.boxes.any { it.solid && f.x > it.x0 && f.x < it.x1 && ax > it.z0 && ax < it.z1 && bfY - 0.35f < it.h && bfY + 0.4f > it.y0 }) bfVz = 0f
        bfZ += barDir * M.lerp(min(bfVz0, bfVz), bfVz, ramp) * dt
        val g = Arena.ground(f.x, bfZ, bfY - 0.75f)
        val fr = f.time * 30f
        val tau = t - barT0
        f.tilt = (bfA0 + (bfW0 + 8f * bfA0) * tau) * exp(-8f * tau)
        if (bfWant && !bfFlip && t - barT0 > 0.08f) {
            bfWant = false; bfFlip = true
            // o giro precisa de um tempo mínimo no ar: se o salto é curto, ganha um pouco de altura
            val drop = bfY - (g + HIP_LAND)
            var left = (bfVy + sqrt(max(0f, bfVy * bfVy + 18f * drop))) / 9f
            if (left < 0.68f) { left = 0.68f; bfVy = (4.5f * left * left - drop) / left }
            playGs(BF_FLIP, 0.22f, speed = M.clamp(16f / 30f / (left - 0.08f), 0.65f, 1.15f), at = 10f / 30f)
            audio.whoosh()
        } else if (!bfFlip && (f.name == BF_JUMP && fr >= 14f || f.name == PERCH_JUMP && fr >= 20f)) playGs(BF_FALL, 0.4f, loop = true)
        else if (bfFlip && f.name == BF_FLIP && fr >= 25f) {
            if (bfY - g > HIP_LAND + 0.35f) playGs(BF_FALL, 0.3f, loop = true) else f.speed = 0.15f
        }
        f.pinW = 1f; f.pinY = bfY; f.pinZ = bfZ
        f.z = bfZ; f.y = max(g, bfY - 0.95f); f.x = barX
        // saltando da barra para uma parede/laje à frente: agarra a beirada no ar (descendo, com os pés um pouco abaixo do topo)
        if (bfVy < 1.5f && t - barT0 > 0.25f) {
            val yawB = if (barDir > 0f) 0f else PI.toFloat()
            val oy = f.yaw; f.yaw = yawB
            val ok = tryAirClimb(1.6f, 0.15f, 2.0f) {
                f.pinW = 0f; f.tilt = 0f; f.tiltHeld = false; f.mix = null; f.bodyW = 0f; f.flip = 0f; f.gripW = 0f; f.anchorW = 0f
                bar = null; barFreeT = t; barM = Bm.LAND; svx = 0f; svz = 0f; P.spd = 0f
            }
            if (ok) return
            f.yaw = oy
        }
        if (bfVy < 0f && bfY <= g + HIP_LAND && bfTop - HIP_LAND - g > BIG_FALL) {
            // caiu de muito alto: amortece rolando, como em qualquer queda grande
            f.y = g; f.pinW = 0f; f.tilt = 0f; f.tiltHeld = false; f.mix = null; f.bodyW = 0f; f.flip = 0f
            bar = null; barFreeT = t; svx = 0f; svz = barDir * max(bfVz, 3.2f); P.spd = hypot(svx, svz)
            airKind = "Sprint"; airDir = "F"; P.set(St.AIR, t); airPhase = 1; peakY = bfTop - HIP_LAND
            audio.hit(true); land(g); return
        }
        if (bfVy < 0f && bfY <= g + HIP_LAND) {
            f.y = g; f.pinW = 0f; f.tilt = 0f; f.tiltHeld = false; barM = Bm.LAND; barT0 = t; audio.hit(false)
            bfRun = pushingOn()
            if (bfRun) playGs(BF_FLIP, 0.16f, speed = 1.1f, at = 26f / 30f)
            else { bfVz = min(bfVz * 0.45f, 2.2f); playGs(BF_LAND, 0.14f, speed = 1.25f) }
            shake = max(shake, 0.25f + 0.05f * max(0f, -bfVy - 3f))
        }
    }
    private val HIP_LAND = 0.9f

    private fun flyLandTick(dt: Float) {
        val f = P.f; val fr = f.time * 30f
        bfVz = if (bfRun) M.lerp(bfVz, 5.4f, min(1f, dt * 5f)) else max(0f, bfVz - dt * 5.5f)
        val nz = f.z + barDir * bfVz * dt
        if (Arena.ground(f.x, nz, f.y) <= f.y + 0.2f) f.z = nz else bfVz = 0f
        val g = Arena.ground(f.x, f.z, f.y)
        if (f.y > g + 0.3f) { bar = null; f.pinW = 0f; P.spd = bfVz; svx = 0f; svz = barDir * bfVz; startFall(); return }
        f.y = g
        // quem empurra o analógico no meio da aterrissagem já sai correndo
        val go = if (bfRun) fr >= 35f else (fr >= 12f && pushingOn())
        if (go || (!bfRun && (fr >= 31f || f.done)) || (bfRun && f.done)) {
            val run = go
            bar = null; barFreeT = t
            P.spd = if (run) M.clamp(bfVz, 3.8f, 5.4f) else 0f
            svx = 0f; svz = barDir * P.spd
            P.st = St.LOCO; P.stT = t; mmT = 0f; hold = if (run) 0f else 0.35f; idleFor = 0f
            if (run) resumeRun(if (bfRun) 3f else 6f, 0.42f)
        }
    }

    /** sai da barra mantendo o corpo onde está: o root vai para baixo do quadril e a inclinação some no ar */
    private fun leaveBar(speed: Float, up: Float, kind: String) {
        val f = P.f
        f.bone("Hips", boneTmp)
        f.y = boneTmp[1] - 0.95f; f.z = boneTmp[2]; f.out.hips[1] = 0.95f; f.out.hips[2] = 0f
        f.tilt = f.bodyApplied
        svx = sin(f.yaw) * speed; svz = cos(f.yaw) * speed; P.spd = speed
        airKind = kind; airDir = "F"; bar = null; barFree = 0f; barFreeT = t
        f.mix = null; f.gripW = 0f; f.anchorW = 0f; f.anchorFoot = 0f; f.perchW = 0f; f.gripSpread = 0f; f.legSwing = 0f; f.bodyW = 0f; f.flip = 0f; f.pinW = 0f; pend = 0
        P.set(St.AIR, t); airPhase = 1; vy = up; peakY = f.y; idleFor = 0f
        playGs("GS_Jump_Loop_Fall", 0.34f, loop = true)
    }

    /** analógico como aparece na tela: 0 solto, 1 cima, 2 esquerda do personagem, 3 direita, 4 baixo */
    private fun barStick(): Int {
        if (stickMag() < 0.35f) return 0
        val x = input.stickX; val y = input.stickY
        if (y > abs(x)) return 1
        if (-y > abs(x)) return 4
        val behind = cos(camFwd() - P.f.yaw) >= 0f
        return if ((x < 0f) == behind) 2 else 3
    }

    private fun startMove(k: Mv, fade: Float = 0.2f): Boolean {
        val f = P.f; val b = bar ?: return false
        val n = MV_CLIP.getValue(k); val tr = ledgeTracks[n] ?: return false
        if (!f.has(n)) return false
        if (k == Mv.SHIM_L || k == Mv.SHIM_R) {
            val nx = barX + barDir * tr.data[(tr.n - 1) * 4]
            if (abs(nx - b.x) > b.half - 0.35f && abs(nx - b.x) > abs(barX - b.x)) return false
        }
        mv = k; mvT = 0f; mvYaw = if (barDir > 0f) 0f else PI.toFloat(); mvPrevYaw = mvYaw; mvBody = f.bodyW
        val last = tr.n - 1
        // o root só serve para a câmera acompanhar: quem segura o corpo é a âncora (mãos ou pés na barra)
        f.handsAt(n, 0f, mvHand)
        mvO[0] = barX; mvO[1] = b.y - mvHand[1]; mvO[2] = b.z - barDir * mvHand[2]
        mvErr[0] = 0f; mvErr[1] = 0f; mvErr[2] = 0f
        if (k == Mv.TURN) {
            f.handsAt(n, last / 30f, mvHand)
            val c = cos(mvYaw); val sn = sin(mvYaw); val ex = tr.data[last * 4]; val ez = tr.data[last * 4 + 2]
            mvErr[0] = -(c * ex + sn * ez); mvErr[2] = b.z + barDir * mvHand[2] - (mvO[2] - sn * ex + c * ez)
        }
        barM = Bm.MOVE; barLet = false; barNext = false; barAmp = 0f; barPow = 0f
        f.mix = null
        val from = 0f
        f.playInPlace(n, null, fade, false, 0f, from)
        if (k != Mv.SHIM_L && k != Mv.SHIM_R) audio.whoosh()
        return true
    }

    private fun moveTick(dt: Float) {
        val f = P.f; val b = bar ?: return
        val n = MV_CLIP.getValue(mv); val tr = ledgeTracks[n] ?: return
        val dur = (tr.n - 1) / 30f
        val speed = when (mv) { Mv.SHIM_L, Mv.SHIM_R -> 1.15f; Mv.TURN -> 1.45f; Mv.UP -> 1.0f; Mv.DOWN -> 1.0f; Mv.WIND -> 1.2f }
        mvT += dt * speed
        val now = min(dur, mvT)
        f.time = now; val fr = now * 30f; val u = now / dur
        tr.at(now, mvTrk)
        fun ramp(a: Float, z: Float) = M.smooth(M.clamp((fr - a) / (z - a), 0f, 1f))
        val c = cos(mvYaw); val sn = sin(mvYaw)
        run {
            val e = if (mv == Mv.TURN) M.smooth(u) else 0f
            f.x = mvO[0] + c * mvTrk[0] + sn * mvTrk[2] + mvErr[0] * e
            f.y = mvO[1] + mvTrk[1]
            f.z = mvO[2] - sn * mvTrk[0] + c * mvTrk[2] + mvErr[2] * e
            f.yaw = mvYaw + mvTrk[3]
            camYaw += M.angDiff(f.yaw, mvPrevYaw); mvPrevYaw = f.yaw
        }
        f.bodyW = mvBody * max(0f, 1f - mvT / 0.22f)
        if (mv == Mv.WIND) { f.bone("Hips", wHip); if (mvT > dt * 1.5f && dt > 0f) { wVy = (wHip[1] - wHipY1) / dt; wDt = dt }; wHipY1 = wHip[1] }
        // preso à barra pelas mãos; ao subir, o apoio passa para os pés
        val upJump = mv == Mv.WIND && (mvTo?.y ?: 0f) > b.y + 1f
        val foot = 0f
        f.gripY = b.y; f.gripZ = b.z; f.anchorY = b.y + PERCH_Y * foot; f.anchorZ = b.z; f.anchorW = if (mv == Mv.WIND) 0f else 1f; f.anchorFoot = foot
        f.perchLean = PERCH_LEAN; f.perchW = 0f; f.perchY = b.y + PERCH_TOE; f.perchZ = b.z + barDir * 0.06f; f.gripSpread = PERCH_SPREAD * foot
        f.gripOne = if (mv == Mv.WIND) "Left" else null
        f.gripW = when (mv) { Mv.WIND -> 1f - ramp(8f, 12.9f); else -> 1f }
        val shim = mv == Mv.SHIM_L || mv == Mv.SHIM_R
        // movimentos se emendam: um comando novo corta o final do que está em andamento
        val done = when (mv) {
            Mv.DOWN -> mvT >= dur - 3f / 30f
            Mv.WIND -> fr >= 13f
            Mv.UP -> mvT >= dur || (pend != 0 && fr >= 41f)
            Mv.TURN -> mvT >= dur || (pend != 0 && fr >= 27f)
            else -> mvT >= dur || (fr >= 15f && (pend != 0 || barStick() != (if (mv == Mv.SHIM_L) 2 else 3)))
        }
        if (shim) barX = M.clamp(f.x, b.x - b.half + 0.35f, b.x + b.half - 0.35f)
        if (!done) return
        when (mv) {
            Mv.UP -> { barM = Bm.TOP; f.playInPlace(TOP_IDLE, null, 0.18f, true, 1f, 0f); runPending() }
            Mv.WIND -> { f.gripOne = null; val to = mvTo ?: b; leapBar(to, if (to.y > b.y + 1f) 1 else 0) }
            else -> {
                if (mv == Mv.TURN) { barDir = -barDir; f.yaw = if (barDir > 0f) 0f else PI.toFloat() }
                f.x = barX
                if (shim && pend == 0 && barStick() == (if (mv == Mv.SHIM_L) 2 else 3) && startMove(mv, 0.1f)) return
                hangAt(0f, 0f); f.bodyW = 0f
                runPending()
            }
        }
    }

    private fun runPending() {
        val k = pend; pend = 0
        if (k != 0 && t - pendT < 1.2f) { if (k == 1) barPress() else dropBar() }
    }

    /** PULAR agachado em cima da barra: para a de cima; empurrando para a frente (ou sem outra em cima), para a da frente */
    private fun jumpFromTop() {
        val b = bar ?: return
        val up = stacked(b, 1f); val fwd = nextBar(b)
        val to = if (barStick() == 1 && fwd != null) fwd else up ?: fwd
        if (to != null) { mvTo = to; startMove(Mv.WIND, 0.1f) } else flyOff(true)
    }

    private fun barPress() {
        if (barM == Bm.TOP) { jumpFromTop(); return }
        if (barM == Bm.HANG && !barLet) {
            // empurrando para a frente: pega embalo e salta; sem isso, sobe na barra (kip-up)
            if (barStick() == 1) { barLet = true; return }
            if (startMove(Mv.UP)) return
        }
        if (barM == Bm.MOVE || barM == Bm.LEAP || ((barM == Bm.REACH || barM == Bm.SETTLE) && barStick() != 1)) { pend = 1; pendT = t; return }
        if (barM == Bm.FLY) { if (!bfFlip) bfWant = true; return }
        if (barM == Bm.LAND) return
        // apertando de novo antes de soltar, o mortal já fica pedido
        if (barM != Bm.HANG || barLet) { barNext = true; return }
        barLet = true
    }

    /** PULAR no ar: agarra a barra que estiver ao alcance */
    private fun barAgain(): Boolean {
        val f = P.f
        if (P.st == St.SWING) { barPress(); return true }
        if (P.st != St.AIR || airPhase >= 2 || !f.has(BAR_SWING) || abs(cos(f.yaw)) < 0.7f || f.y !in 0.05f..2.4f) return false
        val dir = if (cos(f.yaw) > 0f) 1f else -1f
        val b = barUnder(f.x, f.z, dir, -0.3f, 1.9f) ?: return false
        barDir = dir; reachBar(b, BAR_CATCH, 2f, M.clamp(abs(b.z - f.z) / 6f, 0.26f, 0.45f), 0.12f); return true
    }

    private fun dropBar() {
        val b = bar
        if (barM == Bm.TOP) { startMove(Mv.DOWN); return }
        if (barM == Bm.MOVE || (barM == Bm.LEAP && leapV != 0)) { pend = 2; pendT = t; return }
        if (barM == Bm.FLY || barM == Bm.LAND) return
        if (barM == Bm.HANG && b != null) { val under = stacked(b, -1f); if (under != null) { leapBar(under, -1); return } }
        leaveBar(0.4f, 0f, "Stand")
    }

    // ---------- beirada ----------
    private val LEDGE_IDLE = "T_Ledge_Idle"; private val LEDGE_L = "T_Ledge_Left"; private val LEDGE_R = "T_Ledge_Right"
    private var ledgeTracks = HashMap<String, MTrack>()
    fun loadLedge(bytes: ByteArray) { val r = Bin(bytes); r.magic("NDK1"); repeat(r.i()) { val n = r.str(); val k = r.i(); ledgeTracks[n] = MTrack(n, k, false, r.floats(k * 4)) } }
    /** pendurado: [hang] é a face e [hangU] a posição ao longo dela (X nas faces de frente em Z, Z nas laterais) */
    private var hang: Ledge? = null; private var hangU = 0f
    private var hangPrev = 0f; private var hangUp = false
    /** posição do corpo pendurado em relação à quina (medidas da animação) */
    private val HANG_BACK = 0.33f; private val HANG_DOWN = 2.16f
    /** parede baixa: pendurado com as pernas dobradas e os pés na parede (clipe do pack) */
    private val LOW_CIN_L = "P_Ledge_Corner_Inner_L"; private val LOW_CIN_R = "P_Ledge_Corner_Inner_R"; private val LOW_COUT_L = "P_Ledge_Corner_Outer_L"; private val LOW_COUT_R = "P_Ledge_Corner_Outer_R"
    private val LOW_IDLE = "P_Ledge_Idle"; private val LOW_L = "P_Ledge_Move_L_RM"; private val LOW_R = "P_Ledge_Move_R_RM"; private val HANG_LOW = 0.92f; private var lowH = false
    private fun hd() = if (lowH) HANG_LOW else HANG_DOWN
    /** parede baixa: agarrar (Ledge_Attach), subir (Ledge_ClimbUp_TwoHand) e descer (o mesmo clipe de subir, ao contrário) */
    private val LOW_ATT = "P_JumpUp_Start"; private val LOW_UP = "P_Ledge_ClimbUp_Monkey"; private val LOW_DN = "P_Ledge_ClimbDown"
    private var lowAnim = 0; private var laT = 0f; private val laS = FloatArray(3); private val LOW_TOP_IN = 0.55f; private val LOW_ATT_DIST = 1.0f
    private fun hb() = if (lowH) 0.46f else HANG_BACK
    private var lowTurn = 0f

    /** paredão alto demais para subir direto: só com corrida dá para pisar na parede, ganhar impulso e agarrar */
    private val STEP = "GS_Traversal_Climb_Start_2_5_run_F_Lfoot"
    private val STEP_BACK = 0f   // a passada do clipe fura a face da parede: o conjunto fica um pouco mais atrás e o pé pisa na face
    private val STEP_PLANT = 24f; private val STEP_PUSH = 29f; private val STEP_CATCH = 31f; private val STEP_HANDS = 2.37f; private val STEP_SPD = 3.2f
    /** arco do quadril do pé na parede até assentar pendurado: uma curva só, sem trancos */
    private var arcT = -1f; private var arcY = 0f; private var arcZ = 0f; private var arcVY = 0f; private var arcVZ = 0f
    private var hipY = 0f; private var hipZ = 0f; private var hipT = 0f
    /** onde o quadril fica, em relação ao root, na animação de pendurado */
    private val HIP_UP = 1.28f; private val HIP_IN = 0.05f; private val ARC_END = 1.1f
    /** mola amortecida: parte de [p0] com velocidade [v0] e assenta em [end] */
    private fun spring(p0: Float, v0: Float, end: Float, w: Float, z: Float, s: Float): Float {
        val a = p0 - end; val wd = w * sqrt(1f - z * z)
        return end + exp(-z * w * s) * (a * cos(wd * s) + (v0 + z * w * a) / wd * sin(wd * s))
    }
    private fun arcTick(l: Ledge) {
        if (arcT < 0f) return
        val f = P.f; val s = t - arcT
        val endY = l.box.h - hd() + HIP_UP
        f.pinY = spring(arcY, arcVY, endY, 9f, 0.75f, s)
        f.pinZon = !stepX
        if (stepX) { f.pinXon = true; f.pinX = spring(arcZ, arcVZ, l.ex - l.nx * (HANG_BACK - HIP_IN), 7.5f, 0.88f, s) }
        else f.pinZ = spring(arcZ, arcVZ, l.ez - l.nz * (HANG_BACK - HIP_IN), 7.5f, 0.88f, s)
        f.pinW = 1f - M.smooth(M.clamp((s - (ARC_END - 0.3f)) / 0.3f, 0f, 1f))
        if (s >= ARC_END) { arcT = -1f; f.pinW = 0f; f.pinXon = false; f.pinZon = true }
    }
    private var stepClampW = 0f; private var stepTwo = false; private var st2 = 0; private var st2T = 0f; private val B_DUR = 0.55f   // duas pisadas: 0 = primeira, 1 = segunda, 2 = agarra
    private var stepX = false   // a parede que se pisa está virada para X (e não para Z)
    private var stepExtra = 0f; private var stepE = 0f; private var stepEdge = 3.32f; private var stepFoot = false; private var ledgeWant = 0f
    private fun tryHang(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || !f.has(LEDGE_IDLE) || (P.spd < STEP_SPD && stickMag() < 0.5f)) return false
        val info = gs[STEP] ?: return false; val tr = db?.tracks?.get(STEP) ?: return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        val l = Arena.ledge(f.x, f.y, f.z, sin(a), cos(a), 4.8f, LOW_MAX, TWO_MAX) ?: return false
        if (gapBefore(l) || l.dist < 0.3f || (P.spd < STEP_SPD && l.dist > 1.2f)) return false
        stepX = abs(l.nx) > 0.5f
        // apertou um pouco cedo: guarda o comando e salta no ponto certo da passada
        if (l.dist > 3.4f) { if (stickMag() <= 0.3f) return false; ledgeWant = t + 0.45f; return true }
        ledgeWant = 0f
        var hx = if (stepX) M.clamp(l.ez, l.box.z0 + 0.4f, l.box.z1 - 0.4f) else M.clamp(l.ex, l.box.x0 + 0.4f, l.box.x1 - 0.4f)
        // longe o bastante de uma parede que saia ao lado
        for (s in intArrayOf(-1, 1)) { val w = innerFace(l, hx - s * 0.3f, s) ?: continue; if ((w.first - hx) * s < 0.5f) hx = w.first - s * 0.5f }
        val yaw = atan2(l.nx, l.nz); val fw = cos(yaw); val sw = sin(yaw)
        f.pinXon = false; f.pinZon = true
        var from = 0
        while (from < 17 && tr.data[from * 4 + 2] < info.edge - l.dist) from++
        stepFoot = false; stepEdge = info.edge; arcT = -1f; hipT = 0f; f.pinW = 0f
        stepTwo = false; st2 = 0; f.foot2W = 0f; stepClampW = 0f
        stepE = l.box.h + 0.05f - STEP_HANDS - f.y
        stepExtra = M.clamp(stepE - 0.5f, 0f, 1.0f)   // parede muito alta: uma pisada só, mas o salto sobe mais antes de pisar
        mountX = if (stepX) l.ex - sw * (info.edge + STEP_BACK) else hx; mountZ = if (stepX) hx else l.ez - fw * (info.edge + STEP_BACK); mountYaw = yaw; mountBaseY = f.y
        mountOff[0] = f.x - (mountX + sw * tr.data[from * 4 + 2]); mountOff[1] = f.z - (mountZ + fw * tr.data[from * 4 + 2]); mountOff[2] = 0f; mountOff[3] = M.angDiff(f.yaw, yaw)
        mountBlend = M.clamp(0.18f + abs(mountOff[1]) * 0.2f, 0.18f, 0.35f)
        mounted = false; mountT0 = t
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        playGs(STEP, 0.14f, speed = 1.15f, at = from / 30f)
        f.gripW = 0f; f.footW = 0f
        lowH = false
        hang = l; wall = null; hangUp = false; hangU = hx
        f.gripFlat = true; f.gripIn = if (l.nz != 0f) l.nz else 1f; f.gripFace = true; f.handW = 0f; lcClip = null
        audio.whoosh()
        return true
    }

    /** corrida, salto, pé na parede empurrando para cima e mãos na quina; devolve true quando agarrou */
    private fun stepTick(l: Ledge): Boolean {
        val f = P.f; val tr = db?.tracks?.get(STEP) ?: return true
        val fr = min(f.time * 30f, STEP_CATCH)
        tr.at(fr / 30f, trk)
        val k = 1f - M.smooth(M.clamp((t - mountT0) / mountBlend, 0f, 1f))
        val fw = cos(mountYaw); val sw = sin(mountYaw)
        f.x = mountX + fw * trk[0] + sw * trk[2] + mountOff[0] * k
        f.z = mountZ - sw * trk[0] + fw * trk[2] + mountOff[1] * k
        // quase toda a altura que falta vem do empurrão da perna contra a parede
        var s2 = 0f
        if (stepTwo) {
            // duas pisadas: a primeira perna empurra, o clipe segura o quadro do empurrão e a outra perna pisa mais alto antes das mãos pegarem
            if (st2 == 0 && fr >= STEP_PUSH) { st2 = 1; st2T = t }
            if (st2 >= 1) s2 = M.clamp((t - st2T) / B_DUR, 0f, 1f)
            if (st2 == 1 && s2 >= 1f) st2 = 2
        }
        val lift = if (!stepTwo) (stepE - stepExtra) * (0.12f * M.smooth(M.clamp((fr - 17f) / 7f, 0f, 1f)) + 0.88f * M.smooth(M.clamp((fr - STEP_PLANT) / (STEP_CATCH - STEP_PLANT), 0f, 1f))) + stepExtra * M.smooth(M.clamp((fr - 6f) / (STEP_PLANT - 6f), 0f, 1f))
        else stepE * (0.12f * M.smooth(M.clamp((fr - 17f) / 7f, 0f, 1f)) + 0.36f * M.smooth(M.clamp((fr - STEP_PLANT) / (STEP_PUSH - STEP_PLANT), 0f, 1f)) +
            0.40f * M.smooth(M.clamp((s2 - 0.3f) / 0.7f, 0f, 1f)) + 0.12f * M.smooth(M.clamp((fr - STEP_PUSH) / (STEP_CATCH - STEP_PUSH), 0f, 1f)) * (if (st2 == 2) 1f else 0f))
        f.y = mountBaseY + trk[1] + lift
        f.yaw = mountYaw + mountOff[3] * k
        f.speed = if (stepTwo && st2 == 1) 0f else if (stepTwo && st2 == 2) 0.4f else if (fr < STEP_PLANT - 1f) 1.15f else 0.9f
        if (!stepFoot && fr >= STEP_PLANT - 2f) {
            stepFoot = true
            f.bone(f.footSide + "ToeBase", boneTmp)
            f.footX = if (stepX) l.ex - l.nx * 0.13f else boneTmp[0]; f.footZ = if (stepX) boneTmp[2] else l.ez - l.nz * 0.13f
            tr.at(STEP_PLANT / 30f, trk)
            f.footY = mountBaseY + trk[1] + (stepE - stepExtra) * 0.12f + stepExtra + 0.42f
        }
        if (stepFoot) f.footW = M.smooth(M.clamp((fr - (STEP_PLANT - 2f)) / 2f, 0f, 1f)) * (1f - M.smooth(M.clamp((fr - (STEP_CATCH - 2.5f)) / 2.5f, 0f, 1f)))
        f.gripW = M.smooth(M.clamp((fr - (STEP_CATCH - 5f)) / 4.5f, 0f, 1f)); f.gripRest = 99f
        if (stepTwo) {
            // primeiro pé fica na parede até o segundo firmar; o segundo sobe a um ponto mais alto da parede
            if (st2 >= 1 && f.foot2W <= 0f) {
                f.foot2Side = if (f.footSide == "Right") "Left" else "Right"
                f.foot2X = if (stepX) l.ex - l.nx * 0.13f else f.x; f.foot2Z = if (stepX) f.z else l.ez - l.nz * 0.13f
                f.foot2Y = f.footY + 0.62f
                f.foot2W = 0.001f
            }
            if (st2 >= 1) { f.foot2W = M.smooth(M.clamp((s2 - 0.1f) / 0.25f, 0f, 1f)).coerceAtLeast(0.001f) * (1f - M.smooth(M.clamp((fr - (STEP_CATCH - 2.5f)) / 2.5f, 0f, 1f)) * (if (st2 == 2) 1f else 0f)) }
            if (stepFoot) f.footW = M.smooth(M.clamp((fr - (STEP_PLANT - 2f)) / 2f, 0f, 1f)) * (1f - M.smooth(M.clamp((s2 - 0.35f) / 0.25f, 0f, 1f)))
            if (st2 >= 1) f.gripW = if (st2 == 2) M.smooth(M.clamp((fr - STEP_PUSH) / (STEP_CATCH - STEP_PUSH - 0.4f), 0f, 1f)) else 0f
            if (st2 == 0) f.gripW = 0f
        }
        // só a primeira perna pisa na parede: a outra continua pendurada para baixo
        f.legSide = if (f.footSide == "Right") "Left" else "Right"; f.legClip = LEDGE_IDLE
        f.legW = M.smooth(M.clamp((fr - (STEP_PLANT - 5f)) / 6f, 0f, 1f))
        if (stepTwo && st2 >= 1 && s2 > 0.35f) { f.legSide = f.footSide; f.legW = M.smooth(M.clamp((s2 - 0.35f) / 0.25f, 0f, 1f)) }   // a primeira perna solta e pende
        // no empurrão da perna o quadril passa a seguir o arco até o ponto de pendurado, sem passar do alto e descer depois
        if (arcT < 0f) {
            f.bone("Hips", boneTmp)
            if ((if (stepTwo) st2 == 2 else fr >= STEP_PLANT + 1.5f) && hipT > 0f && t > hipT) {
                val nc = if (stepX) boneTmp[0] else boneTmp[2]
                arcT = t; arcY = boneTmp[1]; arcZ = nc
                arcVY = M.clamp((boneTmp[1] - hipY) / (t - hipT), 0f, 4.8f)
                arcVZ = M.clamp((nc - hipZ) / (t - hipT), -1.5f, 1.5f)
            }
            hipY = boneTmp[1]; hipZ = if (stepX) boneTmp[0] else boneTmp[2]; hipT = t
        }
        arcTick(l)
        return fr >= STEP_CATCH - 0.3f
    }
    private val boneTmp = FloatArray(3)

    // ---------- salto que pisa na parede e agarra (beirada e escalada) ----------
    private val RUN_MOUNT = "T_Wall_Climb_Start_Jump_fromRunning"; private val STAND_MOUNT = "T_Wall_Climb_Start_fromStanding"
    private var mounted = false; private var mountT0 = 0f; private var mountEnd = 30f; private var mountX = 0f; private var mountZ = 0f
    private var mountYaw = 0f; private var mountBaseY = 0f; private var mountScale = 1f; private var mountLift = 0f; private var mountedAt = 0f; private var mountBlend = 0.22f
    private val mountOff = FloatArray(4)

    private fun startMount(run: Boolean, x: Float, face: Float, yaw: Float, dist: Float, fromY: Float, toY: Float): Boolean {
        val f = P.f
        val n = if (run) RUN_MOUNT else STAND_MOUNT
        val tr = ledgeTracks[n] ?: return false
        if (!f.has(n)) return false
        mountEnd = (tr.n - 1).toFloat()
        val endZ = tr.data[(tr.n - 1) * 4 + 2]; val endY = tr.data[(tr.n - 1) * 4 + 1]
        val back = if (run) 0.48f else 0.46f
        // começa no quadro que combina com a distância até a parede
        var from = 0
        if (run) while (from < 12 && tr.data[from * 4 + 2] < endZ + back - dist) from++
        val fw = cos(yaw)   // +1 ou -1: a parede está de frente em Z
        val sw = sin(yaw)
        mountX = x - sw * (back + endZ); mountZ = face - fw * (back + endZ); mountYaw = yaw; mountBaseY = fromY
        if (run) { mountScale = (toY - fromY) / endY; mountLift = 0f } else { mountScale = 1f; mountLift = toY - fromY - endY }
        mountOff[0] = f.x - (mountX + sw * tr.data[from * 4 + 2]); mountOff[1] = f.z - (mountZ + fw * tr.data[from * 4 + 2]); mountOff[2] = 0f; mountOff[3] = M.angDiff(f.yaw, yaw)
        mountBlend = M.clamp(0.18f + abs(mountOff[1]) * 0.2f, 0.2f, 0.4f)
        mounted = false; mountT0 = t
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        f.play(n, 0.14f, false, if (run) 1.3f else 1.25f, from / 30f)
        f.gripW = 0f
        audio.whoosh()
        return true
    }

    /** devolve true quando o salto terminou */
    private fun mountTick(): Boolean {
        val f = P.f; val tr = ledgeTracks[f.name] ?: return true
        val fr = min(f.time * 30f, mountEnd)
        tr.at(fr / 30f, trk)
        val k = 1f - M.smooth(M.clamp((t - mountT0) / mountBlend, 0f, 1f))
        val fw = cos(mountYaw); val sw = sin(mountYaw)
        f.x = mountX + fw * trk[0] + sw * trk[2] + mountOff[0] * k
        f.z = mountZ - sw * trk[0] + fw * trk[2] + mountOff[1] * k
        f.y = mountBaseY + trk[1] * mountScale + mountLift * M.smooth(M.clamp((fr - 7f) / 19f, 0f, 1f))
        f.yaw = mountYaw + mountOff[3] * k
        if (hang != null) f.gripW = M.smooth(M.clamp((fr - (mountEnd - 9f)) / 7f, 0f, 1f))
        return fr >= mountEnd - 0.6f
    }

    private fun hangTick(dt: Float, moving: Boolean, moveYaw: Float) {
        if (wall != null) { wallTick(); return }
        val f = P.f; val l = hang
        if (l == null) { P.st = St.LOCO; return }
        val y = l.box.h - hd(); val yaw = atan2(l.nx, l.nz); val side0 = alongX(l)
        val idle = if (lowH) LOW_IDLE else LEDGE_IDLE
        faceGrip(l); f.gripRest = y + 2.22f
        if (fdT > 0f) { fdTick(dt); return }
        if (lowAnim != 0) { lowAnimTick(dt); return }
        if (downT >= 0f) { downTick(dt); return }
        if (lcClip != null) { if (lowH) lowCornerTick(dt, moving, moveYaw) else cornerTick(dt, moving, moveYaw); return }
        if (!mounted) {
            if (!stepTick(l)) return
            mounted = true; mountedAt = t; f.footW = 0f
            mountOff[0] = f.x - hangU
            f.play(LEDGE_IDLE, 0.55f, true)
            audio.whoosh()
        }
        f.legW = if (f.legW > 0f) max(0f, 1f - M.smooth(M.clamp((t - mountedAt - 0.3f) / 0.25f, 0f, 1f))) else 0f
        // depois de agarrar, o peso desce até os braços esticarem
        val rest = 1f - M.smooth(M.clamp((t - mountedAt) / 0.42f, 0f, 1f))
        arcTick(l)
        f.yaw = yaw + (if (lowH) lowTurn * (1f - M.smooth(M.clamp((t - settleT) / 0.7f, 0f, 1f))) else 0f); f.gripW = min(1f, f.gripW + dt * (if (lowH) 3f else 8f))
        if (f.handW > 0f) f.handW = max(0f, f.handW - dt * 3.5f)
        if (side0) f.z = l.ez - l.nz * hb() else f.x = l.ex - l.nx * hb()
        if (hangUp && t - mountedAt > 0.25f && (arcT < 0f || t - arcT > 0.72f)) { climbHang(); return }
        if (f.name != idle && f.name != LEDGE_L && f.name != LEDGE_R && f.name != LOW_L && f.name != LOW_R) f.play(idle, 0.2f, true)
        var up = 0f
        // lado: positivo = esquerda do personagem
        val side = if (moving) sin(moveYaw - yaw) else 0f
        // sentido ao longo da face para onde ele quer ir
        val dir = (if (side > 0f) 1 else -1) * (if ((if (side0) cos(yaw) else -sin(yaw)) > 0f) 1 else -1)
        val push = abs(side) > 0.45f
        val turn = if (push) cornerAhead(l, hangU, dir)?.takeIf { roomToHang(it.next, it.to, 0.25f) } else null
        val limit = turn?.at ?: (spanEnd(l, dir) - dir * 0.4f)
        val go = push && (limit - hangU) * dir > 0.01f
        if (push && !go && turn != null && arcT < 0f && rest <= 0f) { if (lowH) startLowCorner(l, turn, side > 0f) else startCorner(l, turn, side > 0f); return }
        val want = if (!go) idle else if (lowH) (if (side > 0f) LOW_L else LOW_R) else if (side > 0f) LEDGE_L else LEDGE_R
        if (f.name != want) { f.play(want, 0.18f, true, if (go) 1.3f else 1f); hangPrev = 0f }
        val tr = ledgeTracks[f.name]
        if (go && tr != null) {
            val dur = (tr.n - 1) / 30f
            val now = f.time % dur
            tr.at(hangPrev, trk0); tr.at(now, trk)
            var dx = trk[0] - trk0[0]
            if (now < hangPrev) dx += tr.data[(tr.n - 1) * 4] - tr.data[0]
            val next = hangU + abs(dx) * dir
            hangU = if ((next - limit) * dir > 0f) limit else next; hangPrev = now
            up += trk[1] * 0.35f
            // numa face emendada, a caixa debaixo das mãos passa a ser a vizinha
            hang = boxUnder(l, hangU)
        }
        if (side0) f.x = hangU + mountOff[0] * rest else f.z = hangU
        f.y = y + up
        val st = 1f - M.smooth(M.clamp((t - settleT) / (if (lowH) 0.7f else 0.5f), 0f, 1f))
        if (st > 0f) { val sz = if (lowH) st * st else st; f.x += downFrom[0] * sz; f.z += downFrom[1] * sz; f.y += downFrom[3] * (if (lowH) 1f - M.smooth(M.clamp(((1f - st) - 0.3f) / 0.7f, 0f, 1f)) else st) }
        if (t - settleT < 1.1f && lcClip == null) camYaw += M.angDiff(yaw + PI.toFloat(), camYaw) * min(1f, dt * 3.5f)
    }

    // ----- quinas da beirada: para fora (a face acaba) e para dentro (sai uma parede ao lado) -----
    private val LC_OUTL = "T_Ledge_Climb_OutwardCorner_Left"; private val LC_OUTR = "T_Ledge_Climb_OutwardCorner_Right"
    private val LC_INL = "T_Ledge_Climb_InwardCorner_Left"; private val LC_INR = "T_Ledge_Climb_InwardCorner_Right"
    /** distâncias medidas na captura, com o corpo afastado da parede: onde a dobra começa e onde termina, a partir da quina */
    private val OUT_FROM = 0.52f; private val OUT_TO = 0.51f; private val IN_FROM = 0.63f; private val IN_TO = 0.87f
    private val LC_BACK = 0.24f
    private class Turn(val at: Float, val out: Boolean, val next: Ledge, val to: Float)
    private var lcClip: String? = null; private var lcTurn: Turn? = null; private var lcYaw = 0f; private var lcPrevYaw = 0f
    private val lcStart = FloatArray(2); private val lcOff = FloatArray(2); private val lcErr = FloatArray(2)
    /** pontos de apoio de cada mão na dobra: de onde sai, o apoio do meio e onde termina */
    private val lcHand = Array(2) { Array(3) { FloatArray(2) } }
    /** quadros da captura em que cada mão troca de apoio: a que vai na frente e depois a de trás */
    private val LEAD = floatArrayOf(0f, 11f, 20f, 31f); private val TRAIL = floatArrayOf(11f, 20f, 31f, 40f)
    private var lcLeft = true

    /** a face corre em X (normal em Z)? */
    private fun alongX(l: Ledge) = abs(l.nz) > 0.5f
    private fun plane(l: Ledge) = if (alongX(l)) l.ez else l.ex
    private fun faceOf(b: Box, nx: Float, nz: Float) = if (abs(nz) > 0.5f) (if (nz > 0f) b.z0 else b.z1) else (if (nx > 0f) b.x0 else b.x1)
    private fun lo(b: Box, x: Boolean) = if (x) b.x0 else b.z0
    private fun hi(b: Box, x: Boolean) = if (x) b.x1 else b.z1

    /** a câmera abre para o lado direito dele; com uma parede saindo desse lado, abre para o outro */
    private fun ledgeSwing(): Float {
        // dobrando uma quina, já vale a face para onde está indo
        val l = (if (lcClip != null) lcTurn?.next else hang) ?: return 0.55f
        val u = if (lcClip != null) lcTurn?.to ?: hangU else hangU
        val right = if ((if (alongX(l)) l.nz else -l.nx) > 0f) -1 else 1
        fun near(dir: Int) = innerFace(l, u - dir * 0.2f, dir)?.let { abs(it.first - u) < 4f } == true
        return if (!near(right)) 0.55f else if (!near(-right)) -0.55f else 0f
    }

    private fun faceGrip(l: Ledge) {
        val f = P.f
        f.gripY = l.box.h + 0.05f; f.gripZ = l.ez + l.nz * 0.01f
        f.gripNX = l.nx; f.gripNZ = l.nz; f.gripE = l.ex * l.nx + l.ez * l.nz + 0.01f
    }

    /** caixas da mesma altura com a face no mesmo plano (a beirada segue de uma para a outra) */
    private fun coplanar(l: Ledge) = Arena.boxes.filter { it.solid && abs(it.h - l.box.h) < 0.06f && abs(faceOf(it, l.nx, l.nz) - plane(l)) < 0.03f }

    /** onde a beirada acaba no sentido [dir] */
    private fun spanEnd(l: Ledge, dir: Int): Float {
        val x = alongX(l); val all = coplanar(l)
        var end = if (dir > 0) hi(l.box, x) else lo(l.box, x)
        var again = true
        while (again) {
            again = false
            for (b in all) {
                val near = if (dir > 0) lo(b, x) else hi(b, x); val far = if (dir > 0) hi(b, x) else lo(b, x)
                if ((near - end) * dir <= 0.05f && (far - end) * dir > 0.05f) { end = far; again = true }
            }
        }
        return end
    }

    private fun boxUnder(l: Ledge, u: Float): Ledge {
        val x = alongX(l)
        if (u >= lo(l.box, x) && u <= hi(l.box, x)) return l
        val b = coplanar(l).firstOrNull { u >= lo(it, x) && u <= hi(it, x) } ?: return l
        return Ledge(b, l.ex, l.ez, l.nx, l.nz, HANG_BACK, if (x) b.z1 - b.z0 else b.x1 - b.x0)
    }

    /** parede da mesma altura que sai da face à frente: devolve a posição da face dela e a caixa */
    private fun innerFace(l: Ledge, u: Float, dir: Int): Pair<Float, Box>? {
        val x = alongX(l); val p = plane(l); val n = if (x) l.nz else l.nx   // n aponta para dentro da parede
        var best: Pair<Float, Box>? = null
        for (b in Arena.boxes) {
            if (!b.solid || abs(b.h - l.box.h) > 0.06f) continue
            val inner = if (n > 0f) hi(b, !x) else lo(b, !x); val outer = if (n > 0f) lo(b, !x) else hi(b, !x)
            if ((inner - p) * n < -0.05f || (p - outer) * n < 1.2f) continue   // não encosta na face ou quase não avança
            val face = if (dir > 0) lo(b, x) else hi(b, x)
            if ((face - u) * dir < 0.1f || (face - spanEnd(l, dir)) * dir > 0.05f) continue
            if (best == null || (face - best.first) * dir < 0f) best = Pair(face, b)
        }
        return best
    }

    private fun cornerAhead(l: Ledge, u: Float, dir: Int): Turn? {
        val x = alongX(l); val p = plane(l); val n = if (x) l.nz else l.nx
        val wallAt = innerFace(l, u, dir)
        if (wallAt != null) {
            val face = wallAt.first; val b = wallAt.second
            val to = p - n * IN_TO
            val nx = if (x) dir.toFloat() else 0f; val nz = if (x) 0f else dir.toFloat()
            val next = Ledge(b, if (x) face else to, if (x) to else face, nx, nz, HANG_BACK, if (x) b.x1 - b.x0 else b.z1 - b.z0)
            return Turn(face - dir * IN_FROM, false, next, to)
        }
        val end = spanEnd(l, dir)
        val b = coplanar(l).firstOrNull { abs((if (dir > 0) hi(it, x) else lo(it, x)) - end) < 0.03f } ?: l.box
        // a face seguinte precisa ter largura para ele caber
        val depth = if (x) b.z1 - b.z0 else b.x1 - b.x0
        if (depth < 0.95f) return null
        val to = p + n * OUT_TO
        val nx = if (x) -dir.toFloat() else 0f; val nz = if (x) 0f else -dir.toFloat()
        val next = Ledge(b, if (x) end else to, if (x) to else end, nx, nz, HANG_BACK, if (x) b.x1 - b.x0 else b.z1 - b.z0)
        return Turn(end - dir * OUT_FROM, true, next, to)
    }

    /** caminho do corpo na dobra: a captura, afastada da parede na direção em que ele está olhando */
    private fun cornerPath(tx: Float, tz: Float, turn: Float, o: FloatArray) {
        val lx = tx - LC_BACK * sin(turn); val lz = tz - LC_BACK * cos(turn) + LC_BACK
        o[0] = cos(lcYaw) * lx + sin(lcYaw) * lz; o[1] = -sin(lcYaw) * lx + cos(lcYaw) * lz
    }


    // ----- quinas com o pendurado de parede baixa: o corpo dá a volta num caminho calculado, o clipe do pack dá a pose -----
    private val lcP = Array(5) { FloatArray(2) }   // 0 início, 1 antes da quina, 2 depois da quina, 3 fim, 4 quina (C)
    private var lcLen = FloatArray(3); private var lcDurL = 1f; private var lcYawA = 0f; private var lcYawB = 0f; private var lcT0 = 0f

    private fun startLowCorner(l: Ledge, c: Turn, left: Boolean) {
        val f = P.f; val nl = c.next
        val n = if (c.out) (if (left) LOW_COUT_L else LOW_COUT_R) else (if (left) LOW_CIN_L else LOW_CIN_R)
        val tr = ledgeTracks[n] ?: return
        if (!f.has(n)) return
        val bk = hb()
        // a quina é onde os dois planos se cortam
        val pa = l.ex * l.nx + l.ez * l.nz; val pb = nl.ex * nl.nx + nl.ez * nl.nz
        val cx = if (abs(l.nx) > 0.5f) pa / l.nx else pb / nl.nx
        val cz = if (abs(l.nz) > 0.5f) pa / l.nz else pb / nl.nz
        lcP[4][0] = cx; lcP[4][1] = cz
        lcP[0][0] = f.x; lcP[0][1] = f.z
        val ex = if (alongX(nl)) c.to else nl.ex - nl.nx * bk; val ez = if (alongX(nl)) nl.ez - nl.nz * bk else c.to
        lcP[3][0] = ex; lcP[3][1] = ez
        if (c.out) {
            lcP[1][0] = cx - l.nx * bk; lcP[1][1] = cz - l.nz * bk
            lcP[2][0] = cx - nl.nx * bk; lcP[2][1] = cz - nl.nz * bk
        } else {
            val mx = cx - l.nx * bk - nl.nx * bk; val mz = cz - l.nz * bk - nl.nz * bk
            lcP[1][0] = mx; lcP[1][1] = mz; lcP[2][0] = mx; lcP[2][1] = mz
        }
        fun d(a: FloatArray, b: FloatArray) = hypot(b[0] - a[0], b[1] - a[1])
        lcLen[0] = d(lcP[0], lcP[1]); lcLen[1] = if (c.out) bk * PI.toFloat() / 2f else 0f; lcLen[2] = d(lcP[2], lcP[3])
        lcYawA = f.yaw; lcYawB = f.yaw - M.angDiff(f.yaw, atan2(nl.nx, nl.nz))
        lcDurL = (tr.n - 1) / 30f / 1.15f; lcT0 = t
        lcClip = n; lcTurn = c; lcLeft = left; lcPrevYaw = f.yaw
        f.play(n, 0.25f, false, 1.15f)
        audio.whoosh()
    }

    private fun lowCornerTick(dt: Float, moving: Boolean, moveYaw: Float) {
        val f = P.f; val l = hang ?: return; val c = lcTurn ?: return; val nl = c.next
        val u = M.clamp((t - lcT0) / lcDurL, 0f, 1f); val e = M.smooth(u)
        val total = lcLen[0] + lcLen[1] + lcLen[2]; val s = e * total
        var x: Float; var z: Float
        if (s <= lcLen[0] || total <= 0f) {
            val k = if (lcLen[0] > 1e-4f) s / lcLen[0] else 1f
            x = lcP[0][0] + (lcP[1][0] - lcP[0][0]) * k; z = lcP[0][1] + (lcP[1][1] - lcP[0][1]) * k
        } else if (s <= lcLen[0] + lcLen[1]) {
            // arco em volta da quina
            val k = (s - lcLen[0]) / lcLen[1]
            val a0 = atan2(-l.nx, -l.nz); val a1 = a0 - M.angDiff(a0, atan2(-nl.nx, -nl.nz))
            val a = a0 + (a1 - a0) * k
            x = lcP[4][0] + sin(a) * hb(); z = lcP[4][1] + cos(a) * hb()
        } else {
            val k = if (lcLen[2] > 1e-4f) (s - lcLen[0] - lcLen[1]) / lcLen[2] else 1f
            x = lcP[2][0] + (lcP[3][0] - lcP[2][0]) * k; z = lcP[2][1] + (lcP[3][1] - lcP[2][1]) * k
        }
        f.x = x; f.z = z; f.y = l.box.h - hd()
        // gira onde o caminho dobra
        val q = if (c.out) M.smooth(M.clamp((s - lcLen[0]) / max(0.01f, lcLen[1]), 0f, 1f)) else M.smooth(M.clamp(s / max(0.01f, total), 0f, 1f))
        f.yaw = lcYawA + (lcYawB - lcYawA) * q
        camYaw += M.angDiff(f.yaw, lcPrevYaw); lcPrevYaw = f.yaw
        f.gripW = min(1f, f.gripW + dt * 8f)
        // mãos: seguem a borda de cima, uma de cada lado do corpo
        val ey = l.box.h + 0.05f
        val sa = floatArrayOf(lcP[0][0] - l.nx * 0f, lcP[0][1]); val ed = floatArrayOf(lcP[3][0], lcP[3][1])
        // pontos sobre os planos das duas faces (a borda corre de uma até a outra passando pela quina)
        val ax = lcP[4][0]; val az = lcP[4][1]
        val sx = if (alongX(l)) lcP[0][0] else ax; val sz = if (alongX(l)) az else lcP[0][1]
        val fx = if (alongX(nl)) lcP[3][0] else ax; val fz = if (alongX(nl)) az else lcP[3][1]
        val l1 = hypot(ax - sx, az - sz); val l2 = hypot(fx - ax, fz - az); val te = l1 + l2
        fun edge(p: Float, o: FloatArray) { val pp = M.clamp(p, 0f, te); if (pp <= l1) { val k = if (l1 > 1e-4f) pp / l1 else 1f; o[0] = sx + (ax - sx) * k; o[1] = sz + (az - sz) * k } else { val k = if (l2 > 1e-4f) (pp - l1) / l2 else 1f; o[0] = ax + (fx - ax) * k; o[1] = az + (fz - az) * k } }
        val ctr = e * te; val sep = 0.19f
        val tmp = FloatArray(2)
        for (h in 0..1) {
            val lead = (h == 0) == lcLeft
            edge(ctr + (if (lead) sep else -sep), tmp)
            f.handAt[h * 3] = tmp[0]; f.handAt[h * 3 + 1] = ey; f.handAt[h * 3 + 2] = tmp[1]
        }
        f.handW = 1f
        if (u >= 0.5f) faceGrip(nl)
        if (u >= 1f) {
            hang = nl; hangU = c.to; lcClip = null; lcTurn = null; mountOff[0] = 0f
            faceGrip(nl); f.handW = 0f
            val side = if (moving) sin(moveYaw - atan2(nl.nx, nl.nz)) else 0f
            val on = abs(side) > 0.45f && (side > 0f) == lcLeft
            f.play(if (!on) LOW_IDLE else if (lcLeft) LOW_L else LOW_R, 0.25f, true, if (on) 1.3f else 1f); hangPrev = 0f
        }
    }

    private fun startCorner(l: Ledge, c: Turn, left: Boolean) {
        val f = P.f
        val n = if (c.out) (if (left) LC_OUTL else LC_OUTR) else (if (left) LC_INL else LC_INR)
        val tr = ledgeTracks[n] ?: return
        if (!f.has(n)) return
        lcClip = n; lcTurn = c; lcYaw = atan2(l.nx, l.nz); lcPrevYaw = lcYaw
        // ponto de partida ideal e quanto ele está fora dele agora
        val x = alongX(l)
        lcStart[0] = if (x) c.at else l.ex - l.nx * HANG_BACK; lcStart[1] = if (x) l.ez - l.nz * HANG_BACK else c.at
        lcOff[0] = f.x - lcStart[0]; lcOff[1] = f.z - lcStart[1]
        // o fim ideal é pendurado na face nova; a pequena sobra da captura é distribuída pelo movimento
        val last = tr.n - 1
        cornerPath(tr.data[last * 4], tr.data[last * 4 + 2], tr.data[last * 4 + 3], boneTmp)
        val nl = c.next
        val ex = if (alongX(nl)) c.to else nl.ex - nl.nx * HANG_BACK; val ez = if (alongX(nl)) nl.ez - nl.nz * HANG_BACK else c.to
        lcErr[0] = ex - (lcStart[0] + boneTmp[0]); lcErr[1] = ez - (lcStart[1] + boneTmp[1])
        lcLeft = left; cornerHands(tr, l, c)
        f.play(n, 0.25f, false, 1.2f)
        audio.whoosh()
    }

    /** põe o ponto em cima da borda da face [l], do lado certo da quina com a face [other] */
    private fun onEdge(l: Ledge, other: Ledge, out: Boolean, p: FloatArray) {
        val d = l.ex * l.nx + l.ez * l.nz + 0.01f - (p[0] * l.nx + p[1] * l.nz)
        p[0] += l.nx * d; p[1] += l.nz * d
        val o = other.ex * other.nx + other.ez * other.nz; val at = p[0] * other.nx + p[1] * other.nz
        val need = if (out) max(0f, o + 0.07f - at) else min(0f, o - 0.07f - at)
        p[0] += other.nx * need; p[1] += other.nz * need
    }

    private fun cornerHands(tr: MTrack, l: Ledge, c: Turn) {
        val f = P.f; val nl = c.next
        for (h in 0..1) {
            val side = if (h == 0) "Left" else "Right"
            val lead = (h == 0) == lcLeft
            val a = lcHand[h][0]; val m = lcHand[h][1]; val e = lcHand[h][2]
            // de onde a mão está agora
            f.bone(side + "HandMiddle1", boneTmp); a[0] = boneTmp[0]; a[1] = boneTmp[2]
            onEdge(l, nl, c.out, a)
            // apoio do meio: onde a captura a pousa entre as duas trocas
            val p = handPath(lcClip!!, if (h == 0) 0 else 1, if (lead) 0 else 1)
            cornerPoint(p[0], p[1], m)
            val onNew = abs(m[0] * nl.nx + m[1] * nl.nz - (nl.ex * nl.nx + nl.ez * nl.nz)) < abs(m[0] * l.nx + m[1] * l.nz - (l.ex * l.nx + l.ez * l.nz))
            onEdge(if (onNew) nl else l, if (onNew) l else nl, c.out, m)
            // fim: como pendurado na face nova (o lado esquerdo dele é (nz, -nx))
            val ex = if (alongX(nl)) c.to else nl.ex - nl.nx * HANG_BACK; val ez = if (alongX(nl)) nl.ez - nl.nz * HANG_BACK else c.to
            val u = if (h == 0) 0.17f else -0.18f
            e[0] = ex + nl.nz * u; e[1] = ez - nl.nx * u
            onEdge(nl, l, c.out, e)
        }
    }

    /** posição (x, z da captura) em que cada mão pousa entre as duas trocas */
    private fun handPath(clip: String, hand: Int, order: Int): FloatArray {
        val out = clip.contains("Outward"); val left = clip.endsWith("Left")
        val sgn = if (left) 1f else -1f
        val lead = order == 0
        return if (out) (if (lead) floatArrayOf(0.48f * sgn, 0.23f) else floatArrayOf(0.43f * sgn, 0.15f))
            else (if (lead) floatArrayOf(0.60f * sgn, -0.11f) else floatArrayOf(0.41f * sgn, 0.07f))
    }

    /** ponto da captura levado para o mundo, a partir de onde a dobra começou */
    private fun cornerPoint(tx: Float, tz: Float, o: FloatArray) {
        val lz = tz + LC_BACK
        o[0] = lcStart[0] + cos(lcYaw) * tx + sin(lcYaw) * lz; o[1] = lcStart[1] - sin(lcYaw) * tx + cos(lcYaw) * lz
    }

    private fun placeHands(fr: Float, h0: Float) {
        val f = P.f
        for (h in 0..1) {
            val w = if ((h == 0) == lcLeft) LEAD else TRAIL
            val second = fr >= w[2]
            val a = lcHand[h][if (second) 1 else 0]; val b = lcHand[h][if (second) 2 else 1]
            val s = M.clamp((fr - w[if (second) 2 else 0]) / (w[if (second) 3 else 1] - w[if (second) 2 else 0]), 0f, 1f)
            val e = M.smooth(s)
            f.handAt[h * 3] = a[0] + (b[0] - a[0]) * e; f.handAt[h * 3 + 2] = a[1] + (b[1] - a[1]) * e
            // a mão solta levanta da quina e pousa de novo
            f.handAt[h * 3 + 1] = h0 + sin(PI.toFloat() * e) * 0.07f
        }
    }

    private fun cornerTick(dt: Float, moving: Boolean, moveYaw: Float) {
        val f = P.f; val l = hang ?: return; val c = lcTurn ?: return
        val tr = ledgeTracks[lcClip] ?: return
        val dur = (tr.n - 1) / 30f; val now = min(f.time, dur); val u = now / dur
        tr.at(now, trk)
        cornerPath(trk[0], trk[2], trk[3], boneTmp)
        val off = 1f - M.smooth(M.clamp(u * 1.7f, 0f, 1f)); val err = M.smooth(u)
        f.x = lcStart[0] + boneTmp[0] + lcOff[0] * off + lcErr[0] * err
        f.z = lcStart[1] + boneTmp[1] + lcOff[1] * off + lcErr[1] * err
        f.y = l.box.h - HANG_DOWN + trk[1] * 0.35f
        f.yaw = lcYaw + trk[3]
        // na quina para fora o corpo passa um pouco mais afastado, para o braço não raspar nela
        if (c.out) { val k = 0.12f * sin(PI.toFloat() * u); f.x -= sin(f.yaw) * k; f.z -= cos(f.yaw) * k }
        // a câmera dá a volta junto com ele
        camYaw += M.angDiff(f.yaw, lcPrevYaw); lcPrevYaw = f.yaw
        f.gripW = min(1f, f.gripW + dt * 8f)
        if (u >= 0.5f) faceGrip(c.next)
        placeHands(now * 30f, l.box.h + 0.05f); f.handW = 1f
        if (f.time >= dur - 0.05f) {
            hang = c.next; hangU = c.to; lcClip = null; lcTurn = null; mountOff[0] = 0f
            faceGrip(c.next)
            // continuando a segurar para o mesmo lado, emenda direto no deslocamento
            val side = if (moving) sin(moveYaw - atan2(c.next.nx, c.next.nz)) else 0f
            val on = abs(side) > 0.45f && (side > 0f) == lcLeft
            f.play(if (!on) LEDGE_IDLE else if (lcLeft) LEDGE_L else LEDGE_R, 0.25f, true, if (on) 1.3f else 1f); hangPrev = 0f
        }
    }

    /** sobe o resto do caminho com a animação de escalada do parkour */
    private fun climbHang() {
        val f = P.f; val l = hang ?: return
        if (!mounted || lcClip != null || downT >= 0f || lowAnim != 0) { hangUp = true; return }   // tocou antes de agarrar (ou dobrando a quina): sobe assim que der
        if (lowH && ledgeTracks[LOW_UP] != null && f.has(LOW_UP)) { hangUp = false; startLowAnim(2); return }
        f.legW = 0f; f.pinW = 0f; arcT = -1f; lowH = false
        val n = firstOf("GS_Traversal_Climb_Start_2_5_stand_F_Lfoot", "GS_Traversal_Climb_Start_2_5_stand_F_Rfoot") ?: return
        val tr = db?.tracks?.get(n) ?: return
        var i = 0
        while (i < tr.n - 1 && tr.data[i * 4 + 1] < 0.6f) i++
        val top = if (alongX(l)) Ledge(l.box, hangU, l.ez, l.nx, l.nz, HANG_BACK, l.depth) else Ledge(l.box, l.ex, hangU, l.nx, l.nz, HANG_BACK, l.depth)
        val w = f.gripW
        startTraversal(top, n, l.box.h - CLIMB_H, 0f, i / 30f)
        travBlend = 0.35f; travHang = true; f.gripW = w; f.gripRest = 99f; hang = null
    }

    private fun dropHang() {
        val f = P.f; val l = hang ?: return
        if (downT >= 0f || lowAnim != 0) return   // descendo pela borda: termina de se pendurar antes
        f.pinW = 0f; arcT = -1f; lowH = false
        // solta para trás de onde está olhando (no meio de uma quina ainda está virando)
        val ox = if (lcClip != null) -sin(f.yaw) else -l.nx; val oz = if (lcClip != null) -cos(f.yaw) else -l.nz
        lcClip = null; lcTurn = null; f.handW = 0f
        hang = null; svx = ox * 0.9f; svz = oz * 0.9f; P.spd = 0.9f
        airKind = "Stand"; airDir = "B"
        P.set(St.AIR, t); airPhase = 1; vy = 0f; peakY = f.y
        playGs("GS_Jump_Loop_Fall", 0.25f, loop = true)
    }

    // ---------- descer do topo: de pé na beirada, AGACHAR vira e se pendura ----------
    /** onde a captura leva a quina (à frente de onde ele começa) e o quadro em que as mãos pousam nela */
    private val DOWN_EDGE = 0.5f; private val DOWN_HANDS = 24f; private val DOWN_OUT = 0.24f; private val DOWN_CUT = 31f
    private var downT = -1f; private val downFrom = FloatArray(4); private val downStart = FloatArray(3)

    /** dá para ficar pendurado aqui? chão fundo o bastante e nada ocupando o lugar do corpo */
    private fun roomToHang(l: Ledge, u: Float, half: Float): Boolean {
        val x = alongX(l)
        val px = if (x) u else l.ex - l.nx * HANG_BACK; val pz = if (x) l.ez - l.nz * HANG_BACK else u
        val top = l.box.h; val feet = top - hd()
        for (k in -1..1) {
            val qx = px + (if (x) half * k else 0f); val qz = pz + (if (x) 0f else half * k)
            if (Arena.ground(qx, qz, top - 0.4f) > feet + 0.02f) return false
            for (b in Arena.boxes) if (b.solid && !b.ghost && qx > b.x0 - 0.05f && qx < b.x1 + 0.05f && qz > b.z0 - 0.05f && qz < b.z1 + 0.05f && b.h > feet + 0.1f && b.y0 < top + 0.1f) return false
        }
        return true
    }

    private fun tryLedgeDown(): Boolean {
        val f = P.f
        if ((P.st != St.LOCO && P.st != St.CROUCH) || P.spd > 3.2f) return false
        // muro baixo: pendura com as pernas dobradas e os pés na parede
        val low = f.y < HANG_DOWN - 0.01f
        if (low && (f.y < 1.5f || !f.has(LOW_IDLE))) return false
        if (!low && (!f.has(W_FROMTOP) || ledgeTracks[W_FROMTOP] == null)) return false
        lowH = low
        var best: Ledge? = null; var bestU = 0f; var score = 9f
        for (b in Arena.boxes) {
            if (!b.solid || b.ghost || !b.visible || b.angle != 0f || b.style == 9 || abs(b.h - f.y) > 0.08f || b.h - b.y0 < 0.15f) continue
            if (f.x < b.x0 - 0.1f || f.x > b.x1 + 0.1f || f.z < b.z0 - 0.1f || f.z > b.z1 + 0.1f) continue
            for (face in 0 until 4) {
                val nx = when (face) { 0 -> 1f; 1 -> -1f; else -> 0f }
                val nz = when (face) { 2 -> 1f; 3 -> -1f; else -> 0f }
                val d = when (face) { 0 -> f.x - b.x0; 1 -> b.x1 - f.x; 2 -> f.z - b.z0; else -> b.z1 - f.z }
                if (d > 1.0f) continue
                if ((if (face < 2) b.x1 - b.x0 else b.z1 - b.z0) < 0.28f) continue
                val alongx = face >= 2
                val from = if (alongx) b.x0 else b.z0; val to = if (alongx) b.x1 else b.z1
                if (to - from < 0.9f) continue
                val at = if (alongx) f.x else f.z
                val ex = if (face == 0) b.x0 else if (face == 1) b.x1 else at
                val ez = if (face == 2) b.z0 else if (face == 3) b.z1 else at
                val l = Ledge(b, ex, ez, nx, nz, HANG_BACK, if (alongx) b.z1 - b.z0 else b.x1 - b.x0)
                // a virada leva o corpo um pouco para a esquerda de quem desce: sobra dos dois lados
                val m = min(0.55f, (to - from) / 2f)
                val u = M.clamp(at, from + m, to - m)
                if (!roomToHang(l, u, 0.35f)) continue
                // prefere a borda mais perto e para a qual ele está olhando (n aponta para dentro)
                val sc = d + abs(u - at) * 0.5f + 0.35f * (sin(f.yaw) * nx + cos(f.yaw) * nz)
                if (sc < score) { score = sc; best = l; bestU = u }
            }
        }
        val l = best ?: run { lowH = false; return false }
        val x = alongX(l)
        if (low) {
            lowTurn = M.angDiff(f.yaw, atan2(l.nx, l.nz))
            P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
            hang = l; wall = null; hangU = bestU; hangUp = false; mounted = true; mountedAt = t - 1f; mountOff[0] = 0f; arcT = -1f; downT = -1f; lcClip = null
            downFrom.fill(0f); settleT = t - 9f
            f.pinW = 0f; f.pinXon = false; f.pinZon = true; f.legW = 0f; f.footW = 0f; f.handW = 0f; f.gripW = 0f; f.gripOne = null
            f.gripFlat = true; f.gripFace = true; faceGrip(l); f.gripRest = 99f
            startLowAnim(if (ledgeTracks[LOW_DN] != null && f.has(LOW_DN)) 3 else 0)
            audio.whoosh()
            return true
        }
        // começa de pé, de frente para fora, a meio metro da quina
        downStart[0] = if (x) bestU else l.ex + l.nx * DOWN_EDGE; downStart[1] = if (x) l.ez + l.nz * DOWN_EDGE else bestU
        downStart[2] = atan2(-l.nx, -l.nz)
        downFrom[0] = f.x - downStart[0]; downFrom[1] = f.z - downStart[1]; downFrom[2] = M.angDiff(f.yaw, downStart[2]); downFrom[3] = 0f
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        hang = l; wall = null; hangU = bestU; hangUp = false; mounted = true; mountedAt = t; mountOff[0] = 0f
        arcT = -1f; f.pinW = 0f; f.legW = 0f; f.footW = 0f; f.gripW = 0f; f.handW = 0f; lcClip = null
        f.gripFlat = true; f.gripFace = true; f.gripOne = null; faceGrip(l); f.gripRest = 99f
        downT = t
        f.play(W_FROMTOP, 0.25f, false, 1.15f, 0f)
        audio.whoosh()
        return true
    }


    // ---------- parede baixa: agarrar, subir e descer com os clipes do pack ----------
    private fun lowSpan(l: Ledge, at: Float): Float {
        val x = alongX(l); val from = lo(l.box, x); val to = hi(l.box, x)
        val m = min(0.55f, (to - from) / 2f)
        return M.clamp(at, from + m, to - m)
    }
    private fun lowHangable(l: Ledge): Boolean {
        val f = P.f
        val rise = l.box.h - f.y
        if (rise < LOW_MIN || rise > LOW_MAX || !f.has(LOW_IDLE) || !f.has(LOW_ATT) || ledgeTracks[LOW_ATT] == null || ledgeTracks[LOW_UP] == null || !f.has(LOW_UP)) return false
        val x = alongX(l)
        if (hi(l.box, x) - lo(l.box, x) < 0.9f) return false
        val u = lowSpan(l, if (x) f.x else f.z)
        val keep = lowH; lowH = true
        val ok = roomToHang(l, u, 0.35f)
        lowH = keep
        return ok
    }
    private fun startLowAttach(l: Ledge): Boolean {
        val f = P.f
        val x = alongX(l)
        hangU = lowSpan(l, if (x) f.x else f.z)
        lowH = true; lowTurn = M.angDiff(f.yaw, atan2(l.nx, l.nz))
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        hang = l; wall = null; hangUp = false; mounted = true; mountedAt = t; mountOff[0] = 0f; arcT = -1f; downT = -1f; lcClip = null; plWant = 0f
        downFrom.fill(0f); settleT = t - 9f
        f.pinW = 0f; f.pinXon = false; f.pinZon = true; f.legW = 0f; f.footW = 0f; f.handW = 0f; f.gripW = 0f; f.gripOne = null
        f.gripFlat = true; f.gripFace = true; faceGrip(l); f.gripRest = 99f
        startLowAnim(1)
        audio.whoosh()
        return true
    }
    private fun startLowAnim(k: Int) {
        val f = P.f
        if (k == 0) { f.play(LOW_IDLE, 0.35f, true); return }
        if (k == 3) f.bone("Hips", laHip)
        lowAnim = k; laIdle = false; laT = t; laS[0] = f.x; laS[1] = f.y; laS[2] = f.z
        when (k) {
            1 -> f.play(LOW_ATT, 0.1f, false, 1f, 0f)
            2 -> f.play(lowUpClip, if (poolClimb) 0.3f else 0.15f, false, 1f, 0f)
            else -> f.play(LOW_DN, 0.2f, false, 1f, 0f)
        }
    }
    private val lw0 = FloatArray(2); private val lwT = FloatArray(2); private val trkS = FloatArray(4); private var laIdle = false
    private val laHip = FloatArray(3)
    private val JU_HIP = floatArrayOf(0.91f, 0.88f, 0.78f, 0.72f, 0.67f, 0.71f, 0.89f, 1.15f)   // quadril do clipe de pulo a cada 2 quadros
    private fun lowPos(l: Ledge, d: Float, out: FloatArray) {
        if (alongX(l)) { out[0] = hangU; out[1] = l.ez + l.nz * d } else { out[0] = l.ex + l.nx * d; out[1] = hangU }
    }
    private fun lowAnimTick(dt: Float) {
        val f = P.f; val l = hang ?: run { lowAnim = 0; return }
        val nm = when (lowAnim) { 1 -> LOW_ATT; 2 -> lowUpClip; else -> LOW_DN }
        val tr = ledgeTracks[nm] ?: run { lowAnim = 0; f.play(LOW_IDLE, 0.3f, true); return }
        val last = (tr.n - 1).toFloat(); val fr = min(f.time * 30f, last); val u = fr / last
        if (lowAnim == 1 || poolClimb) tr.at(fr / 30f, trk) else {
            // média curta ao redor do quadro: tira os degraus do clipe sem mexer no começo nem no fim
            val h = min(6f, min(fr, last - fr)).toInt(); trk.fill(0f)
            for (i in -h..h) { tr.at((fr + i) / 30f, trkS); for (j in 0..3) trk[j] += trkS[j] / (2 * h + 1) }
        }
        tr.at(0f, trk0)
        val yaw = atan2(l.nx, l.nz); val c = cos(yaw); val sn = sin(yaw)
        val yH = l.box.h - HANG_LOW; val yT = l.box.h
        lowPos(l, -hb(), lw0); lowPos(l, LOW_TOP_IN, lwT)
        val endY = tr.data[(tr.n - 1) * 4 + 1]; val endZ = tr.data[(tr.n - 1) * 4 + 2]; val endX = tr.data[(tr.n - 1) * 4]
        val dY = trk[1] - endY; val dZ = trk[2] - endZ; val dX = trk[0] - endX
        val back = 1f - M.smooth(M.clamp((t - laT) / 0.3f, 0f, 1f))
        var x: Float; var y: Float; var z: Float
        when (lowAnim) {
            1 -> {
                // pulo até a borda: o quadril sobe com o clipe (sem voar acima e despencar) e assenta na posição pendurada; o resto vem dele
                val tf = (t - laT) * 30f
                val exz = M.smooth(M.clamp((tf - 9.5f) / 7.5f, 0f, 1f))   // só anda para a parede depois que os pés saem do chão: sem deslizar
                x = laS[0] + (lw0[0] - laS[0]) * exz
                z = laS[2] + (lw0[1] - laS[2]) * exz
                val ix = M.clamp(tf / 2f, 0f, 6.999f); val i0 = ix.toInt()
                val tab = JU_HIP[i0] + (JU_HIP[i0 + 1] - JU_HIP[i0]) * (ix - i0)
                val hangHip = yH + 0.32f
                val hy = laS[1] + tab + (hangHip - laS[1] - tab) * M.smooth(M.clamp((tf - 12f) / 12f, 0f, 1f))
                f.pinYon = true; f.pinZon = false; f.pinXon = false; f.pinW = 1f; f.pinY = hy
                y = f.y
                f.yaw = yaw + lowTurn * (1f - M.smooth(M.clamp(tf / 8f, 0f, 1f)))
                f.gripW = M.smooth(M.clamp((tf - 12.5f) / 4.5f, 0f, 1f))
                camYaw += M.angDiff(yaw + PI.toFloat(), camYaw) * min(1f, dt * 3.5f)
                if (!laIdle && tf >= 15f) { laIdle = true; f.play(LOW_IDLE, 0.3f, true) }
                if (tf >= 25f) { f.pinW = 0f; f.pinZon = true; f.x = x; f.y = yH; f.z = z; lowDone(); return }
            }
            2 -> if (poolClimb) {
                // o root do clipe é o movimento real: começa pendurado (mãos 1,25 m abaixo do topo) e termina em pé na borda
                val el = t - laT; val u = M.clamp(el / 0.35f, 0f, 1f); val e = 1f - (1f - u) * (1f - u)
                lowPos(l, -POOL_BACK + (trk[2] - trk0[2]), lw0); lowPos(l, -POOL_BACK, lwT)
                val ty = l.box.h - 1.25f + (trk[1] - trk0[1])
                x = lw0[0] + (laS[0] - lwT[0]) * (1f - e); z = lw0[1] + (laS[2] - lwT[1]) * (1f - e)
                y = ty + (laS[1] - (l.box.h - 1.25f)) * (1f - e)
                f.yaw = yaw + lowTurn * (1f - e)
                f.gripW = 0f
                if (f.time >= last / 30f - 0.001f) { f.x = x; f.y = y; f.z = z; lowUpDone(); return }
            } else {
                val y0 = trk0[1]; val z0 = trk0[2]; val x0 = trk0[0]
                val wy = M.clamp((trk[1] - y0) / (endY - y0), 0f, 1.2f); val wz = M.clamp((trk[2] - z0) / (endZ - z0), 0f, 1f)
                val lx = c * (trk[0] - x0) - 0f; val lz = -sn * (trk[0] - x0)
                x = lw0[0] + (lwT[0] - lw0[0]) * wz + lx; z = lw0[1] + (lwT[1] - lw0[1]) * wz + lz
                y = yH + (yT - yH) * wy
                f.yaw = yaw
                f.gripW = 1f - M.smooth(M.clamp((fr - 13f) / 9f, 0f, 1f))
                if (f.time >= last / 30f - 0.001f) { lowUpDone(); return }
            }
            else -> {
                val y0 = trk[1]; val yE = endY; val s0 = trk0[1]; val sz = trk0[2]
                val wy = M.clamp((trk[1] - endY) / (s0 - endY), 0f, 1.2f); val wz = M.clamp((trk[2] - endZ) / (sz - endZ), 0f, 1f)
                val lx = c * (trk[0] - endX); val lz = -sn * (trk[0] - endX)
                x = lw0[0] + (lwT[0] - lw0[0]) * wz + lx + (laS[0] - lwT[0]) * back
                z = lw0[1] + (lwT[1] - lw0[1]) * wz + lz + (laS[2] - lwT[1]) * back
                y = yH + (yT - yH) * wy + (laS[1] - yT) * back
                f.yaw = yaw + lowTurn * back
                f.gripW = M.smooth(M.clamp((fr - 12f) / 8f, 0f, 1f))
                camYaw += M.angDiff(yaw + PI.toFloat(), camYaw) * min(1f, dt * 3.5f) * M.smooth(M.clamp((t - laT) / 0.4f, 0f, 1f))
                // o quadril anda numa curva suave até a posição pendurada (o clipe, ao contrário, balança o corpo pra frente e pra trás)
                val eh = M.smooth(M.clamp((fr - 1f) / (last - 4f), 0f, 1f))
                val hx = lw0[0] + sn * -0.165f * 0f; val fwx = sin(yaw); val fwz = cos(yaw)
                // no final o quadril cai de uma vez: suaviza só essa parte (entra aos poucos e desce em curva)
                val hN = l.box.h + 0.39f; val hE = yH + 0.32f
                f.pinYon = true; f.pinYw = M.smooth(M.clamp((fr - 15f) / 3f, 0f, 1f)); f.pinY = hN + (hE - hN) * M.smooth(M.clamp((fr - 17f) / 12f, 0f, 1f))
                f.pinW = 1f; f.pinXon = true; f.pinZon = true
                f.pinX = laHip[0] + (lw0[0] - 0.165f * fwx - laHip[0]) * eh
                f.pinZ = laHip[2] + (lw0[1] - 0.165f * fwz - laHip[2]) * eh
                if (f.time >= last / 30f - 0.001f) { f.pinW = 0f; f.pinXon = false; f.pinYon = true; f.pinYw = 1f; f.x = x; f.y = y; f.z = z; lowDone(); return }
            }
        }
        f.x = x; f.y = y; f.z = z
    }
    private fun lowDone() {
        val f = P.f; val l = hang ?: return
        lowAnim = 0; mounted = true; mountedAt = t; settleT = t - 9f; downFrom.fill(0f); lowTurn = 0f; hangPrev = 0f
        f.gripW = 1f
        if (f.name != LOW_IDLE) f.play(LOW_IDLE, 0.25f, true)
    }
    private fun lowUpDone() {
        val f = P.f; val l = hang ?: return
        if (poolClimb) f.y = max(f.y, l.box.h) else { lowPos(l, LOW_TOP_IN, lwT); f.x = lwT[0]; f.z = lwT[1]; f.y = l.box.h }
        poolClimb = false; lowUpClip = LOW_UP
        lowAnim = 0; lowH = false; hang = null; hangUp = false; f.gripW = 0f; f.gripFlat = false; f.gripFace = false; f.gripOne = null; f.pinW = 0f; f.handW = 0f
        P.set(St.LOCO, t); P.spd = 0f; vy = 0f
        f.play("GS_Stand_Idle_Loop", 0.3f, true)
    }

    private fun downTick(dt: Float) {
        val f = P.f; val l = hang ?: run { downT = -1f; return }
        val tr = ledgeTracks[W_FROMTOP] ?: run { downT = -1f; return }
        val last = (tr.n - 1).toFloat(); val fr = min(f.time * 30f, last)
        tr.at(fr / 30f, trk)
        val x = alongX(l)
        val yaw0 = downStart[2]
        val k = 1f - M.smooth(M.clamp((t - downT) / 0.4f, 0f, 1f))
        // o fim da captura é acertado para o lugar exato de quem está pendurado
        val e = M.smooth(M.clamp((fr - 26f) / (last - DOWN_CUT - 26f), 0f, 1f))
        val endT = (tr.n - 1) * 4
        val fixY = -HANG_DOWN - tr.data[endT + 1]
        val fixZ = DOWN_EDGE + HANG_BACK - tr.data[endT + 2]
        val fixX = -tr.data[endT]
        // as pernas passam por fora da quina
        val tx = trk[0] + fixX * e; val tz = trk[2] + fixZ * e + DOWN_OUT * M.smooth(M.clamp((fr - 14f) / 10f, 0f, 1f)) * (1f - e)
        f.x = downStart[0] + cos(yaw0) * tx + sin(yaw0) * tz + downFrom[0] * k
        f.z = downStart[1] - sin(yaw0) * tx + cos(yaw0) * tz + downFrom[1] * k
        f.y = l.box.h + trk[1] + fixY * e
        f.yaw = yaw0 + trk[3] + downFrom[2] * k
        f.gripY = l.box.h + 0.05f; f.gripRest = 99f
        f.gripW = M.smooth(M.clamp((fr - DOWN_HANDS) / 9f, 0f, 1f))
        // a câmera vai para as costas dele, do lado de fora
        camYaw += M.angDiff(atan2(l.nx, l.nz) + PI.toFloat(), camYaw) * min(1f, dt * 3.5f) * M.smooth(M.clamp((fr - 6f) / 14f, 0f, 1f))
        if (f.time >= (last - DOWN_CUT) / 30f) {
            // as pernas ainda estão assentando: o resto do caminho vai junto com a mistura para pendurado
            downT = -1f; mountedAt = t - 1f
            downFrom[0] = f.x - (if (x) hangU else l.ex - l.nx * HANG_BACK); downFrom[1] = f.z - (if (x) l.ez - l.nz * HANG_BACK else hangU)
            downFrom[3] = f.y - (l.box.h - hd()); settleT = t
            f.play(LEDGE_IDLE, 0.5f, true); hangPrev = 0f
        }
    }
    private var settleT = -9f

    // ---------- escalada na parede ----------
    private val W_IDLE = "T_Wall_Climb_4Limbs_Hold_Idle"; private val W_UPL = "T_Wall_Climb_Up_LeftHand"; private val W_UPR = "T_Wall_Climb_Up_RightHand"
    private val W_DNL = "T_Wall_Climb_Down_LeftHand"; private val W_DNR = "T_Wall_Climb_Down_RightHand"; private val W_LEFT = "T_Wall_Climb_Left"; private val W_RIGHT = "T_Wall_Climb_Right"
    private val W_LEAP = "T_Climb_Leap_Up"; private val W_TOP = "T_Climb_End_toCliffTop"
    private val WALL_BACK = 0.52f
    private var wall: ClimbWall? = null; private var wRow = 0; private var wCol = 0; private var wMove: String? = null; private var wAlt = false; private var wAuto = false
    private val W_UPDL = "T_Wall_Climb_UpLeft"; private val W_UPDR = "T_Wall_Climb_UpRight"; private val W_DNDL = "T_Wall_Climb_DownLeft"; private val W_DNDR = "T_Wall_Climb_DownRight"
    private val W_HLEFT = "T_Wall_Climb_Left_HalfDistance"; private val W_HRIGHT = "T_Wall_Climb_Right_HalfDistance"
    private val W_OUTL = "T_Wall_Climb_OutwardCorner_Left"; private val W_OUTR = "T_Wall_Climb_OutwardCorner_Right"
    private val W_INL = "T_Wall_Climb_InwardCorner_Left"; private val W_INR = "T_Wall_Climb_InwardCorner_Right"
    private val W_STAND = "T_Wall_Climb_End_toStanding"; private val W_LOOK = "T_Wall_Climb_Look"
    private var wFace: ClimbFace? = null; private var wDC = 0; private var wDR = 0; private var wLook = ""; private var wLookX = 0f; private var wLookY = 0f; private var wLookZ = 0f

    // saltos entre paredes (de lado e para trás) e a descida pelo topo, com as animações do pacote
    private val W_JUMPL = "T_Climb_Leap_Left"; private val W_JUMPR = "T_Climb_Leap_Right"; private val W_JUMPB = "T_Climb_Leap_Behind"
    private val W_FROMTOP = "T_Climb_Start_fromCliffTop"
    private var wGap: ClimbFace? = null; private var wGapCol = 0; private var wGapT = -1f
    private var wGapWant = false; private var wBackWant = 0f; private var wDownT = -1f
    private val wGapFrom = FloatArray(4)

    /** quão longe ([out]\[0], para fora) e em que coluna ([out]\[1]) o ponto está de uma face; false = fora da largura dela */
    private fun faceAt(fc: ClimbFace, x: Float, z: Float, out: FloatArray): Boolean {
        val rx = x - fc.x; val rz = z - fc.z
        out[0] = -(rx * fc.fx + rz * fc.fz); out[1] = (rx * fc.lx + rz * fc.lz) / ClimbWall.HC
        // do lado de uma quina de dentro a face continua até a outra parede
        return out[1] > fc.lo - (if (fc.rightIn) 1.75f else 0.55f) && out[1] < fc.hi + (if (fc.leftIn) 1.75f else 0.55f)
    }
    private val faceTmp = FloatArray(2)

    private fun wallBegin(fc: ClimbFace, col: Int, row: Int) {
        wall = course.walls.first(); hang = null; wRow = row; wCol = col; wFace = fc; wLook = ""; wMove = null; wAuto = false
        wGap = null; wGapWant = false; wBackWant = 0f; wDownT = -1f; P.f.gripFlat = false
    }

    private fun tryWall(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || f.y > 0.3f || !f.has(W_IDLE)) return false
        val a = if (stickMag() > 0.3f) stickYaw() else f.yaw
        val reach = if (P.spd < 2.2f) 1.5f else 3.0f
        var best: ClimbFace? = null; var dist = reach; var at = 0f
        for (fc in course.faces) {
            if (cos(M.angDiff(a, fc.yaw)) < 0.7f || !faceAt(fc, f.x, f.z, faceTmp)) continue
            if (faceTmp[0] in 0.2f..dist) { best = fc; dist = faceTmp[0]; at = faceTmp[1] }
        }
        val fc = best ?: return false
        val run = P.spd >= 2.2f && dist > 1.2f
        val col = M.clamp(Math.round(at).toFloat(), fc.lo.toFloat(), fc.hi.toFloat()).toInt()
        val row = if (run) 2 else 0
        if (!startMount(run, fc.x + fc.lx * col * ClimbWall.HC, fc.z + fc.lz * col * ClimbWall.HC, fc.yaw, dist, f.y, ClimbWall.Y0 + row * ClimbWall.ROW)) return false
        wallBegin(fc, col, row)
        return true
    }

    /** AGACHAR no topo, perto da borda de uma face escalável: vira e desce para a parede */
    private fun tryWallDown(): Boolean {
        val f = P.f
        if (P.st != St.LOCO || abs(f.y - ClimbWall.H) > 0.25f || !f.has(W_FROMTOP)) return false
        var best: ClimbFace? = null; var score = 9f; var at = 0f
        for (fc in course.faces) {
            if (!faceAt(fc, f.x, f.z, faceTmp)) continue
            val inside = -faceTmp[0]
            if (inside < -0.15f || inside > 1.1f) continue
            // vale a borda mais perto, de preferência a que ele está encarando
            val s = inside + 0.2f * (1f - cos(M.angDiff(f.yaw, fc.yaw + PI.toFloat())))
            if (s < score && (s < 1.25f)) { best = fc; score = s; at = faceTmp[1] }
        }
        val fc = best ?: return false
        wallBegin(fc, M.clamp(Math.round(at).toFloat(), fc.lo.toFloat(), fc.hi.toFloat()).toInt(), ClimbWall.TOP_ROW)
        P.set(St.HANG, t); P.move = null; mounted = true; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear(); f.gripW = 0f
        wGapFrom[0] = f.x; wGapFrom[1] = f.y; wGapFrom[2] = f.z; wGapFrom[3] = f.yaw; wGapT = t
        wallPlay(W_FROMTOP, 1.2f)
        f.play(W_FROMTOP, 0.25f, false, 1.2f, 0f)
        return true
    }

    /** ângulo de câmera próprio da face (ou da face para onde está saltando); NaN = seguir o personagem */
    private fun camFace(): Float {
        val from = wFace ?: return Float.NaN
        val to = wGap ?: return from.camYaw
        if (from.camYaw.isNaN() || to.camYaw.isNaN()) return to.camYaw
        // gira conforme ele atravessa o vão (girar antes levaria a câmera para dentro da quina ao lado)
        val ax = wallX(from, wCol); val az = wallZ(from, wCol)
        val dx = wallX(to, wGapCol) - ax; val dz = wallZ(to, wGapCol) - az
        val u = M.clamp(((P.f.x - ax) * dx + (P.f.z - az) * dz) / (dx * dx + dz * dz), 0f, 1f)
        return from.camYaw + M.angDiff(to.camYaw, from.camYaw) * M.smooth(u)
    }

    private fun wallY(row: Int) = ClimbWall.Y0 + row * ClimbWall.ROW

    /** onde o corpo fica na face: coluna [col], com a distância certa da parede */
    private fun wallX(fc: ClimbFace, col: Int) = fc.x + fc.lx * col * ClimbWall.HC - fc.fx * WALL_BACK
    private fun wallZ(fc: ClimbFace, col: Int) = fc.z + fc.lz * col * ClimbWall.HC - fc.fz * WALL_BACK

    private fun wallTick() {
        val f = P.f; val fc = wFace
        if (wall == null || fc == null) return
        if (!mounted) {
            if (!mountTick()) return
            mounted = true; f.play(W_IDLE, 0.22f, true)
        }
        val bx = wallX(fc, wCol); val by = wallY(wRow); val bz = wallZ(fc, wCol)
        if (wGap != null) { gapTick(fc, bx, by, bz); return }
        if (wLook.isNotEmpty()) { lookTick(fc, bx, by, bz); return }
        val m = wMove
        if (m == null) {
            f.x = bx; f.y = by; f.z = bz; f.yaw = fc.yaw
            if (t < wBackWant && fc.back != null) { startBack(fc); return }
            if (!wallNext() && f.name != W_IDLE) f.play(W_IDLE, 0.18f, true)
            return
        }
        val tr = ledgeTracks[m]
        if (tr == null || f.name != m) { wMove = null; return }
        val last = (tr.n - 1).toFloat(); val fr = min(f.time * 30f, last)
        tr.at(fr / 30f, trk)
        val endX = tr.data[(tr.n - 1) * 4]; val endY = tr.data[(tr.n - 1) * 4 + 1]
        if (m == W_FROMTOP) { fromTopTick(fc, tr, fr, last, bx, bz); return }
        val corner = m == W_OUTL || m == W_OUTR || m == W_INL || m == W_INR
        // ajusta o deslocamento da animação à grade das barras
        val sy = if (m == W_TOP) (ClimbWall.H - by) / endY else if (wDR != 0) wDR * ClimbWall.ROW / endY else 1f
        val sx = if (wDC != 0 && !corner) abs(wDC) * ClimbWall.HC / abs(endX) else 1f
        val tx = trk[0] * sx; val tz = trk[2]
        f.x = bx + fc.lx * tx + fc.fx * tz; f.z = bz + fc.lz * tx + fc.fz * tz; f.y = by + trk[1] * sy
        f.yaw = fc.yaw + trk[3]
        if (m == W_OUTL || m == W_OUTR) {   // na quina de fora o corpo abre um pouco para não raspar nela
            val k = 0.085f * sin(PI.toFloat() * fr / last)
            f.x -= sin(f.yaw) * k; f.z -= cos(f.yaw) * k
        }
        if (m == W_TOP) {
            val k = 0.22f * M.smooth(M.clamp((fr - 16f) / 14f, 0f, 1f))
            f.x += fc.fx * k; f.z += fc.fz * k
            if (fr >= last - 0.6f) wallLeave(ClimbWall.H)
            return
        }
        if (m == W_STAND) {
            if (fr >= last - 0.6f) wallLeave(0f)
            return
        }
        // as mãos chegam antes do fim: quem continua empurrando já emenda no próximo passo
        val early = if (m == W_LEAP || corner) 1f else 3.5f
        val more = stickMag() > 0.4f || wAuto
        if (fr >= last - (if (more) early else 0.6f)) {
            var face = fc
            if (corner) {
                val toLeft = m == W_OUTL || m == W_INL
                val nf = (if (toLeft) fc.left else fc.right)
                if (nf != null) { wCol = if (toLeft) fc.leftCol else fc.rightCol; face = nf; wFace = nf }
            } else wCol += wDC
            wRow += wDR; wDC = 0; wDR = 0; wMove = null
            f.x = wallX(face, wCol); f.y = wallY(wRow); f.z = wallZ(face, wCol); f.yaw = face.yaw
            if (t < wBackWant && face.back != null) startBack(face) else if (!wallNext()) f.play(W_IDLE, 0.2f, true)
        }
    }

    /** a animação começa em pé no topo, de frente para fora, e termina pendurado de frente para a parede */
    private fun fromTopTick(fc: ClimbFace, tr: MTrack, fr: Float, last: Float, bx: Float, bz: Float) {
        val f = P.f
        val e = (tr.n - 1) * 4
        val out = fc.yaw + PI.toFloat(); val c = cos(out); val s = sin(out)
        val dx = trk[0] - tr.data[e]; val dz = trk[2] - tr.data[e + 2]
        val k = 1f - M.smooth(M.clamp((t - wGapT) / 0.35f, 0f, 1f))
        // de onde ele apertou o botão até o ponto em que a animação começa
        val sx = bx - c * tr.data[e] - s * tr.data[e + 2]; val sz = bz + s * tr.data[e] - c * tr.data[e + 2]
        f.x = bx + c * dx + s * dz + (wGapFrom[0] - sx) * k; f.z = bz - s * dx + c * dz + (wGapFrom[2] - sz) * k
        f.y = ClimbWall.H + trk[1] * (ClimbWall.H - wallY(ClimbWall.TOP_ROW)) / -tr.data[e + 1]
        f.yaw = out + trk[3] + M.angDiff(wGapFrom[3], out) * k
        if (fr >= last - 0.6f) {
            wMove = null; f.x = bx; f.y = wallY(wRow); f.z = bz; f.yaw = fc.yaw
            if (!wallNext()) f.play(W_IDLE, 0.25f, true)
        }
    }

    private fun wallLeave(y: Float) {
        wall = null; wFace = null; wMove = null; wAuto = false; wGap = null; wGapWant = false; wBackWant = 0f; P.f.y = y; svx = 0f; svz = 0f; P.spd = 0f
        P.st = St.LOCO; mmT = 0f; hold = 0.35f
    }

    private fun wallPlay(n: String, speed: Float, dc: Int = 0, dr: Int = 0) { wMove = n; wDC = dc; wDR = dr; P.f.play(n, 0.12f, false, speed, 0f) }

    /** escolhe o próximo passo conforme o analógico; false = fica parado segurando a parede */
    private fun wallNext(): Boolean {
        val fc = wFace ?: return false
        val mag = hypot(input.stickX, input.stickY)
        // analógico em relação à tela (a câmera fica atrás): cima = sobe, esquerda = esquerda do personagem
        val ux = if (mag > 0.4f) -input.stickX / mag else 0f      // positivo = esquerda
        val uy = if (mag > 0.4f) input.stickY / mag else 0f
        val up = if (uy > 0.38f) 1 else if (uy < -0.38f) -1 else 0
        val side = if (ux > 0.38f) 1 else if (ux < -0.38f) -1 else 0
        if (up < 0) wAuto = false
        if (up < 0 && side == 0 && fc.back != null) {
            if (wDownT < 0f) wDownT = t
            if (t - wDownT < 0.25f) return false
        } else if (up >= 0) wDownT = -1f
        val room = if (side > 0) fc.hi - wCol else if (side < 0) wCol - fc.lo else 0
        if (wAuto || up > 0) {
            if (wRow >= ClimbWall.TOP_ROW) { wallPlay(W_TOP, 1.25f); return true }
            if (!wAuto && side != 0 && room > 0) { wallPlay(if (side > 0) W_UPDL else W_UPDR, 1.45f, side, 1); return true }
            wAlt = !wAlt; wallPlay(if (wAlt) W_UPL else W_UPR, if (wAuto) 1.9f else 1.5f, 0, 1); return true
        }
        if (up < 0) {
            if (wRow > 0) {
                if (side != 0 && room > 0) { wallPlay(if (side > 0) W_DNDL else W_DNDR, 1.45f, side, -1); return true }
                wAlt = !wAlt; wallPlay(if (wAlt) W_DNL else W_DNR, 1.5f, 0, -1); return true
            }
            // embaixo: desce até ficar em pé no chão
            if (side == 0) { wallPlay(W_STAND, 1.2f); return true }
        }
        if (side == 0) return false
        if (room >= 2) { wallPlay(if (side > 0) W_LEFT else W_RIGHT, 1.45f, side * 2); return true }
        if (room == 1) { wallPlay(if (side > 0) W_HLEFT else W_HRIGHT, 1.25f, side); return true }
        // acabou a face: dobra a quina, se houver continuação; senão olha para aquele lado
        val next = if (side > 0) fc.left else fc.right
        if (next != null) {
            val inward = if (side > 0) fc.leftIn else fc.rightIn
            wallPlay(if (side > 0) (if (inward) W_INL else W_OUTL) else (if (inward) W_INR else W_OUTR), 1.25f); return true
        }
        startLook(if (side > 0) "Left" else "Right"); return true
    }

    // olhar para o lado, pendurado numa mão só
    private fun startLook(dir: String) {
        if (!P.f.has(W_LOOK + dir + "_Start")) return
        wLook = W_LOOK + dir; wGapWant = false; wLookX = 0f; wLookY = 0f; wLookZ = 0f; P.f.play(wLook + "_Start", 0.15f, false, 1.2f, 0f)
    }

    private fun lookTick(fc: ClimbFace, bx: Float, by: Float, bz: Float) {
        val f = P.f
        val still = (if (wLook.endsWith("Left")) -input.stickX else input.stickX) > 0.35f && abs(input.stickY) < 0.4f && !wAuto
        val tr = ledgeTracks[f.name]
        var tx = wLookX; var ty = wLookY; var tz = wLookZ
        if (tr != null) {
            tr.at(f.time, trk)
            if (!f.name.endsWith("_Loop")) { tx += trk[0]; ty += trk[1]; tz += trk[2] }
        }
        f.x = bx + fc.lx * tx + fc.fx * tz; f.z = bz + fc.lz * tx + fc.fz * tz; f.y = by + ty; f.yaw = fc.yaw
        val done = tr == null || f.time * 30f >= tr.n - 1.5f
        // já virado para o outro lado: salta
        if (wGapWant && (f.name.endsWith("_Loop") || (f.name.endsWith("_Start") && f.time * 30f >= 9f))) { startGap(fc); return }
        when {
            f.name.endsWith("_Start") && done -> { wLookX = tx; wLookY = ty; wLookZ = tz; if (still) f.play(wLook + "_Loop", 0.1f, true) else f.play(wLook + "_End", 0.1f, false, 1.3f, 0f) }
            f.name.endsWith("_Loop") && !still -> f.play(wLook + "_End", 0.18f, false, 1.3f, 0f)
            f.name.endsWith("_End") && done -> { wLook = ""; f.play(W_IDLE, 0.2f, true) }
        }
    }

    /** a parede que se alcança saltando para o lado para onde se está olhando */
    private fun gapAhead(fc: ClimbFace) = if (wLook.endsWith("Left")) fc.leftGap else if (wLook.endsWith("Right")) fc.rightGap else null

    private fun startGap(fc: ClimbFace) {
        val to = gapAhead(fc) ?: return
        val left = wLook.endsWith("Left")
        startJump(to, if (left) fc.leftGapCol else fc.rightGapCol, if (left) W_JUMPL else W_JUMPR)
    }

    private fun startBack(fc: ClimbFace) {
        val to = fc.back ?: return
        startJump(to, (fc.backSum - wCol).coerceIn(to.lo, to.hi), W_JUMPB)
    }

    private fun startJump(to: ClimbFace, col: Int, clip: String) {
        val f = P.f; if (!f.has(clip)) return
        wGap = to; wGapCol = col; wGapT = t; wGapWant = false; wBackWant = 0f; wDownT = -1f; wLook = ""; wMove = null; wDC = 0; wDR = 0; wAuto = false
        wGapFrom[0] = f.x; wGapFrom[1] = f.y; wGapFrom[2] = f.z; wGapFrom[3] = f.yaw
        f.play(clip, 0.22f, false, 1.15f, 0f); audio.whoosh()
    }

    private fun gapTick(fc: ClimbFace, bx: Float, by: Float, bz: Float) {
        val f = P.f; val to = wGap ?: return
        val tr = ledgeTracks[f.name]
        if (tr == null) { wGap = null; return }
        val last = (tr.n - 1).toFloat(); val fr = min(f.time * 30f, last); val e = (tr.n - 1) * 4
        tr.at(fr / 30f, trk)
        // estica o deslocamento da animação até o ponto exato da outra parede
        val ex = wallX(to, wGapCol) - bx; val ez = wallZ(to, wGapCol) - bz
        val along = ex * fc.lx + ez * fc.lz; val ahead = ex * fc.fx + ez * fc.fz
        val behind = f.name == W_JUMPB
        // quanto do percurso já foi: guia a parte que a animação não tem (trocar de coluna no salto para trás)
        val u = M.smooth(M.clamp((fr - 17f) / (last - 21f), 0f, 1f))
        val tx = if (behind) trk[0] + (along - tr.data[e]) * u else trk[0] * along / tr.data[e]
        val tz = if (behind) trk[2] * ahead / tr.data[e + 2] else trk[2] + ahead * u
        val k = 1f - M.smooth(M.clamp((t - wGapT) / 0.25f, 0f, 1f))
        f.x = bx + fc.lx * tx + fc.fx * tz + (wGapFrom[0] - bx) * k; f.z = bz + fc.lz * tx + fc.fz * tz + (wGapFrom[2] - bz) * k
        f.y = by + trk[1] + (wGapFrom[1] - by) * k
        f.yaw = fc.yaw + trk[3]
        if (fr >= last - 0.6f) {
            wFace = to; wCol = wGapCol; wGap = null
            f.x = wallX(to, wCol); f.y = by; f.z = wallZ(to, wCol); f.yaw = to.yaw
            f.play(W_IDLE, 0.2f, true); audio.whoosh()
        }
    }

    /** PULAR na parede: um salto para cima na parede (olhando para outra parede, salta até ela); perto do topo, sobe de uma vez */
    private fun wallJump() {
        val fc = wFace
        if (wall == null || fc == null || wGap != null) return
        if (mounted && gapAhead(fc) != null) { wGapWant = true; return }
        // para baixo + PULAR, com parede atrás: salta para ela
        if (mounted && wLook.isEmpty() && input.stickY < -0.4f && abs(input.stickX) < 0.5f && wMove != W_FROMTOP) {
            val m = wMove
            if (m == null) { if (fc.back != null) { startBack(fc); return } }
            else if ((m == W_DNL || m == W_DNR) && fc.back != null && P.f.time * 30f < 7f) { startBack(fc); return }
            else if (m != W_TOP) { wBackWant = t + 0.9f; return }
        }
        if (mounted && wMove == null && wLook.isEmpty() && wRow + 3 <= ClimbWall.TOP_ROW && P.f.has(W_LEAP)) { wallPlay(W_LEAP, 1.25f, 0, 3); audio.whoosh() }
        else wAuto = true
    }

    private val W_FALL = "T_Wall_Climb_DeathFall_"
    private fun dropWall() {
        val f = P.f; if (wall == null || (wMove == W_FROMTOP && f.time * 30f < 44f)) return
        // solta empurrando-se para longe da face em que está
        val face = wFace?.yaw ?: 0f
        wall = null; wFace = null; wMove = null; wLook = ""; wAuto = false; wGap = null; wGapWant = false; f.yaw = face; svx = -sin(face) * 0.9f; svz = -cos(face) * 0.9f; P.spd = 0.9f; f.y = max(f.y, 0.02f)
        airKind = "Stand"; airDir = "B"
        P.set(St.AIR, t); airPhase = 1; vy = 0f; peakY = f.y
        // de muito alto, cai se debatendo
        if (f.y > 1.4f && f.has(W_FALL + "Start")) playGs(W_FALL + "Start", 0.18f) else playGs("GS_Jump_Loop_Fall", 0.25f, loop = true)
    }

    // ---------- correr pela parede ----------
    private enum class Wm { START, CYCLE, FINISH, JUMP, HOP }
    // salto de uma parede para a outra
    private class Hop(val t0: Float, val dur: Float, val a0: Float, val a1: Float, val l0: Float, val l1: Float, val y0: Float, val y1: Float, val to: Side)
    private var hop: Hop? = null; private var wrAgain = false; private var wrChain = false; private var wrOn = 0f
    private var wrM = Wm.START; private var wrSide = 1f; private var wrYaw = 0f; private var wrPlane = 0f; private var wrEnd = 0f
    private var wrFr = 0f; private var wrAlong = 0f; private var wrD = 0f; private var wrD0 = 0f; private var wrBaseY = 0f; private var wrY0 = 0f
    private var wrLeft = -9f; private var wrT0 = 0f; private var wrOff = 0f; private var wrWant = 0f; private var wrClip = ""; private var wrTau = 0f; private var wrV = 0f
    private val wrBase = FloatArray(3)
    private val WR_D = 0.56f          // distância do corpo à parede para os pés encostarem nela (medida da captura)
    private val WR_H = 1.42f          // altura em que ele corre
    private val WR_STEP = 3.75f / 16f // avanço por quadro da corrida
    private val WR_CYCLE = 0.55f      // segundos correndo na parede antes de começar a descida final
    private val WR_FALL = 1.25f       // duração de toda a queda, do ponto alto ao chão
    private val WR_LAND = 21f; private val WR_OUT = 22f   // quadros da saída: pé no chão / volta à corrida
    private class Side(val yaw: Float, val side: Float, val plane: Float, val dist: Float, val along: Float, val start: Float, val end: Float)

    /** parede alta ao lado, mais ou menos paralela à direção da corrida */
    private fun sideWall(x: Float, z: Float, floor: Float, dir: Float): Side? {
        val q = (PI / 2).toFloat()
        val yaw = Math.round(dir / q) * q
        if (abs(M.angDiff(dir, yaw)) > 0.4f) return null
        val fx = Math.round(sin(yaw)).toFloat(); val fz = Math.round(cos(yaw)).toFloat()
        val lx = fz; val lz = -fx                       // esquerda do personagem
        val pa = x * fx + z * fz; val pl = x * lx + z * lz
        var best: Side? = null
        for (b in course.boxes) {
            if (!b.solid || b.angle != 0f || b.h - floor < 2.8f || b.y0 > floor + 0.3f) continue
            val a1 = b.x0 * fx + b.z0 * fz; val a2 = b.x1 * fx + b.z1 * fz; val l1 = b.x0 * lx + b.z0 * lz; val l2 = b.x1 * lx + b.z1 * lz
            val a0 = min(a1, a2); val an = max(a1, a2); val l0 = min(l1, l2); val ln = max(l1, l2)
            val side = if (pl < l0) 1f else if (pl > ln) -1f else continue
            val plane = if (side > 0f) l0 else ln
            val d = (plane - pl) * side
            if (d > 1.7f || an - pa < 3.0f || a0 - pa > 3.0f) continue
            // logo depois de saltar, não gruda de novo na mesma parede (assim dá para trocar de lado)
            if (t - wrLeft < 0.9f && plane == wrPlane && side == wrSide) continue
            if (best == null || d < best.dist) best = Side(yaw, side, plane, d, pa, a0, an)
        }
        return best
    }

    private fun wrName(k: String) = "P_WH_" + (if (wrSide > 0f) "L" else "R") + "_" + k

    private fun wrPlay(k: String, fade: Float) {
        wrClip = wrName(k); wrFr = 0f
        P.f.playInPlace(wrClip, null, fade, false, 0f, 0f)
    }

    private fun startWallRun(): Boolean {
        val f = P.f
        val air = P.st == St.AIR
        if (!f.has("P_WH_L_Cycle") || (P.st != St.LOCO && !air)) return false
        if (!air && (P.spd < 3.2f || f.y > 0.3f)) return false
        if (air && airPhase >= 2) return false
        val dir = if (air) f.yaw else if (stickMag() > 0.3f) stickYaw() else f.yaw
        val floor = if (air) Arena.ground(f.x, f.z, f.y) else f.y
        if (air && f.y - floor !in 0.15f..2.4f) return false
        val w = sideWall(f.x, f.z, floor, dir)
        if (w == null) {
            // saindo de um salto da parede: o comando vale para a próxima que aparecer
            if (air && t - wrLeft < 0.9f) { wrWant = t + 0.45f; return true }
            return false
        }
        // a parede ainda não começou: guarda o comando
        val gap = w.start - w.along
        if (gap > (if (air) 0.3f else 0.8f)) {
            if (!air && gap > 0.5f + P.spd * 0.4f) return false   // longe demais: é um pulo normal
            wrWant = t + 0.45f; return true
        }
        wrWant = 0f; wrAgain = false; hop = null; wrOn = t
        wrSide = w.side; wrYaw = w.yaw; wrPlane = w.plane; wrEnd = w.end; wrAlong = w.along; wrD0 = w.dist; wrD = w.dist
        wrOff = M.angDiff(f.yaw, w.yaw); wrT0 = t; wrTau = 0f
        wrBaseY = floor; wrY0 = f.y
        P.set(St.WALLRUN, t); P.move = null; f.vx = 0f; f.vz = 0f; idleFor = 0f; queued.clear()
        f.gripW = 0f; f.footW = 0f; f.anchorW = 0f; f.mix = null
        if (air) { wrM = Wm.CYCLE; wrPlay("Cycle", 0.2f) } else { wrM = Wm.START; wrPlay("Start", 0.14f) }
        wrChain = nextWall() != null
        audio.whoosh()
        return true
    }

    /** PULAR: começa a corrida na parede ou salta dela */
    private fun wallRunPress(): Boolean {
        if (P.st != St.WALLRUN) return startWallRun()
        val on = wrM == Wm.CYCLE || (wrM == Wm.START && wrFr >= 9f)
        if (wrM == Wm.HOP || (wrM == Wm.START && wrFr < 9f)) { wrAgain = true; return true }   // apertou cedo: salta assim que firmar
        val next = if (on || (wrM == Wm.FINISH && wrFr < 15f)) nextWall() else null
        if (next != null) hopTo(next)
        else if (on || (wrM == Wm.FINISH && wrFr < 10f)) jumpOffWall()
        else if (wrM == Wm.JUMP) wrWant = t + 0.6f
        return true
    }

    /** parede do outro lado, um pouco à frente, que dá para alcançar com um salto */
    private fun nextWall(): Side? {
        val fx = Math.round(sin(wrYaw)).toFloat(); val fz = Math.round(cos(wrYaw)).toFloat()
        val lx = fz; val lz = -fx
        val lat = wrPlane - wrSide * wrD
        val side = -wrSide
        var best: Side? = null
        for (b in course.boxes) {
            if (!b.solid || b.angle != 0f || b.h - wrBaseY < 2.8f || b.y0 > wrBaseY + 0.3f) continue
            val a1 = b.x0 * fx + b.z0 * fz; val a2 = b.x1 * fx + b.z1 * fz; val l1 = b.x0 * lx + b.z0 * lz; val l2 = b.x1 * lx + b.z1 * lz
            val a0 = min(a1, a2); val an = max(a1, a2)
            val plane = if (side > 0f) min(l1, l2) else max(l1, l2)
            val d = (plane - lat) * side
            // precisa estar do outro lado, a um salto de distância, com parede suficiente para correr
            if (d !in 1.2f..3.8f || a0 - wrAlong > 5.5f || an - wrAlong < 4.4f) continue
            if (best == null || a0 < best.start) best = Side(wrYaw, side, plane, d, wrAlong, a0, an)
        }
        return best
    }

    /** empurra com o pé, voa em arco até a outra parede e continua correndo nela */
    private fun hopTo(w: Side) {
        val f = P.f
        val a1 = M.clamp(wrAlong + 3.7f, w.start + 0.6f, w.end - 2.4f)
        val dur = M.clamp((a1 - wrAlong) / 6.8f, 0.46f, 0.7f)
        hop = Hop(t, dur, wrAlong, a1, wrPlane - wrSide * wrD, w.plane - w.side * WR_D, f.y, wrBaseY + 1.34f, w)
        wrM = Wm.HOP; wrAgain = false; wrChain = true
        wrPlay("Jump_F", 0.1f)
        P.invulnFrom = t; P.invulnTo = t + 1.5f
        audio.whoosh()
    }

    private fun hopTick(dt: Float) {
        val f = P.f; val h = hop ?: return
        val u = M.clamp((t - h.t0) / h.dur, 0f, 1f)
        val oldSide = -h.to.side
        wrAlong = M.lerp(h.a0, h.a1, u)
        val lat = M.lerp(h.l0, h.l1, M.lerp(u, M.smooth(u), 0.5f))
        val fx = Math.round(sin(wrYaw)).toFloat(); val fz = Math.round(cos(wrYaw)).toFloat()
        f.x = wrAlong * fx + lat * fz; f.z = wrAlong * fz - lat * fx
        f.y = M.lerp(h.y0, h.y1, u) + 0.42f * 4f * u * (1f - u)
        // o corpo vira na direção do salto e volta a ficar de lado ao chegar
        f.yaw = wrYaw - oldSide * 0.42f * sin(PI.toFloat() * u)
        val land = "P_WH_" + (if (h.to.side > 0f) "L" else "R") + "_Cycle"
        if (u < 0.52f) { wrFr = M.lerp(1f, 10f, u / 0.52f); f.time = wrFr / 30f }
        else {
            // no meio do voo já se arma para a parede nova: mão e pés procurando o apoio
            if (wrClip != land) { wrClip = land; wrFr = 10f; f.playInPlace(land, null, h.dur * 0.4f, false, 0f, wrFr / 30f) }
            wrFr += dt * 30f; if (wrFr >= 16f) wrFr -= 16f
            f.time = wrFr / 30f
        }
        if (u >= 1f) {
            wrSide = h.to.side; wrPlane = h.to.plane; wrEnd = h.to.end; wrD = WR_D; wrOff = 0f
            wrM = Wm.CYCLE; wrTau = 0f; wrT0 = t; wrY0 = f.y; wrOn = t; hop = null
            f.yaw = wrYaw
            audio.whoosh()
        }
    }

    private fun jumpOffWall() {
        val f = P.f
        // analógico para o lado de fora: salta virando; senão salta para a frente
        val away = if (stickMag() > 0.4f) -wrSide * sin(M.angDiff(stickYaw(), wrYaw)) else 0f
        wrM = Wm.JUMP
        wrBase[0] = f.x; wrBase[1] = f.y; wrBase[2] = f.z
        wrPlay(if (away > 0.7f) "Jump_90_" + (if (wrSide > 0f) "R" else "L") else "Jump_F", 0.1f)
        audio.whoosh()
    }

    private fun wallRunTick(dt: Float, moveYaw: Float, moving: Boolean) {
        val f = P.f; val tr = ledgeTracks[wrClip]
        if (tr == null) { dropWallRun(); return }
        if (wrM == Wm.HOP) { hopTick(dt); return }
        if (wrAgain && wrM == Wm.CYCLE && t - wrOn > 0.14f) { wrAgain = false; val n = nextWall(); if (n != null) hopTo(n) else jumpOffWall(); return }
        val prev = wrFr
        wrFr += dt * 30f
        val blend = M.smooth(M.clamp((t - wrT0) / 0.22f, 0f, 1f))
        if (wrM != Wm.JUMP) {
            // algo no caminho: solta antes de atravessar
            val ax = f.x + sin(wrYaw) * 0.9f; val az = f.z + cos(wrYaw) * 0.9f
            if (course.boxes.any { it.solid && ax > it.x0 - 0.2f && ax < it.x1 + 0.2f && az > it.z0 - 0.2f && az < it.z1 + 0.2f && it.h > f.y + 0.15f && it.y0 < f.y + 1.6f }) { dropWallRun(); return }
        }
        if (wrM == Wm.JUMP) {
            val fr = min(wrFr, 15f); f.time = fr / 30f
            tr.at(fr / 30f, trk)
            val c = cos(wrYaw); val s = sin(wrYaw)
            f.x = wrBase[0] + c * trk[0] + s * trk[2]; f.z = wrBase[2] - s * trk[0] + c * trk[2]
            f.y = wrBase[1] + trk[1]; f.yaw = wrYaw + trk[3]
            if (wrFr >= 15f) {
                tr.at(12f / 30f, trk0)
                val dx = (trk[0] - trk0[0]) * 10f; val dz = (trk[2] - trk0[2]) * 10f
                endWallRun(c * dx + s * dz, -s * dx + c * dz, -0.4f)
            }
            return
        }
        when (wrM) {
            Wm.START -> {
                val fr = min(wrFr, 20f); f.time = fr / 30f
                tr.at(prev.coerceAtMost(20f) / 30f, trk0); tr.at(fr / 30f, trk)
                wrAlong += trk[2] - trk0[2]
                wrD = M.lerp(wrD0, WR_D, M.smooth(M.clamp(fr / 10f, 0f, 1f)))
                f.y = wrBaseY + trk[1]
                if (wrFr >= 20f) { val extra = wrFr - 20f; wrM = Wm.CYCLE; wrPlay("Cycle", 0.1f); wrFr = extra; wrY0 = f.y }
            }
            Wm.CYCLE -> {
                if (!wrChain && nextWall() != null) wrChain = true
                wrAlong += (wrFr - prev) * WR_STEP
                if (wrFr >= 16f) wrFr -= 16f
                f.time = wrFr / 30f
                wrD = M.lerp(wrD, WR_D, min(1f, dt * 12f))
                // vai perdendo altura: começa quase reto e cai cada vez mais, como o peso puxando
                wrTau += dt
                val fall = if (wrChain) 1.55f else WR_FALL   // com outra parede para saltar há mais tempo de reagir
                val k = wrTau / fall
                f.y = M.lerp(wrY0, wrBaseY + WR_H * (1f - k * k), blend)
                // acabou o embalo ou a parede: desce correndo até o chão
                if (wrTau >= (if (wrChain) 0.72f else WR_CYCLE) || wrEnd - wrAlong < 1.3f) {
                    wrM = Wm.FINISH; wrPlay("Finish", 0.14f); wrY0 = f.y
                    wrV = M.clamp(-2f * WR_H * wrTau / (fall * fall) * (WR_LAND / 30f), -2f * max(0f, f.y - wrBaseY), 0f)
                }
            }
            Wm.FINISH -> {
                val fr = min(wrFr, WR_OUT); f.time = fr / 30f
                val p = prev.coerceAtMost(WR_OUT)
                tr.at(p / 30f, trk0); tr.at(fr / 30f, trk)
                // não perde velocidade: pisa no chão já correndo
                wrAlong += max(trk[2] - trk0[2], (fr - p) * 0.2f)
                wrD = WR_D - wrSide * trk[0]
                // mesma curva da descida, chegando ao chão no quadro em que o pé da captura toca
                val u = M.clamp(fr / WR_LAND, 0f, 1f); val h = wrY0 - wrBaseY
                f.y = wrBaseY + max(0f, h + wrV * u - (h + wrV) * u * u)
                if (wrFr >= WR_OUT) {
                    wrPlace(blend)
                    val sp = if (moving) 6.6f else 4.2f
                    svx = sin(wrYaw) * sp; svz = cos(wrYaw) * sp; P.spd = sp
                    f.y = Arena.ground(f.x, f.z, f.y)
                    P.st = St.LOCO; mmT = 0f; hold = 0f
                    audio.whoosh()
                    return
                }
            }
            else -> {}
        }
        wrPlace(blend)
    }

    private fun wrPlace(blend: Float) {
        val f = P.f
        val fx = Math.round(sin(wrYaw)).toFloat(); val fz = Math.round(cos(wrYaw)).toFloat()
        val lat = wrPlane - wrSide * wrD
        f.x = wrAlong * fx + lat * fz; f.z = wrAlong * fz - lat * fx
        f.yaw = wrYaw + wrOff * (1f - blend)
    }

    private fun endWallRun(vx: Float, vz: Float, up: Float) {
        val f = P.f
        val buffered = wrWant; wrLeft = t
        // o root volta para baixo do quadril sem o corpo sair do lugar
        f.bone("Hips", boneTmp)
        val d = boneTmp[1] - f.y - 0.95f
        f.y += d; f.out.hips[1] -= d
        svx = vx; svz = vz; P.spd = hypot(vx, vz)
        airKind = "Run"; airDir = "F"; barFreeT = t; wrWant = buffered
        P.set(St.AIR, t); airPhase = 1; vy = up; peakY = f.y; idleFor = 0f
        playGs("GS_Jump_Loop_Fall", 0.3f, loop = true)
    }

    private fun dropWallRun() {
        if (P.st != St.WALLRUN) return
        val out = 1.2f * wrSide
        endWallRun(sin(wrYaw) * 3.5f - cos(wrYaw) * out, cos(wrYaw) * 3.5f + sin(wrYaw) * out, 0f)
    }

    // =====================================================================
    // LOCOMOÇÃO DO JOGADOR por busca de movimento (usa todas as animações de andar, correr, sprint, agachar e parado)
    private var svx = 0f; private var svz = 0f
    private var moveSince = -9f; private var wasStill = true
    private var mmT = 0f; private var mmSince = 0f; private var hold = 0f; private var idleFor = 0f; private var nextBreak = 8f
    private var breakName = ""; private var lastVX = 0f; private var lastVZ = 0f
    private var steadyT = 0f; private var steadyYaw = 0f; private var steadySpd = 0f
    private val query = FloatArray(MotionDB.D); private val traj = FloatArray(12)
    /** nomes dos clipes que a busca já usou (para diagnóstico) */
    val used = HashSet<String>()

    private fun resetLoco() { esc = null; svx = 0f; svz = 0f; mmT = 0f; hold = 0f; idleFor = 0f; breakName = ""; if (::P.isInitialized) { P.f.aimW = 0f; P.f.gripW = 0f; P.f.footW = 0f; P.f.anchorW = 0f; P.f.bodyW = 0f; P.f.tilt = 0f; P.f.tiltHeld = false; P.f.flip = 0f; P.f.pinW = 0f; ledgeWant = 0f; wrWant = 0f; fx = null; fxWant = 0f; pl = ""; plWant = 0f; wn = ""; wnWant = 0f; holeOn = 0; holeWant = 0f; skOn = 0; skBuf = 0f; skWant = false; P.f.railW = 0f; ldOn = 0; ldBuf = 0f; ldWant = 0f; ldSlide = 0f; course.pits.forEach { p -> p.parts.forEach { it.ghost = false } }; course.windows.forEach { it.reset() }; glOn = false; glSitWant = 0f; slPk = false; P.f.gripFlat = false; P.f.gripFace = false; P.f.handW = 0f; lcClip = null; downT = -1f; settleT = -9f; P.f.gripOne = null; bar = null; barWant = 0f; barFree = 0f; barFreeT = 0f; P.f.mix = null; wall = null; hang = null; P.f.leanW.fill(0f) } }

    private var pivot = false
    /** velocidade de reprodução acompanha a velocidade real (menos pé escorregando) */
    private fun pace(a: Actor, f: Fighter) {
        val tr = f.track ?: return
        if (f.name == breakName) return
        tr.at(f.time, trk0); tr.at(f.time + 0.1f, trk)
        val av = hypot(trk[0] - trk0[0], trk[2] - trk0[2]) * 10f
        f.speed = if (av > 0.5f && a.spd > 0.5f) M.clamp(a.spd / av, 0.8f, 1.3f) else 1f
    }

    // =====================================================================
    //  NATAÇÃO: piscinas afundadas do parque aquático
    // =====================================================================
    private val SW = "PS_InPlace/"
    private val STR = "PS_Transitions/"
    /** estilo de nado: clipe, velocidade do clipe a 1x (m/s, do root motion do pack) e velocidade máxima */
    private class Stroke(val clip: String, val base: Float, val top: Float)
    private val STROKES = arrayOf(Stroke("forward_A", 1.17f, 1.75f), Stroke("forward_E", 1.41f, 2.1f), Stroke("backward_C01", 0.89f, 1.35f), Stroke("forward_A", 1.17f, 1.55f), Stroke("forward_E", 1.41f, 2.3f))
    private val SW_NAME = arrayOf("A", "B", "C", "D", "E")
    private val DIVE_V = 1.25f; private val RISE_V = 1.3f
    private var swPool: Pool? = null
    private var swY = 0f; private var swVy = 0f
    var swAir = 1f; private set
    private var swIdleT = 0f; private var swWake = 0f; private var swBub = 0f
    private var swPhase = 0            // 0 nada, 1 afogando, 2 morreu, 3 morrendo
    private var swPhT = 0f
    private var swUp = 0.55f           // quadril → cabeça no clipe atual
    private var swClip = ""
    private var swTrans = ""
    private var swEnterT = -9f
    private var swLane = -1
    private var swFoot = false
    private var swDiveB = false
    /** mergulho de salto: 0 nenhum, 1 de cabeça (Jump_A), 2 reto (Jump_B) */
    private var dvKind = 0; private var dvT0 = 0f; private var dvTake = false; private var dvWater = false; private var dvVx = 0f; private var dvVy = 0f
    /** entrada na água seguindo a trajetória do clipe do pack */
    private var swEnt: SwimRM.Path? = null; private var swEntT0 = 0f; private var swEntY0 = 0f; private var swEntZ = 0f; private var swEntKy = 1f; private var swEntKz = 1f
    /** o yaw positivo gira para a esquerda do personagem (medido no modelo) */
    private var yawPosLeft = true
    val wrips = ArrayList<Rip>()
    val inWater get() = mode == 3 && P.st == St.SWIM
    /** a câmera deve ficar embaixo d'água (personagem submerso numa piscina) */
    var camUnder = 0f; private set

    private var swDiveHeld = false; private var swPlunge = false; private var diveT0 = -9f
    private var swFade = 0f; private var swUnderC = false
    private var swExit: Ledge? = null; private var poolClimb = false; private var lowUpClip = "PA_Ledge/Ledge_ClimbUp_TwoHand_R"; private val POOL_BACK = 0.48f; private val POOL_UP = "PA_Ledge/Ledge_ClimbUp_TwoHand_R"
    private fun swPlay(n: String, fade: Float = 0.3f, loop: Boolean = true, speed: Float = 1f) {
        val full = if (n.startsWith("PS_")) n else SW + n
        if (swClip == full && P.f.name == full) { P.f.speed = speed; return }
        if (!P.f.has(full)) return
        val fd = if (swFade > 0f) swFade else fade; swFade = 0f
        swClip = full; P.f.play(full, fd, loop, speed)
    }
    private fun swTransPlay(n: String, fade: Float, speed: Float) {
        val full = STR + n
        if (!P.f.has(full)) return
        swTrans = full; swClip = full; P.f.play(full, fade, false, speed)
    }
    private fun ripple(x: Float, z: Float, k: Float) { if (wrips.size >= 8) wrips.removeAt(0); wrips.add(Rip(x, z, t, k)) }
    private fun splash(p: Pool, x: Float, z: Float, power: Float) {
        ripple(x, z, power.coerceIn(0.35f, 1.6f))
        val n = (6 + power * 26f).toInt()
        repeat(n) {
            val a = rnd.nextFloat() * 6.283f; val v = (0.4f + rnd.nextFloat() * 1.3f) * (0.55f + power * 0.45f)
            emitPart(x + cos(a) * 0.2f, p.wl + 0.04f, z + sin(a) * 0.2f, cos(a) * v * 0.55f, 2f + rnd.nextFloat() * 3f * power.coerceAtMost(1.3f), sin(a) * v * 0.55f, 0.55f + rnd.nextFloat() * 0.4f, 0.9f, 0.62f, 0.86f, 1f, 0.03f + rnd.nextFloat() * 0.03f)
        }
    }
    private fun bubble(p: Pool, x: Float, y: Float, z: Float) {
        val life = ((p.wl - y) / 1.1f).coerceIn(0.2f, 3.2f)
        emitPart(x + (rnd.nextFloat() - 0.5f) * 0.12f, y, z + (rnd.nextFloat() - 0.5f) * 0.12f, (rnd.nextFloat() - 0.5f) * 0.12f, 0.5f + rnd.nextFloat() * 0.3f, (rnd.nextFloat() - 0.5f) * 0.12f, life, life, 0.55f, 0.85f, 1f, 0.026f + rnd.nextFloat() * 0.026f, -1.2f)
    }

    private fun poolTick(dt: Float): Boolean {
        if (Arena.pools.isEmpty()) return false
        val a = P; val f = a.f
        if (a.st == St.SWIM) { swimTick(dt); return true }
        if (f.swTilt != 0f) f.swTilt = 0f
        if (dvKind != 0 && a.st == St.AIR) { if (diveTick(dt)) return true }
        val p = Arena.poolAt(f.x, f.z) ?: return false
        if (a.st == St.AIR) {
            // caindo na água sem mergulhar (andou para fora, escorregou): entra de pé
            if (airPhase == 1 && vy <= 0f && f.y <= p.wl + 0.05f && p.wl - p.floorAt(f.x, f.z) > 1.25f) { enterSwim(p, vy); swimTick(dt); return true }
            return false
        }
        if (a.st == St.LOCO || a.st == St.CROUCH) {
            val dep = p.wl - p.floorAt(f.x, f.z)
            val g = Arena.ground(f.x, f.z, f.y)
            if (dep > 0.28f && f.y <= g + 0.3f && g <= p.floorAt(f.x, f.z) + 0.3f) { wadeTick(dt, p, dep); return true }
        }
        return false
    }

    /** cai de pé na água (sem salto de mergulho): afunda com a inércia da queda e fica onde parar */
    private fun enterSwim(p: Pool, vIn: Float) {
        val a = P; val f = a.f
        f.bone("Hips", tmpA)
        swPool = p; a.set(St.SWIM, t); swVy = vIn; swPlunge = true; swPhase = 0; swClip = ""; swTrans = ""; swIdleT = 0f; swEnterT = t; swY = tmpA[1]; swEnt = null
        a.spd = 0f; svx *= 0.3f; svz *= 0.3f
        splash(p, f.x, f.z, ((-vIn) / 3.2f).coerceIn(0.5f, 3f))
        swPlay("idle_C", 0.15f, true)
        f.legW = 0f; f.footW = 0f; f.gripW = 0f
    }

    // ---------- salto para a água ----------
    // O clipe Jump_A/B_Start do pack já é o mergulho inteiro: agacha (0,3 s), salta quase na horizontal a ~3,6 m/s e cai em parábola
    // (o quadril do clipe acompanha exatamente isso), então Air_Loop e, ao tocar a água, o End com a trajetória do próprio clipe.
    private val DV_PRE = 0.3f; private val DV_VY = 0.8f; private val DV_V = 3.6f
    /** simula o salto: onde o quadril chega à altura da água? */
    private fun diveLands(x0: Float, z0: Float, yaw: Float, y0: Float, preV: Float, vx: Float, vy0: Float): Pool? {
        var x = x0 + sin(yaw) * preV * DV_PRE; var z = z0 + cos(yaw) * preV * DV_PRE
        var y = y0 + 0.92f + 0.08f; var vy = vy0; var k = 0
        while (k < 240) {
            val p = Arena.poolAt(x, z)
            if (p != null && vy < 0f && y <= p.wl + 0.94f) {
                return if (p.inside(x, z, 0.6f) && p.wl - p.floorAt(x, z) > 1.2f) p else null
            }
            if (p == null && y < Arena.ground(x, z, y0) + (if (vy < 0f) 0.35f else 0.1f)) return null
            vy -= 9f / 60f; y += vy / 60f; x += sin(yaw) * vx / 60f; z += cos(yaw) * vx / 60f; k++
        }
        return null
    }
    /** PULAR parado ou correndo na borda: mergulha de cabeça se a trajetória cai em água funda */
    private fun tryPoolDive(): Boolean {
        if (course.map >= 1 || Arena.pools.isEmpty() || (P.st != St.LOCO && P.st != St.CROUCH)) return false
        val f = P.f
        val mv = stickMag() > 0.3f
        val yaw = if (mv) stickYaw() else f.yaw
        val here = Arena.poolAt(f.x, f.z)
        if (here != null && here.wl - here.floorAt(f.x, f.z) > 1.3f) return false
        // só mergulha na borda: logo à frente tem que ser água ou o chão tem que acabar (queda), nunca chão contínuo
        var edge = false
        for (d in floatArrayOf(0.9f, 1.4f, 1.8f)) { val ax = f.x + sin(yaw) * d; val az = f.z + cos(yaw) * d; if (Arena.poolAt(ax, az) != null || Arena.ground(ax, az, f.y) < f.y - 0.6f) edge = true }
        if (!edge) return false
        val run = if (mv) P.spd.coerceAtLeast(2.3f) else 2.3f
        val vx = max(DV_V, if (mv) P.spd else 0f).coerceAtMost(6.2f)
        // o impulso do clipe é quase horizontal (0,8 m/s); se não alcança a água, salta um pouco mais alto
        var vy0 = -1f
        for (c in floatArrayOf(DV_VY, 1.6f, 2.4f, 3.2f)) if (diveLands(f.x, f.z, yaw, f.y, run, vx, c) != null) { vy0 = c; break }
        if (vy0 < 0f) return false
        startDive(1, yaw, run, vx, vy0)
        return true
    }
    /** PULAR no ar, de um lugar alto, sobre água funda: vira mergulho de cabeça */
    private fun tryAirDive(): Boolean {
        if (course.map >= 1 || Arena.pools.isEmpty() || dvKind != 0 || airPhase != 1) return false
        val f = P.f
        val p = Arena.poolAt(f.x + svx * 0.4f, f.z + svz * 0.4f) ?: return false
        if (p.wl - p.floorAt(f.x, f.z) < 2.0f || f.y < p.wl + 1.1f) return false
        for (d in floatArrayOf(0f, 0.5f, 1f, 1.6f)) {
            val h = hypot(svx, svz); val ux = if (h > 0.3f) svx / h else sin(f.yaw); val uz = if (h > 0.3f) svz / h else cos(f.yaw)
            val cx = f.x + ux * d; val cz = f.z + uz * d
            if (Arena.poolAt(cx, cz) == null && Arena.ground(cx, cz, f.y) > f.y - 1.0f) return false
        }
        dvKind = 1; dvT0 = t; dvTake = true; dvVx = max(3f, hypot(svx, svz))
        val h = hypot(svx, svz); if (h > 0.3f) f.yaw = atan2(svx, svz)
        svx = sin(f.yaw) * dvVx; svz = cos(f.yaw) * dvVx
        swPool = null; swTrans = ""; swClip = ""
        swPlay("Jump_A_Air_Loop", 0.2f, true)
        return true
    }
    private var dvPre = 0f; private var dvY0 = 0f
    private fun startDive(kind: Int, yaw: Float, pre: Float, vx: Float, vy0: Float) {
        val a = P; val f = a.f
        dvY0 = f.y; dvKind = kind; dvT0 = t; dvTake = false; dvVx = vx; dvPre = pre; dvVy = vy0
        f.yaw = yaw
        a.set(St.AIR, t); airPhase = 1; peakY = f.y; airDir = "F"; airKind = "Walk"; this.vy = 0f
        swFoot = !swFoot; swEnt = null; swTrans = ""; swPool = null
        swPlay(if (swFoot) "Jump_A_Start_l" else "Jump_A_Start_r", 0.1f, false)
    }
    private fun diveTick(dt: Float): Boolean {
        val a = P; val f = a.f
        val el = t - dvT0
        if (!dvTake) {
            // agachando: segue no ritmo da corrida/parado (0,7 m em 0,3 s) até o impulso do clipe
            val k = min(1f, dt * 12f)
            svx += (sin(f.yaw) * dvPre - svx) * k; svz += (cos(f.yaw) * dvPre - svz) * k
            f.x += svx * dt; f.z += svz * dt; f.y = dvY0
            a.spd = hypot(svx, svz)
            if (el >= DV_PRE) { dvTake = true; vy = dvVy; peakY = f.y; svx = sin(f.yaw) * dvVx; svz = cos(f.yaw) * dvVx }
            return true
        }
        vy -= 9f * dt; f.y += vy * dt; f.x += svx * dt; f.z += svz * dt; peakY = max(peakY, f.y)
        a.spd = hypot(svx, svz)
        if (f.name.contains("_Start") && (el > 0.93f || f.done)) swPlay("Jump_A_Air_Loop", 0.25f, true)
        f.bone("Hips", tmpA)
        val p = Arena.poolAt(f.x, f.z)
        if (p != null && vy < 0f && tmpA[1] <= p.wl + 0.94f && p.wl - p.floorAt(f.x, f.z) > 0.9f) { beginEntry(p, true); return true }
        val g = Arena.ground(f.x, f.z, f.y - min(0f, vy) * dt)
        if (vy < 0f && f.y <= g) { dvKind = 0; land(g); return true }
        return true
    }
    private var swPlVx = 0f; private var swPlVy = 0f
    /** a água começa a segurar o corpo: ele segue com a velocidade que vinha (horizontal + queda) e a água vai freando, curvando para o nado.
     *  Quanto mais rápido/alto o salto, mais fundo ele vai — sem trajetória fixa, então não tem tranco. */
    private fun beginEntry(p: Pool, A: Boolean) {
        val a = P; val f = a.f
        f.bone("Hips", tmpA)
        val fwd = stickMag() > 0.3f
        val path = if (A) (if (fwd) SwimRM.A_END2 else SwimRM.A_END1) else SwimRM.B_END
        val clip = if (A) (if (fwd) "Jump_A_End_02" else "Jump_A_End_01") else "Jump_B_End"
        val hsp = hypot(svx, svz)
        swPlVx = hsp; swPlVy = vy - 0.09f * hsp * hsp - 1.3f * (1f - (-vy / 6f).coerceIn(0f, 1f))
        swPool = p; a.set(St.SWIM, t); swPhase = 0; swEnt = path; swEntT0 = t; swTrans = ""
        swEnterT = t; swY = tmpA[1]; swVy = swPlVy; swUp = 0.4f
        splash(p, f.x, f.z, (-swPlVy / 3.2f + hsp / 6f).coerceIn(0.6f, 3f))
        swClip = ""; swPlay(clip, 0.1f, false)
        dvKind = 0; a.spd = hsp
        f.legW = 0f; f.footW = 0f; f.gripW = 0f
    }
    private fun entryTick(dt: Float, p: Pool) {
        val a = P; val f = a.f
        val el = t - swEntT0
        swPlVy *= exp(-2.0f * dt); swPlVx *= exp(-1.5f * dt)
        f.bone("Hips", tmpA); val hipY = tmpA[1]
        var want = swY + swPlVy * dt
        val fl = p.floorAt(f.x, f.z) + 0.33f
        if (want < fl) { want = fl; if (swPlVy < 0f) swPlVy *= 0.3f }
        f.y += want - hipY; swY = want
        svx = sin(f.yaw) * swPlVx; svz = cos(f.yaw) * swPlVx
        f.x += svx * dt; f.z += svz * dt
        a.spd = swPlVx
        clampPool(p)
        if (want < p.wl - 0.3f) { swBub += dt; if (swBub > 0.045f) { swBub = 0f; bubble(p, f.x, want + 0.4f, f.z) } }
        // quando a queda se esgota, vira nado: mantém a velocidade (sem parar) e mistura longo
        if (el > 0.4f && abs(swPlVy) < 0.5f && swPlVx < 2.4f || el > 1.8f) {
            swEnt = null; swVy = swPlVy; swIdleT = 0f; swFade = 0.6f
        }
    }
    private fun clampPool(p: Pool) {
        val f = P.f; val floorY = p.floorAt(f.x, f.z)
        val mk = p.mask
        if (mk != null) {
            // água de formato livre: se passou da margem, volta para o ponto de água mais perto e perde a velocidade que ia contra a margem
            if (!mk.inner(f.x, f.z, 0.4f)) {
                val c = mk.pushIn(f.x, f.z, 0.4f, 4f)
                if (c != null) {
                    var nx = c[0] - f.x; var nz = c[1] - f.z; val l = hypot(nx, nz)
                    if (l > 1e-4f) { nx /= l; nz /= l; val vn = svx * nx + svz * nz; if (vn < 0f) { svx -= vn * nx; svz -= vn * nz } }
                    f.x = c[0]; f.z = c[1]
                }
            }
            return
        }
        if (f.x < p.x0 + 0.4f) { f.x = p.x0 + 0.4f; svx = max(0f, svx) }
        if (f.x > p.x1 - 0.4f) { f.x = p.x1 - 0.4f; svx = min(0f, svx) }
        if (f.z < p.z0 + 0.4f && floorY < -0.5f) { f.z = p.z0 + 0.4f; svz = max(0f, svz) }
        if (f.z > p.z1 - 0.4f && floorY < -0.5f) { f.z = p.z1 - 0.4f; svz = min(0f, svz) }
    }

    // ---------- dentro da água ----------
    private fun swimTick(dt: Float) {
        val a = P; val f = a.f; val p = swPool ?: run { a.set(St.LOCO, t); f.swTilt = 0f; return }
        if (swEnt != null) { entryTick(dt, p); return }
        var m = stickMag(); val ctl = swPhase == 0
        var moving = m > 0.15f && ctl
        var moveYaw = stickYaw()
        f.bone("Hips", tmpA); f.bone("Head", tmpB)
        val hipY = tmpA[1]; val headY = tmpB[1]
        if (abs(f.swTilt) < 0.06f) swUp += ((headY - hipY) - swUp) * min(1f, dt * 6f)
        val k = M.smooth((swUp - 0.15f) / 0.3f)
        val baseHip = M.lerp(p.wl - 0.02f, p.wl + 0.10f - swUp, k) + 0.025f * sin(t * 2.3f)
        val floorY = p.floorAt(f.x, f.z)
        val minHip = floorY + 0.3f + 0.6f * k + max(0f, -swUp) + max(0f, sin(f.swTilt)) * 0.6f
        val under = headY < p.wl - 0.06f
        val surf = swY > baseHip - 0.28f || headY > p.wl - 0.35f          // na faixa da superfície ele flutua sozinho; embaixo, fica onde está
        val dive = input.held[Btn.AGACHAR.ordinal] && ctl
        if (dive && !swDiveHeld) diveT0 = t
        swDiveHeld = dive
        val rise = input.held[Btn.PULAR.ordinal] && ctl && !surf
        val ex = swExit
        if (ex != null) {
            if (swPhase != 0 || dive || swEnt != null) swExit = null else {
                lowPos(ex, -POOL_BACK, lw0)
                val dx = lw0[0] - f.x; val dz = lw0[1] - f.z; val d = hypot(dx, dz)
                if (d < 0.2f) { poolAttach(ex, p); return }
                moveYaw = atan2(dx, dz); moving = true; m = M.clamp(d * 0.9f, 0.3f, 0.7f)
            }
        }
        // vertical
        var want = when {
            swPhase == 1 -> -0.35f
            swPhase == 2 -> -0.6f
            swPhase == 3 -> -0.45f
            dive -> -DIVE_V * M.smooth(M.clamp((t - diveT0) / 1.0f, 0f, 1f))
            rise -> RISE_V
            surf -> M.clamp((baseHip - swY) * 2.6f, -3f, 1.4f)
            else -> 0f
        }
        if (swPlunge && (swVy > -0.6f || dive || rise || t - swEnterT > 2f)) swPlunge = false
        swVy += (want - swVy) * min(1f, dt * (if (swPlunge) 2.1f else if (abs(want) > abs(swVy)) 3.2f else 3.5f))
        swY += swVy * dt
        if (swY < minHip) { swY = minHip; if (swVy < 0f) swVy = 0f }
        f.y += (swY - hipY) * min(1f, dt * 14f)
        // ar
        if (under) swAir = max(0f, swAir - dt / 16f) else swAir = min(1f, swAir + dt / 2.2f)
        if (swAir <= 0f && swPhase == 0) { swPhase = 1; swPhT = t; swPlay("drowning", 0.3f, false); hud.say("SEM AR!", Color.rgb(255, 80, 90)) }
        // horizontal: a velocidade acompanha o que o clipe realmente anda (sem patinar)
        if (headY < p.wl - 0.3f) swUnderC = true else if (headY > p.wl - 0.12f) swUnderC = false
        val underC = swUnderC
        val lock = !p.lock.isNaN()
        var clip = ""; var loop = true; var rate = 1f; var hv = 0f; var tiltT = 0f
        var vdir = f.yaw
        val vertical = dive || rise
        if (moving) {
            swIdleT = 0f
            if (lock) {
                f.yaw += M.clamp(M.angDiff(p.lock, f.yaw), -3f * dt, 3f * dt)
                val rel = M.angDiff(moveYaw, f.yaw); val ar = abs(rel); val left = (rel > 0f) == yawPosLeft
                vdir = moveYaw
                val base: Float; val top: Float
                when {
                    underC || vertical -> { clip = "forward_A"; base = 1.17f; top = 1.7f }
                    ar < 0.7f -> { clip = "forward_E"; base = 1.41f; top = 2.0f }
                    ar < 1.25f -> { clip = if (left) "forward_A_Left" else "forward_A_Right"; base = 1.1f; top = 1.35f }
                    ar < 1.9f -> { clip = if (left) "left" else "right"; base = 0.52f; top = 0.85f }
                    else -> if (m < 0.6f) { clip = "backward_A"; base = 0.65f; top = 0.9f } else { clip = "backward_C02"; base = 0.89f; top = 1.3f }
                }
                val sp = if (m < 0.5f) M.lerp(base * 0.55f, base, m / 0.5f) else M.lerp(base, top, ((m - 0.45f) / 0.55f).coerceIn(0f, 1f))
                rate = (sp / base).coerceIn(0.5f, 1.5f); hv = base * rate
            } else {
                val diff = M.angDiff(moveYaw, f.yaw)
                f.yaw += M.clamp(diff, -2.8f * dt, 2.8f * dt)
                val turning = abs(diff) > 0.45f; val left = (diff > 0f) == yawPosLeft
                val s = if (p.lanes > 0 && !underC) p.lane(f.x) else 0
                swLane = s
                val st = if (p.lanes > 0 && !underC) STROKES[s] else STROKES[1]
                val base: Float; val top: Float
                if (underC || vertical) { clip = "forward_A"; base = 1.17f; top = 1.7f }
                else { clip = st.clip; base = st.base; top = st.top }
                val sp = if (m < 0.5f) M.lerp(base * 0.5f, base, m / 0.5f) else M.lerp(base, top, ((m - 0.45f) / 0.55f).coerceIn(0f, 1f))
                rate = (sp / base).coerceIn(0.45f, 1.5f)
                hv = base * rate * (0.3f + 0.7f * max(0f, cos(diff)))
            }
            // na diagonal para baixo/cima o corpo inclina
            if (underC || vertical) { val vv = swVy; tiltT = M.clamp(atan2(-vv, max(hv, 0.5f)), -0.85f, 0.85f) }
        } else {
            swIdleT += dt
            if (lock) f.yaw += M.clamp(M.angDiff(p.lock, f.yaw), -3f * dt, 3f * dt)
            clip = when {
                swPhase == 1 -> "drowning"
                swPhase == 2 -> "dead"
                swPhase == 3 -> "dying"
                dive -> if (swDiveB) "Dive_B" else "Dive_A"
                rise || swVy > 0.5f -> "to_surface"
                underC -> "idle_B"
                else -> "idle_A"
            }
            if (clip == "drowning" || clip == "dead" || clip == "dying") loop = clip == "dead"
            if (clip == "Dive_A" || clip == "Dive_B") rate = 1.2f
            if (clip == "to_surface") rate = 1.4f
        }
        f.swTilt += (tiltT - f.swTilt) * min(1f, dt * 6f)
        val sx = sin(vdir) * hv; val sz = cos(vdir) * hv
        svx += (sx - svx) * min(1f, dt * (if (moving) 5f else 3f)); svz += (sz - svz) * min(1f, dt * (if (moving) 5f else 3f))
        if (swPhase >= 1) { svx = 0f; svz = 0f }
        // clipe (com as transições do pack entre parado, deitado e debaixo d'água)
        if (swTrans.isNotEmpty()) { if (f.name == swTrans && !f.done) { } else swTrans = "" }
        if (swTrans.isEmpty()) {
            val prev = swClip.removePrefix(SW)
            val prevIdle = prev == "idle_A"
            val surfStroke = clip.startsWith("forward_") && clip != "forward_C"
            val prevStroke = prev.startsWith("forward_") && prev != "forward_C"
            when {
                swPhase != 0 -> swPlay(clip, 0.25f, loop, rate)
                prevIdle && clip == "forward_A" -> swTransPlay("transition_idleA_to_fwdABD", 0.25f, 1.3f)
                (clip == "Dive_A" || clip == "Dive_B") && prev == "idle_A" && !moving && surf -> swTransPlay("transition_idleA_to_dive", 0.25f, 1.1f)
                clip == "idle_B" && prev.startsWith("Dive") -> swTransPlay("transition_dive_to_idleB", 0.2f, 1.1f)
                else -> swPlay(clip, if (clip.startsWith("forward") || clip == "left" || clip == "right" || clip.startsWith("backward")) 0.3f else 0.4f, loop, rate)
            }
        }
        if (swPhase == 1 && f.done) { swPhase = 3; swPhT = t; swPlay("dying", 0.2f, false) }
        else if (swPhase == 3 && f.done) { swPhase = 2; swPhT = t; swPlay("dead", 0.2f, true) }
        f.x += svx * dt; f.z += svz * dt
        a.spd = hypot(svx, svz)
        clampPool(p)
        if (dive && !input.held[Btn.AGACHAR.ordinal]) swDiveB = !swDiveB
        // efeitos: marola atrás de quem nada, bolhas de quem está embaixo
        if (!under && a.spd > 0.5f) { swWake += dt; if (swWake > 0.32f) { swWake = 0f; ripple(f.x - svx * 0.1f, f.z - svz * 0.1f, 0.3f + a.spd * 0.12f); repeat(2) { emitPart(f.x + (rnd.nextFloat() - 0.5f) * 0.5f, p.wl + 0.03f, f.z + (rnd.nextFloat() - 0.5f) * 0.5f, svx * -0.15f, 0.9f + rnd.nextFloat() * 0.8f, svz * -0.15f, 0.3f + rnd.nextFloat() * 0.2f, 0.4f, 0.7f, 0.9f, 1f, 0.026f) } } }
        if (under) { swBub += dt; if (swBub > (if (swPhase >= 1) 0.08f else 0.45f)) { swBub = 0f; bubble(p, tmpB[0], headY, tmpB[2]) } }
        // fundo raso: volta a andar
        val dep = p.wl - floorY
        if (swPhase == 0 && dep < 1.1f && !under && !dive && swVy < 0.3f) {
            a.set(St.LOCO, t); f.swTilt = 0f; a.spd = hypot(svx, svz); swClip = ""; swTrans = ""
            return
        }
        // morreu: volta para a borda
        if (swPhase == 2 && t - swPhT > 2.4f) {
            f.x = p.respawnX; f.z = p.respawnZ; f.y = p.top; f.swTilt = 0f; a.set(St.LOCO, t); swPhase = 0; swAir = 1f; swClip = ""; swTrans = ""; svx = 0f; svz = 0f; a.spd = 0f
            resetLoco(); f.play("GS_Stand_Idle_Loop", 0f, loop = true)
            db?.let { f.playInPlace("GS_Stand_Idle_Loop", it.tracks["GS_Stand_Idle_Loop"], 0f, true) }
            camSnap = true
        }
    }

    private fun wadeTick(dt: Float, p: Pool, dep: Float) {
        val a = P; val f = a.f
        val m = stickMag(); val moving = m > 0.15f; val moveYaw = stickYaw()
        val g = Arena.ground(f.x, f.z, f.y)
        f.y += (g - f.y) * min(1f, dt * 9f)
        a.set(St.LOCO, a.stT)
        // andar e correr na água: a velocidade acompanha o clipe (andar 0,87 m/s, correr 1,12 m/s a 1x)
        val walk = m < 0.55f
        val rate = if (walk) 1.35f else 1.5f
        val want = if (!moving) 0f else (if (walk) 0.87f else 1.12f) * rate * (if (dep > 0.8f) 0.85f else 1f)
        val wx = if (moving) sin(moveYaw) * want else 0f; val wz = if (moving) cos(moveYaw) * want else 0f
        svx += (wx - svx) * min(1f, dt * 4f); svz += (wz - svz) * min(1f, dt * 4f)
        if (moving) f.yaw += M.clamp(M.angDiff(moveYaw, f.yaw), -6f * dt, 6f * dt)
        if (moving) {
            val px = f.x + sin(moveYaw) * 0.12f; val pz = f.z + cos(moveYaw) * 0.12f
            Arena.push(px, f.y, pz, pushed)
            if (abs(pushed[0] - px) > 1e-4f) svx = 0f
            if (abs(pushed[1] - pz) > 1e-4f) svz = 0f
        }
        f.x += svx * dt; f.z += svz * dt
        a.spd = hypot(svx, svz)
        swPlay(if (!moving && a.spd < 0.3f) "idle_C" else if (walk) "walk_forward" else "Run_forward", 0.25f, true, rate)
        if (a.spd > 0.5f) { swWake += dt; if (swWake > 0.3f) { swWake = 0f; ripple(f.x, f.z, 0.3f + 0.15f * min(dep, 1.2f)); repeat(2) { emitPart(f.x + (rnd.nextFloat() - 0.5f) * 0.5f, p.wl + 0.03f, f.z + (rnd.nextFloat() - 0.5f) * 0.5f, svx * 0.1f, 1f + rnd.nextFloat(), svz * 0.1f, 0.35f + rnd.nextFloat() * 0.2f, 0.5f, 0.7f, 0.9f, 1f, 0.028f) } } }
        if (dep > 1.3f) { swPhase = 0; enterSwim(p, 0f) }
    }

    /** PULAR dentro d'água: embaixo, nada para cima (segurando); na superfície, perto da borda sai escalando; longe dela, salta de golfinho */
    private fun swimAction() {
        val p = swPool ?: return
        if (swPhase != 0 || swEnt != null) return
        P.f.bone("Head", tmpB)
        if (tmpB[1] < p.wl - 0.25f) return        // embaixo: PULAR segurado sobe (swimTick)
        tryPoolExit(p)                            // na superfície: só sai se estiver na borda
    }

    /** sai da piscina: nada até a borda, agarra e sobe com a animação de parede baixa (P_Ledge_ClimbUp), sem teleportar */
    private fun tryPoolExit(p: Pool): Boolean {
        val f = P.f
        if (!f.has(LOW_IDLE) || !f.has(LOW_UP) || ledgeTracks[LOW_UP] == null) return false
        val mv = stickMag() > 0.3f; val sy = stickYaw()
        var best = -1; var bd = 9f
        val ds = p.edgeDist(f.x, f.z)
        val nxs = floatArrayOf(-1f, 1f, 0f, 0f); val nzs = floatArrayOf(0f, 0f, -1f, 1f)
        for (i in 0 until 4) {
            if (ds[i] > 1.8f) continue
            val ox = f.x + nxs[i] * (ds[i] + 0.8f); val oz = f.z + nzs[i] * (ds[i] + 0.8f)
            val gs = Arena.ground(ox, oz, p.top + 6f)
            if (Arena.poolAt(ox, oz) != null || gs > p.top + 0.25f || gs < p.top - 0.6f) continue   // a borda fica na altura de p.top (o lago da ilha é no alto)
            // a subida avança ~1,3 m: nada pode estar na frente (parede/caixa), nem dos lados
            var clear = true
            for (dd in floatArrayOf(0.2f, 0.5f, 0.8f, 1.1f, 1.4f, 1.7f)) for (sd in floatArrayOf(-0.45f, 0f, 0.45f)) {
                val cx = f.x + nxs[i] * (ds[i] + dd) + nzs[i] * sd; val cz = f.z + nzs[i] * (ds[i] + dd) + nxs[i] * sd
                if (Arena.ground(cx, cz, p.top + 6f) > p.top + 0.25f) clear = false
            }
            if (!clear) continue
            val align = if (mv) (sin(sy) * nxs[i] + cos(sy) * nzs[i]) else 1f
            if (mv && align < 0.2f) continue
            val sc = ds[i] - align * 0.6f
            if (best < 0 || sc < bd) { best = i; bd = sc }
        }
        if (best < 0) return false
        val nx = nxs[best]; val nz = nzs[best]
        val free = p.mask != null     // água de formato livre: a borda fica a ds[best] à frente e o trecho de parede é local
        val ex = if (best < 2) (if (free) f.x + nx * ds[best] else if (best == 0) p.x0 else p.x1) else f.x.coerceIn(p.x0 + 0.6f, p.x1 - 0.6f)
        val ez = if (best < 2) f.z.coerceIn(p.z0 + 0.6f, p.z1 - 0.6f) else (if (free) f.z + nz * ds[best] else if (best == 2) p.z0 else p.z1)
        val zA = if (free) f.z - 3f else p.z0; val zB = if (free) f.z + 3f else p.z1
        val xA = if (free) f.x - 3f else p.x0; val xB = if (free) f.x + 3f else p.x1
        val deck = if (best < 2) Box(min(ex, ex + nx * 3f), max(ex, ex + nx * 3f), zA, zB, p.top) else Box(xA, xB, min(ez, ez + nz * 3f), max(ez, ez + nz * 3f), p.top)
        deck.solid = false
        val l = Ledge(deck, ex, ez, nx, nz, HANG_BACK, 3f)
        if (!f.has(POOL_UP) || ledgeTracks[POOL_UP] == null) return false
        hangU = lowSpan(l, if (alongX(l)) f.x else f.z)
        swExit = l
        return true
    }
    /** chegou na parede: agarra e sobe com a animação Ledge_ClimbUp_TwoHand_R (o clipe já começa pendurado e empurra o corpo para cima) */
    private fun poolAttach(l: Ledge, p: Pool) {
        val f = P.f
        swExit = null
        lowH = true; poolClimb = true; lowUpClip = POOL_UP; lowTurn = M.angDiff(f.yaw, atan2(l.nx, l.nz))
        f.swTilt = 0f; f.legW = 0f; f.footW = 0f; swEnt = null; swTrans = ""; swClip = ""
        P.set(St.HANG, t); P.move = null; f.vx = 0f; f.vz = 0f; P.spd = 0f; svx = 0f; svz = 0f; idleFor = 0f; queued.clear()
        hang = l; wall = null; hangUp = false; mounted = true; mountedAt = t; mountOff[0] = 0f; arcT = -1f; downT = -1f; lcClip = null; plWant = 0f
        downFrom.fill(0f); settleT = t - 9f
        f.pinW = 0f; f.pinXon = false; f.pinZon = true; f.handW = 0f; f.gripW = 0f; f.gripOne = null
        f.gripFlat = false; f.gripFace = false; f.gripRest = 0f
        startLowAnim(2)
        splash(p, f.x, f.z, 0.3f)
    }

    private fun playerLoco(dt: Float) {
        val a = P; val f = a.f
        if (a.st != St.HANG) f.legW = 0f
        if (a.st != St.LOCO) esc = null
        val m = stickMag()
        var moving = m > 0.15f
        if (!moving) wasStill = a.spd < 0.5f else if (wasStill) { wasStill = false; moveSince = t }
        val moveYaw = stickYaw()
        val crouch = input.held[Btn.AGACHAR.ordinal]
        if (fly) { vooTick(dt, moving, moveYaw, m); return }
        if (a.st == St.LUNGE) { lungeTick(dt); return }
        if (a.st == St.WALLRUN) { wallRunTick(dt, moveYaw, moving); return }
        // PULAR apertado um pouco antes da parede começar
        if (wrWant > t && (a.st == St.LOCO || a.st == St.AIR) && startWallRun() && a.st == St.WALLRUN) return
        if (mode == 3 && poolTick(dt)) return
        if (a.st == St.AIR) { airTick(dt, moving, moveYaw, m); return }
        if (a.st == St.TRAV) { travTick(moving, dt); return }
        if (fxWant > t && a.st == St.LOCO && tryFence() && a.st == St.TRAV) return
        if (plWant > t && a.st == St.LOCO && tryPlatform() && a.st == St.TRAV) return
        if (wnWant > t && a.st == St.LOCO && tryWindow() && a.st == St.TRAV) return
        if (holeWant > t && a.st == St.LOCO && tryPit() && a.st == St.TRAV) return
        if (skBuf > t && a.st == St.LOCO && tryStilts() && a.st == St.TRAV) return
        if (ldBuf > t && a.st == St.LOCO && tryLadder() && a.st == St.TRAV) return
        if (ledgeWant > t && a.st == St.LOCO && tryHang() && a.st == St.HANG) return
        if (barWant > t && a.st == St.LOCO && trySwing() && a.st == St.SWING) return
        if (a.st == St.SWING) { swingTick(moving, dt); return }
        if (a.st == St.HANG) { hangTick(dt, moving, moveYaw); return }
        if (a.st == St.SLIDE) { slideTick(dt); svx = sin(slideYaw) * a.spd; svz = cos(slideYaw) * a.spd; return }
        if (a.st != St.LOCO && a.st != St.CROUCH) { a.spd = M.lerp(a.spd, 0f, min(1f, dt * 8f)); svx = sin(f.yaw) * a.spd; svz = cos(f.yaw) * a.spd; idleFor = 0f; return }
        if (tryGlide(moving, moveYaw)) return
        if (stairDrive(dt, moving, moveYaw, m, crouch)) return
        val g = Arena.ground(f.x, f.z, f.y)
        if (f.y > g + 0.25f) { startFall(); return }
        f.y = g
        a.st = if (crouch) St.CROUCH else St.LOCO
        val lockT = lockTarget()
        val lock = lockT != null && m < 0.93f
        val near = nearest(5f) != null
        val target = if (!moving) 0f else if (crouch) 1.9f else if (lock) 1.5f + 1.5f * m else if (m < 0.5f) 1.7f else if (m < 0.93f) 4.2f else 5.9f
        var wx = if (moving) sin(moveYaw) * target else 0f
        var wz = if (moving) cos(moveYaw) * target else 0f
        // encostado numa parede não corre no lugar: some a parte do pedido que aponta para dentro dela
        if (moving) {
            val px = f.x + sin(moveYaw) * 0.12f; val pz = f.z + cos(moveYaw) * 0.12f
            Arena.push(px, f.y, pz, pushed)
            if (abs(pushed[0] - px) > 1e-4f) { wx = 0f; svx = 0f }
            if (abs(pushed[1] - pz) > 1e-4f) { wz = 0f; svz = 0f }
            if (hypot(wx, wz) < 0.6f) { moving = false; wx = 0f; wz = 0f; svx = 0f; svz = 0f }
        }
        // a velocidade persegue o pedido com aceleração; a trajetória futura sai da mesma curva
        val kv = if (!moving) 9f else if (t < easeUntil) 2.1f else 7f
        val e = exp(-kv * dt)
        svx = wx + (svx - wx) * e; svz = wz + (svz - wz) * e
        if (!moving && hypot(svx, svz) < 0.08f) { svx = 0f; svz = 0f }
        f.x += svx * dt; f.z += svz * dt
        a.spd = hypot(svx, svz)
        val face = if (lock) faceYaw(P, lockT!!) else if (moving) moveYaw else f.yaw
        val still = !moving && a.spd < 0.15f
        val turnInPlace = still && lock && abs(M.angDiff(face, f.yaw)) > 0.7f
        val changed = hypot(wx - lastVX, wz - lastVZ) > 1.2f
        lastVX = wx; lastVZ = wz
        if (changed) { mmT = 0f; hold = 0f }
        if (moving) { idleFor = 0f; hold = 0f; breakName = "" }
        hold -= dt; mmT -= dt; mmSince += dt
        val base = db ?: return

        // perto de inimigo e parado: postura de luta
        if (still && !crouch && (near || lock) && !turnInPlace && hold <= 0f) {
            idleFor = 0f; breakName = ""; swapLoco(a, idleName(a), 1f); if (lock) f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * 10f); return
        }
        val inDb = f.track != null && base.entry(f.name, f.time) >= 0
        val ending = f.track != null && !f.loop && f.remaining < 0.2f
        if (still && !turnInPlace) {
            idleFor += dt
            val idle = if (crouch) "GS_Crouch_Idle_Loop" else "GS_Stand_Idle_Loop"
            if (breakName.isNotEmpty() && f.name == breakName && !f.done && !crouch) return
            // gestos de quem está parado
            if (idleFor > nextBreak) {
                idleFor = 0f; nextBreak = 6f + rnd.nextFloat() * 6f
                val pre = if (crouch) "GS_Crouch_Idle_Break_" else "GS_Stand_Idle_Break_"
                val list = gs.keys.filter { it.startsWith(pre) }.sorted()
                if (list.isNotEmpty()) { breakName = list[rnd.nextInt(list.size)]; playGs(breakName, 0.35f); return }
            }
            val crouchNow = f.name.contains("Crouch")
            // deixa a freada terminar; depois fica no ciclo de parado
            if (!inDb || ending || crouchNow != crouch || idleFor > 1.4f) {
                if (f.name != idle) playGs(idle, 0.35f, loop = true)
                return
            }
        }
        // correndo e virando aos poucos: segue no ciclo da corrida e o corpo acompanha o rumo real, sem trocar de
        // animação a cada movimento da câmera; os giros do pacote ficam para as viradas bruscas
        val off = abs(M.angDiff(moveYaw, f.yaw))
        if (!moving || crouch || lock || target < 4f || off < 0.35f) pivot = false else if (off > 1.75f) pivot = true
        if (moving && !crouch && !lock && !pivot && target >= 4f && a.spd > 3.2f && inDb && (f.loop || mmSince > 0.5f || ending)) {
            val easing = t < easeUntil
            val loop = if (target > 5f && !(easing && a.spd < 5.2f)) "GS_Sprint_Loop_F" else "GS_Run_Loop_F"
            // só entra no ciclo se o rumo mudou ou se já vinha reto (largadas continuam tocando enquanto é reto)
            val turning = abs(M.angDiff(moveYaw, steadyYaw)) > 0.2f
            val lt = base.tracks[loop]
            if (lt != null && (f.name == loop || turning || f.loop || ending)) {
                // saindo de um movimento, espera a mistura acabar antes de trocar de passada (trocar no meio dava um tranco)
                if (f.name != loop && !(easing && f.fading)) {
                    // entra no ciclo no ponto em que os pés estão mais parecidos
                    base.pose(base.entry(f.name, f.time), query)
                    if (easing) f.liveNext = true
                    playGs(loop, if (easing) 0.45f else 0.25f, loop = true, at = base.phase(loop, query))
                    P.locoClip = loop; used.add(loop); base.played(loop, t); mmSince = 0f
                }
                f.yaw += M.angDiff(atan2(svx, svz), f.yaw) * min(1f, dt * 24f)
                pace(a, f)
                steadyT = 1f; steadyYaw = moveYaw; steadySpd = target; mmT = 0.1f
                return
            }
        }
        // giro do corpo: o que a animação gira + correção na direção pedida
        if (f.track != null) f.yaw += f.rootTurn
        if (moving || lock) f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * (if (lock) 8f else 3.5f))
        pace(a, f)
        // seguindo reto na mesma velocidade, fica nos ciclos; as outras animações entram quando o comando muda
        if (!moving || abs(M.angDiff(moveYaw, steadyYaw)) > 0.2f || abs(target - steadySpd) > 0.4f || abs(M.angDiff(face, f.yaw)) > 0.3f) {
            steadyT = 0f; steadyYaw = moveYaw; steadySpd = target
        } else steadyT += dt
        val steady = steadyT > 0.9f
        if (steady && inDb && f.loop && !ending) return
        if (mmT > 0f && !ending && inDb) return
        mmT = 0.1f
        // trajetória pedida, vista pelo personagem
        val c = cos(f.yaw); val s = sin(f.yaw)
        for (i in 0 until 3) {
            val h = (i + 1) / 3f
            val q = (1f - exp(-kv * h)) / kv
            val px = wx * h + (svx - wx) * q; val pz = wz * h + (svz - wz) * q
            traj[i * 2] = c * px - s * pz; traj[i * 2 + 1] = s * px + c * pz
            val d = M.angDiff(face, f.yaw) * (1f - exp(-5f * h))
            traj[6 + i * 2] = sin(d); traj[7 + i * 2] = cos(d)
        }
        base.setTrajectory(query, traj)
        val cur = if (inDb) base.entry(f.name, f.time) else -1
        val usePose = cur >= 0
        if (usePose) base.pose(cur, query)
        if (!base.search(query, crouch, usePose, t, steady)) return
        val b = base.best
        val stanceChanged = cur >= 0 && base.isCrouch(cur) != crouch
        if (cur >= 0 && !ending && !stanceChanged && !(steady && !f.loop)) {
            if (b.name == f.name && abs(b.time - f.time) < 0.35f) return
            val keep = base.cost(query, cur, true)
            // só troca quando vale a pena
            if (b.cost > keep * 0.78f - 0.15f || (mmSince < 0.2f && !changed)) return
        }
        val bt = base.tracks[b.name] ?: return
        playGs(b.name, if (stanceChanged) 0.3f else 0.22f, loop = bt.loop, at = b.time)
        P.locoClip = b.name; used.add(b.name); base.played(b.name, t); mmSince = 0f
    }

    // ---------- escadas de degraus ----------
    // O quadro da animação vem da distância percorrida na escada, então cada pé cai sempre no seu degrau.
    private val E_IDLE = 0; private val E_START = 1; private val E_LOOP = 2; private val E_SETTLE = 3; private val E_STOP = 4; private val E_TURN = 5
    private var esc: Escada? = null; private var escDir = 1; private var escPhase = 0; private var escGear = 0   // 0 anda, 2 corre
    private var escDy = 0f; private var escFrom = 0f; private var escTarget = 0f; private var escT0 = 0f
    private val escQ = FloatArray(2); private val escW = FloatArray(2); private val escT = FloatArray(4)
    private val ESC_RUN_UP = 1.5f; private val ESC_RUN_DOWN = 1.7f   // quanto a corrida é acelerada
    private fun escCycle() = if (escGear == 2 && escDir > 0) 1.2f else 0.6f   // correndo para cima: 4 degraus por ciclo; no resto: 2

    // a corrida só tem o ciclo: início, parada e meia-volta usam os clipes de andar
    private fun escName(kind: String) = "ST_" + (if (kind == "loop" && escGear == 2) "R" else "W") + (if (escDir > 0) "U" else "D") + "_" + kind
    /** onde, ao longo do sentido da caminhada, cai o quadro 0 do ciclo (medido nas animações) */
    private fun escOff() = if (escDir > 0) (if (escGear == 2) 1.118f else 0.328f) else (if (escGear == 2) 0.4f else 0.02f)
    private fun escBase() = if (escDir > 0) 0.06f else 0.11f
    /** marcha pedida pelo analógico, com folga para não ficar trocando na beirada */
    private fun escWant(m: Float) = if (m > (if (escGear == 2) 0.5f else 0.65f)) 2 else 0

    private fun escPlay(n: String, fade: Float, loop: Boolean = false, speed: Float = 1f, at: Float = 0f) {
        used.add(n); P.f.playInPlace(n, ledgeTracks[n], fade, loop, speed, at); P.locoClip = n
    }

    private fun findStair(moveYaw: Float): Boolean {
        val f = P.f
        val list = if (Arena.somentePlataformaCasa) emptyList() else if (Arena.naCasa) Casa.escadas else course.stairs   // ilha do mar: sem as escadas da casa antiga
        for (e in list) {
            if (e.rise <= 0f) continue   // patamar: anda normal
            e.local(f.x, f.z, escQ)
            val s = escQ[0]
            if (s < -0.15f || s > e.len + 0.05f || abs(escQ[1]) > e.halfW + 0.05f) continue
            if (abs(f.y - e.degrau(s)) > 0.45f) continue
            val c = cos(M.angDiff(moveYaw, e.yawUp(s)))
            if (abs(c) < 0.7f) continue
            val dir = if (c > 0f) 1 else -1
            if ((dir > 0 && s > e.len - 0.2f) || (dir < 0 && s < 0.15f)) continue
            esc = e; escDir = dir; escPhase = E_LOOP
            escGear = 0; escGear = escWant(stickMag())
            escDy = f.y - e.linha(s, escBase())
            return true
        }
        return false
    }

    private fun leaveStair(): Boolean {
        val f = P.f
        esc = null
        f.y = Arena.ground(f.x, f.z, f.y + 0.15f)
        svx = sin(f.yaw) * P.spd; svz = cos(f.yaw) * P.spd
        return false
    }

    /** true = o personagem está numa escada e este quadro já foi resolvido */
    private fun stairDrive(dt: Float, stick: Boolean, moveYaw: Float, m: Float, crouch: Boolean): Boolean {
        if (mode != 3 || !P.f.has("ST_WU_loop")) return false
        val f = P.f; val a = P
        if (crouch || lockTarget() != null || nearest(5f) != null) return if (esc != null) leaveStair() else false
        // saiu da escada por outro caminho (pulo, queda, teleporte): esquece a escada antiga
        esc?.let { old ->
            old.local(f.x, f.z, escQ)
            if (t - escT0 > 0.2f || escQ[0] < -0.3f || escQ[0] > old.len + 0.3f || abs(escQ[1]) > old.halfW + 0.2f || abs(f.y - old.degrau(escQ[0])) > 0.7f) esc = null
        }
        escT0 = t
        if (esc == null && (!stick || !findStair(moveYaw))) return false
        val e = esc ?: return false
        a.st = St.LOCO; idleFor = 0f; breakName = ""; f.vx = 0f; f.vz = 0f
        e.local(f.x, f.z, escQ)
        var s = escQ[0]; var u = escQ[1]
        var yaw = e.yawUp(s) + (if (escDir < 0) PI.toFloat() else 0f)
        // distância ao longo do sentido em que se anda
        fun travel(v: Float) = if (escDir > 0) v else e.len - v
        var p = travel(s)


        val diff = if (stick) M.angDiff(moveYaw, yaw) else 0f
        // analógico para o lado: para no degrau em vez de deslizar de lado
        val moving = stick && (abs(diff) < 1.4f || abs(diff) > 2.2f)

        if (escPhase == E_TURN) {
            f.yaw += f.rootTurn
            if (f.remaining > 0.1f && f.name.startsWith("ST_")) return true
            escDir = -escDir; escPhase = E_IDLE
            f.yaw = e.yawUp(s) + (if (escDir < 0) PI.toFloat() else 0f)
            return true
        }
        if (moving && abs(diff) > 2.2f) {
            if (a.spd > 0.3f) {
                // meia-volta no degrau
                escGear = 0
                val n = escName(if (diff > 0f) "turnL" else "turnR")
                escDy = f.y - e.degrau(s); f.y = e.degrau(s) + escDy
                escPhase = E_TURN; a.spd = 0f; svx = 0f; svz = 0f
                escPlay(n, 0.15f, speed = 1.25f)
            } else { escDir = -escDir; escPhase = E_IDLE }
            return true
        }

        val idle = "GS_Stand_Idle_Loop"
        // cada ciclo toca no seu ritmo natural
        val quer = if (moving) escWant(m) else 0   // para soltar na corrida, volta antes a andar
        if (quer != escGear) {
            if (escPhase == E_IDLE || escPhase == E_STOP) {
                escGear = quer; escDy = f.y - e.linha(s, escBase())
            } else if (escPhase == E_LOOP) {
                // no meio do ciclo, só troca no ponto do passo em que as duas poses mais se parecem
                val cyc = if (escDir > 0) 1.2f else 0.6f
                val ponto = if (escDir > 0) 1.12f else 0.01f
                var fase = (p - ponto) % cyc
                if (fase < 0f) fase += cyc
                val folga = max(if (moving) 0.05f else 0.15f, a.spd * dt * 0.6f)
                if (min(fase, cyc - fase) < folga) {
                    escGear = quer
                    escDy = f.y - e.linha(s, escBase())   // cada ciclo tem sua altura: emenda sem salto
                }
            }
        }
        val natural = escCycle() / (f.skel.anims[escName("loop")]?.dur ?: 1.17f) *
            (if (escGear != 2) 1f else if (escDir > 0) ESC_RUN_UP else ESC_RUN_DOWN)
        if (moving) {
            // vindo de uma corrida a velocidade corta na hora, senão a passada dispara nos primeiros quadros
            a.spd = min(a.spd, natural * (if (escGear == 2) 1.2f else 1.8f))   // ao baixar de marcha, freia aos poucos
            a.spd += (natural - a.spd) * min(1f, dt * 5f)   // acelera e freia sem tranco
            if (escPhase == E_IDLE || escPhase == E_STOP) {
                escPhase = E_LOOP; escDy = f.y - e.linha(s, escBase())   // entra direto no ciclo
            } else if (escPhase == E_SETTLE) escPhase = E_LOOP
        } else if ((escPhase == E_LOOP || escPhase == E_START) && escGear < 2) {
            // termina o ciclo antes de parar, para o clipe de parada emendar no degrau certo
            val off = escOff() + (if (escDir > 0) 0.13f else 0.02f)   // quadro com os dois pés apoiados (um a cada degrau)
            escTarget = off + 0.3f * kotlin.math.ceil((p - off) / 0.3f - 0.1f)
            escPhase = E_SETTLE
        }

        var height = e.degrau(s)
        when (escPhase) {
            E_START -> {
                val tr = ledgeTracks[f.name]
                if (tr != null) { tr.at(f.time, escT); p = max(p, escFrom + escT[2]) }
                height = e.linha(if (escDir > 0) p else e.len - p, escBase())
                if (f.remaining < 0.06f) escPhase = E_LOOP
            }
            E_LOOP, E_SETTLE -> {
                if (escPhase == E_SETTLE) a.spd = natural
                p += a.spd * dt   // sempre reto: não há animação de andar de lado na escada
                if (escPhase == E_SETTLE && p >= escTarget) {
                    p = escTarget; escPhase = E_IDLE; a.spd = 0f
                    escDy = f.y - e.degrau(if (escDir > 0) p else e.len - p)
                    playGs(idle, 0.35f, loop = true)
                } else {
                    height = e.linha(if (escDir > 0) p else e.len - p, escBase())
                    val n = escName("loop")
                    val dur = f.skel.anims[n]?.dur ?: return leaveStair()
                    var k = ((p - escOff()) / escCycle()) % 1f
                    if (k < 0f) k += 1f
                    if (f.name != n) escPlay(n, 0.25f, loop = true, speed = 0f, at = k * dur) else { f.speed = 0f; f.time = k * dur }
                }
            }
            E_STOP -> {
                val tr = ledgeTracks[f.name]
                if (tr != null && f.name.endsWith("_stop")) { tr.at(f.time, escT); p = max(p, escFrom + escT[2]) }
                if (f.done || !f.name.endsWith("_stop")) escPhase = E_IDLE
            }
            else -> if (f.name != idle && !f.name.endsWith("_stop")) playGs(idle, 0.3f, loop = true)
        }
        s = if (escDir > 0) p else e.len - p
        // chegou na ponta: volta para a locomoção normal
        if ((escDir > 0 && s >= e.len) || (escDir < 0 && s <= 0f)) {
            e.world(s, u, escW); f.x = escW[0]; f.z = escW[1]
            return leaveStair()
        }
        e.world(s, u, escW); f.x = escW[0]; f.z = escW[1]
        escDy *= exp(-10f * dt)
        f.y = height + escDy
        yaw = e.yawUp(s) + (if (escDir < 0) PI.toFloat() else 0f)
        f.yaw += M.angDiff(yaw, f.yaw) * min(1f, dt * 10f)
        svx = sin(f.yaw) * a.spd; svz = cos(f.yaw) * a.spd
        return true
    }

    // o tronco inclina para dentro da curva e para a frente na arrancada
    private var leanYaw = 0f; private var leanSpd = 0f; private var leanTurn = 0f; private var leanPrev = 0f; private var leanTrend = 0f; private var leanFwd = 0f; private var leanOn = 0f
    private fun leanTick(dt: Float) {
        if (dt <= 0f) return
        val f = P.f
        val rate = M.clamp(M.angDiff(f.yaw, leanYaw) / dt, -6f, 6f); leanYaw = f.yaw
        val acc = M.clamp((P.spd - leanSpd) / dt, -12f, 12f); leanSpd = P.spd
        val running = P.st == St.LOCO && f.track != null
        leanOn += ((if (running) M.clamp((P.spd - 2.2f) / 1.2f, 0f, 1f) else 0f) - leanOn) * min(1f, dt * 6f)
        leanTurn += (M.clamp(rate / 2.2f, -1f, 1f) - leanTurn) * min(1f, dt * 6f)
        val amount = abs(leanTurn)
        leanTrend += ((amount - leanPrev) / dt - leanTrend) * min(1f, dt * 8f); leanPrev = amount
        leanFwd += (M.clamp(acc / 4f, 0f, 1f) - leanFwd) * min(1f, dt * 5f)
        // entrando na curva, no meio dela e saindo: cada fase usa sua pose
        val into = M.clamp(leanTrend * 0.7f, 0f, 1f); val outK = M.clamp(-leanTrend * 0.7f, 0f, 1f - into)
        val w = f.leanW; w.fill(0f)
        f.leanSprint = P.spd > 5f
        w[0] = leanFwd * leanOn
        val base = if (leanTurn > 0f) 1 else 4   // giro positivo = curva para a esquerda
        w[base] = amount * into * leanOn; w[base + 1] = amount * (1f - into - outK) * leanOn; w[base + 2] = amount * outK * leanOn
        for ((i, v) in w.withIndex()) if (v > 0.15f) { val n = (if (f.leanSprint) LeanSet.SPRINT else LeanSet.RUN)[i]; if (n.isNotEmpty()) used.add(n) }
    }

    // cabeça e tronco acompanham a direção da câmera
    private var lookX = 0f; private var lookY = 0f
    private fun lookAtCamera(dt: Float) {
        val f = P.f
        val free = !fly && esc == null && (P.st == St.LOCO || P.st == St.CROUCH || P.st == St.AIR)
        val rel = M.angDiff(camFwd(), f.yaw) * 180f / PI.toFloat()
        // de frente para a câmera não dá pra virar tanto: volta a olhar para a frente
        val back = M.clamp((165f - abs(rel)) / 30f, 0f, 1f)
        val tx = M.clamp(-rel, -110f, 110f) * back
        val up = 0.24f - camPitch
        val ty = M.clamp(up * (if (up > 0f) 190f else 100f), -50f, 45f) * back
        val k = min(1f, dt * 6f)
        lookX += (tx - lookX) * k; lookY += (ty - lookY) * k
        val airRoll = f.name.contains("Roll")
        f.aimW += ((if (free && !airRoll) 1f else 0f) - f.aimW) * min(1f, dt * 5f)
        f.aimCrouch = if (P.st == St.CROUCH) 1f else 0f
        f.aimX = lookX; f.aimY = lookY
    }
    /** clipe de passada do inimigo em postura de luta + quanto girar o corpo para o pé acompanhar */
    private fun strafeFor(rel: Float): Pair<String, Float> {
        val q = PI.toFloat() / 4
        return when {
            abs(rel) < 0.4f -> "KB_WalkFwd1" to 0f
            abs(rel) > 2.6f -> "KB_WalkBwd" to PI.toFloat()
            rel > 0 && rel < 1.9f -> "KB_WalkLeft45" to q
            rel < 0 && rel > -1.9f -> "KB_WalkRight45" to -q
            else -> "KB_WalkBwd" to PI.toFloat()
        }
    }
    private fun swapLoco(a: Actor, want: String, sp: Float) {
        if (a.locoClip != want || a.f.name != want) { a.locoClip = want; a.f.play(want, if (a.isPlayer) 0.12f else 0.2f, loop = true, speed = sp) } else a.f.speed = sp
    }

    // =====================================================================
    // DIRETOR (estilo Arkham): poucos atacam por vez, sempre na batida, com aviso
    private fun director() {
        if (pair != null || P.st == St.DOWN || waveClearT > 0f || playerDownT > 0f || mode == 1) return
        if (P.st == St.AIR || P.st == St.TRAV || P.st == St.SWING || P.st == St.HANG || P.st == St.WALLRUN || P.f.y - Arena.ground(P.f.x, P.f.z, P.f.y) > 0.3f) { nextAtk = max(nextAtk, t + BEAT); return }
        if (t < nextAtk) return
        val attacking = enemies.count { it.active && (it.telegraphing || it.st == St.ATTACK || it.charge) }
        val maxAtk = if (wave >= 4) 2 else 1
        if (attacking >= maxAtk) { nextAtk = t + BEAT * 0.5f; return }
        val cands = enemies.filter { it.active && it.alive && it.st == St.LOCO && dist(P, it) < 7f }
        if (cands.isEmpty()) { nextAtk = t + BEAT; return }
        // prefere quem está na frente da câmera (dá pra ver o aviso)
        val inView = cands.filter { abs(M.angDiff(faceYaw(P, it), camFwd())) < 1.2f }
        val pool = if (inView.isNotEmpty() && rnd.nextFloat() < 0.75f) inView else cands
        val e = pool[rnd.nextInt(pool.size)]
        e.charge = true; e.chargeHeavy = e.kind == 1 && rnd.nextFloat() < 0.6f
        nextAtk = t + BEAT * (if (wave >= 3) 3f else 4.5f) + rnd.nextInt(3) * BEAT * 0.5f
    }

    private fun startCounterable(e: Actor, strikeAt: Float): Boolean {
        val ok = cas.filter { e.f.has(it.attack) && P.f.has(it.hit) && it.pairs.any { p -> P.f.has(p.p) && e.f.has(p.e) } }
        if (ok.isEmpty()) return false
        val c = ok[rnd.nextInt(ok.size)]
        val lead = max(0.55f, strikeAt - t)
        // preparo lento até pouco antes do golpe; o final (0.12 s) roda na velocidade real
        val wind = if (c.hit.isEmpty()) 0.15f else max(0.05f, c.strike - 0.12f)
        e.ect = c; e.ectStrike = t + lead; e.ectTeleEnd = e.ectStrike - (c.strike - wind); e.ectStruck = false
        e.move = null; e.unblock = false; e.set(St.ATTACK, t); e.hitIdx = 0; e.impact0 = e.ectStrike
        e.f.yaw = faceYaw(P, e)
        e.f.play(c.attack, 0.15f, speed = wind / max(0.05f, e.ectTeleEnd - t), pair = true); e.f.stripRoot()
        return true
    }
    private val HEAVY_E = arrayOf("KB_m_Overhand_R", "KB_m_RoundhouseKickRight", "KB_m_HighKickRound_R_1", "KB_AxeKick", "KB_m_BackfistRound_R")
    private fun startUnblockable(e: Actor, strikeAt: Float) {
        val ok = HEAVY_E.filter { moves[it]?.hits?.isNotEmpty() == true && e.f.has(it) }
        if (ok.isEmpty()) return
        val mv = moves[ok[rnd.nextInt(ok.size)]]!!
        e.unblock = true; e.magnet = true; e.heavyHit = true
        startAttack(e, P, mv, 1, 1f, impactAt = max(strikeAt, t + mv.hits[0].t / 1.2f))
        say("VERMELHO: ESQUIVE!", Color.rgb(255, 59, 92))
    }

    private fun counterableTick(e: Actor, dt: Float) {
        e.ect ?: return
        if (e.st != St.ATTACK) { e.ect = null; return }
        val f = e.f
        if (!e.ectStruck) {
            f.yaw += M.angDiff(faceYaw(P, e), f.yaw) * min(1f, dt * 10f)
            // distância do par do pack (~0.9 m)
            val dE = dist(e, P); val want = e.ect!!.wantDist
            val mv = M.clamp(dE - want, -1.2f * dt, 1.6f * dt)
            val dx = P.f.x - f.x; val dz = P.f.z - f.z; val l = max(1e-3f, hypot(dx, dz))
            f.x += dx / l * mv; f.z += dz / l * mv
            if (t >= e.ectTeleEnd && f.speed < 1f) f.speed = 1f
            if (t >= e.ectStrike) { e.ectStruck = true; counterableStrike(e) }
        } else if (f.done || t >= e.ectStrike + (if (e.ect!!.hit.isEmpty()) 0.14f else 0.6f)) {
            e.ect = null
            f.playAligned(idleName(e), 0.25f, loop = true); e.st = St.LOCO; e.stT = t; e.locoClip = idleName(e); e.move = null
        }
    }
    private fun counterableStrike(e: Actor) {
        val c = e.ect ?: return
        if (P.st == St.PAIR || P.st == St.DOWN) return
        if (dist(e, P) > 2.2f) return
        if (t in P.invulnFrom..P.invulnTo) { audio.whoosh(); perfectDodge(); return }
        if (t in P.blockFrom..P.blockTo || (P.st == St.BLOCK && P.holdBlock)) {
            e.f.bone("RightHand", tmpA)
            audio.block(); burst(tmpA, 0.3f, 0.85f, 1f, 18, 2.6f); P.f.freeze = 0.08f; e.f.freeze = 0.08f; shake = 0.4f
            addGroove(0.03f); say("DEFENDEU", Color.rgb(45, 226, 255)); return
        }
        damagePlayer(e, 10f, false)
        // reação própria do pack, no mesmo instante do golpe
        if (P.st == St.HURT && P.f.has(c.hit)) {
            P.f.yaw = faceYaw(P, e); P.f.play(c.hit, 0.06f, at = c.strike)
            P.until = t + max(0.3f, ((P.f.clip?.dur ?: 0.6f) - c.strike) * 0.85f)
        }
    }

    // ---------- IA de cada inimigo: rondar em volta, abrir espaço, esperar a vez ----------
    private fun enemyAI(e: Actor, dt: Float) {
        if (e.ect != null) { counterableTick(e, dt); return }
        if (e.st == St.DOWN && e.alive && e.getupAt > 0f && t >= e.getupAt) { getUp(e); return }
        if (e.st != St.LOCO) { e.charge = false; return }
        val f = e.f
        val dE = dist(e, P)
        val face = faceYaw(e, P)
        if (e.charge) {
            if (P.st == St.DOWN || pair != null) { e.charge = false; return }
            // corre até a distância de golpe com a animação de corrida (pés acompanham o chão)
            if (dE > 2.0f) {
                val v = min(4.6f, (dE - 1.9f) * 6f)
                f.x += sin(face) * v * dt; f.z += cos(face) * v * dt
                f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * 12f)
                swapLoco(e, "MAP_Run", M.clamp(v / 3.15f, 0.8f, 1.45f)); return
            }
            e.charge = false
            // aviso curto, golpe cai na próxima batida com folga mínima de 0.55 s
            val b = (t + 0.55f + offset) / BEAT
            val strike = ceil(b) * BEAT - offset
            if (e.chargeHeavy) startUnblockable(e, strike) else if (!startCounterable(e, strike)) startUnblockable(e, strike)
            return
        }
        if (P.st == St.DOWN || waveClearT > 0f || mode == 1) { f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * 6f); swapLoco(e, idleName(e), 1f); return }
        // posição desejada no anel em volta do jogador
        e.orbitT += dt
        if (e.orbitT > 2.5f + rnd.nextFloat() * 2f) { e.orbitT = 0f; if (rnd.nextFloat() < 0.4f) e.orbit = -e.orbit; e.orbitR = 2.7f + rnd.nextFloat() * 1.6f }
        val ang = atan2(f.x - P.f.x, f.z - P.f.z) + e.orbit * 0.45f
        var tx = P.f.x + sin(ang) * e.orbitR; var tz = P.f.z + cos(ang) * e.orbitR
        // se afasta de outros inimigos
        for (o in enemies) if (o !== e && o.active && o.alive) { val dx = f.x - o.f.x; val dz = f.z - o.f.z; val d = hypot(dx, dz); if (d < 1.6f && d > 1e-3f) { tx += dx / d * (1.6f - d); tz += dz / d * (1.6f - d) } }
        val mx = tx - f.x; val mz = tz - f.z; val md = hypot(mx, mz)
        val far = dE > 6.5f
        val vmax = if (far) 3.4f else 1.15f
        val v = if (md < 0.35f) 0f else min(vmax, md * 1.5f)
        e.spd += (v - e.spd) * min(1f, dt * 6f)
        if (md > 1e-3f) { f.x += mx / md * e.spd * dt; f.z += mz / md * e.spd * dt }
        if (far && e.spd > 2f) { f.yaw += M.angDiff(atan2(mx, mz), f.yaw) * min(1f, dt * 8f); swapLoco(e, "MAP_Run", M.clamp(e.spd / 3.15f, 0.7f, 1.3f)); return }
        if (e.spd > 0.25f && md > 1e-3f) {
            val (clip, off) = strafeFor(M.angDiff(atan2(mx, mz), face))
            f.yaw += M.angDiff(atan2(mx, mz) - off, f.yaw) * min(1f, dt * 8f)
            swapLoco(e, clip, M.clamp(e.spd / 1.15f, 0.6f, 1.6f))
        } else { f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * 8f); swapLoco(e, idleName(e), 1f) }
    }

    private fun getUp(o: Actor) {
        o.f.pose()
        val l = FloatArray(3); val r = FloatArray(3); val n = FloatArray(3); val h = FloatArray(3)
        o.f.bone("LeftUpLeg", l); o.f.bone("RightUpLeg", r); o.f.bone("Neck", n); o.f.bone("Hips", h)
        val faceUp = ((l[2] - r[2]) * (n[0] - h[0]) - (l[0] - r[0]) * (n[2] - h[2])) > 0
        o.set(St.GETUP, t); o.getupAt = -1f
        o.f.playAligned(if (faceUp) "KB_GetUpBack" else "KB_GetUpFace", 0.3f, lying = true, speed = 1.3f)
        o.until = t + (o.f.clip?.dur ?: 1.6f) / 1.3f
    }

    // =====================================================================
    private val pushed = FloatArray(2)
    private fun actorTick(a: Actor, dt: Float) {
        a.f.x += a.f.vx * dt; a.f.z += a.f.vz * dt; val k = exp(-dt * 6f); a.f.vx *= k; a.f.vz *= k
        if (a.st != St.PAIR && a.st != St.TRAV && a.st != St.SWING && a.st != St.HANG && a.st != St.WALLRUN) {
            var py = a.f.y
            val es = esc
            if (a.isPlayer && es != null && a.st == St.LOCO) { es.local(a.f.x, a.f.z, escQ); py = max(py, es.degrau(escQ[0])) + 0.2f }
            val wall = Arena.push(a.f.x, py, a.f.z, pushed, if (a.isPlayer && a.st == St.SLIDE && slPk && !(slPhase == 3 || (slPhase == 2 && a.f.time * 30f >= 9f))) SL_TALL else 1.5f)
            // inimigo barrado por uma caixa: contorna pela ponta mais próxima (quina deste lado, depois a do outro)
            if (!a.isPlayer && a.st == St.LOCO) {
                if (wall != null && t >= a.detourUntil) {
                    val m = 0.75f
                    val alongZ = abs(pushed[0] - a.f.x) > abs(pushed[1] - a.f.z)
                    if (alongZ) {
                        val z = if (a.f.z > (wall.z0 + wall.z1) / 2f) wall.z1 + m else wall.z0 - m
                        val near = if (a.f.x < (wall.x0 + wall.x1) / 2f) wall.x0 - m else wall.x1 + m
                        val far = if (near < wall.x0) wall.x1 + m else wall.x0 - m
                        a.way = floatArrayOf(near, z, far, z)
                    } else {
                        val x = if (a.f.x > (wall.x0 + wall.x1) / 2f) wall.x1 + m else wall.x0 - m
                        val near = if (a.f.z < (wall.z0 + wall.z1) / 2f) wall.z0 - m else wall.z1 + m
                        val far = if (near < wall.z0) wall.z1 + m else wall.z0 - m
                        a.way = floatArrayOf(x, near, x, far)
                    }
                    a.wayI = 0; a.detourUntil = t + 4f
                }
                if (t < a.detourUntil) {
                    val dx = a.way[a.wayI] - pushed[0]; val dz = a.way[a.wayI + 1] - pushed[1]; val d = hypot(dx, dz)
                    if (d < 0.25f) { if (a.wayI == 0) a.wayI = 2 else a.detourUntil = 0f }
                    else { val v = 4.2f * dt / d; pushed[0] += dx * v; pushed[1] += dz * v }
                }
            }
            a.f.x = pushed[0]; a.f.z = pushed[1]
            // fora da movimentação (golpe, esquiva, dano) o corpo assenta no chão que houver embaixo
            if (a.st != St.AIR && a.st != St.LOCO && a.st != St.CROUCH && a.st != St.SWIM) a.f.y = max(Arena.ground(a.f.x, a.f.z, a.f.y), a.f.y - dt * 5f)
        }
        when (a.st) {
            St.ATTACK -> if (a.ect == null) attackTick(a, dt)
            St.HURT, St.BLOCK -> if (t >= a.until && !a.holdBlock) neutral(a)
            St.DODGE -> if (t >= a.until || a.f.done) { a.f.rm = false; if (a.isPlayer) a.spd = if (stickMag() > 0.3f) 3.3f else 0f; neutral(a, 0.14f) }
            St.STUN -> if (t >= a.until) neutral(a)
            St.DANCE -> if (t >= a.until && !party) { a.f.playAligned(idleName(a), 0.35f, loop = true); a.st = St.LOCO; a.locoClip = idleName(a) }
            St.GETUP -> if (a.f.done || t >= a.until) neutral(a, 0.3f)
            else -> {}
        }
    }

    private fun separate() {
        if (editing) return
        for (i in -1 until enemies.size) {
            val a = if (i < 0) P else enemies[i]
            if (i >= 0 && !a.active) continue
            for (j in i + 1 until enemies.size) {
                val b = enemies[j]
                if (!b.active || a.st == St.PAIR || b.st == St.PAIR || a.st == St.DOWN || b.st == St.DOWN || a.ect != null || b.ect != null) continue
                val dx = b.f.x - a.f.x; val dz = b.f.z - a.f.z; val d = max(1e-3f, hypot(dx, dz))
                if (d < 0.65f) { val m = (0.65f - d) / 2; a.f.x -= dx / d * m; a.f.z -= dz / d * m; b.f.x += dx / d * m; b.f.z += dz / d * m }
            }
        }
    }

    // =====================================================================
    // PARES (contra-ataques e finalizações)
    private fun startFinisher(e: Actor) {
        val ok = finishers.filter { P.f.has(it.p) && e.f.has(it.e) }
        if (ok.isEmpty()) return
        // cancela o ataque dele, se houver
        if (e.ect != null) { e.ect = null; e.f.stripX = 0f; e.f.stripZ = 0f }
        startPair(ok[rnd.nextInt(ok.size)], e)
    }

    private fun startPair(def: PairDef, e: Actor, at: Float = 0f, yaw: Float = Float.NaN) {
        if (!P.f.has(def.p) || !e.f.has(def.e)) return
        pair = def; pairE = e; pairT = t; pairK = 0
        while (pairK < def.imp.size && def.imp[pairK] <= at) pairK++
        pairYaw = if (yaw.isNaN()) faceYaw(P, e) else yaw; pairOX = P.f.x; pairOZ = P.f.z
        pairOrig[0] = P.f.x; pairOrig[1] = P.f.z; pairOrig[2] = P.f.yaw; pairOrig[3] = e.f.x; pairOrig[4] = e.f.z; pairOrig[5] = e.f.yaw
        for (a in arrayOf(P, e)) { a.move = null; a.set(St.PAIR, t); a.f.vx = 0f; a.f.vz = 0f; a.invulnTo = -1f; a.blockTo = -1f; a.holdBlock = false; a.unblock = false }
        P.f.play(def.p, if (at > 0f) 0.1f else 0.25f, pair = true, at = at)
        if (e.f.name == def.e) e.f.speed = 1f else e.f.play(def.e, if (at > 0f) 0.08f else 0.25f, pair = true, at = at)
        if (def.finisher) { e.f.hp = min(e.f.hp, 18f); say(def.name, Color.rgb(255, 210, 61)) }
        queued.clear(); P.tgt = e
        // os outros esperam a vez
        nextAtk = max(nextAtk, t + 1.2f)
    }

    private fun updatePair() {
        val d = pair ?: return
        val e = pairE ?: return
        val k = 1f - M.smooth((t - pairT) / 0.25f)
        P.f.x = pairOX + (pairOrig[0] - pairOX) * k; P.f.z = pairOZ + (pairOrig[1] - pairOZ) * k; P.f.yaw = pairYaw + M.angDiff(pairOrig[2], pairYaw) * k
        e.f.x = pairOX + (pairOrig[3] - pairOX) * k; e.f.z = pairOZ + (pairOrig[4] - pairOZ) * k; e.f.yaw = pairYaw + M.angDiff(pairOrig[5], pairYaw) * k
        val last = d.imp.last()
        val tc = P.f.time
        if (tc > last - 0.08f && tc < last + 0.4f) slowUntil = t + 0.05f
        if (P.f.done) endPair()
    }

    private fun pairImpacts() {
        val d = pair ?: return
        val e = pairE ?: return
        val tc = P.f.time
        while (pairK < d.imp.size && tc >= d.imp[pairK]) {
            val last = pairK == d.imp.size - 1
            e.f.bone("Spine1", tmpA)
            audio.hit(last); burst(tmpA, if (pairK % 2 == 1) 0.25f else 1f, if (pairK % 2 == 1) 0.9f else 0.25f, if (pairK % 2 == 1) 1f else 0.85f, if (last) 80 else 30, if (last) 5.5f else 3.2f)
            e.f.flash = if (last) 0.45f else 0.3f; shake = if (last) 1.4f else 0.6f; fovKick = if (last) -5f else -2f; combo++; comboT = t
            if (d.finisher) e.f.hp = if (last) 0f else max(1f, e.f.hp * (1f - 1f / (d.imp.size - pairK)))
            else e.f.hp = max(if (last) 0f else 1f, e.f.hp - 14f)
            pairK++
        }
    }

    private fun endPair() {
        val d = pair ?: return
        val e = pairE ?: return
        pair = null; pairE = null
        P.f.reanchor(); e.f.reanchor()
        e.f.pose(); e.f.bone("Hips", tmpA)
        val lying = tmpA[1] - e.f.y < 0.5f
        P.f.playAligned(idleName(P), 0.35f, loop = true); P.st = St.LOCO; P.locoClip = idleName(P)
        if (d.finisher || e.f.hp <= 0f) {
            e.set(St.DOWN, t); e.move = null; e.alive = false; e.getupAt = -1f
            if (!lying) e.f.play("KB_MidKO", 0.2f)
            say(if (enemies.none { it.active && it.alive }) "ONDA LIMPA!" else "FINALIZADO!", Color.rgb(255, 210, 61))
        } else if (lying) {
            e.set(St.DOWN, t); e.move = null; e.getupAt = t + 0.8f
        } else {
            e.f.playAligned(idleName(e), 0.35f, loop = true); e.st = St.LOCO; e.locoClip = idleName(e)
        }
        nextAtk = max(nextAtk, t + BEAT * 1.5f)
    }

    // =====================================================================
    private val DANCES = arrayOf("DN_high_rhythm_dance_01", "DN_high_rhythm_dance_02", "DN_high_rhythm_dance_03", "DN_high_rhythm_dance_04", "DN_mid_rhythm_dance_01", "DN_mid_rhythm_dance_02", "DN_mid_rhythm_dance_03", "DN_moonwalk_dance_01", "DN_slow_rhythm_dance_01", "DN_slow_rhythm_dance_02")
    private fun victoryDance(a: Actor, dur: Float) {
        val n = DANCES[rnd.nextInt(DANCES.size)]
        a.move = null; a.set(St.DANCE, t); a.until = if (dur > 0) t + dur else Float.MAX_VALUE
        a.f.playAligned(n, 0.35f, loop = dur <= 0)
    }

    fun startParty() {
        if (pair != null || P.st == St.DOWN) return
        party = true; victoryDance(P, 0f)
        for (e in enemies) if (e.active && e.alive && e.st != St.DOWN) { e.ect = null; e.f.stripX = 0f; e.f.stripZ = 0f; victoryDance(e, 0f) }
        say("DANCE!", Color.rgb(255, 61, 240))
    }
    fun stopParty() {
        party = false
        for (a in drawList()) if (a.st == St.DANCE) { a.f.playAligned(idleName(a), 0.35f, loop = true); a.st = St.LOCO; a.locoClip = idleName(a) }
        nextAtk = t + BEAT * 4; say("LUTE!", Color.WHITE)
    }

    private fun waves() {
        if (mode != 0) return
        if (playerDownT > 0f && t - playerDownT > 3f) { say("TENTE DE NOVO", Color.WHITE); startWave(true); return }
        if (waveClearT < 0f && pair == null && enemies.none { it.active && it.alive } && P.st != St.DOWN) {
            waveClearT = t; slowUntil = t + 0.6f
            if (P.st != St.PAIR) victoryDance(P, 2.6f)
            P.f.hp = min(100f, P.f.hp + 35f)
        }
        if (waveClearT > 0f && t - waveClearT > 3.2f) {
            wave++
            if (P.st == St.DANCE) { P.f.playAligned(idleName(P), 0.3f, loop = true); P.st = St.LOCO; P.locoClip = idleName(P) }
            startWave(false)
        }
    }

    // =====================================================================
    private fun burst(p: FloatArray, r: Float, g: Float, b: Float, n: Int, spd: Float) {
        repeat(n) {
            val a = rnd.nextFloat() * 6.283f; val y = rnd.nextFloat() * 2 - 1; val rr = sqrt(1 - y * y); val v = spd * (0.35f + rnd.nextFloat() * 0.65f)
            emitPart(p[0], p[1], p[2], cos(a) * rr * v, y * v + 0.8f, sin(a) * rr * v, 0.25f + rnd.nextFloat() * 0.35f, 0.6f, r, g, b, 0.035f + rnd.nextFloat() * 0.05f)
        }
        emitPart(p[0], p[1], p[2], 0f, 0f, 0f, 0.16f, 0.16f, r, g, b, 0.85f)
    }

    // =====================================================================
    // CÂMERA: atrás do jogador, enquadra o grupo, vira para quem vai atacar fora da tela
    private var lookUp = 0f
    private var clearD = 4.8f; private var liftP = 0f; private var sideY = 0f; private var swingCam = 0f; private var swingUp = 0f
    private val camTries = arrayOf(floatArrayOf(0.25f, 0f), floatArrayOf(0.5f, 0f), floatArrayOf(0.8f, 0f), floatArrayOf(0f, 0.7f), floatArrayOf(0f, -0.7f),
        floatArrayOf(0.4f, 1.2f), floatArrayOf(0.4f, -1.2f), floatArrayOf(1.1f, 0f), floatArrayOf(0.3f, 2.0f), floatArrayOf(0.3f, -2.0f))
    /** até que distância a câmera pode ir, nessa direção, sem entrar num obstáculo */
    private fun clearAt(pitch: Float, yaw: Float): Float {
        val cp = cos(pitch)
        var d = 0.1f
        while (d <= camDist) {
            if (inside(piv[0] + sin(yaw) * cp * d, piv[1] + sin(pitch) * d, piv[2] + cos(yaw) * cp * d)) return max(0.1f, d - 0.22f)
            d += 0.07f
        }
        return camDist
    }
    private var seeUp = 0f
    private var camVX = 0f; private var camVZ = 0f; private var camPX = 0f; private var camPZ = 0f
    /**
     * inclinação que a linha de visão até [px,py,pz] precisa para passar por cima das peças finas na frente.
     * [near]: menor distância considerada; [bars]: conta também as barras baixas.
     */
    private fun overPitch(pitch: Float, yaw: Float, px: Float, py: Float, pz: Float, near: Float, bars: Boolean): Float {
        val sy = sin(yaw); val cy = cos(yaw)
        if (abs(cy) < 0.2f) return pitch
        var best = pitch
        val reach = camDist * cos(pitch) + 0.4f
        for (b in Arena.boxes) if (b.see && !b.win && b.visible && b.y0 > -1f && (bars || b.y0 < 0.3f)) {
            // barra: só conta depois de o personagem sair de baixo dela (por baixo dá para ver)
            if (b.style == 6 && pz > b.z0 - 0.1f && pz < b.z1 + 0.1f) continue
            val d = ((b.z0 + b.z1) * 0.5f - pz) / cy
            if (d < -0.05f || d > reach) continue
            val x = px + sy * d
            if (x < b.x0 - 0.35f || x > b.x1 + 0.35f) continue
            val y = py + sin(pitch) / cos(pitch) * max(0f, d)
            if (y < b.y0 - 0.2f || y > b.h + 0.3f) continue
            best = max(best, min(1.33f, atan2(b.h + 0.4f - py, max(near, d))))
        }
        return best
    }

    private var camBoxes: Array<Box> = emptyArray(); private var camSrc: Any? = null; private var camN = -1
    /** só as caixas que a câmera pode bater (sem cenário de desenho nem peças finas): lista refeita quando o mapa muda */
    private fun inside(x: Float, y: Float, z: Float): Boolean {
        val src = Arena.boxes
        if (src !== camSrc || src.size != camN) { camSrc = src; camN = src.size; camBoxes = src.filter { !it.see && it.x1 - it.x0 > 0.2f }.toTypedArray() }
        for (b in camBoxes) {
            if (!b.visible || (!b.solid && (b.style <= 1 || b.style == 5)) || x <= b.x0 - 0.15f || x >= b.x1 + 0.15f) continue
            // desfaz o giro da peça (rampa, porta caída)
            var py = y; var pz = z
            if (b.angle != 0f) { val c = cos(b.angle); val s = sin(b.angle); val ry = y - b.pivY; val rz = z - b.pivZ; py = b.pivY + ry * c + rz * s; pz = b.pivZ - ry * s + rz * c }
            if (pz > b.z0 - 0.15f && pz < b.z1 + 0.15f && py > b.y0 + b.lift - 0.12f && py < b.h + b.lift + 0.15f) return true
        }
        return false
    }
    private var rampUp = 0f
    /** menor inclinação a partir de [pitch] em que a câmera fica por cima das rampas */
    private fun overRamp(pitch: Float, yaw: Float): Float {
        var p = pitch
        while (p < 1.33f) {
            var ok = true; var d = 0.6f
            while (d <= camDist && ok) {
                val x = piv[0] + sin(yaw) * cos(p) * d; val y = piv[1] + sin(p) * d; val z = piv[2] + cos(yaw) * cos(p) * d
                if (Arena.ramps.any { x > it.x0 - 0.2f && x < it.x1 + 0.2f && z > it.z0 && z < it.end && y < it.surface(z) + 0.35f }) ok = false
                d += 0.2f
            }
            // chegando, descendo ou ao pé da rampa: o topo não pode esconder as pernas (e a câmera sobe aos poucos)
            if (ok) for (r in Arena.ramps) {
                val f = P.f
                if (f.x < r.x0 || f.x > r.x1 || f.z < r.z0 - 3.5f || f.z > r.end + 2.5f || (!glOn && f.y > r.top - 0.1f && (f.y > r.top + 0.5f || cos(f.yaw) < 0.5f))) continue
                val tx = piv[0] + sin(yaw) * cos(p) * camDist; val ty = piv[1] + sin(p) * camDist; val tz = piv[2] + cos(yaw) * cos(p) * camDist
                // mira nos pés, um pouco à frente do corpo
                val fz = max(f.z, r.z0) + 0.4f
                val fy = min(f.y + 0.3f, (if (fz < r.end) r.surface(fz) else 0f) + 0.12f)
                var k = 0.06f
                while (k < 1f && ok) {
                    val x = f.x + (tx - f.x) * k; val y = fy + (ty - fy) * k; val z = fz + (tz - fz) * k
                    if (x > r.x0 && x < r.x1 && z < r.end && z > r.z0 - 6f && y < min(r.top, r.surface(max(z, r.z0))) + 0.08f) ok = false
                    k += 0.03f
                }
            }
            if (ok) break
            p += 0.04f
        }
        return p
    }
    private fun camera(dt: Float) {
        if (input.camDX != 0f || input.camDY != 0f) lastDrag = t
        camYaw -= input.camDX * 0.0065f; input.camDX = 0f
        run {   // arrastar para cima além do chão: a câmera fica rente ao personagem e passa a OLHAR para cima (sem atravessar o chão)
            val d = input.camDY * 0.004f; input.camDY = 0f
            if (d < 0f) { val room = camPitch - 0.02f; if (-d <= room) camPitch += d else { camPitch = 0.02f; lookUp = min(1.15f, lookUp + (-d - room)) } }
            else if (d > 0f) { if (lookUp > 0f) { val u = min(lookUp, d); lookUp -= u; camPitch = min(1.5f, camPitch + (d - u)) } else camPitch = min(1.5f, camPitch + d) }
            if (t - lastDrag > 3f && lookUp > 0f) lookUp = max(0f, lookUp - dt * 0.35f)
        }
        val dragging = t - lastDrag < 1.5f
        val pe = pairE
        // centro do grupo próximo
        var cx = 0f; var cz = 0f; var n = 0; var spread = 0f
        for (e in enemies) if (e.active && e.alive) { val d = dist(P, e); if (d < 7.5f) { cx += e.f.x; cz += e.f.z; n++; spread = max(spread, d) } }
        val fight = n > 0 || pe != null
        var tx = P.f.x; var tz = P.f.z
        if (pe != null) { tx = (P.f.x + pe.f.x) / 2; tz = (P.f.z + pe.f.z) / 2 }
        else if (n > 0) { tx += (cx / n - P.f.x) * 0.25f; tz += (cz / n - P.f.z) * 0.25f }
        val snap = camSnap
        val follow = if (snap) 1f else min(1f, dt * (if (fly) 20f else if (mode == 3) 12f else 9f)); camSnap = false
        bodyX = P.f.x; bodyZ = P.f.z
        if (mode == 3) {
            // na pista a câmera mira o quadril de verdade: acompanha saltos, quedas, cambalhotas e escaladas
            // (o root dá saltos de 0,4–0,8 m nas barras com o quadril contínuo: seguir o root fazia a câmera "teleportar")
            P.f.bone("Hips", tmpA)
            tx = tmpA[0]; tz = tmpA[2]; bodyX = tx; bodyZ = tz
            piv[0] += (tx - piv[0]) * follow; piv[2] += (tz - piv[2]) * follow
            var py = tmpA[1] + 0.22f
            // subindo numa beirada o quadril passa rente à quina: a mira sobe para cima dela, senão a câmera cola no personagem
            for (b in Arena.boxes) if (b.visible && b.solid && b.angle == 0f && b.x1 - b.x0 > 0.2f && tx > b.x0 - 0.2f && tx < b.x1 + 0.2f && tz > b.z0 - 0.2f && tz < b.z1 + 0.2f) {
                val top = b.h + b.lift
                if (py > b.y0 + b.lift && py < top + 0.4f && top + 0.4f - py < 1f) py = top + 0.4f
            }
            piv[1] += (py - piv[1]) * (if (snap) 1f else min(1f, dt * 10f))
        } else { piv[0] += (tx - piv[0]) * follow; piv[2] += (tz - piv[2]) * follow; piv[1] += ((if (pe != null) 1.0f else 1.15f) + P.f.y - piv[1]) * follow }
        if (!dragging) {
            val lk = lockTarget()
            val m = stickMag()
            if (lk != null) {
                camYaw += M.angDiff(faceYaw(P, lk) + PI.toFloat(), camYaw) * min(1f, dt * 3f)
            }
            if (mode == 3) {
                // volta sozinha para trás do personagem
                if (P.spd > 1f) {
                    val rel = M.angDiff(P.f.yaw + PI.toFloat(), camYaw)
                    // correndo na direção da câmera não força a volta
                    if (abs(rel) < 2.4f) camYaw += rel * min(1f, dt * 1.4f * min(1f, P.spd / 4f))
                }
            }
        }
        val wantD = if (mode == 3) 4.5f + (if (fly) 0.9f * vooAberto else 0f) else if (pe != null) 4.4f else if (fight) M.clamp(4.6f + spread * 0.32f, 4.8f, 7.2f) else 4.3f
        camDist += (wantD - camDist) * min(1f, dt * 3f)
        fovKick *= (1f - min(1f, dt * 6f))
        vooFov += ((if (fly && (P.spd > 12f || abs(vooVy) > 12f)) 16f else 0f) - vooFov) * min(1f, dt * 3f)
        fov = 54f + fovKick + vooFov
        val j = shake * 0.045f
        // na escada a câmera vai para trás de quem escala (olhando para a parede), um pouco de lado
        val onLadder = mode == 3 && P.st == St.TRAV && ldOn > 0 && ldOn != 5
        if (onLadder && !dragging) camYaw += M.angDiff(PI.toFloat(), camYaw) * min(1f, dt * 2.6f)
        // no balanço a câmera abre para o lado: mostra o arco e a barra não tapa o personagem
        swingCam += ((if (onLadder) 0.62f else if (mode == 3 && P.st == St.SWING) (if (barM == Bm.MOVE || barM == Bm.TOP || barM == Bm.HANG && !barLet && barAmp < 0.25f || barM == Bm.LEAP && leapV != 0) 0.22f else 0.78f) else if (mode == 3 && P.st == St.HANG) (if (wall != null) (if (!camFace().isNaN()) 0f else if (wFace === wall?.front) -0.35f else 0.35f) else ledgeSwing()) else if (mode == 3 && P.st == St.WALLRUN) (if (wrChain) 0.07f else 0.6f * wrSide) else 0f) - swingCam) * min(1f, dt * 3.5f)
        // na parede de escalada a câmera acompanha a face em que ele está (inclusive dobrando a quina)
        if (mode == 3 && P.st == St.HANG && wall != null && !dragging) {
            val fixed = if (wMove == W_TOP) Float.NaN else camFace()   // subindo no topo volta para trás dele
            camYaw += M.angDiff(if (fixed.isNaN()) P.f.yaw + PI.toFloat() else fixed, camYaw) * min(1f, dt * 2.6f)
        }
        var pitch = camPitch; var yw = camYaw
        if (mode == 3) {
            // não atravessa paredes: com algo no caminho, a câmera sobe para olhar por cima; se ainda não couber, chega mais perto
            // candidatos: como está; mais alta; ou girando um pouco para o lado
            var wp = 0f; var wy = 0f; var best = clearAt(camPitch, camYaw)
            if (best < 2.4f) {
                var score = min(best, 2.4f)
                for (c in camTries) {
                    val pt = min(1.52f, camPitch + c[0]); val cl = clearAt(pt, camYaw + c[1])
                    val sc = min(cl, 2.4f) - c[0] * 0.35f - abs(c[1]) * 0.45f
                    if (sc > score + 0.15f) { score = sc; wp = pt - camPitch; wy = c[1] }
                }
            }
            val k = if (snap) 1f else min(1f, dt * (if (clearAt(camPitch + liftP, camYaw + sideY) < 2f) 14f else 5f))   // tampou: sobe rápido
            liftP += (wp - liftP) * k; sideY += (wy - sideY) * k
            swingUp += ((if (P.st == St.SWING) 0.24f else if (P.st == St.WALLRUN && wrChain) 0.2f else 0f) - swingUp) * min(1f, dt * 3f)
            pitch = camPitch + liftP + swingUp; yw = camYaw + sideY + swingCam
            // cerca ou barra entre a câmera e o personagem: a câmera sobe e olha por cima dela
            // (e já olha um instante à frente, para estar no alto quando ele desce do outro lado)
            if (snap || dt <= 0f) { camVX = 0f; camVZ = 0f } else {
                camVX += (M.clamp((piv[0] - camPX) / dt, -7f, 7f) - camVX) * min(1f, dt * 8f)
                camVZ += (M.clamp((piv[2] - camPZ) / dt, -7f, 7f) - camVZ) * min(1f, dt * 8f)
            }
            camPX = piv[0]; camPZ = piv[2]
            val low = min(piv[1], Arena.ground(P.f.x, P.f.z, P.f.y) + 1.1f)
            val barJump = P.st == St.TRAV && fx === FX_BAR
            // saltando a barra alta ele cai logo atrás dela: a câmera já mira onde ele vai pousar
            val land = if (barJump) overPitch(pitch, yw, piv[0], low, piv[2], 0.55f, true) else pitch
            val need = max(0f, maxOf(overPitch(pitch, yw, piv[0], piv[1], piv[2], 0.3f, true),
                overPitch(pitch, yw, piv[0] + camVX * 0.4f, low, piv[2] + camVZ * 0.4f, 0.9f, barJump), land) - pitch)
            seeUp += (need - seeUp) * (if (snap) 1f else min(1f, dt * (if (need > seeUp) 10f else 2.6f)))
            pitch = min(1.52f, pitch + seeUp)
            val rampNeed = overRamp(pitch, yw) - pitch
            rampUp += (rampNeed - rampUp) * (if (snap) 1f else min(1f, dt * (if (rampNeed > rampUp) 3.8f else 2.2f)))
            pitch = min(1.52f, pitch + rampUp)
            val free = max(clearAt(pitch, yw), 1.2f)   // nunca entra no personagem
            clearD = if (snap || free < clearD) free else clearD + (free - clearD) * min(1f, dt * 3f)
        } else clearD = camDist
        val cp = cos(pitch)
        cam[3] = piv[0]; cam[4] = piv[1] + (if (mode == 3) tan(lookUp) * clearD else 0f); cam[5] = piv[2]
        cam[0] = piv[0] + sin(yw) * cp * clearD + sin(t * 91f) * j
        cam[1] = piv[1] + sin(pitch) * clearD + cos(t * 113f) * j
        cam[2] = piv[2] + cos(yw) * cp * clearD
        val sp = swPool
        if (P.st == St.SWIM && sp != null && mode == 3) {
            // nadando: a câmera acompanha por baixo d'água, dentro da piscina e acima do fundo
            camUnder += ((if (piv[1] < sp.wl - 0.1f) 1f else 0f) - camUnder) * min(1f, dt * 5f)
            if (camUnder > 0.02f) {
                cam[0] = M.clamp(cam[0], sp.x0 + 0.25f, sp.x1 - 0.25f)
                if (sp.floorAt(piv[0], piv[2]) < -0.5f) cam[2] = M.clamp(cam[2], sp.z0 + 0.25f, sp.z1 - 0.25f)
            }
            cam[1] = max(sp.floorAt(cam[0], cam[2]) + 0.25f, cam[1])
        } else {
            camUnder = 0f
            // v39: no túnel o "chão" é o dele, não o piso da plataforma que passa por cima (a câmera subia para lá)
            val pisoCam = if (Arena.naCasa && !Arena.somentePlataformaCasa && Casa.juntoDoTunel(P.f.x, P.f.y, P.f.z)) Arena.terrain(cam[0], cam[2], P.f.y + 1.15f) else Arena.terrain(cam[0], cam[2])
            cam[1] = max(0.15f + pisoCam, cam[1])
        }
        if (mode == 3) { windowsView(); pitView() }
    }
}
