import sys,struct,capstone,numpy as np
S=0xb81008; d=open('/home/claude/light/boot.bin','rb').read(); img=d[S:]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.skipdata=True
def st(o):
    e=img.find(b'\0',o); s=img[o:e]
    return s.decode() if 3<len(s)<90 and all(32<=c<127 for c in s) else None
def dis(a,b):
    for i in md.disasm(img[a:b],a):
        n=''
        if 'rip' in i.op_str:
            try:
                dd=int(i.op_str.split('rip')[1].replace(' ','').split(']')[0],16); t=i.address+i.size+dd; n=f'; {t:#x} {st(t) or ""}'
                if i.mnemonic.startswith('v') : n+=f' f={struct.unpack_from("<f",img,t)[0]:.6g}' if t+4<len(img) else ''
            except Exception as e: pass
        print(f'{i.address:x}: {i.mnemonic} {i.op_str}{n}')
_a=np.frombuffer(img[:0x2d20000],'u1')
def refs(t):
    """places with a rip-relative disp32 to t"""
    r=[]
    b=np.frombuffer(img[:0x2d20000-3],'u1')
    for k in range(4):
        w=np.frombuffer(img[k:k+((0x2d20000-8-k)//4)*4],'<i4'); p=np.arange(len(w),dtype='i8')*4+k
        for extra in (0,4,1): r+= (p[(p+4+extra+w)==t]).tolist()
    return sorted(r)
def func(a):
    while not(img[a:a+4]==b'\x55\x48\x89\xe5'): a-=1
    return a
def calls(t):
    r=[]
    for k in range(4):
        w=np.frombuffer(img[k:k+((0x2d20000-8-k)//4)*4],'<i4'); p=np.arange(len(w),dtype='i8')*4+k
        q=p[(p+4+w)==t]; r+=[int(x)-1 for x in q if img[x-1] in(0xe8,0xe9)]
    return sorted(r)
if __name__=='__main__':
    c=sys.argv[1]
    if c=='d': dis(int(sys.argv[2],16),int(sys.argv[3],16))
    if c=='r':
        for t in sys.argv[2:]: print(t,[(hex(x),hex(func(x))) for x in refs(int(t,16))])
    if c=='c': print([(hex(x),hex(func(x))) for x in calls(int(sys.argv[2],16))])
