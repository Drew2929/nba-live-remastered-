import struct
T=[]
for i in range(256):
    c=i<<24
    for _ in range(8): c=((c<<1)^0x04C11DB7 if c&0x80000000 else c<<1)&0xffffffff
    T.append(c)
def crc(d,c=0xffffffff):
    for x in d: c=((c<<8)&0xffffffff)^T[(c>>24)^x]
    return c
