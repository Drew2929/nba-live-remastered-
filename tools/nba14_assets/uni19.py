from v19 import *; import json
GC=0x1c2f5d406e26e251; out=[]
for (c,k),i in COL.items():
    if c!=GC: continue
    g=dict(key='%016x'%k,col=[],jersey=None,shorts=None); 
    for q,o in ptrs(i):
        if o<SE: continue
        s0,s1=piece(o); n=(s1-s0)//4; w=struct.unpack_from('<%df'%n,b,s0); f=[]
        for a in range(0,min(n-3,40),4):
            z=w[a:a+4]
            if all(0<=x<=1.001 for x in z) and abs(z[3]-1)<1e-6: f.append([round(x,3) for x in z[:3]])
            else: break
        g['col']+=f
    def walk(i,d=0,seen=None):
        for q,j in refs(i):
            cl='%016x'%K19[j][1]; n=[x for _,x in names(j)]
            if cl=='bc4c7e25044924b5': g['font']=n; g['fonttex']=[x for q2,j2 in refs(j) for _,x in names(j2)]
            elif cl=='354520533b15ee42':
                m=[x for x in n if x.endswith('.mcd')]; mats=[x for q2,j2 in refs(j) for _,x in names(j2) if x.endswith(('_Material','_Material_GP'))]
                if m and 'LOD0' in m[0]:
                    t='shorts' if 'horts' in m[0]+''.join(mats) else 'jersey'; g.setdefault(t+'s',[]).append([m[0],mats])
            elif d<2 and cl in('a9aa3bdc68f4e157',): walk(j,d+1)
    walk(i); out.append(g)
print(len(out)); json.dump(out,open('groups19.json','w'))
