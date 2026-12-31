"""flow.py <in> <out> <speed ft/tick>: whoever enters the dribble at a run goes on running: "Physics Entry" to the first step (or idle) only when he is slower than that."""
import sys,hashlib; from cdb import *; from rec import *
def mkexpr(src,name,ID,OPS):
    base=[k for k in X.R if X.R[k][1]['name']=='ExpressionBoolValueAsset' and X.v(k).get('__name')=='expr_bool_collision_is_shooter_facing_away_from_hoop'][0]
    r=Rec(src,X.R[base][2]); G=hashlib.md5(name.encode()).digest(); r.b[56:72]=G; q=name.encode(); assert len(q)<53; r.b[72:125]=q+b'\0'*(53-len(q)); struct.pack_into('>II',r.b,32,len(q)+1,len(q)+1)
    T=X.R[base][0]; B=[x for x in T.values() if x['name']=='BaseExpressionScriptAsset'][0]; off={f['name']:160+f['off'] for f in B['fields']}; I=lambda x:struct.pack('>%di'%len(x),*x); n,m=len(OPS),len(ID)
    for f,x in(('opCodes',[o[0] for o in OPS]),('source1',[o[1] for o in OPS]),('source2',[o[2] for o in OPS]),('destination',[o[3] for o in OPS]),('performTypecast',[0]*n),('identifierType',[i[0] for i in ID]),('integerValue',[0]*m),('memoryIndex',list(range(m))),('parameterIndex',[-1]*m)): r.arr(off[f],I(x),len(x))
    r.arr(off['booleanValue'],bytes(m),m); r.arr(off['floatValue'],struct.pack('>%df'%m,*[i[2] for i in ID]),m); r.arr(off['thisAsset'],b''.join(i[1] for i in ID),m)
    for f,x in(('MClength',n),('IDcount',m),('TRcount',sum(o[3]>=m for o in OPS))): struct.pack_into('>i',r.b,off[f],x)
    return G,r.out()
VEL=bytes.fromhex('2a8be51428b7437088bc241cf8a2bfb2')
if __name__=='__main__':
    SRC,DST,S=sys.argv[1],sys.argv[2],float(sys.argv[3]); src=open(SRC,'rb').read()
    G,new=mkexpr(src,'expr_bool_enters_dribble_running',[(18,VEL,0),(18,bytes(16),S)],[(30,0,0,0),(4,0,1,2)])
    R=[]
    for k in X.R:
        if X.R[k][1]['name']=='StateFlowTransitionAsset':
            w=X.v(k)
            if nm(X.key(w['From']))[1]=='Physics Entry' and nm(X.key(w['To']))[1]=='Physics First Step':
                assert not refs(w,'ConditionsRequiredFalse'); r=Rec(src,X.R[k][2]); f=[f for f in X.R[k][1]['fields'] if f['name']=='ConditionsRequiredFalse'][0]; r.arr(32+f['off'],G,1); R.append(r); print(w['__name'],f['off'])
    assert len(R)==1
    open(DST,'wb').write(join(src,R,[new])); print('ok')
