"""same takes in 14 and 19: what EA changed when the body changed"""
import pickle,glob,numpy as np,sys; from cmpc import clip,A14,U; from fk import *; from dof import table; import cache
C=table('r19.pk')
if __name__=='__main__':
    from chk import A
    out,same=pickle.load(open('cm19.pk','rb')); n4={o[0]:o[2] for o in out}; S=[(n,o[0][0]) for n,o,_ in out if o[0][1]<8 and o[0][4]==n4[n]]; rng=np.random.default_rng(1); S=[S[i] for i in rng.permutation(len(S))[:140]]; A19=pickle.load(open(U+'c19.pk','rb'))
    w4={A14[n][0][0]:n for n,_ in S}; w9={A19[m][0][0]:m for _,m in S}; R4={};R9={}
    for f in('common_clip','common'):
        for k,r in cache.recs(U+'x14/%s.cba'%f):
            if k in w4: R4[w4[k]]=cache.one(r,A)
    for i in range(10):
        for k,r in cache.recs(U+'x19/common_clip%d.cba'%i):
            if k in w9: R9[w9[k]]=cache.one(r,C)
    pickle.dump((S,R4,R9),open('pair19.pk','wb')); print(len(S),len(R4),len(R9))
    D={}
    for n,m in S:
        if n not in R4 or m not in R9: continue
        x,y=clip(R4[n],A),clip(R9[m],C)
        try: P,Q=fk(x),fk(y)
        except Exception as e: continue
        if len(x.q)!=len(y.q): continue
        for j in('Hips','LeftHand','RightHand','LeftFoot','RightFoot','LeftForeArm','LeftLeg','Head','Spine3','LeftArm'): D.setdefault(j,[]).append((P[j],Q[j],P['Hips'],Q['Hips'],P['Spine3'],Q['Spine3']))
        for j in('LeftHand','RightHand','LeftFoot','Spine3','Head'): D.setdefault('rot '+j,[]).append(np.degrees(2*np.arccos(np.clip(abs((x.Q[j]*y.Q[j]).sum(-1)),0,1))))
    for j,v in D.items():
        if j.startswith('rot'): print(j,np.median(np.concatenate(v)).round(2)); continue
        p,q=(np.concatenate([a[k] for a in v]) for k in(0,1)); d=p-q; hp,hq=(np.concatenate([a[k] for a in v]) for k in(2,3)); print('%-12s'%j,'14-19 median',np.median(d,0).round(3),'spread',np.median(abs(d-np.median(d,0)),0).round(3),'| to the hips',np.median((p-hp)-(q-hq),0).round(3),'| height fit a*y+b',np.polyfit(q[:,1],p[:,1],1).round(3))
