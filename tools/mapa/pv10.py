import sys, numpy as np, cv2, zprev
DK=12.0; UY=DK+11
V={'a':((0,DK+2.5,12),(0,DK+7,-30),75,{}),
   'b':((0,DK+2.2,40.5),(0,DK+4,14),80,{}),
   'c':((0,DK+75,62),(0,DK,2),70,{'cut_y':DK+26.5}),
   'd':((-31,DK+2.2,-11),(-31,DK+3,-36),80,{}),
   'e':((-45,UY+4,22),(22,UY+1,32),75,{}),
   'f':((29,DK+2.6,22),(46,DK+2,34),80,{}),
   'g':((0,DK+2,-6),(0,DK+8,16),80,{}),
   'h':((0,DK+4,78),(0,DK+13,42),70,{}),
   'i':((-36.5,DK+2.4,-31.5),(-47,DK+1.2,-38),85,{}),
   'j':((40,DK+2.2,-16),(44,DK+1.8,-34),85,{}),
   'k':((-8,UY+2.5,28),(-4,UY,12),85,{})}
for k in sys.argv[1:]:
    e,t,f,o=V[k]
    cv2.imwrite('p_%s.jpg'%k,zprev.render('out/disco.dmsh',np.array(e,float),np.array(t,float),f,js='out/neon_city.json',**o)); print(k,flush=True)
