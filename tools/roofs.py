"""Roof colour for every building, read off the orthophoto: the median colour inside the outline, pulled in a metre so that
walls and gardens stay out of it. Roofs hidden under trees (the colour comes out green) are left to the page to guess.
usage: roofs.py orto32.npy data2/  -> data2/roofs.json  {building id: 'rrggbb'}"""
import sys, json, math, colorsys, numpy as np
from shapely.geometry import shape
from shapely.ops import transform
from shapely import contains_xy
src,D=sys.argv[1],sys.argv[2]
m=json.load(open(src.replace('.npy','.json'))); a=np.load(src,mmap_mode='r'); res=m['res']; x0,z0=m['x0'],m['z0']
LAT0,LON0,MX,MZ=59.4240,18.0741,56770.0,111403.0
lut=255*np.power(np.arange(256)/255,0.8)
out={}; n=0; green=0
for f in json.load(open(D+'building.json'))['features']:
    g=transform(lambda x,y,z=None:((x-LON0)*MX,-(y-LAT0)*MZ),shape(f['geometry']))
    if not g.is_valid: g=g.buffer(0)
    if g.is_empty or g.area<12: continue
    q=g.buffer(-1.0)
    if q.is_empty or q.area<8: q=g
    bx0,bz0,bx1,bz1=q.bounds
    i0,i1,j0,j1=int((bx0-x0)/res),int((bx1-x0)/res)+1,int((bz0-z0)/res),int((bz1-z0)/res)+1
    if i0<0 or j0<0 or i1>a.shape[1] or j1>a.shape[0]: continue
    X,Z=np.meshgrid(x0+(np.arange(i0,i1)+.5)*res,z0+(np.arange(j0,j1)+.5)*res)
    px=np.asarray(a[j0:j1,i0:i1])[contains_xy(q,X,Z)]
    if len(px)<12: continue
    n+=1
    # the sunlit half of the roof says more about its colour than the half in shade
    lum=px.sum(1); px=px[lum>=np.percentile(lum,35)]
    r,g_,b=[float(lut[int(v)])/255 for v in np.median(px,axis=0)]
    h,l,s=colorsys.rgb_to_hls(r,g_,b)
    if 0.17<h<0.47 and s>0.12: green+=1; continue        # leaves, not roof
    l=min(0.74,max(0.16,l)); s=min(0.6,s*1.15)
    r,g_,b=colorsys.hls_to_rgb(h,l,s)
    out[f['properties']['id']]='%02x%02x%02x'%(round(r*255),round(g_*255),round(b*255))
json.dump(out,open(D+'roofs.json','w'),separators=(',',':'))
print('buildings read',n,'with a roof colour',len(out),'under leaves',green)
