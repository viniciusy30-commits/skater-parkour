package com.skaterparkour.app

import kotlin.math.*

/**
 * Personagem animado no mundo.
 * - pos/yaw: onde o personagem está e para onde olha (yaw = atan2(dx, dz)).
 * - rm (root motion): o deslocamento do quadril no clipe vira deslocamento real do personagem.
 * - pair: animação em par (finalização/contra-ataque): o clipe já traz a posição relativa; o personagem fica ancorado.
 */
class Fighter(val skel: Skel, val isPlayer: Boolean) {
    val md = skel.md
    var x = 0f; var y = 0f; var z = 0f; var yaw = 0f
    var vx = 0f; var vz = 0f; var vy = 0f
    var hp = 100f
    var flash = 0f
    var freeze = 0f

    var clip: Clip? = null; private set
    var time = 0f
    var speed = 1f
    var loop = false
    var rm = false
    var pair = false
    /** desconta o deslocamento do quadril do clipe em par (usado quando o clipe de par roda solto) */
    var stripX = 0f; var stripZ = 0f
    /** trava o deslocamento horizontal do quadril (quem move o personagem é o jogo) */
    var lockXZ = false
    /** trilha do clipe atual quando a pose é "no lugar" (o jogo move o personagem) */
    var track: MTrack? = null; private set
    /** quanto o root da animação girou neste quadro */
    var rootTurn = 0f; private set
    private val trA = FloatArray(4); private val trB = FloatArray(4)
    // cabeça/tronco seguindo a câmera
    var aim: AimSet? = null; var aimX = 0f; var aimY = 0f; var aimW = 0f; var aimCrouch = 0f
    private val aimed = Pose(skel.n)
    // inclinação nas curvas
    var lean: LeanSet? = null; val leanW = FloatArray(7); var leanSprint = false
    /** soma a inclinação e o olhar sobre a pose animada */
    fun layers(src: Pose): Pose {
        val a = aim; val l = lean
        val looking = a != null && a.ready && aimW > 0.001f
        val leaning = l != null && leanW.any { it > 0.001f }
        if (!looking && !leaning) return src
        aimed.copyFrom(src)
        if (leaning) l!!.apply(aimed, leanW, leanSprint)
        if (looking) a!!.apply(aimed, aimX, aimY, aimW, aimCrouch)
        return aimed
    }
    private var fade = 1f
    private var fadeDur = 0.15f
    private val cur = Pose(skel.n)
    private val from = Pose(skel.n)
    val out = Pose(skel.n)
    private var hasPose = false
    private val hp0 = FloatArray(3); private val hp1 = FloatArray(3)
    private val restHips = floatArrayOf(md.restT[skel.hips * 3], md.restT[skel.hips * 3 + 1], md.restT[skel.hips * 3 + 2])
    val model = FloatArray(16)
    private val hipsK = skel.anims.rnodes.indexOf(skel.hips)

    val done: Boolean get() { val c = clip ?: return true; return !loop && time >= c.dur - 1e-4f }
    val name: String get() = clip?.name ?: ""
    val remaining: Float get() { val c = clip ?: return 0f; return (c.dur - time) / max(0.01f, speed) }

    fun has(n: String) = skel.anims[n] != null

    fun play(n: String, fade: Float = 0.15f, loop: Boolean = false, speed: Float = 1f, at: Float = 0f, rm: Boolean = false, pair: Boolean = false) {
        val c = skel.anims[n] ?: return
        if (hasPose) { from.copyFrom(out); this.fade = 0f } else this.fade = 1f
        fadeDur = max(0.001f, fade)
        clip = c; time = at; stripX = 0f; stripZ = 0f; this.speed = speed; this.loop = loop; this.rm = rm; this.pair = pair; lockXZ = false; track = null; rootTurn = 0f
        if (rm) skel.hipsAt(c, time, loop, hp0)
    }

    /** toca um clipe "no lugar": o deslocamento e o giro do root saem da pose e ficam disponíveis para o jogo */
    fun playInPlace(n: String, t: MTrack?, fade: Float = 0.2f, loop: Boolean = false, speed: Float = 1f, at: Float = 0f) {
        if (skel.anims[n] == null) return
        play(n, fade, loop, speed, at); track = t
    }

    /** Troca de clipe mantendo posição e direção do corpo contínuas (usado depois de pares, danças e quedas). */
    fun stripRoot() { val c = clip ?: return; skel.hipsAt(c, 0f, false, hp1); stripX = hp1[0]; stripZ = hp1[2] }

    fun playAligned(n: String, fade: Float = 0.3f, loop: Boolean = false, lying: Boolean = false, speed: Float = 1f) {
        val c = skel.anims[n] ?: return
        // direção e posição do quadril no mundo agora
        skel.fk(out)
        val hNow = skel.heading(lying)
        val curHeading = yaw + hNow
        val wx = x + cos(yaw) * out.hips[0] + sin(yaw) * out.hips[2]
        val wz = z - sin(yaw) * out.hips[0] + cos(yaw) * out.hips[2]
        // 1º quadro do próximo clipe
        val tmp = Pose(skel.n); skel.sample(c, 0f, false, tmp); skel.fk(tmp)
        val hNext = skel.heading(lying)
        val newYaw = curHeading - hNext
        val nx = tmp.hips[0]; val nz = tmp.hips[2]
        x = wx - (cos(newYaw) * nx + sin(newYaw) * nz)
        z = wz - (-sin(newYaw) * nx + cos(newYaw) * nz)
        // re-expressa a pose atual no novo referencial (para a transição não "pular")
        val dy = newYaw - yaw
        if (hipsK >= 0) M.preRotY(-dy, out.r, hipsK * 4)
        val rx = wx - x; val rz = wz - z
        out.hips[0] = cos(newYaw) * rx - sin(newYaw) * rz
        out.hips[2] = sin(newYaw) * rx + cos(newYaw) * rz
        yaw = newYaw
        skel.fk(out)
        play(n, fade, loop, speed)
    }

    /** Fim de um par: transfere o deslocamento do quadril para a posição do personagem. */
    fun reanchor() {
        val ox = out.hips[0] - restHips[0]; val oz = out.hips[2] - restHips[2]
        x += cos(yaw) * ox + sin(yaw) * oz
        z += -sin(yaw) * ox + cos(yaw) * oz
        out.hips[0] -= ox; out.hips[2] -= oz
        pair = false
    }

    fun update(dt0: Float) {
        val c = clip ?: return
        var dt = dt0
        if (freeze > 0f) { freeze -= dt; dt *= 0.06f }
        val prevT = time
        time += dt * speed
        if (!loop && time > c.dur) time = c.dur
        fade = min(1f, fade + dt / fadeDur)
        flash = max(0f, flash - dt0 * 5f)
        // root motion
        if (rm) {
            skel.hipsAt(c, time, loop, hp1)
            var dx = hp1[0] - hp0[0]; var dz = hp1[2] - hp0[2]
            if (loop && time % c.dur < prevT % c.dur) { dx = 0f; dz = 0f }
            x += cos(yaw) * dx + sin(yaw) * dz
            z += -sin(yaw) * dx + cos(yaw) * dz
            hp0[0] = hp1[0]; hp0[1] = hp1[1]; hp0[2] = hp1[2]
        }
        skel.sample(c, time, loop, cur)
        if (rm || lockXZ) { cur.hips[0] = c.hips[0]; cur.hips[2] = c.hips[2] }
        cur.hips[0] -= stripX; cur.hips[2] -= stripZ
        val tr = track
        if (tr != null) {
            tr.at(prevT, trA); tr.at(time, trB); rootTurn = trB[3] - trA[3]
            if (!tr.loop) {
                tr.at(if (loop) time % c.dur else time, trB)
                val ca = cos(trB[3]); val sa = sin(trB[3])
                val dx = cur.hips[0] - trB[0]; val dz = cur.hips[2] - trB[2]
                cur.hips[0] = ca * dx - sa * dz; cur.hips[2] = sa * dx + ca * dz; cur.hips[1] -= trB[1]
                if (hipsK >= 0) M.preRotY(-trB[3], cur.r, hipsK * 4)
            }
        }
        if (fade < 1f) skel.blend(from, cur, M.smooth(fade), out) else out.copyFrom(cur)
        hasPose = true
    }

    fun pose() {
        skel.fk(layers(out))
        skel.skin()
        val c = cos(yaw); val s = sin(yaw)
        model[0] = c; model[1] = 0f; model[2] = -s; model[3] = 0f
        model[4] = 0f; model[5] = 1f; model[6] = 0f; model[7] = 0f
        model[8] = s; model[9] = 0f; model[10] = c; model[11] = 0f
        model[12] = x; model[13] = y; model[14] = z; model[15] = 1f
    }

    private val lp = FloatArray(3)
    /** posição de um osso no mundo (chamar depois de pose()) */
    fun bone(name: String, o: FloatArray): FloatArray {
        val nd = md.node(name); if (nd < 0) { o[0] = x; o[1] = y; o[2] = z; return o }
        skel.local(nd, lp)
        o[0] = model[0] * lp[0] + model[8] * lp[2] + model[12]
        o[1] = lp[1] + model[13]
        o[2] = model[2] * lp[0] + model[10] * lp[2] + model[14]
        return o
    }
}
