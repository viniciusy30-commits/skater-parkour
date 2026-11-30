package com.skaterparkour.app

import android.graphics.Color
import org.json.JSONObject
import kotlin.math.*

/** Dados de um golpe (instantes de impacto medidos na exportação). */
class Hit(val t: Float, val limb: String, val reach: Float, val y: Float)
class Move(val name: String, val dur: Float, val hits: List<Hit>) {
    val heavy = name.startsWith("KB_m_") || name.contains("Superpunch") || name.contains("Axe") || name.contains("Round")
    val mid: Boolean get() = hits.firstOrNull()?.let { it.y < 1.2f } ?: false
}
class PairDef(val name: String, val p: String, val e: String, val imp: FloatArray, val finisher: Boolean)

enum class St { LOCO, CROUCH, AIR, ATTACK, DODGE, BLOCK, HURT, STUN, PAIR, DOWN, GETUP, DANCE, SLIDE }

/** Personagem + estado de jogo. */
class Actor(val f: Fighter, val isPlayer: Boolean) {
    var st = St.LOCO; var stT = 0f
    var move: Move? = null; var hitIdx = 0; var t0 = 0f; var sp = 1f; var impact0 = 0f; var grade = 0
    var invulnFrom = 0f; var invulnTo = -1f
    var blockFrom = 0f; var blockTo = -1f; var holdBlock = false
    var until = 0f; var lockYaw = true; var cancelAt = 0f; var magnet = true; var finisherHit = false
    var locoClip = ""; var spd = 0f
    var stunUsed = false; var downFaceUp = false
    var lastMove = ""
    fun set(s: St, now: Float) { st = s; stT = now }
    val busy get() = st != St.LOCO && st != St.CROUCH
}

class Game(val audio: Audio, val input: Input, val hud: HudState) {
    lateinit var P: Actor; lateinit var E: Actor
    val moves = HashMap<String, Move>()
    val finishers = ArrayList<PairDef>(); val counters = ArrayList<PairDef>()
    var t = 0f; private var offset = 0f
    val BEAT = Audio.BEAT
    private val rnd = java.util.Random()
    // câmera
    var camYaw = 0f; var camPitch = 0.22f; var camDist = 4.4f; var fov = 52f; var fovKick = 0f; private var lastDrag = -9f
    private val piv = FloatArray(3); private var camSnap = true
    val cam = FloatArray(6)
    // efeitos
    class Part(var x: Float, var y: Float, var z: Float, var vx: Float, var vy: Float, var vz: Float, var life: Float, val max: Float, val r: Float, val g: Float, val b: Float, val s: Float)
    val parts = ArrayList<Part>()
    var shake = 0f; var slow = 1f; var slowUntil = 0f
    // ritmo / combo
    var combo = 0; var chain = 0; var chainKind = ' '; var lastAtkT = -9f
    var groove = 0f; var fever = false; var feverUntil = 0f
    private val queued = ArrayDeque<Pair<Btn, Float>>()
    private var lastDodgeTap = -9f
    var kosP = 0; var kosE = 0
    // inimigo
    private var enemyNext = 3f; private var aiT = 0f
    var warn = 0f; var warnPhase = 0f
    // par
    private var pair: PairDef? = null; private var pairT = 0f; private var pairK = 0; private var pairOrig = FloatArray(6)
    private var pairOX = 0f; private var pairOZ = 0f; private var pairYaw = 0f
    // round
    private var roundDownT = -1f; private var downActor: Actor? = null
    var party = false

    fun load(json: String) {
        val j = JSONObject(json)
        val mv = j.getJSONObject("moves")
        for (k in mv.keys()) {
            val o = mv.getJSONObject(k); val hs = o.getJSONArray("hits")
            moves[k] = Move(k, o.getDouble("dur").toFloat(), (0 until hs.length()).map { val h = hs.getJSONObject(it); Hit(h.getDouble("t").toFloat(), h.getString("limb"), h.getDouble("reach").toFloat(), h.getDouble("y").toFloat()) })
        }
        fun pairs(a: org.json.JSONArray, fin: Boolean, out: ArrayList<PairDef>) {
            for (i in 0 until a.length()) { val o = a.getJSONObject(i); val im = o.getJSONArray("imp")
                out.add(PairDef(o.getString("name"), o.getString("p"), o.getString("e"), FloatArray(im.length()) { im.getDouble(it).toFloat() }, fin)) }
        }
        pairs(j.getJSONArray("finishers"), true, finishers); pairs(j.getJSONArray("counters"), false, counters)
    }

    fun init(pf: Fighter, ef: Fighter) {
        P = Actor(pf, true); E = Actor(ef, false)
        reset()
    }

    fun reset() {
        for (a in arrayOf(P, E)) { a.f.hp = 100f; a.st = St.LOCO; a.move = null; a.stunUsed = false; a.f.vx = 0f; a.f.vz = 0f; a.f.y = 0f }
        P.f.x = 0f; P.f.z = -1.6f; P.f.yaw = 0f; E.f.x = 0f; E.f.z = 1.6f; E.f.yaw = PI.toFloat()
        P.f.play("KB_Idle_2", 0.2f, loop = true); E.f.play("KB_Idle_3", 0.2f, loop = true)
        P.locoClip = "KB_Idle_2"; E.locoClip = "KB_Idle_3"
        camYaw = PI.toFloat(); camSnap = true; combo = 0; chain = 0; groove = 0f; fever = false; pair = null; roundDownT = -1f; party = false
        enemyNext = t + BEAT * 4
    }

    // ---------- relógio musical ----------
    private fun beatTime() = t + offset
    private fun beatCeil(x: Float): Float { val h = BEAT / 2; return (ceil((x + offset) / h - 1e-4f) * h) - offset }
    private fun beatGrade(): Int { val h = BEAT / 2; val bt = beatTime(); val off = abs(bt - Math.round(bt / h) * h); return if (off < 0.075f) 2 else if (off < 0.125f) 1 else 0 }

    private fun say(s: String, c: Int) = hud.say(s, c)
    private fun dist(a: Actor, b: Actor) = hypot(b.f.x - a.f.x, b.f.z - a.f.z)
    private fun faceYaw(a: Actor, b: Actor) = atan2(b.f.x - a.f.x, b.f.z - a.f.z)
    private fun idleName(a: Actor) = if (a.isPlayer) "KB_Idle_2" else "KB_Idle_3"

    fun neutral(a: Actor, fade: Float = 0.25f) {
        a.st = St.LOCO; a.move = null; a.stT = t; a.locoClip = idleName(a)
        a.f.play(a.locoClip, fade, loop = true)
    }

    // =====================================================================
    fun step(dtReal: Float) {
        // sincroniza com o áudio (suave)
        val target = audio.musicTime.toFloat() - t
        offset += (target - offset) * min(1f, dtReal * 2f)
        if (t < slowUntil) slow = M.lerp(slow, 0.42f, min(1f, dtReal * 12f)) else slow = M.lerp(slow, 1f, min(1f, dtReal * 6f))
        val dt = dtReal
        t += dt
        processInput()
        if (!party) { playerLoco(dt); enemyAI(dt) }
        updatePair(dt)
        for (a in arrayOf(P, E)) actorTick(a, dt)
        separate()
        P.f.update(dt * slow); E.f.update(dt * slow)
        P.f.pose(); E.f.pose()
        pairImpacts()
        rounds()
        for (p in parts) { p.life -= dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.vy -= 6f * dt }
        parts.removeAll { it.life <= 0 }
        shake = max(0f, shake - dt * 4.5f)
        if (fever && t > feverUntil) { fever = false; groove = 0.3f }
        if (!fever) groove = max(0f, groove - dt * 0.015f)
        camera(dt)
        publish()
    }

    private fun publish() {
        hud.hpP = P.f.hp / 100f; hud.hpE = E.f.hp / 100f; hud.groove = if (fever) ((feverUntil - t) / 8f).coerceIn(0f, 1f) else groove; hud.fever = fever
        hud.combo = combo; hud.koP = kosP; hud.koE = kosE
        val h = BEAT; val bt = beatTime(); hud.beatPhase = ((bt % h) / h).let { if (it < 0) it + 1 else it }
        val ea = E
        hud.incoming = if (ect != null && !ectStruck) ectStrike - t else if (ea.st == St.ATTACK && ea.move != null && ea.hitIdx == 0 && ea.impact0 > t) ea.impact0 - t else -1f
        hud.finisherReady = E.st == St.STUN && pair == null
        hud.counterHint = hud.incoming in 0f..0.45f
        hud.lockOn = lockMode
        warn = if (hud.incoming >= 0f && hud.incoming < BEAT * 2) 1f else 0f; warnPhase = if (warn > 0f) M.clamp(hud.incoming / (BEAT * 2), 0f, 1f) else 0f
    }

    // =====================================================================
    // ENTRADA
    private fun processInput() {
        while (true) {
            val ev = input.events.poll() ?: break
            if (!ev.down) {
                if (ev.b == Btn.DEFESA && P.st == St.BLOCK && P.holdBlock) { P.holdBlock = false; P.f.play("KB_Block_End", 0.12f); P.until = t + 0.35f }
                continue
            }
            if (party) { if (ev.b != Btn.PAUSA) stopParty(); continue }
            press(ev.b)
        }
        // golpe guardado no buffer (apertou cedo demais)
        while (queued.isNotEmpty() && t - queued.first().second > 0.5f) queued.removeFirst()
        if (queued.isNotEmpty() && canAct(P)) press(queued.removeFirst().first)
        // segurar defesa sem golpe chegando = guarda contínua
        if (input.held[Btn.DEFESA.ordinal] && P.st == St.BLOCK && !P.holdBlock && t - P.stT > 0.32f && t > P.blockTo) {
            P.holdBlock = true; P.f.play("KB_Block_Loop", 0.12f, loop = true)
        }
    }

    private fun canAct(a: Actor): Boolean = when (a.st) {
        St.LOCO, St.CROUCH -> true
        St.ATTACK -> t >= a.cancelAt
        St.BLOCK -> !a.holdBlock && t > a.blockTo
        St.DODGE -> t > a.until - 0.12f
        St.SLIDE -> a.f.time > 0.75f
        else -> false
    }

    private fun press(b: Btn) {
        when (b) {
            Btn.SOCO, Btn.CHUTE -> {
                if (b == Btn.SOCO && E.st == St.STUN && pair == null && dist(P, E) < 3.5f) { startPair(finishers[rnd.nextInt(finishers.size)]); return }
                if (!canAct(P)) { if (queued.isEmpty()) queued.addLast(b to t); return }
                playerAttack(if (b == Btn.SOCO) 'S' else 'C')
            }
            Btn.DEFESA -> defend()
            Btn.ESQUIVA -> dodge()
            Btn.PULAR -> if (P.st == St.LOCO || P.st == St.CROUCH) jump() else if (canAct(P)) { neutral(P, 0.08f); jump() } else if (queued.size < 2) queued.addLast(b to t)
            Btn.AGACHAR -> {}
            Btn.PAUSA -> {}
            Btn.MIRA -> { lockMode = !lockMode; say(if (lockMode) "MIRA TRAVADA" else "MIRA LIVRE", Color.rgb(45, 226, 255)) }
        }
    }

    // direção do analógico relativa ao personagem: 0 neutro, 1 frente, 2 trás, 3 lado
    private fun stickRel(): Int {
        val sx = input.stickX; val sy = input.stickY; val m = hypot(sx, sy)
        if (m < 0.35f) return 0
        val world = camFwd() - atan2(sx, sy)
        val rel = M.angDiff(world, P.f.yaw)
        return when { abs(rel) < 0.8f -> 1; abs(rel) > 2.35f -> 2; else -> 3 }
    }
    private fun stickRelAngle(): Float = M.angDiff(camFwd() - atan2(input.stickX, input.stickY), P.f.yaw)
    /** direção para onde a câmera olha (frente do analógico) */
    fun camFwd() = camYaw + PI.toFloat()

    // =====================================================================
    // COMBOS
    private val POOL_S = arrayOf(
        arrayOf("KB_p_Jab_L_1", "KB_p_Jab_R_1", "KB_m_Jab_L", "KB_m_Jab_R", "KB_p_MidJab_L", "KB_p_MidJab_R"),
        arrayOf("KB_p_Hook_L", "KB_p_Hook_R", "KB_m_Hook_L", "KB_m_Hook_R", "KB_p_MidHook_L", "KB_p_MidHook_R"),
        arrayOf("KB_p_Elbow_L", "KB_p_Elbow_R", "KB_p_Elbow_Top_L", "KB_p_Elbow_Top_R", "KB_m_BackfistRound_R", "KB_m_BackfistRound_L", "KB_m_ElbowRound_R", "KB_m_ElbowRound_L"),
        arrayOf("KB_m_Uppercut_R", "KB_m_Uppercut_L", "KB_m_Overhand_R", "KB_m_Overhand_L", "KB_m_Backelbow_Uppercut_R", "KB_p_Uppercut_L", "KB_p_Uppercut_R"))
    private val COMBO_S = arrayOf("KB_p_OneTwo", "KB_p_OneTwoThree", "KB_p_DoubleJab", "KB_p_DoubleHooks", "KB_m_OneTwo", "KB_m_Jab_RLhook_combo", "KB_p_RabbitPunch_Loop", "KB_p_Jab_LRL_combo")
    private val POOL_C = arrayOf(
        arrayOf("KB_p_MidKick_R_1", "KB_p_MidKick_L_1", "KB_p_MidKickFront_R", "KB_p_MidKickFront_L", "KB_p_MidKickStraight_R"),
        arrayOf("KB_m_KneeRight", "KB_m_KneeLeft", "KB_p_LowKick_R_1", "KB_p_LowKick_L_1", "KB_m_LowKickRound_R"),
        arrayOf("KB_m_MidKick_R", "KB_m_MidKick_L", "KB_m_MidKick_R_2", "KB_m_MidKick_L_2", "KB_m_MidKickStraight_R", "KB_m_MidKickRoud_R_1", "KB_m_MidKickRoud_L_1"),
        arrayOf("KB_m_HighKick_R", "KB_m_HighKick_R_2", "KB_p_HighKick_R_1", "KB_m_HighKickRound_R_1", "KB_m_HighKickRound_L_1", "KB_m_RoundhouseKickRight", "KB_m_SideKickLeft", "KB_AxeKick", "KB_m_KickUppercut_R"))
    private val COMBO_C = arrayOf("KB_m_MidKick_LL_2_combo", "KB_m_MidRabbitKick_R_combo", "KB_m_Jab_RLhookRMidKick_combo")
    private val DIR_S = mapOf(1 to arrayOf("KB_m_Overhand_R", "KB_m_BackfistRoundFar_R", "KB_m_Jab_R"), 2 to arrayOf("KB_p_Uppercut_L", "KB_p_Uppercut_R", "KB_m_Uppercut_R", "KB_p_MidUppercut_L", "KB_p_MidUppercut_R"), 3 to arrayOf("KB_m_Hook_L", "KB_m_Hook_R", "KB_m_BackfistRound_R", "KB_m_BackfistRound_L", "KB_m_ElbowRound_R"))
    private val DIR_C = mapOf(1 to arrayOf("KB_MidKickStraightLong", "KB_MidKickStraightLong_2", "KB_m_MidKickStraight_R"), 2 to arrayOf("KB_p_LowKick_R_1", "KB_p_LowKick_L_1", "KB_m_LowKickRound_R", "KB_m_LowKickL_Special"), 3 to arrayOf("KB_m_MidKickRoud_R_1", "KB_m_HighKickRound_R_1", "KB_m_RoundhouseKickRight", "KB_m_SideKickLeft"))

    // escolha estável (sem sorteio) que alterna lados a cada sequência
    private var strings = 0
    private fun pickSeq(pool: Array<String>, a: Actor): Move? {
        val ok = pool.filter { moves[it]?.hits?.size == 1 && a.f.has(it) && it != a.lastMove }
            .ifEmpty { pool.filter { moves[it]?.hits?.isNotEmpty() == true && a.f.has(it) && it != a.lastMove } }
        if (ok.isEmpty()) return null
        if (chain == 0) strings++
        return moves[ok[strings % ok.size]]
    }

    private fun pickFrom(pool: Array<String>, a: Actor): Move? {
        val ok = pool.filter { moves[it]?.hits?.isNotEmpty() == true && a.f.has(it) && it != a.lastMove }
        if (ok.isEmpty()) return null
        return moves[ok[rnd.nextInt(ok.size)]]
    }

    private fun playerAttack(kind: Char) {
        if (P.st == St.AIR || P.st == St.DOWN || P.st == St.GETUP) return
        val grade = beatGrade()
        if (t - lastAtkT > 0.9f || chain >= 4) chain = 0
        chainKind = kind
        val crouch = input.held[Btn.AGACHAR.ordinal]
        var mv: Move? = null
        if (crouch) mv = pickSeq(if (kind == 'S') arrayOf("KB_crouch_p_Jab_L", "KB_crouch_p_Uppercut_R", "KB_crouch_m_Uppercut_R") else arrayOf("KB_crouch_m_LowKickRound_R"), P)
        if (mv == null) mv = pickSeq((if (kind == 'S') POOL_S else POOL_C)[min(chain, 3)], P)
        if (mv == null) return
        P.finisherHit = chain == 3
        chain++; lastAtkT = t
        val sm = hypot(input.stickX, input.stickY)
        val stickYaw = camFwd() - atan2(input.stickX, input.stickY)
        val dE = dist(P, E)
        P.magnet = when {
            E.st == St.DOWN -> false
            lockedOn() -> true
            dE > 4f -> false
            sm > 0.4f -> abs(M.angDiff(faceYaw(P, E), stickYaw)) < 1.1f
            else -> dE < 3.2f
        }
        if (!P.magnet && sm > 0.4f) P.f.yaw = stickYaw
        startAttack(P, E, mv, grade, maxSp = if (P.finisherHit) 1.0f else 1.15f, immediate = true)
        // o robô às vezes defende/esquiva
        if (E.st == St.LOCO && !mv.heavy && rnd.nextFloat() < 0.18f) enemyDefend(mv)
    }

    private fun startAttack(a: Actor, target: Actor, mv: Move, grade: Int, maxSp: Float, impactAt: Float = -1f, immediate: Boolean = false) {
        val h0 = mv.hits[0].t
        val sp = if (immediate) maxSp else if (impactAt > 0) 1f else M.clamp(h0 / max(0.05f, beatCeil(t + max(0.14f, h0 / maxSp)) - t), if (mv.heavy) 1f else 0.85f, maxSp)
        val skip = if (immediate) max(0f, h0 - (if (P.finisherHit) 0.32f else 0.24f)) else 0f
        val imp = if (impactAt > 0) impactAt else t + (h0 - skip) / sp
        val wasAttacking = a.st == St.ATTACK
        a.move = mv; a.hitIdx = 0; a.sp = sp; a.grade = grade; a.lastMove = mv.name
        a.t0 = imp - h0 / sp; a.impact0 = imp
        a.until = a.t0 + mv.dur / sp
        a.cancelAt = a.t0 + (mv.hits.last().t + 0.22f) / sp
        if (immediate) a.until = min(a.until, a.cancelAt + 0.45f)
        a.set(St.ATTACK, t)
        // transição suave: 0.12 s (0.16 s quando emenda golpe em golpe), nunca um corte seco
        if (a.t0 <= t + 0.01f) a.f.play(mv.name, if (wasAttacking) 0.15f else 0.1f, speed = sp, at = max(0f, (t - a.t0) * sp))
        if (mv.heavy) audio.whoosh()
    }

    private fun attackTick(a: Actor, target: Actor, dt: Float) {
        val mv = a.move ?: return
        if (a.f.name != mv.name && t >= a.t0) a.f.play(mv.name, 0.08f, speed = a.sp, at = max(0f, (t - a.t0) * a.sp))
        // ímã: aproxima e mira para o golpe encostar
        if (a.hitIdx < mv.hits.size && !a.magnet) { val h = mv.hits[a.hitIdx]; if (t >= a.t0 + h.t / a.sp - 1e-4f) { impact(a, target, mv, h); a.hitIdx++ } }
        else if (a.hitIdx < mv.hits.size && target.st != St.DOWN) {
            val h = mv.hits[a.hitIdx]
            val hitAt = a.t0 + h.t / a.sp
            val dx = target.f.x - a.f.x; val dz = target.f.z - a.f.z; val d = max(1e-3f, hypot(dx, dz))
            val face = atan2(dx, dz)
            val left = max(hitAt - t, 0f); val w = if (left <= dt) 1f else M.clamp(dt / left, 0f, 1f)
            a.f.yaw += M.angDiff(face, a.f.yaw) * min(1f, w * 2f)
            val reach = max(h.reach + 0.18f, 0.6f)
            if (d < 3.2f) { val mvd = (d - reach) * w; val cap = 5.5f * dt; val m = M.clamp(mvd, -cap, cap); a.f.x += dx / d * m; a.f.z += dz / d * m }
            if (t >= hitAt - 1e-4f) { impact(a, target, mv, h); a.hitIdx++ }
        }
        if (a.isPlayer && t >= a.cancelAt && hypot(input.stickX, input.stickY) > 0.5f) { neutral(a, 0.15f); return }
        if (t >= a.until - 0.02f || (a.hitIdx >= mv.hits.size && a.f.done)) neutral(a, 0.18f)
    }

    private val tmpA = FloatArray(3); private val tmpB = FloatArray(3)
    private fun impact(a: Actor, o: Actor, mv: Move, h: Hit) {
        a.f.pose(); a.f.bone(h.limb, tmpA)
        val dist = hypot(tmpA[0] - o.f.x, tmpA[2] - o.f.z)
        if (o.st == St.DOWN || o.st == St.PAIR) return
        if (dist > (if (a.magnet) 1.7f else 1.0f)) { if (a.isPlayer) { combo = 0; } ; return }
        // esquiva
        if (t in o.invulnFrom..o.invulnTo) {
            audio.whoosh()
            if (o.isPlayer) { addGroove(0.12f); say("ESQUIVOU", Color.rgb(140, 255, 210)); slowUntil = t + 0.25f } else say("DESVIOU", Color.rgb(143, 168, 208))
            return
        }
        val blocked = t in o.blockFrom..o.blockTo || (o.st == St.BLOCK && o.holdBlock)
        val heavy = (a.isPlayer && a.finisherHit) || (!a.isPlayer && mv.heavy)
        if (blocked && !(heavy && a.isPlayer && fever)) {
            audio.block(); burst(tmpA, 0.3f, 0.85f, 1f, 18, 2.6f); a.f.freeze = 0.07f; o.f.freeze = 0.07f; shake = 0.35f
            if (o.isPlayer) { val perfect = abs(t - o.blockFrom - 0.1f) < 0.1f; addGroove(if (perfect) 0.08f else 0.04f); say(if (perfect) "DEFESA PERFEITA" else "DEFENDEU", Color.rgb(45, 226, 255)); o.f.hp -= 1f }
            else { o.f.hp -= 1.5f; say("BLOQUEADO", Color.rgb(143, 168, 208)) }
            return
        }
        var dmg = if (a.isPlayer) (if (heavy) 11f else 6.5f) * floatArrayOf(0.62f, 0.8f, 1f)[a.grade] * (1f + min(combo, 20) * 0.015f) * (if (fever) 1.5f else 1f)
                  else if (heavy) 15f else 10f
        val canStun = !o.isPlayer && !o.stunUsed && o.f.hp - dmg <= 25f
        o.f.hp = max(if (canStun) 1f else 0f, o.f.hp - dmg)
        audio.hit(heavy); burst(tmpA, if (a.isPlayer) 1f else 0.25f, if (a.isPlayer) 0.25f else 0.9f, if (a.isPlayer) 0.85f else 1f, if (heavy) 44 else 24, if (heavy) 4.6f else 3f)
        a.f.freeze = if (heavy) 0.16f else 0.085f; o.f.freeze = a.f.freeze + 0.02f; if (heavy && a.isPlayer) slowUntil = t + 0.32f; if (a.st == St.ATTACK) { a.t0 += a.f.freeze; a.cancelAt += a.f.freeze; a.until += a.f.freeze }; shake = if (heavy) 1.3f else 0.55f; fovKick = if (heavy) -5f else -1.8f; o.f.flash = if (heavy) 0.9f else 0.55f
        if (a.isPlayer) {
            combo++; addGroove(floatArrayOf(0.02f, 0.05f, 0.09f)[a.grade])
            if (a.grade == 2) audio.perfect()
            say(arrayOf("ACERTOU", "BOM", "PERFEITO!")[a.grade], intArrayOf(Color.rgb(216, 208, 238), Color.rgb(255, 157, 245), Color.rgb(255, 210, 61))[a.grade])
        } else { combo = 0; chain = 0; groove = max(0f, groove - 0.15f); say("ATINGIDO", Color.rgb(255, 91, 109)) }
        // empurrão
        val dx = o.f.x - a.f.x; val dz = o.f.z - a.f.z; val l = max(1e-3f, hypot(dx, dz)); val push = if (heavy) 4.5f else 0.7f
        o.f.vx = dx / l * push; o.f.vz = dz / l * push
        if (o.f.hp <= 0f) { knockout(o, a, mv); return }
        if (canStun) { stun(o); return }
        if (o.st == St.STUN) return
        if (!o.isPlayer && ect != null) { ect = null; enemyNext = max(enemyNext, t + BEAT * 2.5f); say("INTERROMPEU", Color.rgb(255, 157, 245)) }
        if (!o.isPlayer && o.st == St.ATTACK && o.hitIdx == 0 && t > o.impact0 - BEAT * 1.2f && !heavy) return // armadura no aviso
        hurt(o, a, mv, heavy, h)
    }

    private fun hurt(o: Actor, a: Actor, mv: Move, heavy: Boolean, h: Hit) {
        val rel = M.angDiff(atan2(a.f.x - o.f.x, a.f.z - o.f.z), o.f.yaw)
        val side = if (abs(rel) > 2.4f) "Front" else if (h.limb.startsWith("Left")) "Right" else "Left"
        val lvl = if (h.y < 0.6f) "Low" else if (h.y < 1.2f) "Mid" else "High"
        val cands = if (heavy) listOf("KB_Hit_m_${lvl}${side}_Med", "KB_Hit_m_${lvl}Front_Med", "KB_Hit_m_MidFront_Med") else listOf("KB_Hit_p_${lvl}${side}_Weak", "KB_Hit_m_${lvl}${side}_Weak", "KB_Hit_p_${lvl}Front_Weak", "KB_Hit_p_HighFront_Weak")
        val n = cands.firstOrNull { o.f.has(it) } ?: "KB_Hit_p_HighFront_Weak"
        o.move = null; o.set(St.HURT, t); o.until = t + if (heavy) 0.8f else 0.5f
        if (!o.isPlayer) enemyNext = max(enemyNext, t + BEAT * 1.5f)
        o.f.play(n, 0.07f, speed = 1.25f, at = 0.04f)
        o.f.yaw += M.angDiff(atan2(a.f.x - o.f.x, a.f.z - o.f.z), o.f.yaw) * 0.5f
    }

    private fun stun(o: Actor) {
        o.stunUsed = true; o.move = null; o.set(St.STUN, t); o.until = t + BEAT * 8
        o.f.play("KB_Hit_m_HighFront_Stagger", 0.1f); say("ATORDOADO!", Color.rgb(255, 210, 61))
    }

    private fun knockout(o: Actor, a: Actor, mv: Move) {
        val name = when { mv.name.contains("Uppercut") -> "KB_UpperKO"; mv.mid -> "KB_MidKO"; mv.hits.firstOrNull()?.limb?.startsWith("Left") == true -> "KB_HighKO_L"; else -> "KB_HighKO_R" }
        o.move = null; o.set(St.DOWN, t); o.downFaceUp = true
        o.f.play(if (o.f.has(name)) name else "KB_MidKO", 0.08f); o.f.freeze = 0.2f; shake = 1.2f; fovKick = -4f
        if (o.isPlayer) kosE++ else kosP++
        say("K.O.!", if (o.isPlayer) Color.rgb(255, 91, 109) else Color.rgb(255, 210, 61))
        roundDownT = t + (o.f.clip?.dur ?: 1.5f) + 1.6f; downActor = o
        a.move = null; victoryDance(a, 2.8f)
    }

    fun addGroove(v: Float) {
        if (fever) return
        groove = min(1f, groove + v)
        if (groove >= 1f) { fever = true; feverUntil = t + 8f; say("FEVER!", Color.rgb(255, 210, 61)); audio.perfect() }
    }

    // =====================================================================
    // DEFESA / CONTRA-ATAQUE
    private fun defend() {
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR || P.st == St.HURT && t < P.until) return
        val e = E
        val cd = ect
        if (cd != null && !ectStruck && ectStrike - t < 0.45f && dist(P, E) < 3.2f) {
            val at = E.f.time
            // origem do par = onde o clipe espera o atacante; o robô passa a usar o deslocamento do próprio clipe
            val y = E.f.yaw; val c = cos(y); val s = sin(y)
            E.f.x -= c * E.f.stripX + s * E.f.stripZ; E.f.z -= -s * E.f.stripX + c * E.f.stripZ
            E.f.stripX = 0f; E.f.stripZ = 0f
            ect = null
            startPair(cd, at, y); say("CONTRA-ATAQUE!", Color.rgb(45, 226, 255)); addGroove(0.15f); audio.perfect(); return
        }
        val incoming = e.st == St.ATTACK && e.hitIdx == 0 && e.move != null
        val left = e.impact0 - t
        // contra-ataque: apertou muito perto do impacto
        if (incoming && left in -0.06f..0.2f && dist(P, E) < 2.6f && counters.isNotEmpty()) { startPair(counters[rnd.nextInt(counters.size)]); say("CONTRA-ATAQUE!", Color.rgb(45, 226, 255)); addGroove(0.15f); return }
        val impact = if (incoming && left in 0f..0.55f) e.impact0 else t + 0.25f
        val lead = impact - t
        val sp = M.clamp(0.3f / max(lead, 0.08f), 0.85f, 2.2f)
        P.move = null; P.set(St.BLOCK, t); P.holdBlock = false
        P.blockFrom = impact - 0.12f; P.blockTo = impact + 0.12f; P.until = max(t + 0.45f, impact + 0.25f)
        P.f.yaw = faceYaw(P, E)
        P.f.play("KB_Block_Single", 0.08f, speed = sp, at = max(0f, 0.3f - lead * sp))
    }

    // =====================================================================
    // ESQUIVA
    // deslize: clipe é parado no lugar e gira o quadril de lado, então o jogo
    // empurra o corpo na direção da corrida e compensa a rotação do quadril.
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
        if (f.time >= 1.45f) {
            val moving = hypot(input.stickX, input.stickY) > 0.3f
            f.yaw = slideYaw; P.spd = if (moving) 3.3f else 0f
            neutral(P, 0.2f)
        }
    }

    var lockMode = false
    private fun lockedOn() = lockMode && E.st != St.DOWN && dist(P, E) < 12f && !party

    private fun dodge() {
        if (P.st == St.DOWN || P.st == St.GETUP || P.st == St.PAIR || P.st == St.AIR) return
        val doubleTap = t - lastDodgeTap < 0.35f; lastDodgeTap = t
        // toque duplo logo no início do passo vira rolamento; senão espera a janela e enfileira
        if (P.st == St.DODGE && !(doubleTap && t - P.stT < 0.22f) && !canAct(P)) { if (queued.size < 2) queued.addLast(Btn.ESQUIVA to t); return }
        val m = hypot(input.stickX, input.stickY)
        // deslizar no sprint
        if (P.st == St.LOCO && P.spd > 4.2f) { startSlide(); return }
        P.move = null
        if (m < 0.35f) {
            val e = E; val incoming = (ect != null && !ectStruck && ectStrike - t in 0f..0.6f) || (e.st == St.ATTACK && e.hitIdx == 0 && e.move != null && e.impact0 - t in 0f..0.6f)
            val impact = if (ect != null && incoming) ectStrike else if (incoming) e.impact0 else t + 0.33f
            val lead = impact - t
            val sp = M.clamp(0.33f / max(lead, 0.08f), 0.85f, 2.2f)
            val n = arrayOf("DG_InPlace_Evade_Left", "DG_InPlace_Evade_Right", "DG_InPlace_Evade_Back")[rnd.nextInt(3)]
            P.set(St.DODGE, t); if (lockedOn()) P.f.yaw = faceYaw(P, E)
            P.f.play(n, 0.08f, speed = sp, at = max(0f, 0.33f - lead * sp))
            P.invulnFrom = min(t + 0.02f, impact - 0.16f); P.invulnTo = impact + 0.18f; P.until = max(t + 0.32f, impact + 0.22f)
            audio.whoosh(); return
        }
        // com direção: passo (ou rolamento/estrela/mergulho com toque duplo)
        val stickYaw = camFwd() - atan2(input.stickX, input.stickY)
        // travado: continua olhando o inimigo e escolhe o clipe pelo lado; livre: vira pra direção e vai pra frente
        val faceY = if (lockedOn()) faceYaw(P, E) else stickYaw
        val rel = M.angDiff(stickYaw, faceY)
        val dir = when { abs(rel) < 0.8f -> "Forward"; abs(rel) > 2.35f -> "Back"; rel > 0 -> "Left"; else -> "Right" }
        val n = if (doubleTap) {
            when (dir) { "Left", "Right" -> arrayOf("DG_Roll_", "DG_Cartwheel_", "DG_Dive_")[rnd.nextInt(3)]; else -> arrayOf("DG_Roll_", "DG_Cartwheel_")[rnd.nextInt(2)] } + dir
        } else arrayOf("DG_SmallStep_", "DG_EvadeStep_", "DG_BigStep_")[rnd.nextInt(3)] + dir
        val name = if (P.f.has(n)) n else "DG_SmallStep_$dir"
        // a esquiva sai na hora (pula o começo parado), rápida, e devolve o controle
        // assim que o deslocamento termina, sem esperar a recomposição do clipe
        val big = doubleTap
        val sp = if (big) 1.55f else 1.75f
        P.set(St.DODGE, t)
        P.f.yaw = faceY
        P.f.play(name, 0.06f, speed = sp, at = 0.08f, rm = true)
        val c = P.f.clip!!
        val doneFrac = if (big) 0.8f else 0.58f
        P.invulnFrom = t; P.invulnTo = t + c.dur * (if (big) 0.6f else 0.4f) / sp
        P.until = t + (c.dur * doneFrac - 0.08f) / sp
        audio.whoosh()
    }

    private fun enemyDefend(mv: Move) {
        val lead = beatCeil(t + 0.14f) - t + mv.hits[0].t * 0.2f
        if (rnd.nextFloat() < 0.5f) {
            val sp = M.clamp(0.33f / max(lead, 0.08f), 0.85f, 2.2f)
            E.set(St.DODGE, t); E.f.play(arrayOf("DG_InPlace_Evade_Left", "DG_InPlace_Evade_Right", "DG_InPlace_Evade_Back")[rnd.nextInt(3)], 0.08f, speed = sp)
            E.invulnFrom = t + 0.05f; E.invulnTo = t + 0.33f / sp + 0.2f; E.until = t + 0.75f; audio.whoosh()
        } else {
            val sp = M.clamp(0.3f / max(lead, 0.08f), 0.85f, 2f)
            E.set(St.BLOCK, t); E.f.play("KB_Block_Single", 0.09f, speed = sp); E.blockFrom = t; E.blockTo = t + 0.3f / sp + 0.25f; E.until = t + 0.6f
        }
    }

    // =====================================================================
    // PULO
    private fun jump() {
        if (P.st != St.LOCO && P.st != St.CROUCH) return
        val run = P.spd > 2.5f
        P.set(St.AIR, t)
        // pula a agachada de preparo e sai logo após aterrissar
        val n = if (run) "MAP_Jump_run_lu_ALL" else "MAP_Jump_place_ALL"
        val at = if (run) 0.03f else 0.32f; val sp = if (run) 1.3f else 1.45f
        val endAt = if (run) 1.0f else 1.45f
        P.f.play(n, 0.07f, speed = sp, at = at)
        P.until = t + (endAt - at) / sp
        if (!run) P.spd = max(P.spd, if (hypot(input.stickX, input.stickY) > 0.3f) 2.2f else 0f)
        audio.whoosh()
    }

    // =====================================================================
    // LOCOMOÇÃO DO JOGADOR
    private fun playerLoco(dt: Float) {
        val a = P; val f = a.f
        val sx = input.stickX; val sy = input.stickY; val m = min(1f, hypot(sx, sy))
        val moving = m > 0.15f
        val moveYaw = camFwd() - atan2(sx, sy)
        val crouchHeld = input.held[Btn.AGACHAR.ordinal]
        if (a.st == St.AIR) { // momento horizontal mantido durante o pulo
            f.x += sin(f.yaw) * a.spd * dt; f.z += cos(f.yaw) * a.spd * dt
            if (moving) { f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 7f); a.spd = M.lerp(a.spd, max(a.spd, 3f * m), min(1f, dt * 3f)) }
            if (t >= a.until) { if (!moving) a.spd *= 0.4f; neutral(a, 0.14f) }
            return
        }
        if (a.st == St.SLIDE) { slideTick(dt); return }
        if (a.st != St.LOCO && a.st != St.CROUCH) { a.spd = M.lerp(a.spd, 0f, min(1f, dt * 8f)); return }
        val target = if (!moving) 0f else if (crouchHeld) 1.0f else if (lockedOn() && m < 0.93f) 1.2f + 1.3f * m else if (m < 0.55f) 1.4f else if (m < 0.93f) 3.3f else 5.6f
        a.spd += (target - a.spd) * min(1f, dt * (if (target > a.spd) 11f else 14f))
        val dE = dist(P, E)
        val lock = lockedOn() && m < 0.93f
        if (moving) {
            f.x += sin(moveYaw) * a.spd * dt; f.z += cos(moveYaw) * a.spd * dt
        }
        var strafeClip: String? = null
        if (lock) {
            var wantYaw = faceYaw(P, E)
            if (moving && a.spd > 0.25f) {
                val rel = M.angDiff(moveYaw, wantYaw); val q = PI.toFloat() / 4
                val (clip, off) = when {
                    abs(rel) < 0.4f -> "KB_WalkFwd1" to 0f
                    abs(rel) > 2.6f -> "KB_WalkBwd" to PI.toFloat()
                    rel > 0 && rel < 1.9f -> "KB_WalkLeft45" to q
                    rel < 0 && rel > -1.9f -> "KB_WalkRight45" to -q
                    else -> "KB_WalkBwd" to PI.toFloat()
                }
                strafeClip = clip; wantYaw = moveYaw - off
            }
            f.yaw += M.angDiff(wantYaw, f.yaw) * min(1f, dt * 12f)
        } else if (moving) f.yaw += M.angDiff(moveYaw, f.yaw) * min(1f, dt * 16f)
        // escolha do clipe
        val want: String; var spScale = 1f
        if (crouchHeld) {
            a.st = St.CROUCH
            want = if (a.spd > 0.3f) (if (lock) "KB_crouch_WalkFwd" else "MAP_Crouch_WalkFwdLoop") else (if (lock) "KB_crouch_Idle" else "MAP_Crouch_Idle")
            spScale = if (a.spd > 0.3f) M.clamp(a.spd / 1.0f, 0.6f, 1.3f) else 1f
            if (lock && a.spd > 0.3f) {
                val rel = M.angDiff(moveYaw, f.yaw)
                if (abs(rel) > 2.3f) { swapLoco(a, "KB_crouch_WalkBwd", spScale); return }
            }
        } else {
            a.st = St.LOCO
            if (a.spd < 0.25f) { want = if (lock || E.st == St.STUN) idleName(a) else if (dE < 9f) idleName(a) else "MAP_Idle" }
            else if (lock && strafeClip != null) { want = strafeClip; spScale = M.clamp(a.spd / 1.15f, 0.7f, 2.0f) } else if (a.spd < 2.2f) { want = "MAP_Walk"; spScale = M.clamp(a.spd / 1.45f, 0.6f, 1.4f) }
            else if (a.spd < 4.4f) { want = "MAP_Run"; spScale = M.clamp(a.spd / 3.15f, 0.7f, 1.3f) }
            else { want = "MAP_SprintFwdLoop"; spScale = M.clamp(a.spd / 5.6f, 0.8f, 1.3f) }
        }
        swapLoco(a, want, spScale)
    }

    private fun swapLoco(a: Actor, want: String, sp: Float) {
        if (a.locoClip != want || a.f.name != want) { a.locoClip = want; a.f.play(want, 0.22f, loop = true, speed = sp) } else a.f.speed = sp
    }

    // =====================================================================
    // IA DO INIMIGO
    private val ENEMY = arrayOf("KB_m_Jab_R", "KB_m_Hook_L", "KB_m_Overhand_R", "KB_p_Jab_L_1", "KB_m_MidKick_R", "KB_m_Uppercut_R", "KB_p_Hook_R")
    // ---- ataque contra-atacável: o robô usa o início do próprio clipe do contra-ataque.
    // Prepara devagar (aviso), golpeia no tempo; se você apertar DEFESA no aviso,
    // a animação em par continua do quadro exato em que ele está.
    private var ect: PairDef? = null; private var ectStrike = 0f; private var ectTeleEnd = 0f; private var ectStruck = false
    private val CT_WIND = 0.15f; private val CT_APEX = 0.28f
    private fun startCounterable(strikeAt: Float): Boolean {
        val ok = counters.filter { E.f.has(it.e) && P.f.has(it.p) }
        if (ok.isEmpty()) return false
        val d = ok[rnd.nextInt(ok.size)]
        val lead = max(0.45f, strikeAt - t)
        ect = d; ectStrike = t + lead; ectTeleEnd = ectStrike - (CT_APEX - CT_WIND); ectStruck = false
        E.move = null; E.set(St.ATTACK, t); E.hitIdx = 0; E.impact0 = ectStrike
        E.f.yaw = faceYaw(P, E)
        E.f.play(d.e, 0.18f, speed = CT_WIND / (ectTeleEnd - t), pair = true); E.f.stripRoot()
        audio.whoosh()
        return true
    }
    private fun counterableTick(dt: Float) {
        val d = ect ?: return
        if (E.st != St.ATTACK) { ect = null; return }
        val f = E.f
        if (!ectStruck) {
            // se aproxima até a distância do par e mira no jogador (clipe do par olha para −Z: yaw = jogador→robô)
            f.yaw += M.angDiff(faceYaw(P, E), f.yaw) * min(1f, dt * 10f)
            val dE = dist(E, P); val want = 1.45f
            val mv = M.clamp(dE - want, -3f * dt, 4.5f * dt)
            val dx = P.f.x - f.x; val dz = P.f.z - f.z; val l = max(1e-3f, hypot(dx, dz))
            f.x += dx / l * mv; f.z += dz / l * mv
            if (t >= ectTeleEnd && f.speed < 1f) f.speed = 1f
            if (t >= ectStrike) { ectStruck = true; enemyStrike(d) }
        } else if (t >= ectStrike + 0.14f) {
            ect = null
            f.playAligned(idleName(E), 0.3f, loop = true); E.st = St.LOCO; E.stT = t; E.locoClip = idleName(E); E.move = null
        }
    }
    private fun enemyStrike(d: PairDef) {
        if (P.st == St.PAIR || P.st == St.DOWN) return
        if (dist(E, P) > 2.1f) return
        E.f.pose(); E.f.bone("RightHand", tmpA)
        if (t in P.invulnFrom..P.invulnTo) { audio.whoosh(); addGroove(0.12f); say("ESQUIVOU", Color.rgb(140, 255, 210)); slowUntil = t + 0.25f; return }
        if (t in P.blockFrom..P.blockTo || (P.st == St.BLOCK && P.holdBlock)) {
            audio.block(); burst(tmpA, 0.3f, 0.85f, 1f, 18, 2.6f); P.f.freeze = 0.08f; E.f.freeze = 0.08f; shake = 0.4f
            addGroove(0.04f); say("DEFENDEU", Color.rgb(45, 226, 255)); return
        }
        P.f.hp = max(0f, P.f.hp - 10f); combo = 0; chain = 0; groove = max(0f, groove - 0.15f)
        audio.hit(false); burst(tmpA, 0.25f, 0.9f, 1f, 26, 3f); P.f.freeze = 0.09f; E.f.freeze = 0.09f; shake = 0.7f; P.f.flash = 0.5f
        say("ATINGIDO", Color.rgb(255, 91, 109))
        val dx = P.f.x - E.f.x; val dz = P.f.z - E.f.z; val l = max(1e-3f, hypot(dx, dz)); P.f.vx = dx / l * 1.4f; P.f.vz = dz / l * 1.4f
        if (P.f.hp <= 0f) { ect = null; E.st = St.LOCO; E.f.play(idleName(E), 0.2f, loop = true); val km = moves[ENEMY[0]] ?: return; knockout(P, E, km); return }
        P.move = null; P.set(St.HURT, t); P.until = t + 0.45f
        P.f.yaw = faceYaw(P, E)
        P.f.play(if (P.f.has("KB_Hit_m_HighFront_Med")) "KB_Hit_m_HighFront_Med" else "KB_Hit_p_HighFront_Weak", 0.07f, speed = 1.2f, at = 0.04f)
    }

    private fun enemyAI(dt: Float) {
        val a = E; val f = a.f
        if (ect != null) { counterableTick(dt); return }
        if (a.st == St.DOWN || a.st == St.GETUP || a.st == St.PAIR || a.st == St.DANCE) return
        val dE = dist(E, P)
        val face = faceYaw(E, P)
        if (a.st == St.LOCO) {
            f.yaw += M.angDiff(face, f.yaw) * min(1f, dt * 8f)
            val far = 1.55f
            var want = idleName(a); var v = 0f
            if (dE > far + 0.25f) { want = if (dE > 3.5f) "MAP_Run" else "KB_WalkFwd1"; v = if (dE > 3.5f) 3.2f else 1.3f }
            else if (dE < 1.0f) { want = "KB_WalkBwd"; v = -1.1f }
            a.spd += (v - a.spd) * min(1f, dt * 5f)
            f.x += sin(face) * a.spd * dt; f.z += cos(face) * a.spd * dt
            swapLoco(a, want, if (v == 0f) 1f else M.clamp(abs(a.spd) / (if (dE > 3.5f) 3.15f else 1.1f), 0.6f, 1.3f))
            // ataca nas batidas, avisando 2 batidas antes
            if (P.st != St.DOWN && P.st != St.PAIR && t >= enemyNext && dE < 3.2f) {
                val b = (t + offset) / BEAT
                val impact = (ceil(b + 1.4f) * BEAT) - offset
                if (!startCounterable(impact)) { val mv = pickFrom(ENEMY, a) ?: return; startAttack(a, P, mv, 1, 1f, impactAt = impact) }
                enemyNext = impact + BEAT * (if (a.f.hp < 45f) 3f else 4f) + rnd.nextInt(4) * BEAT
            }
        }
    }

    // =====================================================================
    private fun actorTick(a: Actor, dt: Float) {
        val o = if (a === P) E else P
        // empurrões
        a.f.x += a.f.vx * dt; a.f.z += a.f.vz * dt; val k = exp(-dt * 6f); a.f.vx *= k; a.f.vz *= k
        when (a.st) {
            St.ATTACK -> attackTick(a, o, dt)
            St.HURT, St.BLOCK -> if (t >= a.until && !a.holdBlock) neutral(a)
            St.DODGE -> if (t >= a.until || a.f.done) { if (a.f.rm) { a.f.rm = false }; if (a.isPlayer) a.spd = if (hypot(input.stickX, input.stickY) > 0.3f) 3.3f else 0f; neutral(a, 0.16f) }
            St.STUN -> { if (t >= a.until) { a.stunUsed = true; neutral(a) } }
            St.DANCE -> if (t >= a.until && !party) { a.f.playAligned(idleName(a), 0.35f, loop = true); a.st = St.LOCO; a.locoClip = idleName(a) }
            St.GETUP -> if (a.f.done || t >= a.until) { a.f.hp = 100f; neutral(a, 0.3f) }
            else -> {}
        }
        // limite da arena
        val r = hypot(a.f.x, a.f.z); if (r > 11.5f) { a.f.x *= 11.5f / r; a.f.z *= 11.5f / r }
    }

    private fun separate() {
        if (P.st == St.PAIR || E.st == St.PAIR || P.st == St.DOWN || E.st == St.DOWN) return
        val dx = E.f.x - P.f.x; val dz = E.f.z - P.f.z; val d = max(1e-3f, hypot(dx, dz))
        if (d < 0.62f) { val m = (0.62f - d) / 2; P.f.x -= dx / d * m; P.f.z -= dz / d * m; E.f.x += dx / d * m; E.f.z += dz / d * m }
    }

    // =====================================================================
    // FINALIZAÇÕES E CONTRA-ATAQUES (pares)
    private fun startPair(def: PairDef, at: Float = 0f, yaw: Float = Float.NaN) {
        if (!P.f.has(def.p) || !E.f.has(def.e)) return
        pair = def; pairT = t; pairK = 0
        while (pairK < def.imp.size && def.imp[pairK] <= at) pairK++
        pairYaw = if (yaw.isNaN()) faceYaw(P, E) else yaw; pairOX = P.f.x; pairOZ = P.f.z
        pairOrig[0] = P.f.x; pairOrig[1] = P.f.z; pairOrig[2] = P.f.yaw; pairOrig[3] = E.f.x; pairOrig[4] = E.f.z; pairOrig[5] = E.f.yaw
        for (a in arrayOf(P, E)) { a.move = null; a.set(St.PAIR, t); a.f.vx = 0f; a.f.vz = 0f; a.invulnTo = -1f; a.blockTo = -1f; a.holdBlock = false }
        P.f.play(def.p, if (at > 0f) 0.12f else 0.3f, pair = true, at = at)
        if (E.f.name == def.e) E.f.speed = 1f else E.f.play(def.e, 0.3f, pair = true, at = at)
        if (def.finisher) { E.f.hp = min(E.f.hp, 18f); hud.say(def.name, Color.rgb(255, 210, 61)) }
        queued.clear()
    }

    private fun updatePair(dt: Float) {
        val d = pair ?: return
        val k = 1f - M.smooth((t - pairT) / 0.3f)
        P.f.x = pairOX + (pairOrig[0] - pairOX) * k; P.f.z = pairOZ + (pairOrig[1] - pairOZ) * k; P.f.yaw = pairYaw + M.angDiff(pairOrig[2], pairYaw) * k
        E.f.x = pairOX + (pairOrig[3] - pairOX) * k; E.f.z = pairOZ + (pairOrig[4] - pairOZ) * k; E.f.yaw = pairYaw + M.angDiff(pairOrig[5], pairYaw) * k
        val last = d.imp.last()
        val tc = P.f.time
        slowUntil = if (tc > last - 0.08f && tc < last + 0.5f) t + 0.05f else slowUntil
        if (P.f.done) endPair()
    }

    private fun pairImpacts() {
        val d = pair ?: return
        val tc = P.f.time
        while (pairK < d.imp.size && tc >= d.imp[pairK]) {
            val last = pairK == d.imp.size - 1
            E.f.bone("Spine1", tmpA)
            audio.hit(last); burst(tmpA, if (pairK % 2 == 1) 0.25f else 1f, if (pairK % 2 == 1) 0.9f else 0.25f, if (pairK % 2 == 1) 1f else 0.85f, if (last) 80 else 30, if (last) 5.5f else 3.2f)
            E.f.flash = if (last) 0.45f else 0.3f; shake = if (last) 1.4f else 0.6f; combo++
            if (d.finisher) E.f.hp = if (last) 0f else max(1f, E.f.hp * (1f - 1f / (d.imp.size - pairK)))
            else E.f.hp = max(1f, E.f.hp - 9f)
            if (last && d.finisher) { kosP++; say("FINALIZADO!", Color.rgb(255, 210, 61)) }
            pairK++
        }
    }

    private fun endPair() {
        val d = pair ?: return
        pair = null
        P.f.reanchor(); E.f.reanchor()
        E.f.pose()
        E.f.bone("Hips", tmpA)
        val lying = tmpA[1] - E.f.y < 0.5f
        if (d.finisher || lying) {
            E.set(St.DOWN, t); E.move = null
            E.f.bone("LeftUpLeg", tmpA); E.f.bone("RightUpLeg", tmpB)
            E.downFaceUp = true
            roundDownT = t + (if (d.finisher) 1.4f else 0.6f); downActor = E
            if (d.finisher) victoryDance(P, 3.2f) else { P.f.playAligned(idleName(P), 0.4f, loop = true); P.st = St.LOCO; P.locoClip = idleName(P) }
        } else {
            P.f.playAligned(idleName(P), 0.4f, loop = true); P.st = St.LOCO; P.locoClip = idleName(P)
            E.f.playAligned(idleName(E), 0.4f, loop = true); E.st = St.LOCO; E.locoClip = idleName(E)
            enemyNext = t + BEAT * 3
        }
    }

    // =====================================================================
    private val DANCES = arrayOf("DN_high_rhythm_dance_01", "DN_high_rhythm_dance_02", "DN_high_rhythm_dance_03", "DN_high_rhythm_dance_04", "DN_mid_rhythm_dance_01", "DN_mid_rhythm_dance_02", "DN_mid_rhythm_dance_03", "DN_moonwalk_dance_01", "DN_slow_rhythm_dance_01", "DN_slow_rhythm_dance_02")
    private fun victoryDance(a: Actor, dur: Float) {
        val other = if (a === P) E else P
        var n = DANCES[rnd.nextInt(DANCES.size)]
        if (other.st == St.DANCE) repeat(6) { if (n == other.f.name) n = DANCES[rnd.nextInt(DANCES.size)] }
        a.move = null; a.set(St.DANCE, t); a.until = if (dur > 0) t + dur else Float.MAX_VALUE
        a.f.playAligned(n, 0.35f, loop = dur <= 0)
    }

    fun startParty() {
        if (pair != null || P.st == St.DOWN || E.st == St.DOWN) return
        party = true; victoryDance(P, 0f); victoryDance(E, 0f); say("DANCE!", Color.rgb(255, 61, 240))
    }
    fun stopParty() {
        party = false
        for (a in arrayOf(P, E)) if (a.st == St.DANCE) { a.f.playAligned(idleName(a), 0.35f, loop = true); a.st = St.LOCO; a.locoClip = idleName(a) }
        enemyNext = t + BEAT * 4; say("LUTE!", Color.WHITE)
    }

    private fun rounds() {
        val o = downActor ?: return
        if (o.st == St.DOWN && t >= roundDownT) {
            o.f.pose()
            // barriga para cima ou para baixo: normal do tronco
            val l = FloatArray(3); val r = FloatArray(3); val n = FloatArray(3); val h = FloatArray(3)
            o.f.bone("LeftUpLeg", l); o.f.bone("RightUpLeg", r); o.f.bone("Neck", n); o.f.bone("Hips", h)
            val faceUp = ((l[2] - r[2]) * (n[0] - h[0]) - (l[0] - r[0]) * (n[2] - h[2])) > 0
            o.set(St.GETUP, t)
            o.f.playAligned(if (faceUp) "KB_GetUpBack" else "KB_GetUpFace", 0.3f, lying = true, speed = 1.1f)
            o.until = t + (o.f.clip?.dur ?: 1.6f) / 1.1f
            say(if (o.isPlayer) "LEVANTA!" else "DE NOVO!", Color.rgb(45, 226, 255))
            downActor = null
            o.stunUsed = false
            if (!o.isPlayer) enemyNext = t + BEAT * 6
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
    // CÂMERA estilo Dead as Disco: sempre atrás do jogador, segue rápido,
    // mantém o inimigo à frente (zona morta de ±35°), arrastar gira livremente.
    private fun camera(dt: Float) {
        if (input.camDX != 0f || input.camDY != 0f) lastDrag = t
        camYaw -= input.camDX * 0.005f; input.camDX = 0f
        camPitch = M.clamp(camPitch + input.camDY * 0.003f, 0.05f, 0.9f); input.camDY = 0f
        val dE = dist(P, E)
        val fight = lockedOn() || pair != null
        val dragging = t - lastDrag < 1.5f
        val k = 0.35f
        val tx = if (fight) P.f.x + (E.f.x - P.f.x) * k else P.f.x
        val tz = if (fight) P.f.z + (E.f.z - P.f.z) * k else P.f.z
        val follow = if (camSnap) 1f else min(1f, dt * 10f); camSnap = false
        piv[0] += (tx - piv[0]) * follow; piv[2] += (tz - piv[2]) * follow
        piv[1] += ((if (pair != null) 1.0f else 1.15f) - piv[1]) * follow
        if (fight && !dragging) {
            val want = faceYaw(P, E) + PI.toFloat()
            val err = M.angDiff(want, camYaw); val dz = 0.6f
            if (abs(err) > dz) camYaw += (err - sign(err) * dz) * min(1f, dt * 8f)
            camYaw += M.angDiff(want, camYaw) * min(1f, dt * 1.2f)
        } else if (!fight && !dragging) {
            val m = min(1f, hypot(input.stickX, input.stickY))
            if (m > 0.2f && P.st == St.LOCO) camYaw += M.angDiff(P.f.yaw + PI.toFloat(), camYaw) * min(1f, dt * 2.2f * m)
        }
        if (!dragging) camPitch += (0.22f - camPitch) * min(1f, dt * 1.5f)
        val wantD = if (fight) M.clamp(4.2f + dE * 0.25f, 4.6f, 6.2f) else 4.2f
        camDist += (wantD - camDist) * min(1f, dt * 4f)
        fovKick *= (1f - min(1f, dt * 6f))
        fov = 52f + fovKick
        val cp = cos(camPitch); val j = shake * 0.045f
        cam[3] = piv[0]; cam[4] = piv[1]; cam[5] = piv[2]
        cam[0] = piv[0] + sin(camYaw) * cp * camDist + sin(t * 91f) * j
        cam[1] = piv[1] + sin(camPitch) * camDist + cos(t * 113f) * j
        cam[2] = piv[2] + cos(camYaw) * cp * camDist
    }

}
