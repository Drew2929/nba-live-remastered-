"""From clips that both games have (the same take): how LIVE 14's ball distances and finger values follow from what LIVE 18 stores."""
import pickle; from fk import *; from scipy.optimize import least_squares
o=pickle.load(open('match.pk','rb')); L=[x for x in o if x[4]<2.2 and x[7]>=0]; print(len(L))
def logq(q):
    q=q*np.where(q[...,3:]<0,-1,1); s=np.linalg.norm(q[...,:3],axis=-1,keepdims=True); return q[...,:3]*np.where(s>1e-8,2*np.arctan2(s,q[...,3:])/np.maximum(s,1e-8),2)
FN=[n for n in A[0].values() if n.startswith('FingerPoser.')]
c14={};XL=[];YL=[];XR=[];YR=[];wl=[];wr=[];seen=set()
for x in L:
    a=[c for c in load('s14/proxybank_shot_%s.cba'%x[0],A) if c.name[9:-5]==x[1]][0]; bs=[c for c in load('s18/proxybank_shot_%s.cba'%x[5],B) if c.name==x[6]]
    for s,X,Y in(('l',XL,YL),('r',XR,YR)):
        side={'l':'Left','r':'Right'}[s]; w=a.by[side+'BallAux.weight']; p=a.by[side+'PalmAux.t']; (wl if s=='l' else wr).append(np.c_[p,w])
        b=bs[0]; fq=[k for k in b.by if isinstance(k,str) and k.startswith('RM_'+side) and k.endswith('.q')]
        if len(fq)<15: continue
        sh=x[7]; n=min(len(a.q),len(b.q)-sh); names=sorted(fq); X.append(np.hstack([logq(b.by[k][sh:sh+n]) for k in names])); Y.append(np.stack([a.by[f.split('.')[1]][:n] for f in FN if f.split('.')[1].startswith(s+'_')],1))
        globals()['names_'+s]=names
out={}
for s,W in(('l',wl),('r',wr)):
    W=np.vstack(W); f=lambda z:np.linalg.norm(W[:,:3]-z[:3],axis=1)-z[3]-W[:,3]
    r=least_squares(f,[0.3,0,0,.4],loss='soft_l1'); print(s,'ball: palm at',r.x[:3].round(3),'radius %.3f'%r.x[3],'error median %.4f p95 %.4f'%(np.median(abs(f(r.x))),np.percentile(abs(f(r.x)),95))); out['ball_'+s]=r.x
for s,X,Y in(('l',XL,YL),('r',XR,YR)):
    k=len(X)*3//4; T=lambda x:np.hstack([x,np.ones((len(x),1))]); Xt,Yt=np.vstack(X[:k]),np.vstack(Y[:k]); lam=1e-3*len(Xt); H=T(Xt); M=np.linalg.solve(H.T@H+lam*np.eye(H.shape[1])*.01,H.T@Yt); e=T(np.vstack(X[k:]))@M-np.vstack(Y[k:])
    print(s,'fingers from',len(X),'clips; spread of the values',np.vstack(Y).std(0).mean().round(3),'left-out clips: error',abs(e).mean().round(4),'worst value',abs(e).mean(0).max().round(3)); XX=np.vstack(X);H=T(XX); out['fing_'+s]=(globals()['names_'+s],np.linalg.solve(H.T@H+lam*np.eye(H.shape[1])*.01,H.T@np.vstack(Y)),[f for f in FN if f.split('.')[1].startswith(s+'_')])
pickle.dump(out,open('learn.pk','wb'))
