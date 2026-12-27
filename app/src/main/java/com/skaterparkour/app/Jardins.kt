package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.GZIPInputStream
import kotlin.math.*

/** Os jardins da plataforma da casa. Só existem no mapa MINHA CASA.
 *  tools/casa/jardins.py gera assets/g/jardins.bin e, no build, tools/casa/jardins_lod.py o converte (gzip) para
 *  malha indexada com 4 níveis de detalhe. Aqui só o cabeçalho fica na memória; a malha vai direto para a GPU. */
object Jardins {
    /** caixas sólidas: x0, x1, z0, z1, teto */
    @Volatile var colisao = FloatArray(0); private set
    /** um quadrado do chão: caixa de visibilidade, caixa justa e a faixa de índices de cada nível de detalhe */
    class Pedaco(val caixa: FloatArray, val justa: FloatArray, val primeiro: IntArray, val quantos: IntArray,
                 val menor: IntArray, val maior: IntArray) {
        /** luzes da casa que alcançam o pedaço (as 12 primeiras; o resto fica longe e não soma nada) */
        val luzes = FloatArray(36) { 100000f }
        val nLuz: Int
        init {
            val l = CasaDados.LUZ; var achadas = 0
            var i = 0
            while (i + 2 < l.size) {
                val dx = max(max(justa[0] - 0.3f - l[i], l[i] - justa[3] - 0.3f), 0f)
                val dy = max(max(justa[1] - 0.3f - l[i + 1], l[i + 1] - justa[4] - 0.3f), 0f)
                val dz = max(max(justa[2] - 0.3f - l[i + 2], l[i + 2] - justa[5] - 0.3f), 0f)
                if (dx * dx + dy * dy + dz * dz < 25f) {
                    if (achadas < 12) { luzes[achadas * 3] = l[i]; luzes[achadas * 3 + 1] = l[i + 1]; luzes[achadas * 3 + 2] = l[i + 2] }
                    achadas++
                }
                i += 3
            }
            nLuz = achadas
        }
    }
    var pedacos: List<Pedaco> = emptyList(); private set
    /** níveis de detalhe gravados por tools/casa/jardins_lod.py */
    private const val NIVEIS = 4

    private fun abrirAsset(c: Context) = DataInputStream(GZIPInputStream(c.assets.open("g/jardins.bin"), 1 shl 16))
    private fun DataInputStream.i32() = Integer.reverseBytes(readInt())
    private fun DataInputStream.f32() = java.lang.Float.intBitsToFloat(i32())

    /** lê colisões e pedaços, deixando o fluxo no começo dos vértices */
    private fun cabecalho(s: DataInputStream): Pair<FloatArray, List<Pedaco>> {
        val tag = ByteArray(4); s.readFully(tag)
        require(String(tag) == "JLD3") { "jardins.bin sem níveis de detalhe (rode tools/casa/jardins_lod.py)" }
        val col = FloatArray(s.i32() * 5) { s.f32() }
        val lista = List(s.i32()) {
            val b = FloatArray(6) { s.f32() }
            val ini = IntArray(NIVEIS); val n = IntArray(NIVEIS); val menor = IntArray(NIVEIS); val maior = IntArray(NIVEIS)
            for (k in 0 until NIVEIS) { ini[k] = s.i32(); n[k] = s.i32(); menor[k] = s.i32(); maior[k] = s.i32() }
            // folga para o vento, as folhas que caem até o chão e o sobe-e-desce da ilha
            Pedaco(floatArrayOf(b[0] - 1f, minOf(b[1], 9f) - .4f, b[2] - 1f, b[3] + 1f, b[4] + .4f, b[5] + 1f), b, ini, n, menor, maior)
        }
        return col to lista
    }

    fun carregar(c: Context) {
        if (pedacos.isNotEmpty()) return
        abrirAsset(c).use { s ->
            val (col, lista) = cabecalho(s)
            colisao = col; pedacos = lista
        }
    }

    /** envia a malha para os buffers da GPU em pedaços de 1 MB (nada gigante fica no heap) */
    fun subir(c: Context, vbo: Int, ibo: Int) {
        abrirAsset(c).use { s ->
            cabecalho(s)
            val pedaco = ByteArray(1 shl 20)
            val direto = ByteBuffer.allocateDirect(pedaco.size).order(ByteOrder.nativeOrder())
            fun copiar(alvo: Int, bytes: Int) {
                glBufferData(alvo, bytes, null, GL_STATIC_DRAW)
                var pos = 0
                while (pos < bytes) {
                    val k = min(bytes - pos, pedaco.size)
                    s.readFully(pedaco, 0, k)
                    direto.clear(); direto.put(pedaco, 0, k); direto.flip()
                    glBufferSubData(alvo, pos, k, direto)
                    pos += k
                }
            }
            glBindBuffer(GL_ARRAY_BUFFER, vbo)
            copiar(GL_ARRAY_BUFFER, s.i32() * 20)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo)
            copiar(GL_ELEMENT_ARRAY_BUFFER, s.i32() * 4)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        }
    }
}
