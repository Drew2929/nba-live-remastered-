"""Every team's coach in a quarter-zip, plain dark trousers: like coachwear.py, the garments through collar.py and zipwear.py. coachzip.py SECONDS"""
import sys,os,time,traceback; os.environ['OMP_NUM_THREADS']='2'; os.nice(10)
sys.path[:0]=[os.path.expanduser('~/w19/conv')]; sys.path.append(os.path.expanduser('~/w19'))
import get,outfit as OF; from outfit import *; from bigadd import pack_add; from collar import quarterzip; import zipwear as Z; L=os.path.expanduser('~/mnt/e/recomp/nba-live-14/lab/'); O=L+'season18-v2/coaches3/'; os.makedirs(O,exist_ok=True); T=time.time()
C=get.index('l14.tsv',r'gameexplorer/coach_(\w+)_bigfile\.big$'); W=get.index('l19.tsv',r'gameexplorer/(\w*warmup_?nike\w+)\.(?:gnf|mcd)$')
g19=lambda n:unchunk(get.read(get.G19,max(W[n],key=lambda e:get.R19.get(e[0],-1))))
class Made: # a garment that is already points
    index=[0]
    def __init__(s,x): s.x=x
    def arrays(s,k): P,N,G,T,F=s.x; return dict(p0=np.c_[P,np.ones(len(P))],n0=N,g0=G,t0=T)
    def tris(s,k): return s.x[4]
RM=OF.Model; OF.Model=lambda x: x if isinstance(x,Made) else RM(x)
def zipped(b,steps,rows): m=RM(b); a=m.arrays(0); return Made(quarterzip(a['p0'][:,:3].astype('f8'),a['n0'][:,:3].astype('f8'),a['g0'][:,:3].astype('f8') if 'g0' in a else np.tile([1.,0,0],(len(a['p0']),1)),a['t0'][:,:2].astype('f8'),m.tris(0).astype('i4'),steps=steps,rows=rows))
J=[zipped(g19(f'warmup_nikejacket_avg_lod{k}_model'),s,r) for k,(s,r) in enumerate(((56,4),(36,3),(24,2),(14,1)))]; P=[g19(f'warmup_nikepants_avg_lod{k}_model') for k in range(4)]
b=get.read(get.G14,C['mchalekevin'][0]); thin={x:unchunk(b[o:o+s]) for n,o,s in entries(b) for x in('jacket','pant') if n.lower()==f'mchalekevin_suit{x}_avg_lod0_model.mcd'}
b=get.read(get.G14,C['spoelstraerik'][0]); SUIT={n.lower():unchunk(b[o:o+s]) for n,o,s in entries(b) if 'suit' in n.lower()}; assert len(SUIT)==17
img=lambda n: OF.im(g19(n)); N1=pic7(Z.jacket_norm(img('nets2017_warmupnike_norm'))); N2=pic7(Z.trousers_norm(img('nets2017_warmup_nikepants_norm'))); T2=pic7(Z.trousers(img('nets2017_warmup_nikepants_col')))
for l in open(L+'team_coach.txt'):
    team,host=l.split(); dst=f'{O}coach_{host}_bigfile.big'
    if os.path.exists(dst): continue
    if time.time()-T>float(sys.argv[1]): print('time'); break
    try:
        f=f'{L}season18-v2/coaches/coach_{host}_bigfile.big'; big=open(f,'rb').read() if os.path.exists(f) else get.read(get.G14,C[host][0]); d={n.lower():unchunk(big[o:o+s]) for n,o,s in entries(big)}
        add={}
        if not any('suitjacket' in k for k in d): add={k.replace('spoelstraerik',host):x for k,x in SUIT.items()}; d.update(add)
        tex={'warmupnike_col.gnf':pic7(Z.jacket(img(f'{team}2017_warmupnike_col'),team)),'warmup_nikepants_col.gnf':T2,'warmupnike_norm.gnf':N1,'warmup_nikepants_norm.gnf':N2}; new,rep=outfit(d,J,P,tex,thin); low={n.lower():n for n,_,_ in entries(big)}; new=dict(add,**new)
        out=(pack_add if add else pack)(big,{low.get(f,f):chunk(x) for f,x in new.items()}); got={n.lower():unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[k]==new.get(k,d.get(k)) for k in got) and set(got)==set(d)
        open(dst+'.tmp','wb').write(out); os.rename(dst+'.tmp',dst); print('OK',team,host,len(new),rep[:1],rep[-1],flush=True)
    except Exception as e: print('FAILED',team,host,repr(e)[:200],traceback.format_exc().splitlines()[-3:-1],flush=True)
