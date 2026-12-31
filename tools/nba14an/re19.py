"""LIVE 19's movements for LIVE 14's body, the way EA did it between the two games: hands, head and soles stay where they are in the world;
the hips sit .157 ft lower, the back has fixed turns, arms and legs are bent anew (two bones)."""
from pair19 import *; from chk import A,B
inv=lambda q:q*np.array([-1,-1,-1,1.]); norm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
BACK=['Spine','Spine1','Spine2','Spine3','Neck','Neck1','Head','LeftShoulder','RightShoulder','LeftToeBase','RightToeBase']
par14={n:(A[3][p][0] if p>=0 else None) for n,p in A[3]}
def learn():
    S,R4,R9=pickle.load(open('pair19.pk','rb')); K={}; acc={j:[] for j in BACK}; ft={s:[] for s in('Left','Right')}; fr={s:[] for s in('Left','Right')}; hip=[]
    for n,m in S:
        if n not in R4 or m not in R9: continue
        x,y=clip(R4[n],A),clip(R9[m],C)
        if len(x.q)!=len(y.q): continue
        P,Q=fk(x),fk(y); hip.append(P['Hips']-Q['Hips'])
        for j in BACK:
            if j+'.q' in x.by and j+'.q' in y.by: r=qm(inv(y.by[j+'.q']),x.by[j+'.q']); acc[j].append(r*np.sign(r[:,3:]+1e-12))
            else: # one of them has it at rest
                a,b=x.Q.get(j),y.Q.get(j)
        for s in ft: ft[s].append(qr(inv(y.Q[s+'Foot']),P[s+'Foot']-Q[s+'Foot'])); r=qm(inv(y.Q[s+'Foot']),x.Q[s+'Foot']); fr[s].append(r*np.sign(r[:,3:]+1e-12))
    for j,v in acc.items():
        if not v: print(j,'has no channel in both'); continue
        v=np.concatenate(v); q=norm(np.median(v,0)); K[j]=q; print('%-13s'%j,'turn %.1f leaves %.2f'%(np.degrees(2*np.arccos(min(1,abs(q[3])))),np.median(np.degrees(2*np.arccos(np.clip(abs(v@q),0,1))))))
    for s in ft: v=np.concatenate(ft[s]); K['ft'+s]=np.median(v,0); r=np.concatenate(fr[s]); K['fr'+s]=norm(np.median(r,0)); print(s,'foot',K['ft'+s].round(3),'leaves',np.median(abs(v-K['ft'+s]),0).round(3),'turn leaves %.2f'%np.median(np.degrees(2*np.arccos(np.clip(abs(r@K['fr'+s]),0,1)))))
    K['hip']=np.median(np.concatenate(hip),0); print('hips',K['hip'].round(3)); pickle.dump(K,open('k19.pk','wb')); return K
if __name__=='__main__': learn(); print(sorted(set(k for k in clip(pickle.load(open('pair19.pk','rb'))[1].popitem()[1],A).by if str(k).endswith('.q')))[:60])

class ZZ: pass
def axes(x,y,z):
    """turn whose axes are x, y, z (world)"""
    m=np.stack([x,y,z],-1); t=m[:,0,0]+m[:,1,1]+m[:,2,2]; q=np.zeros((len(m),4))
    q[:,3]=np.sqrt(np.maximum(0,1+t))/2; q[:,0]=np.sqrt(np.maximum(0,1+m[:,0,0]-m[:,1,1]-m[:,2,2]))/2*np.sign(m[:,2,1]-m[:,1,2]+1e-12); q[:,1]=np.sqrt(np.maximum(0,1-m[:,0,0]+m[:,1,1]-m[:,2,2]))/2*np.sign(m[:,0,2]-m[:,2,0]+1e-12); q[:,2]=np.sqrt(np.maximum(0,1-m[:,0,0]-m[:,1,1]+m[:,2,2]))/2*np.sign(m[:,1,0]-m[:,0,1]+1e-12)
    return norm(q)
def ik(R,T,pole,L1,L2):
    """the middle joint: at L1 from R and L2 from T, as near to pole as can be"""
    d=T-R; D=np.linalg.norm(d,axis=1,keepdims=True); Dm=np.clip(D,abs(L1-L2)+1e-3,(L1+L2)*.9995); u=d/np.maximum(D,1e-9); a=(L1**2-L2**2+Dm**2)/(2*Dm); h=np.sqrt(np.maximum(L1**2-a**2,0)); p=pole-R; p=p-(p*u).sum(1,keepdims=True)*u; return R+u*a+norm(p)*h
def swing(q,x_new):
    """turn q (world) by the least so that its x axis points along x_new"""
    x=qr(q,np.tile([1.,0,0],(len(q),1))); c=np.cross(x,x_new); w=1+(x*x_new).sum(1); r=norm(np.concatenate([c,w[:,None]],1)); return qm(r,q)
def to14(y,K=None):
    """clip of LIVE 19 -> dict of channels (LIVE 14's body)"""
    K=K or pickle.load(open('k19.pk','rb')); Q=fk(y); W=y.Q; r={k:v for k,v in y.by.items() if isinstance(k,str)}; F=len(y.q); rep=lambda a:np.tile(a,(F,1))
    # new local turns of the back
    for j in('Spine','Spine1','Spine2','Spine3','Neck','LeftShoulder','RightShoulder','LeftToeBase','RightToeBase'):
        if j+'.q' in y.by: r[j+'.q']=qm(y.by[j+'.q'],rep(K[j]))
    # world of the new body: walk LIVE 14's skeleton
    z=ZZ(); z.__dict__.update(y.__dict__); z.G=A; z.by=dict(r); hip='CenterOfMass.t'; 
    sk=dict((n,(p,i)) for i,(n,p) in enumerate(A[3])); names=[n for n,_ in A[3]]; invn={}
    for a,b in A[0].items():
        if '.' in b: invn.setdefault(b.split('.',1)[1],a)
    P={};R={}
    def loc(j):
        q=z.by.get(j+'.q'); t=z.by.get(j+'.t')
        if q is None: a=A[1].get(invn.get(j+'.q')); q=rep(np.array(a if a else (0,0,0,1),float))
        if t is None: a=A[1].get(invn.get(j+'.t')); t=rep(np.array(a if a else (0,0,0),float))
        return q,t
    def put(j):
        p,_=sk[j]; q,t=loc(j)
        if p<0: P[j],R[j]=t,q
        else: pn=names[p]; (pn in P) or put(pn); P[j]=P[pn]+qr(R[pn],t); R[j]=qm(R[pn],q)
    # where the hips' height is kept
    put('Hips'); want=Q['Hips']+K['hip']; e=want-P['Hips']
    if 'CenterOfMass.t' in z.by or 'Hips.t' in z.by:
        j='Hips' if 'Hips.t' in z.by else 'CenterOfMass'; pn=names[sk[j][0]]; r[j+'.t']=z.by[j+'.t']+qr(inv(R[pn]),e); z.by=dict(r); P.clear(); R.clear(); put('Hips')
    for j in('Spine3','LeftShoulder','RightShoulder','Neck','Neck1'): put(j) if j in sk else 0
    # the head looks where it looked
    if 'Neck1' in R and 'Head.q' in y.by: r['Head.q']=qm(inv(R[names[sk['Head'][0]]]),W['Head'])
    for s in('Left','Right'):
        for a,b,c,t in((s+'Arm',s+'ForeArm',s+'Hand',Q[s+'Hand']),(s+'UpLeg',s+'Leg',s+'Foot',Q[s+'Foot']+qr(W[s+'Foot'],rep(K['ft'+s])))):
            pn=names[sk[a][0]]; (pn in P) or put(pn); R0=P[pn]+qr(R[pn],loc(a)[1]); L1=np.linalg.norm(loc(b)[1][0]); L2=np.linalg.norm(loc(c)[1][0]); m=ik(R0,t,Q[b],L1,L2)
            x1,x2=norm(m-R0),norm(t-m); sg=np.sign(y.by[b+'.q'][:,2:3]*np.sign(y.by[b+'.q'][:,3:4]+1e-12)); zz=np.cross(x1,x2)*sg   # the hinge: only about its z
            old=W[a]; oz=qr(old,rep([0.,0,1.])); zz=np.where(np.linalg.norm(zz,axis=1,keepdims=True)>.03,norm(zz),norm(oz-(oz*x1).sum(1,keepdims=True)*x1)); zz=norm(zz-(zz*x1).sum(1,keepdims=True)*x1)
            q1=axes(x1,np.cross(zz,x1),zz) if c.endswith('Hand') else swing(old,x1); q2=swing(q1 if c.endswith('Hand') else W[b],x2); q3=W[c] if c.endswith('Hand') else qm(W[c],rep(K['fr'+s])); r[a+'.q']=qm(inv(R[pn]),q1); r[b+'.q']=qm(inv(q1),q2); r[c+'.q']=qm(inv(q2),q3)
    for s in('Left','Right'):
        an=Q[s+'Foot']+qr(W[s+'Foot'],rep(K['ft'+s]))
        for k,v in(('AnkleEffectorAux.t',lambda o:o+(an-Q[s+'Foot'])),('AnkleEffectorAux.q',lambda o:qm(o,rep(K['fr'+s])))):
            if s+k in y.by: r[s+k]=v(y.by[s+k])
        if s+'Foot.height' in y.by: r[s+'Foot.height']=y.by[s+'Foot.height']+.127
        if s+'HandAux.t' in y.by: r[s+'HandAux.t']=y.by[s+'HandAux.t']+qr(inv(W['Hips']),rep(-K['hip']))
    return r
