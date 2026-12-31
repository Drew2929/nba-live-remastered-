from g5 import *; from enc import encode,rewrite; import cache,sys
import os
O=pickle.load(open('b3.pk','rb')); J=np.array([-1,-1,-1,1.]); way=lambda t:np.linalg.norm(np.diff(t,axis=0),axis=1).sum(); why=collections.Counter()
if not os.path.exists('b3clips.pk'):
    w4={A14[o[0]][0][0]:o[0] for o in O}; w8={B18[o[1]][0][0]:o[1] for o in O}; R4={};R8={}
    for f in('common_clip','common'):
        for k,r in cache.recs(U+'x14/%s.cba'%f):
            if k in w4: R4[w4[k]]=cache.one(r,A)
    for i in range(10):
        for k,r in cache.recs(U+'x18/common_clip%d.cba'%i):
            if k in w8: R8[w8[k]]=cache.one(r,B)
    pickle.dump((R4,R8),open('b3clips.pk','wb'))
R4,R8=pickle.load(open('b3clips.pk','rb'))
def res(x,n,quat=False):
    F=len(x); g=np.linspace(0,F-1,n); i=np.floor(g).astype(int); j=np.minimum(i+1,F-1); w=(g-i).reshape((-1,)+(1,)*(x.ndim-1)); a,b=x[i],x[j]
    if quat: b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b)
    y=a+(b-a)*w; return y/np.linalg.norm(y,axis=-1,keepdims=True) if quat else y
OK={}
for n,m,d,s,e,a,b in O:
    if n not in R4 or m not in R8: why['not there']+=1; continue
    x,y=clip(R4[n],A),clip(R8[m],B); FK.fk(y)
    try: r=move.full18(y)
    except KeyError: r={k:v for k,v in y.by.items() if isinstance(k,str)}; r.update(move.hands_in_hips(y))
    wa,wb=way(x.by['AITrajectory.t']),way(y.by['AITrajectory.t']); v4,v8=wa/len(x.q),wb/len(y.q)
    if re.search('(^|_|\\d)mg_|_mg',n.lower()) and wa>.5 and abs(v8*len(x.q)/wa-1)>.12 and abs(wb/wa-1)>.08: why['loop of another speed']+=1; continue
    if 'BallEffectorAux.t' in x.by and 'BallEffectorAux.t' in y.by and re.search('drb|dribbl|carry|bckdwn',n.lower()):
        h=np.corrcoef(at(y.by['BallEffectorAux.t'],len(x.q))[:,1],x.by['BallEffectorAux.t'][:,1])[0,1]; amp=np.ptp(x.by['BallEffectorAux.t'][:,1])
        if amp>1 and h<.8: why['dribble out of step']+=1; continue
    q,V,f=x.q.copy(),x.V.copy(),x.f.copy(); nq,nv=q.shape[1],V.shape[1]; q0,t0=x.by['AITrajectory.q'][0],x.by['AITrajectory.t'][0]; dq=qm(q0,y.by['AITrajectory.q'][0]*J); c=len(y.q); ln=len(x.q)
    ball=[k for k in('RightBallAux.weight','LeftBallAux.weight') if k in x.by and k in r]
    if ball and max((hold(x.by[k])!=hold(at(r[k],ln))).sum() for k in ball)>max(3,.12*ln): why['ball in hand at another time']+=1; continue
    for i,h in enumerate(x.ids):
        nm=A[0][h].split('.',1)[1]
        if nm.startswith('AngleOfInterest'): continue
        if nm=='AITrajectory.q':
            z=qm(np.tile(dq,(c,1)),y.by[nm]); end=qm(x.by[nm][-1],z[-1]*J); end=end*(1 if end[3]>=0 else -1); an=2*np.arctan2(end[1],end[3]); g=an*np.linspace(0,1,c); z=qm(np.stack([0*g,np.sin(g/2),0*g,np.cos(g/2)],1),z)
        elif nm=='AITrajectory.t': z=qr(np.tile(dq,(c,1)),y.by[nm]-y.by[nm][0])+t0; z=z+np.linspace(0,1,c)[:,None]*(V[-1,i-nq]-z[-1])
        else: z=r.get(nm)
        if z is None: continue
        z=res(np.asarray(z),ln,i<nq)
        if i<nq: q[:,i]=z
        elif i<nq+nv: V[:,i-nq]=z
        else: f[:,i-nq-nv]=z
    jmp=lambda u:np.degrees(2*np.arccos(np.clip(abs((u[1:]*u[:-1]).sum(-1)),0,1))).max()
    if jmp(q)>max(60,1.5*jmp(x.q)) or not np.isfinite(q).all() or not np.isfinite(V).all() or not np.isfinite(f).all(): why['jumps']+=1; continue
    if not f.shape[1] or not nv: why['no numbers']+=1; continue
    OK[A14[n][0][0]]=(n,encode(q,V,f))
# two men: both or none
nn={v[0] for v in OK.values()}
for k in list(OK):
    n=OK[k][0]; p=re.match(r'(.*__P0)([12])$',n)
    if p and p[1]+('2' if p[2]=='1' else '1') in A14 and p[1]+('2' if p[2]=='1' else '1') not in nn: del OK[k]; why['partner fell out']+=1
print(len(O),'chosen',len(OK),'made',why)
key=lambda v:(lambda g:'%08x%04x%04x'%(g['Data1'],g['Data2'],g['Data3'])+bytes(g['Data4']).hex())(v['__guid']); done=set()
for a,b in(('b2/common_clip.cba','b3/common_clip.cba'),('b2/common_l.cba','b3/common.cba')):
    used=[]
    def ch(v):
        k=key(v)
        if k in OK: used.append(k); return OK[k][1]
    src=open(a,'rb').read(); out=rewrite(src,ch); os.makedirs('b3',exist_ok=True); open(b,'wb').write(out); print(b,len(used),'written',len(src),len(out)); done|=set(used)
pickle.dump([OK[k][0] for k in done],open('batch3.pk','wb'))
