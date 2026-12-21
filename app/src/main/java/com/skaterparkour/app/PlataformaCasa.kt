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
    /** mesmo material e cor do gramado do resto da ilha (código 5/255 do gerador) */
    private const val RELVA = 5f / 255f
    private const val RELVA_COR = 0x80c050
    /** pedra da cerca e da borda (código 28/255 do gerador) */
    private const val PEDRA = 28f / 255f
    private const val PISO_NIVEL_CASA = 0x999e9d
    private const val RODAPE = -2.2f
    /** arco da entrada sul (mesmos números de tools/casa/otimiza_casa.py) */
    const val ARCO_X = -4.0f
    const val ARCO_Z = 15.55f
    private const val LARGURA_BORDA = 1.15f   // mesma do recorte no shader (Sala.kt)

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
        val yPiso = Casa.BASE - 0.006f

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
            if (Lago.dist(minX + (ix + 0.5f) * dx, minZ + (iz + 0.5f) * dz) < 0.3f) continue   // ali é o lago
            val celula = listOf(grade[iz][ix], grade[iz][ix + 1], grade[iz + 1][ix + 1], grade[iz + 1][ix])
            val poligono = recortar(recortar(celula, true), false)
            if (poligono.size < 3) continue
            for (i in 1 until poligono.size - 1) {
                val a = poligono[0]; val b = poligono[i + 1]; val c = poligono[i]
                m.tri(floatArrayOf(a.x, yPiso, a.z, b.x, yPiso, b.z, c.x, yPiso, c.z), RELVA_COR, RELVA)
            }
        }

        // O platô alto encobre um arco do contorno original a nordeste; fechar apenas esse trecho,
        // sem duplicar a parede que já existe no restante da ilha.
        val alturas = floatArrayOf(yPiso, Casa.BASE - 1.6f, Casa.BASE - 4.1f, Casa.BASE - 7.5f, RODAPE)
        val afastamentos = floatArrayOf(0f, 0.12f, 0.32f, 0.53f, 0.72f)
        val cores = intArrayOf(0x727a7e, 0x687074, 0x7c8488, 0x60686c)
        for (i in 0 until SEGMENTOS) {
            val a = i * passo
            val b = (i + 1) * passo
            val meio = (a + b) * 0.5f
            val r = raio(meio)
            val mx = CENTRO_X + r * cos(meio.toDouble()).toFloat()
            val mz = CENTRO_Z + r * sin(meio.toDouble()).toFloat()
            if (campoVizinho(mx, mz) <= 0f) continue
            if (mx > 24f && Lago.dist(mx, mz) < 0.3f) continue   // boca da cachoeira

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
                ), cores[faixa], PEDRA)
            }
        }
        bordaECerca(m, Casa.BASE - 0.002f)
        return m.buffer() to (m.n / 10)
    }

    private val PEDRAS_CERCA = intArrayOf(0x626b70, 0x666e73, 0x5d666b, 0x697176, 0x60696e)

    /** ângulo (metade sul do contorno) em que a linha da cerca passa por x */
    private fun anguloDaCerca(x: Float): Float {
        var lo = 0.3f; var hi = 2.8f
        repeat(40) {
            val t = (lo + hi) / 2f
            if (CENTRO_X + (raio(t) - 0.45f) * cos(t) > x) lo = t else hi = t
        }
        return lo
    }

    /** faixa de pedra em toda a volta e uma cerca única, que começa num pilar do arco e termina no outro */
    private fun bordaECerca(m: Malha, yPiso: Float) {
        val volta = 2f * PI.toFloat()
        fun pt(t: Float, r: Float, y: Float) = floatArrayOf(CENTRO_X + r * cos(t), y, CENTRO_Z + r * sin(t))
        for (i in 0 until SEGMENTOS) {
            val a = i * volta / SEGMENTOS; val b = (i + 1) * volta / SEGMENTOS
            val ra = raio(a); val rb = raio(b)
            val meio = pt((a + b) / 2f, raio((a + b) / 2f) - 0.4f, yPiso)
            if (meio[0] > 24f && Lago.dist(meio[0], meio[2]) < 0.3f) continue   // a água passa por cima da borda
            val ia = pt(a, ra - LARGURA_BORDA, yPiso); val ib = pt(b, rb - LARGURA_BORDA, yPiso)
            val ob = pt(b, rb, yPiso); val oa = pt(a, ra, yPiso)
            m.quad(floatArrayOf(ia[0], ia[1], ia[2], ib[0], ib[1], ib[2], ob[0], ob[1], ob[2], oa[0], oa[1], oa[2]), 0x909090, PEDRA)
        }
        // as pontas da cerca entram 20 cm dentro dos pilares do arco
        val ini = anguloDaCerca(ARCO_X - 2.5f)
        val fim = anguloDaCerca(ARCO_X + 2.5f) + volta
        val passos = 600
        val px = FloatArray(passos + 1); val pz = FloatArray(passos + 1); val acum = FloatArray(passos + 1)
        for (i in 0..passos) {
            val t = ini + (fim - ini) * i / passos; val r = raio(t) - 0.45f
            px[i] = CENTRO_X + r * cos(t); pz[i] = CENTRO_Z + r * sin(t)
            if (i > 0) acum[i] = acum[i - 1] + hypot(px[i] - px[i - 1], pz[i] - pz[i - 1])
        }
        val total = acum[passos]
        val n = max(1, ceil(total / 3.2f).toInt())
        val postX = FloatArray(n + 1); val postZ = FloatArray(n + 1)
        var seg = 0
        for (k in 0..n) {
            val alvo = total * k / n
            while (seg < passos - 1 && acum[seg + 1] < alvo) seg++
            val u = ((alvo - acum[seg]) / max(1e-6f, acum[seg + 1] - acum[seg])).coerceIn(0f, 1f)
            postX[k] = px[seg] + (px[seg + 1] - px[seg]) * u
            postZ[k] = pz[seg] + (pz[seg + 1] - pz[seg]) * u
        }
        val bola = FloatArray(16)
        for (k in 0..7) {
            val f = (k / 7f - 0.5f) * PI.toFloat()
            bola[k * 2] = if (k == 0 || k == 7) 0f else 0.23f * cos(f.toDouble()).toFloat()
            bola[k * 2 + 1] = 0.23f * sin(f.toDouble()).toFloat()
        }
        val capa = floatArrayOf(0.34f, 0f, 0.45f, 0.06f, 0.45f, 0.16f, 0.34f, 0.22f, 0f, 0.22f)
        for (k in 1 until n) {
            val x = postX[k]; val z = postZ[k]
            if (x > 24f && Lago.dist(x, z) < 0.6f) continue
            val cor = PEDRAS_CERCA[(abs(x * 7f).toInt() * 31 + abs(z * 7f).toInt() * 17 + k) % PEDRAS_CERCA.size]
            m.caixa(x, yPiso + 0.575f, z, 0.6f, 1.15f, 0.6f, cor, PEDRA)
            m.caixa(x, yPiso + 0.1f, z, 0.78f, 0.2f, 0.78f, 0x747a7e, PEDRA)
            m.torno(x, yPiso + 1.15f, z, capa, 1f, 0x929796, PEDRA, 12)
            m.torno(x, yPiso + 1.15f + 0.38f, z, bola, 1f, PEDRAS_CERCA[1], PEDRA, 12)
        }
        for (k in 0 until n) {
            val dx = postX[k + 1] - postX[k]; val dz = postZ[k + 1] - postZ[k]
            val comp = hypot(dx.toDouble(), dz.toDouble()).toFloat() + 0.3f
            val ang = atan2(dz.toDouble(), dx.toDouble()).toFloat()
            val mx = (postX[k] + postX[k + 1]) / 2f; val mz = (postZ[k] + postZ[k + 1]) / 2f
            if (mx > 24f && Lago.dist(mx, mz) < 1.4f) continue
            val cor = PEDRAS_CERCA[(k * 3 + 1) % PEDRAS_CERCA.size]
            for (alt in floatArrayOf(0.40f, 0.78f)) m.caixaRot(mx, yPiso + alt, mz, comp, 0.14f, 0.17f, ang, cor, PEDRA)
        }
    }
}
