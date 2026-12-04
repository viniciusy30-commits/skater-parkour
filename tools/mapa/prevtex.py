import numpy as np, cv2, os
from prev import load
TEX='/home/claude/p/codigo/app/src/main/assets/g/'
_c={}
def tex(name):
    n=name.lstrip('+')
    if n not in _c:
        q='/home/claude/gen/out/tex/t_%s.png'%n; p=TEX+'t_%s.png'%n
        _c[n]=cv2.imread(q if os.path.exists(q) else p)
    return _c[n]
def render(path,eye,tgt,fov=40,W=1376,H=768,bg=(60,35,25)):
    eye=np.array(eye,float);tgt=np.array(tgt,float)
    f=tgt-eye;f/=np.linalg.norm(f);r=np.cross(f,(0,1,0));r/=np.linalg.norm(r);u=np.cross(r,f)
    fl=.5*H/np.tan(np.radians(fov)/2)
    img=np.zeros((H,W,3),np.float32); img[:]=bg
    tris=[]
    for name,g,v,idx in load(path):
        T=tex(name); th,tw=T.shape[:2]; add=name.startswith('+')
        P=v[:,:3]-eye; x=P@r;y=P@u;z=P@f
        sx=W/2+fl*x/np.maximum(z,.1); sy=H/2-fl*y/np.maximum(z,.1)
        for t in idx:
            if z[t].min()<.5: continue
            tris.append((z[t].mean()-2.0*v[t,1].mean(),name,T,add,np.stack([sx[t],sy[t]],1).astype(np.float32),(v[t,6:8]*[tw,th]).astype(np.float32),v[t,8:11].mean(0)[::-1]))
    tris.sort(key=lambda a:-a[0])
    for zm,name,T,add,p,uv,k in tris:
        x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int)
        x0=max(x0,0);y0=max(y0,0);x1=min(x1,W);y1=min(y1,H)
        if x1-x0<1 or y1-y0<1 or x1-x0>3000: continue
        M=cv2.getAffineTransform(uv[:3].astype(np.float32),(p[:3]-np.array([x0,y0],np.float32)).astype(np.float32))
        patch=cv2.warpAffine(T,M,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).astype(np.float32)
        m=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillConvexPoly(m,(p-[x0,y0]).astype(np.int32),255)
        mm=(m>0)[...,None]
        if add: img[y0:y1,x0:x1]=np.where(mm,np.minimum(img[y0:y1,x0:x1]+patch*.55,255),img[y0:y1,x0:x1])
        else:
            kk=1.0 if name.startswith(('screen','neon','bb','holo','sign')) else np.clip(k,0,1.4)[None,None,:]
            img[y0:y1,x0:x1]=np.where(mm,np.clip(patch*kk,0,255),img[y0:y1,x0:x1])
    return img.astype(np.uint8)
