package com.skaterparkour.app

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import kotlin.math.*

/** Telescópio do observatório: mira (azimute sem limite, elevação), zoom, alvos do céu e as peças que giram.
 *  A malha vem de tools/casa/praca.py (assets/g/telescopio.bin). Ângulos em graus; azimute = atan2(z, x). */
object Telescopio {
    const val EL_MIN = -45f
    const val EL_MAX = 85f
    const val ZOOM_MIN = 1f
    const val ZOOM_MAX = 30f
    /** o tubo desenhado no mapa não desce nem sobe tanto quanto a vista, para não entrar na própria base */
    private const val TUBO_MIN = -5f
    private const val TUBO_MAX = 45f
    private const val RAIO_OLHO = 10f          // o olho fica logo depois do guarda-corpo, para nada tapar a vista
    private val RAD = (PI / 180.0).toFloat()

    class Alvo(val nome: String, val detalhe: String, val az: Float, val el: Float, val zoom: Float)

    private val CEU = listOf(
        Alvo("Lua", "crateras e mares de lava antiga", 55f, 38f, 7f),
        Alvo("Júpiter", "a grande mancha vermelha e quatro das suas luas", 150f, 30f, 13f),
        Alvo("Marte", "o planeta vermelho, com gelo nos polos", 100f, 22f, 20f),
        Alvo("Nebulosa", "uma nuvem onde nascem estrelas", 200f, 52f, 8f),
        Alvo("Gigante dos anéis", "um planeta que só existe no nosso céu", 241.6f, 5f, 1.4f),
        Alvo("Galáxia", "braços em espiral cheios de estrelas", 304.5f, 6.9f, 3f)
    )

    var alvos: List<Alvo> = CEU; private set

    @Volatile var alvoAz = 55f
    @Volatile var alvoEl = 38f
    @Volatile var alvoZoom = 1.5f
    /** -1 afastando, +1 aproximando (botão segurado) */
    @Volatile var segurando = 0
    @Volatile var az = 55f; private set
    @Volatile var el = 38f; private set
    @Volatile var zoom = 1.5f; private set
    private var escolhido = -1

    val fov: Float get() = 2f * atan(tan(27f * RAD) / zoom) / RAD

    fun entrar() { alvoZoom = 1.5f; zoom = 1f; segurando = 0; alvoAz = az; alvoEl = el }

    fun arrastar(dAz: Float, dEl: Float) {
        alvoAz += dAz
        alvoEl = (alvoEl + dEl).coerceIn(EL_MIN, EL_MAX)
    }

    fun aproximar(fator: Float) { alvoZoom = (alvoZoom * fator).coerceIn(ZOOM_MIN, ZOOM_MAX) }

    private fun volta(a: Float): Float { var d = a % 360f; if (d > 180f) d -= 360f; if (d < -180f) d += 360f; return d }

    /** vira sozinho até o alvo seguinte (+1) ou anterior (-1), pelo caminho mais curto */
    fun procurar(passo: Int) {
        val n = alvos.size
        if (n == 0) return
        escolhido = if (escolhido < 0) (if (passo > 0) 0 else n - 1) else (escolhido + passo + n) % n
        val a = alvos[escolhido]
        alvoAz = az + volta(a.az - az); alvoEl = a.el.coerceIn(EL_MIN, EL_MAX); alvoZoom = a.zoom
    }

    /** o que está no meio da lente, se houver */
    fun vendo(): Alvo? {
        val limite = max(2.2f, fov * 0.2f)
        var melhor: Alvo? = null; var dist = limite
        for (a in alvos) {
            val d = hypot(volta(a.az - az) * cos(a.el * RAD), a.el - el)
            if (d < dist) { dist = d; melhor = a }
        }
        return melhor
    }

    fun tick(dt: Float) {
        val s = segurando
        if (s != 0) aproximar(exp(s * dt * 1.6f))
        val k = min(1f, dt * 7f)
        az += (alvoAz - az) * k
        el += (alvoEl - el) * k
        zoom *= (alvoZoom / zoom).pow(k)
    }

    /** posição e alvo da câmera enquanto se olha pela lente */
    fun camera(cam: FloatArray) {
        val ca = cos(az * RAD); val sa = sin(az * RAD)
        val ce = cos(el * RAD); val se = sin(el * RAD)
        val x = px + ca * RAIO_OLHO; val y = py + Flutua.a(); val z = pz + sa * RAIO_OLHO
        cam[0] = x; cam[1] = y; cam[2] = z
        cam[3] = x + ce * ca * 10f; cam[4] = y + se * 10f; cam[5] = z + ce * sa * 10f
    }

    // ---------- peças que giram ----------
    private var base = FloatArray(0)
    private var saida = FloatArray(0)
    private var buf: FloatBuffer? = null
    private var nGarfo = 0
    private var px = 44f; private var py = 36.4f; private var pz = 17f
    private var feitoAz = Float.NaN; private var feitoEl = Float.NaN
    var vertices = 0; private set
    var versao = 0; private set

    fun carregar(c: Context) {
        if (vertices > 0) return
        val bytes = c.assets.open("g/telescopio.bin").use { it.readBytes() }
        val b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        px = b.float; py = b.float; pz = b.float
        nGarfo = b.int
        val n = nGarfo + b.int
        base = FloatArray(n * 10).also { b.asFloatBuffer().get(it) }
        saida = base.copyOf()
        vertices = n
        // a casa vista lá de cima: a direção é calculada a partir do olho, que fica do lado dela
        val dx = -17.5f - px; val dz = -4f - pz
        val a = atan2(dz, dx)
        val h = hypot(dx, dz) - RAIO_OLHO
        alvos = CEU + Alvo("Nossa casa", "vista lá do alto do observatório", a / RAD, atan2(11f - py, h) / RAD, 5f)
    }

    /** vértices (posição, normal, cor) já girados; só recalcula quando a mira muda */
    fun malha(): FloatBuffer {
        val atual = buf
        val out: FloatBuffer
        if (atual != null) {
            out = atual
        } else {
            out = ByteBuffer.allocateDirect(base.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
            buf = out; feitoAz = Float.NaN
        }
        val a = az
        val e = el.coerceIn(TUBO_MIN, TUBO_MAX)
        if (feitoAz.isNaN() || abs(a - feitoAz) > 0.05f || abs(e - feitoEl) > 0.05f) {
            val ca = cos(a * RAD); val sa = sin(a * RAD)
            val ce = cos(e * RAD); val se = sin(e * RAD)
            val corte = nGarfo * 10
            var i = 0
            while (i < base.size) {
                val tubo = i >= corte
                var o = 0
                while (o <= 3) {                       // posição (0) e normal (3)
                    var x = base[i + o]; var y = base[i + o + 1]; val z = base[i + o + 2]
                    if (tubo) { val x1 = x * ce - y * se; y = x * se + y * ce; x = x1 }
                    saida[i + o] = x * ca - z * sa + (if (o == 0) px else 0f)
                    saida[i + o + 1] = y + (if (o == 0) py else 0f)
                    saida[i + o + 2] = x * sa + z * ca + (if (o == 0) pz else 0f)
                    o += 3
                }
                i += 10
            }
            out.position(0); out.put(saida); feitoAz = a; feitoEl = e; versao++
        }
        out.position(0)
        return out
    }
}
