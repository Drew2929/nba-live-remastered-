import sys; sys.path[:0]=['/home/claude/live14/tools/nba14_assets']
import numpy as np, gnf, garment
from ea import entries,unchunk
from neckline import Curve
from collections import Counter,defaultdict
from PIL import Image
def uni(f): b=open(f,'rb').read(); return b,{n:(o,s) for n,o,s in entries(b)}
def pic(b,E,e): n=next(k for k in E if k.endswith(e)); o,s=E[n]; return n,np.asarray(gnf.load(unchunk(b[o:o+s]))[0]).astype('f4').copy()
def order(w,l):
    c=Counter(tuple(sorted(e)) for t in w for e in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); S=set(l); nb=defaultdict(list)
    for (a,b),n in c.items():
        if n==1 and a in S and b in S: nb[a].append(b); nb[b].append(a)
    r=[l[0]]; seen={l[0]}
    while True:
        n=[x for x in nb[r[-1]] if x not in seen]
        if not n: return np.array(r)
        r.append(n[0]); seen.add(n[0])
class Mesh:
    def __init__(s,f,W=2048,H=4096):
        s.P,s.N,s.t,s.T=garment.load(f); i,inv,w=garment.weld(s.P,s.T); s.W,s.H=W,H
        s.L=[s.P[i][order(w,l)] for l in garment.loops(w)[:6]]
        s.arms=[l for l in s.L if abs(l.mean(0)[0])>.3 and l.mean(0)[1]>4]
        s.tri,s.wv=garment.raster(s.t,s.T,W,H); y,x=np.where(s.tri>=0); q=s.T[s.tri[y,x]]; v=s.wv[y,x]; w3=np.c_[1-v.sum(1),v]
        s.y,s.x=y,x; s.p=(s.P[q]*w3[...,None]).sum(1); s.n=(s.N[q]*w3[...,None]).sum(1)
if __name__=='__main__':
    for f in ('crew','vneck','wishbone','bracket','rockets','vneckl'):
        m=Mesh(f'sh/m/jersey_{f}_avg_lod0_model.mcd',256,512); print(f,len(m.P),[(len(l),l.mean(0).round(2).tolist(),np.ptp(l,axis=0).round(2).tolist()) for l in m.L],len(m.arms))
    z=np.load('sh/maps8.npz'); print(z.files)
