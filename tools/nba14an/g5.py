"""Batch 2, second sieve: new to the eye, players of one scene cut alike, ball in hand at the same time."""
from g4 import *; import move, fk as FK
def sub(y,s,e):
    c=C(); c.__dict__.update(y.__dict__); c.by={k:v[s:e] for k,v in y.by.items()}; c.q,c.V,c.f=y.q[s:e],y.V[s:e],y.f[s:e]; c.P={}; return c
def at(v,n): 
    g=np.linspace(0,len(v)-1,n); i=np.floor(g).astype(int); j=np.minimum(i+1,len(v)-1); w=(g-i).reshape((-1,)+(1,)*(v.ndim-1)); return v[i]+(v[j]-v[i])*w
def hold(w):
    """which pictures the hand has the ball"""
    return w<.45
if __name__=='__main__':
    O={o[0]:o for o in pickle.load(open('fits2.pk','rb'))}; why=collections.Counter(); keep={}; BA=('RightBallAux.weight','LeftBallAux.weight')
    for n,o in O.items():
        n,m,a,b,s,e=o[:6]; x,y=clip(D4[A14[n][0][0]],A),clip(D8[B18[m][0][0]],B); g=re.sub('__P0[12]$','',n); pair=n!=g
        if pair and not n.startswith('PhysDrb'):
            mate=n[:-1]+('2' if n[-1]=='1' else '1')
            if mate in A14:
                if mate not in O: why['partner does not fit']+=1; continue
                p=O[mate]
                if (p[4],p[5])!=(s,e):
                    if abs(p[4]-s)>3 or abs(p[5]-e)>3 or p[3]!=b: why['partner cut otherwise']+=1; continue
                    s,e=max(s,p[4]),min(e,p[5])
        z=sub(y,s,e); d=np.degrees(2*np.arccos(np.clip(abs((at(feat(z),a)*feat(x)).sum(-1)/np.maximum(np.linalg.norm(at(feat(z),a),axis=-1),1e-6)),0,1))).mean()
        ball=[k for k in BA if k in x.by]; note=''
        if ball and not n.startswith(('screen','loco','BoxOut','jb_')):
            try: r=move.full18(z)
            except Exception as E: why['ball missing in 18: '+n.split('_')[0]]+=1; continue
            off=0; far=0
            for k in ball:
                h,i=hold(x.by[k]),hold(at(r[k],a)); off=max(off,(h!=i).sum())
            if n.startswith('PhysDrb'):
                c=np.corrcoef(x.by['BallEffectorAux.t'][:,1],at(z.by['BallEffectorAux.t'],a)[:,1])[0,1]
                if c<.8: why['dribble out of step']+=1; continue
            if off>max(3,.1*a): why['ball in hand at another time: '+n.split('_')[0]]+=1; continue
            note=off
        if d<4: why['same take, nothing new']+=1; continue
        why['GOOD']+=1; keep[n]=(n,m,a,b,s,e,round(d),note)
    # both or none
    for n in list(keep):
        mate=n[:-1]+('2' if n[-1]=='1' else '1')
        if re.search('__P0[12]$',n) and not n.startswith('PhysDrb') and mate in A14 and mate not in keep: why['partner fell out: %s'%('same take' )]+=1
    print(why); print(collections.Counter('_'.join(k.split('_')[:3]) for k in keep).most_common(50)); pickle.dump(list(keep.values()),open('fits3.pk','wb'))
