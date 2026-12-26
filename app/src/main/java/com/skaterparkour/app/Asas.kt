package com.skaterparkour.app

import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.*
import kotlin.random.Random

private const val NP = 96      // passos de arco-íris vivos ao mesmo tempo
private const val NF = 360     // brilhos
/** momento da pisada de cada pata na passada: traseira E, traseira D, dianteira E, dianteira D */
private val PASSO = floatArrayOf(0f, .5f, .22f, .69f)
private val GALOPE = floatArrayOf(.38f, .825f, .86f, .365f)
private val DISPARADA = floatArrayOf(.925f, 0f, .34f, .475f)

/** O que o voo deixa no ar: um anel de arco-íris onde cada casco pisa, brilhos. Roda na thread do GL. */
class MagiaVoo {
    val passos = FloatArray(NP * 7)     // x, y, z, idade, vida, raio, matiz
    val faiscas = FloatArray(NF * 9)    // x, y, z, vx, vy, vz, idade, vida, matiz
    private var pp = 0; private var pf = 0
    var tempo = 0f; private set

    private val faseAntes = FloatArray(2); private val clipeAntes = arrayOf("", "")
    private val resta = FloatArray(2)
    private val decolagens = IntArray(2); private val pousos = IntArray(2)
    private val p = FloatArray(3)

    fun tick(dt: Float, lista: List<Unicornio>, cascos: IntArray, rabo: IntArray) {
        tempo += dt
        for (i in 0 until NP) { val k = i * 7; if (passos[k + 3] < passos[k + 4]) passos[k + 3] += dt }
        for (i in 0 until NF) {
            val k = i * 9
            if (faiscas[k + 6] >= faiscas[k + 7]) continue
            faiscas[k + 6] += dt
            faiscas[k] += faiscas[k + 3] * dt; faiscas[k + 1] += faiscas[k + 4] * dt; faiscas[k + 2] += faiscas[k + 5] * dt
            val atrito = max(0f, 1f - dt * 2f)
            faiscas[k + 3] *= atrito; faiscas[k + 4] = faiscas[k + 4] * atrito - .25f * dt; faiscas[k + 5] *= atrito
        }

        for (u in lista) {
            val id = u.id
            // decolagem e pouso: um grande anel de luz e um estouro de brilhos
            if (u.decolagens != decolagens[id]) { decolagens[id] = u.decolagens; estouro(u, 2.6f, 70) }
            if (u.pousos != pousos[id]) { pousos[id] = u.pousos; estouro(u, 2.0f, 40) }
            // cada pata pisa num ponto fixo da passada (medido nas animações): um efeito por pisada, nas quatro
            val nome = u.passada; val agora = u.fasePassada; val antes = faseAntes[id]
            val marcas = if (nome == "Walk") PASSO else if (nome == "Canter") GALOPE else if (nome == "Sprint") DISPARADA else null
            if (marcas != null && u.pisaMagia && nome == clipeAntes[id]) for (c in 0 until min(4, cascos.size)) {
                val m = marcas[c]
                val pisou = if (agora >= antes) m > antes && m <= agora else m > antes || m <= agora
                if (!pisou) continue
                u.ponto(cascos[c], 0f, 0f, 0f, p)
                passo(p[0], p[1] - .06f, p[2], .46f, Random.nextFloat())
                repeat(4) { faisca(p[0], p[1] - .04f, p[2], .6f, .2f, .35f + Random.nextFloat() * .4f) }
            }
            clipeAntes[id] = nome; faseAntes[id] = agora
            if (u.asas > .6f) {
                resta[id] -= dt
                if (resta[id] <= 0f) {
                    resta[id] = .035f
                    // poeira de estrelas solta dos fios do rabo, espalhada no ar (sem faixa)
                    if (u.v > 2.5f && rabo.isNotEmpty()) repeat(2) {
                        u.ponto(rabo[Random.nextInt(rabo.size)], 0f, 0f, 0f, p)
                        val atras = Random.nextFloat() * u.v * .035f     // preenche o caminho entre um quadro e outro
                        faisca(p[0] - sin(u.yaw) * atras, p[1] + (Random.nextFloat() - .5f) * .3f, p[2] - cos(u.yaw) * atras,
                            .5f, -.15f, .5f + Random.nextFloat() * .9f)
                    }
                    // pó de estrela que se solta das pontas das asas
                    val lado = if (Random.nextBoolean()) 1f else -1f
                    u.mundo(lado * (1.2f + Random.nextFloat() * 1.3f), 1.5f + .9f * sin(u.asaFase - .8f) * u.asaForca, -.5f, p)
                    faisca(p[0], p[1], p[2], .25f, -.1f, .7f + Random.nextFloat() * .6f)
                }
            }
        }
    }

    private fun estouro(u: Unicornio, raio: Float, quantos: Int) {
        passo(u.x, u.y + .06f, u.z, raio, 0f)
        passo(u.x, u.y + .1f, u.z, raio * .6f, .5f)
        repeat(quantos) { faisca(u.x, u.y + .5f + Random.nextFloat() * 1.2f, u.z, 3.6f, .8f, .8f + Random.nextFloat() * .8f) }
    }

    private fun passo(x: Float, y: Float, z: Float, raio: Float, matiz: Float) {
        val k = pp * 7; pp = (pp + 1) % NP
        passos[k] = x; passos[k + 1] = y; passos[k + 2] = z
        passos[k + 3] = 0f; passos[k + 4] = .95f; passos[k + 5] = raio; passos[k + 6] = matiz
    }

    private fun faisca(x: Float, y: Float, z: Float, forca: Float, sobe: Float, vida: Float) {
        val k = pf * 9; pf = (pf + 1) % NF
        faiscas[k] = x + (Random.nextFloat() - .5f) * .2f; faiscas[k + 1] = y; faiscas[k + 2] = z + (Random.nextFloat() - .5f) * .2f
        faiscas[k + 3] = (Random.nextFloat() - .5f) * forca; faiscas[k + 4] = (Random.nextFloat() - .35f) * forca * .5f + sobe * .4f
        faiscas[k + 5] = (Random.nextFloat() - .5f) * forca
        faiscas[k + 6] = 0f; faiscas[k + 7] = vida; faiscas[k + 8] = Random.nextFloat()
    }
}

/**
 * Desenha as asas translúcidas de arco-íris (ombro, antebraço e mão que batem em onda, com as penas curvando contra o
 * movimento), os passos, os brilhos. Tudo numa malha só, refeita a cada quadro.
 */
class MagiaGfx {
    private val prog = Gl.Prog(VS, FS)
    private val MAXV = 16000
    private val dados = FloatArray(MAXV * 8)
    private val buf = ByteBuffer.allocateDirect(MAXV * 32).order(ByteOrder.nativeOrder()).asFloatBuffer()
    private var n = 0
    private val vao: Int
    private val vbo: Int

    init {
        val ids = IntArray(1); glGenVertexArrays(1, ids, 0); vao = ids[0]
        glBindVertexArray(vao)
        glGenBuffers(1, ids, 0); vbo = ids[0]
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, MAXV * 32, null, GL_DYNAMIC_DRAW)
        glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, false, 32, 0)
        glEnableVertexAttribArray(1); glVertexAttribPointer(1, 4, GL_FLOAT, false, 32, 12)
        glEnableVertexAttribArray(2); glVertexAttribPointer(2, 1, GL_FLOAT, false, 32, 28)
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    private var sobe = 0f
    private fun v(x: Float, y: Float, z: Float, u: Float, w: Float, matiz: Float, alfa: Float, tipo: Float) {
        if (n >= MAXV) return
        val k = n * 8
        dados[k] = x; dados[k + 1] = y + sobe; dados[k + 2] = z; dados[k + 3] = u; dados[k + 4] = w
        dados[k + 5] = matiz; dados[k + 6] = alfa; dados[k + 7] = tipo
        n++
    }

    /** quadrilátero (dois triângulos): cantos a, b, c, d em volta, cada um com seu (u, v) */
    private fun quad(q: FloatArray, uv: FloatArray, matiz: Float, alfa: Float, tipo: Float) {
        for (i in ORDEM) v(q[i * 3], q[i * 3 + 1], q[i * 3 + 2], uv[i * 2], uv[i * 2 + 1], matiz, alfa, tipo)
    }

    private val q = FloatArray(12)
    private val uv = FloatArray(8)
    private fun canto(i: Int, x: Float, y: Float, z: Float, u: Float, w: Float) {
        q[i * 3] = x; q[i * 3 + 1] = y; q[i * 3 + 2] = z; uv[i * 2] = u; uv[i * 2 + 1] = w
    }

    fun desenhar(us: Unicornios, vp: FloatArray, cam: FloatArray) {
        val m = us.magia
        n = 0; sobe = Flutua.a()
        passos(m)
        for (u in us.todos) if (u.asas > .01f) { asa(u, 1f, m.tempo); asa(u, -1f, m.tempo) }
        brilhos(m, cam)
        if (n == 0) return

        buf.position(0); buf.put(dados, 0, n * 8); buf.position(0)
        glUseProgram(prog.id)
        glUniformMatrix4fv(prog.u("uVP"), 1, false, vp, 0)
        glUniform1f(prog.u("uT"), m.tempo)
        glBindVertexArray(vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferSubData(GL_ARRAY_BUFFER, 0, n * 32, buf)
        glEnable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE)
        glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        glDrawArrays(GL_TRIANGLES, 0, n)
        glDisable(GL_BLEND); glDepthMask(true)
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    // ------------------------------------------------------------ passos e brilhos
    private fun passos(m: MagiaVoo) {
        val p = m.passos
        for (i in 0 until NP) {
            val k = i * 7
            val idade = p[k + 3]; val vida = p[k + 4]
            if (idade >= vida) continue
            val f = idade / vida
            val r = p[k + 5] * (.25f + .75f * (1f - (1f - f) * (1f - f) * (1f - f)))
            val alfa = min(1f, idade / .04f) * (1f - f) * (1f - f * .5f)
            val x = p[k]; val y = p[k + 1]; val z = p[k + 2]
            val c = cos(p[k + 6] * 6.283f + f); val s = sin(p[k + 6] * 6.283f + f)
            canto(0, x + (-c + s) * r, y, z + (-s - c) * r, -1f, -1f)
            canto(1, x + (c + s) * r, y, z + (s - c) * r, 1f, -1f)
            canto(2, x + (c - s) * r, y, z + (s + c) * r, 1f, 1f)
            canto(3, x + (-c - s) * r, y, z + (-s + c) * r, -1f, 1f)
            quad(q, uv, p[k + 6], alfa, 1f)
        }
    }

    private fun brilhos(m: MagiaVoo, cam: FloatArray) {
        var fx = cam[3] - cam[0]; var fy = cam[4] - cam[1]; var fz = cam[5] - cam[2]
        val l = max(1e-4f, sqrt(fx * fx + fy * fy + fz * fz)); fx /= l; fy /= l; fz /= l
        var rx = -fz; var rz = fx
        val lr = max(1e-4f, hypot(rx, rz)); rx /= lr; rz /= lr
        val ux = -rz * fy; val uy = rz * fx - rx * fz; val uz = rx * fy
        val p = m.faiscas
        for (i in 0 until NF) {
            val k = i * 9
            if (p[k + 6] >= p[k + 7]) continue
            val resto = 1f - p[k + 6] / p[k + 7]
            val t = .075f * (.35f + (i % 5) * .17f) * (.4f + resto) * (1f + .35f * sin(m.tempo * 18f + i))
            val x = p[k]; val y = p[k + 1]; val z = p[k + 2]
            canto(0, x + (-rx - ux) * t, y - uy * t, z + (-rz - uz) * t, -1f, -1f)
            canto(1, x + (rx - ux) * t, y - uy * t, z + (rz - uz) * t, 1f, -1f)
            canto(2, x + (rx + ux) * t, y + uy * t, z + (rz + uz) * t, 1f, 1f)
            canto(3, x + (-rx + ux) * t, y + uy * t, z + (-rz + uz) * t, -1f, 1f)
            quad(q, uv, p[k + 8], resto, 2f)
        }
    }

    // ------------------------------------------------------------ as asas
    private val j = FloatArray(12)          // ombro, cotovelo, punho e ponta (espaço do unicórnio, metros)
    private val dirs = FloatArray(9)        // direção dos três ossos
    private val comp = FloatArray(3)
    private val pos = FloatArray(3); private val eixo = FloatArray(3)
    private val w0 = FloatArray(3); private val w1 = FloatArray(3); private val w2 = FloatArray(3); private val w3 = FloatArray(3)

    /** ponto do bordo de ataque (u = 0 no ombro, 1 na ponta) e a direção do osso ali */
    private fun bordo(u: Float) {
        var d = u * (comp[0] + comp[1] + comp[2])
        var s = 0
        while (s < 2 && d > comp[s]) { d -= comp[s]; s++ }
        val t = (d / max(1e-4f, comp[s])).coerceIn(0f, 1f)
        for (i in 0..2) { pos[i] = j[s * 3 + i] + (j[s * 3 + 3 + i] - j[s * 3 + i]) * t; eixo[i] = dirs[s * 3 + i] }
    }

    private fun asa(un: Unicornio, lado: Float, tempo: Float) {
        val k = M.smooth(un.asas)
        val fase = un.asaFase
        val amp = .66f * un.asaForca * k
        val sobindo = max(0f, cos(fase))     // na batida para cima a asa se recolhe um pouco
        val e1 = .28f + amp * sin(fase)
        val e2 = e1 + .10f + .42f * amp * sin(fase - .7f)
        val e3 = e2 - .08f + .62f * amp * sin(fase - 1.35f)
        val rec = 1f - k
        val s1 = -.38f + .15f * sobindo + rec * 1.75f
        val s2 = .02f + .34f * sobindo + rec * 1.5f
        val s3 = .40f + .62f * sobindo + rec * 1.25f
        val esc = .3f + .7f * k
        comp[0] = .66f * esc; comp[1] = .86f * esc; comp[2] = 1.02f * esc

        // o ombro segue o peito do bicho (sobe e desce com o galope)
        val w = un.skel.world; val o = un.ossoPeito * 16
        j[0] = w[o + 12] * ESCALA + lado * .27f; j[1] = w[o + 13] * ESCALA + .03f; j[2] = w[o + 14] * ESCALA + .05f
        ang(0, e1, s1, lado); ang(1, e2, s2, lado); ang(2, e3, s3, lado)
        for (s in 0..2) for (i in 0..2) j[(s + 1) * 3 + i] = j[s * 3 + i] + dirs[s * 3 + i] * comp[s]

        // penas grandes (de voo), coberteiras médias e as pequenas por cima
        for (i in 0 until 17) {
            val u = .05f + .95f * i / 16f
            val len = M.lerp(.86f, 1.5f, M.smooth((u - .15f) / .7f)) * (if (u > .92f) .84f else 1f)
            pena(un, lado, u, len, .175f, 0f, .92f, tempo)
        }
        for (i in 0 until 13) {
            val u = .03f + .9f * i / 12f
            pena(un, lado, u, M.lerp(.52f, .74f, u), .15f, .018f, .82f, tempo + 1.6f)
        }
        for (i in 0 until 11) {
            val u = .02f + .86f * i / 10f
            pena(un, lado, u, .32f, .12f, .034f, .9f, tempo + 3.1f)
        }
        // o bordo de ataque, um fio de luz
        var ax = j[0]; var ay = j[1]; var az = j[2]
        for (i in 1..12) {
            bordo(i / 12f)
            val g0 = .075f * (1f - (i - 1) / 14f); val g1 = .075f * (1f - i / 14f)
            un.mundo(ax, ay + g0, az, w0); un.mundo(pos[0], pos[1] + g1, pos[2], w1)
            un.mundo(pos[0], pos[1] - g1 * .4f, pos[2] - g1, w2); un.mundo(ax, ay - g0 * .4f, az - g0, w3)
            canto(0, w0[0], w0[1], w0[2], .45f, -.2f); canto(1, w1[0], w1[1], w1[2], .5f, -.2f)
            canto(2, w2[0], w2[1], w2[2], .5f, .2f); canto(3, w3[0], w3[1], w3[2], .45f, .2f)
            quad(q, uv, (i / 12f) * .8f + tempo * .08f, k, 0f)
            ax = pos[0]; ay = pos[1]; az = pos[2]
        }
    }

    private fun ang(s: Int, el: Float, sw: Float, lado: Float) {
        dirs[s * 3] = lado * cos(el) * cos(sw); dirs[s * 3 + 1] = sin(el); dirs[s * 3 + 2] = -cos(el) * sin(sw)
    }

    private fun pena(un: Unicornio, lado: Float, u: Float, comprimento: Float, meia: Float, alto: Float, alfa: Float, tempo: Float) {
        bordo(u)
        val k = M.smooth(un.asas)
        val len = comprimento * (.35f + .65f * k)
        // perto do corpo a pena aponta para trás; na ponta, para fora, como dedos abertos
        val ponta = M.smooth((u - .42f) / .58f)
        var dx = lado * .08f * (1f - ponta) + eixo[0] * ponta * 1.5f
        var dy = -.36f + .14f * ponta + eixo[1] * (.35f + ponta * 1.15f)   // a borda de trás caída: a asa aparece também de trás
        var dz = -1f * (1f - ponta) + (eixo[2] - .45f) * ponta
        val l = max(1e-4f, sqrt(dx * dx + dy * dy + dz * dz)); dx /= l; dy /= l; dz /= l
        // largura: no plano da asa, atravessada na pena (normal = osso x "para trás")
        val nx = -eixo[1]; val ny = eixo[0]; val nz = 0f
        var lx = ny * dz - nz * dy; var ly = nz * dx - nx * dz; var lz = nx * dy - ny * dx
        val ll = sqrt(lx * lx + ly * ly + lz * lz)
        if (ll < 1e-3f) { lx = lado; ly = 0f; lz = 0f } else { lx /= ll; ly /= ll; lz /= ll }
        // a ponta atrasa em relação à batida: a pena curva contra o movimento
        val curva = -.42f * len * un.asaForca * cos(un.asaFase - .9f - u * 1.1f) * (.4f + u * .6f)
        val matiz = u * .8f + tempo * .08f
        var px = 0f; var py = 0f; var pz = 0f; var qx = 0f; var qy = 0f; var qz = 0f
        val seg = 4
        for (i in 0..seg) {
            val t = i / seg.toFloat()
            val cx = pos[0] + dx * len * t
            val cy = pos[1] + alto + dy * len * t + curva * t * t
            val cz = pos[2] + dz * len * t
            un.mundo(cx + lx * meia, cy + ly * meia, cz + lz * meia, w0)
            un.mundo(cx - lx * meia, cy - ly * meia, cz - lz * meia, w1)
            if (i > 0) {
                val ta = (i - 1) / seg.toFloat()
                canto(0, px, py, pz, ta, 1f); canto(1, w0[0], w0[1], w0[2], t, 1f)
                canto(2, w1[0], w1[1], w1[2], t, -1f); canto(3, qx, qy, qz, ta, -1f)
                quad(q, uv, matiz, alfa * k, 0f)
            }
            px = w0[0]; py = w0[1]; pz = w0[2]; qx = w1[0]; qy = w1[1]; qz = w1[2]
        }
    }

    private companion object {
        val ORDEM = intArrayOf(0, 1, 2, 0, 2, 3)
        const val ESCALA = 3.0f
        const val VS = """layout(location=0)in vec3 P;layout(location=1)in vec4 A;layout(location=2)in float K;uniform mat4 uVP;
out vec4 a;out float k;
void main(){a=A;k=K;gl_Position=uVP*vec4(P,1.);}"""
        /** saída pré-multiplicada: a cor aparece tanto no céu claro quanto no escuro, com um pouco de luz somada */
        const val FS = """in vec4 a;in float k;uniform float uT;out vec4 o;
vec3 arco(float h){return clamp(abs(fract(h+vec3(0.,.6667,.3333))*6.-3.)-1.,0.,1.);}
void main(){
 if(k<.5){ // pena
  float t=a.x,v=a.y;float w=pow(max(sin(3.14159*(.07+.91*t)),0.),.55);float d=abs(v)/max(w,.001);if(d>1.)discard;
  float borda=smoothstep(.55,.98,d),haste=1.-smoothstep(0.,.10,abs(v)),veio=.5+.5*sin(t*38.-abs(v)*11.);
  vec3 cor=arco(a.z+t*.14);vec3 c=mix(cor,vec3(1.),.22+.6*haste+.25*borda);
  float al=a.w*(.30+.26*borda+.26*haste+.07*veio)*(1.-.45*smoothstep(.8,1.,t))*(1.-smoothstep(.93,1.,d));
  float pisca=pow(max(0.,sin(t*61.+v*23.+uT*5.+a.z*40.)),30.)*a.w*.5;
  o=vec4(c*al+cor*a.w*.09+vec3(pisca),al);
 }else if(k<1.5){ // passo: anel fino de arco-íris que se abre onde o casco pisou
  vec2 p=a.xy;float r=length(p);if(r>1.)discard;float g=atan(p.y,p.x);
  float q1=(r-.78)*11.,q2=(r-.54)*14.;
  float anel=exp(-q1*q1),dentro=exp(-q2*q2)*.4,miolo=exp(-r*r*16.)*a.w,halo=(1.-r)*(1.-r)*.3;
  float al=clamp(anel+dentro+miolo+halo,0.,1.)*a.w;
  vec3 c=mix(arco(g/6.2832+a.z+r*.35),vec3(1.),clamp(.15+miolo,0.,1.));
  o=vec4(c*al,al*.65);
 }else{ // brilho
  vec2 p=a.xy;float x=abs(p.x),y=abs(p.y);
  float d=clamp(max(max(1.-x*7.-y,1.-y*7.-x),exp(-dot(p,p)*13.)),0.,1.)*a.w;
  o=vec4(mix(arco(a.z+uT*.2),vec3(1.),.4)*d,d*.45);
 }}"""
    }
}
