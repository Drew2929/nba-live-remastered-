"""Catches: from the moment the ball is in the hands the next action may start (LIVE 18 does it so)."""
from retag import *
X=g14(); W=users(X); E=Edit(U+'x14/common.cba'); n=0; gain=[]; used=collections.Counter(); todo={}
names=[k[1] for k in X.by if k[0]=='ClipControllerAsset' and re.match(r'(11)?rec_|10_rec|11receive|offball14_rec|10int_rec',k[1],re.I)]; print(len(names),'catching clips')
for nm in names:
    for L,T,sq in tags(X,W,nm):
        touch=[t[2] for t in T if t[0]=='TouchTag' and t[2]] ; 
        if not touch: used['no touch tag']+=1; continue
        for t in T:
            if t[0]=='BranchOutPointTag' and t[5] in('Early','EarlyToBBC'):
                new=min(touch)+2
                if t[2]>new+1: todo.setdefault(t[6],[]).append((new,t[2],t[3],nm))
                else: used['already early']+=1
for g,v in todo.items():
    k=bytes.fromhex(g); new=max(x[0] for x in v); old,le=v[0][1],v[0][2]; E.set(k,'Time',new); E.set(k,'Length',le+old-new)
    if abs(E.get(k,'Trigger')-old)<.01: E.set(k,'Trigger',new)
    gain.append(old-new)
print(len(todo),'exits moved; earlier by',np.mean(gain).round(1),'/60 s on average, most',max(gain),used,'tags shared by several clips',sum(len(set(x[3] for x in v))>1 for v in todo.values()))
open('common_catch.cba','wb').write(E.d)
