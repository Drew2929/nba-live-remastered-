import struct
from ea import unchunk
M=(1<<64)-1
def mix(a,b,c):
    for s in ((43,0),(9,1),(8,0),(38,0),(23,1),(5,0),(35,0),(49,1),(11,0),(12,0),(18,1),(22,0)):
        pass
    a=(a-b-c)&M;a^=c>>43
    b=(b-c-a)&M;b^=(a<<9)&M
    c=(c-a-b)&M;c^=b>>8
    a=(a-b-c)&M;a^=c>>38
    b=(b-c-a)&M;b^=(a<<23)&M
    c=(c-a-b)&M;c^=b>>5
    a=(a-b-c)&M;a^=c>>35
    b=(b-c-a)&M;b^=(a<<49)&M
    c=(c-a-b)&M;c^=b>>11
    a=(a-b-c)&M;a^=c>>12
    b=(b-c-a)&M;b^=(a<<18)&M
    c=(c-a-b)&M;c^=b>>22
    return a,b,c
def h64(k,level=0x11223344AABBCCDD if 0 else 0xABCDEF0011223344):
    k=k.encode() if isinstance(k,str) else k
    a=b=level;c=0x9e3779b97f4a7c13;n=len(k);i=0
    while n-i>=24:
        x,y,z=struct.unpack_from('<3Q',k,i);a=(a+x)&M;b=(b+y)&M;c=(c+z)&M;a,b,c=mix(a,b,c);i+=24
    c=(c+n)&M;t=k[i:]
    for j,ch in enumerate(t):
        if j<8:a=(a+(ch<<(8*j)))&M
        elif j<16:b=(b+(ch<<(8*(j-8))))&M
        else:c=(c+(ch<<(8*(j-15))))&M
    return mix(a,b,c)[2]
def h32(k,init=0xABCDEF00):
    k=k.encode() if isinstance(k,str) else k
    m=0xffffffff;a=b=0x9e3779b9;c=init;n=len(k);i=0
    def mx(a,b,c):
        a=(a-b-c)&m;a^=c>>13;b=(b-c-a)&m;b^=(a<<8)&m;c=(c-a-b)&m;c^=b>>13
        a=(a-b-c)&m;a^=c>>12;b=(b-c-a)&m;b^=(a<<16)&m;c=(c-a-b)&m;c^=b>>5
        a=(a-b-c)&m;a^=c>>3;b=(b-c-a)&m;b^=(a<<10)&m;c=(c-a-b)&m;c^=b>>15
        return a,b,c
    while n-i>=12:
        x,y,z=struct.unpack_from('<3I',k,i);a=(a+x)&m;b=(b+y)&m;c=(c+z)&m;a,b,c=mx(a,b,c);i+=12
    c=(c+n)&m;t=k[i:]
    for j,ch in enumerate(t):
        if j<4:a=(a+(ch<<(8*j)))&m
        elif j<8:b=(b+(ch<<(8*(j-4))))&m
        else:c=(c+(ch<<(8*(j-7))))&m
    return mx(a,b,c)[2]
