import pickle,sys
R=pickle.load(open('/home/claude/ant/common.pkl','rb')); G={r['__guid']:r for r in R if '__guid' in r}
def nm(g): return G[g].get('__name') or G[g]['__type'][0] if g in G else g
def sh(r,n=40):
    o={}
    for k,v in r.items():
        if k in('__guid','__i','TagCollectionSet') : continue
        if isinstance(v,str) and len(v)==32 and v in G: v='->'+nm(v)
        elif isinstance(v,list): v=[('->'+nm(x) if isinstance(x,str) and x in G else x) for x in v[:n]]+(['...%d'%len(v)] if len(v)>n else [])
        elif isinstance(v,str) and v=='0'*32: continue
        o[k]=v
    return o
