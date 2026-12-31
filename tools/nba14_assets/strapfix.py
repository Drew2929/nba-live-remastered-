"""The stripe round the arm holes: its outer lines had holes, smears and a broken thin line on top of the shoulder, at the same places on every jersey.
Each uniform's own order of colours, read where it is whole, is laid along the edge again. Plain and patterned edges are left alone.
strapfix.py FROM TO SECONDS [names]   (needs m/jersey_crew..., width.npz)"""
import sys,os,time; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from strip import *
from scipy.ndimage import distance_transform_edt as E,median_filter,gaussian_filter1d
S=1600; S0,S1=250,1122
class Geo:
    def __init__(s,W=2048,H=4096):
        m=Mesh(HERE+'/../m/jersey_crew_avg_lod0_model.mcd',W,H); A=next(a for a in m.arms if a.mean(0)[0]<0); c=Curve(A); s.I=[]; s.W,s.H=W,H
        for sg in (1,-1):
            p=m.p*[sg,1,1]; q=np.where((np.linalg.norm(p-A.mean(0),axis=1)<.6)&(p[:,0]<0))[0]; j,k,d=c.near(p[q]); a=(c.s0[j]+k*c.h[j])/c.len*S; ok=d<.16; s.I.append((m.y[q][ok],m.x[q][ok],a[ok],d[ok]))
        s.cov=m.tri>=0
    def strip(s,img,a,D=160): # one point a thousandth of a foot
        y,x,X,d=s.I[a]; X=X.astype(int)%S; Y=(d*1000).astype(int).clip(0,D-1); o=np.zeros((D,S,3)); w=np.zeros((D,S)); np.add.at(o,(Y,X),img[y,x,:3]); np.add.at(w,(Y,X),1); i=E(w==0,return_distances=False,return_indices=True); r=o/np.maximum(w,1)[...,None]; return r[i[0],i[1]]
def width(g,img):
    """How wide the stripe is along the edge, from a jersey whose stripe is of one colour."""
    R=[]
    for a in (0,1):
        r=g.strip(img,a); c=np.median(r[4:12,300:700].reshape(-1,3),0); m=np.linalg.norm(r-c,axis=2)<60; w=np.array([np.argmin(np.r_[m[8:,x],False])+8 if m[8:14,x].any() else 0 for x in range(S)],float); w=median_filter(w,25); R.append(w)
    return np.array(R)
def runs(p,t=26):
    """The colours of the stripe from the edge on: (from, to, colour)"""
    L=[]; i=0
    while i<len(p):
        j=i+1
        while j<len(p) and np.linalg.norm(p[j]-np.median(p[i:j],0))<t: j+=1
        if j-i>=3: L.append([i,j,np.median(p[i:j],0)])
        i=j
    return L
def fix(g,w,img,say=print):
    out=img.copy(); G=w.copy(); G[:,:170]=G[:,170:180].mean(1)[:,None]; G=gaussian_filter1d(G,6,axis=1); K=np.linspace(0,1.25,126); rows=[]
    st=[g.strip(img,a) for a in (0,1)]
    for a in (0,1):
        for x in range(260,740,4): rows.append(st[a][np.clip((K*G[a,x]).astype(int),0,159),x])
    rows=np.array(rows); prof=np.median(rows,0); L=runs(prof[:101])
    body=prof[115:].mean(0); spread=np.median(np.abs(rows-prof).sum(2)[:,:30])
    if spread>60: return None,'patterned %.0f'%spread
    if len(L)<2: return None,'one colour'
    # the widest line that begins away from the edge: the new outer lines end in its middle, where old and new are the same colour
    C=[l for l in L if l[1]>22 and l[0]>=6]; k=max(C,key=lambda l:min(l[1],100)-l[0]) if C else None
    if k is None: return None,'nothing below the edge'
    keep=np.zeros((g.H,g.W),bool); n=0; mid0=(k[0]+min(k[1],100))/2/100; col=k[2]
    # clean lines: each one its own colour, one step wide in between
    P=prof.copy()
    for l in L: 
        if l[1]-l[0]>=6: P[l[0]+1:l[1]-1]=l[2]
    for a in (0,1):
        y,x,X,d=g.I[a]; J=np.zeros(S)
        for s in range(S):
            t=int(mid0*G[a,s]); c=st[a][:,s]; z=np.linalg.norm(c-col,axis=1)<45; lo,hi=int(k[0]/100*G[a,s])+1,int(min(k[1],100)/100*G[a,s])
            J[s]=0 if hi<=lo else (t if z[t] else (lo+int(np.argmax(z[lo:hi+3])) if z[lo:hi+3].any() else -1))
        good=J>=0; J=np.interp(np.arange(S),np.where(good)[0],J[good]); J=np.minimum(J,mid0*G[a]+3)
        on=(X>=S0)&(X<S1)&(d*1000<np.interp(X,np.arange(S),J)); r=d[on]*1000/np.maximum(np.interp(X[on],np.arange(S),G[a]),1); v=np.stack([np.interp(r,K,P[:,c]) for c in range(3)],1)
        f=(np.clip((X[on]-S0)/36,0,1)*np.clip((S1-X[on])/14,0,1))[:,None]; out[y[on],x[on],:3]=out[y[on],x[on],:3]*(1-f)+v*f; keep[y[on],x[on]]=1; n+=on.sum()
    dist,i=E(~g.cov,return_indices=True); near=(dist>0)&(dist<=10); q=np.where(near); h=keep[i[0][q],i[1][q]]; out[q[0][h],q[1][h],:3]=out[i[0][q][h],i[1][q][h],:3]
    return out,'%d lines %s, joined in line %d-%d, %d points'%(len(L),[(l[0],l[1],l[2].astype(int).tolist()) for l in L],k[0],k[1],n)

def main():
    from uniform_min import pic7; from bigadd import pack_add; from convert import chunk
    A,B,T=sys.argv[1:4]; only=sys.argv[4:]; os.makedirs(B,exist_ok=True); t0=time.time(); g=Geo(); w=np.load(HERE+'/../width.npz')['w'][0]; log=open(B+'/strapfix.log','a')
    for f in sorted(os.listdir(A)):
        n=f[8:-4]
        if not(f.startswith('uniform_') and f.endswith('.big')) or (only and n not in only) or os.path.exists(B+'/'+f) or os.path.exists(B+'/'+n+'.same'): continue
        if time.time()-t0>float(T): print('time'); return
        b,E_=uni(A+'/'+f); k,img=pic(b,E_,'uniform_col_texture.gnf'); o,t=fix(g,w,img); print(n,t,flush=True); log.write(n+' '+t+'\n')
        if o is None: open(B+'/'+n+'.same','w').close(); continue
        x=pic7(o); out=pack_add(b,{k:chunk(x)}); h={q:unchunk(out[a:a+c]) for q,a,c in entries(out)}; e={q:unchunk(b[a:a+c]) for q,a,c in entries(b)}
        assert set(h)==set(e) and h[k]==x and all(h[q]==e[q] for q in e if q!=k); open(B+'/'+f+'.tmp','wb').write(out); os.rename(B+'/'+f+'.tmp',B+'/'+f)
    print('all done')
if __name__=='__main__': main()
