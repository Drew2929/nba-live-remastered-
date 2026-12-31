"""Unpacks LIVE 14 front end archives (chunkref/chunkzip, EB archives)."""
import struct,zlib,os,sys,glob
sys.path.insert(0,'/home/claude/l19')
def refpack(d,o=0):
    f=d[o]; assert d[o+1]==0xfb; i=o+2; w=4 if f&0x80 else 3
    if f&1: i+=w
    n=int.from_bytes(d[i:i+w],'big'); i+=w; r=bytearray()
    while True:
        a=d[i]
        if a<0x80: b=d[i+1]; i+=2; p=a&3; c=((a>>2)&7)+3; q=((a&0x60)<<3)+b+1
        elif a<0xc0: b,e=d[i+1],d[i+2]; i+=3; p=b>>6; c=(a&0x3f)+4; q=((b&0x3f)<<8)+e+1
        elif a<0xe0: b,e,h=d[i+1:i+4]; i+=4; p=a&3; c=((a&0xc)<<6)+h+5; q=((a&0x10)<<12)+(b<<8)+e+1
        elif a<0xfc: p=((a&0x1f)<<2)+4; i+=1; r+=d[i:i+p]; i+=p; continue
        else: p=a&3; i+=1; r+=d[i:i+p]; break
        r+=d[i:i+p]; i+=p
        if q>=c: r+=r[len(r)-q:len(r)-q+c]
        else:
            for _ in range(c): r.append(r[-q])
    assert len(r)==n,(len(r),n); return bytes(r)
def un(d):
    if d[:8] not in(b'chunkref',b'chunkzip'): return d
    v,total,chunk,n,al=struct.unpack_from('>5I',d,8); o=40; out=[]
    for k in range(n):
        while (o+8)%al: o+=1
        s,fl=struct.unpack_from('>2I',d,o); o+=8; x=d[o:o+s]; out.append(refpack(x) if fl==2 else zlib.decompress(x,-15) if fl==1 else x); o+=s
    r=b''.join(out); assert len(r)==total,(len(r),total); return r
def big(d):
    """(name, bytes) of an EB archive"""
    assert d[:2]==b'EB',d[:8]; n,flags=struct.unpack('>IH',d[4:10]); shift=d[10]; no,_=struct.unpack('>II',d[12:20]); nl=d[20]; es=20 if flags&1 else 16; r=[]
    for k in range(n):
        e=struct.unpack('>5I' if es==20 else '>4I',d[48+k*es:48+k*es+es]); nm=d[no+k*nl+2:no+(k+1)*nl].split(b'\0')[0].decode(); r.append((nm,e,shift,flags))
    return r
def files(d):
    d=un(d); r={}
    for nm,e,sh,fl in big(d):
        x=d[e[0]<<sh:(e[0]<<sh)+(e[1] or e[2])]
        r[nm]=refpack(x) if e[1] and e[1]!=e[2] and x[1:2]==b'\xfb' else x; assert len(r[nm])==e[2] or e[1]==0 or e[2]==0,(nm,len(r[nm]),e)
    return r
def pack(d,new):
    """The archive `d` with the entries of `new` (name -> bytes) in place of its own; those go in unpacked, the others stay as they are."""
    d=un(d); es=big(d); first=min(e[0]<<sh for _,e,sh,_ in es); out=bytearray(d[:first]); left=dict(new)
    for k,(nm,e,sh,fl) in sorted(enumerate(es),key=lambda x:x[1][1][0]):
        assert not fl&1; out+=b'\0'*(-len(out)%16); o=len(out)
        if nm in left: x=left.pop(nm); out+=x; struct.pack_into('>3I',out,48+16*k,o>>sh,0,len(x))
        else: x=d[e[0]<<sh:(e[0]<<sh)+(e[1] or e[2])]; out+=x; struct.pack_into('>3I',out,48+16*k,o>>sh,e[1],e[2])
    assert not left,left.keys(); out+=b'\0'*(-len(out)%16); struct.pack_into('>Q',out,24,len(out)); return bytes(out)
if __name__=='__main__':
    for f in sys.argv[1:]:
        d=un(open(f,'rb').read()); print('##',f,len(d),d[:48].hex(' ',4))
        for x in big(d)[:40]: print('  ',x)
