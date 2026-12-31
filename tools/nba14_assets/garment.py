"""Where each point of a LIVE 14 garment picture lies on the LIVE 19 garment: edges on edges, the rest by shape."""
import sys; sys.path.insert(0,'/home/claude/l19'); sys.path.insert(0,'/tmp')
from ea import unchunk; from mcd import Model; import numpy as np
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix,diags; from scipy.sparse.linalg import spsolve
from collections import defaultdict
def load(f):
    m=Model(unchunk(open(f,'rb').read())); a=m.arrays(0); return a['p0'][:,:3].astype('f8'),a['n0'].astype('f8'),a['t0'][:,:2].astype('f8'),m.tris(0).astype(int)
def weld(P,T,tol=2e-3):
    q=np.round(P/tol).astype(int); _,i,inv=np.unique(q,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); t=inv[T]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; return i,inv,t
def loops(t):
    c=defaultdict(int); 
    for a,b,d in t:
        for e in ((a,b),(b,d),(d,a)): c[tuple(sorted(e))]+=1
    nb=defaultdict(list)
    for (a,b),n in c.items():
        if n==1: nb[a].append(b); nb[b].append(a)
    seen=set(); L=[]
    for s in nb:
        if s in seen: continue
        st=[s]; r=[]
        while st:
            x=st.pop()
            if x in seen: continue
            seen.add(x); r.append(x); st+=nb[x]
        L.append(np.array(r))
    return sorted(L,key=len,reverse=True)
if __name__=='__main__':
    for f in ('14/jersey_crew_avg_lod0_model.mcd','14/jersey_vneck_avg_lod0_model.mcd','19/jersey_crewnike_2017_avg_lod0_model.mcd','19/jersey_vnecknike_2017_avg_lod0_model.mcd','14/shorts_vcut_avg_lod0_model.mcd','14/shorts_nocut_avg_lod0_model.mcd','19/lakers_1819_icon_highcutshorts_lod0_model.mcd','19/shorts_rearcutnike_2017_avg_lod0_model.mcd'):
        P,N,t,T=load(f); i,inv,w=weld(P,T); print(f,len(P),len(i)); 
        for l in loops(w)[:8]: q=P[i][l]; print('    ',len(l),q.mean(0).round(2),q.min(0).round(2),q.max(0).round(2))
def closest(p,A,B,C):
    """Closest point of triangles (n,k) to points: barycentric weights and distance."""
    ab,ac,ap=B-A,C-A,p[:,None]-A; d1=(ab*ap).sum(-1);d2=(ac*ap).sum(-1);bp=p[:,None]-B;d3=(ab*bp).sum(-1);d4=(ac*bp).sum(-1);cp=p[:,None]-C;d5=(ab*cp).sum(-1);d6=(ac*cp).sum(-1)
    va=d3*d6-d5*d4;vb=d5*d2-d1*d6;vc=d1*d4-d3*d2; s=np.maximum(va+vb+vc,1e-18); v=vb/s; w=vc/s
    with np.errstate(all='ignore'):
        e=np.clip(np.nan_to_num((d4-d3)/((d4-d3)+(d5-d6))),0,1); m=(va<=0)&(d4-d3>=0)&(d5-d6>=0); v=np.where(m,1-e,v); w=np.where(m,e,w)
        e=np.clip(np.nan_to_num(d2/(d2-d6)),0,1); m=(vb<=0)&(d2>=0)&(d6<=0); v=np.where(m,0,v); w=np.where(m,e,w)
        e=np.clip(np.nan_to_num(d1/(d1-d3)),0,1); m=(vc<=0)&(d1>=0)&(d3<=0); v=np.where(m,e,v); w=np.where(m,0,w)
    m=(d6>=0)&(d5<=d6); v=np.where(m,0,v); w=np.where(m,1,w); m=(d3>=0)&(d4<=d3); v=np.where(m,1,v); w=np.where(m,0,w); m=(d1<=0)&(d2<=0); v=np.where(m,0,v); w=np.where(m,0,w)
    q=A+v[...,None]*ab+w[...,None]*ac; return v,w,np.linalg.norm(q-p[:,None],axis=-1),q
class Surf:
    def __init__(s,P,T,N): s.P,s.T=P,T; s.A,s.B,s.C=P[T[:,0]],P[T[:,1]],P[T[:,2]]; s.n=np.cross(s.B-s.A,s.C-s.A); s.n/=np.maximum(np.linalg.norm(s.n,axis=1,keepdims=True),1e-12); s.n*=np.sign((s.n*N[T].mean(1)).sum(1,keepdims=True)); s.k=cKDTree((s.A+s.B+s.C)/3)
    def near(s,p,n=None,k=14):
        _,j=s.k.query(p,k=k); v,w,d,q=closest(p,s.A[j],s.B[j],s.C[j])
        if n is not None: d=d+.15*np.maximum(0,.4-(s.n[j]*n[:,None]).sum(-1))
        b=d.argmin(1); r=np.arange(len(p)); return j[r,b],v[r,b],w[r,b],q[r,b],d[r,b]
def field(P,N,T,Q,M,U):
    """Displacement that carries garment (P,T) onto (Q,U): openings onto openings, smooth in between."""
    i,inv,t=weld(P,T); p=P[i]; n=np.zeros_like(p); np.add.at(n,inv,N); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); j,jnv,u=weld(Q,U); q=Q[j]; L,K=loops(t)[:4],loops(u)[:4]
    if not K: return np.zeros_like(P),Surf(Q,U,M) # a closed garment: by shape alone
    fix={}; 
    for l in L:
        c=p[l].mean(0); m=min(K,key=lambda k:np.linalg.norm(q[k].mean(0)-c)); e=q[m].mean(0); a,b=(1,2) if abs(c[0])>.3 and np.ptp(p[l][:,0])<.3 else (0,2)
        x=np.arctan2(p[l][:,b]-c[b],p[l][:,a]-c[a]); y=np.arctan2(q[m][:,b]-e[b],q[m][:,a]-e[a]); o=np.argsort(y); y=y[o]; r=q[m][o]; y3=np.concatenate([y-2*np.pi,y,y+2*np.pi]); r3=np.concatenate([r,r,r])
        for v_,ang in zip(l,x): fix[v_]=np.array([np.interp(ang,y3,r3[:,k]) for k in range(3)])-p[v_]
    S=Surf(Q,U,M); f=np.array(list(fix)); F=np.array(list(fix.values())); sh=q.mean(0)-p.mean(0)
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); ln=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1); wt=np.median(ln)/np.maximum(ln,1e-4); m=len(p)
    W=coo_matrix((np.r_[wt,wt],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(m,m)).tocsr(); Lp=diags(np.asarray(W.sum(1)).ravel())-W
    D=np.zeros_like(p); D+=sh*0; al=0.
    for step in range(4):
        a=np.full(m,al); a[f]=1e4; tgt=np.zeros_like(p)
        if al: tgt=S.near(p+D,n)[3]-p
        tgt[f]=F; D=np.stack([spsolve((Lp+diags(a)).tocsc(),a*tgt[:,k]) for k in range(3)],1); al=.03
    return D[inv],S
def raster(t,T,W,H):
    """Triangle and weights of each picture point."""
    tri=np.full((H,W),-1); wv=np.zeros((H,W,2)); q=t*[W,H]
    for k,(a,b,c) in enumerate(T):
        a,b,c=q[a],q[b],q[c]; lo=np.maximum(np.floor(np.minimum(np.minimum(a,b),c)-.5).astype(int),0); hi=np.minimum(np.ceil(np.maximum(np.maximum(a,b),c)+.5).astype(int),[W-1,H-1]); 
        if (hi<lo).any(): continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5); d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d; v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d; m=(u>-.01)&(v>-.01)&(1-u-v>-.01); yy,xx=y[m].astype(int),x[m].astype(int); tri[yy,xx]=k; wv[yy,xx,0]=v[m]; wv[yy,xx,1]=1-u[m]-v[m]
    return tri,wv
def warp(f14,f19,W,H):
    """For each point of the LIVE 14 picture (W x H): place in the LIVE 19 picture (NaN outside)."""
    P,N,t,T=load(f14); Q,M,s,U=load(f19); D,S=field(P,N,T,Q,M,U); X=P+D; tri,wv=raster(t,T,W,H); ok=tri>=0; k=T[tri[ok]]; w=np.concatenate([1-wv[ok].sum(1,keepdims=True),wv[ok]],1)
    p=np.einsum('ij,ijk->ik',w,X[k]); n=np.einsum('ij,ijk->ik',w,N[k]); o=np.full((H,W,2),np.nan,'f4'); r=np.empty((len(p),2)); g=np.empty(len(p))
    for a in range(0,len(p),200000):
        z=slice(a,a+200000); j,v,c,_,d=S.near(p[z],n[z],10); q=s[U[j]]; r[z]=q[:,0]*(1-v-c)[:,None]+q[:,1]*v[:,None]+q[:,2]*c[:,None]; g[z]=d
    o[ok]=r; print(f14[-34:],f19[-40:],'gap mean %.3f max %.3f ft'%(g.mean(),g.max())); return o
def comps(n,T):
    p=np.arange(n)
    def f(x):
        while p[x]!=x: p[x]=p[p[x]]; x=p[x]
        return x
    for a,b,c in T: p[f(a)]=f(b); p[f(b)]=f(c)
    return np.array([f(x) for x in range(n)])
def cot(t,T):
    n=len(t); I,J,V=[],[],[]
    for a,b,c in ((0,1,2),(1,2,0),(2,0,1)):
        A,B_,C=t[T[:,a]],t[T[:,b]],t[T[:,c]]; u,v=A-C,B_-C; w=np.clip((u*v).sum(1)/np.maximum(np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]),1e-12),-5,5)/2; I+=[T[:,a],T[:,b]]; J+=[T[:,b],T[:,a]]; V+=[w,w]
    W=coo_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),(n,n)).tocsr(); return W-diags(np.asarray(W.sum(1)).ravel())
def vertexmap(f14,f19,smooth=.02):
    """LIVE 19 picture place of every LIVE 14 point; smooth inside, exact on the openings. -> t, T, uv"""
    P,N,t,T=load(f14); Q,M,s,U=load(f19); D,S=field(P,N,T,Q,M,U); X=P+D
    # pictures' own points: LIVE 19's welded by picture place, so that islands hang together
    key=np.unique(np.round(np.c_[Q,s]*2000).astype(int),axis=0,return_inverse=True)[1].ravel(); c19=comps(key.max()+1,key[U])[key[U[:,0]]]
    k14=np.unique(np.round(np.c_[P,t]*4000).astype(int),axis=0,return_index=True,return_inverse=True); fi,inv=k14[1],k14[2].ravel(); x,n,tt=X[fi],N[fi],t[fi]; TT=inv[T]; TT=TT[(TT[:,0]!=TT[:,1])&(TT[:,1]!=TT[:,2])&(TT[:,0]!=TT[:,2])]; c14=comps(len(fi),TT)
    asp=np.array([1.,2.]) # the picture is twice as high as wide
    out=np.full((len(fi),2),np.nan)
    i,_,w=weld(P,T); op=np.concatenate(loops(w)[:4]); opk=cKDTree(P[i][op]); onopen=opk.query(P[fi])[0]<2e-3
    for c in np.unique(c14):
        m=np.where(c14==c)[0]
        if len(m)<8: continue
        _,j=S.k.query(x[m],k=24); isl=np.bincount(np.unique(c19,return_inverse=True)[1][j[:,0]]).argmax(); good=np.unique(c19)[isl]; v,w_,d,_=closest(x[m],S.A[j],S.B[j],S.C[j]); q=s[U[j]]; uv=q[:,:,0]*(1-v-w_)[...,None]+q[:,:,1]*v[...,None]+q[:,:,2]*w_[...,None]
        base=np.median(uv[:,0]-tt[m],0); sl=np.polyfit(tt[m][:,1],uv[:,0,1],1); f_=np.abs(uv[:,0,1]-np.polyval(sl,tt[m][:,1]))<.08; sl=np.polyfit(tt[m][f_][:,1],uv[f_,0,1],1); bad=(c19[j]!=good)|(np.abs(uv[...,0]-tt[m][:,None,0]-base[0])>.12)|(np.abs(uv[...,1]-tt[m][:,None,1]*sl[0]-sl[1])>.14); d=d+bad*9+.15*np.maximum(0,.4-(S.n[j]*n[m][:,None]).sum(-1)); b=d.argmin(1); r=np.arange(len(m)); u0=uv[r,b]; ok=d[r,b]<1
        TT_=TT[c14[TT[:,0]]==c]; loc=np.full(len(fi),-1); loc[m]=r; L=cot(tt[m]*asp,loc[TT_]); 
        be=defaultdict(int)
        for a_,b_,c_ in loc[TT_]:
            for e in ((a_,b_),(b_,c_),(c_,a_)): be[tuple(sorted(e))]+=1
        edge=np.zeros(len(m),bool); [edge.__setitem__(list(e),True) for e,k in be.items() if k==1]

        I=diags((~edge).astype(float)); K=(I@L); KK=K.T@K; ee=np.array(list(be)); E_=coo_matrix((np.r_[np.ones(len(ee)),-np.ones(len(ee))],(np.r_[np.arange(len(ee))]*1 if 0 else np.r_[np.arange(len(ee)),np.arange(len(ee))],np.r_[ee[:,0],ee[:,1]])),(len(ee),len(m))).tocsr(); fl=np.array([1.,sl[0]]); base0=tt[m]*fl; stiff=.004*(E_.T@E_); KK=KK+stiff; rhs0=stiff@base0; g=ok.astype(float); q=None
        solve=lambda wd: np.stack([spsolve((KK+diags(wd+1e-9)).tocsc(),wd*u0[:,k]+rhs0[:,k]) for k in range(2)],1)
        for it in range(12): # points that do not fit their neighbourhood lose their say
            q=solve(.3*g); res=np.linalg.norm(q-u0,axis=1); g=ok/(1+(res/max(.012,.05*.7**it))**4)
        good_=ok&(g>.5); wd=np.where(good_,smooth,0.); wd=np.where(edge&good_,1.,wd); wd=np.where(onopen[m]&good_,1e3,wd); out[m]=solve(wd); lt=loc[TT_]
        J_=lambda z:np.stack([z[lt[:,1]]-z[lt[:,0]],z[lt[:,2]]-z[lt[:,0]]],1)
        a14=np.linalg.inv(J_(tt[m])+np.eye(2)*1e-12); med=None
        for it in range(14): # folds and tears: the points around them follow their neighbours instead
            G_=a14@J_(out[m]); med=np.median(G_,0) if med is None else med; dt=np.linalg.det(G_)/np.linalg.det(med); bt=(dt<.2)|(np.abs(G_-med).reshape(-1,4).max(1)>1.3)
            if not bt.any(): break
            bv=np.unique(lt[bt]); bv=bv[edge[bv]]; wd[bv]*=.05; out[m]=solve(wd)
        ok=good_&(wd>=smooth*.5); print('   folds left',int(bt.sum()),end=' ')
        print('   island',len(m),'rms from shape',np.sqrt(((out[m]-u0)[ok&~edge]**2).sum(1).mean()).round(4),'unmatched',(~ok).sum())
    return t,T,out[inv]
def picture(t,T,uv,W,H):
    tri,wv=raster(t,T,W,H); ok=tri>=0; k=T[tri[ok]]; w=np.concatenate([1-wv[ok].sum(1,keepdims=True),wv[ok]],1); o=np.full((H,W,2),np.nan,'f4'); o[ok]=np.einsum('ij,ijk->ik',w,uv[k]); return o
