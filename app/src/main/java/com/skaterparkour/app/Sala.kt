package com.skaterparkour.app

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Paint
import android.opengl.GLES20.*
import android.opengl.GLSurfaceView
import android.opengl.Matrix
import android.os.Bundle
import android.view.MotionEvent
import android.view.View
import android.view.WindowManager
import android.widget.FrameLayout
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import javax.microedition.khronos.egl.EGLConfig
import javax.microedition.khronos.opengles.GL10
import kotlin.math.*
import kotlin.random.Random

/** A partida é compartilhada: a mesa 3D mostra as peças do jogo em andamento. */
object Partida { val g = XadrezMotor(); var contraPc = false }

fun telaCheia(a: Activity) {
    a.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    @Suppress("DEPRECATION")
    a.window.decorView.systemUiVisibility = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY or
        View.SYSTEM_UI_FLAG_FULLSCREEN or View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
}

class SalaActivity : Activity() {
    private lateinit var gl: GLSurfaceView
    private lateinit var sala: SalaRenderer
    private lateinit var toque: SalaToque

    override fun onCreate(s: Bundle?) {
        super.onCreate(s)
        sala = SalaRenderer()
        gl = GLSurfaceView(this)
        gl.setEGLContextClientVersion(2)
        gl.setRenderer(sala)
        toque = SalaToque(this, sala)
        sala.sentou = { runOnUiThread { startActivity(Intent(this, XadrezActivity::class.java)) } }
        val root = FrameLayout(this)
        root.addView(gl)
        root.addView(toque)
        setContentView(root)
    }
    override fun onResume() { super.onResume(); telaCheia(this); sala.levantar(); gl.onResume() }
    override fun onPause() { super.onPause(); gl.onPause() }
    override fun onWindowFocusChanged(f: Boolean) { super.onWindowFocusChanged(f); if (f) telaCheia(this) }
}

/** Esquerda da tela: andar. Direita: olhar. Botão: sentar. */
class SalaToque(c: Context, private val sala: SalaRenderer) : View(c) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG)
    private var idAndar = -1; private var idOlhar = -1
    private var ox = 0f; private var oy = 0f; private var kx = 0f; private var ky = 0f
    private var lx = 0f; private var ly = 0f

    override fun onTouchEvent(e: MotionEvent): Boolean {
        val i = e.actionIndex
        val id = e.getPointerId(i)
        when (e.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
                val x = e.getX(i); val y = e.getY(i)
                if (sala.perto && y > height * 0.74f && abs(x - width / 2f) < width * 0.16f) sala.sentar()
                else if (x < width / 2f) { idAndar = id; ox = x; oy = y; kx = x; ky = y }
                else { idOlhar = id; lx = x; ly = y }
            }
            MotionEvent.ACTION_MOVE -> for (n in 0 until e.pointerCount) {
                val pid = e.getPointerId(n)
                if (pid == idAndar) {
                    val r = height * 0.14f
                    val dx = e.getX(n) - ox; val dy = e.getY(n) - oy
                    val f = min(1f, r / max(1f, hypot(dx, dy)))
                    kx = ox + dx * f; ky = oy + dy * f
                    sala.andarX = dx * f / r; sala.andarZ = dy * f / r
                } else if (pid == idOlhar) {
                    sala.olhar((e.getX(n) - lx) / height, (e.getY(n) - ly) / height)
                    lx = e.getX(n); ly = e.getY(n)
                }
            }
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP, MotionEvent.ACTION_CANCEL -> {
                val tudo = e.actionMasked == MotionEvent.ACTION_CANCEL
                if (tudo || id == idAndar) { idAndar = -1; sala.andarX = 0f; sala.andarZ = 0f }
                if (tudo || id == idOlhar) idOlhar = -1
            }
        }
        return true
    }

    override fun onDraw(c: Canvas) {
        if (idAndar >= 0) {
            p.color = 0x40303060; c.drawCircle(ox, oy, height * 0.14f, p)
            p.color = -0x5f000001; c.drawCircle(kx, ky, height * 0.06f, p)
        }
        if (sala.perto) {
            p.color = -0x22c5b39a
            c.drawRoundRect(width * 0.36f, height * 0.80f, width * 0.64f, height * 0.93f, 60f, 60f, p)
            p.color = -1; p.textAlign = Paint.Align.CENTER; p.textSize = height * 0.055f
            c.drawText("Sentar e jogar xadrez", width / 2f, height * 0.884f, p)
        }
        postInvalidateDelayed(33)
    }
}

/** Malha simples: posição, normal, cor, brilho (10 floats por vértice). */
class Malha {
    private var a = FloatArray(1 shl 16)
    var n = 0; private set
    private fun v(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, c: Int, e: Float) {
        if (n + 10 > a.size) a = a.copyOf(a.size * 2)
        for (f in floatArrayOf(x, y, z, nx, ny, nz, (c shr 16 and 255) / 255f, (c shr 8 and 255) / 255f, (c and 255) / 255f, e)) a[n++] = f
    }
    fun tri(p: FloatArray, c: Int, e: Float = 0f) {
        val ux = p[3] - p[0]; val uy = p[4] - p[1]; val uz = p[5] - p[2]
        val wx = p[6] - p[0]; val wy = p[7] - p[1]; val wz = p[8] - p[2]
        val nx = uy * wz - uz * wy; val ny = uz * wx - ux * wz; val nz = ux * wy - uy * wx
        val l = max(1e-6f, sqrt(nx * nx + ny * ny + nz * nz))
        for (i in 0..2) v(p[i * 3], p[i * 3 + 1], p[i * 3 + 2], nx / l, ny / l, nz / l, c, e)
    }
    fun quad(p: FloatArray, c: Int, e: Float = 0f) {
        tri(p.copyOfRange(0, 9), c, e)
        tri(floatArrayOf(p[0], p[1], p[2], p[6], p[7], p[8], p[9], p[10], p[11]), c, e)
    }
    fun caixa(x: Float, y: Float, z: Float, sx: Float, sy: Float, sz: Float, c: Int, e: Float = 0f) {
        val a0 = x - sx / 2; val a1 = x + sx / 2; val b0 = y - sy / 2; val b1 = y + sy / 2; val c0 = z - sz / 2; val c1 = z + sz / 2
        quad(floatArrayOf(a0, b0, c1, a1, b0, c1, a1, b1, c1, a0, b1, c1), c, e)
        quad(floatArrayOf(a1, b0, c0, a0, b0, c0, a0, b1, c0, a1, b1, c0), c, e)
        quad(floatArrayOf(a1, b0, c1, a1, b0, c0, a1, b1, c0, a1, b1, c1), c, e)
        quad(floatArrayOf(a0, b0, c0, a0, b0, c1, a0, b1, c1, a0, b1, c0), c, e)
        quad(floatArrayOf(a0, b1, c1, a1, b1, c1, a1, b1, c0, a0, b1, c0), c, e)
        quad(floatArrayOf(a0, b0, c0, a1, b0, c0, a1, b0, c1, a0, b0, c1), c, e)
    }
    /** sólido de revolução: perfil em pares (raio, altura), de baixo para cima */
    fun torno(x: Float, y: Float, z: Float, p: FloatArray, esc: Float, c: Int, e: Float = 0f, seg: Int = 20) {
        for (i in 0 until p.size / 2 - 1) {
            val r0 = p[i * 2] * esc; val y0 = y + p[i * 2 + 1] * esc
            val r1 = p[i * 2 + 2] * esc; val y1 = y + p[i * 2 + 3] * esc
            for (s in 0 until seg) {
                val t = s * 2f * PI.toFloat() / seg; val u = (s + 1) * 2f * PI.toFloat() / seg
                quad(floatArrayOf(x + r0 * cos(t), y0, z - r0 * sin(t), x + r0 * cos(u), y0, z - r0 * sin(u),
                    x + r1 * cos(u), y1, z - r1 * sin(u), x + r1 * cos(t), y1, z - r1 * sin(t)), c, e)
            }
        }
    }
    fun bola(x: Float, y: Float, z: Float, r: Float, c: Int, e: Float = 0f) {
        val p = FloatArray(18)
        for (i in 0..8) { val a = (i / 8f - 0.5f) * PI.toFloat(); p[i * 2] = cos(a); p[i * 2 + 1] = sin(a) }
        torno(x, y, z, p, r, c, e, 12)
    }
    fun buffer(): FloatBuffer = ByteBuffer.allocateDirect(n * 4).order(ByteOrder.nativeOrder()).asFloatBuffer().apply { put(a, 0, n); position(0) }
}

class SalaRenderer : GLSurfaceView.Renderer {
    @Volatile var andarX = 0f; @Volatile var andarZ = 0f
    @Volatile var perto = false
    var sentou: () -> Unit = {}
    private var px = 0f; private var pz = 4.6f
    private var yaw = 0f; private var pitch = -0.22f
    @Volatile private var sentando = -1f
    private var chamou = false
    private var prog = 0
    private var fixa: FloatBuffer? = null; private var nFixa = 0
    private var orbes: FloatBuffer? = null; private var nOrbes = 0
    private val proj = FloatArray(16); private val vista = FloatArray(16); private val mvp = FloatArray(16)
    private var t0 = 0L; private var antes = 0L

    fun olhar(dx: Float, dy: Float) { yaw += dx * 2.6f; pitch = (pitch - dy * 2f).coerceIn(-1.1f, 1.0f) }
    fun sentar() { if (sentando < 0f) sentando = 0f }
    fun levantar() { sentando = -1f; chamou = false; andarX = 0f; andarZ = 0f }

    private fun montar() {
        val m = Malha()
        val branco = 0xF2F0F6; val ouro = 0xD9B46A; val madeira = 0x6B4230
        // piso em placas
        for (i in -7 until 7) for (k in -7 until 7)
            m.caixa(i + 0.5f, -0.1f, k + 0.5f, 0.985f, 0.2f, 0.985f, if ((i + k) and 1 == 0) 0xEEEBF3 else 0xDEDAE8)
        // paredes com janelas altas para o céu
        for (lado in 0..3) {
            fun parede(u: Float, y: Float, larg: Float, alt: Float, c: Int, e: Float = 0f, fora: Float = 0f) {
                val d = 7.1f - fora
                when (lado) {
                    0 -> m.caixa(u, y, -d, larg, alt, 0.2f, c, e)
                    1 -> m.caixa(u, y, d, larg, alt, 0.2f, c, e)
                    2 -> m.caixa(-d, y, u, 0.2f, alt, larg, c, e)
                    else -> m.caixa(d, y, u, 0.2f, alt, larg, c, e)
                }
            }
            parede(0f, 0.5f, 14f, 1f, branco); parede(0f, 5.4f, 14f, 1.2f, branco)
            for (u in floatArrayOf(-6f, -2f, 2f, 6f)) {
                parede(u, 2.9f, 2f, 3.8f, branco)
                parede(u, 3f, 0.16f, 3.4f, ouro, 0.25f, 0.12f)
            }
            parede(0f, 1.02f, 13.8f, 0.07f, ouro, 0.35f, 0.14f)
            parede(0f, 4.78f, 13.8f, 0.07f, 0xB9A4FF, 1f, 0.14f)
        }
        // teto com claraboia redonda
        for (s in 0 until 48) {
            val a = s * PI.toFloat() / 24; val b = (s + 1) * PI.toFloat() / 24
            m.quad(floatArrayOf(3.6f * cos(a), 6f, 3.6f * sin(a), 10.5f * cos(a), 6f, 10.5f * sin(a),
                10.5f * cos(b), 6f, 10.5f * sin(b), 3.6f * cos(b), 6f, 3.6f * sin(b)), 0xE6E3EE)
        }
        m.torno(0f, 5.9f, 0f, floatArrayOf(3.6f, 0f, 3.75f, 0.1f, 3.6f, 0.2f), 1f, ouro, 0.5f, 48)
        // colunas com cristais
        for (cx in floatArrayOf(-5.9f, 5.9f)) for (cz in floatArrayOf(-5.9f, 5.9f)) {
            m.torno(cx, 0f, cz, floatArrayOf(0.55f, 0f, 0.55f, 0.25f, 0.34f, 0.4f, 0.28f, 5.4f, 0.55f, 5.75f, 0.55f, 6f), 1f, branco)
            m.torno(cx, 1.5f, cz, floatArrayOf(0.36f, 0f, 0.36f, 0.09f), 1f, ouro, 0.4f)
            m.torno(cx * 0.82f, 0f, cz * 0.82f, floatArrayOf(0.3f, 0f, 0.22f, 0.8f, 0.34f, 0.9f, 0f, 0.9f), 1f, ouro)
            m.torno(cx * 0.82f, 1.05f, cz * 0.82f, floatArrayOf(0f, 0f, 0.18f, 0.3f, 0f, 0.75f), 1f, 0x8FD8FF, 0.9f, 6)
        }
        // tapete
        m.torno(0f, 0.005f, 0f, floatArrayOf(2.7f, 0f, 2.45f, 0.004f), 1f, ouro, 0.2f, 48)
        m.torno(0f, 0.008f, 0f, floatArrayOf(2.45f, 0f, 0f, 0.004f), 1f, 0x4A3A86, 0f, 48)
        // mesa
        m.torno(0f, 0f, 0f, floatArrayOf(0.42f, 0f, 0.4f, 0.05f, 0.1f, 0.12f, 0.08f, 0.68f, 0.3f, 0.74f), 1f, madeira)
        m.caixa(0f, 0.77f, 0f, 1.12f, 0.06f, 1.12f, madeira)
        m.caixa(0f, 0.803f, 0f, 0.92f, 0.008f, 0.92f, ouro, 0.25f)
        for (i in 0 until 64) {
            val x = (i and 7) * 0.11f - 0.385f; val z = (i shr 3) * 0.11f - 0.385f
            m.caixa(x, 0.809f, z, 0.11f, 0.008f, 0.11f, if (((i and 7) + (i shr 3)) and 1 == 0) 0xF0E4CC else 0x5A3B55)
            val p = Partida.g.b[i]
            if (p != 0) peca(m, x, 0.813f, z, abs(p), if (p > 0) 0xFFF6E0 else 0x2B2440)
        }
        // duas cadeiras
        for (s in floatArrayOf(-1f, 1f)) {
            m.caixa(0f, 0.46f, s * 1.02f, 0.56f, 0.09f, 0.52f, 0x7B5FC0)
            m.caixa(0f, 0.92f, s * 1.27f, 0.56f, 0.84f, 0.07f, madeira)
            m.caixa(0f, 0.95f, s * 1.225f, 0.42f, 0.6f, 0.03f, 0x7B5FC0)
            m.bola(0f, 1.4f, s * 1.27f, 0.07f, ouro, 0.3f)
            for (x in floatArrayOf(-0.23f, 0.23f)) for (z in floatArrayOf(0.8f, 1.24f)) m.caixa(x, 0.21f, s * z, 0.06f, 0.42f, 0.06f, madeira)
        }
        // estrelas lá fora
        val r = Random(7)
        repeat(700) {
            val a = r.nextFloat() * 6.283f; val h = r.nextFloat() * 1.45f + 0.05f
            val t = 0.05f + r.nextFloat() * r.nextFloat() * 0.13f
            m.caixa(30f * cos(h) * cos(a), 1.6f + 30f * sin(h), 30f * cos(h) * sin(a), t, t, t,
                if (r.nextInt(5) == 0) 0xFFD9A8 else 0xDDE6FF, 1f)
        }
        fixa = m.buffer(); nFixa = m.n / 10
        val o = Malha()
        repeat(22) {
            val a = it * 2.4f; val d = 2.4f + r.nextFloat() * 3.6f
            o.bola(d * cos(a), 1.8f + r.nextFloat() * 2.8f, d * sin(a), 0.025f + r.nextFloat() * 0.05f,
                intArrayOf(0xFFE9A8, 0xBBA8FF, 0x9FE8FF)[it % 3], 1f)
        }
        orbes = o.buffer(); nOrbes = o.n / 10
    }

    private fun peca(m: Malha, x: Float, y: Float, z: Float, t: Int, c: Int) {
        val e = 0.11f / 100f
        m.torno(x, y, z, XadrezForma.perfil[t], e, c, 0f, 12)
        val o = XadrezForma.circulos[t]
        for (i in o.indices step 3) m.bola(x + o[i] * e, y + o[i + 1] * e, z, o[i + 2] * e, c)
        val q = XadrezForma.retangulos[t]
        for (i in q.indices step 4) m.caixa(x + (q[i] + q[i + 2]) / 2 * e, y + (q[i + 1] + q[i + 3]) / 2 * e, z,
            (q[i + 2] - q[i]) * e, (q[i + 3] - q[i + 1]) * e, 10f * e, c)
        if (t == 2) {
            val h = XadrezForma.cavalo; val n = h.size / 2
            for (i in 0 until n) {
                val j = (i + 1) % n
                for (d in floatArrayOf(-9f * e, 9f * e))
                    m.tri(floatArrayOf(x, y + 40 * e, z + d, x + h[i * 2] * e, y + h[i * 2 + 1] * e, z + d, x + h[j * 2] * e, y + h[j * 2 + 1] * e, z + d), c)
                m.quad(floatArrayOf(x + h[i * 2] * e, y + h[i * 2 + 1] * e, z - 9 * e, x + h[j * 2] * e, y + h[j * 2 + 1] * e, z - 9 * e,
                    x + h[j * 2] * e, y + h[j * 2 + 1] * e, z + 9 * e, x + h[i * 2] * e, y + h[i * 2 + 1] * e, z + 9 * e), c)
            }
        }
    }

    override fun onSurfaceCreated(g: GL10?, c: EGLConfig?) {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
        prog = glCreateProgram()
        glAttachShader(prog, sh(GL_VERTEX_SHADER, "uniform mat4 m;uniform float dy;attribute vec3 p,n;attribute vec4 c;varying vec3 P,N;varying vec4 C;" +
            "void main(){P=p+vec3(0.,dy,0.);N=n;C=c;gl_Position=m*vec4(P,1.);}"))
        glAttachShader(prog, sh(GL_FRAGMENT_SHADER, "precision mediump float;varying vec3 P,N;varying vec4 C;uniform vec3 olho;void main(){" +
            "vec3 n=normalize(N);if(dot(n,olho-P)<0.)n=-n;vec3 d=vec3(0.,3.4,0.)-P;float l=max(dot(n,normalize(d)),0.)/(1.+0.035*dot(d,d));" +
            "vec3 luz=mix(vec3(.44,.40,.56),vec3(.60,.63,.76),n.y*.5+.5)+vec3(1.,.86,.66)*l*.6;" +
            "float s=1.;if(P.y<.03&&abs(P.x)<7.)s=mix(.62,1.,smoothstep(.2,1.5,length(P.xz)));" +
            "gl_FragColor=vec4(mix(C.rgb*luz*s,C.rgb,C.a),1.);}"))
        glLinkProgram(prog)
        glEnable(GL_DEPTH_TEST)
        glClearColor(0.035f, 0.03f, 0.12f, 1f)
        t0 = System.nanoTime(); antes = t0
        montar()
    }

    override fun onSurfaceChanged(g: GL10?, w: Int, h: Int) {
        glViewport(0, 0, w, h)
        Matrix.perspectiveM(proj, 0, 62f, w / max(1f, h.toFloat()), 0.05f, 80f)
    }

    private fun desenhar(b: FloatBuffer, n: Int, dy: Float) {
        glUniform1f(glGetUniformLocation(prog, "dy"), dy)
        for ((nome, info) in listOf("p" to (0 to 3), "n" to (3 to 3), "c" to (6 to 4))) {
            val loc = glGetAttribLocation(prog, nome)
            b.position(info.first)
            glVertexAttribPointer(loc, info.second, GL_FLOAT, false, 40, b)
            glEnableVertexAttribArray(loc)
        }
        glDrawArrays(GL_TRIANGLES, 0, n)
    }

    override fun onDrawFrame(g: GL10?) {
        val agora = System.nanoTime()
        val dt = min(0.05f, (agora - antes) / 1e9f); antes = agora
        var x = px; var y = 1.6f; var z = pz; var gy = yaw; var gp = pitch
        if (sentando < 0f) {
            val fx = sin(yaw); val fz = -cos(yaw)
            var nx = (px + (-fx * andarZ - fz * andarX) * 2.8f * dt).coerceIn(-6.6f, 6.6f)
            var nz = (pz + (-fz * andarZ + fx * andarX) * 2.8f * dt).coerceIn(-6.6f, 6.6f)
            // não atravessa a mesa e as cadeiras
            val ex = nx / 0.95f; val ez = nz / 1.6f; val d = hypot(ex, ez)
            if (d < 1f && d > 0.001f) { nx /= d; nz /= d }
            px = nx; pz = nz
            perto = hypot(px, pz) < 2.5f
        } else {
            perto = false
            sentando = min(1f, sentando + dt / 1.3f)
            val s = sentando * sentando * (3 - 2 * sentando)
            x = px + (0f - px) * s; z = pz + (0.95f - pz) * s; y = 1.6f - 0.16f * s
            val volta = atan2(sin(-yaw), cos(-yaw))
            gy = yaw + volta * s; gp = pitch + (-0.62f - pitch) * s
            if (sentando >= 1f && !chamou) { chamou = true; sentou() }
        }
        Matrix.setLookAtM(vista, 0, x, y, z, x + sin(gy) * cos(gp), y + sin(gp), z - cos(gy) * cos(gp), 0f, 1f, 0f)
        Matrix.multiplyMM(mvp, 0, proj, 0, vista, 0)
        glClear(GL_COLOR_BUFFER_BIT or GL_DEPTH_BUFFER_BIT)
        glUseProgram(prog)
        glUniformMatrix4fv(glGetUniformLocation(prog, "m"), 1, false, mvp, 0)
        glUniform3f(glGetUniformLocation(prog, "olho"), x, y, z)
        fixa?.let { desenhar(it, nFixa, 0f) }
        orbes?.let { desenhar(it, nOrbes, sin((agora - t0) / 1e9f * 0.8f) * 0.14f) }
    }
}
