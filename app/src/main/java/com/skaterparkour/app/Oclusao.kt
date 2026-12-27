package com.skaterparkour.app

import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs

/** Descarte do que está ESCONDIDO: a placa de vídeo testa a caixa de cada pedaço contra o que já foi desenhado
 *  (occlusion query). A resposta é lida um quadro depois, sem parar a GPU. Pedaço que não aparece em nenhum pixel
 *  duas vezes seguidas deixa de ser desenhado, mas continua sendo testado e volta assim que aparecer. */
class Oclusao {
    var ocultos = 0; private set
    private var quadro = 0
    private var ids = IntArray(0)
    private var erros = IntArray(0)          // testes seguidos sem nenhum pixel
    private var pendente = BooleanArray(0)
    private var visto = IntArray(0)          // último quadro em que o pedaço estava na tela
    private var valido = IntArray(0)         // respostas pedidas antes deste quadro são descartadas
    private var pedido = IntArray(0)
    private var fila = IntArray(0); private var nFila = 0
    private var caixas = arrayOfNulls<FloatArray>(0)
    private var prog = 0; private var uM = 0; private var uA = 0; private var uB = 0; private var aP = 0
    private val vbo = IntArray(1)
    private val r = IntArray(1)
    private val antes = FloatArray(3)
    private var salto = 0

    fun comecar(total: Int, cam: FloatArray) {
        if (prog == 0) criar()
        if (ids.size != total) {
            if (ids.isNotEmpty()) glDeleteQueries(ids.size, ids, 0)
            ids = IntArray(total); glGenQueries(total, ids, 0)
            erros = IntArray(total); pendente = BooleanArray(total); visto = IntArray(total)
            valido = IntArray(total); pedido = IntArray(total); fila = IntArray(total); caixas = arrayOfNulls(total)
        }
        quadro++; nFila = 0; ocultos = 0
        // câmera pulou (teleporte, troca de mapa): tudo volta a ser visível
        if (abs(cam[0] - antes[0]) + abs(cam[1] - antes[1]) + abs(cam[2] - antes[2]) > 2.5f) salto = quadro
        cam.copyInto(antes, 0, 0, 3)
    }

    /** chamar só para pedaços que estão dentro da tela; devolve false se está totalmente escondido */
    fun visivel(k: Int, c: FloatArray, cam: FloatArray): Boolean {
        if (visto[k] != quadro - 1 || salto == quadro) { erros[k] = 0; valido[k] = quadro }
        visto[k] = quadro
        if (pendente[k]) {
            glGetQueryObjectuiv(ids[k], GL_QUERY_RESULT_AVAILABLE, r, 0)
            if (r[0] != 0) {
                glGetQueryObjectuiv(ids[k], GL_QUERY_RESULT, r, 0)
                pendente[k] = false
                if (pedido[k] >= valido[k]) erros[k] = if (r[0] == 0) erros[k] + 1 else 0
            }
        }
        // câmera dentro (ou quase) da caixa: nunca esconder
        val m = 1.5f
        if (cam[0] > c[0] - m && cam[0] < c[3] + m && cam[1] > c[1] - m && cam[1] < c[4] + m && cam[2] > c[2] - m && cam[2] < c[5] + m) {
            erros[k] = 0; return true
        }
        caixas[k] = c
        // revezamento: escondidos são testados a cada 2 quadros; visíveis a cada 4
        val passo = if (erros[k] >= 2) 2 else if (erros[k] == 1) 1 else 4
        if (!pendente[k] && (k + quadro) % passo == 0) fila[nFila++] = k
        if (erros[k] >= 2) { ocultos++; return false }
        return true
    }

    /** depois de desenhar o mundo: testa as caixas contra a profundidade, sem pintar nada */
    fun testar(vp: FloatArray) {
        if (nFila == 0) return
        val culling = glIsEnabled(GL_CULL_FACE)
        glDisable(GL_CULL_FACE)
        glColorMask(false, false, false, false); glDepthMask(false); glDepthFunc(GL_LEQUAL)
        glUseProgram(prog)
        glUniformMatrix4fv(uM, 1, false, vp, 0)
        glBindBuffer(GL_ARRAY_BUFFER, vbo[0])
        glEnableVertexAttribArray(aP)
        glVertexAttribPointer(aP, 3, GL_FLOAT, false, 12, 0)
        for (i in 0 until nFila) {
            val k = fila[i]; val c = caixas[k] ?: continue
            val f = 0.1f
            glUniform3f(uA, c[0] - f, c[1] - f, c[2] - f)
            glUniform3f(uB, c[3] + f, c[4] + f, c[5] + f)
            glBeginQuery(GL_ANY_SAMPLES_PASSED_CONSERVATIVE, ids[k])
            glDrawArrays(GL_TRIANGLES, 0, 36)
            glEndQuery(GL_ANY_SAMPLES_PASSED_CONSERVATIVE)
            pendente[k] = true; pedido[k] = quadro
        }
        glDisableVertexAttribArray(aP)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glColorMask(true, true, true, true); glDepthMask(true)
        if (culling) glEnable(GL_CULL_FACE)
    }

    private fun criar() {
        fun sombreador(tipo: Int, fonte: String): Int { val s = glCreateShader(tipo); glShaderSource(s, fonte); glCompileShader(s); return s }

        prog = glCreateProgram()
        glAttachShader(prog, sombreador(GL_VERTEX_SHADER, "uniform mat4 m;uniform vec3 a,b;attribute vec3 p;void main(){gl_Position=m*vec4(mix(a,b,p),1.);}"))
        glAttachShader(prog, sombreador(GL_FRAGMENT_SHADER, "precision mediump float;void main(){gl_FragColor=vec4(1.);}"))
        glLinkProgram(prog)
        uM = glGetUniformLocation(prog, "m"); uA = glGetUniformLocation(prog, "a"); uB = glGetUniformLocation(prog, "b")
        aP = glGetAttribLocation(prog, "p")
        // cubo de 0 a 1: 6 faces, 2 triângulos cada
        val cantos = intArrayOf(0,2,3,0,3,1, 4,5,7,4,7,6, 0,1,5,0,5,4, 2,6,7,2,7,3, 0,4,6,0,6,2, 1,3,7,1,7,5)
        val v = ByteBuffer.allocateDirect(36 * 12).order(ByteOrder.nativeOrder()).asFloatBuffer()
        for (i in cantos) { v.put((i and 1).toFloat()); v.put(((i shr 1) and 1).toFloat()); v.put(((i shr 2) and 1).toFloat()) }
        v.position(0)
        glGenBuffers(1, vbo, 0); glBindBuffer(GL_ARRAY_BUFFER, vbo[0])
        glBufferData(GL_ARRAY_BUFFER, 36 * 12, v, GL_STATIC_DRAW)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }
}
