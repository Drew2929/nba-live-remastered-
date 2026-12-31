from re19 import *
K=pickle.load(open('k19.pk','rb')); S,R4,R9=pickle.load(open('pair19.pk','rb')); E={}; B4={}
for n,m in S[:120]:
    if n not in R4 or m not in R9: continue
    x,y=clip(R4[n],A),clip(R9[m],C)
    if len(x.q)!=len(y.q): continue
    r=to14(y,K)
    for k,v in x.by.items():
        if not isinstance(k,str): continue
        if k not in r: B4[k]=B4.get(k,0)+1; continue
        w=r[k]; 
        if w.shape!=v.shape: continue
        if k.endswith('.q'): e=np.degrees(2*np.arccos(np.clip(abs((v*w).sum(-1)),0,1))); o=np.degrees(2*np.arccos(np.clip(abs((v*y.by[k]).sum(-1)),0,1))) if k in y.by else e*0-1
        else: e=np.abs(v-w).reshape(len(v),-1).max(1); o=np.abs(v-y.by[k]).reshape(len(v),-1).max(1) if k in y.by else e*0-1
        E.setdefault(k,[]).append((e,o))
for k in sorted(E): 
    e,o=(np.concatenate([a[i] for a in E[k]]) for i in(0,1)); 
    if np.median(o)>.02 or np.percentile(e,95)>.05: print('%-34s after %.3f (95%%: %.3f)  raw %.3f'%(k,np.median(e),np.percentile(e,95),np.median(o)))
print('missing',B4)
