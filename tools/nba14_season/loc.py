"""LIVE 14's words (data/kettle/loc/eng_us.db): a t3db table with Huffman-packed text. words(d) -> {id: (text, record)}; change(d,{id: text}) -> new file, only for texts that fit in the old one's place."""
import struct,sys
def parts(d):
    o=24+8+4+struct.unpack_from('<I',d,28)[0]; h=struct.unpack_from('<IIIIHH',d,o); nf=d[o+24]; rec=o+36+16*nf; b=(rec+h[5]*h[1]+3)//4*4; return o,rec,h[5],b
def tree(d,b):
    n=struct.unpack_from('<I',d,parts(d)[1])[0]; return struct.unpack_from(f'<{n//2}H',d,b),n
def unpack(d,b,T,at,k):
    """k: bytes of the length in front (big end first)."""
    n=int.from_bytes(d[b+at:b+at+k],'big'); p=b+at+k; o=bytearray(); q=0; i=0
    while len(o)<n:
        v=T[2*q+((d[p+i//8]>>(7-i%8))&1)]; i+=1
        if v>=256: o.append(v>>8); q=0
        else: q=v
    return bytes(o),i//8+1+k
def words(d):
    o,rec,num,b=parts(d); T,_=tree(d,b); r={}
    for i in range(num):
        t,h,s,z=struct.unpack_from('<IiII',d,rec+16*i); r[unpack(d,b,T,s,1)[0].decode('latin1')]=(unpack(d,b,T,t,2)[0].decode('utf8','replace'),i)
    return r
def codes(T):
    r={}; st=[(0,'')]
    while st:
        q,c=st.pop()
        for x in(0,1):
            v=T[2*q+x]
            if v>=256: r[v>>8]=c+str(x)
            elif v: st.append((v,c+str(x)))
    return r
def pack1(b,C,k):
    s=''.join(C[x] for x in b); s+='0'*(8-len(s)%8); return len(b).to_bytes(k,'big')+int(s,2).to_bytes(len(s)//8,'big')
def change(d,new):
    """A new file with other texts; ids stay, so the order by hash stays."""
    from crc import crc
    o,rec,num,b=parts(d); T,n=tree(d,b); C=codes(T); head=bytearray(d[:b]); blob=bytearray(d[b:b+n]); left=dict(new)
    for i in range(num):
        t,h,s,z=struct.unpack_from('<IiII',d,rec+16*i); sid=unpack(d,b,T,s,1)[0]; k=sid.decode('latin1'); x=left.pop(k).encode() if k in left else None
        a=pack1(x,C,2) if x is not None else d[b+t:b+t+unpack(d,b,T,t,2)[1]]
        struct.pack_into('<I',head,rec+16*i,len(blob)); blob+=a; struct.pack_into('<I',head,rec+16*i+8,len(blob)); blob+=pack1(sid,C,1)
    assert not left,list(left)[:5]
    struct.pack_into('<I',head,o+12,len(blob)); blob+=bytes(-len(blob)%4); struct.pack_into('<I',head,8,len(head)+len(blob)+4); struct.pack_into('<I',head,20,crc(head[:20]))
    struct.pack_into('<I',head,o+32,crc(head[o:o+32]))
    out=head+blob; return bytes(out+struct.pack('<I',crc(out[o+36:])))
