"""The jerseys' neck: LIVE 14 cuts them low and wide; here the edge goes up to where LIVE 19's Nike jerseys (2017) have it, laid on LIVE 14's
own neck and shoulders, cut by cut. Only places and normals change (same points, same pictures), so the files keep their size.
  neckline.py <14 folder> <19 folder> <out folder>"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from ea import unchunk; from mcd import Model; from garment import weld,loops
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix,diags,eye; from scipy.sparse.linalg import spsolve
CUTS={'crew':'crewnike_2017','vneck':'vnecknike_2017','vneckl':'vnecknike_2017','wishbone':'wishbonenike_2017','bracket':'crewnike_2017','rockets':'vnecknike_2017','wishboness':'wishbonenike_2017'}
C=np.array([0.,0.,-.13]) # the neck's axis
def get(f,k=0):
    m=Model(unchunk(open(f,'rb').read())); a=m.arrays(k); return m,a,a['p0'][:,:3].astype('f8'),a['n0'].astype('f8'),m.tris(k).astype(int)
def neckloop(P,T):
    i,inv,w=weld(P,T); L=[l for l in loops(w) if abs(P[i][l].mean(0)[0])<.12 and P[i][l].mean(0)[1]>4.9]
    return i,inv,w,max(L,key=lambda l:P[i][l][:,1].mean())
ang=lambda q:np.arctan2(q[:,0]-C[0],q[:,2]-C[2])
class Skin:
    def __init__(s,files):
        PP=[];NN=[]
        for f,k in files:
            _,_,P,N,T=get(f,k); b=np.random.default_rng(1).dirichlet((1,1,1),(len(T),6)); PP+=[P,np.einsum('nkc,ncd->nkd',b,P[T]).reshape(-1,3)]; n=np.einsum('nkc,ncd->nkd',b,N[T]).reshape(-1,3); NN+=[N,n]
        s.P=np.concatenate(PP); s.N=np.concatenate(NN); s.N/=np.linalg.norm(s.N,axis=1,keepdims=True)+1e-9; s.t=cKDTree(s.P)
    def gap(s,x,k=8): d,j=s.t.query(x,k=k); w=1/(d+1e-3)**2; w/=w.sum(1,keepdims=True); g=((x[:,None]-s.P[j])*s.N[j]).sum(-1); n=(w[...,None]*s.N[j]).sum(1); return (w*g).sum(1),n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
def ring(P,T,n=181):
    """The edge as a function of the angle about the neck, 0 at the front."""
    i,_,w,l=neckloop(P,T); q=P[i][l]; a=ang(q); o=np.argsort(a); a=a[o]; q=q[o]; a3=np.r_[a-2*np.pi,a,a+2*np.pi]; q3=np.r_[q,q,q]; x=np.linspace(-np.pi,np.pi,n)
    r=np.stack([np.interp(x,a3,q3[:,k]) for k in range(3)],1); m=r[::-1]*[-1,1,1]; return x,(r+m)/2
class Curve:
    """A closed edge: the nearest place on it, how far, and the way along."""
    def __init__(s,X): s.X=X; s.Y=np.roll(X,-1,0); s.h=np.linalg.norm(s.Y-s.X,axis=1); s.s0=np.r_[0,np.cumsum(s.h)[:-1]]; s.len=s.h.sum()
    def near(s,p):
        e=s.Y-s.X; k=np.clip(((p[:,None]-s.X)*e).sum(-1)/(s.h**2+1e-12),0,1); c=s.X+k[...,None]*e; d=np.linalg.norm(p[:,None]-c,axis=2); j=d.argmin(1); r=np.arange(len(p)); return j,k[r,j],d[r,j]
    def at(s,V,j,k): return V[j]*(1-k[:,None])+V[(j+1)%len(V)]*k[:,None]
unit=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def chain(w,l):
    """The edge's points in their order round the neck."""
    from collections import Counter,defaultdict
    c=Counter(tuple(sorted(e)) for t in w for e in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); S=set(l); nb=defaultdict(list)
    for (a,b),n in c.items():
        if n==1 and a in S and b in S: nb[a].append(b); nb[b].append(a)
    r=[l[0]]; 
    while True:
        n=[x for x in nb[r[-1]] if x not in r[-2:] and (x!=r[0] or 0) and x not in r]
        if not n: return np.array(r)
        r.append(n[0])
def raise_neck(P,N,U,T,goal,skin,near=.014,share=1.,band=.03,e=.02,picture=False,roll=.005):
    """-> new places, new normals and grain, new places in the picture. The band (the trim) goes up as it is; the prints below stay
    where they were on the chest; the plain cloth between them grows."""
    i,inv,w,l=neckloop(P,T); l=chain(w,l); p=P[i].copy(); n0=np.zeros_like(p); np.add.at(n0,inv,N); n0=unit(n0); x,gl=goal
    a=ang(p[l]); tgt=np.stack([np.interp(a,x,gl[:,k]) for k in range(3)],1); tgt=p[l]+(tgt-p[l])*share
    for _ in range(12):
        g,n=skin.gap(tgt); tgt+=n*(np.clip(near-g,-.03,.05))[:,None]*.6
    apex=np.abs(ang(tgt))<.12 # a V keeps its point
    for _ in range(3): sm=.25*np.roll(tgt,1,0)+.5*tgt+.25*np.roll(tgt,-1,0); tgt=np.where(apex[:,None],tgt,sm)
    old,new=Curve(p[l]),Curve(tgt); j,k,d=old.near(p)
    # frames along both edges: on, out of the cloth, down the cloth
    def frames(X,nn): t=unit(np.roll(X,-1,0)-np.roll(X,1,0)); nn=unit(nn-t*(nn*t).sum(1)[:,None]); return t,nn,np.cross(nn,t)
    _,ns=skin.gap(tgt); _,os_=skin.gap(p[l]); F0=frames(p[l],os_); F1=frames(tgt,ns)
    inb=d<band*1.18; o=p-old.at(p[l],j,k); q=p.copy(); f0=[unit(old.at(f,j,k)) for f in F0]; f1=[unit(old.at(f,j,k)) for f in F1]
    q[inb]=(old.at(tgt,j,k)+sum((o*a_).sum(1)[:,None]*b_ for a_,b_ in zip(f0,f1)))[inb]
    ed=np.unique(np.sort(np.concatenate([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),1),axis=0); ln=np.linalg.norm(p[ed[:,0]]-p[ed[:,1]],axis=1); W=coo_matrix((np.r_[1/ln,1/ln],(np.r_[ed[:,0],ed[:,1]],np.r_[ed[:,1],ed[:,0]])),(len(p),)*2).tocsr()
    A=np.asarray(W.sum(1)).ravel(); L=diags(1/A)@(diags(A)-W); B=(L.T@L).tocsc()
    other=np.concatenate([c for c in loops(w) if set(c)!=set(l)] or [np.zeros(0,int)]).astype(int); fixed=(d>.42)|inb; fixed[other]=1; D=np.where(inb[:,None],q-p,0.)
    f=np.where(~fixed)[0]; c=np.where(fixed)[0]; D[f]=spsolve(B[f][:,f].tocsc()+1e-9*eye(len(f)),-B[f][:,c]@D[c]); q=p+D; mv=np.linalg.norm(D,axis=1)>1e-4; g0,_=skin.gap(p)
    for _ in range(6):
        g,n=skin.gap(q); ns_=n; need=np.where(inb,.006,np.clip(g0,.010,.022)); q+=n*np.clip(need-g,0,.05)[:,None]*mv[:,None]*.7
    q+=ns_*(roll*np.clip((.062-d)/.02,0,1)*np.clip(d/.006,0,1))[:,None] if roll else 0 # the collar is thicker than the cloth below it
    V=U.copy()
    if picture: # the picture: every point takes what lay at its own place on the old cloth; next to the trim, what lay just below the trim
        from garment import Surf
        front=np.argmin(np.abs(ang(p[l]))); jq,kq,dq=old.near(q); _,_,dn=new.near(q); c0=old.at(p[l],jq,kq); dirs=old.at(F0[2],jq,kq); sg=np.sign(np.median((f0[2]*o).sum(1)[(d>.05)&(d<.3)])); dirs=unit(dirs*sg)
        side=(dirs*(q-c0)).sum(1); dq=dq*np.where(side>=0,1,-1); dl=np.maximum(dn-dq,0); D1=band+e+dl; keep=dn>=D1; m=np.maximum(band+e*(dn-band)/(D1-band),band)
        M=np.where(keep[:,None],q,c0+dirs*m[:,None]); V=U.copy(); from scipy.sparse.csgraph import connected_components
        ee=np.concatenate([T[:,[0,1]],T[:,[1,2]]]); _,ch=connected_components(coo_matrix((np.ones(len(ee)),(ee[:,0],ee[:,1])),(len(P),)*2),directed=False)
        todo=mv[inv]&~inb[inv]
        for h in np.unique(ch[todo]):
            z=np.where((ch==h)&todo)[0]; t=T[ch[T[:,0]]==h]; S=Surf(P,t,N); jt,v_,w_,_,_=S.near(M[inv[z]],k=min(14,len(t))); V[z]=U[t[jt,0]]*(1-v_-w_)[:,None]+U[t[jt,1]]*v_[:,None]+U[t[jt,2]]*w_[:,None]
    def nor(X):
        t=np.cross(X[w[:,1]]-X[w[:,0]],X[w[:,2]]-X[w[:,0]]); r=np.zeros_like(X); [np.add.at(r,w[:,k],t) for k in range(3)]; return unit(r)
    a0,a1=nor(p),nor(q); ax=np.cross(a0,a1); cs=(a0*a1).sum(1)[:,None]; ax,cs=ax[inv],cs[inv]; rot=lambda v:v*cs+np.cross(ax,v)+ax*(ax*v).sum(1)[:,None]/(1+cs+1e-9)
    return P+(q-p)[inv],rot,V

def write(f14,f19,out,skin,**kw):
    raw=bytearray(unchunk(open(f14,'rb').read())); m=Model(raw); goal=ring(*[get(f19)[k] for k in (2,4)])
    for k in range(len(m.index)):
        a=m.arrays(k); P,N,U=a['p0'][:,:3].astype('f8'),a['n0'].astype('f8'),a['t0'][:,:2].astype('f8'); T=m.tris(k).astype(int)
        try: Q,rot,_=raise_neck(P,N,U,T,goal,skin,**kw)
        except ValueError as x: print('   mesh',k,'has no neck:',x); continue
        a['p0'][:,:3]=Q; a['n0'][:]=rot(N); a['g0'][:]=rot(a['g0'].astype('f8')); print(os.path.basename(f14),'mesh',k,len(P),'points, moved up to %.3f ft, front edge %.3f -> %.3f'%(np.linalg.norm(Q-P,axis=1).max(),*[X[(np.abs(X[:,0])<.03)&(X[:,2]>0)][:,1].max() for X in (P,Q)]))
    open(out,'wb').write(bytes(m.d))
if __name__=='__main__':
    SHARE=float(os.environ.get('NECK_SHARE','1')) # how much of the way up to LIVE 19's edge
    A,B,O=sys.argv[1:4]; os.makedirs(O,exist_ok=True); skin=Skin([(A+'/playerbase_bodyupper_lod0_model.mcd',0),(sys.argv[4],3)])
    for c in CUTS:
        for l in (0,2,3):
            f=f'jersey_{c}_avg_lod{l}_model.mcd'
            if os.path.exists(A+'/'+f): write(A+'/'+f,B+f'/jersey_{CUTS[c]}_avg_lod0_model.mcd',O+'/'+f,skin,share=SHARE)
