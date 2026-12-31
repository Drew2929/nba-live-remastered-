import sys,struct,zlib
a=open(sys.argv[1],'rb').read(); d=zlib.decompress(open(sys.argv[2],'rb').read()); o=open(sys.argv[3],'wb'); p=0
while p<len(d):
    if d[p]==0: _,i,n=struct.unpack_from('<BII',d,p); p+=9; o.write(a[i:i+n])
    else: _,n=struct.unpack_from('<BI',d,p); p+=5; o.write(d[p:p+n]); p+=n
