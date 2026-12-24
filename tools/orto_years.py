"""Older aerial photos for the "Past" view: cuts each year's mosaic (from orto.py with OCOLL set, at 0.64 m) into one small
picture of everything and squares on the same grid as today's coarsest level, and lists the years in the photo's meta.json.
usage: orto_years.py dir-with-YEAR.npy docs/orto"""
import sys, os, json, glob, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
src,out=sys.argv[1],sys.argv[2]; XW,ZW,PX=1900,1700,1024
meta=json.load(open(out+'/meta.json')); years=[]
lut=(255*np.power(np.arange(256)/255,0.8)).round().astype(np.uint8)
for f in sorted(glob.glob(src+'/[12][0-9][0-9][0-9].npy')):
    y=int(os.path.basename(f)[:4]); m=json.load(open(f.replace('.npy','.json'))); a=np.load(f,mmap_mode='r'); res=m['res']; assert res==meta['levels'][0]['res']
    i0=int(round((-XW-m['x0'])/res)); j0=int(round((-ZW-m['z0'])/res)); w=int(round(2*XW/res))//16*16; h=int(round(2*ZW/res))//16*16
    v=np.asarray(a[j0:j0+h,i0:i0+w]); grey=bool((v[::7,::7,0]==v[::7,::7,1]).all())
    if v.mean()<100: v=lut[v]                      # the darker years get the same lift as today's photo
    im=Image.fromarray(v[:,:,0] if grey else v); d=f'{out}/y{y}'; os.makedirs(d,exist_ok=True)
    for g in glob.glob(d+'/*.jpg'): os.remove(g)
    im.resize((w//4,h//4),Image.LANCZOS).save(d+'/base.jpg',quality=78,optimize=True,progressive=True); tot=os.path.getsize(d+'/base.jpg')
    for j in range(-(-h//PX)):
        for i in range(-(-w//PX)):
            p=f'{d}/a_{i}_{j}.jpg'; im.crop((i*PX,j*PX,min(w,(i+1)*PX),min(h,(j+1)*PX))).save(p,quality=76,optimize=True,progressive=True); tot+=os.path.getsize(p)
    exact=not m['date'].endswith('-01-01'); years.append({'y':y,'date':m['date'] if exact else str(y),'grey':grey}); print(y,'grey' if grey else 'colour',tot,'bytes')
meta['years']=years; json.dump(meta,open(out+'/meta.json','w'))
