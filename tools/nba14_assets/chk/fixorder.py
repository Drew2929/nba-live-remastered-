"""Hair models whose weights were written before the bone numbers although the model wants them the other way
round (or the reverse). Puts the 12 bytes of each point in the model's own order. fixorder.py <folder> <backup> <host...>"""
import sys,os,shutil,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.expanduser('~/w19/conv'))
from ea import *; from mcd import Model; from convert import chunk,pack
d,bk=sys.argv[1:3]; os.makedirs(bk,exist_ok=True)
for host in sys.argv[3:]:
    f=f'player_{host}_bigfile.big'; big=open(f'{d}/{f}','rb').read(); new={}; done={}
    for nm,o,s in entries(big):
        if '_hair_lod' not in nm.lower() or not nm.lower().endswith('.mcd'): continue
        x=unchunk(big[o:o+s]); h=hash(x)
        if h in done: 
            if done[h] is not None: new[nm]=done[h]
            continue
        m=Model(x); ch=[]
        for k in range(len(m.index)):
            if (m.tris(k)==0).all(): continue
            a=m.arrays(k); w,i=a['w0'],a['i0']; bad=~(abs(w.astype('f8').sum(1)-1)<.03)
            print(host,nm,k,w.shape,w.dtype,i.dtype,'wrong',int(bad.sum()),[y for y in m.fmt if 'w0' in y and 'p0' not in y])
            if bad.sum()>len(w)*.02:
                p,n,st,ft=m.streams[2*k+1]; assert st==28 and n==len(w); v=np.frombuffer(memoryview(m.d),'u1',n*28,p).reshape(n,28); r=v[:,16:28].copy()
                fl,_=m.fields(ft); assert fl['w0'][0]==16 and fl['i0'][0]==24,fl
                v[:,16:24]=r[:,4:12]; v[:,24:28]=r[:,:4]; q=m.arrays(k); e=abs(q['w0'].astype('f8').sum(1)-1); assert (e<.03).all(),e.max(); assert q['i0'].max()<230; ch.append(k)
        done[h]=bytes(m.d) if ch else None
        if ch: new[nm]=done[h]
    if not new: print(host,'nothing to do'); continue
    if not os.path.exists(f'{bk}/{f}'): shutil.copy2(f'{d}/{f}',f'{bk}/{f}')
    out=pack(big,{n:chunk(x) for n,x in new.items()}); A={n:unchunk(out[o:o+s]) for n,o,s in entries(out)}; B={n:unchunk(big[o:o+s]) for n,o,s in entries(big)}
    assert A.keys()==B.keys() and all(A[n]==new.get(n,B[n]) for n in A); open(f'{d}/{f}.tmp','wb').write(out); os.replace(f'{d}/{f}.tmp',f'{d}/{f}'); print(host,'fixed',len(new),'models')
