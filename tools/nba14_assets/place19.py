from v19 import *; import json
C=json.load(open('sets19.json')); H={0x11f6258f4598f463:'logo',0xca0dfe259a487555:'name',0xe98a965c8b3c5f54:'front',0xdbc2ce93e48617c4:'fs',0x61afa5e05a11a156:'back',0xe8f4e63dc133e8f5:'bs'}; R={}
for t in C:
    for k,s in C[t].items():
        i=own(s[0]['jt']+'_Material')[0]; j=refs(i)[0][1]; o=int(OFF[j]); d={}
        for q,oo in ptrs(j):
            if oo<SE: continue
            h,=struct.unpack_from('<Q',v,o+q-8)
            if h in H:
                n,=struct.unpack_from('<H',b,oo); w=list(struct.unpack_from('<%df'%n,b,oo+8)) if n in(2,4) else []
                if w and all(abs(x)<1.5 for x in w): d[H[h]]=w
                else: print('odd',t,k,H[h],n,b[oo:oo+24].hex(' ',4))
        R[f'{t}/{k}']=d
        if len(d)<6: print(t,k,set(H.values())-set(d))
json.dump(R,open('place19.json','w')); print(len(R))
