import sys, numpy as np, cv2
import scene3 as scene, prev
from cam import *
scene.build()
print(scene.export('out/disco.dmsh','out/neon_city.json'))
import prevtex; im=prevtex.render("out/disco.dmsh",eye,eye+fwd*50,fov)
ref=cv2.imread('ref.jpg')
cv2.imwrite('mine.jpg',im)
cv2.imwrite('ov.jpg',cv2.addWeighted(ref,.5,im,.5,0))
cv2.imwrite('cmp.jpg',np.hstack([cv2.resize(ref,(688,384)),cv2.resize(im,(688,384))]))
