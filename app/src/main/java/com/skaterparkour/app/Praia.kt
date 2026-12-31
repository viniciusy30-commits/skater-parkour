package com.skaterparkour.app

import kotlin.math.*

/** Cantinho da praia: fogueira acesa e duas espreguiçadeiras. */
object Praia {
    private const val CX = 18.5f
    private const val CZ = -46f
    private const val Y = -0.03f     // chão de areia
    const val QUADROS = 12           // quadros da animação do fogo

    private const val MADEIRA = 0xa9744a
    private const val ESCURA = 0x5c3a24
    private const val TORA = 0x7a4f31
    private const val CORTE = 0xe2b985
    private const val BRANCO = 0xfff6ea

    fun construir(m: Malha) {
        DequeLago.ligarCerca(m, Casa.BASE)          // esta malha só aparece no mapa completo
        // cinzas, brasas e roda de pedras
        m.torno(CX, Y + 0.012f, CZ, floatArrayOf(0.78f, 0f, 0.4f, 0.03f, 0f, 0.04f), 1f, 0x6e6660, 0f, 20)
        for (i in 0..13) {
            val t = i * 2.4f; val r = 0.1f + (i % 4) * 0.1f
            pedra(m, CX + r * cos(t), Y + 0.05f, CZ + r * sin(t), 0.05f, if (i % 3 == 0) 0xffd04a else 0xff6a2a, 1f)
        }
        val cinzas = intArrayOf(0xb9b2a6, 0xa49d93, 0xcdc6ba)
        for (i in 0..12) {
            val t = i * 2f * PI.toFloat() / 13f
            pedra(m, CX + 0.86f * cos(t), Y + 0.1f, CZ + 0.86f * sin(t), 0.19f + 0.03f * (i % 3), cinzas[i % 3], 0f)
        }
        // lenha em cone
        for (i in 0..6) {
            val t = i * 2f * PI.toFloat() / 7f + 0.3f
            val a = floatArrayOf(CX + 0.62f * cos(t), Y + 0.08f, CZ + 0.62f * sin(t))
            val b = floatArrayOf(CX - 0.1f * cos(t), Y + 0.78f, CZ - 0.1f * sin(t))
            DequeLago.viga(m, a, b, 0.14f, if (i % 2 == 0) TORA else ESCURA)
            m.caixaRot(a[0], a[1], a[2], 0.05f, 0.15f, 0.15f, t, CORTE)
        }
        // pilha de lenha de reserva
        for (i in 0..5) {
            val andar = if (i < 3) 0 else if (i < 5) 1 else 2
            val desl = floatArrayOf(0f, 0.2f, 0.4f, 0.1f, 0.3f, 0.2f)[i]
            val x = CX + 1.7f + desl; val yy = Y + 0.09f + andar * 0.17f
            DequeLago.viga(m, floatArrayOf(x, yy, CZ - 0.4f), floatArrayOf(x, yy, CZ + 0.4f), 0.18f, TORA)
            m.caixa(x, yy, CZ + 0.41f, 0.13f, 0.13f, 0.03f, CORTE)
            m.caixa(x, yy, CZ - 0.41f, 0.13f, 0.13f, 0.03f, CORTE)
        }
        // uma de cada lado, pés para o lago e levemente viradas para o fogo
        espreguicadeira(m, CX - 0.2f, CZ - 2.3f, -0.28f, 0x3fa7c9)
        espreguicadeira(m, CX - 0.2f, CZ + 2.3f, 0.28f, 0xf2806e)
        // conchas e estrelas-do-mar em volta
        for (i in 0..17) {
            val t = i * 2.39f; val r = 3.3f + (i % 5) * 0.35f
            val x = CX + r * cos(t); val z = CZ + r * sin(t)
            if (i % 4 == 0) for (k in 0..4) {
                val a = k * 2f * PI.toFloat() / 5f + i
                DequeLago.viga(m, floatArrayOf(x, Y + 0.04f, z), floatArrayOf(x + 0.2f * cos(a), Y + 0.02f, z + 0.2f * sin(a)), 0.07f, 0xf08a5d)
            } else pedra(m, x, Y + 0.02f, z, 0.07f, if (i % 2 == 0) BRANCO else 0xf6c6c0, 0f)
        }
    }

    private fun pedra(m: Malha, x: Float, y: Float, z: Float, r: Float, c: Int, e: Float) {
        m.torno(x, y, z, floatArrayOf(0f, -0.6f, 0.9f, -0.3f, 1f, 0.15f, 0.6f, 0.6f, 0f, 0.72f), r, c, e, 7)
    }

    /** x cresce dos pés (-) para a cabeceira (+); o encosto sobe a partir de ENC */
    private fun espreguicadeira(m: Malha, cx: Float, cz: Float, giro: Float, tecido: Int) {
        val co = cos(giro); val si = sin(giro)
        val enc = 0.35f
        fun alt(x: Float) = max(0f, x - enc) * 0.8f
        fun bloco(x0: Float, x1: Float, y0: Float, y1: Float, z0: Float, z1: Float, c: Int) {
            fun p(x: Float, y: Float, z: Float) = floatArrayOf(cx + x * co - z * si, Y + y + alt(x), cz + x * si + z * co)
            val a = p(x0, y0, z0); val b = p(x1, y0, z0); val d = p(x1, y0, z1); val e = p(x0, y0, z1)
            val f = p(x0, y1, z0); val g = p(x1, y1, z0); val h = p(x1, y1, z1); val i = p(x0, y1, z1)
            m.quad(f + i + h + g, c); m.quad(a + b + d + e, c)
            m.quad(a + f + g + b, c); m.quad(e + d + h + i, c)
            m.quad(a + e + i + f, c); m.quad(b + g + h + d, c)
        }
        // estrutura
        for (z in floatArrayOf(-0.5f, 0.42f)) {
            bloco(-1.15f, enc, 0.3f, 0.42f, z, z + 0.08f, ESCURA)
            bloco(enc, 1.15f, 0.3f, 0.42f, z, z + 0.08f, ESCURA)
        }
        for (x in floatArrayOf(-1.05f, 0.2f)) for (z in floatArrayOf(-0.5f, 0.4f)) bloco(x, x + 0.1f, 0f, 0.32f, z, z + 0.1f, ESCURA)
        for (z in floatArrayOf(-0.46f, 0.38f)) DequeLago.viga(m,
            floatArrayOf(cx + 0.95f * co - z * si, Y, cz + 0.95f * si + z * co),
            floatArrayOf(cx + 0.95f * co - z * si, Y + 0.8f, cz + 0.95f * si + z * co), 0.09f, ESCURA)
        // ripas
        var x = -1.12f
        while (x < 1.05f) { bloco(x, x + 0.11f, 0.38f, 0.43f, -0.44f, 0.44f, MADEIRA); x += 0.155f }
        // colchão listrado, em gomos
        var k = 0; x = -1.08f
        while (x < 1.05f) {
            val fim = if (x < enc && x + 0.3f > enc) enc else min(1.1f, x + 0.3f)
            for (j in 0..4) {
                val z = -0.4f + j * 0.16f
                bloco(x, fim - 0.015f, 0.43f, if (j == 0 || j == 4) 0.52f else 0.55f, z, z + 0.16f, if (j % 2 == 0) tecido else BRANCO)
            }
            x = fim; k++
        }
        bloco(0.82f, 1.08f, 0.55f, 0.68f, -0.3f, 0.3f, BRANCO)          // travesseiro
        bloco(-0.7f, -0.3f, 0.55f, 0.58f, -0.43f, 0.43f, 0xffd66b)      // toalha dobrada
        for (z in floatArrayOf(-0.47f, 0.43f)) bloco(-0.7f, -0.3f, 0.3f, 0.57f, z, z + 0.04f, 0xffd66b)
        // apoios de braço
        for (z in floatArrayOf(-0.6f, 0.48f)) {
            bloco(-0.15f, enc, 0.66f, 0.72f, z, z + 0.12f, MADEIRA)
            for (px in floatArrayOf(-0.12f, 0.24f)) bloco(px, px + 0.07f, 0.38f, 0.66f, z + 0.03f, z + 0.09f, ESCURA)
        }
    }

    /** um quadro das chamas; [fase] vai de 0 a 1 e fecha o ciclo */
    fun fogo(m: Malha, fase: Float) {
        val volta = fase * 2f * PI.toFloat()
        fun chama(x: Float, z: Float, r: Float, h: Float, c: Int, giro: Float) {
            val bx = 0.07f * sin(volta * 2f + giro); val bz = 0.07f * cos(volta + giro)
            val alt = h * (0.85f + 0.2f * sin(volta * 3f + giro * 2f))
            val n = 6
            for (i in 0 until n) {
                val a = i * 2f * PI.toFloat() / n; val b = (i + 1) * 2f * PI.toFloat() / n
                val m0 = floatArrayOf(x + r * cos(a), Y + 0.3f, z + r * sin(a))
                val m1 = floatArrayOf(x + r * cos(b), Y + 0.3f, z + r * sin(b))
                m.tri(m0 + floatArrayOf(x + bx, Y + 0.3f + alt, z + bz) + m1, c, 1f)
                m.tri(m1 + floatArrayOf(x, Y + 0.08f, z) + m0, c, 1f)
            }
        }
        // línguas de fora vermelhas e laranja, miolo amarelo que aparece entre elas
        for (i in 0..5) {
            val a = i * 2f * PI.toFloat() / 6f
            chama(CX + 0.3f * cos(a), CZ + 0.3f * sin(a), 0.13f, if (i % 2 == 0) 0.75f else 0.55f, if (i % 2 == 0) 0xff5a1f else 0xff8c1a, a * 1.7f)
        }
        chama(CX + 0.08f, CZ, 0.17f, 1.25f, 0xffa51f, 1f)
        chama(CX - 0.14f, CZ + 0.1f, 0.12f, 0.95f, 0xffd23d, 3f)
        chama(CX, CZ - 0.14f, 0.11f, 0.9f, 0xffe680, 5f)
        // fagulhas subindo
        for (i in 0..8) {
            val u = (fase + i / 9f) % 1f
            val t = i * 2.4f + u * 2f
            val s = 0.045f * (1f - u)
            m.caixa(CX + 0.3f * cos(t), Y + 0.8f + u * 1.6f, CZ + 0.3f * sin(t), s, s, s, 0xffc04a, 1f)
        }
    }
}
