"""reads ExpressionBool/Float assets as formulas"""
from sfn import *
OP={}
def ident(X,v,i):
    a=v.get('thisAsset'); a=a if isinstance(a,list) else [a]; lit=(v['floatValue'][i],v['integerValue'][i],v['booleanValue'][i])
    return a,lit
def show_expr(k,d=0):
    v=X.v(k); n=v.get('__name'); 
    if 'opCodes' not in v: return n
    A=v.get('thisAsset') or []; A=A if isinstance(A,list) else [A]; names=[]
    for a in A:
        q=X.key(a) if isinstance(a,dict) and 'Data4' in a else None; names.append(X.v(q).get('__name') if q in X.R else None)
    return dict(name=n,ops=list(zip(v['opCodes'],v['source1'],v['source2'],v['destination'])),types=v['identifierType'],lit=[(round(f,3),i,b) for f,i,b in zip(v['floatValue'],v['integerValue'],v['booleanValue'])],names=names)
def refs(v,f):
    x=v.get(f); x=x if isinstance(x,list) else [x]
    return [X.key(y) for y in x if isinstance(y,dict) and 'Data4' in y and X.key(y) in X.R]
def trans(pat):
    for k in X.R:
        if X.R[k][1]['name']=='StateFlowTransitionAsset' and re.search(pat,X.v(k).get('__name') or ''):
            v=X.v(k); print('\n##',v['__name'],k.hex()[:8],'window',[nm(q)[1] for q in refs(v,'BranchWindowTypeAsset')])
            for f in('ConditionsRequiredTrue','ConditionsRequiredFalse'):
                for q in refs(v,f): print('   ',f[18:],show_expr(q))
import re,sys
if __name__=='__main__': 
    import sys; trans(sys.argv[1])
