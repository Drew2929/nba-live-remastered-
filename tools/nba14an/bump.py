"""bump.py <in> <out> <T> <a>: the dribble bump can be won: speed (ft/tick) x ball handling > T, the defender at least <a> (radians) to the side, the ball going past the other side.
Then the ball carrier plays LIVE 14's own blow-by pairs; else one of the 17 stops, as before."""
import sys,hashlib; from cdb import *; from cells import cells; from rec import *
SRC,DST,TH,AN=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); src=open(SRC,'rb').read()
byn={}
for k in X.R:
    n=X.v(k).get('__name'); byn.setdefault((X.R[k][1]['name'],n),k)
g=lambda t,n:byn[t,n]
# 1. the question
base=g('ExpressionBoolValueAsset','expr_bool_collision_is_shooter_facing_away_from_hoop'); r=Rec(src,X.R[base][2]); G=hashlib.md5(b'expr_bool_bump_won').digest(); r.b[56:72]=G
nm_=b'expr_bool_dribble_bump_won'; r.b[72:125]=nm_+b'\0'*(53-len(nm_)); struct.pack_into('>II',r.b,32,len(nm_)+1,len(nm_)+1)
T,t,b=X.R[base][:3]; B=[x for x in T.values() if x['name']=='BaseExpressionScriptAsset'][0]; off={f['name']:160+f['off'] for f in B['fields']}
ID=[(16,g('StructAccessorBoolAsset','JostleStruct.CrossoverOnEntry'),0),(18,g('StructAccessorFloatAsset','JostleStruct.AngleToDefender'),0),(18,bytes(16),AN),(18,bytes(16),-AN),(18,g('FloatAsset','float_player_velocity_magnitude'),0),(18,g('FloatAsset','float_ratings_ball_handling_modified'),0),(18,bytes(16),TH)]
OPS=[(30,0,0,0),(30,1,1,0),(4,1,2,7),(3,1,3,8),(22,0,0,9),(1,9,7,10),(1,0,8,11),(2,10,11,12),(30,4,4,0),(30,5,5,0),(12,4,5,13),(4,13,6,14),(1,12,14,15)]
I=lambda x:struct.pack('>%di'%len(x),*x); n,m=len(OPS),len(ID)
print({k:v-160 for k,v in off.items()})
for f,x in(('opCodes',[o[0] for o in OPS]),('source1',[o[1] for o in OPS]),('source2',[o[2] for o in OPS]),('destination',[o[3] for o in OPS]),('performTypecast',[0]*n),('identifierType',[i[0] for i in ID]),('integerValue',[0]*m),('booleanValue',None),('memoryIndex',list(range(m))),('parameterIndex',[-1]*m)):
    old=X.v(base)[f]
    if x is None: # how wide is a bool here?
        w=[y for y in B['fields'] if y['name']==f][0]; w=T[w['ty']]['size'] if w['ty'] in T else 1; r.arr(off[f],bytes(w*m),m); print('bool',w)
    else: r.arr(off[f],I(x),len(x))
r.arr(off['floatValue'],struct.pack('>%df'%m,*[i[2] for i in ID]),m); r.arr(off['thisAsset'],b''.join(i[1] for i in ID),m)
for f,x in(('MClength',n),('IDcount',m),('TRcount',9)): struct.pack_into('>i',r.b,off[f],x)
new=[r.out()]
# 2. the list of the bumps
k,FD,E=cells('cdb_Jostle_DribbleBump'); d=Rec(src,X.R[k][2]); b=X.R[k][2]
fo=[x[1] for x in ref(X,k,'FieldDescriptionAssets')][2]; assert FD[2]['FieldName']=='Player Size Relative'
struct.pack_into('>i',d.b,fo+48,0); d.b[fo+16:fo+32]=G
for a,name,C in E:
    for j,(o,c) in enumerate(C):
        if j==2: assert c[0]==-1; struct.pack_into('>i',d.b,o,2 if 'heldball' in name else 0)
t=X.R[k][1]; at=32+[f for f in t['fields'] if f['name']=='EntryAssets'][0]['off']; P=[x[1]-32 for x in ref(X,k,'EntryAssets')]
eh=bytes(b[P[0]:P[0]+32]); ch=bytes(b[E[0][2][0][0]-32:E[0][2][0][0]])
WIN=[('',.20,.283,0),('_jog',.10,.20,0),('_sprint',.283,1,0),('',.20,.283,1),('_jog',.10,.20,1),('_sprint',.283,1,1)]
for s,lo,hi,xo in WIN:
    a=g('CharacterInteractionControllerAsset','jostle_OFF_%swin_blowPass%s'%('xover_' if xo else '',s)); e=d.add(eh+bytes(16)+a); q=d.add(bytes(72)); struct.pack_into('>II',d.b,e+32,9,9); d.ptr(e+40,q)
    for j,c in enumerate([(0,lo,hi),(xo,0,0),(1,0,0),(0,0,6.2831855),(0,0,1.5707964),(0,8,50),(1,0,0),(0,5,50),(0,0,1)]): d.ptr(q+8*j,d.add(ch+struct.pack('>i3f',*c,0)))
    P.append(e)
q=d.add(bytes(8*len(P))); struct.pack_into('>II',d.b,at,len(P),len(P)); d.ptr(at+8,q)
for j,p in enumerate(P): d.ptr(q+8*j,p)
out=join(src,[d],new); open(DST,'wb').write(out); print(len(src),len(out),'biggest',struct.unpack('>I',out[12:16])[0])
