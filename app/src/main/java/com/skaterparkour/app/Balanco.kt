package com.skaterparkour.app

import android.content.Context
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import kotlin.math.*

/** Balanço pendurado na cerejeira: pêndulo amortecido que o personagem empurra ao esbarrar.
 *  A peça vem pronta de tools/casa/balanco.py (assets/g/balanco.bin) e gira em torno da linha dos dois laços. */
object Balanco {
    private const val G = 9.8f
    private const val ATRITO = 0.35f

    private const val MAX = 0.85f
    private const val ASSENTO = 0.72f   // altura do assento acima do gramado

    private var base = FloatArray(0)
    private var saida = FloatArray(0)
    private var buf: FloatBuffer? = null
    private var px = 0f; private var py = 0f; private var pz = 0f   // meio entre os pivôs
    private var ax = 1f; private var ay = 0f; private var az = 0f   // eixo de giro (unitário)
    private var fx = 0f; private var fz = 1f                        // frente do banco
    private var meia = 1f
    private var comprimento = 4f

    @Volatile private var ang = 0f   // + = assento para a frente
    private var vel = 0f
    private var desenhado = Float.NaN
    private var antX = 0f; private var antZ = 0f; private var temAnt = false
    var vertices = 0; private set
    var versao = 0; private set          // muda quando a malha muda (para reenviar à GPU)

    fun carregar(c: Context) {
        if (vertices > 0) return
        val bytes = c.assets.open("g/balanco.bin").use { it.readBytes() }
        val b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val p = FloatArray(6) { b.float }
        val n = b.int
        base = FloatArray(n * 10) { b.float }
        saida = base.copyOf()
        px = (p[0] + p[3]) / 2; py = (p[1] + p[4]) / 2; pz = (p[2] + p[5]) / 2
        val dx = p[3] - p[0]; val dy = p[4] - p[1]; val dz = p[5] - p[2]
        val l = sqrt(dx * dx + dy * dy + dz * dz)
        ax = dx / l; ay = dy / l; az = dz / l
        val h = hypot(dx, dz)
        meia = h / 2

        fx = dz / h; fz = -dx / h
        if (fx * -0.6f + fz * 0.8f < 0f) { fx = -fx; fz = -fz }
        comprimento = py - (Casa.BASE + ASSENTO)
        desenhado = Float.NaN
        vertices = n
    }

    /** chamado a cada passo do jogo com a posição do personagem */
    fun tick(dt: Float, x: Float, y: Float, z: Float) {
        if (vertices == 0 || dt <= 0f) return
        val vx = if (temAnt) (x - antX) / dt else 0f
        val vz = if (temAnt) (z - antZ) / dt else 0f
        antX = x; antZ = z; temAnt = true
        val passo = min(dt, 0.05f)

        // posição do personagem em relação ao assento (lado, frente)
        val lado = (x - px) * ax + (z - pz) * az
        val frente = (x - px) * fx + (z - pz) * fz - comprimento * sin(ang)
        if (abs(lado) < meia + 0.35f && abs(frente) < 0.75f && y > Casa.BASE - 0.6f && y < Casa.BASE + 2.2f) {
            val sentido = if (frente > 0f) -1f else 1f          // empurra para longe de quem encostou
            val vAssento = vel * comprimento * cos(ang)
            val vCorpo = (vx * fx + vz * fz).coerceIn(-14f, 14f)
            if (hypot(vx, vz) > 0.6f) {
                // velocidade mínima de saída no sentido do empurrão; o teto evita bater no limite e travar no ar
                val alvo = max(vCorpo * sentido * 1.25f, 1.1f).coerceAtMost(4.5f)
                if (vAssento * sentido < alvo) vel = sentido * alvo / comprimento
            } else if (vAssento * sentido < 0f) {
                vel = -vel * 0.35f      // personagem parado: o banco bate nele, volta fraquinho e vai parando
            }
        }

        vel += (-G / comprimento * sin(ang) - ATRITO * vel) * passo
        ang += vel * passo
        if (ang > MAX) { ang = MAX; vel = 0f }
        if (ang < -MAX) { ang = -MAX; vel = 0f }
        if (abs(ang) < 0.002f && abs(vel) < 0.004f) { ang = 0f; vel = 0f }
    }


    /** vértices (pos, normal, cor) já girados; só recalcula quando o ângulo muda */
    fun malha(): FloatBuffer {
        val a = ang
        // tipo declarado sem "?": o compilador não deduzia sozinho que o buffer nunca é nulo daqui para baixo
        val atual = buf
        val out: FloatBuffer
        if (atual != null && atual.capacity() >= base.size) {
            out = atual
        } else {
            out = ByteBuffer.allocateDirect(base.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()
            buf = out; desenhado = Float.NaN
        }
        if (a != desenhado) {
            // sinal do giro: a parte de baixo tem de ir para a frente quando o ângulo é positivo
            val sinal = if (az * fx - ax * fz > 0f) 1f else -1f
            val c = cos(a); val s = sin(a) * sinal
            var i = 0
            while (i < base.size) {
                girar(i, base[i] - px, base[i + 1] - py, base[i + 2] - pz, c, s, px, py, pz)
                girar(i + 3, base[i + 3], base[i + 4], base[i + 5], c, s, 0f, 0f, 0f)
                i += 10
            }
            out.position(0); out.put(saida); desenhado = a; versao++
        }
        out.position(0)
        return out
    }

    /** rotação de Rodrigues em torno do eixo (ax, ay, az) */
    private fun girar(i: Int, x: Float, y: Float, z: Float, c: Float, s: Float, ox: Float, oy: Float, oz: Float) {
        val d = (ax * x + ay * y + az * z) * (1f - c)
        saida[i] = ox + x * c + (ay * z - az * y) * s + ax * d
        saida[i + 1] = oy + y * c + (az * x - ax * z) * s + ay * d
        saida[i + 2] = oz + z * c + (ax * y - ay * x) * s + az * d
    }

}
