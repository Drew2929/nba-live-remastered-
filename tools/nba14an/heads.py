from g4 import *; import fk as FK, cache
def face(c):
    P=FK.fk(c); v=P['LeftUpLeg']-P['RightUpLeg']; return np.degrees(np.arctan2(v[:,0],v[:,2]))
def tr(c): q=c.by['AITrajectory.q']; return np.degrees(2*np.arctan2(q[:,1],q[:,3]))
w=lambda a:(np.asarray(a)+180)%360-180
if __name__=='__main__':
    b=pickle.load(open('batch1.pk','rb'))+pickle.load(open('batch2.pk','rb')); want={A14[n][0][0]:n for n in b}; N={}
    for k,r in cache.recs('b2/common_clip.cba'):
        if k in want: N[want[k]]=cache.one(r,A)
    pickle.dump(N,open('new12.pk','wb')); print(len(N),'read back'); bad=[]
    for n in b:
        x=clip(D4[A14[n][0][0]],A)
        if n not in N or 'AITrajectory.q' not in x.by: print('?',n); continue
        z=clip(N[n],A); a=w(face(x)-tr(x)); c=w(face(z)-tr(z)); d0=w(c[0]-a[0]); d1=w(c[-1]-a[-1]); t0=w(tr(z)[0]-tr(x)[0]); t1=w(tr(z)[-1]-tr(x)[-1])
        if max(abs(d0),abs(d1))>35 or abs(t0)>3 or abs(t1)>12: bad.append((n,int(d0),int(d1),int(t0),int(t1)))
    print(len(bad)); [print(x) for x in bad]
    for n in b:
        if 'dle' in n and 'ripleT' in n or 'heldball' in n: x,z=clip(D4[A14[n][0][0]],A),clip(N[n],A); print(n,'len',len(x.q),'traj yaw',tr(x)[[0,-1]].round(),tr(z)[[0,-1]].round(),'body',face(x)[[0,-1]].round(),face(z)[[0,-1]].round())
