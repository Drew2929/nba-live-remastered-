"""EA's attribute files (.vlt + .bin) as records that can be copied: read, add, write."""
import struct,re,sys,os
sys.path.insert(0,'/home/claude/l19')
from ea import unchunk
def blocks(d,end=None):
    o=0;r={}
    while o+8<=len(d):
        t,s=d[o:o+4][::-1].decode('latin1'),struct.unpack_from('<I',d,o+4)[0]
        if s<8 or t in r: break
        r[t]=(o,s); o+=s
        if t=='EndC': break
    return r
class AV:
    def __init__(s,vlt,bin_):
        s.v=bytearray(unchunk(bytes(vlt))); s.b=bytearray(unchunk(bytes(bin_))); s.B=blocks(s.v); s.bb=blocks(s.b)
        o,_=s.B['ExpN']; n=struct.unpack_from('<I',s.v,o+8)[0]; s.exp=[struct.unpack_from('<4I',s.v,o+12+16*i) for i in range(n)]
        o,l=s.B['PtrN']; s.ptr=[struct.unpack_from('<IHHI',s.v,o+8+12*i) for i in range((l-8)//12)]
        s.sec={}; cur=None; s.tail=0
        for i,p in enumerate(s.ptr):
            if p[1]==2: cur=p[2]; s.sec[cur]={}
            elif p[1]==3: s.sec[cur][p[0]]=(p[2],p[3])
            elif p[1]==0: s.tail+=1
        s.PB={k:x[1] for k,x in s.sec.get(1,{}).items()}; s.PV={k:x[1] for k,x in s.sec.get(0,{}).items()}
        o,l=s.bb['StrE']; s.se=o+l
        s.col={}
        for e in s.exp: k,c=struct.unpack_from('<II',s.v,e[3]); s.col[(c,k)]=e
    def S(s,o): return s.b[o:s.b.index(b'\0',o)].decode('latin1')
def player(n,d='/home/claude/pv/'): return AV(open(d+n+'_player.vlt','rb').read(),open(d+n+'_player.bin','rb').read())
def attrs(a,e):
    """attribute hash -> (value words, type word)"""
    o=e[3]; n=struct.unpack_from('<I',a.v,o+12)[0]; nt=struct.unpack_from('<H',a.v,o+24)[0]; p=o+e[2]+4-24*n; r={}
    for i in range(n):
        h,z,x,y,t=struct.unpack_from('<5I',a.v,p+24*i); r[h]=((a.PV[p+24*i+8],) if p+24*i+8 in a.PV else (x,y),t)
    return r
from vlt import h32
al=lambda n,a: (n+a-1)//a*a
def rec(a,ck):
    """One record: its bytes, the pieces of the .bin it points at (with the strings), all with their inner pointers."""
    e=a.col[ck]; o,n=e[3],al(e[2]+4,8); return e,bytes(a.v[o:o+n])
def pieces(a,bounds,start):
    """The piece of the .bin that begins at `start`: up to the next thing anybody points at."""
    import bisect
    i=bisect.bisect_right(bounds,start); return start,bounds[i] if i<len(bounds) else len(a.b)
def grow(dst,add):
    """dst with more records. add: (src, class, key, new key, words {old: new}, text function)."""
    n0=len(dst.exp); d0=dst.bb['EndC'][0]+dst.bb['EndC'][1]; tail=bytearray(); nb=[]; nv=[]; newv=bytearray(); exp=[]; toc=[]
    oT,lT=dst.bb['TofC']; sizeT=al(16+8*(n0+len(add)),16); sh=sizeT-lT; do,ds=dst.B['DatN']; vbase=al(max(e[3]+e[2]+4 for e in dst.exp),8); binbase=al(len(dst.b)+sh,16); strs={}
    used={e[0] for e in dst.exp}; have=set(dst.col); cache={}
    def text(s):
        if s not in strs: strs[s]=len(tail)+binbase; tail.extend(s.encode('latin1')+b'\0'); tail.extend(b'\0'*(al(len(tail),16)-len(tail)))
        return strs[s]
    for src,c,k,nk,words,fn in add:
        if not hasattr(src,'bounds'): src.bounds=sorted(set(src.PV.values())|set(src.PB.values()))
        e,x=rec(src,(c,k)); assert (c,nk) not in have,('double',hex(c),hex(nk)); have.add((c,nk)); x=bytearray(x); struct.pack_into('<I',x,0,nk)
        at=vbase+len(newv); eid=h32('%08x/%08x mod'%(c,nk)); 
        while eid in used: eid=(eid*31+7)&0xffffffff
        used.add(eid); exp.append((eid,e[1],e[2],at)); toc.append((c,nk))
        def swap(b,skip):
            for q in range(0,len(b)-3,4):
                if q in skip: continue
                w,=struct.unpack_from('<I',b,q)
                if w in words: struct.pack_into('<I',b,q,words[w])
        pv=[q-e[3] for q in src.PV if e[3]<=q<e[3]+len(x)]; swap(x,set(pv)|{0,4})
        done={}
        def piece(o):
            if o<src.se: return text(fn(src.S(o)))
            if o in done: return done[o]
            s0,s1=pieces(src,src.bounds,o); y=bytearray(src.b[s0:s1]); pb=[q for q in src.PB if s0<=q<s1]; swap(y,{q-s0 for q in pb}); 
            tail.extend(b'\0'*(al(len(tail),16)-len(tail))); here=len(tail)+binbase; done[o]=here; tail.extend(y)
            for q in pb: nb.append((here+q-s0,3,1,piece(src.PB[q])))
            return here
        for q in pv: nv.append((at+q,3,1,piece(src.PV[at-at+q+e[3]])))
        newv+=x
    # put together
    mv=lambda o: o+sh if o>=oT+lT else o
    b=bytearray(dst.b[:oT]); T=bytearray(dst.b[oT:oT+16+8*n0]); struct.pack_into('<I',T,4,sizeT); struct.pack_into('<I',T,8,n0+len(add))
    for c,k in toc: T+=struct.pack('<II',c,k)
    T+=b'\0'*(sizeT-len(T)); b+=T+dst.b[oT+lT:]; b+=b'\0'*((binbase if add else len(b))-len(b)); b+=tail
    v=bytearray(dst.v[:do]); D=bytearray(dst.v[do:do+ds])
    if add: D=D[:vbase-do]+b'\0'*max(0,vbase-do-len(D))+newv; D+=b'\0'*(al(do+len(D),16)-do-len(D)); struct.pack_into('<I',D,4,len(D))
    v+=D; X=bytearray(b'NpxE'+struct.pack('<II',0,n0+len(add)))
    for e in dst.exp+exp: X+=struct.pack('<4I',*e)
    X+=b'\0'*(al(len(X),16)-len(X)); struct.pack_into('<I',X,4,len(X)); v+=X
    Q=bytearray(b'NrtP'+b'\0'*4); cur=None; ends={i for i,p in enumerate(dst.ptr) if p[1]==0}
    def put(p): Q.extend(struct.pack('<IHHI',*p))
    for i,p in enumerate(dst.ptr):
        if p[1]==2:
            if cur==1: [put(z) for z in nb]
            cur=p[2]; put(p)
        elif p[1]==3: put((mv(p[0]) if cur==1 else p[0],3,p[2],mv(p[3])))
        else:
            if cur==0: [put(z) for z in nv]; cur=None
            if p==(0,0,0,0) and i==min(ends): put(p)
    Q+=b'\0'*(al(len(Q),16)-len(Q)); struct.pack_into('<I',Q,4,len(Q)); v+=Q
    o,l=dst.B['EndC']; v+=dst.v[o:o+l]; return bytes(v),bytes(b)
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
