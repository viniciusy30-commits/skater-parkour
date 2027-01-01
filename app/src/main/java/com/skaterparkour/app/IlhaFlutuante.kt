package com.skaterparkour.app

import android.content.Context
import android.opengl.GLES30.*
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.zip.GZIPInputStream
import kotlin.math.*

/**
 * Mapa "Ilha do Mar" (assets/g/ilhaf.binz, gerado por tools/casa/ilha_flutuante.py).
 * Chão e colisões saem de duas grades: chao = onde se pisa; topo = altura que barra o caminho
 * (só passa quem está acima; lá em cima dá para ficar de pé: telhado, borda da fonte, corrimão).
 */
object IlhaFlutuante {
    const val SPAWN_X = -6f
    const val SPAWN_Z = -9f
    private const val PASSO = 0.45f      // maior degrau que se sobe andando

    private class Grade(val n: Int, val g0: Float, val cel: Float, val chao: ShortArray, val topo: ShortArray, val caixas: FloatArray, val pisos: FloatArray, val paredes: FloatArray)
    @Volatile private var grade: Grade? = null
    private var ux = Float.NaN
    private var uz = Float.NaN

    private fun ler(ctx: Context) = GZIPInputStream(ctx.assets.open("g/ilhaf.binz")).use { DataInputStream(it).readBytes() }

    fun carregar(ctx: Context) {
        if (grade != null) return
        val b = ByteBuffer.wrap(ler(ctx)).order(ByteOrder.LITTLE_ENDIAN)
        val n = b.int; val nv = b.int; val ni = b.int
        b.position(12 + n * 40 + nv * 20 + ni * 4)
        val ng = b.int; val g0 = b.float; val cel = b.float
        val chao = ShortArray(ng * ng) { b.short }
        val topo = ShortArray(ng * ng) { b.short }
        val caixas = FloatArray(b.int * 6) { b.float }
        val pisos = FloatArray(b.int * 5) { b.float }     // x0, x1, z0, z1, y
        val paredes = FloatArray(b.int * 6) { b.float }   // x0, x1, y0, y1, z0, z1
        grade = Grade(ng, g0, cel, chao, topo, caixas, pisos, paredes)
    }

    /** chamado ao (re)entrar no mapa: esquece a última posição boa */
    fun reiniciar() { ux = Float.NaN; uz = Float.NaN }

    private fun celula(g: Grade, x: Float, z: Float): Int {
        val i = floor((x - g.g0) / g.cel).toInt(); val j = floor((z - g.g0) / g.cel).toInt()
        return if (i < 0 || j < 0 || i >= g.n || j >= g.n) -1 else j * g.n + i
    }

    private fun topoEm(g: Grade, x: Float, z: Float): Float { val k = celula(g, x, z); return if (k < 0) 99f else g.topo[k] * 0.01f }

    /** chão suavizado entre células vizinhas; nas quinas (penhasco, muro) vale a célula */
    private fun chaoEm(g: Grade, x: Float, z: Float): Float {
        val k = celula(g, x, z)
        if (k < 0) return -3f
        val fx = (x - g.g0) / g.cel - 0.5f; val fz = (z - g.g0) / g.cel - 0.5f
        val i = floor(fx).toInt().coerceIn(0, g.n - 2); val j = floor(fz).toInt().coerceIn(0, g.n - 2)
        val a = g.chao[j * g.n + i] * 0.01f; val b = g.chao[j * g.n + i + 1] * 0.01f
        val c = g.chao[(j + 1) * g.n + i] * 0.01f; val d = g.chao[(j + 1) * g.n + i + 1] * 0.01f
        if (max(max(a, b), max(c, d)) - min(min(a, b), min(c, d)) > 0.45f) return g.chao[k] * 0.01f
        val tx = (fx - i).coerceIn(0f, 1f); val tz = (fz - j).coerceIn(0f, 1f)
        return (a + (b - a) * tx) * (1f - tz) + (c + (d - c) * tx) * tz
    }

    fun dentro(x: Float, z: Float): Boolean { val g = grade ?: return true; return topoEm(g, x, z) < 90f }

    /** a casa e o deque: ali o pulo é o normal */
    fun pertoDaCasa(x: Float, z: Float): Boolean = x > -20f && x < 8f && z > 11f && z < 30f

    /** altura do chão para quem está com os pés em y (sem y: o terreno, usado pela câmera) */
    fun altura(x: Float, z: Float, y: Float): Float {
        val base = alturaTerreno(x, z, y)
        val g = grade ?: return base
        if (y.isNaN()) return base
        var h = base
        val p = g.pisos
        var i = 0
        while (i < p.size) {   // assoalhos, andar de cima e degraus: o mais alto que ele alcança
            if (x >= p[i] && x <= p[i + 1] && z >= p[i + 2] && z <= p[i + 3] && p[i + 4] <= y + PASSO && p[i + 4] > h) h = p[i + 4]
            i += 5
        }
        return h
    }

    private fun alturaTerreno(x: Float, z: Float, y: Float): Float {
        val g = grade ?: return Casa.BASE
        val c = chaoEm(g, x, z)
        if (y.isNaN()) return c
        val t = topoEm(g, x, z)
        if (t < 90f && t > c + 0.03f && y + PASSO >= t) return t
        if (c <= y + PASSO) return c
        // parede ou penhasco subindo à frente: continua valendo o chão de onde ele está
        if (!ux.isNaN() && abs(x - ux) < 3f && abs(z - uz) < 3f) {
            val cu = chaoEm(g, ux, uz)
            if (cu <= y + PASSO) return cu
        }
        return y - 1f
    }

    private fun livre(g: Grade, x: Float, z: Float, y: Float, r: Float): Boolean {
        val lim = y + PASSO
        val w = g.paredes
        var i = 0
        while (i < w.size) {
            if (w[i + 3] > lim && w[i + 2] < y + 1.5f && x > w[i] - r && x < w[i + 1] + r && z > w[i + 4] - r && z < w[i + 5] + r) return false
            i += 6
        }
        return topoEm(g, x, z) <= lim && topoEm(g, x - r, z) <= lim && topoEm(g, x + r, z) <= lim &&
            topoEm(g, x, z - r) <= lim && topoEm(g, x, z + r) <= lim
    }

    /** não deixa atravessar paredes, penhascos, troncos nem entrar na água funda; desliza ao longo deles */
    fun prender(f: Fighter, raio: Float) {
        val g = grade ?: return
        if (livre(g, f.x, f.z, f.y, raio)) { ux = f.x; uz = f.z; return }
        if (!ux.isNaN() && abs(f.x - ux) < 1.5f && abs(f.z - uz) < 1.5f) {
            if (livre(g, f.x, uz, f.y, raio)) { f.z = uz; ux = f.x; return }
            if (livre(g, ux, f.z, f.y, raio)) { f.x = ux; uz = f.z; return }
            if (livre(g, ux, uz, f.y, raio)) { f.x = ux; f.z = uz; return }
        }
        // sem posição boa por perto (caiu rente a um muro): vai para o ponto livre mais próximo
        for (passo in 1..24) {
            val d = passo * 0.15f
            for (k in 0 until 16) {
                val a = k * (PI.toFloat() / 8f)
                val x = f.x + cos(a) * d; val z = f.z + sin(a) * d
                if (livre(g, x, z, f.y, raio)) { f.x = x; f.z = z; ux = x; uz = z; return }
            }
        }
        if (!ux.isNaN()) { f.x = ux; f.z = uz }
    }

    /** fração (0..1) do caminho alvo → câmera que está livre de terreno e da casa */
    fun camLivre(ax: Float, ay: Float, az: Float, bx: Float, by: Float, bz: Float): Float {
        val g = grade ?: return 1f
        val c = g.caixas
        for (k in 1..28) {
            val t = k / 28f
            val x = ax + (bx - ax) * t; val y = ay + (by - ay) * t; val z = az + (bz - az) * t
            var bate = chaoEm(g, x, z) + 0.12f > y
            var i = 0
            while (!bate && i < c.size) {
                bate = x > c[i] - 0.15f && x < c[i + 1] + 0.15f && y > c[i + 2] && y < c[i + 3] + 0.15f && z > c[i + 4] - 0.15f && z < c[i + 5] + 0.15f
                i += 6
            }
            if (bate) return (k - 1) / 28f
        }
        return 1f
    }
}

/** céu, mar e a malha da ilha, com shaders próprios (luz de fim de tarde) */
class IlhaGfx(private val ctx: Context) {
    private val ids = IntArray(2)
    private val tex = IntArray(1)
    private var caixas = arrayOf<FloatArray>()
    private var faixas = arrayOf<IntArray>()
    private var progCeu = 0
    private var progIlha = 0
    private val inv = FloatArray(16)
    private val planos = FloatArray(24)
    private val tela = ByteBuffer.allocateDirect(24).order(ByteOrder.nativeOrder()).asFloatBuffer().apply {
        put(floatArrayOf(-1f, -1f, 3f, -1f, -1f, 3f)); position(0)
    }

    private fun programa(vs: String, fs: String): Int {
        fun sh(tipo: Int, src: String): Int {
            val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s)
            val ok = IntArray(1); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0)
            check(ok[0] == GL_TRUE) { "shader da ilha: " + glGetShaderInfoLog(s) }
            return s
        }
        val p = glCreateProgram()
        glAttachShader(p, sh(GL_VERTEX_SHADER, vs)); glAttachShader(p, sh(GL_FRAGMENT_SHADER, fs))
        glLinkProgram(p)
        val ok = IntArray(1); glGetProgramiv(p, GL_LINK_STATUS, ok, 0)
        check(ok[0] == GL_TRUE) { "programa da ilha: " + glGetProgramInfoLog(p) }
        return p
    }

    private fun carregar() {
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

        // ruído 256x256 para nuvens, ondas, grama e pedra
        val r = java.util.Random(7)
        val px = ByteBuffer.allocateDirect(65536).order(ByteOrder.nativeOrder())
        for (i in 0 until 65536) px.put(r.nextInt(256).toByte())
        px.position(0)
        glGenTextures(1, tex, 0); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, tex[0])
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, 256, 256, 0, GL_RED, GL_UNSIGNED_BYTE, px)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 4)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)

        progCeu = programa(CEU_VS, PREC + COMUM + CEU_FS)
        progIlha = programa(ILHA_VS, PREC + COMUM + ILHA_FS)
        caixas = cx; faixas = fx
    }

    private fun extrairPlanos(m: FloatArray) {
        for (p in 0 until 6) {
            val eixo = p / 2; val s = if (p % 2 == 0) 1f else -1f
            for (k in 0..3) planos[p * 4 + k] = m[k * 4 + 3] + s * m[k * 4 + eixo]
        }
    }

    private fun visivel(q: FloatArray): Boolean {
        for (p in 0 until 6) {
            val a = planos[p * 4]; val b = planos[p * 4 + 1]; val c = planos[p * 4 + 2]
            if (a * (if (a > 0f) q[3] else q[0]) + b * (if (b > 0f) q[4] else q[1]) + c * (if (c > 0f) q[5] else q[2]) + planos[p * 4 + 3] < 0f) return false
        }
        return true
    }

    /** desenha o quadro inteiro do cenário; devolve quantos triângulos da ilha foram enviados */
    fun desenhar(vp: FloatArray, cam: FloatArray, seg: Float): Int {
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        carregar()
        android.opengl.Matrix.invertM(inv, 0, vp, 0)
        glClearColor(0.93f, 0.82f, 0.74f, 1f); glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, tex[0])
        glBindBuffer(GL_ARRAY_BUFFER, 0); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)

        // céu e mar (um triângulo do tamanho da tela, sem profundidade)
        glDisable(GL_DEPTH_TEST); glDepthMask(false); glDisable(GL_BLEND)
        glUseProgram(progCeu)
        glUniformMatrix4fv(glGetUniformLocation(progCeu, "inv"), 1, false, inv, 0)
        glUniform3f(glGetUniformLocation(progCeu, "olho"), cam[0], cam[1], cam[2])
        glUniform1f(glGetUniformLocation(progCeu, "t"), seg % 600f)
        glUniform1i(glGetUniformLocation(progCeu, "ru"), 0)
        val a = glGetAttribLocation(progCeu, "a")
        glEnableVertexAttribArray(a); glVertexAttribPointer(a, 2, GL_FLOAT, false, 0, tela)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(a)
        glEnable(GL_DEPTH_TEST); glDepthMask(true); glDepthFunc(GL_LESS)

        glUseProgram(progIlha)
        glUniformMatrix4fv(glGetUniformLocation(progIlha, "m"), 1, false, vp, 0)
        glUniform3f(glGetUniformLocation(progIlha, "olho"), cam[0], cam[1], cam[2])
        glUniform1f(glGetUniformLocation(progIlha, "t"), seg % 600f)
        glUniform1i(glGetUniformLocation(progIlha, "ru"), 0)
        val p = glGetAttribLocation(progIlha, "p"); val n = glGetAttribLocation(progIlha, "n"); val c = glGetAttribLocation(progIlha, "c")
        glBindBuffer(GL_ARRAY_BUFFER, ids[0]); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ids[1])
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(n); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 20, 0)
        glVertexAttribPointer(n, 3, GL_BYTE, true, 20, 12)
        glVertexAttribPointer(c, 4, GL_UNSIGNED_BYTE, true, 20, 16)
        extrairPlanos(vp)
        var tris = 0
        for (k in caixas.indices) {
            val q = caixas[k]
            if (!visivel(q)) continue
            val dx = max(max(q[0] - cam[0], 0f), cam[0] - q[3]); val dy = max(max(q[1] - cam[1], 0f), cam[1] - q[4])
            val dz = max(max(q[2] - cam[2], 0f), cam[2] - q[5])
            val o = if (dx * dx + dy * dy + dz * dz > 26f * 26f) 2 else 0    // ao longe, sem flores miúdas e capim
            if (faixas[k][o + 1] > 0) glDrawElements(GL_TRIANGLES, faixas[k][o + 1], GL_UNSIGNED_INT, faixas[k][o] * 4)
            tris += faixas[k][o + 1] / 3
        }
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(n); glDisableVertexAttribArray(c)
        glBindBuffer(GL_ARRAY_BUFFER, 0); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        return tris
    }

    private companion object {
        const val PREC = "#ifdef GL_FRAGMENT_PRECISION_HIGH\nprecision highp float;\n#else\nprecision mediump float;\n#endif\n"

        // usado pelo céu/mar e pela ilha, para o horizonte e a névoa casarem
        const val COMUM = """
uniform sampler2D ru; uniform float t; uniform vec3 olho;
const vec3 SOL = vec3(-.50, .62, -.60);
const vec3 HORIZONTE = vec3(.96, .83, .74);
float vn(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3. - 2. * f); return texture2D(ru, (i + f + .5) / 256.).r; }
vec3 ceu(vec3 d) {
    float h = max(d.y, 0.);
    vec3 c = mix(HORIZONTE, vec3(.58, .76, .96), smoothstep(0., .16, h));
    c = mix(c, vec3(.24, .46, .84), smoothstep(.12, .75, h));
    float s = max(dot(d, normalize(SOL)), 0.);
    return c + vec3(1., .72, .42) * (pow(s, 7.) * .22 + pow(s, 90.) * .35) + vec3(1., .95, .82) * smoothstep(.9985, .9993, s);
}
"""

        const val CEU_VS = "uniform mat4 inv; uniform vec3 olho; attribute vec2 a; varying vec3 D;" +
            "void main(){vec4 w = inv * vec4(a, 1., 1.); D = w.xyz / w.w - olho; gl_Position = vec4(a, 0., 1.);}"

        const val CEU_FS = """
varying vec3 D;
// mesma costa de tools/casa/terracos.py (costa_r)
float costa(float a) {
    float co = cos(a), si = sin(a), b = 46. + 8. * max(0., -si);
    float r = pow(pow(abs(co) / 48. + 1e-4, 2.4) + pow(abs(si) / b + 1e-4, 2.4), -1. / 2.4);
    float s = atan(co, -si), p = (abs(s) - .68) / .26, q = s / .34;
    float v = (abs(s) - 1.5) / .25, w = (abs(s) - 2.75) / .18;
    return r + 13. * exp(-p * p) - 5. * exp(-q * q) - 7.5 * exp(-v * v) - 5.5 * exp(-w * w) + 1.3 * cos(6. * a) + .7 * cos(14. * a);
}
void main() {
    vec3 d = normalize(D);
    if (d.y >= -.0015) {
        vec3 c = ceu(d);
        if (d.y > .015) {
            vec2 q = d.xz / (d.y + .14) * 1.6 + vec2(t * .006, t * .002);
            float n = vn(q) * .55 + vn(q * 2.3 + 17.) * .28 + vn(q * 5.1 + 41.) * .12 + vn(q * 11. + 5.) * .05;
            float m = smoothstep(.52, .74, n) * smoothstep(.015, .11, d.y);
            vec3 nuvem = mix(vec3(.78, .72, .86), vec3(1., .96, .91), smoothstep(.56, .82, n));
            c = mix(c, nuvem, m * .92);
        }
        gl_FragColor = vec4(c, 1.); return;
    }
    float dist = min((-3. - olho.y) / d.y, 2000.);
    vec3 P = olho + d * dist;
    // ondas: inclinação tirada de duas camadas de ruído que correm em direções diferentes
    vec2 a1 = P.xz * .16 + vec2(t * .11, t * .07), a2 = P.xz * .55 - vec2(t * .16, -t * .22);
    float e = .35;
    vec2 g = vec2(vn(a1 + vec2(e, 0.)) - vn(a1 - vec2(e, 0.)), vn(a1 + vec2(0., e)) - vn(a1 - vec2(0., e))) * .55
           + vec2(vn(a2 + vec2(e, 0.)) - vn(a2 - vec2(e, 0.)), vn(a2 + vec2(0., e)) - vn(a2 - vec2(0., e))) * .30;
    float calma = 1. / (1. + dist * .018);
    vec3 n = normalize(vec3(-g.x * calma, 1., -g.y * calma));
    float fres = .04 + .9 * pow(1. - max(dot(-d, n), 0.), 4.);
    vec3 r = reflect(d, n); r.y = abs(r.y);
    vec2 ci = P.xz - vec2(-6., 6.);
    float ang = atan(ci.y, ci.x);
    float c = length(ci) - costa(ang) * .95;             // metros para fora da praia
    float raso = exp(-max(c, 0.) / 8.);
    vec3 agua = mix(vec3(.03, .27, .47), vec3(.05, .45, .60), vn(P.xz * .045 + t * .02));
    agua = mix(agua, vec3(.22, .78, .74), raso);
    agua = mix(agua, vec3(.72, .90, .78), exp(-max(c, 0.) / 1.6) * .7);
    vec3 cor = mix(agua, ceu(r), fres * .75);
    // espuma na beira e ondas quebrando em anéis
    float q = vn(P.xz * .9 + vec2(t * .25, -t * .2));
    float beira = 1. - smoothstep(.25, 1.1, c + q * .9 - .45 + .25 * sin(t * 1.4 + ang * 9.));
    float anel = smoothstep(.82, .98, sin(c * 1.7 + t * 1.9 + q * 3.)) * (1. - smoothstep(2., 7., c)) * smoothstep(.35, .7, q);
    cor = mix(cor, vec3(.97, .99, 1.), clamp(beira + anel * .75, 0., 1.));
    cor += vec3(1., .82, .55) * pow(max(dot(reflect(d, n), normalize(SOL)), 0.), 180.) * 1.4;
    cor += vec3(.9, .95, 1.) * smoothstep(.80, .95, vn(P.xz * 1.7 + t * .5) * vn(P.xz * .6 - t * .3) * 1.55) * .25 * calma;
    gl_FragColor = vec4(mix(cor, HORIZONTE, smoothstep(70., 520., dist)), 1.);
}
"""

        // material no alfa da cor: 5 grama, 8/100..131 pétalas caindo, 10 folhagem, 28 pedra, 36 flor, 91/92 borboleta,
        // 93/94 gaivota, 200 água, 255 luz acesa
        const val ILHA_VS = "uniform mat4 m; uniform float t; attribute vec3 p, n; attribute vec4 c; varying vec3 P, N; varying vec4 C; varying float M;" +
            "void main(){ vec3 q = p; vec3 nn = n; float k = floor(c.a * 255. + .5);" +
            "if(k == 10.){ q.x += .055 * sin(t * 1.5 + q.x * 1.3 + q.y * 1.1); q.z += .04 * sin(t * 1.2 + q.z * 1.1 + q.y); }" +
            "else if(k == 36.){ q.x += .05 * sin(t * 2.1 + q.x * .9 + q.z * .6); q.z += .035 * sin(t * 1.6 + q.z * .8); }" +
            "else if(k >= 100. && k < 132.){ float f = fract(t * .11 + (k - 100.) / 32.); q.y -= f * 3.6; q.x += .7 * sin(f * 9. + k) + f * .8; q.z += .5 * cos(f * 7. + k); }" +
            "else if(k == 91. || k == 92.){ q += vec3(.8 * sin(t * .7 + p.x * .11 + p.z * .07), .25 * sin(t * 1.3 + p.x * .21), .8 * cos(t * .53 + p.z * .09));" +
            "  if(k == 92.) q.y += .13 * sin(t * 15. + p.x * 3. + p.z); }" +
            "else if(k == 93. || k == 94.){ float a = t * .07; float co = cos(a), si = sin(a); if(k == 94.) q.y += .38 * sin(t * 4. + p.y * 3.);" +
            "  q.xz = vec2(co * q.x - si * q.z, si * q.x + co * q.z); }" +
            "else if(k == 200.){ q.y += .018 * sin(t * 3. + q.x * 2.7 + q.z * 2.1); }" +
            "P = q; N = nn; C = c; M = k; gl_Position = m * vec4(q, 1.); }"

        const val ILHA_FS = """
varying vec3 P, N; varying vec4 C; varying float M;
void main() {
    if (P.y < -3.04) discard;                       // abaixo da água quem aparece é o mar
    vec3 v = olho - P; float dist = length(v); v /= max(dist, .001);
    vec3 n = normalize(N); if (dot(n, v) < 0.) n = -n;
    float k = floor(M + .5);
    float sol = max(dot(n, normalize(SOL)), 0.);
    vec3 amb = mix(vec3(.50, .44, .44), vec3(.62, .70, .93), n.y * .5 + .5);
    vec3 luz = amb * .78 + vec3(1.05, .86, .62) * sol * .62;
    vec3 base = C.rgb;
    float perto = 1. - smoothstep(9., 30., dist);
    if (k == 5.) {
        float a = vn(P.xz * .35), b = vn(P.xz * 2.6 + 9.);
        base *= .86 + .2 * a + .1 * b;
        base = mix(base, base * vec3(1.12, 1.05, .72), smoothstep(.55, .8, vn(P.xz * .12 + 4.)) * .7);
        // grama: touceiras, fios em duas direções e pontas claras; no gramado do alto, faixas de corte
        float medio = 1. - smoothstep(18., 55., dist);
        base *= 1. + (vn(P.xz * 4.5 + 3.) - .5) * .30 * medio;
        float f1 = vn(P.xz * vec2(34., 9.)), f2 = vn(P.xz * vec2(8., 31.) + 7.);
        base *= 1. + (max(f1, f2) - .64) * .75 * perto;
        base += vec3(.10, .14, .02) * smoothstep(.70, .92, vn(P.xz * 19. + 11.)) * perto;
        if (abs(P.y - 9.) < .03) base *= 1. + .055 * clamp(sin((P.x + 6.) * 2.094) * 4., -1., 1.);
    } else if (k == 28.) {
        vec2 uv = abs(n.y) > .6 ? P.xz : vec2(P.x + P.z, P.y);
        base *= .88 + .2 * vn(uv * 1.7) + (vn(uv * 9. + 3.) - .5) * .14 * perto;
        // musgo nas partes de cima da rocha escura
        if (C.r < .72 && (P.y < 8.9 || P.y > 9.6)) base = mix(base, vec3(.36, .55, .27), smoothstep(.55, .85, n.y) * smoothstep(.45, .65, vn(P.xz * .9)));
    }
    vec3 cor = base * luz;
    if (k == 200.) {
        if (abs(n.y) < .75) {
            float s = vn(vec2((P.x + P.z) * 3.2, P.y * .9 + t * 3.6));
            float s2 = vn(vec2((P.x - P.z) * 6., P.y * 1.8 + t * 6.));
            cor = mix(C.rgb * 1.02, vec3(1.), smoothstep(.48, .78, s * .65 + s2 * .35));
        } else {
            float a = vn(P.xz * 1.8 + vec2(t * .5, t * .3)), b = vn(P.xz * 3.3 - vec2(t * .4, t * .6));
            cor = C.rgb * (.92 + .18 * a) + vec3(.3, .38, .4) * (1. - smoothstep(0., .14, abs(a - b)));
        }
    }
    if (k == 255.) cor = C.rgb * (1.04 + .05 * sin(t * 2.2 + P.x * 3. + P.z));
    if (k == 10. || k == 36. || (k >= 91. && k < 132.)) cor += C.rgb * vec3(.11, .09, .05);        // luz atravessando folhas e pétalas
    cor += vec3(1., .75, .55) * pow(1. - max(dot(n, v), 0.), 4.) * .07;
    float lm = dot(cor, vec3(.3, .59, .11));
    cor = mix(vec3(lm), cor, 1.08);
    gl_FragColor = vec4(mix(cor, HORIZONTE, smoothstep(55., 260., dist)), 1.);
}
"""
    }
}
