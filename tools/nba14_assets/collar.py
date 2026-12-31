"""LIVE 19's hooded warm-up jacket as a quarter-zip: the hood off, a standing collar on, open a little at the front.
The collar's picture lies where the hood's was: u .62-.90 around the neck (the front at both ends), v .27 (top) - .35 (seam) outside, yoke to .38, .395-.47 inside."""
import numpy as np, os
SKIN=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'skin.npy')) # coaches' necks and shoulders: places and normals
from scipy.spatial import cKDTree
U0,U1,VO,VI=.62,.90,(.35,.27),(.47,.395)
def comps(n,T):
    p=np.arange(n)
    def f(a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for a,b,c in T: p[f(a)]=f(b); p[f(b)]=f(c)
    return np.array([f(i) for i in range(n)])
def weld(P,tol=2.5e-3):
    k=cKDTree(P).query_ball_point(P,tol); return np.array([min(x) for x in k])
def quarterzip(P,N,G,T,tri,height=.165,rows=4,steps=56,verbose=False):
    c=comps(len(P),tri); hood=np.zeros(len(P),bool)
    for i in np.unique(c):
        m=c==i; t=T[m].mean(0)
        if t[0]>.58 and .2<t[1]<.46 and P[m,1].min()>4.9: hood|=m
    st=cKDTree(SKIN[:,:3]); P=P.copy(); near=(~hood)&(P[:,1]>5.15)&(np.hypot(P[:,0],P[:,2]+.1)<.95); x=P[near]; d,j=st.query(x,k=6); g=np.median(((x[:,None]-SKIN[j,:3])*SKIN[j,3:]).sum(-1),1); fall=np.clip((.95-np.hypot(x[:,0],x[:,2]+.1))/.25,0,1)*np.clip((x[:,1]-5.15)/.12,0,1); P[near]=x-SKIN[j[:,0],3:]*(np.clip(g-.028,0,.16)*fall)[:,None] # the shoulders, puffed up under the hood, lie down
    keep=tri[~hood[tri].any(1)]; w=weld(P); e={}
    for a,b,d in keep:
        for x,y in((a,b),(b,d),(d,a)): e.setdefault((w[x],w[y]),0)
    B=[k for k in e if (k[1],k[0]) not in e and k[0]!=k[1] and P[list(k),1].min()>4.95]
    # the neck's edge as points around the neck: the innermost edge in every direction
    E=np.unique(np.array(B)); q=P[E]; ctr=np.array([np.median(q[:,0]),0,(q[:,2].min()+q[:,2].max())/2])
    a=np.arctan2(q[:,0]-ctr[0],q[:,2]-ctr[2]); r=np.hypot(q[:,0]-ctr[0],q[:,2]-ctr[2]); inn=r<.62
    if verbose: print('hood',hood.sum(),'edge',len(E),inn.sum(),'centre',ctr,'r',r[inn].min(),r[inn].max(),'y',q[inn,1].min(),q[inn,1].max())
    a,r,y=a[inn],r[inn],q[inn,1]; th=np.linspace(-np.pi,np.pi,steps+1); s=.13
    d=(th[:,None]-a[None]+np.pi)%(2*np.pi)-np.pi; W=np.exp(-(d/s)**2/2)+1e-9; rr=(W*r).sum(1)/W.sum(1); yy=(W*y).sum(1)/W.sum(1)
    ph=np.linspace(0,2*np.pi,steps+1); rr=np.interp(ph,th%(2*np.pi) if 0 else np.r_[th[th>=0],th[th<0]+2*np.pi],np.r_[rr[th>=0],rr[th<0]]); yy=np.interp(ph,np.r_[th[th>=0],th[th<0]+2*np.pi],np.r_[yy[th>=0],yy[th<0]]) # from the front, around, to the front
    f=np.minimum(ph,2*np.pi-ph); side=np.where(ph<np.pi,1.,-1.); front=np.exp(-(f/.5)**2)
    V=[];NN=[];UV=[];F=[]
    cs,sn=np.cos(ph),np.sin(ph); fr=(1+cs)/2 # 1 at the front, 0 at the back of the neck
    def ring(rx,rf,rb,cz,y0,y1): return np.stack([sn*rx+.015,y1+(y0-y1)*fr**1.5+.03*np.abs(sn)**2,cz+np.where(cs>0,cs*rf,cs*rb)],-1) # y0 front, y1 back
    edge=np.stack([ctr[0]+sn*(rr+.01),yy-.012,ctr[2]+cs*(rr+.01)],-1); low=ring(.285,.30,.27,-.105,5.185,5.455); top=ring(.262,edge[0,2]+.06+.03,.245,-.06,edge[0,1]+height*.8,5.455+height)
    f4=(fr**5)[:,None]; low=low*(1-f4)+(edge+np.array([0,.012,.0]))*f4; tree=cKDTree(SKIN[:,:3])
    def clear(x,by): # never inside the skin
        for _ in range(4):
            d,j=tree.query(x,k=6); g=((x[:,None]-SKIN[j,:3])*SKIN[j,3:]).sum(-1); q=np.clip(by-g,0,.12); i=q.argmax(1); x=x+SKIN[j[np.arange(len(x)),i],3:]*q.max(1)[:,None]*(d[:,0]<.15)[:,None]
        return x
    def sheet(off,v,flip,yoke):
        t=np.linspace(0,1,rows+1); L=[]
        if yoke: L=[(edge+(low-edge)*k+np.array([0,.02,0])*np.sin(np.pi*k),v[0]+.03*(1-k)) for k in np.linspace(0,1,yoke,endpoint=False)]
        for k in t: # standing, a little swollen, parted at the front by the open zip
            x=low+(top-low)*k; x[:,0]+=side*front*(.004+.06*k**1.4); x[:,2]+=front*.02*np.sin(np.pi*k); L.append((x,v[0]+(v[1]-v[0])*k))
        X=np.stack([x for x,_ in L]); R=len(L); gu=np.gradient(X,axis=1); gv=np.gradient(X,axis=0); n=np.cross(gu,gv); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; out=X-np.array([ctr[0],0,-.1]); out[...,1]=.25
        if (n*out).sum(-1).mean()<0: n=-n
        X=X+n*off
        if yoke: X[1:]=clear(X[1:].reshape(-1,3),.02).reshape(X[1:].shape); X[1:yoke]=(X[1:yoke]+(X[:yoke-1]+X[2:yoke+1])/2)/2; X[1:yoke]=clear(X[1:yoke].reshape(-1,3),.016).reshape(X[1:yoke].shape)
        gu=np.gradient(X,axis=1); gv=np.gradient(X,axis=0); m=np.cross(gu,gv); m/=np.linalg.norm(m,axis=-1,keepdims=True)+1e-9; n=np.where((m*n).sum(-1,keepdims=True)<0,-m,m)
        n=-n if flip else n; b0=len(P)+sum(len(x) for x in V)
        V.append(X.reshape(-1,3)); NN.append(n.reshape(-1,3)); UV.append(np.stack([np.broadcast_to(U0+(U1-U0)*ph/(2*np.pi),(R,steps+1)),np.broadcast_to(np.array([q for _,q in L])[:,None],(R,steps+1))],-1).reshape(-1,2))
        for i in range(R-1):
            for j in range(steps):
                A=b0+i*(steps+1)+j; Q=[[A,A+1,A+steps+2],[A,A+steps+2,A+steps+1]]; g=np.cross(X[i,j+1]-X[i,j],X[i+1,j+1]-X[i,j]); ok=(g@n[i,j])>0; F.extend(Q if ok else [x[::-1] for x in Q])
        return b0+(R-1)*(steps+1)
    o=sheet(.0,VO,False,4); i=sheet(-.018,VI,True,0)
    for j in range(steps): # the upper edge joins outside and inside
        A,B2=o+j,i+j; F+=[[A,A+1,B2+1],[A,B2+1,B2]]; F+=[[A,B2+1,A+1],[A,B2,B2+1]]
    P2,N2,T2=np.concatenate([P]+V),np.concatenate([N]+NN),np.concatenate([T]+UV); G2=np.concatenate([G]+[np.tile([1.,0,0],(len(x),1)) for x in V]); F2=np.concatenate([keep,np.array(F)])
    u=np.unique(F2); m=np.full(len(P2),-1); m[u]=np.arange(len(u)); return P2[u],N2[u],G2[u],T2[u],m[F2]
