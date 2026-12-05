import json,numpy as np,cv2
from scipy import ndimage as ndi
from shapely.geometry import Polygon
from shapely.ops import unary_union
XW,ZW,M=1900,1700,60
ACC={0:'industrial',4:'apartments',8:'apartments',6:'industrial',9:'house',13:'commercial',16:'commercial',18:'house',19:'house',25:'house',28:'house',29:'house',30:'house',31:'garage',35:'house',44:'house',45:'house',50:'shed',59:'house',64:'house'}
C=json.load(open('found/cand.json'))
z=np.load('/home/user/lahall-walkabout/data2/laser.npz'); gc=z['gcnt']
g=np.where(gc>0,z['gsum']/np.maximum(gc,1),np.nan).astype(np.float32)
g=g[tuple(ndi.distance_transform_edt(np.isnan(g),return_distances=False,return_indices=True))]
zm=z['zmax']; nd=np.where(zm>-900,zm-g,0).clip(0,60)
r=np.load('found/ret.npz'); one=r['one'].astype(np.float32); mu=r['multi'].astype(np.float32)
k=np.ones((3,3),np.float32); frac=cv2.filter2D(one,-1,k)/(cv2.filter2D(one+mu,-1,k)+1e-3)
H,Wd=nd.shape
W=json.load(open('found/world.before.json'))      # a world built WITHOUT found.json, or the finds cancel themselves
bm=np.zeros((H,Wd),np.uint8); ex=[]
for b in W['buildings']:
    p=np.array(b['p'],np.float64).reshape(-1,2)/10; ex.append(Polygon(p))
    cv2.fillPoly(bm,[np.round(p+[XW+M,ZW+M]).astype(np.int32)],1)
exu=unary_union([e.buffer(0) for e in ex])
out=[]
for i,cl in ACC.items():
    o=C[i]; seed=np.zeros((H,Wd),np.uint8)
    cv2.fillPoly(seed,[np.round(np.array(o['ring'])+[XW+M-.5,ZW+M-.5]).astype(np.int32)],1)
    ys,xs=np.nonzero(seed); P=8; y0,y1,x0,x1=ys.min()-P,ys.max()+P+1,xs.min()-P,xs.max()+P+1
    sd=seed[y0:y1,x0:x1]; n=nd[y0:y1,x0:x1]; med=o['med']
    ok=(n>max(2.0,0.55*med))&(n<med*1.8+3)&(frac[y0:y1,x0:x1]>0.6)&(bm[y0:y1,x0:x1]==0)
    ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))|sd
    reach=cv2.dilate(sd,np.ones((9,9),np.uint8)); ok&=reach
    lab,_=ndi.label(ok); ids=np.unique(lab[sd>0]); m=np.isin(lab,ids[ids>0])
    m=ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)))
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); c=max(cs,key=cv2.contourArea)
    (cx,cy),(w,h),ang=cv2.minAreaRect(c); a=int(m.sum()); fill=a/((w+1)*(h+1))
    off=np.array([x0+.5-XW-M,y0+.5-ZW-M])
    if fill>=0.7: ring=cv2.boxPoints(((cx,cy),(w+1,h+1),ang))+off; pg=Polygon(ring)
    else: pg=Polygon(cv2.approxPolyDP(c,1.0,True)[:,0]+off).buffer(0.5,join_style=2).simplify(0.7)
    pg=pg.difference(exu.buffer(0.3))
    if pg.geom_type!='Polygon': pg=max(pg.geoms,key=lambda q:q.area)
    out.append((i,cl,pg,round(fill,2)))
# two finds of the same building: keep the larger
keep=[]
for t in sorted(out,key=lambda t:-t[2].area):
    if all(t[2].intersection(u[2]).area<0.3*t[2].area for u in keep): keep.append(t)
    else: print('dup',t[0])
fin=[]
for i,cl,pg,f in keep:
    if cl in('house','garage','shed'): pg=pg.buffer(0.7,join_style=2)      # the scan's mask stops short of the eaves
    for u in fin: pg=pg.difference(u[2].buffer(0.2))
    pg=pg.difference(exu.buffer(0.3))
    if pg.geom_type!='Polygon': pg=max(pg.geoms,key=lambda q:q.area)
    fin.append((i,cl,pg.simplify(0.4),f))
keep=fin
res=[{'note':'laser%d'%i,'class':cl,'ring':[round(v,1) for xy in list(pg.exterior.coords)[:-1] for v in xy],**({'h':13.3} if i==4 else {})} for i,cl,pg,f in keep]
json.dump(res,open('found/found.json','w'),indent=0)
for i,cl,pg,f in keep: print(i,cl,round(pg.area),f,len(pg.exterior.coords)-1,[round(v) for v in pg.centroid.coords[0]])
