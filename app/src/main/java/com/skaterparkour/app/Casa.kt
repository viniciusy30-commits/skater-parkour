package com.skaterparkour.app

import android.content.Context
import android.content.SharedPreferences
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

/** A casa flutuante: onde dá para andar. A malha vem de assets/g/casa.bin (tools/casa/gen_casa.py). */
object Casa {
    /** casa e varanda em 0; a escada desce até o jardim, 1,2 m abaixo */
    fun altura(x: Float, @Suppress("UNUSED_PARAMETER") z: Float): Float = -1.2f * ((x - 8f) / 2.5f).coerceIn(0f, 1f)

    // x0, x1, z0, z1
    private val AREAS = arrayOf(
        floatArrayOf(-9.7f, 5.7f, -5.7f, 7.7f),      // casa
        floatArrayOf(-1.05f, 1.05f, -6.35f, -5.65f), // porta
        floatArrayOf(-9.7f, 5.7f, -9.7f, -6.3f),     // varanda
        floatArrayOf(5.6f, 10.9f, -8.5f, -7.0f),     // passeio e escada
        floatArrayOf(10.8f, 19.0f, -9.6f, 5.8f))      // jardim
    private val MOVEIS = arrayOf(
        floatArrayOf(1.3f, 2.5f, 2.9f, 6.1f), floatArrayOf(3.0f, 3.8f, 3.8f, 5.2f), floatArrayOf(5.2f, 6f, 3.3f, 5.7f),
        floatArrayOf(-6.9f, -5.1f, -6f, -5.5f), floatArrayOf(-9.9f, -7.1f, 5.1f, 7.3f), floatArrayOf(3.0f, 4.2f, -5.3f, -4.2f),
        floatArrayOf(16.5f, 17.1f, 3.4f, 4.0f), floatArrayOf(12.8f, 13.8f, 2.9f, 3.9f), floatArrayOf(17.0f, 19f, -9.6f, -7.8f),
        floatArrayOf(-4.6f, -2.6f, -9.7f, -8.9f), floatArrayOf(-7.4f, -6.6f, -9.3f, -8.6f))

    /** tira o personagem de dentro dos móveis e não deixa passar das paredes nem da borda da ilha */
    fun prender(f: Fighter) {
        if (f.y < altura(f.x, f.z) + 0.6f) for (b in MOVEIS) {
            val x0 = b[0] - 0.22f; val x1 = b[1] + 0.22f; val z0 = b[2] - 0.22f; val z1 = b[3] + 0.22f
            if (f.x <= x0 || f.x >= x1 || f.z <= z0 || f.z >= z1) continue
            val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
            val m = min(min(e, d), min(c, g))
            if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
        }
        var bx = f.x; var bz = f.z; var melhor = Float.MAX_VALUE
        for (a in AREAS) {
            val px = f.x.coerceIn(a[0], a[1]); val pz = f.z.coerceIn(a[2], a[3])
            val d = (px - f.x) * (px - f.x) + (pz - f.z) * (pz - f.z)
            if (d < melhor) { melhor = d; bx = px; bz = pz }
        }
        f.x = bx; f.z = bz
    }
}

/** seis canteiros; o que foi plantado fica salvo e cresce mesmo com o jogo fechado */
object Horta {
    val NOMES = arrayOf("cenoura", "tomate", "abóbora")
    private const val CRESCE = 60_000L
    val tipo = IntArray(6)
    private val quando = LongArray(6)
    @Volatile var colhidos = 0; private set
    private var prefs: SharedPreferences? = null
    val x = floatArrayOf(13.3f, 13.3f, 13.3f, 16.7f, 16.7f, 16.7f)
    val z = floatArrayOf(-6.6f, -3.8f, -1.0f, -6.6f, -3.8f, -1.0f)

    fun abrir(c: Context) {
        val p = c.getSharedPreferences("horta", Context.MODE_PRIVATE); prefs = p
        for (i in 0..5) { tipo[i] = p.getInt("t$i", 0); quando[i] = p.getLong("q$i", 0L) }
        colhidos = p.getInt("colhidos", 0)
    }
    private fun salvar() {
        val e = prefs?.edit() ?: return
        for (i in 0..5) { e.putInt("t$i", tipo[i]); e.putLong("q$i", quando[i]) }
        e.putInt("colhidos", colhidos).apply()
    }
    /** -1 vazio, 0 broto, 1 pronto */
    fun fase(i: Int) = if (quando[i] == 0L) -1 else if (System.currentTimeMillis() - quando[i] < CRESCE) 0 else 1
    fun falta(i: Int) = ((CRESCE - (System.currentTimeMillis() - quando[i])) / 1000L + 1).coerceIn(1L, 60L)
    fun plantar(i: Int, t: Int) { if (i in 0..5 && fase(i) < 0) { tipo[i] = t; quando[i] = System.currentTimeMillis(); salvar() } }
    fun colher(i: Int) { if (i in 0..5 && fase(i) == 1) { quando[i] = 0L; colhidos++; salvar() } }
    fun perto(px: Float, pz: Float): Int {
        for (i in 0..5) if (abs(px - x[i]) < 1.6f && abs(pz - z[i]) < 1.3f) return i
        return -1
    }
}

/** as camadas do casa.bin, cada uma num VBO */
class CasaMalhas(c: Context) {
    val vbo = IntArray(12)
    val n = IntArray(12)
    init {
        DataInputStream(c.assets.open("g/casa.bin").buffered()).use { s ->
            val total = Integer.reverseBytes(s.readInt())
            glGenBuffers(vbo.size, vbo, 0)
            for (i in 0 until min(total, vbo.size)) {
                n[i] = Integer.reverseBytes(s.readInt())
                val bytes = ByteArray(n[i] * 40); s.readFully(bytes)
                val b = ByteBuffer.allocateDirect(bytes.size).order(ByteOrder.nativeOrder())
                // o arquivo é little-endian, como o aparelho
                b.put(bytes).position(0)
                glBindBuffer(GL_ARRAY_BUFFER, vbo[i])
                glBufferData(GL_ARRAY_BUFFER, bytes.size, b, GL_STATIC_DRAW)
            }
            glBindBuffer(GL_ARRAY_BUFFER, 0)
        }
    }
    companion object {
        const val CEU = 0; const val CEU_BRILHO = 1; const val COMETA = 2; const val MUNDO = 3; const val PAREDES = 4; const val BRILHO = 5; const val PLANTAS = 6
    }
}
