package com.skaterparkour.app

import android.content.Context
import android.content.SharedPreferences
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*

/** A casa flutuante de dois andares: onde dá para andar. A malha vem de assets/g/casa.bin e as colisões de CasaDados.kt (tools/casa/gen_casa.py). */
object Casa {
    /** piso do andar de cima */
    const val UP = 3.4f
    // escada de dentro: sobe no sentido +z, de SZ0 (pé) até SZ1 (topo), encostada na parede leste
    private const val SX0 = 4.0f; private const val SX1 = 6.0f; private const val SZ0 = -3.9f; private const val SZ1 = 2.0f
    /** raio do corpo contra paredes e móveis */
    private const val RAIO = 0.17f

    /** o jardim fica 1,2 m abaixo: a escada de fora desce até ele */
    private fun jardim(x: Float): Float = -1.2f * ((x - 8f) / 2.5f).coerceIn(0f, 1f)
    private fun degrau(z: Float): Float = UP * ((z - SZ0) / (SZ1 - SZ0)).coerceIn(0f, 1f)

    /** existe piso do andar de cima em (x, z)? quartos, corredor e sacada; o vão da escada é vazado */
    private fun pisoCima(x: Float, z: Float): Boolean {
        if (z < -6.3f) return x > -10.3f && x < 6.3f && z > -10f      // sacada
        if (x < -10f || x > 6f || z > 8f) return false
        if (x > SX0 && z > -2f && z < 1.9f) return false              // vão da escada
        return true
    }

    /** altura do chão em (x, z) para quem está com os pés em y (sem y: só o terreno de fora) */
    fun altura(x: Float, z: Float, y: Float = Float.NaN): Float {
        var h = jardim(x)
        if (y.isNaN()) return h
        if (x >= SX0 - 0.05f && x <= SX1 && z >= SZ0 && z <= SZ1) { val s = degrau(z); if (s <= y + 0.35f) h = max(h, s) }
        if (UP <= y + 0.35f && pisoCima(x, z)) h = max(h, UP)
        return h
    }

    /** x, y: o personagem está dentro da casca da casa, já no andar de cima? (o telhado sai da frente da câmera) */
    fun noAndarDeCima(x: Float, y: Float, z: Float): Boolean = y > UP - 1f && x > -10.5f && x < 6.5f && z > -10.5f && z < 8.5f

    // x0, x1, z0, z1 por onde se anda em cada andar
    private val AREAS0 = arrayOf(
        floatArrayOf(-9.7f, 5.7f, -5.7f, 7.7f),       // casa
        floatArrayOf(-1.05f, 1.05f, -6.35f, -5.65f),  // porta da frente
        floatArrayOf(-9.9f, 5.9f, -9.75f, -6.3f),     // varanda de baixo
        floatArrayOf(5.6f, 10.9f, -8.5f, -7.0f),      // passeio e escada de fora
        floatArrayOf(10.8f, 19.0f, -9.6f, 5.8f))      // jardim
    private val AREAS1 = arrayOf(
        floatArrayOf(-9.7f, 5.7f, -5.7f, 7.7f),       // andar de cima (quartos, corredor, escritório)
        floatArrayOf(-6.3f, -3.7f, -6.35f, -5.65f),   // porta de vidro da sacada
        floatArrayOf(-9.95f, 5.95f, -9.75f, -6.3f))   // sacada

    /** tira o personagem de dentro das paredes e dos móveis e não deixa passar das bordas */
    fun prender(f: Fighter) {
        val cima = f.y > UP - 1f
        // por baixo da escada não se entra (ela é maciça): sai pelo lado do fundo
        if (!cima && f.x > SX0 - 0.1f && f.x < SX1 + 0.3f && f.z > SZ0 - 0.1f && f.z < SZ1 && f.y < degrau(f.z) - 0.7f) f.z = SZ1 + 0.2f
        val piso = altura(f.x, f.z, f.y)
        val o = CasaDados.OBS
        if (f.y < piso + 0.6f) {
            var i = 0
            while (i < o.size) {
                if ((o[i + 4] > 0.5f) == cima) {
                    val x0 = o[i] - RAIO; val x1 = o[i + 1] + RAIO; val z0 = o[i + 2] - RAIO; val z1 = o[i + 3] + RAIO
                    if (f.x > x0 && f.x < x1 && f.z > z0 && f.z < z1) {
                        val e = f.x - x0; val d = x1 - f.x; val c = f.z - z0; val g = z1 - f.z
                        val m = min(min(e, d), min(c, g))
                        if (m == e) f.x = x0 else if (m == d) f.x = x1 else if (m == c) f.z = z0 else f.z = z1
                    }
                }
                i += 5
            }
        }
        var bx = f.x; var bz = f.z; var melhor = Float.MAX_VALUE
        for (a in if (cima) AREAS1 else AREAS0) {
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
    val vbo = IntArray(16)
    val n = IntArray(16)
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
        const val ANDAR2 = 12; const val MOVEIS2 = 13; const val TELHADO = 14; const val VIDRO = 15
    }
}
