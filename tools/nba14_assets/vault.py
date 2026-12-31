import struct,re
from vlt import h32
from ea import unchunk
def blocks(d):
    o=0;r={}
    while o+8<=len(d):
        t,s=d[o:o+4][::-1].decode('latin1'),struct.unpack('<I',d[o+4:o+8])[0]
        if s<8: break
        r[t]=(o,s); o+=s
    return r
class Vault:
    def __init__(s,name):
        s.b=unchunk(open(name+'.bin','rb').read()); s.v=unchunk(open(name+'.vlt','rb').read()); B=blocks(s.v); s.B=B
        o,n=blocks(s.b)['StrE']; s.str=[x.decode() for x in s.b[o+8:o+n].split(b'\0') if x]
        o,_=B['ExpN']; n=struct.unpack('<Q',s.v[o+8:o+16])[0] if 0 else struct.unpack('<I',s.v[o+8:o+12])[0]; s.exp=[struct.unpack('<4I',s.v[o+12+16*i:o+28+16*i]) for i in range(n)]
        o,l=B['PtrN']; s.ptr=[struct.unpack('<IHHI',s.v[o+8+12*i:o+20+12*i]) for i in range((l-8)//12)]
def names(*v):
    N={}
    for x in v:
        for q in x.str: N[h32(q)]=q; N[h32(q.lower())]=q
    return N
