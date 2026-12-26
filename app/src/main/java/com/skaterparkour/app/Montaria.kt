package com.skaterparkour.app

import kotlin.math.*

/** Montar, cavalgar e descer. As animações do cavaleiro vêm de tools/unicornio/montaria.py. Roda na thread do GL. */
class Montaria(private val g: Game, private val us: Unicornios) {
    enum class Fase { NAO, SUBINDO, MONTADO, DESCENDO }
    @Volatile var fase = Fase.NAO; private set
    @Volatile var podeMontar = false; private set
    val ativo get() = fase != Fase.NAO
    val voando get() = fase != Fase.NAO && u?.voando == true
    /** montado, com as patas em chão firme */
    val podeDescer get() = fase == Fase.MONTADO && u?.noChaoSolido == true
    private var decolagens = 0; private var pousos = 0
    private var segurava = false

    private var u: Unicornio? = null
    private var perto: Unicornio? = null
    private var t = 0f
    private var direita = false
    private var pedeDescer = false
    private var clipe = ""
    private var erroX = 0f; private var erroZ = 0f
    private val sela = FloatArray(4)
    private var peso = 0f
    private val pivo = FloatArray(3)

    fun montar() {
        val c = perto ?: return
        if (fase != Fase.NAO || !c.podeSerMontado) return
        val p = g.P; val f = p.f
        u = c; c.segurar()
        if (c.sonda == null) c.sonda = Fighter(Skel(f.skel.md, f.skel.anims), false)
        decolagens = c.decolagens; pousos = c.pousos; segurava = false
        g.pararVoo()
        // sobe pelo lado em que o jogador está
        direita = cos(c.yaw) * (f.x - c.x) - sin(c.yaw) * (f.z - c.z) < 0f
        val lx = if (direita) -LADO_X else LADO_X
        val sx = c.x + cos(c.yaw) * lx + sin(c.yaw) * LADO_Z
        val sz = c.z - sin(c.yaw) * lx + cos(c.yaw) * LADO_Z
        erroX = f.x - sx; erroZ = f.z - sz
        p.st = St.LOCO; p.spd = 0f; f.vx = 0f; f.vy = 0f; f.vz = 0f
        f.aimW = 0f; f.leanW.fill(0f)
        virarPose(f, c.yaw)
        f.x = c.x + erroX; f.z = c.z + erroZ; f.y = c.y
        clipe = ""; tocar(f, if (direita) "Mont_Subir_D" else "Mont_Subir", .3f, false)
        f.ajuste = { sk -> assentar(sk) }
        fase = Fase.SUBINDO; t = 0f; peso = 0f; pedeDescer = false
    }

    fun descer() { if (podeDescer) pedeDescer = true }
    fun pousar() { if (fase == Fase.MONTADO) u?.pousar() }
    fun alternarVoo() { if (fase == Fase.MONTADO && !pedeDescer) u?.alternarVoo() }
    fun pular() { if (fase == Fase.MONTADO && !pedeDescer) u?.pular() }
    fun empinar() { if (fase == Fase.MONTADO && !pedeDescer) u?.empinar() }

    /** direção e força do analógico, já no mundo */
    fun comandar(forca: Float, rumo: Float, sobe: Boolean, desce: Boolean) {
        val ok = fase == Fase.MONTADO && !pedeDescer
        // um PULAR que já vinha apertado de antes de montar não conta
        if (!sobe) segurava = true
        u?.comandar(if (ok) forca else 0f, rumo, ok && sobe && segurava, ok && desce)
    }

    fun tick(dt: Float, chao: Float) {
        val p = g.P; val f = p.f
        val c = u
        if (c == null) {
            perto = null
            if (p.st == St.LOCO && f.skel.anims["Mont_Subir"] != null)
                perto = us.todos.filter { it.podeSerMontado && abs(it.y - chao) < 1.2f && hypot(it.x - f.x, it.z - f.z) < 2.4f }.minByOrNull { hypot(it.x - f.x, it.z - f.z) }
            podeMontar = perto != null
            return
        }
        podeMontar = false
        t += dt
        p.st = St.LOCO; p.spd = 0f; f.vx = 0f; f.vy = 0f; f.vz = 0f
        f.x = c.x; f.z = c.z; f.y = c.y; f.yaw = c.yaw
        if (c.decolagens != decolagens) {
            decolagens = c.decolagens; g.audio.whoosh(); g.audio.perfect()
            g.aviso("ASAS DE ARCO-ÍRIS", 0xffffa6f0.toInt())
        }
        if (c.pousos != pousos) { pousos = c.pousos; g.audio.whoosh() }
        when (fase) {
            Fase.SUBINDO -> {
                val dur = f.clip?.dur ?: 1.7f
                val k = 1f - M.smooth(t / .4f)
                f.x += erroX * k; f.z += erroZ * k
                peso = M.smooth((t / dur - .4f) / .6f)
                if (t >= dur) { fase = Fase.MONTADO; t = 0f; peso = 1f }
            }
            Fase.MONTADO -> {
                peso = 1f
                // a câmera acompanha as curvas, a não ser que o jogador esteja olhando em volta
                if (c.v > .5f && !c.subindo && !g.arrastandoCamera) {
                    val rel = M.angDiff(c.yaw + PI.toFloat(), g.camYaw)
                    if (abs(rel) < 2.4f) g.camYaw += rel * min(1f, dt * 1.4f * min(1f, c.v / 4f))
                }
                if (pedeDescer && !c.noChaoSolido) pedeDescer = false
                if (pedeDescer && c.v < .1f && !c.pulando && !c.empinandoMontado) {
                    fase = Fase.DESCENDO; t = 0f
                    escolherLado(c)
                    tocar(f, if (direita) "Mont_Descer_D" else "Mont_Descer", .25f, false)
                } else when {
                    c.pulando -> tocar(f, "Mont_Pulo", .15f, false, .8f / max(.3f, c.duracaoPulo))
                    c.empinandoMontado -> tocar(f, "Mont_Empinar", .2f, false)
                    c.voando && c.subindo -> tocar(f, "Mont_Trote", .35f, true, 1.25f)
                    c.v > 6.2f -> tocar(f, "Mont_Galope", .3f, true, (c.v / 8.5f).coerceIn(.8f, 1.15f))
                    c.v > 3.2f -> tocar(f, "Mont_Trote", .35f, true, (c.v / 5f).coerceIn(.8f, 1.3f) * 1.4f)
                    else -> tocar(f, "Mont_Sentado", .4f, true, 1f + c.v * .5f)
                }
            }
            Fase.DESCENDO -> {
                val dur = f.clip?.dur ?: 1.45f
                peso = 1f - M.smooth(t / dur / .6f)
                if (t >= dur) terminar(c)
            }
            Fase.NAO -> Unit
        }
    }

    private fun terminar(c: Unicornio) {
        val f = g.P.f
        val lx = if (direita) -LADO_X else LADO_X
        virarPose(f, c.yaw + (if (direita) PI.toFloat() else -PI.toFloat()) / 2f)
        f.x = c.x + cos(c.yaw) * lx + sin(c.yaw) * LADO_Z
        f.z = c.z - sin(c.yaw) * lx + cos(c.yaw) * LADO_Z
        Casa.prender(f)       // nunca desce para dentro de uma parede ou para fora da plataforma
        f.y = Casa.altura(f.x, f.z, c.y).let { if (it > c.y - 1.2f) it else c.y }
        f.ajuste = null
        f.play("GS_Stand_Idle_Loop", .25f, loop = true)
        c.soltar()
        u = null; fase = Fase.NAO
    }

    /** desce para o lado que tiver chão (o outro pode ser a beirada de uma plataforma) */
    private fun escolherLado(c: Unicornio) {
        fun temChao(dir: Boolean): Boolean {
            val lx = if (dir) -LADO_X else LADO_X
            val h = Casa.altura(c.x + cos(c.yaw) * lx, c.z - sin(c.yaw) * lx, c.y)
            return abs(h - c.y) < .6f
        }
        if (!temChao(direita) && temChao(!direita)) direita = !direita
    }

    private fun tocar(f: Fighter, nome: String, fade: Float, loop: Boolean, vel: Float = 1f) {
        if (nome != clipe) { clipe = nome; f.play(nome, fade, loop = loop, speed = vel) } else f.speed = vel
    }

    /** muda a direção do corpo sem a pose atual dar um tranco na transição */
    private fun virarPose(f: Fighter, yaw: Float) {
        val k = f.skel.anims.rnodes.indexOf(f.skel.hips)
        if (k >= 0) M.preRotY(f.yaw - yaw, f.out.r, k * 4)
        f.out.hips[0] = 0f; f.out.hips[2] = 0f
        f.yaw = yaw
    }

    /** prende o cavaleiro na sela, acompanhando o sobe e desce e o empinar do unicórnio */
    private fun assentar(sk: Skel) {
        val c = u ?: return
        if (peso <= 0f) return
        c.sela(sela)
        sk.shift(sela[0] * peso, sela[1] * peso, sela[2] * peso)
        pivo[0] = sela[0] * peso; pivo[1] = SENTADO_Y + sela[1] * peso; pivo[2] = SENTADO_Z + sela[2] * peso
        sk.rotate(-1, pivo, 1f, 0f, 0f, -sela[3] * .6f * peso)
        // no voo o cavaleiro inclina junto, em volta do mesmo ponto do bicho
        pivo[0] = 0f; pivo[1] = CENTRO_BICHO; pivo[2] = 0f
        sk.rotate(-1, pivo, 0f, 0f, 1f, -c.rolagem * peso)
        sk.rotate(-1, pivo, 1f, 0f, 0f, -c.arfagem * peso)
    }

    private companion object {
        const val LADO_X = .751f
        const val LADO_Z = .043f
        const val SENTADO_Y = 1.517f
        const val SENTADO_Z = .043f
        const val CENTRO_BICHO = 1.2f
    }
}
