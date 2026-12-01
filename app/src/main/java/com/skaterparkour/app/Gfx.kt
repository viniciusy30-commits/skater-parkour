package com.skaterparkour.app

import android.graphics.BitmapFactory
import android.opengl.GLES30.*
import android.opengl.GLUtils
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer

object Gl {
    fun fb(a: FloatArray): FloatBuffer = ByteBuffer.allocateDirect(a.size * 4).order(ByteOrder.nativeOrder()).asFloatBuffer().also { it.put(a); it.position(0) }

    class Prog(vs: String, fs: String) {
        val id: Int
        private val loc = HashMap<String, Int>()
        init {
            id = glCreateProgram()
            for ((t, s) in listOf(GL_VERTEX_SHADER to vs, GL_FRAGMENT_SHADER to fs)) {
                val h = glCreateShader(t)
                glShaderSource(h, "#version 300 es\nprecision highp float;\nprecision highp int;\n$s")
                glCompileShader(h)
                val ok = IntArray(1); glGetShaderiv(h, GL_COMPILE_STATUS, ok, 0)
                if (ok[0] == 0) throw RuntimeException("shader: " + glGetShaderInfoLog(h))
                glAttachShader(id, h)
            }
            glLinkProgram(id)
            val ok = IntArray(1); glGetProgramiv(id, GL_LINK_STATUS, ok, 0)
            if (ok[0] == 0) throw RuntimeException("link: " + glGetProgramInfoLog(id))
        }
        fun u(n: String): Int = loc.getOrPut(n) { glGetUniformLocation(id, n) }
    }

    fun buffer(target: Int, data: java.nio.Buffer, bytes: Int, usage: Int = GL_STATIC_DRAW): Int {
        val b = IntArray(1); glGenBuffers(1, b, 0); glBindBuffer(target, b[0]); glBufferData(target, bytes, data, usage); return b[0]
    }
}

/** Malha com skin enviada à GPU. */
class GpuModel(md: ModelData) {
    class P(val vao: Int, val count: Int, val tex: Int)
    val prims = ArrayList<P>()
    val jointTex: Int
    val nJ = md.joints.size
    private val jbuf: FloatBuffer = ByteBuffer.allocateDirect(nJ * 16 * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()

    init {
        val texIds = md.textures.map { bytes ->
            val bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inPremultiplied = false })
            val t = IntArray(1); glGenTextures(1, t, 0); glBindTexture(GL_TEXTURE_2D, t[0])
            GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
            glGenerateMipmap(GL_TEXTURE_2D)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            t[0]
        }
        for (p in md.prims) {
            val v = IntArray(1); glGenVertexArrays(1, v, 0); glBindVertexArray(v[0])
            fun attr(loc: Int, a: FloatArray, n: Int) {
                Gl.buffer(GL_ARRAY_BUFFER, Gl.fb(a), a.size * 4); glEnableVertexAttribArray(loc); glVertexAttribPointer(loc, n, GL_FLOAT, false, 0, 0)
            }
            attr(0, p.pos, 3); attr(1, p.nrm, 3); attr(2, p.uv, 2)
            val sb = ByteBuffer.allocateDirect(p.jnt.size * 2).order(ByteOrder.nativeOrder()); sb.asShortBuffer().put(p.jnt); sb.position(0)
            Gl.buffer(GL_ARRAY_BUFFER, sb, p.jnt.size * 2); glEnableVertexAttribArray(3); glVertexAttribPointer(3, 4, GL_UNSIGNED_SHORT, false, 0, 0)
            attr(4, p.wts, 4)
            val ib = ByteBuffer.allocateDirect(p.idx.size * 4).order(ByteOrder.nativeOrder()); ib.asIntBuffer().put(p.idx); ib.position(0)
            Gl.buffer(GL_ELEMENT_ARRAY_BUFFER, ib, p.idx.size * 4)
            glBindVertexArray(0)
            prims.add(P(v[0], p.idx.size, texIds.getOrElse(p.tex) { 0 }))
        }
        val t = IntArray(1); glGenTextures(1, t, 0); jointTex = t[0]
        glBindTexture(GL_TEXTURE_2D, jointTex)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA32F, nJ * 4, 1, 0, GL_RGBA, GL_FLOAT, null)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    }

    fun uploadJoints(m: FloatArray) {
        jbuf.position(0); jbuf.put(m, 0, nJ * 16); jbuf.position(0)
        glBindTexture(GL_TEXTURE_2D, jointTex)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, nJ * 4, 1, GL_RGBA, GL_FLOAT, jbuf)
    }
}

object Shaders {
    const val SKIN_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec2 T;layout(location=3)in vec4 J;layout(location=4)in vec4 W;
uniform sampler2D uJ;uniform mat4 uVP,uM;out vec3 vN,vW;out vec2 vT;
mat4 j(float f){int i=int(f+.5)*4;return mat4(texelFetch(uJ,ivec2(i,0),0),texelFetch(uJ,ivec2(i+1,0),0),texelFetch(uJ,ivec2(i+2,0),0),texelFetch(uJ,ivec2(i+3,0),0));}
void main(){mat4 s=j(J.x)*W.x+j(J.y)*W.y+j(J.z)*W.z+j(J.w)*W.w;vec4 w=uM*s*vec4(P,1.);vW=w.xyz;vN=mat3(uM)*mat3(s)*N;vT=T;gl_Position=uVP*w;}"""
    const val SKIN_FS = """in vec3 vN,vW;in vec2 vT;uniform sampler2D uT;uniform vec3 uEye,uGlow;uniform float uRobot,uFlash,uPower,uBeat;out vec4 o;
void main(){vec3 n=normalize(vN),v=normalize(uEye-vW);if(!gl_FrontFacing)n=-n;vec3 t=texture(uT,vT).rgb,a=pow(t,vec3(2.2));
 vec3 L=mix(vec3(.22,.17,.36),vec3(.62,.6,.82),n.y*.5+.5);L+=vec3(1.,.96,.92)*max(dot(n,normalize(vec3(.4,.8,.5))),0.)*.75;
 L+=vec3(.6,.65,.9)*max(dot(n,normalize(vec3(-.5,.3,-.7))),0.)*.45;vec3 c=a*L*(uRobot>.5?.82:1.7);
 float f=pow(1.-clamp(dot(n,v),0.,1.),2.6);vec3 rim=mix(vec3(1.,.16,.85),vec3(.1,.8,1.),smoothstep(-.5,.5,n.x));if(uRobot>.5)rim=uGlow;
 c+=rim*f*(uRobot>.5?.55:1.25)*(1.+uBeat*.4);
 if(uRobot>.5){float m=smoothstep(.12,.4,t.g-t.r)*smoothstep(.45,.75,t.b);c=mix(c,uGlow*(1.3+uBeat*.5)*uPower,m);c=mix(c,c*.25,1.-min(uPower,1.));c+=uGlow*f*max(uPower-1.,0.)*1.5;}
 c+=vec3(1.)*uFlash;o=vec4(pow(c/(1.+c*.18),vec3(1./2.2)),1.);}"""
    const val FLOOR_VS = """layout(location=0)in vec3 P;uniform mat4 uVP;out vec3 w;void main(){w=P;gl_Position=uVP*vec4(P,1.);}"""
    const val FLOOR_FS = """in vec3 w;uniform vec2 uA,uB,uRing;uniform vec2 uS[8];uniform int uN;uniform float uBeat,uBar,uWarn,uPk;uniform vec2 uC;out vec4 o;
float hs(vec2 q){return fract(sin(dot(q,vec2(12.9,78.2)))*43758.5);}
float ln(float x,float half_,float f){return 1.-smoothstep(half_,half_+f*1.5,abs(x));}
void street(){
 vec2 p=w.xz,fw=fwidth(p);float d=length(p-uC);
 vec2 id=floor(p/2.),q=p-id*2.-1.;float h=hs(id);
 vec3 c=vec3(.040,.034,.075)*(.82+.36*h);
 c*=1.-.55*max(ln(abs(q.x)-1.,.014,fw.x),ln(abs(q.y)-1.,.014,fw.y));
 c+=vec3(.035,.03,.07)*max(ln(abs(q.x)-.955,.006,fw.x),ln(abs(q.y)-.955,.006,fw.y));
 float fine=clamp(1.-max(fw.x,fw.y)*9.,0.,1.);
 float inner=step(max(abs(q.x),abs(q.y)),.72);
 if(h>.86)c*=1.-.45*inner*fine*step(.5,fract(q.y*6.));
 else if(h<.07){float e=max(abs(q.x),abs(q.y));c+=vec3(.06,.35,.5)*ln(e-.72,.008,max(fw.x,fw.y))*(.5+.5*uBeat);}
 c+=vec3(.09,.075,.16)*fine*step(length(abs(q)-.86),.028);
 float lx=mod(p.x+7.,14.)-7.,lz=mod(p.y+7.,18.)-9.;
 c+=vec3(.1,.8,1.)*(ln(lx,.022,fw.x)*.5+exp(-abs(lx)*3.5)*.055);
 c+=vec3(1.,.18,.75)*(ln(lz,.022,fw.y)*.42+exp(-abs(lz)*3.5)*.045);
 float dash=step(.55,fract(p.y*.25-uBar*.125));c+=vec3(.2,.9,1.)*ln(abs(lx)-.16,.008,fw.x)*dash*.25;
 float wet=hs(floor(p*.35))*.5+hs(floor(p*.35+.5))*.5;c+=vec3(.05,.02,.09)*smoothstep(.55,.95,wet);
 float sh=smoothstep(.62,.05,length(p-uA))*.75;c*=1.-sh;
 o=vec4(mix(c,vec3(.028,.018,.062),smoothstep(24.,62.,d)),1.);}
void main(){if(uPk>.5){street();return;}
 vec2 p=w.xz,g=abs(fract(p)-.5),fw=fwidth(p);float line=max(1.-smoothstep(0.,fw.x*1.8,.5-g.x),1.-smoothstep(0.,fw.y*1.8,.5-g.y));
 vec2 id=floor(p);float h=fract(sin(dot(id+floor(uBar),vec2(12.9,78.2)))*43758.5);
 vec3 tile=mix(vec3(1.,.15,.8),vec3(.15,.75,1.),step(.5,fract(h*7.)))*step(.82,h)*(.05+.2*uBeat);
 float d=length(p-uC),fade=1.-smoothstep(9.,20.,d);vec3 c=vec3(.025,.018,.055)+tile*fade+vec3(.85,.25,1.)*line*(.25+.4*uBeat)*fade;
 c+=vec3(.9,.2,1.)*exp(-abs(d-12.)*5.)*(.4+uBeat*.5)*(1.-uPk);
 float sh=smoothstep(.62,.05,length(p-uA))*.75;for(int i=0;i<8;i++){if(i>=uN)break;sh+=smoothstep(.62,.05,length(p-uS[i]))*.75;}c*=1.-min(sh,.8);
 c+=vec3(1.,.15,.25)*exp(-abs(length(p-uB)-(.45+uRing.x*.9))*22.)*uWarn;
 o=vec4(mix(vec3(.028,.018,.062),c,1.-smoothstep(16.,40.,d)),1.);}"""
    const val BOX_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;uniform mat4 uVP;uniform vec3 uMin,uSize,uRot;out vec3 l,n,s;
void main(){l=P*uSize;s=uSize;n=N;vec3 w=uMin+l;if(uRot.x!=0.){float c=cos(uRot.x),q=sin(uRot.x);vec2 r=w.yz-uRot.yz;w.yz=uRot.yz+vec2(r.x*c-r.y*q,r.x*q+r.y*c);}gl_Position=uVP*vec4(w,1.);}"""
    const val BOX_FS = """in vec3 l,n,s;uniform float uBeat;uniform int uStyle;out vec4 o;
void main(){vec3 d=min(l,s-l),a=abs(n);float e=a.x>.5?min(d.y,d.z):a.y>.5?min(d.x,d.z):min(d.x,d.y);
 float edge=1.-smoothstep(.025,.055,e);float top=step(.5,n.y);
 vec3 base=vec3(.07,.045,.14)*(.75+.5*top+.25*a.x);vec3 neon=mix(vec3(1.,.2,.85),vec3(.15,.8,1.),step(1.5,s.y));
 vec2 g=abs(fract((a.y>.5?l.xz:a.x>.5?l.zy:l.xy)*2.)-.5);float grid=(1.-smoothstep(.0,.04,.5-max(g.x,g.y)))*.12;
 float alpha=1.;
 if(uStyle==1){base=vec3(.55,.6,.75)*(.55+.3*top+.25*a.x);neon=vec3(.15,.8,1.);edge*=.35;grid=0.;}
 if(uStyle==2){base=vec3(.10,.09,.22)*(.8+.4*top);neon=vec3(.15,.8,1.);}
 if(uStyle==3){base=vec3(.13,.09,.22)*(.75+.4*top+.3*a.x);grid*=2.2;}
 if(uStyle==4){base=vec3(.55,.30,.12)*(.65+.3*top+.25*a.x);neon=vec3(1.,.75,.2);}
 if(uStyle==5){vec2 q=a.x>.5?l.zy:l.xy;base=vec3(.16,.62,.85)*.55;neon=vec3(.55,.95,1.);vec2 k=abs(fract(q*4.)-.5);grid=(1.-smoothstep(.0,.03,.5-max(k.x,k.y)))*.22;float scan=step(.5,fract(q.y*22.));float glint=smoothstep(.06,.0,abs(fract((q.x+q.y)*.55)-.5));base+=vec3(.25,.5,.6)*glint;alpha=.24+.05*scan+.2*glint+.3*grid+.6*edge;}
 if(uStyle==6){base=vec3(.78,.46,.16)*(.5+.5*top+.25*a.x);neon=vec3(1.,.78,.3);edge*=.45;grid=0.;}
 if(uStyle==7){base=vec3(.16,.62,.58)*(.5+.5*top+.25*a.x);neon=vec3(.4,1.,.85);edge*=.45;grid=0.;}
 if(uStyle==8){base=vec3(.2,.14,.34);grid=0.;alpha=.07+.4*edge;}
 o=vec4(base+neon*(edge*(.75+.35*uBeat)+grid),alpha);}"""
    const val WALL_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec3 C;uniform mat4 uVP;out vec3 n,c,w;
void main(){n=N;c=C;w=P;gl_Position=uVP*vec4(P,1.);}"""
    const val WALL_FS = """in vec3 n,c,w;uniform vec3 uEye;uniform float uBeat;out vec4 o;
float h(vec3 p){p=fract(p*.3183099+.1)*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
void main(){
 float fog=smoothstep(28.,95.,length(w-uEye));vec3 bg=vec3(.075,.035,.14);
 if(dot(n,n)<.25){o=vec4(mix(c*(.92+.2*uBeat),bg,fog*.6),1.);return;}
 vec3 nn=normalize(n),v=normalize(uEye-w),l=normalize(vec3(.35,.72,-.6));
 float sun=max(dot(nn,l),0.),side=max(dot(nn,normalize(vec3(-.8,.3,.5))),0.);
 vec3 light=vec3(.55,.5,.68)+vec3(.62,.62,.66)*sun+vec3(.34,.16,.46)*side+vec3(.1)*nn.y;
 float spec=pow(max(dot(nn,normalize(l+v)),0.),28.)*.28;
 float fine=clamp(1.3-length(fwidth(w))*35.,0.,1.);
 float grain=1.+fine*.09*(h(floor(w*38.))-.5);
 o=vec4(mix(c*light*grain+vec3(.5,.7,1.)*spec,bg,fog*.82),1.);}"""
    const val SKY_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec3 C;uniform mat4 uVP;uniform vec3 uOff;out vec3 c;void main(){c=C;gl_Position=uVP*vec4(P+uOff,1.);}"""
    const val SKY_FS = """in vec3 c;out vec4 o;void main(){o=vec4(c,1.);}"""
    const val BAR_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 C;uniform mat4 uVP;uniform float uT,uBeat;out vec4 col;
void main(){float h=.35+1.9*abs(sin(C.x*2.39+uT*1.7))*(.35+.65*abs(sin(C.x*.77-uT*.9)))*(.55+.45*uBeat);vec3 p=P;p.y*=h*1.6;
 col=vec4(mix(vec3(.9,.12,.75),vec3(.1,.7,1.),C.y),(1.-P.y)*.5+.06);gl_Position=uVP*vec4(p,1.);}"""
    const val BAR_FS = """in vec4 col;out vec4 o;void main(){o=vec4(col.rgb*col.a*.65,1.);}"""
    const val FX_VS = """layout(location=0)in vec3 P;layout(location=1)in vec4 C;layout(location=2)in float S;uniform mat4 uVP;uniform float uH;out vec4 col;
void main(){col=C;gl_Position=uVP*vec4(P,1.);gl_PointSize=clamp(S*uH/gl_Position.w,1.,220.);}"""
    const val FX_FS = """in vec4 col;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,0.,d);o=vec4(col.rgb*a*a*col.a,1.);}"""
}
