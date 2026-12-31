import struct,numpy as np,texture2ddecoder as td
from PIL import Image
def info(d):
    w=struct.unpack('<8I',d[16:48])
    fmt=(w[1]>>20)&63; nf=(w[1]>>26)&15; W=(w[2]&0x3fff)+1; H=((w[2]>>14)&0x3fff)+1; mips=((w[3]>>16)&15)+1; tile=(w[3]>>20)&31; pitch=((w[4]>>13)&0x3fff)+1
    return fmt,nf,W,H,mips,tile,pitch
M=[ (sum(((i>>(2*b))&1)<<b for b in range(3)), sum(((i>>(2*b+1))&1)<<b for b in range(3))) for i in range(64)]
def load(p):
    d=p if isinstance(p,(bytes,bytearray)) else open(p,'rb').read(); fmt,nf,W,H,m,t,pi=info(d); bs=8 if fmt in(35,38) else 16
    bw,bh=max(pi//4,1),(H+3)//4; bh8=(bh+7)//8*8; bw8=(bw+7)//8*8
    a=np.frombuffer(d[256:256+bw8*bh8*bs],np.uint8).reshape(bh8//8,bw8//8,64,bs)
    o=np.zeros((bh8,bw8,bs),np.uint8)
    for k,(x,y) in enumerate(M): o[y::8,x::8]=a[:,:,k]
    raw=o[:bh,:(W+3)//4].tobytes()
    if fmt==36: raw=b''.join(raw[i+8:i+16] for i in range(0,len(raw),16)) # its own alpha is not read
    f={36:td.decode_bc1,35:td.decode_bc1,37:td.decode_bc3,39:td.decode_bc5,41:td.decode_bc7,38:td.decode_bc4}[fmt]
    im=np.frombuffer(f(raw,W,H),np.uint8).reshape(H,W,4)[:,:,[2,1,0,3]]
    return im,(fmt,nf,W,H,m,t,pi)
