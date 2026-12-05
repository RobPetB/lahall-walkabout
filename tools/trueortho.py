"""Two things made from the lean of each roof (lean.py):
 1. the aerial photo with the leaning roofs painted out, so no roof lies on the ground beside its house;
 2. a roof atlas: every roof's own picture, cut from where it really is in the photo, packed into one image.
usage: trueortho.py world.json lean.json orto16.npy orto32.npy out16.npy atlas.jpg atlas.json"""
import sys, json, math, shutil, numpy as np, cv2
from shapely.geometry import Polygon
wj,lj,src16,src32,out16,atl,atlj=sys.argv[1:8]
W=json.load(open(wj)); B=W['buildings']; L=json.load(open(lj))
m16=json.load(open(src16.replace('.npy','.json'))); m32=json.load(open(src32.replace('.npy','.json')))
a32=np.load(src32,mmap_mode='r')
def poly(b): return [(b['p'][k]/10,b['p'][k+1]/10) for k in range(0,len(b['p']),2)]
# ---- 1. paint out the leaning roofs
import os
SKIP=os.environ.get('ATLAS_ONLY')   # the first half takes minutes; set this to redo only the atlas
if not SKIP: shutil.copyfile(src16,out16)
a=np.load(out16,mmap_mode='r+'); R=m16['res']; X0,Z0=m16['x0'],m16['z0']; done=0
for i,b in enumerate([] if SKIP else B):
    d=L.get(str(i))
    if not d or math.hypot(*d)<0.45: continue
    P=poly(b); g=Polygon(P); g=g if g.is_valid else g.buffer(0)
    S=Polygon([(x+d[0],z+d[1]) for x,z in P]); S=S if S.is_valid else S.buffer(0)
    roof=S.buffer(0.7); strip=roof.difference(g.buffer(-0.15))
    if strip.is_empty: continue
    bx0,bz0,bx1,bz1=roof.union(g).bounds; pad=6
    i0,i1,j0,j1=int((bx0-pad-X0)/R),int((bx1+pad-X0)/R)+1,int((bz0-pad-Z0)/R),int((bz1+pad-Z0)/R)+1
    if i0<0 or j0<0 or i1>a.shape[1] or j1>a.shape[0]: continue
    i1-=(i1-i0)%2; j1-=(j1-j0)%2
    crop=np.asarray(a[j0:j1,i0:i1]); h,w=crop.shape[:2]
    def mask(geom,scale):
        mk=np.zeros((h//scale,w//scale),np.uint8)
        for q in (geom.geoms if hasattr(geom,'geoms') else [geom]):
            if q.is_empty or q.geom_type!='Polygon': continue
            ring=lambda cs:(np.array([[(x-X0)/R-i0,(z-Z0)/R-j0] for x,z in cs])/scale).astype(np.int32)
            cv2.fillPoly(mk,[ring(q.exterior.coords)],255)
            for hole in q.interiors: cv2.fillPoly(mk,[ring(hole.coords)],0)     # the footprint itself: the model covers it
        return mk
    small=cv2.resize(crop,(w//2,h//2),interpolation=cv2.INTER_AREA)
    fill=cv2.inpaint(small,mask(roof.union(g),2),4,cv2.INPAINT_TELEA)
    fill=cv2.resize(fill,(w,h),interpolation=cv2.INTER_LINEAR)
    ms=cv2.GaussianBlur(mask(strip,1),(0,0),1.5).astype(np.float32)[...,None]/255
    a[j0:j1,i0:i1]=(crop*(1-ms)+fill*ms).round().astype(np.uint8); done+=1
a.flush(); print('roofs painted out',done,file=sys.stderr)
# ---- 2. the roof atlas
lut=(255*np.power(np.arange(256)/255,0.8)).round().astype(np.uint8); r32=m32['res']; x32,z32=m32['x0'],m32['z0']; PAD=0.7
rects=[]
for i,b in enumerate(B):
    P=poly(b); g=Polygon(P)
    if g.area<15 or str(i) not in L: continue
    (cx,cz),(w,h),ang=cv2.minAreaRect(np.array(P,np.float32)); t=math.radians(ang)
    rects.append([i,cx,cz,w+2*PAD,h+2*PAD,t])
for RES in (0.30,0.32,0.34,0.36,0.40,0.45):
    AW=4096; x=y=sh=0; ok=True; place={}
    for r in sorted(rects,key=lambda r:-r[4]):
        pw,ph=int(math.ceil(r[3]/RES))+2,int(math.ceil(r[4]/RES))+2
        if x+pw>AW: x=0; y+=sh; sh=0
        if y+ph>AW: ok=False; break
        place[r[0]]=(x,y,pw,ph); x+=pw; sh=max(sh,ph)
    if ok: break
AH=int(2**math.ceil(math.log2(y+sh)))
print('atlas at',RES,'m, rows used',y+sh,'of',AW,'roofs',len(place),file=sys.stderr)
A=np.zeros((AW,AW,3),np.uint8); meta={}
for i,cx,cz,w,h,t in rects:
    x,y,pw,ph=place[i]; d=L[str(i)]; c,s=math.cos(t),math.sin(t)
    ox,oz=cx-(w/2)*c+(h/2)*s, cz-(w/2)*s-(h/2)*c         # world position of the rectangle's corner; e1=(c,s), e2=(-s,c)
    # atlas pixel (u,v) -> world -> leaning position in the photo -> photo pixel
    M=np.array([[c*RES/r32,-s*RES/r32,(ox+d[0]-x32)/r32-0.5-(c-s)*RES/r32],[s*RES/r32,c*RES/r32,(oz+d[1]-z32)/r32-0.5-(s+c)*RES/r32]],np.float64)
    u0,v0=x+1,y+1; M[:,2]-=M[:,0]*x+M[:,1]*y  # the tile starts one pixel in from (x,y)
    j0=int(max(0,min(oz+d[1]-60,oz+d[1])-z32)/r32); # (crop the source for speed)
    sx0,sz0=int((cx+d[0]-x32)/r32-(w+h)/r32)-4,int((cz+d[1]-z32)/r32-(w+h)/r32)-4; sx1,sz1=sx0+int(2*(w+h)/r32)+8,sz0+int(2*(w+h)/r32)+8
    sx0,sz0=max(0,sx0),max(0,sz0); src=np.asarray(a32[sz0:sz1,sx0:sx1]); M2=M.copy(); M2[:,2]-=[sx0,sz0]
    tile=cv2.warpAffine(src,M2,(x+pw,y+ph),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)[y:y+ph,x:x+pw]
    A[y:y+ph,x:x+pw]=lut[tile]
    meta[str(i)]=[round(ox*10),round(oz*10),round(t*1000),u0,v0]
cv2.imwrite(atl,cv2.cvtColor(A[:AH],cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,86])
json.dump({'res':RES,'w':AW,'h':AH,'n':len(B),'r':meta},open(atlj,'w'),separators=(',',':'))
