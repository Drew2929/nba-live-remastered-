"""VbrAnimationAsset, EA's movement clips (LIVE 14, 18, 19): decode(v) gives quats (frames,nq,4), vecs (frames,nv,3), floats (frames,nf).
Blocks of 8 pictures, a cosine transform per channel, per coefficient a fixed number of bits (Data's first 4 bytes a channel)."""
import numpy as np, struct
M=np.array([[np.cos(np.pi*(2*f+1)*k/16)*(.5 if k else np.sqrt(.125)) for k in range(8)] for f in range(8)])  # frame,k
def widths(d,n): return np.array([[x for y in d[4*i:4*i+4] for x in (y&15,y>>4)] for i in range(n)])
def unpack(block,W):
    n=len(W); x=int.from_bytes(block[3:],'big'); p=0; out=np.zeros((n,8),int)
    for i in range(n):
        w=W[i]; nz=[k for k in range(8) if w[k]]; pres=[]
        for k in nz:
            if x>>p&1: pres.append(k)
            p+=1
        sg=[]
        for k in pres: sg.append(1 if x>>p&1 else -1); p+=1
        for s,k in zip(sg,pres): out[i,k]=s*((x>>p)&((1<<int(w[k]))-1)); p+=int(w[k])
    return out,p
C=np.array([[.25*np.cos(np.pi*(2*f+1)*k/16) if k else .125 for k in range(8)] for f in range(8)])
LN=np.log(np.arange(2,10))
def scales(q,dct): return dct/32768*(1+.2*dct*(q+1)*LN)
def offsets(d,p,n,scale,frames):
    o=np.zeros((frames,n)); cnt=d[p]; p+=1; ch=0
    for _ in range(cnt):
        ch+=d[p]; m=d[p+1]; R=d[p+2:p+2+2*m-1]; p+=2+2*m-1
        v=[struct.unpack('b',R[2*i:2*i+1])[0]*scale/127 for i in range(m)]; t=np.cumsum([0]+[R[2*i+1]*8 for i in range(m-1)])
        if ch<n: o[:,ch]=np.interp(np.arange(frames),t,v)
    return o,p
def decode(v):
    d=bytes(v['Data']); nq,nv,nf=v['QuaternionCount'],v['Vector3Count'],v['FloatCount']; n=4*nq+3*nv+nf; F=v['NumKeys']
    KT=v['KeyTimeSize']; cq,cv,cf=v['ConstQuaternionCount'],v['ConstVector3Count'],v['ConstFloatCount']; cn=4*cq+3*cv+cf; ci=d[KT:KT+cn]; cm=d[KT+cn:KT+cn+v['ConstChanMapSize']]; d0=d; d=d[KT+cn+v['ConstChanMapSize']:]; W=widths(d,n); p=4*n
    vo=p; fo=vo+v['VectorOffsetSize']; b=fo+v['FloatOffsetSize']; X=np.zeros((F,n)); used=[]; Q=[]
    for bi,s in enumerate(v['FrameBlockSizes']):
        B=d[b:b+s]; b+=s; co,bits=unpack(B,W); used.append((s,3+(bits+7)//8)); a,bb,c=B[0],B[1],B[2]; Q.append((a,bb,c))
        S=np.vstack([np.repeat(scales(a,v['Dct'])[None],4*nq,0),np.repeat(scales(bb,v['Dct'])[None],3*nv,0),np.repeat(scales(c,v['Dct'])[None],nf,0)])
        if nv>1: S[4*nq+4]=S[4*nq+5]=scales(c,v['Dct'])
        y=.5+(co*S)@C.T
        f0=bi*8
        if f0+8>F: f0=max(0,F-8)
        m=min(8,F); X[f0:f0+m]=y.T[:m] if F>=8 else y.T[:m]
    q=v['QuatMin']+(v['QuatMax']-v['QuatMin'])*X[:,:4*nq]; w=v['Vec3Min']+(v['Vec3Max']-v['Vec3Min'])*X[:,4*nq:4*nq+3*nv]; w[:,:3]=v['TrajMin']+(v['TrajMax']-v['TrajMin'])*X[:,4*nq:4*nq+3]
    f=v['FloatMin']+(v['FloatMax']-v['FloatMin'])*X[:,4*nq+3*nv:]
    V=np.zeros((F,4*nv)); V[:,[4*i+j for i in range(nv) for j in range(3)]]=w
    if v['VectorOffsetSize']: V+=offsets(d,vo,4*nv,v['VectorOffsetScale'],F)[0]
    if v['FloatOffsetSize']: f=f+offsets(d,fo,nf,v['FloatOffsetScale'],F)[0]
    v['_used']=used; v['_q']=Q; v['_W']=W
    q=q.reshape(F,nq,4); V=V.reshape(F,nv,4)[:,:,:3]
    if cn:
        P=np.array(v['ConstantPalette']); u=P[list(ci)]
        kq=v['QuatMin']+(v['QuatMax']-v['QuatMin'])*u[:4*cq].reshape(cq,4); kv=v['Vec3Min']+(v['Vec3Max']-v['Vec3Min'])*u[4*cq:4*cq+3*cv].reshape(cv,3); kf=v['FloatMin']+(v['FloatMax']-v['FloatMin'])*u[4*cq+3*cv:]
        mask=[]
        for i,r in enumerate(cm): mask+=[i&1]*r
        mask=np.array(mask,bool); a,b=nq+cq,nq+cq+nv+cv; assert len(mask)==b+nf+cf,(len(mask),b+nf+cf)
        def mix(x,k,m):
            o=np.zeros((F,len(m))+x.shape[2:]); o[:,~m]=x; o[:,m]=k[None]; return o
        q,V,f=mix(q,kq,mask[:a]),mix(V,kv,mask[a:b]),mix(f,kf,mask[b:])
    if KT:   # runs of kept and left-out pictures, one after the other
        t=[];x=0
        for i,r in enumerate(d0[:KT]):
            if not i&1: t+=range(x,x+r)
            x+=r
        assert len(t)==F,(len(t),F); N=t[-1]+1; g=np.arange(N); j=np.clip(np.searchsorted(t,g,side='right')-1,0,F-1); j1=np.minimum(j+1,F-1); t=np.array(t); w=np.where(j1>j,(g-t[j])/np.maximum(t[j1]-t[j],1),0.)
        qa,qb=q[j],q[j1]; qb=np.where(np.sum(qa*qb,2,keepdims=True)<0,-qb,qb); q=qa+(qb-qa)*w[:,None,None]; q/=np.linalg.norm(q,axis=2,keepdims=True); V=V[j]+(V[j1]-V[j])*w[:,None,None]; f=f[j]+(f[j1]-f[j])*w[:,None]
    return q,V,f
def clips(path):
    from show import kinds,val
    for e,T,t,b in kinds(open(path,'rb').read()):
        if t and t['name']=='VbrAnimationAsset': yield val(e,T,t,b,32)
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        for v in list(clips(f))[:3]:
            q,V,fl=decode(v); L=np.linalg.norm(q,axis=2); print(f.split('/')[-1],v['__name'],q.shape,V.shape,fl.shape,'length err max %.4f mean %.5f'%(abs(L-1).max(),abs(L-1).mean()),'used',v['_used'][:4],v['_q'][:2]); print('  jump picture to picture max',abs(np.diff(q,axis=0)).max(),'vec0',V[0,0],V[-1,0])
