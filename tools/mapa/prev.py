import struct, numpy as np, cv2, sys, glob, os
TEX='/home/claude/p/codigo/app/src/main/assets/g/'
def load(path):
    b=open(path,'rb').read(); o=12; nb=struct.unpack('<i',b[8:12])[0]; out=[]
    for k in range(nb):
        n=struct.unpack('<H',b[o:o+2])[0]; name=b[o+2:o+2+n].decode(); o+=2+n
        g,nv,ni=struct.unpack('<fii',b[o:o+12]); o+=12
        v=np.frombuffer(b[o:o+nv*44],'<f4').reshape(nv,11); o+=nv*44
        i=np.frombuffer(b[o:o+ni*4],'<i4').reshape(-1,3); o+=ni*4
        out.append((name,g,v,i))
    return out
def avg(name):
    p=TEX+'t_'+name.lstrip('+')+'.png'; q='/home/claude/gen/out/tex/t_'+name.lstrip('+')+'.png'; t=cv2.imread(q if os.path.exists(q) else p)
    return t.reshape(-1,3).mean(0)
def render(path,eye,tgt,fov=50,W=1376,H=768,out='prev.jpg'):
    eye=np.array(eye,float);tgt=np.array(tgt,float)
    f=tgt-eye;f/=np.linalg.norm(f);r=np.cross(f,(0,1,0));r/=np.linalg.norm(r);u=np.cross(r,f)
    fl=.5*H/np.tan(np.radians(fov)/2)
    img=np.zeros((H,W,3),np.uint8); img[:]=(70,40,30)
    tris=[]
    for name,g,v,idx in load(path):
        P=v[:,:3]-eye; x=P@r;y=P@u;z=P@f
        sx=W/2+fl*x/np.maximum(z,.1); sy=H/2-fl*y/np.maximum(z,.1)
        a=avg(name); add=name.startswith('+')
        col=np.clip(a[None,:]*v[:,8:11][:,::-1]*(0.8),0,255) if not add else np.clip(np.tile(a[None,:]*.45,(len(v),1)),0,255)
        for t in idx:
            zz=z[t]
            if zz.min()<.5: continue
            tris.append((zz.mean(),np.stack([sx[t],sy[t]],1),col[t].mean(0),add))
    tris.sort(key=lambda t:-t[0])
    for zm,p,c,add in tris:
        if add:
            ov=img.copy(); cv2.fillConvexPoly(ov,p.astype(np.int32),tuple(int(q) for q in c)); img=cv2.addWeighted(img,.0,ov,1,0) if False else np.clip(img.astype(int)+(ov.astype(int)-img.astype(int)),0,255).astype(np.uint8) if False else img
            m=np.zeros_like(img);cv2.fillConvexPoly(m,p.astype(np.int32),tuple(int(min(255,q*.5)) for q in c));img=cv2.add(img,m)
        else:
            cv2.fillConvexPoly(img,p.astype(np.int32),tuple(int(q) for q in c))
    cv2.imwrite(out,img); return img
if __name__=='__main__':
    eye=(float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3])); tgt=(float(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6]))
    im=render('out/disco.dmsh',eye,tgt,float(sys.argv[7]) if len(sys.argv)>7 else 50)
    ref=cv2.imread('/home/claude/p/chat-completo/imagens-anexadas/b698adf5_1000216101.jpg') if os.path.exists('/home/claude/p/chat-completo/imagens-anexadas/b698adf5_1000216101.jpg') else cv2.imread('/mnt/user-data/uploads/1000216101.jpg')
    cv2.imwrite('cmp.jpg',np.hstack([cv2.resize(ref,(688,384)),cv2.resize(im,(688,384))]))
