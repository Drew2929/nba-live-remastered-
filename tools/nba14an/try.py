import sys; sys.argv=['x']; from vbr import *
import itertools
R=bytes(int(f'{i:08b}'[::-1],2) for i in range(256))
def un(x,W,inv,lay):
    p=0
    if lay=='chan':
        for w in W:
            nz=[k for k in range(8) if w[k]]; c=0
            for k in nz:
                if (x>>p&1)!=inv: c+=1+int(w[k])
                p+=1
            p+=c
    elif lay=='coef':
        for k in range(8):
            for w in W:
                if w[k]:
                    if (x>>p&1)!=inv: p+=1+int(w[k])
                    p+=1
    elif lay=='chan1':
        for w in W:
            for k in range(8):
                if w[k]:
                    if (x>>p&1)!=inv: p+=1+int(w[k])
                    p+=1
    elif lay=='flags first':
        q=sum(1 for w in W for k in w if k)
        for w in W:
            for k in range(8):
                if w[k]:
                    if (x>>p&1)!=inv: q+=1+int(w[k])
                    p+=1
        p=q
    return (p+7)//8
for f in ('14_proxybank_shot_brooklopez','19_proxybank_shot_brooklopez'):
    v=next(clips('x/%s.cba'%f)); d=bytes(v['Data']); n=4*v['QuaternionCount']+3*v['Vector3Count']+v['FloatCount']; W0=widths(d,n); b0=4*n+v['VectorOffsetSize']+v['FloatOffsetSize']
    res=[]
    for lay,inv,rev,start,wn in itertools.product(('chan','coef','chan1','flags first'),(0,1),(0,1,2,3),(0,1,2,3,4,5,6,8),(0,1)):
        W=W0 if not wn else W0[:,[1,0,3,2,5,4,7,6]]
        b=b0; e=[]
        for s in v['FrameBlockSizes'][:4]:
            B=d[b+start:b+s]; b+=s
            if rev&1: B=B.translate(R)
            if rev&2: B=B[::-1]
            e.append(s-start-un(int.from_bytes(B,'little'),W,inv,lay))
        res.append((max(map(abs,e)),e,lay,inv,rev,start,wn))
    res.sort(key=lambda r:r[0]); print(f); [print(' ',r) for r in res[:5]]
