import sys; exec(open('/tmp/bake.py').read())
import struct
Z=np.load('/home/claude/shorts/jersey.npz'); P0=Z['P'].astype('f8'); PIN=Z['m']==0
W_UP=1.6/12
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
FOLD=((4,1.1,.40),(7,2.9,.75),(9,.4,.55),(11,5.1,.45)) # folds round the waist: how many, where, how deep
def folds(a,seed=0):
    f=0*a
    for i,(k,ph,amp) in enumerate(FOLD): f+=amp*np.cos(k*a+ph+seed*(1.7+2.3*i))
    return f/1.3
def over(P,pin,up=W_UP,seed=0,drop=1.,puff=1.,fold=1.):
    """the jersey's cloth (feet): waist up, more cloth than the way needs, hung over the band; the tucked row stays in the shorts"""
    q=P.copy(); a=np.arctan2(P[:,0],P[:,2]+.085); side=np.sin(a)**2; back=np.where(np.cos(a)<0,np.cos(a)**2,0); f=folds(a,seed)*fold
    top=3.86+up; low=top-(.120+.055*side+.010*back+.014*f)*drop; y=P[:,1]; TOP=4.47
    t=np.clip((y-3.775)/(TOP-3.775),0,1); ny=np.where(y>TOP,y,low+(TOP-low)*t)                  # 0 the lowest row, 1 nothing changes any more
    out=puff*(.020+.030*side+.012*back)*np.exp(-((t-.17)/.26)**2)+fold*f/max(fold,1e-6)*.016*np.exp(-(t/.50)**2)
    d=np.stack([np.sin(a),0*a,np.cos(a)],1); q[:,1]=np.where(pin,y+up,ny); q+=d*np.where(pin,0,out)[:,None]; return q
def carry(V,A,B,k=5):
    from scipy.spatial import cKDTree
    d,j=cKDTree(A).query(V,k=k); w=1/(d+1e-4)**3; w/=w.sum(1,keepdims=True); return V+(w[...,None]*(B-A)[j]).sum(1)
def nor(P,T):
    from garment import weld
    i,inv,w=weld(P,T); X=P[i]; t=np.cross(X[w[:,1]]-X[w[:,0]],X[w[:,2]]-X[w[:,0]]); r=np.zeros_like(X); [np.add.at(r,w[:,k],t) for k in range(3)]; return (r/(np.linalg.norm(r,axis=1,keepdims=True)+1e-12))[inv]
