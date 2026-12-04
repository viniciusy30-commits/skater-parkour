import sys, numpy as np, cv2, zprev
DK=12.0
V={'a':((0,DK+1.7,-7),(0,DK+9,10),75,{}),
   'b':((0,DK+4,48),(0,DK+8,24),70,{}),
   'c':((0,DK+32,-30),(0,DK+4,6),80,{'cut_y':DK+24.5}),
   'd':((-17.9,DK+2.3,9.0),(-27,DK+1.4,16),80,{}),
   'e':((-20,DK+12.5,21),(8,DK+9.5,8),75,{}),
   'f':((14,DK+2.2,4),(28,DK+2,17),75,{}),
   'g':((0,DK+3,21),(0,DK+5,-10),75,{}),
   'h':((-4,DK+1.8,-12),(4,DK+8.5,12),90,{}),
   'i':((-14,DK+3,-14),(-26,DK+10,4),80,{})}
for k in sys.argv[1:]:
    e,t,f,o=V[k]
    cv2.imwrite('p_%s.jpg'%k,zprev.render('out/disco.dmsh',np.array(e,float),np.array(t,float),f,js='out/neon_city.json',**o)); print(k,flush=True)
