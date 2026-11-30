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
class Gs(val cat: String, val loop: Boolean, val speed: Float, val go: Float, val brake: Float, val turned: Float, val land: Float, val takeoff: Float)
/** transição de locomoção em andamento */
enum class Tr { NONE, START, STOP, TURN, LAND, BREAK }
class CAtk(val atk: String, val attack: String, val hit: String, val strike: Float, val pairs: List<PairDef>, val wantDist: Float = 0.9f)

enum class St { LOCO, CROUCH, AIR, ATTACK, LUNGE, DODGE, BLOCK, HURT, STUN, PAIR, DOWN, GETUP, DANCE, SLIDE }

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
    val targetable get() = active && alive && st != St.DOWN && st != St.GETUP && st != St.PAIR
}

class Game(val audio: Audio, val input: Input, val hud: HudState) {
    companion object { const val MAX_E = 6 }
    lateinit var P: Actor
    val enemies = ArrayList<Actor>()
    val active: List<Actor> get() = enemies.filter { it.active }
    fun drawList(): List<Actor> = listOf(P) + active
    val moves = HashMap<String, Move>()
    val finishers = ArrayList<PairDef>(); val counters = ArrayList<PairDef>(); val cas = ArrayList<CAtk>()
    var t = 0f; private var offset = 0f
    val BEAT = Audio.BEAT
    private val rnd = java.util.Random()
    // câmera
    var camYaw = 0f; var camPitch = 0.24f; var camDist = 4.8f; var fov = 54f; var fovKick = 0f; private var lastDrag = -9f
    private val piv = FloatArray(3); private var camSnap = true
    val cam = FloatArray(6)
    // efeitos
    class Part(var x: Float, var y: Float, var z: Float, var vx: Float, var vy: Float, var vz: Float, var life: Float, val max: Float, val r: Float, val g: Float, val b: Float, val s: Float)
    val parts = ArrayList<Part>()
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
    /** 0 = ondas, 1 = treino com boneco parado, 2 = treino com boneco que ataca */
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
            gs[k] = Gs(o.getString("cat"), o.getBoolean("loop"), n("speed"), n("go"), n("brake"), n("turned"), n("land"), n("takeoff"))
        }
    }

    fun init(pf: Fighter, efs: List<Fighter>) {
        P = Actor(pf, true)
        for (f in efs) enemies.add(Actor(f, false))
        reset()
    }

    /** reinicia a partida a partir da onda 1 */
    fun reset() { if (mode != 0) { startTraining(mode == 2); return }; wave = 1; startWave(true) }

    fun startFight() { viewer = false; mode = 0; wave = 1; startWave(true) }

    fun startTraining(attacks: Boolean) {
        viewer = false; mode = if (attacks) 2 else 1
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
    private fun pretty(n: String) = n.removePrefix("GS_").removePrefix("KB_").removePrefix("CA_").removePrefix("DG_").removePrefix("DN_").removePrefix("MAP_")
        .replace(Regex("^(p|m)_"), "").replace('_', ' ').uppercase()

    private fun startWave(resetPlayer: Boolean) {
        if (resetPlayer) {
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
        if (viewer) { viewerStep(dt); return }
        processInput()
        if (!party) { playerLoco(dt); director(); for (e in enemies) if (e.active) enemyAI(e, dt) }
        updatePair()
        actorTick(P, dt); for (e in enemies) if (e.active) actorTick(e, dt)
        separate()
        P.f.update(dt * slow); for (e in enemies) if (e.active) e.f.update(dt * slow)
        P.f.pose(); for (e in enemies) if (e.active) e.f.pose()
        pairImpacts()
        waves()
        for (p in parts) { p.life -= dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.vy -= 6f * dt }
        parts.removeAll { it.life <= 0 }
        shake = max(0f, shake - dt * 4.5f)
        if (fever && t > feverUntil) { fever = false; groove = 0.25f; say("FIM DO FEVER", Color.rgb(176, 112, 255)) }
        if (!fever) groove = max(0f, groove - dt * 0.012f)
        if (combo > 0 && t - comboT > 3.5f) combo = 0
        if (t < dashTrailUntil) trail()
        camera(dt)
        markers()
        publish()
    }

    private fun trail() {
        for (b in arrayOf("Head", "Spine1", "Hips", "LeftHand", "RightHand", "LeftFoot", "RightFoot")) {
            P.f.bone(b, tmpA); parts.add(Part(tmpA[0], tmpA[1], tmpA[2], 0f, 0.15f, 0f, 0.28f, 0.28f, 1f, 0.24f, 0.9f, if (b == "Spine1" || b == "Hips") 0.3f else 0.17f))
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
        vCats.removeAll { it.second.isEmpty() }
    }
    fun startViewer() {
        buildViewer(); if (vCats.isEmpty()) return
        if (!viewer) vPrevMode = mode
        viewer = true; party = false; pair = null; pairE = null; queued.clear(); warn = 0f; parts.clear()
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
            "v:exit" -> { viewer = false; if (vPrevMode == 0) startFight() else startTraining(vPrevMode == 2); return }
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
        for (p in parts) { p.life -= dt }; parts.removeAll { it.life <= 0 }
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
                val (r, g, b) = when { e.unblock -> Triple(1f, 0.12f, 0.15f); window -> Triple(0.2f, 0.95f, 1f); else -> Triple(1f, 0.85f, 0.2f) }
                val s = if (window) 0.55f + pulse * 0.2f else 0.38f
                parts.add(Part(tmpA[0], tmpA[1] + 0.42f, tmpA[2], 0f, 0f, 0f, 0.02f, 0.02f, r, g, b, s))
                parts.add(Part(tmpA[0], tmpA[1] + 0.42f, tmpA[2], 0f, 0f, 0f, 0.02f, 0.02f, 1f, 1f, 1f, s * 0.35f))
            } else e.teleK = max(0f, e.teleK - 0.1f)
            if (e.st == St.STUN) { e.f.bone("Head", tmpA); parts.add(Part(tmpA[0] + sin(t * 6f) * 0.25f, tmpA[1] + 0.3f, tmpA[2] + cos(t * 6f) * 0.25f, 0f, 0f, 0f, 0.02f, 0.02f, 1f, 0.85f, 0.2f, 0.18f)) }
        }
        val tg = P.tgt
        if (tg != null && tg.targetable && dist(P, tg) < 8f && P.st != St.PAIR)
            parts.add(Part(tg.f.x, 0.04f, tg.f.z, 0f, 0f, 0f, 0.02f, 0.02f, 1f, 0.24f, 0.9f, 0.55f))
    }

    // =====================================================================
    // ENTRADA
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
        St.SLIDE -> a.f.time > 0.75f
        else -> false
    }

    private fun press(b: Btn) {
        if (playerDownT > 0f || waveClearT > 0f && b != Btn.PAUSA) return
        when (b) {
            Btn.SOCO, Btn.CHUTE -> {
                if (P.st == St.PAIR || P.st == St.DOWN || P.st == St.GETUP || P.st == St.AIR) return
                if (b == Btn.SOCO) { val s = enemies.firstOrNull { it.active && it.st == St.STUN && dist(P, it) < 4.5f }; if (s != null && pair == null) { startFinisher(s); return } }
                if (!canAct(P)) { if (queued.isEmpty()) queued.addLast(b to t); return }
                playerAttack(if (b == Btn.SOCO) 'S' else 'C')
            }
            Btn.DEFESA -> defend()
            Btn.ESQUIVA -> dodge()
            Btn.PULAR -> jump()
            Btn.AGACHAR -> if (P.st == St.LOCO && P.spd > 4.2f) startSlide()
            Btn.PAUSA -> {}
            Btn.MIRA -> {
                lockMode = !lockMode
                if (lockMode && P.tgt?.targetable != true) P.tgt = nearest(10f)
                say(if (lockMode) "MIRA TRAVADA" else "MIRA LIVRE", Color.rgb(45, 226, 255))
            }
        }
    }

    private fun nearest(maxD: Float): Actor? = enemies.filter { it.targetable && dist(P, it) < maxD }.minByOrNull { dist(P, it) }

    /** alvo estilo free flow: direção do analógico manda; sem analógico, continua no alvo atual ou o mais perto */
    private fun pickTarget(): Actor? {
        if (lockMode) { val l = P.tgt; if (l != null && l.targetable) return l }
        val m = stickMag()
        val cands = enemies.filter { it.targetable && dist(P, it) < 8.5f }
        if (cands.isEmpty()) return null
        if (m > 0.35f) {
            val sy = stickYaw()
            val best = cands.minByOrNull { abs(M.angDiff(faceYaw(P, it), sy)) * 2.4f + dist(P, it) * 0.28f }!!
            return if (abs(M.angDiff(faceYaw(P, best), sy)) < 1.15f) best else null
        }
        val cur = P.tgt
        if (cur != null && cur.targetable && dist(P, cur) < 3.5f) return cur
        return cands.minByOrNull { dist(P, it) + abs(M.angDiff(faceYaw(P, it), P.f.yaw)) * 0.6f }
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
        P.f.play("GS_Sprint_Loop_F", 0.08f, loop = true, speed = 1.5f)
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
        if (rnd.nextFloat() < 0.8f) { P.f.bone("Spine1", tmpA); parts.add(Part(tmpA[0], tmpA[1], tmpA[2], 0f, 0.2f, 0f, 0.22f, 0.22f, 1f, 0.24f, 0.9f, 0.16f)) }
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
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR || P.st == St.HURT && t < P.until) return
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
    private var slideYaw = 0f; private var slideV = 0f
    private val SLIDE_HIP = floatArrayOf(0f, 38f, 76f, 77f, 78f, 81f, 80f, 66f, 63f, 46f, 18f, -1f, 5f)
    private fun slideComp(at: Float): Float {
        val x = M.clamp(at / 0.2f, 0f, 11.99f); val i = x.toInt(); val f = x - i
        return -(SLIDE_HIP[i] + (SLIDE_HIP[i + 1] - SLIDE_HIP[i]) * f) * 0.75f * PI.toFloat() / 180f
    }
    private fun startSlide() {
        P.set(St.SLIDE, t); P.move = null
        slideYaw = P.f.yaw; slideV = max(P.spd, 6.2f)
        P.f.play("MAP_Slide", 0.1f, speed = 1.45f, at = 0.15f)
        P.invulnFrom = t; P.invulnTo = t + 0.55f
        audio.whoosh()
    }
    private fun slideTick(dt: Float) {
        val f = P.f
        slideV = max(0f, slideV - dt * 7.5f)
        f.x += sin(slideYaw) * slideV * dt; f.z += cos(slideYaw) * slideV * dt
        f.yaw = slideYaw + slideComp(f.time)
        P.spd = slideV
        if (f.time >= 1.45f) { f.yaw = slideYaw; P.spd = if (stickMag() > 0.3f) 3.3f else 0f; neutral(P, 0.2f) }
    }
    private fun lockTarget(): Actor? = if (lockMode) P.tgt?.takeIf { it.targetable && dist(P, it) < 12f } else null

    private fun dodge() {
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR || (P.st == St.HURT && t - P.stT < 0.15f)) return
        val doubleTap = t - lastDodgeTap < 0.3f; lastDodgeTap = t
        if (P.st == St.DODGE && t < P.until - 0.1f) { if (queued.isEmpty()) queued.addLast(Btn.ESQUIVA to t); return }
                P.move = null; queued.clear()
        val m = stickMag()
        // alvo de referência: quem está atacando (ou o mais perto)
        val threat = enemies.filter { it.active && it.telegraphing }.minByOrNull { strikeAt(it) } ?: nearest(6f)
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
    // PULO
    private var airKind = "Stand"; private var landed = false; private var landT = 0f; private var rolling = false
    private var leftFoot = false
    private fun foot(): String { leftFoot = !leftFoot; return if (leftFoot) "Lfoot" else "Rfoot" }

    private fun jump() {
        if (P.st != St.LOCO && P.st != St.CROUCH) return
        airKind = when { P.spd < 0.5f -> "Stand"; P.spd < 2.5f -> "Walk"; P.spd < 4.8f -> "Run"; else -> "Sprint" }
        val n = "GS_Jump_F_Start_${airKind}_${foot()}"
        val m = gs[n] ?: return
        P.set(St.AIR, t); trans = Tr.NONE; landed = false; rolling = false
        P.f.play(n, 0.08f, speed = 1.15f, at = max(0f, m.takeoff - 0.1f))
        P.f.lockXZ = true
        audio.whoosh()
    }

    private fun airTick(dt: Float, moving: Boolean, moveYaw: Float, m: Float) {
        val a = P; val f = a.f
        if (!rolling) {
            f.x += sin(f.yaw) * a.spd * dt; f.z += cos(f.yaw) * a.spd * dt
            if (moving) { f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 7f); a.spd = M.lerp(a.spd, max(a.spd, 3f * m), min(1f, dt * 3f)) }
        }
        if (!landed) {
            val info = gs[f.name]
            if (info != null && f.time < info.land - 0.03f) return
            // tocou o chão: aterrissagem (segurando AGACHAR em velocidade vira rolamento)
            rolling = input.held[Btn.AGACHAR.ordinal] && (airKind == "Run" || airKind == "Sprint")
            val ft = if (leftFoot) "Lfoot" else "Rfoot"
            val n = if (rolling) "GS_Jump_F_Land_Roll_$ft" else "GS_Jump_F_Land_${airKind}_Light_$ft"
            val lm = gs[n] ?: run { endAir(); return }
            f.play(n, 0.08f, speed = if (rolling) 1.35f else 1.15f, at = max(0f, lm.land - 0.03f), rm = rolling)
            if (!rolling) f.lockXZ = true
            landed = true; landT = t
            return
        }
        if (rolling) {
            if (t - landT >= 0.65f) { a.spd = if (moving) 3.6f else 0f; endAir() }
        } else if (t - landT >= 0.16f) {
            if (!moving) { a.spd = 0f; a.st = St.LOCO; trans = Tr.LAND; transName = f.name; transEnd = (gs[f.name]?.land ?: 0f) + 0.8f }
            else endAir()
        }
    }
    private fun endAir() { P.st = St.LOCO; P.locoClip = ""; trans = Tr.NONE }

    // =====================================================================
    // LOCOMOÇÃO DO JOGADOR (pacote GASP: saída, passada, freada, meia-volta e parado)
    private var trans = Tr.NONE; private var transName = ""; private var transEnd = 0f
    private var nextBreak = 9f; private var wasMoving = false

    private fun startTrans(kind: Tr, n: String, at: Float, len: Float, sp: Float, fade: Float, rm: Boolean = true): Boolean {
        if (!P.f.has(n)) return false
        P.f.play(n, fade, speed = sp, at = at, rm = rm)
        trans = kind; transName = n; transEnd = at + len; P.locoClip = n
        return true
    }
    private fun gait(spd: Float) = if (spd < 2.3f) "Walk" else if (spd < 4.6f) "Run" else "Sprint"
    private fun loopFor(a: Actor, n: String, spd: Float) {
        val ref = gs[n]?.speed ?: 0f
        swapLoco(a, n, if (ref > 0.1f) M.clamp(spd / ref, 0.6f, 1.6f) else 1f)
    }

    private fun playerLoco(dt: Float) {
        val a = P; val f = a.f
        val m = stickMag()
        val moving = m > 0.15f
        val moveYaw = stickYaw()
        val crouchHeld = input.held[Btn.AGACHAR.ordinal]
        if (a.st == St.LUNGE) { trans = Tr.NONE; lungeTick(dt); return }
        if (a.st == St.AIR) { airTick(dt, moving, moveYaw, m); wasMoving = moving; return }
        if (a.st == St.SLIDE) { trans = Tr.NONE; slideTick(dt); return }
        if (a.st != St.LOCO && a.st != St.CROUCH) { trans = Tr.NONE; wasMoving = false; a.spd = M.lerp(a.spd, 0f, min(1f, dt * 8f)); return }
        // outra ação trocou o clipe: a transição acabou
        if (trans != Tr.NONE && f.name != transName) trans = Tr.NONE
        val lockT = lockTarget()
        val lock = lockT != null && m < 0.93f
        val near = nearest(5f) != null
        val target = if (!moving) 0f else if (crouchHeld) 1.7f else if (lock) 1.2f + 1.4f * m else if (m < 0.5f) 1.6f else if (m < 0.93f) 3.8f else 6f
        val before = a.spd
        val started = moving && !wasMoving
        wasMoving = moving

        // meia-volta: a animação conduz o corpo até virar
        if (trans == Tr.TURN) {
            if (f.time < transEnd && !crouchHeld) { a.spd = max(3f, a.spd); return }
            trans = Tr.NONE
            val g = gait(if (moving) target else 3.8f)
            f.playAligned("GS_${g}_Loop_F", 0.2f, loop = true); a.locoClip = f.name
        }

        // meia-volta ao inverter o analógico correndo
        if (moving && !lock && !crouchHeld && abs(M.angDiff(moveYaw, f.yaw)) > 2.45f &&
            (before > 2.8f || trans == Tr.STOP && !transName.startsWith("GS_Walk"))) {
            val g = if (before > 4.6f || transName.startsWith("GS_Sprint")) "Sprint" else "Run"
            val side = if (M.angDiff(moveYaw, f.yaw) > 0f) "L" else "R"
            val n = "GS_${g}_Turn_${side}_180_${foot()}"
            val info = gs[n]
            if (info != null && info.turned > info.brake && startTrans(Tr.TURN, n, info.brake, info.turned - info.brake, 1.4f, 0.12f)) return
        }

        a.spd += (target - a.spd) * min(1f, dt * (if (target > a.spd) 20f else 18f))
        var yawTo = moveYaw
        var strafe: String? = null
        if (lock) {
            yawTo = faceYaw(P, lockT!!)
            if (moving) strafe = dirFor(M.angDiff(moveYaw, yawTo), a.locoClip)
        }

        // saída: arranque a partir de parado
        if (started && !lock && !crouchHeld && before < 0.6f) {
            f.yaw = moveYaw
            val n = "GS_${gait(target)}_Start_F_${foot()}"
            val info = gs[n]
            if (info != null) startTrans(Tr.START, n, info.go + 0.1f, 0.7f, 1.5f, 0.1f)
        }
        // freada ao soltar o analógico
        if (!moving && before > 1.2f && trans == Tr.NONE && !lock && !crouchHeld) {
            val n = "GS_${gait(before)}_Stop_F_${foot()}"
            val info = gs[n]
            if (info != null && startTrans(Tr.STOP, n, info.brake, 1.0f, 1.25f, 0.12f)) a.spd = 0f
        }

        when (trans) {
            Tr.START -> if (moving && !lock && !crouchHeld && f.time < transEnd && abs(M.angDiff(moveYaw, f.yaw)) < 1.6f) {
                f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 14f); a.st = St.LOCO; return
            }
            Tr.STOP, Tr.LAND -> if (!moving && !crouchHeld && f.time < transEnd) { a.spd = 0f; a.st = St.LOCO; return }
            Tr.BREAK -> if (!moving && !crouchHeld && !near && !lock && !f.done) { a.st = St.LOCO; return }
            else -> {}
        }
        trans = Tr.NONE

        if (moving) { f.x += sin(moveYaw) * a.spd * dt; f.z += cos(moveYaw) * a.spd * dt }
        if (lock) {
            // o corpo fica virado pro alvo e as passadas acompanham a direção
            f.yaw += M.angDiff(yawTo, f.yaw) * min(1f, dt * 12f)
        } else if (moving) f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 14f)

        if (crouchHeld) {
            a.st = St.CROUCH
            if (a.spd > 0.3f) loopFor(a, "GS_Crouch_Loop_${strafe ?: "F"}", a.spd) else swapLoco(a, "GS_Crouch_Idle_Loop", 1f)
            return
        }
        a.st = St.LOCO
        if (a.spd < 0.25f) {
            if (near || lock) { swapLoco(a, idleName(a), 1f); nextBreak = t + 8f; return }
            if (a.locoClip != "GS_Stand_Idle_Loop") nextBreak = t + 7f + rnd.nextFloat() * 6f
            else if (t > nextBreak) {
                nextBreak = t + 14f
                val n = "GS_Stand_Idle_Break_v0${1 + rnd.nextInt(6)}"
                if (startTrans(Tr.BREAK, n, 0f, 60f, 1f, 0.35f, rm = false)) return
            }
            swapLoco(a, "GS_Stand_Idle_Loop", 1f)
        } else if (strafe != null) loopFor(a, "GS_${if (a.spd < 2.3f) "Walk" else "Run"}_Loop_$strafe", a.spd)
        else loopFor(a, "GS_${gait(a.spd)}_Loop_F", a.spd)
    }
    /** direção da passada (8 lados) em relação para onde o corpo olha; com folga para não ficar alternando */
    private val DIRS = arrayOf("F", "FL", "LL", "BL", "B", "BR", "RR", "FR")
    private fun dirFor(rel: Float, current: String): String {
        val step = PI.toFloat() / 4
        val cur = DIRS.indexOf(current.substringAfter("_Loop_", ""))
        if (cur >= 0 && abs(M.angDiff(rel, cur * step)) < step * 0.7f) return DIRS[cur]
        return DIRS[((Math.round(rel / step) % 8) + 8) % 8]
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
    private fun actorTick(a: Actor, dt: Float) {
        a.f.x += a.f.vx * dt; a.f.z += a.f.vz * dt; val k = exp(-dt * 6f); a.f.vx *= k; a.f.vz *= k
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
        val all = drawList()
        for (i in all.indices) for (j in i + 1 until all.size) {
            val a = all[i]; val b = all[j]
            if (a.st == St.PAIR || b.st == St.PAIR || a.st == St.DOWN || b.st == St.DOWN || a.ect != null || b.ect != null) continue
            val dx = b.f.x - a.f.x; val dz = b.f.z - a.f.z; val d = max(1e-3f, hypot(dx, dz))
            if (d < 0.65f) { val m = (0.65f - d) / 2; a.f.x -= dx / d * m; a.f.z -= dz / d * m; b.f.x += dx / d * m; b.f.z += dz / d * m }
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
            parts.add(Part(p[0], p[1], p[2], cos(a) * rr * v, y * v + 0.8f, sin(a) * rr * v, 0.25f + rnd.nextFloat() * 0.35f, 0.6f, r, g, b, 0.035f + rnd.nextFloat() * 0.05f))
        }
        parts.add(Part(p[0], p[1], p[2], 0f, 0f, 0f, 0.16f, 0.16f, r, g, b, 0.85f))
    }

    // =====================================================================
    // CÂMERA: atrás do jogador, enquadra o grupo, vira para quem vai atacar fora da tela
    private fun camera(dt: Float) {
        if (input.camDX != 0f || input.camDY != 0f) lastDrag = t
        camYaw -= input.camDX * 0.0065f; input.camDX = 0f
        camPitch = M.clamp(camPitch + input.camDY * 0.004f, 0.02f, 1.0f); input.camDY = 0f
        val dragging = t - lastDrag < 1.5f
        val pe = pairE
        // centro do grupo próximo
        var cx = 0f; var cz = 0f; var n = 0; var spread = 0f
        for (e in enemies) if (e.active && e.alive && dist(P, e) < 7.5f) { cx += e.f.x; cz += e.f.z; n++; spread = max(spread, dist(P, e)) }
        val fight = n > 0 || pe != null
        var tx = P.f.x; var tz = P.f.z
        if (pe != null) { tx = (P.f.x + pe.f.x) / 2; tz = (P.f.z + pe.f.z) / 2 }
        else if (n > 0) { tx += (cx / n - P.f.x) * 0.25f; tz += (cz / n - P.f.z) * 0.25f }
        val follow = if (camSnap) 1f else min(1f, dt * 9f); camSnap = false
        piv[0] += (tx - piv[0]) * follow; piv[2] += (tz - piv[2]) * follow
        piv[1] += ((if (pe != null) 1.0f else 1.15f) - piv[1]) * follow
        if (!dragging) {
            val lk = lockTarget()
            val threat = enemies.filter { it.active && it.telegraphing }.minByOrNull { strikeAt(it) }
            val m = stickMag()
            if (lk != null) {
                camYaw += M.angDiff(faceYaw(P, lk) + PI.toFloat(), camYaw) * min(1f, dt * 3f)
            }
        }
        val wantD = if (pe != null) 4.4f else if (fight) M.clamp(4.6f + spread * 0.32f, 4.8f, 7.2f) else 4.3f
        camDist += (wantD - camDist) * min(1f, dt * 3f)
        fovKick *= (1f - min(1f, dt * 6f))
        fov = 54f + fovKick
        val cp = cos(camPitch); val j = shake * 0.045f
        cam[3] = piv[0]; cam[4] = piv[1]; cam[5] = piv[2]
        cam[0] = piv[0] + sin(camYaw) * cp * camDist + sin(t * 91f) * j
        cam[1] = piv[1] + sin(camPitch) * camDist + cos(t * 113f) * j
        cam[2] = piv[2] + cos(camYaw) * cp * camDist
    }
}
