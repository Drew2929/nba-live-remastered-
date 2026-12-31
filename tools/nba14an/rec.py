"""grow a GD.DATA record: append pieces, set pointers, keep the list of pointers at its end right"""
import struct
class Rec:
    def __init__(s,src,b):
        i=src.find(b); assert src.count(b)==1; s.i=i-16; s.old=len(b)+16; s.head=src[i-16:i-8]; u=struct.unpack_from('>I',src,i-4)[0]-16; s.b=bytearray(b[:u]); n=struct.unpack_from('>I',b,u)[0]; s.rel=list(struct.unpack_from('>%dI'%n,b,u+4))
    def add(s,x,al=8):
        while len(s.b)%al: s.b.append(0)
        o=len(s.b); s.b+=x; return o
    def ptr(s,at,to):
        struct.pack_into('>Q',s.b,at,to)
        if at not in s.rel: s.rel.append(at)
    def arr(s,at,data,n): struct.pack_into('>II',s.b,at,n,n); s.ptr(at+8,s.add(data))
    def out(s):
        while len(s.b)%4: s.b.append(0)
        r=bytes(s.b)+struct.pack('>I',len(s.rel))+struct.pack('>%dI'%len(s.rel),*s.rel); r+=b'\0'*(-len(r)%8); return s.head+struct.pack('>II',len(r)+16,len(s.b)+16)+r
def join(src,recs,new=()):
    """recs: changed Rec objects; new: whole records, put before the first changed one"""
    out=bytearray(); p=0; first=True
    for r in sorted(recs,key=lambda r:r.i):
        out+=src[p:r.i]
        if first: out+=b''.join(new); first=False
        out+=r.out(); p=r.i+r.old
    out+=src[p:]; room=struct.unpack_from('>I',src,12)[0]; struct.pack_into('>II',out,8,len(out),max([room]+[len(r.out()) for r in recs]+[len(x) for x in new])); return bytes(out)
