import numpy as np,sys,struct,zlib
a=open(sys.argv[1],'rb').read(); b=open(sys.argv[2],'rb').read(); A=np.frombuffer(a,'u1'); B=np.frombuffer(b,'u1'); ops=[]; i=j=0; lit=bytearray(); L=0
def flush():
    global lit
    if lit: ops.append(struct.pack('<BI',1,len(lit))+bytes(lit)); lit=bytearray()
while j<len(b):
    n=0; w=4096
    while i+n<len(a) and j+n<len(b):
        m=min(w,len(a)-i-n,len(b)-j-n); d=np.flatnonzero(A[i+n:i+n+m]!=B[j+n:j+n+m])
        if len(d): n+=int(d[0]); break
        n+=m; w=min(w*2,1<<24)
    if n>=24: flush(); ops.append(struct.pack('<BII',0,i,n)); i+=n; j+=n; continue
    lit+=b[j:j+1] ; j+=1; i+=1
    k=a.find(b[j:j+48],max(0,i-200000),i+400000) if j%4==0 else -1
    if k>=0: i=k
flush(); o=zlib.compress(b''.join(ops),9); open(sys.argv[3],'wb').write(o); print(len(ops),len(o))
