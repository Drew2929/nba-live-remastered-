"""LIVE 19's coaches into LIVE 14's coach files. coaches.py W N SECONDS"""
import sys,os
sys.argv=[sys.argv[0]]+sys.argv[1:]
import batch2 as B
from batch2 import *
B.OUT=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/season18-v2/coaches'); os.makedirs(B.OUT,exist_ok=True)
C=get.index('l14.tsv',r'gameexplorer/coach_(\w+)_bigfile\.big$')
get.I19.update(get.index('l19.tsv',r'gameexplorer/(genericcoach\d+)_'+get.P+'$'))
J='johnsonavery genericcoach8073 collinsdoug genericcoach8091 skilesscott genericcoach8090 mchalekevin kerrsteve vogelfrank hoibergfred vaughnjacque luetyronn kiddjason waltonluke wittmanrandy atkinsonkenny woodsonmike fizdaledavid hornacekjeff donovanbilly adelmanrick snyderquin jacksonmarc piercelloyd shawbrian bickerstaffjb delnegrovinny nursenick'.split()
J=list(zip(J[::2],J[1::2])); w,n,T=int(sys.argv[1]),int(sys.argv[2]),time.time()
for host,src in J[w::n]:
    dst=f'{B.OUT}/coach_{host}_bigfile.big'
    if os.path.exists(dst): continue
    if time.time()-T>float(sys.argv[3]): break
    t=time.time(); big=get.read(get.G14,C[host][0]); d14={n_.lower():unchunk(big[o:o+s]) for n_,o,s in entries(big)}
    d19={k:unchunk(get.read(get.G19,e)) for k,e in get.set19(src).items()}
    try:
        add=not any(k.startswith(host+'_hair') for k in d14)
        new,rep,chk=anyone(host,d14,src,d19,SPARE,KIT if add else None); low={n_.lower():n_ for n_,_,_ in entries(big)}
        new={f:x for f,x in new.items() if f in low or (add and '_hair' in f)}; out=(pack_add if add else pack)(big,{low.get(f,f):chunk(x) for f,x in new.items()})
        got={n_.lower():unchunk(out[o:o+s]) for n_,o,s in entries(out)}; assert all(got[k]==new.get(k,d14.get(k)) for k in got) and set(got)==set(d14)|set(new); assert chk['joined wrong']==0,chk
        open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); print('OK',src,host,'%.0f s'%(time.time()-t),add,sorted(new)[:3],len(new),chk,rep[-1],flush=True)
    except Exception as e: print('FAILED',src,host,repr(e)[:300],traceback.format_exc().splitlines()[-3:-1],flush=True)
