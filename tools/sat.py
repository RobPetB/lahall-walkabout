"""Sentinel-2 true colour as a ground tint: reprojects a window of a TCI scene onto the local grid and writes data2/sat.json.
Input is s2/tci.npz (window of the scene, its affine transform in EPSG:32634). Contains modified Copernicus Sentinel data 2025."""
import numpy as np, json, base64, io, sys
from pyproj import Transformer
from PIL import Image, ImageFilter
src=sys.argv[1]; out=sys.argv[2]
XW,ZW,STEP=1900,1700,10
LAT0,LON0,MX,MZ=59.4240,18.0741,56770,111403
z=np.load(src); a=z['a'].astype(np.float32); t=z['tr']   # a,b,c,d,e,f: x=a*col+b*row+c, y=d*col+e*row+f
xs=np.arange(-XW-40,XW+40,STEP)+STEP/2; zs=np.arange(-ZW-40,ZW+40,STEP)+STEP/2
X,Z=np.meshgrid(xs,zs)
E_,N_=Transformer.from_crs(4326,32634,always_xy=True).transform(LON0+X/MX,LAT0-Z/MZ)
col=(E_-t[2])/t[0]-0.5; row=(N_-t[5])/t[4]-0.5
c0=np.clip(np.floor(col).astype(int),0,a.shape[2]-2); r0=np.clip(np.floor(row).astype(int),0,a.shape[1]-2)
fc=np.clip(col-c0,0,1); fr=np.clip(row-r0,0,1)
v=(a[:,r0,c0]*(1-fc)*(1-fr)+a[:,r0,c0+1]*fc*(1-fr)+a[:,r0+1,c0]*(1-fc)*fr+a[:,r0+1,c0+1]*fc*fr)
v=255*np.power(np.clip(v,0,255)/255,0.55)          # the scene is dark as delivered; lift it to the page's daylight
im=Image.fromarray(np.moveaxis(v,0,2).round().astype(np.uint8))
b=io.BytesIO(); im.save(b,'JPEG',quality=82); im.save(out.replace('.json','.png'))
json.dump({'x0':-XW-40,'z0':-ZW-40,'w':len(xs)*STEP,'h':len(zs)*STEP,'date':str(z['name'])[10:18],'img':'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()},open(out,'w'))
print(im.size,len(b.getvalue()),'bytes')
