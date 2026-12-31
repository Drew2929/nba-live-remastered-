"""Which of LIVE 18's new takes can take the place of LIVE 14's clip as it is: same length, same way, same start and end, same feet, same dribble."""
from cmpc import *; import sys
R=pickle.load(open('cmp.pk','rb'))
def yawt(c): q=c.by['AITrajectory.q']; return np.degrees(np.unwrap(2*np.arctan2(q[:,1],q[:,3])))
def pd(a,b): return np.degrees(2*np.arccos(np.clip(abs((a*b).sum(-1)),0,1))).mean()
def feet(c): return c.by['LeftFoot.height']-c.by['RightFoot.height'] if 'LeftFoot.height' in c.by and 'RightFoot.height' in c.by else None
def local(c):
    t=c.by['AITrajectory.t']; q=c.by['AITrajectory.q'][0]*np.array([-1,-1,-1,1]); from fk import qr
    return qr(np.tile(q,(len(t),1)),t-t[0])
out=[];why=collections.Counter()
for n,m,d,s,a,b in R:
    if d<4: why['same take']+=1; continue
    x,y=clip(D4[A14[n][0][0]],A),clip(D8[B18[m][0][0]],B)
    if abs(a-b)>max(3,.12*a): why['length']+=1; continue
    p,q=feat(x),feat(y); st,en=pd(p[0],q[0]),pd(p[-1],q[-1])
    if 'AITrajectory.t' not in x.by or 'AITrajectory.t' not in y.by: why['no way']+=1; continue
    u,v=local(x),local(y); far=np.linalg.norm(u[-1]-v[-1]); way=np.linalg.norm(np.diff(u,axis=0),axis=1).sum(); ya=abs((yawt(x)[-1]-yawt(x)[0])-(yawt(y)[-1]-yawt(y)[0]))
    if far>max(1.0,.18*way): why['goes elsewhere']+=1; continue
    if ya>20: why['turns otherwise']+=1; continue
    ball=None
    if n.startswith('PhysDrb') and 'BallEffectorAux.t' in x.by:
        k=min(a,b); h=np.corrcoef(np.interp(np.linspace(0,1,40),np.linspace(0,1,a),x.by['BallEffectorAux.t'][:,1]),np.interp(np.linspace(0,1,40),np.linspace(0,1,b),y.by['BallEffectorAux.t'][:,1]))[0,1]; ball=h
        if h<.8: why['dribble out of step']+=1; continue
    if st>28 or en>28: why['other pose at start or end']+=1; continue
    out.append((n,m,d,a,b,round(st),round(en),round(far,1))); why['FITS']+=1
print(why); print(collections.Counter('_'.join(o[0].split('_')[:3]) for o in out).most_common(40)); pickle.dump(out,open('fits.pk','wb'))
