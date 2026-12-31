import struct,zlib
def entries(d):
    n,flags=struct.unpack('>IH',d[4:10]); shift=d[10]; no,_=struct.unpack('>II',d[12:20]); nl=d[20]
    es=20 if flags&1 else 16; r=[]
    for k in range(n):
        o,x,s=struct.unpack('>III',d[48+k*es:60+k*es]); r.append((d[no+k*nl+2:no+(k+1)*nl].split(b'\0')[0].decode(),o<<shift,s))
    return r
def unchunk(d):
    if d[:8]!=b'chunkzip': return d
    ver,total,csize,n,align=struct.unpack('>IIIII',d[8:28])
    out=b''; p=28
    unchunk.info=(ver,total,csize,n,align)
    # chunk header: size, type; data aligned to 16 after the 8 byte header
    p=32
    for i in range(n):
        p=(p+8+15)//16*16-8 if True else p
        s,t=struct.unpack('>II',d[p:p+8]); p+=8
        c=d[p:p+s]; p+=s
        if t==4: out+=c
        else:
            o=zlib.decompressobj(-15); out+=o.decompress(c)
    return out
