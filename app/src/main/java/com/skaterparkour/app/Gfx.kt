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
class GpuModel(val nJ: Int, texturas: List<ByteArray>, malhas: List<ModelData.Prim>) {
    constructor(md: ModelData) : this(md.joints.size, md.textures, md.prims)
    class P(val vao: Int, val count: Int, val tex: Int)
    val prims = ArrayList<P>()
    val jointTex: Int
    private val jbuf: FloatBuffer = ByteBuffer.allocateDirect(nJ * 16 * 4).order(ByteOrder.nativeOrder()).asFloatBuffer()

    init {
        val texIds = texturas.map { bytes ->
            val bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inPremultiplied = false })
            val t = IntArray(1); glGenTextures(1, t, 0); glBindTexture(GL_TEXTURE_2D, t[0])
            GLUtils.texImage2D(GL_TEXTURE_2D, 0, bmp, 0); bmp.recycle()
            glGenerateMipmap(GL_TEXTURE_2D)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            t[0]
        }
        for (p in malhas) {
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

    /** libera VAOs e texturas (usado ao trocar a skin do personagem) */
    fun release() {
        for (p in prims) glDeleteVertexArrays(1, intArrayOf(p.vao), 0)
        val ts = (prims.map { it.tex }.filter { it != 0 }.distinct() + jointTex).toIntArray()
        glDeleteTextures(ts.size, ts, 0)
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
    const val SKIN_FS = """in vec3 vN,vW;in vec2 vT;uniform sampler2D uT;uniform vec3 uEye,uGlow;uniform vec2 uHolo;uniform float uRobot,uFlash,uPower,uBeat,uHoloD;out vec4 o;
void main(){vec3 n=normalize(vN),v=normalize(uEye-vW);if(!gl_FrontFacing)n=-n;vec3 t=texture(uT,vT).rgb,a=pow(t,vec3(2.2));
 vec3 L=mix(vec3(.22,.17,.36),vec3(.62,.6,.82),n.y*.5+.5);L+=vec3(1.,.96,.92)*max(dot(n,normalize(vec3(.4,.8,.5))),0.)*.75;
 L+=vec3(.6,.65,.9)*max(dot(n,normalize(vec3(-.5,.3,-.7))),0.)*.45;vec3 c=a*L*(uRobot>.5?.82:1.7);
 float f=pow(1.-clamp(dot(n,v),0.,1.),2.6);vec3 rim=mix(vec3(1.,.16,.85),vec3(.1,.8,1.),smoothstep(-.5,.5,n.x));if(uRobot>.5)rim=uGlow;
 c+=rim*f*(uRobot>.5?.55:0.)*(1.+uBeat*.4);
 if(uRobot>.5){float m=smoothstep(.12,.4,t.g-t.r)*smoothstep(.45,.75,t.b);c=mix(c,uGlow*(1.3+uBeat*.5)*uPower,m);c=mix(c,c*.25,1.-min(uPower,1.));c+=uGlow*f*max(uPower-1.,0.)*1.5;}
 c+=vec3(1.)*uFlash;
 if(uHolo.x>-.5){float rel=(vW.y-uHolo.y)/2.1;float k=smoothstep(uHolo.x-.05,uHolo.x,rel);vec3 hc=vec3(.1,.85,1.)*(.2+f*2.2)*(.75+.25*sin(vW.y*60.));float er=clamp((rel-uHolo.x)*1.6+uHoloD,0.,1.);float sc=fract(vW.y*34.);if(k>.5&&(sc<.5+.5*er||er>.985))discard;hc*=.8+.5*step(.5,fract(vW.y*9.+uHoloD*3.));c=mix(c,hc,k);c+=vec3(.3,1.,1.)*exp(-abs(rel-uHolo.x)*45.)*2.4;}
 o=vec4(pow(c/(1.+c*.18),vec3(1./2.2)),1.);}"""
    const val FLOOR_VS = """layout(location=0)in vec3 P;uniform mat4 uVP;uniform vec2 uOff;uniform vec4 uHA[8];uniform vec4 uHB[8];uniform int uNH;out vec3 w;
void main(){vec3 q=vec3(P.x+uOff.x,0.,P.z+uOff.y);for(int i=0;i<8;i++){if(i>=uNH)break;float r=length((q.xz-uHA[i].xy)/uHA[i].zw);if(r<1.)q.y+=uHB[i].x*(.5+.5*cos(3.14159265*r));}w=q;gl_Position=uVP*vec4(q,1.);}"""
    const val FLOOR_FS = """in vec3 w;uniform vec2 uA,uB,uRing;uniform vec2 uS[8];uniform int uN;uniform float uBeat,uBar,uWarn,uPk;uniform vec2 uC;uniform vec3 uEye;uniform vec4 uRip[4];uniform vec4 uPool[12];uniform int uNP;uniform sampler2D uMask;uniform vec4 uMaskR;uniform float uMaskOn;out vec4 o;
float hs(vec2 q){vec3 k=fract(vec3(q.xyx)*.1031);k+=dot(k,k.yzx+33.33);return fract((k.x+k.y)*k.z);}
float ln(float x,float half_,float f){return 1.-smoothstep(half_,half_+f*1.5,abs(x));}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
void street(){
 vec2 p=w.xz;float d=length(p-uC);if(d>=60.){o=vec4(.15,.083,.062,1.);return;}vec2 fw=fwidth(p);float px=max(fw.x,fw.y);
 float fine=clamp(1.-px*14.,0.,1.);
 vec3 c=vec3(.098,.09,.083)*(.74+.34*vn(p*.45)+.18*vn(p*2.7));
 c*=1.+fine*.12*(hs(floor(p*34.))-.5);
 // placas de concreto
 vec2 q=mod(p,4.)-2.;float seam=max(ln(abs(q.x)-2.,.018,fw.x),ln(abs(q.y)-2.,.018,fw.y));c*=1.-.55*seam;
 float crack=ln(vn(p*1.3+vn(p*3.1))-.5,.006,px*1.2)*step(.66,vn(p*.27+7.));c*=1.-.45*crack;
 // pintura gasta: faixa amarela dupla, tracejado branco e zebrado nas travessias
 float lx=mod(p.x+7.,14.)-7.,lz=mod(p.y+7.,18.)-9.;float worn=.35+.65*smoothstep(.25,.7,vn(p*3.3));
 float yl=max(ln(abs(lx)-.11,.035,fw.x),0.);c=mix(c,vec3(.62,.46,.02),yl*worn);
 float cross_=step(abs(lz),.62)*step(abs(lx),2.4)*step(.3,abs(lx))*step(.5,fract(lx*1.7));c=mix(c,vec3(.36,.34,.3),cross_*worn*.8);
 float dash=ln(lz-1.4,.035,fw.y)*step(.45,fract(p.x*.4));c=mix(c,vec3(.4,.38,.33),dash*worn*.7);
 // poças refletindo o céu e os letreiros
 vec3 v=normalize(vec3(p.x,0.,p.y)-uEye),r=vec3(v.x,-v.y,v.z);
 float pud=smoothstep(.5,.62,vn(p*.21+3.)*.72+vn(p*.9)*.28);
 float fres=.08+.92*pow(1.-clamp(r.y,0.,1.),4.);
 vec3 sky=mix(vec3(.34,.15,.07),vec3(.02,.04,.062),smoothstep(.02,.4,r.y));
 float az=atan(r.z,r.x);vec2 k=vec2(az*14.+vn(p*7.)*.35,0.);float s=smoothstep(.66,.9,vn(k));
 vec3 sc=mix(vec3(1.,.72,.1),mix(vec3(.1,.85,1.),vec3(1.,.12,.14),step(.5,hs(vec2(floor(k.x*.5),3.)))),step(.45,hs(vec2(floor(k.x*.37),1.))));
 vec3 refl=sky*1.25+sc*s*(.46+.14*uBeat)*(1.-smoothstep(.25,.75,r.y));
 c=mix(c*(1.-.4*pud),refl,fres*(.16+.78*pud));
 float rp=0.;for(int i=0;i<4;i++){float a=uRip[i].z;if(a>=0.&&a<1.1){float dd=length(p-uRip[i].xy);float fd=(1.-a/1.1)*uRip[i].w;float r1=.1+a*.8;rp+=exp(-pow((dd-r1)*13.,2.))*fd+exp(-pow((dd-r1*.6)*17.,2.))*fd*.45;}}
 c+=vec3(.42,.62,.82)*rp*pud*.32;
 float sh=smoothstep(.62,.05,length(p-uA))*.75;c*=1.-sh;
 o=vec4(mix(c,vec3(.15,.083,.062),smoothstep(22.,60.,d)),1.);}
void main(){for(int i=0;i<12;i++){if(i>=uNP)break;if(w.x>uPool[i].x&&w.x<uPool[i].y&&w.z>uPool[i].z&&w.z<uPool[i].w)discard;}
 if(uMaskOn>.5){vec2 mq=(w.xz-uMaskR.xy)/uMaskR.zw;if(mq.x>0.&&mq.x<1.&&mq.y>0.&&mq.y<1.&&texture(uMask,mq).r>.5)discard;}
 if(uPk>.5){street();return;}
 vec2 p=w.xz;float d=length(p-uC);if(d>=40.){o=vec4(.028,.018,.062,1.);return;} // a mistura final já era exatamente o fundo além do fade
 vec2 g=abs(fract(p)-.5),fw=fwidth(p);float line=max(1.-smoothstep(0.,fw.x*1.8,.5-g.x),1.-smoothstep(0.,fw.y*1.8,.5-g.y));
 vec2 id=floor(p);float h=fract(sin(dot(id+floor(uBar),vec2(12.9,78.2)))*43758.5);
 vec3 tile=mix(vec3(1.,.15,.8),vec3(.15,.75,1.),step(.5,fract(h*7.)))*step(.82,h)*(.05+.2*uBeat);
 float fade=1.-smoothstep(9.,20.,d);vec3 c=vec3(.025,.018,.055)+tile*fade+vec3(.85,.25,1.)*line*(.25+.4*uBeat)*fade;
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
 if(uStyle==8){base=vec3(.24,.22,.18);neon=vec3(.95,.8,.1);grid=0.;alpha=.07+.4*edge;}
 if(uStyle==18||uStyle==19||uStyle==21){vec2 q=(l.xz/max(s.xz,vec2(.01))-.5)*2.;float rd=length(q);
  neon=uStyle==18?vec3(1.,.07,.1):uStyle==19?vec3(.1,1.,.62):vec3(.2,.85,1.);base=vec3(.022,.028,.052)*(.8+.5*top);
  float ring=exp(-pow((rd-.72)*11.,2.))+.6*exp(-pow((rd-.4)*14.,2.));float cr=exp(-pow(min(abs(q.x),abs(q.y))*16.,2.))*smoothstep(.72,.45,rd)*.55;
  float core=exp(-rd*rd*5.)*.85;edge=edge*.9+top*(ring+cr+core)*1.05;grid=0.;if(uStyle==21)alpha=.9;}
 if(uStyle==20){float v=1.-l.y/max(s.y,.01);base=vec3(0.);neon=vec3(.15,1.,.8);alpha=top>.5?0.:(.05+.2*v*v)+.35*edge*v;grid=0.;edge*=.6;}
 if(uStyle==22){base=vec3(.08,.55,.3)*(.7+.5*top);neon=vec3(.35,1.,.65);grid=0.;alpha=.34+.6*edge;}
 if(uStyle==23){base=vec3(.7,.14,.1)*(.7+.5*top);neon=vec3(1.,.4,.25);grid=0.;alpha=.34+.6*edge;}
 if(uStyle==24){base=vec3(.5,.42,.05)*(.5+.5*top);neon=vec3(1.,.85,.2);grid=0.;alpha=.1+.12*top+.85*edge;}
 o=vec4(base+neon*(edge*(.75+.35*uBeat)+grid),alpha);}"""
    const val WALL_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec3 C;uniform mat4 uVP;out vec3 n,c,w;
void main(){n=N;c=C;w=P;gl_Position=uVP*vec4(P,1.);}"""
    const val WALL_FS = """in vec3 n,c,w;uniform vec3 uEye;uniform float uBeat;out vec4 o;
float h(vec3 p){p=fract(p*.3183099+.1)*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
void main(){
 float fog=smoothstep(26.,92.,length(w-uEye));vec3 bg=vec3(.15,.083,.062);
 if(dot(n,n)<.25){o=vec4(mix(c*(.94+.14*uBeat),bg,fog*.62),1.);return;}
 vec3 nn=normalize(n),v=normalize(uEye-w),l=normalize(vec3(.35,.72,-.6));
 float sun=max(dot(nn,l),0.),side=max(dot(nn,normalize(vec3(-.8,.3,.5))),0.);
 vec3 light=vec3(.66,.68,.74)+vec3(.84,.68,.48)*sun+vec3(.08,.28,.33)*side+vec3(.12,.1,.08)*max(nn.y,0.);
 float spec=pow(max(dot(nn,normalize(l+v)),0.),22.);
 float fine=clamp(1.3-length(fwidth(w))*35.,0.,1.);
 // desgaste: manchas largas, escorridos nas faces em pé, sujeira rente ao chão e arranhões finos
 float up=abs(nn.y);float dist=length(w-uEye);float stain=.5,drip=0.,tint=0.,wetn=0.;
 if(dist<70.){stain=vn(w*1.35)*.65+vn(w*4.1)*.35;drip=smoothstep(.52,.86,vn(vec3(w.x*7.,w.y*.55,w.z*7.)))*(1.-up);tint=vn(w*2.3+9.);wetn=vn(w*.9+4.);}
 float grime=(1.-smoothstep(.0,.75,w.y))*(1.-up);
 vec3 base=c*(.78+.4*stain)*(1.-.3*drip)*(1.-.28*grime);
 base=mix(base,base*vec3(1.1,.8,.58),smoothstep(.62,.82,tint)*.55);
 base*=1.+fine*(.04*(h(floor(w*46.))-.5));
 float wet=smoothstep(.5,.75,wetn)*step(.5,nn.y);
 vec3 col=base*light*(1.-.22*wet)+vec3(1.,.82,.6)*spec*(.1+.4*wet)+vec3(.35,.17,.09)*wet*pow(1.-max(dot(nn,v),0.),3.);
 o=vec4(mix(col,bg,fog*.85),1.);}"""
    const val SKY_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec3 C;uniform mat4 uVP;uniform vec3 uOff;out vec3 c;void main(){c=C;gl_Position=uVP*vec4(P+uOff,1.);}"""
    const val SKY_FS = """in vec3 c;out vec4 o;void main(){o=vec4(c,1.);}"""
    const val BAR_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 C;uniform mat4 uVP;uniform float uT,uBeat;out vec4 col;
void main(){float h=.35+1.9*abs(sin(C.x*2.39+uT*1.7))*(.35+.65*abs(sin(C.x*.77-uT*.9)))*(.55+.45*uBeat);vec3 p=P;p.y*=h*1.6;
 col=vec4(mix(vec3(.9,.12,.75),vec3(.1,.7,1.),C.y),(1.-P.y)*.5+.06);gl_Position=uVP*vec4(p,1.);}"""
    const val BAR_FS = """in vec4 col;out vec4 o;void main(){o=vec4(col.rgb*col.a*.65,1.);}"""
    const val FX_VS = """layout(location=0)in vec3 P;layout(location=1)in vec4 C;layout(location=2)in float S;uniform mat4 uVP;uniform float uH;out vec4 col;
void main(){col=C;gl_Position=uVP*vec4(P,1.);gl_PointSize=clamp(S*uH/gl_Position.w,1.,220.);}"""
    const val FX_FS = """in vec4 col;out vec4 o;void main(){float d=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,0.,d);o=vec4(col.rgb*a*a*col.a,1.);}"""

    const val POOL_VS = """layout(location=0)in vec3 P;layout(location=1)in vec3 N;layout(location=2)in vec3 T;uniform mat4 uVP;out vec3 w,n,t;void main(){w=P;n=N;t=T;gl_Position=uVP*vec4(P,1.);}"""
    const val POOL_FS = """in vec3 w,n,t;uniform vec3 uEye;uniform vec4 uInfo;uniform vec2 uC;uniform float uWl,uT,uLane,uBeat,uGlass;out vec4 o;
float hs(vec2 q){vec3 k=fract(vec3(q.xyx)*.1031);k+=dot(k,k.yzx+33.33);return fract((k.x+k.y)*k.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
float caus(vec2 p,float tt){
 vec2 a=p*1.9+vec2(tt*.33,tt*.21),b=p*2.7-vec2(tt*.27,-tt*.31);
 float c1=abs(sin(a.x+sin(a.y*1.3+tt*.6)*1.5)),c2=abs(sin(b.y+sin(b.x*1.1-tt*.5)*1.6));
 return pow(max(1.-c1,0.),7.)*.7+pow(max(1.-c2,0.),7.)*.7+pow(max((1.-c1)*(1.-c2),0.),3.)*.5;}
void main(){
 float k=t.z;float dy=uWl-w.y;float uw=step(w.y,uWl+.001);
 if(uGlass>.5&&k<.5)discard;
 vec3 c;float lamp=0.;
 vec2 q=(k<.5?w.xz:t.xy)/(k>1.5&&k<2.5?.5:.3);
 vec2 fq=fwidth(q);vec2 g=fract(q);vec2 dd=min(g,1.-g);
 float grout=1.-smoothstep(0.,max(fq.x,fq.y)*1.2+.035,min(dd.x,dd.y));
 float tv=hs(floor(q)+k*7.);
 if(k<2.5){
  if(k>1.5){c=vec3(.5,.48,.46)*(.85+.25*tv);c=mix(c,vec3(.22,.21,.2),grout*.8);}
  else{
   c=mix(vec3(.46,.8,.92),vec3(.62,.9,.98),tv)*(.9+.1*vn(q*.7));c=mix(c,vec3(.2,.42,.55),grout*.85);
   if(k<.5&&uLane>1.){float lw=(uInfo.y-uInfo.x)/uLane;float lc=abs(mod(w.x-uInfo.x,lw)-lw*.5);float fw=fwidth(w.x);
    float st=1.-smoothstep(.07,.07+fw*1.5,lc);float cb=(1.-smoothstep(.07,.07+fwidth(w.z)*1.5,abs(w.z-uInfo.z-2.)))*step(lc,.4)+(1.-smoothstep(.07,.07+fwidth(w.z)*1.5,abs(w.z-uInfo.w+2.)))*step(lc,.4);
    c=mix(c,vec3(.02,.1,.28),clamp(st+cb,0.,1.));}
   if(k>.5&&k<1.5){lamp=smoothstep(.2,.02,length(vec2(mod(t.x,6.)-3.,w.y+.9)))*step(w.y,-.6);}
  }
 }else c=k<3.5?vec3(.95,.1,.14):vec3(.95,.96,.98);
 if(k>2.5){c*=.55+.45*max(dot(normalize(n),normalize(vec3(.3,.8,.4))),0.);c=mix(c,vec3(.02,.1,.28),uw*(1.-exp(-dy*.5)));}
 else if(uw>.5){
  float ab=1.-exp(-dy*.42);vec3 deep=vec3(.012,.14,.32);
  float cs=caus(w.xz+w.y*.7,uT)*exp(-dy*.3);
  c=c*vec3(.6,.93,1.)*(.9+cs*.9);
  c=mix(c,deep,ab*.82);
  c+=vec3(.5,.95,1.)*lamp*.95;
 }else{c*=(k>1.5?.82:1.);}
 float d=length(w.xz-uC);
 o=vec4(mix(c,vec3(.15,.083,.062),smoothstep(22.,60.,d)),1.);}"""
    const val WATER_VS = """layout(location=0)in vec3 P;layout(location=1)in float D;uniform mat4 uVP;uniform float uDy;out vec3 w;out float dp;void main(){w=P+vec3(0.,uDy,0.);dp=D;gl_Position=uVP*vec4(w,1.);}"""
    const val WATER_FS = """in vec3 w;in float dp;uniform vec3 uEye;uniform vec4 uInfo;uniform vec2 uC;uniform float uT,uBeat,uWl,uNeon,uVol;uniform vec4 uRip[8];out vec4 o;
float hs(vec2 q){vec3 k=fract(vec3(q.xyx)*.1031);k+=dot(k,k.yzx+33.33);return fract((k.x+k.y)*k.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
vec2 wg(vec2 p,float t){
 vec2 d1=vec2(.8,.6),d2=vec2(-.5,.86),d3=vec2(.2,-.98),d4=vec2(-.9,-.4);
 return d1*cos(dot(p,d1)*2.1+t*1.3)*.042+d2*cos(dot(p,d2)*3.4-t*1.7)*.04+d3*cos(dot(p,d3)*6.3+t*2.4)*.038+d4*cos(dot(p,d4)*11.+t*3.1)*.033;}
void main(){
 if(dp<=0.)discard;
 vec2 p=w.xz;bool below=uEye.y<uWl;
 if(uVol>.5){
  vec3 vv=normalize(w-uEye);
  float edge=min(min(p.x-uInfo.x,uInfo.y-p.x),min(p.y-uInfo.z,uInfo.w-p.y));
  float eg=exp(-edge*5.);
  float cosv=clamp(abs(vv.y),0.,1.);float fres=.06+.94*pow(1.-cosv,4.);
  vec3 Ld=normalize(vec3(-.35,.55,.6));
  float sp=pow(max(dot(reflect(vv,vec3(0.,vv.y>0.?-1.:1.,0.)),Ld),0.),70.);
  float sheen=.5+.5*vn(p*.35+vec2(uT*.05,-uT*.04));
  if(below){
   float up=clamp(vv.y,0.,1.);vec2 pp=p+vv.xz/max(vv.y,.08)*dp;
   float c1=abs(sin(pp.x*1.9+uT*.33+sin(pp.y*1.3+uT*.6)*1.5)),c2=abs(sin(pp.y*2.7-uT*.27+sin(pp.x*1.1-uT*.5)*1.6));
   float ca=pow(max(1.-c1,0.),6.)*.7+pow(max(1.-c2,0.),6.)*.7;
   vec3 col=mix(vec3(.03,.30,.44),vec3(.12,.70,.90),pow(up,.5));
   col+=vec3(.45,.95,1.)*ca*(.22+.3*up);
   col=mix(col,vec3(.75,.95,1.)*(.7+.5*sheen),fres*.55);
   col+=vec3(.5,.9,1.)*eg*.7+vec3(1.,.95,.9)*sp*.8;
   o=vec4(col,clamp(.36+.5*fres+.5*eg+sp*.5,0.,.9));return;}
  vec3 col=mix(vec3(.05,.34,.46),vec3(.30,.80,.95)*(.6+.6*sheen),fres);
  col+=vec3(.5,.95,1.)*eg*.9+vec3(1.,.95,.9)*sp*.9;
  o=vec4(col,clamp(.20+.55*fres+.6*eg+sp*.6,0.,.9));return;}
 float d0=length(p-uC);if(!below&&d0>59.){o=vec4(.15,.083,.062,.92);return;}
 vec2 g=wg(p,uT);float foam=0.;float neonA=0.;
 for(int i=0;i<8;i++){float a=uRip[i].z;if(a>=0.&&a<2.2){vec2 dv=p-uRip[i].xy;float dd=length(dv);float fd=(1.-a/2.2)*uRip[i].w;float r1=.12+a*1.15;
  float ring=exp(-pow((dd-r1)*7.,2.));float r2=exp(-pow((dd-r1*.62)*9.,2.))*.5;vec2 dir=dv/max(dd,.01);float sn=sin((dd-r1)*26.);
  g+=dir*(ring+r2)*sn*fd*.4;foam+=ring*fd*.2*step(dd,r1+.12);}}
 vec3 nrm=normalize(vec3(-g.x,1.,-g.y));vec3 v=normalize(w-uEye);
 float d=length(p-uC);vec3 fog=vec3(.15,.083,.062);float fk=smoothstep(22.,60.,d);
 if(below){
  nrm=-nrm;float cv=abs(dot(v,nrm));float win=smoothstep(.6,.72,cv);
  vec3 col=mix(vec3(.01,.1,.24),vec3(.25,.62,.82)*(.8+.3*vn(p*3.+uT*.4)),win);
  float rm=step(uEye.y,uWl-dp-.01);col=mix(col,vec3(.08,.46,.64)*(.7+.5*vn(p*3.+uT*.4)),rm);
  o=vec4(mix(col,fog,fk),mix(.82,.28,rm));return;}
 vec3 r=reflect(v,nrm);r.y=abs(r.y);
 float fres=.03+.97*pow(1.-clamp(dot(-v,nrm),0.,1.),5.);
 vec3 sky=mix(vec3(.34,.15,.07),vec3(.02,.04,.062),smoothstep(.02,.4,r.y));
 float az=atan(r.z,r.x);vec2 kk=vec2(az*14.+vn(p*7.+uT*.5)*.55,0.);float s=smoothstep(.66,.9,vn(kk));
 vec3 sc=mix(vec3(1.,.72,.1),mix(vec3(.1,.85,1.),vec3(1.,.12,.14),step(.5,hs(vec2(floor(kk.x*.5),3.)))),step(.45,hs(vec2(floor(kk.x*.37),1.))));
 vec3 refl=sky*1.3+sc*s*(.8+.25*uBeat)*(1.-smoothstep(.25,.8,r.y));
 vec3 body=mix(vec3(.05,.55,.68),vec3(.01,.1,.3),1.-exp(-dp*.5));
 vec3 L=normalize(vec3(-.35,.55,.6));float spec=pow(max(dot(reflect(v,nrm),L),0.),150.);
 vec3 col=mix(body,refl,fres)+spec*vec3(1.,.82,.6)*1.2;
 if(uNeon>.5){float n1=vn(p*.1+uT*.04);vec3 nb=mix(vec3(.008,.016,.1),vec3(.0,.085,.2),n1);col=mix(col,nb+refl*.5,.62);
  vec2 q=p*.14+g*2.4;float f1=vn(q+vec2(uT*.05,-uT*.035));float f2=vn(q*2.3-vec2(uT*.045,uT*.06)+f1*1.8);
  float v1=1.-abs(f1*2.-1.);float v2=1.-abs(f2*2.-1.);
  float veins=pow(v1,10.)*.85+pow(v2,13.)*.6;float gl=pow(v1,3.)*.1;
  float m=vn(p*.03+7.+uT*.008);vec3 nc=mix(vec3(.04,.85,1.),vec3(1.,.14,.8),smoothstep(.32,.68,m));
  col+=nc*(veins*(.7+.35*uBeat)+gl)*(1.-.4*fres);neonA=veins+gl;}
 float al=.26+.3*(1.-exp(-dp*.7))+.5*fres;
 if(uNeon>.5)al=max(al,.6+.35*clamp(neonA,0.,1.));
 float edge=min(min(p.x-uInfo.x,uInfo.y-p.x),min(p.y-uInfo.z,uInfo.w-p.y));
 float lace=smoothstep(.25,.75,vn(p*6.+uT*.3)*.7+vn(p*17.-uT*.2)*.3+.25);
 foam+=((1.-smoothstep(0.,.12+.1*vn(p*8.-uT*.4),edge))*.6+(1.-smoothstep(.0,.07+.05*vn(p*6.+uT*.3),dp))*.9)*lace;
 foam=clamp(foam,0.,1.);col=mix(col,vec3(.92,.98,1.),foam);al=max(al,foam*.92)+spec*.5;
 o=vec4(mix(col,fog,fk),clamp(al,0.,.96));}"""
    const val UW_VS = """out vec2 uv;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}"""
    const val UW_FS = """in vec2 uv;uniform float uT,uDepth;out vec4 o;
float hs(vec2 q){vec3 k=fract(vec3(q.xyx)*.1031);k+=dot(k,k.yzx+33.33);return fract((k.x+k.y)*k.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y);}
void main(){
 float dk=clamp(uDepth/4.,0.,1.);
 vec3 c=mix(vec3(.04,.4,.55),vec3(.005,.07,.18),dk);
 float sh=vn(vec2(uv.x*7.+uT*.15,uv.y*1.2))*vn(vec2(uv.x*13.-uT*.1,uv.y*.8+3.));
 c+=vec3(.15,.45,.5)*sh*(1.-dk)*(.5+.5*uv.y);
 float vg=smoothstep(.2,1.,length(uv-.5)*1.5);
 o=vec4(c*(1.-vg*.4),.42+.3*dk+.15*vg);}"""
}
