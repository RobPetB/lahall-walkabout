"""Lifts the shadows that are baked into the aerial photo, where they fall on hard ground (streets, drives, yards), and
writes a map of what is green. The photo was taken one May morning; its shadows otherwise lie the same way whatever
hour the page is set to. Leaves are told from everything else by the near-infrared band, which plants reflect strongly.
Shadows on grass and inside tree crowns are left alone: lifting them flattens the woods.
usage: shade.py photo16.npy nir32.npy veg.png      (photo16 is changed in place)"""
import sys, json, numpy as np, cv2
src,nirp,vegp=sys.argv[1:4]
a=np.load(src,mmap_mode='r+'); n=np.load(nirp,mmap_mode='r'); m=json.load(open(src.replace('c.npy','.npy').replace('.npy','.json')))
H,Wd=a.shape[:2]; STEP=2048; PADR=32; GAIN=np.array([1.4,1.36,1.27],np.float32)
vegsmall=np.zeros((H//6+1,Wd//6+1),np.uint8)      # about a metre a pixel
for j0 in range(0,H,STEP):
    ja,jb=max(0,j0-PADR),min(H,j0+STEP+PADR)
    rgb=np.asarray(a[ja:jb]).astype(np.float32)
    nir=cv2.resize(np.asarray(n[ja//2:(jb+1)//2,:,0]).astype(np.float32),(Wd,jb-ja),interpolation=cv2.INTER_LINEAR)
    ndvi=(nir-rgb[...,0])/(nir+rgb[...,0]+1e-3); veg=np.clip((ndvi-0.02)/0.14,0,1)
    I=cv2.GaussianBlur(rgb.mean(2),(0,0),1.5)
    sh=np.clip((66-I)/22,0,1)*(1-veg); sh=cv2.GaussianBlur(sh,(0,0),4.0)[...,None]
    out=np.clip(rgb*(1+sh*(GAIN-1)),0,255)
    a[j0:min(H,j0+STEP)]=out[j0-ja:j0-ja+min(STEP,H-j0)].round().astype(np.uint8)
    v=cv2.resize(veg[j0-ja:j0-ja+min(STEP,H-j0)],None,fx=1/6,fy=1/6,interpolation=cv2.INTER_AREA); vegsmall[j0//6:j0//6+v.shape[0],:v.shape[1]]=(v*255).astype(np.uint8)
a.flush(); cv2.imwrite(vegp,vegsmall); print('done',vegsmall.shape,'green share',float((vegsmall>127).mean()),file=sys.stderr)
