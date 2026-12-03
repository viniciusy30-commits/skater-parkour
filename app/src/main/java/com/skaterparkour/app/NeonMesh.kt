package com.skaterparkour.app

import android.content.res.AssetManager
import android.opengl.GLES30.*
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Cenário do mapa NEON ROOFTOP DISTRICT: malha única (já reduzida) dividida em blocos, com a cor de cada vértice
 * tirada da arte de referência. É só desenho: a colisão vem das caixas do [LLevel] (assets/g/neon_city.json).
 *
 * Formato do arquivo (little-endian): "NMSH", versão, nº de blocos; para cada bloco: min xyz, max xyz (6 floats),
 * nº de vértices, nº de índices, vértices (x, y, z float + r, g, b, a bytes = 16 bytes) e índices (int32).
 */
class NeonMesh(am: AssetManager, path: String) {
    private class Tile(val vao: Int, val vbo: Int, val ebo: Int, val n: Int, val cx: Float, val cy: Float, val cz: Float, val r: Float)

    private val tiles = ArrayList<Tile>()
    private val prog = Gl.Prog(VS, FS)
    private val pl = FloatArray(24)

    init {
        val bin = Bin(am.readAll(path))
        bin.magic("NMSH")
        bin.i()                       // versão
        val nt = bin.i()
        for (t in 0 until nt) {
            val b = bin.floats(6)
            val nv = bin.i(); val ni = bin.i()
            val vb = bin.bytes(nv * 16)
            val ib = bin.ints(ni)
            val vao = IntArray(1); glGenVertexArrays(1, vao, 0); glBindVertexArray(vao[0])
            val vbuf = ByteBuffer.allocateDirect(vb.size).order(ByteOrder.nativeOrder()); vbuf.put(vb); vbuf.position(0)
            val vbo = Gl.buffer(GL_ARRAY_BUFFER, vbuf, vb.size)
            glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, false, 16, 0)
            glEnableVertexAttribArray(1); glVertexAttribPointer(1, 4, GL_UNSIGNED_BYTE, true, 16, 12)
            val ibuf = ByteBuffer.allocateDirect(ni * 4).order(ByteOrder.nativeOrder())
            ibuf.asIntBuffer().put(ib); ibuf.position(0)
            val ebo = Gl.buffer(GL_ELEMENT_ARRAY_BUFFER, ibuf, ni * 4)
            glBindVertexArray(0)
            val cx = (b[0] + b[3]) / 2f; val cy = (b[1] + b[4]) / 2f; val cz = (b[2] + b[5]) / 2f
            val dx = b[3] - b[0]; val dy = b[4] - b[1]; val dz = b[5] - b[2]
            tiles.add(Tile(vao[0], vbo, ebo, ni, cx, cy, cz, Math.sqrt((dx * dx + dy * dy + dz * dz).toDouble()).toFloat() / 2f))
        }
    }

    /** planos do campo de visão (Gribb-Hartmann), com a matriz em ordem de colunas do OpenGL */
    private fun planes(m: FloatArray) {
        var k = 0
        for (i in 0 until 3) for (s in 0..1) {
            val sg = if (s == 0) 1f else -1f
            var a = m[3] + sg * m[i]; var b = m[7] + sg * m[4 + i]; var c = m[11] + sg * m[8 + i]; var d = m[15] + sg * m[12 + i]
            val l = Math.sqrt((a * a + b * b + c * c).toDouble()).toFloat().coerceAtLeast(1e-6f)
            a /= l; b /= l; c /= l; d /= l
            pl[k++] = a; pl[k++] = b; pl[k++] = c; pl[k++] = d
        }
    }

    private fun visible(t: Tile): Boolean {
        for (p in 0 until 6) {
            val o = p * 4
            if (pl[o] * t.cx + pl[o + 1] * t.cy + pl[o + 2] * t.cz + pl[o + 3] < -t.r) return false
        }
        return true
    }

    fun draw(vp: FloatArray, ex: Float, ey: Float, ez: Float, beat: Float) {
        planes(vp)
        glUseProgram(prog.id)
        glUniformMatrix4fv(prog.u("uVP"), 1, false, vp, 0)
        glUniform3f(prog.u("uEye"), ex, ey, ez)
        glUniform1f(prog.u("uBeat"), beat)
        for (t in tiles) {
            if (!visible(t)) continue
            glBindVertexArray(t.vao)
            glDrawElements(GL_TRIANGLES, t.n, GL_UNSIGNED_INT, 0)
        }
        glBindVertexArray(0)
    }

    fun release() {
        for (t in tiles) {
            glDeleteVertexArrays(1, intArrayOf(t.vao), 0)
            glDeleteBuffers(2, intArrayOf(t.vbo, t.ebo), 0)
        }
        tiles.clear()
    }

    companion object {
        const val VS = """layout(location=0)in vec3 P;layout(location=1)in vec4 C;uniform mat4 uVP;out vec3 w,c;
void main(){w=P;c=C.rgb;gl_Position=uVP*vec4(P,1.);}"""
        const val FS = """in vec3 w,c;uniform vec3 uEye;uniform float uBeat;out vec4 o;
float h(vec3 p){p=fract(p*.3183099+.1)*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
void main(){
 vec3 nn=normalize(cross(dFdx(w),dFdy(w)));
 vec3 v=uEye-w;float dist=length(v);v/=dist;
 if(dot(nn,v)<0.)nn=-nn;
 vec3 l=normalize(vec3(.35,.72,-.6));
 float sun=max(dot(nn,l),0.);
 float mx=max(c.r,max(c.g,c.b)),mn=min(c.r,min(c.g,c.b));
 float sat=(mx-mn)/max(mx,.001);
 float glow=smoothstep(.45,.85,mx)*smoothstep(.3,.65,sat);
 vec3 base=c*(1.+.22*(h(floor(w*4.))-.5));
 vec3 col=base*(.72+.5*sun+.1*max(nn.y,0.));
 col=mix(col,c*1.3,glow);
 col*=1.+.12*uBeat*glow;
 float fog=smoothstep(45.,105.,dist);
 col=mix(col,vec3(.02,.025,.05),fog*.8);
 o=vec4(col,1.);}"""
    }
}
