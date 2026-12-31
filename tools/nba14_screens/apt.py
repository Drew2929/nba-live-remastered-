"""Reads (and patches in place) LIVE 14's Apt screens: characters, frames, placements."""
import struct,sys
T={1:'shape',2:'text',3:'font',4:'button',5:'sprite',7:'bitmap',9:'movie'}
class Apt:
    def __init__(s,data,const):
        s.d=bytearray(data); s.c=const; s.root=struct.unpack_from('<Q',const,0x18)[0]
        r=s.root; s.frames,s.fptr=s.u('<2Q',r+0x20); s.nchar,s.cptr=s.u('<2Q',r+0x38); s.W,s.H,s.ms,s.nimp=s.u('<4I',r+0x48); s.imp,s.nexp,s.exp=s.u('<3Q',r+0x58)
        s.chars=[s.u('<Q',s.cptr+8*k)[0] for k in range(s.nchar)]
    def u(s,f,o): return struct.unpack_from(f,s.d,o)
    def s_(s,o):
        if not o or o>=len(s.d): return None
        return bytes(s.d[o:s.d.index(0,o)]).decode('latin1')
    def ctl(s,n,p):
        for k in range(n): yield s.u('<Q',p+8*k)[0]
    def frame(s,fp,k): return s.u('<QQ',fp+16*k)
    def controls(s,c):
        """(frame, offset, type) of a sprite or movie"""
        o=s.chars[c]; n,fp=s.u('<QQ',o+0x20)
        for k in range(n):
            m,p=s.frame(fp,k)
            for q in s.ctl(m,p): yield k,q,s.u('<I',q)[0]
    def place(s,q):
        fl,dep,ch=s.u('<IiI',q+8); m=s.u('<6f',q+20); col,add=s.u('<2I',q+44); nm=s.u('<Q',q+56)[0]; clip=s.u('<i',q+64)[0]
        return dict(o=q,fl=fl,depth=dep,ch=ch,m=m,col=col,add=add,name=s.s_(nm) if fl&0x20 else None,clip=clip)
    def info(s,c):
        o=s.chars[c]
        if not o: return 'none',{}
        t=s.u('<I',o)[0]; r={}
        if t==1: r=dict(raw=(s.u('<I',o+0x10)[0]>>16,)+s.u('<4f',o+0x20))
        elif t==7: r=dict(tex=s.u('<Q',o+0x20)[0])
        elif t==2: r=dict(b=s.u('<4f',o+0x20),x=s.d[o+0x30:o+0x70].hex(' ',4))
        return T.get(t,t),r
def dump(a,c=0,ind=0,seen=(),maxf=2,out=print):
    t,r=a.info(c)
    if t in('sprite','movie') and c not in seen:
        o=a.chars[c]; n,_=a.u('<QQ',o+0x20)
        for f,q,k in a.controls(c):
            if f>=maxf: break
            if k==3:
                p=a.place(q); t2,r2=a.info(p['ch']) if p['fl']&2 else ('move',{}); out('  '*ind+f"f{f}/{n} d{p['depth']} #{p['ch']} {t2} {p['name'] or ''} {['%.4g'%x for x in p['m']] if p['fl']&4 else ''} {'col %08x'%p['col'] if p['fl']&8 else ''} {'clip %d'%p['clip'] if p['clip']!=-1 else ''} {r2 if t2 in('text','bitmap') else [round(x,1) if isinstance(x,float) else x for x in r2.get('raw',())]} @{q:#x}")
                if p['fl']&2: dump(a,p['ch'],ind+1,seen+(c,),maxf,out)
            elif k==2: out('  '*ind+f"f{f} label {a.s_(a.u('<Q',q+8)[0])}")
if __name__=='__main__':
    d=sys.argv[1]; a=Apt(open(d+'/0.default','rb').read(),open(d+'/1.const','rb').read())
    print('stage',a.W,a.H,'chars',a.nchar,'imports',a.nimp)
    for k in range(a.nimp): print('  import',a.s_(a.u('<Q',a.imp+32*k)[0]),a.s_(a.u('<Q',a.imp+32*k+8)[0]),a.u('<Q',a.imp+32*k+16)[0])
    dump(a,0,maxf=int(sys.argv[2]) if len(sys.argv)>2 else 1)
