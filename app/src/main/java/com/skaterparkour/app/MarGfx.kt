package com.skaterparkour.app

import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** Mar sem fim embaixo da Ilha da Casa: um plano que acompanha a câmera e se dissolve no céu no horizonte. */
class MarGfx {
    private val prog = glCreateProgram()
    private val uM: Int
    private val uEye: Int
    private val uT: Int
    private val aP: Int
    private val quad = ByteBuffer.allocateDirect(48).order(ByteOrder.nativeOrder()).asFloatBuffer().apply {
        put(floatArrayOf(-1f, -1f, 1f, -1f, 1f, 1f, -1f, -1f, 1f, 1f, -1f, 1f)); position(0)
    }

    init {
        fun sh(tipo: Int, src: String): Int { val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s); return s }
        glAttachShader(prog, sh(GL_VERTEX_SHADER,
            "uniform mat4 m; uniform vec3 olho; attribute vec2 p; varying vec3 P;" +
            "void main(){P=vec3(olho.x+p.x*140.,-3.,olho.z+p.y*140.);gl_Position=m*vec4(P,1.);}"))
        glAttachShader(prog, sh(GL_FRAGMENT_SHADER, FRAGMENTO))
        glLinkProgram(prog)
        uM = glGetUniformLocation(prog, "m"); uEye = glGetUniformLocation(prog, "olho")
        uT = glGetUniformLocation(prog, "t"); aP = glGetAttribLocation(prog, "p")
    }

    fun draw(vp: FloatArray, cam: FloatArray, tempo: Float) {
        glUseProgram(prog)
        glUniformMatrix4fv(uM, 1, false, vp, 0)
        glUniform3f(uEye, cam[0], cam[1], cam[2])
        glUniform1f(uT, tempo % 600f)
        glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        glEnableVertexAttribArray(aP); glVertexAttribPointer(aP, 2, GL_FLOAT, false, 0, quad)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glDepthMask(false)
        glDrawArrays(GL_TRIANGLES, 0, 6)
        glDisable(GL_BLEND); glDepthMask(true)
        glDisableVertexAttribArray(aP)
    }

    private companion object {
        const val FRAGMENTO = """
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec3 P; uniform vec3 olho; uniform float t;
float h(vec2 p) { p = fract(mod(p, 97.) * vec2(.1031, .1137)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float vn(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3. - 2. * f);
    return mix(mix(h(i), h(i + vec2(1., 0.)), f.x), mix(h(i + vec2(0., 1.)), h(i + vec2(1., 1.)), f.x), f.y);
}
void main() {
    vec3 d = olho - P; float dist = length(d); vec3 v = d / dist;
    float a = vn(P.xz * .11 + vec2(t * .09, t * .05));
    float b = vn(P.xz * .23 - vec2(t * .07, -t * .11) + 7.);
    float c = vn(P.xz * .71 + vec2(-t * .2, t * .16) + 3.);
    float onda = a * .5 + b * .33 + c * .17;
    vec3 cor = mix(vec3(.02, .09, .23), vec3(.05, .25, .46), smoothstep(.3, .75, onda));
    float fr = pow(1. - clamp(v.y, 0., 1.), 4.);
    cor = mix(cor, vec3(.17, .17, .38), fr * .7);
    float crista = 1. - smoothstep(0., .035, abs(a - b));
    cor += vec3(.20, .42, .58) * crista * .5;
    float lua = smoothstep(.80, .95, c) * smoothstep(.45, .8, onda);
    cor += vec3(.75, .86, 1.) * lua * .45;
    // espuma onde a cachoeira bate
    float r = length((P.xz - vec2(32.8, -4.)) * vec2(1., .75));
    float espuma = (1. - smoothstep(1.5, 8., r)) * (.55 + .9 * vn(P.xz * 1.1 - vec2(t * 1.3, t * .4)));
    float anel = smoothstep(.75, 1., sin(r * 1.5 - t * 3.)) * (1. - smoothstep(5., 17., r));
    cor = mix(cor, vec3(.87, .96, 1.), clamp(espuma + anel * .45, 0., 1.));
    // espuma em volta do paredão da ilha
    vec2 u = abs((P.xz - vec2(-1., -4.)) / vec2(32., 20.5));
    float ri = pow(pow(u.x, 2.3) + pow(u.y, 2.3), .4347826);
    float ruido = vn(P.xz * .9 + vec2(t * .5, -t * .35));
    float praia = 1. - smoothstep(1.06, 1.17 + .03 * sin(t * 1.4 + P.x * .5 + P.z * .4), ri);
    cor = mix(cor, vec3(.45, .85, .95), praia * .35);
    cor = mix(cor, vec3(.9, .97, 1.), praia * smoothstep(.45, .75, ruido));
    gl_FragColor = vec4(cor, 1. - smoothstep(75., 138., dist));
}
"""
    }
}
