"""Batch 2: screens whose two players change places in LIVE 18, and clips of another length by the piece of them that fits (or up to 25 % faster/slower)."""
from cmpc import *; from fk import qm,qr; import re,sys
def yawt(c): q=c.by['AITrajectory.q']; return np.degrees(np.unwrap(2*np.arctan2(q[:,1],q[:,3])))
def local(c):
    t=c.by['AITrajectory.t']; q=c.by['AITrajectory.q'][0]*np.array([-1,-1,-1,1]); return qr(np.tile(q,(len(t),1)),t-t[0])
def win(x,y):
    p,q=feat(x),feat(y); a,b=len(p),len(q); u=local(x); T=y.by['AITrajectory.t']; Q=y.by['AITrajectory.q']*np.array([-1,-1,-1,1]); ya=yawt(x)[-1]-yawt(x)[0]; yw=yawt(y); way=np.linalg.norm(np.diff(u,axis=0),axis=1).sum(); best=None
    S=np.degrees(2*np.arccos(np.clip(abs((p[0][None]*q).sum(-1)),0,1))).mean(1); E=np.degrees(2*np.arccos(np.clip(abs((p[-1][None]*q).sum(-1)),0,1))).mean(1)
    for s in range(0,max(1,b-int(a/1.25)+1)):
        if S[s]>28: continue
        for e in range(s+int(np.ceil(a/1.25)),min(b,s+int(a*1.25))+1):
            if E[e-1]>28: continue
            far=np.linalg.norm(u[-1]-qr(Q[s][None],(T[e-1]-T[s])[None])[0]); turn=abs(ya-(yw[e-1]-yw[s]))%360; turn=min(turn,360-turn)
            if far>max(1.0,.18*way) or turn>20: continue
            c=S[s]+E[e-1]+far*6+turn*.5+40*abs(np.log((e-s)/a))
            if best is None or c<best[0]: best=(c,s,e,round(S[s]),round(E[e-1]),round(float(far),1),round(float(turn)))
    return best
if __name__=='__main__':
    out=[]; why=collections.Counter(); old={f[0] for f in pickle.load(open('fits.pk','rb'))}
    W,L=pickle.load(open('rest1.pk','rb')); sw=lambda m:m.replace('P01','P0x').replace('P02','P01').replace('P0x','P02')
    for n,m in [(w[0],w[1]) for w in W]+[(l[0],l[1]) for l in L]:
        if n in old: continue
        x=clip(D4[A14[n][0][0]],A)
        for mm in ([m,sw(m)] if n.startswith('screen') and sw(m) in B18 else [m]):
            tag='sw' if mm!=m else ''; k=B18[mm][0][0]
            if k not in D8: why['not decoded '+tag]+=1; continue
            y=clip(D8[k],B)
            if feat(x) is None or feat(y) is None or 'AITrajectory.t' not in x.by or 'AITrajectory.t' not in y.by: why['no way '+tag]+=1; continue
            r=win(x,y)
            if r is None: why['none '+tag]+=1; continue
            why['FIT '+tag]+=1; out.append((n,mm,len(x.q),len(y.q))+r[1:]); break
    print(why); print(collections.Counter('_'.join(o[0].split('_')[:3]) for o in out).most_common(40)); pickle.dump(out,open('fits2.pk','wb'))
    for o in out[::7]: print(o)
