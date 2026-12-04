package com.skaterparkour.app

import android.content.res.AssetManager
import android.graphics.BitmapFactory
import android.opengl.GLES30.*
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Cenário feito por código (pista de dança, palco, piscina, torres, pontes, prédios ao fundo).
 * Arquivo "DMSH" v2 (little-endian): versão, nº de lotes; por lote: nome da textura (str; começa com "+" = soma luz, p.ex. feixes e água),
 * brilho (float), nº de vértices, nº de índices, vértices (x y z, nx ny nz, u v, r g b da luz já calculada = 11 floats) e índices (int32).
 * As texturas ficam em assets/g/t_<nome>.png. É só desenho: a colisão vem das caixas do nível.
 */
class DiscoMesh(am: AssetManager, path: String) {
    private class Batch(val vao: Int, val vbo: Int, val ebo: Int, val tex: Int, val n: Int, val glow: Float, val add: Boolean, val anim: Int)

    private val batches = ArrayList<Batch>()
    private val prog = Gl.Prog(VS, FS)
    private val t0 = System.nanoTime()

    init {
        val bin = Bin(am.readAll(path))
        bin.magic("DMSH")
        bin.i()
        val nb = bin.i()
        for (k in 0 until nb) {
            var name = bin.str()
            val add = name.startsWith("+")
            if (add) name = name.substring(1)
            val glow = bin.f()
            val nv = bin.i(); val ni = bin.i()
            val vf = bin.floats(nv * 11)
            val ib = bin.ints(ni)
            val vao = IntArray(1); glGenVertexArrays(1, vao, 0); glBindVertexArray(vao[0])
            val vbo = Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(vf), vf.size * 4)
            glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, false, 44, 0)
            glEnableVertexAttribArray(1); glVertexAttribPointer(1, 3, GL_FLOAT, false, 44, 12)
            glEnableVertexAttribArray(2); glVertexAttribPointer(2, 2, GL_FLOAT, false, 44, 24)
            glEnableVertexAttribArray(3); glVertexAttribPointer(3, 3, GL_FLOAT, false, 44, 32)
            val ibuf = ByteBuffer.allocateDirect(ni * 4).order(ByteOrder.nativeOrder())
            ibuf.asIntBuffer().put(ib); ibuf.position(0)
            val ebo = Gl.buffer(GL_ELEMENT_ARRAY_BUFFER, ibuf, ni * 4)
            glBindVertexArray(0)
            val anim = when {
                add && name.startsWith("beam") -> 6      // feixe do moving head (gira em torno do pivô)
                name.startsWith("mh") -> 5               // cabeça/lente do moving head
                name == "led_floor" -> 1                 // pista de dança animada (desenhada no shader)
                name == "rstage" -> 7                    // piso do palco com juntas pulsantes
                name.startsWith("screen") || name.startsWith("holo") -> 3
                else -> 0
            }
            batches.add(Batch(vao[0], vbo, ebo, loadTex(am, "g/t_$name.png"), ni, glow, add, anim))
        }
    }

    private fun loadTex(am: AssetManager, path: String): Int {
        val t = IntArray(1); glGenTextures(1, t, 0)
        glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, t[0])
        val bmp = am.open(path).use { BitmapFactory.decodeStream(it) }
        GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0)
        bmp.recycle()
        glGenerateMipmap(GL_TEXTURE_2D)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        return t[0]
    }

    fun draw(vp: FloatArray, ex: Float, ey: Float, ez: Float, beat: Float) {
        glUseProgram(prog.id)
        glUniformMatrix4fv(prog.u("uVP"), 1, false, vp, 0)
        glUniform3f(prog.u("uEye"), ex, ey, ez)
        glUniform1f(prog.u("uBeat"), beat)
        glUniform1f(prog.u("uTime"), ((System.nanoTime() - t0) / 1e9).toFloat() % 600f)
        glUniform1i(prog.u("uTex"), 0)
        glActiveTexture(GL_TEXTURE0)
        var blend = false
        for (b in batches) {
            if (b.add && !blend) { glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); glDepthMask(false); blend = true }
            glBindTexture(GL_TEXTURE_2D, b.tex)
            glUniform1f(prog.u("uGlow"), b.glow)
            glUniform1f(prog.u("uAdd"), if (b.add) 1f else 0f)
            glUniform1i(prog.u("uAnim"), b.anim)
            glBindVertexArray(b.vao)
            glDrawElements(GL_TRIANGLES, b.n, GL_UNSIGNED_INT, 0)
        }
        if (blend) { glDisable(GL_BLEND); glDepthMask(true) }
        glBindVertexArray(0)
    }

    fun release() {
        for (b in batches) {
            glDeleteVertexArrays(1, intArrayOf(b.vao), 0)
            glDeleteBuffers(2, intArrayOf(b.vbo, b.ebo), 0)
            glDeleteTextures(1, intArrayOf(b.tex), 0)
        }
        batches.clear()
    }

    companion object {
        const val VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec2 T;layout(location=3)in vec3 K;uniform mat4 uVP;uniform float uTime;uniform int uAnim;out vec3 w,n,k;out vec2 t;
vec3 mh(vec3 r,float pan,float tilt){float cp=cos(pan),sp=sin(pan),ct=cos(tilt),st=sin(tilt);
 r=vec3(cp*r.x+sp*r.z,r.y,-sp*r.x+cp*r.z);return vec3(r.x,ct*r.y-st*r.z,st*r.y+ct*r.z);}
void main(){vec3 p=P;vec3 nn=N;vec3 kk=K;
 if(uAnim==5||uAnim==6){
  float ph=K.x*.61+K.z*.37;
  float pan=sin(uTime*(.55+.25*fract(ph*.37))+ph)*.60;
  float tilt=sin(uTime*(.80+.2*fract(ph*.53))+ph*1.7)*.32;
  p=K+mh(P-K,pan,tilt);nn=mh(N,pan,tilt);kk=vec3(.60);
 }
 w=p;n=nn;t=T;k=kk;gl_Position=uVP*vec4(p,1.);}"""
        const val FS = """in vec3 w,n,k;in vec2 t;uniform sampler2D uTex;uniform vec3 uEye;uniform float uBeat,uGlow,uAdd,uTime;uniform int uAnim;out vec4 o;
float hash21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
vec3 pal3(float x){x=fract(x)*4.;vec3 a=vec3(1.,.10,.75),b=vec3(.50,.18,1.),c=vec3(.08,.90,1.),d=vec3(.20,.45,1.);
 return x<1.?mix(a,b,x):(x<2.?mix(b,c,x-1.):(x<3.?mix(c,d,x-2.):mix(d,a,x-3.)));}
void main(){
 vec3 c=texture(uTex,t).rgb;
 float dist=length(uEye-w);
 float fog=smoothstep(90.,300.,dist)*.7;
 vec3 fc=vec3(.14,.09,.28);
 if(uAdd>.5){
  float pu=.30+.30*(.5+.5*sin(uTime*1.7+w.x*.4+w.z*.3));
  vec3 tint=vec3(.8+.2*sin(uTime*.9+w.x*.2),.8+.2*sin(uTime*1.1+1.),.8+.2*sin(uTime*.7+2.));
  float boost=(uAnim==6)?1.6:1.;
  o=vec4(c*tint*pu*boost*(.8+.3*uBeat)*(1.-fog),1.);return;}
 if(uAnim==1){
  // pista de dança: placas de LED de 1 m, ondas e padrões que se alternam, juntas escuras e aro brilhante
  vec2 g=vec2(t.x*24.,t.y*22.);
  vec2 id=floor(g);vec2 f=fract(g);
  vec2 cI=id+.5-vec2(12.,11.);
  float ring=max(abs(cI.x),abs(cI.y));
  float rad=length(cI);
  float h=hash21(id);
  float tm=uTime;
  float w1=.5+.5*sin(ring*.85-tm*2.4);
  float w2=.5+.5*sin(rad*.9-tm*1.9+sin(atan(cI.y,cI.x)*3.+tm*.6)*1.2);
  float w3=(.5+.5*sin((cI.x+cI.y)*.55+tm*1.7))*(.5+.5*sin((cI.x-cI.y)*.45-tm*1.3));
  float mA=.5+.5*sin(tm*.35);float mB=.5+.5*sin(tm*.23+2.);
  float pat=mix(mix(w1,w2,mA),w3,mB*.7);
  float blink=smoothstep(.93,.995,.5+.5*sin(tm*2.3+h*40.));
  float hue=ring*.06-tm*.16+pat*.40+h*.03;
  vec3 base=pal3(hue);
  float inten=.14+.95*pat*sqrt(pat)+.40*blink+.10*uBeat;
  vec2 d=abs(f-.5)*2.;
  float edge=max(d.x,d.y);
  float inner=1.-smoothstep(.45,.95,edge);
  float seam=smoothstep(.90,.97,edge);
  float lip=smoothstep(.70,.88,edge)*(1.-seam);
  vec3 col=base*inten*(.40+.60*inner)+base*lip*(.30+.70*pat);
  col+=vec3(1.)*inner*inner*blink*.22;
  col=mix(col,vec3(.008,.008,.025),seam*.94);
  float cen=1.-smoothstep(1.5,2.6,ring);
  col+=cen*pal3(tm*.2+h*.3)*(.25+.35*sin(tm*3.+h*6.))*(1.-seam);
  float ro=(1.-smoothstep(0.,.5,abs(ring-8.)))*(1.-seam);
  col+=ro*vec3(.9,.95,1.)*.35*(.5+.5*sin(tm*2.+rad*.5));
  vec3 vd=normalize(uEye-w);
  float fr=pow(1.-clamp(vd.y,0.,1.),3.);
  col+=vec3(.55,.40,.95)*fr*.25;
  col+=vec3(.25,.35,.45)*pow(max(0.,sin(w.x*.30+w.z*.20-tm*.8)),24.)*.35;
  col*=1.+.30*uBeat;
  o=vec4(mix(col,fc,fog*.6),1.);return;}
 if(uAnim==7){
  float seam=smoothstep(.20,.55,c.g-c.r);
  float wv=.5+.5*sin(w.z*.45-uTime*2.2);
  float wv2=.5+.5*sin(w.x*.35+uTime*1.4);
  vec3 sc=mix(vec3(.05,.85,1.),vec3(1.,.15,.8),wv2);
  c=mix(c,sc*(.30+.95*wv+.25*uBeat),seam);
 }
 vec3 nn=normalize(n);
 vec3 l=normalize(vec3(.35,.72,-.6));
 float sun=max(dot(nn,l),0.);
 float mx=max(c.r,max(c.g,c.b)),mn=min(c.r,min(c.g,c.b));
 float sat=(mx-mn)/max(mx,.001);
 float gl=smoothstep(.5,.85,mx)*smoothstep(.25,.6,sat)*uGlow;
 vec3 lit=c*(k*1.15+.18*sun);
 vec3 col=mix(lit,c*1.2,gl);
 if(uAnim==3) col*=.85+.25*sin(uTime*2.2+t.y*9.+w.x*.3);
 if(uAnim==5){float lens=step(.5,uGlow);col=mix(col,c*1.6*(.8+.4*sin(uTime*6.)),lens);}
 col*=1.+.15*uBeat*gl;
 col=mix(col,fc,fog);
 o=vec4(col,1.);}"""
    }
}
