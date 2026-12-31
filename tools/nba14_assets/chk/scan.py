"""scan.py <folder> <part> <of>: models whose weights, points or bones make no sense."""
import sys,os,re,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ea import *; from mcd import Model
d,part,of=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); L=sorted(f for f in os.listdir(d) if f.lower().endswith('.big'))
np.seterr(all='ignore'); n=0
for f in L[part::of]:
    b=open(d+'/'+f,'rb').read(); seen={}
    for nm,o,s in entries(b):
        if not nm.lower().endswith('.mcd'): continue
        n+=1; raw=b[o:o+s]; h=hash(raw)
        if h in seen: 
            if seen[h]: print('BAD',f,nm,seen[h])
            continue
        seen[h]=''
        try:
            x=unchunk(raw); m=Model(x); r=[]
            for k in range(len(m.index)):
                t=m.tris(k); a=m.arrays(k); 
                if not len(t) or (t==0).all(): continue
                u=np.unique(t); p=a['p0'][:,:3].astype('f8')
                if u.max()>=len(p): r.append(f'{k}: triangles past the points'); continue
                p=p[u]
                if not np.isfinite(p).all() or abs(p).max()>9: r.append(f'{k}: points {p.min(0)} {p.max(0)}')
                if 'w0' in a and 'i0' in a:
                    w=a['w0'][u].astype('f8'); w=w/(255 if a['w0'].dtype=='u1' else 1); q=abs(w.sum(1)-1)
                    c=int((~(q<.03)).sum())
                    if c: r.append(f'{k}: weights wrong at {c} of {len(u)}')
                    i=a['i0'][u][w>.001]
                    if not c and len(i) and i.max()>199: r.append(f'{k}: bone {i.max()}')
                e=p.max(0)-p.min(0); q=a['p0'][:,:3].astype('f8')[t]; l=np.linalg.norm(q-np.roll(q,1,1),axis=2).max()
                if l>1.2: r.append(f'{k}: edge {l:.2f} ft')
            seen[h]='; '.join(r)
        except Exception as e: seen[h]=f'{type(e).__name__} {e}'
        if seen[h]: print('BAD',f,nm,seen[h])
print('looked at',n,'models,',len(L[part::of]),'archives')
