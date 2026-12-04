import sys, numpy as np, cv2, zprev
DK=12.0; UY=DK+11
V={'artE':((30,DK+4,-20),(50,DK+5.5,-14),70,{}),'artU':((32,UY+3,-10),(50,UY+4,-4),70,{}),'under':((0,DK+2.0,-4),(0,UY-1,14),80,{}),
   'front':((0,DK+3.5,-12),(0,UY+.5,12),70,{}),
   'wallE':((20,DK+2.4,0),(48,DK+5,10),85,{}),
   'wallN':((10,DK+2.4,-10),(0,DK+8,-52),85,{}),
   'wallS':((0,DK+2.4,10),(-20,DK+6,45),85,{}),
   'gal':((31,UY+1.7,-6),(40,UY+2,-30),85,{}),
   'galw':((-30,UY+2,-4),(-48,UY+6,10),85,{}),
   'foyer':((0,DK+2,50),(0,DK+3,20),85,{}),
   'back':((30,DK+2.2,-38),(38,DK+3,-54),85,{}),
   'wcE':((30,DK+2,-30),(48,DK+3,-45),85,{}),
   'lounge':((-30,DK+2.2,20),(-46,DK+4,32),85,{}),
   'top':((0,DK+95,50),(0,DK,-8),60,{'cut_y':DK+30})}
for k in sys.argv[1:]:
    e,t,f,o=V[k]
    cv2.imwrite('r_%s.jpg'%k,zprev.render('out/disco.dmsh',np.array(e,float),np.array(t,float),f,W=800,H=460,js='out/neon_city.json',**o)); print(k,flush=True)
