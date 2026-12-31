import sys; sys.path.insert(0,'/home/claude/l19')
from avault import *
def L(n,d='uni14v/'): a=AV(open(d+n+'.vlt','rb').read(),open(d+n+'.bin','rb').read()); a.bounds=sorted(set(a.PV.values())|set(a.PB.values())); return a
def show(a,only=None):
    for ck,e in a.col.items():
        if only and ck not in only: continue
        par,n=struct.unpack_from('<II',a.v,e[3]+8); print('## %08x %08x par %08x attrs %d size %d'%(ck[0],ck[1],par,n,e[2]))
        for q in range(e[3]+28,e[3]+e[2],4):
            if q in a.PV:
                o=a.PV[q]; 
                if o<a.se: print('   v+%d str %r'%(q-e[3],a.S(o))); continue
                s0,s1=pieces(a,a.bounds,o); r=[]
                for w in range(s0,min(s1,s0+400),4):
                    if w in a.PB: r.append('->'+(repr(a.S(a.PB[w])) if a.PB[w]<a.se else str(a.PB[w])))
                    elif w-4 in a.PB: continue
                    else: r.append('%x'%struct.unpack_from('<I',a.b,w)[0])
                print('   v+%d'%(q-e[3]),' '.join(r))
        for h,x in attrs(a,e).items(): 
            if len(x[0])==2: print('   attr %08x = %08x %08x'%(h,*x[0]))
