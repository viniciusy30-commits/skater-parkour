package com.skaterparkour.app

import android.opengl.GLES30.*

/**
 * Água da casa flutuante: cachoeira, lagoas, rio, respingos, névoa e o redemoinho do portal.
 * Camada AGUA do casa.bin; o 10º número do vértice diz o tipo e a "normal" leva os dados de cada tipo.
 */
class AguaGfx {
    private val prog: Int = glCreateProgram()
    private val clipCorners = FloatArray(32)
    private val uM: Int
    private val uEye: Int
    private val uTv: Int
    private val uTf: Int
    private val uPulse: Int
    private val uPulseF: Int
    private val uFl: Int
    private val aP: Int
    private val aN: Int
    private val aC: Int

    init {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
        glAttachShader(prog, sh(GL_VERTEX_SHADER, VERTICE))
        glAttachShader(prog, sh(GL_FRAGMENT_SHADER, FRAGMENTO))
        glLinkProgram(prog)
        uM = glGetUniformLocation(prog, "m")
        uEye = glGetUniformLocation(prog, "olho")
        uTv = glGetUniformLocation(prog, "tv")
        uTf = glGetUniformLocation(prog, "tf")
        uPulse = glGetUniformLocation(prog, "pulso")
        uPulseF = glGetUniformLocation(prog, "pulsof")
        uFl = glGetUniformLocation(prog, "fl")
        aP = glGetAttribLocation(prog, "p")
        aN = glGetAttribLocation(prog, "n")
        aC = glGetAttribLocation(prog, "c")
    }

    /** caixa de cada camada de água (x0, x1, y0, y1, z0, z1): fora do campo de visão a camada nem é desenhada */
    private val CAIXAS = arrayOf(
        floatArrayOf(-104f, 86f, -500f, 20f, -84f, 96f),          // lagoas, rio e lagos de todas as ilhas do reino
        floatArrayOf(-4f, 36f, -28f, 13f, -23f, 14f),           // lago e cachoeiras da Ilha da Casa (camada 17)
        floatArrayOf(-18f, -12.5f, -0.5f, 4.5f, -2.2f, 3.2f))  // portal de chão da ilha da casa

    /** a caixa aparece (mesmo que em parte) na tela? teste dos 8 cantos contra os 6 planos do campo de visão */
    private fun visivel(vp: FloatArray, b: FloatArray): Boolean {
        val clip = clipCorners
        for (i in 0 until 8) {
            val x = if ((i and 1) == 0) b[0] else b[1]; val y = if ((i and 2) == 0) b[2] else b[3]; val z = if ((i and 4) == 0) b[4] else b[5]
            val o = i * 4
            clip[o] = vp[0] * x + vp[4] * y + vp[8] * z + vp[12]
            clip[o + 1] = vp[1] * x + vp[5] * y + vp[9] * z + vp[13]
            clip[o + 2] = vp[2] * x + vp[6] * y + vp[10] * z + vp[14]
            clip[o + 3] = vp[3] * x + vp[7] * y + vp[11] * z + vp[15]
        }
        for (plano in 0 until 6) {
            var fora = 0
            for (i in 0 until 8) {
                val o = i * 4
                val x = clip[o]; val y = clip[o + 1]; val z = clip[o + 2]; val w = clip[o + 3]
                val v = when (plano) { 0 -> x + w; 1 -> w - x; 2 -> y + w; 3 -> w - y; 4 -> z + w; else -> w - z }
                if (v < 0f) fora++
            }
            if (fora == 8) return false
        }
        return true
    }


    /** desenha por cima do cenário e dos personagens, com transparência; pulso (0..1) acende os portais de chão no teletransporte */
    fun draw(vbo: IntArray, n: IntArray, vp: FloatArray, cam: FloatArray, tempo: Float, pulso: Float = 0f, ilha: Boolean = false) {
        var algum = false
        for (k in CAMADAS.indices) if ((CAMADAS[k] == 17) == ilha && n[CAMADAS[k]] > 0 && visivel(vp, CAIXAS[k])) { algum = true; break }
        if (!algum) return
        glUseProgram(prog)
        glUniformMatrix4fv(uM, 1, false, vp, 0)
        glUniform3f(uEye, cam[0], cam[1], cam[2])
        glUniform1f(uTv, tempo)
        glUniform1f(uTf, tempo)
        glUniform1f(uPulse, pulso)
        glUniform1f(uPulseF, pulso)
        glUniform2f(uFl, Flutua.a(), Flutua.b())
        glBindVertexArray(0)
        glEnableVertexAttribArray(aP); glEnableVertexAttribArray(aN); glEnableVertexAttribArray(aC)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        for (k in CAMADAS.indices) {
            val i = CAMADAS[k]
            if ((i == 17) != ilha || n[i] == 0 || !visivel(vp, CAIXAS[k])) continue
            glBindBuffer(GL_ARRAY_BUFFER, vbo[i])
            glVertexAttribPointer(aP, 3, GL_FLOAT, false, 40, 0)
            glVertexAttribPointer(aN, 3, GL_FLOAT, false, 40, 12)
            glVertexAttribPointer(aC, 4, GL_FLOAT, false, 40, 24)
            glDrawArrays(GL_TRIANGLES, 0, n[i])  // n = nvert das camadas de agua (float40, formato 1)
        }
        glDisable(GL_BLEND); glDepthMask(true)
        glDisableVertexAttribArray(aP); glDisableVertexAttribArray(aN); glDisableVertexAttribArray(aC)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

    /** clarão do teletransporte por cima de tudo (k de 0 a 1) */
    fun flash(k: Float) {

        if (k <= 0.01f) return
        if (flashProg == 0) {
            fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
            flashProg = glCreateProgram()
            glAttachShader(flashProg, sh(GL_VERTEX_SHADER, "attribute vec2 p; varying vec2 q; void main() { q = p; gl_Position = vec4(p, 0., 1.); }"))
            glAttachShader(flashProg, sh(GL_FRAGMENT_SHADER, "precision mediump float; varying vec2 q; uniform float k; void main() { float r = clamp(length(q) * .72, 0., 1.); vec3 c = mix(vec3(.92, 1., 1.), vec3(.25, .85, 1.), r); gl_FragColor = vec4(c, k * (.55 + .45 * r)); }"))
            glLinkProgram(flashProg)
            flashK = glGetUniformLocation(flashProg, "k"); flashP = glGetAttribLocation(flashProg, "p")
        }
        glUseProgram(flashProg)
        glUniform1f(flashK, k.coerceAtMost(1f))
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        glEnableVertexAttribArray(flashP); glVertexAttribPointer(flashP, 2, GL_FLOAT, false, 0, tela)
        glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(flashP); glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST)
    }
    private var flashProg = 0
    private var flashK = -1
    private var flashP = -1

    /** véu azul por cima de tudo quando a câmera está debaixo d'água (k de 0 a 1) */
    fun veu(k: Float) {
        if (k <= 0.02f) return
        if (veuProg == 0) {
            fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
            veuProg = glCreateProgram()
            glAttachShader(veuProg, sh(GL_VERTEX_SHADER, "attribute vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }"))
            glAttachShader(veuProg, sh(GL_FRAGMENT_SHADER, "precision mediump float; uniform float k; void main() { gl_FragColor = vec4(.02, .28, .45, k); }"))
            glLinkProgram(veuProg)
            veuK = glGetUniformLocation(veuProg, "k"); veuP = glGetAttribLocation(veuProg, "p")
        }
        glUseProgram(veuProg)
        glUniform1f(veuK, 0.42f * k.coerceAtMost(1f))
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        glEnableVertexAttribArray(veuP); glVertexAttribPointer(veuP, 2, GL_FLOAT, false, 0, tela)
        glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(veuP); glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST)
    }
    private var veuProg = 0
    private var veuK = -1
    private var veuP = -1
    private val tela = java.nio.ByteBuffer.allocateDirect(24).order(java.nio.ByteOrder.nativeOrder()).asFloatBuffer().apply { put(floatArrayOf(-1f, -1f, 3f, -1f, -1f, 3f)); position(0) }

    private companion object {
        /** camadas do casa.bin com água: ilha da cachoeira, queda da borda, portal de chão da casa */
        val CAMADAS = intArrayOf(16, 17, 18)
        const val VERTICE = """
uniform mat4 m; uniform float tv, pulso; uniform vec2 fl;
attribute vec3 p, n; attribute vec4 c;
varying vec3 P, D; varying vec4 C;
void main() {
    vec3 q = p; float k = c.a;
    if (k < .15) {
        q.y += .018 * sin(q.x * 3.1 + tv * 2.1) + .014 * sin(q.z * 4.3 - tv * 2.7);
        q.y += (1. - smoothstep(0., 1.6, n.y)) * .055 * sin(tv * 9. + q.z * 7. + q.x * 5.);
    } else if (k < .35) {
        float forca = k < .25 ? 1. : 1.8;
        q.x += forca * (.045 * sin(n.y * 2.6 - tv * 7. + n.x * 4.) + .03 * sin(n.x * 9. + tv * 3.));
        q.z += .025 * sin(n.y * 1.9 - tv * 5.);
    } else if (k > .45 && k < .55) {
        float f = fract(tv * 1.25 + n.x);
        q.x += n.y * f; q.z += n.z * f; q.y += f * (1. - f) * (1.4 + n.x * 2.2);
    } else if (k >= .55 && k < .65) {
        float f = fract(tv * .32 + n.z);
        q.y += n.y * f * .35 + f * .8; q.z += n.x * f * .35; q.x += f * .3;
    } else if (k >= .75 && k < .85) {
        float f = fract(tv * (.45 + pulso * 1.2) + n.x);
        float ang = n.z + f * 3.4 + tv * pulso * 2.;
        float rr = n.y * (1. - f * .55);
        q.x += cos(ang) * rr; q.z += sin(ang) * rr; q.y += f * (2.4 + pulso * 1.6);
    }
    q.y += (p.x < -23.8) ? fl.x : fl.y;
    P = q; D = n; C = c;
    gl_Position = m * vec4(q, 1.);
}

"""
        const val FRAGMENTO = """
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec3 P, D; varying vec4 C;
uniform vec3 olho; uniform float tf, pulsof;
float h21(vec2 p) { p = fract(mod(p, 97.) * vec2(.1031, .1137)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float vn(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), f.x), f.y);
}
void main() {
    float k = C.a, t = tf;
    vec3 cor; float a;
    float desce = 1. - smoothstep(-24., -320., P.y);      // a queda da borda some devagar: vai até o infinito
    if (k < .15) {
        // água translúcida estilo anime: raso turquesa -> fundo azul, cáusticas largas e suaves, brilho de sol, espuma macia na margem
        float fundo = D.x, imp = D.y;
        vec2 fl = (C.rg * 2. - 1.) * 1.15;
        vec2 d1 = length(fl) > .05 ? normalize(fl) : vec2(0., 1.);
        vec2 p = P.xz - d1 * t * .5;
        float w1 = vn(p * .62 + vec2(t * .07, -t * .05));
        float w2 = vn(p * .62 + vec2(-t * .06, t * .08) + 7.3);
        float w3 = vn(p * 1.15 + vec2(t * .10, t * .06) + 3.1);
        float w4 = vn(p * 1.15 + vec2(-t * .08, t * .09) + 11.7);
        float caust = (1. - smoothstep(0., .075, abs(w1 - w2))) * .65 + (1. - smoothstep(0., .06, abs(w3 - w4))) * .35;
        vec3 vis = normalize(olho - P);
        float fr = pow(1. - clamp(vis.y, 0., 1.), 3.);
        float prof = smoothstep(.05, 2.6, fundo);
        cor = mix(vec3(.52, .81, .92), vec3(.38, .73, .90), smoothstep(.0, .55, prof));   // v129: mesma cor azul-clara da cachoeira (rio, lagoa e queda combinam)
        cor = mix(cor, vec3(.20, .52, .80), smoothstep(.45, 1., prof) * .5);
        cor += vec3(.70, .95, .98) * caust * (.14 + .12 * (1. - prof));
        cor = mix(cor, vec3(.82, .93, 1.), fr * .38);
        float brilho = smoothstep(.80, .95, vn(p * 2.2 + vec2(t * .45, t * .3)));
        cor += vec3(1., .98, .9) * brilho * .22 * (1. - fr);
        float onda = .5 + .5 * sin(dot(P.xz, vec2(2.3, 1.9)) + t * 2.2);
        float margem = 1. - smoothstep(.07, .30 + .14 * onda, fundo);
        float perto = 1. - smoothstep(1., 8., imp);
        float mancha = smoothstep(.56, .74, vn(p * 1.5 + vec2(t * .6, -t * .5)));
        float anel = smoothstep(.82, 1., sin(imp * 2.4 - t * 3.2)) * (1. - smoothstep(2.5, 11., imp)) * .55;
        float branco = clamp(margem * .9 + mancha * perto * .85 + anel, 0., 1.);
        cor = mix(cor, vec3(.97, 1., 1.), branco);
        a = mix(.46, .84, smoothstep(.1, 2.4, fundo)) + branco * .16 + fr * .08;
        a *= smoothstep(.01, .09, fundo);
    } else if (k < .35) {
        // cachoeira: véu d'água translúcido, filetes claros que descem, espuma no lábio de cima e na batida de baixo
        float s = D.x, v = D.y, batida = D.z;
        float u = s * C.r * 8.;
        float n1 = vn(vec2(u * 1.5, v * .32 - t * 2.3));
        float n2 = vn(vec2(u * 3.4 + 7., v * .75 - t * 3.7));
        float n3 = vn(vec2(u * .7 + 3., v * .16 - t * 1.4));
        float fio = n1 * .5 + n2 * .3 + n3 * .2;
        float borda = 1. - abs(s);
        float corte = smoothstep(0., .30, borda + (n2 - .5) * .24);
        float lab = (1. - smoothstep(0., 1.8, v)) * smoothstep(.0, .25, borda);
        float filete = smoothstep(.60, .80, n1);
        if (k < .25) {
            cor = mix(vec3(.46, .78, .90), vec3(.72, .92, .98), smoothstep(.3, .8, fio));
            cor = mix(cor, vec3(.98, 1., 1.), filete * .7);
            cor = mix(cor, vec3(1.), max(lab * .85, batida * smoothstep(.45, .8, fio + batida * .3)));
            a = corte * mix(.58, .88, smoothstep(.35, .8, fio));
            a = max(a, corte * max(lab * .9, batida * .8));
        } else {
            cor = vec3(.97, 1., 1.);
            a = corte * (smoothstep(.58, .78, n2) * .5 + batida * smoothstep(.4, .7, n1) * .55 + lab * .4);
        }
        cor = mix(vec3(.80, .92, 1.), cor, desce);
        a *= desce;
    } else if (k < .45) {
        vec2 q = D.xy; float r = length(q);
        float ang = atan(q.y, q.x);
        float giro = r * 4. - t * 1.3;
        vec2 g = vec2(q.x * cos(giro) - q.y * sin(giro), q.x * sin(giro) + q.y * cos(giro));
        float nuvem = vn(g * 4. + 11.) * .65 + vn(g * 9. + 5.) * .35;
        float braco = .5 + .5 * sin(ang * 3. + r * 10. - t * 3.2);
        cor = mix(vec3(.02, .16, .42), vec3(.10, .55, .88), smoothstep(.2, .9, braco * .6 + nuvem * .6));
        cor = mix(cor, vec3(.55, .93, 1.), smoothstep(.62, .85, nuvem) * braco);
        cor += vec3(.75, .97, 1.) * pow(1. - clamp(r, 0., 1.), 2.2) * (.8 + .2 * sin(t * 3.));
        cor += step(.985, h21(floor(g * 38.))) * (.4 + .4 * sin(t * 5. + r * 30.));
        float aro = smoothstep(.8, .98, r);
        cor = mix(cor, vec3(.8, 1., 1.), aro * (.55 + .4 * vn(vec2(cos(ang), sin(ang)) * 5. + t * 2.)));
        a = .97;
    } else if (k < .55) {
        cor = vec3(.86, .97, 1.); a = .85;
    } else if (k < .65) {

        float f = fract(tf * .32 + D.z);
        float r = length(D.xy);
        cor = vec3(.86, .95, 1.);
        a = (1. - smoothstep(.15, 1., r)) * sin(f * 3.14159) * .3 * desce;
    } else if (k < .75) {
        // portal de chão: redemoinho azul com miolo brilhante e aro de runas; acende (pulsof) quando alguém é teletransportado
        vec2 q = D.xy; float r = length(q);
        float ang = atan(q.y, q.x);
        float giro = r * 5. - t * (1.6 + pulsof * 5.);
        vec2 g = vec2(q.x * cos(giro) - q.y * sin(giro), q.x * sin(giro) + q.y * cos(giro));
        float nuvem = vn(g * 3. + 11.) * .65 + vn(g * 7. + 5.) * .35;
        float braco = .5 + .5 * sin(ang * 3. + r * 9. - t * (3.4 + pulsof * 6.));
        cor = mix(vec3(.02, .20, .48), vec3(.12, .62, .95), smoothstep(.2, .9, braco * .6 + nuvem * .6));
        cor = mix(cor, vec3(.70, .98, 1.), smoothstep(.62, .85, nuvem) * braco);
        cor += vec3(.70, .97, 1.) * pow(1. - clamp(r, 0., 1.), 2.) * (.7 + .3 * sin(t * 3.) + pulsof * 1.6);
        float aro = smoothstep(.80, .97, r);
        cor = mix(cor, vec3(.85, 1., 1.), aro * (.6 + .4 * sin(ang * 12. - t * 4.)));
        cor += pulsof * vec3(.35, .5, .5);
        a = (1. - smoothstep(.95, 1., r)) * .94;
    } else if (k < .85) {
        // faíscas que sobem em espiral
        float f = fract(tf * (.45 + pulsof * 1.2) + D.x);
        cor = mix(vec3(.55, .95, 1.), vec3(1.), pulsof);
        a = sin(f * 3.14159) * .95;
    } else {
        // coluna de luz: listras que sobem, mais forte embaixo
        float h = D.y;
        float s = .6 + .4 * sin(D.x * 6.2832 + h * 6. - t * 3.);
        cor = mix(vec3(.88, 1., 1.), vec3(.35, .88, 1.), h);
        a = pow(1. - h, 1.6) * (.12 + .2 * s) * (.8 + pulsof * 1.6) * D.z;
    }
    gl_FragColor = vec4(cor, clamp(a, 0., 1.));

}
"""
    }
}
