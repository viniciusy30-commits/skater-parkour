"""Separa os dois personagens em cabelo, rosto, blusa, calça e tênis -> assets/g/pecas.bin
Rode: python3 tools/personagem/pecas.py (precisa de numpy, scipy e Pillow)."""
import os,struct,numpy as np,io
from PIL import Image
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../app/src/main/assets/g/')
def load(n):
    b=open(A+f'player_{n}.mdl','rb').read(); o=4
    def rd(fmt):
        nonlocal o; v=struct.unpack_from('<'+fmt,b,o)[0]; o+=struct.calcsize('<'+fmt); return v
    def s():
        nonlocal o; k=rd('H'); v=b[o:o+k].decode(); o+=k; return v
    def arr(t,k):
        nonlocal o; a=np.frombuffer(b,t,k,o); o+=a.nbytes; return a
    names=[];par=[];rest=[]
    for _ in range(rd('i')): par.append(rd('i')); names.append(s()); rest.append(arr('<f4',10))
    nj=rd('i'); J=arr('<i4',nj); ibm=arr('<f4',nj*16).reshape(-1,4,4); P=[]
    for _ in range(rd('i')):
        nv=rd('i'); ni=rd('i'); tex=rd('i')
        P.append(dict(pos=arr('<f4',nv*3).reshape(-1,3),nrm=arr('<f4',nv*3).reshape(-1,3),uv=arr('<f4',nv*2).reshape(-1,2),w=arr('<f4',nv*4).reshape(-1,4),j=arr('<i2',nv*4).reshape(-1,4),idx=arr('<i4',ni).reshape(-1,3),tex=tex))
    T=[]
    for _ in range(rd('i')): s(); k=rd('i'); T.append(Image.open(io.BytesIO(b[o:o+k])).convert('RGB')); o+=k
    return dict(names=names,par=par,rest=np.array(rest),J=J,ibm=ibm,P=P,T=T)
CUT=0.94
NOMES=('cabelo','rosto','blusa','calca','tenis')
CAB,ROS,BLU,CAL,TEN=range(5)

def sopa(d):
    p=d['P'][0]; F=p['idx']
    # cada vértice: pos3 nrm3 uv2 + pesos densos por junta (71)
    nv=len(p['pos']); W=np.zeros((nv,len(d['J'])),np.float32)
    for k in range(4): np.add.at(W,(np.arange(nv),p['j'][:,k]),p['w'][:,k])
    V=np.hstack([p['pos'],p['nrm'],p['uv'],W]).astype(np.float32)
    return V[F]

def cortar(T,y):
    """corta os triângulos no plano horizontal y (bordas retas)"""
    out=[]
    for t in T:
        s=t[:,1]-y
        if (s>=-1e-6).all() or (s<=1e-6).all(): out.append(t); continue
        poly_a=[];poly_b=[]
        for i in range(3):
            a,b=t[i],t[(i+1)%3]; sa,sb=s[i],s[(i+1)%3]
            if sa>=0: poly_a.append(a)
            if sa<=0: poly_b.append(a)
            if sa*sb<0:
                c=a+(b-a)*(sa/(sa-sb)); poly_a.append(c); poly_b.append(c)
        for P in (poly_a,poly_b):
            for i in range(1,len(P)-1): out.append(np.stack([P[0],P[i],P[i+1]]))
    return np.stack(out)

def refinar(T,tex,vezes=2):
    """na cabeça, divide só os triângulos que misturam pele e cabelo, para o corte seguir o desenho"""
    for _ in range(vezes):
        c=T[:,:,:3].mean(1); th,tw=tex.shape[:2]; lums=[]
        for bc in ((1/3,1/3,1/3),(.8,.1,.1),(.1,.8,.1),(.1,.1,.8),(.45,.45,.1),(.1,.45,.45),(.45,.1,.45)):
            uv=(T[:,:,6:8]*np.array(bc)[None,:,None]).sum(1)
            lums.append(tex[(np.clip(uv[:,1]%1,0,.999)*th).astype(int),(np.clip(uv[:,0]%1,0,.999)*tw).astype(int)].astype(float).mean(1))
        L=np.stack(lums)
        m=(c[:,1]>1.41)&(np.abs(c[:,0])<.2)&(np.ptp(L,axis=0)>60)
        S=T[m]; a,b,cc=S[:,0],S[:,1],S[:,2]; ab,bc_,ca=(a+b)/2,(b+cc)/2,(cc+a)/2
        novos=[np.stack(t,1) for t in ((a,ab,ca),(ab,b,bc_),(ca,bc_,cc),(ab,bc_,ca))]
        T=np.concatenate([T[~m]]+novos)
    return T

def amostras(T,tex):
    th,tw=tex.shape[:2]; cols=[]
    for b in ((1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)):
        uv=(T[:,:,6:8]*np.array(b)[None,:,None]).sum(1)
        cols.append(tex[(np.clip(uv[:,1]%1,0,.999)*th).astype(int),(np.clip(uv[:,0]%1,0,.999)*tw).astype(int)].astype(float))
    return np.median(np.stack(cols),0)

def rotular(n,T,tex):
    c=T[:,:,:3].mean(1); x,y,z=c.T; ax=np.abs(x)
    col=amostras(T,tex); r,g,b=col.T
    mx=col.max(1); mn=col.min(1); sat=(mx-mn)/(mx+1); lum=col.mean(1)
    W=T[:,:,8:].mean(1)
    cabeca_w=W[:,4:11].sum(1); wh=W[:,5:11].sum(1)
    pe=W[:,[61,62,63,64,67,68,69,70]].sum(1)
    pele=(r>110)&(r>g*1.08)&(g>=b*.9)&(sat<.62)&(sat>.08)&(lum>75)
    lab=np.where(y<CUT,CAL,BLU)
    barra=(y<0.06+(z+0.05)*0.65)&(y<0.122)          # linha onde a boca da calça cobre o tênis
    if n=='classic':
        colorido=(sat>.35)&(mx>110)&(b>110)
        lab[(y<CUT)&(y>0.88)&colorido]=BLU
        lab[(y<0.035)|((y<0.135)&(sat>.3)&(mx>90))|(barra&(pe>.5)&(mx>60))]=TEN
        ciano=(b>125)&(g>120)&(r<g*.8)&(y<1.53)
        roxo=(b>130)&(r>110)&(g<r*.85)&(sat>.35)&(y<1.50)
        cab=(y>1.415)&(ax<.17)&~ciano&~roxo&~((lum<45)&(y<1.45))&(cabeca_w>.3)
        cab|=(y>1.56)&(ax<.19)
        cab|=(wh>.55)&(y>1.43)&~ciano&~roxo
        verde=(g>r*1.12)&(g>=b*.82)
        face=(ax<.06)&(y<1.562)&(y>1.415)&(z>0.035)
        testa=pele&(y<1.60)&(ax<.06)&(lum>140)
        rosto=cab&(face|testa|(pele&(y<1.565))|((y<1.48)&~verde))
        gola=(y<1.475)&(b>g*.86)&(r<g*.85)
        cab&=~gola; rosto&=~gola
        oculos=(y>1.55)&(y<1.615)&(z>0.07)&(ax<.07)&~(pele&(lum>140))
        rosto&=~(oculos|(verde&(y>1.57)))
        rosto&=~(y>1.575)                              # acima das sobrancelhas quem aparece é o miolo de pele
        rosto&=~(verde&(ax>.048)&(y>1.47))          # costeletas vão junto com o cabelo
    else:
        lab[(y<CUT)&(y>0.88)&(lum>90)]=BLU
        lab[(y<0.035)|((y<0.12)&(lum>95))|(barra&(pe>.5)&(z>-0.04))]=TEN
        cab=((y>1.49)&(ax<.19))|((y>1.415)&(ax<.1)&pele&(cabeca_w>.3))
        cab|=(wh>.55)&(y>1.47)&(ax<.19)
        olhos=(ax<.055)&(y>1.518)&(y<1.566)&(z>0.04)
        boca=(ax<.045)&(y>1.415)&(y<1.518)&(z>0.04)
        rosto=cab&((pele&(lum>135))|olhos|boca|((y<1.45)&(z>0)))
        sobra=(lum<165)&~boca&~((ax<.047)&(y>1.518)&(y<1.566))&(y>1.45)&((ax>.045)|(y>1.566))
        rosto&=~sobra                                # fios pretos nas têmporas e na testa
    lab[cab]=CAB
    lab[rosto]=ROS
    return limpar(T,lab)

def limpar(T,lab):
    """ilhas pequenas de blusa no meio da cabeça passam para o vizinho"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    u,inv=np.unique(np.round(T[:,:,:3].reshape(-1,3),4),axis=0,return_inverse=True)
    V=inv.ravel().reshape(-1,3); n=len(T)
    M_=coo_matrix((np.ones(n*3),(np.repeat(np.arange(n),3),V.ravel())),(n,len(u))).tocsr()
    A=(M_@M_.T).tocsr()
    lab=lab.copy(); cy=T[:,:,1].mean(1)
    for alvo in (BLU,):                      # só a blusa: mexer em cabelo/rosto traria as sobras de volta
        ids=np.where(lab==alvo)[0]
        nc,cc=connected_components(A[ids][:,ids],directed=False)
        for k in range(nc):
            g=ids[cc==k]
            if len(g)>40 or cy[g].min()<1.41: continue
            viz=np.unique(A[g].indices); viz=viz[(lab[viz]!=alvo)&((lab[viz]==CAB)|(lab[viz]==ROS))]
            if len(viz): lab[g]=np.bincount(lab[viz]).argmax()
    return lab

def segmentar(n):
    d=load(n); tex=np.asarray(d['T'][0])
    T=refinar(cortar(sopa(d),CUT),tex)
    return d,T,rotular(n,T,tex),tex

# ============================================================ preenchimentos e saída
NJ_HEAD,NJ_NECK,NJ_SPINE=5,4,3

def vert(p,n,uv,nj,pesos):
    v=np.zeros(8+nj,np.float32); v[0:3]=p; v[3:6]=n; v[6:8]=uv
    for j,w in pesos: v[8+j]+=w
    return v

def uv_de(T,lab,tex,parte,filtro):
    """uv de um ponto liso com a cor típica da parte"""
    c=T[:,:,:3].mean(1); ids=np.where((lab==parte)&filtro(c))[0]
    col=amostras(T[ids],tex); med=np.median(col,0)
    return T[ids[np.argmin(((col-med)**2).sum(1))],:,6:8].mean(0)

def pesos_cabeca(y):
    if y>=1.49: return [(NJ_HEAD,1.0)]
    if y>=1.43:
        k=(y-1.43)/.06; return [(NJ_HEAD,k),(NJ_NECK,1-k)]
    if y>=1.38:
        k=(y-1.38)/.05; return [(NJ_NECK,k),(NJ_SPINE,1-k)]
    return [(NJ_SPINE,1.0)]

def elipsoide(centro,raios,uv,nj,manter=lambda p:True,nu=18,nv=12):
    c=np.array(centro); r=np.array(raios); G=[]
    for i in range(nv+1):
        a=np.pi*i/nv; lin=[]
        for j in range(nu+1):
            b=2*np.pi*j/nu
            d=np.array((np.sin(a)*np.sin(b),np.cos(a),np.sin(a)*np.cos(b)))
            p=c+d*r; n=d/r; n/=np.linalg.norm(n)
            lin.append(vert(p,n,uv,nj,pesos_cabeca(p[1])))
        G.append(lin)
    out=[]
    for i in range(nv):
        for j in range(nu):
            q=(G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1])
            for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):
                if manter(np.mean([v[:3] for v in t],0)): out.append(np.stack(t))
    return np.stack(out)

def cilindro(y0,y1,cz,r0,r1,uv,nj,n=16,aneis=4):
    out=[]
    def V(i,j):
        k=i/aneis; a=2*np.pi*j/n; r=r0+(r1-r0)*k; y=y0+(y1-y0)*k
        d=np.array((np.sin(a),0,np.cos(a)))
        return vert((d[0]*r,y,cz+d[2]*r),d,uv,nj,pesos_cabeca(y))
    for i in range(aneis):
        for j in range(n):
            a,b,c,d=V(i,j),V(i,j+1),V(i+1,j+1),V(i+1,j)
            out+= [np.stack((a,b,c)),np.stack((a,c,d))]
    return np.stack(out)

def bordas(T,lab,parte):
    """arestas onde a peça foi cortada do resto do corpo"""
    u,inv=np.unique(np.round(T[:,:,:3].reshape(-1,3),4),axis=0,return_inverse=True)
    V=inv.ravel().reshape(-1,3); E={}
    for t in range(len(T)):
        for i in range(3):
            k=tuple(sorted((V[t,i],V[t,(i+1)%3])))
            E.setdefault(k,[]).append((t,i))
    out=[]
    for k,l in E.items():
        dentro=[(t,i) for t,i in l if lab[t]==parte]
        if len(dentro)==1 and len(l)>1:
            t,i=dentro[0]; out.append((T[t,i],T[t,(i+1)%3]))
    return out

def aba(arestas,destino,eixo,dentro,uv=None):
    """faixa escondida que sai da borda cortada, para não aparecer fresta na troca"""
    out=[]
    for a,b in arestas:
        def move(v):
            w=v.copy(); ex,ez=eixo(v)
            w[0]+=(ex-v[0])*dentro; w[2]+=(ez-v[2])*dentro; w[1]=destino(v)
            if uv is not None: w[6:8]=uv
            return w
        a0,b0=a.copy(),b.copy()
        if uv is not None: a0[6:8]=uv; b0[6:8]=uv
        out+=[np.stack((a0,b0,move(b))),np.stack((a0,move(b),move(a)))]
    return np.stack(out) if out else np.zeros((0,3,len(arestas[0][0]) if arestas else 0),np.float32)

def pecas(n):
    d,T,lab,tex=segmentar(n); nj=len(d['J'])
    P={k:[T[lab==k]] for k in range(5)}
    pele=uv_de(T,lab,tex,ROS,lambda c:(c[:,1]>1.47)&(c[:,1]<1.51)&(np.abs(c[:,0])>.025)&(c[:,2]>.05))
    pelo=uv_de(T,lab,tex,CAB,lambda c:(c[:,1]>1.60)&(c[:,2]<0))
    calca=uv_de(T,lab,tex,CAL,lambda c:(c[:,1]>.6)&(c[:,1]<.85))
    # rosto: miolo de pele por baixo de tudo + pescoço inteiro
    P[ROS].append(elipsoide((0,1.535,0.0),(.062,.098,.068),pele,nj))
    P[ROS].append(elipsoide((0,1.578,0.018),(.054,.042,.064),pele,nj,lambda p:p[2]>0))   # testa (fica atrás dos olhos)
    P[ROS].append(cilindro(1.355,1.49,-0.012,.047,.040,pele,nj))
    # cabelo: couro cabeludo (topo e nuca), sem tampar o rosto
    P[CAB].append(elipsoide((0,1.555,-0.016),(.072,.092,.082),pelo,nj,lambda p:p[1]>1.60 or (p[2]<-0.02 and p[1]>1.49)))
    # calça: sobe por dentro da blusa e desce um pouco sobre o tênis
    b=bordas(T,lab,CAL)
    perna=lambda v:(0.105 if v[0]>0 else -0.105,-0.02)
    P[CAL].append(aba([e for e in b if e[0][1]>.8],lambda v:.978,lambda v:(0,-0.012),.10,calca))
    P[CAL].append(aba([e for e in b if e[0][1]<.25],lambda v:max(v[1]-.025,.035),perna,.14))
    # tênis: sobe por dentro da boca da calça
    b=bordas(T,lab,TEN)
    P[TEN].append(aba([e for e in b if e[0][1]<.25],lambda v:v[1]+.035,perna,.22))
    return {k:np.concatenate([x for x in v if len(x)]) for k,v in P.items()}

def empacotar(T):
    V=T.reshape(-1,T.shape[2])
    u,inv=np.unique(np.round(V,5),axis=0,return_inverse=True)
    W=u[:,8:]; j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1)
    w/=np.maximum(w.sum(1,keepdims=True),1e-6); j=np.where(w>0,j,0)
    nr=u[:,3:6]/np.maximum(np.linalg.norm(u[:,3:6],axis=1,keepdims=True),1e-6)
    return (u[:,:3].astype('<f4'),nr.astype('<f4'),u[:,6:8].astype('<f4'),w.astype('<f4'),j.astype('<i2'),inv.ravel().astype('<i4'))

if __name__=='__main__':
    out=bytearray(b'PEC1'); out+=struct.pack('<i',10)
    for m,n in enumerate(('classic','rebel')):
        P=pecas(n)
        for slot in range(5):
            pos,nr,uv,w,j,idx=empacotar(P[slot])
            out+=struct.pack('<iiii',m,slot,len(pos),len(idx))
            for a in (pos,nr,uv,w,j,idx): out+=a.tobytes()
            print(n,NOMES[slot],'vértices',len(pos),'triângulos',len(idx)//3)
    open(A+'pecas.bin','wb').write(out)
    print('pecas.bin',len(out),'bytes')
