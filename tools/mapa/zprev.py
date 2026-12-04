import struct, json, numpy as np, cv2, os
TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../app/src/main/assets/g/')
_c={}
def tex(n):
    n=n.lstrip('+')
    if n not in _c: _c[n]=cv2.imread(TEX+'t_%s.png'%n)
    return _c[n]
def load(path):
    b=open(path,'rb').read(); o=12; nb=struct.unpack('<i',b[8:12])[0]; out=[]
    for k in range(nb):
        n=struct.unpack('<H',b[o:o+2])[0]; name=b[o+2:o+2+n].decode(); o+=2+n
        g,nv,ni=struct.unpack('<fii',b[o:o+12]); o+=12
        v=np.frombuffer(b[o:o+nv*44],'<f4').reshape(nv,11); o+=nv*44
        i=np.frombuffer(b[o:o+ni*4],'<i4').reshape(-1,3); o+=ni*4
        out.append((name,g,v,i))
    return out
def render(path,eye,tgt,fov=70,W=1100,H=620,js=None,hide_roof=False,cut_y=None):
    eye=np.array(eye,float);tgt=np.array(tgt,float)
    f=tgt-eye;f/=np.linalg.norm(f);r=np.cross(f,(0,1,0));r/=np.linalg.norm(r);u=np.cross(r,f)
    fl=.5*H/np.tan(np.radians(fov)/2)
    img=np.full((H,W,3),(40,22,14),np.float32); zb=np.full((H,W),1e9,np.float32)
    ys,xs=np.mgrid[0:H,0:W]
    for name,g,v,idx in load(path):
        T=tex(name); th,tw=T.shape[:2]; add=name.startswith('+')
        P=v[:,:3]-eye; X=P@r;Y=P@u;Z=P@f
        sx=W/2+fl*X/np.maximum(Z,.05); sy=H/2-fl*Y/np.maximum(Z,.05)
        glowing=name.startswith(('screen','neon','bb','holo','sign'))
        for t in idx:
            if Z[t].min()<.3: continue
            if cut_y is not None and v[t,1].min()>cut_y: continue
            px=sx[t]; py=sy[t]
            x0=int(max(0,np.floor(px.min()))); x1=int(min(W,np.ceil(px.max())+1)); y0=int(max(0,np.floor(py.min()))); y1=int(min(H,np.ceil(py.max())+1))
            if x1<=x0 or y1<=y0: continue
            den=(py[1]-py[2])*(px[0]-px[2])+(px[2]-px[1])*(py[0]-py[2])
            if abs(den)<1e-9: continue
            gx=xs[y0:y1,x0:x1]+.5; gy=ys[y0:y1,x0:x1]+.5
            l0=((py[1]-py[2])*(gx-px[2])+(px[2]-px[1])*(gy-py[2]))/den
            l1=((py[2]-py[0])*(gx-px[2])+(px[0]-px[2])*(gy-py[2]))/den
            l2=1-l0-l1
            m=(l0>=-1e-4)&(l1>=-1e-4)&(l2>=-1e-4)
            if not m.any(): continue
            iz=l0/Z[t[0]]+l1/Z[t[1]]+l2/Z[t[2]]; z=1/np.maximum(iz,1e-9)
            m&=z<zb[y0:y1,x0:x1]
            if not m.any(): continue
            w0=l0/Z[t[0]]*z; w1=l1/Z[t[1]]*z; w2=l2/Z[t[2]]*z
            uu=w0*v[t[0],6]+w1*v[t[1],6]+w2*v[t[2],6]; vv=w0*v[t[0],7]+w1*v[t[1],7]+w2*v[t[2],7]
            ui=(np.floor(uu*tw).astype(int))%tw; vi=(np.floor(vv*th).astype(int))%th
            col=T[vi,ui].astype(np.float32)
            if add:
                sub=img[y0:y1,x0:x1]; sub[m]=np.minimum(sub[m]+col[m]*.5,255); continue
            if glowing: k=1.0
            else:
                k=(w0[...,None]*v[t[0],8:11][::-1]+w1[...,None]*v[t[1],8:11][::-1]+w2[...,None]*v[t[2],8:11][::-1]); k=np.clip(k,0,1.5)
            sub=img[y0:y1,x0:x1]; sub[m]=np.clip(col[m]*(k if glowing else k[m]),0,255); zb[y0:y1,x0:x1][m]=z[m]
    if js:
        L=json.load(open(js))
        for b in L['blocks']:
            if b['k']==7:
                yw=b['y0']-.2; xa,xb=b['x']-b['w']/2,b['x']+b['w']/2; za,zc=b['z']-b['d']/2,b['z']+b['d']/2
                for (a,c) in ((xa,za),):
                    pts=np.array([(xa,yw,za),(xb,yw,za),(xb,yw,zc),(xa,yw,zc)],float)-eye
                    X=pts@r;Y=pts@u;Z=pts@f
                    if Z.min()<.3: continue
                    p=np.stack([W/2+fl*X/Z,H/2-fl*Y/Z],1).astype(np.int32)
                    ov=img.copy(); cv2.fillConvexPoly(ov,p,(210,170,40)); img=cv2.addWeighted(img,.4,ov,.6,0)
    return np.clip(img,0,255).astype(np.uint8)
