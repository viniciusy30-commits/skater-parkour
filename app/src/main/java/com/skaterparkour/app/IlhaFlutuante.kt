package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.GZIPInputStream
import kotlin.math.*

/** Mapa "Ilha Flutuante" (assets/g/ilhaf.binz, gerado por tools/casa/ilha_flutuante.py). */
object IlhaFlutuante {
    const val CX = -2.3f
    const val CZ = -4.6f
    const val ANDAVEL = 31.3f      // até a cerca

    fun dentro(x: Float, z: Float) = hypot(x - CX, z - CZ) < ANDAVEL

    fun prender(f: Fighter, raio: Float) {
        val dx = f.x - CX; val dz = f.z - CZ; val d = hypot(dx, dz); val lim = ANDAVEL - raio
        if (d > lim) { f.x = CX + dx / d * lim; f.z = CZ + dz / d * lim }
    }
}

/** carrega a malha uma vez e desenha os pedaços visíveis (com menos detalhe ao longe) */
class IlhaGfx(private val ctx: Context) {
    private val ids = IntArray(2)
    private var caixas = arrayOf<FloatArray>()
    private var faixas = arrayOf<IntArray>()

    fun carregar() {
        if (caixas.isNotEmpty()) return
        val bytes = GZIPInputStream(ctx.assets.open("g/ilhaf.binz")).use { DataInputStream(it).readBytes() }
        val b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val n = b.int; val nv = b.int; val ni = b.int
        val cx = Array(n) { FloatArray(6) }; val fx = Array(n) { IntArray(4) }
        for (k in 0 until n) { for (i in 0..5) cx[k][i] = b.float; for (i in 0..3) fx[k][i] = b.int }
        fun parte(tam: Int): ByteBuffer {
            val d = ByteBuffer.allocateDirect(tam).order(ByteOrder.nativeOrder())
            d.put(bytes, b.position(), tam); d.position(0); b.position(b.position() + tam); return d
        }
        glGenBuffers(2, ids, 0)
        glBindBuffer(GL_ARRAY_BUFFER, ids[0]); glBufferData(GL_ARRAY_BUFFER, nv * 20, parte(nv * 20), GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ids[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, ni * 4, parte(ni * 4), GL_STATIC_DRAW)
        caixas = cx; faixas = fx
    }

    /** o programa do mapa já está ativo; p, n, c são os atributos dele */
    fun desenhar(p: Int, n: Int, c: Int, cam: FloatArray, visivel: (FloatArray) -> Boolean): Int {
        glBindBuffer(GL_ARRAY_BUFFER, ids[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ids[1])
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
        glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
        glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
        var tris = 0
        for (k in caixas.indices) {
            val q = caixas[k]
            if (!visivel(q)) continue
            val dx = max(max(q[0] - cam[0], 0f), cam[0] - q[3]); val dy = max(max(q[1] - cam[1], 0f), cam[1] - q[4])
            val dz = max(max(q[2] - cam[2], 0f), cam[2] - q[5])
            val o = if (dx * dx + dy * dy + dz * dz > 24f * 24f) 2 else 0
            if (faixas[k][o + 1] > 0) glDrawElements(GL_TRIANGLES, faixas[k][o + 1], GL_UNSIGNED_INT, faixas[k][o] * 4)
            tris += faixas[k][o + 1] / 3
        }
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
        return tris
    }
}
