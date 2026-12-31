"""Put a LIVE 18 movement into a LIVE 14 clip: same body, LIVE 14's channels, LIVE 14's length and moment of release."""
import pickle; from fk import *; from learn_util import logq, FN
LE=pickle.load(open('learn.pk','rb')); PALM={'Left':np.array([.42,.08,.37]),'Right':np.array([.42,.08,-.37])}
CJ=np.array([-1,-1,-1,1.])
def hands_in_hips(c):
    if 'Hips' not in getattr(c,'P',{}): fk(c)
    r={}
    for s in('Left','Right'): r[s+'HandAux.t']=qr(c.Q['Hips']*CJ,c.P[s+'Hand']-c.P['Hips']); r[s+'HandAux.q']=qm(c.Q['Hips']*CJ,c.Q[s+'Hand'])
    return r
def full18(c):
    """all of LIVE 14's channels, by name, for a LIVE 18 clip"""
    r=dict((k,v) for k,v in c.by.items() if isinstance(k,str)); r.update(hands_in_hips(c)); F=len(c.q)
    for s in('Left','Right'):
        r[s+'BallAux.weight']=np.linalg.norm(r[s+'PalmAux.t']-PALM[s],axis=1); r[s+'BallAux.q']=np.tile([0,0,0,1.],(F,1))
        n,M,f=LE['fing_'+s[0].lower()]
        if all(k in c.by for k in n):
            Y=np.hstack([np.hstack([logq(c.by[k]) for k in n]),np.ones((F,1))])@M
            for i,k in enumerate(f): r[k.split('.')[1]]=np.clip(Y[:,i],-1.6,1.6)
    r['BallEffectorAux.weight']=r['BallEffectorAux.t'][:,1]
    return r
def leaves(w,start=0):
    """the picture in which the ball has left the hand for good"""
    i=len(w)-1; m=int(np.argmax(w)); i=m
    while i>start and w[i]>.35: i-=1
    return i
def ease(n): t=np.linspace(0,1,n+2)[1:-1]; return t*t*(3-2*t)
def mixq(a,b,w):
    b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b); q=a+(b-a)*w[:,None]; return q/np.linalg.norm(q,axis=-1,keepdims=True)
def fit(c14,c18,shift,blend_in=0,tail=12):
    """LIVE 18's pictures shift.. in place of LIVE 14's 0..; where LIVE 18 has no more, LIVE 14's own end follows, mixed over `tail` pictures"""
    r=full18(c18); F=len(c14.q); n=min(F,len(c18.q)-shift); q,V,f=c14.q.copy(),c14.V.copy(),c14.f.copy(); nq,nv=q.shape[1],V.shape[1]; miss=[]
    w=np.ones(n)
    if blend_in: w[:blend_in]=ease(blend_in)
    if n<F: w[-tail:]=1-ease(tail)
    # the way over the floor starts where LIVE 14's starts
    tq,tt=c18.by['AITrajectory.q'][shift:shift+n],c18.by['AITrajectory.t'][shift:shift+n]; aq,at=c14.by['AITrajectory.q'],c14.by['AITrajectory.t']
    dq=qm(aq[0],tq[0]*CJ); nqt=qm(np.tile(dq,(n,1)),tq); ntt=qr(np.tile(dq,(n,1)),tt-tt[0])+at[0]
    for i,d in enumerate(c14.ids):
        nm=c14.G[0][d].split('.',1)[1]
        if nm.startswith('AngleOfInterest'): continue
        x=r.get(nm)
        if nm=='AITrajectory.q': x=nqt
        elif nm=='AITrajectory.t': x=ntt
        elif x is None: miss.append(nm); continue
        else: x=x[shift:shift+n]
        if i<nq: q[:n,i]=mixq(q[:n,i],x,w)
        elif i<nq+nv: V[:n,i-nq]+=(x-V[:n,i-nq])*w[:,None]
        else: f[:n,i-nq-nv]+=(x-f[:n,i-nq-nv])*w
    if n<F: # what follows is LIVE 14's: keep its steps, from the place reached
        i=c14.ids.index([k for k,v in c14.G[0].items() if v=='TrajectoryRig.AITrajectory.t'][0])-nq; V[n:,i]+=(ntt[-1]-at[n-1])*0
    return q,V,f,miss
