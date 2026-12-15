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
    /** inclinação do corpo para a frente (rad, + = cabeça para baixo) em torno do quadril, usada ao nadar na diagonal */
    var swTilt = 0f; var swTiltPy = 0.95f
    var vx = 0f; var vz = 0f; var vy = 0f
    var hp = 100f
    var flash = 0f
    var freeze = 0f
    /** pose congelada (teletransporte): não avança a animação */
    var hold = false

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
    /** ainda no meio de uma troca de clipe */
    val fading: Boolean get() = fade < 0.999f
    private var fadeDur = 0.15f
    private val cur = Pose(skel.n)
    private val from = Pose(skel.n)
    val out = Pose(skel.n)
    private var hasPose = false
    /** a próxima troca mantém o clipe antigo andando durante a mistura (em vez de congelar a última pose) */
    var liveNext = false
    private var old: Clip? = null; private var oldT = 0f; private var oldSpeed = 1f; private var oldTrack: MTrack? = null; private var oldLoop = false
    /** peso para segurar uma perna na pose de outro clipe (ex.: a perna que fica pendurada no salto para a beirada) */
    var legW = 0f; var legClip = ""; var legSide = "Left"
    private val legPose = Pose(skel.n)
    private val mixPose = Pose(skel.n); private val base = Pose(skel.n); private var mixT = 0f
    private val hp0 = FloatArray(3); private val hp1 = FloatArray(3)
    private val restHips = floatArrayOf(md.restT[skel.hips * 3], md.restT[skel.hips * 3 + 1], md.restT[skel.hips * 3 + 2])
    val model = FloatArray(16)
    /** pose por código aplicada por cima da animação (ex.: sentado à mesa) */
    var ajuste: ((Skel) -> Unit)? = null
    private val hipsK = skel.anims.rnodes.indexOf(skel.hips)

    val done: Boolean get() { val c = clip ?: return true; return !loop && time >= c.dur - 1e-4f }
    val name: String get() = clip?.name ?: ""
    val remaining: Float get() { val c = clip ?: return 0f; return (c.dur - time) / max(0.01f, speed) }

    fun has(n: String) = skel.anims[n] != null

    fun play(n: String, fade: Float = 0.15f, loop: Boolean = false, speed: Float = 1f, at: Float = 0f, rm: Boolean = false, pair: Boolean = false) {
        val c = skel.anims[n] ?: return
        if (hasPose) { from.copyFrom(out); this.fade = 0f } else this.fade = 1f
        old = if (liveNext && hasPose) clip else null; oldT = time; oldSpeed = this.speed; oldTrack = track; oldLoop = this.loop; liveNext = false
        fadeDur = max(0.001f, fade)
        mix = null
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
        if (hold && hasPose) { flash = max(0f, flash - dt0 * 5f); return }
        if (freeze > 0f) { freeze -= dt; dt *= 0.06f }
        val prevT = time
        time += dt * speed
        if (!loop && time > c.dur) time = c.dur
        fade = min(1f, fade + dt / fadeDur)
        flash = max(0f, flash - dt0 * 5f)
        if (tilt != 0f && !tiltHeld) { tilt *= exp(-dt * 6.5f); if (abs(tilt) < 0.01f) tilt = 0f }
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
        val mc = mix?.let { skel.anims[it] }
        if (mc != null && mixW > 0.001f) {
            skel.sample(mc, mixT, true, mixPose); mixT += dt0
            base.copyFrom(cur); skel.blend(base, mixPose, min(1f, mixW), cur)
        }
        val o = old
        if (o != null && fade < 1f) {
            oldT = if (oldLoop) oldT + dt * oldSpeed else min(o.dur, oldT + dt * oldSpeed)
            skel.sample(o, oldT, oldLoop, from)
            val ot = oldTrack
            if (ot != null && !ot.loop) {
                ot.at(oldT, trB)
                val ca = cos(trB[3]); val sa = sin(trB[3])
                val dx = from.hips[0] - trB[0]; val dz = from.hips[2] - trB[2]
                from.hips[0] = ca * dx - sa * dz; from.hips[2] = sa * dx + ca * dz; from.hips[1] -= trB[1]
                if (hipsK >= 0) M.preRotY(-trB[3], from.r, hipsK * 4)
            }
        } else old = null
        if (fade < 1f) skel.blend(from, cur, M.smooth(fade), out) else out.copyFrom(cur)
        val lc = if (legW > 0.001f) skel.anims[legClip] else null
        if (lc != null) {
            skel.sample(lc, 0f, true, legPose)
            for (part in LEG) { val k = skel.anims.rnodes.indexOf(md.node(legSide + part)); if (k >= 0) M.nlerp(out.r, k * 4, legPose.r, k * 4, min(1f, legW), out.r, k * 4) }
        }
        hasPose = true
    }
    private val LEG = arrayOf("UpLeg", "Leg", "Foot", "ToeBase")

    /** mãos presas numa barra atravessada no eixo X do mundo: peso (0..1), altura e z dela */
    var gripW = 0f; var gripY = 0f; var gripZ = 0f
    private val GRIP_R = 0.045f
    /** beirada: mãos apoiadas em cima da quina, dedos esticados para dentro (gripIn = sentido em Z) */
    var gripFlat = false; var gripIn = 1f; var gripRest = 0f
    /** só esta mão se apoia ("Left"/"Right"); null = as duas */
    var gripOne: String? = null
    /** beirada em qualquer face: plano da quina dado pela normal (gripNX, gripNZ) e [gripE]; vale no lugar de [gripZ] */
    var gripFace = false; var gripNX = 0f; var gripNZ = 1f; var gripE = 0f
    /** mãos apoiadas em pontos fixos do mundo (esquerda x,y,z; direita x,y,z), com peso [handW]: usado nas quinas */
    var handW = 0f; val handAt = FloatArray(6)
    /** obstáculo que a mão de [gripOne] não atravessa: altura do topo e faixa em Z (clearZ1 <= clearZ0 = desligado) */
    var clearY = 0f; var clearZ0 = 0f; var clearZ1 = 0f
    /** segundo clipe misturado por cima do atual (ex.: parado na barra x balançando); some ao trocar de clipe */
    var mix: String? = null; var mixW = 0f
    /** pé apoiado num ponto fixo do mundo (a pisada na parede que empurra o corpo para cima) */
    var footW = 0f; var footX = 0f; var footY = 0f; var footZ = 0f; var footSide = "Right"
    /** segundo pé apoiado na parede (subida de duas pisadas) */
    var foot2W = 0f; var foot2X = 0f; var foot2Y = 0f; var foot2Z = 0f; var foot2Side = "Left"
    /** escorregando na escada: mãos e pés abraçam as laterais por fora (peso, x do centro, z do centro, meia distância) */
    var railW = 0f; var railX = 0f; var railZ = 0f; var railHalf = 0.22f
    private fun rails() {
        val c = cos(yaw); val s = sin(yaw)
        val cx = c * (railX - x) - s * (railZ - z); val cz = s * (railX - x) + c * (railZ - z)   // eixo da escada no espaço do personagem
        val w = railW; val arc = sin(w * PI.toFloat())   // no meio da troca contorna a lateral por trás
        skel.local(md.node("LeftFoot"), q0); val footH = q0[1]
        for (side in SIDES) {
            val k = if (side == "Left") 1f else -1f
            // pé: encostado do lado de fora, na mesma altura do outro, apontando para a frente
            val foot = md.node(side + "Foot"); val toe = md.node(side + "ToeBase")
            skel.local(foot, p0)
            val fx = cx + k * (railHalf + 0.07f)
            skel.reach(md.node(side + "UpLeg"), md.node(side + "Leg"), foot,
                p0[0] + (fx - p0[0]) * w, p0[1] + (footH - p0[1]) * w, p0[2] + (cz - 0.105f - p0[2]) * w - 0.12f * arc, 1f)
            skel.local(foot, p0); skel.local(toe, p1)
            val turn = atan2(-k * 0.1f, 1f) - atan2(p1[0] - p0[0], p1[2] - p0[2])
            skel.rotate(foot, p0, 0f, 1f, 0f, atan2(sin(turn), cos(turn)) * w)
            // mão: palma na face de fora, dedos dando a volta por trás da lateral
            val hand = md.node(side + "HandMiddle1")
            skel.local(hand, p0)
            val hx = cx + k * (railHalf + 0.043f)
            skel.reach(md.node(side + "Arm"), md.node(side + "ForeArm"), hand,
                p0[0] + (hx - p0[0]) * w, p0[1], p0[2] + (cz + 0.026f - p0[2]) * w - 0.07f * arc, 1f)
            for (finger in FINGERS) for (j in 1..3) {
                val a = md.node(side + "Hand" + finger + j); if (a < 0) continue
                skel.local(a, q0); skel.rotate(a, q0, 0f, 1f, 0f, -k * (if (j == 1) 0.5f else 0.7f) * w)
            }
        }
    }
    private val grip = FloatArray(3); private val goal = FloatArray(3); private val p0 = FloatArray(3); private val p1 = FloatArray(3)
    private val SIDES = arrayOf("Left", "Right")
    private val FINGERS = arrayOf("Index", "Middle", "Ring", "Pinky")
    private val WRAP_R = 0.042f
    private val pn = FloatArray(3); private val q0 = FloatArray(3); private val q1 = FloatArray(3)
    /** direção para onde a palma aponta (espaço do personagem) */
    private fun palm(side: String, o: FloatArray) {
        skel.local(md.node(side + "Hand"), p0); skel.local(md.node(side + "HandMiddle1"), p1)
        skel.local(md.node(side + "HandIndex1"), q0); skel.local(md.node(side + "HandPinky1"), q1)
        val fx = p1[0] - p0[0]; val fy = p1[1] - p0[1]; val fz = p1[2] - p0[2]
        val ax = q0[0] - q1[0]; val ay = q0[1] - q1[1]; val az = q0[2] - q1[2]
        val s = if (side == "Left") 1f else -1f
        o[0] = s * (fy * az - fz * ay); o[1] = s * (fz * ax - fx * az); o[2] = s * (fx * ay - fy * ax)
        val l = sqrt(o[0] * o[0] + o[1] * o[1] + o[2] * o[2]); if (l > 1e-7f) { o[0] /= l; o[1] /= l; o[2] /= l }
    }
    /** fecha os dedos em volta da barra: cada falange é girada para acompanhar o contorno dela */
    private fun curl(side: String, w: Float) {
        // no espaço do personagem a barra corre em (c, 0, s); na beirada de qualquer face é sempre de lado a lado
        val face = gripFlat && gripFace
        val c = if (face) 1f else cos(yaw); val s = if (face) 0f else sin(yaw)
        val cy = gripY - y; val cz = gripZ - z
        // posição de um nó vista de lado: altura e profundidade em relação ao centro da barra
        fun flat(nd: Int, o: FloatArray) { skel.local(nd, q0); o[0] = q0[1] - cy; o[1] = -s * q0[0] + c * q0[2] - cz }
        val hand = md.node(side + "Hand"); val knuckle = md.node(side + "HandMiddle1")
        flat(knuckle, p0); flat(hand, p1)
        // sentido em que a mão passa por cima da barra
        val turn = if (p0[1] * (p0[0] - p1[0]) - p0[0] * (p0[1] - p1[1]) >= 0f) 1f else -1f
        for (finger in FINGERS) for (j in 1..3) {
            val a = md.node(side + "Hand" + finger + j); val b = md.node(side + "Hand" + finger + (j + 1)); if (a < 0 || b < 0) continue
            flat(a, p0); flat(b, p1)
            val len = sqrt((p1[0] - p0[0]) * (p1[0] - p0[0]) + (p1[1] - p0[1]) * (p1[1] - p0[1]))
            val ang = atan2(p0[0], p0[1]) + turn * 2f * asin(min(1f, len / (2f * WRAP_R)))
            val want = atan2(sin(ang) * WRAP_R - p0[0], cos(ang) * WRAP_R - p0[1])
            var d = (if (gripFlat) (if (face || gripIn > 0f) -0.12f else PI.toFloat() + 0.12f) else want) - atan2(p1[0] - p0[0], p1[1] - p0[1])
            d = atan2(sin(d), cos(d))
            skel.local(a, q0); skel.rotate(a, q0, c, 0f, s, -d * w)
        }
    }
    private fun dist(a: FloatArray, b: FloatArray) = sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]))

    /** mãos travadas num ponto do mundo (barra, quina): o corpo inteiro é que se ajeita em volta delas */
    var anchorW = 0f; var anchorY = 0f; var anchorZ = 0f
    var anchorFoot = 0f
    /** em pé/agachado sobre uma barra: cada pé apoiado no topo dela (perchY/perchZ) e as mãos abertas para fora das pernas (gripSpread) */
    var legSwing = 0f; var perchLean = 0f; var perchW = 0f; var perchY = 0f; var perchZ = 0f; var gripSpread = 0f   // 0 prende pelas mãos; 1 prende pelos pés (agachado em cima da barra)
    var bodyW = 0f; var bodyAng = 0f   // pêndulo: ângulo do quadril em relação às mãos (positivo = à frente)
    var bodyApplied = 0f            // quanto o corpo foi girado neste quadro
    var tilt = 0f                   // inclinação que sobra depois de soltar a barra (gira no quadril e some)
    var tiltHeld = false         // quem controla a inclinação é o jogo (voo solto da barra)
    var flip = 0f                   // inclinação do corpo todo em volta do quadril (voo entre barras)
    var pinXon = false; var pinZon = true; var pinYon = true; var pinYw = 1f; var pinX = 0f; var pinW = 0f; var pinY = 0f; var pinZ = 0f   // quadril levado a um ponto do mundo: é ele que descreve o arco do voo
    private val probe = Pose(skel.n)
    private val pivot = FloatArray(3)
    /** meio das mãos de um clipe num instante, em relação ao root (x, altura, frente) */
    fun handsAt(n: String, t: Float, o: FloatArray) {
        val c = skel.anims[n] ?: return
        skel.sample(c, t, false, probe); skel.fk(probe)
        skel.local(md.node("LeftHandMiddle1"), p0); skel.local(md.node("RightHandMiddle1"), p1)
        for (i in 0..2) o[i] = (p0[i] + p1[i]) * 0.5f
    }

    fun pose() {
        skel.fk(layers(out))
        if (legSwing != 0f) {
            // pernas soltas balançam com a inércia do corpo (positivo: vão para trás)
            for (side in SIDES) { val ul = md.node(side + "UpLeg"); if (ul >= 0) { skel.local(ul, p0); skel.rotate(ul, p0, 1f, 0f, 0f, legSwing) } }
        }
        if (perchW > 0f && perchLean != 0f) {
            // agachado: o tronco sobe um pouco, senão a jaqueta se afasta da calça na cintura
            val sp = md.node("Spine")
            if (sp >= 0) { skel.local(sp, p0); skel.rotate(sp, p0, 1f, 0f, 0f, perchLean * perchW) }
        }
        if (bodyW > 0f) {
            // o corpo todo balança em volta da barra
            skel.local(md.node("LeftHandMiddle1"), p0); skel.local(md.node("RightHandMiddle1"), p1)
            for (i in 0..2) pivot[i] = (p0[i] + p1[i]) * 0.5f
            skel.local(md.node("Hips"), p1)
            val cur = atan2(p1[2] - pivot[2], pivot[1] - p1[1])
            bodyApplied = (bodyAng - cur) * bodyW
            skel.rotate(-1, pivot, 1f, 0f, 0f, -bodyApplied)
        } else {
            bodyApplied = 0f
            val turn = tilt + flip
            if (turn != 0f) { skel.local(md.node("Hips"), pivot); skel.rotate(-1, pivot, 1f, 0f, 0f, -turn) }
        }
        if (pinW > 0f) {
            val c = cos(yaw); val s = sin(yaw)
            skel.local(md.node("Hips"), p0)
            if (pinYon) y += (pinY - (y + p0[1])) * pinW * pinYw; if (pinZon) z += (pinZ - (z - s * p0[0] + c * p0[2])) * pinW
            if (pinXon) x += (pinX - (x + c * p0[0] + s * p0[2])) * pinW
        }
        if (anchorW > 0f) {
            val c = cos(yaw); val s = sin(yaw)
            skel.local(md.node("LeftHandMiddle1"), p0); skel.local(md.node("RightHandMiddle1"), p1)
            var hy = (p0[1] + p1[1]) * 0.5f; var hz = (-s * (p0[0] + p1[0]) + c * (p0[2] + p1[2])) * 0.5f
            if (anchorFoot > 0f) {
                skel.local(md.node("LeftToeBase"), p0); skel.local(md.node("RightToeBase"), p1)
                hy += ((p0[1] + p1[1]) * 0.5f - hy) * anchorFoot; hz += ((-s * (p0[0] + p1[0]) + c * (p0[2] + p1[2])) * 0.5f - hz) * anchorFoot
            }
            y += (anchorY - (y + hy)) * anchorW; z += (anchorZ - (z + hz)) * anchorW
        }
        if (footW > 0f) {
            val c = cos(yaw); val s = sin(yaw); val dx = footX - x; val dz = footZ - z
            skel.reach(md.node(footSide + "UpLeg"), md.node(footSide + "Leg"), md.node(footSide + "ToeBase"), c * dx - s * dz, footY - y, s * dx + c * dz, footW)
        }
        if (foot2W > 0f) {
            val c = cos(yaw); val s = sin(yaw); val dx = foot2X - x; val dz = foot2Z - z
            skel.reach(md.node(foot2Side + "UpLeg"), md.node(foot2Side + "Leg"), md.node(foot2Side + "ToeBase"), c * dx - s * dz, foot2Y - y, s * dx + c * dz, foot2W)
        }
        if (railW > 0f) rails()
        if (gripW > 0f) {
            val c = cos(yaw); val s = sin(yaw)
            // alvo de cada mão no espaço do personagem, mantendo-a no mesmo ponto ao longo da barra
            fun target(side: String, o: FloatArray) {
                skel.local(md.node(side + "HandMiddle1"), grip)
                // os nós dos dedos ficam do lado de fora da barra, com a palma encostada nela
                if (gripFlat) {
                    // a mão só sai da quina quando a própria animação a levanta
                    val up = max(0f, grip[1] + y - gripRest) * 0.35f
                    var ex = s * grip[2] + c * grip[0]; var ez = gripZ - z
                    if (gripFace) {
                        // a mão fica onde a animação a põe ao longo da quina, encostada no plano da face
                        val wz = -s * grip[0] + c * grip[2]
                        val d = gripE - ((x + ex) * gripNX + (z + wz) * gripNZ)
                        ez = wz + gripNZ * d; ex += gripNX * d
                    }
                    o[0] = c * ex - s * ez; o[1] = gripY - y + up; o[2] = s * ex + c * ez
                    if (gripFace && handW > 0f) {
                        val k = if (side == "Left") 0 else 3
                        val wx = handAt[k] - x; val wz = handAt[k + 2] - z
                        o[0] += (c * wx - s * wz - o[0]) * handW; o[1] += (handAt[k + 1] - y - o[1]) * handW; o[2] += (s * wx + c * wz - o[2]) * handW
                    }
                    return
                }
                palm(side, pn)
                val pz = -s * pn[0] + c * pn[2]; val l = sqrt(pn[1] * pn[1] + pz * pz).coerceAtLeast(0.2f)
                val sp = if (side == "Left") gripSpread else -gripSpread
                val dx = s * grip[2] + c * grip[0] + c * sp; val dz = gripZ - pz / l * GRIP_R - z - s * sp
                o[0] = c * dx - s * dz; o[1] = gripY - pn[1] / l * GRIP_R - y; o[2] = s * dx + c * dz
            }
            // braço esticado que não alcança: o corpo inteiro chega mais perto da barra
            var mx = 0f; var my = 0f; var mz = 0f
            for (side in SIDES) {
                if (gripOne != null && side != gripOne) continue
                target(side, goal)
                skel.local(md.node(side + "Arm"), p0); skel.local(md.node(side + "ForeArm"), p1); skel.local(md.node(side + "HandMiddle1"), grip)
                val len = dist(p0, p1) + dist(p1, grip) - 0.006f
                val d = dist(p0, goal)
                if (d > len) { val k = (1f - len / d) * (if (gripOne != null) 1f else 0.5f) * gripW; mx += (goal[0] - p0[0]) * k; my += (goal[1] - p0[1]) * k; mz += (goal[2] - p0[2]) * k }
            }
            if (gripFlat) mz = minOf(mz, 0f)   // na beirada o corpo nunca é puxado para dentro da parede
            if (gripOne == null) skel.shift(mx, my, mz) else skel.shift(0f, maxOf(my, -0.07f), 0f)   // com uma mão só o braço alcança: puxar o corpo enfiava as pernas na barra
            for (side in SIDES) if (gripOne == null || side == gripOne) { target(side, goal); skel.reach(md.node(side + "Arm"), md.node(side + "ForeArm"), md.node(side + "HandMiddle1"), goal[0], goal[1], goal[2], gripW) }
            for (side in SIDES) if (gripOne == null || side == gripOne) curl(side, gripW)
        }
        val one = gripOne
        if (one != null && clearZ1 > clearZ0) {
            // soltando o apoio, a mão passa por cima do obstáculo em vez de varrer por dentro dele
            val cs = cos(yaw); val sn = sin(yaw)
            skel.local(md.node(one + "HandMiddle1"), grip)
            val wz = z - sn * grip[0] + cs * grip[2]
            val out = max(clearZ0 - wz, wz - clearZ1)
            val w = 1f - M.smooth(M.clamp(out / 0.2f, 0f, 1f))
            val low = clearY - y - grip[1]
            if (w > 0f && low > 0f) skel.reach(md.node(one + "Arm"), md.node(one + "ForeArm"), md.node(one + "HandMiddle1"), grip[0], grip[1] + low, grip[2], w)
        }
        if (perchW > 0f) {
            val c = cos(yaw); val s = sin(yaw)
            for (side in SIDES) {
                skel.local(md.node(side + "ToeBase"), p0)
                val dx = c * p0[0] + s * p0[2]; val dz = perchZ - z
                skel.reach(md.node(side + "UpLeg"), md.node(side + "Leg"), md.node(side + "ToeBase"), c * dx - s * dz, perchY - y, s * dx + c * dz, perchW)
            }
        }
        ajuste?.invoke(skel)
        skel.skin()
        val c = cos(yaw); val s = sin(yaw)
        val ca = cos(swTilt); val sa = sin(swTilt)
        model[0] = c; model[1] = 0f; model[2] = -s; model[3] = 0f
        model[4] = sa * s; model[5] = ca; model[6] = sa * c; model[7] = 0f
        model[8] = ca * s; model[9] = -sa; model[10] = ca * c; model[11] = 0f
        model[12] = x - sa * s * swTiltPy; model[13] = y + swTiltPy - ca * swTiltPy; model[14] = z - sa * c * swTiltPy; model[15] = 1f
    }

    private val lp = FloatArray(3)
    /** posição de um osso no mundo (chamar depois de pose()) */
    fun bone(name: String, o: FloatArray): FloatArray {
        val nd = md.node(name); if (nd < 0) { o[0] = x; o[1] = y; o[2] = z; return o }
        skel.local(nd, lp)
        o[0] = model[0] * lp[0] + model[4] * lp[1] + model[8] * lp[2] + model[12]
        o[1] = model[5] * lp[1] + model[9] * lp[2] + model[13]
        o[2] = model[2] * lp[0] + model[6] * lp[1] + model[10] * lp[2] + model[14]
        return o
    }
}
