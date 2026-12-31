"""features of every clip without a partner: length, way, turn, pose at start/middle/end, ball -> ft/14.pk, ft/18.pk"""
from cache import *; from cmpc import A14,B18,M,clip,feat; import collections,re
from g4 import yawt,local
SKIP=re.compile(r'^(crd|stcrd|crowd|bench|livearena|face_|ncaa_coach|nis|pw_|11?ref|ref_|venue|coach|dance|subs|jb_|col_shot|ptm_|col_dunkon|sfx|cam)',re.I)
def f(d,G):
    c=clip(d,G); p=feat(c)
    if p is None or 'AITrajectory.t' not in c.by or len(p)<5: return None
    n=len(p); g=np.linspace(0,n-1,9).round().astype(int); y=yawt(c); l=local(c); b=c.by.get('BallEffectorAux.t'); 
    return dict(name=d['name'],n=n,pose=p[g].astype('f4'),way=l[g].astype('f4'),yaw=(y-y[0])[g].astype('f4'),ball=None if b is None else b[g].astype('f4'),bw=None if 'RightBallAux.weight' not in c.by else c.by['RightBallAux.weight'][g].astype('f4'))
def work2(a):
    path,want,G,out=a; R={}; bad=0
    for k,r in recs(path):
        if k in want:
            try:
                d=one(r,G)
                x=f(d,G) if d['ids'] else None
                if x: R[want[k]]=x
                else: bad+=1
            except Exception as e: bad+=1
    pickle.dump(R,open(out,'wb')); return path.split('/')[-1],len(R),bad
if __name__=='__main__':
    os.makedirs('ft',exist_ok=True); w4={v[0][0]:n for n,v in A14.items() if n not in M and not SKIP.match(n)}; mm=set(M.values()); w8={v[0][0]:n for n,v in B18.items() if n not in mm and not SKIP.match(n)}
    print(len(w4),len(w8),flush=True); L=[(U+'x18/common_clip%d.cba'%i,w8,B,'ft/18_%d.pk'%i) for i in range(10)]+[(U+'x14/%s.cba'%n,w4,A,'ft/14_%s.pk'%n) for n in('common_clip','common')]
    with mp.Pool(2) as p:
        for r in p.imap_unordered(work2,L[::-1]): print(r,flush=True)
