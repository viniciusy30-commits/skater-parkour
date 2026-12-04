import cv2, numpy as np
from cam import *
ref=cv2.imread('ref.jpg')
def warp(q,w,h):
    src=np.array(q,np.float32); dst=np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],np.float32)
    return cv2.warpPerspective(ref,cv2.getPerspectiveTransform(src,dst),(w,h),flags=cv2.INTER_AREA)
def shrink(q,f):
    c=np.mean(q,0); return [tuple(c+(np.array(p)-c)*(1-f)) for p in q]
def pix(name,q,cw,ch,out,k=8,sat=1.25,gap=False):
    """recorte retificado -> mosaico nítido (poucas cores, pixels duros)"""
    big=warp(q,cw*8,ch*8); small=cv2.resize(big,(cw,ch),interpolation=cv2.INTER_AREA)
    hsv=cv2.cvtColor(small,cv2.COLOR_BGR2HSV).astype(np.float32); hsv[...,1]=np.clip(hsv[...,1]*sat,0,255); hsv[...,2]=np.clip(hsv[...,2]*1.12,0,255)
    small=cv2.cvtColor(hsv.astype(np.uint8),cv2.COLOR_HSV2BGR)
    Z=small.reshape(-1,3).astype(np.float32)
    cv2.setRNGSeed(3); _,lab,cen=cv2.kmeans(Z,k,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.5),4,cv2.KMEANS_PP_CENTERS)
    q8=cen[lab.flatten()].reshape(ch,cw,3).astype(np.uint8)
    im=cv2.resize(q8,out,interpolation=cv2.INTER_NEAREST)
    if gap:
        sx=out[0]/cw; sy=out[1]/ch
        for i in range(cw+1): cv2.line(im,(int(i*sx),0),(int(i*sx),out[1]),(14,8,20),1)
        for j in range(ch+1): cv2.line(im,(0,int(j*sy)),(out[0],int(j*sy)),(14,8,20),1)
    cv2.imwrite('out/tex/t_%s.png'%name,im)
L=(527.7,375.5);T=(707.3,298.2);Rr=(882.3,357.3);Bb=(714.1,457.3)
pix('screen_rfloor',shrink([L,Bb,Rr,T],.015),30,30,(512,512),k=7,gap=True)
pix('screen_rcrown',[(845,163),(920,183),(919,228),(845,199)],54,30,(432,240),k=7)
pix('screen_rtop',[(819,49),(926,62),(919,117),(821,104)],72,34,(576,272),k=8)
pix('screen_rlbb',[(708,128),(747,130),(745,217),(708,225)],20,44,(160,352),k=7)
pix('screen_rrbb',[(966,177),(988,181),(978,297),(953,287)],16,56,(128,448),k=7)
pix('screen_rhdr',[(756,104),(1008,131),(1006,166),(756,137)],160,18,(1280,144),k=7)
# parede da frente do palco: gabinetes escuros com alto-falantes redondos (procedural, nítido)
W,H=1400,96; t=np.zeros((H,W,3),np.uint8); t[:]=(46,34,30)
cw=W//12
for i in range(12):
    x0=i*cw
    cv2.rectangle(t,(x0+3,4),(x0+cw-4,H-5),(92,70,64),2)
    cv2.circle(t,(x0+cw//2,H//2),34,(78,60,56),3); cv2.circle(t,(x0+cw//2,H//2),24,(60,46,42),2); cv2.circle(t,(x0+cw//2,H//2),9,(20,14,14),-1)
cv2.line(t,(0,2),(W,2),(255,230,40),3)
cv2.imwrite('out/tex/t_rfront.png',t)

# piso LED procedural: anéis concêntricos coerentes, como na referência
rng=np.random.RandomState(11); N=25; c=(N-1)/2
PAL={'dk':(60,12,36),'pu':(190,50,110),'pk':(235,60,250),'mg':(200,40,230),'cy':(255,235,60),'vi':(210,90,160)}
ring={0:'dk',1:'dk',2:'pk',3:'pk',4:'pu',5:'pu',6:'mg',7:'mg',8:'pu',9:'dk',10:'vi',11:'pu',12:'dk'}
alt={2:'cy',3:'mg',4:'dk',5:'cy',6:'pk',7:'cy',8:'cy',9:'vi',10:'cy',11:'mg',12:'pu'}
cell=np.zeros((N,N,3),np.uint8)
for i in range(N):
    for j in range(N):
        r=int(max(abs(i-c),abs(j-c))+.5); r=min(r,12)
        k=ring[r]
        if r>=2 and rng.rand()<(.22 if r<9 else .38): k=alt[r]
        cell[i,j]=PAL[k]
im=cv2.resize(cell,(500,500),interpolation=cv2.INTER_NEAREST); s=500/N
for k in range(N+1):
    cv2.line(im,(int(k*s),0),(int(k*s),500),(30,12,34),1); cv2.line(im,(0,int(k*s)),(500,int(k*s)),(30,12,34),1)
cv2.imwrite('out/tex/t_screen_rfloor.png',cv2.resize(im,(512,512),interpolation=cv2.INTER_NEAREST))
