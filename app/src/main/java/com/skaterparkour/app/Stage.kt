package com.skaterparkour.app

import kotlin.math.*

/**
 * Motor dos movimentos do pacote de travessia: o clipe toca "no lugar" e o personagem anda exatamente pelo root
 * da animação. Cada trecho pode ter um destino (x, altura, z, giro): a diferença entre onde a animação terminaria e
 * o destino é distribuída suavemente ao longo do trecho, para mãos e pés caírem no obstáculo certo.
 */
open class Stage(val g: Game) {
    val tracks = HashMap<String, MTrack>()

    fun loadTracks(bytes: ByteArray) {
        val r = Bin(bytes); r.magic("NDK1")
        repeat(r.i()) { val name = r.str(); val n = r.i(); tracks[name] = MTrack(name, n, false, r.floats(n * 4)) }
    }
    fun has(n: String) = tracks.containsKey(n) && g.P.f.has(n)
    fun dur(n: String) = (tracks[n]!!.n - 1) / 30f

    /** destino de um trecho */
    class To(val x: Float, val y: Float, val z: Float, val yaw: Float = Float.NaN)

    // posição "lógica" do personagem (a visível soma o resto da transição de entrada)
    var x = 0f; var y = 0f; var z = 0f; var yaw = 0f
    private var ox = 0f; private var oy = 0f; private var oz = 0f; private var oyaw = 0f; private var oT = 1f; private var oDur = 0.25f

    private class Seg(val clip: String, val from: Float, val to: Float, val loop: Boolean, val free: Boolean) {
        var x0 = 0f; var y0 = 0f; var z0 = 0f; var yaw0 = 0f
        var cx = 0f; var cy = 0f; var cz = 0f; var cyaw = 0f
        var then: (() -> Unit)? = null; var tick: ((Float) -> Unit)? = null; var age = 0f
    }
    private var seg: Seg? = null
    private val r0 = FloatArray(4); private val r1 = FloatArray(4)

    val active get() = g.P.st == St.STAGE
    var hint = ""; var camOff = 0f; var camFollow = true

    // botões apertados durante um movimento (consumidos pelo roteiro)
    private var jumpAt = -9f; private var crouchAt = -9f; private var trickAt = -9f
    fun press(b: Btn) { when (b) { Btn.PULAR -> jumpAt = g.t; Btn.AGACHAR -> crouchAt = g.t; Btn.MANOBRA -> trickAt = g.t; else -> {} } }
    fun jumpHit(): Boolean { val v = g.t - jumpAt < 0.3f; if (v) jumpAt = -9f; return v }
    fun crouchHit(): Boolean { val v = g.t - crouchAt < 0.3f; if (v) crouchAt = -9f; return v }
    fun held(b: Btn) = g.input.held[b.ordinal]

    /** direção do analógico na tela: -1, 0, 1 */
    fun dx(): Int = if (g.input.stickX > 0.45f) 1 else if (g.input.stickX < -0.45f) -1 else 0
    fun dy(): Int = if (g.input.stickY > 0.45f) 1 else if (g.input.stickY < -0.45f) -1 else 0
    /** quanto o analógico aponta para a frente do personagem (relativo à câmera): 1 frente, -1 trás */
    fun ahead(): Float { val m = min(1f, hypot(g.input.stickX, g.input.stickY)); if (m < 0.35f) return 0f
        return cos(M.angDiff(g.camFwd() - atan2(g.input.stickX, g.input.stickY), yaw)) }
    /** analógico para o lado do personagem: +1 esquerda, -1 direita */
    fun sideways(): Float { val m = min(1f, hypot(g.input.stickX, g.input.stickY)); if (m < 0.35f) return 0f
        return sin(M.angDiff(g.camFwd() - atan2(g.input.stickX, g.input.stickY), yaw)) }

    /** entra no modo de movimento; a diferença para o ponto de partida some em [blend] segundos */
    fun attach(ax: Float, ay: Float, az: Float, ayaw: Float, blend: Float = 0.25f) {
        val f = g.P.f
        if (!active) { g.stageEnter(); seg = null; jumpAt = -9f; crouchAt = -9f; camOff = 0f; camFollow = true; hint = "" }
        x = ax; y = ay; z = az; yaw = ayaw
        ox = f.x - ax; oy = f.y - ay; oz = f.z - az; oyaw = M.angDiff(f.yaw, ayaw); oT = 0f; oDur = max(0.01f, blend)
    }
    /** começa de onde o personagem está */
    fun attachHere() { val f = g.P.f; attach(f.x, f.y, f.z, f.yaw, 0.01f) }

    /** onde o root do clipe estaria no tempo [at], partindo do ponto atual no tempo [from] */
    fun predict(clip: String, from: Float = 0f, at: Float = dur(clip), out: FloatArray = FloatArray(4)): FloatArray {
        val tr = tracks[clip]!!
        tr.at(from, r0); tr.at(at, r1)
        val dx = r1[0] - r0[0]; val dz = r1[2] - r0[2]
        val a = -r0[3]
        val lx = cos(a) * dx + sin(a) * dz; val lz = -sin(a) * dx + cos(a) * dz
        out[0] = x + cos(yaw) * lx + sin(yaw) * lz
        out[1] = y + r1[1] - r0[1]
        out[2] = z - sin(yaw) * lx + cos(yaw) * lz
        out[3] = yaw + r1[3] - r0[3]
        return out
    }

    /** toca um trecho uma vez (pode ser de trás para frente, com from > to) e chama [then] no fim */
    fun go(clip: String, to: To? = null, from: Float = 0f, end: Float = -1f, speed: Float = 1.15f, fade: Float = 0.18f,
           free: Boolean = false, tick: ((Float) -> Unit)? = null, then: () -> Unit) {
        if (!has(clip)) { finish(0f); return }
        val e = if (end < 0f) dur(clip) else end
        val s = Seg(clip, from, e, false, free)
        s.x0 = x; s.y0 = y; s.z0 = z; s.yaw0 = yaw; s.then = then; s.tick = tick
        if (to != null) {
            val p = predict(clip, from, e)
            s.cx = to.x - p[0]; s.cy = to.y - p[1]; s.cz = to.z - p[2]
            s.cyaw = if (to.yaw.isNaN()) 0f else M.angDiff(to.yaw, p[3])
        }
        seg = s
        g.used.add(clip)
        g.P.f.play(clip, fade, false, if (e < from) -speed else speed, from)
    }

    /** ciclo parado (ou queda): fica tocando até o [tick] decidir outra coisa */
    fun idle(clip: String, fade: Float = 0.22f, speed: Float = 1f, tick: (Float) -> Unit) {
        if (!has(clip)) { finish(0f); return }
        val s = Seg(clip, 0f, dur(clip), true, false)
        s.x0 = x; s.y0 = y; s.z0 = z; s.yaw0 = yaw; s.tick = tick
        seg = s; g.used.add(clip)
        if (g.P.f.name != clip) g.P.f.play(clip, fade, true, speed)
    }

    /** devolve o controle à movimentação normal */
    fun finish(speed: Float) {
        seg = null; hint = ""
        g.stageExit(speed)
    }

    /** queda livre até o chão, com aterrissagem */
    fun fall(clip: String = "T_Movement_Jump_InPlace_Loop", v0: Float = 0f, forward: Float = 0f, after: (() -> Unit)? = null) {
        var v = v0; var fell = 0f
        hint = ""
        idle(clip, 0.2f) { dt ->
            v -= 9f * dt; y += v * dt; fell -= v * dt
            x += sin(yaw) * forward * dt; z += cos(yaw) * forward * dt
            val gr = Arena.ground(x, z, y - v * dt)
            Arena.push(x, y, z, pushTmp); x = pushTmp[0]; z = pushTmp[1]
            if (v < 0f && y <= gr) {
                y = gr
                if (fell > 2.2f) g.shake = max(g.shake, 0.55f)
                if (after != null) after() else go("T_Movement_Jump_InPlace_Landing", To(x, y, z), speed = 1.2f, fade = 0.08f) { finish(0f) }
            }
        }
    }
    private val pushTmp = FloatArray(2)

    /** chamado a cada quadro, depois de a animação avançar */
    fun place(dt: Float) {
        val s = seg ?: return
        val f = g.P.f
        s.age += dt
        if (!s.loop) {
            val rev = s.to < s.from
            if (f.name == s.clip && ((!rev && f.time >= s.to) || (rev && f.time <= s.to))) f.time = s.to
            val t = f.time
            val p = predictFrom(s, t)
            val prog = if (abs(s.to - s.from) < 1e-3f) 1f else M.clamp((t - s.from) / (s.to - s.from), 0f, 1f)
            val a = M.smooth(prog)
            if (s.free) {
                // manobra solta: anda pelo root, mas respeita paredes e beiradas
                val nx = p[0]; val nz = p[2]
                Arena.push(nx, y, nz, pushTmp); x = pushTmp[0]; z = pushTmp[1]
                s.x0 += x - nx; s.z0 += z - nz
                yaw = p[3]
                val gr = Arena.ground(x, z, s.y0 + 0.2f)
                if (gr < s.y0 - 0.5f) { y = p[1]; apply(dt); g.stageFall(); seg = null; return }
                y = gr + max(0f, p[1] - s.y0)
            } else { x = p[0] + s.cx * a; y = p[1] + s.cy * a; z = p[2] + s.cz * a; yaw = p[3] + s.cyaw * a }
            s.tick?.invoke(dt)
            if (seg === s && f.time == s.to) s.then?.invoke()
        } else s.tick?.invoke(dt)
        apply(dt)
    }

    private fun predictFrom(s: Seg, t: Float): FloatArray {
        val kx = x; val ky = y; val kz = z; val kw = yaw
        x = s.x0; y = s.y0; z = s.z0; yaw = s.yaw0
        predict(s.clip, s.from, t, pt)
        x = kx; y = ky; z = kz; yaw = kw
        return pt
    }
    private val pt = FloatArray(4)

    private fun apply(dt: Float) {
        if (!active) return
        val f = g.P.f
        oT = min(oDur, oT + dt)
        val k = 1f - M.smooth(oT / oDur)
        f.x = x + ox * k; f.y = y + oy * k; f.z = z + oz * k; f.yaw = yaw + oyaw * k
    }
}
