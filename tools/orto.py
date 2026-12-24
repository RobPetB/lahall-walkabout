"""Lantmäteriet orthophoto (2025, 0.16 m, EPSG:3006) -> one mosaic on the local grid, saved as orto.npy (uint8 RGB).
Reads the cloud-optimised files over HTTP at an overview level, so only what is needed is downloaded.
usage: orto.py out.npy [metres per pixel, default 0.64]   env OBANDS=4 for infrared, OCOLL for another collection (older years), OXW/OZW for another half-extent"""
import sys, os, json, urllib.request, numpy as np, rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
out=sys.argv[1]; RES=float(sys.argv[2]) if len(sys.argv)>2 else 0.64
XW,ZW,PAD=int(os.environ.get('OXW',1900)),int(os.environ.get('OZW',1700)),16
BANDS=[int(v) for v in os.environ.get('OBANDS','1,2,3').split(',')]; NB=len(BANDS)   # 4 is near infrared
LAT0,LON0,MX,MZ=59.4240,18.0741,56770,111403
COLL=os.environ.get('OCOLL','orto-o2-2025')   # an older year, e.g. orto-historiska-1940-1959: black and white photos fill all three channels
cx=[-XW-PAD,XW+PAD]; cz=[-ZW-PAD,ZW+PAD]
bb=f"{LON0+cx[0]/MX},{LAT0-cz[1]/MZ},{LON0+cx[1]/MX},{LAT0-cz[0]/MZ}"
items=json.load(urllib.request.urlopen(f"https://api.lantmateriet.se/stac-bild/v1/search?collections={COLL}&bbox={bb}&limit=200"))['features']
ENV=dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='5',GDAL_HTTP_RETRY_DELAY='3',GDAL_CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt')
with rasterio.Env(**ENV):
    with rasterio.open('/vsicurl/'+items[0]['assets']['data']['href']) as s: CRS=s.crs   # the older years are on the RT90 grid
T=Transformer.from_crs(4326,CRS,always_xy=True)
E_,N_=T.transform([LON0+x/MX for x in cx for _ in cz],[LAT0-z/MZ for _ in cx for z in cz])
e0,e1,n0,n1=min(E_)-5,max(E_)+5,min(N_)-5,max(N_)+5
W_,H_=int((e1-e0)/RES)+1,int((n1-n0)/RES)+1
mos=np.lib.format.open_memmap(out+'.tmp',mode='w+',dtype=np.uint8,shape=(NB,H_,W_))   # on disk: the finest level does not fit in memory twice
with rasterio.Env(**ENV):
    for f in items:
        with rasterio.open('/vsicurl/'+f['assets']['data']['href']) as s:
            b=s.bounds; a0,a1,b0,b1=max(e0,b.left),min(e1,b.right),max(n0,b.bottom),min(n1,b.top)
            if a1<=a0 or b1<=b0: continue
            c0,c1=int(round((a0-e0)/RES)),int(round((a1-e0)/RES)); r0,r1=int(round((n1-b1)/RES)),int(round((n1-b0)/RES))
            mos[:,r0:r1,c0:c1]=s.read(BANDS if s.count>=max(BANDS) else [1]*NB,window=from_bounds(a0,b0,a1,b1,s.transform),out_shape=(NB,r1-r0,c1-c0),resampling=rasterio.enums.Resampling.average)
            print(f['id'],(r1-r0,c1-c0),file=sys.stderr)
# onto the local grid (x east, z south), which is turned a few degrees from the national grid
xs=np.arange(cx[0],cx[1],RES)+RES/2; zs=np.arange(cz[0],cz[1],RES)+RES/2
res=np.lib.format.open_memmap(out,mode='w+',dtype=np.uint8,shape=(len(zs),len(xs),NB))
for j0 in range(0,len(zs),512):
    X,Z=np.meshgrid(xs,zs[j0:j0+512]); E2,N2=T.transform(LON0+X/MX,LAT0-Z/MZ)
    col=(E2-e0)/RES-0.5; row=(n1-N2)/RES-0.5
    c=np.clip(np.floor(col).astype(int),0,W_-2); r=np.clip(np.floor(row).astype(int),0,H_-2); fc=np.clip(col-c,0,1)[None]; fr=np.clip(row-r,0,1)[None]
    v=mos[:,r,c]*(1-fc)*(1-fr)+mos[:,r,c+1]*fc*(1-fr)+mos[:,r+1,c]*(1-fc)*fr+mos[:,r+1,c+1]*fc*fr
    res[j0:j0+512]=np.moveaxis(v,0,2).round().astype(np.uint8)
res.flush(); os.remove(out+'.tmp'); json.dump({'x0':cx[0],'z0':cz[0],'res':RES,'w':len(xs),'h':len(zs),'date':items[0]['properties']['datetime'][:10]},open(out.replace('.npy','.json'),'w'))
print(res.shape,'empty',float((res.sum(2)==0).mean()),file=sys.stderr)
