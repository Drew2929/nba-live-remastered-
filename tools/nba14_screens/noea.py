"""The EA sign out of the halftime and postgame shows; ESPN moves into the middle. noea.py IN OUT"""
import re,struct,sys,os; import numpy as np
def run(d):
    d=bytearray(d); st=[(m.start()+21,)+struct.unpack('<III',d[m.start()+9:m.start()+21]) for m in re.finditer(b'MRTS\0\2\0\0\0',bytes(d))]
    ix=[(m.end(),struct.unpack('<I',m[1])[0]) for m in re.finditer(rb'XDNI\0\0\0\0\0(....)61DI',bytes(d),re.S)]
    me=[struct.unpack_from('<6I',d,m.end()) and struct.unpack_from('<%dI'%(struct.unpack_from('<6I',d,m.end())[5]+1),d,m.start()+36) for m in re.finditer(rb'HSEM\0\0\0\0TSLT',bytes(d))]
    fm=[m[1] for m in re.finditer(rb'TMFV.{4}([\w: ]+)\0',bytes(d),re.S)]
    nm=[m[2].decode() for m in re.finditer(rb'MOEG3OEG(.{4})([\w:]+?)\0',bytes(d),re.S)]; assert len(nm)==len(me); use=[v[-1] for v in me]; P={}
    for n,v in zip(nm,me):
        if n.startswith('EA_') or n=='ESPN_onSG': assert use.count(v[-1])==1; a,k=ix[v[-1]]; d[a:a+2*k]=bytes(2*k)
        a,n1,s,f=st[v[0]]; half=fm[f].startswith(b'p0:00:00:0001:4f16'); assert half or fm[f].startswith(b'p0:00:00:0001:4f32'),fm[f]; P[n]=(a,n1,s,np.ndarray((n1,3),'<f2' if half else '<f4',d,a,(s,2 if half else 4)))
    if 'ESPN_textSG' in P: # along the line both signs stood on
        box=np.concatenate([p[3] for n,p in P.items() if n.startswith('EA_') or n.startswith('ESPN_')]); t=P['ESPN_textSG'][3]; e=np.concatenate([p[3] for n,p in P.items() if n.startswith('EA_')]); k=int(np.argmax(abs(t.mean(0)-e.mean(0)))); mid=(box[:,k].min()+box[:,k].max())/2-(t[:,k].min()+t[:,k].max())/2; print('ESPN moves',mid,'along','xyz'[k]); assert abs(mid)<40; t[:,k]+=t.dtype.type(mid)
    return bytes(d)
if __name__=='__main__': open(sys.argv[2],'wb').write(run(open(sys.argv[1],'rb').read()))
