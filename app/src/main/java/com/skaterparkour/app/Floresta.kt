package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.util.zip.GZIPInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import kotlin.math.*

/** Floresta mágica dos gramados do térreo (tools/casa/floresta.py -> assets/g/floresta.bin; no build,
 *  tools/casa/floresta_lod.py o converte para malha indexada com 3 níveis de detalhe). Só no mapa MINHA CASA. */
object Floresta {
    @Volatile var colisao = FloatArray(0); private set
    /** 3 níveis (perto, meio, longe) x (primeiro índice, quantos, menor vértice, maior vértice) */
    class Faixas(val v: IntArray)
    var modelos: List<Faixas> = emptyList(); private set
    class Arvore(val x: Float, val z: Float, val modelo: Int, val caixa: FloatArray) { var d = 0f; var nivel = 2 }
    var arvores: List<Arvore> = emptyList(); private set
    class Pedaco(val caixa: FloatArray, val faixas: Faixas) { var d = 0f; var nivel = 2 }
    var pedacos: List<Pedaco> = emptyList(); private set
    /** 6 por bicho: tipo, x, y, z, ângulo, parâmetro */
    var spots = FloatArray(0); private set

    private fun abrirAsset(c: Context) = DataInputStream(GZIPInputStream(c.assets.open("g/floresta.bin"), 1 shl 16).buffered(1 shl 16))
    private fun DataInputStream.i32() = Integer.reverseBytes(readInt())
    private fun DataInputStream.f32() = java.lang.Float.intBitsToFloat(i32())
    private fun DataInputStream.faixas() = Faixas(IntArray(12) { i32() })

    /** lê tudo menos a malha, deixando o fluxo no começo dos vértices */
    private fun cabecalho(s: DataInputStream) {
        val tag = ByteArray(4); s.readFully(tag)
        require(String(tag) == "FLD2") { "floresta.bin sem níveis de detalhe (rode tools/casa/floresta_lod.py)" }
        val col = FloatArray(s.i32() * 5) { s.f32() }
        val lista = List(s.i32()) {
            val b = FloatArray(6) { s.f32() }
            // folga para o vento e o sobe-e-desce da ilha
            Pedaco(floatArrayOf(b[0] - .5f, b[1] - .5f, b[2] - .5f, b[3] + .5f, b[4] + .5f, b[5] + .5f), s.faixas())
        }
        val bichos = FloatArray(s.i32() * 6) { s.f32() }
        repeat(s.i32() * 3) { s.f32() }   // luzes
        val mods = List(s.i32()) { s.faixas() }
        val arvs = List(s.i32()) {
            val x = s.f32(); val z = s.f32(); val mod = s.i32(); val r = s.f32(); val h = s.f32()
            Arvore(x, z, mod, floatArrayOf(x - r, 0f, z - r, x + r, h, z + r))
        }
        colisao = col; spots = bichos; modelos = mods; arvores = arvs; pedacos = lista
    }

    fun carregar(c: Context) {
        if (pedacos.isNotEmpty()) return
        abrirAsset(c).use { cabecalho(it) }
    }

    /** envia a malha para os buffers da GPU em pedaços de 1 MB (nada gigante fica no heap) */
    fun subir(c: Context, vbo: Int, ibo: Int) {
        abrirAsset(c).use { s ->
            val velhasArvores = arvores; val velhos = pedacos
            cabecalho(s)
            arvores = velhasArvores; pedacos = velhos
            val pedaco = ByteArray(1 shl 20)
            val direto = ByteBuffer.allocateDirect(pedaco.size).order(ByteOrder.nativeOrder())
            fun copiar(alvo: Int, bytes: Int) {
                glBufferData(alvo, bytes, null, GL_STATIC_DRAW)
                var pos = 0
                while (pos < bytes) {
                    val k = minOf(bytes - pos, pedaco.size)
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

/** Os bichos da floresta: a malha é refeita a cada quadro, só para os que estão perto da câmera. */
object FlorestaBichos {
    private const val MAX = 36000                      // vértices
    private val v = FloatArray(MAX * 10)
    val malha: FloatBuffer = ByteBuffer.allocateDirect(MAX * 40).order(ByteOrder.nativeOrder()).asFloatBuffer()
    private var n = 0
    private const val TAU = 6.2831855f

    // esfera unitária de 8x5 gomos e um octaedro (vagalumes), 3 floats por vértice
    private fun esfera(seg: Int, stk: Int): FloatArray {
        val out = ArrayList<Float>()
        fun p(i: Int, j: Int) {
            val a = (j.toFloat() / stk - .5f) * PI.toFloat(); val u = i * TAU / seg
            out.add(cos(a) * cos(u)); out.add(sin(a)); out.add(cos(a) * sin(u))
        }
        for (j in 0 until stk) for (i in 0 until seg) {
            p(i, j); p(i + 1, j); p(i + 1, j + 1); p(i, j); p(i + 1, j + 1); p(i, j + 1)
        }
        return out.toFloatArray()
    }
    private val bola = esfera(8, 5)
    private val ponto = esfera(4, 2)

    private var longe = false
    // origem e direção do bicho que está sendo montado
    private var ox = 0f; private var oy = 0f; private var oz = 0f
    private var ca = 1f; private var sa = 0f; private var k = 1f
    private fun base(x: Float, y: Float, z: Float, ang: Float, escala: Float = 1f) {
        ox = x; oy = y; oz = z; ca = cos(ang); sa = sin(ang); k = escala
    }

    /** vértice no espaço do bicho: f = frente, l = lado, h = altura */
    private fun vert(f: Float, l: Float, h: Float, nf: Float, nl: Float, nh: Float, cor: Int, e: Float) {
        if (n >= MAX) return
        var i = n * 10
        v[i++] = ox + (f * ca - l * sa) * k; v[i++] = oy + h * k; v[i++] = oz + (f * sa + l * ca) * k
        v[i++] = nf * ca - nl * sa; v[i++] = nh; v[i++] = nf * sa + nl * ca
        v[i++] = (cor shr 16 and 255) / 255f; v[i++] = (cor shr 8 and 255) / 255f; v[i++] = (cor and 255) / 255f; v[i] = e
        n++
    }

    private fun elip(f: Float, l: Float, h: Float, rf: Float, rl: Float, rh: Float, cor: Int, e: Float = 0f, m: FloatArray = if (longe) ponto else bola) {
        var i = 0
        while (i < m.size) {
            val x = m[i]; val y = m[i + 1]; val z = m[i + 2]
            vert(f + x * rf, l + z * rl, h + y * rh, x, z, y, cor, e); i += 3
        }
    }

    /** triângulo de duas faces (asas) */
    private fun asa(f0: Float, l0: Float, h0: Float, f1: Float, l1: Float, h1: Float, f2: Float, l2: Float, h2: Float, cor: Int) {
        vert(f0, l0, h0, 0f, 0f, 1f, cor, 0f); vert(f1, l1, h1, 0f, 0f, 1f, cor, 0f); vert(f2, l2, h2, 0f, 0f, 1f, cor, 0f)
        vert(f0, l0, h0, 0f, 0f, 1f, cor, 0f); vert(f2, l2, h2, 0f, 0f, 1f, cor, 0f); vert(f1, l1, h1, 0f, 0f, 1f, cor, 0f)
    }

    private fun ruido(i: Int): Float { val s = sin(i * 12.9898f) * 43758.547f; return s - floor(s) }

    private fun coelho(x: Float, z: Float, raio: Float, fase: Float, id: Int, t: Float) {
        val ciclo = t / 3.4f + fase
        val passo = floor(ciclo).toInt() % 64
        val q = ciclo - floor(ciclo)
        fun alvoX(p: Int) = x + cos(ruido(id * 71 + p) * TAU) * raio * (.25f + .75f * ruido(id * 37 + p))
        fun alvoZ(p: Int) = z + sin(ruido(id * 71 + p) * TAU) * raio * (.25f + .75f * ruido(id * 37 + p))
        val ax = alvoX(passo); val az = alvoZ(passo); val bx = alvoX((passo + 1) % 64); val bz = alvoZ((passo + 1) % 64)
        val u = (q / .55f).coerceAtMost(1f)
        val pulo = if (u < 1f) abs(sin(u * 3f * PI.toFloat())) * .24f else 0f
        base(ax + (bx - ax) * u, pulo, az + (bz - az) * u, atan2(bz - az, bx - ax))
        val cor = if (id % 3 == 0) 0xd9b48a else 0xfdf6ee
        val orelha = if (u >= 1f) sin(t * 5f + id) * .02f else -.03f
        elip(-.03f, 0f, .17f, .2f, .15f, .17f, cor)
        elip(.16f, 0f, .36f, .12f, .11f, .11f, cor)
        elip(-.23f, 0f, .18f, .07f, .07f, .07f, 0xffffff, 0f, ponto)
        for (s in intArrayOf(-1, 1)) {
            elip(.12f + orelha, s * .055f, .55f, .03f, .042f, .14f, cor)
            elip(.15f + orelha, s * .055f, .56f, .012f, .022f, .1f, 0xffb0c4, 0f, ponto)
            elip(.26f, s * .058f, .39f, .018f, .018f, .022f, 0x2b2024, 0f, ponto)
            elip(.14f, s * .085f, .035f, .09f, .042f, .035f, cor, 0f, ponto)
        }
        elip(.285f, 0f, .345f, .016f, .022f, .013f, 0xe86a8a, 0f, ponto)
    }

    private fun quadrupede(corpo: Int, barriga: Int, pernas: Int, perna: Float, anda: Float) {
        elip(0f, 0f, perna + .14f, .34f, .16f, .17f, corpo)
        elip(.02f, 0f, perna + .07f, .26f, .13f, .1f, barriga)
        for (f in intArrayOf(-1, 1)) for (s in intArrayOf(-1, 1)) {
            val bal = anda * f * s
            elip(f * .21f + bal, s * .09f, perna * .5f + .02f, .042f, .042f, perna * .56f, pernas)
        }
    }

    private fun veado(x: Float, z: Float, ang: Float, esc: Float, id: Int, t: Float) {
        base(x, 0f, z, ang, esc)
        // abaixa a cabeça para pastar de vez em quando
        val pasta = (sin(t * .35f + id * 2.1f) * 2.2f).coerceIn(0f, 1f)
        quadrupede(0xc28a54, 0xf1dcc0, 0x8a5c3c, .46f, 0f)
        val hf = .42f + pasta * .16f; val hh = 1.04f - pasta * .68f
        for (i in 1..3) { val u = i / 4f; elip(.25f + (hf - .25f) * u, 0f, .66f + (hh - .66f) * u, .08f, .07f, .11f, 0xc28a54) }
        elip(hf + .04f, 0f, hh, .15f, .1f, .1f, 0xc28a54)
        elip(hf + .17f, 0f, hh - .025f, .07f, .06f, .055f, 0xf1dcc0, 0f, ponto)
        elip(hf + .235f, 0f, hh - .015f, .022f, .028f, .022f, 0x2b2024, 0f, ponto)
        for (s in intArrayOf(-1, 1)) {
            elip(hf + .1f, s * .09f, hh + .03f, .02f, .02f, .025f, 0x2b2024, 0f, ponto)
            elip(hf - .02f, s * .13f, hh + .08f, .035f, .08f, .04f, 0xc28a54)
            if (esc > .9f) {   // galhada com pontas que brilham
                elip(hf, s * .07f, hh + .21f, .018f, .018f, .13f, 0x6d5230, 0f, ponto)
                elip(hf + .06f, s * .13f, hh + .29f, .08f, .05f, .018f, 0x6d5230, 0f, ponto)
                elip(hf, s * .07f, hh + .35f, .026f, .026f, .026f, 0xbdf3ff, .95f, ponto)
                elip(hf + .13f, s * .17f, hh + .3f, .022f, .022f, .022f, 0xbdf3ff, .95f, ponto)
            }
        }
        for (i in 0..4) elip(-.2f + i * .09f, if (i % 2 == 0) .1f else -.1f, .755f, .025f, .025f, .018f, 0xfff6e4, 0f, ponto)
        elip(-.35f, 0f, .66f, .05f, .05f, .07f, 0xfff6e4, 0f, ponto)
    }

    private fun raposa(x: Float, z: Float, raio: Float, fase: Float, t: Float) {
        val a = t * .55f / raio.coerceAtLeast(1f) + fase
        base(x + cos(a) * raio, 0f, z + sin(a) * raio, a + TAU / 4)
        quadrupede(0xe8782f, 0xfff1e0, 0x5c3b2c, .24f, sin(t * 7f) * .07f)
        elip(.38f, 0f, .52f, .14f, .12f, .11f, 0xe8782f)
        elip(.51f, 0f, .49f, .09f, .06f, .05f, 0xfff1e0)
        elip(.6f, 0f, .5f, .022f, .025f, .022f, 0x2b2024, 0f, ponto)
        for (s in intArrayOf(-1, 1)) {
            elip(.34f, s * .08f, .65f, .03f, .045f, .09f, 0xe8782f)
            elip(.49f, s * .07f, .56f, .018f, .02f, .022f, 0x2b2024, 0f, ponto)
        }
        val rabo = sin(t * 3f) * .07f
        elip(-.42f, rabo * .5f, .45f, .18f, .09f, .09f, 0xe8782f)
        elip(-.6f, rabo, .5f, .1f, .065f, .065f, 0xfff1e0)
    }

    private fun coruja(x: Float, y: Float, z: Float, ang: Float, fase: Float, t: Float) {
        base(x, y, z, ang)
        elip(0f, 0f, .16f, .12f, .13f, .17f, 0xa9774f)
        elip(.05f, 0f, .13f, .09f, .1f, .12f, 0xf1dcc0)
        for (s in intArrayOf(-1, 1)) {
            elip(-.02f, s * .12f, .16f, .07f, .035f, .14f, 0x8a5c3c)
            elip(.07f, s * .05f, .005f, .035f, .022f, .018f, 0xffb02e, 0f, ponto)
        }
        base(x, y, z, ang + sin(t * .6f + fase * TAU) * .8f)   // a cabeça vira
        val pisca = sin(t * 1.7f + fase * 9f) > .97f
        elip(.02f, 0f, .36f, .11f, .13f, .105f, 0xa9774f)
        for (s in intArrayOf(-1, 1)) {
            elip(.11f, s * .052f, .375f, .025f, .05f, .05f, 0xfff6e4)
            elip(.135f, s * .05f, .375f, .012f, .025f, if (pisca) .004f else .025f, 0x2b2024, 0f, ponto)
            elip(.02f, s * .085f, .465f, .025f, .025f, .06f, 0x8a5c3c, 0f, ponto)
        }
        elip(.14f, 0f, .325f, .03f, .022f, .025f, 0xffb02e, 0f, ponto)
    }

    private val corPassaro = intArrayOf(0x5fb7f0, 0xf58ab0, 0xffd23f, 0x9d7ade)
    private fun passaros(x: Float, y: Float, z: Float, fase: Float, raio: Float, id: Int, t: Float) {
        for (i in 0 until 3) {
            val s = if (id % 2 == 0) 1f else -1f
            val a = s * (t * (.55f + .07f * i) + i * 2.1f) + fase
            val r = raio * (1f + .22f * i)
            base(x + cos(a) * r, y + sin(t * 1.3f + i * 2f) * .4f + i * .3f, z + sin(a) * r, a + s * TAU / 4)
            val cor = corPassaro[(id + i) % 4]
            val bate = sin(t * 11f + i * 1.7f) * .17f
            elip(0f, 0f, 0f, .14f, .065f, .065f, cor)
            elip(.14f, 0f, .04f, .06f, .055f, .055f, cor)
            elip(.21f, 0f, .035f, .035f, .015f, .013f, 0xffa52e, 0f, ponto)
            for (l in intArrayOf(-1, 1)) asa(.08f, l * .04f, .02f, -.08f, l * .04f, .02f, -.05f, l * .33f, bate, cor)
            asa(-.11f, 0f, 0f, -.27f, -.07f, .02f, -.27f, .07f, .02f, cor)
        }
    }

    /** peixes de luz do lago do santuário: nadam em volta da ilha e de vez em quando saltam */
    private fun peixes(x: Float, y: Float, z: Float, raio: Float, t: Float) {
        for (i in 0 until 5) {
            val s = if (i % 2 == 0) 1f else -1f
            val a = s * t * (.32f + .05f * i) + i * 1.26f
            val r = raio * (.62f + .09f * i) + sin(t * .7f + i) * .12f
            val ciclo = (t * .13f + i * .217f) % 1f
            val u = ciclo / .09f
            val salto = if (u < 1f) sin(u * PI.toFloat()) * .55f else 0f
            base(x + cos(a) * r * 1.2f, y + salto, z + sin(a) * r, atan2(cos(a) * s, -sin(a) * s * 1.2f))
            val cor = corPeixe[i % 4]
            val rabo = sin(t * 7f + i * 2f) * .07f
            elip(0f, 0f, 0f, .2f, .085f, .065f, cor, .55f)
            elip(.05f, 0f, .035f, .09f, .05f, .04f, 0xfff6e4, .55f, ponto)
            asa(-.17f, 0f, .01f, -.34f, rabo - .09f, .03f, -.34f, rabo + .09f, .03f, cor)
            for (l in intArrayOf(-1, 1)) {
                asa(.04f, l * .06f, .01f, -.07f, l * .06f, .01f, -.08f, l * .17f, .01f, cor)
                elip(.15f, l * .045f, .04f, .014f, .014f, .014f, 0x2b2024, 0f, ponto)
            }
        }
    }
    private val corPeixe = intArrayOf(0xff9a4d, 0xffb0d8, 0xfff1b8, 0xc9a6ff)

    private val corBorboleta = intArrayOf(0xffb0cc, 0x8fe8ff, 0xffd86b, 0xc4a6f5)
    private fun borboletas(x: Float, y: Float, z: Float, raio: Float, id: Int, t: Float) {
        for (i in 0 until 3) {
            val f = id * 1.7f + i * 2.4f
            val px = x + sin(t * .41f + f) * raio * .7f + sin(t * 1.3f + f * 2f) * .25f
            val pz = z + cos(t * .33f + f * 1.3f) * raio * .7f
            base(px, y + sin(t * 1.9f + f) * .3f, pz, t * .4f + f)
            val abre = abs(sin(t * 9f + f))
            val cor = corBorboleta[(id + i) % 4]
            for (l in intArrayOf(-1, 1)) {
                asa(.02f, 0f, 0f, .12f, l * (.05f + .08f * abre), .11f * (1f - abre) + .02f, -.02f, l * (.06f + .09f * abre), .09f * (1f - abre), cor)
                asa(-.01f, 0f, 0f, -.03f, l * (.04f + .07f * abre), .07f * (1f - abre), -.11f, l * .06f * abre, .03f, cor)
            }
            elip(0f, 0f, 0f, .06f, .012f, .012f, 0x3a2b30, 0f, ponto)
        }
    }

    private fun vagalumes(x: Float, y: Float, z: Float, quantos: Int, id: Int, t: Float) {
        base(0f, 0f, 0f, 0f)
        for (i in 0 until quantos) {
            val a = ruido(id * 53 + i) * TAU; val r = .4f + 3.2f * ruido(id * 29 + i)
            val px = x + cos(a) * r + sin(t * .5f + a * 3f) * .5f
            val pz = z + sin(a) * r + cos(t * .4f + a * 5f) * .5f
            val py = y + (ruido(id * 17 + i) - .4f) * 1.3f + sin(t * .9f + a * 2f) * .25f
            val tam = .012f + .022f * max(0f, sin(t * 2.2f + a * 7f))
            elip(px, pz, py, tam, tam, tam, if (i % 3 == 0) 0xbdf3ff else 0xfff3a0, .95f, ponto)
        }
    }

    /** monta os bichos perto da câmera; devolve o número de vértices */
    fun montar(cx: Float, cz: Float, t: Float, unicornios: Unicornios, escondido: (Float, Float, Float, Float) -> Boolean): Int {
        n = 0
        val s = Floresta.spots
        var i = 0; var id = 0
        while (i < s.size) {
            val x = s[i + 1]; val y = s[i + 2]; val z = s[i + 3]; val ang = s[i + 4]; val par = s[i + 5]
            val dx = x - cx; val dz = z - cz
            val tipo = s[i].toInt()
            val chao = tipo == 0 || tipo == 5 || tipo == 6   // coelho, veado e raposa andam no chão
            // até onde o bicho anda em volta do ponto dele
            val alcance = when (tipo) { 0, 3, 6, 7 -> par * 1.3f + 1.5f; 2 -> par * 1.5f + 1f; 4 -> 4.5f; else -> 2f }
            longe = dx * dx + dz * dz > Config.bichosSimples * Config.bichosSimples
            if (dx * dx + dz * dz < Config.bichosAte * Config.bichosAte && !escondido(x, if (chao) 0f else y, z, alcance)) when (tipo) {
                0 -> coelho(x, z, par, ang, id, t)
                1 -> coruja(x, y, z, ang, par, t)
                2 -> passaros(x, y, z, ang, par, id, t)
                3 -> borboletas(x, y, z, par, id, t)
                4 -> vagalumes(x, y, z, par.toInt(), id, t)
                5 -> veado(x, z, ang, par, id, t)
                6 -> raposa(x, z, par, ang, t)
                7 -> peixes(x, y, z, par, t)
            }
            i += 6; id++
        }
        // brilhos dos unicórnios (rastro nos cascos, capim mágico, ponta do chifre)
        base(0f, 0f, 0f, 0f); longe = false
        unicornios.brilhos { x, y, z, tam, cor -> elip(x, z, y, tam, tam, tam, cor, .95f, ponto) }
        malha.position(0); malha.put(v, 0, n * 10); malha.position(0)
        return n
    }
}
