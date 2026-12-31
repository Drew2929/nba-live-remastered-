import sys; sys.path.insert(0,'/home/claude/uni'); import numpy as np, os; os.chdir('/home/claude/uni')
import garment
from scipy.ndimage import binary_erosion
ol=garment.load
def split(P,N,t,T,near=1e9):
    e={}; X=[P];Y=[N];Z=[t]; n=len(P); R=[]
    def mid(a,b):
        nonlocal n; k=(min(a,b),max(a,b))
        if k not in e: e[k]=n; n+=1; X.append((P[a]+P[b])[None]/2); Y.append((N[a]+N[b])[None]/2); Z.append((t[a]+t[b])[None]/2)
        return e[k]
    for a,b,c in T: d,f,g=mid(a,b),mid(b,c),mid(c,a); R+=[(a,d,g),(d,b,f),(g,f,c),(d,f,g)]
    M=np.concatenate(Y); return np.concatenate(X),M/(np.linalg.norm(M,axis=1,keepdims=True)+1e-9),np.concatenate(Z),np.array(R)
def load(f):
    r=ol(f); return split(*r) if '/v' in f and 'jersey_' in f else r
garment.load=load
sys.path.insert(1,'/home/claude/danilenko22/nba-live-19-ps4-port-windows/tools/nba14_assets')
from neckline import Curve,unit
from garment import weld,loops,Surf
from collections import Counter,defaultdict
def order(w,l):
    c=Counter(tuple(sorted(e)) for t in w for e in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))); S=set(l); nb=defaultdict(list)
    for (a,b),n in c.items():
        if n==1 and a in S and b in S: nb[a].append(b); nb[b].append(a)
    r=[l[0]]; seen={l[0]}
    while True:
        n=[x for x in nb[r[-1]] if x not in seen]
        if not n: return np.array(r)
        r.append(n[0]); seen.add(n[0])
def lip(f14,f19,u,wide=.05):
    """The folded edge of neck and arm holes shows the trim's first line, all round."""
    P,N,t,T=garment.load(f14); Q,M,s,U=garment.load(f19); i,inv,w=weld(P,T); j,jnv,x=weld(Q,U); A=[order(w,l) for l in loops(w)[:4]]; B=[order(x,l) for l in loops(x)[:4]]; S=Surf(Q,U,M); u=u.copy(); k0=0; fold=np.zeros(len(P),bool); u0=u.copy(); c14=garment.comps(len(P),T); k_=np.unique(np.round(np.c_[Q,s]*2000).astype(int),axis=0,return_inverse=True)[1].ravel(); c19=garment.comps(k_.max()+1,k_[U])[k_]; uk=garment.cKDTree(s)
    for l in A:
        c=P[i][l]; m=min(B,key=lambda b:np.linalg.norm(Q[j][b].mean(0)-c.mean(0)))
        arm=abs(c.mean(0)[0])>.12; wide=.026 if arm else .05
        if np.linalg.norm(Q[j][m].mean(0)-c.mean(0))>.3 or c.mean(0)[1]<4.2: continue
        a,b=Curve(c),Curve(Q[j][m]); _,_,d=a.near(P); fold|=(d<.0145); z=np.where(d<wide)[0]; e=Q[j][m].mean(0); o=c.mean(0); ax=(1,2) if abs(o[0])>.3 else (0,2)
        ga=np.arctan2(P[z][:,ax[1]]-o[ax[1]],P[z][:,ax[0]]-o[ax[0]]); X=b.X; gb=np.arctan2(X[:,ax[1]]-e[ax[1]],X[:,ax[0]]-e[ax[0]]); q=np.argsort(gb); g3=np.r_[gb[q]-2*np.pi,gb[q],gb[q]+2*np.pi]; X3=np.r_[X[q],X[q],X[q]]
        at=np.stack([np.interp(ga,g3,X3[:,k]) for k in range(3)],1); jj,kk,_=b.near(at); tn=unit(b.Y-b.X)[jj]
        # down the cloth: from the nearby cloth of LIVE 19 away from the edge
        far=Q[np.linalg.norm(Q[:,None]-X[::2][None],axis=2).min(1)<.08]; dd=np.linalg.norm(far[:,None]-X[None],axis=2).min(1); far=far[dd>.03]; r=((at[:,None]-far[None])**2).sum(-1); near=far[np.argsort(r,1)[:,:6]].mean(1)-at; dn=unit(near-tn*(near*tn).sum(1)[:,None])
        ff=0. if arm else np.clip((1.55-np.abs(np.arctan2(P[z][:,0],P[z][:,2]+.13)))/.3,0,1)
        p=at+dn*(np.maximum(np.interp(d[z],[0,.015,.026],[0,.0015,.026]),np.interp(P[z][:,1],[4.80,4.97],[.0045,.0085]) if arm else np.interp(d[z],[0,.015,.026],[.008,.010,.026]))*(1-ff)+np.interp(d[z],[0,.02,.05],[.004,.007,.05])*ff)[:,None]; new=np.zeros((len(z),2))
        for h in np.unique(c14[z]): # front stays front, back stays back
            g=c14[z]==h; ch=np.bincount(c19[uk.query(u0[c14==h])[1]]).argmax(); tt=U[c19[U[:,0]]==ch]; S_=Surf(Q,tt,M); T_,v,c_,_,_=S_.near(p[g],None,14); n_=s[tt[T_]]; new[g]=n_[:,0]*(1-v-c_)[:,None]+n_[:,1]*v[:,None]+n_[:,2]*c_[:,None]
        same=np.linalg.norm(new-u[z],axis=1)<.12; f=(np.clip((.026-d[z])/.008,0,1)*(1-ff)+np.clip((.05-d[z])/.02,0,1)*ff)[:,None]*same[:,None]; u[z]=u[z]*(1-f)+new*f; k0+=same.sum()
    print('   edge points laid on the trim',k0); hid=fold[T].all(1); return u,np.concatenate([T[hid],T[~hid]])
def whole(P,T,u,most=2.2):
    """Triangles that lie half on the front's picture and half on the back's (at the shoulder's seam) would show what is between the two:
    left out, so that the trim beside them goes on."""
    a=np.array([1.,2.]); l=lambda X,i,j:np.linalg.norm(X[T[:,i]]-X[T[:,j]],axis=1); q=np.stack([l(u*a,i,j)/(l(P,i,j)+4e-3) for i,j in ((0,1),(1,2),(2,0))],1).max(1); bad=q>most*np.median(q); return T[~bad],bad
z=dict(np.load('out/maps.npz')); V=sys.argv[1]
for c in sys.argv[3:] or ('Crew','VNeck','Wishbone'):
    r=garment.vertexmap(f'/home/claude/nk/{V}/jersey_{c.lower()}_avg_lod0_model.mcd',f'need/{c.lower()}nikeneck_pbrmaterial_template_lod0_model.mcd')
    u_,T_=lip(f'/home/claude/nk/{V}/jersey_{c.lower()}_avg_lod0_model.mcd',f'need/{c.lower()}nikeneck_pbrmaterial_template_lod0_model.mcd',r[2]); P_=garment.load(f'/home/claude/nk/{V}/jersey_{c.lower()}_avg_lod0_model.mcd')[0]; n_=len(T_); T_,bad=whole(P_,T_,u_); print('   seam triangles left out',bad.sum(),'of',n_); r=(r[0],T_,u_)
    # where LIVE 19's picture is used at all: what lies past its shoulder seams is only a blurred border (nk19.py leaves it out)
    a_=garment.load(f'need/{c.lower()}nikeneck_pbrmaterial_template_lod0_model.mcd'); z[c+'_c']=np.packbits(binary_erosion(garment.raster(a_[2],a_[3],1024,2048)[0]>=0,iterations=2))
    for q,x in zip('tTu',r): z[f'{c}_{q}']=x.astype(z[f'{c}_{q}'].dtype); print(c,q,x.shape)
np.savez(sys.argv[2],**z)
