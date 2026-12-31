"""No headband where the place's former player wore one and the new one does not. headband.py HOST..."""
import sys,os,shutil,re
sys.path[:0]=[os.path.expanduser('~/w19/conv')]; sys.path.append(os.path.expanduser('~/w19'))
import get
from anyone import *
D=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); OUT=D+'season18/gameexplorer/'; B=D+'old/headband/'; os.makedirs(B,exist_ok=True)
for h in sys.argv[1:]:
    p=f'{OUT}player_{h}_bigfile.big'; big=open(p,'rb').read() if os.path.exists(p) else get.read(get.G14,get.big14(h)); new={}
    for n,o,s in entries(big):
        if re.search(r'(headband|hairband|goggles|facemask)_lod\d_model\.mcd$',n.lower()): x=hide(unchunk(big[o:o+s])); new[n]=chunk(x)
    if not new: print(h,'none'); continue
    out=pack(big,new); a={n:(o,s) for n,o,s in entries(big)}; b={n:(o,s) for n,o,s in entries(out)}; assert set(a)==set(b)
    for n in a:
        x,y=big[a[n][0]:sum(a[n])],out[b[n][0]:sum(b[n])]
        if n in new: m=Model(unchunk(y)); assert all((m.tris(k)==0).all() for k in range(len(m.index)))
        else: assert unchunk(x)==unchunk(y)
    if os.path.exists(p) and not os.path.exists(B+os.path.basename(p)): shutil.copyfile(p,B+os.path.basename(p))
    open(p+'.tmp','wb').write(out); os.replace(p+'.tmp',p) if not os.path.exists(p) else open(p,'wb').write(out); print(h,len(new),end='; ',flush=True)
