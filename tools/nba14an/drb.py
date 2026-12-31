"""drb.py: the dribble bumps of 14 and 18: how the ball carrier (P01) goes in and comes out, ft/s"""
import glob,re; from cache import *; import cmpc; from cmpc import A,B,clip; import numpy as np
P=re.compile(sys.argv[1] if len(sys.argv)>1 else 'dribbleBump',re.I); R={}
A14,B18=cmpc.A14,cmpc.B18
def load(files,T,G):
    w={v[0][0]:n for n,v in T.items() if P.search(n)}; out={}
    for f in files:
        for k,r in recs(f):
            if k in w and w[k] not in out: out[w[k]]=clip(one(r,G),G)
    return out
R14=load([U+'x14/common_clip.cba',U+'x14/common.cba'],A14,A); R18=load(sorted(glob.glob(U+'x18/common_clip*.cba')),B18,B)
pickle.dump({g:{n:{k:v for k,v in c.__dict__.items() if k!='G'} for n,c in R.items()} for g,R in((14,R14),(18,R18))},open(sys.argv[2] if len(sys.argv)>2 else 'drb.pk','wb'))
for g,R in((14,R14),(18,R18)):
    for n,c in sorted(R.items()):
        t=c.by.get('AITrajectory.t'); 
        if t is None or len(t)<8: print(g,n,'no way',sorted(c.by)[:3]); continue
        v=np.linalg.norm(np.diff(t[:,[0,2]],axis=0),axis=1)*30; k=max(3,len(v)//10)
        print(g,'%-62s %3d pics  in %5.1f  slowest %5.1f  out %5.1f  way %5.1f ft'%(n[:62],len(t),v[:k].mean(),np.convolve(v,np.ones(3)/3,'valid').min(),v[-k:].mean(),np.linalg.norm(t[-1,[0,2]]-t[0,[0,2]])))
