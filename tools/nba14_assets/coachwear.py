"""Every team's coach in its warm-ups: lab/season18-v2/coaches (LIVE 19's heads done by coaches.py) -> season18-v2/coaches2. coachwear.py SECONDS"""
import sys,os,time,traceback; os.environ['OMP_NUM_THREADS']='2'; os.nice(10)
sys.path[:0]=[os.path.expanduser('~/w19/conv')]; sys.path.append(os.path.expanduser('~/w19'))
import get; from outfit import *; from bigadd import pack_add; L=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); O=L+'season18-v2/coaches2/'; os.makedirs(O,exist_ok=True); T=time.time()
C=get.index('l14.tsv',r'gameexplorer/coach_(\w+)_bigfile\.big$'); W=get.index('l19.tsv',r'gameexplorer/(\w*warmup_?nike\w+)\.(?:gnf|mcd)$')
g19=lambda n:unchunk(get.read(get.G19,max(W[n],key=lambda e:get.R19.get(e[0],-1))))
J,P=([g19(f'warmup_nike{x}_avg_lod{k}_model') for k in range(4)] for x in('jacket','pants'))
b=get.read(get.G14,C['mchalekevin'][0]); thin={x:unchunk(b[o:o+s]) for n,o,s in entries(b) for x in('jacket','pant') if n.lower()==f'mchalekevin_suit{x}_avg_lod0_model.mcd'}
b=get.read(get.G14,C['spoelstraerik'][0]); SUIT={n.lower():unchunk(b[o:o+s]) for n,o,s in entries(b) if 'suit' in n.lower()}; assert len(SUIT)==17
for l in open(L+'team_coach.txt'):
    team,host=l.split(); dst=f'{O}coach_{host}_bigfile.big'
    if os.path.exists(dst): continue
    if time.time()-T>float(sys.argv[1]): break
    try:
        f=f'{L}season18-v2/coaches/coach_{host}_bigfile.big'; big=open(f,'rb').read() if os.path.exists(f) else get.read(get.G14,C[host][0]); d={n.lower():unchunk(big[o:o+s]) for n,o,s in entries(big)}
        add={}
        if not any('suitjacket' in k for k in d): add={k.replace('spoelstraerik',host):x for k,x in SUIT.items()}; d.update(add) # the slots are made by coachslots.py
        tex={k+'.gnf':g19(f'{team}2017_{k}') for k in('warmupnike_col','warmup_nikepants_col','warmupnike_norm','warmup_nikepants_norm')}; new,rep=outfit(d,J,P,tex,thin); low={n.lower():n for n,_,_ in entries(big)}; new=dict(add,**new)
        out=(pack_add if add else pack)(big,{low.get(f,f):chunk(x) for f,x in new.items()}); got={n.lower():unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[k]==new.get(k,d.get(k)) for k in got) and set(got)==set(d)
        open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); print('OK',team,host,len(new),rep[:1],rep[-1],flush=True)
    except Exception as e: print('FAILED',team,host,repr(e)[:200],traceback.format_exc().splitlines()[-3:-1],flush=True)
