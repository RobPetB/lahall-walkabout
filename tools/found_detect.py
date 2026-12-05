import json,math,numpy as np,cv2
from scipy import ndimage as ndi
from shapely.geometry import Polygon
XW,ZW,M=1900,1700,60
z=np.load('/home/user/lahall-walkabout/data2/laser.npz'); gc=z['gcnt']
g=np.where(gc>0,z['gsum']/np.maximum(gc,1),np.nan).astype(np.float32)
g=g[tuple(ndi.distance_transform_edt(np.isnan(g),return_distances=False,return_indices=True))]
zm=z['zmax']; nd=np.where(zm>-900,zm-g,0).clip(0,60)
r=np.load('found/ret.npz'); one=r['one'].astype(np.float32); mu=r['multi'].astype(np.float32)
H,Wd=nd.shape
W=json.load(open('/home/user/lahall-walkabout/world.json'))
bm=np.zeros((H,Wd),np.uint8)
for b in W['buildings']:
    p=np.array(b['p'],np.float64).reshape(-1,2)/10+[XW+M,ZW+M]
    cv2.fillPoly(bm,[np.round(p).astype(np.int32)],1)
bm0=bm>0; bm=cv2.dilate(bm,np.ones((3,3),np.uint8))>0
veg=cv2.imread('lean/veg.png',0); vs=0.96
jj,ii=np.mgrid[0:H,0:Wd]; vx=((ii+.5-XW-M+1916)/vs).astype(int).clip(0,veg.shape[1]-1); vz=((jj+.5-ZW-M+1716)/vs).astype(int).clip(0,veg.shape[0]-1)
vg=veg[vz,vx]>127
# solid: one hit per pulse, smoothed over 3x3
k=np.ones((3,3),np.float32)
frac=cv2.filter2D(one,-1,k)/(cv2.filter2D(one+mu,-1,k)+1e-3)
# roughness: residual of zmax against 3x3 median
rough=np.abs(nd-ndi.median_filter(nd,5))
cand=(nd>2.0)&(nd<30)&(frac>0.75)&(rough<0.8)&~bm
cand=cv2.morphologyEx(cv2.morphologyEx(cand.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
lab,n=ndi.label(cand)
out=[]
for i,sl in enumerate(ndi.find_objects(lab),1):
    m=lab[sl]==i; a=int(m.sum())
    if a<25: continue
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); c=max(cs,key=cv2.contourArea)
    (cx,cy),(w,h),ang=cv2.minAreaRect(c)
    if min(w,h)<3: continue
    fill=a/max(1,(w+1)*(h+1))
    v=nd[sl][m]
    x=cx+sl[1].start+.5-XW-M; zc=cy+sl[0].start+.5-ZW-M
    if abs(x)>XW-5 or abs(zc)>ZW-5: continue
    ring=[[round(float(px+sl[1].start+.5-XW-M),1),round(float(py+sl[0].start+.5-ZW-M),1)] for px,py in cv2.approxPolyDP(c,1.2,True)[:,0]]
    box=[[round(float(px+sl[1].start+.5-XW-M),1),round(float(py+sl[0].start+.5-ZW-M),1)] for px,py in cv2.boxPoints(((cx,cy),(w+1,h+1),ang))]
    vshare=float(vg[sl][m].mean()); near=float(cv2.dilate(m.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)[bm0[sl]].sum()) if bm0[sl].any() else 0
    out.append(dict(ring=ring,box=box,veg=round(vshare,2),near=near,x=round(x,1),z=round(zc,1),w=round(w+1,1),h=round(h+1,1),ang=round(ang,1),a=a,fill=round(fill,2),med=round(float(np.median(v)),1),p10=round(float(np.percentile(v,10)),1),p90=round(float(np.percentile(v,90)),1)))
json.dump(out,open('found/cand.json','w'))
print(len(out)); A=np.array([o['a'] for o in out]); print(np.histogram(A,[20,30,40,60,100,200,500,5000]))
print(np.histogram([o['fill'] for o in out],[0,.4,.5,.6,.7,.8,1.5]))
near=[o for o in out if abs(o['x']+300)<40 and abs(o['z']+400)<40]; print(near)
