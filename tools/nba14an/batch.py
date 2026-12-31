"""All fitting LIVE 18 clips into common_clip.cba at one go; every tag stays where it is."""
from cmpc import *; import move, fk, sys; from enc import encode, rewrite; from show import kinds
F_=[f for f in pickle.load(open('fits.pk','rb')) if f[2]>=4 and not re.search(r'Int_|jostle|liveArena|ref_|_drib|subs',f[0])] if (re:=__import__('re')) else 0
OK={}; bad=collections.Counter()
def res(x,n,quat=False):
    F=len(x); g=np.linspace(0,F-1,n); i=np.floor(g).astype(int); j=np.minimum(i+1,F-1); w=(g-i).reshape((-1,)+(1,)*(x.ndim-1)); a,b=x[i],x[j]
    if quat: b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b)
    y=a+(b-a)*w; return y/np.linalg.norm(y,axis=-1,keepdims=True) if quat else y
for n,m,d,a,b,*_ in F_:
    x,y=clip(D4[A14[n][0][0]],A),clip(D8[B18[m][0][0]],B); y.P={}; fk.fk(y)
    try: r=move.full18(y)
    except KeyError as e:   # without the ball
        r={k:v for k,v in y.by.items() if isinstance(k,str)}; r.update(move.hands_in_hips(y))
    q,V,f=x.q.copy(),x.V.copy(),x.f.copy(); nq,nv=q.shape[1],V.shape[1]; q0,t0=x.by['AITrajectory.q'][0],x.by['AITrajectory.t'][0]; J=np.array([-1,-1,-1,1.]); dq=move.qm(q0,y.by['AITrajectory.q'][0]*J)
    way=lambda t:np.linalg.norm(np.diff(t,axis=0),axis=1).sum(); wa,wb=way(x.by['AITrajectory.t']),way(y.by['AITrajectory.t'])
    if '_mg_' in n and wa>.5 and abs(wb/wa-1)>.08: bad['loop of another speed']+=1; continue
    for i,c in enumerate(x.ids):
        nm=A[0][c].split('.',1)[1]
        if nm.startswith('AngleOfInterest'): continue
        if nm=='AITrajectory.q': z=move.qm(np.tile(dq,(b,1)),y.by[nm])
        elif nm=='AITrajectory.t': z=move.qr(np.tile(dq,(b,1)),y.by[nm]-y.by[nm][0])+t0
        else: z=r.get(nm)
        if z is None: bad['kept '+nm.split('_')[0]]+=1; continue
        z=res(np.asarray(z),a,i<nq)
        if i<nq: q[:,i]=z
        elif i<nq+nv: V[:,i-nq]=z
        else: f[:,i-nq-nv]=z
    OK[A14[n][0][0]]=(n,encode(q,V,f) if f.shape[1] else None)
print(len(F_),'chosen',len(OK),'made',{k:v for k,v in bad.items() if 'l' in k and 'loop' in k},sum(v is None for _,v in OK.values()),'without number channels')
print(collections.Counter('_'.join(v[0].split('_')[:3]) for v in OK.values()).most_common(30))
used=set()
def key(v): g=v['__guid']; return '%08x%04x%04x'%(g['Data1'],g['Data2'],g['Data3'])+bytes(g['Data4']).hex()
def ch(v):
    k=key(v)
    if k in OK and OK[k][1]: used.add(k); return OK[k][1]
src=open(U+'x14/common_clip.cba','rb').read(); out=rewrite(src,ch); open('common_clip_b1.cba','wb').write(out); print(len(used),'written',len(src),len(out)); pickle.dump([OK[k][0] for k in used],open('batch1.pk','wb'))
