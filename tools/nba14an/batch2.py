"""The second batch (fits3.pk) on top of the first: common_clip_b1.cba and common_catch.cba."""
import os
from g5 import *; from enc import encode,rewrite; from show import kinds
F3=[f for f in pickle.load(open('fits3.pk','rb')) if not re.match(r'col_|pw_',f[0])]
print([ (f[0],f[7]) for f in F3 if re.match('rec|ps_|sht|reb|int',f[0])][:60])
OK={}; bad=collections.Counter(); J=np.array([-1,-1,-1,1.]); way=lambda t:np.linalg.norm(np.diff(t,axis=0),axis=1).sum()
def res(x,n,quat=False):
    F=len(x); g=np.linspace(0,F-1,n); i=np.floor(g).astype(int); j=np.minimum(i+1,F-1); w=(g-i).reshape((-1,)+(1,)*(x.ndim-1)); a,b=x[i],x[j]
    if quat: b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b)
    y=a+(b-a)*w; return y/np.linalg.norm(y,axis=-1,keepdims=True) if quat else y
for n,m,a,b,s,e,d,o in F3:
    x,y=clip(D4[A14[n][0][0]],A),sub(clip(D8[B18[m][0][0]],B),s,e); FK.fk(y)
    try: r=move.full18(y)
    except KeyError: r={k:v for k,v in y.by.items() if isinstance(k,str)}; r.update(move.hands_in_hips(y))
    wa,wb=way(x.by['AITrajectory.t']),way(y.by['AITrajectory.t'])
    if '_mg_' in n and wa>.5 and (abs(wb/wa-1)>.08 or b!=e-s): bad['loop cut or of another speed']+=1; continue
    q,V,f=x.q.copy(),x.V.copy(),x.f.copy(); nq,nv=q.shape[1],V.shape[1]; q0,t0=x.by['AITrajectory.q'][0],x.by['AITrajectory.t'][0]; dq=qm(q0,y.by['AITrajectory.q'][0]*J); c=len(y.q)
    # the end stays exactly where LIVE 14 has it: what comes next was made for that place
    miss=0
    for i,h in enumerate(x.ids):
        nm=A[0][h].split('.',1)[1]
        if nm.startswith('AngleOfInterest'): continue
        if nm=='AITrajectory.q': z=qm(np.tile(dq,(c,1)),y.by[nm])
        elif nm=='AITrajectory.t':
            z=qr(np.tile(dq,(c,1)),y.by[nm]-y.by[nm][0])+t0; z=z+np.linspace(0,1,c)[:,None]*(V[-1,i-nq]-z[-1])
        else: z=r.get(nm)
        if z is None: miss+=1; continue
        z=res(np.asarray(z),a,i<nq)
        if i<nq: q[:,i]=z
        elif i<nq+nv: V[:,i-nq]=z
        else: f[:,i-nq-nv]=z
    # no jump inside the clip bigger than the takes themselves have
    jmp=lambda u:np.degrees(2*np.arccos(np.clip(abs((u[1:]*u[:-1]).sum(-1)),0,1))).max()
    if jmp(q)>max(60,1.5*jmp(x.q)): bad['jumps']+=1; continue
    if not np.isfinite(q).all() or not np.isfinite(V).all(): bad['nan']+=1; continue
    OK[A14[n][0][0]]=(n,encode(q,V,f) if f.shape[1] else None)
print(len(F3),'chosen',len(OK),'made',bad,sum(v[1] is None for v in OK.values()),'without numbers')
def key(v): g=v['__guid']; return '%08x%04x%04x'%(g['Data1'],g['Data2'],g['Data3'])+bytes(g['Data4']).hex()
done=set()
for a,b in(('common_clip_b1.cba','b2/common_clip.cba'),('common_catch.cba','b2/common.cba')):
    used=[]
    def ch(v):
        k=key(v)
        if k in OK and OK[k][1]: used.append(k); return OK[k][1]
    src=open(a,'rb').read(); out=rewrite(src,ch); os.makedirs('b2',exist_ok=True); open(b,'wb').write(out); print(b,len(used),'written',len(src),len(out)); done|=set(used)
print('left out',[v[0] for k,v in OK.items() if k not in done][:40]); pickle.dump([OK[k][0] for k in done],open('batch2.pk','wb'))
