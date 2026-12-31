import pickle,sys,bo; from bo import *
S=bo.show=None
X=g14(); WX=users(X)
Y=g18(); WY=users(Y)
R=pickle.load(open('bo.pk','rb'))
def full(X,W,name):
    k=X.by[('ClipControllerAsset',name)]; c=X.v(k); print('  clip',{a:c.get(a) for a in('NumTicks','TickOffset','FPSScale','TimeScale')})
    for L,T,nm in tags(X,W,name)[:1]:
        for t in sorted(T,key=lambda t:t[2] or 0):
            v=X.v(bytes.fromhex(t[6])); ex={a:(round(v[a],2) if isinstance(v[a],float) else v[a]) for a in('MarkerID','DestinationPhase','Trigger','Active','LinkFlags','StartLinkUpdates','Height','Hand','StartTuningOffset','EndTuningOffset','EndPhase','Phase') if a in v}; print('   ',t[2],t[3],t[0],t[1][:22],t[4],t[5],ex)
for n in sys.argv[1:]:
    for r in R:
        if r[0].startswith(n): print(r[0],'len',r[4],'|',r[1],'len',r[5],'dist %.1f shift %d'%(r[2],r[3])); full(X,WX,r[0]); print('  -- 18'); full(Y,WY,r[1]); break
