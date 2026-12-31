"""LIVE 18's dribble moves in LIVE 14's: LIVE 14's start (from the bounce to the hand), then LIVE 18's move; the same number of pictures; tags, path and stretches worked out anew."""
import sys; from evt import *; from warp import warp; from retag import Edit; import move, fk; from enc import encode
KIND=sys.argv[1] if len(sys.argv)>1 else 'Stop'
def yaw_(c): return np.unwrap(2*np.arctan2(c.by['AITrajectory.q'][:,1],c.by['AITrajectory.q'][:,3]))
class R_: pass
def build(x,y,blend=4):
    """arrays of the new clip in x's channels; frame of the junction; y's first used frame"""
    i,j=first(hold(x)),first(hold(y)); F=len(x.q); y.P={}; fk.fk(y); r=move.full18(y); n=min(F-i,len(y.q)-j); nq,nv=x.q.shape[1],x.V.shape[1]; q,V,f=x.q.copy(),x.V.copy(),x.f.copy()
    J=np.array([-1,-1,-1,1.]); q0,t0=x.by['AITrajectory.q'][i],x.by['AITrajectory.t'][i]; dq=move.qm(q0,y.by['AITrajectory.q'][j]*J); w=np.ones(n); w[:blend]=move.ease(blend)
    for k,c in enumerate(x.ids):
        nm=A[0][c].split('.',1)[1]
        if nm.startswith('AngleOfInterest'): continue
        if nm=='AITrajectory.q': z=move.qm(np.tile(dq,(n,1)),y.by[nm][j:j+n]); wz=w
        elif nm=='AITrajectory.t': z=move.qr(np.tile(dq,(n,1)),y.by[nm][j:j+n]-y.by[nm][j])+t0; wz=np.ones(n)
        else: z=r.get(nm); z=None if z is None else np.asarray(z)[j:j+n]; wz=w
        if z is None: continue
        a=(q[:,k] if k<nq else V[:,k-nq] if k<nq+nv else f[:,k-nq-nv]); m=a[i:i+n]
        a[i:i+n]=move.mixq(m,z,wz) if k<nq else m+(z-m)*(wz[:,None] if z.ndim==2 else wz)
        a[i+n:]=a[i+n-1]           # never reached: the exit comes before
    c=R_(); c.q,c.V,c.f=q,V,f; c.ids=x.ids; c.G=A; c.by={}
    for k,d in enumerate(x.ids): c.by[A[0][d].split('.',1)[1]]=q[:,k] if k<nq else V[:,k-nq] if k<nq+nv else f[:,k-nq-nv]
    return c,i,j,n
def make(kind,Ed,verbose=True):
    P=[z for k,v in pickle.load(open('dq.pk','rb')).items() if k[0]==kind for z in v]; X=X_; W=W_; new={}; why=collections.Counter(); gain=[]
    allE=collections.defaultdict(set)
    for i_,j_,p,qq,d,n,m in P:
        T=tags(X,W,n)
        if len(T)!=1: why['several sequences']+=1; continue
        if qq>p-3: why['LIVE 18 not quicker']+=1; continue
        L,tg,sq=T[0]; x=clip(D4[A14[n][0][0]],A); F=len(x.q)
        if abs(L-2*(F-1))>2: why['only part of the clip is used']+=1; continue
        y=clip(D8[B18[m][0][0]],B); c,i,j,k=build(x,y); con,b,on=events(c); E=[t for t in tg if 'BranchOut' in t[0] and t[5]=='End']
        b18=[t[2] for t in tags_18.get(n,[]) if 'BranchOut' in t[0] and t[5]=='End']; want=i+qq-1 if not b18 else max(i+qq-1,b18[0]/2-j+i-5)
        cand=[z for z in b if z>=want and z<i+k-4]
        if not cand or not E: why['no bounce to leave at']+=1; continue
        e=cand[0]; old=E[0][2]/2
        if e>old-4: why['no gain']+=1; continue
        wp=warp(X,W,n)
        if len(wp)!=1: why['warps %d'%len(wp)]+=1; continue
        new[n]=(c,i,k,e,old,E[0][6],tg,L,wp[0],con,b,on,x); allE[E[0][6]].add(e)
    # an exit shared by two moves: only if both leave at the same picture
    use=collections.defaultdict(set)
    for (t,nm),kk in X.by.items(): pass
    out={}
    for n,(c,i,k,e,old,g,tg,L,wp,con,b,on,x) in new.items():
        if len(W[bytes.fromhex(g)])>1 and Ed is not None:
            others=[a for a in W[bytes.fromhex(g)]]; e=max(allE[g]) if len(allE[g])>=len(others) else None
            if e is None or not any(abs(e-z)<=1 for z in b): why['exit shared']+=1; continue
        F=len(c.q); P0=rel0(c,ballworld(c)); rel=[z for z in range(F-1) if on[z] and not on[z+1]]; five=sorted([t for t in tg if t[0]=='BBallBoneMarkerTag' and X.v(bytes.fromhex(t[6]))['MarkerID']==5],key=lambda t:t[2]); two=sorted([t for t in tg if t[0]=='BBallBoneMarkerTag' and X.v(bytes.fromhex(t[6]))['MarkerID']==2],key=lambda t:t[2]); touch=sorted([t for t in tg if t[0]=='TouchTag'],key=lambda t:t[2])
        def pos(g,f): 
            k_=bytes.fromhex(g); a=Ed.field(k_,'Pos'); struct.pack_into('>3f',Ed.d,a,*map(float,P0[f]))
        def put(L_,ev):
            for q_,t in enumerate(L_):
                f=ev[q_] if q_<len(ev) else F-1; Ed.set(bytes.fromhex(t[6]),'Time',2*f); pos(t[6],f)
        put(five,con); put(two,rel)
        for t in touch:
            f=con[min(range(len(five)),key=lambda q_:abs(five[q_][2]-t[2]))] if five and min(range(len(five)),key=lambda q_:abs(five[q_][2]-t[2]))<len(con) else F-1; kk=bytes.fromhex(t[6]); Ed.set(kk,'Time',2*f); p=P0[f]; Ed.set(kk,'Distance',np.hypot(p[0],p[2])); Ed.set(kk,'Height',p[1]); Ed.set(kk,'Angle',-np.arctan2(p[2],p[0]))
        kk=bytes.fromhex(g); Ed.set(kk,'Time',2*e); Ed.set(kk,'Trigger',2*e); Ed.set(kk,'Length',min(2*(F-1-e),2*(i+k-1-e))+0.0 if i+k<F else 2*(F-1-e)); 
        for t in tg:
            if t[0] in('FootPlantTag','BBallToggleMirrorTag') and t[2]: Ed.set(bytes.fromhex(t[6]),'Time',round(t[2]*e/old))
        # the path
        z,O,pp,v,ws,_,_=wp; o,_,_=Ed.at[z]; Po=np.array(v['Pose']); told=x.by['AITrajectory.t']; tn=c.by['AITrajectory.t']; N=len(Po)
        A1=(told-told[0])[:N][:,[0,2]]; M,*_=np.linalg.lstsq(A1,Po[:,[0,2]]-Po[0,[0,2]],rcond=None); fit=abs(A1@M-(Po[:,[0,2]]-Po[0,[0,2]])).max()
        if fit>.3: why['path not understood']+=1; continue
        nx=(tn-tn[0])[:N][:,[0,2]]@M+Po[0,[0,2]]; ny=yaw_(c)[:N]-yaw_(x)[0]+Po[0,1]; g_=np.minimum(np.arange(N)*old/e,N-1); ph=np.interp(g_,np.arange(N),Po[:,3])
        for q_ in range(N): struct.pack_into('>4f',Ed.d,o+pp+16*q_,float(nx[q_,0]),float(ny[q_]),float(nx[q_,1]),float(ph[q_]))
        vel=np.gradient(nx,axis=0)/2; ang=np.arctan2(vel[:,1],vel[:,0]); sp=np.linalg.norm(vel,axis=1); S=v['Segments']; cut=[S[0][1]['StartT']]+[s['EndT'] for _,s in S]; cut=[cut[0]]+[min(round(a*e/old/2)*2,cut[-1]) for a in cut[1:-1]]+[cut[-1]]
        for q_,(r_,s) in enumerate(S):
            a_,b_=cut[q_],cut[q_+1]; fa,fb=min(int(a_/2),N-1),min(int(b_/2),N-1); W_n={'StartT':a_,'EndT':b_,'NormalizedT':b_-a_,'StartMoveAngle':ang[fa] if sp[fa]>.01 else s['StartMoveAngle'],'EndMoveAngle':ang[fb] if sp[fb]>.01 else s['EndMoveAngle'],'StartSpeed':sp[fa],'EndSpeed':sp[fb]}
            if q_==0: W_n['StartMoveAngle']=s['StartMoveAngle']
            for f in ws['fields']:
                if f['name'] in W_n: struct.pack_into('>f',Ed.d,o+r_+f['off'],float(W_n[f['name']]))
        out[n]=c; gain.append((old,e))
    g=np.array(gain); 
    if len(g): print(kind,len(P),'pairs ->',len(out),'made; leaves after %.2f -> %.2f s'%(g[:,0].mean()/30,g[:,1].mean()/30),dict(why))
    else: print(kind,'none',dict(why))
    return out
X_=g14(); W_=users(X_)
tags_18={r[0]:(r[7][0][1] if r[7] else []) for r in pickle.load(open('bo.pk','rb'))}
if __name__=='__main__':
    Ed=Edit('common_catch.cba'); O={}
    for k in KIND.split(','): O.update(make(k,Ed))
    pickle.dump({A14[n][0][0]:(n,encode(c.q,c.V,c.f)) for n,c in O.items()},open('drbclips.pk','wb')); open('common_d1.cba','wb').write(Ed.d); print(len(O))
    from stick import sheet
    S=[]
    for n in list(O)[:4]:
        x=clip(D4[A14[n][0][0]],A); z=O[n]; z.name=n; S+=[('14 '+n,x),('new',z)]
    sheet(S,range(0,40,3),'d1.png')
