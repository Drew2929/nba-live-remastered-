"""Coaches who wear LIVE 14's common suit get slots for clothes of their own: records copied from Erik Spoelstra's suit, under their names.
coachslots(names, vault) -> vlt, bin"""
from avault import *
from hairslots import refs
SC,GC,CC=0xd70a19b9,0xa83395c5,0x5fe9de04; JACKET,PANT=0x231b6627,0x35b9fd96
def coachslots(names,a,tmpl='SpoelstraErik'):
    a.bounds=sorted(set(a.PV.values())|set(a.PB.values())); known=set(a.col); body=lambda ck: a.PV.get(a.col[ck][3]+32); app={}
    for ck in a.col:
        if ck[0]!=CC: continue
        o=body(ck)
        if o is None or o+0x20 not in a.PB: continue
        n=a.S(a.PB[o+0x20])
        if not n.endswith('_Coach'): continue
        for q in range(o+0x40,o+0x80,4):
            c,k=struct.unpack_from('<II',a.b,q)
            if c==GC and (c,k) in a.col: app[n[:-6].lower()]=(n[:-6],k)
    o=body((GC,app[tmpl.lower()][1])); tops=[struct.unpack_from('<I',a.b,o+x)[0] for x in(0x24,0x54)]
    need=set(); todo=[(SC,t) for t in tops]
    while todo:
        ck=todo.pop()
        if ck in need: continue
        need.add(ck); todo+=[w for w in refs(a,ck,known) if w not in need]
    def names_him(ck):
        for z,o in a.PV.items():
            if a.col[ck][3]<=z<=a.col[ck][3]+a.col[ck][2]:
                if o<a.se:
                    if tmpl in a.S(o): return True
                elif any(tmpl in a.S(a.PB[q]) for q in range(*pieces(a,a.bounds,o),8) if q in a.PB and a.PB[q]<a.se): return True
        return False
    own={ck for ck in need if names_him(ck)}|{(SC,t) for t in tops}
    while True: # and what leads to them
        more={ck for ck in need-own if refs(a,ck,known)&own}
        if not more: break
        own|=more
    def depth(ck): # a record may lean on another of its class (word 2: that one's key): the game wants that one first
        p=struct.unpack_from('<I',a.v,a.col[ck][3]+8)[0]; return 1+depth((ck[0],p)) if p and (ck[0],p) in own else 0
    print('leaning:',sum(depth(ck)>0 for ck in own)); order=sorted(own,key=lambda ck:(depth(ck),ck))
    allk={k for _,k in own}; free={k for _,k in a.col}; adds=[]
    for h in names:
        N,k0=app[h]; g=body((GC,k0)); assert struct.unpack_from('<I',a.b,g+0x24)[0] in(JACKET,0) and struct.unpack_from('<I',a.b,g+0x54)[0] in(PANT,0),h; m={}
        for k in sorted(allk):
            q=h32(f'{N} wear {k:08x}')
            while q in free: q=h32('%08x'%q)
            m[k]=q; free.add(q)
        adds+=[(a,c,k,m[k],m,lambda s,N=N: s.replace(tmpl,N)) for c,k in order]
        for x,t in zip((0x20,0x50),tops): assert struct.unpack_from('<I',a.b,g+x)[0]==SC; struct.pack_into('<I',a.b,g+x+4,m[t])
    print('coach clothes:',len(names),'coaches,',len(own),'records each'); return grow(a,adds)
