package com.skaterparkour.app

import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

/**
 * Peixes do rio da casa: cardumes que sobem e descem o eixo [RioDados.EIXO] (lagoa do portal, túnel, canal e rio do sul),
 * batendo o rabo, e que fogem quando alguém mergulha perto. A malha é montada na CPU só para os peixes perto da câmera.
 */
class PeixesGfx {
    private val e = RioDados.EIXO
    private val n = e.size / 4
    private val comp = FloatArray(n).also { c -> for (i in 1 until n) c[i] = c[i - 1] + hypot(e[i * 4] - e[i * 4 - 4], e[i * 4 + 1] - e[i * 4 - 3]) }
    private val total = comp[n - 1]

    private class Peixe(val s0: Float, val vel: Float, val lado: Float, val fundura: Float, val tam: Float, val fase: Float, val tipo: Int)

    private val peixes = java.util.Random(77L).let { r ->
        val l = ArrayList<Peixe>()
        for (c in 0 until CARDUMES) {
            val s = total * (c + r.nextFloat() * 0.6f) / CARDUMES
            val v = (0.3f + r.nextFloat() * 0.45f) * (if (r.nextFloat() < 0.6f) 1f else -1f)
            val lado = r.nextFloat() * 1.4f - 0.7f
            val fundo = 0.08f + r.nextFloat() * 0.45f
            val tipo = c % CORES.size
            val grande = c % 5 == 0
            for (k in 0 until if (grande) 2 else 5) l.add(Peixe(
                s + (r.nextFloat() - 0.5f) * 2.6f, v, lado + (r.nextFloat() - 0.5f) * 0.5f,
                (fundo + (r.nextFloat() - 0.5f) * 0.2f).coerceIn(0.04f, 0.8f),
                if (grande) 1.05f + r.nextFloat() * 0.35f else 0.48f + r.nextFloat() * 0.24f, r.nextFloat() * 6.28f, tipo))
        }
        l
    }

    private val dados = FloatArray(peixes.size * VERTICES * 6)
    private val buf = ByteBuffer.allocateDirect(dados.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
    private var k = 0
    private var prog = 0; private var uM = -1; private var aP = -1; private var aC = -1

    // posição do peixe atual: origem, frente (fx, fz), tamanho, batida do rabo
    private var ox = 0f; private var oy = 0f; private var oz = 0f; private var fx = 1f; private var fz = 0f; private var tam = 1f; private var batida = 0f

    private fun v(x: Float, y: Float, z: Float, cor: Int, luz: Float) {
        val solto = max(0f, 0.22f - x)
        val lz = z + sin(batida + x * 6f) * 0.2f * solto
        dados[k++] = ox + (fx * x - fz * lz) * tam
        dados[k++] = oy + y * tam
        dados[k++] = oz + (fz * x + fx * lz) * tam
        dados[k++] = (cor shr 16 and 255) / 255f * luz
        dados[k++] = (cor shr 8 and 255) / 255f * luz
        dados[k++] = (cor and 255) / 255f * luz
    }

    private fun corpo(tipo: Int, fase: Float) {
        val c = CORES[tipo]
        for (i in 0 until PX.size - 1) {
            val x0 = PX[i]; val x1 = PX[i + 1]
            for (j in 0 until 6) {
                val a = j * 1.0472f; val b = (j + 1) * 1.0472f
                val ca = cos(a); val sa = sin(a); val cb = cos(b); val sb = sin(b)
                // manchas: cada peixe tem as suas
                val mancha = sin(fase * 7f + i * 2.3f + j * 1.7f) > 0.35f && sa >= -0.1f
                val cor = if (sa < -0.5f) c[2] else if (mancha) c[1] else c[0]
                val luz = 0.82f + 0.24f * (sa + sin(b)) * 0.5f
                val h0 = PH[i]; val h1 = PH[i + 1]; val w0 = h0 * 0.58f; val w1 = h1 * 0.58f
                v(x0, sa * h0, ca * w0, cor, luz); v(x0, sb * h0, cb * w0, cor, luz); v(x1, sb * h1, cb * w1, cor, luz)
                v(x0, sa * h0, ca * w0, cor, luz); v(x1, sb * h1, cb * w1, cor, luz); v(x1, sa * h1, ca * w1, cor, luz)
            }
        }
        val barbatana = c[3]
        // rabo em forquilha, barbatana de cima e as duas do lado
        v(-0.38f, 0f, 0f, barbatana, 1f); v(-0.62f, 0.19f, 0f, barbatana, 1.08f); v(-0.52f, 0f, 0f, barbatana, 0.9f)
        v(-0.38f, 0f, 0f, barbatana, 1f); v(-0.52f, 0f, 0f, barbatana, 0.9f); v(-0.62f, -0.17f, 0f, barbatana, 0.85f)
        v(0.16f, 0.13f, 0f, barbatana, 1f); v(-0.1f, 0.27f, 0f, barbatana, 1.1f); v(-0.2f, 0.09f, 0f, barbatana, 0.9f)
        for (s in LADOS) {
            val abre = 0.19f + 0.04f * sin(batida * 0.7f)
            v(0.18f, -0.05f, s * 0.07f, barbatana, 1f); v(-0.02f, -0.1f, s * abre, barbatana, 1.1f); v(0.04f, -0.05f, s * 0.07f, barbatana, 0.9f)
            v(0.37f, 0.045f, s * 0.052f, 0x15122a, 1f); v(0.33f, 0.01f, s * 0.064f, 0x15122a, 1f); v(0.31f, 0.055f, s * 0.062f, 0x15122a, 1f)
        }
    }

    private fun iniciar() {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
        prog = glCreateProgram()
        glAttachShader(prog, sh(GL_VERTEX_SHADER, "uniform mat4 m; attribute vec3 p; attribute vec3 c; varying vec3 C; void main() { C = c; gl_Position = m * vec4(p, 1.); }"))
        glAttachShader(prog, sh(GL_FRAGMENT_SHADER, "precision mediump float; varying vec3 C; void main() { gl_FragColor = vec4(C, 1.); }"))
        glLinkProgram(prog)
        uM = glGetUniformLocation(prog, "m"); aP = glGetAttribLocation(prog, "p"); aC = glGetAttribLocation(prog, "c")
    }

    /** [quem] = posição de quem pode assustar os peixes (ou null) */
    fun draw(vp: FloatArray, cam: FloatArray, t: Float, quem: FloatArray?) {
        k = 0
        val sobe = Flutua.b()
        for (p in peixes) {
            var s = (p.s0 + p.vel * t) % total
            if (s < 0f) s += total
            var lo = 0; var hi = n - 1
            while (hi - lo > 1) { val m = (lo + hi) / 2; if (comp[m] <= s) lo = m else hi = m }
            val a = lo * 4; val b = hi * 4
            val u = ((s - comp[lo]) / max(1e-3f, comp[hi] - comp[lo])).coerceIn(0f, 1f)
            var x = e[a] + (e[b] - e[a]) * u
            var z = e[a + 1] + (e[b + 1] - e[a + 1]) * u
            if ((x - cam[0]) * (x - cam[0]) + (z - cam[2]) * (z - cam[2]) > VER * VER) continue
            val larg = max(0.3f, e[a + 2] + (e[b + 2] - e[a + 2]) * u)
            val fundo = e[a + 3] + (e[b + 3] - e[a + 3]) * u
            var dx = e[b] - e[a]; var dz = e[b + 1] - e[a + 1]
            val d = max(1e-3f, hypot(dx, dz)); dx /= d; dz /= d
            val vai = if (p.vel < 0f) -1f else 1f
            val ginga = p.lado + 0.22f * sin(t * 0.7f + p.fase)
            x += -dz * ginga.coerceIn(-1f, 1f) * larg
            z += dx * ginga.coerceIn(-1f, 1f) * larg
            val baixo = fundo + 0.3f
            var y = baixo + (Casa.AGUA - 0.3f - baixo) * (1f - p.fundura) + 0.08f * sin(t * 1.3f + p.fase * 2f)
            var hx = dx * vai - dz * vai * 0.2f * cos(t * 0.7f + p.fase)
            var hz = dz * vai + dx * vai * 0.2f * cos(t * 0.7f + p.fase)
            var pressa = 7f
            if (quem != null && quem[1] < 0.5f) {
                val qx = x - quem[0]; val qz = z - quem[2]
                val q = hypot(qx, qz)
                if (q < 2.6f && q > 1e-3f) {
                    val f = (2.6f - q) / 2.6f
                    x += qx / q * f * 1.1f; z += qz / q * f * 1.1f; y -= f * 0.35f
                    hx += qx / q * f * 2f; hz += qz / q * f * 2f; pressa = 13f
                }
            }
            val h = max(1e-3f, hypot(hx, hz))
            ox = x; oy = max(y, baixo - 0.12f) + sobe; oz = z; fx = hx / h; fz = hz / h; tam = p.tam; batida = t * pressa + p.fase
            corpo(p.tipo, p.fase)
        }
        if (k == 0) return
        if (prog == 0) iniciar()
        buf.position(0); buf.put(dados, 0, k)
        glUseProgram(prog)
        glUniformMatrix4fv(uM, 1, false, vp, 0)
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        glEnable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE)
        glEnableVertexAttribArray(aP); glEnableVertexAttribArray(aC)
        buf.position(0); glVertexAttribPointer(aP, 3, GL_FLOAT, false, 24, buf)
        buf.position(3); glVertexAttribPointer(aC, 3, GL_FLOAT, false, 24, buf)
        glDrawArrays(GL_TRIANGLES, 0, k / 6)
        glDisableVertexAttribArray(aP); glDisableVertexAttribArray(aC)
    }

    private companion object {
        const val CARDUMES = 22
        const val VER = 48f
        /** 4 anéis de 6 lados (144) + rabo e barbatana de cima (9) + lados e olhos (12) */
        const val VERTICES = 165
        val LADOS = floatArrayOf(-1f, 1f)
        /** perfil do corpo, do nariz ao começo do rabo: posição e meia altura */
        val PX = floatArrayOf(0.5f, 0.32f, 0.04f, -0.24f, -0.4f)
        val PH = floatArrayOf(0.012f, 0.11f, 0.15f, 0.085f, 0.028f)
        /** corpo, manchas, barriga, barbatanas */
        val CORES = arrayOf(
            intArrayOf(0xfff4ea, 0xff6a2a, 0xffffff, 0xffb487),   // carpa branca e laranja
            intArrayOf(0xffc93c, 0xff8f1f, 0xfff0b0, 0xffe27a),   // dourado
            intArrayOf(0x3df2e0, 0x2a9dff, 0xd6fffa, 0x9afff2),   // turquesa mágico
            intArrayOf(0xff7fc4, 0xc24bd6, 0xffe0f2, 0xffb0e0),   // rosa
            intArrayOf(0x8f6bff, 0x5436c9, 0xdcd0ff, 0xc3a8ff),   // violeta
            intArrayOf(0xff4d5e, 0xfff4ea, 0xffd0c8, 0xff9a8a))   // vermelho e branco
    }
}
