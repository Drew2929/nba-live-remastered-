"""Paired clips: same take or new, how long, how smooth."""
import pickle,glob,collections; from fk import *
U='/mnt/user-data/uploads/nba-live-14/lab14/an/'
A14=pickle.load(open(U+'c14.pk','rb')); B18=pickle.load(open(U+'c18.pk','rb')); M=pickle.load(open('pairs.pk','rb'))
D4={};D8={}
for f in glob.glob('ca/14_*.pk'): D4.update({k:v for k,v in pickle.load(open(f,'rb')).items() if isinstance(v,dict)})
for f in glob.glob('ca/18_*.pk'): D8.update({k:v for k,v in pickle.load(open(f,'rb')).items() if isinstance(v,dict)})
class C: pass
def clip(d,G):
    c=C(); c.name=d['name']; c.q,c.V,c.f=(d[k].astype(float) for k in 'qVf'); c.ids=d['ids'] or []; c.G=G; c.trim=d['trim']; c.end=d['end']; nq,nv=c.q.shape[1],c.V.shape[1]; c.ch={}
    for i,x in enumerate(c.ids): c.ch[x]=c.q[:,i] if i<nq else c.V[:,i-nq] if i<nq+nv else c.f[:,i-nq-nv]
    c.by={G[0].get(x,x).split('.',1)[1] if isinstance(G[0].get(x,x),str) else x:v for x,v in c.ch.items()}; return c
J=['LeftArm','LeftForeArm','RightArm','RightForeArm','LeftUpLeg','LeftLeg','RightUpLeg','RightLeg','Spine','Spine1','Hips']
def feat(c): return np.stack([c.by[j+'.q'] for j in J],1) if all(j+'.q' in c.by for j in J) else None
def dist(a,b):
    n=min(len(a),len(b)); s_,l_=(a,b) if len(a)<=len(b) else (b,a); best=(999,0)
    for s in range(0,len(l_)-len(s_)+1,1 if len(l_)-len(s_)<30 else 2):
        d=np.degrees(2*np.arccos(np.clip(abs((l_[s:s+len(s_)]*s_).sum(-1)),0,1))).mean()
        if d<best[0]: best=(d,s)
    return best
if __name__=='__main__':
    print(len(D4),len(D8)); R=[]
    for n,m in M.items():
        a=D4.get(A14[n][0][0]); b=D8.get(B18[m][0][0])
        if not a or not b or not a['ids'] or not b['ids']: continue
        x,y=clip(a,A),clip(b,B); p,q=feat(x),feat(y)
        if p is None or q is None: continue
        d,s=dist(p,q); R.append((n,m,d,s,len(p),len(q)))
    pickle.dump(R,open('cmp.pk','wb')); d=np.array([r[2] for r in R]); print(len(R),'compared; same take <4:',(d<4).sum(),'4-10:',((d>=4)&(d<10)).sum(),'new:',(d>=10).sum())
    g=collections.defaultdict(list)
    for r in R: g['_'.join(r[0].split('_')[:2]).lower()].append(r)
    for k,v in sorted(g.items(),key=lambda x:-len(x[1]))[:45]: e=np.array([r[2] for r in v]); print('%-28s %4d  same %3d  new %3d  length 14 %3.0f 18 %3.0f'%(k,len(v),(e<4).sum(),(e>=10).sum(),np.mean([r[4] for r in v]),np.mean([r[5] for r in v])))
