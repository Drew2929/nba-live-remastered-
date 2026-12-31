"""flow2.py <in> <out> <speed ft/tick>: the dribble's "first step" asked for at a run: LIVE 14's own changes of pace instead of a step from standing."""
import sys,hashlib; from cells import *; from rec import *; from flow import mkexpr,VEL
def clone(src,name,new):
    k,FD,E=cells(name); r=Rec(src,X.R[k][2]); t=X.R[k][1]; off={f['name']:32+f['off'] for f in t['fields']}; G=hashlib.md5(new.encode()).digest(); r.b[off['__guid']:off['__guid']+16]=G
    q=new.encode()+b'\0'; o=r.add(q); struct.pack_into('>II',r.b,off['__name'],len(q),len(q)); r.ptr(off['__name']+8,o); return k,FD,E,r,G
def entries(k): return [x[1] for x in ref(X,k,'EntryAssets')]
def fields(k): return [x[1] for x in ref(X,k,'FieldDescriptionAssets')]
def main(SRC,DST,S):
    src=open(SRC,'rb').read(); by={X.v(k).get('__name'):k for k in X.R if X.R[k][1]['name']=='ContextDatabaseAsset'}
    G,ex=mkexpr(src,'expr_bool_first_step_at_a_run',[(18,VEL,0),(18,bytes(16),S)],[(30,0,0,0),(4,0,1,2)])
    k,FD,E,r,GS=clone(src,'Cdb_PhysDrb_SpeedTrans','Cdb_PhysDrb_FirstStep_Running')
    for a,n,C in E:
        keep=re.search('Jog_toSprint|Sprint_toJog|Sprint_toWalk',n) and 'Turn' not in n
        struct.pack_into('>i',r.b,C[1][0],-1 if keep else 0)            # the speed before: whatever it says; the others never
        if not keep: struct.pack_into('>i',r.b,C[0][0],0)
    st=r.out()
    k,FD,E,r,GC=clone(src,'cdb_dribble_bump_interaction','Cdb_PhysDrb_FirstStep_Fork'); e=entries(k); f=fields(k); print([d['FieldName'] for d in FD],[(n,[c for _,c in C]) for a,n,C in E])
    r.b[f[0]+16:f[0]+32]=G
    for j,(a,n,C) in enumerate(E): struct.pack_into('>i',r.b,C[0][0],j); r.b[e[j]+16:e[j]+32]=(by['Cdb_PhysDrb_FirstStep'],GS)[j]
    fork=r.out()
    k=by['Cdb_PhysDrb']; r=Rec(src,X.R[k][2]); e=entries(k)[0]; assert bytes(r.b[e+16:e+32])==by['Cdb_PhysDrb_FirstStep']; r.b[e+16:e+32]=GC
    open(DST,'wb').write(join(src,[r],[ex,st,fork])); print('ok')
if __name__=='__main__': main(sys.argv[1],sys.argv[2],float(sys.argv[3]))
