"""Dribble moves of both games: how soon after the ball is in the hand is the player on his new way?"""
from drb import *
R=[r for r in pickle.load(open('bo.pk','rb')) if r[0].startswith('PhysDrb') and r[0].split('_')[1] in('Turn','FirstStep','Stop','FaceTrans','AutoCross')]
def hold(c): D=np.minimum(*[np.linalg.norm(c.by[s+'PalmAux.t'],axis=1) for s in('Left','Right')]); return D<.62
def first(on):
    for i in range(len(on)-2):
        if on[i] and on[i+1]: return i
def react(c,f0,stop):
    v=speed(c)[:,[0,2]]; F=len(v); e=v[-6:-1].mean(0); se=np.linalg.norm(e)
    for f in range(f0,F-2):
        s=np.linalg.norm(v[f])
        if stop:
            if s<2.5: return f-f0
        elif s>.7*se and v[f]@e/(s*se+1e-6)>.94: return f-f0
if __name__=='__main__':
    T=collections.defaultdict(list); miss=0
    for n,m,d,s,a,b,t4,t8 in R:
        x,y=D4.get(A14[n][0][0]),D8.get(B18[m][0][0])
        if not x or not y: continue
        x,y=clip(x,A),clip(y,B)
        if 'LeftPalmAux.t' not in x.by or 'LeftPalmAux.t' not in y.by: continue
        i,j=first(hold(x)),first(hold(y)); st='_Stop_' in n
        if i is None or j is None: miss+=1; continue
        p,q=react(x,i,st),react(y,j,st)
        if p is None or q is None: miss+=1; continue
        T[n.split('_')[1],'new' if d>=6 else 'same'].append((i,j,p,q,d,n,m))
    pickle.dump(dict(T),open('dq.pk','wb')); print('could not judge',miss)
    for k,v in sorted(T.items()): w=np.array([z[:4] for z in v]); print(k,len(v),'ball in hand at %.1f / %.1f; on the new way after: LIVE 14 %.2f s, LIVE 18 %.2f s; 18 quicker in %d, slower in %d'%(w[:,0].mean(),w[:,1].mean(),w[:,2].mean()/30,w[:,3].mean()/30,(w[:,3]<w[:,2]-1).sum(),(w[:,3]>w[:,2]+1).sum()))
