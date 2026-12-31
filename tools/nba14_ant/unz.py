import struct,zlib,sys
def unz(d):
    if d[:8]!=b'chunkzip': return d
    v,total,chunk,n,al=struct.unpack_from('>5I',d,8); o=40; out=[]
    for k in range(n):
        # the chunk's data starts on the alignment, its 8 byte head right before it
        while (o+8)%al: o+=1
        s,fl=struct.unpack_from('>2I',d,o); o+=8
        out.append(zlib.decompress(d[o:o+s],-15) if fl==1 else d[o:o+s]); o+=s
    r=b''.join(out); assert len(r)==total,(len(r),total); return r
if __name__=='__main__':
    for f in sys.argv[1:]:
        r=unz(open(f,'rb').read()); open(f+'.raw','wb').write(r); print(f,len(r),r[:64])
