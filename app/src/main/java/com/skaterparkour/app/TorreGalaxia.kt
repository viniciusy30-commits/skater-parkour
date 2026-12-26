package com.skaterparkour.app

import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import kotlin.math.*

/** Porta da torre do observatório: as folhas abrem e por dentro há uma galáxia. Estado de uma partida. */
class TorreGalaxia {
    private val t = (-12.0 * PI / 180.0).toFloat()       // E0 de tools/casa/praca.py
    private val nx = cos(t); private val nz = sin(t)
    private val rf = 3.4f * 0.92388f
    private val base = 18.32f

    @Volatile var perto = false
    @Volatile var dentro = false
    @Volatile var abrindo = false
    @Volatile var yaw = 0f
    @Volatile var pitch = 0.3f
    var abre = 0f; private set
    var tempo = 0f; private set
    var clarao = 0f; private set

    fun detectar(x: Float, y: Float, z: Float) =
        y > 17.5f && y < 19.8f && hypot(x - (44f + nx * (rf + 0.8f)), z - (17f + nz * (rf + 0.8f))) < 2.0f

    fun entrar() { if (perto && !dentro) abrindo = true }
    fun sair() { dentro = false; abrindo = false }

    fun tick(dt: Float) {
        abre = if (abrindo || dentro) min(1f, abre + dt / 1.2f) else max(0f, abre - dt / 0.9f)
        if (abrindo && abre >= 1f) { abrindo = false; dentro = true; tempo = 0f; clarao = 1f; yaw = atan2(nz, nx); pitch = 0.3f }
        if (dentro) { tempo += dt; clarao = max(0f, clarao - dt / 0.8f); yaw += dt * 0.05f }
    }

    fun arrastar(dx: Float, dy: Float) { yaw += dx; pitch = (pitch + dy).coerceIn(-0.5f, 1.2f) }

    /** câmera em órbita do personagem, que fica "flutuando" no meio das estrelas */
    fun camera(cam: FloatArray, x: Float, y: Float, z: Float) {
        val d = 4.6f; val alvoY = y + 1.0f
        cam[0] = x + cos(yaw) * cos(pitch) * d; cam[1] = alvoY + sin(pitch) * d; cam[2] = z + sin(yaw) * cos(pitch) * d
        cam[3] = x; cam[4] = alvoY; cam[5] = z
    }

    /** as duas folhas de madeira, abrindo para fora */
    fun folhas(m: Malha) {
        val lx = -nz; val lz = nx
        val a = abre * abre * (3f - 2f * abre) * 1.75f
        for (s in floatArrayOf(-1f, 1f)) {
            val hx = 44f + nx * (rf + 0.16f) + lx * s * 0.68f
            val hz = 17f + nz * (rf + 0.16f) + lz * s * 0.68f
            val ux = -s * lx * cos(a) + nx * sin(a); val uz = -s * lz * cos(a) + nz * sin(a)
            val fx = -uz; val fz = ux
            fun q(u0: Float, h0: Float, u1: Float, h1: Float, h2: Float, c: Int, d: Float, e: Float = 0f) {
                m.quad(floatArrayOf(
                    hx + ux * u0 + fx * d, base + h0, hz + uz * u0 + fz * d,
                    hx + ux * u1 + fx * d, base + h0, hz + uz * u1 + fz * d,
                    hx + ux * u1 + fx * d, base + h2, hz + uz * u1 + fz * d,
                    hx + ux * u0 + fx * d, base + h1, hz + uz * u0 + fz * d), c, e)
            }
            fun topo(u: Float) = 2.0f + 1.15f * sin((u / 0.68f * 0.5f).coerceIn(0f, 0.5f) * PI.toFloat()).pow(0.8f)
            for (i in 0 until 4) {
                val u0 = i * 0.17f; val u1 = u0 + 0.17f
                val c = if (i % 2 == 0) 0x7A5232 else 0x6A452C
                for (d in floatArrayOf(-0.03f, 0.03f)) q(u0, 0f, u1, topo(u0), topo(u1), c, d)
            }
            for (d in floatArrayOf(-0.045f, 0.045f)) {
                q(0.02f, 0.42f, 0.66f, 0.49f, 0.49f, 0xC79A48, d)
                q(0.02f, 1.52f, 0.66f, 1.59f, 1.59f, 0xC79A48, d)
                q(0.52f, 0.98f, 0.62f, 1.10f, 1.10f, 0xE6C06A, d)
            }
        }
    }
}

/** céu de galáxia em tela cheia: disco espiral abaixo do personagem, nebulosas e estrelas */
class GalaxiaGfx {
    private var prog = 0
    private val tri: FloatBuffer = ByteBuffer.allocateDirect(24).order(ByteOrder.nativeOrder()).asFloatBuffer()
        .apply { put(floatArrayOf(-1f, -1f, 3f, -1f, -1f, 3f)); position(0) }

    private fun compilar(tipo: Int, src: String): Int {
        val s = glCreateShader(tipo); glShaderSource(s, src); glCompileShader(s)
        val ok = IntArray(1); glGetShaderiv(s, GL_COMPILE_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException("galaxia: " + glGetShaderInfoLog(s))
        return s
    }

    private fun criar() {
        val vs = "attribute vec2 p;uniform mat4 inv;varying vec4 a,b;" +
            "void main(){gl_Position=vec4(p,0.0,1.0);a=inv*vec4(p,-1.0,1.0);b=inv*vec4(p,1.0,1.0);}"
        val fs = """
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec4 a,b; uniform float t,claro,chao; uniform vec2 centro;
float h(vec3 p){p=fract(p*0.3183099+0.1);p*=17.0;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.0-2.0*f);
 return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float v=0.0,k=0.5;for(int i=0;i<4;i++){v+=k*n(p);p*=2.03;k*=0.5;}return v;}
vec3 estrelas(vec3 d,float esc,float raro){vec3 p=d*esc,i=floor(p);float r=h(i);
 if(r<raro)return vec3(0.0);
 vec3 o=vec3(h(i+1.7),h(i+5.3),h(i+9.1))*0.5+0.25;
 float s=(1.0-smoothstep(0.0,0.2,length(fract(p)-o)))*(0.7+0.3*sin(t*2.0+r*90.0));
 return mix(vec3(0.6,0.75,1.0),vec3(1.0,0.85,0.65),h(i+3.3))*s;}
void main(){
 vec3 o=a.xyz/a.w, d=normalize(b.xyz/b.w-o);
 vec3 c=vec3(0.015,0.01,0.05);
 float n1=fbm(d*2.2+vec3(0.0,t*0.01,0.0)), n2=fbm(d*3.1+7.0);
 c+=vec3(0.35,0.08,0.5)*pow(n1,3.0)*1.5+vec3(0.03,0.3,0.45)*pow(n2,4.0)*2.0;
 c+=estrelas(d,45.0,0.90)+estrelas(d,110.0,0.93)*0.7+estrelas(d,18.0,0.96)*1.3;
 if(d.y<-0.02){
  float s=(chao-o.y)/d.y; vec2 q=(o+d*s).xz-centro; float r=length(q)/9.0, ang=atan(q.y,q.x);
  float braco=0.5+0.5*cos(ang*3.0-log(r+0.05)*7.0+t*0.35);
  float po=fbm(vec3(q*0.55,t*0.03));
  float disco=exp(-r*r*1.3)*smoothstep(0.02,0.12,-d.y);
  vec3 cor=mix(vec3(1.0,0.55,0.85),vec3(0.3,0.55,1.0),clamp(r,0.0,1.0));
  c+=cor*pow(braco,3.0)*disco*(0.35+1.3*po*po);
  c+=vec3(1.0,0.85,0.6)*exp(-r*r*22.0)*0.9*smoothstep(0.02,0.12,-d.y);
  vec3 g=vec3(floor(q*7.0),1.0);
  c+=vec3(0.9,0.95,1.0)*step(0.965,h(g))*(1.0-smoothstep(0.05,0.35,length(fract(q*7.0)-0.5)))*disco*(0.3+braco);
 }
 c=mix(c,vec3(1.0,0.96,1.0),claro*claro);
 gl_FragColor=vec4(c,1.0);
}
"""
        prog = glCreateProgram()
        glAttachShader(prog, compilar(GL_VERTEX_SHADER, vs)); glAttachShader(prog, compilar(GL_FRAGMENT_SHADER, fs))
        glLinkProgram(prog)
        val ok = IntArray(1); glGetProgramiv(prog, GL_LINK_STATUS, ok, 0)
        if (ok[0] == 0) throw RuntimeException("galaxia: " + glGetProgramInfoLog(prog))
    }

    fun desenhar(invVP: FloatArray, tempo: Float, clarao: Float, chaoY: Float, cx: Float, cz: Float) {
        if (prog == 0) criar()
        glUseProgram(prog); glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, 0)
        glDisable(GL_DEPTH_TEST); glDepthMask(false)
        glUniformMatrix4fv(glGetUniformLocation(prog, "inv"), 1, false, invVP, 0)
        glUniform1f(glGetUniformLocation(prog, "t"), tempo)
        glUniform1f(glGetUniformLocation(prog, "claro"), clarao)
        glUniform1f(glGetUniformLocation(prog, "chao"), chaoY)
        glUniform2f(glGetUniformLocation(prog, "centro"), cx, cz)
        val p = glGetAttribLocation(prog, "p")
        glEnableVertexAttribArray(p); glVertexAttribPointer(p, 2, GL_FLOAT, false, 8, tri)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glDisableVertexAttribArray(p)
        glDepthMask(true); glEnable(GL_DEPTH_TEST)
    }
}
