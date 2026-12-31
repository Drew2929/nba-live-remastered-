from expr import *; from sub import ref
def node(pat):
    for k in X.R:
        if X.R[k][1]['name']=='StateFlowNodeControllerAsset' and re.search(pat,X.v(k).get('__name') or ''):
            v=X.v(k); print('\n## NODE',v['__name'],{f:[nm(q)[1] for q in refs(v,f)] for f in('SubjectController','ActiveSignals')})
            for f in v:
                if 'Condition' in f and 'All' not in f:
                    for q in refs(v,f): print('   ',f,show_expr(q))
def base(X,k,q):
    pass
def db(pat):
    for k in X.R:
        if X.R[k][1]['name']=='ContextDatabaseAsset' and re.fullmatch(pat,X.v(k).get('__name') or ''):
            print('\n## DB',X.v(k)['__name'],k.hex()[:8]); 
            for f in('FieldDescriptionAssets','EntryAssets'):
                for r in ref(X,k,f):
                    if not r: print('  ',f,'?'); continue
                    t,o,v=r; print('  ',f[:5],t['name'],{a:(nm(X.key(b))[1] if isinstance(b,dict) and 'Data4' in b and X.key(b) in X.R else b if not isinstance(b,(dict,list,tuple)) else [ (nm(X.key(c))[1] if isinstance(c,dict) and 'Data4' in c and X.key(c) in X.R else c) for c in b][:12] if isinstance(b,(list,tuple)) else str(b)[:80]) for a,b in v.items() if a not in('__guid','__base')})
if __name__=='__main__':
    node(sys.argv[1]); 
    for p in sys.argv[2:]: db(p)
