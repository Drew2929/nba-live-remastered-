import sys
d=open(sys.argv[1],'rb').read(); a=int(sys.argv[2],0) if len(sys.argv)>2 else 0; n=int(sys.argv[3],0) if len(sys.argv)>3 else 256
for i in range(a,min(a+n,len(d)),16): print('%05x'%i,d[i:i+16].hex(' ',4).ljust(36),''.join(chr(c) if 32<=c<127 else '.' for c in d[i:i+16]))
