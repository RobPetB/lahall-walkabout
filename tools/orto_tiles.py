"""Cuts the orthophoto mosaic (orto.npy from orto.py, at 0.32 m) into what the page loads: one small picture of everything,
squares at 0.64 m for the ground seen from a distance, and squares at 0.32 m for the patch right around you.
usage: orto_tiles.py orto32.npy outdir"""
import sys, os, json, glob, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
for f in glob.glob(out+'/*.jpg'): os.remove(f)
m=json.load(open(src.replace('.npy','.json'))); a=np.load(src,mmap_mode='r'); res=m['res']
lut=(255*np.power(np.arange(256)/255,0.8)).round().astype(np.uint8)      # morning light in May: lift it a little
XW,ZW,PX=1900,1700,1024
i0=int(round((-XW-m['x0'])/res)); j0=int(round((-ZW-m['z0'])/res)); w=int(round(2*XW/res))//4*4; h=int(round(2*ZW/res))//4*4
full=Image.fromarray(lut[a[j0:j0+h,i0:i0+w]]); half=full.resize((w//2,h//2),Image.LANCZOS)
half.resize((w//8,h//8),Image.LANCZOS).save(out+'/base.jpg',quality=78,optimize=True,progressive=True)
levels=[]
for name,im,r,q in (('a',half,res*2,80),('b',full,res,78)):
    W_,H_=im.size; nx=-(-W_//PX); nz=-(-H_//PX); tot=0
    for j in range(nz):
        for i in range(nx):
            p=out+f'/{name}_{i}_{j}.jpg'; im.crop((i*PX,j*PX,min(W_,(i+1)*PX),min(H_,(j+1)*PX))).save(p,quality=q,optimize=True,progressive=True); tot+=os.path.getsize(p)
    levels.append({'p':name,'res':r,'span':PX*r,'nx':nx,'nz':nz}); print(name,nx*nz,'files',tot,'bytes')
meta={'x0':-XW,'z0':-ZW,'w':w*res,'h':h*res,'levels':levels,'date':m['date']}
json.dump(meta,open(out+'/meta.json','w')); print(meta,'base',os.path.getsize(out+'/base.jpg'))
