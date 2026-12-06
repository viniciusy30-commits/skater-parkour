package com.skaterparkour.app

import android.content.res.AssetManager
import android.graphics.BitmapFactory
import android.opengl.GLES30.*
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Cenário feito por código (pista de dança, palco, piscina, torres, pontes, prédios ao fundo).
 * Arquivo "DMSH" v2 (little-endian): versão, nº de lotes; por lote: nome da textura (str; começa com "+" = soma luz, p.ex. feixes e água),
 * brilho (float), nº de vértices, nº de índices, vértices (x y z, nx ny nz, u v, r g b da luz já calculada = 11 floats) e índices (int32).
 * As texturas ficam em assets/g/t_<nome>.png. É só desenho: a colisão vem das caixas do nível.
 */
class DiscoMesh(am: AssetManager, path: String) {
    private class Batch(val vao: Int, val vbo: Int, val vbo2: Int, val ebo: Int, val tex: Int, val n: Int, val glow: Float, val add: Boolean, val anim: Int) {
        // blocos espaciais (tabela CHN2 no fim do arquivo): [início, quantidade] de índices, esfera [cx, cy, cz, raio] (raio < 0 = sempre desenha)
        // e faixa de distância [mín, máx) em metros (níveis de detalhe das cadeiras: lotes "chair_bistro@1..@3")
        var chI: IntArray? = null
        var chF: FloatArray? = null
    }
    private val planes = FloatArray(24)
    /** triângulos enviados à GPU no último quadro (para o medidor de desempenho) */
    @JvmField var trisDrawn = 0

    private val batches = ArrayList<Batch>()
    private val prog = Gl.Prog(VS, FS)
    private val t0 = System.nanoTime()
    private val am0 = am
    private var pathTex = 0

    // ---------- luzes de passo da pista contínua (v38) ----------
    // anel de até 16 pisadas: (x, z, instante, cor + 10*tipo); tipo 0 = passo, 1 = aterrissagem (onda maior)
    private val st = FloatArray(NSTEP * 4).also { for (i in 0 until NSTEP) it[i * 4 + 2] = -100f }
    private var stHead = 0
    private var stCol = 0
    private class Walker { var px = 0f; var py = 0f; var pz = 0f; var seen = 0L; var lx = 0f; var lz = 0f; var acc = 0f; var has = false; var air = false; var left = false; var dn = -10f }
    private val walkers = HashMap<Int, Walker>()
    private fun nowT(): Float = ((System.nanoTime() - t0) / 1e9).toFloat() % 600f

    // réplica exata do pal3 do shader (paleta de 4 cores), pra mandar a cor pronta por uniform
    private val palBuf = FloatArray(3)
    private val PALA = floatArrayOf(1f, .10f, .75f); private val PALB = floatArrayOf(.50f, .18f, 1f)
    private val PALC = floatArrayOf(.08f, .90f, 1f); private val PALD = floatArrayOf(.20f, .45f, 1f)
    private fun pal3cpu(x: Float): FloatArray {
        var v = (x - Math.floor(x.toDouble()).toFloat()) * 4f
        val c1: FloatArray; val c2: FloatArray; val f: Float
        when {
            v < 1f -> { c1 = PALA; c2 = PALB; f = v }
            v < 2f -> { c1 = PALB; c2 = PALC; f = v - 1f }
            v < 3f -> { c1 = PALC; c2 = PALD; f = v - 2f }
            else -> { c1 = PALD; c2 = PALA; f = v - 3f }
        }
        for (i in 0..2) palBuf[i] = c1[i] + (c2[i] - c1[i]) * f
        return palBuf
    }
    private fun addStep(x: Float, z: Float, type: Int) {
        val i = stHead; stHead = (stHead + 1) % NSTEP
        st[i * 4] = x; st[i * 4 + 1] = z; st[i * 4 + 2] = nowT(); st[i * 4 + 3] = (stCol % 6) + type * 10f
        stCol++
    }

    /**
     * Avisa onde alguém está pisando. Chame uma vez por quadro para cada personagem (id fixo por personagem).
     * Andando: uma pisada a cada STRIDE metros, alternando pé esquerdo/direito; ao aterrissar de um pulo: onda grande;
     * dançando (festa): uma pisada por batida no lugar.
     */
    fun feet(id: Int, x: Float, y: Float, z: Float, dancing: Boolean) {
        val w = walkers.getOrPut(id) { Walker() }
        w.px = x; w.py = y; w.pz = z; w.seen = System.nanoTime()
        val inXZ = x > -18.4f && x < 18.4f && z > -11.4f && z < 17.4f
        if (!inXZ || y < 11.8f || y > 16f) { w.has = false; w.air = false; return }
        if (y >= 12.62f) { w.air = true; w.has = false; return }                 // no ar (o piso fica em y = 12,3)
        if (w.air) { w.air = false; addStep(x, z, 1); w.has = true; w.lx = x; w.lz = z; w.acc = 0f; return }
        if (dancing) {
            val now = nowT()
            val gap = Audio.BEAT * (if (id == 0) 1f else 2f)
            if (now < w.dn || now - w.dn >= gap) { w.dn = now; w.left = !w.left; addStep(x + (if (w.left) -.30f else .30f), z, 0) }
            w.has = false; return
        }
        if (!w.has) { w.has = true; w.lx = x; w.lz = z; w.acc = STRIDE * .5f; return }
        val dx = x - w.lx; val dz = z - w.lz; val d = Math.sqrt((dx * dx + dz * dz).toDouble()).toFloat()
        w.lx = x; w.lz = z
        if (d > 3f) return                                                         // teletransporte
        w.acc += d
        if (w.acc >= STRIDE && d > 1e-4f) {
            w.acc -= STRIDE; w.left = !w.left
            val off = if (w.left) .15f else -.15f
            addStep(x + (-dz / d) * off, z + (dx / d) * off, 0)
        }
    }

    init {
        val bin = Bin(am.readAll(path))
        bin.magic("DMSH")
        bin.i()
        val nb = bin.i()
        for (k in 0 until nb) {
            var name = bin.str()
            val add = name.startsWith("+")
            if (add) name = name.substring(1)
            val glow = bin.f()
            val nv = bin.i(); val ni = bin.i()
            val vf = bin.floats(nv * 11)
            val ib = bin.ints(ni)
            val vao = IntArray(1); glGenVertexArrays(1, vao, 0); glBindVertexArray(vao[0])
            // a posição fica num buffer só dela: a GPU de celular (que divide a tela em blocos) lê só isso para decidir
            // onde cada triângulo cai, e lê o resto (normal, uv, luz) só para o que de fato aparece
            val pos = FloatArray(nv * 3); val rest = FloatArray(nv * 8)
            for (v in 0 until nv) {
                val s0 = v * 11
                pos[v * 3] = vf[s0]; pos[v * 3 + 1] = vf[s0 + 1]; pos[v * 3 + 2] = vf[s0 + 2]
                System.arraycopy(vf, s0 + 3, rest, v * 8, 8)
            }
            val vbo = Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(pos), pos.size * 4)
            glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, false, 12, 0)
            val vbo2 = Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(rest), rest.size * 4)
            glEnableVertexAttribArray(1); glVertexAttribPointer(1, 3, GL_FLOAT, false, 32, 0)
            glEnableVertexAttribArray(2); glVertexAttribPointer(2, 2, GL_FLOAT, false, 32, 12)
            glEnableVertexAttribArray(3); glVertexAttribPointer(3, 3, GL_FLOAT, false, 32, 20)
            val ibuf = ByteBuffer.allocateDirect(ni * 4).order(ByteOrder.nativeOrder())
            ibuf.asIntBuffer().put(ib); ibuf.position(0)
            val ebo = Gl.buffer(GL_ELEMENT_ARRAY_BUFFER, ibuf, ni * 4)
            glBindVertexArray(0)
            val anim = when {
                add && name.startsWith("pool") -> 12     // mancha de luz que passeia pela pista
                add && name.startsWith("beam") -> 6      // feixe do moving head (gira em torno do pivô)
                name.startsWith("mh") -> 5               // cabeça/lente do moving head
                name == "led_floor" -> 1                 // pista de dança animada (desenhada no shader; ver PISTA_CONTINUA)
                name.substringBefore('@') in setOf("chair_bistro", "stool_bar", "mesa_bistro") -> 16   // mobília preta: só o neon troca de cor (igual aos LEDs)
                name == "neon_path" -> 14                // tira de neon do caminho (bem clara)
                add && name.startsWith("halo") -> 15     // halo de luz do caminho (soma no chão)
                add && name.startsWith("jato") -> 19    // jatos de água neon do tanque da entrada (v72)
                add && name.startsWith("peixe") -> 20   // peixes e águas-vivas do aquário (v75b)
                name == "agua" -> 18                    // água do tanque da entrada: ondas, linhas de neon e anéis dos jatos (v72)
                name == "bola" -> 21                    // bola de balada sobre a pista: gira em torno do pivô (K) e faísca
                name == "wc_door" -> 26                  // folhas das portas do banheiro: giram na dobradiça, com mola (uDoor)
                name.startsWith("wc_") -> 25             // banheiro: luz branca, sem neon
                add && name == "scul" -> 27              // escultura do hall: brilho extra
                name == "espelho" -> 22                 // espelho do banheiro: reflexo do ambiente e do neon
                name == "porta" || name == "portan" -> 23   // portas que abrem quando o jogador chega perto (pivô K; sentido no UV)
                name == "luzwc" -> 24                   // painel de luz branca do banheiro (sempre aceso)
                name == "rdeck" -> 13                    // chão contínuo, desenhado no shader
                name == "rstage" -> 7                    // piso do palco com juntas pulsantes
                name == "screen_rmain" -> 8              // telão principal animado (NIGHT CITY)
                name == "screen_rlbb" -> 9               // telões laterais animados
                name == "screen_rrbb" -> 10
                name == "rspk" -> 11                     // caixas de som com LEDs pulsando
                name.startsWith("screen") || name.startsWith("holo") -> 3
                else -> 0
            }
            batches.add(Batch(vao[0], vbo, vbo2, ebo, loadTex(am, "g/t_${name.substringBefore('@')}.png"), ni, glow, add, anim))
        }
        if (bin.b.remaining() >= 8 && String(bin.bytes(4)) == "CHN2") {
            val nbt = bin.i()
            for (k in 0 until nbt) {
                val nc = bin.i()
                val ci = IntArray(nc * 2); val cf = FloatArray(nc * 6)
                for (c in 0 until nc) {
                    ci[c * 2] = bin.i(); ci[c * 2 + 1] = bin.i()
                    for (q in 0 until 6) cf[c * 6 + q] = bin.f()
                }
                if (k < batches.size) { batches[k].chI = ci; batches[k].chF = cf }
            }
        }
    }

    private fun loadTex(am: AssetManager, path: String): Int {
        val t = IntArray(1); glGenTextures(1, t, 0)
        glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, t[0])
        val bmp = am.open(path).use { BitmapFactory.decodeStream(it) }
        GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0)
        bmp.recycle()
        glGenerateMipmap(GL_TEXTURE_2D)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        return t[0]
    }

    /** mapa de distância ao caminho (g/t_path_df.png), na unidade de textura 1; sem o arquivo, vira "longe de tudo" */
    private fun loadPathTex(): Int {
        val t = IntArray(1); glGenTextures(1, t, 0)
        glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, t[0])
        try {
            val bmp = am0.open("g/t_path_df.png").use { BitmapFactory.decodeStream(it) }
            GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
        } catch (e: Exception) {
            val px = ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder()); px.put(byteArrayOf(-1, -1, -1, -1)); px.position(0)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, px)
        }
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glActiveTexture(GL_TEXTURE0)
        return t[0]
    }

    // ---------- portas do banheiro: folhas duplas com mola amortecida (id 0 = leste, 1 = oeste) ----------
    private val doorA = FloatArray(2); private val doorV = FloatArray(2); private var doorT = 0L
    private fun stepDoors() {
        val now = System.nanoTime()
        var dt = if (doorT == 0L) 0f else ((now - doorT) / 1e9).toFloat()
        doorT = now
        if (dt > .05f) dt = .05f
        for (d in 0..1) {
            val xc = if (d == 0) 7.2f else -7.2f
            var target = 0f
            for (w in walkers.values) {
                if (now - w.seen > 250_000_000L) continue
                if (w.py < 11.5f || w.py > 16.8f || w.pz < -47.9f || w.pz > -44.1f) continue
                val dx = w.px - xc; val ad = Math.abs(dx)
                if (ad > 1.5f) continue
                val push = if (dx < 0f) 1f else -1f                       // quem está do lado -x empurra a porta para +x
                val a = push * DOOR_OPEN * Math.min(1f, (1.5f - ad) * 1.1f)
                if (Math.abs(a) > Math.abs(target)) target = a
            }
            var rem = dt
            while (rem > 0f) {
                val h = Math.min(rem, .008f); rem -= h
                val acc = 42f * (target - doorA[d]) - 5.5f * doorV[d]
                doorV[d] += acc * h; doorA[d] += doorV[d] * h
            }
            if (doorA[d] > 1.9f) { doorA[d] = 1.9f; doorV[d] = 0f }
            if (doorA[d] < -1.9f) { doorA[d] = -1.9f; doorV[d] = 0f }
        }
    }

    // ---------- reflexo do espelho: FBO com a sala vista por uma câmera refletida no plano z = MIR_Z ----------
    private var refFbo = 0; private var refTex = 0; private var refDepth = 0; private var refW = 0; private var refH = 0
    private val tmpI = IntArray(4); private val doorBuf = FloatArray(2)
    private val mirM = FloatArray(16); private val vpM = FloatArray(16)
    private val identM = FloatArray(16).also { it[0] = 1f; it[5] = 1f; it[10] = 1f; it[15] = 1f }
    private fun freeRef() {
        if (refFbo != 0) glDeleteFramebuffers(1, intArrayOf(refFbo), 0)
        if (refTex != 0) glDeleteTextures(1, intArrayOf(refTex), 0)
        if (refDepth != 0) glDeleteRenderbuffers(1, intArrayOf(refDepth), 0)
        refFbo = 0; refTex = 0; refDepth = 0; refW = 0; refH = 0
    }
    private fun ensureRef(w: Int, h: Int): Boolean {
        if (refFbo != 0 && refW == w && refH == h) return true
        freeRef()
        val a = IntArray(1)
        glActiveTexture(GL_TEXTURE2)
        glGenTextures(1, a, 0); refTex = a[0]
        glBindTexture(GL_TEXTURE_2D, refTex)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, null)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glBindTexture(GL_TEXTURE_2D, 0)
        glActiveTexture(GL_TEXTURE0)
        glGenRenderbuffers(1, a, 0); refDepth = a[0]
        glBindRenderbuffer(GL_RENDERBUFFER, refDepth)
        glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT16, w, h)
        glGenFramebuffers(1, a, 0); refFbo = a[0]
        glBindFramebuffer(GL_FRAMEBUFFER, refFbo)
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, refTex, 0)
        glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, refDepth)
        val ok = glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE
        if (!ok) { freeRef(); return false }
        refW = w; refH = h
        return true
    }
    /** desenha a sala refletida no FBO; devolve false se não deu (aí o espelho usa o reflexo falso de antes) */
    private fun renderMirror(vp: FloatArray, ex: Float, ey: Float, ez: Float, beat: Float): Boolean {
        glGetIntegerv(GL_FRAMEBUFFER_BINDING, tmpI, 0); val prevFbo = tmpI[0]
        glGetIntegerv(GL_VIEWPORT, tmpI, 0); val vx = tmpI[0]; val vy = tmpI[1]; val vw = tmpI[2]; val vh = tmpI[3]
        val rw = Math.max(64, vw / 2); val rh = Math.max(64, vh / 2)
        val ok = ensureRef(rw, rh)
        if (!ok) { glBindFramebuffer(GL_FRAMEBUFFER, prevFbo); glViewport(vx, vy, vw, vh); return false }
        glBindFramebuffer(GL_FRAMEBUFFER, refFbo); glViewport(0, 0, rw, rh)
        glClearColor(.02f, .022f, .035f, 1f); glDepthMask(true); glDisable(GL_BLEND); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        java.util.Arrays.fill(mirM, 0f); mirM[0] = 1f; mirM[5] = 1f; mirM[10] = -1f; mirM[14] = 2f * MIR_Z; mirM[15] = 1f
        M.mul(vp, mirM, vpM)
        glUseProgram(prog.id)
        glUniformMatrix4fv(prog.u("uMir"), 1, false, mirM, 0)
        glUniform4f(prog.u("uClip"), 0f, 0f, -1f, MIR_Z)        // joga fora o que está atrás do espelho (z > MIR_Z)
        glUniform1f(prog.u("uRefl"), 1f); glUniform1f(prog.u("uHasRef"), 0f)
        glActiveTexture(GL_TEXTURE2); glBindTexture(GL_TEXTURE_2D, 0); glActiveTexture(GL_TEXTURE0)
        drawPass(vpM, vp, ex, ey, 2f * MIR_Z - ez, ez, beat, true)
        glBindFramebuffer(GL_FRAMEBUFFER, prevFbo); glViewport(vx, vy, vw, vh)
        glUniformMatrix4fv(prog.u("uMir"), 1, false, identM, 0)
        glUniform1f(prog.u("uRefl"), 0f)
        return true
    }

    fun draw(vp: FloatArray, ex: Float, ey: Float, ez: Float, beat: Float) {
        stepDoors()
        glUseProgram(prog.id)
        val inWc = Math.abs(ex) > 7.3f && Math.abs(ex) < 21.8f && ez > -55.5f && ez < MIR_Z - .15f && ey > 11.6f && ey < 17.2f
        var hasRef = false
        if (inWc) hasRef = try { renderMirror(vp, ex, ey, ez, beat) } catch (_: Throwable) { false }
        glUseProgram(prog.id)
        glUniformMatrix4fv(prog.u("uMir"), 1, false, identM, 0)
        glUniform4f(prog.u("uClip"), 0f, 0f, 0f, 1f); glUniform1f(prog.u("uRefl"), 0f)
        glUniform1f(prog.u("uHasRef"), if (hasRef) 1f else 0f)
        if (hasRef) {
            glActiveTexture(GL_TEXTURE2); glBindTexture(GL_TEXTURE_2D, refTex); glUniform1i(prog.u("uRef"), 2); glActiveTexture(GL_TEXTURE0)
            glGetIntegerv(GL_VIEWPORT, tmpI, 0); glUniform2f(prog.u("uRes"), tmpI[2].toFloat(), tmpI[3].toFloat())
        }
        drawPass(vp, vp, ex, ey, ez, ez, beat, false)
    }

    /** um passe de desenho. vpCull = matriz usada para escolher os blocos visíveis; eye* = olho (no passe refletido, o olho refletido) */
    private fun drawPass(vpCull: FloatArray, vp: FloatArray, ex: Float, ey: Float, ez: Float, realEz: Float, beat: Float, mirror: Boolean) {
        glUniformMatrix4fv(prog.u("uVP"), 1, false, vp, 0)
        glUniform3f(prog.u("uEye"), ex, ey, ez)
        glUniform1f(prog.u("uBeat"), beat)
        doorBuf[0] = doorA[0]; doorBuf[1] = doorA[1]; glUniform1fv(prog.u("uDoor"), 2, doorBuf, 0)
        val tm = ((System.nanoTime() - t0) / 1e9).toFloat() % 600f
        glUniform1f(prog.u("uTime"), tm)
        // a cor neon do instante (pal3) é igual pra tela toda: calcula 1x aqui em vez de por pixel no FS
        val pu1 = pal3cpu(tm * .12f); glUniform3f(prog.u("uPal"), pu1[0], pu1[1], pu1[2])
        val pu2 = pal3cpu(tm * .1f); glUniform3f(prog.u("uPalB"), pu2[0], pu2[1], pu2[2])
        glUniform1i(prog.u("uTex"), 0)
        if (pathTex == 0) pathTex = loadPathTex()
        glActiveTexture(GL_TEXTURE1); glBindTexture(GL_TEXTURE_2D, pathTex); glUniform1i(prog.u("uPath"), 1)
        glUniform4fv(prog.u("uSt"), NSTEP, st, 0)
        glUniform1i(prog.u("uPista"), if (PISTA_CONTINUA) 1 else 0)
        glActiveTexture(GL_TEXTURE0)
        // planos do frustum (esq, dir, baixo, cima, perto, longe) a partir da matriz view*projeção (coluna por coluna)
        val vq = vpCull
        for (q in 0 until 6) {
            val row = q / 2; val sg = if (q % 2 == 0) 1f else -1f
            var pa = vq[3] + sg * vq[row]; var pb = vq[7] + sg * vq[4 + row]; var pc = vq[11] + sg * vq[8 + row]; var pd = vq[15] + sg * vq[12 + row]
            val l = Math.sqrt((pa * pa + pb * pb + pc * pc).toDouble()).toFloat().coerceAtLeast(1e-6f)
            pa /= l; pb /= l; pc /= l; pd /= l
            planes[q * 4] = pa; planes[q * 4 + 1] = pb; planes[q * 4 + 2] = pc; planes[q * 4 + 3] = pd
        }
        var blend = false
        var tris = 0
        val inRoom = ex > 39.5f && ex < 77.5f && ey > 11.5f && ey < 16.4f && ez > -19.8f && ez < 19.8f     // dentro da sala sob a piscina
        for (b in batches) {
            if (inRoom && (b.anim == 5 || b.anim == 6)) continue       // as luzes do palco não aparecem lá dentro
            if (mirror && b.anim == 22) continue                       // o próprio espelho não aparece no reflexo
            if (b.add && !blend) { glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); glDepthMask(false); blend = true }
            glBindTexture(GL_TEXTURE_2D, b.tex)
            glUniform1f(prog.u("uGlow"), b.glow)
            glUniform1f(prog.u("uAdd"), if (b.add) 1f else 0f)
            glUniform1i(prog.u("uAnim"), b.anim)
            glBindVertexArray(b.vao)
            val ci = b.chI; val cf = b.chF
            if (ci == null || cf == null) { glDrawElements(GL_TRIANGLES, b.n, GL_UNSIGNED_INT, 0); tris += b.n / 3; continue }
            // só desenha os blocos que aparecem na tela; blocos vizinhos visíveis viram uma chamada só
            var rs = -1; var re = 0
            for (c in 0 until ci.size / 2) {
                val r = cf[c * 6 + 3]
                var vis = true
                val d0 = cf[c * 6 + 4]; val d1 = cf[c * 6 + 5]
                if (d1 < 1e29f || d0 > 0f) {                 // nível de detalhe: só o bloco da faixa de distância certa
                    val ddx = cf[c * 6] - ex; val ddy = cf[c * 6 + 1] - ey; val ddz = cf[c * 6 + 2] - ez
                    val d2 = ddx * ddx + ddy * ddy + ddz * ddz
                    if (d2 < d0 * d0 || d2 >= d1 * d1) vis = false
                }
                if (vis && r >= 0f) {
                    val cx = cf[c * 6]; val cy = cf[c * 6 + 1]; val cz = cf[c * 6 + 2]
                    for (q in 0 until 6) {
                        val o = q * 4
                        if (planes[o] * cx + planes[o + 1] * cy + planes[o + 2] * cz + planes[o + 3] < -r) { vis = false; break }
                    }
                }
                if (vis) {
                    val a0 = ci[c * 2]; val n0 = ci[c * 2 + 1]
                    tris += n0 / 3
                    if (rs >= 0 && a0 == re) re += n0
                    else {
                        if (rs >= 0) glDrawElements(GL_TRIANGLES, re - rs, GL_UNSIGNED_INT, rs * 4)
                        rs = a0; re = a0 + n0
                    }
                }
            }
            if (rs >= 0) glDrawElements(GL_TRIANGLES, re - rs, GL_UNSIGNED_INT, rs * 4)
        }
        if (!mirror) trisDrawn = tris
        if (blend) { glDisable(GL_BLEND); glDepthMask(true) }
        glBindVertexArray(0)
    }

    fun release() {
        freeRef()
        if (pathTex != 0) { glDeleteTextures(1, intArrayOf(pathTex), 0); pathTex = 0 }
        for (b in batches) {
            glDeleteVertexArrays(1, intArrayOf(b.vao), 0)
            glDeleteBuffers(3, intArrayOf(b.vbo, b.vbo2, b.ebo), 0)
            glDeleteTextures(1, intArrayOf(b.tex), 0)
        }
        batches.clear()
    }

    companion object {
        /**
         * PONTO DE BACKUP da pista de dança: true = pista contínua que acende a cada passo (v38);
         * false = pista antiga de placas quadradas brilhantes (v37). O shader antigo continua inteiro neste arquivo.
         */
        const val PISTA_CONTINUA = true
        const val NSTEP = 16
        const val DOOR_OPEN = 1.6f      // abertura máxima das portas do banheiro (rad)
        const val MIR_Z = -40.42f       // plano dos espelhos dos banheiros
        const val STRIDE = 0.85f      // metros entre uma pisada e a próxima
        const val VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec2 T;layout(location=3)in vec3 K;uniform mat4 uVP;uniform float uTime;uniform vec3 uEye;uniform int uAnim;uniform mat4 uMir;uniform float uDoor[2];out vec3 w,n,k;out vec2 t;
vec3 mh(vec3 r,float pan,float tilt){float cp=cos(pan),sp=sin(pan),ct=cos(tilt),st=sin(tilt);
 r=vec3(cp*r.x+sp*r.z,r.y,-sp*r.x+cp*r.z);return vec3(r.x,ct*r.y-st*r.z,st*r.y+ct*r.z);}
float h1(float x){return fract(sin(x*12.9898+1.7)*43758.5453);}
void main(){vec3 p=P;vec3 nn=N;vec3 kk=K;
 if(uAnim==5||uAnim==6){
  float ph=K.x*.61+K.z*.37;
  float pan=sin(uTime*(.55+.25*fract(ph*.37))+ph)*.60;
  float tilt=sin(uTime*(.80+.2*fract(ph*.53))+ph*1.7)*.32;
  p=K+mh(P-K,pan,tilt);nn=mh(N,pan,tilt);kk=vec3(.60);
 }
 if(uAnim==12){
  float ph=K.x*.37+K.z*.53;
  p.x=P.x+sin(uTime*(.45+.2*fract(ph))+ph)*7.;p.z=P.z+cos(uTime*(.38+.2*fract(ph*1.3))+ph*1.7)*6.;kk=vec3(.6);
 }
 if(uAnim==20){
  // v77: bichos do aquário — N = sementes, K = (tipo: 0 peixe, 1 água-viva, 2 bolha, 3 peixe grande; número; grupo), P = centro da base
  float kind=K.x;float fid=K.y;float grp=K.z;
  vec2 cc=T*2.-1.;vec3 tv;vec3 sd;vec3 upv;vec3 pos;
  vec3 kv=vec3(kind,grp*.173+N.y*.2,fid);
  if(kind<.5||kind>2.5){
   bool big=kind>2.5;
   float g1=h1(grp*3.1+kind),g2=h1(grp*5.7+kind),g3=h1(grp*7.3+kind),g4=h1(grp*11.9+kind);
   float dirn=g3>.5?1.:-1.;
   float rad=(big?.9+1.2*g1:.5+1.75*g1)+(N.y-.5)*(big?.1:.55);
   rad*=1.+.12*sin(uTime*.3+g2*20.);
   float wv=(big?.12+.12*g2:.22+.32*g2)*dirn;
   float a=uTime*wv+g3*6.283+(N.x-.5)*(big?0.:.9);
   float yy=(big?.9+2.6*g4:.5+3.3*g4)+(N.z-.5)*(big?0.:.8)+.22*sin(uTime*1.1+fid*1.7);
   pos=P+vec3(cos(a)*rad,yy,sin(a)*rad);
   vec3 tg=vec3(-sin(a),0.,cos(a))*dirn;
   tv=normalize(uEye-pos);
   sd=normalize(tg-tv*dot(tg,tv)+vec3(1e-4));upv=normalize(cross(sd,tv));
   float sz=big?(.62+.15*N.x):(.15+.13*N.y);
   p=pos+sd*cc.x*sz*1.5+upv*cc.y*sz*.75;
  }else if(kind<1.5){
   float rad=.3+1.3*N.y;float a=uTime*.12*(N.z>.5?1.:-1.)+N.z*43.;
   float yy=.7+2.8*(.5+.5*sin(uTime*.22+N.x*30.));
   pos=P+vec3(cos(a)*rad,yy,sin(a)*rad);
   tv=normalize(uEye-pos);
   sd=normalize(cross(vec3(0.,1.,0.),tv)+vec3(1e-4));
   float pl=1.+.14*sin(uTime*2.6+N.z*30.);
   float sz=.34+.2*N.x;
   p=pos+sd*cc.x*sz*pl*.9+vec3(0.,1.,0.)*cc.y*sz*1.1;
  }else{
   float rr=2.3*sqrt(N.x);float ba=N.y*6.283;float sp=.22+.3*N.z;
   float ph=fract(uTime*sp+N.x*7.);
   pos=P+vec3(cos(ba)*rr+sin(uTime*2.+N.y*30.)*.07,.1+ph*4.4,sin(ba)*rr);
   tv=normalize(uEye-pos);
   sd=normalize(cross(vec3(0.,1.,0.),tv)+vec3(1e-4));
   float sz=.035+.05*N.y;
   p=pos+sd*cc.x*sz+vec3(0.,1.,0.)*cc.y*sz;
   kv=vec3(kind,ph,N.x);
  }
  kk=kv;
 }
 if(uAnim==21){
  // bola de balada: gira sem parar em torno do pivô K (centro da bola); a normal gira junto p/ os brilhos varrerem
  float a=uTime*.5;
  p=K+mh(P-K,a,0.);nn=mh(N,a,0.);
 }
 if(uAnim==26){
  // folha da porta do banheiro: K = (x do pivô, número da porta, z do pivô); o ângulo vem da mola calculada no app (uDoor)
  float a=uDoor[int(K.y+.5)]*(T.x>1.5?-1.:1.);
  vec3 pv=vec3(K.x,P.y,K.z);p=pv+mh(P-pv,a,0.);nn=mh(N,a,0.);
 }
 if(uAnim==23){
  // porta que abre sozinha: gira na dobradiça (pivô K) conforme a distância do jogador (uEye);
  // o sentido de abertura vem no UV (T.x > 1.5 = sentido contrário)
  float d=distance(uEye.xz,K.xz);
  float op=1.-smoothstep(1.15,2.1,d);
  float a=op*1.75*(T.x>1.5?-1.:1.);
  p=K+mh(P-K,a,0.);nn=mh(N,a,0.);
 }
 if(uAnim==19){
  // v75: gotas de verdade — cada quad é uma gota que sobe e cai numa parábola (N = sementes, K.x = número do jato)
  float jid=K.x;
  float hm=(1.7+.9*fract(jid*.37))*(.88+.12*sin(uTime*1.3+jid*1.9));
  float vy=sqrt(2.*9.8*hm)*(.9+.2*N.y);
  float per=2.*vy/9.8*(.92+.16*N.z);
  float ph=fract(uTime/per+N.x);
  float tt=ph*per;
  float ang=N.y*43.7+jid*2.1;float sp=(.12+.55*N.z*N.z)*(.6+.8*N.x);
  vec3 vel=vec3(cos(ang)*sp,vy-9.8*tt,sin(ang)*sp);
  vec3 pos=P+vec3(cos(ang)*sp*tt,vy*tt-4.9*tt*tt,sin(ang)*sp*tt);
  vec3 tv=normalize(uEye-pos);vec3 sd=normalize(vel);
  vec3 sdr=normalize(cross(sd,tv)+vec3(1e-5));
  float ln=.05+.016*length(vel);float wd=.028+.02*N.z;
  vec2 cc=T*2.-1.;
  p=pos+sdr*cc.x*wd+sd*cc.y*ln;
  kk=vec3(jid,ph,N.x);
 }
 w=p;n=nn;t=T;k=kk;gl_Position=uVP*(uMir*vec4(p,1.));}"""
        const val FS = """in vec3 w,n,k;in vec2 t;uniform sampler2D uTex,uPath;uniform vec3 uEye;uniform float uBeat,uGlow,uAdd,uTime;uniform int uAnim,uPista;uniform vec4 uSt[16];uniform vec3 uPal,uPalB;uniform vec4 uClip;uniform float uRefl,uHasRef;uniform sampler2D uRef;uniform vec2 uRes;out vec4 o;
float ss(float a,float b,float x){float k=clamp((x-a)/(b-a),0.,1.);return k*k*(3.-2.*k);}
float hash21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(hash21(i),hash21(i+vec2(1.,0.)),f.x),mix(hash21(i+vec2(0.,1.)),hash21(i+vec2(1.,1.)),f.x),f.y);}
vec3 pal3(float x){x=fract(x)*4.;vec3 a=vec3(1.,.10,.75),b=vec3(.50,.18,1.),c=vec3(.08,.90,1.),d=vec3(.20,.45,1.);
 return x<1.?mix(a,b,x):(x<2.?mix(b,c,x-1.):(x<3.?mix(c,d,x-2.):mix(d,a,x-3.)));}

vec3 grade(vec3 c){
 vec3 a=c*(2.51*c+.03)/(c*(2.43*c+.59)+.14);
 c=mix(c,clamp(a,0.,1.5),.55);
 float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,1.18);
 return c+(hash21(gl_FragCoord.xy+fract(uTime))-.5)/255.;}
vec3 scrMain(vec3 c,vec2 t,float tm,float bt){
 vec2 p=vec2(t.x,1.-t.y);float asp=2.667;float hz=.40;
 vec3 top=mix(vec3(.04,.0,.16),vec3(.16,.0,.38),.5+.5*sin(tm*.3));
 vec3 mid=mix(vec3(.50,.04,.55),vec3(.22,.10,.85),.5+.5*sin(tm*.2+1.));
 vec3 hor=vec3(1.,.42,.22);
 float sy=clamp((p.y-hz)/(1.-hz),0.,1.);
 vec3 col=mix(hor,mix(mid,top,ss(0.,1.,sy)),ss(0.,.55,sy));
 vec2 sg=floor(vec2(p.x*asp,p.y)*70.);float sh=hash21(sg);
 col+=step(.985,sh)*(.5+.5*sin(tm*3.+sh*50.))*step(hz+.12,p.y)*.8;
 vec2 sc=vec2(.5*asp,hz+.22+.02*sin(tm*.8));
 vec2 d=vec2(p.x*asp,p.y)-sc;float R=.30*(1.+.025*bt+.015*sin(tm*2.));float sd=length(d);
 float sunm=ss(R,R-.012,sd);
 float stripes=d.y<0.?mix(1.,step(0.,sin(d.y*55.+tm*2.)),ss(0.,-.25,d.y)):1.;
 vec3 suncol=mix(vec3(1.,.20,.60),vec3(1.,.92,.30),ss(-R,R,d.y));
 col=mix(col,suncol,sunm*stripes);
 col+=vec3(1.,.40,.70)*exp(-sd*5.)*.35*(1.+bt*.5);
 float mt=hz+.05+.05*sin(p.x*asp*5.+1.)+.03*sin(p.x*asp*13.);
 if(p.y<mt&&p.y>hz) col=vec3(.05,0.,.12)+vec3(1.,.2,.8)*ss(.012,0.,mt-p.y)*.9;
 if(p.y<=hz){
  float dy=hz-p.y;float z=.12/max(dy,.002);
  float gx=(p.x-.5)*asp*z*.9;float gz=z-tm*1.2;
  float lx=min(fract(gx),1.-fract(gx));float lz=min(fract(gz),1.-fract(gz));
  float ln=max(ss(.05*z*.35,0.,lx),ss(.07,0.,lz))*clamp(dy*7.,0.,1.);
  vec3 lc=mix(vec3(1.,.2,.9),vec3(.1,.95,1.),.5+.5*sin(tm*.8+p.x*4.));
  col=mix(vec3(.10,0.,.20)+hor*.10*exp(-dy*14.),lc,ln*.9);
 }
 float nb=64.;float bi=floor(p.x*nb);float bx=fract(p.x*nb);
 float hh=.05+.20*(.5+.5*sin(tm*3.1+bi*.7+sin(tm*1.3+bi*.31)*2.))*(.75+.25*bt);
 float inb=step(.12,bx)*step(bx,.88)*step(p.y,hh);
 float alt=step(.5,fract(bi*.5+floor(tm*1.5)*.5));
 vec3 bc=mix(vec3(1.,.15,.85),vec3(.10,.95,1.),alt);
 bc*=.65+.55*ss(0.,hh,p.y);
 col=mix(col,bc*1.25,inb);
 float tx=c.r;float gw=c.g;
 float sw=exp(-pow((p.x-fract(tm*.22)*1.7+.35)*7.,2.));
 vec3 tc=mix(vec3(1.),pal3(p.x*.9+tm*.15),.55)+sw*1.2;
 float flick=.92+.08*sin(tm*23.)*step(.97,fract(tm*.4));
 col+=pal3(p.x*.9+tm*.15)*gw*(.55+.25*sin(tm*2.)+.3*bt);
 col=mix(col,tc*flick,tx);
 float sc2=sin(p.y*500.)*.03;
 return col*(1.+sc2)*(.95+.1*bt);
}
vec3 scrSide(vec3 c,vec2 t,float tm,float bt,vec3 c1,vec3 c2){
 vec2 p=vec2(t.x,1.-t.y);
 vec3 col=mix(vec3(.03,0.,.12),c1*.24,1.-p.y)+c2*.05*sin(p.y*30.-tm*2.);
 vec2 q=(p-vec2(.5,.74))*vec2(1.,2.25);float r=length(q);float a=atan(q.y,q.x);
 float pu=.5+.5*sin(tm*2.2);
 float r1=ss(.028,0.,abs(r-.36));
 float ticks=step(.0,sin(a*24.+tm*1.2))*ss(.058,.05,abs(r-.45))*step(.40,r);
 float arc=step(0.,sin(a*3.-tm*2.1))*ss(.022,0.,abs(r-.27));
 float arc2=step(0.,sin(a*2.+tm*1.6))*ss(.02,0.,abs(r-.20-.02*pu));
 float core=ss(.10+.03*pu,.06,r);
 col+=c1*r1*1.2+c2*ticks*.9+c2*arc*1.3+c1*arc2*1.1+vec3(1.)*core*(.8+.4*bt)+c1*exp(-r*5.)*.25*(1.+pu);
 float nb=14.;float bi=floor(p.x*nb);float bx=fract(p.x*nb);
 float hh=.05+.20*(.5+.5*sin(tm*3.+bi*.9+sin(tm*1.7+bi)*1.5))*(.75+.25*bt);
 float inb=step(.14,bx)*step(bx,.86)*step(p.y,hh);
 float alt=step(.5,fract(bi*.5+floor(tm*1.6)*.5));
 vec3 bc=mix(c1,c2,alt)*(.7+.5*ss(0.,hh,p.y));
 col=mix(col,bc*1.3,inb);
 float sw=exp(-pow((p.y-fract(tm*.3)*1.5+.25)*9.,2.));
 col+=c1*c.b*(.45+.35*pu);
 col=mix(col,vec3(1.)+sw,c.r);
 col=mix(col,mix(c2,vec3(1.),.35)*(1.+.4*pu),c.g);
 float e=min(min(p.x*4.,(1.-p.x)*4.),min(p.y*9.,(1.-p.y)*9.));
 col+=c1*(1.-ss(.08,.16,e))*(.8+.5*pu);
 return col*(.95+.1*bt);
}
vec3 stepCol(float i){i=mod(i,6.);
 return i<1.?vec3(.08,.90,1.):(i<2.?vec3(1.,.10,.75):(i<3.?vec3(.55,.22,1.):(i<4.?vec3(1.,.78,.12):(i<5.?vec3(.15,1.,.45):vec3(1.,.35,.15)))));}
float ln1(float d,float wd,float aa){return 1.-smoothstep(wd-aa,wd+aa,d);}
// luz suave ao redor do caminho, na cor que o neon estiver agora (só perto do chão do térreo; uPath = distância ao caminho / 8 m)
vec3 pathLight(vec3 p,float lum){
 vec2 q=(p.xz+60.)/120.;
 if(p.y>16.||q.x<0.||q.x>1.||q.y<0.||q.y>1.) return vec3(0.);
 float d=textureLod(uPath,q,0.).r*8.;
 float att=exp(-d*.85)*exp(-max(p.y-12.,0.)*.55)*(1.-ss(5.,8.,d));
 return uPal*att*(.05+2.2*lum);}
// v75: soma de 4 ondas da água original da piscina do jogo (mesma da Gfx.WATER_FS)
vec2 wgw(vec2 p,float t){
 vec2 d1=vec2(.8,.6),d2=vec2(-.5,.86),d3=vec2(.2,-.98),d4=vec2(-.9,-.4);
 return d1*cos(dot(p,d1)*2.1+t*1.3)*.042+d2*cos(dot(p,d2)*3.4-t*1.7)*.04+d3*cos(dot(p,d3)*6.3+t*2.4)*.038+d4*cos(dot(p,d4)*11.+t*3.1)*.033;}
void main(){
 if(uRefl>.5&&dot(w,uClip.xyz)+uClip.w<0.) discard;
 vec3 c=texture(uTex,t).rgb;
 vec3 em=vec3(0.);
 float hM=step(abs(w.x),7.)*step(-56.,w.z)*step(w.z,-40.)*step(w.y,17.7)*step(11.5,w.y);
 float dist=length(uEye-w);
 float fog=ss(90.,300.,dist)*.7;
 vec3 fc=vec3(.035,.032,.045);
 if(uAdd>.5){
  if(uAnim==27){float dd=length(w.xz-vec2(0.,-49.5));float fl=(w.y<12.3)?exp(-dd*.45)*.6:.55;float pp=.60+.30*uBeat+.12*sin(uTime*1.9+w.y*1.7);o=vec4(mix(uPal,vec3(1.),.3)*pp*fl*(1.-fog),1.);return;}
  if(uAnim==12){o=vec4(c*(.75+.8*uBeat+.25*sin(uTime*5.+w.x*.7)),1.);return;}
  if(uAnim==15){float hp=.88+.14*sin(uTime*1.4+w.x*.3+w.z*.25)+.30*uBeat;float lm=dot(c,vec3(.3,.59,.11));o=vec4(uPal*lm*1.25*hp*.4*(1.-fog),1.);return;}
  if(uAnim==20){
   vec2 cc=t*2.-1.;vec3 col=vec3(0.);
   if(k.x>1.5&&k.x<2.5){
    float r=length(cc);float ring=ss(.62,.9,r)*(1.-ss(.9,1.,r));float hl=1.-ss(.0,.28,length(cc-vec2(-.35,.35)));
    float fa=ss(0.,.05,k.y)*(1.-ss(.85,1.,k.y));
    col=(vec3(.5,.9,1.)*ring*.9+vec3(1.)*hl*.9+vec3(.1,.3,.4)*(1.-ss(.0,.9,r))*.15)*fa;
   }else if(k.x>.5&&k.x<1.5){
    float bell=(1.-ss(.80,1.,length(vec2(cc.x/.75,(cc.y-.35)/.55))))*step(-.12,cc.y);
    float tn=abs(fract(cc.x*3.+sin(cc.y*8.-uTime*3.+k.z)*.3)-.5);
    float tent=(1.-ss(.05,.14,tn))*step(cc.y,-.1)*(1.-ss(-.95,-.1,cc.y))*step(-.95,cc.y)*step(abs(cc.x),.8);
    vec3 jc=mix(pal3(k.y*.9+k.z*.21+uTime*.05),vec3(1.),.25);
    col=jc*(bell*(.5+.6*ss(-.1,.9,cc.y))+tent*.55)*1.2;
   }else{
    bool big=k.x>2.5;
    float wig=sin(uTime*(big?5.:9.)+k.z*5.)*.14*max(-cc.x,0.);
    float d=length(vec2((cc.x-.2)/.68,cc.y/.34));
    float body=1.-ss(.82,1.,d);
    float rim=ss(.55,.95,d)*body;
    float st=.5+.5*sin(cc.x*17.+k.z*2.);
    vec3 c1=pal3(k.y);vec3 c2=pal3(k.y+.38);
    vec3 bc=mix(c1,c2,clamp(cc.y*1.4+.5,0.,1.))*(.55+.45*ss(.3,.7,st));
    float fh=.28+.40*max(1.-abs(cc.x-.05)*2.8,0.);
    float dors=(1.-ss(fh-.05,fh,cc.y))*ss(.2,.26,cc.y)*step(abs(cc.x-.05),.36);
    float fh2=.26+.22*max(1.-abs(cc.x+.05)*3.,0.);
    float vent=(1.-ss(fh2-.05,fh2,-cc.y))*ss(.2,.26,-cc.y)*step(abs(cc.x+.05),.3);
    float spr=.10+max(-cc.x-.42,0.)*(big?1.1:.9);
    float tl=step(-1.,cc.x)*step(cc.x,-.40)*(1.-ss(spr-.06,spr,abs(cc.y-wig)));
    tl*=1.-.7*exp(-pow((cc.y-wig)*7.,2.))*ss(-.78,-.52,cc.x);
    float eye=1.-ss(.0,.08,length(cc-vec2(.62,.10)));
    float halo=exp(-max(d-1.,0.)*4.)*(1.-body);
    col=bc*body*1.1+c1*rim*1.3+vec3(1.)*rim*.25+c2*(dors*.8+vent*.6+tl*.9)+vec3(1.)*eye*1.6+c1*halo*.25;
   }
   o=vec4(col*(1.-fog)*(.9+.3*uBeat),1.);return;}
  if(uAnim==19){
   vec2 cc=t*2.-1.;float rr=length(cc);
   float soft=1.-ss(.25,1.,rr);
   float life=k.y;
   float fade=ss(0.,.05,life)*(1.-ss(.80,1.,life));
   vec3 jc=mix(pal3(uTime*.14+k.x*.17+life*.35),vec3(1.),.30+.5*(1.-life)*soft);
   o=vec4(jc*soft*soft*fade*1.15*(.85+.5*uBeat)*(1.-fog),1.);return;}
  float pu=.30+.30*(.5+.5*sin(uTime*1.7+w.x*.4+w.z*.3));
  vec3 tint=vec3(.8+.2*sin(uTime*.9+w.x*.2),.8+.2*sin(uTime*1.1+1.),.8+.2*sin(uTime*.7+2.));
  float boost=(uAnim==6)?1.6*(.85+.25*sin(t.y*24.-uTime*5.+w.x)):1.;
  o=vec4(c*tint*pu*boost*(.8+.3*uBeat)*(1.-fog),1.);return;}
   if(uAnim==18){
    vec2 p=w.xz;float tm=uTime;
    vec2 g=wgw(p*1.25,tm)*1.5;
    float ring=0.;
    float u=abs(w.x)-22.85;float cc=2.4*(floor(u/2.4)+.5);
    float dd=length(vec2(u-cc,w.z-38.3));
    float rg=sin(dd*10.-tm*5.)*exp(-dd*1.1)*.5+.5*exp(-dd*3.);
    g+=normalize(vec2(u-cc,w.z-38.3)+vec2(1e-4))*rg*.06;
    vec3 nrm=normalize(vec3(-g.x,1.,-g.y));vec3 v=normalize(w-uEye);
    float fres=.03+.97*pow(1.-clamp(dot(-v,nrm),0.,1.),5.);
    vec3 r=reflect(v,nrm);r.y=abs(r.y);
    vec3 sky=mix(vec3(.34,.15,.07),vec3(.02,.04,.062),smoothstep(.02,.4,r.y));
    float az=atan(r.z,r.x);float kx=az*14.+vn(p*7.+tm*.5)*.55;float sps=smoothstep(.66,.9,vn(vec2(kx,0.)));
    vec3 scn=mix(vec3(.1,.85,1.),vec3(1.,.12,.14),step(.5,hash21(vec2(floor(kx*.5),3.))));
    vec3 refl=sky*1.3+scn*sps*(.8+.25*uBeat)*(1.-smoothstep(.25,.8,r.y));
    // fundo raso com cáusticas, como a piscina do jogo
    float c1=abs(sin(p.x*1.9+tm*.33+sin(p.y*1.3+tm*.6)*1.5)),c2=abs(sin(p.y*2.7-tm*.27+sin(p.x*1.1-tm*.5)*1.6));
    float ca=pow(max(1.-c1,0.),6.)*.7+pow(max(1.-c2,0.),6.)*.7;
    vec3 body=mix(vec3(.05,.55,.68),vec3(.01,.1,.3),.35)+vec3(.45,.95,1.)*ca*.30;
    vec3 L=normalize(vec3(-.35,.55,.6));float spec=pow(max(dot(reflect(v,nrm),L),0.),150.);
    vec3 col=mix(body,refl,fres)+spec*vec3(1.,.82,.6)*1.2;
    // veias de neon suaves por cima (mesmo estilo da água neon do jogo)
    float f1=vn(p*.5+g*2.4+vec2(tm*.05,-tm*.035));float f2=vn(p*1.1-vec2(tm*.045,tm*.06)+f1*1.8);
    float v1=1.-abs(f1*2.-1.);float v2=1.-abs(f2*2.-1.);
    col+=pal3(tm*.10+p.x*.03)*(pow(v1,10.)*.5+pow(v2,13.)*.35)*(.7+.35*uBeat)*(1.-.4*fres);
    col+=pal3(tm*.15+cc*.1)*max(rg,0.)*.35*(.8+.4*uBeat);
    float ex=min(min(t.x,1.-t.x)*23.66,min(t.y,1.-t.y)*2.96);
    col+=pal3(tm*.10+p.x*.03)*exp(-ex*5.)*.45;
    o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==13){
  vec2 p=w.xz;
  float n1=vn(p*.35)*.6+vn(p*.9+7.)*.3+vn(p*2.7+3.)*.1;
  vec3 base=mix(vec3(.042,.042,.050),vec3(.090,.088,.100),n1);
  base*=.86+.28*vn(p*7.)*vn(p*19.+4.);
  vec2 q=max(abs(p-vec2(0.,3.))-vec2(18.,14.),0.);float dd=length(q);
  vec2 q2=max(abs(p-vec2(0.,-24.5))-vec2(21.,10.),0.);float ds=length(q2);
  float dm=min(dd,ds);
  float ang=atan(p.y,p.x);
  vec3 sc=pal3(dm*.045-uTime*.12+ang*.15+.08*vn(p*.2));
  float spill=exp(-dm*.17);
  float wave=.5+.5*sin(dm*.85-uTime*2.4);
  float rings=pow(wave,6.)*exp(-dm*.12);
  vec3 vd=normalize(uEye-w);
  float graze=pow(1.-clamp(vd.y,0.,1.),3.);
  float fr=fract(dm*.2);float dl=min(fr,1.-fr)/.2;
  float ln=exp(-dl*dl/.012)*exp(-dm*.045)*step(.5,dm);
  float cs=vn(p*.45+vec2(uTime*.3,-uTime*.2))*vn(p*.8-vec2(uTime*.25,uTime*.15));
  vec3 col=base;
  col+=sc*spill*(.22+.15*uBeat);
  col+=pal3(p.x*.03+uTime*.08)*cs*cs*.20*(.25+.75*spill);
  col+=sc*graze*(.05+.08*vn(p*.15+uTime*.1))*(.4+spill);
  col+=vec3(.5,.6,1.)*hash21(floor(p*45.))*.008;
  col+=sc*exp(-dm*.55)*(.07+.05*uBeat);
  col+=pathLight(w,dot(base,vec3(.3,.59,.11)));
  col=col*(1.+hM*1.7)+vec3(.02,.03,.05)*hM;
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==16&&max(c.r,max(c.g,c.b))>.6){
  float pp=1.+.12*sin(uTime*2.1+w.x*.5+w.z*.5)+.30*uBeat;
  o=vec4(grade(mix(uPal*1.35*pp,fc,fog*.6)),1.);return;}
 if(uAnim==14){
  float pp=1.+.12*sin(uTime*2.1+w.x*.5+w.z*.5)+.30*uBeat;
  o=vec4(grade(mix(uPal*1.35*pp,fc,fog*.6)),1.);return;}
 if(uAnim==21){
  // bola de balada: espelhinhos com difusa suave + dois especulares fortes que cintilam (a normal gira no VS)
  vec3 Nn=normalize(n);vec3 Vv=normalize(uEye-w);
  vec3 L1=normalize(vec3(.4,.8,.35));vec3 L2=normalize(vec3(-.55,.5,-.45));
  float dif=.40+.60*max(dot(Nn,L1),0.);
  float sp1=pow(max(dot(reflect(-L1,Nn),Vv),0.),70.)*2.6;
  float sp2=pow(max(dot(reflect(-L2,Nn),Vv),0.),90.)*2.0;
  float tw=.55+.45*sin(uTime*6.+(Nn.x*31.+Nn.y*47.+Nn.z*59.));
  vec3 col=c*dif+(sp1+sp2)*tw+uPalB*c*.22;
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==22&&uHasRef>.5){
  // espelho de verdade: a sala foi desenhada por uma câmera refletida (passe anterior) e a imagem entra aqui pela posição na tela
  vec3 rc=texture(uRef,gl_FragCoord.xy/uRes).rgb;
  float dg=(t.x*1.3+t.y*.8);float shn=smoothstep(.0,.03,.5+.5*sin(dg*14.-uTime*.5)-.97)*.5;
  float ed=min(min(t.x,1.-t.x)*8.,min(t.y,1.-t.y)*4.);
  vec3 col=rc*.94+vec3(.012,.018,.026)+vec3(.55,.62,.7)*(.06*shn+.07*(1.-smoothstep(0.,.25,ed)));
  o=vec4(col,1.);return;}
 if(uAnim==25||uAnim==26){
  // banheiro: luz branca de verdade (nada de neon), porcelana e metal com brilho
  vec3 Nn=normalize(n);vec3 Vv=normalize(uEye-w);vec3 L=normalize(vec3(.2,.95,.25));
  float dif=.74+.26*max(dot(Nn,L),0.)+.10*Nn.y;
  vec3 cc=(uAnim==26)?c*1.15:c*k;
  vec3 col=cc*dif;
  vec3 H=normalize(L+Vv);
  col+=vec3(pow(max(dot(Nn,H),0.),48.)*uGlow*.55+pow(1.-max(dot(Nn,Vv),0.),3.)*uGlow*.10);
  col*=1.12;
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==22){
  // espelho do banheiro: reflete o ambiente (céu escuro + faixas de neon, como a água da piscina) e o brilho das luzes
  vec3 Nn=normalize(n);vec3 Vv=normalize(uEye-w);vec3 R=reflect(-Vv,Nn);R.y=abs(R.y)*.55+.3;
  float az=atan(R.z,R.x);
  vec3 env=mix(vec3(.04,.05,.08),vec3(.14,.17,.24),R.y);
  env+=pal3(az*1.4+2.)*pow(max(0.,sin(az*6.+R.y*8.)),5.)*.55;
  float fres=pow(1.-max(dot(Nn,Vv),0.),2.);
  float sp=pow(max(dot(R,normalize(vec3(.25,.85,.45))),0.),140.)*2.4;
  vec3 col=c*.3+env*(.30+.70*fres)+sp;
  o=vec4(grade(mix(col,fc,fog*.55)),1.);return;}
 if(uAnim==23){
  // porta (cabine = fosca, uGlow 0; entrada neon = brilha, uGlow 1)
  vec3 Nn=normalize(n);vec3 Vv=normalize(uEye-w);
  float dif=.42+.58*max(dot(Nn,normalize(vec3(.3,.8,.4))),0.);
  float sp=pow(max(dot(reflect(-normalize(vec3(.3,.8,.4)),Nn),Vv),0.),40.)*.5;
  vec3 col=c*dif+sp+uGlow*c*(.85+.25*uBeat);
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==24){
  // painel de luz branca do banheiro: sempre aceso
  o=vec4(grade(mix(c*(1.2+.08*uBeat),fc,fog*.6)),1.);return;}
 if(uAnim==1&&uPista==1){
  // pista contínua escura: placas de 1 m apagadas; a placa sob o pé acende (borda, brilho interno, centro quente) e apaga devagar
  vec2 p=w.xz;float tm=uTime;
  vec2 id=floor(p);vec2 f=fract(p);
  vec2 d=abs(f-.5)*2.;float edge=max(d.x,d.y);
  float aa=max(fwidth(p.x),fwidth(p.y));
  float fg=1.-ss(.08,.30,aa);
  float seam=ss(.93,.975,edge);
  float h=hash21(id);
  vec3 col=vec3(.011,.012,.026)+vec3(.005,.006,.014)*h;
  col+=vec3(.025,.030,.055)*(1.-ss(0.,.9,edge))*.5*(1.-seam);
  col+=pal3(id.x*.05+id.y*.04-tm*.05)*ss(.80,.90,edge)*(1.-seam)*(.035+.02*uBeat)*fg;
  col=mix(col,vec3(.004,.004,.012),seam*.9);
  vec3 wash=pal3(id.x*.05+id.y*.04-tm*.06+.25*vn(p*.25+vec2(tm*.1,-tm*.08)));
  col+=wash*(.12+.09*uBeat)*(.60+.40*sin(tm*1.3+h*6.2832))*(1.-seam);
  vec3 lit=vec3(0.);
  for(int i=0;i<16;i++){
   vec4 s=uSt[i];float dt=tm-s.z;
   if(dt<0.||dt>2.7) continue;
   float ty=floor(s.w/10.+.01);float ci=s.w-ty*10.;
   vec2 dc=id-floor(s.xy);
   float cd=max(abs(dc.x),abs(dc.y));
   float k=cd<.5?1.:((ty>.5&&cd<1.5)?.45:0.);
   if(k<=0.) continue;
   vec3 c1=stepCol(ci);
   float fade=exp(-dt*1.7)*(1.-ss(1.7,2.7,dt))*ss(0.,.05,dt);
   float flash=1.+1.1*exp(-dt*9.);
   float body=.30+.70*(1.-ss(0.,.95,edge));
   float frame=ss(.70,.80,edge)*(1.-ss(.90,.95,edge));
   float inner=ss(.05,0.,abs(edge-.56))*.45;
   float core=exp(-dot(d,d)*2.6)*exp(-dt*5.);
   float hl=ss(.12,0.,abs((f.x+f.y)-.70))*.12;
   lit+=(c1*(body*.62+frame*1.0+inner)+mix(c1,vec3(1.),.7)*core*.8+vec3(.9,.95,1.)*hl)*fade*flash*k*(1.-seam);
   lit+=c1*exp(-length(p-s.xy)*1.8)*.07*fade*k*(1.-fg*0.);
  }
  col+=lit;
  vec3 vd=normalize(uEye-w);
  float fr=pow(1.-clamp(vd.y,0.,1.),3.);
  col+=vec3(.30,.22,.60)*fr*.05+lit*fr*.25;
  vec2 qq=abs(p-vec2(0.,3.))-vec2(18.,14.);float sd=max(qq.x,qq.y);
  col+=pal3(atan(p.y-3.,p.x)*.16+tm*.10)*exp(sd*2.6)*.035;
  col*=1.+.06*uBeat;
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim==1){
  // pista de dança: placas de LED de 1 m, ondas e padrões que se alternam, juntas escuras e aro brilhante
  vec2 g=vec2(t.x*36.,t.y*28.);
  vec2 id=floor(g);vec2 f=fract(g);
  vec2 cI=id+.5-vec2(18.,14.);
  float ring=max(abs(cI.x),abs(cI.y));
  float rad=length(cI);
  float h=hash21(id);
  float tm=uTime;
  float w1=.5+.5*sin(ring*.85-tm*2.4);
  float w2=.5+.5*sin(rad*.9-tm*1.9+sin(atan(cI.y,cI.x)*3.+tm*.6)*1.2);
  float w3=(.5+.5*sin((cI.x+cI.y)*.55+tm*1.7))*(.5+.5*sin((cI.x-cI.y)*.45-tm*1.3));
  float mA=.5+.5*sin(tm*.35);float mB=.5+.5*sin(tm*.23+2.);
  float pat=mix(mix(w1,w2,mA),w3,mB*.7);
  float blink=ss(.93,.995,.5+.5*sin(tm*2.3+h*40.));
  float hue=ring*.06-tm*.16+pat*.40+h*.03;
  vec3 base=pal3(hue);
  float inten=.14+.95*pat*sqrt(pat)+.40*blink+.10*uBeat;
  vec2 d=abs(f-.5)*2.;
  float edge=max(d.x,d.y);
  float inner=1.-ss(.45,.95,edge);
  float seam=ss(.90,.97,edge);
  float core=1.-ss(0.,.80,length(d)*.7071);
  float frame=ss(.60,.68,edge)*(1.-ss(.76,.82,edge));
  float well=ss(.80,.86,edge)*(1.-seam);
  vec3 col=base*inten*(.20+.60*core+.30*inner);
  col+=base*frame*(.55+1.0*pat+.5*uBeat)*1.15;
  col+=vec3(1.)*frame*blink*.45;
  col*=1.-well*.55;
  float hl=ss(.10,.0,abs((f.x+f.y)-.62-.12*sin(tm*.5+h*6.)))*.16*inner;
  col+=vec3(.8,.9,1.)*hl*(.4+pat);
  col+=vec3(1.)*core*core*blink*.35;
  col=mix(col,vec3(.008,.008,.025),seam*.94);
  float cen=1.-ss(1.5,2.6,ring);
  col+=cen*pal3(tm*.2+h*.3)*(.25+.35*sin(tm*3.+h*6.))*(1.-seam);
  float ro=(1.-ss(0.,.5,abs(ring-8.)))*(1.-seam);
  col+=ro*vec3(.9,.95,1.)*.35*(.5+.5*sin(tm*2.+rad*.5));
  vec3 vd=normalize(uEye-w);
  float fr=pow(1.-clamp(vd.y,0.,1.),3.);
  col+=vec3(.55,.40,.95)*fr*.25;
  col+=vec3(.25,.35,.45)*pow(max(0.,sin(w.x*.30+w.z*.20-tm*.8)),24.)*.35;
  col*=1.+.30*uBeat;
  o=vec4(grade(mix(col,fc,fog*.6)),1.);return;}
 if(uAnim>=8&&uAnim<=10){
  vec3 sc;
  if(uAnim==8) sc=scrMain(c,t,uTime,uBeat);
  else if(uAnim==9) sc=scrSide(c,t,uTime,uBeat,vec3(.10,.95,1.),vec3(1.,.20,.85));
  else sc=scrSide(c,t,uTime,uBeat,vec3(1.,.20,.85),vec3(.10,.95,1.));
  o=vec4(mix(sc,fc,fog*.6),1.);return;}
 if(uAnim==11){
  vec2 id=floor(t);vec2 q=fract(t);
  float ph=hash21(id)*6.2832;
  float pl=.5+.5*sin(uTime*3.2+ph);
  float pz=clamp(pl*.7+uBeat*.6,0.,1.);
  vec3 lc=pal3(hash21(id+3.)*.5+uTime*.08);
  float dc1=length(q-vec2(.5,.289)),dc2=length(q-vec2(.5,.711));
  float ring=max(ss(.016,0.,abs(dc1-.205)),ss(.016,0.,abs(dc2-.205)));
  float cap=max(ss(.05,.0,dc1),ss(.05,.0,dc2));
  float be=min(min(q.x,1.-q.x),min(q.y,1.-q.y));
  float border=ss(.012,.0,abs(be-.045));
  float meter=step(.93,q.x)*step(.12,q.y)*step(q.y,.12+.76*pz)*step(.5,fract(q.y*22.))*step(q.x,.965);
  em=lc*(ring*(.35+1.1*pz)+cap*(.25+.9*pz)+border*(.30+.7*pz))+mix(vec3(.1,.95,1.),vec3(1.,.2,.85),q.y)*meter*1.2;
 }
 if(uAnim==7){
  vec2 g=w.xz/2.;vec2 id=floor(g);vec2 f=fract(g);float h=hash21(id);
  float wave=.5+.5*sin(w.z*.35-uTime*2.4+abs(w.x)*.12);
  vec3 base=pal3(id.x*.045+id.y*.035-uTime*.12);
  float e=max(abs(f.x-.5),abs(f.y-.5))*2.;
  float inner=1.-ss(.55,.92,e);
  float rim=ss(.78,.93,e)*(1.-ss(.95,.995,e));
  float tw=ss(.85,1.,.5+.5*sin(uTime*2.+h*40.));
  vec2 qs=max(abs(w.xz-vec2(0.,-24.5))-vec2(21.,10.),0.);float zs=1.-ss(0.,5.,length(qs));
  em=base*(.06+.50*wave*wave+.22*uBeat+.35*tw)*(.30+.70*inner)+base*rim*(.25+.9*wave+.4*uBeat);
  em=em*(1.+.60*zs)+base*zs*(.10+.06*uBeat);
  float r=length(w.xz-vec2(0.,-24.5));
  float bnd=min(fract(r*.22-uTime*.30),1.-fract(r*.22-uTime*.30));
  em+=pal3(r*.03-uTime*.2)*ss(.06,0.,bnd)*exp(-r*.07)*1.5;
  float seam=ss(.20,.55,c.g-c.r);
  em+=vec3(.05,.8,1.)*seam*(.25+.6*wave);
 }
 vec3 nn=normalize(n);
 vec3 vd0=normalize(uEye-w);
 if(uAnim==0||uAnim==7){
  float lum=dot(c,vec3(.3,.59,.11));vec3 dpx=dFdx(w),dpy=dFdy(w);float dlx=dFdx(lum),dly=dFdy(lum);
  vec3 r1=cross(dpy,nn),r2=cross(nn,dpx);float det=dot(dpx,r1);
  if(abs(det)>1e-9){vec3 g=sign(det)*(dlx*r1+dly*r2);nn=normalize(abs(det)*nn-.22*g);}
 }
 vec3 l=normalize(vec3(.35,.72,-.6));
 float sun=max(dot(nn,l),0.);
 float mx=max(c.r,max(c.g,c.b)),mn=min(c.r,min(c.g,c.b));
 float sat=(mx-mn)/max(mx,.001);
 float gl=ss(.5,.85,mx)*ss(.25,.6,sat)*uGlow;
 vec3 lit=c*(k*.80+.05*sun);
 vec3 col=mix(lit,c*1.2,gl);
 {
  float mxs=smoothstep(.15,.7,mx);
  vec3 hv=normalize(l+vd0);
  col+=vec3(.65,.75,1.)*pow(max(dot(nn,hv),0.),40.)*(.15+.5*mxs)*.18;
  vec3 l2=normalize(vec3(-.4,.5,.8));
  col+=pal3(uTime*.1+w.x*.02)*pow(max(dot(nn,normalize(l2+vd0)),0.),24.)*(.1+.3*mxs)*(.4+.4*uBeat)*.2;
  float h12=w.y-12.;
  if(abs(nn.y)<.5&&h12>-.1) col*=mix(.68,1.,smoothstep(0.,1.6,h12));
 }
 if(uAnim==3) col*=.85+.25*sin(uTime*2.2+t.y*9.+w.x*.3);
 if(uAnim==5){float lens=step(.5,uGlow);col=mix(col,c*1.6*(.8+.4*sin(uTime*6.)),lens);}
 col*=1.+.15*uBeat*gl;
 col+=em;
 col+=pathLight(w,dot(c,vec3(.299,.587,.114))*(1.-gl));
 {
  vec3 vd2=vd0;
  float fres=pow(1.-clamp(dot(nn,vd2),0.,1.),3.);
  col+=pal3(w.x*.02+w.y*.03-uTime*.1)*fres*.04*(.6+.6*uBeat);
  if(uAnim==7){
   float up=ss(.7,.95,nn.y);
   vec3 rf=reflect(-vd2,nn);
   float graze=pow(1.-clamp(vd2.y,0.,1.),2.);
   float pat2=pow(max(0.,sin(rf.x*6.+uTime*.7)*sin(rf.z*5.-uTime*.5)),2.);
   col+=pal3(rf.x*.35+rf.z*.25+uTime*.05)*(.25+.75*pat2)*up*graze*.22*(.7+.5*uBeat);
  }
  if(dist>8.){
   float hzf=exp(-max(w.y-12.,0.)*.10)*ss(8.,110.,dist);
   col+=pal3(w.x*.01+w.z*.008+uTime*.05)*hzf*(.012+.03*uBeat);
  }
 }
 col*=1.+hM*.4;
 col=mix(col,fc,fog);
 o=vec4(grade(col),1.);}"""
    }
}
