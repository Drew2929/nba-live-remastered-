"""Reads EA ANT banks (GD.STRM: a type table, GD.REFL, and records, GD.DATA) of NBA LIVE 14."""
import struct,mmap
class Type: pass
class Bank:
    def __init__(s,path):
        s.d=d=open(path,'rb').read(); assert d[:8]==b'GD.STRMb'; s.types={}; s.byid={}
        o=0x10; assert d[o:o+8]==b'GD.REFLb'; size=struct.unpack_from('>I',d,o+8)[0]; b=o+16
        n=struct.unpack_from('>Q',d,b)[0]; offs=struct.unpack_from(f'>{n}Q',d,b+8)
        for a in offs:
            t=Type(); lo,hi,t.size,t.align,so,sl,z,t.id=struct.unpack_from('>iiIIIIII',d,b+a); st=d[b+a+so:b+a+so+sl]; nm=lambda q: st[q:st.index(b'\0',q)].decode()
            t.name=nm(1); t.fields=[]
            for k in range(hi-lo+1):
                nat,es,off,no,cnt,arr,al,x,to=struct.unpack_from('>IIIIHHHHQ',d,b+a+32+32*k); t.fields.append((nm(no),to,off,cnt,arr,es))
            s.types[a]=t; s.byid[t.id]=t
        o+=size; s.recs=[]
        while o+16<=len(d) and d[o:o+7]==b'GD.DATA':
            n,m=struct.unpack_from('>II',d,o+8); s.recs.append((o,n,m)); o+=n
        s.end=o; s.lim=1<<40
    def val(s,base,at,to,cnt,arr,es,depth=0,maxn=1<<30):
        t=s.types.get(to)
        if t is None: return ('?',hex(to),s.d[at:at+max(es,8)].hex())
        if arr:
            c1,c2,p=struct.unpack_from('>IIQ',s.d,at)
            if t.name in s.P: k=max(0,min(c1,maxn,(s.lim-p)//t.size)); return list(struct.unpack_from('>%d%s'%(k,s.P[t.name][1]),s.d,base+p))
            if c1>200000 or p+c1*t.size>s.lim: return ['?',c1,p]
            return [s.one(base,base+p+i*t.size,t,depth,maxn) for i in range(min(c1,maxn))]
        if cnt>1: return [s.one(base,at+i*t.size,t,depth,maxn) for i in range(cnt)]
        return s.one(base,at,t,depth,maxn)
    P={'Bool':'>?','Int8':'>b','UInt8':'>B','Int16':'>h','UInt16':'>H','Int32':'>i','UInt32':'>I','Float':'>f','Int64':'>q','UInt64':'>Q','Double':'>d'}
    def one(s,base,at,t,depth,maxn):
        if t.name in s.P: return struct.unpack_from(s.P[t.name],s.d,at)[0]
        if t.name=='String':
            c,_,p=struct.unpack_from('>IIQ',s.d,at); return s.d[base+p:base+p+c].split(b'\0')[0].decode('latin1')
        if t.name=='Guid': return s.d[at:at+16].hex()
        return {f[0]:s.val(base,at+f[2],*f[1:2],*f[3:],depth+1,maxn) for f in t.fields}
def obj(b,i,maxn=1<<30):
    o,n,m=b.recs[i]; base=o+16; t=b.byid[struct.unpack_from('>I',b.d,base+0x14)[0]]; r=b.one(base,base+0x20,t,0,maxn); return t,r
def rtype(b,i): return b.byid[struct.unpack_from('>I',b.d,b.recs[i][0]+16+0x14)[0]].name
def whole(b,i,maxn=1<<30):
    """The record with everything it inherits: name -> value; '__type' the types from the record's own down."""
    o,n,m=b.recs[i]; base=o+16; at=0; r={}; ty=[]; b.lim=n
    while True:
        t=b.byid[struct.unpack_from('>I',b.d,base+at+0x14)[0]]; ty.append(t.name)
        q=b.one(base+at,base+at+0x20,t,0,maxn) if False else b.one(base,base+at+0x20,t,0,maxn)
        for k,v in q.items():
            if k not in r or k.startswith('__') and not r[k]: r[k]=v
        f=[x for x in t.fields if x[0]=='__base']; p=struct.unpack_from('>Q',b.d,base+at+0x20+f[0][2])[0] if f else 0
        if not p: break
        at=p
    r.pop('__base',None); r['__type']=ty; return r
