import sys, numpy as np, cv2, zprev
DK=12.0; UY=DK+11
V={'top':((0,DK+95,50),(0,DK,-8),60,{'cut_y':DK+30}),
   'under':((0,DK+2.0,-4),(0,UY-1,14),80,{}),
   'front':((0,DK+3.5,-12),(0,UY+.5,12),70,{}),
   'galN':((31,UY+1.7,-6),(40,UY+2,-30),85,{}),
   'galS':((30,UY+1.7,-5),(40,UY+1.5,12),85,{}),
   'wall':((-30,UY+2,5),(48,UY+8,-20),80,{}),
   'wall2':((-26,DK+2.4,-4),(48,DK+5,-12),85,{}),
   'poolIn':((0,UY-1.0,8),(0,UY-2.5,20),85,{})}
for k in sys.argv[1:]:
    e,t,f,o=V[k]
    cv2.imwrite('q_%s.jpg'%k,zprev.render('out/disco.dmsh',np.array(e,float),np.array(t,float),f,W=900,H=520,js='out/neon_city.json',**o)); print(k,flush=True)
