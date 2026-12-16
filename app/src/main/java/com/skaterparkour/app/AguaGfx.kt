package com.skaterparkour.app

import android.opengl.GLES30.*

/**
 * Água da casa flutuante: cachoeira, lagoas, rio, respingos, névoa e o redemoinho do portal.
 * Camada AGUA do casa.bin; o 10º número do vértice diz o tipo e a "normal" leva os dados de cada tipo.
 */
class AguaGfx {
    private val prog: Int = glCreateProgram()

    init {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
        glAttachShader(prog, sh(GL_VERTEX_SHADER, VERTICE))
        glAttachShader(prog, sh(GL_FRAGMENT_SHADER, FRAGMENTO))
        glLinkProgram(prog)
    }

    /** caixa de cada camada de água (x0, x1, y0, y1, z0, z1): fora do campo de visão a camada nem é desenhada */
    private val CAIXAS = arrayOf(
        floatArrayOf(-104f, 86f, -14f, 20f, -84f, 84f),          // lagoas, rio e lagos de todas as ilhas do reino
        floatArrayOf(-104f, 86f, -500f, 8f, -84f, 84f),         // as quedas das bordas, que descem até o infinito
        floatArrayOf(-18f, -12.5f, -0.5f, 4.5f, -2.2f, 3.2f))  // portal de chão da ilha da casa

    /** a caixa aparece (mesmo que em parte) na tela? teste dos 8 cantos contra os 6 planos do campo de visão */
    private fun visivel(vp: FloatArray, b: FloatArray): Boolean {
        val cx = FloatArray(8); val cy = FloatArray(8); val cz = FloatArray(8); val cw = FloatArray(8)
        for (i in 0 until 8) {
            val x = if ((i and 1) == 0) b[0] else b[1]; val y = if ((i and 2) == 0) b[2] else b[3]; val z = if ((i and 4) == 0) b[4] else b[5]
            cx[i] = vp[0] * x + vp[4] * y + vp[8] * z + vp[12]
            cy[i] = vp[1] * x + vp[5] * y + vp[9] * z + vp[13]
            cz[i] = vp[2] * x + vp[6] * y + vp[10] * z + vp[14]
            cw[i] = vp[3] * x + vp[7] * y + vp[11] * z + vp[15]
        }
        for (plano in 0 until 6) {
            var fora = 0
            for (i in 0 until 8) {
                val v = when (plano) { 0 -> cx[i] + cw[i]; 1 -> cw[i] - cx[i]; 2 -> cy[i] + cw[i]; 3 -> cw[i] - cy[i]; 4 -> cz[i] + cw[i]; else -> cw[i] - cz[i] }
                if (v < 0f) fora++
            }
            if (fora == 8) return false
        }
        return true
    }


    /** desenha por cima do cenário e dos personagens, com transparência; pulso (0..1) acende os portais de chão no teletransporte */
    fun draw(vbo: IntArray, n: IntArray, vp: FloatArray, cam: FloatArray, tempo: Float, pulso: Float = 0f) {
        var algum = false
        for (k in CAMADAS.indices) if (n[CAMADAS[k]] > 0 && visivel(vp, CAIXAS[k])) { algum = true; break }
        if (!algum) return
        glUseProgram(prog)
        glUniformMatrix4fv(glGetUniformLocation(prog, "m"), 1, false, vp, 0)
        glUniform3f(glGetUniformLocation(prog, "olho"), cam[0], cam[1], cam[2])
        glUniform1f(glGetUniformLocation(prog, "tv"), tempo)
        glUniform1f(glGetUniformLocation(prog, "tf"), tempo)
        glUniform1f(glGetUniformLocation(prog, "pulso"), pulso)
        glUniform1f(glGetUniformLocation(prog, "pulsof"), pulso)
        glUniform2f(glGetUniformLocation(prog, "fl"), Flutua.a(), Flutua.b())
        glBindVertexArray(0)
        val p = glGetAttribLocation(prog, "p"); val d = glGetAttribLocation(prog, "n"); val c = glGetAttribLocation(prog, "c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(d); glEnableVertexAttribArray(c)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        for (k in CAMADAS.indices) {
            val i = CAMADAS[k]
            if (n[i] == 0 || !visivel(vp, CAIXAS[k])) continue
            glBindBuffer(GL_ARRAY_BUFFER, vbo[i])
            glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, 0)
            glVertexAttribPointer(d, 3, GL_FLOAT, false, 40, 12)
            glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, 24)
            glDrawArrays(GL_TRIANGLES, 0, n[i])  // n = nvert das camadas de agua (float40, formato 1)
        }
        glDisable(GL_BLEND); glDepthMask(true)
        glDisableVertexAttribArray(p); glDisableVertexAttribArray(d); glDisableVertexAttribArray(c)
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
        }
        glUseProgram(flashProg)
        glUniform1f(glGetUniformLocation(flashProg, "k"), k.coerceAtMost(1f))
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        val a = glGetAttribLocation(flashProg, "p")
        glEnableVertexAttribArray(a); glVertexAttribPointer(a, 2, GL_FLOAT, false, 0, tela)
        glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(a); glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST)
    }
    private var flashProg = 0

    /** véu azul por cima de tudo quando a câmera está debaixo d'água (k de 0 a 1) */
    fun veu(k: Float) {
        if (k <= 0.02f) return
        if (veuProg == 0) {
            fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
            veuProg = glCreateProgram()
            glAttachShader(veuProg, sh(GL_VERTEX_SHADER, "attribute vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }"))
            glAttachShader(veuProg, sh(GL_FRAGMENT_SHADER, "precision mediump float; uniform float k; void main() { gl_FragColor = vec4(.02, .28, .45, k); }"))
            glLinkProgram(veuProg)
        }
        glUseProgram(veuProg)
        glUniform1f(glGetUniformLocation(veuProg, "k"), 0.42f * k.coerceAtMost(1f))
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        val a = glGetAttribLocation(veuProg, "p")
        glEnableVertexAttribArray(a); glVertexAttribPointer(a, 2, GL_FLOAT, false, 0, tela)
        glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(a); glDisable(GL_BLEND); glEnable(GL_DEPTH_TEST)
    }
    private var veuProg = 0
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
        // rio e lagoas: ondas por senos (sem ruído), ondulação que corre a favor da correnteza, listras de fluxo e brilho
        float fundo = D.x, imp = D.y;
        vec2 p = P.xz;
        vec2 fl = (C.rg * 2. - 1.) * 1.15;
        float fm = length(fl);
        vec2 d1 = fm > .05 ? fl / fm : vec2(.8, .6);
        vec2 d2 = vec2(-d1.y, d1.x);
        float f1 = dot(p, d1) * 2.7 - t * (1.1 + fm * 1.3);
        float f2 = dot(p, d1 * .8 + d2 * .6) * 5.3 - t * 1.9;
        float f3 = dot(p, d1 * .6 - d2 * .8) * 7.9 + t * 1.4;
        vec2 gr = d1 * cos(f1) * .11 + (d1 * .8 + d2 * .6) * cos(f2) * .075 + (d1 * .6 - d2 * .8) * cos(f3) * .045;
        vec3 N = normalize(vec3(-gr.x, 1., -gr.y));
        vec3 V = normalize(olho - P);

        float fres = pow(1. - max(dot(N, V), 0.), 3.);
        float d1d = smoothstep(0., .9, fundo), d2d = smoothstep(.7, 1.9, fundo);
        vec3 raso = vec3(.60, .93, .95), meio = vec3(.20, .72, .92), fundoC = vec3(.06, .40, .80);
        cor = mix(mix(raso, meio, d1d), fundoC, d2d * .85);
        float c1 = vn(p * 3.1 + vec2(t * .33, 0.)), c2 = vn(p * 3.5 - vec2(0., t * .29));
        float caus = pow(clamp(1. - abs(c1 - c2) * 1.6, 0., 1.), 5.);
        cor += vec3(.7, .93, 1.) * caus * .22 * (1. - d1d * .6);
        // listras claras que escorrem pelo rio
        float lis = vn(vec2(dot(p, d2) * 4.2, dot(p, d1) * .9 - t * (.9 + fm * 1.4)));
        cor += vec3(.75, .95, 1.) * smoothstep(.66, .9, lis) * clamp(fm * 1.4, 0., 1.) * .26;
        vec3 ceu = mix(vec3(.50, .70, 1.), vec3(.92, .82, 1.), .5 + .5 * sin(p.x * .45 + p.y * .0 + t * .05));
        cor = mix(cor, ceu, clamp(fres * .85, 0., .62));
        cor += vec3(1., .96, .88) * pow(max(dot(reflect(-normalize(vec3(-.5, .8, .2)), N), V), 0.), 70.) * .9;
        float onda_m = .5 + .5 * sin(fundo * 38. - t * 1.4 + sin(p.x * 3. + p.y * 2.) * 3.);
        float margem = (1. - smoothstep(.05, .22, fundo)) * (.35 + .4 * onda_m);
        float espuma = 0.;
        float perto = 1. - smoothstep(.2, 3.4, imp);
        if (perto > .02) {
            espuma = perto * smoothstep(.45, .8, vn(p * 4. + vec2(-t * 1.5, t * .3)) * .6 + vn(p * 9. - t * 1.1) * .4 + perto * .35);
            espuma += smoothstep(.8, 1., sin(imp * 7. - t * 3.8)) * (1. - smoothstep(.8, 4.4, imp)) * .25;
        }
        float branco = clamp(margem + espuma, 0., 1.);
        cor = mix(cor, vec3(.95, 1., 1.), branco * .85);
        a = mix(.30, .66, smoothstep(.05, 1.4, fundo)) + fres * .12 + branco * .3;
        a *= smoothstep(.01, .08, fundo);
    } else if (k < .35) {
        // cortinas d'água: só dois ruídos por pixel
        float s = D.x, v = D.y, batida = D.z;
        float u = s * C.r * 3.;
        float n1 = vn(vec2(u * 3.2, v * .55 - t * 2.6));
        float n2 = vn(vec2(u * 8. + 7., v * 1.1 - t * 4.2));
        float fio = n1 * .6 + n2 * .4;

        float espuma = smoothstep(.55, .8, fio + batida * .3);
        float borda = 1. - abs(s);
        float corte = smoothstep(0., .22, borda + (n2 - .5) * .3);
        if (k < .25) {
            // mesma água do rio: no topo da queda a cor e a transparência são as do rio e só depois vão ficando mais claras e rajadas
            vec3 rioC = vec3(.20, .72, .92);
            float lab = 1. - smoothstep(0., 3.4, v);
            vec3 azul = mix(mix(vec3(.12, .58, .90), rioC, .45), vec3(.62, .92, 1.), smoothstep(.3, .7, fio));
            azul = mix(azul, rioC, lab * .85);
            espuma *= 1. - lab * .6;
            cor = mix(azul, vec3(.95, .99, 1.), espuma * .8);
            cor += vec3(.6, .85, 1.) * smoothstep(.82, 1., n2) * .25;
            cor = mix(cor, vec3(1.), batida * batida * .6);
            a = corte * clamp(.52 + fio * .26 + espuma * .2 + batida * .2, 0., .93);
            a = mix(a, corte * .64, lab);
        } else {
            cor = mix(vec3(.7, .92, 1.), vec3(1.), espuma);
            a = corte * clamp(smoothstep(.5, .78, fio + batida * .25) * .8 + n2 * .1, 0., .85);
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
