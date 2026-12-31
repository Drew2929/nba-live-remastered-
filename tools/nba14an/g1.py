from graph import *; import time,collections
t=time.time(); X=G([U+'x14/common.cba',U+'x14/common_clip.cba'],'>'); print(len(X.R),time.time()-t)
# who points at whom
import re
def users(X):
    W=collections.defaultdict(set); n=16 if X.e=='>' else 8; keys=set(X.R)
    for k,(T,t,b,p) in X.R.items():
        for o in range(32,len(b)-n+1,8 if n==8 else 8):
            q=b[o:o+n]
            if q in keys and q!=k: W[q].add(k)
    return W
W=users(X); print('links',len(W),time.time()-t)
def show(X,W,name):
    k=X.by.get(('ClipControllerAsset',name)); print(name,k and k.hex()); 
    for u in W[k]:
        v=X.v(u); print('  used by',v['_types'][0],v.get('__name'),'len',v.get('Length'),'tracks',v.get('NumTracks'))
        ts=v.get('TagCollectionSet'); 
        if v['_types'][0]!='ActorControllerAsset': continue
        def coll(k2,ind):
            if k2 not in X.R: return
            w=X.v(k2); n=w['_types'][0]
            if 'Collection' in n:
                print(ind+n); [coll(X.key(g),ind+'  ') for f in('TagCollectionKeys','TagKeys') if isinstance(w.get(f),list) for g in w[f]]
            else: print(ind+n,w.get('__name'),{a:c for a,c in w.items() if a not in('__guid','__key','__base','__name','_types','TagEnable') and not (isinstance(c,dict) and len(c)==4) and not isinstance(c,list)})
        coll(X.key(ts),'     ')
if __name__=='__main__':
    show(X,W,'PhysDrb_Turn_MdSkill_Veer_MdGrd_000_xToVeer_L090_Walk__P01')
    for u in list(W[X.by[('ClipControllerAsset','PhysDrb_Turn_MdSkill_Veer_MdGrd_000_xToVeer_L090_Walk__P01')]])[:1]:
        for w in list(W[u])[:5]: print('  above',X.v(w)['_types'][0],X.v(w).get('__name'))
