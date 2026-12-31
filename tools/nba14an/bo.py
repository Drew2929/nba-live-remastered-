import pickle,sys,collections,numpy as np; from graph import *
def users(X):
    W=collections.defaultdict(set); n=16 if X.e=='>' else 8; keys=set(X.R)
    for k,(T,t,b,p) in X.R.items():
        for o in range(32,len(b)-n+1,8):
            q=b[o:o+n]
            if q in keys and q!=k: W[q].add(k)
    return W
def tags(X,W,name):
    """[(sequence length, [(tag type, name, time, length, blend type, blend time, branch type name)])] of the clip's sequences"""
    k=X.by.get(('ClipControllerAsset',name)); out=[]
    if k is None: return out
    for u in W[k]:
        if X.R[u][1]['name']!='ActorControllerAsset': continue
        v=X.v(u); L=[]; seen=set()
        def coll(k2):
            if k2 not in X.R or k2 in seen: return
            seen.add(k2); w=X.v(k2); n=w['_types'][0]
            if 'Collection' in n:
                for f in('TagCollectionKeys','TagKeys'):
                    for g in (w.get(f) if isinstance(w.get(f),list) else []): coll(X.key(g))
            else:
                t=w.get('Time',w.get('StartLinkOffset')); le=w.get('Length',w.get('EndLinkOffset',w.get('Duration'))); bl=None;bt=None
                if 'BlendAsset' in w:
                    q=X.key(w['BlendAsset']); bl=(X.v(q)['_types'][0],X.v(q).get('BlendTime')) if q in X.R else None
                if 'BranchTypeAsset' in w:
                    q=X.key(w['BranchTypeAsset']); bt=X.v(q).get('__name') if q in X.R else None
                L.append((n,w.get('__name'),t,le,bl,bt,k2.hex()))
        coll(X.key(v['TagCollectionSet'])); out.append((v.get('Length'),L,v.get('__name')))
    return out
def g14(): return G([U+'x14/common.cba',U+'x14/common_clip.cba'],'>')
def g18(): return G([U+'x18/%s.cba'%n for n in ['common','common_containers_warps','common_tags']+['common_clip%d'%i for i in range(10)]],'<')
if __name__=='__main__':
    M=pickle.load(open('cmp.pk','rb')); X=g14(); WX=users(X); Y=g18(); WY=users(Y); R=[]
    for n,m,d,s,a,b in M: R.append((n,m,d,s,a,b,tags(X,WX,n),tags(Y,WY,m)))
    pickle.dump(R,open('bo.pk','wb'))
    bo=lambda T:[x for q in T[:1] for x in q[1] if 'BranchOut' in x[0]]
    c4=collections.Counter(x[5] for r in R for x in bo(r[6])); c8=collections.Counter(x[5] for r in R for x in bo(r[7])); print(c4.most_common(15)); print(c8.most_common(25))
    print('blends 14',collections.Counter(x[4] for r in R for x in bo(r[6])).most_common(14)); print('blends 18',collections.Counter(x[4] for r in R for x in bo(r[7])).most_common(14))
