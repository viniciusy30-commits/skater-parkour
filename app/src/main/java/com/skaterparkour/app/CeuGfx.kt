package com.skaterparkour.app

import android.content.Context
import android.graphics.BitmapFactory
import android.opengl.GLES30.*
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder
import org.json.JSONObject
import kotlin.math.*

/**
 * O céu do mapa: Via Láctea (cubemap), aurora, galáxias e nebulosas, 7 mil estrelas, constelações, sistema solar
 * em esferas com textura e luz, luas em órbita, asteroides, cometas e chuva de meteoros.
 * Dados: assets/g/ceu.glsl (shaders), ceu.json (astros), ceu.bin (estrelas), ceu_*.jpg
 * (gerados por tools/casa/gen_ceu.py, ceu_fundo.py e ceu_texturas.py). Tudo é desenhado "no fundo" (profundidade 1).
 */
class CeuGfx(private val ctx: Context) {
    private class Objeto(val tex: Int, val d: FloatArray, val raio: Float, val rot: Float, val brilho: Float)
    private class Planeta(val tex: Int, val d: FloatArray, val raio: Float, val tipo: Int, val eixo: FloatArray, val pa: Float,
                          val giro: Float, val luz: FloatArray, val atm: FloatArray)
    private class Lua(val de: Int, val orbita: Float, val periodo: Float, val raio: Float, val tex: Int, val cor: FloatArray, val fase: Float, val achata: Float)

    private class Prog(val id: Int) {
        private val locais = HashMap<String, Int>()
        fun u(n: String) = locais.getOrPut(n) { glGetUniformLocation(id, n) }
    }

    private lateinit var pFundo: Prog; private lateinit var pObjeto: Prog; private lateinit var pPlaneta: Prog
    private lateinit var pRocha: Prog; private lateinit var pCauda: Prog; private lateinit var pEstrelas: Prog; private lateinit var pLinhas: Prog
    private var cubo = 0; private var ruido = 0; private var anel = 0; private var rochaTex = 0
    private var vazio = 0; private var vaoEstrelas = 0; private var nEstrelas = 0; private var vaoLinhas = 0; private var nLinhas = 0
    private val objetos = ArrayList<Objeto>(); private val planetas = ArrayList<Planeta>(); private val luas = ArrayList<Lua>()
    private var pronto = false

    // câmera do quadro atual
    private val frente = FloatArray(3); private var foco = 2f; private var meiaDiag = 0.8f; private var alturaPx = 1080f
    private val vista = IntArray(4)

    private fun compilar(fontes: Map<String, String>, v: String, f: String): Prog {
        fun sh(tipo: Int, nome: String): Int {
            val s = glCreateShader(tipo); glShaderSource(s, fontes.getValue(nome)); glCompileShader(s)
            val ok = IntArray(1); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0)
            require(ok[0] != 0) { "shader céu $nome: " + glGetShaderInfoLog(s) }
            return s
        }
        val p = glCreateProgram()
        glAttachShader(p, sh(GL_VERTEX_SHADER, v)); glAttachShader(p, sh(GL_FRAGMENT_SHADER, f)); glLinkProgram(p)
        val ok = IntArray(1); glGetProgramiv(p, GL_LINK_STATUS, ok, 0)
        require(ok[0] != 0) { "link céu $f: " + glGetProgramInfoLog(p) }
        return Prog(p)
    }

    private fun parametros(alvo: Int, repete: Boolean) {
        glTexParameteri(alvo, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(alvo, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(alvo, GL_TEXTURE_WRAP_S, if (repete) GL_REPEAT else GL_CLAMP_TO_EDGE)
        glTexParameteri(alvo, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    }

    private fun imagem(alvo: Int, arquivo: String) {
        val bmp = ctx.assets.open("g/$arquivo").use { BitmapFactory.decodeStream(it) }
        GLUtils.texImage2D(alvo, 0, bmp, 0); bmp.recycle()
    }

    private fun textura(arquivo: String, repete: Boolean): Int {
        val t = IntArray(1); glGenTextures(1, t, 0); glBindTexture(GL_TEXTURE_2D, t[0])
        imagem(GL_TEXTURE_2D, arquivo); glGenerateMipmap(GL_TEXTURE_2D); parametros(GL_TEXTURE_2D, repete)
        return t[0]
    }

    private fun direcao(az: Float, el: Float): FloatArray {
        val a = az * PI.toFloat() / 180f; val e = el * PI.toFloat() / 180f
        return floatArrayOf(cos(e) * cos(a), sin(e), cos(e) * sin(a))
    }

    fun preparar() {
        if (pronto) return
        val texto = ctx.assets.open("g/ceu.glsl").use { it.readBytes() }.toString(Charsets.UTF_8)
        val fontes = texto.split("//@ ").drop(1).associate { it.substringBefore('\n').trim() to it.substringAfter('\n') }
        pFundo = compilar(fontes, "fundo.v", "fundo.f")
        pObjeto = compilar(fontes, "quadro.v", "objeto.f")
        pPlaneta = compilar(fontes, "quadro.v", "planeta.f")
        pRocha = compilar(fontes, "quadro.v", "rocha.f")
        pCauda = compilar(fontes, "quadro.v", "cauda.f")
        pEstrelas = compilar(fontes, "estrelas.v", "estrelas.f")
        pLinhas = compilar(fontes, "linhas.v", "linhas.f")

        glActiveTexture(GL_TEXTURE10)
        val t = IntArray(1)
        glGenTextures(1, t, 0); cubo = t[0]; glBindTexture(GL_TEXTURE_CUBE_MAP, cubo)
        for (i in 0..5) imagem(GL_TEXTURE_CUBE_MAP_POSITIVE_X + i, "ceu_fundo$i.jpg")
        glGenerateMipmap(GL_TEXTURE_CUBE_MAP); parametros(GL_TEXTURE_CUBE_MAP, false)
        glGenTextures(1, t, 0); ruido = t[0]; glBindTexture(GL_TEXTURE_2D, ruido)
        val sorteio = java.util.Random(11L); val bytes = ByteArray(256 * 256); sorteio.nextBytes(bytes)
        val buf = ByteBuffer.allocateDirect(bytes.size); buf.put(bytes); buf.position(0)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, 256, 256, 0, GL_RED, GL_UNSIGNED_BYTE, buf)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        anel = textura("ceu_anel.png", false)

        val j = JSONObject(ctx.assets.open("g/ceu.json").use { it.readBytes() }.toString(Charsets.UTF_8))
        val cache = HashMap<String, Int>()
        fun tex(nome: String, repete: Boolean) = cache.getOrPut(nome) { textura("ceu_$nome.jpg", repete) }
        fun JSONObject.f(n: String) = getDouble(n).toFloat()
        fun JSONObject.v(n: String) = getJSONArray(n).let { a -> FloatArray(a.length()) { a.getDouble(it).toFloat() } }
        val os = j.getJSONArray("objetos")
        for (i in 0 until os.length()) os.getJSONObject(i).let {
            objetos.add(Objeto(tex(it.getString("tex"), false), direcao(it.f("az"), it.f("el")), it.f("raio"), it.f("rot"), it.f("brilho")))
        }
        val ps = j.getJSONArray("planetas")
        for (i in 0 until ps.length()) ps.getJSONObject(i).let {
            val inc = it.f("inc"); val pa = it.f("pa"); val c = cos(pa); val s = sin(pa); val ci = cos(inc); val si = sin(inc)
            // linhas = eixos do astro vistos pela câmera (o do meio é o eixo de rotação); enviado por colunas
            val eixo = floatArrayOf(c, -ci * s, si * s, s, ci * c, -si * c, 0f, si, ci)
            planetas.add(Planeta(tex(it.getString("tex"), true), direcao(it.f("az"), it.f("el")), it.f("raio"), it.getInt("tipo"),
                eixo, pa, it.f("giro"), it.v("luz"), it.v("atm")))
        }
        val ls = j.getJSONArray("luas")
        for (i in 0 until ls.length()) ls.getJSONObject(i).let {
            luas.add(Lua(it.getInt("de"), it.f("orbita"), it.f("periodo"), it.f("raio"), tex(it.getString("tex"), true), it.v("cor"), it.f("fase"), it.f("achata")))
        }
        rochaTex = tex("mercurio", true)

        val dados = ByteBuffer.wrap(ctx.assets.open("g/ceu.bin").use { it.readBytes() }).order(ByteOrder.LITTLE_ENDIAN)
        fun malha(porVertice: Int, tamanhos: IntArray): Pair<Int, Int> {
            val n = dados.int
            val bloco = ByteBuffer.allocateDirect(n * porVertice * 4).order(ByteOrder.nativeOrder())
            val fb = bloco.asFloatBuffer()
            for (i in 0 until n * porVertice) fb.put(dados.float)
            val vao = IntArray(1); glGenVertexArrays(1, vao, 0); glBindVertexArray(vao[0])
            val vbo = IntArray(1); glGenBuffers(1, vbo, 0); glBindBuffer(GL_ARRAY_BUFFER, vbo[0])
            glBufferData(GL_ARRAY_BUFFER, n * porVertice * 4, bloco, GL_STATIC_DRAW)
            var inicio = 0
            for ((k, q) in tamanhos.withIndex()) {
                glEnableVertexAttribArray(k); glVertexAttribPointer(k, q, GL_FLOAT, false, porVertice * 4, inicio * 4); inicio += q
            }
            glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
            return vao[0] to n
        }
        malha(8, intArrayOf(3, 3, 2)).let { vaoEstrelas = it.first; nEstrelas = it.second }
        malha(5, intArrayOf(3, 2)).let { vaoLinhas = it.first; nLinhas = it.second }
        val v = IntArray(1); glGenVertexArrays(1, v, 0); vazio = v[0]
        glActiveTexture(GL_TEXTURE0)
        pronto = true
    }

    private fun usar(p: Prog, vp: FloatArray, cam: FloatArray) {
        glUseProgram(p.id)
        glUniformMatrix4fv(p.u("vp"), 1, false, vp, 0)
        glUniform3f(p.u("cam"), cam[0], cam[1], cam[2])
    }

    private fun ligar(unidade: Int, textura: Int, p: Prog, nome: String) {
        glActiveTexture(GL_TEXTURE0 + unidade); glBindTexture(GL_TEXTURE_2D, textura); glUniform1i(p.u(nome), unidade)
    }

    /** está (ao menos em parte) dentro da tela? */
    private fun visivel(d: FloatArray, raioRad: Float): Boolean =
        d[0] * frente[0] + d[1] * frente[1] + d[2] * frente[2] > cos(min(3.1f, meiaDiag + raioRad))

    private fun raioPx(raioGraus: Float) = tan(raioGraus * PI.toFloat() / 180f) * foco * alturaPx * 0.5f

    /** quadrado virado para o observador: direção, raio angular e rotação */
    private fun quadro(p: Prog, d: FloatArray, raioGraus: Float, rot: Float, folga: Float = 1f) {
        var rx = -d[2]; var rz = d[0]; val n = max(1e-4f, hypot(rx, rz)); rx /= n; rz /= n       // direita = d x (0,1,0)
        val ux = -rz * d[1]; val uy = rz * d[0] - rx * d[2]; val uz = rx * d[1]                  // cima = direita x d
        val s = tan(raioGraus * PI.toFloat() / 180f) * folga
        val c = cos(rot) * s; val q = sin(rot) * s
        glUniform3f(p.u("centro"), d[0], d[1], d[2])
        glUniform3f(p.u("lado"), rx * c + ux * q, uy * q, rz * c + uz * q)
        glUniform3f(p.u("cima"), ux * c - rx * q, uy * c, uz * c - rz * q)
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
    }

    /** direção deslocada de d, em unidades do plano tangente (x para a direita, y para cima) */
    private fun desviar(d: FloatArray, x: Float, y: Float): FloatArray {
        var rx = -d[2]; var rz = d[0]; val n = max(1e-4f, hypot(rx, rz)); rx /= n; rz /= n
        val ux = -rz * d[1]; val uy = rz * d[0] - rx * d[2]; val uz = rx * d[1]
        val a = d[0] + rx * x + ux * y; val b = d[1] + uy * y; val c = d[2] + rz * x + uz * y
        val m = sqrt(a * a + b * b + c * c)
        return floatArrayOf(a / m, b / m, c / m)
    }

    private fun esfera(d: FloatArray, raio: Float, tex: Int, tipo: Int, eixo: FloatArray, giro: Float, luz: FloatArray,
                       atm: FloatArray, cor: FloatArray) {
        val folga = if (tipo == 2) 2.36f else 1.45f
        if (!visivel(d, raio * folga * PI.toFloat() / 180f)) return
        val r = max(1f, raioPx(raio))
        val p = pPlaneta
        ligar(10, tex, p, "tx")
        glUniform1i(p.u("tipo"), tipo)
        glUniformMatrix3fv(p.u("eixo"), 1, false, eixo, 0)
        glUniform1f(p.u("giro"), giro)
        glUniform3f(p.u("luz"), luz[0], luz[1], luz[2])
        glUniform3f(p.u("atm"), atm[0], atm[1], atm[2])
        glUniform3f(p.u("tinta"), cor[0], cor[1], cor[2])
        glUniform1f(p.u("folga"), folga)
        glUniform1f(p.u("px"), 1.6f / r)
        glUniform1f(p.u("nivel"), max(0f, ln(163f / r) / ln(2f)))
        quadro(p, d, raio, 0f, folga)
    }

    private val branco = floatArrayOf(1f, 1f, 1f); private val semAtm = floatArrayOf(0f, 0f, 0f)

    private fun sistemaSolar(vp: FloatArray, cam: FloatArray, t: Float) {
        usar(pPlaneta, vp, cam)
        ligar(11, anel, pPlaneta, "anel"); ligar(12, ruido, pPlaneta, "ruido")
        for ((k, pl) in planetas.withIndex()) {
            val raio = tan(pl.raio * PI.toFloat() / 180f)
            fun satelites(atras: Boolean) {
                for (l in luas) {
                    if (l.de != k) continue
                    val a = l.fase + t * 6.2832f / l.periodo
                    if ((sin(a) > 0f) != atras) continue
                    val x = cos(a) * l.orbita * raio; val y = sin(a) * l.orbita * raio * l.achata
                    val c = cos(pl.pa); val s = sin(pl.pa)
                    esfera(desviar(pl.d, x * c - y * s, x * s + y * c), l.raio, l.tex, 0, pl.eixo, t * 0.1f + l.fase, pl.luz, semAtm, l.cor)
                }
            }
            satelites(true)
            esfera(pl.d, pl.raio, pl.tex, pl.tipo, pl.eixo, t * pl.giro, pl.luz, pl.atm, branco)
            satelites(false)
        }
    }

    /** pedras que cruzam o céu girando, em fila solta */
    private fun asteroides(vp: FloatArray, cam: FloatArray, t: Float) {
        usar(pRocha, vp, cam)
        ligar(10, rochaTex, pRocha, "tx"); ligar(12, ruido, pRocha, "ruido")
        for (i in 0 until 11) {
            val h = sorte(i, 1); val g = sorte(i, 2)
            val az = 62f + i * 5.5f + h * 9f + t * (0.55f + g * 0.12f)
            val el = 3f + (g - 0.5f) * 11f + 2.5f * sin(t * 0.06f + i)
            val raio = 0.18f + 1.0f * h * h * h
            val d = direcao(az, el)
            if (!visivel(d, raio * 0.03f)) continue
            glUniform1f(pRocha.u("giro"), t * (0.1f + 0.35f * g) * (if (i % 2 == 0) 1f else -1f) + i)
            glUniform1f(pRocha.u("semente"), i * 3.17f)
            quadro(pRocha, d, raio, 0f, 1.25f)
        }
    }

    private fun sorte(a: Int, b: Int): Float {
        var x = a * 374761393 + b * 668265263
        x = (x xor (x ushr 13)) * 1274126177
        return ((x xor (x ushr 16)) and 0xffffff) / 16777216f
    }

    /** cauda do cometa ou risco do meteoro: cabeça em d, indo na direção (vx, vy) do plano tangente */
    private fun cauda(d: FloatArray, vx: Float, vy: Float, comp: Float, larg: Float, forca: Float, meteoro: Boolean) {
        val meio = tan(comp * PI.toFloat() / 360f)
        if (!visivel(d, comp * PI.toFloat() / 180f)) return
        var rx = -d[2]; var rz = d[0]; val n = max(1e-4f, hypot(rx, rz)); rx /= n; rz /= n
        val ux = -rz * d[1]; val uy = rz * d[0] - rx * d[2]; val uz = rx * d[1]
        val m = max(1e-4f, hypot(vx, vy)); val a = vx / m; val b = vy / m
        val lx = rx * a + ux * b; val ly = uy * b; val lz = rz * a + uz * b          // para a cabeça
        val sinal = if (a >= 0f) 1f else -1f                                          // a poeira curva sempre para cima
        val cx = (-rx * b + ux * a) * sinal; val cy = (uy * a) * sinal; val cz = (-rz * b + uz * a) * sinal
        val meiaL = tan(larg * PI.toFloat() / 360f)
        val p = pCauda
        glUniform1f(p.u("forca"), forca); glUniform1f(p.u("meteoro"), if (meteoro) 1f else 0f)
        glUniform3f(p.u("centro"), d[0] - lx * meio * 0.88f, d[1] - ly * meio * 0.88f, d[2] - lz * meio * 0.88f)
        glUniform3f(p.u("lado"), lx * meio, ly * meio, lz * meio)
        glUniform3f(p.u("cima"), cx * meiaL, cy * meiaL, cz * meiaL)
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
    }

    private fun cometasEMeteoros(vp: FloatArray, cam: FloatArray, t: Float) {
        usar(pCauda, vp, cam)
        ligar(12, ruido, pCauda, "ruido")
        glUniform1f(pCauda.u("t"), t)
        // az, el, graus/s em az e el, comprimento, largura, ciclo (s), começo (s), força
        for (c in COMETAS) {
            val s = (t + c[7]) % c[6]
            val forca = c[8] * min(1f, s / 6f) * min(1f, (c[6] - s) / 6f)
            cauda(direcao(c[0] + c[2] * s, c[1] + c[3] * s), c[2], c[3], c[4], c[5], forca, false)
        }
        // estrelas cadentes: cinco "vagas", cada uma sorteia um lugar novo a cada ciclo
        for (k in 0 until 5) {
            val ciclo = 2.6f + k * 1.15f
            val agora = t + k * 1.9f
            val volta = (agora / ciclo).toInt()
            val s = agora - volta * ciclo
            if (s > 0.9f) continue
            val az = sorte(volta, k * 5 + 1) * 360f; val el = -30f + sorte(volta, k * 5 + 2) * 85f
            val ang = -0.35f - sorte(volta, k * 5 + 3) * 2.4f
            val vx = cos(ang); val vy = sin(ang)
            val d = desviar(direcao(az, el), vx * s * 0.42f, vy * s * 0.42f)
            val forca = sin(s / 0.9f * PI.toFloat())
            cauda(d, vx, vy, 6f + 7f * sorte(volta, k * 5 + 4), 0.55f, forca, true)
        }
    }

    fun desenhar(vp: FloatArray, invVP: FloatArray, cam: FloatArray, t: Float) {
        preparar()
        glGetIntegerv(GL_VIEWPORT, vista, 0)
        alturaPx = max(1f, vista[3].toFloat())
        val ex = sqrt(vp[0] * vp[0] + vp[4] * vp[4] + vp[8] * vp[8])
        foco = max(0.1f, sqrt(vp[1] * vp[1] + vp[5] * vp[5] + vp[9] * vp[9]))
        meiaDiag = atan(hypot(1f / max(0.1f, ex), 1f / foco))
        val w = max(1e-4f, sqrt(vp[3] * vp[3] + vp[7] * vp[7] + vp[11] * vp[11]))
        frente[0] = vp[3] / w; frente[1] = vp[7] / w; frente[2] = vp[11] / w

        glBindVertexArray(vazio); glBindBuffer(GL_ARRAY_BUFFER, 0)
        // depois do cenário, na profundidade 1: só pinta os pixels que sobraram
        glEnable(GL_DEPTH_TEST); glDepthRangef(1f, 1f); glDepthFunc(GL_LEQUAL); glDepthMask(false); glDisable(GL_BLEND)

        usar(pFundo, vp, cam)
        glUniformMatrix4fv(pFundo.u("inv"), 1, false, invVP, 0)
        glUniform1f(pFundo.u("t"), t)
        glActiveTexture(GL_TEXTURE10); glBindTexture(GL_TEXTURE_CUBE_MAP, cubo); glUniform1i(pFundo.u("ceu"), 10)
        ligar(12, ruido, pFundo, "ruido")
        glDrawArrays(GL_TRIANGLES, 0, 3)

        // galáxias e nebulosas
        glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR)
        usar(pObjeto, vp, cam)
        for (o in objetos) {
            if (!visivel(o.d, o.raio * 1.42f * PI.toFloat() / 180f)) continue
            ligar(10, o.tex, pObjeto, "tx")
            glUniform1f(pObjeto.u("brilho"), o.brilho)
            quadro(pObjeto, o.d, o.raio, o.rot)
        }

        // estrelas e constelações
        glBlendFunc(GL_ONE, GL_ONE)
        usar(pEstrelas, vp, cam)
        glUniform1f(pEstrelas.u("t"), t)
        val zoom = max(1f, foco / 2f)
        glUniform1f(pEstrelas.u("escala"), alturaPx / 1080f * zoom.pow(0.18f))
        glBindVertexArray(vaoEstrelas); glDrawArrays(GL_POINTS, 0, nEstrelas)
        usar(pLinhas, vp, cam)
        glUniform1f(pLinhas.u("t"), t)
        glBindVertexArray(vaoLinhas); glDrawArrays(GL_TRIANGLES, 0, nLinhas)
        glBindVertexArray(vazio)
        cometasEMeteoros(vp, cam, t)

        // planetas, luas e asteroides (cobrem o que está atrás deles)
        glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA)
        sistemaSolar(vp, cam, t)
        asteroides(vp, cam, t)

        glDisable(GL_BLEND); glDepthMask(true); glDepthRangef(0f, 1f); glDepthFunc(GL_LESS)
        glBindVertexArray(0)
        glActiveTexture(GL_TEXTURE0)
    }

    private companion object {
        val COMETAS = arrayOf(
            floatArrayOf(195f, 8f, 0.42f, 0.09f, 30f, 13f, 150f, 40f, 1.0f),
            floatArrayOf(20f, 34f, 1.3f, -0.45f, 17f, 7f, 75f, 20f, 0.85f),
            floatArrayOf(330f, 2f, -0.8f, 0.28f, 13f, 5.5f, 95f, 55f, 0.7f)
        )
    }
}
