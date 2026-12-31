"""Rough listing of an Apt screen's scripts: finds the word pools (op 0x88) and prints the code after them."""
import sys; sys.path.insert(0,'/home/claude/fe'); from apt import *
OP={0x00:'end',0x04:'next',0x05:'prev',0x06:'play',0x07:'stop',0x0a:'add',0x0b:'sub',0x0c:'mul',0x0d:'div',0x0e:'==',0x0f:'<',0x10:'and',0x11:'or',0x12:'not',0x17:'pop',0x1c:'getvar',0x1d:'setvar',0x3a:'delete',0x3c:'deflocal',0x3d:'call',0x3e:'return',0x3f:'mod',0x40:'new',0x41:'local',0x42:'array',0x43:'object',0x44:'typeof',0x47:'add2',0x48:'<2',0x49:'==2',0x4c:'dup',0x4d:'swap',0x4e:'getmember',0x4f:'setmember',0x50:'inc',0x51:'dec',0x52:'callmethod',0x53:'newmethod',0x56:'thisvar',0x57:'global',0x58:'0+var',0x59:'push0',0x5a:'push1',0x5b:'callfuncpop',0x5c:'callfunc',0x5d:'callmethpop',0x5e:'callmeth',0x60:'&',0x66:'===',0x67:'>',0x69:'extends',0x70:'pushthis',0x71:'pushglobal',0x72:'zerovar',0x73:'true',0x74:'false',0x75:'null',0x76:'undef',0x77:'?77'}
def consts(a):
    c=a.c; n,p=struct.unpack_from('<2Q',c,0x20); r=[]
    for k in range(n):
        t,v=struct.unpack_from('<QQ',c,p+16*k)
        r.append(c[v:c.index(b'\0',v)].decode('latin1') if t==1 and v<len(c) else (t,v))
    return r
def pools(a):
    """[(offset of op, [names], offset of code)]"""
    r=[]; C=consts(a); d=a.d
    for o in range(0,len(d)-24,8):
        if d[o]==0x88 and not any(d[o+1:o+8]):
            n,p=a.u('<QQ',o+8)
            if 0<n<5000 and p+8*n<=len(d):
                ix=struct.unpack_from(f'<{n}Q',d,p)
                if all(i<len(C) for i in ix): r.append((o,[C[i] for i in ix],o+24,p))
    return r
def dis(a,o,end,P):
    d=a.d; out=[]; w=lambda i: repr(P[i]) if i<len(P) else f'?{i}'
    def al(x,n=8): return (x+n-1)//n*n
    while o<end:
        s=o; b=d[o]; o+=1
        if b in(0xa2,0xae,0xaf,0xb0,0xb1,0xb2,0xb3): n={0xa2:'push',0xae:'var',0xaf:'.',0xb0:'callfuncpop',0xb1:'callfunc',0xb2:'callmethpop',0xb3:'callmeth'}[b]; t=f'{n} {w(d[o])}'; o+=1
        elif b==0xa3: t=f"push {w(struct.unpack_from('<H',d,o)[0])}"; o+=2
        elif b==0xb9: t=f'reg {d[o]}'; o+=1
        elif b==0xb5: t=f"int {struct.unpack_from('<b',d,o)[0]}"; o+=1
        elif b==0xb6: t=f"int {struct.unpack_from('<h',d,o)[0]}"; o+=2
        elif b==0xb4: t=f"float {struct.unpack_from('<f',d,o)[0]:g}"; o+=4
        elif b in(0x99,0x9d,0xb8): o=al(o,8); t={0x99:'jump',0x9d:'if',0xb8:'ifnot'}[b]+f" {o+4+struct.unpack_from('<i',d,o)[0]:#x}"; o+=4
        elif b==0x87: o=al(o,8); t=f"store {struct.unpack_from('<I',d,o)[0]}"; o+=4
        elif b in(0xa1,0xa4,0xa5,0xa6,0xa7): o=al(o); t=f"{ {0xa1:'pushs',0xa4:'gets',0xa5:'.s',0xa6:'sets',0xa7:'setm'}[b]} {a.s_(struct.unpack_from('<Q',d,o)[0])!r}"; o+=8
        elif b==0x88: o=al(o); t='pool'; o+=16
        elif b==0x96: o=al(o); n,p=struct.unpack_from('<QQ',d,o); t='pushdata '+', '.join(str(w(x)) if x<len(P) else str(x) for x in struct.unpack_from(f'<{min(n,20)}Q',d,p)); o+=16
        elif b==0x8e: o=al(o); q=struct.unpack_from('<Q3IQI',d,o); t=f"function2 {a.s_(q[0])!r} args {q[1]}"; o+=48
        elif b==0x9b: o=al(o); t=f"function {d[o:o+40].hex(' ',4)}"; o+=40
        elif b in OP: t=OP[b]
        else: t=f'?? {b:#x}'
        out.append((s,t))
    return out
