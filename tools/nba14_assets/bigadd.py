import struct
from ea import entries
al=lambda n,a:(n+a-1)//a*a
def djb(s,b=5381):
    for c in s.lower().encode(): b=(b*33+c)&0xffffffff
    return b
def pack_add(big,new,again=False):
    """The archive with files changed and added (names in lower case)."""
    from ea import entries
    n,fl,sh,z=struct.unpack('>IHBB',big[4:12]); no,ns=struct.unpack('>II',big[12:20]); nl=big[20]; E=entries(big); F={nm:big[o:o+s] for nm,o,s in E}; order=[x[0] for x in sorted(E,key=lambda x:x[1])]
    assert not fl&1 and all(djb(x)==struct.unpack_from('>I',big,48+16*i+12)[0] for i,(x,_,_) in enumerate(E)); dirs=big[no+n*nl:no+ns].rstrip(b'\0'); pre=big[no:no+2]
    for k,x in new.items():
        if k not in F: order.append(k)
        F[k]=x
    # one empty byte a file stands between the table and the names
    N=sorted(F,key=djb); m=len(N); nl2=max(nl,2+max(map(len,N))+1) if new or again else nl; no2=48+16*m+al(m,16); names=b''.join((pre+x.encode()).ljust(nl2,b'\0') for x in N)+dirs; ns2=al(len(names),16)
    out=bytearray(big[:48]); out+=b'\0'*(no2-48)+names.ljust(ns2,b'\0'); struct.pack_into('>I',out,4,m); struct.pack_into('>II',out,12,no2,ns2); out[20]=nl2; ix={x:i for i,x in enumerate(N)}
    first=min(o for _,o,_ in E); out+=b'\0'*max(0,(first-len(out)) if not new else 0)
    for x in order:
        out+=b'\0'*(al(len(out),16)-len(out)); struct.pack_into('>IIII',out,48+16*ix[x],len(out)>>sh,0,len(F[x]),djb(x)); out+=F[x]
    out+=b'\0'*(al(len(out),16)-len(out)); struct.pack_into('>Q',out,24,len(out)); return bytes(out)
