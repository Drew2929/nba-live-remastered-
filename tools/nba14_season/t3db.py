"""EA t3db databases (NBA LIVE 14 and 19): read, change values in place, write back."""
import struct,xml.etree.ElementTree as X
def meta(p):
    r={}
    for t in X.parse(p).getroot().iter('table'):
        r[t.get('shortname')]=(t.get('name'),{x.get('shortname'):dict(x.attrib) for x in t.iter('field')})
    return r
class DB:
    def __init__(s,p,m):
        s.d=bytearray(open(p,'rb').read()); d=s.d; s.m=meta(m); s.t={}
        n=struct.unpack_from('<I',d,16)[0]; b=24+n*8+4
        for i in range(n):
            nm=d[24+i*8:28+i*8].decode(); o=b+struct.unpack_from('<I',d,28+i*8)[0]
            u,size,bits,comp,cap,num=struct.unpack_from('<IIIIHH',d,o); nf=d[o+24]
            F=[]
            for k in range(nf):
                t,bo,fn,bd=struct.unpack_from('<II4sI',d,o+36+16*k); fn=fn.decode(); a=s.m[nm][1].get(fn,{}) if nm in s.m else {}
                F.append((a.get('name',fn),t,bo,bd,int(a.get('rangelow',0) or 0)))
            s.t[s.m[nm][0] if nm in s.m else nm]=dict(short=nm,o=o,size=size,bits=bits,comp=comp,cap=cap,num=num,f=F,rec=o+36+16*nf)
    def get(s,t,k,f):
        b=s.t[t]['rec']+k*s.t[t]['size']; n,ty,bo,bd,lo=f
        if ty==3: # whole number, little end first
            v=int.from_bytes(s.d[b+bo//8:b+bo//8+8],'little')>>(bo%8)&((1<<bd)-1); return v+lo
        if ty==4: return struct.unpack_from('<f',s.d,b+bo//8)[0]
        if ty==0: return bytes(s.d[b+bo//8:b+(bo+bd)//8]).split(b'\0')[0].decode('utf8','replace')
        return int.from_bytes(s.d[b+bo//8:b+bo//8+4],'little')
    def rows(s,t):
        T=s.t[t]; return [{f[0]:s.get(t,k,f) for f in T['f']} for k in range(T['num'])]
    def put(s,t,k,f,x):
        """Sets a value; False if it does not fit the field."""
        b=s.t[t]['rec']+k*s.t[t]['size']; n,ty,bo,bd,lo=f
        if ty==3:
            v=int(x)-lo
            if v<0 or v>=1<<bd: return False
            o=b+bo//8; w=int.from_bytes(s.d[o:o+8],'little'); m=((1<<bd)-1)<<(bo%8); s.d[o:o+8]=((w&~m)|(v<<(bo%8))).to_bytes(8,'little'); return True
        if ty==4: struct.pack_into('<f',s.d,b+bo//8,x); return True
        if ty==0:
            q=x.encode(); 
            if len(q)>=bd//8: return False
            s.d[b+bo//8:b+(bo+bd)//8]=q.ljust(bd//8,b'\0'); return True
        return False
    def save(s,p):
        from crc import crc
        for t in s.t.values():
            e=t['rec']+t['num']*t['size']; struct.pack_into('<I',s.d,e,crc(s.d[t['o']+36:e]))
        open(p,'wb').write(s.d)
