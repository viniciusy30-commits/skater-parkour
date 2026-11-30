package com.skaterparkour.app

import kotlin.math.*

/** Ponto de partida de uma área da pista (para os botões de ir à próxima/anterior). */
class Spot(val name: String, val x: Float, val y: Float, val z: Float, val yaw: Float = 0f)

/** Peça móvel da pista (porta, portão, armário, vidro). */
class Props {
    lateinit var door: Box; lateinit var gate: Box; val gateBars = ArrayList<Box>(); lateinit var cabinet: Box; lateinit var glass: Box
    var doorT = -1f
}

/**
 * A Pista de Parkour: obstáculos feitos nas medidas das animações do pacote e os roteiros de cada um
 * (o que o analógico, PULAR e AGACHAR fazem enquanto o personagem está no obstáculo).
 * Tudo é montado olhando para +Z; a esquerda do personagem é +X.
 */
class Course(g: Game) : Stage(g) {
    companion object {
        private const val PI_F = 3.1415927f
        // medidas medidas nas animações (relativas ao root)
        const val WALL_D = 0.33f; const val LEDGE_D = 0.18f
        const val TOP_RISE = 1.99f          // quanto a escalada final sobe
        const val LEDGE_HANG = 2.17f        // altura das mãos penduradas
        const val V_STEP = 0.644f; const val H_STEP = 0.985f
        const val WALL_MIN = -0.08f
        const val LADDER_STEP = 0.576f; const val LADDER_H = 4.16f; const val LADDER_END = 1.48f; const val LADDER_D = 0.45f
    }

    /** superfície de escalada: contorno (x,z) no sentido em que "esquerda" avança, e a altura do topo */
    class Surf(val pts: FloatArray, val top: Float, val ledge: Boolean) {
        val n = pts.size / 2
        var landY = Float.NaN      // para onde a subida leva (se não for o próprio topo)
        var landIn = 0.32f
        fun len(e: Int) = hypot(pts[((e + 1) % n) * 2] - pts[e * 2], pts[((e + 1) % n) * 2 + 1] - pts[e * 2 + 1])
        fun tx(e: Int) = (pts[((e + 1) % n) * 2] - pts[e * 2]) / len(e)
        fun tz(e: Int) = (pts[((e + 1) % n) * 2 + 1] - pts[e * 2 + 1]) / len(e)
        fun nx(e: Int) = tz(e)
        fun nz(e: Int) = -tx(e)
        fun yaw(e: Int) = atan2(-nx(e), -nz(e))
        fun x(e: Int, s: Float, d: Float) = pts[e * 2] + tx(e) * s + nx(e) * d
        fun z(e: Int, s: Float, d: Float) = pts[e * 2 + 1] + tz(e) * s + nz(e) * d
        /** o canto no começo da aresta é saliente? */
        fun convex(e: Int): Boolean { val p = (e + n - 1) % n; return tx(p) * tz(e) - tz(p) * tx(e) > 0f }
        val d get() = if (ledge) LEDGE_D else WALL_D
        /** distância do root até o canto antes de começar (ou depois de terminar) a virada */
        fun margin(corner: Int) = if (convex(corner)) (if (ledge) 0.41f else 0.45f) else (if (ledge) 0.72f else 0.69f)
    }

    val boxes = ArrayList<Box>()
    val surfs = ArrayList<Surf>()
    val spots = ArrayList<Spot>()
    val props = Props()
    private class Trig(val label: String, val btn: Btn?, val test: () -> Boolean, val start: () -> Unit)
    private val trigs = ArrayList<Trig>()
    var spot = 0

    // ---------- construção ----------
    private fun box(x0: Float, x1: Float, z0: Float, z1: Float, h: Float, y0: Float = 0f, style: Int = 0, auto: Boolean = false, solid: Boolean = true): Box {
        val b = Box(x0, x1, z0, z1, h, y0, style, auto, solid); boxes.add(b); return b
    }
    /** plataforma baixa: dá para subir nela com PULAR pelo parkour normal */
    private fun deck(x0: Float, x1: Float, z0: Float, z1: Float, h: Float = 1.0f) = box(x0, x1, z0, z1, h, auto = true)
    /** peça fina só de enfeite (barra, degrau, trilho) */
    private fun deco(x0: Float, x1: Float, y0: Float, y1: Float, z0: Float, z1: Float, style: Int = 1) = box(x0, x1, z0, z1, y1, y0, style, solid = false)

    private fun surf(top: Float, ledge: Boolean, vararg p: Float): Surf { val s = Surf(p, top, ledge); surfs.add(s); return s }

    private fun f() = g.P.f
    private fun spd() = g.P.spd
    private fun facing(yawWant: Float, tol: Float = 0.8f) = abs(M.angDiff(f().yaw, yawWant)) < tol
    private fun at(x0: Float, x1: Float, z0: Float, z1: Float, y: Float = 0f) = f().x in x0..x1 && f().z in z0..z1 && abs(f().y - y) < 0.35f
    private fun trig(label: String, btn: Btn?, test: () -> Boolean, start: () -> Unit) { trigs.add(Trig(label, btn, test, start)) }

    /** rótulo do obstáculo que PULAR/AGACHAR vão usar agora */
    fun prompt(): String {
        for (t in trigs) if (t.btn != null && t.test()) return (if (t.btn == Btn.PULAR) "PULAR: " else "AGACHAR: ") + t.label
        return ""
    }
    fun tryPress(b: Btn): Boolean { val t = trigs.firstOrNull { it.btn == b && it.test() } ?: return false; t.start(); return true }
    /** entradas automáticas (trave, rampa, postes...): só andando na direção certa */
    fun tryAuto(): Boolean { if (spd() < 0.5f) return false; val t = trigs.firstOrNull { it.btn == null && it.test() } ?: return false; t.start(); return true }

    fun trackSpot() {
        val fx = f().x; val fz = f().z
        val cur = spots[spot]
        if (hypot(fx - cur.x, fz - cur.z) < 7f) return
        var best = spot; var bd = 8f
        for ((i, s) in spots.withIndex()) { val d = hypot(fx - s.x, fz - s.z); if (d < bd) { bd = d; best = i } }
        spot = best
    }
    fun resetProps() {
        props.door.apply { angle = 0f; solid = true; visible = true }; props.doorT = -1f
        props.gate.apply { solid = true }; setGate(0f)
        props.cabinet.angle = -0.24f
        props.glass.visible = true
    }
    private fun setGate(lift: Float) { val p = props.gate; p.lift = lift; for (b in props.gateBars) b.lift = lift; p.solid = lift < 1.6f }
    fun tick(dt: Float) {
        if (props.doorT >= 0f && props.door.angle < 1.53f) { props.doorT += dt; props.door.angle = min(1.53f, props.doorT * props.doorT * 9f) }
    }

    init {
        spots.add(Spot("INÍCIO", 0f, 0f, 20f))
        build1(); build2(); build3()
    }

    // =====================================================================
    // FILEIRA 1: escada, rampa e buraco, parede, beiral, barras, balanço, trave, saltos, postes
    private fun build1() {
        val z = 28f
        ladder(-35f, z)
        wall(-25f, z)
        ledgeBlock(-15f, z)
        bars(-5f, z)
        swing(5f, z)
        beam(15f, z)
        platforms(25f, z)
        posts(34f, z)
    }

    private fun ladder(x: Float, z: Float) {
        val h = LADDER_H; val zf = z + 2f; val ze = zf + 4f
        spots.add(Spot("ESCADA, RAMPA E BURACO", x, 0f, z - 0.8f))
        box(x - 1.5f, x + 1.5f, zf, ze, h)
        for (s in intArrayOf(-1, 1)) deco(x + s * 0.3f - 0.025f, x + s * 0.3f + 0.025f, 0f, h + 0.05f, zf - 0.07f, zf - 0.02f)
        var y = 0.3f
        while (y < h) { deco(x - 0.3f, x + 0.3f, y - 0.02f, y + 0.02f, zf - 0.07f, zf - 0.02f); y += 0.288f }
        val rz = zf - LADDER_D
        trig("SUBIR A ESCADA", Btn.PULAR, { at(x - 0.8f, x + 0.8f, zf - 1.5f, zf - 0.1f) && facing(0f) }) {
            attach(x, 0f, rz, 0f, 0.3f)
            go("T_Ladder_Climb_Up_Start", To(x, 0.37f, rz)) { onLadder(x, zf) }
        }
        trig("DESCER PELA ESCADA", Btn.AGACHAR, { at(x - 0.9f, x + 0.9f, zf, zf + 1.1f, h) && facing(PI_F, 1.1f) }) {
            attach(x, h, zf + 0.42f, PI_F, 0.3f)
            go("T_Ladder_Climb_Down_Start", To(x, h - 1.76f, rz, 0f)) { onLadder(x, zf) }
        }
        // rampa de 45° nos fundos
        val len = h * 1.41421f
        box(x - 1.2f, x + 1.2f, ze, ze + len, h, h - 0.1f, 2, solid = false).apply { pivY = h; pivZ = ze; angle = PI_F / 4 }
        trig("ESCORREGAR", null, { at(x - 1.1f, x + 1.1f, ze - 1.75f, ze - 1.0f, h) && facing(0f, 0.6f) }) {
            val sit = if (held(Btn.AGACHAR)) "_Sitting" else ""
            val z0 = ze - 1.31f; val px = M.clamp(f().x, x - 0.8f, x + 0.8f)
            attach(px, h, z0, 0f, 0.3f)
            camOff = if (g.camYaw > PI_F) -1.25f else 1.25f      // acompanha a descida de lado
            g.audio.whoosh()
            go("T_Slide_45Degree_Slope${sit}_Start", To(px, h - 0.49f, z0 + 1.8f), speed = 1.1f) {
                val loop = "T_Slide_45Degree_Slope${sit}_Loop"
                val frac = 0.54f / 6.46f
                go(loop, To(px, h - 1.03f, z0 + 2.34f), end = dur(loop) * frac, fade = 0.15f, speed = 1f) {
                    go("T_Slide_45Degree_Slope${sit}_End", To(px, 0f, z0 + 6.11f), fade = 0.15f, speed = 1.1f) { finish(2f) }
                }
            }
        }
        // apoios invisíveis para não atravessar a rampa por baixo
        for (k in 0 until 5) box(x - 1.2f, x + 1.2f, ze + k * h / 5, ze + (k + 1) * h / 5, h - (k + 1) * h / 5 - 0.15f).visible = false
        // buraco: pular da lateral
        val ex = x - 1.5f
        deco(ex - 0.06f, ex, h - 0.08f, h + 0.02f, zf + 0.6f, ze - 0.6f)
        trig("SALTAR NO BURACO", Btn.AGACHAR, { at(ex, ex + 1.2f, zf + 0.5f, ze - 0.5f, h) && facing(-PI_F / 2, 0.9f) }) {
            val sx = ex + 0.75f; val pz = f().z
            attach(sx, h, pz, -PI_F / 2, 0.3f)
            camOff = 1.7f                                        // vê o salto de lado
            go("T_Hole_JumpDown_Start", To(sx - 1.17f, h - 1.73f, pz)) {
                idle("T_Hole_JumpDown_FallLoop", 0.15f) { dt ->
                    this@Course.y -= 4f * dt
                    if (this@Course.y <= 1.25f) { this@Course.y = 1.25f; go("T_Hole_JumpDown_End", To(x - 3.0f, 0f, pz), fade = 0.1f) { finish(0f) } }
                }
            }
        }
    }

    private fun onLadder(x: Float, zf: Float) {
        hint = "analógico ↑↓ subir/descer  •  AGACHAR: deslizar"
        idle("T_Ladder_Climb_Idle") { _ -> ladderStep(x, zf) }
    }
    private fun ladderStep(x: Float, zf: Float) {
        val h = LADDER_H; val rz = zf - LADDER_D; val v = y
        if (crouchHit()) { ladderSlide(x, zf); return }
        when (dy()) {
            1 -> if (v + LADDER_STEP > h - LADDER_END + 0.1f) go("T_Ladder_Climb_End_toPlatform", To(x, h, zf + 0.22f, 0f)) { finish(0f) }
                else go("T_Ladder_Climb_Up_Loop", To(x, v + LADDER_STEP, rz, 0f), speed = 1.3f, fade = 0.12f) { if (dy() == 1) ladderStep(x, zf) else onLadder(x, zf) }
            -1 -> if (v - LADDER_STEP < 0.05f) go("T_Ladder_Climb_Up_Cancel", To(x, 0f, rz, 0f)) { finish(0f) }
                else go("T_Ladder_Climb_Down_Loop", To(x, v - LADDER_STEP, rz, 0f), speed = 1.3f, fade = 0.12f) { if (dy() == -1) ladderStep(x, zf) else onLadder(x, zf) }
        }
    }
    private fun ladderSlide(x: Float, zf: Float) {
        val rz = zf - LADDER_D
        hint = ""
        go("T_Ladder_Slide_Down_Start", To(x, max(0.12f, y - 0.11f), rz, 0f)) {
            idle("T_Ladder_Slide_Down_Loop", 0.1f) { dt ->
                y -= 3.4f * dt
                if (y <= 0.12f) { y = 0.12f; go("T_Ladder_Slide_Down_End", To(x, 0f, rz, 0f), fade = 0.1f) { finish(0f) } }
            }
        }
    }

    // ---------- parede de escalada ----------
    private fun wall(x: Float, z: Float) {
        val h = 3.84f; val zt = z + 6f
        spots.add(Spot("PAREDE DE ESCALADA", x - 1f, 0f, z + 3.6f))
        box(x - 2f, x + 2f, zt, zt + 4f, h, style = 3)
        box(x + 2f, x + 4f, zt + 2f, zt + 4f, h, style = 3)
        val main = surf(h, false, x - 2f, zt, x + 2f, zt, x + 2f, zt + 2f, x + 4f, zt + 2f, x + 4f, zt + 4f, x - 2f, zt + 4f)
        val pz1 = zt - 3.46f
        box(x + 0.2f, x + 2.2f, pz1 - 0.4f, pz1, h, style = 3)
        val panel = surf(h, false, x + 0.2f, pz1 - 0.4f, x + 2.2f, pz1 - 0.4f, x + 2.2f, pz1, x + 0.2f, pz1)
        for (s in listOf(main, panel)) climbEntry(s)
    }

    /** gatilhos de uma parede: entrar de frente (parado ou correndo) e descer de cima */
    private fun climbEntry(s: Surf) {
        for (e in 0 until s.n) {
            val len = s.len(e)
            if (len < 0.8f) continue
            fun along() = (f().x - s.pts[e * 2]) * s.tx(e) + (f().z - s.pts[e * 2 + 1]) * s.tz(e)
            fun dist() = (f().x - s.pts[e * 2]) * s.nx(e) + (f().z - s.pts[e * 2 + 1]) * s.nz(e)
            val label = if (s.ledge) "PENDURAR NO BEIRAL" else "ESCALAR"
            trig(label, Btn.PULAR, { abs(f().y) < 0.35f && facing(s.yaw(e)) && along() in 0f..len && dist() in 0f..(if (spd() > 3f && !s.ledge) 3.2f else 1.3f) }) {
                val a = M.clamp(along(), 0.4f, len - 0.4f)
                val yw = s.yaw(e)
                if (s.ledge) {
                    val v = s.top - LEDGE_HANG
                    attach(s.x(e, a, 0.45f), 0f, s.z(e, a, 0.45f), yw, 0.25f)
                    go("T_Movement_Jump_InPlace_PreJump", speed = 1.6f) {
                        go("T_Movement_Jump_InPlace_Jump", To(s.x(e, a, s.d), v, s.z(e, a, s.d), yw), speed = 1f, fade = 0.08f) { hang(s, e, a) }
                    }
                } else if (spd() > 3f && dist() > 1.4f) {
                    val v = WALL_MIN + 2 * V_STEP
                    val n = "T_Wall_Climb_Start_Jump_fromRunning"
                    var from = 0f
                    val tr = tracks[n]!!
                    for (i in 0 until tr.n) if (tr.data[i * 4 + 2] >= 2.13f - (dist() - s.d)) { from = i / 30f; break }
                    from = min(from, dur(n) * 0.5f)
                    attach(f().x, 0f, f().z, f().yaw, 0.01f)
                    go(n, To(s.x(e, a, s.d), v, s.z(e, a, s.d), yw), from = from) { hang(s, e, a) }
                } else {
                    attach(s.x(e, a, s.d + 0.02f), 0f, s.z(e, a, s.d + 0.02f), yw, 0.3f)
                    go("T_Wall_Climb_Start_fromStanding", To(s.x(e, a, s.d), WALL_MIN, s.z(e, a, s.d), yw)) { hang(s, e, a) }
                }
            }
            val a0 = 0.5f; val out = s.yaw(e) + PI_F
            if (s.landY.isNaN()) trig("DESCER E PENDURAR", Btn.AGACHAR, { abs(f().y - s.top) < 0.3f && facing(out, 1.0f) && along() in 0.1f..(len - 0.1f) && dist() in -1.2f..0.05f }) {
                val a = M.clamp(along(), min(a0, len / 2), max(len - a0, len / 2))
                val v = wallTop(s)
                attach(s.x(e, a, -0.53f), s.top, s.z(e, a, -0.53f), out, 0.3f)
                go("T_Climb_Start_fromCliffTop", To(s.x(e, a, s.d), v, s.z(e, a, s.d), s.yaw(e))) { hang(s, e, a) }
            }
        }
    }

    private fun wallTop(s: Surf) = if (s.ledge) s.top - LEDGE_HANG else s.top - TOP_RISE
    private var idleT = 0f; private var upHand = false; private var edgeName = ""

    private fun hang(s: Surf, e: Int, a: Float) {
        hint = if (s.ledge) "analógico ←→ andar  •  ↑ subir  •  AGACHAR: soltar" else "analógico escala  •  PULAR + direção: salto  •  AGACHAR: soltar"
        idleT = 0f
        idle(if (s.ledge) "T_Ledge_Climb_HangingIdle" else "T_Wall_Climb_4Limbs_Hold_Idle") { dt ->
            idleT += dt
            if (!act(s, e, a) && !s.ledge && idleT > 12f && y > 0.4f) {
                // de vez em quando uma mão escorrega
                val side = if (Math.random() < 0.5) "Left" else "Right"
                go("T_Climb_${side}Hand_GripSlip_Start") {
                    var k = 0f
                    idle("T_Climb_${side}Hand_GripSlip_Loop", 0.08f) { d -> k += d; if (k > 1.1f || dx() != 0 || dy() != 0) go("T_Climb_${side}Hand_GripSlip_End", fade = 0.1f) { hang(s, e, a) } }
                }
            }
        }
    }

    /** um passo para o lado, para cima ou virando a quina; devolve false se nada foi pedido */
    private fun act(s: Surf, e: Int, a: Float): Boolean {
        val d = s.d; val v = y; val top = wallTop(s); val len = s.len(e)
        val sx = dx(); val sy = dy()
        val left = -sx          // analógico para a esquerda anda para a esquerda do personagem
        fun move(clip: String, e2: Int, a2: Float, v2: Float, speed: Float = 1.15f) {
            go(clip, To(s.x(e2, a2, d), v2, s.z(e2, a2, d), s.yaw(e2)), speed = speed, fade = 0.14f) { if (!act(s, e2, a2)) hang(s, e2, a2) }
        }
        val availL = len - s.margin((e + 1) % s.n) - a; val availR = a - s.margin(e)
        if (crouchHit()) { release(s, e, a); return true }
        if (jumpHit()) {
            if (s.ledge) {
                if (sx == 0) climbUp(s, e, a) else if ((if (left > 0) availL else availR) > 0.9f) move("T_Ledge_Climb_" + (if (left > 0) "Left" else "Right"), e, a + left * 0.6f, v, 1.5f) else hang(s, e, a)
                return true
            }
            if (sy > 0 && sx == 0) {
                if (v + 1.91f <= top + 0.15f) move("T_Climb_Leap_Up", e, a, min(top, v + 1.91f)) else go("T_Climb_Leap_Up_Fail") { hang(s, e, a) }
                return true
            }
            if (sx != 0) {
                val av = if (left > 0) availL else availR
                if (av > 1.5f) { move("T_Climb_Leap_" + (if (left > 0) "Left" else "Right"), e, a + left * min(2.67f, av), v); return true }
            } else if (leapBehind(s, e, a, sy)) return true
            if (sx == 0) { go("T_Climb_Leap_Up_Fail") { hang(s, e, a) }; return true }
        }
        if (sy > 0 && v >= top - 0.1f && (sx == 0 || s.ledge)) { climbUp(s, e, a); return true }
        if (sy < 0 && s.ledge) { release(s, e, a); return true }
        if (!s.ledge && sy != 0 && sx != 0) {
            val v2 = M.clamp(v + sy * 0.5f, WALL_MIN, top); val a2 = a + left * 0.5f
            if (abs(v2 - v) > 0.15f && (if (left > 0) availL else availR) >= 0.45f) {
                move("T_Wall_Climb_" + (if (sy > 0) "Up" else "Down") + (if (left > 0) "Left" else "Right"), e, a2, v2); return true
            }
        }
        if (!s.ledge && sy != 0) {
            val v2 = M.clamp(v + sy * V_STEP, WALL_MIN, top)
            if (abs(v2 - v) < 0.06f) {
                if (sy < 0) { go("T_Wall_Climb_End_toStanding", To(s.x(e, a, d + 0.05f), 0f, s.z(e, a, d + 0.05f), s.yaw(e))) { finish(0f) }; return true }
            } else {
                upHand = !upHand
                val half = abs(v2 - v) < 0.48f
                move("T_Wall_Climb_" + (if (sy > 0) "Up" else "Down") + "_" + (if (upHand) "Left" else "Right") + "Hand" + (if (half) "_HalfDistance" else ""), e, a, v2, 1.3f)
                return true
            }
        }
        if (sx != 0) {
            val sd = if (left > 0) "Left" else "Right"
            val av = if (left > 0) availL else availR
            val full = if (s.ledge) 0.6f else H_STEP
            if (av > 0.12f) {
                val step = min(full, av)
                val clip = when {
                    s.ledge -> "T_Ledge_Climb_$sd"
                    v >= top - 0.05f && av >= 1.2f && held(Btn.MANOBRA) -> "T_Climb_EdgeHold_Walk_$sd"
                    step > 0.65f -> "T_Wall_Climb_$sd"
                    else -> "T_Wall_Climb_${sd}_HalfDistance"
                }
                val st = if (clip.contains("EdgeHold")) min(1.67f, av) else step
                move(clip, e, a + left * st, v, 1.35f); return true
            }
            // quina
            val e2 = if (left > 0) (e + 1) % s.n else (e + s.n - 1) % s.n
            val corner = if (left > 0) e2 else e
            val m = s.margin(corner); val len2 = s.len(e2)
            val other = if (left > 0) (e2 + 1) % s.n else e2
            if (len2 >= m + s.margin(other) - 0.02f) {
                val a2 = if (left > 0) m else len2 - m
                val kind = if (s.convex(corner)) "OutwardCorner" else "InwardCorner"
                move((if (s.ledge) "T_Ledge_Climb_" else "T_Wall_Climb_") + "${kind}_$sd", e2, a2, v, 1.25f); return true
            }
            if (!s.ledge && idleT > 0.2f) {
                go("T_Wall_Climb_Look${sd}_Start", fade = 0.15f) {
                    idle("T_Wall_Climb_Look${sd}_Loop", 0.1f) { _ -> if (dx() != sx) go("T_Wall_Climb_Look${sd}_End", fade = 0.1f) { hang(s, e, a) } }
                }
                return true
            }
        }
        return false
    }

    private fun climbUp(s: Surf, e: Int, a: Float) {
        hint = ""
        val land = if (s.landY.isNaN()) s.top else s.landY
        val squat = held(Btn.AGACHAR) && !s.ledge && s.landY.isNaN()
        val inside = if (squat) 0.1f else s.landIn
        val to = To(s.x(e, a, -inside), land, s.z(e, a, -inside), s.yaw(e))
        camOff = if (s.landY.isNaN()) 0.9f else 1.3f   // subida na beirada vista em três quartos
        go("T_Climb_End_" + (if (squat) "toNarrowEdge_Squat" else "toCliffTop"), to, speed = 1.15f, fade = 0.22f) {
            if (squat) squat(s, e, a, s.yaw(e)) else finish(0f)
        }
    }

    /** agachado na beirada: virar, saltar para a frente, descer ou levantar */
    private fun squat(s: Surf, e: Int, a: Float, yw: Float) {
        hint = "←→ virar  •  PULAR: salto  •  AGACHAR: pendurar  •  ↑ levantar"
        idle("T_Climb_Squat_Idle") { _ ->
            val side = dx()
            val outward = abs(M.angDiff(yaw, s.yaw(e) + PI_F)) < 0.5f
            when {
                jumpHit() -> go("T_Climb_LeapForward_fromSquat", speed = 1.1f) { fall("T_Climb_LeapForward_inTheAir_Loop", 0f, 2.2f) }
                crouchHit() -> if (outward) {
                    val v = wallTop(s)
                    go(if (dy() < 0) "T_Climb_Start_fromNarrowEdge_Squat_Quick" else "T_Climb_Start_fromNarrowEdge_Squat", To(s.x(e, a, s.d), v, s.z(e, a, s.d), s.yaw(e))) { hang(s, e, a) }
                } else go("T_Wall_Climb_Squat_Turn_Left90", fade = 0.1f) { go("T_Wall_Climb_Squat_Turn_Left90", fade = 0.1f) { squat(s, e, a, yaw) } }
                side != 0 -> go("T_Wall_Climb_Squat_Turn_" + (if (side < 0) "Left90" else "Right90"), fade = 0.12f) { squat(s, e, a, yaw) }
                dy() > 0 -> finish(0f)
            }
        }
    }

    private fun leapBehind(s: Surf, e: Int, a: Float, sy: Int): Boolean {
        val px = s.x(e, a, 0f); val pz = s.z(e, a, 0f)
        for (o in surfs) {
            if (o.ledge) continue
            for (j in 0 until o.n) {
                if (o.nx(j) * s.nx(e) + o.nz(j) * s.nz(e) > -0.95f) continue
                val gap = (o.pts[j * 2] - px) * s.nx(e) + (o.pts[j * 2 + 1] - pz) * s.nz(e)
                if (gap < 2.9f || gap > 4.0f) continue
                val a2 = (px - o.pts[j * 2]) * o.tx(j) + (pz - o.pts[j * 2 + 1]) * o.tz(j)
                if (a2 < 0.15f || a2 > o.len(j) - 0.15f) continue
                val dv = if (sy > 0) 1.96f else if (sy < 0) -2.2f else 0f
                val v2 = M.clamp(y + dv, WALL_MIN, wallTop(o))
                val clip = "T_Climb_Leap_Behind" + (if (v2 - y > 0.8f) "_Up" else if (y - v2 > 0.8f) "_Down" else "")
                val a3 = M.clamp(a2, 0.35f, o.len(j) - 0.35f)
                go(clip, To(o.x(j, a3, o.d), v2, o.z(j, a3, o.d), o.yaw(j)), speed = 1.1f) { hang(o, j, a3) }
                return true
            }
        }
        return false
    }

    private fun release(s: Surf, e: Int, a: Float) {
        hint = ""
        val v = y
        val back = dy() < 0
        when {
            !s.ledge && v <= 0.4f -> go("T_Wall_Climb_End_toStanding", To(s.x(e, a, s.d + 0.05f), 0f, s.z(e, a, s.d + 0.05f), s.yaw(e))) { finish(0f) }
            // com o analógico para baixo no alto: despencar
            !s.ledge && back && v > 1.4f -> go("T_Wall_Climb_DeathFall_Start", To(s.x(e, a, s.d + 0.35f), v - 0.5f, s.z(e, a, s.d + 0.35f), s.yaw(e)), end = 0.35f) { fall("T_Wall_Climb_DeathFall_Loop", -2f) }
            // alto: solta e se agarra de novo mais embaixo
            !s.ledge && v >= 1.8f -> {
                upHand = !upHand
                go(if (upHand) "T_Climb_ReleaseGrip_Recover_Hold" else "T_Climb_BackIntoCliff_Recover_Hold", To(s.x(e, a, s.d), v - 1.9f, s.z(e, a, s.d), s.yaw(e))) { hang(s, e, a) }
            }
            else -> { x = s.x(e, a, s.d + 0.22f); z = s.z(e, a, s.d + 0.22f); attach(x, y, z, yaw, 0.01f); fall() }
        }
    }

    // ---------- beiral ----------
    private fun ledgeBlock(x: Float, z: Float) {
        val h = 2.9f; val zt = z + 4f
        spots.add(Spot("BEIRAL", x - 0.6f, 0f, z + 1.8f))
        box(x - 2f, x + 2f, zt, zt + 1.8f, h)
        box(x + 2f, x + 3.8f, zt + 1.8f, zt + 3.6f, h)
        box(x - 2f, x + 2f, zt + 1.8f, zt + 3.6f, h)
        val s = surf(h, true, x - 2f, zt, x + 2f, zt, x + 2f, zt + 1.8f, x + 3.8f, zt + 1.8f, x + 3.8f, zt + 3.6f, x - 2f, zt + 3.6f)
        for (e in 0 until s.n) {
            val x0 = s.x(e, 0f, 0.05f); val z0 = s.z(e, 0f, 0.05f); val x1 = s.x(e, s.len(e), 0.05f); val z1 = s.z(e, s.len(e), 0.05f)
            deco(min(x0, x1) - 0.04f, max(x0, x1) + 0.04f, h - 0.07f, h + 0.015f, min(z0, z1) - 0.04f, max(z0, z1) + 0.04f)
        }
        climbEntry(s)
    }

    // ---------- barras ----------
    private fun bars(x: Float, z: Float) {
        val hb = 2.75f; val zb = z + 4f; val hb2 = hb + 1.76f; val zb2 = zb + 0.18f
        spots.add(Spot("BARRAS", x, 0f, z + 1.2f))
        fun bar(h: Float, bz: Float) = deco(x - 1.8f, x + 1.8f, h - 0.035f, h + 0.035f, bz - 0.035f, bz + 0.035f)
        bar(hb, zb); bar(hb2, zb2)
        for (s in intArrayOf(-1, 1)) deco(x + s * 1.8f - 0.07f, x + s * 1.8f + 0.07f, 0f, hb2 + 0.1f, zb, zb + 0.18f, 0)
        trig("PEGAR A BARRA", Btn.PULAR, { at(x - 1.4f, x + 1.4f, zb - 1.5f, zb + 0.4f) && facing(0f, 1.0f) }) {
            val px = M.clamp(f().x, x - 1.4f, x + 1.4f)
            attach(px, 0f, zb - 0.1f, 0f, 0.3f)
            go("T_Movement_Jump_InPlace_PreJump", speed = 1.6f) {
                go("T_Movement_Jump_InPlace_Jump", To(px, hb - 2.17f, zb + 0.04f, 0f), speed = 1f, fade = 0.08f) { barHang(x, hb, zb, zb2, 0) }
            }
        }
    }
    /** pendurado numa barra (level 0 = baixa, 1 = alta) */
    private fun barHang(x: Float, hb: Float, zb: Float, zb2: Float, level: Int) {
        hint = "←→ andar  •  ↑ subir na barra  •  ↓ virar  •  PULAR: balançar e saltar  •  AGACHAR: soltar"
        val h = hb + level * 1.76f; val bz = if (level == 0) zb else zb2
        idle("T_Bar_HangingIdle") { _ ->
            val fwd = cos(yaw) > 0f
            val v = h - 2.17f
            val sx = dx()
            fun root(px: Float, yw: Float) = To(px, v, bz + cos(yw) * 0.04f, yw)
            when {
                crouchHit() -> fall()
                jumpHit() -> go("T_Bar_Swing", To(x_(), h - 1.90f, bz - cos(yaw) * 0.26f, yaw), speed = 1.1f, fade = 0.25f) {
                    go("T_Bar_Hanging_To_SwingJump", fade = 0.25f) { fall("T_Bar_SwingJump_FallingLoop", -0.5f, 1.4f) { go("T_Bar_SwingJump_Fall_Landing", To(x_(), y, z_()), fade = 0.1f) { finish(0f) } } }
                }
                sx != 0 -> {
                    val dir = -sx * (if (fwd) 1f else -1f)
                    val nxp = M.clamp(x_() + dir * 0.4f, x - 1.45f, x + 1.45f)
                    if (abs(nxp - x_()) > 0.08f) go("T_Bar_Hanging_Shimmy_" + (if (sx < 0) "Left" else "Right"), root(nxp, yaw), speed = 1.25f, fade = 0.12f) { barHang(x, hb, zb, zb2, level) }
                }
                dy() < 0 -> { val ny = yaw + PI_F; go("T_Bar_Hanging_180Turn", To(x_(), v, bz + cos(ny) * 0.04f, ny), fade = 0.12f) { barHang(x, hb, zb, zb2, level) } }
                dy() > 0 && fwd -> go("T_Bar_KipUp", To(x_(), h - 0.90f, bz - 0.14f, 0f), speed = 1.15f, fade = 0.3f) { barTop(x, hb, zb, zb2, level) }
            }
        }
    }
    private fun x_() = x
    private fun z_() = z
    /** apoiado em cima da barra */
    private fun barTop(x: Float, hb: Float, zb: Float, zb2: Float, level: Int) {
        hint = if (level == 0) "PULAR: barra de cima  •  AGACHAR: voltar a pendurar" else "AGACHAR: pendurar  •  ↓ + AGACHAR: cair na barra de baixo"
        idle("T_Bar_KipUp_Idle") { _ ->
            val h = hb + level * 1.76f; val bz = if (level == 0) zb else zb2
            if (level == 0 && jumpHit()) go("T_Bar_KipUpIdle_JumpUpTo_NextBar", To(x_(), h + 1.76f - 0.90f, zb2 - 0.14f, 0f), fade = 0.15f) { barTop(x, hb, zb, zb2, 1) }
            else if (crouchHit()) {
                if (level == 1 && dy() < 0) go("T_Bar_KipUpIdle_DropDown_NextBar", To(x_(), hb - 2.17f, zb + 0.04f, 0f), fade = 0.15f) { barHang(x, hb, zb, zb2, 0) }
                else go("T_Bar_KipUpIdle_To_HangingIdle", To(x_(), h - 2.17f, bz + 0.04f, 0f), fade = 0.15f) { barHang(x, hb, zb, zb2, level) }
            }
        }
    }

    // ---------- balanço sobre o vão ----------
    private fun swing(x: Float, z: Float) {
        spots.add(Spot("BALANÇO NO VÃO", x, 1f, z + 0.5f))
        deck(x - 1.2f, x + 1.2f, z, z + 1.7f)
        deck(x - 1.2f, x + 1.2f, z + 7.3f, z + 10f)
        val z0 = z + 1.1f; val by = 2.42f; val bz = z0 + 3.45f
        deco(x - 1.4f, x + 1.4f, by - 0.035f, by + 0.035f, bz - 0.035f, bz + 0.035f)
        for (s in intArrayOf(-1, 1)) deco(x + s * 1.4f - 0.06f, x + s * 1.4f + 0.06f, 0f, by + 0.08f, bz - 0.06f, bz + 0.06f, 0)
        trig("BALANÇAR", Btn.PULAR, { at(x - 1.0f, x + 1.0f, z + 0.1f, z + 1.75f, 1f) && facing(0f) }) {
            attach(x, 1f, z0, 0f, 0.3f)
            go("T_Bar_WholeSequence", To(x, 1f, z0 + 7.31f, 0f), speed = 1.15f) { finish(0f) }
        }
    }

    // ---------- trave de equilíbrio ----------
    private fun beam(x: Float, z: Float) {
        spots.add(Spot("TRAVE DE EQUILÍBRIO", x, 1f, z + 0.5f))
        val a = z + 2f; val b = z + 9f
        deck(x - 1.2f, x + 1.2f, z, a); deck(x - 1.2f, x + 1.2f, b, b + 1.8f)
        deco(x - 0.09f, x + 0.09f, 0.82f, 1.0f, a, b)
        deco(x - 0.07f, x + 0.07f, 0f, 0.82f, (a + b) / 2 - 0.07f, (a + b) / 2 + 0.07f, 0)
        trig("TRAVE", null, { at(x - 0.5f, x + 0.5f, a - 0.55f, a - 0.05f, 1f) && facing(0f, 0.55f) }) {
            attach(x, 1f, a - 0.2f, 0f, 0.35f)
            go("T_BalanceBeam_Forward_Start", To(x, 1f, a + 0.3f, 0f)) { onBeam(x, a, b) }
        }
        trig("TRAVE", null, { at(x - 0.5f, x + 0.5f, b + 0.05f, b + 0.55f, 1f) && facing(PI_F, 0.55f) }) {
            attach(x, 1f, b + 0.2f, PI_F, 0.35f)
            go("T_BalanceBeam_Forward_Start", To(x, 1f, b - 0.3f, PI_F)) { onBeam(x, a, b) }
        }
    }
    private fun onBeam(x: Float, a: Float, b: Float) {
        hint = "analógico ↑ andar  •  ↓ voltar  •  PULAR: correr  •  de lado: virar"
        idle("T_BalanceBeam_Idle") { _ -> beamStep(x, a, b) }
    }
    private fun beamStep(x: Float, a: Float, b: Float) {
        val fw = if (cos(yaw) > 0f) 1f else -1f
        val remain = if (fw > 0) b - z else z - a
        val behind = if (fw > 0) z - a else b - z
        val k = ahead()
        fun stepTo(d: Float) = To(x, 1f, z + fw * d, yaw)
        fun exit() = go("T_BalanceBeam_Forward_End", stepTo(remain + 0.5f), fade = 0.15f) { finish(1f) }
        val next = { if (abs(ahead()) > 0.5f) beamStep(x, a, b) else onBeam(x, a, b) }
        if (jumpHit()) {
            if (remain > 3.4f) go("T_BalanceBeam_Forward_Run", stepTo(2.9f), fade = 0.12f) { next() } else exit()
            return
        }
        if (k > 0.5f) {
            if (remain <= 1.5f) exit()
            else {
                val fast = hypot(g.input.stickX, g.input.stickY) > 0.93f
                go(if (fast) "T_BalanceBeam_Forward_LoopFast" else "T_BalanceBeam_Forward_Loop", stepTo(min(0.73f, remain - 1.2f).coerceAtLeast(0.2f)),
                    speed = if (fast) 1.1f else 1.35f, fade = 0.15f) { next() }
            }
        } else if (k < -0.5f) {
            if (behind <= 0.95f) go("T_BalanceBeam_Back_End", stepTo(-(behind + 0.35f)), fade = 0.15f) { finish(0f) }
            else go("T_BalanceBeam_Back_Loop", stepTo(-min(0.73f, behind - 0.3f)), speed = 1.35f, fade = 0.15f) { next() }
        } else if (abs(sideways()) > 0.8f) go("T_BalanceBeam_Turn_180", To(x, 1f, z, yaw + PI_F), fade = 0.12f) { onBeam(x, a, b) }
        else if (g.P.f.name != "T_BalanceBeam_Idle") onBeam(x, a, b)
    }

    // ---------- saltos entre plataformas ----------
    private fun platforms(x: Float, z: Float) {
        spots.add(Spot("SALTOS ENTRE PLATAFORMAS", x, 1f, z + 0.5f))
        deck(x - 1.2f, x + 1.2f, z, z + 2.5f)
        deck(x - 1.2f, x + 1.2f, z + 3.5f, z + 7f)
        deck(x - 1.2f, x + 1.2f, z + 9.4f, z + 12.5f)
        trig("PASSAR O VÃO", Btn.PULAR, { at(x - 1.1f, x + 1.1f, z + 1.2f, z + 2.55f, 1f) && facing(0f) }) {
            val px = f().x; val z0 = z + 1.95f
            attach(px, 1f, z0, 0f, 0.3f)
            go("T_Platform_StepAcross", To(px, 1f, z0 + 2.27f, 0f)) { finish(1.2f) }
        }
        trig("SALTO LONGO", Btn.PULAR, { at(x - 1.1f, x + 1.1f, z + 4.6f, z + 7.05f, 1f) && facing(0f) }) {
            val px = f().x; val z0 = z + 5.5f
            attach(px, 1f, z0, 0f, 0.35f)
            go("T_Platform_JumpAcross_PreJump", To(px, 1f, z0 + 1.08f, 0f), speed = 1.25f) {
                go("T_Platform_JumpAcross_Jump", To(px, 1.26f, z0 + 2.9f, 0f), speed = 1f, fade = 0.08f) {
                    go("T_Platform_JumpAcross_Landing", To(px, 1f, z0 + 4.25f, 0f), speed = 1f, fade = 0.12f) {
                        go("T_Platform_JumpAcross_PostLanding", To(px, 1f, z0 + 5.76f, 0f), fade = 0.1f) { finish(0f) }
                    }
                }
            }
        }
    }

    // ---------- postes (pulos num pé só) ----------
    private fun posts(x: Float, z: Float) {
        spots.add(Spot("POSTES", x, 1f, z + 0.5f))
        deck(x - 1.2f, x + 1.2f, z, z + 2f)
        val p = floatArrayOf(x, z + 2.85f, x, z + 4.65f, x, z + 6.45f, x + 1.8f, z + 4.65f)
        deck(x - 1.2f, x + 1.2f, z + 7.6f, z + 10f)
        for (i in 0 until 4) deco(p[i * 2] - 0.2f, p[i * 2] + 0.2f, 0f, 1.0f, p[i * 2 + 1] - 0.2f, p[i * 2 + 1] + 0.2f, 0)
        fun start(yw: Float, z0: Float, idx: Int) {
            attach(x, 1f, z0, yw, 0.35f)
            go("T_SingleLegJumps_LeftLeg_Start", To(p[idx * 2], 1f, p[idx * 2 + 1], yw)) { onPost(x, z, p, idx, "Left") }
        }
        trig("POSTES", null, { at(x - 0.5f, x + 0.5f, z + 1.4f, z + 1.95f, 1f) && facing(0f, 0.55f) }) { start(0f, z + 1.6f, 0) }
        trig("POSTES", null, { at(x - 0.5f, x + 0.5f, z + 7.65f, z + 8.2f, 1f) && facing(PI_F, 0.55f) }) { start(PI_F, z + 7.75f, 2) }
    }
    private fun onPost(x: Float, z: Float, p: FloatArray, i: Int, leg: String) {
        hint = "↑ ou PULAR: próximo poste  •  de lado: virar  •  AGACHAR: descer"
        idle("T_SingleLegJumps_${leg}Leg_Idle") { _ ->
            val fx = sin(yaw); val fz = cos(yaw)
            val side = sideways()
            if (crouchHit()) fall()
            else if (jumpHit() || ahead() > 0.75f) {
                val tx = p[i * 2] + fx * 1.8f; val tz = p[i * 2 + 1] + fz * 1.8f
                val next = (0 until p.size / 2).firstOrNull { abs(p[it * 2] - tx) < 0.4f && abs(p[it * 2 + 1] - tz) < 0.4f }
                val other = if (leg == "Left") "Right" else "Left"
                if (next != null) go("T_SingleLegJumps_${leg}Leg_JumpForward_${other}LegLand", To(p[next * 2], 1f, p[next * 2 + 1], yaw), speed = 1.1f, fade = 0.12f) { onPost(x, z, p, next, other) }
                else {
                    val lx = p[i * 2] + fx * 1.9f; val lz = p[i * 2 + 1] + fz * 1.9f
                    if (Arena.ground(lx, lz, 1f) > 0.8f) go("T_SingleLegJumps_${leg}Leg_End", To(lx, 1f, lz, yaw), fade = 0.12f) { finish(0f) }
                }
            } else if (abs(side) > 0.75f || ahead() < -0.75f) {
                val dir = if (side >= -0.1f) "Left" else "Right"
                val clip = if (leg == "Left" && dir == "Left") "T_SingleLegJumps_LefttLeg_Turn_Left90" else "T_SingleLegJumps_${leg}Leg_Turn_${dir}90"
                go(clip, To(p[i * 2], 1f, p[i * 2 + 1], yaw + (if (dir == "Left") PI_F / 2 else -PI_F / 2)), fade = 0.12f) { onPost(x, z, p, i, leg) }
            }
        }
    }

    // =====================================================================
    // FILEIRA 2: passarela, fenda, cercas, muro, plataforma, blocos, porta
    private fun build2() {
        val z = 45f
        ledgeWalk(-35f, z)
        narrow(-25f, z)
        spots.add(Spot("CERCA BAIXA", -15f, 0f, z))
        fence(-15f, z + 5f, 0.91f, 0.14f, listOf("T_Fence_91cm_JumpOver" to 1.35f),
            listOf("T_Fence_91cm_JumpOver_FromRunToRun" to 2.6f, "T_Fence_91cm_SitSpin_fromRunToRun" to 2.65f, "T_Fence_91cm_CatJump" to 3.45f), "PULAR A CERCA")
        spots.add(Spot("CERCA ALTA", -5f, 0f, z))
        fence(-5f, z + 5f, 1.22f, 0.24f, listOf("T_Fence_130cm_JumpOver_FromRunToRun" to 2.7f), listOf("T_Fence_130cm_JumpOver_FromRunToRun" to 2.7f), "PULAR A CERCA ALTA")
        spots.add(Spot("MURO DE 3,45 M", 5f, 0f, z))
        fence(5f, z + 5f, 3.28f, 0.36f, listOf("T_Fence_345cm_ClimbOver_SitSpin" to 2.8f), listOf("T_Fence_345cm_ClimbOver_SitSpin" to 2.8f), "ESCALAR O MURO")
        highPlatform(15f, z)
        frog(25f, z)
        door(34f, z)
    }

    private fun ledgeWalk(x: Float, z: Float) {
        spots.add(Spot("PASSARELA NA PAREDE", x - 0.6f, 1f, z + 0.5f))
        val zc = z + 8f
        box(x, x + 4f, z + 4f - 1.2f, zc, 3.4f)
        deck(x - 1.4f, x, z, z + 2.2f)
        deco(x - 0.55f, x, 0.9f, 1.0f, z + 2.2f, zc + 0.55f)
        deco(x, x + 4f, 0.9f, 1.0f, zc, zc + 0.55f)
        deck(x + 4f, x + 6.2f, zc, zc + 1.4f)
        val xa = x - 0.3f; val za = z + 2.85f;
        trig("PASSARELA", null, { at(x - 1.0f, x - 0.15f, z + 1.65f, z + 2.25f, 1f) && facing(0f, 0.6f) }) {
            attach(x - 0.58f, 1f, z + 1.95f, 0f, 0.35f)
            go("T_LedgeWalk_Left_Start", To(xa, 1f, za, 0f)) { onLedge(x, zc, 0) }
        }
        trig("PASSARELA", null, { at(x + 4.0f, x + 4.7f, zc + 0.05f, zc + 0.8f, 1f) && facing(-PI_F / 2, 0.6f) }) {
            attach(x + 4.35f, 1f, zc + 0.58f, -PI_F / 2, 0.35f)
            go("T_LedgeWalk_Right_Start", To(x + 3.55f, 1f, zc + 0.3f, -PI_F / 2)) { onLedge(x, zc, 1) }
        }
    }
    /** seg 0 = primeiro lance (junto à face -X), 1 = depois da quina */
    private fun onLedge(x0: Float, zc: Float, seg: Int) {
        hint = "↑ avançar  •  ↓ voltar"
        val back = cos(yaw) < -0.5f || sin(yaw) < -0.5f
        idle("T_LedgeWalk_${if (back) "Right" else "Left"}_Idle") { _ -> ledgeStep(x0, zc, seg) }
    }
    private fun ledgeStep(x0: Float, zc: Float, seg: Int) {
        val back = cos(yaw) < -0.5f || sin(yaw) < -0.5f       // vindo no sentido contrário
        val side = if (back) "Right" else "Left"
        val k = ahead()
        if (abs(k) < 0.5f) { if (!g.P.f.name.endsWith("_Idle")) onLedge(x0, zc, seg); return }
        val xa = x0 - 0.3f; val za = zc - 0.19f; val xb = x0 + 0.13f; val zb = zc + 0.3f
        val next = { s: Int -> if (abs(ahead()) > 0.5f) ledgeStep(x0, zc, s) else onLedge(x0, zc, s) }
        val fwd = if (k > 0) 1f else -1f
        val dir = if (back) -1f else 1f      // sentido do caminho que "↑" segue
        val way = dir * fwd                  // +1 = rumo à saída final
        fun loop(tx: Float, tz: Float) = go("T_LedgeWalk_${side}_Loop", To(tx, 1f, tz, yaw), from = if (k > 0) 0f else dur("T_LedgeWalk_${side}_Loop"),
            end = if (k > 0) dur("T_LedgeWalk_${side}_Loop") else 0f, speed = 1.8f, fade = 0.14f) { next(seg) }
        if (seg == 0) {
            if (way > 0) {
                if (z < za - 0.05f) loop(xa, min(za, z + 0.37f))
                else if (!back) go("T_LedgeWalk_Left_90Degrees_OutwardCorner", To(xb, 1f, zb, PI_F / 2), fade = 0.14f) { next(1) }
            } else {
                if (z > zc - 5.2f + 0.05f) loop(xa, max(zc - 5.2f, z - 0.37f))
                else go("T_LedgeWalk_${side}_End", To(x0 - 0.6f, 1f, zc - 6.3f, yaw), fade = 0.14f) { finish(0f) }
            }
        } else {
            val end = x0 + 3.55f
            if (way > 0) {
                if (x < end - 0.05f) loop(min(end, x + 0.37f), zb)
                else go("T_LedgeWalk_${side}_End", To(x0 + 4.45f, 1f, zc + 0.58f, yaw), fade = 0.14f) { finish(0f) }
            } else {
                if (x > xb + 0.05f) loop(max(xb, x - 0.37f), zb)
                else if (back) go("T_LedgeWalk_Right_90Degrees_OutwardCorner", To(xa, 1f, za, PI_F), fade = 0.14f) { next(0) }
            }
        }
    }

    private fun narrow(x: Float, z: Float) {
        spots.add(Spot("FENDA ESTREITA", x, 0f, z))
        val a = z + 3f; val b = z + 8f
        box(x - 1.6f, x - 0.34f, a, b, 3f, style = 3); box(x + 0.34f, x + 1.6f, a, b, 3f, style = 3)
        for (dir in intArrayOf(1, -1)) {
            val yw = if (dir > 0) 0f else PI_F; val mouth = if (dir > 0) a else b; val far = if (dir > 0) b else a
            trig("FENDA", null, { at(x - 0.45f, x + 0.45f, mouth - (if (dir > 0) 0.85f else -0.2f), mouth + (if (dir > 0) -0.2f else 0.85f)) && facing(yw, 0.6f) }) {
                attach(x, 0f, mouth - dir * 0.45f, yw, 0.35f)
                go("T_NarrowSpace_SideStep_Start", To(x, 0f, mouth + dir * 0.25f, yw)) { onNarrow(x, mouth, far, dir) }
            }
        }
    }
    private fun onNarrow(x: Float, mouth: Float, far: Float, dir: Int) {
        hint = "↑ avançar  •  ↓ voltar"
        // parado: segura a pose de lado
        val n = "T_NarrowSpace_SideStep_Loop"
        idle(n, 0.2f, 0f) { _ -> narrowStep(x, mouth, far, dir) }
    }
    private fun narrowStep(x: Float, mouth: Float, far: Float, dir: Int) {
        val k = ahead()
        if (abs(k) < 0.5f) return
        val remain = (far - z) * dir; val behind = (z - mouth) * dir
        val next = { if (abs(ahead()) > 0.5f) narrowStep(x, mouth, far, dir) else onNarrow(x, mouth, far, dir) }
        if (k > 0) {
            if (remain < 0.35f) go("T_NarrowSpace_SideStep_End", To(x, 0f, far + dir * 0.55f, yaw), fade = 0.14f) { finish(0.6f) }
            else go("T_NarrowSpace_SideStep_Loop", To(x, 0f, z + dir * min(0.4f, remain - 0.2f), yaw), speed = 1.3f, fade = 0.14f) { next() }
        } else {
            if (behind < 0.4f) go("T_NarrowSpace_SideStep_Cancel", To(x, 0f, mouth - dir * 0.55f, yaw), fade = 0.14f) { finish(0f) }
            else go("T_NarrowSpace_SideStep_BackwardLoop", To(x, 0f, z - dir * min(0.4f, behind - 0.25f), yaw), speed = 1.3f, fade = 0.14f) { next() }
        }
    }

    /** obstáculo que se pula correndo: o clipe começa no quadro que combina com a distância até ele */
    private fun runOver(clip: String, zo: Float, x: Float, zc: Float, dir: Int, dist: Float, endY: Float = 0f) {
        val tr = tracks[clip]!!
        val want = zo - dist
        var from = 0f
        if (want > 0f) for (i in 0 until tr.n) if (tr.data[i * 4 + 2] >= want) { from = i / 30f; break }
        val px = f().x
        attach(px, f().y, zc - dir * max(dist, zo - tr.data[(from * 30).toInt() * 4 + 2]), if (dir > 0) 0f else PI_F, 0.3f)
        val endZ = tr.data[(tr.n - 1) * 4 + 2]
        val run = clip.contains("Run") || clip.contains("CatJump")
        g.audio.whoosh()
        if (clip.contains("345cm")) camOff = 1.4f              // muro alto: assiste de lado para não ficar atrás dele
        go(clip, To(px, endY, zc + dir * (endZ - zo), yaw), from = from, speed = 1.15f) { finish(if (run) 3.8f else 0f) }
    }

    private var turnFence = 0
    private fun fence(x: Float, zc: Float, h: Float, thick: Float, stand: List<Pair<String, Float>>, run: List<Pair<String, Float>>, label: String) {
        box(x - 1.8f, x + 1.8f, zc - thick / 2, zc + thick / 2, h, style = 3)
        deco(x - 1.82f, x + 1.82f, h - 0.04f, h + 0.01f, zc - thick / 2 - 0.02f, zc + thick / 2 + 0.02f)
        for (dir in intArrayOf(1, -1)) {
            val yw = if (dir > 0) 0f else PI_F
            fun dist() = (zc - f().z) * dir
            trig(label, Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 1.4f && facing(yw) && dist() in 0.2f..(if (spd() > 2.5f) 3.8f else 1.9f) }) {
                val fast = spd() > 2.5f
                val list = if (fast) run else stand
                turnFence++
                val (c, zo) = list[turnFence % list.size]
                runOver(c, zo, x, zc, dir, if (fast) dist() else max(dist(), if (c.contains("Run")) 1.6f else 1.2f))
            }
        }
    }

    private fun highPlatform(x: Float, z: Float) {
        spots.add(Spot("PLATAFORMA DE 1,70 M", x, 0f, z))
        val face = z + 5f
        box(x - 1.6f, x + 1.6f, face, face + 3.5f, 1.66f)
        trig("SUBIR CORRENDO", Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 1.4f && facing(0f) && face - f().z in 0.3f..3.6f }) {
            runOver("T_Platform_170cm_ClimbOver_fromRun", 2.85f, x, face, 1, max(face - f().z, 1.4f), 1.66f)
        }
    }

    private fun frog(x: Float, z: Float) {
        spots.add(Spot("SALTOS DE SAPO", x, 0f, z))
        val z0 = z + 2f; val h = 0.87f
        box(x - 0.7f, x + 0.7f, z0 + 2.15f, z0 + 3.0f, h)
        val b = z0 + 2.42f + 3.37f
        box(x - 0.7f, x + 0.7f, b - 0.35f, b + 0.4f, h)
        trig("SALTO DE SAPO", Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 1.0f && facing(0f) && z0 + 2.15f - f().z in 0.3f..2.8f }) {
            attach(x, 0f, z0, 0f, 0.35f)
            go("T_Movement_FrogJump_91cmHeight_runTo_SquatIdle", To(x, h, z0 + 2.42f, 0f)) {
                frogWait {
                    go("T_Movement_FrogJump_91cmHeight_JumpForward", To(x, h, b, 0f)) {
                        frogWait { go("T_Movement_FrogJump_91cmHeight_JumpForward_toRun", To(x, 0f, b + 3.0f, 0f)) { finish(3.5f) } }
                    }
                }
            }
        }
    }
    private fun frogWait(jump: () -> Unit) {
        hint = "PULAR ou ↑: próximo salto  •  AGACHAR: levantar"
        idle("T_Climb_Squat_Idle") { _ -> if (jumpHit() || ahead() > 0.75f) { hint = ""; jump() } else if (crouchHit()) finish(0f) }
    }

    private fun door(x: Float, z: Float) {
        spots.add(Spot("PORTA", x, 0f, z + 1f))
        val zd = z + 5f
        box(x - 2.2f, x - 0.65f, zd, zd + 0.2f, 2.7f, style = 3); box(x + 0.65f, x + 2.2f, zd, zd + 0.2f, 2.7f, style = 3)
        box(x - 0.65f, x + 0.65f, zd, zd + 0.2f, 2.7f, 2.3f, 3)
        props.door = box(x - 0.64f, x + 0.64f, zd + 0.04f, zd + 0.14f, 2.3f, 0f, 4).apply { pivY = 0f; pivZ = zd + 0.14f }
        trig("ARROMBAR A PORTA", Btn.PULAR, { props.door.solid && abs(f().y) < 0.3f && abs(f().x - x) < 0.8f && facing(0f) && zd - f().z in 0.2f..2.2f }) {
            val z0 = zd - 1.45f
            attach(x, 0f, z0, 0f, 0.35f)
            // a primeira tentativa não abre; a segunda derruba
            go("T_Door_KickDown_Unsuccessful_Loop", To(x, 0f, z0, 0f), speed = 1.2f) {
                go("T_Door_KickDown_Successful", To(x, 0f, z0 + 2.0f, 0f), speed = 1.15f, tick = {
                    if (props.doorT < 0f && g.P.f.time >= 0.55f) { props.doorT = 0f; props.door.solid = false; g.shake = 0.8f; g.audio.hit(true) }
                }) { finish(0f) }
            }
        }
    }

    // =====================================================================
    // FILEIRA 3: portão, armário, janelas, cerca com queda, corrida na parede, manobras
    private fun build3() {
        val z = 63f
        gate(-35f, z)
        cabinet(-25f, z)
        windowBreak(-15f, z)
        windowRun(-5f, z)
        windowBust(5f, z)
        fenceDrop(15f, z)
        spots.add(Spot("CORRIDA NA PAREDE", 25f, 0f, z - 1f))
        box(25.7f, 26.1f, z, z + 20f, 3.4f, style = 3)
        spots.add(Spot("SALTO PREGUIÇOSO (MANOBRA)", 34f, 0f, z - 1f))
        for (k in 0..1) box(32.6f, 35.4f, z + 5f + k * 8f, z + 5.3f + k * 8f, 0.84f, style = 3)
    }

    private fun gate(x: Float, z: Float) {
        spots.add(Spot("PORTÃO", x, 0f, z + 1f))
        val zg = z + 5f
        box(x - 2.2f, x - 1.2f, zg - 0.12f, zg + 0.18f, 3.6f, style = 3); box(x + 1.2f, x + 2.2f, zg - 0.12f, zg + 0.18f, 3.6f, style = 3)
        box(x - 1.2f, x + 1.2f, zg - 0.12f, zg + 0.18f, 4.4f, 3.6f, 3)
        props.gate = box(x - 1.2f, x + 1.2f, zg - 0.03f, zg + 0.05f, 2.4f, 0.02f, 4)
        props.gate.visible = false
        props.gateBars.clear()
        for (i in 0..8) { val bx = x - 1.12f + i * 0.28f; props.gateBars.add(deco(bx - 0.03f, bx + 0.03f, 0.2f, 2.4f, zg - 0.03f, zg + 0.03f, 1)) }
        for (yy in floatArrayOf(0.22f, 1.2f, 2.34f)) props.gateBars.add(deco(x - 1.18f, x + 1.18f, yy, yy + 0.06f, zg - 0.04f, zg + 0.04f, 1))
        trig("LEVANTAR O PORTÃO", Btn.PULAR, { props.gate.solid && abs(f().y) < 0.3f && abs(f().x - x) < 0.9f && facing(0f) && zg - f().z in 0.2f..2.0f }) {
            val z0 = zg - 0.75f
            attach(x, 0f, z0, 0f, 0.4f)
            go("T_Gate_LiftUp", To(x, 0f, z0 + 0.67f, 0f), speed = 1.15f, tick = {
                val fr = g.P.f.time * 30f
                val keys = floatArrayOf(36f, 0f, 60f, 0.6f, 84f, 0.98f, 108f, 1.22f, 122f, 1.48f, 134f, 1.85f)
                var v = 0f
                var i = 0
                while (i < keys.size - 2) { if (fr >= keys[i]) v = M.lerp(keys[i + 1], keys[i + 3], M.clamp((fr - keys[i]) / (keys[i + 2] - keys[i]), 0f, 1f)); i += 2 }
                setGate(max(v, props.gate.lift))
            }) { setGate(1.9f); finish(0f) }
        }
    }

    private fun cabinet(x: Float, z: Float) {
        spots.add(Spot("ARMÁRIO CAÍDO", x, 0f, z + 1f))
        val zc = z + 5f
        box(x - 2.2f, x - 0.75f, zc, zc + 0.55f, 2.6f, style = 3); box(x + 0.75f, x + 2.2f, zc, zc + 0.55f, 2.6f, style = 3)
        props.cabinet = box(x - 0.62f, x + 0.62f, zc, zc + 0.55f, 2.0f, 0f, 4, solid = false).apply { pivY = 0f; pivZ = zc + 0.55f; angle = -0.24f }
        trig("LEVANTAR O ARMÁRIO", Btn.PULAR, { props.cabinet.angle < -0.01f && abs(f().y) < 0.3f && abs(f().x - x) < 0.7f && facing(0f) && zc - f().z in 0.1f..1.8f }) {
            val z0 = zc - 0.72f
            attach(x, 0f, z0, 0f, 0.4f)
            go("T_TiltedCabinet_LiftUp", To(x, 0f, z0 + 0.38f, 0f), speed = 1.15f, tick = {
                val t = M.smooth(M.clamp((g.P.f.time * 30f - 40f) / 100f, 0f, 1f))
                props.cabinet.angle = min(0f, max(props.cabinet.angle, -0.24f * (1f - t)))
            }) { props.cabinet.angle = 0f; finish(0f) }
        }
    }

    private fun frame(x: Float, zw: Float, thick: Float, sill: Float, head: Float, h: Float, half: Float) {
        box(x - 2f, x - half, zw, zw + thick, h, style = 3); box(x + half, x + 2f, zw, zw + thick, h, style = 3)
        box(x - half, x + half, zw, zw + thick, sill, style = 3)
        box(x - half, x + half, zw, zw + thick, h, head, 3)
        deco(x - half, x + half, sill, sill + 0.03f, zw - 0.03f, zw + thick + 0.03f)
        deco(x - half, x + half, head - 0.03f, head, zw - 0.03f, zw + thick + 0.03f)
    }

    private fun windowBreak(x: Float, z: Float) {
        spots.add(Spot("JANELA", x, 0f, z + 1f))
        val zw = z + 5f
        frame(x, zw, 0.28f, 0.86f, 2.35f, 2.9f, 0.62f)
        props.glass = box(x - 0.62f, x + 0.62f, zw + 0.12f, zw + 0.15f, 2.35f, 0.86f, 5, solid = false)
        fun through() {
            val z0 = zw - 0.52f
            go("T_Window_ClimbThrough", To(x, 0f, z0 + 1.35f, 0f), speed = 1.1f, fade = 0.2f) { finish(0f) }
        }
        trig("QUEBRAR E PASSAR A JANELA", Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 0.8f && facing(0f) && zw - f().z in 0.2f..2.0f }) {
            if (props.glass.visible) {
                val z0 = zw - 0.92f
                attach(x, 0f, z0, 0f, 0.4f)
                go("T_Window_BreakGlass", To(x, 0f, zw - 0.52f, 0f), speed = 1.25f, tick = {
                    if (props.glass.visible && g.P.f.time >= 1.95f) { props.glass.visible = false; g.shatter(x, 1.5f, zw + 0.1f) }
                }) { through() }
            } else { attach(x, 0f, zw - 0.52f, 0f, 0.35f); through() }
        }
    }

    private fun windowRun(x: Float, z: Float) {
        spots.add(Spot("JANELA CORRENDO", x, 0f, z - 1f))
        val zw = z + 6f
        frame(x, zw, 0.2f, 1.42f, 3.5f, 4.0f, 0.75f)
        trig("ATRAVESSAR PELA JANELA", Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 0.7f && facing(0f) && zw - f().z in 1.2f..4.5f }) {
            runOver("T_Window_JumpThrough_FeetFirst", 3.35f, x, zw + 0.05f, 1, max(zw - f().z, 2.2f))
        }
    }

    private fun windowBust(x: Float, z: Float) {
        spots.add(Spot("JANELA NO BALANÇO", x, 0f, z + 1f))
        val zb = z + 4f; val hb = 2.07f; val z0 = zb - 0.36f; val zw = z0 + 1.36f
        deco(x - 0.9f, x + 0.9f, hb - 0.03f, hb + 0.03f, zb - 0.03f, zb + 0.03f)
        for (s in intArrayOf(-1, 1)) deco(x + s * 0.9f - 0.05f, x + s * 0.9f + 0.05f, 0f, hb + 0.08f, zb - 0.05f, zb + 0.05f, 0)
        frame(x, zw, 0.16f, 0.72f, 2.2f, 2.9f, 0.8f)
        trig("ENTRAR CHUTANDO PELA JANELA", Btn.PULAR, { abs(f().y) < 0.3f && abs(f().x - x) < 0.8f && facing(0f) && zb - f().z in -0.2f..1.8f }) {
            attach(x, 0f, z0, 0f, 0.3f)
            go("T_Movement_Jump_InPlace_PreJump", speed = 1.8f) {
                go("T_Window_BustThrough_FeetFirst", To(x, 0f, z0 + 2.85f, 0f), speed = 1.1f, fade = 0.3f) { finish(0f) }
            }
        }
    }

    private fun fenceDrop(x: Float, z: Float) {
        spots.add(Spot("CERCA COM QUEDA", x, 0f, z - 1f))
        val h = 2.25f; val a = z + 2f; val ze = z + 8f
        box(x - 1.6f, x + 1.6f, a, ze, h, auto = true)
        box(x - 1.6f, x + 1.6f, ze - 0.16f, ze, h + 0.91f, h, 3)
        // face de fora: pendurado na cerca, dá para descer ou voltar por cima
        val s = surf(h + 0.91f, false, x + 1.6f, ze, x - 1.6f, ze, x - 1.6f, ze - 0.16f, x + 1.6f, ze - 0.16f)
        s.landY = h; s.landIn = 0.7f
        val z0 = ze - 2.68f
        trig("PULAR A CERCA E PENDURAR", Btn.PULAR, { abs(f().y - h) < 0.3f && abs(f().x - x) < 1.2f && facing(0f) && ze - f().z in 0.5f..4.0f }) {
            val px = f().x
            attach(px, h, min(f().z, z0), 0f, 0.35f)
            go("T_Fence_91cm_JumpOver_to_Wall_Climb_HangingIdle", To(px, h - 1.05f, ze + WALL_D, PI_F)) {
                val sa = (x + 1.6f) - px
                hang(s, 0, M.clamp(sa, 0.4f, 2.8f))
            }
        }
    }

    // =====================================================================
    // MANOBRAS SOLTAS (botão MANOBRA) e escorregadas
    private var runTrick = 0; private var slideAlt = false

    fun trick() {
        val P = g.P
        if (P.st != St.LOCO && P.st != St.CROUCH) return
        val fl = f()
        if (spd() > 2.8f) {
            if (wallRun()) return
            if (lazyVault()) return
            val list = arrayOf("T_Movement_FrontFlipJump_fromRuntoRun", "T_Movement_DiveForwardRoll_fromRun_toRun", "T_Movement_FrontCartwheelFlip",
                "T_Movement_Jump_fromRun_toRun", "T_Movement_Landing_Roll_toRun")
            val c = list[runTrick++ % list.size]
            attachHere(); g.audio.whoosh()
            go(c, from = 0.12f, free = true) { finish(4.2f) }
            return
        }
        attachHere(); g.audio.whoosh()
        if (P.st == St.CROUCH) { go("T_Movement_FrogJump_91cmHeight_JumpForward", free = true, fade = 0.25f) { finish(0f) }; return }
        val m = hypot(g.input.stickX, g.input.stickY)
        val back = m > 0.35f && ahead() < -0.6f; val side = if (m > 0.35f) sideways() else 0f
        when {
            abs(side) > 0.75f -> go(if (side > 0) "T_Movement_CartWheelLeft" else "T_Movement_CartWheelRight", free = true) { finish(0f) }
            back -> go("T_Movement_Backhandspring_Start", free = true, fade = 0.1f) { handspring(1) }
            m > 0.35f -> go("T_Movement_Jump_InPlace_PreJump", speed = 1.4f) {
                go("T_Movement_Jump_InPlace_Jump", speed = 1f, fade = 0.08f) {
                    go("T_Movement_Jump_InPlace_PreLanding", speed = 1f, fade = 0.12f) { go("T_Movement_Jump_InPlace_Landing", fade = 0.08f) { finish(0f) } }
                }
            }
            else -> go("T_Movement_Backflip", free = true) { finish(0f) }
        }
    }
    private fun handspring(count: Int) {
        go("T_Movement_Backhandspring_Loop", free = true, fade = 0.08f) {
            if (held(Btn.MANOBRA) && count < 4) handspring(count + 1) else go("T_Movement_Backhandspring_End", free = true, fade = 0.08f) { finish(0f) }
        }
    }

    /** escorregar correndo (AGACHAR em disparada) */
    fun slide() {
        attachHere(); g.audio.whoosh(); slideAlt = !slideAlt
        if (slideAlt) {
            go("T_Movement_Run_n_Slide_Start", free = true, from = 0.1f) {
                var k = 0f; var v = 4.8f
                idle("T_Movement_Run_n_Slide_Loop", 0.1f) { dt ->
                    k += dt; v = max(2.2f, v - 3f * dt)
                    val nx = x + sin(yaw) * v * dt; val nz = z + cos(yaw) * v * dt
                    Arena.push(nx, y, nz, tmp); x = tmp[0]; z = tmp[1]
                    if (Arena.ground(x, z, y) < y - 0.5f) { g.stageFall(); return@idle }
                    if (k > (if (held(Btn.AGACHAR)) 1.4f else 0.35f)) go("T_Movement_Run_n_Slide_End", free = true, fade = 0.12f) { finish(3.5f) }
                }
            }
        } else {
            go("T_Slide_Floor_Standing_Start", free = true, from = 0.05f) {
                go("T_Slide_Floor_Standing_Loop", free = true, end = if (held(Btn.AGACHAR)) 0.6f else 0.3f, fade = 0.1f, speed = 0.85f) {
                    go("T_Slide_Floor_Standing_End", free = true, fade = 0.12f) { finish(3.5f) }
                }
            }
        }
    }
    private val tmp = FloatArray(2)

    /** saiu correndo de uma beirada: desce e continua correndo */
    fun quickDrop(): Boolean {
        val fl = f()
        val gr = Arena.ground(fl.x + sin(fl.yaw) * 1.6f, fl.z + cos(fl.yaw) * 1.6f, fl.y - 0.5f)
        val h = fl.y - gr
        if (spd() < 3.2f || h < 1.2f || h > 2.6f) return false
        val n = "T_Movement_QuickDropDownBelow_fromRunToRun"
        if (!has(n)) return false
        val yw = fl.yaw
        attachHere()
        val x1 = fl.x + sin(yw) * 3.3f; val z1 = fl.z + cos(yw) * 3.3f
        go(n, To(x1, gr, z1, yw), from = 0.33f) { finish(4f) }
        return true
    }

    /** LazyVault: correndo em direção a uma mureta fina */
    private fun lazyVault(): Boolean {
        val fl = f()
        val fx = sin(fl.yaw); val fz = cos(fl.yaw)
        val l = Arena.ledge(fl.x, fl.y, fl.z, fx, fz, 3.4f, 0.5f, 1.0f) ?: Arena.ledge(fl.x, fl.y, fl.z, fx, fz, 3.4f, 0.5f, 1.0f, any = true) ?: return false
        if (l.depth > 0.5f) return false
        val side = if (runTrick++ % 2 == 0) "Left" else "Right"
        val n = "T_Movement_LazyVault_$side"
        val yw = atan2(l.nx, l.nz)
        val zo = 2.3f
        val tr = tracks[n]!!
        val dist = max(l.dist + l.depth / 2, 1.4f)
        var from = 0f
        for (i in 0 until tr.n) if (tr.data[i * 4 + 2] >= zo - dist) { from = i / 30f; break }
        attachHere()
        val cx = l.ex + l.nx * l.depth / 2; val cz = l.ez + l.nz * l.depth / 2
        val after = tr.data[(tr.n - 1) * 4 + 2] - zo
        go(n, To(cx + l.nx * after, fl.y, cz + l.nz * after, yw), from = from) { finish(3.8f) }
        return true
    }

    /** correr pela parede: correndo rente a uma parede alta */
    private fun wallRun(): Boolean {
        val fl = f()
        val fx = sin(fl.yaw); val fz = cos(fl.yaw)
        for (b in Arena.boxes) {
            if (!b.solid || b.y0 > 0.1f || b.h < fl.y + 2f) continue
            for (face in 0 until 4) {
                // normal para fora e eixo ao longo da face
                val nx = when (face) { 0 -> -1f; 1 -> 1f; else -> 0f }; val nz = when (face) { 2 -> -1f; 3 -> 1f; else -> 0f }
                val d = when (face) { 0 -> b.x0 - fl.x; 1 -> fl.x - b.x1; 2 -> b.z0 - fl.z; else -> fl.z - b.z1 }
                if (d < 0.15f || d > 1.2f) continue
                val along = if (face < 2) fz else fx
                if (abs(along) < 0.9f) continue
                val tx = if (face < 2) 0f else sign(fx); val tz = if (face < 2) sign(fz) else 0f
                val pos = if (face < 2) fl.z else fl.x
                val lo = if (face < 2) b.z0 else b.x0; val hi = if (face < 2) b.z1 else b.x1
                val room = if (along > 0) hi - pos else pos - lo
                if (pos < lo - 0.5f || pos > hi + 0.5f || room < 7.5f) continue
                val yw = atan2(tx, tz)
                // a parede está à esquerda ou à direita de quem corre?
                val left = -(nx * cos(yw) - nz * sin(yw)) > 0f
                val side = if (left) "Left" else "Right"
                val base = fl.y
                // posição junto à face, à distância em que os pés tocam a parede
                val k = 0.46f - d
                val x0 = fl.x + nx * k; val z0 = fl.z + nz * k
                attachHere(); g.audio.whoosh()
                val step = 3.88f
                go("T_Movement_WallRun_${side}_Start", To(x0 + tx * step, base + 0.55f, z0 + tz * step, yw), from = 0.05f, speed = 1.1f) {
                    var left0 = room - step * 2
                    fun end() = go("T_Movement_WallRun_${side}_End", To(x + tx * step + nx * 0.2f, base, z + tz * step + nz * 0.2f, yw), fade = 0.08f, speed = 1.1f) { finish(4.5f) }
                    fun loop() {
                        go("T_Movement_WallRun_${side}_Loop", To(x + tx * step, base + 0.55f, z + tz * step, yw), fade = 0.08f, speed = 1.1f) {
                            left0 -= step
                            if (left0 > step * 0.9f && (held(Btn.MANOBRA) || ahead() > 0.5f)) loop() else end()
                        }
                    }
                    if (left0 > step * 0.9f) loop() else end()
                }
                return true
            }
        }
        return false
    }
}
