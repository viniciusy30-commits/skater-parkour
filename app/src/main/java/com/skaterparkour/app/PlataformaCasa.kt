package com.skaterparkour.app

import java.nio.FloatBuffer
import kotlin.math.*

/** Complemento da plataforma original: preenche o trecho ocupado pela conexão removida e fecha sua borda. */
object PlataformaCasa {
    // Mesmos parâmetros de f1 em tools/casa/ilha_nova.py (nível 9, terraço da casa).
    const val CENTRO_X = -1.0f
    const val CENTRO_Z = -4.0f
    private const val SEMIEIXO_X = 32.0f
    private const val SEMIEIXO_Z = 20.5f
    private const val EXPOENTE = 2.3f
    private const val FATOR_CAMPO = SEMIEIXO_Z * 0.9f
    private const val SEGMENTOS = 512
    private const val GRAMA = 0.047f
    private const val CORTICA = 0.094f
    private const val PISO_NIVEL_CASA = 0x999e9d
    private const val RODAPE = -2.2f

    private val FREQUENCIAS = intArrayOf(2, 3, 4, 6, 9)
    private val FASES_CASA = floatArrayOf(5.8109284f, 5.9600902f, 5.6071587f, 0.5249489f, 3.7197070f)
    private val FASES_PLATO = floatArrayOf(4.2850347f, 0.5755392f, 3.8817401f, 5.2897828f, 5.2434795f)

    private fun ondulacao(theta: Float, amplitude: Float, fases: FloatArray): Float {
        var resultado = 0f
        for (i in FREQUENCIAS.indices) {
            val peso = amplitude / (i + 1).toFloat().pow(0.7f)
            resultado += peso * sin((FREQUENCIAS[i] * theta + fases[i]).toDouble()).toFloat()
        }
        return resultado
    }

    private fun campoSuperelipse(
        x: Float, z: Float, cx: Float, cz: Float,
        a: Float, b: Float, expoente: Float, amplitude: Float, fases: FloatArray
    ): Float {
        val u = abs((x - cx) / a)
        val v = abs((z - cz) / b)
        val r = (u.pow(expoente) + v.pow(expoente)).pow(1f / expoente)
        val theta = atan2((z - cz).toDouble(), (x - cx).toDouble()).toFloat()
        return (1f - r) * min(a, b) * 0.9f + ondulacao(theta, amplitude, fases)
    }

    /** Campo original do terraço; positivo dentro. */
    private fun campoCasa(x: Float, z: Float): Float =
        campoSuperelipse(x, z, CENTRO_X, CENTRO_Z, SEMIEIXO_X, SEMIEIXO_Z, EXPOENTE, 0.55f, FASES_CASA)

    /** Campo do platô vizinho ou do pilar do telescópio, ambos removidos da Ilha da Casa. */
    private fun campoVizinho(x: Float, z: Float): Float = max(
        campoSuperelipse(x, z, 44f, 17f, 22.5f, 19.5f, 2.1f, 0.4f, FASES_PLATO),
        3.3f - hypot((x - 30f).toDouble(), (z - 7f).toDouble()).toFloat()
    )

    fun dentro(x: Float, z: Float): Boolean = campoCasa(x, z) >= 0f

    /** Distância radial até o contorno original no ângulo informado. */
    fun raio(theta: Float): Float {
        val ux = abs(cos(theta.toDouble()).toFloat() / SEMIEIXO_X)
        val uz = abs(sin(theta.toDouble()).toFloat() / SEMIEIXO_Z)
        val norma = (ux.pow(EXPOENTE) + uz.pow(EXPOENTE)).pow(1f / EXPOENTE)
        return (1f + ondulacao(theta, 0.55f, FASES_CASA) / FATOR_CAMPO) / max(norma, 1e-5f)
    }

    private data class VerticeCampo(val x: Float, val z: Float, val casa: Float, val vizinho: Float)

    private fun recortar(poly: List<VerticeCampo>, peloCampoCasa: Boolean): List<VerticeCampo> {
        if (poly.isEmpty()) return emptyList()
        val saida = ArrayList<VerticeCampo>(poly.size + 2)
        for (i in poly.indices) {
            val a = poly[i]
            val b = poly[(i + 1) % poly.size]
            val va = if (peloCampoCasa) a.casa else a.vizinho
            val vb = if (peloCampoCasa) b.casa else b.vizinho
            val dentroA = va > 0f
            val dentroB = vb > 0f
            if (dentroA) saida.add(a)
            if (dentroA != dentroB) {
                val t = va / (va - vb)
                saida.add(VerticeCampo(
                    a.x + (b.x - a.x) * t,
                    a.z + (b.z - a.z) * t,
                    a.casa + (b.casa - a.casa) * t,
                    a.vizinho + (b.vizinho - a.vizinho) * t
                ))
            }
        }
        return saida
    }

    fun criarMalha(): Pair<FloatBuffer, Int> {
        val m = Malha()
        val passo = 2f * PI.toFloat() / SEGMENTOS
        val yPiso = Casa.BASE - 0.035f

        fun ponto(theta: Float, y: Float, fora: Float = 0f): FloatArray {
            val r = raio(theta) + fora
            return floatArrayOf(
                CENTRO_X + r * cos(theta.toDouble()).toFloat(),
                y,
                CENTRO_Z + r * sin(theta.toDouble()).toFloat()
            )
        }

        // Piso de apoio somente na área onde o platô vizinho encobria o terraço da casa.
        // Uma grade fina, recortada pelos dois campos originais, conserva o contorno suave sem criar uma tampa sob a ilha.
        val minX = 18f; val maxX = 36f; val minZ = -6f; val maxZ = 20f; val passoGrade = 0.35f
        val nx = ceil((maxX - minX) / passoGrade).toInt()
        val nz = ceil((maxZ - minZ) / passoGrade).toInt()
        val dx = (maxX - minX) / nx; val dz = (maxZ - minZ) / nz
        val grade = Array(nz + 1) { iz ->
            Array(nx + 1) { ix ->
                val x = minX + ix * dx; val z = minZ + iz * dz
                VerticeCampo(x, z, campoCasa(x, z), campoVizinho(x, z))
            }
        }
        for (iz in 0 until nz) for (ix in 0 until nx) {
            val celula = listOf(grade[iz][ix], grade[iz][ix + 1], grade[iz + 1][ix + 1], grade[iz + 1][ix])
            val poligono = recortar(recortar(celula, true), false)
            if (poligono.size < 3) continue
            for (i in 1 until poligono.size - 1) {
                val a = poligono[0]; val b = poligono[i + 1]; val c = poligono[i]
                m.tri(floatArrayOf(a.x, yPiso, a.z, b.x, yPiso, b.z, c.x, yPiso, c.z), PISO_NIVEL_CASA, GRAMA)
            }
        }

        // O platô alto encobre um arco do contorno original a nordeste; fechar apenas esse trecho,
        // sem duplicar a parede que já existe no restante da ilha.
        val alturas = floatArrayOf(yPiso, Casa.BASE - 1.6f, Casa.BASE - 4.1f, Casa.BASE - 7.5f, RODAPE)
        val afastamentos = floatArrayOf(0f, 0.12f, 0.32f, 0.53f, 0.72f)
        val cores = intArrayOf(0xb8916c, 0xa67f62, 0xc7a278, 0x96705e)
        for (i in 0 until SEGMENTOS) {
            val a = i * passo
            val b = (i + 1) * passo
            val meio = (a + b) * 0.5f
            val r = raio(meio)
            val mx = CENTRO_X + r * cos(meio.toDouble()).toFloat()
            val mz = CENTRO_Z + r * sin(meio.toDouble()).toFloat()
            if (campoVizinho(mx, mz) <= 0f) continue

            for (faixa in cores.indices) {
                val topoA = ponto(a, alturas[faixa], afastamentos[faixa])
                val topoB = ponto(b, alturas[faixa], afastamentos[faixa])
                val baseB = ponto(b, alturas[faixa + 1], afastamentos[faixa + 1])
                val baseA = ponto(a, alturas[faixa + 1], afastamentos[faixa + 1])
                m.quad(floatArrayOf(
                    topoA[0], topoA[1], topoA[2],
                    topoB[0], topoB[1], topoB[2],
                    baseB[0], baseB[1], baseB[2],
                    baseA[0], baseA[1], baseA[2]
                ), cores[faixa], CORTICA)
            }
        }
        return m.buffer() to (m.n / 10)
    }
}
