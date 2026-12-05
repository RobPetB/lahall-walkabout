"""How far each roof is pushed sideways in the aerial photograph. The photo is rectified to the ground, so anything
above the ground leans away from the point under the aircraft: a roof h metres up lands k*h metres off its footprint.
For every building the outline is slid over the photo to where the picture's edges fit it best; the answers are then
smoothed between neighbours, since k changes slowly across one exposure.
usage: lean.py world.json orto32.npy out.json   -> {building index: [dx, dz] in metres}"""
import sys, json, math, numpy as np, cv2
from scipy.spatial import cKDTree
W=json.load(open(sys.argv[1])); src=sys.argv[2]
m=json.load(open(src.replace('.npy','.json'))); a=np.load(src,mmap_mode='r'); res=m['res']; x0,z0=m['x0'],m['z0']
g=cv2.cvtColor(np.asarray(a),cv2.COLOR_RGB2GRAY).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),1.0)
G=cv2.magnitude(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1)); G=cv2.GaussianBlur(G,(0,0),1.2); del g
B=W['buildings']; raw={}
def border(P,step=0.3):
    out=[]
    for i in range(len(P)):
        ax,az=P[i]; bx,bz=P[(i+1)%len(P)]; n=max(1,int(math.hypot(bx-ax,bz-az)/step))
        for t in range(n): out.append((ax+(bx-ax)*t/n,az+(bz-az)*t/n))
    return np.array(out)
for i,b in enumerate(B):
    P=[(b['p'][k]/10,b['p'][k+1]/10) for k in range(0,len(b['p']),2)]; h=b['h']/10
    if h<2 or len(P)<3: continue
    pts=border(P); R=min(14,0.5*h+1.2); n=int(R/res)
    px=(pts[:,0]-x0)/res; pz=(pts[:,1]-z0)/res
    if px.min()-n<2 or pz.min()-n<2 or px.max()+n>G.shape[1]-2 or pz.max()+n>G.shape[0]-2: continue
    best=None; sc=np.zeros((2*n+1,2*n+1),np.float32)
    for dj in range(-n,n+1):
        for di in range(-n,n+1):
            if di*di+dj*dj>n*n: sc[dj+n,di+n]=np.nan; continue
            sc[dj+n,di+n]=G[(pz+dj).astype(int),(px+di).astype(int)].mean()
    j,k=np.unravel_index(np.nanargmax(sc),sc.shape); peak=sc[j,k]; med=np.nanmedian(sc); sd=np.nanstd(sc)+1e-6
    raw[i]=((k-n)*res,(j-n)*res,float((peak-med)/sd),h)
print('matched',len(raw),'of',len(B),file=sys.stderr)
ids=sorted(raw); C=np.array([[sum(B[i]['p'][0::2])/len(B[i]['p'])*0.2,sum(B[i]['p'][1::2])/len(B[i]['p'])*0.2] for i in ids])
K=np.array([[raw[i][0]/raw[i][3],raw[i][1]/raw[i][3]] for i in ids]); Q=np.array([raw[i][2] for i in ids]); H=np.array([raw[i][3] for i in ids])
good=(Q>2.0)&(H>=3.0); T=cKDTree(C[good]); Kg=K[good]
out={}; agree=0
for n_,i in enumerate(ids):
    d,ix=T.query(C[n_],k=min(25,good.sum()),distance_upper_bound=250); ix=ix[np.isfinite(d)]
    if len(ix)<4: continue
    km=np.median(Kg[ix],0)
    own=K[n_]; ok=(good[n_] and np.hypot(*(own-km))*H[n_]<1.5) or Q[n_]>3.2
    agree+=ok; k=own if ok else km
    out[str(i)]=[round(float(k[0]*H[n_]),2),round(float(k[1]*H[n_]),2)]
json.dump(out,open(sys.argv[3],'w'),separators=(',',':'))
json.dump({'C':C.tolist(),'K':K.tolist(),'Q':Q.tolist(),'H':H.tolist()},open(sys.argv[3].replace('.json','_raw.json'),'w'))
print('offsets',len(out),'own match kept',int(agree),'median |k|',float(np.median(np.hypot(Kg[:,0],Kg[:,1]))),file=sys.stderr)
