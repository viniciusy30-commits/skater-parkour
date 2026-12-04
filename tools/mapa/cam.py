import numpy as np, cv2
W,H=1376,768
obj=np.array([[-11.5,12.3,10.5],[-11.5,12.3,-10.5],[11.5,12.3,-10.5],[11.5,12.3,10.5]],np.float64)
img=np.array([[527,373],[712,297],[880,356],[696,457]],np.float64)
fov=40
f=.5*H/np.tan(np.radians(fov)/2); K=np.array([[f,0,W/2],[0,f,H/2],[0,0,1]])
ok,rv,tv=cv2.solvePnP(obj,img,K,None,flags=cv2.SOLVEPNP_IPPE)
R,_=cv2.Rodrigues(rv); eye=(-R.T@tv).ravel(); fwd=R[2]
Ki=np.linalg.inv(K)
def bp(px,py,y=12.0):
    d=R.T@(Ki@np.array([px,py,1.0])); t=(y-eye[1])/d[1]; p=eye+d*t; return round(float(p[0]),1),round(float(p[2]),1)

def bpz(px,py,z):
    """pixel -> (x,y) no plano z=const"""
    d=R.T@(Ki@np.array([px,py,1.0])); t=(z-eye[2])/d[2]; p=eye+d*t; return float(p[0]),float(p[1])
def proj(p):
    pc=R@np.array(p,float)+tv.ravel(); u=K@pc; return u[:2]/u[2]
