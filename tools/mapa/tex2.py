import cv2, numpy as np
from cam import *
ref=cv2.imread('ref.jpg')
def warp(name,q,w,h):
    src=np.array(q,np.float32); dst=np.array([[0,0],[w-1,0],[w-1,h-1],[0,h-1]],np.float32)
    M=cv2.getPerspectiveTransform(src,dst)
    im=cv2.warpPerspective(ref,M,(w,h),flags=cv2.INTER_CUBIC)
    cv2.imwrite('out/tex/t_%s.png'%name,im); return im
def shrink(q,f):
    c=np.mean(q,0); return [tuple(c+(np.array(p)-c)*(1-f)) for p in q]
# pista: u=x (esq->dir), topo da imagem = z+ (perto)  => TL=L, TR=B, BR=R, BL=T
L=(527.7,375.5);T=(707.3,298.2);Rr=(882.3,357.3);Bb=(714.1,457.3)
warp('screen_rfloor',shrink([L,Bb,Rr,T],.015),512,512)
warp('screen_rcrown',[(845,163),(920,183),(919,228),(845,199)],384,256)
warp('screen_rtop',[(819,49),(926,62),(919,117),(821,104)],512,256)
warp('screen_rlbb',[(708,128),(747,130),(745,217),(708,225)],128,256)
warp('screen_rrbb',[(966,177),(988,181),(978,297),(953,287)],128,320)
warp('screen_rhdr',[(756,104),(1008,131),(1006,166),(756,137)],1024,128)
def wall(name,xl,xr,y0,y1,z,w,h):
    q=[proj((xl,y1,z)),proj((xr,y1,z)),proj((xr,y0,z)),proj((xl,y0,z))]; warp(name,q,w,h); return q
print(wall('screen_rfront',-17,18,12,14.4,-14.5,1024,80))
