"""Gives players whose place in LIVE 14 has no hair model one: records copied from Kyle Korver's, under their own names.
hairslots(pairs) -> out/attribdb: the common vault and each player's own."""
from avault import *; import json,os
SC,GC,MC,MAT=0xd70a19b9,0xa83395c5,0xc5c7ac60,0xa38c9015
J=json.load(open('/home/claude/bodies/bodies.json'))['14']; NAME={x['asset'][:-7].lower():(int(h),x['asset'][:-7]) for h,x in J.items()}
def group_keys(a,h):
    r=[]
    for at in J[str(h)]['at']:
        for q in range(at-12+64,at-12+128,8):
            c,k=struct.unpack_from('<II',a.b,q)
            if c==GC and k not in r: r.append(k)
    return r
def refs(a,ck,known):
    """What a record names: other records, wherever they are."""
    e,x=rec(a,ck); r=set(); todo=[o for q,o in a.PV.items() if e[3]<=q<e[3]+len(x)]; seen=set()
    B=[bytes(x)]
    while todo:
        o=todo.pop()
        if o<a.se or o in seen: continue
        seen.add(o); s0,s1=pieces(a,a.bounds,o); B.append(bytes(a.b[s0:s1])); todo+=[a.PB[q] for q in range(s0,s1,8) if q in a.PB]
    for y in B:
        for q in range(0,len(y)-7,4):
            w=struct.unpack_from('<II',y,q)
            if w in known and w!=ck: r.add(w)
    return r
def hairslots(names,common,tmpl='korverkyle'):
    for a in (common,): a.bounds=sorted(set(a.PV.values())|set(a.PB.values()))
    th,tn=NAME[tmpl]; T=player(tmpl); T.bounds=sorted(set(T.PV.values())|set(T.PB.values()))
    g=group_keys(common,th); o=common.PV[common.col[(GC,g[0])][3]+32]; top=struct.unpack_from('<I',common.b,o+164)[0]
    known=set(common.col)|set(T.col); strs=lambda a,ck: [a.S(q) for q in [o for z,o in a.PV.items() if a.col[ck][3]<=z<a.col[ck][3]+a.col[ck][2]] if q<a.se]
    need={}; todo=[(SC,top)]
    while todo:
        ck=todo.pop()
        if ck in need: continue
        a=common if ck in common.col else T; need[ck]=a
        for w in refs(a,ck,known): 
            if w not in need: todo.append(w)
    # only what is his alone: carries his name itself or leads to something that does
    own={ck for ck,a in need.items() if a is T}|{(SC,top)}; tx=lambda a,ck:any(tn in a.S(o) for z,o in list(a.PV.items()) if a.col[ck][3]<=z<=a.col[ck][3]+a.col[ck][2] and o<a.se)
    deep={ck for ck,a in need.items() if a is common and (tx(a,ck) or any(tn in common.S(common.PB[q]) for o in [o for z,o in common.PV.items() if a.col[ck][3]<=z<=a.col[ck][3]+a.col[ck][2] and o>=a.se] for q in range(*pieces(a,a.bounds,o),8) if q in common.PB and common.PB[q]<common.se))}
    own|=deep; print('records of his hair:',{('common' if need[k] is common else 'own','%08x'%k[0]):sum(1 for q in own if q[0]==k[0] and need[q] is need[k]) for k in own}); allk={k for _,k in own}
    adds=[]; res={}; free=set(k for _,k in common.col)
    for n in names:
        h,N=NAME[n]; P=player(n); taken=free|{k for _,k in P.col}; m={}
        for k in sorted(allk):
            q=h32(f'{N} hair {k:08x}')
            while q in taken: q=h32('%08x'%q)
            m[k]=q; taken.add(q)
        free|=set(m.values()); fn=lambda s,N=N: s.replace(tn,N)
        adds+=[(common,c,k,m[k],m,fn) for c,k in sorted(own) if need[(c,k)] is common]
        res[n]=(N,)+grow(P,[(T,c,k,m[k],m,fn) for c,k in sorted(own) if need[(c,k)] is T])
        for gk in group_keys(common,h):
            o=common.PV[common.col[(GC,gk)][3]+32]+160; assert struct.unpack_from('<I',common.b,o)[0]==SC; struct.pack_into('<I',common.b,o+4,m[top])
    v,b=grow(common,adds); return v,b,res
