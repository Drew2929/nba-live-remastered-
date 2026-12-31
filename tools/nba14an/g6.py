"""Dribbles: the piece of LIVE 18's move, from bounce to bounce, that goes LIVE 14's way with the ball in step."""
from g5 import *
def ballc(c): return c.by['BallEffectorAux.t']
def winb(x,y):
    p,q=feat(x),feat(y); a,b=len(p),len(q); u=local(x); T=y.by['AITrajectory.t']; Q=y.by['AITrajectory.q']*np.array([-1,-1,-1,1]); ya=yawt(x)[-1]-yawt(x)[0]; yw=yawt(y); way=np.linalg.norm(np.diff(u,axis=0),axis=1).sum(); best=None; hx=ballc(x)[:,1]; H=ballc(y)[:,1]; R=collections.Counter()
    S=np.degrees(2*np.arccos(np.clip(abs((p[0][None]*q).sum(-1)),0,1))).mean(1); E=np.degrees(2*np.arccos(np.clip(abs((p[-1][None]*q).sum(-1)),0,1))).mean(1)
    for s in range(0,max(1,b-int(a/1.35)+1)):
        for e in range(s+int(np.ceil(a/1.35)),min(b,s+int(a*1.2))+1):
            far=np.linalg.norm(u[-1]-qr(Q[s][None],(T[e-1]-T[s])[None])[0]); turn=abs(ya-(yw[e-1]-yw[s]))%360; turn=min(turn,360-turn)
            if turn>25: R['turn']+=1; continue
            if far>max(1.5,.25*way): R['way']+=1; continue
            if S[s]>34 or E[e-1]>30: R['pose']+=1; continue
            h=at(H[s:e],a); k=np.corrcoef(h,hx)[0,1]; rm=np.sqrt(((h-hx)**2).mean())
            if k<.8 or rm>.7: R['ball']+=1; continue
            c=S[s]+E[e-1]+far*4+turn*.5+40*abs(np.log((e-s)/a))+60*(1-k)
            if best is None or c<best[0]: best=(c,s,e,round(S[s]),round(E[e-1]),round(float(far),1),round(float(turn)),round(float(k),2))
    return best,R
if __name__=='__main__':
    out=[]; why=collections.Counter(); old={f[0] for f in pickle.load(open('fits.pk','rb'))}|set(pickle.load(open('batch2.pk','rb'))); N=0
    for n,m,d,s,a,b in pickle.load(open('cmp.pk','rb')):
        if not n.startswith('PhysDrb') or d<4 or n in old: continue
        N+=1; x,y=clip(D4[A14[n][0][0]],A),clip(D8[B18[m][0][0]],B)
        if 'BallEffectorAux.t' not in x.by or 'BallEffectorAux.t' not in y.by: why['no ball']+=1; continue
        r,R=winb(x,y)
        if r is None: why['none: '+(R.most_common(1)[0][0] if R else 'too short')]+=1; continue
        why['FIT']+=1; out.append((n,m,a,b)+r[1:]+(round(d),))
    print(N,why); print(collections.Counter('_'.join(o[0].split('_')[:3]) for o in out).most_common(40)); pickle.dump(out,open('fits4.pk','wb'))
    for o in out[::4]: print(o)
