"""LIVE 18's crossfade lengths for the same move and the same exit, where LIVE 14's differs: the tag points at another blend of LIVE 14's own."""
from retag import *; import json
X=g14(); src=sys.argv[1]; E=Edit(src); R=pickle.load(open('bo.pk','rb')); bo=lambda T:[x for q in T[:1] for x in q[1] if 'BranchOut' in x[0]]
P=collections.defaultdict(dict)
for k in X.R:
    t=X.R[k][1]['name']
    if t in('AccelBlendAsset','BlendCurveAsset'):
        v=X.v(k); bt=v.get('BlendTime'); 
        w=[a for a in ('WeightCurves','DofWeightCurves') if isinstance(v.get(a),dict) and X.key(v[a]) in X.R]
        if not w and k in E.at: P[t].setdefault(bt,k)
print({t:sorted(p) for t,p in P.items()})
SK=re.compile(r'^(livearena|pw_|ncaa|ref|mascot|crd|ft_|postwhistle|11land|intfoul|n_|nis)',re.I); todo={}; sh=collections.defaultdict(set)
for r in R:
    n=r[0]
    if SK.match(n): continue
    a={x[5]:x for x in bo(r[6])}; b={x[5]:x for x in bo(r[7])}
    for t in set(a)&set(b):
        x,y=a[t],b[t]
        if not x[4] or not y[4] or not x[4][1] or not y[4][1] or abs(x[4][1]-y[4][1])<1.5: continue
        if x[4][1]<=y[4][1]: continue      # only quicker handovers; longer ones would hold a man back
        sh[x[6]].add(n); todo.setdefault(x[6],[]).append((y[4][1],x[4][1],x[4][0],n,t))
n=0; fam=collections.Counter(); skip=0
for g,v in todo.items():
    k=bytes.fromhex(g); want=max(max(x[0] for x in v),8.0); ty=v[0][2]; have=[bt for bt in P.get(ty,{}) if bt and bt>=want-1]
    if not have or k not in E.at: skip+=1; continue
    bt=min(have); 
    if bt>=v[0][1]-1: skip+=1; continue
    a=E.field(k,'BlendAsset'); E.d[a:a+16]=P[ty][bt]; n+=1; fam['_'.join(v[0][3].split('_')[:2]).lower()+' '+v[0][4]]+=1
print(n,'exits blend quicker',skip,'left',fam.most_common(24)); open(sys.argv[2],'wb').write(E.d)
