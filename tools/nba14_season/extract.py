"""Every player's own body numbers: LIVE 14 and LIVE 19. -> bodies14.json, bodies19.json (id -> name, key, 24 numbers)."""
import struct,json,sys,numpy as np
sys.path.insert(0,'/home/claude/l19')
from vault import blocks
from vlt import h32,h64
REG='belly biceps calves chest forearms shoulders thighs traps'.split(); T='Skinny Muscular Heavy'.split()
NAMES=[f'{r}_Normalized_{t}' for r in REG for t in T]
def values(v,cls,w,h):
    """key -> 24 numbers. w: bytes of a hash (4 or 8)."""
    f='<I' if w==4 else '<Q'; idx={h(n):i for i,n in enumerate(NAMES)}; C=struct.pack(f,cls); r={}; o=-1
    while 1:
        o=v.find(C,o+1)
        if o<0: return r
        key=struct.unpack_from(f,v,o-w)[0]
        if w==4: n=struct.unpack_from('<I',v,o-w+0xc)[0]; p=o-w+0x30
        else: n=struct.unpack_from('<I',v,o-w+24)[0]; p=o-w+64
        if n>24 or n==0: continue
        x=[0.]*24; ok=True
        for i in range(n):
            a=struct.unpack_from(f,v,p+i*24)[0]; 
            if a not in idx: ok=False; break
            x[idx[a]]=struct.unpack_from('<f',v,p+i*24+8)[0]
        if ok: r[key]=[round(q,4) for q in x]
