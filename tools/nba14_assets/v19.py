import struct,sys,re,numpy as np
sys.path.insert(0,'/home/claude/l19')
from avault import blocks
D='/home/claude/bodies/v3/vault19/gc_jumbo_vault'
v=open(D+'.vlt','rb').read(); b=open(D+'.bin','rb').read(); B=blocks(v); BB=blocks(b)
o,n=B['PtrN']; P=np.frombuffer(v,'<u4',(n-8)//16*4,o+8).reshape(-1,4)[:,:3]; ty=P[:,1]&0xffff
SE=BB['StrE'][1]
mk=np.where(ty!=3)[0]; s1=P[mk[0]+1:mk[1]]; s0=P[mk[1]+1:mk[2]]
s1=s1[np.argsort(s1[:,0],kind='stable')]; s0=s0[np.argsort(s0[:,0],kind='stable')]
S=lambda o:b[o:b.index(b'\0',o)].decode('latin1')
strs=[(m.start(),m.group().decode('latin1')) for m in re.finditer(rb'[^\0]+',b[8:SE])]; strs=[(o+8,x) for o,x in strs]

PB=dict(zip(s1[:,0].tolist(),s1[:,2].tolist())); PV=dict(zip(s0[:,0].tolist(),s0[:,2].tolist()))
eo,en=B['ExpN']; N_=struct.unpack_from('<I',v,eo+8)[0]
E19=np.frombuffer(v,'<u4',N_*6,eo+16).reshape(-1,6); E19=E19[np.argsort(E19[:,5],kind='stable')]; OFF=E19[:,5].astype(int); SZ=E19[:,4].astype(int)
K19=np.frombuffer(b''.join(v[x:x+16] for x in OFF),'<u8').reshape(-1,2); COL={(int(c),int(k)):i for i,(k,c) in enumerate(K19)}
import bisect
starts=sorted(set(PV.values())|set(PB.values())); PVk=sorted(PV); PBk=sorted(PB)
def ptrs(i): a,z=OFF[i],OFF[i]+SZ[i]; return [(k-a,PV[k]) for k in PVk[bisect.bisect_left(PVk,a):bisect.bisect_left(PVk,z)]]
def piece(o): j=bisect.bisect_right(starts,o); return o,min(starts[j] if j<len(starts) else len(b),o+4096)
def names(i):
    r=[]
    for q,o in ptrs(i):
        if o<SE: r.append((q,S(o))); continue
        s0,s1=piece(o)
        for k in PBk[bisect.bisect_left(PBk,s0):bisect.bisect_left(PBk,s1)]:
            if PB[k]<SE: r.append((q,S(PB[k])))
    return r
def refs(i):
    r=[]
    for q,o in ptrs(i):
        if o<SE: continue
        s0,s1=piece(o)
        for w in range(s0,s1-15,8):
            c,k=struct.unpack_from('<QQ',b,w)
            if (c,k) in COL: r.append((q,COL[(c,k)]))
    return r
owner={}
def own(name):
    """records whose layout holds this very string"""
    o=IDX[name]; r=[]
    for k in [k for k,x in PB.items() if x==o]:
        j=bisect.bisect_right(starts,k)-1; s=starts[j]
        r+=[int(np.searchsorted(OFF,q,'right')-1) for q in PVo.get(s,[])]
    return r
IDX=dict((x,o) for o,x in strs)
from collections import defaultdict
PVo=defaultdict(list)
for q,o in PV.items(): PVo[o].append(q)
def users(i):
    """records that name record i"""
    pat=struct.pack('<QQ',int(K19[i][1]),int(K19[i][0])); r=[]; o=b.find(pat)
    while o>=0:
        j=bisect.bisect_right(starts,o)-1
        for q in PVo.get(starts[j],[]): r.append((int(np.searchsorted(OFF,q,'right')-1),o-starts[j]))
        for k in [k for k in PBk[max(0,0):0]]: pass
        o=b.find(pat,o+8)
    o=v.find(pat)
    while o>=0: r.append((int(np.searchsorted(OFF,o,'right')-1),-(o-int(OFF[np.searchsorted(OFF,o,'right')-1])))); o=v.find(pat,o+8)
    return r
