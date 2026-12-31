import pickle,collections,numpy as np
R=pickle.load(open('bo.pk','rb'))
def bo(T): return [(x[2],x[3],x[4],x[5]) for q in T[:1] for x in q[1] if 'BranchOut' in x[0] and x[5] and x[2] is not None]
skip=('Interaction','Pass','AbortToBlock','DefCounter')
g=collections.defaultdict(list)
for n,m,d,s,a,b,t4,t8 in R:
    A=[x[0] for x in bo(t4) if not any(k in x[3] for k in skip)]; B=[x[0] for x in bo(t8) if not any(k in x[3] for k in skip)]
    if not A or not B: continue
    sh=2*s if a>b else -2*s
    k='_'.join(n.split('_')[:2]).lower() if 'rec' not in n.lower()[:6] else 'REC'
    g[k,'same' if d<4 else 'new'].append((min(A),min(B),min(B)+sh,2*a,2*b,n))
for (k,c),v in sorted(g.items(),key=lambda x:-len(x[1]))[:34]:
    x=np.array([y[:5] for y in v]); print('%-26s %-5s %4d  first exit 14 %5.1f  18 %5.1f   earlier %3d later %3d   length %5.1f %5.1f'%(k,c,len(v),x[:,0].mean(),x[:,1].mean(),(x[:,1]<x[:,0]-1).sum(),(x[:,1]>x[:,0]+1).sum(),x[:,3].mean(),x[:,4].mean()))
