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

    /** desenha por cima do cenário e dos personagens, com transparência */
    fun draw(vbo: Int, n: Int, vp: FloatArray, cam: FloatArray, tempo: Float) {
        if (n == 0) return
        glUseProgram(prog)
        glUniformMatrix4fv(glGetUniformLocation(prog, "m"), 1, false, vp, 0)
        glUniform3f(glGetUniformLocation(prog, "olho"), cam[0], cam[1], cam[2])
        glUniform1f(glGetUniformLocation(prog, "tv"), tempo)
        glUniform1f(glGetUniformLocation(prog, "tf"), tempo)
        glBindVertexArray(0)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        val p = glGetAttribLocation(prog, "p"); val d = glGetAttribLocation(prog, "n"); val c = glGetAttribLocation(prog, "c")
        glEnableVertexAttribArray(p); glEnableVertexAttribArray(d); glEnableVertexAttribArray(c)
        glVertexAttribPointer(p, 3, GL_FLOAT, false, 40, 0)
        glVertexAttribPointer(d, 3, GL_FLOAT, false, 40, 12)
        glVertexAttribPointer(c, 4, GL_FLOAT, false, 40, 24)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        glDrawArrays(GL_TRIANGLES, 0, n)
        glDisable(GL_BLEND); glDepthMask(true)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    }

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
        const val VERTICE = """
uniform mat4 m; uniform float tv;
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
    } else if (k >= .55) {
        float f = fract(tv * .32 + n.z);
        q.y += n.y * f * .35 + f * .8; q.z += n.x * f * .35; q.x += f * .3;
    }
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
uniform vec3 olho; uniform float tf;
float h21(vec2 p) { p = fract(mod(p, 97.) * vec2(.1031, .1137)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float vn(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h21(i), h21(i + vec2(1., 0.)), f.x), mix(h21(i + vec2(0., 1.)), h21(i + vec2(1., 1.)), f.x), f.y);
}
float onda(vec2 p, float t) { return vn(p * 2.2 + vec2(t * .5, t * .2)) + .5 * vn(p * 5.1 - vec2(t * .3, t * .8)); }
vec3 sup(vec2 p, float t) {
    return vec3(vn(p * 1.9 + vec2(t * .45, t * .17)), vn(p * 2.6 - vec2(t * .22, t * .5)), onda(p, t));
}
void main() {
    float k = C.a, t = tf;
    vec3 cor; float a;
    if (k < .15) {
        float fundo = D.x, imp = D.y;
        vec2 p = P.xz;
        vec2 fl = (C.rg * 2. - 1.) * 1.15;
        float ph0 = fract(t * .22), ph1 = fract(t * .22 + .5);
        float mf = abs(ph0 * 2. - 1.);
        vec2 pa = p - fl * ph0 * 1.4, pb = p - fl * ph1 * 1.4;
        float h = mix(onda(pa, t), onda(pb, t), mf);
        float hx = mix(onda(pa + vec2(.12, 0.), t), onda(pb + vec2(.12, 0.), t), mf);
        float hz = mix(onda(pa + vec2(0., .12), t), onda(pb + vec2(0., .12), t), mf);
        vec3 N = normalize(vec3((h - hx) * .9, 1., (h - hz) * .9));
        vec3 V = normalize(olho - P);
        float fres = pow(1. - max(dot(N, V), 0.), 3.);
        float d1 = smoothstep(0., .9, fundo), d2 = smoothstep(.7, 2.1, fundo);
        vec3 raso = vec3(.55, .88, 1.), meio = vec3(.24, .70, .94), fundoC = vec3(.10, .50, .85);   // a paleta da cachoeira
        cor = mix(mix(raso, meio, d1), fundoC, d2 * .8);
        float c1 = vn(pa * 3.1 + vec2(t * .33, 0.)), c2 = vn(pb * 3.5 - vec2(0., t * .29));
        float caus = pow(clamp(1. - abs(c1 - c2) * 1.6, 0., 1.), 5.);
        cor += vec3(.7, .93, 1.) * caus * .2 * (1. - d1 * .7);
        vec3 ceu = mix(vec3(.50, .70, 1.), vec3(.92, .82, 1.), vn(p * .45 + t * .05));
        cor = mix(cor, ceu, clamp(fres * .85, 0., .66));
        cor += vec3(1., .96, .88) * pow(max(dot(reflect(-normalize(vec3(-.5, .8, .2)), N), V), 0.), 90.) * .8;
        float onda_m = .5 + .5 * sin(fundo * 38. - t * 1.4 + vn(p * 3.) * 4.);
        float margem = (1. - smoothstep(.05, .22, fundo)) * (.35 + .4 * onda_m);
        float perto = 1. - smoothstep(.2, 3.4, imp);
        float espuma = perto * smoothstep(.45, .8, vn(p * 4. + vec2(-t * 1.5, t * .3)) * .6 + vn(p * 9. - t * 1.1) * .4 + perto * .35);
        float aneis = smoothstep(.8, 1., sin(imp * 7. - t * 3.8)) * (1. - smoothstep(.8, 4.4, imp)) * .25;
        float branco = clamp(margem + espuma + aneis, 0., 1.);
        cor = mix(cor, vec3(.95, 1., 1.), branco * .85);
        a = mix(.28, .62, smoothstep(.05, 1.4, fundo)) + fres * .12 + branco * .3;
        a *= smoothstep(.01, .08, fundo);
    } else if (k < .35) {
        float s = D.x, v = D.y, batida = D.z;
        float u = s * C.r * 3.;
        float n1 = vn(vec2(u * 3.2, v * .55 - t * 2.6));
        float n2 = vn(vec2(u * 8. + 7., v * 1.1 - t * 4.2));
        float n3 = vn(vec2(u * 1.6 + 3., v * .3 - t * 1.5));
        float fio = n1 * .5 + n2 * .3 + n3 * .2;
        float fino = vn(vec2(u * 24., v * 1.6 - t * 7.));
        float espuma = smoothstep(.55, .8, fio + batida * .3);
        float borda = 1. - abs(s);
        float corte = smoothstep(0., .22, borda + (n2 - .5) * .3);
        if (k < .25) {
            vec3 azul = mix(vec3(.10, .50, .85), vec3(.55, .88, 1.), smoothstep(.3, .7, fio));
            cor = mix(azul, vec3(.95, .99, 1.), espuma * .8);
            cor += vec3(.6, .85, 1.) * smoothstep(.8, 1., fino) * .25;
            cor = mix(cor, vec3(1.), batida * batida * .6);
            a = corte * clamp(.62 + fio * .3 + espuma * .2 + batida * .2, 0., .95);
        } else {
            cor = mix(vec3(.7, .92, 1.), vec3(1.), espuma);
            a = corte * clamp(smoothstep(.5, .78, fio + batida * .25) * .8 + fino * .12, 0., .85);
        }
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
    } else {
        float f = fract(tf * .32 + D.z);
        float r = length(D.xy);
        cor = vec3(.86, .95, 1.);
        a = (1. - smoothstep(.15, 1., r)) * sin(f * 3.14159) * .3;
    }
    gl_FragColor = vec4(cor, clamp(a, 0., 1.));
}
"""
    }
}
