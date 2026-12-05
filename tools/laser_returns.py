import sys,glob,numpy as np,laspy
sys.path.insert(0,'/home/user/lahall-walkabout/tools')
from laser_grid import sweref_to_local,XW,ZW,M,W1,H1
one=np.zeros(W1*H1,np.int32); multi=np.zeros(W1*H1,np.int32)
for path in sorted(glob.glob('laz/*.laz')):
    with laspy.open(path) as fh:
        for pts in fh.chunk_iterator(3_000_000):
            x,z=sweref_to_local(np.asarray(pts.x),np.asarray(pts.y)); cl=np.asarray(pts.classification); nr=np.asarray(pts.number_of_returns)
            ix=np.floor(x+XW+M).astype(np.int64); iz=np.floor(z+ZW+M).astype(np.int64)
            m=(cl==1)&(ix>=0)&(ix<W1)&(iz>=0)&(iz<H1); idx=iz[m]*W1+ix[m]; s=nr[m]==1
            one+=np.bincount(idx[s],minlength=W1*H1).astype(np.int32); multi+=np.bincount(idx[~s],minlength=W1*H1).astype(np.int32)
    print(path,flush=True)
np.savez_compressed('found/ret.npz',one=one.reshape(H1,W1),multi=multi.reshape(H1,W1))
